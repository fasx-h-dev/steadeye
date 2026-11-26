# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Draw the 478-point face mesh (and the eye/iris points Steadeye uses) on one frame. Local only."""
import sys

import cv2
import mediapipe as mp

img = cv2.imread(sys.argv[1])
out = sys.argv[2]
fm = mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=True)
res = fm.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
if not res.multi_face_landmarks:
    sys.exit("no face found")
lm = res.multi_face_landmarks[0]
d, s = mp.solutions.drawing_utils, mp.solutions.drawing_styles
fmc = mp.solutions.face_mesh
d.draw_landmarks(img, lm, fmc.FACEMESH_TESSELATION, None,
                 d.DrawingSpec(color=(200, 200, 200), thickness=1))
d.draw_landmarks(img, lm, fmc.FACEMESH_LEFT_EYE, None, d.DrawingSpec(color=(0, 220, 255), thickness=1))
d.draw_landmarks(img, lm, fmc.FACEMESH_RIGHT_EYE, None, d.DrawingSpec(color=(0, 220, 255), thickness=1))
d.draw_landmarks(img, lm, fmc.FACEMESH_IRISES, None, d.DrawingSpec(color=(0, 0, 255), thickness=1))
h, w = img.shape[:2]
xs = [p.x * w for p in lm.landmark]
ys = [p.y * h for p in lm.landmark]
x0, x1, y0, y1 = int(min(xs)) - 30, int(max(xs)) + 30, int(min(ys)) - 30, int(max(ys)) + 30
crop = img[max(0, y0):y1, max(0, x0):x1]
crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
cv2.imwrite(out, crop)
print("saved", out, "points:", len(lm.landmark))
