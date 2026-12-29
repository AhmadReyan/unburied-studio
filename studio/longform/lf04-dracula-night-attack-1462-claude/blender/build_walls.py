"""Theodosian Walls (Mesoteichion / Gate of St Romanus area) as in spring 1453.

build(collection, x0, x1, damage=0..1, cutaway=False) -> dict of anchor coordinates (also LAYOUT below).
Preview: python blender/run_blender.py blender/build_walls.py [aerial moat section breach city gate time save | all]

Sources
  VM  = A. van Millingen, Byzantine Constantinople: The Walls (1899), Gutenberg 61475 - the measured survey.
  WP  = Wikipedia, "Walls of Constantinople".      USER = figures supplied in the brief.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, noise
import kit

# ------------------------------------------------------------------ layout (metres)
MOAT_OUT, MOAT_IN = -56.2, -37.6   # moat 18.6 m wide (VM "over 61 ft"; WP "over 20 m")
MOAT_Z = -7.0                      # depth 7 m (USER; VM still 22 ft = 6.7 m at the Golden Gate). Shallower in the Lycus valley.
PARA_Z = 0.6                       # outer terrace level: assumed, about level with the country outside
OW_F, OW_B = -19.0, -16.8          # outer wall 2.2 m thick (VM 2-6.5 ft, WP 2 m, USER 2-2.8 m); terrace 18.6 m (VM 61 ft)
PERI_Z = 4.5                       # inner terrace, retained by the outer wall. VM: wall 27.5 ft above one terrace, 10 ft above the other
OW_WALK, OW_TOP = 7.2, 9.0         # battlement top 8.4 m above the outer terrace (VM 27.5 ft, WP 8.5-9 m)
IW_F, IW_B = 0.0, 4.7              # inner wall 4.7 m thick (VM 15.5 ft at base); inner terrace 16.8 m (VM 50-64 ft)
IW_WALK, IW_TOP = 12.0, 13.8       # battlement top 9.3 m above the inner terrace (VM 30.5 ft), 12.2 m above the city (VM 40 ft, WP 12 m)
CITY_Z = 1.6                       # so the city ground lies 2.9 m below the inner terrace
POSTERN_X = -83.9                  # small postern in the angle of tower and curtain (VM: "at the angle formed by the tower and the curtain-wall"); place assumed
SECT_BOT = -14.0                   # depth of the cutaway block; mines about 9-11 m down, under the moat bed (depth assumed)
MEET_Y = -22.0
GATE_T = 10.5                      # gate towers at +-10.5 (WP: St Romanus gatehouse 26.5 m, read as overall width)
PITCH = 66.0                       # inner tower spacing = 55 m of curtain (VM 175-181 ft) + 11 m tower
COURSE, BLOCK, BAND = 0.36, 0.62, 1.80   # brick band 0.36 m, 5 brick layers at intervals (VM six bands of 5; WP ~40 cm)
BREACH_X, BREACH_HW = 60.0, 19.0   # place and width are assumed; VM: "two towers of the Inner Wall and a large portion of the Outer Wall"
LAYOUT = dict(moat=(MOAT_OUT, MOAT_IN, MOAT_Z), breastwork_y=(MOAT_IN, MOAT_IN + .8), outer_terrace_z=PARA_Z,
              outer_wall_y=(OW_F, OW_B), outer_walk_z=OW_WALK, inner_terrace_z=PERI_Z, inner_wall_y=(IW_F, IW_B),
              inner_walk_z=IW_WALK, city_z=CITY_Z, gate_x=0.0, postern=(POSTERN_X, IW_F, PERI_Z), mines_meet=(MEET_Y, -9.6), breach_x=(BREACH_X - BREACH_HW, BREACH_X + BREACH_HW))
MAX_X = 1200


def inner_towers():
    return [s * (GATE_T + PITCH * k) for k in range(18) for s in (-1, 1)]

def outer_towers():
    return [s * (GATE_T + PITCH * (k + .5)) for k in range(18) for s in (-1, 1)]     # midway between inner ones (VM "alternate")


# ------------------------------------------------------------------ maths
def cl(v, a=0., b=1.): return a if v < a else b if v > b else v
def ss(v, a, b):
    t = cl((v - a) / (b - a)); return t * t * (3 - 2 * t)
def ns(x, y=0., z=0.): return noise.noise((x, y, z))

def wob(p):
    """The same small settlement everywhere, so no line is perfectly straight and neighbouring parts still meet."""
    x, y, z = p
    return (x + .05 * ns(y * .2, z * .03, x * .11 + 9), y + .14 * ns(x * .07, z * .03, 3) + .05 * ns(x * .2, z * .05, 7),
            z + .17 * ns(x * .045, y * .02, 5) + .03 * ns(x * .15, y * .1, 11))      # smooth in z: no cracks where panels of different size meet


class Fr:
    """Vertical wall frame along p0 -> p1; the outside is on the right hand. P(u, depth inward, z)."""
    def __init__(s, p0, p1):
        s.a = Vector((*p0, 0)); d = Vector((*p1, 0)) - s.a; s.L = d.length; s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0)); s.off = s.a.dot(s.t)
    def P(s, u, d, z): return (s.a.x + s.t.x * u - s.n.x * d, s.a.y + s.t.y * u - s.n.y * d, z)


def fbox(M, f, u0, u1, d0, d1, z0, z1, mat=0, top=None, back=True):
    P = f.P
    M.face([P(u0, d0, z0), P(u1, d0, z0), P(u1, d0, z1), P(u0, d0, z1)], mat)
    if back: M.face([P(u1, d1, z0), P(u0, d1, z0), P(u0, d1, z1), P(u1, d1, z1)], mat)
    M.face([P(u1, d0, z0), P(u1, d1, z0), P(u1, d1, z1), P(u1, d0, z1)], mat)
    M.face([P(u0, d1, z0), P(u0, d0, z0), P(u0, d0, z1), P(u0, d1, z1)], mat)
    M.face([P(u0, d0, z1), P(u1, d0, z1), P(u1, d1, z1), P(u0, d1, z1)], mat if top is None else top)


def panel(M, f, u0, u1, z0, z1, mat=0, step=4.0, d=0.0):
    n = max(1, round((u1 - u0) / step)); k = max(1, round((z1 - z0) / step))
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        for j in range(k):
            c, e = z0 + (z1 - z0) * j / k, z0 + (z1 - z0) * (j + 1) / k
            M.face([f.P(a, d, c), f.P(b, d, c), f.P(b, d, e), f.P(a, d, e)], mat)


def facade(M, f, u0, u1, z0, z1, ops, mat=0, ring=None, seg=10):
    """Wall face with round-arched openings: ops = [(centre, sill, width, crown height, reveal depth, back material or None)]."""
    P = f.P; cur = u0
    for uc, sill, w, h, dep, back in sorted(ops):
        r = w / 2; a, b = uc - r, uc + r; sp = sill + h - r
        if a > cur + 1e-3: panel(M, f, cur, a, z0, z1, mat)
        if sill > z0 + 1e-3: panel(M, f, a, b, z0, sill, mat)
        arc = [(uc - r * math.cos(math.pi * i / seg), sp + r * math.sin(math.pi * i / seg)) for i in range(seg + 1)]
        for p, q in zip(arc, arc[1:]):
            M.face([P(p[0], 0, p[1]), P(q[0], 0, q[1]), P(q[0], 0, z1), P(p[0], 0, z1)], mat)
        out = [(a, sill)] + arc + [(b, sill)]
        for p, q in zip(out, out[1:]):
            M.face([P(p[0], 0, p[1]), P(p[0], dep, p[1]), P(q[0], dep, q[1]), P(q[0], 0, q[1])], mat)
        M.face([P(a, 0, sill), P(b, 0, sill), P(b, dep, sill), P(a, dep, sill)], mat)
        if back is not None: M.face([P(u, dep, z) for u, z in reversed(out)], back)
        if ring is not None: arch_ring(M, f, uc, sp, r, ring, seg, min(.36, .1 + r * .32))
        cur = b
    if u1 > cur + 1e-3: panel(M, f, cur, u1, z0, z1, mat)


def arch_ring(M, f, uc, sp, r, mat, seg=10, t=.36, proud=.05):
    pt = lambda i, R: (uc - R * math.cos(math.pi * i / seg), sp + R * math.sin(math.pi * i / seg))
    for i in range(seg):
        a, b, c, d = pt(i, r - .02), pt(i + 1, r - .02), pt(i + 1, r + t), pt(i, r + t)
        ua, ub = r * math.pi * i / seg, r * math.pi * (i + 1) / seg
        F = lambda p, dd: f.P(p[0], dd, p[1])
        M.face([F(a, -proud), F(b, -proud), F(c, -proud), F(d, -proud)], mat, [(0, ua), (0, ub), (t, ub), (t, ua)])
        M.face([F(d, -proud), F(c, -proud), F(c, 0), F(d, 0)], mat)
        M.face([F(b, -proud), F(a, -proud), F(a, .1), F(b, .1)], mat)


def merlons(M, f, u0, u1, z, rng, H=1.8, base=.7, th=.62, w=1.35, gap=.95, keep=None, mat=0, wear=.3):
    """Parapet: low solid base plus merlons, some chipped, a few gone. keep(u) = False where the wall has fallen."""
    n = max(1, round((u1 - u0 + gap) / (w + gap))); p = (u1 - u0 + gap) / n; w = p - gap
    for i in range(n):
        a = u0 + i * p; b = a + w
        if keep and not (keep(a - .4) and keep(b + .6)): continue
        fbox(M, f, a, min(a + p, u1), 0, th, z - .02, z + base + rng.uniform(-.05, .05), mat)
        if rng.random() < .05 + wear * .12: continue
        a += rng.uniform(-.06, .06); b += rng.uniform(-.06, .06)
        t = z + H + rng.uniform(-.09, .07); hs = [t, t, t, t]
        if rng.random() < wear:
            k = rng.randrange(3)
            if k == 0: hs = [t, t - .05, t - rng.uniform(.2, .5), t - rng.uniform(.4, .8)]
            elif k == 1: hs = [t - rng.uniform(.3, .8), t - rng.uniform(.1, .35), t, t]
            else: hs = [t - rng.uniform(.3, .7) + rng.uniform(-.15, .15) for _ in range(4)]
        us = [a, a + (b - a) * rng.uniform(.25, .4), a + (b - a) * rng.uniform(.6, .75), b]; z0 = z + base - .06; P = f.P
        M.face([P(a, 0, z0), P(b, 0, z0)] + [P(us[k], 0, hs[k]) for k in (3, 2, 1, 0)], mat)
        M.face([P(b, th, z0), P(a, th, z0)] + [P(us[k], th, hs[k]) for k in range(4)], mat)
        M.face([P(b, 0, z0), P(b, th, z0), P(b, th, hs[3]), P(b, 0, hs[3])], mat)
        M.face([P(a, th, z0), P(a, 0, z0), P(a, 0, hs[0]), P(a, th, hs[0])], mat)
        for k in range(3):
            M.face([P(us[k], 0, hs[k]), P(us[k + 1], 0, hs[k + 1]), P(us[k + 1], th, hs[k + 1]), P(us[k], th, hs[k])], mat)


# ------------------------------------------------------------------ merged scatter (one object, thousands of pieces)
class Scatter:
    def __init__(s): s.V, s.F, s.T, s.UV, s.n = [], [], [], [], 0
    def add(s, tpl, loc, rot=None, scale=1., tint=.5):
        v = tpl[0] * scale
        if rot is not None: v = v @ np.array(rot).T
        s.V.append(v + np.array(loc)); s.F.append(tpl[1] + s.n); s.T.append(np.full(len(v), tint)); s.n += len(v)
    def obj(s, name, mats, coll, smooth=None):
        if not s.V: return None
        v = np.concatenate(s.V).astype('f4'); f = np.concatenate(s.F).astype('i4')
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
        me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
        me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype='i4'))
        a = me.attributes.new("tint", 'FLOAT', 'POINT'); a.data.foreach_set("value", np.concatenate(s.T).astype('f4'))
        for m in mats: me.materials.append(m)
        me.update(calc_edges=True); me.validate()
        if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
        else: me.shade_flat()
        o = bpy.data.objects.new(name, me); coll.objects.link(o); return o


def tpl_bm(bm):
    bmesh.ops.triangulate(bm, faces=bm.faces); bm.verts.index_update()
    r = (np.array([v.co[:] for v in bm.verts]), np.array([[v.index for v in f.verts] for f in bm.faces])); bm.free(); return r

def tpl_stone(rng, sx, sy, sz, rough=.2, bev=.09):
    """Broken squared block: skewed box, bevelled, corners knocked off."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)) + Vector([rng.uniform(-rough, rough) * s for s in (sx, sy, sz)])
    if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev * min(sx, sy, sz) * 1.6, segments=1, affect='EDGES')
    for v in bm.verts: v.co += Vector([rng.uniform(-.025, .025) for _ in range(3)])
    return tpl_bm(bm)

def tpl_mesh(M):
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in M.v]
    for f in M.f: bm.faces.new([vs[i] for i in f])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); return tpl_bm(bm)

def tpl_grass(rng, n=9, h=.42, spread=.22):
    v, f = [], []
    for i in range(n):
        a = rng.uniform(0, 6.28); r = rng.uniform(0, spread); x, y = r * math.cos(a), r * math.sin(a); b = rng.uniform(0, 6.28)
        w = .010 + .014 * h; dx, dy = math.cos(b) * w, math.sin(b) * w; hh = h * rng.uniform(.6, 1.2); l = rng.uniform(.05, .22)
        v += [(x - dx, y - dy, -.05), (x + dx, y + dy, -.05), (x + math.cos(a) * l, y + math.sin(a) * l, hh)]
        f.append((3 * i, 3 * i + 1, 3 * i + 2))
    return np.array(v), np.array(f)

def leaves(rng, pts, size):
    """Leaf cards at [(position, outward normal)], as one template."""
    v, f = [], []
    for p, n in pts:
        n = (Vector(n) + Vector([rng.gauss(0, .55) for _ in range(3)])).normalized()
        a = n.orthogonal().normalized(); a.rotate(Matrix.Rotation(rng.uniform(0, 6.28), 3, n)); b = n.cross(a); s = size * rng.uniform(.6, 1.3); k = len(v)
        p = Vector(p); v += [p - a * s * .5, p + b * s * .32, p + a * s * .5, p - b * s * .32]; f += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    return np.array([tuple(q) for q in v]), np.array(f)

