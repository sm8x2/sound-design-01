#!/usr/bin/env python3
"""Turn library/catalog.json into a graphify map: sound -> group -> use -> job in the edit, plus similar sounds and matching keys.
  "$(head -1 "$(which graphify)" | tr -d '#!')" -I sound_map.py
Optional. Writes sound map/graphify-out/ in this folder. No AI tokens, reads no audio. Never run `graphify update` there: run this again instead."""
import collections, json, math, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAT = HERE.parent / "library" / "catalog.json"
OUT = HERE.parent / "sound map" / "graphify-out"
MUSIC = os.path.expanduser(json.load(open(CAT))["root"])
JOBS = {  # which uses fit which moment: a suggestion based on sound-design-01.md, so these links are INFERRED
    "Hide a cut or follow a fast move": ["whoosh", "cloth", "fire"],
    "Hit on the drop or a big reveal": ["impact / slam", "boom", "explosion", "braam", "drop / bass", "glass", "thunder / rain"],
    "Build up before the drop": ["riser", "clock / ticking", "heartbeat", "reverse / DJ fx"],
    "Fall into silence or slow motion": ["downer / wind-down", "heartbeat", "breath / human"],
    "Text, captions and graphics": ["UI click / pop", "notification / ding", "typing", "paper", "data / counter"],
    "Photo or freeze frame": ["camera", "film burn"],
    "Glitch, tech and data look": ["glitch", "data / counter", "sci-fi", "electric", "radio / static", "mechanical"],
    "Ambience of a real place": ["ambience: city", "ambience: room", "ambience: crowd / sport", "wind", "water", "thunder / rain", "forest / birds", "train"],
    "Tension and fear": ["tension / horror", "heartbeat", "scream / laugh", "braam", "pulse", "clock / ticking"],
    "Cars and sport": ["car engine", "ambience: crowd / sport", "sport"],
    "Win, money or reward": ["game / reward", "notification / ding", "ambience: crowd / sport"],
    "Fight and action": ["sword / blade", "gun", "explosion", "fire", "electric", "impact / slam"],
    "Comedy or meme": ["meme / voice clip", "voice line", "scream / laugh", "game / reward"],
    "Music bed": ["beat", "music"],
    "Transition overlay (picture)": ["transition video"],
}


def slug(s): return re.sub(r"\W+", "_", s.casefold()).strip("_")


def clean(f):
    n = os.path.splitext(os.path.basename(f))[0]
    n = re.sub(r"[\[(][^\])]*\.(?:com|net|pro|cc|io)\s*[\])]|\s+", " ", n).strip(" -_")
    return n[:70]


