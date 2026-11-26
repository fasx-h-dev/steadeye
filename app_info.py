# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""App name, version, credit line, and where personal data is stored.

Personal data (the eye picture, calibration, your teleprompter text) is stored in
%LOCALAPPDATA%\\Steadeye, never next to the code, so it can never end up on GitHub by mistake.
"""
import os

NAME = "Steadeye"
VERSION = "1.0.0"
AUTHOR = "Faisal Alfatehi"
LICENSE_NAME = "GPL-2.0-or-later"
CREDIT = f"{NAME} {VERSION}  ·  by {AUTHOR}  ·  free software ({LICENSE_NAME}), no warranty"

DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), NAME)
os.makedirs(DATA_DIR, exist_ok=True)


def data_path(name):
    """Full path of a personal-data file inside DATA_DIR."""
    return os.path.join(DATA_DIR, name)


EYE_PICTURE = data_path("eye_template.npz")
CALIBRATION = data_path("gaze_calib.json")
NOTES = data_path("notes.txt")
TELEPROMPTER = data_path("teleprompter.txt")
CRASH_LOG = data_path("crash.log")
