#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 G.Nicholls <42694741+GittyGrae74@users.noreply.github.com>
"""
Synthesise Sleepwatch's built-in alarm sounds (buzzers, drums, cymbals, ...).

Every sound here is generated from scratch by this script, so the sounds are
original work under the same licence as Sleepwatch. Re-run it to rebuild them:

    python3 tools/make-sounds.py            # writes sounds/*.ogg (needs numpy + ffmpeg)
"""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sounds")
rng = np.random.default_rng(20261204)  # fixed seed: same sounds every build


# ------------------------------------------------------------ building blocks
def t(sec):
    return np.arange(int(sec * SR)) / SR


def silence(sec):
    return np.zeros(int(sec * SR))


def adsr(n, attack=0.005, release=0.05):
    env = np.ones(n)
    a, r = int(attack * SR), int(release * SR)
    if a:
        env[:a] = np.linspace(0, 1, a)
    if r:
        env[-r:] *= np.linspace(1, 0, r)
    return env


def decay(n, tau):
    return np.exp(-np.arange(n) / SR / tau)


def square(f, tt):
    return np.sign(np.sin(2 * np.pi * f * tt))


def saw(f, tt):
    return 2 * ((f * tt) % 1.0) - 1


def noise(sec):
    return rng.uniform(-1, 1, int(sec * SR))


def band(x, lo=None, hi=None):
    """Smooth FFT band-pass (lo/hi in Hz, either may be None)."""
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    mask = np.ones_like(f)
    if lo:
        mask *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi:
        mask *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(spec * mask, len(x))


def partials(f0, ratios, sec, taus, amps=None):
    tt = t(sec)
    amps = amps or [1.0] * len(ratios)
    return sum(a * np.sin(2 * np.pi * f0 * r * tt) * decay(len(tt), tau)
               for r, tau, a in zip(ratios, taus, amps))


def seq(*parts):
    return np.concatenate(parts)


def place(total_sec, hits):
    """Mix (start_sec, sound) pairs into one buffer."""
    out = np.zeros(int(total_sec * SR))
    for start, s in hits:
        i = int(start * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    return out


# ------------------------------------------------------------------- sounds
def buzzer_low():
    tt = t(1.1)
    x = square(98, tt) + 0.7 * square(147, tt) + 0.3 * saw(49, tt)
    return x * adsr(len(tt), 0.01, 0.08)


def buzzer_game_show():
    tt = t(0.9)
    x = saw(180, tt) + saw(183.5, tt)
    x *= 0.75 + 0.25 * np.sin(2 * np.pi * 30 * tt)
    return band(x, hi=3500) * adsr(len(tt), 0.005, 0.06)


def buzzer_pulse():
    tt = t(1.2)
    gate = (np.sin(2 * np.pi * 8 * tt) > 0).astype(float)
    return square(880, tt) * gate * adsr(len(tt), 0.002, 0.03) * 0.6


def kick():
    tt = t(0.6)
    freq = 45 + 115 * np.exp(-tt / 0.04)
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) * decay(len(tt), 0.22)
    click = band(noise(0.6), lo=2000) * decay(len(tt), 0.004) * 0.4
    return body + click


def kick_pattern():
    k = kick()
    return place(1.6, [(0, k), (0.4, k), (0.6, k), (1.0, k)])


def snare():
    n = 0.4
    tone = np.sin(2 * np.pi * 190 * t(n)) * decay(int(n * SR), 0.06)
    rattle = band(noise(n), lo=1500, hi=9000) * decay(int(n * SR), 0.13)
    return 0.6 * tone + rattle


def snare_roll():
    s = snare()
    return place(1.5, [(i * 0.09, s * (0.5 + 0.5 * i / 12)) for i in range(13)])


def tom(f):
    n = 0.5
    tt = t(n)
    freq = f * (1 + 0.5 * np.exp(-tt / 0.02))
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * decay(len(tt), 0.18)


def tom_fill():
    return place(1.3, [(i * 0.16, tom(f)) for i, f in enumerate([240, 200, 165, 135, 110])])


def hi_hats():
    hat = band(noise(0.08), lo=7000) * decay(int(0.08 * SR), 0.015)
    open_hat = band(noise(0.5), lo=6000) * decay(int(0.5 * SR), 0.15)
    hits = [(i * 0.125, hat * (1.0 if i % 2 == 0 else 0.6)) for i in range(7)]
    return place(1.4, hits + [(0.875, open_hat)])


def crash_cymbal():
    n = 2.8
    wash = band(noise(n), lo=3500) * decay(int(n * SR), 0.9)
    ring = partials(420, [1, 1.47, 2.09, 2.56, 3.21, 4.07, 5.13], n,
                    [0.5, 0.6, 0.7, 0.5, 0.6, 0.4, 0.3]) * 0.15
    return (wash + ring) * adsr(int(n * SR), 0.002, 0.3)


