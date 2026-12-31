"""LF04 cast: hero people with real heads and hands (good at 1.5-4 m) and light villagers, boyars, envoys, prisoners, spy, Radu.

    import build_cast as C                     # after shotlib / build_soldiers; it adds kinds and clips to S (build_soldiers)

NEAR (1.5-6 m), one object each, evaluated on every frame (no pose jumps, breath, blinks and eye darts are automatic):
    h = C.hero(coll, "vlad", (x, y, z), heading, acts=[(1, "sit"), (90, "sit_table", 24)],   # (frame, pose[, blend frames])
               head=[(1, 0, 0), (120, 25, -4)],      # (frame, yaw left+, pitch down+[, roll]) added to the pose, eased
               eyes=[(1, 0, 0), (60, 18, 0)],        # (frame the dart starts, yaw, pitch), relative to the head
               brow=[(1, -.3)], talk=[(f0, f1)], blinks=None, outfit=None, seed=0, hands=None, lod=0)
    h.head_at(f), h.eye_at(f), h.hand_at("L"|"R", f) -> world positions, for cameras and props;   h.ob = the object
    who:    vlad (outfit "court" | "cloak" | "cloak_cap"), janissary, old_villager, prisoner, mahmud, guard (young janissary), azap, envoy, veteran (old soldier)
    poses:  stand wait still sit sit_table sit_ground talk listen bow kneel kneel_well startled look_up look_past show_paper
            hand_out ride walk lead bound_stand bound_walk turn_back.  walk, lead, hurry and bound_walk travel by themselves (WALKS: frames per cycle, m/s); boys and girls use kid_walk.
    hands = {"R": "pinch"} overrides the fingers: relax flat fist grip pinch point clasp
MIDDLE DISTANCE (5 m and more), instanced, any number (S.spawn / S.crowd as usual):
    S.spawn(coll, "villager", "wait", (x, y, 0), heading, phase, variant)     every kind takes every clip in CLIPS
    villager  0 man, 1 woman, 2 the OLD MAN (same cap, coat and beard as hero old_villager), 3 young man, 4 old woman, 5 boy, 6 girl, 7 man in sheepskin
    boyar 0-2, envoy 0-1 (Ottoman), spy 0 (hood, face in shadow), radu 0, princeling 0 (Vlad, 1.35 m) 1 (Radu, c. 1.05 m): their shape is set by build_court, import it first;, prisoner 0-2, vlad_far 0 cloak, 1 court
    Soldiers (janissary, azap, gunner, torchbearer ...) can use the calm clips too: C.CALM.
    C.radu_back(coll, loc, heading, clip="still", phase=0)     green-blue robe, white turban. ONLY from behind (heading away from the camera).
    C.hand_in_hand(coll, loc, heading, clip="lead"|"stand_pair", big=("princeling", 0), small=("princeling", 1))    hands stay joined
    C.timeline("s31_scare", F, [(0, "wait"), (40, "startled", 10)])           registers a one-shot clip of F frames for S.spawn / S.crowd
PROPS   hero(..., paper=(a, b))   a sheet that he unrolls from frame a to b;  C.wall_shadow(...) soft figure shadows on a wall, fades by keyframe
        C.hands_close(coll, loc, heading, take=(10, 34))   a big hand takes a small one, close shot (s07); heading = towards the camera
SIZES   metres; a standing man is 1.70 m, eyes c. 1.57 m; vlad 1.66 m and broad. Seat 0.46 m high, table top 0.74 m. heading: degrees from +X, counter-clockwise.
COST    hero 100-250k vertices (Vlad's hair is the most), 0.1-0.2 s of Python per frame each: at most 3-4 heroes in a shot. Villagers 5-9k vertices.
SOURCES Vlad's face: Modrussa, D67 (stocky, large hooked nose, thin reddish face, wide green eyes, black brows, moustache, shaven, bull neck, dark curls to the shoulder).
        Clothes INFERRED (research/visuals.md 1.2, 1.3): not the Ambras portrait. All other faces are invented and stand for nobody known.
"""
import hashlib, math, os, pickle, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import kit
import build_soldiers as S

V, PI, ss, rot, unit = S.V, math.pi, S.ss, S.rot, S.unit
def sm(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ the head: a smooth-blended solid, traced from its middle
# Head space: x forward, y left, z up, origin in the middle of the skull. Crown z .118, chin z -.115, eyes z .008.
def _cap(P, a, b, ra, rb):
    a, b = np.array(a, np.float32), np.array(b, np.float32); d = b - a; t = np.clip(((P - a) @ d) / max(1e-9, float(d @ d)), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)


def _ell(P, c, r):
    p = P - np.array(c, np.float32); r = np.array(r, np.float32); k0 = np.linalg.norm(p / r, axis=1); return k0 * (k0 - 1) / (np.linalg.norm(p / r / r, axis=1) + 1e-6)


def sdf(P, prims):
    P = P.astype(np.float32).copy(); P[:, 1] = np.abs(P[:, 1]); d = None
    for op, *a, k in prims:
        e = _ell(P, *a) if len(a) == 2 else _cap(P, *a)
        if d is None: d = e; continue
        if op == "-": h = np.clip(.5 - .5 * (d + e) / k, 0, 1); d = d * (1 - h) - e * h + k * h * (1 - h)
        else: h = np.clip(.5 + .5 * (d - e) / k, 0, 1); d = d * (1 - h) + e * h - k * h * (1 - h)
    return d


def trace(O, D, prims, t0=.22, n=26, k=.92):
    t = np.full(len(O), t0, np.float32)
    for _ in range(n): t = np.clip(t - sdf(O + D * t[:, None], prims) * k, .02, t0)
    return t


def front(y, z, prims):
    """x of the face at (y, z)."""
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); O = np.stack([0 * y.ravel(), y.ravel(), z.ravel()], 1); return trace(O, np.tile([[1., 0, 0]], (len(O), 1)), prims, .16).reshape(y.shape)


def normal(P, prims, e=.0015):
    n = len(P); Q = sdf(np.concatenate([P, *(P + np.eye(3)[i] * e for i in range(3))]), prims).reshape(4, n); g = (Q[1:] - Q[0]).T; return g / (np.linalg.norm(g, axis=1)[:, None] + 1e-9)


BASE = dict(skull=1., jaw=.056, jawz=-.055, chin=.018, chinx=.064, cheek=.022, cheeky=.047, hollow=.010, brow=.011, browx=.083, browz=.030, hump=.103, tip=.113, tipz=-.034, nose=.0095, wing=.0092, wingy=.0135,
            lip=1., eye=.0136, eyey=.0320, eyex=.0655, up=27., lo=-19., tilt=3., old=0., long=0., skin=(.36, .19, .115), red=.35, lips=(.25, .085, .06), iris=(.10, .055, .025), stubble=0., hair=(.030, .018, .012), neck=.060, scale=1., ears=1, hs=1., cleft=0., sculpt=0., beard=0., humpz=-.001, top=.088, wide=.077, chinz=-.098, face=.059, crease=.5, irisr=27., mreach=.047, mdrop=.020, mthick=1., frown=1., under=0., lash=0., bsoft=0., stern=0., mjoin=0., bridge=.88, bags=1., v=1)
FACES = {
    # three versions of Vlad were compared at 2.5 m (review/models_cast.png); "vlad" is the one in use
    "vlad_a": dict(jaw=.061, chin=.0205, chinx=.063, chinz=-.091, top=.078, wide=.081, face=.064, cheek=.0225, cheeky=.0495, hollow=.012, brow=.0135, browx=.0860, browz=.0255, hump=.1115, tip=.1165, tipz=-.038, nose=.0112, wing=.0108, wingy=.0150,
                   eye=.0148, eyex=.0630, up=15., lo=-14., tilt=4., crease=1., irisr=24., skin=(.375, .215, .150), red=.55, lips=(.23, .095, .075), iris=(.042, .095, .055), stubble=.55, hair=(.013, .009, .007), neck=.077, scale=1.03, old=.30, mreach=.036, mdrop=.007, mthick=1.15),
    "vlad_b": dict(jaw=.057, chin=.0190, chinx=.066, chinz=-.094, top=.080, wide=.079, face=.060, cheek=.0225, cheeky=.0490, hollow=.027, brow=.0125, browx=.0865, browz=.0245, hump=.1110, humpz=-.0150, tip=.1150, tipz=-.0450, nose=.0096, wing=.0092, wingy=.0132,
                   eye=.0148, eyex=.0628, up=14., lo=-14., tilt=6., crease=1., irisr=24., skin=(.375, .210, .145), red=.60, lips=(.23, .095, .075), iris=(.045, .105, .060), stubble=.55, hair=(.013, .009, .007), neck=.073, scale=1.03, old=.52, cleft=.0026, sculpt=1., mreach=.038, mdrop=.007, mthick=1.20),
    "vlad_c": dict(jaw=.063, chin=.0220, chinx=.064, chinz=-.090, top=.077, wide=.082, face=.065, cheek=.0215, cheeky=.0490, hollow=.010, brow=.0140, browx=.0875, browz=.0240, hump=.1110, tip=.1175, tipz=-.041, nose=.0120, wing=.0114, wingy=.0158,
                   eye=.0146, eyex=.0625, up=12., lo=-12., tilt=3., crease=1., irisr=24., skin=(.365, .200, .138), red=.50, lips=(.22, .09, .07), iris=(.028, .055, .034), stubble=.70, hair=(.013, .009, .007), neck=.080, scale=1.03, old=.55, mreach=.040, mdrop=.012, mthick=1.3),
    "janissary": dict(jaw=.055, chin=.017, cheek=.024, cheeky=.050, hollow=.009, hump=.101, tip=.110, tipz=-.031, skin=(.30, .150, .086), red=.30, iris=(.055, .030, .016), stubble=.30, hair=(.022, .013, .009), up=23., lo=-16.),
    "guard": dict(jaw=.052, chin=.016, cheek=.021, hollow=.004, brow=.0092, hump=.099, tip=.111, tipz=-.030, skin=(.37, .205, .125), red=.35, iris=(.075, .060, .035), stubble=.05, hair=(.050, .028, .015), up=27.),
    "azap": dict(beard=.80, jaw=.058, chin=.019, cheek=.023, hollow=.005, brow=.012, hump=.102, tip=.110, wing=.0110, tipz=-.034, skin=(.26, .130, .075), red=.25, iris=(.045, .025, .015), stubble=.6, hair=(.020, .013, .010), up=22., lo=-15.),
    "old_villager": dict(beard=.70, jaw=.053, chin=.017, chinx=.066, cheek=.0225, cheeky=.049, hollow=.017, brow=.0125, hump=.104, tip=.1155, tipz=-.039, nose=.0102, wing=.0112, wingy=.0150, skin=(.33, .180, .112), red=.55, iris=(.065, .090, .105), stubble=.1, hair=(.42, .39, .35),
                         up=20., lo=-15., tilt=-3., old=1., neck=.053),
    "prisoner": dict(beard=.80, jaw=.052, chin=.0165, cheek=.0235, cheeky=.049, hollow=.018, brow=.0105, hump=.101, tip=.112, skin=(.32, .180, .115), red=.15, iris=(.070, .050, .030), stubble=.9, hair=(.040, .025, .015), up=22., lo=-19., old=.45, neck=.053),
    "mahmud": dict(jaw=.060, chin=.020, cheek=.0235, cheeky=.048, hollow=.003, hump=.103, tip=.1125, tipz=-.034, skin=(.35, .190, .118), red=.30, iris=(.060, .038, .020), stubble=.3, hair=(.040, .030, .024), up=24., lo=-17., old=.35, neck=.064),
}


VLAD_HEAD = 3        # 3 = the head of 2026-12-24 (see review/vlad_head_v3.png), 2 = the head before it, with its own hair and lids
# v3: built on the structure of the janissary (believable in s50), with the bishop's hooked nose, wide nostrils, reddish skin, green eyes and strong neck
FACES["vlad_v3"] = dict(v=3, jaw=.0575, jawz=-.057, chin=.0180, chinx=.0655, chinz=-.0985, top=.083, wide=.078, face=.0605, cheek=.0205, cheeky=.0465, hollow=.005, brow=.0118, browx=.0845, browz=.0285, hump=.1083, humpz=-.0045, tip=.1128, tipz=-.0355, nose=.0098, wing=.0113, wingy=.0148,
                     lip=1.12, eye=.0148, eyex=.0640, up=19., lo=-15., tilt=3., crease=.6, irisr=26., skin=(.365, .195, .128), red=.52, lips=(.25, .088, .066), iris=(.045, .105, .060), stubble=.40, hair=(.013, .009, .007), neck=.0640, scale=1.03, old=.22, cleft=0., sculpt=0., stern=.0011, mjoin=1., bridge=.76, bags=0.,
                     mreach=.040, mdrop=.010, mthick=1.15, frown=0., under=.6, lash=1., bsoft=1.)
FACES["vlad"] = FACES["vlad_v3" if VLAD_HEAD == 3 else "vlad_b"]
def face(who): return {**BASE, **FACES.get(who, {})}


def solid(p):
    ex, ey, R = p["eyex"], p["eyey"], p["eye"]; o = p["old"]; L = p["lip"]; bz = p["browz"]
    q = [("+", (-.014, 0, .030), (.096, p["wide"], p["top"]), 0),
         ("+", (.020, 0, -.028), (.064, p["face"], .080 + p["chinz"] * .5 + .049), .030),
         ("+", (-.006, p["jaw"] - .003, p["jawz"]), (p["chinx"], .011, p["chinz"]), .016, .016, .036),
         ("+", (p["chinx"] + .007, 0, p["chinz"] - .002), (p["chinx"] + .007, .008, p["chinz"] - .002), p["chin"], p["chin"] * .9, .016),
         ("+", (.058, p["cheeky"] - .004, -.020), (.018, p["cheeky"] + .014, -.006), p["cheek"] * .86, .011, .018),
         ("-", (.050, .101, -.060), (.030, .028 + p["hollow"], .032), .034),                      # hollow of the cheek
         ("-", (.052, .110, .044), (.040, .040, .036), .024),                                       # temple
         ("+", (p["browx"], .010, bz - .002), (p["browx"] - .022, .050, bz), p["brow"], p["brow"] * .82, .013),
         ("+", (.066, 0, -.060), (.026, .029, .027), .016),                                         # muzzle
         ("-", (ex + .0365, ey + .0010, .0062), (.0305, .0250, .0168), .0075),                      # eye sockets
         ("+", (ex, ey, .008), (ex, ey, .0081), R - .0008, R - .0008, .0065),
         ("+", (.080, 0, .024), (p["hump"] - p["nose"], 0, p["humpz"]), p["nose"] * p["bridge"], p["nose"], .010),
         ("+", (p["hump"] - p["nose"], 0, p["humpz"]), (p["tip"] - p["nose"], 0, p["tipz"]), p["nose"] * .98, p["nose"] * 1.04, .007),
         ("+", (.078, 0, -.008), (.084, .004, -.034), .011, .0125, .012),                           # flanks of the nose
         ("+", (.0935, p["wingy"] * .92, p["tipz"] - .002), (.084, p["wingy"] + .001, p["tipz"] - .001), p["wing"], p["wing"] * .75, .0075),
         ("+", (.088, 0, p["tipz"] - .007), (p["tip"] - .014, 0, p["tipz"] - .006), .006, .006, .005),
         ("-", (.101, .0060, p["tipz"] - .0150), (.094, .0082, p["tipz"] - .0150), .0036, .0036, .003),
         ("+", (.0895, 0, -.0625), (.0765, .0215, -.0665 - p["stern"]), .0052 * L, .0034, .005),                # lips
         ("+", (.0885, 0, -.0745), (.0765, .0205, -.0690 - p["stern"]), .0062 * L, .0034, .005),
         ("-", (.0975, 0, -.0683), (.0815, .0240, -.0680 - 1.2 * p["stern"]), .0013, .0014, .0030),
         ("-", (.0965, .0195, -.040), (.0845, .0335, -.066), .0032 + .002 * o + .0012 * p["sculpt"], .0028 + .0006 * p["sculpt"], .010 - .003 * p["sculpt"])]        # from the nose to the corner of the mouth
    if p["frown"]: q.append(("-", (.0905, .0045, bz + .003), (.0915, .0040, bz + .016), .0004 + .0006 * o, .0004, .006))   # frown line
    if p["cleft"]: cx = p["chinx"] + .007 + p["chin"]; q.append(("-", (cx + .0005, 0, p["chinz"] + .006), (cx - .001, 0, p["chinz"] - .008), p["cleft"], p["cleft"] * .8, .007)); q.append(("-", (cx - .001, .004, p["chinz"] + .0175), (cx - .008, .016, p["chinz"] + .017), .0032, .003, .009))      # cleft, and the dip under the lip
    if o:
        for z, y in ((.050, .036), (.062, .034), (.074, .028)): q.append(("-", (.0955 - (z - .05) * .42, 0, z), (.081 - (z - .05) * .42, y, z - .003), .0010 + .0022 * o, .001, .006))
        if p["bags"]: q.append(("+", (ex + .0085, ey - .010, -.0125), (ex + .005, ey + .011, -.0110), .0040 * o, .0035 * o, .006)); p["bags"] and q.append(("-", (.090, ey - .012, -.0215), (.080, ey + .013, -.0195), .0022 * o, .002 * o, .006))
        q.append(("-", (.0800, ey + .024, .006), (.069, ey + .034, .012), .0012 * o + .0005, .001, .004)); q.append(("-", (.0800, ey + .024, .001), (.066, ey + .034, -.004), .0012 * o + .0005, .001, .004))
    return q


def _axis(n, dens):
    x = np.linspace(0, 1, 2001); c = np.concatenate([[0], np.cumsum((dens(x)[1:] + dens(x)[:-1]) / 2)]); return np.interp(np.linspace(0, 1, n), c / c[-1], x)


class Static:
    """Collects head geometry in head space: verts, faces, uv, colour, material, weight to the chest, lid/eye ranges are added per frame."""


