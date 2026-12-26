#!/usr/bin/env python3
"""Search your own sounds first. Plain Python, nothing to install. Run catalog.py once before.
  find_sound.py soft whoosh                     words: name, folder, use, traits, what was heard
  find_sound.py --use riser --max 3             --use list = show all uses
  find_sound.py impact deep --phone             --phone = must work on a phone speaker
  find_sound.py --use beat --bpm 130            tempo within 3 %, half/double counted
Options: --min/--max seconds of real sound, --shape hit|"builds up"|"fades down"|swell|steady|"several hits", --n 12, --voices (include voice lines), --copies, --json"""
import argparse, json, os, re

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "library", "catalog.json")
SYN = {"woosh": "whoosh", "swoosh": "whoosh", "swish": "whoosh", "hit": "impact", "slam": "impact", "punch": "punch", "buildup": "riser", "click": "click", "pop": "pop",
       "phone": "clear on a phone", "fast": "short", "heavy": "deep", "low": "deep", "crisp": "bright", "bell": "ding", "coin": "coins", "car": "car", "lightning": "thunder"}
p = argparse.ArgumentParser(); p.add_argument("words", nargs="*"); p.add_argument("--use"); p.add_argument("--shape"); p.add_argument("--min", type=float); p.add_argument("--max", type=float)
p.add_argument("--bpm", type=float); p.add_argument("--n", type=int, default=12); p.add_argument("--phone", action="store_true"); p.add_argument("--voices", action="store_true")
p.add_argument("--copies", action="store_true"); p.add_argument("--json", action="store_true"); a = p.parse_args()
if not os.path.exists(LIB): raise SystemExit("No catalog yet: run catalog.py first.")
D = json.load(open(LIB)); S = D["sounds"]
if a.use == "list":
    c = {}
    for r in S: c[r["use"]] = c.get(r["use"], 0) + ("same_as" not in r)
    print("\n".join(f"{n:5} {u}" for u, n in sorted(c.items(), key=lambda x: -x[1]))); raise SystemExit
out = []
for r in S:
    if "same_as" in r and not a.copies: continue
    if r["use"].startswith("voice line") and not a.voices and "voice" not in (a.use or ""): continue
    if a.use and a.use.lower() not in r["use"].lower(): continue
    if a.shape and a.shape != r["shape"]: continue
    if a.min and r["life"] < a.min or a.max and r["life"] > a.max: continue
    if a.phone and r["phone"] < -9: continue
    if a.bpm and not ("bpm" in r and min(abs(r["bpm"] * k / a.bpm - 1) for k in (1, 2, .5)) < .03): continue
    folder, name = os.path.split(r["file"].lower()); tr = " ".join(r["traits"]); score = 0; miss = 0
    for w in map(str.lower, a.words):
        forms = {w, SYN.get(w, w)}
        s = max([5 * bool(re.search(r"(?<![a-z])" + re.escape(f), name)) or 2 * (f in name) for f in forms]) + 4 * any(f in r["use"] for f in forms) + 3 * any(f in tr for f in forms) + 1.5 * any(f in folder for f in forms)
        s += 4 * max([c for l, c in r["heard"] if any(f in l for f in forms)] or [0]); score += s; miss += s == 0
    if a.words and miss == len(a.words): continue
    out.append((score - 4 * miss, r))
out.sort(key=lambda x: (-x[0], x[1]["life"]))
if a.json: print(json.dumps([r for _, r in out[: a.n]], ensure_ascii=False, indent=1)); raise SystemExit
print(f"{len(out)} match, showing {min(a.n, len(out))}")
for s, r in out[: a.n]:
    print(f"\n{os.path.basename(r['file'])}\n   {r['use']} | {r['life']:.1f} s, peak at {r['peak']:.2f} s, {r['shape']} | {', '.join(r['traits'])} | loudest {r['loud']} LUFS"
          + (f" | {r['bpm']:.0f} BPM ({r['bpm_from']}), key {r['key']}" + (f", drop about {r['drop'][0]:.0f} s" if r['drop'] else "") if "bpm" in r else "")
          + (f" | {len(r['times'])} sounds inside" if r.get("times") and r["life"] > 5 else "") + (f" | {r['rights']}" if "rights" in r else "") + f"\n   {D['root']}/{r['file']}")
