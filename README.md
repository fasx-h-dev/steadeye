# Steadeye

**Natural eye contact on a normal Windows laptop. No RTX card, no Mac, no AI chip needed.**

When you are nervous, your eyes dart around and the other person sees you looking away.
Steadeye keeps your eyes calm and looking where you choose, in Microsoft Teams, Zoom, Google Meet
or any app that lets you pick a camera. It runs **only on your computer**: no cloud, no account,
no video ever leaves your PC.

The big eye-contact tools need an NVIDIA RTX card, an Apple device, or a laptop with an AI chip.
Steadeye runs on the normal processor (CPU) instead.

> _Demo video coming soon: OFF vs ON, side by side._

## Who it's for

- People with **social anxiety, ADHD or nerves** on camera
- **Presenters, teachers and content creators**
- Anyone who wants calmer eye contact on video calls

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

- Windows 10/11
- A webcam
- [OBS Studio](https://obsproject.com/) installed (Steadeye sends its video to the **OBS Virtual Camera** device)
- Python 3.11

No NVIDIA graphics card or special AI chip is needed. Measured so far: about 30 fps, 18 ms per frame
and ~10 % CPU on an Intel Core 7 350 laptop with 16 GB RAM. Slower laptops are not tested yet.

## Install

```powershell
git clone https://github.com/fasx-h-dev/steadeye.git
cd steadeye
py -3.11 -m venv venv
venv\Scripts\pip install -r requirements.txt
```

Then double-click **`run_steadeye.bat`**.

## Use

1. In Steadeye click **Take eye picture**, press **Start**, and follow the 3 short steps (look at the red dot on each high beep). Press **Keep**.
2. In your video app, choose the camera **OBS Virtual Camera**.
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
- Needs OBS Studio installed for now (its virtual camera). A built-in camera is planned.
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

**Companies:** a commercial license (for use in closed-source products) may be available. Open an issue to get in touch.

## Contributing

Contributions are welcome. Please read [`CLA.md`](CLA.md) first: contributions to the official
Steadeye need the one-line CLA agreement in the pull request.