def gong():
    n = 3.5
    x = partials(98, [1, 1.52, 2.01, 2.68, 3.31, 4.12, 5.4], n,
                 [2.2, 1.6, 1.9, 1.2, 1.0, 0.7, 0.5],
                 [1, 0.8, 0.7, 0.5, 0.4, 0.3, 0.2])
    x *= 1 + 0.3 * np.sin(2 * np.pi * 3.2 * t(n))  # slow shimmer
    strike = band(noise(n), hi=1500) * decay(int(n * SR), 0.05) * 0.5
    return (x + strike) * adsr(int(n * SR), 0.01, 0.4)


def explosion():
    n = 2.8
    rumble = np.cumsum(noise(n))  # brown noise
    rumble = band(rumble - rumble.mean(), lo=25, hi=500)
    rumble /= np.abs(rumble).max()
    crack = band(noise(n), lo=800) * decay(int(n * SR), 0.05)
    thump = np.sin(2 * np.pi * 42 * t(n)) * decay(int(n * SR), 0.3)
    return (rumble * decay(int(n * SR), 0.8) + 0.6 * crack + 0.8 * thump) * adsr(int(n * SR), 0.004, 0.4)


def alarm_beeps():
    beep = np.sin(2 * np.pi * 2400 * t(0.07)) * adsr(int(0.07 * SR), 0.002, 0.005)
    group = seq(*[seq(beep, silence(0.06)) for _ in range(4)])
    return seq(group, silence(0.35), group)


def siren():
    n = 2.4
    tt = t(n)
    freq = 650 + 650 * (0.5 - 0.5 * np.cos(2 * np.pi * tt / 1.2))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    x = np.sin(phase) + 0.3 * np.sin(2 * phase) + 0.15 * np.sin(3 * phase)
    return x * adsr(len(tt), 0.05, 0.2)


def bike_bell():
    ring = partials(2100, [1, 1.37, 2.76, 5.4], 0.9, [0.35, 0.3, 0.2, 0.1], [1, 0.6, 0.4, 0.2])
    ring *= 1 + 0.25 * np.sin(2 * np.pi * 18 * t(0.9))
    return place(1.3, [(0, ring), (0.22, ring)])


def cowbell():
    n = 0.35
    tt = t(n)
    x = band(square(540, tt) + square(800, tt), lo=400, hi=4000) * decay(len(tt), 0.09)
    return place(1.2, [(0, x), (0.3, x * 0.8), (0.75, x)])


def claps():
    def clap():
        c = np.zeros(int(0.3 * SR))
        for k, d in enumerate([0, 0.011, 0.02]):  # a clap is a few fast bursts
            i = int(d * SR)
            n = len(c) - i
            b = band(rng.uniform(-1, 1, n), lo=900, hi=5000) * decay(n, 0.02 if k < 2 else 0.07)
            c[i:] += b
        return c
    return place(1.5, [(0, clap()), (0.33, clap()), (0.66, clap()), (0.85, clap())])


SOUNDS = {
    "buzzer-low": buzzer_low,
    "buzzer-game-show": buzzer_game_show,
    "buzzer-pulse": buzzer_pulse,
    "drum-kick": kick_pattern,
    "drum-snare-roll": snare_roll,
    "drum-tom-fill": tom_fill,
    "drum-hi-hats": hi_hats,
    "cymbal-crash": crash_cymbal,
    "gong": gong,
    "explosion": explosion,
    "alarm-beeps": alarm_beeps,
    "siren": siren,
    "bike-bell": bike_bell,
    "cowbell": cowbell,
    "hand-claps": claps,
}


def write_ogg(name, x):
    # even out loudness: aim for the same average level (-14 dB RMS), but never
    # let the peaks go over about -1 dB, so quiet, spiky sounds stay a bit softer
    rms = np.sqrt(np.mean(x ** 2))
    gain = min(10 ** (-14 / 20) / max(rms, 1e-9), 0.89 / max(np.abs(x).max(), 1e-9))
    x = x * gain
    x = x * adsr(len(x), 0.001, 0.01)          # no clicks at the ends
    pcm = (x * 32767).astype("<i2")
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        with wave.open(tmp.name, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        out = os.path.join(OUT, name + ".ogg")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp.name,
                        "-c:a", "libvorbis", "-q:a", "5", "-map_metadata", "-1",
                        "-fflags", "+bitexact", out], check=True)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, make in SOUNDS.items():
        x = make()
        write_ogg(name, x)
        print(f"{name:18} {len(x) / SR:4.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
