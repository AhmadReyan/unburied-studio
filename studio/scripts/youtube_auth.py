"""One-time YouTube OAuth login for the Qazi Reels uploader.

  studio\\.venv\\Scripts\\python.exe studio\\scripts\\youtube_auth.py [--check]

Opens the browser for the Google consent screen (scope: youtube.upload; add --full for youtube.force-ssl so Shorts can be deleted) and saves the refresh token to
studio/youtube secrets/token.json. Run it from an interactive shell (the `!` prefix in Claude Code is fine).
--check prints whether the saved token still refreshes and which channel it belongs to, without a browser.
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
SECRETS = STUDIO / "youtube secrets"
TOKEN = SECRETS / "token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
# --full adds the manage scope so publish_short.py --delete can remove superseded Shorts.
FULL_SCOPES = SCOPES + ["https://www.googleapis.com/auth/youtube.force-ssl"]


def client_secret_file() -> Path:
    files = sorted(glob.glob(str(SECRETS / "client_secret_*.json")))
    if not files:
        raise SystemExit(f"no client_secret_*.json in {SECRETS}")
    return Path(files[-1])


def load_credentials():
    """Return valid Credentials from token.json, refreshing if needed; None if there is no usable token."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    if not TOKEN.exists():
        return None
    creds = Credentials.from_authorized_user_file(str(TOKEN))
    if creds.valid:
        return creds
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN.write_text(creds.to_json(), encoding="utf-8")
        return creds
    return None


def login(full: bool = False):
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_file()), FULL_SCOPES if full else SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    SECRETS.mkdir(exist_ok=True)
    TOKEN.write_text(creds.to_json(), encoding="utf-8")
    print(f"TOKEN_OK saved to {TOKEN}")
    return creds


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--full", action="store_true", help="also request youtube.force-ssl (needed to delete videos)")
    args = ap.parse_args()
    if args.check:
        creds = load_credentials()
        if not creds:
            print("no valid token; run youtube_auth.py without --check to log in")
            return 1
        print("token refreshes OK; scopes:", " ".join(creds.scopes or []))
        return 0
    login(full=args.full)
    return 0


if __name__ == "__main__":
    sys.exit(main())
