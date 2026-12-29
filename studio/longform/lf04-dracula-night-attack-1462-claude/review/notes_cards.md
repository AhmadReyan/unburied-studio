# Notes from the cards agent

All frames below are FILM frames unless a line says "row". Writing and light on the cards are silent: no pen, no quill, no crackle.

## Moments for the sound agent
| Film frame | Row | What happens on screen | Suggestion |
|---|---|---|---|
| 838 to 898 | s03 | two embers draw the outline of Wallachia from west to east; they meet at 898, then the line cools | very soft low swell that ends at 898. No crackle, no hiss |
| 1464 to 1524 | s06 | the seal comes out of the dark | soft low swell, no hit |
| 1747 | s06 | "Dracul" lights up | nothing, or a very soft low note |
| 1833 | s06 | "dragon" becomes "devil", the light turns red from below | music darkens here |
| 1860 | s06 | the letter "a" joins: Dracula | nothing |
| 3025 | s09 | Dracul's flame goes out, smoke rises | one soft breath, no fire sound |
| 3052 | s09 | Mircea's flame goes out | the same, softer |
| 4759 to 4825 | s15 | camera draws back to the two dark lamps | music only |
| 6138 to 6503 | s20 s21 | tally marks fill the page and run across the table into the dark | near silence, one held low note. No pen sound, no ticks |
| 6451 | s21 | "Children too": marks only, no text | let it be quiet |
| 13256, 13361, 13511 | s46 | first, second, third witness panel lights | nothing, or a very soft low tone each |
| 18513 | s62 | the two crowns become one | one low metal tone, soft |
| 18924 | s63 | "a forgery": the seal fades out | music thins |
| 19054 to 19074 | s64 | bars close over Vlad's flame, it sinks | one low, dull thud at 19072. No creak |
| 19449 to 19526 | s66 | the name leaves the old book and becomes the novel's title | soft air move, no page noise |
| 19779, 19824 | s66 | the two quoted phrases light | nothing |
| 20357 to 20825 | end | end screen, lamps go out one by one | music tail |

## Free space I need from the 3D agents
| Row | Keep calm and dark | Row frames |
|---|---|---|
| s19 s28 s32 s43 s53 | x 96-1000, y 190-880 (words). Subject right of x 1050. I add a dark fade on the left 60% | whole row |
| s19 also | x 96-800, y 975-1020 (small line: "His face: modelled from one eyewitness description") | whole row |
| s46a s46b s46c | ONLY x 643-1277 of each clip is seen. Put the story there and above y 640; names cover y 660-1010. Keep the camera still or very slow: each clip plays once from its witness's name, then holds its last frame under a slow push | whole clip |
| first 124 frames of s06 s13 s24 s34 s48 s57 | x 80-1000, y 780-1010 (chapter title) | 0-124 |
| tags, top left x 90-900, y 70-190 | s01 17-150, s03 104-232, s05 21-180, s13 122-264, s16 6-112, s23 4-89, s34 122-302, s36 15-196, s44 8-170, s48 122-, s49 121-266, s65 8-187 | row frames |
| s24, tag LOW left | x 90-700, y 690-810 | 121-298 |
| s03, outline of the country | x 96-896, y 330-800 | 145-239 |
| s11, tag on the RIGHT | x 1020-1830, y 70-190 | 8-120 |
| s07 | x 90-700, y 70-340 (Vlad, Radu) | 96-310 |

If a face or lamp sits in one of these places, tell me the row: a tag can move to the right side with one word (`right`).

## Credits (also in plates/credits.json)
- Matthias Corvinus, from a Corvina codex. Attributed to Ambrogio de Predis, 1486-1490. Public domain, via Wikimedia Commons. (s15 s63 s64)
- Statue of John Hunyadi, Heroes' Square, Budapest. Photo: Karelj, 2009. Public domain, via Wikimedia Commons. (s09 s15 s64; the plate of LF02, cut out and toned)
- Our own work: dragon seal, crown, lamps, table, page, letter.
- Texts: William Wilkinson, An Account of the Principalities of Wallachia and Moldavia, 1820, p. 19. Bram Stoker, Dracula, 1897, chapter 3 (Project Gutenberg 345).
- Fetched but not on screen: Bamberg woodcut of Vlad, 1491, and the opening of one of his charters. Both public domain.

## Choices to know about
- **Seal (s06):** no photo of the 1437 seal is in the research folder. The dragon is our own drawing from Rezachevici's text, which describes the dragon used on seals (big body, dented wings, not coiled, two feet, free tail, tiny Greek cross on the chest). It is not a copy of the real seal, and the card says so.
- **Family line:** no portraits of Dracul, Mircea, Vlad or Radu. Each is a lamp. Dead = out. Vlad in prison = low flame behind bars. Radu's lamp grows.
- **Tally (s20 s21):** every one of the 23,884 marks is really drawn (3,640 on the page, 20,244 on the table).
- **s46** names Kritoboulos on screen; the voice says "a Greek who admired the sultan" (D48).
- **s62** the crown is a plain made-up shape, not a known object. The date 15 August is the letter to Brasov (D60).
- **s66** the novel's lines were compared with the Gutenberg text; Wilkinson's with the scan text in research/raw. Both pages are typeset by us, not photographs.
- **s35** carries nothing of mine: the maps agent labels it ("reconstruction"). Export it as `mapOverlays` from maps.tsx and the film picks it up.

