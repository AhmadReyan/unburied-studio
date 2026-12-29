"""LF04 night rows: s01 s02 s04 s33 s37 s38 s41 s42 s44 s53 s57. Owner: the night agent. Use: see shotlib.py. Notes: review/notes_night.md."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import random
from types import SimpleNamespace as NS
import numpy as np
import build_camp as K
import build_cavalry as H


# ------------------------------------------------------------------ helpers
def quick():
    """Rigid motion blur for riders at a gallop, and small shadow maps (the 2 GB card ran out of them)."""
    sc = bpy.context.scene; r = sc.render; r.use_motion_blur = True; r.motion_blur_shutter = .45; r.motion_blur_position = "START"; sc.eevee.motion_blur_steps = 1; sc.eevee.shadow_resolution_scale = .5; sc.eevee.shadow_ray_count = 1; sc.eevee.shadow_step_count = 6


def stage(extra=(), clear=lambda x, y: False, fires=None):
    """The camp's own plan with some tents taken away and mine put in, so they get the same cloth, shadows and light on the ground. Never touches the shared plan."""
    K._plan.pop(4, None); P = K.plan(4); K._plan[4] = NS(**dict(vars(P), tents=[t for t in P.tents if not clear(t["x"], t["y"])] + list(extra), fires=[p for p in P.fires if not clear(p[0], p[1])] if fires is None else fires)); return K._plan[4]


def big(x, y, h, seed, kind="round", dye=0, lit=1., s=1.): return dict(kind=kind, x=x, y=y, h=h, dye=K.CREAM[dye % len(K.CREAM)], lit=lit, group="camp", s=s, seed=seed)


def track(F, fn, lens=30):
    """Camera keyed on every frame: fn(f) -> (place, target[, roll in degrees[, lens]])."""
    a = fn(1); cam = kit.camera(a[0], a[1], lens); cam.rotation_mode = "QUATERNION"; prev = None
    for f in range(0, F + 2):
        g = fn(f); l, t = V(g[0]), V(g[1]); q = (t - l).to_track_quat("-Z", "Y")
        if len(g) > 2: from mathutils import Quaternion; q = q @ Quaternion((0, 0, 1), math.radians(g[2]))
        if prev: q.make_compatible(prev)
        prev = q; cam.location, cam.rotation_quaternion = l, q; cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
        if len(g) > 3: cam.data.lens = g[3]; cam.data.keyframe_insert("lens", frame=f)
    linear(cam); return cam


def near(cam, F, *rides, tents=(), men=()):
    """Prints how close the camera comes to riders, tents and standing men."""
    C = []
    for f in range(1, F + 1): bpy.context.scene.frame_set(f); C.append(tuple(cam.matrix_world.translation)[:2])
    C = np.array(C); out = []
    for r in rides:
        D = np.array([[math.hypot(*(np.array(r.at(i, f)[:2]) - C[f - 1])) for i in range(len(r.men))] for f in range(1, F + 1)]); f, i = np.unravel_index(D.argmin(), D.shape); out.append(f"{r.ob.name} {D.min():.2f} m (frame {f + 1}, rider {i})")
    t = [(float(np.hypot(*(C - (t["x"], t["y"])).T).min()) - K.KIND[t["kind"]]["r"] * t.get("s", 1.), t["kind"]) for t in tents]; print("CLEARANCE camera:", *out, "tent", min(t) if t else "-"); bpy.context.scene.frame_set(1)


def sparks(c, box, count, F, seed=1):
    """Small glowing specks that drift up out of the fire and the torches. box = (x0, y0, z0, x1, y1, z1)."""
    rnd = random.Random(seed); m = bpy.data.materials.new("spark"); m.use_nodes = True; m["nopatch"] = 1; m.node_tree.nodes.clear(); n = kit._N(m); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=(1., .33, .06, 1), Strength=5.).outputs[0])
    for k in range(5):                                      # five drifting groups
        v, f = [], []
        for _ in range(count // 5):
            p = V([rnd.uniform(box[i], box[i + 3]) for i in range(3)]); q = rnd.uniform(.004, .011); b = len(v); v += [p + V(d) * q for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1.6), (0, 0, -1.6))]; f += [(b, b + 2, b + 4), (b + 2, b + 1, b + 4), (b + 1, b + 3, b + 4), (b + 3, b, b + 4), (b + 2, b, b + 5), (b + 1, b + 2, b + 5), (b + 3, b + 1, b + 5), (b, b + 3, b + 5)]
        me = bpy.data.meshes.new("sparks"); me.from_pydata(v, [], f); me.materials.append(m); o = bpy.data.objects.new("sparks", me); c.objects.link(o); o.visible_shadow = False; w = (rnd.uniform(-.5, .5), rnd.uniform(-.4, .4), rnd.uniform(.5, 1.3)); a = rnd.uniform(0, 6)
        for q in range(0, F + 2, 6): t = q / 30; o.location = (w[0] * t + .12 * math.sin(1.9 * t + a), w[1] * t + .12 * math.cos(1.6 * t + a), w[2] * (t - F / 60)); o.keyframe_insert("location", frame=q)
        linear(o)


def ow(frame, a, b): return S.ss((frame - a) / (b - a))


# ------------------------------------------------------------------ s01: one torch, a line, hundreds, and the camp beyond
@shot("s01a", row="s01", at=0, frames=90)
def s01a(c, F):
    """Black forest edge. The nearest torch is lit in the first second, then fire runs down the line. The camp's lamps lie far off on the left."""
    exp = K.light("night"); e0 = K.edge(0); g = K.ground; X = -6.; cam_at = lambda f: (X - 3.4 + .8 * f / F, e0 + 6.6, g(X, e0 + 6.6) + 1.75); rnd = random.Random(7); men = []
    for row in range(4):
        for i in range(20 if row < 2 else 14):
            x = X + 5.2 + i * 2.7 + 1.35 * (row % 2) + rnd.uniform(-.35, .35); y = K.edge(x) + 1.2 - row * 4.1 + rnd.uniform(-.7, .7); on = row == 0 and i % 5 != 3 or row and rnd.random() < .6
            m = H.one("w_torch" if on else rnd.choice(("w_spear", "w_plain", "w_sabre_rest", "w_helm", "w_cloak")), x=y, y=-x, coat=rnd.randrange(8), horse=rnd.randrange(8), k=rnd.uniform(.96, 1.04), phase=rnd.randrange(60)); m["heading"] = 90 + rnd.uniform(-9, 9)
            if on: m["lit"] = 7 if not row and not i else int(27 + 46 * (i / 20) ** .75 + 7 * row + rnd.uniform(-2, 4))
            men.append(m)
    keep = np.array([(-m["y"], m["x"]) for m in men]); K.camp(c, [cam_at(1), cam_at(F)], F, lod=(60, 140), cut=lambda x, y: x < -60, animals_=False, market_=False, forest_=False)
    K.forest(c, cam_at(1), depth=70, gap=lambda x, y: x < X - 30 or np.hypot(*(keep - (x, y)).T).min() < 2.3 or (y > K.edge(x) - 3 and x < X + 4), width=300)
    rd = H.ride(c, men, F, heading=90, acts=("stand",), ground=g, lod=lambda r: 0 if -r["y"] < X + 17 else 1, name="edge"); t = sorted((i for i, m in enumerate(men) if "lit" in m), key=lambda i: men[i]["lit"])[:7]; H.lamps(c, rd, t, F, power=150, reach=15)
    cam = track(F, lambda f: (cam_at(f), (X + 13, e0 + .8, g(X, e0) + 2.75)), 30); K.stars(c, cam_at(1), n=2400); quick(); near(cam, F, rd); return exp + .15


@shot("s01b", row="s01", at=90, frames=140)
def s01b(c, F):
    """Up over their heads: hundreds of torches run out of the forest towards thousands of tents."""
    exp = K.light("night"); e0 = K.edge(0); g = K.ground; cam_at = lambda f: (5 - 3 * ow(f, 0, F), e0 - 15 + 9 * ow(f, 0, F), g(0, e0) + 4.2 + 13.5 * ow(f, 0, F)); z = cam_at(F)
    K.camp(c, [cam_at(1), z], F, lod=(50, 140), animals_=False, market_=False, forest_=False); K.forest(c, cam_at(1), depth=45, gap=lambda x, y: abs(x) < 34 and y > e0 - 30 or y < e0 - 40, width=420)
    men = H.lanes(120, seed=41, x=(-62, 22), y=(-44, 44), lane=2.7, gap=5., seconds=F / 30, gait="canter", torches=.62); rd = H.ride(c, men, F, origin=(0, e0), heading=90, acts=("canter",), ground=g, lod=lambda r: 1 if r["x"] < 14 and abs(r["y"]) < 16 else 2, name="host")
    cam = track(F, lambda f: (cam_at(f), (0, e0 + 60 + 60 * ow(f, 0, F), 3. - 5 * ow(f, 0, F))), 30); K.stars(c, z, n=3000); quick(); near(cam, F, rd); return exp + .15


# ------------------------------------------------------------------ s02: the man he looks for
@shot("s02a", row="s02", at=0, frames=163)
def s02a(c, F):
    """High and slow over the sleeping camp: the red tents glow at its heart."""
    exp = K.light("night"); a, z = V((-34, -150, 36.)), V((-16, -112, 25.)); K.camp(c, [a, z], F, animals_=False, market_=False, forest_=False)
    K.stars(c, z); track(F, lambda f: (a.lerp(z, ow(f, -8, F + 8)), V((2, 4, 1.)).lerp(V((0, 3, 2.5)), f / F)), 34); return exp + .05


