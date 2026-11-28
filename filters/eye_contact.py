# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Eye-contact filter.

Default mode "template" (Steadeye's method): a stored picture of the user's eyes looking at the
chosen spot is warped onto the live eye geometry every frame (MediaPipe FaceMesh landmarks),
light-matched, and drawn only inside the live eyelid opening, so real lids, lashes, glasses and
reflections stay live. It glides in and out aligned with the real iris (no double eye) and steps
aside on blinks, squints, wide eyes, fast head moves, big head turns and far-off gaze.

Older modes kept for comparison: "paste" (move the real iris), "synth" (redraw an iris), "warp".
"""
import json
import os
import time

import cv2
import mediapipe as mp
import numpy as np

try:
    from filters.base import BaseFilter
except ImportError:
    from .base import BaseFilter

# MediaPipe FaceMesh (refine_landmarks=True) indices.
# "R" = the eye on the LEFT side of the image, "L" = RIGHT side of the image.
EYES = [
    dict(name="R", poly=[33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163, 7],
         iris=468, ring=[469, 470, 471, 472], corners=(33, 133),
         ear=[(159, 145), (158, 153), (160, 144)]),
    dict(name="L", poly=[362, 398, 384, 385, 386, 387, 388, 466, 263, 249, 390, 373, 374, 380, 381, 382],
         iris=473, ring=[474, 475, 476, 477], corners=(362, 263),
         ear=[(386, 374), (385, 380), (387, 373)]),
]

DEFAULTS = dict(
    dead0=0.004,   # gaze error (fraction of eye width) below which we do nothing
    dead1=0.012,   # ...and above which we apply the full correction
    cap=0.45,      # max shift, fraction of eye width (never cross-eyed)
    strength=0.85, # share of the gaze error removed (<1 keeps a little natural life, avoids a dead stare)
    iris_scale=0.95, # drawn iris size vs measured (both eyes get the SAME size ratio)
    mode="paste",  # "synth" = clean iris redrawn near the centre, "paste" = move real iris, "warp" = local warp
    wiggle=0.05,   # synth: iris may wander this far (eye-width units) around the lens-gaze spot
    follow=0.25,   # synth: share of your real eye movement that is kept inside that window
    smooth=0.55,   # per-frame smoothing of the shift (0..1, lower = smoother)
    yaw0=0.22,     # head turn (nose position deviation) where fade-out starts
    yaw1=0.34,     # ...and where the effect is fully off
    blink_lo=0.50, # eye openness ratio (vs. recent max) where effect is off
    blink_hi=0.70, # ...and fully on
    feather=0.8,   # mask feather (px)
    erode=1,       # shrink eyelid opening (px) so lashes/skin are never touched
)


def smoothstep(a, b, x):
    t = float(np.clip((x - a) / (b - a), 0.0, 1.0))
    return t * t * (3 - 2 * t)


def measure(lm):
    """lm: (478,2) pixel landmarks -> geometry + gaze offsets."""
    eyes = []
    for e in EYES:
        pts = lm[e["poly"]]
        c = lm[e["iris"]]
        r = float(np.linalg.norm(lm[e["ring"]] - c, axis=1).mean())
        ca, cb = lm[e["corners"][0]], lm[e["corners"][1]]
        if ca[0] > cb[0]:
            ca, cb = cb, ca
        W = float(np.linalg.norm(cb - ca)) + 1e-6
        u = (cb - ca) / W
        v = np.array([-u[1], u[0]], np.float32)
        mid = (ca + cb) / 2
        o = np.array([(c - mid) @ u, (c - mid) @ v]) / W   # iris offset, eye-width units
        ear = float(np.mean([np.linalg.norm(lm[a] - lm[b]) for a, b in e["ear"]]) / W)
        eyes.append(dict(pts=pts, c=c, r=r, W=W, u=u, v=v, mid=mid, o=o, ear=ear))
    nose, lc, rc = lm[1], lm[234], lm[454]
    yaw = float((nose[0] - lc[0]) / (rc[0] - lc[0] + 1e-6))
    top, chin = lm[10], lm[152]
    pitch = float((nose[1] - top[1]) / (chin[1] - top[1] + 1e-6))
    return dict(eyes=eyes, yaw=yaw, pitch=pitch)


class GazeMeter:
    """FaceMesh wrapper. Runs on a downscaled copy for speed."""

    def __init__(self, max_w=640):
        self.max_w = max_w
        self.fm = mp.solutions.face_mesh.FaceMesh(
            static_image_mode=False, max_num_faces=1, refine_landmarks=True,
            min_detection_confidence=0.5, min_tracking_confidence=0.5)

    def landmarks(self, frame):
        h, w = frame.shape[:2]
        small = frame
        if w > self.max_w:
            small = cv2.resize(frame, (self.max_w, int(h * self.max_w / w)), interpolation=cv2.INTER_AREA)
        res = self.fm.process(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
        if not res.multi_face_landmarks:
            return None
        return np.array([(p.x * w, p.y * h) for p in res.multi_face_landmarks[0].landmark], np.float32)

    def __call__(self, frame):
        lm = self.landmarks(frame)
        return None if lm is None else measure(lm)


class OneEuro:
    """Adaptive smoothing: calm when still, quick when moving."""

    def __init__(self, mincut=2.5, beta=0.04, dcut=1.0):
        self.mincut, self.beta, self.dcut = mincut, beta, dcut
        self.prev = None

    @staticmethod
    def _alpha(cut, dt):
        tau = 1.0 / (2 * np.pi * cut)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, t):
        if self.prev is None:
            self.prev, self.dx, self.t = x.copy(), np.zeros_like(x), t
            return x
        dt = max(t - self.t, 1e-3)
        dx = (x - self.prev) / dt
        self.dx = self._alpha(self.dcut, dt) * dx + (1 - self._alpha(self.dcut, dt)) * self.dx
        cut = self.mincut + self.beta * np.linalg.norm(self.dx, axis=-1, keepdims=True)
        a = self._alpha(cut, dt)
        self.prev = a * x + (1 - a) * self.prev
        self.t = t
        return self.prev.copy()


class EyeContactFilter(BaseFilter):
    def __init__(self, calib_path=None, **params):
        super().__init__("Eye Contact Mode")
        self.meter = GazeMeter()
        self.intensity = 1.0
        self.P = dict(DEFAULTS, **params)
        self.target = [np.zeros(2), np.zeros(2)]
        self.yaw_ref = 0.5
        self.tmpl = [None, None]
        self.ear_ref = [None, None]
        self._tsamples = [[], []]
        try:
            import app_info
            self.load_template(app_info.EYE_PICTURE)
            default_calib = app_info.CALIBRATION
        except ImportError:
            default_calib = ""
        if calib_path is None:
            calib_path = default_calib
        if os.path.exists(calib_path):
            try:
                cal = json.load(open(calib_path))
                self.target = [np.array(cal["target"][0]), np.array(cal["target"][1])]
                self.yaw_ref = cal.get("yaw_ref", 0.5)
            except Exception:
                pass
        self.reset()
        self.info = None

    # ------------------------------------------------------------------ template mode
    CW, CH = 96, 48          # canonical eye patch size; covers 1.3 W x 0.65 W around the eye centre

    def _canon_affine(self, e):
        """3 point pairs: canonical patch corners <-> image points of this eye."""
        W, mid, u, v = e["W"], e["mid"], e["u"], e["v"]
        p00 = mid - u * 0.65 * W - v * 0.325 * W
        p10 = p00 + u * 1.3 * W
        p01 = p00 + v * 0.65 * W
        return np.float32([p00, p10, p01]), np.float32([[0, 0], [self.CW, 0], [0, self.CH]])

    # A "bank" holds one eye picture per head angle: dict(yaw, tmpl=[left, right], ear=[l, r], target=[l, r]).
    # yaw/target None = old single-picture file: use self.yaw_ref / self.target instead.

    def load_template(self, path):
        """Load the stored eye picture(s); with no file, template mode stays off (passthrough)."""
        self.bank = []
        self.tmpl, self.ear_ref = [None, None], [None, None]
        if not os.path.exists(path):
            return False
        try:
            z = np.load(path)
            if "n" in z.files:                                     # multi-angle file
                for j in range(int(z["n"])):
                    self.bank.append(dict(yaw=float(z["yaw%d" % j]), tmpl=[z["a%d" % j], z["b%d" % j]],
                                          ear=[float(z["ra%d" % j]), float(z["rb%d" % j])],
                                          target=[z["t%d" % j][0], z["t%d" % j][1]],
                                          wr=float(z["wr%d" % j]) if ("wr%d" % j) in z.files else None,
                                          eyew=float(z["ew%d" % j]) if ("ew%d" % j) in z.files else None))
            else:                                                  # old single-picture file
                ear = [float(z["ra"]), float(z["rb"])] if "ra" in z.files else [None, None]
                self.bank.append(dict(yaw=None, tmpl=[z["a"], z["b"]], ear=ear, target=None))
            self.tmpl, self.ear_ref = list(self.bank[0]["tmpl"]), list(self.bank[0]["ear"])
            self.P["mode"] = "template"
            return True
        except Exception:
            self.bank = []
            self.tmpl, self.ear_ref = [None, None], [None, None]
            return False

    def _save_bank(self, path):
        d = dict(n=len(self.bank))
        for j, b in enumerate(self.bank):
            if b.get("wr") is not None:
                d["wr%d" % j] = b["wr"]
            if b.get("eyew") is not None:
                d["ew%d" % j] = b["eyew"]
            d.update({"a%d" % j: b["tmpl"][0], "b%d" % j: b["tmpl"][1], "ra%d" % j: b["ear"][0],
                      "rb%d" % j: b["ear"][1], "yaw%d" % j: b["yaw"] if b["yaw"] is not None else self.yaw_ref,
                      "t%d" % j: np.array(b["target"] if b["target"] is not None else self.target, np.float32)})
        np.savez(path, **d)

    def _pose(self, yaw, wr=None):
        """Eye picture, eye-opening reference, gaze target, reference yaw, and how far OUTSIDE the captured
        head-turn range we are, for the current frame.

        Pictures are matched by eye SHAPE when possible: wr = log(left eye width / right eye width).
        Turning the head squashes one eye and widens the other, which is exactly what makes a picture from
        another angle look wrong, so this matches better than the nose-based yaw (0.97 correlated on test clips).
        Blends the two pictures that surround the current value; never extrapolates past the captured ones."""
        use_wr = wr is not None and len(self.bank) >= 2 and all(b.get("wr") is not None for b in self.bank)
        key = "wr" if use_wr else "yaw"
        val = wr if use_wr else yaw
        known = [b for b in self.bank if b.get(key) is not None]
        if len(known) < 2:
            b = self.bank[0]
            return (b["tmpl"], b["ear"], b["target"] if b["target"] is not None else self.target,
                    b["yaw"] if b["yaw"] is not None else self.yaw_ref, 0.0)
        known = sorted(known, key=lambda b: b[key])
        outside = max(0.0, known[0][key] - val, val - known[-1][key]) if use_wr else 0.0
        if val <= known[0][key]:
            lo = hi = known[0]
        elif val >= known[-1][key]:
            lo = hi = known[-1]
        else:
            j = max(i for i, b in enumerate(known) if b[key] <= val)
            lo, hi = known[j], known[j + 1]
        if lo is hi:
            return lo["tmpl"], lo["ear"], lo["target"], lo["yaw"], outside
        w = (val - lo[key]) / max(hi[key] - lo[key], 1e-6)
        mix = lambda a, b: a * (1 - w) + b * w                   # noqa: E731
        tm = [mix(lo["tmpl"][k], hi["tmpl"][k]) for k in (0, 1)]
        ear = [mix(lo["ear"][k], hi["ear"][k]) for k in (0, 1)]
        tg = [mix(np.asarray(lo["target"][k]), np.asarray(hi["target"][k])) for k in (0, 1)]
        near = lo if w < 0.5 else hi
        return tm, ear, tg, near["yaw"], outside

    def template_sample(self, frame, m):
        """Collect one lens-gaze sample (call while the user looks at the lens)."""
        for k, e in enumerate(m["eyes"]):
            img_pts, can_pts = self._canon_affine(e)
            A = cv2.getAffineTransform(img_pts, can_pts)
            patch = cv2.warpAffine(frame, A, (self.CW, self.CH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            self._tsamples[k].append((e["ear"], patch.astype(np.float32)))

    def finish_template(self, path, append=False, yaw=None, target=None, wr=None, eyew=None):
        """Turn the collected samples into one eye picture. append=False starts a new set (head straight);
        append=True adds another head angle to the set. Saves the whole set to `path`."""
        ok = True
        tm, ear = [None, None], [None, None]
        for k in (0, 1):
            ss = self._tsamples[k]
            if len(ss) < 20:
                ok = False
                continue
            mx = max(s[0] for s in ss)
            good = [s[1] for s in ss if s[0] >= 0.85 * mx]       # fully open eyes only
            ear[k] = float(np.median([s[0] for s in ss if s[0] >= 0.85 * mx]))
            if len(good) < 10:
                ok = False
                continue
            t = np.median(np.stack(good), axis=0).astype(np.uint8)
            hl = (t.max(axis=2) > 225).astype(np.uint8) * 255          # remove frozen highlights from the stored picture
            if hl.any():
                t = cv2.inpaint(t, cv2.dilate(hl, np.ones((3, 3), np.uint8)), 2, cv2.INPAINT_TELEA)
            tm[k] = t.astype(np.float32)
        self._tsamples = [[], []]
        if ok:
            entry = dict(yaw=yaw, wr=wr, eyew=eyew, tmpl=tm, ear=ear,
                         target=[np.asarray(x, np.float32) for x in target] if target is not None else None)
            if append and getattr(self, "bank", None):
                self.bank.append(entry)
            else:
                self.bank = [entry]
            self.tmpl, self.ear_ref = list(self.bank[0]["tmpl"]), list(self.bank[0]["ear"])
            self._save_bank(path)
            self.P["mode"] = "template"
        return ok

    def _render_template(self, out, e, k, gain, drift, tmpl=None):
        pr = self._prep(out, e)
        if pr is None:
            return
        x0, y0, x1, y1, roi, h, w, cc, M = pr
        img_pts, can_pts = self._canon_affine(e)
        shift = (drift[0] * e["u"] + drift[1] * e["v"]) * e["W"]
        img_pts = img_pts + shift - np.float32([x0, y0])
        A = cv2.getAffineTransform(can_pts, img_pts)               # canonical -> ROI
        src = self.tmpl[k] if tmpl is None else tmpl
        T = cv2.warpAffine(src, A, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        sel = M > 0.5
        if sel.sum() < 8:
            return
        # Brightness AND contrast match (T*a + b per colour channel, from the 10th/90th percentiles inside the
        # eye opening). Brightness alone (T*gain) could not copy a haze: with glare on glasses or a bright,
        # washed-out camera the live eye is lighter with less contrast, and a gain-only picture looked like a
        # dark sticker on top (the 1000-trial test on Faisal's clips). Percentiles don't care WHERE the iris
        # is, so the live iris position never leaks in. Gain range 0.25..2.5 keeps the dark-room fix.
        lp = np.percentile(roi[sel], [10, 90], axis=0)
        tp = np.percentile(T[sel], [10, 90], axis=0)
        a = np.clip((lp[1] - lp[0]) / np.maximum(tp[1] - tp[0], 8.0), 0.25, 2.5)
        a = np.clip(a, 0.85 * a.mean(), 1.15 * a.mean())          # no colour tint at the eye corners
        b = np.clip(0.5 * (lp[0] + lp[1]) - a * 0.5 * (tp[0] + tp[1]), -80.0, 140.0)
        ab = np.concatenate([a, b])
        prev = self.gc[k]
        if getattr(self, "blinking", False) and prev is not None and len(prev) == 6:
            ab = prev                                              # a closing lid is mostly skin: keep the colours
        ab = ab if prev is None or len(prev) != 6 else prev + 0.25 * (ab - prev)   # smoothed: no flicker
        self.gc[k] = ab
        T = np.clip(T * ab[:3].astype(np.float32) + ab[3:].astype(np.float32), 0, 255).astype(np.float32)
        # Sharpness match: a blurry/cheap camera makes the stored (sharp) picture look pasted on, so blur the
        # picture until it is about as sharp as the live eye (Laplacian energy inside the eye opening).
        live_sharp = float(np.abs(cv2.Laplacian(roi.mean(axis=2), cv2.CV_32F))[sel].mean())
        pic_sharp = float(np.abs(cv2.Laplacian(T.mean(axis=2), cv2.CV_32F))[sel].mean())
        if pic_sharp > 1e-3 and live_sharp < 0.8 * pic_sharp:
            sigma = float(np.clip(1.6 * (pic_sharp / max(live_sharp, 1e-3) - 1.0), 0.0, 3.0))
            prev_s = getattr(self, "blur_s", [0.0, 0.0])
            prev_s[k] = prev_s[k] + 0.2 * (sigma - prev_s[k])       # smoothed so it never pulses
            self.blur_s = prev_s
            if prev_s[k] > 0.3:
                T = cv2.GaussianBlur(T, (0, 0), prev_s[k])
        alpha = (M * gain)[..., None]
        res = roi * (1 - alpha) + T * alpha
        # live glints / reflections stay live: bright spots of the real frame are screened back on top
        lum = roi.max(axis=2)
        glint = np.clip((lum - 225.0) / 20.0, 0, 1) * np.clip((lum - cv2.medianBlur(lum.astype(np.uint8), 5).astype(np.float32) - 25) / 25, 0, 1)
        res = np.maximum(res, roi * glint[..., None] * alpha)
        out[y0:y1, x0:x1] = np.clip(res, 0, 255).astype(np.uint8)

    def _template_frame(self, out, m, cur_tmpl, cur_ear, cur_target, pose_fade, info):
        """Eye-picture mode for one frame. BOTH EYES SHARE ONE DECISION (one on/off amount `g`):
        if either eye blinks, squints, or looks far away, both eyes go back to real together. Deciding per eye
        made one eye switch while the other stayed locked = cross-eyed ("one eye looks at the nose").
        Far-away gaze uses hysteresis (on below 0.32, off above 0.42 eye-widths) so it never flickers at the edge,
        and while switching, the picture's iris is moved onto the real iris (up to 0.7 eye-widths) so the
        cross-fade never shows a see-through or double eye."""
        P = self.P
        eyes = m["eyes"]
        errs, ens, lids, ratios = [], [], [], []
        for i, e in enumerate(eyes):
            oe = self.open_ear[i]
            oe = e["ear"] if oe is None else oe + (0.25 if e["ear"] > oe else 0.01) * (e["ear"] - oe)
            self.open_ear[i] = oe
            err = cur_target[i] - e["o"]                          # where the iris should be (eye-width units)
            ref = cur_ear[i] if cur_ear[i] else oe                # eye opening seen while the picture was taken
            ratio = e["ear"] / max(ref, 1e-6)
            # squint / wide eyes. Wide limit 1.25-1.38 (was 1.12-1.22): on Faisal's own test clips the eyes were
            # normally ~13% wider than in the capture clip, so the old limit switched off for no visible reason.
            lid = smoothstep(0.78, 0.88, ratio) * (1.0 - smoothstep(1.25, 1.38, ratio))
            p1, p2 = self.prev_ratio[i]                           # lid starting to close: cut at once
            # A lid that is still wide open (ratio >= 0.95) is not a blink starting: talking and head bobs made
            # small dips that cut the eye picture for nothing (talk clip: 4 cuts, only 1 real blink).
            if (p2 - ratio > 0.09 and ratio < 0.95) or (p1 - ratio > 0.06 and ratio < 0.85):
                self.lock[i] = 5                                  # a blink is starting
            self.prev_ratio[i] = (ratio, p1)
            if self.lock[i] > 0:
                self.lock[i] -= 1
            self.low[i] = self.low[i] + 1 if lid < 0.5 else 0     # how long this eye has been (nearly) closed
            errs.append(err); ens.append(float(np.linalg.norm(err))); lids.append(lid); ratios.append(ratio)

        # BLINKS KEEP THE PICTURE. Before, a blink switched to the real eyes and then glided back to the centre,
        # so after every blink the eyes visibly moved (Faisal: "it makes it worse"). The picture is drawn only
        # inside the real eyelid opening, so the real lid simply closes over the centred eye, like a real blink.
        # Only a closure longer than BLINK_MAX frames (a squint, ~1/4 s) still fades to the real eyes.
        BLINK_MAX = 8
        blinking = max(self.lock) > 0 or 0 < max(self.low) <= BLINK_MAX
        self.blinking = blinking
        self.nf += 1
        g = self.tg[0]
        if not blinking:                                          # during a blink: hold everything as it was
            en_j = max(ens)                                       # the eye that looks furthest away decides
            far = getattr(self, "far", False)
            far = en_j > 0.42 if not far else en_j > 0.32         # hysteresis: no flicker at the edge
            self.far = far
            want = (0.0 if far else 1.0) * min(lids) * self.move_ok * pose_fade * smoothstep(15, 30, self.nf)
            g += (0.3 if want > g else 0.6) * (want - g)          # glide in ~6 frames, out ~3
            g = 0.0 if g < 0.02 else g
        far = self.far
        self.tg = [g, g]

        follow = (1.0 - self.intensity) * 0.6
        # Natural micro-drift only below 100 %: at 100 % the eyes stay exactly centred ("100 is 100").
        wamp = float(np.clip((1.0 - self.intensity) * 5.0, 0.0, 1.0))
        for i, e in enumerate(eyes):
            self.walk[i] = 0.92 * self.walk[i] + np.random.normal(0, 0.0025, 2)   # slow natural drift
            if np.random.rand() < 0.03:
                self.walk[i] += np.random.normal(0, 0.006, 2)                    # occasional micro-jump
            drift = np.clip(-errs[i] * follow, -0.08, 0.08) + wamp * np.clip(self.walk[i], -0.012, 0.012)
            drift = drift + (1.0 - g) * np.clip(-errs[i], -0.7, 0.7)            # aligned with the real iris while switching
            if g > 0:
                self._render_template(out, e, i, g, drift, tmpl=cur_tmpl[i])
            info["eyes"].append(dict(o=e["o"].tolist(), err=errs[i].tolist(), shift_px=[g, 0.0], blink_fade=lids[i],
                                     ear=e["ear"], W=e["W"], r=e["r"],
                                     gate=dict(lid=lids[i], pose=pose_fade, en=ens[i], far=far, lock=self.lock[i],
                                               ratio=ratios[i])))

    def reset(self):
        self.s = [np.zeros(2), np.zeros(2)]
        self.tg = [0.0, 0.0]
        self.far = False
        self.gc = [None, None]
        self.nf = 0
        self.prev_ratio = [(1.0, 1.0), (1.0, 1.0)]
        self.prev_c = None
        self.motion = 0.0
        self.move_ok = 1.0
        self.lock = [0, 0]
        self.low = [0, 0]
        self.blinking = False
        self.walk = [np.zeros(2), np.zeros(2)]
        self.open_ear = [None, None]
        self.oe = OneEuro()

    def update_params(self, intensity=None):
        if intensity is not None:
            self.intensity = intensity

    # ------------------------------------------------------------------
    def apply(self, frame, t=None):
        self.info = None
        if self.intensity <= 0:
            return frame
        if self.P["mode"] == "template" and (self.tmpl[0] is None or self.tmpl[1] is None):
            return frame                                    # no eye picture captured yet: never fall back to the old filter
        t = time.perf_counter() if t is None else t
        # LOW-POWER MODE (slow laptops): find the face only every other frame, reuse it in between.
        self._fi = getattr(self, "_fi", 0) + 1
        if getattr(self, "skip_mesh", False) and self._fi % 2 and getattr(self, "_lm_last", None) is not None:
            lm = self._lm_last
        else:
            lm = self.meter.landmarks(frame)
            self._lm_last = lm
        if lm is None:
            self.s = [x * 0.8 for x in self.s]
            self.oe.prev = None
            return frame
        # head speed from RAW landmarks (smoothed ones lag): fast head moves make the picture lag -> switch off
        c_raw = lm[[33, 133, 362, 263]].mean(axis=0)
        io = float(np.linalg.norm(lm[33] - lm[263])) + 1e-6
        v = 0.0 if self.prev_c is None else float(np.linalg.norm(c_raw - self.prev_c)) / io
        self.prev_c = c_raw
        self.motion = 0.5 * self.motion + 0.5 * v
        self.move_ok = 1.0 - smoothstep(0.010, 0.025, self.motion)
        lm = self.oe(lm, t)
        m = measure(lm)
        P = self.P
        ratio = float(np.mean([e["r"] / e["W"] for e in m["eyes"]])) * P["iris_scale"]   # same iris size in both eyes
        for e in m["eyes"]:
            e["r"] = ratio * e["W"]
        wr_now = float(np.log(m["eyes"][0]["W"] / max(m["eyes"][1]["W"], 1e-6)))
        ew0 = self.bank[0].get("eyew") if getattr(self, "bank", None) else None
        if ew0:                                  # distance check: live eye size vs. eye size in the pictures
            r = (m["eyes"][0]["W"] + m["eyes"][1]["W"]) / 2 / ew0
            self.size_ratio = r if not hasattr(self, "size_ratio") else 0.97 * self.size_ratio + 0.03 * r
        if P["mode"] == "template" and getattr(self, "bank", None):
            cur_tmpl, cur_ear, cur_target, cur_yaw, outside = self._pose(m["yaw"], wr_now)   # picture for this head turn
        else:
            cur_tmpl, cur_ear, cur_target, cur_yaw, outside = self.tmpl, self.ear_ref, self.target, self.yaw_ref, 0.0
        pose_fade = 1.0 - smoothstep(P["yaw0"], P["yaw1"], abs(m["yaw"] - cur_yaw))
        pose_fade *= 1.0 - smoothstep(0.03, 0.09, outside)   # head turned past the captured pictures: real eyes
        out = frame.copy()
        info = dict(yaw=m["yaw"], pitch=m["pitch"], pose_fade=pose_fade, eyes=[])
        if P["mode"] == "template" and self.tmpl[0] is not None and self.tmpl[1] is not None:
            self._template_frame(out, m, cur_tmpl, cur_ear, cur_target, pose_fade, info)
            self.info = info
            return out
        for i, e in enumerate(m["eyes"]):
            oe = self.open_ear[i]
            oe = e["ear"] if oe is None else oe + (0.25 if e["ear"] > oe else 0.01) * (e["ear"] - oe)
            self.open_ear[i] = oe
            blink_fade = smoothstep(P["blink_lo"], P["blink_hi"], e["ear"] / max(oe, 1e-6))

            err = cur_target[i] - e["o"]                    # where the iris should move (eye-width units)
            en = float(np.linalg.norm(err))
            gain = smoothstep(P["dead0"], P["dead1"], en) * (1.0 - smoothstep(0.22, 0.34, en))  # far-away gaze: pass real eyes (no glitch)
            if P["mode"] in ("synth", "paste"):
                dv = -err                                   # real offset from the lens-gaze spot
                res = dv * P["follow"]
                nr = float(np.linalg.norm(res))
                if nr > P["wiggle"]:
                    res *= P["wiggle"] / nr
                want = (res - dv) * gain * self.intensity   # move iris to: lens spot + small wiggle
            else:
                want = err * gain * self.intensity * P["strength"]
            n = float(np.linalg.norm(want))
            if n > P["cap"]:
                want *= P["cap"] / n
            self.s[i] += P["smooth"] * (want - self.s[i])
            s_eff = self.s[i] * blink_fade * pose_fade
            shift = (s_eff[0] * e["u"] + s_eff[1] * e["v"]) * e["W"]   # pixels, image coords
            if float(np.linalg.norm(shift)) > 0.12:
                {"warp": self._render_warp, "synth": self._render_synth}.get(P["mode"], self._render)(out, e, shift)
            info["eyes"].append(dict(o=e["o"].tolist(), err=err.tolist(), shift_px=shift.tolist(),
                                     blink_fade=blink_fade, ear=e["ear"], W=e["W"], r=e["r"]))
        self.info = info
        return out

    # ------------------------------------------------------------------
    def _prep(self, out, e, pad=5):
        """Cut a small region around the eye and build the eyelid-opening mask."""
        pts, c = e["pts"], e["c"]
        H, Wf = out.shape[:2]
        x0 = int(max(0, np.floor(pts[:, 0].min()) - pad)); x1 = int(min(Wf, np.ceil(pts[:, 0].max()) + pad))
        y0 = int(max(0, np.floor(pts[:, 1].min()) - pad)); y1 = int(min(H, np.ceil(pts[:, 1].max()) + pad))
        if x1 - x0 < 10 or y1 - y0 < 6:
            return None
        roi = out[y0:y1, x0:x1].astype(np.float32)
        h, w = roi.shape[:2]
        off = np.array([x0, y0], np.float32)
        p, cc = pts - off, c - off
        m0 = np.zeros((h, w), np.uint8)
        cv2.fillPoly(m0, [np.round(p * 16).astype(np.int32)], 255, lineType=cv2.LINE_AA, shift=4)
        er = int(self.P["erode"]) + (1 if getattr(self, "blinking", False) else 0)   # blink: stay off the moving lid
        if er > 0:
            m0 = cv2.erode(m0, np.ones((3, 3), np.uint8), iterations=er)
        M = cv2.GaussianBlur(m0.astype(np.float32) / 255.0, (0, 0), self.P["feather"])
        return x0, y0, x1, y1, roi, h, w, cc, M

    def _render(self, out, e, shift):
        """Iris cut-and-paste with smooth eye-white fill."""
        r = e["r"]
        pr = self._prep(out, e)
        if pr is None:
            return
        x0, y0, x1, y1, roi, h, w, cc, M = pr
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.hypot(xx - cc[0], yy - cc[1])

        def disk(R, f=1.5):
            return np.clip((R - d) / f + 0.5, 0, 1)

        R = r * 1.10
        A = disk(R)                                   # iris disk (paste + erase use the same size: no ring)
        vis = A * M
        if vis.sum() < 0.3 * np.pi * r * r:
            return                                    # eye nearly closed
        # eye-white fill: smooth interpolation of the real eye-white around the iris
        S = M * (1 - disk(r * 1.25, 2.0))
        if S.sum() < 12:
            return
        sig = max(r * 0.9, 3.0)
        num = cv2.GaussianBlur(roi * S[..., None], (0, 0), sig)
        den = cv2.GaussianBlur(S, (0, 0), sig)
        white = num / np.maximum(den[..., None], 1e-3)
        # iris texture, with the lid-covered part filled from the visible iris
        sg = max(r * 0.5, 2.0)
        n2 = cv2.GaussianBlur(roi * vis[..., None], (0, 0), sg)
        d2 = cv2.GaussianBlur(vis, (0, 0), sg)
        fill = n2 / np.maximum(d2[..., None], 1e-3)
        v = (vis / np.maximum(A, 1e-3))[..., None]
        patch = roi * v + fill * (1 - v)
        Mt = np.float32([[1, 0, shift[0]], [0, 1, shift[1]]])
        patch_s = cv2.warpAffine(patch, Mt, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        A_s = cv2.warpAffine(A, Mt, (w, h), flags=cv2.INTER_LINEAR)
        alpha = (A_s * M)[..., None]
        A_er = (A * M)[..., None]
        base = roi * (1 - A_er) + white * A_er
        res = base * (1 - alpha) + patch_s * alpha
        out[y0:y1, x0:x1] = np.clip(res, 0, 255).astype(np.uint8)

    def _render_synth(self, out, e, shift):
        """Erase the real iris, then draw a clean, crisp iris (radial colour profile) at the new place."""
        r = e["r"]
        pr = self._prep(out, e)
        if pr is None:
            return
        x0, y0, x1, y1, roi, h, w, cc, M = pr
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.hypot(xx - cc[0], yy - cc[1])

        def disk(dist, R, f=1.2):
            return np.clip((R - dist) / f + 0.5, 0, 1)

        A_er = disk(d, r * 1.15, 1.5) * M
        S = M * (1 - disk(d, r * 1.25, 2.0))
        if S.sum() < 12:
            return
        sig = max(r * 0.9, 3.0)
        num = cv2.GaussianBlur(roi * S[..., None], (0, 0), sig)
        den = cv2.GaussianBlur(S, (0, 0), sig)
        white = num / np.maximum(den[..., None], 1e-3)
        base = roi * (1 - A_er[..., None]) + white * A_er[..., None]

        # radial colour profile of the real iris (visible part only)
        rn = d / r
        edges = np.array([0.0, 0.25, 0.5, 0.75, 0.9, 1.0, 1.08])
        cent, cols = [], []
        for a, b in zip(edges[:-1], edges[1:]):
            sel = (M > 0.9) & (rn >= a) & (rn < b)
            if sel.sum() >= 4:
                cent.append((a + b) / 2)
                cols.append(np.median(roi[sel], axis=0))
        if len(cent) < 3:
            return
        cent, cols = np.array(cent), np.array(cols)
        # catchlight: brightest small spot inside the iris, if clearly brighter than its surroundings
        lum = roi.mean(2)
        inner = (M > 0.9) & (rn < 0.8)
        spot = None
        if inner.sum() > 10:
            lv = np.where(inner, lum, -1)
            j = np.unravel_index(np.argmax(lv), lv.shape)
            if lv[j] > np.median(lum[inner]) + 45:
                spot = (np.array([j[1], j[0]], np.float32) - cc, roi[j].copy())

        c2 = cc + shift
        d2 = np.hypot(xx - c2[0], yy - c2[1]) / r
        colr = np.stack([np.interp(d2, cent, cols[:, k]) for k in range(3)], axis=-1)
        alpha = (disk(d2 * r, r * 1.04, 1.0) * M)[..., None]
        res = base * (1 - alpha) + colr * alpha
        if spot is not None:
            sp = np.hypot(xx - (c2[0] + spot[0][0]), yy - (c2[1] + spot[0][1]))
            sa = (np.clip((1.6 - sp) / 1.2 + 0.5, 0, 1) * M * alpha[..., 0])[..., None] * 0.9
            res = res * (1 - sa) + spot[1] * sa
        out[y0:y1, x0:x1] = np.clip(res, 0, 255).astype(np.uint8)
    def _render_warp(self, out, e, shift):
        """Local warp that only moves pixels inside the eyelid opening (weight fades to 0 at the lids)."""
        pr = self._prep(out, e, pad=4)
        if pr is None:
            return
        x0, y0, x1, y1, roi, h, w, cc, M = pr
        Wt = cv2.GaussianBlur(M, (0, 0), 1.5)
        Wt = np.clip((Wt - 0.15) / 0.7, 0, 1)
        gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        mx = gx - shift[0] * Wt
        my = gy - shift[1] * Wt
        warped = cv2.remap(roi, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out[y0:y1, x0:x1] = np.clip(warped, 0, 255).astype(np.uint8)




