"""Generate original 2D flat cut-out cartoon character sheets (transparent PNGs @ 2x).

Design rules (from STUDIO_RULES.md):
- Flat solid colors, thick uniform dark outline, ZERO gradients, ZERO 3D shading.
- Round head, expressive dot/arc eyes, swappable mouths & extras for replacement animation.
- Exported at 4x supersampled anti-aliased resolution onto transparent PNGs, ready for
  Blender Images-as-Planes (Emit/Shadeless) + floor contact shadows.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image, ImageDraw

OUTLINE = (22, 20, 26, 255)
SKIN_DEFAULT = (255, 224, 196, 255)
SHIRT_NARRATOR = (36, 56, 86, 255)      # Deep slate navy sweater
COLLAR_NARRATOR = (242, 236, 224, 255)  # Warm cream collar
PANTS_DEFAULT = (32, 34, 42, 255)
SHOE_DEFAULT = (20, 20, 24, 255)
WHITE = (255, 255, 255, 255)
TONGUE = (224, 92, 92, 255)
SWEAT = (122, 205, 255, 255)
GOLD = (242, 196, 68, 255)


def _new_canvas(w: int = 1024, h: int = 1536, scale: int = 2) -> tuple[Image.Image, ImageDraw.ImageDraw, int]:
    im = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im), scale


def _thick_line(d: ImageDraw.ImageDraw, pts: list[tuple[float, float]], width: int, fill=OUTLINE) -> None:
    d.line(pts, fill=fill, width=width, joint="curve")
    r = width // 2
    for x, y in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def draw_character_pose(
    out_path: Path,
    eyes: str = "neutral",
    mouth: str = "closed",
    pose: str = "idle",
    extra: str | None = None,
    shirt_color: tuple[int, int, int, int] = SHIRT_NARRATOR,
    skin_color: tuple[int, int, int, int] = SKIN_DEFAULT,
    head_tilt: float = 0.0,
    accessory: str | None = None,
) -> Path:
    """Render a full-body 2D character sprite with feet anchored cleanly at the bottom."""
    S = 3  # Supersample 3x; SPRITE_SCALE=3 keeps the full 3072x4608 for close-ups (default 1024x1536)
    W, H = 1024 * S, 1536 * S
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    lw = 24 * S  # Thick uniform ink outline
    cx = W // 2
    foot_y = H - 56 * S

    # --- LEGS (clean stick/pill legs anchored at foot_y) ---
    hip_y = foot_y - 340 * S
    left_hip = (cx - 68 * S, hip_y)
    right_hip = (cx + 68 * S, hip_y)
    left_foot = (cx - 86 * S, foot_y - 26 * S)
    right_foot = (cx + 86 * S, foot_y - 26 * S)

    _thick_line(d, [left_hip, left_foot], 34 * S, OUTLINE)
    _thick_line(d, [right_hip, right_foot], 34 * S, OUTLINE)
    # Shoes (simple flat ovals)
    d.ellipse([left_foot[0] - 58 * S, foot_y - 54 * S, left_foot[0] + 30 * S, foot_y + 4 * S], fill=SHOE_DEFAULT, outline=OUTLINE, width=lw // 2)
    d.ellipse([right_foot[0] - 30 * S, foot_y - 54 * S, right_foot[0] + 58 * S, foot_y + 4 * S], fill=SHOE_DEFAULT, outline=OUTLINE, width=lw // 2)

    # --- TORSO (rounded trapezoid/capsule sweater) ---
    torso_top = hip_y - 370 * S
    torso_box = [cx - 142 * S, torso_top, cx + 142 * S, hip_y + 42 * S]
    d.rounded_rectangle(torso_box, radius=110 * S, fill=shirt_color, outline=OUTLINE, width=lw)
    # Crisp collar peek
    d.pieslice([cx - 68 * S, torso_top - 32 * S, cx + 68 * S, torso_top + 68 * S], 0, 180, fill=COLLAR_NARRATOR, outline=OUTLINE, width=lw // 2)

    # --- ARMS (expressive poses; foreground hands drawn after head when touching face) ---
    l_sh = (cx - 134 * S, torso_top + 92 * S)
    r_sh = (cx + 134 * S, torso_top + 92 * S)
    arm_w = 32 * S
    hr_hand = 38 * S
    fg_hands: list[tuple[float, float]] = []

    if pose == "point_right":
        _thick_line(d, [l_sh, (cx - 185 * S, hip_y - 70 * S), (cx - 155 * S, hip_y + 18 * S)], arm_w, OUTLINE)
        d.ellipse([cx - 155 * S - hr_hand, hip_y + 18 * S - hr_hand, cx - 155 * S + hr_hand, hip_y + 18 * S + hr_hand], fill=skin_color, outline=OUTLINE, width=lw // 2)
        _thick_line(d, [r_sh, (cx + 265 * S, torso_top + 48 * S), (cx + 390 * S, torso_top - 12 * S)], arm_w, OUTLINE)
        d.ellipse([cx + 390 * S - hr_hand, torso_top - 12 * S - hr_hand, cx + 390 * S + hr_hand, torso_top - 12 * S + hr_hand], fill=skin_color, outline=OUTLINE, width=lw // 2)
    elif pose == "explain":
        _thick_line(d, [l_sh, (cx - 245 * S, torso_top + 190 * S), (cx - 320 * S, torso_top + 92 * S)], arm_w, OUTLINE)
        _thick_line(d, [r_sh, (cx + 245 * S, torso_top + 190 * S), (cx + 320 * S, torso_top + 92 * S)], arm_w, OUTLINE)
        d.ellipse([cx - 320 * S - hr_hand, torso_top + 92 * S - hr_hand, cx - 320 * S + hr_hand, torso_top + 92 * S + hr_hand], fill=skin_color, outline=OUTLINE, width=lw // 2)
        d.ellipse([cx + 320 * S - hr_hand, torso_top + 92 * S - hr_hand, cx + 320 * S + hr_hand, torso_top + 92 * S + hr_hand], fill=skin_color, outline=OUTLINE, width=lw // 2)
    elif pose == "shock":
        _thick_line(d, [l_sh, (cx - 295 * S, torso_top + 25 * S), (cx - 235 * S, torso_top - 155 * S)], arm_w, OUTLINE)
        _thick_line(d, [r_sh, (cx + 295 * S, torso_top + 25 * S), (cx + 235 * S, torso_top - 155 * S)], arm_w, OUTLINE)
        fg_hands.append((cx - 235 * S, torso_top - 155 * S))
        fg_hands.append((cx + 235 * S, torso_top - 155 * S))
    elif pose == "think":
        _thick_line(d, [l_sh, (cx - 200 * S, torso_top + 200 * S), (cx - 28 * S, torso_top + 205 * S)], arm_w, OUTLINE)
        d.ellipse([cx - 28 * S - hr_hand, torso_top + 205 * S - hr_hand, cx - 28 * S + hr_hand, torso_top + 205 * S + hr_hand], fill=skin_color, outline=OUTLINE, width=lw // 2)
        _thick_line(d, [r_sh, (cx + 225 * S, torso_top + 150 * S), (cx + 76 * S, torso_top - 22 * S)], arm_w, OUTLINE)
        fg_hands.append((cx + 76 * S, torso_top - 22 * S))
    else:  # idle / confident stand
        _thick_line(d, [l_sh, (cx - 190 * S, hip_y - 90 * S), (cx - 170 * S, hip_y + 24 * S)], arm_w, OUTLINE)
        _thick_line(d, [r_sh, (cx + 190 * S, hip_y - 90 * S), (cx + 170 * S, hip_y + 24 * S)], arm_w, OUTLINE)
        d.ellipse([cx - 170 * S - hr_hand, hip_y + 24 * S - hr_hand, cx - 170 * S + hr_hand, hip_y + 24 * S + hr_hand], fill=skin_color, outline=OUTLINE, width=lw // 2)
        d.ellipse([cx + 170 * S - hr_hand, hip_y + 24 * S - hr_hand, cx + 170 * S + hr_hand, hip_y + 24 * S + hr_hand], fill=skin_color, outline=OUTLINE, width=lw // 2)

    # --- HEAD (separate layer so head_tilt is clean) ---
    head_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(head_im)
    hr = 250 * S
    hcx, hcy = cx, torso_top - 210 * S

    # Round head
    hd.ellipse([hcx - hr, hcy - hr, hcx + hr, hcy + hr], fill=skin_color, outline=OUTLINE, width=lw)

    # Signature warm rounded hair swoop on top (distinct original silhouette, friendly readability)
    hd.pieslice([hcx - 155 * S, hcy - hr - 44 * S, hcx + 135 * S, hcy - hr + 128 * S], 185, 355, fill=OUTLINE)
    hd.ellipse([hcx - 35 * S, hcy - hr - 62 * S, hcx + 95 * S, hcy - hr + 28 * S], fill=OUTLINE)

    # --- EYES ---
    ex_off = 82 * S
    ey = hcy - 18 * S
    if eyes == "neutral":
        for sx in (-1, 1):
            hd.ellipse([hcx + sx * ex_off - 24 * S, ey - 30 * S, hcx + sx * ex_off + 24 * S, ey + 30 * S], fill=OUTLINE)
            # Tiny specular dot for life
            hd.ellipse([hcx + sx * ex_off - 10 * S, ey - 18 * S, hcx + sx * ex_off + 2 * S, ey - 6 * S], fill=WHITE)
    elif eyes == "wide":
        for sx in (-1, 1):
            hd.ellipse([hcx + sx * ex_off - 54 * S, ey - 58 * S, hcx + sx * ex_off + 54 * S, ey + 58 * S], fill=WHITE, outline=OUTLINE, width=lw // 2)
            hd.ellipse([hcx + sx * ex_off - 16 * S, ey - 16 * S, hcx + sx * ex_off + 16 * S, ey + 16 * S], fill=OUTLINE)
    elif eyes == "narrow":
        for sx in (-1, 1):
            hd.rounded_rectangle([hcx + sx * ex_off - 44 * S, ey - 12 * S, hcx + sx * ex_off + 44 * S, ey + 18 * S], radius=12 * S, fill=OUTLINE)
            # Slanted brow
            _thick_line(hd, [(hcx + sx * ex_off - 48 * S, ey - 48 * S - sx * 12 * S), (hcx + sx * ex_off + 48 * S, ey - 48 * S + sx * 12 * S)], 16 * S, OUTLINE)
    elif eyes == "side_look":
        for sx in (-1, 1):
            hd.ellipse([hcx + sx * ex_off - 42 * S, ey - 42 * S, hcx + sx * ex_off + 42 * S, ey + 42 * S], fill=WHITE, outline=OUTLINE, width=lw // 2)
            hd.ellipse([hcx + sx * ex_off + 2 * S, ey - 16 * S, hcx + sx * ex_off + 32 * S, ey + 16 * S], fill=OUTLINE)
    elif eyes == "skeptical":
        # Left eye narrow, right eyebrow raised high
        hd.rounded_rectangle([hcx - ex_off - 40 * S, ey - 10 * S, hcx - ex_off + 40 * S, ey + 16 * S], radius=10 * S, fill=OUTLINE)
        _thick_line(hd, [(hcx - ex_off - 46 * S, ey - 34 * S), (hcx - ex_off + 44 * S, ey - 28 * S)], 16 * S, OUTLINE)
        hd.ellipse([hcx + ex_off - 28 * S, ey - 34 * S, hcx + ex_off + 28 * S, ey + 34 * S], fill=OUTLINE)
        _thick_line(hd, [(hcx + ex_off - 44 * S, ey - 68 * S), (hcx + ex_off + 44 * S, ey - 84 * S)], 16 * S, OUTLINE)
    elif eyes == "closed":
        for sx in (-1, 1):
            hd.arc([hcx + sx * ex_off - 42 * S, ey - 18 * S, hcx + sx * ex_off + 42 * S, ey + 32 * S], 0, 180, fill=OUTLINE, width=16 * S)

    # --- MOUTH ---
    my = hcy + 104 * S
    if mouth == "closed":
        _thick_line(hd, [(hcx - 52 * S, my), (hcx + 52 * S, my - 4 * S)], 16 * S, OUTLINE)
    elif mouth == "grin":
        hd.arc([hcx - 78 * S, my - 48 * S, hcx + 78 * S, my + 48 * S], 12, 168, fill=OUTLINE, width=18 * S)
    elif mouth == "frown":
        hd.arc([hcx - 64 * S, my - 10 * S, hcx + 64 * S, my + 72 * S], 195, 345, fill=OUTLINE, width=18 * S)
    elif mouth == "small_open":
        hd.ellipse([hcx - 34 * S, my - 26 * S, hcx + 34 * S, my + 32 * S], fill=OUTLINE)
    elif mouth == "wide_open":
        hd.pieslice([hcx - 72 * S, my - 48 * S, hcx + 72 * S, my + 78 * S], 0, 180, fill=OUTLINE)
        hd.pieslice([hcx - 46 * S, my + 8 * S, hcx + 46 * S, my + 70 * S], 0, 180, fill=TONGUE)
    elif mouth == "o_shock":
        hd.ellipse([hcx - 42 * S, my - 44 * S, hcx + 42 * S, my + 56 * S], fill=OUTLINE)

    # --- ACCESSORIES ---
    if accessory == "glasses":
        for sx in (-1, 1):
            hd.ellipse([hcx + sx * ex_off - 66 * S, ey - 60 * S, hcx + sx * ex_off + 66 * S, ey + 60 * S], outline=OUTLINE, width=14 * S)
        _thick_line(hd, [(hcx - 16 * S, ey), (hcx + 16 * S, ey)], 14 * S, OUTLINE)
    elif accessory == "laurel":
        hd.arc([hcx - hr + 20 * S, hcy - hr - 10 * S, hcx + hr - 20 * S, hcy - hr + 120 * S], 190, 350, fill=GOLD, width=26 * S)

    # --- EXTRAS ---
    if extra == "sweat_drop":
        sx, sy = hcx + hr + 26 * S, hcy - 110 * S
        hd.polygon([(sx, sy - 54 * S), (sx - 34 * S, sy + 20 * S), (sx + 34 * S, sy + 20 * S)], fill=SWEAT, outline=OUTLINE)
        hd.ellipse([sx - 34 * S, sy - 10 * S, sx + 34 * S, sy + 54 * S], fill=SWEAT, outline=OUTLINE, width=12 * S)

    if abs(head_tilt) > 0.1:
        head_im = head_im.rotate(head_tilt, resample=Image.Resampling.BICUBIC, center=(hcx, torso_top))

    im = Image.alpha_composite(im, head_im)
    if fg_hands:
        fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fg)
        for hx, hy in fg_hands:
            fd.ellipse([hx - hr_hand, hy - hr_hand, hx + hr_hand, hy + hr_hand], fill=skin_color, outline=OUTLINE, width=lw // 2)
        im = Image.alpha_composite(im, fg)
    import os
    k = max(1, min(3, int(os.environ.get("SPRITE_SCALE", "1"))))
    final = im.resize((1024 * k, 1536 * k), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(out_path)
    return out_path


def build_narrator_pack(out_dir: Path) -> list[Path]:
    """Generate the core reusable narrator sprite pack (10 key acted beats)."""
    specs = [
        ("narrator_idle.png", dict(eyes="neutral", mouth="closed", pose="idle")),
        ("narrator_talk.png", dict(eyes="neutral", mouth="small_open", pose="explain")),
        ("narrator_explain_wide.png", dict(eyes="neutral", mouth="wide_open", pose="explain", head_tilt=-4)),
        ("narrator_point.png", dict(eyes="side_look", mouth="small_open", pose="point_right", head_tilt=-3)),
        ("narrator_skeptical.png", dict(eyes="skeptical", mouth="closed", pose="think", head_tilt=5)),
        ("narrator_narrow_anticipation.png", dict(eyes="narrow", mouth="closed", pose="idle", head_tilt=3)),
        ("narrator_shock.png", dict(eyes="wide", mouth="o_shock", pose="shock", extra="sweat_drop")),
        ("narrator_grin_payoff.png", dict(eyes="neutral", mouth="grin", pose="explain", head_tilt=-5)),
        ("narrator_blink.png", dict(eyes="closed", mouth="closed", pose="idle")),
        ("narrator_frown.png", dict(eyes="narrow", mouth="frown", pose="think", head_tilt=4)),
    ]
    paths = []
    for fname, kw in specs:
        paths.append(draw_character_pose(out_dir / fname, **kw))
    return paths


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "assets" / "narrator")
    args = p.parse_args()
    made = build_narrator_pack(args.out)
    print(f"Generated {len(made)} narrator sprites in {args.out}")
