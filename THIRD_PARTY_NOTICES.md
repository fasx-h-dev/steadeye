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

**VCamSample** (https://github.com/smourier/VCamSample), the basis of `camera/` (Steadeye Camera, the
Windows 11 virtual camera). Copyright (c) 2024-2026 Simon Mourier, MIT License: the full text is in
`camera/LICENSE-VCamSample.txt`. Changed files are marked at the top.

## Libraries installed separately (via `requirements.txt`, not included here)

| Library | Used for | License |
|---|---|---|
| pyvirtualcam | sending video to the OBS Virtual Camera | GPL-2.0 |
| MediaPipe (Google) | face mesh: 478 face points, iris | Apache-2.0 |
| OpenCV (opencv-python) | image processing | Apache-2.0 |
| NumPy | maths on images | BSD-3-Clause |
| Pillow | showing images in the window | MIT-CMU (HPND) |
| pygrabber | listing cameras | MIT |
| comtypes | Windows camera access | MIT |
| OBS Studio (separate install) | provides the "OBS Virtual Camera" device | GPL-2.0 |

Note for a future commercial license: pyvirtualcam is GPL, so it must be replaced with a
permissively licensed virtual-camera component before Steadeye can be offered under any
non-GPL (commercial) license.
