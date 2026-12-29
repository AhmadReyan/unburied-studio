# Notes of the night agent: s01 s02 s04 s33 s37 s38 s41 s42 s44 s53 s57

File: `blender/shots_night.py` (30 sub-shots), models `blender/build_cavalry.py`. s/frame = 1080p, 12 samples, the faster of two frames of the last run; another Blender was usually working. FILM frame = row start + place of the sub-shot in its row + frame - 1, so the first frame of the film is 0.

| Sub-shot | Film frames | Length | s/frame | Picture | Light | Camera height | Lens |
|---|---|---|---|---|---|---|---|
| s01a | 0-89 | 90 | 3.5 | black forest edge; one torch lights, then the whole line | dark, torches | 1.75 m | 30 |
| s01b | 90-229 | 140 | 3.5 | up over the riders: hundreds of torches, thousands of tents | torches, tent lamps | 4 to 18 m | 30 |
| s02a | 230-392 | 163 | 3.3 | high over the sleeping camp, red tents at its heart | tent lamps | 36 to 25 m | 34 |
| s02b | 393-538 | 146 | 2.9 | between the rows, three men at a small fire | one fire | 1.6 m | 32 |
| s02c | 539-612 | 74 | 2.8 | riders waiting in profile | torches from behind | 1.7 m | 42 |
| s02d | 613-692 | 80 | 4.5 | the sultan's red tents, guards still | red cloth lit from inside, dim | 2 m | 34 |
| s04a | 933-1026 | 94 | 5.3 | rider's eye, into the first tents | torches ahead | 2.5 m | 27 |
| s04b | 1027-1122 | 96 | 4.6 | a tent sinks while riders cross | tent lamps, one goes out | 1.4 m | 30 |
| s04c | 1123-1273 | 151 | 5.7 | deeper between the tents, canvas falls over the lens, black | warm lamps, smoke, then black | 2.3 m | 26 |
| s33a | 9201-9309 | 109 | 3.7 | Ottoman troop at a walk, hills ahead | low evening sun | 1.8 m | 42 |
| s33b | 9310-9445 | 136 | 3.5 | close behind Radu, face never seen | low evening sun | 2.35 m | 38 |
| s37a | 10534-10655 | 122 | 2.3 | sleepers; light rises through the cloth, shadows of riders | one lamp outside the cloth | 1.35 m | 27 |
| s37b | 10656-10774 | 119 | 2.2 | three frozen men, great shadows of riders | one lamp outside the cloth | 1.05 m | 29 |
| s37c | 10775-10872 | 98 | 4.6 | herald with a torch runs towards us, men stand still | tent lamps, torch | 1.5 m | 32 |
| s37d | 10873-10971 | 99 | 2.8 | one man's hand holds another man still | one lamp outside the cloth | 1.05 m | 42 |
| s38a | 10972-11043 | 72 | 2.7 | in a narrow lane, riders burst past the lens | torches, lit smoke | 0.95 m | 27 |
| s38b | 11044-11166 | 123 | 2.7 | side track, riders dark against glowing canvas with fighting shadows | glowing cloth, riders dark | 1.25 m | 34 |
| s38c | 11167-11244 | 78 | 3.0 | over the riders' shoulders the great tent grows | pale tent, orange smoke | 2.2 m | 54 to 71 |
| s38d | 11245-11398 | 154 | 2.9 | riders wheel and rear before the shields; a torch goes to the door | pale tent, smoke thins to clear sky | 1.35 m | 50 to 60 |
| s41a | 11758-11823 | 66 | 4.7 | riders wheel, dark against the low moon | moon, tent lamps | 1.3 m | 50 |
| s41b | 11824-11945 | 122 | 5.3 | the wall of household guard, riders sweep past | moon, posts, torches | 1.7 m | 52 |
| s41c | 11946-12033 | 88 | 3.2 | along the front rank; shields come up and lock in a wave | posts from the left | 1.55 m | 48 |
| s42a | 12034-12133 | 100 | 4.0 | from the third rank into smoke | brown smoke, rim light | 1.66 m | 36 |
| s42b | 12134-12251 | 118 | 5.9 | their own men run at us with raised hands | brown smoke | 1.6 m | 40 |
| s42c | 12252-12375 | 124 | 4.7 | the line closes | brown smoke | 1.6 m | 42 |
| s44a | 12504-12637 | 134 | 3.1 | last tents, one sentry, dark wood | cold night, mist | 3 m | 30 |
| s44b | 12638-12741 | 104 | 3.9 | along the edge of the wood | cold night, mist | 9.6 m, on the slope | 45 |
| s44c | 12742-12927 | 186 | 2.8 | straight at the trees, slowly closer | cold night, mist | 8.5 to 9.2 m, on the slope | 38 |
| s53 | 15468-15695 | 228 | 1.3 | sultan small on horseback before the fog | fog, no lamp | 2.6 m | 34 |
| s57 | 16697-16821 | 125 | 3.8 | the dust sinks, one troop still stands | low evening sun | 1.9 m | 38 |

