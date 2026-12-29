"""Sword fight toolkit (Reyan, 2026-12-27). Bodies come from build_cast; everything that made the old hook look wrong is replaced here:
  - arms: a real shoulder, upper arm, elbow and forearm (the arm never stretches and never bends like a tube), wrist follows the forearm
  - feet stand still in the world and step (IK), the heel lifts when the leg is long, the hips drop when it is too long
  - every body part has its own keys with its own easing: "hit" speeds up into the blow, "back" overshoots and settles, "out" recovers
  - hit-stop: Clock holds the action for 2 frames on a clash, the camera and the sparks go on
  - cape and long skirts: a small cloth solver (position based), pinned to the shoulders or the belt, it lags behind the body
  - the finished motion is written to a .pc2 file, so Eevee and Cycles both blur the moving body (a frame handler cannot do that)
Units: metres, degrees, frames. A fighter's own axes: +x forward, +y left, z up, origin on the ground under the hips."""
import hashlib, math, os, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import kit
import build_soldiers as S
import build_cast as C
from build_soldiers import rot, unit, frame_z, ss
CACHE = os.path.join(kit.EP, "out", "fight_cache"); os.makedirs(CACHE, exist_ok=True)
UL, FA, LG = S.UL, S.FA, S.LG
BLADE, LEATHER_, CLOTH_, MAIL_ = 6, 7, 8, 9                      # extra material slots after the six of hero_materials()
A = lambda *p: np.array(p, float)


# ------------------------------------------------------------------ keys
def _ease(u, kind):
    u = min(1., max(0., u))
    if kind == "hit": return u ** 2.7
    if kind == "out": return 1 - (1 - u) ** 3
    if kind == "back": c = 1.9; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
    if kind == "lin": return u
    return u * u * (3 - 2 * u)
DIRS = ("bR", "bL", "eR", "eL", "nR")                  # directions turn on a sphere instead of cutting the corner


class Keys:
    """Keys(base, [(t, ease, dict(field=value, ...)), ...]). Every field has its own track: only the keys that name it count."""
    def __init__(s, base, keys):
        s.tr = {k: [(-1e6, "lin", np.atleast_1d(np.array(v, float)))] for k, v in base.items()}
        for t, e, d in keys:
            for k, v in d.items(): s.tr[k].append((t, e, np.atleast_1d(np.array(v, float))))
    def at(s, k, t):
        T = s.tr[k]; i = max(j for j in range(len(T)) if T[j][0] <= t)
        if i == len(T) - 1: return T[i][2].copy()
        (a, _, p), (b, e, q) = T[i], T[i + 1]
        if a < -1e5: return p.copy() if t < b - 8 else s._mix(k, p, q, _ease((t - b + 8) / 8, e))
        return s._mix(k, p, q, _ease((t - a) / (b - a), e))
    def _mix(s, k, p, q, u):
        if k not in DIRS: return p + (q - p) * u
        p, q = unit(p), unit(q); w = math.acos(float(np.clip(p @ q, -1, 1)))
        return unit(p) if w < 1e-3 else unit((p * math.sin((1 - u) * w) + q * math.sin(u * w)) / max(1e-6, math.sin(w)))


class Clock:
    """Film frame -> action time. stops = [(action time, frames held)]."""
    def __init__(s, stops=(), speed=1.): s.stops, s.speed = sorted(stops), speed
    def __call__(s, f):
        t = f * s.speed
        for a, n in s.stops:
            if t <= a: break
            t = max(a, t - n)
        return t
    def film(s, t): return t / s.speed + sum(n for a, n in s.stops if a < t)


BASE = dict(x=0., y=0., z=-.07, yaw=0., prot=(0, 4, 0), cro=(0, 6, 0), hro=(0, -4, 0), hR=(.36, -.22, 1.18), hL=(.22, .26, 1.16), eR=(-.25, -.75, -.6), eL=(-.3, .8, -.55), bR=(.55, .15, .82),
            jaw=0., brow=-1., eyes=(0., 0.), blink=0., sway=0., shl=(0, 0, 0))


class Feet:
    """steps = [(start, end, x, y, yaw), ...] in world space; a foot is still between its steps."""
    def __init__(s, x, y, yaw, steps=()): s.p0, s.steps = A(x, y, yaw), [(a, b, A(*p)) for a, b, *p in steps]
    def at(s, t):
        p = s.p0
        for a, b, q in s.steps:
            if t >= b: p = q; continue
            if t <= a: break
            u = (t - a) / (b - a); e = u * u * (3 - 2 * u); d = float(np.hypot(*(q - p)[:2])); h = min(.14, .035 + .13 * d) * math.sin(math.pi * u ** .85); return p + (q - p) * e, h, 34 * math.sin(math.pi * min(1, u * 1.5)) * (u < .67) - 12 * math.sin(math.pi * max(0, (u - .6) / .4))
        return p, 0., 0.


# ------------------------------------------------------------------ body
class FFig(C.HFig):
    """HFig without the arms of S.man; the arms and hands come from solve()."""
    def __init__(s, topo, dye, arms, skirt=True): s._arms, s._on = arms, []; super().__init__(1., topo, 2, dye); s.no_skirt = not skirt
    def add(s, verts, faces, uvs, col, slot, mat, flat, pat=0): super().add(verts, faces, uvs, col, slot, MAIL_ if np.ndim(pat) == 0 and pat == 2 else mat, flat, pat)
    @property
    def hands(s): return s._on
    @hands.setter
    def hands(s, v): pass
    def loft(s, C_, X, Y, rx, ry, m, col=(1, 1, 1), slot=0, mat=0, caps=(True, True), arc=None, rip=None, shade=None, flat=False, pat=0):
        if s.fig and m == 11 and slot: s._on = s._arms; return
        if s.fig and col is S.SKIN and m in (8, 5, 9): return
        if not s.fig and m == 24 and slot: return
        super().loft(C_, X, Y, rx, ry, m, col, slot, mat, caps, arc, rip, shade, flat, pat)
    def ball(s, c, R, r, m=10, n=7, **kw):
        if s.fig and m == 11 and n == 7 and kw.get("slot"): s._on = s._arms; return
        super().ball(c, R, r, m, n, **kw)
    def grid(s, G, col=(1, 1, 1), slot=0, mat=0, closed=True, caps=(False, False), shade=None, flat=False, uv=None, pat=0):
        if s.fig and s.no_skirt and not closed and (slot and len(G) == 8 or len(G) == 4 and pat == 2): return
        super().grid(G, col, slot, mat, closed, caps, shade, flat, uv, pat)


