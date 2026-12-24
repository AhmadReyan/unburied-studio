"""LF03 ships: Ottoman fusta, Genoese/imperial roundship, the overland haul, the Golden Horn boom, the sea.

    build_galley(coll, ...)     -> root Empty (bow = +X, origin = underside of keel amidships)
    build_roundship(coll, ...)  -> root Empty (same convention)
    build_haul(coll, ...)       -> Haul (.ships, .place(root, x), .capstans, .ropes ...)
    build_chain(coll, ...)      -> dict(floats, spans, towers)
    build_sea(coll, ...)        -> sea object, waterline Z=0, animates with the frame number
    build(coll)                 -> one galley (PLAN.md contract)

At sea put a root at z = -DRAFT_GALLEY / -DRAFT_ROUND; float_at() does that and adds a bob.
Preview:  python blender/run_blender.py blender/build_ships.py [galley low haul crest sea chain time save]

SOURCES (dimension comments below use these tags)
 [Barbaro]  Nicolo Barbaro, diary, 22 April 1453: fuste of 15, 20 and 22 banks; 72 crossed; greased rollers.
 [Krit]     Kritovoulos (Riggs tr.) 173-176: 67 ships; c. 8 stadia, "very steep for more than half the way"; cradles
            with stays; cables; capstans; crews aboard with sails hoisted and oars moving.
 [Pears]    E. Pears, Destruction of the Greek Empire (1903), ch. XI-XII: ridge 250 ft; rollers 13-14 ft; fusta had two
            oarsmen per bench abaft the mast and one forward of it; "seventy to eighty" ships; boom carried on logs.
 [Genc]     U. Genc, study of the Golden Horn chain (Istanbul museums): links 47-56 cm long, 17-18 cm wide, c. 10 cm at
            the pinched waist, bar 4-5 cm, median 12.2 kg; late-medieval war galley "up to 30 m by 3.5 m".
            DISPUTED: Anapniotis (2019) doubts that the museum links belong to the 1453 boom.
 [Michael]  Michael of Rhodes (1430s), nave quadra: breadth 9.46 m, depth 4.90 m; galley of Flanders depth 2.74 m.
 [Mortella] Mortella III wreck (Genoese nave, c. 1527): c. 37 x 10.5 m, keel 26 m.
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import kit
from mathutils import Euler, Matrix, Vector, noise

V = Vector
PI = math.pi

# ------------------------------------------------------------------ dimensions (metres)
BENCHES = 16             # per side; inside the 15-22 banks of [Barbaro]
PITCH = 1.16             # bench spacing; assumed (galley interscalmium was a little over a metre)
G_STERN, G_BOW = -13.4, 13.1   # hull 26.5 m without beak; assumed from BENCHES * PITCH + bow + stern; [Genc] max 30 m
G_HALF = 1.80            # hull beam 3.6 m; [Genc] 3.5 m
G_OUT = 2.45             # outrigger half-width; assumed
G_ROW0 = -8.2            # aftermost bench; assumed
DECK_Z = 1.18            # rowing deck above the keel underside; assumed
SEAT_Z = 1.73            # top of the benches, 0.55 m above the deck; assumed
MAST_X = 2.6             # single mast slightly forward; assumed
DRAFT_GALLEY = 0.85      # assumed
R_HALF = 4.73            # roundship breadth 9.46 m [Michael]
R_STERN, R_BOW = -15.2, 14.8   # hull 30 m; assumed, between [Michael] proportions and [Mortella] 37 m
DRAFT_ROUND = 3.2        # assumed from depth in hold 4.90 m [Michael]
LINK_L, LINK_W, LINK_WAIST, LINK_BAR = 0.52, 0.175, 0.10, 0.045   # [Genc] medians
LOG_LEN = 4.1            # rollers 13-14 ft [Pears]
RIDE = 0.62              # keel height above the ground on logs + cradle; assumed

_CACHE = {}


# ------------------------------------------------------------------ small geometry helpers
def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def proto(key, fn):
    """Return mesh data built once per session; every repeat shares it."""
    me = _CACHE.get(key)
    try:
        if me is not None:
            me.name
            return me
    except ReferenceError:
        pass
    tmp = bpy.data.collections.new("tmp")
    ob = fn(tmp)
    me = ob.data
    me.use_fake_user = False
    bpy.data.objects.remove(ob)
    bpy.data.collections.remove(tmp)
    _CACHE[key] = me
    return me


def mat(name, fn):
    m = _CACHE.get(("mat", name))
    try:
        if m is not None:
            m.name
            return m
    except ReferenceError:
        pass
    m = _CACHE[("mat", name)] = fn(name)
    return m


def add(coll, name, me, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    coll.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def sweep(M, pts, prof, mat=0, up=(0, 0, 1), scale=None, cap=True, uv_v=None):
    """Sweep a CCW (side, up) profile along a polyline. UV: u = metres along, v = metres round the profile."""
    pts = [V(p) for p in pts]
    up = V(up)
    rings, us, u = [], [], 0.0
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        t = (b - a).normalized()
        s = up.cross(t)
        s = s.normalized() if s.length > 1e-4 else V((1, 0, 0)).cross(t).normalized()
        w = t.cross(s)
        k = scale[i] if scale else 1.0
        rings.append([p + s * (x * k) + w * (y * k) for x, y in prof])
        if i:
            u += (p - pts[i - 1]).length
        us.append(u)
    vs = [0.0]
    for j in range(len(prof)):
        a, b = prof[j], prof[(j + 1) % len(prof)]
        vs.append(vs[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
    n = len(prof)
    for i in range(len(pts) - 1):
        for j in range(n):
            k = (j + 1) % n
            M.face([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]], mat,
                   [(us[i], vs[j]), (us[i], vs[j + 1]), (us[i + 1], vs[j + 1]), (us[i + 1], vs[j])])
    if cap:
        M.face(list(reversed(rings[0])), mat, [(x, y) for x, y in reversed(prof)])
        M.face(rings[-1], mat, list(prof))


def circ(r, n=8):
    return [(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n)) for i in range(n)]


def rect(w, h, c=0.12):
    """Chamfered timber section; c = chamfer as a share of the short side (0 = plain)."""
    a, b = w / 2, h / 2
    if not c:
        return [(a, -b), (a, b), (-a, b), (-a, -b)]
    k = min(w, h) * c
    return [(a, -b + k), (a, b - k), (a - k, b), (-a + k, b), (-a, b - k), (-a, -b + k), (-a + k, -b), (a - k, -b)]


def beam(M, a, b, w, h, mat=0, up=(0, 0, 1), c=0.12):
    sweep(M, [a, b], rect(w, h, c), mat, up)


def pole(M, a, b, r0, r1=None, n=8, mat=0, steps=1):
    r1 = r0 if r1 is None else r1
    pts = [V(a).lerp(V(b), i / steps) for i in range(steps + 1)]
    sweep(M, pts, circ(1.0, n), mat, up=(0.13, 0.21, 1), scale=[lerp(r0, r1, i / steps) for i in range(steps + 1)])


def rope(M, a, b, r=0.02, sag=0.0, n=5, steps=1, mat=0):
    a, b = V(a), V(b)
    pts = [a.lerp(b, i / steps) - V((0, 0, 4 * sag * (i / steps) * (1 - i / steps))) for i in range(steps + 1)]
    sweep(M, pts, circ(r, n), mat, up=(0.11, 0.17, 1), cap=False)


def blob(M, c, r, segs=8, rings=5, mat=0, sq=(1, 1, 1), axis="Z"):
    M.lathe([(r * math.sin(PI * i / rings) * sq[0], -r * math.cos(PI * i / rings) * sq[2]) for i in range(rings + 1)],
            segs, axis, c, mat)


def shield(M, c, n, r=0.33, mat=0, boss=1):
    """Round shield at c facing n (horizontal)."""
    n = V(n).normalized()
    s = V((0, 0, 1)).cross(n).normalized()
    u = n.cross(s)
    prof = [(0.0, .10), (.09, .09), (.10, .05), (r * .7, .03), (r, -.02)]
    for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
        for i in range(12):
            a, b = 2 * PI * i / 12, 2 * PI * (i + 1) / 12
            P = lambda q, h, a: V(c) + n * h + s * (q * math.cos(a)) + u * (q * math.sin(a))
            pts = [P(r1, h1, a), P(r1, h1, b), P(r0, h0, b), P(r0, h0, a)]
            if r0 == 0: pts = pts[:3]
            M.face(pts, boss if r1 <= .1 else mat)


# ------------------------------------------------------------------ materials (all go through kit's haze)
def _surface(m, n, shader):
    d = n("ShaderNodeCameraData").outputs["View Distance"]
    f = n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("DIVIDE", d, -kit.HAZE_DIST)))
    e = n("ShaderNodeEmission", Color=kit._rgba(kit.HAZE), Strength=0.75)
    return n("ShaderNodeMixShader", i0=f, i1=shader, i2=e.outputs[0]).outputs[0]


def planks(name, color, width=0.18, length=6.5, rough=0.72, seam=0.007, wear=0.35, stain=None, nails=True, gloss=0.0, wet=None):
    """Timber whose grain, seams, butts and nails follow the UVs (u along the plank, v across), so it never smears
    round a lofted hull. width=0: a single squared timber or spar without seams."""
    m, n = kit._start(name)
    uv = n("ShaderNodeUVMap").outputs[0]
    s = n("ShaderNodeSeparateXYZ", Vector=uv)
    u, v = s.outputs[0], s.outputs[1]
    rnd = n("ShaderNodeObjectInfo").outputs["Random"]
    pos = n("ShaderNodeNewGeometry").outputs["Position"]
    obj = n("ShaderNodeTexCoord").outputs["Object"]
    if width:
        row = n.math("FLOOR", n.math("DIVIDE", v, width))
        shift = n("ShaderNodeTexWhiteNoise", props={"noise_dimensions": "1D"}, W=row).outputs[0]
        up = n.math("ADD", n.math("DIVIDE", u, length), n.math("MULTIPLY", shift, 7.31))
        pid = n("ShaderNodeCombineXYZ", X=n.math("FLOOR", up), Y=row, Z=n.math("FLOOR", n.math("MULTIPLY", rnd, 40.0)))
        tone = n("ShaderNodeTexWhiteNoise", props={"noise_dimensions": "3D"}, Vector=pid.outputs[0]).outputs[0]
        ev = n.math("MULTIPLY", n.math("PINGPONG", v, width / 2), 1.0)
        eu = n.math("MULTIPLY", n.math("PINGPONG", up, 0.5), length)
        edge = n.math("MINIMUM", ev, eu)
        gap = n("ShaderNodeMapRange", i0=edge, i1=seam * .35, i2=seam * 1.6, i3=1.0, i4=0.0).outputs[0]
    else:
        tone = n.math("FRACT", n.math("ADD", n.math("MULTIPLY", rnd, 5.7), n("ShaderNodeTexNoise", Vector=obj, Scale=.35).outputs[0]))
        gap = None
    g = n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", u, 0.9), Y=n.math("MULTIPLY", v, 16.0), Z=n.math("MULTIPLY", tone, 9.0))
    grain = n("ShaderNodeTexNoise", Vector=g.outputs[0], Scale=1.5, Detail=5.0, Roughness=0.62).outputs[0]
    big = n("ShaderNodeTexNoise", Vector=obj, Scale=0.9, Detail=5.0).outputs[0]
    dark, light = kit._rgba([c * .42 for c in color]), kit._rgba([min(1, c * 1.55) for c in color])
    col = n.mix(n.ramp(grain, .28, .72), dark, light)
    t = n("ShaderNodeMapRange", i0=tone, i1=0.0, i2=1.0, i3=0.62, i4=1.28).outputs[0]
    col = n.mix(1.0, col, n("ShaderNodeCombineXYZ", X=t, Y=t, Z=t).outputs[0], "MULTIPLY")
    grey = kit._rgba([sum(color) / 3 * k for k in (1.15, 1.08, .98)])
    col = n.mix(n.math("MULTIPLY", n.ramp(big, .42, .72), wear), col, grey)
    if stain:
        col = n.mix(n.math("MULTIPLY", n.ramp(big, .35, .62), .55), col, kit._rgba(stain))
    h = n.math("MULTIPLY", grain, .35)
    if gap is not None:
        col = n.mix(n.math("MULTIPLY", gap, .82), col, (0.012, 0.009, 0.007, 1))
        h = n.math("SUBTRACT", h, gap)
        if nails:   # fastenings on every frame, 0.42 m apart: two per plank
            nu = n.math("PINGPONG", u, .21)
            nv = n.math("ABSOLUTE", n.math("SUBTRACT", ev, width * .27))
            q = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", nu, nu), n.math("MULTIPLY", nv, nv)))
            dot = n("ShaderNodeMapRange", i0=q, i1=.007, i2=.013, i3=1.0, i4=0.0).outputs[0]
            col = n.mix(n.math("MULTIPLY", dot, .7), col, (0.02, 0.014, 0.01, 1))
    r = n("ShaderNodeMapRange", i0=grain, i1=.2, i2=.8, i3=max(.08, rough - .12 - gloss), i4=min(1, rough + .1 - gloss)).outputs[0]
    if wet is not None:     # dark, shiny band up to `wet` metres above the waterline
        z = n("ShaderNodeSeparateXYZ", Vector=pos).outputs[2]
        w = n("ShaderNodeMapRange", i0=n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", big, .5), .25)), i1=wet, i2=wet + .10, i3=1.0, i4=0.0).outputs[0]
        col = n.mix(w, col, n.mix(1.0, col, (.30, .33, .24, 1), "MULTIPLY"))
        r = n.math("SUBTRACT", r, n.math("MULTIPLY", w, .28), True)
    return kit._finish(m, n, col, r, h, 0.5, 0.012)


def cloth(name, color=(.66, .58, .44), stripe=None, panel=0.62, translucent=0.38):
    """Sailcloth: u = metres across the cloths, v = metres down them. Backlit by the low sun."""
    m, n = kit._start(name)
    s = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeUVMap").outputs[0])
    u, v = s.outputs[0], s.outputs[1]
    pos = n("ShaderNodeTexCoord").outputs["Object"]
    big = n("ShaderNodeTexNoise", Vector=pos, Scale=.45, Detail=6.0, Roughness=.6).outputs[0]
    row = n.math("FLOOR", n.math("DIVIDE", u, panel))
    tone = n("ShaderNodeTexWhiteNoise", props={"noise_dimensions": "1D"}, W=row).outputs[0]
    col = n.mix(n.ramp(big, .3, .72), kit._rgba([c * .74 for c in color]), kit._rgba([min(1, c * 1.12) for c in color]))
    if stripe:
        col = n.mix(n.math("LESS_THAN", n.math("FLOORED_MODULO", row, 3.0), .5), col, kit._rgba(stripe))
    t = n("ShaderNodeMapRange", i0=tone, i1=0.0, i2=1.0, i3=.88, i4=1.06).outputs[0]
    col = n.mix(1.0, col, n("ShaderNodeCombineXYZ", X=t, Y=t, Z=t).outputs[0], "MULTIPLY")
    seam = n("ShaderNodeMapRange", i0=n.math("PINGPONG", u, panel / 2), i1=.008, i2=.022, i3=1.0, i4=0.0).outputs[0]
    col = n.mix(n.math("MULTIPLY", seam, .55), col, kit._rgba([c * .42 for c in color]))
    wr = n("ShaderNodeTexNoise", Vector=n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", u, 2.6), Y=n.math("MULTIPLY", v, .35)).outputs[0],
           Scale=1.0, Detail=3.0).outputs[0]
    bump = n("ShaderNodeBump", Strength=.55, Distance=.06, Height=n.math("ADD", wr, n.math("MULTIPLY", seam, .25))).outputs[0]
    b = n("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=.92, Normal=bump)
    tr = n("ShaderNodeBsdfTranslucent", Color=n.mix(1.0, col, (1.0, .86, .66, 1), "MULTIPLY"), Normal=bump)
    mx = n("ShaderNodeMixShader", i0=translucent, i1=b.outputs[0], i2=tr.outputs[0])
    n("ShaderNodeOutputMaterial", Surface=_surface(m, n, mx.outputs[0]))
    return m


def M_(key):
    """Material library, created on first use."""
    lib = {
        "hull":    lambda k: planks(k, (.25, .150, .080), .17, stain=(.10, .065, .04)),
        "pitch":   lambda k: planks(k, (.060, .043, .031), .17, rough=.5, wear=.55, stain=(.13, .115, .085)),
        "red":     lambda k: planks(k, (.30, .040, .022), .17, wear=.18, nails=False),
        "timber":  lambda k: planks(k, (.21, .130, .072), 0),
        "dark":    lambda k: planks(k, (.085, .053, .033), 0),
        "spar":    lambda k: planks(k, (.33, .215, .120), 0, rough=.6, wear=.15),
        "deck":    lambda k: planks(k, (.34, .255, .165), .15, 4.2, seam=.006),
        "rhull":   lambda k: planks(k, (.185, .108, .058), .25, 7.5, stain=(.07, .045, .028), seam=.009),
        "rpitch":  lambda k: planks(k, (.040, .030, .024), .25, 7.5, rough=.5, seam=.009),
        "castle":  lambda k: planks(k, (.29, .185, .100), .22, 3.4, seam=.008),
        "rhull2":  lambda k: planks(k, (.265, .165, .085), .25, 7.5, stain=(.10, .065, .04), seam=.009),
        "rhull3":  lambda k: planks(k, (.095, .058, .036), .25, 7.5, stain=(.05, .035, .025), seam=.009),
        "cas_och": lambda k: planks(k, (.40, .245, .085), .22, 3.4, seam=.008, wear=.25),
        "cas_drk": lambda k: planks(k, (.150, .090, .052), .22, 3.4, seam=.008),
        "cas_red": lambda k: planks(k, (.265, .052, .030), .22, 3.4, seam=.008, wear=.22),
        "rawlog":  lambda k: planks(k, (.36, .245, .140), 0, wear=.3),
        "grease":  lambda k: planks(k, (.135, .088, .046), 0, rough=.30, gloss=.16, wear=.1, stain=(.09, .055, .03)),
        "float":   lambda k: planks(k, (.155, .105, .065), 0, rough=.55, wear=.4, stain=(.045, .06, .035), wet=.22),
        "rope":    lambda k: kit.mat_plain(k, (.30, .225, .130), .95, .35, 22.0, bump=.5),
        "tar":     lambda k: kit.mat_plain(k, (.055, .040, .028), .8, .3, 18.0),
        "iron":    lambda k: kit.mat_plain(k, (.110, .070, .050), .62, .5, 9.0, metallic=.75, bump=.5),
        "bronze":  lambda k: kit.mat_plain(k, (.42, .22, .08), .38, .3, 5.0, metallic=1.0),
        "sail":    lambda k: cloth(k),
        "sail_red": lambda k: cloth(k, stripe=(.40, .055, .035)),
        "sail_sq": lambda k: cloth(k, (.70, .62, .48), panel=.85),
        "awning":  lambda k: cloth(k, (.36, .045, .030), stripe=(.62, .46, .20), panel=.42, translucent=.2),
        "cl_red":  lambda k: cloth(k, (.45, .035, .025), panel=90, translucent=.3),
        "cl_white": lambda k: cloth(k, (.78, .74, .66), panel=90, translucent=.3),
        "cl_gold": lambda k: cloth(k, (.72, .47, .10), panel=90, translucent=.3),
        "sh_red":  lambda k: kit.mat_plain(k, (.34, .040, .025), .6, .35, 6.0),
        "sh_ochre": lambda k: kit.mat_plain(k, (.50, .32, .10), .6, .35, 6.0),
        "sh_green": lambda k: kit.mat_plain(k, (.07, .16, .09), .6, .35, 6.0),
        "sh_white": lambda k: kit.mat_plain(k, (.62, .57, .47), .6, .25, 6.0),
    }
    return mat("ship_" + key, lambda name: lib[key](name))


def mats(*keys):
    return [M_(k) for k in keys]


# ------------------------------------------------------------------ hull lofting
class Hull:
    """Lofted from real sections. t: 0 stern .. 1 bow; q: 0 keel .. 1 sheer."""
    def __init__(s, half, sheer, stem, stern, mid, end_pow, kz, kw=.08, flare=0.0, tumble=0.0):
        s.half, s.sheer, s.stem, s.stern, s.mid, s.end_pow, s.kz, s.kw, s.flare, s.tumble = \
            half, sheer, stem, stern, mid, end_pow, kz, kw, flare, tumble

    def p(s, t, q, side=1, off=0.0):
        th = q * PI / 2
        a, b = s.mid
        y = math.sin(th) ** a
        h = 1 - max(0.0, math.cos(th)) ** b
        u = 2 * t - 1
        e = abs(u) ** s.end_pow
        y = lerp(y, h ** 0.92, e)
        y *= 1 + s.flare * (h - 1)
        if s.tumble and h > .55:
            y *= 1 - s.tumble * ((h - .55) / .45) ** 2
        S = s.sheer(t)
        yy = s.kw + max(0, s.half(t) - s.kw) * y
        z = s.kz + (S - s.kz) * h
        x = lerp(s.stern(h), s.stem(h), t)
        P = V((x, yy * side, z))
        if off:
            P += s.normal(t, q, side) * off
        return P

    def normal(s, t, q, side=1):
        d = .004
        a = s.p(min(1, t + d), q, side) - s.p(max(0, t - d), q, side)
        b = s.p(t, min(1, q + d), side) - s.p(t, max(0, q - d), side)
        nn = a.cross(b)
        nn = nn.normalized() if nn.length else V((0, side, 0))
        return nn if nn.y * side >= 0 else -nn

    def strakes(s, n):
        """q values of n strakes of equal girth amidships."""
        qs = [i / 400 for i in range(401)]
        P = [s.p(.5, q) for q in qs]
        L = [0.0]
        for a, b in zip(P, P[1:]):
            L.append(L[-1] + (b - a).length)
        out, j = [], 0
        for k in range(n + 1):
            g = L[-1] * k / n
            while j < 400 and L[j] < g - 1e-9: j += 1
            out.append(qs[j])
        return out, L[-1]

    def q_at(s, t, z):
        lo, hi = 0.0, 1.0
        for _ in range(24):
            m = (lo + hi) / 2
            if s.p(t, m).z < z: lo = m
            else: hi = m
        return lo

    def shell(s, M, n_strakes, ts, mat_of, width, groove=.006, simple=False):
        """Each strake is its own strip with recessed edges: the seams are geometry, not only shading."""
        qs, _ = s.strakes(n_strakes)
        for side in (1, -1):
            for k in range(n_strakes):
                q0, q1 = qs[k], qs[k + 1]
                e = (q1 - q0) * .06
                rows = [(q0, 0, 0), (q1, 0, 1)] if simple else \
                       [(q0, -groove, 0), (q0 + e, 0, .06), ((q0 + q1) / 2, groove * .5, .5), (q1 - e, 0, .94), (q1, -groove, 1)]
                grid = [[s.p(t, q, side, o) for t in ts] for q, o, _ in rows]
                us = [0.0]
                for a, b in zip(grid[0], grid[0][1:]):
                    us.append(us[-1] + (b - a).length)
                for r in range(len(rows) - 1):
                    v0, v1 = (k + rows[r][2]) * width, (k + rows[r + 1][2]) * width
                    for i in range(len(ts) - 1):
                        f = [grid[r][i], grid[r][i + 1], grid[r + 1][i + 1], grid[r + 1][i]]
                        uv = [(us[i], v0), (us[i + 1], v0), (us[i + 1], v1), (us[i], v1)]
                        if side > 0: f.reverse(); uv.reverse()
                        M.face(f, mat_of(k), uv)
        return qs

    def lining(s, M, ts, q0, off, mat, width=.18):
        """Inner face of the bulwark, down to the deck."""
        for side in (1, -1):
            for a, b in zip(ts, ts[1:]):
                f = [s.p(a, q0, side, -off), s.p(b, q0, side, -off), s.p(b, 1, side, -off), s.p(a, 1, side, -off)]
                if side < 0: f.reverse()
                M.face(f, mat, [(p.x, p.z) for p in f])

    def rail(s, M, ts, q, prof, mat, off=0.0, dz=0.0):
        for side in (1, -1):
            pts = [s.p(t, q, side, off) + V((0, 0, dz)) for t in ts]
            sweep(M, pts, prof, mat)

    def deck(s, M, ts, dz, mat, inset=.03, camber=.05):
        """dz(t) = deck height. Planks run fore and aft."""
        N = 6
        rows = []
        for t in ts:
            z = dz(t)
            p = s.p(t, s.q_at(t, z))
            w = max(.02, p.y - inset)
            rows.append([V((p.x, w * (2 * j / N - 1), z + camber * (1 - (2 * j / N - 1) ** 2))) for j in range(N + 1)])
        for a, b in zip(rows, rows[1:]):
            for j in range(N):
                f = [a[j], b[j], b[j + 1], a[j + 1]]
                M.face(f, mat, [(p.x, p.y) for p in f])


# ------------------------------------------------------------------ the fusta
def _g_half(t):
    u = 2 * t - 1
    return .07 + (G_HALF - .07) * (1 - abs(u) ** 4.2) if u > 0 else .07 + (G_HALF - .07) * (1 - abs(u) ** 3.3)


def _g_sheer(t):
    u = 2 * t - 1
    return 1.62 + (.50 * u ** 4 if u > 0 else 1.15 * u ** 4)


GALLEY = Hull(_g_half, _g_sheer,
              stem=lambda h: 11.2 + (G_BOW - 11.2) * h ** .62,          # raked, rounded forefoot; assumed
              stern=lambda h: -10.0 + (G_STERN + 10.0) * h ** .55,      # long curved sternpost; assumed
              mid=(.80, 1.25), end_pow=2.6, kz=.20, flare=.05)


def g_deck(t):
    return DECK_Z + .15 * (_g_sheer(t) - 1.62)      # nearly level, so every bench stands the same height below its oar


def bench_x(i):
    """x of the thole pin of oar i. The man who pulls it sits further forward, see seat_x()."""
    return G_ROW0 + i * PITCH


def seat_x(i, y):
    """Hip of the rower of oar i at distance y from the centreline: he faces aft and pulls the loom to his chest."""
    return bench_x(i) + .52 - .30 * (abs(y) - .80)


def g_t(x, h=.8):
    a, b = GALLEY.stern(h), GALLEY.stem(h)
    return (x - a) / (b - a)


def _end_path(H, z_top_bow, z_top_stern, drop, n=9):
    """Centreline of stern post + keel + stem, following the lofted ends."""
    S0, S1 = H.sheer(0), H.sheer(1)
    st = [V((H.stern(h), 0, lerp(H.kz, S0, h))) for h in [(1 - i / n) ** 1.6 for i in range(n + 1)]]
    bw = [V((H.stem(h), 0, lerp(H.kz, S1, h))) for h in [(i / n) ** 1.6 for i in range(n + 1)]]
    k = [V((x, 0, H.kz)) for x in [lerp(H.stern(0), H.stem(0), i / 6) for i in range(1, 6)]]
    pts = st + k + bw
    out = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        out.append(p + V((t.z, 0, -t.x)) * drop)
    return out


def _galley_hull(coll, lod):
    hi = lod == 0
    M = kit.Mesh()
    H = GALLEY
    HULL, PITCHM, RED, TIM, DARK, DECK, IRON, ROPE, AWN, S1, S2, S3, BRZ = range(13)
    nt = 44 if hi else 18
    ts = [.5 - .5 * math.cos(PI * i / nt) * (1 - .10 * math.sin(PI * i / nt)) for i in range(nt + 1)]
    ts[0], ts[-1] = 0.0, 1.0
    N = 15 if hi else 7
    H.shell(M, N, ts, lambda k: PITCHM if k < N * .56 else (RED if k == N - 1 else HULL), .17 if hi else .34, simple=not hi)
    # keel, stem and stern post in one heavy timber; Z=0 is its underside
    path = _end_path(H, 0, 0, .09)
    path = [path[0] + V((-.12, 0, .85)), path[0] + V((-.10, 0, .4))] + path + [path[-1] + V((.12, 0, .30))]
    sweep(M, path, rect(.17, .22, .14 if hi else 0), DARK, up=(0, 1, 0))
    # wales: two heavy rubbing timbers and the gunwale
    rts = ts if hi else ts[::2]
    for q, w, h in ((H.q_at(.5, .98), .085, .13), (H.q_at(.5, 1.40), .075, .10)):
        H.rail(M, rts, q, rect(w, h, .22 if hi else 0), DARK, off=.03)
    H.rail(M, rts, 1.0, rect(.17, .08, .2 if hi else 0), TIM, dz=.03)
    H.lining(M, rts, H.q_at(.5, 1.12), .05, TIM)
    H.deck(M, rts, g_deck, DECK)
    if hi:      # frames showing inside the bulwark
        for i in range(44):
            t = .06 + .88 * i / 43
            for s in (1, -1):
                q0 = H.q_at(t, g_deck(t))
                beam(M, H.p(t, q0, s, -.08), H.p(t, .985, s, -.08), .07, .08, TIM, up=(1, 0, 0), c=0)
    # outrigger (apostis) on brackets, closed by the two yokes
    x0, x1 = G_ROW0 - .75, bench_x(BENCHES - 1) + .75
    zo = 1.80
    for s in (1, -1):
        beam(M, (x0, s * G_OUT, zo), (x1, s * G_OUT, zo), .13, .17, DARK if hi else TIM)
        if hi:
            beam(M, (x0, s * (G_OUT - .30), zo - .02), (x1, s * (G_OUT - .30), zo - .02), .16, .035, DECK)
        nb = BENCHES * 2 if hi else BENCHES // 2
        for i in range(nb + 1):
            x = lerp(x0 + .1, x1 - .1, i / nb)
            t = g_t(x)
            a = H.p(t, H.q_at(t, 1.12), s, .02)
            b = V((x, s * G_OUT, zo - .09))
            if hi:      # curved bracket (baccalaro)
                mid = a.lerp(b, .5) + V((0, s * .10, -.10))
                sweep(M, [a, a.lerp(mid, .55) + V((0, s * .02, -.03)), mid, mid.lerp(b, .55) + V((0, s * .01, -.02)), b],
                      rect(.075, .12, 0), TIM, up=(1, 0, 0), scale=[1.35, 1.15, 1, .9, .8])
            else:
                beam(M, a, b, .08, .12, TIM, up=(1, 0, 0), c=0)
    for x in (x0, x1):
        beam(M, (x, -G_OUT - .22, zo + .02), (x, G_OUT + .22, zo + .02), .20, .19, DARK, c=.12 if hi else 0)
    # thole pins
    if hi:
        for i in range(BENCHES):
            for x in ([0, -.27] if bench_x(i) < MAST_X else [0]):
                for s in (1, -1):
                    pole(M, (bench_x(i) + x - .06, s * G_OUT, zo + .07), (bench_x(i) + x - .06, s * G_OUT, zo + .30), .022, .018, 6, TIM)
    # benches, stretchers and the central gangway (corsia)
    for i in range(BENCHES):
        w = H.p(g_t(bench_x(i)), 1).y - .06
        zb = SEAT_Z - .03
        for s in (1, -1):
            beam(M, (seat_x(i, .42), s * .42, zb), (seat_x(i, w), s * w, zb), .27, .06, TIM, c=.2 if hi else 0)
            if hi:
                beam(M, (seat_x(i, 1.05), s * 1.05, DECK_Z), (seat_x(i, 1.05), s * 1.05, zb - .02), .06, .10, TIM, up=(1, 0, 0), c=0)
                beam(M, (seat_x(i, .44) - .72, s * .44, DECK_Z + .10), (seat_x(i, w - .05) - .72, s * (w - .05), DECK_Z + .10), .07, .16, TIM, c=0)
    cx0, cx1 = -8.9, 10.2
    n = 24 if hi else 8
    for s in (1, -1):
        sweep(M, [(lerp(cx0, cx1, i / n), s * .36, g_deck(g_t(lerp(cx0, cx1, i / n))) + .27) for i in range(n + 1)], rect(.05, .50, 0), TIM)
    for i in range(n):
        xa, xb = lerp(cx0, cx1, i / n), lerp(cx0, cx1, (i + 1) / n)
        za, zb = g_deck(g_t(xa)) + .53, g_deck(g_t(xb)) + .53
        M.face([(xa, -.38, za), (xb, -.38, zb), (xb, .38, zb), (xa, .38, za)], DECK)
    # beak: boarding spur above the waterline, iron-shod, braced by cheeks run out from the wale
    tip = V((G_BOW + 3.0, 0, 2.42))
    root = V((G_BOW - .9, 0, 1.86))
    sweep(M, [root, root.lerp(tip, .35), root.lerp(tip, .7) + V((0, 0, -.01)), tip], rect(.27, .30, .18), DARK, scale=[1, .95, .72, .36])
    sweep(M, [root.lerp(tip, .86), tip, tip + V((.16, 0, .03))], rect(.29, .31, .2), IRON, scale=[.60, .45, .10])
    for s in (1, -1):
        for z0, k in ((1.42, .42), (1.72, .60)):
            tt = .945
            a = H.p(tt - .05, H.q_at(tt - .05, z0), s, .04)
            b = H.p(tt, H.q_at(tt, z0), s, .06)
            c = root.lerp(tip, k) + V((0, s * .12, -.06))
            sweep(M, [a, b, b.lerp(c, .5) + V((0, s * .05, -.03)), c], rect(.09, .13, .15 if hi else 0), TIM)
    # forecastle platform
    fx0, fx1 = 10.35, 12.75
    zf = 2.30
    wy = lambda x: max(.32, H.p(min(1, g_t(x)), 1).y + .16)
    for i in range(4):
        a, b = lerp(fx0, fx1, i / 4), lerp(fx0, fx1, (i + 1) / 4)
        for zz, flip in ((zf, 0), (zf - .07, 1)):
            f = [V((a, -wy(a), zz)), V((b, -wy(b), zz)), V((b, wy(b), zz)), V((a, wy(a), zz))]
            if flip: f.reverse()
            M.face(f, DECK, [(p.y, p.x) for p in f])
    for s in (1, -1):
        e = [V((x, s * wy(x), zf - .03)) for x in (fx0, 11.2, 12.0, fx1)]
        sweep(M, e, rect(.08, .14, 0), TIM)
        sweep(M, [p + V((0, 0, .62)) for p in e], rect(.07, .07, 0), TIM)
        for p in e:
            g = H.p(min(.985, g_t(p.x)), 1, s)
            beam(M, (p.x, g.y, g.z - .05), p, .08, .08, TIM, up=(1, 0, 0), c=0)
            beam(M, p, p + V((0, 0, .64)), .06, .06, TIM, up=(1, 0, 0), c=0)
        if hi:
            for i, x in enumerate((10.7, 11.35, 12.0)):
                shield(M, (x, s * (wy(x) + .07), zf + .36), (.18, s, 0), .32, (S1, S2, S3)[i % 3], (S2, S1, S2)[i % 3])
    beam(M, (fx0, -wy(fx0), zf - .03), (fx0, wy(fx0), zf - .03), .10, .16, TIM, c=0)
    # a small bow gun on its bed: "rude culverins ... on some of the boats" [Pears]
    M.lathe([(0, 0), (.13, 0), (.14, .08), (.12, .12), (.11, .62), (.085, .66), (.075, 1.35), (.10, 1.37), (.10, 1.44), (.045, 1.44), (.045, 1.1), (0, 1.1)],
            12 if hi else 6, "X", (11.55, 0, zf + .29), BRZ)
    beam(M, (11.3, 0, zf + .10), (12.7, 0, zf + .10), .30, .19, DARK, c=0)
    # poop: raised deck, rail with shields, hooped awning
    px0, px1 = -12.75, -9.1
    zp = lambda x: lerp(2.02, 2.55, (px1 - x) / (px1 - px0))
    py = lambda x: max(.62, H.p(max(0, g_t(x)), 1).y + .20)
    xs = [lerp(px0, px1, i / 6) for i in range(7)]
    for a, b in zip(xs, xs[1:]):
        for d, flip in ((0, 0), (-.08, 1)):
            f = [V((a, -py(a), zp(a) + d)), V((b, -py(b), zp(b) + d)), V((b, py(b), zp(b) + d)), V((a, py(a), zp(a) + d))]
            if flip: f.reverse()
            M.face(f, DECK, [(p.x, p.y) for p in f])
    for s in (1, -1):
        e = [V((x, s * py(x), zp(x) - .03)) for x in xs]
        sweep(M, e, rect(.10, .18, 0), DARK)
        sweep(M, [p + V((0, 0, .70)) for p in e], rect(.08, .07, 0), TIM)
        for a, b in zip(e, e[1:]):   # solid painted bulwark
            f = [a + V((0, 0, .08)), b + V((0, 0, .08)), b + V((0, 0, .50)), a + V((0, 0, .50))]
            M.face(f, RED, [(p.x, p.z) for p in f])
        for i, p in enumerate(e):
            beam(M, p, p + V((0, 0, .72)), .07, .07, TIM, up=(1, 0, 0), c=0)
            g = H.p(max(.02, g_t(p.x)), 1, s)
            beam(M, (p.x, g.y, g.z - .10), p, .07, .09, TIM, up=(1, 0, 0), c=0)
        if hi:
            for i in range(5):
                x = lerp(px0 + .35, px1 - .3, i / 4)
                shield(M, (x, s * (py(x) + .08), zp(x) + .40), (0, s, 0), .30, (S2, S1, S3)[i % 3], (S1, S2, S2)[i % 3])
    for x in (px0, px1):
        beam(M, (x, -py(x), zp(x) - .03), (x, py(x), zp(x) - .03), .12, .18, DARK, c=0)
    M.face([(px0 - .01, -py(px0), zp(px0)), (px0 - .01, -py(px0), zp(px0) + .62), (px0 - .01, py(px0), zp(px0) + .62), (px0 - .01, py(px0), zp(px0))], RED,
           [(0, 0), (0, .62), (1.2, .62), (1.2, 0)])
    # awning on hoops, swept up towards the stern
    ax = [lerp(px0 + .15, px1 - .1, i / 8) for i in range(9)]
    segs = 10 if hi else 6
    def hoop(x, r=1.0):
        w, base = py(x) * r, zp(x) + .66
        top = 1.18 + .16 * ((x - px1) / (px0 - px1)) ** 2
        return [V((x, -w * math.cos(PI * j / segs), base + top * math.sin(PI * j / segs) ** .8)) for j in range(segs + 1)]
    H0 = [hoop(x) for x in ax]
    for i in range(8):
        for j in range(1, segs - 1):     # sides rolled up a little so the poop stays visible
            f = [H0[i][j], H0[i + 1][j], H0[i + 1][j + 1], H0[i][j + 1]]
            M.face(f, AWN, [(p.x, jj * .3) for p, jj in zip(f, (j, j, j + 1, j + 1))])
    for i in (0, 2, 4, 6, 8):
        sweep(M, hoop(ax[i], .985), circ(.03, 6 if hi else 4), TIM, up=(1, 0, 0))
    # coiled cable amidships
    if hi:
        for x, y in ((9.75, .85), (-8.75, -.8)):
            for r in range(3):
                pts = [(x + (.30 - .02 * r) * math.cos(2 * PI * k / 14), y + (.30 - .02 * r) * math.sin(2 * PI * k / 14), g_deck(g_t(x)) + .09 + .06 * r) for k in range(15)]
                sweep(M, pts, circ(.032, 5), ROPE, cap=False)
    return M.obj("galley_hull_L%d" % lod, mats("hull", "pitch", "red", "timber", "dark", "deck", "iron", "rope", "awning",
                                               "sh_red", "sh_ochre", "sh_green", "bronze"), coll, smooth_angle=32)


G_MAST_TOP = 12.2        # above the keel; assumed (mast about 0.45 of hull length)


def _galley_mast(coll, lod):
    hi = lod == 0
    M = kit.Mesh()
    n = 12 if hi else 6
    pole(M, (0, 0, .4), (.25, 0, G_MAST_TOP), .175, .105, n, 0, 6 if hi else 2)
    beam(M, (.25, 0, G_MAST_TOP - .15), (.26, 0, G_MAST_TOP + .75), .26, .34, 1, up=(0, 1, 0))      # calcet: block for the halyard
    if hi:
        for z in (2.6, 5.2, 7.8, 10.2):          # wooldings
            c = lerp(0, .25, (z - .4) / (G_MAST_TOP - .4))
            for k in range(4):
                M.lathe([(.17 - .008 * z / 2, -.03), (.195 - .008 * z / 2, 0), (.17 - .008 * z / 2, .03)], 10, "Z", (c, 0, z + .06 * k), 2)
    for s in (1, -1):
        for k, x in enumerate((-1.75, -.6, .55) if hi else (-1.6, .5)):
            a, b = V((.22, s * .08, G_MAST_TOP - .25)), V((x, s * (G_OUT - .02), .93))
            p = b.lerp(a, .10)
            rope(M, a, p, .020, .05, 5 if hi else 3, 4 if hi else 1, 2)
            if hi:
                for d in (-.035, .035): rope(M, p + V((d, 0, 0)), b + V((d, 0, 0)), .012, 0, 4, 1, 2)
                blob(M, p, .085, 8, 5, 1, (1, 1, 1.4)); blob(M, b.lerp(a, .02), .07, 8, 5, 1, (1, 1, 1.3))
    rope(M, (.1, .1, G_MAST_TOP + .45), (-1.9, .30, .72), .022, 0, 5 if hi else 3, 1, 2)     # halyard fall
    return M.obj("galley_mast_L%d" % lod, mats("spar", "dark", "rope"), coll, smooth_angle=40)


# lateen yard, built horizontally along X with the pivot at the hoist point; tack end +X (forward), peak -X (aft)
YARD_F, YARD_A = 9.4, 12.4      # assumed: yard a little shorter than the hull


def _bend(x):
    return .55 * (x / YARD_A) ** 2 * (1 if x < 0 else .5) * -1


def _galley_yard(coll, lod):
    hi = lod == 0
    M = kit.Mesh()
    k = 14 if hi else 5
    xs = [lerp(YARD_F, -YARD_A, i / k) for i in range(k + 1)]
    sweep(M, [(x, 0, _bend(x)) for x in xs], circ(1, 8 if hi else 5), 0, scale=[lerp(.115, .04, abs(x) / YARD_A) for x in xs])
    if hi:
        sweep(M, [(x, .0, _bend(x) + .10) for x in (3.4, 1.6, 0, -1.6, -3.4)], circ(1, 8), 0, scale=[.05, .08, .085, .08, .05])   # scarfed fish
        for x in (-3.0, -2.0, -1.0, 1.0, 2.0, 3.0):
            for d in (-.05, 0, .05):
                M.lathe([(.15, -.025), (.175, 0), (.15, .025)], 10, "X", (x + d, 0, _bend(x) + .045), 1)
    for d in (-.10, .0, .10):       # parrel to the mast
        M.lathe([(.23, -.03), (.265, 0), (.23, .03)], 10 if hi else 5, "X", (d, -.10, .03), 1)
    return M.obj("galley_yard_L%d" % lod, mats("spar", "rope"), coll, smooth_angle=40)


def _lateen(coll, name, F, A, leech, foot, belly, lod, material, bend, panel=.62, sheet=None):
    """Sail in the yard's own space (yard horizontal). Cloths run parallel to the leech. clew = peak + leech vector.
    Shape key 'slack' empties the sail."""
    M = kit.Mesh()
    ni, nj = (28, 16) if lod == 0 else (9, 6)
    T, P = V((F, 0, bend(F) - .08)), V((-A, 0, bend(-A) - .06))
    C = P + V(leech)
    flen = (C - T).length
    def pt(s, r, k):
        x = lerp(T.x, P.x, s)
        a = V((x, 0, bend(x) - .08))
        b = T.lerp(C, s) + V((0, 0, foot * math.sin(PI * s)))
        p = a.lerp(b, r)
        d = math.sin(PI * min(1, r * .86 + .06)) * math.sin(PI * min(1, s * .80 + .05)) * (b - a).length ** .5
        crease = .05 * math.sin(s * flen / panel * PI * 2) * (1 - r) ** 2
        flap = .10 * math.sin(9 * s + 5 * r) * r
        return p + V((0, belly * .42 * d * k + crease + flap * (1.4 - k), 0))
    def grid(k):
        return [[pt(i / ni, j / nj, k) for j in range(nj + 1)] for i in range(ni + 1)]
    G = grid(1.0)
    for i in range(ni):
        for j in range(nj):
            f = [G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j]]
            uv = [(lerp(0, flen, i / ni), j), (lerp(0, flen, i / ni), j + 1), (lerp(0, flen, (i + 1) / ni), j + 1), (lerp(0, flen, (i + 1) / ni), j)]
            uv = [(a, b * (G[i][nj] - G[i][0]).length / nj) for a, b in uv]
            M.face(f, 0, uv)
    ob = M.obj(name, [material, M_("rope")], coll, merge=False)
    # merge=False keeps vertex order so the shape key lines up; weld normals by smoothing after a manual merge
    S = grid(.12)
    flat = []
    for i in range(ni):
        for j in range(nj):
            flat += [S[i][j], S[i][j + 1], S[i + 1][j + 1], S[i + 1][j]]
    remap = {}
    key = lambda p: (round(p.x, 4), round(p.y, 4), round(p.z, 4))
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    lay = bm.verts.layers.float_vector.new("slack")
    bm.verts.ensure_lookup_table()
    for v, p in zip(bm.verts, flat): v[lay] = p
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    sl = [v[lay].copy() for v in bm.verts]
    bm.to_mesh(ob.data); bm.free()
    ob.data.attributes.remove(ob.data.attributes["slack"])
    ob.data.shade_smooth()
    ob.shape_key_add(name="Basis")
    kb = ob.shape_key_add(name="slack")
    for i, p in enumerate(sl): kb.data[i].co = p
    return ob


# leech vector in yard space, chosen so the clew lands near the poop when the yard is peaked to YARD_SET
YARD_SET = math.radians(47)
HOIST_SET = V((.42, .30, 11.75))
HOIST_FURLED = V((.42, .30, 7.1))
YARD_FURLED = math.radians(17)
CLEW = V((-10.6, .9, 3.35))              # relative to the mast foot


def _yard_mat(hoist, ang, swing=0.0):
    return Matrix.Translation(hoist) @ Matrix.Rotation(swing, 4, "Z") @ Matrix.Rotation(ang, 4, "Y")


def _galley_sail(coll, lod, striped):
    clew = _yard_mat(HOIST_SET, YARD_SET).inverted() @ CLEW
    P = V((-YARD_A, 0, _bend(-YARD_A) - .06))
    return _lateen(coll, "galley_sail_L%d" % lod, YARD_F - .25, YARD_A - .3, clew - P, .9, 1.75, lod,
                   M_("sail_red" if striped else "sail"), _bend)


def _furled(coll, lod, F, A, bend, r=.23, name="galley_sail_furled"):
    M = kit.Mesh()
    rnd = random.Random(4)
    n = 46 if lod == 0 else 12
    ns = 10 if lod == 0 else 6
    pts, sc = [], []
    for i in range(n + 1):
        s = i / n
        x = lerp(F - .4, -A + .5, s)
        tie = abs(math.sin(PI * s * 14)) ** .5 if lod == 0 else 1
        rr = r * (.35 + .75 * math.sin(PI * (s * .9 + .06)) ** .7) * (.72 + .28 * tie) * rnd.uniform(.93, 1.07)
        pts.append(V((x, .02 * math.sin(i), bend(x) - .10 - rr * .75))); sc.append(rr)
    prof = [(math.cos(a) * (1 + .13 * math.sin(3 * a + .7)), 1.12 * math.sin(a)) for a in [2 * PI * j / ns for j in range(ns)]]
    sweep(M, pts, prof, 0, scale=sc)
    if lod == 0:
        for k in range(15):
            x = lerp(F - .4, -A + .5, k / 14)
            rr = sc[round(k * n / 14)]
            M.lathe([(rr * .62 + .10, -.025), (rr * .62 + .13, 0), (rr * .62 + .10, .025)], 10, "X", (x, 0, bend(x) - rr * .55), 1)
    return M.obj("%s_L%d" % (name, lod), mats("sail", "rope"), coll, smooth_angle=60)


# oar: pivot (origin) at the thole, blade outboard along +Y
OAR_IN, OAR_OUT = 1.85, 5.6      # 7.45 m overall; assumed for a light alla-sensile oar
OAR_Z = 1.99


def _oar(coll, lod, inboard):
    M = kit.Mesh()
    n = 8 if lod == 0 else 4
    ys = [-inboard, -inboard + .5, -inboard + .52, 0, OAR_OUT - 1.55]
    sweep(M, [(0, y, 0) for y in ys], circ(1, n), 0, up=(0, 0, 1), scale=[.020, .021, .040, .037, .027])
    bl = [(OAR_OUT - 1.6, .028, .028), (OAR_OUT - 1.15, .062, .022), (OAR_OUT - .3, .082, .012), (OAR_OUT, .070, .008)]
    for (y0, w0, h0), (y1, w1, h1) in zip(bl, bl[1:]):    # blade: broad fore-and-aft faces stand vertical
        a = [V((h0, y0, -w0)), V((h0, y0, w0)), V((-h0, y0, w0)), V((-h0, y0, -w0))]
        b = [V((h1, y1, -w1)), V((h1, y1, w1)), V((-h1, y1, w1)), V((-h1, y1, -w1))]
        for j in range(4):
            k = (j + 1) % 4
            f = [a[j], a[k], b[k], b[j]]
            M.face(f, 0, [(p.y, p.z + p.x) for p in f])
    if lod == 0:
        M.lathe([(.038, -.05), (.052, -.02), (.052, .05), (.038, .08)], 8, "Y", (0, 0, 0), 1)       # leather and strop
    return M.obj("galley_oar%s_L%d" % ("" if inboard > 1.5 else "_short", lod), mats("spar", "dark"), coll, smooth_angle=40)


OAR_POSES = {           # (sweep: + = blade aft, dip: + = blade down), radians
    "out": (0.0, 0.10), "catch": (-.21, .22), "drive": (.05, .245), "raised": (0.0, -.30), "trailed": (1.08, .05)}


def oar_slots():
    for i in range(BENCHES):
        x = bench_x(i)
        yield i, x, False
        if x < MAST_X:              # second oar only abaft the mast [Pears]
            yield i, x - .27, True


def _oar_rot(side, sweep_a, dip):
    # port blade is +Y: +yaw carries it aft; the starboard oar is the same mesh turned by pi (delta rotation)
    return Euler((-dip, 0, sweep_a * side), "XYZ")


def _oarbank(coll, lod, pose):
    """All oars of a ship in one mesh, for crowds."""
    M = kit.Mesh()
    sw, dip = OAR_POSES[pose]
    rnd = random.Random(7)
    for i, x, second in oar_slots():
        for s in (1, -1):
            R = Matrix.Translation((x, s * G_OUT, OAR_Z)) @ Matrix.Rotation(0 if s > 0 else PI, 4, "Z") @ \
                _oar_rot(s, sw + rnd.uniform(-.035, .035), dip + rnd.uniform(-.03, .03)).to_matrix().to_4x4()
            inn = 1.35 if second else OAR_IN
            a, b, c, d = (R @ V((0, y, 0)) for y in (-inn, 0, OAR_OUT - 1.5, OAR_OUT))
            sweep(M, [a, b, c], circ(1, 4), 0, scale=[.024, .038, .028], up=(.1, .2, 1))
            z = R.to_3x3() @ V((0, 0, 1))
            M.face([c - z * .035, d - z * .08, d + z * .08, c + z * .035], 0)
    return M.obj("galley_oarbank_%s" % pose, mats("spar"), coll, smooth_angle=40)


def _galley_rudder(coll, lod):
    """Pivot on the pintle line at the stern post; +Z rotation puts the tiller to port."""
    M = kit.Mesh()
    pr = [V((GALLEY.stern(h) - .24, 0, lerp(.2, GALLEY.sheer(0), h))) for h in [i / 8 for i in range(1, 9)]]
    o = V((G_STERN - .15, 0, 0))
    back = [p + V((-lerp(.80, .20, i / 7) * (1 if i else .75), 0, 0)) for i, p in enumerate(pr)]
    for y in (.045, -.045):
        for i in range(7):
            f = [pr[i] - o, pr[i + 1] - o, back[i + 1] - o, back[i] - o]
            f = [p + V((0, y, 0)) for p in f]
            if y > 0: f.reverse()
            M.face(f, 0, [(p.z, p.x) for p in f])
    ring = pr + back[::-1]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        f = [a - o + V((0, -.045, 0)), b - o + V((0, -.045, 0)), b - o + V((0, .045, 0)), a - o + V((0, .045, 0))]
        M.face(f, 0, [(0, 0), (.3, 0), (.3, .1), (0, .1)])
    for i in (1, 3, 5):
        a, b = pr[i] - o, back[i] - o
        beam(M, a + V((.16, 0, 0)), b.lerp(a, .15), .12, .06, 1, c=0)
    top = pr[-1] - o
    beam(M, top + V((-.10, 0, -.6)), top + V((-.12, 0, 1.0)), .11, .15, 0, up=(0, 1, 0))
    sweep(M, [top + V((-.12, 0, .92)), top + V((.6, 0, 1.10)), top + V((1.5, 0, 1.05))], circ(1, 6), 0, scale=[.05, .045, .03])
    return M.obj("galley_rudder_L%d" % lod, mats("dark", "iron"), coll, smooth_angle=35)


def _pennant(coll, name, L, h, material, tails=True, waves=2.2):
    M = kit.Mesh()
    n = 18
    for i in range(n):
        q = []
        for k in (i, i + 1):
            s = k / n
            y = .13 * L * .4 * math.sin(waves * 2 * PI * s) * s ** .7
            hh = h * (1 - .72 * s) if tails else h
            z = -.10 * L * s * s
            q += [V((-L * s, y, z - hh / 2)), V((-L * s, y, z + hh / 2))]
        f = [q[0], q[1], q[3], q[2]]
        M.face(f, 0, [(p.x, p.z) for p in f])
    return M.obj(name, [material], coll, smooth_angle=80)


def root_empty(coll, name, loc, heading, size=2.0):
    r = bpy.data.objects.new(name, None)
    r.empty_display_size = size
    r.location, r.rotation_euler = loc, (0, 0, heading)
    coll.objects.link(r)
    return r


def build_galley(collection, name="galley", loc=(0, 0, 0), heading=0.0, sail="set", oars="out", lod=0, striped=False,
                 yard_swing=0.0, rudder=True):
    """Ottoman fusta. sail: 'set' | 'furled' | 'none'.
    oars: a pose from OAR_POSES (separate objects, pivot at the thole), 'bank:<pose>' (one mesh, for crowds) or 'none'.
    lod 0 = close-up, 1 = crowds. Returns the root Empty; children are <name>.hull .mast .yard .sail .rudder .oar_P00 ..."""
    root = root_empty(collection, name, loc, heading)
    A = lambda part, me, **k: add(collection, f"{name}.{part}", me, root, **k)
    A("hull", proto(("ghull", lod), lambda c: _galley_hull(c, lod)))
    A("mast", proto(("gmast", lod), lambda c: _galley_mast(c, lod)), loc=(MAST_X, 0, 1.0))
    if rudder:
        A("rudder", proto(("grud", 0), lambda c: _galley_rudder(c, 0)), loc=(G_STERN - .15, 0, 0))
    foot = V((MAST_X, 0, 1.0))
    hoist, ang = (HOIST_SET, YARD_SET) if sail == "set" else (HOIST_FURLED, YARD_FURLED)
    # yard pivot = the hoist point: location.z hoists or lowers it, rotation Y peaks it, rotation Z swings it
    yard = A("yard", proto(("gyard", lod), lambda c: _galley_yard(c, lod)), loc=foot + hoist, rot=(0, ang, yard_swing))
    yard.rotation_mode = "XYZ"
    if sail == "set":
        me = proto(("gsail", lod, striped), lambda c: _galley_sail(c, lod, striped))
        add(collection, f"{name}.sail", me, yard)
        if lod == 0:
            def sheet(c):
                M = kit.Mesh()
                Y = _yard_mat(hoist, ang, yard_swing)
                rope(M, foot + Y @ (_yard_mat(hoist, ang).inverted() @ CLEW), (-9.4, 1.3, 2.7), .018, .05, 5, 3)
                rope(M, foot + Y @ V((YARD_F, 0, _bend(YARD_F))), (12.3, .3, 2.5), .018, 0, 5, 1)
                rope(M, foot + Y @ V((YARD_F - .1, 0, _bend(YARD_F))), (10.4, -1.3, 2.33), .018, 0, 5, 1)
                rope(M, foot + V((.25, .05, G_MAST_TOP + .55)), foot + hoist, .02, 0, 5, 1)
                return M.obj("galley_running_set", mats("rope"), c)
            A("sheets", proto(("gsheet", round(yard_swing, 3)), sheet))
    elif sail == "furled":
        add(collection, f"{name}.sail", proto(("gfurl", lod), lambda c: _furled(c, lod, YARD_F, YARD_A, _bend)), yard)
        def tie(c):
            M = kit.Mesh()
            rope(M, foot + V((.25, .05, G_MAST_TOP + .55)), foot + hoist + V((0, 0, .1)), .02, 0, 5, 1)
            return M.obj("galley_running_furled", mats("rope"), c)
        A("tie", proto(("gtie", 0), tie))
    if oars.startswith("bank:"):
        pose = oars[5:]
        A("oars", proto(("gbank", pose), lambda c: _oarbank(c, 1, pose)))
    elif oars != "none":
        sw, dip = OAR_POSES[oars]
        rnd = random.Random(name)
        for i, x, second in oar_slots():
            me = proto(("goar", lod, second), lambda c: _oar(c, lod, 1.35 if second else OAR_IN))
            for s, tag in ((1, "P"), (-1, "S")):
                o = A(f"oar_{tag}{i:02d}{'b' if second else ''}", me, loc=(x, s * G_OUT, OAR_Z),
                      rot=_oar_rot(s, sw + rnd.uniform(-.02, .02), dip + rnd.uniform(-.015, .015)))
                if s < 0: o.delta_rotation_euler = (0, 0, PI)
    pen = proto(("gpen",), lambda c: _pennant(c, "galley_pennant", 3.4, .55, M_("cl_red")))
    A("pennant", pen, loc=(MAST_X + .26, 0, 1.0 + G_MAST_TOP + .95))
    return root


def crew_seats():
    """Hull-space (x, y, z, facing) of every rower's seat, one per oar; they face aft (-X). See build_rowers.py for the men."""
    return [(seat_x(i, y), s * y, SEAT_Z, PI) for i, _, second in oar_slots() for s in (1, -1) for y in ((1.30,) if second else (.80,))]


