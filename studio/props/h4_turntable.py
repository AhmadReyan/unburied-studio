"""Review renders of one H4 variant: six views (+ optional hero close-up of the dial) and a contact sheet.

  blender -b --python props/h4_turntable.py -- --variant closed [--hero] [--views 0,1,2,3,4,5] [--samples 8]
  blender -b --python props/h4_turntable.py -- --variant closed --bluecheck      (sky-lit B-R over the prop mask)

Appends h4__<variant>_* from props/h4.blend into an empty scene (sun + grey-blue sky world, AgX look from
scripts/blender_utils.py, no ray tracing), renders each view at 540x960 (1080x1920 at 50 %) into
episodes/ep04-longitude-watch-claude/review/h4_turntable_<variant>/ and builds the sheet
review/h4_turntable_<variant>.png. --hero renders review/h4_hero_closeup.png: the dial filling ~60 % of the
portrait frame width under a candle-warm key on a dark wood table.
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
sys.path.insert(0, str(STUDIO / "scripts"))
from blender_utils import configure_eevee_vertical  # noqa: E402

SKY = (0.42, 0.46, 0.52)
# name, azimuth from +X toward -Y (-90 = straight at the dial), elevation, distance factor, lens
VIEWS = [
    ("front", -90, 4, 0.95, 50),
    ("3q_front", -52, 14, 1.0, 50),
    ("side", -4, 6, 1.0, 50),
    ("3q_back", 128, 16, 1.0, 50),
    ("back", 90, 5, 0.95, 50),
    ("high_3q", -125, 42, 1.0, 50),
]
SHEET = r"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
out, label, files = Path(sys.argv[1]), sys.argv[2], [Path(f) for f in sys.argv[3:]]
ims = [Image.open(f).convert("RGB") for f in files]
w, h = ims[0].size
cols = 3
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, h * rows + 40), (20, 20, 22))
d = ImageDraw.Draw(sheet)
d.text((10, 12), label, fill=(230, 230, 230))
for i, (im, f) in enumerate(zip(ims, files)):
    x, y = (i % cols) * w, (i // cols) * h + 40
    sheet.paste(im, (x, y))
    d.text((x + 8, y + 8), f.stem, fill=(255, 255, 0))
sheet.save(out)
print("SHEET", out)
"""


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--variant", default="closed")
    p.add_argument("--hero", action="store_true")
    p.add_argument("--views", default="0,1,2,3,4,5")
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--bluecheck", action="store_true")
    p.add_argument("--tag", default="")
    return p.parse_args(a)


def world(sc, rgb, strength):
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*rgb, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = strength
    sc.world = w


def studio_world(sc):
    """Review world: a soft vertical gradient (warm-grey floor, grey-blue horizon, bright zenith) so metal has
    something to reflect; the plain SKY colour is its horizon. (The B-R check uses the plain sky instead.)"""
    w = bpy.data.worlds.new("StudioWorld")
    w.use_nodes = True
    nt = w.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.30, (0.10, 0.09, 0.08, 1)
    els[1].position, els[1].color = 0.95, (1.05, 1.05, 1.05, 1)
    mid = els.new(0.52)
    mid.color = (*SKY, 1)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.0, 1.0
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Background"].inputs["Color"])
    nt.nodes["Background"].inputs["Strength"].default_value = 0.9
    sc.world = w


