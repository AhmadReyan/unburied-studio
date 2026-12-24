"""LF03 hero prop: Orban's great bronze bombard, 1453. RECONSTRUCTION - the gun does not survive.
Muzzle points to +Y (the city). Run: python blender/run_blender.py blender/build_cannon.py [views...]

SOURCES (see sources.md R7, R8, R19 and the model notes)
[K]  Kritoboulos I.127: 40 spans long, front bore 12 spans round (~0.76 m), powder chamber 4 spans round (~0.25 m), metal
     ~1 span (~0.20 m). LENGTH IS DISPUTED: 8.1 m (8-inch span), 7.4 m (Pertusi), 4.7 m (Samile); [D] is 5.2 m.
     I.135: bedded in timber and heavy stones, no wheels. Great beams laid beneath; a wooden stopper rammed on the powder.
[P]  Pears measured two surviving balls 88 in round = 0.71 m across. Weights in the sources: 1,200 to 1,900 lb.
[H]  G. Hollenback, BMGS 26 (2002): whether that stopper fitted the chamber (Riggs) or the bore (Lefroy) is DISPUTED.
[D]  Dardanelles Gun, 1464, Fort Nelson: 5.18-5.23 m long, chase 3.15 m, ball ~63 cm, chamber 24.8 cm, 16 lever sockets
     per ring, double end mouldings, 5 rounded mouldings on the chase and 3 on the breech, interlocking leaf bands,
     two parts screwed together (muslimheritage.com, Wikipedia, photographs). The guide for all FORM here.
[Do] Doukas: 30 wagons linked, 60 oxen, 200 men for the haul from Adrianople.
Everything else is "assumed". Whether Orban's own gun was in two parts is unknown; that is borrowed from [D].
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import kit
from mathutils import Vector, Matrix, noise

# ------------------------------------------------------------------ dimensions (metres)
LENGTH = 8.0            # [K] DISPUTED, see above
BORE_R = 0.38           # [K] 76 cm bore
WALL = 0.20             # [K]
BODY_R = BORE_R + WALL
CHAMBER_R = 0.125       # [K] 25 cm chamber; [D] has 24.8 cm
BREECH_R = 0.325        # [K] chamber + the same one-span wall, hence two outside diameters ([D] is thicker behind)
JOINT = -0.8            # chase 4.8 m : breech 3.2 m, the 60:40 split of [D]
SEAT = -0.3             # face the ball rests on; assumed
BALL_R = 0.355          # [P] 0.71 m; granite 2650 kg/m3 -> 497 kg (~1,100 lb)
ELEV = math.radians(3)  # assumed
AXIS_Z = 1.62           # bore axis above ground in the firing position; assumed
SECT = 16               # [D] lever sockets
MUZZLE, BREECH = 4.0, -4.0


# ------------------------------------------------------------------ materials (object / UV space: nothing swims in motion)
def _noise(n, vec, scale, detail=5.0, rough=0.55):
    return n("ShaderNodeTexNoise", Vector=vec, Scale=scale, Detail=detail, Roughness=rough).outputs[0]


def _attr(n, name):
    return n("ShaderNodeAttribute", props={"attribute_name": name}).outputs["Fac"]


def mat_bronze():
    """Months-old casting: brown skin, brighter worn relief, a little green in the hollows, soot at muzzle and vent."""
    m, n = kit._start("cannon_bronze")
    p = n("ShaderNodeTexCoord").outputs["Object"]
    cav, soot = _attr(n, "cav"), _attr(n, "soot")
    big, mid, fine = _noise(n, p, 1.3, 6), _noise(n, p, 9, 6, .65), _noise(n, p, 70, 4, .7)
    streak = _noise(n, n("ShaderNodeMapping", Vector=p, Scale=(9, 1.2, 9)).outputs[0], 1.5, 5)
    pits = n.ramp(n("ShaderNodeTexVoronoi", Vector=p, Scale=42.0).outputs[0], 0.0, 0.32)
    pitmask = n.ramp(mid, .56, .72)
    pits = n.math("MAXIMUM", pits, n.math("SUBTRACT", 1.0, pitmask))
    col = n.mix(n.ramp(mid, .25, .78), (.150, .088, .045, 1), (.245, .148, .074, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(big, .42, .66), .6), col, (.105, .066, .040, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(streak, .52, .72), .35), col, (.32, .205, .105, 1))
    green = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", cav, .42), n.math("MULTIPLY", mid, .75)), .50, .92), .55)
    col = n.mix(green, col, (.085, .135, .095, 1))
    col = n.mix(n.math("MULTIPLY", cav, .55), col, (.030, .024, .018, 1))
    col = n.mix(n.math("SUBTRACT", 1.0, pits), col, (.03, .025, .02, 1))
    sf = n.ramp(n.math("ADD", soot, n.math("MULTIPLY", n.math("SUBTRACT", streak, .5), 1.1)), .25, .85)
    sf = n.math("MULTIPLY", sf, n.ramp(soot, 0.0, .12))
    col = n.mix(sf, col, (.012, .011, .010, 1))
    dull = n.math("MAXIMUM", green, sf)
    rough = n.math("ADD", n.math("ADD", .34, n.math("MULTIPLY", mid, .26)), n.math("MULTIPLY", dull, .32), True)
    metal = n.math("SUBTRACT", .95, n.math("MULTIPLY", dull, .85), True)
    h = n.math("ADD", n.math("MULTIPLY", mid, .9), n.math("MULTIPLY", fine, .22))
    h = n.math("ADD", h, n.math("MULTIPLY", pits, .45))
    return kit._finish(m, n, col, rough, h, .42, .012, metal)


def mat_cut():
    """Freshly sawn bronze. One even golden colour (stripes of colour read as wood grain); the arcs left by the saw are only in the shine and the relief, with a few casting pores."""
    m, n = kit._start("cannon_cut_bronze")
    p = n("ShaderNodeTexCoord").outputs["Object"]
    d = n("ShaderNodeVectorMath", props={"operation": "LENGTH"}, i0=n("ShaderNodeVectorMath", props={"operation": "SUBTRACT"}, i0=p, i1=(0, 1.5, -5.5)).outputs[0]).outputs["Value"]      # wide arcs round a point below the gun
    saw = _noise(n, n("ShaderNodeCombineXYZ", i0=n.math("MULTIPLY", d, 120.)).outputs[0], 1.0, 4, .75)
    big, mid = _noise(n, p, 1.6, 4), _noise(n, p, 34., 4, .7)
    pore = n.math("MULTIPLY", n.math("SUBTRACT", 1., n.ramp(n("ShaderNodeTexVoronoi", Vector=p, Scale=20.0).outputs[0], .06, .13)), n.ramp(_noise(n, p, 4.0, 3), .52, .62))
    col = n.mix(n.ramp(big, .32, .70), (.315, .190, .082, 1), (.420, .265, .120, 1)); col = n.mix(n.math("MULTIPLY", n.ramp(mid, .42, .70), .45), col, (.205, .118, .050, 1))
    col = n.mix(n.math("MULTIPLY", pore, .85), col, (.05, .032, .018, 1))
    rough = n.math("ADD", .12, n.math("ADD", n.math("MULTIPLY", saw, .24), n.math("MULTIPLY", mid, .16)))
    h = n.math("ADD", n.math("ADD", n.math("MULTIPLY", saw, .30), n.math("MULTIPLY", mid, .35)), n.math("SUBTRACT", n.math("MULTIPLY", big, 3.), n.math("MULTIPLY", pore, .8)))
    return kit._finish(m, n, col, rough, h, .26, .008, .74)


def mat_timber(name="cannon_oak", a=(.030, .020, .013), b=(.092, .062, .039), grey=.45, mud=1.0):
    """Grain along UV v (metres). Each beam gets a random UV offset, so no two look alike."""
    m, n = kit._start(name)
    uv = n("ShaderNodeUVMap").outputs[0]
    warp = n("ShaderNodeMapping", Vector=uv, Scale=(34, 1.1, 1)).outputs[0]
    g = _noise(n, warp, 1.0, 7, .62)
    f = _noise(n, n("ShaderNodeMapping", Vector=uv, Scale=(90, 3, 1)).outputs[0], 1.0, 4, .6)
    crack = n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", _noise(n, n("ShaderNodeMapping", Vector=uv, Scale=(9, .35, 1)).outputs[0], 1.0, 3), .5)), .0, .009)
    tone = _noise(n, n("ShaderNodeMapping", Vector=uv, Scale=(.0, .05, 1)).outputs[0], 1.0, 1)
    col = n.mix(n.ramp(g, .2, .8), kit._rgba(a), kit._rgba(b))
    col = n.mix(n.math("MULTIPLY", n.ramp(tone, .35, .65), grey), col, (.105, .090, .074, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(f, .3, .7), .35), col, (.35, .30, .26, 1), "MULTIPLY")
    col = n.mix(n.math("ADD", crack, .35, True), (.040, .028, .020, 1), col)
    if mud:                                                      # splashed earth: thick near the ground, in patches higher up
        p = n("ShaderNodeTexCoord").outputs["Object"]; z = n("ShaderNodeSeparateXYZ", Vector=p).outputs[2]
        k = n.math("ADD", n.math("MULTIPLY", _noise(n, p, 2.1, 7, .68), 1.5), n.math("MULTIPLY", n.ramp(z, 1.5, .0), .55))
        col = n.mix(n.math("MULTIPLY", n.ramp(k, .84, 1.12), .85 * mud), col, n.mix(_noise(n, p, 23, 4), (.045, .029, .018, 1), (.115, .076, .046, 1)))
    h = n.math("ADD", n.math("ADD", n.math("MULTIPLY", g, .6), n.math("MULTIPLY", f, .3)), n.math("MULTIPLY", crack, .8))
    return kit._finish(m, n, col, .88, h, .5, .012)


def mat_endgrain():
    m, n = kit._start("cannon_endgrain")
    uv = n("ShaderNodeUVMap").outputs[0]
    d = n("ShaderNodeVectorMath", props={"operation": "LENGTH"}, i0=uv).outputs["Value"]
    w = _noise(n, uv, 7, 4)
    ring = n.math("SINE", n.math("ADD", n.math("MULTIPLY", d, 150.0), n.math("MULTIPLY", w, 14.0)))
    col = n.mix(n.ramp(ring, -1, 1), (.062, .042, .027, 1), (.100, .070, .045, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(w, .4, .7), .6), col, (.040, .030, .022, 1))
    s = n("ShaderNodeSeparateXYZ", Vector=uv); ang = n.math("ARCTAN2", s.outputs[1], s.outputs[0])
    chk = n.math("ABSOLUTE", n.math("SINE", n.math("ADD", n.math("MULTIPLY", ang, 2.5), n.math("MULTIPLY", w, 5.0))))
    chk = n.ramp(n.math("ADD", chk, n.math("MULTIPLY", d, .35)), .03, .11)                  # drying checks, closing outward
    col = n.mix(chk, (.022, .016, .012, 1), col)
    return kit._finish(m, n, col, .92, n.math("ADD", n.math("MULTIPLY", n.math("ADD", ring, w), .3), chk), .4, .008)


def mat_stone():
    """Dressed granite / marble shot: pale, speckled, with parallel chisel strokes whose direction changes by patch."""
    m, n = kit._start("cannon_ballstone")
    p = n("ShaderNodeTexCoord").outputs["Object"]
    cell = n("ShaderNodeTexVoronoi", Vector=p, Scale=5.5)
    rot = n("ShaderNodeVectorRotate", props={"rotation_type": "EULER_XYZ"}, Vector=p,
            Rotation=n("ShaderNodeVectorMath", props={"operation": "SCALE"}, i0=cell.outputs["Color"], Scale=6.0).outputs[0]).outputs[0]
    strokes = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=rot, Scale=(75, 6, 6)).outputs[0], Scale=1.0, Detail=2.0).outputs[0]
    sp, big = _noise(n, p, 55, 3, .7), _noise(n, p, 3.0, 6)
    col = n.mix(n.ramp(sp, .35, .65), (.125, .117, .107, 1), (.25, .235, .21, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(big, .42, .72), .65), col, (.20, .165, .125, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(strokes, .56, .70), .5), col, (.35, .335, .31, 1))
    return kit._finish(m, n, col, .93, n.math("ADD", strokes, n.math("MULTIPLY", sp, .35)), .6, .010)


def mat_soil():
    m, n = kit._start("cannon_soil")
    p = n("ShaderNodeTexCoord").outputs["Object"]
    a, b, c = _noise(n, p, .7, 7, .6), _noise(n, p, 5, 8, .7), _noise(n, p, 34, 5, .7)
    col = n.mix(n.ramp(a, .35, .65), (.135, .090, .054, 1), (.235, .165, .105, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(b, .4, .66), .6), col, (.30, .22, .15, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(c, .5, .3), .55), col, (.05, .035, .022, 1))
    return kit._finish(m, n, col, 1.0, n.math("ADD", b, n.math("MULTIPLY", c, .4)), .8, .07)


def mat_fieldstone():
    m, n = kit._start("cannon_fieldstone")
    p = n("ShaderNodeTexCoord").outputs["Object"]
    a, b, c = _noise(n, p, 5, 8, .68), _noise(n, p, 26, 6, .72), _noise(n, p, 1.6, 3)
    col = n.mix(n.ramp(a, .34, .66), (.075, .066, .056, 1), (.21, .19, .165, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(c, .45, .65), .6), col, (.17, .125, .080, 1))
    col = n.mix(n.math("MULTIPLY", n.ramp(b, .48, .32), .6), col, (.035, .031, .027, 1))
    return kit._finish(m, n, col, .95, n.math("ADD", a, n.math("MULTIPLY", b, .6)), .8, .035)


def mat_powder():
    m, n = kit._start("cannon_powder")
    p = n("ShaderNodeTexCoord").outputs["Object"]
    v = n("ShaderNodeTexVoronoi", Vector=p, Scale=110.0)
    return kit._finish(m, n, n.mix(v.outputs[0], (.055, .053, .052, 1), (.012, .012, .013, 1)), .75, v.outputs[0], .9, .01)


def mat_rope():
    m, n = kit._start("cannon_rope")
    uv = n("ShaderNodeUVMap").outputs[0]
    s = n("ShaderNodeSeparateXYZ", Vector=uv)
    tw = n.math("SINE", n.math("ADD", n.math("MULTIPLY", s.outputs[1], 190.0), n.math("MULTIPLY", s.outputs[0], 6.2832 * 3)))
    return kit._finish(m, n, n.mix(n.ramp(tw, -1, .6), (.09, .062, .035, 1), (.36, .27, .17, 1)), .95, tw, .7, .012)


def mat_iron():
    m, n = kit._start("cannon_iron")
    p = n("ShaderNodeTexCoord").outputs["Object"]
    a = _noise(n, p, 14, 6, .7)
    return kit._finish(m, n, n.mix(n.ramp(a, .4, .65), (.045, .042, .040, 1), (.14, .065, .032, 1)), .68, a, .5, .008, .55)


def mat_void():
    m, n = kit._start("cannon_void")
    return kit._finish(m, n, (.002, .002, .002, 1), 1.0)


_M = {}
def mats():
    try:
        if _M and all(m.name for m in _M.values()): return _M
    except ReferenceError:
        pass
    _M.clear()
    _M.update(bronze=mat_bronze(), cut=mat_cut(), oak=mat_timber(), end=mat_endgrain(), stone=mat_stone(), rock=mat_fieldstone(), soil=mat_soil(),
              powder=mat_powder(), rope=mat_rope(), iron=mat_iron(), void=mat_void(),
              pale=mat_timber("cannon_newwood", (.16, .10, .052), (.38, .26, .145), .15, 0))
    return _M


# ------------------------------------------------------------------ the gun
def _arc(y0, y1, r, h, k=7):
    """Half-round moulding standing h proud of r."""
    return [(y0 + (y1 - y0) * (1 - math.cos(math.pi * i / k)) / 2, r + h * math.sin(math.pi * i / k), .75 * (1 - math.sin(math.pi * i / k))) for i in range(k + 1)]


def _fill(path, step=.07):
    """Subdivide long runs so the casting unevenness has vertices to act on."""
    out = [path[0]]
    for a, b in zip(path, path[1:]):
        k = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        for i in range(1, k + 1):
            t = i / k
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, a[3] if i < k else b[3]))
    return out


def _P(pts, kind=0):
    return [(*p, kind) for p in pts]


def _ring_end(y, d, R, floor, body):
    """End assembly from its outer face at y, going in direction d: rim, socket groove, collar, stepped moulding."""
    s = lambda t: y + d * t
    c = .012
    return (_P([(s(0), R - c, .1), (s(c), R, 0), (s(.09), R, 0), (s(.10), R - c, .1), (s(.10), floor, 1)]) +
            [(s(.10), floor, 1, 1), (s(.13), floor, 1, 1), (s(.27), floor, 1, 1), (s(.30), floor, 1, 1)] +
            _P([(s(.30), floor, 1), (s(.30), R - .01 - c, .1), (s(.30 + c), R - .01, 0), (s(.375), R - .01, 0), (s(.385), R - .02, .2),
                (s(.385), body + .068, .7), (s(.40), body + .068, .1), (s(.425), body + .062, 0), (s(.435), body + .035, .7), (s(.465), body + .030, .1), (s(.475), body, .9)]))


BANDS = {"barrel": [(-.325, -.025), (3.225, 3.525)], "chamber": [(-3.525, -3.225)]}
RINGS = {"barrel": [.03, .815, 1.60, 2.385, 3.17], "chamber": [-3.17, -2.41, -1.72]}     # [D] 5 and 3
THREAD = [(JOINT + .06 + i * .045, .485 if i % 2 else .450) for i in range(10)]            # screw joint after [D]; shown in the section


def _paths():
    def body(part, R):
        out = []
        for y in RINGS[part]:
            out += _P([(y - .062, R, .5)] + _arc(y - .050, y + .050, R, .042) + [(y + .062, R, .5)])
        return out
    barrel = _ring_end(JOINT, 1, .72, .60, BODY_R) + body("barrel", BODY_R) + list(reversed(_ring_end(MUZZLE, -1, .72, .60, BODY_R)))
    barrel += _P([(MUZZLE, .70, .1), (MUZZLE, .415, .2), (MUZZLE - .02, .392, .3), (MUZZLE - .05, BORE_R, .4), (SEAT, BORE_R, .9), (SEAT, .47, .9)])
    barrel += _P([(y, r + .003, .9) for y, r in reversed(THREAD)]) + _P([(JOINT, .455, .9), (JOINT, .708, .1)])
    j = JOINT - .014                                              # a hand-cut joint never closes perfectly
    ch = _P([(BREECH + .025, 0, .1), (BREECH + .025, .34, .3), (BREECH, .37, .1)]) + _ring_end(BREECH, 1, .49, .365, BREECH_R) + body("chamber", BREECH_R)
    cone = [(-1.66 + .37 * i / 12, BREECH_R + .145 * (i / 12) ** 1.8, .25) for i in range(13)]     # flare to the joint; assumed
    ch += _P(cone) + list(reversed(_ring_end(j, -1, .705, .555, .47)))
    ch += _P([(j, .45, .6)]) + _P([(y, r - .003, .9) for y, r in THREAD]) + _P([(SEAT - .004, .44, .9), (SEAT - .004, CHAMBER_R + .012, .9), (SEAT - .02, CHAMBER_R, .9), (-3.24, CHAMBER_R, .9), (-3.30, .08, .9), (-3.31, 0, .9)])
    return _fill(barrel), _fill(ch)


def _thetas():
    """Samples clustered on the edges of the 16 socket bars. A bar is centred on every sector."""
    w = .20
    ts = [-.5, -.42, -.33, -.25, -w - .012] + [w * math.sin(math.pi / 2 * i / 5) for i in range(-5, 6)] + [w + .012, .25, .33, .42]
    return [(s + t) * 2 * math.pi / SECT for s in range(SECT) for t in ts]


def _bar(theta):
    t = (theta * SECT / (2 * math.pi) + .5) % 1 - .5
    return math.sqrt(max(0, 1 - (t / .20) ** 2)) ** .8


def _cast(y, r, th, amp=1.0):
    """Uneven hand casting: slow waves plus knocks."""
    q = Vector((math.sin(th) * r, y, math.cos(th) * r))
    return amp * (.0035 * noise.noise(q * 2.3) + .0022 * noise.noise(q * 8 + Vector((7, 3, 1))) - .010 * max(0, noise.noise(q * 13 + Vector((1, 9, 4))) - .42))


def _soot(y, r, th):
    s = max(0, 1 - (MUZZLE - y) / (.8 if r > .5 else 9)) ** 1.6
    if r < CHAMBER_R + .02 or (r < .42 and y > SEAT - .01): s = max(s, .75)
    if abs(y - MUZZLE) < .06: s = max(s * .45, .98 - (r - .38) * 2.6)
    up = (th + math.pi) % (2 * math.pi) - math.pi
    d = math.hypot((y - VENT_Y) / 1.5, up * BREECH_R)
    return max(s, .95 * max(0, 1 - d / .42))
VENT_Y = -2.98


def _grid_obj(name, rows, closed, coll, faces_extra=None, smooth=32, flip=False):
    """rows: list of rows of (x, y, z, cav, soot)."""
    n = len(rows[0]); V = [p[:3] for r in rows for p in r]
    F, mi = [], []
    for i in range(len(rows) - 1):
        for j in range(n if closed else n - 1):
            a, b = i * n + j, i * n + (j + 1) % n
            q = (a, b, b + n, a + n)
            F.append(q[::-1] if flip else q); mi.append(0)
    att = [(p[3], p[4]) for r in rows for p in r]
    for f in (faces_extra or []):
        b = len(V); V += f; att += [(0, 0)] * len(f)
        F.append(tuple(range(b, b + len(f)))); mi.append(1)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    for k, an in enumerate(("cav", "soot")):
        me.attributes.new(an, "FLOAT", "POINT").data.foreach_set("value", [a[k] for a in att])
    me.materials.append(mats()["bronze"]); me.materials.append(mats()["cut"])
    me.polygons.foreach_set("material_index", mi)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    if not faces_extra: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth)); me.update()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


CUT = (math.radians(-124), 0.0)       # sector removed for the cutaway: from straight up round to below the -X side


def _shell(name, path, coll, cut):
    ths = _thetas()
    if cut:
        full = 2 * math.pi
        lo, hi = CUT[1], CUT[0] + full                          # kept range
        ths = [lo] + sorted(t % full for t in ths if lo + 1e-3 < t % full < hi - 1e-3) + [hi]
    rows = []
    for y, r, c, k in path:
        row = []
        for t in ths:
            rr, cc = r, c
            if k == 1:
                b = _bar(t); rr = r + b * .088; cc = 1 - .95 * b
            if r > .3: rr += _cast(y, r, t, .3 if BORE_R - .01 < r < .42 else 1.0)
            row.append((rr * math.sin(t), y, rr * math.cos(t), cc, _soot(y, r, t)))
        rows.append(row)
    extra = None
    if cut:
        A = [r[0][:3] for r in rows]; B = [r[-1][:3] for r in rows]
        dd = lambda L: [p for i, p in enumerate(L) if (Vector(p) - Vector(L[i - 1])).length > 1e-4]
        extra = [dd(A), dd(B)[::-1]]
    return _grid_obj(name, rows, not cut, coll, extra)


def _leaf(u, v):
    """Interlocking lobed leaves, one raised and one sunken, after [D]. u, v in units of the band height; period .95.
    Pure ornament: deliberately not lettering."""
    per = .95
    u = (u / per + .5) % 1 * per - per / 2
    w = per / 4 + .175 * math.cos(math.pi * v) + .072 * math.sin(4 * math.pi * v)       # odd about v = .5, so gap = leaf inverted
    return max(min((abs(u) - w) * .72, v - .07), v - .93)


def _relief(d, h, line=True):
    e = .035
    a = min(1, max(0, .5 - d / e)); a = a * a * (3 - 2 * a)
    z = h * a
    if line and d < -.05:                                        # incised inner contour
        z -= h * .45 * max(0, 1 - abs(d + .085) / .028)
    return z, 1 - a


def _band(name, y0, y1, R, coll, cut, segs=720):
    H = y1 - y0
    count = round(2 * math.pi * R / (H * .95)); k = count * .95 / (2 * math.pi)
    lo, hi = (CUT[1], CUT[0] + 2 * math.pi) if cut else (0, 2 * math.pi)
    N = int(segs * (hi - lo) / (2 * math.pi)); rows = []
    for i in range(31):
        v = i / 30; row = []
        for j in range(N + (1 if cut else 0)):
            t = lo + (hi - lo) * j / N
            h, c = _relief(_leaf(t * k, v), .013)
            y = y0 + H * v
            r = R + .004 + h + _cast(y, R, t)
            row.append((r * math.sin(t), y, r * math.cos(t), c * .85, _soot(y, R, t)))
        rows.append(row)
    return _grid_obj(name, rows, not cut, coll, smooth=60)


def _muzzle_face(name, coll, cut, segs=720):
    """[D] carries its inscription here. We do not know Orban's, so the ring holds leaf ornament only."""
    r0, r1 = .445, .675
    H = r1 - r0; count = 14; k = count * .95 / (2 * math.pi)
    lo, hi = (CUT[1], CUT[0] + 2 * math.pi) if cut else (0, 2 * math.pi)
    N = int(segs * (hi - lo) / (2 * math.pi)); rows = []
    for i in range(27):
        v = i / 26; row = []
        for j in range(N + (1 if cut else 0)):
            t = lo + (hi - lo) * j / N
            h, c = _relief(_leaf(t * k, v), .010)
            r = r0 + H * v
            edge = -.004 if i in (0, 26) else .002
            row.append((r * math.sin(t), MUZZLE + edge + h + _cast(MUZZLE, r, t, .6), r * math.cos(t), c * .8, _soot(MUZZLE, r, t)))
        rows.append(row)
    return _grid_obj(name, rows, not cut, coll, smooth=60, flip=True)