@shot("s02b", row="s02", at=163, frames=146)
def s02b(c, F):
    """At a man's height through the sleeping rows: a small fire, three men sitting at it, and tents behind tents without end."""
    exp = K.light("night"); X, Y = 104., -262.; import build_cast as C; a, z = V((X - 4.6, Y - 8.2, 1.55)), V((X - 2.2, Y - 7.4, 1.6)); T = narrow(X, Y - 14, 120, 9, 4.9, .55, ("bell2", "round", "bell", "bell2")); stage(T, lambda x, y: abs(x - X) < 14 and Y - 18 < y < Y + 108, fires=[(X + .4, Y + 1.5), (X - 1.5, Y + 38), (X + 2, Y + 70)])
    K.camp(c, [a, z], F, market_=False, forest_=False, animals_=False, cut=lambda x, y: y < Y - 16)
    for i, (x, y, h, q) in enumerate(((2.1, 1.0, 165, "sit_ground"), (-.9, 2.6, -40, "sit_ground"), (1.5, 3.0, -125, "sit_ground"))): C.spawn(c, "azap", q, (X + x, Y + y, 0), h, i * 23, i, i)
    S.spawn(c, "janissary", "idle", (X + 3.4, Y + 9, 0), heading=200, phase=9, variant=2, palette=1, lod=0); S.spawn(c, "azap", "idle", (X - 3.6, Y + 17, 0), heading=-60, phase=30, variant=1, palette=2, lod=0)
    K.stars(c, z); track(F, lambda f: (a.lerp(z, f / F), (X + 1.0, Y + 8, 1.75)), 32); quick(); return exp + .10


@shot("s02c", row="s02", at=309, frames=74)
def s02c(c, F):
    """Riders in profile against torchlight, waiting. Nobody speaks."""
    exp = K.light("night"); X, Y = 0., K.edge(0) + 5; g = K.ground; cam_at = lambda f: (X - 9.5, Y - 1.0 + 1.1 * f / F, g(X, Y) + 1.7); rnd = random.Random(6); men = []
    for i, (v, x, y) in enumerate((("vlad_plain", .6, 0), ("w_spear", -2.7, .4), ("w_sabre_rest", 3.6, -.4), ("w_helm", 5.9, .8), ("w_plain", -5.6, -.5), ("w_torch", 1.9, -3.2), ("w_torch_out", -1.3, -3.6), ("w_torch", 5.1, -4.4), ("w_torch", -4.4, -4.6), ("w_spear", .4, -6.4), ("w_torch", 3.4, -7.2), ("w_torch", -2.7, -7.8), ("w_plain", -6.6, -7), ("w_torch", 7.6, -7.4))):
        m = H.one(v, x=x, y=y, horse=i % 8, phase=i * 13, **({} if v == "vlad_plain" else dict(coat=i % 8))); men.append(m)
    K.camp(c, [cam_at(1)], F, cut=lambda x, y: x < 0 or y > -220, forest_=False, animals_=False, market_=False, fires_=False); K.forest(c, cam_at(1), depth=40, gap=lambda x, y: x < X + 13, width=220)
    rd = H.ride(c, men, F, origin=(X, Y), heading=90, acts=("stand",), ground=g, lod=0, name="wait"); H.lamps(c, rd, [5, 6, 7, 8], F, power=120, reach=12)
    H.haze_cards(c, [(X + 14, Y + a, -.5, 15, .20, 0, .4) for a in (-6, 5)], 180, F); cam = track(F, lambda f: (cam_at(f), (X, Y + .4 + 1.1 * f / F, g(X, Y) + 1.75)), 42); quick(); near(cam, F, rd); return exp + .1


@shot("s02d", row="s02", at=383, frames=80)
def s02d(c, F):
    """The sultan's own tent, lit from inside; one calm shadow on the cloth."""
    exp = K.light("night"); a, z = V((-7.4, -37, 2.0)), V((-5.6, -31.5, 2.2)); K.camp(c, [a, z], F, posts=[(-4.6, -23), (4.6, -23)], cut=lambda x, y: y < -60 or y > 140 or abs(x) > 130, animals_=False, market_=False, forest_=False)
    for i, (x, y, h) in enumerate(((-4.0, -21.4, -80), (4.0, -21.4, -100), (-8.6, -22.0, -95))): S.spawn(c, "janissary", "idle", (x, y, 0), heading=h, phase=i * 17, variant=0, palette=i, lod=0)
    track(F, lambda f: (a.lerp(z, ow(f, 0, F + 10)), (0, 3, 4.0)), 34); return exp - .30


# ------------------------------------------------------------------ s04: the rush
def narrow(X, Y0, length, seed, half=3.7, lit=.85, kinds=("bell2", "bell", "bell2", "round")):
    """Two rows of tents that leave a lane 2 x half metres wide along +Y."""
    rnd = random.Random(seed); T = []
    for sd in (-1, 1):
        y = Y0 + (2.5 if sd > 0 else 0)
        while y < Y0 + length: k = rnd.choice(kinds); r = K.KIND[k]["r"]; y += r; T.append(big(X + sd * (half + r + rnd.uniform(0, .5)), y, (180 if sd > 0 else 0) + rnd.uniform(-12, 12), rnd.random(), k, rnd.randrange(5), rnd.uniform(.6, 1.1) if rnd.random() < lit else 0.)); y += r + rnd.uniform(.5, 1.8)
    return T


@shot("s04a", row="s04", at=0, frames=94)
def s04a(c, F):
    """From the saddle: the files ahead pour into the first tents with torches and horns."""
    exp = K.light("night"); X, Y0 = 46., -349.; T = narrow(X, Y0 + 14, 110, 12, 4.2, .45); stage(T, lambda x, y: abs(x - X) < 14 and y < Y0 + 130); w = lambda f: Y0 + 8.6 * f / 30; b = lambda f: .07 * math.sin(2 * math.pi * f / 13.6); cam_at = lambda f: (X - .4 + .5 * math.sin(f / 26), w(f), 2.5 + b(f))
    K.camp(c, [cam_at(1), cam_at(F)], F, lights=lambda t: (30 + 1.1 * (t["y"] - Y0) + 20 * t["seed"], 9999) if t["lit"] and t["seed"] < .6 else (-999, 9999), cut=lambda x, y: y > -120 or abs(x - X) > 120, forest_=False, animals_=False, market_=False)
    men = H.lanes(20, seed=51, x=(5.5, 46), y=(-2.9, 2.9), lane=1.95, gap=4.7, seconds=F / 30, k=(.96, 1.04), torches=.55); men[2]["v"] = H.KIT["w_horn"]; rd = H.ride(c, men, F, origin=(X, Y0), heading=90, ground=K.ground, lod=lambda r: 0 if r["x"] < 20 else 1, name="rush")
    H.lamps(c, rd, [i for i, r in enumerate(men) if r["v"] in H.TORCH][:5], F, power=130, reach=13); cam = track(F, lambda f: (cam_at(f), (X + .3, w(f) + 14, 1.9 + .6 * b(f)), 1.5 * math.sin(2 * math.pi * f / 27.2)), 27); quick(); near(cam, F, rd, tents=T); H.clearance([rd], F); return exp + .25


@shot("s04b", row="s04", at=94, frames=96)
def s04b(c, F):
    """Men start up in the dark; the tent in front of us loses its ropes and sinks, its lamp goes out."""
    exp = K.light("night"); X, Y = -52., -296.; cl = lambda x, y: math.hypot(x - X, y - Y) < 11; stage([big(X - 7.4, Y + 5.5, -60, .35, "bell2", 1, .9), big(X + 7.6, Y + 6, -120, .72, "bell2", 2, 1.1), big(X + 1, Y + 11, -90, .15, "round", 0, .8)], cl); a, z = V((X - 2.4, Y - 10.4, 1.35)), V((X - 1.4, Y - 9.4, 1.4))
    K.camp(c, [a, z], F, mood=1., cut=lambda x, y: y < Y - 14 or y > -150 or abs(x - X) > 90, forest_=False, animals_=False, market_=False); K.collapsing(c, "bell2", (X, Y), -100, start=40, dye=K.CREAM[2], lit=1.1, seed=.6, lod=0)
    import build_cast as C
    for i, (x, y, h, cl_, p) in enumerate(((-3.9, -2.6, -120, "startled", 0), (4.2, -1.8, 200, "look_past", 12), (3.4, -4.2, 170, "turn_back", 6))): C.spawn(c, "azap", cl_, (X + x, Y + y, 0), h, p, i % 3, i)
    S.spawn(c, "azap", "run", (X + 6.5, Y + 2.4, 0), heading=12, phase=4, variant=1, palette=2, start=20); men = [H.one("w_torch", x=-46, y=-6.1, coat=2, horse=1), H.one("w_spear", x=-52, y=-7.6, coat=4, horse=5, phase=9), H.one("w_torch_out", x=-60, y=-6.4, coat=0, horse=3, phase=4)]
    rd = H.ride(c, men, F, origin=(X + 30, Y - 0.), heading=0, lod=0, name="past"); H.lamps(c, rd, [0, 2], F, power=130, reach=13); track(F, lambda f: (a.lerp(z, f / F), (X + .3, Y, 1.45)), 30); quick(); return exp + .3


def canvas(c, cam, F, start, frames=11):
    """Tent cloth that falls across the lens: a solid folded sheet fixed to the camera, sliding down; it is black when it covers everything."""
    n, m_ = 46, 30; v, f, uv = [], [], []
    for j in range(m_):
        for i in range(n):
            u, w = i / (n - 1), j / (m_ - 1); fold = .050 * math.sin(u * 23 + 2.2 * w) + .028 * math.sin(u * 51 - 3 * w) + .10 * math.sin(u * 5 + 1.); v.append(((u - .5) * 3.2, (w - .5) * 2.6 + (.16 * math.sin(u * 7.3) + .06 * math.sin(u * 19)) * (1 - w) ** 2, -1.15 + fold * (.5 + .5 * w))); uv += []
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m_ - 1) for i in range(n - 1)]; me = bpy.data.meshes.new("fall"); me.from_pydata(v, [], f); me.polygons.foreach_set("use_smooth", [True] * len(f))
    m = bpy.data.materials.new("fall"); m.use_nodes = True; m["nopatch"] = 1; m.node_tree.nodes.clear(); k = kit._N(m); P = k("ShaderNodeSeparateXYZ", i0=k("ShaderNodeTexCoord").outputs["Object"]).outputs; nm = k("ShaderNodeSeparateXYZ", i0=k("ShaderNodeVectorTransform", props=dict(vector_type="NORMAL", convert_from="WORLD", convert_to="CAMERA"), Vector=k("ShaderNodeNewGeometry").outputs["Normal"]).outputs[0]).outputs
    t = k("ShaderNodeValue"); 
    for q, s in ((1, 1.), (start + 3, 1.), (start + frames + 2, 0.)): t.outputs[0].default_value = s; t.outputs[0].keyframe_insert("default_value", frame=q)
    sh = k.math("ADD", .30, k.math("MULTIPLY", nm[0], .75), clamp=True); low = k("ShaderNodeMapRange", i0=P[1], i1=-1.4, i2=1.0, i3=1., i4=.10).outputs[0]; e = k("ShaderNodeEmission", Color=(.42, .20, .075, 1), Strength=k.math("MULTIPLY", k.math("MULTIPLY", sh, low), k.math("MULTIPLY", t.outputs[0], .55)))
    k("ShaderNodeOutputMaterial", Surface=e.outputs[0]); me.materials.append(m); o = bpy.data.objects.new("fall", me); c.objects.link(o); o.parent = cam; o.visible_shadow = False
    for q, y in ((1, 3.4), (start, 2.1), (start + frames * .5, .95), (start + frames, .05), (F + 1, -.05)): o.location = (.0, y, 0); o.keyframe_insert("location", frame=q)
    linear(o); return o


