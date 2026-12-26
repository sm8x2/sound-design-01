#!/usr/bin/env python3
"""Measure every sound: length, where it peaks, its shape, loudness, bands, stereo movement; tempo/key/drop for music.
usage: measure.py files.txt out.jsonl tmpdir [--jobs 8]   . Reads only; writes 16 kHz copies for classify.swift in tmpdir."""
import hashlib, json, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.signal import lfilter
from scipy.io import wavfile

SR = 48000
MAXS = 420  # seconds read from very long files


def kweight(y):  # ITU-R BS.1770 at 48 kHz
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], y, axis=0)
    return lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y, axis=0)


def db(x):
    return float(10 * np.log10(max(float(x), 1e-12)))


def music(m, dur):
    import librosa
    y = librosa.resample(m[SR * 15: SR * 90] if dur > 60 else m[: SR * 75], orig_sr=SR, target_sr=22050)
    # tempo: autocorrelation at 1/2, 1, 2, 4 and 8 beats. Right on 29 of 29 beats with a BPM in the name, counting half/double as right
    o = librosa.onset.onset_strength(y=y, sr=22050, hop_length=256, aggregate=np.median)
    o = o - o.mean(); n0 = len(o); fr = 22050 / 256
    ac = np.fft.irfft(np.abs(np.fft.rfft(o, 2 * n0)) ** 2)[:n0]; ac /= ac[0] + 1e-9
    at = lambda lag: np.interp(lag, np.arange(n0), ac)
    grid = np.arange(70, 181, 0.25)
    tempo = float(max(grid, key=lambda b: (at(60 * fr / b) + at(30 * fr / b) * .5 + at(120 * fr / b) + at(240 * fr / b) * 1.5 + at(480 * fr / b))
                      * np.exp(-.5 * (np.log2(b / 145) / .5) ** 2)))
    ch = librosa.feature.chroma_stft(y=y, sr=22050).mean(axis=1)
    maj = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    mnr = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    names = "C C# D D# E F F# G G# A A# B".split()
    best = max((np.corrcoef(ch, np.roll(p, k))[0, 1], names[k] + t) for p, t in ((maj, ""), (mnr, "m")) for k in range(12))
    n = len(m) // (SR // 2)  # loudness per half second: biggest lasting jump = the drop
    e = 10 * np.log10((m[: n * (SR // 2)].reshape(n, -1) ** 2).mean(1) + 1e-9)
    drop = None
    if n > 24:
        jump = [e[i:i + 8].mean() - e[i - 8:i].mean() for i in range(8, n - 8)]
        k = int(np.argmax(jump))
        if jump[k] > 3:
            drop = [round((k + 8) / 2, 1), round(float(jump[k]), 1)]
    return {"bpm": round(tempo, 1), "key": best[1], "key_conf": round(float(best[0]), 2), "drop": drop}


def one(job):
    path, tmp, is_music = job
    r = {"path": path}
    try:
        p = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-t", str(MAXS), "-i", path, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                           capture_output=True, timeout=120)
        y = np.frombuffer(p.stdout, np.float32).reshape(-1, 2).astype(np.float64)
        if len(y) < 480:
            return {**r, "error": (p.stderr.decode()[-160:] or "no audio").strip()}
        m = y.mean(1)
        pw = (y ** 2).mean(1)
        hop = 240  # 5 ms
        n = len(pw) // hop
        env = np.convolve(pw[: n * hop].reshape(n, hop).mean(1), np.ones(2) / 2, "same")
        pk = int(env.argmax()); top = env[pk]
        if top < 1e-10:
            return {**r, "error": "silent file"}
        edb = 10 * np.log10(env / top + 1e-12)
        act = np.flatnonzero(edb > -35)
        a0, a1 = int(act[0]), int(act[-1]) + 1
        rise = np.flatnonzero(edb[: pk + 1] < -20)
        attack = (pk - (int(rise[-1]) if len(rise) else a0)) * 0.005
        fall = np.flatnonzero(edb[pk:] < -20)
        decay = (int(fall[0]) if len(fall) else n - pk) * 0.005
        pos = (pk - a0) / max(a1 - a0, 1)
        life = (a1 - a0) * 0.005
        sm = 10 * np.log10(np.convolve(env, np.ones(40) / 40, "same") / top + 1e-12)[a0:a1]
        steady = float((sm > sm.max() - 8).mean())
        above = np.concatenate(([0], (edb > -12).astype(int), [0]))
        st, en = np.flatnonzero(np.diff(above) == 1), np.flatnonzero(np.diff(above) == -1)
        # a new hit only counts when the sound really dropped away first (a wobbling boom is one hit)
        hits = 1 + int(sum((s - e) > 16 and edb[e:s].min() < -22 for s, e in zip(st[1:], en[:-1])))
        tops = [int(s + env[s:e].argmax()) for s, e in zip(st, en)]  # peak of each sound inside the file
        times = [round(b * 0.005, 2) for a, b in zip([None] + tops, tops) if a is None or edb[a:b + 1].min() < -22][:60]
        if attack > 1 and pos > 0.6 and decay < 0.7: shape = "builds up"
        elif hits >= 3 and steady < 0.8: shape = "several hits"
        elif life > 2 and steady > 0.6: shape = "steady"
        elif attack <= 0.06 and pos < 0.35: shape = "hit"
        elif pos > 0.68 and life > 0.6: shape = "builds up"
        elif pos < 0.3 and decay > 0.5: shape = "fades down"
        else: shape = "swell"
        k = (kweight(y) ** 2).sum(1)
        w = min(int(0.4 * SR), len(k)); cs = np.concatenate(([0], np.cumsum(k)))
        mom = (cs[w:] - cs[:-w])[:: SR // 10] / w
        g = mom[mom > 10 ** -6.93]  # -70 LUFS gate
        integ = None
        if len(g) and life > 3:
            g = g[g > g.mean() / 10]; integ = round(-0.691 + db(g.mean()), 1)
        seg = m[a0 * hop: min(a1 * hop, a0 * hop + SR * 30)]
        sp = np.abs(np.fft.rfft(seg)) ** 2; f = np.fft.rfftfreq(len(seg), 1 / SR); tot = sp.sum() + 1e-12
        band = lambda lo, hi: round(db(sp[(f >= lo) & (f < hi)].sum() / tot), 1)
        s = y[a0 * hop: a1 * hop]; L, R = s[:, 0], s[:, 1]
        side = ((L - R) ** 2).mean() / 2; mid = ((L + R) ** 2).mean() / 2
        t = max(len(s) // 3, 1); bal = lambda q: db((q[:, 1] ** 2).mean()) - db((q[:, 0] ** 2).mean())
        b1, b3 = bal(s[:t]), bal(s[-t:]); move = b3 - b1
        r.update(dur=round(len(y) / SR, 3), head=round(a0 * 0.005, 3), peak=round(pk * 0.005, 3), attack=round(attack, 3), decay=round(decay, 3),
                 life=round(life, 3), shape=shape, hits=hits, times=times if hits >= 3 else None, peak_db=round(20 * np.log10(np.abs(y).max() + 1e-9), 1), loud=round(-0.691 + db(mom.max()), 1), lufs=integ,
                 low=band(20, 250), mid=band(250, 2000), high=band(2000, 20000), phone=band(350, 9000),
                 centre=int((f * sp).sum() / tot), width=round(db(side) - db(mid), 1),
                 pan="left to right" if move > 8 else "right to left" if move < -8 else None)
        if is_music and len(y) > SR * 20:
            r.update(music(m, len(y) / SR))
        with open(path, "rb") as fh:
            r["md5"] = hashlib.md5(fh.read()).hexdigest()
        # 16 kHz copy for the recogniser: whole sound up to 24 s, else three 8 s pieces
        x = m[a0 * hop: a1 * hop] if life < 24 else np.concatenate([m[int(q * (len(m) - 8 * SR)):][: 8 * SR] for q in (0.1, 0.45, 0.8)])
        x = x[: len(x) // 3 * 3].reshape(-1, 3).mean(1)
        x = np.pad(x / (np.abs(x).max() + 1e-9) * 0.7, (0, max(0, 17600 - len(x))))
        r["wav16"] = os.path.join(tmp, hashlib.md5(path.encode()).hexdigest() + ".wav")
        wavfile.write(r["wav16"], 16000, (x * 32767).astype(np.int16))
    except Exception as e:  # one bad file must not stop the scan, but it is reported
        r["error"] = f"{type(e).__name__}: {e}"[:200]
    return r


if __name__ == "__main__":
    lst, out, tmp = sys.argv[1:4]
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 8
    os.makedirs(tmp, exist_ok=True)
    work = [(p, tmp, m == "1") for m, p in (l.rstrip("\n").split("\t", 1) for l in open(lst))]
    with ProcessPoolExecutor(jobs) as ex, open(out, "w") as fo:
        for r in ex.map(one, work, chunksize=4):
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
