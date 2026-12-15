"""Delete a superseded YouTube Short.

  studio\.venv\Scripts\python.exe studio\scripts\youtube_delete.py <video_id_or_url> [--yes]

Needs a token with the youtube.force-ssl scope: run `youtube_auth.py --full` once (browser consent) if the
saved token was made with the upload-only scope. Prints the video title first and asks for --yes.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from youtube_auth import load_credentials  # noqa: E402


def video_id(arg: str) -> str:
    m = re.search(r"(?:shorts/|v=|youtu\.be/)([A-Za-z0-9_-]{11})", arg)
    return m.group(1) if m else arg


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--yes", action="store_true", help="actually delete (otherwise only prints the title)")
    args = ap.parse_args()
    vid = video_id(args.video)
    creds = load_credentials()
    if not creds:
        raise SystemExit("no YouTube token; run youtube_auth.py --full")
    if "https://www.googleapis.com/auth/youtube.force-ssl" not in (creds.scopes or []):
        raise SystemExit("token lacks youtube.force-ssl; run youtube_auth.py --full and grant the consent screen")
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError

    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    resp = yt.videos().list(part="snippet,status", id=vid).execute()
    items = resp.get("items", [])
    if not items:
        print(f"NOT_FOUND {vid} (already deleted or not this channel's video)")
        return 0
    sn, st = items[0]["snippet"], items[0]["status"]
    print(f"{vid}: \"{sn['title']}\" published {sn['publishedAt']} privacy={st['privacyStatus']}")
    if not args.yes:
        print("dry run; pass --yes to delete")
        return 0
    try:
        yt.videos().delete(id=vid).execute()
    except HttpError as e:
        print(f"DELETE FAILED: {e}")
        return 3
    print(f"DELETED {vid}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
