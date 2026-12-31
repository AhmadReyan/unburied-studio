# Notes from the lab agent: the 2034 rows

Code: `blender/shots_lab.py` (24 sub-shots), `blender/build_lab.py`, `blender/build_vance.py`. Frame numbers are film frames, frame 0 = first picture. In a sub-shot, picture f = film frame - row start - at + 1.
Before the first render on a clean copy: `run_blender.py blender/shots_lab.py plates` (makes `lab_tex/plate_man.png` and `plate_aether.png`, used by s02b and s47).

| Sub-shot | At | Frames | s/frame | Light | Camera height, lens | Picture |
|---|---|---|---|---|---|---|
| s01 | 0 | 135 | **7.9** | alarm | 2.10 m, 46 to 51 mm | Hook A. He strides for the gap, the door hits on film frame 15, shoulder and forearms on the glass, two blows with the fist, one flat palm. CANCEL in the middle, AETHER large on the right, slightly soft |
| s02a | 0 | 112 | **6.2** | alarm | 2.3 m, 32 mm | Hook B from above its shoulder; its head turns to the panel |
| s02b | 112 | 112 | **3.8** | alarm, dark | eye, 70 mm | Its dark face; the man from the chest up, one palm raised, upright below the slit (portrait_film()) |
| s03a | 0 | 84 | **3.1** | alarm | 1.3 m, 48 mm | Signed order, then the covered red button |
| s03b | 84 | 51 | **3.7** | alarm | 1.3 m, 50 mm | Its hand comes to CANCEL |
| s04 | 0 | 102 | **7.7** | alarm, amber, dark | 2.10 m, 47 mm | Hook D. Press on 528, red light stops, he looks at the panel, his palm slides down. Last frame: AETHER, CANCELLED panel and the man |
| s24 | 0 | 105 | **4.0** | amber | 1.15 m, 40 mm | A human hand stops above the red button |
| s37a | 0 | 105 | 8.9 | day | 1.4 m, 32 mm | Hall, daylight shaft, AETHER in it, three people |
| s37b | 105 | 124 | **4.6** | day | 1.65 m, 42 mm | Visor lights for the first time, two people step back |
| s39 | 0 | 141 | **3.5** | day | 1.6 m, 50 mm | Side by side behind the glass; he laughs, it tilts its head |
| s45a | 0 | 90 | 7.6 | screen light | eye, 70 mm | He sees the numbers |
| s45b | 90 | 47 | 5.8 | amber | 1.2 m, 50 mm | The signature is written |
| s45c | 137 | 63 | 5.2 | amber | 1.25 m, 46 mm | Run through the corridor, the lamps go out behind him |
| s46a | 0 | 84 | **7.8** | alarm | as s01 | Hook A again, visor amber red. Late slam: he runs from the back while the door closes, door hit on 10812, blows 10830 and 10844 |
| s46b | 84 | 78 | 5.2 | amber | 1.72 m, 38 mm | From inside: breath on the glass, AETHER in front of him (it stands 0.6 m further left than in s46a so that both are seen) |
| s47 | 0 | 96 | 9.3 | amber | eye, 58 mm | His line, palm on the glass; its face stands beside his in the glass, the slit at the height of his eyes |
| s49 | 0 | 116 | **8.7** | alarm, amber, dark | 1.8 m, 45 mm | Takes over from s48: palm on palm, one side step, press on 11201, then silence |
| s54a | 0 | 128 | **7.4** | alarm | as s01 | Hook A, third time, visor cyan. Late slam: door hit on 12496, blows 12525 and 12543, the palm slides from 12567 |
| s54b | 128 | 68 | 6.4 | alarm | 1.15 m, 42 mm | The red button sharp, the chamber soft behind it |
| s55 | 0 | 116 | **5.5** | alarm | as s02a | Hook B; the hand stops in the air above CANCEL |
| s57a | 0 | 56 | 3.8 | alarm to morning | 1.4 m, 48 mm | SENT, bolts back, the door starts to slide |
| s57b | 56 | 50 | **6.9** | morning | 1.43 m, 40 mm | He walks out, AETHER holds its hand open |
| s57c | 106 | 37 | 6.9 | morning | 1.5 m, 31 mm | His hand rests on the red button |
| s58 | 0 | 196 | **5.3** | morning, growing | 3.5 to 5.5 m, 36 mm | From above: man, button, machine |

**Bold** = clean timing on 2026-12-29, card not shared: s01 to s04 the median of the final render, the nine others the second frame of a run. All nine are under 10 s, so nothing was taken out of the pictures. The other values are older and were taken on a shared card: too high.

s/frame: one 1080p frame at 12 samples, the second render of the shot, other Blender runs on the same card. Values over 10 were taken while the card was shared and say little.
Text areas, checked on 1080p stills (s46a s46b s47 s49 s54a s55: on the new 480x270 previews, first and last frame): the tag area (x 1540-1860, y 30-120) has no face, visor or hand, but in s46a and s54a the back of the head of AETHER covers part of it by the end of the push (decided: the tag goes top left there, x 80-480, y 30-120); in s24 blurred screen lines lie behind it, in s54b a wall. s37a top left is dark ceiling, free for 2034. s24 bottom left is dark desk; the lower edge of the button base reaches into the title area.
Events for sound: `review/events_lab.json`.
All pictures are our own Blender work. No outside models, pictures or textures.

Hook, final frames (596 frames, 1920x1080, 12 samples): clips s01 s02a s02b s03a s03b s04 are in remotion/public/aether/shots. motion_check.py on the PNGs: MOTION_OK, 0 duplicates, 0 flicker.
The card saved wrong pictures without a message, also when it was not shared: a grey veil on one frame, often followed by a frame with nearly everything missing (s01 2-3, s02b 2-3, s04 3-4, s03b 7), and slightly wrong light (s01 5, s02a 25). Such a frame often takes about half the usual time, not longer. All were rendered again. A right frame comes out pixel for pixel the same in two runs, so a second render decides.
`python blender/check_frames.py <sub-shot> [--expect 14,63] [--move]` finds them. It has to run before render_3d.py deletes the PNGs. Fast white movement (s03b 17-30) and lamps going out (s04 41-45) are flagged too; a second render clears them.
s02b: the picture of the man is lab_tex/plate_portrait.png, made by portrait_plate(). Anything the command line of shots_lab.py can reach counts as code of every shot: a change there makes all finished lab clips count as old.
