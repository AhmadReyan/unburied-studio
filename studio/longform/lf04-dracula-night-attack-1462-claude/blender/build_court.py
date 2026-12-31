"""LF04 court sets: the quiet pictures between the battles. 1 unit = 1 m, Z up. Owner: court agent.

    from shotlib import *
    import build_court as B
    st = B.hall(c, light="candles")            # builds ONE set round the origin; one set per scene
    ...add figures...; B.air()                 # LAST: puts the light shafts and glows into every material, figures too
    cam_move([...], lens=32); return st["exp"]

Every set returns a dict: exp (view exposure), cam = (location, target, lens) of the still, and named places as (x, y, z).
SETS (inside size; what is where)
  gate(c, open=1.)          Tall Ottoman gate, sun behind it. Gatehouse x -9..9, y 0..6, 14 m + roof; arch 5 m wide, 9 m high. Outside = -Y (sun), court = +Y.
                            swing(st, [(frame, open 0..1), ...]) turns both leaves AND narrows the light shaft. Places: boys, court, outside.
  corridor(c)               Palace corridor 3.6 m wide, y 0..14, carved screen fills the end arch at y 14, lamp behind it. Places: boy, screen, behind.
  hall(c, light="candles")  Vlad's hall, x -4.5..4.5, y 0..22, eaves 5.0, ridge 8.6. Table x -.6..+.6, y 4.5..15.5, top z .745. Lords' chairs st["chairs"] =
                            [(x, y, z, heading)] x 12, seat z .465. Prince's chair st["prince"] = (0, 19.95, .36) on a dais (y > 18.4), faces -Y, seat z .36 + .47.
                            Bare plaster behind it at y 21.9 for the two shadows. Windows in the -X wall at st["windows"]. Envoy stands at st["envoy"].
                            light = "candles" (night, candle key), "shaft" (one hard cold beam on the table at y 8-10, all else dark), "day" (cold shafts from the -X windows), "dawn" (low gold shafts).
                            For the view from behind the chair hide st["end_wall"] (hide_render = True) and stand the camera at y 24.
  window(c)                 Palace room x -3.2..3.2, y -7..0, arched window 2.2 m wide at y 0, garden beyond (+Y). Place: radu.
  river(c)                  Frozen Danube, dusk, sun low beyond the far bank (+Y). Ice at z 0. Places: vlad (-X party), hamza (+X party), relics.
  relics(c, loc)            Hamza's empty saddle and red robe-cloth, for the ice.
  giurgiu(c, open=1., fire=1.)  Small stone fortress gate from INSIDE (camera at +Y), snow, fire glow from the right. Round arch 3.6 wide, 4.2 high. swing() works too.
                            Places: gate, inside, outside.
  snow_road(c, mood="clear") Snow road north (+Y) to the mountains. st["road"](y) -> (x, y, z), st["ground"](x, y) -> z, st["heading"](y). mood="storm" = dull late light.
  cell(c)                   Barred window in a 1.2 m wall, room x -2..2, y -4..0, tree and river beyond. seasons(st, [(frame, 0 winter .. 1 summer), ...]).
HELPERS  snowfall(c, box, n), boy(c, loc, heading, h), swing(), seasons(), air(), stand_in(...).
Light shafts are calculated in each material from the view ray (no cards, no noise, no overlap cost).
Preview: run_blender.py blender/build_court.py <set>[:option][,<set>...] [w h samples]   -> review/court/<set>.png     (1920 1080 12 = timing)
SOURCES research/visuals.md 1.3-1.5 (Giurgiu: stone walls about 3 m, plan attested, heights and roofs INFERRED). The palace at Edirne is lost: gate, corridor and
window are reconstructions from early Ottoman building (pointed arches, carved screens, hexagon tiles as in the Muradiye of Edirne). Vlad's hall INFERRED.
"""
import copy, math, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector as V, noise
import kit
import shotlib as T
import build_soldiers as S
R = math.radians
WHITE = (.80, .84, .92)


# ================================================================== the two boys (one definition for the whole film: s05 s07 s08 here, the wall shadows of s14 in the cast shots)
def children():
    """Child proportions for build_cast's "princeling": 0 = Vlad, about 11, 1.35 m; 1 = Radu, clearly smaller, 1.06 m. Big heads, narrow shoulders. Runs when this module is imported.
    Only absolute values are set, so it may run any number of times and build_cast may be imported before or after build_court; it must run before the first princeling is made."""
    import build_cast as K
    P, W = K.P_, K.V
    K.FOLK["princeling"][:] = [P("guard", (K.GREEN, (.05, .04, .03)), ("shorthair", "furrim"), k=.775, hs=1.40, bulk=.76, skirt=.40), P("guard", ((.110, .030, .022), (.05, .04, .03)), ("shorthair", "furrim"), k=.585, hs=1.76, bulk=.78, skirt=.40)]
    K.PAIR_GAP = .40                                                                                   # big palm: .182 out, .577 high; the small one reaches up to it
    def reach(fn):
        def pose(q, c): fn(q, c); q.update(hR=W(.02 / c.k, -.205 / c.k, .600 / c.k), dR=W(.15, -.75, .25))
        return pose
    K.POSES["stand_small"], K.POSES["led"] = reach(K.stand_small), reach(K.led)                        # K.stand_small and K.led themselves stay as they were
    if not hasattr(K, "_head_grown"): K._head_grown = K.head
    grown, made = K._head_grown, {}
    def head(spec, fine):                                                                              # a child's head sits low on a short neck and is rounder than a man's
        h = grown(spec, fine)
        if not spec["hs"] >= 1.4: return h
        if id(h) not in made: q = copy.copy(h); q.V = h.V * np.array((1.04, 1.12, .96)) - np.array((0, 0, .040)); made[id(h)] = q
        return made[id(h)]
    K.head = head
    for k in [k for k in S._lib if k[0] == "princeling"]: del S._lib[k]
children()


# ================================================================== geometry
class G(kit.Mesh):
    """kit.Mesh with a transform; UVs stay in local metres."""
    def __init__(s, seed=1): super().__init__(); s.T = Matrix.Identity(4); s.r = random.Random(seed)
    def at(s, loc=(0, 0, 0), rot=0., scale=1.): s.T = Matrix.Translation(loc) @ Matrix.Rotation(R(rot), 4, "Z") @ Matrix.Scale(scale, 4); return s
    def face(s, pts, mat=0, uv=None):
        n = len(s.v); super().face(pts, mat, uv)
        for i in range(n, len(s.v)): s.v[i] = s.T @ s.v[i]
    def beam(s, a, b, w, h, mat=0, up=(0, 0, 1), taper=1.):
        """Squared timber or bar from a to b, width w, height h (along up). Grain (u) runs along it, a new piece of grain each time."""
        a, b = V(a), V(b); d = b - a; L = d.length; d.normalize(); up = V(up)
        if abs(d.dot(up)) > .98: up = V((0, 1, 0)) if abs(d.y) < .9 else V((1, 0, 0))
        x = d.cross(up).normalized(); z = x.cross(d); o, q = s.r.uniform(0, 90), s.r.uniform(0, 90)
        c = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]; A = [a + x * i + z * j for i, j in c]; B = [b + x * i * taper + z * j * taper for i, j in c]; v = q
        for i in range(4):
            k = (i + 1) % 4; e = w if i % 2 == 0 else h; s.face([A[i], A[k], B[k], B[i]][::-1], mat, [(o, v), (o, v + e), (o + L, v + e), (o + L, v)][::-1]); v += e
        s.face(A, mat, [(o + i * .3, q + j) for i, j in c]); s.face(B[::-1], mat, [(o + i * .3, q + j) for i, j in c][::-1])
    def poly(s, pts, y0, y1, mat=0, edge=None):
        """Extrude an outline [(x, z)] (counter-clockwise seen from -Y) from y0 to y1."""
        n = len(pts); s.face([(x, y0, z) for x, z in pts], mat); s.face([(x, y1, z) for x, z in reversed(pts)], mat)
        for i in range(n):
            (a, b), (c, d) = pts[i], pts[(i + 1) % n]; s.face([(a, y0, b), (a, y1, b), (c, y1, d), (c, y0, d)], mat if edge is None else edge)
    def ball(s, c, r, mat=0, segs=12): s.lathe([(r * math.sin(math.pi * i / 6), -r * math.cos(math.pi * i / 6)) for i in range(7)], segs, "Z", c, mat)
    def make(s, name, mats, c, bevel=0., smooth=35):
        o = s.obj(name, mats, c, smooth)
        if bevel: m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = 2; m.limit_method = "ANGLE"; m.angle_limit = R(40); m.harden_normals = True; m.use_clamp_overlap = True
        return o


def arch(w, spring, apex, n=9, cx=0., round_=False):
    """Points of an arch from the left springing over the top to the right one."""
    a = w / 2; r = apex - spring
    if round_ or r <= a: return [(cx - a * math.cos(math.pi * i / (2 * n)), spring + r * math.sin(math.pi * i / (2 * n))) for i in range(2 * n + 1)]
    q = (r * r + a * a) / (2 * a); c = q - a; t = math.atan2(r, c); left = [(c - q * math.cos(t * i / n), spring + q * math.sin(t * i / n)) for i in range(n + 1)]
    return [(cx + x, z) for x, z in left] + [(cx - x, z) for x, z in reversed(left[:-1])]


def wall(M, x0, x1, z0, z1, y0, y1, holes=(), mat=0, reveal=None, splay=0.):
    """Wall in the X-Z plane between y0 (front, -Y) and y1. holes: (cx, w, sill, spring, apex[, round]). splay widens the opening towards y0."""
    rv = mat if reveal is None else reveal; xs = x0
    def side(p, y, fl):
        q = [(a, y, b) for a, b in p]; M.face(q if not fl else q[::-1], mat)
    for h in sorted(holes):
        cx, w, sill, sp, ap = h[:5]; P = arch(w, sp, ap, 9, cx, len(h) > 5 and h[5]); k = lambda p: (cx + (p[0] - cx) * (1 + 2 * splay / w), p[1] + (splay * .5 if p[1] > sp + .01 else 0)); O = [k(p) for p in P]; lo = max(z0, sill - splay * .6) if sill > z0 else z0
        for pts, y, fl, s0 in ((O, y0, False, lo), (P, y1, True, max(z0, sill))):
            a, b = pts[0][0], pts[-1][0]; side([(xs, z0), (a, z0), (a, pts[0][1]), (a, z1), (xs, z1)], y, fl)
            for p, q in zip(pts, pts[1:]): side([p, q, (q[0], z1), (p[0], z1)], y, fl)
            if s0 > z0: side([(a, z0), (b, z0), (b, s0), (a, s0)], y, fl)
            h_end = b
        fo, fi = [(O[0][0], lo)] + O + [(O[-1][0], lo)], [(P[0][0], max(z0, sill))] + P + [(P[-1][0], max(z0, sill))]; u = 0.
        for i in range(len(fo) - 1):
            e = math.dist(fo[i], fo[i + 1]); d = y1 - y0; M.face([(fo[i][0], y0, fo[i][1]), (fo[i + 1][0], y0, fo[i + 1][1]), (fi[i + 1][0], y1, fi[i + 1][1]), (fi[i][0], y1, fi[i][1])][::-1], rv, [(0, u), (0, u + e), (d, u + e), (d, u)][::-1]); u += e
        if sill > z0: M.face([(O[0][0], y0, lo), (O[-1][0], y0, lo), (P[-1][0], y1, sill), (P[0][0], y1, sill)], rv)
        # the strip between the two edges of this hole and the next starts at the outer edge of the splay
        xs = O[-1][0]; xi = P[-1][0]
        if splay: side([(xi, z0), (xs, z0), (xs, z1), (xi, z1)], y1, True)
    for y, fl in ((y0, False), (y1, True)): side([(xs, z0), (x1, z0), (x1, z1), (xs, z1)], y, fl)
    M.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat); M.face([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], mat); M.face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], mat)


def voussoirs(M, w, spring, apex, d, y0, y1, mats=(0, 1), cx=0., round_=False, step=.42, jamb=0., gap=.012):
    """Separate wedge stones round an arch, d deep; jamb > 0 adds the stones below the springing down to that height."""
    P = arch(w, spring, apex, 24, cx, round_); Q = arch(w + 2 * d, spring, apex + d * 1.25, 24, cx, round_); cum = [0.]
    for p, q in zip(P, P[1:]): cum.append(cum[-1] + math.dist(p, q))
    n = max(5, round(cum[-1] / step)) | 1
    def pt(A, t):
        t *= cum[-1]; i = next((i for i in range(len(cum) - 1) if cum[i + 1] >= t - 1e-9), len(cum) - 2); u = (t - cum[i]) / (cum[i + 1] - cum[i]); return (A[i][0] + (A[i + 1][0] - A[i][0]) * u, A[i][1] + (A[i + 1][1] - A[i][1]) * u)
    e = gap / cum[-1]
    for i in range(n): a, b = i / n + e, (i + 1) / n - e; j = M.r.uniform(-.012, .012); M.poly([pt(P, b), pt(P, a), pt(Q, a), pt(Q, b)][::-1], y0 + j, y1, mats[i % 2])
    if jamb is not None:
        k = max(1, round((spring - jamb) / .5)); h = (spring - jamb) / k
        for s in (-1, 1):
            for i in range(k): a, b = cx + s * w / 2, cx + s * (w / 2 + d * (1.0 if i % 2 else 1.35)); x0, x1 = min(a, b), max(a, b); j = M.r.uniform(-.012, .012); M.poly([(x0, jamb + i * h + gap), (x1, jamb + i * h + gap), (x1, jamb + (i + 1) * h - gap), (x0, jamb + (i + 1) * h - gap)], y0 + j, y1, mats[(k - i) % 2])


RINGS = True                                                            # False before gate(): no pull rings on the leaves
def leaf(c, name, w, spring, apex, side, mats, loc, thick=.14, planks=7, studs=True, round_=False):
    """One door leaf filling half of an arch, hinge at the origin; side -1 left, +1 right. mats = wood, iron."""
    M = G(7 + side); P = [p for p in arch(w, spring, apex, 14, 0, round_) if p[0] <= 1e-6]; a = w / 2
    top = lambda x: next((p[1] + (q[1] - p[1]) * (x - p[0]) / max(1e-6, q[0] - p[0]) for p, q in zip(P, P[1:]) if p[0] - 1e-6 <= x <= q[0] + 1e-6), P[-1][1]); f = lambda x: x + a if side < 0 else -(x + a)
    for i in range(planks):
        x0, x1 = -a + a * i / planks + .006, -a + a * (i + 1) / planks - .006; o, q = M.r.uniform(0, 50), M.r.uniform(0, 50); t = thick / 2 + M.r.uniform(-.008, .008); pts = [(f(x0), .02), (f(x1), .02), (f(x1), top(x1) - .02), (f((x0 + x1) / 2), top((x0 + x1) / 2) - .02), (f(x0), top(x0) - .02)]
        if side > 0: pts.reverse()
        n0 = len(M.uv); M.poly(pts, -t, t, 0)
        for k in range(n0, len(M.uv)): u, v = M.uv[k]; M.uv[k] = (v + o, u + q)
    ps = [(f(-a + .02), .03), (f(-.01), .03), (f(-.01), apex - .04)] + [(f(max(-a + .02, p[0])), p[1] - .03) for p in reversed(P[:-1])]          # a thin sheet inside, so that no light leaks between the planks
    M.poly(ps if side < 0 else ps[::-1], -thick * .22, thick * .22, 1)
    for z in [.45] + [spring * k for k in (.34, .62, .9)] + ([spring + (apex - spring) * .5] if apex - spring > 1.5 else []):
        x1 = -.03; x0 = next((p[0] + (q[0] - p[0]) * (z - p[1]) / max(1e-6, q[1] - p[1]) for p, q in zip(P, P[1:]) if p[1] <= z <= q[1]), -a) + .03
        for s in (-1, 1):
            M.beam((f(x0), s * thick * .5, z), (f(x1), s * thick * .5, z), .035, .13, 1)
            if studs:
                for i in range(int((x1 - x0) / .16)): M.ball((f(x0 + .08 + i * .16), s * (thick * .5 + .02), z), .028, 1, 6)
    ring = [(.13 * math.cos(t * math.pi / 8), .13 * math.sin(t * math.pi / 8)) for t in range(16)]
    for s in (-1, 1) if RINGS else ():
        for (x, z), (x2, z2) in zip(ring, ring[1:] + ring[:1]): M.beam((f(-.28) + x, s * (thick * .5 + .06), 1.35 + z), (f(-.28) + x2, s * (thick * .5 + .06), 1.35 + z2), .025, .025, 1)
    o = M.make(name, mats, c, .008); o.location = loc; return o


def terrain(c, name, fn, xs, ys, mats, smooth=True):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); nx, ny = len(xs), len(ys); me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, fn(x, y)) for y in ys for x in xs], [], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)])
    me.uv_layers.new(name="UVMap"); me.materials.append(mats)
    if smooth: me.shade_smooth()
    o = bpy.data.objects.new(name, me); c.objects.link(o); return o