def stroke(u, sweep_a=.21, dip=.22, lift=-.01):
    """(sweep, dip) of an oar at phase u of the stroke: drop in, drive, lift out, return. Oars and rowers both use this."""
    u %= 1.0
    if u < .08: return -sweep_a, lerp(lift, dip, smooth(u / .08))
    if u < .46: return lerp(-sweep_a, sweep_a, smooth((u - .08) / .38)), dip
    if u < .54: return sweep_a, lerp(dip, lift, smooth((u - .46) / .08))
    return lerp(sweep_a, -sweep_a, smooth((u - .54) / .46)), lift


def animate_rowing(root, period=72, start=1, sweep_a=.21, dip=.22, lift=-.01):
    """Give every separate oar of a galley the same looping stroke: catch, drive, lift, return. One action per side is
    shared by all galleys with the same settings, so a fleet costs two actions. The sweep is what a seated man can reach
    (0.7 m at the hands, 2.4 m at the blade). build_rowers.crew_ship() calls this and adds the men."""
    for o in root.children:
        part = o.name.split(".")[-1] if "oar_" in o.name else ""
        tag = o.name.split("oar_")[1][0] if "oar_" in o.name else None
        if tag not in ("P", "S"): continue
        side = 1 if tag == "P" else -1
        k = f"row_{tag}_{period}_{start}_{sweep_a}_{dip}_{lift}"
        act = bpy.data.actions.get(k)
        ad = o.animation_data_create()
        if act is None:
            for f in range(period + 1):
                o.rotation_euler = _oar_rot(side, *stroke(f / period, sweep_a, dip, lift))
                o.keyframe_insert("rotation_euler", frame=start + f)
            act = o.animation_data.action
            act.name = k
            for fc in _fcurves(act):
                for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
                fc.modifiers.new("CYCLES")
        else:
            ad.action = act
            if hasattr(ad, "action_slot") and act.slots: ad.action_slot = act.slots[0]


