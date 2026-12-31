# AETHER rows: notes

Previews: `out/low/<id>.mp4`. Sheet: `review/sheet_aether.png`. Events in film frames: `review/events_aether.json`.

| sub-shot | film frames | length | s/frame 1080p (GPU shared) | light | camera height | lens | free areas |
|---|---|---|---|---|---|---|---|
| s07 | 1160-1364 | 205 | 7.9 | dark, two rims, red boat in the face | eye | 85 mm | right of the face until frame 150 |
| s16a | 3555-3658 | 104 | 21.6 | one lamp over the table, observers dark | 1.6 m | 35 mm | top centre; bottom left for the chapter title |
| s16b | 3659-3821 | 163 | 18.9 | table lamp, mirror room | 1.65 m | 38 mm | top left, top right |
| s18 | 4262-4429 | 168 | 10.2 | warm key, lit writing | 1.25 m | 46 mm | right edge x 1620-1860; bottom right until frame 60 |
| s20a | 4661-4800 | 140 | 9.2 | top lamp, warm wall | 1.45 m | 58 mm | left third |
| s20b | 4801-4897 | 97 | 29.9 | table lamp, light in the hand | 1.66 to 1.1 m | 42 mm | top right (frames 1-30), left half at the end |
| s22a | 5133-5265 | 133 | 13.2 | table lamp, bright open door in the mirror | 1.95 to 1.75 m | 34 mm | left third, top right |
| s22b | 5266-5410 | 145 | 7.1 | light in the hand on the face | 1.3 m | 34 mm | right third |
| s23a | 5411-5503 | 93 | 13.6 | warm light leaves the face | 1.35 m | 62 mm | top left, right fifth |
| s23b | 5504-5650 | 147 | 9.5 | lamp goes out at shot frame 38, visor and rims stay | 1.98 to 1.56 m | 34 mm | top right, right third |
| s40a | 9400-9481 | 82 | 17.9 | day hall, warm slot behind, numbers in the face | eye | 58 mm | left third, top right |
| s40b | 9482-9590 | 109 | 39.3 | day, lit ward behind the door | 1.95 m | 40 mm | top right (door) |
| s40c | 9591-9781 | 191 | 7.7 | dark, two rims, numbers in the face | eye | 80 mm | both sides |
| s41 | 9782-9912 | 131 | 20.0 | day hall, cool shaft of light | 1.5 m | 60 mm | right half after frame 70 |
| s42 | 9913-10054 | 142 | 10.3 | dark, people in the face, gold to amber red | eye | 75 mm | right third |
| s48 | 11035-11166 | 132 | 5.4 | alarm, dark hall, amber red visor | 1.5 m, from inside the chamber | 34 mm | right third |
| s56 | 12772-12920 | 149 | 24.4 | alarm, red sweeps | 1.5 m | 35 mm | left half after frame 90, top right |
| s59 | 13260-13487 | 228 | 6.5 | dark, one warm side lamp, cyan side | eye | 52 mm | right half, the whole shot |

Times: single first frames, the better of two tries (s07, s16, s18: one try), with another Blender on the GPU. Not a clean measurement. At these values all rows together would take 9.8 h. Measured before the changes to s16b, s20a, s20b and s59; s07 and s48 are new.

## Labels
- s18: the first written line runs through the STAGED EXPERIMENT area in about the first 70 frames. Free instead: bottom right x 1300-1860, y 950-1040 (shot frames 1-60). (Solved by the cards agent.)
- s23a (row s23, frames 1-93): the edge of the head touches the left end of the area (x about 1300). Free instead: top left x 60-560, y 30-120. (Solved by the cards agent.)
- All other rows: no face, visor, lamp or moving hand in the areas. s56 has a wall slot behind the FICTION tag.

## Physical events
See the JSON. Main ones: lamp click 5541, palm on glass 11073, hand leaves CANCEL 12798, looks at us 13395.

## On another machine
Run `blender/refl_aether.py` first: it makes the pictures in `out/refl/` that the face mirrors.
