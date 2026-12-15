"""Episode 4 prop: a brass refractor on a wooden tripod (boardroom / palace dressing).

  blender -b --python studio/props/build_telescope.py

Pivot at the floor centre; the tube (1.2 m) rests on the tripod head at 1.3 m, objective toward +X, raised 8 degrees.
Lofted tube with two steps (draw tube -> main tube -> objective cell) plus a flared dew shield and brass bands.
Variant `telescope__base_*`: _tube, _bands, _saddle, _tripod, _head.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
from build_vasa import mat, reset  # noqa: E402
from vasa_geom import MB  # noqa: E402

LEN, HEAD_Z, PITCH, SEG = 1.2, 1.3, math.radians(8), 64
# (axial position 0..1 from the eyepiece end, radius, material of the band that ends here: 0 brass / 1 leather)
PROFILE = [(0.00, 0.016, 0), (0.07, 0.016, 0), (0.075, 0.024, 0), (0.12, 0.024, 0),        # eyepiece cap
           (0.125, 0.034, 0), (0.42, 0.034, 0),                                               # draw tube (step 1)
           (0.425, 0.047, 1), (0.50, 0.047, 1), (0.505, 0.043, 0), (0.88, 0.043, 0),          # main tube, leather grip
           (0.885, 0.050, 0), (0.93, 0.050, 0),                                               # step 2: objective cell
           (0.95, 0.056, 0), (1.00, 0.072, 0)]                                                # dew-shield flare


def tube(mb):
    rings = [[mb.bm.verts.new(Vector(((t - 0.5) * LEN, r * math.cos(2 * math.pi * k / SEG),
                                      r * math.sin(2 * math.pi * k / SEG)))) for k in range(SEG)]
             for t, r, _m in PROFILE]
    for (a, b), (_t, _r, mi) in zip(zip(rings, rings[1:]), PROFILE[1:]):
        for j in range(SEG):
            f = mb.bm.faces.new((a[j], a[(j + 1) % SEG], b[(j + 1) % SEG], b[j]))
            f.material_index, f.smooth = mi, True
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        mb.bm.faces.new(ring[::-1] if rev else ring)


def place(o):
    o.matrix_world = Matrix.Translation((0, 0, HEAD_Z + 0.075)) @ Matrix.Rotation(-PITCH, 4, "Y")


def main():
    reset()
    brass = mat("Brass", (0.78, 0.55, 0.20), 0.28, 1.0)
    leather = mat("Leather", (0.22, 0.10, 0.06), 0.7)
    wood = mat("TripodWood", (0.32, 0.18, 0.09), 0.6)
    mb = MB(brass, leather)
    tube(mb)
    place(mb.obj("telescope__base_tube"))
    bands = MB(brass)
    along_x = Matrix.Rotation(math.radians(90), 4, "Y")
    for tpos, r in ((0.30, 0.034), (0.62, 0.043), (0.80, 0.043), (0.97, 0.062)):
        bands.cone(Matrix.Translation(((tpos - 0.5) * LEN, 0, 0)) @ along_x, r + 0.005, r + 0.005, 0.014, 0, 64)
    place(bands.obj("telescope__base_bands"))
    sad = MB(wood)
    sad.box(Matrix.Translation((0.02, 0, -0.06)) @ Matrix.Diagonal((0.18, 0.05, 0.05, 1)))
    place(sad.obj("telescope__base_saddle"))
    # tripod: three splayed legs from the head to the floor with brass shoes
    tri = MB(wood, brass)
    head = Vector((0, 0, HEAD_Z))
    for k in range(3):
        a = math.radians(120 * k + 30)
        foot = Vector((0.52 * math.cos(a), 0.52 * math.sin(a), 0.0))
        top = head + Vector((0.04 * math.cos(a), 0.04 * math.sin(a), -0.03))
        tri.rod(foot, top, 0.022, 0, 16)
        tri.rod(foot, foot + Vector((0, 0, 0.07)), 0.027, 1, 16)
    tri.obj("telescope__base_tripod")
    hd = MB(brass, wood)
    hd.cone(Matrix.Translation((0, 0, HEAD_Z - 0.025)), 0.075, 0.06, 0.07, 0, 32)
    hd.cone(Matrix.Translation((0, 0, HEAD_Z + 0.02)), 0.045, 0.045, 0.03, 1, 32)
    hd.beam((0, -0.05, HEAD_Z + 0.05), (0, 0.05, HEAD_Z + 0.05), 0.03, 0.04, 0)
    hd.obj("telescope__base_head")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    obs = list(bpy.data.objects)
    faces = sum(len(o.evaluated_get(dg).data.polygons) for o in obs)
    lo = [round(min((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box), 2) for k in range(3)]
    hi = [round(max((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box), 2) for k in range(3)]
    print(f"TELESCOPE: {len(obs)} objects, {faces} faces, bbox {lo} .. {hi}")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "telescope.blend"))
    print("PROP_OK telescope")


main()
