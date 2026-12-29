# Notes: camp rows (s34 s35 s36 s39 s40 s43 s45 s46 s47 s48 s68)

Source: `blender/shots_camp.py` (shots), `blender/build_camp.py` (models). Sheet: `review/sheet_shots_camp.png` (first, middle, last frame of every sub-shot).

## Shots
s/frame = 1080p, 12 samples, second and third frame of a run, measured while other jobs shared the graphics card. Height = lens above ground.

| Sub-shot | Row frames | Frames | s/frame | Light | Height m | Lens mm |
|---|---|---|---|---|---|---|
| s34a market, wide | 0-192 | 193 | 2.9 | evening, low sun in the west | 4.6-3.6 | 40 |
| s34b traders talk, the hooded man passes | 193-304 | 112 | 2.8 | evening, side light | 1.6 | 48 |
| s34c he walks away and dissolves | 305-515 | 211 | 3.6 | evening, against the sun | 1.8-1.9 | 38 |
| s35a Vlad, profile; the red tents small on the left, on his line of sight | 0-125 | 126 | 4.4 | hazy day | 1.6 above the rise | 100 |
| s35b camp plan from straight above | 126-367 | 242 | 2.5 | blue dusk, lamps light up | 530-512 | 50 |
| s36 stars, then lamps out | 0-203 | 204 | 3.8 | night, no moon | 24-20 | 30 |
| s39 the pale tent, empty seat | 0-112 | 113 | 5.1 | night, torch and lamp | 1.6 | 31 |
| s40 crane over the camp | 0-245 | 246 | 6.7 | night, lamps wake | 2-19 | 34 |
| s43 two janissaries in smoke | 0-127 | 128 | 3.9 | grey smoke, fire glow behind | 1.5 | 40 |
| s45a empty lane, dropped torch | 0-88 | 89 | 2.9 | first light | 0.6-0.7 | 32 |
| s45b Ottoman horsemen leave | 89-165 | 77 | 3.9 | dawn, pink and gold, thin haze | 1.5 | 80 |
| s45c prisoners led away, one file | 166-258 | 93 | 2.7 | grey-blue morning, thin haze | 1.2 | 108 |
| s46a heavy losses | 0-135 | 136 | 3.1 | dawn | 4.6 | 75 |
| s46b loose animals only | 136-271 | 136 | 5.5 | dawn | 4.6 | 75 |
| s46c almost nothing changed | 272-407 | 136 | 4.2 | dawn | 4.6 | 75 |
| s47a over the ring to the red tents | 0-127 | 128 | 6.3 | dawn | 17-15.6 | 42 |
| s47b small rider, banner rises | 128-239 | 112 | 5.3 | dawn | 7 | 78 |
| s48a Mahmud and the prisoner | 0-169 | 170 | 4.0 | inside, light through the cut | 1.7 | 30 |
| s48b Mahmud | 170-262 | 93 | 3.4 | inside, lamp | 1.6 | 46 |
| s48c the prisoner | 263-391 | 129 | 5.4 | inside, cold fill | 1.6 | 52 |
| s48d he looks at the light, from behind | 392-450 | 59 | 6.9 | inside, against the cut | 1.6 | 38 |
| s48e nobody there | 451-493 | 43 | 3.1 | inside, light on the ground | 1.0 | 32 |
| s68 last flight, lamps out | 0-361 | 362 | 2.9 | night | 34-52 | 32 |

Add 40-65 s of building per start (s46a about 90 s, because the fallen tents are simulated).

## Free space for words (1920x1080: x, y, w, h, row frames)
| Row | Area | Frames | What is there |
|---|---|---|---|
| s34 | 90, 70, 810, 120 | 122-302 | sky |
| s34 | 80, 780, 920, 230 | 0-124 | ground; one walker and his shadow, no face or lamp |
| s36 | 90, 70, 810, 120 | 15-196 | stars only |
| s43 | 96, 190, 904, 690 | 0-127 | grey smoke; both men stand right of x 1050 |
| s46a-c | story in x 643-1277, above y 640 | each clip | y 640-1010 is empty ground |
| s48 | 80, 780, 920, 230 | 0-124 | floor, and the lower half of Mahmud's robe from x 600 |
| s48 | 90, 70, 810, 120 | 122-493 | plain cloth; in s48b the red cap comes near x 850, y 150 |

## s35 plan for the maps agent (film frame 10088 on, straight down, north up)
Pixel = (960 + (x + 3) k, 540 - (y + 42) k). k = 5.03 at film frame 10088, 5.21 at 10329 (eased, slow push).

| Thing | World x, y | Centre at 10088 | Centre at 10329 | Half size | Lights up at film frame |
|---|---|---|---|---|---|
| Red tents (box of the cloth screen) | 0, 5 | 975, 304 | 976, 295 | 148 x 116 | 10110-10120 |
| Janissary ring | 0, 0 | 975, 329 | 976, 321 | 300 (outer edge) | 10200-10226 |
| Minister A | 0, -112 | 975, 892 | 976, 905 | 45 x 32 | 10254 |
| Minister B | 42, -121 | 1186, 937 | 1194, 951 | 45 x 32 | 10259 |
| Minister C | -113, 24 | 407, 208 | 387, 196 | 32 x 45 | 10264 |

Minister D (96, 74) is above the frame. Dark ground for text: x 1330-1900, y 300-700, and x 60-560, y 330-700.

## Physical events for sound (film frames)
| Film frame | Event |
|---|---|
| 9446-9750 | market, distant voices, people walking |
| 9870-9909 | the hooded man dissolves (no sound of his own) |
| 10110, 10200, 10254 | red tents, ring, ministers light up on the plan (map event, not physical) |
| 10358-10520 | lamps go out, far rows first |
| 11407-11443 | s39: a torch, already raised on the right (head 1.72 m), rises to 1.86 m and settles. Rule: every sound stops in this row |
| 11512-11757 | s40: men run with torches, more lamps wake as the crane rises |
| 12390-12406, 12398-12414 | s43: first and second man raise their sabres |
| 12442-12472, 12450-12476 | s43: second and first man lower them. No blow lands |
| 13017-13093 | s45b: about 26 horses canter past from left to right, 35-50 m away |
| 13094-13186 | s45c: 15 men on foot walk away (12 prisoners, 3 guards), two horses walk |
| 13323-13383 | s46b: one horse walks and stops |
| 13727-13827 | s47b: the banner (plain red, gold border, no writing) climbs its pole, cloth moves in light wind |
| 13911-13963, 14009-14035 | s48: Mahmud's mouth moves |
| 14110-14150 | s48: the prisoner's mouth moves |
| 20185-20350 | s68: lamps go out row by row, far rows first |

## Joins and rules
- s38d to s39 to s40: the same tent (0, -112), the same call for the furniture (pale seat, three green cushions, lamp left of the door, tray right, grey-brown rug), torch on the right. No red in any of the three.
- s35b: the ring stays dark until film frame 10200.
- No writing or imitation writing on any flag, shield or cloth in these rows. `build_cavalry._banner` still draws a gold line that looks like writing; `shots_camp.py` replaces it for its own shots only.
- 24 Dec: `build_camp.camp()` now sets the place of the firelight before the cloth is made. Before, tents took their firelight from a few metres to tens of metres off. Any other file that calls `camp()` gets this too.
- s35a: 100 mm lens, new Vlad head (`VLAD_HEAD = 3`). At 1920x1080 the red tents lie in about x 340-820 and his face starts at about x 1390, with only pale tents between.
