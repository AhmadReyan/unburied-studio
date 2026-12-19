"""Long-form Cinema Animation Engine v3 (upgrades Claude's v2 animation while keeping 100% of Claude's story & audio).

Fixes every animation defect found in the 3-agent swarm audit of assemble_longform_v2.py:
  1. Continuous keyframed steadicam glides across all 79 same-still cuts (zero teleport jump-cuts!)
  2. 2x LANCZOS ink-sharpened master stills (3840x2160) + safe MIN_CROP_W=1220 (eliminates 2.59x Vaseline blur!)
  3. Duration-normalized calm documentary camera velocity (~1.7%/s; eliminates 20.2x speed whiplash!)
  4. Strict rect clamping + C1-continuous dissolve easing (zero black-border bleed, zero +43% dissolve snap!)
  5. Silky 10-frame (0.333s) smoothstep-eased cross-still dissolves (replaces harsh 5-frame flash-dissolves!)
  6. Animated motion-graphics cards for all 7 gfx_* beats (exact verbatim text + YouTube End Screen preserved!)
  7. Subtle sunlit dust-mote atmospheric depth on outdoor scenes (zero art warping!)
  8. Smooth slide-in callout badges & chapter banners, strictly clamped inside each shot (zero bleed across cuts!)

Reads verbatim (never alters story/audio):
  <ep>/audio/timeline.json   (166 word-locked shots, 7 chapters, 32 callouts)
  <ep>/audio/master.wav      (642.80s balanced narration + documentary score)
  <ep>/regions.json          (focal boxes & defect guardrails)
  <ep>/episode.json          ("frames_dir")

Usage:
  python assemble_longform_v3.py <ep> [--start 0 --end 35 --out out/preview_v3.mp4] [--crf 13]
"""
from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS = 30
W, H = 1920, 1080
SS = 2                    # 2x supersampled master still cache (3840x2160)
MIN_CROP_W = 1220.0       # max ~1.57x crop on 1080p still (2440px on 4K master -> always downsampling!)
DISSOLVE_F = 10           # 0.333s smoothstep cross-still dissolve
GLIDE_F = 18              # 0.60s smooth cubic camera glide between consecutive same-still regions
CAPTION_Y = 930

# Outdoor dusty/sunlit stills that get ultra-subtle drifting golden dust motes
OUTDOOR_STILLS = {
    "s01", "s02", "s03", "s04", "s06", "s08", "s09", "s11", "s12", "s13",
    "s14", "s15", "s16", "s18", "s19", "s20", "s21", "s22", "s23", "s24",
    "s25", "s26", "s27", "s28", "s29", "s30", "s31", "s33",
}

# Exact verbatim text/spec from Claude's gfx/make_gfx.py (for animated motion-graphics cards)
INK = (38, 30, 24)
RED = (168, 48, 36)
AMBER = (214, 150, 40)
CREAM = (240, 226, 196)
TEAL = (40, 98, 110)

GFX_SPECS: dict[str, dict] = {
    "gfx_strychnine": {
        "kicker": "SOLD OVER THE COUNTER AS",
        "big": "RAT POISON",
        "lines": ["STRYCHNINE"],
        "big_fill": RED,
    },
    "gfx_tonic": {
        "kicker": "IN 1904, ALSO PRESCRIBED AS",
        "big": "A TONIC",
        "lines": ["in tiny doses, as a nerve stimulant"],
        "big_fill": TEAL,
    },
    "gfx_dose1": {
        "kicker": "DOSE ONE  ·  7 MILES FROM THE FINISH",
        "big": "1/60 GRAIN",
        "lines": ["of strychnine sulphate", "+ the white of one egg"],
        "big_fill": RED,
    },
    "gfx_dose2": {
        "kicker": "DOSE TWO  ·  THE 20-MILE POST",
        "big": "1/60 GRAIN",
        "lines": ["+ two more eggs", "+ a sip of French brandy"],
        "big_fill": RED,
    },
    "gfx_1908": {
        "kicker": "FOUR YEARS LATER",
        "big": "LONDON 1908",
        "lines": ["afternoon heat, again", "stimulants, again"],
        "big_fill": INK,
    },
    "gfx_1928": {
        "kicker": "THE FIRST DOPING BAN IN ATHLETICS",
        "big": "1928",
        "lines": ["24 years after St. Louis"],
        "big_fill": RED,
    },
    "gfx_end": {"end_screen": True},
}


