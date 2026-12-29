"""Night charge test. Always through run_blender.py.
  shots_charge_test.py a|b still <riders> 1,60,130 [w h samples]    stills -> review/charge/<shot><riders>_0001.png
  shots_charge_test.py a|b bench <riders>                           1080p, 12 samples, 4 frames; prints build time and s/frame
  shots_charge_test.py a|b anim <riders> first last w h             PNGs -> out/charge/<shot>/ (existing frames are kept)
Options after the numbers: mb=0 (no motion blur) shadow=0 lamps=N glow=0"""
import math, os, random, sys, time
T_START = time.time()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector as Vec
import kit
kit.HAZE = (.020, .013, .010); kit.HAZE_DIST = 75.          # smoky dark: what is far fades into the night, flames do not
import build_soldiers as S
import build_cavalry as C
F = 138
args = [a for a in sys.argv[sys.argv.index("--") + 1:] if "=" not in a]; OPT = dict(a.split("=") for a in sys.argv if "=" in a)
opt = lambda k, d: type(d)(OPT.get(k, d))


def ease(u): u = max(0., min(1., u)); return .5 * u + .5 * (u * u * (3 - 2 * u))


def night():
    sc = bpy.context.scene; w = bpy.data.worlds.new("night"); sc.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.10, .16, .34, 1); b.inputs[1].default_value = .012
    l = bpy.data.lights.new("skyfill", "SUN"); l.energy = .055; l.color = (.50, .66, 1.); l.use_shadow = False; o = bpy.data.objects.new("skyfill", l); sc.collection.objects.link(o); o.rotation_euler = (math.radians(35), 0, math.radians(200))
    # stars are left out: the point of the test is a black sky


def cloth_mat():
    """Tent cloth. Object colour: rgb = dye, alpha = how strongly it is lit from inside (warm, strongest low down)."""
    m, n = kit._start("tent_cloth"); info = n("ShaderNodeObjectInfo"); g = n("ShaderNodeTexCoord").outputs["Object"]; z = n("ShaderNodeSeparateXYZ", i0=g).outputs[2]
    nz = n("ShaderNodeTexNoise", Vector=g, Scale=1.6, Detail=4.).outputs[0]; col = n.mix(1., info.outputs["Color"], n("ShaderNodeCombineColor", i0=n.math("ADD", nz, .45), i1=n.math("ADD", nz, .43), i2=n.math("ADD", nz, .40)).outputs[0], "MULTIPLY")
    kit._finish(m, n, col, .95, nz, .3, .05); b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    k = n.math("POWER", n("ShaderNodeMapRange", i0=z, i1=3.6, i2=.3, i3=.10, i4=1.).outputs[0], 1.6); k = n.math("MULTIPLY", n.math("MULTIPLY", k, n.math("ADD", .55, n.math("MULTIPLY", nz, .8))), info.outputs["Alpha"])
    n.t.links.new(n.mix(1., info.outputs["Color"], (1., .46, .15, 1), "MULTIPLY"), b.inputs["Emission Color"]); n.t.links.new(k, b.inputs["Emission Strength"]); return m


def tent_mesh(c, kind, mats):
    m = kit.Mesh(); k = 16
    if kind == "bell":
        def ring(r, z, sc=0.): return [((r + sc * (i % 2)) * math.cos(2 * math.pi * i / k), (r + sc * (i % 2)) * math.sin(2 * math.pi * i / k), z) for i in range(k)]
        R = [ring(2.05, 0), ring(2.0, 1.05), ring(2.28, 1.0, .05), ring(1.25, 2.05, -.05), ring(.55, 2.85), ring(.10, 3.45)]
        for a, b in ((0, 1), (2, 3), (3, 4), (4, 5)):
            for i in range(k):
                if a == 0 and i in (0,): m.face([R[a][i], R[a][(i + 1) % k], R[b][(i + 1) % k], R[b][i]], 1); continue
                m.face([R[a][i], R[a][(i + 1) % k], R[b][(i + 1) % k], R[b][i]])
        m.lathe([(.035, 3.3), (.035, 3.7), (.07, 3.72), (0, 3.85)], 6, mat=2); pegs = [(2.25, 1.0, 3.3, 2 * math.pi * i / 8) for i in range(8)]
        for r, z, r2, a in pegs:
            p, q = Vec((r * math.cos(a), r * math.sin(a), z)), Vec((r2 * math.cos(a), r2 * math.sin(a), 0)); s = Vec((-math.sin(a), math.cos(a), 0)) * .012; m.face([p - s, p + s, q + s, q - s], 2)
    else:                      # small ridge tent, 2.6 x 3.6 m
        w, l, h = 1.3, 1.8, 1.95; A, B, D, E = (-l, -w, 0), (l, -w, 0), (l, w, 0), (-l, w, 0); T1, T2 = (-l + .1, 0, h), (l - .1, 0, h); n = 5
        for a, b, t0, t1 in ((A, B, T1, T2), (D, E, T2, T1)):
            for i in range(n):
                f = lambda p, q, u: tuple(Vec(p).lerp(Vec(q), u)); sag = .07
                p = [f(a, b, i / n), f(a, b, (i + 1) / n), f(t0, t1, (i + 1) / n), f(t0, t1, i / n)]; mid = [Vec(f(p[0], p[3], .5)) * 1, Vec(f(p[1], p[2], .5)) * 1]
                for x in mid: x.z -= sag; x.y *= .90
                m.face([p[0], p[1], mid[1], mid[0]]); m.face([mid[0], mid[1], p[2], p[3]])
        m.face([E, A, T1]); m.face([B, D, T2], 1)
    o = m.obj(f"tent_{kind}", mats, c, 40); me = o.data; bpy.data.objects.remove(o); return me


