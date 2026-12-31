"""Posts every short that has out/ig_ready and no out/ig_done.txt to Instagram, once each. One temporary web link (trycloudflare) serves all
waiting shorts. A new link is asked for only every 25 minutes (the free service answers 429 when asked too often) and is held for 12 minutes,
because many names come alive late or never; until a link works nothing is sent. An error from Instagram itself blocks that short
(out/ig_blocked.txt) and stops the queue until somebody has looked. --test: list what would be posted, no link, nothing sent."""
import json, os, re, shutil, sys, time
from pathlib import Path
EP = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(EP.parents[1]))
from studio.scripts import publish_reel as P
OUT = Path(__file__).with_name("out"); LOG = OUT / "ig_tries.log"; SHARE = OUT / "ig_share"; end = time.time() + 14 * 3600; start_tunnel = P._start_ephemeral_tunnel
class Keep:  # the uploader closes its link after each short; the shared one stays open
    def terminate(self): pass
    def shutdown(self): pass
def log(*a):
    with LOG.open("a", encoding="utf8") as f: print(time.strftime("%H:%M:%S"), *a, file=f)
def waiting(): return [e for e in sorted(EP.glob("ep1[2-6]-*-short-claude")) if (e / "out/ig_ready").exists() and not (e / "out/ig_done.txt").exists() and not (e / "out/ig_blocked.txt").exists()]
def share(todo):  # only the finished videos and covers can be reached through the link
    for e in todo:
        d = SHARE / e.name[:4]; d.mkdir(parents=True, exist_ok=True)
        for f in ("episode_ig.mp4", "cover.jpg"): shutil.copy2(e / "out" / f, d / f)
def post(e, url):
    P._start_ephemeral_tunnel = lambda *_: (f"{url}/{e.name[:4]}", Keep(), Keep())
    try: link = P.publish_with_existing_token(SHARE / e.name[:4] / "episode_ig.mp4", (e / "caption_instagram.txt").read_text(encoding="utf8").strip(), SHARE / e.name[:4] / "cover.jpg")
    except BaseException as x:
        (e / "out/ig_blocked.txt").write_text(re.sub(r"(access_token=)[^&\s]+", r"\1***", f"{type(x).__name__}: {x}")[:1500], encoding="utf8"); log(e.name, "BLOCKED, see ig_blocked.txt"); raise SystemExit(f"BLOCKED {e.name}")
    (e / "out/ig_done.txt").write_text(link); d = json.loads((e / "episode.json").read_text(encoding="utf8")); d["instagram"] = {"url": link, "posted_at": time.strftime("%Y-%m-%dT%H:%M")}
    (e / "episode.json").write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf8"); log(e.name, "POSTED", link)
if "--test" in sys.argv:
    share(waiting())
    for e in waiting(): print(e.name, P.check_spec_gate(SHARE / e.name[:4] / "episode_ig.mp4") or "spec OK", len((e / "caption_instagram.txt").read_text(encoding="utf8")))
    sys.exit()
time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 0)
while (todo := waiting()) and time.time() < end:
    t0 = time.time(); share(todo)
    try: url, httpd, proc = start_tunnel(SHARE, 720)
    except RuntimeError as x: log("no working link, nothing sent:", str(x)[:60])
    else:
        try:
            log("link works, posting", len(todo))
            for e in todo: post(e, url)
        finally: proc.terminate(); httpd.shutdown()
        continue
    time.sleep(max(0, 1500 - (time.time() - t0)))
print("ALL POSTED" if not waiting() else "time is over")
