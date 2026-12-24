"""Upload an approved 16:9 long-form YouTube documentary (YouTube Data API v3, videos.insert + thumbnails.set + captions.insert).

Usage:
  studio\\.venv\\Scripts\\python.exe studio\\scripts\\publish_longform_youtube.py <episode_dir> [--privacy private|public|unlisted] [--video out/episode_v2.mp4] [--dry-run]

Reads:
  <ep>/<final.file in episode.json>, else <ep>/out/episode.mp4   (1920x1080, yuv420p, tv, bt709)
  <ep>/episode.json      (title, tags)
  <ep>/description.txt   (description with 0:00 YouTube chapters & sources)
  <ep>/thumbnail.png     (auto-compressed to <1.8 MB JPEG for thumbnails.set)
  <ep>/captions.srt      (optional English subtitle track)
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from youtube_auth import load_credentials  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
STUDIO = SCRIPTS.parent
ROOT = STUDIO.parent
CATEGORY_EDUCATION = "27"


def find_ffprobe() -> str:
    cfg = ROOT / "config.json"
    if cfg.exists():
        d = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if d and (Path(d) / "ffprobe.exe").exists():
            return str(Path(d) / "ffprobe.exe")
    return "ffprobe"


def spec_gate_16x9(video: Path) -> list[str]:
    out = subprocess.check_output(
        [find_ffprobe(), "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
        text=True,
    )
    info = json.loads(out)
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    issues = []
    if not v:
        return ["missing video stream"]
    if not a:
        issues.append("missing audio stream")
    if (v.get("width"), v.get("height")) != (1920, 1080):
        issues.append(f"size {v.get('width')}x{v.get('height')} (expected 1920x1080)")
    if v.get("pix_fmt") != "yuv420p":
        issues.append(f"pix_fmt {v.get('pix_fmt')} (expected yuv420p)")
    if v.get("color_range") not in ("tv", None):
        issues.append(f"color_range {v.get('color_range')} (expected tv)")
    return issues


def make_thumb_jpg(src: Path, dst: Path) -> Path:
    im = Image.open(src).convert("RGB")
    if im.size != (1280, 720):
        im = im.resize((1280, 720), Image.Resampling.LANCZOS)
    for q in (94, 90, 85, 80):
        im.save(dst, format="JPEG", quality=q, optimize=True)
        if dst.stat().st_size < 1_800_000:
            return dst
    return dst


def record(ep: Path, video_id: str, url: str, privacy: str, thumb_ok: bool, captions_ok: bool) -> None:
    meta_file = ep / "episode.json"
    meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {}
    meta.setdefault("youtube", {}).update({
        "video_id": video_id,
        "url": url,
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "privacy": privacy,
        "thumbnail_uploaded": thumb_ok,
        "captions_uploaded": captions_ok,
        "posted_at": time.strftime("%Y-%m-%dT%H:%M"),
    })
    meta["status"] = "published_private" if privacy == "private" else "published"
    meta_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    try:
        sys.path.insert(0, str(ROOT))
        from common import state_update  # type: ignore
        with state_update() as st:
            st.setdefault("youtube", {})[ep.name] = {
                "when": time.strftime("%Y-%m-%d %H:%M:%S"),
                "link": url,
                "privacy": privacy,
            }
    except Exception as exc:  # noqa: BLE001
        print(f"state.json not updated: {exc}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    ap.add_argument("--privacy", default="private", choices=["private", "public", "unlisted"])
    ap.add_argument("--title", default=None)
    ap.add_argument("--video", default=None, help="video path relative to the episode folder (default: final.file in episode.json, else out/episode.mp4)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ep = args.episode.resolve()
    meta = json.loads((ep / "episode.json").read_text(encoding="utf-8")) if (ep / "episode.json").exists() else {}
    # The approved cut may be a later version than out/episode.mp4 (LF03: episode_v2.mp4).
    video = ep / (args.video or (meta.get("final") or {}).get("file") or "out/episode.mp4")
    if not video.exists():
        raise SystemExit(f"missing {video}")

    title = (args.title or meta.get("title") or ep.name)[:100]
    desc_path = ep / "description.txt"
    description = desc_path.read_text(encoding="utf-8").strip()[:5000] if desc_path.exists() else title
    tags = [t[:30] for t in meta.get("tags", [])][:25]
    thumb = ep / "thumbnail.png"
    srt = ep / "captions.srt"

    issues = spec_gate_16x9(video)
    print(f"video: {video} ({video.stat().st_size / 1e6:.1f} MB)")
    print(f"title: {title}")
    print(f"privacy: {args.privacy} | category: {CATEGORY_EDUCATION} | tags: {len(tags)} | thumb: {thumb.exists()} | srt: {srt.exists()}")
    if issues:
        print("SPEC GATE FAILED:", *issues, sep="\n  ")
        return 2
    print("spec gate: OK (1920x1080, yuv420p, tv)")
    if args.dry_run:
        print("dry run; not uploading")
        return 0

    creds = load_credentials()
    if not creds:
        raise SystemExit("no YouTube token; run youtube_auth.py first")

    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": CATEGORY_EDUCATION,
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": args.privacy,
            "selfDeclaredMadeForKids": False,
            "license": "youtube",
            "containsSyntheticMedia": True,
        },
    }
    media = MediaFileUpload(str(video), mimetype="video/mp4", chunksize=16 * 1024 * 1024, resumable=True)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response, backoff = None, 2
    while response is None:
        try:
            status, response = req.next_chunk()
            if status:
                print(f"  uploaded {int(status.progress() * 100)}%", flush=True)
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504) and backoff < 120:
                print(f"  retry after {backoff}s: {e.resp.status}", flush=True)
                time.sleep(backoff)
                backoff *= 2
            else:
                print(f"UPLOAD FAILED: {e}")
                return 3

    vid = response["id"]
    url = f"https://www.youtube.com/watch?v={vid}"
    print(f"VIDEO_UPLOADED {url} (privacy={args.privacy})", flush=True)

    # Upload custom thumbnail (<2 MB JPEG)
    thumb_ok = False
    if thumb.exists():
        jpg = ep / "out" / "_thumb_upload.jpg"
        try:
            make_thumb_jpg(thumb, jpg)
            t_media = MediaFileUpload(str(jpg), mimetype="image/jpeg")
            youtube.thumbnails().set(videoId=vid, media_body=t_media).execute()
            thumb_ok = True
            print(f"THUMBNAIL_OK ({jpg.stat().st_size / 1024:.0f} KB)", flush=True)
            del t_media
        except Exception as e:
            print(f"THUMBNAIL_WARN (set manually in Studio): {e}", flush=True)
        finally:
            try:
                jpg.unlink(missing_ok=True)
            except OSError:
                pass

    # Upload English captions.srt (optional; requires force-ssl scope)
    captions_ok = False
    if srt.exists():
        try:
            c_body = {"snippet": {"videoId": vid, "language": "en", "name": "English", "isDraft": False}}
            c_media = MediaFileUpload(str(srt), mimetype="application/octet-stream")
            youtube.captions().insert(part="snippet", body=c_body, media_body=c_media).execute()
            captions_ok = True
            print("CAPTIONS_OK (English SRT uploaded)", flush=True)
        except Exception as e:
            print(f"CAPTIONS_WARN (upload captions.srt in Studio if needed): {e}", flush=True)

    record(ep, vid, url, args.privacy, thumb_ok, captions_ok)
    print(f"PUBLISHED_LONGFORM {url} | studio=https://studio.youtube.com/video/{vid}/edit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
