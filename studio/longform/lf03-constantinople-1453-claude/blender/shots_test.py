"""10-second motion test: shot A = opening haul (5 s), shot B = assault on the breach (5 s).
run_blender.py shots_test.py haul|assault still 1,75,150   -> 960x540 stills in review/
run_blender.py shots_test.py haul|assault anim 1 150       -> 1920x1080 PNGs in out/motion/<shot>/ (existing frames are kept)"""
import math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V
import kit
import build_soldiers as S
kit.HAZE_DIST = 4200.0            # the kit's 1400 m haze flattened the wide shots
F_END = 150


def ease(u):                      # studio camera curve: soft start and landing, never stationary
    u = max(0., min(1., u)); return .5 * u + .5 * (u * u * (3 - 2 * u))


def cam_move(keys, lens):
    """keys: [(frame, location, target)]; eased between keys and keyed on every frame."""
    c = kit.camera(keys[0][1], keys[0][2], lens); c.rotation_mode = "QUATERNION"; prev = None
    for f in range(1, F_END + 1):
        (f0, a, ta), (f1, b, tb) = next(p for p in zip(keys, keys[1:]) if f <= p[1][0])
        u = ease((f - f0) / (f1 - f0)); loc = V(a).lerp(V(b), u); tgt = V(ta).lerp(V(tb), u)
        q = (tgt - loc).to_track_quat("-Z", "Y")
        if prev: q.make_compatible(prev)
        prev = q; c.location, c.rotation_quaternion = loc, q
        c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_quaternion", frame=f)


