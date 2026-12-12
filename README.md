# 🤖 PromptoPal: Assistive Robotics Project

An assistive robot that uses **computer vision, robotics, and automation** to help individuals keep up with their daily routines and activities more independently.

<p align="center">
  <img src="media/robot_front.jpg" width="420" alt="PromptoPal robot, front view">
</p>

## 💡 Motivation

This project was inspired by my desire to build a system that could help my autistic older brother maintain his daily routine and activities.

The goal is to explore how robotics and artificial intelligence can provide practical assistance and reminders within a home environment.

## 🚀 Project Goal

At each scheduled time, the robot drives around the home, finds the user with its camera, stops in front of them, and tells them what to do next (for example *"Lunch time. Go to the dining table!"*).

```text
Scheduled Activity
        ↓
Robot Starts Searching
        ↓
Autonomous Navigation (ultrasonic obstacle avoidance)
        ↓
Camera-Based Search (face recognition)
        ↓
User Located → Robot Drives to User and Stops
        ↓
Reminder Delivered (speech)
```

---

## 🧩 System Architecture

```text
                 ┌──────────── Raspberry Pi 5 (the brain) ────────────┐
                 │  Camera Module 3 → face recognition → decisions    │
                 │  schedule + speech (reminders)                     │
                 └──────┬─────────────────────────────────┬───────────┘
                    USB serial                        USB serial
                        │                                 │
   Arduino Nano (top) ──┘                                 └── Arduino Uno (bottom)
   reads 3 top ultrasonic sensors                         reads 3 bottom ultrasonic sensors
                                                          drives 2 motors (BTS7960 drivers)
                                                          safety stop if too close / Pi silent
```

- **Raspberry Pi 5** runs all the decision-making in Python: wandering, face tracking, and (later) the schedule.
- **Arduino Uno** handles the bottom sensors and the motors, and has its own safety rules so the robot stops even if the Pi crashes.
- **Arduino Nano** handles the top sensors.

### Serial protocol (USB, 115200 baud)

| Direction | Message | Meaning |
|---|---|---|
| Uno → Pi | `B,center,left,right \| got L,R \| motors L,R` | Bottom distances in cm (999 = nothing in range), last command received, what the motors are doing |
| Nano → Pi | `T,center,left,right` | Top distances in cm |
| Pi → Uno | `M,left,right` | Wheel speeds, −255 to 255 (negative = reverse) |

---

## 📸 Photos

<table>
  <tr>
    <td align="center"><img src="media/robot_side.jpg" width="260"><br><sub>Side view: tall frame with camera on top, drive base below</sub></td>
    <td align="center"><img src="media/robot_rear.jpg" width="260"><br><sub>Rear view: LiFePO4 battery, Uno and motor drivers, rear roller</sub></td>
    <td align="center"><img src="media/camera_mount.jpg" width="260"><br><sub>Camera Module 3 mount and top-front ultrasonic sensor</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="media/top_deck_pi.jpg" width="260"><br><sub>Top deck: Raspberry Pi 5 with active cooler and camera cable</sub></td>
    <td align="center"><img src="media/top_deck_wiring.jpg" width="260"><br><sub>Top deck wiring: Arduino Nano, breadboard and Pi</sub></td>
    <td align="center"><img src="media/bottom_sensor_wheel.jpg" width="260"><br><sub>Angled bottom ultrasonic sensor next to a drive wheel</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="media/base_battery_uno.jpg" width="260"><br><sub>Base: battery with the Uno and BTS7960 drivers on top</sub></td>
    <td></td>
    <td></td>
  </tr>
</table>

---

## 🧩 CAD Design

The frame was designed in **Onshape** and 3D printed.

<table>
  <tr>
    <td align="center"><img src="media/cad_assembly.png" height="230"><br><sub>Full assembly</sub></td>
    <td align="center"><img src="media/cad_base.png" height="230"><br><sub>Base: holds the battery, motors and rear roller</sub></td>
    <td align="center"><img src="media/cad_top_deck.png" height="230"><br><sub>Top deck: Pi tray and camera mount</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="media/cad_motors.png" height="200"><br><sub>Drive motors</sub></td>
    <td align="center"><img src="media/cad_wheel.png" height="200"><br><sub>Wheel</sub></td>
    <td align="center"><img src="media/cad_support_rod.png" height="200"><br><sub>Support rod connecting base and top deck</sub></td>
  </tr>
</table>

### 📦 STL files

Click any file to view it in 3D right on GitHub, or download it to print. All sizes are in mm.

| Part | File | Size (mm) |
|---|---|---|
| Base | [`cad/base.stl`](cad/base.stl) | 240 × 250 × 220 |
| Top deck (Pi tray + camera mount) | [`cad/top_deck.stl`](cad/top_deck.stl) | 186 × 86 × 150 |
| Support rod | [`cad/support_rod.stl`](cad/support_rod.stl) | 20 × 20 × 361 |
| Wheel | [`cad/wheel.stl`](cad/wheel.stl) | 65 × 43 × 65 |
| Drive motors (reference model) | [`cad/motors.stl`](cad/motors.stl) | 71 × 86 × 23 |

---

## 🔧 Hardware

