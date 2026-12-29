# Notes from the court agent (s05 s07 s08 s11 s12 s16 s17 s22 s65 s67)

Files: `blender/build_court.py` (sets), `blender/shots_court.py` (shots). Film frame = row start + sub-shot start + local frame - 1. Seconds per frame: 1080p, 12 samples, second render of the same frame, with another agent on the same GPU.

## Sub-shots
| Sub-shot | Row frames | Film frames | s/frame | Light | Camera height | Lens |
|---|---|---|---|---|---|---|
| s05a | 0-70 | 1274-1344 | 4.0 | blade of low sun in a dark court | 2.5 m, looking down | 33 |
| s05b | 71-185 | 1345-1459 | 4.5 | dusk court, sun through the gate | 1.2 m, looking up | 25 |
| s07a | 0-95 | 1971-2066 | 2.7 | warm sun on the outside wall, hazy court behind | 1.0 m | 32 |
| s07b | 96-246 | 2067-2217 | 2.2 | against the light, black shapes in haze | 0.9 m | 74 |
| s07c | 247-399 | 2218-2370 | 2.7 | the strip closes to dark | 1.3 m | 28 |
| s08a | 0-132 | 2371-2503 | 2.6 | amber through the screen | 1.0 m | 27 |
| s08b | 133-222 | 2504-2593 | 2.2 | against the bright screen | 1.0 m | 38 |
| s08c | 223-326 | 2594-2697 | 3.4 | star pattern on the floor | 2.4 m, looking down | 32 |
| s11a | 0-69 | 3415-3484 | 2.4 | one cold shaft | 1.75 m | 29 |
| s11b | 70-149 | 3485-3564 | 4.0 | one cold shaft | 1.7 m | 33 |
| s11c | 150-207 | 3565-3622 | 3.6 | one cold shaft | 1.7 m | 42 |
| s12a | 0-133 | 3623-3756 | 3.9 | cool room, bright garden | 1.8 m | 30 |
| s12b | 134-202 | 3757-3825 | 4.1 | full daylight | 1.65 m | 48 |
| s12c | 203-304 | 3826-3927 | 4.3 | dim room | 0.6 m | 27 |
| s16a | 0-160 | 4842-5002 | 2.2 | low sun on ice | 1.6 m | 44 |
| s16b | 161-290 | 5003-5132 | 2.5 | dusk, side light | 2.8 m | 46 |
| s16c | 291-367 | 5133-5209 | 2.1 | dusk, side light | 1.2 m | 62 |
| s17a | 0-77 | 5210-5287 | 3.5 | dusk, sun on ice | 9.5 m | 38 |
| s17b | 78-190 | 5288-5400 | 4.5 | blue night, torches | 2.4 m | 34 |
| s17c | 191-290 | 5401-5500 | 5.5 | orange light from the fire side | 1.7 m | 34 |
| s17d | 291-396 | 5501-5606 | 3.0 to 7.8 | moving orange light from the left, blue night | 2.2 m | 29 |
| s17e | 397-521 | 5607-5731 | 3.4 | dusk | 1.1 m | 42 |
| s22a | 0-103 | 6503-6606 | 4.4 | late sun on snow | 2.0 m over the snow | 42 |
| s22b | 104-197 | 6607-6700 | 5.9 | late sun on snow | 1.5 m over the snow | 52 |
| s65a | 0-123 | 19084-19207 | 4.4 | grey cell, bright window | 1.45 m | 37 |
| s65b | 124-196 | 19208-19280 | 4.3 | pale winter dusk | 1.7 m | 38 |
| s65c | 197-278 | 19281-19362 | 4.5 | pale winter dusk | 1.45 m | 45 |
| s67 | 0-122 | 19872-19994 | 4.7 | dawn beams, candles | 1.9 m | 38 |

s16b/s16c, s22a/s22b, s65b/s65c and the three s11 shots keep the light of their neighbour because they are one place and time; height and lens change.