def _reach(a, target, pole):
    """Shoulder a -> hand: the target is pulled in to what the arm can reach, so bones keep their length."""
    d = target - a; L = float(np.linalg.norm(d)); m = (UL + FA) * .985; lo = abs(UL - FA) + .10
    t = a + d / (L + 1e-9) * min(max(L, lo), m); return S.ik(a, t, UL, FA, pole), t


def _loft(F, a, b, ts, rs, side, sq=1., m=22, bend=None, **kw):
    P = np.array([a + (b - a) * t for t in ts]); d = unit(b - a); X = unit(side - d * (side @ d)); Y = np.cross(d, X)
    if bend is not None: P = P + np.array(bend)[:, None] * Y
    F.loft(P, X, Y, np.array(rs) * sq, np.array(rs), m, **kw)


def arm(F, sh, el, wr, Rc, y, kind, K):
    """A dressed arm. Rounded ends overlap at the elbow, so a sharp bend keeps its volume and its point."""
    bk = K["bulk"]; d1, d2 = unit(el - sh), unit(wr - el); side = np.cross(d1, d2); side = unit(side) if np.linalg.norm(side) > .05 else unit(np.cross(d1, Rc[:, 0]) + 1e-3); out = unit(d1 - d2 + 1e-4); sl = K["sleeve"]; mail = kind == "mail"; q = int(K["quilt"])
    nk = F._neck; mid = nk * .45 + sh * .55 + Rc @ V3(0, 0, .012); fw = Rc[:, 0]
    pts = np.array([nk, mid, sh + d1 * .015, sh + d1 * .08]); T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; X = fw - T * (T @ fw)[:, None]; X /= np.linalg.norm(X, axis=1)[:, None] + 1e-9
    kw = dict(col=S.MAILC, mat=1, pat=2) if mail else dict(slot=sl, pat=q)
    F.loft(pts, X, np.cross(T, X), np.array((.066, .070, .072, .058)) * bk, np.array((.024, .044, .062, .056)) * bk, 22, caps=(False, False), **kw)                   # shoulder slope
    F.ball(sh + d1 * .020 - Rc[:, 1] * y * .004, frame_z(d1, fw), A(.061, .060, .078) * bk, 20, 11, **kw)                                                       # deltoid
    ph = np.linspace(0, 7, 9) + y; tw = 1.0 if not q else 1.12
    _loft(F, sh, el, (.02, .12, .28, .45, .62, .78, .92, 1.0, 1.05), np.array((.052, .062, .064, .061, .056, .052, .051, .046, .022)) * bk * tw, side, 1.04, slot=sl, pat=q, rip=(np.array((0, .01, .02, .03, .04, .06, .09, .08, .02)), 3, ph), caps=(False, True))
    if mail: _loft(F, sh, el, (.05, .25, .5, .72, .80, .805), np.array((.062, .068, .066, .066, .069, .055)) * bk, side, 1.03, col=S.MAILC, mat=1, pat=2, caps=(False, False))
    F.ball(el + out * .004, frame_z(d2, out), A(.047, .046, .050) * bk * tw, 18, 9, slot=sl, pat=q)                                                             # elbow
    if kind == "robe":                                  # wide sleeve of a kaftan, falls open below the wrist
        dn = V3(0, 0, -1) - d2 * -d2[2]; _loft(F, el, wr, (-.05, .1, .3, .55, .78, .90, .905), (.044, .056, .062, .066, .070, .073, .060), side, 1., slot=sl, rip=(np.array((.0, .03, .05, .07, .08, .08, .08)), 4, np.arange(7) * .9), caps=(True, False)); _loft(F, el, wr, (.86, .92, .97, 1.02), (.042, .040, .037, .033), side, 1., slot=2, caps=(False, False))
        _loft(F, el, wr, (.872, .888, .905), (.0755, .077, .0745), side, 1., col=(.55, .36, .09), caps=(False, False))
    else:
        _loft(F, el, wr, (-.05, .05, .18, .34, .55, .78, 1.0), np.array((.040, .048, .052, .050, .043, .036, .032)) * bk ** .5 * tw, side, 1.02, slot=sl, pat=q, rip=(np.array((.02, .05, .06, .04, .03, .03, .03)), 3, np.arange(7) * 1.2), caps=(True, False))
        if kind in ("mail", "leather"):                 # vambrace: leather, steel splints, straps
            w = 1.04; _loft(F, el, wr, (.22, .24, .42, .62, .84, .96, .97), np.array((.050, .056, .055, .049, .043, .042, .036)) * w, side, 1.02, col=(.055, .026, .014), mat=LEATHER_, caps=(False, False)); X = side; Y = np.cross(d2, X)
            if kind == "mail":
                for a in np.linspace(0, 2 * math.pi, 7)[:-1]:
                    n_ = X * math.cos(a) + Y * math.sin(a); r = lambda t: np.interp(t, (.24, .42, .62, .84, .96), (.058, .058, .052, .046, .044)); F.loft([el + (wr - el) * t + n_ * r(t) for t in (.28, .34, .55, .76, .90, .93)], np.cross(d2, n_), n_, A(.004, .0085, .0085, .0080, .0070, .003), .0028, 8, col=(.40, .40, .42), mat=BLADE)
            for t in (.33, .58, .88): _loft(F, el, wr, (t - .018, t - .012, t + .012, t + .018), np.array((.047, .062, .062, .047)) * np.interp(t, (.3, .9), (1, .78)), side, 1.02, col=(.030, .014, .008), mat=LEATHER_, caps=(False, False))
        if kind == "mail": F.ball(el + out * .020, frame_z(out, d1), (.052, .050, .036), 20, 9, col=(.42, .42, .44), mat=BLADE)                                  # steel elbow cop
def V3(*a): return np.array(a, float)