def _fcurves(act):
    if hasattr(act, "fcurves"): return list(act.fcurves)
    return [fc for l in act.layers for st in l.strips for b in st.channelbags for fc in b.fcurves]


def float_at(root, x, y, heading, draft, amp=.10, roll=.02, seed=0):
    """Set a ship on the water and give it a cheap, endless bob (plain sine drivers, no Python handler)."""
    root.location, root.rotation_euler = (x, y, -draft), (0, 0, heading)
    r = random.Random(seed)
    for path, i, base, a, w in (("location", 2, -draft, amp, .95), ("rotation_euler", 0, 0, roll, .72), ("rotation_euler", 1, 0, roll * .5, .83)):
        d = root.driver_add(path, i).driver
        d.expression = f"{base:.4f}+{a:.4f}*sin(frame/30*{w * r.uniform(.85, 1.15):.4f}+{r.uniform(0, 6.28):.4f})"
    return root


# ------------------------------------------------------------------ the roundship (nave / cocha)
def _r_half(t):
    u = 2 * t - 1
    return .16 + (R_HALF - .16) * (1 - abs(u) ** (2.7 if u > 0 else 3.0)) ** .9


def _r_sheer(t):
    u = 2 * t - 1
    return 6.6 + (2.0 * u * u * u if u > 0 else -2.2 * u ** 3)