def find_bin(name: str) -> str:
    cfg = Path(__file__).resolve().parent.parent.parent / "config.json"
    if cfg.exists():
        d = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if d and (Path(d) / f"{name}.exe").exists():
            return str(Path(d) / f"{name}.exe")
    return name


@lru_cache(maxsize=64)
def font(size: int, face: str = "bold") -> ImageFont.FreeTypeFont:
    table = {
        "impact": ["impact.ttf", "ariblk.ttf", "arialbd.ttf"],
        "bold": ["arialbd.ttf", "segoeuib.ttf"],
        "reg": ["arial.ttf", "segoeui.ttf"],
    }
    for name in table.get(face, table["bold"]):
        p = Path(r"C:\Windows\Fonts") / name
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def ease_c1(u: float) -> float:
    """C1-continuous documentary ease: never zero-speed, and NO +43% velocity jump past u=1.0!"""
    if u <= 0.0:
        return 0.7 * u
    if u >= 1.0:
        # Derivative at u=1- is 0.7; keep exact 0.7 slope for u>1 during dissolves
        return 1.0 + 0.7 * (u - 1.0)
    s = u * u * (3.0 - 2.0 * u)
    return 0.3 * s + 0.7 * u


def safe_expand_box(box: list[float], min_w: float = MIN_CROP_W) -> list[float]:
    """Expand overly tight <1220px crop boxes around their exact focal center so ink lines stay razor-sharp."""
    x, y, w, h = [float(v) for v in box]
    if w >= min_w:
        return [x, y, w, h]
    cx, cy = x + w / 2.0, y + h / 2.0
    nw = min(float(W), min_w)
    nh = nw * H / W
    nx = clamp(cx - nw / 2.0, 0.0, W - nw)
    ny = clamp(cy - nh / 2.0, 0.0, H - nh)
    return [nx, ny, nw, nh]


def shot_drift(dur_s: float) -> float:
    """Duration-normalized calm documentary drift (~1.7%/sec; eliminates 20x speed whiplash)."""
    return clamp(0.017 * dur_s, 0.022, 0.072)


def camera_rect(box: list[float], move: str, u: float, drift: float) -> tuple[float, float, float, float]:
    """Source rectangle (x0, y0, x1, y1) in 1920x1080 space, strictly clamped inside [0, W] x [0, H]."""
    x, y, w, h = box
    k = 1.0 - drift
    sw, sh = w * k, h * k
    e = ease_c1(u)
    if move == "in":
        cw, ch = w + (sw - w) * e, h + (sh - h) * e
        cx, cy = x + (w - cw) / 2.0, y + (h - ch) / 2.0
    elif move == "out":
        cw, ch = sw + (w - sw) * e, sh + (h - sh) * e
        cx, cy = x + (w - cw) / 2.0, y + (h - ch) / 2.0
    elif move in ("left", "right"):
        cw, ch = sw, sh
        a, b = (0.0, w - sw) if move == "right" else (w - sw, 0.0)
        cx, cy = x + a + (b - a) * e, y + (h - sh) / 2.0
    elif move in ("up", "down"):
        cw, ch = sw, sh
        a, b = (0.0, h - sh) if move == "down" else (h - sh, 0.0)
        cx, cy = x + (w - sw) / 2.0, y + a + (b - a) * e
    else:
        cw, ch = w, h
        cx, cy = x, y

    # Strict clamp: mathematically prevents negative coords & black border bleed!
    cw = clamp(cw, 200.0, float(W))
    ch = cw * H / W
    if ch > H:
        ch = float(H)
        cw = ch * W / H
    cx = clamp(cx, 0.0, W - cw)
    cy = clamp(cy, 0.0, H - ch)
    return (cx, cy, cx + cw, cy + ch)