def tufts(M, pts, size, mat=0, k=1., flat=False):
    """Solid leaves (one folded diamond each) at pts = [(position, outward normal)]."""
    for p, nrm in pts:
        p, nrm = V(p), V(nrm); r = M.r; d = (nrm + V((r.gauss(0, .7), r.gauss(0, .7), r.gauss(0, .5)))).normalized(); x = d.cross(V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))).normalized(); s = size * r.uniform(.6, 1.35)
        M.face([p, p + d * s * .5 + x * s * .32 * k, p + d * s, p + d * s * .5 - x * s * .32 * k], mat, [(r.random(), 0)] * 4)


def snowfall(c, box, n=900, speed=1.1, size=.018, drift=.35, color=(.75, .82, .95), glow=.25, seed=3):
    """Falling flakes as small solid shapes in box = (x0, x1, y0, y1, z0, z1); loops for ever. Returns the object."""
    rnd = random.Random(seed); x0, x1, y0, y1, z0, z1 = box; H = z1 - z0; v, f = [], []
    for _ in range(n):
        p = (rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(0, H)); s = size * rnd.uniform(.5, 1.4); a = rnd.uniform(0, 3.14)
        for k in (0, H):
            b = len(v); v += [(p[0] + s * math.cos(a + t), p[1] + s * math.sin(a + t), p[2] + k) for t in (0, 2.09, 4.19)] + [(p[0], p[1], p[2] + k + s * .9), (p[0], p[1], p[2] + k - s * .9)]; f += [(b + i, b + (i + 1) % 3, b + 3) for i in range(3)] + [(b + (i + 1) % 3, b + i, b + 4) for i in range(3)]
    me = bpy.data.meshes.new("snowfall"); me.from_pydata(v, [], f); me.materials.append(plain("flake", color, .9, glow=glow, vary=0.)); o = bpy.data.objects.new("snowfall", me); c.objects.link(o); o.visible_shadow = False
    o.driver_add("location", 2).driver.expression = f"{z0}-((frame/30*{speed})%{H})"; o.driver_add("location", 0).driver.expression = f"{drift}*sin(frame*.021)"; return o


# ================================================================== materials (all through kit._finish, so haze and air() reach them)
def cached(fn):
    def g(name, *a, **k):
        m = bpy.data.materials.get(name); return m if m else fn(name, *a, **k)
    return g


def _snow(n, col, rough, k, lo=.45, scale=1.4):
    if not k: return col, rough
    g = n("ShaderNodeNewGeometry"); z = n("ShaderNodeSeparateXYZ", i0=g.outputs["Normal"]).outputs[2]; nz = n("ShaderNodeTexNoise", Vector=g.outputs["Position"], Scale=scale, Detail=4.).outputs[0]
    f = n("ShaderNodeMapRange", i0=n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", nz, .5), .9)), i1=lo, i2=lo + .16, i3=0., i4=k).outputs[0]; return n.mix(f, col, (*WHITE, 1)), n.mix(f, rough if isinstance(rough, bpy.types.NodeSocket) else (rough,) * 3 + (1,), (.75, .75, .75, 1))


def _glow(m, n, col, glow):
    if glow: b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); (n.t.links.new(col, b.inputs["Emission Color"]) if isinstance(col, bpy.types.NodeSocket) else None); b.inputs["Emission Strength"].default_value = glow
    return m


@cached
def plain(name, col, rough=.85, vary=.25, scale=2., bump=.2, metallic=0., glow=0., snow=0.):
    m, n = kit._start(name); a = n("ShaderNodeTexNoise", Vector=n("ShaderNodeNewGeometry").outputs["Position"], Scale=scale, Detail=4.).outputs[0]
    k = n.mix(n.ramp(a, .3, .7), [x * (1 - vary) for x in col] + [1], [min(1, x * (1 + vary)) for x in col] + [1]); k, rough = _snow(n, k, rough, snow); return _glow(kit._finish(m, n, k, rough, a if bump else None, bump, .03, metallic), n, k, glow)


@cached
def stone(name, col=(.50, .45, .37), block=.85, course=.40, mortar=.012, rough=.88, tint=.22, dirt=.6, damp=0., snow=0., wobble=.03, glow=0.):
    """Cut stone: every block its own tone, worn edges, pits, dark streaks; damp = height in metres of the dark foot of the wall."""
    m, n = kit._start(name); uv = n("ShaderNodeUVMap").outputs[0]; pos = n("ShaderNodeNewGeometry").outputs["Position"]; nz = n("ShaderNodeTexNoise", Vector=pos, Scale=2.2, Detail=6., Roughness=.62); big = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=pos, Scale=(1., 1., .28)).outputs[0], Scale=.55, Detail=5.).outputs[0]
    w = n("ShaderNodeVectorMath", props={"operation": "MULTIPLY_ADD"}, i0=nz.outputs[1], i1=(wobble, wobble, 0), i2=uv).outputs[0]
    b = n("ShaderNodeTexBrick", Vector=w, Color1=[x * (1 - tint) for x in col] + [1], Color2=[min(1, x * (1 + tint)) for x in col] + [1], Mortar=[x * .42 for x in col] + [1], Scale=1., Mortar_Size=mortar, Mortar_Smooth=.35, Brick_Width=block, Row_Height=course)
    k = n.mix(n.math("MULTIPLY", n.ramp(big, .42, .70), dirt), b.outputs[0], (.40, .35, .29, 1), "MULTIPLY"); k = n.mix(n.math("MULTIPLY", n.ramp(nz.outputs[0], .38, .74), .5), k, (.52, .48, .43, 1), "MULTIPLY")
    if damp: z = n("ShaderNodeSeparateXYZ", i0=pos).outputs[2]; k = n.mix(n("ShaderNodeMapRange", i0=n.math("SUBTRACT", z, n.math("MULTIPLY", big, damp)), i1=damp * .6, i2=-damp * .4).outputs[0], k, (.36, .34, .30, 1), "MULTIPLY")
    k, rough = _snow(n, k, rough, snow); return _glow(kit._finish(m, n, k, rough, n.math("SUBTRACT", nz.outputs[0], n.math("MULTIPLY", b.outputs[1], .75)), .6, .035), n, k, glow)


@cached
def rubble(name, col=(.27, .24, .21), size=2.1, flat=1.75, dirt=.6, damp=0., snow=0., glow=0., seam=.80):
    """Uncut field stones in lime mortar: no courses, every stone its own size and tone. For the rough northern walls."""
    m, n = kit._start(name); uv = n("ShaderNodeUVMap").outputs[0]; pos = n("ShaderNodeNewGeometry").outputs["Position"]; nz = n("ShaderNodeTexNoise", Vector=pos, Scale=2.6, Detail=6., Roughness=.62); w = n("ShaderNodeMapping", Vector=n("ShaderNodeVectorMath", props={"operation": "MULTIPLY_ADD"}, i0=nz.outputs[1], i1=(.16, .10, 0), i2=uv).outputs[0], Scale=(1., flat, 1.)).outputs[0]
    v = n("ShaderNodeTexVoronoi", props={"voronoi_dimensions": "2D"}, Vector=w, Scale=size, Randomness=.8); e = n("ShaderNodeTexVoronoi", props={"voronoi_dimensions": "2D", "feature": "DISTANCE_TO_EDGE"}, Vector=w, Scale=size, Randomness=.8).outputs[0]; q = n("ShaderNodeSeparateColor", i0=v.outputs["Color"]).outputs; big = n("ShaderNodeTexNoise", Vector=pos, Scale=.45, Detail=5.).outputs[0]
    k = n.mix(q[0], [x * .68 for x in col] + [1], [min(1, x * 1.35) for x in col] + [1]); k = n.mix(n.math("MULTIPLY", q[1], .35), k, (col[0] * 1.25, col[1] * .95, col[2] * .72, 1)); body = n("ShaderNodeMapRange", i0=e, i1=.012, i2=.07).outputs[0]; k = n.mix(body, [x * seam for x in col] + [1], k)
    k = n.mix(n.math("MULTIPLY", n.ramp(big, .42, .70), dirt), k, (.42, .38, .33, 1), "MULTIPLY"); k = n.mix(n.math("MULTIPLY", n.ramp(nz.outputs[0], .38, .74), .5), k, (.55, .5, .45, 1), "MULTIPLY")
    if damp: z = n("ShaderNodeSeparateXYZ", i0=pos).outputs[2]; k = n.mix(n("ShaderNodeMapRange", i0=n.math("SUBTRACT", z, n.math("MULTIPLY", big, damp)), i1=damp * .6, i2=-damp * .4).outputs[0], k, (.36, .34, .30, 1), "MULTIPLY")
    k, rough = _snow(n, k, .9, snow); return _glow(kit._finish(m, n, k, rough, n.math("ADD", n.math("MULTIPLY", nz.outputs[0], .4), n.math("MULTIPLY", n.math("SQRT", body), .7 if seam < .9 else .28)), .5, .04), n, k, glow)


@cached
def slabs(name, col=(.36, .32, .27), size=.9, rough=(.30, .62)):
    """Floor slabs polished by feet: they catch the light source."""
    m, n = kit._start(name); pos = n("ShaderNodeNewGeometry").outputs["Position"]; nz = n("ShaderNodeTexNoise", Vector=pos, Scale=1.7, Detail=6.); w = n("ShaderNodeVectorMath", props={"operation": "MULTIPLY_ADD"}, i0=nz.outputs[1], i1=(.03, .03, 0), i2=pos).outputs[0]
    b = n("ShaderNodeTexBrick", Vector=w, Color1=[x * .68 for x in col] + [1], Color2=[x * 1.25 for x in col] + [1], Mortar=[x * .25 for x in col] + [1], Scale=1., Mortar_Size=.011, Mortar_Smooth=.3, Brick_Width=size * 1.35, Row_Height=size)
    k = n.mix(n.math("MULTIPLY", n.ramp(nz.outputs[0], .35, .7), .5), b.outputs[0], (.5, .46, .4, 1), "MULTIPLY"); return kit._finish(m, n, k, n("ShaderNodeMapRange", i0=nz.outputs[0], i1=.35, i2=.7, i3=rough[0], i4=rough[1]).outputs[0], n.math("SUBTRACT", n.math("MULTIPLY", nz.outputs[0], .5), b.outputs[1]), .45, .02)


@cached
def plaster(name, col=(.56, .49, .39), foot=.9, stain=.55, glow=0., cracks=1.):
    """Old lime plaster: cloudy, trowelled, darker and chipped to stone near the floor, thin cracks."""
    m, n = kit._start(name); pos = n("ShaderNodeNewGeometry").outputs["Position"]; a = n("ShaderNodeTexNoise", Vector=pos, Scale=.8, Detail=7., Roughness=.6).outputs[0]; f = n("ShaderNodeTexNoise", Vector=pos, Scale=6., Detail=4.).outputs[0]
    k = n.mix(n.math("MULTIPLY", n.ramp(a, .36, .70), stain), [min(1, x * 1.15) for x in col] + [1], [x * .42 for x in col] + [1]); z = n("ShaderNodeSeparateXYZ", i0=pos).outputs[2]
    chip = n("ShaderNodeMapRange", i0=n.math("ADD", n.math("MULTIPLY", z, .5 / max(foot, .01)), n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 2.2)), i1=.20, i2=.12).outputs[0]; k = n.mix(chip, k, n.mix(f, (.10, .085, .07, 1), (.30, .26, .21, 1)))
    cr = n("ShaderNodeTexVoronoi", props={"feature": "DISTANCE_TO_EDGE"}, Vector=n("ShaderNodeVectorMath", props={"operation": "MULTIPLY_ADD"}, i0=n("ShaderNodeTexNoise", Vector=pos, Scale=1.6, Detail=3.).outputs[1], i1=(.9, .9, .9), i2=pos).outputs[0], Scale=.55).outputs[0]
    line = n.math("MULTIPLY", n("ShaderNodeMapRange", i0=cr, i1=.007, i2=.0015).outputs[0], n.ramp(a, .46, .56)); k = n.mix(n.math("MULTIPLY", line, .7 * cracks), k, (.10, .08, .06, 1)); return _glow(kit._finish(m, n, k, .93, n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", f, .35), a), n.math("MULTIPLY", chip, .5)), .4, .04), n, k, glow)


@cached
def wood(name, col=(.20, .115, .06), rough=.62, wear=.5, snow=0., glow=0.):
    """Grain runs along U (beam() sees to that); every timber its own tone, drying cracks, pale worn patches."""
    m, n = kit._start(name); uv = n("ShaderNodeUVMap").outputs[0]; g = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=uv, Scale=(1.1, 26., 1.)).outputs[0], Scale=1.5, Detail=6., Roughness=.65).outputs[0]
    t = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=uv, Scale=(.10, .9, 1.)).outputs[0], Scale=1.3, Detail=2.).outputs[0]; crack = n.ramp(g, .40, .33)
    k = n.mix(n.ramp(g, .32, .68), [x * .42 for x in col] + [1], [min(1, x * 1.55) for x in col] + [1]); k = n.mix(n.math("MULTIPLY", n.ramp(t, .48, .70), wear), k, [min(1, x * 1.9 + .02) for x in col] + [1]); k = n.mix(n.math("MULTIPLY", crack, .8), k, [x * .14 for x in col] + [1])
    k, rough = _snow(n, k, rough, snow); return _glow(kit._finish(m, n, k, rough, n.math("SUBTRACT", g, n.math("MULTIPLY", crack, .5)), .45, .012), n, k, glow)


def picture(name, a):
    im = bpy.data.images.get(name)
    if not im: h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h); im.pixels.foreach_set(np.dstack([a, np.ones((h, w))])[::-1].astype(np.float32).ravel()); im.pack()
    return im


@cached
def painted(name, arr, rough=.9, bump=.25, weave=0., size=(1., 1.), worn=.35, glow=0.):
    """A picture (numpy h, w, 3 in sRGB) repeated every size metres of UV; weave > 0 gives knotted wool."""
    m, n = kit._start(name); uv = n("ShaderNodeUVMap").outputs[0]; pos = n("ShaderNodeNewGeometry").outputs["Position"]; t = n("ShaderNodeTexImage", Vector=n("ShaderNodeMapping", Vector=uv, Scale=(1 / size[0], 1 / size[1], 1.)).outputs[0]); t.image = picture(name, arr)
    nz = n("ShaderNodeTexNoise", Vector=pos, Scale=3., Detail=5.).outputs[0]; k = n.mix(n.math("MULTIPLY", n.ramp(nz, .4, .7), worn), t.outputs[0], (.45, .42, .38, 1), "MULTIPLY"); h = nz
    if weave: h = n.math("ADD", n("ShaderNodeTexNoise", Vector=uv, Scale=weave, Detail=2.).outputs[0], n("ShaderNodeRGBToBW", i0=t.outputs[0]).outputs[0])
    return _glow(kit._finish(m, n, k, rough, h, bump, .012), n, k, glow)


@cached
def emit(name, col, strength=1.):
    m, n = kit._start(name); m["noair"] = 1; n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=(*col, 1), Strength=strength).outputs[0]); return m


def rug_art(w=256, h=480, field=(.42, .07, .05), seed=2):
    """Large-pattern Anatolian carpet: octagons in squares, star centres, knotted border, end stripes."""
    y, x = np.mgrid[0:h, 0:w].astype(float); a = np.empty((h, w, 3)); a[:] = field; blue, gold, iv, dk = (.07, .13, .24), (.68, .46, .15), (.80, .72, .56), (.09, .05, .05); b = 40
    ix, iy = x - b, y - b; fw, fh = w - 2 * b, h - 2 * b; n = max(1, round(fh / fw * 1.15)); cx = np.abs(ix - fw / 2) / (fw / 2); cy = np.abs((iy % (fh / n)) - fh / n / 2) / (fh / n / 2); o = np.maximum(np.maximum(cx, cy), (cx + cy) / 1.38)
    for r, col in ((.93, dk), (.90, gold), (.84, blue), (.62, iv), (.58, field)): a[o < r] = col
    st = np.minimum(np.maximum(cx, cy), (cx + cy) / 1.42); a[st < .36] = gold; a[st < .31] = dk; a[st < .27] = iv; a[st < .13] = field; ang = np.sin(8 * np.arctan2(cy, cx + 1e-6)); a[(o > .66) & (o < .80) & (ang > .55)] = iv; a[(o < .54) & (o > .42) & (ang < -.4)] = gold
    d = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)); e = d < b; a[e] = dk; s = np.where(np.minimum(x, w - 1 - x) < np.minimum(y, h - 1 - y), y, x); q = (s % 24) / 24; p = (d - 6) / 26
    a[(d > 5) & (d < 33)] = blue; a[(d > 5) & (d < 33) & ((np.abs(q - .5) < .09) | (np.abs(p - .5) < .10) | ((np.abs(p - .5) < .40) & (np.abs(np.abs(q - .5) - .28) < .07)))] = iv; a[(d > 34) & (d < 37)] = gold; a[(d > 1) & (d < 4)] = gold
    return np.clip(a * (1 + np.random.default_rng(seed).normal(0, .07, (h, 1, 1)) + np.random.default_rng(seed + 1).normal(0, .06, (h, w, 1))), 0, 1)


