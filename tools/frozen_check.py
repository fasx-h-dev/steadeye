# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""Packaging self-check (no camera is opened): lists cameras, tests the data folder and logging.
Built as a console .exe with the same hooks as Steadeye to find .exe-only problems."""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
print("frozen:", getattr(sys, "frozen", False), "| stderr:", sys.stderr is not None)
try:
    import app_info
    print("data dir:", app_info.DATA_DIR, "| writable:", os.access(app_info.DATA_DIR, os.W_OK))
except Exception:
    traceback.print_exc()
try:
    from core.camera_manager import CameraManager
    print("cameras:", CameraManager.get_available_cameras())
except Exception:
    traceback.print_exc()
try:
    import camera_out
    print("Steadeye Camera DLL:", camera_out.find_dll())
except Exception:
    traceback.print_exc()
try:
    import mediapipe as mp
    mp.solutions.face_mesh.FaceMesh(max_num_faces=1, refine_landmarks=True).close()
    print("mediapipe face mesh: OK")
except Exception:
    traceback.print_exc()