SKIN, EYE, HAIRM = 3, 4, 5
def head_skin(F, p, nu=152, nv=132, scalp=1.):
    th = _axis(nv, lambda t: 1 + 2.6 * np.exp(-((t * PI - 1.90) / .42) ** 2)) * (PI - .10) + .04
    u = np.linspace(-PI, PI, nu, endpoint=False); ph = u - .62 * np.sin(u); T, Q = np.meshgrid(th[::-1], ph, indexing="ij")
    D = np.stack([np.sin(T) * np.cos(Q), np.sin(T) * np.sin(Q), np.cos(T)], -1).reshape(-1, 3); q = solid(p); t = trace(np.zeros_like(D), D, q); P = D * t[:, None]
    P = P + normal(P, q) * 0; x, y, z = P.T; ay = abs(y); g = lambda c, s: np.exp(-(((x - c[0]) / s[0]) ** 2 + ((ay - c[1]) / s[1]) ** 2 + ((z - c[2]) / s[2]) ** 2))
    c = np.tile(np.array(p["skin"], float), (len(P), 1)); lay = lambda k, col: c.__setitem__(slice(None), c * (1 - k[:, None]) + np.array(col) * k[:, None]); s = np.array(p["skin"]); red = p["red"]
    lay(red * .55 * g((.075, .046, -.022), (.05, .024, .022)), s * (1.12, .62, .55)); lay(red * .65 * g((p["tip"], 0, p["tipz"]), (.022, .022, .018)), s * (1.10, .58, .50)); lay(.60 * g((.085, 0, .062), (.05, .055, .024)), s * (1.10, 1.12, 1.12))
    lay(.55 * g((p["eyex"] + .012, p["eyey"], .004), (.03, .024, .017)), s * (.60, .50, .50)); lay(.30 * g((.06, p["cheeky"] + .02, -.055), (.05, .03, .03)), s * .72)
    if p["sculpt"]: lay(.50 * g((.060, .064, -.043), (.030, .022, .017)), s * (.60, .50, .46)); lay(.45 * sm((-.070 - z - .25 * np.clip(.06 - x, 0, 1)) / .02) * sm((.055 - x) / .03), s * (.50, .42, .38)); lay(.35 * g((.088, .027, -.052), (.02, .004, .014)), s * (.62, .48, .44))
    st = p["stubble"] * sm((-.040 - z) / .016) * sm((x + .03) / .05) * (1 - .8 * g((.09, 0, -.068), (.03, .018, .007))); lay(np.clip(st * .75, 0, 1), s * (.50, .55, .60))
    if p["beard"]: ln_ = -.040 - .034 * sm((.060 - ay) / .030); lay(p["beard"] * sm((ln_ + .003 - z) / .009) * sm((x + .012) / .025) * sm((-z - .030) / .01) * (1 - g((.09, 0, -.068), (.03, .020, .009))) * sm((.125 + z) / .02), np.array(p["hair"]) * .9)      # the skin under a beard
    zm = z + p["stern"] * np.clip(ay / .0225, 0, 1.2) ** 1.4      # the corners of a stern mouth sit lower
    lay(.80 * sm((.0245 - ay) / .005) * np.exp(-((zm + .0632) / .0042) ** 4) * (x > .06), p["lips"]); lay(.85 * sm((.0225 - ay) / .005) * np.exp(-((zm + .0742) / .0052) ** 4) * (x > .06), np.array(p["lips"]) * 1.18)
    lay(.92 * sm((.0265 - ay) / .004) * np.exp(-((zm + .0683) / (.0013 + .25 * p["stern"])) ** 2) * (x > .06), (.035, .012, .010)); lay(.9 * g((.096, .0075, p["tipz"] - .0125), (.008, .0045, .0035)), (.03, .012, .010))
    if nu < 100: lay(sm((-.040 - z) / .035) * sm((.040 - x) / .035), s * .90)      # crowd heads: the skull runs into the neck in one tone
    if p["under"]: lay(p["under"] * sm((-.066 - z - .42 * np.clip(.072 - x, 0, 1)) / .016) * sm((.062 - x) / .03), s * (.52, .44, .40))      # the shade under the jaw edge
    if p["frown"]: lay(.6 * g((p["browx"] + .008, .0045, p["browz"] + .008), (.01, .0016, .009)), s * .5)
    if scalp: lay(scalp * hairline(P, 0.), np.array(p["hair"]) * .7); lay(.62 * scalp * hairline(P + (0, 0, .007)) * (z > .02), s * (.34, .30, .28))
    c *= (1 + .05 * np.sin(x * 310 + z * 170) * np.sin(y * 260 + z * 90))[:, None]
    uv = np.stack([Q.ravel() * .085, T.ravel() * .10], 1); n0 = F.n
    F.grid(P.reshape(nv, nu, 3), col=(1, 1, 1), mat=SKIN, caps=(True, True)); C = F.col[-1]; C[:len(P), :3] = c; C[len(P):, :3] = c[-1]; return q, n0


def hairline(P, soft=0.):
    x, y, z = np.asarray(P).T; edge = .070 - .25 * np.clip(-x + .070, 0, .06) - .55 * np.clip(.066 - x, 0, 1) ** 1.15; return sm((z - edge) / .010) * (1 - sm((abs(y) - .052) / .02) * sm((x - .035) / .015) * (z < .035))


def ear(F, p):
    for y in (1, -1):
        r = np.linspace(0, 1, 12); a = np.linspace(0, 2 * PI, 26, endpoint=False); Rr, A = np.meshgrid(r, a, indexing="ij")
        X = -.016 * np.cos(A) * Rr * (1 + .22 * np.sin(A)); Z = .031 * np.sin(A) * Rr; lobe = np.clip(-np.sin(A), 0, 1); H = -.0055 * np.exp(-((Rr - .30) / .30) ** 2) + .0055 * np.exp(-((Rr - .86) / .12) ** 2) * (1 - .7 * lobe ** 2) + .003 * np.exp(-((Rr - .58) / .10) ** 2) * (np.cos(A) > -.3)
        o = V(-.006, .0765 * y, -.004); Ro = rot(0, 12, 0); L = np.stack([X, y * (.010 + H + .35 * np.clip(-X, 0, 1) + .004 * Rr), Z], -1); L = L * (.86, .80, .90); G = L @ Ro.T + o; back = np.stack([X * .82, y * (-.004 + 0 * X), Z * .86], -1)[-1:] @ Ro.T + o
        G = np.concatenate([G, back]); G = G if y > 0 else G[:, ::-1]; sh = np.concatenate([.62 + .50 * np.clip(Rr * 1.1, 0, 1), .8 + 0 * Rr[:1]]); F.grid(G[::-1] if y > 0 else G[::-1], np.array(p["skin"]) * (1.08, .82, .76), mat=SKIN, shade=(sh if y > 0 else sh[:, ::-1])[::-1])


# ------------------------------------------------------------------ hair, brows, moustache, beard: tapered locks
def grow(root, d, length, q, n=16, grav=.18, off=.004, keep=None):
    """Paths (N, n, 3): each lock starts along d, falls, and is pushed out of the head."""
    p = root.copy(); d = d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9); out = [p.copy()]; h = (np.asarray(length) / (n - 1)).reshape(-1, 1)
    for i in range(n - 1):
        d = d + np.array([0, 0, -1.]) * grav; d /= np.linalg.norm(d, axis=1)[:, None]; p = p + d * h
        e = sdf(p, q); m = e < off
        if m.any(): p[m] += normal(p[m], q) * (off - e[m])[:, None]
        if keep: p = keep(p, i / (n - 1))
        d = p - out[-1]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; out.append(p.copy())
    return np.stack(out, 1)


def locks(F, paths, r, col, rng, m=6, curl=0., wave=.045, flat=.75, vary=.35, tip=.12, root=.55, start=0.):
    n = paths.shape[1]; s = np.linspace(0, 1, n); prof = (root + (1 - root) * np.sin(np.clip(s * 1.5, 0, PI / 2))) * np.clip((1 - s) / .30, 0, 1) ** .6 * (1 - tip) + tip * (1 - s)
    r = np.broadcast_to(r, len(paths))
    for i, P in enumerate(paths):
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        ref = P * (1, 1, .15); X = ref - T * (ref * T).sum(1)[:, None]; X /= np.linalg.norm(X, axis=1)[:, None] + 1e-9; Y = np.cross(T, X)
        if curl:
            a = 2 * PI * L / (wave * rng.uniform(.8, 1.25)) * rng.choice((-1, 1)) + rng.uniform(0, 6.3); k = curl * rng.uniform(.6, 1.3) * sm((s - start) / .5); P = P + X * (k * (1 + np.cos(a)) * .8)[:, None] + Y * (k * np.sin(a))[:, None]
        F.loft(P, X, Y, r[i] * flat * prof + 2e-4, r[i] * prof + 2e-4, m, col=np.array(col) * rng.uniform(1 - vary, 1 + vary), mat=HAIRM, caps=(False, False))


def clumps(F, G, col, rng, kids, curl, r=(.0018, .0036), loose=.09, v3=False, fx=0., inner=None, inner_to=0):
    """Every guide path becomes a lock of `kids` thin strands that share a loose curl and close towards the tip; a few strands leave the shape."""
    n = G.shape[1]; s = np.linspace(0, 1, n); T = np.gradient(G, axis=1); T /= np.linalg.norm(T, axis=2)[..., None] + 1e-9; ref = G * (1, 1, .15); X = ref - T * (ref * T).sum(2)[..., None]; X /= np.linalg.norm(X, axis=2)[..., None] + 1e-9; Y = np.cross(T, X)
    L = np.concatenate([np.zeros((len(G), 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1); wave = rng.uniform(*((.070, .112) if v3 else (.040, .066)), (len(G), 1)); ph = rng.uniform(0, 6.3, (len(G), 1)); sg = rng.choice((-1, 1), (len(G), 1)); amp = curl * rng.uniform(.4, 1.5, (len(G), 1)) * sm((s - .25) / .5); tone = rng.uniform(.6, 1.35, len(G))
    for k in range(kids):
        a0 = rng.uniform(0, 6.3, (len(G), 1)); rad = .0052 * np.sqrt(rng.random((len(G), 1))) * (1 - .45 * s) + .0008; a = 2 * PI * L / wave * sg + ph + rng.normal(0, .35, (len(G), 1)); stray = (rng.random((len(G), 1)) < loose) * (np.clip(rng.normal(0, .010, (len(G), 1)), -.016, .016) if v3 else rng.normal(0, .016, (len(G), 1))) * s ** 1.5
        u = amp * (1 + np.cos(a)) * .9 + rad * np.cos(a0 + 2.5 * s) + abs(stray); v = amp * np.sin(a) + rad * np.sin(a0 + 2.5 * s) + stray; P = G + X * u[..., None] + Y * v[..., None]; cut = rng.uniform(.80, 1., len(G)); t = np.arange(n) / (n - 1)
        if v3: w = sm((.045 - P[..., 2]) / .03) * np.clip(P[..., 0] - fx - .006, 0, 1); P[..., 0] -= .92 * w      # nothing hangs over the cheek
        for i in range(len(G)):
            if v3 and k == 1 and inner[i] and i < inner_to: continue      # the lower rows lie under the upper ones: three strands are enough
            Q = np.stack([np.interp(t * cut[i], t, P[i][:, d]) for d in range(3)], 1); locks(F, Q[None], rng.uniform(*r) * (.55 if k == kids - 1 or abs(stray[i, -1]) > .004 else 1.), np.array(col) * tone[i], rng, 3 if v3 and k < 2 else 4, vary=.25, flat=.9, root=(.40 if i >= inner_to else .66) if v3 else .8)


def long_hair(F, p, q, rng, length=.255, n=None, dens=1., curl=None, face_x=None, capped=False):
    """Dark curls from a middle parting to the shoulders."""
    v3 = p["v"] == 3; n = n or (26 if v3 else 20); curl = curl or (.0080 if v3 else .0076); face_x = face_x or (.021 if v3 else .033); R, D, L = [], [], []
    for row, (x0, x1, cnt) in enumerate(((.074, -.085, 30), (.066, -.095, 32), (.050, -.098, 30), (.030, -.100, 24))):
        for y in (1, -1):
            for i in range(int(cnt * dens)):
                u = (i + rng.uniform(.2, .8)) / int(cnt * dens); x = x0 + (x1 - x0) * u; lat = (.006, .034, .062, .080)[row] * (1 - .55 * max(0, u - .55) / .45 * (row > 0)); z = (.12, .095, .055, .010)[row]
                if x > .066 and row == 0: z = .085
                R.append((x, y * lat * rng.uniform(.8, 1.15), z)); back = .15 + .9 * u ** 2; D.append((-back - (.25 if x > .04 else 0), y * (1.2 - .75 * u ** 2), .12 if row == 0 else -.1)); L.append(length * (1.12, 1.0, .82, .66)[row] * rng.uniform(.88, 1.10))
    R = np.array(R); d = R / np.linalg.norm(R, axis=1)[:, None]; R = d * trace(np.zeros_like(d), d, q)[:, None]
    def keep(P, s):
        lim = face_x + .030 * np.clip((P[:, 2] - .010) / .05, 0, 1) + .03 * np.clip((P[:, 2] - .06) / .02, 0, 1); f = (P[:, 2] < .085) & (P[:, 0] > lim); P[f, 0] -= .30 * (P[:, 0] - lim)[f]
        b = (P[:, 2] < -.05); r = np.hypot(P[:, 0] + .03, P[:, 1]); w = np.maximum(r, .064 + .05 * np.clip(-.05 - P[:, 2], 0, 1)); P[b, 0] = (-.03 + (P[:, 0] + .03) * w / r)[b]; P[b, 1] = (P[:, 1] * w / r)[b]; o_ = abs(P[:, 1]) > .074; P[o_, 1] = (np.sign(P[:, 1]) * (.074 + (abs(P[:, 1]) - .074) * .55))[o_]; return P
    for y in (1, -1):                                            # finer hair along the front edge, so the hairline is not a cut
        for i in range(int(34 * dens)): u = (i + rng.random()) / 34; R = np.vstack([R, trace(np.zeros((1, 3)), unit(V(1 - .45 * u, y * (.10 + .95 * u), 1.02 - .62 * u ** 1.6))[None], q)[0] * unit(V(1 - .45 * u, y * (.10 + .95 * u), 1.02 - .62 * u ** 1.6))[None]]); D.append((-.8, y * (1.1 - .5 * u), .25)); L.append(length * rng.uniform(.70, .98))
    for y in (1, -1):                                            # curls in front of the ear, over the temple
        for i in range(15): a = V((.024 if v3 else .034) - .056 * (i + rng.random()) / 15, y * .075, rng.uniform(.030, .062)); R = np.vstack([R, (trace(np.zeros((1, 3)), unit(a)[None], q)[0] * unit(a))[None]]); D.append((rng.uniform(-.10, .10), y * .45, -1.)); L.append(length * rng.uniform(.62, .84))
    G = grow(R, np.array(D), L, q, n, .20, .0045, keep); G += (rng.normal(0, 1, (len(G), 4, 3)) @ np.diag((.004, .004, .002))).transpose(0, 2, 1).dot(np.array([np.sin(np.linspace(0, w, n) + w) * np.linspace(0, 1, n) for w in (2, 3.5, 5, 7)])).transpose(0, 2, 1); clumps(F, G, p["hair"], rng, 4, curl, v3=v3, fx=face_x, inner=np.arange(len(G)) >= 124 if v3 else None, inner_to=232)
    t = np.linspace(0, 1, 9)                                     # dark mass behind, so no light shows between the curls
    F.loft([V(-.020 - .010 * a, 0, .03 - .20 * a) for a in t][::-1], np.eye(3)[0], np.eye(3)[1], (.082 + .004 * t)[::-1], (.078 - .004 * t)[::-1], 40, arc=(2.35, 2 * PI - 2.35), col=np.array(p["hair"]) * .35, mat=HAIRM, rip=(.05, 13, 0))
    cap(F, p, q, .0045, z0=.010); W_ = rng.normal(0, 1, (30000 if v3 else 9000, 3)) + (.9, 0, .5); W_ = W_ / np.linalg.norm(W_, axis=1)[:, None] if v3 else unit(W_); E_ = W_ * trace(np.zeros_like(W_), W_, q)[:, None]; hl = hairline(E_ + (0, 0, .004)); low = np.abs(rng.normal(0, .0024, len(E_))) if v3 else 0.; hl = hairline(E_ + np.stack([0 * hl, 0 * hl, .002 + low], 1)) if v3 else hl; E_ = E_[(hl > .04) & (hairline(E_ - (0, 0, .006)) < .9) & (E_[:, 2] > (.028 if v3 else .022)) & (E_[:, 0] > (.022 if v3 else 0)) & (abs(E_[:, 1]) < (.070 if v3 else 1))][:(3 if capped else 1900) if v3 else 1150]; sd = np.sign(E_[:, 1]); k = len(E_)      # fine short hairs along the front edge
    h_ = .12 if v3 else .22; H_ = grow(E_, np.stack([-.75 + rng.normal(0, h_, k), sd * ((.95 if v3 else .55) + rng.normal(0, h_, k)), .30 + rng.normal(0, h_, k)], 1), rng.uniform(*((.010, .022) if v3 else (.012, .034)), k), q, 4 if v3 else 6, .10, .0034 if v3 else .0016); locks(F, H_, rng.uniform(.0005, .0009, k) if v3 else rng.uniform(.0006, .0011, k), p["hair"], rng, 3, vary=.5, root=.12 if v3 else .8)


def cap(F, p, q, off, col=None, rough=.0018, z0=0.):
    """Close hair or a base under longer hair, lifted off the skull only where hair grows."""
    th = np.linspace(.03, 1.95, 40)[::-1]; ph = np.linspace(-PI, PI, 72, endpoint=False); T, Q = np.meshgrid(th, ph, indexing="ij"); D = np.stack([np.sin(T) * np.cos(Q), np.sin(T) * np.sin(Q), np.cos(T)], -1).reshape(-1, 3)
    P = D * trace(np.zeros_like(D), D, q)[:, None]; w = hairline(P - (0, 0, z0)); P = P + D * (off * w - .022 * (1 - w) ** 1.5 + rough * np.sin(Q.ravel() * 31 + 3 * np.sin(T.ravel() * 9)) * w)[:, None]
    F.grid(P.reshape(40, 72, 3), np.array(p["hair"] if col is None else col), mat=HAIRM, caps=(False, True))


def crop(F, p, q, rng, n=620, length=.034):
    """Short untidy hair combed forward and down."""
    R = rng.normal(0, 1, (n * 6, 3)); R /= np.linalg.norm(R, axis=1)[:, None]; P = R * trace(np.zeros_like(R), R, q)[:, None]; P = P[hairline(P) > .35][:n]; k = len(P); d = np.stack([.5 + rng.normal(0, .35, k), np.sign(P[:, 1]) * .35 + rng.normal(0, .35, k), np.full(k, -.45)], 1)
    G = grow(P * 1.03, d, length * rng.uniform(.6, 1.2, k), q, 7, .12, .0085); locks(F, G, rng.uniform(.0028, .0046, k), p["hair"], rng, 5, .0008, .04, vary=.5, root=.7)


def brows(F, p, q, rng, thick=1., n=110):
    """Short single hairs along the brow bone: dense in the inner half, thin at the outer end."""
    m = int(n * thick * (1 + 1.3 * p["bsoft"])); u = rng.random((2, m)) ** 1.12; y = .0125 + .0400 * u; w = (.0042 * np.clip(u / (.12 + .10 * p["bsoft"]), .45 - .30 * p["bsoft"], 1) * (1 - .72 * u ** 1.6)) * thick; v = rng.uniform(-1, 1, (2, m)) if not p["bsoft"] else np.clip(rng.normal(0, .62, (2, m)), -1.5, 1.5); z = p["browz"] + .0010 - .0046 * (1 - u) ** 2.2 + .0030 * np.sin(PI * np.clip(u * .95, 0, 1)) - .0050 * np.clip(u - .6, 0, 1) ** 1.3 * 2 + v * w
    L = rng.uniform(.0060, .0105, (2, m)) * (1 - .25 * u); ang = np.radians(62 - 66 * np.clip(u / .45, 0, 1) - 20 * u - v * 20 + rng.normal(0, 9, (2, m))); t = np.linspace(0, 1, 4); Y = y[..., None] + (np.cos(ang) * L)[..., None] * t; Z = z[..., None] + (np.sin(ang) * L)[..., None] * (t - .25 * t * t)
    X = front(Y, Z, q) + .0002 + (.0019 - .0009 * p["bsoft"]) * np.sin(PI * (.12 + .75 * t)) + .0006 * rng.random((2, m, 1)); Y = Y * np.array([1, -1])[:, None, None]; locks(F, np.stack([X, Y, Z], -1).reshape(-1, 4, 3), rng.uniform(.0006, .0010, 2 * m) * (1 - .30 * p["bsoft"]), p["hair"], rng, 5, vary=.4, root=.8, flat=.8)


def moustache(F, p, q, rng, n=150, reach=.047, drop=.018, thick=1., grey=None):
    """Single hairs combed out from under the nose: fullest beside the middle, nearly straight, ending just past the corners of the mouth."""
    k = 2 * n; y = np.repeat([1., -1.], n)[:, None]; t = np.linspace(0, 1, 8); u = rng.random((k, 1)); row = (rng.random((k, 1)) + rng.random((k, 1)) + .6 * rng.random((k, 1))) / 1.3 - 1.; y0 = .0014 - .0012 * p["mjoin"] + .80 * reach * u ** 1.2; L = np.minimum(rng.uniform(.010, .020, (k, 1)), reach * rng.uniform(.88, 1.16, (k, 1)) - y0); Y = y0 + L * t; e = Y / reach
    zc = p["tipz"] - .0186 - .0016 * p["mjoin"] - .0030 * np.clip(e, 0, 1) - (drop + .006) * np.clip((e - .50) / .55, 0, 1.2) ** 1.6      # heavy, along the upper lip, the ends turned down past the corners of the mouth
    half = .0128 * np.clip(1.10 - e, .10, 1) ** .55 * (1 - (.22 - .16 * p["mjoin"]) * np.exp(-(Y / .003) ** 2)); Z = zc + row * half - (.0042 + rng.normal(0, .0013, (k, 1))) * (t - .35); body = np.sin(PI * np.clip(.36 + .60 * e, 0, 1)); X = front(Y, Z, q) - .0004 + thick * (.0006 + .0046 * body * np.clip(1 - row ** 2, 0, 1) * rng.uniform(.30, 1.1, (k, 1))) * np.sin(PI * np.clip(.10 + .85 * t, 0, 1)) ** .7
    locks(F, np.stack([X, Y * y, Z], -1), rng.uniform(.0005, .0010, k) * thick ** .5, p["hair"] if grey is None else grey, rng, 5, vary=.5, root=.6)


def beard(F, p, q, rng, length=.09, n=520, curl=.0012, high=-.040):
    """Combed down from the cheeks and jaw, longest under the chin."""
    m = n * 3; i_ = np.arange(m); a, b = -1.45 + 2.9 * ((.5 + i_ * .7548776662) % 1), .30 + .95 * ((.5 + i_ * .5698402910) % 1); R = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), -np.sin(b)], 1); P = R * trace(np.zeros_like(R), R, q)[:, None]; ay = abs(P[:, 1])
    line = high - .034 * sm((.060 - ay) / .030); ok = np.where((P[:, 2] < line + rng.uniform(-.004, .003, m)) & ~((ay < .024) & (P[:, 2] > -.0815)))[0][:n]; P, a, R = P[ok], a[ok], R[ok]; k = len(ok)
    L = length * (.42 + .58 * np.exp(-(a / .75) ** 2)) * rng.uniform(.70, 1.12, k); D = np.stack([.30 * np.cos(a), .22 * np.sin(a) + rng.uniform(-.10, .10, k), np.full(k, -1.)], 1)
    G = grow(P - R * .002, D, L, q, 11, .25, .0022 + .004 * min(1, length / .06)); G[:, :, 1] *= 1 - .42 * np.linspace(0, 1, 11) ** 1.4; G += (rng.normal(0, 1, (k, 1, 3)) * (.004, .004, .001)) * np.linspace(0, 1, 11)[None, :, None]; locks(F, G, rng.uniform(.0019, .0036, k) * (.52 + 4.6 * length) * (.62 if length < .03 else 1.), p["hair"], rng, 5, curl, .034, vary=.45, root=.25)


