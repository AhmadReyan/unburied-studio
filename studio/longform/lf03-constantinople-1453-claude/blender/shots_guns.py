"""LF03 rows s05(a) s14 s16 s17 s18 s26 s27 s28: the great gun, the battery, the breach at night, the men who carried their dead home.
Owner: the guns agent. Run through run_blender.py, see shotlib.py. Extra figures and poses (townspeople, flinch, carry, lift) are added to
build_soldiers at run time by wrapping its functions; that file itself is not edited."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random
import numpy as np
from mathutils import Matrix, noise
from mathutils.bvhtree import BVHTree
from shotlib import *
import build_cannon as G
import build_walls as W

_shot = shot
def shot(*a, **k):
    """As shotlib.shot, with shadow maps no finer than 3 cm: the picture is the same and torchlit frames take about half the time."""
    def deco(fn):
        def run(c, F):
            exp = fn(c, F)
            for o in bpy.context.scene.objects:
                if o.type == "LIGHT": o.data.shadow_maximum_resolution = .03
            return exp
        _shot(*a, **k)(run); return fn
    return deco


# ------------------------------------------------------------------ helpers
def fcurves(ob):
    import build_ships
    return build_ships._fcurves(ob.animation_data.action)


def cam_fn(c):
    """Camera position by frame, read from its keys (no scene evaluation)."""
    fc = sorted((k for k in fcurves(c) if k.data_path == "location"), key=lambda k: k.array_index); return lambda f: V([k.evaluate(f) for k in fc])


def shake(c, frame, amp=.05, dur=22, seed=0):
    """The blast reaches the camera: a short, decaying knock."""
    for fc in fcurves(c):
        if fc.data_path != "location": continue
        i = fc.array_index
        for k in fc.keyframe_points:
            t = k.co[0] - frame
            if 0 <= t < dur: k.co[1] += amp * (1 - t / dur) ** 2 * math.sin(t * (1.9 + .23 * i) + i * 2 + seed) * (1.3 if i == 2 else 1)
        fc.update()


def key_from(o, frames, fn):
    """fn(f) sets o; keys location, rotation, scale linearly."""
    for f in frames:
        fn(f)
        for p in ("location", "rotation_euler", "scale"): o.keyframe_insert(p, frame=f)
    linear(o)


def gone(o, first=None, last=None):
    """Visible only inside [first, last]."""
    if first: o.hide_render = True; o.keyframe_insert("hide_render", frame=first - 1); o.hide_render = False; o.keyframe_insert("hide_render", frame=first)
    if last: o.hide_render = False; o.keyframe_insert("hide_render", frame=last); o.hide_render = True; o.keyframe_insert("hide_render", frame=last + 1)


def fill(loc, target, power, size=3., color=(1., .85, .70), shadow=False):
    l = bpy.data.lights.new("fill", "AREA"); l.energy = power; l.size = size; l.color = color; l.use_shadow = shadow
    o = bpy.data.objects.new("fill", l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return o


# ------------------------------------------------------------------ extra poses and people
ACT = {}
_pose, _held, _look, _hat, _man = S.pose, S.held, S.look, S.hat, S.man


def action(name, frames, fn, speed=None, hold=(None, None)):
    """fn(P, kind, var, f) changes a base pose. One-shot actions get as many frames as the shot, plus slack for staggered phases."""
    ACT[name] = (fn, hold); S.FRAMES[name] = frames
    if name not in S.ACTIONS: S.ACTIONS = S.ACTIONS + (name,)
    if speed: S.SPEED[name] = speed


def _pose2(kind, var, act, f):
    if act not in ACT: return _pose(kind, var, act, f)
    P = S.base_pose(); r = ACT[act][0](P, kind, var, f); return P if r is None else r


def _held2(kind, v, act):
    if act in ACT: h = ACT[act][1]; return h(kind, v) if callable(h) else h
    if kind == "folk": return None, None
    return _held(kind, v, act)


S.KINDS["folk"] = 7             # 0 man, 1 woman, 2 old man, 3 priest, 4 young man, 5 old woman, 6 the surgeon. Plain period dress, assumed
S.PALETTE["folk"] = [((.20, .13, .075), (.10, .065, .04)), ((.075, .095, .12), (.16, .11, .07)), ((.24, .19, .125), (.085, .055, .04)), ((.17, .055, .035), (.12, .09, .06)), ((.11, .12, .07), (.15, .10, .065)),
                     ((.060, .013, .015), (.03, .02, .02)), ((.026, .024, .026), (.026, .024, .026))]      # 5 the surgeon, 6 priests


def _look2(kind, v):
    if kind != "folk": return _look(kind, v)
    d = _look("gunner", 1)
    d.update(hat="folk%d" % v, side=None, quiver=0, plate=None, arms=0, quilt=0, tuck=0., coat=S.A, sleeve=S.A, forearm=S.A, trouser=S.B_, sash=0, sashcol=(.07, .04, .025), baggy=1.0, boot=(.05, .03, .02), beard=int(v in (0, 2, 3)), bulk=1.0)
    d["skirt"] = (.46, .86, .60, .88, .40, .86, .84)[v]
    if v in (1, 5): d.update(bulk=.93, sash=S.B_)
    return d


def _hat2(F, h, R, at, q, K):
    if not h.startswith("folk"): return _hat(F, h, R, at, q, K)
    v = int(h[4]); X, Y, Z = R.T
    def ring(prof, col, m=16, **kw): F.loft([at(p[2] if len(p) > 2 else 0, 0, p[1]) for p in prof], X, Y, np.array([p[0] for p in prof]), np.array([p[0] for p in prof]) * .86, m, col=col, **kw)
    if v in (0, 4): ring([(.101, .030), (.106, .045), (.100, .085), (.075, .125), (.02, .150)], ((.16, .09, .05), (.10, .11, .13))[v == 4], rip=(.02, 7, 0))
    if v == 2:                                                   # bareheaded: white fringe and beard
        ring([(.099, .000, -.012), (.101, .035, -.014), (.088, .075, -.014), (.050, .108, -.012), (.01, .118, -.012)], (.42, .40, .37), caps=(False, True))
        F.ball(at(.040, 0, -.095), R @ S.rot(0, -14), (.078, .072, .085), 11, 7, col=(.46, .44, .41), rip=(.05, 7, 0))
    if v == 3:                                                   # priest: black cap, long grey beard
        ring([(.103, .028), (.108, .035), (.110, .150), (.112, .165), (.02, .170)], (.020, .019, .021)); F.ball(at(.045, 0, -.12), R @ S.rot(0, -14), (.070, .066, .115), 11, 7, col=(.20, .185, .17), rip=(.05, 7, 0))
    if v == 6: ring([(.100, .028), (.104, .034), (.104, .085), (.096, .098), (.02, .106)], (.018, .016, .017)); F.ball(at(-.01, 0, .02), R, (.100, .088, .05), 12, 6, col=HAIR_)
    if v in (1, 5):                                              # headscarf falling over the shoulders
        col = ((.40, .34, .25), (.10, .085, .08))[v == 5]; t = np.linspace(0, 1, 6); PI = math.pi
        F.loft([at(-.012 - .02 * a, 0, .045 - .27 * a) for a in t][::-1], X, Y, (.112 + .075 * t ** 1.6)[::-1], (.096 + .105 * t ** 1.6)[::-1], 20, arc=(.80, 2 * PI - .80), col=col, rip=(.03, 6, 0))
        ring([(.112, .040), (.110, .070), (.092, .110), (.055, .136), (.01, .145)], col, caps=(False, True))


HAIR_ = (.05, .03, .02)
BASKET = (.21, .135, .065)
def _man2(F, kind, v, act, f):
    bare = kind == "folk" and v in (1, 2, 3, 4, 5)                     # women and the young: a mouth where the men have a moustache
    if bare:
        loft = F.loft
        def soft(secs, *a, **k):
            if k.get("col") is not S.HAIR: return loft(secs, *a, **k)
            if v in (2, 3): k["col"] = ((.46, .44, .41), (.20, .185, .17))[v - 2]; return loft(secs, *a, **k)      # the old man and the priest: as their beards
            c = sum(secs) / len(secs); k["col"] = np.array(S.SKIN) * (.62, .42, .40); return loft([c + (q - c) * .55 - np.array((.006, 0, .012)) for q in secs], a[0], a[1], (.002, .006, .006, .002), (.002, .005, .005, .002), *a[4:], **k)
        F.loft = soft
    P = _man(F, kind, v, act, f); X, Y, Z = np.eye(3)
    if bare: del F.loft
    if act.startswith("bear") or act == "tip":
        c = P["load"]; T = S.rot(0, P.get("tilt", 0.)); u, x = T[:, 2], T[:, 0]
        F.loft([c + u * z for z in (-.17, -.15, -.05, .06, .13, .135)], x, Y, (.13, .15, .185, .205, .215, .20), (.15, .17, .215, .235, .245, .23), 16, col=BASKET, rip=(.03, 9, np.arange(6) * 1.6), caps=(True, False))
        full = P.get("full", 1.)
        F.loft([c + u * z for z in (.09, .09 + .07 * full, .09 + .115 * full, .09 + .125 * full)], x, Y, np.array((.200, .150, .08, .01)), np.array((.230, .17, .09, .01)), 12, col=(.085, .052, .030), rip=(.09, 5, np.arange(4) * 2.))
    if act == "shoulder":                                        # a sharpened stake on the right shoulder
        a, d = P["load"], S.unit(np.array([1., .06, .10])); F.loft([a + d * t for t in (-1.35, -1.3, 0, .9, 1.25)], S.frame_z(d, X)[:, 0], S.frame_z(d, X)[:, 1], (.055, .062, .058, .054, .006), (.055, .062, .058, .054, .006), 9, col=(.105, .066, .038))
    return P


S.pose, S.held, S.look, S.hat, S.man = _pose2, _held2, _look2, _hat2, _man2


def _bear(P, kind, v, f):
    """Walking with a full basket of earth held against the belly."""
    n = 36; S.FRAMES["march"], keep = n, S.FRAMES["march"]; q = _pose.__globals__["gait"](P, f, "march"); S.FRAMES["march"] = keep
    old = v in (2, 5); b = .012 * math.cos(4 * math.pi * f / n); P["prot"] = P["prot"] + S.V(0, 7 if old else -3, 0); P["hro"] = S.V(0, 4 if old else 2, 0); P["cro"] = P["cro"] * .4 + S.V(0, 10 if old else 0, 0)
    z = .98 if old else 1.02; x = .36 if old else .31
    P.update(abs=1., hL=S.V(x + .02, .215, z - .03 + b), hR=S.V(x + .02, -.215, z - .03 + b), eL=S.V(-.7, .7, -.4), eR=S.V(-.7, -.7, -.4), load=S.V(x + .05, 0, z + b))


def _shoulder(P, kind, v, f):
    n = 36; S.FRAMES["march"], keep = n, S.FRAMES["march"]; c = _pose.__globals__["gait"](P, f, "march"); S.FRAMES["march"] = keep; b = .014 * math.cos(4 * math.pi * f / n)
    P["cro"] = P["cro"] * .3; P["prot"] = P["prot"] * .5 + S.V(0, 3, -3); P.update(abs=1., hR=S.V(.36, -.20, 1.50 + b), eR=S.V(.2, -.8, -.7), hL=S.V(.06 + .16 * c, .27, .92), load=S.V(.02, -.19, 1.545 + b))


action("bear", 36, _bear, speed=S.SPEED["march"] * 32 / 36 * .97); action("shoulder", 36, _shoulder, speed=S.SPEED["march"] * 32 / 36 * .97)


def flinch(name, at, F, hard=1., crouch=.20):
    """Stand waiting, hunch before the shot, throw the arms over the ears at frame `at` (phase 0..10 = up to 10 frames earlier), come up slowly."""
    def fn(P, kind, v, f):
        t = f - at - 5; a = 2 * math.pi * f / 72; pre = S.ss((t + 34) / 24) * .45; hit = S.ss((t + 1) / 5) if t > -2 else 0.; up = S.ss((t - 34) / 40)
        k = max(pre * (1 - hit), 0) + hit * (1 - .55 * up); h = max(pre / .45 * (1 - hit), hit * (1 - .9 * up)); s = 1 if v % 2 else -1
        P["pel"] = S.V(-.10 * hit * hard, .02 * math.sin(a) * (1 - k), -.03 * k - crouch * hit * hard * (1 - .6 * up)); P["prot"] = S.V(s * 10 * k, 9 * k, 0)
        P["cro"] = S.V(s * 22 * k + 3 * math.sin(a), 16 * k, s * 4 * k); P["hro"] = S.V(s * 24 * k + 8 * math.sin(a + 1) * (1 - k), 18 * k, 0)
        P["fL"] = S.V(.20 + .05 * k, .13, 0); P["fR"] = S.V(-.06 - .14 * hit, -.13, 0); P["pR"] = 24 * hit
        ear = S.V(.05, .125, 1.665); dn = S.V(.12, .27, .90); m = S.ss(h)
        P["hL"] = dn * (1 - m) + ear * m + S.V(.18, .12, 0) * math.sin(math.pi * m); P["hR"] = P["hL"] * S.V(1, -1, 1); P["eL"], P["eR"] = S.V(-.3, 1, .1), S.V(-.3, -1, .1)
    action(name, F + 14, fn)


# ------------------------------------------------------------------ places
def field(c, flat=20., seed=4, trees=34, camp=(), cx=0., cy=0., wear=1.):
    """Open country outside Edirne: trampled ground round the gun, rolling grass, trees, a few tents. Returns ground(x, y)."""
    m = W.mats(); rng = random.Random(seed)
    def h(x, y):
        r = math.hypot(x - cx, y - cy); k = W.ss(r, flat, flat + 45); far = W.ss(r, 90, 700)
        return .05 * W.ns(x * .7, y * .7, 2) * (1 - k) + k * (1.5 * W.ns(x / 38, y / 38, 1) + .35 * W.ns(x / 9, y / 9, 5)) + far * (30 * W.ns(x / 330, y / 330, 3) + 15) - .03
    ax = lambda q: W.axis(q - 2600, q + 2600, q - 26, q + 26, .55, 1.13, 70)
    W.sheet("field", ax(cx), ax(cy), h, lambda x, y: wear * (1 - W.ss(math.hypot(x - cx, y - cy) + 6 * W.ns(x * .14, y * .14, 8), 9, 30)) * (.75 + .5 * W.ns(x * .4, y * .4, 3)), m["terrain"], c)
    g = W.Scatter(); gt = [W.tpl_grass(rng, 9, q) for q in (.16, .24, .34)]
    for _ in range(5200):
        a, r = rng.uniform(0, 6.283), 8 + abs(rng.gauss(0, 24)); x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        if W.ns(x * .12, y * .12, 88) > -.12 and (r > 15 or rng.random() < .15): g.add(rng.choice(gt), (x, y, h(x, y)), Matrix.Rotation(rng.uniform(0, 6.3), 3, 'Z'), rng.uniform(.7, 1.2), W.cl(rng.gauss(.4, .25)))
    g.obj("grass", [m["grass"]], c)
    P = kit.collection("props", c); tr = [W.tree(rng, m, P, 20 + i, far=True) for i in range(4)]
    for o in tr: o.hide_render = True
    for _ in range(trees):
        a, r = rng.uniform(0, 6.283), rng.uniform(75, 420); x, y = cx + r * math.cos(a), cy + r * math.sin(a); kit.instance(rng.choice(tr), "tree", c, (x, y, h(x, y) - .1), rng.uniform(0, 6), rng.uniform(.8, 1.5)).hide_render = False
    tents(c, camp, h); return h


def tents(c, spots, ground, seed=2):
    """Round Ottoman field tents: canvas wall and cone, a few in red (form after 16th-century miniatures, assumed for 1453)."""
    if not spots: return
    cloth = [kit.mat_plain("tent0", (.42, .35, .25), .95, .18, 3.), kit.mat_plain("tent1", (.30, .24, .17), .95, .18, 3.), kit.mat_plain("tent2", (.22, .035, .025), .95, .18, 3.)]; dark = kit.mat_plain("tentdark", (.02, .015, .012)); me = []
    for m in cloth:
        k = kit.Mesh()
        for i in range(14):
            a, b = 2 * math.pi * i / 14, 2 * math.pi * (i + 1) / 14; r = lambda q, R: (R * math.cos(q), R * math.sin(q)); sag = .93
            if i: k.face([(*r(a, 2.35), -.3), (*r(b, 2.35), -.3), (*r(b, 2.15), 1.45), (*r(a, 2.15), 1.45)], 0)
            else: k.face([(*r(a, 2.1), -.3), (*r(b, 2.1), -.3), (*r(b, 2.1), 1.45), (*r(a, 2.1), 1.45)], 1)
            z0, z1 = 1.32, 3.7; R0, R1 = 2.42, .05; mid = [(*r(q, (R0 + R1) * .5 * sag), (z0 + z1) * .5 - .06) for q in (a, b)]
            k.face([(*r(a, R0), z0), (*r(b, R0), z0), mid[1], mid[0]], 0); k.face([mid[0], mid[1], (*r(b, R1), z1), (*r(a, R1), z1)], 0)
        k.lathe([(.05, 3.6), (.05, 4.1), (.09, 4.16), (0, 4.3)], 6, mat=1); o = k.obj("tent", [m, dark], c, 50); o.hide_render = True; me.append(o)
    rng = random.Random(seed)
    for x, y, *s in spots: kit.instance(me[2 if rng.random() < .14 else rng.randrange(2)], "tent", c, (x, y, ground(x, y)), rng.uniform(0, 6), (s[0] if s else 1.) * rng.uniform(.9, 1.15)).hide_render = False


def tent_rows(rng, x0, x1, y0, y1, n): return [(rng.uniform(x0, x1), rng.uniform(y0, y1)) for _ in range(n)]


def open_gun(c, front=False, loose=True, **kw):
    """Orban's gun in its timber bed on open ground. front=False leaves out the rampart and its shutter (the trial at Edirne was no siege)."""
    g = G.build(c, "firing", **kw)
    for o in list(c.objects):
        if not front and o.name.split(".")[0] in ("Rampart", "Revetment", "ScreenFrame", "SCREEN"): o.hide_render = True
        if not loose and o.name.split(".")[0] in ("RAMMER", "RammerTrestles", "PLUG_spare", "LINSTOCK"): o.hide_render = True
    return g


