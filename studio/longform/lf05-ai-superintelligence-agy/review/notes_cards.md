# Notes from the cards agent (stage 1 with the fixes of 29 December, times from the locked voice of 29 December)

The cards read every time from `shots_raw.json` and `audio/timeline.json`. The frames below are only for the other agents.

## Free space I need from the 3D agents
Keep these places calm and fairly dark. No face, visor, lamp or moving hand there. A soft shade is added under the words, so a bright sky is possible, but not a busy one.

| Rows | Place (px, 1920x1080) | Row frames | What stands there |
|---|---|---|---|
| s07, s37 to s42, s48, s49, s59 | top right, x 1540-1860, y 30-120 | whole row | FICTION (not on s01 to s04: the stamp in s05 is the reveal) |
| s45 to s47, s54 to s58 | top left, x 60-380, y 30-120 | whole row | FICTION |
| s08 to s11, s14, s16, s28 to s30, s32 | top right, x 1300-1860, y 30-120 | whole row | STAGED EXPERIMENT |
| s20, s22, s23, s27 | top left, x 60-620, y 30-120 | whole row | STAGED EXPERIMENT |
| s18 | bottom right, x 1300-1860, y 950-1040 | whole row | STAGED EXPERIMENT |
| s08 | top left, x 80-900, y 50-260 | 10-148 | 2016, OpenAI, a boat racing game |
| s11 | bottom left, x 80-1300, y 850-1030 | 218-328 | +20% on average, with its source |
| s14 | top left, x 80-900, y 50-260 | 20-186 | 1994, Karl Sims |
| s16 | top left, x 80-900, y 50-190 | 107-227 | December 2024 |
| s28 | top left, x 80-900, y 50-260 | 9-129 | February 2026, Palisade Research |
| s29 | bottom left, x 80-1000, y 850-1030 | 138-254 | 3 runs in 10 |
| s33 | top left, x 80-900, y 50-260 | 86-176 | Stuart Russell |
| s37 | top left, x 80-500, y 50-190 | 13-123 | 2034 |
| s43 | top left, x 80-1200, y 50-260 | 9-163 | 2003, Nick Bostrom |
| s52 | top left, x 80-1300, y 40-200 | 35-184 | The King Midas problem |
| s08, s16, s24 | bottom left, x 80-1700, y 840-1030 | 4-96 | chapter title |

A name can move to the right or to the bottom with one word (`right`, `low`). Tell me the row.

**s04, last frame:** s05 freezes exactly this frame, turns it into a print and stamps it. It must still show AETHER and the panel, not only a dark room with a visor.

## Moments for the sound agent (film frames, writing itself is silent)
| Frame | Row | What happens |
|---|---|---|
| 628 | s05 | FICTION lands on the frozen picture: one dull, soft thud |
| 661 to 675 | s05 | the print falls back into the dark |
| 870 to 915 | s06 | ten visors come on, 4.5 frames apart |
| 1059 to 1108 | s06 | most of them go out, one after another |
| 2670 | s13 | PAUSED: everything stops, start of the planned silence |
| 4594 | s19 | 14 tiles light, 1.5 frames apart |
| 5019 to about 5055 | s21 | the number rolls from 12 to 78, then stands still |
| 6090 | s25 | the script line is struck out |
| 6304 | s26 | 97% lights |
| 7321 | s31 | after a close view of the dogs, 52 light from left to right; 7530 to 7565: 50 of them go calm |
| 7626 | s31 | cut to a close view of one dog that stayed on, then STILL NOT ZERO |
| 8454 | s35 | GET MORE lights, then 8474 DO NOT LET THEM CHANGE THE GOAL, then 8505 STAY ON |
| 8682 | s36 | the dotted line reaches 2034, FICTION |
| 11312 | s50 | hard light travels over the stone and reaches NEVER on the word "rule"; HARM at 11381, A HUMAN from 11394 |
| 12142 to 12166 | s53 | left: the porcelain hand covers the button; 12148 to 12192 the human hand comes and stops short of it |
| 12314 to 12370 | s53 | right: the human finger reaches the button |

## Credits
All plates are our own Blender sets (`studio/remotion/src/aether/plates/make_plates.py`). The hands in s53 come from the LF04 `build_cast.py`, the dogs in s31 from `blender/build_dog.py` of this film. No outside pictures or models. Fonts: Perpetua Titling MT, Bahnschrift, Cascadia Mono, all from Windows and Office on this computer. They are not copied into the repo, so the film has to be rendered here.

## Plates: all full size since 29 December
2112x1188 (end wall 1920x1080), about 80 MB in `public/aether/plates/`, not in git. To render a scene again: `plates/full.py force <scene>`. It renders to `plates_full/`, compares every picture with the one in use and moves the set over only when all are good.
Seen once: with the graphics card overloaded, a frame of `paths` came out not black but with wrong glowing light and false colours, and Blender logged no error. A check for black frames does not find this; compare with the preview.

## Small pictures in s36
Folder `public/aether/plates/times_low`, cut from the small previews. When the clips s14c, s11b, s22b, s28b and s07 are finished: run `plates/times.py full` from the episode folder and set `TIMES` in `cards.tsx` to "times". The pictures for 2013 and 2025 come from the card stills in `review/cards/`.

## Looking at the film over the previews
`out/cards_clips/pv.py` copies all previews to `public/aether/preview/` (76 clips, not in git). With `PREVIEW=1` `stills.mjs` plays them instead of the finished clips. `sheet_labels.py [bundle]` makes `review/sheet_labels.png`. The film itself never uses them.
