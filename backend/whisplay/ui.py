#!/usr/bin/env python3
"""
Whisplay Demo UI - Test display and audio controls
"""

import sys
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser
import threading

from .display_client import DisplayClient
from .audio_client import AudioClient


class WhisplayUI:
    def __init__(self, host):
        self.host = host
        self.display = None
        self.audio = None
        self.text_bg_color = 0x0000  # Track text background color
        self.text_fg_color = 0xFFFF  # Track text foreground color (white)

        self.root = tk.Tk()
        self.root.title(f"Whisplay Control - {host}")
        self.root.geometry("600x600")

        self._build_ui()

    def _build_ui(self):
        # Connection frame
        conn_frame = ttk.LabelFrame(self.root, text="Connection", padding=10)
        conn_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(conn_frame, text="IP:").pack(side="left")
        self.ip_entry = ttk.Entry(conn_frame, width=15)
        self.ip_entry.pack(side="left", padx=5)
        self.ip_entry.insert(0, self.host)

        self.connect_btn = ttk.Button(conn_frame, text="Connect", command=self._toggle_connect)
        self.connect_btn.pack(side="left", padx=5)

        self.status_label = ttk.Label(conn_frame, text="Disconnected")
        self.status_label.pack(side="left", padx=10)

        # Display frame
        disp_frame = ttk.LabelFrame(self.root, text="Display", padding=10)
        disp_frame.pack(fill="x", padx=10, pady=5)

        # Fill color
        fill_row = ttk.Frame(disp_frame)
        fill_row.pack(fill="x", pady=2)
        ttk.Label(fill_row, text="Fill:").pack(side="left")
        self.fill_btn = ttk.Button(fill_row, text="Choose Color", command=self._fill_color)
        self.fill_btn.pack(side="left", padx=5)
        ttk.Button(fill_row, text="Red", command=lambda: self._fill(0xF800)).pack(side="left")
        ttk.Button(fill_row, text="Green", command=lambda: self._fill(0x07E0)).pack(side="left")
        ttk.Button(fill_row, text="Blue", command=lambda: self._fill(0x001F)).pack(side="left")
        ttk.Button(fill_row, text="Black", command=lambda: self._fill(0x0000)).pack(side="left")

        # Text input row
        text_row = ttk.Frame(disp_frame)
        text_row.pack(fill="x", pady=2)
        ttk.Label(text_row, text="Text:").pack(side="left")
        self.text_entry = ttk.Entry(text_row, width=30)
        self.text_entry.pack(side="left", padx=5)
        ttk.Label(text_row, text="Size:").pack(side="left")
        self.font_size_var = tk.IntVar(value=20)
        ttk.Spinbox(text_row, from_=8, to=72, width=4, textvariable=self.font_size_var).pack(side="left", padx=2)

        # Text color/write row
        text_btn_row = ttk.Frame(disp_frame)
        text_btn_row.pack(fill="x", pady=2)
        self.fg_canvas = tk.Canvas(text_btn_row, width=16, height=16, bg="#FFFFFF", highlightthickness=1)
        self.fg_canvas.pack(side="left", padx=2)
        ttk.Button(text_btn_row, text="FG Color", command=self._pick_text_fg).pack(side="left", padx=2)
        self.bg_canvas = tk.Canvas(text_btn_row, width=16, height=16, bg="#000000", highlightthickness=1)
        self.bg_canvas.pack(side="left", padx=2)
        ttk.Button(text_btn_row, text="BG Color", command=self._pick_text_bg).pack(side="left", padx=2)
        ttk.Button(text_btn_row, text="Write", command=self._write_text).pack(side="left", padx=10)

        # Backlight
        bl_row = ttk.Frame(disp_frame)
        bl_row.pack(fill="x", pady=2)
        ttk.Label(bl_row, text="Backlight:").pack(side="left")
        self.backlight_var = tk.IntVar(value=50)
        self.backlight_scale = ttk.Scale(bl_row, from_=0, to=100, variable=self.backlight_var,
                                          command=lambda _: self._set_backlight())
        self.backlight_scale.pack(side="left", fill="x", expand=True, padx=5)

        # RGB LED frame (Note: R channel has hardware issue, only G/B work)
        rgb_frame = ttk.LabelFrame(self.root, text="LED (G/B only)", padding=10)
        rgb_frame.pack(fill="x", padx=10, pady=5)

        self.rgb_r = tk.IntVar(value=0)  # Keep for API but don't show slider
        self.rgb_g = tk.IntVar(value=0)
        self.rgb_b = tk.IntVar(value=0)

        for label, var in [("G", self.rgb_g), ("B", self.rgb_b)]:
            row = ttk.Frame(rgb_frame)
            row.pack(fill="x")
            ttk.Label(row, text=label, width=3).pack(side="left")
            ttk.Scale(row, from_=0, to=255, variable=var,
                      command=lambda _: self._set_rgb()).pack(side="left", fill="x", expand=True)

        # Audio frame
        audio_frame = ttk.LabelFrame(self.root, text="Audio", padding=10)
        audio_frame.pack(fill="x", padx=10, pady=5)

        # TTS
        tts_row = ttk.Frame(audio_frame)
        tts_row.pack(fill="x", pady=2)
        ttk.Label(tts_row, text="TTS:").pack(side="left")
        self.tts_entry = ttk.Entry(tts_row, width=30)
        self.tts_entry.pack(side="left", padx=5)
        self.tts_entry.insert(0, "Hello world")
        ttk.Button(tts_row, text="Speak", command=self._speak).pack(side="left")

        # Volume
        vol_row = ttk.Frame(audio_frame)
        vol_row.pack(fill="x", pady=2)
        ttk.Label(vol_row, text="Volume:").pack(side="left")
        self.volume_var = tk.IntVar(value=80)
        ttk.Scale(vol_row, from_=0, to=100, variable=self.volume_var,
                  command=lambda _: self._set_volume()).pack(side="left", fill="x", expand=True, padx=5)

        # Play file
        file_row = ttk.Frame(audio_frame)
        file_row.pack(fill="x", pady=2)
        ttk.Button(file_row, text="Play WAV File", command=self._play_file).pack(side="left")
        ttk.Button(file_row, text="Stop", command=self._stop_audio).pack(side="left", padx=5)

        # Button events log
        log_frame = ttk.LabelFrame(self.root, text="Button Events", padding=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.log_text = tk.Text(log_frame, height=8, state="disabled")
        self.log_text.pack(fill="both", expand=True)

    def _log(self, msg):
        self.log_text.config(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _toggle_connect(self):
        if self.display:
            self._disconnect()
        else:
            self._connect()

    def _connect(self):
        host = self.ip_entry.get().strip()
        if not host:
            self._log("Error: IP address is empty")
            return
        try:
            self.display = DisplayClient(host).connect()
            self.display.on_button_press(lambda: self.root.after(0, lambda: self._log("Button PRESSED")))
            self.display.on_button_release(lambda: self.root.after(0, lambda: self._log("Button RELEASED")))
            self._log(f"Display connected to {host}")
        except Exception as e:
            self._log(f"Display connection failed: {e}")

        try:
            self.audio = AudioClient(host).connect()
            self._log(f"Audio connected to {host}")
        except Exception as e:
            self._log(f"Audio not available: {e}")

        if self.display or self.audio:
            self.status_label.config(text="Connected" if self.display else "Audio Only")
            self.connect_btn.config(text="Disconnect")

    def _disconnect(self):
        if self.display:
            self.display.disconnect()
            self.display = None
        if self.audio:
            self.audio.disconnect()
            self.audio = None
        try:
            self.status_label.config(text="Disconnected")
            self.connect_btn.config(text="Connect")
            self._log("Disconnected")
        except tk.TclError:
            pass  # Window already destroyed

    def _fill(self, color):
        self.text_bg_color = color  # Remember for text background
        if self.display:
            self.display.fill(color)

    def _fill_color(self):
        color = colorchooser.askcolor(title="Choose Fill Color")
        if color[0]:
            r, g, b = [int(c) for c in color[0]]
            rgb565 = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
            self._fill(rgb565)

    def _pick_text_bg(self):
        color = colorchooser.askcolor(title="Choose Text Background")
        if color[0]:
            r, g, b = [int(c) for c in color[0]]
            self.text_bg_color = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
            self.bg_canvas.config(bg=color[1])

    def _pick_text_fg(self):
        color = colorchooser.askcolor(title="Choose Text Color")
        if color[0]:
            r, g, b = [int(c) for c in color[0]]
            self.text_fg_color = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
            self.fg_canvas.config(bg=color[1])

    def _write_text(self):
        if self.display:
            text = self.text_entry.get()
            # Convert literal \n to actual newlines
            text = text.replace("\\n", "\n")
            font_size = self.font_size_var.get()
            self.display.write(text, font_size=font_size, fg=self.text_fg_color, bg=self.text_bg_color)

    def _set_backlight(self):
        if self.display:
            self.display.backlight(self.backlight_var.get())

    def _set_rgb(self):
        if self.display:
            self.display.rgb(self.rgb_r.get(), self.rgb_g.get(), self.rgb_b.get())

    def _speak(self):
        if self.audio:
            text = self.tts_entry.get()
            threading.Thread(target=lambda: self.audio.speak(text), daemon=True).start()

    def _set_volume(self):
        if self.audio:
            self.audio.volume(self.volume_var.get())

    def _play_file(self):
        if self.audio:
            path = filedialog.askopenfilename(filetypes=[("WAV files", "*.wav")])
            if path:
                threading.Thread(target=lambda: self.audio.play_file(path), daemon=True).start()

    def _stop_audio(self):
        if self.audio:
            self.audio.stop()

    def run(self):
        self.root.mainloop()
        self._disconnect()


if __name__ == "__main__":
    host = sys.argv[1] if len(sys.argv) > 1 else "10.12.194.1"
    print(f"Connecting to {host}...")
    WhisplayUI(host).run()
