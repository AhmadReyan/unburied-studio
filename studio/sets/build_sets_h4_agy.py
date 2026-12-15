"""Upgraded Episode 4 Antigravity sets (*_agy.blend): richly dressed inside 9:16 FOV, MX250 shadow-optimized.

  blender -b --python studio/sets/build_sets_h4_agy.py -- [boardroom_agy workshop_agy museum_agy sea_agy sea_storm_agy deck_agy deck_storm_agy]

Every Claude set in studio/sets/ stays untouched. Every set obeys MAX_X <= 76 m (80 m set spacing).
MX250 shadow-map rule: use_shadow=False on all candles and secondary fills; True only on primary key / sun / case spot.
"""
from __future__ import annotations

import math
import random
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent
STUDIO = OUT.parent
PY = STUDIO / ".venv" / "Scripts" / "python.exe"
TEX = OUT / "textures_agy"
sys.path.insert(0, str(OUT))
from build_sets import aim, box, cyl, light, reset, room, worn  # noqa: E402
from build_sets_vasa import MAX_X, exterior_rig  # noqa: E402

FRAMES = 1800
FPS = 30


# ----------------------------------------------------------------------------- procedural PIL textures (512x512)
def ensure_set_textures():
    TEX.mkdir(parents=True, exist_ok=True)
    map_p = TEX / "admiralty_map.png"
    bp_p = TEX / "workshop_blueprint.png"
    if map_p.exists() and bp_p.exists():
        return
    code = f"""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw
out = Path({str(TEX)!r})
out.mkdir(parents=True, exist_ok=True)

# 1. 18th-c Admiralty Maritime Chart (512x512)
im = Image.new("RGB", (512, 512), (218, 198, 158))
d = ImageDraw.Draw(im)
rng = random.Random(1714)
for _ in range(180):
    x, y, r = rng.randint(0, 512), rng.randint(0, 512), rng.randint(15, 70)
    c = rng.randint(-12, 8)
    d.ellipse([x-r, y-r, x+r, y+r], fill=(218+c, 198+c, 158+c))
# ornate double border & longitude/latitude grid
d.rectangle([14, 14, 498, 498], outline=(58, 42, 28), width=5)
d.rectangle([24, 24, 488, 488], outline=(90, 66, 44), width=2)
for g in range(64, 480, 64):
    d.line([(g, 24), (g, 488)], fill=(158, 136, 102), width=1)
    d.line([(24, g), (488, g)], fill=(158, 136, 102), width=1)
# Atlantic coastlines (stylized landmasses)
land1 = [(24, 90), (110, 120), (145, 195), (120, 290), (155, 370), (95, 445), (24, 460)]
land2 = [(488, 60), (410, 95), (370, 155), (395, 225), (435, 295), (488, 355)]
d.polygon(land1, fill=(184, 162, 118), outline=(72, 52, 34))
d.polygon(land2, fill=(184, 162, 118), outline=(72, 52, 34))
# compass rose & rhumb lines
cx, cy = 264, 256
for k in range(16):
    a = k * math.pi / 8
    d.line([(cx, cy), (cx + 210*math.cos(a), cy + 210*math.sin(a))], fill=(145, 118, 86), width=1)
for k in range(8):
    a = k * math.pi / 4
    r = 68 if k % 2 == 0 else 44
    p1 = (cx + r*math.cos(a), cy + r*math.sin(a))
    p2 = (cx + 14*math.cos(a+0.4), cy + 14*math.sin(a+0.4))
    p3 = (cx + 14*math.cos(a-0.4), cy + 14*math.sin(a-0.4))
    d.polygon([p1, p2, (cx, cy), p3], fill=(82, 42, 30) if k % 2 == 0 else (150, 106, 52), outline=(42, 28, 18))
d.ellipse([cx-10, cy-10, cx+10, cy+10], fill=(195, 148, 62), outline=(42, 28, 18), width=2)
# red voyage route line across ocean
d.line([(375, 175), (310, 215), (235, 250), (150, 295)], fill=(155, 38, 28), width=4)
im.save(out / "admiralty_map.png")

# 2. Horological Blueprint Schematic (512x512)
im2 = Image.new("RGB", (512, 512), (212, 194, 156))
d2 = ImageDraw.Draw(im2)
d2.rectangle([16, 16, 496, 496], outline=(56, 40, 26), width=4)
d2.rectangle([26, 26, 486, 486], outline=(92, 70, 48), width=2)
for cx, cy, r, nt in ((256, 210, 118, 28), (165, 355, 62, 16), (345, 345, 74, 20)):
    d2.ellipse([cx-r, cy-r, cx+r, cy+r], outline=(48, 34, 24), width=4)
    d2.ellipse([cx-r+16, cy-r+16, cx+r-16, cy+r-16], outline=(76, 54, 38), width=2)
    for k in range(nt):
        a = 2*math.pi*k/nt
        d2.line([(cx+(r-2)*math.cos(a), cy+(r-2)*math.sin(a)), (cx+(r+11)*math.cos(a), cy+(r+11)*math.sin(a))], fill=(48, 34, 24), width=3)
    for k in range(4):
        a = k*math.pi/2 + 0.3
        d2.line([(cx, cy), (cx+(r-16)*math.cos(a), cy+(r-16)*math.sin(a))], fill=(62, 44, 30), width=3)
d2.line([(60, 210), (452, 210)], fill=(138, 108, 74), width=1)
d2.line([(256, 55), (256, 455)], fill=(138, 108, 74), width=1)
im2.save(out / "workshop_blueprint.png")
print("SET_TEX_OK")
"""
    subprocess.run([str(PY), "-c", code], check=True)


# ----------------------------------------------------------------------------- helpers
def _fcurves(act):
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def flicker(obj, seed, amp=0.14):
    rnd = random.Random(seed)
    base = obj.data.energy
    comps = [(f, rnd.uniform(0, 6.283), w) for f, w in ((4.3, 0.45), (5.9, 0.33), (7.7, 0.22))]
    for fr in range(1, FRAMES + 1, 2):  # every 2 frames linearly interpolated: identical flicker, half keyframe bloat
        t = fr / FPS
        s = sum(w * math.sin(6.283 * f * t + p) for f, p, w in comps)
        obj.data.energy = base * (1 + amp * s)
        obj.data.keyframe_insert("energy", frame=fr)
    obj.data.energy = base
    for fc in _fcurves(obj.data.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def img_mat(name: str, path: Path, rough=0.72):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(path), check_existing=True)
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    return m