def _join(obs, name):
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs, object=obs[0]):
        bpy.ops.object.join()
    obs[0].name = name; obs[0].data.name = name
    return obs[0]


def build_gun(coll, pre="", cut=False):
    """GUN_ROOT empty (bore axis, mid-length) > Gun_Barrel, Gun_Chamber. Animate GUN_ROOT for recoil."""
    M = mats()
    root = bpy.data.objects.new(pre + "GUN_ROOT", None); root.empty_display_size = 1.0; coll.objects.link(root)
    pb, pc = _paths()
    B = [_shell("b", pb, coll, cut)] + [_band("x", a, b, BODY_R, coll, cut) for a, b in BANDS["barrel"]] + [_muzzle_face("f", coll, cut)]
    C = [_shell("c", pc, coll, cut)] + [_band("x", a, b, BREECH_R, coll, cut) for a, b in BANDS["chamber"]]
    barrel, chamber = _join(B, pre + "Gun_Barrel"), _join(C, pre + "Gun_Chamber")
    # Touch hole: raised priming pan with a dark vent. In the cutaway its channel shows on the cut face.
    v = kit.Mesh(); R = BREECH_R
    prof = [(.085, R - .02), (.082, R + .012), (.070, R + .022), (.056, R + .020), (.040, R + .008), (.016, R + .003)]
    if cut:
        v.box(-.006, -.0015, VENT_Y - .012, VENT_Y + .012, CHAMBER_R, R + .004, 1)
    else:
        v.lathe(list(reversed(prof)), 40, "Z", (0, VENT_Y, 0), 0)
        v.lathe([(0, R + .0035), (.017, R + .0035)], 20, "Z", (0, VENT_Y, 0), 1)
    vent = v.obj(pre + "Gun_TouchHole", [M["bronze"], M["void"]], coll, 40)
    at = vent.data.attributes.new("soot", "FLOAT", "POINT"); at.data.foreach_set("value", [.75] * len(vent.data.vertices))
    for o in (barrel, chamber, vent): o.parent = root
    return root


