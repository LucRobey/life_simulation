"""The music of the film, composed from its own scenes and synthesized with NumPy: no sample, no recording.

A pad (soft sines and a breath of air), a thumb piano, small glass chimes, a shaker, a bass and a bell share one small theme.
Every scene has its chords, and a density that follows the story: how many of the possible notes are played, from 0 to 1;
a bar is stretched so that scenes begin on a first beat. The events of the story are played on their day:
a birth (two rising notes), a death (one low bell), a sign that pops up, the steps of the climbers.
"""
from __future__ import annotations

import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000
NOTE = {n: i for i, n in enumerate("C Db D Eb E F Gb G Ab A Bb B".split())}
CHORD = {"": (0, 4, 7), "m": (0, 3, 7), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "sus": (0, 5, 7), "add9": (0, 4, 7, 14), "m9": (0, 3, 7, 14)}
THEME = [(0, 76, 1.5), (1.5, 79, 0.5), (2, 81, 1), (3, 79, 1), (4, 74, 2), (6, 72, 1), (7, 74, 1), (8, 76, 1.5), (9.5, 72, 0.5), (10, 69, 2), (12, 67, 1), (13, 69, 1), (14, 72, 2)]      # (beat, midi, beats)
# scene -> (chords, one per bar; pad, thumb piano, bass, theme: levels 0..1; notes of the thumb piano per beat)
PLAN = {
    "hook": (["Am9", "Fmaj7", "Am9", "Gsus"], .8, .25, .3, 0, 1), "title": (["Cadd9", "Fmaj7"], .9, .5, .6, .8, 2), "rules": (["C", "Fmaj7", "C", "G"], .5, .8, .5, 0, 2),
    "growth": (["F", "C", "G", "Am"], .6, .9, .7, 0, 2), "losses": (["Am9", "Fmaj7", "Dm7", "Am9", "Fmaj7", "Dm9", "Am", "Esus", "Am9"], .85, 0, .35, .45, 0), "climb": (["Dm7", "F", "C", "G", "Dm7", "F", "G"], .6, .9, .8, 0, 2),
    "twin": (["Am9", "Fmaj7", "Am9", "Esus"], .75, .25, .4, 0, 1), "scale": (["Dm9", "Am9", "Dm9", "Gsus", "Am9"], .6, .5, .4, 0, 1), "family": (["Fmaj7", "C", "Dm7", "G", "C"], .9, .7, .7, .8, 2),
    "hill": (["Am", "F", "C", "G", "Am", "F", "Dm7", "Esus", "Fmaj7", "C", "Dm9", "Am"], .7, .9, .8, 0, 2), "old": (["Fmaj7", "C", "Dm7", "Am9"], .8, .4, .5, .5, 1), "forget": (["C", "G", "Am7", "Fmaj7", "C"], .6, .8, .5, 0, 2),
    "lights": (["Fmaj7", "C", "Dm9", "Am9"], 1, .3, .6, .5, 1), "end": (["Fmaj7", "Gsus", "Cadd9"], 1, .5, .7, .9, 1),
}


# how full the music is along each scene: (part of the scene done, share of the notes played). It thins out with every loss and fills with the crowd.
DENSITY = {
    "hook": [(0, .35), (1, .55)], "title": [(0, .6), (1, .9)], "rules": [(0, .35), (.3, .45), (.75, .95), (1, .8)], "growth": [(0, .55), (.55, 1), (.75, .6), (1, .5)],
    "losses": [(0, .5), (.12, .4), (.25, .28), (.45, .14), (.6, .06), (1, 0)], "climb": [(0, .25), (.2, .4), (.45, .85), (.62, 1), (.72, .5), (.85, .25), (1, .15)],
    "twin": [(0, .45), (.5, .3), (1, .3)], "scale": [(0, .3), (.45, .7), (.7, .4), (1, .3)], "family": [(0, .5), (.3, .9), (1, .75)], "hill": [(0, .3), (.12, .45), (.33, 1), (.42, .5), (.6, .3), (1, 1)],
    "old": [(0, .6), (.45, .4), (.7, .2), (1, 0)], "forget": [(0, .35), (.6, .9), (.8, .7), (1, .4)], "lights": [(0, .4), (.4, .7), (1, .45)], "end": [(0, .6), (1, .4)],
}