def rrot(rng, tilt=3.14):
    return Matrix.Rotation(rng.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(rng.uniform(-tilt, tilt), 3, 'X') @ Matrix.Rotation(rng.uniform(-tilt, tilt), 3, 'Y')


# ------------------------------------------------------------------ materials
def mats():
    N = kit._N; R = kit._rgba
    def stone(name, col, brick=(.255, .115, .075), weather=.85, bands=True):
        m, n = kit._start(name)
        uv = n("ShaderNodeUVMap").outputs[0]; pos = n("ShaderNodeNewGeometry").outputs["Position"]
        def bt(w, h, c1, c2, mo, ms):
            return n("ShaderNodeTexBrick", Vector=uv, Color1=R(c1), Color2=R(c2), Mortar=R(mo), Scale=1., Mortar_Size=ms, Mortar_Smooth=.35, Brick_Width=w, Row_Height=h)
        big = n("ShaderNodeTexNoise", Vector=pos, Scale=.11, Detail=5., Roughness=.62).outputs[0]
        fine = n("ShaderNodeTexNoise", Vector=pos, Scale=2.3, Detail=5., Roughness=.65).outputs[0]
        run = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=uv, Scale=(.9, .07, 1.)).outputs[0], Scale=1., Detail=4.).outputs[0]
        s = bt(BLOCK, COURSE, [x * .60 for x in col], [min(1, x * 1.12) for x in col], [x * .5 for x in col], .016)
        c, f = s.outputs[0], s.outputs[1]
        rnd = n("ShaderNodeTexBrick", Vector=uv, Color1=(0, 0, 0, 1), Color2=(1, 1, 1, 1), Mortar=(0, 0, 0, 1), Scale=1., Mortar_Size=.004, Mortar_Smooth=0., Brick_Width=BLOCK, Row_Height=COURSE).outputs[0]
        rz = n("ShaderNodeTexNoise", Vector=pos, Scale=.31, Detail=3.).outputs[0]                                 # facing stones lost or rotted, in clusters
        lost = n.math("GREATER_THAN", n.math("ADD", n.math("MULTIPLY", rnd, .30), n.math("ADD", rz, n.math("MULTIPLY", fine, .16))), .895)
        c = n.mix(lost, c, n.mix(n.ramp(fine, .35, .65), [x * .22 for x in col] + [1], [x * .62 for x in col] + [1]))
        if bands:
            b = bt(.36, .09, [x * .7 for x in brick], [x * 1.25 for x in brick], (.36, .30, .24), .013)
            v = n("ShaderNodeSeparateXYZ", Vector=uv).outputs[1]
            k = n.math("LESS_THAN", n.math("FLOORED_MODULO", n.math("ADD", v, n.math("MULTIPLY", n.math("SUBTRACT", fine, .5), .05)), BAND), COURSE)
            k = n.math("MULTIPLY", k, n.ramp(n("ShaderNodeTexNoise", Vector=pos, Scale=.23, Detail=3.).outputs[0], .34, .46))      # bands lost to repairs in places
            c, f = n.mix(k, c, b.outputs[0]), n.mix(k, f, b.outputs[1])
        c = n.mix(n.math("MULTIPLY", n.ramp(big, .36, .70), weather), c, (.36, .345, .31, 1), "MULTIPLY")            # old grey staining
        c = n.mix(n.math("MULTIPLY", n.ramp(run, .44, .70), .85), c, (.30, .275, .24, 1), "MULTIPLY")                 # rain streaks
        c = n.mix(n.math("MULTIPLY", n.ramp(fine, .58, .72), .28), c, (.36, .33, .27, 1))                           # lichen, worn faces
        c = n.mix(n.math("MULTIPLY", n.ramp(fine, .47, .30), .6), c, (.42, .38, .33, 1), "MULTIPLY")
        gz = n("ShaderNodeSeparateXYZ", Vector=pos).outputs[2]                                                     # damp and moss low in the moat and at the wall feet
        foot = n.math("MAXIMUM", n.ramp(gz, -2.2, -6.5), n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", gz, 1.2)), 1.6, .2), .75))
        c = n.mix(n.math("MULTIPLY", foot, n.ramp(big, .30, .58)), c, (.42, .43, .30, 1), "MULTIPLY")
        h = n.math("SUBTRACT", n.math("MULTIPLY", fine, 1.3), n.math("ADD", n.math("MULTIPLY", f, .8), n.math("MULTIPLY", lost, 2.2)))
        return kit._finish(m, n, c, .94, h, .8, .06)
    def tinted(name, lo, hi, rough=.95, scale=3., bump=.5):
        m, n = kit._start(name); pos = n("ShaderNodeNewGeometry").outputs["Position"]
        t = n("ShaderNodeAttribute", props={"attribute_name": "tint"}).outputs["Fac"]
        a = n("ShaderNodeTexNoise", Vector=pos, Scale=scale, Detail=4.).outputs[0]
        c = n.mix(n.math("MULTIPLY", n.ramp(a, .7, .3), .55), n.mix(t, R(lo), R(hi)), (.4, .37, .33, 1), "MULTIPLY")
        return kit._finish(m, n, c, rough, a if bump else None, bump, .05)
    def core():
        m, n = kit._start("rubble_core"); pos = n("ShaderNodeNewGeometry").outputs["Position"]
        fine = n("ShaderNodeTexNoise", Vector=pos, Scale=5., Detail=4.).outputs[0]
        w = n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=pos, i1=n("ShaderNodeVectorMath", props={"operation": "SCALE"}, i0=n("ShaderNodeTexNoise", Vector=pos, Scale=2.).outputs[1], Scale=.25).outputs[0]).outputs[0]
        v = n("ShaderNodeTexVoronoi", Vector=w, Scale=2.7)
        r = n("ShaderNodeSeparateXYZ", Vector=v.outputs["Color"]).outputs[0]
        st = n.mix(n.ramp(r, .1, .9), (.17, .14, .105, 1), (.33, .275, .205, 1)); st = n.mix(n.math("GREATER_THAN", r, .95), st, (.17, .085, .055, 1))
        inn = n.ramp(n.math("ADD", v.outputs["Distance"], n.math("MULTIPLY", fine, .35)), .74, .50)
        c = n.mix(inn, n.mix(fine, (.20, .15, .115, 1), (.33, .26, .20, 1)), st)     # pinkish lime mortar with crushed brick (WP)
        return kit._finish(m, n, c, .97, n.math("ADD", inn, n.math("MULTIPLY", fine, 1.6)), .9, .07)
    def terrain():
        m, n = kit._start("terrain"); pos = n("ShaderNodeNewGeometry").outputs["Position"]
        w = n("ShaderNodeAttribute", props={"attribute_name": "wear"}).outputs["Fac"]
        a = n("ShaderNodeTexNoise", Vector=pos, Scale=.035, Detail=7., Roughness=.66).outputs[0]
        b = n("ShaderNodeTexNoise", Vector=pos, Scale=1.4, Detail=6., Roughness=.7).outputs[0]
        g = n.mix(n.ramp(a, .38, .62), (.085, .105, .03, 1), (.20, .175, .065, 1)); g = n.mix(n.ramp(b, .35, .7), g, (.13, .125, .05, 1))
        e = n.mix(n.ramp(b, .3, .7), (.13, .09, .055, 1), (.27, .20, .13, 1))
        k = n.ramp(n.math("ADD", w, n.math("MULTIPLY", n.math("SUBTRACT", n.math("ADD", a, b), 1.), 1.3)), .42, .62)
        return kit._finish(m, n, n.mix(k, g, e), 1., b, .8, .22)
    def soil():
        m, n = kit._start("soil_section"); pos = n("ShaderNodeNewGeometry").outputs["Position"]
        z = n("ShaderNodeSeparateXYZ", Vector=pos).outputs[2]
        a = n("ShaderNodeTexNoise", Vector=pos, Scale=.35, Detail=5.).outputs[0]; b = n("ShaderNodeTexNoise", Vector=pos, Scale=3., Detail=5., Roughness=.7).outputs[0]
        zz = n.math("ADD", z, n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .9), n.math("MULTIPLY", n.math("SUBTRACT", b, .5), .5)))
        lay = n("ShaderNodeTexNoise", Vector=n("ShaderNodeCombineXYZ", Z=zz).outputs[0], Scale=.75, Detail=4., Roughness=.7).outputs[0]
        c = n.mix(n.ramp(lay, .33, .67), (.065, .046, .032, 1), (.21, .155, .10, 1)); c = n.mix(n.math("MULTIPLY", n.ramp(b, .4, .62), .5), c, (.125, .09, .06, 1))
        v = n("ShaderNodeTexVoronoi", Vector=pos, Scale=1.5); g = n("ShaderNodeSeparateXYZ", Vector=v.outputs["Color"]).outputs[0]
        peb = n.math("MULTIPLY", n.math("GREATER_THAN", g, .80), n.ramp(n.math("ADD", v.outputs["Distance"], n.math("MULTIPLY", b, .25)), .36, .20))
        c = n.mix(peb, c, n.mix(g, (.03, .025, .02, 1), (.20, .17, .13, 1))); b = n.math("ADD", b, peb)
        return kit._finish(m, n, c, 1., b, .8, .1)
    def roof():
        m, n = kit._start("roof_tiles"); uv = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeUVMap").outputs[0]); pos = n("ShaderNodeNewGeometry").outputs["Position"]
        s = n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", uv.outputs[0], math.pi / .24)))
        r = n.math("FRACT", n.math("DIVIDE", uv.outputs[1], .38))
        a = n("ShaderNodeTexNoise", Vector=pos, Scale=1.6, Detail=5., Roughness=.7).outputs[0]
        c = n.mix(n.ramp(a, .32, .68), (.17, .065, .035, 1), (.40, .175, .09, 1)); c = n.mix(n.ramp(s, .45, .0), c, (.35, .3, .28, 1), "MULTIPLY")
        return kit._finish(m, n, c, .9, n.math("SUBTRACT", s, n.math("MULTIPLY", r, .5)), .9, .08)
    M = dict(stone=stone("stone_inner", (.43, .375, .29)), stone_o=stone("stone_outer", (.40, .36, .295), weather=.85),
             ashlar=stone("ashlar_marble", (.55, .52, .46), bands=False, weather=.6),
             brick=kit.mat_masonry("brick", stone=(.34, .13, .075), course=.09, block=.36, band_every=0),
             core=core(), dark=kit.mat_plain("dark", (.012, .010, .009), 1.), block=tinted("loose_block", (.10, .08, .058), (.35, .295, .225), scale=7., bump=.9), lbrick=tinted("loose_brick", (.13, .055, .035), (.28, .12, .075)),
             terrain=terrain(), soil=soil(), path=kit.mat_plain("paving", (.30, .25, .185), .95, .35, 2.2),
             wood=kit.mat_wood("timber_z", (.17, .11, .065), 2), door=kit.mat_wood("door", (.12, .07, .04), 2), log=tinted("logs", (.075, .05, .032), (.23, .155, .095), scale=6.),
             iron=kit.mat_plain("iron", (.05, .045, .042), .6, metallic=.7), hide=tinted("hides", (.055, .036, .024), (.27, .20, .135), scale=3.2),
             roof=roof(), plaster=kit.mat_plain("limewash", (.50, .43, .33), .95, .28, .9), leaf=tinted("leaves", (.045, .075, .018), (.14, .165, .045), scale=1., bump=0),
             ivy=tinted("ivy", (.03, .055, .015), (.10, .135, .035), bump=0), grass=tinted("grass_blades", (.075, .10, .03), (.23, .21, .085), bump=0),
             bark=kit.mat_plain("bark", (.13, .09, .06), .95, .4, 5.))
    return M


