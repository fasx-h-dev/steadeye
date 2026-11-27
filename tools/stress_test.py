# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Steadeye stress simulation: many randomized trials on recorded clips (no camera needed).

Each trial picks a random clip segment and random "bad conditions" (dark / bright room, light changing
during the call, blur, sensor noise, low resolution, heavy video compression, a glare spot, the face
shifted or zoomed), runs the eye filter like the live app does, and measures:

  crash      : any exception
  ms         : filter time per frame
  use        : share of frames where the eye picture is drawn
  flicker    : how much MORE the eye area changes frame-to-frame in the output than in the input
               (99th percentile, grey levels). 0 = no extra flicker. Big = visible popping.
  mismatch   : average colour difference between output and input inside the eye box on frames where
               the picture is drawn (grey levels). Large = picture doesn't match the live lighting.

Writes a CSV of all trials and a contact sheet of the worst ones (input on top, output below).
Usage: python tools/stress_test.py <frames_root> <dot_clip> <out_dir> [trials] [frames_per_trial] [seed]
"""
import csv
import glob
import os
import sys
import time
import traceback

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from filters.eye_contact import EyeContactFilter, GazeMeter, measure  # noqa: E402

root, dot_clip, out_dir = sys.argv[1:4]
TRIALS = int(sys.argv[4]) if len(sys.argv) > 4 else 1000
FRAMES = int(sys.argv[5]) if len(sys.argv) > 5 else 20
rng = np.random.default_rng(int(sys.argv[6]) if len(sys.argv) > 6 else 1)
os.makedirs(out_dir, exist_ok=True)
CLIPS = sys.argv[7].split(",") if len(sys.argv) > 7 else ["talk", "midtalk", "screen", "mid", "lens"]


def frames(clip):
    return sorted(glob.glob(os.path.join(root, clip, "*.jpg")))


# ---------------------------------------------------------------- eye picture (built once, clean)
base = EyeContactFilter(calib_path=os.path.join(root, "__none__.json"))
base.P["mode"] = "template"
ss = []
for p in frames(dot_clip):
    fr = cv2.imread(p)
    lm = base.meter.landmarks(fr)
    if lm is not None:
        m = measure(lm); ss.append(m); base.template_sample(fr, m)
base.target = [np.median([s["eyes"][k]["o"] for s in ss], axis=0) for k in (0, 1)]
base.yaw_ref = float(np.median([s["yaw"] for s in ss]))
TMP = os.path.join(out_dir, "_bank.npz")
assert base.finish_template(TMP, yaw=base.yaw_ref, target=base.target,
                            wr=float(np.median([np.log(s["eyes"][0]["W"] / s["eyes"][1]["W"]) for s in ss])))
cache = {c: [cv2.imread(p) for p in frames(c)] for c in CLIPS}


# ---------------------------------------------------------------- random conditions
def make_condition():
    c = dict(
        gain=float(rng.choice([1.0, rng.uniform(0.35, 0.7), rng.uniform(1.2, 1.6)], p=[0.4, 0.35, 0.25])),
        drift=float(rng.choice([0.0, rng.uniform(-0.35, 0.35)], p=[0.6, 0.4])),   # light changes during trial
        blur=float(rng.choice([0, rng.uniform(0.8, 2.5)], p=[0.6, 0.4])),
        noise=float(rng.choice([0, rng.uniform(4, 14)], p=[0.6, 0.4])),
        scale=float(rng.choice([1.0, 0.666, 0.5], p=[0.5, 0.3, 0.2])),             # 720p / 480p / 360p camera
        jpeg=int(rng.choice([95, rng.integers(25, 60)], p=[0.6, 0.4])),
        glare=bool(rng.random() < 0.25),
        shift=(int(rng.integers(-80, 80)), int(rng.integers(-40, 40))) if rng.random() < 0.4 else (0, 0),
        zoom=float(rng.choice([1.0, rng.uniform(0.85, 1.15)], p=[0.6, 0.4])),
    )
    c["gx"], c["gy"] = int(rng.integers(500, 780)), int(rng.integers(250, 420))
    return c


def degrade(img, c, t):
    h, w = img.shape[:2]
    if c["zoom"] != 1.0 or c["shift"] != (0, 0):
        M = cv2.getRotationMatrix2D((w / 2, h / 2), 0, c["zoom"])
        M[:, 2] += c["shift"]
        img = cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REFLECT)
    g = c["gain"] * (1 + c["drift"] * t)
    img = np.clip(img.astype(np.float32) * g, 0, 255)
    if c["glare"]:
        yy, xx = np.mgrid[0:h, 0:w]
        img += 120 * np.exp(-(((xx - c["gx"]) ** 2 + (yy - c["gy"]) ** 2) / (2 * 18.0 ** 2)))[..., None]
    if c["noise"]:
        img += rng.normal(0, c["noise"], img.shape)
    img = np.clip(img, 0, 255).astype(np.uint8)
    if c["blur"]:
        img = cv2.GaussianBlur(img, (0, 0), c["blur"])
    if c["scale"] != 1.0:
        small = cv2.resize(img, (int(w * c["scale"]), int(h * c["scale"])), interpolation=cv2.INTER_AREA)
        img = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    ok, enc = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, c["jpeg"]])
    return cv2.imdecode(enc, cv2.IMREAD_COLOR)


# ---------------------------------------------------------------- trials
meter = GazeMeter()
rows, worst = [], []
t0 = time.time()
for trial in range(TRIALS):
    clip = CLIPS[int(rng.integers(len(CLIPS)))]
    seq = cache[clip]
    start = int(rng.integers(0, max(1, len(seq) - FRAMES)))
    cond = make_condition()
    f = EyeContactFilter(calib_path=os.path.join(root, "__none__.json"))
    f.P["mode"] = "template"
    f.target, f.yaw_ref = base.target, base.yaw_ref
    f.load_template(TMP)
    f.nf = 30                                   # skip the warm-up (as if the app had been running)
    crash, ms, used, d_in, d_out, mism, cont = 0, [], [], [], [], [], []
    prev_in = prev_out = None
    box = None
    sample = None
    for j in range(FRAMES):
        fr = degrade(seq[min(start + j, len(seq) - 1)], cond, j / max(1, FRAMES - 1))
        a = time.perf_counter()
        try:
            out = f.apply(fr.copy(), t=j / 30.0)
        except Exception:
            crash += 1
            out = fr
            if crash == 1:
                traceback.print_exc()
        ms.append((time.perf_counter() - a) * 1000)
        if box is None:
            lm = meter.landmarks(fr)
            if lm is None:
                continue
            e = measure(lm)["eyes"][0]
            cx, cy = e["mid"].astype(int); W = max(int(e["W"]), 8)
            box = (max(0, cy - W // 2), cy + W // 2, max(0, cx - W), cx + W)
        y0, y1, x0, x1 = box
        ci, co = fr[y0:y1, x0:x1].astype(np.float32), out[y0:y1, x0:x1].astype(np.float32)
        if ci.size == 0:
            continue
        if prev_in is not None and prev_in.shape == ci.shape:
            d_in.append(float(np.abs(ci - prev_in).mean())); d_out.append(float(np.abs(co - prev_out).mean()))
        prev_in, prev_out = ci, co
        g = float(np.mean([e["shift_px"][0] for e in f.info["eyes"]])) if f.info else 0.0
        used.append(g > 0.5)
        if g > 0.5:
            mism.append(float(np.abs(co.mean(axis=(0, 1)) - ci.mean(axis=(0, 1))).mean()))
            cont.append(abs(float(co.std()) - float(ci.std())))
            if sample is None or j == FRAMES // 2:
                sample = (fr[max(0, y0 - 10):y1 + 10, max(0, x0 - 30):x1 + 30].copy(),
                          out[max(0, y0 - 10):y1 + 10, max(0, x0 - 30):x1 + 30].copy())
    extra = (np.percentile(d_out, 99) - np.percentile(d_in, 99)) if d_out else 0.0
    row = dict(trial=trial, clip=clip, crash=crash, ms=float(np.median(ms)), use=100 * float(np.mean(used)) if used else 0.0,
               flicker=float(extra), mismatch=float(np.mean(mism)) if mism else 0.0,
               contrast=float(np.mean(cont)) if cont else 0.0,
               gain=round(cond["gain"], 2), drift=round(cond["drift"], 2), blur=round(cond["blur"], 1),
               noise=round(cond["noise"], 1), scale=cond["scale"], jpeg=cond["jpeg"], glare=cond["glare"],
               shift="%d/%d" % cond["shift"], zoom=round(cond["zoom"], 2))
    rows.append(row)
    if sample is not None:
        worst.append((row["flicker"] + row["mismatch"] + row["contrast"], row, sample))
    if (trial + 1) % 50 == 0:
        print("%d/%d trials, %.0f s" % (trial + 1, TRIALS, time.time() - t0), flush=True)

with open(os.path.join(out_dir, "stress_results.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

R = {k: np.array([r[k] for r in rows], float) for k in ("crash", "ms", "use", "flicker", "mismatch", "contrast")}
print("\n=== %d trials x %d frames ===" % (len(rows), FRAMES))
print("crashes: %d trials" % int((R["crash"] > 0).sum()))
for k in ("ms", "use", "flicker", "mismatch", "contrast"):
    print("%-9s median %6.2f | p90 %6.2f | p99 %6.2f | max %6.2f" % (k, np.median(R[k]), *np.percentile(R[k], [90, 99, 100])))


def by(name, test):
    sel = [r for r in rows if test(r)]
    if sel:
        print("  %-22s n=%4d  use %5.1f%%  flicker %5.2f  mismatch %5.2f  contrast %5.2f" % (
            name, len(sel), np.mean([r["use"] for r in sel]), np.mean([r["flicker"] for r in sel]),
            np.mean([r["mismatch"] for r in sel]), np.mean([r["contrast"] for r in sel])))


print("by condition:")
by("clean-ish", lambda r: r["gain"] == 1.0 and not r["blur"] and not r["noise"] and r["scale"] == 1.0 and r["jpeg"] == 95 and not r["glare"])
by("dark room", lambda r: r["gain"] < 0.75)
by("bright room", lambda r: r["gain"] > 1.15)
by("light changing", lambda r: abs(r["drift"]) > 0)
by("blur", lambda r: r["blur"] > 0)
by("noise", lambda r: r["noise"] > 0)
by("480p", lambda r: r["scale"] == 0.666)
by("360p", lambda r: r["scale"] == 0.5)
by("heavy compression", lambda r: r["jpeg"] < 90)
by("glare spot", lambda r: r["glare"])
by("bright + blur", lambda r: r["gain"] > 1.15 and r["blur"] > 1.8)
by("face moved/zoomed", lambda r: r["shift"] != "0/0" or r["zoom"] != 1.0)

worst.sort(key=lambda x: -x[0])
tiles = []
for score, row, (ci, co) in worst[:12]:
    ci = cv2.resize(ci, (320, 140)); co = cv2.resize(co, (320, 140))
    t = np.vstack([ci, co])
    cv2.putText(t, "#%d f%.1f m%.1f c%.1f" % (row["trial"], row["flicker"], row["mismatch"], row["contrast"]), (4, 14),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    tiles.append(t)
if tiles:
    while len(tiles) % 4:
        tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(os.path.join(out_dir, "worst_cases.png"), np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]))
print("worst cases:", [(r["trial"], round(s, 1)) for s, r, _ in worst[:12]])