def tile_art(n=360):
    """Hexagon tiles, blue drawing on white with turquoise triangles, as in the Muradiye of Edirne. Repeats at 1 x 1/sqrt(3)... height."""
    h = round(n / math.sqrt(3) * 1); a = np.zeros((h * 2, n * 1, 3)); y, x = np.mgrid[0:h * 2, 0:n].astype(float); s = n / 3.; best = np.full(x.shape, 1e9); X, Y = np.zeros_like(x), np.zeros_like(x); hh = s * math.sqrt(3)
    ny = round(2 * h / hh)
    for i in range(-1, 3):
        for j in range(-1, ny + 2):
            cx, cy = i * 1.5 * s, (j + .5 * (i % 2)) * 2 * h / ny; d = np.hypot(x - cx, y - cy); m = d < best; best[m] = d[m]; X[m], Y[m] = (x - cx)[m] / s, (y - cy)[m] / s
    hx = np.maximum(np.abs(Y), np.abs(Y) * .5 + np.abs(X) * .866) / .866; t = np.arctan2(Y, X); r = np.hypot(X, Y); a[:] = (.78, .78, .70); star = r / (.62 + .22 * np.cos(6 * t)); a[(star < .82)] = (.08, .16, .42); a[star < .58] = (.78, .78, .70); a[r < .24 + .06 * np.cos(6 * t)] = (.10, .42, .44); a[(hx > .82)] = (.08, .16, .42); a[hx > .88] = (.10, .40, .42); a[hx > .965] = (.13, .11, .09); return a


# ================================================================== light
AIR = []
def haze(dist, col): kit.HAZE_DIST, kit.HAZE = dist, col


def prop(name, val):
    """A number on the scene that shaders can read (key it with bpy: scene.keyframe_insert('["name"]'))."""
    bpy.context.scene[name] = float(val); return name
def read(n, name): return n("ShaderNodeAttribute", props={"attribute_name": name, "attribute_type": "VIEW_LAYER"}).outputs["Fac"]


def shaft(center, a, b, toward, length, color, strength, width=None, fade=1.4):
    """Light shaft: the window rectangle center +- a +- b (vectors) pushed along `toward`. width = scene property that scales a."""
    AIR.append(("shaft", V(center), V(a), V(b), V(toward).normalized() * length, color, strength, width, fade))
def halo(p, radius, color, strength): AIR.append(("halo", V(p), radius, color, strength))


def air():
    """Call last. Adds every shaft and halo to all materials in the file."""
    if not AIR: return
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.get("noair") or m.surface_render_method == "BLENDED": continue
        out = next((x for x in m.node_tree.nodes if x.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs[0].is_linked: continue
        n = kit._N(m); s = out.inputs[0].links[0].from_socket; g = n("ShaderNodeNewGeometry"); P = g.outputs["Position"]; D = n("ShaderNodeCameraData").outputs["View Distance"]
        vm = lambda op, a, b=(0, 0, 0), c=None: n("ShaderNodeVectorMath", props={"operation": op}, i0=a, i1=b, **({"i2": c} if c is not None else {}))
        C = vm("ADD", P, vm("MULTIPLY", g.outputs["Incoming"], n("ShaderNodeCombineXYZ", i0=D, i1=D, i2=D).outputs[0]).outputs[0]).outputs[0]
        for k in AIR:
            if k[0] == "halo":
                _, p, rad, col, st = k; d = vm("SUBTRACT", P, C).outputs[0]; w = vm("SUBTRACT", tuple(p), C).outputs[0]; t = n.math("DIVIDE", vm("DOT_PRODUCT", w, d).outputs["Value"], n.math("MULTIPLY", D, D), clamp=True)
                q = vm("DISTANCE", vm("ADD", C, vm("MULTIPLY", d, n("ShaderNodeCombineXYZ", i0=t, i1=t, i2=t).outputs[0]).outputs[0]).outputs[0], tuple(p)).outputs["Value"]; f = n.math("DIVIDE", st, n.math("ADD", 1., n.math("POWER", n.math("DIVIDE", q, rad), 2.)))
            else:
                _, p, a, b, L, col, st, wd, fade = k; I = Matrix((a, b, L)).transposed().inverted()
                def loc(x):
                    x = vm("SUBTRACT", x, tuple(p)).outputs[0]; e = [vm("DOT_PRODUCT", x, tuple(I[i])).outputs["Value"] for i in range(3)]
                    if wd: e[0] = n.math("DIVIDE", e[0], n.math("MAXIMUM", read(n, wd), .002))
                    return n("ShaderNodeCombineXYZ", i0=e[0], i1=e[1], i2=e[2]).outputs[0]
                c0 = loc(C); d = vm("SUBTRACT", loc(P), c0).outputs[0]; d = vm("ADD", d, (1e-5, 1.3e-5, 1.7e-5)).outputs[0]
                u, v = vm("DIVIDE", vm("SUBTRACT", (-1, -1, 0), c0).outputs[0], d).outputs[0], vm("DIVIDE", vm("SUBTRACT", (1, 1, 1), c0).outputs[0], d).outputs[0]
                lo, hi = (n("ShaderNodeSeparateXYZ", i0=vm(o, u, v).outputs[0]).outputs for o in ("MINIMUM", "MAXIMUM")); t0 = n.math("MAXIMUM", n.math("MAXIMUM", lo[0], lo[1]), n.math("MAXIMUM", lo[2], 0.)); t1 = n.math("MINIMUM", n.math("MINIMUM", hi[0], hi[1]), n.math("MINIMUM", hi[2], 1.))
                ln = n.math("MULTIPLY", n.math("MAXIMUM", n.math("SUBTRACT", t1, t0), 0.), D); mid = n.math("ADD", n("ShaderNodeSeparateXYZ", i0=c0).outputs[2], n.math("MULTIPLY", n("ShaderNodeSeparateXYZ", i0=d).outputs[2], n.math("MULTIPLY", n.math("ADD", t0, t1), .5)))
                f = n.math("MULTIPLY", n.math("MULTIPLY", ln, st), n.math("POWER", n.math("SUBTRACT", 1., mid, clamp=True), fade))
            s = n("ShaderNodeAddShader", i0=s, i1=n("ShaderNodeEmission", Color=(*col, 1), Strength=f).outputs[0]).outputs[0]
        n.t.links.new(s, out.inputs[0])
    AIR.clear()


def direction(az, elev): return V((math.cos(R(elev)) * math.cos(R(az)), math.cos(R(elev)) * math.sin(R(az)), math.sin(R(elev))))


def world(stops, strength=1., glow=None):
    """Sky ramp [(sine of elevation, colour)]; glow = (az, elev, colour, power): light in the sky round the sun."""
    w = bpy.data.worlds.new("court"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = kit._N(w); d = n("ShaderNodeTexCoord").outputs["Generated"]; z = n("ShaderNodeSeparateXYZ", i0=d).outputs[2]
    r = n("ShaderNodeValToRGB", i0=z); e = r.color_ramp.elements; e.remove(e[-1]); e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
    for p, c in stops[1:]: e.new(p).color = (*c, 1)
    k = r.outputs[0]
    if glow: q = n("ShaderNodeVectorMath", props={"operation": "DOT_PRODUCT"}, i0=d, i1=tuple(direction(*glow[:2]))).outputs["Value"]; k = n.mix(1., k, n.mix(n.math("POWER", n.math("MAXIMUM", q, 0.), glow[3]), (0, 0, 0, 1), (*glow[2], 1)), "ADD")
    n("ShaderNodeOutputWorld", Surface=n("ShaderNodeBackground", Color=k, Strength=strength).outputs[0])


def lamp(kind, loc, color, energy, aim=None, size=.1, angle=70, blend=.4, shadow=True, name="key", reach=None, spec=1.):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color; l.use_shadow = shadow; l.specular_factor = spec
    if kind == "SUN": l.angle = size
    elif kind == "AREA": l.size = size
    else: l.shadow_soft_size = size
    if kind == "SPOT": l.spot_size, l.spot_blend = R(angle), blend
    if reach: l.use_custom_distance = True; l.cutoff_distance = reach
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    if aim is not None: o.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
def sun(az, elev, color, energy, size=.012, shadow=True, name="sun"): return lamp("SUN", (0, 0, 30), color, energy, V((0, 0, 30)) - direction(az, elev), size, shadow=shadow, name=name)
def flicker(o, k=.10):
    e = o.data.energy; p = random.Random(e).uniform(0, 6); o.data.driver_add("energy").driver.expression = f"{e}*(1+{k}*(.6*sin(frame*.43+{p:.2f})+.4*sin(frame*1.07+{p * 2:.2f})))"


def dome(c, stops, radius=400., strength=1.):
    """A painted sky for rooms: seen through the window but not lighting the room. stops as in world()."""
    m, n = kit._start("dome"); m["noair"] = 1; z = n.math("DIVIDE", n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeNewGeometry").outputs["Position"]).outputs[2], radius); r = n("ShaderNodeValToRGB", i0=z); e = r.color_ramp.elements; e.remove(e[-1]); e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
    for p, q in stops[1:]: e.new(p).color = (*q, 1)
    em = n("ShaderNodeEmission", Color=r.outputs[0], Strength=strength); n("ShaderNodeOutputMaterial", Surface=em.outputs[0]); M = G(); M.lathe([(radius * math.cos(a), radius * math.sin(a)) for a in np.linspace(-.05, 1.5, 12)], 48); o = M.make("dome", [m], c); o.visible_shadow = False; return o, em


# ================================================================== props and people
def boy(c, loc, heading=90, h=1.25, hat=True, name="boy"):
    """Small robed figure for silhouettes and shadows only (a stand-in until build_cast). h = height in metres."""
    M = G(3); k = h / 1.25
    for prof, m in (([(.0, 0), (.20, .0), (.19, .10), (.155, .45), (.13, .66), (.145, .84), (.12, .96), (.045, 1.0), (.042, 1.04)], 0),): M.lathe([(r * k, z * k) for r, z in prof], 20, mat=m)
    M.ball((0, 0, 1.125 * k), .098 * k, 1, 14)
    if hat: M.lathe([(.104 * k, 1.13 * k), (.108 * k, 1.19 * k), (.085 * k, 1.25 * k), (.03 * k, 1.29 * k), (0, 1.29 * k)], 14, mat=2)
    for s in (-1, 1): M.beam((s * .13 * k, 0, .93 * k), (s * .185 * k, .02 * k, .68 * k), .075 * k, .085 * k, 0); M.beam((s * .185 * k, .02 * k, .70 * k), (s * .165 * k, .09 * k, .50 * k), .06 * k, .07 * k, 0, taper=.8); M.beam((s * .07 * k, -.02 * k, .03 * k), (s * .08 * k, .13 * k, .03 * k), .07 * k, .06 * k, 2)
    o = M.make(name, [plain("boy_robe", (.10, .05, .045)), plain("boy_skin", (.36, .21, .14)), plain("boy_cap", (.16, .13, .10))], c, .012 * k, 60); o.location = loc; o.rotation_euler.z = R(heading - 90); return o


def candle(M, F, p, h=.16, lit=True, r=.013):
    x, y, z = p; M.lathe([(r * 1.1, 0), (r, h), (r * .6, h + .004), (0, h - .004)], 9, "Z", p, 0)
    if lit: F.lathe([(0, 0), (.0075, .008), (.0095, .020), (.006, .040), (.002, .056), (0, .060)], 8, "Z", (x, y, z + h + .006), 0)


def flame_mat():
    m, n = kit._start("candle_flame"); m["noair"] = 1; n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=(1., .55, .18, 1), Strength=22.).outputs[0]); return m


def swing(st, keys):
    """Turn both gate leaves: keys [(frame, open 0..1)], eased; the light shaft follows. One key = fixed."""
    sc = bpy.context.scene; f0, f1 = int(keys[0][0]), int(keys[-1][0])
    for f in range(f0, f1 + 1):
        v = keys[-1][1]
        for (a, p), (b, q) in zip(keys, keys[1:]):
            if a <= f <= b: v = p + (q - p) * T.ease((f - a) / max(1, b - a)); break
        t = R(st["max_open"]) * v
        for o, s in st["leaves"]: o.rotation_euler.z = -s * t; o.keyframe_insert("rotation_euler", index=2, frame=f)
        sc["gate_open"] = max(.002, 1 - math.cos(t)); sc.keyframe_insert('["gate_open"]', frame=f)


def stand_in(c, kind, action, loc, heading, scale=1., **k):
    o = S.spawn(c, kind, action, loc, heading=heading, **k)
    if scale != 1: o.scale = (scale,) * 3; o.location = V(loc) * (1 - scale) if o.location.length < 1e-6 else o.location
    return o


def cypress(M, x, y, z, h, r=None, mat=0, n=420, size=.42):
    r = r or h * .115; M.lathe([(.12, 0), (.10, h * .1)], 7, "Z", (x, y, z), 1); P = lambda t: r * (math.sin(math.pi * min(1, t * 1.0) ** .55) ** .8 if t < 1 else 0.)
    M.lathe([(P(t) * .82, h * (.05 + .93 * t)) for t in np.linspace(0, 1, 9)], 10, "Z", (x, y, z), mat); pts = []
    for _ in range(n): t = M.r.random() ** 1.15; a = M.r.uniform(0, 6.283); q = P(t) * .84; pts.append(((x + q * math.cos(a), y + q * math.sin(a), z + h * (.05 + .93 * t)), (math.cos(a) * .55, math.sin(a) * .55, 1.1)))
    tufts(M, pts, size, mat, .6)


def bush(M, x, y, z, r, mat=0, n=160, size=.22, flower=None, nf=0):
    M.lathe([(r * .8 * math.cos(a), r * .8 * math.sin(a)) for a in np.linspace(0, 1.5, 5)], 9, "Z", (x, y, z), mat); f = lambda k: [((x + r * .84 * math.cos(a) * math.cos(e), y + r * .84 * math.sin(a) * math.cos(e), z + r * .84 * math.sin(e)), (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e) + .2)) for a, e in ((M.r.uniform(0, 6.283), math.asin(M.r.random())) for _ in range(k))]
    tufts(M, f(n), size, mat, 1.)
    if flower is not None: tufts(M, f(nf), size * .8, flower, 1.7)


# ================================================================== 1 the tall gate
def gate(c, open=1.):
    haze(900, (.80, .60, .46)); st = dict(exp=.30, max_open=84., boys=(-.35, 8.2, 0), court=(0, 16, 0), outside=(0, -8, 0), cam=((3.6, 24.5, 1.15), (-.5, 0, 6.1), 25))
    az, el = 264, 13; world([(0., (1., .70, .40)), (.12, (.86, .68, .52)), (.35, (.40, .48, .60)), (1., (.16, .25, .42))], .30, (az, el, (3.2, 1.7, .7), 40)); sun(az, el, (1., .70, .40), 9.)
    pale, warm, dark = stone("gate_stone", (.50, .46, .40), 1.25, .5, tint=.13, dirt=.8, damp=1.8, wobble=.04), stone("gate_warm", (.44, .27, .18), 3., 3., dirt=.4), stone("gate_grey", (.26, .25, .24), 3., 3., dirt=.4); tim, lead, iron, gold = wood("eave_wood", (.17, .085, .045)), plain("lead", (.22, .24, .26), .5, .3, .7), plain("gate_iron", (.06, .055, .05), .45, .3, 8., metallic=.8), plain("gilt", (.75, .48, .14), .28, .1, metallic=1.)
    M = G(1); hole = (0, 5., 0, 5., 9.)
    M.at((0, 0, 0)); wall(M, -9, 9, 0, 14, 0, 1.2, [hole]); wall(M, -9, 9, 0, 14, 4.8, 6., [(0, 6., 0, 5.3, 9.8)])
    for s in (-1, 1): M.box(min(s * 3.3, s * 9), max(s * 3.3, s * 9), 1.2, 4.8, 0, 14)
    M.box(-3.3, 3.3, 1.2, 4.8, 10.2, 10.6, bottom=True); M.make("gatehouse", [pale], c)
    D = G(2)
    for rot, w, sp, ap, y in ((0, 5., 5., 9., 0), (180, 6., 5.3, 9.8, -6.)):                       # both faces: arch stones, frame, corner shafts, niches, brackets
        D.at((0, 0, 0), rot); voussoirs(D, w, sp, ap, .62, y - .14, y + .5, (0, 1), step=.5, jamb=.8); o = w / 2 + 1.35; top = ap + 1.65
        for s in (-1, 1): D.box(min(s * o, s * (o + .34)), max(s * o, s * (o + .34)), y - .26, y + .1, 0, top, 0, bottom=True); D.box(min(s * (o + .34), s * (o + .60)), max(s * (o + .34), s * (o + .60)), y - .13, y + .1, 0, top + .26, 2, bottom=True); D.lathe([(.17, 0), (.17, .3), (.11, .42), (.11, sp - .5), (.18, sp - .3), (.18, sp)], 10, "Z", (s * (w / 2 + .86), y - .2, .0), 2)
        D.box(-o - .34, o + .34, y - .26, y + .1, top, top + .34, 0, bottom=True); D.box(-o - .6, o + .6, y - .13, y + .1, top + .34, top + .6, 2, bottom=True); [D.box(*sorted((q * (w / 2 + .02), q * 9.15)), y - .16, y + .2, 0, .8, 2) for q in (-1, 1)]
        for s in (-1, 1):
            nx = s * 6.9; voussoirs(D, 1.5, 3.4, 4.7, .3, y - .1, y + .1, (0, 1), nx, step=.34, jamb=1.0); D.poly(([(nx - .75, 1.)] + [(nx + .75, 1.)] + arch(1.5, 3.4, 4.7, 8, nx)[::-1]), y - .02, y + .05, 3)
        for r in range(3):                                                                            # stalactite cornice, three rows
            for i in range(37):
                x = -9 + (i + .5 * (r % 2)) * .5; z = 12.8 + r * .4; d = .16 + r * .2; D.face([(x - .25, y, z), (x, y - d * .4, z - .32), (x + .25, y, z)][::-1], 0) if 0 else None; q = [(x - .25, y - d, z + .4), (x + .25, y - d, z + .4), (x + .25, y - d + .05, z + .15), (x, y - d + .12, z - .1), (x - .25, y - d + .05, z + .15)]; D.face([q[4], q[3], q[2], q[1], q[0]], r % 2 * 0); D.face([q[4], q[3], (x, y + .02, z - .3), (x - .25, y + .02, z)][::-1], 0); D.face([q[3], q[2], (x + .25, y + .02, z), (x, y + .02, z - .3)][::-1], 0)
    D.at(); D.make("gate_dressings", [stone("gate_pale", (.58, .52, .43), 3., 3., dirt=.4), warm, dark, plain("niche", (.10, .085, .07))], c, .018)
    E = G(3); ov = 2.3                                                                                 # wide timber eaves, lead roof, gilt finial
    E.box(-9 - ov, 9 + ov, -ov, 6 + ov, 14.25, 14.45, 0, bottom=True); E.prism([(-9 - ov, -ov), (9 + ov, -ov), (9 + ov, 6 + ov), (-9 - ov, 6 + ov)], 14.45, 14.62, 1)
    for i in range(46): x = -9 - ov + .25 + i * (18 + 2 * ov - .5) / 45; E.beam((x, -ov + .1, 14.18), (x, 6 + ov - .1, 14.18), .13, .18, 0)
    for s in (-1, 1): E.beam((-11, 3 + s * 4.6, 14.02), (11, 3 + s * 4.6, 14.02), .2, .2, 0)
    a, b = [(-11.3, -2.3), (11.3, -2.3), (11.3, 8.3), (-11.3, 8.3)], [(-4.6, 3), (4.6, 3)]; z0, z1 = 14.62, 18.4; q = [(*p, z0) for p in a]; t0, t1 = (*b[0], z1), (*b[1], z1)
    E.face([q[0], q[1], t1, t0], 1); E.face([q[1], q[2], t1], 1); E.face([q[2], q[3], t0, t1], 1); E.face([q[3], q[0], t0], 1)
    for i in range(-9, 10): E.beam((i * 1.2, -2.3, 14.66), (max(-4.6, min(4.6, i * 1.2)), 3, 18.42), .07, .07, 1); E.beam((i * 1.2, 8.3, 14.66), (max(-4.6, min(4.6, i * 1.2)), 3, 18.42), .07, .07, 1)
    for x in (-4.6, 4.6): E.lathe([(.3, 0), (.12, .2), (.09, .5), (.26, .75), (.09, 1.), (.17, 1.2), (.05, 1.4), (.03, 2.1), (0, 2.2)], 12, "Z", (x, 3, 18.35), 2)
    E.make("gate_roof", [tim, lead, gold], c)
    W = G(4)
    for s in (-1, 1): W.box(min(s * 9, s * 70), max(s * 9, s * 70), 2., 3.6, 0, 7.2); W.prism([(min(s * 9, s * 70), 1.7), (max(s * 9, s * 70), 1.7), (max(s * 9, s * 70), 3.9), (min(s * 9, s * 70), 3.9)], 7.2, 7.9, 1, scale_top=.98)
    W.make("court_wall", [pale, lead], c); F = G(5); F.box(-80, 80, 3, 90, -.5, 0); F.make("court_floor", [slabs("court_slabs", (.34, .29, .23), 1.1, (.38, .75))], c); F = G(5); F.box(-300, 300, -400, 3, -.52, -.02); F.make("road_out", [kit.mat_ground("gate_ground", (.13, .12, .05), (.32, .23, .14), .42)], c)
    tr = G(6)
    for x, y, h in ((-12.5, -2.5, 15), (-15.5, -4, 18), (-19.5, -3, 14), (12.8, -3, 17), (16.6, -2.5, 13.5), (21, -4, 17), (-26, -4, 16), (27, -3, 15)): cypress(tr, x, y, 0, h, n=700, size=.55)
    for x, y, h in ((-13, -40, 9), (-7.5, -75, 10), (5.4, -60, 11), (13, -38, 10)): cypress(tr, x, y, 0, h, n=200, size=.6)
    tr.make("cypresses", [plain("cypress", (.022, .040, .018), .9, .5, 1.5), wood("bark", (.10, .07, .05))], c, smooth=180)
    st["leaves"] = [(leaf(c, f"leaf{s}", 4.96, 5., 8.98, s, [wood("gate_wood", (.15, .075, .035)), iron], (s * 2.48, 1.32, 0), .16), s) for s in (-1, 1)]; prop("gate_open", 1); swing(st, [(1, open)])
    lamp("AREA", (0, 26, 16), (.55, .68, 1.), 420, (0, 5, 4), 20, shadow=False, spec=0., name="court_sky"); shaft((0, 1.2, 3.7), (2.5, 0, 0), (0, 0, 3.7), -direction(az, el), 30, (1., .62, .30), .030, "gate_open"); return st


# ================================================================== 2 the corridor and the carved screen
def star_screen(M, x0, x1, z0, z1, cell=.42, bar=.034, depth=.07, mat=0):
    """Pierced screen of eight-pointed stars: solid bars, so a lamp behind it draws the same stars on the floor."""
    nx, nz = round((x1 - x0) / cell), round((z1 - z0) / cell); k = (x1 - x0) / nx
    for i in range(nx):
        for j in range(nz):
            cx, cz = x0 + (i + .5) * k, z0 + (j + .5) * k; P = [(cx + .5 * k * math.cos(R(45 * a)), cz + .5 * k * math.sin(R(45 * a))) for a in range(8)]
            for a in range(8): p, q = P[a], P[(a + 3) % 8]; M.beam((p[0], M.r.uniform(-.004, .004), p[1]), (q[0], 0, q[1]), depth, bar, mat, up=(p[1] - q[1], 0, q[0] - p[0]))
            for a in (1, 3, 5, 7): p = P[a]; M.beam((p[0], 0, p[1]), (cx + .707 * k * math.cos(R(45 * a)), 0, cz + .707 * k * math.sin(R(45 * a))), depth, bar, mat, up=(1, 0, 1))
    for i in range(nx + 1):
        for j in range(nz + 1): M.lathe([(0, -.05), (.035, -.04), (.035, .04), (0, .05)], 8, "Y", (x0 + i * k, 0, z0 + j * k), mat)


def corridor(c):
    haze(70, (.10, .055, .035)); L = 14.; st = dict(exp=.60, boy=(.38, 12.55, 0), screen=(0, L, 1.6), behind=(0, 17.5, 0), cam=((-.80, 3.95, 1.0), (.10, L, 1.78), 27))
    world([(0., (.10, .13, .22)), (1., (.10, .13, .22))], .10); tile = painted("tiles", tile_art(), .22, .15, size=(.48, .48 * 2 / math.sqrt(3) * 1.0), worn=.25)
    pl, st_, tim = plaster("cor_plaster", (.50, .40, .29), .02, .5), stone("cor_stone", (.46, .39, .30), .55, .34, dirt=.5), wood("cor_wood", (.16, .08, .04), .5)
    M = G(1); q = 1.8
    for s in (-1, 1):                                                                                 # side walls with a niche in every bay
        for b in range(4):
            M.at((s * q, 1.75 + 3.5 * b, 0), -90 * s); wall(M, -1.75, 1.75, 1.32, 4.4, 0, .35, [(0, .95, 1.75, 2.5, 3.15)] if b else [], 0); M.face([(-1.75, .33, 1.3), (1.75, .33, 1.3), (1.75, .33, 4.), (-1.75, .33, 4.)], 0)
            M.face([(-1.75, -.02, 0), (1.75, -.02, 0), (1.75, -.02, 1.26), (-1.75, -.02, 1.26)], 1); M.box(-1.75, 1.75, -.06, .1, 1.26, 1.34, 2, bottom=True); M.box(-1.75, 1.75, -.05, .05, 0, .10, 2)
            if b: voussoirs(M, .95, 2.5, 3.15, .12, -.04, .1, (2, 2), step=.2, jamb=1.75); M.box(-.62, .62, -.12, .3, 1.67, 1.75, 2, bottom=True); M.lathe([(0, 0), (.09, 0), (.05, .03), (.14, .16), (.12, .28), (.045, .38), (.075, .48)], 14, "Z", (.05 * b, .14, 1.75), 4)
    M.at()
    for y in (3.5, 7., 10.5): voussoirs(M, 2.95, 2.1, 4.1, .32, y - .22, y + .22, (2, 2), step=.36, jamb=0.); wall(M, -1.8, 1.8, 0, 4.4, y - .16, y + .16, [(0, 3.05, 0, 2.1, 4.15)], 0)
    wall(M, -1.8, 1.8, 0, 4.4, L, L + .45, [(0, 2.9, 0, 2.05, 3.98)], 0, 2); voussoirs(M, 2.9, 2.05, 3.98, .2, L - .07, L + .1, (2, 2), step=.3, jamb=0.)
    M.make("corridor", [pl, tile, st_, tim, plain("jar", (.10, .20, .24), .25, .3, 5.)], c, .006); C = G(2)
    for i in range(29): y = i * .5; C.beam((-1.9, y, 4.34), (1.9, y, 4.34), .13, .16, 0)
    C.box(-1.9, 1.9, -3, L + .4, 4.42, 4.5, 0, bottom=True); C.make("ceiling", [tim], c, .008); W = G(3); W.at((0, L + .24, 0)); star_screen(W, -1.47, 1.47, .63, 4.41, .42)
    for x in (-1.45, -.5, .5, 1.45): W.beam((x, 0, 0), (x, 0, .62), .09, .09, 0)
    for z in (.05, .62): W.beam((-1.5, 0, z), (1.5, 0, z), .10, .09, 0)
    W.box(-1.45, 1.45, -.012, .012, .05, .62, 0)
    for x in (-.97, 0, .97):
        for d in (.30, .20, .10): W.beam((x - d, -.025, .33), (x, -.025, .33 + d * .8), .02, .03, 0, up=(0, 1, 0)); W.beam((x, -.025, .33 + d * .8), (x + d, -.025, .33), .02, .03, 0, up=(0, 1, 0)); W.beam((x + d, -.025, .33), (x, -.025, .33 - d * .8), .02, .03, 0, up=(0, 1, 0)); W.beam((x, -.025, .33 - d * .8), (x - d, -.025, .33), .02, .03, 0, up=(0, 1, 0))
    W.make("screen", [wood("screen_wood", (.13, .06, .03), .45)], c); F = G(4); F.box(-2, 2, -3, L + 9, -.2, 0); F.make("cor_floor", [slabs("cor_slabs", (.36, .30, .23), .6, (.18, .45))], c)
    U = G(5); U.face([(-.72, 1.2, .012), (.72, 1.2, .012), (.72, 11.4, .012), (-.72, 11.4, .012)], 0, [(0, 0), (1.44, 0), (1.44, 10.2), (0, 10.2)]); U.make("runner", [painted("runner", rug_art(256, 454, seed=4), .95, .5, 220., (1.44, 2.55), .3)], c)
    m, n = kit._start("lit_room"); m["noair"] = 1; pos = n("ShaderNodeNewGeometry").outputs["Position"]; s = n("ShaderNodeSeparateXYZ", i0=pos).outputs; r = n("ShaderNodeVectorMath", props={"operation": "DISTANCE"}, i0=n("ShaderNodeVectorMath", props={"operation": "MULTIPLY"}, i0=pos, i1=(1, 0, 1)).outputs[0], i1=(.5, 0, 2.3)).outputs["Value"]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=n.mix(n.ramp(r, .2, 2.8), (1., .62, .27, 1), (.75, .24, .06, 1)), Strength=n("ShaderNodeMapRange", i0=r, i1=0., i2=3.6, i3=3.4, i4=.45).outputs[0]).outputs[0])
    B = G(6); B.face([(-5, L + 7.5, -.5), (5, L + 7.5, -.5), (5, L + 7.5, 6), (-5, L + 7.5, 6)]); o = B.make("lit_room", [m], c); o.visible_shadow = False
    lamp("SPOT", (.55, L + 6., 3.9), (1., .60, .28), 5200, (0, 7.5, .2), .022, 62, .3); lamp("POINT", (0, L - .8, 2.2), (1., .52, .22), 45, size=.6, shadow=False, spec=0., name="spill", reach=9.); lamp("AREA", (0, -1, 3.6), (.40, .55, 1.), 26, (0, 7, 1), 2.4, shadow=False, spec=.3, name="moon_fill")
    d = V((0, 7.5, .2)) - V((.55, L + 6., 3.9)); shaft((0, L, 2.1), (1.4, 0, 0), (0, 0, 1.6), d, 9., (1., .50, .20), .030, fade=1.); return st