@shot("s04c", row="s04", at=190, frames=151)
def s04c(c, F):
    """The rush goes deeper between the tents, men scattering out of the way; a loose sheet of canvas comes down over us, black."""
    exp = K.light("night"); X, Y0 = 46., -290.; pth = lambda y: X + 3.2 * math.sin((y - Y0) / 13.) - 2.0 * math.sin((y - Y0) / 29.); T = narrow(X, Y0 - 6, 74, 33, 3.1, .55, ("bell2", "round", "bell2"))
    for t in T: t["x"] += pth(t["y"]) - X; t["lit"] *= .72
    stage(T, lambda x, y: abs(x - X) < 16 and Y0 - 10 < y < Y0 + 76, fires=[]); D = lambda f: Y0 + 8.8 * f / 30; b = lambda f: .08 * math.sin(2 * math.pi * f / 13.6); cam_at = lambda f: (pth(D(f)), D(f), 2.3 + b(f))
    K.camp(c, [cam_at(1), cam_at(F)], F, mood=1., cut=lambda x, y: y > -80 or abs(x - X) > 90, forest_=False, animals_=False, market_=False, fires_=False); L_ = [(pth(y), y) for y in np.arange(Y0 - 20, Y0 + 130, 6.)]
    men = [H.one(v, x=x, y=y, coat=i % 8, horse=(i + 2) % 8, phase=i * 7, k=1. - .004 * i) for i, (v, x, y) in enumerate((("w_plain", 6.4, -1.1), ("w_torch", 9.5, .9), ("w_sabre_fwd", 13.8, -1.0), ("w_spear", 16.0, 1.1), ("w_torch_out", 20.5, -.6), ("w_helm", 24, 1.0), ("w_spear", 27.5, -.8), ("w_torch", 32, .7), ("w_lance", 36, -.9)))]; rd = H.ride(c, men, F, path=L_, s0=20, lod=lambda r: 0 if r["x"] < 21 else 1, glow=.4, name="rush2"); H.lamps(c, rd, [1, 4, 7], F, power=60, reach=11)
    for i, dy in enumerate((14, 19, 24, 31, 36, 40, 47, 52)): sd = (-1, 1)[i % 2]; S.spawn(c, "azap", "run", (pth(Y0 + dy) + sd * 2.9, Y0 + dy, 0), heading=(12 if sd > 0 else 168), phase=i * 5, variant=i % 3, palette=i, lod=0, start=max(1, int(dy / 8.8 * 30 - 62)))
    H.haze_cards(c, [(pth(Y0 + y) + a, Y0 + y, -1.5, wd, .28, .5, .3) for y, a, wd in ((62, 2, 20), (72, -3, 28), (84, 2, 40))], -90, F); sparks(c, (X - 4, Y0 + 6, 1.2, X + 4, Y0 + 56, 6.5), 90, F)
    cam = track(F, lambda f: (cam_at(f), (pth(D(f) + 9), D(f) + 12, 1.75 + .5 * b(f)), -9 * math.cos((D(f) - Y0) / 13.) * .35 + 1.2 * math.sin(2 * math.pi * f / 27.2)), 26); canvas(c, cam, F, F - 25); quick(); near(cam, F, rd, tents=T); return exp + .15


# ------------------------------------------------------------------ s33: Radu, from behind only
def hills(c, F, time_, cam, men, path, acts=("walk",), dust=(), s0=0.):
    import build_land as L
    s = L.plain(c, F, time_, False); rd = H.ride(c, men, F, path=path, s0=s0, acts=acts, ground=s.ground, lod=lambda m: 0 if m["x"] > -30 else 1, glow=0., name="troop"); return s, rd


def troop(banner=True, seed=3, n=22, x0=-3.5):
    """An Ottoman troop in pairs behind (minus x) or ahead of its leader."""
    rnd = random.Random(seed); M = [H.one("o_banner", x=x0 - 0.2, y=-1.9, coat=9, horse=2)] if banner else []
    for i in range(n): M.append(H.one(("o_lance", "o_sabre", "o_plain", "o_helm", "o_lance")[rnd.randrange(5)], x=x0 - 3.4 * (i // 2 + 1) + rnd.uniform(-.5, .5), y=(1.35 if i % 2 else -1.35) + rnd.uniform(-.25, .25), coat=(8, 9, 10, 11)[rnd.randrange(4)], horse=rnd.randrange(8), phase=rnd.randrange(60), k=rnd.uniform(.96, 1.04)))
    return M


@shot("s33a", row="s33", at=0, frames=109)
def s33a(c, F):
    """A troop of horse under an Ottoman banner crosses the plain at a walk; the hills stand ahead."""
    import build_land as L
    s = L.plain(c, F, "evening", False); g = s.ground; P = [(-9, -30), (-5, 0), (0, 40), (6, 90), (10, 180)]; M = [H.one("o_noble", x=60, y=0, horse=4), H.one("o_banner", x=57.2, y=1.9, coat=9, horse=2)] + troop(False, x0=56, n=18)
    H.ride(c, M, F, path=P, s0=0, acts=("walk",), ground=g, lod=lambda m: 0 if m["x"] < 50 else 1, glow=0., name="troop"); e = s.finish(); cam_move([(1, (7.4, -5.5, 1.75), (-.6, 22, 1.9)), (F, (6.4, -3.2, 1.8), (.6, 24, 2.0))], 42); return e


@shot("s33b", row="s33", at=109, frames=136)
def s33b(c, F):
    """Close behind the rider in the rich robe. He looks at the hills of home. We never see his face."""
    import build_land as L
    s = L.plain(c, F, "evening", False); g = s.ground; P = [(0, -30), (0, 200)]; M = [H.one("o_noble", x=33.6, y=0, horse=4), H.one("o_banner", x=37.4, y=2.7, coat=9, horse=2), H.one("o_lance", x=42, y=-2.9, coat=8, horse=1, phase=20), H.one("o_helm", x=45, y=3.3, coat=10, horse=6, phase=34), H.one("o_lance", x=49, y=-3.4, coat=11, horse=3, phase=9)]
    H.ride(c, M, F, path=P, s0=0, acts=("walk",), ground=g, lod=0, glow=0., name="troop"); e = s.finish(); w = lambda f: 1.5 * f / 30; track(F, lambda f: ((1.55 - .5 * ow(f, 0, F), -2.6 + w(f) + .5 * ow(f, 0, F), 2.35), (-.25, 3.6 + w(f), 1.95)), 38); return e


# ------------------------------------------------------------------ s37: the same moment, from inside a tent
CLOTH = [1]


def inside(c, F, light, base=9., riders=(), rough=1.):
    """A long low tent seen from within: the far wall and roof are lit through from outside by one moving lamp, so whatever passes between them throws its shadow on the cloth.
    light(f) -> (x, y, z, watts). Camera stands near (0, -3.2), looking along +Y."""
    exp = K.light("night"); K.glow_maps([]); K.make_ground(c, (0, 0)); m, n = kit._start("inside"); P = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeTexCoord").outputs["Object"]).outputs; m["nopatch"] = 1
    u = n.math("FRACT", n.math("DIVIDE", P[0], .92)); seam = n("ShaderNodeMapRange", props={"interpolation_type": "SMOOTHSTEP"}, i0=n.math("ABSOLUTE", n.math("SUBTRACT", u, .5)), i1=.462, i2=.488, i3=1., i4=.45).outputs[0]
    nz = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=n("ShaderNodeTexCoord").outputs["Object"], Scale=(1, 1, .4)).outputs[0], Scale=1.6, Detail=5.).outputs[0]; k = n.math("MULTIPLY", seam, n.math("ADD", .55, n.math("MULTIPLY", nz, .8))); col = n("ShaderNodeCombineColor", i0=n.math("MULTIPLY", k, .275), i1=n.math("MULTIPLY", k, .208), i2=n.math("MULTIPLY", k, .132)).outputs[0]
    if CLOTH[0]:                                             # the cloth is lit as if it faced the lamp outside: its shadows are then as exact as those on the ground (Eevee's translucent cloth loses them)
        nm = n("ShaderNodeCombineXYZ", i0=0., i1=.94, i2=.34).outputs[0]; n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfDiffuse", Color=col, Normal=nm).outputs[0], i1=n("ShaderNodeBsdfDiffuse", Color=n.mix(1., col, (.25, .25, .25, 1), "MULTIPLY")).outputs[0]).outputs[0])
    else: n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTranslucent", Color=col).outputs[0], i1=n("ShaderNodeBsdfDiffuse", Color=n.mix(1., col, (.25, .25, .25, 1), "MULTIPLY")).outputs[0]).outputs[0], Thickness=.004)          # without a thickness Eevee takes metres (the size of the object) and looks for shadows far behind the cloth
    prof = [(3.0, -.02), (2.97, .5), (2.93, 1.1), (2.88, 1.7), (2.80, 2.25), (2.35, 2.62), (1.5, 3.05), (.7, 3.40), (0., 3.62), (-1.0, 3.2), (-2.4, 2.5)]; xs = np.arange(-9.2, 9.21, .23); v = []; fc = []
    for i, x in enumerate(xs):
        s_ = abs(math.sin(math.pi * x / 2.76)) if True else 0
        for j, (y, z) in enumerate(prof): v.append((x, y + .05 * math.sin(x * 2.3 + j), z - .10 * s_ * math.sin(math.pi * min(1, j / 7)) + (0 if j else 0)))
    w = len(prof); fc = [(i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1) for i in range(len(xs) - 1) for j in range(w - 1)]; me = bpy.data.meshes.new("inside"); me.from_pydata(v, [], fc); me.materials.append(m); me.polygons.foreach_set("use_smooth", [True] * len(fc)); o = bpy.data.objects.new("inside", me); c.objects.link(o); o.visible_shadow = False
    C_ = K._Cloth()
    for x in (-3.4, 3.1): C_.rod((x, 0, 0), (x + .05, 0, 3.6), (.045, .038), 0, 9)
    C_.rod((-9, 0, 3.58), (9, 0, 3.58), (.045, .045), 0, 8); p = K._ob("poles", K._mesh("poles", C_.v, C_.f, [K._plain("tent_wood", (.060, .036, .021))], C_.uv, C_.m, True), c)
    l = bpy.data.lights.new("outside", "SPOT"); l.color = (1., .47, .17); l.spot_size = math.radians(118); l.spot_blend = .8; l.shadow_soft_size = .15; l.use_shadow_jitter = True; l.shadow_filter_radius = 2.5; o = bpy.data.objects.new("outside", l); c.objects.link(o)
    eu = None
    for f in range(0, F + 2):                                # each turn is written next to the one before: a jump from +180 to -180 degrees swings the lamp round inside the motion blur and gives one black frame
        x, y, z, e = light(f); o.location = (x, y, z); o.rotation_euler = (V((x * .55, 0, 1.3)) - V((x, y, z))).to_track_quat("-Z", "Y").to_euler("XYZ", *([eu] if eu else [])); eu = o.rotation_euler.copy(); l.energy = e; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f); l.keyframe_insert("energy", frame=f)
    linear(o); l2 = bpy.data.lights.new("fill", "POINT"); l2.color = (1., .55, .26); l2.energy = base; l2.use_shadow = False; l2.shadow_soft_size = .5; o2 = bpy.data.objects.new("fill", l2); c.objects.link(o2); o2.location = (1.5, 13., 3.4); quick(); E = bpy.context.scene.eevee; E.shadow_resolution_scale = 1.; E.shadow_ray_count = 2; E.shadow_step_count = 8; return exp          # one small set: a full shadow map fits, and the great shadows get smooth edges


