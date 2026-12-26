# Your sound library

**Your own sounds first.** Look elsewhere only when nothing here fits.

## Build the catalog

```bash
python3 scripts/catalog.py                                     # scans ~/Music
SOUND_LIBRARY="/Volumes/SSD/Sounds" python3 scripts/catalog.py  # or another folder
```

It only reads the folder: nothing is moved, renamed, deleted or uploaded. Run it again after adding files; only new or changed files are measured.
Each sound gets: length, peak time, shape (hit, builds up, fades down, swell, steady), loudness, energy per band, stereo width, and tempo and key for music.

**Your own folders.** Copy `library/local.example.json` to `library/local.json` and edit it. Git ignores that file.
- `private`: words in file names that must never be analysed or listed (voice notes, client recordings)
- `rules`: `[type, folder or file name]`, read before the general rules
- `rights`: `[note, folder or file name]`, printed with the search result
- `music_folders`: folders whose files get tempo, key and drop

## Search

```bash
python3 scripts/find_sound.py soft whoosh --max 1.5          # words + length
python3 scripts/find_sound.py --use riser --min 2 --max 4    # by type;  --use list  shows all types
python3 scripts/find_sound.py impact --phone                 # must be heard on a phone speaker
python3 scripts/find_sound.py --use beat --bpm 145           # tempo, half/double counted
```

## What to look for per job

| Job | Search |
|---|---|
| Soft move, slow push | soft whoosh, medium length |
| Fast ramp or whip | short, bright whoosh, `--phone` |
| Heavy pass-by | deep whoosh |
| Hit that works on a phone | impact with `--phone` |
| Weight under a hit | deep boom, layered: nearly silent on a phone alone |
| Build up before a drop | riser as long as the build |
| Into silence or slow motion | downer, wind down |
| Text and graphics | UI click, pop, typing, paper |
| Ambience | the real place: city, room, wind, water, crowd |

## Map (optional)

With graphify installed (`uv tool install graphifyy`), `catalog.py` also builds `sound map/`: which sounds fit a job, and which sound alike.
`fits_job` links are suggestions; `sounds_similar_to` links are measured.

## Limits

- The macOS recogniser is good on real sounds (rain, speech, typing, glass) and weak on designed sounds; there the file name decides the type.
- Measured tempo can be half or double. Check it on the beat before cutting. The drop time is a guess: look at the waveform.
- **Rights:** a note is printed when the file name shows a problem. No note does **not** mean free.
