# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""End-to-end test of Steadeye Camera (no real webcam is opened).
Creates the camera, streams a test pattern (purple, yellow box at the TOP-LEFT, text) for ~8 s, and reads it
back through DirectShow like a video app would - opening only the device named "Steadeye Camera".
Checks: frames arrive, size, fps, colour, and orientation (yellow box must be top-left, not upside down).
Usage: python tools/test_steadeye_camera.py"""
import os
import sys
import threading
import time

import cv2
import numpy as np
from pygrabber.dshow_graph import FilterGraph

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import camera_out  # noqa: E402

out = camera_out.SteadeyeCameraOut()
out.start()
print("camera:", out.status, "| dll:", camera_out.find_dll())
stop = False


def writer():
    n = 0
    while not stop:
        f = np.zeros((720, 1280, 3), np.uint8)
        f[:] = (90, 40, 160)                                        # purple (BGR)
        cv2.rectangle(f, (40, 40), (240, 200), (0, 255, 255), -1)   # yellow box TOP-LEFT
        cv2.putText(f, "STEADEYE TEST %d" % n, (300, 400), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 4)
        out.send(f)
        n += 1
        time.sleep(1 / 30)


threading.Thread(target=writer, daemon=True).start()
names = FilterGraph().get_input_devices()
idx = names.index("Steadeye Camera")
cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
t0, frames, good, last = time.time(), 0, 0, None
while time.time() - t0 < 8:
    ok, f = cap.read()
    if ok and f is not None:
        frames += 1
        last = f
        tl = f[60:180, 60:220].reshape(-1, 3).mean(axis=0)          # where the yellow box should be
        bl = f[540:660, 60:220].reshape(-1, 3).mean(axis=0)         # where it would be if upside down
        if tl[1] > 200 and tl[2] > 200 and tl[0] < 80 and bl[1] < 100:
            good += 1
cap.release()
print("device %d 'Steadeye Camera': %d frames in 8 s (%.1f fps), size %s, correct test pattern + orientation: %d" % (
    idx, frames, frames / 8, None if last is None else "%dx%d" % (last.shape[1], last.shape[0]), good))
if last is not None:
    cv2.imwrite(os.path.join(os.environ.get("TEMP", "."), "steadeye_camera_test.png"), last)
print("status while watched:", out.status)
print("RESULT:", "PASS" if good > 0.8 * max(frames, 1) and frames > 100 else "FAIL")
stop = True
time.sleep(0.2)
out.stop()