# ------------------------------------------------------------------ timber, rope and stone builders
OAK, END, IRON, ROPE = 0, 1, 2, 3
def _tm(): m = mats(); return [m["oak"], m["end"], m["iron"], m["rope"]]
rnd = random.Random(1453)


def _frame(a, b, up=(0, 0, 1)):
    a, b = Vector(a), Vector(b); d = (b - a).normalized()
    u = Vector(up)
    if abs(d.dot(u)) > .95: u = Vector((0, 1, 0))
    s = d.cross(u).normalized()
    return a, b, d, s, s.cross(d).normalized()


def _loft(m, rings, mat, vs, u_len, o):
    n = len(rings[0])
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            u0, u1 = u_len * j / n, u_len * (j + 1) / n
            m.face([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]], mat,
                   [(o[0] + u0, o[1] + vs[i]), (o[0] + u1, o[1] + vs[i]), (o[0] + u1, o[1] + vs[i + 1]), (o[0] + u0, o[1] + vs[i + 1])])


def beam(m, a, b, w, h, up=(0, 0, 1), rough=.008, ch=None, mat=OAK, step=.45):
    """Hewn beam between end centres a and b: chamfered, slightly uneven, end grain on the ends."""
    a, b, d, s, u = _frame(a, b, up)
    L = (b - a).length; c = ch if ch is not None else min(w, h) * .09
    base = [(-w / 2, -h / 2 + c), (-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c)]
    k = max(1, round(L / step)); o = (rnd.uniform(0, 90), rnd.uniform(0, 900)); rings, vs = [], []
    for i in range(k + 1):
        p = a + d * (L * i / k)
        rings.append([p + s * (x + rnd.uniform(-rough, rough)) + u * (y + rnd.uniform(-rough, rough)) for x, y in base]); vs.append(L * i / k)
    _loft(m, rings, mat, vs, 2 * (w + h), o)
    q = (rnd.uniform(-.1, .1), rnd.uniform(-.1, .1)); e = END if mat == OAK else mat
    uv = [(x + q[0], y + q[1]) for x, y in base]
    m.face(rings[0][::-1], e, uv[::-1]); m.face(rings[-1], e, uv)


def log(m, a, b, r0, r1=None, sides=12, rough=.03, point=0, mat=OAK):
    r1 = r1 or r0; a, b, d, s, u = _frame(a, b); L = (b - a).length
    k = max(1, round(L / .5)); o = (rnd.uniform(0, 90), rnd.uniform(0, 900)); rings, vs = [], []
    for i in range(k + 1):
        t = i / k; r = r0 + (r1 - r0) * t; off = (s * rnd.uniform(-1, 1) + u * rnd.uniform(-1, 1)) * r * rough
        rings.append([a + d * (L * t) + off + (s * math.cos(2 * math.pi * j / sides) + u * math.sin(2 * math.pi * j / sides)) * r * (1 + rnd.uniform(-rough, rough)) for j in range(sides)]); vs.append(L * t)
    _loft(m, rings, mat, vs, 2 * math.pi * r0, o)
    uv = [(r0 * math.cos(2 * math.pi * j / sides), r0 * math.sin(2 * math.pi * j / sides)) for j in range(sides)]
    m.face(rings[0][::-1], END, uv[::-1]); m.face(rings[-1], END, uv)


def rope(m, pts, r=.022, sides=8, mat=ROPE):
    pts = [Vector(p) for p in pts]; rings, vs, L = [], [], 0
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        s = d.cross(Vector((0, 1, 0)) if abs(d.y) < .8 else Vector((0, 0, 1))).normalized(); u = s.cross(d)
        rings.append([p + (s * math.cos(2 * math.pi * j / sides) + u * math.sin(2 * math.pi * j / sides)) * r for j in range(sides)])
        if i: L += (p - pts[i - 1]).length
        vs.append(L)
    _loft(m, rings, mat, vs, 1.0, (0, 0))


def wedge(m, x, y, z, wx, wy, h, face=1):
    """Driven wedge: thick end at +face*X."""
    x0, x1 = x - wx / 2, x + wx / 2; y0, y1 = y - wy / 2, y + wy / 2
    hl, hr = (h * .18, h) if face > 0 else (h, h * .18)
    o = rnd.uniform(0, 900)
    uv = lambda ps: [(o + p[1] + p[2], o + p[0]) for p in ps]
    for f, mt in (([(x0, y0, z + hl), (x1, y0, z + hr), (x1, y1, z + hr), (x0, y1, z + hl)], OAK),
                  ([(x0, y0, z), (x1, y0, z), (x1, y0, z + hr), (x0, y0, z + hl)], OAK), ([(x1, y1, z), (x0, y1, z), (x0, y1, z + hl), (x1, y1, z + hr)], OAK),
                  ([(x1, y0, z), (x1, y1, z), (x1, y1, z + hr), (x1, y0, z + hr)], END), ([(x0, y1, z), (x0, y0, z), (x0, y0, z + hl), (x0, y1, z + hl)], END)):
        m.face(f, mt, uv(f) if mt == OAK else [(p[1] - y, p[2] - z) for p in f])


def bolt(m, p, axis, r=.032):
    a, _, d, s, u = _frame(p, Vector(p) + Vector(axis))
    ring = lambda rr, h: [a + d * h + (s * math.cos(j * math.pi / 4) + u * math.sin(j * math.pi / 4)) * rr for j in range(8)]
    A, B = ring(r, -.005), ring(r * .6, r * .55)
    for j in range(8): m.face([A[j], A[(j + 1) % 8], B[(j + 1) % 8], B[j]], IRON)
    m.face(B, IRON)


def saddle(m, y, R, axis_z, z0, half, wy=.40, sink=.012):
    """Block hollowed to the gun's belly."""
    top = axis_z - R * .52; r = R - sink; k = 14
    a0 = math.acos((axis_z - top) / r)
    arc = [(r * math.sin(-a0 + 2 * a0 * i / k), axis_z - r * math.cos(-a0 + 2 * a0 * i / k)) for i in range(k + 1)]
    prof = [(-half, z0), (half, z0), (half, top - .02), (half - .02, top)] + arc[::-1] + [(-half + .02, top), (-half, top - .02)]
    y0, y1 = y - wy / 2, y + wy / 2; o = rnd.uniform(0, 900); s = 0
    for i in range(len(prof)):
        a, b = prof[i], prof[(i + 1) % len(prof)]
        L = math.dist(a, b)
        m.face([(a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1]), (a[0], y0, a[1])], OAK, [(o, s), (o, s + L), (o + wy, s + L), (o + wy, s)]); s += L
    # Side faces: strips between base and top edge, so grain runs across the gun.
    xs = [-half, -half + .02] + [p[0] for p in arc] + [half - .02, half]
    zs = [top - .02, top] + [p[1] for p in arc] + [top, top - .02]
    for i in range(len(xs) - 1):
        q = [(xs[i], y0, z0), (xs[i + 1], y0, z0), (xs[i + 1], y0, zs[i + 1]), (xs[i], y0, zs[i])]
        uv = [(o + p[2], o + p[0]) for p in q]
        m.face(q, OAK, uv); m.face([(p[0], y1, p[2]) for p in q][::-1], OAK, uv[::-1])


def _chocks(m, y, R, az, z0, half):
    """Packing beam beside a saddle with a pair of wedges driven in under the gun's flanks."""
    zt = az - R - .055; y += .31
    beam(m, (-half, y, (z0 + zt) / 2), (half, y, (z0 + zt) / 2), .20, zt - z0)
    for s in (-1, 1): wedge(m, s * R * .86, y, zt - .005, .5 * R + .12, .195, .43 * R, s)


def ball_mesh(name, seed):
    """Dressed shot: a sphere pared by ~420 shallow chisel facets."""
    import bmesh
    r = random.Random(seed); bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=6, radius=BALL_R)
    from mathutils.kdtree import KDTree
    pl = []
    for _ in range(420):
        z = r.uniform(-1, 1); a = r.uniform(0, 2 * math.pi); q = math.sqrt(1 - z * z)
        pl.append((Vector((q * math.cos(a), q * math.sin(a), z)), BALL_R * r.uniform(.984, .9945)))
    kd = KDTree(len(pl))
    for i, p in enumerate(pl): kd.insert(p[0], i)
    kd.balance()
    for v in bm.verts:
        n = v.co.normalized(); R = BALL_R
        for _, i, _ in kd.find_n(n, 7):
            c = n.dot(pl[i][0])
            if c > .5: R = min(R, pl[i][1] / c)
        v.co = n * (R + .0016 * noise.noise(n * 22))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mats()["stone"]); me.shade_smooth()
    return me


def _put(name, me, coll, loc, rot=(0, 0, 0), scale=1.0):
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3; coll.objects.link(o); return o


