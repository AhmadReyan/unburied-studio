"""Episode 4 upgraded hero prop (Antigravity): John Harrison's H4 marine watch (1759) + museum, open, h5, h3.

  blender -b --python studio/props/build_h4_agy.py        (-> studio/props/h4_agy.blend; textures packed)

Follows every geometry, pivot, scale, and naming convention of build_h4.py (`h4_agy__<variant>_<part>`) so
scripts/build_scene.py's `tick` and `open` tokens work identically.
Imports loft helpers directly from props/h4_geom.py (never modifies existing Claude files).
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT = Path(__file__).resolve().parent
STUDIO = OUT.parent
sys.path.insert(0, str(OUT))
from h4_geom import (BALANCE_C, CASE_RING, CRYSTAL, DIAL, HAND_Y, HINGE, LID, MB, PLATE_Y, WHEELS, annulus2d,  # noqa: E402
                     balance, bar2d, bow_path, circle, cyl_y, ear, finish, hand, hand_outline, hinge_knuckles, lathe,
                     pendant, pierced_annulus, planar_uv, prism2d, tube, wheel)

TEX = OUT / "h4_tex_agy"
PY = STUDIO / ".venv" / "Scripts" / "python.exe"
REST = {"h": (10 + 8 / 60 + 37 / 3600) * 30.0, "m": (8 + 37 / 60) * 6.0, "s": 37 * 6.0}
LID_OPEN = math.radians(-110)


# ---------------------------------------------------------------------------------------------- materials
def nodes(m):
    m.use_nodes = True
    return m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def mat(name, rgb, rough=0.5, metal=0.0, emit=None, sheen=None):
    m = bpy.data.materials.new(name)
    _, _, b = nodes(m)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen[0]
        if len(sheen) > 1:
            b.inputs["Sheen Tint"].default_value = sheen[1]
        if len(sheen) > 2:
            b.inputs["Sheen Roughness"].default_value = sheen[2]
    return m


def _silver_tree(m):
    """Build warm silver shading nodes (0.93, 0.865, 0.74) with fine/coarse wear, returning (n, l, b, rough_out, col_out)."""
    n, l, b = nodes(m)
    tc = n.new("ShaderNodeTexCoord")
    fine = n.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 220.0
    fine.inputs["Detail"].default_value = 6.0
    coarse = n.new("ShaderNodeTexNoise")
    coarse.inputs["Scale"].default_value = 60.0
    coarse.inputs["Detail"].default_value = 3.0
    l.new(tc.outputs["Object"], fine.inputs["Vector"])
    l.new(tc.outputs["Object"], coarse.inputs["Vector"])
    rough = n.new("ShaderNodeMapRange")
    rough.inputs["From Min"].default_value, rough.inputs["From Max"].default_value = 0.3, 0.7
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = 0.14, 0.20
    l.new(fine.outputs["Fac"], rough.inputs["Value"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.50, 0.82
    ramp.color_ramp.elements[0].color = (0.96, 0.93, 0.85, 1)
    ramp.color_ramp.elements[1].color = (0.88, 0.83, 0.73, 1)
    l.new(coarse.outputs["Fac"], ramp.inputs["Fac"])
    b.inputs["Metallic"].default_value = 1.0
    return n, l, b, rough.outputs["Result"], ramp.outputs["Color"]


def silver():
    m = bpy.data.materials.new("H4SilverAgy")
    _n, l, b, rough_out, col_out = _silver_tree(m)
    l.new(rough_out, b.inputs["Roughness"])
    l.new(col_out, b.inputs["Base Color"])
    return m


def silver_caseback():
    """Silver with subtle concentric engine-turned ring + crest relief from h4_back.png."""
    m = bpy.data.materials.new("H4SilverCasebackAgy")
    n, l, b, rough_out, col_out = _silver_tree(m)
    t = n.new("ShaderNodeTexImage")
    t.image = image("h4_back.png", "Non-Color")
    t.interpolation = "Cubic"
    # Subtle warm oxidized silver tint inside engraved guilloche & crest lines
    f_mul = n.new("ShaderNodeMath")
    f_mul.operation = "MULTIPLY"
    f_mul.inputs[1].default_value = 0.38
    l.new(t.outputs["Color"], f_mul.inputs[0])
    cmix = n.new("ShaderNodeMix")
    cmix.data_type = "RGBA"
    cmix.inputs[7].default_value = (0.72, 0.65, 0.54, 1)
    l.new(f_mul.outputs["Value"], cmix.inputs[0])
    l.new(col_out, cmix.inputs[6])
    l.new(cmix.outputs[2], b.inputs["Base Color"])
    # Subtle roughness boost inside engraved recesses
    rmix = n.new("ShaderNodeMix")
    rmix.data_type = "FLOAT"
    rmix.inputs[3].default_value = 0.30
    l.new(f_mul.outputs["Value"], rmix.inputs[0])
    l.new(rough_out, rmix.inputs[2])
    l.new(rmix.outputs[0], b.inputs["Roughness"])
    # Crisp subtle relief bump
    bump = n.new("ShaderNodeBump")
    bump.invert = True
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.00018
    l.new(t.outputs["Color"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def image(name, colorspace="sRGB"):
    img = bpy.data.images.load(str(TEX / name), check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def enamel(name, img_name):
    m = bpy.data.materials.new(name)
    n, l, b = nodes(m)
    t = n.new("ShaderNodeTexImage")
    t.image = image(img_name)
    t.interpolation = "Cubic"
    l.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.16
    return m


def gilt(engraved: bool):
    m = bpy.data.materials.new("H4GiltEngravedAgy" if engraved else "H4GiltAgy")
    n, l, b = nodes(m)
    b.inputs["Metallic"].default_value = 1.0
    base = (0.92, 0.66, 0.26) if engraved else (1.0, 0.82, 0.42)
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = 0.38 if engraved else 0.14
    if engraved:
        t = n.new("ShaderNodeTexImage")
        t.image = image("h4_plate.png", "Non-Color")
        mix = n.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*base, 1)
        mix.inputs[7].default_value = (0.10, 0.05, 0.012, 1)
        l.new(t.outputs["Color"], mix.inputs[0])
        l.new(mix.outputs[2], b.inputs["Base Color"])
        rr = n.new("ShaderNodeMapRange")
        rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.36, 0.72
        l.new(t.outputs["Color"], rr.inputs["Value"])
        l.new(rr.outputs["Result"], b.inputs["Roughness"])
        bump = n.new("ShaderNodeBump")
        bump.invert = True
        bump.inputs["Strength"].default_value = 0.65
        bump.inputs["Distance"].default_value = 0.0002
        l.new(t.outputs["Color"], bump.inputs["Height"])
        l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def glass(name, base_alpha=0.04, rim_alpha=0.55, rough=0.04, tint=(1.0, 0.93, 0.82, 1)):
    """Thin glass without ray tracing: transparent + glossy, mixed by a facing weight."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = base_alpha, rim_alpha
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy") if "ShaderNodeBsdfGlossy" in dir(bpy.types) else nt.nodes.new("ShaderNodeBsdfAnisotropic")
    gl.inputs["Roughness"].default_value = rough
    gl.inputs["Color"].default_value = tint
    if "Anisotropy" in gl.inputs:
        gl.inputs["Anisotropy"].default_value = 0.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    else:
        m.blend_method = "BLEND"
    m.use_backface_culling = False
    return m


