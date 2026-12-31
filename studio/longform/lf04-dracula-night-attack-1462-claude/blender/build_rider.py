"""LF03 horse and rider, in the mesh style and materials of build_soldiers.py. Owner: sea.

    import build_rider as H
    H.spawn(coll, "ride_walk", (x, y, z), heading=90, ground=fn, start=1)      # one rider; Mehmed by default
    H.spawn(coll, "ride_walk", path=[(x, y), (x, y), ...], ground=fn)          # follows a line, vanishes at its end
    H.spawn(coll, "ride_idle", (x, y, z), heading=-90)
    H.spawn(coll, "ride_wade", ...)                                            # slower, lifts the feet high: belly-deep water
    H.build(coll)

Actions: ride_walk 32 frames, 1.30 m/s | ride_wade 40 frames, 0.80 m/s | ride_idle 90 frames.   heading in degrees, 90 = +Y.
who = "sultan" (white turban, crimson kaftan, grey horse) or "guard" (white felt cap, blue coat, bay horse).
travel=False keeps him on the spot, so a shot can key the returned object. ground works as in build_soldiers.spawn
(function or mesh object). The rider sits 2.35 m tall over all; the horse is 2.4 m long. Keep the camera behind or beside
him, 6 m or more away: the face is the plain soldier face.

HOW: registers kind "rider" with three clips in build_soldiers at import (one shared mesh per frame), does not edit that file.
SOURCES  Mehmed riding into the sea on 20 April is told by Doukas only; entering the city on horseback, by several.
  Assumed: horse 1.50 m at the withers (an ordinary medieval riding horse), its colour, the clothes (white turban and red
  kaftan after the Bellini-circle portraits of 1479-81), short stirrups and low saddle (Turkish riding style).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import kit
import build_soldiers as S

A = S.V
PI = math.pi
CLIPS = {"ride_walk": (32, 1.30), "ride_wade": (40, .80), "ride_idle": (90, 0.)}
WHO = ("sultan", "guard")
COAT = ((.275, .262, .240), (.150, .062, .028))           # grey, bay (linear)
POINTS = ((.070, .066, .064), (.020, .014, .011))        # lower legs and muzzle
MANE = ((.115, .108, .100), (.014, .010, .009))
HOOF = (.050, .040, .032)
S.KINDS["rider"] = 2; S.ONLY["rider"] = tuple(CLIPS)
S.PALETTE["rider"] = [((.185, .012, .016), (.33, .20, .06)), ((.030, .050, .110), (.34, .24, .10))]
for _k, (_n, _v) in CLIPS.items(): S.FRAMES[_k] = _n; S.SPEED[_k] = _v
SEAT = 1.555                   # hip joints above the ground
_man, _pose, _look, _held = S.man, S.pose, S.look, S.held

# trunk rings: x, top, bottom, half width (metres, withers at 1.50; proportions read off side views of light horses, assumed)
TRUNK = np.array([(-.815, 1.27, 1.06, .055), (-.79, 1.35, 1.00, .130), (-.72, 1.425, .95, .205), (-.60, 1.485, .925, .262), (-.46, 1.495, .915, .283),
                  (-.30, 1.462, .895, .284), (-.12, 1.425, .845, .288), (.06, 1.410, .805, .288), (.22, 1.430, .785, .276), (.36, 1.490, .785, .258),
                  (.48, 1.480, .815, .240), (.60, 1.405, .865, .218), (.70, 1.310, .930, .175), (.765, 1.225, .995, .110), (.79, 1.160, 1.060, .040)])


def _body(x):
    return [np.interp(x, TRUNK[:, 0], TRUNK[:, k]) for k in (1, 2, 3)]


def _phase(f, n): return 2 * PI * f / n


def _smooth_line(P, m):
    """Catmull-Rom through P, m points."""
    P = np.asarray(P, float); Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); out = []
    for t in np.linspace(0, len(P) - 1 - 1e-6, m):
        i = int(t); u = t - i; a, b, c, d = Q[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def _horse(F, v, act, f):
    n, speed = CLIPS[act]; T = n / 30; ph = f / n; a = _phase(f, n); coat, pts, mane = COAT[v], POINTS[v], MANE[v]; q = F.q
    go = speed > 0; wade = act == "ride_wade"
    bob = .014 * math.cos(2 * a + .6) if go else .004 * math.sin(a)
    roll = (1.6 if go else .5) * math.sin(a); O = A(0, 0, bob); Rb = S.rot(0, (.9 * math.sin(2 * a)) if go else 0, roll)
    piv = A(0, 0, 1.15); B = lambda p: O + piv + (np.asarray(p, float) - piv) @ Rb.T
    # trunk: an egg section, broader low down
    m = F.seg(28); th = np.linspace(0, 2 * PI, m, endpoint=False); xs = np.unique(np.concatenate([TRUNK[:, 0], np.linspace(-.66, .66, 12 if q == 1 else 3)])); G = []
    for x in xs:
        t, b, w = _body(x); z = (t + b) / 2; h = (t - b) / 2; c, s = np.cos(th), np.sin(th)
        y = w * np.sign(c) * abs(c) ** .86 * (1 - .20 * s - .06 * s * s); G.append(np.stack([np.full(m, x), y, z + h * s], 1))
    G = B(np.array(G)); under = 1 - .28 * np.clip(-np.sin(th), 0, 1) ** 2
    F.grid(G, col=coat, caps=(True, True), shade=np.broadcast_to(under, G.shape[:2]))
    # legs. Lateral walk: left hind, left fore, right hind, right fore
    duty = .64; lift, kick, heel = (.30, 70, 26) if wade else (.11, 62, 30)
    for y, fore, off in ((1, 0, 0.), (1, 1, .75), (-1, 0, .5), (-1, 1, .25)):
        home = A(.44 if fore else -.62, (.135 if fore else .140) * y, 0)
        if go: dx, z, p = S.foot(ph + off, speed, T, duty, speed * T * duty / 2 + .02, lift, kick, heel)
        else: dx, z, p = (.05 if off == .75 else -.04 if off == .5 else 0), 0., 0.
        hoof = home + A(dx, 0, z); Rf = S.rot(0, p); slope = .062 + .10 * np.clip(dx, -.4, .4)          # the pastern leans with the leg
        fet = hoof + Rf @ A(-slope, 0, .165); side = A(0, 1, 0)
        if fore:
            top = B(A(.41 + .34 * dx, .150 * y, 1.02)); k = S.ik(top, fet, .478, .392, A(1, 0, -.1)); rr = [(0, .118), (.35, .098), (.7, .066), (.92, .056), (1.0, .060), (1.12, .050), (1.3, .036), (1.75, .036), (1.92, .045), (2, .044)]
            F.ball(B(A(.47 + .12 * dx, .118 * y, 1.14)), Rb @ S.rot(0, -22), (.155, .118, .285), 14, 9, col=coat)
        else:
            top = B(A(-.44 + .30 * dx, .165 * y, 1.00)); k = S.ik(top, fet, .505, .445, A(-1, 0, .15)); rr = [(0, .085), (.15, .118), (.35, .114), (.7, .070), (.95, .058), (1.05, .062), (1.2, .050), (1.4, .041), (1.78, .040), (1.93, .049), (2, .047)]
            F.ball(B(A(-.56 + .10 * dx, .135 * y, 1.17)), Rb @ S.rot(0, 14), (.215, .140, .300), 14, 9, col=coat)
            F.ball(top + A(.0, -.012 * y, .02), S.rot(0, 20), (.150, .118, .165), 12, 8, col=coat); F.ball(k + A(-.035, 0, .035), S.rot(0, 18), (.034, .028, .060), 7, 5, col=np.array(coat) * .8)       # point of the hock
        t = np.linspace(0, 2, 15 if q == 1 else 8); w = np.clip((t - .85) / .5, 0, 1)[:, None]; w3 = 1 - w + w * (np.array(pts) / np.array(coat)).mean()
        S.limb(F, top, k, fet, 0, 2, len(t), rr, 12, side, col=coat, caps=(False, False), shade=w3)
        cor = hoof + Rf @ A(-.012, 0, .078)
        F.loft(np.array([fet + Rf @ A(-.012, 0, .02), fet, fet * .5 + cor * .5, cor]), -side, np.cross(S.unit(cor - fet), -side), (.044, .047, .040, .050), (.046, .050, .044, .056), 10, col=pts, caps=(False, False))
        F.loft([hoof + Rf @ A(x, 0, z_) for x, z_ in ((-.012, .082), (0, .05), (.012, .0))], Rf[:, 0], -Rf[:, 1], (.056, .064, .074), (.050, .057, .064), 11, col=HOOF)
    # neck and head, nodding twice a stride
    nod = (4.2 * math.cos(2 * a + 1.0) if go else 3.0 * math.sin(a) + 1.5 * math.sin(2 * a + 1)); base = A(.50, 0, 1.20); Rn = S.rot((0 if go else 5 * math.sin(a + .7)), nod - (6 if wade else 0))
    N = lambda p: B(base + (np.asarray(p, float) - base) @ Rn.T)
    top = _smooth_line([(.30, 0, 1.49), (.50, 0, 1.63), (.70, 0, 1.83), (.88, 0, 1.985), (1.00, 0, 2.02)], 11 if q == 1 else 6)
    low = _smooth_line([(.74, 0, 1.06), (.815, 0, 1.27), (.90, 0, 1.50), (.965, 0, 1.66), (1.055, 0, 1.755)], len(top)); c = (top + low) / 2; d = (top - low) / 2
    hh = np.linalg.norm(d, axis=1); Y = d / hh[:, None]; w = np.interp(np.linspace(0, 1, len(top)), (0, .25, .5, .8, 1), (.200, .145, .108, .086, .078)); s_ = np.linspace(0, 2 * PI, F.seg(18), endpoint=False)
    G = c[:, None] + d[:, None] * np.sin(s_)[None, :, None]; G[..., 1] = w[:, None] * np.cos(s_)[None] * (1 - .28 * np.sin(s_)[None]); F.grid(N(G), col=coat, caps=(True, True), shade=np.broadcast_to(1 - .2 * np.clip(-np.sin(s_), 0, 1), G.shape[:2]))
    P0, P1 = A(1.015, 0, 1.945), A(1.385, 0, 1.475); ax = S.unit(P1 - P0); up = A(-ax[2], 0, ax[0]); Hd = lambda t, y, h: N(P0 + (P1 - P0) * t + up * h + A(0, y, 0))
    t = np.array([-.06, .0, .10, .22, .36, .50, .64, .78, .90, .98, 1.02]); hd = np.array([.045, .088, .118, .128, .118, .094, .075, .066, .066, .056, .030]); wd = np.array([.040, .072, .092, .098, .088, .068, .055, .052, .056, .048, .026]); drop = np.array([0, -.01, -.022, -.030, -.024, -.012, -.004, 0, 0, -.004, -.008])
    mz = 1 - np.clip((t - .62) / .3, 0, 1)[:, None] * (1 - (np.array(pts) / np.array(coat)).mean() * 1.4); RN = Rb @ Rn
    F.loft([Hd(a_, 0, b) for a_, b in zip(t, drop)], RN @ up, RN @ np.cross(ax, up), hd, wd, 16, col=coat, shade=mz)
    for y in (1, -1):
        e = S.frame_z(RN @ S.unit(up * .9 - ax * .5 + A(0, .22 * y, 0)), RN @ A(0, y, 0)); F.loft([Hd(.0, .052 * y, .070) + e @ A(0, 0, z) for z in (-.03, .02, .07, .12, .155)], e[:, 0], e[:, 1], (.022, .030, .027, .016, .003), (.026, .036, .030, .017, .003), 7, col=np.array(coat) * .85)
        F.ball(Hd(.27, .083 * y, .035), S.frame_z(RN @ ax, RN @ A(0, y, 0)), (.014, .017, .024), 7, 5, col=(.012, .008, .006))
        F.ball(Hd(.93, .043 * y, .020), S.frame_z(RN @ ax, RN @ A(0, y, 0)), (.010, .014, .018), 6, 4, col=np.array(pts) * .35)
    # mane falling to the right, forelock, tail
    k = len(top); u = np.linspace(0, 1, k); rows = []
    for r in np.linspace(0, 1, 5):
        L = (.19 + .05 * np.sin(u * 17) * r + .025 * np.sin(u * 41 + 1)) * np.sin(PI * (.12 + .80 * u)) ** .5
        rows.append(top + A(0, 0, .022 - 0) - np.stack([.10 * r * L, (.020 + .118 * r ** .6 * np.interp(u, (0, 1), (1.25, .85))) , L * r * 1.5], 1) + np.stack([0 * u, .012 * np.sin(a + u * 5) * r, 0 * u], 1))
    F.grid(N(np.array(rows)), col=mane, closed=False, shade=.75 + .5 * (np.sin(u * 57) * .5 + .5)[None] * np.ones((5, 1)))
    F.loft([N(top[i] + A(0, -.004, .006)) for i in range(k)], RN @ A(0, 1, 0), RN @ A(-.6, 0, .8), .020, .026, 6, col=mane)
    F.loft([Hd(x, -.008, h) for x, h in ((-.04, .085), (.08, .105), (.20, .108), (.30, .100))], RN @ up, RN @ np.cross(ax, up), (.02, .018, .014, .004), (.030, .040, .034, .008), 7, col=mane, rip=(.12, 4, np.arange(4)))
    sw = math.sin(a + .4) * (.05 if go else .09); tl = _smooth_line([(-.79, 0, 1.34), (-.90, .15 * sw, 1.31), (-.985, .5 * sw, 1.13), (-1.00, 1.1 * sw, .88), (-.985, 1.7 * sw, .64), (-.96, 2.2 * sw, .47)], 12 if q == 1 else 6); tr = np.interp(np.linspace(0, 1, len(tl)), (0, .15, .35, .7, .9, 1), (.030, .038, .062, .070, .046, .006))
    F.tube(B(tl), tr, 11, col=mane, rip=(.16, 4, np.linspace(0, 4, len(tl))))
    # saddle cloth, saddle, bridle
    cl = np.linspace(-.42, .32, 9 if q == 1 else 5); hang = np.linspace(-1.02, 1.02, 15); G = []
    for x in cl:
        t_, b_, w_ = _body(x); row = []
        for g in hang:
            an = PI / 2 - g * PI * .56; s = math.sin(an); co = math.cos(an)
            y = (w_ + .022) * np.sign(co) * abs(co) ** .86 * (1 - .20 * s - .06 * s * s); row.append((x, y + .05 * np.sign(y) * max(0, -s), (t_ + b_) / 2 + ((t_ - b_) / 2 + .022) * s))
        G.append(row)
    G = B(np.array(G)); edge = np.ones(G.shape[:2] + (1,)); cc = (.030, .050, .062) if v == 0 else (.055, .060, .038)
    F.grid(G, col=cc, closed=False)
    for e_ in (G[0], G[-1], G[:, 0], G[:, -1]): F.tube(e_, .013, 5, col=(.46, .27, .06))
    F.loft([B((x, 0, z)) for x, z in ((-.27, 1.52), (-.24, 1.545), (-.12, 1.475), (.04, 1.462), (.16, 1.485), (.215, 1.565), (.235, 1.60))], A(0, 1, 0), A(0, 0, 1), (.13, .19, .165, .145, .135, .085, .04), (.04, .062, .040, .036, .045, .055, .025), 14, col=(.085, .032, .016))
    def strap(P, r=.011, col=(.050, .022, .012)): F.tube(np.array(P), r, 5, col=col)
    ring = lambda t0, r0, r1, col=(.050, .022, .012): strap([Hd(t0, r1 * math.cos(g), r0 * math.sin(g) + np.interp(t0, t, drop)) for g in np.linspace(0, 2 * PI, 15)], .008, col)
    ring(.60, .083, .062); ring(.11, .125, .098)
    for y in (1, -1): strap([Hd(.11, .094 * y, .03), Hd(.36, .092 * y, -.01), Hd(.60, .063 * y, -.01), Hd(.80, .056 * y, -.045)], .008); F.ball(Hd(.80, .058 * y, -.045), RN, (.018, .008, .018), 7, 4, col=S.STEEL, mat=1)
    return B, Hd


def _ride_pose(kind, v, act, f):
    n, speed = CLIPS[act]; a = _phase(f, n); go = speed > 0; P = S.base_pose(); bob = .014 * math.cos(2 * a + .6) if go else .004 * math.sin(a)
    P.update(abs=0., pel=A(-.035, 0, SEAT + bob - S.REST), prot=A(0, -3 + (1.6 * math.sin(2 * a) if go else 0), .8 * math.sin(a)), cro=A(1.5 * math.sin(a), 5 + (1.8 * math.sin(2 * a + 1) if go else math.sin(a)), 0),
             hro=A(0 if go else 7 * math.sin(a), -2, 0), fL=A(.20, .375, .765 + bob), fR=A(.20, -.375, .765 + bob), pL=-10., pR=-10., yL=14., yR=-14.,
             hL=A(.36, .055, 1.10), hR=A(.20, -.23, .985), eL=A(-.6, .75, -.35), eR=A(-.7, -.75, -.1), sway=.3 * math.sin(a))
    return P


def _rider(F, v, act, f):
    B, Hd = _horse(F, v, act, f)
    def look(kind, v_):
        d = _look("janissary", 0); d.update(hat="sultan" if v == 0 else "bork", skirt=.50, tuck=0., quiver=0, beard=1, side="sabre", boot=(.13, .02, .014) if v == 0 else (.17, .08, .025), baggy=1.05, sashcol=(1, 1, 1), trouser=S.A); return d
    old = S.pose, S.look, S.held
    S.pose, S.look, S.held = _ride_pose, look, lambda *a: (None, None)
    try: P = _man(F, "janissary", 0, act, f)
    finally: S.pose, S.look, S.held = old
    # reins to the left hand, stirrups
    W = A(0, 0, S.REST + .11); Rp = S.rot(*P["prot"]); Rc = Rp @ S.rot(*P["cro"]); hand = P["pel"] + A(0, 0, S.REST) + Rp @ A(0, 0, .11) + Rc @ (P["hL"] - W)
    for y in (1, -1):
        b = Hd(.80, .060 * y, -.045); mid = (b * .45 + hand * .55) + A(0, .165 * y, -.05); F.tube(_smooth_line([b, mid, hand + A(.02, .008 * y, .0)], 8), .008, 5, col=(.050, .022, .012))
        ft = P["fL" if y > 0 else "fR"]; o = ft + A(-.035, 0, -.012)
        F.loft([o + A(x, 0, 0) for x in (-.10, .09)], A(0, 1, 0), A(0, 0, 1), .058, .009, 6, col=S.IRON, mat=1)
        for s in (-1, 1): F.tube([o + A(0, .058 * s, 0), o + A(0, .050 * s, .10), o + A(0, 0, .165)], .009, 5, col=S.IRON, mat=1)
        F.tube([o + A(0, 0, .165), A(.10, .315 * y, 1.16), A(.02, .20 * y, 1.43)], .012, 5, col=(.050, .022, .012))
    return P


def _hat(F, h, Rh, at, q, K):
    """A large wound turban on a ribbed red cap (Bellini-circle portraits of Mehmed)."""
    if h != "sultan": return _hat0(F, h, Rh, at, q, K)
    X, Y, _ = Rh.T; r = lambda prof, m, **kw: F.loft([at(-.008, 0, z) for _, z in prof], X, Y, [p[0] for p in prof], [p[0] * .90 for p in prof], m, **kw)
    r([(.090, .02), (.092, .16), (.066, .200), (.030, .222), (.008, .228)], 14, col=(.20, .016, .014), rip=(.03, 9, 0))
    r([(.098, .022), (.128, .045), (.150, .085), (.152, .120), (.136, .158), (.100, .186), (.070, .190)], 26, col=(.50, .47, .41), rip=(.030, 9, np.linspace(0, 4.2, 7)))


_hat0 = S.hat; S.hat = _hat


def _man_or_rider(F, kind, v, act, f):
    return _rider(F, v, act, f) if kind == "rider" else _man(F, kind, v, act, f)


S.man = _man_or_rider


def spawn(collection, action="ride_walk", location=(0, 0, 0), heading=90, path=None, ground=None, who="sultan", travel=True, start=1, phase=0, lod=0, name=None):
    """Returns the object (a crowd of one). See the module docstring."""
    v = WHO.index(who); pal = S.PALETTE["rider"][v]
    if path: ob = S.crowd(collection, "rider", action, path, 1, ground=ground, width=.95, jitter=0., spacing=.01, travel=travel, start=start, lod=lod, variants=(v,))
    else: ob = S.spawn(collection, "rider", action, location, heading=heading, phase=phase, variant=v, palette=v, ground=ground, travel=travel, start=start, lod=lod)
    at = ob.data.attributes                                     # no random size or shade: he must look the same in every shot
    at["dyeA"].data[0].vector, at["dyeB"].data[0].vector, at["size"].data[0].vector = pal[0], pal[1], (1, 1, 1)
    if path: at["phase"].data[0].value = float(phase); at["s0"].data[0].value = 0.; at["lat"].data[0].value = 0.
    ob.name = name or f"rider_{who}"; return ob


def build(collection, **opts): return spawn(collection, "ride_idle", (0, 0, 0), **opts)


if __name__ == "__main__":          # run_blender.py blender/build_rider.py [strip|close]  -> review/rider_*.png
    kit.reset(); c = kit.collection("rider"); kit.lighting(sun_elev=22, sun_az=300, strength=5., sky=.7)
    g = kit.Mesh(); g.box(-60, 60, -60, 60, -1, 0); g.obj("ground", [kit.mat_ground(amount=.45)], c); mode = (sys.argv[sys.argv.index("--") + 1:] or ["strip"])[0]
    if mode == "strip":
        for i in range(4): spawn(c, "ride_walk", (3.1 * i - 4.65, 0, 0), heading=0, phase=8 * i, travel=False)
        spawn(c, "ride_idle", (-3.4, 5, 0), heading=-70, who="guard"); spawn(c, "ride_wade", (.6, 5, 0), heading=-150, phase=12, travel=False); spawn(c, "ride_idle", (4.4, 5, 0), heading=60)
        kit.camera((1, -13.5, 3.2), (0, 1.5, 1.1), 36); kit.render("rider_strip", 1600, 900, 16, .3)
    else:
        spawn(c, "ride_walk", (0, 0, 0), heading=0, phase=5, travel=False); kit.camera((1.2, -5.6, 1.9), (.1, 0, 1.25), 35); kit.render("rider_side", 1280, 720, 16, .3)
        kit.camera((-4.2, -3.6, 2.4), (.2, 0, 1.35), 35); kit.render("rider_back", 1280, 720, 16, .3)
