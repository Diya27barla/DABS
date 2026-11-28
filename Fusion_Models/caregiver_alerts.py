# caregiver_alerts.py - per-person emotion CSV logs and caregiver e-mail alerts (emotions only, no transcripts)

import csv
import io
import os
import smtplib
import ssl
import threading
import time
from datetime import datetime, timedelta
from email.message import EmailMessage


# Names must match your registered names (face_encodings.h5 / voice model)
CAREGIVER = "Bhavanth_Suresh"
ELDERS = ["Amrutha", "Diya", "Sameera"]

NAME_ALIASES = {"bhavanth": "Bhavanth_Suresh"}

NEGATIVE_EMOTIONS = ("sad", "angry")

ALERT_THRESHOLD = 5

# 0 = count every sad/angry event that has not been reported yet.
# e.g. 60 = only count events from the last 60 minutes.
ALERT_WINDOW_MINUTES = 60

RETRY_COOLDOWN_SECONDS = 60

LOG_DIR = "emotion_logs"
OUTBOX_DIR = "alerts_outbox"

# Set these as environment variables, or type the values between the quotes
#   EMAIL_SENDER       : the Gmail address that sends the alert
#   EMAIL_APP_PASSWORD : a Gmail "App password" (NOT your normal password)
#   CAREGIVER_EMAIL    : where the caregiver receives the alert
EMAIL_SENDER = os.environ.get("DABS_EMAIL_SENDER", "dabsproject0@gmail.com")
EMAIL_APP_PASSWORD = os.environ.get("DABS_EMAIL_APP_PASSWORD", "***")
CAREGIVER_EMAIL = os.environ.get("DABS_CAREGIVER_EMAIL", "xyz@gmail.com")

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


CSV_HEADER = ["time", "name", "emotion", "status"]
TIME_FMT = "%Y-%m-%d %H:%M:%S"

STATUS_PENDING = "Not notified"
STATUS_SENT = "Notified caregiver"

_file_lock = threading.Lock()
_state_lock = threading.Lock()
_sending = set()
_last_attempt = {}
_popup = None


def init(popup_callback=None):
    """Call once at start-up; popup_callback shows messages on the video window."""

    global _popup

    _popup = popup_callback

    os.makedirs(LOG_DIR, exist_ok=True)
    os.makedirs(OUTBOX_DIR, exist_ok=True)

    print("\n[CAREGIVER] caregiver:", CAREGIVER, "| elders:", ", ".join(ELDERS))
    print(
        f"[CAREGIVER] alert after {ALERT_THRESHOLD} sad/angry events | "
        f"e-mail configured: {'yes' if email_configured() else 'NO'}"
    )


def email_configured():
    return bool(EMAIL_SENDER and EMAIL_APP_PASSWORD and CAREGIVER_EMAIL)


def _show(kind, lines, seconds=5.0):

    if _popup:
        try:
            _popup(kind, lines, seconds)
        except Exception:
            pass


def pretty(name):
    return str(name).replace("_", " ")


def canonical_name(name):
    """Returns the registered name (or None for Unknown / not registered)."""

    if not name:
        return None

    key = str(name).strip().lower().replace(" ", "_")

    key = NAME_ALIASES.get(key, key)

    for registered in [CAREGIVER] + list(ELDERS):
        if registered.lower() == str(key).lower():
            return registered

    return None


def csv_path(person):
    return os.path.join(LOG_DIR, f"{person}.csv")


def _read_rows(path):

    if not os.path.exists(path):
        return []

    with open(path, newline="", encoding="utf-8") as f:
        return [dict(r) for r in csv.DictReader(f)]


