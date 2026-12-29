# EyeSpeak — Eye-Controlled Communication System

EyeSpeak is a one-day assistive-technology prototype for composing and speaking messages with a webcam. It uses real face and iris landmarks from MediaPipe Face Landmarker when its task model is installed, otherwise the compatible Face Mesh implementation, plus a short user calibration and dwell selection on an on-screen keyboard. It is not a static UI demo, and it does not claim clinical or medical-grade gaze accuracy.

## Features

- Dark, scrollable Tkinter interface with a live webcam preview and no horizontal scrolling.
- MediaPipe Face Landmarker eye-corner and iris landmark visualization (optional task model) with a Face Mesh fallback, webcam error/disconnect handling, and a separate tracking thread.
- Seven-point calibration mapping normalized eye/iris features to application coordinates using least-squares regression.
- EMA-smoothed gaze feedback, configurable dwell selection, visual dwell progress, and a re-arm cooldown requiring the user to look away after selection.
- A–Z in uppercase/lowercase, 0–9, Space, Backspace, Clear, Enter, and Speak controls.
- Quick communication phrases; choosing a phrase places it in the message and speaks it.
- Offline pyttsx3 speech on a worker thread, stop control, and speech status.
- Settings for dwell duration, webcam index, speech rate, volume, gaze sensitivity, large keyboard mode, high contrast, font scale, and tracking enablement, persisted in `~/.eyespeak/settings.json`.

## Technology

Python 3.9–3.12, Tkinter/ttk, OpenCV, MediaPipe Face Landmarker Tasks (optional model) with Face Mesh fallback, NumPy, Pillow, and pyttsx3.

## Installation

Use Python 3.11 for the tested compatibility target. On Windows, install the Python distribution with Tcl/Tk support.

```powershell
cd EyeSpeak
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

To use the newer Tasks API Face Landmarker backend, download its model once (requires network access):

```powershell
python download_face_landmarker.py
```

Without this optional model, EyeSpeak uses the installed MediaPipe Face Mesh API; both backends provide the eye/iris landmarks used by the app. The model is not a Python dependency and is intentionally not fetched during app startup.

Linux users may need to install Tk (`python3-tk`) and an eSpeak-compatible speech engine from their OS package manager. macOS requires an available audio output device. Dependency installation may require internet access.

## Run

```powershell
python main.py
```

## Using EyeSpeak

1. Select **Start eye tracking**. Permit webcam access in the operating system. The live preview shows eye and iris landmarks when a face is found.
2. Select **Calibrate gaze** and follow the seven dots. Keep a comfortable head position and look directly at each target until it advances. Progress is shown for each point; the app retries a target if it cannot collect enough real eye samples.
3. Look at a virtual-keyboard key or quick phrase. A progress bar fills; the key is selected after the configured stable dwell (default 1.5 seconds). Look away between selections to re-arm.
4. Use Space to form words, Backspace or Clear to edit, then Speak message. Quick phrases replace the current message and are spoken immediately.
5. Use Settings to change the camera index, dwell/speech preferences, font scale, high-contrast mode, and large-key mode. Reset calibration there if needed. Stop tracking releases the webcam.

The on-screen buttons remain clickable for setup and can be used as an access fallback. Gaze-driven selection requires working camera access and successful calibration.

## Limitations

This is approximate webcam-based gaze estimation. Face Landmarker/Face Mesh iris location is not a professional eye tracker and can drift with lighting, camera placement, eyewear, head motion, or individual anatomy. Calibration is session-only. The app currently supports one face and uses an affine gaze-to-window map; expect imperfect targeting, especially near screen edges. It provides communication support, not medical advice or a safety-critical emergency service. A physical camera disable or permission denial cannot be overcome by the application.

## Troubleshooting

- **Webcam unavailable:** close other apps using the camera, check OS camera privacy permissions, then try webcam index 1 or another index in Settings and restart tracking.
- **Targets keep retrying:** improve even front lighting, move closer to the camera, remove strong backlight, and ensure both eyes are visible.
- **Keys are difficult to select:** recalibrate with the camera mounted steadily; increase dwell time or adjust gaze sensitivity. Look outside buttons to re-arm after each selection.
- **No speech:** check the OS output device and install/enable the platform speech backend (for Linux, typically eSpeak). pyttsx3 is offline and uses voices exposed by the host OS.
- **MediaPipe install/API issue:** use Python 3.11 and the pinned `mediapipe==0.10.21`; this version supports the `mp.solutions.face_mesh` API used here.
- **Face Landmarker model missing:** run `python download_face_landmarker.py` with internet access; otherwise the app reports and uses its Face Mesh fallback.

## Development verification

The installed Python 3.11 runtime passed source compilation and Tk window construction. Hardware-independent checks passed for the calibration affine mapping, gaze-to-key hit testing, dwell selection/focus, case switching, Backspace/Clear, and a quick phrase. The installed MediaPipe exposes the Face Landmarker Tasks API, but its `.task` model was not installed during this check; the legacy Face Mesh fallback remains available.

The real webcam probe could not open camera index 0 in this environment, so live face/eye detection and physical calibration are **unverified**. pyttsx3 is installed, but audible speech and stopping playback were not tested on a physical audio device. These are hardware/environment checks, not results inferred from a simulated camera or speaker.