# ------------------------------------------------------------------ eyes and lids, computed on every frame
def lid(p, y, blink, gaze):
    """Upper and lower lid of one eye in head space: strips that turn on the eyeball, so a blink never cuts into it."""
    R = p["eye"]; c = V(p["eyex"], p["eyey"] * y, .008); b = np.linspace(-1, 1, 25); B = b * math.radians(68); out = []; shape = np.clip(1 - np.abs(b) ** 2.3, 0, 1) ** .72; skew = 1 + .10 * b * -y
    tilt = math.radians(p["tilt"]) * b * y; up = math.radians(p["up"] + .55 * -gaze); lo = math.radians(p["lo"] - .30 * gaze); cr = p["crease"]; meet = lo * .72 * shape
    Eu = up * shape * skew * (1 - blink) + meet * blink; El = lo * shape * (1 - blink) + (meet - .01) * blink
    for up_, E in ((1, Eu), (0, El)):
        s = np.array([1, .80, .60, .42, .27, .15, .06, .0, .0, .0]); far = math.radians(88 if up_ else -86); rad = R + np.array([.0010, .0018, .0026, .0031, .0032, .0029, .0025, .0018, .0008, .0002]) * (1. if up_ else .82)
        if p["v"] == 3 and not up_: rad = R + np.array([.0002, .0006, .0010, .0013, .0015, .0016, .0016, .0014, .0007, .0002])
        rad = rad + cr * (np.array([.0030, .0034, .0014, -.0004, .0002, .0002, 0, 0, 0, 0]) if up_ else -np.array([.0010, .0014, .0014, .0010, .0006, .0004, 0, 0, 0, 0])); E_ = E + tilt
        A = E_[None] + (far - E_)[None] * s[:, None]; A[-2] += .02 * (1 if up_ else -1); A[-1] += .10 * (1 if up_ else -1); r = rad[:, None] * (1 - .035 * np.abs(b) ** 6)
        G = np.stack([r * np.cos(B) * np.cos(A), r * np.sin(B), r * np.cos(B) * np.sin(A)], -1) @ rot(5 * y).T + c; out.append(G[::-1] if up_ else G)
    return out


def lash(p, y, blink, gaze):
    """A fine toothed fringe on the edge of the upper lid."""
    G = lid(p, y, blink, gaze)[0][::-1][7]; c = V(p["eyex"], p["eyey"] * y, .008); n = 73; t = np.linspace(0, 24, n); A = np.stack([np.interp(t, np.arange(25), G[:, k]) for k in range(3)], 1); d = A - c; d /= np.linalg.norm(d, axis=1)[:, None]; b = np.linspace(-1, 1, n) * y
    L = (.0009 + .0012 * (np.arange(n) % 2)) * np.clip(1.25 - abs(np.linspace(-1, 1, n)) ** 4, 0, 1) * (1 + .25 * b); up = V(0, 0, .75 - 1.1 * blink); q = d + up + np.stack([0 * b, .5 * b * y, 0 * b], 1); q /= np.linalg.norm(q, axis=1)[:, None]
    return np.stack([A + d * .0003, A + d * .0003 + q * L[:, None]])


def lid_paint(p, up):
    k = np.array([1, .96, .70, .62, .84, .84, .70, .20, .12, .22]) if up else np.array([1, 1, 1, .97, .93, .88, .80, .62, .60, .50]); c = np.array(p["skin"]) * ((.95, .82, .77) if p["v"] == 3 and not up else (.86, .66, .60)); G = np.repeat((k[:, None] * c[None])[:, None], 25, 1); return G[::-1] if up else G


def eyeball(p):
    R = p["eye"]; q_ = p["irisr"] / 27.; a = np.radians(np.concatenate([np.array([1.5, 4, 7.1, 10.2, 11.4, *np.linspace(13, 25, 7), 26.5, 28.5, 30.5]) * q_, np.linspace(35, 112, 11)])); th = np.linspace(0, 2 * PI, 40, endpoint=False); A, T = np.meshgrid(a, th, indexing="ij")
    r = R * (1 + .045 * np.exp(-(A / math.radians(20)) ** 4)); G = np.stack([r * np.cos(A), r * np.sin(A) * np.cos(T), r * np.sin(A) * np.sin(T)], -1); d = np.degrees(A); d = np.where(d < 34 * q_, d / q_, d); rng = np.random.default_rng(5); ir = np.array(p["iris"])
    streak = .75 + .5 * rng.random(40)[None] * np.clip((d - 9) / 8, 0, 1); lit = 1.15 - .55 * np.sin(T); c = ir * (streak * lit * (1.25 - .75 * np.clip((d - 15) / 12, 0, 1)))[..., None]; sc = np.array([.40, .35, .30]) * (1 - .45 * np.clip((d - 48) / 40, 0, 1))[..., None] * (1 - .38 * np.clip(np.sin(T) * np.sin(A) * 2.6, 0, 1))[..., None]
    c = np.where((d < 11)[..., None], .002, np.where((d < 27)[..., None], c, np.where((d < 29.5)[..., None], sc * .45 + ir * .1, sc))); return G[::-1], c[::-1]


# ------------------------------------------------------------------ hands with separate fingers
def _g(c, spread=4., thumb=(35, 10, 15, 12)): c = [c] * 4 if len(np.shape(c)) == 1 else c; return np.array([*[x for f in c for x in f], spread, *thumb], float)      # thumb: out, towards the palm, joint 2, joint 3
GRIPS = dict(relax=_g([(16, 24, 14), (22, 28, 16), (27, 32, 18), (30, 34, 18)], 3., (30, 22, 14, 10)), flat=_g((-2, 4, 3), 6., (48, 4, 4, 2)), fist=_g((78, 92, 55), 0., (22, 62, 38, 40)), grip=_g([(52, 62, 34), (56, 66, 36), (60, 68, 38), (62, 70, 38)], 1., (26, 58, 22, 18)),
             pinch=_g([(48, 38, 16), (54, 44, 20), (60, 52, 26), (66, 58, 30)], 3., (24, 62, 8, 6)), point=_g([(2, 6, 4), (72, 88, 50), (76, 90, 50), (78, 90, 50)], 1., (24, 58, 35, 30)), clasp=_g([(42, 44, 24), (44, 46, 26), (46, 46, 28), (46, 48, 28)], 3., (30, 60, 14, 10)))
def _turn(v, ax, deg): a = math.radians(deg); return v * math.cos(a) + np.cross(ax, v) * math.sin(a) + ax * (ax @ v) * (1 - math.cos(a))


def hand(F, w, D, N, y, g, col, sc=1., m=9, mat=SKIN, nails=True):
    """w = wrist, D = direction of the hand, N = where the palm faces, y = +1 left, -1 right, g = finger angles."""
    D = unit(D); N = unit(N - D * (N @ D)); T = np.cross(D, N) * -y; c = np.array(col); X, Y = (T, N) if np.cross(T, N) @ D > 0 else (-T, N); at = lambda d, t, n: w + (D * d + T * t + N * n) * sc; q = min(1., max(0., float(np.mean(g[[0, 3, 6, 9]])) / 78.))      # q = how far the fingers are folded: the end of the palm rounds off into knuckles
    F.loft([at(d, t, n) for d, t, n in ((-.050, 0, 0), (-.012, 0, 0), (.010, .001, .001), (.034, .003, .002), (.058, .002, .001), (.078 - .005 * q, .000, .0015 * q), (.0885 - .007 * q, 0, .0040 * q), (.0925 - .005 * q, 0, .0075 * q))], X, Y, np.array((.023, .0245, .029, .0365, .0395, .0385 - .001 * q, .031 + .0045 * q, .026 + .0062 * q)) * sc, np.array((.0185, .0180, .0175, .0165, .0150, .0125 + .0010 * q, .0075 + .0030 * q, .0040 + .0032 * q)) * sc, m * 2, col=c, mat=mat)
    F.loft([at(.006, .018, .006), at(.026, .026, .009), at(.048, .027, .008), at(.062, .022, .005)], X, Y, np.array((.008, .0145, .0125, .005)) * sc, np.array((.008, .0125, .0105, .005)) * sc, m, col=c * (1.06, .92, .88), mat=mat)
    F.loft([at(.010, -.022, .006), at(.034, -.027, .007), at(.062, -.026, .004)], X, Y, np.array((.007, .0115, .006)) * sc, np.array((.007, .0100, .005)) * sc, m, col=c, mat=mat)
    def finger(b, d, ax, ang, seg, r):
        P, dirs = [b], []; R = []
        for a, L in zip(ang, seg): d = _turn(d, ax, a); dirs.append(d); P.append(P[-1] + d * L * sc)
        C, rr, T_ = [], [], []
        for i, L in enumerate(seg):
            d0 = dirs[i - 1] if i else dirs[0]; ks = (0., .16, .5, .84) if i < len(seg) - 1 else (0., .16, .45, .75, .93, 1.02)
            for k in ks: C.append(P[i] + dirs[i] * L * k * sc); T_.append(unit(d0 + dirs[i]) if k == 0 else dirs[i]); rr.append(r[i] * (1 - .16 * q * (i == 0 and k == 0)) * {0.: 1.08, .16: 1.04, .5: .95, .84: .99, .45: 1.0, .75: .92, .93: .66, 1.02: .22}[k] * sc)
        C, T_, rr = np.array(C), np.array(T_), np.array(rr); X_ = np.tile(ax, (len(C), 1)); Y_ = np.cross(T_, X_); sh = np.ones((len(C), 1)); sh[-4:] = 1.07; F.loft(C, X_, Y_, rr, rr * .94, m, col=c, mat=mat, shade=sh)
        if nails:
            e, dn = P[-1], -np.cross(ax, dirs[-1]) * -1; dn = -unit(np.cross(ax, dirs[-1])); o = P[-2] + dirs[-1] * seg[-1] * .66 * sc + dn * r[-1] * .74 * sc; F.loft([o - dirs[-1] * .0060 * sc, o - dirs[-1] * .004 * sc, o + dirs[-1] * .004 * sc, o + dirs[-1] * .0075 * sc], ax, np.cross(dirs[-1], ax), np.array((.0030, .0050, .0050, .0030)) * sc * (r[-1] / .0072), .0022 * sc, 6, col=c * (1.18, 1.10, 1.08), mat=mat)
    ax = np.cross(D, N)                                          # turning about ax takes D towards N
    for i, (t, d0, seg, r) in enumerate(((.0275, .083, (.041, .025, .020), (.0092, .0083, .0072)), (.0092, .088, (.045, .029, .021), (.0095, .0086, .0074)), (-.0092, .085, (.041, .027, .021), (.0090, .0081, .0070)), (-.0265, .077, (.033, .020, .018), (.0079, .0071, .0062)))):
        sp = g[12] * (1.5 - i) / 1.5; Dn = unit(D * math.cos(math.radians(sp)) + T * math.sin(math.radians(sp))); b = at(d0 - .008 - .003 * q, t * (1 - .04 * q), .0012 + .0050 * q); F.ball(at(d0 - .010 - .002 * q, t * .96, .0012 + .0022 * q), np.stack([X, Y, D], 1), np.array((.0100, .0092 + .0008 * q, .0150 - .0040 * q)) * sc, m, 5, col=c * (1.03, .95, .93), mat=mat); finger(b, Dn, unit(np.cross(Dn, N)), g[i * 3:i * 3 + 3], seg, r)
    out, opp, j2, j3 = g[13:17]; d = unit(D * math.cos(math.radians(out)) + T * math.sin(math.radians(out))); d = unit(d * math.cos(math.radians(opp * .55)) + N * math.sin(math.radians(opp * .55))); inw = unit(N * .75 - T * .65 - d * ((N * .75 - T * .65) @ d)); finger(at(.020, .024, .004), d, unit(np.cross(d, inw)), (0, j2, j3), (.040, .031, .024), (.0125, .0102, .0088))


# ------------------------------------------------------------------ wardrobe
GREEN = (.022, .040, .024); FUR = (.050, .030, .018); WHITE = (.50, .46, .38)
def _K(**d):
    k = dict(skirt=.52, tuck=0., quilt=0., coat=1, coatcol=(1, 1, 1), sleeve=1, forearm=1, trouser=2, tcol=(1, 1, 1), baggy=1.0, boot=(.05, .03, .02), sash=0, sashcol=(.07, .04, .025), hat="cast", beard=0, plate=None, arms=0, side=None, quiver=0, bulk=1.0); k.update(d); return k


def P_(face_, dye, extras=(), k=1., hs=1., **kw): return dict(face=face_, dye=dye, extras=tuple(extras), k=k, hs=hs, K=_K(**kw))
OLD_COAT = ((.115, .080, .048), (.25, .21, .145))
HEROES = {
    ("vlad", "court"): P_("vlad", (GREEN, (.030, .026, .026)), ("furcollar", "buttons", "buckle", "longhair"), k=.975, bulk=1.09, skirt=.80, baggy=.95, boot=(.030, .018, .013), sashcol=(.045, .022, .012)),
    ("vlad", "cloak"): P_("vlad", ((.030, .034, .040), (.028, .024, .024)), ("cloak", "clasp", "longhair"), k=.975, bulk=1.09, skirt=.60, baggy=.95, boot=(.030, .018, .013), sashcol=(.045, .022, .012), plate="mail", side="sword"),
    ("vlad", "cloak_cap"): P_("vlad", ((.030, .034, .040), (.028, .024, .024)), ("cloak", "clasp", "longhair", "redcap"), k=.975, bulk=1.09, skirt=.60, baggy=.95, boot=(.030, .018, .013), sashcol=(.045, .022, .012), plate="mail", side="sword"),
    ("janissary", None): P_("janissary", ((.140, .018, .014), (.27, .21, .12)), ("bork", "moustache", "frogs"), skirt=.74, tuck=.30, baggy=1.15, sash=2, sashcol=(1, 1, 1), boot=(.12, .02, .014)),
    ("guard", None): P_("guard", ((.024, .044, .080), (.25, .16, .05)), ("bork", "moustache_thin", "frogs"), skirt=.74, tuck=.30, baggy=1.15, sash=2, sashcol=(1, 1, 1), boot=(.17, .08, .025)),
    ("azap", None): P_("azap", ((.150, .100, .050), (.10, .062, .036)), ("turban", "shortbeard", "moustache"), skirt=.46, quilt=1, baggy=1.3, sashcol=(.13, .03, .02)),
    ("old_villager", None): P_("old_villager", OLD_COAT, ("furcap", "longbeard", "moustache_white", "fringe", "shearling"), k=.965, bulk=.95, skirt=.58, sleeve=2, baggy=1.05, boot=(.09, .055, .032)),
    ("prisoner", None): P_("prisoner", ((.27, .23, .16), (.12, .09, .06)), ("shorthair", "shortbeard", "moustache", "ropes"), bulk=.93, skirt=.50, baggy=1.05, boot=(.06, .04, .028), sashcol=(.18, .13, .075)),
    ("envoy", None): P_("azap", ((.030, .056, .088), (.24, .17, .08)), ("turban_big", "fullbeard", "moustache", "robe_edge"), bulk=.98, skirt=.86, sash=2, sashcol=(1, 1, 1), boot=(.12, .02, .014)),
    ("veteran", None): P_("old_villager", ((.055, .062, .075), (.10, .062, .036)), ("turban", "shortbeard", "moustache_white"), skirt=.50, quilt=1, baggy=1.2, sashcol=(.13, .03, .02)),
    ("mahmud", None): P_("mahmud", ((.060, .022, .050), (.30, .20, .07)), ("turban_big", "fullbeard", "moustache", "robe_edge"), bulk=1.05, skirt=.86, sash=2, sashcol=(1, 1, 1), boot=(.12, .02, .014)),
}
WOOL = [((.115, .080, .048), (.25, .21, .145)), ((.24, .20, .135), (.085, .060, .040)), ((.075, .080, .085), (.20, .16, .11)), ((.13, .055, .035), (.22, .18, .12)), ((.16, .125, .080), (.07, .055, .042))]
FOLK = {
    "villager": [P_("azap", WOOL[1], ("furcap", "blobbeard"), skirt=.50), P_("guard", WOOL[3], ("veil",), bulk=.92, skirt=.86, baggy=.9), P_("old_villager", OLD_COAT, ("furcap", "blobbeard_long", "shearling"), k=.965, bulk=.95, skirt=.58, sleeve=2, boot=(.09, .055, .032)), P_("guard", WOOL[4], ("shorthair",), skirt=.46),
                 P_("old_villager", WOOL[2], ("veil_dark",), k=.93, bulk=.93, skirt=.86, baggy=.9), P_("guard", WOOL[4], ("shorthair",), k=.74, hs=1.17, bulk=.93, skirt=.44), P_("guard", WOOL[3], ("veil",), k=.68, hs=1.20, bulk=.92, skirt=.74), P_("prisoner", OLD_COAT, ("feltcap", "blobbeard", "shearling"), skirt=.52, sleeve=2)],
    "boyar": [P_("mahmud", ((.090, .020, .022), (.05, .035, .025)), ("furcollar", "furcap", "blobbeard", "buttons"), bulk=1.06, skirt=.86), P_("vlad", ((.030, .036, .065), (.05, .035, .025)), ("furcollar", "feltcap", "stache", "buttons"), skirt=.82), P_("old_villager", ((.075, .055, .030), (.04, .03, .025)), ("furcollar", "furcap", "blobbeard_long", "buttons"), bulk=1.02, skirt=.88)],
    "envoy": [P_("mahmud", ((.035, .060, .070), (.26, .17, .06)), ("turban", "blobbeard", "robe_edge"), skirt=.86, sash=2, sashcol=(1, 1, 1)), P_("janissary", ((.120, .030, .020), (.24, .19, .11)), ("turban", "stache", "robe_edge"), skirt=.82, sash=2, sashcol=(1, 1, 1))],
    "spy": [P_("prisoner", ((.055, .042, .030), (.045, .034, .026)), ("cloak_brown", "hood", "blobbeard"), skirt=.60)],
    "radu": [P_("guard", ((.030, .070, .075), (.34, .24, .09)), ("turban", "robe_edge", "nape"), bulk=.97, skirt=.90, sash=2, sashcol=(1, 1, 1), boot=(.12, .02, .014))],
    "princeling": [P_("guard", (GREEN, (.05, .04, .03)), ("shorthair", "furrim"), k=.835, hs=1.09, bulk=.98, skirt=.56), P_("guard", ((.110, .030, .022), (.05, .04, .03)), ("shorthair", "furrim"), k=.66, hs=1.21, bulk=.98, skirt=.54)],
    "prisoner": [P_("prisoner", ((.27, .23, .16), (.12, .09, .06)), ("shorthair", "blobbeard", "ropes"), bulk=.94, skirt=.50), P_("azap", WOOL[4], ("shorthair", "stache", "ropes"), bulk=.96, skirt=.46), P_("guard", WOOL[3], ("shorthair", "ropes"), bulk=.93, skirt=.48)],
    "vlad_far": [P_("vlad", ((.030, .034, .040), (.028, .024, .024)), ("cloak", "manes", "stache", "redcap"), k=.975, bulk=1.09, skirt=.60, side="sword"), P_("vlad", (GREEN, (.030, .026, .026)), ("furcollar", "manes", "stache", "buttons"), k=.975, bulk=1.09, skirt=.80)],
}