def step_block(c, x, y, z, w=1.0, d=.9):
    m = kit.Mesh(); k = max(1, round(z / .24)); h = z / k; G.rnd.seed(int(abs(x * 100)))
    for i in range(k):
        for j in range(3): G.beam(m, (x - w / 2, y - d / 3 + j * d / 3, h * (i + .5)), (x + w / 2, y - d / 3 + j * d / 3, h * (i + .5)), d / 3 - .015, h - .01)
    return m.obj("step", G._tm(), c, 34)


def walk(P, f, n, v):
    """gait() at another cadence: n frames per cycle, v m/s."""
    a, b = S.FRAMES["march"], S.SPEED["march"]; S.FRAMES["march"], S.SPEED["march"] = n, v
    try: return _pose.__globals__["gait"](P, f, "march")
    finally: S.FRAMES["march"], S.SPEED["march"] = a, b


def mix(p, q, t): return {k: p[k] * (1 - t) + q[k] * t for k in p}
def moved(P, x):
    for k in ("fL", "fR", "pel"): P[k] = P[k] + S.V(x, 0, 0)
    return P


GROUND = {}
def siege(c, site=None, damage=0., x0=-70., x1=190., detail=.35, flat=13., city=False):
    """The walls, seen from outside. site = (x, y): a trampled level place for a gun; returns (ground(x, y), z of the site)."""
    W.build(c, x0, x1, damage=damage, detail=detail, bridge=False, city=city); T = W.terrain_fns(damage, W.BREACH_X, W.BREACH_HW)
    def ground(x, y):
        if y < W.MOAT_OUT: return T["out"](x, y)
        if y < W.MOAT_IN: return T["moat"](x, y)
        z = T["para"](x, y) if y < W.OW_F else T["peri"](x, y) if y < W.IW_F else T["city"](x, y)
        return max(z, T["mound"](x, y)) if damage and -37.9 < y < -12.4 and abs(x - W.BREACH_X) < W.BREACH_HW * 1.6 else z
    b = kit.Mesh(); b.box(x0 + 1, x1 - 1, W.MOAT_IN + .5, W.OW_F - 1, -9, .1); b.obj("backing", [kit.mat_ground("backing", amount=.3)], c)      # closes a gap at the moat edge
    if site is None: return ground, 0.
    for t in c.objects:
        if t.name.startswith("tree") and t.location.y < W.MOAT_OUT and math.hypot(t.location.x - site[0], t.location.y - site[1]) < 62: t.hide_render = True
    o = next(o for o in c.objects if o.name.startswith("ground_outside")); bv = BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]); gx, gy = site
    def base(x, y):
        h = bv.ray_cast(V((x, y, 500)), V((0, 0, -1)))[0]; return h.z if h else ground(x, y)
    z0 = max(base(gx + r * math.cos(a), gy + r * math.sin(a)) for r in (0, 4, 8, flat - 1) for a in np.linspace(0, 6.28, 14)) + .05
    def pad(x, y):
        r = math.hypot(x - gx, y - gy) + 2.5 * W.ns(x * .16, y * .16, 8); k = W.ss(r, flat, flat + 9); return (z0 + .05 * W.ns(x * .7, y * .7, 2)) * (1 - k) + (base(x, y) - .5) * k
    q = flat + 13; W.sheet("gun_site", W.axis(gx - q, gx + q, gx - q, gx + q, .5), W.axis(gy - q, gy + q, gy - q, gy + q, .5), pad, lambda x, y: .8 + .5 * W.ns(x * .4, y * .4, 3), W.mats()["terrain"], c)
    return (lambda x, y: max(pad(x, y), base(x, y)) if y < W.MOAT_OUT - .6 else ground(x, y)), z0


