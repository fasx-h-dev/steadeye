# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Weak-laptop simulation: limits this process to N CPU cores and measures the per-frame cost of the full
eye filter (face tracking + eye picture) on a recorded clip, with and without low-power mode.
30 fps needs < 33 ms per frame (plus camera + output overhead, so ~25 ms is the comfortable limit).
This approximates fewer cores only; a weak laptop's cores are also slower, so treat results as optimistic.
Usage: python tools/weak_laptop_test.py <frames_root> <dot_clip> <test_clip> <cores>"""
import ctypes
import glob
import os
import sys
import tempfile
import time

root, dot_clip, test_clip, cores = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
mask = (1 << cores) - 1
ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.windll.kernel32.GetCurrentProcess(), mask)
os.environ["OMP_NUM_THREADS"] = str(cores)

import cv2  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from filters.eye_contact import EyeContactFilter, measure  # noqa: E402

tmp = os.path.join(tempfile.mkdtemp(), "b.npz")
f = EyeContactFilter(calib_path="x"); f.P["mode"] = "template"; ss = []
for p in sorted(glob.glob(os.path.join(root, dot_clip, "*.jpg"))):
    fr = cv2.imread(p); lm = f.meter.landmarks(fr)
    if lm is not None:
        m = measure(lm); ss.append(m); f.template_sample(fr, m)
tg = [np.median([s["eyes"][k]["o"] for s in ss], axis=0) for k in (0, 1)]
f.finish_template(tmp, yaw=float(np.median([s["yaw"] for s in ss])), target=tg)
frames = [cv2.imread(p) for p in sorted(glob.glob(os.path.join(root, test_clip, "*.jpg")))]
for low in (False, True):
    g = EyeContactFilter(calib_path="x"); g.P["mode"] = "template"; g.target = tg; g.load_template(tmp); g.skip_mesh = low
    for fr in frames[:15]:
        g.apply(fr.copy(), t=0)
    g.reset(); g.nf = 30; ts = []
    for i, fr in enumerate(frames):
        t0 = time.perf_counter(); g.apply(fr.copy(), t=i / 30); ts.append((time.perf_counter() - t0) * 1000)
    ts = np.array(ts)
    print("%d core(s), low-power %-5s: median %5.1f ms, p95 %5.1f ms -> about %d fps max" % (
        cores, low, np.median(ts), np.percentile(ts, 95), int(1000 / max(np.percentile(ts, 95), 1))))
