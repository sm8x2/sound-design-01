#!/usr/bin/env python3
"""Build or refresh the catalog of your sound folder -> library/catalog.json. Only reads the folder; unchanged files are not measured again.
  python3 catalog.py            (macOS; first run about 2 minutes for 1,800 files, later runs a few seconds)
The folder is ~/Music. Another one: SOUND_LIBRARY="/path/to/sounds" python3 catalog.py
What each sound IS comes from folder + file name first, the measured shape second, the macOS recogniser third."""
import json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "library", "catalog.json")
LOCAL = os.path.join(HERE, "..", "library", "local.json")
ROOT_NAME = os.environ.get("SOUND_LIBRARY", "~/Music").rstrip("/")
ROOT = os.path.expanduser(ROOT_NAME)
EXT = (".wav", ".mp3", ".flac", ".aif", ".aiff", ".m4a", ".ogg", ".mp4", ".mov")
VERSION = 3  # raise it when measure.py changes, so everything is measured again
PRIVATE = re.compile(r"whatsapp", re.I)  # private voice recordings: listed nowhere, never analysed

RULES = [  # (use, regex on "folder/name"), first match wins. Your own folders: add them in library/local.json, they are read first
    ("voice line", r"/voices?/"), ("transition video", r"/transitions?/.*\.(?:mp4|mov)$"), ("beat", r"/beats?/|type beat"), ("drum one-shot", r"drum kit|/drums/"),
    ("ambience: crowd / sport", r"marathon|crowd|applause|soccer|goal|clapping"), ("ambience: city", r"city traffic|city street|ambulance"),
    ("ambience: room", r"empty room|room tone|hospital ambience"), ("heartbeat", r"heart ?beat"), ("glass", r"glass|window_shatter"),
    ("wind", r"/wind\b|blizzard"), ("water", r"\bwater\b|bubbles\b|ocean|river|jet ski"), ("car engine", r"engine rev|/cars?\b|motorcycle"),
    ("tension / horror", r"tension|horror|creepy|drone_|dystopian|deep ambient"),
    ("UI click / pop", r"light switch|/(?:sfx- ?)?ui[ _-]|click_0|sci fi click|simple click|boop|mouse click|\bpop\b|button menu"),
    ("notification / ding", r"\bding\b|\bping \d|notification|alert|focus beep"),
    ("music", r"/songs?/|Media\.localized/Music/(?!Unknown Artist)"),
    ("downer / wind-down", r"downer|wind down|shut down|power down|drop down"),
    ("riser", r"riser|build ?-?_?up|/build\.|rising|electronic wind up"),
    ("camera", r"camera|shutter|polaroid|slr|paparazzi"), ("typing", r"typing|keyboard|typewriter|pressing keys|mechanical key"),
    ("glitch", r"glitch"), ("film burn", r"film ?burn"), ("data / counter", r"data transfer|data loading|digital_?data|counter"),
    ("game / reward", r"slot ?machine|coins?\b|/games?/"), ("paper", r"paper|page|book sfx|marker on"), ("clock / ticking", r"clock|ticking|stopwatch"),
    ("sword / blade", r"sword|blade|slice|knife|metal_slice|slash|arrows"), ("gun", r"/guns?/|gun |gunshot"),
    ("whoosh", r"whoosh|woosh|swoosh|swish|fly ?by|glide|sweep"),
    ("braam", r"braam"), ("pulse", r"pulse"), ("explosion", r"explosion|collapse"), ("drop / bass", r"/drops/|bass[ _]drop|cinematic-bass|808"),
    ("boom", r"boom"), ("impact / slam", r"impact|slam|/hit|hit_|punch|thump|landing|thud|kick"), ("fire", r"fire|flame|burst"),
    ("electric", r"electric"), ("cloth", r"cloth|velcro"), ("thunder / rain", r"thunder|rain\b|lightning"), ("forest / birds", r"forest|bird|crow\b|seagull"),
    ("scream / laugh", r"scream|laugh|evil"), ("breath / human", r"breath|inhale"), ("magic", r"/magic/"), ("sci-fi", r"sci-?fi|hud|alien|robot"),
    ("radio / static", r"radio|static|communication"), ("mechanical", r"/mechanical/|gears|ratchet|winding|chain|rotating metal"), ("train", r"train\b"),
    ("animal", r"horse|lion|\bdog\b"), ("ice / rock crack", r"ice crack|rock break"), ("sport", r"billiard|football"), ("piano hit", r"piano"), ("reverse / DJ fx", r"reverse"), ("meme / voice clip", r"\bmeme"),
]
RIGHTS = [("song or video soundtrack: check the licence", r"official (?:audio|video|music)"), ("Epidemic Sound: needs a subscription", r"/ES_|epidemic"),
          ("name says free", r"no copyright|copyright free|royalty|free sound|free download")]
