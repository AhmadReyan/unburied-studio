"""Build an Open-Films-inspired 2.5D Neural Depth + Normal-Mapped Relit Parallax + 3D FX scene in Blender.

Usage:
  blender -b --python studio/scripts/build_parallax_scene.py -- --episode studio/episodes/<slug>

Upgrades from `angelo-manalo/open-films`:
- Word-locked 12-beat pacing (cuts strictly on Whisper word starts, avg 4.8 s, zero 10-12 s holds).
- Perspective-corrected 3D displaced relief meshes from Depth Anything V2 16-bit depth maps.
- Tangent-space RGB Normal Maps derived from depth -> hybrid relit shader (82% crisp artwork + 18% real 3D
  Principled BSDF) driven by animated moving 3D lights per shot (sweeping golden sunbeam, flickering tungsten
  desk lamp, pulsing cyan lab monitor, blazing exothermic hot-mix glow, blooming crystal interior light!).
- Layered 3D animated environmental FX (steam, ocean mist, Pantheon dust, rainwater streaks, rising underwater
  bubbles, growing crystal sparkles) + safe-zoned dark matte-card 3D callouts.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

SCRIPTS = Path(__file__).resolve().parent
STUDIO = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
from build_scene import make_callout, move_to, link_collection, set_hidden  # noqa: E402
from camera_ease import ease_ricks_40  # noqa: E402

REF_D = 5.0
REF_LENS = 50.0
HALF_H = REF_D * (18.0 / REF_LENS)       # 1.80 m
HALF_W = HALF_H * (9.0 / 16.0)           # 1.0125 m
SET_STEP = 40.0

# 12 word-locked beats for Episode 5 (exact Whisper word start frames from captions/voice.json)
BEATS_EP05 = [
    {
        "id": "01a", "start_frame": 0, "end_frame": 87, "words": "Modern concrete crumbles",
        "keyframe": "keyframes/kf01_seawall_hook.png", "relief": 1.35,
        # Tight dramatic start on crumbling rusted-rebar modern pier (left)
        "loc0": (-0.36, -4.65, 0.04), "loc1": (-0.22, -4.78, 0.08),
        "aim0": (-0.30, 0.0, 0.08),   "aim1": (-0.18, 0.0, 0.10),
        "lens0": 68.0, "lens1": 62.0, "fx": "water_mist",
        "light": {"col": (1.0, 0.72, 0.45), "e0": 95, "e1": 120, "p0": (-0.8, -1.8, 0.9), "p1": (-0.1, -1.8, 0.7)},
        "callout": None,
    },
    {
        "id": "01b", "start_frame": 87, "end_frame": 204, "words": "Roman seawalls have",
        "keyframe": "keyframes/kf01_seawall_hook.png", "relief": 1.35,
        # Bold zoomed-out sweep across crashing waves onto towering golden Roman seawall (right)
        "loc0": (-0.14, -4.92, 0.08), "loc1": (0.30, -4.68, -0.02),
        "aim0": (-0.08, 0.0, 0.12),   "aim1": (0.22, 0.0, 0.12),
        "lens0": 58.0, "lens1": 64.0, "fx": "water_mist",
        "light": {"col": (1.0, 0.78, 0.42), "e0": 110, "e1": 165, "p0": (-0.2, -1.9, 1.1), "p1": (0.8, -1.7, 0.8)},
        "callout": {"text": "2,000 YEARS // ROMAN SEAWALLS", "at": 36, "uv": (0.50, 0.83)},
    },
    {
        "id": "02a", "start_frame": 204, "end_frame": 353, "words": "Rome's Pantheon still",
        "keyframe": "keyframes/kf02_pantheon_dome.png", "relief": 1.45,
        # Wide majestic Pantheon rotunda tilt rising toward the golden oculus
        "loc0": (-0.22, -4.90, -0.24), "loc1": (0.10, -4.74, 0.04),
        "aim0": (-0.08, 0.0, -0.22),   "aim1": (0.02, 0.0, 0.10),
        "lens0": 56.5, "lens1": 60.0, "fx": "sunbeam_dust",
        "light": {"col": (1.0, 0.86, 0.56), "e0": 135, "e1": 175, "p0": (-0.6, -1.7, 1.5), "p1": (0.5, -1.7, 1.2)},
        "callout": None,
    },
    {
        "id": "02b", "start_frame": 353, "end_frame": 454, "words": "43 meters wide",
        "keyframe": "keyframes/kf02_pantheon_dome.png", "relief": 1.45,
        # Closer architectural coffer & oculus sweep with golden sunbeam lighting
        "loc0": (-0.16, -4.64, 0.14), "loc1": (0.24, -4.56, 0.24),
        "aim0": (-0.06, 0.0, 0.26),   "aim1": (0.06, 0.0, 0.34),
        "lens0": 64.0, "lens1": 68.0, "fx": "sunbeam_dust",
        "light": {"col": (1.0, 0.90, 0.62), "e0": 165, "e1": 210, "p0": (0.3, -1.5, 1.6), "p1": (-0.4, -1.6, 1.0)},
        "callout": {"text": "43 METERS WIDE // ZERO STEEL INSIDE", "at": 4, "uv": (0.50, 0.68)},
    },
    {
        "id": "03", "start_frame": 454, "end_frame": 632, "words": "For decades scientists",
        "keyframe": "keyframes/kf03_lime_clasts.png", "relief": 1.25,
        # Pan & push from brass calipers onto speckled chalk-white lime clasts + flickering warm lamp
        "loc0": (-0.24, -4.92, 0.06), "loc1": (0.16, -4.66, -0.04),
        "aim0": (-0.14, 0.0, 0.04),   "aim1": (0.06, 0.0, 0.14),
        "lens0": 58.0, "lens1": 65.5, "fx": "lamp_motes",
        "light": {"col": (1.0, 0.78, 0.44), "e0": 135, "e1": 165, "p0": (0.6, -1.6, 1.2), "p1": (0.2, -1.5, 0.8), "flicker": True},
        "callout": None,
    },
    {
        "id": "04", "start_frame": 632, "end_frame": 759, "words": "In 2023 MIT",
        "keyframe": "keyframes/kf04_mit_discovery.png", "relief": 1.30,
        # Pan from pulsing cyan crystal-lattice screen (left) onto MIT scientist at microscope (right)
        "loc0": (-0.26, -4.88, 0.04), "loc1": (0.20, -4.70, 0.06),
        "aim0": (-0.18, 0.0, 0.12),   "aim1": (0.14, 0.0, 0.10),
        "lens0": 59.0, "lens1": 64.0, "fx": "lab_glow",
        "light": {"col": (0.45, 0.88, 1.0), "e0": 115, "e1": 170, "p0": (-0.7, -1.5, 0.7), "p1": (0.1, -1.6, 0.6), "pulse": True},
        "callout": {"text": "2023 // MIT DISCOVERY", "at": 6, "uv": (0.50, 0.83)},
    },
    {
        "id": "05a", "start_frame": 759, "end_frame": 962, "words": "Instead of wet",
        "keyframe": "keyframes/kf05_roman_hotmix.png", "relief": 1.40,
        # Wide Pozzuoli harbor sweep onto Roman builders shoveling quicklime + rising billowing 3D steam
        "loc0": (-0.26, -4.92, 0.12), "loc1": (0.18, -4.70, -0.04),
        "aim0": (-0.14, 0.0, 0.14),   "aim1": (0.06, 0.0, 0.04),
        "lens0": 55.5, "lens1": 61.5, "fx": "hotmix_steam",
        "light": {"col": (1.0, 0.68, 0.34), "e0": 140, "e1": 185, "p0": (-0.2, -1.6, 0.2), "p1": (0.4, -1.5, 0.6), "flicker": True},
        "callout": {"text": "HOT-MIXING // QUICKLIME + VOLCANIC ASH", "at": 88, "uv": (0.50, 0.83)},
    },
    {
        "id": "05b", "start_frame": 962, "end_frame": 1062, "words": "trapping reactive lime",
        "keyframe": "keyframes/kf05b_lime_pockets.png", "relief": 1.25,
        # NEW CUTAWAY: Glowing freshly hot-mixed mortar cross-section with chalk-white reactive lime pockets!
        "loc0": (-0.18, -4.86, 0.06), "loc1": (0.18, -4.64, -0.02),
        "aim0": (-0.10, 0.0, 0.08),   "aim1": (0.08, 0.0, 0.06),
        "lens0": 58.0, "lens1": 64.5, "fx": "lime_heat",
        "light": {"col": (1.0, 0.62, 0.22), "e0": 130, "e1": 210, "p0": (-0.4, -1.5, 0.1), "p1": (0.4, -1.4, 0.3), "flicker": True},
        "callout": None,
    },
    {
        "id": "06", "start_frame": 1062, "end_frame": 1283, "words": "When cracks open",
        "keyframe": "keyframes/kf06_crack_healing.png", "relief": 1.15,
        # Macro cutaway push + rainwater streaks + blooming golden crystal interior light!
        "loc0": (0.14, -4.92, 0.18), "loc1": (-0.12, -4.62, -0.10),
        "aim0": (0.04, 0.0, 0.22),   "aim1": (-0.02, 0.0, -0.02),
        "lens0": 58.0, "lens1": 66.0, "fx": "rain_crystals",
        "light": {"col": (1.0, 0.90, 0.58), "e0": 85, "e1": 240, "p0": (0.0, -1.5, 0.6), "p1": (0.0, -1.3, -0.1)},
        "callout": None,
    },
    {
        "id": "07", "start_frame": 1283, "end_frame": 1396, "words": "In lab tests",
        "keyframe": "keyframes/kf07_lab_two_weeks.png", "relief": 1.25,
        # Crisp before/after horizontal pan across cracked grey core left -> gleaming healed Roman core right
        "loc0": (-0.22, -4.92, 0.04), "loc1": (0.20, -4.76, 0.04),
        "aim0": (-0.15, 0.0, 0.08),   "aim1": (0.13, 0.0, 0.08),
        "lens0": 58.0, "lens1": 61.5, "fx": "calcite_sheen",
        "light": {"col": (1.0, 0.94, 0.78), "e0": 110, "e1": 195, "p0": (-0.6, -1.6, 0.8), "p1": (0.5, -1.4, 0.4)},
        "callout": {"text": "2 WEEKS // CRACKS SELF-HEALED", "at": 42, "uv": (0.50, 0.82)},
    },
    {
        "id": "08a", "start_frame": 1396, "end_frame": 1594, "words": "In Roman harbors",
        "keyframe": "keyframes/kf08a_seawater_crystals.png", "relief": 1.30,
        # NEW CUTAWAY: Underwater macro seawater growing interlocking tobermorite crystal needles!
        "loc0": (-0.20, -4.88, 0.12), "loc1": (0.18, -4.64, -0.06),
        "aim0": (-0.10, 0.0, 0.12),   "aim1": (0.06, 0.0, 0.04),
        "lens0": 57.5, "lens1": 64.5, "fx": "underwater_crystals",
        "light": {"col": (0.55, 0.92, 1.0), "e0": 120, "e1": 215, "p0": (-0.4, -1.6, 1.3), "p1": (0.3, -1.4, 0.2), "pulse": True},
        "callout": {"text": "TOBERMORITE // GROWS STRONGER IN SEA", "at": 78, "uv": (0.50, 0.83)},
    },
    {
        "id": "08b", "start_frame": 1594, "end_frame": 1751, "words": "We thought Rome",
        "keyframe": "keyframes/kf08_harbor_crystals_payoff.png", "relief": 1.40,
        # Grand golden-hour Roman seawall pull-back & pan rhyming back into Frame 1
        "loc0": (0.22, -4.68, -0.04), "loc1": (-0.20, -4.94, 0.10),
        "aim0": (0.12, 0.0, 0.04),    "aim1": (-0.08, 0.0, 0.12),
        "lens0": 62.0, "lens1": 55.5, "fx": "harbor_crystals",
        "light": {"col": (1.0, 0.82, 0.48), "e0": 140, "e1": 185, "p0": (0.7, -1.8, 1.0), "p1": (-0.5, -1.7, 0.8)},
        "callout": None,
    },
]


def argv_after_dashes() -> list[str]:
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def load_depth_grid(depth_path: Path, nx: int, ny: int) -> list[list[float]]:
    img = bpy.data.images.load(str(depth_path), check_existing=False)
    w, h = img.size[0], img.size[1]
    px = list(img.pixels)
    grid = []
    for j in range(ny + 1):
        v = j / ny
        py = min(h - 1, max(0, int(round(v * (h - 1)))))
        row = []
        for i in range(nx + 1):
            u = i / nx
            px_i = min(w - 1, max(0, int(round(u * (w - 1)))))
            idx = (py * w + px_i) * 4
            row.append(float(px[idx]))
        grid.append(row)
    bpy.data.images.remove(img)
    return grid


def build_relit_relief_mesh(name: str, ox: float, color_path: Path, depth_path: Path, normal_path: Path, relief: float, col):
    """Perspective-corrected 3D depth-displaced mesh with Open-Films Hybrid Normal-Mapped Relighting Shader."""
    nx, ny = 96, 170
    dep = load_depth_grid(depth_path, nx, ny)

    bm = bmesh.new()
    verts = []
    for j in range(ny + 1):
        v = j / ny
        nz = (v - 0.5) * 2.0
        row = []
        for i in range(nx + 1):
            u = i / nx
            nx_ = (u - 0.5) * 2.0
            d = dep[j][i]
            dist = REF_D + (0.5 - d) * relief
            s = dist / REF_D
            vx = ox + nx_ * HALF_W * s
            vy = -REF_D + dist
            vz = nz * HALF_H * s
            row.append(bm.verts.new((vx, vy, vz)))
        verts.append(row)

    uv_layer = bm.loops.layers.uv.verify()
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            f.smooth = True
            uvs = (
                (i / nx, j / ny),
                ((i + 1) / nx, j / ny),
                ((i + 1) / nx, (j + 1) / ny),
                (i / nx, (j + 1) / ny),
            )
            for lp, c in zip(f.loops, uvs):
                lp[uv_layer].uv = c

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)

    # Hybrid Relit Shader (`open-films`): 82% crisp lossless Nano Banana artwork + 18% real 3D normal-mapped Principled BSDF!
    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n, L = nt.nodes, nt.links.new

    out = n.new("ShaderNodeOutputMaterial")
    add_s = n.new("ShaderNodeAddShader")
    em = n.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 0.86

    bsdf = n.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.54
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.05
        bsdf.inputs["Coat Roughness"].default_value = 0.35

    tex_col = n.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(color_path), check_existing=True)
    img.pack()
    tex_col.image = img
    tex_col.extension = "EXTEND"
    tex_col.interpolation = "Cubic"

    # Modulate BSDF base color so dynamic 3D lights sculpt tactile stone highlights without wet-plastic glare
    hsv = n.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = 0.22
    L(tex_col.outputs["Color"], hsv.inputs["Color"])
    L(hsv.outputs["Color"], bsdf.inputs["Base Color"])

    if normal_path.exists():
        tex_nrm = n.new("ShaderNodeTexImage")
        nimg = bpy.data.images.load(str(normal_path), check_existing=True)
        nimg.colorspace_settings.name = "Non-Color"
        nimg.pack()
        tex_nrm.image = nimg
        tex_nrm.extension = "EXTEND"
        tex_nrm.interpolation = "Cubic"
        nmap = n.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 1.15
        L(tex_nrm.outputs["Color"], nmap.inputs["Color"])
        L(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    L(tex_col.outputs["Color"], em.inputs["Color"])
    L(em.outputs["Emission"], add_s.inputs[0])
    L(bsdf.outputs["BSDF"], add_s.inputs[1])
    L(add_s.outputs["Shader"], out.inputs["Surface"])

    obj.data.materials.append(mat)
    obj.visible_shadow = False
    return obj


def add_dynamic_light(sid: str, ox: float, cfg: dict, f0: int, f1: int, col):
    """Animated moving 3D light sweeping across the normal-mapped 2.5D relief (`open-films` relighting)."""
    ldata = bpy.data.lights.new(f"L_{sid}", type="POINT")
    ldata.color = cfg["col"]
    ldata.energy = float(cfg["e0"])
    ldata.shadow_soft_size = 0.55
    ldata.use_shadow = False  # MX250 speed: normal-mapped specular & diffuse relief needs zero shadow map overhead!
    lo = bpy.data.objects.new(f"Light_{sid}", ldata)
    col.objects.link(lo)

    p0 = Vector((ox + cfg["p0"][0], cfg["p0"][1], cfg["p0"][2]))
    p1 = Vector((ox + cfg["p1"][0], cfg["p1"][1], cfg["p1"][2]))
    e0, e1 = float(cfg["e0"]), float(cfg["e1"])
    span = max(1, f1 - f0)
    flick = bool(cfg.get("flicker"))
    pulse = bool(cfg.get("pulse"))

    for f in range(f0, f1 + 1, 4):
        t = (f - f0) / span
        lo.location = p0.lerp(p1, t)
        en = e0 + (e1 - e0) * t
        if flick:
            en *= 1.0 + 0.14 * math.sin(f * 0.65) + 0.08 * math.sin(f * 1.13)
        elif pulse:
            en *= 1.0 + 0.18 * math.sin(f * 0.24)
        ldata.energy = en
        lo.keyframe_insert("location", frame=f)
        ldata.keyframe_insert("energy", frame=f)
    return lo


def _glow_dot_mat(name: str, rgb, strength: float, max_alpha: float = 0.65):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    nt = m.node_tree
    nt.nodes.clear()
    n, L = nt.nodes, nt.links.new
    out = n.new("ShaderNodeOutputMaterial")
    tr = n.new("ShaderNodeBsdfTransparent")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    mix = n.new("ShaderNodeMixShader")
    tc = n.new("ShaderNodeTexCoord")
    sub = n.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    L(tc.outputs["UV"], sub.inputs[0])
    vl = n.new("ShaderNodeVectorMath"); vl.operation = "LENGTH"
    L(sub.outputs["Vector"], vl.inputs[0])
    mr = n.new("ShaderNodeMapRange"); mr.clamp = True; mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.02, 0.48
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = max_alpha, 0.0
    L(vl.outputs["Value"], mr.inputs["Value"])
    L(mr.outputs["Result"], mix.inputs["Fac"])
    L(tr.outputs["BSDF"], mix.inputs[1])
    L(em.outputs["Emission"], mix.inputs[2])
    L(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def _soft_cloud_mat(name: str, rgb, strength: float, max_alpha: float = 0.40, scale: float = 3.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    nt = m.node_tree
    nt.nodes.clear()
    n, L = nt.nodes, nt.links.new
    out = n.new("ShaderNodeOutputMaterial")
    tr = n.new("ShaderNodeBsdfTransparent")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    mix = n.new("ShaderNodeMixShader")
    tc = n.new("ShaderNodeTexCoord")
    sub = n.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    L(tc.outputs["UV"], sub.inputs[0])
    vl = n.new("ShaderNodeVectorMath"); vl.operation = "LENGTH"
    L(sub.outputs["Vector"], vl.inputs[0])
    rad = n.new("ShaderNodeMapRange"); rad.clamp = True; rad.interpolation_type = "SMOOTHSTEP"
    rad.inputs["From Min"].default_value, rad.inputs["From Max"].default_value = 0.05, 0.48
    rad.inputs["To Min"].default_value, rad.inputs["To Max"].default_value = 1.0, 0.0
    L(vl.outputs["Value"], rad.inputs["Value"])
    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 5.0; nz.inputs["Roughness"].default_value = 0.62
    L(tc.outputs["UV"], nz.inputs["Vector"])
    nr = n.new("ShaderNodeMapRange"); nr.clamp = True
    nr.inputs["From Min"].default_value, nr.inputs["From Max"].default_value = 0.32, 0.78
    L(nz.outputs["Fac"], nr.inputs["Value"])
    mul1 = n.new("ShaderNodeMath"); mul1.operation = "MULTIPLY"
    L(rad.outputs["Result"], mul1.inputs[0]); L(nr.outputs["Result"], mul1.inputs[1])
    mul2 = n.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; mul2.inputs[1].default_value = max_alpha
    L(mul1.outputs["Value"], mul2.inputs[0])
    L(mul2.outputs["Value"], mix.inputs["Fac"])
    L(tr.outputs["BSDF"], mix.inputs[1]); L(em.outputs["Emission"], mix.inputs[2])
    L(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def _card(name: str, loc, sx: float, sz: float, mat, col):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = name
    o.scale = (sx, sz, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    o.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.transform_apply(rotation=True)
    o.location = loc
    move_to(o, col)
    o.data.materials.append(mat)
    o.visible_shadow = False
    return o


def add_scene_fx(sid: str, fx_kind: str, ox: float, f0: int, f1: int, col) -> list:
    rng = random.Random(sum(ord(ch) for ch in sid) * 131 + 17)
    objs = []
    dur = max(1, f1 - f0)

    if fx_kind == "water_mist":
        mist_m = _soft_cloud_mat(f"Mist_{sid}", (0.96, 0.94, 0.88), 1.15, max_alpha=0.22, scale=4.2)
        for k in range(7):
            x0, y0, z0 = ox + rng.uniform(-0.75, 0.65), rng.uniform(-0.65, -0.25), rng.uniform(-0.35, 0.35)
            o = _card(f"FX_{sid}_mist{k}", (x0, y0, z0), rng.uniform(0.38, 0.72), rng.uniform(0.18, 0.34), mist_m, col)
            o.keyframe_insert("location", frame=f0)
            o.location = (x0 + rng.uniform(0.14, 0.32), y0, z0 + rng.uniform(0.05, 0.16))
            o.keyframe_insert("location", frame=f1)
            objs.append(o)

    elif fx_kind in ("sunbeam_dust", "lamp_motes"):
        col_rgb = (1.0, 0.90, 0.62) if fx_kind == "sunbeam_dust" else (1.0, 0.86, 0.56)
        mote_m = _glow_dot_mat(f"Mote_{sid}", col_rgb, 1.45, max_alpha=0.58)
        for k in range(30 if fx_kind == "sunbeam_dust" else 24):
            x0, y0, z0 = ox + rng.uniform(-0.65, 0.65), rng.uniform(-0.75, -0.15), rng.uniform(-0.45, 1.25)
            sz = rng.uniform(0.012, 0.032)
            o = _card(f"FX_{sid}_mote{k}", (x0, y0, z0), sz, sz, mote_m, col)
            o.keyframe_insert("location", frame=f0)
            dx = rng.uniform(-0.18, 0.18)
            dz = rng.uniform(-0.22, -0.05) if fx_kind == "sunbeam_dust" else rng.uniform(0.04, 0.18)
            o.location = (x0 + dx, y0, z0 + dz)
            o.keyframe_insert("location", frame=f1)
            objs.append(o)

    elif fx_kind == "lab_glow":
        cyan_m = _glow_dot_mat(f"LabCyan_{sid}", (0.35, 0.88, 1.0), 1.35, max_alpha=0.22)
        o = _card(f"FX_{sid}_aura", (ox - 0.34, -0.25, 0.44), 0.72, 0.72, cyan_m, col)
        for f in range(f0, f1 + 1, 12):
            s = 0.92 + 0.14 * math.sin((f - f0) * 0.12)
            o.scale = (s, s, s); o.keyframe_insert("scale", frame=f)
        objs.append(o)
        mote_m = _glow_dot_mat(f"LabMote_{sid}", (0.75, 0.92, 1.0), 1.3, max_alpha=0.45)
        for k in range(18):
            x0, y0, z0 = ox + rng.uniform(-0.65, 0.65), rng.uniform(-0.70, -0.20), rng.uniform(-0.25, 1.05)
            sz = rng.uniform(0.010, 0.024)
            m = _card(f"FX_{sid}_lm{k}", (x0, y0, z0), sz, sz, mote_m, col)
            m.keyframe_insert("location", frame=f0)
            m.location = (x0 + rng.uniform(-0.10, 0.12), y0, z0 + rng.uniform(0.04, 0.14))
            m.keyframe_insert("location", frame=f1)
            objs.append(m)

    elif fx_kind in ("hotmix_steam", "lime_heat"):
        steam_m = _soft_cloud_mat(f"Steam_{sid}", (1.0, 0.92, 0.78), 1.20, max_alpha=0.32 if fx_kind == "hotmix_steam" else 0.26, scale=3.6)
        n_puffs = 11 if fx_kind == "hotmix_steam" else 8
        for k in range(n_puffs):
            x0 = ox + (rng.uniform(-0.22, 0.36) if fx_kind == "hotmix_steam" else rng.uniform(-0.55, 0.55))
            y0 = rng.uniform(-0.62, -0.30)
            z0 = rng.uniform(-0.55, 0.05) if fx_kind == "hotmix_steam" else rng.uniform(0.15, 0.75)
            w0 = rng.uniform(0.28, 0.52)
            o = _card(f"FX_{sid}_steam{k}", (x0, y0, z0), w0, w0 * 1.15, steam_m, col)
            o.scale = (0.75, 0.75, 0.75); o.keyframe_insert("location", frame=f0); o.keyframe_insert("scale", frame=f0)
            o.location = (x0 + rng.uniform(0.14, 0.36), y0, z0 + rng.uniform(0.45, 0.85))
            o.scale = (1.42, 1.42, 1.42); o.keyframe_insert("location", frame=f1); o.keyframe_insert("scale", frame=f1)
            objs.append(o)
        if fx_kind == "lime_heat":
            ember_m = _glow_dot_mat(f"Ember_{sid}", (1.0, 0.76, 0.32), 1.65, max_alpha=0.55)
            for k in range(16):
                x0, y0, z0 = ox + rng.uniform(-0.52, 0.52), rng.uniform(-0.68, -0.42), rng.uniform(-0.35, 0.45)
                sz = rng.uniform(0.018, 0.042)
                e = _card(f"FX_{sid}_em{k}", (x0, y0, z0), sz, sz, ember_m, col)
                ph = rng.uniform(0, 6.28)
                for f in range(f0, f1 + 1, 8):
                    s = 0.55 + 0.55 * math.sin((f - f0) * 0.18 + ph)
                    e.scale = (s, s, s); e.keyframe_insert("scale", frame=f)
                objs.append(e)

    elif fx_kind == "rain_crystals":
        drop_m = _glow_dot_mat(f"RainDrop_{sid}", (0.55, 0.92, 1.0), 1.55, max_alpha=0.72)
        for k in range(22):
            x0, y0, z0 = ox + rng.uniform(-0.16, 0.16), rng.uniform(-0.65, -0.35), rng.uniform(0.35, 1.35)
            o = _card(f"FX_{sid}_rain{k}", (x0, y0, z0), 0.014, rng.uniform(0.055, 0.11), drop_m, col)
            o.keyframe_insert("location", frame=f0)
            o.location = (x0 + rng.uniform(-0.04, 0.04), y0, z0 - rng.uniform(0.95, 1.55))
            o.keyframe_insert("location", frame=f1)
            objs.append(o)
        cryst_m = _glow_dot_mat(f"Cryst_{sid}", (1.0, 0.94, 0.72), 1.85, max_alpha=0.75)
        for k in range(24):
            x0, y0, z0 = ox + rng.uniform(-0.28, 0.28), rng.uniform(-0.72, -0.42), rng.uniform(-0.45, 0.35)
            sz = rng.uniform(0.022, 0.055)
            o = _card(f"FX_{sid}_cr{k}", (x0, y0, z0), sz, sz, cryst_m, col)
            phase = rng.uniform(0.0, 6.28)
            for f in range(f0, f1 + 1, 10):
                t = (f - f0) / dur
                grow = 0.25 + 1.15 * min(1.0, t * 1.35) * (0.65 + 0.35 * math.sin((f - f0) * 0.16 + phase))
                o.scale = (grow, grow, grow); o.keyframe_insert("scale", frame=f)
            objs.append(o)

    elif fx_kind == "calcite_sheen":
        sheen_m = _glow_dot_mat(f"Sheen_{sid}", (1.0, 0.97, 0.85), 1.75, max_alpha=0.52)
        for k in range(6):
            x0, y0, z0 = ox + 0.34 + rng.uniform(-0.07, 0.07), -0.68, -0.35 + k * 0.14
            o = _card(f"FX_{sid}_sh{k}", (x0, y0, z0), 0.045, 0.045, sheen_m, col)
            phase = k * 0.9
            for f in range(f0, f1 + 1, 8):
                s = 0.3 + 0.95 * max(0.0, math.sin((f - f0) * 0.14 - phase))
                o.scale = (s, s, s); o.keyframe_insert("scale", frame=f)
            objs.append(o)

    elif fx_kind == "underwater_crystals":
        # Rising sparkling silver-turquoise ocean bubbles + pulsing interlocking crystal glints
        bub_m = _glow_dot_mat(f"Bubble_{sid}", (0.72, 0.96, 1.0), 1.55, max_alpha=0.68)
        for k in range(26):
            x0, y0, z0 = ox + rng.uniform(-0.42, 0.42), rng.uniform(-0.68, -0.32), rng.uniform(-0.40, 0.55)
            sz = rng.uniform(0.012, 0.032)
            o = _card(f"FX_{sid}_bub{k}", (x0, y0, z0), sz, sz, bub_m, col)
            o.keyframe_insert("location", frame=f0)
            o.location = (x0 + rng.uniform(-0.10, 0.10), y0, z0 + rng.uniform(0.55, 1.15))
            o.keyframe_insert("location", frame=f1)
            objs.append(o)
        cryst_m = _glow_dot_mat(f"SeaCryst_{sid}", (1.0, 0.95, 0.78), 1.85, max_alpha=0.72)
        for k in range(22):
            x0, y0, z0 = ox + rng.uniform(-0.46, 0.46), rng.uniform(-0.72, -0.40), rng.uniform(-0.35, 0.25)
            sz = rng.uniform(0.020, 0.050)
            o = _card(f"FX_{sid}_sc{k}", (x0, y0, z0), sz, sz, cryst_m, col)
            ph = rng.uniform(0, 6.28)
            for f in range(f0, f1 + 1, 10):
                t = (f - f0) / dur
                s = (0.3 + 0.95 * min(1.0, t * 1.4)) * (0.65 + 0.35 * math.sin((f - f0) * 0.14 + ph))
                o.scale = (s, s, s); o.keyframe_insert("scale", frame=f)
            objs.append(o)

    elif fx_kind == "harbor_crystals":
        cryst_m = _glow_dot_mat(f"HarbCryst_{sid}", (1.0, 0.93, 0.70), 1.80, max_alpha=0.68)
        for k in range(20):
            x0, y0, z0 = ox + rng.uniform(-0.25, 0.72), rng.uniform(-0.68, -0.38), rng.uniform(-0.46, -0.14)
            sz = rng.uniform(0.018, 0.044)
            o = _card(f"FX_{sid}_hc{k}", (x0, y0, z0), sz, sz, cryst_m, col)
            phase = rng.uniform(0.0, 6.28)
            for f in range(f0, f1 + 1, 10):
                s = 0.35 + 0.85 * (0.5 + 0.5 * math.sin((f - f0) * 0.12 + phase))
                o.scale = (s, s, s); o.keyframe_insert("scale", frame=f)
            objs.append(o)
        mist_m = _soft_cloud_mat(f"HarbMist_{sid}", (0.98, 0.92, 0.82), 1.10, max_alpha=0.18, scale=4.0)
        for k in range(5):
            x0, y0, z0 = ox + rng.uniform(-0.65, 0.55), rng.uniform(-0.60, -0.30), rng.uniform(-0.45, 0.15)
            o = _card(f"FX_{sid}_hm{k}", (x0, y0, z0), 0.58, 0.25, mist_m, col)
            o.keyframe_insert("location", frame=f0)
            o.location = (x0 - rng.uniform(0.16, 0.30), y0, z0 + rng.uniform(0.04, 0.12))
            o.keyframe_insert("location", frame=f1)
            objs.append(o)

    return objs


def look_rot(loc: Vector, aim: Vector):
    return (aim - loc).to_track_quat("-Z", "Y").to_euler("XYZ")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    args = ap.parse_args(argv_after_dashes())
    ep = Path(args.episode).resolve()
    voice_json = json.loads((ep / "captions" / "voice.json").read_text(encoding="utf-8"))
    total_frames = int(voice_json["total_frames"])
    duration_s = float(voice_json["duration"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45
    scene.eevee.taa_render_samples = 8
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.015, 0.018, 0.025, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    scene.world = world
    scene.frame_start, scene.frame_end = 1, total_frames

    shots_col = link_collection("PARALLAX_SHOTS")
    cams_col = link_collection("CAMERAS")
    callouts_col = link_collection("CALLOUTS")

    shots_meta = []
    all_shot_objs: dict[str, list] = {}

    for idx, b in enumerate(BEATS_EP05):
        sid = b["id"]
        ox = idx * SET_STEP
        f0 = int(b["start_frame"]) + 1
        f1 = int(b["end_frame"])

        col = link_collection(f"SHOT_{sid}", shots_col)
        kf_path = ep / b["keyframe"]
        dep_path = ep / "keyframes" / "depth" / kf_path.name
        nrm_path = ep / "keyframes" / "normal" / kf_path.name
        relief_obj = build_relit_relief_mesh(f"Relief_{sid}", ox, kf_path, dep_path, nrm_path, b["relief"], col)
        light_obj = add_dynamic_light(sid, ox, b["light"], f0, f1, col)
        fx_objs = add_scene_fx(sid, b["fx"], ox, f0, f1, col)
        all_shot_objs[sid] = [relief_obj, light_obj] + fx_objs

        loc0 = Vector((ox + b["loc0"][0], b["loc0"][1], b["loc0"][2]))
        loc1 = Vector((ox + b["loc1"][0], b["loc1"][1], b["loc1"][2]))
        aim0 = Vector((ox + b["aim0"][0], b["aim0"][1], b["aim0"][2]))
        aim1 = Vector((ox + b["aim1"][0], b["aim1"][1], b["aim1"][2]))

        bpy.ops.object.camera_add(location=loc0)
        cam = bpy.context.active_object
        cam.name = f"CAM_{sid}"
        move_to(cam, cams_col)
        cam.data.clip_start = 0.05
        cam.data.clip_end = 100.0

        span = max(1, f1 - f0)
        for f in range(f0, f1 + 1):
            t = (f - f0) / span
            # 35% Ricks-40 ease + 65% continuous linear drift -> brisk kinetic parallax & zero near-duplicate tails!
            e = 0.35 * ease_ricks_40(t) + 0.65 * t
            lt = loc0.lerp(loc1, e)
            at = aim0.lerp(aim1, e)
            cam.location = lt
            cam.rotation_euler = look_rot(lt, at)
            cam.data.lens = b["lens0"] + (b["lens1"] - b["lens0"]) * e
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_euler", frame=f)
            cam.data.keyframe_insert("lens", frame=f)

        mk = scene.timeline_markers.new(f"S{sid}", frame=f0)
        mk.camera = cam

        co = b.get("callout")
        if co:
            f_on = f0 + int(co["at"])
            f_off = f1 + 1
            f_ref = min(f1, f_on + 20)
            make_callout(
                scene, cam, callouts_col,
                f"Callout_{sid}_0", co["text"], None,
                f_on, f_off, 1, f_ref=f_ref, uv=co["uv"], depth_ref=3.6,
            )

        shots_meta.append({
            "id": sid,
            "words": b["words"],
            "set": f"parallax_{sid}",
            "camera": f"MS relit parallax ({b['fx']})",
            "character": "",
            "acting": "",
            "prop": "",
            "sound": "",
            "start_frame": int(b["start_frame"]),
            "end_frame": int(b["end_frame"]),
            "duration_frames": int(b["end_frame"]) - int(b["start_frame"]),
            "seconds": round((int(b["end_frame"]) - int(b["start_frame"])) / 30.0, 2),
        })

    for s in shots_meta:
        f_cut = s["start_frame"] + 1
        for sid, objs in all_shot_objs.items():
            set_hidden(objs, f_cut, sid != s["id"])

    shots_payload = {
        "fps": 30,
        "total_frames": total_frames,
        "duration": duration_s,
        "step_hint": {"twos": [], "ones": [s["id"] for s in shots_meta]},
        "shots": shots_meta,
    }
    (ep / "shots.json").write_text(json.dumps(shots_payload, indent=2), encoding="utf-8")

    out_blend = ep / "out" / "episode.blend"
    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), compress=True)
    print(f"PARALLAX_V2_SCENE_OK {out_blend} ({len(shots_meta)} beats, {total_frames} frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
