#!/usr/bin/env python3
"""Shape one sound into what the moment needs ("sound design 01", references/sound-design-01.md).

Premiere cannot reverse, change speed or nest by script, so those versions are made here as new WAVs.
The source file is never changed. Needs requirements.txt.

  python3 sfx_shape.py peak    in.wav         # where the hit is, and which bands it fills
  python3 sfx_shape.py split   in.wav outdir      # whoosh -> impact (from the peak) + riser (impact reversed)
  python3 sfx_shape.py layers  in.wav outdir      # low copy (under 250 Hz) + high copy (over 2 kHz) to stack with the original
  python3 sfx_shape.py pitch   in.wav outdir -5   # semitones, same length
  python3 sfx_shape.py speed   in.wav outdir 0.7  # slower = longer AND deeper, faster = shorter AND brighter
  python3 sfx_shape.py reverse in.wav outdir

Options: --fps 29.97 (peak also in frames)  --low -12 --high 12 (semitones for "layers")
Place a sound by its peak: clip start = cut time - peak time.
"""
import argparse
import os

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

SR = 48000
BANDS = (("low", 20, 250), ("mid", 250, 2000), ("high", 2000, 20000))


def load(path):
    y, _ = librosa.load(path, sr=SR, mono=False)
    return np.atleast_2d(y)


def peak_time(y):
    """Loudest moment of a 10 ms envelope: steadier than the single highest sample."""
    win = int(SR * 0.010)
    env = np.convolve((y ** 2).mean(axis=0), np.ones(win) / win, mode="same")
    return int(env.argmax()) / SR


def bands(y):
    """Energy in each band, in dB relative to the strongest band."""
    spec = np.abs(np.fft.rfft(y, axis=1)) ** 2
    spec = spec.sum(axis=0)
    f = np.fft.rfftfreq(y.shape[1], 1 / SR)
    e = np.array([spec[(f >= lo) & (f < hi)].sum() for _, lo, hi in BANDS]) + 1e-12
    return 10 * np.log10(e / e.max())


def pitch(y, semitones):
    return np.stack([librosa.effects.pitch_shift(c, sr=SR, n_steps=semitones) for c in y])


def speed(y, factor):
    return np.stack([librosa.resample(c, orig_sr=SR * factor, target_sr=SR) for c in y])


def only_band(y, kind, hz, like):
    """Pitching alone leaves a windy sound's energy in the lows, so keep only the band this layer must fill.
    Brought back to the source's peak; balance the layers with clip volume."""
    y = sosfiltfilt(butter(4, hz, kind, fs=SR, output="sos"), y, axis=1)
    return y * (np.abs(like).max() / max(np.abs(y).max(), 1e-9))


def edge_fades(y, ms=3):
    n = min(int(SR * ms / 1000), y.shape[1] // 2)
    y = y.copy()
    if n:
        y[:, :n] *= np.linspace(0, 1, n)
        y[:, -n:] *= np.linspace(1, 0, n)
    return y


def report(name, y, fps):
    t = peak_time(y)
    b = "  ".join(f"{n} {v:.0f}" for (n, _, _), v in zip(BANDS, bands(y)))
    print(f"{name}: {y.shape[1] / SR:.3f} s | peak at {t:.3f} s (frame {t * fps:.1f}) | "
          f"{20 * np.log10(np.abs(y).max() + 1e-12):.1f} dBFS | bands dB: {b}")


def save(y, src, tag, outdir, fps):
    os.makedirs(outdir, exist_ok=True)
    top = np.abs(y).max()
    if top > 0.98:  # pitch/speed can push samples over full scale
        y = y * (0.98 / top)
    out = os.path.join(outdir, f"{os.path.splitext(os.path.basename(src))[0]} - {tag}.wav")
    if os.path.exists(out):
        raise SystemExit(f"already exists, not overwritten: {out}")
    # 64 spare samples: a WAV a few samples short loses a whole frame in Premiere
    sf.write(out, np.pad(y, ((0, 0), (0, 64))).T, SR, subtype="PCM_24")
    report(os.path.basename(out), y, fps)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["peak", "split", "layers", "pitch", "speed", "reverse"])
    p.add_argument("src")
    p.add_argument("outdir", nargs="?")
    p.add_argument("value", nargs="?", type=float)
    p.add_argument("--fps", type=float, default=29.97)
    p.add_argument("--low", type=float, default=-12)
    p.add_argument("--high", type=float, default=12)
    a = p.parse_args()
    if a.action != "peak" and not a.outdir:
        p.error("this action needs an output folder")
    if a.action in ("pitch", "speed") and a.value is None:
        p.error("this action needs a value")
    if a.action == "speed" and a.value <= 0:
        p.error("speed must be above 0")

    y = load(a.src)
    report("source", y, a.fps)
    if a.action == "split":
        # start 10 ms before the peak, so the attack itself survives the cut
        hit = edge_fades(y[:, max(0, int((peak_time(y) - 0.010) * SR)):])
        save(hit, a.src, "impact", a.outdir, a.fps)
        save(hit[:, ::-1], a.src, "riser", a.outdir, a.fps)
    elif a.action == "layers":
        save(edge_fades(only_band(pitch(y, a.low), "lowpass", 250, y)), a.src, f"low {a.low:g}st", a.outdir, a.fps)
        save(edge_fades(only_band(pitch(y, a.high), "highpass", 2000, y)), a.src, f"high +{a.high:g}st", a.outdir, a.fps)
    elif a.action == "pitch":
        save(edge_fades(pitch(y, a.value)), a.src, f"pitch {a.value:+g}st", a.outdir, a.fps)
    elif a.action == "speed":
        save(edge_fades(speed(y, a.value)), a.src, f"speed {a.value:g}x", a.outdir, a.fps)
    elif a.action == "reverse":
        save(edge_fades(y[:, ::-1]), a.src, "reversed", a.outdir, a.fps)


if __name__ == "__main__":
    main()