## Colour steps in fog and night (test of 2026-12-24)
Tested on real 1080p frames: land's fog, camp's s40 night, land's dark river. Path: PNG, clip, Remotion, final encode. "Flat" = share of neighbouring pixels in smooth areas with the same value; higher means wider steps.
| Step | Fog | Night s40 | River |
|---|---|---|---|
| Blender PNG | 0.42 | 0.58 | 0.46 |
| Final, Remotion JPEG frames, old settings | 0.59 | 0.76 | 0.75 |
| Final, Remotion JPEG frames, more bits | 0.59 | 0.75 | 0.73 |
| Final, Remotion PNG frames, more bits (now used) | 0.48 | 0.65 | 0.55 |

Remotion's own JPEG frames bring the steps back, not H.264: more bits alone change almost nothing. render_full.py therefore uses PNG frames for every chunk that touches s01 s02 s34-s44 s49-s53 s68, clips at CRF 10 with grain kept, and 1.8 times the bits for those rows in the final encode. Settings: table `QUALITY` at the top of render_full.py. Picture with raised contrast: review/encode_steps.jpg (rows: fog, night, river; columns: source, old, JPEG, PNG).
Still visible with contrast raised about 10 to 20 times: steps of one 8-bit level, mostly in colour. Added film grain (ffmpeg noise 3) hides them, but the short test went from about 16 to 75 Mbps and fog looks grainier, so it is NOT switched on. That is a choice for the main session after seeing a real fog clip on a phone.

## Words over the real 3D pictures (2026-12-24)
Sheet: review/sheet_words_over_3d.png (37 stills: first, middle and last fully visible frame of each text, both sides of every cut). Wording and timing unchanged. "Contrast" = small text line against the brightest 1% of the picture just under it.

| Row | Change | Contrast |
|---|---|---|
| all tags | the dark oval behind tags is now a shade that falls from the top corner of the frame and fades out: on a pale sky the oval looked like a smudge | |
| s05 | position fine; slightly stronger shade | 7.9 or more |
| s07 | one brown shade under both names (before, Radu's shade darkened Vlad's name) | 7.9 or more |
| s11 | tag moved to the right | 12.8 |
| s16 | plum shade over the pink sky | 5.3 |
| s65 | "1476" crosses the cut at row frame 124 | 11.1 before, 5.5 after |
| s34 | wide shade; the tag also crosses the cut at 193 | 5.1 |
| s36 s43 s46 | tag shade only (s36); s43 and s46 unchanged | s36: 12.5 |
| s48 | warm shade over the tent cloth; crosses the cut at 170 | 5.4 |
| s23 s49 | also pale: stronger shade added, looked at over one still picture each | s49: 4.3 |

Pictures used: out/low previews (480x270, enlarged). s34a, s34b, s46a and s46c had no preview there, so 2 or 3 stills from review/shots were held instead. The camp pictures may still change.

### Cast rows and s28 (same day, second half of the sheet)
| Row | Change |
|---|---|
| s03 | New: Wallachia burns into the dark, film frames 838-898, settled to a dim ember line by the end of the row. Tag not moved. The outline is traced from the maps agent's mask `wide_wallachia.png` (mapdata.ts holds no outline), so it matches the maps: simplified, about 1462. Script: plates/wallachia_outline.py, data: src/dracula/wallachia_outline.ts |
| s13 | no change. "The Letter" ends near x 530, the envoy is clear |
| s24 | Tag is now low left (y 700), not right: it starts 12 frames before the cut at 133, and on the right it would lie on his tall cap in s24b. Low left is dark ground on both sides of the cut |
| s19 | quote fine. The small line about his face crossed the candle and his hand at the right, so it moved to the left under the quote |
| s28 | pale sand: darker and wider fade behind the words. Contrast 6.5 or more. The words man, animal, food, drink still go grey after they are spoken, on purpose |
| s32 | no change |

### Night rows and changed pictures (same day, last part of the sheet)
| Row | Change |
|---|---|
| s53 | the straight dark fade showed as a curtain on the pale fog: now one long eased fade (`soft` in look.tsx), strongest at the left edge, gone before the right edge. Contrast at the end of the longest line 3.9, elsewhere 6.4 or more |
| s01 s44 s57 | no change needed: 9.6 or more |
| s07 s13 s35 | new pictures, no change needed: s07 7.1 or more, s13 12.4 or more |
| s49 | new picture, no change: 4.8, and 4.2 for the short time after the cut to the pale fog |
| s51 s52 | no words on the picture |
