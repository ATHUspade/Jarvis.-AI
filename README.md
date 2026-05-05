# ⬡ JARVIS — Local Windows 11 AI Assistant

A lightweight, privacy-first AI assistant for Windows 11.
Voice-activated, camera-aware, system-controlling, and fully local.

\---

## Features

|Feature|Status|Details|
|-|-|-|
|💬 Text Chat|✅ Always available|Type commands or questions|
|🎤 Voice (wake word)|✅ Optional|Say "Hey JARVIS" to activate|
|📷 Face Detection|✅ Optional|Greets you when you sit down|
|🖥️ System Control|✅ Built-in|Volume, screenshots, apps|
|🌐 Web Search|✅ Built-in|Opens Google searches|
|🧠 AI Conversations|✅ With API key|Claude-powered smart replies|
|📈 Habit Learning|✅ Local only|Learns your favorite commands|
|🔒 Privacy|✅ Enforced|No data leaves your machine|
|🚀 Windows Startup|✅ Optional|Register with startup.py|

\---

## Quick Start

### Step 1 — Prerequisites

Make sure you have **Python 3.10 or later** installed.
Download from: https://python.org/downloads/

Verify:

```
python --version
```

\---

### Step 2 — Clone / Download

Download the JARVIS folder to your PC (e.g. `C:\\Users\\You\\JARVIS`).

\---

### Step 3 — Install Dependencies

Open a terminal in the JARVIS folder and run:

```bash
pip install -r requirements.txt
```

**If pyaudio fails on Windows**, install it manually:

```bash
pip install pipwin
pipwin install pyaudio
```

Or download the wheel directly:
https://www.lfd.uci.edu/\~gohlke/pythonlibs/#pyaudio

\---

### Step 4 — Set API Key (Optional but Recommended)

For AI-powered conversations, set your Anthropic API key:

**Option A — Environment variable (recommended):**

```bash
# In PowerShell:
\[System.Environment]::SetEnvironmentVariable("ANTHROPIC\_API\_KEY", "sk-ant-...", "User")
```

**Option B — Set for this session only:**

```bash
set ANTHROPIC\_API\_KEY=sk-ant-your-key-here
```

Without an API key, JARVIS still works for all system commands and built-in features.

Get a free API key at: https://console.anthropic.com

\---

### Step 5 — Run JARVIS

```bash
python main.py
```

A floating window will appear in the top-left corner of your screen.

\---

## Voice Commands

First, enable voice by clicking the **🎤 Voice: OFF** button.

Then say:

```
Hey JARVIS  →  JARVIS wakes up  →  Speak your command
```

Example commands:

```
"Hey JARVIS, what time is it?"
"Hey JARVIS, open notepad"
"Hey JARVIS, take a screenshot"
"Hey JARVIS, search for weather in Delhi"
"Hey JARVIS, volume up"
"Hey JARVIS, system info"
"Hey JARVIS, open chrome"
"Hey JARVIS, close firefox"
```

Wake words that work:

* "Hey JARVIS"
* "Hey Assistant"
* "Hey Computer"
* "OK Assistant"

\---

## System Commands Reference

|Command|What It Does|
|-|-|
|`open \[app]`|Opens notepad, calculator, chrome, VS Code, etc.|
|`close \[app]`|Kills a running process by name|
|`take a screenshot`|Saves PNG to your Desktop|
|`volume up / down`|Adjusts system volume|
|`mute`|Toggles audio mute|
|`search for \[query]`|Google search in browser|
|`go to \[url]`|Opens a website|
|`system info`|Shows CPU, RAM, battery|
|`what time is it?`|Returns current time|
|`what's today's date?`|Returns current date|

\---

## Face Detection (Camera)

1. Click **📷 Camera: OFF** to enable the webcam
2. JARVIS uses OpenCV's Haar cascade — **all processing is local**
3. No images are stored, recorded, or transmitted
4. When a face is detected, JARVIS greets you
5. Click again to disable and fully release the camera

\---

## Windows Startup (Auto-Launch)

To have JARVIS launch automatically when Windows starts:

```bash
python startup.py
```

To remove from startup:

```bash
python startup.py --remove
```

\---

## Building a Standalone .exe

Convert JARVIS into a single distributable executable with PyInstaller:

### Step 1 — Install PyInstaller

```bash
pip install pyinstaller
```

### Step 2 — Build

```bash
pyinstaller jarvis.spec
```

### Step 3 — Find your .exe

The built application will be in:

```
dist/JARVIS/JARVIS.exe
```

### Step 4 — Distribute

Copy the entire `dist/JARVIS/` folder. Run `JARVIS.exe` — no Python required.

\---

## Project Structure

```
JARVIS/
├── main.py                  # Entry point
├── startup.py               # Windows startup registration
├── jarvis.spec              # PyInstaller build config
├── requirements.txt         # Python dependencies
├── data/
│   └── habits.json          # Local usage data (auto-created)
└── modules/
    ├── \_\_init\_\_.py
    ├── assistant\_core.py    # Command processing + AI brain
    ├── voice.py             # Wake word + speech I/O
    ├── camera.py            # Face detection (OpenCV)
    ├── gui.py               # Floating Tkinter UI
    └── tray.py              # System tray icon
```

\---

## Troubleshooting

**"No module named 'pyaudio'"**

```bash
pip install pipwin \&\& pipwin install pyaudio
```

**"Could not open webcam"**

* Make sure no other app is using the camera
* Try changing `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)` in `camera.py`

**Voice not recognizing speech**

* Ensure your microphone is set as the default input in Windows Sound Settings
* Try speaking closer to the mic
* Check that `SpeechRecognition` is installed: `pip show SpeechRecognition`

**AI responses not working**

* Verify your API key: `echo %ANTHROPIC\_API\_KEY%`
* Ensure internet access for the Anthropic API
* All other commands work offline without an API key

**Window won't appear**

* Check Task Manager for a running `python.exe` process
* Try running from terminal: `python main.py`

\---

## Privacy Policy

* ✅ All habit/usage data stored in `data/habits.json` — local only
* ✅ Camera feed never saved, streamed, or transmitted
* ✅ Voice commands processed via Google Speech Recognition API (only while speaking)
* ✅ For fully offline voice: replace `recognize\_google` with `recognize\_sphinx` (install `pocketsphinx`)
* ✅ AI conversations go to Anthropic's API only when an API key is set
* ✅ No telemetry, no analytics, no external tracking

\---

## Fully Offline Mode

For 100% offline voice recognition (no internet required):

```bash
pip install pocketsphinx
```

Then in `modules/voice.py`, change:

```python
text = self.recognizer.recognize\_google(audio).lower()
```

to:

```python
text = self.recognizer.recognize\_sphinx(audio).lower()
```

Note: Sphinx accuracy is lower than Google's online recognition.

\---

*Built with Python, Tkinter, OpenCV, SpeechRecognition, pyttsx3, and Claude AI.*

