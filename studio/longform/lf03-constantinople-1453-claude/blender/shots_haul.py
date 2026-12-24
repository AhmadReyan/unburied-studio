"""LF03 haul shots: s01, s02, s03, s05b, s32, s61. Owner: haul. Run through run_blender.py, see shotlib.py.

One hill for all of them (hill()): x = 0 Bosporus shore, x = L Golden Horn shore, +Y towards Galata and the harbour mouth.
Ships and men move at 0.6 m/s on the climb. Layout of Galata, the city shore and the chain is a sketch, not a survey."""
import os, random, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import build_ships as B
import build_rowers as R
import shotlib
_own = dict(shotlib.SHOTS); import shots_sea as SEA          # only for its cheap water; its shots must not show up in this file's list
shotlib.SHOTS.clear(); shotlib.SHOTS.update(_own); shotlib._eevee = SEA._base_eevee
L, H = 600., 52.
CITY_X = L + 400.                   # opposite shore; the Horn is narrower here than in life (assumed, for the camera)
CAPE = (400., 455.)
VEL = .6 / 30


def water(c, h, wet=False):
    """Swap the ripple shader of build_haul (6 s a frame) for the sea shots' texture water. wet: mirror the ships in it."""
    bpy.data.objects.remove(h.sea); h.sea = SEA.fast_sea(c, chop=.22, foam=.15, name="haul.sea", center=(L + 60, 0), size=2600, fine=1.6)
    shotlib._eevee = SEA._eevee_water if wet else SEA._base_eevee


def hill(c, haze=7000., wet=False, **k):
    kit.HAZE_DIST = haze
    o = dict(length=L, height=H, relief=.3, lanes=1, water=True, far_shore=False, tackle=False, count=0, cape=CAPE, scrub=120, trees=60); o.update(k)
    h = B.build_haul(c, **o); water(c, h, wet)
    for t in list(c.objects):              # trees on the sunny side, out of frame, threw dark bars across the grass
        if t.name.startswith("haul.tree") and -190 < t.location.y < 0: bpy.data.objects.remove(t)
    return h


# ---------------------------------------------------------------- moving tackle and teams
def tow_mesh(r):
    m = lambda k: kit.mat_plain(k, (.60, .47, .29), .9, .25, 14.0, bump=.4)
    def mk(c):
        M = kit.Mesh(); B.rope(M, (0, 0, 0), (1, 0, 0), r, .10, 6, 6); return M.obj("towrope", [B.mat("tow_rope", m)], c, smooth_angle=60)
    return B.proto(("towrope", r), mk)


def climb(c, h, F, r=.05, near=None, men=22, lod=lambda d: 0 if d < 28 else 1, first=13.0, skip=()):
    """Every ship of h moves uphill with two teams on two ropes. The teams walk ahead of the reach of the oars."""
    ropes = []; me = tow_mesh(r); n = max(2, round(men / 5.5))
    for i, (g, x) in enumerate(zip(h.ships, h.xs)):
        for s in (1, -1):
            if (i, s) in skip: continue
            pts = [(q, h.y(q) + s * 3.6) for q in [x + first + 4 * j for j in range(int((men + F * VEL) / 4) + 3)]]
            d = min(math.dist(near[:2], p) for p in pts) if near else 50
            S.crowd(c, "gunner" if i % 2 else "azap" if s > 0 else "gunner", "haul", [(a, b, h.ground(a, b)) for a, b in pts], men, seed=i * 2 + (s > 0), ground=h.ground, lod=lod(d))
            ropes.append((g, x, s, [B.add(c, f"tow{i}{s}{k}", me) for k in range(n + 1)]))
    for f in range(1, F + 1):
        dx = VEL * (f - 1)
        for g, x in zip(h.ships, h.xs):
            h.place(g, x + dx); g.keyframe_insert("location", frame=f); g.keyframe_insert("rotation_euler", frame=f)
        for g, x, s, segs in ropes:
            P = [g.location + g.rotation_euler.to_matrix() @ V((B.CR_LEN / 2 + .15, s * 1.1, -(B.RIDE - .24) + .46))]
            for k in range(n + 1):
                q = x + dx + first - .6 + (men + 1.0) * k / n; y = h.y(q) + s * 3.6; P.append(V((q, y, h.ground(q, y) + S.ROPE_Z)))
            for o, a, b in zip(segs, P, P[1:]):
                B.lay_rope(o, a, b)
                for p in ("location", "rotation_euler", "scale"): o.keyframe_insert(p, frame=f)


