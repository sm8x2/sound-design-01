---
name: sound-design-01
description: Sound design for short videos, reels, ads, cinematic films and talking heads - layered whooshes, impacts and risers placed on the exact frame, voice cleaning, music carved around the voice, ambience, panning and a final loudness check. Use when the user says "sound design 01" or asks to sound design a video, find a sound in their own library, turn a whoosh into an impact or riser, map the beats of a song, or check a mix before export. Written for Premiere Pro; the method works in any editor.
---

# Sound design 01

A repeatable way to sound design a video: **voice → sound effects → music → check**.

## Rules

1. **Measure, never copy numbers.** The values in the guide show the direction and size of a move. Choose the value for this video, then compare with and without.
2. **The user's own sounds first.** Look elsewhere only when nothing fits, and say which sound was missing.
3. **Ask before the voice chain**, every time. Measure the voice, say what it needs, wait for a yes.
4. **Never undo the user's edit.** Duplicate the sequence first; new sounds go on new named tracks.
5. **Claude cannot hear.** Everything comes from measurements and names, so offer 2–3 candidates for the important hits and let the user's ears decide.
6. **Confused → ask** one short question with a recommendation.

## Steps

| Step | Read / run |
|---|---|
| The full method: cue sheet, voice, S.H.A.P.E., music, checks | `references/sound-design-01.md` |
| Catalog and search the user's own sounds | `references/sound-library.md`, `scripts/catalog.py`, `scripts/find_sound.py` |
| Peak time of a sound; impact, riser, layers, pitch, speed, reverse | `scripts/sfx_shape.py` |
| Tempo, beats, kicks and drop of a song | `scripts/beats.py song.wav beats.json` |

Place every sound by its peak: **clip start = frame of the movement − peak time of the sound**.
