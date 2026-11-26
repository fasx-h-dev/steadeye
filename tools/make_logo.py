"""Steadeye name logo + app icon (drawn with numpy + Pillow, Windows' Segoe UI Black font).

  logo_wordmark.png : the word "steadeye" (bold, white) on a teal-to-green rounded banner, for the README,
                      website and videos. A thin bright line sits under "eye" - a calm, steady eye line.
  logo.png / steadeye.ico : app icon - a bold white "S" on the same gradient (the full word is too small to
                      read at 16-32 px, so icons use the initial, like most apps).
Usage: python tools/make_logo.py [out_dir]
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
os.makedirs(out, exist_ok=True)
FONT = r"C:\Windows\Fonts\seguibl.ttf"          # Segoe UI Black (ships with Windows)
TOP, BOTTOM = (14, 96, 112), (34, 166, 112)       # teal -> green


def gradient(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.clip((xx / w) * 0.6 + (yy / h) * 0.4, 0, 1)[..., None]
    g = np.array(TOP, np.float32) * (1 - t) + np.array(BOTTOM, np.float32) * t
    glow = np.exp(-(((xx - w * 0.25) ** 2) / (2 * (w * 0.35) ** 2) + ((yy - h * 0.1) ** 2) / (2 * (h * 0.6) ** 2)))[..., None]
    g = g + glow * np.array([30, 45, 40])
    return Image.fromarray(np.dstack([np.clip(g, 0, 255).astype(np.uint8), np.full((h, w, 1), 255, np.uint8)]), "RGBA")


def rounded(img, radius):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, img.size[0] - 1, img.size[1] - 1], radius=radius, fill=255)
    o = Image.new("RGBA", img.size, (0, 0, 0, 0))
    o.paste(img, (0, 0), m)
    return o


def text_with_shadow(base, xy, text, font, fill=(255, 255, 255, 255), shadow=(0, 30, 30, 110), blur=10, off=6):
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0], xy[1] + off), text, font=font, fill=shadow)
    base = Image.alpha_composite(base, sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(base).text(xy, text, font=font, fill=fill)
    return base


# ---------------------------------------------------------------- wordmark banner
W, H = 1600, 420
banner = rounded(gradient(W, H), 90)
font = ImageFont.truetype(FONT, 230)
word = "steadeye"
d = ImageDraw.Draw(banner)
bbox = d.textbbox((0, 0), word, font=font)
tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
x, y = (W - tw) / 2 - bbox[0], (H - th) / 2 - bbox[1] - 18
banner = text_with_shadow(banner, (x, y), word, font)
# steady line under "eye"
pre = d.textbbox((0, 0), "stead", font=font)[2]
x0, x1 = x + pre + 6, x + tw - 4
ly = y + bbox[3] + 26
line = Image.new("RGBA", banner.size, (0, 0, 0, 0))
ImageDraw.Draw(line).rounded_rectangle([x0, ly, x1, ly + 16], radius=8, fill=(190, 255, 225, 255))
banner = Image.alpha_composite(banner, line.filter(ImageFilter.GaussianBlur(0.8)))
banner.save(os.path.join(out, "logo_wordmark.png"))

# ---------------------------------------------------------------- app icon: bold "S"
S = 1024
icon = rounded(gradient(S, S), int(S * 0.225))
fS = ImageFont.truetype(FONT, 760)
b = ImageDraw.Draw(icon).textbbox((0, 0), "S", font=fS)
sx, sy = (S - (b[2] - b[0])) / 2 - b[0], (S - (b[3] - b[1])) / 2 - b[1] - 30
icon = text_with_shadow(icon, (sx, sy), "S", fS, blur=18, off=12)
bar = Image.new("RGBA", icon.size, (0, 0, 0, 0))
ImageDraw.Draw(bar).rounded_rectangle([S * 0.3, S * 0.84, S * 0.7, S * 0.84 + 34], radius=17, fill=(190, 255, 225, 255))
icon = Image.alpha_composite(icon, bar)
icon.save(os.path.join(out, "logo.png"))
icon.resize((256, 256), Image.LANCZOS).save(os.path.join(out, "logo_256.png"))
icon.save(os.path.join(out, "steadeye.ico"), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("saved to", out)
