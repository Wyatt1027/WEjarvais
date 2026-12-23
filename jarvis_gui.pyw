"""JARVIS desktop HUD for the existing local voice assistant.

Place this file in the same folder as jarvis.py and its Kokoro model files.
It launches jarvis.py as a child process and displays its console events without
modifying the assistant's voice/memory pipeline.
"""
from __future__ import annotations

import math
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

HERE = Path(__file__).resolve().parent
ASSISTANT_SCRIPT = HERE / "jarvis.py"

# Visual theme
BG = "#050D19"
PANEL = "#0A1929"
PANEL_ALT = "#0D2034"
LINE = "#173A53"
CYAN = "#48E8FF"
BLUE = "#398CFF"
MAGENTA = "#D46BFF"
GREEN = "#55F2BD"
AMBER = "#FFC96B"
RED = "#FF647D"
TEXT = "#D8F2FC"
MUTED = "#7897AB"
DIM = "#34566D"
FONT = "Segoe UI"
MONO = "Consolas"


class OrbitDisplay(tk.Canvas):
    """Animated sci-fi core; animation reflects app state, not mic amplitude."""

    def __init__(self, master: tk.Misc, **kwargs):
        super().__init__(master, bg=BG, highlightthickness=0, **kwargs)
        self.state = "offline"
        self.phase = 0.0
        self.bind("<Configure>", lambda _event: self.redraw())
        self.after(50, self.animate)

    def set_state(self, state: str) -> None:
        self.state = state
        self.redraw()

    def animate(self) -> None:
        self.phase = (self.phase + (3.0 if self.state in {"listening", "thinking", "speaking"} else 1.0)) % 360
        self.redraw()
        self.after(50, self.animate)

    def redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 300)
        h = max(self.winfo_height(), 300)
        cx, cy = w / 2, h / 2 - 4
        radius = min(w, h) * 0.265
        active = self.state in {"listening", "transcribing", "thinking", "speaking", "awake"}
        accent = MAGENTA if self.state == "thinking" else (GREEN if self.state == "speaking" else CYAN)
        pulse = 0.5 + 0.5 * math.sin(math.radians(self.phase * 2.0))
        glow = 7 + 7 * pulse if active else 4 + 3 * pulse

        # Subtle targeting grid.
        for offset in (-180, -120, -60, 0, 60, 120, 180):
            self.create_line(cx + offset, 24, cx + offset, h - 24, fill="#0A2032")
        self.create_line(24, cy, w - 24, cy, fill="#0A2032")
        self.create_line(cx, 24, cx, h - 24, fill="#0A2032")

        # Outer measurement rings.
        for r, color, width, dash in [
            (radius + 58, "#153A53", 1, (2, 7)),
            (radius + 43, "#1A4D67", 1, (3, 5)),
            (radius + 25, "#16415A", 1, (2, 4)),
            (radius - 10, "#1B5870", 1, None),
        ]:
            self.create_oval(cx-r, cy-r, cx+r, cy+r, outline=color, width=width, dash=dash)

        # Fine radial ticks.
        for i in range(72):
            angle = math.radians(i * 5 - 90)
            inner = radius + (37 if i % 6 else 31)
            outer = radius + (45 if i % 6 else 54)
            x1, y1 = cx + math.cos(angle) * inner, cy + math.sin(angle) * inner
            x2, y2 = cx + math.cos(angle) * outer, cy + math.sin(angle) * outer
            self.create_line(x1, y1, x2, y2, fill="#2B7890" if i % 6 == 0 else "#173F58", width=2 if i % 6 == 0 else 1)

        # Rotating arc segments.
        for idx, (r, extent, color, width) in enumerate([
            (radius + 17, 72, accent, 3),
            (radius + 31, 42, BLUE, 2),
            (radius + 45, 25, MAGENTA, 2),
        ]):
            start = self.phase * (1 if idx % 2 == 0 else -0.72) + idx * 113
            self.create_arc(cx-r, cy-r, cx+r, cy+r, start=start, extent=extent,
                            style="arc", outline=color, width=width)
            self.create_arc(cx-r, cy-r, cx+r, cy+r, start=start+180, extent=extent * 0.55,
                            style="arc", outline=color, width=width)

        # Core glow and glass-like rings.
        core_r = radius - 20
        self.create_oval(cx-core_r-glow, cy-core_r-glow, cx+core_r+glow, cy+core_r+glow,
                         outline="#14516D", width=2)
        self.create_oval(cx-core_r, cy-core_r, cx+core_r, cy+core_r,
                         fill="#071A2A", outline=accent, width=2)
        self.create_oval(cx-core_r+11, cy-core_r+11, cx+core_r-11, cy+core_r-11,
                         outline="#1F607B", width=1)
        self.create_oval(cx-8, cy-8, cx+8, cy+8, fill=accent, outline="")
        self.create_oval(cx-3, cy-3, cx+3, cy+3, fill="#E8FCFF", outline="")

        self.create_text(cx, cy - 34, text="J.A.R.V.I.S", fill=TEXT,
                         font=(FONT, 19, "bold"))
        self.create_text(cx, cy + 8, text="LOCAL INTELLIGENCE", fill=CYAN,
                         font=(MONO, 8, "bold"))
        self.create_text(cx, cy + 32, text="VOICE INTERFACE", fill=MUTED,
                         font=(MONO, 8))

        # Small orbit markers.
        for i, col in [(0, CYAN), (1, MAGENTA), (2, BLUE)]:
            angle = math.radians(self.phase * (0.45 if i != 1 else -0.35) + i * 120)
            rr = radius + 31 + (i * 7)
            x, y = cx + math.cos(angle) * rr, cy + math.sin(angle) * rr
            self.create_oval(x-3, y-3, x+3, y+3, fill=col, outline="")

        self.create_text(cx, cy + radius + 92, text="LOCAL CORE  /  OLLAMA  /  WHISPER  /  KOKORO",
                         fill="#55788E", font=(MONO, 8))


