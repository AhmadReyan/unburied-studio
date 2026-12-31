# Notes of the cast agent: s03 s13 s14 s19 s24 s31 s32 s50 s59 s61

Files: `blender/build_cast.py` (people), `blender/shots_cast.py` (shots). Pictures: `review/sheet_shots_cast.png` (first, middle, last frame of each sub-shot). Frames count from the first frame of the sub-shot; FILM frames are marked. s/frame = 1080p, 12 samples, two frames of the last run. The other Blender slot was often busy, so none of these times was measured alone. (*) s03 was timed before the hidden hair under the cap was removed; s13a was not timed again.

| Sub-shot | Film frames | Length | s/frame | Picture | Light | Camera height | Lens |
|---|---|---|---|---|---|---|---|
| s03 | 693-932 | 240 | 6.6-6.7 (*) | Vlad as a black shape, a man carries a torch past behind him | one torch, then almost dark | eye | 42 |
| s13a | 3928-4031 | 104 | 3.5-3.6 | over Vlad's shoulder: the envoy unrolls the paper | candles in a deep hall | eye, seated | 50 |
| s13b | 4032-4097 | 66 | 4.6-5.7 | Vlad's hand grips his knee | low side light | above the hand | 66 |
| s13c | 4098-4203 | 106 | 4.2-5.1 | first sight of the face: he looks up | candle from the right | a little under the eye | 82 |
| s14 | 4204-4499 | 296 | 4.7-6.5 | close on Vlad, two small shadows on the wall | candle from the left, cool edge | a little over the eye | 88 |
| s19 | 5961-6133 | 173 | 2.2-3.4 | Vlad at a table with one candle | one candle, black room | eye, seated | 56 |
| s24a | 6867-6999 | 133 | 3.5-4.4 | janissary at a fire outside the picture, lit tents | fire from the right, night | low, 1 m | 54 |
| s24b | 7000-7182 | 183 | 3.0-3.4 | the same man close, looks up at the end | fire from below left | eye | 74 |
| s31 | 8994-9057 | 64 | 4.6-4.9 | four sentries before the dark wood | last light, two cool rim lamps on the men only | 1.25 m | 38 |
| s32 | 9058-9200 | 143 | 3.2-3.3 | the same janissary on watch | lamp from below, cold edge | eye | 66 |
| s50a | 14730-14777 | 48 | 2.6-3.1 | young janissary stops breathing | grey fog | under the eye | 92 |
| s50b | 14778-14821 | 44 | 2.4 | bearded soldier blinks and looks down | grey fog | eye | 86 |
| s50c | 14822-14863 | 42 | 2.7-2.9 | the janissary of s24 and s32 keeps staring | grey fog | under the eye | 98 |
| s50d | 14864-14906 | 43 | 2.3-2.7 | old soldier, the field in the fog behind him | grey fog | eye | 70 |
| s59 | 17281-17423 | 143 | 5.7-5.9 | the old man looks past the camera, then turns to the banner (profile) | soft morning, place of s58 | eye | 78 |
| s61a | 17899-18048 | 150 | 1.9-4.5 | Vlad and four riders on a ridge | dusk, dark against the sky | low, from below | 46 |
| s61b | 18049-18132 | 84 | 6.8-6.9 | Vlad close; behind him a rider turns and goes | dusk, soft key from the front left, warm edge | a little under the eye | 58 |

## Free areas for words (x, y, w, h in 1920x1080), whole sub-shot unless a range is given
- s03: 96, 60, 800, 900 from sub-shot frame 145. Before that the torch bearer crosses it (about frames 1-80).
- s13a: tag 90, 70, 810, 120 is clear. Title 80, 780, 920, 230 covers chairs and floor on the left; from x 830 it touches the envoy's robe. Keep the words left of x 800 or use a dark band.
- s14: 1100, 60, 760, 540 from frame 150. Before that the shadows are there.
- s19: 96, 190, 904, 690 is black. 1080, 975, 744, 45 lies on the table and his hands, quiet but not empty.
- s24a: tag 90, 70, 810, 120 crosses the top of a lit tent (tag right: 1200, 40, 640, 130 is dark sky). Title 80, 780, 900, 230 is black.
- s24b: 60, 600, 900, 200 is dark ground.
- s32: 96, 190, 904, 690 is dark ground and forest.
- s50a-c: plain fog left or right of the head. I suggest no words here.
- s59: 1000, 60, 860, 160, sky.
- s61a: 100, 60, 1720, 350, sky. s61b: 60, 60, 900, 330, sky.

## FILM frames of events for sound
- s03: torch passes from the left edge to the right edge 693-830, closest to Vlad at 785. Slow steps on earth, soft flame breath (no crackle).
- s13a: paper unrolls 3941-3997. s13b: hand closes 4055-4077, cloth only. s13c: he looks up 4113-4143.
- s14: shadows fade in 4246-4277 and out 4315-4349. No sound.
- s24b: he looks up 7127-7165.
- s50: cuts at 14778, 14822, 14864. The breath of the first man stops at 14746.
- s59: his head turns from the hills to the banner 17330-17358. Light cloth in the wind.
- s61b: horse turns 18049-18083, walks out of the picture 18084-18128. Hooves on dry ground, going away.

## For the other agents
- s03: the outline of the country is NOT in Blender. It is left to Remotion, on the dark left side from FILM frame 838.
- s59 uses `family_camp(queue=True)`; the crowd copy of the old man is left out because he is the hero here. I added a standard bearer at about x -9.1, y 27.8. s58 does not have him, so s58a may look different there.
- Hands in `build_cast.py` now have rounder knuckles when closed. Everybody who uses `C.hero` or `C.spawn` gets this at the next render.

## Vlad's head
- `VLAD_HEAD = 3` in `build_cast.py` is the new head; `VLAD_HEAD = 2` gives the old one (vertices, colours and lids compared: identical). It passed the coordinator's review. Reyan has NOT approved it yet.
- All shots that call `C.hero(..., "vlad", ...)` get it. Names and arguments of the public functions are unchanged. Proof with another agent's shot: `review/cast/check3_s35a_0030.png` and `_0100.png` (3.1-4.5 s).
- Close check: 24 frames in a row at 1080p, one full blink and one eye turn, `out/low/vlad_blink/`. No lash or lid pokes through.
- The head cache now notices every change of the head code. Before, a change inside `_head` could load an old head.

## Checks and weak points
- Movement: previews of every second frame, `out/low/<sub-shot>.mp4` (480x270, 15 fps), all made again on 2026-12-24. They were checked as strips of still frames and by frame differences, not watched as running video. No jumps found; the small brightness steps in s03 are the torch flicker.
- No VK_ERROR_DEVICE_LOST in the logs of runs m1 to m8, vt1 to vt4 and s35 a-c.
- Over the 5 s aim in one or both frames: s03, s13b, s13c, s14, s59, s61b. s61b is just under the 7 s limit.
- Hairline: softer, but in a very close view the short hairs at the temples still show as small teeth.
- s31: the men now stand out from the trees, but the picture is still dark and the wood is still leafy at the top.
- s59: the boy's neck is one colour now; a small step under the back of his head is left.
- s13c: the red hanging is very dark, its folds hardly show.
- s61a: the riders hardly move; Vlad's face cannot be read there.

## Sources and credits
- Everything here is modelled in code. No downloaded pictures or models in these shots.
- INFERRED: the envoy, the faces of all soldiers and of the old man, the hall, the table, the rider who leaves. Vlad follows Bishop Modrussa's words; no portrait was copied. Radu is not in these rows.