ROUND = Hull(_r_half, _r_sheer,
             stem=lambda h: 9.6 + (R_BOW - 9.6) * h ** .60,
             stern=lambda h: -12.8 + (R_STERN + 12.8) * h ** .8,
             mid=(.62, 1.05), end_pow=3.0, kz=.38, kw=.17, tumble=.13)
R_MAIN, R_MIZ, R_FORE = 0.6, -10.2, 12.2         # mast positions; assumed
R_TOP = 26.5             # main mast head above the keel; assumed (mast roughly 2.7 x beam)


def r_t(x, h=.8):
    a, b = ROUND.stern(h), ROUND.stem(h)
    return (x - a) / (b - a)


def _castle(M, line, z, height, mats_, hi, shields=True, open_edges=(), rnd=None, gap=1.05):
    """Fighting castle on a closed plan. line = CCW [(x, y)], z = floor height function(x), posts lean out a little."""
    WALL, TIM, DECK, DARK, IRON, SH = mats_
    n = len(line)
    cx = sum(p[0] for p in line) / n
    P = [V((x, y, z(x))) for x, y in line]
    M.face(P, DECK, [(p.x, p.y) for p in P])
    M.face([p - V((0, 0, .16)) for p in reversed(P)], DARK, [(p.x, p.y) for p in reversed(P)])
    k = 0
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        d = (b - a); L = d.length; d.normalize()
        out = V((d.y, -d.x, 0)).normalized()
        beam(M, a - V((0, 0, .12)) - d * .06, b - V((0, 0, .12)) + d * .06, .22, .30, DARK, c=.12 if hi else 0)
        if i in open_edges: continue
        lean = out * .10
        U = lambda p, h: p + V((0, 0, h)) + lean * (h / height)
        # planked breastwork, both faces, then an open arcade below the top rail
        hw = height * .60
        for off, flip in ((.03, 0), (-.03, 1)):
            f = [a + out * off, b + out * off, U(b, hw) + out * off, U(a, hw) + out * off]
            uv = [(0, 0), (L, 0), (L, hw), (0, hw)]
            if flip: f.reverse(); uv.reverse()
            M.face(f, WALL, uv)
        beam(M, U(a, hw), U(b, hw), .13, .10, TIM, c=.15 if hi else 0)
        beam(M, U(a, height), U(b, height), .17, .12, DARK, c=.15 if hi else 0)
        np = max(1, round(L / gap))
        for j in range(np + 1):
            q = a.lerp(b, j / np)
            beam(M, q, U(q, height), .12, .12, TIM, up=out, c=0)
            if j < np and hi:       # curved braces turn each bay into an arch
                q2 = a.lerp(b, (j + 1) / np)
                for s0, s1 in ((q, q2), (q2, q)):
                    e = (s1 - s0) / np * np
                    pts = [U(s0, hw + (height - hw) * .35), U(s0.lerp(s1, .16), hw + (height - hw) * .72), U(s0.lerp(s1, .5), height - .10)]
                    sweep(M, pts, rect(.07, .08, 0), TIM, up=out)
            if j < np and shields and L > 1.2:
                m = a.lerp(b, (j + .5) / np)
                # pavise: tall rectangular shield hung outside
                c = U(m, hw * .55) + out * .10
                w, hh = .30, .47
                s = d
                pts = [c - s * w - V((0, 0, hh)), c + out * .06 - V((0, 0, hh)), c + s * w - V((0, 0, hh))]
                top = [p + V((0, 0, 2 * hh)) for p in pts]
                mm = SH[(k * 5 + i) % len(SH)]; k += 1
                for q0 in range(2):
                    M.face([pts[q0], pts[q0 + 1], top[q0 + 1], top[q0]], mm)
                M.face([top[2], top[1], top[0]], mm)
                if hi:
                    # painted bar down the pavise
                    f = [c + out * .075 - s * .045 - V((0, 0, hh * .92)), c + out * .075 + s * .045 - V((0, 0, hh * .92)),
                         c + out * .075 + s * .045 + V((0, 0, hh * .92)), c + out * .075 - s * .045 + V((0, 0, hh * .92))]
                    M.face(f, SH[(k + 1) % len(SH)])


def _round_hull(coll, lod):
    hi = lod == 0
    M = kit.Mesh()
    H = ROUND
    HULL, PIT, TIM, DARK, DECK, CAS, IRON, ROPE, S1, S2, S3, S4 = range(12)
    nt = 48 if hi else 22
    ts = [.5 - .5 * math.cos(PI * i / nt) for i in range(nt + 1)]
    N = 30 if hi else 12
    H.shell(M, N, ts, lambda k: PIT if k < N * .60 else HULL, .25 if hi else .5, .009, simple=not hi)
    path = _end_path(H, 0, 0, .19)
    path = [path[0] + V((-.10, 0, 1.0))] + path + [path[-1] + V((.45, 0, .9))]
    sweep(M, path, rect(.38, .42, .12 if hi else 0), DARK, up=(0, 1, 0))
    rts = ts if hi else ts[::2]
    qs = [H.q_at(.5, z) for z in (3.5, 4.3, 5.1, 5.85)]
    for i, q in enumerate(qs):          # four wales following the strong sheer
        H.rail(M, rts, q, rect(.20, .28 if i < 3 else .2, .22 if hi else 0), DARK, off=.07)
    H.rail(M, rts, 1.0, rect(.34, .14, .15 if hi else 0), TIM, dz=.05)
    deck = lambda t: _r_sheer(t) - 1.05
    H.lining(M, rts, H.q_at(.5, 5.45), .10, CAS)
    H.deck(M, rts, deck, DECK, .06, .16)
    # vertical riders (skids) over the wales and heads of the through-beams
    for i in range(11):
        t = lerp(.20, .80, i / 10)
        for s in (1, -1):
            k = 7 if hi else 3
            q0 = H.q_at(t, 3.3)
            sweep(M, [H.p(t, lerp(q0, .995, j / k), s, .17) for j in range(k + 1)], rect(.17, .15, .15 if hi else 0), TIM, up=(1, 0, 0))
    for i in range(6):
        t = lerp(.26, .76, i / 5)
        for s in (1, -1):
            p = H.p(t, qs[2], s)
            beam(M, p - V((0, s * .2, 0)), p + V((0, s * .42, 0)), .30, .30, DARK, c=.15 if hi else 0)
    # waist: hatch, coaming, ship's boat on chocks
    zd = deck(.5) + .16
    for a in (-1, 1):
        beam(M, (-4.4, a * 1.0, zd + .15), (-1.6, a * 1.0, zd + .15), .14, .32, TIM, c=0)
        beam(M, (-3.0 + a * 1.4, -1.0, zd + .15), (-3.0 + a * 1.4, 1.0, zd + .15), .14, .32, TIM, c=0)
    M.box(-4.3, -1.7, -.95, .95, zd + .1, zd + .27, DARK)
    if hi:
        B = Hull(lambda t: .05 + .85 * (1 - abs(2 * t - 1) ** 2.6), lambda t: .85 + .3 * (2 * t - 1) ** 2, lambda h: 2.0 + .7 * h, lambda h: -2.2 - .3 * h,
                 (.8, 1.2), 2.4, .08, .04)
        b2 = kit.Mesh(); tb = [i / 14 for i in range(15)]
        B.shell(b2, 6, tb, lambda k: HULL, .17, simple=True); B.lining(b2, tb, .05, .04, TIM); B.rail(b2, tb, 1, rect(.08, .06, 0), DARK)
        for x in (-1.1, 0, 1.0): beam(b2, (x, -.8, .62), (x, .8, .62), .2, .05, TIM, c=0)
        o = V((5.0, 0, deck(r_t(5.0)) + .28))
        for f, uv, mm in zip(b2.f, _face_uv(b2), b2.m): M.face([b2.v[i] + o for i in f], mm, uv)
    # castles
    cm = (CAS, TIM, DECK, DARK, IRON, (S1, S2, S3, S4))
    # forecastle: triangular, thrown out over the stem, as on Mediterranean naves; overhang assumed
    fz = lambda x: 9.35 + .07 * (x - 9)
    fore = [(8.2, -3.15), (12.6, -2.35), (17.6, -.42), (17.6, .42), (12.6, 2.35), (8.2, 3.15)]
    _castle(M, fore, fz, 1.75, cm, hi, open_edges=() )
    for x, w in ((8.35, 3.05), (10.4, 2.7), (12.4, 2.3), (14.2, 1.7), (15.8, 1.05)):
        beam(M, (x, -w - .25, fz(x) - .33), (x, w + .25, fz(x) - .33), .24, .26, DARK, c=0)
    for s in (1, -1):       # bulkhead sides between sheer and castle floor
        xs = [8.3 + i * (15.0 - 8.3) / 8 for i in range(9)]
        cs = lambda x: (3.1 - (x - 8.2) * .18 if x < 12.6 else 2.3 - (x - 12.6) * .385)
        lo = [H.p(min(1, r_t(x, .95)), 1, s) for x in xs]
        for i in range(8):
            f = [lo[i], lo[i + 1], V((xs[i + 1], s * cs(xs[i + 1]), fz(xs[i + 1]) - .2)), V((xs[i], s * cs(xs[i]), fz(xs[i]) - .2))]
            if s > 0: f.reverse()
            M.face(f, CAS, [(p.x, p.z) for p in f])
            if i % 2 == 0:
                beam(M, lo[i], (xs[i], s * (cs(xs[i]) + .06), fz(xs[i]) - .2), .16, .18, TIM, up=(1, 0, 0), c=0)
        a, b = H.p(.965, .72, s, .05), V((16.4, s * .62, fz(16.4) - .3))
        sweep(M, [a, a.lerp(b, .5) + V((0, 0, -.35)), b], rect(.22, .28, .15 if hi else 0), DARK)     # knee under the overhang
    zf0 = deck(r_t(8.3))
    M.face([(8.3, -3.0, zf0), (8.3, 3.0, zf0), (8.3, 3.0, fz(8.3) - .2), (8.3, -3.0, fz(8.3) - .2)][::-1], CAS, [(3, 3), (-3, 3), (-3, 0), (3, 0)])
    M.box(8.24, 8.29, -.5, .5, zf0 + .05, zf0 + 1.8, DARK)
    # aftercastle: two storeys, the lower the full width, the upper (poop) shorter
    az = lambda x: 8.75 - .045 * (x + 5)
    aft = [(-16.3, -2.35), (-11.0, -3.55), (-4.6, -3.9), (-4.6, 3.9), (-11.0, 3.55), (-16.3, 2.35)]
    aft = [(x, y) for x, y in aft]
    _castle(M, aft, az, 1.9, cm, hi)
    uz = lambda x: 11.0 - .05 * (x + 9)
    up = [(-17.0, -2.05), (-9.0, -3.05), (-9.0, 3.05), (-17.0, 2.05)]
    _castle(M, up, uz, 1.45, cm, hi)
    for x in (-16.4, -14, -11.6, -9.3):
        w = lerp(2.05, 3.05, (x + 17) / 8)
        for s in (1, -1): beam(M, (x, s * w * .97, az(x)), (x, s * w, uz(x)), .16, .16, TIM, up=(1, 0, 0), c=0)
        beam(M, (x, -w - .3, uz(x) - .28), (x, w + .3, uz(x) - .28), .2, .22, DARK, c=0)
    for x in (-15.6, -13.4, -11.2, -9, -6.8, -4.8):
        w = 3.9 - .055 * (-4.6 - x) * 1 if x > -11 else lerp(2.35, 3.55, (x + 16.3) / 5.3)
        beam(M, (x, -w - .35, az(x) - .30), (x, w + .35, az(x) - .30), .24, .26, DARK, c=0)
    for s in (1, -1):
        xs = [-15.1 + i * (10.4 / 10) for i in range(11)]
        ws = lambda x: 3.55 + (x + 11) * .0547 if x > -11 else lerp(2.35, 3.55, (x + 16.3) / 5.3)
        lo = [H.p(max(0, r_t(x, .95)), 1, s) for x in xs]
        for i in range(10):
            f = [lo[i], lo[i + 1], V((xs[i + 1], s * ws(xs[i + 1]) * .98, az(xs[i + 1]) - .2)), V((xs[i], s * ws(xs[i]) * .98, az(xs[i]) - .2))]
            if s > 0: f.reverse()
            M.face(f, CAS, [(p.x, p.z) for p in f])
            if i % 2 == 0:
                beam(M, lo[i] + V((0, s * .05, 0)), (xs[i], s * (ws(xs[i]) + .05), az(xs[i]) - .2), .16, .18, TIM, up=(1, 0, 0), c=0)
    za0 = deck(r_t(-4.7))
    M.face([(-4.7, -3.8, za0), (-4.7, 3.8, za0), (-4.7, 3.8, az(-4.7) - .2), (-4.7, -3.8, az(-4.7) - .2)], CAS, [(-3.8, 0), (3.8, 0), (3.8, 3), (-3.8, 3)])
    M.box(-4.70, -4.64, -.55, .55, za0 + .05, za0 + 1.85, DARK)
    # stern closure between the round tuck and the castle
    a, b = H.p(0, 1, 1), H.p(0, 1, -1)
    M.face([V((-15.1, 2.45, az(-15) - .2)), V((-15.1, -2.45, az(-15) - .2)), b, a], CAS, [(2.4, 2), (-2.4, 2), (-.2, 0), (.2, 0)])
    # bowsprit, anchors, channels
    pole(M, (12.8, .5, 9.7), (22.0, .5, 13.0), .24, .13, 10 if hi else 6, TIM, 3)
    for s in (1, -1):
        beam(M, (-3.2, s * 4.62, 6.5), (1.9, s * 4.66, 6.5), .42, .12, DARK, c=0)
        if hi:
            an = V((11.0, s * 3.4, 7.2))
            beam(M, an, an + V((-.2, s * .25, -2.5)), .11, .11, IRON, up=(1, 0, 0))
            c = an + V((-.2, s * .25, -2.5))
            sweep(M, [c + V((-.85, 0, .62)), c + V((-.5, 0, .12)), c, c + V((.5, 0, .12)), c + V((.85, 0, .62))], rect(.10, .10), IRON, up=(0, 1, 0), scale=[.6, .9, 1.1, .9, .6])
            beam(M, an + V((-.9, 0, -.15)), an + V((.9, 0, -.15)), .16, .16, TIM)
    # rudder
    st = [V((H.stern(h) - .42, 0, lerp(.35, H.sheer(0), h))) for h in [i / 6 * .82 for i in range(7)]]
    for i in range(6):
        for y in (.11, -.11):
            w0, w1 = lerp(1.35, .65, i / 6), lerp(1.35, .65, (i + 1) / 6)
            f = [st[i] + V((0, y, 0)), st[i + 1] + V((0, y, 0)), st[i + 1] + V((-w1, y, 0)), st[i] + V((-w0, y, 0))]
            if y > 0: f.reverse()
            M.face(f, DARK, [(p.z, p.x) for p in f])
        w0, w1 = lerp(1.35, .65, i / 6), lerp(1.35, .65, (i + 1) / 6)
        M.face([st[i] + V((-w0, .11, 0)), st[i + 1] + V((-w1, .11, 0)), st[i + 1] + V((-w1, -.11, 0)), st[i] + V((-w0, -.11, 0))], DARK)
        if i % 2: beam(M, st[i] + V((.45, 0, 0)), st[i] + V((-w0 + .1, 0, 0)), .28, .12, IRON, c=0)
    return M.obj("round_hull_L%d" % lod, mats("rhull", "rpitch", "timber", "dark", "deck", "castle", "iron", "rope", "sh_red", "sh_white", "sh_ochre", "sh_green"),
                 coll, smooth_angle=32)