| Part | Notes |
|---|---|
| Raspberry Pi 5 | Main computer |
| Raspberry Pi Camera Module 3 (Arducam, IMX708) | Needs the **22-pin to 15-pin** Pi 5 camera cable |
| Arduino Uno | Bottom sensors + motors |
| Arduino Nano | Top sensors |
| 6 × HC-SR04 ultrasonic sensors | 3 top, 3 bottom |
| 2 × BTS7960 motor drivers | One per drive motor |
| 2 DC drive motors + rear roller | Differential drive (turns like a tank) |
| 12.8 V 10 Ah LiFePO4 battery | Powers the motors and (through the buck converter) the Pi |
| Buck converter (12 V → 5 V) | Powers the Pi. The Pi 5 needs **5 V at 5 A**. A weaker converter can make the Pi restart when the motors pull hard. |
| 3D-printed frame | |

### Wiring

**Arduino Uno: bottom sensors** (all VCC → 5V, all GND → GND)

| Sensor | Trig | Echo |
|---|---|---|
| Bottom center | A0 | A1 |
| Bottom left (angled ~40° out) | A2 | A3 |
| Bottom right (angled ~40° out) | A4 | A5 |

**Arduino Uno: motor drivers (BTS7960)**

| Driver | RPWM | LPWM | R_EN | L_EN |
|---|---|---|---|---|
| Left motor | D5 | D6 | D7 | D8 |
| Right motor | D9 | D10 | D11 | D12 |

The left motor is wired reversed. This is handled in code (`-l` in `drive()`).
Recommended: a 10 kΩ resistor from each R_EN and L_EN pin to GND, so the motors stay **off** if the Uno ever loses power.

**Arduino Nano: top sensors** (all VCC → 5V, all GND → GND)

| Sensor | Trig | Echo |
|---|---|---|
| Top center | D2 | D3 |
| Top left | D4 | D5 |
| Top right | D6 | D7 |

**Connections to the Pi:** Uno and Nano plug into the Pi's USB ports. The Nano needs a USB-C **data** cable; charge-only cables won't work.

---

## 📁 Repository Layout

```text
cad/
  STL files of the 3D-printed parts (base, top deck, support rod, wheel) and motor reference model
arduino/
  uno_main/uno_main.ino                 Uno: bottom sensors, motors, safety stop
  nano_top_sensors/nano_top_sensors.ino Nano: top sensors
src/
  robot.py               Main robot program: wander → find user → drive to them → stop
  image_capture.py       Step 1: take photos of the user's face
  model_training.py      Step 2: train face recognition → encodings.pickle
  facial_recognition.py  Live face recognition demo with camera window
  main.py                Daily schedule with spoken reminders
  speech.py              Text-to-speech helper
  test_schedule.py       Schedule test (prints instead of speaking)
  camera.py              (placeholder)
  serial_commands.py     (placeholder)
  tests/
    face_test.py         Camera-only test: is the user LEFT / CENTER / RIGHT, and fps
    test_uno.py          Checks the Pi can read the Uno and drive the motors
docs/
  Project_Documentation.pdf
media/
  Photos of the robot and CAD screenshots used in this README
```

---

## ▶️ Setup and Running

**1. Arduinos.** Upload `uno_main.ino` to the Uno and `nano_top_sensors.ino` to the Nano with the Arduino IDE. For a clone Nano, if the upload fails, set Processor to *ATmega328P (Old Bootloader)*.

**2. Pi software.**
```bash
python3 -m venv --system-site-packages ~/face_rec
source ~/face_rec/bin/activate
pip install -r requirements.txt
sudo apt install espeak-ng          # voice for pyttsx3
```

**3. Train the face model** (run from the home folder):
```bash
python3 image_capture.py      # SPACE = take photo, Q = quit (20+ photos, different angles)
python3 model_training.py     # creates encodings.pickle
```

**4. Check the camera:**
```bash
rpicam-hello --list-cameras   # should list imx708
```

**5. Run the robot:**
```bash
python3 robot.py
```
Only one program can use the camera at a time. Close `face_test.py`, `facial_recognition.py` and `rpicam-hello` first. Each run is logged to `~/robot_log.txt`.

**Running without a monitor:** the Pi can broadcast its own Wi-Fi network so a laptop can connect over VNC (TigerVNC Viewer → `10.42.0.1`):
```bash
sudo nmcli device wifi hotspot ssid PiRobot password <your-password>
sudo nmcli connection modify Hotspot connection.autoconnect yes
```

---

## 🚧 Current Status

**Working**
- All 6 ultrasonic sensors read correctly
- Motor control from the Pi, with the Uno's safety stop (forward blocked under 20 cm, motors stop if the Pi goes silent for 1 s)
- Wandering with obstacle avoidance
- Face recognition of the user, and turning toward them

**Known issues / in progress**
- **Stopping in front of the user:** stopping currently relies on the bottom front ultrasonic sensor, which often doesn't detect legs. Planned fix: stop based on how big the face looks to the camera.
- **Navigating around some obstacles** (for example doors at an angle) is unreliable with only the bottom sensors.
- **Top sensors (Nano)** aren't yet used by `robot.py`.
- **Power:** a weak buck converter or a low battery can make the Pi restart mid-run.

## 🔮 Next Steps
- Stop using face size instead of the leg sensor
- Add the Nano's top sensors to navigation
- Connect the schedule (`main.py`) and speech to `robot.py`, so the robot goes looking at each scheduled time and speaks the reminder
- Real-time clock battery for the Pi, so the schedule keeps the right time without internet
- Start `robot.py` automatically on boot
- Later: a cliff sensor for stairs, and a small LiDAR for better navigation

## 🔨 Technologies
Python · OpenCV · face_recognition (dlib) · Picamera2 · Raspberry Pi 5 · Arduino (C++) · pyserial · pyttsx3