def put_at(c, before, loc, turn=0.):
    """Everything built since `before` moves as one to loc."""
    e = bpy.data.objects.new("site", None); c.objects.link(e); e.location = loc; e.rotation_euler.z = math.radians(turn)
    for o in list(c.objects):
        if o not in before and o is not e and o.parent is None: o.parent = e
    bpy.context.view_layer.update(); return e


def spread(rng, spots, F, c, kinds, act, ground, turn=None):
    for i, (x, y, hd) in enumerate(spots): S.spawn(c, kinds[i % len(kinds)], act, (x, y, ground(x, y)), hd, phase=rng.randrange(10 if act.startswith("flinch") else 60), variant=i % 2)


# ------------------------------------------------------------------ s05: how he got it
@shot("s05a", row="s05", at=0, frames=125)
def s05a(c, F):
    exp = look("low_sun", az=200, elev=13); gx, gy = 22., -122.; h, z = siege(c, (gx, gy), x0=-160, x1=430, flat=15, city=True)
    b = set(c.objects); open_gun(c, front=True, screen_angle=math.radians(80)); put_at(c, b, (gx, gy, z)); rng = random.Random(3)
    for i, (x, y, hd, k, a) in enumerate([(-3.2, -3.4, 60, "gunner", "idle"), (-4.4, -1.2, 40, "gunner", "idle"), (3.2, -3.2, 110, "gunner", "idle"), (-5.6, -5.0, 70, "janissary", "idle"), (-6.6, -4.2, 76, "janissary", "idle"), (4.9, -4.6, 100, "azap", "idle"), (6.2, -2.0, 95, "azap", "idle"), (-8.2, -1.4, 80, "janissary", "idle")]):
        S.spawn(c, k, a, (gx + x, gy + y, h(gx + x, gy + y)), hd, phase=i * 9, variant=(i + 1) % 2 if k != "janissary" else i % 3)
    S.crowd(c, "ottoman_standard", "idle", (gx - 13, gy + 1, gx - 9, gy + 2), 2, seed=2, heading=90, ground=h)
    S.crowd(c, "janissary", "idle", (gx - 34, gy + 14, gx - 12, gy + 20), 46, seed=5, heading=90, ground=h, lod=1); S.crowd(c, "azap", "idle", (gx + 12, gy + 14, gx + 40, gy + 22), 60, seed=6, heading=90, ground=h, lod=1)
    cam_move([(1, (gx - 11, gy - 17, z + 3.1), (gx + 1, gy + 4, z + 2.6)), (F, (gx - 8.2, gy - 15.2, z + 5.6), (gx + 1.8, gy + 9, z + 3.6))], 27); return exp


@shot("s05a2", row="s05", at=125, frames=79)
def s05a2(c, F):
    exp = look("low_sun", az=28, elev=16, sky=.42); h = field(c, trees=20); open_gun(c, loose=False)
    S.spawn(c, "gunner", "idle", (-2.75, .9, h(-2.75, .9)), 80, phase=10, variant=0); S.spawn(c, "gunner", "idle", (2.7, -.4, h(2.7, -.4)), 95, phase=40, variant=1)
    cam_move([(1, (-2.9, 8.3, 2.0), (-.25, 3.2, 1.72)), (F, (-.75, 6.0, 1.92), (-.03, 3.9, 1.83))], 34); return exp - .1


# ------------------------------------------------------------------ s14: dark bronze, shape not yet clear
def dark(c, az, elev=11, st=3.4): look("low_sun", az=az, elev=elev, strength=st, sky=.26); field(c, trees=10); open_gun(c, loose=False)


@shot("s14a", row="s14", at=0, frames=98)
def s14a(c, F):
    dark(c, 158, 13); cam_move([(1, (-.62, -.75, 2.34), (-.20, .35, 2.02)), (F, (-.66, 1.75, 2.50), (-.22, 2.95, 2.16))], 38); return .15


@shot("s14b", row="s14", at=98, frames=92)
def s14b(c, F):
    dark(c, 128, 15); cam_move([(1, (-1.25, 2.35, 2.45), (-.42, 3.15, 2.0)), (46, (-1.62, 3.9, 2.38), (-.42, 3.72, 1.98)), (F, (-1.35, 5.0, 2.2), (-.24, 3.96, 1.93))], 40); return .15


# ------------------------------------------------------------------ s16: the whole gun
def show_gun(c, az, elev, crew, trees=34):
    exp = look("low_sun", az=az, elev=elev); h = field(c, trees=trees, camp=[(30, 34), (38, 27), (44, 38), (36, 48), (55, 30), (-38, 40), (-47, 31), (-52, 44), (26, 52)]); open_gun(c, loose=False)
    for i, (x, y, hd, k, a, v) in enumerate(crew): S.spawn(c, k, a, (x, y, h(x, y)), hd, phase=(i * 23) % 60, variant=v)
    return exp, h
CREW = [(-2.75, 2.7, 0, "gunner", "idle", 0), (-2.9, -.7, 20, "gunner", "idle", 1), (-3.0, -3.1, 30, "gunner", "idle", 0), (2.8, 1.4, 170, "gunner", "idle", 1), (3.0, -2.6, 170, "gunner", "idle", 0)]


@shot("s16a", row="s16", at=0, frames=80)
def s16a(c, F):
    exp, h = show_gun(c, 150, 17, CREW + [(-6.2, -5.0, 45, "janissary", "idle", 0), (-7.2, -4.1, 42, "janissary", "idle", 1), (5.8, -5.0, 120, "azap", "idle", 1)])
    cam_move([(1, (-1.6, 5.4, 2.15), (-.1, 3.4, 1.8)), (F, (-6.3, 8.9, 2.45), (-.7, .7, 1.5))], 29); return exp


@shot("s16b", row="s16", at=80, frames=81)
def s16b(c, F):
    exp, h = show_gun(c, 128, 20, CREW[2:] + [(-2.6, 2.9, 20, "gunner", "idle", 1), (-3.0, .3, 40, "gunner", "idle", 0)], 14)
    cam_move([(1, (-3.4, 8.4, .75), (-.7, 3.2, 1.75)), (F, (-1.1, 8.0, .62), (-.35, 3.4, 1.85))], 30); return exp


@shot("s16c", row="s16", at=161, frames=72)
def s16c(c, F):
    exp, h = show_gun(c, 205, 22, [(3.0, -2.6, 170, "gunner", "idle", 0), (2.8, 1.4, 170, "gunner", "idle", 1), (-2.5, -.55, 5, "folk", "idle", 0), (-2.6, .95, -14, "gunner", "idle", 0)])
    cam_move([(1, (-5.6, -5.6, 2.55), (-.6, -1.9, 1.5)), (F, (-5.2, -3.6, 2.35), (-.5, -.9, 1.55))], 33); return exp


@shot("s16d", row="s16", at=233, frames=121)
def s16d(c, F):
    exp, h = show_gun(c, 200, 17, CREW + [(-5.2, 4.4, -20, "janissary", "idle", 0), (-6.3, 3.9, -12, "janissary", "idle", 2), (5.8, -5.0, 120, "azap", "idle", 1), (-5.4, -6.6, 40, "azap", "idle", 0)])
    cam_move([(1, (-13.4, -3.2, 2.5), (0, .2, 1.45)), (F, (-12.6, 5.6, 3.1), (0, .2, 1.6))], 31); return exp


# ------------------------------------------------------------------ s17: opened along its length
def cut_set(c, crew, az=212, elev=33):
    exp = look("day", az=az, elev=elev); h = field(c, trees=26); G.build(c, "cutaway")
    g = fill((-9.5, -2.6, 4.6), (0, -.2, 1.6), 270., 1.4, (1., .88, .70)); g.data.diffuse_factor = 0.; g = fill((-9.5, -.6, .7), (0, -.2, 1.2), 260., 2.6, (1., .86, .66)); g.data.diffuse_factor = 0.       # only a glint on the sawn metal, which slides along it as the camera moves
    for i, (x, y, hd, k, v) in enumerate(crew): S.spawn(c, k, "idle", (x, y, h(x, y)), hd, phase=20 + i * 17, variant=v)
    return exp, h


@shot("s17a", row="s17", at=0, frames=102)
def s17a(c, F):
    exp, h = cut_set(c, [(2.6, -1.4, 175, "gunner", 1)])
    cam_move([(1, (-5.0, 7.4, 2.8), (0, .9, 1.5)), (F, (-7.2, 4.6, 2.8), (0, .3, 1.6))], 31); return exp


@shot("s17b", row="s17", at=102, frames=123)
def s17b(c, F):
    exp, h = cut_set(c, [(-.9, 5.0, 185, "gunner", 0), (-.6, -5.1, 175, "gunner", 1)])
    cam_move([(1, (-11.6, 1.3, 2.7), (0, .6, 2.2)), (F, (-11.2, -1.1, 2.6), (0, -.35, 2.2))], 33); return exp


@shot("s17c", row="s17", at=225, frames=63)
def s17c(c, F):
    exp, h = cut_set(c, [(2.6, -1.4, 175, "gunner", 1)])
    q = fill((-4.0, -3.3, .75), (0, -.8, 1.6), 38., 1.1, (1., .88, .70)); q.data.diffuse_factor = 0.
    cam_move([(1, (-2.9, 2.5, 2.75), (.05, .1, 1.35)), (F, (-2.7, -.9, 2.45), (.05, -1.8, 1.32))], 30); return exp


@shot("s17d", row="s17", at=288, frames=138)
def s17d(c, F):
    exp, h = cut_set(c, [(-3.15, 1.05, 196, "gunner", 0), (2.6, -2.4, 175, "gunner", 1)]); r = G.BALL_R; b = G._put("ROLLING_BALL", G.ball_mesh("cannon_ball_roll", 1), c, (0, 0, 0)); x = -3.55; y0, y1 = 7.4, .28; a, e = 8, 84
    def go(f):
        u = max(0., min(1., (f - a) / (e - a))); u = 1 - (1 - u) ** 1.9; y = y0 + (y1 - y0) * u; back = .05 * math.sin(max(0, f - e) / 9.) * math.exp(-max(0, f - e) / 9.) if f > e else 0.
        y += back; b.location = (x, y, h(x, y) + r - .01); b.rotation_euler = ((y0 - y) / r + .7, .5, 0)
    key_from(b, range(1, F + 1), go)
    cam_move([(1, (-8.6, 3.4, 1.75), (-2.4, 2.4, 1.05)), (84, (-7.9, 1.2, 1.45), (-2.7, .75, .98)), (F, (-7.3, .7, 1.35), (-2.8, .65, .95))], 34); return exp


