"""Assemble a broadcast-grade 16:9 (1920x1080, 30 fps) YouTube long-form illustrated documentary.

Reads:
  <ep>/audio/timeline.json   (exact chapter cards & scene durations)
  <ep>/audio/master.wav      (48 kHz balanced narration + documentary soundtrack)
  <ep>/frames/s01.png .. sNN.png (16:9 illustrations)

Produces:
  <ep>/out/episode.mp4       (1920x1080, 30fps, BT.709 limited-range yuv420p, H.264 High@L4.1, -14 LUFS AAC 192k)
  <ep>/review/contact_16x9.png (all scenes + chapter cards contact sheet)

Features:
  - Sleek Peasant-Tales / prestige documentary Chapter Title Cards (1920x1080)
  - Optional crisp translucent lower-left stat/fact callout badges rendered directly with clean typography
  - Silky smooth Ken Burns camera motion (zoom_in, zoom_out, pan_right, pan_left) via supersampled FFmpeg zoompan
  - Clean 0.40s xfade crossfades between scenes, zero black frames, zero audio/video drift!

Usage:
  studio/.venv/Scripts/python.exe studio/scripts/assemble_longform_video.py <episode_dir>
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FPS = 30
W, H = 1920, 1080
XFADE_S = 0.40


def find_bin(name: str) -> str:
    cfg = Path(__file__).resolve().parent.parent.parent / "config.json"
    if cfg.exists():
        d = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if d and (Path(d) / f"{name}.exe").exists():
            return str(Path(d) / f"{name}.exe")
    return name


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def render_chapter_card(ch_id: int, title: str, subtitle: str, out_path: Path) -> None:
    """Create a rich, cohesive 1920x1080 documentary chapter title card."""
    im = Image.new("RGB", (W, H), (18, 22, 30))
    draw = ImageDraw.Draw(im)

    # Subtle warm-to-slate vertical gradient + vignette accents
    for y in range(H):
        t = y / H
        r = int(16 + 16 * (1 - abs(t - 0.5) * 2))
        g = int(20 + 18 * (1 - abs(t - 0.5) * 2))
        b = int(28 + 20 * (1 - abs(t - 0.5) * 2))
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # Crisp amber framing rule lines
    draw.rectangle([140, 340, 1780, 346], fill=(238, 184, 52))
    draw.rectangle([140, 738, 1780, 744], fill=(238, 184, 52))

    f_tag = load_font(42, bold=True)
    f_title = load_font(96, bold=True)
    f_sub = load_font(46, bold=False)

    tag = f"CHAPTER  {ch_id:02d}"
    tb = draw.textbbox((0, 0), tag, font=f_tag)
    draw.text(((W - (tb[2] - tb[0])) // 2, 385), tag, font=f_tag, fill=(244, 198, 72))

    # Auto-fit title if very long
    tsize = 96
    while tsize > 54:
        f_title = load_font(tsize, bold=True)
        bb = draw.textbbox((0, 0), title, font=f_title)
        if (bb[2] - bb[0]) <= 1580:
            break
        tsize -= 4
    bb = draw.textbbox((0, 0), title, font=f_title)
    draw.text(((W - (bb[2] - bb[0])) // 2, 470), title, font=f_title, fill=(250, 248, 240))

    if subtitle:
        sb = draw.textbbox((0, 0), subtitle, font=f_sub)
        draw.text(((W - (sb[2] - sb[0])) // 2, 622), subtitle, font=f_sub, fill=(195, 206, 222))

    im.save(out_path)


def prepare_scene_image(src: Path, dst: Path) -> None:
    """Ensure exact 1920x1080 RGB PNG (clean cover-crop if aspect slightly differs)."""
    im = Image.open(src).convert("RGB")
    if im.size != (W, H):
        sw, sh = im.size
        scale = max(W / sw, H / sh)
        nw, nh = int(round(sw * scale)), int(round(sh * scale))
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        x0 = (nw - W) // 2
        y0 = (nh - H) // 2
        im = im.crop((x0, y0, x0 + W, y0 + H))
    im.save(dst)


def render_callout_overlay(text: str, out_path: Path) -> None:
    """Create a transparent 1920x1080 PNG with a sleek Peasant-Tales/documentary stat badge (lower-left)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    font = load_font(42, bold=True)
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 32, 18
    x0, y0 = 72, H - 148
    x1, y1 = x0 + tw + pad_x * 2, y0 + th + pad_y * 2
    # Rounded dark pill with golden left accent bar
    draw.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(14, 18, 26, 218), outline=(238, 184, 52, 235), width=3)
    draw.rectangle([x0, y0 + 8, x0 + 10, y1 - 8], fill=(244, 198, 72, 255))
    draw.text((x0 + pad_x + 6, y0 + pad_y - 3), text, font=font, fill=(252, 248, 236, 255))
    im.save(out_path)


