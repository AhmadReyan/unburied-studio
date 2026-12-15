# Sound cues - The 2,000-Year-Old Concrete That Heals Itself

<!-- v3 audio (2026-12-12). Everything below is synthesized by studio/scripts/synth_ep05_audio.py (no sample files);
     it writes audio/procedural_bed.wav and audio/master_openfilms.wav. The previous cue list and mix are kept as
     audio/master_openfilms_v2.wav, audio/procedural_bed_v2.wav and scripts/synth_ep05_audio_v2.bak.py.
     Frames are 30 fps. Gains are dBFS before the final -0.6 dB master trim: RMS for sustained layers, peak for
     one-shots. Sustained layers and music also take a smooth 3.5 dB duck under speech (about 80 ms ramps) and a
     -3 dB 1.45-3.6 kHz presence pocket. Voice speech RMS is -15.6 dBFS. -->

## Physical events and transitions

| frame | file/synth | gain_db | note |
|---|---|---|---|
| 0-1751 | synth_room_tone | -48.5 rms | room-tone floor under the whole file; the mix never reaches digital zero |
| 0-204 | synth_sea (seed 11) | -29.5 rms, -26 in the 6.3-6.7 s pause | waves on the opening seawall; fades out across the cut at 204 |
| 72 | synth_spray | -21 peak | spray burst in the 2.38-2.76 s pause |
| 191 | synth_spray | -22 peak | spray burst in the 6.35-6.69 s pause |
| 204-454 | synth_stone_room | -33 rms, -30 in the 11.3-11.7 s pause, -31 before the cut | Pantheon interior room tone, 0.8 s swell in from the cut |
| 204, 454, 632, 759, 962, 1062, 1283, 1396, 1594 | synth_whoosh (starts 9 frames before each cut) | -33.6 rms (voice -18 dB) | low whoosh rising into the cut + soft thud (58 Hz with 122 Hz body) on it. No cut sound at 87 or 353 (continuous camera moves in v3) |
| 823-962 | synth_steam | -35 rms under speech, -30 in the 27.5-27.8 s and 31.8-32.0 s pauses | steam hiss + lime crackle for "hot-mixed" (word at frame 847), enters in the pause before "Romans", out on the cut at 962 |
| 1061 | synth_stone_crack | -21 peak | crack opens on the cut to the crack shot, inside the 35.05-35.44 s pause |
| 1062-1239 | synth_water_trickle (stereo) | -31 rms, -28 in the 38.0-38.4 s pause, -29 before "sealing" | rainwater into the crack; stops when the crack seals |
| 1186-1279 | synth_growth_shimmer | -38 to -31 rms (peak in the 40.98-41.27 s pause) | crystal growth from the word "grows" (frame 1186) |
| 1186-1232 | synth_crystal_bell x8, every 6.5 frames, D5 up to D7 | -33 to -26.7 peak | climbing calcite chimes; the last two land in the pause before "sealing" |
| 1237 | synth_seal | -21 peak | seal thump (120/175 Hz) + small tick, one frame before the word "sealing" (frame 1238) so it sits in the pause |
| 1396-1594 | synth_underwater | -30.5 rms | muffled underwater rumble + small bubbles for the harbor shot |
| 1594-1751 | synth_sea (seed 19) | -27 rms at the cut, then -29.5 | the ending returns to the opening seawall; rings out with the final fade |
| 1596 | synth_spray | -21 peak | spray burst in the 53.18-53.52 s pause, right after the cut |

## Score automation (music bus)

| frame | file/synth | gain_db | note |
|---|---|---|---|
| 0-660 | pads Dm / F / Gm + bass pulse every 15 frames | -30.5 rms | quiet first act, dark (brightness 0.30) |
| 610-617 | music:drop (bus automation) | 0 to -10 (about -40 dBFS) | one designed drop: 250 ms fade ending at 20.58 s; music rests near -40 dBFS on the room tone. Set DROP_DB = -40 in the script for a drop to the bare room tone |
| 663-680 | synth_riser (noise sweep + reverse reverb of a Bb stab) | -26 rms at its top | riser from 22.10 s into the true "MIT" onset, 22.690 s = frame 680.7 (Whisper says 22.94 s, 7.5 frames late) |
| 681 | synth_sub_hit 45 Hz + 108/162 Hz body | -16 peak | sub hit on the "MIT" onset, about 300 ms |
| 681-684 | music fade-in | -10 to 0 | 120 ms bed fade-in after the hit, Bb chord |
| 780-1590 | music arc | -30 to -24 rms | +6 dB across 26-53 s, brightness opens 0.42 to 1.0; chords Bb, Gm (from "cracks", frame 1067), D (from "harbors", frame 1409) |
| 1208-1751 | synth_glass_layer 2.3-4.7 kHz | -39 to -34 rms | glass/crystal layer enters on the first "crystals" (40.26 s, frame 1208) and rises with the arc |
| 1283-1647 | arpeggio pluck every 7.2 frames | -29 to -24 (pre-levelling) | momentum from the lab-test beat to the breath before the last line |
| 1541-1594 | synth_riser (D stab) | -29 rms at its top | riser into the payoff cut at frame 1594 (53.13 s) |
| 1653-1669 | music dip | 0 to -5 | the 0.58 s breath before the last line is kept and the bed leans back with it |
| 1669 | synth_sub_hit 49 Hz + body | -19.5 peak | soft hit on "They built" (true onset 55.655 s), chord blooms to Dadd9 (+0.5 dB) |
| 1718 | synth_crystal_bell x4 (D5 A5 D6 F#6) + pad | -20 peak | final bell chord on "itself" (57.26 s) |
| 1722-1751 | final fade (everything except room tone) | 0 to -34 by 58.30 s | ring-out to about -49 dBFS at 58.3 s; ends on the room tone, never digital zero |