# ================================================================== 3 Vlad's hall
def chair(M, x, y, z, h, mat=0, cloth=1, r=None):
    """A lord's box chair with arms; faces heading h."""
    M.at((x, y, z), h - 90)                                                                           # local +Y is the front
    for sx in (-.27, .27): M.beam((sx, .24, 0), (sx, .24, .70), .06, .06, mat); M.beam((sx, -.24, 0), (sx, -.29, 1.16), .06, .06, mat); M.beam((sx, -.26, .70), (sx, .29, .72), .07, .05, mat); M.beam((sx, -.24, .14), (sx, .24, .14), .035, .05, mat)
    for i in range(4): M.beam((-.29, -.18 + i * .135, .41), (.29, -.18 + i * .135, .41), .125, .035, mat)
    for i in range(4): u = -.18 + i * .12; M.beam((u, -.25, .48), (u, -.285, 1.06), .10, .022, mat, up=(0, 1, 0))
    M.beam((-.31, -.29, 1.12), (.31, -.29, 1.12), .05, .12, mat); M.beam((-.27, .24, .345), (.27, .24, .345), .03, .09, mat); M.box(-.23, .23, -.19, .21, .428, .465, cloth, bottom=True); M.at()


def throne(M, x, y, z, mat=0, cloth=1, gilt=2):
    """The prince's chair: low open back, so that his head, shoulders and robe show from behind, arms, footstool. Faces -Y. Seat at z + .47."""
    M.at((x, y, z), 180)
    for s in (-.40, .40): M.beam((s, .32, 0), (s, .32, .82), .09, .09, mat); M.beam((s, -.32, 0), (s, -.36, .98), .09, .09, mat); M.beam((s, -.34, .80), (s, .40, .82), .11, .07, mat); M.ball((s, .40, .84), .045, mat); M.box(s - .02, s + .02, -.3, .3, .12, .40, mat)
    M.box(-.38, .38, -.33, .33, .34, .41, mat, bottom=True); M.box(-.34, .34, -.28, .31, .41, .47, cloth, bottom=True); M.box(-.37, .37, .28, .32, .06, .36, mat)
    M.beam((-.38, -.35, .60), (.38, -.35, .60), .05, .07, mat); M.beam((-.42, -.36, .90), (.42, -.36, .90), .07, .10, mat); [M.beam((x, -.35, .62), (x, -.36, .87), .028, .028, mat) for x in (-.27, -.135, 0, .135, .27)]
    for k in range(9): M.ball((-.30 + k * .075, .335, .27), .017, gilt, 8)
    M.box(-.30, .30, .55, .85, 0, .14, mat); M.at()


