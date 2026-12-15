"""Review renders of one prop variant (warship / rocks / telescope): six views, contact sheet.

  blender -b --python props/vasa_turntable.py -- --prop warship --variant sails --sheet NAME.png [--views 0,1,2,3,4,5] [--samples 8]

Appends vasa__<variant>_* from props/vasa.blend into an empty scene (sun + sky-grey world), renders each view at
540x960 (1080x1920 at 50 %) into episodes/ep04-longitude-watch-claude/review/turntable_<variant>/ and builds the contact sheet
episodes/ep04-longitude-watch-claude/review/vasa_turntable_<variant>.png with the venv python (props/vasa_sheet.py).
"""
from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

STUDIO = Path(__file__).resolve().parent.parent
REVIEW = STUDIO / "episodes" / "ep04-longitude-watch-claude" / "review"
PY = STUDIO / ".venv" / "Scripts" / "python.exe"

# name, azimuth from +X (bow) toward -Y (the side the shotlist mostly sees), elevation, distance factor, lens
VIEWS = [
    ("3q_front", -40, 10, 1.0, 35),
    ("broadside", -90, 4, 1.0, 35),
    ("3q_aft", -145, 10, 0.95, 35),
    ("bow_on", 0, 6, 0.9, 35),
    ("stern_on", 180, 6, 0.9, 35),
    ("high_3q", -55, 38, 1.0, 35),
]


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--prop", default="warship")
    p.add_argument("--variant", default="sails")
    p.add_argument("--sheet", default="")
    p.add_argument("--floor", default="water")
    p.add_argument("--hero", action="store_true")
    p.add_argument("--views", default="0,1,2,3,4,5")
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--xraymix", type=float, default=None, help="set every XRayMix node (1 = glass hull)")
    p.add_argument("--tag", default="")
    return p.parse_args(a)


def setup(prop: str, variant: str, samples: int, floor: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    prefix = f"{prop}__{variant}_"
    with bpy.data.libraries.load(str(STUDIO / "props" / f"{prop}.blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith(prefix)]
    obs = [o for o in dst.objects if o is not None]
    for o in obs:
        sc.collection.objects.link(o)
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    sc.eevee.taa_render_samples = samples
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 50
    w = bpy.data.worlds.new("Sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.46, 0.52, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    sc.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(4)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-120))   # low sun from aft-port: catches the transom
    sc.collection.objects.link(sun)
    # a dull water plane so the waterline reads
    me = bpy.data.meshes.new("Water")
    me.from_pydata([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [], [(0, 1, 2, 3)])
    water = bpy.data.objects.new("Water", me)
    wm = bpy.data.materials.new("WaterMat")
    wm.use_nodes = True
    b = wm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.05, 0.11, 0.14, 1)
    b.inputs["Roughness"].default_value = 0.25
    me.materials.append(wm)
    if floor == "water":
        sc.collection.objects.link(water)
    if floor == "floor":
        wm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.3, 0.26, 1)
        wm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
        me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)]) if False else None
        sc.collection.objects.link(water)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.clip_end = 400
    sc.collection.objects.link(cam)
    sc.camera = cam
    bpy.context.view_layer.update()
    lo = Vector([min((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box) for k in range(3)])
    hi = Vector([max((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box) for k in range(3)])
    return sc, cam, lo, hi


def aim(cam, loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def main():
    a = args()
    sc, cam, lo, hi = setup(a.prop, a.variant, a.samples, a.floor)
    if a.xraymix is not None:
        for m in bpy.data.materials:
            n = m.node_tree.nodes.get("XRayMix") if m.node_tree else None
            if n:
                n.outputs[0].default_value = a.xraymix
    out = REVIEW / f"turntable_{a.prop}_{a.variant}{a.tag}"
    out.mkdir(parents=True, exist_ok=True)
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2
    files = []
    for idx in [int(i) for i in a.views.split(",") if i]:
        name, az, el, fac, lens = VIEWS[idx]
        cam.data.lens = lens
        hfov = 2 * math.atan(36 * 9 / 16 / 2 / lens)
        d = fac * radius / math.sin(hfov / 2) * 0.85
        az, el = math.radians(az), math.radians(el)
        loc = centre + d * Vector((math.cos(el) * math.cos(az), math.sin(el) * 0 + math.cos(el) * math.sin(az), math.sin(el)))
        aim(cam, loc, centre)
        f = out / f"{idx}_{name}.png"
        sc.render.filepath = str(f)
        bpy.ops.render.render(write_still=True)
        files.append(f)
    if a.hero:
        # hook frame: ~3 m from the transom, 3/4 from aft on the -Y quarter, looking up slightly at the carvings
        cam.data.lens = 28
        target = Vector((-2.95, 0, 1.6))
        az, el = math.radians(-150), math.radians(8)
        aim(cam, target + 3.0 * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))), target)
        f = out / "hero_closeup.png"
        sc.render.filepath = str(f)
        bpy.ops.render.render(write_still=True)
    if files and a.views == "0,1,2,3,4,5":
        sheet = REVIEW / (a.sheet or f"{a.prop}_turntable_{a.variant}.png")
        subprocess.run([str(PY), str(STUDIO / "props" / "prop_sheet.py"), str(sheet), f"{a.prop}:{a.variant}"] + [str(f) for f in files],
                       check=True)
    print("TURNTABLE_OK", a.variant)


if __name__ == "__main__":
    main()
