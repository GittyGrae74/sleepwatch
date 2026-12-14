# Changelog

All notable changes to Sleepwatch. Versions follow [Semantic Versioning](https://semver.org/).
Keep this in step with `debian/changelog`, `__version__` in `src/sleepwatch`, the
man page header and the `<releases>` list in the metainfo file.

## 0.1.0~beta2 — 2026-12-14

Second beta, from the author's own testing.

- **Tidier window**: the graphs stay as they were, but the settings now sit in six
  tiles (When, Sound, Alarm screen, Other sound, After waking, Video mode). Each
  shows its current settings in one line and opens a small box of options when
  clicked. Every tile, option and graph title explains itself when you hover over
  it. The Alarm switch, Test alarm and Inspect… stay in view.
- **Alarm volume**: a slider from 10% to 150% for every alarm sound.
- **Other sound turned down**: while the alarm rings, videos and music drop to 20% of
  their volume (adjustable 0–80%), then go back to exactly where they were. If
  Sleepwatch stops mid-alarm, they're restored the next time it starts.
- **Rising alarm** (on by default): the alarm starts at 10% of its volume and rises in
  10% steps over a random 8–12 seconds, while other sound falls by the same share.
- **Strong pulse** (optional): the alarm fills the whole screen and swings from nearly
  black (about 4%) to white every 3–6 s, resting at each end for about a third of the
  time, so the change is easy to see and lights up the room. Every 2–6 s it goes
  black for a third of a second, always from a bright moment so the change is a big
  one. Any of those flashes (every one, or every 2nd–5th) can be a colour of your
  choice instead of black, picked from a palette or colour wheel. A colour flash
  starts with a 1-second fade to black; then the colour swells up out of the black
  over 1.3–3 s (a quick rise, a long hold, and a fall at 0.75 times the rise's
  speed), and the alarm screen snaps back. The words sit on a steady pale card so they stay readable. Choosing
  it asks you to accept the light-sensitivity warning (once). The soft pulse stays
  the standard.
- **Wider ranges**: asleep after 1–180 min, checks every 1–30 min after 15–300 s
  without input, usual video length 5–240 min, orb pause 1–60 min.
- **Inspect window**: look at any time range in the last 90 days, with from/to pickers,
  zoom (scroll wheel, or drag across part of the graph), earlier/later buttons, and
  totals for input, time past the sleep limit, missing data and detected sleeps.
  Drag across any graph in the main window to open it on that part. Also in the tray menu.
- **Smoother while ringing**: turning other sound down, and asking media players
  what's playing, now happen in the background, so a slow sound server or a
  media player that doesn't answer can't stall the alarm window or the sleep check.
  Sound that starts while the alarm rings is turned down at once, not up to 3 s later.
  Volumes are put back exactly (no more rounding down by one step), and only to the
  same app's same stream.
- **Video mode**: with autoplay, each video's length is now learned on its own
  (it used to learn the whole run of videos as one); the orbs still count from when
  you started watching.
- `sleepwatch --test-orb` shows an orb after 20 seconds, to check it appears over a
  full-screen video.
- Tests: `make test` (logic, safe on your own desktop) and `make desktop-check`.
- "Open sounds folder" is now "Sounds folder", so the window fits 1366-pixel screens.
- Needs `pactl` (package `pulseaudio-utils`) for the sound lowering.

## 0.1.0~beta1 — 2026-12-08

First public beta.

- Sleep detection from GNOME's idle timer within user-chosen active hours
- Looping alarm sound with random pauses; random / take-turns / chosen file; fallback sound
- Video mode: pauses the sleep rule during video playback (MPRIS), pulsing orb check-ins
  after your usual video length (manual or learned), 3 ignored orbs -> half-length countdown,
  choice for music/podcasts (normal rule / like video / ask)
- Mix mode (overlapping random chimes) and Soundscape mode (3–7 sounds on independent schedules)
- 20 built-in sounds: 15 synthesised by tools/make-sounds.py, 5 CC0 recordings from BigSoundBank
- Alarm window with slow colour changes and independent brightness pulsing
- Optional check mode (3 checks, 3–7 min apart, shown after 45–90 s without input)
- Optional carry-on past the end time when the last hour was inactive, with stop-until-next-period
- Optional shadow drops behind a light-sensitivity warning
- Week / 36-hour / 30-minute activity graphs; blank for no data; warnings for missing data
- Tray icon (AppIndicator), settings window, systemd user service