def sleeper(c, x, y, h, col=(.075, .050, .035), L_=1.75):
    """A man asleep under his cloak: only the shape of it."""
    k = kit.Mesh(); m = 16; v = []; rows = 22
    for i in range(rows):
        t = i / (rows - 1); w = (.10 + .19 * math.sin(math.pi * min(1, t * 1.02)) ** .5) * (1 - .25 * t); z = (.10 + .20 * math.exp(-((t - .30) / .20) ** 2) + .12 * math.exp(-((t - .62) / .16) ** 2) + .10 * math.exp(-((t - .04) / .06) ** 2) + .08 * math.exp(-((t - .95) / .05) ** 2)) * (.35 if i in (0, rows - 1) else 1)
        v += [((t - .4) * L_, -math.cos(math.pi * j / (m - 1)) * w * (1 + .06 * math.sin(9 * t + j)), math.sin(math.pi * j / (m - 1)) ** .8 * z + .008 * math.sin(j * 2.2 + t * 21)) for j in range(m)]
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(rows - 1) for j in range(m - 1)]; 
    split = len(f)                                          # his head in a felt cap, on a rolled coat
    for (cx, cy, cz), (rx, ry, rz) in (((-.4 * L_ - .13, .02, .20), (.135, .115, .115)), ((-.4 * L_ - .15, 0, .07), (.13, .30, .075))):
        b = len(v); v += [(cx + rx * math.sin(math.pi * i / 8) * math.cos(math.pi * j / 6), cy + ry * math.sin(math.pi * i / 8) * math.sin(math.pi * j / 6), cz + rz * math.cos(math.pi * i / 8)) for i in range(9) for j in range(12)]; f += [(b + i * 12 + j, b + i * 12 + 12 + j, b + i * 12 + 12 + (j + 1) % 12, b + i * 12 + (j + 1) % 12) for i in range(8) for j in range(12)]
    me = bpy.data.meshes.new("sleeper"); me.from_pydata(v, [], f); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.materials.append(kit.mat_plain("cloak%d" % int(col[0] * 1000), col)); me.materials.append(kit.mat_plain("felt_cap", (.16, .12, .085))); me.polygons.foreach_set("material_index", [int(i >= split) for i in range(len(f))]); o = bpy.data.objects.new("sleeper", me); c.objects.link(o); o.location = (x, y, 0); o.rotation_euler.z = math.radians(h); return o


def passing(c, F, items, y=5.5): return H.ride(c, [H.one(v, x=x, y=dy, coat=i % 8, horse=i % 8, phase=i * 9, k=.97 + .02 * (i % 4)) for i, (v, x, dy) in enumerate(items)], F, origin=(0, y), heading=0, lod=0, name="shadow", glow=0.)


@shot("s37a", row="s37", at=0, frames=122)
def s37a(c, F):
    """Men asleep. Light comes up through the cloth, then the shadows of horses run across it."""
    lt = lambda f: (-7.5 + 13.5 * ow(f, 40, F + 30) + .4 * math.sin(f * .21), 12.6 + .3 * math.sin(f * .13), 1.55 + .16 * math.sin(f * .33), 5200 * ow(f, 34, 78) * (.92 + .06 * math.sin(f * .7) + .04 * math.sin(f * 1.61)))
    exp = inside(c, F, lt, 420.); passing(c, F, (("w_torch", -25, 0), ("w_spear", -30, .9), ("w_sabre", -35.5, -.4), ("w_torch_out", -41, .5), ("w_lance", -46, 0)))
    for x, y, h in ((-2.2, 1.1, 172), (.9, 1.5, 184), (2.9, .3, 160), (-.4, -.5, 178)): sleeper(c, x, y, h, (.085, .055, .036) if x < 0 else (.060, .062, .066))
    import build_cast as C
    C.timeline("s37_wake", F, [(0, "sit_ground"), (96, "s37_up", 9)]); C.spawn(c, "azap", "s37_wake", (4.0, 1.7, 0), 80, 0, 1, 3); track(F, lambda f: ((-.5 + .5 * f / F, -2.9 + .3 * f / F, 1.35), (.3, 2.4, 1.12)), 27); return exp


@shot("s37b", row="s37", at=122, frames=119)
def s37b(c, F):
    """They are awake now: three dark shapes against the cloth, great shadows of riders above them."""
    lt = lambda f: (3.8 * math.sin(f * .045 - .6), 12.4, 1.50 + .22 * math.sin(f * .19), 5800 * (.90 + .07 * math.sin(f * .62) + .04 * math.sin(f * 1.7)))
    exp = inside(c, F, lt, 330.); passing(c, F, (("w_sabre", -5, 0), ("w_torch", -10, .8), ("w_spear", -16, -.3), ("w_horn", -21, .5), ("w_torch_low", -26, 0), ("w_lance", -31, .8), ("w_sabre_fwd", -36.5, 0)))
    import build_cast as C
    C.timeline("s37_b1", F, [(0, "sit_ground"), (16, "s37_up", 9), (60, "s37_low", 14)]); C.timeline("s37_b2", F, [(0, "kneel"), (34, "startled", 9), (76, "s37_low", 16)])
    C.spawn(c, "azap", "s37_b1", (-1.35, .9, 0), 78, 0, 0, 0); C.spawn(c, "azap", "s37_b2", (.55, 1.3, 0), 100, 0, 1, 3); C.spawn(c, "azap", "s37_b1", (2.15, .6, 0), 112, 4, 2, 2); sleeper(c, -3.1, .4, 170)
    track(F, lambda f: ((.2, -3.3 + .4 * f / F, 1.05), (.2, 2.4, 1.40)), 29); return exp


@shot("s37c", row="s37", at=241, frames=98)
def s37c(c, F):
    """A herald runs between the tents with a torch; men in the doors stand still as he passes."""
    exp = K.light("night"); X, Y = 230., -262.; T = narrow(X, Y - 18, 90, 61, 4.0, .75); stage(T, lambda x, y: abs(x - X) < 14 and Y - 22 < y < Y + 80); a, z = (X - 1.9, Y - 4.0, 1.45), (X - 1.5, Y - 1.2, 1.5); K.camp(c, [a, z], F, mood=1., cut=lambda x, y: abs(x - X) > 100 or y > -120, forest_=False, animals_=False, market_=False)
    import build_cast as C
    S.spawn(c, "torchbearer", "run", (X + .3, Y + 16.5, 0), heading=-88, phase=0, variant=0, lod=0); S.spawn(c, "torchbearer", "run", (X + .8, Y + 27, 0), heading=-92, phase=9, variant=1, lod=0)
    l = bpy.data.lights.new("herald", "POINT"); l.color = (1., .47, .17); l.energy = 150; l.use_shadow = False; l.shadow_soft_size = .3; l.use_custom_distance = True; l.cutoff_distance = 13; o = bpy.data.objects.new("herald", l); c.objects.link(o); sp = S.SPEED["run"] / 30
    for f in (0, F + 1): o.location = (X + .55 + .035 * sp * f, Y + 16.1 - sp * f, 2.35); o.keyframe_insert("location", frame=f)
    linear(o)
    for i, (x, y, h, q) in enumerate(((-3.1, 9.5, 20, "still"), (3.2, 7.0, 160, "look_past"), (3.3, 14, 190, "still"), (-3.2, 18, -10, "look_past"), (3.1, 22, 200, "still"))): C.spawn(c, ("azap", "janissary")[i % 3 == 1], q, (X + x, Y + y, 0), h, i * 13, i % 2, i)
    track(F, lambda f: (tuple(V(a).lerp(V(z), f / F)), (X + .4, Y + 14, 1.45)), 32); quick(); return exp + .25


