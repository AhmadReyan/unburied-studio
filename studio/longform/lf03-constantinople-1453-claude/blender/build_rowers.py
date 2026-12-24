"""LF03 seated rowers, a drummer and capstan men, in the mesh style and materials of build_soldiers.py. Owner: haul.

    import build_ships as B, build_rowers as R
    g = B.build_galley(coll, "g01", oars="out", lod=0)       # separate oars: any pose name, not 'bank:...'
    R.crew_ship(coll, g, period=72, lod=0)                   # animates the oars AND seats 52 men whose hands stay on them
    R.crew_ship(coll, g, period=72, lod=1, drummer=True)     # lod 1 beyond about 25 m; drummer on the forecastle

The men are children of the ship: move or bob the ship and they follow. Oars and hands come from the same function
(build_ships.stroke), so pass sweep_a, dip, lift and start here and do not call animate_rowing() yourself.
Default blades dip 1.2 m below the outrigger: they touch the water at DRAFT_GALLEY and sweep the air on the hill.

HOW: this module registers extra clips ('row...', 'drum...', 'push') in build_soldiers at import, without touching its
file. A clip is one shared mesh per frame, so further ships cost next to nothing. Clothes: gunner (shirt, skullcap or
wrap) and azap (cap) without weapons; assumed, as is the seated stroke. Pears: two oarsmen per bench abaft the mast.
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import kit
import build_ships as B
import build_soldiers as S

A3 = S.V
CLIPS = {}                      # clip name -> (type, period, sweep, dip, lift, role)
_now = [None]
_pose, _look, _held, _man = S.pose, S.look, S.held, S.man
ROLES = {                       # hips to thole pin (fore-and-aft, athwart), grips measured inboard from the pin
    "i": (B.seat_x(0, .80) - B.bench_x(0), B.G_OUT - .80, 1.74, 1.40),
    "o": (B.seat_x(0, 1.30) - B.bench_x(0) + .27, B.G_OUT - 1.30, 1.25, .92)}
PIN_Z = B.OAR_Z - B.DECK_Z
HIP = B.SEAT_Z - B.DECK_Z + .10


def _row_pose(c, f):
    _, n, a, dip, lift, role = c
    off, yp, r1, r2 = ROLES[role]; sw, d = B.stroke(f / n, a, dip, lift); k = -sw / a      # k: 1 at the catch, -1 at the finish
    grip = lambda r: A3(off - r * math.cos(d) * math.sin(sw), -yp + r * math.cos(d) * math.cos(sw), PIN_Z + r * math.sin(d) + .012)
    P = S.base_pose()
    P.update(abs=1., pel=A3(.055 * k, 0, HIP - S.REST), prot=A3(-3 - 3 * k, 6 + 15 * k, 0), cro=A3(-7 - 5 * k, 8 + 17 * k, 0), hro=A3(8 + 6 * k, -10 - 22 * k, 0),
             fL=A3(.63, .13, .10), fR=A3(.63, -.13, .10), pL=-32., pR=-32., yL=5., yR=-5.,
             hL=grip(r1), hR=grip(r2), eL=A3(-.45, .8, -.5), eR=A3(-.45, -.8, -.5))
    return P


def _drum_pose(c, f):
    n = c[1]; u = f / n; P = S.base_pose()
    def hand(t, y):                       # one beat per half stroke and hand; the blow falls at phase t
        q = (u - t) % 1.0
        h = (1 - S.ss(q / .10)) if q < .10 else 0.
        w = S.ss((q - .55) / .30) * (1 - S.ss((q - .90) / .10)) if q > .55 else 0.
        rise = max(.10 * S.ss(q / .12), w)
        return A3(.33 - .12 * rise, y * (1 + .5 * rise), .97 + .62 * rise), rise
    (hL, a), (hR, b) = hand(.03, .20), hand(.50, -.20)
    P.update(abs=1., hL=hL, hR=hR, eL=A3(-.4, .9, -.4), eR=A3(-.4, -.9, -.4), pel=A3(0, .012 * (b - a), -.03), fL=A3(.18, .15, 0), fR=A3(.02, -.15, 0),
             cro=A3(9 * (a - b), 7 - 5 * (a + b), 0), hro=A3(0, -4, 0), sway=.4 * (a - b))
    P["sticks"] = (a, b)
    return P


def _push_pose(c, f):
    n = c[1]; P = S.base_pose(); g = S.gait(P, f, "haul"); a = 2 * math.pi * f / n
    P.update(abs=1., pel=A3(-.16, 0, -.10 - .012 * math.cos(2 * a)), prot=A3(-4 * g, 22, 0), cro=A3(5 * g, 14, 0), hro=A3(0, -24, 0),
             hL=A3(.40, .22, 1.20), hR=A3(.40, -.22, 1.20), eL=A3(-.3, .9, -.5), eR=A3(-.3, -.9, -.5))
    return P


def _p(kind, var, act, f):
    c = CLIPS.get(act)
    return dict(row=_row_pose, drum=_drum_pose, push=_push_pose)[c[0]](c, f) if c else _pose(kind, var, act, f)


def _l(kind, v):
    d = _look(kind, v); c = CLIPS.get(_now[0])
    if _now[0] == "haul" and kind == "gunner": d.update(skirt=.07)      # the bent knees poked through a longer shirt
    if c:
        d.update(side=None, quiver=0)
        if c[0] == "push": d.update(skirt=.06)
        if c[0] == "row": d.update(skirt=.22, tuck=0., quilt=0, baggy=min(d["baggy"], 1.2), forearm=0)
    return d


def _m(F, kind, v, act, f):
    _now[0] = act
    try: P = _man(F, kind, v, act, f)
    finally: _now[0] = None
    if "sticks" in P:
        for h, r, y in ((P["hL"], P["sticks"][0], 1), (P["hR"], P["sticks"][1], -1)):
            d = S.unit(A3(.9, -.25 * y * (1 - r), -.32 + 1.15 * r)); F.tube([h - d * .08, h + d * .16, h + d * .33], .011, 6, col=S.WOOD); F.ball(h + d * .34, S.frame_z(d, S.EX), (.024, .024, .03), 7, 5, col=S.LINEN)
    return P


S.pose, S.look, S.man = _p, _l, _m
S.held = lambda kind, v, action: (None, None) if action in CLIPS else _held(kind, v, action)
CLIPS["push"] = ("push", 40); S.FRAMES["push"] = 40


def _clip(typ, period, *p):
    name = f"{typ}{period}" + "".join(str(x) if isinstance(x, str) else "_%g" % x for x in p)
    CLIPS[name] = (typ, period, *p); S.FRAMES[name] = period; return name


def _emit(coll, kind, act, men, start, lod, seed, variants, name, parent=None):
    """men: (x, y, z, heading in radians, mirrored). No random body height: it would pull the hands off the oar."""
    rnd = random.Random(seed); n = S.FRAMES[act]; pal = S.PALETTE[kind]; me = bpy.data.meshes.new(name); me.from_pydata([m[:3] for m in men], [], [])
    F = {k: [0.] * len(men) for k in ("phase", "s0", "lat")}; F["rate"] = [1.] * len(men); F["heading"] = [m[3] for m in men]; F["base"] = [float(rnd.randrange(len(variants)) * n) for _ in men]
    G = dict(dir=[0.] * 3 * len(men), size=[c for m in men for c in (1, -1 if m[4] else 1, 1)], dyeA=[], dyeB=[])
    for _ in men:
        a, b = rnd.choice(pal); k, q = rnd.uniform(.72, 1.15), rnd.uniform(.75, 1.2); G["dyeA"] += [c * k for c in a]; G["dyeB"] += [c * q for c in b]
    for k, v in F.items(): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v)
    for k, v in G.items(): me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); ob.parent = parent
    ob.modifiers.new("men", "NODES").node_group = S._nodes(name, S._poses(kind, act, lod, tuple(variants)), n, True, 0., start, None, None, 0., False)
    return ob


def crew_ship(collection, ship, period=72, start=1, lod=0, sweep_a=.21, dip=.22, lift=-.01, drummer=False, seed=0, kinds=(("gunner", (0, 1), 2), ("azap", (1,), 1))):
    """Row a galley made by build_ships.build_galley(oars=<pose>, not 'bank:...'): oars and 52 seated men in one stroke.

    period  frames per stroke (72 = 25 strokes a minute, calm; 56 = hard). start = frame of the catch; give ships in a
            fleet different starts. Keep the period the same across a shot: every new period bakes new poses (about 10 s).
    lod     0 for men nearer than about 25 m, else 1.   kinds = (soldier kind, variants, share).
    Returns the crowd objects (children of the ship)."""
    B.animate_rowing(ship, period, start, sweep_a, dip, lift)
    rnd = random.Random(seed + 11); pool = [j for j, k in enumerate(kinds) for _ in range(k[2])]; groups = {}
    for i, _, second in B.oar_slots():
        for s in (1, -1):
            y = 1.30 if second else .80
            groups.setdefault((rnd.choice(pool), "o" if second else "i"), []).append((B.seat_x(i, y), s * y, B.DECK_Z, math.pi, s < 0))
    out = []
    for (j, role), men in sorted(groups.items()):
        kind, var, _ = kinds[j]
        out.append(_emit(collection, kind, _clip("row", period, sweep_a, dip, lift, role), men, start, lod, seed * 31 + j * 2 + (role == "o"), var, f"{ship.name}.rowers{j}{role}", ship))
    if drummer: out += add_drummer(collection, ship, period, start, lod)
    return out


def _drums(coll):
    """A pair of kettledrums on a low trestle; form after the Ottoman nakkare, size assumed. Origin on the deck."""
    M = kit.Mesh()
    for y, r in ((.27, .25), (-.27, .23)):
        M.lathe([(0, .36), (r * .5, .40), (r * .85, .53), (r, .72), (r, .78)], 20, "Z", (0, y, 0), 0)
        M.lathe([(r + .012, .74), (r + .022, .77), (r + .012, .80)], 20, "Z", (0, y, 0), 2)
        M.lathe([(r + .01, .785), (0, .80)], 20, "Z", (0, y, 0), 1)
        for k in range(10):
            a, b = 2 * math.pi * k / 10, 2 * math.pi * (k + .5) / 10
            for q in (a, b + (b - a)): B.pole(M, (math.cos(b) * (r + .01), y + math.sin(b) * (r + .01), .76), (math.cos(q) * r * .72, y + math.sin(q) * r * .72, .46), .006, .006, 4, 2)
    for x in (.17, -.17):
        B.beam(M, (x, -.52, .40), (x, .52, .40), .05, .06, 3)
        for y in (.5, -.5): B.pole(M, (x * 1.5, y, 0), (x, y, .42), .025, .025, 6, 3)
    return M.obj("kettledrums", B.mats("bronze", "sh_white", "rope", "timber"), coll, smooth_angle=40)


def add_drummer(collection, ship, period=72, start=1, lod=0, x=11.02, z=2.30):
    """Janissary drummer on the forecastle, facing the rowers; one hand beats at the catch, the other at the finish."""
    d = B.add(collection, ship.name + ".drums", B.proto(("kettledrums",), _drums), ship, (x - .46, 0, z))
    return [_emit(collection, "janissary", _clip("drum", period), [(x, 0, z, math.pi, False)], start, lod, 3, (0,), ship.name + ".drummer", ship), d]


def capstan_crew(collection, drum, lod=0, per_bar=1, seed=0, start=1, turn=True, frames=400):
    """Men pushing the bars of a Haul capstan. drum = an object from Haul.capstans; it is turned with them (0.6 m/s at the hands)."""
    men = []
    for k in range(4):
        a = k * math.pi / 2
        for j in range(per_bar):
            r = 1.95 + .76 * j                      # chest behind the bar, walking counter-clockwise
            men.append((r * math.cos(a) + .43 * math.sin(a), r * math.sin(a) - .43 * math.cos(a), 0., a + math.pi / 2, False))
    if turn:
        z0 = drum.rotation_euler.z; w = S.SPEED["haul"] / (1.95 + .38 * (per_bar - 1)) / 30
        for f in (start, start + frames): drum.rotation_euler.z = z0 + w * (f - start); drum.keyframe_insert("rotation_euler", index=2, frame=f)
        for fc in B._fcurves(drum.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    return _emit(collection, "gunner", "push", men, start, lod, seed, (0, 1), drum.name + ".crew", drum)


def _test(mode):
    """Strip of the stroke from the side, and one ship from two sides."""
    import time
    kit.reset(); c = kit.collection("t"); kit.lighting(az := 20, 300, 5, .7)
    G = kit.Mesh(); G.box(-60, 60, -60, 60, -.5, 0); G.obj("g", [kit.mat_ground()], c)
    t = time.time(); sc = bpy.context.scene
    g = B.build_galley(c, "a", oars="out", sail="none", lod=0); crew_ship(c, g, 72, drummer=True); print("CREW %.1fs" % (time.time() - t), "stretch %.3f" % S.STRETCH[0])
    d = bpy.data.objects.new("drum", B.proto(("cap", "d"), lambda c: B._capstan(c, "drum"))); c.objects.link(d); d.location = (18, -4, 0); B.add(c, "fr", B.proto(("cap", "f"), lambda c: B._capstan(c, "frame")), None, (18, -4, 0)); capstan_crew(c, d)
    for n, a, b, l in (("side", (-1.5, -7.5, 3.4), (-1.5, 0, 2.1), 35), ("top", (1.5, -3.6, 5.2), (-2.4, -.6, 1.9), 35), ("drum", (7.6, -3.2, 4.2), (10.8, 0, 2.9), 35), ("cap", (21, -10, 3), (18, -4, 1), 35)):
        kit.camera(a, b, l)
        for f in ((1, 7, 20, 34, 40, 56) if n in ("side", "top") else (1, 36)): sc.frame_set(f); kit.render(f"shots/rowers_{n}_{f:02d}", 640, 360, 8, .3)


if __name__ == "__main__": _test(None)
