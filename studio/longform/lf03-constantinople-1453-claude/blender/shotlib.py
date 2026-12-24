"""Shared harness for every LF03 3D shot. Owner: the main session. Do not edit; report problems.

A shot file:
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from shotlib import *
    @shot("s01a", row="s01", at=0, frames=60)      # at = frames after the row starts (shots_raw.json)
    def s01a(c, F):                                # c = collection, F = frame count; frames run 1..F
        exp = look("low_sun", az=300); ...build, crowd...
        cam_move([(1, loc, target), (F, loc, target)], lens=35)
        return exp                                 # the view exposure
    if __name__ == "__main__": main()

Run (always through the queue):
    run_blender.py blender/shots_x.py list
    run_blender.py blender/shots_x.py still s01a 1,30,60       960x540 -> review/shots/s01a_0001.png
    run_blender.py blender/shots_x.py time  s01a 30            one 1080p frame, prints seconds
    run_blender.py blender/shots_x.py low   s01a               480x270, every 2nd frame -> out/low/s01a.mp4 (preview only)
    run_blender.py blender/shots_x.py anim  s01a [first last]  1080p final -> out/frames/s01a/0001.png (resumable)
"""
import json, math, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V
import kit
import build_soldiers as S
kit.HAZE_DIST = 4200.0
SHOTS = {}
__all__ = ["shot", "main", "look", "cam_move", "ease", "smoke", "torches", "V", "kit", "S", "math", "bpy", "linear"]


def shot(id, row, at, frames):
    def deco(fn): SHOTS[id] = dict(fn=fn, row=row, at=at, frames=frames); return fn
    return deco


def linear(ob):
    import build_ships
    for fc in build_ships._fcurves(ob.animation_data.action):
        for k in fc.keyframe_points: k.interpolation = "LINEAR"


def ease(u):
    u = max(0., min(1., u)); return .5 * u + .5 * (u * u * (3 - 2 * u))


def cam_move(keys, lens=35):
    """keys: [(frame, location, target)] or [(frame, location, target, lens)]; eased, keyed on every frame, never stationary."""
    c = kit.camera(keys[0][1], keys[0][2], lens); c.rotation_mode = "QUATERNION"; prev = None
    for f in range(int(keys[0][0]), int(keys[-1][0]) + 1):
        p, q_ = next(p for p in zip(keys, keys[1:]) if f <= p[1][0])
        u = ease((f - p[0]) / (q_[0] - p[0])); loc = V(p[1]).lerp(V(q_[1]), u); tgt = V(p[2]).lerp(V(q_[2]), u)
        q = (tgt - loc).to_track_quat("-Z", "Y")
        if prev: q.make_compatible(prev)
        prev = q; c.location, c.rotation_quaternion = loc, q
        c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_quaternion", frame=f)
        if len(p) > 3:
            c.data.lens = p[3] + (q_[3] - p[3]) * u; c.data.keyframe_insert("lens", frame=f)
    return c


LOOKS = {  # sun elev, strength, colour, sky strength, exposure, sky tint (multiplies the ramp)
    "low_sun": (15, 5.2, (1., .76, .50), .62, .25, None),
    "day":     (30, 4.6, (1., .90, .76), .80, .10, None),
    "dawn":    (6, 3.2, (1., .60, .36), .50, .40, (1., .84, .80)),
    "predawn": (28, .30, (.55, .68, 1.), .16, 1.0, (.45, .62, 1.)),     # moon-blue fill, faint sky
    "night":   (38, .34, (.50, .64, 1.), .05, 1.05, (.35, .50, 1.)),
}


def look(name, az=300, elev=None, **over):
    """Lighting preset; az = where the sun or moon stands (270 = Ottoman side, 90 = over the city). Returns exposure."""
    e, st, col, sky, exp, tint = LOOKS[name]
    kit.lighting(sun_elev=e if elev is None else elev, sun_az=az, strength=over.get("strength", st), sky=over.get("sky", sky), warm=over.get("color", col))
    if tint:
        r = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "VALTORGB")
        for k in r.color_ramp.elements: k.color = [k.color[i] * tint[i] for i in range(3)] + [1]
    return over.get("exposure", exp)


def smoke(coll, puffs, cam_from, F, color=(.60, .53, .46), glow=.62):
    """Soft drifting smoke cards facing cam_from. puffs: (x, y, z, size, drift_x m/s, density[, first_frame])."""
    m = bpy.data.materials.new("smoke"); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m)
    tc = n("ShaderNodeTexCoord").outputs["UV"]; info = n("ShaderNodeObjectInfo")
    t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30*0.10"
    w = n.math("ADD", n.math("MULTIPLY", info.outputs["Random"], 40.), t.outputs[0])
    nz = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=tc, W=w, Scale=2.6, Detail=6.0, Roughness=.58).outputs[0]
    d = n("ShaderNodeVectorMath", props={"operation": "DISTANCE"}, i0=tc, i1=(.5, .5, 0)).outputs["Value"]
    a = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(d, .5, .08), n.ramp(nz, .36, .70)), info.outputs["Alpha"])
    e = n("ShaderNodeEmission", Color=(*color, 1), Strength=glow)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=a, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0])
    me = _card(m)
    for x, y, z, size, dx, dens, *f0 in puffs:
        o = bpy.data.objects.new("smoke", me); coll.objects.link(o); o.visible_shadow = False; o.color = (1, 1, 1, dens)
        o.rotation_euler = (V(cam_from) - V((x, y, z))).to_track_quat("Z", "Y").to_euler(); b = f0[0] if f0 else 1
        for f, k in ((b, 0.), (F, max(0, F - b) / 30)):
            o.location = (x + dx * k, y, z + .35 * k); o.scale = (size * (1.5 + .06 * k), size * (1 + .06 * k), 1)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        linear(o)
        if b > 1:                                    # a puff that starts later is hidden, then swells in 12 frames
            s0 = V((size * 1.5, size, 1))
            for f, k in ((b - 1, .001), (b, .25), (b + 12, 1.)): o.scale = s0 * k; o.keyframe_insert("scale", frame=f)