@shot("s37d", row="s37", at=339, frames=99)
def s37d(c, F):
    """One man's hand holds another man still. Outside, the riders go on past."""
    lt = lambda f: (-3.0 + 5.5 * f / F + .25 * math.sin(f * .24), 12.4, 1.50 + .16 * math.sin(f * .21), 5200 * (.90 + .07 * math.sin(f * .57) + .04 * math.sin(f * 1.5)))
    exp = inside(c, F, lt, 330.); passing(c, F, (("w_spear", -12, 0), ("w_torch", -18, .5), ("w_sabre", -24, 0), ("w_torch_out", -30.5, .7)))
    import build_cast as C
    C.hero(c, "azap", (.52, .35, 0), 86, acts=[(1, "kneel"), (22, "s37_rise", 12), (44, "kneel", 16)], head=[(1, 0, 0), (26, 14, -8), (60, 22, 6)], seed=3); C.hero(c, "guard", (-.27, .27, 0), 90, acts=[(1, "s37_rest"), (30, "s37_hold", 12)], head=[(1, 0, 0), (32, -24, 0)], seed=5)
    track(F, lambda f: ((-.15 + .25 * f / F, -2.2 + .22 * f / F, 1.05), (.16, 1.2, 1.02)), 42); return exp


def _poses():
    """My own poses, added to the cast's list (men on the ground, in the frame of build_cast)."""
    import build_cast as C
    def up(P, c): C.sit_ground(P, c); P.update(cro=S.V(3 * math.sin(c.a), 8, 0), hro=S.V(6 * math.sin(c.a + 1), -16, 0), hL=S.V(-.12, .34, .10), hR=S.V(.30, -.24, .62), eL=S.V(-.6, .8, .1))
    def low(P, c): C.sit_ground(P, c); P.update(cro=S.V(0, 34, 0), hro=S.V(5 * math.sin(c.a), -22, 0))
    def rest(P, c): C.kneel(P, c); P["cro"] = P["cro"] + S.V(0, -4, 0)
    def hold(P, c): rest(P, c); P["cro"] = P["cro"] + S.V(-7, 0, 3); P.update(hR=S.V(.07, -.60, 1.385), eR=S.V(-.55, -.4, -.8), mR=1., dR=S.V(.25, -.95, -.15), nR=S.V(0, -.15, -1), gR=C.GRIPS["relax"].copy())
    def rise(P, c): C.kneel(P, c); P["pel"] = P["pel"] + S.V(.05, 0, .10); P["prot"] = P["prot"] + S.V(0, 8, 0)
    def plea(P, c):
        c_ = C.S_gait(P, c.f % 22, "run"); j = .02 * c_; P["cro"] = P["cro"] * .5 + S.V(0, -4, 0); P["hro"] = P["hro"] * .5 + S.V(0, 6, 0); P.update(hL=S.V(.24 + j, .30, 1.66), hR=S.V(.24 - j, -.30, 1.70), eL=S.V(-.3, .9, -.5), eR=S.V(-.3, -.9, -.5), mL=1., mR=1., dL=S.V(.15, .1, 1), dR=S.V(.15, -.1, 1), nL=S.V(1, 0, -.1), nR=S.V(1, 0, -.1), gL=C.GRIPS["flat"].copy(), gR=C.GRIPS["flat"].copy())
    def beg(P, c): C.startled(P, c); P.update(hL=S.V(.26, .30, 1.62), hR=S.V(.26, -.30, 1.66), eL=S.V(-.3, .9, -.5), eR=S.V(-.3, -.9, -.5), dL=S.V(.15, .1, 1), dR=S.V(.15, -.1, 1), nL=S.V(1, 0, -.1), nR=S.V(1, 0, -.1))
    def lock(P, c):                                          # shield up and forward, a step into the line, spear leaning out
        C.still(P, c); P.update(fL=S.V(.34, .12, 0), fR=S.V(-.18, -.14, 0), pel=S.V(.03, 0, -.09), prot=S.V(-8, 5, 0), cro=S.V(-6, 6, 0), hro=S.V(6, -4, 0))
        if abs(P.get("wg", 0) - 1.16) < .01: P.update(hL=S.V(.36, .12, 1.26), bd=S.V(.30, .1, 1), sn=S.V(.97, .15, .08), hR=S.V(.27, -.28, 1.18), wd=S.V(.24, .02, 1))
    C.POSES.update(s41_lock=lock, s37_up=up, s37_low=low, s37_rest=rest, s37_hold=hold, s37_rise=rise, plea=plea, beg=beg); C.HANDSFREE = tuple(C.HANDSFREE) + ("s37_up", "s37_low", "s37_rest", "s37_hold", "s37_rise", "plea", "beg")
    S.FRAMES["plea"] = 22; S.SPEED["plea"] = 3.3; S.FRAMES["beg"] = S.FRAMES["startled"]
    for a in ("plea", "beg"):
        S.ACTIONS = tuple(S.ACTIONS) + (a,)
        for k in S.ONLY: S.ONLY[k] = tuple(S.ONLY[k]) + (a,)
_poses()


# ------------------------------------------------------------------ s38: hit the first tents, push deeper, reach the great pale tent. All travel is towards +Y (away from us, or left to right)
@shot("s38a", row="s38", at=0, frames=72)
def s38a(c, F):
    """Inside a narrow lane, low: riders burst past the lens from behind and stream ahead between lit tents; smoke glows at the far end."""
    exp = K.light("night"); X, Y0 = -150., -322.; T = narrow(X, Y0 - 10, 96, 2, 2.95, .72, ("round", "bell2", "bell2", "round")); T += [big(X + 1.2, Y0 + 96, -90, .4, "round", 1, 1.1, 1.2)]
    for t in T: t["s"] = 1.24 if t["kind"] == "bell2" else 1.0; t["lit"] *= .62; t["x"] += (.55 if t["x"] > X else -.55) if t["kind"] == "bell2" else 0
    stage(T, lambda x, y: abs(x - X) < 15 and y < Y0 + 104, fires=[]); w = lambda f: Y0 + 6.3 * f / 30; cam_at = lambda f: (X - 1.35 + .25 * math.sin(f / 23), w(f), .92 + .10 * f / F)
    K.camp(c, [cam_at(1), cam_at(F)], F, mood=lambda t: 1. if t["seed"] < .85 else 0., cut=lambda x, y: y > -120 or abs(x - X) > 90, forest_=False, animals_=False, market_=False, fires_=False)
    men = H.lanes(20, seed=8, x=(-26, 24), y=(-2.4, .3), lane=1.75, gap=4.1, seconds=F / 30, k=(.97, 1.03), torches=.42); rd = H.ride(c, men, F, origin=(X, Y0), heading=90, lod=lambda r: 0 if r["x"] < 16 else 1, glow=.4, name="lane")
    H.lamps(c, rd, [i for i, r in enumerate(men) if r["v"] in H.TORCH][:4], F, power=48, reach=10)
    for i, (dy, sd) in enumerate(((17, 1), (21, -1), (26, -1), (30, 1), (37, 1), (41, -1), (12, -1), (15, -1), (33, -1))): S.spawn(c, "azap", "run", (X + sd * 2.9, Y0 + dy, 0), heading=(20 if sd > 0 else 160) + (i * 37 % 50 - 25), phase=i * 5, variant=i % 3, palette=i, lod=0)
    H.haze_cards(c, [(X + a, Y0 + y, z, wd, k, .7, .5) for y, a, z, wd, k in ((40, 3, -.6, 18, .34), (46, -4, -.6, 24, .34), (56, 4, -1, 36, .36), (66, -5, -2, 48, .36), (78, 2, -3, 60, .36))], -90, F); sparks(c, (X - 3, Y0 + 5, 1.0, X + 3.5, Y0 + 40, 6.), 90, F)
    cam = track(F, lambda f: (cam_at(f), (X + .65, w(f) + 12, 1.22 + .15 * f / F), 1.4 * math.sin(f / 17)), 27); quick(); near(cam, F, rd, tents=T); H.clearance([rd], F); return exp + .05


def cloth_fight(c, F, tents, side, seed=3, dark=.86):
    """Struggling men as great shadows on the cloth of round tents: a skin 10 cm outside the wall and roof that only darkens what is behind it. side = degrees, the side the camera sees."""
    im = K.shadow_atlas(); rnd = random.Random(seed); v, uv, fc, sd = [], [], [], []; nu, a0 = 25, math.radians(74)
    for t in tents:
        k = t["s"]; q = K.KIND[t["kind"]]; r, hw, H_ = q["r"] * k + .12, q["hw"] * k, q["H"] * k; prof = [(r, .05), (r, hw * .5), (r + .10, hw - .12), (r + .16, hw + .06)] + [(r * (1 - w) + .16, hw + (H_ - hw) * (w - q["sag"] * 4 * w * (1 - w)) + .10) for w in (.12, .25, .4, .55, .7)]; s_ = rnd.random(); L_ = 0; b = len(v)
        for j, (rr, z) in enumerate(prof):
            L_ += 0 if not j else math.hypot(rr - prof[j - 1][0], z - prof[j - 1][1])
            for i in range(nu): a = a0 * (2 * i / (nu - 1) - 1); d = math.radians(side) + a; v.append((t["x"] + rr * math.cos(d), t["y"] + rr * math.sin(d), z)); uv.append((r * a, L_)); sd.append(s_)
        fc += [(b + j * nu + i, b + j * nu + i + 1, b + (j + 1) * nu + i + 1, b + (j + 1) * nu + i) for j in range(len(prof) - 1) for i in range(nu - 1)]
    me = bpy.data.meshes.new("cloth_fight"); me.from_pydata(v, [], fc); ul = me.uv_layers.new(name="UVMap"); ul.data.foreach_set("uv", [x for p in me.polygons for i in p.vertices for x in uv[i]]); me.attributes.new("sd", "FLOAT", "POINT").data.foreach_set("value", sd); me.polygons.foreach_set("use_smooth", [True] * len(fc))
    m = bpy.data.materials.new("cloth_fight"); m.use_nodes = True; m["nopatch"] = 1; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m); q = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]).outputs; at = n("ShaderNodeAttribute", props=dict(attribute_name="sd")).outputs["Fac"]; fr = K.drv(n, "frame*1.0"); keep = None
    for i, (u0, sc, sg, sp, row) in enumerate(((-1.35, 1.55, 1, .40, 2), (1.15, 1.75, -1, .36, 2), (3.3, 1.25, -1, .727, 1), (-3.5, 1.35, 1, .38, 2))):
        rn = n.math("FRACT", n.math("ADD", n.math("MULTIPLY", at, 7.3 + 3.1 * i), .29 * i)); mv = n.math("MULTIPLY", n.math("SINE", n.math("ADD", n.math("MULTIPLY", fr, .055 + .013 * i), n.math("MULTIPLY", rn, 6.28))), .22 if row == 2 else .9)
        U = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", n.math("SUBTRACT", q[0], u0), mv), sg / sc / K.CM), .5); W = n.math("DIVIDE", q[1], sc * K.CM); ok = n.math("MULTIPLY", n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", U, .5)), .48), n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", W, .5)), .49))
        col = n.math("FLOOR", n.math("FLOORED_MODULO", n.math("ADD", n.math("MULTIPLY", fr, sp), n.math("MULTIPLY", rn, 16.)), 16.)); tx = n("ShaderNodeTexImage", props=dict(image=im, extension="CLIP"), Vector=n("ShaderNodeCombineXYZ", X=n.math("DIVIDE", n.math("ADD", col, U), K.COLS), Y=n.math("DIVIDE", n.math("ADD", W, float(row)), K.ROWS)).outputs[0]).outputs[0]
        k = n.math("SUBTRACT", 1., n.math("MULTIPLY", n.math("MULTIPLY", tx, ok), dark)); keep = k if keep is None else n.math("MULTIPLY", keep, k)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfTransparent", Color=n("ShaderNodeCombineColor", i0=keep, i1=n.math("POWER", keep, 1.15), i2=n.math("POWER", keep, 1.3)).outputs[0]).outputs[0]); me.materials.append(m); o = bpy.data.objects.new("cloth_fight", me); c.objects.link(o); o.visible_shadow = False; return o


