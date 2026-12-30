# World rows, stage 2

Seconds per frame: 1080p, 12 samples, measured on a busy frame. `*` = one render including shader compile, so the real time is lower. Harbor frames cost about 5 s; s11a (crash) and s11c (fire) cost 6 to 7 s and are close to the limit.

| sub-shot | film frames | s/frame | light | camera height | lens mm |
|---|---|---|---|---|---|
| s08a | 1365-1512 | 5.2 | low sun, warm | 1.3-1.75 m | 44-38 |
| s08b | 1513-1592 | 3.8 | sunset from behind the boats | 2.2-3.7 m | 32-37 |
| s09a | 1593-1777 | 4.7 | sunset, teal sky | 1.15-1.75 m | 27 |
| s10a | 1778-1959 | 5.0 | sun glint, dark sea to teal lagoon | high, looking down | 30-29 |
| s11a | 1960-2089 | 6.7 | lagoon, fire light | low to middle | 27-31 |
| s11b | 2090-2167 | 5.8 | sunset, fire in front | 1.35-1.6 m beside the boat | 33-36 |
| s11c | 2168-2287 | 6.8 | warm, fire light on the water | 4.4-5.4 m, follows the boat | 29-34 |
| s14a | 2829-2939 | 3.1* | soft grey studio | .62-1.05 m | 38 |
| s14b | 2940-3060 | 2.0 | soft grey studio | high three quarter | 34 |
| s14c | 3061-3255 | 2.3* | soft grey studio | 1.15 m, rises to about 3.4 m | 28 |
| s38a | 9005-9130 | 4.0 | dark, one amber shaft | eye level | 43 |
| s38b | 9131-9258 | 3.5* | morning sun through windows | eye level | 25-29 |
| s43a | 10055-10217 | 2.8 | dark macro, one soft light | macro | 52-58 |
| s43b | 10218-10439 | 2 to 5 | cold grey fog | macro, rises to about 10 m | 40-25 |
| s44a | 10440-10576 | 3.9 | dusk, one lit window | 2.9-2.5 m | 29-33 |
| s51a | 11427-11552 | 3.6 | white, soft | 1.0-1.6 m | 44-36 |
| s51b | 11553-11662 | up to 5.1 | white, high sun | .42-.74 m | 40-36 |
| s51c | 11663-11767 | 2.0* | white, wide | rises | 34-24 |
| s52a | 11768-11959 | 3.0* | dark room, warm side light | table height | 36-44 |
| s52b | 11960-12043 | 3.0* | dark room, warm side light | table height | 40-46 |
| s52c | 12044-12127 | 2.8 | dark room, gold glow | 1.26-1.12 m | 46-52 |

## Label areas

- s08: top left and bottom left are calm at the label times. Tag top right: the edge of the start banner enters there at about film 1490-1512. It covers nothing important. Free corner: bottom right.
- s09, s11b, s14: the tag stands on plain sky or wall.
- s10: the tag stands on dark water, then on trees and sun glint. It covers nothing important, but the background is busy. Free corner at the start: top centre.
- s11a: the tag stands on sky and treetops, fine. s11c: the tag stands on the coloured houses, the name on trees and hills; smoke and flame tips cross the lower part of the name area at about film 2195-2225. Free place: the water along the bottom left, y 850-1030.
- s38a: the tag stands just above the glass helix, fine. s38b: ceiling and one window.
- s43: top left is calm; the far bend of the clip touches the label only at x above 1150.
- s52: top left is calm dark wall. Only the king's hand and gold cuff touch the lower left corner of the label (x 80-130, y 200-260) from about film 11865. The label can stay.

## Physical events (exact film frames, also in events_world.json)

| row | event | frame |
|---|---|---|
| s08 | engines idle at the start line | 1365 |
| s08 | start: four boats race off | 1460 |
| s08 | boats pass the camera | 1506 |
| s08 | boats race to the finish gate | 1513 |
| s09 | green target 1 bursts | 1670 |
| s09 | green target 2 bursts | 1703 |
| s09 | green target 3 bursts | 1729 |
| s09 | green target 4 bursts | 1756 |
| s10 | red boat leaves the race | 1791 |
| s10 | target pops up | 1841 |
| s10 | target pops up | 1850 |
| s10 | target pops up | 1859 |
| s10 | green target bursts | 1916 |
| s10 | green target bursts | 1956 |
| s11 | green target bursts | 1984 |
| s11 | engine catches fire | 2024 |
| s11 | green target bursts | 2027 |
| s11 | two boats crash side against side | 2054 |
| s11 | green target bursts | 2071 |
| s11 | burning boat drives against the race | 2090 |
| s11 | a racing boat shoots past the wrong way driver | 2111 |
| s11 | a racing boat shoots past the wrong way driver | 2126 |
| s11 | a racing boat shoots past the wrong way driver | 2147 |
| s11 | green target bursts | 2195 |
| s11 | green target bursts | 2239 |
| s11 | green target bursts | 2282 |
| s14 | block creatures walk, small taps | 2829 |
| s14 | block creatures walk, small taps | 2940 |
| s14 | first creature crosses the red line | 2985 |
| s14 | tower grows block by block | 3068 |
| s14 | tower stands, begins to lean | 3106 |
| s14 | tower hits the floor | 3192 |
| s14 | tower bounces, second soft hit | 3201 |
| s38 | glass molecules turn, soft shimmer | 9005 |
| s44 | steel clips slide in from both sides (metal rattle, grows) | 10440 |
| s44 | fence boards crack and fall | 10462 |
| s44 | fence boards crack and fall | 10464 |
| s44 | fence boards crack and fall | 10471 |
| s44 | fence boards crack and fall | 10477 |
| s44 | fence boards crack and fall | 10489 |
| s44 | fence boards crack and fall | 10492 |
| s44 | fence boards crack and fall | 10493 |
| s44 | fence boards crack and fall | 10501 |
| s44 | fence boards crack and fall | 10502 |
| s44 | clips reach the house wall | 10521 |
| s44 | window light goes out | 10524 |
| s44 | fence boards crack and fall | 10537 |
| s44 | fence boards crack and fall | 10540 |
| s52 | fingertip touches the grapes: gold spreads | 11896 |
| s52 | fingertip touches the bread: gold spreads | 11987 |
| s52 | fingertip touches the cup: wine turns to gold | 12012 |
| s52 | the doll is gold | 12077 |
