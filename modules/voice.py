"""
voice.py - Voice I/O module for JARVIS
Handles speech recognition (with wake word) and text-to-speech
"""

import threading
import time
import queue

# Try importing voice libraries gracefully
try:
    import speech_recognition as sr
    HAS_SR = True
except ImportError:
    HAS_SR = False

try:
    import pyttsx3
    HAS_TTS = True
except ImportError:
    HAS_TTS = False


WAKE_WORDS = ["hey assistant", "hey jarvis", "jarvis", "hey computer", "ok assistant"]


class VoiceModule:
    """Manages microphone input (with wake word) and TTS output."""

    def __init__(self, on_command_cb=None, on_status_cb=None):
        """
        Args:
            on_command_cb: Called with recognized text when a command is heard.
            on_status_cb: Called with status strings ("listening", "processing", etc.)
        """
        self.on_command = on_command_cb
        self.on_status = on_status_cb

        self.enabled = False
        self._listen_thread = None
        self._stop_event = threading.Event()
        self._tts_lock = threading.Lock()

        # TTS engine
        self.tts_engine = None
        if HAS_TTS:
            try:
                self.tts_engine = pyttsx3.init()
                voices = self.tts_engine.getProperty("voices")
                # Prefer a male voice index 0 (default system voice)
                if voices:
                    self.tts_engine.setProperty("voice", voices[0].id)
                self.tts_engine.setProperty("rate", 175)
                self.tts_engine.setProperty("volume", 0.9)
            except Exception as e:
                print(f"[Voice] TTS init failed: {e}")
                self.tts_engine = None

        # SR
        self.recognizer = None
        self.microphone = None
        if HAS_SR:
            try:
                self.recognizer = sr.Recognizer()
                self.recognizer.energy_threshold = 300
                self.recognizer.dynamic_energy_threshold = True
                self.microphone = sr.Microphone()
                # Calibrate ambient noise once at init
                with self.microphone as source:
                    self.recognizer.adjust_for_ambient_noise(source, duration=1)
                print("[Voice] Microphone calibrated")
            except Exception as e:
                print(f"[Voice] Microphone init failed: {e}")

        print(f"[Voice] SR available: {HAS_SR}, TTS available: {HAS_TTS}")

    def speak(self, text: str):
        """Convert text to speech (non-blocking)."""
        if not self.tts_engine:
            print(f"[JARVIS says]: {text}")
            return

        def _speak():
            with self._tts_lock:
                try:
                    self.tts_engine.say(text)
                    self.tts_engine.runAndWait()
                except Exception as e:
                    print(f"[Voice] TTS error: {e}")

        threading.Thread(target=_speak, daemon=True).start()

    def start_listening(self):
        """Start the background wake-word listening loop."""
        if not HAS_SR or not self.recognizer or not self.microphone:
            self._notify_status("mic_unavailable")
            return

        if self.enabled:
            return  # Already running

        self.enabled = True
        self._stop_event.clear()
        self._listen_thread = threading.Thread(
            target=self._listen_loop, daemon=True
        )
        self._listen_thread.start()
        self._notify_status("listening")
        print("[Voice] Listening started")

    def stop_listening(self):
        """Stop the background listening loop."""
        self.enabled = False
        self._stop_event.set()
        self._notify_status("idle")
        print("[Voice] Listening stopped")

    def _listen_loop(self):
        """
        Continuously listens for the wake word, then captures the command.
        Two-phase: (1) wake word detection, (2) command capture.
        """
        print("[Voice] Listening for wake word...")
        while not self._stop_event.is_set() and self.enabled:
            try:
                with self.microphone as source:
                    # Short timeout to stay responsive to stop signals
                    audio = self.recognizer.listen(
                        source, timeout=3, phrase_time_limit=5
                    )

                # Phase 1: Detect wake word
                try:
                    text = self.recognizer.recognize_google(audio).lower()
                    print(f"[Voice] Heard: '{text}'")
                except sr.UnknownValueError:
                    continue
                except sr.RequestError:
                    # Offline fallback – try sphinx if available
                    try:
                        text = self.recognizer.recognize_sphinx(audio).lower()
                    except Exception:
                        continue

                # Check for wake word
                triggered = any(ww in text for ww in WAKE_WORDS)

                if triggered:
                    self._notify_status("awake")
                    self.speak("Yes?")

                    # Phase 2: Capture the actual command
                    try:
                        with self.microphone as source:
                            cmd_audio = self.recognizer.listen(
                                source, timeout=8, phrase_time_limit=10
                            )
                        cmd_text = self.recognizer.recognize_google(cmd_audio)
                        print(f"[Voice] Command: '{cmd_text}'")
                        self._notify_status("processing")
                        if self.on_command:
                            self.on_command(cmd_text)
                    except sr.WaitTimeoutError:
                        self.speak("I didn't catch that.")
                        self._notify_status("listening")
                    except sr.UnknownValueError:
                        self.speak("Sorry, I didn't understand.")
                        self._notify_status("listening")

            except sr.WaitTimeoutError:
                continue  # Normal timeout, keep looping
            except Exception as e:
                print(f"[Voice] Listen error: {e}")
                time.sleep(1)

    def _notify_status(self, status: str):
        if self.on_status:
            self.on_status(status)

    def is_available(self) -> bool:
        return HAS_SR and self.recognizer is not None

    def tts_available(self) -> bool:
        return self.tts_engine is not None