@shot("s38b", row="s38", at=72, frames=123)
def s38b(c, F):
    """Side on: riders are dark shapes against glowing canvas, and the fight is great shadows on it."""
    exp = K.light("night"); X, Y0 = 150., -330.; T = []; y = Y0 - 17
    for i in range(11): s = (1.32, 1.20, 1.38, 1.26)[i % 4]; r = 3.4 * s; y += r; T.append(big(X - 5.0 - r - .4 * (i % 2), y, (170, 187, 176, 190)[i % 4], (.12, .58, .31, .83, .45, .95, .22, .69, .07, .52, .37)[i], "round", (0, 2, 1, 4)[i % 4], (1.05, .80, 1.2, .92)[i % 4], s)); y += r + .25
    front = list(T); T += [big(X - 19.5, Y0 - 20 + i * 8.6, 180, (i * .37) % 1, "round", i, .6 + .3 * (i % 2), 1.45) for i in range(12)]
    stage(T, lambda x, y: X - 26 < x < X + 16 and y < Y0 + 110, fires=[]); w = lambda f: Y0 + 1.5 + 9.2 * f / 30; cam_at = lambda f: (X + 8.6 - .8 * f / F, w(f), 1.25)
    K.camp(c, [cam_at(1), cam_at(F)], F, mood=1., cut=lambda x, y: x > X + 14 or x < X - 90 or y > Y0 + 140, forest_=False, animals_=False, market_=False, fires_=False); cloth_fight(c, F, front, 0)
    men = H.lanes(24, seed=17, x=(-38, 13), y=(-2.0, 2.4), lane=2.0, gap=4.3, seconds=F / 30, k=(.93, .955), torches=.2, clear=lambda x, y: -1.0 < x < 5.9); rd = H.ride(c, men, F, origin=(X, Y0), heading=90, lod=0, glow=.35, name="side")
    H.lamps(c, rd, [i for i, r in enumerate(men) if r["v"] in H.TORCH][:3], F, power=26, reach=8)
    import combat                                          # real duels on foot between the riders and the cloth; the camera passes each one while its blow lands
    for i, (kd, a, b, y, t0) in enumerate((("lunge", "wal1", "jan_red", 9.65, -2), ("knock", "jan_green", "wal0", 18.85, 34), ("bind", "wal0", "jan_blue", 28.2, 62), ("lunge", "wal1", "jan_red", 36.0, 84))): combat.stage(c, F, f"s38b{i}", kd, a, b, (X - 4.0, Y0 + y), 90, t0)
    H.haze_cards(c, [(X - 24, Y0 + a, -1, 26, .22, 0, .6) for a in (2, 22, 42)], 0, F); sparks(c, (X - 3, Y0 - 4, .8, X + 3, Y0 + 40, 5.5), 70, F)
    cam = track(F, lambda f: (cam_at(f), (X - 6, w(f) + 1.2, 2.30)), 34); quick(); near(cam, F, rd); H.clearance([rd], F); return exp - .30


@shot("s38c", row="s38", at=195, frames=78)
def s38c(c, F):
    """Over their shoulders: the pale tent grows until it fills the picture."""
    exp = K.light("night"); stage((), lambda x, y: abs(x) < 10 and -200 < y < -122); w = lambda f: -163. + 9.1 * f / 30; cam_at = lambda f: (-.3, w(f), 2.15 + .15 * f / F)
    K.camp(c, [cam_at(1), cam_at(F)], F, mood=1., skip=lambda t: t["group"] == "ministerA", cut=lambda x, y: y < -175 or y > 60 or abs(x) > 110, forest_=False, animals_=False, market_=False); K.tent(c, "minister", (0, -112), -90, lit=.80, seed=.62, mood=2.)          # no K.furnish here: the empty seat is first seen in s39
    men = H.lanes(13, seed=29, x=(4.4, 13.5), y=(-5.4, 5.4), lane=1.75, gap=4.3, seconds=F / 30, k=(.94, .985), torches=.36, clear=lambda x, y: abs(y) < 1.2); rd = H.ride(c, men, F, origin=(0, -163), heading=90, lod=0, glow=.4, name="over")
    H.lamps(c, rd, [i for i, r in enumerate(men) if r["v"] in H.TORCH][:4], F, power=44, reach=10); knots(c, 3, door=1); H.haze_cards(c, [(a, y, -3, wd, .30, .5, 0) for a, y, wd in ((-22, -84, 62), (24, -80, 66), (0, -72, 90))], -90, F); sparks(c, (-8, -150, 1., 8, -118, 7.), 60, F)
    cam = track(F, lambda f: (cam_at(f), (.1, -112, 2.1 + 1.0 * ow(f, 0, F)), .6 * math.sin(f / 9), 54 + 17 * ow(f, -20, F + 4)), 54); quick(); near(cam, F, rd); H.clearance([rd], F); return exp


def knots(c, seed, clear_right=False, door=0):
    """The men who hold the great tent: uneven knots on both sides of the door, spears and small shields, dark against the cloth. The way to the door is free.
    door=1: five more stand shoulder to shoulder in the doorway, so that nobody sees the empty seat before s39. door=2: the same five walk to the left from the cut and stop at frames 40-43, while the dark rider of s38d covers them (the change of figure is a jump of pose)."""
    rnd = random.Random(seed)
    for i, (x, y, h, v) in enumerate(((-2.7, -121.0, -66, 2), (-3.5, -121.9, -80, 0), (-3.9, -120.5, -100, 2), (-4.7, -121.6, -62, 2), (-5.3, -120.4, -95, 1), (-6.9, -119.4, -75, 0), (-7.5, -120.3, -58, 2), (-9.4, -118.6, -60, 2),
                                      (3.2, -120.8, -112, 2), (3.9, -121.8, -96, 2), (4.7, -120.7, -128, 0), (5.3, -121.7, -110, 2), (7.6, -119.5, -118, 2), (8.3, -120.4, -100, 0), (6.1, -119.0, -90, 1))):
        if clear_right and x > 0: x, y = x + 3.2, y + .3
        S.spawn(c, "azap" if i % 5 == 4 else "janissary", "attack" if i % 4 != 2 else "idle", (x + rnd.uniform(-.15, .15), y + rnd.uniform(-.15, .15), 0), heading=h + rnd.uniform(-8, 8), phase=rnd.randrange(40), variant=v, palette=i, lod=0)
    for i, (x0, x1, y1, t) in enumerate(((-1.15, -2.75, -120.2, 1), (-.60, -2.20, -120.6, 1), (-.02, -1.62, -120.1, 1), (.56, -.94, -120.5, 1), (1.12, -.38, -120.0, 1)) if door else ()):
        at = (x0, -120.3 - .18 * (i % 2), 0); n = int(abs(x1 - x0) / S.SPEED["march"] * 30)
        if door == 1: S.spawn(c, "janissary", "idle", at, heading=-90 + 7 * (i - 2), phase=i * 17, variant=2, palette=i + 1, lod=0); continue
        A = [(S.spawn(c, "janissary", "idle", at, heading=-90 + 7 * (i - 2), phase=i * 17, variant=2, palette=i + 1, lod=0), 0, t), (S.spawn(c, "janissary", "march", (x0, (at[1] + y1) / 2, 0), heading=180, phase=0, variant=2, palette=i + 1, lod=0, start=t), t, t + n), (S.spawn(c, "janissary", "attack" if i % 2 else "idle", (x1, y1, 0), heading=-84 + 5 * i, phase=i * 13, variant=2, palette=i + 1, lod=0), t + n, 9999)]
        for ob, f0, f1 in A:
            for f in sorted({1, max(1, f0 - 1), max(1, f0), f1 - 1, f1}): ob.hide_render = not f0 <= f < f1; ob.keyframe_insert("hide_render", frame=max(1, f))