def hall(c, light="candles"):
    AZ, EL = {"day": (196, 36), "shaft": (188, 28), "dawn": (190, 17), "candles": (200, 40)}[light]; haze(*{"candles": (75, (.050, .032, .026)), "day": (60, (.13, .15, .18)), "shaft": (90, (.022, .026, .034)), "dawn": (110, (.30, .19, .11))}[light])
    st = dict(exp=dict(candles=.45, shaft=1.05, day=1.0, dawn=.45)[light], prince=(0, 19.95, .36), prince_heading=-90, envoy=(.2, 16.9, 0), door=(0, .3, 0), windows=[(-4.5, y, 2.9) for y in (4., 8.5, 13., 17.5)], cam=dict(shaft=((2.9, 5.2, 1.7), (-.6, 9.6, .95), 32), candles=((-2.3, 1.7, 1.75), (.3, 14, 1.5), 27), day=((2.9, 3.2, 2.5), (-.9, 15.5, 1.1), 26), dawn=((.95, 23.6, 2.05), (-.55, 14, 1.45), 32))[light])
    st["chairs"] = [(s * 1.12, 5.6 + 1.76 * i, 0, 180 if s > 0 else 0) for i in range(6) for s in (-1, 1)]; world([(0., (.10, .13, .20)), (1., (.10, .13, .20))], dict(candles=.05, shaft=.26, day=.30, dawn=.22)[light])
    rub, lime, oak, dark = stone("hall_stone", (.33, .29, .24), .62, .30, .018, dirt=.6, damp=.8, wobble=.07), plaster("hall_plaster", (.55, .47, .36), .05, .6), wood("oak", (.21, .12, .06), .55), wood("roof_oak", (.12, .07, .04), .7); iron = plain("iron", (.05, .046, .042), .5, .3, 9., metallic=.7)
    M = G(1); H = 5.0; dado = 1.5
    for s in (-1, 1):
        holes = [(s * (y - 11), .95, 2.2, 3.35, 4.05) for y in (4., 8.5, 13., 17.5)] if s < 0 else []; M.at((s * 4.5, 11, 0), -90 * s); wall(M, -11, 11, 0, H, 0, .95, holes, 1, 1, .32); M.box(-11, 11, -.10, .3, 0, dado, 0); M.box(-11, 11, -.15, .1, dado, dado + .10, 0, bottom=True)
    M.at(); M.make("hall_sides", [rub, lime, oak], c, .012); M = G(1); M.at((0, 22, 0)); gable = [(-4.5, 0), (4.5, 0), (4.5, 5.64), (0, 8.98), (-4.5, 5.64)]; M.poly(gable, 0, .8, 1); e = M.make("hall_end", [rub, plaster("hall_plaster_plain", (.55, .47, .36), .05, .6, cracks=0.), oak], c, .012); st["end_wall"] = e; M = G(1); M.at((0, 0, 0)); M.poly(gable, -.8, 0, 1); M.box(-1.05, 1.05, -.02, .05, 0, 2.6, 2)
    M.make("hall_walls", [rub, lime, oak], c, .012); st["wall_y"] = 22.; F = G(2); F.box(-5, 5, -1, 23, -.3, 0); F.make("hall_floor", [slabs("hall_slabs", (.27, .23, .19), .75, (.28, .6))], c)
    B = G(3)                                                                                           # roof: tie beams, king posts, braces, rafters, boards
    for i in range(6):
        y = 1.8 + i * 3.7; B.beam((-4.7, y, H), (4.7, y, H), .30, .36); B.beam((0, y, H + .1), (0, y, 8.5), .24, .24)
        for s in (-1, 1): B.beam((s * 4.75, y, H + .05), (0, y, 8.62), .22, .26); B.beam((0, y, 5.9), (s * 2.3, y, 6.85), .15, .17); B.beam((s * 4.45, y, 3.7), (s * 3.2, y, H - .1), .20, .20); B.box(min(s * 4.52, s * 4.2), max(s * 4.52, s * 4.2), y - .14, y + .14, 3.42, 3.72, 0, bottom=True)
    for i in range(32): y = .3 + i * .7; [B.beam((s * 4.9, y, H + .22), (0, y, 8.86), .10, .13) for s in (-1, 1)]
    for s in (-1, 1): B.beam((s * 4.35, -.1, H + .1), (s * 4.35, 22.1, H + .1), .24, .2); B.beam((s * 2.4, 0, 7.03), (s * 2.4, 22, 7.03), .16, .18); [B.beam((s * (5.05 - .30 * k), -.5, H + .25 + .223 * k), (s * (5.05 - .30 * k), 22.5, H + .25 + .223 * k), .46, .03, up=(s * .6, 0, .8)) for k in range(17)]
    B.beam((0, -.2, 8.78), (0, 22.2, 8.78), .18, .26); B.make("hall_roof", [dark], c, .015)
    D = G(4); D.box(-3.4, 3.4, 18.9, 22, 0, .36, 0); D.box(-2.8, 2.8, 18.4, 18.9, 0, .18, 0); D.make("dais", [stone("dais_stone", (.32, .28, .23), 1.1, .5, dirt=.5)], c, .02); K = G(5)
    for i in range(3): K.beam((-.43 + .43 * i, 4.5, .715), (-.43 + .43 * i, 15.5, .715), .42, .055)
    for y in (5.1, 8.4, 11.6, 14.9):
        for s in (-1, 1): K.beam((s * .42, y, 0), (s * .30, y, .69), .11, .13)
        K.beam((-.52, y, .64), (.52, y, .64), .12, .10); K.beam((-.36, y, .22), (.36, y, .22), .07, .09)
    K.beam((0, 5.1, .22), (0, 14.9, .22), .09, .11)
    for x, y, z, h in st["chairs"]: chair(K, x + K.r.uniform(-.03, .05), y + K.r.uniform(-.05, .05), z, h + K.r.uniform(-5, 5))
    K.make("table_and_chairs", [oak, plain("seat_wool", (.12, .035, .03), .95, .35, 6.)], c, .008); P = G(6); throne(P, *st["prince"]); P.make("princes_chair", [wood("throne_wood", (.13, .065, .035), .45), plain("throne_cloth", (.24, .025, .022), .9, .3, 5.), plain("gilt", (.75, .48, .14), .28, .1, metallic=1.)], c, .008)
    r = G(7); r.face([(-1.5, 16.0, .012), (1.5, 16.0, .012), (1.5, 18.35, .012), (-1.5, 18.35, .012)][0:4], 0, [(0, 0), (0, 3.), (2.35, 3.), (2.35, 0)]); r.make("rug", [painted("hall_rug", rug_art(256, 327, seed=7), .95, .5, 220., (2.35, 3.), .4)], c)
    X, Fl = G(8), G(9); on = light in ("candles", "dawn"); rr = random.Random(4)                                      # table things: iron candlesticks, bowls, jugs, bread, cups
    for i, y in enumerate((5.4, 7.6, 9.8, 12.0, 14.2)):
        x = rr.uniform(-.08, .08); X.lathe([(.12, 0), (.11, .012), (.02, .03), (.014, .26), (.03, .28), (.05, .285), (.05, .295), (0, .295)], 12, "Z", (x, y, .745), 1); X.beam((x - .15, y, .745 + .22), (x + .15, y, .745 + .22), .014, .014, 1)
        for d, h in ((0, .295), (-.15, .23), (.15, .23)): candle(X, Fl, (x + d, y, .745 + h), rr.uniform(.09, .19), on)
        X.lathe([(.05, 0), (.13, .05), (.15, .07), (.14, .07), (.05, .02), (0, .02)], 16, "Z", (rr.uniform(-.3, .3), y + .62, .745), 2); X.lathe([(.06, 0), (.10, .08), (.10, .16), (.045, .24), (.06, .29), (.05, .29), (0, .2)], 14, "Z", (rr.uniform(-.25, .25), y + 1.15, .745), 3)
    for x, y, z, h in st["chairs"]: X.lathe([(.03, 0), (.038, .09), (.032, .09), (0, .015)], 10, "Z", (x * .36, y + .17, .745), 1); X.lathe([(0, 0), (.115, 0), (.125, .015), (0, .012)], 14, "Z", (x * .38, y - .08, .745), 4)
    for y in (7.35, 14.75):                                                                            # two iron rings of candles
        for k in range(24): a, b = R(15 * k), R(15 * k + 15); X.beam((.75 * math.cos(a), y + .75 * math.sin(a), 3.35), (.75 * math.cos(b), y + .75 * math.sin(b), 3.35), .05, .035, 1)
        for k in range(3): X.beam((.75 * math.cos(R(120 * k)), y + .75 * math.sin(R(120 * k)), 3.35), (0, y, 4.5), .012, .012, 1)
        X.beam((0, y, 4.5), (0, y, 5.0), .014, .014, 1); [candle(X, Fl, (.75 * math.cos(R(45 * k)), y + .75 * math.sin(R(45 * k)), 3.37), .12, on, .016) for k in range(8)]
    for s in (-1, 1): X.lathe([(.22, 0), (.20, .03), (.03, .06), (.022, 1.35), (.09, 1.38), (.09, 1.41), (0, 1.41)], 12, "Z", (s * 1.75, 19.6, .36), 1); [candle(X, Fl, (s * 1.75 + d, 19.6, 1.77), .20, on, .018) for d in (-.05, .05)]
    X.make("table_things", [plain("wax", (.62, .50, .30), .5, .1, glow=.25 if on else 0.), iron, plain("clay", (.26, .12, .07), .7, .3, 8.), plain("jug", (.16, .13, .09), .4, .3, 6.), wood("trencher", (.30, .19, .10))], c, smooth=50)
    if on: Fl.make("flames", [flame_mat()], c, smooth=80)
    Q = G(10); glass = emit("hall_glass", dict(candles=(.05, .085, .17), day=(.62, .74, .95), shaft=(.62, .74, .95), dawn=(1., .62, .30))[light], dict(candles=.5, day=1.5, shaft=1.3, dawn=2.2)[light]); W2 = G(11)
    for y in ((8.5,) if light == "shaft" else (4., 8.5, 13., 17.5)): Q.at((-5.40, y, 0), 90); Q.face([(-.5, 0, 2.1), (.5, 0, 2.1), (.5, 0, 4.1), (-.5, 0, 4.1)]); W2.at((-5.34, y, 0), 90); [W2.beam((x, 0, 2.15), (x, 0, 4.1), .02, .02, 0) for x in (-.24, 0, .24)]; [W2.beam((-.5, 0, z), (.5, 0, z), .02, .02, 0) for z in (2.55, 2.95, 3.35, 3.75)]
    q = Q.make("hall_glass", [glass], c); q.visible_shadow = False; W2.make("leading", [iron], c)
    if light == "shaft":                                                                               # the other windows are shuttered: one beam only
        Z = G(12); [Z.box(-5.36, -5.28, y - .6, y + .6, 2., 4.2, 0, bottom=True) for y in (4., 13., 17.5)]; Z.box(-4.58, -4.38, -.08, .12, 0., 5.2, 0, bottom=True); Z.make("shutters", [dark], c)
    col = dict(day=(.72, .84, 1.), shaft=(.74, .86, 1.), dawn=(1., .62, .30)).get(light)
    if light == "candles":
        k = lamp("POINT", (.15, 9.8, 1.75), (1., .58, .27), 210, size=.10, name="candle_key"); flicker(k, .05)
        for y, e in ((5.6, 38), (14.0, 60)): flicker(lamp("POINT", (0, y, 1.7), (1., .52, .21), e, size=.2, shadow=False, reach=8., name="candle"), .07)
        for s in (-1, 1): flicker(lamp("POINT", (s * 1.75, 19.5, 2.25), (1., .52, .21), 34, size=.2, shadow=False, reach=7., name="candle_dais"), .07)
        for y in (7.35, 14.75): lamp("POINT", (0, y, 3.75), (1., .50, .20), 60, size=.4, shadow=False, reach=9., name="ring", spec=.2)
        halo((0, 9.8, 1.25), .55, (1., .42, .13), .16); halo((0, 7.35, 3.5), .6, (1., .42, .13), .09); halo((0, 19.6, 2.1), .7, (1., .42, .13), .05); halo((0, 14.75, 3.5), .6, (1., .42, .13), .08)
    else:
        sun(AZ, EL, col, dict(day=13., shaft=26., dawn=11.)[light]); d = -direction(AZ, EL)
        for y in ((8.5,) if light == "shaft" else (4., 8.5, 13., 17.5)): shaft((-5.2, y, 3.05), (0, .47, 0), (0, 0, .92), d, dict(day=8., shaft=7.5, dawn=11.)[light], col, dict(day=.085, shaft=.075, dawn=.055)[light], fade=.7)
        lamp("AREA", (-4.0, 11, 3.2), col, 42 if light == "shaft" else 200, (2, 11, .8), 6, shadow=False, spec=.1, name="window_fill")
        if light == "dawn": [lamp("POINT", (s * 1.75, 19.5, 2.25), (1., .52, .21), 14, size=.2, shadow=False, reach=6., name="candle_dais") for s in (-1, 1)]
    return st