MUSIC_FOLDERS = ["Music/Media", "/beats", "/songs"]
if os.path.exists(LOCAL):  # personal words stay in library/local.json, which git ignores (example: local.example.json)
    _l = json.load(open(LOCAL))
    PRIVATE = re.compile("|".join([PRIVATE.pattern, *_l.get("private", [])]), re.I)
    RULES = [tuple(x) for x in _l.get("rules", [])] + RULES
    RIGHTS = [tuple(x) for x in _l.get("rights", [])] + RIGHTS
    MUSIC_FOLDERS += _l.get("music_folders", [])


def use_of(rel, r):
    s = "/" + rel
    for use, rx in RULES:
        if re.search(rx, s, re.I):
            top = [a for a, _ in r.get("heard", [])[:3]]
            if use == "music" and any("thunder" in a or a == "rain" for a in top) and "music" not in top: return "thunder / rain"
            return use
    h = [a for a, _ in r.get("heard", [])]  # nothing in the name: fall back on what was measured and heard
    if "whoosh_swoosh_swish" in h[:2]: return "whoosh"
    if r.get("shape") == "builds up": return "riser"
    if r.get("shape") in ("hit", "fades down") and r.get("low", -99) > -4: return "impact / slam"
    return "other"


def traits(r):
    t = []
    if r["low"] > -2 and r["mid"] < -8: t.append("deep")
    elif r["high"] > -4: t.append("bright")
    elif min(r["low"], r["mid"], r["high"]) > -9: t.append("full")
    else: t.append("mid")
    t.append("very short" if r["life"] < 0.4 else "short" if r["life"] < 1.2 else "medium" if r["life"] < 3 else "long" if r["life"] < 20 else "very long")
    if r["phone"] > -5: t.append("clear on a phone")
    elif r["phone"] < -12: t.append("almost silent on a phone")
    if r["width"] < -45: t.append("mono")
    elif r["width"] > -6: t.append("wide")
    if r.get("pan"): t.append("moves " + r["pan"])
    return t