@shot("s38d", row="s38", at=273, frames=154)
def s38d(c, F):
    """In front of the pale tent: riders wheel and rear before the shields; at the end one man on foot carries his torch to the open door (s39 cuts in at (1.5, -122))."""
    exp = K.light("night"); stage((), lambda x, y: abs(x) < 14 and -200 < y < -122); A = lambda t: t["group"] == "ministerA"; cam_at = lambda f: (-9.4 + 3.8 * ow(f, 30, F + 6), -140. + 5.4 * ow(f, 30, F + 6), 1.30 + .12 * f / F)
    K.camp(c, [cam_at(1), cam_at(F)], F, skip=A, mood=1., cut=lambda x, y: y < -150 or y > 40 or abs(x) > 90, forest_=False, animals_=False, market_=False)
    K.tent(c, "minister", (0, -112), -90, lit=.80, seed=.62, mood=2.)          # no K.furnish here: the empty seat is first seen in s39
    M = [dict(v="w_torch_out", at=(-9.0, -135.), n=3, clip="wheel_r", h=86), dict(v="w_sabre", at=(.7, -141.2), n=19, clip="rear", h=93), dict(v="w_spear", at=(-5.0, -146.), n=36, clip="rear", h=95)]
    R = [H.ride(c, [H.one(m["v"], coat=i, horse=i + 1, phase=0)], F, origin=m["at"], heading=m["h"], acts=(("gallop", m["n"]), m["clip"], H.CLIPS[m["clip"]]["leave"]), lod=0, glow=.4, name=f"w{i}") for i, m in enumerate(M)]
    foot = H.ride(c, [dict(H.one("foot_torch", coat=2), horse=None)], F, origin=(1.62, -121.9 - 1.15 * F / 30), heading=91, acts=("led",), glow=.4, name="foot")
    H.lamps(c, R[0], [0], F, power=55, reach=10); H.lamps(c, foot, [0], F, power=45, reach=9); knots(c, 3, True, door=2); import combat; combat.stage(c, F, "s38d0", "lunge", "wal1", "jan_red", (-4.6, -125.6), -18, 72); combat.stage(c, F, "s38d1", "bind", "wal0", "jan_blue", (4.6, -126.0), -14, 62, 2); H.haze_cards(c, [(a, y, -3, wd, .30, .5, 0) for a, y, wd in ((-6, -90, 62), (20, -84, 70), (34, -96, 56))], -118, F, gone=(F - 62, F - 8)); sparks(c, (-8, -132, 1., 6, -119, 7.), 60, F)
    cam = track(F, lambda f: (cam_at(f), (-1.0 + 2.2 * ow(f, 56, F - 8), -118, 2.55 - .75 * ow(f, 60, F)), .5 * math.sin(f / 11), 50 + 10 * ow(f, 56, F)), 50); quick(); near(cam, F, *R, foot); H.clearance(R + [foot], F, [(x, y, .4) for x, y in ((-3.5, -121.9), (6.4, -121.5), (7.9, -120.4), (-4.7, -121.6))])
    for r in R + [foot]: print("CLEARANCE path", r.ob.name, [tuple(round(float(v), 1) for v in r.at(0, f)[:2]) for f in range(1, F + 1, 17)])
    return exp


# ------------------------------------------------------------------ s41 s42: the wall of the household guard, north-west of the red tents, so that the moon (south-east) stands behind it
WA = math.radians(138.); WR = 63.
def wall(r, s): return (r * math.cos(WA) - s * math.sin(WA), r * math.sin(WA) + s * math.cos(WA))          # r = metres out from the sultan, s = metres along the wall (to the right, seen from the enemy's side)
OUT = math.degrees(WA)


def guards(c, seed=4, files=(-17, 17), rows=3, gap=None, act="idle", dx=.92, r0=WR, lod=None, head=None):
    """Household guard shoulder to shoulder, rank behind rank, facing out. Small differences in place, turn and height of the shields."""
    rnd = random.Random(seed); s = files[0]
    while s < files[1]:
        for j in range(rows):
            if gap and gap(s, j): continue
            x, y = wall(r0 - 1.25 * j + rnd.uniform(-.10, .10), s + .46 * (j % 2) + rnd.uniform(-.09, .09)); S.spawn(c, "janissary", act, (x, y, 0), heading=OUT + rnd.uniform(-9, 9), phase=head(s, j) if head else rnd.randrange(S.FRAMES[act]), variant=2 if j == 0 or rnd.random() < .6 else 0, palette=rnd.randrange(4), lod=lod if lod is not None else 0 if j < 2 else 1)
        s += dx


def moonlit(c, F, cam, cut=None, posts=(), mood=1., **kw):
    exp = K.light("night"); K.camp(c, [cam], F, mood=mood, posts=posts, cut=cut, forest_=False, animals_=False, market_=False); K.stars(c, cam, n=1800); K.moon(c, cam, F=F, **kw)
    l = bpy.data.lights.new("moonlight", "SUN"); l.color = (1., .62, .36); l.energy = .30; l.use_shadow = False; o = bpy.data.objects.new("moonlight", l); c.objects.link(o); o.rotation_euler = V((-math.cos(math.radians(-42)), -math.sin(math.radians(-42)), -.16)).to_track_quat("-Z", "Y").to_euler(); return exp          # rim light from the moon's side


@shot("s41a", row="s41", at=0, frames=66)
def s41a(c, F):
    """He turns, and comes again: riders wheel about, dark against the low moon."""
    a = wall(101, -4); z = wall(99.5, -3.4); exp = moonlit(c, F, (*a, 1.3), lambda x, y: math.hypot(x, y) > 82 and (x * math.cos(WA) + y * math.sin(WA)) > 40, elev=6.6)
    M = [dict(v="vlad_plain", p=(86, -11), h=OUT + 86, n=2, k="wheel_r"), dict(v="w_torch_out", p=(81, -15), h=OUT + 88, n=9, k="wheel_r"), dict(v="w_spear", p=(76, -19), h=OUT + 90, n=14, k="wheel_r"), dict(v="w_sabre", p=(91, -17), h=OUT + 84, n=22, k="wheel_r")]
    R = [H.ride(c, [H.one(m["v"], horse=i + 1, **({} if i == 0 else dict(coat=i)))], F, origin=wall(*m["p"]), heading=m["h"], acts=(("gallop", m["n"]), m["k"], "gallop"), lod=0, name=f"t{i}") for i, m in enumerate(M)]
    for i in (1,): H.lamps(c, R[i], [0], F, power=110, reach=11)
    cam = track(F, lambda f: ((*V(a).lerp(V(z), f / F), 1.3), (*wall(60, .2), 4.9)), 50); quick(); near(cam, F, *R); H.clearance(R, F); return exp + .2


@shot("s41b", row="s41", at=66, frames=122)
def s41b(c, F):
    """The household guard before the sultan's quarters. Riders sweep past the front and cannot get in."""
    a = wall(94, -4.0); z = wall(91.5, -3.0); exp = moonlit(c, F, (*a, 1.7), lambda x, y: 62 < math.hypot(x, y) and (x * math.cos(WA) + y * math.sin(WA)) > 30, posts=[(*wall(60.2, q), -99, 1., 9999) for q in (-11, -3.5, 5, 13)], elev=6.8); guards(c, 4, (-19, 17), 3); import combat
    for i, (kd, a_, b, s_, t0, n) in enumerate((("knock", "jan_red", "wal0", -7.2, 12, 1), ("bind", "jan_green", "wal1", 1.2, 20, 2), ("lunge", "jan_blue", "wal0", 4.5, 52, 1))): combat.stage(c, F, f"s41b{i}", kd, a_, b, wall(66.0, s_), OUT + 90, t0, n)
    M = [dict(v="w_torch", p=(70.5, -13), h=OUT + 90, n=3, k="wheel_r"), dict(v="w_sabre", p=(74.5, -19.5), h=OUT + 90, n=16, k="wheel_r"), dict(v="w_spear", p=(69.5, -25), h=OUT + 90, n=46, k="wheel_r"), dict(v="w_torch_out", p=(72, -41), h=OUT + 90, n=95, k="wheel_r")]
    R = [H.ride(c, [H.one(m["v"], horse=i + 1, coat=i)], F, origin=wall(*m["p"]), heading=m["h"], acts=(("gallop", m["n"]), m["k"], "gallop"), lod=0, name=f"b{i}") for i, m in enumerate(M)]
    for i in (0, 3): H.lamps(c, R[i], [0], F, power=120, reach=12)
    cam = track(F, lambda f: ((*V(a).lerp(V(z), f / F), 1.7), (*wall(50, -1.2), 4.9)), 52); quick(); near(cam, F, *R); H.clearance(R, F); return exp + .2


@shot("s41c", row="s41", at=188, frames=88)
def s41c(c, F):
    """Along the front: shield after shield, white cap behind white cap. Nobody gives way."""
    a = wall(68.5, -13.5); z = wall(68.2, -12.2); exp = moonlit(c, F, (*a, 1.55), lambda x, y: (x * math.cos(WA) + y * math.sin(WA)) > 58, posts=[(*wall(59.4, q), -99, 1., 9999) for q in (-7, 0, 8, 16)]); import build_cast as C; rw = random.Random(3)
    C.timeline("s41_wave", F, [(0, "still"), (56, "s41_lock", 9)]); guards(c, 9, (-9, 24), 4, act="s41_wave", lod=0, head=lambda s, j: max(0, min(38, round(38 - 38 * (s + 9) / 33) - 2 * j + rw.randint(-2, 2))))          # head start: the near men lift their shields at frame 18, the far ones at frame 56
    men = [H.one(v, x=x, y=y, coat=i, horse=i, phase=i * 9) for i, (v, x, y) in enumerate((("w_torch", -11, 0), ("w_sabre", -17, 1.6), ("w_spear", -22, .3), ("w_torch_out", -27, 1.2)))]; rd = H.ride(c, men, F, origin=wall(73.5, 0), heading=OUT + 90, lod=0, name="far"); H.lamps(c, rd, [0, 3], F, power=420, reach=17)
    cam = track(F, lambda f: ((*V(a).lerp(V(z), f / F), 1.55), (*wall(61.2 + 1.6 * ow(f, 14, 50), 4), 1.55 - .15 * ow(f, 14, 50))), 48); import combat; combat.stage(c, F, "s41c", "knock", "jan_red", "wal0", wall(64.4, -4.4), OUT, 34); quick(); near(cam, F, rd); return exp + .2


