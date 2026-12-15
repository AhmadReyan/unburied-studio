"""Run the back half of the pipeline unattended: render -> compose -> review/spec gate -> publish.

  finish_episode.py <episode_dir> [--samples 10] [--step 2] [--no-raytrace] [--no-publish]

Meant to be launched as a detached process so a long render survives the editor session. Every stage logs to
<ep>/out/finish.log; publishing uses <ep>/caption.txt and records the permalink in episode.json.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PY = sys.executable


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--samples", default="10")
    ap.add_argument("--step", default="2")
    ap.add_argument("--no-raytrace", action="store_true")
    ap.add_argument("--no-publish", action="store_true")
    ap.add_argument("--youtube", default="private", choices=["private", "public", "unlisted", "skip"],
                    help="also upload to YouTube Shorts with this privacy (private until the API audit passes)")
    args = ap.parse_args()
    ep = Path(args.episode).resolve()
    log = open(ep / "out" / "finish.log", "a", encoding="utf-8", buffering=1)

    def run(name: str, cmd: list[str]) -> int:
        log.write(f"\n===== {time.strftime('%H:%M:%S')} {name}: {' '.join(cmd[1:])}\n")
        r = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        log.write(f"===== {name} rc={r.returncode}\n")
        return r.returncode

    render = [PY, str(SCRIPTS / "render.py"), str(ep), "--samples", args.samples, "--step", args.step]
    if args.no_raytrace:
        render.append("--no-raytrace")
    for attempt in range(3):  # resumable: a crash just restarts where it stopped
        if run(f"render (attempt {attempt + 1})", render) == 0 and (ep / "out" / "picture.mp4").exists():
            break
    else:
        log.write("RENDER FAILED after 3 attempts\n")
        return 1
    ok = False
    for attempt, extra in enumerate(([], ["--gl", "swangle"], ["--gl", "swangle", "--concurrency", "1"])):
        if run(f"compose (attempt {attempt + 1})", [PY, str(SCRIPTS / "compose.py"), str(ep), *extra]) == 0:
            ok = True
            break
        time.sleep(20)
    if not ok:
        log.write("COMPOSE FAILED after 3 attempts\n")
        return 2
    if run("review", [PY, str(SCRIPTS / "review_sheets.py"), str(ep / "out" / "episode.mp4")]):
        log.write("SPEC GATE FAILED; not publishing\n")
        return 3
    if args.no_publish:
        log.write("READY (publish skipped)\n")
        return 0
    rc = run("publish", [PY, str(SCRIPTS / "publish_reel.py"), str(ep / "out" / "episode.mp4"), "--caption-file", str(ep / "caption.txt")])
    log.write("PUBLISHED\n" if rc == 0 else f"PUBLISH FAILED rc={rc}\n")
    if args.youtube != "skip":
        yt = run("youtube", [PY, str(SCRIPTS / "publish_short.py"), str(ep), "--privacy", args.youtube])
        log.write("YOUTUBE OK\n" if yt == 0 else f"YOUTUBE FAILED rc={yt} (Instagram result above stands)\n")
    return rc


if __name__ == "__main__":
    sys.exit(main())
