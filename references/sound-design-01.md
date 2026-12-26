# Sound design 01

Learned from Gavin Herman, "How To Sound Design ANY Video In 15 Minutes" (youtu.be/9jBic4IDfxA), then tested and extended.
"Seen" below means a setting shown in that tutorial.

## When it is on

- When the user says **"sound design 01"** or asks for sound design. Then the effects below are allowed in Premiere.
- For any other edit, keep it simple: music + SFX, clip volume only, no audio effects.
- **Never copy the tutorial's numbers.** Use the right adjustment for the video being edited. The numbers here show the direction and size of a move. Measure this video, choose the value, then check it by comparing with and without.
- **Voice chain: ask every time**, even when sound design 01 is on. Measure the voice, say what it needs, wait for a yes.
- **Confused about anything → ask the user** (list at the end). Do not guess.

## Before touching anything

1. Duplicate the sequence (`backup before sound`), read the timeline again, lock the user's tracks. New sounds go on new named tracks.
2. Watch the edit once and write three lines: what the viewer should **feel**, where the 2–4 biggest moments are, where it should be **quiet**.
3. List every visible movement and hit with its frame (whip, shake, ramp peak, contact, light on). That is the cue sheet.
4. Pick what this video needs. Not every technique belongs in every video:

| Video | Use most | Go easy on |
|---|---|---|
| Speed-ramp reel | layered whooshes on the ramps, pan following the movement, riser → impact on the drop | ambience, long reverb |
| Cinematic / storytelling | ambience of the place, contrast loud ↔ quiet, suck-back into silence, reverb ending | whoosh on every cut |
| Talking head | clean voice (ask), music carved around the voice, small sounds on graphics | big impacts under words |
| Skit | ambience + sounds that exist in the scene, one strong effect per joke or scare | constant music effects |

## Pass 1 · Voice (ask first)

Order: noise reduction → EQ → compression → de-esser → limiter.

| Step | Seen in the tutorial | How to choose it for this voice |
|---|---|---|
| DeNoise | amount 15 % | Lowest amount where the room noise stops bothering. Watery or metallic voice = too much |
| Gate (Dynamics ▸ AutoGate) | −40 dB, attack 1, release 100, hold 1 ms | Measure the noise in the pauses and the quietest word ending; threshold goes between them. If they are close: no gate |
| EQ, both ends | full cut ≤ 63 Hz, −17 at 80, −7 at 100, flat to 10 k, −3 at 12.5 k, −16 at 16 k | Raise the low cut until the voice gets thin, then step back. Higher voices accept a higher cut |
| EQ, tone (Parametric, preset Vocal Enhancer) | preset: low cut 80 Hz, +6 at 110, −3 at 291, +13.9 at 17 k → dialled back to 56 Hz, +4.6, −3, +6.6 | Always dial the preset back. Boomy → less at 110. Boxy → a little more cut near 300. Noisy air → no high boost |
| Compressor | threshold −19 dB, ratio 2:1, attack 0.1, release 10 ms, make-up +4 dB | Threshold at the level of the **quiet** words (−20/−21 in the video). Keep 2:1. Make-up = what was lost |
| DeEsser | multiband, −30 dB, centre 5000 Hz, width 3000 Hz | Find where this voice hisses (usually 5–8 kHz). A lisp = too much |
| Limiter | Hard Limiter on the Mix, −3 dB, look-ahead 7, release 100 ms | Ceiling: **True Peak −1.5 dB**, so the export stays ≤ −1 dBTP. It catches peaks; it is not a volume knob |

The tutorial names five steps, but on its track the compressor sits in the same Dynamics effect as the gate, before the EQs. Both orders work.
Compare before/after **at the same loudness**, otherwise louder always seems better. Keep the original voice clip, muted, on its own track.

## Pass 2 · Sound effects = S.H.A.P.E.

**S – Source.** Search by feeling + object ("aggressive impact", "soft whoosh"). **The user's own library first**, with `scripts/find_sound.py`
(see `sound-library.md`). Online libraries only when nothing there fits, and say so. Copy what is used into the project's folder.

**H – Hone.** Change the sound until it fits the moment.
- **Pitch** down = bigger, heavier, darker. Up = smaller, sharper. (Tutorial: about one octave down, −12 semitones.)
- **Speed** slower = deeper **and** longer. Faster = brighter **and** shorter. Good for fitting a whoosh to the length of a movement.
- **High-pass** removes lows: thin, far, leaves room for the sub. **Low-pass** removes highs: muffled, underwater, behind a door.
- **One whoosh = three sounds**: the whoosh; cut at its peak = an **impact**; that impact reversed = a **riser**. They match because they are the same sound.

