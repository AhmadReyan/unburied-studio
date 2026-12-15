"""Episode 4 upgraded prop (Antigravity): brass refractor on walnut tripod (`telescope_agy.blend`).

  blender -b --python studio/props/build_telescope_agy.py  (-> studio/props/telescope_agy.blend)

Same scale & pivot as build_telescope.py (pivot at floor centre, tube 1.2 m on tripod head at 1.3 m,
objective toward +X raised 8 deg). Never touches existing Claude files.
Upgrades:
- Brushed patinated brass (Noise streak roughness 0.18..0.34).
- Stitched leather barrel wrap (pebbled leather grain + physical stitched seam & collar thread beads).
- Dark walnut wood tripod legs with brass spreader brace, leg sleeves, clevis lugs, and turned brass shoes.
- Hollowed dew-shield interior baffle with recessed convex dark blue-tinted optical glass objective & eyepiece lenses.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
from build_vasa import mat, reset  # noqa: E402
from vasa_geom import MB  # noqa: E402

LEN, HEAD_Z, PITCH, SEG = 1.2, 1.3, math.radians(8), 64

# (axial t in [0,1] from eyepiece, radius, material index ending this segment: 0=brass, 1=leather, 2=baffle_black)
PROFILE = [
    (0.008, 0.011, 2), (0.002, 0.012, 0), (0.000, 0.017, 0), (0.070, 0.017, 0),   # eyepiece cup + rim
    (0.075, 0.025, 0), (0.120, 0.025, 0),                                          # eyepiece collar
    (0.125, 0.034, 0), (0.420, 0.034, 0),                                          # draw tube (step 1)
    (0.425, 0.047, 1), (0.580, 0.047, 1),                                          # stitched leather barrel wrap
    (0.585, 0.043, 0), (0.880, 0.043, 0),                                          # main brass barrel
    (0.885, 0.051, 0), (0.930, 0.051, 0),                                          # step 2: objective cell
    (0.950, 0.057, 0), (1.000, 0.072, 0),                                          # dew-shield outer flare
    (1.000, 0.066, 0), (0.950, 0.052, 0), (0.932, 0.049, 0), (0.900, 0.046, 2),   # hollow inner dew-shield & black baffle
]


def brushed_brass_mat():
    """Warm brushed brass with directional Noise streak variation."""
    m = bpy.data.materials.new("BrassAgy")
    m.use_nodes = True
    nt = m.node_tree
    n, L = nt.nodes, nt.links.new
    b = n["Principled BSDF"]
    b.inputs["Metallic"].default_value = 1.0

    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (3.5, 28.0, 28.0)
    L(tc.outputs["Object"], mp.inputs["Vector"])

    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 32.0
    nz.inputs["Detail"].default_value = 7.0
    nz.inputs["Roughness"].default_value = 0.6
    L(mp.outputs["Vector"], nz.inputs["Vector"])

    patina = n.new("ShaderNodeTexNoise")
    patina.inputs["Scale"].default_value = 6.0
    patina.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], patina.inputs["Vector"])

    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.25, 0.78
    ramp.color_ramp.elements[0].color = (0.64, 0.43, 0.14, 1)
    ramp.color_ramp.elements[1].color = (0.84, 0.60, 0.23, 1)
    L(patina.outputs["Fac"], ramp.inputs["Fac"])
    L(ramp.outputs["Color"], b.inputs["Base Color"])

    mr = n.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.25, 0.75
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.18, 0.34
    L(nz.outputs["Fac"], mr.inputs["Value"])
    L(mr.outputs["Result"], b.inputs["Roughness"])

    bmp = n.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.04
    bmp.inputs["Distance"].default_value = 0.001
    L(nz.outputs["Fac"], bmp.inputs["Height"])
    L(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def leather_wrap_mat():
    """Pebbled dark chestnut leather grip material."""
    m = bpy.data.materials.new("LeatherAgy")
    m.use_nodes = True
    nt = m.node_tree
    n, L = nt.nodes, nt.links.new
    b = n["Principled BSDF"]

    tc = n.new("ShaderNodeTexCoord")
    vor = n.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 140.0
    L(tc.outputs["Object"], vor.inputs["Vector"])

    wear = n.new("ShaderNodeTexNoise")
    wear.inputs["Scale"].default_value = 12.0
    wear.inputs["Detail"].default_value = 5.0
    L(tc.outputs["Object"], wear.inputs["Vector"])

    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.25, 0.75
    ramp.color_ramp.elements[0].color = (0.10, 0.038, 0.018, 1)
    ramp.color_ramp.elements[1].color = (0.19, 0.075, 0.036, 1)
    L(wear.outputs["Fac"], ramp.inputs["Fac"])
    L(ramp.outputs["Color"], b.inputs["Base Color"])

    mr = n.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.48, 0.68
    L(wear.outputs["Fac"], mr.inputs["Value"])
    L(mr.outputs["Result"], b.inputs["Roughness"])

    bmp = n.new("ShaderNodeBump")
    bmp.invert = True
    bmp.inputs["Strength"].default_value = 0.14
    bmp.inputs["Distance"].default_value = 0.0015
    L(vor.outputs["Distance"], bmp.inputs["Height"])
    L(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def walnut_wood_mat():
    """Dark figured walnut wood with stretched wood grain."""
    m = bpy.data.materials.new("WalnutWoodAgy")
    m.use_nodes = True
    nt = m.node_tree
    n, L = nt.nodes, nt.links.new
    b = n["Principled BSDF"]

    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 6.0, 1.0)
    L(tc.outputs["Object"], mp.inputs["Vector"])

    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 26.0
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.65
    nz.inputs["Distortion"].default_value = 1.3
    L(mp.outputs["Vector"], nz.inputs["Vector"])

    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.26, 0.78
    ramp.color_ramp.elements[0].color = (0.11, 0.050, 0.022, 1)
    ramp.color_ramp.elements[1].color = (0.24, 0.120, 0.055, 1)
    L(nz.outputs["Fac"], ramp.inputs["Fac"])
    L(ramp.outputs["Color"], b.inputs["Base Color"])

    mr = n.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.36, 0.54
    L(nz.outputs["Fac"], mr.inputs["Value"])
    L(mr.outputs["Result"], b.inputs["Roughness"])

    bmp = n.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.07
    bmp.inputs["Distance"].default_value = 0.002
    L(nz.outputs["Fac"], bmp.inputs["Height"])
    L(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def optical_glass_mat():
    """Dark blue-tinted anti-reflective coated optical objective glass."""
    m = bpy.data.materials.new("OpticalGlassAgy")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.012, 0.055, 0.22, 1)
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["IOR"].default_value = 1.52
    b.inputs["Specular IOR Level"].default_value = 0.85
    b.inputs["Specular Tint"].default_value = (0.45, 0.72, 1.0, 1.0)
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.03
    b.inputs["Coat IOR"].default_value = 1.60
    b.inputs["Coat Tint"].default_value = (0.30, 0.65, 1.0, 1.0)
    b.inputs["Emission Color"].default_value = (0.015, 0.06, 0.20, 1.0)
    b.inputs["Emission Strength"].default_value = 0.14
    return m


def _convex_lens(mb: MB, x_center: float, r: float, bulge: float, mi: int, seg: int = 48):
    """Build a gently convex optical glass disc facing +X (or -X if bulge < 0) inside the tube."""
    rings_n = 5
    rings = []
    for ir in range(1, rings_n + 1):
        fr = ir / rings_n
        rr = r * fr
        xx = x_center + bulge * (1.0 - fr * fr)
        rings.append([mb.bm.verts.new((xx, rr * math.cos(2 * math.pi * k / seg), rr * math.sin(2 * math.pi * k / seg)))
                      for k in range(seg)])
    pole = mb.bm.verts.new((x_center + bulge, 0.0, 0.0))
    fs = []
    for k in range(seg):
        kn = (k + 1) % seg
        fs.append(mb.bm.faces.new((pole, rings[0][k], rings[0][kn])))
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            kn = (k + 1) % seg
            fs.append(mb.bm.faces.new((a[k], b[k], b[kn], a[kn])))
    for f in fs:
        f.material_index, f.smooth = mi, True


def _collar_ring(mb: MB, x_center: float, r_in: float, r_out: float, width: float, mi: int = 0, seg: int = 64):
    """Hollow open-bore brass collar ring along X (never plugs the interior of the barrel or dew shield)."""
    x0, x1 = x_center - width / 2.0, x_center + width / 2.0
    pts = [(x0, r_in), (x0, r_out), (x1, r_out), (x1, r_in)]
    rings = [[mb.bm.verts.new((xx, rr * math.cos(2 * math.pi * k / seg), rr * math.sin(2 * math.pi * k / seg)))
              for k in range(seg)] for xx, rr in pts]
    for idx in range(len(rings)):
        a, b = rings[idx], rings[(idx + 1) % len(rings)]
        for k in range(seg):
            kn = (k + 1) % seg
            f = mb.bm.faces.new((a[k], a[kn], b[kn], b[k]))
            f.material_index, f.smooth = mi, True


def tube(mb):
    """Lofted brass/leather barrel with hollowed dew shield, black baffle, optical lenses, and physical leather stitches."""
    rings = [[mb.bm.verts.new(Vector(((t - 0.5) * LEN, r * math.cos(2 * math.pi * k / SEG),
                                      r * math.sin(2 * math.pi * k / SEG)))) for k in range(SEG)]
             for t, r, _m in PROFILE]
    for (a, b), (_t, _r, mi) in zip(zip(rings, rings[1:]), PROFILE[1:]):
        for j in range(SEG):
            f = mb.bm.faces.new((a[j], a[(j + 1) % SEG], b[(j + 1) % SEG], b[j]))
            f.material_index, f.smooth = mi, True
    # Close inner baffle & eyepiece inner cavity
    for ring, rev, mi in ((rings[0], True, 2), (rings[-1], False, 2)):
        f = mb.bm.faces.new(ring[::-1] if rev else ring)
        f.material_index, f.smooth = mi, False

    # Recessed dark blue-tinted optical glass objective lens + small eyepiece lens (mi = 3)
    _convex_lens(mb, (0.934 - 0.5) * LEN, 0.0495, 0.0095, mi=3, seg=48)
    _convex_lens(mb, (0.005 - 0.5) * LEN, 0.0115, -0.0025, mi=3, seg=32)

    # Physical stitched leather seam beads around both wrap ends and along the underside seam (mi = 4)
    r_stitch = 0.0472
    for t_ring in (0.431, 0.574):
        x_s = (t_ring - 0.5) * LEN
        for k in range(0, 36, 2):
            a0 = 2.0 * math.pi * k / 36
            a1 = 2.0 * math.pi * (k + 1.1) / 36
            p0 = Vector((x_s, r_stitch * math.cos(a0), r_stitch * math.sin(a0)))
            p1 = Vector((x_s, r_stitch * math.cos(a1), r_stitch * math.sin(a1)))
            mb.rod(p0, p1, 0.0009, mi=4, seg=6)
    # Twin-row longitudinal saddle stitch along the bottom of the leather wrap (-Z)
    for y_off in (-0.0032, 0.0032):
        z_s = -math.sqrt(r_stitch ** 2 - y_off ** 2)
        for k in range(14):
            t0 = 0.436 + k * 0.0095
            t1 = t0 + 0.0055
            mb.rod(Vector(((t0 - 0.5) * LEN, y_off, z_s)), Vector(((t1 - 0.5) * LEN, y_off, z_s)), 0.0009, mi=4, seg=6)


def place(o):
    o.matrix_world = Matrix.Translation((0, 0, HEAD_Z + 0.075)) @ Matrix.Rotation(-PITCH, 4, "Y")


def main():
    reset()
    brass = brushed_brass_mat()
    leather = leather_wrap_mat()
    wood = walnut_wood_mat()
    baffle = mat("OpticalBaffleAgy", (0.008, 0.008, 0.010), 0.95)
    lens = optical_glass_mat()
    thread = mat("LeatherThreadAgy", (0.62, 0.48, 0.28), 0.80)

    mb = MB(brass, leather, baffle, lens, thread)
    tube(mb)
    place(mb.obj("telescope_agy__base_tube"))

    bands = MB(brass)
    for tpos, r, w in ((0.30, 0.034, 0.014), (0.422, 0.047, 0.010), (0.583, 0.047, 0.010),
                       (0.72, 0.043, 0.014), (0.86, 0.043, 0.014), (0.97, 0.062, 0.014)):
        _collar_ring(bands, (tpos - 0.5) * LEN, r - 0.001, r + 0.0045, w, 0, 64)
    place(bands.obj("telescope_agy__base_bands"))

    sad = MB(wood, brass)
    sad.box(Matrix.Translation((0.02, 0, -0.06)) @ Matrix.Diagonal((0.19, 0.052, 0.048, 1)), 0)
    for dx in (-0.065, 0.105):
        _collar_ring(sad, dx, 0.042, 0.0468, 0.012, 1, 48)
    place(sad.obj("telescope_agy__base_saddle"))

    # Walnut wood tripod legs with brass shoes, leg collars, and central brass spreader brace
    tri = MB(wood, brass)
    head = Vector((0, 0, HEAD_Z))
    spreader_z = 0.50
    hub_r = 0.042
    tri.cone(Matrix.Translation((0, 0, spreader_z)), hub_r, hub_r, 0.022, 1, 24)
    tri.cone(Matrix.Translation((0, 0, spreader_z - 0.018)), 0.014, 0.008, 0.024, 1, 16)
    for k in range(3):
        a = math.radians(120 * k + 30)
        foot = Vector((0.52 * math.cos(a), 0.52 * math.sin(a), 0.008))
        top = head + Vector((0.04 * math.cos(a), 0.04 * math.sin(a), -0.03))
        d_leg = top - foot
        q = d_leg.normalized().to_track_quat("Z", "Y" if abs(d_leg.normalized().y) < 0.9 else "X")
        m_leg = Matrix.Translation((foot + top) / 2) @ q.to_matrix().to_4x4()
        tri.cone(m_leg, 0.017, 0.024, d_leg.length, 0, 16)
        shoe_top = foot.lerp(top, 0.07)
        tri.rod(foot, shoe_top, 0.021, 1, 16)
        tri.rod(foot.lerp(top, 0.068), foot.lerp(top, 0.082), 0.024, 1, 16)
        # Level brass foot pad resting cleanly at z = 0
        tri.cone(Matrix.Translation((foot.x, foot.y, 0.005)), 0.020, 0.018, 0.010, 1, 16)
        tri.rod(foot.lerp(top, 0.95), top, 0.027, 1, 16)
        brace_pt = foot.lerp(top, 0.42)
        tri.rod(foot.lerp(top, 0.40), foot.lerp(top, 0.44), 0.025, 1, 16)
        hub_pt = Vector((hub_r * math.cos(a), hub_r * math.sin(a), spreader_z))
        tri.beam(hub_pt, brace_pt, 0.014, 0.010, mi=1)
    tri.obj("telescope_agy__base_tripod")

    hd = MB(brass, wood)
    hd.cone(Matrix.Translation((0, 0, HEAD_Z - 0.025)), 0.075, 0.06, 0.07, 0, 32)
    hd.cone(Matrix.Translation((0, 0, HEAD_Z + 0.02)), 0.045, 0.045, 0.03, 1, 32)
    hd.beam((0, -0.05, HEAD_Z + 0.05), (0, 0.05, HEAD_Z + 0.05), 0.03, 0.04, 0)
    hd.obj("telescope_agy__base_head")

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    obs = list(bpy.data.objects)
    faces = sum(len(o.evaluated_get(dg).data.polygons) for o in obs)
    lo = [round(min((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box), 3) for k in range(3)]
    hi = [round(max((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box), 3) for k in range(3)]
    print(f"TELESCOPE_AGY: {len(obs)} objects, {faces} faces, bbox {lo} .. {hi}")
    print("   parts:", ", ".join(sorted(o.name.split('__', 1)[1].split('_', 1)[1] for o in obs)))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "telescope_agy.blend"), compress=True)
    print("PROP_OK telescope_agy")


if __name__ == "__main__":
    main()
