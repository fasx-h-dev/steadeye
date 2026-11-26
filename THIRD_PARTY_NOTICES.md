# Third-party notices

Steadeye is Copyright (C) 2026 Faisal Alfatehi and licensed under GPL-2.0-or-later (see `LICENSE`).
It builds on the following work. Their licenses still apply to their parts.

## Code included in this repository

**CamEdit** (https://github.com/arijitkroy/CamEdit), used for `filters/base.py` and `core/camera_manager.py`
(unchanged). Steadeye started as a fork of CamEdit.

```
MIT License

Copyright (c) 2026 Arijit Kumar Roy

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

**Softcam** (https://github.com/tshino/softcam), the basis of `camera_ds/` (Steadeye Camera, the virtual
webcam). Copyright (c) 2020 tshino, MIT License: the full text is in `camera_ds/LICENSE-softcam.txt`.
Changed files are marked at the top. Softcam includes Microsoft's DirectShow Base Classes
(`camera_ds/src/baseclasses`, from the Windows Samples), also MIT licensed by Microsoft.

## Libraries installed separately (via `requirements.txt`, not included here)

| Library | Used for | License |
|---|---|---|
| MediaPipe (Google) | face mesh: 478 face points, iris | Apache-2.0 |
| OpenCV (opencv-python) | image processing | Apache-2.0 |
| NumPy | maths on images | BSD-3-Clause |
| Pillow | showing images in the window | MIT-CMU (HPND) |
| pygrabber | listing cameras | MIT |
| comtypes | Windows camera access | MIT |

No GPL third-party code is used by Steadeye (all parts above are MIT, BSD, Apache or HPND), so a
commercial license is possible for Steadeye's own code. OBS Studio is no longer needed.