class HFig(S.Fig):
    """S.Fig that leaves out the simple head and fists of S.man, notes where they belong, and rounds everything off."""
    def __init__(s, q=1., topo=True, det=1, dye=None, mats=None):
        super().__init__(q, topo); s.det, s.dye, s.mm, s.mute, s.hands, s.fig = det, dye, mats, False, [], False
    def seg(s, m, lo=5): return max(lo, int(round(m * s.q * (1.8 if s.det > 1 and m > 6 else 1))))
    def add(s, verts, faces, uvs, col, slot, mat, flat, pat=0):
        if s.topo:
            if s.dye and slot: col = np.asarray(col) * np.array(s.dye[slot - 1]); slot = 0
            if s.mm: mat = s.mm.get(mat, mat)
        super().add(verts, faces, uvs, col, slot, mat, flat, pat)
    def loft(s, C, X, Y, rx, ry, m, col=(1, 1, 1), slot=0, mat=0, caps=(True, True), arc=None, rip=None, shade=None, flat=False, pat=0):
        if s.fig:
            if not s.mute and not s.hands and len(np.atleast_1d(col)) == 3 and m == 10 and np.allclose(col, np.array(S.SKIN) * .6): s.mute = True
            if s.mute: return
            if col is S.SKIN and m in (8, 5):
                if m == 8: C = np.asarray(C); fd = unit(C[5] - C[0]); s.hands.append((C[2] + fd * .015, fd))
                return
        n = len(C)
        if s.fig and m == 26 and n == 11: k = np.array([1, 1, 1, 1, 1, 1, 1, 1, .96, .78, .66]); rx, ry = rx * k, ry * k      # the stub neck of S.man stays inside the real one
        if s.fig and m == 11 and slot and s.det > 1:                 # arms: sloping shoulder, cloth breaking at the elbow
            if n == 12: g = np.array([.56, .58, .62, .68, .75, .84, .90, .88, .88, .91, .96, 1.]); rx, ry = rx * g, ry * g * np.array([.78] * 5 + [.84, .92] + [1.] * 5); rip = (np.array([0, .01, .02, .04, .07, .12, .14, .11, .06, .04, .03, .02]), 3, np.array([0, .3, .6, .9, 1.4, 2.6, 3.9, 5.1, 5.9, 6.3, 6.6, 6.9]))
            else: rx, ry = np.asarray(rx) * .74, np.asarray(ry) * .74
        if s.det > 1 and n > 3 and mat == 0 and not flat and m > 8:
            M = _cr(n, 3); up = lambda a, w=3: a if a is None or np.ndim(a) == 0 or np.shape(a)[0] != n else M @ np.asarray(a, float)
            X, Y = (np.broadcast_to(a, (n, 3)) for a in (X, Y)); X, Y = up(X), up(Y); X = X / np.linalg.norm(X, axis=1)[:, None]; Y = Y / np.linalg.norm(Y, axis=1)[:, None]
            C, rx, ry, shade = up(C), up(rx), up(ry), up(shade); rip = None if rip is None else (up(rip[0]), rip[1], up(rip[2]))
        super().loft(C, X, Y, rx, ry, m, col, slot, mat, caps, arc, rip, shade, flat, pat)
    def grid(s, G, col=(1, 1, 1), slot=0, mat=0, closed=True, caps=(False, False), shade=None, flat=False, uv=None, pat=0):
        if s.fig and s.det > 1 and not closed and uv is None and len(G) > 4 and mat == 0:
            M = _cr(len(G), 3); G = np.einsum("ij,jkl->ikl", M, G); shade = M @ shade if np.ndim(shade) == 2 else shade
        super().grid(G, col, slot, mat, closed, caps, shade, flat, uv, pat)


