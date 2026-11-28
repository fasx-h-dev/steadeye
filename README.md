<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/wordmark-dark.png">
    <img src="assets/wordmark-light.png" alt="Steadeye" width="460">
  </picture>
</p>
<p align="center"><i>From nervous to steady.</i></p>

# Steadeye

**Eye contact that feels natural, for everyone. Free, private, and it runs on a normal Windows laptop.**

Eye contact is how people feel heard. But on video calls it is hard: the camera is above the screen,
so looking at the person means looking away from the lens. And for many people, holding eye contact
is hard in the first place.

Steadeye gently keeps your eyes looking at the person you're talking to, in Microsoft Teams, Zoom,
Google Meet or any app that lets you pick a camera. It runs **only on your computer**: no cloud,
no account, no video ever leaves your PC.

Big tech already offers eye-contact features, but they need an NVIDIA RTX graphics card, an Apple
device, or a laptop with an AI chip. **Steadeye brings it to everyone else**, on the normal processor.

> _Demo video coming soon: OFF vs ON, side by side._

## Why it matters

- **Connection and trust.** Calls feel more personal and attentive when the other person feels seen.
- **Accessibility.** Helps neurodivergent people (ADHD, autism) and people with social anxiety
  communicate comfortably, without forcing eye contact that feels stressful.
- **Less fatigue.** No more straining to stare at a tiny webcam lens for a whole meeting.
- **More control.** People with some eye conditions or limited mobility get more say in how they
  appear on camera. (Not a medical device; results vary from person to person.)

## Who it's for

- People with **social anxiety, ADHD, autism**, or anyone who gets nervous on camera
- **Students, teachers and presenters**
- **Remote workers** in back-to-back meetings
- Anyone on a normal laptop who wants the eye-contact feature big tech keeps for expensive hardware

## How it works

1. **Face mesh.** Google's MediaPipe finds 478 points on your face 30 times a second, including
   your eyelids and irises.
2. **Three eye pictures.** You look at a red dot (where the other person's face will be) three times:
   head straight, turned a little left, turned a little right. Steadeye saves your eyes looking there,
   and while you talk it blends the pictures that match how your head is turned.
3. **Swap inside the eyelids.** Every frame, that picture is fitted to your current eye position
   and drawn only inside your real eyelid opening. Your real eyelids, lashes, glasses and
   reflections stay real, so blinks look normal.
4. **Steps aside when it should.** On a blink, squint, wide eyes, fast head movement, big head turn
   or looking far away, Steadeye shows your real eyes for a moment, gliding in and out so you never
   see a double eye.

It starts **OFF** (normal camera) every time, and `Ctrl+Alt+X` turns it off instantly.

## Requirements

- **Windows 10 or 11**. Steadeye has its own virtual webcam, **Steadeye Camera**. Nothing else to install (no OBS).
- A webcam

No NVIDIA graphics card or special AI chip is needed. Measured so far: about 30 fps, 18 ms per frame
and ~10 % CPU on an Intel Core 7 350 laptop with 16 GB RAM. Slower laptops are not tested yet.

## Install

1. Download **Steadeye-Setup.exe** from the [Releases](https://github.com/fasx-h-dev/steadeye/releases) page and run it.
2. If Windows shows **"Windows protected your PC"**, click **More info → Run anyway**. This appears because
   Steadeye isn't code-signed yet (signing costs money; it's planned). The full source code is right here
   for anyone to check.
3. Click **Yes** when Windows asks for admin. That's needed once, to set up Steadeye Camera.

### Run from source (developers, Python 3.11)

```powershell
git clone https://github.com/fasx-h-dev/steadeye.git
cd steadeye
py -3.11 -m venv venv
venv\Scripts\pip install -r requirements.txt
```

Then double-click **`run_steadeye.bat`**.

## Use

1. In Steadeye click **Take eye picture**, choose **Easy (1 picture)**, and look at the red dot on the high beep. Press **Keep**.
   (Move your head a lot in calls? Choose **Better (3)** or **Best (5)** instead.)
2. In your video app (Teams, Zoom, Google Meet, Discord...), choose the camera **Steadeye Camera**.
   Steadeye shows you where that setting is in each app (**Use in Teams/Zoom**).
3. Press the big button (or `Ctrl+Alt+G`) to turn it on.

| Hotkey | Action |
|---|---|
| `Ctrl+Alt+G` | on / off |
| `Ctrl+Alt+X` | panic: off immediately |

Retake the eye picture when your lighting, seat or glasses change.

## Privacy

Your eye picture, settings and texts are stored only in `%LOCALAPPDATA%\Steadeye` on your computer.
Steadeye has no internet features at all.

## Limits (honest)

- Three pictures cover small head turns. Large head turns switch back to your real eyes.
- Tested so far mainly on one person, with glasses, on one Intel laptop. Please report how it works for you.
- Steadeye Camera is new: tested with a camera app; a full Teams/Zoom test with another person is still to do.
- Bright reflections on glasses and very dark rooms make it look less natural.

## Intended use and responsibility

Steadeye is an eye-contact helper. **You are responsible for following the rules of any meeting,
exam, interview, competition or platform you use it in.** Do not use Steadeye to deceive people,
to cheat, or for anything illegal. The software is provided without any warranty (see `LICENSE`).

## License

Copyright (C) 2026 Faisal Alfatehi.

Steadeye is free software: you can share and change it under the **GNU General Public License,
version 2 or (at your option) any later version**. See [`LICENSE`](LICENSE).
Third-party credits: [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

"Steadeye" is the name of this project by Faisal Alfatehi. If you publish your own changed version,
please give it a different name and link back here.

**Companies:** a commercial license (for use in closed-source products) may be available later. See [`COMMERCIAL.md`](COMMERCIAL.md).

## Contributing

Contributions are welcome. Please read [`CLA.md`](CLA.md) first: contributions to the official
Steadeye need the one-line CLA agreement in the pull request.
