# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Remembers the user's choices between runs (%LOCALAPPDATA%\\Steadeye\\settings.json)."""
import json
import os

import app_info

PATH = app_info.data_path("settings.json")
DEFAULTS = {"strength": 100, "language": "en", "compare": False, "seen_camera_help": False}


def load():
    s = dict(DEFAULTS)
    try:
        with open(PATH, encoding="utf-8-sig") as f:      # -sig: also reads files saved by Notepad (BOM)
            s.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
    except Exception:
        pass
    return s


def save(s):
    try:
        tmp = PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=1)
        os.replace(tmp, PATH)                  # never leaves a half-written file
    except Exception:
        pass
