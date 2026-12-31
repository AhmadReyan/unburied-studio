"""Dr. Vance, about 55, and two colleagues: own heads, hair, hands and clothes (straight lab coat, shirt and tie) on the body of build_cast. Owner: lab.

    import build_vance as VA                      # after shotlib
    v = VA.vance(c, (0, -1.45, 0), 270, acts=[(1, "stand"), (12, "hit_glass", 6), (40, "press", 14)],     # (frame, pose[, blend frames])
                 head=, eyes=, brow=, talk=, blinks=, hands=, move=, seed=      as in build_cast.hero,
                 look=[(frame, world_point or None[, ease])],                    # head and eyes follow a point
                 glass=((0, -1.975, 0), (0, -1, 0)),                             # plane that the palms press on (point, direction he looks); default = inner face of the lab door
                 who="vance" | "tech_a" | "tech_b", glasses=True, pen=False,
                 face=[(1, "fear"), (40, {"relief": 1.}, 12)])                   # expression keys (frame, name or mix or None[, ease]): fear shout relief warm grim. Without face= the pose brings its own
    v.hand(frame, "R", world_point, palm_dir, finger_dir, grip="flat", ease=10)  palm centre on a point (console, button, door). world_point None lets go
    v.head_at(f)  v.eye_at(f)  v.hand_at("L"|"R", f)  v.palm_at("R", f)  v.pen_tip(f)   world positions;   v.ob = the mesh
POSES (new)  hit_glass (one palm high, one low, face near the glass)  shout  pound (shout, the high palm hits the glass every 24 frames)  press (both palms, out of breath)  palm_on_glass (right palm, quiet)  run  sign  breathe  step_out (slow walk)  laugh  step_back;  all calm poses of build_cast work too
             run and step_out travel by themselves (3.1 and 0.75 m/s) unless move= is given.
SIZE   1.78 m, eyes c. 1.64 m. heading in degrees from +X, counter-clockwise (270 = facing -Y, the door).
COST   about 0.15 s of Python a frame each, c. 120k vertices. The coat follows the legs and lags behind the body by formula: no simulation, frames can be rendered in any order.
All faces are invented."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import kit
import build_soldiers as S
import build_cast as C
from build_soldiers import V, rot, unit, frame_z, ss, ik
import hashlib
PI = math.pi; UL, FW = S.UL, .275                 # upper arm, elbow to wrist (body units, a 1.70 m man)
CLOTH, FRAME, LENS = 6, 7, 8                      # extra material slots after the six of build_cast
COAT = np.array((.60, .60, .575)); GRIP = {**C.GRIPS, "glass": C._g((-3, 3, 2), 10., (46, 2, 3, 2)), "pen": C._g([(46, 44, 14), (50, 50, 18), (62, 60, 30), (68, 64, 34)], 1., (26, 62, 10, 4)), "rest": C._g((8, 12, 8), 5., (40, 8, 8, 6))}
# ---- LOOK (heads are cached under a hash of the text between these two marks)
C.FACES["vance"] = dict(v=3, lf05=1, style="part", jaw=.0560, jawz=-.057, jawr=.0195, chin=.0182, chinx=.0635, chinz=-.0975, top=.0865, wide=.0780, face=.0630, cheek=.0205, cheeky=.0450, fat=1., brow=.0094, browx=.0830, browz=.0300, hump=.1000, humpz=-.003, tip=.1100, tipz=-.0335, nose=.0098, wing=.0098, wingy=.0135,
    lip=1.05, eye=.0142, eyex=.0640, up=16., lo=-13., tilt=-2., crease=.9, irisr=27., scale=1.045, skin=(.44, .285, .215), red=.10, lips=(.33, .165, .135), iris=(.060, .070, .062), stubble=.42, hair=(.050, .045, .041), neck=.0570, old=.42, cleft=0., sculpt=0., stern=.0003, mjoin=1., bridge=.86, bags=.7, frown=.20, under=.30, lash=1., bsoft=1.)
C.FACES["tech_a"] = {**C.FACES["vance"], **dict(style="bun", jaw=.0490, jawr=.0170, chin=.0150, face=.0600, cheek=.0205, hump=.0955, tip=.1060, tipz=-.030, nose=.0082, wing=.0085, wide=.0755, brow=.0070, skin=(.235, .130, .085), iris=(.040, .022, .012), hair=(.012, .009, .008), stubble=0., old=0., frown=0., neck=.047, lip=1.35, lips=(.25, .085, .075), up=19., crease=.6)}
C.FACES["tech_b"] = {**C.FACES["vance"], **dict(style="bald", jaw=.0590, jawr=.0215, chin=.0200, face=.0660, hump=.1020, tip=.1130, wing=.0115, wide=.0800, skin=(.47, .315, .245), iris=(.05, .09, .12), hair=(.20, .19, .18), stubble=.20, old=.65, neck=.064)}


def solid5(p):
    """Softer head for modern people: full cheeks, rounded jaw, wide blends."""
    ex, ey, R = p["eyex"], p["eyey"], p["eye"]; o = p["old"]; L = p["lip"]; bz = p["browz"]; ft = p["fat"]
    q = [("+", (-.014, 0, .030), (.096, p["wide"], p["top"]), 0),
         ("+", (.020, 0, -.028), (.066, p["face"], .080), .034),
         ("+", (-.006, p["jaw"] - .003, p["jawz"]), (p["chinx"], .013, p["chinz"]), p["jawr"], p["jawr"] * .92, .036),
         ("+", (p["chinx"] + .006, 0, p["chinz"] - .001), (p["chinx"] + .006, .008, p["chinz"] - .001), p["chin"], p["chin"] * .9, .018),
         ("+", (.056, p["cheeky"] - .004, -.021), (.018, p["cheeky"] + .014, -.008), p["cheek"] * .86, .012, .026),
         ("+", (.050, .034, -.046), (.026 * ft, .024 * ft, .028), .024),
         ("-", (.052, .117, .044), (.040, .040, .036), .028),
         ("+", (p["browx"], .010, bz - .002), (p["browx"] - .022, .050, bz), p["brow"], p["brow"] * .82, .017),
         ("+", (.066, 0, -.060), (.025, .029, .027), .018),
         ("-", (ex + .0365, ey + .0010, .0062), (.0305, .0240, .0162), .0095),
         ("+", (ex, ey, .008), (ex, ey, .0081), R - .0008, R - .0008, .0065),
         ("+", (.080, 0, .024), (p["hump"] - p["nose"], 0, p["humpz"]), p["nose"] * p["bridge"], p["nose"], .013),
         ("+", (p["hump"] - p["nose"], 0, p["humpz"]), (p["tip"] - p["nose"] * 1.05, 0, p["tipz"]), p["nose"] * .98, p["nose"] * 1.05, .008),
         ("+", (.077, 0, -.008), (.083, .004, -.034), .0115, .013, .014),
         ("+", (.0925, p["wingy"] * .92, p["tipz"] - .002), (.083, p["wingy"] + .001, p["tipz"] - .001), p["wing"], p["wing"] * .75, .0085),
         ("+", (.088, 0, p["tipz"] - .007), (p["tip"] - .015, 0, p["tipz"] - .006), .006, .006, .005),
         ("-", (.1005, .0060, p["tipz"] - .0150), (.094, .0080, p["tipz"] - .0150), .0033, .0033, .003),
         ("+", (.0892, 0, -.0625), (.0765, .0215, -.0665 - p["stern"]), .0052 * L, .0034, .005),
         ("+", (.0882, 0, -.0745), (.0765, .0205, -.0690 - p["stern"]), .0062 * L, .0034, .005),
         ("-", (.0972, 0, -.0683), (.0815, .0240, -.0680 - 1.2 * p["stern"]), .0013, .0014, .0030),
         ("-", (.0970, .0190, -.040), (.0870, .0345, -.066), .0024 + .0022 * o, .0020, .011)]
    if p["frown"]: q.append(("-", (.0905, .0045, bz + .003), (.0915, .0040, bz + .016), .0004 + .0006 * o, .0004, .006))
    if o:
        for z, y in ((.050, .036), (.062, .034), (.074, .028)): q.append(("-", (.0955 - (z - .05) * .42, 0, z), (.081 - (z - .05) * .42, y, z - .003), .0008 + .0016 * o, .001, .006))
        q.append(("+", (ex + .0080, ey - .010, -.0125), (ex + .0045, ey + .011, -.0110), .0036 * o, .0032 * o, .007)); q.append(("-", (.0895, ey - .012, -.0215), (.0795, ey + .013, -.0195), .0018 * o, .0016 * o, .007))
        for a, b in ((.012, .007), (.004, .000), (-.003, -.009)): q.append(("-", (.0795, ey + .024, .5 * (a + b) + .001), (.067, ey + .035, a), .0008 * o + .0004, .0008, .004))
    return q


_solid, _cap, _hline, _hskin, _brows, _lid, _hand = C.solid, C.cap, C.hairline, C.head_skin, C.brows, C.lid, C.hand
STYLE = [None]; LID = [0., 0.]
def solid(p): return solid5(p) if p.get("lf05") else _solid(p)
def hairline(P, soft=0.):
    w = _hline(P, soft)
    if STYLE[0] == "bald": x, y, z = np.asarray(P).T; w = w * (1 - C.sm((z - .040 - .25 * np.clip(-.03 - x, 0, .08)) / .016))
    return w
def head_skin(F, p, nu=152, nv=132, scalp=1.):
    STYLE[0] = p.get("style"); return _hskin(F, p, 208, 184, .85) if STYLE[0] and nu > 100 else _hskin(F, p, nu, nv, scalp)
def cap(F, p, q, off, col=None, rough=.0018, z0=0.): return _cap(F, p, q, .0024 if p["style"] == "bun" else .0040, np.array(p["hair"]) * .55 + np.array((.27, .26, .245)) * (.30 if p["style"] != "bun" else 0.), .0004, z0) if p.get("lf05") else _cap(F, p, q, off, col, rough, z0)
def lid(p, y, blink, gaze): return _lid({**p, "up": p["up"] + LID[0], "lo": p["lo"] + LID[1]} if p.get("lf05") else p, y, blink, gaze)
def brows(F, p, q, rng, thick=1., n=110):
    if not p.get("lf05"): return _brows(F, p, q, rng, thick, n)
    h = np.array(p["hair"]); _brows(F, {**p, "hair": tuple(h * (1.0 if p["style"] != "bald" else .8))}, q, rng, .58 if p["style"] != "bun" else .55, 120)
def comb(P, d, L, q, high, n=8):
    """Strands that keep a set height over the skull and follow its curve; stray ones lift a little at the tip."""
    out = [P * 1.]; hs = L[:, None] / (n - 1)
    for i in range(1, n):
        no = C.normal(P, q); d = d - no * (d * no).sum(1)[:, None]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; d = d + np.array([0, 0, -.05]); P = P + d * hs; u = i / (n - 1); t = high * min(1., (u * 3.2)) * (1 - .45 * max(0., u - .6) / .4)
        for _ in range(2): P = P + C.normal(P, q) * (t - C.sdf(P, q))[:, None]
        out.append(P.copy())
    return np.stack(out, 1)
_crop = C.crop
def crop(F, p, q, rng, n=620, length=.034):
    """Hair that lies on the skull: a direction for every point of the scalp, strands grown along the surface in three layers."""
    if not p.get("lf05"): return _crop(F, p, q, rng, n, length)
    st = p["style"]; n = 7000 if st == "part" else 5000 if st == "bun" else 1900; R = rng.normal(0, 1, (n * 7, 3)); R /= np.linalg.norm(R, axis=1)[:, None]; P = R * C.trace(np.zeros_like(R), R, q)[:, None]; P = P[hairline(P) > rng.uniform(.10, .55, len(P))][:n]; k = len(P); x, y, z = P.T; nn = C.normal(P, q)
    top = C.sm((z - .050) / .035); back = C.sm((-.02 - x) / .04)
    if st == "part":
        y0 = .030; sd = np.tanh((y - y0) / .004); front = C.sm((x - .035) / .03) * top
        dt = np.stack([-.45 - .35 * front, sd * (1.0 - .35 * front), .10 * front], 1); ds = np.stack([-.75 + .5 * back, 0 * x, -.85 - .3 * back], 1); d = dt * top[:, None] + ds * (1 - top)[:, None]; L = (.022 + .050 * top) * rng.uniform(.75, 1.15, k); lift = .05 + .20 * front * (y < y0) + .05 * top
    elif st == "bun": d = np.array([-.108, 0, .045]) - P; d /= np.linalg.norm(d, axis=1)[:, None]; L = np.clip(np.linalg.norm(P - (-.105, 0, .045), axis=1) * 1.15, .02, .16); lift = np.full(k, .02)
    else: d = np.stack([-.7 + .5 * back, 0 * x, -1. + 0 * x], 1); L = .013 * rng.uniform(.7, 1.2, k); lift = np.full(k, .05); top = 0 * top
    d = d + rng.normal(0, .075 if st != "bun" else .03, (k, 3)); stray = rng.random(k) < (.012 if st == "part" else .004); d = d - nn * (d * nn).sum(1)[:, None]; d /= np.linalg.norm(d, axis=1)[:, None]; d = d + nn * (lift + .30 * stray)[:, None]
    pg = dict(part=.30 + .45 * (1 - top), bun=0 * top + .02, bald=0 * top + .5)[st]; w = np.clip(rng.normal(pg, .28), 0, 1)[:, None]; col = np.array(p["hair"]) * .62 * (1 - w) + np.array((.27, .26, .245)) * w * (st != "bun") + np.array(p["hair"]) * w * (st == "bun")
    vol = .0042 + (.0052 * top * (1 + .5 * front) if st == "part" else 0.); vol = vol * (1 + .35 * np.sin(y * 210 + x * 60 + 1.3) * (st == "part")) + rng.uniform(0, .0022, k) + .005 * stray * (st != "bald")
    for lay in range(3):
        i = np.arange(k) % 3 == lay; G = comb(P[i], d[i], L[i], q, vol[i] * (.6 + .2 * lay), 8 if st != "bun" else 10)
        for j in range(12):                                   # a dozen tones a layer
            m = np.zeros(len(G), bool); m[np.argsort(w[i][:, 0])[len(G) * j // 12:len(G) * (j + 1) // 12]] = True; C.locks(F, G[m], rng.uniform(.0007, .0012, m.sum()), col[i][m].mean(0), rng, 3, 0., .04, vary=.22, root=.95, flat=.55)
    if st == "bun": a = np.linspace(0, PI, 15); r = .030 * np.sin(a) ** .8; F.loft(np.stack([-.103 - .024 * np.cos(a), 0 * a, .045 + 0 * a], 1), V(0, 1, 0), V(0, 0, -1), r, r, 28, col=np.array(p["hair"]) * 1.2, mat=C.HAIRM, rip=(.05, 9, a * 2))


# ---- hands: the parts of build_cast melted into one skin, then bent by finger bones
_HD = {}
def _finger_specs(): return (((.0275, .083, (.041, .025, .020), (.0092, .0083, .0072)), (.0092, .088, (.045, .029, .021), (.0095, .0086, .0074)), (-.0092, .085, (.041, .027, .021), (.0090, .0081, .0070)), (-.0265, .077, (.033, .020, .018), (.0079, .0071, .0062))))
def _bones(g):
    """Local axes: along the hand, towards the thumb, out of the palm. -> origins (16, 3), frames (16, 3, 3), radii, lengths; bone 0 = palm."""
    D, T, N = np.eye(3); O, R, r, L = [V(0, 0, 0)], [np.eye(3)], [0.], [0.]
    def chain(b, d, ax, ang, seg, rr):
        for a, l, q in zip(ang, seg, rr): d = C._turn(d, ax, a); O.append(b); R.append(np.stack([d, ax, np.cross(d, ax)], 1)); r.append(q); L.append(l); b = b + d * l
    for i, (t, d0, seg, rr) in enumerate(_finger_specs()):
        sp = math.radians(g[12] * (1.5 - i) / 1.5); Dn = D * math.cos(sp) + T * math.sin(sp); chain(V(d0 - .008, t, .0012), Dn, unit(np.cross(Dn, N)), g[i * 3:i * 3 + 3], seg, rr)
    out, opp, j2, j3 = g[13:17]; d = unit(D * math.cos(math.radians(out)) + T * math.sin(math.radians(out))); d = unit(d * math.cos(math.radians(opp * .55)) + N * math.sin(math.radians(opp * .55))); inw = unit(N * .75 - T * .65 - d * ((N * .75 - T * .65) @ d)); chain(V(.020, .024, .004), d, unit(np.cross(d, inw)), (0, j2, j3), (.040, .031, .024), (.0125, .0102, .0088))
    return np.array(O), np.array(R), r, L
def _handmesh():
    if _HD: return _HD
    g0 = C._g((2, 4, 3), 7., (42, 12, 8, 6)); nails = []
    class Rec(S.Fig):
        def loft(s, C_, X, Y, rx, ry, m, **k):
            if m == 6: t = S.Fig(1.); S.Fig.loft(t, C_, X, Y, rx, ry, m, **k); nails.append((np.concatenate(t.v), t.f, t.uv)); return
            super().loft(C_, X, Y, rx, ry, m, **k)
    F = Rec(1.); _hand(F, V(0, 0, 0), V(1, 0, 0), V(0, 0, 1), 1, g0, (1, 1, 1), 1., 12, C.SKIN, True); me = bpy.data.meshes.new("h"); me.from_pydata(np.concatenate(F.v).tolist(), [], F.f); o = bpy.data.objects.new("h", me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .0016; m = o.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = 9; dg = bpy.context.evaluated_depsgraph_get(); e = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); v = np.array([q.co for q in e.vertices]); f = [tuple(p.vertices) for p in e.polygons]; no = np.array([q.normal for q in e.vertices]); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); bpy.data.meshes.remove(e)
    v = v + no * .0005; O, R, r, L = _bones(g0)
    def seg(a, b, ra): d = b - a; t = np.clip(((v - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(v - a - t[:, None] * d, axis=1) - ra
    dist = [np.min([seg(V(-.04, .004 * s_, 0), O[1 + 3 * i] + V(-.004, 0, 0), .0135) for i, s_ in enumerate((2, 1, -1, -2))] + [seg(V(0, .010, .002), O[13] + V(.012, .004, 0), .0125)], axis=0)] + [seg(O[i], O[i] + R[i][:, 0] * L[i], r[i]) for i in range(1, 16)]
    W = np.exp(-np.maximum(np.array(dist).T, -.004) / .0026); W /= W.sum(1)[:, None]; W[W < .02] = 0; W /= W.sum(1)[:, None]; loc = np.stack([(v - O[i]) @ R[i] for i in range(16)], 1)
    crease = sum(np.exp(-((loc[:, i, 0]) / .0016) ** 2) * (W[:, i] + W[:, i - 1] > .7) for i in range(1, 16) if i % 3 != 1); palm = np.clip(no[:, 2], 0, 1)[:, None]; col = (1 - .22 * np.clip(crease, 0, 1))[:, None] * (1 + palm * (np.array((1.10, 1.03, 1.02)) - 1)); tips = sum(W[:, i] * np.clip(loc[:, i, 0] / L[i], 0, 1) for i in (3, 6, 9, 12, 15))[:, None]; col = col * (1 + tips * (np.array((1.05, .95, .94)) - 1))
    uv = [[(v[j, 0] + .3 * v[j, 2], v[j, 1] + .3 * v[j, 2]) for j in p] for p in f]; _HD.update(W=W, loc=loc, f=f, uv=uv, col=col, nails=[(np.stack((nv - O[3 * i + 3]) @ R[3 * i + 3]), nf, nu) for i, (nv, nf, nu) in enumerate(nails)]); return _HD
def hand(F, w, D, N, y, g, col, sc=1., m=9, mat=C.SKIN, nails=True):
    if not OWN[0]: return _hand(F, w, D, N, y, g, col, sc, m, mat, nails)
    H = _handmesh(); D = unit(D); N = unit(N - D * (N @ D)); T = np.cross(D, N) * -y; B = np.stack([D, T, N], 1) * sc; O, R, _, _ = _bones(np.asarray(g, float)); v = np.einsum("vb,bij,vbj->vi", H["W"], R, H["loc"], optimize=True) + H["W"] @ O; flip = (lambda fs: fs) if y > 0 else (lambda fs: [tuple(reversed(p)) for p in fs]); c = np.array(col)
    vw = w + v @ B.T; arms = getattr(F, "_arms", None)
    if arms:                                                      # the heel of the hand bends into the forearm, so the wrist always enters the cuff
        fd = min(arms, key=lambda a: np.linalg.norm(a[0] - w))[1]; a = np.clip((.016 - v[:, 0]) / .030, 0, 1) ** 1.3; vw = vw + (a * (v[:, 0] - .016) * sc)[:, None] * (fd - D)
    F.add(vw, flip(H["f"]) if F.topo else [], flip(H["uv"]) if F.topo else [], c * H["col"], 0, mat, False)
    for i, (nv, nf, nu) in enumerate(H["nails"]): F.add(w + (O[3 * i + 3] + nv @ R[3 * i + 3].T) @ B.T, flip(nf) if F.topo else [], flip(nu) if F.topo else [], c * (1.16, 1.12, 1.10), 0, mat, False)
OWN = [False]
C.solid, C.cap, C.hairline, C.head_skin, C.brows, C.lid, C.crop, C.hand = solid, cap, hairline, head_skin, brows, lid, crop, hand
# ---- END LOOK
with open(os.path.abspath(__file__), encoding="utf-8") as _f: HAIR = "h" + hashlib.md5(_f.read().split("# ---- LOOK")[1].split("# ---- hands")[0].encode()).hexdigest()[:8]
def _spec(face, shirt, trousers, **k): return C.P_(face, (shirt, trousers), ("shorthair", HAIR), skirt=.30, baggy=.88, boot=(.012, .011, .011), sashcol=(.02, .016, .014), **k)
C.HEROES[("vance", None)] = _spec("vance", (.150, .195, .240), (.030, .031, .035), k=1.045, bulk=.97)
C.HEROES[("tech_a", None)] = _spec("tech_a", (.24, .22, .20), (.022, .024, .03), k=.975, bulk=.86)
C.HEROES[("tech_b", None)] = _spec("tech_b", (.16, .17, .15), (.05, .047, .043), k=1.03, bulk=1.06)
TIES = dict(vance=(.085, .016, .020), tech_b=(.020, .040, .034))


# ------------------------------------------------------------------ faces: weights of whole expressions, mixed freely
#          inner brow, outer brow, knit, upper lid, lower lid, corner up, corner out, cheek, upper lip, jaw
EXPR = dict(fear=(1.35, .10, .85, 10., 2., -.55, .45, .0, .0, 5.5), shout=(.25, -.35, 1.1, 4., 4., -.10, .25, .45, .9, 13.), relief=(.75, .15, .15, -7., 2., .35, .20, .25, .0, 2.2), warm=(.15, .30, .0, -3., 5.5, 1.05, .85, 1., .35, 2.0))
def express(hd, ch, jaw):
    x, y, z = hd.V.T; s = np.sign(y); ay = abs(y)
    if not hasattr(hd, "m5"):
        g = lambda c, r, on: on * np.exp(-((ay - c[0]) / r[0]) ** 2 - ((z - c[1]) / r[1]) ** 2); f = (x > .045) * 1.
        hd.m5 = dict(bi=g((.012, .034), (.015, .015), f), bo=g((.046, .032), (.018, .014), f), co=g((.026, -.0675), (.0125, .012), f), ch=g((.042, -.030), (.017, .016), f), ul=g((.006, -.061), (.014, .0065), f) * (z > -.0683), cav=f * (x > .070) * np.exp(-((z + .0683) / .0024) ** 4) * np.clip(1 - (ay / .0235) ** 2, 0, 1), nl=g((.031, -.050), (.006, .013), f))
    m = hd.m5; bi, bo, kn, _, _, cu, cw, ck, ul, _ = ch; v = hd.V.copy()
    v[:, 2] += m["bi"] * .0068 * bi + m["bo"] * .0055 * bo + m["co"] * .0062 * cu + m["ch"] * .0048 * ck + m["ul"] * .0040 * ul
    v[:, 1] += s * (m["co"] * .0062 * cw - m["bi"] * .0030 * kn + m["ch"] * .0015 * ck); v[:, 0] += m["ch"] * .0040 * ck - m["co"] * .0030 * max(0., cw) - m["nl"] * .0016 * max(cu, ck, 0) + m["bi"] * .0012 * kn - m["cav"] * .026 * min(1., jaw / 5.)
    return v
def mouth(F, fr, hd, jaw):
    """Two rows of teeth and a tongue behind the lips, only seen when the mouth opens."""
    p = hd.p; s = p["scale"]; H, Rh = fr["H"], fr["Rh"]; y = np.linspace(-.0205, .0205, 29); X = .0825 - 17 * y ** 2; g = np.radians(jaw); c, si = np.cos(g), np.sin(g); put = lambda Q: H + (Q * s) @ Rh.T
    def low(Q): Q = Q.copy(); a, b = Q[..., 0] + .010, Q[..., 2] + .020; Q[..., 0], Q[..., 2] = -.010 + a * c + b * si, -.020 + b * c - a * si; return Q
    sc = .0006 * np.abs(np.sin(y / .0082 * PI)); up = np.stack([np.stack([X - d, y, np.full(29, z) + (sc if i == 2 else 0)], 1) for i, (d, z) in enumerate(((.004, -.064), (.0, -.066), (.0002, -.0728), (.004, -.0728)))]); F.grid(put(up), (.34, .31, .26), mat=C.EYE, closed=False)
    lo = low(np.stack([np.stack([X - .0025 - d, y, np.full(29, z)], 1) for d, z in ((.004, -.0725), (.0, -.0725), (.0, -.080), (.004, -.082))])); F.grid(put(lo), (.26, .235, .195), mat=C.EYE, closed=False)
    t = np.linspace(0, 1, 9)[:, None]; w = np.sqrt(np.clip(1 - (y / .0212) ** 2, 0, 1)); U = np.stack([X - .0052, y, np.full(29, -.0700)], 1); D = U + (low(np.stack([X - .0036, y, np.full(29, -.0712)], 1)) - U) * w[:, None]      # the dark of the mouth, just in front of the skin that stretches between the lips
    o = min(1., jaw / 7.); Q = np.stack([U * (1 - k) + D * k for k in t]); Q[..., 0] += (np.interp(t[:, 0], (0, .22, .42, .80, 1), (0, 0, .0090, .0120, .0112)) * o)[:, None] * np.clip(w, .25, 1)[None]
    F.grid(put(Q), (.030, .008, .007), mat=C.SKIN, closed=False)
    F.ball(put(low(V(.062, 0, -.080)[None]))[0], Rh, V(.017, .014, .0055) * s, 14, 7, col=(.22, .070, .060), mat=C.SKIN)


# ------------------------------------------------------------------ poses, in body units (x forward, y left, z up, 1.70 m). cgL / cgR = 1: that palm lies on the glass, x is worked out
def _p(P, **k): P.update({a: (np.array(b, float) if isinstance(b, tuple) else b) for a, b in k.items()})
def _pant(P, c, amt=1., n=46):
    s = math.sin(2 * PI * c.f / n); P["cro"] = P["cro"] + V(0, -2.2 * s, 0) * amt; P["shl"] = V(0, 0, .012 * s * amt); P["pel"] = P["pel"] + V(0, 0, .004 * s * amt); P["pant"] = s * amt
def _on_glass(P, sd, y, z, tilt=.10, e=(-.35, .42, -1.)):
    k = 1 if sd == "L" else -1; P["cg" + sd] = 1.; P["fg" + sd] = 0.; P["h" + sd] = V(.48, y, z); P["d" + sd] = V(0, tilt * k, 1); P["n" + sd] = V(1, 0, 0); P["m" + sd] = 1.; P["g" + sd] = GRIP["glass"].copy(); P["e" + sd] = V(e[0], e[1] * k, e[2])
def hit_glass(P, c):               # trapped: leaning in on the front foot, one palm high, the other low, face near the glass
    s = math.sin(2 * PI * c.f / 23); _p(P, abs=1., pel=(.130, -.012, -.070), prot=(-7, 9, 0), cro=(-7, 13, 2), hro=(9, -17 + .8 * s, 4), fL=(.285, .115, 0), fR=(-.33, -.15, 0), yL=4., yR=-26., pR=30., fear=1.)
    _on_glass(P, "R", -.215, 1.500, .05, (-.3, .75, -.75)); _on_glass(P, "L", .235, 1.175, -.30); _pant(P, c, .7, 40)
def shout(P, c): hit_glass(P, c); _p(P, fear=.35, shout=.85, hro=(6, -21, 3))
def pound(P, c):                   # the high palm draws back and hits the glass every 24 frames (contact on picture 24, 48, 72 ... of the shot, not of the pose); body jolts with it
    shout(P, c); u = (c.f % 24) / 24.; back = ss((u - .30) / .38) * (1 - ss((u - .82) / .18) ** 2); P["cgR"] = 1 - back; P["hR"] = V(.20, -.265, 1.330) * back + P["hR"] * (1 - back); P["gR"] = C.GRIPS["fist"] * back * .8 + P["gR"] * (1 - back * .8); P["cro"] = P["cro"] + V(9 * back, -7 * back, -5 * back); P["pel"] = P["pel"] + V(-.030, 0, .006) * back; P["hro"] = P["hro"] + V(-7 * back, 6 * back, 0)
# ---- the hook: he runs at the closing gap, hits the glass with shoulder and forearms, hammers on it with the side of the fist, ends with one low palm
def _fist_on(P, sd, y, z, lean=.0, e=(.6, .9, -.8), on=1.):
    """The side of the closed fist (little finger) lies on the glass; the forearm hangs below it, along the glass."""
    k = 1 if sd == "L" else -1; P["fg" + sd] = on; P["cg" + sd] = 0.; P["h" + sd] = V(.48, y, z); P["d" + sd] = V(0, lean * k, 1); P["n" + sd] = V(.10, -k, 0); P["m" + sd] = 1.; P["g" + sd] = C.GRIPS["fist"].copy(); P["e" + sd] = V(e[0], e[1] * k, e[2])
def lunge(P, c):                   # one long stride towards the gap, the right arm stretched out for it
    u = math.sin(c.f * .42); _p(P, abs=1., pel=(.10, 0, -.060 + .012 * u), prot=(-6, 12, 0), cro=(-10, 15, 2), hro=(8, -20, 3), fL=(.31, .115, 0), fR=(-.36, -.14, 0), yR=-14., pR=34., fear=1., cgL=0., cgR=0., fgL=0., fgR=0., hR=(.60, .06, 1.24 + .02 * u), eR=(-.2, -.6, -.9), dR=(1, .1, .45), nR=(.1, 1, 0), mR=1., hL=(.13, .285, .98), eL=(-.7, .5, -.7)); P["gR"] = C.GRIPS["relax"] * .5 + C.GRIPS["flat"] * .5
def impact(P, c):                  # shoulder and both forearms on the glass
    _p(P, abs=1., pel=(.215, .02, -.055), prot=(16, 9, 0), cro=(18, 8, 4), hro=(-22, -6, 6), fL=(.16, .13, 0), fR=(-.30, -.13, 0), yR=-20., pR=26., fear=1.); _fist_on(P, "R", -.255, 1.300, .02, (-.85, .15, -1.)); _fist_on(P, "L", .150, 1.250, .15, (-.2, .15, -1.))
def plead(P, c):                   # one flat palm low on the glass, forehead almost on it, the other forearm leans beside it
    _p(P, abs=1., pel=(.190, -.005, -.070), prot=(-3, 9, 0), cro=(-4, 11, 2), hro=(5, -12, 3), fL=(.26, .115, 0), fR=(-.24, -.15, 0), yR=-22., pR=20., fear=.35, shout=.85); _on_glass(P, "R", -.165, 1.225, .10, (-.2, .9, -.8)); _fist_on(P, "L", .165, 1.160, .30, (-.35, .20, -1.)); _pant(P, c, .8, 40)
def sink(P, c):                    # he has understood: shoulders down, the palm has slid down the glass
    _p(P, abs=1., pel=(.165, -.005, -.105), prot=(-2, 8, 0), cro=(-2, 12, 0), hro=(4, 5, 3), fL=(.24, .115, 0), fR=(-.22, -.15, 0), yR=-22., pR=20., fear=.5); _on_glass(P, "R", -.175, .985, .16, (-.2, .9, -.8)); _fist_on(P, "L", .185, 1.030, .30, (-.35, .20, -1.)); _pant(P, c, .45, 64); P["shl"] = P["shl"] + V(.012, 0, -.030)
def plead_low(P, c):               # plead, the palm has slid a hand's width down the glass
    plead(P, c); _on_glass(P, "R", -.170, 1.110, .13, (-.2, .9, -.8))
def low_palm(P, c):                # palm_on_glass with the hand at chest height
    palm_on_glass(P, c); _on_glass(P, "R", -.215, 1.255, .06, (-.3, .8, -.8))
def pounding(name, hits):
    """Makes the pose `name`: the right fist hits the glass on every picture in `hits`; the body goes with it and springs back."""
    W = min([15] + [b - a - 2 for a, b in zip(hits, hits[1:])])          # length of one swing
    def pose(P, c):
        plead(P, c); _fist_on(P, "R", -.290, 1.330, .0, (-.85, .20, -1.)); f = c.f; b = r = 0.
        for h in hits:
            if h - W <= f < h: b = max(b, ss((f - h + W) / (W - 6)) * (1 - max(0., (f - h + 5) / 5.) ** 2.2))
            if f >= h: r += math.exp(-(f - h) / 3.2) * math.cos((f - h) * .75)
        P["fgR"] = 1 - b if b < 1 else 0.; P["hR"] = P["hR"] * (1 - b) + V(.17, -.360, 1.490) * b; P["dR"] = P["dR"] * (1 - b) + V(-.35, .10, 1) * b; P["eR"] = P["eR"] * (1 - b) + V(-.7, -.7, -1.) * b
        P["pel"] = P["pel"] + V(-.045 * b - .022 * r, 0, .008 * b); P["cro"] = P["cro"] + V(-13 * b + 5 * r, -6 * b - 3 * r, 0); P["hro"] = P["hro"] + V(9 * b, 3 * b + 4 * r, 0); P["shout"] = .85 + .15 * min(1., abs(r))
    pose.__name__ = name; C.POSES[name] = pose; return name
def press(P, c):
    _p(P, abs=1., pel=(.115, -.010, -.060), prot=(-6, 9, 0), cro=(-5, 14, 2), hro=(7, -12, 5), fL=(.27, .115, 0), fR=(-.24, -.15, 0), yR=-22., pR=18., fear=.75); _on_glass(P, "R", -.205, 1.440, .06, (-.3, .7, -.8)); _on_glass(P, "L", .230, 1.140, -.32); _pant(P, c)
def palm_on_glass(P, c):
    _p(P, abs=1., pel=(.075, -.010, -.030), prot=(2, 5, 0), cro=(2, 8, 0), hro=(-3, -8, 2), fL=(.20, .115, 0), fR=(-.03, -.12, 0), hL=(.10, .225, .80), fear=.45); _on_glass(P, "R", -.165, 1.400, .04, (-.3, .6, -.8)); _pant(P, c, .55, 60)
def run(P, c):
    f = c.f % 22; keep = S.SPEED["run"]; S.SPEED["run"] = RUN / c.k
    try: g = C.S_gait(P, f, "run")
    finally: S.SPEED["run"] = keep
    _p(P, hL=(.15 - .20 * g, .215, 1.06 - .09 * g), hR=(.15 + .20 * g, -.215, 1.06 + .09 * g), eL=(-.75, .22, -.85), eR=(-.75, -.22, -.85), gL=C.GRIPS["clasp"] * .9, gR=C.GRIPS["clasp"] * .9, nL=(.1, -1, 0), nR=(.1, 1, 0), fear=.7)
def sign(P, c):                    # at the console: top 0.95 m
    s = math.sin(c.a); _p(P, abs=1., pel=(-.05, 0, -.035), prot=(0, 10, 0), cro=(-4, 20 + s, 0), hro=(3, 14, 0), fL=(.14, .13, 0), fR=(-.10, -.13, 0), hR=(.40, -.10, .955), eR=(-.4, -.9, -.2), mR=1., dR=(.72, .42, -.42), nR=(-.05, .55, -.84), hL=(.36, .24, .955), eL=(-.4, .9, -.1), mL=1., dL=(.85, -.35, -.22), nL=(0, 0, -1), wtL=1., wtR=1., grim=1.); P["gR"] = GRIP["pen"].copy(); P["gL"] = GRIP["rest"].copy()
def breathe(P, c):                 # stands bent, one hand on the chest, long deep breaths
    _p(P, abs=1., pel=(-.03, 0, -.030), prot=(0, 6, 0), cro=(0, 13, 0), hro=(0, 4, 0), fL=(.16, .13, 0), fR=(.02, -.13, 0), hR=(.215, .02, 1.215), eR=(-.2, -1, -.4), mR=1., dR=(.10, .93, .30), nR=(-1, .1, 0), hL=(.09, .225, .80), relief=.9); _pant(P, c, 1.7, 62); P["gR"] = GRIP["rest"].copy(); P["hR"] = P["hR"] + V(.006, 0, .006) * P["pant"]
def step_out(P, c):
    g = C._gait(P, c, "step_out"); _p(P, prot=(-2 * g, 5, 0), cro=(3 * g, 7, 0), hro=(0, -2, 0), hL=(.05 - .09 * g, .225, .80), hR=(.05 + .09 * g, -.225, .80), relief=.9); _pant(P, c, .8, 60)
def laugh(P, c):
    C._breathe(P, c, .5); s = math.sin(2 * PI * c.f / 9.5); _p(P, abs=1., cro=(0, -4 + .8 * s, 0), hro=(6, -9 + 1.2 * s, 5), hL=(.17, .05, 1.04), hR=(.16, -.05, 1.07), eL=(-.5, .9, 0), eR=(-.5, -.9, 0), mL=.8, mR=.8, dL=(.35, -.9, -.2), dR=(.35, .9, -.2), nL=(-.9, -.3, .1), nR=(-.9, .3, .1), warm=1.); P["open"] = 2.5 + 1.8 * s; P["shl"] = V(0, 0, .005 + .005 * s)
def step_back(P, c): _p(P, abs=0., pel=(-.06, 0, -.045), cro=(-5, -4, 0), hro=(4, -4, 0), fL=(.22, .13, 0), fR=(-.20, -.14, 0), yR=-34., hL=(.20, .22, 1.00), hR=(.16, -.24, .95), fear=.6)
EXPR["grim"] = (-.10, -.25, .55, -2., 2., -.30, 0., 0., 0., 0.)
RUN = 3.1
def dash(P, c):                    # the run at 2 m/s, for the few steps inside the chamber
    global RUN; k = RUN; RUN = 2.0
    try: run(P, c)
    finally: RUN = k
def portrait(P, c):                # for the picture in AETHER's face: upright, shouting, one palm raised beside the face
    plead(P, c); _p(P, pel=(.10, 0, -.02), prot=(0, 3, 0), cro=(0, 4, 0), hro=(0, -6, 0)); _on_glass(P, "R", -.250, 1.480, .04, (-.3, .8, -.8)); P["fgL"] = 0.; P["cgL"] = 0.; P["hL"] = V(.10, .225, .80); P["shout"] = .75
C.WALKS.update(run=(22, RUN), step_out=(42, .75))
C.POSES.update({f.__name__: f for f in (dash, portrait, plead_low, lunge, impact, plead, sink, low_palm, hit_glass, shout, pound, press, palm_on_glass, run, sign, breathe, step_out, laugh, step_back)})


# ------------------------------------------------------------------ body
class VFig(C.HFig):
    """HFig without the arms, bare hands and tunic skirt of S.man (method: LF04 fight.py)."""
    def __init__(s, topo, dye, arms): s._arms, s._on = arms, []; super().__init__(1., topo, 2, dye)
    @property
    def hands(s): return s._on
    @hands.setter
    def hands(s, v): pass
    def loft(s, C_, X, Y, rx, ry, m, col=(1, 1, 1), slot=0, mat=0, caps=(True, True), arc=None, rip=None, shade=None, flat=False, pat=0):
        if s.fig and m == 11 and slot: s._on = s._arms; return
        if s.fig and col is S.SKIN and m in (8, 5, 9): return
        if not s.fig and m == 24 and slot: return
        if s.fig and m == 26 and len(C_) == 11:                          # the shirt stays inside the coat
            k = np.asarray(rx)[1] / .128; rx, ry, rip, shade = RX * k * .93, RY * k * .93, (np.array([.02, .02, .02, .02, .014, .008, .004, 0, 0, 0, 0]), 4, np.arange(11) * .8), None
        if s.fig and m == 18 and len(C_) == 5: rx, ry = np.asarray(rx) * .90, np.asarray(ry) * .92      # the belt stays under the coat
        super().loft(C_, X, Y, rx, ry, m, col, slot, mat, caps, arc, rip, shade, flat, pat)
    def ball(s, c, R, r, m=10, n=7, **kw):
        if s.fig and m == 11 and n == 7 and kw.get("slot"): s._on = s._arms; return
        super().ball(c, R, r, m, n, **kw)
    def grid(s, G, col=(1, 1, 1), slot=0, mat=0, closed=True, caps=(False, False), shade=None, flat=False, uv=None, pat=0):
        if s.fig and not closed and slot and len(G) == 8: return
        super().grid(G, col, slot, mat, closed, caps, shade, flat, uv, pat)


def _bone(F, a, b, ts, rs, side, m=22, **kw):
    P = np.array([a + (b - a) * t for t in ts]); d = unit(b - a); X = unit(side - d * (side @ d)); F.loft(P, X, np.cross(d, X), np.array(rs), np.array(rs), m, **kw)


def sleeve(F, nk, sh, el, wr, Rc, y, b):
    """Narrow coat sleeve: one skin from the shoulder to the wrist, with three real creases in the crook of the arm and drag lines above and below."""
    d1, d2 = unit(el - sh), unit(wr - el); side = np.cross(d1, d2); side = unit(side) if np.linalg.norm(side) > .05 else unit(np.cross(d1, Rc[:, 0]) + 1e-3); bend = math.acos(float(np.clip(d1 @ d2, -1, 1))) / PI
    kw = dict(col=COAT, mat=CLOTH); fw = Rc[:, 0]
    pts = np.array([nk, nk * .5 + sh * .5 + Rc @ V(-.002, 0, .010), sh + d1 * .010, sh + d1 * .075]); T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; X = fw - T * (T @ fw)[:, None]; X /= np.linalg.norm(X, axis=1)[:, None] + 1e-9
    F.loft(pts, X, np.cross(T, X), np.array((.066, .070, .066, .049)) * b, np.array((.018, .034, .048, .047)) * b, 26, caps=(False, False), **kw)
    F.ball(sh + d1 * .022 - Rc[:, 1] * y * .010, frame_z(d1, fw), V(.054, .053, .072) * b, 22, 13, **kw); F.ball(sh - Rc[:, 1] * y * .036 - Rc[:, 2] * .022, Rc, V(.060, .052, .070) * b, 22, 13, **kw)
    n, m = 64, 36; s = np.concatenate([np.linspace(.04, .74, 14), np.linspace(.76, 1.28, 36), np.linspace(1.32, 1.955, 14)]); at = lambda s: np.where(s[:, None] <= 1, sh + (el - sh) * s[:, None], el + (wr - el) * (s[:, None] - 1)); P = at(s); h = .13; u = np.clip((s - 1 + h) / (2 * h), 0, 1)[:, None]; q = at(np.array([1 - h, 1 + h])); in_ = (abs(s - 1) < h)[:, None]; P = np.where(in_, q[0] * (1 - u) ** 2 + 2 * u * (1 - u) * el + q[1] * u * u, P)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; X = np.tile(side, (n, 1)); Y = np.cross(T, X); Y /= np.linalg.norm(Y, axis=1)[:, None]; out = unit(d1 - d2 + 1e-4) if bend > .03 else Y[n // 2]; sg = np.sign(Y[n // 2] @ out) or 1.
    th = np.linspace(0, 2 * PI, m, endpoint=False); ct, stt = np.cos(th)[None], np.sin(th)[None]; o = stt * sg; inner, outer = np.clip(-o, 0, 1), np.clip(o, 0, 1); S_ = s[:, None]; r = np.interp(s, (.04, .2, .5, .84, 1., 1.2, 1.5, 1.8, 1.955), (.049, .050, .0475, .0445, .0450, .0435, .0400, .0365, .0360))[:, None] * b; bd = min(1., bend * 2.1); G_ = lambda c, w: np.exp(-((S_ - c) / w) ** 2)
    d = bd * (-.016 * G_(.985 - .02 * abs(ct), .020) - .011 * G_(.905 + .05 * abs(ct), .018) - .011 * G_(1.075 - .05 * abs(ct), .018) - .006 * G_(1.165 - .08 * abs(ct), .020) + .007 * (G_(.945, .018) + G_(1.03, .018) + G_(1.12, .018))) * inner ** .7 + bd * .0055 * G_(1.0, .09) * outer ** 2
    d = d + bd * .0022 * np.sin(4 * th[None] + S_ * 26 * sg) * G_(1., .30) + .0014 * np.sin(3 * th[None] - S_ * 17 + y) + .0016 * np.cos(5 * th[None] + 40 * S_) * G_(1.80, .12); R = r + d; G = P[:, None] + (X[:, None] * ct[..., None] + Y[:, None] * stt[..., None]) * R[..., None]
    F.grid(G, caps=(True, False), shade=1 - 14 * np.clip(-d, 0, .02), **kw); c = P[-1]; F.tube(np.concatenate([G[-1], G[-1][:1]]), .0017, 5, col=COAT * .95, mat=CLOTH)
    _bone(F, el, wr, (.955, .950, .82, .62), np.array((.0350, .0330, .032, .030)) * b, side, col=COAT * .45, mat=CLOTH, caps=(False, False))                     # inside of the cuff
    _bone(F, el, wr, (.70, .88, .975, .985, .975, .93), (.0290, .0290, .0288, .0278, .0262, .0255), side, col=SHIRT[0], mat=CLOTH, caps=(False, False))              # shirt cuff
SHIRT = [(.4, .45, .5)]


Z0 = np.array([-.09, 0, .06, .11, .18, .26, .34, .40, .435, .465, .50]); RX = np.array([.130, .130, .128, .126, .126, .130, .128, .112, .086, .061, .052]); RY = np.array([.168, .167, .165, .164, .166, .170, .170, .148, .106, .071, .056])
def coat(F, fr, P, legs, b, lag, t, length=.58):
    """Open lab coat, cut straight. Below the hips it hangs by gravity; a knee that comes forward goes through the opening and pushes only its own front edge aside. Returns a sampler for buttons, pockets and lapels."""
    O, Rp, W, Rc = fr["O"], fr["Rp"], fr["W"], fr["Rc"]; m = 81; th = np.linspace(0, 1, m); rows = []
    zs = np.array((.458, .435, .405, .365, .315, .26, .20, .14, .08, .02)); gz = np.interp(zs, (-.05, .02, .14, .26, .36, .44, .47), (.17, .15, .14, .24, .36, .52, .66))
    for z, g in zip(zs, gz):
        a = g + (2 * PI - 2 * g) * th; rx, ry = np.interp(z, Z0, RX), np.interp(z, Z0, RY); u = min(1, max(0, (z - .04) / .14)); X = unit(Rp[:, 0] * (1 - u) + Rc[:, 0] * u); T = Rp[:, 2] * (1 - u) + Rc[:, 2] * u; Y = unit(np.cross(T, X)); c = (O + Rp[:, 2] * z) * (1 - u) + (W + Rc[:, 2] * (z - .11)) * u
        wr_ = .0030 * np.cos(9 * a + z * 25) * (z < .34) + .0025 * np.cos(4 * a - z * 40) * (z < .30)
        rows.append(c + X * ((rx * b + .013 + wr_) * np.cos(a))[:, None] + Y * ((ry * b + .012 + wr_) * np.sin(a))[:, None])
    n = 13; d = np.linspace(.05, length, n); e = (d / length)[:, None]; dn = Rp.T @ V(0, 0, -1); side_y = []; legq = []
    for h, k_, a_ in legs: legq.append((np.concatenate([h + (k_ - h) * np.linspace(0, 1, 9)[:, None], k_ + (a_ - k_) * np.linspace(.1, 1, 9)[:, None]]) - O) @ Rp)
    hang0 = np.clip(dn[:2] * .9, -.9, .9) * d[:, None]; C_ = []
    for q in legq: w = np.exp(-((q[None, :, 2] + d[:, None]) / .06) ** 2) + 1e-7; C_.append((w[..., None] * q[None, :, :2]).sum(1) / w.sum(1)[:, None] - hang0 * .0)
    g0 = .16 + .20 * e[:, 0] ** 1.2; gap = []
    for c in C_:                                                                      # how far a leg stands out of the front line of the coat, smoothed down the length
        ex = np.clip((c[:, 0] - .150) / .12, 0, 1.1); ex = np.convolve(np.pad(ex, 2, mode="edge"), (.1, .2, .4, .2, .1), "valid"); ex = np.maximum.accumulate(ex) * np.clip((d - .02) / .16, 0, 1); gap.append(g0 + .80 * ex)
    gL, gR = gap; TH = gL[:, None] + (2 * PI - gL - gR)[:, None] * th; U = np.stack([np.cos(TH), np.sin(TH)], -1)
    base = ((U * np.array([.132, .170])) ** 2).sum(-1) ** .5 * b + .013 + d[:, None] * .055; R = [base]
    for c in C_:
        c = c.copy(); c[:, 0] = np.minimum(c[:, 0], .165); ln = np.linalg.norm(c, axis=1)[:, None] + 1e-6; R.append(ln * np.clip((U * c[:, None]).sum(-1) / ln, 0, 1) ** 1.7 + .108)
    kk = 34.; R = np.log(sum(np.exp(kk * r) for r in R)) / kk - .012; fold = .6 * np.cos(7 * TH + .9 + .5 * P["sway"] * e) + .5 * np.cos(4 * TH + 2.1 - .4 * P["sway"] * e); R = R + fold * (.0015 + .012 * e ** 1.3)
    hang = hang0 * .55 + np.stack([0 * d, P["sway"] * .012 * e[:, 0]], 1) + np.outer(e[:, 0] ** 1.5, lag[:2]); Z = -d[:, None] + abs(lag[0]) * .20 * e ** 2 + .003 * np.cos(9 * TH) * e
    G = np.concatenate([U * R[..., None] + hang[:, None], Z[..., None] + .02], -1); G = O + G @ Rp.T
    G = np.concatenate([np.array(rows), G]); M = C._cr(len(G), 3); G = np.einsum("ij,jkl->ikl", M, G); G[..., 2] = np.maximum(G[..., 2], .02)
    N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9; mid = G.mean(1, keepdims=True); N = N * np.sign(((G - mid) * N).sum(2).mean() + 1e-9)
    F.grid(G[::-1], COAT, mat=CLOTH, closed=False); F.grid(G - N * .0055, COAT * .55, mat=CLOTH, closed=False)
    for j in (0, -1): F.tube(G[:, j] - N[:, j] * .0028, .0042, 6, col=COAT * .96, mat=CLOTH)
    F.tube(G[-1] - N[-1] * .0028, .0042, 6, col=COAT * .96, mat=CLOTH)
    def at(i, j, off=0.):                                # i = row 0..len-1, j = column 0..80, both may be arrays
        i, j = np.broadcast_arrays(np.asarray(i, float), np.asarray(j, float)); a = np.clip(i.astype(int), 0, len(G) - 2); c_ = np.clip(j.astype(int), 0, m - 2); u, v = (i - a)[..., None], (j - c_)[..., None]; L = lambda A: (A[a, c_] * (1 - u) + A[a + 1, c_] * u) * (1 - v) + (A[a, c_ + 1] * (1 - u) + A[a + 1, c_ + 1] * u) * v
        return L(G) + L(N) * np.asarray(off)[..., None] if np.ndim(off) else L(G) + L(N) * off
    return at, len(G)


def details(F, at, n, fr):
    """Lapels, collar, patch pockets with their stitched edge, buttons, a plain badge."""
    kw = dict(mat=CLOTH, closed=False); hem = lambda Q, r=.0024: F.tube(Q, r, 5, col=COAT * .93, mat=CLOTH)
    for side in (0, 1):
        J = (lambda j: j) if not side else (lambda j: 80 - j); i = np.linspace(2.5, 20.5, 17); u = (i - 2.5) / 18; w = 10.5 * np.clip(np.sin(PI * np.clip(.30 + .70 * u, 0, 1)), 0, 1) ** .8 * (1 - .15 * u); w = np.where(u < .13, w * (.50 + 2.2 * u), w); v = np.linspace(0, 1, 8)
        L = np.array([at(np.full(8, a), J(q * v), .003 + .011 * np.sin(PI * np.clip(v * .92 + .04, 0, 1)) ** .6) for a, q in zip(i, w)]); L = L if side else L[:, ::-1]; F.grid(L, COAT * 1.02, **kw); e_ = 0 if not side else -1; hem(L[:, e_]); hem(L[:, -1 - e_])
        i0, i1, j0, j1 = 38., 50., 11., 24.; I, K = np.meshgrid(np.linspace(i0, i1, 10), np.linspace(j0, j1, 10), indexing="ij"); Q = at(I, J(K), .006); Q = Q if side else Q[:, ::-1]; F.grid(Q, COAT * .99, **kw)
        for a, b_ in (((i0, j0), (i1, j0)), ((i1, j0), (i1, j1)), ((i1, j1), (i0, j1)), ((i0, j1), (i0, j0))): t = np.linspace(0, 1, 12); hem(at(a[0] + (b_[0] - a[0]) * t, J(a[1] + (b_[1] - a[1]) * t), .0045), .0034 if a[0] == b_[0] == i0 else .0024)
    I, K = np.meshgrid(np.linspace(11.5, 17.5, 7), np.linspace(12.5, 20, 7), indexing="ij"); F.grid(at(I, K, .0055)[:, ::-1], COAT * .99, **kw); t = np.linspace(0, 1, 9)
    for a, b_ in (((11.5, 12.5), (17.5, 12.5)), ((17.5, 12.5), (17.5, 20)), ((17.5, 20), (11.5, 20)), ((11.5, 20), (11.5, 12.5))): hem(at(a[0] + (b_[0] - a[0]) * t, a[1] + (b_[1] - a[1]) * t, .004))
    I, K = np.meshgrid(np.linspace(12.3, 16.6, 5), np.linspace(14., 18.6, 5), indexing="ij"); B = at(I, K, .0125)[:, ::-1]; F.grid(B, (.46, .45, .42), mat=FRAME, closed=False); F.grid(at(I[:2], K[:2], .0150)[:, ::-1], (.05, .06, .062), mat=FRAME, closed=False)
    for i in (22.5, 28., 34., 40.): p = at(i, 1.8, .004); q = at(i, 1.8, .012); F.ball(p, frame_z(unit(q - p), fr["Rc"][:, 2]), (.0078, .0078, .0036), 14, 6, col=(.36, .35, .33), mat=FRAME)
    j = np.linspace(0, 80, 61); lift = lambda q: 1 - .55 * np.exp(-(np.minimum(j, 80 - j) / 5.) ** 2) * q; up = fr["Rc"][:, 2]; row = lambda i_, off, h: at(np.full(61, i_), j, off) + up * np.asarray(h)[:, None]
    Q = np.array([row(1.2, .000, .0 * j), row(.4, -.004, .020 * lift(1)), row(.4, .001, .034 * lift(1)), row(.6, .010, .036 * lift(1)), row(1.6, .017, .026 * lift(1)), row(3.2, .016, .012 * lift(1)), row(4.6, .013, .000 * j)]); Q = np.einsum("ij,jkl->ikl", C._cr(7, 3), Q); F.grid(Q, COAT * 1.02, **kw); hem(Q[-1], .003); hem(Q[:, 0]); hem(Q[:, -1])


def neckwear(F, fr, b, who, shirt):
    """Shirt collar and tie (tech_a: open collar)."""
    W, Rc = fr["W"], fr["Rc"]; a = np.linspace(0, 1, 61); gp = .10 if who in TIES else .30; A = gp + (2 * PI - 2 * gp) * a; near = np.minimum(A, 2 * PI - A); pt = np.exp(-(near / .42) ** 2); put = lambda Q: W + Q @ Rc.T; col = np.array(shirt)
    row = lambda r, z, dz=0., dx=0.: np.stack([-.004 + .010 * (z - .28) / .08 + (r + dx * pt) * np.cos(A), (r + .001) * np.sin(A), z + dz * pt - .010 * (np.cos(A) > 0) * np.cos(A)], 1); G = np.stack([put(q) for q in (row(.0700, .300), row(.0672, .335), row(.0668, .356), row(.0690, .361), row(.0725, .352), row(.0775, .333, -.012, .003), row(.0800, .322, -.030, .006))]); G = np.einsum("ij,jkl->ikl", C._cr(7, 3), G); F.grid(G, col, mat=CLOTH, closed=False); F.tube(G[-1], .0011, 5, col=col * .93, mat=CLOTH)
    if who not in TIES: return
    z = np.array((.334, .326, .312, .303, .296, .24, .17, .10, .03, -.03, -.055)); w = np.array((.0125, .0150, .0125, .0095, .0095, .0165, .0215, .0260, .0300, .0320, .0040)); O, Rp = fr["O"], fr["Rp"]; zc = z + .11; u = np.clip((zc - .04) / .14, 0, 1)[:, None]; X = Rp[:, 0] * (1 - u) + Rc[:, 0] * u; X /= np.linalg.norm(X, axis=1)[:, None]; c = (O + np.outer(zc, Rp[:, 2])) * (1 - u) + (W + np.outer(z, Rc[:, 2])) * u; x = np.interp(zc, Z0, RX) * b * .93 + np.array((0, 0, 0, 0, 0, .010, .014, .014, .012, .011, .010)); x[:5] = (.0745, .0790, .0850, .0850, .0835); x = np.where(zc < .43, np.maximum(x, np.interp(zc, Z0, RX) * b * .93 + .015), x); c = c + X * x[:, None]; Y = np.tile(Rc[:, 1], (len(z), 1)); th = np.array((.006, .009, .008, .005, .0035, .003, .003, .003, .003, .003, .001)); F.loft(c, Y, np.cross(np.gradient(c, axis=0) / np.linalg.norm(np.gradient(c, axis=0), axis=1)[:, None], Y), w, th, 16, col=TIES[who], mat=CLOTH, caps=(True, True))
def glasses(F, fr, hd):
    p = hd.p; s = p["scale"]; H, Rh = fr["H"], fr["Rh"]; put = lambda Q: H + (np.asarray(Q) * s) @ Rh.T; a = np.linspace(0, 2 * PI, 41); kw = dict(col=(.030, .029, .028), mat=FRAME); fx = lambda y, z: np.maximum(.1005 - 4.2 * np.clip(np.abs(y) - .018, 0, 1) ** 2 - .05 * np.clip(np.abs(y) - .018, 0, 1), C.front(np.abs(y), z, hd.q_) + .0035)
    for y in (1, -1):
        c, sn = np.cos(a), np.sin(a); Y = y * .0335 + .0235 * np.sign(c) * abs(c) ** .72; Z = .0045 + .0180 * np.sign(sn) * abs(sn) ** .78 - .0010 * c * y; X = np.full(41, 0.) + (.1005 - .16 * np.clip(np.abs(Y) - .012, 0, 1)); X = np.maximum(X, .0885); F.tube(put(np.stack([X, Y, Z], 1)), .00095, 8, **kw); c0 = np.array([X.mean() + .0004, y * .0335, .0045]); ring = np.stack([X, Y, Z], 1); F.grid(put(np.stack([c0 + (ring - c0) * q for q in (.02, .35, .7, .98)])), (1, 1, 1), mat=LENS, closed=False)
        F.tube(put([(.0925, y * .0572, .0125), (.088, y * .0655, .0135), (.074, y * .0725, .0135), (.040, y * .0800, .0145), (.006, y * .0850, .0165), (-.010, y * .0855, .0140), (-.021, y * .0830, .0020), (-.025, y * .0810, -.0120)]), .00105, 7, **kw)
    F.tube(put([(.0985, .0105, .0085), (.1050, .0055, .0120), (.1072, 0, .0130), (.1050, -.0055, .0120), (.0985, -.0105, .0085)]), .0010, 7, **kw)


# ------------------------------------------------------------------ materials
def materials():
    if "vance_coat" in bpy.data.materials: return C.hero_materials()[:3] + [bpy.data.materials[k] for k in ("vance_skin", "cast_eye", "cast_hair", "vance_coat", "vance_frame", "vance_lens")]
    M = C.hero_materials(); sk = M[3].copy(); sk.name = "vance_skin"; b = next(n for n in sk.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Subsurface Weight"].default_value = .14; b.inputs["Subsurface Scale"].default_value = .010; b.inputs["Coat Weight"].default_value = .07; b.inputs["Coat Roughness"].default_value = .38; M[3] = sk
    at = lambda n: n("ShaderNodeAttribute", props=dict(attribute_name="paint")).outputs["Color"]
    k, n = kit._start("vance_coat"); uv = n("ShaderNodeUVMap").outputs[0]; r = n("ShaderNodeAttribute", props=dict(attribute_name="rest")).outputs["Vector"]; nz = n("ShaderNodeTexNoise", Vector=r, Scale=13., Detail=5.).outputs[0]; cr = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=r, Scale=(1., 1., .35)).outputs[0], Scale=22., Detail=3., Distortion=1.2).outputs[0]; wv = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=uv, Scale=(700., 700., 1.)).outputs[0], Scale=1., Detail=1.).outputs[0]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=n.mix(1., at(n), n.mix(n.ramp(nz, .3, .72), (.90, .90, .89, 1), (1.06, 1.06, 1.06, 1)), "MULTIPLY"), Roughness=.80, Sheen_Weight=.12, Specular_IOR_Level=.25, Normal=n("ShaderNodeBump", Strength=.35, Distance=.004, Height=n.math("ADD", n.math("MULTIPLY", wv, .08), n.math("ADD", n.math("MULTIPLY", nz, .8), n.math("MULTIPLY", cr, .7)))).outputs[0]).outputs[0])
    g, n = kit._start("vance_frame"); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=at(n), Roughness=.28, Metallic=.25, Coat_Weight=.4, Coat_Roughness=.1).outputs[0])
    l, n = kit._start("vance_lens"); l.surface_render_method = "BLENDED"; gl = n("ShaderNodeBsdfGlossy", Roughness=.06); gl.inputs[0].default_value = (1, 1, 1, 1); f = n("ShaderNodeFresnel", IOR=1.45).outputs[0]; u = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeAttribute", props=dict(attribute_name="rest")).outputs["Vector"]); st = n.ramp(n.math("PINGPONG", n.math("ADD", u.outputs[1], n.math("MULTIPLY", u.outputs[2], .7)), .05), .040, .048)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeMixShader", i0=n.math("MULTIPLY", f, .7), i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=gl.outputs[0]).outputs[0], i1=n("ShaderNodeEmission", Color=(1., .93, .84, 1), Strength=n.math("MULTIPLY", st, .012)).outputs[0]).outputs[0]); return M + [k, g, l]


# ------------------------------------------------------------------ the figure
DOOR = ((0, -1.975, 0), (0, -1, 0))
class Vance(C.Hero):
    def __init__(s, coll, who, loc, heading, acts, head, eyes, brow, talk, blinks, seed, hands, move, look, glass, glasses, pen, face=None):
        import random; s.facek = face or []
        s.spec = C.HEROES[(who, None)]; s.who, s.loc, s.heading, s.acts, s.headk, s.eyesk, s.browk, s.talkk, s.hands, s.move, s.paper, s.fine, s.seed = who, V(*loc) if len(loc) > 2 else V(*loc, 0.), heading, acts, head, eyes, brow, talk, hands or {}, move, None, True, seed
        s.lookk, s.glassp, s.spex, s.pen, s.con = look or [], (V(*glass[0]), unit(V(*glass[1]))), glasses, pen, {"L": [], "R": []}
        r = random.Random(seed * 77 + 5); s.bl = blinks; s.hold = None
        if blinks is None:
            t = r.randint(18, 60); s.bl = []
            while t < 4000: s.bl.append(t); t += r.randint(70, 150)
        s.jit = [(r.uniform(-1.6, 1.6), r.uniform(-.8, .8)) for _ in range(200)]; s.ob = None; F = s._fig(1, True); s.ob, s.nv = _object(who, coll, F); C._live.append(s); s.update(bpy.context.scene.frame_current)

    # ---- controls
    def hand(s, frame, sd, point, palm=(0, 0, -1), fingers=(0, 1, 0), grip="flat", ease=10):
        s.con[sd].append((frame, None if point is None else (V(*point), unit(V(*palm)), unit(V(*fingers)), GRIP[grip]), ease)); s.con[sd].sort(key=lambda k: k[0]); s.update(bpy.context.scene.frame_current); return s
    def _axes(s, f): p, h = s.root(f); a = math.radians(h); return p, np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.]])
    def root(s, f):
        p, h = super().root(f); return p, h
    def _lag(s, f):
        """How far the hem trails: speed over the last frames, in the body's own axes."""
        p, R = s._axes(f); q = [s.root(f - i)[0] for i in (0, 3, 6, 9)]; v = sum((a - b) * w for a, b, w in zip(q, q[1:], (.5, .3, .2))) * 10; v = R.T @ v; n = np.linalg.norm(v[:2]); return -v * (.075 / (1 + .12 * n))

    def pose(s, f):
        P = super().pose(f); w = 0.
        wg = {k: P.get(k, 0.) for k in EXPR}
        for a, name, *e in s.facek:                              # (frame, {"fear": 1.} or "fear" or None[, ease]): takes over from the pose
            t_ = ss((f - a) / (e[0] if e else 8)) if a > 1 else 1.; q = {} if name is None else {name: 1.} if isinstance(name, str) else name; wg = {k: wg[k] * (1 - t_) + q.get(k, 0.) * t_ for k in EXPR}
        ch = sum(np.array(EXPR[k]) * v for k, v in wg.items()); P["ch"] = ch; P["jaw"] = max(0., P["jaw"] * (1 + .9 * wg["shout"]) + (ch[9] + P.get("open", 0.)) * (1 + .18 * P.get("pant", 0.)) * (.55 if P["jaw"] > .5 else 1.)); P["brow"] = P["brow"] * .5
        if s.lookk:
            p, R = s._axes(f); k = s.spec["k"]; eye = p + R @ (P["pel"] * k) + V(0, 0, 1.60 * k); yaw = pit = w = 0.
            for i, (a, q, *e) in enumerate(s.lookk):
                t = ss((f - a) / (e[0] if e else 14)) if i else 1.
                if q is None: w = w * (1 - t); continue
                d = R.T @ (V(*q) - eye); y_, p_ = math.degrees(math.atan2(d[1], d[0])), -math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))); yaw, pit = (y_, p_) if w < 1e-6 else (yaw * (1 - t) + y_ * t, pit * (1 - t) + p_ * t); w = w * (1 - t) + t
            by, bp = P["prot"][0] + P["cro"][0], P["prot"][1] + P["cro"][1]; ty, tp = np.clip(yaw - by, -95, 95), np.clip(pit - bp, -45, 45); hy, hp = np.clip(ty * .82, -68, 68), tp * .80; P["hro"] = P["hro"] * (1 - .8 * w) + V(hy, hp, 0) * w; e0 = P["eyes"]; P["eyes"] = tuple(np.clip((e0[0] * (1 - w * .5) + (ty - hy) * w, e0[1] * (1 - w * .5) + (tp - hp) * w), (-32, -20), (32, 20)))
        return P

    def _solve(s, f):
        P = s.pose(f); k = s.spec["k"]; p, R = s._axes(f); b = s.spec["K"]["bulk"]; Rp = rot(*P["prot"]); Rc = Rp @ rot(*P["cro"]); O = P["pel"] + V(0, 0, S.REST); W = O + Rp @ V(0, 0, .11); ab = P["abs"]; rest = V(0, 0, S.REST + .11); J = {}; s.miss = {}
        shl = P.get("shl", V(0, 0, 0))
        for sd, y in (("L", 1), ("R", -1)):
            q = P["h" + sd]; hp = q * ab + (W + Rc @ (q - rest)) * (1 - ab); sh = W + Rc @ (V(0, .166 * y * b, .268) + shl); r = float(np.clip((hp[2] - sh[2] + .05) / .5, 0, 1)); fw = float(np.clip((Rc.T @ (hp - sh))[0] / .5, -.5, 1)); sh = sh + Rc @ V(.030 * fw, -.018 * y * r, .035 * r); pole = P["e" + sd] * ab + (Rc @ P["e" + sd]) * (1 - ab)
            wt = max(P.get("wt" + sd, 0.), P.get("cg" + sd, 0.), P.get("fg" + sd, 0.)); el = ik(sh, hp, UL, S.FA, pole); w0 = hp - unit(hp - el) * .05; w1 = hp.copy(); cg = P.get("cg" + sd, 0.)
            D, N = (P["d" + sd], P["n" + sd]) if ab > .5 else (Rc @ P["d" + sd], Rc @ P["n" + sd])
            if cg > 1e-4:                                 # onto the glass plane, looking along its normal
                g0, gn = s.glassp; o = R.T @ (g0 - p) / k; n_ = R.T @ gn; x = (o @ n_ - n_[1] * hp[1] - n_[2] * hp[2]) / max(.2, n_[0]) - .0205; w1[0] = hp[0] * (1 - cg) + x * cg; N = unit(N * (1 - cg) + n_ * cg)
            if (fg := P.get("fg" + sd, 0.)) > 1e-4:       # the side of the fist on the glass
                g0, gn = s.glassp; o = R.T @ (g0 - p) / k; n_ = R.T @ gn; x = (o @ n_ - n_[1] * hp[1] - n_[2] * hp[2]) / max(.2, n_[0]) - .047; w1[0] = w1[0] * (1 - fg) + x * fg
            w = w0 * (1 - wt) + w1 * wt; m = P["m" + sd]; g = P["g" + sd]
            for a, c, e in s.con[sd]:
                t = ss((f - a) / max(1, e))
                if t <= 0: continue
                if c is None:                              # let go: back to the pose
                    w, D, N, m, g = [u * (1 - t) + v * t for u, v in zip((w, D, N, m, g), base)] if (base := (w0 * (1 - wt) + w1 * wt, D, N, P["m" + sd], P["g" + sd])) else 0; continue
                pt, n_, d_, gr = c; n_, d_ = R.T @ n_, R.T @ d_; d_ = unit(d_ - n_ * (d_ @ n_)); q = R.T @ (pt - p) / k - d_ * .060 - n_ * .0205; w = w * (1 - t) + q * t + V(0, 0, .05 * math.sin(PI * t)) * (n_[2] < -.5 and e >= 6); D = unit(D * (1 - t) + d_ * t); N = unit(N * (1 - t) + n_ * t); m = m * (1 - t) + t; g = g * (1 - t) + gr * t
            d = w - sh; L = float(np.linalg.norm(d)); lim = (UL + FW) * .992
            if L > lim: s.miss[sd] = (L - lim) * k; w = sh + d / L * lim
            el = ik(sh, w, UL, FW, pole); fd = unit(w - el); J[sd] = (sh, el, w, fd); P["d" + sd], P["n" + sd] = (D, N) if ab > .5 else (Rc.T @ D, Rc.T @ N); P["m" + sd], P["g" + sd] = m, g
        s.P = P; return P, J, Rc, W, b

    def _fig(s, f, topo=False):
        P, J, Rc, W, b = s._solve(f); F = VFig(topo, s.spec["dye"], [(J[sd][2] + J[sd][3] * .05, J[sd][3]) for sd in "LR"]); hd = C.head(s.spec, True); V0 = hd.V; ch = P["ch"]; hd.V = express(hd, ch, P["jaw"]); LID[:] = [ch[3], ch[4]]; OWN[0] = True; SHIRT[0] = np.array(s.spec["dye"][0]) * 1.12
        try: fr = C.person(F, s.spec, P, "idle", 0, f / 30, True)
        finally: hd.V = V0; LID[:] = [0., 0.]; OWN[0] = False
        F.fig = False; F.mute = False; O, Rp = fr["O"], fr["Rp"]; b *= 1 + .010 * P.get("pant", 0.); legs = []
        for sd, y in (("L", 1), ("R", -1)):
            Rf = rot(P["y" + sd], P["p" + sd]); an = P["f" + sd] + Rf @ V(-.13, 0, .08); hip = O + Rp @ V(0, .092 * y, -.03); po = Rp @ V(1, .18 * y, 0) + .35 * rot(P["y" + sd])[:, 0]; kn = ik(hip, an, S.LG, S.LG, po); legs.append((hip, kn, an)); dn = unit(an - kn); side = unit(np.cross(dn, po))
            S.limb(F, hip, kn, an, .55, 1.93, 14, [(.55, .076), (.8, .072), (1, .071), (1.25, .073), (1.6, .070), (1.93, .068)], 20, unit(np.cross(po, an - hip) * -1), slot=2, rip=(np.linspace(.015, .05, 14), 3, np.linspace(0, 9, 14) + y), caps=(False, False))        # straight trousers over the shoe
            sh, el, w, fd = J[sd]; sleeve(F, W + Rc @ V(-.004, .056 * y, .335), sh, el, w, Rc, y, b)
        neckwear(F, fr, b, s.who, SHIRT[0]); mouth(F, fr, hd, P["jaw"])
        at, n = coat(F, fr, P, legs, b, s._lag(f), f / 30); details(F, at, n, fr)
        if s.spex: glasses(F, fr, C.head(s.spec, True))
        if s.pen:
            w, D, N = fr["hand"]["R"]; D = unit(D); N = unit(N - D * (N @ D)); T = np.cross(D, N); tip = w + D * .118 + N * .082 + T * .004; ax = unit(w + D * .070 - N * .012 + T * .030 - tip); s.tip = tip; F.loft([tip + ax * u for u in (0, .012, .016, .06, .138, .142)], T, np.cross(ax, T), (.0006, .0032, .0042, .0046, .0044, .002), (.0006, .0032, .0042, .0046, .0044, .002), 12, col=(.02, .02, .021), mat=FRAME)
        s.fr = fr; return F

    def palm_at(s, sd, f): s._fig(f); w, D, N = s.fr["hand"][sd]; return s._world(w + unit(D) * .060 + unit(N) * .0205, f)
    def pen_tip(s, f): s._fig(f); return s._world(s.tip, f)