# ------------------------------------------------------------------ s18: the trial shot at Edirne
def trial(c, F, at):
    h = field(c, camp=[(34, 30), (41, 22), (47, 33), (38, 44), (56, 26), (60, 40), (30, 52)]); g = open_gun(c); step_block(c, -1.95, -2.98, .72); return h, g


@shot("s18a", row="s18", at=0, frames=99)
def s18a(c, F):
    exp = look("low_sun", az=215, elev=19); h, g = trial(c, F, 0)
    S.spawn(c, "gunner", "idle", (-1.95, -2.98, .72), 0, phase=30, variant=1, palette=2)
    for i, (x, y, hd, k, v) in enumerate([(-3.2, -2.2, 232, "gunner", 0), (-3.4, .8, 238, "gunner", 1), (-4.3, 2.3, 236, "gunner", 0), (3.0, -1., 280, "gunner", 1), (-6.6, -.6, 232, "azap", 1)]): S.spawn(c, k, "march", (x, y, 0), hd, phase=i * 7, variant=v, ground=h)
    for i, (x, y, hd, k, v) in enumerate([(-9.2, -6.2, 52, "folk", 0), (-10.1, -5.2, 46, "folk", 1), (-10.9, -6.3, 48, "folk", 2), (-8.4, -7.4, 56, "folk", 4), (-7.0, -8.0, 62, "janissary", 0)]): S.spawn(c, k, "idle", (x, y, h(x, y)), hd, phase=i * 13, variant=v, palette=i)
    cam_move([(1, (-14.6, -10.4, 2.8), (-3.4, -1.2, 1.7)), (F, (-12.6, -11.6, 2.6), (-2.8, -1.4, 1.8))], 33); return exp


@shot("s18b", row="s18", at=99, frames=119)
def s18b(c, F):
    at = 60; exp = look("low_sun", az=215, elev=19); h, g = trial(c, F, at)
    cam = cam_move([(1, (-9.0, 8.4, 1.75), (-1.1, -.5, 1.8)), (at, (-9.7, 8.9, 1.85), (-1.0, .5, 1.95)), (F, (-11.6, 10.0, 2.1), (-.9, 2.0, 2.7))], 30)
    S.spawn(c, "gunner", "shoot", (-1.95, -2.98, .72), 0, phase=42 - at, variant=1, palette=2)
    flinch("flinch", at, F)
    for i, (x, y, hd) in enumerate([(-3.9, -4.6, 75), (-5.6, -3.6, 65), (-7.2, -4.4, 60), (3.4, -5.2, 100), (4.6, -3.2, 120), (-5.2, -6.2, 70)]):
        S.spawn(c, ("gunner", "gunner", "azap", "gunner", "janissary", "janissary")[i], "flinch", (x, y, h(x, y)), hd, phase=(i * 3) % 9, variant=i % 2)
    G.fire(c, g, at, cam_fn(cam), F, ground=h, light=(.6, .7), wind=(.5, -.5))
    shake(cam, at + 1, .07)
    return exp



# ------------------------------------------------------------------ s26: the battery and the outer wall
def battery_set(c, gx, gy, n=5, gap=6.4):
    """Orban's gun and a line of lesser bombards, bedded in timber and stone, on one trampled strip before the walls."""
    h, z = siege(c, (gx, gy), x0=-160, x1=430, flat=22, city=True); G.rnd.seed(1453); guns = []
    b = set(c.objects); open_gun(c, front=False); put_at(c, b, (gx, gy, z)); big = next(o for o in c.objects if o.name.startswith("GUN_ROOT"))
    rng = random.Random(9)
    for i in range(n):
        s = (i + 1) * gap + 2.2; x = gx + (s if i % 2 == 0 else -s) * .62; x = gx + ([7.6, 13.2, 18.6, -7.6, -13.2][i] if n == 5 else s); y = gy + 1.6 + rng.uniform(-.4, .4)
        r = G.build_small(c, (x, y, h(x, y)), math.radians(rng.uniform(-3, 3)), f"SMALL_{i}"); guns.append(next(o for o in r.children if "_Gun" in o.name))
    bpy.context.view_layer.update(); return h, z, big, guns


def crew(c, h, x, y, act, small=True, seed=0):
    r = random.Random(seed); pts = [(-1.7, -1.9, 60), (1.8, -2.4, 112), (-2.3, -.4, 40)] if small else [(-3.3, -3.6, 60), (3.3, -3.6, 115), (-4.3, -2.2, 50), (4.1, -1.6, 120)]
    for i, (a, b, hd) in enumerate(pts): S.spawn(c, "gunner", act, (x + a, y + b, h(x + a, y + b)), hd, phase=r.randrange(10), variant=(i + seed) % 2)


@shot("s26a", row="s26", at=0, frames=112)
def s26a(c, F):
    exp = look("low_sun", az=208, elev=21); gx, gy = 34., -118.; h, z, big, g = battery_set(c, gx, gy); at = 73; flinch("flinch", at, F, 1.); flinch("flinch2", at + 4, F, 1.)
    for i, o in enumerate(g): p = o.matrix_world.translation; crew(c, h, p.x, p.y, "flinch" if i < 1 or i == 3 else "flinch2", True, i)
    crew(c, h, gx, gy, "flinch", False, 7)
    cam = cam_move([(1, (gx - 17.5, gy - 9.5, z + 2.5), (gx - 1.0, gy + 3.0, z + 1.6)), (F, (gx - 16.0, gy - 11.5, z + 3.8), (gx + .5, gy + 6., z + 2.5))], 33); k = cam_fn(cam); l = (-.7, .7)
    G.fire(c, big, at, k, F, ground=h, light=l, wind=(.9, .3), puff_count=40)
    G.fire(c, g[3], at + 4, k, F, .55, recoil=.15, ground=h, light=l, wind=(.9, .3), puff_count=22, seed=2); G.fire(c, g[0], at + 8, k, F, .55, recoil=.15, ground=h, light=l, wind=(.9, .3), puff_count=20, seed=3)
    shake(cam, at + 1, .06); return exp


@shot("s26b", row="s26", at=112, frames=72)
def s26b(c, F):
    """Reloading: the barrel still smokes, the next ball waits on its skid. Seven shots a day."""
    exp = look("low_sun", az=214, elev=24); gx, gy = 34., -118.; h, z, big, g = battery_set(c, gx, gy, 3)
    for i, (x, y, hd, k, a, v) in enumerate([(-2.6, 6.6, 262, "gunner", "attack", 0), (-1.9, 8.0, 250, "gunner", "idle", 1), (2.7, 5.6, 205, "gunner", "idle", 0), (-3.1, 1.2, 20, "gunner", "idle", 1), (-3.2, -3.0, 40, "gunner", "idle", 0)]): S.spawn(c, k, a, (gx + x, gy + y, h(gx + x, gy + y)), hd, phase=i * 15, variant=v)
    ball = G._put("NEXT_BALL", G.ball_mesh("cannon_ball_next", 2), c, (0, 0, 0)); r = G.BALL_R
    def go(f):
        y = 7.6 - 1.15 * ease((f - 1) / (F - 1)); x = gx - 1.95 + .0; ball.location = (x + 1.2, gy + y, h(x + 1.2, gy + y) + r - .02); ball.rotation_euler = ((7.6 - y) / r, .3, 0)
    key_from(ball, range(1, F + 1), go); cam = cam_move([(1, (gx - 6.8, gy + 11.6, z + 1.9), (gx - .3, gy + 2.8, z + 1.5)), (F, (gx - 5.2, gy + 12.4, z + 1.7), (gx - .1, gy + 3.4, z + 1.55))], 31); k = cam_fn(cam)
    M = big.matrix_world @ V((0, G.MUZZLE - .1, .1)); rng = random.Random(4); P = []
    for f0 in range(-80, F, 6):                                   # slow smoke curling out of the bore
        r0, s0, dx = rng.uniform(0, 6), rng.uniform(.45, .75), rng.uniform(.1, .5); P.append(dict(f0=f0, dust=0., pos=lambda t, dx=dx: M + V((dx * t * .8, .35 * (1 - math.exp(-2 * t)), .12 * t + .22 * t * t)), size=lambda t, s0=s0: s0 + .55 * t, alpha=lambda t: .62 * min(1, t * 3) * max(0., 1 - t / 2.8), heat=lambda t: 0., roll=lambda t, r0=r0: r0 + .5 * t))
    G.puffs(c, P, k, F, light=(.6, .7)); return exp


@shot("s26c", row="s26", at=184, frames=47)
def s26c(c, F):
    exp = look("low_sun", az=208, elev=21); gx, gy = 34., -118.; h, z, big, g = battery_set(c, gx, gy)
    ats = [(g[1], 7), (g[2], 19), (g[0], 29)]; flinch("flinch", 12, F)
    for i, o in enumerate(g): p = o.matrix_world.translation; crew(c, h, p.x, p.y, "flinch", True, i)
    cam = cam_move([(1, (gx + 26.5, gy + .2, z + 2.5), (gx + 8., gy + 3.2, z + 1.3)), (F, (gx + 25.8, gy + 2.6, z + 2.9), (gx + 8.5, gy + 4.6, z + 1.6))], 32); k = cam_fn(cam)
    G.fire(c, big, -45, k, F, ground=h, light=(-.6, .7), puff_count=24, dust=False)
    for i, (o, f) in enumerate(ats): G.fire(c, o, f, k, F, .58, recoil=.15, ground=h, light=(-.6, .7), wind=(-.4, .5), puff_count=24, seed=i + 4)
    shake(cam, 8, .03); shake(cam, 20, .04, seed=2); return exp