def _face_uv(M):
    out, i = [], 0
    for f in M.f:
        out.append(M.uv[i:i + len(f)]); i += len(f)
    return out


def _round_masts(coll, lod, fore=True):
    hi = lod == 0
    M = kit.Mesh()
    SP, DK, RP, TB = range(4)
    n = 14 if hi else 7
    pole(M, (R_MAIN, 0, 1.2), (R_MAIN - .1, 0, R_TOP), .46, .25, n, SP, 5)
    pole(M, (R_MAIN - .1, 0, R_TOP - .4), (R_MAIN - .1, 0, R_TOP + 4.2), .13, .06, 8, SP, 1)
    pole(M, (R_MIZ, 0, 8), (R_MIZ - .5, 0, 20.5), .24, .13, 8, SP, 2)
    if fore: pole(M, (R_FORE, 0, 8), (R_FORE + .6, 0, 18.5), .22, .12, 8, SP, 2)
    if hi:
        for z in range(9, 25, 3):
            for k in range(4):
                r = lerp(.46, .25, (z - 1.2) / (R_TOP - 1.2))
                M.lathe([(r - .01, -.05), (r + .035, 0), (r - .01, .05)], 14, "Z", (R_MAIN - .05, 0, z + .1 * k), RP)
    # fighting top: "their turrets on the masts" [Pears]
    M.lathe([(.35, -.9), (1.15, 0), (1.45, 1.15), (1.52, 1.15), (1.52, 1.28), (1.38, 1.28), (1.08, .06), (0, .06)], 18 if hi else 10, "Z", (R_MAIN - .1, 0, R_TOP - 1.6), TB)
    for k in range(18 if hi else 0):
        a = 2 * PI * k / 18
        beam(M, (R_MAIN - .1 + 1.16 * math.cos(a), 1.16 * math.sin(a), R_TOP - 1.6), (R_MAIN - .1 + 1.50 * math.cos(a), 1.50 * math.sin(a), R_TOP - .35), .07, .09, DK, up=(math.cos(a), math.sin(a), 0), c=0)
    # shrouds and ratlines
    head = V((R_MAIN - .1, 0, R_TOP - 2.4))
    for s in (1, -1):
        feet = [V((x, s * 4.80, 6.6)) for x in ((-3.0, -2.1, -1.2, -.3, .6, 1.5) if hi else (-3, -.75, 1.5))]
        for f in feet:
            a = head + V((0, s * .25, 0))
            p = f.lerp(a, .06)
            rope(M, a, p, .035, .06, 5 if hi else 3, 3 if hi else 1, RP)
            if hi:
                blob(M, p, .13, 8, 5, DK); blob(M, f, .13, 8, 5, DK)
                for d in (-.06, 0, .06): rope(M, p + V((d, 0, 0)), f + V((d, 0, 0)), .014, 0, 4, 1, RP)
        if hi:
            for k in range(3, 34):
                q = k / 38
                a, b = feet[0].lerp(head, .06 + q * .9), feet[-1].lerp(head, .06 + q * .9)
                rope(M, a, b, .012, .02, 3, 2, RP)
        for x, z, top in [q for q in ((R_MIZ, 10.7, V((R_MIZ - .45, 0, 19.6))), (R_FORE, 9.6, V((R_FORE + .55, 0, 17.8)))) if fore or q[0] < 0]:
            for d in (-1.0, .1):
                w = 2.95 if x < 0 else 2.2
                rope(M, top, (x + d, s * w, z), .025, .04, 4 if hi else 3, 2, RP)
    rope(M, (R_MAIN, 0, R_TOP - 1.9), (16.9, 0, 10.9), .05, .12, 6 if hi else 3, 6, RP)       # main stay
    if fore: rope(M, (R_FORE + .6, 0, 18.0), (21.6, .5, 12.9), .03, .08, 5 if hi else 3, 3, RP)
    rope(M, (R_MIZ - .5, 0, 20.0), (R_MAIN, 0, 13.0), .03, .15, 5 if hi else 3, 4, RP)
    # small furled yards on fore and mizzen
    return M.obj("round_masts%d_L%d" % (3 if fore else 2, lod), mats("spar", "dark", "rope", "castle"), coll, smooth_angle=40)


R_YARD = 9.6             # half-length of main yard; assumed (about twice the beam overall)
R_YARD_Z = 22.3


def _round_yard(coll, lod):
    M = kit.Mesh()
    hi = lod == 0
    ys = [lerp(-R_YARD, R_YARD, i / 12) for i in range(13)]
    sweep(M, [(0, y, -.35 * (y / R_YARD) ** 2) for y in ys], circ(1, 10 if hi else 6), 0, scale=[lerp(.23, .09, abs(y) / R_YARD) for y in ys])
    for y in (-2.4, -1.4, -.4, .4, 1.4, 2.4):
        M.lathe([(.22, -.09), (.27, 0), (.22, .09)], 10 if hi else 5, "Y", (0, y, 0), 1)
    for s in (1, -1):       # lifts and braces travel with the yard
        rope(M, (0, s * R_YARD * .94, -.2), (.6, 0, 2.6), .022, .05, 5 if hi else 3, 3, 1)
    return M.obj("round_yard_L%d" % lod, mats("spar", "rope"), coll, smooth_angle=40)


def _square_sail(coll, lod, state, cross):
    """Main course with bonnet, origin at the yard. 'set' bellies forward (+X); 'slack' hangs in folds: the wind
    dropped under the Acropolis during the 20 April fight [Pears]."""
    M = kit.Mesh()
    ni, nj = (56, 26) if lod == 0 else (20, 9)
    HT = 13.2
    def pt(i, j):
        a, r = 2 * i / ni - 1, j / nj
        w = lerp(R_YARD * .93, R_YARD * (1.0 if state == "set" else .86), r)
        y = a * w
        top = -.35 * (a * .93) ** 2 - .22
        z = lerp(top, -HT + (1.5 if state == "set" else .55) * (1 - a * a), r)
        if state == "set":
            x = 3.3 * math.sin(PI * min(1, .10 + r * .74)) * (1 - abs(a) ** 2.6) ** .8 + 1.7 * r + .10 * math.sin(a * 21) * (1 - r) ** 2
        else:
            f = math.sin(a * 24 + 1.1 * math.sin(3 * a + 2.2 * r)) + .45 * math.sin(a * 43 + 2)
            x = .55 + .33 * f * (.25 + .75 * r) + .7 * math.sin(PI * r) * (1 - a * a)
            y += .12 * math.cos(a * 24) * r
        return V((x, y, z))
    G = [[pt(i, j) for j in range(nj + 1)] for i in range(ni + 1)]
    for i in range(ni):
        for j in range(nj):
            f = [G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j]]
            uv = [(R_YARD * 2 * ii / ni, HT * jj / nj) for ii, jj in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]
            a, r = abs(2 * (i + .5) / ni - 1), (j + .5) / nj
            red = cross and (a < .085 or (abs(r - .40) < .062)) and a < .72 and .06 < r < .92
            M.face(f, 1 if red else 0, uv)
    if lod == 0:            # bolt ropes, bonnet lacing, sheets
        for e in ([G[i][nj] for i in range(ni + 1)], G[0], G[-1]): sweep(M, e, circ(.045, 5), 2, cap=False)
        jb = round(nj * .78)
        sweep(M, [G[i][jb] + V((.03, 0, 0)) for i in range(ni + 1)], circ(.035, 4), 2, cap=False)
        for i in range(1, ni, 2):
            rope(M, G[i][jb] + V((.05, 0, .12)), G[i][jb] + V((.05, .05, -.22)), .014, 0, 3, 1, 2)
    for i, s in ((0, -1), (ni, 1)):
        rope(M, G[i][nj], (-5.5, s * 3.9, 8.9 - R_YARD_Z), .032, .25, 5 if lod == 0 else 3, 5, 2)
        rope(M, G[i][nj], (8.3, s * 3.2, 9.3 - R_YARD_Z), .032, .25, 5 if lod == 0 else 3, 5, 2)
    return M.obj(f"round_sail_{state}{'_cross' if cross else ''}_L{lod}", mats("sail_sq", "cl_red", "rope"), coll, smooth_angle=70)


def _round_furled(coll, lod):
    M = kit.Mesh()
    n = 40 if lod == 0 else 12
    ys = [lerp(-R_YARD * .92, R_YARD * .92, i / n) for i in range(n + 1)]
    sc = [.40 * (.45 + .6 * math.sin(PI * (i / n * .9 + .05))) * (.75 + .25 * abs(math.sin(i / n * PI * 11)) ** .5) for i in range(n + 1)]
    sweep(M, [(.08, y, -.35 * (y / R_YARD) ** 2 - .16 - s * .7) for y, s in zip(ys, sc)], [(math.cos(a) * (1 + .1 * math.sin(3 * a)), math.sin(a)) for a in [2 * PI * j / 10 for j in range(10)]], 0, scale=sc)
    return M.obj("round_sail_furled_L%d" % lod, mats("sail_sq"), coll, smooth_angle=60)


def _small_lateen_furled(coll, lod):
    M = kit.Mesh()
    xs = [lerp(5.5, -6.5, i / 14) for i in range(15)]
    sweep(M, [(x, 0, -.02 * x * x * .4) for x in xs], circ(1, 7), 0, scale=[lerp(.13, .05, abs(x) / 6.5) for x in xs])
    sweep(M, [(x, 0, -.008 * x * x - .22) for x in xs[1:-1]], circ(1, 8), 1, scale=[.19 * (.5 + .5 * math.sin(PI * (i + .5) / 13)) * (.85 + .15 * (i % 2)) for i in range(13)])
    return M.obj("round_mizzen_yard_L%d" % lod, mats("spar", "sail"), coll, smooth_angle=50)


def _flag(coll, kind, L=4.6, h=3.0):
    """Genoa: red cross on white. Empire: gold cross on red (the four betas of the Palaiologan arms are left out)."""
    M = kit.Mesh()
    nx, nz = 26, 14
    P = lambda i, j: V((-L * i / nx, .26 * math.sin(i / nx * 9 + j * .16) * (i / nx) ** .6, h * j / nz - .55 * (i / nx) ** 2))
    for i in range(nx):
        for j in range(nz):
            cr = abs((j + .5) / nz - .5) < .11 or abs((i + .5) / nx - .5) < .075
            f = [P(i, j), P(i, j + 1), P(i + 1, j + 1), P(i + 1, j)]
            M.face(f, 1 if cr else 0, [(p.x, p.z) for p in f])
    ms = mats("cl_white", "cl_red") if kind == "genoa" else mats("cl_red", "cl_gold")
    return M.obj("round_flag_" + kind, ms, coll, smooth_angle=80)


# colour schemes swap materials on the object, never on the mesh, so every variant shares the same data. All assumed.
#            topsides   castles    four pavise colours                                  foremast  cross on sail
LIVERY = {
    "red":   ("rhull",  "castle",  ("sh_red", "sh_white", "sh_red", "sh_white"),        True,     True),
    "ochre": ("rhull2", "cas_och", ("sh_ochre", "sh_green", "sh_white", "sh_green"),    False,    False),
    "dark":  ("rhull3", "cas_drk", ("sh_white", "sh_red", "sh_ochre", "sh_red"),        True,     False),
    "empire": ("rhull", "cas_red", ("sh_red", "sh_ochre", "sh_red", "sh_ochre"),        False,    False)}


def _slots(ob, keys):
    for i, k in keys.items():
        ob.material_slots[i].link = "OBJECT"
        ob.material_slots[i].material = M_(k)


def build_roundship(collection, name="roundship", loc=(0, 0, 0), heading=0.0, sail="set", flag="genoa", lod=0, brace=0.0, livery=None):
    """High-sided nave with castles. sail: 'set' | 'slack' | 'furled'. flag: 'genoa' | 'empire'.
    Three Genoese ships and one large imperial transport fought on 20 April [Barbaro, Pears].
    livery: 'red' | 'ochre' | 'dark' | 'empire' (colours, pavises, two or three masts, sail cross); shared meshes.
    Children: <name>.hull .masts .yard (pivot at the parrel: location.z hoists, rotation Z braces) .sail .mizzen .flag"""
    root = root_empty(collection, name, loc, heading, 4)
    A = lambda part, me, **k: add(collection, f"{name}.{part}", me, root, **k)
    top, cas, pav, fore, cross = LIVERY[livery or ("empire" if flag == "empire" else "red")]
    h = A("hull", proto(("rhull", lod), lambda c: _round_hull(c, lod)))
    _slots(h, {0: top, 5: cas, 8: pav[0], 9: pav[1], 10: pav[2], 11: pav[3]})
    m = A("masts", proto(("rmast", lod, fore), lambda c: _round_masts(c, lod, fore)))
    _slots(m, {3: cas})
    z = R_YARD_Z if sail != "furled" else 15.0
    yard = A("yard", proto(("ryard", lod), lambda c: _round_yard(c, lod)), loc=(R_MAIN + .55, 0, z), rot=(0, 0, brace))
    if sail == "furled":
        add(collection, f"{name}.sail", proto(("rfurl", lod), lambda c: _round_furled(c, lod)), yard)
    else:
        cr = cross
        add(collection, f"{name}.sail", proto(("rsail", lod, sail, cr), lambda c: _square_sail(c, lod, sail, cr)), yard)
    miz = proto(("rmiz", lod), lambda c: _small_lateen_furled(c, lod))
    A("mizzen", miz, loc=(R_MIZ - .3, .28, 18.0), rot=(0, math.radians(46), 0))
    if fore: A("foreyard", miz, loc=(R_FORE + .55, .25, 15.6), rot=(0, 0, PI / 2), scale=(.62, .9, .9))
    fl = proto(("rflag", flag), lambda c: _flag(c, flag))
    A("flag", fl, loc=(R_MAIN - .16, 0, R_TOP + 1.2), scale=(.8, .8, .8))
    def staff(c):
        M = kit.Mesh(); pole(M, (0, 0, -1.8), (-.35, 0, 4.6), .06, .035, 6)
        return M.obj("round_staff", mats("spar"), c)
    A("staff", proto(("rstaff",), staff), loc=(-16.6, 0, 12.6))
    A("ensign", fl, loc=(-16.9, 0, 14.1), scale=(.95, .95, .95))
    return root


# ------------------------------------------------------------------ the haul
CR_LEN = 15.0            # cradle runner length; assumed
CR_Y = .95               # runner half-spacing; assumed


def _cradle(coll):
    """Sledge under the galley: "large cradles under them, with stays against each of their sides ... well under-girded
    with ropes" [Krit]. Same origin as the galley (keel underside), bottom of the runners at z = -(RIDE - .24)."""
    M = kit.Mesh()
    H = GALLEY
    zb = -(RIDE - .24)
    h = CR_LEN / 2
    for s in (1, -1):
        pts = [V((-h - .5, s * CR_Y, zb + .52)), V((-h, s * CR_Y, zb + .24)), V((-h + .8, s * CR_Y, zb + .17))] + \
              [V((x, s * CR_Y, zb + .17)) for x in (-3.5, 0, 3.5, h - .8)] + [V((h, s * CR_Y, zb + .24)), V((h + .5, s * CR_Y, zb + .52))]
        sweep(M, pts, rect(.28, .34, .16), 0)
        rnd = random.Random(s)
    for i in range(7):
        x = lerp(-h + .9, h - .9, i / 6)
        t = g_t(x, .3)
        beam(M, (x, -2.35, zb + .40), (x, 2.35, zb + .40), .24, .20, 0, c=.16)                 # cross bolster
        M.box(x - .13, x + .13, -.16, .16, zb + .48, .0, 0)                                      # keel block
        for s in (1, -1):
            # bilge chock cut to the hull section
            qa, qb = H.q_at(t, .24), H.q_at(t, .52)
            pts = [H.p(t, lerp(qa, qb, k / 4), s, .015) for k in range(5)]
            for y in (-.12, .12):
                poly = [V((x + y, p.y, p.z)) for p in pts] + [V((x + y, pts[-1].y + s * .08, zb + .49)), V((x + y, max(.2, abs(pts[0].y)) * s, zb + .49))]
                if (y > 0) == (s > 0): poly.reverse()
                M.face(poly, 0, [(p.y, p.z) for p in poly])
            ed = pts + [V((x, pts[-1].y + s * .08, zb + .49))]
            for a, b in zip(ed, ed[1:]):
                f = [V((x - .12, a.y, a.z)), V((x + .12, a.y, a.z)), V((x + .12, b.y, b.z)), V((x - .12, b.y, b.z))]
                M.face(f, 0, [(p.x, p.y + p.z) for p in f])
            # stay (raking prop) to the lower wale, with wedge and lashing
            if i % 1 == 0:
                w = H.p(g_t(x, .6), H.q_at(g_t(x, .6), .92), s, .06)
                foot = V((x + (.25 if i % 2 else -.25), s * 2.18, zb + .50))
                pole(M, foot, w, .075, .06, 8, 1)
                sweep(M, [foot + V((-.16, 0, .06)), foot + V((.16, 0, .06))], circ(.10, 8), 2)
                rope(M, foot + V((0, 0, .02)), V((x, s * CR_Y, zb + .36)), .025, 0, 5, 1, 2)
        # under-girding rope round the hull
        if i in (1, 3, 5):
            for d in (.30, .36):
                tt = g_t(x + d, .4)
                for s in (1, -1):
                    sweep(M, [H.p(tt, lerp(.02, .97, k / 9), s, .025) for k in range(10)], circ(.022, 5), 2, up=(1, 0, 0), cap=False)
    for x in (-h - .15, h + .15):
        beam(M, (x, -1.35, zb + .44), (x, 1.35, zb + .44), .20, .20, 0, c=.2)
        for s in (1, -1):
            for d in (-.05, .02, .09): M.lathe([(.16, -.03), (.19, 0), (.16, .03)], 10, "Y", (x, s * 1.1 + d, zb + .44), 2)
    return M.obj("haul_cradle", mats("timber", "rawlog", "rope"), coll, smooth_angle=35)


