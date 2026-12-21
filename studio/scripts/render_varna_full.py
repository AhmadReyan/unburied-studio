"""Render and assemble the full 16:9 Crusade of Varna documentary (LF02).

Renders Remotion composition `VarnaFullDoc` in resumable frame chunks, asserts exact
ffprobe frame counts for every chunk, concatenates cleanly, converts Chrome full-range
(pc) color to broadcast limited-range (tv) BT.709 H.264, muxes `-14.0 LUFS` Ottoman
Hijaz master audio, and writes a 16-tile visual contact sheet for inspection.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\riyan\unburied-studio")
STUDIO = ROOT / "studio"
EP = STUDIO / "longform" / "lf02-crusade-of-varna-agy"
REMOTION = STUDIO / "remotion"
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
FFMPEG = Path(CFG["ffmpeg_dir"]) / "ffmpeg.exe"
FFPROBE = Path(CFG["ffmpeg_dir"]) / "ffprobe.exe"


def probe_frames(mp4: Path) -> int:
    if not mp4.exists() or mp4.stat().st_size < 10_000:
        return -1
    cmd = [
        str(FFPROBE), "-v", "error", "-select_streams", "v:0",
        "-count_packets", "-show_entries", "stream=nb_read_packets",
        "-of", "default=noprint_wrappers=1:nokey=1", str(mp4),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return int(out) if out.isdigit() else -1


def write_props() -> dict:
    tl = json.loads((EP / "audio" / "timeline.json").read_text(encoding="utf-8"))
    props = {
        "durationInFrames": int(tl["total_frames"]),
        "endScreenStartFrame": int(tl["end_screen_start_frame"]),
        "quoteEvents": tl.get("quote_events", []),
        "chapters": [
            {
                "index": int(c.get("index", c.get("id"))),
                "title": str(c["title"]),
                "start_s": float(c["start_s"]),
                "end_s": float(c["end_s"]),
                "start_frame": int(c["start_frame"]),
                "end_frame": int(c["end_frame"]),
            }
            for c in tl["chapters"]
        ],
    }
    out_dir = EP / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    props_path = out_dir / "full_props.json"
    props_path.write_text(json.dumps(props, indent=2), encoding="utf-8")
    return props


def render_chunk(idx: int, start_f: int, end_f: int, props_path: Path, out_mp4: Path, concurrency: int) -> None:
    expected = end_f - start_f + 1
    existing = probe_frames(out_mp4)
    if existing == expected:
        print(f"CHUNK {idx}: already complete ({existing} frames) -> skipping", flush=True)
        return

    print(f"CHUNK {idx}: rendering frames {start_f}-{end_f} ({expected} frames, concurrency={concurrency})...", flush=True)
    t0 = time.time()
    cmd = [
        "npx.cmd", "remotion", "render", "src/index.ts", "VarnaFullDoc",
        str(out_mp4),
        f"--props={props_path}",
        f"--frames={start_f}-{end_f}",
        f"--concurrency={concurrency}",
        "--codec=h264",
        "--crf=16",
        "--pixel-format=yuv420p",
        "--muted",
        "--log=error",
    ]
    subprocess.run(cmd, cwd=str(REMOTION), check=True)
    got = probe_frames(out_mp4)
    dt = time.time() - t0
    fps = expected / max(0.1, dt)
    print(f"CHUNK {idx}: DONE in {dt:.1f}s ({fps:.1f} fps) -> verified {got}/{expected} frames", flush=True)
    if got != expected:
        raise RuntimeError(f"Chunk {idx} frame mismatch: got {got}, expected {expected}")


def make_contact_sheet(video: Path, total_s: float, out_png: Path) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_png.parent / "_tiles"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    # 16 evenly spaced timestamps across all 7 chapters + final End Screen
    stamps = [round((i + 0.45) * (total_s - 20.0) / 15.0, 2) for i in range(15)] + [round(total_s - 7.0, 2)]
    imgs = []
    for idx, ts in enumerate(stamps):
        tp = tmp_dir / f"t_{idx:02d}.png"
        subprocess.run(
            [str(FFMPEG), "-y", "-ss", f"{ts:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=480:270", str(tp)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        imgs.append(Image.open(tp).convert("RGB"))
    sheet = Image.new("RGB", (480 * 4, 270 * 4), (16, 14, 12))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % 4) * 480, (i // 4) * 270))
    sheet.save(out_png)
    for f in tmp_dir.glob("*.png"):
        f.unlink()
    tmp_dir.rmdir()
    print(f"CONTACT_SHEET_OK {out_png}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks", type=int, default=4)
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--smoke", action="store_true", help="Render 1 frame from each chapter + end screen as a visual sanity sheet")
    args = ap.parse_args()

    props = write_props()
    total_frames = props["durationInFrames"]
    props_path = EP / "out" / "full_props.json"

    if args.smoke:
        smoke_dir = EP / "review" / "smoke"
        smoke_dir.mkdir(parents=True, exist_ok=True)
        targets = []
        for c in props["chapters"]:
            mid = (c["start_frame"] + c["end_frame"]) // 2
            targets.append((f"ch{c['index']}_mid", mid))
        targets.append(("end_screen", min(total_frames - 15, props["endScreenStartFrame"] + 150)))
        imgs = []
        for label, fr in targets:
            out_png = smoke_dir / f"{label}.png"
            cmd = [
                "npx.cmd", "remotion", "still", "src/index.ts", "VarnaFullDoc",
                str(out_png),
                f"--props={props_path}",
                f"--frame={fr}",
                "--log=error",
            ]
            subprocess.run(cmd, cwd=str(REMOTION), check=True)
            imgs.append(Image.open(out_png).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS))
        sheet = Image.new("RGB", (640 * 4, 360 * 2), (16, 14, 12))
        for i, im in enumerate(imgs[:8]):
            sheet.paste(im, ((i % 4) * 640, (i // 4) * 360))
        out_sheet = EP / "review" / "smoke_sheet.png"
        sheet.save(out_sheet)
        print(f"SMOKE_OK {out_sheet}", flush=True)
        return

    chunk_dir = EP / "out" / "_chunks"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    step = math.ceil(total_frames / args.chunks)
    chunk_paths: list[Path] = []
    for i in range(args.chunks):
        s_f = i * step
        e_f = min(total_frames - 1, (i + 1) * step - 1)
        if s_f > e_f:
            break
        cp = chunk_dir / f"chunk_{i:02d}.mp4"
        render_chunk(i, s_f, e_f, props_path, cp, args.concurrency)
        chunk_paths.append(cp)

    # Concatenate chunks cleanly via Python file write (NO PowerShell array string concat!)
    concat_txt = chunk_dir / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.as_posix()}'" for p in chunk_paths) + "\n",
        encoding="utf-8",
    )
    raw_concat = EP / "out" / "_raw_concat.mp4"
    subprocess.run(
        [str(FFMPEG), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(raw_concat)],
        check=True,
    )
    got_total = probe_frames(raw_concat)
    print(f"CONCAT_VERIFIED: {got_total}/{total_frames} frames", flush=True)
    if got_total != total_frames:
        raise RuntimeError(f"Concat total frame mismatch: {got_total} != {total_frames}")

    # Final broadcast-spec encode: Chrome pc -> limited tv BT.709 yuv420p + -14.0 LUFS master audio mux!
    master_wav = EP / "audio" / "master.wav"
    final_mp4 = EP / "out" / "episode.mp4"
    print("FINAL_MUX: encoding limited-range BT.709 H.264 + -14.0 LUFS AAC...", flush=True)
    subprocess.run(
        [
            str(FFMPEG), "-y",
            "-i", str(raw_concat),
            "-i", str(master_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-tune", "animation",
            "-maxrate", "16M", "-bufsize", "32M",
            "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=9",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest",
            str(final_mp4),
        ],
        check=True,
    )

    make_contact_sheet(final_mp4, total_frames / 30.0, EP / "review" / "contact_16x9.png")
    print(f"VARNA_FULL_RENDER_OK {final_mp4}", flush=True)


if __name__ == "__main__":
    main()
