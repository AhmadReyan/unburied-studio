# Notes: haul (s01, s02, s03, s05b, s32, s61)

Frames are local, 1..F. No row direction asks for text except the end screen.

## Free areas (x, y, w, h in 1920x1080)

| Sub-shot | Text wanted | Free area | Local frames |
|---|---|---|---|
| s61c | end screen, held on the last frame | whole frame is calm; sky 0, 0, 1920, 200; open water 0, 420, 1920, 100 | 173 (hold) |
| s05b | none needed | 60, 40, 1800, 400 (sky) | 1-58 |
| s61a | none needed | 60, 40, 1800, 380 (sky) at frame 1, shrinking to y 40-130 at frame 200 | 1-200 |
| s32a | none needed | 500, 850, 850, 200 (grass) | 1-82 |

s01a, s02a-c, s03a-b, s61b: keep free of text.

## Not to scale, or assumed

- The hill is compressed: 600 m shore to shore, 52 m high. The Horn is 400 m wide here. Both are narrower than in life.
- The chain's floats and links are drawn 2.6 times life size, or they would be one pixel high at 400 m.
- Galata, the city shore and Hagia Sophia are simplified likenesses, not surveys.
- The number of ships, men and guard ships in frame is staging, not a claim.

## For other shot files

- `build_ships.py`: benches, rowing stroke (`stroke`, `animate_rowing` defaults, `OAR_POSES["catch"]`), bow shape and capstan bar length changed. `build_haul` has new optional arguments: relief, cape, sails, tackle, row_all.
- `build_rowers.py`: `crew_ship`, `add_drummer`, `capstan_crew`. Needs ships with separate oars, not `bank:`.
- `shots_haul.py` imports `fast_sea` from `shots_sea.py`. If that function changes, re-check s03 and s61.
