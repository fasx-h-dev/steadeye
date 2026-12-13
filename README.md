<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/wordmark-dark.png">
    <img src="assets/wordmark-light.png" alt="Steadeye" width="460">
  </picture>
</p>
<p align="center"><i>From nervous to steady.</i></p>

# Steadeye

Steadeye keeps your eyes looking at the other person on video calls, even while you read your screen.
It shows up as a normal camera, for Teams, Zoom, Google Meet, Discord and any app that lets you pick one
(tested in a call so far: Teams).

- **Free and open source** (GPL)
- **Runs only on your computer.** No cloud, no account, nothing is uploaded.
- **Normal laptops.** No NVIDIA graphics card, Apple device or AI chip needed.

NVIDIA Broadcast, Apple FaceTime and Windows Studio Effects have eye-contact features, but only on
specific hardware. Steadeye runs on the normal processor.

<p align="center"><a href="https://github.com/fasx-h-dev/steadeye/releases/latest"><b>⬇ Download for Windows (free)</b></a> · <a href="README.ar.md">العربية</a></p>

> _Demo video coming soon: OFF vs ON, side by side._

## Who it's for

People who find eye contact on camera hard or tiring: social anxiety, ADHD, autism, nerves.
Also presenters, teachers and anyone reading notes during a call. (Not a medical device.)

## Measured results

Measured on recorded test clips of a real user (with glasses), on an Intel Core 7 350 laptop:

| | Without Steadeye | With Steadeye |
|---|---|---|
| Eyes off-centre while reading the screen | 1.73 px | **0.53 px** |
| Share of reading time the eyes are held centred | | **94 %** |
| Speed | | **~30 fps, ~12-18 ms per frame, ~10 % CPU** |

Stress test: 1,000 randomized runs on those clips with bad conditions added (dark and bright rooms,
changing light, blur, noise, low resolution, heavy compression, glare, face moved): **0 crashes**.
The tools for these tests are in [`tools/`](tools), so anyone can repeat them.

## How it works

1. **Face mesh.** Google's MediaPipe finds 478 points on your face 30 times a second, including
   eyelids and irises.
2. **Eye picture.** You look at a red dot where the other person's face will be. Steadeye saves your
   eyes looking there: 1 picture (Easy), or 3 or 5 at different head angles that it blends as you move.
3. **Swap inside the eyelids.** Each frame, the picture is fitted to your eye and drawn only inside
   your real eyelid opening. Eyelids, lashes, glasses and reflections stay real.
4. **Matches the room.** Brightness, contrast and sharpness are matched to the live camera every frame,
   so the eye doesn't look pasted on in dark, bright, hazy or blurry video.
5. **Steps aside when it should.** On a blink, squint, fast head movement, big head turn or looking far
   away (phone, keyboard), it shows your real eyes, gliding in and out smoothly.

It starts **OFF** every time, and `Ctrl+Alt+X` turns it off instantly.

## Install (Windows 10 or 11)

1. Download **Steadeye-Setup.exe** from the [Releases](https://github.com/fasx-h-dev/steadeye/releases) page and run it.
2. If Windows shows **"Windows protected your PC"**, click **More info → Run anyway**. This appears because
   Steadeye isn't code-signed yet. The full source code is here for anyone to check.
3. Click **Yes** when Windows asks for admin. That's needed once, to set up **Steadeye Camera**
   (Steadeye's own virtual webcam; nothing else to install).

### Run from source (developers, Python 3.11)

```powershell
git clone https://github.com/fasx-h-dev/steadeye.git
cd steadeye
py -3.11 -m venv venv
venv\Scripts\pip install -r requirements.txt
```

Then double-click **`run_steadeye.bat`**.

## Use

1. **Step 1:** click **Take eye picture**, choose **Easy (1)** and look at the red dot on the high beep.
   Press **Keep**. (Move your head a lot in calls? Choose **Better (3)** or **Best (5)**.)
2. **Step 2:** press the big button (or `Ctrl+Alt+G`) to turn it on.
3. **Step 3:** in your call app, choose the camera **Steadeye Camera**. The **Use in Teams/Zoom**
   button in Steadeye shows where that setting is.

| Hotkey | Action |
|---|---|
| `Ctrl+Alt+G` | on / off |
| `Ctrl+Alt+X` | off immediately |

When the retake button turns orange (lighting changed, or you moved much closer or further), retake
the eye picture.

## Privacy

Your eye picture and settings are stored only in `%LOCALAPPDATA%\Steadeye` on your computer.
Steadeye has no internet features at all.

## Limits

- Tested so far mainly on one person, with glasses, on one Intel laptop. Please report how it works for you.
- Windows only. No Mac version yet.
- Large head turns and looking far away switch back to your real eyes (on purpose).
- Strong glare on glasses and very dark rooms still look less natural.
- Steadeye Camera is new: tested in a Teams call (with a phone joined as a guest); Zoom and Google Meet
  calls are not tested yet.

## Intended use and responsibility

**You are responsible for following the rules of any meeting, exam, interview, competition or platform
you use Steadeye in.** Do not use it to deceive people, to cheat, or for anything illegal. The software
is provided without any warranty (see `LICENSE`).

## How it was built

Steadeye was designed, tested and shipped by Faisal Alfatehi, who chose what to build, made the product
decisions and tested it on his own face. The code was written with AI.

## License

Copyright (C) 2026 Faisal Alfatehi.

Steadeye is free software: you can share and change it under the **GNU General Public License,
version 2 or (at your option) any later version**. See [`LICENSE`](LICENSE).
Third-party credits: [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

"Steadeye" is the name of this project by Faisal Alfatehi. If you publish your own changed version,
please give it a different name and link back here.

**Companies:** a commercial license (for closed-source products) may be available. See [`COMMERCIAL.md`](COMMERCIAL.md).

## Contributing

Contributions are welcome. Please read [`CLA.md`](CLA.md) first: contributions to the official
Steadeye need the one-line CLA agreement in the pull request.
