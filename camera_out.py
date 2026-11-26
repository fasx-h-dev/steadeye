# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Sends Steadeye's video to "Steadeye Camera" (our own Windows 11 virtual camera, see camera/).

How it works:
  * SteadeyeCamera.exe (hidden helper) registers the camera with Windows while Steadeye runs.
    It quits by itself when Steadeye exits or crashes.
  * When an app (Teams, Zoom, Camera) opens the camera, Windows loads our camera code, which creates a
    shared memory block "Global\\SteadeyeCameraFrame". This class writes each finished frame into it.
  * Needs a one-time setup with admin rights (registers the camera DLL): see camera/install_camera.ps1.
No GPL third-party code is used here, so this path can also be offered under a commercial license.
"""
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import time
import winreg

import cv2
import numpy as np

NAME = "Global\\SteadeyeCameraFrame"
QUIT_EVENT = "Local\\SteadeyeCameraQuit"
CLSID = "{1DBC040B-018C-4929-B0B1-9000E41D94D5}"
W, H, HEADER = 1280, 720, 64
SIZE = HEADER + W * H * 4
MAGIC = 0x59455453                      # 'STEY'

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenFileMappingW.restype = wt.HANDLE
k32.OpenFileMappingW.argtypes = [wt.DWORD, wt.BOOL, wt.LPCWSTR]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [wt.HANDLE, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.c_size_t]
k32.UnmapViewOfFile.argtypes = [ctypes.c_void_p]
k32.OpenEventW.restype = wt.HANDLE
k32.OpenEventW.argtypes = [wt.DWORD, wt.BOOL, wt.LPCWSTR]
FILE_MAP_WRITE = 0x0002
EVENT_MODIFY_STATE = 0x0002


def camera_registered():
    """True if the one-time camera setup (admin) was done."""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"Software\Classes\CLSID\%s\InprocServer32" % CLSID) as k:
            path = winreg.QueryValueEx(k, None)[0]
        return os.path.exists(path)
    except OSError:
        return False


def host_exe():
    """Where SteadeyeCamera.exe is: next to the packaged app, or the developer build folder."""
    bases = [os.path.dirname(sys.executable), getattr(sys, "_MEIPASS", "")] if getattr(sys, "frozen", False) \
        else [os.path.dirname(os.path.abspath(__file__))]
    for base in filter(None, bases):
        for p in (os.path.join(base, "camera", "SteadeyeCamera.exe"),          # installed (installer.iss)
                  os.path.join(base, "camera", "VCamSample.exe"),              # packaged folder (_internal)
                  os.path.join(base, "camera", "x64", "Release", "VCamSample.exe")):   # developer build
            if os.path.exists(p):
                return p
    return None


class SteadeyeCameraOut:
    def __init__(self):
        self.proc = None
        self.map = None
        self.view = None
        self.pixels = None
        self.header = None
        self.seq = 0
        self.last_try = 0.0
        self.status = "Steadeye Camera: not set up (optional)"

    def start(self):
        if not camera_registered():
            self.status = "Steadeye Camera: not set up (one-time setup needed)"
            return
        exe = host_exe()
        if exe is None:
            self.status = "Steadeye Camera: helper missing"
            return
        try:
            self.proc = subprocess.Popen([exe, "--parent", str(os.getpid())], creationflags=0x08000000)  # no window
            self.status = "Steadeye Camera: ready (waiting for an app to use it)"
        except OSError as e:
            self.status = "Steadeye Camera: could not start (%s)" % e

    def _open(self):
        now = time.time()
        if self.view is not None or now - self.last_try < 1.0:
            return self.view is not None
        self.last_try = now
        h = k32.OpenFileMappingW(FILE_MAP_WRITE, False, NAME)
        if not h:
            return False                                   # no app is using the camera right now
        v = k32.MapViewOfFile(h, FILE_MAP_WRITE, 0, 0, SIZE)
        if not v:
            k32.CloseHandle(h)
            return False
        self.map, self.view = h, v
        buf = (ctypes.c_ubyte * SIZE).from_address(v)
        arr = np.frombuffer(buf, np.uint8)
        self.header = arr[:HEADER]
        self.pixels = arr[HEADER:].reshape(H, W, 4)
        return True

    def send(self, frame_bgr):
        """Write one frame (any size BGR). Cheap no-op when no app is using Steadeye Camera."""
        if self.proc is None or not self._open():
            return
        if self.proc.poll() is not None:                   # helper ended: camera is gone
            self.status = "Steadeye Camera: helper stopped"
            return
        if frame_bgr.shape[1] != W or frame_bgr.shape[0] != H:
            frame_bgr = cv2.resize(frame_bgr, (W, H))
        cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2BGRA, dst=self.pixels)
        hdr = self.header.view(np.uint32)
        hdr[0], hdr[1], hdr[2], hdr[3] = MAGIC, W, H, W * 4
        self.seq += 1
        self.header[24:32].view(np.uint64)[0] = int(time.monotonic() * 1000)
        self.header[16:24].view(np.int64)[0] = self.seq      # written last: tells the camera "new frame"
        self.status = "Steadeye Camera: ON (sending video)"

    def stop(self):
        try:
            ev = k32.OpenEventW(EVENT_MODIFY_STATE, False, QUIT_EVENT)
            if ev:
                k32.SetEvent(ev)
                k32.CloseHandle(ev)
        except Exception:
            pass
        if self.proc is not None:
            try:
                self.proc.wait(timeout=3)
            except Exception:
                self.proc.kill()
        if self.view:
            k32.UnmapViewOfFile(self.view)
            k32.CloseHandle(self.map)
            self.view = self.map = None