# ------------------------------------------------------------------ weapons, all along +z from the fist, edge to +x
def kilij(F, o, R, L=.80, w=.021, curve=.17, blood=0., gold=(.52, .33, .09)):
    t = np.linspace(0, 1, 30); x = -curve * np.clip(t - .18, 0, 1) ** 1.8 * 1.35; W = w * np.where(t > .72, 1 + .16 * np.sin(np.clip((t - .72) / .28, 0, 1) * math.pi), 1.) * np.where(t > .90, np.clip((1 - t) / .10, 0, 1) ** .62 * .97 + .03, 1); z = .085 + t * L
    sec = A(-1, -.55, -.1, .55, 1.0); th = A(.0030, .0034, .0024, .0020, .0002); G = np.array([[(xx + a * ww, s_ * b * (1 if q < .97 else .4), zz) for a, b, s_ in [*zip(sec, th, [1] * 5), *zip(sec[::-1], th[::-1], [-1] * 5)]] for xx, ww, zz, q in zip(x, W, z, t)])
    g = G.reshape(-1, 3); G = (o + g @ R.T).reshape(G.shape); n = F.n; F.grid(G, (.72, .73, .75), mat=BLADE, caps=(False, True), uv=None)
    if F.topo and blood:                                # a dark irregular smear towards the point
        c = F.col[-1]; r = np.minimum(np.arange(len(c)) // 10, 29); c[t[r] > 1 - blood * (.8 + .3 * np.sin(np.arange(len(c)) * 1.7)), :3] = (.085, .006, .004)
    F.loft([o + R @ V3(-.004 * (z_ > .05), 0, z_) for z_ in (-.050, -.02, .02, .05, .078)], R[:, 0], R[:, 1], (.017, .0155, .0160, .0150, .0165), (.0125, .0115, .0120, .0110, .012), 14, col=(.030, .017, .010), mat=LEATHER_)
    F.loft([o + R @ V3(x_, 0, .078 - .10 * x_ * x_) for x_ in (-.082, -.074, -.03, 0, .03, .074, .082)], R[:, 1], R[:, 2], (.004, .008, .007, .011, .007, .008, .004), (.004, .008, .008, .014, .008, .008, .004), 12, col=gold, mat=BLADE)
    F.ball(o + R @ V3(-.012, 0, -.058), R, (.021, .016, .018), 14, 9, col=gold, mat=BLADE)
def arming(F, o, R, **k):
    t = np.linspace(0, 1, 16); W = .025 * (1 - .42 * t) * np.where(t > .90, (1 - t) / .10 * .95 + .05, 1); F.grid(np.array([[o + R @ V3(a * w, b, .085 + q * .80) for a, b in ((-1, 0), (-.3, .0030), (.3, .0030), (1, 0), (.3, -.0030), (-.3, -.0030))] for w, q in zip(W, t)]), (.66, .67, .70), mat=BLADE, caps=(False, True))
    F.loft([o + R @ V3(0, 0, z_) for z_ in (-.05, 0, .078)], R[:, 0], R[:, 1], (.014, .016, .014), (.012, .013, .012), 12, col=(.05, .024, .012), mat=LEATHER_); F.loft([o + R @ V3(x_, 0, .080) for x_ in (-.10, -.09, 0, .09, .10)], R[:, 1], R[:, 2], (.005, .008, .009, .008, .005), (.005, .008, .009, .008, .005), 10, col=(.36, .36, .38), mat=BLADE); F.ball(o + R @ V3(0, 0, -.066), R, (.024, .013, .024), 14, 8, col=(.36, .36, .38), mat=BLADE)
WEAPON = dict(kilij=kilij, sword=arming)


# ------------------------------------------------------------------ cloth
class Cloth:
    """Position based cloth on a grid n x m (row 0 pinned). closed = the columns form a ring (skirt)."""
    def __init__(s, X0, closed, stiff=.55, drag=.035, wind=(0, 0, 0)):
        s.x = X0.copy(); s.v = np.zeros_like(X0); s.closed, s.stiff, s.drag, s.wind = closed, stiff, drag, A(*wind); n, m = X0.shape[:2]; g = np.arange(n * m).reshape(n, m); P = []
        def add(a, b, k): a, b = a.ravel(), b.ravel(); P.append((a, b, np.linalg.norm(X0.reshape(-1, 3)[a] - X0.reshape(-1, 3)[b], axis=1), k))
        for o in (0, 1): add(g[o:-1:2], g[o + 1::2], 1.)
        nx = np.roll(g, -1, 1) if closed else None
        for o in (0, 1):
            if closed: add(g[:, o::2], nx[:, o::2], .9)
            else: a, b = g[:, o:-1:2], g[:, o + 1::2]; add(a[:, :b.shape[1]], b, .9)
        for o in (0, 1): add(g[o:-1:2, :-1], g[o + 1::2, 1:], .35); add(g[o:-1:2, 1:], g[o + 1::2, :-1], .35)
        for o in range(3): a, b = g[o:-2:3], g[o + 2::3]; add(a[:len(b)], b, .12)
        s.P = P; s.im = np.ones(n * m); s.im[:m] = 0
    def step(s, pin0, pin1, caps0, caps1, sub=6, it=7, t=0.):
        """One film frame. caps = [(a, b, radius a, radius b)] body capsules at the start and the end of the frame."""
        n, m = s.x.shape[:2]; dt = 1 / 30 / sub; X = s.x.reshape(-1, 3); Ve = s.v.reshape(-1, 3); bv = (pin1 - pin0).mean(0) * 30
        for k in range(sub):
            u = (k + 1) / sub; Ve[:] += dt * (A(0, 0, -9.8) + s.wind * (1 + .5 * math.sin(t * .4 + k)) * 1.); Ve[:] = Ve * (1 - s.drag) + s.drag * .62 * bv; old = X.copy(); X[:] += Ve * dt; X[:m] = pin0 + (pin1 - pin0) * u
            for _ in range(it):
                for a, b, L, w in s.P:
                    d = X[b] - X[a]; l = np.linalg.norm(d, axis=1) + 1e-9; wa, wb = s.im[a], s.im[b]; c = (w * (l - L) / l / np.maximum(wa + wb, 1e-6))[:, None] * d; X[a] += c * wa[:, None]; X[b] -= c * wb[:, None]
                for (a0, b0, ra, rb), (a1, b1, _, _) in zip(caps0, caps1):
                    a, b = a0 + (a1 - a0) * u, b0 + (b1 - b0) * u; ab = b - a; h = np.clip((X - a) @ ab / (ab @ ab + 1e-9), 0, 1); q = X - (a + h[:, None] * ab); l = np.linalg.norm(q, axis=1) + 1e-9; r = ra + (rb - ra) * h; i = (l < r) & (s.im > 0); X[i] += q[i] / l[i, None] * (r - l)[i, None]
                X[:, 2] = np.maximum(X[:, 2], .015)
            Ve[:] = (X - old) / dt; sp = np.linalg.norm(Ve, axis=1); f = np.minimum(1, 14. / (sp + 1e-6)); Ve *= f[:, None]
        return s.x


def _fine(G, k, closed):
    """Catmull-Rom refinement of a grid in both directions."""
    M = C._cr(len(G), k); G = np.einsum("ij,jkl->ikl", M, G); H = G.transpose(1, 0, 2)
    if closed: H = np.concatenate([H[-2:], H, H[:3]]); M = C._cr(len(H), k); H = np.einsum("ij,jkl->ikl", M, H)[2 * k:-2 * k]
    else: H = np.einsum("ij,jkl->ikl", C._cr(len(H), k), H)
    return H.transpose(1, 0, 2)


WRIST = 106.   # largest angle between forearm and blade that a closed fist can hold. Beyond it the wrist would have to break
def wrist(B, fd, hi=WRIST, k=14.):
    """Wrist lock: the blade is turned back, in the plane it already lies in, until the grip is one a hand can hold (soft over the last 14 degrees)."""
    a = math.degrees(math.acos(float(np.clip(B @ fd, -1, 1))))
    if a < hi - k: return B
    t = math.radians(hi - k * math.exp(-(a - hi + k) / k)); P = B - fd * (B @ fd); return unit(fd * math.cos(t) + unit(P + 1e-6) * math.sin(t))
def edge_side(D, B, fd):
    """Side of the cutting edge. Close to the line of the forearm it stays on the finger side, so that the blade never spins in the hand."""
    a = math.degrees(math.acos(float(np.clip(B @ fd, -1, 1)))); T = A(-.15, 0, 1); T = T - B * (B @ T); return unit(D - unit(T) * .8 * max(0., 1 - a / 45) - A(0, 0, 1e-4))


# ------------------------------------------------------------------ a fighter
class Fighter:
    """who = (hero, outfit) of build_cast.HEROES. arms: mail, leather, cloth, robe. extra: cape, skirt (simulated), shield. After solve() everything is known; build(c) makes the object."""
    def __init__(s, who, keys, feetL, feetR, clock, F, base=None, weapon="kilij", arms="cloth", cape=None, skirt=None, shield=False, seed=1, size=1., off_hand="relax", noise=1., blood=0.):
        s.who, s.spec = who, C.HEROES[who]; s.keys = Keys({**BASE, **(base or {})}, keys); s.fL, s.fR = feetL, feetR; s.clock, s.F = clock, F; s.weapon, s.arms, s.cape, s.skirt, s.shield, s.seed, s.size, s.off, s.noise = weapon, arms, cape, skirt, shield, seed, size, off_hand, noise; s.blood = blood; s.fix = []; s.k = s.spec["k"] * size; s._raw = False; s._tab = (None, None)
    def world(s, t):
        x, y = float(s.keys.at("x", t)[0]), float(s.keys.at("y", t)[0]); a = math.radians(float(s.keys.at("yaw", t)[0])); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.]]); return A(x, y, 0), R
    def shift(s, t, delta, before=5., after=5.):
        """World offset of the sword hand around time t (used to make two blades really meet)."""
        s.fix.append((t, A(*delta), before, after))
    def _edge(s, t, B, step=.5, turn=11.):
        """Cutting edge at time t. The grip can roll by at most `turn` degrees in half a frame, so the blade never spins in the fist."""
        key = repr([(a, d.tolist(), b) for a, d, b, _ in s.fix]); n = int((s.F + 12) / step)
        if s._tab[0] != key:
            s._raw = True; T = []
            for i in range(n):
                b, e = s.solve(i * step)
                if T:
                    p = unit(T[-1] - b * (b @ T[-1]) + 1e-9); w = math.degrees(math.atan2(float(np.cross(p, e) @ b), float(p @ e))); w = math.radians(max(-turn, min(turn, w))); e = p * math.cos(w) + np.cross(b, p) * math.sin(w)
                T.append(e)
            s._raw = False; s._tab = (key, np.array(T))
        u = min(max(t / step, 0.), n - 1.001); i = int(u); e = s._tab[1][i] * (1 - u + i) + s._tab[1][i + 1] * (u - i); return unit(e - B * (e @ B))
    def solve(s, t):
        """All joints at action time t, in the fighter's own axes."""
        g = lambda k: s.keys.at(k, t); o, Rw = s.world(t); k = s.k; P = C.hbase(); z = float(g("z")[0]); n = s.noise; w = lambda a, b: math.sin(t * a + b + s.seed * 1.7)
        P.update(prot=g("prot") + A(.6 * w(.13, 0), .6 * w(.17, 1), 0) * n, cro=g("cro") + A(.9 * w(.15, 2), .8 * w(.19, 0), .6 * w(.11, 1)) * n, hro=g("hro") + A(1.2 * w(.21, 1), 1. * w(.16, 3), .6 * w(.14, 0)) * n, abs=1., sway=float(g("sway")[0]))
        Rp = rot(*P["prot"]); feet = {}; drop = 0.
        for sd, ft, y in (("L", s.fL, 1), ("R", s.fR, -1)):
            p, h, pitch = ft.at(t); loc = Rw.T @ (A(p[0], p[1], 0) - o) / k; yaw = (p[2] - float(g("yaw")[0]) + 180) % 360 - 180; feet[sd] = [loc + A(0, 0, h / k), yaw, max(pitch, 0.) if h else 0.]
        for sd, y in (("L", 1), ("R", -1)):              # heel up when the leg is long; then the hips come down
            loc, yaw, pitch = feet[sd]
            for _ in range(40):
                hip = A(0, 0, z + S.REST) + Rp @ A(0, .092 * y, -.03); an = loc + rot(yaw, pitch) @ A(-.13, 0, .08)
                if np.linalg.norm(an - hip) < 2 * LG * .985: break
                if pitch < 58: pitch += 4
                else: z -= .012
            feet[sd][2] = pitch
        P["pel"] = A(0, 0, z)
        for sd in "LR": P["f" + sd], P["y" + sd], P["p" + sd] = feet[sd]
        Rc = Rp @ rot(*P["cro"]); W = A(0, 0, z + S.REST) + Rp @ A(0, 0, .11); H = {}; bk = s.spec["K"]["bulk"]
        for sd, y in (("L", 1), ("R", -1)):
            hp = g("h" + sd) / (k / s.spec["k"]);
            if sd == "R":
                for tt, d, b, a in s.fix:
                    q = (t - tt) / (b if t < tt else a)
                    if abs(q) < 1: hp = hp + Rw.T @ d / k * (1 - q * q) ** 2
            sh = W + Rc @ (A(0, .172 * y * bk, .272) + g("shl") * A(1, y, 1)); r = float(np.clip((hp[2] - sh[2] + .05) / .5, 0, 1)); fwd = float(np.clip((Rc.T @ (hp - sh))[0] / .5, -.5, 1)); sh = sh + Rc @ A(.035 * fwd, -.022 * y * r, .045 * r); el, wr = _reach(sh, hp, g("e" + sd)); fd = unit(wr - el); H[sd] = (sh, el, wr, fd)
        B = wrist(unit(g("bR")), H["R"][3]); fd = H["R"][3]; al = float(fd @ B); D = fd - B * al; 
        if s._raw: return B, edge_side(D, B, fd)
        e = s._edge(t, B); q = max(0., al); D2 = unit(e * math.sqrt(max(.18, 1 - q * q * .82)) + B * min(.88, q * .92)); N = np.cross(B, e)
        P["dR"], P["nR"], P["mR"], P["gR"] = D2, N, 1., C.GRIPS["fist"].copy(); P["mL"] = 0.; P["gL"] = C.GRIPS[s.off].copy(); P["nL"] = unit(np.cross(H["L"][3], A(0, 0, 1)) * 1. + A(0, -.4, -.2)); P["dL"] = H["L"][3]
        P["eyes"], P["blink"], P["jaw"], P["brow"], P["breath"] = tuple(g("eyes")), float(g("blink")[0]), max(0., float(g("jaw")[0])), float(g("brow")[0]), math.sin(t * .35 + s.seed)
        wr = H["R"][2]; hilt = wr + D2 * .066 + N * .028; edge = unit(e - B * (e @ B)); M = np.stack([edge, np.cross(B, edge), B], 1); return dict(P=P, H=H, hilt=hilt, M=M, o=o, Rw=Rw, Rc=Rc, Rp=Rp, W=W, k=k, z=z)
    def blade(s, t, q=None):
        """World segment of the blade (guard, tip), or its point at q (0 guard, 1 tip)."""
        J = s.solve(t); w = lambda p: J["o"] + J["Rw"] @ (p * J["k"]); c = lambda u: J["hilt"] + J["M"] @ A(-.17 * max(0, u - .18) ** 1.8 * 1.35 if s.weapon == "kilij" else 0, 0, .085 + .80 * u); return (w(c(0.)), w(c(1.))) if q is None else w(c(q))
    def figure(s, t, topo, cloth=None):
        J = s.solve(t); P = J["P"]; arms = [(J["H"][sd][2] + J["H"][sd][3] * .05, J["H"][sd][3]) for sd in "LR"]; F = FFig(topo, s.spec["dye"], arms, skirt=not s.skirt); fr = C.person(F, s.spec, P, "idle", 0, t / 30, True); F.fig = False; F.mute = False; F._neck = None
        for sd, y in (("L", 1), ("R", -1)): F._neck = J["W"] + J["Rc"] @ A(-.004, .056 * y, .335); sh, el, wr, fd = J["H"][sd]; arm(F, sh, el, wr, J["Rc"], y, s.arms, s.spec["K"])
        if s.weapon: WEAPON[s.weapon](F, J["hilt"], J["M"], blood=s.blood)
        if s.shield:
            sh, el, wr, fd = J["H"]["L"]; n_ = unit(np.cross(fd, A(0, 0, 1)) * 1.); n_ = n_ if n_ @ (J["Rc"][:, 0] + .4 * J["Rc"][:, 1]) > 0 else -n_; up = unit(A(0, 0, 1) - n_ * n_[2] + fd * .15); c = el * .45 + wr * .55 + n_ * .075; R = np.stack([n_, np.cross(up, n_), up], 1); F.put(S.part("gscutum5", 1., S.mk_scutum(5)), R, c)
        inv = lambda G: ((G - J["o"]) @ J["Rw"]) / J["k"]
        for G, closed, col, sl, k in cloth or ():
            G = inv(G.reshape(-1, 3)).reshape(G.shape); G = _fine(G, k, closed); n = G.shape[1]; c = np.array(col) * (.92 + .16 * np.cos(np.linspace(0, 40, n)))[None, :, None] if False else np.array(col); F.grid(G[::-1], c, mat=CLOTH_, closed=False); T = np.gradient(G, axis=0); U = np.gradient(G, axis=1); N = np.cross(T, U); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9; F.grid(G + N * .007, np.array(col) * .6, mat=CLOTH_, closed=False)
            if closed: F.tube(G[-1], .008, 6, col=(.55, .36, .09))
            else: F.tube(np.concatenate([G[:, 0], G[-1, 1:-1], G[::-1, -1]]), .0065, 6, col=np.array(col) * 1.6)
        s.J = J; return F
    # -------------------------------------------------- cloth
    def _pins(s, t):
        J = s.solve(t); w = lambda p: J["o"] + (p * J["k"]) @ J["Rw"].T; Rc, W, Rp = J["Rc"], J["W"], J["Rp"]; O = A(0, 0, J["z"] + S.REST); b = s.spec["K"]["bulk"]; r = {}
        if s.cape: a = np.linspace(-1, 1, s.cape["m"]); shr = [J["H"]["R"][0], J["H"]["L"][0]]; r["cape"] = w(np.array([W + Rc @ A(.055 * abs(q) ** 3 - .098 * (1 - .25 * q * q), .195 * q * b, .345 - .035 * q * q) for q in a]))
        if s.skirt: a = np.linspace(0, 2 * math.pi, s.skirt["m"], endpoint=False); r["skirt"] = w(np.array([O + Rp @ A(.142 * b * math.cos(q), .182 * b * math.sin(q), .045) for q in a]))
        hips = [O + Rp @ A(0, .092 * y, -.03) for y in (1, -1)]; caps = [(W + Rc @ A(-.01, .07, .22), W + Rc @ A(-.01, .07, -.10), .150 * b, .158 * b), (W + Rc @ A(-.01, -.07, .22), W + Rc @ A(-.01, -.07, -.10), .150 * b, .158 * b), (O + Rp @ A(0, .05, .02), O + Rp @ A(0, .05, -.10), .122, .125), (O + Rp @ A(0, -.05, .02), O + Rp @ A(0, -.05, -.10), .122, .125)]
        for sd, y, hip in zip("LR", (1, -1), hips):
            Rf = rot(J["P"]["y" + sd], J["P"]["p" + sd]); an = J["P"]["f" + sd] + Rf @ A(-.13, 0, .08); po = Rp @ A(1, .18 * y, 0) + .35 * rot(J["P"]["y" + sd])[:, 0]; kn = S.ik(hip, an, LG, LG, po); caps += [(hip, kn, .108, .112), (kn, an, .106, .085)]
            sh, el, wr, _ = J["H"][sd]; caps += [(sh, el, .085, .070), (el, wr, .070, .060)]
        k = J["k"]; return r, [(w(a[None])[0], w(b_[None])[0], ra * k, rb * k) for a, b_, ra, rb in caps], J
    def cloths(s):
        if not (s.cape or s.skirt): return None
        sim, out = {}, []; r0, c0, J = s._pins(s.clock(0)); Rw = J["Rw"]
        if s.cape: q = s.cape; n, m = q["n"], q["m"]; u = np.linspace(-1, 1, m); sim["cape"] = Cloth(np.array([[r0["cape"][j] + Rw @ A(-.10 * i / n * (1 - .5 * u[j] ** 2) - .02, .16 * u[j] * (i / n) ** .8, 0) * J["k"] + A(0, 0, -q["len"] * i / (n - 1)) for j in range(m)] for i in range(n)]), False, wind=q.get("wind", (0, 0, 0)), drag=q.get("drag", .02))
        if s.skirt: q = s.skirt; n, m = q["n"], q["m"]; cen = r0["skirt"].mean(0); sim["skirt"] = Cloth(np.array([[r0["skirt"][j] + unit((r0["skirt"][j] - cen) * A(1, 1, 0)) * q["flare"] * i / (n - 1) + A(0, 0, -q["len"] * i / (n - 1)) for j in range(m)] for i in range(n)]), True, wind=q.get("wind", (0, 0, 0)), drag=q.get("drag", .03))
        if s.skirt: X0 = sim["skirt"].x; cen = X0[:1].mean(1, keepdims=True); f_ = 1 + 1.2 * np.linspace(0, 1, len(X0)) ** .7; X0[..., :2] = cen[..., :2] + (X0[..., :2] - cen[..., :2]) * f_[:, None, None]
        cut = lambda k, c: c[2:] if k == "skirt" else c[:8] if len(c) <= 8 else c[:4] + c[4:6] + c[8:10]
        def stand(u):                                    # the legs start straight down inside the coat and walk into the first pose: a leg can never begin outside the cloth
            c = list(c0)
            for i in (4, 8):
                hip, kn, ra, rb = c[i]; _, an, rc, rd = c[i + 1]; h2 = hip * A(.4, .4, 1) + r0["skirt"].mean(0) * A(.6, .6, 0); k1, a1 = h2 - A(0, 0, .40 * J["k"]), h2 - A(0, 0, .80 * J["k"]); c[i] = (hip, k1 + (kn - k1) * u, ra, rb); c[i + 1] = (k1 + (kn - k1) * u, a1 + (an - a1) * u, rc, rd)
            return c
        for i in range(70):                              # settle before frame 0
            ca, cb = (stand(min(1, max(0, (i + e - 8) / 40))) if s.skirt else c0 for e in (0, 1))
            for k, v in sim.items(): v.step(r0[k], r0[k], cut(k, ca), cut(k, cb), 3, 5)
        for f in range(0, s.F + 2):
            r1, c1, _ = s._pins(s.clock(f)); row = []
            for k, v in sim.items():
                v.step(r0[k], r1[k], cut(k, c0), cut(k, c1), t=f); q = getattr(s, k); X = v.x.copy()
                if k == "skirt": X = np.concatenate([X, X[:, :1]], 1); row.append((X, True, q["col"], 0, q.get("fine", 2)))
                else: row.append((X, False, q["col"], 0, q.get("fine", 3)))
            out.append(row); r0, c0 = r1, c1
        return out
    # -------------------------------------------------- object
    def build(s, c, name, mats=None, fast=False):
        """Bakes frames 0..F+1 (kept in out/fight_cache while the code and the keys are the same) and links the object."""
        src = "".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), p), encoding="utf-8").read() for p in ("fight.py",)); sig = repr((s.who, [(k, [(a, b, v.tolist()) for a, b, v in tr]) for k, tr in s.keys.tr.items()], [(f.p0.tolist(), [(a, b, q.tolist()) for a, b, q in f.steps]) for f in (s.fL, s.fR)], s.clock.stops, s.clock.speed, s.F, s.weapon, s.arms, s.cape, s.skirt, s.shield, s.seed, s.size, s.off, s.noise, s.blood, [(a, d.tolist(), b, e) for a, d, b, e in s.fix], str(s.spec)))
        path = os.path.join(CACHE, name + "_" + hashlib.md5((src + sig).encode()).hexdigest()[:12] + ".pc2"); cl = s.cloths(); F0 = s.figure(s.clock(0), True, cl[0] if cl else None); o0, h0 = C._object.__globals__, None; v0 = np.concatenate(F0.v); t0 = time.time()
        if not os.path.exists(path) or os.path.getsize(path) != 32 + (s.F + 2) * len(v0) * 12:
            with open(path + ".tmp", "wb") as fh:
                fh.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, len(v0), 0., 1., s.F + 2))
                for f in range(s.F + 2):
                    G = s.figure(s.clock(f), False, cl[f] if cl else None); v = np.concatenate(G.v); assert len(v) == len(v0), (name, f, len(v), len(v0)); fh.write((s.J["o"] + (v * s.J["k"]) @ s.J["Rw"].T).astype("<f4").tobytes())
            os.replace(path + ".tmp", path)
        me = bpy.data.meshes.new(name); me.from_pydata(v0.tolist(), [], F0.f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([q for u in F0.uv for p in u for q in p], np.float32))
        for m in (mats or materials()): me.materials.append(m)
        me.polygons.foreach_set("material_index", F0.mat); me.color_attributes.new("paint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(F0.col).astype(np.float32).ravel()); me.attributes.new("pat", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(F0.pat)); me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v0.astype(np.float32).ravel()); me.shade_smooth()
        ob = bpy.data.objects.new(name, me); c.objects.link(ob); m = ob.modifiers.new("fight", "MESH_CACHE"); m.cache_format = "PC2"; m.filepath = path; m.frame_start = 0.; m.interpolation = "LINEAR"; m.forward_axis = "POS_Y"; m.up_axis = "POS_Z"; s.ob = ob; print(f"FIGHTER {name}: {len(v0)} points, {time.time() - t0:.1f}s"); return ob


# ------------------------------------------------------------------ contacts
def closest(p1, q1, p2, q2):
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2; a, e, f, c, b = d1 @ d1, d2 @ d2, d2 @ r, d1 @ r, d1 @ d2; den = a * e - b * b; s = float(np.clip((b * f - c * e) / den, 0, 1)) if den > 1e-9 else 0.; t = float(np.clip((b * s + f) / e, 0, 1)); s = float(np.clip((b * t - c) / a, 0, 1)); return p1 + d1 * s, p2 + d2 * t, s, t
def clash(a, b, t, move="b", rounds=5):
    """Makes the two blades touch at action time t by moving one sword hand a little; returns the contact point."""
    for _ in range(rounds):
        p, q, u, v = closest(*a.blade(t), *b.blade(t)); d = p - q
        if np.linalg.norm(d) < .006: break
        (b.shift(t, d) if move == "b" else a.shift(t, -d) if move == "a" else (a.shift(t, -d / 2), b.shift(t, d / 2)))
    print(f"CLASH t={t}: gap {np.linalg.norm(d) * 100:.1f} cm, at {u:.2f} and {v:.2f} of the blades, point {p.round(2)}"); return p


# ------------------------------------------------------------------ materials
def materials():
    """The six cast materials with mud on the hems, better skin, and real steel, leather and cloth."""
    if "fight_blade" in bpy.data.materials: return [bpy.data.materials[k] for k in ("fight_paint", "soldier_metal", "soldier_atlas", "cast_skin", "cast_eye", "cast_hair", "fight_blade", "fight_leather", "fight_cloth", "fight_mail")]
    base = C.hero_materials(); sk = next(n for n in base[3].node_tree.nodes if n.type == "BSDF_PRINCIPLED"); sk.inputs["Subsurface Weight"].default_value = .22; sk.inputs["Subsurface Scale"].default_value = .012; sk.inputs["Coat Weight"].default_value = .12; sk.inputs["Coat Roughness"].default_value = .32      # sweat
    pt = base[0].copy(); pt.name = "fight_paint"; mud(pt); at = lambda n: n("ShaderNodeAttribute", props=dict(attribute_name="paint")).outputs["Color"]; rest = lambda n: n("ShaderNodeAttribute", props=dict(attribute_name="rest")).outputs["Vector"]
    b, n = kit._start("fight_blade"); r = rest(n); fine = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=r, Scale=(260., 260., 9.)).outputs[0], Scale=1., Detail=4.).outputs[0]; spot = n("ShaderNodeTexNoise", Vector=r, Scale=38., Detail=5.).outputs[0]
    c = n.mix(n.ramp(spot, .60, .74), at(n), (.10, .085, .075, 1)); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=c, Metallic=.88, Specular_IOR_Level=.8, Roughness=n.math("ADD", .25, n.math("MULTIPLY", n.ramp(spot, .45, .75), .22)), Anisotropic=.75, Normal=n("ShaderNodeBump", Strength=.10, Distance=.0006, Height=fine).outputs[0]).outputs[0])
    l, n = kit._start("fight_leather"); r = rest(n); v = n("ShaderNodeTexVoronoi", Vector=r, Scale=210.).outputs[0]; w = n("ShaderNodeTexNoise", Vector=r, Scale=16., Detail=5.).outputs[0]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=n.mix(1., at(n), n.mix(n.ramp(w, .3, .7), (.55, .5, .46, 1), (1.7, 1.6, 1.5, 1)), "MULTIPLY"), Roughness=n.math("ADD", .36, n.math("MULTIPLY", w, .30)), Specular_IOR_Level=.4, Normal=n("ShaderNodeBump", Strength=.45, Distance=.0016, Height=n.math("ADD", v, w)).outputs[0]).outputs[0])
    k, n = kit._start("fight_cloth"); uv = n("ShaderNodeUVMap").outputs[0]; nz = n("ShaderNodeTexNoise", Vector=uv, Scale=14., Detail=6.).outputs[0]; wv = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=uv, Scale=(900., 260., 1.)).outputs[0], Scale=1., Detail=2.).outputs[0]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=n.mix(1., at(n), n.mix(n.ramp(nz, .3, .72), (.62, .60, .58, 1), (1.25, 1.22, 1.2, 1)), "MULTIPLY"), Roughness=.86, Sheen_Weight=.25, Sheen_Roughness=.5, Specular_IOR_Level=.25, Normal=n("ShaderNodeBump", Strength=.35, Distance=.002, Height=n.math("ADD", wv, nz)).outputs[0]).outputs[0]); mud(k)
    g, n = kit._start("fight_mail"); q = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]); W = .0105; row = n.math("DIVIDE", q.outputs[1], W * .62); ry = n.math("FLOOR", row); u = n.math("ADD", n.math("DIVIDE", q.outputs[0], W), n.math("MULTIPLY", ry, .5)); fx_ = n.math("SUBTRACT", n.math("FRACT", u), .5); fy = n.math("MULTIPLY", n.math("SUBTRACT", n.math("FRACT", row), .5), .8)
    d = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", fx_, fx_), n.math("MULTIPLY", fy, fy))); ring = n.math("SUBTRACT", 1., n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SUBTRACT", d, .36)), 6.5), True); far = n("ShaderNodeMapRange", i0=n("ShaderNodeCameraData").outputs["View Distance"], i1=1.6, i2=4.5, i3=1., i4=0.).outputs[0]; ring = n.math("ADD", n.math("MULTIPLY", ring, far), n.math("MULTIPLY", n.math("SUBTRACT", 1., far), .5)); rust = n("ShaderNodeTexNoise", Vector=rest(n), Scale=11., Detail=5.).outputs[0]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=n.mix(n.math("MULTIPLY", ring, .9), (.010, .010, .011, 1), n.mix(n.ramp(rust, .45, .7), (.30, .30, .31, 1), (.13, .085, .055, 1))), Metallic=.9, Roughness=n.math("ADD", .36, n.math("MULTIPLY", rust, .22)), Normal=n("ShaderNodeBump", Strength=.55, Distance=.0015, Height=ring).outputs[0]).outputs[0])
    return [pt, *base[1:], b, l, k, g]


