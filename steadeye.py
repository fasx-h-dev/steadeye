# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Steadeye control window.

Starts OFF (plain camera passthrough). The virtual camera keeps streaming either way;
ON/OFF only switches whether the eye picture is applied to each frame.
Global hotkeys: Ctrl+Alt+G on/off, Ctrl+Alt+X panic -> OFF, Ctrl+Alt+N/J/K notes box.
"""
import ctypes
import ctypes.wintypes as wt
import os
import shutil
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont

import numpy as np

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)   # real pixels, so on-screen sizes are real sizes
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import app_info  # noqa: E402

# Windowless .exe: Windows gives the app no console, so sys.stdout/sys.stderr are None and any library
# that prints (logging, warnings) breaks. Send everything to the log file instead, before other imports.
if sys.stdout is None or sys.stderr is None:
    _boot_log = open(app_info.CRASH_LOG, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or _boot_log
    sys.stderr = sys.stderr or _boot_log
print("[%s] %s %s booting (frozen=%s)" % (time.strftime("%Y-%m-%d %H:%M:%S"), app_info.NAME, app_info.VERSION,
                                          getattr(sys, "frozen", False)))

import cv2  # noqa: E402
from PIL import Image, ImageTk  # noqa: E402

from eyecam import Pipeline  # noqa: E402

MOD = 0x0002 | 0x0001 | 0x4000  # ctrl+alt, no auto-repeat

# ---- look
BG, CARD, FG, MUTED = "#15171c", "#1f232b", "#f1f3f5", "#9aa1ab"
GREEN, GREY, BLUE, AMBER, RED = "#2fa84f", "#4a505b", "#2b6cd4", "#f0a43a", "#e5484d"
FONT = "Segoe UI"


def hotkey_thread(events, status):
    u = ctypes.windll.user32
    names = {1: ("G", "toggle"), 2: ("X", "panic"), 3: ("J", "next"), 4: ("K", "prev"), 5: ("N", "notes")}
    oks = [u.RegisterHotKey(None, i, MOD, ord(k)) for i, (k, _) in names.items()]
    status["ok"] = all(oks)
    msg = wt.MSG()
    while u.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        if msg.message == 0x0312 and msg.wParam in names:
            events.append(names[msg.wParam][1])


def flat_button(parent, text, cmd, bg, fg="white", size=11, bold=True, width=None, **kw):
    b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg, activebackground=bg, activeforeground=fg,
                  relief="flat", bd=0, cursor="hand2", font=(FONT, size, "bold" if bold else "normal"),
                  padx=14, pady=6, **kw)
    if width:
        b.config(width=width)
    return b


class NotesWindow:
    """Small notes box at the top-centre, just under the webcam. Hidden by default.
    Text: %LOCALAPPDATA%\\Steadeye\\notes.txt.  Ctrl+Alt+N show/hide, Ctrl+Alt+J next line, Ctrl+Alt+K back."""
    LINES, SCREEN_CM, BOX_CM = 4, 30.2, 9.0

    def __init__(self, root):
        if not os.path.exists(app_info.NOTES):
            with open(app_info.NOTES, "w", encoding="utf-8") as f:
                f.write("Write your key points here, one short line each.\n")
        raw = open(app_info.NOTES, encoding="utf-8").read()
        self.w = tk.Toplevel(root)
        self.w.overrideredirect(True)
        self.w.attributes("-topmost", True)
        self.w.attributes("-alpha", 0.88)
        self.w.configure(bg="#101010")
        sw = root.winfo_screenwidth()
        width = int(sw * self.BOX_CM / self.SCREEN_CM)
        font = tkfont.Font(family="Segoe UI Semibold", size=-max(14, int(sw / 64)))
        self.lines = []
        for para in raw.splitlines():                       # wrap by real pixel width
            cur = ""
            for word in para.split():
                t = (cur + " " + word).strip()
                if font.measure(t) > width - 14 and cur:
                    self.lines.append(cur)
                    cur = word
                else:
                    cur = t
            self.lines.append(cur)
        self.i = 0
        h = font.metrics("linespace") * self.LINES + 6
        fr = tk.Frame(self.w, width=width, height=h, bg="#101010")
        fr.pack_propagate(False)
        fr.pack()
        self.lbl = tk.Label(fr, justify="left", anchor="nw", fg="#f2f2f2", bg="#101010", font=font, padx=6)
        self.lbl.pack(fill="both", expand=True)
        self.w.geometry("%dx%d+%d+0" % (width, h, (sw - width) // 2))
        self.show = False
        self.w.withdraw()
        self.draw()

    def draw(self):
        chunk = self.lines[self.i:self.i + self.LINES]
        self.lbl.config(text="\n".join(chunk + [""] * (self.LINES - len(chunk))))

    def step(self, d):
        self.i = max(0, min(max(0, len(self.lines) - 1), self.i + d))
        self.draw()

    def toggle(self):
        self.show = not self.show
        (self.w.deiconify if self.show else self.w.withdraw)()


class CaptureDialog:
    """Guided eye-picture capture. Nothing is captured until the user presses Start.
    Instructions -> 3-2-1 beeps with a red dot in the screen centre -> ~4 s capture -> preview ->
    Keep / Retake / Cancel. Cancel restores the previous picture."""

    def __init__(self, root, p, notes, on_close):
        self.root, self.p, self.notes, self.on_close = root, p, notes, on_close
        self.tp = app_info.EYE_PICTURE
        self.bak = self.tp + ".bak"
        self.had_prev = os.path.exists(self.tp)
        if self.had_prev:
            shutil.copyfile(self.tp, self.bak)
        self.notes_was_shown = notes.show
        if notes.show:
            notes.toggle()
        self.dot = None
        self.w = tk.Toplevel(root)
        self.w.title("Steadeye - eye picture")
        self.w.attributes("-topmost", True)
        self.w.configure(bg=CARD)
        self.w.protocol("WM_DELETE_WINDOW", self.cancel)
        self.big = tk.Label(self.w, font=(FONT, 22, "bold"), fg=FG, bg=CARD, wraplength=620, justify="center")
        self.big.pack(padx=28, pady=(22, 6))
        self.small = tk.Label(self.w, font=(FONT, 12), fg=MUTED, bg=CARD, wraplength=620, justify="center")
        self.small.pack(padx=28, pady=4)
        self.img = tk.Label(self.w, bg=CARD)
        self.img.pack(pady=8)
        self.bar = tk.Frame(self.w, bg=CARD)
        self.bar.pack(pady=(4, 22))
        self.intro()
        self.w.update_idletasks()
        sw = self.w.winfo_screenwidth()
        self.w.geometry("+%d+40" % ((sw - self.w.winfo_reqwidth()) // 2))

    def _buttons(self, *spec):
        for b in self.bar.winfo_children():
            b.destroy()
        for text, cmd, color in spec:
            flat_button(self.bar, text, cmd, color, size=12, width=12).pack(side="left", padx=6)

    @staticmethod
    def _beep(freq, ms):
        try:
            import winsound
            winsound.Beep(freq, ms)
        except Exception:
            pass

    # 3 quick pictures at different head angles, always looking at the dot (append=False starts a new set)
    STEPS = [("Face the screen normally.", False),
             ("Turn your head a little to the LEFT.\nKeep your eyes on the red dot.", True),
             ("Turn your head a little to the RIGHT.\nKeep your eyes on the red dot.", True)]

    def _check_turns(self):
        """Left/right pictures must be turned a little, about equally, in opposite directions.
        Uses eye shape (log of left/right eye width): uneven turns made one eye look wrong in testing."""
        s0, sl, sr = self.shapes.get(0), self.shapes.get(1), self.shapes.get(2)
        if None in (s0, sl, sr):
            return None
        dl, dr = sl - s0, sr - s0
        if dl * dr >= 0:
            return "Both side pictures were turned the same way. Turn LEFT for the first one, RIGHT for the second."
        small, big = sorted((abs(dl), abs(dr)))
        if small < 0.03:
            return "One turn was too small. Turn your head a little more (about the same both ways)."
        if big > 0.22:
            return "One turn was too far. Turn just a little, about the same amount both ways."
        if big / small > 2.2:
            return "You turned much more one way than the other. Try to turn about the same amount both ways."
        return None

    def intro(self):
        self.img.config(image="")
        self.step = 0
        self.shapes = {}
        self.big.config(text="Take your eye pictures")
        self.small.config(text="Sit the way you will sit in the call.\n"
                               "You will take 3 quick pictures: head straight, a little left, a little right.\n"
                               "Each time, look at the red dot on the high beep for 4 seconds.\n"
                               "The dot sits where the other person's face will be.\n\n"
                               "Nothing is recorded before you press Start. Nothing leaves this computer.")
        self._buttons(("Start", lambda: self.countdown(3), GREEN), ("Cancel", self.cancel, GREY))

    def _show_dot(self):
        if self.dot is not None:
            return
        s = 90
        self.dot = tk.Toplevel(self.root)
        self.dot.overrideredirect(True)
        self.dot.attributes("-topmost", True)
        self.dot.configure(bg="black")
        c = tk.Canvas(self.dot, width=s, height=s, bg="black", highlightthickness=0)
        c.pack()
        c.create_oval(8, 8, s - 8, s - 8, fill=RED, outline="white", width=3)
        c.create_oval(s / 2 - 6, s / 2 - 6, s / 2 + 6, s / 2 + 6, fill="white", outline="")
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.dot.geometry("%dx%d+%d+%d" % (s, s, (sw - s) // 2, (sh - s) // 2))

    def _hide_dot(self):
        if self.dot is not None:
            self.dot.destroy()
            self.dot = None

    def countdown(self, n):
        self._buttons()
        self._show_dot()
        text, append = self.STEPS[self.step]
        if n > 0:
            self.big.config(text="Picture %d of %d:  %d" % (self.step + 1, len(self.STEPS), n))
            self.small.config(text=text)
            self._beep(880, 120)
            self.w.after(880, self.countdown, n - 1)
            return
        self.big.config(text="Look at the red dot now")
        self.small.config(text=text.split("\n")[0] + "  Hold still...")
        self._beep(1400, 250)
        self.p.start_calibration(append=append)
        self.w.after(200, self.wait)

    def wait(self):
        if self.p.calib_until:
            left = max(0.0, self.p.calib_until - time.time())
            self.small.config(text="hold still... %.0f" % left)
            self.w.after(150, self.wait)
            return
        self._hide_dot()
        self._beep(660, 150)
        self._beep(990, 150)
        ok = bool(self.p.calib_result) and self.p.filter.tmpl[0] is not None and os.path.exists(self.tp)
        if not ok:
            self.big.config(text="That didn't work")
            self.small.config(text="Face the camera, keep your eyes open, and make sure the room is not dark.")
            self._buttons(("Try again", self.intro, BLUE), ("Cancel", self.cancel, GREY))
            return
        self.shapes[self.step] = getattr(self.p, "last_capture_wr", None)
        if self.step == 2:                                  # both side pictures done: were the turns even?
            problem = self._check_turns()
            if problem:
                self.p.filter.bank = self.p.filter.bank[:1]     # keep the straight picture, redo the sides
                self.p.filter._save_bank(self.tp)
                self.big.config(text="Let's redo the side pictures")
                self.small.config(text=problem)
                self.step = 1
                self._buttons(("Redo sides", lambda: self.countdown(3), BLUE), ("Cancel", self.cancel, GREY))
                return
        self.step += 1
        if self.step < len(self.STEPS):                     # next head angle
            self.big.config(text="Good. Next picture...")
            self.small.config(text=self.STEPS[self.step][0])
            self.w.after(1500, self.countdown, 3)
            return
        bank = self.p.filter.bank
        rows = []
        for b in bank:                                      # one row per head angle: left eye | right eye
            t = [cv2.resize(np.clip(x, 0, 255).astype(np.uint8), (192, 96), interpolation=cv2.INTER_CUBIC)
                 for x in b["tmpl"]]
            rows.append(np.hstack([t[0], np.full((96, 8, 3), 31, np.uint8), t[1]]))
        sheet = np.vstack([np.vstack([r, np.full((6, r.shape[1], 3), 31, np.uint8)]) for r in rows])
        ph = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(sheet, cv2.COLOR_BGR2RGB)))
        self.img.config(image=ph)
        self.img.image = ph
        self.big.config(text="Got all %d" % len(bank))
        self.small.config(text="Eyes open in every row (straight, left, right)? Press Keep.\n"
                               "Blinked or glare on glasses? Press Retake.")
        self._buttons(("Keep", self.keep, GREEN), ("Retake", self.intro, BLUE), ("Cancel", self.cancel, GREY))

    def _close(self):
        self._hide_dot()
        if self.notes_was_shown and not self.notes.show:
            self.notes.toggle()
        self.w.destroy()
        self.on_close()

    def keep(self):
        try:
            os.remove(self.bak)
        except Exception:
            pass
        self._close()

    def cancel(self):
        self.p.calib_until = 0.0
        if self.had_prev and os.path.exists(self.bak):
            shutil.copyfile(self.bak, self.tp)
            os.remove(self.bak)
        elif not self.had_prev and os.path.exists(self.tp):
            os.remove(self.tp)
        self.p.filter.load_template(self.tp)
        self.p.filter.reset()
        self._close()


ABOUT = (f"{app_info.NAME} {app_info.VERSION}\n"
         f"Copyright (C) 2026 {app_info.AUTHOR}\n\n"
         "An eye-contact helper for video calls: for people with social anxiety, ADHD or nerves,\n"
         "for presenters, teachers and creators.\n\n"
         "You are responsible for following the rules of any meeting, exam, interview or platform\n"
         "you use it in. Do not use Steadeye to deceive people or for anything illegal.\n\n"
         "Free software: you may share and change it under the GNU GPL, version 2 or later.\n"
         "It comes with ABSOLUTELY NO WARRANTY. See the LICENSE file.\n\n"
         "Your eye picture and settings stay on this computer:\n" + app_info.DATA_DIR)


def main():
    p = Pipeline()
    p.enabled = False                                   # SAFE DEFAULT: plain camera
    p.filter.P["mode"] = "template"
    p.filter.update_params(intensity=1.0)
    p.start()
    events, hk = [], {"ok": False}
    threading.Thread(target=hotkey_thread, args=(events, hk), daemon=True).start()

    root = tk.Tk()
    root.title(app_info.NAME)
    root.attributes("-topmost", True)
    root.configure(bg=BG)
    root.resizable(False, False)
    dlg = {"w": None}

    # ---- header
    head = tk.Frame(root, bg=BG)
    head.pack(fill="x", padx=16, pady=(14, 4))
    tk.Label(head, text=app_info.NAME, font=(FONT, 16, "bold"), fg=FG, bg=BG).pack(side="left")
    dot = tk.Canvas(head, width=12, height=12, bg=BG, highlightthickness=0)
    dot.pack(side="right", pady=6)
    dot_id = dot.create_oval(1, 1, 11, 11, fill=GREY, outline="")

    # ---- next step hint
    hint = tk.Label(root, font=(FONT, 11, "bold"), bg=BG, wraplength=320, justify="center")
    hint.pack(padx=16, pady=(2, 8))

    # ---- big ON/OFF
    btn = tk.Button(root, text="OFF", font=(FONT, 34, "bold"), width=7, fg="white", relief="flat", bd=0,
                    cursor="hand2")
    btn.pack(padx=16)
    status = tk.Label(root, font=(FONT, 10), fg=MUTED, bg=BG)
    status.pack(pady=(4, 8))

    # ---- preview card
    card = tk.Frame(root, bg=CARD)
    card.pack(padx=16, fill="x")
    prev = tk.Label(card, bg="black")
    prev.pack(padx=8, pady=8)

    def open_capture():
        if dlg["w"] is None:
            p.enabled = False
            paint()
            dlg["w"] = CaptureDialog(root, p, notes, on_close=lambda: dlg.update(w=None))

    eye_btn = flat_button(root, "Take eye picture", open_capture, BLUE, size=11)
    eye_btn.pack(pady=(10, 4))
    tk.Label(root, text="Ctrl+Alt+G on/off   ·   Ctrl+Alt+X off now", font=(FONT, 9), fg=MUTED,
             bg=BG).pack(pady=(4, 2))

    # ---- advanced (hidden)
    adv = tk.Frame(root, bg=BG)
    info = tk.Label(adv, font=("Consolas", 9), fg=MUTED, bg=BG, justify="left", anchor="w", width=46)
    info.pack(padx=16, pady=4)
    sl = tk.Scale(adv, from_=0, to=100, orient="horizontal", label="Lock strength (100 = eyes stay centred)",
                  bg=BG, fg=FG, troughcolor=CARD, highlightthickness=0, length=300, font=(FONT, 9),
                  command=lambda v: p.filter.update_params(intensity=max(0.01, float(v) / 100)))
    sl.set(100)
    sl.pack(padx=16)
    tk.Label(adv, text="Notes box: Ctrl+Alt+N show/hide, J next, K back", font=(FONT, 9), fg=MUTED,
             bg=BG).pack(pady=2)
    flat_button(adv, "Open my data folder", lambda: os.startfile(app_info.DATA_DIR), CARD, fg=FG, size=9,
                bold=False).pack(pady=4)

    links = tk.Frame(root, bg=BG)
    links.pack(pady=(2, 4))

    def toggle_adv():
        if adv.winfo_ismapped():
            adv.pack_forget()
            adv_btn.config(text="Advanced ▸")
        else:
            adv.pack(before=links)
            adv_btn.config(text="Advanced ▾")

    def show_about():
        a = tk.Toplevel(root)
        a.title("About Steadeye")
        a.configure(bg=CARD)
        a.attributes("-topmost", True)
        tk.Label(a, text=ABOUT, font=(FONT, 10), fg=FG, bg=CARD, justify="left").pack(padx=20, pady=(16, 8))
        flat_button(a, "OK", a.destroy, BLUE, size=10).pack(pady=(0, 16))

    adv_btn = tk.Button(links, text="Advanced ▸", relief="flat", bd=0, fg=MUTED, bg=BG, activebackground=BG,
                        activeforeground=FG, cursor="hand2", font=(FONT, 9), command=toggle_adv)
    adv_btn.pack(side="left", padx=8)
    tk.Button(links, text="About", relief="flat", bd=0, fg=MUTED, bg=BG, activebackground=BG, activeforeground=FG,
              cursor="hand2", font=(FONT, 9), command=show_about).pack(side="left", padx=8)

    # ---- credit line (GPL: interactive programs show the copyright + no-warranty notice)
    tk.Label(root, text=app_info.CREDIT, font=(FONT, 8), fg="#6b7280", bg=BG, wraplength=330).pack(padx=12, pady=(0, 10))

    def paint():
        on = p.enabled
        btn.config(text="ON" if on else "OFF", bg=GREEN if on else GREY, activebackground=GREEN if on else GREY)
        status.config(text="Eyes locked to the centre" if on else "Normal camera")
        dot.itemconfig(dot_id, fill=GREEN if on else GREY)

    def toggle():
        if not p.enabled and (p.filter.tmpl[0] is None or dlg["w"] is not None):
            open_capture()                          # no eye picture yet: guide the user instead of doing nothing
            return
        p.enabled = not p.enabled
        paint()

    def panic():
        p.enabled = False
        paint()

    btn.config(command=toggle)
    notes = NotesWindow(root)
    def place_right():
        root.update_idletasks()                      # measure the REAL size after everything is drawn
        w = max(root.winfo_width(), root.winfo_reqwidth())
        frame = root.winfo_rootx() - root.winfo_x()            # Windows border width (not counted by Tk)
        root.geometry("+%d+20" % max(0, root.winfo_screenwidth() - w - 2 * max(frame, 8) - 24))

    place_right()
    root.after(400, place_right)

    last_msg = {}

    def tick():
        while events:
            ev = events.pop(0)
            {"toggle": toggle, "panic": panic, "next": lambda: notes.step(1), "prev": lambda: notes.step(-1),
             "notes": notes.toggle}[ev]()
        f = p.preview
        if f is not None:
            ph = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(cv2.resize(f, (304, 171)), cv2.COLOR_BGR2RGB)))
            prev.configure(image=ph)
            prev.image = ph
        for key, msg in (("cam", p.msg_cam), ("vcam", p.msg_vcam)):   # log every status change (camera problems)
            if last_msg.get(key) != msg:
                last_msg[key] = msg
                print("[%s] %s: %s" % (time.strftime("%H:%M:%S"), key, msg))
        have = p.filter.tmpl[0] is not None
        if not have:
            hint.config(text="First, take your eye picture", fg=AMBER)
            eye_btn.config(text="Take eye picture")
        elif not p.enabled:
            hint.config(text="Ready. Press the button to turn on", fg="#7ddc8f")
            eye_btn.config(text="Retake eye picture")
        else:
            hint.config(text="Running. Ctrl+Alt+X turns it off", fg="#7ddc8f")
        info.config(text=f"{p.msg_cam}\n{p.msg_vcam}\nfps {p.fps:4.1f}  filter {p.ms:4.1f} ms  CPU {p.cpu:3.0f}%\n"
                         f"hotkeys {'OK' if hk['ok'] else 'FAILED (use the button)'}")
        if not (p.t_cap.is_alive() and p.t_proc.is_alive()):
            # a background thread died (logged in crash.log): exit with an error code so the
            # run_steadeye.bat guard restarts us within ~2 s instead of leaving a frozen video
            msg = "[%s] camera/processing thread stopped - exiting for auto-restart\n" % time.strftime("%H:%M:%S")
            try:
                with open(app_info.CRASH_LOG, "a", encoding="utf-8") as f:
                    f.write(msg)
            except Exception:
                pass
            try:
                p.stop()
            finally:
                os._exit(3)
        root.after(50, tick)

    def quit_():
        p.stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", quit_)
    paint()
    if "--open-capture" in sys.argv:                 # test hook
        root.after(800, open_capture)
    if "--about" in sys.argv:                        # test hook
        root.after(800, show_about)
    tick()
    root.mainloop()


def install_crash_logging():
    """Write every crash to %LOCALAPPDATA%\\Steadeye\\crash.log so unknown crashes can be found and fixed.
    Covers: Python errors in the main program, errors inside background threads (camera / processing),
    and hard crashes inside native code (faulthandler)."""
    import faulthandler
    import traceback
    log = open(app_info.CRASH_LOG, "a", encoding="utf-8", buffering=1)
    log.write("\n=== %s started %s (pid %d) ===\n" % (app_info.NAME, time.strftime("%Y-%m-%d %H:%M:%S"), os.getpid()))
    faulthandler.enable(file=log, all_threads=True)

    def _log(kind, etype, value, tb):
        log.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), kind))
        log.write("".join(traceback.format_exception(etype, value, tb)))

    sys.excepthook = lambda t, v, tb: (_log("main error", t, v, tb), sys.__excepthook__(t, v, tb))
    threading.excepthook = lambda a: _log("thread error in %s" % (a.thread.name if a.thread else "?"),
                                          a.exc_type, a.exc_value, a.exc_traceback)
    return log


if __name__ == "__main__":
    _crash_log = install_crash_logging()
    main()
    _crash_log.write("=== closed normally %s ===\n" % time.strftime("%H:%M:%S"))