def smoke_wall(c, F, cam, rs, seed=3, color=(.42, .24, .13), n=9, dens=.36, z=1.6):
    """Lit smoke in front of the line: several thin layers, none within 7 m of the lens."""
    rnd = random.Random(seed); P = []
    for r in rs: P += [(*wall(r, rnd.uniform(-13, 13)), q * .47, q, rnd.uniform(-.35, .35), dens * rnd.uniform(.7, 1.2)) for q in (rnd.uniform(5, 9) for _ in range(max(1, n // len(rs))))]
    smoke(c, P, cam, F, color=color, glow=.62)


@shot("s42a", row="s42", at=0, frames=100)
def s42a(c, F):
    """Among the household guard: we stand in the third rank and look over their shoulders into smoke."""
    a, z = (*wall(56.8, -1.6), 1.66), (*wall(57.4, -1.2), 1.66); exp = K.light("night"); K.camp(c, [a], F, mood=1., cut=lambda x, y: 57 < math.hypot(x, y) and abs(x * -math.sin(WA) + y * math.cos(WA)) < 26 and math.hypot(x, y) < 96, posts=[(*wall(64.8, q), -99, 1., 9999) for q in (-9, 7)], forest_=False, animals_=False, market_=False)
    guards(c, 14, (-8, 8), 2, gap=lambda s, j: j == 1 and -2.3 < s < -.3, r0=61.8, lod=0); men = H.lanes(5, seed=3, x=(-26, 4), y=(-2, 2), lane=2., torches=.5, seconds=F / 30); rd = H.ride(c, men, F, origin=wall(84, -9), heading=OUT + 90, lod=1, name="out"); H.lamps(c, rd, [i for i, m in enumerate(men) if m["v"] in H.TORCH][:2], F, power=140, reach=15)
    smoke_wall(c, F, a, (74, 79, 86)); track(F, lambda f: (tuple(V(a).lerp(V(z), f / F)), (*wall(75, .8), 1.7)), 36); quick(); return exp + .25


@shot("s42b", row="s42", at=100, frames=118)
def s42b(c, F):
    """Out of the smoke men run towards us with raised hands: their own side."""
    a, z = (*wall(59.9, .3), 1.55), (*wall(60.3, .2), 1.55); exp = K.light("night"); K.camp(c, [a], F, mood=1., cut=lambda x, y: 57 < math.hypot(x, y) and abs(x * -math.sin(WA) + y * math.cos(WA)) < 26 and math.hypot(x, y) < 96, posts=[(*wall(65.5, q), -99, 1., 9999) for q in (-8, 8.5)], forest_=False, animals_=False, market_=False)
    guards(c, 15, (-7, 7), 1, gap=lambda s, j: -.75 < s < 1.2, r0=63.2, lod=0); rnd = random.Random(8); import build_cast as C
    for i in range(15):
        r, s = 76.5 + 1.15 * i + rnd.uniform(-.4, .4), (-1, 1)[i % 2] * rnd.uniform(.4, 4.6); C.spawn(c, "azap", "plea" if i % 4 != 3 else "run", (*wall(r, s), 0), OUT + 180 + rnd.uniform(-5, 5) + (3 if s > 0 else -3) * .8, rnd.randrange(22), i % 3, i)
    smoke_wall(c, F, a, (76, 79, 83, 88), 5, n=14, dens=.42); track(F, lambda f: (tuple(V(a).lerp(V(z), f / F)), (*wall(75, .1), 1.45)), 40); quick(); return exp + .25


@shot("s42c", row="s42", at=218, frames=124)
def s42c(c, F):
    """The line closes: the gap in front of us fills with backs and shields, and the smoke comes over it. Nothing more is shown."""
    a, z = (*wall(58.8, .2), 1.62), (*wall(59.6, .2), 1.60); exp = K.light("night"); K.camp(c, [a], F, mood=1., cut=lambda x, y: 57 < math.hypot(x, y) and abs(x * -math.sin(WA) + y * math.cos(WA)) < 26 and math.hypot(x, y) < 96, posts=[(*wall(66.0, q), -99, 1., 9999) for q in (-8, 8.5)], forest_=False, animals_=False, market_=False)
    guards(c, 15, (-7, 7), 1, gap=lambda s, j: -1.0 < s < 1.35, r0=63.2, lod=0); import build_cast as C; rnd = random.Random(9)
    for i, (s0, s1, t) in enumerate(((-3.6, -.62, 8), (4.0, .98, 4), (-2.7, .18, 40))):          # three men step sideways into the gap, shoulder to shoulder
        n = int(abs(s1 - s0) / S.SPEED["march"] * 30); r = 62.35 if i < 2 else 61.75; o = S.spawn(c, "janissary", "march", (*wall(r, s0), 0), heading=OUT + (90 if s1 > s0 else -90), phase=0, variant=2, palette=i, lod=0, start=t); o2 = S.spawn(c, "janissary", "idle", (*wall(r, s1), 0), heading=OUT + rnd.uniform(-5, 5), phase=i * 9, variant=2, palette=i, lod=0)
        for ob, on in ((o, lambda f: f < t + n), (o2, lambda f: f >= t + n)):
            for f in (1, t + n - 1, t + n): ob.hide_render = not on(f); ob.keyframe_insert("hide_render", frame=f)
    for i in range(9): C.spawn(c, "azap", "beg", (*wall(69.0 + .9 * (i // 3) + rnd.uniform(-.2, .3), (-2.6, .2, 2.9)[i % 3] + rnd.uniform(-.5, .5)), 0), OUT + 180 + rnd.uniform(-14, 14), i * 11, i % 3, i)
    smoke_wall(c, F, a, (72, 75, 80), 6, n=8, dens=.60); track(F, lambda f: (tuple(V(a).lerp(V(z), ow(f, 0, F))), (*wall(75, .2), 1.5)), 42); quick(); return exp + .2


# ------------------------------------------------------------------ s44: the second force that never came
def treeline(c, F, X, a, z, ta, tz, lens, depth=60, sentry=None, tents=True):
    exp = K.light("moon", az=24, elev=13, strength=.95, color=(.80, .82, 1.), sky=[(0., (.050, .052, .068)), (.10, (.020, .024, .038)), (.5, (.0040, .0058, .0115))]) + .20; K.camp(c, [a, z], F, cut=lambda x, y: not tents or abs(x - X) > 130 or y > -270, forest_=False, animals_=False, market_=False, fires_=False); K.forest(c, a, depth=depth, gap=lambda x, y: abs(x - X) > 190, width=1100); K.stars(c, a)
    if sentry: S.spawn(c, "azap", "idle", (*sentry[:2], K.ground(*sentry[:2])), heading=sentry[2], phase=5, variant=2, palette=2, lod=0)
    track(F, lambda f: (tuple(V(a).lerp(V(z), f / F)), tuple(V(ta).lerp(V(tz), f / F))), lens); fogs = [(X + d, K.edge(X + d) + q, K.ground(X + d, K.edge(X + d) + q) + 1.9, 15, .12, .5) for q in (-46, -30, 7) for d in range(-60, 61, 15)]; smoke(c, fogs, a, F, color=(.16, .18, .24), glow=.55); return exp


@shot("s44a", row="s44", at=0, frames=134)
def s44a(c, F):
    """The far edge of the camp: the last tents, one sentry, and a dark wood."""
    X = -430.; return treeline(c, F, X, (X + 4, -309, 3.0), (X + 4.6, -312, 3.0), (X - 2, -405, 9.), (X - 2, -405, 9.), 30, sentry=(X + 9.5, -331, -100))


@shot("s44b", row="s44", at=134, frames=104)
def s44b(c, F):
    """Along the edge of the wood. Nothing between the trees."""
    X = -430.; e = K.edge(X); return treeline(c, F, X, (X - 8, e + 21, 9.6), (X - 3, e + 21, 9.6), (X + 16, e - 6, 12.4), (X + 21, e - 6, 12.4), 45, tents=False)


@shot("s44c", row="s44", at=238, frames=186)
def s44c(c, F):
    """Straight at the trees, slowly closer. Nothing moves."""
    X = -355.; e = K.edge(X); return treeline(c, F, X, (X, e + 44, 8.5), (X, e + 33, 9.2), (X, e - 5, 13.5), (X, e - 5, 13.5), 38, tents=False)


# ------------------------------------------------------------------ s53 s57
@shot("s53", row="s53", at=0, frames=228)
def s53(c, F):
    """The sultan on horseback, very small before the fog. The left side is free for his words."""
    import build_land as L
    s = L.fog_field(c, F, near=60); g = s.ground; M = [H.one("o_sultan", x=26, y=-6.6), H.one("o_plain", x=21.6, y=-9.6, coat=9, horse=5, phase=30), H.one("o_helm", x=20.2, y=-11.4, coat=10, horse=2, phase=11)]
    H.ride(c, M, F, heading=90, acts=("stand",), ground=g, lod=0, glow=0., name="sultan"); e = s.finish(); cam_move([(1, (0, -4, 2.6), (0, 60, 6.6)), (F, (0, -1.8, 2.55), (0, 60, 6.5))], 34); return e


@shot("s57", row="s57", at=0, frames=125)
def s57(c, F):
    """The dust of the army sinks, and one troop under an Ottoman banner is still standing there. Lower left stays free for the chapter title."""
    import build_land as L
    s = L.plain(c, F, "evening", False); g = s.ground; M = [H.one("o_noble", x=31, y=-4.6, horse=4)] + [dict(m, y=m["y"] - 6.2) for m in troop(x0=28.5, n=16, seed=5)]; M[1].update(heading=142, y=-7.4, x=29.6)
    H.ride(c, M, F, heading=90, acts=("stand",), ground=g, lod=0, glow=0., name="troop"); rnd = random.Random(2); old = set(bpy.data.objects); cam = (-2.6, 3.0, 1.9)
    smoke(c, [(rnd.uniform(-14, 26), y, q * .46, q, rnd.uniform(.3, .9), 1.) for y in (17, 19, 34, 38, 44, 52, 60) for q in (rnd.uniform(6, 13), rnd.uniform(6, 13), rnd.uniform(6, 13))], cam, F, color=(.86, .52, .26), glow=.8)
    for o in set(bpy.data.objects) - old:
        q = rnd.uniform(.40, .62)
        for f in range(1, F + 1, 8): o.color = (1, 1, 1, q * (1 - ow(f, 6, 92 + 20 * rnd.random())) + .03); o.keyframe_insert("color", frame=f)
    e = s.finish(); cam_move([(1, cam, (2.8, 30, 3.1)), (F, (-2.0, 4.6, 1.95), (3.2, 30, 3.0))], 38); return e


if __name__ == "__main__": main()