Total: about 3.5 hours for 3539 frames.

## Free areas for words (x, y, w, h in 1920x1080)
| Row | Area | Frames | State |
|---|---|---|---|
| s01 | 90, 70, 810, 120 | row 17-150 | black sky with stars, then night sky above the camp. OK. The cut a to b is at row 90 |
| s44 | 90, 70, 810, 120 | row 8-170 | night sky until row 133; after the cut to s44b (row 134-170) dark leaves reach into the lower half of the area. Calm and dark, readable |
| s53 | 96, 190, 904, 690 | whole row 0-227 (film 15468-15695) | quote area: pale fog, thin grey stakes behind the words, grass below y 640. The sultan and his two men stay right of x 1050. The picture is light: it needs your dark fade |
| s57 | 80, 780, 920, 230 | row 0-124 | brown grass and road, calm. The troop stays right of x 1000 |

No "tag right" is needed.

## Physical events for sound (FILM frames)
Read from previews of every second frame: plus or minus 2 frames. Shadows in s37: plus or minus 5.

| Film frame | Row | Event |
|---|---|---|
| 6-8 | s01a | the first torch lights (soft puff, no crackle) |
| 30-60 | s01a | torches light one after another down the line |
| 90-229 | s01b | hundreds of horses run out of the wood |
| 393-538 | s02b | small fire; keep it silent |
| 539-612 | s02c | horses stand and wait, bits and breath |
| 933-1026 | s04a | full gallop, we are in it |
| 1067, 1089, 1109, 1121 | s04b | a horse crosses close in front |
| 1066-1101 | s04b | the tent sinks; its cloth lies flat at 1101 |
| 1123-1250 | s04c | gallop between the tents, men scatter |
| 1250-1260 | s04c | canvas falls over the lens; black from 1261 to 1273 |
| 9201-9445 | s33 | horses at a walk |
| 10573-10611 | s37a | light rises on the cloth |
| 10604, 10624, 10638, 10654 | s37a | a rider's shadow crosses the middle of the cloth |
| 10670, 10686, 10704, 10720, 10736, 10752 | s37b | the same |
| 10775-10872 | s37c | herald runs towards us, nearest at 10872 |
| 10902-10914 | s37d | a hand closes on a shoulder |
| 10909, 10929, 10945, 10961 | s37d | shadows of riders |
| 10988-11000, 11028-11043 | s38a | horses burst past the lens on the right |
| 11044-11166 | s38b | gallop from left to right, never stops |
| 11167-11244 | s38c | gallop towards the great tent |
| 11245-11287 | s38d | five guards walk aside from the door, in armour and soft boots |
| 11280-11305 | s38d | the torch rider wheels |
| 11315-11337 | s38d | a horse rears, top at about 11323 |
| 11329-11337 | s38d | the torch rider leaves close on the right |
| 11245-11398 | s38d | a man on foot walks to the door with a torch; it is steady at the end. s39 cuts in at 11399 |
| 11770-11823 | s41a | riders sweep past and turn; one crosses the moon at 11800 |
| 11834-11945 | s41b | riders sweep past the wall and turn |
| 11963-12010 | s41c | shields come up and lock in a wave, near men first, far men last: many soft wooden knocks, no metal clash |
| 12134-12251 | s42b | men run towards us, nearest at 12242 |
| 12333, 12336, 12366 | s42c | a guard steps into the gap and stands, three times |
| 12504-12927 | s44 | no event at all |
| 15468-15695 | s53 | no event at all |
| 16697-16821 | s57 | dust sinks, no event |