def rock_mesh(seed, r=.2):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4 if r > .3 else 3, radius=r)
    q = Vector((seed * 3.1, seed, 0)); g = random.Random(seed); pl = []
    for _ in range(15):                                          # quarried lump: a sphere cut by broad planes
        z = g.uniform(-1, 1); a = g.uniform(0, 6.283); c = math.sqrt(1 - z * z); pl.append((Vector((c * math.cos(a), c * math.sin(a), z)), g.uniform(.62, .88)))
    for v in bm.verts:
        n = v.co.normalized(); d = 1.0
        for p, h in pl:
            k = n.dot(p)
            if k > .05: d = min(d, h / k)
        v.co = n * r * (d + .035 * noise.noise(n * 3 + q) + .02 * noise.noise(n * 9 + q)); v.co.x *= 1.2; v.co.z *= .82
    me = bpy.data.meshes.new(f"cannon_rock{seed}"); bm.to_mesh(me); bm.free()
    me.materials.append(mats()["rock"]); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(28)); return me


def barrel_mesh(open_top=False):
    """Powder cask 0.80 m tall, bound with split-withy hoops (assumed)."""
    M = mats(); m = kit.Mesh(); H, R = .80, .27; S = 18
    rad = lambda t: R + .055 * math.sin(math.pi * t)
    for i in range(S):
        a0, a1 = 2 * math.pi * i / S, 2 * math.pi * (i + 1) / S; o = rnd.uniform(0, 900); jit = rnd.uniform(-.003, .003)
        g = .012
        for k in range(8):
            t0, t1 = k / 8, (k + 1) / 8
            for (b0, d0), (b1, d1) in (((a0, -.008), (a0 + g, 0)), ((a0 + g, 0), (a1 - g, 0)), ((a1 - g, 0), (a1, -.008))):
                p = lambda b, d, t: ((rad(t) + d + jit) * math.cos(b), (rad(t) + d + jit) * math.sin(b), H * t)
                m.face([p(b0, d0, t0), p(b1, d1, t0), p(b1, d1, t1), p(b0, d0, t1)], OAK, [(o + b0 * R, o + H * t0), (o + b1 * R, o + H * t0), (o + b1 * R, o + H * t1), (o + b0 * R, o + H * t1)])
    top = H - .045
    m.lathe([(rad(1), H), (rad(1) - .028, H), (rad(.95) - .028, top - (.09 if open_top else 0))], 36, mat=END)
    if open_top:
        for i in range(8):                                       # heaped powder
            m.lathe([((R - .02) * (1 - i / 8), top - .09 + .05 * math.sin(math.pi / 2 * i / 8)), ((R - .02) * (1 - (i + 1) / 8), top - .09 + .05 * math.sin(math.pi / 2 * (i + 1) / 8))], 36, mat=3)
    else:
        for i in range(5):
            x0, x1 = -R + i * 2 * R / 5, -R + (i + 1) * 2 * R / 5 - .004; q = R - .015
            ys = lambda x: math.sqrt(max(0, q * q - x * x)); o = rnd.uniform(0, 900)
            xs = [x0 + (x1 - x0) * j / 6 for j in range(7)]
            pts = [(x, -ys(x), top) for x in xs] + [(x, ys(x), top) for x in reversed(xs)]
            m.face(pts, OAK, [(o + p[0], o + p[1]) for p in pts])
    for t in (.06, .115, .17, .32, .68, .83, .885, .94):
        for k in range(6):
            a0, a1 = math.pi * k / 6 - math.pi / 2, math.pi * (k + 1) / 6 - math.pi / 2
            m.lathe([(rad(t) + .013 * math.cos(a0), H * t + .016 * math.sin(a0)), (rad(t) + .013 * math.cos(a1), H * t + .016 * math.sin(a1))], 36, mat=2)
    c = bpy.data.collections.new("tmp"); o = m.obj("cannon_cask" + ("_open" if open_top else ""), [M["oak"], M["end"], M["pale"], M["powder"]], c, 40)
    me = o.data; bpy.data.objects.remove(o); bpy.data.collections.remove(c); return me


# ------------------------------------------------------------------ firing position
SADDLES = [(-2.88, BREECH_R), (.30, BODY_R), (2.66, BODY_R)]      # placed so the mouldings clear them for 0.25 m of recoil


def rampart_height(x, y):
    """Earth bank with an embrasure on the gun's line and wings folding back. Dimensions assumed."""
    n = noise.noise(Vector((x * .5, y * .5, 3))) * .30 + noise.noise(Vector((x * 1.7, y * 1.7, 1))) * .11 + noise.noise(Vector((x * 5, y * 5, 2))) * .045
    ax = abs(x)
    cy = 7.6 - max(0, ax - 5) ** 1.5 * .28                       # bends back at the ends
    dy = y - cy
    top = 2.35 - max(0, ax - 5.5) * .40
    side = max(0, abs(dy) - .85)
    slope = .62 if dy > 0 else (2.6 if ax < 5.4 else .95)
    h = min(top, top - side * slope)
    half = 1.35 + max(0, y - 6) * .22                             # splayed opening
    cutd = max(0, ax - half) * 1.9
    if ax < 5.2: h = min(h, .55 - max(0, abs(dy) - .7) * .45 + cutd)
    return h + n * min(1, max(0, h + .15) * 1.5)


def _heightfield(name, fn, x0, x1, y0, y1, step, coll, mat, keep=-.06):
    nx, ny = int((x1 - x0) / step), int((y1 - y0) / step); V, idx, F = [], {}, []
    H = [[fn(x0 + i * step, y0 + j * step) for i in range(nx + 1)] for j in range(ny + 1)]
    def vi(i, j):
        if (i, j) not in idx: idx[i, j] = len(V); V.append((x0 + i * step, y0 + j * step, max(-.25, H[j][i])))
        return idx[i, j]
    for j in range(ny):
        for i in range(nx):
            if max(H[j][i], H[j][i + 1], H[j + 1][i], H[j + 1][i + 1]) > keep:
                F.append((vi(i, j), vi(i + 1, j), vi(i + 1, j + 1), vi(i, j + 1)))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); me.shade_smooth()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); return o


def firing_position(coll, pre="", screen_angle=0.0, elevation=ELEV):
    M = mats(); T = _tm()
    # --- timber bed
    m = kit.Mesh()
    for i in range(9):
        y = -4.15 + i * 1.02; beam(m, (-1.75 + rnd.uniform(-.12, .12), y, .07), (1.75 + rnd.uniform(-.12, .12), y, .07), .36, .30)
    for x in (-.62, 0, .62): beam(m, (x, -4.55, .40), (x, 4.15 + rnd.uniform(-.1, .1), .40), .56, .38)
    for s in (-1, 1):
        beam(m, (s * 1.14, -4.45, .44), (s * 1.14, 4.05, .44), .40, .46); beam(m, (s * 1.12, -4.3, .87), (s * 1.12, 3.55, .87), .36, .38)
        for y in (-3.95, -2.4, -.75, .95, 2.05, 3.3):
            log(m, (s * 1.44, y, -.3), (s * 1.42, y, 1.38 + rnd.uniform(-.08, .1)), .115, .10)
            bolt(m, (s * .945, y + .22, .90), (-s, 0, 0))
    for y in (-3.95, .95, 3.3):                                   # ties across the bed between the posts, under the gun
        beam(m, (-1.62, y + .24, .665), (1.62, y + .24, .665), .15, .13)
    for y, R in SADDLES:
        az = AXIS_Z + y * math.tan(elevation); saddle(m, y, R, az, .585, .93)
        _chocks(m, y, R, az, .585, .93)
    bed = m.obj(pre + "Bed", T, coll, 34)
    # --- backstop
    m = kit.Mesh(); by = -4.62
    for i in range(6):
        for k in range(2):
            beam(m, (-2.15 + rnd.uniform(-.14, .14), by - .21 - k * .43, .20 + i * .40), (2.15 + rnd.uniform(-.14, .14), by - .21 - k * .43, .20 + i * .40), .42, .39)
    for x in (-.45, .45): beam(m, (x, by + .06, .62), (x, by + .06, 2.35), .55, .13, up=(0, 1, 0))      # facing timbers that take the blow
    for x in (-1.75, -.6, .6, 1.75):
        log(m, (x, by - 1.05, -.5), (x + rnd.uniform(-.04, .04), by - 1.03, 2.75 + rnd.uniform(-.15, .1)), .17, .15)
        log(m, (x + .02, by - 3.35, .05), (x, by - 1.22, 1.95), .15, .14); log(m, (x, by - 3.5, -.4), (x, by - 3.38, .55), .12)
    m.obj(pre + "Backstop", T, coll, 34)
    rocks = [rock_mesh(i, .24) for i in range(1, 5)]
    for i in range(70):                                          # stone ballast between the struts
        x = rnd.uniform(-1.9, 1.9); d = rnd.uniform(0, 1.9); z = max(.05, (1 - d / 2.0) * .85 * rnd.uniform(.2, 1))
        _put(f"{pre}Ballast_{i:02d}", rocks[i % 4], coll, (x, by - 1.35 - d, z), [rnd.uniform(0, 6) for _ in range(3)], rnd.uniform(.6, 1.35))
    big = [rock_mesh(i, .36) for i in range(5, 9)]; n = 0        # [K] bedded in timber AND heavy stones
    for s in (-1, 1):
        for lay, k in ((0, 13), (1, 10)):
            for i in range(k):
                y = -4.0 + i * 7.1 / (k - 1) + rnd.uniform(-.12, .12)
                _put(f"{pre}BedStone_{n:02d}", big[n % 4], coll, (s * (1.86 - lay * .10 + rnd.uniform(-.06, .06)), y, .16 + lay * .40), [rnd.uniform(0, 6) for _ in range(3)], rnd.uniform(.75, 1.1) * (1 - .18 * lay)); n += 1
        for i in (2, 6, 7, 8, 9, 10):                            # and packed in the bed itself, either side of the slim chamber
            _put(f"{pre}BedStone_{n:02d}", big[n % 4], coll, (s * (.68 + rnd.uniform(-.06, .06)), -3.75 + i * .27, .84 + rnd.uniform(-.05, .05)), [rnd.uniform(0, 6) for _ in range(3)], rnd.uniform(.5, .68)); n += 1
    # --- rampart, log revetment on the gun side
    _heightfield(pre + "Rampart", rampart_height, -13, 13, -2, 13, .14, coll, M["soil"])
    m = kit.Mesh()
    for s in (-1, 1):
        for i in range(8): log(m, (s * (1.62 + rnd.uniform(-.06, .06)), 6.02 + .012 * i, .12 + i * .265), (s * (5.4 + rnd.uniform(-.25, .25)), 6.05 + .012 * i, .12 + i * .265), .135, .115)
        for x in (1.85, 2.95, 4.05, 5.1): log(m, (s * x, 5.80, -.4), (s * x, 5.88, 2.35 + rnd.uniform(-.1, .2)), .10, .085)
        for i in range(8): log(m, (s * 1.66, 6.1, .12 + i * .265), (s * 1.95, 7.7 + rnd.uniform(-.2, .2), .12 + i * .265), .125, .115)
    m.obj(pre + "Revetment", T, coll, 40)
    # --- protective screen on its frame: SCREEN pivots on its top axle (rotation_euler.x: 0 shut, about +80 deg open)
    sy, sz = 5.28, 3.72; m = kit.Mesh()
    for s in (-1, 1):
        beam(m, (s * 1.98, sy, -.4), (s * 1.98, sy, sz + .28), .30, .30, up=(0, 1, 0))
        log(m, (s * 1.98, sy - 2.0, .02), (s * 1.98, sy - .12, 2.55), .10); log(m, (s * 1.98, sy - 2.05, -.3), (s * 1.98, sy - 2.02, .4), .08)
        for z in (sz - .22, sz + .20): beam(m, (s * 1.98 - .19, sy - .16, z), (s * 1.98 + .19, sy - .16, z), .03, .06, mat=IRON)
    beam(m, (-2.35, sy - .27, sz + .22), (2.35, sy - .27, sz + .22), .22, .24)
    m.obj(pre + "ScreenFrame", T, coll, 34)
    m = kit.Mesh(); log(m, (-2.12, 0, 0), (2.12, 0, 0), .095, sides=16, rough=.01)
    x = -1.72
    while x < 1.70:
        w = rnd.uniform(.25, .34); w = min(w, 1.74 - x)
        if w > .1: beam(m, (x + w / 2, .15, .12 + rnd.uniform(-.05, .03)), (x + w / 2, .15, -2.95 + rnd.uniform(-.05, .05)), w - .012, .12, up=(0, 1, 0), rough=.005)
        x += w
    for z in (-.35, -1.55, -2.62):
        beam(m, (-1.76, .02, z), (1.76, .02, z), .15, .24, up=(0, 0, 1))
        for i in range(7): bolt(m, (-1.55 + i * .517, -.055, z), (0, -1, 0), .028)
    beam(m, (-1.55, .01, -2.45), (1.55, .01, -.52), .10, .17)
    scr = m.obj(pre + "SCREEN", T, coll, 34); scr.location = (0, sy, sz); scr.rotation_euler.x = screen_angle
    # --- shot
    me = [ball_mesh(f"cannon_ball{i}", i) for i in range(3)]; R = BALL_R; n = 0
    bx, byy = 3.35, -.6
    m = kit.Mesh()
    for s in (-1, 1): beam(m, (bx + .74 + s * 1.27, byy - 1.0, .08), (bx + .74 + s * 1.27, byy + 2.4, .08), .20, .20)
    for s in (0, 1): beam(m, (bx - .62, byy - .62 + s * 2.55, .08), (bx + 2.1, byy - .62 + s * 2.55, .08), .20, .20)
    m.obj(pre + "BallCrib", T, coll, 34)
    for lay, N in enumerate((3, 2, 1)):
        for i in range(N):
            for j in range(N):
                o = lay * R; p = (bx + o + i * 2 * R, byy + o + j * 2 * R, R + lay * R * 1.4142)
                _put(f"{pre}BallStack_{n:02d}", me[n % 3], coll, p, [rnd.uniform(0, 6) for _ in range(3)]); n += 1
    b = _put(pre + "BALL", me[0], coll, (2.75, 3.35, BALL_R - .01), (1, 2, .5))                    # the one to animate
    # --- powder, rammer, plug, linstock
    c0, c1 = barrel_mesh(), barrel_mesh(True)
    for i, (x, y) in enumerate([(-3.1, -2.6), (-3.75, -2.45), (-3.35, -3.25), (-4.05, -3.1)]): _put(f"{pre}PowderBarrel_{i}", c0, coll, (x, y, 0), (0, 0, rnd.uniform(0, 6)))
    _put(pre + "PowderBarrel_4", c0, coll, (-3.43, -2.78, .80), (0, 0, 1)); _put(pre + "PowderBarrel_open", c1, coll, (-2.75, -1.75, 0), (0, 0, 2))
    m = kit.Mesh(); log(m, (0, -5.6, 0), (0, .02, 0), .043, .048, rough=.05)                     # RAMMER: origin at the head
    m.lathe([(0, -.42), (.10, -.42), (.125, -.39), (.125, -.03), (.11, 0), (0, 0)], 28, "Y", mat=END)
    for y in (-.36, -.08): m.lathe([(.126, y - .02), (.131, y - .018), (.131, y + .018), (.126, y + .02)], 28, "Y", mat=IRON)
    r = m.obj(pre + "RAMMER", T, coll, 40); r.location = (-2.35, 4.3, .93); r.rotation_euler = (math.radians(1.5), 0, math.radians(3))
    m = kit.Mesh()
    for y, z in ((3.4, .86), (-.5, .75)):
        for s in (-1, 1): log(m, (-2.35 + s * .42 + (4.3 - y) * .05, y, -.05), (-2.35 - s * .14 + (4.3 - y) * .05, y, z + .2), .045)
    m.obj(pre + "RammerTrestles", T, coll, 40)
    p = plug(coll, pre + "PLUG_spare"); p.location = (-2.95, .55, .15); p.rotation_euler = (0, 0, 1.0)
    m = kit.Mesh(); log(m, (0, 0, 0), (0, 0, 1.45), .018, .016, sides=8); rope(m, [(.03 * math.cos(a * .9), .03 * math.sin(a * .9), 1.15 + a * .012) for a in range(24)] + [(.04, 0, 1.46), (.10, .02, 1.50)], .008, 6)
    l = m.obj(pre + "LINSTOCK", T, coll, 40); l.location = (-2.05, -3.45, -.05); l.rotation_euler = (.10, .14, 0)
    return scr, b


