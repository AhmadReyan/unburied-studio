# H4 hero prop (`props/h4.blend`)

Build: `blender -b --python props/build_h4.py` (calls `props/h4_textures.py` with the venv python, packs the PNGs).
Review: `blender -b --python props/h4_turntable.py -- --variant <v> [--hero] [--bluecheck]` -> `episodes/ep04-longitude-watch-claude/review/`.
Geometry: `props/h4_geom.py` (lathe-lofted case/bezel/back/dial/crystal/dome, extruded hand/wheel/cock outlines).

## Frame and scale
- True size in metres: dial 0.102 m, case 0.1245 m wide (0.126 with the side ear), 0.165 m tall with the bow, 0.028 m thick.
- Watch pivot = case centre on the dial plane. Dial faces **-Y** (camera side), bow **+Z**, back **+Y**.
- `h3` pivot = base centre (z = 0 at the bottom of its wooden base).
- Recommended prop scale: `*8..*12` in prop-only rows (`*10` = a 1.65 m tall watch; hands 12 mm wide minimum);
  `*1.5` beside a cut-out hand (watch ~0.25 m tall). `h3` is already about the real size (0.6 m), so use `*1` next
  to characters and `*1.5..*2` in the H3-to-H4 size-reveal dolly so the scaled watch beside it still reads.
- `museum`: the plinth bottom is at z = -0.146 (x scale), so place it with `@x,y,0.146*scale` to stand on the floor.
- Default variant for build_scene is `closed` (alphabetical first).

## Variants, parts, bbox, faces (evaluated, bevels included)
| variant | parts (`h4__<variant>_<part>`) | bbox min .. max (m) | faces |
|---|---|---|---|
| closed | case, bow, dial, crystal, hand_h, hand_m, hand_s, caseback | (-0.063, -0.006, -0.063) .. (0.062, 0.024, 0.103) | 16,100 |
| open | as closed but `lid` (open at rest) + movement, balance, wheel_1, wheel_2, wheel_3, pallets | (-0.063, -0.006, -0.113) .. (0.062, 0.130, 0.103) | 35,432 |
| h5 | as closed, plain dial (no flowers) | same as closed | 16,100 |
| museum | closed + dome, plinth (with velvet cradle), label | (-0.12, -0.09, -0.146) .. (0.12, 0.108, 0.142) | 18,134 |
| h3 | base, frame, dial, hand_h, hand_m, balance, balance2, links, wheel_1, wheel_2, wheel_3 | (-0.195, -0.145, 0) .. (0.195, 0.145, 0.599) | 4,884 |

## Animatable parts and axes (for the `tick` token)
All rotate about their own LOCAL axis. Each object origin is its pivot. Parts are unparented, and build_scene parents them to the prop root.
| part | pivot (m, prop space) | axis | rest | notes |
|---|---|---|---|---|
| `_hand_h` | (0, -0.00073, 0) | rotation_euler.y | 304.3 deg (10:08:37) | + = clockwise seen from the front (-Y) |
| `_hand_m` | (0, -0.00143, 0) | rotation_euler.y | 51.7 deg | + = clockwise |
| `_hand_s` | (0, -0.00213, 0) | rotation_euler.y | 222 deg | centre seconds (as on H4); step +6 deg every 6 frames, CONSTANT keys |
| `_balance` (open) | (0.008, 0.0158, 0.012) | rotation_euler.y | 0 | 3 arms; +-110 deg, 12-frame sine |
| `_wheel_1/2/3` (open) | (-0.026, 0.0144, -0.022) / (-0.036, 0.0144, 0.008) / (-0.008, 0.0144, -0.038) | rotation_euler.y | 0 | creep, e.g. +0.5 / -1.2 / +3 deg per frame (wheel_3 = escape wheel) |
| `_lid` (open) | hinge (0, 0.01395, -0.06175), bottom edge | rotation_euler.x | **-110 deg (open)** | 0 = shut, negative opens (swings back and down). To animate: key 0 then ease to -1.92 rad with a 2-frame overshoot to about -1.99 rad |
| `_balance`, `_balance2` (h3) | (-0.085, -0.06, 0.445) / (0.085, -0.06, 0.445) | rotation_euler.y | 0 | counter-swing: balance2 = -balance, period 60 f |
| `_wheel_1/2/3` (h3) | (0, 0.023, 0.47) / (0, 0.023, 0.355) / (0.118, 0.023, 0.335) | rotation_euler.y | 0 | creep |
| `_bow` | (0, 0.0045, 0.068) | rotation_euler.x | 0 | can flop forward/back on its collar pivots |
Keyframe these parts directly (rotation_euler index 1 for Y, index 0 for X). Do not key the prop root for them.

## Materials and checks
- Silver: albedo (0.93, 0.865, 0.74), roughness 0.20-0.245 with wear noise, tarnished patches (0.89, 0.82, 0.69).
  This is warmer than the planned (0.93, 0.89, 0.82): that value failed the blue-cast check (B-R +3.25 with sky + sun).
- Enamel dial: texture base linear (0.92, 0.88, 0.74), a warm old-enamel off-white, never pure white; roughness 0.16.
- Blued steel (0.035, 0.05, 0.14), roughness 0.22. Gilt: frosted engraved plate (0.86, 0.60, 0.25, roughness 0.48) with
  polished wheels, cock and bridges (1.0, 0.80, 0.46, roughness 0.16). Pallet glints: red with emission 3.
- Glass (crystal, dome): transparent + glossy mixed by facing, BLENDED, no ray tracing, shadows off.
- Blue-cast check (`--bluecheck`, closed variant, plain sky (0.42, 0.46, 0.52) strength 1, AgX, prop alpha mask,
  front/3q/side): mean(B) - mean(R) = **-1.62** (0-255) with the white sun; **+0.12** with sky only (neutral).
- Tick test (open variant at *10, 24 frames at 25 %, 16 samples, seconds step and balance sine as above):
  motion_check `MOTION_OK flicker_frames=0`, unintended duplicates 0.
- Hands are at least 1.2 mm wide along their shafts (only the points taper). All flat parts carry angle-limited bevels. Lathe parts have rounded profiles.
- Without ray tracing, silver only reflects the world. In a set with a flat world colour, give the hero rows a warm
  rim or specular card light so the case does not go flat grey.