## Joins with other agents
- s38d to s39: great tent A, torch raised at the right side of the picture, smoke and glow gone by the last frames, clear dark blue sky, shadows on the cloth.
- `build_cavalry.py`: the banner has no writing any more, so every agent's o_banner rider is plain red with a gold edge.
- The empty seat is first seen in s39. In s38c and s38d the seat, cushions and lamp are not in the scene at all (no `K.furnish`), and five guards stand in the doorway. In s38d they walk to the left (row 273-315) and stay in front of the opening. Only the warm cloth shows. `door_lamp()` is gone. The door cloth is open in all three shots.
- s38d last frame against s39_0001.png (two stills side by side): tent, torch on the right, shadows and dark clear sky match. Different: s38d has the guards at the left and a horse's head at the right, s39 has neither; the flame in s39 is redder and more see-through.

## The black frames in s37 (found and fixed)
- s37b frames 13 and 83 and s37a frame 97 were in the scene, not a graphics fault. When the lamp outside the cloth crossed x = 0, its turn was written as +180 and then -180 degrees; motion blur swung it all the way round for one frame. `inside()` now writes each turn next to the one before.
- Checked over EVERY frame of s37a, s37b and s37d, 480x270 with motion blur (340 frames): no one-frame drop in s37a and s37b. s37d frame 90 (film 10962) is about 10 % darker than its neighbours, because a horse's shadow fills the picture; the detector may report it.
- Brightness per frame was also read in all other previews (every second frame only): no unexplained drop. What it lists is meant: torches lighting in s01a, a dark rider close to the lens in s04b (frame 63), the canvas and the black in s04c.
- The missing shadows on the cloth: Eevee's translucent cloth lost them. The cloth is now lit as if it faced the lamp.

## Checks and weak points
- Every sub-shot has a preview of every second frame in `out/low/`. They were looked at as strips of still frames and by frame differences, not as running video. Foot sliding was not measured.
- Previews of all shots with the camp in them were rendered again after the firelight fix (s01, s02, s04, s38, s41, s42a, s42b, s44), and s37a, s37b, s37d after the edge fix. s33, s37c, s42c, s53 and s57 keep their earlier previews.
- s37 shadow edges: larger lamp (.15 m) and full shadow maps. Eight frames in a row at 1080p of s37a (88-95) and s37b (60-67): edges soft, no stair steps, no crawling seen. s37d: one pair at 1080p. The edges keep a fine grain when enlarged.
- s38d: the five guards walk from the first frame. They change from walking to standing at frames 40-43 (a jump of pose), while the dark rider passes in front of them. In the strip nothing of it shows.
- No VK_ERROR_DEVICE_LOST in any log.
- Riders pass the lens at 1.7 m in s38a and 2.4 m in s04a. The time spent under 4 m was not measured again after the last staging.
- 1080p: one or two frames per sub-shot were rendered for the timing; I looked closely at s37d, s38a-d, s41b, s42c, s53 and s57. The others were judged at still size.
- s42c: one guard passes 2 m from the lens in profile, his face in shadow, for about half a second.
- s41c: the shield wave takes frames 18 to 65; after that the men are nearly still for the last 23 frames, only the camera moves.
- s41: about half the picture is sky, because the moon hangs there.
- s02c and s33a are calm to the edge of still.
- s38c: about a third of the first frames is sky filled with lit smoke.
- Vlad is in two shots, both with the plain model of `build_cavalry.py`, not with the head of `build_cast.py`: s02c (a dark profile on a horse, about 9 m away) and s41a (a black shape against the tents). Neither shows a readable face, so the new head does not reach them. If his face should be seen in s02c, that needs a new staging.
