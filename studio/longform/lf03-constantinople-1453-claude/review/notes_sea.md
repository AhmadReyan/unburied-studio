# Notes: sea (s29, s30, s34, s36)

Local frames run 1..F. Film frame = first film frame of the sub-shot + local - 1.

| Sub-shot | Local frames | Film frames |
|---|---|---|
| s29a | 132 | 9514-9645 |
| s29b | 82 | 9646-9727 |
| s29c | 138 | 9728-9865 |
| s30a | 164 | 9866-10029 |
| s30b | 100 | 10030-10129 |
| s30c | 109 | 10130-10238 |
| s30d | 57 | 10239-10295 |
| s30e | 85 | 10296-10380 |
| s34a | 87 | 11080-11166 |
| s34b | 77 | 11167-11243 |
| s34c | 50 | 11244-11293 |
| s34d | 122 | 11294-11415 |
| s36a | 99 | 11607-11705 |
| s36b | 141 | 11706-11846 |
| s36c | 105 | 11847-11951 |

## Sound cues

| Film frame | Sub-shot, local | Event |
|---|---|---|
| 9514-9865 | s29a-c | small waves against timber; chain links; no wind gusts |
| 9866-10029 | s30a | wind in sails, bow wave |
| 10033-10077 | s30b 4-48 | the wind dies: the big sail empties and hangs (the other three follow, up to 9 frames later) |
| 10030-10238 | s30b-c | many oars, one stroke every 60 frames, galleys not in step with each other |
| 10133, 10141, 10153, 10163, 10187, 10197 | s30c 4, 12, 24, 34, 58, 68 | arrow volleys from the galleys, each released over 16 frames |
| 10147, 10175, 10207 | s30c 18, 46, 78 | arrow volleys from the big ship |
| 10143, 10151, 10167, 10180, 10192, 10199, 10217 | s30c 14, 22, 38, 51, 63, 70, 88 | stones leave the big ship; each hits below about a second later, no splash is drawn |
| 10239-10295 | s30d | surf on sand, standard flapping |
| 10296-10380 | s30e | horse wading, water pushed at each stride (gait cycle 40 frames); the water is at the belly, so a heavy push rather than light splashes |
| 11080-11243 | s34a-b | oars kept quiet, water, no voices |
| **11285** | s34c 42 | **muzzle flash** and gun report, in the pause between "away" (ends 375.92 s) and "The gunners" (starts 376.30 s); the gun recoils, smoke after it |
| 11294-11299 | s34d 1-6 | glow of the shore flash on the boat (same shot, seen from the water; no second report) |
| **11300** | s34d 7 | **ball strikes, hull breaks**: splinters and a column of water for about 1.3 s. This falls on the word "gunners": keep it under the voice |
| 11300-11355 | s34d 7-62 | timbers cracking as the hull folds; the yard comes down 11308-11340 |
| 11329-11407 | s34d 36-114 | the halves slide under: water closing, air bubbling, no crash |
| 11407-11415 | s34d 114-122 | calm: mast tip, wreckage, ripples |
| 11607-11705 | s36a | empty sea, night |
| 11706-11951 | s36b-c | small hull moving under sail |
| 11884-11934 | s36c 38-88 | flag hauled up: line running, then cloth in the wind |

## Free areas (x, y, w, h in 1920x1080)

No row asks for text. Read by eye from the previews; check on the frame before placing anything.

| Sub-shot | Free area | Local frames |
|---|---|---|
| s29b | 60, 40, 1100, 170 (sky) | 1-82 |
| s29c | 1250, 40, 600, 130 (sky) | 1-138 |
| s30d | 60, 40, 1800, 180 (sky) | 1-57 |
| s30e | 60, 40, 1800, 130 (sky) | 1-85 |
| s34c | 60, 40, 1800, 180 (sky) | 1-50 |
| s36a | 500, 40, 1000, 360 (sky) | 1-99 |

Keep the others free of text.

## Assumed, not from the sources

- The forms of the chain tower, sea wall, town and dome, and the Genoese tower. Likenesses, not surveys.
- The brigantine's size, rig and lantern. Barbaro only calls her a brigantine.
- The rider's clothes and white horse; the beach and its slope. Mehmed is seen from behind or small, never close.
- The number of galleys in frame, and the liveries of the four ships.
- The ships' castles have a fighting step (0.55 m) so that the men show above the breastwork.

## For other shot files

- `build_rider.py`: `H.spawn(coll, "ride_walk"|"ride_wade"|"ride_idle", (x, y, z), heading=90, path=None, ground=None, who="sultan"|"guard", travel=True, start=1, phase=0, lod=0)`. Speeds 1.30 m/s (walk) and 0.80 m/s (wade). `ride_walk` was only seen in still poses; check it in motion in s57.
- `fast_sea` in `shots_sea.py` replaces the costly sea shader. `shots_haul.py` imports it.
- `build_ships.py` (haul): the bow anchors of the detailed round ship hang about 1 m clear of the hull. `shots_sea.py` corrects this only in its own process.