**A – Amplify = layer by frequency, not by volume.** Low 20–250 Hz (weight) · mid 250 Hz–2 kHz (body) · high 2–20 kHz (air, detail).
- A sound that fills one band is thin. Add the missing bands: the same sound pitched down and up, or different sounds.
- **Pitching alone is not enough** (measured on a real library): a windy whoosh one octave up still has most of its energy under 250 Hz.
  Filter each copy to its band. `sfx_shape.py layers` does it.
- Two layers in the same band only add mud and peaks. Phones play almost nothing under 350 Hz: the hit must also work in mid/high.

**P – Place by the peak.** Find the frame where the movement is strongest, find the peak of the sound, put one on the other.
- Clip start = frame of the movement − peak time of the sound. Risers **end** on the hit.
- Each layer has its **own** peak (they moved by up to 6 frames in the test): align every layer by its own peak.

**E – Environment.** Give the place the sounds it would really have, even when their source is not visible.
- Nature: birds, wind in the trees, water. City: traffic, distant voices, a low drone. 2–4 layers with long fades in and out.
- Very low, under the dialogue and the main SFX. Test: nobody notices it, but muting it makes the shot feel empty.
- Under a voice, also remove the voice range from the ambience. (In the tutorial: a DeEsser used as a wide band cut, centre 3800 Hz, width 7450 Hz.)

## Pass 3 · Music

1. **Feeling first, then search.** Write the feeling in one word and search that. Nostalgic → ambient synth pads. Educational or documentary → marimba,
   pizzicato strings (neutral, away from the voice range). If the track fights the story, change the track.
2. **Carve the voice out of the music**, on top of lowering it. Seen: Parametric EQ −8 at 186 Hz, −14 at 786 Hz, −8 at 3.3 kHz, Q 2.
   Those are deep demo cuts: start at −3 to −6 dB and stop as soon as every word is clear (voice ≥ 12 dB over the rest in 300–4000 Hz).
   No voice in the video → no carving.
3. **Join two songs**: take the last big beat of song A, reverse it, let it **end** exactly where song B starts, short volume fade between A and B.
4. **Length**: Premiere's Remix is the quick way. A cut on the bar by hand is cleaner. Never change a music cut the user made.
5. **Ending with an echo**: Studio Reverb on the last beat only. Seen: room 70, decay 7.8–9.4 s, dry 75 %, wet up to 97 %. Shorter decay for a reel.
   The tail needs empty time after the beat, or it is cut off.
6. **Several songs → one submix**: one volume and one EQ for all of them.

**Extra moves**
- **In and out of a song**: layer risers, swells or suck-backs into the start; the same sounds reversed lead out into silence. Strong before a quiet moment.
- **Finish a song**: an impact on the final beat, with reverb.
- **Pan with the picture**: the sound travels the way the subject travels (Panner ▸ Balance, −100 = left, 0, +100 = right).
  The tutorial goes full −100 → +100. For reels start around ±60 so nobody with one earbud or a phone speaker loses it, and check in mono.

## Doing it in Premiere from Claude

| Need | How |
|---|---|
| Effect on a clip | Premiere MCP: `apply_audio_effect` → `get_effect_properties` → `set_effect_property`. **Not tried yet on these audio effects**: test one clip first, read the value back, export and measure |
| Effect on a track or the Mix, submix | No API. Audio Track Mixer by hand |
| Reverse, speed, impact/riser, band layers | Not possible by script → `scripts/sfx_shape.py` makes a new WAV, then import it. The source file is never changed |
| Reverb tail without nesting | Make a WAV of the last beat + silence (`ffmpeg … -af apad=pad_dur=6`), place it, put Studio Reverb on that clip |
| Pan, still | `set_clip_pan` |
| Pan, moving | `add_keyframe` on Panner ▸ Balance (not tried yet, read it back) |
| Fades | `add_audio_keyframes` |

If a parameter refuses to be set by script: tell the user the value to set in the effect window. Never say it is on without checking.

## Check before showing it

- [ ] Every big sound peaks on its frame (±1), checked on the export
- [ ] Each effect compared with and without, at the same loudness. No clear gain → remove it
- [ ] Words clear everywhere; at least one really quiet moment; not a sound on every cut (fast flash-cut bursts are the exception)
- [ ] Works on a phone speaker (350 Hz–9 kHz) and in mono
- [ ] ≈ −14 LUFS, ≤ −1 dBTP, real stereo
- [ ] Tell the user, in a short list: which effects, on which clips, with which values and why, so they can change them

## Ask the user when

- a voice is in the video (always, before the voice chain)
- the feeling is not clear from the edit, or two music directions both make sense
- a sound is missing from their library, or music has no clear licence
- a technique would touch a clip, level or music cut that they made