@shot("s26d", row="s26", at=231, frames=88)
def s26d(c, F):
    """Three balls: two scar the whole wall, the third brings it down. The models are changed inside the dust at frame `sw`."""
    exp = look("low_sun", az=232, elev=24); sw = 57; a = kit.collection("whole", c); b = kit.collection("broken", c)
    W.build(a, 20, 105, damage=0., detail=.5, bridge=False, city=False); W.build(b, 20, 105, damage=1., detail=.5, bridge=False, city=False)
    keep = ("inner_wall", "ivy"); drop = ("inner_wall", "inner_broken", "tower_fill", "stockade", "barrel", "shot")
    for o in a.objects:
        if not o.name.startswith(keep): gone(o, last=sw - 1)
    for o in b.objects:
        if o.name.startswith(drop): o.hide_render = True
        else: gone(o, first=sw)
    for q, yy in ((a, 0), (b, 0)):
        m = kit.Mesh(); m.box(21, 104, W.MOAT_IN + .5, W.OW_F - 1, -9, .1); o = m.obj("backing", [kit.mat_ground("backing", amount=.3)], q); gone(o, last=sw - 1) if q is a else gone(o, first=sw)
    cam = cam_move([(1, (45.0, -43.0, 4.4), (58.5, -18.5, 5.0)), (F, (47.2, -40.6, 4.2), (59.5, -18.5, 4.6))], 30); k = cam_fn(cam); gr = lambda x, y: .6; st = W.mats()["stone_o"]; st = kit.mat_plain("shard", (.40, .33, .25), .95, .3, 4.); l = (-.7, .7)
    ball = G.ball_mesh("cannon_ball_shot", 2)
    for i, (f, p, sz, n) in enumerate([(32, (55.5, -19.05, 5.6), .75, 34), (44, (62.5, -19.05, 4.6), .85, 40), (52, (58.5, -19.05, 5.0), 1.75, 90)]):
        o = G._put("SHOT", ball, c, (0, 0, 0)); d = V((-2.2, -17., .75))
        key_from(o, range(f - 3, f + 1), lambda q: setattr(o, "location", V(p) + d * (f - q))); gone(o, first=f - 3, last=f)
        G.burst(c, p, (0, -1, .12), f, F, k, sz, n, st, gr, 1., light=l, seed=i + 2, puff_count=[18, 20, 44][i], life=[1.5, 1.4, 1.25][i], floor=.3, chunk=.85)
        shake(cam, f, .05 + .03 * i, 16, i)
    rng = random.Random(8); P = []                                # the collapse: a curtain of dust along the whole length that falls
    for i in range(28):
        x = 43.5 + 30 * (i + rng.random()) / 28; zz = (1.8, 5.2, 8.6)[i % 3] + rng.uniform(-.9, .9); r0 = rng.uniform(0, 6); sz = rng.uniform(4.2, 6.2); lf = rng.uniform(.95, 1.5); out = rng.uniform(.5, 3.4) if x > 51 else rng.uniform(7.5, 10.)      # in front of the tower on the left
        P.append(dict(f0=51 + rng.randrange(3), dust=1., heat=lambda t: 0., pos=lambda t, x=x, zz=zz, out=out: V((x + 1.2 * t, -20.4 - out * (1 - math.exp(-4 * t)), zz * math.exp(-.35 * t) + .4)), size=lambda t, sz=sz: sz * (.35 + .65 * (1 - math.exp(-9 * t))) + 1.0 * t, alpha=lambda t, lf=lf: 1. if t < .32 else max(0., 1 - (t - .32) / lf), roll=lambda t, r0=r0: r0 + .5 * t))
    for i in range(24):                                           # and rolls over the ground towards the camera, which hides the change of model
        x = 54.5 + rng.uniform(-10, 9); y1 = rng.uniform(-38.2, -25); zz = rng.uniform(.6, 3.6)
        if i % 6 == 5: x, y1, zz = 50.7 + i * .03, -38.7, 2.4       # over the low wall in the right-hand corner
        if i % 6 == 4: x, y1, zz = 45.5 + i * .12, -31., 4. + i * .12
        r0 = rng.uniform(0, 6); sz = rng.uniform(5.5, 7.5); lf = rng.uniform(.75, 1.25)
        if i % 6 == 5: sz = 3.8
        P.append(dict(f0=46 + i % 6 % 5, dust=1., heat=lambda t: 0., pos=lambda t, x=x, zz=zz, y1=y1: V((x + .8 * t, -20.5 + (y1 + 20.5) * (1 - math.exp(-17 * t)), zz + .3 * t)), size=lambda t, sz=sz: sz * (.4 + .6 * (1 - math.exp(-14 * t))) + 1.2 * t, alpha=lambda t, lf=lf: 1. if t < .42 else max(0., 1 - (t - .42) / lf), roll=lambda t, r0=r0: r0 + .6 * t))
    G.puffs(c, P, k, F, light=l, floor=-.6); return exp


# ------------------------------------------------------------------ s27: the breach at night
NW, NE = 22., 100.
def night(c, detail=.55, moon=275, **over):
    kit.HAZE = (.022, .034, .062); exp = look("night", az=moon, elev=40, strength=over.get("strength", .55), sky=over.get("sky", .075))
    W.build(c, NW, NE, damage=1., detail=detail, bridge=False, city=False); T = W.terrain_fns(1., W.BREACH_X, W.BREACH_HW); bank = next(o for o in c.objects if o.name.startswith("stockade_bank"))
    bv = BVHTree.FromPolygons([v.co.copy() for v in bank.data.vertices], [tuple(p.vertices) for p in bank.data.polygons])
    def ground(x, y):
        z = T["para"](x, y) if y < W.OW_F else T["peri"](x, y)
        if y < W.MOAT_IN: z = T["moat"](x, y) if y > W.MOAT_OUT else T["out"](x, y)
        if -37.9 < y < -12.4 and abs(x - W.BREACH_X) < W.BREACH_HW * 1.6: z = max(z, T["mound"](x, y))
        h = bv.ray_cast(V((x, y, 60)), V((0, 0, -1)))[0]; return max(z, h.z) if h else z
    raw = ground; S0 = {i: raw(40 + i, -15.3) for i in range(41)}     # a trodden ledge along the back of the bank, where people can stand and work: assumed
    L_ = {i: sum(S0[max(0, min(40, i + k))] for k in range(-2, 3)) / 5 for i in S0}
    def ledge(x, y):
        t = max(0., min(39.999, x - 40)); i = int(t); z = L_[i] + (L_[i + 1] - L_[i]) * S.ss(t - i); return z - 2.0 * max(0., y + 14.25 + .2 * W.ns(x * .7, 5)) + .05 * W.ns(x * 1.7, y * 1.7, 4) - 3. * (1 - S.ss((x - 40) / 2)) - 3. * (1 - S.ss((80 - x) / 2))
    W.sheet("ledge", W.axis(40, 80, 40, 80, .25), W.axis(-16.3, -12.4, -16.3, -12.4, .15), ledge, lambda x, y: 1.2, W.mats()["terrain"], c)
    def ground(x, y): return max(raw(x, y), ledge(x, y)) if 40 < x < 80 and -16.3 < y < -12.4 else raw(x, y)
    m = kit.Mesh(); m.box(NW + 1, NE - 1, W.MOAT_IN + .5, W.OW_F - 1, -9, .1); m.obj("backing", [kit.mat_ground("backing", amount=.3)], c)
    return exp + over.get("ev", 0.), ground


def posts(c, pts, ground, h=2.2):
    m = kit.Mesh(); out = []
    for i, (x, y) in enumerate(pts): z = ground(x, y); G.log(m, (x, y, z - .3), (x + .05, y, z + h), .045, .04, 8); G.log(m, (x + .05, y, z + h - .3), (x + .05, y, z + h + .02), .075, .08, 8); out.append((x + .05, y, z + h))
    m.obj("torch_posts", G._tm(), c, 34); return out


def clear_way(c, pts, r):
    """Takes away the loose masonry within r metres (plan) of the line through pts, so that nothing stands in the lens or in the walkers."""
    P = [V((p[0], p[1])) for p in pts]
    def near(q):
        if (q - V((54., -4.2))).length < 2.3: return True         # the big wall fragment on the path behind the stockade
        for a, b in zip(P, P[1:]):
            d = b - a; t = max(0., min(1., (q - a).dot(d) / max(1e-9, d.length_squared)))
            if (q - a - d * t).length < r: return True
        return False
    for o in c.objects:
        if o.type != "MESH" or not o.name.startswith(("fallen_masonry", "fallen_core", "rubble", "loose_bricks")): continue
        me = o.data; up = {}; key = {}; M = o.matrix_world
        def root(i):
            while up.setdefault(i, i) != i: up[i] = up[up[i]]; i = up[i]
            return i
        ids = [key.setdefault(tuple(round(x, 2) for x in v.co), v.index) for v in me.vertices]
        for f in me.polygons:
            a = root(ids[f.vertices[0]])
            for k in f.vertices: up[root(ids[k])] = a
        bad = {root(ids[v.index]) for v in me.vertices if near((M @ v.co).to_2d())}
        if not bad: continue
        import bmesh
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[v for v in b.verts if root(ids[v.index]) in bad], context="VERTS"); b.to_mesh(me); b.free()


def walkers(c, lst, ground):
    """(x, y, heading, variant, action[, scale]) of the folk; the young are the same figures at a smaller size."""
    for i, (x, y, hd, v, a, *s) in enumerate(lst):
        o = S.spawn(c, "folk", a, (0, 0, 0) if s else (x, y, ground(x, y)), hd, phase=(i * 11) % 36, variant=v, palette=6 if v == 3 else i % 5, ground=None if s or a not in S.SPEED else ground)
        if s: o.scale = (s[0],) * 3; o.location = (x, y, ground(x, y))


@shot("s27a", row="s27", at=0, frames=80)
def s27a(c, F):
    exp, g = night(c); cam = cam_move([(1, (41.5, -4.2, 9.4), (60., -15.6, 5.4)), (F, (43.6, -5.0, 8.6), (60., -15.8, 5.6))], 30)
    T = posts(c, [(51., -11.6), (63.5, -11.4), (72.5, -12.0), (45., -12.6)], g); torches(c, T, (42.5, -4.6, 9), size=.55, lights=2, power=640., reach=30.)
    walkers(c, [(47 + i * 2.3, -7.1 + .3 * math.sin(i * 2.), 0, v, "bear" if i % 4 else "shoulder") for i, v in enumerate((0, 1, 4, 2, 5, 0, 1, 3, 4, 0))], g)
    walkers(c, [(53., -10.6, 270, 0, "bear"), (58.2, -10.9, 270, 1, "bear"), (66., -10.4, 270, 4, "shoulder")], g)
    for i, x in enumerate((50., 55.6, 61.5, 67.5, 70.)): S.spawn(c, "gunner" if i % 2 else "byzantine", "attack" if i % 2 else "idle", (x, -15.0, g(x, -15.0)), 270, phase=i * 9, variant=i % 2)
    raise_barrels(c, F, {53.: 10, 57.5: 26, 60.5: 44, 65.: 34}); return exp


def raise_barrels(c, F, when):
    """Gaps in the line of barrels that are filled during the shot: the barrel nearest to x is lowered into place at that frame."""
    B = [o for o in c.objects if o.name.startswith("barrel") and o.location.z > 6.2]
    for x, f0 in when.items():
        o = min(B, key=lambda o: abs(o.location.x - x)); B.remove(o); p = o.location.copy(); r = o.rotation_euler.copy()
        def go(f):
            u = S.ss((f - f0) / 26); o.location = p + V((0, .75 * (1 - u), .62 * math.sin(math.pi * min(1, u * 1.05)) - .95 * (1 - u))); o.rotation_euler = (r.x + .5 * (1 - u), r.y, r.z)
        key_from(o, range(1, F + 1), go)


