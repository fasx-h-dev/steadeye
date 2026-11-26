# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Measure how much the iris still moves left/right in the Steadeye output.

Builds an eye picture from a 'look at the lens' clip, runs the filter on test clips, then finds the iris
AGAIN in the output frames (separate FaceMesh) and compares with the input:
  - horiz std   : spread of left/right iris position (pixels)
  - jump/frame  : average frame-to-frame left/right iris jump (pixels)  -> reading saccades show up here
  - |off| mean  : average distance of the iris from the lens-gaze spot (pixels)
  - locked %    : share of frames where the eye picture was in use
Usage: python tools/measure_lock.py <frames_root> <lens_clip> <clip> [<clip> ...] [--sheet OUT.png]
"""
import glob
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from filters.eye_contact import EyeContactFilter, GazeMeter, measure  # noqa: E402


def frames(root, clip):
    return sorted(glob.glob(os.path.join(root, clip, "*.jpg")))


def iris_px(meter, img, target):
    lm = meter.landmarks(img)
    if lm is None:
        return None
    m = measure(lm)
    # horizontal + vertical offset from the lens-gaze spot, in pixels, averaged over both eyes
    d = [(m["eyes"][k]["o"] - target[k]) * m["eyes"][k]["W"] for k in (0, 1)]
    return np.mean(d, axis=0), np.mean([e["ear"] for e in m["eyes"]])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sheet_out = sys.argv[sys.argv.index("--sheet") + 1] if "--sheet" in sys.argv else None
    if sheet_out in args:
        args.remove(sheet_out)
    root, lens, clips = args[0], args[1], args[2:]
    f = EyeContactFilter(calib_path=os.path.join(root, "__none__.json"))
    f.P["mode"] = "template"
    samples = []
    for p in frames(root, lens):
        fr = cv2.imread(p)
        lm = f.meter.landmarks(fr)
        if lm is None:
            continue
        m = measure(lm)
        samples.append(m)
        f.template_sample(fr, m)
    f.target = [np.median([s["eyes"][k]["o"] for s in samples], axis=0) for k in (0, 1)]
    f.yaw_ref = float(np.median([s["yaw"] for s in samples]))   # same as the live capture does
    tmp = os.path.join(os.environ.get("TEMP", "."), "gl_measure_tmpl.npz")
    assert f.finish_template(tmp), "could not build eye picture from lens clip"
    f.intensity = 1.0
    print("eye picture from %d lens frames" % len(samples))
    print("%-9s %6s | %-24s | %-24s | %-22s | %s" % ("clip", "frames", "horiz std px  in -> out", "jump/frame px in -> out",
                                                     "|off| mean px in -> out", "locked %"))
    tiles = []
    for clip in clips:
        f.reset()
        mi, mo = GazeMeter(), GazeMeter()
        xin, xout, din, dout, locked = [], [], [], [], []
        for i, p in enumerate(frames(root, clip)):
            fr = cv2.imread(p)
            out = f.apply(fr.copy(), t=i / 30.0)
            a, b = iris_px(mi, fr, f.target), iris_px(mo, out, f.target)
            if a is None or b is None or f.info is None:
                continue
            g = float(np.mean([e["shift_px"][0] for e in f.info["eyes"]]))
            locked.append(g > 0.5)
            if a[1] < 0.18:          # skip blink frames for the iris stats (landmarks meaningless)
                continue
            xin.append(a[0][0]); xout.append(b[0][0])
            din.append(np.linalg.norm(a[0])); dout.append(np.linalg.norm(b[0]))
            if sheet_out and i % 25 == 0 and len(tiles) < 8:
                lm = f.meter.landmarks(fr)
                if lm is not None:
                    m = measure(lm)
                    cx, cy = (m["eyes"][0]["mid"] + m["eyes"][1]["mid"]) / 2
                    W = m["eyes"][0]["W"]
                    x0, y0 = int(cx - 2.2 * W), int(cy - 0.6 * W)
                    crop = lambda im: cv2.resize(im[max(0, y0):y0 + int(1.2 * W), max(0, x0):x0 + int(4.4 * W)], (440, 120),
                                                 interpolation=cv2.INTER_CUBIC)
                    tiles.append(np.vstack([crop(fr), crop(out), np.zeros((6, 440, 3), np.uint8)]))
        xin, xout = np.array(xin), np.array(xout)
        jin = np.abs(np.diff(xin)).mean() if len(xin) > 2 else float("nan")
        jout = np.abs(np.diff(xout)).mean() if len(xout) > 2 else float("nan")
        print("%-9s %6d | %8.2f -> %-13.2f | %8.2f -> %-13.2f | %8.2f -> %-11.2f | %5.0f" % (
            clip, len(xin), xin.std(), xout.std(), jin, jout, np.mean(din), np.mean(dout), 100 * np.mean(locked)))
    if sheet_out and tiles:
        cv2.imwrite(sheet_out, np.vstack(tiles))
        print("sheet:", sheet_out)


if __name__ == "__main__":
    main()