def freq(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def chord(name, low=48):
    root = name[:2] if len(name) > 1 and name[1] == "b" else name[0]
    r = NOTE[root]
    base = low + (r - low % 12) % 12
    return [base + i for i in CHORD[name[len(root):]]]


class Mix:
    def __init__(self, seconds):
        self.n = int(seconds * SR)
        self.dry, self.wet = np.zeros((self.n, 2)), np.zeros((self.n, 2))

    def add(self, t, x, gain=1.0, pan=0.0, wet=0.35):
        i = int(t * SR)
        if i < 0 or i >= self.n:
            return
        x = x[: self.n - i]
        lr = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1) * gain
        self.dry[i:i + len(x)] += lr * (1 - wet)
        self.wet[i:i + len(x)] += lr * wet


def pad(ms, d, bright=0.3):
    t = np.arange(int((d + 1.6) * SR)) / SR
    out = np.zeros_like(t)
    for k, m in enumerate(ms):
        for det, a in ((-0.05, .5), (0.05, .5)):
            f = freq(m + det)
            out += a * (np.sin(2 * np.pi * f * t + k) + bright * 0.5 * np.sin(4 * np.pi * f * t + k) + bright * 0.18 * np.sin(6 * np.pi * f * t))
    env = np.clip(t / 1.3, 0, 1) ** 1.5 * np.clip((d + 1.6 - t) / 1.6, 0, 1) ** 1.5
    return out / len(ms) * env * (1 + 0.06 * np.sin(2 * np.pi * 0.23 * t))


def pluck(m, d=1.6):                                                    # a thumb piano: a sine and two short, inharmonic tines
    t = np.arange(int(d * SR)) / SR
    f = freq(m)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2) + 0.22 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t * 6) + 0.17 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 17) + 0.07 * np.sin(2 * np.pi * f * 8.9 * t) * np.exp(-t * 24)) * np.clip(t / 0.003, 0, 1) * np.clip((d - t) / 0.1, 0, 1) + 0.05 * tick(d)


NOISE = np.random.default_rng(7).standard_normal(SR * 6)


def tick(d):                                                            # the nail on the tine
    n = int(d * SR)
    return NOISE[:n] * np.exp(-np.arange(n) / SR * 160)


def glass(m, d=2.6):                                                    # a small glass chime, for the light at the top of the sound
    t = np.arange(int(d * SR)) / SR
    f = freq(m)
    return sum(a * np.sin(2 * np.pi * f * q * t) * np.exp(-t * k) for q, a, k in ((1, 1, 2.2), (2.76, .5, 3.4), (5.4, .22, 6))) * np.clip(t / 0.003, 0, 1) * np.clip((d - t) / 0.3, 0, 1)


def shaker(d=0.12):
    t = np.arange(int(d * SR)) / SR
    return HISS[3000:3000 + len(t)] * np.clip(t / 0.018, 0, 1) * np.exp(-t * 34)


def soft(m, d):                                                         # the voice of the theme: a felt piano, round
    t = np.arange(int((d + 1.4) * SR)) / SR
    f = freq(m)
    x = sum(a * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (1.1 + 0.9 * h)) for h, a in ((1, 1), (2, .34), (3, .12), (4, .05)))
    return x * np.clip(t / 0.012, 0, 1) * np.clip((d + 1.4 - t) / 0.8, 0, 1)


def bell(m, d=5.0):
    t = np.arange(int(d * SR)) / SR
    f = freq(m)
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * k) for r, a, k in ((1, 1, .9), (2.0, .35, 1.6), (2.76, .16, 2.6), (0.5, .4, .7))) * np.clip(t / 0.012, 0, 1) * np.clip((d - t) / 1.0, 0, 1)


def tock(m=74, d=0.14):                                                 # a wooden step
    t = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * freq(m) * t * (1 - 0.6 * t)) * np.exp(-t * 46) * np.clip(t / 0.003, 0, 1)


def band(x, lo, hi):
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (f / hi) ** 4) * (1 - 1 / (1 + (f / max(lo, 1)) ** 4))
    return np.fft.irfft(X * (g if x.ndim == 1 else g[:, None]), len(x), axis=0)


HISS = band(NOISE, 4200, 11000)
BREATH = band(np.random.default_rng(8).standard_normal(SR * 12), 2500, 8000)


def when(scene, year):
    """The second of a scene at which its clock passes `year` (None if it does not)."""
    k = scene["years"]
    for (a, x), (b, y) in zip(k, k[1:]):
        if x <= year <= y and y > x:
            return a + (b - a) * (year - x) / (y - x)
    return None