def plug(coll, name):
    """Wooden stopper sized for the chamber (Riggs' reading; [H] notes the alternative). Origin at its centre, axis Y."""
    m = kit.Mesh(); R = CHAMBER_R - .002
    prof = [(R * .93, -.23), (R, -.20), (R, .20), (R * .97, .23)]
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        for i in range(36):
            a, b = 2 * math.pi * i / 36, 2 * math.pi * (i + 1) / 36
            P = lambda r, y, t: (r * math.sin(t), y, r * math.cos(t))
            m.face([P(r0, y0, a), P(r0, y0, b), P(r1, y1, b), P(r1, y1, a)], 0, [(a * R, y0), (b * R, y0), (b * R, y1), (a * R, y1)])
    for y, r, s in ((-.23, R * .93, 1), (.23, R * .97, -1)):
        q = [(r * math.sin(2 * math.pi * i / 36), y, r * math.cos(2 * math.pi * i / 36)) for i in range(36)][::s]
        m.face(q, 1, [(p[0], p[2]) for p in q])
    return m.obj(name, [mats()["pale"], mats()["end"]], coll, 40)


# ------------------------------------------------------------------ cutaway
def cutaway(coll, pre="CUT_"):
    """The gun opened along its length: powder, plug and ball in place, screw joint in section."""
    root = build_gun(coll, pre, cut=True); M = mats()
    pl = plug(coll, pre + "PLUG"); pl.location = (0, SEAT - .27, 0)
    b = _put(pre + "BALL", ball_mesh("cannon_ball_cut", 0), coll, (0, SEAT + BALL_R + .002, -.01), (.4, 1, 2))
    y0, y1 = -3.29, SEAT - .52; R = CHAMBER_R - .004; m = kit.Mesh(); k, S = 90, 40           # powder charge ~110 kg, fill assumed
    lvl = lambda y: .095 + .012 * noise.noise(Vector((y * 3, 0, 5))) - .10 * max(0, (y - y1 + .12) / .12) * .3
    def ring(y):
        L = lvl(y); out = []
        for j in range(S):
            a = 2 * math.pi * j / S; x, z = R * math.sin(a), R * math.cos(a)
            if z > L: z = L + .004 * noise.noise(Vector((x * 60, y * 60, 1)))
            out.append((x, y, z))
        return out
    rings = [ring(y0 + (y1 - y0) * i / k) for i in range(k + 1)]
    for A, B in zip(rings, rings[1:]):
        for j in range(S): m.face([A[j], A[(j + 1) % S], B[(j + 1) % S], B[j]], 0)
    m.face(rings[0][::-1], 0); m.face(rings[-1], 0)
    pw = m.obj(pre + "POWDER", [M["powder"]], coll, 60)
    for o in (pl, b, pw): o.parent = root
    root.location.z = 1.35
    m = kit.Mesh()
    for y, RR in SADDLES: saddle(m, y, RR, 1.35, .0, .75, .42)
    m.obj(pre + "Stands", _tm(), coll, 34)
    return root


# ------------------------------------------------------------------ transport
WHEEL_R = .62


def wheel_mesh():
    """Heavy plank wheel, 1.24 m, iron-tyred (assumed; no source describes the wagons)."""
    m = kit.Mesh(); R = WHEEL_R; t = .085; xs = [-R, -.36, -.12, .12, .36, R]
    ch = lambda z: math.sqrt(max(0, (R - .02) ** 2 - z * z))
    for a, b in zip(xs, xs[1:]):
        a, b = a + .004, b - .004; o = rnd.uniform(0, 900); zs = [a + (b - a) * i / 10 for i in range(11)]
        dx = rnd.uniform(-.004, .004)
        for s in (-1, 1):
            pts = [(s * t + dx, -ch(z), z) for z in zs] + [(s * t + dx, ch(z), z) for z in reversed(zs)]
            m.face(pts if s < 0 else pts[::-1], OAK, [(o + p[2], o + p[1]) for p in (pts if s < 0 else pts[::-1])])
        for z in (a, b): m.face([(-t, -ch(z), z), (t, -ch(z), z), (t, ch(z), z), (-t, ch(z), z)], END)
    m.lathe([(R - .03, -t - .012), (R - .004, -t - .012), (R, -t), (R, t), (R - .004, t + .012), (R - .03, t + .012)], 56, "X", mat=IRON)
    for s in (-1, 1):
        for y in (-.29, .29): beam(m, (s * (t + .035), y, -.48), (s * (t + .035), y, .48), .11, .075, up=(1, 0, 0))
        for y in (-.29, .29):
            for z in (-.40, -.2, 0, .2, .40): bolt(m, (s * (t + .072), y, z), (s, 0, 0), .020)
    m.lathe([(.055, -.23), (.12, -.23), (.135, -.20), (.165, -.10), (.165, .10), (.135, .20), (.12, .23), (.055, .23)], 28, "X", mat=OAK)
    for x in (-.205, .205): m.lathe([(.134, x - .022), (.146, x - .018), (.146, x + .018), (.134, x + .022)], 28, "X", mat=IRON)
    c = bpy.data.collections.new("tmp"); o = m.obj("cannon_wheel", _tm(), c, 36); me = o.data
    bpy.data.objects.remove(o); bpy.data.collections.remove(c); return me


