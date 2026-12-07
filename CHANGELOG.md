# Changelog

All notable changes to Sleepwatch. Versions follow [Semantic Versioning](https://semver.org/).
Keep this in step with `debian/changelog`, `__version__` in `src/sleepwatch`, the
man page header and the `<releases>` list in the metainfo file.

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