def _write_rows(path, rows):

    tmp = path + ".tmp"

    with open(tmp, "w", newline="", encoding="utf-8") as f:

        writer = csv.DictWriter(
            f, fieldnames=CSV_HEADER, extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(rows)

    os.replace(tmp, path)


def _rows_to_csv_text(rows):

    buf = io.StringIO()

    writer = csv.DictWriter(buf, fieldnames=CSV_HEADER, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)

    return buf.getvalue()


def _pending_negative(rows):
    """Row numbers of sad/angry events that have not been reported yet."""

    now = datetime.now()
    found = []

    for i, r in enumerate(rows):

        if r.get("status") != STATUS_PENDING:
            continue

        if r.get("emotion") not in NEGATIVE_EMOTIONS:
            continue

        if ALERT_WINDOW_MINUTES > 0:

            try:
                t = datetime.strptime(r["time"], TIME_FMT)
            except Exception:
                continue

            if now - t > timedelta(minutes=ALERT_WINDOW_MINUTES):
                continue

        found.append(i)

    return found


def record_emotion(name, emotion):
    """Save one emotion (never any transcript) and raise an alert if needed."""

    person = canonical_name(name)
    emotion = str(emotion).lower()

    if person is None:
        return None

    row = {
        "time": datetime.now().strftime(TIME_FMT),
        "name": person,
        "emotion": emotion,
        "status": STATUS_PENDING,
    }

    path = csv_path(person)

    try:

        with _file_lock:
            rows = _read_rows(path)
            rows.append(row)
            _write_rows(path, rows)
            pending = _pending_negative(rows)

    except PermissionError:

        print(
            f"[LOG ERROR] Cannot write {path}. "
            "If it is open in Excel, close it."
        )

        _show("error", ["Could not save emotion log",
                        "Close the CSV file if it is open"])

        return None

    count = len(pending)

    if person in ELDERS and emotion in NEGATIVE_EMOTIONS:

        print(
            f"[LOG] {person}: {emotion}   "
            f"(sad/angry count {count}/{ALERT_THRESHOLD})"
        )

        if count < ALERT_THRESHOLD:

            _show(
                "warn",
                [f"{pretty(person)}: {emotion} logged",
                 f"Sad/angry count: {count} of {ALERT_THRESHOLD}"],
                4.0
            )

        else:
            _start_alert(person)

    else:
        print(f"[LOG] {person}: {emotion}")

    return row


def _start_alert(person):

    now = time.time()

    with _state_lock:

        if person in _sending:
            return

        if now - _last_attempt.get(person, 0.0) < RETRY_COOLDOWN_SECONDS:
            return

        _sending.add(person)
        _last_attempt[person] = now

    threading.Thread(
        target=_send_alert, args=(person,), daemon=True
    ).start()


def _build_email_text(person, incident_rows):

    counts = {}

    for r in incident_rows:
        counts[r["emotion"]] = counts.get(r["emotion"], 0) + 1

    summary = ", ".join(f"{e}: {n}" for e, n in sorted(counts.items()))

    lines = [
        f"Dear {pretty(CAREGIVER).split()[0]},",
        "",
        f"DABS detected that {pretty(person)} showed sad/angry emotions "
        f"{len(incident_rows)} times.",
        "",
        f"Summary: {summary}",
        f"First: {incident_rows[0]['time']}",
        f"Latest: {incident_rows[-1]['time']}",
        "",
        "Times when the emotion was detected:",
    ]

    for r in incident_rows:
        lines.append(f"  - {r['time']}   {r['emotion']}")

    lines += [
        "",
        f"The attached CSV is {pretty(person)}'s emotion log "
        "(time, name, emotion, status).",
        "Only emotions are recorded - no speech or transcripts are stored.",
        "",
        "Please check on them.",
        "",
        "- DABS (automatic message)",
    ]

    return "\n".join(lines)


def _send_alert(person):

    try:

        path = csv_path(person)

        with _file_lock:

            rows = _read_rows(path)
            idx = _pending_negative(rows)

            if len(idx) < ALERT_THRESHOLD:
                return

            attach_rows = [dict(r) for r in rows]

            for i in idx:
                attach_rows[i]["status"] = STATUS_SENT

            incident_rows = [attach_rows[i] for i in idx]

        body = _build_email_text(person, incident_rows)
        attachment_text = _rows_to_csv_text(attach_rows)

        subject = (
            f"DABS Alert: {pretty(person)} showed sad/angry emotions "
            f"{len(idx)} times"
        )

        if not email_configured():

            preview = os.path.join(OUTBOX_DIR, f"{person}_ALERT_PREVIEW.txt")

            with open(preview, "w", encoding="utf-8") as f:
                f.write("E-MAIL NOT CONFIGURED - this is what would be sent\n")
                f.write(f"Subject: {subject}\n\n{body}\n\n")
                f.write("---- attached CSV ----\n" + attachment_text)

            print(f"[ALERT] E-mail not configured. Preview saved: {preview}")

            _show(
                "warn",
                [f"ALERT needed: {pretty(person)}",
                 "E-mail is not set up - saved to alerts_outbox"],
                8.0
            )

            return

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = EMAIL_SENDER
        msg["To"] = CAREGIVER_EMAIL
        msg.set_content(body)

        msg.add_attachment(
            attachment_text.encode("utf-8"),
            maintype="text",
            subtype="csv",
            filename=f"{person}_emotion_log.csv",
        )

        context = ssl.create_default_context()

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
            server.starttls(context=context)
            server.login(EMAIL_SENDER, EMAIL_APP_PASSWORD)
            server.send_message(msg)

        with _file_lock:

            rows = _read_rows(path)

            for i in idx:
                if i < len(rows):
                    rows[i]["status"] = STATUS_SENT

            _write_rows(path, rows)

        print(f"[ALERT] E-mail sent to caregiver about {person}.")

        _show(
            "alert",
            [f"ALERT SENT: {pretty(person)} needs attention",
             f"{pretty(CAREGIVER)} was emailed ({len(idx)} events)"],
            8.0
        )

    except Exception as e:

        # never print passwords; show only the error type/message
        print(f"[ALERT ERROR] could not send e-mail: {type(e).__name__}: {e}")

        _show(
            "error",
            ["Could not e-mail the caregiver",
             "Check internet / e-mail settings"],
            8.0
        )

    finally:

        with _state_lock:
            _sending.discard(person)


# quick self-test (no camera or mic needed):  python caregiver_alerts.py

if __name__ == "__main__":

    LOG_DIR = "emotion_logs_test"
    OUTBOX_DIR = "alerts_outbox_test"

    init(lambda kind, lines, seconds: print("   [POPUP]", kind, lines))

    for _ in range(ALERT_THRESHOLD):
        record_emotion("Amrutha", "sad")
        time.sleep(0.2)

    time.sleep(10)

    print("\nLook inside:", LOG_DIR, "and", OUTBOX_DIR)