def _track_piece(coll, seed, L):
    """L metres of trackway: two bedded sills with greased cross logs. Ground = Z 0, log tops at 0.24."""
    M = kit.Mesh()
    r = random.Random(seed)
    for s in (1, -1):
        for a, b in ((0, L * .52), (L * .5, L + .1)):
            y = s * (1.25 + r.uniform(-.06, .06))
            sweep(M, [(a, y, .015), (b, y + r.uniform(-.05, .05), .02)], rect(.26, .14, .2), 1)
    n = round(L / .86)
    for i in range(n):
        x = (i + .5) * L / n + r.uniform(-.06, .06)
        k = r.uniform(-.035, .035)
        rad = r.uniform(.088, .118)
        ln = LOG_LEN / 2 * r.uniform(.90, 1.06)
        o = r.uniform(-.12, .12)
        ys = [-ln + o, -1.35, 0, 1.35, ln + o]
        pts = [V((x + k * y, y, .24 - rad + r.uniform(-.008, .008))) for y in ys]
        sc = [rad * r.uniform(.9, 1.08) for _ in ys]
        # bare ends, greased middle
        for (p0, p1, s0, s1, m) in ((0, 1, sc[0], sc[1], 2), (1, 3, sc[1], sc[3], 0), (3, 4, sc[3], sc[4], 2)):
            sweep(M, [pts[p0], pts[p1]], circ(1, 9), m, up=(0, 0, 1), scale=[s0, s1], cap=True)
    return M.obj("haul_track_%d" % seed, mats("grease", "timber", "rawlog"), coll, smooth_angle=40)


def _capstan(coll, part):
    """Frame (static) and drum (pivot on its own Z axis). "Certain machines and capstans" [Krit]; form assumed."""
    M = kit.Mesh()
    if part == "frame":
        for s in (1, -1):
            beam(M, (-1.5, s * .75, .13), (1.5, s * .75, .13), .24, .26, 0)
            beam(M, (s * .85, -1.0, .32), (s * .85, 1.0, .32), .22, .18, 0)
            for x in (-1.3, 1.3):
                pole(M, (x, s * .75, -.3), (x * 1.03, s * .78, .62), .07, .05, 7, 1)
        beam(M, (-.95, 0, .33), (.95, 0, .33), .40, .16, 0)
        return M.obj("haul_capstan_frame", mats("timber", "rawlog"), coll, smooth_angle=35)
    M.lathe([(0, .40), (.30, .40), (.30, .52), (.22, .58), (.20, .80), (.22, 1.0), (.30, 1.05), (.32, 1.38), (.27, 1.44), (0, 1.44)], 14, "Z", (0, 0, 0), 0)
    for k in range(5):
        M.lathe([(.20, -.03), (.245, 0), (.20, .03)], 14, "Z", (0, 0, .64 + .058 * k), 1)
    for a in (0, PI / 2):
        c, s = math.cos(a), math.sin(a)
        z = 1.17 + (.1 if a else 0)
        pole(M, (-3.0 * c, -3.0 * s, z), (3.0 * c, 3.0 * s, z), .05, .042, 8, 2)
    return M.obj("haul_capstan_drum", mats("dark", "rope", "rawlog"), coll, smooth_angle=40)


def _rope_unit(coll, r, sag):
    """Rope from x=0 to x=1, scaled in X only; lay_rope() aims it, so all ropes share this mesh."""
    M = kit.Mesh()
    rope(M, (0, 0, 0), (1, 0, 0), r, sag, 6, 10)
    return M.obj("haul_rope", mats("rope"), coll, smooth_angle=60)


def lay_rope(ob, a, b):
    """Stretch a haul rope between two world points. Keyframe or call once per frame."""
    a, b = V(a), V(b)
    d = b - a
    ob.location = a
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (0, -math.atan2(d.z, math.hypot(d.x, d.y)), math.atan2(d.y, d.x))
    ob.scale = (d.length, 1, 1)


class Haul:
    """Result of build_haul. x runs from the Bosphorus shore (0) to the Golden Horn shore (length)."""
    def __init__(s, length, height, bend, lanes, gap):
        s.length, s.height, s.bend, s.lanes, s.gap = length, height, bend, lanes, gap
        s.ships, s.cradles, s.ropes, s.capstans = [], [], [], []

    def profile(s, x):
        """Steep for more than half the way, a short level, then down to the Horn [Krit, Pears]."""
        L, H = s.length, s.height
        a, b = .56 * L, .64 * L
        if x < 0: return -2.4 * (1 - math.exp(.10 * x / 2.4))
        if x <= a:
            u = x / a
            return lerp(H * smooth(u), .10 * x, (1 - smooth(u * 5))) if u < .2 else H * smooth(u)
        if x <= b: return H
        g = H / (L - b)                                  # the slope runs straight on into the water: a slipway
        if x > L: return -2.8 * (1 - math.exp(-g * (x - L) / 2.8))
        u = (x - b) / (L - b)
        return H * (1 - u * u * (2 - u))

    def y(s, x, lane=0):
        return s.bend * math.sin(PI * 2 * x / s.length) + lane * s.gap

    def point(s, x, lane=0):
        return V((x, s.y(x, lane), s.profile(x)))

    def place(s, root, x, lane=0, half=CR_LEN / 2):
        """Set a ship and its cradle on the track at x. Call per keyframe (or in a frame loop); it follows slope
        and bend, and past the shoreline each end floats as soon as the water carries it, so x > length is the launch."""
        a, b = s.point(x - half, lane), s.point(x + half, lane)
        lz = RIDE + DRAFT_GALLEY                         # below this the end of the keel is afloat
        afloat = a.z < -lz and b.z < -lz
        a.z, b.z = max(a.z, -lz), max(b.z, -lz)
        d = b - a
        lift = 0 if min(a.z, b.z) <= -lz else max(s.profile(lerp(a.x, b.x, k / 10)) - lerp(a.z, b.z, k / 10) for k in range(11))
        n = V((-d.z, 0, math.hypot(d.x, d.y))).normalized()
        m = (a + b) / 2
        root.location = V((m.x, m.y, m.z + max(0, lift))) + n * RIDE
        for c in root.children:                          # the cradle is left behind once the hull floats
            if c.name.endswith(".cradle"): c.hide_render = c.hide_viewport = afloat
        root.rotation_mode = "XYZ"
        root.rotation_euler = (0, -math.atan2(d.z, math.hypot(d.x, d.y)), math.atan2(d.y, d.x))
        return root


def _haul_ground(name):
    m, n = kit._start(name)
    pos = n("ShaderNodeNewGeometry").outputs["Position"]
    w = n("ShaderNodeAttribute", props={"attribute_name": "wear"}).outputs["Fac"]
    a = n("ShaderNodeTexNoise", Vector=pos, Scale=.045, Detail=4.0, Roughness=.65).outputs[0]
    b = n("ShaderNodeTexNoise", Vector=pos, Scale=1.6, Detail=4.0, Roughness=.75).outputs[0]
    c = n("ShaderNodeTexNoise", Vector=pos, Scale=.35, Detail=3.0).outputs[0]
    grass = n.mix(n.ramp(c, .35, .65), (.105, .118, .038, 1), (.190, .170, .070, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(a, .48, .64), .75), grass, (.25, .18, .105, 1))
    edge = n("ShaderNodeMapRange", i0=n.math("ADD", w, n.math("MULTIPLY", n.math("SUBTRACT", c, .5), .9)), i1=.30, i2=.62).outputs[0]
    mud = n.mix(n.ramp(b, .32, .68), (.095, .062, .037, 1), (.230, .160, .098, 1))
    col = n.mix(edge, col, mud)
    col = n.mix(n.math("MULTIPLY", n.ramp(b, .3, .7), .55), col, (.42, .42, .36, 1), "MULTIPLY")
    z = n("ShaderNodeSeparateXYZ", Vector=pos).outputs[2]
    wet = n("ShaderNodeMapRange", i0=n.math("ADD", z, n.math("MULTIPLY", c, .6)), i1=.55, i2=1.3, i3=1.0, i4=0.0).outputs[0]
    col = n.mix(wet, col, (.12, .10, .075, 1))
    return kit._finish(m, n, col, 1.0, n.math("ADD", b, n.math("MULTIPLY", c, 1.5)), .7, .22)


def _bush(coll, seed):
    M = kit.Mesh()
    r = random.Random(seed)
    for k in range(4):
        c = V((r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(.25, .75)))
        rad = r.uniform(.45, .85)
        pr = lambda a, h: rad * (1 + .55 * (noise.noise(V((math.cos(a) * 2.1, math.sin(a) * 2.1, h * 3)) * 1.9 + c * 7)))
        N, R = 11, 7
        g = [[c + V((pr(2 * PI * i / N, j / R) * math.sin(PI * j / R) * math.cos(2 * PI * i / N), pr(2 * PI * i / N, j / R) * math.sin(PI * j / R) * math.sin(2 * PI * i / N),
                    -.75 * pr(2 * PI * i / N, j / R) * math.cos(PI * j / R))) for i in range(N)] for j in range(R + 1)]
        for j in range(R):
            for i in range(N):
                M.face([g[j][i], g[j][(i + 1) % N], g[j + 1][(i + 1) % N], g[j + 1][i]], 0)
    return M.obj("haul_bush_%d" % seed, [mat("bush", lambda k: kit.mat_plain(k, (.050, .066, .024), 1.0, .85, 8.0, bump=1.0))], coll, smooth_angle=75)


def _tree(coll, kind):
    """Cypress or a broad crown for scale on the hillside. Species and density assumed."""
    M = kit.Mesh()
    r = random.Random(kind)
    pole(M, (0, 0, -.4), (.1, 0, 2.4), .20, .13, 7, 1)
    if kind == 0:
        lumps = [(V((0, 0, 5.4)), 1.15, 4.6)]
    else:
        lumps = [(V((r.uniform(-1.5, 1.5), r.uniform(-1.5, 1.5), r.uniform(3.0, 4.9))), r.uniform(1.1, 1.9), r.uniform(1.0, 1.5)) for _ in range(7)]
    N, K = (12, 14) if kind == 0 else (10, 7)
    for c, w, h in lumps:
        g = []
        for j in range(K + 1):
            f = j / K
            sh = math.sin(PI * f) ** .75 * (1.25 - .75 * f if kind == 0 else 1)
            g.append([c + V((w * sh * math.cos(2 * PI * i / N) * k, w * sh * math.sin(2 * PI * i / N) * k, -h * math.cos(PI * f)))
                      for i in range(N) for k in [1 + .75 * noise.noise(V((math.cos(2 * PI * i / N) * 2.2, math.sin(2 * PI * i / N) * 2.2, f * 6)) * 1.4 + c)]])
        for j in range(K):
            for i in range(N): M.face([g[j][i], g[j][(i + 1) % N], g[j + 1][(i + 1) % N], g[j + 1][i]], 0)
    return M.obj("haul_tree_%d" % kind, [mat("leaf", lambda k: kit.mat_plain(k, (.036, .052, .020), 1.0, .85, 6.0, bump=1.0)), M_("dark")], coll, smooth_angle=75)


def _turf(coll, seed):
    """6 x 6 m of grass blades and stones, scattered beside the track so the ground holds up near the lens."""
    M = kit.Mesh()
    r = random.Random(seed)
    for _ in range(46):
        cx, cy, h0 = r.uniform(-3, 3), r.uniform(-3, 3), r.uniform(.10, .34)
        for _ in range(7):
            a, h = r.uniform(0, 2 * PI), h0 * r.uniform(.6, 1.2)
            b = V((cx + r.uniform(-.13, .13), cy + r.uniform(-.13, .13), -.03))
            w = V((-math.sin(a), math.cos(a), 0)) * .013
            M.face([b - w, b + w, b + V((math.cos(a) * h * .55, math.sin(a) * h * .55, h))], 0)
    for _ in range(9):
        c = V((r.uniform(-3, 3), r.uniform(-3, 3), 0)); q = r.uniform(.04, .17)
        g = [c + V((q * math.cos(k * 1.257) * r.uniform(.7, 1.2), q * math.sin(k * 1.257) * r.uniform(.7, 1.2), -.02)) for k in range(5)]
        t = [c + (p - c) * .55 + V((0, 0, q * r.uniform(.45, .7))) for p in g]
        for k in range(5): M.face([g[k], g[(k + 1) % 5], t[(k + 1) % 5], t[k]], 1)
        M.face(t, 1)
    return M.obj("haul_turf_%d" % seed, [mat("turf", lambda k: kit.mat_plain(k, (.155, .150, .055), 1.0, .6, .8, bump=0)), mat("stone", lambda k: kit.mat_plain(k, (.150, .125, .095), .95, .4, 6.0))], coll)


def _logpile(coll):
    M = kit.Mesh()
    r = random.Random(2)
    for row, n in enumerate((5, 4, 3)):
        for i in range(n):
            y = (i - (n - 1) / 2) * .29
            x = r.uniform(-.2, .2)
            pole(M, (x - 2.0, y, .14 + row * .245), (x + 2.0, y + r.uniform(-.04, .04), .14 + row * .245), .135, .12, 8, 0, 1)
    return M.obj("haul_logpile", mats("rawlog"), coll, smooth_angle=40)