def _object(name, coll, F):
    ob, n = C._object(name, coll, F); me = ob.data; me.materials.clear()
    for m in materials(): me.materials.append(m)
    me.polygons.foreach_set("material_index", F.mat); v = np.concatenate(F.v).astype(np.float32); me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.ravel()); return ob, n


def vance(coll, loc=(0, -1.45, 0), heading=270, acts=((1, "stand"),), head=((1, 0, 0),), eyes=((1, 0, 0),), brow=((1, 0.),), talk=None, blinks=None, seed=1, hands=None, move=None, look=None, glass=DOOR, who="vance", glasses=None, pen=False, face=None):
    """See the module docstring."""
    return Vance(coll, who, loc, heading, list(acts), list(head), list(eyes), list(brow), talk, blinks, seed, hands, move, look, glass, who != "tech_a" if glasses is None else glasses, pen, face)


# ------------------------------------------------------------------ test pictures: run_blender.py blender/build_vance.py <view> ...
def _room(c, glass=False):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .053, .055, 1); k = kit.Mesh(); k.box(-8, 8, -8, 8, -.1, 0); k.box(-8, 8, 2.2, 2.4, 0, 6); k.obj("room", [kit.mat_plain("room", (.09, .095, .10), .7)], c)
    C.lamp(c, (-1.8, -4.2, 3.0), (0, -1.4, 1.3), 170, 1.1, (1., .93, .84)); C.lamp(c, (2.4, .4, 2.6), (0, -1.4, 1.3), 150, .8, (.85, .95, 1.), False); C.lamp(c, (1.8, -4, 1.2), (0, -1.4, 1.2), 26, 1.4, (1., .95, .9), False)
