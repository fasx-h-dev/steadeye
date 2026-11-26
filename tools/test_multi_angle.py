# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Functional test of the multi-angle eye-picture bank (no camera needed).
Builds 3 pictures from a 'look at the dot' clip, pretends they were taken at 3 head angles,
runs a test clip, and reports how often the picture is used and whether the switching between
angles is smooth (frame-to-frame change of the drawn eye). Writes nothing permanent.
Usage: python tools/test_multi_angle.py <frames_root> <dot_clip> <test_clip> [sheet.png]"""
import glob
import os
import sys
import tempfile

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from filters.eye_contact import EyeContactFilter, measure  # noqa: E402

root, dot_clip, test_clip = sys.argv[1:4]
sheet_out = sys.argv[4] if len(sys.argv) > 4 else None
tmp = os.path.join(tempfile.mkdtemp(), "bank.npz")


def build(f, frames, yaw_offset, append):
    ss = []
    for p in frames:
        fr = cv2.imread(p)
        lm = f.meter.landmarks(fr)
        if lm is not None:
            m = measure(lm); ss.append(m); f.template_sample(fr, m)
    tg = [np.median([s["eyes"][k]["o"] for s in ss], axis=0) for k in (0, 1)]
    yaw = float(np.median([s["yaw"] for s in ss])) + yaw_offset
    wr = float(np.median([np.log(s["eyes"][0]["W"] / s["eyes"][1]["W"]) for s in ss])) + yaw_offset * 1.5
    if not append:
        f.target, f.yaw_ref = tg, yaw
    assert f.finish_template(tmp, append=append, yaw=yaw, target=tg, wr=wr)


lens = sorted(glob.glob(os.path.join(root, dot_clip, "*.jpg")))
test = sorted(glob.glob(os.path.join(root, test_clip, "*.jpg")))
results = {}
for label, offsets in (("1 picture", [0.0]), ("3 pictures", [0.0, -0.06, 0.06])):
    f = EyeContactFilter(calib_path=os.path.join(root, "__none__.json"))
    f.P["mode"] = "template"
    for j, off in enumerate(offsets):
        build(f, lens, off, append=j > 0)
    f.load_template(tmp)                        # also tests reading the multi-angle file back
    f.intensity = 1.0
    f.reset()
    used, prev_eye, jumps, tiles = [], None, [], []
    for i, p in enumerate(test):
        fr = cv2.imread(p)
        out = f.apply(fr.copy(), t=i / 30.0)
        if f.info:
            used.append(np.mean([e["shift_px"][0] for e in f.info["eyes"]]) > 0.5)
            lm = f.meter.landmarks(fr)
            if lm is not None:
                e = measure(lm)["eyes"][0]
                cx, cy = e["mid"].astype(int); W = int(e["W"])
                crop = cv2.resize(out[cy - W // 2:cy + W // 2, cx - W:cx + W], (96, 48)).astype(np.float32)
                if prev_eye is not None and crop.shape == prev_eye.shape:
                    jumps.append(float(np.abs(crop - prev_eye).mean()))
                prev_eye = crop
                if sheet_out and label == "3 pictures" and i % 30 == 0 and len(tiles) < 8:
                    tiles.append(np.vstack([cv2.resize(fr[cy - W:cy + W, cx - 2 * W:cx + 2 * W], (320, 160)),
                                            cv2.resize(out[cy - W:cy + W, cx - 2 * W:cx + 2 * W], (320, 160))]))
    results[label] = (len(f.bank), 100 * np.mean(used), np.percentile(jumps, 99) if jumps else float("nan"))
    if tiles:
        cv2.imwrite(sheet_out, np.hstack(tiles[:4]) if len(tiles) < 8 else np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:8])]))

for label, (n, u, j99) in results.items():
    print("%-10s  pictures in file %d | picture in use %4.0f%% | worst frame-to-frame eye change (99th pct) %.1f" % (label, n, u, j99))