# ------------------------------------------------------------------ broken masonry
def block_wall(skin, core, f, u0, u1, z0, top, thick, rng, voids=(), holes=(), seed=0., spall=1.5, back=True):
    """A wall laid block by block: two stone skins that end in stepped, ragged courses, over a rough core that stands
    between them. top(u) = height at which the masonry is broken. holes = shot craters (u, z, r) in the outer skin."""
    r0, r1 = math.floor(z0 / COURSE), math.ceil(max(top(u0 + (u1 - u0) * i / 60) for i in range(61)) / COURSE) + 1
    for side in ((0, 1) if back else (0,)):
        def alive(uc, zc):
            t = top(uc); lim = t - spall * cl(.5 + 1.1 * ns(uc * .35, seed + side * 5, 1)) * (t < top.full - .05) + .5 * ns(uc * 1.3, zc * 1.1, seed + side)
            if zc > (lim if t < top.full - .05 else t): return False
            if side == 0:
                for hu, hz, hr in holes:
                    if math.hypot(uc - hu, (zc - hz) * 1.15) < hr * (1 + .45 * ns(uc * 1.1, zc * 1.1, seed + 20)): return False
                for vu, vs, vw, vh in voids:
                    du, dz = abs(uc - vu), zc - vs
                    if du < vw / 2 and 0 < dz < vh and (dz < vh - vw / 2 or math.hypot(du, dz - vh + vw / 2) < vw / 2): return False
            return True
        for r in range(r0, r1):
            za, zb = max(z0, r * COURSE), (r + 1) * COURSE; zc = (za + zb) / 2
            if zb <= z0 + .02: continue
            sh = -BLOCK / 2 if r % 2 == 0 else 0.                 # the Brick Texture's own bond, so joints and blocks coincide
            U0, U1 = u0 + f.off, u1 + f.off; k = math.floor((U0 - sh) / BLOCK)
            while sh + k * BLOCK < U1:
                a, b = max(U0, sh + k * BLOCK) - f.off, min(U1, sh + (k + 1) * BLOCK) - f.off; k += 1; uc = (a + b) / 2
                if b - a < .02 or not alive(uc, zc): continue
                nb = [alive(uc - BLOCK, zc) or a <= u0 + .01, alive(uc + BLOCK, zc) or b >= u1 - .01, alive(uc, zc + COURSE), zc - COURSE < z0 or alive(uc, zc - COURSE)]
                edge = not all(nb); j = rng.uniform(-.09, .07) if edge else rng.uniform(-.018, .018); g = rng.uniform(.0, .05) if edge else 0
                D = (lambda d: d) if side == 0 else (lambda d: thick - d)
                aa, bb, zt = a + g * (not nb[0]), b - g * (not nb[1]), zb - g * (not nb[2]); dz = rng.uniform(-.05, .05) if edge and not nb[2] else 0
                q = [f.P(aa, D(j), za), f.P(bb, D(j), za), f.P(bb, D(j), zt + dz), f.P(aa, D(j), zt)]
                e = [f.P(aa, D(.52), za), f.P(bb, D(.52), za), f.P(bb, D(.52), zt), f.P(aa, D(.52), zt)]
                uv = [(aa + f.off, za), (bb + f.off, za), (bb + f.off, zt), (aa + f.off, zt)]
                if side: q, e, uv = [q[i] for i in (1, 0, 3, 2)], [e[i] for i in (1, 0, 3, 2)], [uv[i] for i in (1, 0, 3, 2)]; nb = [nb[1], nb[0], nb[2], nb[3]]
                skin.face(q, 0, uv)
                su = [(uc + f.off - .15, zc - .1), (uc + f.off + .15, zc - .1), (uc + f.off + .15, zc + .1), (uc + f.off - .15, zc + .1)]
                if not nb[0]: skin.face([e[0], q[0], q[3], e[3]], 0, su)
                if not nb[1]: skin.face([q[1], e[1], e[2], q[2]], 0, su)
                if not nb[2]: skin.face([q[3], q[2], e[2], e[3]], 0, su)
                if not nb[3]: skin.face([e[0], e[1], q[1], q[0]], 0, su)
    # core: one sheet that climbs the front, crosses the broken top and goes down the back
    nu = max(2, round((u1 - u0) / .42)); nz = max(3, round((r1 * COURSE - z0) / .5)); nd = max(2, round(thick / .45)); grid = []
    for i in range(nu + 1):
        u = u0 + (u1 - u0) * i / nu; t = top(u); brk = t < top.full - .05
        ct = max(z0 + .05, t + (-.35 + .8 * ns(u * .8, seed, 4) + .4 * ns(u * 2.3, seed, 8) if brk else -.02)); row = []
        for j in range(nz + 1):
            z = z0 + (ct - z0) * j / nz; row.append((u, .40 + .16 * ns(u * 1.7, z * 1.7, seed) + .1 * ns(u * 4, z * 4, seed), z))
        for j in range(1, nd):
            d = .42 + (thick - .84) * j / nd; row.append((u, d, ct + (.55 * ns(u * 1.1, d * 1.3, seed + 2) + .3 * ns(u * 3, d * 3, seed) if brk else 0)))
        for j in range(nz, -1, -1):
            z = z0 + (ct - z0) * j / nz; row.append((u, thick - .40 - .16 * ns(u * 1.7, z * 1.7, seed + 7) - .1 * ns(u * 4, z * 4, seed), z))
        grid.append([f.P(*q) for q in row])
    for a, b in zip(grid, grid[1:]):
        for j in range(len(a) - 1): core.face([a[j], b[j], b[j + 1], a[j + 1]], 0)


class Top:
    """Broken-top profile; .full is the height of the intact masonry."""
    def __init__(s, full, fn): s.full, s.fn = full, fn
    def __call__(s, u): return min(s.full, s.fn(u))