def door_mat():
    m, n = kit._start("tent_door"); al = n("ShaderNodeObjectInfo").outputs["Alpha"]; z = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeTexCoord").outputs["Object"]).outputs[2]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=(1., .40, .10, 1), Strength=n.math("MULTIPLY", al, n("ShaderNodeMapRange", i0=z, i1=0., i2=1.2, i3=.75, i4=.30).outputs[0])).outputs[0]); return m


DYES = [(.30, .265, .20), (.23, .195, .145), (.34, .31, .25), (.17, .135, .095), (.26, .23, .19), (.12, .115, .11)]
def camp(c, spots, seed=3, lit=.45):
    """spots: (x, y, heading deg[, force lit 0/1])."""
    mats = [cloth_mat(), door_mat(), kit.mat_plain("tent_wood", (.05, .032, .02))]; me = [tent_mesh(c, "bell", mats), tent_mesh(c, "ridge", mats)]; rnd = random.Random(seed)
    for x, y, h, *f in spots:
        o = bpy.data.objects.new("tent", me[rnd.random() < .30]); c.objects.link(o); s = rnd.uniform(.9, 1.12); o.location = (x, y, 0); o.scale = (s, s, s * rnd.uniform(.95, 1.06)); o.rotation_euler.z = math.radians(h + rnd.uniform(-14, 14)); on = f[0] if f else rnd.random() < lit
        o.color = (*rnd.choice(DYES), rnd.uniform(.9, 2.2) if on else .012)


def cam(keys, lens):
    o = kit.camera(keys[0][1], keys[0][2], lens); o.rotation_mode = "QUATERNION"; prev = None; keys = list(keys)
    for f in range(0, F + 2):
        g = min(max(f, 1), F); p, q = next(p for p in zip(keys, keys[1:]) if g <= p[1][0]); u = ease((g - p[0]) / (q[0] - p[0])); loc = Vec(p[1]).lerp(Vec(q[1]), u); t = Vec(p[2]).lerp(Vec(q[2]), u); r = (t - loc).to_track_quat("-Z", "Y")
        if prev: r.make_compatible(prev)
        prev = r; o.location, o.rotation_quaternion = loc, r; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)


def near_level(cam_xy, h, origin, d0, d1):
    c, s = math.cos(math.radians(h)), math.sin(math.radians(h))
    def f(r):
        x, y = origin[0] + c * r["x"] - s * r["y"], origin[1] + s * r["x"] + c * r["y"]; d = min(math.hypot(x + c * 10 * r["k"] * t / 30 - cam_xy[0], y + s * 10 * r["k"] * t / 30 - cam_xy[1]) for t in range(0, F + 1, 6)); return 0 if d < d0 else 1 if d < d1 else 2
    return f


def key_light(c, loc, tgt, power, size=100):
    """The one light that casts shadows: a camp fire or fire basket out of frame."""
    l = bpy.data.lights.new("key", "SPOT"); l.color = (1., .50, .20); l.energy = power; l.spot_size = math.radians(size); l.spot_blend = .8; l.shadow_soft_size = .35; l.use_shadow = bool(opt("shadow", 1)); o = bpy.data.objects.new("key", l); c.objects.link(o)
    o.location = loc; o.rotation_euler = (Vec(tgt) - Vec(loc)).to_track_quat("-Z", "Y").to_euler(); l.driver_add("energy").driver.expression = f"{power}*(.88+.08*sin(frame*.47)+.05*sin(frame*1.13+1))"


def nearest_torches(ch, p, k):
    d = [(min(math.dist(ch.torch_at(i, f)[:2], p) for f in range(1, F + 1, 8)), i) for i, r in enumerate(ch.men) if r["v"] in C.TORCH]; return [i for _, i in sorted(d)[:k]]


