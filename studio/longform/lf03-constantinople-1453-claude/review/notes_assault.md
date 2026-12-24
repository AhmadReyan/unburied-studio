# Assault group: notes (s40 s45 s46 s47 s48 s49 s51 s53 s54 s57)

Code: `blender/shots_assault.py`, `blender/build_soldiers.py`. Contact sheet: `review/sheet_shots_assault.png` (first, middle, last frame of every sub-shot).
Film frame = row start + sub-shot offset + local frame - 1.

## Cues for sound (film frames)

| Event | Film frame | Sub-shot, local frame |
|---|---|---|
| Miners' picks at work | 12632 to 12980 | s40a to s40c |
| Fire takes the gallery | 13077, grows until about 13130 | s40e 1 to 54 |
| First torch lights | 14874, full by 14879 | s45a 9 to 14 |
| Torches spread along the line | 14917, most of the line lit by about 15020 | s45a 52 to 155 |
| First wave runs in with ladders | 15055 | s46a 1 |
| Ladders up, men climb | 15209 | s46b 1 |
| First wave runs back | 15314 | s46c 1 |
| Stones carried up the stair | 15456 | s47b 1 |
| Stones thrown from the battlements | 15556 to 15653, one every few frames | s47c |
| Janissaries march in step | 15654 | s48a 1 |
| **Great gun fires (flash)** | **15848** | s48b 63 = row frame 194 |
| Janissaries come out of the smoke | 15870, clear of it by about 15900 | s48c 1 to 31 |
| **The armoured man is hit, the fall starts** | **16242** | s49c 75 |
| He is on the ground | about 16268 | s49c 101 |
| Men close in round him | 16253 to 16259 | s49c 86 to 92 |
| **Inner gate starts to open** | **16899** | s51b 18 |
| First light between the leaves | 16901 | s51b 20 |
| Gate fully open | 16947 | s51b 66 |
| Men run to the gate | 16954 | s51c 1 |
| The mass pours through the breach | 17574 | s53b 1 |

## On-screen text

No row in this group asks for text, so no area is reserved. s45 runs under a letterbox: the first torch and the lit line stay inside the middle 800 px.

## Shown but assumed

- Defenders stand on a fighting step 1.25 m high behind the stockade.
- Dress of the engineer, the women and children and the torch bearers; torches on poles; oil lamps in the mines.
- The armour of the wounded man in s49 and s51, and the open yard before the inner gate as the place of the fall. Nobody is named on screen.
- The number of men in every crowd is a picture, not a count.
- s57: the domes in the haze are generic, no particular building.
- s54 identifies no body: only shields, helmets, weapons and banners lie near the camera; a few fallen men are far off in haze (s54a).
- s40e shows fire in an empty gallery. No person is in the picture.

## Mirrored letters

The four-B banner shows its back to the camera in some shots, so the letters read reversed there, as on real cloth.

## For the final render

- **Check for lost frames.** At 12:48 the GPU driver reset during one of my test runs (`VK_ERROR_DEVICE_LOST`). Blender went on saving PNG files with wrong pictures, then hung. `anim` skips any file over 20 kB, so such frames would stay in the film. After each sub-shot search the Blender output for `DEVICE_LOST`; if it is there, delete the frames written after it and run `anim` again. `run_blender.py` prints only the last 60 lines of a good run, so the message can be cut off.
- Torch shadows are off in s45 to s48: one shadow-casting torch in a crowd cost 15 to 30 s a frame. Moonlight still casts shadows, except in s45.

## Faces without beard and moustache (for the guns and walls agents)

`build_soldiers.py` has a switch, `S.CLEAN_SHAVEN`. It is an empty set, so by default every face is as before. No signature changed. A figure in the set gets a plain mouth instead of the moustache, and no beard.

Put one of these lines at the start of the shot function, before the first `S.spawn`, `S.crowd`, `S.ranks` or `S.bake` that uses the figure:

```python
S.CLEAN_SHAVEN.add("woman")                       # every variant of a kind
S.CLEAN_SHAVEN.update({("folk", 1), ("folk", 5)})   # guns, s27: woman and old woman only
```

- An entry is a kind (`"woman"`) or a pair (`("folk", 1)`). Clean and bearded versions have separate caches and object names, so both can be in one scene.
- The set lasts until Blender quits, so it also applies to later shots in the same run. Set it in every shot that needs it; to undo it use `S.CLEAN_SHAVEN.discard("woman")`.
- `shots_guns.py` already swaps the moustache for a mouth on folk 1 to 5 in its own `_man2`. That still works without the switch, so s27 needs no change. The switch is the simpler way if that patch is ever removed. It does not touch the grey beards of folk 2 and 3, which `_hat2` draws.
- `shots_walls.py` uses `"woman"` and does not set the switch itself, so it needs the first line.
- Used in s47b. Check still: `review/shots/check_women_faces.png` (from the left: default woman, two clean women, default azap).

## Round 2 changes (frame counts unchanged)

- s40a to s40e: longer lenses, closer cameras, a faint cool and warm fill on the soil. s40a starts on the lit walls with the cut below. It is a travel down, so its tunnels reach about half the frame height only at the end.
- s40e: flames start on the floor; some used to hang in the air.
- s46a, s46c: cool edge light on men and ladders only, no new shadow-casting lamps.
- s47b: women without moustaches.
- s48b: fewer smoke cards and simpler noise after the flash.
- s54b: new light. A warm shadow-casting spot behind the open gate rakes over the road, with more gear near the camera. No body.
- s54c: the white V marks were the feathers of arrows stuck in the ground. Those arrows are gone.