def compose(script, story):
    total, rng = script["total"], np.random.default_rng(1)
    mx, t0 = Mix(total + 0.5), 0.0
    gate = np.ones(mx.n)                                                # the music stops when a child dies
    for s in script["scenes"]:
        d, (chords, p, k, b, th, per) = s["dur"], PLAN[s["id"]]
        bars = max(1, round(d / 3.35))
        bar = d / bars
        beat = bar / 4
        dens = lambda u: float(np.interp(u / d, *zip(*DENSITY[s["id"]])))
        for i in range(bars):
            c, t = chords[i % len(chords)], t0 + i * bar
            lift = 1.0
            if s["id"] == "hill":                                       # it grows while they climb, falls silent at the question, opens on "People."
                q = s["cue"]
                if q["ask"] - 0.3 < i * bar < q["open"] - 0.8:
                    lift = 0.3
                elif i * bar < q["top"]:
                    lift = 0.6 + 0.5 * i * bar / q["top"]
            ms = chord(c)
            mx.add(t, pad([ms[0]] + [m + 12 if m < 55 else m for m in ms[1:]], bar), 0.23 * p * (0.6 + 0.4 * lift), 0, 0.5)
            mx.add(t, pad([ms[0] - 12], bar, 0.1), 0.17 * b * lift, 0, 0.1)
            m = int((bar + 1.2) * SR)
            mx.add(t, BREATH[:m] * np.sin(np.pi * np.arange(m) / m) ** 2, 0.014 * p * lift, 0.3 * (-1) ** i, 0.6)
            if k == 0 and dens(i * bar) == 0 or lift <= 0.35:
                continue
            tones = [m + 12 for m in ms] + [ms[0] + 24, ms[1] + 24, ms[2] + 24]
            walk = [0, 2, 1, 3, 2, 4, 3, 5] if s["id"] in ("climb", "hill", "growth") else [0, 2, 4, 1, 3, 2, 4, 2]
            for j in range(16):                                         # sixteen places in a bar; the strong ones fill first
                need = (0.02, 0.9, 0.55, 0.95, 0.3, 0.88, 0.45, 0.8)[j % 8] + (0.06 if j >= 8 else 0)
                D = dens(i * bar + j * beat / 4)
                if D < need or (j % 4 and rng.random() < 0.12):
                    continue
                n = tones[walk[(j // 2 if j % 2 == 0 else j) % 8] % len(tones)]
                v = 0.15 * max(k, 0.45) * lift * (1.0 if j % 8 == 0 else 0.7 if j % 2 == 0 else 0.42)
                mx.add(t + j * beat / 4 + rng.random() * 0.008, pluck(n), v, 0.45 * np.sin(j * 1.3 + i), 0.4)
                if j % 8 == (0 if i % 2 else 4) and D > 0.25:
                    mx.add(t + j * beat / 4 + 0.01, glass(n + 24 if n < 74 else n + 12), 0.030 * (0.5 + D) * lift, -0.5 * np.sin(j + i * 2.1), 0.55)
                if s["id"] in ("rules", "growth", "climb", "hill", "family", "forget") and D > 0.5 and j % 2 == 0:
                    mx.add(t + j * beat / 4, shaker(), 0.06 * D * lift * (1 if j % 4 == 2 else 0.5), 0.25, 0.15)
        if th:
            q = 0.2 if s["id"] == "end" else 0
            for at, m, ln in THEME:
                t = (at + 4 * (s["id"] in ("family", "old", "lights", "losses"))) * beat + q
                m2 = {76: 72, 79: 76, 81: 77, 74: 71, 72: 69, 69: 64, 67: 64}[m] if s["id"] == "losses" else m
                if t < d - 1.2:
                    mx.add(t0 + t, soft(m2, ln * beat), 0.2 * th, -0.12, 0.45)

        # ---- the events, on their day
        births, deaths = [], []
        if s["id"] in ("growth", "family"):
            births = [story["born"], *(q["t"] for q in story["kids"])]
        if s["id"] == "losses":
            deaths = [q["t"] for q in story["lost"]][: -1 if s.get("hush") else None] + [q["guardian"]["t"] for q in story["lost"] if "guardian" in q]
        for y in births:
            t = when(s, y)
            if t is not None:
                mx.add(t0 + t, pluck(84, 2), 0.2, 0.1, 0.5), mx.add(t0 + t + 0.16, pluck(88, 2.4), 0.2, 0.2, 0.5)
        for y in deaths:
            t = when(s, y)
            if t is not None:
                mx.add(t0 + t, bell(57), 0.2, 0, 0.6)
        for h in s.get("hush", []):                                     # no bell for her: everything stops, only the wind is left; it comes back with the next scene
            u = np.arange(mx.n) / SR - t0
            gate *= 1 - np.clip((u - h + 0.35) / 0.35, 0, 1) * (1 - np.clip((u - h - 2.3) / 1.6, 0, 1))
        if s.get("dies"):
            mx.add(t0 + s["dies"], bell(57), 0.2, 0, 0.6), mx.add(t0 + s["dies"] + 0.5, glass(93, 4), 0.03, 0.2, 0.7)
        if s.get("equation"):                                           # 0.50, then 1.50: the first and the last price
            for (at, _), m in zip(s["equation"]["years"], (79, 86)):
                mx.add(t0 + at, glass(m, 3), 0.07, 0, 0.5)
        for g in s.get("signs", []):
            mx.add(t0 + g["at"], tock(69), 0.28, 0, 0.3), mx.add(t0 + g["at"] + 0.1, pluck(79), 0.12, 0, 0.4)
        for i, g in enumerate(s.get("people", [])):
            for j in range(min(10, len(g["ranks"]))):
                mx.add(t0 + g["at"] + 0.6 + j * 0.09, pluck((79, 76, 74, 72)[i % 4] + (0, 3, 5)[j % 3], 1.2), 0.1, -0.5 + 0.1 * j, 0.45)
        if s["id"] == "hill":
            q = s["cue"]
            t = q["walk"] + 1
            while t < q["top"]:                                         # steps
                mx.add(t0 + t, tock(62 + int(rng.integers(0, 5)) * 2), 0.07 + 0.03 * rng.random(), rng.random() * 0.8 - 0.4, 0.25)
                t += 0.21 + 0.05 * rng.random()
            for j, m in enumerate((60, 64, 67, 72, 76, 79)):            # the earth opens
                mx.add(t0 + q["open"] - 0.1 + j * 0.11, soft(m, 3), 0.1, -0.3 + 0.12 * j, 0.6)
        if s["id"] == "climb":
            mx.add(t0 + s["captions"][-1]["at"] + 0.3, bell(76), 0.08, 0.2, 0.6)
        t0 += d

    n = mx.n                                                            # the sea, under the first and the last scenes
    sea = band(rng.standard_normal((n, 2)), 120, 700)
    t = np.arange(n) / SR
    first = script["scenes"][0]["dur"] + script["scenes"][1]["dur"]
    shape = np.clip((first + 4 - t) / 8, 0, 1) + np.clip((t - (total - 22)) / 6, 0, 1)
    sea *= (shape * (0.55 + 0.45 * np.sin(2 * np.pi * t / 7.5) ** 2))[:, None] * 0.035 / sea.std()

    ln = int(3.2 * SR)                                                  # a warm hall: decaying noise, with a little of its highs
    ir = band(rng.standard_normal((ln, 2)) * np.exp(-np.arange(ln) / SR * 2.0)[:, None], 150, 7500)
    ir /= np.sqrt((ir ** 2).sum(0))
    size = 1 << int(np.ceil(np.log2(n + ln)))
    wet = np.fft.irfft(np.fft.rfft(mx.wet, size, axis=0) * np.fft.rfft(ir, size, axis=0), size, axis=0)[:n]
    wind = band(rng.standard_normal((n, 2)), 250, 1400)
    wind *= ((1 - gate) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 2.7)))[:, None] * 0.0022 / wind.std()
    x = band((mx.dry + 0.9 * wet) * gate[:, None] + sea + wind, 32, 14000)
    x *= (np.clip(t / 0.8, 0, 1) * np.clip((total - t) / 3.0, 0, 1))[:, None]
    return x


def write(path, x):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2), f.setsampwidth(2), f.setframerate(SR)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def loudness(path) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(r[r.rindex("I:"):].split()[1])


def main(data: Path, out: Path, target=-16.0):
    x = compose(json.loads((data / "script.json").read_text()), json.loads((data / "story.json").read_text()))
    x *= 0.25 / np.abs(x).max()
    gain = 1.0
    for _ in range(3):                                                  # reach the target loudness, with a gentle ceiling at -2 dB
        y = np.tanh(x * gain / 0.8) * 0.8
        write(out, y)
        now = loudness(out)
        gain *= 10 ** ((target - now) / 20)
    print(f"music: {len(x) / SR:.1f} s, {now:.1f} LUFS, peak {20 * np.log10(np.abs(y).max()):.1f} dBFS")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
