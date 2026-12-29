"""Offline pyttsx3 speech on a dedicated worker thread."""
from __future__ import annotations
import threading
import pyttsx3

class SpeechEngine:
    def __init__(self, rate=165, volume=.9):
        self.rate, self.volume = rate, volume
        self._lock = threading.Lock()
        self._engine = None
        self.status = "Ready"
        self.error = None
    def speak(self, text):
        text = text.strip()
        if not text: self.status = "Nothing to speak"; return
        if self._lock.locked(): self.stop()
        def worker():
            with self._lock:
                self.status, self.error = "Speaking", None
                try:
                    self._engine = pyttsx3.init()
                    self._engine.setProperty("rate", int(self.rate))
                    self._engine.setProperty("volume", max(0., min(1., float(self.volume))))
                    self._engine.say(text)
                    self._engine.runAndWait()
                except Exception as exc:
                    self.error = str(exc)
                finally:
                    self._engine = None
                    self.status = "Speech unavailable" if self.error else "Ready"
        threading.Thread(target=worker, daemon=True, name="EyeSpeak-Speech").start()
    def stop(self):
        engine = self._engine
        if engine:
            try: engine.stop()
            except Exception: pass
        self.status = "Stopped"