def plank_mat(name: str, c1, c2, mortar=(0.04, 0.02, 0.01), scale=3.2, rough=0.40, bump=0.06):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.5
    br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Mortar Smooth"].default_value = 0.15
    br.inputs["Brick Width"].default_value = 0.85
    br.inputs["Row Height"].default_value = 0.16
    br.inputs["Color1"].default_value = (*c1, 1)
    br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 18.0
    nz.inputs["Detail"].default_value = 5.0
    rm = nt.nodes.new("ShaderNodeMapRange")
    rm.inputs["From Min"].default_value, rm.inputs["From Max"].default_value = 0.3, 0.7
    rm.inputs["To Min"].default_value, rm.inputs["To Max"].default_value = max(0.08, rough - 0.10), min(0.95, rough + 0.12)
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.015
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(nz.outputs["Fac"], rm.inputs["Value"])
    nt.links.new(rm.outputs["Result"], b.inputs["Roughness"])
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def bottle_glass(name: str, tint=(0.55, 0.72, 0.48)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.18, 0.78
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (*tint, 1)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.08
    gl.inputs["Color"].default_value = (1.0, 0.88, 0.68, 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


def candle(name, x, y, z, energy=16, seed=1, stick_h=0.0):
    brass = bpy.data.materials.get("CandleBrass") or worn("CandleBrass", (0.78, 0.55, 0.22), 0.30, 0.9, scale=15, bump=0.04)
    wax = bpy.data.materials.get("Wax") or worn("Wax", (0.86, 0.76, 0.58), 0.58, scale=6, bump=0.02)
    flame = bpy.data.materials.get("Flame")
    if flame is None:
        flame = bpy.data.materials.new("Flame")
        flame.use_nodes = True
        b = flame.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (1, 0.65, 0.22, 1)
        b.inputs["Emission Color"].default_value = (1.0, 0.58, 0.16, 1)
        b.inputs["Emission Strength"].default_value = 18.0
    top = z
    if stick_h:
        cyl(f"{name}_Stand", (x, y, z), 0.022, stick_h, brass, verts=16)
        cyl(f"{name}_StandFoot", (x, y, z), 0.08, 0.022, brass, verts=20)
        top = z + stick_h
    else:
        cyl(f"{name}_Base", (x, y, z), 0.048, 0.012, brass, verts=20)
        top = z + 0.012
    cyl(f"{name}_Cup", (x, y, top), 0.032, 0.028, brass, verts=18)
    cyl(f"{name}_Wax", (x, y, top + 0.028), 0.016, 0.12, wax, verts=14)
    fz = top + 0.028 + 0.12 + 0.020
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.011, location=(x, y, fz))
    f = bpy.context.active_object
    f.name = f"{name}_Flame"
    f.scale = (1, 1, 2.2)
    bpy.ops.object.transform_apply(scale=True)
    f.data.materials.append(flame)
    f.visible_shadow = False
    lt = light(f"{name}_Light", "POINT", (x, y, fz + 0.03), energy, (1.0, 0.60, 0.26), size=0.04)
    lt.data.use_shadow = False  # MX250 shadow-map budget saver!
    flicker(lt, seed)
    return lt


def cloud_skydome(name: str, zenith, horizon, cloud_col, strength=0.65, radius=37.0, cloud_mix=0.45, cloud_scale=(2.2, 2.2, 9.0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=radius, location=(0, 0, 0))
    d = bpy.context.active_object
    d.name = name
    for p in d.data.polygons:
        p.use_smooth = True
    m = bpy.data.materials.new(f"Mat_{name}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.48, (*horizon, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.86, (*zenith, 1)
    # layered procedural cloud strata stretched horizontally
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = cloud_scale
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.2
    nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.62
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.44, (0, 0, 0, 1)
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.72, (cloud_mix, cloud_mix, cloud_mix, 1)
    # mask clouds above horizon only
    hmask = nt.nodes.new("ShaderNodeMapRange")
    hmask.inputs["From Min"].default_value, hmask.inputs["From Max"].default_value = 0.50, 0.62
    cmul = nt.nodes.new("ShaderNodeMath")
    cmul.operation = "MULTIPLY"
    mixc = nt.nodes.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    mixc.inputs[7].default_value = (*cloud_col, 1)
    L = nt.links.new
    L(tc.outputs["Generated"], sep.inputs["Vector"])
    L(sep.outputs["Z"], ramp.inputs["Fac"])
    L(tc.outputs["Generated"], mp.inputs["Vector"])
    L(mp.outputs["Vector"], nz.inputs["Vector"])
    L(nz.outputs["Fac"], cr.inputs["Fac"])
    L(sep.outputs["Z"], hmask.inputs["Value"])
    L(cr.outputs["Color"], cmul.inputs[0])
    L(hmask.outputs["Result"], cmul.inputs[1])
    L(cmul.outputs["Value"], mixc.inputs["Factor"])
    L(ramp.outputs["Color"], mixc.inputs[6])
    L(mixc.outputs[2], em.inputs["Color"])
    L(em.outputs["Emission"], out.inputs["Surface"])
    d.data.materials.append(m)
    d.visible_shadow = False
    return d


def wave_ocean(name: str, z: float, deep_col, crest_col, rough=0.11, wave_amp=0.10, speed=(0.012, 0.007, 0.0), foam=0.22, bump_str=0.45):
    """Subdivided undulating ocean mesh (<= 76 m X) with animated wave noise + whitecap foam crests."""
    bm = bmesh.new()
    nx, ny = 48, 48
    w, d = MAX_X, 108.0
    grid = []
    for j in range(ny + 1):
        row = []
        yv = -30.0 + d * j / ny
        for i in range(nx + 1):
            xv = -w / 2 + w * i / nx
            zv = z + wave_amp * (math.sin(xv * 0.45 + yv * 0.32) * 0.6 + math.cos(xv * 0.22 - yv * 0.55) * 0.4)
            row.append(bm.verts.new((xv, yv, zv)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)

    m = bpy.data.materials.new(f"Mat_{name}")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = max(0.06, rough - 0.03)
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.95
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.45
        b.inputs["Coat Roughness"].default_value = 0.08
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 2.4, 1.0)  # directional maritime swell ridges
    for ax, sp in enumerate(speed):
        if sp:
            fc = mp.inputs["Location"].driver_add("default_value", ax)
            fc.driver.type = "SCRIPTED"
            fc.driver.expression = f"frame*{sp}"
    nz1 = nt.nodes.new("ShaderNodeTexNoise")
    nz1.inputs["Scale"].default_value = 0.52
    nz1.inputs["Detail"].default_value = 7.0
    nz1.inputs["Roughness"].default_value = 0.58
    nz2 = nt.nodes.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 2.8
    nz2.inputs["Detail"].default_value = 6.0
    nz2.inputs["Roughness"].default_value = 0.65
    # Blended wave height (kept strictly in 0..1 via Mix so whitecaps only touch true crests!)
    wmix = nt.nodes.new("ShaderNodeMix")
    wmix.data_type = "FLOAT"
    wmix.inputs[0].default_value = 0.34
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.28, (*deep_col, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.72, (*crest_col, 1)
    if foam > 0.01:
        e_mid = ramp.color_ramp.elements.new(0.84)
        e_mid.color = (crest_col[0] * 1.45, crest_col[1] * 1.45, crest_col[2] * 1.45, 1)
        e2 = ramp.color_ramp.elements.new(0.92)
        e2.color = (0.72, 0.80, 0.86, 1) if wave_amp > 0.15 else (0.78, 0.88, 0.92, 1)
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump_str * 1.15
    bp.inputs["Distance"].default_value = 0.16
    L = nt.links.new
    L(tc.outputs["Object"], mp.inputs["Vector"])
    L(mp.outputs["Vector"], nz1.inputs["Vector"])
    L(mp.outputs["Vector"], nz2.inputs["Vector"])
    L(nz1.outputs["Fac"], wmix.inputs[2])
    L(nz2.outputs["Fac"], wmix.inputs[3])
    L(wmix.outputs[0], ramp.inputs["Fac"])
    L(ramp.outputs["Color"], b.inputs["Base Color"])
    L(wmix.outputs[0], bp.inputs["Height"])
    L(bp.outputs["Normal"], b.inputs["Normal"])
    obj.data.materials.append(m)
    return obj


def framed_art(name: str, loc, w, h, frame_mat, art_mat):
    box(f"{name}_Frame", loc, (w + 0.14, 0.06, h + 0.14), frame_mat, bevel=0.014)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(loc[0], loc[1] - 0.032, loc[2]))
    p = bpy.context.active_object
    p.name = name
    p.scale = (w, h, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    p.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    p.data.materials.append(art_mat)
    p.visible_shadow = False
    return p


def add_flat_sheet(name: str, loc, w, d, yaw, mat):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc)
    p = bpy.context.active_object
    p.name = name
    p.scale = (w, d, 1.0)
    p.rotation_euler = (0, 0, yaw)
    bpy.ops.object.transform_apply(scale=True)
    p.data.materials.append(mat)
    p.visible_shadow = False
    return p


def distant_ship_silhouette(name: str, x, y, z, scale=0.65, yaw=0.12, heel=12.0, mat=None):
    """Low-poly distant fleet ship silhouette so 'four warships' visually reads as a doomed fleet in storm."""
    col = bpy.context.scene.collection
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.location = (x, y, z)
    root.rotation_euler = (math.radians(heel), 0, yaw)
    root.scale = (scale, scale, scale)
    parts = [
        box(f"{name}_Hull", (0, 0, 0.45), (5.2, 1.1, 1.25), mat, bevel=0.05),
        box(f"{name}_Stern", (-2.1, 0, 1.25), (1.4, 1.0, 0.9), mat, bevel=0.03),
        cyl(f"{name}_M1", (-1.5, 0, 0.8), 0.08, 4.4, mat, verts=8),
        cyl(f"{name}_M2", (0.1, 0, 0.8), 0.10, 5.6, mat, verts=8),
        cyl(f"{name}_M3", (1.6, 0, 0.8), 0.08, 4.2, mat, verts=8),
        box(f"{name}_S1", (-1.5, 0.05, 2.7), (0.04, 1.4, 1.1), mat, bevel=0),
        box(f"{name}_S2", (0.1, 0.05, 3.2), (0.04, 1.9, 1.5), mat, bevel=0),
        box(f"{name}_S3", (1.6, 0.05, 2.5), (0.04, 1.3, 1.1), mat, bevel=0),
    ]
    for o in parts:
        o.parent = root
        o.visible_shadow = False
    return root


# ----------------------------------------------------------------------------- boardroom_agy
def build_boardroom_agy():
    reset()
    ensure_set_textures()
    oak = worn("OakPanel", (0.16, 0.072, 0.028), 0.44, scale=12, bump=0.09)
    oak_d = worn("OakDark", (0.095, 0.042, 0.016), 0.38, scale=14, bump=0.09)
    floor = plank_mat("ParquetFloor", (0.14, 0.062, 0.024), (0.095, 0.040, 0.015), scale=2.6, rough=0.30, bump=0.06)
    plaster = worn("BoardPlaster", (0.055, 0.105, 0.132), 0.82, scale=4, bump=0.08)  # stately Georgian Admiralty slate-teal walls
    baize = worn("GreenBaize", (0.024, 0.185, 0.068), 0.92, scale=60, bump=0.04)
    leather = worn("ChairLeather", (0.28, 0.038, 0.028), 0.48, scale=18, bump=0.06)
    gilt = worn("Gilt", (0.88, 0.68, 0.24), 0.22, 0.90, scale=18, bump=0.03)
    drape = worn("CurtainCrimson", (0.22, 0.024, 0.030), 0.88, scale=10, bump=0.08)
    parch = worn("Parchment", (0.86, 0.78, 0.60), 0.78, scale=14, bump=0.03)
    map_m = img_mat("AdmiraltyMapMat", TEX / "admiralty_map.png", rough=0.68)
    feather = worn("FeatherWhite", (0.94, 0.92, 0.88), 0.7, scale=8, bump=0.02)

    room(floor, oak, depth=3.5, width=12.0, height=5.0)
    # Closed oak ceiling & cornice moulding — ZERO open-ceiling black void corners!
    box("Ceiling", (0, 0.0, 5.05), (12.2, 10.0, 0.12), oak_d, bevel=0)
    box("Cornice", (0, 3.26, 4.86), (12.0, 0.16, 0.16), oak_d, bevel=0.02)
    box("BackPlaster", (0, 3.33, 3.25), (12.0, 0.04, 3.1), plaster, bevel=0)
    box("DadoRail", (0, 3.30, 1.62), (12.0, 0.07, 0.09), oak_d, bevel=0.012)
    box("Skirting", (0, 3.30, 0.11), (12.0, 0.07, 0.22), oak_d, bevel=0.01)
    for i in range(-5, 6):
        box(f"WallPanel{i}", (i * 1.05 + 0.2, 3.32, 0.92), (0.9, 0.05, 1.2), oak_d, bevel=0.012)
    # Fluted pilasters visible right inside 9:16 MS/WS FOV
    for px in (-2.15, -0.82, 0.82, 2.15):
        box(f"Pilaster{px}", (px, 3.27, 2.5), (0.14, 0.09, 4.85), oak_d, bevel=0.015)
        box(f"PilasterCap{px}", (px, 3.25, 4.78), (0.22, 0.13, 0.14), gilt, bevel=0.01)
    # Center framed 18th-c Admiralty Maritime Chart (visible behind Newton and Board!) + flanking maps
    framed_art("CenterMap", (0.0, 3.27, 2.68), 1.18, 1.05, gilt, map_m)
    for i, x in enumerate((-2.9, 2.9)):
        framed_art(f"SideArt{i}", (x, 3.27, 2.68), 0.92, 1.15, gilt, map_m)
        sp = light(f"ArtSpot{i}", "SPOT", (x, 2.1, 4.4), 110, (1.0, 0.78, 0.48), spot=42)
        sp.data.use_shadow = False
        aim(sp, (x, 3.25, 2.68))
    csp = light("CenterMapSpot", "SPOT", (0.0, 1.9, 4.5), 140, (1.0, 0.82, 0.56), spot=45)
    csp.data.use_shadow = False
    aim(csp, (0.0, 3.25, 2.68))

    # Table & Baize
    box("TableTop", (0, 0.5, 0.74), (5.2, 1.18, 0.08), oak, bevel=0.018)
    box("TableBaize", (0, 0.5, 0.785), (4.85, 0.96, 0.012), baize, bevel=0)
    for dx in (-2.25, 2.25):
        for dy in (-0.42, 0.42):
            box(f"TableLeg{dx}{dy}", (dx, 0.5 + dy, 0.35), (0.14, 0.14, 0.7), oak_d, bevel=0.012)
    box("TableApron", (0, 0.5, 0.64), (4.7, 0.96, 0.11), oak_d, bevel=0.01)

    # Admiralty Table Dressing: claim parchment right in front of Chairman, rolled chart, brass inkwell & quill
    add_flat_sheet("ClaimPaper0", (-0.12, 0.36, 0.793), 0.34, 0.25, 0.08, parch)
    add_flat_sheet("ClaimPaper1", (-0.06, 0.40, 0.795), 0.30, 0.22, -0.06, map_m)
    c_roll = cyl("RolledChart", (-1.15, 0.48, 0.818), 0.028, 0.46, parch, verts=16)
    c_roll.rotation_euler = (0, math.radians(90), 0.32)
    cyl("Inkwell", (0.98, 0.36, 0.791), 0.036, 0.055, gilt, verts=18)
    q = cyl("Quill", (0.98, 0.36, 0.82), 0.008, 0.22, feather, verts=10)
    q.rotation_euler = (0.28, -0.35, 0.15)

    # Wainscot Chairs with brass finials
    for i, x in enumerate((-1.35, 0.0, 1.35)):
        box(f"ChairSeat{i}", (x, 1.45, 0.46), (0.52, 0.50, 0.07), leather, bevel=0.015)
        box(f"ChairBack{i}", (x, 1.70, 0.98), (0.52, 0.07, 0.92), leather, bevel=0.022)
        for sx in (-0.24, 0.24):
            cyl(f"ChairPost{i}_{sx}", (x + sx, 1.70, 0.46), 0.024, 1.02, oak_d, verts=12)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.032, location=(x + sx, 1.70, 1.50))
            fn = bpy.context.active_object
            fn.name = f"ChairFinial{i}_{sx}"
            fn.data.materials.append(gilt)
        for dx in (-0.21, 0.21):
            for dy in (-0.2, 0.2):
                box(f"ChairLeg{i}{dx}{dy}", (x + dx, 1.45 + dy, 0.21), (0.05, 0.05, 0.42), oak_d, bevel=0)

    # Window + crimson side drapery
    pane = worn("WindowPane", (0.7, 0.8, 1.0), 1.0, emit=((0.75, 0.86, 1.0), 5.0), bump=0)
    box("WindowPane", (5.84, 1.5, 2.2), (0.03, 1.4, 3.2), pane, bevel=0)
    for dy in (0.62, 2.38):
        box(f"Curtain{dy}", (5.72, dy, 2.2), (0.18, 0.34, 3.4), drape, bevel=0.04)

    # OFF-CENTER candles — NEVER blocks Newton or Board Chairman at x=0!
    for i, x in enumerate((-1.65, -0.68, 1.55)):
        candle(f"Candle{i}", x, 0.14, 0.791, energy=24, seed=10 + i)

    # Lighting: ONE shadow-casting WindowKey + restrained fills for rich 20% courtroom chiaroscuro
    wk = light("WindowKey", "SPOT", (4.4, 0.0, 3.2), 3400, (0.88, 0.93, 1.0), spot=86)
    wk.data.spot_blend = 0.85
    wk.data.shadow_soft_size = 0.55
    aim(wk, (-0.3, 0.8, 0.95))

    rf = light("RoomFill", "AREA", (-3.2, -3.2, 3.2), 68, (1.0, 0.78, 0.54), size=3.8)
    rf.data.use_shadow = False
    aim(rf, (0, 1.0, 1.1))

    tb = light("TableBounce", "AREA", (0, -1.6, 0.45), 26, (0.86, 0.92, 0.78), size=2.8, rot=(math.radians(-68), 0, 0))
    tb.data.use_shadow = False

    rm = light("BackRim", "AREA", (-1.5, 2.7, 3.6), 90, (1.0, 0.84, 0.60), size=2.4)
    rm.data.use_shadow = False
    aim(rm, (0, 0.5, 0.9))

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "boardroom_agy.blend"))
    print("SET_OK boardroom_agy")