def _tip(at):
    def fn(P, kind, v, f):
        t = f - at; k = S.ss((t + 14) / 14) * (1 - S.ss((t - 26) / 18)); b = math.sin(f * .09)
        P["fL"], P["fR"] = S.V(.24, .13, 0), S.V(-.10, -.13, 0); P["pel"] = S.V(.02 + .05 * k, .01 * b, -.03 - .05 * k); P["prot"] = S.V(0, 4 + 10 * k, 0); P["cro"] = S.V(0, 4 + 8 * k, 0); P["hro"] = S.V(0, 14, 0)
        x, z = .33 + .20 * k, .96 + .22 * k; P.update(abs=1., hL=S.V(x, .22, z - .02), hR=S.V(x, -.22, z - .02 + .10 * k), eL=S.V(-.7, .7, -.4), eR=S.V(-.7, -.7, -.2), load=S.V(x + .06, 0, z + .03), tilt=112 * k, full=1. - .95 * S.ss((t + 2) / 14))
    return fn


@shot("s27b", row="s27", at=80, frames=90)
def s27b(c, F):
    exp, g = night(c); action("tip", F + 1, _tip(54)); X = 58.; Y = -15.05
    z = g(X, Y); cam = cam_move([(1, (X - 5.4, -12.7, z + 1.75), (X + .3, -15.5, z + 1.05)), (F, (X - 4.3, -12.1, z + 1.6), (X + .5, -15.6, z + 1.0))], 31); k = cam_fn(cam)
    T = posts(c, [(X - 1.9, -12.9), (X + 5.6, -13.6)], g); torches(c, T, (X - 4.8, -12.4, z + 1.7), size=.45, lights=2, power=300., reach=20.)
    S.spawn(c, "folk", "tip", (X + .5, Y, g(X + .5, Y)), 268, variant=1, palette=1); S.spawn(c, "gunner", "attack", (X - 1.9, Y + .1, g(X - 1.9, Y + .1)), 262, phase=6, variant=0); S.spawn(c, "folk", "idle", (X + 2.2, Y + .5, g(X + 2.2, Y + .5)), 250, phase=30, variant=2, palette=2)
    walkers(c, [(X + 5., -12.3, 180, 4, "shoulder"), (X + 7.4, -12.2, 180, 0, "bear")], g); raise_barrels(c, F, {X - .7: 4, X + 2.4: 24})
    rng = random.Random(3); me = [G.rock_mesh(9, .05), G.rock_mesh(11, .035)]; m = kit.mat_plain("clod", (.125, .085, .052), 1., .4, 9.)
    for q in me: q.materials.clear(); q.materials.append(m)
    for i in range(80): G._throw(c, me[i % 2], (X + .5 + rng.gauss(0, .13), Y - .68 + rng.gauss(0, .07), g(X + .5, Y) + 1.02 + rng.uniform(0, .1)), (rng.gauss(0, .3), -.6 + rng.gauss(0, .25), rng.uniform(-.4, .2)), (3, 5, 2), 52 + int(16 * rng.random()), F, lambda x, y: g(x, y) + .02, rng.uniform(.6, 1.7), bounce=0.)
    return exp


def night_wall(c, X, Y, zb):
    """What is left of the outer wall, built from real blocks, end on to the breach."""
    sk, co = kit.Mesh(), kit.Mesh(); r = random.Random(5); f = W.Fr((X - 11, Y), (X + 3.4, Y)); top = W.Top(5.2 + zb, lambda u: zb + 4.2 + .9 * W.ns(u * .7, 3) - .5 * max(0., u - 9.5)); W.block_wall(sk, co, f, 0, f.L, zb - 1, top, 1.6, r, seed=4., spall=1.); m = W.mats()
    sk.obj("stub", [m["stone_o"]], c, merge=False); co.obj("stub_core", [m["core"]], c)


def ball_pair(c, F, soft):
    """The same view twice: a ball meets stone, a ball meets earth."""
    kit.HAZE = (.022, .034, .062); exp = look("night", az=300, elev=36, strength=.75, sky=.09); at = 69 if not soft else 43;      # in the pauses after "into stone" and "it just sinks"
    rng = random.Random(6); m = W.mats(); zb = 0.
    def gr(x, y): return .10 * W.ns(x * .5, y * .5, 2) + .05 * W.ns(x * 2, y * 2, 3)
    H = [0.]
    P0 = V((0, -.0, 1.95))
    def bank(x, y):
        n = .22 * W.ns(x * .55, y * .55, 7) + .09 * W.ns(x * 1.9, y * 1.9, 8) + .035 * W.ns(x * 5, y * 5, 9); return max(gr(x, y) - .05, 3.5 * W.ss(y, -2.5, .9) * (1 - W.ss(abs(x), 6, 9)) + n)
    W.sheet("ground", W.axis(-60, 60, -9, 9, .25), W.axis(-60, 60, -9, 6, .25), gr, lambda x, y: 1.1, m["terrain"], c)
    if not soft: night_wall(c, 0, 0, zb); surf = 0.
    else:
        o = W.sheet("bank", W.axis(-9, 9, -9, 9, .10), W.axis(-3.4, 2.4, -3.4, 2.4, .08), bank, lambda x, y: 1.3, m["terrain"], c); surf = next(y for y in np.arange(-3, 2, .01) if bank(0, y) > P0.z)
        k = kit.Mesh(); r = G.rnd; r.seed(5)
        for i in range(34): x = -8 + i * .5 + rng.gauss(0, .06); G.log(k, (x, 1.0, 1.8), (x + rng.gauss(0, .1), 1.05, 4.6 + rng.uniform(-.5, .5)), .13, .10, 8)
        for i in range(60): x = rng.uniform(-7, 7); y = rng.uniform(-1.6, .9); a = rng.gauss(0, .5); z = bank(x, y); G.log(k, (x, y, z - .05), (x + 1.1 * math.cos(a), y - .3, bank(x + 1.1 * math.cos(a), y - .3) + rng.uniform(0, .14)), .022, .012, 6)
        k.obj("stakes", G._tm(), c, 34); br = kit.Mesh()
        cask = G.barrel_mesh(True)
        for i in range(12): G._put("cask", cask, c, (-6.2 + i * 1.12 + rng.gauss(0, .07), .75, 3.35), (rng.gauss(0, .06), rng.gauss(0, .06), rng.uniform(0, 6)), 1.15)
    for _ in range(110 if not soft else 40):
        x, y = rng.uniform(-8, 8), -abs(rng.gauss(0, 2.4)) - (.4 if not soft else 2.8); G._put("stone", G_rock(rng.randrange(4)), c, (x, y, gr(x, y)), [rng.uniform(0, 6) for _ in range(3)], rng.uniform(.4, 1.6))
    cam = cam_move([(1, (-5.6, -7.0, 1.75), (.1, -.3, 1.95)), (F, (-4.7, -6.2, 1.8), (.1, -.3, 1.9))], 33); k = cam_fn(cam)
    torches(c, [(-3.6, -2.7, 2.3)] if not soft else [(-3.9, -3.0, 2.3)], (-4, -8, 2), size=.45, lights=1, power=330., reach=18.); pm = kit.Mesh(); G.log(pm, (-3.6 if not soft else -3.9, -2.7 if not soft else -3.0, -.2), (-3.6 if not soft else -3.9, -2.7 if not soft else -3.0, 2.32), .05, .045, 8); pm.obj("post", G._tm(), c, 34)
    b = G._put("SHOT", G.ball_mesh("cannon_ball_shot", 2), c, (0, 0, 0)); d = V((.55, -5.2, .42))
    if not soft:
        hit = P0 + V((0, -.30, 0)); key_from(b, range(at - 3, at + 1), lambda f: setattr(b, "location", hit + d * (at - f))); gone(b, first=at - 3, last=at)
        G.burst(c, P0, (-.12, -1, .15), at, F, k, .95, 90, kit.mat_plain("shard", (.34, .29, .22), .95, .3, 4.), gr, .75, NIGHT, (-.7, .5), 3, 30, .8, 2.2, 0., .7)
        dent = kit.mat_plain("shard_core", (.10, .08, .06), 1., .5, 6.); o = G._put("scar", G.rock_mesh(41, .62), c, (0, .12, 1.95), (.4, .2, 1.), 1.); o.scale = (1.25, .45, 1.1); o.data.materials.clear(); o.data.materials.append(dent); gone(o, first=at + 1)
        for i in range(3): G._throw(c, G.shard_mesh(50 + i, .24, G.mats()["stone"]), hit, (rng.uniform(-3, 2), rng.uniform(-6, -3), rng.uniform(1, 4)), (6, 3, 5), at, F, gr, 1., "ball_piece")
        shake(cam, at, .06, 18)
    else:
        s0 = V((0, surf - .34, P0.z)); sink = V((-.02, .33, -.03))
        def go(f):
            if f <= at: b.location = s0 + d * (at - f)
            else: u = 1 - math.exp(-(f - at) / 3.2); b.location = s0 + sink * u + V((0, 0, -.05 * S.ss((f - at - 8) / 16)))
            b.rotation_euler = (-.3 + min(0, f - at) * .1, .4, 0)
        key_from(b, range(at - 3, F + 1), go); gone(b, first=at - 3)
        ring = kit.Mesh()                                          # the lip of earth pushed up round the hole
        lip = W.sheet("lip", W.axis(-.95, .95, -.95, .95, .05), W.axis(-.95, .95, -.95, .95, .05), lambda x, y: .17 * math.exp(-((math.hypot(x, y) - .50) / .15) ** 2) * (1 + .9 * W.ns(x * 5, y * 5, 2)) - .06 - .5 * max(0, .36 - math.hypot(x, y)), lambda x, y: 1.4, m["terrain"], c)
        nrm = V((0, -(bank(0, surf + .3) - bank(0, surf - .3)) / .6, 1)).normalized(); lip.rotation_euler = nrm.to_track_quat("Z", "Y").to_euler(); lp = V((0, surf + .01, P0.z - .02))
        key_from(lip, range(at - 1, at + 14), lambda f: (setattr(lip, "location", lp - nrm * .3 * (1 - S.ss((f - at + 1) / 7))), setattr(lip, "scale", (1, 1, 1)))); gone(lip, first=at)
        em = kit.mat_plain("clod", (.125, .085, .052), 1., .4, 9.); G.burst(c, s0, (0, -.75, .65), at, F, k, .5, 130, em, lambda x, y: bank(x, y), 1., NIGHT, (-.7, .5), 5, 9, .55, 1.0, 0., .42); shake(cam, at, .022, 12)
    return exp


NIGHT = dict(lit=(.30, .185, .10), shade=(.030, .030, .042), dust=(.20, .125, .07), strength=1.)       # smoke and dust lit by a torch
_R = {}
def G_rock(i):
    try: _R[i].name
    except (KeyError, ReferenceError): _R[i] = G.rock_mesh(60 + i, .2)
    return _R[i]


@shot("s27c", row="s27", at=170, frames=92)
def s27c(c, F): return ball_pair(c, F, False)


@shot("s27d", row="s27", at=262, frames=68)
def s27d(c, F): return ball_pair(c, F, True)


