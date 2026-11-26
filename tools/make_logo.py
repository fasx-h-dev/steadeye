"""Draws the Steadeye logo (app icon) with Pillow and saves logo.png, logo_256.png and steadeye.ico.

Design: calm teal-to-green rounded square, a white almond eye with a natural dark iris looking straight
at you, and a small white catchlight. No blue rings: a blue iris in a white eye resembles the "nazar"
(evil-eye charm), which some people find religiously provocative, so the iris is a neutral dark brown.
Drawn at 1024 px and scaled down for smooth edges."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
os.makedirs(out, exist_ok=True)
S = 1024

# background: diagonal teal -> green gradient inside a rounded square
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
t = ((xx + yy) / (2 * S))[..., None]
top, bottom = np.array([18, 120, 128], np.float32), np.array([38, 166, 110], np.float32)
grad = (top * (1 - t) + bottom * t).astype(np.uint8)
bg = Image.fromarray(np.dstack([grad, np.full((S, S, 1), 255, np.uint8)]), "RGBA")
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=255)
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
img.paste(bg, (0, 0), mask)

# almond eye = intersection of two large circles
cx, cy, w, h = S / 2, S / 2, S * 0.70, S * 0.38
r = (w * w / 4 + h * h / 4) / h
a = Image.new("L", (S, S), 0); ImageDraw.Draw(a).ellipse([cx - r, cy - h / 2, cx + r, cy - h / 2 + 2 * r], fill=255)
b = Image.new("L", (S, S), 0); ImageDraw.Draw(b).ellipse([cx - r, cy + h / 2 - 2 * r, cx + r, cy + h / 2], fill=255)
eye = Image.fromarray(np.minimum(np.array(a), np.array(b)))
img.paste(Image.new("RGBA", (S, S), (250, 250, 247, 255)), (0, 0), eye)

# natural iris (dark brown) with a slightly darker pupil, clipped to the eye opening, plus catchlight
layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(layer)
ir = S * 0.15
d.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=(74, 52, 40, 255))
pr = ir * 0.5
d.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=(28, 22, 20, 255))
cr = ir * 0.2
d.ellipse([cx + ir * 0.25, cy - ir * 0.55, cx + ir * 0.25 + 2 * cr, cy - ir * 0.55 + 2 * cr], fill=(255, 255, 255, 230))
clipped = Image.new("RGBA", (S, S), (0, 0, 0, 0))
clipped.paste(layer, (0, 0), Image.fromarray(np.minimum(np.array(eye), np.array(layer.split()[3]))))
img = Image.alpha_composite(img, clipped)

img.save(os.path.join(out, "logo.png"))
img.resize((256, 256), Image.LANCZOS).save(os.path.join(out, "logo_256.png"))
img.save(os.path.join(out, "steadeye.ico"), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("saved to", out)