# ----------------------------------------------------------------------------- workshop_agy
def build_workshop_agy():
    reset()
    ensure_set_textures()
    stone = worn("Stone", (0.075, 0.045, 0.025), 0.72, scale=6, bump=0.22)
    plaster = worn("Plaster", (0.115, 0.068, 0.036), 0.86, scale=4, bump=0.14)  # moody Rembrandt atelier plaster
    wood = plank_mat("BenchWood", (0.21, 0.11, 0.048), (0.14, 0.068, 0.028), mortar=(0.02, 0.01, 0.005), scale=3.6, rough=0.40, bump=0.09)
    oak_d = worn("TimberDark", (0.085, 0.042, 0.018), 0.58, scale=12, bump=0.12)
    iron = worn("Iron", (0.10, 0.105, 0.125), 0.36, 0.88, scale=20)
    brass = worn("ToolBrass", (0.88, 0.65, 0.24), 0.22, 0.92, scale=18, bump=0.04)
    brick = worn("Brick", (0.22, 0.082, 0.048), 0.84, scale=10, bump=0.26)
    soot = worn("Soot", (0.012, 0.012, 0.012), 0.95, scale=5, bump=0.1)
    bp_m = img_mat("BlueprintMat", TEX / "workshop_blueprint.png", rough=0.72)

    room(stone, plaster, depth=4.0)
    box("Ceiling", (0, 0.0, 5.05), (12.2, 11.6, 0.12), oak_d, bevel=0)
    # Front workshop timber wall at y = -5.4 so reverse-angle Row 17 sees warm architectural woodwork (never a black void!)
    box("FrontWall", (0, -5.45, 2.5), (12.0, 0.10, 5.0), plaster, bevel=0)
    for fbx in (-1.2, 0.0, 1.2, 2.4):
        box(f"FrontBeam{fbx}", (fbx, -5.36, 2.5), (0.18, 0.16, 5.0), oak_d, bevel=0.015)
    box("FrontShelf", (0.9, -5.24, 1.45), (3.2, 0.28, 0.06), oak_d, bevel=0.01)
    # Warm reverse-wall sconce glow visible in soft bokeh behind open H4 in Row 17
    fl_r17 = light("FrontWallGlow", "POINT", (0.9, -4.6, 2.1), 160, (1.0, 0.62, 0.24), size=0.45)
    fl_r17.data.use_shadow = False
    # Exposed timber wall beams & shelving inside camera FOV
    for bx in (-1.35, 0.12, 2.35):
        box(f"WallBeam{bx}", (bx, 3.84, 2.5), (0.16, 0.14, 5.0), oak_d, bevel=0.015)
    box("WallCrossBeam", (0.8, 3.84, 3.4), (8.0, 0.14, 0.16), oak_d, bevel=0.015)

    # Brick forge furnace left
    for dx in (-0.75, 0.75):
        box(f"FurnaceSide{dx}", (-2.2 + dx, 2.9, 0.9), (0.45, 1.4, 1.8), brick, bevel=0.03)
    box("FurnaceTop", (-2.2, 2.9, 1.5), (1.6, 1.4, 0.6), brick, bevel=0.03)
    box("FurnaceBottom", (-2.2, 2.9, 0.3), (1.6, 1.4, 0.6), brick, bevel=0.03)
    box("FurnaceBack", (-2.2, 3.5, 0.9), (1.6, 0.2, 1.8), brick, bevel=0.03)
    box("FurnaceFloor", (-2.2, 2.95, 0.62), (0.7, 1.1, 0.04), soot, bevel=0)
    box("FurnaceEmbers", (-2.2, 3.35, 0.65), (0.6, 0.15, 0.1),
        worn("Ember", (0.35, 0.07, 0.0), 1.0, emit=((1.0, 0.38, 0.09), 7.0)), bevel=0)
    cyl("Chimney", (-2.2, 3.2, 1.8), 0.25, 3.0, brick)
    fl = light("FurnaceLight", "POINT", (-2.2, 2.6, 0.95), 220, (1.0, 0.44, 0.12), size=0.45)
    flicker(fl, 3)

    # Workbench: top surface at z = 0.95 (hero watch zones (0.3,0.4) and (1.35,0.45) stay completely clear!)
    box("TableTop", (0.9, 0.4, 0.92), (2.15, 0.94, 0.06), wood, bevel=0.012)
    for dx in (-0.92, 0.92):
        for dy in (-0.36, 0.36):
            box(f"Leg{dx}{dy}", (0.9 + dx, 0.4 + dy, 0.45), (0.09, 0.09, 0.9), oak_d, bevel=0.008)
    box("Stretcher", (0.9, 0.65, 0.22), (1.85, 0.07, 0.07), oak_d, bevel=0.005)

    # Watchmaker Workbench Dressing (low profile, zero interference with H4 or H3)
    add_flat_sheet("BenchBlueprint", (0.76, 0.66, 0.952), 0.44, 0.34, 0.09, bp_m)
    box("ToolBlock", (-0.02, 0.60, 0.975), (0.18, 0.10, 0.05), oak_d, bevel=0.006)
    for i in range(4):
        c = cyl(f"Chisel{i}", (-0.07 + i * 0.036, 0.60, 1.0), 0.006, 0.11, iron, verts=8)
        c.rotation_euler = (0.12, 0.05 * (i - 1.5), 0)
    cyl("Loupe", (-0.04, 0.24, 0.95), 0.026, 0.045, brass, verts=18)
    cyl("LoupeRim", (-0.04, 0.24, 0.992), 0.030, 0.008, oak_d, verts=18)
    # Scattered spare brass gears on bench right edge (outside H3 base)
    for gx, gy, gr in ((1.78, 0.16, 0.034), (1.84, 0.25, 0.024), (1.72, 0.28, 0.020)):
        cyl(f"BenchGear_{gx}", (gx, gy, 0.952), gr, 0.007, brass, verts=16)

    # Back Wall Shelves: glowing translucent amber glass bottles + lower horological tool rack + framed blueprint
    box("ShelfTop", (1.35, 3.74, 2.25), (2.9, 0.32, 0.05), oak_d, bevel=0.008)
    bglass = bottle_glass("ShelfBottleGlass", (0.62, 0.78, 0.56))
    amber = worn("AmberLiquid", (0.68, 0.28, 0.04), 0.2, emit=((0.95, 0.42, 0.08), 0.9))
    for i, (x, r, h) in enumerate(((0.35, 0.075, 0.24), (0.85, 0.062, 0.30), (1.42, 0.088, 0.20), (1.98, 0.058, 0.26))):
        v = cyl(f"Vessel{i}", (x, 3.72, 2.275), r, h, bglass, verts=16)
        v.visible_shadow = False
        cyl(f"VesselLiq{i}", (x, 3.72, 2.28), r * 0.78, h * 0.58, amber, verts=14).visible_shadow = False

    box("ShelfLow", (1.35, 3.76, 1.55), (2.5, 0.26, 0.045), oak_d, bevel=0.008)
    for i, (gx, gr) in enumerate(((0.45, 0.14), (0.76, 0.10), (1.02, 0.12))):
        g = cyl(f"WallGear{i}", (gx, 3.80, 1.76), gr, 0.018, brass if i == 1 else wood, verts=20)
        g.rotation_euler = (math.radians(90), 0, 0)
    framed_art("WallBlueprint", (1.65, 3.81, 1.84), 0.68, 0.52, oak_d, bp_m)

    # Warm tabletop brass candles right on the workbench corners (replacing museum-stanchion floor poles!)
    candle("CandleBenchL", -0.06, 0.76, 0.95, energy=22, seed=21)
    candle("CandleBenchR", 1.86, 0.76, 0.95, energy=22, seed=22)

    # Window & Lighting
    pane = worn("WindowPane", (0.7, 0.8, 1.0), 1.0, emit=((0.72, 0.84, 1.0), 4.0), bump=0)
    box("WindowPane", (-5.84, 0.5, 2.4), (0.03, 1.3, 2.0), pane, bevel=0)
    box("WindowBar", (-5.8, 0.5, 2.4), (0.06, 1.4, 0.06), oak_d, bevel=0)

    wk = light("WindowKey", "SPOT", (-4.3, -0.3, 5.0), 5800, (0.90, 0.93, 1.0), spot=66)
    wk.data.spot_blend = 0.86
    wk.data.shadow_soft_size = 0.65
    aim(wk, (0.9, 0.4, 0.95))

    # Dedicated warm reverse-angle fill for Row 17 (crisp specular glint on gilded gears & rubies)
    r17 = light("Row17BackFill", "AREA", (0.65, 2.25, 1.95), 48, (1.0, 0.80, 0.52), size=1.4)
    r17.data.use_shadow = False
    aim(r17, (0.9, 0.75, 1.25))

    fl2 = light("Fill", "AREA", (2.4, -3.2, 3.0), 36, (1.0, 0.78, 0.54), size=3.0)
    fl2.data.use_shadow = False
    aim(fl2, (0.8, 0.5, 1.1))

    tl = light("Torch", "POINT", (2.8, 2.4, 2.3), 42, (1.0, 0.56, 0.22), size=0.25)
    tl.data.use_shadow = False
    flicker(tl, 5)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "workshop_agy.blend"))
    print("SET_OK workshop_agy")