def smoke(coll, puffs, cam_from):
    """Soft drifting smoke cards facing the camera. puffs: (x, y, z, size, drift_x per s, density, seed)"""
    m = bpy.data.materials.new("smoke"); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m)
    tc = n("ShaderNodeTexCoord").outputs["UV"]; info = n("ShaderNodeObjectInfo")
    t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30*0.10"
    w = n.math("ADD", n.math("MULTIPLY", info.outputs["Random"], 40.), t.outputs[0])
    nz = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=tc, W=w, Scale=2.6, Detail=6.0, Roughness=.58).outputs[0]
    d = n("ShaderNodeVectorMath", props={"operation": "DISTANCE"}, i0=tc, i1=(.5, .5, 0)).outputs["Value"]
    a = n.math("MULTIPLY", n.ramp(d, .5, .08), n.ramp(nz, .36, .70))
    a = n.math("MULTIPLY", a, info.outputs["Alpha"])
    e = n("ShaderNodeEmission", Color=(.60, .53, .46, 1), Strength=.62)
    mx = n("ShaderNodeMixShader", i0=a, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0])
    n("ShaderNodeOutputMaterial", Surface=mx.outputs[0])
    me = bpy.data.meshes.new("smoke"); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m)
    for x, y, z, size, dx, dens, _ in puffs:
        o = bpy.data.objects.new("smoke", me); coll.objects.link(o); o.visible_shadow = False; o.color = (1, 1, 1, dens)
        o.rotation_euler = (V(cam_from) - V((x, y, z))).to_track_quat("Z", "Y").to_euler()
        for f, k in ((1, 0.), (F_END, F_END / 30)):
            o.location = (x + dx * k, y, z + .35 * k); o.scale = (size * (1.5 + .06 * k), size * (1 + .06 * k), 1)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        for fc in __import__("build_ships")._fcurves(o.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"


def haul():
    import build_ships as B
    c = kit.collection("shot"); kit.lighting(sun_elev=15, sun_az=300, strength=5.2, sky=.62)
    X0 = 232.0
    h = B.build_haul(c, count=6, lod0_near=(X0, -10), first=X0 + 80, spacing=40, scrub=120, trees=60)
    for o in h.ropes + h.capstans: o.hide_render = True
    for o in list(c.objects):
        if ".capstan" in o.name: o.hide_render = True
    S.build_library([("gunner", "haul"), ("azap", "idle"), ("ottoman_standard", "march")])
    ropes = []
    for i, g in enumerate(h.ships):
        x = X0 + 80 - 40 * i
        near = abs(x - X0) < 45
        g["x"] = x
        if near:
            B.animate_rowing(g, period=80)
            for k, (sx, sy, sz, _) in enumerate(B.crew_seats()):          # standing at the oar, pulling (assumed; no seated clip)
                m = S.spawn(c, "gunner", "haul", (sx, sy, sz - .455), heading=180, phase=(k % 3) * 2, variant=k % 2, travel=False, lod=0 if x == X0 else 1)
                m.parent = g
        for s in (1, -1):
            pts = [(x + 8 + 6 * j, h.y(x + 8 + 6 * j) + s * 3.6) for j in range(9)]
            pts = [(px, py, h.ground(px, py)) for px, py in pts]
            S.crowd(c, "gunner", "haul", pts, 20 if near else 14, seed=i * 2 + (s > 0), ground=h.ground, lod=0 if x == X0 else 1)
            segs = [B.add(c, f"tow{i}{s}{k}", B.proto(("ropeu",), None)) for k in range(5)]
            ropes.append((g, s, segs))
    S.crowd(c, "ottoman_standard", "march", [(X0 + 30, h.y(X0 + 30) - 9.5), (X0 + 100, h.y(X0 + 100) - 9.5)], 3, seed=5, width=1.2, spacing=9, ground=h.ground)
    for f in range(1, F_END + 1):                                         # ships and ropes move at the crew's 0.6 m/s
        for g in h.ships:
            h.place(g, g["x"] + .6 * (f - 1) / 30)
            g.keyframe_insert("location", frame=f); g.keyframe_insert("rotation_euler", frame=f)
        for g, s, segs in ropes:
            x = g["x"] + .6 * (f - 1) / 30
            M = g.rotation_euler.to_matrix()
            P = [g.location + M @ V((B.CR_LEN / 2 + .15, s * 1.1, -(B.RIDE - .24) + .46))]
            for k in range(5):
                px = x + 16.5 + 5.6 * k if k else x + 15.5
                py = h.y(px) + s * 3.6; P.append(V((px, py, h.ground(px, py) + S.ROPE_Z)))
            for o, a, b in zip(segs, P, P[1:]):
                B.lay_rope(o, a, b); o.scale = ((b - a).length, 1, .25)
                for p in ("location", "rotation_euler", "scale"): o.keyframe_insert(p, frame=f)
    h.place(h.ships[2], X0); p = h.ships[2].location.copy()
    # open on oars pulling through the air, then pull back to show the hill
    cam_move([(1, p + V((8, -9.5, 4.6)), p + V((-2, 0, 2.2))), (55, p + V((9, -12.5, 5.0)), p + V((1, 0, 2.2))),
              (150, p + V((-22, -46, 13)), p + V((22, 0, 4.5)))], 30)
    return .28


def assault():
    import build_walls as W
    c = kit.collection("shot"); W.build(c, damage=1.0, bridge=False, city=False)
    kit.lighting(sun_elev=17, sun_az=322, strength=6.2, sky=.85, warm=(1., .74, .48))
    T = W.terrain_fns(1.0, W.BREACH_X, W.BREACH_HW)
    def ground(x, y):
        if y < W.MOAT_OUT: return T["out"](x, y)
        if y < W.MOAT_IN: return T["moat"](x, y)
        z = T["para"](x, y) if y < W.OW_F else T["peri"](x, y)
        return max(z, T["mound"](x, y)) if -37.9 < y < -12.4 and abs(x - W.BREACH_X) < W.BREACH_HW * 1.6 else z
    b = kit.Mesh(); b.box(15, 105, W.MOAT_IN + .5, W.OW_F - 1, -9, .1); b.obj("backing", [kit.mat_ground("backing", amount=.3)], c)   # closes a gap at the moat edge
    step = lambda x, y: ground(x, y) + 1.25                              # fighting step behind the stockade: assumed
    cr = lambda *a, **k: S.crowd(c, *a, ground=ground, **k)
    cr("azap", "run", (45, -45, 74, -30), 80, seed=1, heading=90, lod=0)
    cr("azap", "attack", (46, -21.3, 74, -19.0), 28, seed=2, heading=90, lod=0)
    cr("azap", "fall", (48, -31, 72, -23), 8, seed=3, heading=80, lod=0)
    cr("janissary", "march", (42, -58, 74, -45), 170, seed=4, heading=90, lod=0)
    cr("ottoman_standard", "march", (46, -47, 70, -45), 4, seed=5, heading=90)
    S.crowd(c, "byzantine", "attack", (45, -17.2, 75, -16.3), 30, seed=6, heading=270, lod=0, ground=step)
    S.crowd(c, "byzantine_standard", "idle", (55, -15.9, 66, -15.4), 2, seed=7, heading=270, ground=step)
    a, z = (33, -76, 8.0), (41, -66, 6.8)
    smoke(c, [(40, -24, 6, 17, .8, .55, 0), (57, -13, 9, 24, .7, .60, 1), (76, -20, 7, 19, .6, .60, 2), (66, -28, 4, 13, .9, .38, 3), (88, -34, 3, 22, .5, .45, 4)], z)
    cam_move([(1, a, (58, -26, 4.0)), (150, z, (61, -20, 4.8))], 36)
    return .08


shot, mode, *rest = sys.argv[sys.argv.index("--") + 1:]
kit.reset(); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, F_END
t = time.time(); exposure = {"haul": haul, "assault": assault}[shot]()
print(f"BUILD {shot} {time.time() - t:.1f}s")
e = sc.eevee; e.use_raytracing = True; e.ray_tracing_method = "SCREEN"; e.ray_tracing_options.resolution_scale = "2"
e.fast_gi_method = "GLOBAL_ILLUMINATION"; e.fast_gi_distance = 12.; e.ray_tracing_options.trace_max_roughness = 0.
if mode == "still":
    for f in map(int, rest[0].split(",")):
        sc.frame_set(f); kit.render(f"test_{shot}_{f:03d}", exposure=exposure)
else:
    out = os.path.join(kit.EP, "out", "motion", shot); os.makedirs(out, exist_ok=True)
    for f in range(int(rest[0]), int(rest[1]) + 1):
        p = os.path.join(out, f"{f:04d}.png")
        if os.path.exists(p): continue
        sc.frame_set(f); kit.render(os.path.join("..", "out", "motion", shot, f"{f:04d}"), 1920, 1080, exposure=exposure)
