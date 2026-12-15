"""Generate review sheets (1fps contact, 360px phone, IG safe-zone) + ffprobe gate."""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

STUDIO_DIR = Path(__file__).resolve().parent.parent


def find_bin(name: str) -> str:
    cfg = STUDIO_DIR.parent / "config.json"
    if cfg.exists():
        ffdir = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if ffdir:
            cand = Path(ffdir) / f"{name}.exe"
            if cand.exists():
                return str(cand)
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f"{name} not found")
    return found


def probe_video(video: Path) -> dict:
    ffprobe = find_bin("ffprobe")
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,codec_name,width,height,avg_frame_rate,pix_fmt,sample_rate,channels:format=duration,size",
        "-of",
        "json",
        str(video),
    ]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def check_spec_gate(video: Path) -> list[str]:
    info = probe_video(video)
    issues = []
    vstream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    astream = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not vstream:
        return ["No video stream found"]
    if vstream.get("width") != 1080 or vstream.get("height") != 1920:
        issues.append(f"Resolution is {vstream.get('width')}x{vstream.get('height')} (expected 1080x1920)")
    if vstream.get("avg_frame_rate") != "30/1":
        issues.append(f"Frame rate is {vstream.get('avg_frame_rate')} (expected 30/1)")
    if vstream.get("pix_fmt") != "yuv420p":
        issues.append(f"Pixel format is {vstream.get('pix_fmt')} (expected yuv420p for IG compatibility)")
    if not astream:
        issues.append("No audio stream found")
    elif astream.get("codec_name") != "aac":
        issues.append(f"Audio codec is {astream.get('codec_name')} (expected aac)")
    dur = float(info.get("format", {}).get("duration", 0))
    if dur < 15 or dur > 85:
        issues.append(f"Duration {dur:.1f}s outside target Reels window (40-70s)")
    return issues


def make_sheets(video: Path, out_dir: Path) -> dict:
    ffmpeg = find_bin("ffmpeg")
    out_dir.mkdir(parents=True, exist_ok=True)
    info = probe_video(video)
    dur = max(1.0, float(info.get("format", {}).get("duration", 60)))

    # 1. Contact sheet: 1 fps, 240px wide
    n_frames = int(math.ceil(dur))
    cols = 8
    rows = max(1, math.ceil(n_frames / cols))
    contact = out_dir / "contact.png"
    subprocess.run(
        [ffmpeg, "-y", "-i", str(video), "-vf", f"fps=1,scale=240:-1,tile={cols}x{rows}", "-frames:v", "1", str(contact)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # 2. Phone test: every 3s at 360px wide
    n_phone = max(1, int(math.ceil(dur / 3.0)))
    pcols = 6
    prows = max(1, math.ceil(n_phone / pcols))
    phone = out_dir / "phone.png"
    subprocess.run(
        [ffmpeg, "-y", "-i", str(video), "-vf", f"fps=1/3,scale=360:-1,tile={pcols}x{prows}", "-frames:v", "1", str(phone)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # 3. IG Safe-Zone overlay on 6 representative frames (10%, 25%, 45%, 65%, 80%, 92%)
    tmp_dir = out_dir / "_safe_frames"
    tmp_dir.mkdir(exist_ok=True)
    sample_ts = [round(dur * f, 2) for f in (0.05, 0.22, 0.42, 0.62, 0.78, 0.92)]
    tiles = []
    for idx, ts in enumerate(sample_ts):
        frame_path = tmp_dir / f"f{idx}.png"
        subprocess.run(
            [ffmpeg, "-y", "-ss", str(ts), "-i", str(video), "-frames:v", "1", str(frame_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if not frame_path.exists():
            continue
        im = Image.open(frame_path).convert("RGBA")
        w, h = im.size
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        # Red translucent IG UI danger masks (scaled to actual frame)
        sx, sy = w / 1080.0, h / 1920.0
        danger = (255, 40, 40, 95)
        d.rectangle([0, 0, w, int(180 * sy)], fill=danger)  # Top Reels header
        d.rectangle([0, int(1570 * sy), w, h], fill=danger)  # Bottom caption/audio bar
        d.rectangle([int(930 * sx), int(180 * sy), w, int(1570 * sy)], fill=danger)  # Right icons
        # Green outline for shared IG + Shorts caption sweet spot (Y = 1130..1270, matches ReelComposition.tsx)
        d.rectangle(
            [int(110 * sx), int(1130 * sy), int(910 * sx), int(1270 * sy)],
            outline=(60, 255, 120, 220),
            width=max(2, int(4 * sx)),
        )
        merged = Image.alpha_composite(im, overlay).convert("RGB").resize((360, 640), Image.Resampling.LANCZOS)
        tiles.append(merged)

    ig_safe = out_dir / "ig_safe.png"
    if tiles:
        sheet = Image.new("RGB", (360 * len(tiles), 640), (15, 15, 18))
        for i, t in enumerate(tiles):
            sheet.paste(t, (i * 360, 0))
        sheet.save(ig_safe)
    shutil.rmtree(tmp_dir, ignore_errors=True)

    return {
        "contact": str(contact),
        "phone": str(phone),
        "ig_safe": str(ig_safe),
        "spec_issues": check_spec_gate(video),
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Build review sheets and run IG spec gate")
    p.add_argument("video", type=Path)
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args()
    out_dir = args.out or (args.video.parent.parent / "review")
    result = make_sheets(args.video, out_dir)
    print(json.dumps(result, indent=2))
    if result["spec_issues"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
