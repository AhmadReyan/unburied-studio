"""ep05 v3 parallax scene: fixes from the multi-critic review of v2 (build_parallax_scene.py stays as the v2 build).

  blender -b --python studio/scripts/build_parallax_v3_ep05.py -- --episode studio/episodes/ep05-roman-concrete-agy

What changed against v2
- 10 shots instead of 12: 01a+01b and 02a+02b were two framings of one still (jump cuts); each is now one take.
- Every shot is a chain of 2-5 camera targets that land on narration words (frames from captions/voice.json),
  with an orbit offset so near and far layers separate (v2 measured 7-26 px of parallax per shot).
- Stills change over time: shader mixes image states through reveal maps keyed to the spoken word
  (06: crystals grow on "grows", the crack seals on "sealing"; 08b: the crack in the Roman tower whitens shut).
- Water moves inside the image (masked, animated UV warp): sea in 01/08b, streams in 06, seawater in 08a.
- Shot 04 no longer shows the cartoon scientist: it is a microscope view of the lime lumps, which light up on "secret".
- The ending returns to the opening seawall (kf01) instead of a new harbour.
- Callouts are parented to the camera (fixed on screen), land on their word, and the generic dust is gone from 03/04.
- Light energy ramps are capped at +15% per shot (v2 sawtoothed in brightness at every cut).

Derived stills and masks come from episodes/ep05-roman-concrete-agy/prep_v3_stills.py (keyframes/v3/).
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
sys.path.insert(0, str(SCRIPTS))
from build_parallax_scene import (  # noqa: E402
    HALF_H, HALF_W, REF_D, SET_STEP, _card, _glow_dot_mat, add_scene_fx, argv_after_dashes, load_depth_grid, look_rot,
)
from build_scene import interp, link_collection, make_callout, move_to, set_hidden  # noqa: E402
from camera_ease import ease_ricks_40  # noqa: E402

GRID_X, GRID_Y = 180, 320
D0 = 4.8


def wp(f, u, v, lens, ox=0.0, oz=0.0, d=D0):
    return {"f": f, "u": u, "v": v, "lens": lens, "ox": ox, "oz": oz, "d": d}


# u, v = image coordinates of the aim point (0..1, v from the TOP of the still). ox/oz = camera offset from the aim (m).
SHOTS = [
    {
        "id": "01", "start_frame": 0, "end_frame": 204, "words": "Modern concrete crumbles",
        "keyframe": "keyframes/kf01_seawall_hook.png", "relief": 1.75,
        "flow": {"mask": "keyframes/v3/kf01_flow.png", "amp": 0.0075, "scale": 9.0, "vel": (0.10, -0.22, 0.30)},
        "cam": [wp(1, 0.50, 0.47, 54, -0.34, 0.10), wp(50, 0.33, 0.50, 66, -0.12, 0.06),      # wide: both -> the rubble on "decades"
                wp(102, 0.64, 0.41, 72, 0.22, 0.04),                                            # travel to the Roman wall ("Roman" f87)
                wp(204, 0.58, 0.43, 62, 0.42, 0.14)],                                           # ease back over "2,000 years of ocean waves"
        "fx": "water_mist",
        "light": {"col": (1.0, 0.75, 0.44), "e0": 110, "e1": 126, "p0": (-0.8, -1.8, 0.9), "p1": (0.8, -1.7, 0.8)},
        "callouts": [{"text": "MODERN // DECADES", "on": 1, "off": 44, "uv": (0.30, 0.60), "ref": 12},
                     {"text": "ROMAN // 2,000 YEARS", "on": 1, "off": 44, "uv": (0.66, 0.80), "ref": 12}],
    },
    {
        "id": "02", "start_frame": 204, "end_frame": 454, "words": "Rome's Pantheon still",
        "keyframe": "keyframes/kf02_pantheon_dome.png", "relief": 1.85,
        "cam": [wp(205, 0.50, 0.62, 58, -0.28, -0.30), wp(303, 0.50, 0.44, 60, -0.10, 0.02),   # columns, rising on "concrete dome"
                wp(353, 0.50, 0.32, 66, 0.04, 0.26),                                            # the dome on "forty-three"
                wp(404, 0.50, 0.30, 76, 0.14, 0.36), wp(454, 0.50, 0.30, 82, 0.24, 0.42)],      # into the oculus on "zero steel"
        "fx": "sunbeam_dust",
        "light": {"col": (1.0, 0.88, 0.58), "e0": 150, "e1": 172, "p0": (-0.6, -1.7, 1.5), "p1": (0.5, -1.7, 1.2)},
        "callouts": [{"text": "43 METERS // ZERO STEEL", "on": 404, "off": 455, "uv": (0.50, 0.56), "ref": 430}],
    },
    {
        "id": "03", "start_frame": 454, "end_frame": 632, "words": "For decades scientists",
        "keyframe": "keyframes/kf03_lime_clasts.png", "relief": 1.60,
        "cam": [wp(455, 0.50, 0.42, 55, -0.32, 0.26), wp(511, 0.50, 0.50, 68, -0.10, 0.14),    # desk -> the block on "tiny"
                wp(546, 0.48, 0.52, 82, 0.06, 0.08),                                            # the lumps ("lumps" f530)
                wp(632, 0.50, 0.53, 86, 0.26, 0.04)],
        "fx": None,
        "light": {"col": (1.0, 0.78, 0.44), "e0": 140, "e1": 158, "p0": (0.6, -1.6, 1.2), "p1": (0.2, -1.5, 0.8), "flicker": True},
        "callouts": [{"text": "WHITE LUMPS // \"SLOPPY MIXING\"", "on": 530, "off": 633, "uv": (0.50, 0.83), "ref": 560}],
    },
    {
        "id": "04", "start_frame": 632, "end_frame": 759, "words": "In 2023 MIT",
        "keyframe": "keyframes/v3/kf04b_scope.png", "relief": 0.9,
        "depth": "keyframes/v3/depth/kf04b_scope.png", "normal": "keyframes/v3/normal/kf04b_scope.png",
        "glow": {"mask": "keyframes/v3/kf04b_glow.png", "col": (1.0, 0.86, 0.52), "keys": [(633, 0.08), (742, 0.12), (756, 0.70), (759, 0.64)]},
        "iris": {"lens": 88.0, "cy": 0.0, "r": 0.47},
        "cam": [wp(633, 0.45, 0.27, 88, -0.24, 0.10, 4.9), wp(690, 0.50, 0.26, 88, 0.0, 0.04, 4.6),
                wp(759, 0.53, 0.25, 88, 0.20, -0.04, 4.3)],
        "fx": None,
        "light": {"col": (0.50, 0.90, 1.0), "e0": 120, "e1": 136, "p0": (-0.7, -1.5, 0.7), "p1": (0.1, -1.6, 0.6), "pulse": True},
        "callouts": [{"text": "MIT, 2023 // SCIENCE ADVANCES", "on": 681, "off": 760, "uv": (0.50, 0.85), "ref": 700, "depth": 0.8}],
    },
    {
        "id": "05a", "start_frame": 759, "end_frame": 962, "words": "Instead of wet",
        "keyframe": "keyframes/kf05_roman_hotmix.png", "relief": 1.80,
        "cam": [wp(760, 0.50, 0.36, 56, -0.36, 0.22), wp(847, 0.43, 0.47, 70, -0.06, 0.10),    # harbour -> the builders on "hot-mixed"
                wp(908, 0.41, 0.50, 80, 0.14, 0.02),                                            # the trough ("quicklime" f877)
                wp(962, 0.43, 0.50, 84, 0.30, -0.06)],
        "fx": "hotmix_steam",
        "light": {"col": (1.0, 0.68, 0.34), "e0": 150, "e1": 170, "p0": (-0.2, -1.6, 0.2), "p1": (0.4, -1.5, 0.6), "flicker": True},
        "callouts": [{"text": "HOT-MIXING // QUICKLIME + VOLCANIC ASH", "on": 847, "off": 963, "uv": (0.50, 0.83), "ref": 880}],
    },
    {
        "id": "05b", "start_frame": 962, "end_frame": 1062, "words": "trapping reactive lime",
        "keyframe": "keyframes/kf05b_lime_pockets.png", "relief": 1.60,
        "cam": [wp(963, 0.50, 0.50, 58, 0.26, 0.16), wp(1003, 0.52, 0.47, 68, 0.04, 0.06),     # "pockets" f1003
                wp(1062, 0.55, 0.46, 78, -0.22, -0.02)],
        "fx": "lime_heat",
        "light": {"col": (1.0, 0.62, 0.22), "e0": 150, "e1": 172, "p0": (-0.4, -1.5, 0.1), "p1": (0.4, -1.4, 0.3), "flicker": True},
        "callouts": [],
    },
    {
        "id": "06", "start_frame": 1062, "end_frame": 1283, "words": "When cracks open",
        "keyframe": "keyframes/v3/kf06_A.png", "relief": 1.50,
        "depth": "keyframes/depth/kf06_crack_healing.png", "normal": "keyframes/normal/kf06_crack_healing.png",
        "states": [{"image": "keyframes/kf06_crack_healing.png", "order": "keyframes/v3/kf06_grow.png", "f0": 1180, "f1": 1236, "soft": 0.16},
                   {"image": "keyframes/v3/kf06_C.png", "order": "keyframes/v3/kf06_seal.png", "f0": 1238, "f1": 1272, "soft": 0.14}],
        "flow": {"mask": "keyframes/v3/kf06_flow.png", "amp": 0.011, "scale": 15.0, "vel": (0.0, 0.85, 0.35)},
        "cam": [wp(1063, 0.50, 0.44, 58, 0.26, 0.34), wp(1119, 0.50, 0.38, 70, 0.08, 0.22),    # water runs into the crack ("pours" f1119)
                wp(1163, 0.50, 0.38, 86, -0.10, 0.10),                                          # the lime ball on "dissolves"
                wp(1218, 0.50, 0.50, 76, 0.0, -0.05),                                           # down to the crystals ("crystals" f1208)
                wp(1262, 0.49, 0.63, 72, 0.12, -0.20),                                          # the crack below on "wall shut"
                wp(1283, 0.49, 0.62, 67, 0.20, -0.26)],
        "fx": "heal_glints",
        "light": {"col": (1.0, 0.90, 0.58), "e0": 110, "e1": 126, "p0": (0.0, -1.5, 0.6), "p1": (0.0, -1.3, -0.1)},
        "callouts": [],
    },
    {
        "id": "07", "start_frame": 1283, "end_frame": 1396, "words": "In lab tests",
        "keyframe": "keyframes/kf07_lab_two_weeks.png", "relief": 1.60,
        "cam": [wp(1284, 0.36, 0.46, 70, -0.22, 0.10), wp(1330, 0.64, 0.46, 74, 0.10, 0.06),   # cracked core -> healed core on "healed"
                wp(1365, 0.50, 0.46, 58, 0.26, 0.16),                                           # both on "two weeks"
                wp(1396, 0.50, 0.46, 62, 0.36, 0.22)],
        "fx": "calcite_sheen",
        "light": {"col": (1.0, 0.94, 0.78), "e0": 140, "e1": 160, "p0": (-0.6, -1.6, 0.8), "p1": (0.5, -1.4, 0.4)},
        "callouts": [{"text": "2 WEEKS // CRACKS SELF-HEALED", "on": 1365, "off": 1397, "uv": (0.50, 0.83), "ref": 1380}],
    },
    {
        "id": "08a", "start_frame": 1396, "end_frame": 1594, "words": "In Roman harbors",
        "keyframe": "keyframes/kf08a_seawater_crystals.png", "relief": 1.70,
        "flow": {"mask": "keyframes/v3/kf08a_flow.png", "amp": 0.006, "scale": 5.5, "vel": (0.05, 0.06, 0.28)},
        "cam": [wp(1397, 0.50, 0.30, 56, -0.32, 0.36), wp(1478, 0.50, 0.50, 70, 0.0, 0.10),    # sunlit seabed -> the pocket on "interlocking"
                wp(1541, 0.50, 0.56, 80, 0.20, -0.04),                                          # the crystal bed on "concrete stronger"
                wp(1594, 0.52, 0.57, 84, 0.30, -0.10)],
        "fx": "underwater_crystals",
        "light": {"col": (0.55, 0.92, 1.0), "e0": 140, "e1": 160, "p0": (-0.4, -1.6, 1.3), "p1": (0.3, -1.4, 0.2), "pulse": True},
        "callouts": [{"text": "STRONGER OVER TIME // UTAH-LED STUDY, 2017", "on": 1556, "off": 1595, "uv": (0.50, 0.83), "ref": 1575}],
    },
    {
        "id": "08b", "start_frame": 1594, "end_frame": 1751, "words": "We thought Rome",
        "keyframe": "keyframes/v3/kf01_A.png", "relief": 1.75,
        "depth": "keyframes/depth/kf01_seawall_hook.png", "normal": "keyframes/normal/kf01_seawall_hook.png",
        "states": [{"image": "keyframes/v3/kf01_C.png", "order": "keyframes/v3/kf01_seal.png", "f0": 1700, "f1": 1740, "soft": 0.18}],
        "flow": {"mask": "keyframes/v3/kf01_flow.png", "amp": 0.0075, "scale": 9.0, "vel": (0.10, -0.22, 0.30)},
        "cam": [wp(1595, 0.50, 0.46, 56, 0.34, 0.12), wp(1670, 0.69, 0.42, 118, 0.06, 0.05),    # the opening view -> the cracked Roman wall
                wp(1751, 0.69, 0.42, 136, -0.14, 0.0)],                                          # push in while it seals on "heals itself"
        "fx": None,
        "light": {"col": (1.0, 0.82, 0.48), "e0": 126, "e1": 144, "p0": (0.7, -1.8, 1.0), "p1": (-0.5, -1.7, 0.8)},
        "callouts": [],
    },
]


# ----------------------------------------------------------------------------- camera
def camera_track(cam_wps: list[dict], f0: int, f1: int) -> dict[int, dict]:
    """Per-frame camera params. Each leg is 50% Ricks-40 ease + 50% linear (never a zero-speed frame), then the whole
    track is smoothed with a 9-frame box so the direction change at a landing is a curve, not a corner."""
    keys = ("u", "v", "lens", "ox", "oz", "d")
    pad = 6
    frames = list(range(f0 - pad, f1 + pad + 1))
    raw = {k: [] for k in keys}
    for f in frames:
        i = 0
        while i < len(cam_wps) - 2 and f > cam_wps[i + 1]["f"]:
            i += 1
        a, b = cam_wps[i], cam_wps[i + 1]
        t = (f - a["f"]) / max(1, b["f"] - a["f"])
        if 0.0 <= t <= 1.0:
            e = 0.5 * ease_ricks_40(t) + 0.5 * t
        else:
            e = 0.5 * (0.0 if t < 0 else 1.0) + 0.5 * t      # carry the linear half past the ends
        for k in keys:
            raw[k].append(a[k] + (b[k] - a[k]) * e)
    out = {}
    half = 4
    for idx, f in enumerate(frames):
        if f < f0 or f > f1:
            continue
        lo, hi = max(0, idx - half), min(len(frames), idx + half + 1)
        p = {k: sum(raw[k][lo:hi]) / (hi - lo) for k in keys}
        # keep the frame inside the still (the mesh edge would show otherwise)
        hv = 0.5 * (p["d"] / REF_D) * (50.0 / p["lens"])
        m = hv + 0.012
        p["u"] = min(max(p["u"], m), 1.0 - m) if m < 0.5 else 0.5
        p["v"] = min(max(p["v"], m), 1.0 - m) if m < 0.5 else 0.5
        out[f] = p
    return out


def world_of(ox: float, u: float, v: float) -> Vector:
    return Vector((ox + (u - 0.5) * 2.0 * HALF_W, 0.0, (0.5 - v) * 2.0 * HALF_H))


# ----------------------------------------------------------------------------- relief mesh + material
def tex(nt, path: Path, non_color: bool = False):
    node = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    img.pack()
    node.image = img
    node.extension = "EXTEND"
    node.interpolation = "Cubic"
    return node


_DEPTH_RAW: dict = {}


def depth_raw_at(path: Path, u: float, v_top: float) -> float:
    """Depth value at a picture point exactly as the Non-Color texture node returns it (0..1)."""
    key = str(path)
    if key not in _DEPTH_RAW:
        img = bpy.data.images.load(key, check_existing=False)
        img.colorspace_settings.name = "Non-Color"
        w, h = img.size[0], img.size[1]
        _DEPTH_RAW[key] = (w, h, list(img.pixels)[0::4])
        bpy.data.images.remove(img)
    w, h, px = _DEPTH_RAW[key]
    x = min(w - 1, max(0, int(u * w)))
    y = min(h - 1, max(0, int((1.0 - v_top) * h)))
    return float(px[y * w + x])


def key_value(node, frames_values) -> None:
    for f, val in frames_values:
        node.outputs[0].default_value = val
        node.outputs[0].keyframe_insert("default_value", frame=f)


def build_relief(name: str, ox: float, ep: Path, shot: dict, f0: int, f1: int, col):
    color_path = ep / shot["keyframe"]
    depth_path = ep / shot.get("depth", f"keyframes/depth/{color_path.name}")
    normal_path = ep / shot.get("normal", f"keyframes/normal/{color_path.name}")
    relief = float(shot["relief"])
    dep = load_depth_grid(depth_path, GRID_X, GRID_Y)

    bm = bmesh.new()
    verts = []
    for j in range(GRID_Y + 1):
        v = j / GRID_Y
        nz = (v - 0.5) * 2.0
        row = []
        for i in range(GRID_X + 1):
            u = i / GRID_X
            nxn = (u - 0.5) * 2.0
            dist = REF_D + (0.5 - dep[j][i]) * relief
            s = dist / REF_D
            row.append(bm.verts.new((ox + nxn * HALF_W * s, -REF_D + dist, nz * HALF_H * s)))
        verts.append(row)
    uv_layer = bm.loops.layers.uv.verify()
    for j in range(GRID_Y):
        for i in range(GRID_X):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            f.smooth = True
            uvs = ((i / GRID_X, j / GRID_Y), ((i + 1) / GRID_X, j / GRID_Y), ((i + 1) / GRID_X, (j + 1) / GRID_Y), (i / GRID_X, (j + 1) / GRID_Y))
            for lp, c in zip(f.loops, uvs):
                lp[uv_layer].uv = c
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)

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

    tc = n.new("ShaderNodeTexCoord")
    vec_out = tc.outputs["UV"]
    interp("LINEAR")
    flow = shot.get("flow")
    if flow:
        # water moves inside the still: UV is pushed around by drifting 3D noise, only where the mask is white
        mp = n.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (flow["scale"], flow["scale"] * 16.0 / 9.0, 1.0)
        secs = (f1 - f0) / 30.0
        vx, vy, vz = flow["vel"]
        mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f0)
        mp.inputs["Location"].default_value = (vx * secs * flow["scale"], vy * secs * flow["scale"], vz * secs * 3.0)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f1)
        L(tc.outputs["UV"], mp.inputs["Vector"])
        nz_ = n.new("ShaderNodeTexNoise")
        nz_.inputs["Scale"].default_value = 1.0
        nz_.inputs["Detail"].default_value = 2.0
        nz_.inputs["Roughness"].default_value = 0.5
        L(mp.outputs["Vector"], nz_.inputs["Vector"])
        cen = n.new("ShaderNodeVectorMath"); cen.operation = "SUBTRACT"; cen.inputs[1].default_value = (0.5, 0.5, 0.5)
        L(nz_.outputs["Color"], cen.inputs[0])
        fm = tex(nt, ep / flow["mask"], non_color=True)
        amp = n.new("ShaderNodeMath"); amp.operation = "MULTIPLY"; amp.inputs[1].default_value = flow["amp"] * 2.0
        L(fm.outputs["Color"], amp.inputs[0])
        scl = n.new("ShaderNodeVectorMath"); scl.operation = "SCALE"
        L(cen.outputs["Vector"], scl.inputs[0]); L(amp.outputs["Value"], scl.inputs["Scale"])
        flat = n.new("ShaderNodeVectorMath"); flat.operation = "MULTIPLY"; flat.inputs[1].default_value = (1.0, 9.0 / 16.0, 0.0)
        L(scl.outputs["Vector"], flat.inputs[0])
        addv = n.new("ShaderNodeVectorMath"); addv.operation = "ADD"
        L(tc.outputs["UV"], addv.inputs[0]); L(flat.outputs["Vector"], addv.inputs[1])
        vec_out = addv.outputs["Vector"]

    # local motion inside the still (cel-shorts): each warp moves the picture inside one soft ellipse (see cel_warp.py)
    for k, w in enumerate(shot.get("warps", [])):
        from cel_warp import warp_value
        cu, cv = float(w["center"][0]), 1.0 - float(w["center"][1])
        ru, rv = max(1e-3, float(w["radius"][0])), max(1e-3, float(w["radius"][1]))
        dsub = n.new("ShaderNodeVectorMath"); dsub.operation = "SUBTRACT"; dsub.inputs[1].default_value = (cu, cv, 0.0)
        L(tc.outputs["UV"], dsub.inputs[0])
        dmul = n.new("ShaderNodeVectorMath"); dmul.operation = "MULTIPLY"; dmul.inputs[1].default_value = (1.0 / ru, 1.0 / rv, 0.0)
        L(dsub.outputs["Vector"], dmul.inputs[0])
        dlen = n.new("ShaderNodeVectorMath"); dlen.operation = "LENGTH"
        L(dmul.outputs["Vector"], dlen.inputs[0])
        mask = n.new("ShaderNodeMapRange"); mask.clamp = True; mask.interpolation_type = "SMOOTHSTEP"
        mask.inputs["From Min"].default_value, mask.inputs["From Max"].default_value = float(w.get("inner", 0.5)), 1.0
        mask.inputs["To Min"].default_value, mask.inputs["To Max"].default_value = 1.0, 0.0
        L(dlen.outputs["Value"], mask.inputs["Value"])
        kind = w["kind"]
        val = n.new("ShaderNodeValue"); val.label = f"warp_{k}_{kind}"
        if kind != "wobble":
            key_value(val, [(f, warp_value(w, f, f0)) for f in range(f0 - 1, f1 + 2)])
        if kind in ("rotate", "scale"):
            pu, pv = float(w["pivot"][0]), 1.0 - float(w["pivot"][1])
            q = n.new("ShaderNodeVectorMath"); q.operation = "SUBTRACT"; q.inputs[1].default_value = (pu, pv, 0.0)
            L(vec_out, q.inputs[0])
        if kind == "rotate":
            qpx = n.new("ShaderNodeVectorMath"); qpx.operation = "MULTIPLY"; qpx.inputs[1].default_value = (1080.0, 1920.0, 0.0)
            L(q.outputs["Vector"], qpx.inputs[0])
            rad = n.new("ShaderNodeMath"); rad.operation = "MULTIPLY"; rad.inputs[1].default_value = math.pi / 180.0
            L(val.outputs[0], rad.inputs[0])
            rot = n.new("ShaderNodeVectorRotate"); rot.rotation_type = "Z_AXIS"
            rot.inputs["Center"].default_value = (0.0, 0.0, 0.0)
            L(qpx.outputs["Vector"], rot.inputs["Vector"]); L(rad.outputs["Value"], rot.inputs["Angle"])
            dq = n.new("ShaderNodeVectorMath"); dq.operation = "SUBTRACT"
            L(rot.outputs["Vector"], dq.inputs[0]); L(qpx.outputs["Vector"], dq.inputs[1])
            off = n.new("ShaderNodeVectorMath"); off.operation = "MULTIPLY"; off.inputs[1].default_value = (1.0 / 1080.0, 1.0 / 1920.0, 0.0)
            L(dq.outputs["Vector"], off.inputs[0])
            off_out = off.outputs["Vector"]
        elif kind == "scale":
            neg = n.new("ShaderNodeMath"); neg.operation = "MULTIPLY"; neg.inputs[1].default_value = -1.0
            L(val.outputs[0], neg.inputs[0])
            off = n.new("ShaderNodeVectorMath"); off.operation = "SCALE"
            L(q.outputs["Vector"], off.inputs[0]); L(neg.outputs["Value"], off.inputs["Scale"])
            off_out = off.outputs["Vector"]
        elif kind == "shift":
            dx, dy = float(w["dir"][0]), float(w["dir"][1])
            off = n.new("ShaderNodeVectorMath"); off.operation = "SCALE"
            off.inputs[0].default_value = (-dx / 1080.0, dy / 1920.0, 0.0)      # picture moves by +dir, so sample at -dir (v is up here)
            L(val.outputs[0], off.inputs["Scale"])
            off_out = off.outputs["Vector"]
        else:                                                                   # wobble: drifting noise
            sc = float(w.get("scale", 6.0)); sp = float(w.get("speed", 0.4))
            mp = n.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (sc, sc * 16.0 / 9.0, 1.0)
            secs = (f1 - f0) / 30.0
            mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            mp.inputs["Location"].keyframe_insert("default_value", frame=f0)
            mp.inputs["Location"].default_value = (0.3 * sp * secs * sc, -sp * secs * sc, sp * secs * 2.0)
            mp.inputs["Location"].keyframe_insert("default_value", frame=f1)
            L(tc.outputs["UV"], mp.inputs["Vector"])
            nz_ = n.new("ShaderNodeTexNoise"); nz_.inputs["Scale"].default_value = 1.0; nz_.inputs["Detail"].default_value = 1.5
            L(mp.outputs["Vector"], nz_.inputs["Vector"])
            cen = n.new("ShaderNodeVectorMath"); cen.operation = "SUBTRACT"; cen.inputs[1].default_value = (0.5, 0.5, 0.5)
            L(nz_.outputs["Color"], cen.inputs[0])
            a = 2.0 * float(w.get("amp", 8.0))
            off = n.new("ShaderNodeVectorMath"); off.operation = "MULTIPLY"; off.inputs[1].default_value = (a / 1080.0, a / 1920.0, 0.0)
            L(cen.outputs["Vector"], off.inputs[0])
            off_out = off.outputs["Vector"]
        offm = n.new("ShaderNodeVectorMath"); offm.operation = "SCALE"
        L(off_out, offm.inputs[0]); L(mask.outputs["Result"], offm.inputs["Scale"])
        off_fin = offm.outputs["Vector"]
        if w.get("fg", kind != "wobble"):
            # only the figure moves, not the wall behind it: keep the warp where the depth map is close to the depth at
            # `depth_at` (default: the ellipse centre), at this pixel or at the pixel it would be drawn from
            du, dv = w.get("depth_at", w["center"])
            wdepth = depth_path                 # a warp that only runs after a pose swap is gated by that pose's depth map
            for st in shot.get("states", []):
                cand = (ep / st["image"]).parent / "depth" / Path(st["image"]).name
                if st.get("order") is None and int(w.get("from", -1)) >= st["f1"] - 1 and cand.exists():
                    wdepth = cand
            ref = depth_raw_at(wdepth, float(du), float(dv))
            tol = float(w.get("depth_tol", 0.10))
            src = n.new("ShaderNodeVectorMath"); src.operation = "ADD"
            L(tc.outputs["UV"], src.inputs[0]); L(off_fin, src.inputs[1])
            gates = []
            for vec in (tc.outputs["UV"], src.outputs["Vector"]):
                dt = tex(nt, wdepth, non_color=True); dt.interpolation = "Linear"
                L(vec, dt.inputs["Vector"])
                df = n.new("ShaderNodeMath"); df.operation = "SUBTRACT"; df.inputs[1].default_value = ref
                L(dt.outputs["Color"], df.inputs[0])
                ab = n.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
                L(df.outputs["Value"], ab.inputs[0])
                g = n.new("ShaderNodeMapRange"); g.clamp = True; g.interpolation_type = "SMOOTHSTEP"
                g.inputs["From Min"].default_value, g.inputs["From Max"].default_value = tol, tol * 2.0
                g.inputs["To Min"].default_value, g.inputs["To Max"].default_value = 1.0, 0.0
                L(ab.outputs["Value"], g.inputs["Value"])
                gates.append(g.outputs["Result"])
            gmax = n.new("ShaderNodeMath"); gmax.operation = "MAXIMUM"
            L(gates[0], gmax.inputs[0]); L(gates[1], gmax.inputs[1])
            offg = n.new("ShaderNodeVectorMath"); offg.operation = "SCALE"
            L(off_fin, offg.inputs[0]); L(gmax.outputs["Value"], offg.inputs["Scale"])
            off_fin = offg.outputs["Vector"]
        wadd = n.new("ShaderNodeVectorMath"); wadd.operation = "ADD"
        L(vec_out, wadd.inputs[0]); L(off_fin, wadd.inputs[1])
        vec_out = wadd.outputs["Vector"]

    base = tex(nt, color_path)
    L(vec_out, base.inputs["Vector"])
    color = base.outputs["Color"]
    for k, st in enumerate(shot.get("states", [])):
        nxt = tex(nt, ep / st["image"])
        L(vec_out, nxt.inputs["Vector"])
        if st.get("order"):
            order_out = tex(nt, ep / st["order"], non_color=True).outputs["Color"]
        else:                                   # no reveal map: the whole picture changes at once (pose swap)
            oval = n.new("ShaderNodeValue"); oval.outputs[0].default_value = 0.5
            order_out = oval.outputs[0]
        tval = n.new("ShaderNodeValue"); tval.label = f"reveal_{k}"
        key_value(tval, [(f0, -0.02), (st["f0"], -0.02), (st["f1"], 1.0 + st["soft"])])
        sub = n.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
        L(tval.outputs[0], sub.inputs[0]); L(order_out, sub.inputs[1])
        mr = n.new("ShaderNodeMapRange"); mr.clamp = True; mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, st["soft"]
        L(sub.outputs["Value"], mr.inputs["Value"])
        mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
        L(mr.outputs["Result"], mix.inputs["Factor"])
        L(color, mix.inputs["A"]); L(nxt.outputs["Color"], mix.inputs["B"])
        color = mix.outputs["Result"]
    glow = shot.get("glow")
    if glow:
        gm = tex(nt, ep / glow["mask"], non_color=True)
        L(vec_out, gm.inputs["Vector"])
        gval = n.new("ShaderNodeValue"); gval.label = "glow"
        key_value(gval, glow["keys"])
        gmul = n.new("ShaderNodeMath"); gmul.operation = "MULTIPLY"
        L(gm.outputs["Color"], gmul.inputs[0]); L(gval.outputs[0], gmul.inputs[1])
        gmix = n.new("ShaderNodeMix"); gmix.data_type = "RGBA"; gmix.blend_type = "ADD"; gmix.clamp_result = False
        gmix.inputs["B"].default_value = (*glow["col"], 1.0)
        L(gmul.outputs["Value"], gmix.inputs["Factor"]); L(color, gmix.inputs["A"])
        color = gmix.outputs["Result"]

    hsv = n.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = 0.22
    L(color, hsv.inputs["Color"])
    L(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    if normal_path.exists():
        tn = tex(nt, normal_path, non_color=True)
        nmap = n.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 1.15
        L(tn.outputs["Color"], nmap.inputs["Color"])
        L(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    L(color, em.inputs["Color"])
    if shot.get("flat"):                        # cel art: show the picture as painted, no relighting
        em.inputs["Strength"].default_value = 1.0
        L(em.outputs["Emission"], out.inputs["Surface"])
    else:
        L(em.outputs["Emission"], add_s.inputs[0])
        L(bsdf.outputs["BSDF"], add_s.inputs[1])
        L(add_s.outputs["Shader"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    obj.visible_shadow = False
    return obj


def add_light(sid: str, ox: float, cfg: dict, f0: int, f1: int, col):
    ld = bpy.data.lights.new(f"L_{sid}", type="POINT")
    ld.color = cfg["col"]
    ld.shadow_soft_size = 0.55
    ld.use_shadow = False
    lo = bpy.data.objects.new(f"Light_{sid}", ld)
    col.objects.link(lo)
    p0 = Vector((ox + cfg["p0"][0], cfg["p0"][1], cfg["p0"][2]))
    p1 = Vector((ox + cfg["p1"][0], cfg["p1"][1], cfg["p1"][2]))
    e0 = float(cfg["e0"])
    e1 = min(float(cfg["e1"]), e0 * 1.15)
    span = max(1, f1 - f0)
    interp("LINEAR")
    for f in list(range(f0, f1, 4)) + [f1]:
        t = (f - f0) / span
        lo.location = p0.lerp(p1, t)
        en = e0 + (e1 - e0) * (t * t * (3 - 2 * t))
        if cfg.get("flicker"):
            en *= 1.0 + 0.07 * math.sin(f * 0.65) + 0.04 * math.sin(f * 1.13)
        elif cfg.get("pulse"):
            en *= 1.0 + 0.08 * math.sin(f * 0.24)
        ld.energy = en
        lo.keyframe_insert("location", frame=f)
        ld.keyframe_insert("energy", frame=f)
    return lo


def add_heal_glints(sid: str, ox: float, f_grow: int, f1: int, col) -> list:
    """Small glints that only exist once the crystals have grown (v2 had them twinkling 4 s before the word)."""
    rng = random.Random(606)
    mat = _glow_dot_mat(f"Glint_{sid}", (1.0, 0.95, 0.78), 1.9, max_alpha=0.75)
    objs = []
    interp("LINEAR")
    for k in range(14):
        x0 = ox + rng.uniform(-0.30, 0.30)
        z0 = rng.uniform(-0.55, 0.20)
        sz = rng.uniform(0.020, 0.045)
        o = _card(f"FX_{sid}_gl{k}", (x0, -0.86, z0), sz, sz, mat, col)
        ph = rng.uniform(0.0, 6.28)
        delay = int(abs(z0 - 0.20) * 55)      # the front runs downwards
        o.scale = (0.0, 0.0, 0.0)
        o.keyframe_insert("scale", frame=f_grow + delay)
        for f in range(f_grow + delay + 6, f1 + 1, 6):
            s = 0.55 + 0.45 * math.sin((f - f_grow) * 0.21 + ph)
            o.scale = (s, s, s)
            o.keyframe_insert("scale", frame=f)
        objs.append(o)
    return objs


def add_iris(sid: str, cam, cfg: dict, col):
    """Microscope eyepiece: a black card with a round hole, fixed to the camera."""
    dist = 1.0
    hh = dist * 18.0 / cfg["lens"]
    hw = hh * 9.0 / 16.0
    W, H = hw * 2.6, hh * 2.6
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = f"Iris_{sid}"
    o.scale = (W, H, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    move_to(o, col)
    o.parent = cam
    o.location = (0.0, 0.0, -dist)
    m = bpy.data.materials.new(f"Mat_Iris_{sid}")
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    nt = m.node_tree
    nt.nodes.clear()
    n, L = nt.nodes, nt.links.new
    out = n.new("ShaderNodeOutputMaterial")
    tr = n.new("ShaderNodeBsdfTransparent")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.004, 0.008, 0.012, 1.0)
    em.inputs["Strength"].default_value = 1.0
    mix = n.new("ShaderNodeMixShader")
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-0.5 * W, -0.5 * H - cfg["cy"] * 2.0 * hh, 0.0)   # metres from the hole centre
    mp.inputs["Scale"].default_value = (W, H, 1.0)
    L(tc.outputs["UV"], mp.inputs["Vector"])
    ln = n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    L(mp.outputs["Vector"], ln.inputs[0])
    r = cfg["r"] * 2.0 * hw
    mr = n.new("ShaderNodeMapRange"); mr.clamp = True; mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = r * 0.86, r * 1.02
    L(ln.outputs["Value"], mr.inputs["Value"])
    L(mr.outputs["Result"], mix.inputs["Fac"])
    L(tr.outputs["BSDF"], mix.inputs[1]); L(em.outputs["Emission"], mix.inputs[2])
    L(mix.outputs["Shader"], out.inputs["Surface"])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--out")
    args = ap.parse_args(argv_after_dashes())
    ep = Path(args.episode).resolve()
    voice = json.loads((ep / "captions" / "voice.json").read_text(encoding="utf-8"))
    total_frames = int(voice["total_frames"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45
    scene.eevee.taa_render_samples = 12
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.015, 0.018, 0.025, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    scene.world = world
    scene.frame_start, scene.frame_end = 1, total_frames

    shots_col = link_collection("PARALLAX_SHOTS")
    cams_col = link_collection("CAMERAS")
    callouts_col = link_collection("CALLOUTS")
    shots_meta, all_objs = [], {}

    for idx, s in enumerate(SHOTS):
        sid = s["id"]
        ox = idx * SET_STEP
        f0, f1 = int(s["start_frame"]) + 1, int(s["end_frame"])
        col = link_collection(f"SHOT_{sid}", shots_col)
        objs = [build_relief(f"Relief_{sid}", ox, ep, s, f0, f1, col), add_light(sid, ox, s["light"], f0, f1, col)]
        interp("LINEAR")
        if s["fx"] == "heal_glints":
            objs += add_heal_glints(sid, ox, 1190, f1, col)
        elif s["fx"]:
            objs += add_scene_fx(sid, s["fx"], ox, f0, f1, col)

        track = camera_track(s["cam"], f0, f1)
        bpy.ops.object.camera_add(location=(ox, -D0, 0.0))
        cam = bpy.context.active_object
        cam.name = f"CAM_{sid}"
        move_to(cam, cams_col)
        cam.data.clip_start, cam.data.clip_end = 0.05, 100.0
        interp("LINEAR")
        for f in range(f0, f1 + 1):
            p = track[f]
            aim = world_of(ox, p["u"], p["v"])
            loc = Vector((aim.x + p["ox"], -p["d"], aim.z + p["oz"]))
            cam.location = loc
            cam.rotation_euler = look_rot(loc, aim)
            cam.data.lens = p["lens"]
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_euler", frame=f)
            cam.data.keyframe_insert("lens", frame=f)
        mk = scene.timeline_markers.new(f"S{sid}", frame=f0)
        mk.camera = cam
        if s.get("iris"):
            objs.append(add_iris(sid, cam, s["iris"], col))

        for k, co in enumerate(s.get("callouts", [])):
            # build against a still copy of the camera at the reference frame, then fix the card to the real camera
            scene.frame_set(co["ref"])
            bpy.context.view_layer.update()
            ref = bpy.data.objects.new(f"CalRef_{sid}_{k}", cam.data.copy())
            cams_col.objects.link(ref)
            ref.matrix_world = cam.matrix_world.copy()
            ref.data.lens = cam.data.lens
            bpy.context.view_layer.update()
            parts = make_callout(scene, ref, callouts_col, f"Callout_{sid}_{k}", co["text"], None,
                                 co["on"], co["off"], 1, f_ref=co["ref"], uv=co["uv"], depth_ref=co.get("depth", 3.6))
            root = parts[0]
            bpy.context.view_layer.update()
            mw = root.matrix_world.copy()
            for c in list(root.constraints):
                root.constraints.remove(c)
            root.parent = cam
            scene.frame_set(co["ref"])
            bpy.context.view_layer.update()
            root.matrix_parent_inverse = cam.matrix_world.inverted()
            root.matrix_world = mw
            bpy.data.objects.remove(ref)

        all_objs[sid] = objs
        shots_meta.append({
            "id": sid, "words": s["words"], "set": f"parallax_{sid}",
            "camera": f"relit parallax, {len(s['cam'])} targets ({s['fx'] or 'no fx'})",
            "character": "", "acting": "", "prop": "", "sound": "",
            "start_frame": int(s["start_frame"]), "end_frame": int(s["end_frame"]),
            "duration_frames": int(s["end_frame"]) - int(s["start_frame"]),
            "seconds": round((int(s["end_frame"]) - int(s["start_frame"])) / 30.0, 2),
        })
        print(f"SHOT_OK {sid} f{f0}-{f1} targets={len(s['cam'])}")

    for sm in shots_meta:
        for sid, objs in all_objs.items():
            set_hidden(objs, sm["start_frame"] + 1, sid != sm["id"])

    payload = {"fps": 30, "total_frames": total_frames, "duration": float(voice["duration"]),
               "step_hint": {"twos": [], "ones": [m["id"] for m in shots_meta]}, "shots": shots_meta}
    (ep / "shots.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    out_blend = Path(args.out) if args.out else ep / "out" / "episode.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), compress=True)
    print(f"PARALLAX_V3_SCENE_OK {out_blend} ({len(shots_meta)} shots, {total_frames} frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
