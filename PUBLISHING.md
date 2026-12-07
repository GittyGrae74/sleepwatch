# Publishing checklist

Steps to go from "running it on my own PC" to "shared with the Linux community".

## 1. Before publishing

- [ ] Run it for a while and note anything to fix.
- [ ] Put your real details in, once (name, public email, GitHub username):

      ./set-identity.sh "Full Name" "email@address" github-username

  This replaces `Your Name`, `you@example.com` and `yourname` in every file and
  renames the two `data/io.github.yourname.Sleepwatch.*` files. A hyphen in the
  username becomes `_` in the app id (an AppStream rule), but stays in URLs.
  The email becomes public: use one you're happy to publish (GitHub's
  `…@users.noreply.github.com` address is an option).
- [ ] `make check` and `./build-deb.sh`: both should finish without errors, and
  lintian should print nothing.
- [x] Optional: take 1–2 screenshots (the graphs window and the alarm) for the
  README and add them to the metainfo file as `<screenshots>`.
- [ ] Optional: draw an app icon. It currently uses the system's
  `weather-clear-night-symbolic` icon, which works but isn't distinctive.

## 2. Switching your own PC from the hand-installed copy to the .deb

The hand-installed copy uses `~/.local/bin/sleepwatch.py` and a user service with
the same name as the packaged one. A user service in your home folder overrides
the packaged one, so remove it first. Your settings and history are kept, because
both versions use the same files.

    systemctl --user disable --now sleepwatch.service
    rm ~/.config/systemd/user/sleepwatch.service ~/.local/bin/sleepwatch.py \
       ~/.local/share/applications/local.sleepwatch.desktop
    systemctl --user daemon-reload
    sudo apt install ./dist/sleepwatch_0.1.0~beta1_all.deb
    systemctl --user enable --now sleepwatch.service

## 3. Licence compliance (GPL-3.0-or-later): already done

- [x] `LICENSE`: full GPL-3 text
- [x] Licence header with SPDX identifier in the program, Makefile, scripts and man page
- [x] `debian/copyright` in the machine-readable DEP-5 format, installed with the package
- [x] AppStream metadata under CC0-1.0 (the usual choice for metadata)
- [x] No bundled third-party code or media. The fallback alarm sound comes from the
      `sound-theme-freedesktop` package as a dependency and isn't copied in.
      Users' own sounds stay in their home folders and are never shipped.
- [ ] When you publish the source, publish all of it (this whole folder). Anyone
      who receives the .deb is entitled to the source; a public Git repository
      linked from the Homepage covers that.

## 4. Releasing a new version

Update the version in all of these, then rebuild:

- `__version__` in `src/sleepwatch`
- `debian/changelog`: add a new entry at the top (`dch -v 0.2.0` from the
  `devscripts` package does this for you)
- the `.TH` line in `man/sleepwatch.1`
- a new `<release>` in the metainfo file
- `CHANGELOG.md`

## 5. Where to share it

**GitHub (simplest, recommended first)**
1. Create the `sleepwatch` repository under your account.
2. `git init`, commit everything (the `.gitignore` already leaves out builds), push.
3. Make a release tagged `v0.1.0` (or `v0.1.0-beta.1` for a pre-release) and attach `dist/sleepwatch_0.1.0~beta1_all.deb`.
4. Point people to it in places such as r/gnome, r/debian or the GNOME Discourse.

**Ubuntu PPA (Launchpad)**: lets Ubuntu users `apt install` and get updates.
Needs a Launchpad account, a GPG key, and a signed source upload:
`dpkg-buildpackage -S`, then `dput`. Change `unstable` in `debian/changelog` to
the Ubuntu release name (e.g. `noble`).

**Debian itself**: the long route. File an "ITP" (intent to package) bug,
upload to mentors.debian.net, and find a sponsor to review and upload it. The
`debian/` folder is already in the standard format for this. Debian will also ask
for a `debian/watch` file and possibly `debian/upstream/metadata`.

**Flathub**: possible, but needs extra sandbox permissions (D-Bus access to GNOME's
idle monitor, autostart) and a different packaging format. Best left until later.

## 6. Known limits to mention when sharing

- GNOME only (it reads GNOME's idle timer).
- It can't distinguish sleeping from being away from the computer.
- Muted or quiet sound means no audible alarm; point people to **Test alarm**.
- Shadow drops carry a light-sensitivity warning and are off by default.