def ground(c):
    g = kit.Mesh(); g.box(-260, 260, -260, 260, -1, 0); g.obj("ground", [kit.mat_ground(grass=(.050, .055, .022), earth=(.105, .078, .050), amount=.46)], c)


def haze_cards(c, cards, face, F_=F):
    """Smoke that glows from the fires behind it: (x, y, z, width, strength, drift m/s along x, y)."""
    m, n = kit._start("glow_smoke"); m.surface_render_method = "BLENDED"; uv = n("ShaderNodeUVMap").outputs[0]; info = n("ShaderNodeObjectInfo"); t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30*.09"
    s = n("ShaderNodeSeparateXYZ", i0=uv); a = n.math("SUBTRACT", s.outputs[0], .5); b = n.math("SUBTRACT", s.outputs[1], .30); d = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", a, a), n.math("MULTIPLY", n.math("MULTIPLY", b, b), .55)))
    nz = C.cloud(n, n.math("ADD", s.outputs[0], n.math("MULTIPLY", info.outputs["Random"], 9.)), s.outputs[1], .9, n.math("MULTIPLY", t.outputs[0], .25), n.math("MULTIPLY", t.outputs[0], -.3))
    al = n.math("MULTIPLY", n.math("MULTIPLY", n.math("POWER", n.ramp(d, .5, .02), 1.5), n.math("ADD", .35, n.math("MULTIPLY", n.ramp(nz, .36, .72), .75))), .8); e = n("ShaderNodeEmission", Color=(1., .40, .13, 1), Strength=n.math("MULTIPLY", info.outputs["Alpha"], n.math("ADD", .3, n.ramp(s.outputs[1], 1., .1))))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0])
    me = bpy.data.meshes.new("glow_smoke"); me.from_pydata([(0, -.5, 0), (0, .5, 0), (0, .5, .5), (0, -.5, .5)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m)
    for x, y, z, w, k, vx, vy in cards:
        o = bpy.data.objects.new("glow_smoke", me); c.objects.link(o); o.visible_shadow = False; o.scale = (1, w, w * .62); o.color = (1, 1, 1, k); o.rotation_euler.z = math.radians(face)
        for f in (0, F_ + 1): o.location = (x + vx * f / 30, y + vy * f / 30, z); o.keyframe_insert("location", frame=f)
        for fc in __import__("build_ships")._fcurves(o.animation_data.action):
            for q in fc.keyframe_points: q.interpolation = "LINEAR"


def check(ch, tents, men_):
    """Closest that riders come to each other, to a tent wall (radius 2.4) and to a man, over the whole shot."""
    a = b = m = 1e9
    for f in range(1, F + 1, 3):
        P = np.array([ch.at(i, f)[:2] for i in range(len(ch.men))]); D = np.hypot(*(P[:, None] - P[None]).transpose(2, 0, 1)); np.fill_diagonal(D, 1e9); a = min(a, D.min())
        b = min(b, np.hypot(*(P[:, None] - np.array([t[:2] for t in tents])[None]).transpose(2, 0, 1)).min() - 2.4); m = min(m, np.hypot(*(P[:, None] - np.array([t[:2] for t in men_])[None]).transpose(2, 0, 1)).min())
    print(f"CLEARANCE rider-rider {a:.2f} m, rider-tent wall {b:.2f} m, rider-man {m:.2f} m (centre lines; a horse is 0.6 m wide)")


def men(c, spots, seed=2):
    """Men ordered to stand still beside their tents."""
    rnd = random.Random(seed)
    for i, (x, y, h) in enumerate(spots): k = ("azap", "janissary", "azap")[i % 3]; S.spawn(c, k, "idle", (x, y, 0), heading=h, phase=rnd.randrange(72), variant=rnd.randrange(2) if k == "azap" else 0, palette=i, lod=0 if i < 8 else 1)


def shot_a(c, n):
    """Low beside the path, 26 mm, riders pass at 3 to 6 m and fill the road behind."""
    C.TORCH_POWER = 5.5          # the real lamps also reach the near riders
    night(); ground(c); rnd = random.Random(9); C0 = (0., 0.)
    M = C.lanes(n, seed=4, x=(-14 - n * 1.4, -7), y=(2.6, 13.6), seconds=F / 30)
    for i, r in enumerate(M): r["dusty"] = r["y"] > 6 and i % 2 == 0          # no see-through card may fill the frame
    ch = C.charge(c, M, heading=0, near=near_level(C0, 0, (0, 0), 13, 34), dust=-35 if opt("dust", 1) else None)
    spots = [(x + rnd.uniform(-.8, .8), 19 + 6.6 * r + rnd.uniform(-.6, .6), -90) for r in range(4) for x in range(-76, 34, 7)] + [(-17, -4.6, 90, 0), (-25, -5.2, 90, 1), (-34, -4.8, 90, 1), (-43, -5.2, 90, 1), (-52, -5, 90, 0)]
    camp(c, spots, lit=.55); MEN = [(-11.6, -.9, 60), (-13.4, -.3, 80), (-9.5, 16.3, -90), (-4.8, 16.2, -80), (2.2, 16.4, -100), (-16.5, 16.1, -90), (-21, -.9, 80), (-24.0, 16.3, -90), (-31, -1., 80), (7, 16.3, -100), (-38, 16.3, -90), (9.1, 16, -90)]; men(c, MEN); check(ch, spots, MEN)
    haze_cards(c, [(-34, 17.0, -1, 26, .10, .5, 0), (-12, 24, -1, 30, .10, .5, 0), (-58, 8, -1, 34, .20, .6, 0), (-84, 6, -1, 50, .26, .6, 0), (10, 26, -1, 30, .08, .5, 0)], -35)
    C.lamps(c, ch, nearest_torches(ch, (-2, 5), opt("lamps", 5)), F, power=120); key_light(c, (4.5, -5.0, 2.9), (-7, 6, 1.0), 2600)
    cam([(1, (0, 0, 1.0), (-9, 5.2, 1.95)), (F, (.5, -.25, 1.1), (-6.6, 6.0, 1.85))], 26); return 1.35


def shot_b(c, n):
    """165 mm on the mass coming out of the dark between two rows of tents."""
    night(); ground(c); rnd = random.Random(12); D = 92.; w = 6. + n * .024; M = C.lanes(n, seed=7, x=(-n * .85 - 12, 0), y=(-w, w), seconds=F / 30, wedge=1.5, ragged=13.)
    ch = C.charge(c, M, heading=-90, origin=(0, D), near=lambda r: 1 if r["x"] > -40 else 2, dust=-90 if opt("dust", 1) else None)
    spots = [(s * (w + 5.4 + 6.4 * r + rnd.uniform(-.5, .5)), y + rnd.uniform(-1, 1), 180 if s > 0 else 0) for s in (-1, 1) for r in range(2) for y in range(26 if s > 0 else 50, 190, 8)]
    camp(c, spots, 5, .55); MEN = [(s * (w + 2.0 + rnd.uniform(0, .5)), y, 180 if s > 0 else 0) for s in (-1, 1) for y in (48, 52, 57, 66, 78, 88)]; men(c, MEN); check(ch, spots, MEN)
    haze_cards(c, [(rnd.uniform(-5, 5), D + d, -1.5, 46 + d * .15, k, 0, -9.5) for d, k in ((16, .014), (34, .022), (58, .036), (92, .055), (135, .080))], -90)
    C.lamps(c, ch, nearest_torches(ch, (0, 40), opt("lamps", 5)), F, power=300, reach=17); key_light(c, (-6, 16, 2.6), (0, 60, 1.6), 26000, 50)
    cam([(1, (-8.5, -8, 3.3), (-.6, 82, 3.3)), (F, (-9.5, -6, 2.9), (-.2, 56, 2.5))], 165); return 1.6


def eevee():
    sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, F; e = sc.eevee; e.use_raytracing = False; e.use_fast_gi = False if hasattr(e, "use_fast_gi") else None; e.use_shadows = True
    sc.render.use_motion_blur = bool(opt("mb", 1)); sc.render.motion_blur_shutter = .45; sc.render.motion_blur_position = "START"; e.motion_blur_steps = 1


if __name__ == "__main__":
    name, mode, n = args[0], args[1], int(args[2]); kit.reset(); c = kit.collection("shot"); t = time.time(); exp = {"a": shot_a, "b": shot_b}[name](c, n); eevee(); sc = bpy.context.scene; exp = opt("exp", exp)
    print(f"BUILD {name} riders={n} {time.time() - t:.1f}s")
    if mode == "still":
        w, h, s = (int(a) for a in (args[4:7] if len(args) > 6 else (960, 540, 12)))
        for f in map(int, args[3].split(",")): sc.frame_set(f); kit.render(f"charge/{name}{n}_{f:04d}", w, h, s, exp)
    elif mode == "bench":
        for f in (40, 70, 71, 72, 73): sc.frame_set(f); t = time.time(); kit.render(f"charge/bench_{name}{n}", 1920, 1080, 12, exp)
    else:
        os.makedirs(os.path.join(kit.EP, "out", "charge", name), exist_ok=True)
        for f in range(int(args[3]), int(args[4]) + 1):
            p = os.path.join(kit.EP, "out", "charge", name, f"{f:04d}.png")
            if os.path.exists(p): continue
            sc.frame_set(f); kit.render(f"../out/charge/{name}/{f:04d}.tmp", int(args[5]), int(args[6]), 12, exp); os.replace(p[:-4] + ".tmp.png", p)
