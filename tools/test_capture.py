"""Replays a 'look at the lens' clip through the real capture code (Pipeline._calibrate_step) to find failures.
Writes nothing permanent: CALIB and the eye picture go to a temp folder."""
import glob
import os
import sys
import tempfile
import traceback

import cv2

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import eyecam  # noqa: E402

tmp = tempfile.mkdtemp()
eyecam.CALIB = os.path.join(tmp, "calib.json")
eyecam.EYE_PICTURE = os.path.join(tmp, "eye_template.npz")
p = eyecam.Pipeline()                      # threads not started
frames = sorted(glob.glob(os.path.join(sys.argv[1], "*.jpg")))
t0 = 1000.0
p.calib_samples = []
p.calib_until = t0 + 3.5
for i, f in enumerate(frames * 2):
    now = t0 + i / 30.0
    try:
        p._calibrate_step(cv2.imread(f), now)
    except Exception:
        traceback.print_exc()
        break
    if not p.calib_until:
        break
print("frames used", i + 1, "| message:", p.msg_filter, "| picture:", p.filter.tmpl[0] is not None)
