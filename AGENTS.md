# Agents working in unburied-studio (Claude Code, Google Antigravity, humans)

This repo (`https://github.com/AhmadReyan/unburied-studio`, local path `C:\Users\riyan\unburied-studio`; legacy private backup at `C:\Users\riyan\qazi-reels`) produces 2.5D & cel-animated true-story Reels/Shorts for **Unburied** (`@qazikstan`). Two coding agents work here in turns on the same laptop, so:

1. Read `CLAUDE.md` (format, paths, hardware) and `studio/STUDIO_RULES.md` (house rules) before any episode work.
2. Read `studio/docs/PRODUCTION_PLAYBOOK.md` and `studio/docs/CEL_SHORTS_FORMAT.md`: the step-by-step method, the camera grammar, the gates, the faults already found and fixed, and the current quality baselines:
   - **Cel-Shorts baseline**: `studio/episodes/ep06-signalman-baboon-claude` **v1** (published 2026-12-15; note: **v2 UV warps were rejected by Reyan as bad — never use `cel_warp.py` warps**; use **HappyWan 1080p** via `fal.ai` instead!).
   - **2.5D Cutout baseline**: `studio/episodes/ep04-longitude-watch-agy` v2 (published 2026-12-11; previous floor `ep03-vasa-claude` v3).
   - **2.5D Neural Depth-Parallax + Procedural Audio baseline**: `studio/episodes/ep05-roman-concrete-agy` v2.
3. **HappyWan API (`fal.ai`) is live**: `FAL_KEY` is in `.env` (gitignored). `alibaba/happy-wan/image-to-video` runs at **`$0.025/sec` native 1080p** (`2–45s`) and accepts **both `start_image_url` and `end_image_url`** (ideal for animating `a → b` cel pose swaps!). Always test with `studio/scripts/generate_happywan.py <ep> --dry-run` first and confirm credits/scope with Reyan before spending.
4. Name your episode folder `epNN-<topic>-claude` (Claude Code) or `epNN-<topic>-agy` (Antigravity). The number may repeat when both producers make the same story. `studio/scripts/new_episode.py` does this for you.
5. Never install or scaffold anything twice: check the machine and the repo first (venv, Blender 5.3, Remotion node_modules, Kokoro model, Whisper cache, sets/props already built — reused in `unburied-studio` via directory junctions).
6. Before Reyan sees a cut, every gate in the playbook (spec, PNG motion, video motion, look, bitrate, sheets) must pass. Reyan judges by watching on a phone; motion smoothness is non-negotiable.
7. Publishing is Reyan's call. When told to publish: `publish_reel.py` (Instagram) and `publish_short.py --privacy private` (YouTube; Reyan flips it public). Record links in `episode.json`. Superseded Shorts: `youtube_delete.py`. Instagram media cannot be deleted through the API.
8. **NEVER commit secrets** (`.env`, `config.json`, `youtube secrets/`, `youtube_token.json`) — this repository is **PUBLIC** on GitHub!
9. When you learn something that changes the method, write it into the playbook (and `CLAUDE.md` if it is a hard rule), so the other producer picks it up.