# ================================================================== 4 palace window and garden
def window(c):
    haze(420, (.72, .80, .88)); st = dict(exp=-.10, radu=(.62, -1.25, 0), cam=((-1.25, -6.6, 1.85), (.10, 0, 1.72), 31)); AZ, EL = 60, 38
    world([(0., (.46, .42, .38)), (1., (.44, .42, .40))], .30); dome(c, [(0., (.80, .86, .90)), (.10, (.62, .76, .90)), (.45, (.26, .48, .80)), (1., (.14, .32, .66))], 500, 1.25); sun(AZ, EL, (1., .90, .74), 9.)
    pl, stn, wal = plaster("win_plaster", (.68, .57, .44), .02, .14, cracks=0.), stone("win_stone", (.62, .56, .47), 3., 3., dirt=.3), wood("walnut", (.17, .085, .04), .45); tile = painted("tiles", tile_art(), .22, .15, size=(.48, .48 * 2 / math.sqrt(3)), worn=.2)
    M = G(1); wall(M, -3.2, 3.2, 0, 4.9, 0, .75, [(0, 2.3, .42, 2.55, 3.95), (-2.35, .75, 2.75, 3.3, 3.85), (2.35, .75, 2.75, 3.3, 3.85)], 0, 1); voussoirs(M, 2.3, 2.55, 3.95, .24, -.07, .1, (1, 1), step=.34, jamb=.42); M.box(-1.45, 1.45, -.16, .8, .34, .42, 1, bottom=True)
    for x in (-2.35, 2.35): voussoirs(M, .75, 3.3, 3.85, .10, -.05, .1, (1, 1), x, step=.2, jamb=2.75)
    for s in (-1, 1): M.at((s * 3.2, -3.5, 0), -90 * s); wall(M, -3.5, 3.5, 0, 4.9, 0, .4, [(0, 1.3, 1.1, 2.5, 3.3)], 0); M.face([(-3.4, .38, 1), (3.4, .38, 1), (3.4, .38, 3.6), (-3.4, .38, 3.6)], 0); M.face([(-3.5, -.02, 0), (3.5, -.02, 0), (3.5, -.02, 1.05), (-3.5, -.02, 1.05)], 2); M.box(-3.5, 3.5, -.06, .1, 1.05, 1.13, 1, bottom=True)
    M.at(); [M.face([(a, -.02, 0), (b, -.02, 0), (b, -.02, 2.2 * .5), (a, -.02, 1.1)], 2) for a, b in ((-3.2, -1.62), (1.62, 3.2))]; M.box(-3.2, 3.2, -7.4, -7., 0, 4.9, 0); M.make("room", [pl, stn, tile], c, .008)
    C = G(2); C.box(-3.4, 3.4, -7.2, .3, 4.86, 4.95, 0, bottom=True); [C.beam((-3.3, -6.9 + .55 * i, 4.78), (3.3, -6.9 + .55 * i, 4.78), .14, .17, 0) for i in range(13)]
    for s in (-1, 1):                                                                                  # folded shutters with raised panels
        for k, a in ((0, 0),):
            C.at((s * 1.17, .06, .44), 90 + s * 22); y = s * .0; C.box(-.98, -.02, -.02 + y, .02 + y, 0, 2.08, 0, bottom=True)
            for z0, z1 in ((.10, .62), (.72, 1.36), (1.46, 1.98)):
                for q in (-1, 1): C.box(-.88, -.12, q * .028 - .012, q * .028 + .012, z0, z1, 0, bottom=True); C.box(-.76, -.24, q * .042 - .01, q * .042 + .01, z0 + .1, z1 - .1, 0, bottom=True)
    C.at(); C.beam((-1.2, .42, 2.5), (1.2, .42, 2.5), .10, .10, 0); [C.beam((x, .42, 2.5), (x, .42, 3.95), .05, .05, 0) for x in (-.4, .4)]; [C.beam((x, .42, .42), (x, .42, 2.5), .035, .035, 0) for x in (-1.12, 1.12)]
    C.make("window_wood", [wal], c, .006); g = G(3); r = random.Random(2)                                 # small coloured panes in the arch head
    P = [p for p in arch(2.3, 2.55, 3.95, 9)]
    for i in range(12):
        for j in range(8):
            x, z = -1.1 + i * .2, 2.66 + j * .18; hw = next((abs(p[0]) for p in P if p[1] >= z + .07), 0)
            if abs(x) + .08 < hw: g.poly([(x + .082 * math.cos(R(60 * k)), z + .082 * math.sin(R(60 * k))) for k in range(6)], .41, .43, r.choice((0, 0, 1, 2, 3)))
    for x0 in (-2.35, 2.35):
        for i in range(4):
            for j in range(6):
                x, z = x0 - .27 + i * .18, 2.86 + j * .165
                if z < 3.35 or abs(x - x0) < (3.85 - z) * .55: g.poly([(x + .075 * math.cos(R(60 * k)), z + .075 * math.sin(R(60 * k))) for k in range(6)], .30, .32, r.choice((0, 1, 2, 3)))
    o = g.make("coloured_glass", [emit("gl_a", (.86, .78, .58), .95), emit("gl_b", (.62, .36, .20), .75), emit("gl_c", (.34, .46, .52), .75), emit("gl_d", (.44, .54, .40), .75)], c); o.visible_shadow = False; g = G(3)
    for x0, y, w, sp, ap in ((0, .44, 2.3, 2.5, 3.95), (-2.35, .33, .75, 2.75, 3.85), (2.35, .33, .75, 2.75, 3.85)): g.poly([(x0 - w / 2, sp), (x0 + w / 2, sp)] + arch(w, max(sp, 2.55 if w > 1 else 3.3), ap, 9, x0)[::-1], y, y + .02, 0)
    g.make("stucco", [plain("stucco", (.30, .26, .21), .9)], c)
    F = G(4); F.box(-3.4, 3.4, -7.2, .1, -.2, 0); F.make("win_floor", [slabs("win_slabs", (.42, .36, .28), .7, (.20, .5))], c); U = G(5); U.face([(-1.35, -5.6, .012), (1.35, -5.6, .012), (1.35, -.75, .012), (-1.35, -.75, .012)], 0, [(0, 0), (2.7, 0), (2.7, 4.85), (0, 4.85)]); U.make("window_rug", [painted("win_rug", rug_art(256, 460, seed=9), .95, .5, 240., (2.7, 4.85), .25)], c)
    Z = G(6)                                                                                           # low sofa with cushions along both walls
    for s in (-1, 1):
        a, b = sorted((s * 3.15, s * 2.15)); Z.box(a, b, -6.5, -.3, 0, .24, 0); Z.box(a, b, -6.5, -.3, .24, .42, 1, bottom=True)
        for i in range(6): y = -6. + i * 1.0; Z.box(*sorted((s * 3.12, s * 2.86)), y - .40, y + .40, .42, .90, 2 + i % 2, bottom=True)
    Z.make("sofa", [wal, plain("sofa_cloth", (.09, .16, .20), .95, .25, 5.), plain("cushion_a", (.34, .055, .04), .9, .3, 6.), plain("cushion_b", (.42, .28, .10), .85, .3, 6.)], c, .07, 60)
    E = G(7); lawn = -1.0                                                                              # the garden: a long pool, path, cypresses, roses, a small kiosk, hills
    E.box(-120, 120, .7, 260, lawn - .3, lawn, 0); E.box(-3.2, 3.2, 3, 46, lawn - .02, lawn + .03, 1); E.box(-1.5, 1.5, 6, 40, lawn, lawn + .20, 2); E.box(-1.2, 1.2, 6.3, 39.7, lawn, lawn + .215, 3); E.box(-60, 60, 62, 63, lawn, lawn + 4.2, 2); E.box(-60.2, 60.2, 61.8, 63.2, lawn + 4.2, lawn + 4.5, 4)
    E.make("garden", [plain("grass", (.10, .17, .045), .95, .35, 1.2, glow=.14), plain("gravel", (.52, .44, .33), .95, .2, 5., glow=.1), stone("pool_stone", (.60, .55, .46), 1.2, .5, glow=.12), plain("pool", (.03, .09, .10), .04, .2, .6, bump=.05), plain("tile_roof", (.36, .15, .08), .9, .3, 3.)], c); tr = G(8)
    for s in (-1, 1):
        for i in range(8): cypress(tr, s * (4.9 + .1 * (i % 2)), 8 + 5.6 * i, lawn, 7.6 + (i * 37 % 11) * .16, n=420 if i > 2 else 1400, size=.40 if i > 2 else .24)
        for i in range(16): bush(tr, s * (3.75 + tr.r.uniform(-.1, .1)), 4.5 + 2.3 * i, lawn, tr.r.uniform(.50, .72), 0, 420 if i < 6 else 130, .13 if i < 6 else .22, 2 + (i % 3 == 0), 70 if i < 6 else 26)
    for i in range(26): x = tr.r.uniform(-50, 50); bush(tr, x, tr.r.uniform(66, 84), lawn, tr.r.uniform(4, 7.5), 4, 260, 1.5)
    tr.make("planting", [plain("leaf_dark", (.035, .075, .025), .8, .4, 2., glow=.16), wood("bark", (.10, .07, .05)), plain("rose_red", (.55, .04, .05), .8, .2, glow=.3), plain("rose_white", (.80, .68, .62), .8, .1, glow=.3), plain("leaf_far", (.085, .14, .045), .9, .4, .8, glow=.2)], c, smooth=180)
    k = G(9); k.lathe([(3.4, 0), (3.4, .5), (3.2, .5), (0, .5)], 8, "Z", (0, 50, lawn), 0); [k.lathe([(.22, 0), (.15, .15), (.13, 3.1), (.24, 3.4)], 10, "Z", (2.9 * math.cos(R(45 * i + 22.5)), 50 + 2.9 * math.sin(R(45 * i + 22.5)), lawn + .5), 0) for i in range(8)]; k.lathe([(3.1, 3.75), (3.1, 4.3), (4.3, 4.2), (4.3, 4.35), (2.0, 5.7), (.5, 7.4), (.08, 8.), (.2, 8.3), (0, 8.9)], 16, "Z", (0, 50, lawn), 1); k.make("kiosk", [stone("pool_stone", (.60, .55, .46), 1.2, .5), plain("kiosk_lead", (.30, .34, .38), .5, .2, glow=.1)], c)
    terrain(c, "hills", lambda x, y: -6 + (y - 120) * .16 * (.75 + .5 * noise.noise(V((x * .006, y * .006, 1.)))) + 9 * noise.noise(V((x * .012, y * .012, 3.))), np.linspace(-420, 420, 60), np.linspace(110, 400, 24), plain("hill", (.17, .21, .11), 1., .3, .05, glow=.18))
    d = -direction(AZ, EL); shaft((0, .5, 1.5), (1.05, 0, 0), (0, 0, 1.05), d, 4.5, (1., .92, .76), .014, fade=.8); lamp("AREA", (0, -.4, 2.4), (.92, .92, .92), 80, (0, -5, 1.), 2.2, shadow=False, spec=.2, name="window_fill"); lamp("AREA", (-1.5, -6.5, 3.4), (1., .78, .56), 70, (.4, -1, 1.1), 2., shadow=False, spec=0., name="room_fill"); return st


# ================================================================== 5 the frozen river
def river(c):
    haze(520, (.50, .34, .36)); AZ, EL = 93, 4.; st = dict(exp=.35, vlad=(-7., 0, 0), hamza=(7., 0, 0), relics=(0, 0, 0), cam=((-3., -34, 1.5), (.6, 0, 2.9), 44))
    world([(0., (.95, .42, .20)), (.05, (.80, .38, .26)), (.14, (.42, .28, .34)), (.34, (.13, .16, .30)), (1., (.035, .06, .16))], .85, (AZ, EL, (2.2, .95, .30), 90)); sun(AZ, EL, (1., .52, .26), 3.4, .02); sun(265, 45, (.40, .55, 1.), .35, shadow=False, name="sky_fill")
    m, n = kit._start("ice"); pos = n("ShaderNodeNewGeometry").outputs["Position"]; w = n("ShaderNodeVectorMath", props={"operation": "MULTIPLY_ADD"}, i0=n("ShaderNodeTexNoise", Vector=pos, Scale=.35, Detail=4.).outputs[1], i1=(2.6, 2.6, 0), i2=pos).outputs[0]
    e = lambda s: n("ShaderNodeTexVoronoi", props={"feature": "DISTANCE_TO_EDGE"}, Vector=w, Scale=s).outputs[0]; big, fine = e(.085), e(.42); cr = n.math("MAXIMUM", n("ShaderNodeMapRange", i0=big, i1=.012, i2=.003).outputs[0], n.math("MULTIPLY", n("ShaderNodeMapRange", i0=fine, i1=.010, i2=.002).outputs[0], .6))
    dr = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=pos, Scale=(.35, 1.3, 1.)).outputs[0], Scale=.16, Detail=8., Roughness=.62).outputs[0]; sn = n.ramp(dr, .50, .57); k = n.mix(n.ramp(dr, .3, .5), (.012, .026, .036, 1), (.050, .085, .10, 1)); k = n.mix(cr, k, (.42, .50, .56, 1)); k = n.mix(sn, k, (.62, .66, .74, 1))
    kit._finish(m, n, k, n.mix(sn, (.13, .13, .13, 1), (.8, .8, .8, 1)), n.math("ADD", n.math("MULTIPLY", sn, .9), n.math("MULTIPLY", dr, .5)), .35, .06); M = G(1); M.box(-700, 700, -90, 260, -1, 0); M.make("ice", [m], c)
    sm = plain("bank_snow", (.55, .59, .68), .8, .15, .8, .3); mud = lambda x, y: noise.fractal(V((x * .05, y * .08, 2.)), 1., 2., 4)
    terrain(c, "far_bank", lambda x, y: -1. + min(1., max(0., (y - 118 - 9 * noise.noise(V((x * .012, 0, 0)))) / 26)) * (5. + 2.2 * mud(x, y)) + max(0, y - 160) * .03, np.linspace(-480, 480, 130), np.linspace(95, 330, 34), sm)
    terrain(c, "near_bank", lambda x, y: -.35 + .5 * max(0., (-24 - y) / 8 + .55 * noise.noise(V((x * .16, y * .2, 5.)))) + .06 * mud(x * 8, y * 8), np.linspace(-34, 34, 100), np.linspace(-46, -17, 50), sm)
    r = random.Random(8); t = G(2)
    def twig(p, d, L, w, k):
        q = p + d * L; t.beam(p, q, w, w, 0, taper=.62)
        if k: [twig(q, (d + V((r.gauss(0, .55), r.gauss(0, .55), r.uniform(-.05, .35)))).normalized(), L * r.uniform(.58, .80), w * .60, k - 1) for _ in range(3)]
    for i in range(46):
        x = r.gauss(-48, 26) if i % 3 else r.uniform(-20, 120); y = r.uniform(146, 176); twig(V((x, y, 1.5)), V((r.gauss(0, .08), 0, 1)).normalized(), r.uniform(3.0, 5.4), .42, 4)
    for i in range(420):
        x = r.gauss(-8.2, .7); y = r.uniform(-26.5, -23.5); h = r.uniform(.9, 2.1); a = V((r.gauss(0, .10), r.gauss(0, .1), 1)); b = V((x, y, -.1)); t.beam(b, b + a * h, .014, .014, 1, taper=.4); h > 1.5 and t.beam(b + a * (h - .02), b + a * (h + .20), .045, .045, 1, taper=.4)
    for i in range(900): x = r.uniform(-140, 140); y = 121 + 9 * noise.noise(V((x * .012, 0, 0))) + r.uniform(-2, 6); t.beam((x, y, -.2), (x + r.gauss(0, .3), y, r.uniform(1.4, 3.)), .09, .09, 1, taper=.3)
    t.make("trees_and_reeds", [plain("bare_wood", (.035, .026, .024), .95), plain("reed", (.22, .145, .07), .95, .3)], c); ch = G(3)
    for i in range(26): x, y = r.gauss(0, 14), r.uniform(-24, 30); s = r.uniform(.2, .8); ch.poly([(x + s * math.cos(a) * r.uniform(.7, 1.2), y + s * math.sin(a) * .7) for a in np.linspace(0, 5.3, 6)], 0, .05, 0) if 0 else ch.prism([(x + s * math.cos(a), y + s * .6 * math.sin(a)) for a in np.linspace(0, 5.2, 6)], 0, r.uniform(.03, .14), 0, scale_top=.9)
    ch.make("ice_blocks", [plain("ice_block", (.22, .33, .40), .15, .2)], c); return st


def relics(c, loc=(0, 0, 0), heading=20.):
    """Hamza's empty saddle lying on the ice with a red robe-cloth half under it. About 1.8 x 1.2 m. No body, no blood."""
    M = G(1); n = 26; V_ = []                                                                          # saddle: a bent seat between two raised arches, flaps, girth, stirrups
    seat = lambda u, v: V((v * (.23 + .05 * abs(u) ** 2), u * .30, .30 + .13 * abs(u) ** 3 * (1. if u > 0 else .75) - .34 * abs(v) ** 2.2))
    for i in range(n):
        for j in range(14): a, b = -1 + 2 * i / n, -1 + 2 * (i + 1) / n; p, q = -1 + 2 * j / 14, -1 + 2 * (j + 1) / 14; M.face([seat(a, p), seat(a, q), seat(b, q), seat(b, p)], 0)
    for u, h in ((1.0, .02), (-1.0, .015)):
        P = [seat(u, v) + V((0, 0, h * (1 - v * v))) for v in np.linspace(-.8, .8, 11)]; [M.beam(a, b, .035, .035, 1) for a, b in zip(P, P[1:])]
    for s in (-1, 1):
        q = [V((s * .24, -.17, .02)), V((s * .24, .17, .02)), V((s * .52, .21, .015)), V((s * .56, -.20, .015))]; M.face(q if s > 0 else q[::-1], 0)
    o = M.make("empty_saddle", [plain("saddle_leather", (.085, .035, .02), .42, .35, 9.), plain("saddle_edge", (.26, .16, .06), .4, .2, metallic=.8), plain("stirrup_iron", (.12, .115, .11), .4, metallic=.8)], c, 0, 60); m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = .018; o.location = V(loc) + V((0, 0, .03)); o.rotation_euler = (0, R(14), R(heading))
    f = lambda x, y: max(.012, .05 + .085 * noise.noise(V((x * 3.2 + y * 1.4, y * 1.3, 2.))) + .05 * noise.noise(V((x * 8, y * 3.5, 4.))) + .26 * math.exp(-((x + .1) ** 2 + (y - .12) ** 2) / .06)); xs, ys = np.linspace(-1.15, .75, 80), np.linspace(-.62, .72, 60)
    q = terrain(c, "red_robe", f, xs, ys, plain("robe_red", (.36, .018, .02), .72, .25, 5.)); q.location = V(loc) + V((-.35, -.18, 0)); q.rotation_euler.z = R(heading - 35)
    for v in q.data.vertices: x, y = v.co.x, v.co.y; e = 1 + .16 * math.sin(y * 6) + .08 * math.sin(y * 17); v.co.x = x * e; v.co.y = y * (1 + .13 * math.sin(x * 5 + 1) + .2 * (x + .2))
    return [o, q]


