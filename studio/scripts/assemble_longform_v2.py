"""Long-form assembler v2: word-locked sub-shots cut from the stills, rendered frame by frame.

Reads (all under <ep>):
  audio/timeline.json   from build_longform_voice_v2.py (shots with start_s/end_s, chapters, words)
  audio/master.wav      from synth_longform_audio.py (or voice.wav with --voice-only)
  regions.json          {"s01": {"regions": [{"id": "full", "box": [x, y, w, h]}, ...]}, ...}
  episode.json          "frames_dir" (relative to <ep>, default "frames"); extra cards live in <ep>/gfx/<id>.png

Every shot is a 16:9 box on a 1920x1080 still. The camera never stops: each shot drifts (in / out / left /
right) inside its box, hard-cuts to the next box on the same still, and dissolves over 5 frames when the
still changes. Callouts and chapter titles are overlays, so there are no silent cards.

Usage:
  python assemble_longform_v2.py <ep>                 full render -> out/episode.mp4
  python assemble_longform_v2.py <ep> --sheet         review/shots_NN.png (first+last frame of every shot), no video
  python assemble_longform_v2.py <ep> --start 0 --end 30 --out out/preview.mp4
"""
from __future__ import annotations

import argparse
import json
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FPS = 30
W, H = 1920, 1080
DISSOLVE_F = 5
DRIFT = 0.075          # fraction of the box the camera travels inside one shot
CAPTION_Y = 930