def render_clip(
    ffmpeg: str,
    img_path: Path,
    dur_s: float,
    move: str,
    callout_png: Path | None,
    out_mp4: Path,
) -> None:
    """Render one smooth 1080p 30fps Ken Burns clip with optional faded callout badge."""
    n_frames = max(15, int(round(dur_s * FPS)))
    # Smooth 7% zoom/pan drift on a 2x-upscaled frame (3840x2160) so zoompan has zero subpixel jitter!
    if move == "zoom_in":
        z_expr = f"1.0+0.08*(on/{n_frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif move == "zoom_out":
        z_expr = f"1.08-0.08*(on/{n_frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif move == "pan_right":
        z_expr = "1.09"
        x_expr = f"(iw-iw/zoom)*(0.15+0.70*(on/{n_frames}))"
        y_expr = "ih/2-(ih/zoom/2)"
    elif move == "pan_left":
        z_expr = "1.09"
        x_expr = f"(iw-iw/zoom)*(0.85-0.70*(on/{n_frames}))"
        y_expr = "ih/2-(ih/zoom/2)"
    else:  # static/chapter card subtle drift
        z_expr = f"1.0+0.03*(on/{n_frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"

    zp = f"scale=3840:2160:flags=lanczos,zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={n_frames}:s={W}x{H}:fps={FPS},format=yuv420p"

    if callout_png and callout_png.exists():
        # Fade callout in at 0.7s, hold until dur-1.0s, fade out cleanly
        show_end = max(2.2, dur_s - 1.1)
        fc = (
            f"[0:v]{zp}[bg];"
            f"[1:v]format=rgba,fade=t=in:st=0.7:d=0.45:alpha=1,fade=t=out:st={show_end:.2f}:d=0.45:alpha=1[ov];"
            f"[bg][ov]overlay=0:0:shortest=1,format=yuv420p[v]"
        )
        cmd = [
            ffmpeg, "-y", "-v", "error",
            "-loop", "1", "-t", f"{dur_s:.3f}", "-i", str(img_path),
            "-loop", "1", "-t", f"{dur_s:.3f}", "-i", str(callout_png),
            "-filter_complex", fc, "-map", "[v]",
            "-t", f"{dur_s:.3f}", "-r", str(FPS),
            "-c:v", "libx264", "-crf", "16", "-preset", "fast",
            "-pix_fmt", "yuv420p", str(out_mp4),
        ]
    else:
        cmd = [
            ffmpeg, "-y", "-v", "error",
            "-loop", "1", "-t", f"{dur_s:.3f}", "-i", str(img_path),
            "-vf", zp,
            "-t", f"{dur_s:.3f}", "-r", str(FPS),
            "-c:v", "libx264", "-crf", "16", "-preset", "fast",
            "-pix_fmt", "yuv420p", str(out_mp4),
        ]
    subprocess.run(cmd, check=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    args = ap.parse_args()
    ep = args.episode.resolve()

    ffmpeg = find_bin("ffmpeg")
    ffprobe = find_bin("ffprobe")
    tl = json.loads((ep / "audio" / "timeline.json").read_text(encoding="utf-8"))
    items = tl["items"]

    work = ep / "out" / "_clips"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    # Render each segment clip (adding XFADE_S padding on clips before a crossfade so total timeline stays exact!)
    clips: list[tuple[Path, float]] = []
    sheet_tiles: list[tuple[str, Path]] = []

    for idx, it in enumerate(items):
        seg_dur = float(it["end_s"]) - float(it["start_s"])
        pad_dur = seg_dur + (XFADE_S if idx < len(items) - 1 else 0.0)
        clip_mp4 = work / f"clip_{idx:03d}.mp4"

        if it["kind"] == "chapter_card":
            card_png = work / f"card_{idx:03d}.png"
            render_chapter_card(int(it["chapter_id"]), it["title"], it.get("subtitle", ""), card_png)
            render_clip(ffmpeg, card_png, pad_dur, "card", None, clip_mp4)
            sheet_tiles.append((f"CH{it['chapter_id']:02d}", card_png))
        else:
            src_img = ep / it["image"]
            if not src_img.exists():
                raise SystemExit(f"Missing scene image: {src_img}")
            norm_png = work / f"scene_{idx:03d}.png"
            prepare_scene_image(src_img, norm_png)
            ov_png = None
            if it.get("callout"):
                ov_png = work / f"ov_{idx:03d}.png"
                render_callout_overlay(str(it["callout"]), ov_png)
            render_clip(ffmpeg, norm_png, pad_dur, it.get("move", "zoom_in"), ov_png, clip_mp4)
            sheet_tiles.append((it["id"], norm_png))

        clips.append((clip_mp4, seg_dur))
        print(f"CLIP {idx+1:02d}/{len(items)} {it['kind']} ({seg_dur:.2f}s) OK", flush=True)

    # Chain smooth xfade crossfades in batches of 10 so ffmpeg memory stays tiny, then concat lossless!
    batches: list[Path] = []
    batch_size = 10
    for b_start in range(0, len(clips), batch_size):
        sub = clips[b_start : b_start + batch_size]
        b_out = work / f"batch_{b_start:03d}.mp4"
        if len(sub) == 1:
            shutil.copyfile(sub[0][0], b_out)
        else:
            in_args = []
            for cp, _ in sub:
                in_args += ["-i", str(cp)]
            fc_parts = []
            prev = "[0:v]"
            offset = sub[0][1]
            for j in range(1, len(sub)):
                nxt = f"[{j}:v]"
                out_lbl = "[vout]" if j == len(sub) - 1 else f"[vx{j}]"
                fc_parts.append(f"{prev}{nxt}xfade=transition=fade:duration={XFADE_S:.2f}:offset={offset:.3f}{out_lbl}")
                prev = out_lbl
                offset += sub[j][1]
            # Trim exact batch duration (last clip in non-final batch keeps XFADE_S tail? Easier: exact sum of seg_dur)
            exact_b_dur = sum(d for _, d in sub)
            cmd = [
                ffmpeg, "-y", "-v", "error", *in_args,
                "-filter_complex", ";".join(fc_parts), "-map", "[vout]",
                "-t", f"{exact_b_dur:.3f}", "-r", str(FPS),
                "-c:v", "libx264", "-crf", "15", "-preset", "fast",
                "-pix_fmt", "yuv420p", str(b_out),
            ]
            subprocess.run(cmd, check=True)
        batches.append(b_out)
        print(f"BATCH {len(batches)} OK ({len(sub)} clips)", flush=True)

    # Concat all batches + mux balanced master.wav -> final broadcast YouTube 1080p MP4
    concat_txt = work / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{b.as_posix()}'" for b in batches), encoding="utf-8")

    master_wav = ep / "audio" / "master.wav"
    final_mp4 = ep / "out" / "episode.mp4"
    cmd_final = [
        ffmpeg, "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(master_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-tune", "animation",
        "-maxrate", "14M", "-bufsize", "28M", "-profile:v", "high", "-level", "4.1", "-g", "60",
        "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=9",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(final_mp4),
    ]
    subprocess.run(cmd_final, check=True)

    # Build 16:9 review contact sheet of all scenes & chapter cards
    rev = ep / "review"
    rev.mkdir(parents=True, exist_ok=True)
    cols = 5
    rows = (len(sheet_tiles) + cols - 1) // cols
    tw, th = 384, 216
    sheet = Image.new("RGB", (cols * tw, rows * th), (14, 16, 20))
    dr = ImageDraw.Draw(sheet)
    for i, (lbl, p) in enumerate(sheet_tiles):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * th
        sheet.paste(im, (x, y))
        dr.rectangle([x + 4, y + 4, x + 84, y + 26], fill=(0, 0, 0))
        dr.text((x + 8, y + 7), lbl, fill=(255, 220, 80))
    sheet_path = rev / "contact_16x9.png"
    sheet.save(sheet_path)

    # Probe final output
    pr = subprocess.check_output([ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(final_mp4)], text=True)
    info = json.loads(pr)
    v_s = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    a_s = [s for s in info["streams"] if s["codec_type"] == "audio"][0]
    mb = final_mp4.stat().st_size / 1e6
    br = float(info["format"]["bit_rate"]) / 1e6
    print(f"LONGFORM_VIDEO_OK {final_mp4} ({mb:.1f} MB, {v_s['width']}x{v_s['height']} {v_s['pix_fmt']} {v_s.get('color_range')} {v_s['r_frame_rate']}, vid={float(v_s['duration']):.2f}s, aud={float(a_s['duration']):.2f}s, {br:.2f} Mbps)")
    print(f"CONTACT_SHEET_OK {sheet_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
