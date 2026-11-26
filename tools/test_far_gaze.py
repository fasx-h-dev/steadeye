# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Far-gaze test: simulates looking past the screen by moving the saved "looking at the dot" position away
from where the real eyes are (so the real gaze looks far off), sweeping from near to far and back.
Checks the two bugs Faisal saw:
  * cross-eyed: one eye drawn while the other is not  -> must be 0 frames
  * ghost: frames that are half-blended (0.1 < g < 0.9) -> should be few (only the short switch)
Usage: python tools/test_far_gaze.py <frames_root> <dot_clip> <test_clip>"""
import glob
import os
import sys
import tempfile

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from filters.eye_contact import EyeContactFilter, measure  # noqa: E402

root, dot_clip, test_clip = sys.argv[1:4]
tmp = os.path.join(tempfile.mkdtemp(), "b.npz")
f = EyeContactFilter(calib_path="x"); f.P["mode"] = "template"; ss = []
for p in sorted(glob.glob(os.path.join(root, dot_clip, "*.jpg"))):
    fr = cv2.imread(p); lm = f.meter.landmarks(fr)
    if lm is not None:
        mm = measure(lm); ss.append(mm); f.template_sample(fr, mm)
tg = [np.median([s["eyes"][k]["o"] for s in ss], axis=0) for k in (0, 1)]
f.finish_template(tmp, yaw=float(np.median([s["yaw"] for s in ss])), target=tg)
frames = [cv2.imread(p) for p in sorted(glob.glob(os.path.join(root, test_clip, "*.jpg")))]

g_ = EyeContactFilter(calib_path="x"); g_.P["mode"] = "template"; g_.load_template(tmp); g_.reset(); g_.nf = 30
n = len(frames)
cross = half = drawn = 0
switches, prev_on = 0, None
for i, fr in enumerate(frames):
    # offset sweeps 0 -> 0.6 -> 0 eye-widths (left), like looking past the screen edge and back
    off = 0.6 * np.sin(np.pi * i / (n - 1))
    g_.target = [tg[0] + np.array([off, 0.0]), tg[1] + np.array([off, 0.0])]
    g_.bank[0]["target"] = g_.target
    g_.apply(fr.copy(), t=i / 30)
    if not g_.info:
        continue
    gs = [e["shift_px"][0] for e in g_.info["eyes"]]
    on = [x > 0.02 for x in gs]
    if on[0] != on[1]:
        cross += 1
    if any(0.1 < x < 0.9 for x in gs):
        half += 1
    if all(on):
        drawn += 1
    if prev_on is not None and all(on) != prev_on:
        switches += 1
    prev_on = all(on)
print("frames %d | cross-eyed frames %d | half-blended frames %d | picture on %d | on/off switches %d" % (
    n, cross, half, drawn, switches))