def transport(coll, pre="T_", wagons=4, yokes=3, hitched=False):
    """Gun lashed on `wagons` linked four-wheel wagons. Doukas gives 30 wagons for the whole train; the layout is assumed."""
    root = bpy.data.objects.new(pre + "TRAIN_ROOT", None); coll.objects.link(root)
    gun = build_gun(coll, pre); az = 2.28; gun.location.z = az; T = _tm()
    pitch = 2.70; wl = 2.44; wm = wheel_mesh(); parts = [gun]; y0 = -pitch * (wagons - 1) / 2
    for i in range(wagons):
        m = kit.Mesh()                                          # origin on the ground under the wagon's centre
        for s in (-1, 1):
            beam(m, (s * .62, -wl / 2, 1.0), (s * .62, wl / 2, 1.0), .26, .30)
            beam(m, (-1.02, s * .67, .74), (1.02, s * .67, .74), .24, .26); log(m, (-1.44, s * .67, WHEEL_R), (1.44, s * .67, WHEEL_R), .058)
            for q in (-1, 1): beam(m, (q * 1.405, s * .67, WHEEL_R - .11), (q * 1.405, s * .67, WHEEL_R + .11), .03, .03, up=(0, 1, 0), mat=IRON)
            beam(m, (-.95, s * (wl / 2 - .12), 1.23), (.95, s * (wl / 2 - .12), 1.23), .22, .17)
        for x in (-.30, 0, .30): beam(m, (x, -wl / 2 + .02, 1.07), (x, wl / 2 - .02, 1.07), .27, .10)
        if i < wagons - 1:                                      # coupling to the next wagon
            for s in (-1, 1):
                beam(m, (s * .62, wl / 2 - .25, .82), (s * .62, pitch - wl / 2 + .25, .82), .11, .12); rope(m, [(s * .62 + .10 * math.sin(a * .7), wl / 2 - .12 + a * .003, .98 + .20 * math.cos(a * .7)) for a in range(30)], .017)
        w = m.obj(f"{pre}WAGON_{i}", T, coll, 34); w.location.y = y0 + i * pitch; parts.append(w)
        for a, yy in enumerate((-.67, .67)):
            for s in (-1, 1):
                o = _put(f"{pre}WHEEL_{i}_{a}{'L' if s < 0 else 'R'}", wm, coll, (s * 1.24, yy, WHEEL_R), (rnd.uniform(0, 6), 0, 0)); o.parent = w
    m = kit.Mesh(); zb = 1.315                                   # the long bearers that spread the load over all wagons
    end = pitch * wagons / 2 - .1
    for s in (-1, 1): beam(m, (s * .50, -end, zb + .17), (s * .50, end, zb + .17), .36, .33); beam(m, (s * .86, -end + .3, zb + .15), (s * .86, end - .3, zb + .15), .28, .29)
    for y, R in SADDLES:
        saddle(m, y, R, az, zb + .335, .80)
        _chocks(m, y, R, az, zb + .335, .80)
    for y in (-2.62 + .24, -1.78, -.0 + .24, 1.20, 1.98, 2.62 - .06 - .02 + .45):
        R = (BREECH_R if y < JOINT else BODY_R)
        for d in (-.05, 0, .05):
            r = R + .020; pts = []
            for k in range(33):
                t = math.radians(-112 + 224 * k / 32); pts.append((r * math.sin(t), y + d + .008 * math.sin(k), az + r * math.cos(t)))
            x = 1.03; low = [(x, y + d, zb - .02), (x + .005, y + d, zb + .20), (x - .02, y + d, zb + .33)]
            L = [(-p[0], p[1], p[2]) for p in low]
            rope(m, [(-.80, y + d, zb - .035)] + L + pts[3:-3] + low[::-1] + [(.80, y + d, zb - .035)], .019)
    lash = m.obj(pre + "CradleAndLashings", T, coll, 36); parts.append(lash)
    # draught poles and yokes (oxen come from another model). Pole origin = its rear pin.
    prev = None
    for i in range(yokes):
        m = kit.Mesh(); L = 3.3; log(m, (0, 0, 0), (0, L, 0), .062, .052); bolt(m, (0, .08, .055), (0, 0, 1), .04)
        rope(m, [(.075 * math.cos(a * .8), .10 + a * .004, .075 * math.sin(a * .8)) for a in range(40)], .014)
        p = m.obj(f"{pre}POLE_{i}", T, coll, 40)
        z = 1.22 if hitched else .10
        rear = 1.0 if i == 0 else z
        p.location = (0, end + .02 + i * (L - .08), rear); p.rotation_euler.x = math.atan2(z - rear, L)
        m = kit.Mesh(); pts = []
        for k in range(25):                                      # yoke: carved beam, 1.9 m, arched over each neck
            x = -.95 + 1.9 * k / 24; pts.append((x, .055 * math.cos(abs(abs(x) - .52) / .22 * math.pi / 2) if abs(abs(x) - .52) < .22 else 0))
        o = rnd.uniform(0, 900); rings, vs = [], []
        for x, z2 in pts:
            hh = .075 if abs(x) < .3 else .062
            rings.append([(x, .062 * math.cos(q), z2 + hh * math.sin(q)) for q in [2 * math.pi * j / 14 for j in range(14)]]); vs.append(x)
        _loft(m, rings, OAK, vs, .45, (o, o)); m.face(rings[0][::-1], END); m.face(rings[-1], END)
        for c in (-.52, .52):
            for s in (-1, 1): log(m, (c + s * .17, 0, .20), (c + s * .15, 0, -.52), .017, .014, sides=8)
            rope(m, [(c + .15 * math.cos(q), 0, -.50 - .10 * math.sin(q)) for q in [math.pi * j / 12 for j in range(13)]], .012, 6)
        rope(m, [(.085 * math.cos(a * .8), -.05 + a * .0025, -.04 + .13 * math.sin(a * .8)) for a in range(40)], .013)
        y = m.obj(f"{pre}YOKE_{i}", T, coll, 40); y.parent = p; y.location = (0, L - .28, .13)
        if not hitched: y.rotation_euler.x = math.radians(84)    # unhitched: bows folded flat on the ground
        parts.append(p)
    for o in parts: o.parent = root
    return root


# ------------------------------------------------------------------ smaller bombard for the battery line
SMALL_L, SMALL_BORE, SMALL_WALL, SMALL_Z = 3.4, .20, .11, .86      # all assumed; the sources give no sizes for the lesser guns


def _small_masters():
    """Meshes built once and reused by every small gun."""
    if "cannon_small_gun" in bpy.data.meshes: return bpy.data.meshes["cannon_small_gun"], bpy.data.meshes["cannon_small_bed"]
    c = bpy.data.collections.new("tmp"); h = SMALL_L / 2; B = SMALL_BORE + SMALL_WALL; C = .20; j = -.45
    path = [(-h, 0, .1), (-h, .24, .1), (-h + .02, .27, 0), (-h + .12, .27, 0), (-h + .14, .25, .3), (-h + .14, C, .8)]
    for y in (-1.15, -.75): path += [(y - .04, C, .6)] + _arc(y - .035, y + .035, C, .028, 6) + [(y + .04, C, .6)]
    path += [(j - .08, C + .01, .5), (j - .02, B + .02, .4), (j - .02, B + .06, 0), (j + .08, B + .06, 0), (j + .08, B, .8)]
    for y in (.1, .65, 1.2): path += [(y - .045, B, .6)] + _arc(y - .04, y + .04, B, .032, 6) + [(y + .045, B, .6)]
    path += [(h - .16, B, .8), (h - .16, B + .05, .2), (h - .14, B + .07, 0), (h - .02, B + .07, 0), (h, B + .05, .1), (h, SMALL_BORE + .02, .2), (h - .02, SMALL_BORE, .4), (h - 1.5, SMALL_BORE, .9), (h - 1.5, 0, .9)]
    path = _fill(_P(path), .12); rows = []; S = 56
    for y, r, cav, _ in path:
        ins = r <= SMALL_BORE + .02 and y > j + .2; row = []
        for k in range(S):
            t = 2 * math.pi * k / S; rr = r + (_cast(y, r, t) if r > .05 else 0)
            so = max(.8 if ins else 0, .9 * max(0, 1 - (h - y) / .55) ** 1.4)
            row.append((rr * math.sin(t), y, rr * math.cos(t), cav, so))
        rows.append(row)
    g = _grid_obj("cannon_small_gun", rows, True, c)
    m = kit.Mesh(); z = SMALL_Z
    for y in (-1.45, -.3, .85): beam(m, (-.85, y, .07), (.85, y, .07), .24, .20)
    for s in (-1, 1):
        beam(m, (s * .30, -1.75, .27), (s * .30, 1.35, .27), .30, .24); beam(m, (s * .58, -1.7, .36), (s * .58, 1.1, .36), .20, .40)
        for y in (-1.2, .7): log(m, (s * .74, y, -.2), (s * .73, y, .78), .065, .055, sides=8)
    saddle(m, -.95, C, z, .385, .46, .24); saddle(m, .38, B, z, .385, .46, .28)
    for i in range(4): beam(m, (-.95 + rnd.uniform(-.06, .06), -2.02, .14 + i * .27), (.95 + rnd.uniform(-.06, .06), -2.02, .14 + i * .27), .28, .26)
    for x in (-.6, .6): log(m, (x, -2.28, -.3), (x, -2.26, 1.35), .095, .085, sides=10); log(m, (x, -3.25, .02), (x, -2.36, .95), .085, .08, sides=10)
    b = m.obj("cannon_small_bed", _tm(), c, 34)
    r = random.Random(3); parts = [b]                           # stones packed against the bed, merged into its mesh
    for i in range(16):
        s = 1 if i % 2 else -1
        o = _put("s", rock_mesh(5 + i % 4, .36).copy(), c, (s * r.uniform(.92, 1.02), -1.6 + (i // 2) * .38, .10 + .16 * (i // 2 % 2)), [r.uniform(0, 6) for _ in range(3)], r.uniform(.42, .68)); parts.append(o)
    bpy.context.scene.collection.children.link(c); bpy.context.view_layer.update()
    b = _join(parts, "cannon_small_bed"); out = (g.data, b.data)
    bpy.data.objects.remove(g); bpy.data.objects.remove(b); bpy.data.collections.remove(c)
    return out


def build_small(coll, loc=(0, 0, 0), rot_z=0.0, name="SMALL_0", elevation=math.radians(2)):
    """<name>_ROOT (ground, mid-gun) > <name>_Gun (recoil along its local -Y), <name>_Bed. All copies share two meshes."""
    g, b = _small_masters()
    root = bpy.data.objects.new(name + "_ROOT", None); coll.objects.link(root); root.location = loc; root.rotation_euler.z = rot_z
    _put(name + "_Gun", g, coll, (0, 0, SMALL_Z), (elevation, 0, 0)).parent = root
    _put(name + "_Bed", b, coll, (0, 0, 0)).parent = root
    return root


def battery(coll, n=4, spacing=5.0, start=(0, 0, 0), name="SMALL"):
    """A line of small bombards along X. Barbaro has 12 guns or more at four points, about three of them very large."""
    r = random.Random(n)
    return [build_small(coll, (start[0] + i * spacing, start[1] + r.uniform(-.3, .3), start[2]), math.radians(r.uniform(-3, 3)), f"{name}_{i}") for i in range(n)]


# ------------------------------------------------------------------ firing and impact effects
SMOKE_DAY = dict(lit=(.76, .60, .45), shade=(.150, .132, .125), dust=(.34, .235, .145), strength=.95)      # warm low sun
SMOKE_NIGHT = dict(lit=(.085, .100, .135), shade=(.020, .026, .040), dust=(.11, .085, .065), strength=1.0)


def _mat_puff(tone, light, floor=None):
    """Smoke card. Per-object colour drives it: R = heat (0..1), G = roll (radians / 10), B = 0 smoke .. 1 dust, alpha = density.
    Density erodes the noise instead of only fading it, and the noise is compared with itself one step towards the light, which shades it."""
    m = bpy.data.materials.new("cannon_puff"); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m)
    uv = n("ShaderNodeTexCoord").outputs["UV"]; info = n("ShaderNodeObjectInfo")
    ch = n("ShaderNodeSeparateColor", i0=info.outputs["Color"]); A = info.outputs["Alpha"]; seed = n.math("MULTIPLY", info.outputs["Random"], 60.)
    t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30*0.16"
    w = n.math("ADD", seed, t.outputs[0])
    c = n("ShaderNodeVectorMath", props={"operation": "SUBTRACT"}, i0=uv, i1=(.5, .5, 0)).outputs[0]
    def field(off):
        v = n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=c, i1=off).outputs[0]
        r = n("ShaderNodeVectorRotate", props={"rotation_type": "Z_AXIS"}, Vector=v, Angle=n.math("MULTIPLY", ch.outputs[1], 10.)).outputs[0]
        r = n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=r, i1=n("ShaderNodeCombineXYZ", i2=w).outputs[0]).outputs[0]      # the card is flat: time is the third axis, half the cost of 4D noise
        z = n("ShaderNodeTexNoise", props={"noise_dimensions": "3D"}, Vector=r, Scale=3.1, Detail=4.0, Roughness=.56, Distortion=.35).outputs[0]
        d = n("ShaderNodeVectorMath", props={"operation": "LENGTH"}, i0=v).outputs["Value"]
        return n.math("ADD", n.math("SUBTRACT", 1., n.math("MULTIPLY", d, 2.15)), n.math("MULTIPLY", n.math("SUBTRACT", z, .5), 1.9)), d
    f0, d0 = field((0, 0, 0)); L = Vector(light).normalized() * .075; f1, _ = field((L.x, L.y, 0))
    body = n.math("SUBTRACT", f0, n.math("MULTIPLY", n.math("SUBTRACT", 1., A), .75))
    a = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(body, .02, .55), n.ramp(d0, .5, .38)), n.math("POWER", A, .6), True)
    if floor is not None:                                        # thin out just above the ground, so no card is cut off in a straight line
        z = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeNewGeometry").outputs["Position"]).outputs[2]; a = n.math("MULTIPLY", a, n.ramp(z, floor, floor + .9))
    lit = n.math("ADD", .42, n.math("MULTIPLY", n.math("SUBTRACT", f0, f1), 3.0), True)
    col = n.mix(lit, kit._rgba(tone["shade"]), kit._rgba(tone["lit"]))
    dust = n.mix(lit, kit._rgba([q * .42 for q in tone["dust"]]), kit._rgba([q * 1.35 for q in tone["dust"]]))
    col = n.mix(ch.outputs[2], col, dust)
    hot = n.math("MULTIPLY", ch.outputs[0], n.ramp(f0, -.1, .8))
    fire_c = n.mix(n.ramp(hot, .25, .9), (1., .24, .008, 1), (1., .50, .06, 1))
    e = n("ShaderNodeEmission", Color=n.mix(n.ramp(hot, .02, .35), col, fire_c), Strength=n.math("ADD", tone["strength"], n.math("MULTIPLY", hot, 3.2)))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=a, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0])
    return m


