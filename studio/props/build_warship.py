"""Episode 4 prop: a 1700s British ship of the line, the Vasa loft re-liveried (no gilding).

  blender -b --python studio/props/build_warship.py

Variants `warship__sails_*` (upright, full sail set) and `warship__heel_*` (same hull, storm canvas: topsails and
mizzen lateen struck, courses only). Axes and pivot are identical to props/vasa.blend (waterline centre, bow +X,
transom at x ~ -2.95) so the ep03 camera numbers transfer. Livery: black below the waterline, ochre / black / ochre
bands above it, black wales and gun ports, plain beakhead (no figurehead), plain transom (no statues, no carving),
red ensign on a staff at the stern. vasa.blend / vasa_geom.py are only imported, never written.
"""
from __future__ import annotations

import sys
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
import build_vasa as bv  # noqa: E402
from build_vasa import mat, u_samples, NU, NT  # noqa: E402
from vasa_geom import MB, TMAX, surf, mirror, trs  # noqa: E402


def livery_hull(prefix, mats):
    """Lofted planking with bands by height: [0] below waterline black-brown, ochre 0..0.49, black 0.49..0.98, ochre above."""
    black, ochre, under = mats
    mb = MB(under, ochre, black)
    ts = [TMAX * j / (NT - 1) for j in range(NT)]
    rows = []
    for u in u_samples(NU):
        stb = [surf(u, t) for t in ts]
        rows.append([mirror(p) for p in reversed(stb)] + stb)
    vs = mb.grid(rows)
    for f in mb.bm.faces:
        z = f.calc_center_median().z
        f.material_index = 0 if z < -0.01 else (1 if z < 0.49 else (2 if z < 0.98 else 1))
    for ring, outward in ((vs[0], -1), (vs[-1], 1)):
        f = mb.bm.faces.new(ring)
        f.normal_update()
        if f.normal.x * outward < 0:
            f.normal_flip()
        f.smooth = False
    return mb.obj(f"{prefix}_hull", recalc=False)


def ensign(prefix, red, white, blue, wood):
    """Staff on the poop and a red ensign streaming aft (-X)."""
    mb = MB(red, white, blue, wood)
    x0, z0, z1 = -2.80, 2.28, 3.05
    mb.rod((x0, 0, z0), (x0, 0, z1), 0.012, 3)
    mb.sphere(trs((x0, 0, z1 + 0.015)), 0.02, 3)
    mb.box(trs((x0 - 0.36, 0, z1 - 0.26), scale=(0.72, 0.012, 0.48)), 0)       # red field
    mb.box(trs((x0 - 0.11, 0.0035, z1 - 0.08), scale=(0.2, 0.014, 0.17)), 2)    # union canton (blue)
    mb.box(trs((x0 - 0.11, 0.004, z1 - 0.08), scale=(0.21, 0.016, 0.03)), 1)
    mb.box(trs((x0 - 0.11, 0.004, z1 - 0.08), scale=(0.03, 0.016, 0.18)), 1)
    return mb.obj(f"{prefix}_ensign")


def build_one(prefix, storm, m):
    black, ochre, under, deckm, mastm, canvas, iron, red, white, blue = m
    livery_hull(prefix, (black, ochre, under))
    bv.deck(prefix, deckm)
    bv.wales(prefix, black)
    bv.keel(prefix, black)
    bv.sterncastle(prefix, ochre, black)
    bv.quarter_galleries(prefix, ochre, black, black, False)
    bv.transom(prefix, ochre, black, black, True)          # wreck=True branch = plain board + dark frame, no statues
    bv.stern_gilt(prefix, black, black, True)
    bv.beakhead(prefix, ochre, black, black, True)         # no lion, no trailboard gilding
    bv.gun_ports(prefix, ochre, black, iron, False)
    bv.rails(prefix, black)
    bv.masts(prefix, mastm, canvas, with_sails=True)
    drop = ["_flag", "_portlions"]
    if storm:
        drop += [f"_sail{i}1" for i in range(3)] + ["_sail2lat", "_yard2lat"] + [f"_yard{i}1" for i in range(3)]
    for o in [o for o in bpy.data.objects if o.name.startswith(prefix) and any(o.name == prefix + s for s in drop)]:
        bpy.data.objects.remove(o, do_unlink=True)
    ensign(prefix, red, white, blue, mastm)


def main():
    bv.reset()
    m = (mat("WsBlack", (0.025, 0.025, 0.03), 0.5), mat("WsOchre", (0.50, 0.31, 0.06), 0.75),
         mat("WsUnder", (0.05, 0.035, 0.03), 0.7), mat("WsDeck", (0.28, 0.20, 0.12), 0.7),
         mat("WsMast", (0.20, 0.13, 0.07), 0.7), mat("WsSail", (0.86, 0.82, 0.70), 0.85),
         mat("WsIron", (0.03, 0.03, 0.035), 0.4, 0.6), mat("WsRed", (0.65, 0.04, 0.04), 0.7),
         mat("WsWhite", (0.9, 0.9, 0.88), 0.7), mat("WsBlue", (0.08, 0.12, 0.45), 0.7))
    build_one("warship__sails", False, m)
    build_one("warship__heel", True, m)
    dg = bpy.context.evaluated_depsgraph_get()
    for v in ("sails", "heel"):
        obs = [o for o in bpy.data.objects if o.name.startswith(f"warship__{v}_")]
        faces = sum(len(o.evaluated_get(dg).data.polygons) for o in obs if o.type == "MESH")
        lo = [round(min((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box), 2) for k in range(3)]
        hi = [round(max((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box), 2) for k in range(3)]
        print(f"WARSHIP {v}: {len(obs)} objects, {faces} faces, bbox {lo} .. {hi}")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "warship.blend"))
    print("PROP_OK warship")


main()
