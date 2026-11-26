# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Guided test-clip recorder (for testing Steadeye on YOUR face, offline).

Records short scripted clips from the webcam with on-screen prompts and beeps. Nothing is recorded until you
press Start, and everything stays on this computer: frames are saved as JPGs in
%LOCALAPPDATA%\\Steadeye\\test_clips\\<date>\\<clip name>\\  (never inside the code folder / GitHub).
Close Steadeye first (it uses the camera).

Clips (about 2 minutes total):
  dot        look at the red dot (the eye pictures are built from this one)
  reading    read the moving text in the middle of the screen
  far_left   look past the LEFT edge of the screen, then back
  far_right  look past the RIGHT edge, then back
  far_down   look down at your keyboard, then back
  blinks     look at the dot and blink normally a few times
  head       slowly turn your head left/right/up/down while looking at the dot
  talk       talk naturally about anything, looking at the dot
  dim        same as dot, after you dim the room light (lamp off / curtain)
Usage: python tools/record_test_clips.py  [--glasses on|off]
"""
import ctypes
import os
import sys
import threading
import time
import tkinter as tk

import cv2

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app_info  # noqa: E402

GLASSES = sys.argv[sys.argv.index("--glasses") + 1] if "--glasses" in sys.argv else "on"
CLIPS = [
    ("dot", 6, "Look at the RED DOT.\nRelax, blink normally."),
    ("reading", 14, "READ the moving text out loud.\n(eyes follow the words)"),
    ("far_left", 8, "Look past the LEFT edge of the screen,\nthen back at the dot, a few times."),
    ("far_right", 8, "Look past the RIGHT edge of the screen,\nthen back at the dot, a few times."),
    ("far_down", 8, "Look DOWN at your keyboard,\nthen back at the dot, a few times."),
    ("blinks", 8, "Look at the dot and BLINK\na few times (normal blinks)."),
    ("head", 12, "Keep your eyes on the dot and SLOWLY\nturn your head left, right, up, down."),
    ("talk", 15, "TALK naturally about anything\n(your day, your project) looking at the dot."),
    ("dim", 8, "Dim the room light now (lamp off / curtain),\nthen look at the dot."),
]
READ_TEXT = ("Steadeye keeps your eyes calm on video calls. It runs on a normal Windows laptop, "
             "with no special graphics card and no internet. This text is here so your eyes move "
             "like they do when you read notes or slides during a call. Keep reading until it stops.")


def beep(f, ms):
    try:
        import winsound
        winsound.Beep(f, ms)
    except Exception:
        pass


class Recorder:
    def __init__(self):
        self.out_root = os.path.join(app_info.DATA_DIR, "test_clips",
                                     time.strftime("%Y%m%d_%H%M") + "_glasses_" + GLASSES)
        self.cap = None
        self.frame = None
        self.running = True
        self.saving = None                     # folder currently being written, or None
        self.count = 0
        threading.Thread(target=self._grab, daemon=True).start()

    def _grab(self):
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, 30)
        self.cap = cap
        while self.running:
            ok, f = cap.read()
            if not ok:
                time.sleep(0.02)
                continue
            self.frame = f
            if self.saving:
                cv2.imwrite(os.path.join(self.saving, "%04d.jpg" % self.count), f, [cv2.IMWRITE_JPEG_QUALITY, 92])
                self.count += 1
        cap.release()


def main():
    rec = Recorder()
    root = tk.Tk()
    root.title("Steadeye - record test clips")
    root.attributes("-fullscreen", True)
    root.configure(bg="#15171c")
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    cv_ = tk.Canvas(root, width=sw, height=sh, bg="#15171c", highlightthickness=0)
    cv_.pack()
    title = cv_.create_text(sw // 2, sh * 0.16, text="", fill="white", font=("Segoe UI", 30, "bold"), justify="center")
    sub = cv_.create_text(sw // 2, sh * 0.28, text="", fill="#9aa1ab", font=("Segoe UI", 16), justify="center")
    dot = cv_.create_oval(sw // 2 - 22, sh // 2 - 22, sw // 2 + 22, sh // 2 + 22, fill="#e5484d", outline="white", width=3)
    ticker = cv_.create_text(sw, sh // 2 + 90, text="", fill="white", font=("Segoe UI", 26), anchor="w")
    state = {"i": -1, "end": 0.0, "tick_x": sw}

    def show(t, s=""):
        cv_.itemconfig(title, text=t)
        cv_.itemconfig(sub, text=s)

    def intro():
        show("Record Steadeye test clips (about 2 minutes)",
             "Glasses: %s.  Sit like in a call.  9 short clips with beeps.\n"
             "Nothing is recorded before you press SPACE. Clips stay on this computer only.\n\n"
             "SPACE = start / next clip      R = redo the last clip      ESC = quit" % GLASSES.upper())

    def next_clip(_=None):
        if state["i"] >= len(CLIPS) - 1:
            return
        state["i"] += 1
        name, secs, text = CLIPS[state["i"]]
        countdown(name, secs, text, 3)

    def countdown(name, secs, text, n):
        if n > 0:
            show("Clip %d of %d:  %d" % (state["i"] + 1, len(CLIPS), n), text)
            beep(880, 120)
            root.after(880, countdown, name, secs, text, n - 1)
            return
        beep(1400, 200)
        folder = os.path.join(rec.out_root, name)
        os.makedirs(folder, exist_ok=True)
        rec.count = 0
        rec.saving = folder
        state["end"] = time.time() + secs
        state["tick_x"] = sw
        show("RECORDING: " + name, text)
        run_clip(name)

    def run_clip(name):
        left = state["end"] - time.time()
        if name == "reading":
            state["tick_x"] -= 6
            cv_.itemconfig(ticker, text=READ_TEXT)
            cv_.coords(ticker, state["tick_x"], sh // 2 + 90)
        if left > 0:
            cv_.itemconfig(sub, text=CLIPS[state["i"]][2] + "\n\n%d s" % (left + 0.99))
            root.after(30, run_clip, name)
            return
        rec.saving = None
        cv_.itemconfig(ticker, text="")
        beep(660, 120); beep(990, 120)
        if state["i"] < len(CLIPS) - 1:
            show("Saved (%d frames).  Next: %s" % (rec.count, CLIPS[state["i"] + 1][0]),
                 "SPACE = next      R = redo this clip      ESC = quit")
        else:
            show("All done! Thank you.", "Saved in:\n" + rec.out_root + "\n\nR = redo the last clip      ESC = close")

    def redo(_=None):
        """Delete the clip just recorded and record it again (only between clips, never while recording)."""
        if rec.saving or state["i"] < 0:
            return
        name, secs, text = CLIPS[state["i"]]
        folder = os.path.join(rec.out_root, name)
        if os.path.isdir(folder):
            for fn in os.listdir(folder):
                if fn.endswith(".jpg"):
                    os.remove(os.path.join(folder, fn))
        countdown(name, secs, text, 3)

    def quit_(_=None):
        rec.saving = None
        rec.running = False
        root.after(300, root.destroy)

    root.bind("<space>", lambda e: None if rec.saving else next_clip())
    root.bind("<r>", redo)
    root.bind("<R>", redo)
    root.bind("<Escape>", quit_)
    intro()
    root.mainloop()


if __name__ == "__main__":
    main()