def _mat_flash():
    """Muzzle flame on a card: u across, v from the muzzle outward; ragged tongue, white-yellow core."""
    m = bpy.data.materials.new("cannon_flash"); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m)
    uv = n("ShaderNodeTexCoord").outputs["UV"]; s = n("ShaderNodeSeparateXYZ", i0=uv); info = n("ShaderNodeObjectInfo")
    t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame*3.7"
    z = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=n("ShaderNodeMapping", Vector=uv, Scale=(5., 2., 1)).outputs[0], W=n.math("ADD", t.outputs[0], info.outputs["Random"]), Scale=1.6, Detail=4.).outputs[0]
    across = n.math("ABSOLUTE", n.math("SUBTRACT", s.outputs[0], .5)); v = s.outputs[1]
    half = n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1., v, True), .75), n.math("ADD", .11, n.math("MULTIPLY", v, .85)))
    f = n.math("ADD", n.math("SUBTRACT", half, across), n.math("MULTIPLY", n.math("SUBTRACT", z, .52), .42))
    a = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(f, 0., .07), n.ramp(across, .5, .4)), info.outputs["Alpha"])
    col = n.mix(n.ramp(f, .02, .20), (1., .30, .012, 1), (1., .66, .16, 1))
    e = n("ShaderNodeEmission", Color=col, Strength=n.math("ADD", 2.2, n.math("MULTIPLY", n.ramp(f, .06, .34), 11.)))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=a, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0])
    return m


def _fx_card(m, base=False):
    y0 = 0. if base else -.5
    me = bpy.data.meshes.new("fx_card"); me.from_pydata([(-.5, y0, 0), (.5, y0, 0), (.5, y0 + 1, 0), (-.5, y0 + 1, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m); return me


def _lin(o):
    for l in o.animation_data.action.layers:
        for st in l.strips:
            for b in st.channelbags:
                for fc in b.fcurves:
                    for k in fc.keyframe_points: k.interpolation = "LINEAR"


def _cam_fn(cam_from): return cam_from if callable(cam_from) else (lambda f, p=Vector(cam_from): p)


def puffs(coll, items, cam_from, F, tone=SMOKE_DAY, light=(-.6, .8), name="puff", floor=None):
    """Animate smoke cards. items: dicts f0 (birth frame, may be before 1), pos(t), size(t), alpha(t), heat(t), roll(t), dust; t in seconds after birth.
    cam_from: camera position or function frame -> position. light: where the light comes from on screen (right, up)."""
    me = _fx_card(_mat_puff(tone, (light[0], light[1], 0), floor)); cam = _cam_fn(cam_from); out = []
    for i, p in enumerate(items):
        f0 = p["f0"]
        if f0 > F: continue
        o = bpy.data.objects.new(f"{name}_{i:03d}", me); coll.objects.link(o); o.visible_shadow = False
        fs = [f for f in range(max(1, f0), F + 1) if f - f0 <= 24 or (f - f0) % 3 == 0 or f == F]
        if f0 > 1:
            o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f0 - 1)
        for f in fs:
            t = (f - f0 + 1) / 30; q = Vector(p["pos"](t)); s = p["size"](t); o.location = q
            o.rotation_euler = (Vector(cam(f)) - q).to_track_quat("Z", "Y").to_euler("XYZ", o.rotation_euler); o.scale = (s, s, s)
            o.color = (p["heat"](t), p["roll"](t) / 10, p["dust"], max(0., p["alpha"](t)))
            for k in ("location", "rotation_euler", "scale", "color"): o.keyframe_insert(k, frame=f)
        _lin(o); out.append(o)
    return out


def _throw(coll, me, p, v, spin, f0, F, ground, scale=1.0, name="clod", bounce=.18):
    """One lump on a ballistic path from frame f0: hidden before, stays where it lands."""
    o = bpy.data.objects.new(name, me); coll.objects.link(o); p, v = Vector(p), Vector(v); rot = Vector((0, 0, 0)); spin = Vector(spin)
    o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f0 - 1); o.scale = (scale,) * 3; o.keyframe_insert("scale", frame=f0)
    f = f0
    while f <= F:
        o.location = p; o.rotation_euler = rot; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        if v.length < .25 and p.z <= ground(p.x, p.y) + .02: break
        p = p + v / 30 + Vector((0, 0, -9.81 / 1800)); v.z -= 9.81 / 30; rot = rot + spin / 30; g = ground(p.x, p.y)
        if p.z < g:
            p.z = g; v = Vector((v.x * .45, v.y * .45, -v.z * bounce)); spin = spin * .4
            if v.z < .5: v = Vector((v.x * .3, v.y * .3, 0))
            if v.length < .5: v *= 0
        f += 1
    _lin(o); return o


def fire(coll, gun, frame, cam_from, F, size=1.0, muzzle=None, recoil=.30, wind=(.7, .25), ground=None, tone=SMOKE_DAY, light=(-.6, .8), vent=True, dust=True,
         flash=True, puff_count=46, seed=1, power=9000., thin=1.0, floor=None):
    """Fire a gun once. Everything is keyed on objects, so it renders frame by frame in any order.

    coll      collection that receives the effect objects
    gun       the object that recoils along its local -Y, muzzle towards local +Y: GUN_ROOT from build(), or <name>_Gun from build_small().
              Its parent chain may be moved, but must not be animated while the shot goes off.
    frame     the frame of the flash (sound syncs here). May be 0 or negative: the smoke is then already standing at frame 1.
    cam_from  camera position, or a function frame -> position (cards turn to it). Good to +-15 degrees.
    F         last frame of the shot
    size      1.0 = Orban's gun, about .5 = the small bombards
    muzzle    distance from the gun's origin to its muzzle; default MUZZLE (4 m) or SMALL_L / 2 for a small gun
    recoil    metres, up to .35 for the great gun (the bed's saddles clear the mouldings to about .25-.35 m), about .15 for small ones
    wind      (x, y) m/s in world space. ground: function (x, y) -> z for the clods and dust (default: the gun parent's own ground level)
    tone      SMOKE_DAY or SMOKE_NIGHT, or your own dict. light: direction the light comes from ON SCREEN (right, up)
    thin      below 1.0 makes the smoke clear sooner. puff_count: fewer = cheaper; 46 for a hero shot, 14-20 for a gun in the distance
    floor     world z where the smoke thins out (default: the ground under the muzzle)
    Timing: flash frame..frame+2, recoil out in 3 frames and settled after 40, smoke boils for about 1 s and then drifts for 5-8 s.
    Returns dict(muzzle=world position, dir=world direction, frame=frame)."""
    rng = random.Random(seed * 101 + 7); bpy.context.view_layer.update(); W = gun.matrix_world.copy()
    small = "SMALL" in gun.name or "_Gun" in gun.name; y = muzzle if muzzle is not None else (SMALL_L / 2 if small else MUZZLE)
    d = (W.to_3x3() @ Vector((0, 1, 0))).normalized(); M = W @ Vector((0, y, 0)); wv = Vector((wind[0], wind[1], 0)); cam = _cam_fn(cam_from)
    gz = (W.translation.z - (SMALL_Z if small else AXIS_Z)) if ground is None else None
    gnd = ground or (lambda a, b: gz); side = d.cross(Vector((0, 0, 1))).normalized(); up = side.cross(d)
    # recoil in the parent's space
    L0 = gun.location.copy(); back = gun.rotation_euler.to_matrix() @ Vector((0, -1, 0))
    if frame + 40 > 1:
        for df, k in ((-1, 0), (0, .35), (1, .80), (2, 1.0), (4, 1.0), (9, .93), (16, .95), (40, .95)):
            gun.location = L0 + back * recoil * k; gun.keyframe_insert("location", frame=frame + df)
    # flash
    if flash and frame >= 1:
        me = _fx_card(_mat_flash(), True)
        c = Vector(cam(frame)) - M; c = (c - d * c.dot(d)); end_on = c.length < 1.6 * size or c.length < .30 * (Vector(cam(frame)) - M).length
        shapes = [(d, 5.2, 3.4, 1.)] + [(((side * math.cos(a) + up * math.sin(a)) * (1. if end_on else .75) + d * .45).normalized(), rng.uniform(1.5, 2.6), rng.uniform(1.2, 1.8), .9) for a in [rng.uniform(0, .5) + j * 6.283 / 7 for j in range(7)]]
        for ax, ln, wd, al in shapes:
            o = bpy.data.objects.new("fx_flash", me); coll.objects.link(o); o.visible_shadow = False; o.location = M - d * .15
            v = Vector(cam(frame)) - M; x = ax.cross(v).normalized(); z = x.cross(ax).normalized()
            o.rotation_euler = Matrix((x, ax, z)).transposed().to_euler(); o.color = (1, 1, 1, al)
            for df, k in ((-1, 0.), (0, .62), (1, 1.), (2, .72), (3, 0.)):
                o.scale = (wd * size * k, ln * size * k, max(k, 1e-4)); o.keyframe_insert("scale", frame=frame + df)
            _lin(o)
        l = bpy.data.lights.new("fx_flash", "POINT"); l.color = (1., .58, .26); l.shadow_soft_size = .6 * size; l.use_shadow = size > .8
        lo = bpy.data.objects.new("fx_flash", l); coll.objects.link(lo); lo.location = M + d * 1.6 * size + Vector((0, 0, .4))
        for df, k in ((-1, 0.), (0, 1.), (1, .85), (2, .4), (3, .16), (6, .05), (10, 0.)):
            l.energy = power * size * size * k; l.keyframe_insert("energy", frame=frame + df)
    # smoke: a jet that stops dead in the air, a ball round the muzzle, and slow curls that climb
    P = []; S = size
    for i in range(puff_count):
        u = i / puff_count; jet = u < .62; a = rng.uniform(0, 6.283); r = math.sqrt(rng.random())
        reach = (1.0 + 9.5 * (u / .62) ** 1.15) * S if jet else rng.uniform(.2, 2.2) * S
        spread = (.35 + reach / S * .19) * r * S if jet else rng.uniform(.6, 2.0) * S
        off = (side * math.cos(a) + up * math.sin(a)) * spread; k = rng.uniform(5., 8.) if jet else rng.uniform(4., 6.)
        rise = rng.uniform(.18, .62) * (S ** .5); sz = rng.uniform(1.9, 3.1) * (1. + .05 * reach / S) * S; g = rng.uniform(.22, .42) * S ** .5; w0 = rng.uniform(-1, 1) * 2.4; w1 = rng.uniform(-.25, .25); r0 = rng.uniform(0, 6.3)
        life = rng.uniform(3.2, 6.5) * thin; den = rng.uniform(.80, 1.); ht = rng.uniform(.6, 1.)
        def pos(t, off=off, reach=reach, k=k, rise=rise):
            e = 1 - math.exp(-k * t); q = M + d * reach * e + off * (1 - math.exp(-k * .7 * t)) + wv * max(0., t - .25) * .8 + Vector((0, 0, rise * t))
            q.z = max(q.z, gnd(q.x, q.y) + .9 * S); return q
        P.append(dict(f0=frame + (0 if jet else rng.randrange(3)), pos=pos, dust=0.,
                      size=lambda t, sz=sz, g=g: sz * (.22 + .78 * (1 - math.exp(-4.2 * t))) + g * t,
                      alpha=lambda t, life=life, den=den: den * (1 - max(0., t - .5) / life) if t < life else 0.,
                      heat=lambda t, ht=ht: ht * max(0., 1 - t / .17) ** 1.2,
                      roll=lambda t, r0=r0, w0=w0, w1=w1: r0 + w0 * (1 - math.exp(-1.6 * t)) / 1.6 + w1 * t))
    if vent and not small:
        v0 = W @ Vector((0, VENT_Y, BREECH_R)); vz = (W.to_3x3() @ Vector((0, 0, 1))).normalized()
        for i in range(8):
            h = rng.uniform(.4, 3.0); dx = Vector((rng.gauss(0, .12), rng.gauss(0, .12), 0)); sz = rng.uniform(.5, 1.0); r0 = rng.uniform(0, 6)
            P.append(dict(f0=frame, dust=0., pos=lambda t, h=h, dx=dx: v0 + vz * h * (1 - math.exp(-7 * t)) + (dx * 3 + wv * .7) * t + Vector((0, 0, .5 * t)), size=lambda t, sz=sz: sz * (.3 + .7 * (1 - math.exp(-4 * t))) + .45 * t,
                          alpha=lambda t: .75 * max(0., 1 - t / 2.4), heat=lambda t: .9 * max(0., 1 - t / .12), roll=lambda t, r0=r0: r0 + .5 * t))
    # dust shaken off the ground and bed
    if dust:
        ln = 4.4 * (.5 if small else 1.)
        for i in range(int(40 * min(1., .35 + .65 * size))):
            s = 1 if i % 2 else -1; yy = rng.uniform(-ln, ln * 1.5); xx = s * rng.uniform(1.1, 2.6) * (S if small else 1.); b = W @ Vector((xx, yy, 0)); b.z = gnd(b.x, b.y) + .3
            o_ = side * (s * rng.uniform(.5, 1.7)) + d * rng.uniform(-.3, 1.4); sz = rng.uniform(1.3, 2.6) * max(S, .5); r0 = rng.uniform(0, 6); h = rng.uniform(.25, .8); den = rng.uniform(.6, .9); life = rng.uniform(1.6, 3.4)
            P.append(dict(f0=frame + 1 + rng.randrange(4), dust=1., heat=lambda t: 0., pos=lambda t, b=b, o_=o_, h=h: b + o_ * (1 - math.exp(-3 * t)) + wv * t * .5 + Vector((0, 0, h * (1 - math.exp(-4 * t)) + .10 * t)),
                          size=lambda t, sz=sz: sz * (.3 + .7 * (1 - math.exp(-3.5 * t))) + .3 * t, alpha=lambda t, den=den, life=life: den * max(0., 1 - t / life), roll=lambda t, r0=r0: r0 + .35 * t))
        if frame >= 2:
            me = [rock_mesh(9, .045), rock_mesh(11, .03)]
            for i in range(int(44 * min(1., .3 + .7 * size))):
                s = rng.choice((-1, 1)); b = W @ Vector((s * rng.uniform(.7, 2.7) * (S if small else 1.), rng.uniform(-ln, ln), 0)); b.z = gnd(b.x, b.y) + (0. if rng.random() < .6 else rng.uniform(.3, 1.))
                _throw(coll, me[i % 2], b, (rng.gauss(0, .45), rng.gauss(0, .45), rng.uniform(.8, 2.6)), [rng.uniform(-9, 9) for _ in range(3)], frame + 1 + rng.randrange(3), F, gnd, rng.uniform(.5, 1.5))
    puffs(coll, P, cam_from, F, tone, light, "gunsmoke", gnd(M.x, M.y) if floor is None else floor)
    return dict(muzzle=M, dir=d, frame=frame)