def _card(m):
    me = bpy.data.meshes.new("card"); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m); return me


def torches(coll, pts, cam_from, size=.5, lights=8, power=140., reach=22., flicker=True):
    """Flames at pts (world x, y, z of the flame's base). Only the `lights` nearest cam_from light the scene (cost)."""
    m = bpy.data.materials.new("flame"); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m)
    tc = n("ShaderNodeTexCoord").outputs["UV"]; info = n("ShaderNodeObjectInfo")
    t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30*2.2"
    w = n.math("ADD", n.math("MULTIPLY", info.outputs["Random"], 40.), t.outputs[0])
    nz = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=tc, W=w, Scale=3.2, Detail=2.0).outputs[0]
    sep = n("ShaderNodeSeparateXYZ", i0=tc)
    dx = n.math("ABSOLUTE", n.math("ADD", n.math("SUBTRACT", sep.outputs[0], .5), n.math("MULTIPLY", n.math("SUBTRACT", nz, .5), n.math("MULTIPLY", sep.outputs[1], .7))))
    width = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, sep.outputs[1]), n.math("ADD", .10, n.math("MULTIPLY", sep.outputs[1], .75)))
    a = n.ramp(n.math("SUBTRACT", width, dx), 0., .08)
    e = n("ShaderNodeEmission", Color=(1., .42, .10, 1), Strength=9.)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=a, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0])
    me = _card(m); C = V(cam_from)
    for i, p in enumerate(sorted((V(p) for p in pts), key=lambda p: (p - C).length)):
        o = bpy.data.objects.new("flame", me); coll.objects.link(o); o.visible_shadow = False
        o.location = p + V((0, 0, size * .7)); d = C - p; o.rotation_euler = (math.pi / 2, 0, math.atan2(d.y, d.x) + math.pi / 2)
        o.scale = (size, size * 1.5, 1)
        if i < lights:
            l = bpy.data.lights.new("torch", "POINT"); l.color = (1., .50, .20); l.energy = power; l.shadow_soft_size = .25
            l.use_custom_distance = True; l.cutoff_distance = reach
            lo = bpy.data.objects.new("torch", l); coll.objects.link(lo); lo.location = p + V((0, 0, size))
            if flicker: l.driver_add("energy").driver.expression = f"{power}*(.86+.09*sin(frame*.61+{i*1.7:.2f})+.05*sin(frame*1.37+{i*2.9:.2f}))"


def _eevee():
    e = bpy.context.scene.eevee; e.use_raytracing = True; e.ray_tracing_method = "SCREEN"; e.ray_tracing_options.resolution_scale = "2"
    e.fast_gi_method = "GLOBAL_ILLUMINATION"; e.fast_gi_distance = 12.; e.ray_tracing_options.trace_max_roughness = 0.


def main():
    mode, *rest = sys.argv[sys.argv.index("--") + 1:]
    if mode == "list":
        print(json.dumps([{"id": k, "row": s["row"], "at": s["at"], "frames": s["frames"]} for k, s in SHOTS.items()])); return
    sid = rest[0]; s = SHOTS[sid]; F = s["frames"]
    kit.reset(); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, F
    t = time.time(); exp = s["fn"](kit.collection("shot"), F); _eevee(); print(f"BUILD {sid} {time.time() - t:.1f}s")
    def go(f, path, w, h, n): sc.frame_set(f); kit.render(os.path.join("..", path), w, h, n, exp)
    for d in ("review/shots", "out/low", f"out/frames/{sid}"): os.makedirs(os.path.join(kit.EP, d), exist_ok=True)
    if mode == "still":
        for f in map(int, rest[1].split(",")): go(f, f"review/shots/{sid}_{f:04d}", 960, 540, 12)
    elif mode == "time": go(int(rest[1]), f"review/shots/{sid}_1080", 1920, 1080, 12)
    elif mode == "low":
        d = os.path.join(kit.EP, "out", "low", sid); os.makedirs(d, exist_ok=True); k = 0
        for f in range(1, F + 1, 2): k += 1; go(f, f"out/low/{sid}/{k:04d}", 480, 270, 6)
        cfg = json.load(open(os.path.join(kit.EP, "..", "..", "..", "config.json"), encoding="utf-8"))
        subprocess.run([os.path.join(cfg["ffmpeg_dir"], "ffmpeg.exe"), "-y", "-v", "error", "-framerate", "15", "-start_number", "1", "-i", os.path.join(d, "%04d.png"),
                        "-frames:v", str(k), "-pix_fmt", "yuv420p", "-crf", "20", d + ".mp4"], check=True)
    elif mode == "anim":
        a, b = (int(rest[1]), int(rest[2])) if len(rest) > 2 else (1, F)
        for f in range(a, b + 1):
            p = os.path.join(kit.EP, "out", "frames", sid, f"{f:04d}.png")
            if os.path.exists(p) and os.path.getsize(p) > 20000: continue
            sc.frame_set(f); kit.render(os.path.join("..", "out", "frames", sid, f"{f:04d}.tmp"), 1920, 1080, 12, exp); os.replace(p[:-4] + ".tmp.png", p)
