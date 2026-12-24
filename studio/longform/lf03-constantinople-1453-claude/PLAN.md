# LF03 - Constantinople 1453 (Claude)
Sequel to LF02 (Varna): the 12-year-old sultan returns at 21. 16:9, 1920x1080, 30 fps, 10-13 min.
Reyan's decisions (2026-12-21): story = Constantinople 1453; about half the film (~6 min) is real Blender 3D
for the big scenes, the rest Remotion (maps, portraits, quotes); build with parallel agents.

## Look
Realistic miniature-diorama: real modelled geometry, low warm sun, long shadows, blue haze with distance. No flat maps
of tan ground, no labels covering figures, no placards standing in for armies.

## Technical contract
- Units: 1 Blender unit = 1 metre, Z up. Ground at the model's base is Z=0. X runs along the wall,
  -Y is outside (Ottoman side), +Y is the city.
- Use `blender/kit.py` (Mesh builder, materials, sky/sun/haze, camera, render). Do not edit it; report problems.
- Run Blender ONLY through `python blender/run_blender.py <script.py> [args]` (two-slot queue; the GPU has 2 GB).
- One script per model: `blender/build_<name>.py`, exposing `build(collection, **opts)` without side effects on import,
  and rendering previews only under `if __name__ == "__main__"`. Saves `models/<name>.blend`.
- Previews 960x540 to `review/<name>_*.png`. Target below 4 s per 1080p frame, under 1.5 M triangles, shared mesh data for repeats.
- Every dimension carries a comment with its source or "assumed". Disputed facts are marked as disputed.

## Gates before the full render
Fact-checked script -> model review -> one still per shot -> 10 s motion test -> Reyan's approval -> full render.
