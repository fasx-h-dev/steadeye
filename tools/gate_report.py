# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Why is the eye picture switched off? Tally the gate reasons per clip.
Usage: python tools/gate_report.py <frames_root> <lens_clip> <clip> [<clip> ...]"""
import glob
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from filters.eye_contact import EyeContactFilter, measure  # noqa: E402

root, lens, clips = sys.argv[1], sys.argv[2], sys.argv[3:]
f = EyeContactFilter(calib_path=os.path.join(root, "__none__.json"))
f.P["mode"] = "template"
ss = []
for p in sorted(glob.glob(os.path.join(root, lens, "*.jpg"))):
    fr = cv2.imread(p)
    lm = f.meter.landmarks(fr)
    if lm is not None:
        m = measure(lm); ss.append(m); f.template_sample(fr, m)
f.target = [np.median([s["eyes"][k]["o"] for s in ss], axis=0) for k in (0, 1)]
f.yaw_ref = float(np.median([s["yaw"] for s in ss]))          # same as the live capture does
f.finish_template(os.path.join(os.environ.get("TEMP", "."), "gl_gate.npz"))
print("ear_ref", [round(x, 3) for x in f.ear_ref], "yaw_ref", round(f.yaw_ref, 3))
for clip in clips:
    f.reset()
    rows = []
    for i, p in enumerate(sorted(glob.glob(os.path.join(root, clip, "*.jpg")))):
        f.apply(cv2.imread(p), t=i / 30.0)
        if f.info:
            for e in f.info["eyes"]:
                rows.append((e["shift_px"][0], e["gate"]["lid"], e["gate"]["pose"], e["gate"]["en"], e["gate"]["lock"],
                             e["gate"]["ratio"], f.info["yaw"]))
    r = np.array(rows)
    # blink-cut events (lock jumps to its max) for eye 0: real blink if the ratio really drops below 0.65 within 6 frames
    e0 = r[0::2]
    ev = [j for j in range(1, len(e0)) if e0[j, 4] >= 4 and e0[j - 1, 4] < 4]
    real = sum(1 for j in ev if e0[j:j + 6, 5].min() < 0.65)
    print("   %s: blink-cut events %d, real blinks among them %d, all real blinks (ratio<0.65 dips) %d" % (
        clip, len(ev), real, sum(1 for j in range(1, len(e0)) if e0[j, 5] < 0.65 <= e0[j - 1, 5])))
    off = r[:, 0] < 0.5
    print("%-8s eye-frames %d  off %.0f%% | of the OFF ones: lid<0.5 %.0f%%  pose<0.5 %.0f%%  far-gaze %.0f%%  blink-cut %.0f%% |"
          " ratio median %.2f  yaw median %.3f" % (
              clip, len(r), 100 * off.mean(), 100 * (r[off, 1] < 0.5).mean(), 100 * (r[off, 2] < 0.5).mean(),
              100 * (r[off, 3] > 0.3).mean(), 100 * (r[off, 4] > 0).mean(), np.median(r[:, 5]), np.median(r[:, 6])))
