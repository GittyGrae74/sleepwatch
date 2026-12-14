# Sleepwatch

**Wakes you if you fall asleep at your computer.**

**⬇ [Download the latest version](https://github.com/GittyGrae74/sleepwatch/releases)**
(a `.deb` for Debian 13 or similar, with GNOME), then follow [Install](#install).

Sleepwatch is a small alarm for the GNOME desktop. During the hours you choose, it
watches for mouse and keyboard input. If there's none for a set time (15 minutes by
default), it decides you've probably nodded off, then plays a looping alarm and
shows a large alarm window until you move the mouse.

It's an alarm first. The activity graphs are a bonus for your own curiosity.

![The alarm window: "Wake up", a timer, and "Move the mouse to stop the alarm"](screenshots/alarm.png)

## 🧪 Beta testers wanted

This is a **beta**. It works on its author's Debian 13 GNOME desktop, and now
needs other sleepy Linux users to try it. Download the `.deb` from the
[latest release](https://github.com/GittyGrae74/sleepwatch/releases), install it
(see [Install](#install)), use it for a few evenings, and tell me what happens.

Especially useful to hear about:

- **Your setup**: distro and version, GNOME version, Wayland or X11.
- **Did the alarm wake you?** Too early, too late, or not at all? Was it loud and
  annoying enough?
- **Video mode**: does the orb appear on top of **full-screen** video (YouTube in
  Firefox or Chrome, VLC, mpv)? This hasn't been checked on Wayland yet.
- **False alarms**: did it ring while you were awake (e.g. reading, or watching
  something it didn't recognise as video)?
- **Install problems**: missing dependencies, the tray icon not showing, the
  service not starting at login.

Please report anything at
[Issues](https://github.com/GittyGrae74/sleepwatch/issues). Include the output
of `sleepwatch --version` and, if something went wrong,
`journalctl --user -u sleepwatch.service -n 100`.

Settings and history are kept in your home folder, so later versions install
over the beta without losing anything.

## Features

- **Alarm** with your own sounds (random, take turns, or one chosen file), looping
  with a random 0.3–3 s pause so it's harder to tune out. Falls back to the
  built-in alarm sound if a file won't play.
- **Volume**: set the alarm from 10% to 150%. While it rings, other sound (videos,
  music) is turned down to 20% (adjustable), then put back afterwards. By default
  the alarm starts quietly and rises over 8–12 seconds as the other sound fades.
- **Mix**: random sounds from your folder chime at random moments, overlapping,
  each at its own volume and stereo position.
- **Soundscape**: pick 3–7 sounds from the 20 built-in ones (buzzers, drums,
  cymbals, gong, siren, cat, dog, rooster, cow, a child laughing, …) or your own,
  and each repeats on its own random schedule alongside the others.
- **Alarm window**: a large panel that slowly changes colour and pulses in
  brightness. Moving the mouse stops the alarm. Choose a **soft pulse** (standard)
  or a **strong pulse** that fills the whole screen, swings slowly from nearly black
  to white (resting a moment at each end) to light up the room, and blacks out for a
  moment every 2–6 seconds at its brightest. Any of those flashes (every one, or
  every 2nd–5th) can be a bright colour you pick instead of black: the screen fades
  to black over a second, the colour swells up out of the black, holds and fades
  (1.3–3 seconds), then the alarm screen snaps back. The strong pulse
  asks you to accept the light-sensitivity warning first.
- **Active hours**: alarms only between the times you set (e.g. 22:00–10:00).
- **Carry-on** (optional): if you were inactive for most of the last hour before
  the end time, the alarm keeps going; it can be stopped until the next period.
- **Check mode** (optional): after you wake, three click-to-confirm checks a few
  minutes apart (1–30 min), each only after a short quiet spell. A missed check
  sounds the alarm again; the third suggests rest may be due. No snooze.
- **Video mode**: while a video plays (browser, VLC, mpv, …) the normal sleep rule
  pauses. Once you've watched longer than your usual video length (set by hand,
  or learned from what you watch), a softly pulsing orb appears every 2 minutes;
  moving the mouse hides it for 1–60 minutes. After 3 ignored orbs, the alarm
  sounds in half the normal time unless you move. Music and podcasts can use the
  normal rule, count like video, or ask each time.
- **Shadow drops** (optional, **off by default**): brief full-screen black drops
  during the alarm. See the warning below.
- **Graphs**: past week (scrollable back 4 weeks), past 36 hours and past
  30 minutes, coloured from awake green to asleep navy. Blank means no data.
- **Inspect**: open any time range from the last 90 days in its own window, zoom in
  down to single minutes, and see totals for it. Drag across any graph to open it.
- **Tray icon** with status and quick toggles.
- **Warnings** if it can't read input, or wasn't running while you were logged in.

## Screenshots

**Main window:** activity graphs (green = awake, deepening blue = longer without
input) and settings.

![Main window with week, 36-hour and 30-minute activity graphs and settings](screenshots/main-window.png)

| Soundscape sounds | Tray menu |
|---|---|
| ![Choosing 3 to 7 built-in sounds for the soundscape alarm](screenshots/soundscape.png) | ![Tray menu with status, timeline, alarm and check-mode toggles](screenshots/tray-menu.png) |

## Privacy

Sleepwatch makes **no network connections** and sends nothing anywhere. It only
reads GNOME's idle timer (how long since the last input, not what you typed).
Everything it stores is in your home folder:

| File | What |
|---|---|
| `~/sleep-status.txt` | `likely asleep` or `unlikely sleeping` |
| `~/sleep-log.txt` | one line per detected sleep |
| `~/sleepwatch-sounds/` | your own alarm sounds (`.ogg` `.wav` `.mp3` `.flac` `.opus`; `.m4a` needs `gstreamer1.0-libav`) |
| `~/.config/sleepwatch/config.json` | settings |
| `~/.local/share/sleepwatch/` | activity history for the graphs (90 days) and lengths of videos watched (for "learn") |

## ⚠ Light-sensitivity warning

The optional **shadow drops** make the whole screen go black for about 1/3 s at
random 3–12 s intervals while the alarm rings, and the alarm panel pulses in
brightness. These are far slower than the 3-per-second rate photosensitivity
guidelines warn about, but **sudden changes in light can trigger seizures in
people with photosensitive epilepsy**. Shadow drops are off by default and can
only be turned on after acknowledging a warning. Don't use them if you, or anyone
who may see your screen, is sensitive to flashing or flickering light.

The optional **strong pulse** makes the whole screen swing from nearly black to
white and back every 3–6 seconds, and go black for a third of a second every 2–6
seconds, always from its brightest point. That's still well under the 3-per-second
rate, but these are large, sudden changes in light. If you choose colour flashes,
avoid saturated red: red flashes are the most likely to trigger seizures. It's off
by default, can only be turned on after accepting the same warning, and the same
advice applies.

## Requirements

- GNOME (it reads GNOME Shell/Mutter's idle timer), on Wayland or X11
- Debian 13 (trixie) or similar; the `.deb` pulls in the Python, GTK 3 and
  GStreamer packages it needs
- For the tray icon: the AppIndicator GNOME Shell extension
  (`gnome-shell-extension-appindicator`), enabled

## Install

```sh
sudo apt install ./sleepwatch_0.1.0.beta2_all.deb   # the file from the Releases page
```

Start it now and at every login (run as your normal user, not root):

```sh
systemctl --user enable --now sleepwatch.service
```

Open the window any time from Activities ("Sleepwatch") or by running
`sleepwatch`. For the tray icon, enable the extension, then log out and back in:

```sh
gnome-extensions enable ubuntu-appindicators@ubuntu.com
```

## Uninstall

```sh
systemctl --user disable --now sleepwatch.service
sudo apt remove sleepwatch
```

Your settings and history stay in your home folder (listed above); delete them if
you want them gone.

## Build from source

Quick build with only `dpkg-deb` (no extra tools):

```sh
./build-deb.sh          # -> dist/sleepwatch_<version>_all.deb, checked with lintian if installed
```

Standard Debian build (needs `debhelper`):

```sh
sudo apt install debhelper
dpkg-buildpackage -us -uc -b
```

Or install straight from the source tree into `/usr/local`:

```sh
sudo make install       # and: sudo make uninstall
```

`make check` validates the program, desktop file and AppStream metadata.
`make test` runs the logic tests; they're safe to run while Sleepwatch is running
(a temporary home folder, and nothing opens, plays or changes volume).
`make desktop-check` also tries the sound lowering on one silent test stream and
draws the windows off screen; it needs a running desktop.

## Limitations

- GNOME only, because it relies on GNOME's idle timer.
- It can't tell sleep apart from simply being away from the computer.
- Video mode tells video from audio by the playing app: browsers and video players
  count as video, so music played in a browser counts as video too.
- The video-mode orb shows on top of full-screen video on the author's GNOME 48
  desktop (Debian 13, Wayland), but this hasn't been checked on other setups; the
  optional soft chime is there in case it's hidden. To check yours, run
  `sleepwatch --test-orb` and put a video full screen within 20 seconds.
- If your sound is muted or very low, you won't hear the alarm. Use **Test alarm**.

## License

Copyright (C) 2026 G.Nicholls

Sleepwatch is free software: you can redistribute it and/or modify it under the
terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version. It comes with **no warranty**. See [LICENSE](LICENSE).

The AppStream metadata file is released under CC0-1.0.

**Sounds:** 15 built-in sounds are synthesised by `tools/make-sounds.py` (GPL, the
script is their source). 5 are public-domain (CC0) recordings from
[BigSoundBank](https://bigsoundbank.com). Details in [sounds/CREDITS.md](sounds/CREDITS.md).