_crs = {}
def _cr(n, k):
    """Matrix that resamples n rings to (n-1)*k+1 along a Catmull-Rom curve."""
    if (n, k) not in _crs:
        M = np.zeros(((n - 1) * k + 1, n))
        for r in range(len(M)):
            i = min(r // k, n - 2); t = r / k - i
            for j, w in zip((i - 1, i, i + 1, i + 2), (-.5 * t + t * t - .5 * t ** 3, 1 - 2.5 * t * t + 1.5 * t ** 3, .5 * t + 2 * t * t - 1.5 * t ** 3, -.5 * t * t + .5 * t ** 3)): M[r, min(n - 1, max(0, j))] += w
        _crs[n, k] = M
    return _crs[n, k]


# ------------------------------------------------------------------ hats and head parts, in head space
def fur(F, P, N, L, r, col, rng, fall=.35):
    """Many short pointed tufts lying along N, seven vertices each."""
    n = len(P); d = N + rng.normal(0, .30, (n, 3)) + (0, 0, -fall); d /= np.linalg.norm(d, axis=1)[:, None]; x = np.cross(d, rng.normal(0, 1, (n, 3))); x /= np.linalg.norm(x, axis=1)[:, None] + 1e-9; y = np.cross(d, x); l = (L * rng.uniform(.65, 1.35, n))[:, None]; mid = P + d * l * .5 + np.array([0, 0, -.05]) * l
    ring = lambda c, k: [c + (x * math.cos(a) + y * math.sin(a)) * r * k for a in (0, 2.094, 4.189)]; G = np.stack([*ring(P - d * .003, 1.), *ring(mid, .8), P + d * l + np.array([0, 0, -.24]) * l], 1).reshape(-1, 3)
    pat = ((0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (3, 4, 6), (4, 5, 6), (5, 3, 6)); uv = ((0, 0), (.004, 0), (.004, .01), (0, .01)); f = [tuple(7 * i + k for k in q) for i in range(n) for q in pat]; u = [tuple((a + .013 * i, b) for a, b in uv[:len(q)]) for i in range(n) for q in pat]
    c = np.repeat(np.array(col)[None] * rng.uniform(.55, 1.5, n)[:, None], 7, 0) * np.tile([.45, .45, .45, .9, .9, .9, 1.4], n)[:, None]; F.add(G, f, u, c, 0, HAIRM, False)


def _dome(F, prof, col, m, mat=0, rip=None, sq=.86, shade=None, tilt=0., caps=(True, True)):
    R = rot(0, tilt); p = np.array(prof, float)
    if m > 30: M = _cr(len(p), 4); rip = rip and (rip[0], rip[1], M @ np.broadcast_to(np.asarray(rip[2], float), len(p))); p = M @ p
    F.loft((np.stack([p[:, 2] if p.shape[1] > 2 else 0 * p[:, 0], 0 * p[:, 0], p[:, 1]], 1)) @ R.T, R[:, 0], R[:, 1], p[:, 0], p[:, 0] * sq, m, col=col, mat=mat, rip=rip, shade=shade, caps=caps)


def headgear(F, x, p, q, rng, fine):
    m = 44 if fine else 16; E = np.eye(3)
    if x == "furcap":
        c = np.array((.045, .036, .028) if p["old"] < .9 else (.10, .080, .058)); pr = [(.100, .036, -.010), (.112, .050, -.012), (.114, .080, -.014), (.106, .112, -.018), (.086, .140, -.022), (.05, .154, -.024), (.01, .158, -.024)]; _dome(F, pr, c, m, rip=(.02, 9, np.arange(7) * 1.7))
        if fine:
            a = rng.uniform(0, 2 * PI, 4200); h = rng.random(4200) ** .9; z = .036 + .116 * h; r = np.interp(z, [b[1] for b in pr[:6]], [b[0] for b in pr[:6]]); n = np.stack([np.cos(a), np.sin(a), .9 * h ** 2.5 + .05], 1); fur(F, np.stack([r * np.cos(a) - .014, r * .86 * np.sin(a), z], 1), n, .013, .0030, c * 1.15, rng, .1)
    if x == "feltcap": _dome(F, [(.098, .034, -.008), (.106, .040, -.010), (.107, .072, -.012), (.100, .100, -.014), (.078, .130, -.018), (.03, .146, -.022), (.004, .148, -.022)], (.075, .055, .040), m, rip=(.015, 6, np.arange(7.)))
    if x == "redcap":
        c = np.array((.130, .014, .012)); _dome(F, [(.099, .046, -.012), (.104, .060, -.013), (.103, .095, -.016), (.090, .122, -.020), (.060, .138, -.024), (.02, .143, -.026), (.004, .144, -.026)], c, m, rip=(.02, 5, np.arange(7) * .8), tilt=-6)
        a = np.linspace(0, 2 * PI, 40, endpoint=False); C = np.stack([.103 * np.cos(a) - .012, .089 * np.sin(a), .050 + .008 * np.cos(a)], 1); _dome(F, [(.099, .036, -.012), (.110, .044, -.012), (.111, .058, -.012), (.101, .066, -.012)], FUR, m, HAIRM, tilt=-6)
        if fine: a = rng.uniform(0, 2 * PI, 1500); z = rng.uniform(.036, .066, 1500); fur(F, np.stack([.108 * np.cos(a) - .012, .092 * np.sin(a), z + .010 * np.cos(a)], 1), np.stack([np.cos(a), np.sin(a), 8 * (z - .051)], 1), .012, .0024, FUR, rng, .15)
    if x in ("turban", "turban_big"):
        b = x == "turban_big"; _dome(F, [(.090, .045, -.014), (.080, .125, -.018), (.052, .172 + .02 * b, -.022), (.010, .186 + .02 * b, -.022)], (.17, .020, .016) if b else (.12, .05, .03), m, rip=(.03, 8, 0))
        a = np.linspace(0, 2 * PI, 61 if fine else 21); N = (9 if b else 7) if fine else 5
        for i in range(N):
            u = i / (N - 1); ti = math.radians((14 - 3 * i) * (1 if i % 2 else -1)); z0 = .046 + (.090 if b else .070) * u; R0 = (.112 + (.026 if b else .014) * math.sin(PI * (u * .80 + .12))); w = (.0225 if b else .0185) * (1 if fine else 1.2)
            C = np.stack([R0 * np.cos(a) - .016, R0 * .90 * np.sin(a), z0 + np.sin(a) * R0 * math.sin(ti) + .010 * np.cos(a)], 1); T = np.gradient(C, axis=0); T[0] = T[-1] = C[1] - C[-2]; T /= np.linalg.norm(T, axis=1)[:, None]; Yv = np.tile(E[2], (len(a), 1)) - T * T[:, 2:]; Yv /= np.linalg.norm(Yv, axis=1)[:, None]
            F.loft(C, np.cross(Yv, T), Yv, .0165, w, 18 if fine else 6, col=np.array(WHITE) * rng.uniform(.88, 1.08), rip=(.07, 5, a * 2 + i), caps=(False, False))
    if x == "veil" or x == "veil_dark":
        c = np.array((.36, .31, .23) if x == "veil" else (.10, .085, .08)); t = np.linspace(0, 1, 7); F.loft([V(-.012 - .02 * a, 0, .045 - .27 * a) for a in t][::-1], E[0], E[1], (.112 + .070 * t ** 1.6)[::-1], (.096 + .095 * t ** 1.6)[::-1], m + 6, arc=(.80, 2 * PI - .80), col=c, rip=(.03, 6, 0))
        _dome(F, [(.112, .040, -.012), (.111, .070, -.012), (.094, .110, -.014), (.056, .136, -.016), (.01, .146, -.016)], c, m, caps=(False, True))
    if x == "hood":
        t = np.linspace(0, 1, 8); c = (.050, .038, .027); F.loft([V(.012 - .035 * a, 0, .075 - .30 * a) for a in t][::-1], E[0], E[1], (.124 + .075 * t ** 1.7)[::-1], (.108 + .095 * t ** 1.7)[::-1], m + 8, arc=(.52, 2 * PI - .52), col=c, rip=(.025, 7, 0))
        _dome(F, [(.124, .072, .012), (.120, .105, .008), (.096, .142, -.002), (.05, .166, -.016), (.01, .172, -.024)], c, m, caps=(False, True)); F.loft([V(.135, y * .080, .02 + .085 * math.cos(y * 1.35)) for y in np.linspace(-1, 1, 9)], E[2], -E[0], .012, .028, 8, col=c)
    if x in ("manes", "nape"):
        long = x == "manes"; t = np.linspace(0, 1, 6); F.loft([V(-.022 - .012 * a, 0, .05 - (.25 if long else .13) * a) for a in t][::-1], E[0], E[1], (.092 + .010 * t)[::-1], (.086 + .020 * t * long)[::-1], m + 8, arc=(1.25, 2 * PI - 1.25), col=np.array(p["hair"]) * 1.3, rip=(.10, 9, t * 4)); long and cap(F, p, q, .012, rough=.004)


FINE_GEAR = ("furcap", "feltcap", "redcap", "turban", "turban_big", "veil", "veil_dark", "hood", "manes", "nape")
_heads = {}
with open(os.path.abspath(__file__), encoding="utf-8") as _f: _SRC = hashlib.md5(_f.read().split("# ------------------------------------------------------------------ clothes " + "that ride on the chest")[0].encode()).hexdigest()
def head(spec, fine):
    """Static head parts of a person, with weights: chest (hair follows the shoulders), jaw, brow."""
    key = (spec["face"], spec["extras"], fine)
    if key not in _heads: _heads[key] = _cached(("head", spec["face"], spec["extras"], fine), lambda: _head(spec, fine))
    return _heads[key]


def _cached(key, make):
    """Sculpted parts take 5-20 s to compute; they are kept in out/cast_cache and made again when this file changes."""
    d = os.path.join(kit.EP, "out", "cast_cache"); os.makedirs(d, exist_ok=True); p = os.path.join(d, hashlib.md5((repr(key) + _SRC).encode()).hexdigest() + ".pkl")
    if os.path.exists(p):
        with open(p, "rb") as f: D = pickle.load(f)
    else:
        F = make(); D = {k: v for k, v in F.__dict__.items() if k != "v"}; t = f"{p}.{os.getpid()}"
        with open(t, "wb") as f: pickle.dump(D, f, 4)
        os.replace(t, p)
    F = S.Fig(1.); F.__dict__.update(D); return F


def _head(spec, fine):
    """Skin, ears, brows, hair, beard and hat of one person as one static part in head space."""
    p = face(spec["face"]); F = S.Fig(1.); rng = np.random.default_rng(abs(hash(spec["face"])) % 1000 if False else sum(map(ord, spec["face"]))); ex = spec["extras"]; rngs = []
    def mark(tag, fn, *a, **k): n0 = F.n; r = fn(*a, **k); rngs.append((tag, n0, F.n)); return r
    hairy = any(x in ex for x in ("longhair", "shorthair", "manes"))
    q, _ = mark("skin", head_skin, F, p, *((168, 150) if fine else (44, 38)), scalp=1. if hairy or "nape" in ex else 0.)
    if fine: "longhair" in ex or mark("skin", ear, F, p); mark("brow", brows, F, p, q, rng, 1.15 if spec["face"][:4] == "vlad" else .9)
    else:
        for y in (1, -1): mark("skin", F.ball, V(-.006, .078 * y, -.002), rot(0, 12), (.017, .008, .029), 6, 4, col=np.array(p["skin"]) * (1.05, .85, .8)); mark("brow", F.ball, V(p["browx"] + .004, .031 * y, p["browz"] + .004), rot(-25 * y), (.0075, .021, .0055), 6, 4, col=p["hair"])
        for y in (1, -1):
            R = p["eye"]; c = V(p["eyex"], p["eyey"] * y, .008); mark("skin", F.loft, [c + V(R * math.cos(a), 0, 0) for a in (1.3, .75, .62, .3, .05)], np.eye(3)[1], np.eye(3)[2], [R * math.sin(a) for a in (1.3, .75, .62, .3, .05)], [R * .62 * math.sin(a) for a in (1.3, .75, .62, .3, .05)], 8, col=(1, 1, 1), shade=1.); F.col[-1][:, :3] = np.array([[.40, .36, .31]] * 16 + [[.03, .02, .015]] * 24 + [[.40, .36, .31], [.02, .015, .01]])[:len(F.col[-1])]
    for x in ex:
        w = dict(longhair="hair", manes="hair", fringe="hair", longbeard="beard", fullbeard="beard", shortbeard="beard").get(x, "chin" if "beard" in x else "lip" if x.startswith(("moust", "stache")) else "drape" if x in ("veil", "veil_dark", "hood") else "skin")
        if x == "longhair": mark(w, long_hair, F, p, q, rng, capped="redcap" in ex)
        elif x == "shorthair": mark(w, cap, F, p, q, .0075, None, .0030); fine and mark(w, crop, F, p, q, rng)
        elif x == "fringe": R = np.array([(-.02 - .07 * abs(math.cos(a)), .078 * math.sin(a), .03) for a in np.linspace(1.35, 2 * PI - 1.35, 70)]); d = R / np.linalg.norm(R, axis=1)[:, None]; R = d * trace(np.zeros_like(d), d, q)[:, None]; mark(w, lambda: locks(F, grow(R, d * .3 + (0, 0, -1), np.full(70, .10), q, 10, .2, .005), .0072, p["hair"], rng, 5, .004, .05))
        elif x == "longbeard": mark(w, beard, F, p, q, rng, .125, 620, curl=.0020)
        elif x == "fullbeard": mark(w, beard, F, p, q, rng, .052, 620, curl=.0012)
        elif x == "shortbeard": mark(w, beard, F, p, q, rng, .017, 1000, .0004)
        elif x == "moustache": mark(w, moustache, F, p, q, rng, 170, p["mreach"], p["mdrop"], p["mthick"])
        elif x == "moustache_thin": mark(w, moustache, F, p, q, rng, 90, .036, .007, .6)
        elif x == "moustache_white": mark(w, moustache, F, p, q, rng, 190, .044, .020, 1.25)
        elif x == "stache": mark(w, F.loft, [V(.080, -.044, -.066), V(.103, -.020, -.053), V(.107, 0, -.050), V(.103, .020, -.053), V(.080, .044, -.066)], np.eye(3)[2], np.eye(3)[0], (.003, .0075, .007, .0075, .003), (.003, .007, .006, .007, .003), 5, col=p["hair"])
        elif x in ("blobbeard", "blobbeard_long"): l = x.endswith("long"); mark(w, F.ball, V(.034 + .008 * l, 0, -.082 - .024 * l), rot(0, -14), (.066, .062, .055 + .035 * l), 14, 8, col=np.array(p["hair"]) * 1.1, rip=(.045, 7, 0)); mark("lip", F.loft, [V(.080, -.040, -.062), V(.102, -.017, -.051), V(.102, .017, -.051), V(.080, .040, -.062)], np.eye(3)[2], np.eye(3)[0], (.003, .008, .008, .003), (.003, .007, .007, .003), 5, col=p["hair"])
        elif x in FINE_GEAR: mark(w, headgear, F, x, p, q, rng, fine)
        elif x in ("bork", "wrap"): mark("skin", S_hat, F if not fine else _soft(F), x, np.eye(3), lambda *a: V(*a) + V(-.004, 0, .017 if x == "bork" else .010), 1., {})
    if spec["face"][:4] == "vlad" and fine: mark("lip", moustache, F, p, q, rng, 260, p["mreach"], p["mdrop"], p["mthick"])
    F.done(); n = len(F.V); wc, wj, wb = np.zeros(n), np.zeros(n), np.zeros(n); x, y, z = F.V.T
    low = sm((-.0683 - z) / (.0022 + .035 * sm((abs(y) - .018) / .03))) * sm((x + .02) / .05)
    for t, a, b in rngs:
        s = slice(a, b)
        if t == "hair" and "redcap" in ex: k = 1 - .25 * sm((z[s] - .030) / .025); F.V[s, 0] = (F.V[s, 0] + .012) * k - .012; F.V[s, 1] *= k; F.V[s, 2] -= .012 * sm((z[s] - .08) / .03)      # flattened under the cap
        if t == "hair": wc[s] = .92 * sm((-.030 - z[s]) / .15)
        if t == "drape": wc[s] = .95 * sm((-.03 - z[s]) / .15)
        if t == "beard": wc[s] = .5 * sm((-.13 - z[s]) / .10); wj[s] = sm((-.060 - z[s]) / .02)
        if t == "chin": wj[s] = .6
        if t == "skin": wj[s] = low[s]; wb[s] = (np.exp(-((z - p["browz"] - .004) / .012) ** 2) * sm((x - .04) / .03))[s] if b - a > 1000 else 0
        if t == "brow": wb[s] = 1.
    if "redcap" in ex and p["v"] == 3 and fine:                    # hair that lies wholly inside the cap is never seen: leave its faces out
        hid = np.zeros(n, bool)
        for t, a, b in rngs:
            if t == "hair": hid[a:b] = (F.V[a:b, 2] > .064) & (np.hypot(F.V[a:b, 0] + .014, F.V[a:b, 1] / .86) < .094)
        k = [i for i, f in enumerate(F.f) if not all(hid[j] for j in f)]; F.f, F.uv, F.mat, F.flat = ([L[i] for i in k] for L in (F.f, F.uv, F.mat, F.flat))
    F.wc, F.wj, F.wb, F.p, F.q_ = wc, wj, wb, p, q; F.browy = np.exp(-(np.abs(y) / .030) ** 2); return F


class _soft:
    """Proxy that draws S hats on a hero with twice the segments and rings."""
    def __init__(s, F): s.F = F; s.h = HFig(1., True, 2)
    def __getattr__(s, k): return getattr(s.F, k)
    def loft(s, *a, **k):
        g = s.h; n0 = len(g.v); g.loft(*a, **k); F = s.F; b = F.n; off = g.n - len(g.v[-1]); F.v.append(g.v[-1]); F.n += len(g.v[-1]); nf = len(g.f) - getattr(s, "nf", 0); F.f += [tuple(b + i - off for i in f) for f in g.f[-nf:]]; F.uv += g.uv[-nf:]; F.mat += g.mat[-nf:]; F.flat += g.flat[-nf:]; F.col.append(g.col[-1]); F.pat.append(g.pat[-1]); s.nf = len(g.f)


# ------------------------------------------------------------------ clothes that ride on the chest
_chest = {}
def chest_parts(spec, fine):
    """Static pieces in the chest frame (origin W, the waist joint)."""
    ex = spec["extras"]; b = spec["K"]["bulk"]; key = (ex, b, fine, spec["face"], spec["dye"])
    if key not in _chest: _chest[key] = _cached(("chest",) + key, lambda: _chest_parts(spec, fine))
    return _chest[key]


def _chest_parts(spec, fine):
    ex = spec["extras"]; b = spec["K"]["bulk"]; F = S.Fig(1.); rng = np.random.default_rng(7); E = np.eye(3); gold = (.36, .22, .06)
    tx = lambda z: np.interp(z, (.0, .07, .15, .23, .29, .325, .355, .39), (.112, .126, .142, .138, .114, .084, .060, .054)) * b      # chest front of S.man
    if "furcollar" in ex or "furrim" in ex or "shearling" in ex:
        rim = "furrim" in ex; sh = "shearling" in ex; c = np.array(FUR if not sh else (.34, .29, .20)); a = np.linspace(-PI + .16, PI - .16, 41); f = np.cos(a); k = b * (.80 if rim else 1.)
        x = np.where(f < 0, .098 * f, .098 * f) * k; C = np.stack([-x - .006, .118 * np.sin(a) * k * (1 - .25 * np.clip(-f, 0, 1) ** 2), .318 - .012 * np.cos(a) + .030 * np.clip(f, 0, 1) - .050 * np.clip(-f, 0, 1) ** 2], 1)      # a = 0 is the nape
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; out = C - V(-.02, 0, .19); out -= T * (out * T).sum(1)[:, None]; out /= np.linalg.norm(out, axis=1)[:, None]; Yv = np.cross(T, out); w = np.full(len(C), .040 if not rim else .020); w[[0, -1]] *= .8
        F.loft(C, out, Yv, w * .62, w, 14 if fine else 8, col=c * .7, mat=HAIRM)
        if fine:
            N = 11000 if not rim else 3600; i = rng.uniform(0, len(C) - 1.01, N); j = i.astype(int); t = (i - j)[:, None]; L = lambda A: A[j] * (1 - t) + A[j + 1] * t; an = rng.uniform(-2.0, 2.0, N)[:, None]; n = L(out) * np.cos(an) + L(Yv) * np.sin(an); ww = (w[j] * (1 - t[:, 0]) + w[j + 1] * t[:, 0])[:, None]
            fur(F, L(C) + L(out) * np.cos(an) * ww * .60 + L(Yv) * np.sin(an) * ww * .96, n + V(0, 0, -.1), .023 if not sh else .013, .0017, c * 1.1, rng, .55)
    if fine and "robe_edge" not in ex:                           # standing collar
        a = np.linspace(-PI + .10, PI - .10, 41); F.grid(np.array([[V(-.008 - (.080 * max(1., b) + .002 * j) * math.cos(u), (.084 * max(1., b) + .002 * j) * math.sin(u), .285 + .080 * j + .012 * math.cos(u)) for u in a] for j in (0, .3, .6, .9, 1.)]), np.array(spec["dye"][0]) * .9, closed=False); F.tube([V(-.008 - .082 * max(1., b) * math.cos(u), .086 * max(1., b) * math.sin(u), .365 + .012 * math.cos(u)) for u in a], .0035, 6, col=np.array(spec["dye"][0]) * 1.3)
    if "buttons" in ex or "frogs" in ex:
        fr = "frogs" in ex
        for i, z in enumerate(np.linspace(.03, .245 if not fr else .28, 7)):
            o = V(tx(z) + .004, .0, z)
            if fr:
                for yy in ((-.055, .055),): F.loft([V(tx(z) * math.cos(u / .16) + .004, u, z + .004 * math.sin(u * 60)) for u in np.linspace(*yy, 9)], E[2], E[0], .0055, .0045, 8, col=(.46, .33, .12))
            F.ball(o + V(.004, 0, 0), S.frame_z(E[0], E[2]), (.0066, .0066, .0055), 12 if fine else 6, 7 if fine else 4, col=gold, mat=1)
        F.loft([V(tx(z) + .0005, .0, z) for z in np.linspace(-.01, .27, 12)], E[0], E[1], .003, .017, 8, col=np.array(spec["dye"][0]) * .55)
    if "buckle" in ex: c = V(.140 * b + .004, 0, -.055); F.tube([c + V(0, .024 * math.cos(a), .022 * math.sin(a)) for a in np.linspace(0, 2 * PI, 17)], .0035, 6, col=gold, mat=1); F.loft([c + V(.002, .024, 0), c + V(.004, -.020, 0)], E[0], E[2], .002, .003, 5, col=gold, mat=1)
    if "clasp" in ex: c = V(.112 * b + .014, 0, .285); F.ball(c, S.frame_z(E[0], E[2]), (.019, .019, .007), 18, 7, col=gold, mat=1); F.loft([c + V(-.050, -.105, .030), c + V(-.012, -.05, .004), c + V(-.002, -.018, 0), c + V(-.002, .018, 0), c + V(-.012, .05, .004), c + V(-.050, .105, .030)], E[2], E[0], .0035, .0035, 7, col=gold, mat=1)
    if "robe_edge" in ex:                                        # crossed front bands of a kaftan
        for y in (1, -1): F.loft([V(tx(z) * math.cos(yy / .17) + .004 + .003 * (y > 0), yy, z) for z, yy in zip(np.linspace(.0, .335, 12), y * np.linspace(-.035, .056, 12))], E[0], E[1], .004, .012, 8, col=np.array(spec["dye"][1]) * .9)
        a = np.linspace(-2.2, 2.2, 21); F.loft([V(-.075 * math.cos(u) * b, .082 * math.sin(u) * b, .345 + .012 * math.cos(u)) for u in a], E[0], E[2], .008, .016, 8, col=np.array(spec["dye"][1]) * .9)
    F.V = np.concatenate(F.v) if F.v else np.zeros((0, 3)); return F


def cloak(F, fr, spec, t, col, short=0.):
    """Heavy cloak open in front; it hangs from the shoulders and falls straight."""
    O, Rp, W, Rc, P = fr["O"], fr["Rp"], fr["W"], fr["Rc"], fr["P"]; b = spec["K"]["bulk"]; fine = F.det > 1; m = 73 if fine else 27; z0 = O[2]
    prof = np.array([(.345, .070, .080, .55, 0), (.342, .104, .136, .58, 0), (.322, .144, .220, .62, 0), (.268, .176, .272, .70, .2), (.16, .190, .312, .80, .5), (.02, .210, .352, .92, .8), (-.18, .222, .356, .92, 1), (-.42, .240, .358, .90, 1.3), (-.66, .258, .362, .90, 1.6), (-.86, .272, .366, .90, 1.8)])
    if short: prof = prof[:-short]
    fwd = V(Rc[0, 0], Rc[1, 0], 0); fwd = unit(fwd); lft = V(-fwd[1], fwd[0], 0); G = []
    for i, (z, rx, ry, gap, fo) in enumerate(prof):
        a = np.linspace(gap, 2 * PI - gap, m); k = 1 + .045 * fo * (np.cos(11 * a + .4 * math.sin(t * 1.1 + i * .35)) + .5 * np.cos(17 * a + 1.3)) ; R_ = 1.; h = min(1, max(0, (.02 - z) / .15)); X = Rc[:, 0] * (1 - h) + fwd * h; Y = Rc[:, 1] * (1 - h) + lft * h
        c = W + Rc @ V(-.004 - .02 * fo * .5, 0, min(z, .345)) if z > .0 else W + Rc @ V(-.014, 0, 0) + V(0, 0, z) + X * -.02 * fo; c = c + lft * .012 * fo * math.sin(t * .9 + .5 * i) * (z < 0); c = c + lft * P["sway"] * .02 * (z < 0) * fo
        G.append(c + X * (rx * b ** .6 * k * np.cos(a))[:, None] + Y * (ry * b ** .6 * k * np.sin(a))[:, None])
    G = np.array(G); G[..., 2] = np.maximum(G[..., 2], .012); sh = np.array([1 + .30 * fo / 1.8 * (np.cos(11 * np.linspace(g, 2 * PI - g, m))) for _, _, _, g, fo in prof]); F.fig = True; F.grid(G[::-1], col, closed=False, shade=sh[::-1]); F.fig = False
    e = .006; IN = G.copy(); cen = G.mean(1, keepdims=True); IN = cen + (G - cen) * .972; F.fig = True; F.grid(IN, np.array(col) * .5, closed=False); F.fig = False
    for s in (0, -1): F.tube(G[:, s], .007, 6, col=np.array(col) * 1.2)


# ------------------------------------------------------------------ one person
def person(F, spec, P, act, f, t, fine):
    """Body from S.man, then the real head, hands and clothes. Returns the frames of head and hands."""
    K = dict(spec["K"]); K["bulk"] = K["bulk"] * (1 + .007 * P.get("breath", 0.)); _cur.update(P=P, K=K); F.fig = True
    try: S_man(F, "cast", 0, act, f)
    finally: F.fig = False
    F.mute = False; Rp = rot(*P["prot"]); O = P["pel"] + V(0, 0, S.REST); Rc = Rp @ rot(*P["cro"]); Rh = Rc @ rot(*P["hro"]); W = O + Rp @ V(0, 0, .11); N = W + Rc @ V(0, 0, .375); hd = head(spec, fine); p = hd.p; s = p["scale"] * spec["hs"] * (1. if fine else 1.)
    H = N + Rh @ V(.018, 0, .125 * (1 if spec["hs"] == 1 else spec["hs"])); fr = dict(O=O, Rp=Rp, W=W, Rc=Rc, H=H, Rh=Rh, P=P); ex = spec["extras"]
    # coat over the thighs of a seated man; shrunk inside the legs when he stands
    lp = P.get("lap", 0.)
    for sd, y in (("L", 1), ("R", -1)):
        Rf = rot(P["y" + sd], P["p" + sd]); an = P["f" + sd] + Rf @ V(-.13, 0, .08); hp_ = O + Rp @ V(0, .092 * y, -.03); po = Rp @ V(1, .18 * y, 0) + .35 * Rf[:, 0]; kn = S.ik(hp_, an, S.LG, S.LG, po); dn = unit(an - kn)
        C = np.array([hp_ * (1 - u) + kn * u for u in np.linspace(-.15, .90, 6)] + [kn + V(.012, 0, -.006), kn + dn * .07 + V(.010, 0, 0), kn + dn * .17 + V(.012, 0, 0), kn + dn * .27 + V(.016, 0, 0)]); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; X = np.tile(unit(np.cross(po, an - hp_)), (len(C), 1)); X -= T * (X * T).sum(1)[:, None]; X /= np.linalg.norm(X, axis=1)[:, None]
        rr = np.array([.070, .088, .094, .092, .090, .088, .084, .090, .100, .108]) * (.25 + .75 * lp); F.loft(C, X, np.cross(T, X), rr * 1.10, rr, 20, slot=1, caps=(False, False), rip=(np.array([.02, .02, .025, .025, .02, .015, .02, .035, .05, .06]), 6, np.arange(10) * .35))
    # neck
    a, b = W + Rc @ V(-.002, 0, .285), H + Rh @ V(-.020, 0, -.030) * s; u = np.linspace(0, 1, 9)[:, None]; c1, c2 = a + Rc[:, 2] * .06, b - Rh[:, 2] * .05; C = (1 - u) ** 3 * a + 3 * u * (1 - u) ** 2 * c1 + 3 * u * u * (1 - u) * c2 + u ** 3 * b; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    X = Rc[:, 0] * (1 - u) + Rh[:, 0] * u; X = X - T * (X * T).sum(1)[:, None]; X /= np.linalg.norm(X, axis=1)[:, None]; r = p["neck"] * np.interp(u[:, 0], (0, .3, .7, 1), (1.22, 1.03, .96, .98)); sk = np.array(p["skin"])
    F.loft(C, X, np.cross(T, X), r, r * 1.02, 24 if fine else 10, col=sk * (1.0 if not fine else .98 if p["old"] >= 1 else .80), mat=SKIN, caps=(False, False), rip=(.018, 3, u[:, 0] * .8), shade=np.linspace(.8, .95, 9)[:, None])
    # head
    v = hd.V.copy()
    if P.get("jaw"): d = v[:, [0, 2]] - (-.010, -.020); g = np.radians(P["jaw"]) * hd.wj; c, si = np.cos(g), np.sin(g); v[:, 0] = -.010 + d[:, 0] * c + d[:, 1] * si; v[:, 2] = -.020 + d[:, 1] * c - d[:, 0] * si
    if P.get("brow"): b_ = P["brow"]; v[:, 2] += hd.wb * .0052 * b_ * (hd.browy if b_ < 0 else .6 + .4 * hd.browy); v[:, 1] -= hd.wb * np.sign(v[:, 1]) * .003 * max(0, -b_) * hd.browy
    if hd.wc.any(): sw = hd.wc * .004; v[:, 1] += sw * math.sin(t * 1.3 + 1); v[:, 0] += sw * math.sin(t * 1.0)
    v = v * s; w = hd.wc[:, None]; out = (H + v @ Rh.T) * (1 - w) + (N + (v + V(.018, 0, .125)) @ Rc.T) * w if hd.wc.any() else H + v @ Rh.T; _put(F, hd, out)
    if fine:
        G, c = eyeball(p); gy, gp = P.get("eyes", (0., 0.)); fr["eyes"] = []
        for y in (1, -1):
            c0 = H + Rh @ (V(p["eyex"], p["eyey"] * y, .008) * s); g_ = rot(gy, gp)[:, 0]; tgt = H + Rh @ (V(p["eyex"], 0, .008) * s + g_ * P.get("focus", 1.8)); e_ = Rh.T @ unit(tgt - c0); E = Rh @ rot(math.degrees(math.atan2(e_[1], e_[0])), -math.degrees(math.asin(e_[2]))); F.grid(c0 + (G * s) @ E.T, mat=EYE, col=(1, 1, 1), caps=(False, True)); fr["eyes"].append(c0)
            if F.topo: F.col[-1][:c.size // 3, :3] = c.reshape(-1, 3); F.col[-1][-1, :3] = .002
            for up, L in zip((1, 0), lid(p, y, P.get("blink", 0.), gp)):
                F.grid(H + (L * s) @ Rh.T, mat=SKIN, closed=False)
                if F.topo: F.col[-1][:, :3] = lid_paint(p, up).reshape(-1, 3)
            if p["lash"]: F.grid(H + (lash(p, y, P.get("blink", 0.), gp) * s) @ Rh.T, np.array(p["hair"]) * .8, mat=HAIRM, closed=False)
            F.ball(H + Rh @ (V(p["eyex"] + p["eye"] * .50, y * (p["eyey"] - p["eye"] * .93), .0065) * s), Rh, np.array((.0032, .0026, .0028)) * s, 6, 5, col=sk * (1.0, .62, .58), mat=SKIN)
    # hands
    turn = (lambda d: d) if P["abs"] else (lambda d: Rc @ d); fr["hand"] = {}
    for (hp, fd), sd, y in zip(F.hands, "LR", (1, -1)):
        mk = P["m" + sd]; D = unit(fd * (1 - mk) + turn(P["d" + sd]) * mk); Nn = turn(P["n" + sd]); wr = hp - fd * .050; fr["hand"][sd] = (wr, D, Nn)
        if F.q == 1: hand(F, wr, D, Nn, y, P["g" + sd], np.array(p["skin"]) * (.98, .90, .88), 1.04 if spec["face"][:4] == "vlad" else 1., 9 if fine else 4, nails=fine)
        else: F.ball(hp, S.frame_z(D, Nn), (.034, .026, .05), 6, 4, col=p["skin"], mat=SKIN)
    if fine and "cloak" not in ex:                               # one smooth cloth line from the neck over the shoulder to the arm
        for (hp, fd), sd, y in zip(F.hands, "LR", (1, -1)):
            sh = W + Rc @ V(0, .178 * y * K["bulk"], .272); el = S.ik(sh, hp, S.UL, S.FA, turn(P["e" + sd])); d = unit(el - sh); j = W + Rc @ V(-.006, .058 * y * K["bulk"], .335); C = np.array([j, j * .5 + sh * .5 + Rc @ V(-.002, 0, .006), sh + Rc @ V(0, -.012 * y, -.004), sh + d * .06, sh + d * .15, sh + d * .21]); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; X = Rc[:, 0] - T * (T @ Rc[:, 0])[:, None]; X /= np.linalg.norm(X, axis=1)[:, None]
            k = K["bulk"];
            F.loft(C, X, np.cross(T, X), np.array((.064, .064, .058, .053, .051, .032)) * k, np.array((.017, .027, .036, .040, .041, .027)) * k, 24, slot=K["sleeve"], caps=(False, False), rip=(np.array((0, .005, .02, .07, .09, .03)), 4, np.arange(6) * .7), pat=int(K["quilt"]))
    # clothes
    cp = chest_parts(spec, fine)
    if len(cp.V): _put(F, cp, W + cp.V @ Rc.T)
    if "cloak" in ex: cloak(F, fr, spec, t, (.018, .019, .024), int(P.get("ride", 0)) * 3)
    if "cloak_brown" in ex: cloak(F, fr, spec, t, (.052, .040, .028))
    if "ropes" in ex:
        (a1, d1, n1), (a2, d2, n2) = fr["hand"]["L"], fr["hand"]["R"]; bd = P.get("bound", 0.)
        for (w0, d0, _), e in (((a1, d1, n1), .0), ((a2, d2, n2), .008)):
            Q = S.frame_z(d0, V(0, 0, 1)); k = 1. if bd > .02 else .001
            for j in range(3): c = w0 + d0 * (-.030 + .011 * j) if bd > .02 else W; F.tube([c + (Q[:, 0] * math.cos(u_) + Q[:, 1] * math.sin(u_)) * .032 * k for u_ in np.linspace(0, 2 * PI, 13)], .0052 * k, 5, col=(.33, .24, .13))
    if "paper" in P: _paper(F, fr, P["paper"])
    return fr


def _put(F, part, verts):
    b = F.n; F.v.append(verts); F.n += len(verts)
    if F.topo: F.f += [tuple(b + i for i in f) for f in part.f]; F.uv += part.uv; F.mat += [F.mm.get(m, m) for m in part.mat] if F.mm else part.mat; F.flat += part.flat; F.col += part.col; F.pat += part.pat


def _paper(F, fr, k):
    """A sheet held between both hands: the left hand rolls it open downwards. k = 0 rolled, 1 open."""
    tip = {}
    for sd in "LR": w, D, N = fr["hand"][sd]; tip[sd] = w + unit(D) * .105 + unit(N) * .034
    a, b = tip["R"], tip["L"]; fwd = fr["Rc"][:, 0]; side = fr["Rc"][:, 1]; hw = .105; u = np.linspace(0, 1, 15); mid = lambda t: a * (1 - t) + b * t + fwd * (.020 * math.sin(PI * t) * k); ca = (a + b) / 2
    top, bot = V(ca[0], ca[1], a[2] + .012), V(ca[0], ca[1], b[2] - .004)
    G = np.array([[top * (1 - t) + bot * t + side * hw * s + fwd * (.018 * math.sin(PI * t) + .010 * s * s) for s in np.linspace(-1, 1, 9)] for t in u]); ln = np.ones((15, 9)); F.grid(G, (.52, .43, .27), closed=False, shade=ln, mat=SKIN); F.grid(G[::-1] - fwd * .0012, (.40, .32, .19), closed=False, mat=SKIN)
    for c, r in ((top, .008), (bot, .021 - .012 * k)): F.loft([c - side * hw * 1.02, c, c + side * hw * 1.02], fr["Rc"][:, 2], fwd, r, r, 14, col=(.46, .37, .22))


# ------------------------------------------------------------------ poses. fn(P, c): c.a = loop angle, c.f, c.k = body scale, c.free = hands may be posed
WALKS = dict(walk=(36, .95), lead=(40, .80), led=(30, .80), bound_walk=(46, .55), hurry=(26, 1.42), kid_walk=(26, .80))
LOOP = 96
def hbase():
    P = S.base_pose(); P.update(dR=V(1, 0, 0), dL=V(1, 0, 0), nR=V(.1, 1, 0), nL=V(.1, -1, 0), mR=0., mL=0., gR=GRIPS["relax"].copy(), gL=GRIPS["relax"].copy(), bound=0., ride=0., lap=0.); return P


class Ctx:
    def __init__(s, f, n=LOOP, k=1., free=True, seed=0): s.f, s.n, s.k, s.free = f, n, k, free; s.a = 2 * PI * (f % n) / n + seed * 1.7; s.f0 = f


def _hands(P, c, **kw):
    if c.free: P.update(kw)


def _breathe(P, c, amt=1.):
    s = math.sin(c.a); P["pel"] = P["pel"] + V(.004 * math.cos(c.a), .010 * s, 0) * amt; P["cro"] = P["cro"] + V(1.5 * math.sin(c.a + 1), .7 * math.sin(2 * c.a), .8 * s) * amt; P["hro"] = P["hro"] + V(3 * math.sin(c.a + .6), 1.2 * math.cos(c.a), .8 * s) * amt


def stand(P, c): _breathe(P, c); _hands(P, c, hL=V(.07, .250, .775), hR=V(.07, -.250, .775))
def still(P, c): _breathe(P, c, .25); P.update(fL=V(.10, .11, 0), fR=V(.06, -.11, 0)); P["hro"] = P["hro"] * .4; _hands(P, c, hL=V(.05, .240, .770), hR=V(.05, -.240, .770))
def wait(P, c):
    s = sm(.5 + .9 * math.sin(c.a)) * 2 - 1; P["pel"] = V(.004, .030 * s, -.012); P["prot"] = V(3 * s, 0, 2.6 * s); P["cro"] = V(-4 * s, 3, -3.5 * s); P["hro"] = V(9 * math.sin(c.a + .8), 5 + 2 * math.cos(c.a), 0)
    _hands(P, c, hL=V(.215, .050, .985), hR=V(.200, -.045, 1.010), eL=V(-.5, .9, 0), eR=V(-.5, -.9, 0), mL=.8, mR=.8, dL=V(.35, -.9, -.25), dR=V(.35, .9, -.25), nL=V(-.9, -.3, .1), nR=V(-.9, .3, .1))
def talk(P, c):
    a = c.a; _breathe(P, c); P["cro"] = P["cro"] + V(3 * math.sin(a), 4, 0); P["hro"] = P["hro"] + V(4 * math.sin(2 * a), 3 * math.sin(3 * a), 2 * math.sin(2 * a + 1)); g = .5 + .5 * math.sin(2 * a); _hands(P, c, hR=V(.30 + .05 * g, -.20 - .05 * math.sin(3 * a), 1.10 + .09 * g), eR=V(-.5, -.8, -.4), mR=.7, dR=V(.85, -.1, .35 + .3 * g), nR=V(-.1, .55, .8), hL=V(.15, .22, .98), eL=V(-.7, .7, 0), gR=GRIPS["flat"] * .6 + GRIPS["relax"] * .4)
def listen(P, c): _breathe(P, c, .6); P["cro"] = P["cro"] + V(0, 5, 0); P["hro"] = P["hro"] + V(-14, 4, 7); _hands(P, c, hL=V(.19, .06, 1.00), hR=V(.18, -.06, 1.02), eL=V(-.5, .9, 0), eR=V(-.5, -.9, 0), mL=.7, mR=.7, dL=V(.4, -.9, -.2), dR=V(.4, .9, -.2), nL=V(-.9, -.3, .1), nR=V(-.9, .3, .1))
def bow(P, c): s = math.sin(c.a); P.update(pel=V(-.07, 0, -.02), prot=V(0, 20, 0), cro=V(0, 27 + s, 0), hro=V(0, 16, 0), fR=V(-.02, -.11, 0), fL=V(.08, .11, 0)); _hands(P, c, hR=V(.185, .055, 1.255), eR=V(-.2, -1, -.35), mR=1., dR=V(.1, .95, .28), nR=V(-1, .1, 0), gR=GRIPS["flat"].copy(), hL=V(.10, .245, .80))
def startled(P, c): j = .004 * math.sin(c.a * 13); P.update(pel=V(-.075, .01, -.075 + j), prot=V(0, -4, 0), cro=V(-8, -7, 0), hro=V(8, -5, 0), fL=V(.24, .14, 0), fR=V(-.20, -.15, 0), yR=-38.); _hands(P, c, hL=V(.31, .20, 1.24 + j), hR=V(.27, -.24, 1.32 - j), eL=V(-.5, .8, -.5), eR=V(-.5, -.8, -.5), mL=.85, mR=.85, dL=V(.35, .15, .95), dR=V(.35, -.1, .95), nL=V(.95, -.2, -.3), nR=V(.95, .2, -.3), gL=GRIPS["flat"].copy(), gR=GRIPS["flat"].copy())
def look_up(P, c): _breathe(P, c, .5); P["cro"] = P["cro"] + V(0, -7, 0); P["hro"] = P["hro"] + V(5, -20, 0)
def look_past(P, c): still(P, c); P["hro"] = P["hro"] + V(-16, 1, 0); P["cro"] = P["cro"] + V(-5, 0, 0)
def turn_back(P, c): _breathe(P, c, .4); P["prot"] = V(14, 0, 0); P["cro"] = P["cro"] + V(26, 0, -2); P["hro"] = P["hro"] + V(48, 2, 3); P.update(fL=V(.06, .13, 0), fR=V(.02, -.12, 0), yL=30.)
def sit(P, c):
    s = math.sin(c.a); z = .46 / c.k + .085; P.update(pel=V(-.02, 0, z - S.REST), prot=V(0, -4, 0), cro=V(1.0 * s, 5 + .6 * math.cos(c.a), 0), hro=V(3 * math.sin(c.a + 1), 1, 0), fL=V(.50, .17, 0), fR=V(.45, -.18, 0), yL=16., yR=-20., abs=1., lap=1.)
    P.update(hL=V(.33, .175, z + .125), hR=V(.30, -.18, z + .125), eL=V(-.95, .42, -.1), eR=V(-.95, -.42, -.1), mL=.85, mR=.85, dL=V(.93, -.05, -.22), dR=V(.93, .05, -.22), nL=V(-.2, 0, -1), nR=V(-.2, 0, -1))
def sit_table(P, c):          # forearms on a table 0.74 m high whose edge is 0.22 m in front of the hips
    sit(P, c); z = .74 / c.k + .030; P["cro"] = P["cro"] + V(0, 7, 0); P["hro"] = P["hro"] + V(0, -4, 0); P.update(hL=V(.38, .13, z), hR=V(.37, -.17, z), eL=V(-.35, 1, -.25), eR=V(-.35, -1, -.25), mL=1., mR=1., dL=V(.80, -.58, -.03), dR=V(.94, .30, -.03), nL=V(0, 0, -1), nR=V(0, 0, -1), gL=GRIPS["relax"] * .6, gR=GRIPS["flat"] + 3.)
def sit_ground(P, c): s = math.sin(c.a); P.update(pel=V(-.10, 0, .125 - S.REST), prot=V(0, -12, 0), cro=V(2 * s, 25 + s, 0), hro=V(6 * math.sin(c.a + 1), -2, 0), fL=V(.40, .15, 0), fR=V(.33, -.17, 0), yL=15., yR=-20., abs=1., hL=V(.29, .10, .50), hR=V(.25, -.12, .49), eL=V(-.2, 1, -.3), eR=V(-.2, -1, -.3), mL=.8, mR=.8, dL=V(.6, -.7, -.3), dR=V(.6, .7, -.3), nL=V(-.2, -.1, -1), nR=V(-.2, .1, -1))
def kneel(P, c): _breathe(P, c, .5); P.update(pel=V(-.02, 0, -.455), prot=V(0, 4, 0), fL=V(.38, .13, 0), fR=V(-.44, -.12, .035), pR=66., pL=0.); P["cro"] = P["cro"] + V(0, 9, 0); P["hro"] = P["hro"] + V(0, 9, 0); P.update(hL=V(.27, .13, .86), hR=V(.12, -.22, .86), eL=V(-.4, .9, 0))
def kneel_well(P, c):         # at a low kerb, both hands drawing a rope up, hand over hand
    a = c.a * 2; P.update(pel=V(0, 0, -.455), prot=V(0, 10, 0), cro=V(4 * math.sin(a), 20 + 3 * math.cos(a), 0), hro=V(-3 * math.sin(a), 16, 0), fL=V(.36, .16, 0), fR=V(-.42, -.13, .035), pR=66., abs=1., gL=GRIPS["fist"].copy(), gR=GRIPS["fist"].copy(), eL=V(-.6, .8, -.1), eR=V(-.6, -.8, -.1)); P.update(hL=V(.53, .025, .74 + .13 * math.sin(a)), hR=V(.53, -.025, .74 - .13 * math.sin(a)))
def show_paper(P, c, k=1.): _breathe(P, c, .4); P["hro"] = P["hro"] + V(0, 9, 0); P["paper"] = k; P.update(hR=V(.315, -.085, 1.355), hL=V(.315, .085, 1.315 - .27 * k), eR=V(-.3, -1, -.3), eL=V(-.3, 1, -.2), mR=1., mL=1., dR=V(.72, .55, .32), dL=V(.72, -.55, -.15), nR=V(.35, .55, -.75), nL=V(.30, -.70, -.60), gR=GRIPS["pinch"].copy(), gL=GRIPS["pinch"].copy())
def hand_out(P, c): _breathe(P, c, .6); P["cro"] = P["cro"] + V(-6, 7, 0); P["hro"] = P["hro"] + V(0, 10, 0); P.update(hR=V(.42, -.14, 1.06), eR=V(-.6, -.7, -.3), mR=.9, dR=V(.95, .05, -.15), nR=V(0, .25, 1), gR=GRIPS["flat"] * .7 + GRIPS["relax"] * .3)
def ride(P, c): s = math.sin(c.a); P.update(pel=V(-.035, 0, 1.555 - S.REST + .006 * math.sin(2 * c.a)), prot=V(0, -3, 0), cro=V(1.5 * s, 5, 0), hro=V(4 * math.sin(c.a + 1), -2, 0), fL=V(.20, .375, .765), fR=V(.20, -.375, .765), pL=-10., pR=-10., yL=14., yR=-14., ride=1., hL=V(.33, .055, 1.02), hR=V(.31, -.06, 1.00), eL=V(-.6, .8, 0), eR=V(-.6, -.8, 0), gL=GRIPS["fist"].copy(), gR=GRIPS["fist"].copy())
def _gait(P, c, name):
    n, v = WALKS[name]; keep = S.FRAMES["march"], S.SPEED["march"]; S.FRAMES["march"], S.SPEED["march"] = n, v / c.k
    try: g = S_gait(P, c.f % n, "march")
    finally: S.FRAMES["march"], S.SPEED["march"] = keep
    return g
def _walk(name, lean=2., swing=.15):
    def fn(P, c):
        g = _gait(P, c, name); P["prot"] = P["prot"] + V(0, lean, 0); P["pel"] = P["pel"] * V(1, 1, 1.)
        _hands(P, c, hL=V(.05 - swing * g, .245, .79 + .035 * abs(g)), hR=V(.05 + swing * g, -.245, .79 + .035 * abs(g)))
    return fn
walk, hurry, kid_walk = _walk("walk"), _walk("hurry", 7., .20), _walk("kid_walk", 3., .13)
def lead(P, c): g = _gait(P, c, "lead"); P["cro"] = P["cro"] * .4; P["hro"] = V(9, 6, 0); P.update(abs=1., hL=V(.02, .235, .745), eL=V(-.5, .8, -.2), mL=.6, dL=V(.25, .25, -.95), nL=V(.2, -.9, 0), gL=GRIPS["clasp"].copy(), hR=V(.05 + .13 * g, -.245, .79 + .03 * abs(g)))
def led(P, c): g = _gait(P, c, "led"); P["cro"] = P["cro"] * .4 + V(0, 0, 3); P["hro"] = V(-12, -7, 0); P.update(abs=1., hR=V(.02 / c.k, -.185 / c.k, .755 / c.k), eR=V(-.6, -.6, -.5), mR=.6, dR=V(.2, -.35, .92), nR=V(.2, .9, .2), gR=GRIPS["clasp"].copy(), hL=V(.05 - .12 * g, .245, .79 + .03 * abs(g)))
def stand_big(P, c): _breathe(P, c, .5); P["hro"] = P["hro"] + V(12, 8, 0); q = _nopel(P); P.update(abs=1., hL=V(.02, .235, .745), eL=V(-.5, .8, -.2), mL=.6, dL=V(.25, .25, -.95), nL=V(.2, -.9, 0), gL=GRIPS["clasp"].copy(), hR=V(.06, -.245, .78))
def stand_small(P, c): _breathe(P, c, .5); P["hro"] = P["hro"] + V(-12, -9, 0); P.update(abs=1., hR=V(.02 / c.k, -.185 / c.k, .755 / c.k), eR=V(-.6, -.6, -.5), mR=.6, dR=V(.2, -.35, .92), nR=V(.2, .9, .2), gR=GRIPS["clasp"].copy(), hL=V(.06, .245, .78))
def _nopel(P): return P
def _bind(P): P.update(bound=1., hL=V(.235, .040, .965), hR=V(.235, -.040, .965), eL=V(-.6, .8, 0), eR=V(-.6, -.8, 0), mL=.8, mR=.8, dL=V(.75, -.25, -.55), dR=V(.75, .25, -.55), nL=V(.1, -1, 0), nR=V(.1, 1, 0), gL=GRIPS["relax"] * 1.5, gR=GRIPS["relax"] * 1.5)
def bound_stand(P, c): _breathe(P, c, .6); P["cro"] = P["cro"] + V(0, 10, 0); P["hro"] = P["hro"] + V(0, 15, 0); _bind(P)
def bound_walk(P, c): g = _gait(P, c, "bound_walk"); P["prot"] = P["prot"] * .5 + V(0, 3, 0); P["cro"] = P["cro"] * .3 + V(0, 11, 0); P["hro"] = V(-2 * g, 16, 0); _bind(P)


POSES = {k: v for k, v in list(globals().items()) if k in "stand still wait talk listen bow startled look_up look_past turn_back sit sit_table sit_ground kneel kneel_well show_paper hand_out ride walk hurry kid_walk lead led stand_big stand_small bound_stand bound_walk".split()}
CLIPS = tuple(k for k in POSES if k not in ("show_paper",))
CALM = ("still", "wait", "talk", "listen", "look_past", "look_up", "startled", "turn_back", "sit", "sit_ground", "kneel", "stand", "bow")
HANDSFREE = ("sit", "sit_table", "sit_ground", "kneel", "kneel_well", "ride")


def lerp(p, q, t): return {k: p.get(k, q.get(k)) * (1 - t) + q.get(k, p.get(k)) * t for k in {**p, **q}}
def blend(keys, f, make):
    """keys [(frame, pose[, blend frames])] -> pose at f; make(name, frames since it began) builds one pose."""
    keys = [(k[0], k[1], k[2] if len(k) > 2 else 16) for k in keys]; P = make(keys[0][1], f - keys[0][0])
    for a, name, b in keys[1:]:
        t = ss((f - a) / max(1, b))
        if t > 0: P = lerp(P, make(name, f - a), t) if t < 1 else make(name, f - a)
    return P


# ------------------------------------------------------------------ hook into build_soldiers
_cur = {}
S_pose, S_held, S_look, S_hat, S_man, S_gait = S.pose, S.held, S.look, S.hat, S.man, S.gait
_clips = {}                    # one-shot clips made by timeline()


def _spec(kind, v): return FOLK[kind][v]
def _make(act, f, k=1., free=True, P=None, seed=0): P = hbase() if P is None else P; POSES[act](P, Ctx(f, WALKS.get(act, (LOOP,))[0], k, free, seed)); return P


def _pose2(kind, v, act, f):
    if kind == "cast": return _cur["P"]
    mine = kind in FOLK
    if act not in POSES and act not in _clips: return S_pose(kind, v, act, f) if not mine else {**hbase(), **S_pose("gunner", 0, act, f)}
    k = _spec(kind, v)["k"] if mine else 1.
    def make(name, g):
        P = hbase()
        if not mine: P.update(S_pose(kind, v, "idle", 0)); P["cro"], P["hro"], P["prot"], P["pel"] = V(0, 0, 0), V(0, 0, 0), V(0, 0, 0), V(0, 0, 0)
        if name not in POSES: raise ValueError(f"pose {name!r}: choose from {tuple(POSES)}")
        return _make(name, g, k, mine or name in HANDSFREE, P)
    return blend(_clips[act], f, make) if act in _clips else make(act, f)


def _held2(kind, v, act):
    if kind == "cast" or kind in FOLK: return None, None
    if act in _clips: return (None, None) if any(k[1] in HANDSFREE for k in _clips[act]) else S_held(kind, v, "idle")
    if act in POSES: return (None, None) if act in HANDSFREE else S_held(kind, v, "idle")
    return S_held(kind, v, act)


def _look2(kind, v): return _cur["K"] if kind == "cast" else _spec(kind, v)["K"] if kind in FOLK else S_look(kind, v)
def _hat2(F, h, R, at, q, K):
    if h == "cast": F.mute = False; return
    return S_hat(F, h, R, at, q, K)


def _man2(F, kind, v, act, f):
    if kind not in FOLK: return S_man(F, kind, v, act, f)
    spec = _spec(kind, v); P = _pose2(kind, v, act, f); H = HFig(F.q, F.topo, 1, None, {SKIN: 0, EYE: 0, HAIRM: 0}); a = 2 * PI * (f % LOOP) / LOOP; P["breath"] = math.sin(a); person(H, spec, P, act, f, 0., False)
    F.v, F.n, F.f, F.uv, F.mat, F.flat, F.col, F.pat = [np.concatenate(H.v) * spec["k"]], H.n, H.f, H.uv, H.mat, H.flat, H.col, H.pat; return P


S.pose, S.held, S.look, S.hat, S.man = _pose2, _held2, _look2, _hat2, _man2
for _k, _v in FOLK.items(): S.KINDS[_k] = len(_v); S.ONLY[_k] = CLIPS; S.PALETTE[_k] = [s["dye"] for s in _v] + (WOOL if _k == "villager" else [])
for _k in ("torchbearer", "miner", "woman", "engineer"): S.ONLY[_k] = tuple(S.ONLY[_k]) + CALM
for _a in CLIPS: S.FRAMES[_a] = WALKS.get(_a, (LOOP,))[0]
for _a, (_n, _s) in WALKS.items(): S.SPEED[_a] = _s
S.ACTIONS = tuple(S.ACTIONS) + tuple(a for a in CALM if a not in S.ACTIONS)


def spawn(coll, kind, clip, loc, heading=90, phase=0, variant=0, palette=None, **kw):
    """S.spawn, but each villager wears the colours of his own variant unless palette is given."""
    return S.spawn(coll, kind, clip, loc, heading, phase, variant, (variant if kind in FOLK else None) if palette is None else palette, **kw)


def timeline(name, F, keys, kinds=()):
    """One-shot clip of F frames for S.spawn / S.crowd. keys as for hero(acts=...). It ends on its last pose; extra 40 frames cover staggered phases."""
    _clips[name] = keys; S.FRAMES[name] = F + 40
    if name not in S.ACTIONS: S.ACTIONS = S.ACTIONS + (name,)
    for k in S.ONLY:
        if name not in S.ONLY[k]: S.ONLY[k] = tuple(S.ONLY[k]) + (name,)
    return name


def radu_back(coll, loc, heading, clip="still", phase=0): return spawn(coll, "radu", clip, loc, heading, phase, 0)


PAIR_GAP = .42
def hand_in_hand(coll, loc, heading, clip="lead", big=("princeling", 0), small=("princeling", 1), phase=0, start=1):
    """Two figures side by side, the small one on the left, hands joined. clip "lead" (walks 0.80 m/s) or "stand_pair"."""
    h = math.radians(heading); x, y = loc[0] - math.sin(h) * PAIR_GAP, loc[1] + math.cos(h) * PAIR_GAP; z = loc[2] if len(loc) > 2 else 0.; a, b = ("lead", "led") if clip == "lead" else ("stand_big", "stand_small")
    return [spawn(coll, big[0], a, (loc[0], loc[1], z), heading, phase, big[1], start=start), spawn(coll, small[0], b, (x, y, z), heading, phase, small[1], start=start)]


# ------------------------------------------------------------------ materials of the heroes
def hero_materials():
    if "cast_skin" in bpy.data.materials: return S.materials() + [bpy.data.materials[k] for k in ("cast_skin", "cast_eye", "cast_hair")]
    def attr(n): return n("ShaderNodeAttribute", props=dict(attribute_name="paint")).outputs["Color"]
    def out(n, b): n("ShaderNodeOutputMaterial", Surface=b.outputs[0])
    m1, n = kit._start("cast_skin"); uv = n("ShaderNodeUVMap").outputs[0]; big = n("ShaderNodeTexNoise", Vector=uv, Scale=55., Detail=4.).outputs[0]; pore = n("ShaderNodeTexNoise", Vector=uv, Scale=620., Detail=2.).outputs[0]
    c = n.mix(1., attr(n), n.mix(n.ramp(big, .32, .68), (.88, .82, .80, 1), (1.10, 1.09, 1.08, 1)), "MULTIPLY"); ln = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=uv, Scale=(45., 260., 1.)).outputs[0], Scale=1., Detail=3.).outputs[0]; nr = n("ShaderNodeBump", Strength=.42, Distance=.0011, Height=n.math("ADD", n.math("MULTIPLY", pore, .8), n.math("ADD", big, n.math("MULTIPLY", ln, .7)))).outputs[0]
    b = n("ShaderNodeBsdfPrincipled", Base_Color=c, Specular_IOR_Level=.32, Roughness=n.math("ADD", .50, n.math("MULTIPLY", pore, .20)), Normal=nr, Subsurface_Weight=.10, Subsurface_Radius=(1., .35, .18), Subsurface_Scale=.008); out(n, b)
    m2, n = kit._start("cast_eye"); b = n("ShaderNodeBsdfPrincipled", Base_Color=attr(n), Roughness=.07, Coat_Weight=.6, Coat_Roughness=.03); out(n, b)
    m3, n = kit._start("cast_hair"); uv = n("ShaderNodeUVMap").outputs[0]; st = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=uv, Scale=(520., 14., 1.)).outputs[0], Scale=1., Detail=3.).outputs[0]
    c = n.mix(1., attr(n), n.mix(n.ramp(st, .35, .68), (.45, .42, .40, 1), (1.7, 1.6, 1.5, 1)), "MULTIPLY"); b = n("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=.74, Specular_IOR_Level=.12, Normal=n("ShaderNodeBump", Strength=.5, Distance=.002, Height=st).outputs[0]); out(n, b)
    return S.materials() + [m1, m2, m3]


# ------------------------------------------------------------------ heroes: evaluated on every frame
_live = []
def _tick(scene, *a):
    for h in list(_live):
        try: h.update(scene.frame_current)
        except ReferenceError: _live.remove(h)


def _track(keys, f, n):
    """Eased values at f: Hermite through the keys, flat at the ends and at turning points, so nothing jumps or overshoots."""
    K = [(k[0], np.array([*k[1:], *[0.] * (n - len(k) + 1)], float)) for k in keys]
    if f <= K[0][0]: return K[0][1]
    if f >= K[-1][0]: return K[-1][1]
    i = max(j for j in range(len(K)) if K[j][0] <= f); (a, p), (b, q) = K[i], K[i + 1]; u = (f - a) / (b - a)
    def slope(j):
        if j in (0, len(K) - 1): return np.zeros(n)
        l, r = (K[j][1] - K[j - 1][1]) / (K[j][0] - K[j - 1][0]), (K[j + 1][1] - K[j][1]) / (K[j + 1][0] - K[j][0]); return np.where(l * r > 0, 2 * l * r / (l + r + 1e-12 * np.sign(l + r + 1e-30)), 0)
    return (2 * u ** 3 - 3 * u * u + 1) * p + (u ** 3 - 2 * u * u + u) * (b - a) * slope(i) + (3 * u * u - 2 * u ** 3) * q + (u ** 3 - u * u) * (b - a) * slope(i + 1)


def _object(name, coll, F):
    """Mesh object from a finished HFig; its vertices are replaced on every frame by the handler."""
    v = np.concatenate(F.v); me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], F.f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([c for u in F.uv for p in u for c in p], np.float32))
    for m in hero_materials(): me.materials.append(m)
    me.polygons.foreach_set("material_index", F.mat); me.color_attributes.new("paint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(F.col).astype(np.float32).ravel()); me.attributes.new("pat", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(F.pat)); me.shade_smooth()
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    if _tick not in bpy.app.handlers.frame_change_post: _live.clear(); bpy.app.handlers.frame_change_post.append(_tick)
    return ob, len(v)


class HandsClose:
    """A child's hand held up and a bigger hand that takes it (frames take[0] to take[1]). Local axes: +x towards the camera, z up; 0.35 m high in all."""
    def __init__(s, coll, loc, heading, take, sway): s.take, s.sway = take, sway; s.ob, s.nv = _object("hands_close", coll, s.fig(1, True)); s.ob.location = loc; s.ob.rotation_euler.z = math.radians(heading); _live.append(s); s.update(bpy.context.scene.frame_current)
    def fig(s, f, topo=False):
        F = HFig(1., topo, 2, (GREEN, (.110, .030, .022))); k = ss((f - s.take[0]) / max(1, s.take[1] - s.take[0])); g = ss((f - s.take[0] - .55 * (s.take[1] - s.take[0])) / max(1, .7 * (s.take[1] - s.take[0]))); b = .003 * math.sin(f * .07) * s.sway; e = 1 - k
        sk = np.array(face("guard")["skin"]); o = V(0, b, b * .6)
        def arm(w, D, sc, slot): D = unit(D); X = unit(np.cross(D, V(1, 0, .01))); C = [w - D * t * sc for t in (.34, .25, .16, .08, .040, .034)]; F.loft(C, X, np.cross(D, X), np.array((.060, .056, .049, .043, .041, .036)) * sc, np.array((.056, .052, .046, .040, .038, .033)) * sc, 20, slot=slot, rip=(np.array((.05, .05, .06, .03, 0, 0)), 3, np.arange(6) * 1.1), caps=(False, True)); F.loft([w - D * t * sc for t in (.052, .046, .036, .031)], X, np.cross(D, X), np.array((.043, .046, .046, .041)) * sc, np.array((.040, .043, .043, .038)) * sc, 20, col=FUR, mat=HAIRM, caps=(False, False))
        D1 = V(.05, -.50, .86); w1 = V(.013, .034, -.052) + o + V(0, .010 * e, -.022 * e); arm(w1, D1, .70, 2); hand(F, w1, D1, V(-1, -.12, .05), -1, GRIPS["relax"] * (.8 * (1 - g)) + GRIPS["clasp"] * .85 * g, sk * (1.02, 1., .98), .70, 11)
        D2 = V(.02, .62 - .2 * e, -.78); w2 = V(-.017, -.030, .056) + o + V(-.01 * e, -.060 * e, .085 * e); arm(w2, D2, 1., 1); hand(F, w2, D2, V(1, .10, .10), 1, GRIPS["flat"] * (1 - g) + _g([(48, 52, 30), (52, 54, 32), (54, 56, 32), (56, 58, 34)], 2., (30, 74, 26, 20)) * g, sk, .98, 11); return F
    def update(s, f): s.ob.data.attributes["position"].data.foreach_set("vector", np.concatenate(s.fig(f).v).astype(np.float32).ravel()); s.ob.data.update()


def hands_close(coll, loc, heading=270, take=(10, 34), sway=1.): return HandsClose(coll, loc, heading, take, sway)


class Hero:
    def __init__(s, coll, who, loc, heading, acts, head, eyes, brow, talk, blinks, outfit, seed, hands, move, paper, lod):
        key = (who, outfit if who == "vlad" else None)
        if key not in HEROES: raise ValueError(f"hero {key}: choose from {list(HEROES)}")
        s.spec = HEROES[key]; s.who, s.loc, s.heading, s.acts, s.headk, s.eyesk, s.browk, s.talkk, s.hands, s.move, s.paper, s.fine, s.seed = who, V(*loc) if len(loc) > 2 else V(*loc, 0.), heading, acts, head, eyes, brow, talk, hands or {}, move, paper, lod == 0, seed
        r = random.Random(seed * 77 + 5); s.rng = r; s.bl = blinks; s.hold = None
        if blinks is None:
            t = r.randint(18, 60); s.bl = []
            while t < 4000: s.bl.append(t); t += r.randint(70, 150) if r.random() > .15 else 11
        s.jit = [(r.uniform(-1.6, 1.6), r.uniform(-.8, .8)) for _ in range(200)]; s.ob = None; s.cache = (None, None)
        s.ob, s.nv = _object("hero_" + who, coll, s._fig(1, True))
        _live.append(s); s.update(bpy.context.scene.frame_current)

    def blink(s, f):
        k = 0.
        for b in s.bl:
            if -1 < f - b < 8: k = max(k, float(np.interp(f - b, (0, 1, 2, 3, 4, 5, 7), (0, .55, 1., .95, .6, .28, 0))))
        return k

    def pose(s, f):
        P = blend(s.acts, f, lambda n, g: _make(n, f, s.spec["k"], True, None, s.seed)); t = f / 30
        
        for sd, g in s.hands.items():          # a grip name, or [(frame, name), ...]: blends over 22 frames
            g = [(1, g)] if isinstance(g, str) else g; q = GRIPS[g[0][1]].copy()
            for a, n in g[1:]: w = ss((f - a) / 22); q = q * (1 - w) + GRIPS[n] * w
            P["g" + sd] = q
        t = t if s.hold is None else min(t, s.hold / 30)            # hold = frame from which he does not breathe
        P["breath"] = math.sin(2 * PI * t / 3.6 + s.seed); h = _track(s.headk, f, 3); P["hro"] = P["hro"] + V(*h) + V(.7 * math.sin(t * .83 + s.seed), .5 * math.sin(t * 1.13 + 2), .3 * math.sin(t * .7)); P["cro"] = P["cro"] + V(h[0] * .12, 0, 0)
        e = [np.array([0., 0.])] + [np.array(k[1:3], float) for k in s.eyesk]; i = sum(f >= k[0] for k in s.eyesk); cur = e[i]
        if i > 1: d = ss((f - s.eyesk[i - 1][0]) / 4); cur = e[i - 1] * (1 - d) + cur * d
        j = (f + 13 * s.seed) / 38; a = int(j); d = ss((j - a) * 38 / 3); jt = np.array(s.jit[a % 200]) * (1 - d) + np.array(s.jit[(a + 1) % 200]) * d; P["eyes"] = tuple(np.clip(cur + jt, (-34, -22), (34, 24))); P["blink"] = s.blink(f); P["brow"] = float(_track(s.browk, f, 1)[0]); P["jaw"] = 0.
        for a, b in s.talkk or ():
            if a <= f <= b: P["jaw"] = max(0., 3.6 + 3.2 * math.sin(f * .83) + 2.2 * math.sin(f * 1.37 + 1)) * min(1, (f - a) / 4, (b - f) / 4); P["hro"] = P["hro"] + V(0, 1.6 * math.sin(f * .21), 0)
        if s.paper: k = ss((f - s.paper[0]) / max(1, s.paper[1] - s.paper[0])); Q = hbase(); show_paper(Q, Ctx(f, LOOP), k); P.update({x: Q[x] for x in ("hL", "hR", "dL", "dR", "nL", "nR", "mL", "mR", "gL", "gR", "eL", "eR", "paper")})
        elif "paper" in P: P["paper"] = 1.
        return P

    def root(s, f):
        if s.move: x, y, z, h = _track([(k[0], *k[1:4], k[4] if len(k) > 4 else s.heading) for k in s.move], f, 4); return V(x, y, z), h
        d = 0.; g = 1
        if any(a[1] in WALKS for a in s.acts):
            for g in range(1, int(f)):
                v = 0.
                for i, a in enumerate(s.acts): b = a[2] if len(a) > 2 else 16; w = 1. if i == 0 else ss((g - a[0]) / max(1, b)); v = v * (1 - w) + (WALKS[a[1]][1] if a[1] in WALKS else 0.) * w
                d += v / 30
        h = math.radians(s.heading); return s.loc + V(math.cos(h), math.sin(h), 0) * d, s.heading

    def _fig(s, f, topo=False):
        F = HFig(1., topo, 2 if s.fine else 1, s.spec["dye"]); s.fr = person(F, s.spec, s.pose(f), "idle", 0, f / 30, True); return F

    def update(s, f):
        F = s._fig(f); v = np.concatenate(F.v) * s.spec["k"]
        if len(v) != s.nv: raise RuntimeError(f"{s.who}: topology changed at frame {f}")
        p, h = s.root(f); s.ob.data.attributes["position"].data.foreach_set("vector", v.astype(np.float32).ravel()); s.ob.data.update(); s.ob.location = p; s.ob.rotation_euler.z = math.radians(h)

    def _world(s, q, f): p, h = s.root(f); a = math.radians(h); q = q * s.spec["k"]; return V(p[0] + q[0] * math.cos(a) - q[1] * math.sin(a), p[1] + q[0] * math.sin(a) + q[1] * math.cos(a), p[2] + q[2])
    def head_at(s, f): s._fig(f); return s._world(s.fr["H"], f)
    def eye_at(s, f): s._fig(f); return s._world(sum(s.fr["eyes"]) / 2, f)
    def hand_at(s, sd, f): s._fig(f); w, D, N = s.fr["hand"][sd]; return s._world(w + D * .06, f)


def hero(coll, who, loc, heading=90, acts=((1, "stand"),), head=((1, 0, 0),), eyes=((1, 0, 0),), brow=((1, 0.),), talk=None, blinks=None, outfit=None, seed=0, hands=None, move=None, paper=None, lod=0):
    """See the module docstring. move = [(frame, x, y, z[, heading])] carries the figure (walk clips travel by themselves without it). paper = (first, last) frame of unrolling a sheet held in both hands."""
    return Hero(coll, who, loc, heading, list(acts), list(head), list(eyes), list(brow), talk, blinks, (outfit or "court") if who == "vlad" else None, seed, hands, move, paper, lod)


# ------------------------------------------------------------------ soft figure shadows on a wall
def _figure_tris(kind, v, act, f, loc, heading):
    F = S.Fig(1.); S.man(F, kind, v, act, f); P = np.concatenate(F.v); a = math.radians(heading); x = P[:, 0] * math.cos(a) - P[:, 1] * math.sin(a) + loc[0]; y = P[:, 0] * math.sin(a) + P[:, 1] * math.cos(a) + loc[1]; return np.stack([x, y, P[:, 2] + loc[2]], 1), F.f


def wall_shadow(coll, center, normal, width=1.6, height=1.5, figs=None, fade=((1, 0.), (30, .8)), blur=5, res=420, size=1., name="wall_shadow"):
    """Shadow of figures seen side by side, painted on a thin card 6 mm in front of a wall. center = middle of the bottom edge, normal = out of the wall.
    size scales the figures. figs: [(kind, variant, clip, frame, sideways m, heading)] (default: the two princes hand in hand). fade: (frame, strength 0..1). The card multiplies what is behind it: it only darkens."""
    figs = figs or [("princeling", 0, "stand_big", 10, -.21, 90), ("princeling", 1, "stand_small", 10, .21, 90)]
    h = int(res * height / width); M = np.zeros((h, res), np.float32)
    for kind, v, act, f, side, hd in figs:
        P, faces = _figure_tris(kind, v, act, f, (0, 0, 0), hd - 90); P = P * size; X = (width / 2 - (P[:, 1] + side * size)) / width * res; Y = P[:, 2] / height * h
        for fc in faces:
            fc = list(fc)
            for i in range(1, len(fc) - 1):
                a, b, c = fc[0], fc[i], fc[i + 1]; x0, x1 = min(X[a], X[b], X[c]), max(X[a], X[b], X[c]); y0, y1 = min(Y[a], Y[b], Y[c]), max(Y[a], Y[b], Y[c]); ix = np.arange(max(0, int(x0)), min(res - 1, int(x1) + 1) + 1); iy = np.arange(max(0, int(y0)), min(h - 1, int(y1) + 1) + 1)
                if not len(ix) or not len(iy): continue
                gx, gy = np.meshgrid(ix, iy); e = [(X[q] - X[p]) * (gy - Y[p]) - (Y[q] - Y[p]) * (gx - X[p]) for p, q in ((a, b), (b, c), (c, a))]; k = (e[0] >= -1) & (e[1] >= -1) & (e[2] >= -1) | (e[0] <= 1) & (e[1] <= 1) & (e[2] <= 1); M[gy[k], gx[k]] = 1
    for _ in range(3):
        for ax in (0, 1): M = sum(np.roll(M, i, ax) for i in range(-blur, blur + 1)) / (2 * blur + 1)
    gx, gy = np.meshgrid(np.linspace(0, 1, res), np.linspace(0, height, h)); M = M * sm(gx / .06) * sm((1 - gx) / .06) * sm((height - gy) / .05) * sm(gy / (.42 * size))      # no card edge, and the feet fade out
    im = bpy.data.images.new(name, res, h, float_buffer=True); im.colorspace_settings.name = "Non-Color"; px = np.ones((h, res, 4), np.float32); px[..., :3] = M[..., None]; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    m = bpy.data.materials.new(name); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m); t = n("ShaderNodeTexImage", Vector=n("ShaderNodeUVMap").outputs[0], props=dict(image=im, extension="EXTEND")).outputs[0]
    val = n("ShaderNodeValue"); 
    for f, k in fade: val.outputs[0].default_value = k; val.outputs[0].keyframe_insert("default_value", frame=f)
    d = n.math("SUBTRACT", 1., n.math("MULTIPLY", t, val.outputs[0])); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfTransparent", Color=n("ShaderNodeCombineColor", i0=d, i1=d, i2=d).outputs[0]).outputs[0])
    N = unit(V(*normal)); T = unit(np.cross(V(0, 0, 1), N)); c = V(*center) + N * .006; me = bpy.data.meshes.new(name); me.from_pydata([tuple(c + T * a * width / 2 + V(0, 0, b * height)) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m)
    o = bpy.data.objects.new(name, me); o.visible_shadow = False; coll.objects.link(o); return o


# ------------------------------------------------------------------ previews:  run_blender.py blender/build_cast.py face|heads|hands|folk|poses|s14 ...
def _room(col=(.20, .15, .105), y=1.7, floor=True):
    kit.reset(); S._lib.clear(); S._parts.clear(); _live.clear(); c = kit.collection("cast"); m = kit.Mesh(); m.box(-8, 8, y, y + .3, -.1, 5); m.obj("wall", [kit.mat_plain("plaster", col, .92, .22, 2.2, bump=.5)], c)
    if floor: g = kit.Mesh(); g.box(-8, 8, -9, y, -.2, 0); g.obj("floor", [kit.mat_plain("floor", (.10, .065, .04), .8, .3, 3.)], c)
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.30, .42, .75, 1); b.inputs[1].default_value = .035; bpy.context.scene.render.fps = 30; return c


