import math
import time
import tkinter as tk

try:
    import winsound
except ImportError:
    winsound = None

BG = "#111111"
FG = "#FFD34D"
DIM = "#8A7A3A"
ALERT_BG = "#7A1818"
FIELD_BG = "#1C1C1C"
BUTTON_BG = "#222222"
BUTTON_ACTIVE = "#333333"
DIGITS_FONT = ("Consolas", 22, "bold")
UI_FONT = ("Consolas", 10)
FLASH_STEPS = 12
FLASH_INTERVAL_MS = 350


def format_time(total_seconds):
    hours, remainder = divmod(int(total_seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


class CountdownTimer:
    def __init__(self, root):
        self.root = root
        self.remaining = None
        self.deadline = 0.0
        self.running = False
        self.tick_job = None
        self.flash_job = None
        self.drag_origin = (0, 0)
        self.themed = []
        self.hours = tk.StringVar(value="7")
        self.minutes = tk.StringVar(value="0")
        self.seconds = tk.StringVar(value="0")
        self.configure_window()
        self.build_ui()
        self.bind_variable_traces()
        self.refresh_preview()

    def configure_window(self):
        self.root.title("Countdown")
        self.root.configure(bg=BG)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.geometry("+0+0")
        self.root.resizable(False, False)

    def build_ui(self):
        header = self.make_frame(self.root)
        header.pack(fill="x", padx=8, pady=(6, 2))

        self.display = tk.Label(
            header, text="00:00:00", font=DIGITS_FONT, fg=FG, bg=BG
        )
        self.display.pack(side="left")
        self.themed.append(self.display)

        close = tk.Label(header, text="\u00d7", font=UI_FONT, fg=DIM, bg=BG, cursor="hand2")
        close.pack(side="right", anchor="n", padx=(10, 0))
        close.bind("<Button-1>", lambda event: self.root.destroy())
        self.themed.append(close)

        self.input_frame = self.make_frame(self.root)
        self.input_frame.pack(fill="x", padx=8, pady=2)
        for variable, suffix in ((self.hours, "h"), (self.minutes, "m"), (self.seconds, "s")):
            self.build_field(variable, suffix)

        self.button_frame = self.make_frame(self.root)
        self.button_frame.pack(fill="x", padx=8, pady=(2, 8))
        self.start_button = self.make_button("Start", self.start)
        self.pause_button = self.make_button("Pause", self.pause)
        self.reset_button = self.make_button("Reset", self.reset)

        for widget in (header, self.display, self.root):
            self.bind_drag(widget)
        self.refresh_buttons()

    def make_frame(self, parent):
        frame = tk.Frame(parent, bg=BG)
        self.themed.append(frame)
        return frame

    def build_field(self, variable, suffix):
        entry = tk.Entry(
            self.input_frame,
            textvariable=variable,
            width=3,
            justify="center",
            font=UI_FONT,
            fg=FG,
            bg=FIELD_BG,
            insertbackground=FG,
            relief="flat",
            highlightthickness=1,
            highlightbackground=BUTTON_BG,
            highlightcolor=FG,
        )
        entry.pack(side="left", padx=(0, 2))
        entry.bind("<Button-1>", lambda event: event.widget.focus_force())
        label = tk.Label(self.input_frame, text=suffix, font=UI_FONT, fg=DIM, bg=BG)
        label.pack(side="left", padx=(0, 8))
        self.themed.append(label)

    def make_button(self, text, command):
        button = tk.Button(
            self.button_frame,
            text=text,
            command=command,
            font=UI_FONT,
            fg=FG,
            bg=BUTTON_BG,
            activeforeground=FG,
            activebackground=BUTTON_ACTIVE,
            disabledforeground=DIM,
            relief="flat",
            bd=0,
            width=6,
            cursor="hand2",
        )
        button.pack(side="left", padx=(0, 4))
        return button

    def bind_drag(self, widget):
        widget.bind("<ButtonPress-1>", self.begin_drag, add="+")
        widget.bind("<B1-Motion>", self.perform_drag, add="+")

    def begin_drag(self, event):
        self.drag_origin = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())

    def perform_drag(self, event):
        offset_x, offset_y = self.drag_origin
        self.root.geometry(f"+{event.x_root - offset_x}+{event.y_root - offset_y}")

    def bind_variable_traces(self):
        for variable in (self.hours, self.minutes, self.seconds):
            variable.trace_add("write", lambda *args: self.refresh_preview())

    def read_inputs(self):
        values = []
        for variable in (self.hours, self.minutes, self.seconds):
            try:
                values.append(max(0, int(variable.get().strip() or "0")))
            except ValueError:
                values.append(0)
        hours, minutes, seconds = values
        return hours * 3600 + minutes * 60 + seconds

    def refresh_preview(self):
        if self.remaining is None:
            self.display.config(text=format_time(self.read_inputs()))

    def refresh_buttons(self):
        idle = self.remaining is None
        finished = self.remaining is not None and self.remaining <= 0
        self.start_button.config(
            state="disabled" if self.running or finished else "normal",
            text="Resume" if not idle and not self.running else "Start",
        )
        self.pause_button.config(state="normal" if self.running else "disabled")
        self.reset_button.config(state="disabled" if idle else "normal")

    def show_inputs(self):
        self.input_frame.pack(fill="x", padx=8, pady=2, before=self.button_frame)

    def hide_inputs(self):
        self.input_frame.pack_forget()

    def start(self):
        if self.running:
            return
        if self.remaining is None:
            total = self.read_inputs()
            if total <= 0:
                return
            self.remaining = float(total)
            self.hide_inputs()
        elif self.remaining <= 0:
            return
        self.deadline = time.monotonic() + self.remaining
        self.running = True
        self.refresh_buttons()
        self.tick()

    def pause(self):
        if not self.running:
            return
        self.remaining = max(0.0, self.deadline - time.monotonic())
        self.running = False
        self.cancel_job("tick_job")
        self.display.config(text=format_time(math.ceil(self.remaining)))
        self.refresh_buttons()

    def reset(self):
        self.cancel_job("tick_job")
        self.cancel_job("flash_job")
        self.running = False
        self.remaining = None
        self.apply_theme(BG)
        self.show_inputs()
        self.refresh_preview()
        self.refresh_buttons()

    def tick(self):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            self.finish()
            return
        self.remaining = remaining
        self.display.config(text=format_time(math.ceil(remaining)))
        delay = max(20, int((remaining % 1) * 1000) + 5)
        self.tick_job = self.root.after(delay, self.tick)

    def finish(self):
        self.running = False
        self.remaining = 0.0
        self.tick_job = None
        self.display.config(text=format_time(0))
        self.refresh_buttons()
        self.flash(0)

    def flash(self, step):
        if step >= FLASH_STEPS:
            self.apply_theme(ALERT_BG)
            self.flash_job = None
            return
        self.apply_theme(ALERT_BG if step % 2 == 0 else BG)
        self.beep()
        self.flash_job = self.root.after(FLASH_INTERVAL_MS, self.flash, step + 1)

    def beep(self):
        if winsound is not None:
            winsound.Beep(1100, 150)
        else:
            self.root.bell()

    def apply_theme(self, color):
        self.root.configure(bg=color)
        for widget in self.themed:
            widget.configure(bg=color)

    def cancel_job(self, attribute):
        job = getattr(self, attribute)
        if job is not None:
            self.root.after_cancel(job)
            setattr(self, attribute, None)


def main():
    root = tk.Tk()
    CountdownTimer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