def capstan(c, h, F, ship, x, s, crew=True, r=.05, lod=0, at=(3.0, 2.3), seed=0, per_bar=1, side=11.4):
    """Capstan beside the track at x, side s (+1 / -1), with its cable to the cradle of ship (index), clear of the teams."""
    y = h.y(x) + s * side; z = h.ground(x, y); tilt = (0, -math.atan2(h.ground(x + 1.4, y) - h.ground(x - 1.4, y), 2.8), 0)
    f = B.add(c, f"cap{seed}", B.proto(("cap", "f"), lambda c: B._capstan(c, "frame")), None, (x, y, z), tilt)
    d = B.add(c, f"cap{seed}.drum", B.proto(("cap", "d"), lambda c: B._capstan(c, "drum")), f, rot=(0, 0, seed * .7 + .3))
    if crew: R.capstan_crew(c, d, lod=lod, per_bar=per_bar, seed=seed, frames=F)
    if ship is None: return f
    g = h.ships[ship]; o = B.add(c, f"cable{seed}", tow_mesh(r))
    for k in range(1, F + 1):
        h.place(g, h.xs[ship] + VEL * (k - 1)); a = g.location + g.rotation_euler.to_matrix() @ V((at[0], s * at[1], -(B.RIDE - .24) + .42))
        B.lay_rope(o, a, (x - .1, y - s * .22, z + .75))
        for p in ("location", "rotation_euler", "scale"): o.keyframe_insert(p, frame=k)
    return f


def fleet(c, xs, near, **k):
    """Hill with ships at xs (their x at frame 1); ships near the camera get the close mesh."""
    h = hill(c, count=len(xs), first=xs[0], spacing=(xs[0] - xs[1]) if len(xs) > 1 else 50, lod0_near=near, row_all=True, **k); h.xs = list(xs); return h