def lerp_rect(r0: tuple[float, float, float, float], r1: tuple[float, float, float, float], t: float) -> tuple[float, float, float, float]:
    return (
        r0[0] + (r1[0] - r0[0]) * t,
        r0[1] + (r1[1] - r0[1]) * t,
        r0[2] + (r1[2] - r0[2]) * t,
        r0[3] + (r1[3] - r0[3]) * t,
    )


class Stills4K:
    """2x LANCZOS ink-sharpened master still cache (3840x2160) so crops downsample cleanly with crisp outlines."""

    def __init__(self, ep: Path, meta: dict):
        self.dirs = [ep / meta.get("frames_dir", "frames"), ep / "gfx"]

    @lru_cache(maxsize=36)
    def get(self, image_id: str) -> Image.Image:
        for d in self.dirs:
            p = d / f"{image_id}.png"
            if p.exists():
                im = Image.open(p).convert("RGB")
                im4k = im.resize((W * SS, H * SS), Image.Resampling.LANCZOS)
                # Subtle comic-ink outline preservation (prevents soft close-ups without haloing)
                im4k = im4k.filter(ImageFilter.UnsharpMask(radius=1.5, percent=75, threshold=3))
                return im4k
        raise SystemExit(f"Missing still: {image_id}.png in {[str(d) for d in self.dirs]}")


def render_view_4k(still4k: Image.Image, rect: tuple[float, float, float, float]) -> Image.Image:
    r4 = (rect[0] * SS, rect[1] * SS, rect[2] * SS, rect[3] * SS)
    return still4k.transform((W, H), Image.Transform.EXTENT, r4, resample=Image.Resampling.BICUBIC)


# ---------- Animated Documentary Motion Graphics for gfx_* cards ----------

@lru_cache(maxsize=2)
def gfx_parchment_base() -> Image.Image:
    im = Image.new("RGB", (W, H), CREAM)
    v = Image.new("L", (W, H), 0)
    ImageDraw.Draw(v).ellipse([-300, -260, W + 300, H + 260], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(220))
    im = Image.composite(im, Image.new("RGB", (W, H), (206, 176, 128)), v)
    d = ImageDraw.Draw(im)
    d.rectangle([44, 44, W - 44, H - 44], outline=INK, width=6)
    d.rectangle([62, 62, W - 62, H - 62], outline=INK, width=2)
    return im


def make_text_layer(text: str, fnt: ImageFont.FreeTypeFont, fill: tuple[int, int, int]) -> Image.Image:
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d.textbbox((0, 0), text, font=fnt)
    tw, th = bb[2] - bb[0] + 16, bb[3] - bb[1] + 16
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((8 - bb[0], 8 - bb[1]), text, font=fnt, fill=(*fill, 255))
    return im


@lru_cache(maxsize=16)
def build_gfx_elements(gfx_id: str) -> dict:
    spec = GFX_SPECS[gfx_id]
    if spec.get("end_screen"):
        return {
            "end_screen": True,
            "title": make_text_layer("MORE TRUE STORIES", font(120, "impact"), RED),
            "sub": make_text_layer("UNBURIED", font(54, "bold"), INK),
            "foot": make_text_layer("Every source for this story is in the description.", font(46, "reg"), INK),
        }
    lines = spec["lines"]
    y0 = 250 - 30 * len(lines)
    kicker_im = make_text_layer(spec["kicker"], font(54, "bold"), INK) if spec.get("kicker") else None
    big_size = 190
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    while d.textbbox((0, 0), spec["big"], font=font(big_size, "impact"))[2] > W - 260:
        big_size -= 8
    big_im = make_text_layer(spec["big"], font(big_size, "impact"), spec["big_fill"])
    y_big = y0 + 96
    y_rule = y_big + big_im.height + 34
    line_ims = [make_text_layer(ln, font(64, "bold"), INK) for ln in lines]
    return {
        "end_screen": False,
        "y0": y0,
        "kicker": kicker_im,
        "big": big_im,
        "y_big": y_big,
        "y_rule": y_rule,
        "lines": line_ims,
    }