# ----------------------------------------------------------------------------- museum_agy
def build_museum_agy():
    reset()
    floor = plank_mat("MuseumMarble", (0.032, 0.028, 0.032), (0.018, 0.016, 0.020), mortar=(0.012, 0.010, 0.012), scale=1.4, rough=0.14, bump=0.02)
    wall = worn("MuseumWall", (0.048, 0.068, 0.098), 0.84, scale=5, bump=0.05)   # prestigious Greenwich slate-navy gallery
    wall_d = worn("MuseumDado", (0.030, 0.038, 0.054), 0.68, scale=8, bump=0.04)
    stone = worn("PlinthStone", (0.085, 0.062, 0.048), 0.36, scale=8, bump=0.08)  # dark polished walnut-marble pedestal
    brass = worn("Brass", (0.88, 0.66, 0.26), 0.22, 0.92, scale=15, bump=0.03)
    velvet = worn("RopeVelvet", (0.34, 0.022, 0.032), 0.88, scale=18, bump=0.04)
    case_sil = worn("CaseSil", (0.065, 0.055, 0.048), 0.55, scale=8, bump=0.04)
    case_gl = bottle_glass("CaseGlassSil", (0.82, 0.84, 0.88))

    room(floor, wall, depth=4.0, width=12.0)
    box("Ceiling", (0, 0.0, 5.05), (12.2, 10.0, 0.12), wall_d, bevel=0)
    # Gallery dado rail & classical pilasters RIGHT INSIDE Row 32 50mm FOV (x = +-1.45)!
    box("DadoWall", (0, 3.84, 0.56), (12.0, 0.05, 1.12), wall_d, bevel=0)
    box("DadoCap", (0, 3.80, 1.13), (12.0, 0.10, 0.07), brass, bevel=0.01)
    for px in (-2.9, -1.42, 1.42, 2.9):
        box(f"Pilaster{px}", (px, 3.74, 2.5), (0.22, 0.16, 4.9), wall_d, bevel=0.015)
        box(f"PilasterBase{px}", (px, 3.72, 0.14), (0.28, 0.22, 0.28), stone, bevel=0.01)
        box(f"PilasterCap{px}", (px, 3.72, 4.78), (0.30, 0.22, 0.16), brass, bevel=0.01)

    # Center Hero Plinth (top exactly at Z = 1.105 so h4_agy:museum @0,0.8,1.325 sits flush!)
    box("PlinthBase", (0, 0.8, 0.06), (0.68, 0.68, 0.12), wall_d, bevel=0.012)
    box("Plinth", (0, 0.8, 0.55), (0.55, 0.55, 1.10), stone, bevel=0.015)
    box("PlinthTrim", (0, 0.8, 1.095), (0.60, 0.60, 0.02), brass, bevel=0.004)

    # Brass stanchions & draped crimson velvet rope flanking the hero plinth
    for sx in (-0.82, 0.82):
        cyl(f"StanchionBase{sx}", (sx, 0.30, 0.0), 0.11, 0.03, brass, verts=20)
        cyl(f"StanchionPost{sx}", (sx, 0.30, 0.03), 0.022, 0.78, brass, verts=16)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.042, location=(sx, 0.30, 0.83))
        bpy.context.active_object.name = f"StanchionFinial{sx}"
        bpy.context.active_object.data.materials.append(brass)
    # Catenerary velvet rope curve between stanchions
    cd = bpy.data.curves.new("VelvetRope", "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.018
    cd.bevel_resolution = 4
    sp = cd.splines.new("POLY")
    pts = 15
    sp.points.add(pts - 1)
    for k in range(pts):
        t = k / (pts - 1)
        x = -0.82 + 1.64 * t
        z = 0.76 - 0.16 * math.sin(math.pi * t)
        sp.points[k].co = (x, 0.30, z, 1.0)
    ro = bpy.data.objects.new("VelvetRope", cd)
    bpy.context.scene.collection.objects.link(ro)
    ro.data.materials.append(velvet)
    ro.visible_shadow = False

    # Distant H1-H3 companion gallery display cases in soft background bokeh
    for sx in (-2.05, 2.05):
        box(f"BgPlinth{sx}", (sx, 2.95, 0.52), (0.58, 0.58, 1.04), case_sil, bevel=0.01)
        box(f"BgClock{sx}", (sx, 2.95, 1.38), (0.32, 0.24, 0.60), brass, bevel=0.01)
        g = box(f"BgCase{sx}", (sx, 2.95, 1.48), (0.52, 0.52, 0.88), case_gl, bevel=0.005)
        g.visible_shadow = False

    # Dramatic museum spotlight carving H4 like a crown jewel against deep Greenwich navy walls
    cs = light("CaseSpot", "SPOT", (0.35, 0.15, 3.6), 780, (1.0, 0.90, 0.74), spot=30)
    cs.data.spot_blend = 0.82
    cs.data.shadow_soft_size = 0.28
    aim(cs, (0, 0.8, 1.25))

    hk = light("HallKey", "SPOT", (-3.8, -2.5, 4.4), 1750, (1.0, 0.88, 0.72), spot=48)
    hk.data.spot_blend = 0.88
    aim(hk, (0, 1.1, 1.0))

    hf = light("HallFill", "SPOT", (4.2, -2.8, 3.0), 220, (0.82, 0.88, 1.0), spot=54)
    hf.data.use_shadow = False
    aim(hf, (0, 1.2, 1.0))

    rm = light("Rim", "AREA", (-1.2, 2.5, 2.8), 210, (1.0, 0.92, 0.80), size=1.5)
    rm.data.use_shadow = False
    aim(rm, (0, 0.8, 1.32))

    ww = light("WallWash", "AREA", (0.0, 1.4, 3.6), 115, (0.95, 0.82, 0.62), size=3.2)
    ww.data.use_shadow = False
    aim(ww, (0.0, 3.8, 2.2))

    fb = light("FloorBounce", "AREA", (0, -2.2, 0.35), 24, (1.0, 0.86, 0.68), size=3.0, rot=(math.radians(-78), 0, 0))
    fb.data.use_shadow = False

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "museum_agy.blend"))
    print("SET_OK museum_agy")