# ---------------------------------------------------------------- Galata, the city shore, the chain
def _houses(coll, seed, n=9, w=34.):
    M = kit.Mesh(); r = random.Random(seed)
    for i in range(n):
        x, y = (i % 3 - 1) * w / 3 + r.uniform(-2, 2), (i // 3 - 1) * w / 3 + r.uniform(-2, 2); a, b, z = r.uniform(3.2, 5.0), r.uniform(2.6, 3.8), r.uniform(4, 8.5); k = i % 2; t = r.uniform(1.2, 2.0)
        if k: a, b = b, a
        M.box(x - a, x + a, y - b, y + b, -8, z, r.choice((0, 0, 2)))
        e = .4; p = [V((x - a - e, y - b - e, z)), V((x + a + e, y - b - e, z)), V((x + a + e, y + b + e, z)), V((x - a - e, y + b + e, z))]
        q = [V((x, y - b * .55, z + t)), V((x, y + b * .55, z + t))] if k else [V((x - a * .55, y, z + t)), V((x + a * .55, y, z + t))]
        for f in ([[p[0], p[1], q[0]], [p[1], p[2], q[1], q[0]], [p[2], p[3], q[1]], [p[3], p[0], q[0], q[1]]] if k else [[p[0], p[1], q[1], q[0]], [p[1], p[2], q[1]], [p[2], p[3], q[0], q[1]], [p[3], p[0], q[0]]]): M.face(f, 1)
        for j in range(3):                       # windows on all four sides
            for zz in ((1.6, 4.4) if z > 6 else (1.8,)):
                u = -a + a * (2 * j + 1) / 3; v = -b + b * (2 * j + 1) / 3
                M.face([(x + u - .4, y - b - .03, zz), (x + u + .4, y - b - .03, zz), (x + u + .4, y - b - .03, zz + 1.2), (x + u - .4, y - b - .03, zz + 1.2)], 3)
                M.face([(x - a - .03, y + v + .4, zz), (x - a - .03, y + v - .4, zz), (x - a - .03, y + v - .4, zz + 1.2), (x - a - .03, y + v + .4, zz + 1.2)], 3)
    return M.obj(f"houses{seed}", town_mats(), coll)


def town_mats():
    m = lambda k, c, v=.25: B.mat(k, lambda n: kit.mat_plain(n, c, .95, v, .5, bump=0))
    return [m("tw_plaster", (.47, .40, .30)), m("tw_tile", (.27, .105, .055), .4), m("tw_ochre", (.38, .27, .17)), m("tw_dark", (.03, .025, .02)), B.mat("tw_wall", lambda n: kit.mat_masonry(n, (.46, .40, .31)))]


def wall_line(c, pts, ground, h=9., th=2.2, tower=26.):
    """Town wall with towers and battlements along pts (x, y)."""
    M = kit.Mesh(); d0 = 0.
    def block(p, t, nn, a, b, w0, w1, z0, z1):
        P = [p + t * a + nn * w0, p + t * b + nn * w0, p + t * b + nn * w1, p + t * a + nn * w1]; M.prism([(q.x, q.y) for q in P], z0, z1, 0)
    for a, b in zip(pts, pts[1:]):
        a, b = V((*a, 0)), V((*b, 0)); t = (b - a).normalized(); nn = V((-t.y, t.x, 0)); ln = (b - a).length; n = max(1, round(ln / 13))
        for i in range(n):
            u, v = ln * i / n, ln * (i + 1) / n; q = a + t * (u + v) / 2; z = max(-1, ground(q.x, q.y))
            block(a, t, nn, u, v + .05, -th / 2, th / 2, z - 7, z + h)
            for k in range(5): e = u + (v - u) * (k + .2) / 5; block(a, t, nn, e, e + 1.5, -th / 2, -th / 2 + .7, z + h, z + h + 1.4)
            if i % 2 == 0:
                block(a, t, nn, u - 3, u + 3, -3.4, 3.2, z - 7, z + h + 5)
                for k in (-3, -.75, 1.5):
                    for w in (-3.4, 2.5): block(a, t, nn, u + k, u + k + 1.5, w, w + .7, z + h + 5, z + h + 6.4)
    return M.obj("town_wall", [town_mats()[4]], c)


def blocks(c, spots, ground, seed, scale=1.0):
    r = random.Random(seed); pr = [B.proto(("houses", k), lambda q, k=k: _houses(q, k)) for k in range(5)]
    for x, y in spots:
        k = r.uniform(.85, 1.1) * scale; B.add(c, "houses", pr[r.randrange(5)], None, (x, y, min(ground(x + a, y + b) for a in (-10, 0, 10) for b in (-10, 0, 10)) + 1), (0, 0, r.choice((0, 1.57, 3.14, 4.71)) + r.uniform(-.2, .2)), (k, k, k))


def galata(c, h):
    """The walled Genoese town on its slope, with the round tower of 1348 at the top. Plan simplified."""
    x0, x1, y0, y1 = 436, 606, 225, 392
    wall_line(c, [(x1, y0), (x0 + 26, y0), (x0, y0 + 50), (x0 + 8, y1 - 30), (x0 + 60, y1), (x1, y1 - 14)], h.ground)
    blocks(c, [(x, y) for x in range(x0 + 34, x1 - 14, 33) for y in range(y0 + 24, y1 - 24, 33)], h.ground, 4)
    M = kit.Mesh(); z = h.ground(x0, y0 + 50)
    M.lathe([(8.6, -6), (8.4, 0), (8.0, 30), (8.9, 31.5), (8.9, 34), (7.4, 34), (7.4, 41), (8.3, 41.5)], 28, "Z", (x0, y0 + 50, z), 0); M.lathe([(8.6, 41.4), (0, 54)], 28, "Z", (x0, y0 + 50, z), 1)
    M.obj("galata_tower", [town_mats()[4], town_mats()[1]], c, smooth_angle=40)


def city(c, y0=-760, y1=640, far=True):
    """Constantinople seen across the Horn: sea wall, roofs, churches; only a likeness, built for distance."""
    n1 = lambda y: 24 + 13 * math.sin(y * .011 + 1.0) + 7 * math.sin(y * .027)
    def g(x, y):
        u = B.smooth((x - CITY_X + 8) / 260); e = B.smooth((y1 + 60 - y) / 170); return -4 + 5.5 * B.smooth((x - CITY_X + 12) / 14) * e + u * n1(y) * e
    X = [CITY_X - 14 + 7 * i for i in range(10)] + [CITY_X + 60 + 40 * i for i in range(15)]; Y = [y0 + (y1 + 90 - y0) * i / 60 for i in range(61)]
    M = kit.Mesh()
    for a, b in zip(X, X[1:]):
        for p, q in zip(Y, Y[1:]): M.face([(a, p, g(a, p)), (b, p, g(b, p)), (b, q, g(b, q)), (a, q, g(a, q))], 0)
    M.obj("city_ground", [B.mat("far_ground", lambda k: kit.mat_ground(k, amount=.55))], c, smooth_angle=60)
    wall_line(c, [(CITY_X, y0), (CITY_X, y1 - 60), (CITY_X + 30, y1 - 5), (CITY_X + 120, y1 + 15)], g, 10)
    r = random.Random(9); blocks(c, [(x + r.uniform(-6, 6), y + r.uniform(-6, 6)) for x in range(int(CITY_X) + 28, int(CITY_X) + 300, 38) for y in range(y0 + 20, y1 - 40, 37) if r.random() < .80 and not (abs(y - 470) < 50 and x > CITY_X + 150)], g, 5)
    M = kit.Mesh()                                 # Hagia Sophia on the first hill: great dome, half domes, buttresses, no minarets
    def dome(x, y, z, rad, k=.62, m=1): M.lathe([(rad, -3), (rad, 0)] + [(rad * math.cos(a * .1745), rad * k * math.sin(a * .1745)) for a in range(1, 10)], 24, "Z", (x, y, z), m)
    x, y = CITY_X + 205, 470; z = g(x, y)
    M.box(x - 36, x + 36, y - 35, y + 35, z - 8, z + 21, 0); M.box(x - 19, x + 19, y - 20, y + 20, z + 21, z + 37, 0); dome(x, y, z + 40, 16.5, .72); dome(x - 19, y, z + 27, 15, .7); dome(x + 19, y, z + 27, 15, .7)
    for s in (1, -1):
        for a in (-17, 9): M.box(x + a, x + a + 8, y + s * 28 - 9, y + s * 28 + 9, z, z + 34, 0)
    for x, y, k in ((CITY_X + 200, 40, 1.), (CITY_X + 120, -260, .7), (CITY_X + 90, 250, .55), (CITY_X + 230, -520, .9)):
        z = g(x, y); M.box(x - 13 * k, x + 13 * k, y - 13 * k, y + 13 * k, z - 6, z + 17 * k, 0); dome(x, y, z + 25 * k, 7.5 * k, .8); M.lathe([(7.5 * k, 0), (7.5 * k, 8 * k)], 20, "Z", (x, y, z + 17 * k), 0)
        for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)): dome(x + 8.5 * k * a, y + 8.5 * k * b, z + 18 * k, 3.6 * k, .8)
    M.obj("churches", [town_mats()[2], B.mat("lead", lambda k: kit.mat_plain(k, (.25, .27, .28), .6, .2, .4, bump=0))], c, smooth_angle=35)