def lamp(c, loc, target, power, size=.35, color=(1., .62, .32), shadow=True):
    l = bpy.data.lights.new("lamp", "AREA"); l.energy = power; l.size = size; l.color = color; l.use_shadow = shadow; o = bpy.data.objects.new("lamp", l); c.objects.link(o); o.location = loc; o.rotation_euler = (S_vec(target) - S_vec(loc)).to_track_quat("-Z", "Y").to_euler(); return o


def S_vec(p): return kit.Vector([float(x) for x in p])


def _shot(name, f=1, w=960, h=540, n=12, exp=.4):
    import shotlib; bpy.context.scene.frame_set(f); shotlib._eevee(); kit.render(name, w, h, n, exp)


def _face(who="vlad", outfit=None, n=3):
    c = _room(); t = time.time(); h = hero(c, who, (0, 0, 0), 270, [(1, "stand")], outfit=outfit, blinks=[40]); print("BUILD", who, round(time.time() - t, 1), "verts", h.nv); p = h.eye_at(1); lamp(c, (-1.3, -1.7, 2.1), p, 34); lamp(c, (1.6, .9, 2.0), p, 12, .5, (.45, .60, 1.), False)
    for i, (dx, dy) in list(enumerate(((.95, -1.15), (0, -1.5), (1.45, -.1))))[:int(n)]: kit.camera((p[0] + dx, p[1] + dy, p[2] + .02), (p[0], p[1] + .02, p[2] - .05), 85, f"c{i}"); _shot(f"cast/_{who}{'_' + outfit if outfit else ''}_{i}", 1, 720, 720)


