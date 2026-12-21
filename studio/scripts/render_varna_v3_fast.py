"""Fast exact-splice builder for LF02 v3:
Preserves unchanged Chapters 1-4 (frames 0..12399) from v2 episode.mp4 and renders
the upgraded Chapters 5-7 (frames 12400..23192, including Ch 4->5 crossfade) in 2
resumable Remotion chunks, then produces a single unified broadcast-spec tv BT.709
H.264 master muxed with the new fighting-SFX -14.0 LUFS Ottoman Hijaz audio.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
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

SPLIT_FRAME = 12400  # safely before Ch 4->5 crossfade (ch5 starts at 12457)


def probe_frames(mp4: Path) -> int:
    if not mp4.exists() or mp4.stat().st_size < 10_000:
        return -1
    out = subprocess.check_output(
        [
            str(FFPROBE), "-v", "error", "-select_streams", "v:0",
            "-count_packets", "-show_entries", "stream=nb_read_packets",
            "-of", "default=noprint_wrappers=1:nokey=1", str(mp4),
        ],
        text=True,
    ).strip()
    return int(out) if out.isdigit() else -1


def render_chunk(idx: int, start_f: int, end_f: int, props_path: Path, out_mp4: Path, concurrency: int = 3) -> None:
    expected = end_f - start_f + 1
    if probe_frames(out_mp4) == expected:
        print(f"V3_CHUNK {idx}: already verified ({expected} frames) -> skip", flush=True)
        return
    print(f"V3_CHUNK {idx}: rendering frames {start_f}-{end_f} ({expected} frames)...", flush=True)
    t0 = time.time()
    subprocess.run(
        [
            "npx.cmd", "remotion", "render", "src/index.ts", "VarnaFullDoc",
            str(out_mp4),
            f"--props={props_path}",
            f"--frames={start_f}-{end_f}",
            f"--concurrency={concurrency}",
            "--codec=h264", "--crf=15", "--pixel-format=yuv420p", "--muted", "--log=error",
        ],
        cwd=str(REMOTION), check=True,
    )
    got = probe_frames(out_mp4)
    dt = time.time() - t0
    print(f"V3_CHUNK {idx}: DONE in {dt:.1f}s ({expected/max(0.1,dt):.1f} fps) -> {got}/{expected} frames", flush=True)
    if got != expected:
        raise RuntimeError(f"Chunk {idx} frame mismatch: {got} != {expected}")


def make_contact_sheet(video: Path, total_s: float, out_png: Path) -> None:
    tmp_dir = out_png.parent / "_tiles_v3"
    tmp_dir.mkdir(parents=True, exist_ok=True)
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
    shutil.rmtree(tmp_dir)
    print(f"CONTACT_SHEET_OK {out_png}", flush=True)


def main() -> None:
    props_path = EP / "out" / "full_props.json"
    props = json.loads(props_path.read_text(encoding="utf-8"))
    total_frames = int(props["durationInFrames"])

    v2_mp4 = EP / "out" / "episode.mp4"
    work = EP / "out" / "_v3_work"
    work.mkdir(parents=True, exist_ok=True)

    # 1. Preserve v2 video safely before overwriting
    v2_bak = work / "v2_source.mp4"
    if not v2_bak.exists():
        shutil.copy2(v2_mp4, v2_bak)

    # 2. Render upgraded second half (frames 12400..23192) in 2 clean resumable chunks
    rem = total_frames - SPLIT_FRAME
    mid = SPLIT_FRAME + math.ceil(rem / 2)
    c2 = work / "part2_a.mp4"
    c3 = work / "part2_b.mp4"
    render_chunk(0, SPLIT_FRAME, mid - 1, props_path, c2, concurrency=3)
    render_chunk(1, mid, total_frames - 1, props_path, c3, concurrency=3)

    # Concat newly rendered Remotion Part 2 (pc full-range)
    concat_p2 = work / "concat_p2.txt"
    concat_p2.write_text(f"file '{c2.as_posix()}'\nfile '{c3.as_posix()}'\n", encoding="utf-8")
    p2_raw = work / "part2_raw.mp4"
    subprocess.run([str(FFMPEG), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_p2), "-c", "copy", str(p2_raw)], check=True)
    got_p2 = probe_frames(p2_raw)
    if got_p2 != rem:
        raise RuntimeError(f"Part 2 frame mismatch: {got_p2} != {rem}")
    print(f"PART2_VERIFIED: {got_p2}/{rem} frames", flush=True)

    # 3. Unified broadcast-spec stitch: Part 1 (0..12399 from v2 tv bt709) + Part 2 (pc -> tv bt709) + new fighting-SFX audio!
    master_wav = EP / "audio" / "master.wav"
    out_mp4 = EP / "out" / "episode.mp4"
    print("FINAL_V3_STITCH: unifying Part 1 + upgraded Part 2 (tv BT.709) + fighting-SFX -14.0 LUFS audio...", flush=True)
    filter_complex = (
        f"[0:v]trim=start_frame=0:end_frame={SPLIT_FRAME},setpts=PTS-STARTPTS,format=yuv420p[v0];"
        f"[1:v]scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setpts=PTS-STARTPTS[v1];"
        f"[v0][v1]concat=n=2:v=1:a=0[vout]"
    )
    subprocess.run(
        [
            str(FFMPEG), "-y",
            "-i", str(v2_bak),
            "-i", str(p2_raw),
            "-i", str(master_wav),
            "-filter_complex", filter_complex,
            "-map", "[vout]", "-map", "2:a:0",
            "-r", "30",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-tune", "animation",
            "-maxrate", "16M", "-bufsize", "32M",
            "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=9",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest",
            str(out_mp4),
        ],
        check=True,
    )
    got_final = probe_frames(out_mp4)
    print(f"FINAL_V3_FRAMES: {got_final}/{total_frames}", flush=True)
    if got_final != total_frames:
        raise RuntimeError(f"Final frame mismatch: {got_final} != {total_frames}")

    make_contact_sheet(out_mp4, total_frames / 30.0, EP / "review" / "contact_16x9.png")
    shutil.rmtree(work)
    print(f"VARNA_V3_OK {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