## Free space for words (1920x1080)
| Row | Area | Row frames | State |
|---|---|---|---|
| s05 | top left x 90-900, y 70-190 | 21-180 | wall and gate leaf in shade, some sky in s05b; boys are right of x 1000 in s05a. The gate edge starts near x 940 |
| s07 | x 90-700, y 70-340 | 96-310 | calm hazy wall in s07b (mid-tone, one paler stone block inside the area at about x 280-520: names need a soft shadow); shaded stone wall in s07c |
| s11 | **tag right**: x 1020-1830, y 70-190 | 8-120 | the light shaft is top left; the right side is dark |
| s16 | top left x 90-900, y 70-190 | 6-112 | empty sky, but light pink with the sun's glow from about x 650: use dark words or a shade |
| s65 | top left x 90-900, y 70-190 | 8-187 | dark stone in s65a (window starts below y 280); empty pale sky in s65b: the tag crosses this cut at row frame 124, so it needs a shade there |

## Moments for sound (FILM frames)
| Film frame | Shot | What moves | Suggestion |
|---|---|---|---|
| 1274 to 1317 | s05a | gate swings open, light comes in | low wood-and-iron weight, no creak |
| 1274 to 1459 | s05 | two children walk on stone | light steps, very soft |
| 2162 to 2188 | s07b | the bigger boy takes the smaller one's hand | silence |
| 2230 to 2355 | s07c | gate closes; shut at 2355 | one deep dull thud at 2355, no creak |
| about 2560 to 2593 | s08b | a robed figure passes behind the screen | cloth, distant voices |
| 3485, 3565 | s11 | cuts to empty chairs, then to the new men | room tone only |
| 4842 to 4963 | s16a | Hamza's party walks in on ice, then stops | slow hooves on ice |
| 5210 to 5270 | s17a | nine riders close the ring, then stop | hooves on ice, stop together |
| 5288 to 5400 | s17b | six riders walk up on snow | soft hooves, torch flutter as air, no crackle |
| 5401 to 5446 | s17c | gate opens, moving from the first frame | low wood, no creak |
| 5401 to 5500 | s17c | four riders trot up; seen from about 5425, through the arch from about 5470 | hooves on snow, louder inside the arch |
| 5501 to 5606 | s17d | fire out of frame: moving light, smoke, sparks | low wind-like roar, no crackle |
| 5501 to 5606 | s17d | last rider turns, then walks to the open gate | a few hooves |
| 5607 to 5731 | s17e | red cloth and saddle, nothing moves. The gate no longer shuts: there is NO thud at 5598 | near silence, wind |
| 6503 to 6700 | s22 | one horse trots on snow, loose snow blows past in s22a | soft trot, wind |
| 19097 to 19145, 19155 to 19199 | s65a | snow goes, leaves come; leaves go, snow returns | wind changes colour |
| 19208 to 19280 | s65b | one horse walks on snow | soft hooves |
| 19281 to 19320 | s65c | horse without a rider walks in and stops; a man walks up from the right until 19346 | slower hooves, stop; soft steps |
| 19342 to 19357 | s65c | the man takes the rein | small leather touch |

## Known weak points
- **One bad frame, cause not known:** a single 1080p render of s17d frame 60 came out covered in blue fog (kept as `out/seq/s17d_bad.png`). Frames 59, 60, 61, 100 and 101 and a repeat of the same batch were normal. In the full render, compare each frame's average colour with its neighbours and render outliers again.
- Times jump a lot while the GPU is shared: s17d 3.0 to 7.8 s, s17c 5.5 to 7.7 s, s65b 4.9 to 11.8 s for the same picture.
- s17d: we never see what burns, only its light, smoke and sparks. The rider is in the gate opening at the last frame, not yet outside.
- s07a: the far court is pale and simple on purpose.
- s22a: the blowing snow is fine and light; on a phone it may not be seen.

## Shimmer check (8 neighbouring 1080p frames each, compared by numbers and by eye on enlarged crops of 4 of them)
- s08c, s65b: details move smoothly, average brightness steady. No shimmer found.
- s22b: steady brightness; about 3% of pixels go up and down between frames, from snow grain and road texture under the moving camera. Faint fine grain on the far hillside. Not disturbing in the crops.
- s65a: no shimmer. New leaves start as small green dots, some of them clear of the twigs for a few frames.
- Not done: playing these at full speed, and the same check on other shots.
- Logs: no VK_ERROR_DEVICE_LOST, but run_blender.py keeps only the last 60 lines of a run.
