# DABS: An Intelligent Elderly Care Assistant

DABS is an intelligent elderly care system developed using **Multimodal Emotion Recognition and IoT-Based Home Automation**. The project focuses on improving elderly safety, emotional well-being, and independent living through AI-driven interaction and IoT-based monitoring.

The project consists of two developed subsystems:
1. ESP32-based IoT Elderly Monitoring and Home Automation.
2. Multimodal Emotion Recognition and Intelligent Assistant.

**Note:** The integration of the IoT monitoring subsystem with the AI emotion-recognition subsystem is part of the future scope.

## 1. ESP32-Based IoT Monitoring and Home Automation

### Hardware Components

| Component | Function |
|---|---|
| ESP32 Dev Module | Main controller and Wi-Fi communication |
| MQ-2 | Gas and smoke detection |
| DHT11 | Temperature and humidity monitoring |
| PIR Sensor | Human movement detection |
| LDR | Ambient light detection |
| IR Sensor | Bed occupancy and bed-exit detection |
| MPU6500 | Motion and orientation monitoring |
| LEDs | Visual status indication |
| Buzzer | Audible alerts |
| DC Fan + MOSFET | Temperature-based fan control |
| SOS Button | Emergency alert activation |
| ACK Button | Alert acknowledgement |

### Implemented Features

- Real-time sensor acquisition and local processing using ESP32.
- Automatic lighting based on ambient light and movement.
- Temperature-based fan control.
- Possible fall/tipping event detection using MPU6500.
- Gas and smoke event detection using MQ-2.
- Bed occupancy and night-time bed-exit monitoring.
- SOS emergency alert mechanism.
- MQTT-based communication using Mosquitto broker.
- Node-RED dashboard for real-time sensor monitoring and appliance control.
- Four-digit PIN-based caregiver authentication.
- Timestamped CSV-based sensor data logging.
- Mobile notifications using ntfy.

### Communication Architecture

`ESP32 → MQTT Broker (Mosquitto) → Node-RED → Dashboard / CSV Logging`

Caregiver commands are also communicated back to the ESP32 through MQTT.

## 2. Multimodal Emotion Recognition System

The AI subsystem identifies registered users and recognizes emotional states through three modalities: facial expressions, voice characteristics, and textual information.

### Machine Learning Models

| Module | Algorithm / Technology |
|---|---|
| Wake Word Detection | Three-layer CNN |
| Face Recognition | Pre-trained dlib ResNet |
| Speaker Recognition | ECAPA-TDNN |
| Facial Emotion Recognition | CNN |
| Voice Emotion Recognition | SVM |
| Speech-to-Text | Whisper / faster-whisper |
| Text Emotion Recognition | DistilRoBERTa |
| Emotion Fusion | Weighted Probability Fusion |

### Multimodal Emotion Recognition

The system recognizes four emotional categories:

- Happy
- Sad
- Angry
- Neutral

The individual model predictions are combined using weighted probability fusion.

| Modality | Fusion Weight |
|---|---:|
| Facial Emotion | 0.4 |
| Voice Emotion | 0.3 |
| Text Emotion | 0.3 |

### Intelligent Assistant Features

- Wake-word activation using phrases such as "Hey Dabs".
- Face recognition for registered user identification.
- Speaker identification using ECAPA-TDNN embeddings.
- Real-time facial, vocal, and textual emotion analysis.
- Multimodal emotion fusion.
- Supportive responses based on detected emotions.
- Multithreaded processing for camera, microphone, speech recognition, and emotion analysis.
- Emotion logging for registered users.
- Caregiver email notifications based on repeated sadness or anger detections.

### Privacy

- Audio recordings and transcribed sentences are not stored in emotion logs.
- Emotion logs maintain user identity, timestamps, detected emotions, and notification status.
- Caregiver emails contain emotion-related information rather than audio recordings or transcripts.
- System activation is restricted to registered users.

## 3. Technologies Used

**Embedded Systems & IoT**
- ESP32
- Arduino IDE
- Embedded C/C++
- MQTT
- Mosquitto
- Node-RED
- ESP32 GPIO and sensor interfacing

**Artificial Intelligence & Machine Learning**
- Python
- TensorFlow / CNN
- SVM
- ECAPA-TDNN
- Whisper
- DistilRoBERTa
- OpenCV
- dlib

**Communication & Data Management**
- MQTT
- CSV-based logging
- SMTP
- TLS
- ntfy notifications

## 4. Implementation and Limitations

- The IoT subsystem was implemented and tested using a physical hardware prototype.
- The Node-RED dashboard supports monitoring, caregiver controls, and event visualization.
- The multimodal emotion-recognition application was implemented with separate processing threads.
- The system provides emotion estimates and supportive responses, not medical or psychological diagnoses.
- MQ-2 readings are relative ADC values and are not calibrated gas concentrations.
- MPU6500-based fall/tipping detection uses threshold-based logic and requires further validation.
- The IR sensor detects bed occupancy and exit, not sleep quality.
- Further integration of the two subsystems remains future work.

## 5. Future Scope

- Integration of IoT monitoring with multimodal emotion-recognition modules.
- Improved fall detection through advanced motion analysis.
- MQ-2 sensor calibration.
- Enhanced bed monitoring.
- Cloud-based storage for historical sensor data.
- Improved security through encrypted MQTT communication.
- More robust wake-word and speaker verification.
- Training voice emotion models with more natural speakers.
- Adaptive emotion-fusion weights.
- Support for additional emotions and languages.

## Project Information

**Project Title:** DABS: An Intelligent Elderly Care Assistant Using Multimodal Emotion Recognition and IoT-Based Home Automation

**Project Type:** Mini Project – 23ECE498 Project Phase I

**Institution:** Amrita Vishwa Vidyapeetham, Amritapuri

**Department:** Electronics and Communication Engineering

**Project Guide:** Dr. Gayathri Narayanan

### Team Members

- Amrutha
- B. Diya
- Bhavanth Suresh
- Neethika Sameera

---

*This repository documents the implementation, methodology, and development of DABS as part of Project Phase I.*