def boom(c, ships=8, lod=1, k=2.6):
    """The chain across the mouth, shut, with the tall ships moored behind (inside) it. Seen from 400 m or more, so floats
    and links are drawn k times life size: at true size they are one pixel high."""
    a, b = V((L + 14, 408, 0)), V((CITY_X - 12, 560, 0)); d = b - a; hd = math.atan2(d.y, d.x)
    ch = B.build_chain(c, length=(d.length + 14) / k, spacing=6.2, origin=a - d.normalized() * 14, heading=hd, near=0, bow=-.03, towers=(False, False)); ch["root"].scale = (k, k, k)
    for q, r in ((a, hd), (b, hd + math.pi)): B.add(c, "boom_tower", B.proto(("tower",), B._shore_tower), None, q, (0, 0, r))
    n = V((math.sin(hd), -math.cos(hd), 0))
    for i in range(ships):
        p = a + d * ((i + .8) / (ships + .6)) + n * 42
        B.float_at(B.build_roundship(c, f"guard{i}", sail="furled", lod=lod, livery=("red", "ochre", "dark")[i % 3], flag=("genoa", "empire")[i % 2]), p.x, p.y, hd + math.pi / 2, B.DRAFT_ROUND, .08, .01, i)
    return ch


# ---------------------------------------------------------------- shots
@shot("s01a", row="s01", at=0, frames=158)
def s01a(c, F):
    """Oars and rowers against the sea, as if afloat; then the camera drops back and the ship is on a hill."""
    exp = look("low_sun", az=300, elev=17); X = 190.
    h = fleet(c, [X + 96, X + 48, X, X - 48, X - 96], (X, -10), sails="set", turf=800, trees=50)
    p = V(h.place(h.ships[2], X).location)
    climb(c, h, F, near=(X + 6, -30), lod=lambda d: 0 if d < 24 else 1)
    for i, g in enumerate(h.ships): R.crew_ship(c, g, 72, start=[-20, 5, -38, -30, 11][i], lod=0 if i == 2 else 1, seed=i, drummer=i == 2)
    capstan(c, h, F, 2, X + 36, -1, seed=1); capstan(c, h, F, 1, X + 84, -1, seed=2, lod=1)
    S.crowd(c, "ottoman_standard", "march", [(X + 16, h.y(X + 16) - 15), (X + 60, h.y(X + 60) - 15)], 2, seed=5, width=1.2, spacing=14, ground=h.ground)
    q = lambda *a: p + V(a)
    for t in list(c.objects):              # no grass right in front of the low lens
        if t.name.startswith("haul.turf") and -32 < t.location.y - h.y(X) < -4 and X - 8 < t.location.x < X + 30: bpy.data.objects.remove(t)
    cam_move([(1, q(11.0, -12.0, 2.3), q(-2, 0, 4.1), 42), (46, q(12.0, -14.0, 2.7), q(-1.5, 0, 3.9), 38), (104, q(5, -31, 7.0), q(3, 0, 4.4), 31), (158, q(-17, -41, 11.5), q(14, 0, 5.8), 30)])
    return exp + .12