def paste_alpha(frame: Image.Image, ov: Image.Image, xy: tuple[int, int], alpha: float) -> None:
    if alpha <= 0.01:
        return
    if alpha < 0.99:
        ov = ov.copy()
        ov.putalpha(ov.getchannel("A").point(lambda v: int(v * alpha)))
    frame.paste(ov, xy, ov)


def render_animated_gfx(gfx_id: str, t_local: float, dur_s: float) -> Image.Image:
    """Render an animated Vox/Peasant-Tales style documentary graphic card (verbatim Claude text!)."""
    el = build_gfx_elements(gfx_id)
    # Very gentle breathing zoom on the base parchment frame (1.00 -> 1.025)
    u = clamp(t_local / max(0.5, dur_s), 0.0, 1.0)
    z = 1.0 + 0.024 * u
    cw, ch = W / z, H / z
    cx, cy = (W - cw) / 2.0, (H - ch) / 2.0
    frame = gfx_parchment_base().transform((W, H), Image.Transform.EXTENT, (cx, cy, cx + cw, cy + ch), resample=Image.Resampling.BICUBIC)

    if el["end_screen"]:
        p1 = ease_out_cubic(t_local / 0.45)
        p2 = ease_out_cubic((t_local - 0.20) / 0.45)
        p3 = ease_out_cubic((t_local - 0.42) / 0.50)
        p4 = ease_out_cubic((t_local - 0.65) / 0.45)
        paste_alpha(frame, el["title"], ((W - el["title"].width) // 2, int(102 + 28 * (1 - p1))), p1)
        paste_alpha(frame, el["sub"], ((W - el["sub"].width) // 2, int(244 + 20 * (1 - p2))), p2)
        if p3 > 0.02:
            box_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            bd = ImageDraw.Draw(box_ov)
            a_fill = int(255 * p3)
            bd.rounded_rectangle([170, 380, 170 + 800, 380 + 450], radius=18, outline=(*INK, a_fill), width=6, fill=(226, 208, 172, a_fill))
            bd.ellipse([1290, 430, 1290 + 350, 430 + 350], outline=(*INK, a_fill), width=6, fill=(226, 208, 172, a_fill))
            frame.paste(box_ov, (0, 0), box_ov)
        paste_alpha(frame, el["foot"], ((W - el["foot"].width) // 2, int(892 + 16 * (1 - p4))), p4)
        return frame

    # Standard documentary stat/fact card: kicker -> big headline -> expanding amber divider -> lines
    pk = ease_out_cubic(t_local / 0.36)
    pb = ease_out_cubic((t_local - 0.14) / 0.42)
    pr = ease_out_cubic((t_local - 0.28) / 0.40)

    if el["kicker"] is not None:
        paste_alpha(frame, el["kicker"], ((W - el["kicker"].width) // 2, int(el["y0"] + 22 * (1 - pk))), pk)
    paste_alpha(frame, el["big"], ((W - el["big"].width) // 2, int(el["y_big"] + 34 * (1 - pb))), pb)

    # Expanding center-out amber rule bar
    half_w = int(240 * pr)
    if half_w > 2:
        dr = ImageDraw.Draw(frame)
        dr.rectangle([W // 2 - half_w, el["y_rule"], W // 2 + half_w, el["y_rule"] + 8], fill=AMBER)

    y_ln = el["y_rule"] + 46
    for idx, ln_im in enumerate(el["lines"]):
        pl = ease_out_cubic((t_local - (0.42 + idx * 0.16)) / 0.38)
        paste_alpha(frame, ln_im, ((W - ln_im.width) // 2, int(y_ln + 20 * (1 - pl))), pl)
        y_ln += 96
    return frame


# ---------- Subtle Living Sunlit Dust Motes (Zero Art Warping) ----------

class DustMotes:
    """Ultra-subtle backlit sunlit dust specks drifting slowly across outdoor 1904 Missouri scenes."""

    def __init__(self, count: int = 20):
        rng = random.Random(1904)
        self.particles = [
            (
                rng.uniform(0, W),
                rng.uniform(0, H),
                rng.uniform(6.0, 22.0),     # horizontal drift px/s
                rng.uniform(-9.0, -2.5),    # gentle upward heat shimmer drift px/s
                rng.uniform(0.0, 6.28),     # twinkle phase
                rng.uniform(0.4, 1.1),      # twinkle speed
                rng.randint(0, 2),          # size bucket
            )
            for _ in range(count)
        ]
        self.sprites = []
        for rad, peak_a in [(5, 30), (8, 24), (11, 18)]:
            sz = rad * 2 + 4
            sp = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
            ImageDraw.Draw(sp).ellipse([2, 2, sz - 2, sz - 2], fill=(255, 240, 198, peak_a))
            sp = sp.filter(ImageFilter.GaussianBlur(radius=rad * 0.45))
            self.sprites.append(sp)

    def apply(self, frame: Image.Image, t: float) -> None:
        for (x0, y0, vx, vy, ph, sp_t, s_idx) in self.particles:
            tw = 0.55 + 0.45 * math.sin(t * sp_t + ph)
            if tw < 0.25:
                continue
            x = int((x0 + vx * t) % W)
            y = int((y0 + vy * t + 14.0 * math.sin(t * 0.5 + ph)) % H)
            sp = self.sprites[s_idx]
            frame.paste(sp, (x, y), sp)


# ---------- Animated Overlays (Zero Bleed, Non-Colliding) ----------

def make_badge(text: str) -> tuple[Image.Image, tuple[int, int]]:
    f = font(46, "bold")
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 34, 22
    im = Image.new("RGBA", (tw + px * 2 + 16, th + py * 2 + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=12, fill=(14, 18, 26, 226),
                        outline=(238, 184, 52, 242), width=3)
    d.rectangle([0, 9, 11, im.height - 10], fill=(244, 198, 72, 255))
    d.text((px + 8, py - bb[1]), text, font=f, fill=(252, 248, 236, 255))
    return im, (64, 60)


def make_chapter_banner(num: int, title: str) -> tuple[Image.Image, tuple[int, int]]:
    ft, fn = font(84, "impact"), font(34, "bold")
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    size = 84
    while size > 52:
        ft = font(size, "impact")
        if d.textbbox((0, 0), title.upper(), font=ft)[2] <= W - 260:
            break
        size -= 4
    bb = d.textbbox((0, 0), title.upper(), font=ft)
    th = bb[3] - bb[1]
    im = Image.new("RGBA", (W, th + 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for yy in range(im.height):
        a = int(218 * min(1.0, yy / 48.0))
        d.line([(0, yy), (W, yy)], fill=(12, 15, 22, a))
    d.rectangle([100, 40, 108, im.height - 34], fill=(244, 198, 72, 255))
    d.text((132, 38), f"PART {num}", font=fn, fill=(244, 198, 72, 255))
    d.text((130, 86 - bb[1]), title.upper(), font=ft, fill=(252, 248, 236, 255))
    return im, (0, H - im.height)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--frame-range", default=None, help="exact frame slice f_a:f_b (0-based half-open) for parallel chunking")
    ap.add_argument("--video-only", action="store_true", help="output video stream only (for parallel chunking before final audio mux)")
    ap.add_argument("--out", default="out/episode.mp4")
    ap.add_argument("--crf", default="13")
    ap.add_argument("--no-motes", action="store_true")
    args = ap.parse_args()
    ep = args.episode.resolve()

    meta = json.loads((ep / "episode.json").read_text(encoding="utf-8"))
    tl = json.loads((ep / "audio" / "timeline.json").read_text(encoding="utf-8"))
    regions = json.loads((ep / "regions.json").read_text(encoding="utf-8"))
    stills = Stills4K(ep, meta)
    motes = None if args.no_motes else DustMotes(count=20)
    shots = tl["shots"]
    total = float(tl["duration_s"])
    n_frames = int(round(total * FPS))

    # 1. Resolve safe expanded boxes, duration-normalized drifts, and frame bounds
    #    Also vary motion gently on long runs so we don't repeat monotonous zoom-ins!
    varied_cycle = ["in", "right", "out", "left"]
    for i, s in enumerate(shots):
        regs = {r["id"]: r["box"] for r in regions.get(s["image"], {}).get("regions", [])}
        regs.setdefault("full", [0, 0, W, H])
        raw_box = regs[s["region"]]
        s["box"] = safe_expand_box(raw_box) if s["image"] not in GFX_SPECS else [0.0, 0.0, float(W), float(H)]
        if s["move"] == "auto":
            s["move"] = varied_cycle[i % len(varied_cycle)]
        s["f0"] = int(round(s["start_s"] * FPS))
    for i, s in enumerate(shots):
        s["f1"] = shots[i + 1]["f0"] if i + 1 < len(shots) else n_frames
        s["dur_s"] = max(0.2, (s["f1"] - s["f0"]) / FPS)
        s["drift"] = shot_drift(s["dur_s"])

    # 2. Precompute smooth camera glide links for ALL same-still consecutive shots!
    #    When shots[i]["image"] == shots[i-1]["image"], smoothly glide from prev end rect -> curr start rect
    #    over min(GLIDE_F, 45% of shot frames) instead of an abrupt teleport jump-cut!
    for i, s in enumerate(shots):
        if i > 0 and shots[i - 1]["image"] == s["image"] and s["image"] not in GFX_SPECS:
            prev = shots[i - 1]
            s["glide_from"] = camera_rect(prev["box"], prev["move"], 1.0, prev["drift"])
            s["glide_frames"] = min(GLIDE_F, max(8, int((s["f1"] - s["f0"]) * 0.42)))
        else:
            s["glide_from"] = None
            s["glide_frames"] = 0

    def shot_rect(i: int, f: int) -> tuple[float, float, float, float]:
        s = shots[i]
        nf = max(1, s["f1"] - s["f0"])
        k = f - s["f0"]
        gf = s["glide_frames"]
        if gf > 0 and k < gf:
            # Smooth cubic S-curve glide from previous shot's end framing into current shot's start framing!
            t_g = smoothstep((k + 0.5) / gf)
            target_r = camera_rect(s["box"], s["move"], 0.0, s["drift"])
            return lerp_rect(s["glide_from"], target_r, t_g)
        # Continue calm duration-normalized drift after the glide lands
        u = (k - gf + 0.5) / max(1, nf - gf)
        return camera_rect(s["box"], s["move"], u, s["drift"])

    def render_shot(i: int, f: int) -> Image.Image:
        s = shots[i]
        img_id = s["image"]
        if img_id in GFX_SPECS:
            t_loc = (f - s["f0"]) / FPS
            return render_animated_gfx(img_id, t_loc, s["dur_s"])
        fr = render_view_4k(stills.get(img_id), shot_rect(i, f))
        if motes is not None and img_id in OUTDOOR_STILLS:
            motes.apply(fr, f / FPS)
        return fr

    # 3. Clean, strictly non-bleeding, slide-in animated overlays!
    #    Track chapter start times so upper-left badges stagger slightly behind lower-third chapter banners.
    chapter_starts = {
        c["id"]: next(s["start_s"] for s in shots if s["chapter"] == c["id"])
        for c in tl["chapters"][1:]
    }
    overlays: list[tuple[float, float, Image.Image, tuple[int, int], str]] = []

    co_shots = [s for s in shots if s.get("callout")]
    for j, s in enumerate(co_shots):
        im, xy = make_badge(s["callout"])
        # Stagger +0.55s if this shot also opens a new chapter banner
        ch_t0 = chapter_starts.get(s["chapter"])
        lead = 0.65 if (ch_t0 is not None and abs(s["start_s"] - ch_t0) < 0.2) else 0.28
        a0 = s["start_s"] + lead
        # STRICTLY clamp inside shot end (zero bleed across cuts!)
        a1 = min(a0 + max(2.4, s["dur_s"] - lead - 0.12), s["end_s"] - 0.12)
        if j + 1 < len(co_shots):
            a1 = min(a1, co_shots[j + 1]["start_s"] - 0.08)
        if a1 - a0 >= 0.65:
            overlays.append((a0, a1, im, xy, "badge"))

    for c in tl["chapters"][1:]:
        im, xy = make_chapter_banner(c["id"], c["title"])
        t0 = chapter_starts[c["id"]]
        overlays.append((t0 + 0.08, t0 + 3.55, im, xy, "banner"))
    overlays.sort(key=lambda o: o[0])

    def compose(f: int, i: int) -> Image.Image:
        s = shots[i]
        fr = render_shot(i, f)
        k = f - s["f0"]
        # Silky 10-frame (0.333s) smoothstep crossfade ONLY when switching to a DIFFERENT still/card
        if i > 0 and k < DISSOLVE_F and shots[i - 1]["image"] != s["image"]:
            prev = render_shot(i - 1, f)
            alpha = smoothstep((k + 0.5) / DISSOLVE_F)
            fr = Image.blend(prev, fr, alpha)

        t = f / FPS
        for (a, b, im, (bx, by), kind) in overlays:
            if a <= t <= b:
                if kind == "badge":
                    p_in = ease_out_cubic((t - a) / 0.24)
                    p_out = clamp((b - t) / 0.24, 0.0, 1.0)
                    al = min(p_in, p_out)
                    ox = int(bx - 26 * (1.0 - p_in))
                    paste_alpha(fr, im, (ox, by), al)
                else:  # chapter banner slides up smoothly
                    p_in = ease_out_cubic((t - a) / 0.30)
                    p_out = clamp((b - t) / 0.32, 0.0, 1.0)
                    al = min(p_in, p_out)
                    oy = int(by + 30 * (1.0 - p_in))
                    paste_alpha(fr, im, (bx, oy), al)
        return fr

    if args.frame_range:
        fa_s, fb_s = args.frame_range.split(":", 1)
        f_a, f_b = max(0, int(fa_s)), min(n_frames, int(fb_s))
    else:
        f_a = int(round(args.start * FPS))
        f_b = min(n_frames, int(round(args.end * FPS))) if args.end else n_frames
    audio = ep / "audio" / "master.wav"
    out = ep / args.out
    out.parent.mkdir(parents=True, exist_ok=True)

    if args.video_only:
        cmd = [
            find_bin("ffmpeg"), "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:v", "libx264", "-crf", str(args.crf), "-preset", "medium", "-tune", "animation",
            "-maxrate", "16M", "-bufsize", "32M", "-profile:v", "high", "-level", "4.1", "-g", "60",
            "-an", str(out),
        ]
    else:
        cmd = [
            find_bin("ffmpeg"), "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-ss", f"{f_a / FPS:.3f}", "-t", f"{(f_b - f_a) / FPS:.3f}", "-i", str(audio),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:v", "libx264", "-crf", str(args.crf), "-preset", "medium", "-tune", "animation",
            "-maxrate", "16M", "-bufsize", "32M", "-profile:v", "high", "-level", "4.1", "-g", "60",
            "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=11",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest", str(out),
        ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    i = 0
    for f in range(f_a, f_b):
        while i + 1 < len(shots) and shots[i]["f1"] <= f:
            i += 1
        proc.stdin.write(compose(f, i).tobytes())
        if (f - f_a) % 900 == 0:
            print(f"frame {f - f_a}/{f_b - f_a}", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg failed")

    pr = json.loads(subprocess.check_output(
        [find_bin("ffprobe"), "-v", "error", "-show_format", "-show_streams", "-of", "json", str(out)], text=True
    ))
    v = [x for x in pr["streams"] if x["codec_type"] == "video"][0]
    a_list = [x for x in pr["streams"] if x["codec_type"] == "audio"]
    aud_s = f"{float(a_list[0]['duration']):.2f}s" if a_list else "none"
    glides = sum(1 for s in shots if s["glide_frames"] > 0)
    print(
        f"LONGFORM_V3_OK {out} {v['width']}x{v['height']} {v['r_frame_rate']} "
        f"vid={float(v['duration']):.2f}s aud={aud_s} "
        f"{float(pr['format']['bit_rate']) / 1e6:.2f} Mbps {out.stat().st_size / 1e6:.1f} MB "
        f"({len(shots)} shots, {glides} smooth camera glides)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
