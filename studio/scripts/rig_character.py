"""Layered cut-out rig export: body poses, head, eyes, mouths and extras as separate cropped PNGs + rig.json.

  rig_character.py <name> --out <dir> [--shirt R,G,B] [--skin R,G,B] [--accessory glasses|laurel|helmet|cap|crown|tricorn|wig]
                   [--hair OUTLINE|none] [--scale 2] [--body stout|tall] [--recolor '#rrggbb']

  --body stout   wider (x1.35) and shorter (shorter legs and torso) body; tall = narrower (x0.85) and taller. Same pose set.
  --accessory tricorn|wig  flat-colour three-cornered hat / powdered wig drawn on the head layer
                 (cap = the existing wide-brimmed hat, unchanged).
  --recolor #rrggbb  shirt/coat colour as hex (wins over --shirt).
  Without --body/--recolor/tricorn/wig the output is byte-identical to the original generator.

All parts are drawn on one 1024x1536 canvas (feet at the bottom, same geometry as make_character.py), then
cropped to their bounding boxes so Blender can stack them as planes with tiny textures. rig.json records each
part's box in canvas pixels plus the neck pivot; build_scene.py turns that into head/eye/mouth planes that can
be swapped (expressions, lip sync, blinks) and animated (nods, looks) independently of the body.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

OUTLINE = (22, 20, 26, 255)
WHITE = (255, 255, 255, 255)
TONGUE = (224, 92, 92, 255)
SWEAT = (122, 205, 255, 255)
GOLD = (242, 196, 68, 255)
COLLAR = (242, 236, 224, 255)
SHOE = (20, 20, 24, 255)
PANTS = (32, 34, 42, 255)

W, H = 1024, 1536
CX, FOOT_Y = 512, H - 56
HIP_Y = FOOT_Y - 340
TORSO_TOP = HIP_Y - 370
HCY, HR = TORSO_TOP - 210, 250
EY, MY = HCY - 18, HCY + 104
EX_OFF = 82

LEGS, TORSO_H = 340, 370  # body proportions (set_body changes them); head and face follow the torso
BODY_W = 1.0              # horizontal stretch of the body layer about the canvas centre
BODIES = {"stout": (290, 330, 1.35), "tall": (385, 405, 0.85)}


def set_body(kind: str | None) -> None:
    global LEGS, TORSO_H, BODY_W, HIP_Y, TORSO_TOP, HCY, EY, MY
    LEGS, TORSO_H, BODY_W = BODIES.get(kind or "", (340, 370, 1.0))
    HIP_Y = FOOT_Y - LEGS
    TORSO_TOP = HIP_Y - TORSO_H
    HCY = TORSO_TOP - 210
    EY, MY = HCY - 18, HCY + 104


POSES = ["idle", "explain", "point_right", "hold_right", "shock", "think", "cheer", "walk"]
EYES = ["neutral", "wide", "narrow", "angry", "side_look", "skeptical", "closed", "sad"]
MOUTHS = ["closed", "small_open", "wide_open", "grin", "frown", "o_shock", "ee"]
EXTRAS = ["sweat_drop", "blush"]


def canvas(S: int):
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def line(d, pts, width, fill=OUTLINE):
    d.line(pts, fill=fill, width=width, joint="curve")
    r = width // 2
    for x, y in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def hand(d, x, y, r, skin, lw):
    d.ellipse([x - r, y - r, x + r, y + r], fill=skin, outline=OUTLINE, width=lw // 2)


def _shade(rgb_a, factor: float):
    return (max(0, min(255, int(rgb_a[0] * factor))),
            max(0, min(255, int(rgb_a[1] * factor))),
            max(0, min(255, int(rgb_a[2] * factor))),
            rgb_a[3] if len(rgb_a) > 3 else 255)


def _draw_sleeved_arm(d, pts, sleeve_w, coat_col, cuff_col, skin, hr, lw, S: int, gold_trim: bool = False):
    """Draw an illustrated 2D coat sleeve with dark outline, colored fill, crisp cuff, and warm hand."""
    # Outer dark outline stroke
    line(d, pts, sleeve_w + lw, OUTLINE)
    # Inner colored coat fill
    line(d, pts, sleeve_w - 4 * S, coat_col)
    # Subtle highlight / cuff at the wrist end
    p1, p2 = pts[-2], pts[-1]
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = max(1.0, (dx * dx + dy * dy) ** 0.5)
    ux, uy = dx / dist, dy / dist
    c0 = (p2[0] - ux * 36 * S, p2[1] - uy * 36 * S)
    c1 = (p2[0] - ux * 10 * S, p2[1] - uy * 10 * S)
    line(d, [c0, c1], sleeve_w + 6 * S, OUTLINE)
    line(d, [c0, c1], sleeve_w - 6 * S, cuff_col)
    if gold_trim:
        g0 = (p2[0] - ux * 40 * S, p2[1] - uy * 40 * S)
        g1 = (p2[0] - ux * 34 * S, p2[1] - uy * 34 * S)
        line(d, [g0, g1], sleeve_w - 2 * S, GOLD)
    # Hand with subtle warm shade
    hand(d, p2[0], p2[1], hr, skin, lw)


def _draw_rich_leg(d, a, b, foot_y, pants_col, sock_col, lw, S: int):
    """Draw tapered period breeches + stocking + buckled Georgian shoe."""
    mid = ((a[0] + b[0]) * 0.5, a[1] + (b[1] - a[1]) * 0.55)
    # Lower stocking
    line(d, [mid, b], 46 * S + lw, OUTLINE)
    line(d, [mid, b], 42 * S, sock_col)
    # Upper breeches
    line(d, [a, mid], 62 * S + lw, OUTLINE)
    line(d, [a, mid], 56 * S, pants_col)
    # Georgian shoe + brass buckle
    sx, sy = b[0], foot_y - 22 * S
    d.rounded_rectangle([sx - 58 * S, sy - 34 * S, sx + 58 * S, sy + 28 * S], radius=28 * S, fill=SHOE, outline=OUTLINE, width=lw // 2)
    d.rounded_rectangle([sx - 18 * S, sy - 22 * S, sx + 18 * S, sy + 4 * S], radius=6 * S, fill=GOLD, outline=OUTLINE, width=5 * S)


def draw_body(pose: str, shirt, skin, S: int, costume: str = "none", style: str = "classic"):
    im = _draw_body_rich(pose, shirt, skin, S, costume=costume) if style == "rich" else _draw_body(pose, shirt, skin, S, costume=costume)
    if BODY_W != 1.0:  # stout / tall: stretch the whole body layer sideways about the centre line
        w = int(round(W * S * BODY_W))
        wide = im.resize((w, im.height), Image.Resampling.LANCZOS)
        im = Image.new("RGBA", im.size, (0, 0, 0, 0))
        im.paste(wide, ((W * S - w) // 2, 0))
    return im


def _draw_body_rich(pose: str, shirt, skin, S: int, costume: str = "none"):
    """Illustrated 2D cutout body: tailored period coat, shaded folds, real sleeves/cuffs, breeches & buckled shoes."""
    im, d = canvas(S)
    lw, cx, foot_y, hip_y, torso_top = 20 * S, CX * S, FOOT_Y * S, HIP_Y * S, TORSO_TOP * S
    shirt_dark = _shade(shirt, 0.78)
    shirt_hi = _shade(shirt, 1.15)
    cream = (242, 234, 214, 255)
    buff = (224, 206, 168, 255)
    navy_stripe = (28, 48, 82, 255)
    pants = (36, 38, 48, 255) if costume not in ("carpenter", "harrison_old") else (56, 44, 34, 255)
    socks = (228, 222, 206, 255) if costume in ("gentleman", "scholar", "captain", "admiral", "william") else (76, 70, 62, 255)

    # 1. Legs (breeches, stockings, buckled shoes)
    if pose == "walk":
        legs = [((cx - 64 * S, hip_y - 10 * S), (cx - 142 * S, foot_y - 26 * S)),
                ((cx + 64 * S, hip_y - 10 * S), (cx + 124 * S, foot_y - 26 * S))]
    else:
        legs = [((cx - 66 * S, hip_y - 10 * S), (cx - 82 * S, foot_y - 26 * S)),
                ((cx + 66 * S, hip_y - 10 * S), (cx + 82 * S, foot_y - 26 * S))]
    for a, b in legs:
        _draw_rich_leg(d, a, b, foot_y, pants, socks, lw, S)

    # 2. Tailored coat torso silhouette (slight shoulder taper + coat hem flare)
    tw_top, tw_bot = 152 * S, 168 * S
    coat_poly = [
        (cx - tw_top + 28 * S, torso_top),
        (cx + tw_top - 28 * S, torso_top),
        (cx + tw_top, torso_top + 70 * S),
        (cx + tw_bot, hip_y + 52 * S),
        (cx - tw_bot, hip_y + 52 * S),
        (cx - tw_top, torso_top + 70 * S),
    ]
    d.polygon(coat_poly, fill=shirt)
    # 2D cel shadow strip on right flank of coat for crisp volume
    sh_poly = [
        (cx + 55 * S, torso_top + 8 * S),
        (cx + tw_top - 28 * S, torso_top),
        (cx + tw_top, torso_top + 70 * S),
        (cx + tw_bot, hip_y + 52 * S),
        (cx + 70 * S, hip_y + 52 * S),
    ]
    d.polygon(sh_poly, fill=shirt_dark)
    # Left rim highlight strip
    hi_poly = [
        (cx - tw_top + 28 * S, torso_top + 4 * S),
        (cx - 88 * S, torso_top + 4 * S),
        (cx - 98 * S, hip_y + 46 * S),
        (cx - tw_bot + 10 * S, hip_y + 46 * S),
        (cx - tw_top + 8 * S, torso_top + 72 * S),
    ]
    d.polygon(hi_poly, fill=shirt_hi)

    # 3. Period costume front layers (inside torso outline)
    if costume == "sailor":
        # Classic striped Breton/mariner jersey + belt + knotted neckerchief
        d.polygon(coat_poly, fill=cream)
        for sy in range(int(torso_top + 48 * S), int(hip_y + 44 * S), int(56 * S)):
            d.rectangle([cx - tw_bot, sy, cx + tw_bot, sy + 24 * S], fill=navy_stripe)
        # Side canvas vest panels
        d.polygon([(cx - tw_top + 22 * S, torso_top), (cx - 64 * S, torso_top),
                   (cx - 58 * S, hip_y + 48 * S), (cx - tw_bot, hip_y + 48 * S), (cx - tw_top, torso_top + 70 * S)],
                  fill=shirt, outline=OUTLINE, width=lw // 2)
        d.polygon([(cx + 64 * S, torso_top), (cx + tw_top - 22 * S, torso_top),
                   (cx + tw_top, torso_top + 70 * S), (cx + tw_bot, hip_y + 48 * S), (cx + 58 * S, hip_y + 48 * S)],
                  fill=shirt_dark, outline=OUTLINE, width=lw // 2)
        # Leather waist belt + brass buckle
        d.rectangle([cx - tw_bot + 8 * S, hip_y - 26 * S, cx + tw_bot - 8 * S, hip_y + 18 * S], fill=(44, 30, 22, 255), outline=OUTLINE, width=lw // 2)
        d.rounded_rectangle([cx - 32 * S, hip_y - 28 * S, cx + 32 * S, hip_y + 20 * S], radius=8 * S, fill=GOLD, outline=OUTLINE, width=8 * S)
        # Knotted crimson neckerchief
        d.polygon([(cx - 86 * S, torso_top + 12 * S), (cx + 86 * S, torso_top + 12 * S),
                   (cx + 26 * S, torso_top + 108 * S), (cx - 26 * S, torso_top + 108 * S)],
                  fill=(172, 36, 36, 255), outline=OUTLINE, width=lw // 2)
        d.ellipse([cx - 24 * S, torso_top + 66 * S, cx + 24 * S, torso_top + 114 * S], fill=(144, 26, 26, 255), outline=OUTLINE, width=lw // 2)
    elif costume in ("carpenter", "harrison_old"):
        # Waistcoat front + collar + saddler's leather apron with brass pocket/caliper
        wc_col = (196, 174, 134, 255) if costume == "carpenter" else (182, 168, 146, 255)
        d.polygon([(cx - 64 * S, torso_top + 12 * S), (cx + 64 * S, torso_top + 12 * S),
                   (cx + 52 * S, hip_y + 46 * S), (cx - 52 * S, hip_y + 46 * S)], fill=wc_col, outline=OUTLINE, width=lw // 2)
        d.pieslice([cx - 66 * S, torso_top - 30 * S, cx + 66 * S, torso_top + 68 * S], 0, 180, fill=cream, outline=OUTLINE, width=lw // 2)
        if costume == "carpenter":
            apron = (138, 86, 44, 255)
            apron_d = (112, 66, 32, 255)
            d.rounded_rectangle([cx - 108 * S, torso_top + 108 * S, cx + 108 * S, hip_y + 42 * S], radius=24 * S, fill=apron, outline=OUTLINE, width=lw // 2)
            # Apron pocket + tiny brass caliper peeking out
            d.rounded_rectangle([cx - 58 * S, torso_top + 195 * S, cx + 58 * S, torso_top + 286 * S], radius=14 * S, fill=apron_d, outline=OUTLINE, width=8 * S)
            line(d, [(cx + 16 * S, torso_top + 195 * S), (cx + 32 * S, torso_top + 152 * S)], 12 * S, GOLD)
            for sx in (-1, 1):
                line(d, [(cx + sx * 76 * S, torso_top + 14 * S), (cx + sx * 82 * S, torso_top + 114 * S)], 18 * S, apron_d)
                d.ellipse([cx + sx * 80 * S - 10 * S, torso_top + 114 * S - 10 * S, cx + sx * 80 * S + 10 * S, torso_top + 114 * S + 10 * S], fill=GOLD, outline=OUTLINE, width=5 * S)
        else:
            # Dignified neckerchief + waistcoat buttons for aged Harrison
            d.polygon([(cx - 40 * S, torso_top + 28 * S), (cx + 40 * S, torso_top + 28 * S),
                       (cx + 22 * S, torso_top + 132 * S), (cx - 22 * S, torso_top + 132 * S)], fill=cream, outline=OUTLINE, width=lw // 2)
            for by in (torso_top + 168 * S, torso_top + 232 * S, torso_top + 296 * S):
                d.ellipse([cx - 11 * S, by - 11 * S, cx + 11 * S, by + 11 * S], fill=GOLD, outline=OUTLINE, width=5 * S)
    else:
        # Gentleman / Scholar / Captain / Admiral / William: structured Georgian waistcoat, lapels, ruffled cravat & gold buttons
        wc = buff if costume in ("william", "captain", "admiral") else cream
        lapel = (232, 224, 206, 255) if costume in ("captain", "admiral") else _shade(shirt, 0.68)
        d.polygon([(cx - 58 * S, torso_top + 14 * S), (cx + 58 * S, torso_top + 14 * S),
                   (cx + 48 * S, hip_y + 46 * S), (cx - 48 * S, hip_y + 46 * S)], fill=wc, outline=OUTLINE, width=lw // 2)
        # Coat lapels
        for sx in (-1, 1):
            lp_pts = [(cx + sx * 54 * S, torso_top + 12 * S), (cx + sx * 106 * S, torso_top + 48 * S),
                      (cx + sx * 86 * S, torso_top + 215 * S), (cx + sx * 48 * S, torso_top + 230 * S)]
            d.polygon(lp_pts, fill=lapel, outline=OUTLINE, width=lw // 2)
            if costume in ("captain", "admiral", "scholar"):
                line(d, [(cx + sx * 98 * S, torso_top + 52 * S), (cx + sx * 82 * S, torso_top + 210 * S)], 10 * S, GOLD)
        # Ruffled lace cravat / jabot
        d.polygon([(cx - 42 * S, torso_top + 18 * S), (cx + 42 * S, torso_top + 18 * S),
                   (cx + 28 * S, torso_top + 142 * S), (cx, torso_top + 168 * S), (cx - 28 * S, torso_top + 142 * S)],
                  fill=WHITE, outline=OUTLINE, width=lw // 2)
        for ry in (torso_top + 68 * S, torso_top + 106 * S):
            d.arc([cx - 26 * S, ry - 12 * S, cx + 26 * S, ry + 18 * S], 15, 165, fill=(195, 190, 180, 255), width=6 * S)
        # Brass coat buttons
        btn = GOLD
        for by in (torso_top + 180 * S, torso_top + 245 * S, torso_top + 310 * S):
            for sx in (-1, 1):
                d.ellipse([cx + sx * 68 * S - 13 * S, by - 13 * S, cx + sx * 68 * S + 13 * S, by + 13 * S], fill=btn, outline=OUTLINE, width=5 * S)
        # Naval gold epaulettes
        if costume in ("captain", "admiral"):
            for sx in (-1, 1):
                ex = cx + sx * 116 * S
                d.rounded_rectangle([ex - 42 * S, torso_top - 4 * S, ex + 42 * S, torso_top + 44 * S], radius=16 * S, fill=GOLD, outline=OUTLINE, width=8 * S)
                for fx in (-24, -8, 8, 24):
                    line(d, [(ex + fx * S, torso_top + 34 * S), (ex + fx * S, torso_top + 58 * S)], 7 * S, GOLD)

    # Crisp outer coat outline
    d.line(coat_poly + [coat_poly[0]], fill=OUTLINE, width=lw, joint="curve")

    # 4. Illustrated Sleeved Arms (preserving exact hand_anchor coordinates!)
    l_sh, r_sh = (cx - 134 * S, torso_top + 88 * S), (cx + 134 * S, torso_top + 88 * S)
    sleeve_w, hr = 48 * S, 40 * S
    sleeve_col = cream if costume == "carpenter" else shirt
    cuff_col = WHITE if costume != "sailor" else cream
    gtrim = costume in ("captain", "admiral", "gentleman", "scholar")

    if pose == "point_right":
        _draw_sleeved_arm(d, [l_sh, (cx - 185 * S, hip_y - 70 * S), (cx - 155 * S, hip_y + 18 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
        _draw_sleeved_arm(d, [r_sh, (cx + 265 * S, torso_top + 48 * S), (cx + 390 * S, torso_top - 12 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
    elif pose == "hold_right":
        _draw_sleeved_arm(d, [l_sh, (cx - 185 * S, hip_y - 70 * S), (cx - 155 * S, hip_y + 18 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
        _draw_sleeved_arm(d, [r_sh, (cx + 245 * S, torso_top + 115 * S), (cx + 355 * S, torso_top - 40 * S)], sleeve_w, sleeve_col, cuff_col, skin, int(hr * 1.08), lw, S, gtrim)
    elif pose == "explain":
        for sx in (-1, 1):
            _draw_sleeved_arm(d, [(cx + sx * 134 * S, torso_top + 88 * S), (cx + sx * 245 * S, torso_top + 190 * S), (cx + sx * 320 * S, torso_top + 92 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
    elif pose == "shock":
        for sx in (-1, 1):
            _draw_sleeved_arm(d, [(cx + sx * 134 * S, torso_top + 88 * S), (cx + sx * 295 * S, torso_top + 25 * S), (cx + sx * 235 * S, torso_top - 155 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
    elif pose == "think":
        _draw_sleeved_arm(d, [l_sh, (cx - 200 * S, torso_top + 200 * S), (cx - 28 * S, torso_top + 205 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
        _draw_sleeved_arm(d, [r_sh, (cx + 225 * S, torso_top + 150 * S), (cx + 76 * S, torso_top - 22 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
    elif pose == "cheer":
        for sx in (-1, 1):
            _draw_sleeved_arm(d, [(cx + sx * 134 * S, torso_top + 88 * S), (cx + sx * 250 * S, torso_top - 60 * S), (cx + sx * 290 * S, torso_top - 260 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
    elif pose == "walk":
        _draw_sleeved_arm(d, [l_sh, (cx - 230 * S, torso_top + 150 * S), (cx - 280 * S, torso_top + 40 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
        _draw_sleeved_arm(d, [r_sh, (cx + 190 * S, torso_top + 200 * S), (cx + 150 * S, hip_y + 40 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
    else:  # idle
        for sx in (-1, 1):
            _draw_sleeved_arm(d, [(cx + sx * 134 * S, torso_top + 88 * S), (cx + sx * 190 * S, hip_y - 90 * S), (cx + sx * 170 * S, hip_y + 24 * S)], sleeve_w, sleeve_col, cuff_col, skin, hr, lw, S, gtrim)
    return im


def hand_anchor(pose: str) -> list[float] | None:
    """Right-hand centre in base 1024x1536 pixels (accounting for BODY_W stretch) for prop attachment."""
    raw = {
        "hold_right": (CX + 355.0, TORSO_TOP - 40.0),
        "point_right": (CX + 390.0, TORSO_TOP - 12.0),
        "explain": (CX + 320.0, TORSO_TOP + 92.0),
    }.get(pose)
    if not raw:
        return None
    return [CX + (raw[0] - CX) * BODY_W, raw[1]]


def _draw_body(pose: str, shirt, skin, S: int, costume: str = "none"):
    im, d = canvas(S)
    lw, cx, foot_y, hip_y, torso_top = 24 * S, CX * S, FOOT_Y * S, HIP_Y * S, TORSO_TOP * S
    # legs
    if pose == "walk":
        legs = [((cx - 68 * S, hip_y), (cx - 150 * S, foot_y - 26 * S)), ((cx + 68 * S, hip_y), (cx + 120 * S, foot_y - 26 * S))]
    else:
        legs = [((cx - 68 * S, hip_y), (cx - 86 * S, foot_y - 26 * S)), ((cx + 68 * S, hip_y), (cx + 86 * S, foot_y - 26 * S))]
    for a, b in legs:
        line(d, [a, b], 34 * S)
        d.ellipse([b[0] - 50 * S, foot_y - 54 * S, b[0] + 50 * S, foot_y + 4 * S], fill=SHOE, outline=OUTLINE, width=lw // 2)
    # torso + collar + optional period costume accents
    d.rounded_rectangle([cx - 142 * S, torso_top, cx + 142 * S, hip_y + 42 * S], radius=110 * S, fill=shirt, outline=OUTLINE, width=lw)
    d.pieslice([cx - 68 * S, torso_top - 32 * S, cx + 68 * S, torso_top + 68 * S], 0, 180, fill=COLLAR, outline=OUTLINE, width=lw // 2)
    if costume == "carpenter":
        apron = (118, 78, 44, 255)
        d.rounded_rectangle([cx - 98 * S, torso_top + 95 * S, cx + 98 * S, hip_y + 28 * S], radius=22 * S, fill=apron, outline=OUTLINE, width=lw // 2)
        for sx in (-1, 1):
            line(d, [(cx + sx * 70 * S, torso_top + 18 * S), (cx + sx * 76 * S, torso_top + 100 * S)], 14 * S)
    elif costume in ("gentleman", "captain"):
        # white cravat + coat lapels & brass buttons
        d.polygon([(cx - 32 * S, torso_top + 32 * S), (cx + 32 * S, torso_top + 32 * S), (cx + 18 * S, torso_top + 148 * S), (cx - 18 * S, torso_top + 148 * S)],
                  fill=COLLAR, outline=OUTLINE)
        btn = GOLD if costume == "captain" else (218, 188, 110, 255)
        for by in (torso_top + 175 * S, torso_top + 245 * S, torso_top + 315 * S):
            for sx in (-1, 1):
                d.ellipse([cx + sx * 52 * S - 12 * S, by - 12 * S, cx + sx * 52 * S + 12 * S, by + 12 * S], fill=btn, outline=OUTLINE, width=6 * S)
        if costume == "captain":
            for sx in (-1, 1):
                d.rounded_rectangle([cx + sx * 102 * S - 36 * S, torso_top + 14 * S, cx + sx * 102 * S + 36 * S, torso_top + 48 * S],
                                    radius=12 * S, fill=GOLD, outline=OUTLINE, width=8 * S)
    # arms
    l_sh, r_sh = (cx - 134 * S, torso_top + 92 * S), (cx + 134 * S, torso_top + 92 * S)
    aw, hr = 32 * S, 38 * S
    if pose == "point_right":
        line(d, [l_sh, (cx - 185 * S, hip_y - 70 * S), (cx - 155 * S, hip_y + 18 * S)], aw)
        hand(d, cx - 155 * S, hip_y + 18 * S, hr, skin, lw)
        line(d, [r_sh, (cx + 265 * S, torso_top + 48 * S), (cx + 390 * S, torso_top - 12 * S)], aw)
        hand(d, cx + 390 * S, torso_top - 12 * S, hr, skin, lw)
    elif pose == "hold_right":
        line(d, [l_sh, (cx - 185 * S, hip_y - 70 * S), (cx - 155 * S, hip_y + 18 * S)], aw)
        hand(d, cx - 155 * S, hip_y + 18 * S, hr, skin, lw)
        line(d, [r_sh, (cx + 245 * S, torso_top + 115 * S), (cx + 355 * S, torso_top - 40 * S)], aw)
        hand(d, cx + 355 * S, torso_top - 40 * S, int(hr * 1.08), skin, lw)
    elif pose == "explain":
        for sx in (-1, 1):
            line(d, [(cx + sx * 134 * S, torso_top + 92 * S), (cx + sx * 245 * S, torso_top + 190 * S), (cx + sx * 320 * S, torso_top + 92 * S)], aw)
            hand(d, cx + sx * 320 * S, torso_top + 92 * S, hr, skin, lw)
    elif pose == "shock":
        for sx in (-1, 1):
            line(d, [(cx + sx * 134 * S, torso_top + 92 * S), (cx + sx * 295 * S, torso_top + 25 * S), (cx + sx * 235 * S, torso_top - 155 * S)], aw)
            hand(d, cx + sx * 235 * S, torso_top - 155 * S, hr, skin, lw)
    elif pose == "think":
        line(d, [l_sh, (cx - 200 * S, torso_top + 200 * S), (cx - 28 * S, torso_top + 205 * S)], aw)
        hand(d, cx - 28 * S, torso_top + 205 * S, hr, skin, lw)
        line(d, [r_sh, (cx + 225 * S, torso_top + 150 * S), (cx + 76 * S, torso_top - 22 * S)], aw)
        hand(d, cx + 76 * S, torso_top - 22 * S, hr, skin, lw)
    elif pose == "cheer":
        for sx in (-1, 1):
            line(d, [(cx + sx * 134 * S, torso_top + 92 * S), (cx + sx * 250 * S, torso_top - 60 * S), (cx + sx * 290 * S, torso_top - 260 * S)], aw)
            hand(d, cx + sx * 290 * S, torso_top - 260 * S, hr, skin, lw)
    elif pose == "walk":
        line(d, [l_sh, (cx - 230 * S, torso_top + 150 * S), (cx - 280 * S, torso_top + 40 * S)], aw)
        hand(d, cx - 280 * S, torso_top + 40 * S, hr, skin, lw)
        line(d, [r_sh, (cx + 190 * S, torso_top + 200 * S), (cx + 150 * S, hip_y + 40 * S)], aw)
        hand(d, cx + 150 * S, hip_y + 40 * S, hr, skin, lw)
    else:  # idle
        for sx in (-1, 1):
            line(d, [(cx + sx * 134 * S, torso_top + 92 * S), (cx + sx * 190 * S, hip_y - 90 * S), (cx + sx * 170 * S, hip_y + 24 * S)], aw)
            hand(d, cx + sx * 170 * S, hip_y + 24 * S, hr, skin, lw)
    return im


def draw_head(skin, accessory, hair, S: int, hair_color=OUTLINE, aged: bool = False, style: str = "classic"):
    if style == "rich":
        return _draw_head_rich(skin, accessory, hair, S, hair_color=hair_color, aged=aged)
    im, d = canvas(S)
    lw, hcx, hcy, hr = 24 * S, CX * S, HCY * S, HR * S
    if accessory == "long_hair":  # flowing 18th-c natural silver-white hair (Isaac Newton, distinct from judge wigs)
        silv = (228, 224, 214, 255)
        for sx in (-1, 1):
            d.rounded_rectangle([hcx + sx * (hr - 22 * S) - 72 * S, hcy - 95 * S,
                                 hcx + sx * (hr - 22 * S) + 72 * S, hcy + hr + 55 * S],
                                radius=62 * S, fill=silv, outline=OUTLINE, width=lw // 2)
    d.ellipse([hcx - hr, hcy - hr, hcx + hr, hcy + hr], fill=skin, outline=OUTLINE, width=lw)
    if accessory == "long_hair":
        silv = (228, 224, 214, 255)
        d.pieslice([hcx - hr - 18 * S, hcy - hr - 56 * S, hcx + hr + 18 * S, hcy + 18 * S], 180, 360, fill=silv, outline=OUTLINE, width=lw // 2)
    elif hair != "none":
        d.pieslice([hcx - 155 * S, hcy - hr - 44 * S, hcx + 135 * S, hcy - hr + 128 * S], 185, 355, fill=hair_color, outline=OUTLINE if hair_color != OUTLINE else None, width=lw // 2)
        d.ellipse([hcx - 35 * S, hcy - hr - 62 * S, hcx + 95 * S, hcy - hr + 28 * S], fill=hair_color, outline=OUTLINE if hair_color != OUTLINE else None, width=lw // 2)
    if aged:
        # wispy silver side-temple hair + gentle under-eye creases + faint forehead line
        tuft = hair_color if hair_color != OUTLINE else (214, 210, 200, 255)
        for sx in (-1, 1):
            d.ellipse([hcx + sx * (hr - 8 * S) - 38 * S, hcy - 95 * S, hcx + sx * (hr - 8 * S) + 38 * S, hcy + 20 * S],
                      fill=tuft, outline=OUTLINE, width=lw // 2)
            d.arc([hcx + sx * EX_OFF * S - 36 * S, EY * S + 24 * S, hcx + sx * EX_OFF * S + 36 * S, EY * S + 62 * S],
                  15, 165, fill=(176, 146, 124, 255), width=8 * S)
        d.arc([hcx - 75 * S, hcy - hr + 85 * S, hcx + 75 * S, hcy - hr + 120 * S], 200, 340, fill=(182, 152, 130, 255), width=7 * S)
    if accessory == "glasses":
        for sx in (-1, 1):
            d.ellipse([hcx + sx * EX_OFF * S - 66 * S, EY * S - 60 * S, hcx + sx * EX_OFF * S + 66 * S, EY * S + 60 * S], outline=OUTLINE, width=14 * S)
        line(d, [(hcx - 16 * S, EY * S), (hcx + 16 * S, EY * S)], 14 * S)
    elif accessory == "laurel":
        d.arc([hcx - hr + 20 * S, hcy - hr - 10 * S, hcx + hr - 20 * S, hcy - hr + 120 * S], 190, 350, fill=GOLD, width=26 * S)
    elif accessory == "helmet":  # 17th-century morion-ish cap for sailors/officers
        d.pieslice([hcx - hr - 10 * S, hcy - hr - 90 * S, hcx + hr + 10 * S, hcy - hr + 150 * S], 180, 360, fill=(70, 72, 80, 255), outline=OUTLINE, width=lw // 2)
        d.rounded_rectangle([hcx - hr - 50 * S, hcy - hr + 10 * S, hcx + hr + 50 * S, hcy - hr + 50 * S], radius=16 * S, fill=(70, 72, 80, 255), outline=OUTLINE, width=lw // 2)
    elif accessory == "cap":  # wide-brimmed hat
        d.rounded_rectangle([hcx - hr - 70 * S, hcy - hr + 20 * S, hcx + hr + 70 * S, hcy - hr + 62 * S], radius=18 * S, fill=(40, 30, 24, 255), outline=OUTLINE, width=lw // 2)
        d.rounded_rectangle([hcx - 170 * S, hcy - hr - 120 * S, hcx + 170 * S, hcy - hr + 40 * S], radius=40 * S, fill=(40, 30, 24, 255), outline=OUTLINE, width=lw // 2)
    elif accessory == "tricorn":  # three-cornered hat: flat dark body, gold trim, upturned corners
        dark, top = (34, 30, 38, 255), hcy - hr
        d.polygon([(hcx - hr - 90 * S, top + 30 * S), (hcx - 210 * S, top - 40 * S), (hcx - 60 * S, top - 150 * S), (hcx + 60 * S, top - 150 * S),
                   (hcx + 210 * S, top - 40 * S), (hcx + hr + 90 * S, top + 30 * S), (hcx + hr - 20 * S, top + 80 * S),
                   (hcx, top + 52 * S), (hcx - hr + 20 * S, top + 80 * S)], fill=dark, outline=OUTLINE)
        line(d, [(hcx - hr - 70 * S, top + 34 * S), (hcx, top + 56 * S), (hcx + hr + 70 * S, top + 34 * S)], 12 * S, GOLD)
    elif accessory == "wig":  # powdered wig: cloud over the crown, two side rolls beside the face
        white = (238, 234, 226, 255)
        d.pieslice([hcx - hr - 30 * S, hcy - hr - 90 * S, hcx + hr + 30 * S, hcy + 70 * S], 180, 360, fill=white, outline=OUTLINE, width=lw // 2)
        for sx in (-1, 1):
            for dy in (20, 110, 200):
                cx_ = hcx + sx * (hr - 4 * S)
                d.ellipse([cx_ - 62 * S, hcy + dy * S - 50 * S, cx_ + 62 * S, hcy + dy * S + 50 * S], fill=white, outline=OUTLINE, width=lw // 2)
    elif accessory == "crown":
        pts = []
        for i in range(5):
            x = hcx - 150 * S + i * 75 * S
            pts += [(x, hcy - hr + 30 * S), (x + 37 * S, hcy - hr - 90 * S)]
        pts.append((hcx + 150 * S, hcy - hr + 30 * S))
        d.polygon(pts, fill=GOLD, outline=OUTLINE)
    return im


def _draw_head_rich(skin, accessory, hair, S: int, hair_color=OUTLINE, aged: bool = False):
    """Crisp illustrated 2D head with ears, subtle 2D cel-shaded jaw crescent, warm cheeks, nose mark, and detailed hair/hats."""
    im, d = canvas(S)
    lw, hcx, hcy, hr = 20 * S, CX * S, HCY * S, HR * S
    skin_sh = _shade(skin, 0.90)
    cheek = (min(255, int(skin[0] * 0.98)), int(skin[1] * 0.78), int(skin[2] * 0.72), 140)
    hair_sh = _shade(hair_color, 0.76)

    # Back hair layer for Newton's flowing 18th-c silver locks
    if accessory == "long_hair":
        silv = (232, 228, 218, 255)
        silv_sh = (196, 190, 178, 255)
        for sx in (-1, 1):
            bx = hcx + sx * (hr - 18 * S)
            d.rounded_rectangle([bx - 80 * S, hcy - 100 * S, bx + 80 * S, hcy + hr + 75 * S],
                                radius=68 * S, fill=silv_sh, outline=OUTLINE, width=lw // 2)
            d.rounded_rectangle([bx - 64 * S, hcy - 92 * S, bx + 64 * S, hcy + hr + 56 * S],
                                radius=54 * S, fill=silv, outline=None)
            for cy_off in (-10, 75, 160):
                d.arc([bx - 48 * S, hcy + cy_off * S, bx + 48 * S, hcy + (cy_off + 65) * S],
                      20 if sx > 0 else 10, 165 if sx > 0 else 160, fill=silv_sh, width=8 * S)

    # Ears behind head contour (hidden under full wigs)
    if accessory not in ("wig", "long_hair"):
        for sx in (-1, 1):
            ex = hcx + sx * (hr - 6 * S)
            d.ellipse([ex - 36 * S, hcy - 34 * S, ex + 36 * S, hcy + 46 * S], fill=skin_sh if sx > 0 else skin, outline=OUTLINE, width=lw // 2)
            d.arc([ex - 16 * S, hcy - 12 * S, ex + 16 * S, hcy + 26 * S], 110 if sx < 0 else 280, 260 if sx < 0 else 80, fill=_shade(skin, 0.75), width=7 * S)

    # Main head oval + subtle 2D cel-shading crescent on bottom-right (alpha-composited so face skin stays opaque!)
    d.ellipse([hcx - hr, hcy - hr, hcx + hr, hcy + hr], fill=skin)
    sh_layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh_layer)
    sd.ellipse([hcx - hr, hcy - hr, hcx + hr, hcy + hr], fill=skin_sh)
    # Erase upper-left lit area by punching out with RGBA(0,0,0,0) on a separate alpha mask
    sh_mask = Image.new("L", im.size, 0)
    smd = ImageDraw.Draw(sh_mask)
    smd.ellipse([hcx - hr + lw // 2, hcy - hr + lw // 2, hcx + hr - lw // 2, hcy + hr - lw // 2], fill=255)
    smd.ellipse([hcx - hr - 28 * S, hcy - hr - 32 * S, hcx + hr - 36 * S, hcy + hr - 36 * S], fill=0)
    sh_clip = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh_clip.paste(sh_layer, (0, 0), sh_mask)
    im = Image.alpha_composite(im, sh_clip)

    # Subtle rosy cheek ovals & clean minimalist nose mark
    ck_layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ckd = ImageDraw.Draw(ck_layer)
    for sx in (-1, 1):
        ckd.ellipse([hcx + sx * 138 * S - 36 * S, hcy + 34 * S, hcx + sx * 138 * S + 36 * S, hcy + 74 * S], fill=cheek)
    im = Image.alpha_composite(im, ck_layer)
    d = ImageDraw.Draw(im)
    # Delicate curved nose bridge
    d.arc([hcx - 20 * S, hcy + 16 * S, hcx + 20 * S, hcy + 56 * S], 25, 145, fill=_shade(skin, 0.72), width=8 * S)

    # Crisp dark head outline
    d.ellipse([hcx - hr, hcy - hr, hcx + hr, hcy + hr], outline=OUTLINE, width=lw)

    # Hair / Crown (hugging forehead snugly)
    if accessory == "long_hair":
        silv = (232, 228, 218, 255)
        silv_sh = (196, 190, 178, 255)
        d.pieslice([hcx - hr - 22 * S, hcy - hr - 44 * S, hcx + hr + 22 * S, hcy + 52 * S], 180, 360, fill=silv, outline=OUTLINE, width=lw // 2)
        d.arc([hcx - 140 * S, hcy - hr - 12 * S, hcx + 140 * S, hcy + 16 * S], 200, 340, fill=silv_sh, width=9 * S)
    elif hair != "none":
        # Sculpted period hair hugging the crown & temples snugly
        d.pieslice([hcx - hr - 8 * S, hcy - hr - 28 * S, hcx + hr + 8 * S, hcy - 28 * S], 184, 356, fill=hair_color, outline=OUTLINE, width=lw // 2)
        d.ellipse([hcx - 95 * S, hcy - hr - 46 * S, hcx + 125 * S, hcy - hr + 64 * S], fill=hair_color, outline=OUTLINE, width=lw // 2)
        d.arc([hcx - 85 * S, hcy - hr - 26 * S, hcx + 95 * S, hcy - hr + 40 * S], 205, 330, fill=_shade(hair_color, 1.35) if hair_color != OUTLINE else (64, 60, 72, 255), width=8 * S)

    if aged:
        tuft = hair_color if hair_color != OUTLINE else (220, 216, 206, 255)
        for sx in (-1, 1):
            d.ellipse([hcx + sx * (hr - 8 * S) - 42 * S, hcy - 102 * S, hcx + sx * (hr - 8 * S) + 42 * S, hcy + 24 * S],
                      fill=tuft, outline=OUTLINE, width=lw // 2)
            d.arc([hcx + sx * EX_OFF * S - 38 * S, EY * S + 26 * S, hcx + sx * EX_OFF * S + 38 * S, EY * S + 64 * S],
                  15, 165, fill=(176, 142, 118, 255), width=7 * S)
        d.arc([hcx - 78 * S, hcy - hr + 82 * S, hcx + 78 * S, hcy - hr + 118 * S], 200, 340, fill=(180, 148, 124, 255), width=7 * S)

    # Accessories (hats, wigs, spectacles)
    if accessory in ("glasses", "wig_glasses"):
        if accessory == "wig_glasses":
            accessory = "wig"
            draw_spec = True
        else:
            draw_spec = True
    else:
        draw_spec = False

    if accessory == "laurel":
        d.arc([hcx - hr + 20 * S, hcy - hr - 10 * S, hcx + hr - 20 * S, hcy - hr + 120 * S], 190, 350, fill=GOLD, width=26 * S)
    elif accessory == "cap":  # Tarred 18th-c mariner's hat sitting snugly on forehead
        hat_c = (44, 38, 36, 255)
        hat_hi = (72, 62, 58, 255)
        d.rounded_rectangle([hcx - 178 * S, hcy - hr - 96 * S, hcx + 178 * S, hcy - hr + 76 * S], radius=48 * S, fill=hat_c, outline=OUTLINE, width=lw // 2)
        d.rounded_rectangle([hcx - 172 * S, hcy - hr + 8 * S, hcx + 172 * S, hcy - hr + 56 * S], radius=10 * S, fill=(28, 52, 92, 255), outline=OUTLINE, width=8 * S)
        d.rounded_rectangle([hcx - hr - 78 * S, hcy - hr + 46 * S, hcx + hr + 78 * S, hcy - hr + 94 * S], radius=22 * S, fill=hat_c, outline=OUTLINE, width=lw // 2)
        d.arc([hcx - 140 * S, hcy - hr - 80 * S, hcx + 100 * S, hcy - hr], 200, 320, fill=hat_hi, width=10 * S)
        line(d, [(hcx + 145 * S, hcy - hr + 74 * S), (hcx + 185 * S, hcy - hr + 148 * S)], 16 * S, (28, 52, 92, 255))
    elif accessory == "tricorn":  # Crisp Royal Navy tricorne sitting snugly on forehead with gold braid & cockade
        dark, top = (28, 30, 42, 255), hcy - hr + 42 * S
        pts = [(hcx - hr - 96 * S, top + 28 * S), (hcx - 216 * S, top - 44 * S), (hcx - 64 * S, top - 158 * S), (hcx + 64 * S, top - 158 * S),
               (hcx + 216 * S, top - 44 * S), (hcx + hr + 96 * S, top + 28 * S), (hcx + hr - 16 * S, top + 84 * S),
               (hcx, top + 54 * S), (hcx - hr + 16 * S, top + 84 * S)]
        d.polygon(pts, fill=dark, outline=OUTLINE)
        d.line(pts + [pts[0]], fill=OUTLINE, width=lw // 2, joint="curve")
        line(d, [(hcx - hr - 82 * S, top + 28 * S), (hcx - 204 * S, top - 42 * S), (hcx - 60 * S, top - 146 * S),
                 (hcx + 60 * S, top - 146 * S), (hcx + 204 * S, top - 42 * S), (hcx + hr + 82 * S, top + 28 * S)], 14 * S, GOLD)
        line(d, [(hcx - hr - 72 * S, top + 34 * S), (hcx, top + 58 * S), (hcx + hr + 72 * S, top + 34 * S)], 12 * S, GOLD)
        cx_c, cy_c = hcx - 118 * S, top - 34 * S
        d.ellipse([cx_c - 30 * S, cy_c - 30 * S, cx_c + 30 * S, cy_c + 30 * S], fill=(22, 24, 30, 255), outline=GOLD, width=8 * S)
        d.ellipse([cx_c - 10 * S, cy_c - 10 * S, cx_c + 10 * S, cy_c + 10 * S], fill=GOLD)
    elif accessory == "wig":  # Multi-tiered sculpted powdered Georgian periwig hugging forehead cleanly
        white = (242, 238, 230, 255)
        wsh = (206, 200, 190, 255)
        d.pieslice([hcx - hr - 34 * S, hcy - hr - 74 * S, hcx + hr + 34 * S, hcy + 88 * S], 180, 360, fill=white, outline=OUTLINE, width=lw // 2)
        for sx in (-1, 1):
            d.ellipse([hcx + sx * 88 * S - 106 * S, hcy - hr - 64 * S, hcx + sx * 88 * S + 106 * S, hcy - hr + 64 * S], fill=white, outline=OUTLINE, width=lw // 2)
            d.arc([hcx + sx * 82 * S - 72 * S, hcy - hr - 44 * S, hcx + sx * 82 * S + 72 * S, hcy - hr + 40 * S], 200, 340, fill=wsh, width=9 * S)
            for dy in (12, 94, 176):
                cx_ = hcx + sx * (hr + 2 * S)
                d.ellipse([cx_ - 66 * S, hcy + dy * S - 48 * S, cx_ + 66 * S, hcy + dy * S + 48 * S], fill=white, outline=OUTLINE, width=lw // 2)
                d.arc([cx_ - 44 * S, hcy + dy * S - 26 * S, cx_ + 44 * S, hcy + dy * S + 28 * S], 20, 160, fill=wsh, width=8 * S)

    if draw_spec:
        brass_spec = (188, 146, 56, 255)
        for sx in (-1, 1):
            gx = hcx + sx * EX_OFF * S
            d.ellipse([gx - 64 * S, EY * S - 58 * S, gx + 64 * S, EY * S + 58 * S], outline=OUTLINE, width=16 * S)
            d.ellipse([gx - 64 * S, EY * S - 58 * S, gx + 64 * S, EY * S + 58 * S], outline=brass_spec, width=8 * S)
        line(d, [(hcx - 18 * S, EY * S), (hcx + 18 * S, EY * S)], 14 * S, OUTLINE)
        line(d, [(hcx - 18 * S, EY * S), (hcx + 18 * S, EY * S)], 7 * S, brass_spec)

    return im


def draw_eyes(kind: str, S: int):
    im, d = canvas(S)
    hcx, ey, lw = CX * S, EY * S, 24 * S
    off = EX_OFF * S
    if kind == "neutral":
        for sx in (-1, 1):
            d.ellipse([hcx + sx * off - 24 * S, ey - 30 * S, hcx + sx * off + 24 * S, ey + 30 * S], fill=OUTLINE)
            d.ellipse([hcx + sx * off - 10 * S, ey - 18 * S, hcx + sx * off + 2 * S, ey - 6 * S], fill=WHITE)
    elif kind == "wide":
        for sx in (-1, 1):
            d.ellipse([hcx + sx * off - 54 * S, ey - 58 * S, hcx + sx * off + 54 * S, ey + 58 * S], fill=WHITE, outline=OUTLINE, width=lw // 2)
            d.ellipse([hcx + sx * off - 16 * S, ey - 16 * S, hcx + sx * off + 16 * S, ey + 16 * S], fill=OUTLINE)
    elif kind == "narrow":
        # stern / furrowed brows: outer higher, inner lower (\ /) — fixed from inverted PIL Y sign
        for sx in (-1, 1):
            d.rounded_rectangle([hcx + sx * off - 44 * S, ey - 12 * S, hcx + sx * off + 44 * S, ey + 18 * S], radius=12 * S, fill=OUTLINE)
            if sx < 0:
                line(d, [(hcx - off - 48 * S, ey - 58 * S), (hcx - off + 48 * S, ey - 38 * S)], 16 * S)
            else:
                line(d, [(hcx + off - 48 * S, ey - 38 * S), (hcx + off + 48 * S, ey - 58 * S)], 16 * S)
    elif kind == "angry":
        for sx in (-1, 1):
            d.ellipse([hcx + sx * off - 24 * S, ey - 24 * S, hcx + sx * off + 24 * S, ey + 26 * S], fill=OUTLINE)
            if sx < 0:
                line(d, [(hcx - off - 50 * S, ey - 68 * S), (hcx - off + 48 * S, ey - 32 * S)], 18 * S)
            else:
                line(d, [(hcx + off - 48 * S, ey - 32 * S), (hcx + off + 50 * S, ey - 68 * S)], 18 * S)
    elif kind == "side_look":
        for sx in (-1, 1):
            d.ellipse([hcx + sx * off - 42 * S, ey - 42 * S, hcx + sx * off + 42 * S, ey + 42 * S], fill=WHITE, outline=OUTLINE, width=lw // 2)
            d.ellipse([hcx + sx * off + 2 * S, ey - 16 * S, hcx + sx * off + 32 * S, ey + 16 * S], fill=OUTLINE)
    elif kind == "skeptical":
        d.rounded_rectangle([hcx - off - 40 * S, ey - 10 * S, hcx - off + 40 * S, ey + 16 * S], radius=10 * S, fill=OUTLINE)
        line(d, [(hcx - off - 46 * S, ey - 34 * S), (hcx - off + 44 * S, ey - 28 * S)], 16 * S)
        d.ellipse([hcx + off - 28 * S, ey - 34 * S, hcx + off + 28 * S, ey + 34 * S], fill=OUTLINE)
        line(d, [(hcx + off - 44 * S, ey - 68 * S), (hcx + off + 44 * S, ey - 84 * S)], 16 * S)
    elif kind == "closed":
        for sx in (-1, 1):
            d.arc([hcx + sx * off - 42 * S, ey - 18 * S, hcx + sx * off + 42 * S, ey + 32 * S], 0, 180, fill=OUTLINE, width=16 * S)
    elif kind == "sad":
        # weary / sorrowful brows: inner HIGHER, outer LOWER (/ \) — fixed from inverted PIL Y sign
        for sx in (-1, 1):
            d.ellipse([hcx + sx * off - 24 * S, ey - 22 * S, hcx + sx * off + 24 * S, ey + 30 * S], fill=OUTLINE)
            d.ellipse([hcx + sx * off - 8 * S, ey - 10 * S, hcx + sx * off + 3 * S, ey + 1 * S], fill=WHITE)
            if sx < 0:
                line(d, [(hcx - off - 46 * S, ey - 42 * S), (hcx - off + 46 * S, ey - 72 * S)], 16 * S)
            else:
                line(d, [(hcx + off - 46 * S, ey - 72 * S), (hcx + off + 46 * S, ey - 42 * S)], 16 * S)
    return im


def draw_mouth(kind: str, S: int):
    im, d = canvas(S)
    hcx, my = CX * S, MY * S
    if kind == "closed":
        line(d, [(hcx - 52 * S, my), (hcx + 52 * S, my - 4 * S)], 16 * S)
    elif kind == "grin":
        d.arc([hcx - 78 * S, my - 48 * S, hcx + 78 * S, my + 48 * S], 12, 168, fill=OUTLINE, width=18 * S)
    elif kind == "frown":
        d.arc([hcx - 64 * S, my - 10 * S, hcx + 64 * S, my + 72 * S], 195, 345, fill=OUTLINE, width=18 * S)
    elif kind == "small_open":
        d.ellipse([hcx - 34 * S, my - 26 * S, hcx + 34 * S, my + 32 * S], fill=OUTLINE)
    elif kind == "wide_open":
        d.pieslice([hcx - 72 * S, my - 48 * S, hcx + 72 * S, my + 78 * S], 0, 180, fill=OUTLINE)
        d.pieslice([hcx - 46 * S, my + 8 * S, hcx + 46 * S, my + 70 * S], 0, 180, fill=TONGUE)
    elif kind == "o_shock":
        d.ellipse([hcx - 42 * S, my - 44 * S, hcx + 42 * S, my + 56 * S], fill=OUTLINE)
    elif kind == "ee":
        d.rounded_rectangle([hcx - 60 * S, my - 18 * S, hcx + 60 * S, my + 26 * S], radius=14 * S, fill=OUTLINE)
        d.rounded_rectangle([hcx - 48 * S, my - 8 * S, hcx + 48 * S, my + 6 * S], radius=6 * S, fill=WHITE)
    return im


def draw_extra(kind: str, S: int):
    im, d = canvas(S)
    hcx, hcy, hr = CX * S, HCY * S, HR * S
    if kind == "sweat_drop":
        sx, sy = hcx + hr + 26 * S, hcy - 110 * S
        d.polygon([(sx, sy - 54 * S), (sx - 34 * S, sy + 20 * S), (sx + 34 * S, sy + 20 * S)], fill=SWEAT, outline=OUTLINE)
        d.ellipse([sx - 34 * S, sy - 10 * S, sx + 34 * S, sy + 54 * S], fill=SWEAT, outline=OUTLINE, width=12 * S)
    elif kind == "blush":
        for s in (-1, 1):
            d.ellipse([hcx + s * 150 * S - 40 * S, hcy + 40 * S, hcx + s * 150 * S + 40 * S, hcy + 80 * S], fill=(255, 150, 150, 160))
    return im


def save_cropped(im: Image.Image, path: Path, S: int) -> dict | None:
    bbox = im.getbbox()
    if not bbox:
        return None
    pad = 6 * S
    x0, y0 = max(0, bbox[0] - pad), max(0, bbox[1] - pad)
    x1, y1 = min(im.width, bbox[2] + pad), min(im.height, bbox[3] + pad)
    im.crop((x0, y0, x1, y1)).save(path)
    # box in base-canvas pixels (1024x1536), independent of S
    return {"file": path.name, "x": x0 / S, "y": y0 / S, "w": (x1 - x0) / S, "h": (y1 - y0) / S}


def hex_rgb(s: str):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


def rgb(s: str):
    r, g, b = (int(v) for v in s.split(","))
    return (r, g, b, 255)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--out", required=True)
    ap.add_argument("--shirt", default="36,56,86")
    ap.add_argument("--skin", default="255,224,196")
    ap.add_argument("--accessory", default="none")
    ap.add_argument("--hair", default="outline")
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--body", choices=sorted(BODIES), default=None)
    ap.add_argument("--recolor", default=None, help="shirt/coat colour as '#rrggbb' (wins over --shirt)")
    ap.add_argument("--hair-color", default=None, help="hair fill colour as '#rrggbb' (e.g. '#d8d4cb' for grey/white)")
    ap.add_argument("--age", action="store_true", help="aged face lines and silver temple tufts")
    ap.add_argument("--costume", choices=["none", "carpenter", "harrison_old", "gentleman", "scholar", "captain", "admiral", "william", "sailor"], default="none")
    ap.add_argument("--style", choices=["classic", "rich"], default="classic")
    args = ap.parse_args()
    set_body(args.body)
    S = args.scale
    out = Path(args.out) / args.name
    out.mkdir(parents=True, exist_ok=True)
    anchors = {p: hand_anchor(p) for p in POSES if hand_anchor(p)}
    rig = {"name": args.name, "canvas": [W, H], "scale": S, "neck": [CX, TORSO_TOP], "head_center": [CX, HCY],
           "eye_center": [CX, EY], "mouth_center": [CX, MY], "hand_anchors": anchors,
           "parts": {"body": {}, "head": {}, "eyes": {}, "mouth": {}, "extra": {}}}
    shirt, skin = (hex_rgb(args.recolor) if args.recolor else rgb(args.shirt)), rgb(args.skin)
    hair_col = hex_rgb(args.hair_color) if args.hair_color else OUTLINE
    for pose in POSES:
        rig["parts"]["body"][pose] = save_cropped(draw_body(pose, shirt, skin, S, costume=args.costume, style=args.style), out / f"body_{pose}.png", S)
    rig["parts"]["head"]["default"] = save_cropped(draw_head(skin, args.accessory, args.hair, S, hair_color=hair_col, aged=args.age, style=args.style), out / "head.png", S)
    for k in EYES:
        rig["parts"]["eyes"][k] = save_cropped(draw_eyes(k, S), out / f"eyes_{k}.png", S)
    for k in MOUTHS:
        rig["parts"]["mouth"][k] = save_cropped(draw_mouth(k, S), out / f"mouth_{k}.png", S)
    for k in EXTRAS:
        rig["parts"]["extra"][k] = save_cropped(draw_extra(k, S), out / f"extra_{k}.png", S)
    (out / "rig.json").write_text(json.dumps(rig, indent=1), encoding="utf-8")
    # contact sheet for a quick visual check
    sheet = Image.new("RGBA", (W * 4, H * 2), (40, 40, 48, 255))
    for i, pose in enumerate(POSES[:8]):
        comp = Image.alpha_composite(draw_body(pose, shirt, skin, 1, costume=args.costume, style=args.style),
                                     draw_head(skin, args.accessory, args.hair, 1, hair_color=hair_col, aged=args.age, style=args.style))
        comp = Image.alpha_composite(comp, draw_eyes(EYES[i % len(EYES)], 1))
        comp = Image.alpha_composite(comp, draw_mouth(MOUTHS[i % len(MOUTHS)], 1))
        sheet.paste(comp, ((i % 4) * W, (i // 4) * H), comp)
    sheet.resize((W * 2, H), Image.Resampling.LANCZOS).save(out / "_sheet.png")
    print(f"rig {args.name}: {len(POSES)} bodies, {len(EYES)} eyes, {len(MOUTHS)} mouths -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