def rider(h, x):
    """q(f, dx, dy, dz): a point carried along by the ship that starts at x."""
    g = B.root_empty(kit.collection("probe"), "probe", (0, 0, 0), 0); a = V(h.place(g, x).location); b = V(h.place(g, x + 10).location); bpy.data.objects.remove(g)
    return lambda f, *d: a + (b - a) * (VEL * (f - 1) / 10) + V(d)


def slide(c, h, i, F, x_of_f):
    """A ship goes down the last of the track into the water; x_of_f gives its place on the track."""
    g = h.ships[i]; cr = next(o for o in g.children if o.name.endswith(".cradle"))
    for f in range(1, F + 1):
        h.place(g, x_of_f(f))
        for q in ("location", "rotation_euler"): g.keyframe_insert(q, frame=f)
        for q in ("hide_render", "hide_viewport"): cr.keyframe_insert(q, frame=f)
    linear(g); linear(cr)


def spray(c, F, puffs, cam):
    """Short bursts of white water. puffs: (x, y, z, size, first_frame): each leaps up, falls back and is gone in a second."""
    old = set(c.objects); smoke(c, [(x, y, z, k, 0, .95, max(2, f)) for x, y, z, k, f in puffs], cam, F, color=(.80, .84, .86), glow=.85)
    for o, (x, y, z, k, f) in zip([o for o in c.objects if o not in old], puffs):
        o.animation_data_clear()
        for t in range(0, 31, 2):
            u = t / 30; e = max(.001, math.sin(math.pi * u ** .6)); o.location = (x + .8 * u, y, z + k * (1.5 * u - 1.7 * u * u)); o.scale = (k * (.5 + .7 * u) * min(1, e * 2), k * (.35 + .75 * u) * e, 1)
            o.keyframe_insert("location", frame=f + t); o.keyframe_insert("scale", frame=f + t)
        linear(o); o.hide_render = True; o.keyframe_insert("hide_render", frame=1); o.hide_render = False; o.keyframe_insert("hide_render", frame=max(2, f)); o.hide_render = True; o.keyframe_insert("hide_render", frame=f + 30)


