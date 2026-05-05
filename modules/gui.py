"""
gui.py - JARVIS Floating UI
A sleek, draggable always-on-top assistant window for Windows 11.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import time
import sys
import os
from datetime import datetime

from modules.voice import VoiceModule
from modules.camera import CameraModule
from modules.assistant_core import AssistantCore


# ─── Color Palette (Windows 11 inspired dark glass) ───────────────────────────
COLORS = {
    "bg_dark":      "#0d1117",
    "bg_panel":     "#161b22",
    "bg_input":     "#21262d",
    "bg_message":   "#1c2128",
    "accent":       "#58a6ff",
    "accent_dim":   "#1f6feb",
    "success":      "#3fb950",
    "warning":      "#d29922",
    "danger":       "#f85149",
    "text_primary": "#e6edf3",
    "text_muted":   "#8b949e",
    "border":       "#30363d",
    "user_bubble":  "#1f6feb",
    "ai_bubble":    "#21262d",
    "glow":         "#388bfd",
}

FONT_MONO = ("Consolas", 10)
FONT_UI   = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI Semibold", 10)
FONT_TITLE = ("Segoe UI Light", 13)


class AssistantGUI:
    """Main floating GUI window for JARVIS."""

    def __init__(self, core: AssistantCore):
        self.core = core
        self.root = tk.Tk()
        self._setup_window()
        self._build_ui()
        self._init_modules()
        self._start_clock()

    # ─── Window Setup ─────────────────────────────────────────────────────────

    def _setup_window(self):
        """Configure the main window."""
        self.root.title("JARVIS Assistant")
        self.root.geometry("420x680+50+50")
        self.root.minsize(380, 500)
        self.root.configure(bg=COLORS["bg_dark"])
        self.root.attributes("-topmost", True)       # Always on top
        self.root.attributes("-alpha", 0.97)          # Slight transparency
        self.root.overrideredirect(False)

        # Custom title bar drag
        self._drag_x = 0
        self._drag_y = 0

        # Protocol
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Style for ttk widgets
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TScrollbar", background=COLORS["bg_panel"],
                        troughcolor=COLORS["bg_dark"], borderwidth=0)

    # ─── UI Construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        """Build all UI components."""
        self._build_header()
        self._build_status_bar()
        self._build_chat_area()
        self._build_controls()
        self._build_input_area()

    def _build_header(self):
        """Title bar with name and controls."""
        header = tk.Frame(self.root, bg=COLORS["bg_panel"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)

        # Draggable
        header.bind("<ButtonPress-1>", self._drag_start)
        header.bind("<B1-Motion>", self._drag_move)

        # Logo/Name
        tk.Label(
            header, text="⬡  JARVIS",
            bg=COLORS["bg_panel"], fg=COLORS["accent"],
            font=FONT_TITLE, padx=16
        ).pack(side="left", pady=10)

        # Time label
        self.time_label = tk.Label(
            header, text="", bg=COLORS["bg_panel"],
            fg=COLORS["text_muted"], font=FONT_MONO
        )
        self.time_label.pack(side="right", padx=12)

        # Minimize / close buttons
        btn_close = tk.Button(
            header, text="✕", bg=COLORS["bg_panel"],
            fg=COLORS["text_muted"], font=("Segoe UI", 10),
            bd=0, cursor="hand2", activebackground=COLORS["danger"],
            activeforeground="white", command=self._on_close
        )
        btn_close.pack(side="right", padx=4)

        btn_min = tk.Button(
            header, text="─", bg=COLORS["bg_panel"],
            fg=COLORS["text_muted"], font=("Segoe UI", 10),
            bd=0, cursor="hand2", activebackground=COLORS["bg_input"],
            activeforeground=COLORS["text_primary"],
            command=self.root.iconify
        )
        btn_min.pack(side="right", padx=4)

        # Separator line
        sep = tk.Frame(self.root, bg=COLORS["border"], height=1)
        sep.pack(fill="x")

    def _build_status_bar(self):
        """Animated status indicator row."""
        bar = tk.Frame(self.root, bg=COLORS["bg_dark"], pady=6)
        bar.pack(fill="x", padx=12)

        self.status_dot = tk.Label(
            bar, text="●", bg=COLORS["bg_dark"],
            fg=COLORS["text_muted"], font=("Segoe UI", 12)
        )
        self.status_dot.pack(side="left")

        self.status_label = tk.Label(
            bar, text="Idle — type a message or enable voice",
            bg=COLORS["bg_dark"], fg=COLORS["text_muted"],
            font=FONT_UI
        )
        self.status_label.pack(side="left", padx=6)

        # Camera indicator
        self.cam_indicator = tk.Label(
            bar, text="📷 OFF", bg=COLORS["bg_dark"],
            fg=COLORS["text_muted"], font=("Segoe UI", 9)
        )
        self.cam_indicator.pack(side="right")

    def _build_chat_area(self):
        """Scrollable chat message area."""
        chat_frame = tk.Frame(self.root, bg=COLORS["bg_dark"])
        chat_frame.pack(fill="both", expand=True, padx=10, pady=4)

        # Canvas + scrollbar for custom chat bubbles
        self.chat_canvas = tk.Canvas(
            chat_frame, bg=COLORS["bg_dark"], bd=0,
            highlightthickness=0
        )
        scrollbar = ttk.Scrollbar(
            chat_frame, orient="vertical", command=self.chat_canvas.yview
        )
        self.chat_canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.chat_canvas.pack(side="left", fill="both", expand=True)

        # Inner frame for messages
        self.chat_inner = tk.Frame(self.chat_canvas, bg=COLORS["bg_dark"])
        self.canvas_window = self.chat_canvas.create_window(
            (0, 0), window=self.chat_inner, anchor="nw"
        )

        self.chat_inner.bind("<Configure>", self._on_chat_resize)
        self.chat_canvas.bind("<Configure>", self._on_canvas_resize)
        self.chat_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Welcome message
        self._add_message(
            "Hello! I'm JARVIS, your local AI assistant.\n"
            "You can type commands, or enable voice with the 🎤 button.\n"
            "Try: 'open notepad', 'take a screenshot', or just chat!",
            sender="assistant"
        )

    def _build_controls(self):
        """Toggle buttons row: voice, camera."""
        controls = tk.Frame(self.root, bg=COLORS["bg_panel"], pady=8)
        controls.pack(fill="x")

        sep = tk.Frame(self.root, bg=COLORS["border"], height=1)
        sep.pack(fill="x")

        # Voice toggle
        self.voice_active = False
        self.voice_btn = tk.Button(
            controls,
            text="🎤  Voice: OFF",
            bg=COLORS["bg_input"], fg=COLORS["text_muted"],
            font=FONT_UI, bd=0, padx=14, pady=6, cursor="hand2",
            activebackground=COLORS["accent_dim"],
            activeforeground="white",
            command=self._toggle_voice
        )
        self.voice_btn.pack(side="left", padx=(12, 6))

        # Camera toggle
        self.camera_active = False
        self.cam_btn = tk.Button(
            controls,
            text="📷  Camera: OFF",
            bg=COLORS["bg_input"], fg=COLORS["text_muted"],
            font=FONT_UI, bd=0, padx=14, pady=6, cursor="hand2",
            activebackground=COLORS["accent_dim"],
            activeforeground="white",
            command=self._toggle_camera
        )
        self.cam_btn.pack(side="left", padx=6)

        # Clear chat
        clear_btn = tk.Button(
            controls,
            text="🗑",
            bg=COLORS["bg_input"], fg=COLORS["text_muted"],
            font=FONT_UI, bd=0, padx=10, pady=6, cursor="hand2",
            activebackground=COLORS["danger"],
            activeforeground="white",
            command=self._clear_chat
        )
        clear_btn.pack(side="right", padx=12)

    def _build_input_area(self):
        """Text input box with send button."""
        sep = tk.Frame(self.root, bg=COLORS["border"], height=1)
        sep.pack(fill="x")

        input_frame = tk.Frame(self.root, bg=COLORS["bg_panel"], pady=10)
        input_frame.pack(fill="x", padx=10)

        self.input_var = tk.StringVar()
        self.input_field = tk.Entry(
            input_frame,
            textvariable=self.input_var,
            bg=COLORS["bg_input"], fg=COLORS["text_primary"],
            insertbackground=COLORS["accent"],
            font=FONT_UI, bd=0, relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            highlightcolor=COLORS["accent"]
        )
        self.input_field.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        self.input_field.bind("<Return>", self._on_send)
        self.input_field.insert(0, "Ask me anything...")
        self.input_field.bind("<FocusIn>", self._clear_placeholder)
        self.input_field.bind("<FocusOut>", self._restore_placeholder)

        send_btn = tk.Button(
            input_frame, text="Send",
            bg=COLORS["accent_dim"], fg="white",
            font=FONT_BOLD, bd=0, padx=16, pady=8, cursor="hand2",
            activebackground=COLORS["accent"],
            activeforeground="white",
            command=self._on_send
        )
        send_btn.pack(side="right")

        # Suggestions row
        self.suggestion_frame = tk.Frame(self.root, bg=COLORS["bg_dark"])
        self.suggestion_frame.pack(fill="x", padx=10, pady=(0, 6))
        self._refresh_suggestions()

    # ─── Message Bubbles ──────────────────────────────────────────────────────

    def _add_message(self, text: str, sender: str = "assistant"):
        """Add a chat bubble to the conversation."""
        is_user = sender == "user"

        container = tk.Frame(self.chat_inner, bg=COLORS["bg_dark"], pady=3)
        container.pack(fill="x", padx=6)

        # Timestamp
        ts = datetime.now().strftime("%H:%M")

        if is_user:
            # Right-aligned user bubble
            inner = tk.Frame(container, bg=COLORS["bg_dark"])
            inner.pack(anchor="e")

            tk.Label(
                inner, text=ts, bg=COLORS["bg_dark"],
                fg=COLORS["text_muted"], font=("Segoe UI", 8)
            ).pack(anchor="e")

            bubble = tk.Label(
                inner, text=text,
                bg=COLORS["user_bubble"], fg="white",
                font=FONT_UI, wraplength=260,
                justify="left", padx=12, pady=8,
                relief="flat"
            )
            bubble.pack(anchor="e")
        else:
            # Left-aligned AI bubble
            inner = tk.Frame(container, bg=COLORS["bg_dark"])
            inner.pack(anchor="w")

            header_row = tk.Frame(inner, bg=COLORS["bg_dark"])
            header_row.pack(anchor="w")

            tk.Label(
                header_row, text="⬡ JARVIS",
                bg=COLORS["bg_dark"], fg=COLORS["accent"],
                font=("Segoe UI Semibold", 8)
            ).pack(side="left")

            tk.Label(
                header_row, text=f"  {ts}",
                bg=COLORS["bg_dark"], fg=COLORS["text_muted"],
                font=("Segoe UI", 8)
            ).pack(side="left")

            bubble = tk.Label(
                inner, text=text,
                bg=COLORS["ai_bubble"], fg=COLORS["text_primary"],
                font=FONT_UI, wraplength=280,
                justify="left", padx=12, pady=8,
                relief="flat"
            )
            bubble.pack(anchor="w")

        # Scroll to bottom
        self.root.after(50, self._scroll_to_bottom)

    def _scroll_to_bottom(self):
        self.chat_canvas.yview_moveto(1.0)

    def _on_chat_resize(self, event):
        self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all"))

    def _on_canvas_resize(self, event):
        self.chat_canvas.itemconfig(self.canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        self.chat_canvas.yview_scroll(-1 * (event.delta // 120), "units")

    # ─── Input Handling ───────────────────────────────────────────────────────

    def _clear_placeholder(self, event):
        if self.input_var.get() == "Ask me anything...":
            self.input_field.delete(0, "end")
            self.input_field.config(fg=COLORS["text_primary"])

    def _restore_placeholder(self, event):
        if not self.input_var.get():
            self.input_field.insert(0, "Ask me anything...")
            self.input_field.config(fg=COLORS["text_muted"])

    def _on_send(self, event=None):
        """Handle text input submission."""
        text = self.input_var.get().strip()
        if not text or text == "Ask me anything...":
            return

        self.input_field.delete(0, "end")
        self._add_message(text, sender="user")
        self._update_status("processing")

        # Process in background to keep UI responsive
        threading.Thread(
            target=self._process_and_respond, args=(text,), daemon=True
        ).start()

    def _process_and_respond(self, text: str):
        """Process command and show response."""
        response = self.core.process_command(text)
        self.root.after(0, lambda: self._add_message(response, sender="assistant"))
        self.root.after(0, lambda: self._update_status("listening" if self.voice_active else "idle"))

        # Speak if voice is on
        if self.voice_active and self.voice_module.tts_available():
            self.voice_module.speak(response)

        # Refresh suggestions
        self.root.after(500, self._refresh_suggestions)

    # ─── Status Updates ───────────────────────────────────────────────────────

    def _update_status(self, status: str):
        """Update status indicator with animated dot color."""
        status_map = {
            "idle":           ("Idle", COLORS["text_muted"]),
            "listening":      ("Listening for wake word...", COLORS["success"]),
            "awake":          ("Awake — speak your command", COLORS["accent"]),
            "processing":     ("Processing...", COLORS["warning"]),
            "speaking":       ("Speaking...", COLORS["accent"]),
            "mic_unavailable":("Mic unavailable (install SpeechRecognition)", COLORS["danger"]),
        }
        label, color = status_map.get(status, ("Ready", COLORS["text_muted"]))

        def _update():
            self.status_label.config(text=label)
            self.status_dot.config(fg=color)

        self.root.after(0, _update)

    def _animate_dot(self):
        """Pulse the status dot when processing."""
        pass  # Could add animation here

    # ─── Voice Controls ───────────────────────────────────────────────────────

    def _toggle_voice(self):
        if self.voice_active:
            self.voice_active = False
            self.voice_module.stop_listening()
            self.voice_btn.config(
                text="🎤  Voice: OFF",
                bg=COLORS["bg_input"], fg=COLORS["text_muted"]
            )
            self._update_status("idle")
        else:
            if not self.voice_module.is_available():
                self._add_message(
                    "Voice recognition not available.\n"
                    "Install: pip install SpeechRecognition pyaudio\n"
                    "On Windows: pip install pyaudio",
                    sender="assistant"
                )
                return
            self.voice_active = True
            self.voice_module.start_listening()
            self.voice_btn.config(
                text="🎤  Voice: ON",
                bg=COLORS["accent_dim"], fg="white"
            )
            self._update_status("listening")
            self._add_message(
                "Voice enabled! Say 'Hey JARVIS' followed by your command.",
                sender="assistant"
            )

    def _on_voice_command(self, text: str):
        """Called when voice module detects a command."""
        self.root.after(0, lambda: self._add_message(text, sender="user"))
        response = self.core.process_command(text)
        self.root.after(0, lambda: self._add_message(response, sender="assistant"))
        self.voice_module.speak(response)
        self.root.after(0, lambda: self._update_status("listening"))

    def _on_voice_status(self, status: str):
        """Called by voice module with status updates."""
        self.root.after(0, lambda: self._update_status(status))

    # ─── Camera Controls ──────────────────────────────────────────────────────

    def _toggle_camera(self):
        if self.camera_active:
            self.camera_active = False
            self.camera_module.stop()
            self.cam_btn.config(
                text="📷  Camera: OFF",
                bg=COLORS["bg_input"], fg=COLORS["text_muted"]
            )
            self.cam_indicator.config(text="📷 OFF", fg=COLORS["text_muted"])
        else:
            if not self.camera_module.is_available():
                self._add_message(
                    "Camera not available.\n"
                    "Install: pip install opencv-python",
                    sender="assistant"
                )
                return
            success = self.camera_module.start()
            if success:
                self.camera_active = True
                self.cam_btn.config(
                    text="📷  Camera: ON",
                    bg=COLORS["accent_dim"], fg="white"
                )
                self.cam_indicator.config(text="📷 ON", fg=COLORS["success"])
                self._add_message(
                    "Camera enabled. I'll greet you when I see your face!",
                    sender="assistant"
                )
            else:
                self._add_message("Could not access webcam.", sender="assistant")

    def _on_face_detected(self):
        """Called when a face is detected by camera module."""
        hour = datetime.now().hour
        greeting = "Good morning" if hour < 12 else ("Good afternoon" if hour < 17 else "Good evening")
        msg = f"{greeting}! I see you're here. How can I help?"

        self.root.after(0, lambda: self._add_message(msg, sender="assistant"))
        self.root.after(0, lambda: self.cam_indicator.config(text="📷 👤", fg=COLORS["success"]))

        if self.voice_active and self.voice_module.tts_available():
            self.voice_module.speak(msg)

    def _on_face_lost(self):
        """Called when a face is no longer detected."""
        self.root.after(0, lambda: self.cam_indicator.config(text="📷 ON", fg=COLORS["success"]))

    # ─── Suggestions ─────────────────────────────────────────────────────────

    def _refresh_suggestions(self):
        """Update quick-action suggestion chips."""
        for widget in self.suggestion_frame.winfo_children():
            widget.destroy()

        # Default + learned suggestions
        defaults = ["What time is it?", "Take screenshot", "Open notepad", "System info"]
        learned = self.core.get_suggestions()[:2]
        chips = (learned + defaults)[:4]

        for chip_text in chips:
            btn = tk.Button(
                self.suggestion_frame,
                text=chip_text,
                bg=COLORS["bg_input"], fg=COLORS["text_muted"],
                font=("Segoe UI", 8), bd=0,
                padx=8, pady=4, cursor="hand2",
                activebackground=COLORS["accent_dim"],
                activeforeground="white",
                command=lambda t=chip_text: self._send_suggestion(t)
            )
            btn.pack(side="left", padx=(0, 4))

    def _send_suggestion(self, text: str):
        self.input_var.set(text)
        self._on_send()

    def _clear_chat(self):
        """Remove all chat bubbles."""
        for widget in self.chat_inner.winfo_children():
            widget.destroy()
        self.core.conversation_history.clear()
        self._add_message("Chat cleared. Ready for new commands!", sender="assistant")

    # ─── Clock ────────────────────────────────────────────────────────────────

    def _start_clock(self):
        self._tick()

    def _tick(self):
        self.time_label.config(text=datetime.now().strftime("%H:%M"))
        self.root.after(10000, self._tick)

    # ─── Dragging ─────────────────────────────────────────────────────────────

    def _drag_start(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _drag_move(self, event):
        dx = event.x - self._drag_x
        dy = event.y - self._drag_y
        x = self.root.winfo_x() + dx
        y = self.root.winfo_y() + dy
        self.root.geometry(f"+{x}+{y}")

    # ─── Module Init ──────────────────────────────────────────────────────────

    def _init_modules(self):
        """Initialize voice and camera modules."""
        self.voice_module = VoiceModule(
            on_command_cb=self._on_voice_command,
            on_status_cb=self._on_voice_status
        )

        self.camera_module = CameraModule(
            on_face_detected_cb=self._on_face_detected,
            on_face_lost_cb=self._on_face_lost
        )

        # Wire core callbacks
        self.core.set_callbacks(
            status_cb=self._update_status,
            response_cb=lambda text, src: self._add_message(text, sender=src)
        )

    # ─── Lifecycle ────────────────────────────────────────────────────────────

    def _on_close(self):
        """Clean shutdown."""
        self.camera_module.stop()
        self.voice_module.stop_listening()
        self.core.shutdown()
        self.root.destroy()

    def run(self):
        """Start the Tkinter event loop."""
        self.root.mainloop()