def find_bin(name: str) -> str:
    cfg = Path(__file__).resolve().parent.parent.parent / "config.json"
    if cfg.exists():
        d = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if d and (Path(d) / f"{name}.exe").exists():
            return str(Path(d) / f"{name}.exe")
    return name


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    for p in ([r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf"] if bold
              else [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf"]):
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def font_display(size: int) -> ImageFont.FreeTypeFont:
    for p in [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\ariblk.ttf", r"C:\Windows\Fonts\arialbd.ttf"]:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


class Stills:
    def __init__(self, ep: Path, meta: dict):
        self.dirs = [ep / meta.get("frames_dir", "frames"), ep / "gfx"]

    @lru_cache(maxsize=6)
    def get(self, image_id: str) -> Image.Image:
        for d in self.dirs:
            p = d / f"{image_id}.png"
            if p.exists():
                im = Image.open(p).convert("RGB")
                if im.size != (W, H):
                    im = im.resize((W, H), Image.Resampling.LANCZOS)
                return im
        raise SystemExit(f"Missing still: {image_id}.png in {[str(d) for d in self.dirs]}")


def ease(u: float) -> float:
    """Mostly linear with a soft settle, so there is never a zero-speed frame."""
    u = min(max(u, 0.0), 1.15)
    s = u * u * (3 - 2 * u) if u <= 1 else u
    return 0.3 * s + 0.7 * u


def camera(box: list[float], move: str, u: float) -> tuple[float, float, float, float]:
    """Source rectangle (x0, y0, x1, y1) for progress u in [0, 1] inside the shot's box."""
    x, y, w, h = box
    k = 1.0 - DRIFT
    sw, sh = w * k, h * k
    e = ease(u)
    if move == "in":
        cw, ch = w + (sw - w) * e, h + (sh - h) * e
        cx, cy = x + (w - cw) / 2, y + (h - ch) / 2
    elif move == "out":
        cw, ch = sw + (w - sw) * e, sh + (h - sh) * e
        cx, cy = x + (w - cw) / 2, y + (h - ch) / 2
    elif move in ("left", "right"):
        cw, ch = sw, sh
        a, b = (0.0, w - sw) if move == "right" else (w - sw, 0.0)
        cx, cy = x + a + (b - a) * e, y + (h - sh) / 2
    elif move in ("up", "down"):
        cw, ch = sw, sh
        a, b = (0.0, h - sh) if move == "down" else (h - sh, 0.0)
        cx, cy = x + (w - sw) / 2, y + a + (b - a) * e
    else:
        raise SystemExit(f"unknown move {move}")
    cx = min(max(cx, 0.0), W - cw)
    cy = min(max(cy, 0.0), H - ch)
    return (cx, cy, cx + cw, cy + ch)


def render_view(still: Image.Image, rect: tuple[float, float, float, float]) -> Image.Image:
    return still.transform((W, H), Image.Transform.EXTENT, rect, resample=Image.Resampling.BICUBIC)


# ---------- overlays ----------

def badge(text: str) -> tuple[Image.Image, tuple[int, int]]:
    """Fact badge, upper-left: dark pill, amber bar."""
    f = font(46)
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 34, 22
    im = Image.new("RGBA", (tw + px * 2 + 16, th + py * 2 + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=12, fill=(14, 18, 26, 225),
                        outline=(238, 184, 52, 240), width=3)
    d.rectangle([0, 9, 11, im.height - 10], fill=(244, 198, 72, 255))
    d.text((px + 8, py - bb[1]), text, font=f, fill=(252, 248, 236, 255))
    return im, (64, 60)


def chapter_title(num: int, title: str) -> tuple[Image.Image, tuple[int, int]]:
    """Chapter title as a lower-third band over the picture (replaces the silent 3.2 s card)."""
    ft, fn = font_display(84), font(34)
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    size = 84
    while size > 52:
        ft = font_display(size)
        if d.textbbox((0, 0), title.upper(), font=ft)[2] <= W - 260:
            break
        size -= 4
    bb = d.textbbox((0, 0), title.upper(), font=ft)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    im = Image.new("RGBA", (W, th + 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for yy in range(im.height):
        a = int(215 * min(1.0, yy / 46))
        d.line([(0, yy), (W, yy)], fill=(12, 15, 22, a))
    d.rectangle([100, 40, 100 + 8, im.height - 34], fill=(244, 198, 72, 255))
    d.text((132, 38), f"PART {num}", font=fn, fill=(244, 198, 72, 255))
    d.text((130, 86 - bb[1]), title.upper(), font=ft, fill=(252, 248, 236, 255))
    return im, (0, H - im.height)


def caption_img(text: str) -> tuple[Image.Image, tuple[int, int]]:
    f = font(58)
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d.textbbox((0, 0), text, font=f, stroke_width=7)
    im = Image.new("RGBA", (bb[2] - bb[0] + 24, bb[3] - bb[1] + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((12 - bb[0], 12 - bb[1]), text, font=f, fill=(255, 255, 255, 255), stroke_width=7, stroke_fill=(10, 10, 14, 255))
    return im, ((W - im.width) // 2, CAPTION_Y - im.height // 2)


def caption_chunks(words: list[dict], max_chars: int = 30, max_gap: float = 0.45) -> list[dict]:
    """Group word timings into short phrase captions, breaking on punctuation gaps."""
    out, cur = [], []
    for i, w in enumerate(words):
        if cur and (len(" ".join(x["w"] for x in cur)) + len(w["w"]) + 1 > max_chars or w["s"] - cur[-1]["e"] > max_gap):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    res = []
    for i, c in enumerate(out):
        end = c[-1]["e"] + 0.18
        if i + 1 < len(out):
            end = min(end + 0.4, out[i + 1][0]["s"])
        res.append({"s": c[0]["s"], "e": end, "text": " ".join(x["w"] for x in c)})
    return res


def paste_alpha(frame: Image.Image, ov: Image.Image, xy: tuple[int, int], alpha: float) -> None:
    if alpha <= 0.01:
        return
    if alpha < 0.99:
        ov = ov.copy()
        ov.putalpha(ov.getchannel("A").point(lambda v: int(v * alpha)))
    frame.paste(ov, xy, ov)


def fade(t: float, s: float, e: float, d_in: float = 0.25, d_out: float = 0.3) -> float:
    if t < s or t > e:
        return 0.0
    return min(1.0, (t - s) / d_in, (e - t) / d_out)


# ---------- main ----------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--out", default="out/episode.mp4")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--captions", action="store_true", help="burn phrase captions (otherwise upload captions.srt)")
    ap.add_argument("--voice-only", action="store_true")
    ap.add_argument("--crf", default="16")
    args = ap.parse_args()
    ep = args.episode.resolve()

    meta = json.loads((ep / "episode.json").read_text(encoding="utf-8"))
    tl = json.loads((ep / "audio" / "timeline.json").read_text(encoding="utf-8"))
    regions = json.loads((ep / "regions.json").read_text(encoding="utf-8"))
    stills = Stills(ep, meta)
    shots = tl["shots"]
    total = float(tl["duration_s"])

    # resolve boxes and moves
    cycle = ["in", "out"]
    for i, s in enumerate(shots):
        regs = {r["id"]: r["box"] for r in regions.get(s["image"], {}).get("regions", [])}
        regs.setdefault("full", [0, 0, W, H])
        if s["region"] not in regs:
            raise SystemExit(f"shot {i} [{s['image']}:{s['region']}]: unknown region (have {sorted(regs)})")
        s["box"] = [float(v) for v in regs[s["region"]]]
        if s["move"] == "auto":
            s["move"] = "in" if s["region"] != "full" and s["box"][2] < 1100 else cycle[i % 2]
        s["f0"] = int(round(s["start_s"] * FPS))
    n_frames = int(round(total * FPS))
    for i, s in enumerate(shots):
        s["f1"] = shots[i + 1]["f0"] if i + 1 < len(shots) else n_frames
        stills.get(s["image"]) if args.sheet else None

    def view(i: int, f: int) -> Image.Image:
        s = shots[i]
        u = (f - s["f0"] + 0.5) / max(1, s["f1"] - s["f0"])
        return render_view(stills.get(s["image"]), camera(s["box"], s["move"], u))

    # overlays: (start, end, image, xy)
    overlays = []
    co = [s for s in shots if s.get("callout")]
    for j, s in enumerate(co):
        im, xy = badge(s["callout"])
        hold = float(s.get("hold", 0)) or max(2.6, s["end_s"] - s["start_s"] - 0.2)
        a0 = s["start_s"] + 0.35
        a1 = a0 + hold
        if j + 1 < len(co):  # never two badges at once
            a1 = min(a1, co[j + 1]["start_s"] + 0.2)
        overlays.append((a0, a1, im, xy))
    for c in tl["chapters"][1:]:
        im, xy = chapter_title(c["id"], c["title"])
        t0 = next(s["start_s"] for s in shots if s["chapter"] == c["id"])  # title arrives with the chapter's first picture
        overlays.append((t0 + 0.1, t0 + 3.6, im, xy))
    if args.captions:
        for c in caption_chunks(tl["words"]):
            im, xy = caption_img(c["text"])
            overlays.append((c["s"] - 0.03, c["e"], im, xy))
    overlays.sort(key=lambda o: o[0])

    def compose(f: int, i: int) -> Image.Image:
        s = shots[i]
        fr = view(i, f)
        k = f - s["f0"]
        if i > 0 and k < DISSOLVE_F and shots[i - 1]["image"] != s["image"]:
            prev = view(i - 1, f)
            fr = Image.blend(prev, fr, (k + 1) / (DISSOLVE_F + 1))
        t = f / FPS
        for (a, b, im, xy) in overlays:
            if a - 0.1 <= t <= b + 0.1:
                d = (0.08, 0.08) if im.height < 110 and xy[1] > 700 else (0.25, 0.3)
                paste_alpha(fr, im, xy, fade(t, a, b, *d))
        return fr

    if args.sheet:
        rev = ep / "review"
        rev.mkdir(exist_ok=True)
        tw, th, cols, per = 384, 216, 8, 64
        tiles = []
        for i, s in enumerate(shots):
            for f in (s["f0"] + (DISSOLVE_F if i else 0), s["f1"] - 1):
                im = compose(f, i).resize((tw, th), Image.Resampling.BILINEAR)
                d = ImageDraw.Draw(im)
                lab = f"{i:03d} {int(f / FPS) // 60}:{int(f / FPS) % 60:02d} {s['image']}:{s['region']} {(s['f1'] - s['f0']) / FPS:.1f}s"
                d.rectangle([0, th - 20, tw, th], fill=(0, 0, 0))
                d.text((4, th - 17), lab, fill=(255, 220, 80))
                tiles.append(im)
        for p in range(0, len(tiles), per):
            sub = tiles[p:p + per]
            sheet = Image.new("RGB", (cols * tw, ((len(sub) + cols - 1) // cols) * th), (14, 16, 20))
            for j, im in enumerate(sub):
                sheet.paste(im, ((j % cols) * tw, (j // cols) * th))
            out = rev / f"shots_{p // per:02d}.png"
            sheet.save(out)
            print("SHEET", out)
        return 0

    f_a = int(round(args.start * FPS))
    f_b = min(n_frames, int(round(args.end * FPS))) if args.end else n_frames
    audio = ep / "audio" / ("voice.wav" if args.voice_only else "master.wav")
    out = ep / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [find_bin("ffmpeg"), "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-ss", f"{f_a / FPS:.3f}", "-t", f"{(f_b - f_a) / FPS:.3f}", "-i", str(audio),
           "-map", "0:v:0", "-map", "1:a:0",
           "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p",
           "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:v", "libx264", "-crf", args.crf, "-preset", "medium", "-tune", "animation",
           "-maxrate", "16M", "-bufsize", "32M", "-profile:v", "high", "-level", "4.1", "-g", "60",
           "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=11",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    i = 0
    for f in range(f_a, f_b):
        while shots[i]["f1"] <= f:
            i += 1
        proc.stdin.write(compose(f, i).tobytes())
        if (f - f_a) % 900 == 0:
            print(f"frame {f - f_a}/{f_b - f_a}", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg failed")
    pr = json.loads(subprocess.check_output([find_bin("ffprobe"), "-v", "error", "-show_format", "-show_streams",
                                             "-of", "json", str(out)], text=True))
    v = [x for x in pr["streams"] if x["codec_type"] == "video"][0]
    a = [x for x in pr["streams"] if x["codec_type"] == "audio"][0]
    print(f"LONGFORM_V2_OK {out} {v['width']}x{v['height']} {v['r_frame_rate']} vid={float(v['duration']):.2f}s "
          f"aud={float(a['duration']):.2f}s {float(pr['format']['bit_rate']) / 1e6:.2f} Mbps "
          f"{out.stat().st_size / 1e6:.1f} MB, {len(shots)} shots")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
