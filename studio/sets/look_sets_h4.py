"""Look renders for one set: blender -b --python look_sets_h4.py -- <set> <outdir>
6 frames (1,400,800,1200,1600,1999), 25 % of 1080x1920, 8 samples, no ray trace, world/AgX as build_scene.py."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, r"C:\Users\riyan\qazi-reels\studio\scripts")
from blender_utils import configure_eevee_vertical  # noqa: E402

name, outdir = sys.argv[sys.argv.index("--") + 1:][:2]
CAMS = {  # MS: camera > aim, lens 50
    "boardroom": ((0.0, -4.6, 1.45), (0.0, 0.8, 1.15)),
    "workshop": ((-0.6, -3.1, 1.25), (-0.5, 0.2, 1.0)),
    "museum": ((-0.2, -3.0, 1.3), (0.0, 0.8, 1.2)),
    "sea": ((0.0, -4.0, 1.3), (0.0, 6.0, 1.6)),
    "sea_storm": ((0.0, -4.0, 1.3), (0.0, 6.0, 1.6)),
}
STAND = {"boardroom": (-0.8, 2.1), "workshop": (-0.7, -0.1), "museum": (-0.9, 0.0), "sea": (0.0, 0.0), "sea_storm": (0.0, 0.0)}
bpy.ops.wm.open_mainfile(filepath=str(Path(r"C:\Users\riyan\qazi-reels\studio\sets") / f"{name}.blend"))
sc = bpy.context.scene
configure_eevee_vertical(sc, fps=30, samples=8)
sc.render.resolution_percentage = 25
sc.render.image_settings.color_mode = "RGB"
exterior = any(o.name.startswith("SkyDome") for o in bpy.data.objects)
world = bpy.data.worlds.new("W")
world.use_nodes = True
sc.world = world
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.32, 0.48, 0.80, 1) if exterior else (0.02, 0.022, 0.03, 1)
bg.inputs["Strength"].default_value = 0.4 if exterior else 0.5
loc, tgt = CAMS[name]
cd = bpy.data.cameras.new("C")
cd.lens = 50
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
cam.location = loc
cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
# stand-in character: shadeless card 1.65 m tall, emission 1.15 like the real rigs
bpy.ops.mesh.primitive_plane_add(size=1, location=(STAND[name][0], STAND[name][1], 0.825))
p = bpy.context.active_object
p.scale = (0.6, 1.65, 1)
p.rotation_euler = (math.radians(90), 0, 0)
m = bpy.data.materials.new("Stand")
m.use_nodes = True
nt = m.node_tree
nt.nodes.clear()
o = nt.nodes.new("ShaderNodeOutputMaterial")
e = nt.nodes.new("ShaderNodeEmission")
e.inputs["Color"].default_value = (0.30, 0.20, 0.14, 1)
e.inputs["Strength"].default_value = 1.15
nt.links.new(e.outputs[0], o.inputs[0])
p.data.materials.append(m)
Path(outdir).mkdir(parents=True, exist_ok=True)
for fr in (1, 400, 800, 1200, 1600, 1999):
    sc.frame_set(fr)
    sc.render.filepath = str(Path(outdir) / f"frame_{fr:05d}.png")
    bpy.ops.render.render(write_still=True)
print("LOOK_OK", name)