# ----------------------------------------------------------------------------- sea_agy & sea_storm_agy
def build_sea_agy():
    reset()
    # Bright sunlit Atlantic with soft cumulus clouds & ZERO grey Shoreline dam!
    cloud_skydome("SkyDome_Atlantic", zenith=(0.14, 0.34, 0.72), horizon=(0.64, 0.74, 0.86),
                  cloud_col=(0.94, 0.92, 0.88), strength=0.62, cloud_mix=0.42, cloud_scale=(1.8, 1.8, 8.5))
    wave_ocean("Sea_Water", 0.0, deep_col=(0.014, 0.068, 0.115), crest_col=(0.032, 0.145, 0.195),
               rough=0.10, wave_amp=0.10, speed=(0.011, 0.006, 0.0), foam=0.18, bump_str=0.40)
    exterior_rig(key=4.6, fill=0.5, rim=0.7)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "sea_agy.blend"))
    print("SET_OK sea_agy")


def build_sea_storm_agy():
    reset()
    # Brooding 1707 Scilly storm clouds (dark slate-indigo + low sunset break), NO Shoreline dam!
    cloud_skydome("Sky_Storm", zenith=(0.06, 0.065, 0.13), horizon=(0.68, 0.26, 0.12),
                  cloud_col=(0.14, 0.12, 0.19), strength=0.88, cloud_mix=0.68, cloud_scale=(2.4, 2.4, 10.0))
    wave_ocean("Sea_Water", 0.0, deep_col=(0.018, 0.025, 0.048), crest_col=(0.055, 0.075, 0.105),
               rough=0.12, wave_amp=0.22, speed=(0.022, 0.014, 0.0), foam=0.35, bump_str=0.68)
    # Two distant doomed fleet ships in the storm haze (so "four warships" reads visually!)
    sil_m = worn("FleetSil", (0.04, 0.038, 0.048), 0.78, scale=8, bump=0.05)
    distant_ship_silhouette("FleetShip1", -9.5, 13.5, -0.1, scale=0.68, yaw=0.16, heel=14.0, mat=sil_m)
    distant_ship_silhouette("FleetShip2", -3.2, 18.5, -0.15, scale=0.52, yaw=-0.08, heel=18.0, mat=sil_m)

    s = light("Sun", "SUN", (30, 60, 7), 5.2, (1.0, 0.56, 0.26))
    aim(s, (0, 0, 0))
    s.data.angle = math.radians(3.5)
    f = light("SkyFill", "SUN", (0, 0, 12), 2.4, (0.58, 0.64, 0.92), rot=(math.radians(38), 0, math.radians(-35)))
    f.data.use_shadow = False
    k = light("Key", "SUN", (0, 0, 14), 1.6, (1.0, 0.68, 0.42), rot=(math.radians(58), 0, math.radians(-42)))
    k.data.use_shadow = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "sea_storm_agy.blend"))
    print("SET_OK sea_storm_agy")