# ================================================================== 6 the gate at Giurgiu
def giurgiu(c, open=1., fire=1., F=120, face=None):
    haze(75, (.045, .040, .058)); st = dict(exp=.70, max_open=86., gate=(0, 1.6, 0), inside=(0, 8, 0), outside=(0, -8, 0), cam=((-7.6, 21, 2.3), (2.6, 0, 4.0), 26))
    world([(0., (.05, .07, .13)), (.3, (.022, .035, .075)), (1., (.010, .018, .045))], .9); sun(285, 52, (.45, .60, 1.), .28, shadow=False, name="night_sky")
    rub = rubble("fort_rubble", (.24, .22, .20), 2.5, 2.3, damp=.6, snow=.95); qn = stone("fort_quoin", (.33, .30, .26), 3., 3., dirt=.5, snow=.9); tim, sh = wood("fort_wood", (.15, .09, .05), .75, snow=.95), wood("shingle", (.13, .09, .06), .85, snow=1.); iron = plain("iron", (.05, .046, .042), .5, .3, 9., metallic=.7)
    M = G(1); H = 7.; wall(M, -30, 30, 0, H, -3., 0, [(0, 3.6, 0, 2.4, 4.2, True)], 0, 1); voussoirs(M, 3.6, 2.4, 4.2, .5, 0, 0, (1, 1)) if 0 else None; M.at((0, 0, 0), 180); voussoirs(M, 3.6, 2.4, 4.2, .52, -.13, .2, (1, 1), 0, True, .44, 0.); M.at(); voussoirs(M, 3.6, 2.4, 4.2, .52, -3.13, -2.8, (1, 1), 0, True, .44, 0.)
    for i in range(24):
        x = -29 + i * 2.5
        if not 5.6 < x < 13: M.box(x, x + 1.35, -3., -2.3, H, H + 1.35, 0)
    M.box(6., 13., -4.6, 2.6, 0, 11., 0)                                                               # the square tower stands proud on both sides
    for z in range(0, 11): [M.box(x - .02 - .25 * (z % 2), x + .02 + .25 * (z % 2) if 0 else x + .30, 2.6 - .3, 2.66, z, z + .96, 1, bottom=True) for x in (6.0,)]; M.box(12.7 - .2 * (z % 2), 13.05, 2.3, 2.66, z, z + .96, 1, bottom=True)
    M.make("fort_wall", [rub, qn], c, .02); D = G(2); D.box(9.1, 9.45, 2.62, 2.68, 5.6, 7., 0); D.box(9.1, 9.45, 2.62, 2.68, 8.6, 9.7, 0); D.make("slits", [emit("slit_dark", (.004, .004, .006))], c)
    B = G(3)                                                                                           # wall-walk roof over the gate, tower hoarding and spire, stair
    for i in range(9):
        x = -29.5 + i * 4.4
        if x < 5.6: B.beam((x, .55, H - .9), (x, .55, H + 2.3), .20, .20, 0); B.beam((x, -.1, H - 1.0), (x, .85, H - .15), .16, .16, 0); B.beam((x, -.2, H - .1), (x, .95, H - .1), .18, .18, 0); B.beam((x, .55, H + 1.2), (x + .9, .55, H + 2.2), .12, .12, 0)
    for k in range(5): B.beam((-30, .1 + k * .2, H + .03), (6, .1 + k * .2, H + .03), .19, .06, 0)
    B.beam((-30, .55, H + 2.35), (6, .55, H + 2.35), .2, .2, 0); B.beam((-30, .62, H + 1.0), (6, .62, H + 1.0), .09, .12, 0)
    for k in range(13): u = k / 12; y = 1.35 - 4.4 * u; B.beam((-30.2, y, H + 2.18 + 1.75 * u), (6, y, H + 2.18 + 1.75 * u), .44, .06, 1, up=(0, .38, 1))
    B.box(5.2, 13.8, -5.4, 3.4, 10.9, 11.1, 0, bottom=True); [B.beam((5.3 + .45 * i, 3.36, 11.05), (5.3 + .45 * i, 3.36, 12.9), .42, .07, 0, up=(0, 1, 0)) for i in range(19)]; [B.beam((5.24, -5.3 + .45 * i, 11.05), (5.24, -5.3 + .45 * i, 12.9), .42, .07, 0, up=(1, 0, 0)) for i in range(20)]; B.box(5.3, 13.7, -5.3, 3.3, 11., 12.9, 0)
    for i in range(7): x = 5.8 + i * 1.23; B.beam((x, 2.6, 10.0), (x, 3.45, 10.85), .16, .18, 0)
    for k in range(12): u, w = k / 12, (k + 1) / 12.; f = lambda t: [(9.5 + a * (4.75 * (1 - t) + .02), -1 + b * (4.85 * (1 - t) + .02)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; B.prism(f(u), 12.82 + 4.9 * u, 12.95 + 4.9 * u + .30, 1, scale_top=.965)
    for i in range(18): z = .38 * (i + 1); x = -13.8 + .42 * i; B.beam((x, .1, z), (x, 1.5, z), .44, .08, 0)
    B.beam((-14.1, 1.45, 0), (-6.4, 1.45, 6.95), .10, .28, 0); [B.beam((-13.6 + 1.26 * i, 1.45, .4 + 1.14 * i), (-13.6 + 1.26 * i, 1.45, 1.45 + 1.14 * i), .08, .08, 0) for i in range(6)]; B.beam((-13.7, 1.45, 1.40), (-7.2, 1.45, 7.28), .07, .09, 0)
    for x, w, y0, y1, h in ((-16.5, 5.5, 7, 13, 2.5),):                                                  # a low shed with a snow roof, left
        for k in range(14): B.beam((x + w, y0 + (k + .5) * (y1 - y0) / 14, 0), (x + w, y0 + (k + .5) * (y1 - y0) / 14, h), (y1 - y0) / 14 - .02, .08, 0, up=(1, 0, 0))
        for s in (-1, 1): B.face([(x + w / 2 + s * (w / 2 + .6), y0 - .4, h - .2), (x + w / 2 + s * (w / 2 + .6), y1 + .4, h - .2), (x + w / 2, y1 + .4, h + 1.9), (x + w / 2, y0 - .4, h + 1.9)][::s], 1)
        B.face([(x, y1, 0), (x + w, y1, 0), (x + w, y1, h), (x + w / 2, y1, h + 1.85), (x, y1, h)][::-1], 0)
    for x, y in ((4.1, 2.0), (4.9, 1.6), (4.5, 2.9), (-4.3, 1.4)): B.lathe([(0, 0), (.27, 0), (.34, .3), (.35, .5), (.33, .75), (.27, 1.), (0, 1.)], 14, "Z", (x, y, 0), 0)
    for k in range(3): B.beam((-3.6, 2.6 + k * .28, .14), (-6.4, 3.0 + k * .28, .14), .26, .26, 0)
    B.beam((-3.8, 2.75, .38), (-6.2, 3.2, .38), .26, .26, 0); B.make("fort_timber", [tim, sh], c, .012)
    m, n = kit._start("yard_snow"); pos = n("ShaderNodeNewGeometry").outputs["Position"]; s = n("ShaderNodeSeparateXYZ", i0=pos).outputs; a = n("ShaderNodeTexNoise", Vector=pos, Scale=.9, Detail=7., Roughness=.65).outputs[0]; p = n("ShaderNodeTexNoise", Vector=pos, Scale=5., Detail=4.).outputs[0]
    tr = n("ShaderNodeMapRange", i0=n.math("ADD", n.math("ABSOLUTE", n.math("SUBTRACT", s[0], n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", s[1], .16)), 1.2))), n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 5.)), i1=2.3, i2=1.1).outputs[0]; k = n.mix(tr, (*WHITE, 1), n.mix(n.ramp(p, .4, .62), (.10, .075, .055, 1), (.42, .42, .45, 1))); kit._finish(m, n, k, .78, n.math("ADD", n.math("MULTIPLY", p, n.math("ADD", .25, tr)), a), .7, .10)
    terrain(c, "yard", lambda x, y: .10 * noise.fractal(V((x * .35, y * .35, 0)), 1., 2., 4) + .5 * max(0, min(1, (abs(x) - 3.6) / 4)) * max(0, 1 - abs(y - .8) / 2.2) - .02, np.linspace(-32, 32, 180), np.linspace(-.6, 32, 100), m); terrain(c, "outside_snow", lambda x, y: .12 * noise.fractal(V((x * .2, y * .2, 0)), 1., 2., 3) - .02 * max(0, -y - 20), np.linspace(-90, 90, 90), np.linspace(-160, -.6, 80), m)
    st["leaves"] = [(leaf(c, f"fort_leaf{s}", 3.56, 2.4, 4.17, s, [wood("fort_door", (.13, .08, .045), .75), iron], (s * 1.78, -.10, 0), .13, 6, True, True), s) for s in (-1, 1)]; prop("gate_open", 1); swing(st, [(1, open)])
    if fire == "out":                                                                                  # the fire is out of frame: moving light, two smoke puffs, sparks; no flame cards
        T.smoke(c, [(10.2, 4.2, 5.6, 5.2, -.55, .75), (7.0, 3.6, 10.2, 6.0, -.7, .6)], face or st["cam"][0], F, color=(.80, .34, .13), glow=.55)
        snowfall(c, (1.5, 11., 3.2, 9., .5, 9.), 170, -1.9, .015, .9, (1., .26, .03), 3.2, seed=8)
    elif fire:                                                                                           # the source of the glow: a store shed with its roof on fire, right of the gate (frame left)
        X = G(9); x0, x1, y0, y1 = 9.6, 13.6, 5.0, 8.4; [X.beam((x, y, 0), (x, y, 2.4), .2, .2) for x in (x0, x1) for y in (y0, y1)]
        for k in range(13): x = x0 + .16 + k * .307; X.beam((x, y1, 0), (x, y1, 2.35), .29, .06, 0, up=(0, 1, 0))
        for k in range(11): X.beam((x0, y0 + .16 + k * .308, 0), (x0, y0 + .16 + k * .308, 2.35), .29, .06, 0, up=(1, 0, 0))
        for k in range(9): x = x0 - .2 + k * .55; X.beam((x, y1 + .4, 2.3), (x, (y0 + y1) / 2, 4.1), .12, .14); X.beam((x, y0 - .4, 2.3), (x, (y0 + y1) / 2, 4.1), .12, .14)
        X.beam((x0 - .3, (y0 + y1) / 2, 4.15), (x1 + .3, (y0 + y1) / 2, 4.15), .16, .18); X.make("burning_shed", [wood("charred", (.035, .022, .016), .9)], c, .01); r = random.Random(3)
        E = G(10); E.box(x0 + .1, x1 - .1, y0 + .1, y1 - .1, 2.2, 2.35, 0, bottom=True); E.make("embers", [emit("ember", (1., .28, .05), 3.)], c); fc = face or st["cam"][0]
        T.torches(c, [(r.uniform(x0, x1), r.uniform(y0, y1), 2.2 + 1.3 * r.random()) for _ in range(34)], fc, size=1.05, lights=0); [setattr(x.inputs["Strength"], "default_value", 2.4) or setattr(x.inputs["Color"], "default_value", (1., .46, .03, 1)) for m_ in bpy.data.materials if m_.name.startswith("flame") and m_.use_nodes for x in m_.node_tree.nodes if x.type == "EMISSION"]; halo((11.6, 6.7, 3.6), 1.5, (1., .36, .10), .32); T.smoke(c, [(11.6 + i * .7, 6.2, 5.6 + i * 1.4, 2.6 + i * .7, .5, .34) for i in range(4)], fc, F, color=(.40, .17, .08), glow=.35)
        snowfall(c, (9., 14.5, 4.5, 9., 3., 11.), 150, -1.6, .014, .5, (1., .42, .10), 9., seed=8)
    k = lamp("SPOT", (12.5, 10.2, 4.8), (1., .42, .12), 13000 if fire else 6500, (-1.5, 0, 2.4), .45, 95, .7, name="fire_key"); flicker(k, .34 if fire == "out" else .16); flicker(lamp("POINT", (11.6, 8.9, 3.2), (1., .38, .10), 700 if fire else 260, size=1., shadow=False, spec=.2, reach=24., name="fire_fill"), .16); lamp("AREA", (0, -14, 5), (.40, .56, 1.), 420, (0, 3, 0), 6, spec=.5, shadow=False, name="outside_blue")
    snowfall(c, (-14, 14, -8, 13, 0, 11), 500, 1.0, .017, .5, (.75, .62, .55), .06); st["fire"] = (15, 13.5, 0); return st


# ================================================================== 7 the road north
def pine(M, h, seed=1, tiers=24):
    r = random.Random(seed); M.lathe([(h * .020, 0), (h * .012, h * .5), (.01, h * .965)], 7, mat=1)
    for k in range(tiers):
        u = k / (tiers - 1); z = h * (.14 + .82 * u); R0 = h * .205 * (1 - u) ** .82 + .12; n = int(17 - 9 * u); a0 = r.uniform(0, 6)
        for i in range(n):
            a = a0 + 6.283 * (i + r.uniform(-.25, .25)) / n; L = R0 * r.uniform(.78, 1.15); d = V((math.cos(a), math.sin(a), 0)); s = V((-d.y, d.x, 0)); w = L * .17 + .05; p0 = V((0, 0, z + L * .16)); p1 = d * L * .55 + V((0, 0, z + L * .04)); p2 = d * L + V((0, 0, z - L * .26)); e = V((0, 0, -w * .55))
            M.face([p0, p1 - s * w + e, p1], 0); M.face([p0, p1, p1 + s * w + e], 0); M.face([p1, p1 - s * w + e, p2], 0); M.face([p1, p2, p1 + s * w + e], 0)


def far_court(c):
    """What lies behind the gate seen from outside: a hazy court wall with one dark arch and a few cypresses."""
    old = kit.HAZE_DIST, kit.HAZE; haze(175, (.52, .42, .35)); M = G(21); M.at((8.5, 62, 0)); wall(M, -45, 45, 0, 8.5, 0, 1.4, [(0, 4.4, 0, 3.4, 5.8)]); M.box(-45, 45, -.25, 1.6, 8.5, 9.0, 1, bottom=True)
    M.box(-6., 6., -.5, 1.4, 5.8 + 3.2, 11.2, 0, bottom=True); M.face([(-3, 1.5, 0), (3, 1.5, 0), (3, 1.5, 6.5), (-3, 1.5, 6.5)], 2); M.make("far_court", [plain("far_stone", (.27, .22, .175)), plain("far_lead", (.24, .25, .27)), plain("far_dark", (.012, .010, .009))], c)
    t = G(22); [cypress(t, x, y, 0, h, n=260, size=.6) for x, y, h in ((1.5, 57, 11), (4.2, 59, 8.5), (14.5, 57, 12), (18.5, 59, 9.5))]; t.make("far_cypresses", [plain("far_cypress", (.030, .050, .026), .9, .5, 1.5), wood("far_bark", (.10, .07, .05))], c, smooth=180); kit.HAZE_DIST, kit.HAZE = old


def snow_road(c, mood="clear"):
    clear = mood == "clear"; haze(*((2600, (.40, .36, .42)) if clear else (190, (.34, .33, .42)))); AZ, EL = (14, 10) if clear else (62, 7)
    bend = lambda y: 9 * math.sin(y * .022 + .5) + 5 * math.sin(y * .051) - 6.4; base = lambda x, y: .012 * max(0, y - 40) + 5.5 * noise.noise(V((x * .012, y * .012, 7.))) * min(1, abs(x - bend(y)) / 30) + .35 * noise.noise(V((x * .11, y * .11, 1.)))
    def ground(x, y): d = abs(x - bend(y)); g = base(bend(y), y) if d < 14 else 0; k = max(0., min(1., (d - 2.2) / 11)); k = k * k * (3 - 2 * k); return (g * (1 - k) if d < 14 else 0) + base(x, y) * k + .30 * math.exp(-((d - 2.6) / .7) ** 2) - (.07 * math.exp(-((d - .75) / .22) ** 2))
    road = lambda y: (bend(y), y, ground(bend(y), y)); st = dict(exp=-.35 if clear else .10, road=road, ground=ground, heading=lambda y: math.degrees(math.atan2(1., bend(y + .5) - bend(y - .5))), cam=((7.5, -12, 10.5), (-1.5, 90, 7.), 40) if clear else ((-2.6, 5., 1.75), (4.4, 24, 2.3), 38))
    if clear: world([(0., (.78, .56, .44)), (.10, (.52, .46, .52)), (.35, (.22, .29, .48)), (1., (.08, .14, .32))], .55, (AZ, EL, (.7, .42, .20), 14)); sun(AZ, EL, (1., .66, .40), 4.4)
    else: world([(0., (.74, .52, .42)), (.10, (.42, .40, .48)), (.35, (.20, .25, .38)), (1., (.10, .14, .25))], .62, (AZ, EL, (.7, .35, .16), 10)); sun(AZ, EL, (1., .62, .38), 1.5, .05)
    m, n = kit._start("road_snow"); pos = n("ShaderNodeNewGeometry").outputs["Position"]; a = n("ShaderNodeTexNoise", Vector=pos, Scale=.35, Detail=8., Roughness=.6).outputs[0]; f = n("ShaderNodeTexNoise", Vector=pos, Scale=4.5, Detail=4.).outputs[0]; t = n("ShaderNodeVertexColor", props={"layer_name": "track"}).outputs[0]
    k = n.mix(n.ramp(a, .35, .7), (.74, .79, .88, 1), (.88, .90, .94, 1)); k = n.mix(n.math("MULTIPLY", t, n.ramp(f, .30, .62)), k, (.23, .185, .15, 1)); kit._finish(m, n, k, .72, n.math("ADD", a, n.math("MULTIPLY", f, n.math("ADD", .15, t))), .55, .14)
    ys = np.concatenate([np.arange(-30, 60, .55), np.arange(60, 190, 1.6), np.arange(190, 720, 9)]); xs = np.concatenate([np.arange(-230, -34, 7), np.arange(-34, 26, .5), np.arange(26, 240, 7)]); g = terrain(c, "snow_ground", ground, xs, ys, m)
    vc = g.data.color_attributes.new("track", "FLOAT_COLOR", "POINT"); vc.data.foreach_set("color", [q for v in g.data.vertices for q in ((max(math.exp(-((abs(v.co.x - bend(v.co.y)) - .75) / .34) ** 2), .5 * math.exp(-((v.co.x - bend(v.co.y)) / 1.5) ** 4)),) * 3 + (1.,))])
    rk, rn = kit._start("mountain"); pos = rn("ShaderNodeNewGeometry"); z = rn("ShaderNodeSeparateXYZ", i0=pos.outputs["Normal"]).outputs[2]; a = rn("ShaderNodeTexNoise", Vector=pos.outputs["Position"], Scale=.012, Detail=9., Roughness=.68).outputs[0]; alt = rn("ShaderNodeSeparateXYZ", i0=pos.outputs["Position"]).outputs[2]
    sn = rn("ShaderNodeMapRange", i0=rn.math("ADD", z, rn.math("MULTIPLY", rn.math("SUBTRACT", a, .5), .9)), i1=.62, i2=.76).outputs[0]; kk = rn.mix(sn, (.10, .11, .135, 1), (.86, .90, .96, 1)); kk = rn.mix(rn.math("MULTIPLY", rn("ShaderNodeMapRange", i0=rn.math("ADD", alt, rn.math("MULTIPLY", a, 130.)), i1=165., i2=110.).outputs[0], .88), kk, (.045, .065, .065, 1)); kit._finish(rk, rn, kk, .9, a, .8, 12.)
    if clear:
        def mt(x, y): u = max(0, min(1, (y - 900) / 1500)); return -20 + u ** 1.15 * (120 + 900 * noise.ridged_multi_fractal(V((x * .00085 + 3.1, y * .00085, 1.7)), .9, 2.1, 7, 1., 2.) * .42) * (1 - .30 * math.exp(-((x + 40) / 420) ** 2)) + 55 * noise.noise(V((x * .003, y * .003, 0))) * u
        terrain(c, "mountains", mt, np.linspace(-2600, 2600, 300), np.linspace(720, 3400, 150), rk)
    src = []; pc = kit.collection("pines_src"); mats = [plain("pine", (.020, .040, .026), .9, .4, 1.5, bump=0., snow=.80), wood("bark", (.10, .07, .05))]
    for i in range(4): M = G(i); pine(M, 10., i + 3); o = M.make(f"pine{i}", mats, pc, smooth=None); src.append(o); o.hide_render = True
    r = random.Random(5); k = 0
    while k < (1100 if clear else 420):
        y = r.uniform(-12, 60) if k % 5 == 0 else r.uniform(30, 420 if clear else 130); x = r.uniform(-190, 190); d = abs(x - bend(y)); dens = noise.noise(V((x * .02, y * .02, 3.)))
        if d < 8 + r.random() * 9 or dens < -.05 + .25 * (d < 24) or (clear and y < 62) or (not clear and y < 22 and abs(x + 9) < 9): k += r.random() < .02; continue
        o = kit.instance(src[k % 4], "pine", c, (x, y, ground(x, y) - .15), r.uniform(0, 6.28), r.uniform(.55, 1.45)); o.scale.z *= r.uniform(.95, 1.25); k += 1
    if not clear: snowfall(c, (-16, 22, 9, 40, -1, 11), 2600, 1.5, .012, .9, (.8, .84, .92), .15)
    return st


# ================================================================== 8 the barred window
def cell(c):
    haze(330, (.62, .68, .76)); st = dict(exp=.55, prisoner=(-.9, -1.2, 0), cam=((-.95, -3.1, 1.42), (.06, .4, 2.03), 37)); prop("season", 0.); AZ, EL = 62, 33
    world([(0., (.34, .37, .44)), (1., (.34, .37, .44))], .16); o, em = dome(c, [(0., (.80, .84, .88)), (.25, (.66, .74, .84)), (1., (.42, .54, .72))], 480, 1.); n = kit._N(o.data.materials[0]); r = em.inputs[0].links[0].from_socket; n.t.links.new(n.mix(read(n, "season"), r, n.mix(1., r, (1.05, 1.02, .82, 1), "MULTIPLY")), em.inputs[0])
    st["sun"] = sun(AZ, EL, (.86, .90, 1.), 2.2); wst = rubble("cell_stone", (.42, .38, .32), 3.0, 2.1, dirt=.5, damp=.7, seam=.98); M = G(1); wall(M, -2, 2, 0, 3.6, 0, 1.2, [(0, .92, 1.42, 2.25, 2.71, True)], 0, 0, .30)
    for s in (-1, 1): M.at((s * 2, -2.3, 0), -90 * s); wall(M, -2.3, 2.3, 0, 3.6, 0, .4)
    M.at(); M.box(-2, 2, -5, -4.6, 0, 3.6); M.make("cell_wall", [wst], c, .015); D = G(2); D.at((0, 0, 0)); [D.poly([(x0, 1.05 + .0), (x1, 1.05), (x1, 1.20), (x0, 1.20)], -.05, .25, 0) for x0, x1 in ((-.95, -.02), (.02, .95))]; D.make("sill", [stone("sill_stone", (.42, .38, .33), 3., 3., dirt=.4)], c, .02)
    F = G(3); F.box(-2.2, 2.2, -4.8, .1, -.2, 0); F.make("cell_floor", [slabs("cell_slabs", (.22, .20, .18), .6, (.3, .7))], c); C = G(4); C.box(-2.2, 2.2, -4.8, .1, 3.58, 3.7, 0, bottom=True); [C.beam((-2.1, -4.3 + .7 * i, 3.48), (2.1, -4.3 + .7 * i, 3.48), .2, .24, 0) for i in range(7)]; C.make("cell_ceiling", [wood("roof_oak", (.12, .07, .04), .7)], c, .012)
    I = G(5)
    for x in (-.23, 0, .23): I.lathe([(.019, 1.36), (.0175, 2.8)], 10, "Z", (x, 1.0, 0), 0)
    for z in (1.72, 2.10, 2.44): I.beam((-.62, 1.0, z), (.62, 1.0, z), .05, .022, 0); [I.ball((x, 1.0, z), .033, 0, 10) for x in (-.23, 0, .23)]
    I.make("bars", [plain("rust", (.085, .045, .028), .6, .45, 14., .4, .5)], c, .003); ice = terrain(c, "sill_snow", lambda x, y: 1.40 + .10 * (1 - (x / .5) ** 4) * (.65 + .4 * noise.noise(V((x * 5, y * 5, 1.)))) * min(1, max(0, (y - .55) / .25)), np.linspace(-.5, .5, 30), np.linspace(.5, 1.25, 16), plain("bank_snow", (.72, .77, .86), .8, .1, 2., .3)); st["sill_snow"] = ice
    def two(name, win, summ, scale, bump=.4):                                                          # a surface that turns from snow to green with the season number
        m, n = kit._start(name); a = n("ShaderNodeTexNoise", Vector=n("ShaderNodeNewGeometry").outputs["Position"], Scale=scale, Detail=6.).outputs[0]; s = n("ShaderNodeMapRange", i0=n.math("ADD", read(n, "season"), n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .9)), i1=.35, i2=.65).outputs[0]; q = lambda k: n.mix(n.ramp(a, .32, .68), [x * .62 for x in k] + [1], [min(1, x * 1.3) for x in k] + [1]); k = n.mix(s, q(win), q(summ)); return _glow(kit._finish(m, n, k, .9, a, bump, .3), n, k, .22)
    zf = lambda x, y: -14 + 46 * max(0, (y - 150) / 240) ** 1.1 * (.65 + .75 * noise.fractal(V((x * .007 + 2, y * .006, 4.)), 1., 2., 4)) + 3 * noise.noise(V((x * .03, y * .03, 0)))
    terrain(c, "far_hills", zf, np.linspace(-330, 330, 150), np.linspace(140, 420, 60), two("hills_season", (.60, .66, .74), (.10, .17, .055), .05)); terrain(c, "near_slope", lambda x, y: -2.5 - y * .16 + .6 * noise.noise(V((x * .1, y * .1, 0))), np.linspace(-60, 60, 60), np.linspace(1.3, 80, 40), two("slope_season", (.66, .71, .80), (.13, .19, .06), .5)); W = G(6); W.box(-400, 400, 70, 175, -13.5, -13.); W.make("bend", [two("river_season", (.40, .48, .56), (.07, .15, .20), .06, .05)], c)
    t = G(7); r = random.Random(12); tips = []
    def twig(p, d, L, w, k):
        q = p + d * L; t.beam(p, q, w, w, 0, taper=.66); tips.extend((p.lerp(q, u), d) for u in ((.35, .6, .85, 1.) if k < 2 else ()))
        if k: [twig(p.lerp(q, r.uniform(.55, 1.)), (d + V((r.gauss(0, .5), r.gauss(0, .4), r.uniform(-.25, .4)))).normalized(), L * r.uniform(.55, .8), w * .58, k - 1) for _ in range(3)]
    twig(V((2.3, 6.4, -2.)), V((-.18, 0, 1)).normalized(), 3.4, .24, 5); twig(V((2.0, 6.4, 1.6)), V((-.85, -.1, .42)).normalized(), 1.5, .10, 4); tm = plain("branch", (.075, .055, .045), .9, .3, 5., snow=0.); t.make("tree", [two("branch_season", (.13, .105, .09), (.10, .07, .045), 9.)], c, smooth=60)
    for nm, dz, mat, k in (("twig_snow", 0, 0, 0),):
        s = G(8)
        for p, d in tips[::2]: s.lathe([(.0, .016), (.011, .008), (.013, -.002), (0, -.008)], 6, "Z", p + V((0, 0, .012)), 0)
        sn = s.make(nm, [plain("bank_snow", (.72, .77, .86))], c, smooth=80)
    L = G(9); base = []; q = []
    for p, d in tips:
        for _ in range(5): q.append((p + V((r.gauss(0, .05), r.gauss(0, .05), r.gauss(0, .05))), (d.x * .4, d.y * .4, -.25)))
    tufts(L, q, .125, 0, 1.25); lf = L.obj("leaves", [plain("leaf", (.16, .27, .045), .6, .4, 3., 0., glow=.35)], c, None, merge=False); lf.shape_key_add(name="Basis"); sk = lf.shape_key_add(name="bare"); me = lf.data
    for i in range(0, len(me.vertices), 4):
        for j in range(4): sk.data[i + j].co = me.vertices[i].co
    sf = [snowfall(c, (-3.2, 3.2, 1.6, 9., -1, 6), 165, .80 + .02 * i, .016, .4, (.85, .89, .96), .5, 3 + i) for i in range(8)]; st.update(leaves_key=sk, twig_snow=sn, flakes=sf)
    st["shaft_colour"] = None; shaft((0, 1.15, 2.05), (.44, 0, 0), (0, 0, .60), -direction(AZ, EL), 3.4, (.88, .92, 1.), .050, fade=.8); lamp("AREA", (0, -.05, 2.), (.78, .86, 1.), 14, (0, -3, 1.2), .8, shadow=False, spec=.3, name="window_fill"); lamp("AREA", (.8, -3.6, 2.9), (.72, .80, 1.), 26, (0, 0, 1.9), 1.6, shadow=False, spec=.2, name="bounce"); st["fill"] = bpy.data.objects["window_fill"]; seasons(st, [(1, 0.)]); return st


def seasons(st, keys):
    """Key the cell's season: [(frame, 0 winter .. 1 summer)], eased. Snow stops, leaves open, light turns from blue-white to gold."""
    sc = bpy.context.scene; mix = lambda a, b, s: [p + (q - p) * s for p, q in zip(a, b)]
    for f in range(int(keys[0][0]), int(keys[-1][0]) + 1):
        v = keys[-1][1]
        for (a, p), (b, q) in zip(keys, keys[1:]):
            if a <= f <= b: v = p + (q - p) * T.ease((f - a) / max(1, b - a)); break
        sc["season"] = v; sc.keyframe_insert('["season"]', frame=f); st["leaves_key"].value = 1 - max(0, min(1, (v - .3) / .6)); st["leaves_key"].keyframe_insert("value", frame=f); k = max(.001, 1 - v * 2.2)
        st["sill_snow"].location.z = -.17 * min(1, v * 2.2); st["sill_snow"].keyframe_insert("location", index=2, frame=f)       # the drift sinks away, the flakes thin out
        for i, o in enumerate([st["twig_snow"]] + st["flakes"]): o.hide_render = v > .04 + .045 * i; o.keyframe_insert("hide_render", frame=f)
        l = st["sun"].data; l.energy = 2.2 + 3.6 * v; l.color = mix((.86, .90, 1.), (1., .84, .58), v); l.keyframe_insert("energy", frame=f); l.keyframe_insert("color", frame=f); l = st["fill"].data; l.color = mix((.78, .86, 1.), (.92, .95, .72), v); l.keyframe_insert("color", frame=f)


# ================================================================== previews
def _rider(c, loc, h, v="o_plain", ph=0, coat=0, horse=0):
    import build_cavalry as H
    m = H.one(v, coat=coat, horse=horse, phase=ph); m["x"] = m["y"] = 0; return H.charge(c, [m], gait="stand", heading=h, origin=loc[:2], travel=False)


def demo(name, c):
    """One still per set with figures from build_cast and build_cavalry."""
    import build_cast as K
    nm, _, op = name.partition(":")
    if nm == "gate": st = gate(c, float(op or 1)); x, y, z = st["boys"]; K.hand_in_hand(c, (x, y, z), 90, clip="stand_pair")
    elif nm == "corridor": st = corridor(c); S.spawn(c, "princeling", "still", st["boy"], heading=92, variant=0)
    elif nm == "hall":
        st = hall(c, op or "candles")
        if op == "dawn": x, y, z = st["prince"]; st["end_wall"].hide_render = True; S.spawn(c, "radu", "sit", (x, y, z), heading=st["prince_heading"])
        elif op == "day": [S.spawn(c, "boyar", "sit", (x, y, z), heading=h, variant=i % 3, phase=i * 17) for i, (x, y, z, h) in enumerate(st["chairs"]) if i not in (3, 8)]
        else: x, y, z = st["prince"]; K.hero(c, "vlad", (x, y, z), -90, acts=[(1, "sit")])
    elif nm == "window": st = window(c); K.radu_back(c, st["radu"], 96)
    elif nm == "river":
        st = river(c); q = 0
        for s, k in ((-1, "vlad"), (1, "hamza")):
            for dx, dy in ((0, 0), (2.3, 2.6), (2.0, -2.2), (4.4, .8), (5.0, 4.4), (6.6, -1.4), (7.4, 3.0)): q += 1; _rider(c, (st[k][0] + s * dx, dy, 0), 0 if s < 0 else 180, (("w_cloak", "w_spear", "w_plain", "w_spear", "w_helm", "w_plain", "w_spear") if s < 0 else ("o_noble", "o_lance", "o_plain", "o_banner", "o_lance", "o_helm", "o_plain"))[(q - 1) % 7], q * 13, q % 4, q % 5)
    elif nm == "relics": st = river(c); relics(c); st["cam"] = ((-1.5, -3.6, 1.05), (.1, .6, .28), 42)
    elif nm == "giurgiu": st = giurgiu(c, float(op or 1)); [_rider(c, p, 88, v, i * 20, i, i) for i, (p, v) in enumerate((((.3, 3.6), "w_cloak"), ((-.2, -3.0), "o_plain"), ((.3, -9.), "w_plain")))]
    elif nm == "snow_road": st = snow_road(c, op or "clear"); y = 42 if (op or "clear") == "clear" else 19; import build_cavalry as H; H.ride(c, [H.one("w_cloak" if op != "storm" else "saddle", horse=2)], 30, path=[st["road"](v)[:2] for v in range(y, y + 60, 3)], acts=("walk",), ground=st["ground"])
    elif nm == "boys":                                                                                 # size and proportion check beside a grown man (1.70 m)
        haze(500, (.4, .4, .4)); st = dict(exp=.3, cam=((-.1, -6.5, 1.0), (-.1, 0, .82), 62)); world([(0., (.5, .5, .5)), (1., (.5, .5, .5))], .5); sun(230, 40, (1., .95, .9), 3.); M = G(1); M.box(-9, 9, -9, 9, -.1, 0); M.make("floor", [plain("grey", (.35, .35, .35))], c)
        K.hand_in_hand(c, (-1.25, 0, 0), -90, clip="stand_pair"); S.spawn(c, "princeling", "still", (.1, 0, 0), heading=-90, variant=0); S.spawn(c, "princeling", "still", (.65, 0, 0), heading=90, variant=1); S.spawn(c, "radu", "still", (1.45, 0, 0), heading=90, variant=0)
    elif nm == "cell": st = cell(c); op and seasons(st, [(1, float(op))])
    air(); return st


def main():
    a = sys.argv[sys.argv.index("--") + 1:]; name = a[0]
    if "," in name:                                                                                    # several sets in one Blender: every one with fresh modules, because they cache Blender data
        import runpy, traceback
        for x in name.split(","):
            for k in [k for k in sys.modules if k in ("kit", "shotlib") or k.startswith("build_")]: del sys.modules[k]
            sys.argv = sys.argv[:sys.argv.index("--") + 1] + [x] + a[1:]
            try: runpy.run_path(os.path.abspath(__file__), run_name="__main__")
            except Exception: traceback.print_exc(); print("FAILED", x)
        return
    w, h, n = map(int, a[1:4]) if len(a) > 3 else (960, 540, 12); os.makedirs(os.path.join(kit.EP, "review", "court"), exist_ok=True); kit.reset(); t = time.time()
    st = demo(name, kit.collection("court")); T._eevee(); l, p, f = st["cam"]
    if len(a) > 4: l, p, f = eval(a[4])
    kit.camera(l, p, f); bpy.context.scene.frame_set(1); print(f"BUILD {name} {time.time() - t:.1f}s"); f = "court/" + name.replace(":", "_") + ("_1080" if w > 1900 else "")
    kit.render(f, w, h, n, st["exp"])
    if w > 1900: bpy.context.scene.frame_set(2); kit.render(f, w, h, n, st["exp"])                     # second frame: shaders are compiled, so this is the true cost


if __name__ == "__main__": main()
