#!/usr/bin/env python3
"""Synthesize a soft piano and pad at 80 BPM for a short product film."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, lfilter


def build_score(sr: int = 48000, duration: float = 18.5, bpm: float = 80.0) -> tuple[np.ndarray, int]:
    n = int(duration * sr)
    t = np.arange(n) / sr
    beat = 60 / bpm
    bar = 4 * beat
    rng = np.random.default_rng(7)

    def mtof(m):
        return 440 * 2 ** ((m - 69) / 12)

    L = np.zeros(n)
    R = np.zeros(n)

    def add(sig, i0, pan=0.0, g=1.0):
        e = min(n, i0 + len(sig))
        s = sig[: e - i0] * g
        L[i0:e] += s * (1 - pan) * 0.5 * 2**0.5 * 0.7
        R[i0:e] += s * (1 + pan) * 0.5 * 2**0.5 * 0.7

    def piano(m, dur=3.5, vel=1.0):
        f = mtof(m)
        N = int(dur * sr)
        tt = np.arange(N) / sr
        s = np.zeros(N)
        for h, a, d in [(1, 1, 1.6), (2, 0.45, 1.0), (3, 0.18, 0.6), (4, 0.08, 0.4), (5, 0.04, 0.3)]:
            inh = 1 + 0.0004 * h * h
            s += a * np.sin(2 * np.pi * f * h * inh * tt + rng.uniform(0, 6)) * np.exp(
                -tt * d * (1 + f / 900)
            )
        att = np.minimum(1, tt / 0.006)
        hammer = np.exp(-tt * 60) * rng.normal(0, 1, N) * 0.02
        s = s * att + hammer
        s *= np.minimum(1, np.maximum(0, (dur - tt) / 0.3))
        return s * vel * 0.12

    def pad(ms, dur):
        N = int(dur * sr)
        tt = np.arange(N) / sr
        s = np.zeros(N)
        for m in ms:
            f = mtof(m)
            for det in (-0.003, 0, 0.003):
                s += np.sin(2 * np.pi * f * (1 + det) * tt + rng.uniform(0, 6))
        env = np.minimum(1, tt / 1.2) * np.minimum(1, np.maximum(0, (dur - tt) / 1.2))
        return s * env * 0.012

    # Dmaj9 / Bm11 / Gmaj7 / Asus, one bar each, landing at 0, 3, 6, 9, 12, 15s
    prog = [
        [50, 57, 61, 64, 66],
        [47, 54, 57, 62, 64],
        [43, 50, 54, 59, 62],
        [45, 52, 55, 59, 64],
        [50, 57, 61, 64, 69],
        [50, 57, 62, 66, 69],
    ]
    for b, ch in enumerate(prog):
        s0 = b * bar
        add(pad([c for c in ch[1:4]], bar + 1.5), int(max(0, s0 - 0.2) * sr))
        add(piano(ch[0] - 12, 4, 0.9), int(s0 * sr), -0.2)
        pat = [ch[2], ch[3], ch[4], ch[3]] if b < 5 else [ch[2], ch[4], ch[3] + 12]
        for k, m in enumerate(pat):
            tk = s0 + k * beat + (0.02 if k else 0)
            add(piano(m + 12, 3.2, 0.55 if k else 0.7), int(tk * sr), 0.25 if k % 2 else -0.1)

    for m in [62, 66, 69, 74]:
        add(piano(m, 4.5, 0.5), int(15 * sr + 2 * beat * sr), 0.1)

    mix = np.stack([L, R], 1)
    irN = int(2.2 * sr)
    ir = rng.normal(0, 1, (irN, 2)) * np.exp(-np.arange(irN) / sr * 3.2)[:, None]
    wet = np.stack([fftconvolve(mix[:, c], ir[:, c])[:n] for c in range(2)], 1)
    wet /= np.max(np.abs(wet)) + 1e-9
    mix = mix / (np.max(np.abs(mix)) + 1e-9)
    out = 0.75 * mix + 0.35 * wet

    def whoosh(tc, dur=0.7, g=0.10):
        N = int(dur * sr)
        tt = np.arange(N) / sr
        x = rng.normal(0, 1, N)
        b, a = butter(2, [400 / (sr / 2), 3500 / (sr / 2)], "band")
        x = lfilter(b, a, x)
        env = (tt / dur) ** 2.2
        env[-int(0.03 * sr) :] *= np.linspace(1, 0, int(0.03 * sr))
        i0 = int((tc - dur) * sr)
        out[i0 : i0 + N, 0] += x * env * g
        out[i0 : i0 + N, 1] += x * env * g * 0.9

    for tc in [3, 6, 9]:
        whoosh(tc)
    whoosh(12, 1.0, 0.13)

    def tick(tc, g=0.05):
        N = int(0.08 * sr)
        tt = np.arange(N) / sr
        x = np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 90)
        i0 = int(tc * sr)
        out[i0 : i0 + N, 0] += x * g
        out[i0 : i0 + N, 1] += x * g

    tick(7.5)
    N = int(0.6 * sr)
    tt = np.arange(N) / sr
    th = np.sin(2 * np.pi * 55 * tt * (1 - 0.3 * tt)) * np.exp(-tt * 7)
    out[int(12 * sr) : int(12 * sr) + N] += th[:, None] * 0.22

    fade = np.ones(n)
    fo = int(1.6 * sr)
    fade[-fo:] = np.linspace(1, 0, fo) ** 1.5
    fade[: int(0.05 * sr)] = np.linspace(0, 1, int(0.05 * sr))
    out *= fade[:, None]
    out = out / np.max(np.abs(out)) * 0.85
    return out, sr


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthesize soft piano at 80 BPM for a product film.")
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("music.wav"),
        help="WAV path to write (default: ./music.wav)",
    )
    parser.add_argument("--duration", type=float, default=18.5, help="Length in seconds (default: 18.5)")
    parser.add_argument("--bpm", type=float, default=80.0, help="Tempo (default: 80)")
    parser.add_argument("--samplerate", type=int, default=48000, help="Sample rate (default: 48000)")
    args = parser.parse_args()

    audio, sr = build_score(sr=args.samplerate, duration=args.duration, bpm=args.bpm)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(args.output), audio, sr)
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