VIEWS = dict(  # acts, frame, camera, target, lens, size
    body=(dict(acts=[(1, "stand")]), 20, (1.3, -5.6, 1.35), (0, -1.45, .92), 50, (700, 960)), back=(dict(acts=[(1, "stand")], heading=120), 20, (1.3, -5.6, 1.35), (0, -1.45, .92), 50, (700, 960)),
    face=(dict(acts=[(1, "still")], head=[(1, -14, 0)]), 20, (.35, -3.35, 1.66), (0, -1.45, 1.60), 85, (960, 960)), side=(dict(acts=[(1, "still")], heading=0), 20, (.0, -3.35, 1.66), (0, -1.45, 1.60), 85, (960, 960)),
    hit=(dict(acts=[(1, "hit_glass")]), 20, (.9, -4.6, 1.45), (0, -1.7, 1.15), 50, (960, 960)), hitside=(dict(acts=[(1, "hit_glass")]), 20, (4.0, -2.0, 1.3), (0, -1.6, .95), 50, (960, 960)), hands=(dict(acts=[(1, "hit_glass")]), 20, (.25, -3.3, 1.55), (0, -1.98, 1.50), 60, (960, 960)),
    palm=(dict(acts=[(1, "palm_on_glass")]), 20, (.9, -4.2, 1.5), (0, -1.7, 1.25), 60, (960, 960)), run=(dict(acts=[(1, "run")], move=[(1, 0, -1.45, 0, 0), (99, 0, -1.45, 0, 0)]), 7, (.6, -5.6, 1.2), (0, -1.45, .95), 50, (960, 960)), run2=(dict(acts=[(1, "run")], heading=300, move=[(1, 0, -1.45, 0, 300), (99, 0, -1.45, 0, 300)]), 13, (.6, -5.6, 1.2), (0, -1.45, .95), 50, (960, 960)),
    sign=(dict(acts=[(1, "sign")], heading=300, pen=True), 20, (1.5, -4.6, 1.5), (0.1, -1.6, 1.1), 50, (960, 960)), breathe=(dict(acts=[(1, "breathe")], heading=300), 16, (.6, -5.2, 1.3), (0, -1.45, .95), 50, (960, 960)), out=(dict(acts=[(1, "step_out")], move=[(1, 0, -1.45, 0, 300), (99, 0, -1.45, 0, 300)]), 12, (.6, -5.6, 1.3), (0, -1.45, .95), 50, (960, 960)),
    laugh=(dict(acts=[(1, "laugh")], heading=290), 20, (.6, -4.2, 1.5), (0, -1.45, 1.35), 60, (960, 960)), shout=(dict(acts=[(1, "shout")]), 20, (.45, -3.6, 1.55), (0, -1.8, 1.42), 60, (960, 960)),
    **{"x_" + e: (dict(acts=[(1, "still")], head=[(1, -12, 0)], face=[(1, e)], eyes=[(1, 6, 0)]), 20, (.12, -3.25, 1.66), (0, -1.45, 1.615), 85, (720, 720)) for e in ("fear", "shout", "relief", "warm")}, techs=(None, 20, (.3, -5.8, 1.4), (0, -1.45, .95), 50, (1200, 960)))
def _views(names):
    for nm in names:
        kw, f, cam, tgt, lens, (w, h) = VIEWS[nm]; kit.reset(); c = kit.collection("v"); _room(c)
        if kw is None: vance(c, (-.55, -1.45, 0), 285, [(1, "stand")], who="tech_a", seed=2); vance(c, (.55, -1.45, 0), 255, [(1, "step_back")], who="tech_b", seed=3)
        else: v = vance(c, **{**dict(look=None), **kw})
        bpy.context.scene.frame_set(f); cm = kit.camera(cam, tgt, lens); cm.data.clip_start = .05; kit.render(f"keys/vance_{nm}", w, h, 16, .35)
        if kw: print("miss", v.miss, "palm R", v.palm_at("R", f).round(3) if "L" in v.fr["hand"] else "", "eye", v.eye_at(f).round(3), "verts", v.nv)
if __name__ == "__main__": _views(sys.argv[sys.argv.index("--") + 1:] or list(VIEWS))