# ----------------------------------------------------------------------------- deck_agy & deck_storm_agy
def _build_deck_common(storm: bool):
    reset()
    if storm:
        cloud_skydome("Sky_Storm", zenith=(0.07, 0.075, 0.15), horizon=(0.72, 0.28, 0.12),
                      cloud_col=(0.16, 0.13, 0.22), strength=0.88, cloud_mix=0.65)
        wave_ocean("Deck_Water", -2.0, deep_col=(0.02, 0.025, 0.05), crest_col=(0.06, 0.08, 0.11),
                   rough=0.12, wave_amp=0.20, speed=(0.02, 0.012, 0.0), foam=0.30, bump_str=0.60)
    else:
        cloud_skydome("SkyDome_Deck", zenith=(0.15, 0.36, 0.74), horizon=(0.66, 0.76, 0.88),
                      cloud_col=(0.95, 0.94, 0.90), strength=0.62, cloud_mix=0.40)
        wave_ocean("Deck_Water", -2.0, deep_col=(0.015, 0.07, 0.12), crest_col=(0.035, 0.15, 0.20),
                   rough=0.10, wave_amp=0.10, speed=(0.012, 0.007, 0.0), foam=0.18, bump_str=0.40)

    plank = plank_mat("DeckPlank", (0.20, 0.105, 0.045), (0.14, 0.068, 0.028), mortar=(0.025, 0.012, 0.006), scale=2.6, rough=0.52 if not storm else 0.22, bump=0.14)
    dark = worn("DeckDark", (0.095, 0.048, 0.020), 0.56, scale=10, bump=0.18)
    rope = worn("Rope", (0.56, 0.44, 0.26), 0.88, scale=30, bump=0.25)
    brass = worn("DeckBrass", (0.86, 0.64, 0.24), 0.24, 0.92, scale=16, bump=0.04)
    canvas = worn("SailCanvas", (0.86, 0.80, 0.66), 0.82, scale=6, bump=0.06)

    box("Deck", (0, -2.0, -0.1), (13.0, 10.0, 0.2), plank, bevel=0.01)
    # Far wooden rail & turned stanchion posts
    box("RailTop", (0, 2.55, 1.02), (10.5, 0.14, 0.12), dark, bevel=0.015)
    box("RailMid", (0, 2.55, 0.52), (10.5, 0.08, 0.07), dark, bevel=0.01)
    for x in range(-4, 5):
        cyl(f"Post{x}", (x, 2.55, 0), 0.045, 1.02, dark, verts=12)

    # OFF-CENTER MAIN MAST at (2.45, 2.05) — high furled/tapered sail & authentic diagonal rigging (NEVER a blank white rectangle over heads!)
    mx, my = 2.45, 2.05
    cyl("Mast", (mx, my, 0), 0.22, 9.2, dark, verts=20)
    yd = cyl("Yard", (mx, my, 5.4), 0.085, 6.2, dark, verts=14)
    yd.rotation_euler = (0, math.radians(90), math.radians(12))
    # High gracefully curved sail (starts cleanly at z = 3.55 m well above character heads, with yardarm & horizontal reef bands)
    bm = bmesh.new()
    rows = []
    for j in range(7):
        v = j / 6.0
        row = []
        for i in range(9):
            u = i / 8.0
            half_span = 2.1 + 0.55 * v  # authentic trapezoidal tall-ship sail taper!
            sx = mx + (u - 0.5) * 2.0 * half_span
            sz = 3.55 + 1.85 * v
            sy = my + 0.18 - 0.62 * math.sin(math.pi * v) * math.sin(math.pi * u)
            row.append(bm.verts.new((sx, sy, sz)))
        rows.append(row)
    for j in range(6):
        for i in range(8):
            f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
            f.smooth = True
    sm = bpy.data.meshes.new("CurvedSail")
    bm.to_mesh(sm)
    bm.free()
    so = bpy.data.objects.new("CurvedSail", sm)
    bpy.context.scene.collection.objects.link(so)
    so.data.materials.append(canvas)

    # Diagonal rigging shrouds/stays + ratlines for rich authentic tall-ship silhouette
    for sx, sy, ex, ey, ez in ((mx, my, 4.1, 2.55, 0.9), (mx, my, 3.4, 2.55, 0.9), (mx, my, 0.9, 2.55, 0.9), (mx, my, -2.6, 2.55, 0.9)):
        v0, v1 = Vector((sx, sy, 5.8)), Vector((ex, ey, ez))
        dv = v1 - v0
        c = cyl(f"Stay_{ex}_{ez}", tuple((v0 + v1) / 2), 0.016, dv.length, rope, verts=8)
        c.location = (v0 + v1) / 2
        c.rotation_euler = dv.to_track_quat("Z", "Y").to_euler()
        c.visible_shadow = False

    # Deck dressing on port/starboard edges (barrels, coiled rope, brass binnacle)
    cyl("Barrel1", (-2.25, 1.85, 0.0), 0.28, 0.78, dark, verts=16)
    cyl("Barrel2", (-1.85, 2.15, 0.0), 0.25, 0.68, dark, verts=16)
    for k in range(3):
        cyl(f"RopeCoil{k}", (1.55, 1.95, 0.01 + k * 0.03), 0.26 - k * 0.04, 0.032, rope, verts=18)
    box("Binnacle", (-1.95, 1.35, 0.45), (0.34, 0.34, 0.90), dark, bevel=0.015)
    cyl("BinnacleHood", (-1.95, 1.35, 0.90), 0.14, 0.20, brass, verts=16)

    if storm:
        # Warm brass storm lantern hanging on port post illuminating the lost navigators!
        box("LanternFrame", (-1.75, 1.45, 2.05), (0.18, 0.18, 0.28), brass, bevel=0.01)
        box("LanternGlow", (-1.75, 1.45, 2.05), (0.13, 0.13, 0.22),
            worn("LanternGlass", (1.0, 0.72, 0.30), 0.2, emit=((1.0, 0.66, 0.24), 10.0)), bevel=0).visible_shadow = False
        ll = light("StormLantern", "POINT", (-1.65, 1.20, 1.95), 240, (1.0, 0.64, 0.28), size=0.18)
        ll.data.use_shadow = False
        flicker(ll, 44, amp=0.12)

        s = light("Sun", "SUN", (30, 60, 7), 4.8, (1.0, 0.56, 0.26))
        aim(s, (0, 0, 0))
        f = light("SkyFill", "SUN", (0, 0, 12), 2.3, (0.62, 0.66, 0.95), rot=(math.radians(38), 0, math.radians(-35)))
        f.data.use_shadow = False
        k = light("Key", "SUN", (0, 0, 14), 1.5, (1.0, 0.68, 0.42), rot=(math.radians(58), 0, math.radians(-42)))
        k.data.use_shadow = False
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "deck_storm_agy.blend"))
        print("SET_OK deck_storm_agy")
    else:
        exterior_rig(key=4.6, fill=0.55, rim=0.75)
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "deck_agy.blend"))
        print("SET_OK deck_agy")


def build_deck_agy():
    _build_deck_common(storm=False)


def build_deck_storm_agy():
    _build_deck_common(storm=True)


BUILDERS = {
    "boardroom_agy": build_boardroom_agy,
    "workshop_agy": build_workshop_agy,
    "museum_agy": build_museum_agy,
    "sea_agy": build_sea_agy,
    "sea_storm_agy": build_sea_storm_agy,
    "deck_agy": build_deck_agy,
    "deck_storm_agy": build_deck_storm_agy,
}


def widest_x(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    mx = 0.0
    for o in bpy.data.objects:
        if o.type in {"MESH", "CURVE"}:
            xs = [(o.matrix_world @ Vector(c)).x for c in o.bound_box]
            mx = max(mx, max(xs) - min(xs))
    return mx


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = args or list(BUILDERS)
    for name in names:
        BUILDERS[name]()
    for name in names:
        w = widest_x(OUT / (name + ".blend"))
        print(f"MAX_X_WIDTH {name} {w:.1f} m (limit {MAX_X})")
        assert w <= MAX_X + 0.1, f"{name} exceeds MAX_X ({w} > {MAX_X})!"