def setup(variant: str, samples: int):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    prefix = f"h4__{variant}_"
    with bpy.data.libraries.load(str(STUDIO / "props" / "h4.blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith(prefix)]
    obs = [o for o in dst.objects if o is not None]
    for o in obs:
        sc.collection.objects.link(o)
    configure_eevee_vertical(sc, samples=samples)
    sc.render.resolution_percentage = 50
    studio_world(sc)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(4)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))     # from front-left, above
    sc.collection.objects.link(sun)
    back = bpy.data.objects.new("BackSun", bpy.data.lights.new("BackSun", "SUN"))
    back.data.energy = 2.0
    back.data.angle = math.radians(6)
    back.rotation_euler = (math.radians(-55), 0, math.radians(25))   # from behind-right, above: lights the movement
    sc.collection.objects.link(back)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.clip_start, cam.data.clip_end = 0.01, 50
    sc.collection.objects.link(cam)
    sc.camera = cam
    bpy.context.view_layer.update()
    lo = Vector([min((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box) for k in range(3)])
    hi = Vector([max((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box) for k in range(3)])
    return sc, cam, sun, obs, lo, hi


def aim(cam, loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def view_loc(centre, d, az, el):
    az, el = math.radians(az), math.radians(el)
    return centre + d * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))


def hero(sc, cam, sun, out: Path):
    """Candle-lit ECU: dial ~60 % of the frame width, warm key from upper left, dark warm world, wood table."""
    world(sc, (0.030, 0.020, 0.012), 1.0)
    sun.hide_render = True
    bpy.data.objects["BackSun"].hide_render = True
    key = bpy.data.objects.new("Candle", bpy.data.lights.new("Candle", "AREA"))
    key.data.color = (1.0, 0.62, 0.30)
    key.data.energy = 10.0
    key.data.size = 0.06
    key.location = (-0.20, -0.26, 0.16)
    key.rotation_euler = (Vector((0, 0, 0)) - key.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(key)
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA"))
    fill.data.color = (1.0, 0.80, 0.60)
    fill.data.energy = 0.6
    fill.data.size = 0.3
    fill.location = (0.35, -0.30, 0.05)
    fill.rotation_euler = (Vector((0, 0, 0)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(fill)
    me = bpy.data.meshes.new("Table")
    me.from_pydata([(-2, -2, -0.0625), (2, -2, -0.0625), (2, 2, -0.0625), (-2, 2, -0.0625)], [], [(0, 1, 2, 3)])
    table = bpy.data.objects.new("Table", me)
    tm = bpy.data.materials.new("TableWood")
    tm.use_nodes = True
    tm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.07, 0.035, 0.016, 1)
    tm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.75
    me.materials.append(tm)
    sc.collection.objects.link(table)
    lens = 85.0
    cam.data.lens = lens
    half_w = 36 * 9 / 16 / 2                                 # sensor fit AUTO: 36 mm along the 1920 side
    d = (0.102 / 0.60 / 2) / (half_w / lens)
    target = Vector((0, 0, 0.004))
    aim(cam, view_loc(target, d, -82, 7), target)
    sc.render.resolution_percentage = 50
    sc.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)


def bluecheck(sc, cam, sun, lo, hi):
    """Plain blue-ish sky (strength 1) + white sun; prop alpha mask; mean(B) - mean(R) on the display-referred PNG."""
    import numpy as np
    world(sc, SKY, 1.0)
    sc.render.film_transparent = True
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2
    res = {}
    for tag, sun_on in (("sky+sun", True), ("sky_only", False)):
        sun.hide_render = not sun_on
        bpy.data.objects["BackSun"].hide_render = True
        vals = []
        for name, az, el, fac, lens in VIEWS[:3]:
            cam.data.lens = lens
            hfov = 2 * math.atan(36 * 9 / 16 / 2 / lens)
            aim(cam, view_loc(centre, fac * radius / math.sin(hfov / 2) * 0.85, az, el), centre)
            f = REVIEW / f"h4_bluecheck_{tag}_{name}.png"
            sc.render.filepath = str(f)
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(str(f))
            px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
            m = px[:, 3] > 0.5
            vals.append(float(px[m, 2].mean() - px[m, 0].mean()) * 255)
        res[tag] = vals
        print(f"BLUECHECK {tag}: B-R (0-255 scale) per view front/3q/side = {[round(v, 2) for v in vals]} "
              f"mean {sum(vals) / len(vals):.2f}")
    return res


def main():
    a = args()
    sc, cam, sun, obs, lo, hi = setup(a.variant, a.samples)
    REVIEW.mkdir(parents=True, exist_ok=True)
    if a.bluecheck:
        bluecheck(sc, cam, sun, lo, hi)
        return
    out = REVIEW / f"h4_turntable_{a.variant}{a.tag}"
    out.mkdir(parents=True, exist_ok=True)
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2
    files = []
    for idx in [int(i) for i in a.views.split(",") if i]:
        name, az, el, fac, lens = VIEWS[idx]
        cam.data.lens = lens
        hfov = 2 * math.atan(36 * 9 / 16 / 2 / lens)
        aim(cam, view_loc(centre, fac * radius / math.sin(hfov / 2) * 0.85, az, el), centre)
        f = out / f"{idx}_{name}.png"
        sc.render.filepath = str(f)
        bpy.ops.render.render(write_still=True)
        files.append(f)
    if files and a.views == "0,1,2,3,4,5":
        sheet = REVIEW / f"h4_turntable_{a.variant}{a.tag}.png"
        subprocess.run([str(PY), "-c", SHEET, str(sheet), f"h4:{a.variant}"] + [str(f) for f in files], check=True)
    if a.hero:
        hero(sc, cam, sun, REVIEW / f"h4_hero_closeup{a.tag}.png")
    print("TURNTABLE_OK", a.variant)


if __name__ == "__main__":
    main()
