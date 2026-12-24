"""LF03 soldiers: posed, lofted 1.70 m figures baked to shared mesh poses and instanced by geometry nodes.

    import build_soldiers as S
    S.build_library([("janissary", "march")])                        # optional, everything is baked on demand
    S.spawn(coll, "janissary", "idle", (0, 0, 0), heading=90, phase=0)
    S.crowd(coll, "azap", "run", (x0, y0, x1, y1), 200, seed=1, heading=90, ground=lambda x, y: z)
    S.crowd(coll, "azap", "march", [(x, y), (x, y), ...], 80, seed=2)   # a list of 2+ points is a path
    S.crowd(coll, "azap", "climb", [(x, y, z), ...], 12, heading=90)    # list of ladder feet, see ladder()

heading: degrees counter-clockwise from +X (90 = towards the city). The clock is the scene frame at 30 fps.
march, run, haul and climb travel by themselves at SPEED[action]; pass travel=False to stay on the spot.

HOW IT MOVES CHEAPLY: every frame of every clip is one mesh; poses of a clip share topology, UVs and paint, so a
pose costs 12 bytes per vertex. A crowd is ONE object: a point per man, whose node group picks the pose mesh for
the current frame. No armatures, no frame handlers, nothing to register in the render script.

SOURCES (figures are reconstructions; most dress is "typical for the period", not documented man by man)
 [P]  E. Pears, The Destruction of the Greek Empire (1903), Gutenberg 58119, from Tetaldi, Leonard, Philelphus, La
      Brocquiere: ordinary Turk = wooden shield + scimitar; under 1/4 had mail and quilted jacks; some iron helmets;
      Janissaries = bows, small wooden shields, long lance or scimitar; "uniformity was not even attempted"; both sides
      used arquebuses; 400 Genoese cuirassiers; 2,000 scaling ladders.
 [BM] British Museum 1895,0915.974, Bellini circle, 1479-81: Janissary in a tall hat with the top folded over.
 [Z]  Battle of Zonchio print, c.1499: Janissaries in white bork, green and red coats.
 [BY] Tetragrammatic cross, the Palaiologan "customary imperial banner" (pseudo-Kodinos); gold on red; letters set with
      their spines to the cross as on the relief in the Istanbul Archaeological Museum. DISPUTED: betas or firesteels.
 [OT] Tugh (horsetail) before and beside flags; red for early banners (Babinger). DISPUTED: any 1453 emblem, so the
      Ottoman cloth is left plain red.
 [MET] Met Museum: Italian 15th c. sallet, brigandine c.1450, crossbow c.1460.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math, random, time
import numpy as np
import bpy
import kit

FPS = 30
PI = math.pi
FRAMES = dict(idle=72, march=32, run=22, attack=40, shoot=90, haul=40, climb=40, fall=46, carry=22, throw=48, wounded=36, aid=36)
SPEED = dict(march=1.15, run=3.3, haul=0.6, climb=0.45, carry=2.6, wounded=0.8, aid=0.8)       # m/s. Climb = two 0.30 m rungs per 40 frames
LADDER_LEAN = 72.0            # degrees from horizontal, assumed
RUNG = 0.30                   # assumed
CARRY_Z, THROW_AT = 1.40, 21       # carry: height of the ladder; throw: frame of the clip at which the stone leaves the hands
ROPE_Z, ROPE_SIDE = 0.98, 0.30     # haul: the rope runs at this height, 0.30 m to the man's left
UL, FA, LG = 0.285, 0.325, 0.435   # upper arm, forearm + fist, thigh = shin (1.70 m man)
REST = 0.955                  # pelvis height
KINDS = dict(janissary=3, azap=3, gunner=2, byzantine=3, genoese=3, ottoman_standard=2, byzantine_standard=2, torchbearer=2, miner=2, woman=2, engineer=1)
ACTIONS = tuple(FRAMES)

# ------------------------------------------------------------------ colours (linear)
SKIN = (.36, .19, .115); HAIR = (.030, .018, .012); FELT = (.52, .48, .39); LEATHER = (.10, .045, .02)
WOOD = (.135, .080, .042); GOLD = (.42, .25, .065); STEEL = (.36, .365, .38); MAILC = (.115, .115, .115); IRON = (.16, .155, .15)
LINEN = (.36, .31, .22); REDCAP = (.155, .024, .017); BLACK = (.02, .018, .016); FLETCH = (.55, .50, .42)
A, B_ = 1, 2                   # dye slots: main garment, second garment
PALETTE = {                    # (garment A, garment B); [Z] for Janissary red and green, the rest are plausible period dyes
    "janissary": [((.150, .017, .014), (.27, .21, .12)), ((.030, .060, .030), (.17, .035, .02)), ((.022, .036, .080), (.25, .16, .05)),
                  ((.125, .022, .016), (.045, .06, .085))],
    "azap": [((.19, .12, .052), (.10, .062, .036)), ((.085, .050, .030), (.22, .18, .12)), ((.055, .075, .092), (.15, .095, .05)),
             ((.125, .036, .022), (.17, .13, .08)), ((.095, .095, .050), (.08, .04, .027))],
    "gunner": [((.31, .26, .18), (.075, .050, .033)), ((.24, .18, .11), (.045, .060, .082)), ((.34, .30, .23), (.13, .035, .022))],
    "byzantine": [((.130, .028, .020), (.075, .058, .045)), ((.25, .20, .125), (.10, .030, .022)), ((.045, .060, .092), (.12, .085, .05))],
    "genoese": [((.120, .018, .015), (.060, .060, .070)), ((.034, .048, .034), (.14, .025, .018)), ((.22, .18, .12), (.032, .036, .055))],
}
PALETTE["torchbearer"] = PALETTE["azap"]; PALETTE["miner"] = PALETTE["gunner"]
PALETTE["woman"] = [((.10, .055, .035), (.24, .20, .14)), ((.045, .058, .085), (.26, .22, .16)), ((.17, .13, .085), (.10, .032, .022)), ((.115, .030, .022), (.20, .17, .12))]      # plain dyed wool: assumed
PALETTE["engineer"] = [((.055, .050, .060), (.12, .07, .04))]
PALETTE["ottoman_standard"] = PALETTE["janissary"][:3]; PALETTE["byzantine_standard"] = PALETTE["byzantine"]


def held(kind, v, action):
    """(right-hand weapon, left-arm item) for a kind, variant and action."""
    if kind.endswith("standard"):
        return ("tugh" if kind[0] == "o" and v == 1 else "banner"), None
    if action in ("haul", "climb", "carry", "throw", "wounded", "aid") or kind == "woman": return None, None
    if kind == "torchbearer": return "torch", None
    if kind == "miner": return "pick", None
    if kind == "engineer": return "lamp", None
    if kind == "janissary":
        if action == "shoot": return ("gun", None) if v == 1 else ("arrow", "bow")
        if v == 2: return "spear", "kalkan"
        if action in ("run", "attack", "fall"): return "sabre", "kalkan"
        return ("gun", None) if v == 1 else (None, "bow")
    if kind == "azap":
        if action == "shoot": return "arrow", "bow"
        return ("sabre" if v == 1 and action in ("run", "attack", "fall") else "spear"), "kalkan"
    if kind == "gunner":
        return {"idle": "lever", "attack": "lever", "shoot": "linstock"}.get(action), None
    if kind == "byzantine":
        if action == "shoot": return "arrow", "bow"
        return ("sword" if v == 2 and action in ("run", "attack", "fall") else "spear"), "scutum"
    if action == "shoot": return "xbow", None
    if v == 1: return "poleaxe", None
    return ("sword" if action in ("attack", "fall") else "xbow"), None


# ------------------------------------------------------------------ small maths
def V(*a): return np.array(a, float)
def unit(a): return a / (np.linalg.norm(a) + 1e-9)
def ss(t): t = min(1., max(0., t)); return t * t * (3 - 2 * t)


def rot(yaw=0, pitch=0, roll=0):
    """yaw left +, pitch forward +, roll to the right +, degrees."""
    y, p, r = (math.radians(q) for q in (yaw, pitch, roll))
    cy, sy, cp, sp, cr, sr = math.cos(y), math.sin(y), math.cos(p), math.sin(p), math.cos(r), math.sin(r)
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]) @ \
        np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])


def frame_z(d, x):
    """Rotation whose z is d and whose x is as close to x as possible."""
    z = unit(d); x = x - z * (x @ z)
    if np.linalg.norm(x) < 1e-4: x = np.cross(z, V(0, 1, .01))
    x = unit(x)
    return np.stack([x, np.cross(z, x), z], 1)


STRETCH = [0.0]
def ik(a, target, l1, l2, pole):
    d = target - a; L = np.linalg.norm(d); d = d / (L + 1e-9)
    k = max(1.0, L / (l1 + l2 - 1e-4)); STRETCH[0] = max(STRETCH[0], k)
    l1, l2 = l1 * k, l2 * k
    L = max(L, abs(l1 - l2) + .02)
    c = (l1 * l1 + L * L - l2 * l2) / (2 * L)
    p = pole - d * (pole @ d); p = unit(p)
    return a + d * c + p * math.sqrt(max(0, l1 * l1 - c * c))


# ------------------------------------------------------------------ geometry accumulator
class Fig:
    def __init__(s, q=1.0, topo=True):
        s.q, s.topo = q, topo
        s.v, s.n = [], 0
        s.f, s.uv, s.mat, s.flat, s.col, s.pat = [], [], [], [], [], []

    def seg(s, m, lo=5): return max(lo, int(round(m * s.q)))

    def add(s, verts, faces, uvs, col, slot, mat, flat, pat=0):
        b = s.n; s.v.append(verts); s.n += len(verts)
        if s.topo:
            s.f += [tuple(b + i for i in f) for f in faces]; s.uv += uvs
            s.mat += [mat] * len(faces); s.flat += [flat] * len(faces)
            c = np.empty((len(verts), 4)); c[:, :3] = col; c[:, 3] = slot / 2
            s.col.append(c); s.pat.append(np.full(len(verts), pat, float))

    def grid(s, G, col=(1, 1, 1), slot=0, mat=0, closed=True, caps=(False, False), shade=None, flat=False, uv=None, pat=0):
        """G (n, m, 3): n rings along the part, m points round it, counter-clockwise seen from the end."""
        n, m = G.shape[:2]; vs = G.reshape(-1, 3); extra = []
        for k, on in enumerate(caps):
            if on: extra.append(G[-k].mean(0))
        faces = uvs = c = None
        if s.topo:
            mm = m if closed else m - 1
            I, J = np.meshgrid(np.arange(n - 1), np.arange(mm), indexing="ij"); I, J = I.ravel(), J.ravel(); K = (J + 1) % m
            faces = np.stack([I * m + J, I * m + K, (I + 1) * m + K, (I + 1) * m + J], 1).tolist()
            if uv is None:
                w = np.linalg.norm(np.roll(G, -1, 1) - G, axis=2).mean(); h = np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1)
                U = np.arange(m + 1) * w + col[0] * 7; Y = np.concatenate([[0], np.cumsum(h)]) + s.n * .013
                uvs = [((U[j], Y[i]), (U[j + 1], Y[i]), (U[j + 1], Y[i + 1]), (U[j], Y[i + 1])) for i, j in zip(I, J)]
            else:
                U = uv.reshape(-1, 2); uvs = [tuple(map(tuple, U[f])) for f in faces]
            k = n * m
            for e, on in enumerate(caps):
                if not on: continue
                r = (n - 1) * m if e else 0
                for j in range(m):
                    a, b = r + j, r + (j + 1) % m
                    faces.append((a, b, k) if e else (b, a, k)); uvs.append(((0, 0), (.02, 0), (.01, .02)))
                k += 1
            c = np.tile(np.array(col, float), (len(vs) + len(extra), 1))
            if shade is not None: c[:n * m] *= np.broadcast_to(shade, (n, m)).reshape(-1, 1)
        s.add(np.concatenate([vs, np.array(extra).reshape(-1, 3)]), faces, uvs, c, slot, mat, flat, pat)

    def loft(s, C, X, Y, rx, ry, m, col=(1, 1, 1), slot=0, mat=0, caps=(True, True), arc=None, rip=None, shade=None, flat=False, pat=0):
        """Rings at C (n,3) with axes X, Y (X x Y = direction of travel) and radii rx, ry."""
        C = np.asarray(C, float); n = len(C); m = s.seg(m)
        X, Y = np.broadcast_to(X, (n, 3)), np.broadcast_to(Y, (n, 3))
        rx, ry = np.broadcast_to(rx, n), np.broadcast_to(ry, n)
        th = np.linspace(0, 2 * PI, m, endpoint=False) if arc is None else np.linspace(arc[0], arc[1], m)
        k = 1.0
        if rip is not None:
            amp, freq, ph = rip; w = np.cos(freq * th[None] + np.broadcast_to(ph, n)[:, None])
            k = 1 + np.broadcast_to(amp, n)[:, None] * w
            if shade is None: shade = 1 + .22 * w * np.minimum(1, np.broadcast_to(amp, n)[:, None] / .03)
        G = C[:, None] + X[:, None] * (rx[:, None] * np.cos(th) * k)[..., None] + Y[:, None] * (ry[:, None] * np.sin(th) * k)[..., None]
        s.grid(G, col, slot, mat, arc is None, caps if arc is None else (False, False), shade, flat, pat=pat)

    def tube(s, pts, r, m=6, **kw):
        """Round tube along a polyline."""
        P = np.asarray(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        X = np.empty_like(T); x = np.cross(V(0, 1, 0) if abs(T[0][1]) < .8 else V(1, 0, 0), T[0])
        for i, t_ in enumerate(T): x = unit(x - t_ * (x @ t_)); X[i] = x      # carried along: a fixed reference gave 0/0 where the tube ran parallel to it (NaN vertices in shield rims)
        s.loft(P, X, np.cross(T, X), r, r, m, **kw)

    def ball(s, c, R, r, m=10, n=7, **kw):
        a = np.linspace(.12, PI - .12, s.seg(n, 4))
        C = c + np.outer(-np.cos(a) * r[2], R[:, 2])
        s.loft(C, R[:, 0], R[:, 1], np.sin(a) * r[0], np.sin(a) * r[1], m, **kw)

    def put(s, part, R, p):
        s.v.append(part.V @ R.T + p); b = s.n; s.n += len(part.V)
        if s.topo:
            s.f += [tuple(b + i for i in f) for f in part.f]; s.uv += part.uv; s.mat += part.mat; s.flat += part.flat; s.col += part.col; s.pat += part.pat

    def done(s): s.V = np.concatenate(s.v); return s


# ------------------------------------------------------------------ rigid props (+Z along the weapon, origin at the butt)
_parts = {}
def part(name, q, make):
    k = (name, q)
    if k not in _parts: _parts[k] = make(Fig(q)) .done()
    return _parts[k]


EX, EY, EZ = np.eye(3)
def pole_(F, L, r, col=WOOD, n=3): F.loft([(0, 0, z) for z in np.linspace(0, L, n)], EX, EY, r, r, 7, col=col)
def zloft(F, prof, m, **kw):
    p = np.array(prof, float); F.loft([(0, 0, z) for z in p[:, 1]], EX, EY, p[:, 0], p[:, 0] if p.shape[1] < 3 else p[:, 2], m, **kw)


def mk_spear(F):              # 2.3 m, assumed infantry length
    pole_(F, 2.1, .0145)
    zloft(F, [(.018, 2.05), (.015, 2.12), (.011, 2.14), (.034, 2.20), (.020, 2.29), (.002, 2.38)], 4, col=STEEL, mat=1, flat=True) if F.q == 1 else \
        zloft(F, [(.014, 2.08), (.034, 2.20), (.002, 2.38)], 4, col=STEEL, mat=1, flat=True)
    return F
def mk_lever(F): zloft(F, [(.022, 0), (.026, .5), (.030, 1.2), (.034, 1.65)], 8, col=WOOD); return F
def mk_linstock(F): pole_(F, 1.25, .012); F.tube([(0, 0, 1.22), (.05, 0, 1.30), (.10, 0, 1.26)], .010, 5, col=(.9, .25, .05)); return F
def mk_torch(F):              # stick with a pitch-soaked head, 0.85 m, assumed; the flame itself is added in man()
    pole_(F, .70, .016); zloft(F, [(.018, .60), (.040, .64), (.046, .74), (.034, .84), (.010, .86)], 7, col=(.05, .022, .010)); return F
def mk_lamp(F):               # clay oil lamp on a short handle; the flame is a light and a card added by the shot
    pole_(F, .10, .012, n=2); zloft(F, [(.010, .09), (.040, .10), (.055, .125), (.045, .15), (.015, .155)], 10, col=(.22, .10, .05)); return F
def mk_pick(F):               # miner's single-point pick, 0.80 m haft, assumed
    pole_(F, .80, .016)
    F.loft([(-.09, 0, .74), (-.02, 0, .765), (.10, 0, .765), (.22, 0, .735), (.33, 0, .675)], EY, EZ, (.020, .022, .019, .013, .002), (.024, .026, .020, .013, .002), 5, col=IRON, mat=1); return F
def mk_poleaxe(F):
    pole_(F, 1.75, .017)
    zloft(F, [(.026, 1.55), (.026, 1.78), (.010, 1.80), (.002, 2.0)], 4, col=STEEL, mat=1, flat=True)
    z = np.linspace(-1, 1, 5)
    G = np.array([[(.02, t, 1.67 + .05 * a), (.17 - .03 * a * a, 0, 1.67 + .13 * a), (.02, -t, 1.67 + .05 * a)] for a in z for t in [.012]])
    F.grid(G, STEEL, mat=1, closed=False, flat=True)
    F.loft([(-.02, 0, 1.67), (-.10, 0, 1.67)], -EY, EZ, .028, .028, 4, col=STEEL, mat=1, flat=True)
    return F


def blade(F, L, w, curve, col=STEEL):
    t = np.linspace(0, 1, 9 if F.q == 1 else 5)
    x = -curve * np.clip(t - .25, 0, 1) ** 2 * 1.7; W = w * np.where(t > .85, (1 - t) / .15 * .9 + .1, 1)
    F.loft(np.stack([x, t * 0, .11 + t * L], 1), EX, EY, W, .0035 + 0 * t, 4, col=col, mat=1, flat=True)
def mk_sabre(F):              # kilij, blade c. 0.80 m, assumed
    blade(F, .80, .019, .22); zloft(F, [(.016, -.04), (.014, .06), (.016, .09)], 6, col=BLACK)
    F.loft([(0, -.0, .10), (0, 0, .115)], EX, EY, .085, .014, 6, col=GOLD, mat=1); return F
def mk_sword(F):              # straight arming sword, 0.78 m blade
    blade(F, .78, .024, 0); zloft(F, [(.022, -.06), (.022, -.035), (.013, -.03), (.013, .09)], 6, col=LEATHER)
    F.loft([(-.10, 0, .105), (.10, 0, .105)], EY, EZ, .009, .009, 5, col=STEEL, mat=1); return F
def scabbard(curve):
    def mk(F):
        t = np.linspace(0, 1, 6)
        F.loft(np.stack([-curve * t * t * 1.0, 0 * t, .1 + t * .82], 1), EX, EY, .026 - .008 * t, .013, 7, col=BLACK if curve else LEATHER)
        zloft(F, [(.015, -.05), (.014, .06), (.016, .09)], 6, col=WOOD); F.loft([(0, 0, .09), (0, 0, .105)], EX, EY, .08, .014, 6, col=GOLD if curve else STEEL, mat=1)
        return F
    return mk
def mk_quiver(F):
    zloft(F, [(.045, 0, .028), (.05, .1, .03), (.065, .48, .04), (.070, .50, .043), (.060, .505, .036)], 9, col=LEATHER)
    for i in range(7 if F.q == 1 else 3):
        a = i * 2.4; x, y = .038 * math.cos(a), .022 * math.sin(a)
        F.loft([(x, y, .42), (x * 1.2, y * 1.2, .56), (x * 1.25, y * 1.25, .67)], EX, EY, (.004, .013, .010), (.004, .005, .003), 4, col=FLETCH)
    return F
def mk_arrow(F):              # origin at the nock, 0.74 m
    pole_(F, .72, .0045, n=2); zloft(F, [(.005, .71), (.010, .73), (.001, .78)], 4, col=STEEL, mat=1)
    zloft(F, [(.004, .02), (.018, .05), (.014, .15), (.004, .18)], 4, col=FLETCH, flat=True); return F
def mk_gun(F):                # socketed handgun on a pole stock: 0.45 m iron barrel, 0.75 m stock (typical early 15th c., assumed)
    zloft(F, [(.018, 0), (.024, .1), (.024, .72), (.030, .80)], 7, col=WOOD)
    zloft(F, [(.026, .72), (.036, .74), (.034, .92), (.029, 1.14), (.036, 1.15), (.036, 1.18), (.015, 1.18), (.014, 1.05)], 10, col=IRON, mat=1)
    F.tube([(0, .03, .78), (.05, .05, .74), (.03, .05, .62), (.0, .035, .5)], .005, 4, col=LINEN); return F
def mk_xbow(F):               # tiller 0.78 m, steel prod 0.66 m [MET]; +X is up
    F.loft([(0, 0, z) for z in (0, .1, .4, .74, .78)], EX, EY, (.020, .026, .030, .026, .022), (.014, .018, .021, .020, .018), 8, col=WOOD)
    t = np.linspace(-1, 1, 11 if F.q == 1 else 5)
    F.loft(np.stack([.015 + 0 * t, -t * .33, .74 - .10 * t * t], 1), EX, EZ, .017 - .006 * abs(t), .007, 6, col=IRON, mat=1)
    F.tube([(.0, -.02, .77), (.0, -.045, .84), (0, 0, .88), (0, .045, .84), (0, .02, .77)], .006, 5, col=IRON, mat=1)
    F.loft([(-.03, 0, .30), (-.055, 0, .12), (-.06, 0, .05)], EY, EX, .006, .006, 4, col=IRON, mat=1); return F
def mk_kalkan(tile):
    def mk(F):                # round shield 0.60 m, +X outward
        r = np.linspace(0, 1, 6 if F.q == 1 else 4); m = F.seg(22, 10); th = np.linspace(0, 2 * PI, m + 1)
        G = np.array([[(.085 * (1 - a * a), -.30 * a * math.cos(t), .30 * a * math.sin(t)) for t in th] for a in r])
        uv = np.array([[cell(tile, .5 + .49 * a * math.cos(t), .5 + .49 * a * math.sin(t)) for t in th] for a in r])
        F.grid(G[::-1], mat=2, closed=False, uv=uv[::-1])
        F.grid(G - V(.012, 0, 0), (.13, .07, .035), closed=False)
        rim = np.array([(0, -.30 * math.cos(t), .30 * math.sin(t)) for t in th]); F.tube(rim, .009, 5, col=LEATHER)
        F.loft([(.075, 0, 0), (.10, 0, 0), (.115, 0, 0)], EY, EZ, (.055, .045, .01), (.055, .045, .01), 10, col=GOLD, mat=1); return F
    return mk
def mk_scutum(tile):
    def mk(F):                # almond shield 0.50 x 0.88 m, curved, +X outward. Late Byzantine infantry form assumed
        n = 9 if F.q == 1 else 6; m = 9 if F.q == 1 else 5; G, U = [], []
        for v in np.linspace(0, 1, n):
            w = .25 * (min(1, (1 - v) * 9 + .35) ** .5) * (1 if v > .45 else (max(v, .004) / .45) ** .62)
            G.append([(.09 * math.cos(u * 1.35) - .03 + .02 * math.sin(v * PI), -u * w, -.50 + .88 * v) for u in np.linspace(-1, 1, m)])
            U.append([cell(tile, .5 + u * w * 1.9, .03 + v * .94) for u in np.linspace(-1, 1, m)])
        G = np.array(G); F.grid(G, mat=2, closed=False, uv=np.array(U)); F.grid(G - V(.014, 0, 0), (.13, .07, .035), closed=False)
        F.tube(np.concatenate([G[:, 0], G[-1, 1:-1], G[::-1, -1]]), .009, 5, col=LEATHER); return F
    return mk
def mk_pole(top):
    def mk(F):
        pole_(F, 3.4, .018, n=4)
        zloft(F, [(.012, 3.38), (.045, 3.43), (.045, 3.48), (.012, 3.53)], 9, col=GOLD, mat=1)
        if top == "tugh":     # horsetail with gilded crescent finial [OT], [P]
            a = np.linspace(-2.2, 2.2, 9); c = 1 - abs(a) / 2.2
            F.loft(np.stack([0 * a, .10 * np.sin(a), 3.64 - .10 * np.cos(a)], 1), EX, np.stack([0 * a, np.sin(a), -np.cos(a)], 1), .008, .004 + .022 * c, 5, col=GOLD, mat=1)
        elif top == "cross":
            F.loft([(0, 0, 3.5), (0, 0, 3.70)], EX, EY, .012, .012, 4, col=GOLD, mat=1); F.loft([(0, -.06, 3.63), (0, .06, 3.63)], EZ, EX, .012, .012, 4, col=GOLD, mat=1)
        else: zloft(F, [(.02, 3.52), (.034, 3.60), (.002, 3.76)], 4, col=GOLD, mat=1, flat=True)
        return F
    return mk


# ------------------------------------------------------------------ painted atlas (4 x 2 cells of 512)
def cell(i, u, v):
    u, v = min(.995, max(.005, u)), min(.995, max(.005, v))
    return ((i % 4 + u) / 4, (i // 4 + v) / 2)


def atlas():
    im = bpy.data.images.get("soldier_atlas")
    if im: return im
    S = 512; y, x = np.mgrid[0:S, 0:S]; u, v = (x + .5) / S, (y + .5) / S
    rng = np.random.default_rng(3); out = np.ones((2 * S, 4 * S, 4), np.float32)
    n = sum(np.kron(rng.random((k, k)), np.ones((S // k, S // k))) * w for k, w in ((8, .08), (32, .10), (128, .10)))
    def flat(c): return np.tile(np.array(c, float), (S, S, 1))
    def lay(img, mask, c): img[mask] = c
    red, gold = (.20, .016, .013), (.46, .26, .045)
    def beta(cx, cy, flip, s=.125):               # letter with the spine towards the cross
        X = (u - cx) * (-1 if flip else 1) / s + .42; Y = (v - cy) / (s * 1.25) + .5
        spine = (X > 0) & (X < .24) & (Y > 0) & (Y < 1)
        def bowl(c, r): d = ((X - .2) / .72) ** 2 + ((Y - c) / r) ** 2; i = ((X - .2) / .45) ** 2 + ((Y - c) / (r * .5)) ** 2; return (d < 1) & (i > 1) & (X > .1)
        return spine | bowl(.27, .28) | bowl(.74, .27)
    cross = (abs(u - .5) < .065) | (abs(v - .5) < .085)
    a = flat(red); lay(a, cross, gold)
    for cx in (.23, .77):
        for cy in (.24, .76): lay(a, beta(cx, cy, cx < .5), gold)
    b = flat(red); lay(b, cross, gold)
    c = flat((.19, .015, .013))
    r = np.hypot(u - .5, v - .5) * 2; th = np.arctan2(v - .5, u - .5)
    def kalkan(p, q):                               # wound-cane shield: concentric rings, no emblem
        k = flat(p); lay(k, (r > .78), q); lay(k, abs(r - .52) < .05, q); lay(k, r < .26, q)
        return k * (.80 + .20 * np.cos(r * 90))[..., None] * (.93 + .07 * np.cos(th * 24))[..., None]
    d, h = kalkan((.24, .145, .065), (.14, .02, .015)), kalkan((.05, .075, .058), (.26, .19, .095))
    e = flat((.17, .021, .017)); lay(e, (abs(u - .5) < .055) | (abs(v - .60) < .05), (.36, .26, .10))
    g = flat((.28, .23, .155)); lay(g, (abs(u - .5) < .055) | (abs(v - .60) < .05), (.15, .02, .016))
    w = flat((.16, .20, .24)); wear = np.kron(rng.random((64, 64)), np.ones((8, 8))); [wear := (wear + np.roll(wear, k, a)) / 2 for k in (1, 2, 4) for a in (0, 1)]
    for i, t in enumerate((a, b, c, d, e, g, h, w)):
        t = t * (.82 + 1.3 * n[..., None])
        if i > 2: t = t * (1 - .5 * np.clip((wear - .685) / .10, 0, 1))[..., None] * (.75 + .25 * np.clip((1.02 - r) / .25, 0, 1))[..., None]
        out[(i // 4) * S:(i // 4 + 1) * S, (i % 4) * S:(i % 4 + 1) * S, :3] = np.clip(t, 0, 1)
    im = bpy.data.images.new("soldier_atlas", 4 * S, 2 * S, float_buffer=False)
    lin = out.copy(); lin[..., :3] = np.where(out[..., :3] < .0031308, out[..., :3] * 12.92, 1.055 * np.maximum(out[..., :3], 1e-6) ** (1 / 2.4) - .055)
    im.pixels.foreach_set(lin.ravel().astype(np.float32)); im.update(); im.pack()
    return im


def materials():
    if "soldier_paint" in bpy.data.materials:
        return [bpy.data.materials[k] for k in ("soldier_paint", "soldier_metal", "soldier_atlas")]
    def attr(n, name, typ="GEOMETRY"): return n("ShaderNodeAttribute", props=dict(attribute_name=name, attribute_type=typ))
    def noise(n, scale, detail=3.): return n("ShaderNodeTexNoise", Vector=n("ShaderNodeUVMap").outputs[0], Scale=scale, Detail=detail).outputs[0]
    def pattern(n):               # 1 quilting: stitched channels 4.5 cm apart; 2 mail: 12 mm links, faded out with distance
        uv = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeUVMap").outputs[0]); p = attr(n, "pat").outputs["Fac"]; W = lambda x, w: n.math("SINE", n.math("MULTIPLY", x, 2 * PI / w))
        near = n("ShaderNodeMapRange", i0=n("ShaderNodeCameraData").outputs["View Distance"], i1=5., i2=22., i3=1., i4=.25).outputs[0]
        quilt = n.math("POWER", n.math("ABSOLUTE", W(uv.outputs[0], .09)), .35)
        mail = n.math("ADD", .5, n.math("MULTIPLY", n.math("MULTIPLY", W(uv.outputs[0], .012), W(uv.outputs[1], .012)), n.math("MULTIPLY", near, .5)))
        isq = n.math("COMPARE", p, 1.); ism = n.math("COMPARE", p, 2.)
        for x in (isq, ism): x.node.inputs[2].default_value = .3
        return n.math("ADD", n.math("ADD", n.math("MULTIPLY", isq, quilt), n.math("MULTIPLY", ism, mail)), n.math("SUBTRACT", 1., n.math("ADD", isq, ism))), ism
    m1, n = kit._start("soldier_paint")
    p = attr(n, "paint"); dA, dB = attr(n, "dyeA", "INSTANCER"), attr(n, "dyeB", "INSTANCER"); al = p.outputs["Alpha"]
    tint = n.mix(n.math("GREATER_THAN", al, .25), (1, 1, 1, 1), dA.outputs["Color"])
    tint = n.mix(n.math("GREATER_THAN", al, .75), tint, dB.outputs["Color"])
    col = n.mix(1.0, p.outputs["Color"], tint, "MULTIPLY")
    big, fine = noise(n, 9.), noise(n, 60., 2.)
    k = n.math("ADD", n.math("MULTIPLY", n.ramp(big, .3, .7), .42), n.math("MULTIPLY", n.ramp(fine, .3, .7), .22))
    col = n.mix(1.0, col, n("ShaderNodeCombineColor", i0=n.math("ADD", k, .70), i1=n.math("ADD", k, .69), i2=n.math("ADD", k, .67)).outputs[0], "MULTIPLY")
    pt, _ = pattern(n); g = n.math("ADD", .52, n.math("MULTIPLY", pt, .48)); col = n.mix(1.0, col, n("ShaderNodeCombineColor", i0=g, i1=g, i2=g).outputs[0], "MULTIPLY")
    kit._finish(m1, n, col, .85, n.math("ADD", n.math("ADD", big, n.math("MULTIPLY", fine, .25)), n.math("MULTIPLY", pt, .9)), .5, .02)
    m2, n = kit._start("soldier_metal")
    g = noise(n, 14.); col = n.mix(n.ramp(g, .35, .75), attr(n, "paint").outputs["Color"], (.10, .075, .055, 1))
    pt, ism = pattern(n); k = n.math("ADD", .22, n.math("MULTIPLY", pt, .78)); col = n.mix(1.0, n.mix(.55, attr(n, "paint").outputs["Color"], col), n("ShaderNodeCombineColor", i0=k, i1=k, i2=k).outputs[0], "MULTIPLY")
    kit._finish(m2, n, col, n.math("ADD", .42, n.math("MULTIPLY", ism, .2)), n.math("ADD", n.math("MULTIPLY", g, .3), pt), .22, .01, .85)
    m3, n = kit._start("soldier_atlas")
    t = n("ShaderNodeTexImage", Vector=n("ShaderNodeUVMap").outputs[0], props=dict(image=atlas())).outputs[0]
    kit._finish(m3, n, n.mix(1.0, t, attr(n, "paint").outputs["Color"], "MULTIPLY"), .8)
    return [m1, m2, m3]


def flame_material():
    """Torch flame on cards. Value node "ignite": flames burn only within that many metres of the point ("ox", "oy") (default: all)."""
    m = bpy.data.materials.get("torch_flame")
    if m: return m
    m = bpy.data.materials.new("torch_flame"); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m)
    def val(name, v): x = n("ShaderNodeValue"); x.name = name; x.outputs[0].default_value = v; return x.outputs[0]
    info = n("ShaderNodeObjectInfo"); uv = n("ShaderNodeUVMap").outputs[0]; t = val("clock", 0.); t.node.outputs[0].driver_add("default_value").driver.expression = "frame/30*2.2"
    nz = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=uv, W=n.math("ADD", n.math("MULTIPLY", info.outputs["Random"], 40.), t), Scale=3.0, Detail=2.0).outputs[0]
    sep = n("ShaderNodeSeparateXYZ", i0=uv); dx = n.math("ABSOLUTE", n.math("ADD", n.math("SUBTRACT", sep.outputs[0], .5), n.math("MULTIPLY", n.math("SUBTRACT", nz, .5), n.math("MULTIPLY", sep.outputs[1], .8))))
    w = n.math("MULTIPLY", n.math("SUBTRACT", 1., sep.outputs[1]), n.math("ADD", .12, n.math("MULTIPLY", sep.outputs[1], .75)))
    loc = n("ShaderNodeSeparateXYZ", i0=info.outputs["Location"]); a, b = n.math("SUBTRACT", loc.outputs[0], val("ox", 0.)), n.math("SUBTRACT", loc.outputs[1], val("oy", 0.))
    d = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", a, a), n.math("MULTIPLY", b, b)))
    al = n.math("MULTIPLY", n.ramp(n.math("SUBTRACT", w, dx), 0., .08), n.ramp(n.math("SUBTRACT", val("ignite", 1e5), n.math("MULTIPLY", d, n.math("ADD", .8, n.math("MULTIPLY", info.outputs["Random"], .5)))), 0., 1.5))
    e = n("ShaderNodeEmission", Color=(1., .40, .09, 1), Strength=4.)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0]); return m


# ------------------------------------------------------------------ poses
# Hands and weapon directions are written for a man standing at rest and then carried by the chest (abs=1: root space).
def base_pose():
    return dict(pel=V(0, 0, 0), prot=V(0, 0, 0), cro=V(0, 0, 0), hro=V(0, 0, 0), fL=V(.16, .12, 0), fR=V(.02, -.12, 0),
                pL=0., pR=0., yL=12., yR=-18., hL=V(.10, .27, .88), hR=V(.10, -.27, .88), eL=V(-.8, .45, -.2), eR=V(-.8, -.45, -.2),
                wd=V(0, 0, 1), wu=V(1, 0, 0), wg=0., two=0., bd=V(.25, 0, 1), sn=V(.55, .85, .05), draw=0., arrow=0., abs=0., sway=0.)


def keyed(f, n, keys, loop=True):
    """keys: [(frame, {field: value})]; every field is carried forward, then eased between keys."""
    full, cur = [], base_pose()
    for k, d in keys: cur = {**cur, **{a: (np.array(b, float) if isinstance(b, tuple) else b) for a, b in d.items()}}; full.append((k, cur))
    if loop: full.append((n, full[0][1]))
    for (a, p), (b, q) in zip(full, full[1:]):
        if a <= f <= b:
            t = ss((f - a) / max(1e-6, b - a)); return {k: p[k] * (1 - t) + q[k] * t for k in p}
    return dict(full[-1][1])


def foot(ph, v, T, duty, front, lift, kick, heel):
    """Ball of the foot: exactly -v while on the ground (no sliding), a Hermite swing between."""
    ph %= 1.0; S = v * T * duty
    if ph < duty:
        s = ph / duty; return front - S * s, 0., heel * ss((s - .5) / .5)
    u = (ph - duty) / (1 - duty); m = -v * T * (1 - duty); a, b = front - S, front
    x = (2 * u ** 3 - 3 * u * u + 1) * a + (u ** 3 - 2 * u * u + u) * m + (3 * u * u - 2 * u ** 3) * b + (u ** 3 - u * u) * m
    up = math.sin(PI * u ** .8)
    p = heel + (kick - heel) * ss(u / .3) if u < .3 else kick + (-14 - kick) * ss((u - .3) / .5) if u < .8 else -14 * (1 - ss((u - .8) / .2))
    return x, lift * up ** 1.3, p


def gait(P, f, act):
    n = FRAMES[act]; T = n / FPS; v = SPEED[act]; ph = f / n
    duty, front, lift, kick, heel = dict(march=(.61, .465, .07, 50, 38), run=(.36, .40, .30, 88, 45), haul=(.68, .26, .06, 45, 42),
                                       carry=(.40, .36, .22, 72, 42), wounded=(.68, .30, .035, 34, 26), aid=(.68, .30, .05, 40, 32))[act]
    for s, o in (("L", 0.), ("R", .5)):
        x, z, p = foot(ph + o, v, T, duty, front, lift, kick, heel)
        P["f" + s] = V(x, (.085 if s == "L" else -.085) * (1 if act != "haul" else 1.3), z); P["p" + s] = p; P["y" + s] = 6. if s == "L" else -6.
    c, c2 = math.cos(2 * PI * ph), math.cos(4 * PI * ph)
    if act == "march": P["pel"] = V(0, .015 * math.sin(2 * PI * ph), -.034 - .016 * c2); P["prot"] = V(-6 * c, 3, 0); P["cro"] = V(10 * c, 0, 0); P["hro"] = V(-4 * c, -2, 0)
    if act == "carry": P["pel"] = V(0, 0, -.065 - .018 * math.cos(4 * PI * (ph - .12)))
    if act in ("wounded", "aid"): P["pel"] = V(0, .015 * math.sin(2 * PI * ph), -.040 - .012 * c2)
    if act == "run": P["pel"] = V(0, 0, -.075 - .035 * math.cos(4 * PI * (ph - .12))); P["prot"] = V(-9 * c, 12, 0); P["cro"] = V(17 * c, 5, 0); P["hro"] = V(-8 * c, -12, 0)
    P["sway"] = -c
    return c


def pose(kind, var, act, f):
    n = FRAMES[act]; w, off = held(kind, var, act); P = base_pose(); a = 2 * PI * f / n; s = math.sin(a)
    banner = w in ("banner", "tugh")
    if kind == "torchbearer":     # torch held up beside the head
        P = pose("gunner", var, act, f) if act != "idle" else P; c = P["sway"] if act != "idle" else .3 * s
        if act == "idle": P["pel"] = V(.008 * math.cos(a), .022 * s, -.004); P["cro"] = V(4 * math.sin(a + 1), 1, 1.5 * s); P["hro"] = V(12 * math.sin(a + .6), 0, 0)
        P.update(hR=V(.30 + .02 * c, -.30, 1.50 + .015 * c), wd=V(.16, -.10, 1), wg=.16, eR=V(-.5, -.8, -.5)); return P
    if kind == "engineer" and act == "idle":     # listening: one hand on the wall in front, a lamp in the other
        P.update(prot=V(0, 7, 0), cro=V(8, 5 + .8 * s, 0), hro=V(-26 + 7 * math.sin(a), 2, -9), hL=V(.50, .16, 1.34), hR=V(.27, -.27, 1.10 + .006 * s), eL=V(-.3, .5, -.9), fL=V(.24, .12, 0), fR=V(-.08, -.13, 0), pel=V(.01 * s, 0, -.03)); return P
    if kind == "miner" and act != "march":
        g = dict(fL=(.34, .14, 0), fR=(-.22, -.16, 0), yR=-40., pel=(-.02, 0, -.17), prot=(0, 14, 0), hR=(.30, -.10, 1.12), wd=(.5, 0, .85), wu=(1, 0, 0), wg=.12, two=.38, hro=(0, -14, 0))
        if act == "idle": return keyed(0, n, [(0, {**g, "pel": (0, .015 * s, -.10)})])
        return keyed(f, n, [(0, g), (13, dict(hR=(.05, -.22, 1.26), wd=(-.25, -.55, .80), cro=(-26, -4, 0), pel=(-.07, 0, -.16))), (20, dict(hR=(.50, .02, 1.14), wd=(.98, .10, .12), cro=(16, 14, 0), pel=(.08, 0, -.20))),
            (24, dict(hR=(.48, .02, 1.12))), (36, dict(hR=(.30, -.10, 1.12), wd=(.5, 0, .85), cro=(0, 0, 0), pel=(-.02, 0, -.17)))])
    if act == "idle":
        P["pel"] = V(.008 * math.cos(a), .022 * s, -.004); P["prot"] = V(0, 0, -1.5 * s); P["cro"] = V(4 * math.sin(a + 1), 1 + .8 * math.cos(2 * a), 1.5 * s)
        P["hro"] = V(16 * math.sin(a + .6), 2 * math.cos(a), 0)
        if w in ("spear", "lever", "poleaxe"): P.update(hR=V(.24, -.29, 1.16), wd=V(-.02, .02, 1), wg=1.16)
        elif banner: P.update(hR=V(.27, -.12, 1.27), wd=V(.03, 0, 1), wg=1.27, two=-.30)
        elif w == "gun": P.update(hR=V(.20, -.17, 1.10), wd=V(-.52, -.10, .85), wg=.22)
        elif w == "xbow": P.update(hR=V(.20, -.13, 1.02), wd=V(.42, .75, .16), wu=V(0, 0, 1), wg=.20, two=.32)
        elif off == "bow": P.update(hR=V(.14, -.15, 1.03), eR=V(-.5, -.9, 0))
        P.update(hL=V(.14, .27, 1.00) if off != "bow" else V(.12, .29, .88), bd=V(.35, .12, 1))
        if not off and w in ("lever", "poleaxe"): P.update(hL=V(.12, .17, 1.03), eL=V(-.5, .9, 0))
        return P
    if act in ("march", "run"):
        c = gait(P, f, act); r = act == "run"
        if kind == "woman":       # a stone carried against the chest
            P["prot"] = V(-3 * c, -2, 0); P["cro"] = V(4 * c, -3, 0); P["hro"] = V(-3 * c, 8, 0); P.update(hL=V(.30, .11, 1.06), hR=V(.30, -.11, 1.06), eL=V(-.6, .8, -.3), eR=V(-.6, -.8, -.3)); return P
        sw = .20 if r else .19; z = 1.13 if r else .90; x = .14 if r else .04
        P["hL"] = V(x - sw * c, .24, z + (.06 if r else .03) * abs(c)); P["hR"] = V(x + sw * c, -.24, z + (.06 if r else .03) * abs(c))
        if r: P["eL"], P["eR"] = V(-.9, .4, .1), V(-.9, -.4, .1)
        if w == "spear" or (w == "poleaxe" and not r):
            if r: P.update(hR=V(.10 + .05 * c, -.27, 1.03), wd=V(1, -.12, 1.05 + .05 * c), wg=.90)
            else: P.update(hR=V(.19 + .012 * c, -.19, 1.12), wd=V(-.42, -.06, .90), wg=.75)
        elif w == "poleaxe": P.update(hR=V(.20, -.20, 1.12 + .02 * c), wd=V(.45, .55, .75), wu=V(1, 0, 0), wg=.75, two=.35)
        elif banner: P.update(hR=V(.26, -.10, 1.22 + .01 * c), wd=V(.16 if r else .06, .04 * c, 1), wg=.95, two=-.28)
        elif w == "gun": P.update(hR=V(.20, -.17, 1.10 + .01 * c), wd=V(-.55, -.10, .85), wg=.22)
        elif w == "xbow": P.update(hR=V(.21, -.13, 1.03 + .012 * c), wd=V(.42, .75, .16), wu=V(0, 0, 1), wg=.20, two=.32)
        elif w in ("sabre", "sword"): P.update(hR=V(.12 + .05 * c, -.34, 1.42 + .03 * c), wd=V(-.25, -.15, 1), wg=0., eR=V(-.5, -.9, -.4))
        if off in ("kalkan", "scutum"): P.update(hL=V(.24 - .03 * c, .20, 1.14) if r else V(.13 - .05 * c, .27, 1.02), sn=V(.93, .40, .05) if r else V(.45, .90, .05))
        if off == "bow": P.update(bd=V(.55, .10, .85), hL=V(.05 - .13 * c, .29, .90))
        return P
    if act == "carry":            # a siege ladder on both shoulders, head between two rungs
        c = gait(P, f, act); P["prot"] = V(-5 * c, 7, 0); P["cro"] = V(5 * c, 2, 0); P["hro"] = V(0, -7, 0)
        P.update(abs=1., hL=V(.12, .255, CARRY_Z), hR=V(.12, -.255, CARRY_Z), eL=V(-.3, .35, -1), eR=V(-.3, -.35, -1)); return P
    if act in ("wounded", "aid"):
        c = gait(P, f, act)
        if act == "wounded":      # arms over the shoulders of the men left and right
            P["prot"] = V(-3 * c, 14, 5 * c); P["cro"] = V(3 * c, 10, 4 * c); P["hro"] = V(-10, 24, 8); P["pel"] = P["pel"] + V(0, 0, -.045)
            P.update(abs=1., hL=V(.10, .56, 1.42), hR=V(.10, -.56, 1.42), eL=V(-.4, .1, -1), eR=V(-.4, -.1, -1))
        else:                     # helper: stands to the left of the man; the right arm round his back, the left holding his wrist
            P["prot"] = V(-3 * c, 5, 0); P["cro"] = V(-6, 3, 4); P["hro"] = V(-14, 4, 0)
            P.update(abs=1., hL=V(.17, .10, 1.36), hR=V(-.14, -.46, 1.16), eL=V(-.2, .8, -.8), eR=V(-.9, -.3, -.2))
        return P
    if act == "throw":            # a stone from chest to overhead, heaved forward at frame THROW_AT, next one picked up
        g = dict(fL=(.30, .13, 0), fR=(-.14, -.14, 0), yR=-35., pel=(0, 0, -.05), eL=(-.5, .8, -.3), eR=(-.5, -.8, -.3), hL=(.30, .13, 1.12), hR=(.30, -.13, 1.12))
        return keyed(f, n, [(0, g), (13, dict(hL=(.02, .13, 1.88), hR=(.02, -.13, 1.88), cro=(0, -12, 0), pel=(-.05, 0, -.05), hro=(0, 4, 0))), (17, {}), (THROW_AT, dict(hL=(.46, .12, 1.72), hR=(.46, -.12, 1.72), cro=(0, 20, 0), pel=(.10, 0, -.09))),
            (27, dict(hL=(.46, .18, 1.12), hR=(.46, -.18, 1.12), cro=(0, 30, 0), hro=(0, -8, 0))), (38, dict(hL=(.34, .13, .88), hR=(.34, -.13, .88), cro=(0, 42, 0), pel=(-.04, 0, -.26), prot=(0, 14, 0))), (41, {})])
    if act == "haul":
        c = gait(P, f, act); surge = .02 * math.cos(2 * a)
        P["pel"] = V(-.10 + surge, 0, -.125 - .012 * math.cos(2 * a)); P["prot"] = V(4 - 4 * c, 24, 0); P["cro"] = V(16 + 3 * c, 14, 0); P["hro"] = V(-14, -20 + 5 * math.sin(2 * a), 0)
        P.update(abs=1., hL=V(.60, ROPE_SIDE, ROPE_Z), hR=V(.36, ROPE_SIDE - .01, ROPE_Z), eL=V(-.2, .8, -.7), eR=V(-.3, -.6, -.8))
        return P
    if act == "climb":
        L = math.radians(LADDER_LEAN); u = V(math.cos(L), 0, math.sin(L)); nn = V(-math.sin(L), 0, math.cos(L)); ph = f / n
        def limb(o, top, side, lift):
            q = (ph + o) % 1.0; d = .64
            if q < d: return u * (top - 2 * RUNG * q) + V(0, side, 0), 0.
            t = (q - d) / (1 - d); m = -2 * RUNG * (1 - d); a0, a1 = top - 2 * RUNG * d, top
            g = (2 * t ** 3 - 3 * t * t + 1) * a0 + (t ** 3 - 2 * t * t + t) * m + (3 * t * t - 2 * t ** 3) * a1 + (t ** 3 - t * t) * m
            b = math.sin(PI * t); return u * g + nn * lift * b + V(0, side, 0), b
        P["fL"], bl = limb(0, .60, .11, .12); P["fR"], br = limb(.5, .60, -.11, .12)
        P["hL"], _ = limb(.5, 1.80, .17, .07); P["hR"], _ = limb(0, 1.80, -.17, .07)
        for k in ("hL", "hR"): P[k] = P[k] + nn * .02
        P["fL"] = P["fL"] + V(.02, 0, .02); P["fR"] = P["fR"] + V(.02, 0, .02)
        P["pL"], P["pR"] = 8 + 20 * bl, 8 + 20 * br
        c = math.cos(a); P["pel"] = u * 1.06 + nn * .33 + V(0, .03 * c, .01 * math.cos(2 * a)) - V(0, 0, REST)
        P["prot"] = V(5 * c, 13, 3 * c); P["cro"] = V(-7 * c, 3, 0); P["hro"] = V(0, -24, 0)
        P.update(abs=1., eL=V(-.5, .7, -.6), eR=V(-.5, -.7, -.6), sway=c); return P
    if act == "attack":
        g = dict(fL=(.40, .12, 0), fR=(-.20, -.15, 0), yR=-45., pR=6., pel=(.02, 0, -.09), prot=(-12, 5, 0), sn=(.95, .30, .05), hL=(.32, .16, 1.20))
        if w == "spear":
            return keyed(f, n, [(0, {**g, "hR": (-.02, -.28, 1.20), "wd": (1, .12, .02), "wg": 1.0, "cro": (-12, 2, 0), "hro": (18, 0, 0), "eR": (-.8, -.5, .2)}),
                (11, dict(hR=(-.24, -.27, 1.28), cro=(-30, -2, 0), pel=(-.07, 0, -.07), hro=(36, 0, 0))), (16, dict(hR=(.46, -.14, 1.33), cro=(26, 10, 0), pel=(.15, 0, -.13), hro=(-8, -6, 0), pR=30.)),
                (20, dict(hR=(.48, -.14, 1.32), pel=(.16, 0, -.135))), (32, dict(hR=(-.02, -.28, 1.20), cro=(-12, 2, 0), pel=(.02, 0, -.09), hro=(18, 0, 0), pR=6.))])
        if banner:
            q = math.sin(a); P = keyed(0, n, [(0, {**g, "hR": (.27, -.10, 1.30), "wg": 1.05, "two": -.32})]); P["wd"] = V(.18 + .12 * math.cos(2 * a), .42 * q, 1)
            P["cro"] = V(10 * q, 0, -5 * q); P["pel"] = P["pel"] + V(0, .03 * q, 0); return P
        if w in ("lever", "poleaxe"):
            return keyed(f, n, [(0, {**g, "hR": (.24, -.12, 1.18), "wd": (.45, .1, .9), "wg": .85, "two": -.36, "cro": (-5, 0, 0)}),
                (13, dict(hR=(.10, -.12, 1.62), wd=(-.62, -.15, .78), cro=(-14, -10, 0), pel=(-.05, 0, -.05))), (19, dict(hR=(.55, -.04, 1.14), wd=(.97, .05, -.12), cro=(12, 24, 0), pel=(.13, 0, -.15), hro=(0, -10, 0), pR=28.)),
                (23, dict(hR=(.54, -.04, 1.08), wd=(.95, .05, -.22))), (37, dict(hR=(.24, -.12, 1.18), wd=(.45, .1, .9), cro=(-5, 0, 0), pel=(.02, 0, -.09), hro=(0, 0, 0), pR=6.))])
        return keyed(f, n, [(0, {**g, "hR": (.20, -.30, 1.28), "wd": (.35, -.05, .95), "cro": (-8, 2, 0), "hro": (16, 0, 0), "eR": (-.5, -.8, -.4)}),
            (12, dict(hR=(.0, -.33, 1.72), wd=(-.85, -.05, .45), cro=(-30, -6, 0), pel=(-.05, 0, -.06), hro=(34, 0, 0))), (17, dict(hR=(.54, -.06, 1.38), wd=(.93, .25, .10), cro=(16, 12, 0), pel=(.13, 0, -.12), hro=(-4, -6, 0), pR=26.)),
            (22, dict(hR=(.30, .20, 1.00), wd=(.45, .70, -.45), cro=(34, 16, 0), hro=(-22, -8, 0))), (36, dict(hR=(.20, -.30, 1.28), wd=(.35, -.05, .95), cro=(-8, 2, 0), pel=(.02, 0, -.09), hro=(16, 0, 0), pR=6.))])
    if act == "shoot":
        if banner: return pose(kind, var, "idle", f * FRAMES["idle"] / n)
        if off == "bow":      # side-on, right hand to the cheek; drawn between frames 30 and 48, loosed at 56
            st = dict(abs=1., fL=(.26, .02, 0), fR=(-.20, -.02, 0), yL=-35., yR=-88., prot=(-58, 0, 0), cro=(-16, 0, 0), hro=(66, -8, 0), pel=(0, 0, -.02), eR=(-.75, -.6, .25), eL=(0, .3, -1))
            lo = dict(hL=(.42, .16, 1.10), bd=(.35, .30, .9), hR=(.24, .02, 1.12), draw=0., arrow=0.)
            aim = dict(hL=(.64, .08, 1.56), bd=(-.18, -.10, 1), arrow=1.)
            return keyed(f, n, [(0, {**st, **lo}), (9, dict(hR=(-.16, -.22, 1.02))), (14, dict(hR=(-.14, -.22, 1.10))), (24, dict(hR=(.30, .12, 1.18), arrow=1.)),
                (33, {**aim, "hL": (.52, .10, 1.50), "hR": (.33, .05, 1.42)}), (48, {**aim, "hR": (.05, -.02, 1.43), "draw": 1., "cro": (-20, -4, 0)}), (55, {**aim, "hR": (.04, -.02, 1.43), "draw": 1.}),
                (57, {**aim, "hR": (-.10, -.12, 1.44), "draw": 0., "arrow": 0.}), (66, {**aim, "hR": (-.12, -.16, 1.40), "arrow": 0.}), (84, {**lo, "cro": (-16, 0, 0)})])
        if w == "linstock":
            return keyed(f, n, [(0, dict(hR=(.22, -.26, 1.08), wd=(.35, -.1, .9), wg=.35)), (22, dict(hR=(.46, -.20, 1.12), wd=(.97, 0, .02), cro=(14, 12, 0), pel=(.04, 0, -.06), hL=(.0, .30, 1.0))),
                (40, dict(hR=(.48, -.20, 1.10), wd=(.97, 0, -.10))), (47, dict(hR=(.10, -.28, 1.15), wd=(.2, -.2, .95), cro=(-16, -10, 0), pel=(-.10, 0, -.05), hL=(.20, .14, 1.62), hro=(30, 14, 0))),
                (62, dict(hL=(.16, .14, 1.60))), (84, dict(hR=(.22, -.26, 1.08), wd=(.35, -.1, .9), cro=(0, 0, 0), pel=(0, 0, 0), hL=(.10, .27, .88), hro=(0, 0, 0)))])
        g = dict(fL=(.30, .11, 0), fR=(-.12, -.14, 0), yR=-50., prot=(-22, 0, 0), cro=(-14, 4, 0), hro=(30, 6, 0), pel=(.02, 0, -.045))
        if w == "gun":        # stock under the arm, shot at frame 40, then ramming
            return keyed(f, n, [(0, {**g, "hR": (.24, -.16, 1.24), "wd": (1, .12, .16), "wg": .42, "two": .24}), (38, {}), (40, dict(hR=(.14, -.18, 1.27), wd=(1, .10, .30), cro=(-22, -5, 0), pel=(-.02, 0, -.045))),
                (48, dict(hR=(.23, -.16, 1.23), wd=(1, .12, .14), cro=(-14, 4, 0))), (60, dict(hR=(.24, -.04, 1.02), wd=(.35, .10, .95), wg=.55, two=.55, hro=(16, 16, 0))), (66, dict(two=.36)), (71, dict(two=.55)), (76, dict(two=.36)),
                (84, dict(hR=(.24, -.16, 1.24), wd=(1, .12, .16), wg=.42, two=.24, hro=(30, 6, 0)))])
        return keyed(f, n, [(0, {**g, "hR": (.20, -.12, 1.40), "wd": (1, .10, .10), "wu": (0, 0, 1), "wg": .24, "two": .30, "eR": (-.4, -.8, -.5)}), (28, {}), (30, dict(hR=(.15, -.12, 1.42), wd=(1, .10, .15), cro=(-18, 0, 0))),
            (37, dict(hR=(.20, -.12, 1.39), wd=(1, .10, .08), cro=(-14, 4, 0))), (50, dict(hR=(.36, -.09, .90), wd=(.10, 0, -1), wu=(1, 0, 0), wg=.05, two=.10, cro=(0, 34, 0), pel=(-.08, 0, -.16), hro=(10, 10, 0))),   # foot in the stirrup, span
            (62, dict(hR=(.36, -.10, 1.02), cro=(0, 14, 0), pel=(-.02, 0, -.08), wg=.05, two=.10)), (68, {}),
            (84, dict(hR=(.20, -.12, 1.40), wd=(1, .10, .10), wu=(0, 0, 1), wg=.24, two=.30, cro=(-14, 4, 0), pel=(.02, 0, -.045), hro=(30, 6, 0)))])
    # fall: plays once and stays down
    g = dict(fL=(.34, .11, 0), fR=(-.12, -.12, 0), pel=(.04, 0, -.06), prot=(0, 8, 0), hR=(.22, -.28, 1.30), wd=(.5, -.1, .85), hL=(.28, .22, 1.18), wg=.9 if w == "spear" or banner else 0.)
    if var == 1:              # forward, over the knees
        return keyed(f, n, [(0, g), (6, dict(cro=(10, 22, 0), hro=(0, 20, 0), pel=(.10, 0, -.12), hL=(.16, .02, 1.12))), (17, dict(pel=(.16, .02, -.47), prot=(6, 12, 0), cro=(8, 26, 0), fL=(-.20, .13, .03), pL=62., fR=(-.26, -.12, .03), pR=66., hR=(.34, -.24, 1.1))),
            (28, dict(pel=(.30, .03, -.80), prot=(8, 78, 0), cro=(6, 0, 0), hro=(30, -8, 0), fL=(-.52, .16, .04), pL=84., fR=(-.50, -.13, .04), pR=84., hR=(.10, -.34, 1.74), hL=(.12, .30, 1.62), wd=(.1, -.3, 1), sn=(1, .1, .2), eL=(.1, 1, -.3), eR=(.1, -1, -.3))),
            (32, dict(pel=(.30, .03, -.785))), (36, dict(pel=(.30, .03, -.815), prot=(8, 84, 0), cro=(6, -1, 0), hro=(52, -8, 0)))], False)
    return keyed(f, n, [(0, g), (5, dict(cro=(-12, -22, 0), hro=(0, -22, 0), pel=(-.06, 0, -.07), hR=(.10, -.44, 1.52), hL=(.08, .42, 1.50))), (16, dict(pel=(-.26, .02, -.42), prot=(-8, -34, 0), cro=(-8, -14, 0), pL=-8., pR=10., hro=(0, 10, 0))),
        (27, dict(pel=(-.46, .03, -.81), prot=(-10, -84, 0), cro=(-6, -4, 0), fL=(.44, .20, .17), pL=-58., yL=25., fR=(.16, -.20, 0), pR=0., hR=(.02, -.56, 1.46), hL=(.04, .50, 1.22), wd=(.25, -.8, .5), sn=(1, .2, 0), hro=(0, 6, 0))),
        (31, dict(pel=(-.46, .03, -.79), prot=(-10, -80, 0))), (36, dict(pel=(-.46, .03, -.82), prot=(-10, -88, 0), hro=(18, -4, 0), fR=(.22, -.22, 0)))], False)


# ------------------------------------------------------------------ the man
CLEAN_SHAVEN = set()           # kinds ("woman") or (kind, variant) pairs ("azap", 1) without beard and moustache. Empty = everybody as before. Fill it before the figures are made.
def shaven(kind, v): return kind in CLEAN_SHAVEN or (kind, v) in CLEAN_SHAVEN


def look(kind, v):
    d = dict(skirt=.52, tuck=0., quilt=0., coat=A, coatcol=(1, 1, 1), sleeve=A, forearm=A, trouser=B_, tcol=(1, 1, 1), baggy=1.0, boot=LEATHER, sash=B_, sashcol=(1, 1, 1), hat="", beard=1,
             plate=None, arms=0, side="sabre", quiver=0, bulk=1.0)
    if kind == "janissary": d.update(skirt=.74, tuck=.30, hat="bork", quiver=v != 1, beard=v != 2, boot=(.17, .08, .025) if v else (.12, .02, .014), baggy=1.15)
    if kind == "ottoman_standard": d.update(skirt=.74, tuck=.0, hat="bork" if v == 0 else "turban", baggy=1.15, boot=(.12, .02, .014))
    if kind == "azap": d.update(hat=("turban", "cap", "chichak")[v], quilt=(0, 1, 0)[v], skirt=(.40, .46, .50)[v], baggy=1.3, plate="mail" if v == 2 else None, quiver=v == 0, beard=v != 1, sash=0, sashcol=((.28, .235, .16), (.10, .05, .03), (.13, .03, .02))[v])
    if kind == "gunner": d.update(hat=("skullcap", "wrap")[v], skirt=.20, forearm=0, baggy=1.45, side=None, sash=0, sashcol=((.13, .03, .02), (.12, .08, .05))[v], beard=1)
    if kind == "torchbearer": d.update(hat=("turban", "cap")[v], quilt=v, skirt=(.40, .46)[v], baggy=1.3, beard=1 - v, sash=0, sashcol=(.28, .235, .16), side="sabre")
    if kind == "miner": d.update(hat=("skullcap", "wrap")[v], skirt=.26, forearm=0, baggy=1.2, side=None, sash=0, sashcol=(.10, .07, .045), beard=1)
    if kind == "engineer": d.update(hat="felt", skirt=.70, baggy=.85, side=None, sash=0, sashcol=LEATHER, beard=1, boot=LEATHER)       # dark gown and felt cap of a western craftsman: assumed
    if kind == "woman": d.update(hat="veil", skirt=.86, baggy=.9, side=None, sash=0, sashcol=(.10, .07, .045), beard=0, bulk=.92, boot=LEATHER)      # long wool dress and linen veil: assumed
    if kind.startswith("byz"): d.update(hat=("kettle", "conical", "kettle")[v], quilt=1, skirt=.44, baggy=.92, side="sword", sash=0, sashcol=LEATHER, plate=(None, "lamellar", "mail")[v], beard=1, bulk=1.05)
    if kind == "genoese": d.update(hat=("sallet", "barbute", "sallet")[v], quilt=(0, 0, 1)[v], skirt=(.24, .16, .30)[v], baggy=.80, side="sword", sash=0, sashcol=LEATHER, plate=("brig", "plate", None)[v], arms=v == 1, beard=0, bulk=1.03)
    return d


def limb(F, a, k, b, s0, s1, n, r, m, side, **kw):
    """Loft along a two-bone limb between s0 and s1 (0 root, 1 joint, 2 end); r = list of (s, radius)."""
    s = np.linspace(s0, s1, n); r = np.array(r, float); d1, d2 = k - a, b - k
    P = np.where(s[:, None] <= 1, a + d1 * s[:, None], k + d2 * (s[:, None] - 1))
    w = np.exp(-((s - 1) / .16) ** 2)[:, None]; P = P + (.5 * (a + (b - a) * .5) + .5 * k - k) * .16 * w     # round the joint
    t = np.clip((s - .8) / .4, 0, 1)[:, None]; T = unit(d1) * (1 - t) + unit(d2) * t; T /= np.linalg.norm(T, axis=1)[:, None]
    X = np.cross(np.broadcast_to(side, T.shape), T); X /= np.linalg.norm(X, axis=1)[:, None] + 1e-9
    R = np.interp(s, r[:, 0], r[:, 1])
    F.loft(P, X, np.cross(T, X), R, R * .94, m, **kw)


def man(F, kind, v, act, f):
    P, K = pose(kind, v, act, f), look(kind, v); w, off = held(kind, v, act); q = F.q
    Rp = rot(*P["prot"]); O = P["pel"] + V(0, 0, REST); Rc = Rp @ rot(*P["cro"]); Rh = Rc @ rot(*P["hro"])
    W = O + Rp @ V(0, 0, .11); bk = K["bulk"]
    rest = V(0, 0, REST + .11); carry = (lambda x: x) if P["abs"] else (lambda x: W + Rc @ (x - rest)); turn = (lambda d: d) if P["abs"] else (lambda d: Rc @ d)
    # legs
    legs = []
    for s, y in (("L", 1), ("R", -1)):
        Rf = rot(P["y" + s], P["p" + s]); ankle = P["f" + s] + Rf @ V(-.13, 0, .08); hip = O + Rp @ V(0, .092 * y, -.03)
        pole = Rp @ V(1, .18 * y, 0) + .35 * rot(P["y" + s])[:, 0]
        knee = ik(hip, ankle, LG, LG, pole); legs.append((hip, knee, ankle)); side = unit(np.cross(pole, ankle - hip) * -1)
        b = K["baggy"]; ph = 1.3 * y + np.linspace(0, 2, 10)
        plate = K["arms"]
        limb(F, hip, knee, ankle, .10, 1.62, 10, [(0, .072), (.15, .080 * min(b, 1.1)), (.45, .085 * b), (.8, .070 * b), (1, .066 * b), (1.25, .066 * b), (1.45, .060 * min(b, 1.15)), (1.62, .048)], 12, side, slot=K["trouser"], col=K["tcol"],
             rip=(.045 * b if b > .85 else .010, 3, ph * 2.2), caps=(False, False), shade=(np.linspace(.62, 1.05, 10)[:, None] * (1 + (.25 if b > .85 else .06) * np.cos(3 * np.linspace(0, 2 * PI, F.seg(12), endpoint=False)[None] + (ph * 2.2)[:, None]))))
        if plate:             # cuisse, poleyn, greave [MET-type Italian harness]
            limb(F, hip, knee, ankle, .30, .86, 5, [(0, .092), (.9, .076)], 12, side, col=STEEL, mat=1, caps=(False, False)); F.ball(knee + unit(pole) * .012, frame_z(ankle - hip, pole), (.074, .072, .075), 10, 6, col=STEEL, mat=1)
            limb(F, hip, knee, ankle, 1.14, 1.92, 7, [(1.1, .062), (1.35, .070), (1.75, .050), (2, .048)], 12, side, col=STEEL, mat=1, caps=(False, False))
        else: limb(F, hip, knee, ankle, 1.38, 2.0, 6, [(1.38, .067), (1.42, .069), (1.7, .056), (1.9, .047), (2, .046)], 11, side, col=K["boot"], caps=(True, False), shade=np.array([1.5, 1.3, 1, 1, .8, .7])[:, None])
        x = np.array([-.062, -.045, .01, .06, .11, .155, .195]); hw = np.array([.022, .036, .038, .042, .047, .042, .016]); hh = np.array([.040, .055, .062, .044, .032, .026, .012])
        F.loft(ankle + np.stack([x, 0 * x + .006 * y, -.08 + hh], 1) @ Rf.T, Rf[:, 1], Rf[:, 2], hw, hh, 9, col=STEEL if plate else np.array(K["boot"]) * .75, mat=1 if plate else 0)
    # skirt: cloth over an envelope of the legs, in the pelvis frame
    Lk = K["skirt"]; nr = 8 if q == 1 else 5; m = F.seg(30, 14); th = np.linspace(0, 2 * PI, m + 1)
    d = np.linspace(0, 1, nr) * Lk; gap = np.zeros(nr) if not K["tuck"] else .04 + .55 * (d / Lk) ** 1.5
    TH = gap[:, None] + (2 * PI - 2 * gap[:, None]) * (th / (2 * PI)); U = np.stack([np.cos(TH), np.sin(TH)], -1)
    samp = [(np.concatenate([h + (k - h) * np.linspace(0, 1, 8)[:, None], k + (a - k) * np.linspace(.12, 1, 8)[:, None]]) - O) @ Rp for h, k, a in legs]
    R = [((U * np.array([.128, .168])) ** 2).sum(-1) ** .5 * bk + d[:, None] * .10]
    for S in samp:
        wt = np.exp(-((S[None, :, 2] + d[:, None]) / .06) ** 2) + 1e-7; c = (wt[..., None] * S[None, :, :2]).sum(1) / wt.sum(1)[:, None]
        ln = np.linalg.norm(c, axis=1)[:, None] + 1e-6; R.append(ln * np.clip((U * c[:, None]).sum(-1) / ln, 0, 1) ** 2.4 + .088 * min(K["baggy"], 1.25) + (.034 if Lk > .6 else .018))
    kk = 38.; R = np.log(sum(np.exp(kk * r) for r in R)) / kk - .012; top = ((U * np.array([.120, .157])) ** 2).sum(-1) ** .5 * bk; e0 = np.clip(d / .08, 0, 1)[:, None] ** .7; R = top * (1 - e0) + R * e0
    e = (d / Lk)[:, None]; fold = np.cos(8 * TH + .7 + P["sway"] * .5 * e) * .6 + np.cos(5 * TH + 2 - P["sway"] * .4 * e) * .5
    R = R + fold * (.004 + .034 * e ** .8 * (Lk / .5) ** .5)
    down = Rp.T @ V(0, 0, -1); lag = np.clip(down[:2] * .75, -.75, .75) * d[:, None] + np.stack([0 * d, P["sway"] * .02 * (d / Lk)], 1)
    front = np.clip(np.cos(TH), 0, 1) ** 2 * K["tuck"] * e ** 1.5
    Z = -d[:, None] + front + .008 * np.cos(9 * TH) * e
    G = np.concatenate([U * R[..., None] + lag[:, None], Z[..., None]], -1)
    G[..., 2] += .02
    G = O + G @ Rp.T
    sh = (1 + .45 * fold * (.35 + .65 * e)) * (.72 + .36 * np.clip(e * 4, 0, 1) - .22 * e ** 3)
    if q == 1 and Lk > .3: sh[-1] *= .75
    col, slot, mat = K["coatcol"], K["coat"], 0
    if K["plate"] == "plate": col, slot, mat, sh = STEEL, 0, 1, np.ones_like(sh)       # fauld
    F.grid(G[::-1], col, slot, mat, closed=False, shade=sh[::-1], pat=int(K["quilt"]) if mat == 0 else 0)
    if K["plate"] == "mail":      # mail shirt edge below the belt
        n3 = max(2, nr // 2); F.grid((O + ((G[:n3] - O) @ Rp * V(1.05, 1.05, 1)) @ Rp.T)[::-1], MAILC, 0, 1, closed=False, pat=2)
    # torso
    z = np.array([-.09, 0, .06, .11, .18, .26, .34, .40, .435, .465, .50]); rx = np.array([.125, .128, .116, .112, .122, .134, .134, .118, .090, .062, .052]); ry = np.array([.165, .165, .152, .148, .160, .176, .182, .160, .112, .072, .056])
    u = np.clip((z - .04) / .14, 0, 1)[:, None]
    C = (O + np.outer(z, Rp[:, 2])) * (1 - u) + (W + np.outer(z - .11, Rc[:, 2]) + np.outer(np.array([0, 0, 0, 0, .004, .008, .004, -.004, -.006, -.002, .004]), Rc[:, 0])) * u
    X = Rp[:, 0] * (1 - u) + Rc[:, 0] * u; X /= np.linalg.norm(X, axis=1)[:, None]; T = Rp[:, 2] * (1 - u) + Rc[:, 2] * u; Y = np.cross(T, X); Y /= np.linalg.norm(Y, axis=1)[:, None]
    F.loft(C, X, Y, rx * bk, ry * bk, 26, col=K["coatcol"], slot=K["coat"], caps=(False, True), pat=int(K["quilt"]), rip=(np.array([.03, .03, .045, .045, .035, .022, .014, .008, 0, 0, 0]) * (.5 if K["quilt"] else 1), 6, z * 11),
           shade=(np.array([.6, .7, .75, .8, .95, 1.05, 1.08, 1.1, 1.05, .85, .7])[:, None] * (1 + .24 * np.cos(6 * np.linspace(0, 2 * PI, F.seg(26), endpoint=False)[None] + (z * 11)[:, None]) * (z < .33)[:, None])))
    pl = K["plate"]
    if pl:
        i = slice(3, 9); g = 1.075; kw = dict(caps=(False, False))
        if pl == "mail": F.loft(C[i], X[i], Y[i], rx[i] * bk * g, ry[i] * bk * g, 18, col=MAILC, mat=1, pat=2, **kw)
        elif pl == "plate":
            bulge = np.array([1.05, 1.14, 1.20, 1.14, 1.08, 1.08]); F.loft(C[i], X[i], Y[i], rx[i] * bulge * 1.06, ry[i] * 1.09, 20, col=STEEL, mat=1, **kw)
        elif pl == "brig":        # cloth-covered plates with rows of rivets
            F.loft(C[i], X[i], Y[i], rx[i] * 1.10, ry[i] * 1.09, 20, slot=A, **kw)
            if q == 1:
                for r in range(4):
                    for a in np.linspace(-1.25, 1.25, 7):
                        j = 3 + r; c = C[j] * .5 + C[j + 1] * .5 + (X[j] * math.cos(a) * (rx[j] + rx[j + 1]) / 2 * 1.10 + Y[j] * math.sin(a) * (ry[j] + ry[j + 1]) / 2 * 1.09)
                        n_ = unit(X[j] * math.cos(a) + Y[j] * math.sin(a)); s_ = frame_z(n_, Rc[:, 2]); F.loft([c - n_ * .002, c + n_ * .007], s_[:, 0], s_[:, 1], (.009, .005), (.009, .005), 4, col=GOLD, mat=1, caps=(False, True))
        else:                     # lamellar: overlapping rows
            rows = np.repeat(np.linspace(0, 5, 7), 2)[1:-1]; ii = 3 + rows; k = np.arange(len(rows)) % 2
            lerp = lambda M: np.array([M[int(t)] * (1 - t % 1) + M[min(int(t) + 1, 10)] * (t % 1) for t in ii])
            F.loft(lerp(C), lerp(X), lerp(Y), lerp(rx) * (1.07 + .05 * k), lerp(ry) * (1.06 + .05 * k), 20, col=(.40, .36, .30), mat=1, rip=(.012, 20, 0), **kw)
    if q == 1 and kind in ("janissary", "ottoman_standard"):      # frogging and collar edge down the chest
        for zc in np.linspace(.17, .40, 6):
            c = W + Rc @ V(.128 * (1 - max(0, zc - .32) * 1.6) + .008, 0, zc - .11); F.loft([c - Rc[:, 1] * .055, c + Rc[:, 1] * .055], Rc[:, 2], Rc[:, 0], .007, .007, 4, col=(.55, .40, .15))
    wz = O + Rp @ V(0, 0, .055); broad = kind in ("janissary", "azap", "gunner", "ottoman_standard"); hs = .050 if broad else .022
    F.loft([wz + Rp[:, 2] * t * hs for t in (-1, -.6, 0, .6, 1)], Rp[:, 0], Rp[:, 1], np.array([.118, .134, .138, .134, .118]) * bk, np.array([.155, .170, .174, .170, .155]) * bk, 18, slot=K["sash"], col=K["sashcol"], caps=(False, False),
           rip=(.022, 5, np.arange(5) * 1.3) if broad else None)
    # head
    N = W + Rc @ V(.0, 0, .375); H = N + Rh @ V(.018, 0, .125)
    F.loft([N - Rc[:, 2] * .05, N + Rc[:, 2] * .02, H - Rh[:, 2] * .05], Rh[:, 0], Rh[:, 1], (.056, .050, .050), (.058, .050, .048), 10, col=np.array(SKIN) * .6, caps=(False, False))
    at = lambda *a: H + Rh @ V(*a)
    a = np.linspace(.1, PI - .1, 12 if q == 1 else 7); hz = -np.cos(a) * .118; sx = np.sin(a) * .094; sy = np.sin(a) * .076
    sx = sx * np.where(hz < 0, 1 - .10 * (hz / .118) ** 2, 1); jx = .012 * np.clip(-hz / .118, 0, 1)
    F.loft(H + np.outer(hz, Rh[:, 2]) + np.outer(jx, Rh[:, 0]), Rh[:, 0], Rh[:, 1], sx, sy, 16, col=SKIN)
    helm = K["hat"]
    if q == 1:
        F.loft([at(.080, 0, .030), at(.094, 0, .012), at(.111, 0, -.022), at(.094, 0, -.034)], -Rh[:, 1], (Rh @ V(-.6, 0, .8)) * -1, (.007, .010, .015, .010), (.008, .010, .010, .006), 6, col=np.array(SKIN) * 1.12)
        for y in (-1, 1):
            F.ball(at(.081, .031 * y, .016), Rh, (.0105, .013, .006), 5, 4, col=(.05, .025, .016)); F.ball(at(.086, .031 * y, .032), Rh, (.009, .022, .006), 6, 4, col=HAIR)
            if helm not in ("barbute", "sallet"): F.ball(at(-.005, .077 * y, .0), Rh, (.018, .008, .028), 6, 4, col=np.array(SKIN) * .95)
        if shaven(kind, v): F.loft([at(.084, -.024, -.058), at(.0935, -.009, -.057), at(.0935, .009, -.057), at(.084, .024, -.058)], Rh[:, 2], Rh[:, 0], (.002, .006, .006, .002), (.002, .005, .005, .002), 5, col=np.array(SKIN) * (.70, .48, .46))      # a mouth
        else: F.loft([at(.086, -.042, -.050), at(.103, -.018, -.040), at(.104, .018, -.040), at(.086, .042, -.050)], Rh[:, 2], Rh[:, 0], (.004, .010, .010, .004), (.004, .009, .009, .004), 5, col=HAIR)
    if K["beard"] and not shaven(kind, v): F.ball(at(.030, 0, -.078), Rh @ rot(0, -14), (.072, .066, .062), 11, 7, col=np.array(HAIR) * 1.4, rip=(.04, 7, 0))
    hat(F, helm, Rh, at, q, K)
    # arms
    if P["two"]:
        P = dict(P); hw_ = carry(P["hR"]); P["hL"] = None; lh = hw_ + unit(turn(P["wd"])) * P["two"]
    else: lh = carry(P["hL"])
    hands = {}
    for s, y, hp in (("L", 1, lh), ("R", -1, carry(P["hR"]))):
        sh_ = W + Rc @ V(0, .178 * y * bk, .272); pole = turn(P["e" + s]); el = ik(sh_, hp, UL, FA, pole); side = unit(np.cross(pole, hp - sh_)); hands[s] = (hp, el)
        qk = (.025, 3, np.linspace(0, 8, 12)) if K["quilt"] else (np.array([.0, .02, .03, .05, .07, .09, .09, .08, .06, .06, .05, .03]), 3, np.linspace(0, 11, 12))
        wide = .066 if kind in ("janissary", "ottoman_standard") else .058
        F.ball(sh_ + Rc @ V(0, -.016 * y, -.012), frame_z(el - sh_, Rc[:, 0]), (.063 * bk, .061 * bk, .076), 11, 7, slot=K["sleeve"], shade=1.08, pat=int(K["quilt"]))
        limb(F, sh_, el, hp, 0, 1.80 if K["forearm"] else 1.12, 12, [(0, .046), (.12, .060 * bk), (.3, .068 * bk), (.8, .058 * bk), (1, .056 * bk), (1.25, .054 * bk), (1.8, .040 if wide < .06 else .046)], 11, side, slot=K["sleeve"], rip=qk, caps=(False, True), pat=int(K["quilt"]))
        if not K["forearm"]: limb(F, sh_, el, hp, 1.05, 1.84, 6, [(1, .041), (1.25, .045), (1.6, .034), (1.84, .027)], 9, side, col=SKIN)
        if K["arms"]:
            F.ball(sh_ + Rc @ V(.0, .012 * y, .012), frame_z(el - sh_, Rc[:, 0]), (.098, .092, .098), 12, 7, col=STEEL, mat=1); F.ball(el, frame_z(hp - sh_, pole), (.062, .060, .062), 9, 5, col=STEEL, mat=1)
            limb(F, sh_, el, hp, .35, .85, 4, [(0, .066), (1, .060)], 11, side, col=STEEL, mat=1, caps=(False, False)); limb(F, sh_, el, hp, 1.15, 1.84, 4, [(1, .058), (1.84, .042)], 11, side, col=STEEL, mat=1, caps=(False, False))
        fd = unit(hp - el); gr = frame_z(fd, side)
        glove = dict(col=STEEL, mat=1) if K["arms"] else dict(col=SKIN)
        F.loft([hp + fd * t for t in (-.065, -.045, -.015, .015, .038, .046)], gr[:, 0], gr[:, 1], (.022, .028, .036, .037, .027, .008), (.020, .022, .030, .031, .024, .008), 8, **glove)
        if q == 1: F.loft([hp + gr[:, 0] * .024 + fd * t for t in (-.035, -.01, .02, .034)], gr[:, 0], gr[:, 1], (.010, .013, .011, .005), (.010, .013, .011, .005), 5, **glove)
    # worn gear
    if K["side"]:
        run = act in ("run", "march"); d_ = Rp @ V((-.62 if run else -.45) * (1 - min(1, max(0, P["prot"][1] - 20) / 50)), .12, -.78 + .05 * P["sway"])
        F.put(part("scab" + K["side"], q, scabbard(.26 if K["side"] == "sabre" else 0)), frame_z(d_, Rp @ V(.8, 0, -.45)), O + Rp @ V(.05, .215 * bk, .055))
    if K["quiver"] or off == "bow": F.put(part("quiver", q, mk_quiver), frame_z(Rp @ V(.22, -.10, 1), Rp @ V(1, 0, 0)), O + Rp @ V(-.17, -.20, -.46))
    if act == "climb":
        if kind in ("azap", "janissary", "byzantine"): F.put(part(*shield(kind, v, q)), frame_z(Rc @ V(0, .15, 1), Rc @ V(-1, 0, 0)), W + Rc @ V(-.19, 0, .20))
        if w in ("banner", "tugh"): w_ = Rc @ V(.05, .22, 1); flag(F, kind, v, w, W + Rc @ V(-.17, 0, .1) - unit(w_) * 1.1, unit(w_), f, act, q)
        return P
    # weapons in the hands
    hp = hands["R"][0]; wd = unit(turn(P["wd"]))
    if w in ("banner", "tugh"): flag(F, kind, v, w, hp - wd * P["wg"], wd, f, act, q)
    elif w == "arrow":
        # always in the topology; parked inside the quiver when not on the string
        nk = hp + wd * 0; bowhand = lh
        if P["arrow"] > .5: F.put(part("arrow", q, mk_arrow), frame_z(bowhand + V(0, -.02, .03) - hp, EZ), nk)
        else: F.put(part("arrow", q, mk_arrow), frame_z(Rp @ V(-.22, .10, -1), EX), O + Rp @ V(-.05, -.25, .13))
    elif w: F.put(part(w, q, dict(spear=mk_spear, lever=mk_lever, linstock=mk_linstock, torch=mk_torch, lamp=mk_lamp, pick=mk_pick, poleaxe=mk_poleaxe, sabre=mk_sabre, sword=mk_sword, gun=mk_gun, xbow=mk_xbow)[w]), frame_z(wd, turn(P["wu"])), hp - wd * P["wg"])
    if w == "torch":          # three crossed cards, upright whatever the stick does; trailing when he moves
        o = hp + wd * (.76 - P["wg"]); lean = dict(march=.10, run=.34).get(act, 0.)
        for i in range(3):
            e = V(math.cos(i * PI / 3), math.sin(i * PI / 3), 0) * .20
            G = np.array([[o + e * u + V(-lean * z * z, 0, z * .62 - .06) for u in (-1, 1)] for z in np.linspace(0, 1, 4)]); F.grid(G, mat=3, closed=False, uv=np.array([[(u, z) for u in (0, 1)] for z in np.linspace(0, 1, 4)]))
    if act == "throw" or (kind == "woman" and act == "march"):       # the stone, shrunk out of sight inside the chest between throws
        on = act != "throw" or f <= THROW_AT or f >= 40; c = (hands["L"][0] + hands["R"][0]) / 2 + (V(0, 0, .03) if on else 0); k = 1. if on else .002
        if not on: c = W
        F.ball(c, rot(20, 15, 10), np.array([.125, .115, .10]) * k, 7, 5, col=(.30, .26, .20), flat=True)
    if w == "xbow":           # string
        R_ = frame_z(wd, turn(P["wu"])); o = hp - wd * P["wg"]; F.tube([o + R_ @ V(.03, -.325, .645), o + R_ @ V(.035, 0, .635), o + R_ @ V(.03, .325, .645)], .004, 4, col=LINEN)
    if off == "bow": bow(F, lh, hands["R"][0], turn(P["bd"]), P["draw"], turn(V(1, 0, 0)))
    if off in ("kalkan", "scutum"):
        n_ = unit(turn(P["sn"])); F.put(part(*shield(kind, v, q)), frame_z(turn(V(0, 0, 1)) - n_ * (n_ @ turn(V(0, 0, 1))), n_), lh * .72 + hands["L"][1] * .28 + n_ * .07)
    return P


def shield(kind, v, q):
    if kind == "byzantine": t = 5 if v == 1 else 4; return "scut%d" % t, q, mk_scutum(t)
    t = 6 if v == 1 else 3; return "kalk%d" % t, q, mk_kalkan(t)


def bow(F, h, string, up, draw, fwd):
    """Composite recurve c. 1.15 m strung (assumed); the limbs bend as the string comes back."""
    back = string - h if draw > .02 else -fwd; f = unit(fwd - 0 * back) if draw < .02 else unit(-back)
    t = unit(up - f * (up @ f)); s = np.linspace(-1, 1, 17 if F.q == 1 else 9); a = abs(s)
    x = -.04 - .16 * (a - .1).clip(0) ** 1.4 - .20 * draw * a ** 1.6 + .17 * (a - .72).clip(0) * (1 - .4 * draw) + .04; z = s * (.60 - .09 * draw)
    P = h + np.outer(x, f) + np.outer(z, t); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S = np.cross(t, f); X = np.cross(np.broadcast_to(S, T.shape), T)
    F.loft(P, X, np.cross(T, X), .012 - .006 * a, .017 - .009 * a ** 2, 6, col=(.15, .06, .025))
    mid = string if draw > .02 else (P[0] + P[-1]) / 2
    mid = (P[0] + P[-1]) / 2 * (1 - min(1, draw * 3)) + mid * min(1, draw * 3)
    F.tube([P[0], mid, P[-1]], .003, 3, col=LINEN)


def flag(F, kind, v, w, butt, d, f, act, q):
    top = "tugh" if w == "tugh" else "cross" if kind[0] == "b" else "spike"
    F.put(part("pole" + top, q, mk_pole(top)), frame_z(d, EX), butt); n = FRAMES[act]; k = max(1, round(n / 24)); ph = 2 * PI * f / n
    if w == "tugh":           # three horsetails under the ball, swinging
        for i in range(3):
            a0 = i * 2.1 + .4; t = np.linspace(0, 1, 7); o = butt + d * (3.36 - .10 * i)
            C = o + np.outer(t * .05, V(math.cos(a0), math.sin(a0), 0)) + np.outer(t * .62, V(0, 0, -1)) + np.outer(t ** 2, V(-.14 + .05 * math.sin(k * ph + i), .06 * math.sin(k * ph * 1 + 2 * i), 0))
            F.loft(C, EX, -EY, .022 + .05 * np.sin(PI * t ** .8) * (1 - .3 * t), .022 + .045 * np.sin(PI * t ** .8), 9, col=((.20, .02, .015), HAIR, (.20, .02, .015))[i], rip=(.10, 5, t * 3))
        return
    nu, nv = (18, 9) if q == 1 else (9, 5); u, vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); wx, hy = 1.35, 1.0
    fly = unit(V(-.80, .60, 0) if act != "idle" else V(-.35, .94, 0)); side = np.cross(EZ, fly)
    wave = np.sin(2 * PI * 1.15 * u - k * ph + vv * .9) * .115 * u ** .75 + .04 * np.sin(2 * PI * 2.3 * u - 2 * k * ph + 2 * vv) * u
    P = butt + d * 2.33 + vv[..., None] * d * hy + (u * wx * .95)[..., None] * fly + wave[..., None] * side - (.16 * u ** 1.6 + .02 * np.sin(6 * u + vv * 5))[..., None] * EZ
    tile = 2 if kind[0] == "o" else (0, 1)[v]; uv = np.array([[cell(tile, a, b) for a, b in zip(r, s)] for r, s in zip(u, vv)])
    F.grid(P, mat=2, closed=False, uv=uv, shade=1 + .22 * np.cos(2 * PI * 1.15 * u + vv * .9))


def hat(F, h, R, at, q, K):
    X, Y, Z = R.T; ring = lambda prof, m=16, **kw: F.loft([at(p[2] if len(p) > 2 else 0, 0, p[1]) for p in prof], X, Y, np.array([p[0] for p in prof]) * 1.0, np.array([p[0] for p in prof]) * .84, m, **kw)
    def tail(col, mat, z0=.02, z1=-.17, r1=.155, m=18):         # cloth or mail curtain, open at the face
        t = np.linspace(0, 1, 5); F.loft([at(-.015, 0, z0 + (z1 - z0) * a) for a in t][::-1], X, Y, (.108 + (r1 - .108) * t ** 1.5)[::-1], (.092 + (r1 * 1.12 - .092) * t ** 1.5)[::-1], m, arc=(.72, 2 * PI - .72), col=col, mat=mat, pat=2 if mat else 1)
    def dome(z0, z1, r, col=STEEL, mat=1, tip=0, x=-.004, **kw):
        a = np.linspace(0, PI / 2 - .08, 7 if q == 1 else 4); p = [(r * math.cos(b) ** .85, z0 + (z1 - z0) * math.sin(b), x) for b in a]
        if tip: p += [(.012, z1 + tip * .35, x), (.003, z1 + tip, x)]
        ring(p, 18, col=col, mat=mat, caps=(False, True), **kw)
    if h == "bork":           # white felt sleeve rising from a banded brow and folded down the neck [BM], [Z]
        ring([(.100, .022), (.107, .030), (.107, .078), (.102, .086)], 18, col=(.30, .17, .035), caps=(False, False))
        x = np.array([0, -.003, -.012, -.030, -.062, -.108, -.146, -.166, -.174, -.176, -.172]); z = np.array([.078, .115, .160, .202, .234, .240, .210, .155, .08, -.01, -.11])
        th = np.array([.099, .096, .090, .080, .062, .046, .036, .030, .026, .024, .020]); wd = np.array([.084, .086, .088, .090, .092, .094, .095, .096, .098, .102, .106])
        C = np.stack([at(a, 0, b) for a, b in zip(x, z)]); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; Yb = np.broadcast_to(Y, T.shape); Xb = np.cross(Yb, T)
        F.loft(C, Xb, np.cross(T, Xb), th, wd, 16, col=FELT, rip=(np.linspace(0, .05, 11), 4, 0), shade=np.array([.75, .95, 1, 1.02, 1.05, 1.05, .95, .88, .86, .84, .7])[:, None])
        F.loft([at(.104, 0, .025), at(.110, 0, .10), at(.102, 0, .165)], X, Y, (.010, .012, .015), (.012, .013, .017), 6, col=GOLD, mat=1)
    elif h in ("turban", "wrap"):
        col = LINEN if h == "wrap" else (.42, .37, .28)
        if h == "turban": ring([(.092, .05), (.080, .12), (.055, .165), (.012, .185)], 12, col=REDCAP)
        else: ring([(.095, .04), (.082, .10), (.045, .13), (.008, .135)], 12, col=col)
        for i, (zz, r, t, tl) in enumerate(((.052, .096, .030, 10), (.080, .094, .031, -13), (.104, .078, .025, 6))[:3 if h == "turban" else 2]):
            a = np.linspace(0, 2 * PI, F.seg(20, 9)); Q = rot(0, tl * .6, tl); r_ = r if h == "turban" else r * .97
            F.tube([at(*(Q @ V(r_ * math.cos(b), r_ * .86 * math.sin(b), 0) + V(-.004, 0, zz))) for b in a], t * (1 + .10 * np.cos(a * 5 + i)) * (1 if h == "turban" else .72), 7, col=np.array(col) * (1, .93, 1.05)[i], caps=(False, False), rip=(.07, 3, a * 4))
    elif h == "veil":
        t = np.linspace(0, 1, 6); F.loft([at(-.012 - .03 * a, 0, .05 - .30 * a) for a in t][::-1], X, Y, (.108 + .045 * t ** 1.4)[::-1], (.094 + .075 * t ** 1.4)[::-1], 20, arc=(.62, 2 * PI - .62), slot=B_, rip=(.02 * t[::-1], 9, t * 2))
        dome(.035, .128, .110, col=(1, 1, 1), mat=0, slot=B_)
    elif h == "cap": ring([(.103, .025), (.110, .035), (.110, .060), (.098, .068), (.088, .125), (.052, .172), (.010, .185)], 16, col=REDCAP, rip=(.012, 8, 0))
    elif h == "felt": ring([(.108, .022), (.122, .030), (.124, .062), (.106, .070), (.100, .100), (.070, .135), (.010, .145)], 16, col=(.075, .055, .045), rip=(.015, 6, 0))
    elif h == "skullcap": ring([(.101, .032), (.103, .05), (.090, .095), (.055, .128), (.01, .138)], 14, col=(.34, .27, .18), rip=(.015, 8, 0))
    elif h in ("chichak", "conical"):      # Turkish and Balkan conical helmets with a mail curtain
        tail(MAILC, 1); dome(.022, .165, .113, tip=.075 if h == "chichak" else .03, rip=(.02, 12, 0) if h == "chichak" else None); ring([(.116, .018), (.119, .025), (.119, .042), (.114, .046)], 18, col=GOLD if h == "chichak" else IRON, mat=1, caps=(False, False))
        if h == "chichak": F.loft([at(.114, 0, .07), at(.121, 0, 0), at(.118, 0, -.045)], Y, X, (.006, .008, .012), (.003, .003, .003), 4, col=STEEL, mat=1)
    elif h == "kettle":       # chapel de fer / Palaiologan kettle hat (Kremlin example, 13th-14th c.)
        tail((.30, .25, .17) if K["plate"] is None else MAILC, 0 if K["plate"] is None else 1); dome(.045, .165, .110)
        ring([(.172, .012), (.178, .018), (.115, .056), (.108, .060)], 22, col=STEEL, mat=1, caps=(False, False)); ring([(.168, .010), (.108, .046)], 22, col=IRON, mat=1, caps=(False, False))
    elif h == "sallet":       # Italian archer's sallet, open face, drawn out behind [MET]
        t = np.linspace(0, 1, 5); F.loft([at(-.012 - .045 * a ** 1.5, 0, .055 - .16 * a) for a in t][::-1], X, Y, (.116 + .030 * t ** 2)[::-1], (.097 + .010 * t ** 2)[::-1], 20, arc=(.95, 2 * PI - .95), col=STEEL, mat=1)
        dome(.045, .150, .118); F.ball(at(-.01, 0, .15), R, (.075, .007, .016), 8, 5, col=STEEL, mat=1); ring([(.119, .040), (.123, .045), (.123, .054), (.118, .058)], 18, col=STEEL, mat=1, caps=(False, False))
    elif h == "barbute":      # Italian barbute, T-shaped opening
        t = np.linspace(0, 1, 5); F.loft([at(-.004, 0, .035 - .175 * a) for a in t][::-1], X, Y, (.117 + .004 * t - .012 * np.sin(PI * t))[::-1], (.098 - .004 * t + .012 * t ** 3)[::-1], 22, arc=(.34, 2 * PI - .34), col=STEEL, mat=1)
        dome(.030, .152, .117); F.loft([at(.114, 0, .05), at(.121, 0, 0), at(.120, 0, -.03)], Y, X, (.012, .009, .008), (.004, .004, .004), 4, col=STEEL, mat=1); F.ball(at(-.005, 0, .15), R, (.080, .006, .014), 8, 5, col=STEEL, mat=1)


# ------------------------------------------------------------------ bake
_lib = {}                      # (kind, variant, action, lod) -> list of objects, one per frame


def bake(kind, var, act, lod=0):
    key = (kind, var, act, lod) + (("shaven",) if shaven(kind, var) else ())
    if key in _lib:
        try: _lib[key][0].name; return _lib[key]
        except ReferenceError: _lib.clear(); _parts.clear()
    q = (1.0, .5)[lod]; name = f"SOL_{kind}{var}_{act}_L{lod}" + "S" * shaven(kind, var); obs, base = [], None; mats = materials() + ([flame_material()] if kind == "torchbearer" else [])
    for f in range(FRAMES[act]):
        F = Fig(q, f == 0); man(F, kind, var, act, f); v = np.concatenate(F.v)
        if act != "climb": v[:, 2] = np.maximum(v[:, 2], .004)
        v = np.round(v * 2048) / 2048          # half a millimetre: halves the saved file
        if f == 0:
            base = me = bpy.data.meshes.new(f"{name}_{f:03d}"); me.from_pydata(v.tolist(), [], F.f)
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([c for u in F.uv for p in u for c in p], np.float32))
            for m in mats: me.materials.append(m)
            me.polygons.foreach_set("material_index", F.mat)
            me.color_attributes.new("paint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(F.col).astype(np.float32).ravel())
            me.attributes.new("pat", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(F.pat))
            me.shade_smooth(); me.attributes.new("sharp_face", "BOOLEAN", "FACE").data.foreach_set("value", F.flat) if "sharp_face" not in me.attributes else me.attributes["sharp_face"].data.foreach_set("value", F.flat)
        else:
            me = base.copy(); me.name = f"{name}_{f:03d}"
            if len(v) != len(me.vertices): raise RuntimeError(f"{name} frame {f}: topology changed")
        me.attributes["position"].data.foreach_set("vector", v.astype(np.float32).ravel()); me.update()
        obs.append(bpy.data.objects.new(me.name, me))
    _lib[key] = obs; return obs


EXTRA = dict(carry=("azap",), throw=("byzantine", "genoese"), wounded=("genoese",), aid=("genoese",))
ONLY = dict(torchbearer=("idle", "march", "run"), miner=("idle", "march", "attack"), woman=("idle", "march"), engineer=("idle",))
def supported(kind):
    if kind in ONLY: return ONLY[kind]
    return tuple(a for a in ACTIONS if not (kind.endswith("standard") and a == "haul") and kind in EXTRA.get(a, (kind,)))


def build_library(which=None, lod=0):
    """Bake clips ahead of time. which: iterable of (kind, action), default everything. Returns {key: [pose objects]}."""
    for k, a in (which or [(k, a) for k in KINDS for a in supported(k)]):
        for v in range(KINDS[k]): bake(k, v, a, lod)
    return _lib


# ------------------------------------------------------------------ crowds
def _ground_object(ground, box):
    if ground is None or isinstance(ground, bpy.types.Object): return ground
    x0, y0, x1, y1 = box; step = max(.5, max(x1 - x0, y1 - y0) / 160); nx, ny = int((x1 - x0) / step) + 2, int((y1 - y0) / step) + 2
    vs = [(x0 + i * step, y0 + j * step, ground(x0 + i * step, y0 + j * step)) for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new("SOL_ground"); me.from_pydata(vs, [], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)])
    return bpy.data.objects.new("SOL_ground", me)


def _nodes(name, poses, n, loop, speed, start, ground, path, wrap, climb):
    t = bpy.data.node_groups.new(name, "GeometryNodeTree"); N = t.nodes.new; L = t.links.new
    t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi, go = N("NodeGroupInput"), N("NodeGroupOutput")
    def put(s, v): L(v, s) if isinstance(v, bpy.types.NodeSocket) else setattr(s, "default_value", v)
    def M(op, a, b=0., c=0.):
        x = N("ShaderNodeMath"); x.operation = op; put(x.inputs[0], a); put(x.inputs[1], b)
        if len(x.inputs) > 2: put(x.inputs[2], c)
        return x.outputs[0]
    def VM(op, a, b=(0, 0, 0), s=None):
        x = N("ShaderNodeVectorMath"); x.operation = op; put(x.inputs[0], a)
        if s is None: put(x.inputs[1], b)
        else: put(x.inputs["Scale"], s)
        return x.outputs[0]
    def attr(a, typ="FLOAT"):
        x = N("GeometryNodeInputNamedAttribute"); x.data_type = typ; x.inputs["Name"].default_value = a; return x.outputs["Attribute"]
    def obj(o):
        x = N("GeometryNodeObjectInfo"); x.transform_space = "ORIGINAL"; x.inputs["Object"].default_value = o; return x.outputs["Geometry"]
    frame = M("SUBTRACT", N("GeometryNodeInputSceneTime").outputs["Frame"], float(start)); ph = attr("phase"); fl = M("FLOOR", M("ADD", frame, .001))
    pose_i = M("FLOORED_MODULO", M("ADD", fl, ph), n) if loop else M("MINIMUM", M("MAXIMUM", M("SUBTRACT", fl, ph), 0.), n - 1.)
    index = M("ADD", attr("base"), pose_i)
    clock = M("ADD", frame, ph) if climb else frame
    dist = M("MULTIPLY", clock, M("MULTIPLY", attr("rate"), speed / FPS)); pos = N("GeometryNodeInputPosition").outputs[0]; yaw = attr("heading"); keep = None
    if wrap and not path: dist = M("FLOORED_MODULO", dist, wrap)
    if path:
        s = M("ADD", attr("s0"), dist)
        if wrap: s = M("FLOORED_MODULO", s, wrap)
        else: keep = M("LESS_THAN", s, float(path["length"]))
        c = N("GeometryNodeSampleCurve"); c.mode = "LENGTH"; L(obj(path), c.inputs[0]); L(s, c.inputs["Length"])
        T = c.outputs["Tangent"]; pos = VM("ADD", c.outputs["Position"], VM("SCALE", VM("NORMALIZE", VM("CROSS_PRODUCT", (0, 0, 1), T)), s=attr("lat")))
        sep = N("ShaderNodeSeparateXYZ"); L(T, sep.inputs[0]); yaw = M("ADD", M("ARCTAN2", sep.outputs[1], sep.outputs[0]), yaw)
    else: pos = VM("ADD", pos, VM("SCALE", attr("dir", "FLOAT_VECTOR"), s=dist))
    if ground:
        sep = N("ShaderNodeSeparateXYZ"); L(pos, sep.inputs[0]); cb = N("ShaderNodeCombineXYZ"); L(sep.outputs[0], cb.inputs[0]); L(sep.outputs[1], cb.inputs[1]); cb.inputs[2].default_value = 5000
        r = N("GeometryNodeRaycast"); L(obj(ground), r.inputs[0]); put(r.inputs["Source Position"], cb.outputs[0]); r.inputs["Ray Direction"].default_value = (0, 0, -1); r.inputs["Ray Length"].default_value = 10000
        sw = N("GeometryNodeSwitch"); sw.input_type = "VECTOR"; L(r.outputs["Is Hit"], sw.inputs[0]); L(pos, sw.inputs[1]); L(r.outputs["Hit Position"], sw.inputs[2]); pos = sw.outputs[0]
    sp = N("GeometryNodeSetPosition"); L(gi.outputs[0], sp.inputs["Geometry"]); put(sp.inputs["Position"], pos)
    ci = N("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = poses; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    ip = N("GeometryNodeInstanceOnPoints"); L(sp.outputs[0], ip.inputs["Points"]); L(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True; L(index, ip.inputs["Instance Index"])
    if keep: L(keep, ip.inputs["Selection"])
    rz = N("ShaderNodeCombineXYZ"); L(yaw, rz.inputs[2]); e = N("FunctionNodeEulerToRotation"); L(rz.outputs[0], e.inputs[0]); L(e.outputs[0], ip.inputs["Rotation"]); L(attr("size", "FLOAT_VECTOR"), ip.inputs["Scale"])
    L(ip.outputs[0], go.inputs[0]); return t


def _poses(kind, act, lod, variants):
    name = f"SOLP_{kind}_{act}_L{lod}_{''.join(str(v) + 'S' * shaven(kind, v) for v in variants)}"; c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        for v in variants:
            for o in bake(kind, v, act, lod): c.objects.link(o)
    return c


def _emit(coll, kind, act, men, seed, start, lod, ground=None, path=None, wrap=0., travel=True, variants=None, name=None, box=None):
    """men: list of dicts(pos, heading[deg], phase?, s0?, lat?, mirror?)."""
    if kind not in KINDS: raise ValueError(f"kind {kind!r}: choose from {list(KINDS)}")
    if act not in supported(kind): raise ValueError(f"{kind} cannot {act!r}: choose from {supported(kind)}")
    rnd = random.Random(seed); variants = tuple(sorted(variants if variants is not None else range(KINDS[kind]))); n = FRAMES[act]; pal = PALETTE[kind]
    A_ = {k: [] for k in ("base", "phase", "heading", "rate", "s0", "lat")}; V_ = {k: [] for k in ("dir", "size", "dyeA", "dyeB")}
    lean = math.radians(LADDER_LEAN); recent = []
    for i, m in enumerate(men):
        h = math.radians(m["heading"]); rate = rnd.uniform(.92, 1.08) if act == "run" else 1.0
        A_["phase"].append(float(m["phase"] if m.get("phase") is not None else rnd.randrange(n))); A_["heading"].append(h if not path else 0.)
        A_["rate"].append(rate); A_["s0"].append(m.get("s0", 0.)); A_["lat"].append(m.get("lat", 0.))
        V_["dir"] += [math.cos(h) * math.cos(lean), math.sin(h) * math.cos(lean), math.sin(lean)] if act == "climb" else [math.cos(h), math.sin(h), 0]
        # length scale = stride, so it must match rate; height varies freely (haul and climb keep hands on the rope / rungs)
        fix = act in ("haul", "climb"); V_["size"] += [rate, (1 if fix else rnd.uniform(.95, 1.07)) * (-1 if m.get("mirror") else 1), 1 if fix else rnd.uniform(.95, 1.05)]
        while True:           # no two men in a row with the same kit and colours
            v_, p_ = m.get("variant_index", rnd.randrange(len(variants))), m["palette"] % len(pal) if m.get("palette") is not None else rnd.randrange(len(pal))
            if len(men) == 1 or m.get("palette") is not None or (v_, p_) not in recent: break
        recent = (recent + [(v_, p_)])[-2:]; A_["base"].append(v_ * n); a, b = pal[p_]; k, k2 = rnd.uniform(.78, 1.2), rnd.uniform(.75, 1.2); V_["dyeA"] += [c * k for c in a]; V_["dyeB"] += [c * k2 for c in b]
    me = bpy.data.meshes.new(name or f"{kind}_{act}"); me.from_pydata([m["pos"] for m in men], [], [])
    for k, v in A_.items(): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v)
    for k, v in V_.items(): me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v)
    ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob)
    md = ob.modifiers.new("soldiers", "NODES"); md.node_group = _nodes(ob.name, _poses(kind, act, lod, variants), n, act != "fall", SPEED.get(act, 0.) if travel else 0., start, _ground_object(ground, box) if ground else None, path, wrap, act == "climb")
    return ob


def spawn(collection, kind, action, location, heading=90, phase=0, variant=0, palette=None, ground=None, travel=True, start=1, lod=0, limit=0., mirror=False):
    """One man. phase = frames of head start (for fall: frames of delay). ground: function (x, y) -> z or a mesh object.
    Returns the object; keyframe its location to move him by hand. limit: climb/march distance after which he wraps."""
    x, y = location[:2]; z = location[2] if len(location) > 2 else 0.
    if ground is not None and (action not in SPEED or not travel) and callable(ground): z, ground = ground(x, y), None
    r = 40; return _emit(collection, kind, action, [dict(pos=(x, y, z), heading=heading, phase=phase % FRAMES[action] if action not in ("climb", "fall") else phase, variant_index=0, palette=palette, mirror=mirror)],
                         hash((round(x, 2), round(y, 2))) & 0xffff, start, lod, ground if action != "climb" else None, None, limit, travel, (variant,), box=(x - r, y - r, x + r, y + r))


def ranks(collection, kind, action, front, files, rows, heading=90, seed=0, dx=.85, dy=1.25, ground=None, start=1, lod=0, variants=None, step=1, travel=True, seconds=20, gap=0, wobble=.05, palettes=None):
    """A disciplined block: `front` = middle of the first rank, dx between files, dy between ranks, all in step (phase differs by at most `step` frames). gap: files left open in the middle."""
    rnd = random.Random(seed * 31 + 7); h = math.radians(heading); c, s = math.cos(h), math.sin(h); men = []
    for r in range(rows):
        for q in range(files):
            l = (q - (files - 1) / 2) * dx; l += math.copysign(gap * dx / 2, l) + rnd.gauss(0, wobble); a = -r * dy + rnd.gauss(0, wobble); x, y = front[0] + c * a - s * l, front[1] + s * a + c * l
            men.append(dict(pos=(x, y, ground(x, y) if callable(ground) else 0), heading=heading, phase=rnd.randint(0, step), palette=rnd.choice(palettes) if palettes else None))
    xs, ys = [m["pos"][0] for m in men], [m["pos"][1] for m in men]; far = SPEED.get(action, 0) * seconds + 3
    return _emit(collection, kind, action, men, seed, start, lod, ground if action in SPEED and travel else None, None, 0., travel, variants, f"ranks_{kind}_{action}_{seed}", (min(xs) - far, min(ys) - far, max(xs) + far, max(ys) + far))


def crowd(collection, kind, action, area_or_path, count, seed=0, heading=90, ground=None, width=3.6, spacing=None, jitter=None, travel=True, start=1, lod=None,
          loop=False, seconds=20, variants=None, ladder_length=7.0):
    """Many men as one object.
    area_or_path  (x0, y0, x1, y1): filled in loose ranks, all facing `heading`; or a list of 2+ points: a column of `width`
                  metres following the path (loop=True starts again at the beginning, otherwise men vanish at its end);
                  or, for climb, the feet of the ladders. haul always forms two files either side of a rope on the path.
    ground        function (x, y) -> z, or a mesh object in world space; followed while moving (function: sampled for `seconds`).
    lod           0 near, 1 light (default 1 above 200 men; 0 is meant for men nearer than about 12 m). fall: men drop at random moments in the first 3 s."""
    rnd = random.Random(seed * 7919 + 13); lod = (1 if count > 200 else 0) if lod is None else lod; men = []; kw = dict(seed=seed, start=start, lod=lod, travel=travel, variants=variants, name=f"crowd_{kind}_{action}_{seed}")
    ph = lambda: rnd.randrange(90) if action == "fall" else rnd.randrange(FRAMES[action])
    if action == "climb":
        feet = area_or_path; L = round(ladder_length * .86 / (2 * RUNG)) * 2 * RUNG; per = [count // len(feet) + (i < count % len(feet)) for i in range(len(feet))]; cyc = FRAMES["climb"]
        for p, k in zip(feet, per):
            slots = int(L / (2 * RUNG)); k = min(k, slots // 3 or 1)          # at least 1.8 m apart on the ladder
            for i in range(k): men.append(dict(pos=(p[0], p[1], p[2] if len(p) > 2 else (ground(*p[:2]) if callable(ground) else 0)), heading=heading, phase=(i * (slots // k) * cyc) + rnd.randrange(12)))
        return _emit(collection, kind, action, men, wrap=L, **kw)
    if not hasattr(area_or_path[0], "__len__"):
        x0, y0, x1, y1 = area_or_path
        if action == "haul":
            c, s = math.cos(math.radians(heading)), math.sin(math.radians(heading)); r = abs((x1 - x0) * c) / 2 + abs((y1 - y0) * s) / 2; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            for i in range(count):
                a = -r + 2 * r * (i + .5) / count; m = i % 2; l = ROPE_SIDE * (1 if m else -1); men.append(dict(pos=(cx + c * a - s * l, cy + s * a + c * l, 0), heading=heading, mirror=m, phase=ph()))
        else:
            W, D = x1 - x0, y1 - y0; nx = max(1, round(math.sqrt(count * W / max(D, .1)))); ny = math.ceil(count / nx); j = jitter if jitter is not None else dict(march=.13, idle=.2, haul=0, run=.24).get(action, .36)
            for i in range(count):
                r, q = divmod(i, nx); inrow = min(nx, count - r * nx); sx, sy = W / inrow, D / ny
                x, y = x0 + (q + .5 + (.22 if r % 2 else -.22) * (action != "march") + rnd.uniform(-j, j)) * sx, y0 + (r + .5 + rnd.uniform(-j, j)) * sy
                men.append(dict(pos=(x, y, ground(x, y) if callable(ground) else 0), heading=heading + rnd.gauss(0, 3 if action == "march" else 9), phase=ph()))
        if action in ("march", "haul") :
            for m in men: m["heading"] = heading
        far = SPEED.get(action, 0) * seconds + 3; return _emit(collection, kind, action, men, ground=ground if action in SPEED else (ground if not callable(ground) else None), box=(x0 - far, y0 - far, x1 + far, y1 + far), **kw)
    pts = [tuple(p) + (0,) * (3 - len(p)) for p in area_or_path]
    cu = bpy.data.curves.new("SOL_path", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("POLY"); P = _smooth(pts); sp.points.add(len(P) - 1); sp.points.foreach_set("co", [c for p in P for c in (*p, 1)])
    po = bpy.data.objects.new("SOL_path", cu); Ln = float(np.linalg.norm(np.diff(np.array(P), axis=0), axis=1).sum()); po["length"] = Ln
    if action == "haul": cols, gap = 1, spacing or 1.0
    else: cols, gap = max(1, int(width / .95)), spacing or (1.9 if action == "run" else 1.25)
    j = jitter if jitter is not None else (.3 if action == "run" else .10); rows = math.ceil(count / cols)
    if rows * gap > Ln: gap = Ln / rows
    for i in range(count):
        r, q = divmod(i, cols); m = i % 2
        if action == "haul": men.append(dict(pos=pts[0], heading=0, s0=r * gap, lat=ROPE_SIDE * (1 if m else -1), mirror=m, phase=ph()))
        else: men.append(dict(pos=pts[0], heading=0, s0=max(0, (r + .5 + rnd.uniform(-j, j)) * gap), lat=((q + .5 + rnd.uniform(-j, j)) / cols - .5) * width, phase=ph()))
    b = np.array(P); w = width + 2
    return _emit(collection, kind, action, men, ground=ground, path=po, wrap=Ln if loop else 0., box=(b[:, 0].min() - w, b[:, 1].min() - w, b[:, 0].max() + w, b[:, 1].max() + w), **kw)


def _smooth(p, k=12):
    """Catmull-Rom through the points, so a column wheels instead of snapping round a corner."""
    if len(p) < 3: return p
    p = [np.array(q, float) for q in p]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(k): t = i / k; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(p[-2])]


# ------------------------------------------------------------------ siege gear
def _static(F, name, coll, loc, heading, tone=(1, 1, 1)):
    v = np.concatenate(F.v); me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], F.f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([c for u in F.uv for p in u for c in p], np.float32))
    for m in materials(): me.materials.append(m)
    me.polygons.foreach_set("material_index", F.mat); me.color_attributes.new("paint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(F.col).astype(np.float32).ravel()); me.attributes.new("pat", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(F.pat)); me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(40)); o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler.z = math.radians(heading); coll.objects.link(o); return o


def _beam(F, a, b, w, h, up=EZ, col=WOOD, seed=0):
    a, b = np.array(a, float), np.array(b, float); d = unit(b - a); X = unit(np.cross(up, d)) if abs(d @ up) < .99 else EX; Y = np.cross(d, X); k = .8 + .4 * ((seed * .618) % 1)
    c = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * (w / 2, h / 2); G = np.array([[p + X * x + Y * y for x, y in c] for p in (a, b)]); F.grid(G, np.array(col) * k, caps=(True, True), flat=True)


def ladder(collection, location, heading=90, length=7.0, lean=LADDER_LEAN, name="siege_ladder"):
    """Leaning ladder; `location` is its foot, the wall is on the `heading` side. Reach = length * sin(lean) (7 m -> 6.7 m).
    Outer wall c. 8 m: pass length=9. The rungs match the climb clip only at the default lean."""
    F = Fig(); L = math.radians(lean); u = V(math.cos(L), 0, math.sin(L)); n = V(math.sin(L), 0, -math.cos(L)) * .035
    for y in (-1, 1): F.loft([u * t + V(0, .235 * y + .006 * math.sin(t * 2 + y), 0) + n for t in np.linspace(0, length, 9)], EY, np.cross(u, EY), .030, .036, 8, col=WOOD)
    for i in range(1, int(length / RUNG)): F.loft([u * i * RUNG + n * .4 + V(0, y, 0) for y in (-.28, 0, .28)], EZ, EX, (.017, .020, .017), (.017, .020, .017), 7, col=np.array(WOOD) * (1.1 + .3 * math.sin(i * 2.3)))
    return _static(F, name, collection, location, heading)


def mantlet(collection, location, heading=90, name="mantlet"):
    """Wheeled timber shield, 2.3 m wide, 2.1 m high (assumed; form after 15th c. siege illustrations), shooting slot in the middle; shelters 3 men behind."""
    F = Fig(); s = math.radians(74); u = V(-math.cos(s), 0, math.sin(s))
    for i in range(10):
        y = -1.035 + i * .23; h = 2.1 + .05 * math.sin(i * 5.1); b = V(.62, y, .22)
        for a0, a1 in (((0, 1.18), (1.48, h)) if i in (4, 5) else ((0, h),)): _beam(F, b + u * a0, b + u * a1, .222, .055, EX, (.125, .088, .058), i + a0)
    for t in (.25, 1.05, 1.85): _beam(F, V(.555, -1.2, .22) + u * t, V(.555, 1.2, .22) + u * t, .09, .12, EZ, seed=t * 10)
    for y in (-.85, .85):
        _beam(F, (.72, y, .32), (-1.05, y, .32), .11, .12, seed=y); _beam(F, (-.75, y, .36), V(.53, y, .22) + u * 1.75, .09, .09, seed=y + 3)
        for x in (.35, -.72):
            c = V(x, y * 1.20, .32); r = np.array([.05, .31, .32, .32, .31, .05]); z = np.array([-.045, -.035, -.03, .03, .035, .045]); F.loft(c + np.outer(z, EY), EZ, EX, r, r, 20, col=np.array(WOOD) * .8); F.loft([c - EY * .09, c + EY * .09], EZ, EX, .06, .06, 9, col=IRON, mat=1)
            F.loft([c - EY * .036, c + EY * .036], EZ, EX, .325, .325, 20, col=IRON, mat=1, caps=(False, False))
    for x in (.35, -.72): _beam(F, (x, -1.15, .32), (x, 1.15, .32), .08, .08, seed=x)
    _beam(F, (-1.0, -.95, .36), (-1.0, .95, .36), .08, .08, seed=5)
    return _static(F, name, collection, location, heading)


def rope(collection, points, radius=.022, name="haul_rope"):
    """Hauling rope; put it at ROPE_Z above the ground on the same centre line as the haul crowd."""
    F = Fig(); P = np.array(points, float); n = max(2, int(np.linalg.norm(P[-1] - P[0]) / .5)); t = np.linspace(0, len(P) - 1, n * 1); Q = np.stack([np.interp(t, np.arange(len(P)), P[:, i]) for i in range(3)], 1)
    F.tube(Q, radius, 7, col=(.33, .24, .13)); return _static(F, name, collection, (0, 0, 0), 0)


def gear(collection, item, location, rot_deg=(0, 0, 0), tone=(1, 1, 1), scale=1.):
    """One dropped piece of equipment, no man attached. item: scutum4 scutum5 kalkan3 kalkan6 kettle sallet barbute conical chichak bork spear sword sabre poleaxe xbow arrow banner."""
    key = "GEAR_" + item; me = bpy.data.meshes.get(key)
    if not me:
        F = Fig(1.)
        if item[:6] in ("scutum", "kalkan"): F.put(part("g" + item, 1., (mk_scutum if item[0] == "s" else mk_kalkan)(int(item[6:]))), np.eye(3), V(0, 0, 0))
        elif item == "banner":
            u, v = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 16)); z = .05 + .045 * np.sin(u * 9 + v * 3) * np.sin(v * 5 + u * 2) + .03 * np.sin(v * 13 + u * 4) + .03 * np.sin(u * 17 - v * 6)
            F.grid(np.stack([u * 1.45, v * 1.05 + .06 * np.sin(u * 5), z], -1), mat=2, closed=False, uv=np.array([[cell(0, a, b) for a, b in zip(r, s)] for r, s in zip(u, v)]), shade=1 + 3 * (z - .05))
            F.put(part("poleg", 1., mk_pole("cross")), np.array([[0, 0, 1.], [1., 0, 0], [0, 1., 0]]).T @ np.eye(3), V(-.03, -2.4, .05))
        elif item in ("kettle", "sallet", "barbute", "conical", "chichak", "bork"): hat(F, item, np.eye(3), lambda *a: V(*a), 1., dict(plate="mail"))
        else: F.put(part(item, 1., dict(spear=mk_spear, sword=mk_sword, sabre=mk_sabre, poleaxe=mk_poleaxe, xbow=mk_xbow, arrow=mk_arrow)[item]), np.eye(3), V(0, 0, 0))
        o = _static(F, key, collection, (0, 0, 0), 0); me = o.data; me.name = key; bpy.data.objects.remove(o)
    o = bpy.data.objects.new(item, me); o.location = location; o.rotation_euler = [math.radians(a) for a in rot_deg]; o.scale = (scale,) * 3; collection.objects.link(o); return o


def build(collection, **opts):
    """PLAN.md contract: one of each kind in a row."""
    build_library([(k, "idle") for k in KINDS]); return [spawn(collection, k, "idle", (i * 1.3, 0, 0), 270, i * 9) for i, k in enumerate(KINDS)]


# ------------------------------------------------------------------ previews
def _stage(elev=20, az=235, amount=.5, strength=4.5, big=400):
    kit.reset(); _lib.clear(); _parts.clear(); c = kit.collection("soldiers"); g = kit.Mesh(); g.box(-big, big, -big, big, -1, 0); g.obj("ground", [kit.mat_ground(amount=amount)], c); kit.lighting(elev, az, strength); bpy.context.scene.render.fps = FPS; bpy.context.scene.frame_set(1); return c


def men_tris(kind, v, act="idle", lod=0): return sum(p.loop_total - 2 for p in bake(kind, v, act, lod)[0].data.polygons)


def _lineup():
    rows = (("ottoman", ("janissary", "azap", "gunner", "ottoman_standard")), ("defenders", ("byzantine", "genoese", "byzantine_standard")))
    for name, kinds in (*rows, ("", None)):
        c = _stage(24, 225); xs = []
        for j, (_, ks) in enumerate(rows):
            if kinds and ks != kinds: continue
            x = 0 if kinds else j * 1.0
            for k in ks:
                for v in range(KINDS[k]): spawn(c, k, "idle", (x, 0 if kinds else j * 3.2, 0), 246, int(x * 13), v, v); x += 1.12
                x += .3
            xs.append(x - 1.4)
        if kinds == rows[0][1]: mantlet(c, (xs[0] + 2.2, .6, 0), 250); ladder(c, (xs[0] + 3.6, 1.2, 0), 60, 4.5); xs[0] += 3.6
        X = max(xs); w = X + 2.4; h = 4.6 if kinds else 6.6; D = 34; asp = w / h; kit.camera((X / 2 - 5, -D, 4.5 if kinds else 9), (X / 2, 0 if kinds else 1.2, 1.75 if kinds else 1.5), 36 * D / w)
        kit.render("soldiers_lineup" + ("_" + name if name else ""), 1600, int(1600 / asp), exposure=.2)


def _close():
    c = _stage(24, 225); spawn(c, "janissary", "idle", (0, 0, 0), 282, 10, 0, 0); spawn(c, "genoese", "idle", (1.05, .1, 0), 250, 40, 0, 1)
    kit.camera((.25, -4.0, 1.55), (.5, 0, .92), 40); kit.render("soldiers_close", 1280, 720, 32, exposure=.2)
    c = _stage(24, 225); spawn(c, "azap", "idle", (0, 0, 0), 285, 10, 2, 0); spawn(c, "byzantine", "idle", (1.15, .1, 0), 250, 40, 0, 0)
    kit.camera((.25, -4.0, 1.55), (.5, 0, .92), 40); kit.render("soldiers_close_b", 1280, 720, 32, exposure=.2)


def _army(c, act="march", travel=True, lod=0):
    crowd(c, "janissary", act, (-14, 0, 14, 9), 130, 1, 270, travel=travel, lod=lod); crowd(c, "azap", act, (-14, 12, 14, 22), 164, 2, 270, travel=travel, lod=lod); crowd(c, "ottoman_standard", act, (-9, -1.8, 9, -1.2), 6, 3, 270, travel=travel, lod=lod)


def _formation():
    c = _stage(9, 205, .45, 5.0); _army(c); bpy.context.scene.frame_set(20)
    kit.camera((-13, -15, 3.4), (1.5, 6, .9), 30); kit.render("soldiers_formation", 1280, 720, exposure=.3)


def _siege():
    """Every crowd mode at once: ladders, rope team, archers behind mantlets, the fallen."""
    c = _stage(18, 215); st = kit.mat_masonry("st"); w = kit.Mesh(); w.box(-20, 20, 2.2, 5, 0, 6.4); w.obj("wall", [st], c)
    feet = [(-6 + 3 * i, .15, 0) for i in range(4)]; [ladder(c, p, 90, 7) for p in feet]
    crowd(c, "azap", "climb", feet, 10, 3, 90); crowd(c, "azap", "attack", (-8, -4, 5, -1.2), 16, 4, 90); crowd(c, "azap", "fall", (-8, -7, 6, -3.5), 7, 5, 90)
    crowd(c, "byzantine", "attack", (-9, 2.5, 6, 3.6), 14, 6, 270).location.z = 6.4; crowd(c, "genoese", "shoot", (7, 2.5, 13, 3.4), 7, 7, 270).location.z = 6.4
    for x in (8, 11.5): mantlet(c, (x, -8, 0), 90)
    crowd(c, "janissary", "shoot", (6.6, -10.6, 13, -9.4), 9, 8, 90, variants=(0, 2)); crowd(c, "gunner", "haul", [(-14, -10.5), (4, -10.5)], 14, 9); rope(c, [(-14.5, -10.5, ROPE_Z), (6, -10.5, ROPE_Z)])
    bpy.context.scene.frame_set(70); kit.camera((-8, -22, 5.2), (1, -2, 2.6), 28); kit.render("soldiers_siege", 1600, 900, exposure=.25)
    kit.camera((-9.5, -5.5, 3.2), (-3, 1, 2.8), 30, "cam2"); kit.render("soldiers_siege_ladders", 1280, 720, exposure=.25)


STRIPS = [("janissary", 0, "idle"), ("janissary", 0, "march"), ("azap", 0, "run"), ("azap", 0, "attack"), ("janissary", 0, "attack"), ("janissary", 0, "shoot"), ("janissary", 1, "shoot"), ("genoese", 0, "shoot"), ("genoese", 1, "attack"), ("gunner", 0, "haul"), ("gunner", 1, "shoot"), ("azap", 1, "climb"), ("byzantine", 0, "fall"), ("azap", 1, "fall")]


def _strips(only=None):
    for i, (k, v, a) in enumerate(STRIPS):
        if only and a not in only: continue
        c = _stage(28, 250); n = FRAMES[a]; w = 1.9 if a not in ("fall",) else 2.3; m = 8
        for j in range(m):
            f = round(j * n / m) if a != "fall" else round(j * 38 / (m - 1)); y = 0
            if a == "climb": ladder(c, (j * w, 0, 0), 0, 3.6)
            if a == "haul": rope(c, [(j * w - .8, ROPE_SIDE, ROPE_Z), (j * w + .9, ROPE_SIDE, ROPE_Z)])
            spawn(c, k, a, (j * w, 0, 0), 0, f if a != "fall" else -f, v, 0, travel=False, start=1)
        cx = (m - 1) * w / 2; kit.camera((cx - 3, -26, 2.6), (cx + .1, 0, 1.0 if a != "climb" else 1.5), 36 * 26 / (m * w + 1.4)); kit.render(f"soldiers_strip_{a}_{k}{v}", 1600, 330 if a != "climb" else 440, exposure=.3)


def _clip():
    c = _stage(16, 215, .45); hill = lambda x, y: .5 * math.sin(x * .16) * math.cos(y * .11) + .25 * math.sin(y * .3)
    c.objects.unlink(bpy.data.objects["ground"]); g = _ground_object(hill, (-60, -50, 60, 70)); g.data.materials.append(kit.mat_ground("g2", amount=.45)); g.data.shade_smooth(); c.objects.link(g)
    crowd(c, "azap", "run", (-12, -8, 9, 15), 70, 4, 0, ground=hill); crowd(c, "janissary", "march", [(-26, 24), (-4, 21), (20, 22), (34, 30)], 90, 5, ground=hill, width=5); crowd(c, "ottoman_standard", "march", [(-26, 18.5), (-4, 17), (30, 18)], 3, 6, ground=hill, width=1, spacing=8)
    sc = bpy.context.scene; cam = kit.camera((-2, -17, 3.4), (3, 4, 1.0), 32); cam.keyframe_insert("location", frame=1); cam.location.x += 5; cam.keyframe_insert("location", frame=90)
    d = os.path.join(os.environ.get("SOLDIER_TMP", os.path.join(kit.EP, "review")), "clip_"); kit.render("soldiers_clip_still"); sc.frame_start, sc.frame_end = 1, 90; sc.render.filepath = d; t = time.time(); bpy.ops.render.render(animation=True); print(f"CLIP {time.time() - t:.1f}s for 90 frames")


def _timing():
    import subprocess
    vram = lambda: subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
    peak = [0]
    import threading
    stop = threading.Event()
    def watch():
        while not stop.is_set():
            try: peak[0] = max(peak[0], int(vram().split()[0]))
            except Exception: pass
            stop.wait(.25)
    threading.Thread(target=watch, daemon=True).start(); sc = bpy.context.scene
    for lod in (0, 1):
        t = time.time(); c = _stage(12, 205, .45); _army(c, lod=lod); sc = bpy.context.scene; print(f"BAKE lod{lod} {time.time() - t:.1f}s"); kit.camera((-13, -15, 3.4), (1.5, 6, .9), 30); peak[0] = 0
        ts = []
        for f in range(1, 7):
            sc.frame_set(f); sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; t = time.time()
            if f == 1: kit.render("soldiers_timing", 1920, 1080, 16)
            else: bpy.ops.render.render()
            ts.append(time.time() - t)
        dg = bpy.context.evaluated_depsgraph_get(); tri = sum(sum(p.loop_total - 2 for p in i.object.data.polygons) for i in dg.object_instances if i.is_instance and i.object.type == "MESH"); n = sum(1 for i in dg.object_instances if i.is_instance)
        print(f"TIME geometry nodes lod{lod}: " + " ".join(f"{x:.2f}" for x in ts) + f" s/frame, {n} men, {tri} tris, peak VRAM {peak[0]} MiB")
    # the alternative: one object per man, mesh swapped from Python every frame
    c = _stage(12, 205, .45); sc = bpy.context.scene; rnd = random.Random(1); obs = []
    for i in range(300):
        k = ("janissary", "azap")[i % 2]; ps = bake(k, i % 3, "march"); o = bpy.data.objects.new("m", ps[0].data); c.objects.link(o); o.location = (rnd.uniform(-14, 14), rnd.uniform(0, 22), 0); o.rotation_euler.z = -PI / 2; obs.append((o, ps, rnd.randrange(32)))
    kit.camera((-13, -15, 3.4), (1.5, 6, .9), 30); ts = []; peak[0] = 0
    for f in range(1, 7):
        t = time.time(); sc.frame_set(f)
        for o, ps, p in obs: o.data = ps[(f + p) % 32].data
        if f == 1: kit.render("soldiers_timing_alt", 1920, 1080, 16)
        else: bpy.ops.render.render()
        ts.append(time.time() - t)
    print("TIME object mesh swap lod0: " + " ".join(f"{x:.2f}" for x in ts) + f" s/frame, peak VRAM {peak[0]} MiB"); stop.set()


def _check():
    """Numbers: triangles, limb stretch and foot slide against the ground speed."""
    kit.reset()
    for k in KINDS: print("TRIS", k, [(men_tris(k, v), men_tris(k, v, lod=1)) for v in range(KINDS[k])])
    for a in ACTIONS:
        STRETCH[0] = 0
        for k in KINDS:
            for v in range(KINDS[k]):
                if a in supported(k):
                    for f in range(FRAMES[a]):
                        z = STRETCH[0]; man(Fig(1, False), k, v, a, f); w = (k, v, f) if STRETCH[0] > z else w if z else None
        print("STRETCH", a, round(STRETCH[0], 3), w)
    for a in ("march", "run", "haul"):
        worst = 0; air = 0
        for f in range(FRAMES[a]):
            p, q = pose("gunner", 0, a, f), pose("gunner", 0, a, f + 1)
            for s in "LR":
                if p["f" + s][2] == 0 and q["f" + s][2] == 0: worst = max(worst, abs((q["f" + s][0] - p["f" + s][0]) * FPS + SPEED[a]))
            air += p["fL"][2] > 0 and p["fR"][2] > 0
        print(f"SLIDE {a}: worst {worst * 100:.2f} cm/s at {SPEED[a]} m/s, airborne frames {air}")


def _save():
    kit.reset(); _lib.clear(); _parts.clear(); t = time.time(); build_library(); print(f"FULL BAKE {time.time() - t:.1f}s, {sum(map(len, _lib.values()))} poses"); c = kit.collection("soldiers_library")
    for (k, v, a, l), obs in _lib.items():
        s = bpy.data.collections.new(f"SOL_{k}{v}_{a}"); [s.objects.link(o) for o in obs]; s.use_fake_user = True; s.asset_mark()
    build(c); ladder(c, (11, 0, 0)); mantlet(c, (14, 0, 0)); kit.lighting(); kit.camera((4, -14, 3), (5, 0, 1.2), 30); kit.save("soldiers")
    import ctypes, ctypes.wintypes as wt
    class PM(ctypes.Structure): _fields_ = [("cb", wt.DWORD), ("f", wt.DWORD)] + [(n, ctypes.c_size_t) for n in "pwss wss a b c d pf ppf".split()]
    m = PM(); m.cb = ctypes.sizeof(m); g = ctypes.windll.kernel32.GetCurrentProcess; g.restype = wt.HANDLE; fn = ctypes.windll.psapi.GetProcessMemoryInfo; fn.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD]; fn(g(), ctypes.byref(m), m.cb)
    print(f"SAVED {os.path.getsize(os.path.join(kit.EP, 'models', 'soldiers.blend')) / 1e6:.0f} MB, process peak {m.pwss / 1e6:.0f} MB")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    todo = args or ["check", "lineup", "close", "formation", "strips", "siege", "clip", "timing", "save"]
    for a in todo:
        n, _, o = a.partition("="); fn = dict(check=_check, lineup=_lineup, close=_close, formation=_formation, clip=_clip, siege=_siege, timing=_timing, save=_save).get(n)
        if fn: fn()
        else: _strips(o.split(",") if o else None)
