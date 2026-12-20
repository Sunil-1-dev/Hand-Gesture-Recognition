# Hand Gesture Recognition & Voice-Controlled System

## Major Academic Project

**Developed by:** Sunil Khadka and Team

## 📌 Project Overview

The **Hand Gesture Recognition & Voice-Controlled System** is a Python-based desktop application designed to control computer operations using hand gestures and voice commands.

The system uses computer vision and machine learning techniques to recognize hand movements through a webcam. It translates those gestures into mouse and keyboard actions, providing a touch-free way to interact with a computer.

The application also integrates offline voice recognition, allowing users to activate gesture control and exit the application through spoken commands.

As part of this project, we are also working on packaging the application into a **standalone Windows executable (.exe)**, making it easier to distribute and run on other compatible Windows computers without requiring a separate Python installation.

## ✨ Key Features

- **Hand Gesture Recognition:** Detects and tracks hand movements using MediaPipe.
- **Virtual Mouse Control:** Moves the mouse pointer using hand movements.
- **Left Click:** Performs a left mouse click using a predefined hand gesture.
- **Right Click:** Performs a right mouse click using a predefined hand gesture.
- **Double Click:** Executes a double-click action through a recognized gesture.
- **Drag and Drop:** Supports dragging and dropping through hand gestures.
- **Scrolling:** Scrolls up and down using predefined gestures.
- **Keyboard Shortcut:** Supports keyboard actions such as Alt + F4 through a gesture.
- **Voice Assistant:** Recognizes offline voice commands using Vosk.
- **Desktop GUI:** Provides a graphical interface built with PyQt5.
- **Standalone Executable:** Planned Windows `.exe` packaging for easier distribution to other computers.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| OpenCV | Webcam access and image processing |
| MediaPipe | Hand detection and landmark tracking |
| PyAutoGUI | Mouse and keyboard automation |
| Pynput | Input control |
| PyQt5 | Desktop graphical interface |
| Vosk | Offline speech recognition |
| SoundDevice | Microphone audio input |
| NumPy | Numerical operations |
| PyInstaller | Packaging the application into an executable |

## 📂 Project Architecture

The project is organized into separate modules to make development and maintenance easier.

| File / Folder | Description |
|---|---|
| `main.py` | Main application and PyQt5 interface |
| `gesture_controller.py` | Hand tracking and gesture-based computer control |
| `gesture_utils.py` | Helper functions for gesture calculations |
| `voice_assistant.py` | Offline voice recognition and command handling |
| `vosk-model-small-en-us-0.15/` | Offline speech recognition model |
| `requirements.txt` | Python dependencies |

## ⚙️ Installation and Setup

### 1. Install Python

Install **Python 3.11 (64-bit)** on your computer.

Download: https://www.python.org/downloads/

### 2. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Navigate into the project directory:

```bash
cd Hand-Gesture-Recognition
```

### 3. Create a Virtual Environment

```bash
py -3.11 -m venv .venv
```

Activate it on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 🎙️ Voice Recognition Model Setup

This project uses the Vosk offline speech recognition engine.

1. Download the English Vosk model:

   https://alphacephei.com/vosk/models

2. Download `vosk-model-small-en-us-0.15`.

3. Extract the model into the main project directory.

4. Ensure the folder structure looks like this:

```text
Hand-Gesture-Recognition/
│
├── main.py
├── gesture_controller.py
├── gesture_utils.py
├── voice_assistant.py
├── requirements.txt
│
└── vosk-model-small-en-us-0.15/
    ├── am/
    ├── conf/
    ├── graph/
    └── ivector/
```

## ▶️ Running the Application

After installing the dependencies and setting up the Vosk model, run:

```bash
python main.py
```

Make sure your webcam and microphone are connected and accessible.

## 🖐️ Gesture Controls

The application recognizes predefined hand gestures to perform computer operations.

| Gesture / Action | Function |
|---|---|
| Open hand | Mouse movement |
| Index finger gesture | Left click |
| Middle finger gesture | Right click |
| Specific multi-finger gesture | Double click |
| Drag gesture | Drag and drop |
| Scroll gestures | Scroll up and down |
| Configured shortcut gesture | Execute Alt + F4 |

*Note: Gesture recognition depends on the conditions implemented in `gesture_controller.py`. Refer to the source code for the exact gesture definitions.*

## 🗣️ Voice Commands

The voice assistant uses offline speech recognition.

| Voice Command | Action |
|---|---|
| `Open` | Starts gesture control |
| `Stop` | Exits the application |

## 💻 Standalone Windows Executable (.exe)

One of the major goals of this project is to distribute the application as a **standalone Windows executable** using PyInstaller.

This will allow users to run the application on other compatible Windows computers without manually installing Python or configuring individual project dependencies.

### Planned Packaging Process

We will use PyInstaller to package the application:

```bash
python -m pip install pyinstaller
```

The initial executable build will be tested using:

```bash
pyinstaller --onedir --windowed main.py
```

The generated application will be available inside the `dist` directory.

### Distribution Plan

The final distributable package will contain:

- Windows executable (`.exe`).
- Required application resources.
- Vosk speech recognition model.
- Necessary configuration files and supporting dependencies.

The packaged application will be tested on a separate Windows computer before distribution.

### Running on Another Computer

Once the final package is ready:

1. Download the application package.
2. Extract the downloaded files.
3. Open the application folder.
4. Run the `.exe` file.

**Important:** The Vosk model and other external resources must be included in the final package or provided alongside the executable. The packaging process will be configured to locate these resources correctly.

The application requires a compatible Windows computer, webcam, microphone, and the necessary device permissions. We will verify compatibility through testing on other computers rather than assuming it will run on every system.

## 🔮 Future Enhancements

- Improve gesture recognition accuracy.
- Add support for more customizable hand gestures.
- Introduce additional voice commands.
- Improve voice recognition performance in noisy environments.
- Add user-defined gesture configurations.
- Enhance the graphical interface.
- Improve executable packaging and cross-computer compatibility.
- Explore additional accessibility features.

## 🎯 Project Significance

This project demonstrates how computer vision, hand tracking, speech recognition, and desktop automation can work together to create a touch-free computer interaction system.

It also provides practical experience with Python application development, modular programming, real-time image processing, and software distribution.

## 📜 License

This project is developed for academic and educational purposes.

---

**Developed by Sunil Khadka and Team**  
*Hand Gesture Recognition & Voice-Controlled System — Major Academic Project*