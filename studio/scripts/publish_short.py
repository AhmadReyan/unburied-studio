"""Upload an approved episode to YouTube as a Short (YouTube Data API v3, videos.insert).

  studio\\.venv\\Scripts\\python.exe studio\\scripts\\publish_short.py <episode_dir> [--privacy private|public|unlisted]
                                                                    [--title "..."] [--dry-run]

Reads <ep>/out/episode.mp4, the title from <ep>/episode.json and the description from <ep>/caption.txt (Instagram
hashtags are kept; YouTube ignores extra ones). Runs the same ffprobe spec gate as publish_reel.py. Vertical video
under 3 minutes is classified as a Short by YouTube automatically. Records the link in <ep>/episode.json and
state.json. Default privacy is private until the API project passes YouTube's compliance audit (unaudited projects
have public uploads forced to private anyway); pass --privacy public once the audit email arrives.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from youtube_auth import load_credentials  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
STUDIO = SCRIPTS.parent
ROOT = STUDIO.parent
CATEGORY_EDUCATION = "27"


def spec_gate(video: Path) -> list[str]:
    sys.path.insert(0, str(SCRIPTS))
    try:
        from review_sheets import check_spec_gate  # type: ignore
        return check_spec_gate(video)
    except Exception:  # noqa: BLE001 - fall back to a minimal probe
        import subprocess
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height,pix_fmt", "-of", "json", str(video)], capture_output=True, text=True)
        s = json.loads(out.stdout or "{}").get("streams", [{}])[0]
        issues = []
        if (s.get("width"), s.get("height")) != (1080, 1920):
            issues.append(f"size {s.get('width')}x{s.get('height')} (expected 1080x1920)")
        if s.get("pix_fmt") != "yuv420p":
            issues.append(f"pix_fmt {s.get('pix_fmt')} (expected yuv420p)")
        return issues


def build_tags(caption: str) -> list[str]:
    tags = [w.lstrip("#") for w in caption.split() if w.startswith("#")]
    base = ["history", "science", "animation", "true story", "shorts"]
    seen, out = set(), []
    for t in base + tags:
        if t.lower() not in seen and len(t) <= 30:
            seen.add(t.lower())
            out.append(t)
    return out[:25]


def record(ep: Path, video_id: str, url: str, privacy: str) -> None:
    meta_file = ep / "episode.json"
    meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {}
    meta.setdefault("youtube", {}).update({"video_id": video_id, "url": url, "privacy": privacy,
                                           "posted_at": time.strftime("%Y-%m-%dT%H:%M")})
    meta_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    try:
        sys.path.insert(0, str(ROOT))
        from common import state_update  # type: ignore
        with state_update() as st:
            st.setdefault("youtube", {})[ep.name] = {"when": time.strftime("%Y-%m-%d %H:%M:%S"), "link": url,
                                                     "privacy": privacy}
    except Exception as exc:  # noqa: BLE001
        print(f"state.json not updated: {exc}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--privacy", default="private", choices=["private", "public", "unlisted"])
    ap.add_argument("--title")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # captions contain emoji; Windows console is cp1252
    ep = Path(args.episode).resolve()
    video = ep / "out" / "episode.mp4"
    if not video.exists():
        raise SystemExit(f"missing {video}")
    meta = json.loads((ep / "episode.json").read_text(encoding="utf-8")) if (ep / "episode.json").exists() else {}
    title = (args.title or meta.get("title") or ep.name)[:100]
    caption = (ep / "caption.txt").read_text(encoding="utf-8").strip() if (ep / "caption.txt").exists() else title
    description = caption[:5000]
    tags = build_tags(caption)
    if "fiction" in title.lower():  # an invented story must not carry the "true story" tag
        tags = [t for t in tags if t not in ("true story", "history")] + ["fiction"]

    issues = spec_gate(video)
    print(f"video: {video} ({video.stat().st_size / 1e6:.1f} MB)")
    print(f"title: {title}")
    print(f"privacy: {args.privacy} | category: {CATEGORY_EDUCATION} (Education) | tags: {', '.join(tags)}")
    if issues:
        print("SPEC GATE FAILED:", *issues, sep="\n  ")
        return 2
    print("spec gate: OK (1080x1920, yuv420p)")
    if args.dry_run:
        print("dry run; not uploading\n--- description ---\n" + description)
        return 0

    creds = load_credentials()
    if not creds:
        raise SystemExit("no YouTube token; run youtube_auth.py first")
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    body = {
        "snippet": {"title": title, "description": description, "tags": tags, "categoryId": CATEGORY_EDUCATION,
                    "defaultLanguage": "en", "defaultAudioLanguage": "en"},
        "status": {"privacyStatus": args.privacy, "selfDeclaredMadeForKids": False, "license": "youtube", "containsSyntheticMedia": True},
    }
    media = MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response, backoff = None, 2
    while response is None:
        try:
            status, response = req.next_chunk()
            if status:
                print(f"  uploaded {int(status.progress() * 100)}%", flush=True)
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504) and backoff < 120:
                print(f"  retry after {backoff}s: {e.resp.status}")
                time.sleep(backoff)
                backoff *= 2
            else:
                print(f"UPLOAD FAILED: {e}")
                return 3
    vid = response["id"]
    url = f"https://www.youtube.com/shorts/{vid}"
    record(ep, vid, url, args.privacy)
    print(f"PUBLISHED {url} (privacy={args.privacy})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