def s14_scene(c, F=296, fade=None):
    """Test version of s14 in the hall of build_court: Vlad in his chair, head a little lowered, listening; for a moment the two boys of s05/s07 as shadows on the wall behind him."""
    import build_court as B, shotlib
    st = B.hall(c, light="candles"); x, y, z = st["prince"]; a, b = fade or (int(F * .34), int(F * .80))
    for o in list(c.objects):                                                                          # one shadow-casting key; the room falls back
        if o.type != "LIGHT": continue
        o.data.use_shadow = False; o.hide_render = True
    h = hero(c, "vlad", (x, y, z + .015), -90, [(1, "sit")], head=[(1, -6, 6), (int(F * .45), 4, 9), (F, 12, 6)], eyes=[(1, -8, -3), (int(F * .30), -3, -5), (int(F * .52), 8, -7), (int(F * .74), 16, -4)], brow=[(1, .1), (int(F * .5), -.35), (F, -.2)], blinks=[34, 118, 214, 226], seed=3)
    wall_shadow(c, (-.19, st["wall_y"], .86), (0, -1, 0), 1.10, 1.02, size=.64, fade=((1, 0.), (a, 0.), (a + 45, .85), (b, .85), (min(F, b + 45), 0.)), blur=4)
    e = h.eye_at(1); k = lamp(c, e + V(-1.45, -.75, .40), e + V(0, 0, -.10), 1, .2); s_ = bpy.data.lights.new("key", "SPOT"); s_.energy = 165; s_.color = (1., .62, .32); s_.shadow_soft_size = .09; s_.spot_size = math.radians(44); s_.spot_blend = .7; k.data = s_      # a spot: the wall behind stays dark
    lamp(c, (.35, 20.75, 2.75), (.12, 22, 1.45), 2.2, .3, (1., .60, .30), False); lamp(c, e + V(.95, 1.15, .75), e + V(0, 0, .02), 26, .5, (.50, .66, 1.), False); lamp(c, e + V(.42, -1.95, .42), e, 3.2, .16, (1., .72, .48), False)      # small and near the lens: the point of light in both eyes
    shotlib.cam_move([(1, e + V(1.36, -2.02, .10), e + V(.22, .15, -.108)), (F, e + V(1.20, -1.78, .08), e + V(.20, .13, -.098))], 74); return h, st["exp"]      # no B.air(): its candle glows would hang between the lens and the face


