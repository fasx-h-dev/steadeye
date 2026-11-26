"""End-to-end test of Steadeye Camera without the real webcam.
Starts the helper, writes a moving test pattern (no face) into the camera for ~15 s, and meanwhile reads
"Steadeye Camera" back like a video app would (OpenCV / Media Foundation), skipping device index 0
(normally the real webcam) so the real camera is never opened. Reports what it saw.
Usage: python tools/test_steadeye_camera.py"""
import os
import subprocess
import sys
import threading
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import camera_out  # noqa: E402

out = camera_out.SteadeyeCameraOut()
out.start()
print("helper:", out.status)
time.sleep(2)
ps = subprocess.run(["powershell", "-NoProfile", "-Command",
                     "Get-PnpDevice -PresentOnly | ? FriendlyName -like '*Steadeye*' | Select -Expand FriendlyName"],
                    capture_output=True, text=True)
print("Windows sees:", ps.stdout.strip() or "(nothing)")

stop = False


def writer():
    n = 0
    while not stop:
        f = np.zeros((720, 1280, 3), np.uint8)
        f[:] = (90, 40, 160)                               # purple test background (BGR)
        x = 100 + (n * 15) % 1000
        cv2.rectangle(f, (x, 300), (x + 120, 420), (0, 255, 255), -1)
        cv2.putText(f, "STEADEYE TEST %d" % n, (60, 120), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 4)
        out.send(f)
        n += 1
        time.sleep(1 / 30)


t = threading.Thread(target=writer, daemon=True)
t.start()

found = False
for idx in (1, 2, 3, 4):
    cap = cv2.VideoCapture(idx, cv2.CAP_MSMF)
    if not cap.isOpened():
        continue
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    t0, frames, purple, last = time.time(), 0, 0, None
    while time.time() - t0 < 6:
        ok, f = cap.read()
        if ok and f is not None:
            frames += 1
            last = f
            m = f.reshape(-1, 3).mean(axis=0)
            if m[2] > 110 and m[1] < 90:                   # mostly purple = our test pattern arrived
                purple += 1
    cap.release()
    if last is not None:
        print("device %d: %d frames in 6 s (%.1f fps), size %dx%d, test-pattern frames %d" % (
            idx, frames, frames / 6, last.shape[1], last.shape[0], purple))
        cv2.imwrite(os.path.join(os.environ.get("TEMP", "."), "steadeye_camera_dev%d.png" % idx), last)
        if purple > 10:
            found = True
            cv2.imwrite(os.path.join(os.environ.get("TEMP", "."), "steadeye_camera_test.png"), last)
            break
print("RESULT:", "Steadeye Camera delivers Steadeye's frames" if found else "test pattern NOT received")
print("status:", out.status)
stop = True
time.sleep(0.2)
out.stop()
time.sleep(1)
ps = subprocess.run(["powershell", "-NoProfile", "-Command",
                     "Get-PnpDevice -PresentOnly | ? FriendlyName -like '*Steadeye*' | Select -Expand FriendlyName"],
                    capture_output=True, text=True)
print("after stop, Windows sees:", ps.stdout.strip() or "(nothing - camera removed)")
