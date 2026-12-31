"""Publish an approved 2.5D studio Reel to @qazikstan using the existing Graph API token.

Instagram fetches the MP4 and the cover from a public link. Default (`--via github`): both are
uploaded to the "reel-files" release of the repo with `gh`, and deleted from it after publishing.
`--via tunnel`: a local HTTP server + Cloudflare Quick Tunnel (`cloudflared`); its free links often never work.

Strictly reuses the existing IG_ACCESS_TOKEN in .env WITHOUT refreshing it.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import os
import re
import shutil
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from studio.scripts.review_sheets import check_spec_gate  # noqa: E402


def load_env_only() -> None:
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                if v.strip():
                    os.environ.setdefault(k.strip(), v.strip().strip('"'))


def find_cloudflared() -> str | None:
    found = shutil.which("cloudflared")
    if found:
        return found
    for cand in (
        Path(r"C:\Program Files (x86)\cloudflared\cloudflared.exe"),
        Path(r"C:\Program Files\cloudflared\cloudflared.exe"),
        Path.home() / "AppData/Local/Microsoft/WinGet/Links/cloudflared.exe",
    ):
        if cand.exists():
            return str(cand)
    return None


class _LoggingHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        print("  [HTTP]", format % args, flush=True)


class _ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def _in_public_dns(host: str) -> bool:
    for ns in ("kevin.ns.cloudflare.com", "marjory.ns.cloudflare.com"):  # name servers of trycloudflare.com
        try:
            out = subprocess.run(["nslookup", "-type=A", "-timeout=3", host + ".", ns], capture_output=True, text=True, timeout=10).stdout
        except subprocess.TimeoutExpired:
            continue
        if re.search(r"Name:\s+" + re.escape(host) + r"\s+Address", out):
            return True
    return False


def _start_ephemeral_tunnel(serve_dir: Path, wait_s: int = 60) -> tuple[str, _ThreadedHTTPServer, subprocess.Popen]:
    from urllib.parse import urlparse

    cf = find_cloudflared()
    if not cf:
        raise RuntimeError("cloudflared not found on PATH or standard Windows install paths")

    handler = functools.partial(_LoggingHandler, directory=str(serve_dir))
    httpd = _ThreadedHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()

    proc = subprocess.Popen(
        [cf, "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    url = None
    registered = False
    deadline = time.time() + 35.0
    pat = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
    assert proc.stdout is not None
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            if proc.poll() is not None:
                break
            time.sleep(0.1)
            continue
        m = pat.search(line)
        if m and not url:
            url = m.group(0)
            print(f"Cloudflare tunnel URL: {url}", flush=True)
        if "Registered tunnel connection" in line:
            registered = True
        if url and registered:
            break
    if not url:
        proc.terminate()
        httpd.shutdown()
        raise RuntimeError("Failed to obtain trycloudflare.com tunnel URL")

    # Drain remaining cloudflared stdout on a daemon thread so pipe never blocks
    def _drain(stream):
        for _ in stream:
            pass
    threading.Thread(target=_drain, args=(proc.stdout,), daemon=True).start()

    # The link must exist in public DNS before Instagram is told about it (2026-12-30: about 3 of 4 trycloudflare names never came
    # alive, and Instagram only said "ERROR"). Ask the servers that own the name: a public resolver asked too early keeps
    # answering "does not exist" for a link that works.
    host = urlparse(url).hostname
    until = time.time() + wait_s
    while time.time() < until:
        if _in_public_dns(host):
            print("Tunnel name is in public DNS", flush=True)
            time.sleep(8.0)
            return url, httpd, proc
        time.sleep(3.0)
    proc.terminate()
    httpd.shutdown()
    raise RuntimeError(f"tunnel name {host} never appeared in public DNS; nothing was sent to Instagram, try again later")


def _gh(*args: str) -> str:
    r = subprocess.run(["gh", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    if r.returncode:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {r.stderr.strip()[:300]}")
    return r.stdout.strip()


class _GithubFiles:
    """The video and cover as files of the "reel-files" release, for as long as Instagram needs them."""

    TAG = "reel-files"

    def __init__(self, video: Path, cover: Path | None) -> None:
        import tempfile
        ep = video.parent.parent.name if video.parent.name == "out" else video.stem
        stem = re.sub(r"[^A-Za-z0-9-]+", "-", ep) + time.strftime("-%Y%m%d%H%M%S")
        self.names: list[str] = []
        if self.TAG not in _gh("release", "list", "-L", "100", "--json", "tagName"):
            _gh("release", "create", self.TAG, "--prerelease", "--title", "Reel files",
                "--notes", "Finished videos, here only while Instagram fetches them.")
        base = f"https://github.com/{_gh('repo', 'view', '--json', 'nameWithOwner', '-q', '.nameWithOwner')}/releases/download/{self.TAG}"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                for src in filter(None, (video, cover)):
                    name = stem + src.suffix.lower()
                    shutil.copy2(src, Path(tmp) / name)
                    self.names.append(name)
                    _gh("release", "upload", self.TAG, str(Path(tmp) / name))
        except BaseException:
            self.close()
            raise
        self.video_url = f"{base}/{self.names[0]}"
        self.cover_url = f"{base}/{self.names[1]}" if cover else None

    def close(self) -> None:
        for name in self.names:
            try:
                _gh("release", "delete-asset", self.TAG, name, "-y")
            except (RuntimeError, subprocess.TimeoutExpired) as exc:
                print(f"left on GitHub, delete by hand: {name} ({exc})", flush=True)


def _record(video: Path, caption: str, link: str) -> None:
    try:
        from common import state_update
        with state_update() as st:
            st.setdefault("posted", {})[video.parent.parent.name if video.parent.name == "out" else video.stem] = {
                "when": time.strftime("%Y-%m-%d %H:%M:%S"),
                "when_ts": int(time.time()),
                "link": link,
                "caption": caption,
            }
    except Exception as exc:  # noqa: BLE001
        print(f"state.json not updated: {exc}", flush=True)


def publish_with_existing_token(
    video: Path,
    caption: str,
    cover_image: Path | None = None,
    dry_run: bool = False,
    via: str = "tunnel",
    check_only: bool = False,
) -> str:
    issues = check_spec_gate(video)
    if issues:
        raise SystemExit("SPEC GATE FAILED:\n- " + "\n- ".join(issues))

    load_env_only()
    import requests

    tok = os.environ.get("IG_ACCESS_TOKEN")
    uid = os.environ.get("IG_USER_ID")
    # Explicitly reuse existing token WITHOUT refreshing it
    if not (tok and uid):
        raise SystemExit("Missing IG_ACCESS_TOKEN or IG_USER_ID in .env")

    if dry_run:
        print(f"[DRY RUN] Video OK: {video} ({video.stat().st_size / 1e6:.2f} MB)")
        if cover_image and cover_image.exists():
            print(f"[DRY RUN] Cover OK: {cover_image} ({cover_image.stat().st_size / 1e3:.1f} KB)")
        print(f"[DRY RUN] Target IG_USER_ID: {uid}")
        print(f"[DRY RUN] Caption ({len(caption)} chars):\n{caption}")
        return "dry-run"

    host = "graph.instagram.com" if os.environ.get("IG_APP_ID") else "graph.facebook.com"
    base = f"https://{host}/v26.0"
    serve_dir = video.parent.resolve()
    cover_ok = bool(cover_image and cover_image.exists())
    if via == "github":
        files = _GithubFiles(video, cover_image if cover_ok else None)
        video_url, cover_url, close = files.video_url, files.cover_url, files.close
    else:
        tunnel_url, httpd, proc = _start_ephemeral_tunnel(serve_dir)
        video_url = f"{tunnel_url}/{video.name}"
        cover_url = f"{tunnel_url}/{cover_image.name}" if cover_ok and cover_image.parent.resolve() == serve_dir else None

        def close() -> None:
            proc.terminate()
            httpd.shutdown()
    try:
        print(f"Video link: {video_url} ({video.stat().st_size / 1e6:.2f} MB)", flush=True)

        params = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption[:2200],
            "share_to_feed": "true",
            "access_token": tok,
        }
        if cover_url:
            print(f"Cover link: {cover_url}", flush=True)
            params["cover_url"] = cover_url

        cid = None
        for attempt in range(2):
            r = requests.post(f"{base}/{uid}/media", data=params, timeout=60).json()
            if "id" not in r:
                raise RuntimeError(f"Container creation failed: {r}")
            cid = r["id"]
            print(f"Created IG container (attempt {attempt + 1}): {cid}", flush=True)

            ok = False
            for i in range(60):
                st = requests.get(
                    f"{base}/{cid}",
                    params={"fields": "status_code,status", "access_token": tok},
                    timeout=30,
                ).json()
                code = st.get("status_code")
                print(f"  poll {i:02d}: {code}", flush=True)
                if code == "FINISHED":
                    ok = True
                    break
                if code in ("ERROR", "EXPIRED"):
                    if attempt == 0:
                        print(f"  IG returned {st}; waiting 12s for tunnel DNS propagation and retrying once...", flush=True)
                        time.sleep(12)
                        break
                    raise RuntimeError(f"IG processing ERROR: {st}")
                time.sleep(5)
            else:
                raise RuntimeError("Timed out waiting for Instagram container processing")
            if ok:
                break

        if check_only:
            return "check only: Instagram fetched and accepted the video; not published"
        pub = requests.post(
            f"{base}/{uid}/media_publish",
            data={"creation_id": cid, "access_token": tok},
            timeout=60,
        ).json()
        if "id" not in pub:
            raise RuntimeError(f"Publish failed: {pub}")
        media_id = pub["id"]
        link = requests.get(
            f"{base}/{media_id}",
            params={"fields": "permalink", "access_token": tok},
            timeout=30,
        ).json().get("permalink", media_id)
        _record(video, caption, str(link))
        return str(link)
    finally:
        close()
        print("Public link closed.", flush=True)


def main() -> None:
    p = argparse.ArgumentParser(description="Publish a 2.5D studio Reel to @qazikstan")
    p.add_argument("video", type=Path, help="Path to approved 1080x1920 30fps MP4")
    p.add_argument("--caption-file", type=Path, help="Path to caption text file")
    p.add_argument("--caption", type=str, help="Inline caption text")
    p.add_argument("--cover", type=Path, help="Optional custom 1080x1920 cover JPG")
    p.add_argument("--dry-run", action="store_true", help="Validate specs & preview caption without uploading")
    p.add_argument("--via", choices=("github", "tunnel"), default="github", help="Where Instagram fetches the video from")
    p.add_argument("--check-only", action="store_true", help="Let Instagram fetch and check the video, but do not publish it")
    args = p.parse_args()

    if args.caption_file:
        caption = args.caption_file.read_text(encoding="utf-8").strip()
    elif args.caption:
        caption = args.caption.strip()
    else:
        raise SystemExit("Provide --caption or --caption-file")

    result = publish_with_existing_token(args.video, caption, cover_image=args.cover, dry_run=args.dry_run, via=args.via, check_only=args.check_only)
    print(f"Result: {result}", flush=True)


if __name__ == "__main__":
    main()