def mud(m, top=.62):
    """Mud and soot that climb the hem: height in the rest shape, broken up by noise, a few dark drops higher up."""
    n = kit._N(m); b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); r = n("ShaderNodeAttribute", props=dict(attribute_name="rest")).outputs["Vector"]; z = n("ShaderNodeSeparateXYZ", i0=r).outputs[2]; a = n("ShaderNodeTexNoise", Vector=r, Scale=9., Detail=6.).outputs[0]; d = n("ShaderNodeTexNoise", Vector=r, Scale=46., Detail=2.).outputs[0]
    k = n.ramp(n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 1.1)), top, .06); drops = n.math("MULTIPLY", n.ramp(d, .68, .72), n.ramp(z, 1.35, .5)); f = n.math("MAXIMUM", n.math("MULTIPLY", k, .85), n.math("MULTIPLY", drops, .8)); s = b.inputs["Base Color"].links[0].from_socket
    m.node_tree.links.new(n.mix(f, s, (.022, .014, .009, 1)), b.inputs["Base Color"])


# ------------------------------------------------------------------ sparks, camera
def spark_burst(c, p, f0, F, count=110, seed=1, dirs=(0, 0, 1), speed=(1.5, 7.), life=(5, 16), size=.0026, light=55.):
    """Orange sparks thrown from a clash: each one is a hot streak that falls and fades. Plus one flash of light."""
    rng = np.random.default_rng(seed); m = bpy.data.materials.get("fight_spark")
    if not m: m, n = kit._start("fight_spark"); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=(1., .36, .07, 1), Strength=45.).outputs[0])
    v = rng.normal(size=(count, 3)); v /= np.linalg.norm(v, axis=1)[:, None]; v = v + A(*dirs) * .8; v = v / np.linalg.norm(v, axis=1)[:, None] * rng.uniform(*speed, (count, 1)) ** 1.; lf = rng.uniform(*life, count); g = A(0, 0, -9.8); p = np.array(p); vs, fs = [], []; T = np.arange(0, F + 2)
    for i in range(count): b = 6 * i; fs += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4), (b + 2, b, b + 3, b + 5)]
    def at(f):
        t = (f - f0) / 30; out = np.empty((count, 6, 3)); x = lambda q: p + v * np.maximum(q, 0)[:, None] * np.exp(-1.6 * np.maximum(q, 0))[:, None] + .5 * g * (np.maximum(q, 0)[:, None] ** 2); q = np.full(count, t); a, b = x(q - .020), x(q); d = b - a; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; s1 = np.cross(d, A(.3, .5, .8)); s1 /= np.linalg.norm(s1, axis=1)[:, None] + 1e-9; s2 = np.cross(d, s1)
        r = size * np.clip(1 - (f - f0) / lf, 0, 1) ** .6 * (f >= f0)
        for k, an in enumerate((0, 2.094, 4.189)): e = s1 * math.cos(an) + s2 * math.sin(an); out[:, k] = a + e * (r * .25)[:, None]; out[:, k + 3] = b + e * r[:, None]
        return out.reshape(-1, 3)
    path = os.path.join(CACHE, f"spark_{hashlib.md5(repr((p.tolist(), f0, F, count, seed, dirs, speed, life, size)).encode()).hexdigest()[:12]}.pc2")
    with open(path, "wb") as fh: fh.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, count * 6, 0., 1., len(T))); [fh.write(at(f).astype("<f4").tobytes()) for f in T]
    me = bpy.data.meshes.new("sparks"); me.from_pydata(at(f0 + 2).tolist(), [], fs); me.materials.append(m); o = bpy.data.objects.new("sparks", me); c.objects.link(o); o.visible_shadow = False; q = o.modifiers.new("s", "MESH_CACHE"); q.cache_format = "PC2"; q.filepath = path; q.frame_start = 0.; q.forward_axis = "POS_Y"; q.up_axis = "POS_Z"
    l = bpy.data.lights.new("flash", "POINT"); l.color = (1., .55, .22); l.shadow_soft_size = .04; lo = bpy.data.objects.new("flash", l); c.objects.link(lo); lo.location = p
    for f, e in ((0, 0.), (f0 - 1, 0.), (f0, light), (f0 + 2, light * .8), (f0 + 5, light * .2), (f0 + 9, 0.)): l.energy = e; l.keyframe_insert("energy", frame=f)
    return o


