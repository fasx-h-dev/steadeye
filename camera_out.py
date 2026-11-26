# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Sends Steadeye's video to "Steadeye Camera", our own virtual webcam (Windows 10 and 11).

Steadeye Camera is camera_ds/ (based on Softcam, MIT): a DirectShow camera that Teams, Zoom, Meet in
Chrome/Edge, Discord etc. list like a normal webcam. The camera DLL is registered once at install time
(needs admin); after that this module creates the camera while Steadeye runs and streams frames into it.
No OBS and no GPL code are involved.
"""
import ctypes
import os
import sys
import winreg

import cv2
import numpy as np

CLSID = "{D05045D5-26FD-46B7-9736-6D276CC9F087}"
W, H, FPS = 1280, 720, 30.0


def registered_dll():
    """Path of the registered 64-bit Steadeye Camera DLL, or None if setup was not done."""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"Software\Classes\CLSID\%s\InprocServer32" % CLSID,
                            0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            path = winreg.QueryValueEx(k, None)[0]
        return path if os.path.exists(path) else None
    except OSError:
        return None


def find_dll():
    """The DLL to load: the registered one (installed app) or the developer build."""
    dll = registered_dll()
    if dll:
        return dll
    here = os.path.dirname(os.path.abspath(__file__))
    bases = [getattr(sys, "_MEIPASS", ""), os.path.dirname(sys.executable), here]
    for base in filter(None, bases):
        for p in (os.path.join(base, "camera_ds", "softcam.dll"),
                  os.path.join(base, "camera_ds", "dist", "bin", "x64", "softcam.dll")):
            if os.path.exists(p):
                return p
    return None


class SteadeyeCameraOut:
    def __init__(self):
        self.lib = None
        self.cam = None
        self.status = "Steadeye Camera: starting"

    def start(self):
        if registered_dll() is None:
            self.status = "Steadeye Camera: not installed (run the Steadeye installer)"
            return
        try:
            self.lib = ctypes.CDLL(find_dll())
            self.lib.scCreateCamera.restype = ctypes.c_void_p
            self.lib.scCreateCamera.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_float]
            self.lib.scSendFrame.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            self.lib.scDeleteCamera.argtypes = [ctypes.c_void_p]
            self.lib.scIsConnected.restype = ctypes.c_bool
            self.lib.scIsConnected.argtypes = [ctypes.c_void_p]
            # framerate 0 = send each frame as soon as it is ready (our camera already paces at ~30 fps)
            self.cam = self.lib.scCreateCamera(W, H, 0.0)
            self.status = ("Steadeye Camera: ready" if self.cam else
                           "Steadeye Camera: already in use by another Steadeye")
        except OSError as e:
            self.status = "Steadeye Camera: could not load (%s)" % str(e)[:40]

    def send(self, frame_bgr):
        """Send one BGR frame (any size). Cheap when no app is watching."""
        if not self.cam:
            return
        if frame_bgr.shape[1] != W or frame_bgr.shape[0] != H:
            frame_bgr = cv2.resize(frame_bgr, (W, H))
        # BGR, top-down (Softcam handles the DirectShow bottom-up layout itself - verified by
        # tools/test_steadeye_camera.py: an extra flip here made the picture upside down)
        buf = np.ascontiguousarray(frame_bgr)
        self.lib.scSendFrame(self.cam, buf.ctypes.data)
        self.status = "Steadeye Camera: ON (in use)" if self.lib.scIsConnected(self.cam) else "Steadeye Camera: ready"

    def stop(self):
        if self.cam:
            try:
                self.lib.scDeleteCamera(self.cam)
            except Exception:
                pass
            self.cam = None