def extraction():
    S = [r for r in json.load(open(CAT))["sounds"] if "same_as" not in r]
    N, E = {}, []
    src = lambda r: os.path.join(MUSIC, r["file"])

    def node(i, label, f=str(CAT), typ="concept", **k):
        N.setdefault(i, dict(id=i, label=label, file_type=typ, source_file=f, source_location=None, **k)); return i

    def edge(a, b, rel, f=str(CAT), score=1.0, conf="EXTRACTED"):
        E.append(dict(source=a, target=b, relation=rel, confidence=conf, confidence_score=score, source_file=f, source_location=None, weight=score))

    for job, uses in JOBS.items():
        j = node("job_" + slug(job), "JOB: " + job)
        for u in uses: edge(node("use_" + slug(u), "TYPE: " + u), j, "fits_job", score=.85, conf="INFERRED")
    ids = {}
    voices = collections.Counter()
    for r in S:
        f, use = src(r), r["use"]; u = node("use_" + slug(use), "TYPE: " + use)
        if use.startswith("voice line"):  # one node per folder, hundreds of single lines would hide everything else
            voices[os.path.basename(os.path.dirname(r["file"]))] += 1; continue
        ids[r["file"]] = i = node(f"s_{slug(clean(f))}_{r['md5'][:6]}", clean(f), f, "document", seconds=r["life"], shape=r["shape"], traits=", ".join(r["traits"]))
        tone, size = r["traits"][:2]
        g = node(f"group_{slug(use)}_{tone}_{slug(size)}", f"{use}: {tone}, {size}")
        edge(i, g, "belongs_to", f); edge(g, u, "kind_of")
        pack = os.path.dirname(r["file"]) or "(top folder)"
        if not pack.startswith("Music/Media"): edge(i, node("pack_" + slug(pack), "FOLDER: " + pack), "stored_in", f)
        if "rights" in r: edge(i, node("rights_" + slug(r["rights"]), "RIGHTS: " + r["rights"]), "has_rights_note", f)
        if r.get("key") and use in ("beat", "music"):  # measured, so never certain
            k = r["key"].rstrip("m"); c = r["key_conf"]
            edge(i, node("key_" + slug(k).replace("#", "") + ("_sharp" if "#" in k else ""), "KEY: " + k.replace("#", " sharp")), "in_key", f, *((.75, "INFERRED") if c >= .65 else (.65, "INFERRED") if c >= .5 else (.3, "AMBIGUOUS")))
        if "bpm" in r and use in ("beat", "music"):
            lo = int(r["bpm"] // 10 * 10); sure = r["bpm_from"] == "name"
            edge(i, node(f"bpm_{lo}", f"TEMPO: {lo}-{lo + 9} BPM"), "has_tempo", f, 1.0 if sure else .65, "EXTRACTED" if sure else "INFERRED")
    for s, n in voices.items(): edge(node("voice_" + slug(s), f"Voices: {s} ({n} lines)"), "use_" + slug("voice line"), "kind_of")
    for a, b, d in similar([r for r in S if r["file"] in ids]):
        edge(ids[a["file"]], ids[b["file"]], "sounds_similar_to", src(a), .95 if d < .5 else .85 if d < 1 else .75, "INFERRED")
    seen, uniq = set(), []
    for e in E:
        k = (*sorted((e["source"], e["target"])),)
        if k not in seen: seen.add(k); uniq.append(e)
    return {"nodes": list(N.values()), "edges": uniq, "hyperedges": [], "input_tokens": 0, "output_tokens": 0}


def vectors(S):
    raw = [[math.log(r["life"] + .05) * 1.5, r["peak"] / (r["dur"] + .01), math.log(r["attack"] + .02), math.log(r["decay"] + .02), max(r["low"], -40), max(r["mid"], -40), max(r["high"], -50),
            math.log(max(r["centre"], 20)), max(min(r["width"], 5), -45) * .5, math.log(r["hits"] + 1)] for r in S]
    cols = list(zip(*raw)); mu = [sum(c) / len(c) for c in cols]; sd = [(sum((x - m) ** 2 for x in c) / len(c)) ** .5 or 1 for c, m in zip(cols, mu)]
    return [[(x - m) / s for x, m, s in zip(v, mu, sd)] for v in raw]


def similar(S, k=3, limit=1.6, same_use=True):
    V = vectors(S)
    for i, a in enumerate(S):
        c = sorted((math.dist(V[i], V[j]), j) for j, b in enumerate(S) if j != i and (not same_use or a["use"] == b["use"]))[:k]
        yield from ((a, S[j], d) for d, j in c if d < limit)


def main():
    from graphify.analyze import god_nodes, suggest_questions, surprising_connections
    from graphify.build import build_from_json
    from graphify.cluster import cluster, score_all
    from graphify.diagnostics import diagnose_extraction
    from graphify.export import to_json
    from graphify.report import generate
    x = extraction(); OUT.mkdir(parents=True, exist_ok=True)
    d = diagnose_extraction(x, directed=False, root=MUSIC)
    print("health:", {k: d.get(k) for k in ("dangling_endpoint_edges", "missing_endpoint_edges", "self_loop_edges", "undirected_same_endpoint_collapsed_edges")})
    G = build_from_json(x, root=MUSIC, dedup=False)  # dedup would merge different sounds that share a name, like "Whoosh 1"
    assert G.number_of_nodes() == len(x["nodes"]), (G.number_of_nodes(), len(x["nodes"]))
    com = cluster(G); coh = score_all(G, com); lab = {}
    for c, m in com.items():
        t = collections.Counter(G.nodes[n]["label"].split(":")[0] if n.startswith("group_") else None for n in m); t.pop(None, None)
        name = " + ".join(u for u, _ in t.most_common(2)) or G.nodes[max(m, key=G.degree)]["label"]
        if name in lab.values():  # several families of the same type: name this one after its biggest group
            g = [n for n in m if n.startswith("group_")]
            name = G.nodes[max(g, key=G.degree)]["label"] if g else name
        lab[c] = name if name not in lab.values() else f"{name} ({c})"
    if not to_json(G, com, str(OUT / "graph.json"), force=True, community_labels=lab): raise SystemExit("graphify refused to write the map")
    det = {"files": {"document": sorted({n["source_file"] for n in x["nodes"]})}, "total_files": len({n["source_file"] for n in x["nodes"]}), "total_words": 0, "skipped_sensitive": []}
    (OUT / "GRAPH_REPORT.md").write_text(generate(G, com, coh, lab, god_nodes(G), surprising_connections(G, com), det, {"input": 0, "output": 0}, MUSIC, suggested_questions=suggest_questions(G, com, lab)))
    (OUT / ".graphify_labels.json").write_text(json.dumps({str(k): v for k, v in lab.items()}, ensure_ascii=False)); (OUT / ".graphify_python").write_text(sys.executable)
    subprocess.run(["graphify", "export", "html"], cwd=OUT.parent, check=True)
    print(f"{G.number_of_nodes()} nodes, {G.number_of_edges()} links, {len(com)} groups -> {OUT}")


if __name__ == "__main__":
    main()