def noise1(t, seed): return sum(math.sin(t * w + seed * k) * a for w, k, a in ((.31, 1.3, .5), (.73, 2.1, .3), (1.37, 3.7, .16), (2.3, 5.1, .08)))
def handheld(F, fn, amp=.012, deg=.35, kicks=(), shutter=.5, fstop=None):
    """Camera keyed on every frame: fn(f) -> (place, target, roll, lens, focus distance or None). Hand noise on place and angle, kicks = [(frame, strength)] on blows."""
    from mathutils import Quaternion, Euler, Vector
    g = fn(1); cam = kit.camera(g[0], g[1], g[3]); cam.rotation_mode = "QUATERNION"; prev = None; cam.data.clip_start = .03
    if fstop: cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop; cam.data.dof.aperture_blades = 7
    for f in range(0, F + 2):
        p, t, roll, lens, foc = fn(f); k = sum(s * math.exp(-(f - a) / 3.2) * math.sin((f - a) * 2.4 + .8) for a, s in kicks if f >= a); p = Vector(p) + Vector([amp * noise1(f, s) for s in (1, 2, 3)]); q = (Vector(t) - p).to_track_quat("-Z", "Y") @ Euler([math.radians(deg * noise1(f * 1.1, 7) + k * 1.0), math.radians(deg * noise1(f, 9) + k * .5), math.radians(roll + deg * .7 * noise1(f * .8, 11) + k * .7)]).to_quaternion()
        if prev: q.make_compatible(prev)
        prev = q; cam.location, cam.rotation_quaternion = p, q; cam.data.lens = lens; cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)
        if fstop: cam.data.dof.focus_distance = foc; cam.data.dof.keyframe_insert("focus_distance", frame=f)
    import shotlib; shotlib.linear(cam); r = bpy.context.scene.render; r.use_motion_blur = True; r.motion_blur_shutter = shutter; return cam


def flick(l, s, amt=.12): e = l.data.energy; l.data.driver_add("energy").driver.expression = f"{e:.3f}*({1 - amt * .6:.3f}+{amt * .6:.3f}*sin(frame*.61+{s})+{amt * .4:.3f}*sin(frame*1.37+{s * 2.1}))"; return l
def sparks_at(c, p, f0, F, **kw):
    """spark_burst, returned as the list of its objects (sparks, flash) so that a shot can move them."""
    old = set(c.objects); spark_burst(c, p, f0, F, **kw); return [o for o in c.objects if o not in old]