@shot("s02a", row="s02", at=0, frames=105)
def s02a(c, F):
    """The file going up to the skyline; the camera climbs with the sails ("Sails up")."""
    exp = look("low_sun", az=285, elev=17); X = 268.
    h = fleet(c, [X + 96, X + 48, X, X - 48], (X, -10), sails="set", turf=800, trees=50)
    climb(c, h, F, near=(X - 4, -26))
    for i, g in enumerate(h.ships): R.crew_ship(c, g, 72, start=[-20, 5, -8, -30][i], lod=0 if i == 2 else 1, seed=i, drummer=i == 1)
    capstan(c, h, F, 2, X + 37, -1, seed=1, lod=1)
    q = rider(h, X); cam_move([(1, q(1, -17, -24, 3.2), q(1, 4, 0, 3.4), 30), (62, q(62, -15, -26, 5.0), q(62, 7, 0, 5.4), 28), (105, q(105, -14, -28, 8.0), q(105, 11, 0, 8.6), 28)])
    return exp


@shot("s02b", row="s02", at=105, frames=130)
def s02b(c, F):
    """Drummer on the forecastle, then along the benches: men seated, rowing the air."""
    exp = look("low_sun", az=300, elev=19); X = 215.
    h = fleet(c, [X + 48, X, X - 48, X - 96], (X, -10), sails="set", turf=600, trees=50)
    climb(c, h, F, near=(X + 9, -9))
    for i, g in enumerate(h.ships): R.crew_ship(c, g, 60, start=[-20, -1, -12, -30][i], lod=0 if i == 1 else 1, seed=i + 5, drummer=i == 1)
    q = rider(h, X); cam_move([(1, q(1, 8.7, -5.6, 6.5), q(1, 10.75, 0, 5.75), 36), (36, q(36, 8.3, -6.0, 6.3), q(36, 10.2, 0, 5.4), 34), (84, q(84, 8.4, -6.8, 5.2), q(84, 2.6, 0, 2.5), 30), (130, q(130, 7.0, -7.4, 4.8), q(130, .6, 0, 2.2), 30)])
    return exp


@shot("s02c", row="s02", at=235, frames=117)
def s02c(c, F):
    """Capstan crew, the teams on the ropes, then down to the cradle sliding on greased logs."""
    exp = look("low_sun", az=300, elev=18); X = 215.
    h = fleet(c, [X + 48, X, X - 48], (X, -10), sails="set", turf=1400, trees=50)
    climb(c, h, F, near=(X + 17, -14), lod=lambda d: 0 if d < 30 else 1)
    for i, g in enumerate(h.ships): R.crew_ship(c, g, 72, start=[-20, -8, -30][i], lod=0 if i == 1 else 1, seed=i + 5)
    capstan(c, h, F, 1, X + 20, -1, seed=1, per_bar=2, r=.036); capstan(c, h, F, 0, X + 66, -1, seed=2, lod=1)
    q = lambda f, x, y, z: V((X + x, h.y(X + x) + y, h.profile(X + x) + z))
    cam_move([(1, q(1, 24.5, -17.0, 2.5), q(1, 18.5, -9.5, 1.5), 30), (48, q(48, 22.5, -18.6, 2.6), q(48, 15.5, -7.5, 1.3), 30), (80, q(80, 17.0, -17.6, 2.2), q(80, 10.5, -4.5, 1.1), 31), (117, q(117, 13.4, -8.9, 1.35), q(117, 7.0, -1.6, .55), 32)])
    return exp


