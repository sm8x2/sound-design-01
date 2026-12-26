# Sound design 01

A Claude Code skill for sound designing videos: reels, ads, cinematic films and talking heads. It holds the method, plus small tools that find, measure and reshape sounds.

## What it does

- **Finds sounds in your own library** by word, type, length, tempo, or "must work on a phone speaker".
- **Turns one whoosh into three sounds**: the whoosh, a matching impact and a matching riser.
- **Layers a sound by frequency** (low, mid, high) so it feels big without only being louder.
- **Places sounds on the exact frame** by giving the peak time of every sound.
- **Maps a song**: tempo, beats, kicks and the drop.
- **Guides the mix**: voice cleaning, music carved around the voice, ambience, panning, final loudness.

## Install

Needs macOS, Python 3 and [ffmpeg](https://ffmpeg.org). The catalog also needs Apple's command line tools (`xcode-select --install`), because it uses the sound recogniser built into macOS.

Put this folder in your Claude skills folder as `~/.claude/skills/sound-design-01`, then:

```bash
cd ~/.claude/skills/sound-design-01
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

In Claude Code, say **"sound design 01"** to start it.

## Use the tools directly

```bash
cd ~/.claude/skills/sound-design-01/scripts
PY=../.venv/bin/python

$PY catalog.py                              # scan ~/Music once (only reads it)
$PY find_sound.py soft whoosh --max 1.5     # search
$PY find_sound.py --use riser --min 2       # by type; --use list shows all types

$PY sfx_shape.py peak whoosh.wav            # where the hit is, which bands it fills
$PY sfx_shape.py split whoosh.wav out/      # impact + riser from one whoosh
$PY sfx_shape.py layers whoosh.wav out/     # low and high layers
$PY beats.py song.wav beats.json            # tempo, beats, kicks, drop
```

## Folders

| Path | What it is |
|---|---|
| `SKILL.md` | What Claude reads first |
| `references/sound-design-01.md` | The full method |
| `references/sound-library.md` | How to catalog and search your sounds |
| `scripts/` | The tools |
| `library/` | Your catalog and folder rules. Both stay on your computer: git ignores them |

No sounds are included. Check the licence of every sound and song before client work.

## Credit

The method builds on Gavin Herman's video "How To Sound Design ANY Video In 15 Minutes" (youtu.be/9jBic4IDfxA), with its own measurements, rules and tools added.
