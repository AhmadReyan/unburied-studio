# Notes of the land agent: s23 s25 s27 s28 s29 s30 s49 s51 s52 s54 s55 s58

Files: `blender/build_land.py` (sets), `blender/shots_land.py` (shots). Frames count from the first frame of the sub-shot; FILM frames are marked. s/frame = 1080p, 12 samples, the faster of two frames of the last run. Another Blender was usually working, and single frames took up to three times as long.

| Sub-shot | Film frames | Length | s/frame | Picture | Light | Camera height | Lens |
|---|---|---|---|---|---|---|---|
| s23a | 6701-6790 | 90 | 4.8 | empty pass, melting snow, slow walk forward | cool sun, front right | 2 m | 27 |
| s23b | 6791-6866 | 76 | 5.4 | boots on a dusty road, below the knee | warm, back light through dust | 0.25 m | 112 |
| s25a | 7183-7291 | 109 | 3.5 | beside one boat, men low, oars lifted | dark, thin cold rim | 2 m | 38 |
| s25b | 7292-7369 | 78 | 2.1 | many boats drifting | dark | 8 m | 32 |
| s25c | 7370-7471 | 102 | 3.4 | far bank: shields swing up, men get down | cold moonless rim light from the river side | 1.9 m | 34 |
| s25d | 7472-7608 | 137 | 3.5 | two gun shots on the dark bank | dark, two short warm flashes | 3 m | 40 |
| s27a | 7924-7991 | 68 | 2.8 | the village, people packing | morning sun | 1.7 m | 30 |
| s27b | 7992-8084 | 93 | 3.1 | cart and oxen come through the gate | morning sun | 1.4 m | 32 |
| s27c | 8085-8165 | 81 | 3.1 | women and children walk up to the mountains | morning sun | 1.7 m | 34 |
| s27d | 8166-8232 | 67 | 3.6 | golden haystack burns from the top, smoke and sparks | morning, small fire light | 1.7 m | 33 |
| s28 | 8233-8435 | 203 | 9.1 | the army as a winding river on the right, burnt field on the left | white noon | 11 m | 80 |
| s29 | 8436-8686 | 251 | 5.0 | dry well, one long shot | hard noon, black shadows | 1.1 m | 34 |
| s30a | 8687-8819 | 133 | 2.7 | the same village burnt, same camera as s27a | ash grey | 1.7 m | 30 |
| s30b | 8820-8927 | 108 | 4.3 | family on the hill, burnt village below | ash grey | 5.5 m | 40 |
| s30c | 8928-8993 | 66 | 3.6 | the family looks at the burnt village, girl holds her mother's hand | ash grey, low sun | 1.9 m | 38 |
| s49a | 14329-14396 | 68 | 5.0 | column passes, town behind | cold morning mist | 2.6 m | 40 |
| s49b | 14397-14563 | 167 | 3.9 | town, one gun fires | cold morning mist | 6.5 m | 56 |
| s49c | 14564-14729 | 166 | 3.5 | column comes towards us and stops, four heads turn one after another | fog, no lamp | 1.9 m | 38 |
| s51 | 14907-15252 | 346 | 1.4 | the field, held | fog, no lamp | 2.9 m | 32 |
| s52 | 15253-15467 | 215 | 2.1 | flowers, grass, unused road | fog, no lamp | 0.6 m | 32 |
| s54a | 15696-15815 | 120 | 7.5 | the head of the column has turned back | deep gold, back light | 9 m | 38 |
| s54b | 15816-15928 | 113 | 3.2 | riders go home, seen from behind | deep gold | 1.5 m | 42 |
| s55a | 15929-16023 | 95 | 3.1 | long line at dusk | last light | 3.3 m | 45 |
| s55b | 16024-16148 | 125 | 6.0 | men lead thin horses or carry saddles | last light | 1.5 m | 40 |
| s55c | 16149-16283 | 135 | 4.3 | green ridge, the king's horsemen come over it | fresh day | 1.9 m above the slope | 82 |
| s55d | 16284-16368 | 85 | 3.4 | empty road, a saddle left behind | last light | 0.9 m | 35 |
| s58a | 16822-16910 | 89 | 4.8 | riverside camp, families wait | soft morning | 2.4 m | 34 |
| s58b | 16911-17003 | 93 | 3.1 | Radu from behind speaks to them | soft morning, under cloth | 1.9 m | 30 |
| s58c | 17004-17168 | 165 | 3.7 | rope untied, a family closes round a young man | soft morning | 1.7 m | 44 |
| s58d | 17169-17280 | 112 | 3.3 | people walk home along the river | soft morning | 3 m | 32 |

