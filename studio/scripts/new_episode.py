"""Scaffold a new episode folder: new_episode.py <slug>[-claude|-agy] "<Title>"

Creates studio/episodes/<slug>/ with the paperwork the house rules require (script, sources, shot list,
acting lines, sound cues, caption) plus the working folders. Never overwrites existing files.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent

TEMPLATES = {
    "script.md": """# {title}

<!-- 130-150 spoken words, 50-59 s (never 60 s or more). Line 1 is the hook and makes a promise. Twist near second 40.
     Last line pays off the hook. Short sentences. [pause=0.3] marks a beat for the narrator. -->

""",
    "sources.md": """# Sources - {title}

<!-- One entry per factual claim in script.md: claim -> source URL. Reyan checks every link before voicing. -->

1. **Claim**: ... - https://
""",
    "shotlist.md": """# Shot list - {title}

<!-- One shot per idea, 1.5-3.0 s (45-90 frames at 30 fps). `words` = the first words of the shot as spoken
     in script.md (shotlist_timing.py snaps start frames to Whisper word timings).
     camera: framing + move + reason, e.g. "MS, push-in 1.00-1.05 (reveal the plaque)".
     character: "name: expression" (sprite <name>_<expression>.png), several separated by ";".
     prop: hero prop name (always real 3D). sound: physical event only, e.g. "wood knock". -->

| id | words | set | camera | character | prop | sound |
|----|-------|-----|--------|-----------|------|-------|
| 01 |       |     | MS, static | narrator: explain_wide | | |
""",
    "acting.md": """# Acting lines - {title}

<!-- One block per shot: thought -> anticipation -> action -> hold, in frames. No idle bounce.
     Every move starts with a look. Mouth swaps only on stressed words. -->

## SHOT 01
- thought:
- anticipation:
- action:
- hold:
""",
    "cues.md": """# Sound cues - {title}

<!-- frame = global frame (30 fps, same numbers as shots.json). file = path under studio/assets/sfx or
     `music:drop` to duck the music, `music:resolve` for the final-frame resolve. -->

| frame | file | gain_db | note |
|-------|------|---------|------|
""",
    "caption.txt": """{title}

Sources:
-

Animated in 3D with an AI narrator.
Music: "<Track>" Kevin MacLeod (incompetech.com), CC BY 4.0

#history #science #animation #didyouknow #truestory
""",
}


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    slug, title = sys.argv[1], " ".join(sys.argv[2:])
    # Two producers share this repo (docs/PRODUCTION_PLAYBOOK.md section 0): the slug ends in -claude or -agy so the
    # same episode number can exist twice. Claude Code is the default producer.
    producer = next((p for p in ("claude", "agy") if slug.endswith(f"-{p}")), None)
    if producer is None:
        producer, slug = "claude", f"{slug}-claude"
        print(f"slug has no producer suffix; using {slug}")
    ep = STUDIO / "episodes" / slug
    for d in ("audio", "captions", "characters/sprites", "renders", "out", "review"):
        (ep / d).mkdir(parents=True, exist_ok=True)
    for name, body in TEMPLATES.items():
        f = ep / name
        if not f.exists():
            f.write_text(body.format(title=title), encoding="utf-8")
    meta = ep / "episode.json"
    if not meta.exists():
        meta.write_text(json.dumps({
            "slug": slug, "title": title, "producer": producer, "status": "new", "created": date.today().isoformat(),
            "voice": "historian_uk", "music": "", "stress_words": [],
            "hours": {k: 0 for k in ("story", "sets", "characters", "animation", "voice", "sound", "review")},
            "posted": None,
        }, indent=2), encoding="utf-8")
    print(f"episode ready: {ep}")
    for f in sorted(p.relative_to(ep).as_posix() for p in ep.rglob("*") if p.is_file()):
        print("  ", f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
