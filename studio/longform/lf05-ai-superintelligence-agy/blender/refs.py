"""Small reference stills of one sub-shot for the wrong-frame check. Called by 'render_3d.py refs', which holds the Blender queue slot.
  blender -b -P blender/refs.py -- shots_night s37b 1,61,119       480x270 -> out/refs/s37b/0001.tmp.png (render_3d.py renames them after its checks)
Same steps as shotlib.main; the settings are those of its 'low' preview."""
import importlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import kit, shotlib

module, sid, frames = sys.argv[sys.argv.index("--") + 1:]
importlib.import_module(module); s = shotlib.SHOTS[sid]; F = s["frames"]
kit.reset(); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, F
exp = s["fn"](kit.collection("shot"), F); shotlib._eevee()
os.makedirs(os.path.join(kit.EP, "out", "refs", sid), exist_ok=True)
for f in map(int, frames.split(",")):
    sc.frame_set(f); kit.render(os.path.join("..", "out", "refs", sid, f"{f:04d}.tmp"), 480, 270, 6, exp)
