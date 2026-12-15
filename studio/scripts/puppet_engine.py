"""Continuous Articulated 2D Puppet Engine for 2.5D Studio Reels.

Replaces static sprite cutouts with frame-by-frame animated 2D acting:
- Audio-driven continuous lip-sync (closed -> small -> medium -> wide + tongue)
- Directional eye gaze (look_x, look_y) for Disney anticipation + natural 3-frame blinks
- Articulated 2-segment arms (shoulder -> elbow -> hand) + optional handheld props (torch, magnifier)
- Expressive head tilt, body lean, and subtle squash-and-stretch on stressed beats
- Strict flat-color thick-outline aesthetic (ZERO gradients, ZERO 3D shading)
"""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw

OUTLINE = (20, 18, 24, 255)
WHITE = (255, 255, 255, 255)
TONGUE = (224, 88, 92, 255)
SWEAT = (118, 206, 255, 255)
GOLD = (242, 194, 62, 255)
BLUSH = (244, 158, 146, 150)

ROLES = {
    "narrator": dict(
        skin=(255, 224, 196, 255),
        torso=(34, 56, 88, 255),
        collar=(244, 238, 226, 255),
        hair=(24, 24, 30, 255),
        hair_style="swoop",
        tie=None,
        glasses=False,
    ),
    "roman": dict(
        skin=(246, 210, 178, 255),
        torso=(238, 230, 212, 255),      # Cream Roman tunic
        toga_sash=(166, 36, 38, 255),    # Imperial crimson toga drape
        collar=(242, 194, 62, 255),      # Gold trim
        hair=(58, 38, 26, 255),
        hair_style="laurel",
        tie=None,
        glasses=False,
    ),
    "curator": dict(
        skin=(252, 222, 198, 255),
        torso=(106, 86, 64, 255),        # British Museum warm tweed jacket
        collar=(248, 246, 240, 255),
        hair=(188, 192, 200, 255),
        hair_style="parted",
        bowtie=(156, 34, 44, 255),
        tie=None,
        glasses=True,
    ),
    "scientist": dict(
        skin=(252, 224, 198, 255),
        torso=(238, 242, 246, 255),      # Crisp 1990 lab coat
        collar=(46, 62, 86, 255),
        hair=(54, 44, 38, 255),
        hair_style="swoop",
        tie=(36, 124, 128, 255),
        glasses=True,
    ),
}


def _capsule_line(d: ImageDraw.ImageDraw, pts: list[tuple[float, float]], width: int, fill=OUTLINE) -> None:
    d.line(pts, fill=fill, width=width, joint="curve")
    r = width // 2
    for x, y in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def _arm_pts(sh: tuple[float, float], upper_deg: float, fore_deg: float, l1: float, l2: float) -> list[tuple[float, float]]:
    """Compute shoulder -> elbow -> hand in image coords (0 deg = straight down, + = right, - = left)."""
    r1 = math.radians(upper_deg)
    el = (sh[0] + math.sin(r1) * l1, sh[1] + math.cos(r1) * l1)
    r2 = math.radians(fore_deg)
    hd = (el[0] + math.sin(r2) * l2, el[1] + math.cos(r2) * l2)
    return [sh, el, hd]


