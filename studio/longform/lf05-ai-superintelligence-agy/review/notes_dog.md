# Notes from the dog agent (stage 2)

Seconds per frame: 1920x1080, 12 samples, measured while other agents rendered. Two values = two measurements far apart, so none of them is a clean cost.

| Sub-shot | Film frames | Frames | s/frame | Light | Camera height m | Lens mm |
|---|---|---|---|---|---|---|
| s27 | 6399-6500 | 102 | 5.1 | dark, one warm bar of light | .08 to .27 | 50-45 |
| s28a | 6501-6629 | 129 | 7.1 / 24-27 | day, sun patches | 1.30 to 1.02 | 31 |
| s28b | 6630-6735 | 106 | 3.8 | day, side on | .20 to .30 | 38 |
| s28c | 6736-6866 | 131 | 6.7 | day, grey wall | 1.27 to 1.17 | 44 |
| s29a | 6867-6927 | 61 | 10.5 | day, close | 1.13 to 1.09 | 60-64 |
| s29b | 6928-7000 | 73 | 13-19 | day, side on | .33 to .22 | 40 |
| s29c | 7001-7120 | 120 | 5.3 / 21-31 | day, against the windows | .22 to .20 | 28 |
| s30 | 7121-7274 | 154 | 4.7 | day through the lens | about .45 | 32, barrel |
| s32a | 7696-7758 | 63 | 6.0 | day, sun patch | .62 to .42 | 40 |
| s32b | 7759-7897 | 139 | 5.0-10.7 | day, close, softer | .46 to .36 | 58 |
| s33 | 7898-8073 | 176 | 3.6 | black, warm beam | .21 to .17 | 62 |
| s34a | 8074-8235 | 162 | 7.7 | black, warm beam | .24 to .17 | 52 |
| s34b | 8236-8358 | 123 | 4.4-9.0 | black, small warm key | .23 | 55 |

## Labels
| Row | Free place |
|---|---|
| s28 | top left is free (the sign comes as far left as x 900 at the end of s28a) |
| s29 | from row frame 134 the sign stands at x 656-943, y 129-232, under the planned label. Free: bottom left, x 80-1000, y 850-1030 (floor). Please use `low`. |
| s33 | top left is free; the steam starts near x 950 |
| all | top right, x 1300-1860, y 30-120: no sign, button or lens there. s28a, s29c: bright windows behind it. s32b: the sweater. |

## Events
All exact film frames are in `events_dog.json` (footfalls, button, light, fold, hands, switch).
