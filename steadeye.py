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
import settings  # noqa: E402
from i18n import rtl, set_lang, t as tr  # noqa: E402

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
    Instructions -> 3 pictures (straight, left, right) with 3-2-1 beeps and a red dot in the screen centre
    -> preview -> Keep / Retake / Cancel. Cancel restores the previous pictures."""

    def __init__(self, root, p, notes, on_close):
        self.root, self.p, self.notes, self.on_close = root, p, notes, on_close
        self.kept = False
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
        self.w.title("Steadeye")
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
            flat_button(self.bar, text, cmd, color, size=12, width=12).pack(side="right" if rtl() else "left", padx=6)

    @staticmethod
    def _beep(freq, ms):
        try:
            import winsound
            winsound.Beep(freq, ms)
        except Exception:
            pass

    # Pictures at different head angles, always looking at the dot (append=False starts a new set).
    # Quick = 3 (straight, a little left/right). Best = 5 (adds a bigger left/right turn for bigger head moves).
    STEPS_EASY = [("step0", False)]                    # 1 picture: easiest, fine if the head stays fairly still
    STEPS_QUICK = [("step0", False), ("step1", True), ("step2", True)]
    STEPS_BEST = STEPS_QUICK + [("step3", True), ("step4", True)]
    STEPS = STEPS_QUICK
    # per left/right pair: (min turn, max turn) in eye-shape units
    # Looser than before (was 0.03-0.22 / 0.08-0.36, uneven > 2.2): users kept getting "redo the side pictures".
    PAIR_LIMITS = {2: (0.02, 0.30), 4: (0.05, 0.45)}

    def _check_turns(self, last):
        """Each left/right pair must be turned about equally, in opposite directions, within limits.
        The bigger pair must be turned further than the small pair. Uses eye shape (log of left/right
        eye width): uneven turns made one eye look wrong in testing."""
        s0, sl, sr = self.shapes.get(0), self.shapes.get(last - 1), self.shapes.get(last)
        if None in (s0, sl, sr):
            return None
        dl, dr = sl - s0, sr - s0
        if dl * dr >= 0:
            return tr("turn_same")
        lo, hi = self.PAIR_LIMITS[last]
        small, big = sorted((abs(dl), abs(dr)))
        if small < lo:
            return tr("turn_small")
        if big > hi:
            return tr("turn_big")
        if big / small > 3.5:
            return tr("turn_uneven")
        if last == 4:                                      # bigger turns must really be bigger
            pl, pr = self.shapes[1] - s0, self.shapes[2] - s0
            if abs(dl) < abs(pl) * 1.15 or abs(dr) < abs(pr) * 1.15:
                return tr("turn_more")
        return None

    def intro(self):
        self.img.config(image="")
        self.step = 0
        self.shapes = {}
        self.big.config(text=tr("cap_title"))
        self.small.config(text=tr("cap_intro"))

        def go(steps):
            self.STEPS = steps
            self.countdown(3)

        self._buttons((tr("b_easy"), lambda: go(self.STEPS_EASY), GREEN),
                      (tr("b_quick"), lambda: go(self.STEPS_QUICK), BLUE),
                      (tr("b_best"), lambda: go(self.STEPS_BEST), BLUE), (tr("b_cancel"), self.cancel, GREY))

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
        key, append = self.STEPS[self.step]
        if n > 0:
            self.big.config(text=tr("count") % (self.step + 1, len(self.STEPS), n))
            self.small.config(text=tr(key))
            self._beep(880, 120)
            self.w.after(880, self.countdown, n - 1)
            return
        self.big.config(text=tr("look_now"))
        self.small.config(text=tr(key).split("\n")[0] + "  " + tr("hold"))
        self._beep(1400, 250)
        self.p.start_calibration(append=append)
        self.w.after(200, self.wait)

    def wait(self):
        if self.p.calib_until:
            left = max(0.0, self.p.calib_until - time.time())
            self.small.config(text="%s %.0f" % (tr("hold"), left))
            self.w.after(150, self.wait)
            return
        self._hide_dot()
        self._beep(660, 150)
        self._beep(990, 150)
        ok = bool(self.p.calib_result) and self.p.filter.tmpl[0] is not None and os.path.exists(self.tp)
        if not ok:
            self.big.config(text=tr("fail_title"))
            self.small.config(text=tr("fail_text"))
            self._buttons((tr("b_again"), self.intro, BLUE), (tr("b_cancel"), self.cancel, GREY))
            return
        self.shapes[self.step] = getattr(self.p, "last_capture_wr", None)
        if self.step in self.PAIR_LIMITS:                   # a left/right pair is done: were the turns even?
            problem = self._check_turns(self.step)
            if problem:
                keep = self.step - 1                         # keep everything before this pair, redo the pair
                self.p.filter.bank = self.p.filter.bank[:keep]
                self.p.filter._save_bank(self.tp)
                self.big.config(text=tr("redo_title"))
                self.small.config(text=problem)
                self.step = keep
                self._buttons((tr("b_redo"), lambda: self.countdown(3), BLUE),
                              (tr("b_skip_sides"), self.finish, GREEN), (tr("b_cancel"), self.cancel, GREY))
                return
        self.step += 1
        if self.step < len(self.STEPS):                     # next head angle
            self.big.config(text=tr("next"))
            self.small.config(text=tr(self.STEPS[self.step][0]))
            self.w.after(1500, self.countdown, 3)
            return
        self.finish()

    def finish(self):
        """Show the pictures taken so far and ask Keep / Retake (also used by 'Skip sides')."""
        self._hide_dot()
        bank = self.p.filter.bank
        rows = []
        for b in bank:                                      # one row per head angle: left eye | right eye
            pair = [cv2.resize(np.clip(x, 0, 255).astype(np.uint8), (192, 96), interpolation=cv2.INTER_CUBIC)
                    for x in b["tmpl"]]
            rows.append(np.hstack([pair[0], np.full((96, 8, 3), 31, np.uint8), pair[1]]))
        sheet = np.vstack([np.vstack([r, np.full((6, r.shape[1], 3), 31, np.uint8)]) for r in rows])
        ph = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(sheet, cv2.COLOR_BGR2RGB)))
        self.img.config(image=ph)
        self.img.image = ph
        self.big.config(text=tr("done_title") % len(bank))
        self.small.config(text=tr("done_text"))
        self._buttons((tr("b_keep"), self.keep, GREEN), (tr("b_retake"), self.intro, BLUE),
                      (tr("b_cancel"), self.cancel, GREY))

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
        self.kept = True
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


class DemoRecorder:
    """Records a short side-by-side video (real camera | what others see) for demos, only when the user
    presses the button. Saved to the user's Videos\\Steadeye folder; nothing is uploaded."""
    SECONDS, FPS = 10, 20

    def __init__(self):
        self.writer, self.until, self.path = None, 0.0, ""

    def start(self):
        folder = os.path.join(os.path.expanduser("~"), "Videos", "Steadeye")
        os.makedirs(folder, exist_ok=True)
        self.path = os.path.join(folder, "steadeye_demo_%s.mp4" % time.strftime("%Y%m%d_%H%M%S"))
        self.writer = cv2.VideoWriter(self.path, cv2.VideoWriter_fourcc(*"mp4v"), self.FPS, (1280, 360))
        self.until = time.time() + self.SECONDS

    def add(self, raw, out):
        if self.writer is None:
            return False
        if time.time() >= self.until or raw is None or out is None:
            if time.time() >= self.until:
                self.writer.release()
                self.writer = None
                return True                     # finished
            return False
        a = cv2.resize(raw, (640, 360))
        b = cv2.resize(out, (640, 360))
        cv2.putText(a, "OFF (real camera)", (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(b, "ON (Steadeye)", (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
        self.writer.write(np.hstack([a, b]))
        return False

    def left(self):
        return max(0, int(self.until - time.time() + 0.99)) if self.writer is not None else 0


def single_instance():
    """Only one Steadeye may run (two would fight over the camera). Returns False if one is already running."""
    k = ctypes.windll.kernel32
    k.CreateMutexW.restype = wt.HANDLE
    single_instance.handle = k.CreateMutexW(None, False, "Local\\Steadeye-single-instance")
    return k.GetLastError() != 183                      # 183 = ERROR_ALREADY_EXISTS


def restart_self():
    """Start a fresh copy of Steadeye (used after a camera thread dies). Skipped when run_steadeye.bat is
    already restarting us (it sets STEADEYE_GUARD=1), so there are never two copies."""
    if os.environ.get("STEADEYE_GUARD") == "1":
        return
    import subprocess
    args = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, os.path.abspath(__file__)]
    try:
        subprocess.Popen(args, close_fds=True, creationflags=0x00000008 | 0x00000200)   # detached, new group
    except Exception:
        pass


def main():
    cfg = settings.load()
    set_lang(cfg["language"])

    if not single_instance():
        r = tk.Tk(); r.withdraw()
        from tkinter import messagebox
        messagebox.showinfo(app_info.NAME, tr("already_running"))
        return

    p = Pipeline()
    p.enabled = False                                   # SAFE DEFAULT: plain camera
    p.filter.P["mode"] = "template"
    p.filter.update_params(intensity=max(0.01, cfg["strength"] / 100))
    p.start()
    events, hk = [], {"ok": False}
    threading.Thread(target=hotkey_thread, args=(events, hk), daemon=True).start()
    rec = DemoRecorder()

    root = tk.Tk()
    root.title(app_info.NAME)
    try:                                                # app icon (title bar + taskbar)
        base = getattr(sys, "_MEIPASS", HERE)
        root.iconbitmap(default=os.path.join(base, "assets", "steadeye.ico"))
    except Exception:
        pass
    root.attributes("-topmost", True)
    root.configure(bg=BG)
    root.resizable(False, False)
    dlg = {"w": None}
    ui = {}                                             # widgets whose text depends on the language

    # ---- header: name, language switch, status dot
    head = tk.Frame(root, bg=BG)
    head.pack(fill="x", padx=16, pady=(14, 4))
    tk.Label(head, text=app_info.NAME, font=(FONT, 16, "bold"), fg=FG, bg=BG).pack(side="left")
    dot = tk.Canvas(head, width=12, height=12, bg=BG, highlightthickness=0)
    dot.pack(side="right", pady=6)
    dot_id = dot.create_oval(1, 1, 11, 11, fill=GREY, outline="")

    def switch_language():
        cfg["language"] = "ar" if cfg["language"] == "en" else "en"
        set_lang(cfg["language"])
        settings.save(cfg)
        relabel()

    ui["lang"] = tk.Button(head, relief="flat", bd=0, fg=MUTED, bg=BG, activebackground=BG, activeforeground=FG,
                           cursor="hand2", font=(FONT, 9), command=switch_language)
    ui["lang"].pack(side="right", padx=8)

    # ---- next step hint
    hint = tk.Label(root, font=(FONT, 11, "bold"), bg=BG, wraplength=320, justify="center")
    hint.pack(padx=16, pady=(2, 8))

    # ---- big ON/OFF
    btn = tk.Button(root, font=(FONT, 30, "bold"), width=7, fg="white", relief="flat", bd=0, cursor="hand2")
    btn.pack(padx=16)
    status = tk.Label(root, font=(FONT, 10), fg=MUTED, bg=BG)
    status.pack(pady=(4, 8))

    # ---- preview card (+ compare view: real camera | what others see)
    card = tk.Frame(root, bg=CARD)
    card.pack(padx=16, fill="x")
    prev = tk.Label(card, bg="black")
    prev.pack(padx=8, pady=(8, 2))
    cmp_lbl = tk.Label(card, font=(FONT, 8), fg=MUTED, bg=CARD)
    cmp_lbl.pack(pady=(0, 2))

    cmpw = {"w": None, "img": None}

    def close_compare():
        if cmpw["w"] is not None:
            cmpw["w"].destroy()
            cmpw["w"] = None
        cfg["compare"] = False
        settings.save(cfg)
        relabel()

    def open_compare():
        """Separate, big window: real camera | what others see (480x270 each)."""
        if cmpw["w"] is not None:
            return
        w = tk.Toplevel(root)
        w.title("Steadeye - " + tr("compare"))
        w.configure(bg=BG)
        w.protocol("WM_DELETE_WINDOW", close_compare)
        row = tk.Frame(w, bg=BG)
        row.pack(fill="x", padx=10, pady=(8, 2))
        for key in ("cmp_real", "cmp_others"):
            tk.Label(row, text=tr(key), font=(FONT, 12, "bold"), fg=FG, bg=BG, width=40).pack(side="left", expand=True)
        cmpw["img"] = tk.Label(w, bg="black")
        cmpw["img"].pack(padx=10, pady=(2, 10))
        cmpw["w"] = w
        cfg["compare"] = True
        settings.save(cfg)
        relabel()

    def toggle_compare():
        close_compare() if cmpw["w"] is not None else open_compare()

    ui["compare"] = tk.Button(card, relief="flat", bd=0, fg=FG, bg=CARD, activebackground=CARD, activeforeground=FG,
                              cursor="hand2", font=(FONT, 9, "bold"), command=toggle_compare)
    ui["compare"].pack(pady=(0, 6))

    def open_capture():
        if dlg["w"] is None:
            p.enabled = False
            paint()
            def closed():
                kept = dlg["w"] is not None and dlg["w"].kept
                dlg.update(w=None)
                if kept and not cfg["seen_camera_help"]:      # first eye picture: show how to pick the camera
                    cfg["seen_camera_help"] = True
                    settings.save(cfg)
                    root.after(300, show_camera_help)
            dlg["w"] = CaptureDialog(root, p, notes, on_close=closed)

    eye_btn = flat_button(root, "", open_capture, BLUE, size=11)
    eye_btn.pack(pady=(10, 4))
    ui["hotkeys"] = tk.Label(root, font=(FONT, 9), fg=MUTED, bg=BG)
    ui["hotkeys"].pack(pady=(4, 2))

    # ---- advanced (hidden)
    adv = tk.Frame(root, bg=BG)
    info = tk.Label(adv, font=("Consolas", 9), fg=MUTED, bg=BG, justify="left", anchor="w", width=46)
    info.pack(padx=16, pady=4)

    def on_strength(v):
        p.filter.update_params(intensity=max(0.01, float(v) / 100))
        cfg["strength"] = int(float(v))
        settings.save(cfg)

    sl = tk.Scale(adv, from_=0, to=100, orient="horizontal", bg=BG, fg=FG, troughcolor=CARD, highlightthickness=0,
                  length=300, font=(FONT, 9), command=on_strength)
    sl.set(cfg["strength"])
    sl.pack(padx=16)
    ui["strength"] = sl
    ui["notes_keys"] = tk.Label(adv, font=(FONT, 9), fg=MUTED, bg=BG)
    ui["notes_keys"].pack(pady=2)

    def start_record():
        if rec.writer is None:
            rec.start()

    ui["record"] = flat_button(adv, "", start_record, CARD, fg=FG, size=9, bold=False)
    ui["record"].pack(pady=2)
    ui["data_folder"] = flat_button(adv, "", lambda: os.startfile(app_info.DATA_DIR), CARD, fg=FG, size=9, bold=False)
    ui["data_folder"].pack(pady=(2, 4))

    links = tk.Frame(root, bg=BG)
    links.pack(pady=(2, 4))

    def toggle_adv():
        if adv.winfo_ismapped():
            adv.pack_forget()
        else:
            adv.pack(before=links)
        relabel()

    def show_about():
        a = tk.Toplevel(root)
        a.title(tr("about_title"))
        a.configure(bg=CARD)
        a.attributes("-topmost", True)
        body = f"{app_info.NAME} {app_info.VERSION}\n\n" + tr("about_body")
        tk.Label(a, text=body, font=(FONT, 10), fg=FG, bg=CARD, justify="right" if rtl() else "left").pack(padx=20, pady=(16, 8))
        flat_button(a, tr("b_ok"), a.destroy, BLUE, size=10).pack(pady=(0, 16))

    def show_camera_help():
        a = tk.Toplevel(root)
        a.title(tr("help_title"))
        a.configure(bg=CARD)
        a.attributes("-topmost", True)
        tk.Label(a, text=tr("help_title"), font=(FONT, 13, "bold"), fg=FG, bg=CARD).pack(padx=20, pady=(16, 6))
        tk.Label(a, text=tr("help_body"), font=(FONT, 10), fg=FG, bg=CARD,
                 justify="right" if rtl() else "left").pack(padx=20, pady=(0, 8))
        flat_button(a, tr("b_ok"), a.destroy, BLUE, size=10).pack(pady=(0, 16))

    ui["help"] = tk.Button(links, relief="flat", bd=0, fg=MUTED, bg=BG, activebackground=BG, activeforeground=FG,
                           cursor="hand2", font=(FONT, 9), command=show_camera_help)
    ui["help"].pack(side="left", padx=8)
    ui["adv"] = tk.Button(links, relief="flat", bd=0, fg=MUTED, bg=BG, activebackground=BG, activeforeground=FG,
                          cursor="hand2", font=(FONT, 9), command=toggle_adv)
    ui["adv"].pack(side="left", padx=8)
    ui["about"] = tk.Button(links, relief="flat", bd=0, fg=MUTED, bg=BG, activebackground=BG, activeforeground=FG,
                            cursor="hand2", font=(FONT, 9), command=show_about)
    ui["about"].pack(side="left", padx=8)

    # ---- credit line (GPL: interactive programs show the copyright + no-warranty notice)
    tk.Label(root, text=app_info.CREDIT, font=(FONT, 8), fg="#6b7280", bg=BG, wraplength=330).pack(padx=12, pady=(0, 10))

    def relabel():
        """(Re)write every language-dependent text."""
        ui["lang"].config(text=tr("language"))
        layout["have"] = None                       # re-draw the picture button in the new language
        ui["compare"].config(text=tr("compare_off") if cfg["compare"] else tr("compare"))
        cmp_lbl.pack_forget()
        ui["hotkeys"].config(text=tr("hotkeys"), justify="right" if rtl() else "center")
        ui["strength"].config(label=tr("strength"))
        ui["notes_keys"].config(text=tr("notes_keys"))
        ui["record"].config(text=tr("record"))
        ui["data_folder"].config(text=tr("data_folder"))
        ui["adv"].config(text=tr("advanced") + (" ▾" if adv.winfo_ismapped() else " ▸"))
        ui["about"].config(text=tr("about"))
        ui["help"].config(text=tr("help_link"))
        anchor = "e" if rtl() else "w"
        info.config(anchor=anchor)
        paint()

    def paint():
        on = p.enabled
        btn.config(text=tr("on") if on else tr("off"), bg=GREEN if on else GREY, activebackground=GREEN if on else GREY)
        status.config(text=tr("status_on") if on else tr("status_off"))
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

    last_msg = {}
    layout = {"have": None}
    rec_msg = {"until": 0.0}

    def tick():
        while events:
            ev = events.pop(0)
            {"toggle": toggle, "panic": panic, "next": lambda: notes.step(1), "prev": lambda: notes.step(-1),
             "notes": notes.toggle}[ev]()
        f, raw = p.preview, p.raw
        if f is not None:
            view = cv2.resize(f, (304, 171))
            if cmpw["w"] is not None and raw is not None:
                big = np.hstack([cv2.resize(raw, (480, 270)), np.full((270, 8, 3), 31, np.uint8), cv2.resize(f, (480, 270))])
                bph = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(big, cv2.COLOR_BGR2RGB)))
                cmpw["img"].configure(image=bph)
                cmpw["img"].image = bph
            ph = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(view, cv2.COLOR_BGR2RGB)))
            prev.configure(image=ph)
            prev.image = ph
        if rec.add(raw, f):                              # demo recording finished
            rec_msg["until"] = time.time() + 4
            print("[%s] demo saved: %s" % (time.strftime("%H:%M:%S"), rec.path))
        for key, msg in (("cam", p.msg_cam), ("vcam", p.msg_vcam)):   # log every status change (camera problems)
            if last_msg.get(key) != msg:
                last_msg[key] = msg
                print("[%s] %s: %s" % (time.strftime("%H:%M:%S"), key, msg))
        have = p.filter.tmpl[0] is not None
        if layout["have"] != have:                     # step 1 (no picture yet): the picture button comes first
            layout["have"] = have
            eye_btn.pack_forget()
            if have:
                eye_btn.config(font=(FONT, 11, "bold"), text=tr("retake_pic"))
                eye_btn.pack(pady=(10, 4), before=ui["hotkeys"])
            else:
                eye_btn.config(font=(FONT, 15, "bold"), text=tr("take_pic_1"), bg=GREEN, activebackground=GREEN)
                eye_btn.pack(pady=(2, 10), before=btn)
        if not have:
            hint.config(text=tr("hint_first"), fg=AMBER)
        elif not p.enabled:
            hint.config(text=tr("hint_ready"), fg="#7ddc8f")
        else:
            hint.config(text=tr("hint_running"), fg="#7ddc8f")
        if have and p.light_hint:                      # lighting / distance advice wins over the normal hint
            hint.config(text=tr("light_" + p.light_hint), fg=AMBER)
        retake = have and p.light_hint in ("changed", "closer", "further")
        want_bg = AMBER if retake else (BLUE if have else GREEN)            # the retake button lights up when a retake would help
        if eye_btn.cget("bg") != want_bg:
            eye_btn.config(bg=want_bg, activebackground=want_bg, fg="black" if retake else "white")
        if rec.writer is not None:
            hint.config(text=tr("recording") % rec.left(), fg=RED)
        elif time.time() < rec_msg["until"]:
            hint.config(text=tr("recorded"), fg="#7ddc8f")
        info.config(text=f"{p.msg_cam}\n{p.msg_vcam}\nfps {p.fps:4.1f}  filter {p.ms:4.1f} ms  CPU {p.cpu:3.0f}%"
                         f"{'  (low-power mode)' if p.lowpower else ''}\n"
                         f"hotkeys {'OK' if hk['ok'] else 'FAILED (use the button)'}")
        if not (p.t_cap.is_alive() and p.t_proc.is_alive()):
            # a background thread died (logged in crash.log): start a fresh copy, then exit, so the video
            # comes back within ~2 s instead of freezing (works from the Desktop icon too)
            print("[%s] camera/processing thread stopped - restarting" % time.strftime("%H:%M:%S"))
            try:
                p.stop()
                ctypes.windll.kernel32.CloseHandle(single_instance.handle)   # let the new copy start
                restart_self()
            finally:
                os._exit(3)
        root.after(50, tick)

    def quit_():
        if rec.writer is not None:
            rec.writer.release()
        p.stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", quit_)
    relabel()
    if cfg["compare"]:
        open_compare()
    place_right()
    root.after(400, place_right)
    if "--open-capture" in sys.argv:                 # test hook
        root.after(800, open_capture)
    if "--about" in sys.argv:                        # test hook
        root.after(800, show_about)
    if "--camera-help" in sys.argv:                  # test hook
        root.after(800, show_camera_help)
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