def build_haul(collection, count=12, length=640.0, height=46.0, bend=7.0, lanes=1, spacing=None, first=None, lod=1, lod0_near=None,
               water=True, scrub=190, turf=650, trees=80, far_shore=True, seed=3, relief=1.0, cape=None,
               sails=None, tackle=True, row_all=False):
    """Trackway over the Galata hill with galleys on cradles. Bosphorus at x<0, Golden Horn at x>length, water Z=0.

    count     ships on the track at once. The total is DISPUTED: 72 [Barbaro], 67 [Krit], "seventy to eighty" [Pears].
              A 1.45 km track holds about 45 hulls end to end, so count=70 needs lanes=2.
    length, height  default is a COMPRESSED hill for the camera. True scale: length=1450 (8 stadia [Krit]; Barbaro says
              3 miles), height=76 (250 ft [Pears]).
    lod0_near camera position: ships within 60 m of it get the close-up mesh.
    relief    height of the hills beside the track; below 1 they throw fewer stray shadows across the grass.
    cape      (y0, y1): the land falls into the sea between these y, so that both waters meet behind Galata.
    sails     'set' or 'furled' for every ship (or a function of x), None = by position on the hill.   tackle  False: no ropes and capstans.
    row_all   separate oars on far ships too, so that build_rowers.crew_ship can animate them.
    Returns a Haul: .place(ship_root, x, lane) moves a ship, its children follow."""
    hz = Haul(length, height, bend, lanes, 24.0)
    r = random.Random(seed)
    mid = (lanes - 1) / 2
    lane_ids = [l - mid for l in range(lanes)]
    # terrain, dense along the track
    def axis(a, b, fine, near, grow):
        out, p, st = [near], near, fine
        while p < b: p += st; st *= grow; out.append(min(p, b))
        neg, p, st = [], -near, fine
        while p > a: p -= st; st *= grow; neg.append(max(p, a))
        k = max(2, int(2 * near / fine))
        return sorted(set(neg)) + [lerp(-near, near, i / k) for i in range(k)] + out
    ys = axis(-520, 520, 1.3, 13.0 + mid * 24, 1.13)
    nx = int((length + 360) / 4.5)
    xs = [lerp(-180, length + 180, i / nx) for i in range(nx + 1)]
    def ground(x, y):
        c = hz.y(x)
        d = abs(y - c) - mid * hz.gap
        far = smooth((d - 5) / 70)
        base = hz.profile(x)
        n1 = noise.fractal(V((x * .006, y * .006, 1.7)), 1.0, 2.0, 5)
        n2 = noise.fractal(V((x * .05, y * .05, 4.1)), 1.0, 2.0, 4)
        land = smooth(min(x + 30, length + 30 - x) / 120)
        n1 *= relief
        z = base * (1 + far * .28 * n1) + far * land * 7.5 * n1 + min(1, max(0, d - 3.6) / 12) * (.55 * n2 + .12) * (.25 + .75 * land)
        if cape: z = lerp(z, -4.0, smooth((y - cape[0]) / (cape[1] - cape[0])))
        return z - .02
    hz.ground = ground
    G = [[V((x, y + hz.y(x), ground(x, y + hz.y(x)))) for y in ys] for x in xs]
    me = bpy.data.meshes.new("haul_ground")
    ny = len(ys)
    me.from_pydata([p for row in G for p in row], [], [(i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1) for i in range(nx) for j in range(ny - 1)])
    at = me.attributes.new("wear", "FLOAT", "POINT")
    at.data.foreach_set("value", [1 - smooth((abs(y) - mid * hz.gap - 3.6) / 11) for _ in xs for y in ys])
    me.materials.append(mat("haul_ground", _haul_ground))
    me.shade_smooth()
    hz.terrain = add(collection, "haul.ground", me)
    # trackway: short shared pieces that follow slope and bend
    PL = 6.02
    pieces = [proto(("track", k), lambda c, k=k: _track_piece(c, k, PL)) for k in range(4)]
    for l in lane_ids:
        x = -26.0
        while x < length + 24:
            a = hz.point(x, l); b = hz.point(x + PL, l); d = b - a
            cx = PL / d.length
            add(collection, "haul.track", pieces[r.randrange(4)], None, a, (0, -math.atan2(d.z, math.hypot(d.x, d.y)), math.atan2(d.y, d.x)))
            x += PL * PL / d.length * (d.x / PL)
    # ships
    per = math.ceil(count / lanes)
    sp = spacing or (length - 40) / max(1, per)
    x0 = first if first is not None else length - 25
    cr = proto(("cradle",), _cradle)
    ru = proto(("ropeu",), lambda c: _rope_unit(c, .036, .30))
    fr, dr = proto(("cap", "f"), lambda c: _capstan(c, "frame")), proto(("cap", "d"), lambda c: _capstan(c, "drum"))
    for i in range(count):
        l = lane_ids[i % lanes]
        x = x0 - (i // lanes) * sp - (i % lanes) * sp * .5
        near = lod0_near is not None and (V((lod0_near[0], lod0_near[1])) - V((x, hz.y(x, l)))).length < 60
        down = x > .64 * length
        # crews hoisted the sails for the climb and lowered them on the way down [Krit]
        sail = (sails(x) if callable(sails) else sails) or ("furled" if down or r.random() < .30 else "set")
        g = build_galley(collection, f"haul.ship{i:02d}", sail=sail, oars="bank:" + r.choice(("out", "raised", "out")) if not (near or row_all) else "out",
                         lod=0 if near else lod, striped=r.random() < .3)
        hz.place(g, x, l)
        c = add(collection, f"haul.ship{i:02d}.cradle", cr, g)
        hz.ships.append(g); hz.cradles.append(c)
        # cables always run uphill: ahead while climbing, astern as a brake on the descent
        bpy.context.view_layer.update()
        M4 = Matrix.Translation(g.location) @ g.rotation_euler.to_matrix().to_4x4()
        sgn = -1 if x > .60 * length else 1
        if not tackle: continue
        for s in (1, -1):
            a = M4 @ V((sgn * (CR_LEN / 2 + .15), s * 1.1, -(RIDE - .24) + .46))
            xx = x + sgn * 30
            end = V((xx, hz.y(xx, l) + s * 10.6, 0)); end.z = hz.profile(xx) + .72
            o = add(collection, f"haul.rope{i:02d}{'P' if s > 0 else 'S'}", ru); lay_rope(o, a, end); hz.ropes.append(o)
            if xx < length - 6:
                f = add(collection, f"haul.capstan{i:02d}{'P' if s > 0 else 'S'}", fr, None, (xx + sgn * .22, end.y, end.z - .72), (0, -math.atan2(hz.profile(xx + 1) - hz.profile(xx - 1), 2), 0))
                hz.capstans.append(add(collection, f.name + ".drum", dr, f, rot=(0, 0, r.uniform(0, 1.5))))
    # cleared scrub, spare logs
    bs = [proto(("bush", k), lambda c, k=k: _bush(c, k)) for k in range(4)]
    for _ in range(scrub):
        x = r.uniform(12, length - 8); d = 16 + mid * hz.gap + r.random() ** 1.6 * 190
        y = hz.y(x) + r.choice((1, -1)) * d
        k = r.uniform(.5, 1.7)
        if cape and y > cape[0] + 30: continue
        add(collection, "haul.bush", bs[r.randrange(4)], None, (x, y, ground(x, y) - .1), (0, 0, r.uniform(0, 6)), (k, k, k * r.uniform(.7, 1.2)))
    tr = [proto(("tree", k), lambda c, k=k: _tree(c, k)) for k in range(3)]
    for _ in range(trees):
        cx = r.uniform(25, length - 25); d = 42 + mid * hz.gap + r.random() ** 1.3 * 260; sd = r.choice((1, -1))
        kind = r.randrange(3)
        for _ in range(r.choice((1, 2, 3, 5))):
            x, y = cx + r.gauss(0, 7), hz.y(cx) + sd * d + r.gauss(0, 7)
            k = r.uniform(.7, 1.35)
            if cape and y > cape[0] + 30: continue
            add(collection, "haul.tree", tr[kind], None, (x, y, ground(x, y) - .1), (0, 0, r.uniform(0, 6)), (k, k, k * r.uniform(.85, 1.2)))
    tf = [proto(("turf", k), lambda c, k=k: _turf(c, k)) for k in range(3)]
    for _ in range(turf):
        x = r.uniform(6, length - 6); y = hz.y(x) + r.choice((1, -1)) * (5.5 + mid * hz.gap + r.random() ** 1.5 * 34)
        gx, gy = ground(x + 2, y) - ground(x - 2, y), ground(x, y + 2) - ground(x, y - 2)
        add(collection, "haul.turf", tf[r.randrange(3)], None, (x, y, ground(x, y)), (lambda k: (k * math.atan2(gy, 4), -k * math.atan2(gx, 4), 0 if k > 0 else PI))(r.choice((1, -1))))
    lp = proto(("logpile",), _logpile)
    for k in range(int(length / 45)):
        x = 20 + k * 45 + r.uniform(-8, 8); y = hz.y(x) + (13.5 + mid * hz.gap) * (1 if k % 2 else -1)
        add(collection, "haul.logpile", lp, None, (x, y, ground(x, y) - .04), (0, -math.atan2(hz.profile(x + 1) - hz.profile(x - 1), 2), r.uniform(-.25, .25)))
    if water:
        hz.sea = build_sea(collection, "haul.sea", center=(length + 60, 0), size=2600, chop=.22, fine=1.6, foam=.15)
    if far_shore:       # the city side of the Horn as a hazed ridge; replace with the wall model where it is ready
        M = kit.Mesh()
        N, K = 60, 8
        q = [[V((length + 560 + 90 * k + 40 * noise.noise(V((j * .2, 3, 0))), lerp(-1300, 1300, j / N),
                 -2 + smooth(k / 5) * (42 + 34 * noise.noise(V((j * .11, 0, 7)))) + (4 * noise.noise(V((j * .6, k * .8, 2))) if k else 0))) for j in range(N + 1)] for k in range(K + 1)]
        for k in range(K):
            for j in range(N): M.face([q[k][j], q[k + 1][j], q[k + 1][j + 1], q[k][j + 1]], 0)
        hz.far = M.obj("haul.far_shore", [mat("far_ground", lambda k: kit.mat_ground(k, amount=.55))], collection, smooth_angle=60)
    return hz


# ------------------------------------------------------------------ the Golden Horn boom
def _link_path(n):
    """Centreline of one pinched link, long axis X."""
    out = []
    L, W, w = LINK_L / 2 - LINK_BAR / 2, LINK_W / 2 - LINK_BAR / 2, LINK_WAIST / 2 - LINK_BAR / 2
    for i in range(n):
        a = 2 * PI * i / n
        c, s = math.cos(a), math.sin(a)
        x = L * math.copysign(abs(c) ** .72, c)
        y = lerp(w, W, smooth(abs(x) / (L * .72))) * math.copysign(abs(s) ** .62, s)
        out.append((x, y))
    return out


def _chain_span(coll, span, sag, lod):
    """Links from (0,0,0) to (span,0,0) hanging in a parabola; alternate links turned a quarter."""
    M = kit.Mesh()
    pitch = LINK_L - 2 * LINK_BAR - .006
    f = lambda x: -4 * sag * (x / span) * (1 - x / span)
    pts, x = [], 0.0
    while x < span + pitch:
        pts.append(V((x, 0, f(min(x, span)))))
        sl = 4 * sag / span * (2 * x / span - 1)
        x += pitch / math.sqrt(1 + sl * sl)
    k = span / pts[-1].x
    n, m = (22, 7) if lod == 0 else (8, 3)
    lp = _link_path(n)
    prof = circ(LINK_BAR / 2, m)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = V((a.x * k, 0, a.z)), V((b.x * k, 0, b.z))
        c, t = (a + b) / 2, (b - a).normalized()
        nrm = V((-t.z, 0, t.x))
        side = V((0, 1, 0)).lerp(nrm, 1.0 if i % 2 else 0.0)
        ang = .22 * math.sin(i * 2.3)
        side = Matrix.Rotation(ang, 3, t) @ side
        nn = t.cross(side)
        ring = []
        P = [c + t * x + side * y for x, y in lp]
        for j in range(n):
            tt = (P[(j + 1) % n] - P[j - 1]).normalized()
            q = nn.cross(tt)
            ring.append([P[j] + q * u + nn * w for u, w in prof])
        for j in range(n):
            j2 = (j + 1) % n
            for h in range(m):
                h2 = (h + 1) % m
                M.face([ring[j][h], ring[j][h2], ring[j2][h2], ring[j2][h]], 0, [(j * .05, h * .02), (j * .05, h2 * .02), (j2 * .05, h2 * .02), (j2 * .05, h * .02)])
    return M.obj("chain_span_L%d" % lod, mats("iron"), coll, smooth_angle=60)


def _float(coll, seed):
    """One great round timber: the boom was "great round timbers joined with heavy iron and chains" [Barbaro, 2 April,
    Cornet ed.]. 5.2 m x 1.0 m is assumed. Origin on the waterline; the log lies along X, the chain runs over its back."""
    M = kit.Mesh()
    r = random.Random(seed)
    LOG, IRON, ROPE, TIM = range(4)
    zc, R0, ln, k = .10, .50, 2.6, 16
    ph = [r.uniform(0, 6) for _ in range(4)]
    n = 26
    def rad(a, x):          # knots, flats and taper so the timber is not a cylinder
        return R0 * (1 + .030 * math.sin(3 * a + ph[0]) + .020 * math.sin(5 * a + ph[1] + x) + .035 * math.sin(x * 1.3 + ph[2]) - .012 * x + .018 * noise.noise(V((x * 1.6, math.cos(a) * 2, math.sin(a) * 2 + seed * 5))))
    xs = [-ln, -ln + .02] + [lerp(-ln + .09, ln - .09, i / k) for i in range(k + 1)] + [ln - .02, ln]
    sh = [.80, .90] + [1.0] * (k + 1) + [.90, .80]
    ring = [[V((x, q * rad(2 * PI * j / n, x) * math.cos(2 * PI * j / n), zc + q * rad(2 * PI * j / n, x) * math.sin(2 * PI * j / n))) for j in range(n)] for x, q in zip(xs, sh)]
    for i in range(len(xs) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            M.face([ring[i][j], ring[i][j2], ring[i + 1][j2], ring[i + 1][j]], LOG, [(xs[i], j * .12), (xs[i], (j + 1) * .12), (xs[i + 1], (j + 1) * .12), (xs[i + 1], j * .12)])
    for e in (0, -1):
        c = V((xs[e] + (.02 if e == 0 else -.02), 0, zc))        # slightly dished sawn ends
        for j in range(n):
            f = [c, ring[e][(j + 1) % n], ring[e][j]]
            if e: f.reverse()
            M.face(f, TIM, [(p.y, p.z) for p in f])
    band = [2 * PI * j / 28 for j in range(29)]
    for x in (-2.32, -1.15, 1.15, 2.32):            # shrunk-on iron hoops, spiked
        sweep(M, [(x, (rad(a, x) + .016) * math.cos(a), zc + (rad(a, x) + .016) * math.sin(a)) for a in band], rect(.034, .13, .2), IRON, up=(1, 0, 0), cap=False)
        for a in (.5, 1.1, 2.04, 2.64, 3.9, 5.5):
            blob(M, (x, (rad(a, x) + .035) * math.cos(a), zc + (rad(a, x) + .035) * math.sin(a)), .030, 6, 4, IRON)
    top = zc + R0
    for x in (-1.9, -.65, .65, 1.9):                # staples holding the chain down
        sweep(M, [(x, .15, top - .08), (x, .15, top + .10), (x, .08, top + .16), (x, -.08, top + .16), (x, -.15, top + .10), (x, -.15, top - .08)], circ(.028, 6), IRON, up=(1, 0, 0))
    return M.obj("chain_float_%d" % seed, mats("float", "iron", "rope", "rawlog"), coll, smooth_angle=40)


FLOAT_L = 2.62           # chain sits on the float from -FLOAT_L to +FLOAT_L
CHAIN_Z = .665            # height of the chain where it crosses a float


def _shore_tower(coll):
    """Shore tower for the end of the boom: tower of Eugenius on the city side, castle of Galata on the other [Pears].
    Size and form assumed; nothing of either tower's 1453 elevation is modelled from evidence. Chain leaves at (0,0,3.0) along +X;
    the tower stands behind, base at Z=0 (waterline) on a masonry quay."""
    M = kit.Mesh()
    ST, TIM, IRON, DARK, PLAIN = range(5)
    # quay with a battered face
    M.prism([(-14, -13), (-2.2, -13), (-2.2, 13), (-14, 13)], -2.5, 1.5, PLAIN, scale_top=.97)
    # tower body x -12..-3, y -4.5..4.5, with a chain port in the front wall
    zt = 15.5
    x1, x0, w = -3.0, -12.0, 4.5
    M.box(x0, x1 - 1.3, -w, w, 1.4, zt, ST)
    pw, z0, z1 = .75, 2.2, 3.9
    def wall(y0, y1, za, zb): M.box(x1 - 1.3, x1, y0, y1, za, zb, ST)
    wall(-w, -pw, 1.4, zt); wall(pw, w, 1.4, zt); wall(-pw, pw, 1.4, z0)
    # arched head of the port
    N = 8
    arc = [(pw * math.cos(PI * i / N), z1 + pw * math.sin(PI * i / N)) for i in range(N + 1)]
    for (ya, za), (yb, zb) in zip(arc, arc[1:]):
        M.face([(x1, yb, zb), (x1, ya, za), (x1, ya, zt), (x1, yb, zt)], ST, [(yb, zb), (ya, za), (ya, zt), (yb, zt)])
        M.face([(x1, ya, za), (x1, yb, zb), (x1 - 1.3, yb, zb), (x1 - 1.3, ya, za)], PLAIN, [(0, ya), (0, yb), (1.3, yb), (1.3, ya)])
        # voussoirs stand a little proud
        o = 1.42
        f = [(x1 + .06, ya, za), (x1 + .06, ya * o, z1 + (za - z1) * o), (x1 + .06, yb * o, z1 + (zb - z1) * o), (x1 + .06, yb, zb)]
        M.face(f, PLAIN, [(p[1], p[2]) for p in f])
    M.box(x1 - 1.28, x1 - 1.22, -pw, pw, z0, z1 + pw, DARK)
    # string course, corbel table, battlements
    for za, d, h in ((8.0, .14, .25), (zt - .55, .38, .55)):
        M.box(x0 - d, x1 + d, -w - d, w + d, za, za + h, PLAIN, bottom=True)
    for i in range(12):
        y = lerp(-w, w, i / 11)
        M.box(x1, x1 + .36, y - .16, y + .16, zt - 1.05, zt - .5, PLAIN, bottom=True)
        x = lerp(x0, x1, i / 11)
        for s in (1, -1): M.box(x - .16, x + .16, *sorted((s * w, s * (w + .36))), zt - 1.05, zt - .5, PLAIN, bottom=True)
    e = .38
    for a, b, c, d in ((x0 - e, x1 + e, -w - e, -w + .25), (x0 - e, x1 + e, w - .25, w + e), (x1 - .25, x1 + e, -w, w), (x0 - e, x0 + .25, -w, w)):
        M.box(a, b, c, d, zt, zt + .95, ST)
    for i in range(5):
        y = lerp(-w - e + .5, w + e - .5, i / 4); x = lerp(x0 - e + .5, x1 + e - .5, i / 4)
        for xx in (x1 - .25, x0 - e): M.box(xx, xx + .63, y - .5, y + .5, zt + .95, zt + 2.0, ST)
        for yy in (-w - e, w - .25): M.box(x - .5, x + .5, yy, yy + .63, zt + .95, zt + 2.0, ST)
    for y in (-2.4, 2.4):
        for z in (6.2, 11.2): M.box(x1 - .02, x1 + .02, y - .09, y + .09, z, z + 1.25, DARK)
    # roller at the port, mooring rings, fender piles
    M.lathe([(.05, -1.0), (.05, -.72), (.17, -.70), (.17, .70), (.05, .72), (.05, 1.0)], 12, "Y", (x1 + .28, 0, z0 + .22), IRON)
    for s in (1, -1): beam(M, (x1 + .28, s * .95, 1.4), (x1 + .28, s * .95, z0 + .5), .28, .34, TIM, up=(1, 0, 0))
    for y in (-11, -8.5, -6, 6, 8.5, 11):
        pole(M, (-1.75, y, -2.5), (-1.85, y, 2.3), .19, .16, 9, TIM)
    r = random.Random(5)
    for _ in range(60):                  # rubble apron at the foot
        y = r.uniform(-14, 14)
        if abs(y) < 1.4: continue
        s = r.uniform(.4, 1.25); c = V((-1.9 + r.uniform(-.2, 1.7), y, r.uniform(-.35, .10)))
        n = 6
        ring = [[c + V((s * rr * math.cos(2 * PI * i / n + h) * r.uniform(.8, 1.15), s * rr * math.sin(2 * PI * i / n + h) * r.uniform(.8, 1.15), s * h * r.uniform(.8, 1.25))) for i in range(n)] for h, rr in ((-.5, .8), (.1, 1.0), (.55, .55))]
        for a, b in zip(ring, ring[1:]):
            for i in range(n): M.face([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]], 5)
        M.face(ring[-1], 5)
    return M.obj("chain_tower", [mat("boom_masonry", kit.mat_masonry), M_("dark"), M_("iron"), mat("boom_void", lambda k: kit.mat_plain(k, (.012, .010, .009), 1)),
                                 mat("boom_stone", lambda k: kit.mat_masonry(k, (.44, .39, .31), band_every=0, course=.42, block=.85)),
                                 mat("rubble", lambda k: kit.mat_plain(k, (.27, .235, .18), .9, .45, 1.6, bump=.8))], coll)


def build_chain(collection, length=230.0, spacing=7.3, sag=.50, bow=.045, towers=(True, True), near=45.0, origin=(0, 0, 0), heading=0.0):
    """The boom, from the port of one shore tower (local x=0) to the other (x=length), waterline Z=0.
    The real mouth was roughly 700-750 m wide (assumed from modern maps); the default is a short stretch for close shots.
    spacing/sag assumed. Links within `near` metres of x=0 are the close-up mesh.
    Floats chain.float## have their origin on the waterline: bob them on Z / rotation X-Y. Spans are separate objects."""
    root = root_empty(collection, "chain", origin, heading, 3)
    out = {"root": root, "floats": [], "spans": [], "towers": []}
    lead = 9.0
    n = max(1, round((length - 2 * lead) / spacing))
    sp = (length - 2 * lead) / n
    yy = lambda x: -4 * bow * length * (x / length) * (1 - x / length)        # bellied by the current
    fl = [proto(("float", k), lambda c, k=k: _float(c, k)) for k in range(3)]
    gap = sp - 2 * FLOAT_L
    S = {l: proto(("span", round(gap, 3), sag, l), lambda c, l=l: _chain_span(c, gap, sag, l)) for l in (0, 1)}
    D = {l: proto(("over", l), lambda c, l=l: _chain_span(c, 2 * FLOAT_L, .0, l)) for l in (0, 1)}
    r = random.Random(1)
    pos = [V((lead + sp * i, yy(lead + sp * i), 0)) for i in range(n + 1)]
    ends = []
    for i, p in enumerate(pos):
        a = math.atan2(yy(p.x + 1) - yy(p.x - 1), 2)
        o = add(collection, f"chain.float{i:02d}", fl[i % 3], root, p, (r.uniform(-.03, .03), r.uniform(-.02, .02), a))
        l = 0 if p.x < near else 1
        add(collection, f"chain.float{i:02d}.links", D[l], o, (-FLOAT_L, 0, CHAIN_Z))
        out["floats"].append(o)
        d = V((math.cos(a), math.sin(a), 0)) * FLOAT_L
        ends.append((p - d + V((0, 0, CHAIN_Z)), p + d + V((0, 0, CHAIN_Z)), l))
    for i in range(n):
        a, b = ends[i][1], ends[i + 1][0]
        d = b - a
        out["spans"].append(add(collection, f"chain.span{i:02d}", S[ends[i][2]], root, a, (0, 0, math.atan2(d.y, d.x)), (d.length / gap, 1, 1)))
    for k, on in enumerate(towers):
        e = ends[0][0] if k == 0 else ends[-1][1]
        t = V((0, 0, 0)) if k == 0 else V((length, 0, 0))
        top = t + V((-2.55 if k == 0 else 2.55, 0, 2.62))
        d = e - top
        me = proto(("lead", k), lambda c: _chain_span(c, round(d.length, 2), .75, 0 if k == 0 else 1))
        o = add(collection, f"chain.lead{k}", me, root, top, (0, -math.atan2(d.z, math.hypot(d.x, d.y)), math.atan2(d.y, d.x)))
        out["spans"].append(o)
        if on:
            out["towers"].append(add(collection, f"chain.tower{k}", proto(("tower",), _shore_tower), root, t, (0, 0, 0 if k == 0 else PI)))
    return out


# ------------------------------------------------------------------ the sea
def _wave_nodes(n, chop):
    """Height in metres from world position and time. Used by the sea and by wakes, so both move together."""
    pos = n("ShaderNodeNewGeometry").outputs["Position"]
    t = n("ShaderNodeValue")
    d = t.outputs[0].driver_add("default_value").driver
    d.expression = "frame/30"                     # simple expression: no auto-run permission needed
    T = t.outputs[0]
    def layer(rot, sx, sy, speed, evolve, detail, rough):
        mp = n("ShaderNodeMapping", Vector=pos, Rotation=(0, 0, rot), Scale=(sx, sy, 0))
        sh = n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", T, speed))
        v = n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=mp.outputs[0], i1=sh.outputs[0]).outputs[0]
        return n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=v, W=n.math("MULTIPLY", T, evolve), Scale=1.0, Detail=detail, Roughness=rough).outputs[0]
    swell = layer(.45, .060, .022, .10, .06, 1.0, .5)
    a = layer(.62, .25, .11, .22, .16, 2.0, .55)
    b = layer(.15, .85, .40, .45, .35, 3.0, .6)
    ridge = lambda x: n.math("SUBTRACT", 1.0, n.math("ABSOLUTE", n.math("SUBTRACT", n.math("MULTIPLY", x, 2.0), 1.0)))
    ra, rb = ridge(a), ridge(b)                       # sharp crests, round troughs
    h = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", swell, .5), 1.5 * chop),
               n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", ra, .78), 1.25 * chop), n.math("MULTIPLY", n.math("SUBTRACT", rb, .78), .42 * chop)))
    return h, ra, rb, T, pos


