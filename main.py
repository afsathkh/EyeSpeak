"""EyeSpeak accessible eye-controlled communication desktop application."""
from __future__ import annotations
import time
import importlib.util
import tkinter as tk
from tkinter import ttk, messagebox

_REQUIRED = ("cv2", "mediapipe", "numpy", "PIL", "pyttsx3")
_MISSING = [name for name in _REQUIRED if importlib.util.find_spec(name) is None]
if _MISSING:
    if __name__ == "__main__":
        _notice = tk.Tk(); _notice.withdraw()
        messagebox.showerror("EyeSpeak dependencies missing",
            "Install the project dependencies with:\n\npython -m pip install -r requirements.txt\n\nMissing: " + ", ".join(_MISSING))
        _notice.destroy()
    raise SystemExit("EyeSpeak dependencies missing: " + ", ".join(_MISSING))

from PIL import Image, ImageTk

from calibration import GazeCalibration
from eye_tracking import EyeTracker
from sentence_builder import SentenceBuilder
from settings import load_settings, save_settings
from text_to_speech import SpeechEngine
from ui_components import BG, PANEL, PANEL2, TEXT, MUTED, ACCENT, BLUE, configure
from virtual_keyboard import KEY_ROWS, PHRASES

class EyeSpeakApp:
    def __init__(self, root):
        self.root = root; self.settings = load_settings()
        self.calibration = GazeCalibration(); self.builder = SentenceBuilder()
        self.tracker = EyeTracker(self.settings["camera_index"])
        self.speech = SpeechEngine(self.settings["speech_rate"], self.settings["volume"])
        self.buttons = []; self._photo = None; self._smooth = None; self._highlighted = None
        self.uppercase = True
        self._dwell_widget = None; self._dwell_start = None; self._locked_widget = None
        self._last_selection = 0.; self._calibration_window = None; self._closing = False
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(80, self._tick)

    def _build(self):
        self.root.title("EyeSpeak — Eye-Controlled Communication")
        self.root.geometry("1280x850"); self.root.minsize(1020, 700)
        configure(self.root, self.settings)
        outer = ttk.Frame(self.root, padding=(20, 16)); outer.pack(fill="both", expand=True)
        header = ttk.Frame(outer); header.pack(fill="x", pady=(0, 14))
        ttk.Label(header, text="◉  EyeSpeak", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="EYE-CONTROLLED COMMUNICATION", foreground=MUTED).pack(side="left", padx=18, pady=(8,0))
        self.cam_status = ttk.Label(header, text="● Webcam stopped", foreground=MUTED); self.cam_status.pack(side="right", padx=8)
        self.track_status = ttk.Label(header, text="● Not tracking", foreground=MUTED); self.track_status.pack(side="right", padx=8)
        scroll_host = ttk.Frame(outer); scroll_host.pack(fill="both", expand=True)
        self.scroll_canvas = tk.Canvas(scroll_host, bg=BG, highlightthickness=0, borderwidth=0)
        scrollbar = ttk.Scrollbar(scroll_host, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=scrollbar.set)
        self.scroll_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        content = ttk.Frame(self.scroll_canvas)
        self._content_window = self.scroll_canvas.create_window((0, 0), window=content, anchor="nw")
        content.bind("<Configure>", lambda _e: self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all")))
        self.scroll_canvas.bind("<Configure>", lambda e: self.scroll_canvas.itemconfigure(self._content_window, width=e.width))
        self.root.bind_all("<MouseWheel>", self._wheel_scroll)
        self.root.bind_all("<Button-4>", lambda _e: self.scroll_canvas.yview_scroll(-3, "units"))
        self.root.bind_all("<Button-5>", lambda _e: self.scroll_canvas.yview_scroll(3, "units"))
        body = ttk.Frame(content); body.pack(fill="x", expand=False)
        left = ttk.Frame(body); left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        right = ttk.Frame(body, style="Panel.TFrame", padding=14, width=350); right.pack(side="right", fill="y"); right.pack_propagate(False)

        top = ttk.Frame(left); top.pack(fill="x", pady=(0, 12))
        preview = ttk.Frame(top, style="Panel.TFrame", padding=12); preview.pack(side="left", fill="both", expand=True)
        ttk.Label(preview, text="LIVE EYE TRACKING", style="Heading.TLabel").pack(anchor="w")
        self.video = tk.Label(preview, text="Start eye tracking to connect your webcam", bg="#080d16", fg=MUTED,
                              font=("Segoe UI", 11), width=46, height=11)
        self.video.pack(fill="both", expand=True, pady=(8, 8))
        self.gaze_label = ttk.Label(preview, text="Gaze: —     Face: waiting", style="Muted.TLabel"); self.gaze_label.pack(anchor="w")
        controls = ttk.Frame(top, style="Panel.TFrame", padding=12); controls.pack(side="right", fill="y", padx=(12,0))
        ttk.Label(controls, text="TRACKING", style="Heading.TLabel").pack(anchor="w", pady=(0,10))
        ttk.Button(controls, text="Start eye tracking", style="Accent.TButton", command=self.start_tracking).pack(fill="x", pady=3)
        ttk.Button(controls, text="Stop eye tracking", command=self.stop_tracking).pack(fill="x", pady=3)
        ttk.Button(controls, text="Calibrate gaze", command=self.start_calibration).pack(fill="x", pady=3)
        ttk.Button(controls, text="Settings", command=self.open_settings).pack(fill="x", pady=3)
        self.cal_status = ttk.Label(controls, text="Calibration incomplete", foreground="#ffc56d", wraplength=185)
        self.cal_status.pack(anchor="w", pady=(13,5))
        ttk.Label(controls, text="DWELL PROGRESS", style="Muted.TLabel").pack(anchor="w", pady=(8,3))
        self.progress = ttk.Progressbar(controls, maximum=100, length=185); self.progress.pack(fill="x")
        self.dwell_text = ttk.Label(controls, text="Look at a key to begin", style="Muted.TLabel", wraplength=185)
        self.dwell_text.pack(anchor="w", pady=5)
        self.live_gaze = ttk.Label(controls, text="Current gaze: —", style="Muted.TLabel", wraplength=185); self.live_gaze.pack(anchor="w", pady=3)

        keyboard = ttk.Frame(left, style="Panel.TFrame", padding=12); keyboard.pack(fill="both", expand=True)
        kh = ttk.Frame(keyboard, style="Panel.TFrame"); kh.pack(fill="x")
        ttk.Label(kh, text="VIRTUAL KEYBOARD", style="Heading.TLabel").pack(side="left")
        ttk.Label(kh, text="Gaze + dwell", style="Muted.TLabel").pack(side="right")
        for row in KEY_ROWS:
            line = ttk.Frame(keyboard, style="Panel.TFrame"); line.pack(fill="x", expand=True, pady=3)
            line.columnconfigure(0, weight=1)
            for i, key in enumerate(row):
                w = ttk.Button(line, text=("⌫  Backspace" if key == "Backspace" else "↵  Enter" if key == "Enter" else "▱  Space" if key == "Space" else key),
                               style="Keyboard.TButton", command=lambda k=key: self.press(k))
                w.pack(side="left", fill="both", expand=True, padx=3, ipady=6 if self.settings.get("large_keyboard") else 4)
                self.buttons.append((w, key))

        ttk.Label(right, text="YOUR MESSAGE", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(right, text="Your selected letters and words appear here.", style="Muted.TLabel", wraplength=300).pack(anchor="w", pady=(3,8))
        self.text = tk.Text(right, height=5, wrap="word", bg=PANEL2, fg=TEXT, insertbackground=ACCENT,
                            relief="flat", font=("Segoe UI", 19), padx=12, pady=10, state="disabled")
        self.text.pack(fill="x", pady=(0,8))
        row = ttk.Frame(right, style="Panel.TFrame"); row.pack(fill="x", pady=(0,15))
        ttk.Button(row, text="Speak message", style="Accent.TButton", command=self.speak).pack(side="left", fill="x", expand=True, padx=(0,4))
        ttk.Button(row, text="Stop speech", style="Danger.TButton", command=self.speech.stop).pack(side="left", fill="x", expand=True, padx=(4,0))
        ttk.Label(right, text="QUICK COMMUNICATION", style="Heading.TLabel").pack(anchor="w", pady=(0,7))
        phrases = ttk.Frame(right, style="Panel.TFrame"); phrases.pack(fill="both", expand=True)
        for i, phrase in enumerate(PHRASES):
            b = ttk.Button(phrases, text=phrase, command=lambda p=phrase: self.choose_phrase(p))
            b.grid(row=i//2, column=i%2, sticky="ew", padx=3, pady=3, ipady=4)
            self.buttons.append((b, "phrase:"+phrase))
        phrases.columnconfigure(0, weight=1); phrases.columnconfigure(1, weight=1)
        self.speech_label = ttk.Label(right, text="Speech: Ready", foreground=ACCENT); self.speech_label.pack(anchor="w", pady=(10,0))
        ttk.Label(content, text="Approximate webcam gaze estimation • For communication support, not medical-grade eye tracking", foreground=MUTED).pack(anchor="w", pady=(8,0))

    def start_tracking(self):
        if not self.settings.get("tracking_enabled", True):
            self.track_status.config(text="● Tracking disabled", foreground="#ffc56d"); return
        self.tracker.camera_index = self.settings["camera_index"]
        self.tracker.start(); self.track_status.config(text="● Connecting…", foreground=BLUE)
    def stop_tracking(self):
        self.tracker.stop(); self.track_status.config(text="● Not tracking", foreground=MUTED)
        self.cam_status.config(text="● Webcam stopped", foreground=MUTED)
        self.video.config(image="", text="Start eye tracking to connect your webcam"); self._photo = None
        self._reset_dwell()
    def _set_text(self):
        self.text.configure(state="normal"); self.text.delete("1.0", "end"); self.text.insert("1.0", self.builder.text)
        self.text.configure(state="disabled")
    def press(self, key):
        if key == "Speak": self.speak(); return
        if key == "Case":
            self.uppercase = not self.uppercase
            for widget, value in self.buttons:
                if len(value) == 1 and value.isalpha(): widget.configure(text=value if self.uppercase else value.lower())
            return
        if len(key) == 1 and key.isalpha(): key = key.upper() if self.uppercase else key.lower()
        self.builder.add(key); self._set_text()

    def _wheel_scroll(self, event):
        if event.widget.winfo_toplevel() is not self.root:
            return
        if event.delta:
            self.scroll_canvas.yview_scroll(-int(event.delta / 120), "units")
        return "break"
    def choose_phrase(self, phrase):
        self.builder.replace(phrase); self._set_text(); self.speak()
    def speak(self):
        self.speech.rate = self.settings["speech_rate"]; self.speech.volume = self.settings["volume"]
        self.speech.speak(self.builder.text)

    def start_calibration(self):
        if not self.tracker.running: self.start_tracking()
        self.root.after(600, self._open_calibration)
    def _open_calibration(self):
        if self._closing: return
        if self.tracker.error:
            messagebox.showerror("Webcam unavailable", self.tracker.error, parent=self.root); return
        win = tk.Toplevel(self.root); self._calibration_window = win
        win.title("EyeSpeak calibration"); win.configure(bg=BG); win.transient(self.root)
        self.root.update_idletasks(); x, y = self.root.winfo_rootx(), self.root.winfo_rooty()
        width, height = self.root.winfo_width(), self.root.winfo_height()
        win.geometry(f"{width}x{height}+{x}+{y}"); win.grab_set()
        canvas = tk.Canvas(win, bg=BG, highlightthickness=0); canvas.pack(fill="both", expand=True)
        canvas.create_text(width//2, 55, text="CALIBRATE YOUR GAZE", fill=TEXT, font=("Segoe UI", 22, "bold"))
        canvas.create_text(width//2, 90, text="Keep your head comfortable and look at each target until it advances.", fill=MUTED, font=("Segoe UI", 12))
        fractions = [(0.16,.20),(.50,.18),(.84,.20),(.84,.78),(.50,.82),(.16,.78),(.50,.50)]
        features=[]; points=[]; idx=[0]; samples=[]; began=[0.]
        target=canvas.create_oval(0,0,0,0,fill=ACCENT,outline="white",width=3)
        label=canvas.create_text(width//2,height-44,text="Waiting for face…",fill=TEXT,font=("Segoe UI",12))
        def show_target():
            if idx[0] >= len(fractions):
                try: self.calibration.fit(features, points)
                except Exception as exc:
                    messagebox.showerror("Calibration failed", str(exc), parent=win); win.destroy(); return
                self.cal_status.config(text="Calibration Complete", foreground=ACCENT); win.destroy(); return
            fx, fy=fractions[idx[0]]; px, py=fx*width, fy*height
            canvas.coords(target,px-18,py-18,px+18,py+18)
            canvas.itemconfigure(label,text=f"Target {idx[0]+1} of {len(fractions)} — look at the dot")
            samples.clear(); began[0]=time.monotonic(); collect(px,py)
        def collect(px,py):
            if not win.winfo_exists(): return
            frame=self.tracker.get_frame()
            if frame.feature: samples.append(frame.feature)
            if time.monotonic()-began[0] < 1.25:
                win.after(50,lambda:collect(px,py)); return
            if len(samples)>=5:
                features.append(tuple(__import__('numpy').median(samples,axis=0))); points.append((px,py)); idx[0]+=1
                canvas.itemconfigure(label,text="Good — next target"); win.after(250,show_target)
            else:
                samples.clear(); began[0]=time.monotonic(); canvas.itemconfigure(label,text="Please face the camera; trying this target again…")
                win.after(50,lambda:collect(px,py))
        show_target()
        win.protocol("WM_DELETE_WINDOW",win.destroy)

    def _reset_dwell(self):
        self._dwell_widget=None; self._dwell_start=None; self.progress["value"]=0
        self.dwell_text.config(text="Look at a key to begin")

    def _set_highlight(self, widget):
        if widget is self._highlighted: return
        if self._highlighted:
            old_value = next((value for candidate, value in self.buttons if candidate is self._highlighted), "")
            try: self._highlighted.configure(style="Keyboard.TButton" if not old_value.startswith("phrase:") else "TButton")
            except tk.TclError: pass
        self._highlighted = widget
        if widget:
            try: widget.configure(style="Focus.TButton")
            except tk.TclError: self._highlighted = None
    def _hit(self,x,y):
        for widget, value in self.buttons:
            try:
                if widget.winfo_ismapped():
                    wx,wy=widget.winfo_rootx(),widget.winfo_rooty()
                    if wx<=x<=wx+widget.winfo_width() and wy<=y<=wy+widget.winfo_height(): return widget,value
            except tk.TclError: pass
        return None,None
    def _gaze_interaction(self, feature):
        # Smooth landmark jitter with an exponential moving average (all four iris features).
        if self._smooth is None:
            self._smooth = tuple(feature)
        else:
            alpha = .28
            self._smooth = tuple(alpha * new + (1.0-alpha) * old for old, new in zip(self._smooth, feature))
        feature = self._smooth
        point=self.calibration.project(feature)
        if point is None: return
        sensitivity=float(self.settings["gaze_sensitivity"])
        # Calibration points are local coordinates; sensitivity expands/contracts around center.
        cx=self.root.winfo_width()/2; cy=self.root.winfo_height()/2
        x=self.root.winfo_rootx()+cx+(point[0]-cx)*sensitivity
        y=self.root.winfo_rooty()+cy+(point[1]-cy)*sensitivity
        self.live_gaze.config(text=f"Current gaze: {int(point[0])}, {int(point[1])}")
        widget,value=self._hit(x,y)
        self._set_highlight(widget)
        if widget is self._locked_widget:
            self._reset_dwell(); return
        if widget is None:
            self._reset_dwell(); self._locked_widget=None; return
        if widget is not self._dwell_widget:
            self._dwell_widget=widget; self._dwell_start=time.monotonic()
        elapsed=time.monotonic()-self._dwell_start
        required=max(.5,min(5.,float(self.settings["dwell_seconds"])))
        self.progress["value"]=min(100,elapsed/required*100)
        self.dwell_text.config(text=f"Looking at {value.replace('phrase:','')} — {max(0,required-elapsed):.1f}s")
        if elapsed>=required and time.monotonic()-self._last_selection>0.75:
            self._last_selection=time.monotonic(); self._locked_widget=widget
            if value.startswith("phrase:"): self.choose_phrase(value[7:])
            else: self.press(value)
            self._reset_dwell()

    def _tick(self):
        if self._closing: return
        frame=self.tracker.get_frame()
        if self.tracker.running:
            if self.tracker.error:
                self.cam_status.config(text="● Webcam error",foreground="#ff7f86")
                self.track_status.config(text="● Tracking unavailable",foreground="#ff7f86")
            else:
                opening = frame.message == "Loading face tracking…"
                self.cam_status.config(text="● Connecting…" if opening else "● Webcam connected",foreground=BLUE if opening else ACCENT)
                self.track_status.config(text="● Tracking active",foreground=ACCENT)
                if frame.image is not None:
                    rgb=__import__('cv2').cvtColor(frame.image,__import__('cv2').COLOR_BGR2RGB)
                    im=Image.fromarray(rgb)
                    im.thumbnail((max(180, self.video.winfo_width()-16), max(130, self.video.winfo_height()-10)))
                    self._photo=ImageTk.PhotoImage(im)
                    self.video.config(image=self._photo,text="")
                self.gaze_label.config(text=f"{frame.message}   •   {'Face found' if frame.face_detected else 'Face not detected'}")
                if frame.feature and self.calibration.calibrated:
                    self._gaze_interaction(frame.feature)
                elif not frame.feature:
                    self._smooth = None
                    self._set_highlight(None)
                    self._reset_dwell()
                elif not self.calibration.calibrated:
                    self.dwell_text.config(text="Calibrate gaze to enable selection")
        else:
            self.track_status.config(text="● Not tracking",foreground=MUTED)
            if self.tracker.error:
                self.cam_status.config(text="● Webcam unavailable",foreground="#ff7f86")
        self.speech_label.config(text=f"Speech: {self.speech.status}" + (f" — {self.speech.error}" if self.speech.error else ""))
        self.root.after(80,self._tick)

    def open_settings(self):
        win=tk.Toplevel(self.root); win.title("EyeSpeak Settings"); win.configure(bg=BG); win.transient(self.root); win.grab_set()
        win.geometry("480x610")
        panel=ttk.Frame(win,style="Panel.TFrame",padding=20); panel.pack(fill="both",expand=True,padx=15,pady=15)
        ttk.Label(panel,text="SETTINGS",style="Heading.TLabel").pack(anchor="w",pady=(0,10))
        dwell=tk.DoubleVar(value=self.settings["dwell_seconds"]); rate=tk.IntVar(value=self.settings["speech_rate"])
        volume=tk.DoubleVar(value=self.settings["volume"]); camera=tk.IntVar(value=self.settings["camera_index"])
        enabled=tk.BooleanVar(value=self.settings["tracking_enabled"]); sensitivity=tk.DoubleVar(value=self.settings["gaze_sensitivity"])
        large=tk.BooleanVar(value=self.settings.get("large_keyboard", False))
        contrast=tk.BooleanVar(value=self.settings.get("high_contrast", False))
        font_scale=tk.DoubleVar(value=self.settings.get("font_scale", 1.0))
        def slider(label,var,lo,hi):
            ttk.Label(panel,text=label,style="Muted.TLabel").pack(anchor="w",pady=(8,0)); ttk.Scale(panel,from_=lo,to=hi,variable=var,orient="horizontal").pack(fill="x")
        slider("Dwell duration (seconds)",dwell,.7,3.0); slider("Speech rate",rate,100,240); slider("Speech volume",volume,0,1); slider("Gaze sensitivity",sensitivity,.7,1.3); slider("Application font size",font_scale,.9,1.5)
        line=ttk.Frame(panel,style="Panel.TFrame"); line.pack(fill="x",pady=8)
        ttk.Label(line,text="Webcam index",style="Muted.TLabel").pack(side="left")
        ttk.Spinbox(line,from_=0,to=8,textvariable=camera,width=5).pack(side="right")
        ttk.Checkbutton(panel,text="Enable eye tracking",variable=enabled).pack(anchor="w",pady=5)
        ttk.Checkbutton(panel,text="Large virtual keyboard",variable=large).pack(anchor="w",pady=5)
        ttk.Checkbutton(panel,text="High-contrast colors",variable=contrast).pack(anchor="w",pady=5)
        def reset_calibration():
            self.calibration = GazeCalibration(); self._smooth = None
            self.cal_status.config(text="Calibration incomplete", foreground="#ffc56d")
        ttk.Button(panel,text="Reset calibration",command=reset_calibration).pack(fill="x",pady=4)
        def save():
            was_running=self.tracker.running
            self.settings.update(camera_index=int(camera.get()),dwell_seconds=float(dwell.get()),speech_rate=int(rate.get()),volume=float(volume.get()),tracking_enabled=bool(enabled.get()),gaze_sensitivity=float(sensitivity.get()),large_keyboard=bool(large.get()),high_contrast=bool(contrast.get()),font_scale=float(font_scale.get()))
            save_settings(self.settings)
            configure(self.root, self.settings)
            self.scroll_canvas.configure(bg="#000000" if contrast.get() else BG)
            self.text.configure(bg="#171717" if contrast.get() else PANEL2,
                               fg="#ffffff" if contrast.get() else TEXT,
                               insertbackground="#ffff00" if contrast.get() else ACCENT,
                               font=("Segoe UI", int(19*self.settings["font_scale"])))
            self.video.configure(bg="#000000" if contrast.get() else "#080d16")
            for widget, value in self.buttons:
                if not value.startswith("phrase:"):
                    widget.configure(style="Keyboard.TButton", padding=(16,13) if large.get() else (12,9))
            if was_running and (camera.get()!=self.tracker.camera_index or not enabled.get()): self.stop_tracking()
            win.destroy()
        ttk.Button(panel,text="Save settings",style="Accent.TButton",command=save).pack(fill="x",pady=(8,0))

    def close(self):
        self._closing=True
        try:
            if self._calibration_window and self._calibration_window.winfo_exists(): self._calibration_window.destroy()
        except tk.TclError: pass
        self.tracker.stop(); self.speech.stop(); save_settings(self.settings); self.root.destroy()

def main():
    root=tk.Tk(); EyeSpeakApp(root); root.mainloop()

if __name__ == "__main__": main()
