# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Camera pipeline: webcam -> eye-contact filter -> OBS Virtual Camera, with safety nets.

Safety nets
  * camera busy        -> clear message, keeps retrying
  * camera lost/frozen -> reopens the camera, shows status
  * PC too busy        -> filter auto-pauses (plain video keeps flowing), retries later
  * big red button     -> releases the webcam so Teams/Zoom can use the normal camera
"""
import json
import os
import sys
import threading
import time
import traceback

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

import app_info
from core.camera_manager import CameraManager
from filters.eye_contact import EyeContactFilter, GazeMeter, measure
import pyvirtualcam
from camera_out import SteadeyeCameraOut

W, H, FPS = 1280, 720, 30
CALIB = app_info.CALIBRATION          # personal data lives in %LOCALAPPDATA%\Steadeye, not next to the code
EYE_PICTURE = app_info.EYE_PICTURE


def pick_camera():
    cams = CameraManager.get_available_cameras()
    for idx, name in cams:
        if not any(k in name.lower() for k in ("obs", "virtual", "droidcam", "ir ")):
            return idx, name
    return None, None


class Pipeline:
    def __init__(self):
        self.filter = EyeContactFilter()
        self.enabled = True
        self.running = True
        self.preview = None
        self.raw_t = 0.0
        self.raw = None
        self.new = threading.Event()
        self.msg_cam = "starting camera..."
        self.msg_vcam = "starting virtual camera..."
        self.msg_filter = ""
        self.fps = 0.0
        self.ms = 0.0
        self.cpu = 0.0
        self.face = False
        self.degraded_until = 0.0
        self.calib_until = 0.0
        self.calib_samples = []
        self.calib_result = None
        self.light_hint = ""          # lighting advice for the window (see _light_check)
        self.lowpower = 0             # >0 = weak-laptop mode active (face analysis width in pixels)
        self.cam_name = ""
        self.vcam = None
        self.vcam_retry_at = 0.0
        self.obs_msg = "OBS Virtual Camera: starting"
        self.scam = SteadeyeCameraOut()
        self.sent = 0
        self.t_cap = threading.Thread(target=self._capture, daemon=True)
        self.t_proc = threading.Thread(target=self._process, daemon=True)

    def start(self):
        self.scam.start()
        self.t_cap.start()
        self.t_proc.start()

    # ------------------------------------------------------------ camera
    def _open(self):
        try:
            idx, name = pick_camera()
        except Exception as e:
            self.msg_cam = "camera list error: %s" % str(e)[:50]
            return None
        if idx is None:
            self.msg_cam = "NO CAMERA FOUND - is the webcam plugged in / privacy switch off?"
            return None
        self.cam_name = name
        for backend in (cv2.CAP_DSHOW, cv2.CAP_ANY):
            cap = cv2.VideoCapture(idx, backend)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, W)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
                cap.set(cv2.CAP_PROP_FPS, FPS)
                ok, f = cap.read()
                if ok and f is not None:
                    return cap
            cap.release()
        self.msg_cam = "CAMERA BUSY - another app (Teams, Zoom, Camera) is using it. Close it; I keep retrying."
        return None

    def _capture(self):
        try:
            import comtypes
            comtypes.CoInitialize()
        except Exception:
            pass
        if os.environ.get("STEADEYE_TEST_PATTERN") == "1":   # developer test mode: no webcam, moving test image
            self.cam_name = "test pattern"
            self.msg_cam = "camera OK: test pattern (no webcam)"
            n = 0
            while self.running:
                f = np.zeros((H, W, 3), np.uint8)
                f[:] = (40, 60, 80)
                cv2.circle(f, (W // 2 + int(200 * np.sin(n / 20)), H // 2), 80, (200, 200, 200), -1)
                self.raw, self.raw_t = f, time.time()
                self.new.set()
                n += 1
                time.sleep(1 / FPS)
            return
        cap = None
        last_ok = time.time()
        while self.running:
            if cap is None:
                cap = self._open()
                if cap is None:
                    time.sleep(2)
                    continue
                last_ok = time.time()
                self.msg_cam = f"camera OK: {self.cam_name}"
            ok, f = cap.read()
            if ok and f is not None:
                last_ok = time.time()
                self.raw, self.raw_t = f, last_ok
                self.new.set()
            else:
                time.sleep(0.01)
                if time.time() - last_ok > 2.0:
                    self.msg_cam = "camera stopped sending frames - reopening..."
                    cap.release()
                    cap = None
        if cap is not None:
            cap.release()

    # ------------------------------------------------------------ vcam
    def _vcam_send(self, frame):
        """Send the frame to BOTH outputs: Steadeye Camera (our own, Windows 11) and the OBS Virtual Camera
        (if OBS is installed). Either one failing never blocks the other or the video loop."""
        if frame.shape[1] != W or frame.shape[0] != H:
            frame = cv2.resize(frame, (W, H))
        try:
            self.scam.send(frame)
        except Exception as e:
            self.scam.status = "Steadeye Camera error: %s" % str(e)[:50]
        if self.vcam is None and time.time() >= self.vcam_retry_at:
            try:
                self.vcam = pyvirtualcam.Camera(width=W, height=H, fps=FPS, fmt=pyvirtualcam.PixelFormat.BGR)
                self.obs_msg = f"OBS Virtual Camera ON: {self.vcam.device}"
            except Exception as e:
                self.obs_msg = f"OBS Virtual Camera not available ({str(e)[:40]})"
                self.vcam_retry_at = time.time() + 5          # retry later, never stall the video
        if self.vcam is not None:
            try:
                self.vcam.send(frame)
                self.sent += 1
            except Exception as e:
                self.obs_msg = f"OBS Virtual Camera send failed: {str(e)[:40]} (retrying)"
                try:
                    self.vcam.close()
                except Exception:
                    pass
                self.vcam = None
                self.vcam_retry_at = time.time() + 2
        self.msg_vcam = self.scam.status + " | " + self.obs_msg

    # ------------------------------------------------------------ main loop
    def _process(self):
        ema_ms, slow, t_fps, n_fps = 0.0, 0, time.time(), 0
        cpu_acc, wall_acc = 0.0, 0.0
        last_seq = 0.0
        while self.running:
            if not self.new.wait(0.5):
                if time.time() - self.raw_t > 1.5 and self.raw_t:
                    self.msg_cam = "VIDEO FROZEN - camera not delivering frames (reopening)"
                continue
            self.new.clear()
            frame = self.raw
            if frame is None or self.raw_t == last_seq:
                continue
            last_seq = self.raw_t
            w0, c0 = time.perf_counter(), time.process_time()
            now = time.time()
            out = frame
            try:
                if self.calib_until:
                    out = self._calibrate_step(frame, now)
                elif self.enabled and now >= self.degraded_until:
                    out = self.filter.apply(frame)
                    self.face = self.filter.info is not None
                    self.msg_filter = "eye contact ON" + ("" if self.face else " (no face seen)")
                elif not self.enabled:
                    self.msg_filter = "eye contact OFF (plain video)"
                else:
                    self.msg_filter = "eye contact PAUSED (PC busy), plain video"
            except Exception:
                self.msg_filter = "filter error - plain video: " + traceback.format_exc().splitlines()[-1][:60]
                out = frame
            dt = time.perf_counter() - w0
            cpu_acc += time.process_time() - c0
            wall_acc += dt
            ema_ms = dt * 1000 if ema_ms == 0 else 0.9 * ema_ms + 0.1 * dt * 1000
            if self.enabled and now >= self.degraded_until and ema_ms > 30:
                slow += 1
                if slow > 15:
                    if not getattr(self.filter, "skip_mesh", False):
                        # WEAK-LAPTOP MODE: find the face every other frame instead of switching off
                        self.filter.skip_mesh = True
                        self.lowpower = 1
                    elif ema_ms > 38:
                        self.degraded_until = now + 10      # last resort: plain video for 10 s
                    slow = 0
                    ema_ms = 0
            else:
                slow = 0
            if not self.calib_until and n_fps == 0:          # once per second: light check (cheap)
                self._light_check(frame)
            self._vcam_send(out)
            self.preview = out
            n_fps += 1
            if now - t_fps >= 1.0:
                self.fps = n_fps / (now - t_fps)
                self.ms = ema_ms
                self.cpu = cpu_acc / (now - t_fps) / (os.cpu_count() or 6) * 100
                t_fps, n_fps, cpu_acc, wall_acc = now, 0, 0.0, 0.0

    # ------------------------------------------------------------ light check
    def _light_check(self, frame):
        """Sets self.light_hint (shown in the window) when lighting hurts quality:
        too dark, strong backlight, or light very different from when the eye pictures were taken."""
        small = cv2.resize(frame, (160, 90), interpolation=cv2.INTER_AREA)
        y = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
        centre, whole = float(y[25:70, 50:110].mean()), float(y.mean())
        hint = ""                     # a key; the window shows it in the user's language (i18n "light_<key>")
        if centre < 55:
            hint = "dark"
        elif whole - centre > 45:
            hint = "backlit"
        elif self.enabled and getattr(self.filter, "size_ratio", 1.0) > 1.3:
            hint = "closer"
        elif self.enabled and getattr(self.filter, "size_ratio", 1.0) < 0.7:
            hint = "further"
        else:
            gc = [g for g in getattr(self.filter, "gc", [None, None]) if g is not None]
            if gc and self.enabled:
                change = float(np.mean([np.abs(np.log(np.asarray(g))).mean() for g in gc]))
                if change > 0.22:
                    hint = "changed"
        self.light_hint = hint

    # ------------------------------------------------------------ calibration
    def start_calibration(self, append=False):
        """append=False: first picture of a new set (head straight). append=True: add another head angle."""
        self.calib_append = append
        self.filter._tsamples = [[], []]
        self.calib_samples = []
        self.calib_result = None                  # None = running, True = picture saved, False = failed
        self.calib_until = time.time() + 3.5      # 0.5 s settle + 3 s capture

    def _calibrate_step(self, frame, now):
        if now < self.calib_until:
            if self.calib_until - now < 3.0:
                lm = self.filter.meter.landmarks(frame)
                if lm is not None:
                    mm = measure(lm)
                    self.calib_samples.append(mm)
                    self.filter.template_sample(frame, mm)
            self.msg_filter = "CALIBRATING: look straight at the camera LENS... %.0f" % max(0, self.calib_until - now)
            return frame
        ok = self.calib_samples
        self.calib_until = 0.0
        self.calib_samples = []
        if len(ok) < 20:
            self.msg_filter = "calibration failed (face not seen) - try again"
            self.filter._tsamples = [[], []]
            self.calib_result = False
            return frame
        mx = [max(r["eyes"][k]["ear"] for r in ok) for k in (0, 1)]
        g = [r for r in ok if all(r["eyes"][k]["ear"] >= 0.85 * mx[k] for k in (0, 1))]
        tg = [np.median([r["eyes"][k]["o"] for r in g], axis=0) for k in (0, 1)]
        yaw = float(np.median([r["yaw"] for r in g]))
        wr = float(np.median([np.log(r["eyes"][0]["W"] / max(r["eyes"][1]["W"], 1e-6)) for r in g]))   # eye-shape turn
        eyew = float(np.median([(r["eyes"][0]["W"] + r["eyes"][1]["W"]) / 2 for r in g]))             # eye size = distance
        append = getattr(self, "calib_append", False)
        if not append:                            # head-straight picture = the reference for everything else
            json.dump(dict(target=[t.tolist() for t in tg], yaw_ref=yaw), open(CALIB, "w"))
            self.filter.target, self.filter.yaw_ref = tg, yaw
        self.filter.reset()
        tok = self.filter.finish_template(EYE_PICTURE, append=append, yaw=yaw, target=tg, wr=wr, eyew=eyew)
        self.last_capture_yaw = yaw
        self.last_capture_wr = wr
        self.msg_filter = "calibration saved" + (" + eye picture saved" if tok else " (eye picture failed)")
        self.calib_result = bool(tok)             # read by the capture window (msg_filter gets overwritten next frame)
        return frame

    def stop(self):
        self.running = False
        self.t_cap.join(timeout=3)
        self.t_proc.join(timeout=3)
        self.scam.stop()
        if self.vcam is not None:
            try:
                self.vcam.close()
            except Exception:
                pass


def run_gui():
    import tkinter as tk
    from PIL import Image, ImageTk
    p = Pipeline()
    p.start()
    root = tk.Tk()
    root.title("EyeCam - eye contact for Teams")
    root.configure(bg="#1e1e1e")
    lbl = tk.Label(root, bg="black")
    lbl.pack(padx=8, pady=8)
    st = tk.Label(root, justify="left", anchor="w", fg="#dddddd", bg="#1e1e1e", font=("Consolas", 10), width=62)
    st.pack(padx=8)
    bar = tk.Frame(root, bg="#1e1e1e")
    bar.pack(padx=8, pady=8, fill="x")

    def toggle():
        p.enabled = not p.enabled
        b1.config(text="Eye contact: ON" if p.enabled else "Eye contact: OFF",
                  bg="#2e7d32" if p.enabled else "#616161")

    def quit_normal():
        p.stop()
        root.destroy()

    b1 = tk.Button(bar, text="Eye contact: ON", bg="#2e7d32", fg="white", command=toggle, width=16)
    b1.pack(side="left", padx=4)
    tk.Button(bar, text="Recalibrate (look at lens)", command=p.start_calibration, width=24).pack(side="left", padx=4)
    tk.Button(bar, text="NORMAL CAMERA\n(release webcam & quit)", bg="#c62828", fg="white", command=quit_normal,
              width=24).pack(side="right", padx=4)

    def tick():
        f = p.preview
        if f is not None:
            img = Image.fromarray(cv2.cvtColor(cv2.resize(f, (480, 270)), cv2.COLOR_BGR2RGB))
            ph = ImageTk.PhotoImage(img)
            lbl.configure(image=ph)
            lbl.image = ph
        st.config(text=f"{p.msg_cam}\n{p.msg_vcam}\n{p.msg_filter}\n"
                       f"fps {p.fps:4.1f}   filter {p.ms:4.1f} ms   CPU {p.cpu:3.0f}%   frames sent {p.sent}")
        root.after(40, tick)

    root.protocol("WM_DELETE_WINDOW", quit_normal)
    tick()
    root.mainloop()


def run_headless(seconds):
    p = Pipeline()
    p.start()
    t0 = time.time()
    rows = []
    while time.time() - t0 < seconds:
        time.sleep(1)
        rows.append((p.fps, p.ms, p.cpu))
        print("fps %.1f  filter %.1f ms  CPU %.0f%%  face=%s  | %s | %s" %
              (p.fps, p.ms, p.cpu, p.face, p.msg_cam, p.msg_vcam), flush=True)
    p.stop()
    r = np.array(rows[2:] or rows)
    print("SUMMARY median fps %.1f, filter %.1f ms, CPU %.0f%% of machine, sent %d frames" %
          (np.median(r[:, 0]), np.median(r[:, 1]), np.median(r[:, 2]), p.sent))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--headless":
        run_headless(float(sys.argv[2]))
    else:
        run_gui()