def _sea_mat(name, chop, foam, deep, shallow):
    m, n = kit._start(name)
    h, ra, rb, T, pos = _wave_nodes(n, chop)
    mp = n("ShaderNodeMapping", Vector=pos, Rotation=(0, 0, .3), Scale=(2.6, 1.5, 0))
    v = n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=mp.outputs[0], i1=n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", T, .9)).outputs[0]).outputs[0]
    rip = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=v, W=n.math("MULTIPLY", T, .7), Scale=1.0, Detail=4.0, Roughness=.62).outputs[0]
    dist = n("ShaderNodeCameraData").outputs["View Distance"]
    # ripples fade with distance: they turn into roughness instead of sparkle that would flicker
    fade = n("ShaderNodeMapRange", i0=dist, i1=25.0, i2=420.0, i3=1.0, i4=.12).outputs[0]
    hh = n.math("ADD", n.math("MULTIPLY", h, 1.0), n.math("MULTIPLY", rip, .16 * (.5 + chop)))
    bump = n("ShaderNodeBump", Strength=n.math("MULTIPLY", fade, .85), Distance=1.0, Height=hh).outputs[0]
    crest = n.ramp(h, -.15 * chop, .62 * chop)
    col = n.mix(crest, kit._rgba(deep), kit._rgba(shallow))
    fn = n("ShaderNodeTexNoise", Vector=pos, Scale=1.9, Detail=6.0, Roughness=.72).outputs[0]
    lim = .60 - .28 * foam
    fm = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("DIVIDE", h, max(.05, chop)), n.math("MULTIPLY", n.math("SUBTRACT", fn, .5), .9)), lim, lim + .22),
                n.ramp(fn, .47, .60), True)
    fm = n.math("MULTIPLY", fm, 1.0 if foam > 0 else 0.0)      # same node graph for every sea: one shader compile
    col = n.mix(fm, col, (.62, .64, .62, 1))
    ro = n("ShaderNodeMapRange", i0=dist, i1=20.0, i2=700.0, i3=.10, i4=.34).outputs[0]
    ro = n.math("ADD", ro, n.math("MULTIPLY", fm, .6), True)
    b = n("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=ro, IOR=1.333, Normal=bump)
    dsp = n("ShaderNodeDisplacement", Height=h, Midlevel=0.0, Scale=1.0)
    n("ShaderNodeOutputMaterial", Surface=_surface(m, n, b.outputs[0]), Displacement=dsp.outputs[0])
    m.displacement_method = "DISPLACEMENT"        # vertices move on the GPU: no mesh update per frame
    return m


def build_sea(collection, name="sea", center=(0, 0), size=3000.0, chop=.5, foam=.5, fine=.9, inner=70.0,
              deep=(.006, .030, .040), shallow=(.030, .115, .115)):
    """Sea surface, waterline Z=0. Fine cells in `inner` metres round `center`, growing outwards. chop = rough wave height
    in metres (0.15 Golden Horn, 0.5 Bosphorus with a breeze). Animates with the frame number."""
    half = [0.0]; st = fine
    while half[-1] < size / 2:
        half.append(half[-1] + st)
        if half[-1] > inner: st *= 1.09
    ax = [-x for x in reversed(half[1:])] + half
    k = len(ax)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x + center[0], y + center[1], 0) for x in ax for y in ax], [], [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(k - 1) for j in range(k - 1)])
    me.shade_smooth()
    me.materials.append(_sea_mat("sea_" + name, chop, foam, deep, shallow))
    return add(collection, name, me)


def water_reflections(on=True):
    """Screen-space reflections: ships mirror in the water. Costs a little render time; kit.render leaves the setting alone."""
    e = bpy.context.scene.eevee
    e.use_raytracing = on
    if on:
        e.ray_tracing_method = "SCREEN"
        e.ray_tracing_options.resolution_scale = "2"
        e.ray_tracing_options.trace_max_roughness = .4
        e.use_fast_gi = False


def build_wake(collection, root, chop=.5, L=30.0, half=2.4, strength=1.0, speed=1.0):
    """Foam skirt and wake for a ship at sea: rides the same waves as the sea. Parent-free; follows the root on X/Y only."""
    def mk(name):
        m, n = kit._start(name)
        h, *_ = _wave_nodes(n, chop)
        uv = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeUVMap").outputs[0])
        pos = n("ShaderNodeTexCoord").outputs["Object"]
        a = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=pos, Scale=(.55, 1.3, 1)).outputs[0], Scale=1.5, Detail=7.0, Roughness=.72).outputs[0]
        al = n.math("MULTIPLY", n("ShaderNodeMapRange", i0=n.math("ADD", a, n.math("MULTIPLY", uv.outputs[0], .55)), i1=.62, i2=.86).outputs[0], n.math("MULTIPLY", uv.outputs[0], 1.25 * strength), True)
        b = n("ShaderNodeBsdfDiffuse", Color=(.60, .64, .63, 1))
        mx = n("ShaderNodeMixShader", i0=n.math("MINIMUM", al, .9), i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=_surface(m, n, b.outputs[0]))
        n("ShaderNodeOutputMaterial", Surface=mx.outputs[0], Displacement=n("ShaderNodeDisplacement", Height=n.math("ADD", h, .05), Midlevel=0.0, Scale=1.0).outputs[0])
        m.displacement_method = "DISPLACEMENT"
        m.surface_render_method = "DITHERED"
        return m
    ma = mat(f"wake_{chop}_{strength}", mk)
    def geo(c):
        M = kit.Mesh()
        nx = 44
        # rows: foam value 1 at the hull side, 0 outside; the trail opens astern
        def row(x):
            u = max(-1, min(1, 2 * x / L))
            hull = half * max(0, 1 - abs(u) ** 2.6)
            if x < -L / 2:
                k = (-L / 2 - x) / (L * .9)
                return [(0, .85 * (1 - k)), (half * (.35 + .6 * k), .9 * (1 - k)), (half * (.8 + 1.0 * k), .55 * (1 - k)), (half * (1.4 + 1.3 * k), 0)]
            return [(max(0, hull - .5), 1), (hull + .15, .95), (hull + .75, .45), (hull + 1.7 + max(0, -u) * .6, 0)]
        xs = [lerp(L / 2 + 1.0, -L * 1.4, i / nx) for i in range(nx + 1)]
        for a, b in zip(xs, xs[1:]):
            ra, rb = row(a), row(b)
            for s in (1, -1):
                for j in range(3):
                    for q in range(3):
                        g = lambda R, x, k: (V((x, s * lerp(R[j][0], R[j + 1][0], k), 0)), lerp(R[j][1], R[j + 1][1], k))
                        P = [g(ra, a, q / 3), g(ra, a, (q + 1) / 3), g(rb, b, (q + 1) / 3), g(rb, b, q / 3)]
                        if s < 0: P.reverse()
                        M.face([p for p, _ in P], 0, [(f, 0) for _, f in P])
        return M.obj("ship_wake", [ma], c, smooth_angle=80)
    o = add(collection, root.name + ".wake", proto(("wake", chop, L, half, strength), geo))
    for i in (0, 1):
        c = o.constraints.new("COPY_LOCATION") if i == 0 else o.constraints.new("COPY_ROTATION")
        c.target = root
        if i == 0: c.use_z = False
        else: c.use_x = c.use_y = False
    return o


# ------------------------------------------------------------------ contract entry point
def build(collection, **opts):
    return build_galley(collection, **opts)


# ------------------------------------------------------------------ previews
def _scene():
    kit.reset(); _CACHE.clear()
    return kit.collection("ships")


def _ship_tris(root):
    n = 0
    for o in [root, *root.children_recursive]:
        if o.type == "MESH": n += sum(p.loop_total - 2 for p in o.data.polygons)
    return n


def pv_galley():
    c = _scene()
    kit.lighting(sun_az=300)
    build_sea(c, chop=.35, foam=.3)
    g = build_galley(c, oars="catch", yard_swing=math.radians(-14))
    float_at(g, 0, 0, 0, DRAFT_GALLEY, 0.0, 0.0)
    build_wake(c, g, .35, 25, 1.75)
    print("TRIS galley L0", _ship_tris(g))
    kit.camera((29, -25, 8.5), (0.5, 0, 7.6), 34)
    water_reflections()
    kit.render("ships_galley", exposure=.3)


def pv_low():
    c = _scene()
    kit.lighting(sun_az=318, sun_elev=18)
    h = build_haul(c, count=3, lod0_near=(150, -8), first=196, spacing=48, water=False, far_shore=False, turf=1800)
    kit.camera((160.5, h.y(160) - 7.2, h.profile(160.5) + .75), (150.5, h.y(150) + .2, h.profile(150) + 2.0), 26)
    kit.render("ships_hull_low", exposure=.45)
    kit.camera((168.5, h.y(168) - 3.6, h.profile(168.5) + .55), (154, h.y(154) + .1, h.profile(154) + 2.2), 27)
    kit.render("ships_hull_bow", exposure=.45)


def _haul_cam(h):
    kit.camera((52, -66, h.profile(52) + 21), (232, 6, h.profile(232) + 1), 42)


def pv_haul():
    c = _scene()
    kit.lighting(sun_az=290)
    h = build_haul(c, count=16, lod0_near=(110, -20), first=618, spacing=39)
    _haul_cam(h)
    kit.render("ships_haul", exposure=.45)
    kit.camera((235, -285, 150), (345, 5, 22), 25)
    kit.render("ships_haul_wide", exposure=.45)


def pv_crest():
    c = _scene()
    kit.lighting(sun_az=250)
    h = build_haul(c, count=14, lod0_near=(330, -10), first=600)
    kit.camera((352, h.y(352) - 24, h.profile(352) + 9), (520, 6, 14), 32)
    kit.render("ships_haul_horn", exposure=.45)


def pv_deck():
    """Opening shot: tight on oars pulling through the air as the ship climbs."""
    c = _scene()
    kit.lighting(sun_az=300)
    h = build_haul(c, count=5, lod0_near=(215, -10), first=290, spacing=38)
    g = h.ships[2]
    build = [o for o in g.children if "oar_" in o.name]
    animate_rowing(g); bpy.context.scene.frame_set(20)
    print("oars", len(build), "seats", len(crew_seats()))
    p = g.location
    kit.camera(p + V((9.5, -8.6, 6.2)), p + V((-3.0, 1.0, 2.4)), 28)
    kit.render("ships_haul_oars", exposure=.45)


def pv_launch():
    c = _scene()
    kit.lighting(sun_az=285)
    h = build_haul(c, count=4, lod0_near=(640, -10), first=652, spacing=50)
    build_wake(c, h.ships[0], .22, 25, 1.75)
    build_chain(c, length=540, origin=(672, 330, 0), heading=.03, near=0, bow=-.05)
    for i in range(8):
        float_at(build_roundship(c, f"guard{i}", sail="furled", lod=1, livery=("red", "ochre", "dark")[i % 3]), 760 + 52 * i, 372, -PI / 2, DRAFT_ROUND, 0, 0)
    kit.camera((622, h.y(622) - 25, 8.5), (668, 22, 5.0), 26)
    water_reflections()
    kit.render("ships_launch", exposure=.45)


def pv_sea():
    c = _scene()
    kit.lighting(sun_az=235, sun_elev=15)
    build_sea(c, chop=.5, foam=.55)
    r = build_roundship(c, sail="slack", livery="red")
    hd = math.radians(-30)
    float_at(r, 0, 0, hd, DRAFT_ROUND, 0, 0)
    build_wake(c, r, .5, 31, 4.6, .8)
    print("TRIS roundship L0", _ship_tris(r))
    # positions in the big ship's own axes: bows run against her sides and poop [Pears]
    ring = [(-11, -21.5, 84, 0), (7.5, -22, 97, 0), (-37, -5, 9, 0), (-3, 21.5, -90, 0), (38, 10, -160, 0), (-25, 27, -62, 1), (16, 30, -108, 1), (48, -36, 150, 1),
            (-22, -46, 72, 1), (-62, 14, -8, 1), (62, -14, 172, 1), (-48, -34, 38, 1), (44, 40, -138, 1), (-6, 58, -95, 1)]
    ring = [(x * math.cos(hd) - y * math.sin(hd), x * math.sin(hd) + y * math.cos(hd), a + math.degrees(hd), l) for x, y, a, l in ring]
    for i, (x, y, a, l) in enumerate(ring):
        g = build_galley(c, f"galley{i:02d}", sail="furled", lod=l, oars=("trailed", "drive", "catch")[i % 3] if l == 0 else "bank:" + ("drive", "catch")[i % 2])
        float_at(g, x, y, math.radians(a), DRAFT_GALLEY, 0, 0, i)
        build_wake(c, g, .5, 25, 1.75, .8)
    for nm, lv, fg, x, y, a in (("imperial", "empire", "empire", -52, 62, 38), ("genoa2", "ochre", "genoa", 48, 74, 12), ("genoa3", "dark", "genoa", -8, 118, 28)):
        q = build_roundship(c, nm, sail="slack", flag=fg, lod=1, livery=lv)
        float_at(q, x, y, math.radians(a), DRAFT_ROUND, 0, 0)
    kit.camera((33, -56, 12), (3, 2, 9.5), 30)
    water_reflections()
    kit.render("ships_seafight", exposure=.3)


def pv_chain():
    c = _scene()
    kit.lighting(sun_az=320)
    build_sea(c, chop=.16, foam=0, fine=.45, inner=35, center=(20, -4))
    build_chain(c)
    for i in range(10):         # "ten large ships" behind the boom, bows towards it [Barbaro, Pears]
        lv = ("red", "ochre", "dark", "empire", "ochre", "dark", "red", "dark", "ochre", "red")[i]
        r = build_roundship(c, f"guard{i}", sail="furled", lod=1, livery=lv, flag="empire" if lv == "empire" else "genoa")
        float_at(r, 38 + 18.5 * i, 24 + (i % 3) * 2, math.radians(-90 + 5 * math.sin(i * 2)), DRAFT_ROUND, 0, 0)
    water_reflections()
    kit.camera((1.5, -11.5, 3.4), (30, 3, 3.6), 28)
    kit.render("ships_chain")
    kit.camera((15.8, -4.0, 1.5), (12.4, -.5, .45), 35)
    kit.render("ships_chain_close")
    kit.camera((31, -21, 7), (2, 0, 6.0), 30)
    kit.render("ships_chain_tower")


def pv_time():
    c = _scene()
    kit.lighting(sun_az=305)
    h = build_haul(c, count=16, lod0_near=(110, -20), first=618, spacing=39)
    _haul_cam(h)
    kit.render("ships_haul_1080", 1920, 1080, exposure=.45)       # first frame compiles shaders
    for f in (20, 21, 22):                          # steady state, ground and ships moving
        bpy.context.scene.frame_set(f)
        for i, g in enumerate(h.ships): h.place(g, 618 - 39 * i + .02 * f)
        kit.render("ships_haul_1080", 1920, 1080, exposure=.45)
    h.sea.hide_render = True
    kit.render("ships_haul_1080", 1920, 1080, exposure=.45); print("^ without sea")
    h.sea.hide_render = False
    for o in bpy.context.scene.objects:
        if o.name.startswith(("haul.turf", "haul.bush", "haul.tree")): o.hide_render = True
    kit.render("ships_haul_1080", 1920, 1080, exposure=.45); print("^ without scatter")
    for o in bpy.context.scene.objects: o.hide_render = False
    kit.render("ships_haul_1080", 1920, 1080, exposure=.45)


def pv_save():
    """models/ships.blend: one asset per collection, side by side."""
    c = _scene()
    kit.lighting()
    g = build_galley(kit.collection("GALLEY", c), "galley", (0, 0, 0)); animate_rowing(g)
    build_galley(kit.collection("GALLEY_FURLED", c), "galley_furled", (0, 30, 0), sail="furled", oars="raised")
    build_galley(kit.collection("GALLEY_CROWD", c), "galley_crowd", (0, 60, 0), oars="bank:out", lod=1)
    build_roundship(kit.collection("ROUNDSHIP", c), "roundship", (60, 0, 0))
    build_roundship(kit.collection("ROUNDSHIP_IMPERIAL", c), "imperial", (60, 40, 0), sail="slack", flag="empire")
    k = kit.collection("HAUL_PARTS", c)
    add(k, "cradle", proto(("cradle",), _cradle), None, (0, 90, 0)); add(k, "track", proto(("track", 0), lambda q: _track_piece(q, 0, 6.02)), None, (12, 90, 0))
    f = add(k, "capstan", proto(("cap", "f"), lambda q: _capstan(q, "frame")), None, (24, 90, 0)); add(k, "capstan.drum", proto(("cap", "d"), lambda q: _capstan(q, "drum")), f)
    build_chain(kit.collection("CHAIN", c), length=80, origin=(0, 130, 0))
    build_sea(kit.collection("SEA", c), center=(0, -200), size=200, inner=60)
    for o in bpy.context.scene.objects:
        if o.parent is None and o.type == "EMPTY": print("ASSET", o.name, "tris", _ship_tris(o))
    kit.save("ships")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    T = {"galley": pv_galley, "low": pv_low, "haul": pv_haul, "crest": pv_crest, "oars": pv_deck, "launch": pv_launch, "sea": pv_sea, "chain": pv_chain, "time": pv_time, "save": pv_save}
    for a in args or T:
        T[a]()
