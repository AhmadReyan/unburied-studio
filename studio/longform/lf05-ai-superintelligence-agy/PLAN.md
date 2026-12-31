# LF05: They Tested If AI Would Let a Man Die. Most Did.

7:36 (13668 frames, 455.6 s; version 2), 1920x1080, 30 fps. 59 rows, 76 Blender sub-shots, the rest Remotion cards. The first Antigravity plan is in `draft_agy/PLAN.md`.

| Part | File | State on 29 December 2026 |
|---|---|---|
| Script and facts | `script.md`, `sources.md` | locked, checked |
| Voice | `audio/voice.wav`, `audio/timeline.json` | locked (ElevenLabs: David, Nella, Josh) |
| 3D | `blender/`, `render_3d.py` | all 76 sub-shots finished and checked |
| Cards | `../../remotion/src/aether/` | finished |
| Sound | `build_mix.py --final` -> `audio/master.wav` | finished, all gates passed |
| Film | `render_full.py render` -> `out/episode.mp4` | see `out/render_full.log` |
| Thumbnails | `blender/thumbs.py`, `make_thumbnail.py` -> `thumbnails/` | three options, one to choose |
| Captions, description | `captions.srt`, `description.txt` | finished |

Not to be uploaded, committed or pushed before Reyan has watched the finished film and approved it.
ElevenLabs voices need the paid plan before the film is public.

## Lessons
- An overloaded graphics card saves washed-out or nearly empty frames without an error, in the first or in the second render. Correct frames are identical in two renders. Compare all versions with the neighbours, never keep the newest blindly.
- One Blender on the card at a time. Keep the charger in: on battery the laptop sleeps after three minutes.
- Before the full render, measure every arm and hand for jumps of one frame (poses that switch the contact with the glass do this), and look at close-ups of hands that hold something.

## Final cut, 30 Dec 2026
- `out/episode.mp4` is finished and passes all checks. Waiting for approval; not uploaded, not committed.
- Lesson: a card was blank for 1-3 frames when it appeared, because `delayRender` was called in `useEffect` (too late) and `continueRender` ran before the canvas was redrawn. Fix in `look.tsx`: `useLayoutEffect` + `flushSync`. Stills never show this; run `qc.py pops` and compare the first frames of every card in the assembled film.