def harbour(c, ships=8):
    galata_ = None; city(c); return boom(c, ships)


@shot("s03a", row="s03", at=0, frames=195)
def s03a(c, F):
    """The first hull takes the water; the camera lifts to the harbour mouth, where the chain is still shut."""
    exp = look("low_sun", az=285, elev=19)
    h = fleet(c, [L - 14, L - 66, L - 118], (L, -10), sails="furled", turf=600, haze=5200., wet=True); harbour(c); galata(c, h)
    slide(c, h, 0, F, lambda f: L - 13 + 34 * (1 - (1 - f / F) ** 1.7)); slide(c, h, 1, F, lambda f: L - 66 + .03 * f); slide(c, h, 2, F, lambda f: L - 118 + .03 * f)
    for i, g in enumerate(h.ships): R.crew_ship(c, g, 72, start=[-8, 5, -30][i], lod=0 if i == 0 else 1, seed=i)
    B.build_wake(c, h.ships[0], .22, 25, 1.75, .6)
    y = h.y(L + 8); spray(c, F, [(L + 5 + .42 * i, y + (-1.3 - .05 * i if i % 3 else 1.5), .1, 1.5 + .25 * (i % 4), 9 + 2 * i) for i in range(18)], (L + 10, -26, 5))
    S.crowd(c, "azap", "idle", (L - 34, h.y(L) - 15, L - 14, h.y(L) - 9.5), 14, seed=3, heading=60, ground=h.ground, lod=0)
    cam_move([(1, (L + 13, h.y(L) - 21, 3.4), (L + 1, h.y(L), 3.0), 30), (62, (L + 9, h.y(L) - 28, 7.0), (L + 9, h.y(L) + 4, 3.4), 30), (140, (L - 2, h.y(L) - 62, 25), (L + 58, 120, 0), 32), (195, (L - 3, h.y(L) - 64, 27), (L + 62, 128, 1), 34)])
    return exp


@shot("s03b", row="s03", at=195, frames=98)
def s03b(c, F):
    """Down the slipway behind a hull as it runs into the harbour, the city across the water."""
    exp = look("low_sun", az=250, elev=19)
    h = fleet(c, [L + 62, L - 14, L - 62], (L - 20, -10), sails="furled", turf=900, haze=5200., wet=True); city(c); boom(c, 6)
    slide(c, h, 0, F, lambda f: L + 62 + .05 * f); slide(c, h, 1, F, lambda f: L - 16 + 27 * (f / F) ** 1.25); h.place(h.ships[2], L - 200)
    for i in (0, 1): R.crew_ship(c, h.ships[i], 72, start=(-8, 5)[i], lod=1 - i, seed=i)
    for i in (0, 1): B.build_wake(c, h.ships[i], .22, 25, 1.75, .6)
    a = (L - 44, h.y(L - 44) - 9, h.profile(L - 44) + 7.5); y = h.y(L + 6)
    spray(c, F, [(L + 5 + .55 * i, y + (1.6 + .06 * i) * (1 if i % 2 else -1), .1, 1.6 + .3 * (i % 4), 24 + 3 * i) for i in range(20)], a)
    S.crowd(c, "gunner", "idle", (L - 26, h.y(L) + 13, L - 8, h.y(L) + 17.5), 10, seed=3, heading=0, ground=h.ground, lod=0)
    cam_move([(1, a, (L + 12, h.y(L), 7.5), 30), (98, (L - 35, h.y(L - 35) - 9.6, h.profile(L - 35) + 7.4), (L + 26, h.y(L) + 1, 6.0), 30)])
    return exp