class JarvisDashboard:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("J.A.R.V.I.S. | Local Interface")
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        window_w = min(1360, max(1100, screen_w - 80))
        window_h = min(900, max(720, screen_h - 100))
        self.root.geometry(f"{window_w}x{window_h}")
        self.root.minsize(min(1080, max(900, screen_w - 40)), min(680, max(620, screen_h - 50)))
        self.root.configure(bg=BG)

        self.events: queue.Queue[tuple] = queue.Queue()
        self.process: subprocess.Popen[str] | None = None
        self.process_lock = threading.Lock()
        self.launching = False
        self.closing = False
        self.stop_requested = False
        self.state = "offline"
        self.started_at: float | None = None

        self.status_var = tk.StringVar(value="SYSTEM OFFLINE")
        self.status_detail_var = tk.StringVar(value="Press START ASSISTANT to initialize the local voice core.")
        self.clock_var = tk.StringVar(value="--:--:--")
        self.transcript_var = tk.StringVar(value="Awaiting voice activity")
        self.uptime_var = tk.StringVar(value="SESSION  --:--")

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(100, self.process_events)
        self.root.after(250, self.update_clock)
        self._set_state("offline", "Press START ASSISTANT to initialize the local voice core.")

    def _build_ui(self) -> None:
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True, padx=18, pady=14)
        shell.grid_columnconfigure(0, weight=1)
        shell.grid_rowconfigure(2, weight=1)

        # Header
        header = tk.Frame(shell, bg=BG, height=68)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.pack_propagate(False)
        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left", fill="y")
        tk.Label(brand, text="J.A.R.V.I.S", bg=BG, fg=CYAN,
                 font=(FONT, 22, "bold")).pack(anchor="w")
        tk.Label(brand, text="JUST A RATHER VERY INTELLIGENT SYSTEM  /  DESKTOP HUD",
                 bg=BG, fg=MUTED, font=(MONO, 8)).pack(anchor="w", pady=(1, 0))

        head_right = tk.Frame(header, bg=BG)
        head_right.pack(side="right", fill="y")
        tk.Label(head_right, textvariable=self.clock_var, bg=BG, fg=TEXT,
                 font=(MONO, 16, "bold")).pack(anchor="e", pady=(5, 1))
        tk.Label(head_right, text="LOCAL SESSION  •  WINDOWS", bg=BG, fg=MUTED,
                 font=(MONO, 8)).pack(anchor="e")

        self.status_pill = tk.Label(header, textvariable=self.status_var, bg="#132A3D", fg=MUTED,
                                    font=(MONO, 9, "bold"), padx=14, pady=8)
        self.status_pill.pack(side="right", padx=(0, 28), pady=12)

        self._rule(shell).grid(row=1, column=0, sticky="ew")

        # Main three-column workspace
        body = tk.Frame(shell, bg=BG)
        body.grid(row=2, column=0, sticky="nsew", pady=14)
        body.grid_columnconfigure(0, minsize=230, weight=0)
        body.grid_columnconfigure(1, weight=1, minsize=430)
        body.grid_columnconfigure(2, minsize=300, weight=0)
        body.grid_rowconfigure(0, weight=1)

        self.left = self._panel(body)
        self.left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.center = self._panel(body)
        self.center.grid(row=0, column=1, sticky="nsew", padx=6)
        self.right = self._panel(body)
        self.right.grid(row=0, column=2, sticky="nsew", padx=(12, 0))

        self._build_system_panel()
        self._build_core_panel()
        self._build_conversation_panel()

        # Footer
        self._rule(shell).grid(row=3, column=0, sticky="ew")
        footer = tk.Frame(shell, bg=BG, height=66)
        footer.grid(row=4, column=0, sticky="ew", pady=(12, 0))
        footer.grid_propagate(False)
        controls = tk.Frame(footer, bg=BG)
        controls.pack(side="left", fill="y")
        self.start_btn = self._button(controls, "▶  START ASSISTANT", self.start_assistant,
                                      bg="#0C4256", fg=CYAN, active="#11617A")
        self.start_btn.pack(side="left", padx=(0, 8), pady=8)
        self.stop_btn = self._button(controls, "■  STOP", self.stop_assistant,
                                     bg="#382334", fg="#FF91A5", active="#593044", disabled=True)
        self.stop_btn.pack(side="left", padx=8, pady=8)
        clear_btn = self._button(controls, "CLEAR DISPLAY", self.clear_display,
                                 bg=PANEL_ALT, fg=MUTED, active="#18334A")
        clear_btn.pack(side="left", padx=8, pady=8)

        hint = tk.Frame(footer, bg=BG)
        hint.pack(side="right", fill="y")
        tk.Label(hint, text="VOICE COMMANDS", bg=BG, fg=CYAN,
                 font=(MONO, 8, "bold")).pack(anchor="e", pady=(9, 2))
        tk.Label(hint, text="Say ‘Jarvis’ to wake  •  ‘dismissed’ to sleep  •  ‘Jarvis, goodbye’ to exit",
                 bg=BG, fg=MUTED, font=(FONT, 9)).pack(anchor="e")

    def _rule(self, parent: tk.Widget) -> tk.Frame:
        return tk.Frame(parent, bg=LINE, height=1)

    def _panel(self, parent: tk.Widget) -> tk.Frame:
        return tk.Frame(parent, bg=PANEL, highlightbackground=LINE, highlightthickness=1)

    def _section_title(self, parent: tk.Widget, title: str, code: str = "") -> None:
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", padx=14, pady=(14, 12))
        tk.Label(row, text=title, bg=PANEL, fg=CYAN,
                 font=(MONO, 9, "bold")).pack(side="left")
        if code:
            tk.Label(row, text=code, bg=PANEL, fg=DIM,
                     font=(MONO, 8)).pack(side="right")

    def _system_card(self, parent: tk.Widget, title: str, value: str, detail: str) -> dict:
        card = tk.Frame(parent, bg=PANEL_ALT, highlightbackground="#14334B", highlightthickness=1)
        card.pack(fill="x", padx=12, pady=5)
        top = tk.Frame(card, bg=PANEL_ALT)
        top.pack(fill="x", padx=11, pady=(10, 3))
        dot = tk.Label(top, text="●", bg=PANEL_ALT, fg=DIM, font=(FONT, 9))
        dot.pack(side="right")
        tk.Label(top, text=title, bg=PANEL_ALT, fg=MUTED,
                 font=(MONO, 8, "bold")).pack(side="left")
        tk.Label(card, text=value, bg=PANEL_ALT, fg=TEXT,
                 font=(FONT, 11, "bold")).pack(anchor="w", padx=11)
        tk.Label(card, text=detail, bg=PANEL_ALT, fg="#638298",
                 font=(MONO, 7)).pack(anchor="w", padx=11, pady=(2, 10))
        return {"dot": dot, "card": card}

    def _build_system_panel(self) -> None:
        self._section_title(self.left, "CORE SYSTEMS", "01 / 04")
        self.sys_cards = {}
        self.sys_cards["llm"] = self._system_card(self.left, "LANGUAGE ENGINE", "Qwen3  •  4B Instruct", "OLLAMA / LOCAL INFERENCE")
        self.sys_cards["stt"] = self._system_card(self.left, "SPEECH RECOGNITION", "Whisper  •  base.en", "FASTER-WHISPER / CPU")
        self.sys_cards["tts"] = self._system_card(self.left, "VOICE SYNTHESIS", "Daniel  •  bm_daniel", "KOKORO-ONNX / en-GB")
        self.sys_cards["mem"] = self._system_card(self.left, "PERSISTENT MEMORY", "memory.json", "LOCAL CONVERSATION + FACTS")

        sep = tk.Frame(self.left, bg=LINE, height=1)
        sep.pack(fill="x", padx=12, pady=(15, 12))
        tk.Label(self.left, text="SESSION TELEMETRY", bg=PANEL, fg=CYAN,
                 font=(MONO, 8, "bold")).pack(anchor="w", padx=14)
        self.uptime_label = tk.Label(self.left, textvariable=self.uptime_var, bg=PANEL,
                                     fg=TEXT, font=(MONO, 10))
        self.uptime_label.pack(anchor="w", padx=14, pady=(8, 2))
        tk.Label(self.left, text="PROCESS STATE", bg=PANEL, fg=MUTED,
                 font=(MONO, 7)).pack(anchor="w", padx=14)
        self.process_state_label = tk.Label(self.left, text="NOT STARTED", bg=PANEL,
                                            fg=DIM, font=(MONO, 9, "bold"))
        self.process_state_label.pack(anchor="w", padx=14, pady=(3, 12))

    def _build_core_panel(self) -> None:
        title = tk.Frame(self.center, bg=PANEL)
        title.pack(fill="x", padx=16, pady=(14, 0))
        tk.Label(title, text="NEURAL INTERFACE", bg=PANEL, fg=CYAN,
                 font=(MONO, 9, "bold")).pack(side="left")
        tk.Label(title, text="LIVE SYSTEM VISUALIZATION", bg=PANEL, fg=DIM,
                 font=(MONO, 7)).pack(side="right")

        self.orbit = OrbitDisplay(self.center)
        self.orbit.pack(fill="both", expand=True, padx=8, pady=(0, 0))

        state_box = tk.Frame(self.center, bg="#081725", highlightbackground=LINE, highlightthickness=1)
        state_box.pack(fill="x", padx=16, pady=(0, 16))
        tk.Label(state_box, textvariable=self.status_detail_var, bg="#081725", fg=TEXT,
                 font=(FONT, 10, "bold"), pady=9).pack()

    def _build_conversation_panel(self) -> None:
        self._section_title(self.right, "LIVE CONVERSATION", "02 / 04")
        tk.Label(self.right, text="LATEST TRANSCRIPTION", bg=PANEL, fg=MUTED,
                 font=(MONO, 7, "bold")).pack(anchor="w", padx=14)
        tk.Label(self.right, textvariable=self.transcript_var, bg=PANEL_ALT, fg=TEXT,
                 font=(FONT, 9), wraplength=250, justify="left", anchor="w", padx=9, pady=9,
                 height=3).pack(fill="x", padx=12, pady=(5, 12))

        tk.Frame(self.right, bg=LINE, height=1).pack(fill="x", padx=12, pady=(0, 10))
        feed_head = tk.Frame(self.right, bg=PANEL)
        feed_head.pack(fill="x", padx=14, pady=(0, 5))
        tk.Label(feed_head, text="MESSAGE STREAM", bg=PANEL, fg=CYAN,
                 font=(MONO, 8, "bold")).pack(side="left")
        tk.Label(feed_head, text="LOCAL", bg=PANEL, fg=DIM,
                 font=(MONO, 7)).pack(side="right")

        text_frame = tk.Frame(self.right, bg=PANEL_ALT)
        text_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.chat = tk.Text(text_frame, bg="#071522", fg=TEXT, insertbackground=CYAN,
                            relief="flat", wrap="word", padx=10, pady=10,
                            font=(FONT, 9), state="disabled", spacing1=3, spacing3=8,
                            highlightthickness=0)
        scroll = tk.Scrollbar(text_frame, command=self.chat.yview,
                              bg=PANEL_ALT, troughcolor="#071522", activebackground=CYAN,
                              relief="flat", width=8)
        self.chat.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.chat.pack(side="left", fill="both", expand=True)
        self.chat.tag_configure("user", foreground=CYAN, font=(FONT, 9, "bold"))
        self.chat.tag_configure("assistant", foreground=GREEN, font=(FONT, 9, "bold"))
        self.chat.tag_configure("body", foreground=TEXT, font=(FONT, 9))
        self.chat.tag_configure("time", foreground=DIM, font=(MONO, 7))
        self.chat.tag_configure("system", foreground=AMBER, font=(MONO, 8))
        self._chat_write("SYSTEM", "Interface initialized. Start the assistant to begin.", "system")

    def _button(self, parent: tk.Widget, label: str, command, *, bg: str, fg: str,
                active: str, disabled: bool = False) -> tk.Button:
        return tk.Button(parent, text=label, command=command, bg=bg, fg=fg,
                         activebackground=active, activeforeground=TEXT,
                         disabledforeground="#476174", relief="flat", bd=0,
                         font=(MONO, 9, "bold"), padx=14, pady=10,
                         cursor="hand2", state="disabled" if disabled else "normal")

    def _chat_write(self, who: str, message: str, tag: str) -> None:
        stamp = time.strftime("%H:%M:%S")
        self.chat.configure(state="normal")
        self.chat.insert("end", f"{stamp}  ", "time")
        self.chat.insert("end", f"{who}\n", tag)
        self.chat.insert("end", f"{message}\n\n", "body")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _activity(self, message: str) -> None:
        self._chat_write("SYSTEM", message, "system")

    def clear_display(self) -> None:
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.configure(state="disabled")
        self.transcript_var.set("Awaiting voice activity")
        self._activity("Display cleared. Assistant memory was not changed.")

    def _set_state(self, state: str, detail: str | None = None) -> None:
        self.state = state
        labels = {
            "offline": ("SYSTEM OFFLINE", DIM),
            "booting": ("INITIALIZING", AMBER),
            "calibrating": ("CALIBRATING AUDIO", AMBER),
            "standby": ("STANDBY  /  LISTENING", GREEN),
            "listening": ("VOICE DETECTED", CYAN),
            "transcribing": ("TRANSCRIBING", CYAN),
            "thinking": ("PROCESSING REQUEST", MAGENTA),
            "speaking": ("JARVIS SPEAKING", GREEN),
            "awake": ("ACTIVE SESSION", GREEN),
            "stopping": ("SHUTTING DOWN", AMBER),
            "error": ("SYSTEM ERROR", RED),
        }
        label, color = labels.get(state, ("SYSTEM", MUTED))
        self.status_var.set(label)
        self.status_pill.configure(fg=color, bg="#132A3D")
        if detail:
            self.status_detail_var.set(detail)
        self.orbit.set_state(state)
        self.process_state_label.configure(text=state.upper().replace("_", " "), fg=color)
        is_running = state not in {"offline", "error"}
        for key, card in self.sys_cards.items():
            card["dot"].configure(fg=GREEN if is_running else DIM)

    def start_assistant(self) -> None:
        if self.launching or self.closing:
            return
        with self.process_lock:
            if self.process is not None and self.process.poll() is None:
                return
        if not ASSISTANT_SCRIPT.exists():
            messagebox.showerror("Jarvis script not found",
                                 "jarvis.py must be in the same folder as jarvis_gui.py.\n\n"
                                 f"Expected: {ASSISTANT_SCRIPT}")
            return

        self.launching = True
        self.stop_requested = False
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.started_at = time.monotonic()
        self._set_state("booting", "Launching your existing Jarvis voice assistant...")
        self._activity("Starting local assistant process.")
        threading.Thread(target=self._launch_worker, daemon=True).start()

    def _launch_worker(self) -> None:
        try:
            env = os.environ.copy()
            env["PYTHONUNBUFFERED"] = "1"
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            proc = subprocess.Popen(
                [sys.executable, "-u", str(ASSISTANT_SCRIPT)],
                cwd=str(HERE),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                env=env,
                creationflags=flags,
            )
            with self.process_lock:
                self.process = proc
            self.events.put(("started", proc.pid))
            if self.closing or self.stop_requested:
                try:
                    proc.terminate()
                except OSError:
                    pass
            assert proc.stdout is not None
            for raw_line in proc.stdout:
                line = raw_line.strip()
                if line:
                    self.events.put(("line", line))
            return_code = proc.wait()
            self.events.put(("exited", return_code))
        except Exception as exc:
            self.events.put(("launch_error", str(exc)))
        finally:
            with self.process_lock:
                self.process = None

    def stop_assistant(self) -> None:
        self.stop_requested = True
        with self.process_lock:
            proc = self.process
        if proc is None:
            if self.launching:
                self._set_state("stopping", "Stopping assistant startup...")
            return
        if proc.poll() is None:
            self._set_state("stopping", "Stopping the assistant process...")
            self.stop_btn.configure(state="disabled")
            threading.Thread(target=self._terminate_worker, args=(proc,), daemon=True).start()

    def _terminate_worker(self, proc: subprocess.Popen[str]) -> None:
        try:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)
        except Exception as exc:
            self.events.put(("launch_error", f"Could not stop assistant cleanly: {exc}"))

    def process_events(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "started":
                    self.launching = False
                    self._activity(f"Assistant process online  •  PID {event[1]}")
                    if self.closing or self.stop_requested:
                        self.stop_assistant()
                elif kind == "line":
                    self.handle_output(event[1])
                elif kind == "exited":
                    code = event[1]
                    self.launching = False
                    self.start_btn.configure(state="normal")
                    self.stop_btn.configure(state="disabled")
                    if code == 0 or self.stop_requested or self.closing:
                        if not self.closing:
                            self._set_state("offline", "Assistant stopped. Press START ASSISTANT to relaunch.")
                            self._activity("Assistant process stopped.")
                    else:
                        self._set_state("error", f"Assistant exited with code {code}. Check the message stream for details.")
                        self._activity(f"Assistant process exited with code {code}.")
                    self.started_at = None
                    if self.closing:
                        self.root.destroy()
                        return
                elif kind == "launch_error":
                    self.launching = False
                    self.start_btn.configure(state="normal")
                    self.stop_btn.configure(state="disabled")
                    self._set_state("error", "The assistant could not be started. See the message stream.")
                    self._activity(event[1])
                    if self.closing:
                        self.root.destroy()
                        return
        except queue.Empty:
            pass
        if self.started_at is not None and self.process is not None:
            elapsed = max(0, int(time.monotonic() - self.started_at))
            self.uptime_var.set(f"SESSION  {elapsed // 60:02d}:{elapsed % 60:02d}")
        self.root.after(100, self.process_events)

    def handle_output(self, line: str) -> None:
        lower = line.lower()
        if "loading..." in lower:
            self._set_state("booting", "Loading the local language, speech, and voice components...")
            self._activity("Loading local AI and audio components.")
        elif "stay quiet" in lower:
            self._set_state("calibrating", "Measuring room noise. Keep quiet briefly while the microphone calibrates.")
        elif "mic threshold" in lower:
            self._set_state("standby", "Online. Say ‘Jarvis’ followed by your request.")
            self._activity("Microphone calibrated. Waiting for wake word.")
        elif lower.startswith("listening"):
            self._set_state("listening", "Microphone active. Listening for speech...")
        elif "working out what you said" in lower:
            self._set_state("transcribing", "Converting speech to text with Whisper...")
        elif lower.startswith("heard:"):
            heard = line.split(":", 1)[1].strip()
            self.transcript_var.set(heard or "Speech detected")
            if heard:
                self._set_state("transcribing", "Speech captured. Checking the wake word and request...")
        elif lower.startswith("you said:"):
            utterance = line.split(":", 1)[1].strip()
            self.transcript_var.set(utterance or "Speech captured")
            if utterance:
                self._chat_write("YOU", utterance, "user")
        elif "thinking..." in lower:
            self._set_state("thinking", "Sending your request to the local Qwen model...")
        elif "making the voice" in lower:
            self._set_state("speaking", "Generating the spoken response with Kokoro...")
        elif lower.startswith("jarvis:"):
            answer = line.split(":", 1)[1].strip()
            if answer:
                self._chat_write("JARVIS", answer, "assistant")
            self._set_state("speaking", "Jarvis is delivering the response...")
        elif "your turn" in lower:
            self._set_state("awake", "Follow-up window active. You can speak again without repeating ‘Jarvis’.")
        elif "sleeping." in lower:
            self._set_state("standby", "Jarvis is asleep. Say ‘Jarvis’ to wake him.")
            self._activity("Wake-word standby enabled.")
        elif "ignored: no 'jarvis'" in lower:
            self._set_state("standby", "No wake word detected. Say ‘Jarvis’ to address the assistant.")
        elif "traceback" in lower or "error" in lower or "exception" in lower:
            self._activity(line[:220])

    def update_clock(self) -> None:
        self.clock_var.set(time.strftime("%H:%M:%S"))
        self.root.after(250, self.update_clock)

    def on_close(self) -> None:
        if self.closing:
            return
        self.closing = True
        self.stop_requested = True
        with self.process_lock:
            proc = self.process
        if proc is None:
            # If startup is in progress, the launcher thread will see closing=True.
            if self.launching:
                self._set_state("stopping", "Closing interface and stopping assistant startup...")
                return
            self.root.destroy()
            return
        if proc.poll() is None:
            self._set_state("stopping", "Closing interface and stopping the assistant...")
            threading.Thread(target=self._terminate_worker, args=(proc,), daemon=True).start()
        else:
            self.root.destroy()


def main() -> None:
    root = tk.Tk()
    JarvisDashboard(root)
    root.mainloop()


if __name__ == "__main__":
    main()
