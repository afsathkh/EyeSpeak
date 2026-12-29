"""Shared dark palette and accessible ttk styling."""
BG = "#0b1220"; PANEL = "#121d2e"; PANEL2 = "#19263a"; TEXT = "#edf4ff"
MUTED = "#9aabc0"; ACCENT = "#5ce0bb"; BLUE = "#71a7ff"; RED = "#ff7f86"

def configure(root, settings=None):
    from tkinter import ttk
    settings = settings or {}
    contrast = bool(settings.get("high_contrast", False))
    scale = float(settings.get("font_scale", 1.0))
    large = bool(settings.get("large_keyboard", False))
    bg, panel, panel2 = ("#000000", "#090909", "#171717") if contrast else (BG, PANEL, PANEL2)
    fg, muted = ("#ffffff", "#eeee00") if contrast else (TEXT, MUTED)
    accent = "#ffff00" if contrast else ACCENT
    root.configure(bg=bg)
    style = ttk.Style(root); style.theme_use("clam")
    base = max(9, int(10 * scale))
    style.configure("TFrame", background=bg)
    style.configure("Panel.TFrame", background=panel)
    style.configure("TLabel", background=bg, foreground=fg, font=("Segoe UI", base))
    style.configure("Panel.TLabel", background=panel, foreground=fg)
    style.configure("Muted.TLabel", background=panel, foreground=muted)
    style.configure("Title.TLabel", background=bg, foreground=fg, font=("Segoe UI", int(22*scale), "bold"))
    style.configure("Heading.TLabel", background=panel, foreground=fg, font=("Segoe UI", int(12*scale), "bold"))
    pad = (16, 13) if large else (12, 9)
    style.configure("TButton", background=panel2, foreground=fg, padding=pad,
                    borderwidth=0, font=("Segoe UI", base, "bold"))
    style.map("TButton", background=[("active", "#293b54"), ("disabled", "#172233")])
    style.configure("Keyboard.TButton", background=panel2, foreground=fg, padding=pad,
                    borderwidth=0, font=("Segoe UI", base + (3 if large else 1), "bold"))
    style.configure("Focus.TButton", background=accent, foreground="#000000" if contrast else "#061512",
                    padding=pad, borderwidth=2, relief="solid", font=("Segoe UI", base + (3 if large else 1), "bold"))
    style.map("Focus.TButton", background=[("active", accent)])
    style.configure("Accent.TButton", background="#1c796b" if not contrast else "#ffff00", foreground="black" if contrast else "white")
    style.map("Accent.TButton", background=[("active", "#238f7d" if not contrast else "#eeee00")])
    style.configure("Danger.TButton", background="#60353d" if not contrast else "#ff4c4c", foreground="white")
    style.configure("TScale", background=panel, troughcolor=panel2)
    style.configure("Horizontal.TProgressbar", background=accent, troughcolor=panel2, borderwidth=0)