# ------------------------------------------------------------------ towers
def ring_poly(w, y0, y1, kind):
    h = w / 2
    if kind == "sq": return [(-h, y1), (-h, y0), (h, y0), (h, y1)]
    if kind == "poly": return [(-h, y1), (-h, y0 + w * .30), (-h * .42, y0), (h * .42, y0), (h, y0 + w * .30), (h, y1)]
    n = 9; cy = y0 + h                                                      # "crescent": half-round front
    return [(-h, y1)] + [(-h * math.cos(math.pi * i / n), cy - h * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(h, y1)]


def tower(S, x, poly, z0, zf, zp, rng, win, H=1.8, back_z=None, inner=True):
    """S = structural mesh (0 stone, 1 brick, 2 dark, 3 paving). zf = window storey floor, zp = platform."""
    pts = [(x + a, b) for a, b in poly]; n = len(pts)
    for i in range(n):
        f = Fr(pts[i], pts[(i + 1) % n]); is_back = i == n - 1; L = f.L
        zb = back_z if is_back and back_z is not None else z0
        if is_back:
            low = [(L / 2, back_z, 2.7, 4.3, 1.6, 2)] if inner else [(L / 2, PERI_Z - .02, 1.1, 2.1, .7, 2)]
            facade(S, f, 0, L, zb - 1.5, zf, low, 0, 1)
            facade(S, f, 0, L, zf, zp, [(L / 2, zf + .05, 1.3, 2.4, 1., 2)] if inner else [], 0, 1)
        else:
            panel(S, f, 0, L, zb - 1.0, zf, 0, 3.)
            w, h = win; k = 0 if L < w * 2.4 else 1 if L < 4.2 else 2 if L < 9 else 3
            facade(S, f, 0, L, zf, zp, [(L * (j + .5) / k + rng.uniform(-.1, .1), zf + 2.2, w, h, .9, 2) for j in range(k)], 0, 1, 8 if inner else 6)
        fbox(S, f, -.1, L + .1, -.13, .3, zp - .2, zp + .06, 0)              # string course
        if L > 1.2: merlons(S, f, 0, L, zp, rng, H=H, wear=.42, w=1.35 if L > 3 else .9, gap=.95 if L > 3 else .5)
        else: fbox(S, f, 0, L, 0, .6, zp, zp + (H if i % 3 else .7), 0)
    S.face([(*p, zp) for p in pts], 3)


# ------------------------------------------------------------------ terrain
def terrain_fns(d, bx, hw):
    def falloff(x, y=0., k=1.): return d * math.exp(-abs((x - bx + 2.5 * ns(y * .12, x * .1, 2)) / (hw * k)) ** 4)
    def road_x(y): return 7 * ns(y * .008, 2.) * cl((-60 - y) / 60) if y < 0 else 9 * ns(y * .012, 5.) * cl((y - 25) / 40)
    def out(x, y):
        s = MOAT_OUT - y; k = ss(s, 4, 110); far = ss(s, 90, 520)
        z = k * (2.6 * ns(x / 75, y / 75, 1) + 1.0 * ns(x / 24, y / 24, 2) + .012 * s) + far * (17 * ns(x / 260, y / 260, 3) + 9)
        r = math.exp(-((x - road_x(y)) / 4.) ** 2); z += .16 * ns(x / 5, y / 5, 4) * (1 - r) * cl(s / 3)
        return z * (1 - .25 * r) - .12 * r
    def moat(x, y):
        c = (y - (MOAT_OUT + MOAT_IN) / 2) / 9.3
        base = MOAT_Z + 1.5 * abs(c) ** 3 + .35 * ns(x / 7, y / 7, 6) + .15 * ns(x / 2.2, y / 2.2, 7)
        return base + falloff(x, y, .9) * (7.1 + .5 * c - 1.5 * abs(c) ** 3 + .9 * ns(x / 4, y / 4, 8) + .35 * ns(x, y, 3) - .35 * (1 - c))     # filled with earth and stones (VM)
    def para(x, y): return PARA_Z + .14 * ns(x / 6, y / 6, 9) - .05
    def peri(x, y):
        z = PERI_Z + .16 * ns(x / 7, y / 6, 10)
        g = 1 - ss(abs(x), 3.2, 4.4)                                        # sunk road between outer and inner gate: assumed
        z += g * (PARA_Z + (PERI_Z - PARA_Z) * ss(y, OW_B + .5, -1.5) - PERI_Z)
        return z - d * 2.2 * ss(math.exp(-((y + 9.6) / 1.5) ** 4) * math.exp(-((x - bx) / (hw + 2)) ** 6), .1, .9)   # Giustiniani's trench (VM)
    def city(x, y):
        k = ss(y, 24, 180)
        ramp = (PERI_Z - CITY_Z) * (1 - ss(abs(x), 3.4, 6.5)) * (1 - ss(y, 6, 26))      # road up to the gate sill: assumed
        return CITY_Z + ramp + .12 * ns(x / 6, y / 6, 11) * (1 - .8 * (ramp > .1)) + k * (5 * ns(x / 110, y / 110, 12) + 1.2 * ns(x / 30, y / 30, 13)) + ss(y, 90, 520) * (26 + 16 * ns(x / 240, y / 240, 14))
    def mound(x, y):
        """Collapsed wall as one slope of debris over the stump of the outer wall."""
        f = falloff(x, y, 1.02); a = ss(y, -35 + 3 * ns(x * .15, 4), -18.2); b = 1 - ss(y, -17.2, -12.8)
        up = PARA_Z + (5.1 - PARA_Z) * a ** 1.15 if y < -17.5 else PERI_Z + .6 * b
        lump = .5 * ns(x * .28, y * .28, 15) + .28 * ns(x * .9, y * .9, 16) + .1 * ns(x * 2.4, y * 2.4, 17)
        low = PARA_Z if y < OW_B else PERI_Z
        return low - .6 + (up + .6 - low + lump * (.4 + a * b)) * f - max(0., MOAT_IN + .2 - y) * 1.6
    return dict(out=out, moat=moat, para=para, peri=peri, city=city, mound=mound, road=road_x, fall=falloff)


def axis(a, b, fine_a, fine_b, step, grow=1.22, cap=45, extra=()):
    v = [fine_a]; n = max(1, round((fine_b - fine_a) / step)); v = [fine_a + (fine_b - fine_a) * i / n for i in range(n + 1)]
    s = step
    while v[-1] < b - 1e-6: s = min(cap, s * grow); v.append(min(b, v[-1] + s))
    s = step
    while v[0] > a + 1e-6: s = min(cap, s * grow); v.insert(0, max(a, v[0] - s))
    return sorted(set(v) | {e for e in extra if a < e < b})


def sheet(name, xs, ys, fn, wear, mat, coll):
    X, Y = len(xs), len(ys); v = [(x, y, fn(x, y)) for y in ys for x in xs]
    f = [(j * X + i, j * X + i + 1, (j + 1) * X + i + 1, (j + 1) * X + i) for j in range(Y - 1) for i in range(X - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(mat); me.shade_smooth()
    me.attributes.new("wear", 'FLOAT', 'POINT').data.foreach_set("value", [wear(p[0], p[1]) for p in v])
    o = bpy.data.objects.new(name, me); coll.objects.link(o); return o


# ------------------------------------------------------------------ props (shared meshes, instanced)
def roof_face(M, pts, mat):
    a, b = Vector(pts[0]), Vector(pts[1]); t = (b - a).normalized(); n = (b - a).cross(Vector(pts[-1]) - a).normalized(); s = n.cross(t)
    M.face(pts, mat, [((Vector(p) - a).dot(t), (Vector(p) - a).dot(s)) for p in pts])

def gable(M, x0, x1, y0, y1, z, rise, o=.45, mat=1, wall=0, hip=0.):
    ym = (y0 + y1) / 2; e = z - o * rise / ((y1 - y0) / 2); X0, X1 = x0 - o, x1 + o; Y0, Y1 = y0 - o, y1 + o; r = z + rise
    roof_face(M, [(X0, Y0, e), (X1, Y0, e), (X1 - hip, ym, r), (X0 + hip, ym, r)], mat); roof_face(M, [(X1, Y1, e), (X0, Y1, e), (X0 + hip, ym, r), (X1 - hip, ym, r)], mat)
    if hip: roof_face(M, [(X1, Y0, e), (X1, Y1, e), (X1 - hip, ym, r)], mat); roof_face(M, [(X0, Y1, e), (X0, Y0, e), (X0 + hip, ym, r)], mat)
    else:
        M.face([(x1, y0, z), (x1, y1, z), (x1, ym, r - .12)], wall); M.face([(x0, y1, z), (x0, y0, z), (x0, ym, r - .12)], wall)
    M.face([(X0, Y0, e - .08), (X0, Y1, e - .08), (X1, Y1, e - .08), (X1, Y0, e - .08)], 2)

def house(rng, m, coll, i):
    M = kit.Mesh(); w, d, h = rng.uniform(7, 11), rng.uniform(5, 6.5), rng.choice([2.9, 3.1, 5.4]); c = [(0, -d / 2), (w, -d / 2), (w, d / 2), (0, d / 2)]
    for k in range(4):
        f = Fr(c[k], c[(k + 1) % 4]); ops = []
        if k in (0, 2):
            q = 3 if w > 8.5 else 2; dr = rng.randrange(q)
            ops = [(f.L * (j + .5) / q, 0 if j == dr and k == 0 else 1.1, 1.0 if j == dr and k == 0 else .75, 2.0 if j == dr and k == 0 else 1.0, .22, 2) for j in range(q)]
        elif rng.random() < .6: ops = [(f.L / 2, 1.2, .7, .95, .22, 2)]
        if h > 4:
            facade(M, f, 0, f.L, -1.5, 2.8, ops, 3); facade(M, f, 0, f.L, 2.8, h, [(o[0], 3.7, .75, 1.0, .2, 2) for o in ops], 0)
        else: facade(M, f, 0, f.L, -1.5, h, ops, 0 if i % 2 else 3)
    gable(M, 0, w, -d / 2, d / 2, h, d * .27, hip=rng.choice([0, 0, d * .5]))
    if i % 3 == 0:
        M.box(w * .55, w - .3, d / 2, d / 2 + 3.4, -1.5, 2.3, 3); roof_face(M, [(w - 0, d / 2 + 3.8, 2.2), (w * .55 - .3, d / 2 + 3.8, 2.2), (w * .55 - .3, d / 2 - .01, 3.3 if h > 4 else 2.85), (w, d / 2 - .01, 3.3 if h > 4 else 2.85)], 1)
    M.box(w * .2, w * .2 + .55, .3, .85, h, h + d * .27 + .7, 3)
    o = M.obj(f"house_{i}", [m["plaster"], m["roof"], m["dark"], m["stone_o"]], coll); return o

def church(m, coll, loc, rot):
    """Small middle-Byzantine cross-in-square church; generic type, not a specific building."""
    M = kit.Mesh(); W, L, h = 9.0, 11.5, 6.2                      # stone 0, roof 1, dark 2, brick 3
    c = [(-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2)]
    for k in range(4):
        f = Fr(c[k], c[(k + 1) % 4]); q = f.L / 3
        facade(M, f, 0, f.L, -2, h - 1.4, [(q / 2, 1.8, .8, 2., .4, 2), (f.L / 2, 0 if k in (0, 3) else 1.8, 1.5 if k in (0, 3) else 1., 2.9 if k in (0, 3) else 2.2, .4, 2), (f.L - q / 2, 1.8, .8, 2., .4, 2)], 0, 3, 8)
        panel(M, f, 0, f.L, h - 1.4, h, 0)
    for s in (0, 1):                                              # cross arms with gables
        a = 2.3; X = (L / 2 + .06) if s == 0 else a; Y = a if s == 0 else W / 2 + .06; T = 8.6
        pts = [(-X, -Y), (X, -Y), (X, Y), (-X, Y)]
        for k in range(4):
            f = Fr(pts[k], pts[(k + 1) % 4]); end = (k in (1, 3)) if s == 0 else (k in (0, 2))
            if end: facade(M, f, 0, f.L, h - 1.4, T, [(f.L / 2, h - .9, 1.7, 2.5, .3, 2)], 0, 3, 10)
            else: panel(M, f, 0, f.L, h - 1.4, T, 0)
        if s == 0: gable(M, -X, X, -Y, Y, T, 1.5, .25)
        else:
            K = kit.Mesh(); gable(K, -Y, Y, -X, X, T, 1.5, .25)
            for fc, mt in zip(K.f, K.m): M.face([(-K.v[i].y, K.v[i].x, K.v[i].z) for i in fc], mt, [K.uv[i] for i in fc])
    for sx in (-1, 1):
        for sy in (-1, 1):                                        # corner bays, lean-to roofs
            x0, x1, y0, y1 = sx * 2.1, sx * (L / 2 + .3), sy * 2.1, sy * (W / 2 + .3)
            q = [(x0, y1, h - .1), (x1, y1, h - .1), (x1, y0, h + 1.1), (x0, y0, h + 1.1)]; roof_face(M, q if sx * sy < 0 and sy > 0 or sx * sy > 0 and sy < 0 else [q[1], q[0], q[3], q[2]], 1)
    oct_ = [(2.45 * math.cos(math.pi * (2 * i + 1) / 8), 2.45 * math.sin(math.pi * (2 * i + 1) / 8)) for i in range(8)]
    for i in range(8):
        f = Fr(oct_[i], oct_[(i + 1) % 8]); facade(M, f, 0, f.L, 8.4, 12.3, [(f.L / 2, 10.0, .75, 1.9, .35, 2)], 0, 3, 8)
    dome = [(2.95, 12.2)] + [(2.8 * math.cos(a * math.pi / 14), 12.3 + 2.3 * math.sin(a * math.pi / 14)) for a in range(8)]; dome[-1] = (0, 14.6)
    M.lathe(dome, 32, mat=1)
    for y, r in ((0, 1.7), (-3.1, 1.05), (3.1, 1.05)):            # east apses
        M.lathe([(r, -2), (r, 5.0 if r > 1.5 else 4.0)], 20, origin=(L / 2, y, 0), mat=0); M.lathe([(r + .2, 4.95 if r > 1.5 else 3.95), (0, 6.6 if r > 1.5 else 5.0)], 20, origin=(L / 2, y, 0), mat=1)
    M.box(-.05, .05, -.05, .05, 14.5, 15.8, 4); M.box(-.05, .05, -.4, .4, 15.2, 15.3, 4)
    o = M.obj("church", [m["stone"], m["roof"], m["dark"], m["brick"], m["iron"]], coll, smooth_angle=35); o.location = loc; o.rotation_euler.z = rot; return o

def tree(rng, m, coll, i, cypress=False, far=False):
    S = Scatter(); T = kit.Mesh()
    if cypress:
        T.prism([(.16 * math.cos(a), .16 * math.sin(a)) for a in (0, 1.26, 2.51, 3.77, 5.03)], -.4, 6); pts = []
        for _ in range(520):
            z = rng.random() ** 1.2; a = rng.uniform(0, 6.28); r = 1.15 * (1 - z) ** .7 * min(1, z * 9 + .3) * rng.uniform(.75, 1.05); pts.append(((r * math.cos(a), r * math.sin(a), .7 + 9.3 * z), (math.cos(a), math.sin(a), .9)))
        S.add(leaves(rng, pts, .62), (0, 0, 0), tint=.05)
    else:
        H = rng.uniform(1.5, 2.1); T.prism([(.17 * math.cos(a), .17 * math.sin(a)) for a in (0, 1.05, 2.09, 3.14, 4.19, 5.24)], -.4, H + .6, scale_top=.6); blobs = []
        for k in range(8):
            a = k * 2.4 + rng.random(); r = rng.uniform(.4, 1.5); c = Vector((r * math.cos(a), r * math.sin(a), H + rng.uniform(.6, 2.3))); blobs.append((c, rng.uniform(.65, 1.15)))
            b = Vector((0, 0, H)); q = (c - b).cross(Vector((0, 0, 1))).normalized() * .05; T.face([b - q, b + q, c + q * .4, c - q * .4]); w = Vector((0, 0, .05)); T.face([b - w, b + w, c + w * .4, c - w * .4])
        for c, R in blobs:
            pts = []
            for _ in range(34 if far else 105):
                n = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized(); pts.append((c + n * R * rng.uniform(.65, 1.05), n + Vector((0, 0, .5))))
            S.add(leaves(rng, pts, .62 if far else .34), (0, 0, 0), tint=cl(rng.gauss(.45 + .2 * (c.z - H - 1), .2)))
    l = S.obj(f"tree_{i}", [m["leaf"], m["bark"]], coll); b = T.obj("t", [m["leaf"], m["bark"]], coll, merge=False)
    b.data.polygons.foreach_set("material_index", [1] * len(b.data.polygons))
    bm = bmesh.new(); bm.from_mesh(l.data); bm.from_mesh(b.data); bm.to_mesh(l.data); bm.free(); bpy.data.objects.remove(b); return l


# ------------------------------------------------------------------ the model
def door(C, m, name, loc, w, spring, r, side, open_, th=.14):
    """One leaf, its own object with the origin on the hinge: animate rotation_euler.z (0 shut; opens towards the city)."""
    M = kit.Mesh(); n = 8; us = [w * i / n for i in range(n + 1)]; top = lambda u: spring + (math.sqrt(max(0, r * r - (r - u) ** 2)) if r else 0)
    out = [(0, .02), (w, .02)] + [(u, top(u)) for u in reversed(us)]; e = -side
    for y, k in ((0, 1), (th, -1)): M.face([(u * e, y, z) for u, z in out][::k * (1 if e > 0 else -1)], 0)
    for p, q in zip(out, out[1:] + out[:1]): M.face([(p[0] * e, 0, p[1]), (p[0] * e, th, p[1]), (q[0] * e, th, q[1]), (q[0] * e, 0, q[1])], 0)
    k = 0; z = .35
    while z < spring + r * .6:
        u1 = w - .05; u0 = 0 if z < spring else r - math.sqrt(max(0, r * r - (z - spring) ** 2)) + .08; M.box(min(u0 * e, u1 * e), max(u0 * e, u1 * e), -.035, 0, z, z + .11, 1)
        for i in range(max(2, int((u1 - u0) / .3))): c = (u0 + .15 + i * .3) * e; M.box(c - .035, c + .035, -.075, -.03, z + .02, z + .09, 1)
        z += .62
    for i in range(1, int(w / .26)): M.box(i * .26 * e - .008, i * .26 * e + .008, -.004, .002, .05, top(i * .26) - .03, 2)
    o = M.obj(name, [m["door"], m["iron"], m["dark"]], C, merge=False); o.location = loc; o.rotation_euler.z = -side * math.radians(87) * open_; return o


def build(collection, x0=-250., x1=250., damage=0., cutaway=False, detail=1.0, bridge=True, city=True, seed=1453, gate_open=0., postern_open=.6, mines=False):
    """detail scales grass, ivy and small rubble. With cutaway the model ends at x = x1 in a clean section facing +X;
    mines=True adds an attackers' tunnel and a counter-tunnel to the section (they meet at y = MEET_Y);
    choose x1 between towers (tower centres: +-10.5, +-76.5, +-142.5 ... inner; +-43.5, +-109.5 ... outer)."""
    rng = random.Random(seed); m = mats(); C = collection; d = cl(damage); bx = BREACH_X; hw = BREACH_HW * (.45 + .55 * d)
    if not (x0 < bx - hw - 12 and x1 > bx + hw + 14): d = 0.
    T = terrain_fns(d, bx, hw); Yo, Yc = (-88., 34.) if cutaway else (-760., 620.)
    SM = [m["stone"], m["brick"], m["dark"], m["path"], m["ashlar"], m["door"], m["iron"]]; SO = [m["stone_o"]] + SM[1:]
    I, O, W = kit.Mesh(), kit.Mesh(), kit.Mesh()                    # inner wall, outer wall, moat works
    skinI, skinO, core = kit.Mesh(), kit.Mesh(), kit.Mesh()
    blocks, grass, ivy, logs, hides, balls = (Scatter() for _ in range(6))
    F = lambda y, a=x0, b=x1: Fr((a, y), (b, y)); B = lambda y, a=x0, b=x1: Fr((b, y), (a, y))
    inside = lambda x, r: x0 + r <= x <= x1 - r

    # ---------------- inner wall
    itw = [x for x in sorted(inner_towers()) if inside(x, 6.5)]; itower_w = {}
    for x in itw:
        r = random.Random(int(x * 10) + 7); gate = abs(x) < 20; k = r.random()
        w = 11.0 if gate else r.uniform(10.2, 12.); kind = "sq" if gate or k < .68 else "poly"          # mostly square (VM, WP)
        itower_w[x] = (w, kind, IW_WALK, 20.6 + (0.4 if gate else r.uniform(-.6, .4)), -8.2 + r.uniform(-.6, .8), r)   # 17.4-18.5 m above the terrace, projection ~8 m (VM 57-60 ft, 18-34 ft)
    hit = 76.5 if d else None
    for x, (w, kind, zf, zp, yf, r) in itower_w.items():
        poly = ring_poly(w, yf, IW_B + .5, kind)
        if x == hit: continue
        tower(I, x, poly, PERI_Z, zf, zp, r, (1.25, 2.9), back_z=CITY_Z)
    spans, cur = [], x0
    for x in itw: spans.append((cur, x - itower_w[x][0] / 2)); cur = x + itower_w[x][0] / 2
    spans.append((cur, x1))
    top_i = Top(IW_WALK, lambda x: 8.0 + 1.0 * ns(x * .33, 31) + .8 * ns(x * 1.1, 32) + (1 - d) * 6 + 6.5 * ss(abs(x - bx + 3.5), 2.2, 6.5) + 4 * ss(abs(x - bx + 3.5), 7, 9))
    for a, b in spans:
        if b - a < .5: continue
        if a < 0 < b and b - a < 12:                               # the gate
            f, g = F(IW_F, a, b), B(IW_B, a, b); c = f.L / 2; zt = IW_WALK + .5
            facade(I, f, 0, f.L, PERI_Z - 1, zt, [(c, PERI_Z, 4.2, 5.0, IW_B - IW_F, None)], 0, None, 14); facade(I, g, 0, g.L, CITY_Z - 1.5, zt, [(c, PERI_Z, 4.2, 5.0, .01, None)], 0, 1, 14)
            for s in (-1, 1): fbox(I, f, c + s * 2.65 - .55, c + s * 2.65 + .55, -.35, .1, PERI_Z - .8, PERI_Z + 3.1, 4); fbox(I, f, c + s * 2.65 - .7, c + s * 2.65 + .7, -.5, .1, PERI_Z + 3.0, PERI_Z + 3.4, 4)
            arch_ring(I, f, c, PERI_Z + 2.9, 2.1, 4, 14, .7, .3); arch_ring(I, f, c, PERI_Z + 2.9, 2.8, 1, 14, .36, .16)
            fbox(I, f, c - 1.5, c + 1.5, -.07, .1, PERI_Z + 6.3, PERI_Z + 7.2, 4)                          # inscription slab: assumed
            for s in (-1, 1): door(C, m, f"inner_gate_door_{'L' if s < 0 else 'R'}", (s * 2.1, IW_F + 1.6, PERI_Z), 2.09, 2.9, 2.1, s, gate_open)
            I.box(a, b, IW_F, IW_B, zt - .01, zt, 3); merlons(I, f, 0, f.L, zt, rng, wear=.1); continue
        broken = d and a < bx < b
        f, g = F(IW_F, a, b), B(IW_B, a, b)
        if broken:
            tf = Top(IW_WALK, lambda u: top_i(a + u)); tf.full = IW_WALK
            shots = [(rng.uniform(4, b - a - 4), rng.uniform(6.5, 12.5), rng.uniform(.6, 1.5)) for _ in range(int(9 * d))]
            block_wall(skinI, core, f, 0, f.L, PERI_Z - 1, tf, IW_B - IW_F, rng, holes=shots, seed=3.)
            panel(I, g, 0, g.L, CITY_Z - 1.5, PERI_Z - .9, 0)
            merlons(I, f, 0, f.L, IW_WALK, rng, keep=lambda u: top_i.fn(a + u) > IW_WALK + .9, wear=.75)
            n = int(f.L / 1.5)
            for i in range(n):
                u, v = a + f.L * i / n, a + f.L * (i + 1) / n
                if min(top_i(u), top_i(v)) >= IW_WALK - .02: I.face([(u, IW_F, IW_WALK + .01), (v, IW_F, IW_WALK + .01), (v, IW_B, IW_WALK + .01), (u, IW_B, IW_WALK + .01)], 3)
        else:
            if a < POSTERN_X - 1 and POSTERN_X + 1 < b:
                for h, lo_, dep in ((f, PERI_Z - 1, IW_B - IW_F), (g, CITY_Z - 1.5, .01)):
                    u = POSTERN_X - a if h is f else b - POSTERN_X
                    panel(I, h, 0, u - 1.2, lo_, IW_WALK, 0, 2.6); panel(I, h, u + 1.2, h.L, lo_, IW_WALK, 0, 2.6); facade(I, h, u - 1.2, u + 1.2, lo_, IW_WALK, [(u, PERI_Z + .1, 1.25, 2.3, dep, None)], 0, 1, 8)
                door(C, m, "postern_door", (POSTERN_X + .625, IW_F + .45, PERI_Z + .1), 1.24, 1.675, .0, 1, postern_open)
                fbox(I, f, POSTERN_X - a - .625, POSTERN_X - a + .625, .4, .75, PERI_Z + 1.78, PERI_Z + 2.4, 5)        # fixed head over the leaf
                for k in range(10): I.box(POSTERN_X - .9, POSTERN_X + .9, IW_B - .02, IW_B + 1.2 + k * .32, CITY_Z - 1, PERI_Z + .1 - k * .29, 0, 3)
            else: panel(I, f, 0, f.L, PERI_Z - 1, IW_WALK, 0, 2.6); panel(I, g, 0, g.L, CITY_Z - 1.5, IW_WALK, 0, 4.)
            n = max(1, round(f.L / 4))
            for i in range(n): u, v = a + f.L * i / n, a + f.L * (i + 1) / n; I.face([(u, IW_F, IW_WALK), (v, IW_F, IW_WALK), (v, IW_B, IW_WALK), (u, IW_B, IW_WALK)], 3)
            merlons(I, f, 0, f.L, IW_WALK, rng); fbox(I, g, 0, g.L, 0, .35, IW_WALK - .02, IW_WALK + .4, 0)
        if b - a > 25 or abs(a) < 20 or abs(b) < 20:               # stairs at right angles to the wall on masonry ramps, beside the gates (VM)
            for sx in ([a + 5] if a > 0 else [b - 5]):
                if cutaway and sx > x1 - 5: continue
                k = 40; rise = (IW_WALK - CITY_Z) / k; run = .33
                for i in range(k): I.box(sx - 1.6, sx + 1.6, IW_B - .02 + (i * run if i else 0), IW_B + (i + 1) * run, CITY_Z - 1, IW_WALK - i * rise, 0, 3)
                for s in (-1.75, 1.5):
                    for i in range(0, k, 4): I.box(sx + s, sx + s + .25, IW_B, IW_B + (i + 4) * run, CITY_Z - 1, IW_WALK - (i + 0) * rise + .55 - 1.1 * (i > 0) * 0, 0)

    # ---------------- struck inner tower
    fill = kit.Mesh()
    if d and hit in itower_w:
        w, kind, zf, zp, yf, r = itower_w[hit]; pts = [(hit + a, b) for a, b in ring_poly(w, yf, IW_B + .5, "sq")]
        def tz(x, y):                                              # the corner facing the breach and the enemy is gone
            q = ((x - hit) * .85 + (y + 1.5) * .62) / 8
            return 14.6 + 11.5 * q - (1 - d) * -8 + 1.9 * ns(x * .28, y * .28, 41) + 1.0 * ns(x * .9, y * .9, 42)
        for i in range(4):
            f = Fr(pts[i], pts[(i + 1) % 4]); t = Top(zp, lambda u, f=f: tz(*f.P(u, .4, 0)[:2])); voids = []
            if i < 3: voids = [(f.L * (j + .5) / 3, zf + 2.2, 1.25, 2.9) for j in range(3)]
            block_wall(skinI, core, f, 0, f.L, (CITY_Z if i == 3 else PERI_Z) - 1, t, 1.7, r, voids=voids, holes=[(rng.uniform(1, f.L - 1), rng.uniform(6, 13), rng.uniform(.5, 1.3)) for _ in range(4 if i < 2 else 1)], seed=50. + i, back=True)
            for vu, vs, vw, vh in voids:
                if min(t.fn(vu - 1), t.fn(vu + 1)) > vs + vh + .8:
                    r_ = vw / 2 + .12; sp = vs + vh - vw / 2; arc = [(vu - r_ * math.cos(math.pi * k / 8), sp + r_ * math.sin(math.pi * k / 8)) for k in range(9)]
                    I.face([f.P(u, .2, z) for u, z in reversed([(vu - r_, vs - .1)] + arc + [(vu + r_, vs - .1)])], 2); arch_ring(I, f, vu, sp, vw / 2, 1, 8)
            merlons(I, f, 0, f.L, zp, r, keep=lambda u: t.fn(u) > zp + .8, wear=.8)
        cx0, cx1, cy0, cy1 = pts[0][0] + 1, pts[2][0] - 1, pts[1][1] + 1, pts[0][1] - 1; ks = 12
        for i in range(ks):                                        # rubble choking the inside
            for j in range(ks):
                q = [(cx0 + (cx1 - cx0) * (i + p) / ks, cy0 + (cy1 - cy0) * (j + s) / ks) for p, s in ((0, 0), (1, 0), (1, 1), (0, 1))]
                fill.face([(x, y, min(tz(x, y) - 1.6, 14.2) + .5 * ns(x * .8, y * .8, 44)) for x, y in q], 0)

    # ---------------- outer wall
    otw = [x for x in sorted(outer_towers()) if inside(x, 3.5)]; ow = 5.6          # small: WP ~4 m wide, assumed 5.6 to hold a chamber
    gatehere = x0 < -9 and x1 > 9; stops = [(x, ow) for x in otw] + ([(-5.6, 4.6), (5.6, 4.6)] if gatehere else []); stops.sort()
    ruin = 43.5 if d else None
    for i, (x, w) in enumerate(stops):
        r = random.Random(int(x * 10) + 3); g = abs(x) < 9
        kind = "sq" if g or round((abs(x) - 43.5) / 66) % 2 == 0 else "round"                             # alternately square and crescent (VM)
        zp = OW_WALK + 2.7 + r.uniform(-.35, .45); yf = OW_F - (3.2 if g else 4.4)                        # 10.5-11.5 m high (VM 30-35 ft; WP 12-14 m), projection 4.4 m (VM ~16 ft)
        if x == ruin: continue
        tower(O, x, ring_poly(w, yf, OW_B + .3, kind), PARA_Z, OW_WALK - .9, zp, r, (.7, 1.5), H=1.6, back_z=PERI_Z, inner=False)
    top_o = Top(OW_WALK, lambda x: 2.6 + 1.5 * ns(x * .4, 21) + .9 * ns(x * 1.3, 22) + (1 - d) * 3 + 6.6 * ss(abs(x - bx), hw * .82, hw * 1.12) + 2.5 * ss(abs(x - bx), hw * 1.1, hw * 1.3))
    lo, hi = bx - hw - 11, bx + hw + 13
    cur = x0
    for x, w in stops + [(None, 0)]:
        a, b = cur, (x - w / 2 if x is not None else x1); cur = x + w / 2 if x is not None else 0
        if b - a < .4: continue
        if a < 0 < b and gatehere:
            f, g = F(OW_F, a, b), B(OW_B, a, b); c = f.L / 2; zt = OW_WALK + .4
            facade(O, f, 0, f.L, PARA_Z - 1, zt, [(c, PARA_Z, 3.4, 4.7, 1.0, 5)], 0, None, 12); facade(O, g, 0, g.L, PARA_Z - 1, zt, [(c, PARA_Z, 3.5, 4.9, .9, 5)], 0, 1, 12)
            for s in (-1, 1): fbox(O, f, c + s * 2.05 - .35, c + s * 2.05 + .35, -.2, .1, PARA_Z - .5, PARA_Z + 3.0, 4)
            arch_ring(O, f, c, PARA_Z + 3.0, 1.7, 4, 12, .6, .2)
            for k in range(5): fbox(O, f, c - 1.7, c + 1.7, .9, 1.02, PARA_Z + .4 + k * .85, PARA_Z + .5 + k * .85, 6)
            O.box(a, b, OW_F, OW_B, zt - .01, zt, 3); merlons(O, f, 0, f.L, zt, rng, H=1.6, wear=.1); continue
        # split the span into intact and block-laid pieces
        cuts = [a] + [c for c in ((lo, hi) if d else ()) if a < c < b] + [b]
        for p, q in zip(cuts, cuts[1:]):
            f, g = F(OW_F, p, q), B(OW_B, p, q); L = f.L
            if d and p >= lo - .01 and q <= hi + .01:
                tf = Top(OW_WALK, lambda u: top_o(p + u))
                block_wall(skinO, core, f, 0, L, PARA_Z - 1, tf, OW_B - OW_F, rng, holes=[(rng.uniform(0, L), rng.uniform(1.5, 6.5), rng.uniform(.5, 1.2)) for _ in range(int(L / 5))], seed=12., spall=1.2)
                merlons(O, f, 0, L, OW_WALK, rng, th=.5, keep=lambda u: top_o.fn(p + u) > OW_WALK + .7, wear=.8, w=1.2, gap=.8)
                n = max(1, int(L / 1.5))
                for i in range(n):
                    u, v = p + L * i / n, p + L * (i + 1) / n
                    if min(top_o(u), top_o(v)) >= OW_WALK - .02: O.face([(u, OW_F, OW_WALK + .01), (v, OW_F, OW_WALK + .01), (v, OW_B, OW_WALK + .01), (u, OW_B, OW_WALK + .01)], 3)
                continue
            n = max(1, round(L / 4.2)); s = L / n
            panel(O, f, 0, L, PARA_Z - 1, PERI_Z + .7, 0, 2.6)
            facade(O, f, 0, L, PERI_Z + .7, OW_WALK, [((i + .5) * s, PERI_Z + 1.0, .24, 1.0, .4, 2) for i in range(n)], 0, None, 4)       # loopholes (VM)
            facade(O, g, 0, L, PERI_Z - 1, OW_WALK, [((i + .5) * s, PERI_Z - .1, 2.5, 2.3, 1.3, 0) for i in range(n)], 0, 1, 8)            # arched chambers behind (VM)
            for i in range(n): O.face([(p + s * i, OW_F, OW_WALK), (p + s * (i + 1), OW_F, OW_WALK), (p + s * (i + 1), OW_B, OW_WALK), (p + s * i, OW_B, OW_WALK)], 3)
            merlons(O, f, 0, L, OW_WALK, rng, th=.5, w=1.2, gap=.8, wear=.38)
            for sx in ([p + L * .3] if L > 20 else []):            # steps up from the inner terrace: assumed
                for i in range(9): O.box(sx + i * .32, sx + 3.2, OW_B, OW_B + 1.2, PERI_Z - .5, PERI_Z + (i + 1) * .3, 0, 3)
    if d and ruin in otw:
        pts = [(ruin + a, b) for a, b in ring_poly(ow, OW_F - 4.4, OW_B + .3, "sq")]
        for i in range(4):
            f = Fr(pts[i], pts[(i + 1) % 4]); t = Top(OW_WALK + 2.7, lambda u, f=f: 5.6 - .95 * (f.P(u, 0, 0)[0] - ruin) + .35 * (f.P(u, 0, 0)[1] - OW_F) + 1.5 * ns(f.P(u, 0, 0)[0] * .6, f.P(u, 0, 0)[1] * .6, 61) + (1 - d) * 5)
            block_wall(skinO, core, f, 0, f.L, PARA_Z - 1, t, 1.3, rng, seed=70. + i, spall=1.0)
        core.face([(p[0] * .8 + ruin * .2, p[1] * .8 + (OW_F - 1) * .2, 4.1) for p in pts], 0)

    # ---------------- gate road, flank walls, bridge
    if gatehere:
        for s in (-1, 1): O.box(s * 4.9 - .5, s * 4.9 + .5, OW_B, -8.0, PARA_Z - 1, PERI_Z + 2.6, 0)        # passage walls across the terrace (VM describes them at the gates)
        for s in (-1, 1): merlons(O, Fr((s * 4.9 - s * .5, -8.) if s < 0 else (4.4, OW_B), (4.9 - .5, -8.) if s > 0 else (-4.4, OW_B)), 0, 8.8, PERI_Z + 2.6, rng, H=1.2, base=.4, th=.5)
        if bridge:                                                 # bridge form assumed: masonry arches, no parapet towers. In 1453 the real ones were probably broken down.
            ya, yb = MOAT_OUT - 2, MOAT_IN + 1.6; hwid = 2.7
            for f in (Fr((hwid, ya), (hwid, yb)), Fr((-hwid, yb), (-hwid, ya))):
                mid = f.L / 2; facade(W, f, 0, f.L, MOAT_Z - 1.5, .62, [(mid + k * 6.1, MOAT_Z - 1.4, 4.4, 7.2, hwid, None) for k in (-1, 0, 1)], 0, 1, 12)
                fbox(W, f, 0, f.L, 0, .4, .6, 1.5, 0); fbox(W, f, 0, f.L, -.08, .48, 1.5, 1.66, 4)
            for i in range(10): W.box(-hwid, hwid, ya + (yb - ya) * i / 10, ya + (yb - ya) * (i + 1) / 10, .5, .66, 3)

    # ---------------- moat works: scarp, counterscarp, breastwork, cross-dams
    gap = lambda x, r=3.: gatehere and abs(x) < r
    fillz = lambda x: d and abs(x - bx) < hw * .75
    for y, up, face in ((MOAT_OUT, .12, B), (MOAT_IN, PARA_Z, F)):
        f = face(y); g = F(y - .6) if face is B else None
        pa, pb = (bx - hw - 6, bx + hw + 6) if d else (x1, x1)     # facing 5 ft thick (VM); block-laid and broken where the moat was filled
        for a, b in ((x0, pa), (pb, x1)):
            if b - a > .5: h = face(y, a, b); panel(W, h, 0, h.L, MOAT_Z - 1, up, 0, 3.)
        if d:
            h = face(y, pa, pb); tp = Top(up, lambda u, h=h, up=up, y=y: up + .9 - 3.4 * d * ss(T["fall"](h.P(u, 0, 0)[0], y, .85), .1, .6) + .9 * ns(u * .5, y)); block_wall(skinO, core, h, 0, h.L, MOAT_Z - 1, tp, 1.4, rng, seed=y, spall=.5, back=False)
        n = round(f.L / 4)
        if face is B:
            for i in range(n):
                p, q = x0 + f.L * i / n, x0 + f.L * (i + 1) / n
                if d and q > pa and p < pb: continue
                W.face([(p, MOAT_OUT - .7, up), (q, MOAT_OUT - .7, up), (q, MOAT_OUT, up), (p, MOAT_OUT, up)], 0); W.face([(p, MOAT_OUT - .7, -.6), (q, MOAT_OUT - .7, -.6), (q, MOAT_OUT - .7, up), (p, MOAT_OUT - .7, up)], 0)
        for i in range(int(f.L / 11)):                            # buttresses (VM)
            x = x0 + 5 + i * 11 + rng.uniform(-1, 1)
            if gap(x, 5) or x > x1 - 2 or (d and abs(x - bx) < hw): continue
            s = 1 if face is B else -1; q = [(x - .7, y), (x - .7, y + s * 1.1), (x + .7, y + s * 1.1), (x + .7, y)]
            W.prism(q if s < 0 else q[::-1], MOAT_Z - 1, up - 1.6, 0, scale_top=.86)
    parts = [(x0, -2.7), (2.7, x1)] if gatehere else [(x0, x1)]
    for a, b in parts:                                             # breastwork, battlement 2 m high (VM 6.5 ft, WP 1.5 m)
        L = b - a; f = F(MOAT_IN, a, b); k = max(1, round(L / 24)); W_ = L / k
        for i in range(k):
            u0, u1 = i * W_, (i + 1) * W_; xm = a + (u0 + u1) / 2
            f2 = F(MOAT_IN, a + u0, a + u1)
            merlons(W, f2, 0, W_, PARA_Z - .15, rng, H=2.1, base=1.15, th=.8, w=1.15, gap=.75, wear=.5, keep=(lambda u, o=a + u0: abs(o + u - bx) > hw * .78 + 1.5 * ns((o + u) * .7, 3)) if d else None)
    x = -231. - 66 * 14
    while x < x1 - 2:
        if x > x0 + 2 and not gap(x, 8) and not (d and abs(x - bx) < hw + 4):                             # cross-dams, sharp-topped (VM)
            for i in range(8):
                p, q = MOAT_OUT + 2.325 * i, MOAT_OUT + 2.325 * (i + 1); z = lambda y: -1.3 + .12 * ns(y, x)
                for s in (-1, 1):
                    e = [(x + s * 1.3, p, MOAT_Z - 1), (x + s * 1.3, q, MOAT_Z - 1), (x + s * .75, q, -2.6), (x + s * .75, p, -2.6), (x, q, z(q)), (x, p, z(p))]
                    a_, b_ = [e[0], e[1], e[2], e[3]], [e[3], e[2], e[4], e[5]]
                    for h in (a_, b_): W.face(h if s > 0 else h[::-1], 0)
        x += 66.

    # ---------------- ground
    ex = (0, 0) if cutaway else (900, 900); fa, fb = max(x0, -330), min(x1, 330)
    xs = axis(x0 - ex[0], x1 + ex[1], fa, fb, 2.0, extra=(-4.4, -3.8, -3.2, 3.2, 3.8, 4.4)); xw = [x for x in axis(x0, x1, fa, fb, 1.6, cap=8, extra=(-4.6, -4.1, -3.7, -3.2, 3.2, 3.7, 4.1, 4.6))]
    if cutaway: xs = xw
    rd = lambda x, y, w=2.6: math.exp(-((x - T["road"](y)) / w) ** 4)
    wo = lambda x, y: max(.95 * rd(x, y), .35 * math.exp(-(MOAT_OUT - y) / 5), .9 * T["fall"](x, y, .9) * math.exp(-(MOAT_OUT - y) / 26))
    sheet("ground_outside", xs, sorted(set([-y for y in axis(-MOAT_OUT + .6, -Yo, -MOAT_OUT + .6, 110 if not cutaway else -Yo, 1.8)])), T["out"], wo, m["terrain"], C)
    sheet("moat_floor", xw, axis(MOAT_OUT, MOAT_IN, MOAT_OUT, MOAT_IN, 1.0), T["moat"], lambda x, y: max(.12, T["fall"](x, y, .8)), m["terrain"], C)
    sheet("outer_terrace", xw, axis(MOAT_IN + .3, OW_F + .2, MOAT_IN + .3, OW_F + .2, 1.4), T["para"], lambda x, y: max(rd(x, y, 3), .42 * math.exp(-abs(y - OW_F + 2) / 2), T["fall"](x, y, 1.15)), m["terrain"], C)
    sheet("inner_terrace", xw, axis(OW_B - .2, IW_F + .2, OW_B - .2, IW_F + .2, .8), T["peri"], lambda x, y: max(rd(x, y, 3.5), .55 * math.exp(-((y + 13) / 1.6) ** 2), T["fall"](x, y, 1.2)), m["terrain"], C)
    sheet("ground_city", xs, axis(IW_B - .2, Yc, IW_B - .2, min(Yc, 90), 1.8), T["city"], lambda x, y: max(.95 * rd(x, y), .8 * math.exp(-((y - 23 - 2 * ns(x * .03, 8)) / 2.6) ** 4), .75 * (ns(x / 34, y / 34, 77) > .22) * (y > 40)), m["terrain"], C)
    if not cutaway:                                                # beyond the ends of the wall: a plain bank joining both grounds
        for a, b in ((x0 - 900, x0), (x1, x1 + 900)):
            sheet("bank", axis(a, b, a if a == x1 else b - 20, b if a != x1 else a + 20, 5, cap=45), axis(MOAT_OUT - .6, IW_B, MOAT_OUT - .6, IW_B, 4), lambda x, y: T["out"](x, MOAT_OUT - .6) + (T["city"](x, IW_B) - T["out"](x, MOAT_OUT - .6)) * ss(y, MOAT_OUT, IW_B), lambda x, y: .1, m["terrain"], C)
    if d: sheet("breach_mound", axis(bx - hw * 1.6, bx + hw * 1.6, bx - hw * 1.6, bx + hw * 1.6, .5), axis(-37.9, -12.4, -37.9, -12.4, .45), T["mound"], lambda x, y: 1., m["terrain"], C)

    # ---------------- loose stone
    pebble = [tpl_stone(rng, 1, .8, .6, .25, .0) for _ in range(5)]; brickt = [tpl_stone(rng, .36, .3, .05, .05, .1), tpl_stone(rng, .22, .3, .05, .12, .1)]; bricks = Scatter()
    st = [tpl_stone(rng, *s) for s in ((.62, .5, .36), (.55, .42, .34), (.8, .5, .36), (.45, .4, .3), (.62, .3, .36), (.36, .3, .2))]
    def ground(x, y):
        if y < MOAT_OUT: return T["out"](x, y)
        if y < MOAT_IN: return T["moat"](x, y)
        z = T["para"](x, y) if y < OW_F else T["peri"](x, y) if y < IW_F else T["city"](x, y)
        return max(z, T["mound"](x, y)) if d and -37.9 < y < -12.4 and abs(x - bx) < hw * 1.6 else z
    def drop(x, y, s, sink=.15, tilt=3.14):
        blocks.add(rng.choice(st), (x, y, ground(x, y) + sink * s), rrot(rng, tilt), s, cl(rng.gauss(.45, .24)))
    if d:
        for _ in range(int(2300 * d * detail)):                   # the slope of the breach
            x = bx + rng.gauss(0, hw * .62); y = -18.5 - abs(rng.gauss(0, 7.2)) if rng.random() < .8 else rng.uniform(-17.5, -12.5)
            if y < -56 or not x0 < x < x1 or ns(x * .3, y * .3, 90) < -.12: continue
            drop(x, y, rng.choice([.3, .4, .45, .55, .65, .8, .95, 1.15]), rng.uniform(-.12, .16))
        for _ in range(int(9000 * d * detail)):                   # small broken stone, mortar lumps, brick
            x = bx + rng.gauss(0, hw * .66); y = rng.uniform(-55, -37) if rng.random() < .28 else -18 - abs(rng.gauss(0, 8.5)) if rng.random() < .8 else rng.uniform(-17, -9)
            if not x0 < x < x1 or T["fall"](x, y, 1.3) < .1: continue
            if rng.random() < .13: bricks.add(rng.choice(brickt), (x, y, ground(x, y) + .02), rrot(rng, .6), rng.uniform(.8, 1.1), rng.random())
            else: blocks.add(rng.choice(pebble), (x, y, ground(x, y)), rrot(rng), .07 + .3 * rng.random() ** 2.5, cl(rng.gauss(.4, .2)))
        for _ in range(int(650 * d * detail)): drop(bx + rng.gauss(0, hw * .42), rng.uniform(-57, -37), rng.choice([.4, .5, .7, .9, 1.1]))
        for _ in range(int(900 * d * detail)):                    # foot of the inner wall and tower
            k = rng.random(); x = bx - 3.5 + rng.gauss(0, 5.5) if k < .55 else hit + rng.gauss(-3.5, 4.5); y0_ = 0. if k < .55 else -8.4; drop(x, y0_ - abs(rng.gauss(0, 2.3)), rng.choice([.5, .7, .9, 1, 1.2]), .3)
        for _ in range(int(420 * d)): drop(bx + rng.gauss(0, hw * .6), rng.uniform(-42, -34), rng.choice([.3, .4, .5, .7, .9]), 0.)
        for _ in range(170): x = bx - 3.5 + rng.gauss(0, 4); drop(x, IW_B + abs(rng.gauss(0, 2.5)), rng.choice([.6, .9, 1.1]))
        for _ in range(int(1500 * detail)):                       # stones held in the broken core
            v = core.v[rng.randrange(len(core.v))]
            if v.z > PARA_Z + .5: blocks.add(rng.choice(st), v - Vector((0, 0, .15)), rrot(rng), rng.uniform(.3, .7), cl(rng.gauss(.35, .2)))
        for _ in range(int(8000 * detail)):
            v = core.v[rng.randrange(len(core.v))]
            if v.z > PARA_Z: blocks.add(rng.choice(pebble), v + Vector([rng.uniform(-.1, .1), rng.uniform(-.1, .1), rng.uniform(-.22, .0)]), rrot(rng), rng.uniform(.09, .34), cl(rng.gauss(.38, .2)))
        for _ in range(int(1500 * detail) if fill.v else 0):
            fc = fill.f[rng.randrange(len(fill.f))]; v = fill.v[fc[0]].lerp(fill.v[fc[2]], rng.random()); blocks.add(rng.choice(st + pebble), v, rrot(rng), rng.uniform(.25, .95), cl(rng.gauss(.35, .2)))
        chunkS, chunkC = kit.Mesh(), kit.Mesh()                   # wall fragments that came down in one piece
        for i, (x, y, L, H_) in enumerate(((49, -25, 3.4, 2.2), (57, -28.5, 2.6, 1.9), (66, -24.5, 3.8, 2.5), (73, -29, 2.4, 1.6), (62, -33, 2.0, 1.5), (54, -4.2, 2.8, 2.), (69, -12.0, 2.4, 1.8), (44, -31, 2.2, 1.6))):
            a, b = kit.Mesh(), kit.Mesh(); t = Top(99, lambda u, L=L, H_=H_, i=i: H_ * (1 - .55 * abs(2 * u / L - 1) ** 2) + .5 * ns(u * 1.5, i * 3.)); block_wall(a, b, Fr((0, 0), (L, 0)), 0, L, 0, t, 1.7, rng, seed=90. + i, spall=.5)
            R = (Matrix.Translation((x, y, ground(x, y) + .15)) @ Matrix.Rotation(rng.uniform(-.9, .9), 4, 'Z') @ Matrix.Rotation(rng.choice([-1, 1]) * rng.uniform(.45, 1.15), 4, 'X') @ Matrix.Rotation(rng.uniform(-.3, .3), 4, 'Y') @ Matrix.Translation((-L / 2, -.8, -.5)))
            for s, t_ in ((a, chunkS), (b, chunkC)):
                for fc in s.f: t_.face([R @ s.v[k] for k in fc], 0, [s.uv[k] for k in fc])
        chunkS.obj("fallen_masonry", [m["stone_o"]], C, merge=False); chunkC.obj("fallen_core", [m["core"]], C)
        ball = kit.Mesh(); ball.lathe([(.36 * math.sin(math.pi * k / 8) + (0 if k % 8 else 0), -.36 * math.cos(math.pi * k / 8)) for k in range(9)], 14); ball = tpl_mesh(ball)
        for _ in range(9): x, y = bx + rng.gauss(0, 14), rng.uniform(-34, -21); balls.add(ball, (x, y, ground(x, y) + .2), None, rng.uniform(.8, 1.1), .6)   # stone shot, 0.6-0.8 m
        stockade(rng, T, bx, hw, d, ground, logs, hides, C, m)
    for _ in range(int(500 * detail * (x1 - x0) / 500)):          # old fallen stones along every wall foot
        x = rng.uniform(x0, x1); y = rng.choice([OW_F - abs(rng.gauss(0, 1.2)), IW_F - abs(rng.gauss(0, 1.)), rng.uniform(MOAT_OUT + 1, MOAT_IN - 1)])
        if not gap(x, 4): drop(x, y, rng.uniform(.35, .85), .05, .5)

    # ---------------- plants
    gt = [tpl_grass(rng, 9, h) for h in (.2, .28, .38, .55)]
    ga, gb = max(x0, -150), min(x1, 160)
    for _ in range(int(23000 * detail * cl((gb - ga) / 310, .2, 1))):
        x = rng.uniform(ga, gb); k = rng.random()
        y = MOAT_OUT - .7 - abs(rng.gauss(0, 9)) if k < .30 else rng.uniform(MOAT_OUT, MOAT_IN) if k < .55 else rng.uniform(MOAT_IN + .9, OW_F) if k < .8 else rng.uniform(OW_B, IW_F) if k < .95 else rng.uniform(5, 20)
        if not (Yo < y < Yc) or ns(x * .13, y * .13, 88) < -.18 or (gap(x, 3.4)) or (d and T["fall"](x, y, 1.05) > .25): continue
        if any(abs(x - q) < r + .3 and y > yy for q, r, yy in [(q, 6.2, -9) for q in itw] if y < 5) or any(abs(x - q) < 3 and -23.8 < y < OW_B for q in otw): continue
        if y > IW_F and y < IW_B + .3: continue
        grass.add(rng.choice(gt), (x, y, ground(x, y)), Matrix.Rotation(rng.uniform(0, 6.3), 3, 'Z'), rng.uniform(.7, 1.25), cl(rng.gauss(.4, .28)))
    for _ in range(int(1500 * detail)):                           # weeds rooted in ledges and wall heads
        x = rng.uniform(ga, gb); y, z = rng.choice([(OW_F + .1, OW_WALK + .7), (MOAT_OUT - .3, .12), (IW_F + rng.uniform(.7, 1), IW_WALK), (OW_B - rng.uniform(.1, .5), OW_WALK), (MOAT_IN + .3, 1.6)])
        if d and abs(x - bx) < hw + 13 or gap(x, 17) or any(abs(x - q) < 6.3 for q in itw) or any(abs(x - q) < 3 for q in otw): continue
        grass.add(rng.choice(gt[:3]), (x, y, z), Matrix.Rotation(rng.uniform(0, 6.3), 3, 'Z'), rng.uniform(.6, 1), cl(rng.gauss(.35, .2)))
    def ivy_patch(f, uc, zb, h, w):
        pts = []; stems = [(uc + rng.gauss(0, w * .25), rng.uniform(.5, 1) * h, rng.uniform(-.25, .25)) for _ in range(9)]
        for _ in range(int(1050 * detail * h * w / 32)):
            u, H_, lean = rng.choice(stems); t = rng.random() ** 1.35; z = zb + t * H_; uu = u + lean * t * H_ + rng.gauss(0, .22 + .42 * (1 - t))
            if 0 < uu < f.L: pts.append((wob(f.P(uu, -.05 - rng.random() * .16, z)), f.n))
        if pts:
            for part in (pts[::3], pts[1::3], pts[2::3]):
                if part: ivy.add(leaves(rng, part, .27), (0, 0, 0), tint=rng.uniform(.1, .8))
    for a, b in spans:
        if b - a > 20 and not (d and a < bx < b) and rng.random() < .8: f = F(IW_F, a, b); ivy_patch(f, rng.uniform(2, f.L - 2), PERI_Z - .2, rng.uniform(4, 8.5), rng.uniform(4, 8))
    for x in otw + [q for q in itw if abs(q) > 20]:
        if x in (ruin, hit) or rng.random() < .45: continue
        big = x in itw; h = itower_w[x][0] / 2 if big else ow / 2
        if big: f = Fr((x - h, itower_w[x][4]), (x + h, itower_w[x][4])) if itower_w[x][1] == "sq" else None
        else: f = Fr((x + ow / 2 + .1, OW_F), (x + ow / 2 + 9, OW_F))
        if f and not (d and abs(x - bx) < hw + 20): ivy_patch(f, rng.uniform(.5, f.L * .6), (PERI_Z if big else PARA_Z) - .2, rng.uniform(4, 7.), 4.)
    f = B(MOAT_OUT)
    for _ in range(int((x1 - x0) / 20)): ivy_patch(F(MOAT_IN), rng.uniform(0, f.L), MOAT_Z + 1, rng.uniform(4, 6.4), rng.uniform(3, 7))

    # ---------------- city side and country
    if city and not cutaway:
        P = kit.collection("shared_props", C); pr = [house(rng, m, P, i) for i in range(6)]; tr = [tree(rng, m, P, i) for i in range(4)]; tf = [tree(rng, m, P, 20 + i, far=True) for i in range(4)]; cy = tree(rng, m, P, 9, True)
        for o in pr + tr + tf + [cy]: o.hide_render = o.hide_viewport = True
        used = []; free = lambda x, y, r: abs(x - T["road"](y)) > r + 3 and all(math.hypot(x - a, y - b) > r + c for a, b, c in used)
        ch = (19., 94.); used.append((*ch, 13)); church(m, C, (*ch, T["city"](*ch)), .25)
        hamlets = [(24, 52), (-24, 66), (-92, 60), (62, 96), (120, 58), (-150, 90), (185, 100), (-215, 62), (14, 128), (-70, 150), (95, 165), (235, 60), (-20, 210), (150, 230), (-160, 215), (-300, 120), (320, 130), (60, 280)]
        for hx, hy in hamlets:
            for _ in range(rng.randint(3, 7)):
                x, y = hx + rng.gauss(0, 13), hy + rng.gauss(0, 9)
                if y < 34 or not free(x, y, 8): continue
                used.append((x, y, 7.5)); s = rng.choice(pr); kit.instance(s, "house", C, (x, y, T["city"](x, y) + .1), rng.gauss(0, .35) + rng.choice([0, 0, 1.57, 3.14]), rng.uniform(.9, 1.08))
        def plant(s, x, y, k, g=None): kit.instance(rng.choice(tf) if s in tr and (y > 72 or y < -120) else s, "tree", C, (x, y, (g or T["city"])(x, y) - .05), rng.uniform(0, 6.3), k)
        for ox, oy, nx, ny in ((55, 44, 8, 4), (-60, 42, 7, 3), (-125, 46, 6, 4), (150, 110, 7, 5), (-8, 92, 4, 5), (30, 150, 7, 5), (-120, 130, 7, 5), (210, 40, 6, 4), (-190, 120, 6, 4)):
            for i in range(nx):
                for j in range(ny):                               # orchards in rows
                    x, y = ox + i * 6 + rng.gauss(0, .5), oy + j * 6 + rng.gauss(0, .5)
                    if rng.random() < .9 and free(x, y, 1.6): plant(rng.choice(tr), x, y, rng.uniform(.75, 1.1))
        for _ in range(85):
            x, y = rng.uniform(-330, 330), 40 + abs(rng.gauss(0, 130))
            if free(x, y, 1.6): plant(rng.choice(tr + [cy]), x, y, rng.uniform(.9, 1.6))
        for k in range(5): plant(cy, ch[0] - 4 + k * 5.2, ch[1] - 11 - .5 * k, rng.uniform(.8, 1.1))
        for _ in range(46):
            x, y = rng.uniform(-420, 420), MOAT_OUT - 45 - abs(rng.gauss(0, 150))
            if abs(x - T["road"](y)) > 5: plant(rng.choice(tr), x, y, rng.uniform(.5, 1.3), T["out"])
        G = kit.Mesh()                                             # field and garden walls of robbed stone
        for ox, oy, w, h_ in ((48, 38, 60, 32), (-68, 37, 50, 24), (-134, 38, 44, 36), (143, 100, 52, 42), (22, 142, 54, 42)):
            q = [(ox, oy), (ox + w, oy), (ox + w, oy + h_), (ox, oy + h_)]
            for k in range(4):
                f = Fr(q[k], q[(k + 1) % 4]); n = int(f.L / 2.5)
                for i in range(n):
                    p = f.P(f.L * (i + .5) / n, 0, 0)
                    if rng.random() < .1 or abs(p[0] - T["road"](p[1])) < 3: continue
                    z = T["city"](p[0], p[1]); fbox(G, f, f.L * i / n, f.L * (i + 1) / n, 0, .5, z - .8, z + 1.1 + rng.uniform(-.25, .15), 0)
        G.obj("garden_walls", [m["stone_o"]], C)

    if cutaway: section(x1, T, m, C, Yo, Yc, mines)
    # ---------------- objects
    for M, n, ms, mg in ((I, "inner_wall", SM, True), (O, "outer_wall", SO, True), (W, "moat_works", SO, True), (skinI, "inner_broken", [m["stone"]], False), (skinO, "outer_broken", [m["stone_o"]], False), (core, "broken_core", [m["core"]], True), (fill, "tower_fill", [kit.mat_plain("debris", (.20, .15, .10), 1., .45, 1.8, bump=.8)], True)):
        if M.v:
            if not cutaway: M.v = [Vector(wob(v)) for v in M.v]
            else: M.v = [Vector((v.x, *wob(v)[1:])) if v.x < x1 - .5 else v for v in M.v]
            M.obj(n, ms, C, merge=mg)
    blocks.obj("rubble", [m["block"]], C); bricks.obj("loose_bricks", [m["lbrick"]], C); grass.obj("grass", [m["grass"]], C); ivy.obj("ivy", [m["ivy"]], C)
    logs.obj("stockade_timber", [m["log"]], C, 40); hides.obj("stockade_hides", [m["hide"]], C, 60); balls.obj("shot", [m["block"]], C, 60)
    return dict(LAYOUT, inner_towers=itw, outer_towers=otw)


def stockade(rng, T, bx, hw, d, ground, logs, hides, C, m):
    """Giustiniani's repair: palisade faced with hides, backed by earth, stones and branches (VM); earth-filled barrels as
    battlements are in the popular and eyewitness tradition (USER)."""
    def pole(n=7, taper=.8):
        M = kit.Mesh(); M.prism([(math.cos(6.283 * i / n), math.sin(6.283 * i / n)) for i in range(n)], 0, 1, scale_top=taper, bottom=True); return tpl_mesh(M)
    P = pole(); Pt = pole(6, .25)
    def stick(a, b, r, tp=P, tint=None):
        a, b = Vector(a), Vector(b); q = (b - a).to_track_quat('Z', 'Y').to_matrix(); L = (b - a).length
        v = tp[0] * np.array([r, r, L]); logs.add((v, tp[1]), a, q, 1., cl(rng.gauss(.45, .25)) if tint is None else tint)
    a, b = bx - hw * .98, bx + hw * .98; line = lambda x: -17.7 + .7 * ns(x * .16, 71) + .25 * ns(x * .6, 72); crest = lambda x: max(ground(x, line(x)), 3.6)
    x = a
    while x < b:                                                   # uneven stakes, some split or leaning
        y = line(x) + rng.gauss(0, .07); z = crest(x); r = rng.uniform(.10, .19); h = (rng.uniform(1.9, 2.6) if ns(x * .35, 75) > .05 else rng.uniform(1.0, 1.7)) * (.45 if rng.random() < .07 else 1)
        lean = rng.gauss(0, .09); stick((x, y, z - .8), (x + lean * h, y + rng.gauss(.05, .1), z + h), r)
        if rng.random() < .75: t = (x + lean * h, y, z + h - .02); stick(t, (t[0], t[1], t[2] + r * 2.4), r * .78, Pt)
        x += r * 2 + abs(rng.gauss(.02, .07)) + (.5 if rng.random() < .05 else 0)
    x = a
    while x < b - 3:                                               # rails and raking props
        L = rng.uniform(3, 5.5)
        for k in (.55, 1.35):
            if rng.random() < .85: stick((x, line(x) - .22, crest(x) + k + rng.gauss(0, .12)), (x + L, line(x + L) - .22, crest(x + L) + k + rng.gauss(0, .15)), rng.uniform(.07, .11))
        if rng.random() < .8: stick((x + 1, line(x) - rng.uniform(1.4, 2.4), crest(x) - .9), (x + 1.2, line(x) - .1, crest(x) + 1.5), .1)
        x += L * .8
    for _ in range(620):                                           # brushwood packed into the bank and spilling over it
        x = rng.uniform(a, b); y = line(x) + rng.uniform(-.7, 1.4); z = crest(x) + (rng.uniform(0, .5) if y < line(x) else rng.uniform(.9, 1.9)); an = rng.gauss(0, .5) + rng.choice([0, 3.14]); L = rng.uniform(.8, 2.2)
        stick((x, y, z), (x + math.cos(an) * L, y + math.sin(an) * L * .6, z + rng.gauss(.1, .3)), rng.uniform(.015, .035), Pt, rng.uniform(.3, 1))
    sheet("stockade_bank", axis(a - 1, b + 1, a - 1, b + 1, .5), axis(-18.2, -13.2, -18.2, -13.2, .35),
          lambda x, y: ground(x, y) - .35 + (2.1 + .3 * ns(x * .7, y * .9, 73) + .15 * ns(x * 2, y * 2, 74)) * ss(y, line(x) - .1, line(x) + .5) * (1 - ss(y, line(x) + 1.7, line(x) + 3.9)) * ss(x, a - 1, a + 2) * (1 - ss(x, b - 2, b + 1)), lambda x, y: 1., m["terrain"], C)
    M = kit.Mesh(); prof = [(0, 0), (.30, 0), (.36, .25), (.385, .5), (.36, .75), (.30, 1.), (.27, 1.), (.27, .93), (0, .97)]
    M.lathe(prof, 16, mat=0)                                       # wine barrel ~1.0 m high: assumed
    for z, r in ((.08, .325), (.27, .372), (.73, .372), (.92, .325)): M.lathe([(r, z - .025), (r + .012, z - .025), (r + .012, z + .025), (r, z + .025)], 16, mat=1)
    for k, (f, mm) in enumerate(zip(M.f, M.m)):
        if mm == 0 and all(M.v[i].z > .92 for i in f) and any(math.hypot(M.v[i].x, M.v[i].y) < .1 for i in f): M.m[k] = 2
    br = M.obj("barrel", [kit.mat_wood("barrel_oak", (.23, .145, .08), 2), m["iron"], m["soil"]], C, smooth_angle=40); br.location = (bx, line(bx) + .8, crest(bx) + 1.6); x = a + 1.5
    while x < b - 1:
        if rng.random() < .82: o = kit.instance(br, "barrel", C, (x, line(x) + .75 + rng.gauss(0, .1), crest(x) + 1.62 + rng.gauss(0, .06)), rng.uniform(0, 6), rng.uniform(.92, 1.12)); o.rotation_euler.x, o.rotation_euler.y = rng.gauss(0, .06), rng.gauss(0, .06)
        x += rng.choice([.86, .9, .95, 1.8])
    for x, y, t in ((bx - 9, -21.5, 1.5), (bx + 6, -23.2, 1.45), (bx + 11, -20.6, 1.2), (bx - 3, -26, 1.6)):      # knocked off by shot
        o = kit.instance(br, "barrel", C, (x, y, ground(x, y) + .35), rng.uniform(0, 6)); o.rotation_euler.x = t
    for k in range(8):                                            # ox and sheep hides hung over the stakes
        x = a + 2 + (b - a - 4) * (k + rng.uniform(-.4, .4)) / 7; w, h = rng.uniform(1.3, 2.1), rng.uniform(1.2, 1.8); nx, nz = 9, 8; v, f = [], []; zt = crest(x) + rng.uniform(1.9, 2.3)
        for j in range(nz + 1):
            for i in range(nx + 1):
                s, t = i / nx * 2 - 1, j / nz; ww = w / 2 * (1 + .13 * math.cos(t * 9.4) - .12 * t + .25 * ns(t * 2.3, k * 3.1, s > 0)); X = x + s * ww + .08 * ns(t * 4, k)
                v.append((X, line(X) - .33 - .13 * ns(X * 2.2, t * 1.5, k) - .1 * math.sin(X * 5 + k) * t, zt - t * h * (1 - .18 * abs(s) ** 3 * math.cos(s * 9)) - .12 * abs(ns(X * 1.3, k)) - .12 * ns(s * 2.5 + k, t * 3)))
        for j in range(nz):
            for i in range(nx): q = j * (nx + 1) + i; f += [(q, q + nx + 1, q + 1), (q + 1, q + nx + 1, q + nx + 2)]
        hides.add((np.array(v), np.array(f)), (0, 0, 0), tint=rng.random())


def tunnel(y):
    """(floor, roof) of the mine at y, or None. Attackers come from outside, the counter-mine from a shaft in the city."""
    j = .13 * ns(y * .9, 81); k = .16 * ns(y * 1.1, 82)
    if y < MEET_Y: fl = -10.6 + 6.4 * (1 - ss(y, -90, -60)); return fl + j, fl + 1.75 + k
    if y < MEET_Y + 1.1: k += .35 * (y - MEET_Y) / 1.1 - .3; j -= .28 * (1 - (y - MEET_Y) / 1.1)
    if y < 13.2: fl = -10.2 + .9 * ss(y, -8, 12); return fl + j, fl + 1.9 + k
    if y < 15.2: return -9.4 + j, 50.
    return None


def section(x, T, m, C, Yo, Yc, mines=False):
    """Clean cross-section at x: soil, moat revetments, both walls with skins, core and through-going brick bands."""
    S = kit.Mesh(); X = x                                          # 0 stone 1 brick 2 core 3 soil 4 ashlar
    def q(y0, y1, z0, z1, mat): S.face([(X, y0, z0), (X, y1, z0), (X, y1, z1), (X, y0, z1)], mat, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)])
    def wall(y0, y1, z0, z1, skin=.55, seed=0):
        r = random.Random(seed); z = z0
        while z < z1 - .01:
            k = math.floor(z / COURSE + 1e-6); e = min(z1, (k + 1) * COURSE)
            if k % 5 == 0: q(y0, y1, z, e, 1)                      # bands run through the thickness (VM)
            else:
                a, b = [min(skin * f, (y1 - y0) * .42) for f in ((1.25, .75) if k % 2 else (.75, 1.25))]; a += r.uniform(-.06, .06); b += r.uniform(-.06, .06)
                q(y0, y0 + a, z, e, 4); q(y0 + a, y1 - b, z, e, 2); q(y1 - b, y1, z, e, 4)
            z = e
    bot = SECT_BOT
    found = 2.4                                                    # foundations: depth assumed
    solids = [(MOAT_OUT - 1.5, MOAT_OUT, MOAT_Z - 1.2, .12), (MOAT_IN, MOAT_IN + 1.5, MOAT_Z - 1.2, PARA_Z), (OW_F - .3, OW_B + .3, PARA_Z - found, PARA_Z - .4), (IW_F - .5, IW_B + .5, CITY_Z - found - 1.4, CITY_Z - .2)]
    for i, s in enumerate(solids): wall(*s, seed=i)
    wall(MOAT_IN, MOAT_IN + .8, PARA_Z, 2.55, .3, 8); wall(OW_F, OW_B, PARA_Z - .4, OW_WALK, .5, 9); wall(OW_F, OW_F + .5, OW_WALK, OW_TOP, .2, 10)
    wall(IW_F, IW_B, CITY_Z - .2, IW_WALK, .62, 11); wall(IW_F, IW_F + .62, IW_WALK, IW_TOP, .25, 12); wall(IW_B - .35, IW_B, IW_WALK, IW_WALK + .4, .14, 13)
    for y0, y1, z0, z1 in ((MOAT_IN, MOAT_IN + .8, PARA_Z - .2, 2.55), (OW_F, OW_F + .5, OW_WALK, OW_TOP), (IW_F, IW_F + .62, IW_WALK, IW_TOP)):   # end on a merlon
        S.box(X - 1.1, X - .002, y0 + .001, y1 - .001, z0, z1 - .001, 0)
    brk = [MOAT_OUT - 1.5, MOAT_OUT, MOAT_IN, MOAT_IN + 1.5, OW_F - .3, OW_F, OW_B, OW_B + .3, IW_F - .5, IW_F, IW_B, IW_B + .5]
    if mines: brk += [MEET_Y - .02, MEET_Y + .02, 13.2, 15.2]
    ys = sorted(set([Yo + (Yc - Yo) * i / 160 for i in range(161)] + brk))
    def H(y):
        if y < MOAT_OUT: return T["out"](X, min(y, MOAT_OUT - .6))
        return T["moat"](X, y) if y < MOAT_IN else T["para"](X, y) if y < OW_F else T["peri"](X, y) if y < IW_B else T["city"](X, y)
    for a, b in zip(ys, ys[1:]):
        c = (a + b) / 2; ha, hb = H(a + 1e-4), H(b - 1e-4); s = next((s for s in solids if s[0] < c < s[1]), None); top = (ha, hb)
        def poly(z0, za, zb):
            t = (tunnel(a + 1e-4), tunnel(b - 1e-4)) if mines and z0 == bot else (None, None)
            if None in t: return face_(z0, z0, za, zb)
            face_(z0, z0, t[0][0], t[1][0])
            if t[0][1] < za: face_(t[0][1], t[1][1], za, zb)
            r0, r1 = min(t[0][1], za), min(t[1][1], zb); D = lambda y: X - 2.0 - .3 * ns(y * .8, 83); n = 3
            K = lambda y, z: (D(y) + .18 * ns(y * 2, z * 2, 84), y, z)
            for i in range(n):                                     # back wall of the gallery, floor, roof
                e0, e1, g0, g1 = [p + (q_ - p) * w / n for p, q_, w in ((t[0][0], r0, i), (t[0][0], r0, i + 1), (t[1][0], r1, i), (t[1][0], r1, i + 1))]
                S.face([K(a, e0), K(b, g0), K(b, g1), K(a, e1)], 3)
            S.face([(X, a, t[0][0]), (X, b, t[1][0]), K(b, t[1][0]), K(a, t[0][0])], 3); S.face([K(a, r0), K(b, r1), (X, b, r1), (X, a, r0)], 3)
        def face_(z0, z1, za, zb): poly_(z0, z1, za, zb)
        def poly_(z0, z1, za, zb): S.face([(X, a, z0), (X, b, z1), (X, b, zb), (X, a, za)], 3, [(a, z0), (b, z1), (b, zb), (a, za)])
        if s:
            poly(bot, s[2], s[2])
            if not (OW_F < c < OW_B or IW_F < c < IW_B or MOAT_OUT - .7 < c < MOAT_OUT) and min(ha, hb) > s[3]: poly(s[3], ha, hb)
        else: poly(bot, ha, hb)
    if mines:
        for y in (13.2, 15.2): S.face([(X, y, -10.2 if y > 14 else -7.4), (X - 2.3, y, -10.2 if y > 14 else -7.4), (X - 2.3, y, H(y)), (X, y, H(y))], 3)
    if mines:
        L = Scatter(); P = kit.Mesh(); P.box(-.5, .5, -.5, .5, -.5, .5, bottom=True); P = tpl_mesh(P); r = random.Random(5)
        def beam(p, sx, sy, sz): L.add((P[0] * np.array([sx, sy, sz]), P[1]), p, Matrix.Rotation(r.gauss(0, .025), 3, 'X'), 1., cl(r.gauss(.5, .2)))
        y = -86.
        while y < 12.5:                                            # pit props every ~1.7 m with a cap and roof boards
            if abs(y - MEET_Y) > .8:
                fl, ro = tunnel(y); h = ro - fl
                for dx in (.16, 1.65): beam((X - dx, y, fl + h / 2 - .1), .15, .16, h)
                beam((X - .95, y, ro - .17), 1.95, .19, .17); beam((X - .9, y + .8, ro - .05), 1.2 + r.uniform(-.2, .2), 1.6, .05)
            y += 1.7
        for z in np.arange(-9., CITY_Z, .4): beam((X - .35, 14.95, z), .5, .06, .05)                        # shaft ladder
        for dx in (.1, .6): beam((X - dx, 14.95, -4.), .06, .07, 11.6)
        for y in (13.25, 15.15):
            for z in np.arange(-8.4, CITY_Z, 1.5): beam((X - 1., y, z), 2., .08, .22)
        L.obj("mine_timber", [m["log"]], C)
        heap = Scatter(); ts = [tpl_stone(r, 1, .8, .6, .25, 0) for _ in range(4)]
        for _ in range(900): y = r.choice([MEET_Y + r.gauss(0, 1.3), r.uniform(-85, 12)]); fl = tunnel(y)[0]; heap.add(r.choice(ts), (X - r.uniform(.05, 1.9), y, fl + .03), rrot(r), .05 + .25 * r.random() ** 3, r.random() * .5)
        heap.obj("mine_spoil", [m["block"]], C)
        em = bpy.data.materials.new("lamp_flame"); em.use_nodes = True; t = em.node_tree; t.nodes.clear(); e = t.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1, .55, .2, 1); e.inputs[1].default_value = 30.; t.links.new(e.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        for i, y in enumerate((-46., -28.5, -14., 3.)):            # oil lamps; delete or animate for a one-lamp shot
            z = tunnel(y)[1] - .55; K = kit.Mesh(); K.lathe([(0, 0), (.045, .03), (.03, .09), (0, .16)], 8); o = K.obj(f"lamp_{i}", [em], C); o.location = (X - 1.0, y, z)
            l = bpy.data.lights.new(f"mine_light_{i}", "POINT"); l.energy = 260; l.color = (1, .6, .28); l.shadow_soft_size = .08; q_ = bpy.data.objects.new(f"mine_light_{i}", l); q_.location = (X - .75, y, z); C.objects.link(q_)
    S.obj("section", [m["stone"], m["brick"], m["core"], m["soil"], m["ashlar"]], C, merge=False)


# ------------------------------------------------------------------ previews
if __name__ == "__main__":
    import time
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args or "all" in args: args = ["aerial", "moat", "breach", "city", "gate", "section", "time", "save"]
    ex = float(os.environ.get("WALLS_EXPOSURE", ".5"))
    def hq():
        e = bpy.context.scene.eevee
        if os.environ.get("WALLS_GI", "1") == "1":                 # ambient occlusion and one bounce: contact shadows in the shaded sides
            e.use_raytracing = True; e.ray_tracing_method = "SCREEN"; e.ray_tracing_options.resolution_scale = "2"; e.fast_gi_method = "GLOBAL_ILLUMINATION"; e.fast_gi_distance = 12.; e.ray_tracing_options.trace_max_roughness = 0.
    def scene(**k):
        kit.reset(); c = kit.collection("WALLS"); t = time.time(); r = build(c, **k); print(f"BUILD {k} {time.time() - t:.1f}s"); kit.lighting(sun_elev=21, sun_az=211); hq(); return r
    CAM = {"aerial": ((-66, -104, 36), (36, 2, 1), 28), "moat": ((-60, -58.6, 1.5), (-10, -16, 5.0), 22), "breach": ((38, -53, 6.5), (63, -14, 5.2), 30),
           "city": ((-52, 58, 17), (10, 2, 9), 28), "gate": ((-9, -52, 4.2), (2, -8, 6.5), 30), "breach2": ((74, -40, 3.4), (56, -16, 5.4), 30), "postern": ((-88.5, -12, 6.3), (-83.3, 0, 6.6), 30), "stockade": ((52, -30, 5.4), (61, -17.5, 6), 32)}
    main = [a for a in args if a in CAM]
    if main or "time" in args:
        scene(x0=-330. if "aerial" in main else -250., x1=430. if "aerial" in main else 250., damage=1.)
        for a in main: kit.camera(*CAM[a]); kit.render("walls_" + a, exposure=ex)
        if "time" in args:
            kit.camera(*CAM["moat"]); kit.render("walls_1080_moat", 1920, 1080, exposure=ex); kit.camera(*CAM["breach"]); kit.render("walls_1080_breach", 1920, 1080, exposure=ex)
    if "section" in args:
        scene(x0=-190., x1=-98., cutaway=True, mines=True); g = kit.Mesh(); g.box(-900, 900, -900, 900, SECT_BOT - .4, SECT_BOT - .02); g.obj("table", [kit.mat_plain("table", (.10, .085, .07), .9, .1, .2)], bpy.context.scene.collection)
        s = bpy.data.objects["sun"]; az, el = math.radians(318), math.radians(24); s.rotation_euler = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))).to_track_quat("Z", "Y").to_euler()
        kit.camera((-42, -62, 13), (-101, -23, .6), 30); kit.render("walls_section", exposure=ex)
        kit.camera((-74, -13, 11), (-98, -3.5, 7.5), 30); kit.render("walls_section_close", exposure=ex)
        kit.camera((-88.5, -27, -8.6), (-98, -20, -9.5), 26); kit.render("walls_mines", exposure=ex)
    if "save" in args:
        kit.reset(); a = kit.collection("WALLS_1453_damaged"); build(a, damage=1.); b = kit.collection("WALLS_intact"); build(b); c = kit.collection("WALLS_cutaway"); build(c, -190., -98., cutaway=True, mines=True)
        for q in (b, c): q.hide_render = q.hide_viewport = True
        kit.lighting(sun_elev=21, sun_az=211); hq(); kit.camera(*CAM["breach"]); kit.save("walls")