@shot("s05b", row="s05", at=204, frames=58)
def s05b(c, F):
    """The empty greased track running up to the skyline."""
    exp = look("low_sun", az=248, elev=14); X = 236.
    h = hill(c, turf=900, trees=45, scrub=70); q = lambda x, y, z: V((X + x, h.y(X + x) + y, h.profile(X + x) + z))
    cam_move([(1, q(0, -.9, 1.15), q(20, .2, .4)), (F, q(5.5, -.5, 1.45), q(27, .2, .7))], 24)
    return exp + .15


@shot("s32a", row="s32", at=0, frames=82)
def s32a(c, F):
    """The whole line crossing behind Galata: Bosporus on the left, the Horn on the right."""
    exp = look("low_sun", az=292, elev=22); xs = [L - 22 - 38 * i for i in range(15)]
    kit.HAZE_DIST = 9000.; h = B.build_haul(c, count=len(xs), first=xs[0], spacing=38, length=L, height=H, relief=.5, sails=lambda x: 'set' if x < .62 * L else 'furled', far_shore=False, tackle=False, cape=CAPE, scrub=150, trees=70, turf=0); h.xs = xs; water(c, h)
    climb(c, h, F, r=.09, men=16); city(c); boom(c, 8); galata(c, h)
    cam_move([(1, (262, -196, 128), (325, 60, 30), 26), (F, (292, -184, 121), (333, 62, 30), 26)])
    return exp


def rest(c, near, lod_r=36.):
    """Galleys lying at rest in the Horn, sails furled, nobody at the oars."""
    r = random.Random(12); out = []
    for i, (x, y) in enumerate([(L + 34 + 30 * k + 9 * (j % 2), -150 + 27 * j) for k in range(3) for j in range(12)]):
        x += r.uniform(-5, 5); y += r.uniform(-4, 4); d = math.dist(near[:2], (x, y))
        g = B.build_galley(c, f"rest{i:02d}", sail="furled", oars="trailed" if d < lod_r else "bank:trailed", lod=0 if d < lod_r else 1); B.float_at(g, x, y, r.gauss(.12, .10), B.DRAFT_GALLEY, .07, .018, i); out.append(g)
    return out


@shot("s61a", row="s61", at=0, frames=200)
def s61a(c, F):
    """Empty track in low sun, then down to the harbour where the ships lie."""
    exp = look("low_sun", az=262, elev=11); X = 372.
    h = hill(c, turf=1600, trees=45, haze=5200., wet=True); city(c); boom(c, 7); rest(c, (0, 0)); galata(c, h); capstan(c, h, F, None, X + 24, 1, crew=False, seed=1)
    q = lambda x, y, z: V((X + x, h.y(X + x) + y, h.profile(X + x) + z))
    cam_move([(1, q(0, -1.7, 1.2), q(16, .4, .5), 26), (70, q(6, -2.4, 2.0), q(26, .4, .6), 26), (200, q(26, -9, 13), V((L + 40, 6, 0)), 28)])
    return exp + .2


@shot("s61b", row="s61", at=200, frames=142)
def s61b(c, F):
    """Among the galleys at rest."""
    exp = look("low_sun", az=262, elev=11); a = (L + 10, -92, 5.6)
    h = hill(c, turf=0, trees=60, haze=5200., wet=True); city(c); boom(c, 7); rest(c, a); galata(c, h)
    cam_move([(1, a, (L + 40, 0, 5.0), 32), (F, (L + 12, -76, 7.6), (L + 44, 16, 5.4), 32)])
    return exp + .2


@shot("s61c", row="s61", at=342, frames=173)
def s61c(c, F):
    """The harbour from above, still; the last frame carries the end screen."""
    exp = look("low_sun", az=262, elev=11)
    h = hill(c, turf=200, trees=45, haze=4600., wet=True); city(c); boom(c, 7); rest(c, (0, 0))
    cam_move([(1, (L - 96, -46, 44), (L + 90, 10, 6), 30), (F, (L - 90, -43, 47), (L + 90, 12, 15), 30)])
    return exp + .2


if __name__ == "__main__": main()