@shot("s27e", row="s27", at=330, frames=61)
def s27e(c, F):
    exp, g = night(c); a = (51.15, -4.6); z = g(*a); S.spawn(c, "folk", "idle", (*a, z), -58, phase=20, variant=6, palette=5)
    cam = cam_move([(1, (50.3, -1.7, z + 1.95), (55.2, -11.8, z + 1.15)), (F, (50.75, -1.55, z + 2.0), (55.4, -11.8, z + 1.1))], 34)
    clear_way(c, [(50.3, -1.7), a, (54, -8)], 1.5); clear_way(c, [(47, -7.5), (64, -7.5)], 1.0); fill((49.5, -1.0, z + 4.5), (54, -7.5, z + 1), 260., 3., (1., .66, .36))
    T = posts(c, [(53.4, -10.6), (61.5, -10.9)], g); torches(c, T, (50.5, -1.6, 6), size=.5, lights=2, power=620., reach=24.)
    walkers(c, [(49.6 + i * 1.75, -7.5 + .25 * math.sin(i * 2.3), 0, v, a_) for i, (v, a_) in enumerate([(4, "bear"), (1, "bear"), (0, "shoulder"), (5, "bear"), (0, "bear"), (1, "bear"), (2, "bear"), (4, "shoulder")])], g)
    for i, x in enumerate((54.5, 58.5, 63.)): S.spawn(c, "gunner", "attack", (x, -14.9, g(x, -14.9)), 268, phase=i * 13, variant=i % 2)
    return exp


@shot("s27f", row="s27", at=391, frames=76)
def s27f(c, F):
    """Men and women, the old, the young: faces towards us in the torchlight."""
    exp, g = night(c); Y = -6.9; X = 57.; z = g(X, Y); clear_way(c, [(X - 6., Y + 1.9), (X + .5, Y)], 1.9); clear_way(c, [(X - 5, Y), (X + 14, Y)], 1.0); fill((X - 5.5, Y + 3.2, z + 3.4), (X + 2, Y, z + 1.2), 210., 2.5, (1., .66, .36)); T = posts(c, [(X - 1.6, -9.0), (X + 6.5, -9.6)], g); torches(c, T, (X - 5.1, Y + 1.8, 6), size=.5, lights=2, power=420., reach=20.)
    walkers(c, [(X + .8 + i * 1.65, Y + (.32 if i % 2 else -.28), 180, *q) for i, q in enumerate([(0, "bear"), (1, "bear"), (2, "bear"), (4, "bear", .80), (5, "bear"), (1, "bear", .76), (0, "shoulder"), (3, "bear")])], g)
    cam_move([(1, (X - 4.7, Y + 1.9, z + 1.62), (X + 1.2, Y - .3, z + 1.18)), (F, (X - 5.6, Y + 1.7, z + 1.55), (X + .2, Y - .3, z + 1.22))], 42); return exp


@shot("s27g", row="s27", at=467, frames=87)
def s27g(c, F):
    exp, g = night(c); X = 58.; z = g(X, -7.); clear_way(c, [(X - 7.2, -2.4), (X - 1., -7.5)], 1.9); clear_way(c, [(X - 8, -6.6), (X + 12, -6.6)], 1.0); clear_way(c, [(X - 6, -10.9), (X + 6, -10.9)], .6); fill((X - 7., -1.2, z + 5.), (X, -8, z + 1.), 330., 3., (1., .66, .36)); T = posts(c, [(X - 4.5, -10.8), (X + 5.5, -11.2), (X + 14, -11.5)], g); torches(c, T, (X - 6.8, -2.5, 6), size=.55, lights=2, power=760., reach=26.)
    walkers(c, [(X - 6.2 + i * 1.5, -6.6 + (.3 if i % 2 else -.3), 0, *q) for i, q in enumerate([(3, "bear"), (3, "bear"), (0, "bear"), (1, "bear"), (3, "bear"), (2, "bear"), (4, "shoulder"), (5, "bear"), (1, "bear"), (0, "bear")])], g)
    walkers(c, [(X - 3. + i * 2.4, -10.6 - .6 * (i % 2), 180 if i % 2 else 0, v, "bear") for i, v in enumerate((4, 0, 1, 0))], g)
    for i, x in enumerate((X - 5, X + 1.5, X + 7.)): S.spawn(c, "gunner", "attack", (x, -14.9, g(x, -14.9)), 268, phase=i * 13, variant=i % 2)
    cam_move([(1, (X - 6.0, -2.6, z + 1.7), (X - .6, -8.4, z + 1.0)), (F, (X - 7.6, -2.4, z + 4.4), (X + 1.2, -11.6, z + .9))], 31); return exp


# ------------------------------------------------------------------ s28: they carry him home
def _borne(rise):
    """The fallen man on his back, +X towards his feet. rise(f) 0 on the ground .. 1 carried."""
    def fn(P, kind, v, f):
        k = rise(f); w = .012 * math.sin(f * .35) * k; m = lambda a, b: a * (1 - k) + b * k
        P["pel"] = S.V(0, 0, m(-.82, -.42) + w); P["prot"] = S.V(m(-6, 0), m(-87, -58), 0); P["cro"] = S.V(0, m(-2, 14), 0); P["hro"] = S.V(m(22, 16), m(-2, 22), m(0, 14))
        P["fL"] = S.V(m(.86, .94), m(.17, .245), m(.05, .60) + w); P["fR"] = S.V(m(.80, .94), m(-.20, -.245), m(.05, .60) + w); P["pL"] = P["pR"] = m(-62, -48); P["yL"], P["yR"] = m(25, 6), m(-30, -6)
        P["abs"] = 1.; P["hL"] = S.V(m(-.30, -.22), m(.52, .40), m(.06, .30) + w); P["hR"] = S.V(m(-.10, .10), m(-.36, -.12), m(.08, .74) + w); P["eL"], P["eR"] = S.V(0, 1, -.3), S.V(0, -1, -.1)
    return fn


def _head(rise, n=None, v=.62):                                   # at his shoulders, hands under the arms
    def fn(P, kind, var, f):
        k = rise(f); m = lambda a, b: a * (1 - k) + b * k
        if n: walk(P, f, n, v)
        else: P["fL"], P["fR"] = S.V(.18, .16, 0), S.V(-.16, -.16, 0); P["pR"] = m(34, 8)
        P["pel"] = P["pel"] + S.V(m(-.18, -.08), 0, m(-.36, -.07)); P["prot"] = S.V(P["prot"][0] * .4, m(46, 14), 0); P["cro"] = S.V(0, m(26, 12), 0); P["hro"] = S.V(0, m(-6, 12), 0)
        w = .012 * math.sin(f * .35) * k; P.update(abs=1., hL=S.V(m(.44, .33), .20, m(.26, .74) + w), hR=S.V(m(.44, .33), -.20, m(.26, .74) + w), eL=S.V(-.6, .8, -.1), eR=S.V(-.6, -.8, -.1))
    return fn