def shard_mesh(seed, r=.12, mat=None):
    """Sharp broken stone: the hull of a few points in a flattened box, flat shaded."""
    import bmesh
    g = random.Random(seed); bm = bmesh.new(); a, b, c = g.uniform(.8, 1.3), g.uniform(.6, .95), g.uniform(.4, .8)
    for _ in range(13): q = Vector([g.uniform(-1, 1) for _ in range(3)]); k = max(abs(t) for t in q); bm.verts.new((q.x / k * r * a, q.y / k * r * b, q.z / k * r * c))
    h = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=list(set(h["geom_interior"]) | set(h["geom_unused"])), context="VERTS")
    me = bpy.data.meshes.new(f"cannon_shard{seed}"); bm.to_mesh(me); bm.free(); me.materials.append(mat or mats()["rock"]); me.shade_flat(); return me


def burst(coll, point, normal, frame, F, cam_from, size=1.0, stones=60, stone_mats=None, ground=None, dust=1.0, tone=SMOKE_DAY, light=(-.6, .8), seed=1, puff_count=26, speed=1.0, life=3.0, floor=None, chunk=1.0):
    """A ball strikes masonry (dust=1) or anything else at `point`: dust boils out along `normal`, broken stone flies and falls.
    size 1.0 = one ball of the great gun. stones: number of thrown pieces (their meshes are shared). life: seconds until the dust is thin.
    chunk: size factor of the pieces.
    ground: function (x, y) -> z where the pieces come to rest. stone_mats: material for the pieces (default: field stone)."""
    rng = random.Random(seed * 31 + 5); p, nv = Vector(point), Vector(normal).normalized(); s1 = nv.cross(Vector((0, 0, 1))).normalized(); s2 = s1.cross(nv); gnd = ground or (lambda x, y: 0.); P = []
    for i in range(puff_count):
        a = rng.uniform(0, 6.283); r = math.sqrt(rng.random()) * 2.0 * size; reach = rng.uniform(.4, 4.2) * size; off = (s1 * math.cos(a) + s2 * math.sin(a)) * r; k = rng.uniform(3.5, 6.5); sz = rng.uniform(1.5, 3.0) * size; r0 = rng.uniform(0, 6); fall = rng.uniform(-.1, .5); lf = life * rng.uniform(.7, 1.25); w0 = rng.uniform(-1, 1)
        P.append(dict(f0=frame + rng.randrange(3), dust=dust * rng.uniform(.55, .9), heat=lambda t: 0., pos=lambda t, off=off, reach=reach, k=k, fall=fall: p + nv * reach * (1 - math.exp(-k * t)) + off * (1 - math.exp(-k * .8 * t)) + Vector((.5 * t, 0, fall * t)),
                      size=lambda t, sz=sz: sz * (.2 + .8 * (1 - math.exp(-4.5 * t))) + .5 * size * t, alpha=lambda t, lf=lf: max(0., 1 - t / lf), roll=lambda t, r0=r0, w0=w0: r0 + w0 * (1 - math.exp(-1.5 * t))))
    puffs(coll, P, cam_from, F, tone, light, "burst", floor)
    if stones:
        big = [shard_mesh(20 + i, (.17, .13, .10, .08, .06, .05, .04)[i], stone_mats) for i in range(7)]
        for i in range(stones):
            m = big[i % 7]; a = rng.uniform(0, 6.283); q = math.sqrt(rng.random()); v = (nv * rng.uniform(2.5, 10.) + (s1 * math.cos(a) + s2 * math.sin(a)) * q * rng.uniform(1, 5.5) + Vector((0, 0, rng.uniform(0, 3.)))) * speed * size ** .5
            b = p + (s1 * math.cos(a) + s2 * math.sin(a)) * q * 1.1 * size + nv * .15
            _throw(coll, m, b, v, [rng.uniform(-8, 8) for _ in range(3)], frame + rng.randrange(2), F, gnd, rng.uniform(.6, 1.35) * size ** .3 * chunk, "burst_stone")


# ------------------------------------------------------------------ public entry
def build(collection, mode="firing", cutaway_gun=False, screen_angle=0.0, elevation=ELEV, wagons=4, yokes=3, hitched=False, prefix=None):
    """mode: 'gun' (gun alone, bore axis on Z=0) | 'firing' | 'cutaway' | 'transport' | 'small'. cutaway_gun=True is mode 'cutaway'.
    Returns the object to move: GUN_ROOT, or TRAIN_ROOT for transport."""
    rnd.seed(1453)
    if cutaway_gun or mode == "cutaway": return cutaway(collection, "CUT_" if prefix is None else prefix)
    if mode == "transport": return transport(collection, "T_" if prefix is None else prefix, wagons, yokes, hitched)
    if mode == "small": return build_small(collection, name=prefix or "SMALL_0")
    pre = prefix or ""; g = build_gun(collection, pre)
    if mode == "firing":
        g.location.z = AXIS_Z; g.rotation_euler.x = elevation
        firing_position(collection, pre, screen_angle, elevation)
    return g


# ------------------------------------------------------------------ previews
def _ground(coll, ruts=False):
    def h(x, y):
        z = -.02 + .035 * noise.noise(Vector((x * .6, y * .6, 0))) + .02 * noise.noise(Vector((x * 2.6, y * 2.6, 5))) + .010 * noise.noise(Vector((x * 8, y * 8, 1)))
        if ruts and abs(abs(x) - 1.24) < .26: z -= .05 * math.cos((abs(x) - 1.24) / .26 * math.pi / 2)
        return z - .0
    a = _heightfield("PREVIEW_ground", h, -16, 16, -16, 20, .125, coll, mats()["soil"], -9)
    g = kit.Mesh(); g.face([(-900, -900, -.10), (900, -900, -.10), (900, 900, -.10), (-900, 900, -.10)])
    g.obj("PREVIEW_plain", [kit.mat_ground("cannon_plain", amount=.55)], coll)
    r = [rock_mesh(9, .05), rock_mesh(11, .035)]
    q = random.Random(5)
    for i in range(260):
        x, y = q.uniform(-9, 9), q.uniform(-10, 12)
        if (abs(x) < 2.3 and abs(y) < 7) or rampart_height(x, y) > -.1: continue
        _put(f"PREVIEW_pebble{i}", r[i % 2], coll, (x, y, -.01), [q.uniform(0, 6) for _ in range(3)], q.uniform(.4, 1.5))


def _tris(coll):
    return sum(sum(p.loop_total - 2 for p in o.data.polygons) for o in coll.all_objects if o.type == "MESH")


if __name__ == "__main__":
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    full = not want or "all" in want
    W = lambda *k: full or any(x in want for x in k)
    kit.reset(); sc = bpy.context.scene
    F, X, Tr, Sm, G = (kit.collection(n) for n in ("CANNON_firing", "CANNON_cutaway", "CANNON_transport", "CANNON_small", "PREVIEW"))
    scr = None
    if W("hero", "muzzle", "position", "rear", "time", "vent"): build(F); scr = bpy.data.objects["SCREEN"]
    if W("cutaway", "cutclose"): build(X, "cutaway")
    if W("transport", "wheels"): build(Tr, "transport")
    if W("battery"): battery(Sm, 4, 4.6, (-6.9, 0, 0))
    for c in (F, X, Tr, Sm): print("TRIS", c.name, _tris(c))
    _ground(G, ruts=W("transport") and not full)
    show = lambda c: [setattr(k, "hide_render", k is not c) for k in (F, X, Tr, Sm)]
    sun = kit.lighting(sun_elev=22, sun_az=205)
    def shot(name, loc, tgt, lens, coll, az=205, el=22, **k):
        show(coll); e, a = math.radians(el), math.radians(az)
        sun.rotation_euler = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))).to_track_quat("Z", "Y").to_euler()
        c = kit.camera(loc, tgt, lens); kit.render("cannon_" + name, exposure=.45, **k); bpy.data.objects.remove(c)
    if scr: scr.rotation_euler.x = math.radians(78)
    if W("hero"): shot("hero", (-4.9, 5.0, 2.55), (.1, .75, 1.35), 27, F, 165)
    if W("muzzle"): shot("muzzle", (-1.75, 5.75, 2.25), (-.05, 3.55, 1.72), 34, F, 125)
    if W("vent"): shot("vent", (-1.15, -4.1, 3.0), (0, -2.8, 1.75), 40, F, 190)
    if W("rear"): shot("rear", (-6.2, -9.0, 3.4), (0, -1.6, 1.3), 32, F, 200)
    if scr: scr.rotation_euler.x = 0
    if W("position"): shot("position", (-10.5, -8.5, 6.0), (.2, .6, 1.0), 32, F, 200)
    if W("cutaway"): shot("cutaway", (-7.6, 3.6, 3.4), (0, .1, 1.2), 34, X, 195)
    if W("cutclose"): shot("cutaway_close", (-3.2, -.9, 2.35), (0, -.6, 1.3), 34, X, 195)
    if W("transport"): shot("transport", (-10.2, 14.2, 4.4), (-.6, 3.3, .8), 34, Tr, 165)
    if W("wheels"): shot("transport_close", (-4.4, 1.2, 1.9), (0, -.9, 1.4), 32, Tr, 190)
    if W("battery"): shot("battery", (-11.5, 5.2, 2.7), (-1.8, -.4, .6), 34, Sm, 150)
    if W("time"):
        if scr: scr.rotation_euler.x = math.radians(78)
        shot("hero_1080", (-4.9, 5.0, 2.55), (.1, .75, 1.35), 27, F, 165, w=1920, h=1080)
        shot("hero_1080", (-4.9, 5.0, 2.55), (.1, .75, 1.35), 27, F, 165, w=1920, h=1080)      # second run: shaders warm
    if full:
        X.hide_viewport = Tr.hide_viewport = Sm.hide_viewport = True; show(F); kit.save("cannon")