def mahogany_wood(name, dark_rgb=(0.038, 0.018, 0.010), light_rgb=(0.072, 0.032, 0.015), rough_lo=0.34, rough_hi=0.46):
    """Procedural dark grained mahogany wood with stretched Noise grain."""
    m = bpy.data.materials.new(name)
    n, l, b = nodes(m)
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 6.0, 6.0)
    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 55.0
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.65
    nz.inputs["Distortion"].default_value = 1.4
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.28, 0.76
    ramp.color_ramp.elements[0].color = (*dark_rgb, 1)
    ramp.color_ramp.elements[1].color = (*light_rgb, 1)
    mr = n.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.25, 0.78
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = rough_lo, rough_hi
    bmp = n.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.06
    bmp.inputs["Distance"].default_value = 0.001
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    l.new(mp.outputs["Vector"], nz.inputs["Vector"])
    l.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    l.new(nz.outputs["Fac"], mr.inputs["Value"])
    l.new(nz.outputs["Fac"], bmp.inputs["Height"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    l.new(mr.outputs["Result"], b.inputs["Roughness"])
    l.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def brushed_brass(name="H3BrushedBrassAgy"):
    """Brushed patinated brass with directional Noise streak variation (Roughness 0.24..0.38)."""
    m = bpy.data.materials.new(name)
    n, l, b = nodes(m)
    b.inputs["Metallic"].default_value = 1.0
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (16.0, 16.0, 2.2)
    streak = n.new("ShaderNodeTexNoise")
    streak.inputs["Scale"].default_value = 48.0
    streak.inputs["Detail"].default_value = 7.0
    streak.inputs["Roughness"].default_value = 0.6
    patina = n.new("ShaderNodeTexNoise")
    patina.inputs["Scale"].default_value = 12.0
    patina.inputs["Detail"].default_value = 4.0
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.25, 0.78
    ramp.color_ramp.elements[0].color = (0.68, 0.46, 0.16, 1)    # patinated warm bronze-brass
    ramp.color_ramp.elements[1].color = (0.95, 0.70, 0.28, 1)    # bright brushed gold-brass
    mr = n.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.25, 0.75
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.18, 0.30
    bmp = n.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.045
    bmp.inputs["Distance"].default_value = 0.0005
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    l.new(mp.outputs["Vector"], streak.inputs["Vector"])
    l.new(tc.outputs["Object"], patina.inputs["Vector"])
    l.new(patina.outputs["Fac"], ramp.inputs["Fac"])
    l.new(streak.outputs["Fac"], mr.inputs["Value"])
    l.new(streak.outputs["Fac"], bmp.inputs["Height"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    l.new(mr.outputs["Result"], b.inputs["Roughness"])
    l.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def label_mat():
    """Dark patinated bronze plaque with crisp gold serif typography (matte anti-glare finish)."""
    m = bpy.data.materials.new("H4LabelAgy")
    n, l, b = nodes(m)
    t = n.new("ShaderNodeTexImage")
    t.image = image("h4_label.png")
    t.interpolation = "Cubic"
    l.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.12
    b.inputs["Roughness"].default_value = 0.64
    b.inputs["Specular IOR Level"].default_value = 0.28
    return m


class Mats:
    def __init__(self):
        self.silver = silver()
        self.silver_back = silver_caseback()
        self.enamel = enamel("H4EnamelAgy", "h4_dial.png")
        self.enamel_plain = enamel("H4EnamelPlainAgy", "h4_dial_plain.png")
        self.blued = mat("H4BluedSteelAgy", (0.045, 0.13, 0.46), 0.16, 0.92)
        self.gilt_eng = gilt(True)
        self.gilt = gilt(False)
        self.steel = mat("H4SteelAgy", (0.78, 0.79, 0.80), 0.12, 1.0)
        self.ruby = mat("H4PalletGlintAgy", (0.92, 0.03, 0.05), 0.06, 0.0, emit=((1.0, 0.08, 0.08), 4.5))
        self.glass = glass("H4CrystalAgy", base_alpha=0.03, rim_alpha=0.62, rough=0.03)
        self.dome = glass("H4DomeGlassAgy", base_alpha=0.02, rim_alpha=0.34, rough=0.035, tint=(0.98, 0.95, 0.90, 1))
        self.plinth = mahogany_wood("H4PlinthMahoganyAgy", (0.038, 0.018, 0.010), (0.068, 0.030, 0.015), 0.34, 0.45)
        self.brass_trim = mat("H4MuseumBrassAgy", (0.86, 0.62, 0.25), 0.22, 1.0)
        self.velvet = mat(
            "H4VelvetAgy", (0.055, 0.004, 0.007), rough=0.90, metal=0.0,
            sheen=(0.22, (0.35, 0.05, 0.07, 1.0), 0.55),
        )
        self.label = label_mat()
        self.brass = brushed_brass()
        self.h3wood = mahogany_wood("H3MahoganyAgy", (0.042, 0.019, 0.010), (0.092, 0.040, 0.019), 0.34, 0.48)


# ---------------------------------------------------------------------------------------------- watch assembly
def watch(p, M: Mats, dial_mat, lid_name="caseback", lid_angle=0.0):
    """Case, bow, dial, crystal, hands and the engine-turned caseback (named _lid in `open`)."""
    obs = []
    mb = MB(M.silver)
    lathe(mb, CASE_RING, 0, closed=True)
    ear(mb, 0)
    pendant(mb, 0)
    hinge_knuckles(mb, 0, [(-9.0, -4.6), (4.6, 9.0)])
    obs.append(finish(mb, f"{p}_case"))
    bv = obs[-1].modifiers.new("Bevel", "BEVEL")
    bv.width, bv.segments, bv.limit_method, bv.angle_limit, bv.harden_normals = 0.00018, 2, "ANGLE", math.radians(50), True

    mb = MB(M.silver)
    tube(mb, bow_path(), 2.05, 1.6, 0, seg=16)
    obs.append(finish(mb, f"{p}_bow", pivot=(0, 4.5, 68.0)))

    mb = MB(dial_mat)
    lathe(mb, DIAL, 0, seg=160)
    planar_uv(mb, 0, 51.2)
    obs.append(finish(mb, f"{p}_dial"))

    mb = MB(M.glass)
    lathe(mb, CRYSTAL, 0, seg=160)
    o = finish(mb, f"{p}_crystal", recalc=False)
    o.visible_shadow = False
    obs.append(o)

    for k in ("h", "m", "s"):
        mb = MB(M.blued)
        hand(mb, k)
        y = sum(HAND_Y[k]) / 2
        o = finish(mb, f"{p}_hand_{k}", pivot=(0, y, 0), bevel=0.12)
        o.rotation_euler.y = math.radians(REST[k])
        obs.append(o)

    mb = MB(M.silver, M.silver_back)
    lathe(mb, LID, 0)
    bmesh.ops.recalc_face_normals(mb.bm, faces=list(mb.bm.faces))
    uv = mb.bm.loops.layers.uv.verify()
    for f in mb.bm.faces:
        c_face = f.calc_center_median()
        if f.normal.y > 0.35 and math.hypot(c_face.x, c_face.z) < 58.6:
            f.material_index = 1
            for lp in f.loops:
                lp[uv].uv = (-lp.vert.co.x / 112.0 + 0.5, lp.vert.co.z / 112.0 + 0.5)
        else:
            for lp in f.loops:
                lp[uv].uv = (0.05, 0.05)
    hinge_knuckles(mb, 0, [(-4.2, 4.2)])
    o = finish(mb, f"{p}_{lid_name}", pivot=tuple(HINGE), recalc=False)
    o.rotation_euler.x = lid_angle
    obs.append(o)
    return obs


def movement(p, M: Mats):
    """Gilt movement under the back lid + blued-steel spiral hairspring + gold jewel chaton rings on the ruby pallets."""
    obs = []
    bx, bz = BALANCE_C
    mb = MB(M.gilt_eng, M.gilt, M.blued, M.steel)
    lathe(mb, [(0.0, 11.0), (58.2, 11.0), (58.2, 12.6), (57.8, PLATE_Y), (0.0, PLATE_Y)], 0, seg=128)
    planar_uv(mb, 0, 58.0, flip_x=True)
    pierced_annulus(mb, (bx, bz), 23.6, 31.0, 17.0, 18.3, 1)
    a = math.radians(-35)
    ux, uz = math.sin(a), math.cos(a)
    bar2d(mb, (bx - 24.5 * ux, bz - 24.5 * uz), (bx + 24.5 * ux, bz + 24.5 * uz), 6.0, 17.0, 18.3, 1)
    cyl_y(mb, bx, bz, 4.2, 17.0, 18.5, 1, 32)
    # Central endstone + gold chaton bezel ring
    annulus2d(mb, circle(3.0, 24), circle(2.35, 24), 18.4, 18.85, 1, (bx, bz))
    cyl_y(mb, bx, bz, 2.35, 18.5, 18.9, 3, 24)
    for k in range(3):
        t = math.radians(30 + 120 * k)
        cyl_y(mb, bx + 27.3 * math.sin(t), bz + 27.3 * math.cos(t), 1.5, PLATE_Y, 17.0, 1, 12)
        cyl_y(mb, bx + 27.3 * math.sin(t), bz + 27.3 * math.cos(t), 1.25, 18.3, 18.8, 2, 16)
    for name, ((wx, wz), r, _n) in WHEELS.items():
        bar2d(mb, (wx - r * 0.6, wz + r * 0.95), (wx + r * 0.2, wz - r * 0.25), 3.2, 15.9, 16.9, 1)
        cyl_y(mb, wx - r * 0.6, wz + r * 0.95, 1.1, 16.9, 17.2, 2, 14)
    for x, z in ((44.0, -14.0), (-46.0, -22.0), (30.0, -44.0), (-20.0, 44.0), (42.0, 30.0), (-48.0, 26.0)):
        cyl_y(mb, x, z, 1.4, PLATE_Y, PLATE_Y + 0.5, 2, 16)

    # Blued-steel Archimedean spiral hairspring around BALANCE_C at y = 16.6 mm, pinned to a stud on the cock bar
    turns = 4.5
    n_seg = 220
    r_in, r_out = 3.3, 12.6
    end_ang = math.atan2(uz, ux)
    start_ang = end_ang - turns * 2.0 * math.pi
    spiral_pts = []
    for i in range(n_seg + 1):
        t = i / n_seg
        ang = start_ang + t * (end_ang - start_ang)
        rr = r_in + (r_out - r_in) * t
        spiral_pts.append(Vector((bx + rr * math.cos(ang), 16.6, bz + rr * math.sin(ang))))
    tube(mb, spiral_pts, 0.22, 0.30, mi=2, seg=12)
    # Collet ring around the balance staff + outer stud pinned under the cock bar
    annulus2d(mb, circle(3.55, 24), circle(3.02, 24), 16.35, 16.90, 2, (bx, bz))
    cyl_y(mb, bx + r_out * ux, bz + r_out * uz, 0.9, 16.25, 17.25, 2, 14)
    obs.append(finish(mb, f"{p}_movement", bevel=0.15))

    mb = MB(M.steel, M.gilt)
    balance(mb, 0, 1)
    for v in mb.bm.verts:
        v.co.x += bx
        v.co.z += bz
    obs.append(finish(mb, f"{p}_balance", pivot=(bx, 15.8, bz), bevel=0.15))

    for name, ((wx, wz), r, n) in WHEELS.items():
        mb = MB(M.gilt)
        wheel(mb, r, n, 0, 14.0, 14.8, crossings=4 if r > 8 else 3, pointed=name == "wheel_3")
        for v in mb.bm.verts:
            v.co.x += wx
            v.co.z += wz
        obs.append(finish(mb, f"{p}_{name}", pivot=(wx, 14.4, wz), bevel=0.1))

    # Diamond ruby pallets with polished gold jewel chaton rings
    mb = MB(M.ruby, M.gilt)
    for s in (-1, 1):
        px = bx + s * 5.2 * uz
        pz = bz - s * 5.2 * ux
        mb.sphere(Matrix.Translation((px, 18.55, pz)), 0.92, 0, 14, 10)
        # Polished gold chaton bezel setting around each ruby pallet
        lathe(mb, [(0.86, 18.25), (1.58, 18.25), (1.58, 18.52), (1.36, 18.72), (0.90, 18.72), (0.86, 18.50)],
              1, seg=28, closed=True, axis="Y", centre=(px, 0.0, pz))
    obs.append(finish(mb, f"{p}_pallets", bevel=0.06))
    return obs


def _sculpted_velvet_saddle(mb: MB, yc: float, mi: int):
    """Sculpted beveled curved-top deep-burgundy velvet saddle cradling the lower rim of the watch."""
    nx = 25
    nu = 16
    rows = []
    for ix in range(nx):
        fx = ix / (nx - 1) * 2.0 - 1.0  # -1..1
        x = fx * 38.0
        # End taper toward the plinth deck at the left/right flanks
        end_fade = max(0.0, 1.0 - (abs(fx) ** 4.2))
        # Watch bottom rim height (0.4 mm clearance at x=0, rising along the curve of the case)
        z_rim = -math.sqrt(max(0.0, 62.65 ** 2 - min(abs(x), 36.0) ** 2))
        z_saddle = -76.0 + (z_rim + 76.0) * (0.38 + 0.62 * end_fade)
        half_y = 18.5 * (0.72 + 0.28 * end_fade)
        col = []
        for iu in range(nu):
            fu = iu / (nu - 1)
            ang = math.pi * fu  # 0 (front base) .. pi (back base)
            cy_rel = -math.cos(ang) * half_y
            # Cross-section profile: cushioned front/back bolsters + concave saddle cradle in the center
            arch = math.sin(ang) ** 0.55
            bolster = 2.6 * (math.sin(ang * 2.0) ** 2) * end_fade
            z = -76.0 + (z_saddle + 76.0) * arch + bolster
            col.append(Vector((x, yc + cy_rel, z)))
        rows.append(col)

    vs = [[mb.bm.verts.new(p) for p in col] for col in rows]
    fs = []
    for ix in range(nx - 1):
        for iu in range(nu - 1):
            f = mb.bm.faces.new((vs[ix][iu], vs[ix + 1][iu], vs[ix + 1][iu + 1], vs[ix][iu + 1]))
            f.material_index, f.smooth = mi, True
            fs.append(f)
    # Close front/back base & side caps cleanly
    for ix in (0, nx - 1):
        cap = vs[ix] if ix == 0 else list(reversed(vs[ix]))
        f = mb.bm.faces.new(cap)
        f.material_index, f.smooth = mi, True
    base_loop = [vs[ix][0] for ix in range(nx)] + [vs[ix][-1] for ix in reversed(range(nx))]
    fb = mb.bm.faces.new(base_loop)
    fb.material_index, fb.smooth = mi, False


def museum_dressing(p, M: Mats):
    obs = []
    yc = 9.0
    # Low-glare museum dome glass
    mb = MB(M.dome)
    lathe(mb, [(0.0, 142.0), (40.0, 138.5), (70.0, 126.0), (88.0, 104.0), (94.0, 78.0), (95.0, 40.0), (95.0, -75.5)],
          0, seg=96, axis="Z", centre=(0, yc, 0))
    o = finish(mb, f"{p}_dome", recalc=False)
    o.visible_shadow = False
    obs.append(o)

    # Small turned brass top finial knop crowning the glass dome
    mb = MB(M.brass_trim)
    lathe(mb, [(0.0, 141.4), (7.6, 141.4), (7.6, 142.8), (5.5, 143.6), (3.0, 144.8), (5.6, 146.8),
               (5.2, 148.5), (2.4, 150.0), (0.0, 151.0)], 0, seg=40, axis="Z", centre=(0, yc, 0))
    obs.append(finish(mb, f"{p}_finial"))

    # Grained dark mahogany plinth + brass trim fillet + brass dome collar + sculpted velvet saddle
    mb = MB(M.plinth, M.brass_trim, M.velvet)
    mb.box(Matrix.Translation((0, yc, -139.0)) @ Matrix.Diagonal((240.0, 180.0, 14.0, 1)), 0)     # lower plinth molding
    mb.box(Matrix.Translation((0, yc, -130.5)) @ Matrix.Diagonal((232.0, 172.0, 3.2, 1)), 1)      # brass trim fillet
    mb.box(Matrix.Translation((0, yc, -106.5)) @ Matrix.Diagonal((224.0, 164.0, 45.0, 1)), 0)     # mahogany main body
    mb.box(Matrix.Translation((0, yc, -80.0)) @ Matrix.Diagonal((234.0, 174.0, 8.0, 1)), 0)       # upper mahogany deck
    mb.box(Matrix.Translation((0, yc, -75.8)) @ Matrix.Diagonal((226.0, 166.0, 0.8, 1)), 0)       # mahogany inner top
    lathe(mb, [(93.0, -76.0), (99.5, -76.0), (99.5, -72.8), (96.2, -71.2), (93.0, -71.2), (93.0, -76.0)],
          1, seg=96, closed=True, axis="Z", centre=(0, yc, 0))                                    # open brass dome ring
    _sculpted_velvet_saddle(mb, yc, 2)
    obs.append(finish(mb, f"{p}_plinth", bevel=1.0))

    # Brass-rimmed museum plaque slightly angled upward, clearing upper plinth overhang cleanly
    mb = MB(M.label, M.brass_trim)
    w, h = 98.0, 35.0
    rim = 3.0
    prism2d(mb, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], -0.4, 0.4, 0)
    uv = mb.bm.loops.layers.uv.verify()
    for f in mb.bm.faces:
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x / w + 0.5, lp.vert.co.z / h + 0.5)
    annulus2d(mb, [(-w / 2 - rim, -h / 2 - rim), (w / 2 + rim, -h / 2 - rim), (w / 2 + rim, h / 2 + rim), (-w / 2 - rim, h / 2 + rim)],
              [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], -1.4, 1.4, 1)
    mb.box(Matrix.Translation((0, 1.0, 0)) @ Matrix.Diagonal((w + 2 * rim, 1.4, h + 2 * rim, 1)), 1)
    tilt_m = Matrix.Translation((0, yc - 87.2, -108.5)) @ Euler((math.radians(-10.0), 0.0, 0.0)).to_matrix().to_4x4()
    bmesh.ops.transform(mb.bm, matrix=tilt_m, verts=list(mb.bm.verts))
    obs.append(finish(mb, f"{p}_label", bevel=0.5))
    return obs


# ---------------------------------------------------------------------------------------------- H3 sea clock (open skeletal)
def _turned_pillar(mb: MB, x: float, y: float, z0: float, z1: float, mi: int):
    """Turned brass corner pillar with base, mid-deck, and upper collars plus urn finial."""
    lathe(mb, [
        (0.0, z0), (13.0, z0), (13.0, z0 + 6.0), (10.5, z0 + 9.0), (11.5, z0 + 13.0), (8.0, z0 + 16.0),
        (7.2, z0 + 22.0), (7.2, 304.0),
        (10.5, 307.0), (11.8, 312.0), (11.8, 324.0), (10.5, 329.0), (7.2, 332.0),
        (7.2, z1 - 20.0), (10.5, z1 - 16.0), (11.8, z1 - 10.0), (11.8, z1 + 2.0),
        (8.5, z1 + 6.0), (11.0, z1 + 10.0), (6.5, z1 + 15.0), (3.0, z1 + 18.0), (0.0, z1 + 20.0),
    ], mi, seg=24, axis="Z", centre=(x, y, 0))


def _fusee_drum(mb: MB, x: float, y: float, z_bot: float, z_top: float, mi_brass: int, mi_steel: int, mi_gilt: int):
    """Grooved conical brushed-brass fusee drum with toothed gilt great-wheel base and steel arbor."""
    lathe(mb, [(0.0, z_bot), (28.0, z_bot), (28.0, z_bot + 7.5), (24.0, z_bot + 9.5), (0.0, z_bot + 9.5)],
          mi_gilt, seg=28, axis="Z", centre=(x, y, 0))
    prof = [(0.0, z_bot + 9.5), (23.0, z_bot + 9.5)]
    n_grooves = 8
    for k in range(n_grooves):
        f0 = k / n_grooves
        f1 = (k + 0.52) / n_grooves
        f2 = (k + 1.0) / n_grooves
        z_a = z_bot + 10.5 + f0 * (z_top - z_bot - 16.5)
        z_b = z_bot + 10.5 + f1 * (z_top - z_bot - 16.5)
        z_c = z_bot + 10.5 + f2 * (z_top - z_bot - 16.5)
        r_a = 22.5 - 11.5 * (f0 ** 0.85)
        r_c = 22.5 - 11.5 * (f2 ** 0.85)
        prof.extend([(r_a, z_a), (r_a - 2.6, z_b), (r_c, z_c)])
    prof.extend([(11.5, z_top - 4.0), (13.0, z_top), (0.0, z_top)])
    lathe(mb, prof, mi_brass, seg=28, axis="Z", centre=(x, y, 0))
    # Rear brass mainspring barrel coupled behind the fusee
    lathe(mb, [(0.0, z_bot + 14.0), (20.0, z_bot + 14.0), (20.0, z_top - 14.0), (0.0, z_top - 14.0)],
          mi_brass, seg=28, axis="Z", centre=(x, y + 66.0, 0))
    # Steel winding arbor running vertically through the fusee drum
    lathe(mb, [(0.0, z_bot - 18.0), (3.4, z_bot - 18.0), (3.4, z_top + 18.0), (0.0, z_top + 18.0)],
          mi_steel, seg=14, axis="Z", centre=(x, y, 0))


def h3(M: Mats):
    """H3 sea clock (1757): open hollow skeletal brass clockwork, gridiron rods, twin fusees, 5 meshed wheels."""
    p = "h4_agy__h3"

    def box(mb, c, s, mi=0):
        mb.box(Matrix.Translation(c) @ Matrix.Diagonal((*s, 1)), mi)

    obs = []
    # Grained dark mahogany stepped base (z = 0..40 mm) with thin perimeter brass fillet so mahogany floor shows inside
    mb = MB(M.h3wood, M.brass)
    box(mb, (0, 0, 13), (390, 290, 26), 0)
    box(mb, (0, 0, 32), (372, 272, 12), 0)
    box(mb, (0, 0, 38.5), (344, 244, 3.0), 0)   # rich dark mahogany base floor inside frame
    for sy in (-1, 1):
        box(mb, (0, sy * 124, 39.2), (356, 8, 2.5), 1)
    for sx in (-1, 1):
        box(mb, (sx * 174, 0, 39.2), (8, 256, 2.5), 1)
    obs.append(finish(mb, f"{p}_base", bevel=2.5, segs=1))

    # Open skeletal brass frame (NO solid back plate; NO solid front wall blocking the fusees!)
    mb = MB(M.brass, M.steel, M.gilt)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _turned_pillar(mb, sx * 163, sy * 113, 40.0, 580.0, 0)
    for z in (48, 318, 578):
        for sy in (-1, 1):
            box(mb, (0, sy * 113, z), (316, 11, 13), 0)
        for sx in (-1, 1):
            box(mb, (sx * 163, 0, z), (11, 216, 13), 0)

    # Lower skeletal movement frame: cross-bridges + circular dial plate + beveled brass bezel ring around dial
    box(mb, (0, -116, 180), (326, 7, 14), 0)        # slim horizontal dial carrier bar
    box(mb, (0, -116, 180), (14, 7, 264), 0)        # slim vertical dial carrier bar
    for sx in (-1, 1):
        box(mb, (sx * 108, -18, 72), (62, 18, 8), 0)    # lower fusee step brackets
        box(mb, (sx * 108, -18, 232), (62, 18, 8), 0)   # upper fusee step brackets
        box(mb, (sx * 108, 45, 152), (10, 128, 10), 0)  # fusee side tie bars back to rear rail
        _fusee_drum(mb, sx * 108, -18, 78, 224, 0, 1, 2)
    # Circular brass backing disc behind the dial + beveled brass bezel ring framing the dial
    cyl_y(mb, 0, 180, 77.5, -119, -114, 0, 64)
    lathe(mb, [(73.5, -125.5), (76.0, -125.5), (79.5, -124.0), (82.5, -121.0), (82.5, -115.0),
               (75.5, -115.0), (73.5, -119.0)], 2, seg=72, closed=True, axis="Y", centre=(0, 0, 180))

    # Upper open skeletal clockwork supports (slender front balance cock pillars + rear movement uprights)
    for sx in (-1, 1):
        box(mb, (sx * 85, -76, 386), (11, 9, 136), 0)    # front balance arbor stanchions (z = 318..454)
        cyl_y(mb, sx * 85, 445, 4.0, -78, 114, 1, 14)    # steel balance arbors
        box(mb, (sx * 85, 110, 448), (11, 9, 260), 0)    # slender rear movement pillars (open space behind balances!)
    box(mb, (0, 110, 445), (322, 9, 12), 0)              # slender rear arbor tie bar (NO giant slab!)

    # 4 vertical gridiron temperature-compensation steel/brass rods in upper back (y = 65..85)
    for x, mi_rod in ((-36.0, 2), (-12.0, 1), (12.0, 2), (36.0, 1)):
        lathe(mb, [(0.0, 324.0), (3.6, 324.0), (3.6, 574.0), (0.0, 574.0)], mi_rod, seg=14, axis="Z", centre=(x, 75.0, 0.0))
    for z_grid, mi_bar in ((334.0, 0), (415.0, 1), (495.0, 0), (564.0, 1)):
        box(mb, (0, 75, z_grid), (92, 16, 7), mi_bar)    # horizontal gridiron cross-bridges (y = 67..83)

    # Movement suspension struts & steel arbors for the 5 meshed train wheels (y = -10..+90)
    H3_WHEELS = (
        ("wheel_1", (0, 478), 46, 48),
        ("wheel_2", (0, 396), 38, 40),
        ("wheel_3", (54, 362), 28, 30),
        ("wheel_4", (-54, 362), 28, 30),
        ("wheel_5", (54, 304), 32, 34),
    )
    box(mb, (0, -8, 396), (12, 8, 178), 0)               # front central train bridge
    box(mb, (0, 54, 396), (12, 8, 178), 0)               # rear central train bridge
    box(mb, (54, -8, 333), (10, 8, 110), 0)              # right train bridge (supports wheel_3 & wheel_5)
    box(mb, (54, 54, 333), (10, 8, 110), 0)
    box(mb, (-54, -8, 362), (10, 8, 86), 0)              # left train bridge
    box(mb, (-54, 54, 362), (10, 8, 86), 0)
    for _wn, (wx, wz), _wr, _wt in H3_WHEELS:
        cyl_y(mb, wx, wz, 3.2, -10, 58, 1, 14)
    obs.append(finish(mb, f"{p}_frame", bevel=1.2, segs=1))

    # Front dial & blued steel hands (exact pivots & REST)
    mb = MB(M.enamel_plain)
    prism2d(mb, circle(74, 64), -123, -119, 0, (0, 180))
    planar_uv(mb, 0, 74, centre=(0, 180))
    obs.append(finish(mb, f"{p}_dial", bevel=1.0))

    for k, sc in (("h", 2.0), ("m", 1.9)):
        mb = MB(M.blued)
        prism2d(mb, [(x * sc, z * sc) for x, z in hand_outline(k)], -126 + (k == "m") * -1.5, -124.5 + (k == "m") * -1.5, 0, (0, 180))
        cyl_y(mb, 0, 180, 5.0, -128.5, -123, 0, 16)
        o = finish(mb, f"{p}_hand_{k}", pivot=(0, -125, 180), bevel=0.4)
        o.rotation_euler.y = math.radians(REST[k])
        obs.append(o)

    # Counter-swinging balances (exact pivots)
    for name, x, ph in (("balance", -85, 0.0), ("balance2", 85, math.pi / 4)):
        mb = MB(M.brass)
        annulus2d(mb, circle(80, 48), circle(71, 48), -64, -56)
        for k in range(4):
            a = ph + k * math.pi / 2
            bar2d(mb, (0, 0), (72 * math.sin(a), 72 * math.cos(a)), 7, -63, -57)
        cyl_y(mb, 0, 0, 11, -66, -54, 0, 16)
        for v in mb.bm.verts:
            v.co.x += x
            v.co.z += 445
        obs.append(finish(mb, f"{p}_{name}", pivot=(x, -60, 445), bevel=1.0))

    mb = MB(M.steel)
    bar2d(mb, (-85, 525), (85, 365), 2.5, -69, -67)
    bar2d(mb, (-85, 365), (85, 525), 2.5, -71, -69)
    obs.append(finish(mb, f"{p}_links"))

    # 5 meshed train wheels visible in the frame (wheel_1/2/3 keep build_scene names + wheel_4/5)
    for name, (x, z), r, n in H3_WHEELS:
        mb = MB(M.gilt)
        wheel(mb, r, n, 0, 20, 26, crossings=4 if r >= 32 else 3)
        for v in mb.bm.verts:
            v.co.x += x
            v.co.z += z
        obs.append(finish(mb, f"{p}_{name}", pivot=(x, 23, z), bevel=0.25))
    return obs


# ---------------------------------------------------------------------------------------------- report / main
def report():
    dg = bpy.context.evaluated_depsgraph_get()
    rows = {}
    for v in ("closed", "open", "h5", "museum", "h3"):
        obs = [o for o in bpy.data.objects if o.name.startswith(f"h4_agy__{v}_")]
        faces = sum(len(o.evaluated_get(dg).data.polygons) for o in obs if o.type == "MESH")
        lo = [min((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box) for k in range(3)]
        hi = [max((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box) for k in range(3)]
        rows[v] = faces
        print(f"H4_AGY {v}: {len(obs)} objects, {faces} faces, bbox {[round(a, 4) for a in lo]} .. {[round(a, 4) for a in hi]}")
        print("   parts:", ", ".join(sorted(o.name.split('__', 1)[1].split('_', 1)[1] for o in obs)))
    return rows


def set_motion_props():
    """Custom properties read by scripts/build_scene.py for the `tick` and `open` scene tokens."""
    n = {"tick": 0, "open": 0}
    for o in bpy.data.objects:
        if not o.name.startswith("h4_agy__"):
            continue
        part = o.name.split("__", 1)[1].split("_", 1)[1]
        if part in ("hand_h", "hand_m", "hand_s", "balance", "balance2", "wheel_1", "wheel_2", "wheel_3", "wheel_4", "wheel_5"):
            o["tick_axis"] = "Y"
            o["tick_dir"] = -1 if part in ("wheel_2", "balance2", "wheel_4") else 1
            n["tick"] += 1
        elif part == "lid":
            o["open_axis"] = "X"
            n["open"] += 1
    print(f"MOTION_PROPS tick={n['tick']} open={n['open']}")


def build():
    subprocess.run([str(PY), str(OUT / "h4_textures_agy.py"), str(TEX)], check=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = Mats()
    watch("h4_agy__closed", M, M.enamel)
    watch("h4_agy__open", M, M.enamel, lid_name="lid", lid_angle=LID_OPEN)
    movement("h4_agy__open", M)
    watch("h4_agy__h5", M, M.enamel_plain)
    watch("h4_agy__museum", M, M.enamel)
    museum_dressing("h4_agy__museum", M)
    h3(M)
    set_motion_props()
    report()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "h4_agy.blend"), compress=True)
    print("PROP_OK h4_agy")


if __name__ == "__main__":
    build()