def _feet(rise, n=None, v=.62):                                   # between his legs, back to him, a leg under each arm
    def fn(P, kind, var, f):
        k = rise(f); m = lambda a, b: a * (1 - k) + b * k
        if n: walk(P, f + n // 2, n, v)
        else: P["fL"], P["fR"] = S.V(.16, .13, 0), S.V(-.16, -.13, 0); P["pR"] = m(38, 10)
        P["pel"] = P["pel"] + S.V(m(-.06, 0), 0, m(-.46, -.05)); P["prot"] = S.V(P["prot"][0] * .4, m(34, 12), 0); P["cro"] = S.V(0, m(22, 8), 0); P["hro"] = S.V(m(20, 0), m(4, -2), 0)
        w = .012 * math.sin(f * .35) * k; P.update(abs=1., hL=S.V(m(.02, .06), .27, m(.17, .69) + w), hR=S.V(m(.02, .06), -.27, m(.17, .69) + w), eL=S.V(-.8, .6, .1), eR=S.V(-.8, -.6, .1))
    return fn
HX, FX = -.74, .80                                                # where the two stand, along him


def trio(c, F, o, heading, rise, n=None, v=.62):
    """o(f) -> (x, y, z). Janissary palettes keep the three apart."""
    N = F + 1; action("borne", N, _borne(rise)); action("athead", N, _head(rise, n, v)); action("atfeet", N, _feet(rise, n, v)); a = math.radians(heading)
    for act, dx, var, pal in (("borne", 0., 0, 0), ("athead", HX, 0, 2), ("atfeet", FX, 0, 1)):
        m = S.spawn(c, "janissary", act, (0, 0, 0), heading, variant=var, palette=pal)
        def go(f, m=m, dx=dx): p = o(f); m.location = (p[0] + dx * math.cos(a), p[1] + dx * math.sin(a), p[2](p[0] + dx * math.cos(a), p[1] + dx * math.sin(a)) if callable(p[2]) else p[2])
        key_from(m, range(1, F + 1), go)


_AR = {}
def arrow(c, tip, d, name="arrow"):
    """0.74 m arrow with its head at tip, flying along d."""
    try: _AR["m"].name
    except (KeyError, ReferenceError):
        F = S.Fig(); S.mk_arrow(F); o = S._static(F, "arrow_master", c, (0, 0, 0), 0); _AR["m"] = o.data; bpy.data.objects.remove(o)
    o = bpy.data.objects.new(name, _AR["m"]); c.objects.link(o); d = V(d).normalized(); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.location = V(tip) - d * .74; return o


def under_fire(c, F, g, box, start, seed=1, stuck=16, every=9, first=4):
    """Arrows from the wall: some already in the ground, others striking during the shot. Returns the strike frames."""
    r = random.Random(seed); hits = []
    def spot(): return r.uniform(box[0], box[2]), r.uniform(box[1], box[3])
    for _ in range(stuck): x, y = spot(); arrow(c, (x, y, g(x, y) - .10), (r.gauss(0, .25), -1, -r.uniform(.55, .9)))
    f = first
    while f < F:
        x, y = spot(); z = g(x, y); T = V((x, y, z - .08)); s = V((start[0] + r.uniform(-9, 9), start[1], start[2])); d = (T - s).normalized(); d.z -= .22; d.normalize(); o = arrow(c, T, d, "arrow_in"); q = o.location.copy()
        key_from(o, range(max(1, f - 7), f + 1), lambda k: setattr(o, "location", q - d * 1.55 * (f - k))); hits.append(f)
        if f > 8: gone(o, first=f - 7)
        for j in range(5): G._throw(c, G_rock(j % 4), (x, y, z), (r.gauss(0, .5), r.gauss(0, .5) - .3, r.uniform(.7, 1.8)), (5, 4, 3), max(2, f), F, g, r.uniform(.06, .14), bounce=0.)
        f += r.randrange(int(every * .6), int(every * 1.6))
    return hits


DX, DY = 41., -59.4
def tread(o, k=.85):
    """Weeks of feet, shot and digging in front of the ditch: bare earth with islands of grass."""
    a = o.data.attributes["wear"].data
    for v in o.data.vertices:
        if v.co.y > -120: a[v.index].value = max(a[v.index].value, W.cl(k + .7 * W.ns(v.co.x * .11, v.co.y * .16, 21)))


def ditch(c, F, az=248, elev=26, defenders=True, x0=-30., x1=330.):
    exp = look("day", az=az, elev=elev, strength=4.2, color=(1., .84, .64)); W.build(c, x0, x1, damage=0., detail=.35, bridge=False, city=False); T = W.terrain_fns(0., W.BREACH_X, W.BREACH_HW)
    g = lambda x, y: T["out"](x, y) if y < W.MOAT_OUT else T["moat"](x, y) if y < W.MOAT_IN else T["para"](x, y); o = next(o for o in c.objects if o.name.startswith("ground_outside")); bv = BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    tread(o)
    def gg(x, y):
        h = bv.ray_cast(V((x, y, 500)), V((0, 0, -1)))[0] if y < W.MOAT_OUT - .6 else None; return h.z if h else g(x, y)
    m = kit.Mesh(); m.box(x0 + 1, x1 - 1, W.MOAT_IN + .5, W.OW_F - 1, -9, .1); m.obj("backing", [kit.mat_ground("backing", amount=.3)], c)
    if defenders: S.crowd(c, "byzantine", "shoot", (DX - 26, W.OW_F + .85, DX + 30, W.OW_F + 1.1), 15, seed=3, heading=270, ground=lambda x, y: W.OW_WALK, lod=1); S.crowd(c, "genoese", "shoot", (DX - 22, W.OW_F + .9, DX + 26, W.OW_F + 1.15), 9, seed=8, heading=270, ground=lambda x, y: W.OW_WALK, lod=1)
    return exp, gg


def haze(c, k, F, spots, light=(-.6, .7), tone=G.SMOKE_DAY, dust=.45, dens=.42, seed=3):
    """Battle smoke that is already drifting when the shot opens. spots: (x, y, z, size)."""
    r = random.Random(seed); P = []
    for x, y, z, s in spots:
        for i in range(3):
            p = V((x + r.gauss(0, s * .5), y + r.gauss(0, 1.), z + r.gauss(0, s * .12))); r0 = r.uniform(0, 6); q = s * r.uniform(.8, 1.2); w = r.uniform(.4, .8); P.append(dict(f0=-20, dust=dust, heat=lambda t: 0., pos=lambda t, p=p, w=w: p + V((w * t, 0, .12 * t)), size=lambda t, q=q: q + .15 * t, alpha=lambda t: dens, roll=lambda t, r0=r0: r0 + .06 * t))
    G.puffs(c, P, k, F, tone, light, "haze")


@shot("s28a", row="s28", at=0, frames=64)
def s28a(c, F):
    """From the wall-walk: the surgeon looks out over the ditch at the men below."""
    exp, g = ditch(c, F, 225, 28, defenders=False); w = W.OW_WALK; X = 34.; S.spawn(c, "folk", "idle", (X - 1.15, W.OW_F + 1.25, w), 262, phase=10, variant=6, palette=5)
    S.spawn(c, "genoese", "shoot", (X + 3.4, W.OW_F + 1.0, w), 270, phase=8, variant=0); S.spawn(c, "byzantine", "shoot", (X + 6.2, W.OW_F + 1.0, w), 268, phase=40, variant=1)
    S.crowd(c, "janissary", "run", (X - 12, -92, X + 34, -68), 60, seed=4, heading=90, ground=g, lod=1); S.crowd(c, "azap", "shoot", (X - 8, -66, X + 28, -60), 30, seed=6, heading=90, ground=g, lod=1); S.crowd(c, "ottoman_standard", "march", (X, -90, X + 20, -84), 2, seed=3, heading=90, ground=g)
    cam = cam_move([(1, (X - 1.0, W.OW_F + 4.7, w + 2.15), (X + 2.2, -62, 1.5)), (F, (X - .5, W.OW_F + 4.3, w + 2.3), (X + 3.2, -64, 1.2))], 34); haze(c, cam_fn(cam), F, [(X - 6, -92, 4, 18), (X + 10, -96, 5, 20), (X + 30, -90, 5, 20), (X + 16, -76, 2, 11)], (.5, .7), dens=.62); return exp


@shot("s28b", row="s28", at=64, frames=68)
def s28b(c, F):
    """A Janissary runs along the ditch and falls (word "fell" = frame 23)."""
    exp, g = ditch(c, F); at = 14; v = 2.0; n = 26
    def struck(P, kind, var, f):
        w = walk(P, min(f, at + 6), n, v); P["hL"], P["hR"] = S.V(.20 - .16 * w, .24, 1.05), S.V(.20 + .16 * w, -.24, 1.05); P["prot"] = P["prot"] + S.V(0, 7, 0); P = moved(P, v * min(f, at + 6) / 30)
        if f > at: q = moved(_pose("janissary", 1, "fall", max(0, min(45, f - at - 2))), v * (at + 4) / 30); P = mix(P, q, S.ss((f - at) / 7))
        P["abs"] = 0. if P["abs"] < 1 else 1.; return P
    action("struck", F + 1, struck); X = DX - 1.9; Y = DY; S.spawn(c, "janissary", "struck", (X, Y, g(X + 1.7, Y)), 12, variant=0, palette=0)
    for i, (x, y, hd) in enumerate([(DX - 9.3, DY + 1.2, 2), (DX - 12.6, DY + 1.9, 0), (DX - 15.0, DY + 1.1, 2)]): S.spawn(c, "janissary", "run", (x - 1, y, 0), hd, phase=i * 7, variant=(1, 2, 0)[i], palette=i + 1, ground=g)
    cam = cam_move([(1, (DX - 3.4, DY - 8.4, g(DX, DY) + 1.5), (DX - .6, DY, g(DX, DY) + 1.35)), (F, (DX - 1.6, DY - 7.6, g(DX, DY) + 1.3), (DX + .5, DY + .2, g(DX, DY) + .95))], 34)
    haze(c, cam_fn(cam), F, [(DX - 12, -44, 2, 12), (DX + 14, -40, 3, 14)]); under_fire(c, F, g, (DX - 4, DY - 2.6, DX + 6, DY + 2.2), (DX, W.OW_F, 9), 5, 14, 10); return exp


@shot("s28c", row="s28", at=132, frames=56)
def s28c(c, F):
    """His friends come for him, through the arrows."""
    exp, g = ditch(c, F); trio_lying(c, F, g); a = 18
    for i, (x, y, var, pal) in enumerate([(DX - 6.6, DY - 3.4, 0, 2), (DX - 4.4, DY - 4.6, 0, 1)]):
        tx = DX + (-.95, .95)[i]; hd = math.degrees(math.atan2(DY - y, tx - x)); S.spawn(c, "janissary", "run", (x, y, 0), hd, phase=i * 9, variant=var, palette=pal, ground=g)
    cam = cam_move([(1, (DX - 9.6, DY - 6.2, g(DX, DY) + 1.45), (DX - 1.6, DY - .6, g(DX, DY) + 1.35)), (F, (DX - 7.8, DY - 6.6, g(DX, DY) + 1.3), (DX - .6, DY - .4, g(DX, DY) + 1.05))], 33)
    haze(c, cam_fn(cam), F, [(DX - 4, -44, 2, 12), (DX + 18, -42, 3, 14)]); under_fire(c, F, g, (DX - 5, DY - 3., DX + 5, DY + 2.2), (DX, W.OW_F, 9), 9, 18, 8); return exp


LIE = 20.
def trio_lying(c, F, g):
    action("borne", F + 1, _borne(lambda f: 0.)); S.spawn(c, "janissary", "borne", (DX, DY, g(DX, DY)), 180 + LIE, variant=0, palette=0)


@shot("s28d", row="s28", at=188, frames=42)
def s28d(c, F):
    exp, g = ditch(c, F); rise = lambda f: S.ss((f - 9) / 26); z = g(DX, DY); trio(c, F, lambda f: (DX, DY, g), 180 + LIE, rise)
    cam = cam_move([(1, (DX - 3.4, DY - 4.4, z + .95), (DX - .1, DY, z + .62)), (F, (DX - 3.0, DY - 4.7, z + 1.1), (DX - .1, DY, z + .92))], 36)
    haze(c, cam_fn(cam), F, [(DX + 8, -44, 2, 12), (DX + 24, -42, 3, 14)]); under_fire(c, F, g, (DX - 3, DY + .8, DX + 5, DY + 2.6), (DX, W.OW_F, 9), 13, 12, 11); return exp


@shot("s28e", row="s28", at=230, frames=117)
def s28e(c, F):
    """They walk away from the wall with him, towards us, and go on walking."""
    exp, g = ditch(c, F, 240, 24); v = .72; hd = 236.; a = math.radians(hd); x0, y0 = DX + 1.2, DY - .4
    trio(c, F, lambda f: (x0 + v * (f - 1) / 30 * math.cos(a), y0 + v * (f - 1) / 30 * math.sin(a), g), hd, lambda f: 1., 38, v)
    z = g(DX, DY); cam = cam_move([(1, (x0 + 2.2, y0 - 4.9, z + 1.2), (x0 - .2, y0 - .2, z + 1.15)), (F, (x0 + 1.2, y0 - 8.2, z + 1.35), (x0 - 1.6, y0 - 2.1, z + 1.3))], 32)
    haze(c, cam_fn(cam), F, [(DX + 2, -44, 2, 13), (DX + 22, -42, 3, 14)]); under_fire(c, F, g, (DX - 6, DY + .9, DX + 6, DY + 2.7), (DX, W.OW_F, 9), 17, 22, 13); return exp



def several(mode, args):
    """run_blender.py shots_guns.py stills s16a:1,40,80 s16b:1,40,81 | lows s18b s26d | times s16a:40 s16b:40
    -> as `still`, `low`, `time`, several sub-shots in one Blender start (the queue is shared). times renders the frame twice: the second is the true speed; it also makes stills of the first and last frame."""
    import shotlib, traceback, time
    last = []; render = kit.render
    def keep(path, w, h, n, exp): last.append(exp); return render(path, w, h, n, exp)
    kit.render = keep
    for a in args:
        sid, _, fr = a.partition(":"); kit.HAZE = (.62, .66, .74); sys.argv = sys.argv[:sys.argv.index("--") + 1] + [mode, sid] + ([fr] if fr else [])
        try:
            shotlib.main()
            if mode == "time":
                t = time.time(); shotlib.kit.render(os.path.join("..", f"review/shots/{sid}_1080b"), 1920, 1080, 12, last[-1]); print(f"SPEED {sid} {time.time() - t:.1f}s", flush=True); os.remove(os.path.join(kit.EP, "review", "shots", f"{sid}_1080b.png"))
                for f in (1, shotlib.SHOTS[sid]["frames"]): bpy.context.scene.frame_set(f); kit.render(os.path.join("..", f"review/shots/{sid}_{f:04d}"), 960, 540, 12, last[-1])
        except Exception: traceback.print_exc()


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    several(a[0][:-1], a[1:]) if a[0] in ("stills", "lows", "times") else main()