Total: about 4.1 hours of rendering for 3756 frames.

## Free areas for words (x, y, w, h in 1920x1080)
| Row | Area | Frames | State |
|---|---|---|---|
| s23 | 90, 70, 810, 120 | row 4-90 | mountain edge, one spruce and pale sky, slow move. OK for a tag. the tag ends at row frame 89, before the cut |
| s28 | 96, 190, 904, 690 | whole row | burnt field, calm; a pale strip and two small trees at y 300-420 (your dark fade covers them). The army stays right of x 1070 |
| s49 | 90, 70, 810, 120 | row 121-266 | plain sky and fog, OK |

No "tag right" is needed.

## Physical events for sound (FILM frames)
| Film frame | Row | Event |
|---|---|---|
| 6791-6866 | s23b | many boots on a dusty road, close |
| 7389 on, one every 7 frames | s25c | wooden shields are set up |
| 7477 and 7533 | s25d | gun flash on the far bank, about 190 m away |
| 7992-8084 | s27b | ox cart rolls through the gate |
| 8166-8232 | s27d | haystack burns from the top, sparks (Reyan's rule: no fire crackle) |
| 8436-8593 | s29 | rope comes up; bucket at the rim at 8593 |
| 8629-8646 | s29 | bucket is tipped; dry dust from about 8638, no water |
| 14514 | s49b | one gun on the town bank, 230 m away |
| 14564 on | s49c | soldiers walk towards us and stop within about two seconds; heads turn from 14618; then nothing |
| 14907-15252 | s51 | no event at all |
| 15816-15928 | s54b | horses at a walk |
| 16149-16283 | s55c | horses at a trot over the ridge |
| 17065-17087 | s58c | rope is untied (soft) |

In s25 the shields come before the guns, because the narration says "dug in" first.

## For s59 (cast agent)
`build_land.family_camp(c, F, queue=True)` builds the s58 place. Positions are x, y, heading:
- `.at["family"]`: mother -3.0, 13.2, 78; old man -3.9, 12.3, 70; girl -2.45, 13.0, 84; boy -3.5, 14.1, 60
- `.at["cart"]`: -6.2, 12.5, 70. `.at["radu"]`: -3.2, 29.5, 262, under the awning. `.at["clear"]`: 3.2, 12.5, open grass where the embrace of s58c happens
- Put people in, then call `finish()` last and return its value.

## Checks and weak points
- Movement: every sub-shot has a preview of every second frame, `out/low/<sub-shot>.mp4` (480x270, 15 fps). They were checked as strips of still frames and by frame differences, not watched as running video. Foot sliding was not measured.
- Flicker test, 30 frames in a row at 1080p, 12 samples. s51: on the uprights 99.9 % of the pixels go back and forth by 1 of 255 levels or less, worst single pixel 8. s49c and s52, same test on the uprights only: 1 level or less, worst 7 and 8. No visible flicker expected.
- No VK_ERROR_DEVICE_LOST in any log. s27d wrote "Shadow buffer full" until the flame lamps stopped casting shadows; see the last line of this list for the rerun.
- **s28 costs about 8-13 s/frame while other Blenders work; accept it.** Switching off the dust, the far men or the heat shimmer one after another, three rounds, made no difference larger than the noise, so nothing was changed. It was never measured alone.
- s49c now shows the column walking towards us instead of away, so that the turning faces can be seen.
- s30b changed a little too: it shares the family with s30c, and they now look at the village there as well.
- s55c: the leading horsemen fill the ridge only from about frame 60.
- s55a is a quiet, fairly flat band of people.
- s27d rerun: no shadow message in the log any more.