def main():
    old = {}
    if os.path.exists(OUT):
        d = json.load(open(OUT))
        if d.get("version") == VERSION and d.get("root") == ROOT_NAME:
            old = {x["file"]: x for x in d["sounds"]}  # failed files are always tried again
    todo, keep, priv = [], [], 0
    for d, ds, fs in os.walk(ROOT):
        ds[:] = sorted(x for x in ds if not x.endswith(".musiclibrary"))
        for f in sorted(fs):
            if f.startswith(".") or not f.lower().endswith(EXT): continue
            p = os.path.join(d, f)
            if PRIVATE.search(f): priv += 1; continue
            st = os.stat(p); rel = os.path.relpath(p, ROOT); sig = f"{st.st_size}-{int(st.st_mtime)}"
            if rel in old and old[rel].get("sig") == sig: keep.append(old[rel])
            else: todo.append((p, rel, sig))
    print(f"{len(keep)} unchanged, {len(todo)} to measure, {priv} private voice recordings skipped")
    new = []
    if todo:
        with tempfile.TemporaryDirectory() as tmp:
            lst = os.path.join(tmp, "l.txt"); res = os.path.join(tmp, "r.jsonl")
            mus = lambda rel: any(k.lower() in "/" + rel.lower() for k in MUSIC_FOLDERS)
            open(lst, "w").write("".join(f"{int(mus(rel))}\t{p}\n" for p, rel, _ in todo))
            subprocess.run([sys.executable, "-I", "-W", "ignore", os.path.join(HERE, "measure.py"), lst, res, os.path.join(tmp, "w"), "--jobs", "8"], check=True)
            subprocess.run(["swiftc", "-O", os.path.join(HERE, "classify.swift"), "-o", os.path.join(tmp, "classify")], check=True, stderr=subprocess.DEVNULL)
            rows = [json.loads(l) for l in open(res)]; wavs = [r["wav16"] for r in rows if "wav16" in r]
            procs = []
            for i in range(3):
                fi, fo = open(f"{tmp}/i{i}", "w+"), open(f"{tmp}/o{i}", "w"); fi.write("".join(w + "\n" for w in wavs[i::3])); fi.seek(0)
                procs.append(subprocess.Popen([os.path.join(tmp, "classify")], stdin=fi, stdout=fo))
            if any(p.wait() for p in procs): raise SystemExit("the recogniser failed")
            heard = {json.loads(l)["path"]: json.loads(l)["heard"] for i in range(3) for l in open(f"{tmp}/o{i}")}
        info = {p: (rel, sig) for p, rel, sig in todo}
        for r in rows:
            rel, sig = info[r.pop("path")]
            new.append({"file": rel, "sig": sig, "heard": heard.get(r.pop("wav16", None), []), **r})
    allr = sorted(keep + new, key=lambda r: r["file"])
    seen = {}
    for r in allr:
        for k in ("same_as", "rights", "use", "traits"): r.pop(k, None)
        r["use"] = use_of(r["file"], r)
        for lab, rx in RIGHTS:
            if re.search(rx, "/" + r["file"], re.I): r["rights"] = lab; break
        if "error" in r: continue
        r["traits"] = traits(r)
        if r["use"] in ("music", "beat") and {a for a, _ in r["heard"][:3]} & {"singing", "rapping", "speech", "choir_singing"}: r["traits"].append("has vocals")
        m = re.search(r"[ _](\d{2,3})(?: ?bpm|(?= \[|\.\w+$| \())", r["file"], re.I) if r["use"] == "beat" and "bpm" in r else None
        if m: r["bpm"], r["bpm_from"] = float(m[1]), "name"
        elif "bpm" in r: r["bpm_from"] = "measured, may be half or double"
        stem = re.sub(r"\W+", "", os.path.splitext(os.path.basename(r["file"]))[0].lower())
        key = (stem, round(r["life"], 1), round(r["low"]), round(r["high"]))
        first = seen.get(r["md5"]) or seen.get(key)
        if first: r["same_as"] = first
        else: seen[r["md5"]] = seen[key] = r["file"]
    snd = [r for r in allr if "error" not in r]; no = [r for r in allr if "error" in r]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write(json.dumps({"version": VERSION, "root": ROOT_NAME})[:-1] + ',\n"no_sound": ' + json.dumps(no, ensure_ascii=False) + ',\n"sounds": [\n')
        f.write(",\n".join(json.dumps(r, ensure_ascii=False) for r in snd) + "\n]}\n")
    print(f"{len(snd)} sounds, {sum('same_as' in r for r in snd)} of them copies, {len(no)} files without usable sound -> {os.path.normpath(OUT)}")
    g = shutil.which("graphify")  # refresh the graphify map too
    if g and snd: subprocess.run([open(g).readline()[2:].strip(), "-I", os.path.join(HERE, "sound_map.py")], check=True)
    elif not g: print("graphify is not installed (optional): no sound map, the search still works")


if __name__ == "__main__":
    main()