def _s14(mode="still"):
    import shotlib; kit.reset(); S._lib.clear(); S._parts.clear(); _live.clear(); c = kit.collection("cast"); bpy.context.scene.render.fps = 30; F = 296; h, ex = s14_scene(c, F)
    if mode == "still": _shot("cast/_s14a", 40, 960, 540, exp=ex); _shot("cast/_s14b", 170, 960, 540, exp=ex)
    if mode == "final": _shot("cast/_warm", 169, 960, 540, 4, exp=ex); _shot("cast_s14_test_1080", 170, 1920, 1080, 12, exp=ex); _shot("cast/_s14_2nd", 171, 1920, 1080, 12, exp=ex)
    if mode == "low":
        os.makedirs(os.path.join(kit.EP, "out", "low", "cast_s14"), exist_ok=True)
        for k, f in enumerate(range(1, F + 1, 3)): _shot(f"../out/low/cast_s14/{k + 1:04d}", f, 480, 270, 5, exp=ex)


def _views():
    """Vlad from the front, three-quarter and in profile, 2.5 m."""
    for nm, hd in (("front", 270), ("three", 232), ("side", 182)):
        c = _room((.09, .062, .042)); h = hero(c, "vlad", (0, 0, 0), hd, [(1, "still")], head=[(1, 0, 4)], eyes=[(1, 0, -3)], blinks=[]); p = h.eye_at(1); p = V(0, p[1] if nm != "side" else 0, p[2]); lamp(c, p + V(-1.25, -1.35, .40), p, 80, .2); lamp(c, p + V(.8, 1.0, .7), p, 24, .5, (.50, .66, 1.), False); lamp(c, p + V(.35, -1.9, .4), p, 3, .16, (1., .72, .48), False); lamp(c, p + V(.2, .9, .7), p + V(-.4, 1.7, -.2), 9, .5, (1., .66, .38), False)
        kit.camera(p + V(0, -2.5, .02), p + V(0, 0, -.075), 170); _shot(f"cast/_w_{nm}", 1, 640, 640)


def _versions(*names):
    """Versions of Vlad's head side by side: same light, 2.5 m."""
    keep = HEROES["vlad", "court"]
    for v in names or ("vlad_a", "vlad_b", "vlad_c"):
        HEROES["vlad", "court"] = dict(keep, face=v); c = _room((.09, .062, .042)); h = hero(c, "vlad", (0, 0, 0), 288, [(1, "still")], head=[(1, 0, 5)], eyes=[(1, 10, -4)], blinks=[]); p = h.eye_at(1)
        lamp(c, p + V(-1.05, -1.65, .36), p, 44, .22); lamp(c, p + V(1.3, .8, .5), p, 9, .5, (.45, .60, 1.), False); lamp(c, p + V(.2, .9, .7), p + V(-.4, 1.7, -.2), 9, .5, (1., .66, .38), False); kit.camera(p + V(.75, -2.38, .04), p + V(0, 0, -.075), 170); _shot(f"cast/_v_{v}", 1, 640, 640)
    HEROES["vlad", "court"] = keep


def _portraits(who="vlad:cloak_cap,janissary,old_villager,prisoner,mahmud,guard,azap", *more):
    """Three-quarter close portraits at 1.9 m, warm key from the left."""
    for w in (who.split(",") if not more else (who, *more)):
        w, _, fit = w.partition(":"); c = _room(); h = hero(c, w, (0, 0, 0), 292, [(1, "bound_stand" if w == "prisoner" else "still")], head=[(1, 0, -14 if w == "prisoner" else 0)], blinks=[], outfit=fit or None); p = h.eye_at(1); lamp(c, p + V(-1.1, -1.35, .30), p, 34, .25); lamp(c, p + V(1.3, .8, .5), p, 10, .5, (.45, .60, 1.), False); lamp(c, p + V(.2, .9, .7), p + V(-.4, 1.7, -.2), 9, .5, (1., .66, .38), False)
        kit.camera(p + V(.0, -1.9, .02), p + V(.0, 0, -.075), 95); _shot(f"cast/_p_{w}{fit}", 1, 640, 640)


def _handshots():
    c = _room(); a = hero(c, "mahmud", (0, 0, 0), 270, [(1, "stand")], paper=(-30, -1)); b = hero(c, "vlad", (1.6, 0, 0), 270, [(1, "sit_table")]); m = kit.Mesh(); m.box(.9, 2.3, -1.0, -.17, .69, .74); m.obj("table", [kit.mat_wood("tw", (.10, .05, .025), 0)], c); hands_close(c, (3.1, -.2, 1.1), 270, (1, 20))
    for i, (p, q, l) in enumerate(((a.hand_at("R", 1), (.35, -1.0, .18), 60), (b.hand_at("R", 1), (.25, -1.0, .42), 60), (V(3.1, -.2, 1.1), (.12, -1.05, .1), 75))): k = [lamp(c, p + V(-.9, -.8, .8), p, 14, .2), lamp(c, p + V(.9, .3, .5), p, 5, .4, (.45, .60, 1.), False)]; kit.camera(p + V(*q), p, l, f"h{i}"); _shot(f"cast/_hands{i}", 40, 640, 480); [bpy.data.objects.remove(o) for o in k]


def _folk():
    c = _room(y=3.2); row = [("villager", i, "wait" if i % 2 else "still") for i in range(8)] + [("princeling", 0, "stand"), ("princeling", 1, "stand")]; row2 = [("boyar", 0, "still"), ("boyar", 1, "listen"), ("boyar", 2, "talk"), ("envoy", 0, "bow"), ("envoy", 1, "talk"), ("spy", 0, "still"), ("radu", 0, "still"), ("prisoner", 0, "bound_stand"), ("prisoner", 1, "bound_stand"), ("vlad_far", 0, "still"), ("vlad_far", 1, "still")]
    t = time.time()
    for R, y, s in ((row, 1.4, 0), (row2, -1.0, -.4)):
        for i, (k, v, a) in enumerate(R): spawn(c, k, a, ((i - len(R) / 2 + .5) * 1.0, y, 0), 270 + (130 if k == "radu" else (i % 3 - 1) * 22), i * 9, v)
    print("FOLK", round(time.time() - t, 1)); lamp(c, (-5, -6, 5), (0, 0, 1), 900, 1.2); lamp(c, (6, 0, 4), (0, 0, 1), 160, 2., (.45, .60, 1.), False); kit.camera((0, -13, 2.6), (0, 0, .95), 38); _shot("cast/_folk", 1, 1600, 620)


def _poses():
    L = [("villager", 7, "sit"), ("villager", 3, "sit_ground"), ("villager", 0, "kneel_well"), ("villager", 1, "kneel"), ("villager", 5, "startled"), ("villager", 3, "startled"), ("envoy", 0, "bow"), ("villager", 0, "talk"), ("villager", 7, "listen"), ("villager", 3, "look_up"), ("prisoner", 1, "bound_walk"), ("villager", 0, "hurry"), ("janissary", 0, "still"), ("azap", 1, "startled"), ("azap", 0, "sit_ground"), ("janissary", 2, "sit"), ("villager", 0, "turn_back")]
    c = _room(y=3.2)
    for i, (k, v, a) in enumerate(L): r_ = i // 9; spawn(c, k, a, ((i % 9 - 4) * 1.15, 1.2 - 2.4 * r_, 0), 300, 7 * i, v, travel=False)
    for i, a in enumerate(("lead", "stand_pair")): hand_in_hand(c, (3.6 + i * 1.3, -1.2, 0), 290, a)
    lamp(c, (-5, -6, 5), (0, 0, 1), 2600, 1.2); lamp(c, (6, 0, 4), (0, 0, 1), 160, 2., (.45, .60, 1.), False); kit.camera((0, -13, 2.9), (0, -.1, .85), 38); _shot("cast/_poses", 1, 1600, 620)


def _check():
    """Numbers: limb stretch per pose, topology, biggest hand and foot step per frame in every blend between two poses."""
    for a in POSES:
        S.STRETCH[0] = 0.
        for k in (1., .66):
            for f in range(0, LOOP, 6): F = HFig(1., False, 1, (GREEN, GREEN)); person(F, dict(HEROES["vlad", "court"], k=k), _make(a, f, k), "idle", 0, 0., False)
        print("STRETCH", a, round(S.STRETCH[0], 3))


if __name__ == "__main__":
    sys.modules["build_cast"] = sys.modules["__main__"]; import build_court      # one copy of this module; build_court sets the shape of the two boys
    os.makedirs(os.path.join(kit.EP, "review", "cast"), exist_ok=True)
    for a in sys.argv[sys.argv.index("--") + 1:]:
        n, _, o = a.partition("="); globals()["_" + n](*[x for x in o.split(",") if x])