def render_puppet_frame(
    out_path: Path,
    *,
    role: str = "narrator",
    mouth_open: float = 0.0,
    mouth_mood: str = "talk",       # talk | grin | frown | shock | smirk | closed
    eye_mode: str = "normal",       # normal | wide | narrow | skeptical | happy
    blink: bool = False,
    look_x: float = 0.0,            # -1.0 (left) .. +1.0 (right)
    look_y: float = 0.0,            # -1.0 (up)   .. +1.0 (down)
    head_tilt: float = 0.0,         # degrees
    head_bob: float = 0.0,          # pixels at 1x scale (-14..+14)
    body_lean: float = 0.0,         # horizontal lean shift in px at 1x (-35..+35)
    squash: float = 1.0,            # vertical stretch factor (0.94..1.06)
    l_arm: tuple[float, float] = (-22, -8),   # (upper_deg, fore_deg)
    r_arm: tuple[float, float] = (22, 8),
    fg_left_hand: bool = False,
    fg_right_hand: bool = False,
    sweat: bool = False,
    prop: str | None = None,        # "torch" | "magnifier" | None
    facing: int = 1,                # 1 = normal, -1 = horizontal flip
) -> Path:
    """Render one crisp 768x1152 transparent PNG frame of an articulated 2D character."""
    S = 2  # Supersample 2x for buttery ink anti-aliasing
    W, H = 768 * S, 1152 * S
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    pal = ROLES[role]
    skin = pal["skin"]
    lw = 18 * S
    cx = W // 2
    foot_y = H - 42 * S

    # Apply subtle squash-and-stretch cleanly anchored at feet (never floats!)
    stretch_y = max(0.92, min(1.08, squash))
    stretch_x = 1.0 / math.sqrt(stretch_y)

    hip_y = int(foot_y - 252 * S * stretch_y)
    torso_h = int(276 * S * stretch_y)
    torso_top = hip_y - torso_h
    tw = int(106 * S * stretch_x)
    lean = int(body_lean * S)
    tcx = cx + lean

    # --- LEGS (feet planted solidly on floor!) ---
    _capsule_line(d, [(tcx - 50 * S, hip_y), (cx - 64 * S, foot_y - 20 * S)], 26 * S, OUTLINE)
    _capsule_line(d, [(tcx + 50 * S, hip_y), (cx + 64 * S, foot_y - 20 * S)], 26 * S, OUTLINE)
    d.ellipse([cx - 108 * S, foot_y - 42 * S, cx - 38 * S, foot_y + 4 * S], fill=(22, 22, 26, 255), outline=OUTLINE, width=lw // 2)
    d.ellipse([cx + 38 * S, foot_y - 42 * S, cx + 108 * S, foot_y + 4 * S], fill=(22, 22, 26, 255), outline=OUTLINE, width=lw // 2)

    # --- TORSO ---
    d.rounded_rectangle(
        [tcx - tw, torso_top, tcx + tw, hip_y + 30 * S],
        radius=int(80 * S * stretch_x),
        fill=pal["torso"],
        outline=OUTLINE,
        width=lw,
    )

    # Costume details
    if "toga_sash" in pal:
        # Diagonal imperial Roman toga sash + golden border
        d.polygon([
            (tcx - tw + 12 * S, torso_top + 16 * S),
            (tcx - tw + 74 * S, torso_top + 6 * S),
            (tcx + tw - 8 * S, hip_y - 24 * S),
            (tcx + tw - 48 * S, hip_y + 24 * S),
        ], fill=pal["toga_sash"], outline=OUTLINE)
        d.line([(tcx - tw + 12 * S, torso_top + 16 * S), (tcx + tw - 48 * S, hip_y + 24 * S)], fill=GOLD, width=10 * S)
    else:
        d.pieslice([tcx - 52 * S, torso_top - 22 * S, tcx + 52 * S, torso_top + 52 * S], 0, 180, fill=pal["collar"], outline=OUTLINE, width=lw // 2)
        if pal.get("tie"):
            d.polygon([
                (tcx - 16 * S, torso_top + 18 * S), (tcx + 16 * S, torso_top + 18 * S),
                (tcx + 24 * S, torso_top + 158 * S), (tcx, torso_top + 188 * S), (tcx - 24 * S, torso_top + 158 * S),
            ], fill=pal["tie"], outline=OUTLINE)
        if pal.get("bowtie"):
            bw, bh = 38 * S, 22 * S
            by = torso_top + 24 * S
            d.polygon([(tcx, by), (tcx - bw, by - bh), (tcx - bw, by + bh)], fill=pal["bowtie"], outline=OUTLINE)
            d.polygon([(tcx, by), (tcx + bw, by - bh), (tcx + bw, by + bh)], fill=pal["bowtie"], outline=OUTLINE)
            d.ellipse([tcx - 12 * S, by - 12 * S, tcx + 12 * S, by + 12 * S], fill=pal["bowtie"], outline=OUTLINE, width=8 * S)

    # --- ARTICULATED ARMS ---
    l_sh = (tcx - tw + 8 * S, torso_top + 68 * S)
    r_sh = (tcx + tw - 8 * S, torso_top + 68 * S)
    l1, l2 = 128 * S, 118 * S
    arm_w = 24 * S
    hr_hand = 29 * S

    l_pts = _arm_pts(l_sh, l_arm[0], l_arm[1], l1, l2)
    r_pts = _arm_pts(r_sh, r_arm[0], r_arm[1], l1, l2)
    _capsule_line(d, l_pts, arm_w, OUTLINE)
    _capsule_line(d, r_pts, arm_w, OUTLINE)

    fg_hands: list[tuple[float, float]] = []
    if fg_left_hand:
        fg_hands.append(l_pts[-1])
    else:
        hx, hy = l_pts[-1]
        d.ellipse([hx - hr_hand, hy - hr_hand, hx + hr_hand, hy + hr_hand], fill=skin, outline=OUTLINE, width=lw // 2)
    if fg_right_hand:
        fg_hands.append(r_pts[-1])
    else:
        hx, hy = r_pts[-1]
        d.ellipse([hx - hr_hand, hy - hr_hand, hx + hr_hand, hy + hr_hand], fill=skin, outline=OUTLINE, width=lw // 2)

    # Handheld 2D prop in right hand (angled slightly inward so 100% inside canvas!)
    if prop == "magnifier":
        hx, hy = r_pts[-1]
        _capsule_line(d, [(hx, hy), (hx - 22 * S, hy - 82 * S)], 15 * S, (86, 56, 36, 255))
        gx, gy = hx - 36 * S, hy - 134 * S
        d.ellipse([gx - 52 * S, gy - 52 * S, gx + 52 * S, gy + 52 * S], fill=(185, 232, 255, 170), outline=GOLD, width=15 * S)
        d.ellipse([gx - 52 * S, gy - 52 * S, gx + 52 * S, gy + 52 * S], outline=OUTLINE, width=7 * S)

    # --- HEAD LAYER (rotates & bobs smoothly!) ---
    head_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(head_im)
    hr = int(186 * S * (0.98 + 0.02 * stretch_x))
    hcx = tcx + int(lean * 0.25)
    hcy = torso_top - int(154 * S * stretch_y) + int(head_bob * S)

    hd.ellipse([hcx - hr, hcy - hr, hcx + hr, hcy + hr], fill=skin, outline=OUTLINE, width=lw)

    # Hair / Laurel Wreath
    if pal["hair_style"] == "swoop":
        hd.pieslice([hcx - 118 * S, hcy - hr - 34 * S, hcx + 102 * S, hcy - hr + 96 * S], 185, 355, fill=pal["hair"])
        hd.ellipse([hcx - 26 * S, hcy - hr - 48 * S, hcx + 72 * S, hcy - hr + 20 * S], fill=pal["hair"])
    elif pal["hair_style"] == "parted":
        hd.pieslice([hcx - 142 * S, hcy - hr - 26 * S, hcx + 142 * S, hcy - hr + 88 * S], 180, 360, fill=pal["hair"], outline=OUTLINE, width=lw // 2)
    elif pal["hair_style"] == "laurel":
        hd.pieslice([hcx - 134 * S, hcy - hr - 22 * S, hcx + 134 * S, hcy - hr + 86 * S], 180, 360, fill=pal["hair"], outline=OUTLINE, width=lw // 2)
        # Golden Roman laurel leaves along brow!
        for k in range(-3, 4):
            lx = hcx + k * 34 * S
            ly = hcy - hr + 38 * S + abs(k) * 8 * S
            hd.ellipse([lx - 20 * S, ly - 10 * S, lx + 20 * S, ly + 10 * S], fill=GOLD, outline=OUTLINE, width=6 * S)

    # --- EYES (directional gaze + blinks + emotional brows!) ---
    ex_off = 62 * S
    ey = hcy - 14 * S
    gx = int(max(-1.0, min(1.0, look_x)) * 18 * S)
    gy = int(max(-1.0, min(1.0, look_y)) * 12 * S)

    if blink:
        for sx in (-1, 1):
            hd.arc([hcx + sx * ex_off - 32 * S, ey - 10 * S, hcx + sx * ex_off + 32 * S, ey + 24 * S], 0, 180, fill=OUTLINE, width=13 * S)
    elif eye_mode == "wide":
        for sx in (-1, 1):
            ex = hcx + sx * ex_off
            hd.ellipse([ex - 42 * S, ey - 46 * S, ex + 42 * S, ey + 46 * S], fill=WHITE, outline=OUTLINE, width=lw // 2)
            hd.ellipse([ex + gx - 13 * S, ey + gy - 13 * S, ex + gx + 13 * S, ey + gy + 13 * S], fill=OUTLINE)
            hd.ellipse([ex + gx - 6 * S, ey + gy - 8 * S, ex + gx + 1 * S, ey + gy - 1 * S], fill=WHITE)
        # Raised shock eyebrows
        for sx in (-1, 1):
            ex = hcx + sx * ex_off
            hd.arc([ex - 36 * S, ey - 74 * S, ex + 36 * S, ey - 38 * S], 195, 345, fill=OUTLINE, width=12 * S)
    elif eye_mode == "narrow":
        for sx in (-1, 1):
            ex = hcx + sx * ex_off
            hd.rounded_rectangle([ex - 34 * S, ey - 10 * S, ex + 34 * S, ey + 14 * S], radius=9 * S, fill=OUTLINE)
            _capsule_line(hd, [(ex - 36 * S, ey - 36 * S - sx * 10 * S), (ex + 36 * S, ey - 36 * S + sx * 10 * S)], 12 * S, OUTLINE)
    elif eye_mode == "skeptical":
        # Left narrowed, right wide & raised brow
        ex_l = hcx - ex_off
        hd.rounded_rectangle([ex_l - 32 * S, ey - 8 * S, ex_l + 32 * S, ey + 14 * S], radius=8 * S, fill=OUTLINE)
        _capsule_line(hd, [(ex_l - 36 * S, ey - 28 * S), (ex_l + 34 * S, ey - 22 * S)], 12 * S, OUTLINE)
        ex_r = hcx + ex_off
        hd.ellipse([ex_r - 28 * S, ey - 32 * S, ex_r + 28 * S, ey + 32 * S], fill=WHITE, outline=OUTLINE, width=lw // 2)
        hd.ellipse([ex_r + gx - 12 * S, ey + gy - 12 * S, ex_r + gx + 12 * S, ey + gy + 12 * S], fill=OUTLINE)
        _capsule_line(hd, [(ex_r - 32 * S, ey - 54 * S), (ex_r + 34 * S, ey - 66 * S)], 12 * S, OUTLINE)
    elif eye_mode == "happy":
        for sx in (-1, 1):
            ex = hcx + sx * ex_off
            hd.arc([ex - 30 * S, ey - 18 * S, ex + 30 * S, ey + 24 * S], 190, 350, fill=OUTLINE, width=13 * S)
    else:  # expressive white-backed eyes with moving pupils (way more alive than static dots!)
        for sx in (-1, 1):
            ex = hcx + sx * ex_off
            hd.ellipse([ex - 28 * S, ey - 32 * S, ex + 28 * S, ey + 32 * S], fill=WHITE, outline=OUTLINE, width=lw // 2)
            hd.ellipse([ex + gx - 13 * S, ey + gy - 15 * S, ex + gx + 13 * S, ey + gy + 15 * S], fill=OUTLINE)
            hd.ellipse([ex + gx - 6 * S, ey + gy - 9 * S, ex + gx + 2 * S, ey + gy - 1 * S], fill=WHITE)

    # Glasses
    if pal.get("glasses"):
        for sx in (-1, 1):
            ex = hcx + sx * ex_off
            hd.ellipse([ex - 48 * S, ey - 44 * S, ex + 48 * S, ey + 44 * S], outline=OUTLINE, width=10 * S)
        _capsule_line(hd, [(hcx - 14 * S, ey), (hcx + 14 * S, ey)], 10 * S, OUTLINE)

    # --- AUDIO-DRIVEN LIP-SYNC MOUTH ---
    my = hcy + 78 * S
    if mouth_mood == "shock":
        r_m = int((28 + 14 * mouth_open) * S)
        hd.ellipse([hcx - r_m, my - int(r_m * 1.15), hcx + r_m, my + int(r_m * 1.25)], fill=OUTLINE)
    elif mouth_mood == "frown" and mouth_open < 0.15:
        hd.arc([hcx - 46 * S, my - 8 * S, hcx + 46 * S, my + 52 * S], 195, 345, fill=OUTLINE, width=13 * S)
    elif mouth_mood == "smirk" and mouth_open < 0.15:
        hd.arc([hcx - 32 * S, my - 24 * S, hcx + 64 * S, my + 28 * S], 14, 132, fill=OUTLINE, width=13 * S)
    elif mouth_mood == "grin" and mouth_open < 0.15:
        hd.arc([hcx - 56 * S, my - 34 * S, hcx + 56 * S, my + 34 * S], 12, 168, fill=OUTLINE, width=14 * S)
    elif mouth_open < 0.14 or mouth_mood == "closed":
        _capsule_line(hd, [(hcx - 36 * S, my), (hcx + 36 * S, my - 3 * S)], 12 * S, OUTLINE)
    elif mouth_open < 0.42:
        # Small articulate consonant/short-vowel mouth
        w_m = int((22 + 24 * mouth_open) * S)
        h_m = int((14 + 26 * mouth_open) * S)
        hd.ellipse([hcx - w_m, my - h_m, hcx + w_m, my + h_m], fill=OUTLINE)
    else:
        # Expressive open talking mouth with visible tongue & crisp teeth hint!
        w_m = int((40 + 20 * mouth_open) * S)
        h_m = int((34 + 28 * mouth_open) * S)
        hd.pieslice([hcx - w_m, my - int(h_m * 0.65), hcx + w_m, my + h_m], 0, 180, fill=OUTLINE)
        hd.pieslice([hcx - int(w_m * 0.62), my + int(h_m * 0.14), hcx + int(w_m * 0.62), my + int(h_m * 0.88)], 0, 180, fill=TONGUE)

    if sweat:
        sx, sy = hcx + hr + 18 * S, hcy - 78 * S
        hd.polygon([(sx, sy - 38 * S), (sx - 24 * S, sy + 14 * S), (sx + 24 * S, sy + 14 * S)], fill=SWEAT, outline=OUTLINE)
        hd.ellipse([sx - 24 * S, sy - 8 * S, sx + 24 * S, sy + 38 * S], fill=SWEAT, outline=OUTLINE, width=9 * S)

    if abs(head_tilt) > 0.1:
        head_im = head_im.rotate(head_tilt, resample=Image.Resampling.BICUBIC, center=(hcx, torso_top))

    im = Image.alpha_composite(im, head_im)

    if fg_hands:
        fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fg)
        for hx, hy in fg_hands:
            fd.ellipse([hx - hr_hand, hy - hr_hand, hx + hr_hand, hy + hr_hand], fill=skin, outline=OUTLINE, width=lw // 2)
        im = Image.alpha_composite(im, fg)

    if facing < 0:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    final = im.resize((768, 1152), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(out_path)
    return out_path
