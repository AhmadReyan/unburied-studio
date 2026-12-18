"""Generate Episode 5+ animated video clips via HappyWan API (fal.ai or Alibaba Cloud Model Studio / DashScope)
from Nano Banana 9:16 keyframes, then assemble an exact 1080x1920 30 fps yuv420p limited-range `out/picture.mp4`
ready for our existing Remotion `compose.py`, `review_sheets.py`, and `motion_check.py` gates.

Usage:
  studio/.venv/Scripts/python.exe studio/scripts/generate_happywan.py studio/episodes/<slug> [--provider auto|fal|dashscope] [--dry-run] [--clip 01] [--assemble-only]

Environment keys (read from repo root `.env` or environment):
  - fal.ai (recommended):   FAL_KEY=...   (optional FAL_HAPPYWAN_MODEL=alibaba/happy-wan/image-to-video)
  - Alibaba Model Studio:   DASHSCOPE_API_KEY=...  and  DASHSCOPE_WORKSPACE_HOST=<WorkspaceId>.ap-southeast-1.maas.aliyuncs.com
                            (optional DASHSCOPE_HAPPYWAN_MODEL=happywan)
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

SCRIPTS = Path(__file__).resolve().parent
STUDIO = SCRIPTS.parent
ROOT = STUDIO.parent


def load_env() -> None:
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if "=" in s and not s.startswith("#"):
                k, v = s.split("=", 1)
                if v.strip():
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def find_ffmpeg() -> str:
    cfg = ROOT / "config.json"
    if cfg.exists():
        d = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if d and (Path(d) / "ffmpeg.exe").exists():
            return str(Path(d) / "ffmpeg.exe")
    found = shutil.which("ffmpeg")
    if not found:
        raise RuntimeError("ffmpeg not found in config.json or PATH")
    return found


def file_to_data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(str(path))[0] or "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=180) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 256):
                if chunk:
                    f.write(chunk)


def generate_clip_fal(
    keyframe: Path,
    prompt: str,
    duration_s: int,
    out_mp4: Path,
    end_keyframe: Path | None = None,
    style_refs: list[Path] | None = None,
    resolution: str = "1080p",
    audio: bool = False,
) -> Path:
    """Call fal.ai HappyWan or Wan 2.2 queue endpoint via REST (verified against live fal OpenAPI schema)."""
    fal_key = os.environ["FAL_KEY"]
    model = os.environ.get("FAL_HAPPYWAN_MODEL", "alibaba/happy-wan/image-to-video")
    headers = {
        "Authorization": f"Key {fal_key}",
        "Content-Type": "application/json",
    }

    if "happy-wan/reference-to-video" in model:
        refs = [file_to_data_uri(keyframe)]
        if style_refs:
            refs.extend(file_to_data_uri(p) for p in style_refs if p.exists() and p != keyframe)
        payload: dict = {
            "prompt": prompt,
            "reference_image_urls": refs,
            "duration": max(2, min(45, int(round(duration_s)))),
            "aspect_ratio": "9:16",
            "resolution": resolution,
            "audio": audio,
        }
    elif "happy-wan" in model:
        # Verified HappyWanImageToVideoInput schema: start_image_url, end_image_url, duration (2..45), 1080p, audio
        payload = {
            "prompt": prompt,
            "start_image_url": file_to_data_uri(keyframe),
            "duration": max(2, min(45, int(round(duration_s)))),
            "aspect_ratio": "9:16",
            "resolution": resolution,
            "audio": audio,
        }
        if end_keyframe and end_keyframe.exists():
            payload["end_image_url"] = file_to_data_uri(end_keyframe)
    else:
        # Wan v2.2 A14B (fal-ai/wan/v2.2-a14b/image-to-video): max 720p, image_url + optional end_image_url
        wan_res = "720p" if resolution == "1080p" else resolution
        payload = {
            "prompt": prompt,
            "image_url": file_to_data_uri(keyframe),
            "aspect_ratio": "9:16",
            "resolution": wan_res,
            "frames_per_second": 16,
            "num_frames": max(17, min(161, int(round(duration_s * 16)) + 1)),
            "interpolator_model": "film",
            "num_interpolated_frames": 1,
        }
        if end_keyframe and end_keyframe.exists():
            payload["end_image_url"] = file_to_data_uri(end_keyframe)

    submit_url = f"https://queue.fal.run/{model}"
    dur_label = payload.get("duration", f"{duration_s}s")
    print(f"  [fal] submitting -> {model} (dur={dur_label}, res={payload.get('resolution')}, end_frame={bool(end_keyframe)})", flush=True)
    r = requests.post(submit_url, headers=headers, json=payload, timeout=120)
    if r.status_code >= 400:
        raise RuntimeError(f"fal submit failed ({r.status_code}): {r.text[:600]}")
    sub = r.json()
    status_url = sub.get("status_url")
    response_url = sub.get("response_url")
    if not status_url or not response_url:
        # Synchronous response fallback
        vid_url = (sub.get("video") or {}).get("url") or sub.get("url")
        if not vid_url:
            raise RuntimeError(f"Unexpected fal response: {sub}")
        download_file(vid_url, out_mp4)
        return out_mp4

    for poll in range(180):
        st = requests.get(status_url, headers=headers, timeout=30).json()
        state = st.get("status", "UNKNOWN")
        if poll % 4 == 0 or state not in ("IN_QUEUE", "IN_PROGRESS"):
            print(f"  [fal] poll {poll:03d}: {state}", flush=True)
        if state == "COMPLETED":
            break
        if state in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"fal job failed: {st}")
        time.sleep(5)
    else:
        raise RuntimeError("fal job timed out after 15 minutes")

    res = requests.get(response_url, headers=headers, timeout=60).json()
    vid_url = (res.get("video") or {}).get("url") or (res.get("output") or {}).get("video_url") or res.get("url")
    if not vid_url:
        raise RuntimeError(f"No video URL in fal result: {res}")
    download_file(vid_url, out_mp4)
    return out_mp4


def generate_clip_dashscope(
    keyframe: Path,
    prompt: str,
    duration_s: int,
    out_mp4: Path,
    resolution: str = "720p",
) -> Path:
    """Call Alibaba Cloud Model Studio (DashScope) async HappyWan video-synthesis endpoint."""
    api_key = os.environ["DASHSCOPE_API_KEY"]
    host = os.environ.get("DASHSCOPE_WORKSPACE_HOST", "").strip()
    if not host:
        raise RuntimeError(
            "Set DASHSCOPE_WORKSPACE_HOST=<WorkspaceId>.ap-southeast-1.maas.aliyuncs.com in .env for HappyWan DashScope"
        )
    model = os.environ.get("DASHSCOPE_HAPPYWAN_MODEL", "happywan")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "X-DashScope-Async": "enable",
    }
    size = "1080*1920" if resolution == "1080p" else "720*1280"
    payload = {
        "model": model,
        "input": {
            "prompt": prompt,
            "img_url": file_to_data_uri(keyframe),
        },
        "parameters": {
            "size": size,
            "duration": max(5, min(15, int(round(duration_s)))),
            "audio": False,
        },
    }
    submit_url = f"https://{host}/api/v1/services/aigc/video-generation/video-synthesis"
    print(f"  [dashscope] submitting -> {model} ({payload['parameters']['duration']}s, {size})", flush=True)
    r = requests.post(submit_url, headers=headers, json=payload, timeout=120)
    if r.status_code >= 400:
        raise RuntimeError(f"dashscope submit failed ({r.status_code}): {r.text[:600]}")
    task_id = (r.json().get("output") or {}).get("task_id")
    if not task_id:
        raise RuntimeError(f"Missing task_id from DashScope: {r.text[:600]}")

    poll_url = f"https://{host}/api/v1/tasks/{task_id}"
    for poll in range(180):
        st = requests.get(poll_url, headers={"Authorization": f"Bearer {api_key}"}, timeout=30).json()
        out = st.get("output") or {}
        state = out.get("task_status", "UNKNOWN")
        if poll % 4 == 0 or state not in ("PENDING", "RUNNING"):
            print(f"  [dashscope] poll {poll:03d}: {state}", flush=True)
        if state == "SUCCEEDED":
            vid_url = out.get("video_url") or (out.get("results") or [{}])[0].get("url")
            if not vid_url:
                raise RuntimeError(f"Missing video_url in DashScope result: {st}")
            download_file(vid_url, out_mp4)
            return out_mp4
        if state in ("FAILED", "CANCELED"):
            raise RuntimeError(f"DashScope task failed: {st}")
        time.sleep(5)
    raise RuntimeError("DashScope task timed out after 15 minutes")


def find_ffprobe() -> str:
    ff = Path(find_ffmpeg())
    fp = ff.with_name("ffprobe.exe" if ff.suffix.lower() == ".exe" else "ffprobe")
    if fp.exists():
        return str(fp)
    found = shutil.which("ffprobe")
    if not found:
        raise RuntimeError("ffprobe not found")
    return found


def probe_video_info(path: Path) -> tuple[float, int, float]:
    out = subprocess.check_output(
        [find_ffprobe(), "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=r_frame_rate,nb_frames,duration",
         "-of", "json", str(path)],
        text=True,
    )
    s = json.loads(out)["streams"][0]
    num, den = s.get("r_frame_rate", "24/1").split("/")
    fps = float(num) / max(float(den), 1.0)
    dur = float(s.get("duration") or 0.0)
    nb = int(s.get("nb_frames") or round(dur * fps))
    return dur, nb, fps


def assemble_picture(ep: Path, plan: dict) -> Path:
    """Conform every HappyWan clip to exact target frame count, 1080x1920, 30/1 fps, yuv420p limited range, and concat.
    Uses 1:1 unique-frame 24->30fps retiming (setpts=0.8*PTS) when nb_frames >= target frames so zero frames are duplicated!
    """
    ffmpeg = find_ffmpeg()
    clips_dir = ep / "clips"
    norm_dir = ep / "out" / "_norm_clips"
    norm_dir.mkdir(parents=True, exist_ok=True)
    concat_list = norm_dir / "concat.txt"
    lines = []
    total_frames = 0

    for c in plan["clips"]:
        src = clips_dir / f"clip_{c['id']}.mp4"
        if not src.exists():
            raise SystemExit(f"Missing clip {src} — generate all HappyWan clips first.")
        frames = int(c["duration_frames"])
        total_frames += frames
        target_s = frames / 30.0
        src_s, nb_frames, src_fps = probe_video_info(src)
        dst = norm_dir / f"norm_{c['id']}.mp4"

        # 1:1 unique-frame playback at 30fps whenever we have enough unique source frames!
        if nb_frames >= frames and src_fps > 1.0:
            ratio = src_fps / 30.0  # e.g. 24/30 = 0.8 (1.25x snappy cartoon speed, 0 duplicates!)
        else:
            ratio = target_s / max(src_s, 0.1)

        filters = [
            f"setpts=({ratio:.6f})*PTS",
            "scale=1080:1920:force_original_aspect_ratio=increase",
            "crop=1080:1920",
            "fps=30",
        ]
        # Subtle true sub-pixel 1.00->1.045 push-in on calm shots (zoompan d=1 interpolates every frame smoothly with 0 pixel-snap steps!)
        creep = float(c.get("creep", 0.045 if c["id"] in {"04", "07", "08", "15", "19"} else 0.0))
        if creep > 0.0:
            step = creep / max(frames - 1, 1)
            filters.append(
                f"zoompan=z='min(1+{step:.6f}*in,1.08)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30"
            )
        callout = c.get("callout")
        if callout:
            safe_txt = str(callout).replace(":", r"\:").replace("'", r"\'")
            font = "C\\:/Windows/Fonts/arialbd.ttf"
            # Crisp matte dark-teal pill + warm gold border + cream text cleanly inside top safe zone (Y=255..325)
            w_box = max(320, len(callout) * 28 + 80)
            x_box = (1080 - w_box) // 2
            filters.append(f"drawbox=x={x_box}:y=252:w={w_box}:h=76:color=0x111E26@0.88:t=fill")
            filters.append(f"drawbox=x={x_box}:y=252:w={w_box}:h=76:color=0xF5D26B@0.95:t=3")
            filters.append(
                f"drawtext=fontfile='{font}':text='{safe_txt}':fontsize=40:fontcolor=0xFFF6DC:"
                f"x=(w-text_w)/2:y=272:shadowcolor=0x000000@0.6:shadowx=2:shadowy=2"
            )
        filters.extend(["format=yuv420p", "setsar=1"])
        vf = ",".join(filters)

        cmd = [
            ffmpeg, "-y", "-i", str(src),
            "-vf", vf,
            "-frames:v", str(frames),
            "-r", "30",
            "-an",
            "-c:v", "libx264", "-preset", "medium", "-crf", "14",
            "-pix_fmt", "yuv420p", "-color_range", "tv",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            str(dst),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        lines.append(f"file '{dst.as_posix()}'")

    concat_list.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out_pic = ep / "out" / "picture.mp4"
    out_pic.parent.mkdir(parents=True, exist_ok=True)
    cmd_cat = [
        ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-c:v", "libx264", "-preset", "medium", "-crf", "14",
        "-pix_fmt", "yuv420p", "-color_range", "tv",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart",
        str(out_pic),
    ]
    subprocess.run(cmd_cat, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"PICTURE_OK {out_pic} ({out_pic.stat().st_size / 1e6:.1f} MB, {total_frames} frames)")
    return out_pic


def main() -> int:
    load_env()
    ap = argparse.ArgumentParser(description="Generate HappyWan video clips from Nano Banana keyframes")
    ap.add_argument("episode", type=Path)
    ap.add_argument("--provider", choices=["auto", "fal", "dashscope"], default="auto")
    ap.add_argument("--resolution", choices=["480p", "720p", "1080p"], default="1080p")
    ap.add_argument("--model", help="Override FAL_HAPPYWAN_MODEL (e.g. alibaba/happy-wan/image-to-video)")
    ap.add_argument("--clip", help="Generate only one clip id (e.g. 01)")
    ap.add_argument("--workers", type=int, default=4, help="Parallel fal.ai jobs")
    ap.add_argument("--force", action="store_true", help="Regenerate existing clips")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--assemble-only", action="store_true")
    args = ap.parse_args()

    ep = args.episode.resolve()
    plan_file = ep / "happywan_plan.json"
    if not plan_file.exists():
        raise SystemExit(f"Missing {plan_file}")
    plan = json.loads(plan_file.read_text(encoding="utf-8"))

    if args.assemble_only:
        assemble_picture(ep, plan)
        return 0

    provider = args.provider
    if provider == "auto":
        if os.environ.get("FAL_KEY"):
            provider = "fal"
        elif os.environ.get("DASHSCOPE_API_KEY"):
            provider = "dashscope"
        else:
            if args.dry_run:
                provider = "none (add FAL_KEY or DASHSCOPE_API_KEY to .env)"
            else:
                raise SystemExit(
                    "Missing API key! Add FAL_KEY (fal.ai) or DASHSCOPE_API_KEY + DASHSCOPE_WORKSPACE_HOST "
                    "(Alibaba Model Studio) to your repo root .env and re-run."
                )

    if args.model:
        os.environ["FAL_HAPPYWAN_MODEL"] = args.model

    clips_dir = ep / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    style_refs = [ep / p for p in plan.get("style_refs", [])]

    todo = [c for c in plan["clips"] if not args.clip or c["id"] == args.clip]
    if args.dry_run:
        tot_s = 0
        for c in todo:
            kf = ep / c["keyframe"]
            end_kf = (ep / c["end_keyframe"]) if c.get("end_keyframe") else None
            dur_req = int(c.get("happywan_duration_s", max(2, round(c["duration_frames"] / 30.0 + 0.5))))
            tot_s += dur_req
            print(f"clip {c['id']} ({c['duration_frames']} fr / {c['duration_frames']/30:.2f}s -> req {dur_req}s): {kf.name}")
            print(f"  provider={provider} model={os.environ.get('FAL_HAPPYWAN_MODEL', 'alibaba/happy-wan/image-to-video')} res={args.resolution} keyframe_exists={kf.exists()} end_kf={end_kf.name if end_kf else None}")
        rate = {"480p": 0.025, "720p": 0.05, "1080p": 0.10}.get(args.resolution, 0.10)
        print(f"TOTAL_REQ_SECONDS={tot_s}s | res={args.resolution} (no-audio rate ~${rate:.3f}/s) | est_cost=${tot_s * rate:.2f}")
        return 0

    def _run_one(c: dict) -> tuple[str, str]:
        kf = ep / c["keyframe"]
        end_kf = (ep / c["end_keyframe"]) if c.get("end_keyframe") else None
        out_mp4 = clips_dir / f"clip_{c['id']}.mp4"
        dur_req = int(c.get("happywan_duration_s", max(2, round(c["duration_frames"] / 30.0 + 0.5))))
        if out_mp4.exists() and not args.force:
            return c["id"], f"SKIP (exists): {out_mp4.name}"
        if not kf.exists():
            raise RuntimeError(f"Missing keyframe: {kf}")
        if provider == "fal":
            generate_clip_fal(kf, c["prompt"], dur_req, out_mp4, end_keyframe=end_kf, style_refs=style_refs, resolution=args.resolution)
        else:
            generate_clip_dashscope(kf, c["prompt"], dur_req, out_mp4, resolution=args.resolution)
        return c["id"], f"CLIP_OK {out_mp4.name} ({out_mp4.stat().st_size / 1e6:.2f} MB)"

    from concurrent.futures import ThreadPoolExecutor, as_completed
    failed = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {pool.submit(_run_one, c): c["id"] for c in todo}
        for fut in as_completed(futs):
            cid = futs[fut]
            try:
                _, msg = fut.result()
                print(f"  [{cid}] {msg}", flush=True)
            except Exception as exc:
                print(f"  [{cid}] FAIL: {exc}", flush=True)
                failed.append((cid, str(exc)))

    if failed:
        print(f"FAILED {len(failed)} clips:", [f[0] for f in failed])
        return 1

    if not args.clip:
        assemble_picture(ep, plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
