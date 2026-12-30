"""LF05 worlds. Owner: `world`. Six places, each its own function. 1 unit = 1 m, Z up. One place per Blender scene (shotlib resets between shots).

Every set function builds its place in collection c, sets its own sky and lamps, and returns a namespace `h`; h.exp is the view exposure to
return from the shot. Call fx.finish(**h.grade) last. All motion is a pure function of the frame number (one frame handler), so frames can
be rendered in any order.

    import build_world as W
    h = W.harbor(c)                                   sea, lagoon (centre W.LAGOON, radius 15), reef, town, start line x=-70, finish gate x=130
    b = W.Boat(c, "red"); b.run(W.lagoon_path(), f0=1, speed=11, start=0)      path + wake + spray; b.at(f) = position; W.race_path(lane)
    b.burn()                                          soft flame, sparks, smoke, warm lamp; follows the path of the boat
    t = W.Target(c, (x, y)); t.hits([40, 170])        bursts at those frames and pops up again `back` frames later
    h = W.test_floor(c); W.Crawler(c, "table", (x, y), heading).walk(speed)
    tw = W.Tower(c, (0, 0)); tw.grow(1, 60); tw.fall(90)       6.3 m, falls along +X as a stiff rod under gravity; tw.impact = frame of the hit
    h = W.molecules(c)        h.mols = list of empties that turn          h = W.ward(c)       room x -4..4, y 0..40, sun from +X
    h = W.clip_macro(c)       one clip 1.6 long at the origin             h = W.horizon(c)    field of clips, towers, fog
    h = W.house(c)            h.tide(f0, f1, y0, y1) moves the metal; h.window(f) puts the light out
    h = W.pods(c)             aisle along +Y, bicycle at (0, 5.4)
    h = W.midas(c)            h.gild["grapes"|"bread"|"cup"|"doll"].spread(f0, f1)

Water, molecules, ward, pods, midas need fx.reflections(.3) in the shot (after the build), or water and gold look flat.
Pictures and tests:  run_blender.py blender/build_world.py still|time|save <view>[,<view>] [frame]        views: see VIEWS at the end
"""
import math, os, random, sys
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector as V
import kit, fx
PI = math.pi
FPS = 30.
sstep = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1., max(0., (x - a) / (b - a))))
lerp = lambda a, b, k: a + (b - a) * k

# ------------------------------------------------------------------ frame updates
_UPD = []
def _tick(scene, *_):
    for fn in _UPD: fn(scene.frame_current)
def on_frame(fn):
    """fn(frame) runs at every frame change. Must depend on the frame number only."""
    hs = bpy.app.handlers.frame_change_post
    if _tick not in hs: _UPD.clear(); hs.append(_tick)
    _UPD.append(fn)


# ------------------------------------------------------------------ geometry helpers (all write into a kit.Mesh)
def grid(M, rows, mat=0, loop=False, uv=None):
    """Skin over rows of points. loop closes each row. mat = number or f(i, j). uv = f(i, j) or None."""
    n = len(rows[0])
    for i in range(len(rows) - 1):
        for j in range(n if loop else n - 1):
            k = (j + 1) % n
            P = [rows[i][j], rows[i][k], rows[i + 1][k], rows[i + 1][j]]
            M.face(P, mat(i, j) if callable(mat) else mat, [uv(i, j), uv(i, j + 1), uv(i + 1, j + 1), uv(i + 1, j)] if uv else None)


def tube(M, pts, r, n=8, mat=0, closed=False, cap=True):
    """Round bar along points; the section is carried along without twist. r = number or f(share of the length)."""
    pts = [V(p) for p in pts]; m = len(pts); rows = []; side = None
    for i, p in enumerate(pts):
        a, b = (pts[i - 1], pts[(i + 1) % m]) if closed else (pts[max(0, i - 1)], pts[min(m - 1, i + 1)])
        t = (b - a).normalized()
        if side is None: side = t.orthogonal().normalized()
        side = (side - t * side.dot(t)).normalized(); up = t.cross(side); q = r(i / (m - 1)) if callable(r) else r
        rows.append([p + (side * math.cos(2 * PI * k / n) + up * math.sin(2 * PI * k / n)) * q for k in range(n)])
    if closed:
        s0 = rows[0]; best = min(range(n), key=lambda s: sum((rows[-1][j] - s0[(j + s) % n]).length for j in range(n)))
        rows.append([s0[(j + best) % n] for j in range(n)])
    grid(M, rows, mat, loop=True)
    if cap and not closed: M.face(list(reversed(rows[0])), mat); M.face(rows[-1], mat)


def rbox(M, c, size, r=.04, seg=2, mat=0, rot=None):
    """Box with round edges. c = centre, size = full size."""
    h = [s / 2 for s in size]; r = min(r, *(x * .98 for x in h)); rows = []; R = rot.to_matrix() if rot else None; c = V(c)
    P = lambda x, y, z: c + (R @ V((x, y, z)) if R else V((x, y, z)))
    for hem in (-1, 1):
        for e in range(seg + 1):
            el = (-PI / 2 + PI / 2 * e / seg) if hem < 0 else PI / 2 * e / seg; row = []
            for q in range(4):
                sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[q]
                for a in range(seg + 1):
                    az = PI / 2 * (q + a / seg); row.append(P(sx * (h[0] - r) + r * math.cos(el) * math.cos(az), sy * (h[1] - r) + r * math.cos(el) * math.sin(az), hem * (h[2] - r) + r * math.sin(el)))
            rows.append(row)
    grid(M, rows, mat, loop=True)
    k = seg + 1; M.face([rows[-1][q * k] for q in range(4)], mat); M.face([rows[0][q * k] for q in (3, 2, 1, 0)], mat)


def superball(M, c, size, e1=1., e2=1., n=24, m=14, mat=0, warp=None, rot=None, lo=-1., hi=1.):
    """Superellipsoid: e = 1 ball, e < 1 boxy (pillows, pods, loaves). lo..hi cuts it in latitude (-1..1). warp(p) changes local points."""
    c = V(c); R = rot.to_matrix() if rot else None; sp = lambda x, e: math.copysign(abs(x) ** e, x); rows = []
    for i in range(m + 1):
        v = (lo + (hi - lo) * i / m) * PI / 2; row = []
        for j in range(n):
            u = 2 * PI * j / n; p = V((size[0] / 2 * sp(math.cos(v), e1) * sp(math.cos(u), e2), size[1] / 2 * sp(math.cos(v), e1) * sp(math.sin(u), e2), size[2] / 2 * sp(math.sin(v), e1)))
            if warp: p = V(warp(p))
            row.append(c + (R @ p if R else p))
        rows.append(row)
    grid(M, rows, mat, loop=True, uv=lambda i, j: (j / n * PI * size[0] * .5, i / m * size[2]))


def ball(M, c, r, n=16, m=10, mat=0): superball(M, c, (2 * r,) * 3, n=n, m=m, mat=mat)
def torus(M, c, R, r, n=32, k=8, mat=0, rot=None):
    Q = rot.to_matrix() if rot else Matrix.Identity(3); tube(M, [V(c) + Q @ V((R * math.cos(2 * PI * i / n), R * math.sin(2 * PI * i / n), 0)) for i in range(n)], r, k, mat, closed=True)


def done(M, name, mats, c, smooth=38, parent=None, loc=None):
    """Mesh -> object: doubles merged, normals outwards, smooth with sharp edges over `smooth` degrees."""
    o = M.obj(name, mats, c); b = bmesh.new(); b.from_mesh(o.data)
    bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(smooth))
    if parent: o.parent = parent
    if loc: o.location = loc
    return o


def empty(c, name, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); c.objects.link(o); o.location = loc; return o


# ------------------------------------------------------------------ materials, skies, lamps
_ENV = dict(haze=None)            # haze = (colour, metres to 63 %) used by mat(); near = clear metres; low = (height, share) ground fog. Each set writes it first


def _out(m, n, shader, disp=None):
    hz = _ENV["haze"]
    if hz:
        d = n("ShaderNodeCameraData").outputs["View Distance"]; d = n.math("MAXIMUM", n.math("SUBTRACT", d, _ENV.get("near", 0.)), 0.); f = n.math("SUBTRACT", 1., n.math("EXPONENT", n.math("DIVIDE", d, -hz[1])))
        if _ENV.get("low"): h, k = _ENV["low"]; z = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeNewGeometry").outputs["Position"]).outputs[2]; g = n.math("MULTIPLY", n.math("EXPONENT", n.math("DIVIDE", n.math("MAXIMUM", z, 0.), -h)), k); f = n.math("ADD", f, n.math("MULTIPLY", n.math("SUBTRACT", 1., f), g), True)
        shader = n("ShaderNodeMixShader", i0=f, i1=shader, i2=n("ShaderNodeEmission", Color=kit._rgba(hz[0]), Strength=1.).outputs[0]).outputs[0]
    n("ShaderNodeOutputMaterial", Surface=shader); return m


def mat(name, col, rough=.5, metal=0., coat=0., vary=0., scale=3., bump=0., dist=.01, emit=0., sheen=0., sss=0., col2=None, tex=None, tex_size=.4, gild=None, spec=.5, detail=4.):
    """Principled surface. vary/col2 = soft mottling, bump = relief from the same noise, tex = cloth from fx textures (box mapped), gild = Gild."""
    m, n = kit._start(name); tc = n("ShaderNodeTexCoord").outputs["Object"]; c = kit._rgba(col); kw = {}; ro = rough
    if vary or bump or col2:
        a = n("ShaderNodeTexNoise", Vector=tc, Scale=scale, Detail=detail, Roughness=.6).outputs[0]; k = n.ramp(a, .32, .68)
        c = n.mix(k, kit._rgba([x * (1 - vary) for x in col]), kit._rgba(col2 or [min(1., x * (1 + vary)) for x in col]))
        if bump: kw["Normal"] = n("ShaderNodeBump", Strength=bump, Distance=dist, Height=a).outputs[0]
    if tex:
        v = n("ShaderNodeMapping", Vector=tc, Scale=(1 / tex_size,) * 3).outputs[0]; im = fx._img(tex, "diff")
        g = n.math("DIVIDE", n("ShaderNodeRGBToBW", i0=n("ShaderNodeTexImage", Vector=v, props=dict(image=im, projection="BOX", projection_blend=.3)).outputs[0]).outputs[0], fx._mean(im))
        c = n.mix(1., c, n("ShaderNodeCombineColor", i0=g, i1=g, i2=g).outputs[0], "MULTIPLY"); b_ = n("ShaderNodeRGBToBW", i0=n("ShaderNodeTexImage", Vector=v, props=dict(image=fx._img(tex, "rough"), projection="BOX", projection_blend=.3)).outputs[0]).outputs[0]; kw["Normal"] = n("ShaderNodeBump", Strength=.6, Distance=.004, Height=b_).outputs[0]
    b = n("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=ro, Metallic=metal, Coat_Weight=coat, Coat_Roughness=.06, Sheen_Weight=sheen, Specular_IOR_Level=spec, **kw)
    if emit: b.inputs["Emission Color"].default_value = kit._rgba(col); b.inputs["Emission Strength"].default_value = emit
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.03, .012, .006)
    return _out(m, n, gild.wrap(n, b.outputs[0], kw.get("Normal")) if gild else b.outputs[0])


def sky(stops, strength=1., cam=None, clouds=0., cloud_col=(1., .80, .62), cards=(), below=None):
    """World from (height -1..1, colour) stops. cam = colour the camera sees instead (reflections and light keep the rest).
    cards = soft boxes that only light and mirror: (azimuth, elevation, half width, half height in degrees, strength, colour)."""
    sc = bpy.context.scene; w = bpy.data.worlds.new("world"); sc.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = kit._N(w)
    try: w.probe_resolution = "1024"
    except Exception: pass
    d = n("ShaderNodeVectorMath", props=dict(operation="NORMALIZE"), i0=n("ShaderNodeTexCoord").outputs["Generated"]).outputs[0]; z = n("ShaderNodeSeparateXYZ", i0=d)
    r = n("ShaderNodeValToRGB", i0=z.outputs[2]); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for k, (p, c) in zip(e, stops): k.position = p; k.color = kit._rgba(c)
    col = r.outputs[0]
    if clouds:
        h = n.math("ADD", n.math("ABSOLUTE", z.outputs[2]), .10); p = n("ShaderNodeCombineXYZ", i0=n.math("DIVIDE", z.outputs[0], h), i1=n.math("DIVIDE", z.outputs[1], h)).outputs[0]
        a = n("ShaderNodeTexNoise", Vector=p, Scale=.55, Detail=5., Roughness=.55).outputs[0]
        col = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(a, .50, .74), n.ramp(z.outputs[2], .0, .10)), clouds), col, kit._rgba(cloud_col))
    if below is not None: col = n.mix(n.ramp(z.outputs[2], -.03, -.16), col, kit._rgba(below))
    seen = n("ShaderNodeLightPath").outputs["Is Camera Ray"]; sh = n("ShaderNodeBackground", Color=col, Strength=strength).outputs[0]
    for az, el, ha, he, st, cc in cards:
        a, b = math.radians(az), math.radians(el); fw = V((math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))); rt = V((-math.sin(a), math.cos(a), 0)); up = fw.cross(rt)
        dot = lambda v: n("ShaderNodeVectorMath", props=dict(operation="DOT_PRODUCT"), i0=d, i1=tuple(v)).outputs["Value"]
        f = dot(fw); g = n.math("MAXIMUM", f, .001); mask = n.math("MULTIPLY", n.math("GREATER_THAN", f, 0.), n.math("SUBTRACT", 1., seen))
        for ax, ha_ in ((rt, ha), (up, he)):
            q = math.tan(math.radians(ha_)); mask = n.math("MULTIPLY", mask, n("ShaderNodeMapRange", i0=n.math("ABSOLUTE", n.math("DIVIDE", dot(ax), g)), i1=q * 1.12, i2=q * .88).outputs[0])
        sh = n("ShaderNodeAddShader", i0=sh, i1=n("ShaderNodeBackground", Color=kit._rgba(cc), Strength=n.math("MULTIPLY", mask, st)).outputs[0]).outputs[0]
    if cam is not None: sh = n("ShaderNodeMixShader", i0=seen, i1=sh, i2=n("ShaderNodeBackground", Color=kit._rgba(cam), Strength=1.).outputs[0]).outputs[0]
    n("ShaderNodeOutputWorld", Surface=sh); return w


def sun(c, az, elev, power, col=(1., .9, .8), soft=1., res=.004):
    l = bpy.data.lights.new("sun", "SUN"); l.energy = power; l.color = col; l.angle = math.radians(soft); l.shadow_maximum_resolution = res; o = bpy.data.objects.new("sun", l); c.objects.link(o)
    a, e = math.radians(az), math.radians(elev); o.rotation_euler = V((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))).to_track_quat("Z", "Y").to_euler(); return o
def area(c, loc, target, power, size=(2, 2), col=(1, 1, 1), shadow=True, spec=1.):
    l = bpy.data.lights.new("area", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power; l.color = col; l.use_shadow = shadow; l.specular_factor = l.transmission_factor = spec
    o = bpy.data.objects.new("area", l); c.objects.link(o); o.location = loc; o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return o
def dof(target, fstop=4.):
    cam = bpy.context.scene.camera; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (V(target) - cam.location).length


# ------------------------------------------------------------------ particles (closed form: position = f(frame))
class Particles:
    """n particles born along emit(t[n]) -> (pos[n,3], vel[n,3]) in seconds. shape: sprite (soft card to the camera), streak (soft card drawn out along the motion: length = size + speed * stretch;
    rel = share of the birth speed left out of that direction, so flames point along their own rise), shard (thin curved piece that tumbles), gem, ball. vary = spread of the sizes (many small, few big).
    once = all born at `start` (a burst); otherwise born evenly for ever after `start`. size, color, alpha are functions of age 0..1."""
    SH = dict(gem=([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]))
    def __init__(s, c, name, n, emit, life, start, size, color=None, alpha=None, vel=(0, 0, 0), spread=(0, 0, 0), jitter=(0, 0, 0), grav=0., drag=0., shape="sprite", mat=None, once=False, seed=1, floor=None, stop=1e9, stretch=.018, rel=0., vary=0., spin=9.):
        s.__dict__.update({k: v for k, v in locals().items() if k != "s"}); s.start = start / FPS; s.stop = stop / FPS
        if shape in ("ball", "drop"):
            b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=2, radius=1.); vs = [tuple(v.co) for v in b.verts]; fs = [tuple(v.index for v in f.verts) for f in b.faces]; b.free()
        elif shape == "gem": vs, fs = s.SH["gem"]
        elif shape == "shard":
            U = np.linspace(-1, 1, 6); vs = [(u, w * (.40 - .34 * u) + .16 * u * u, .55 * u * u + .10 * w * w) for u in U for w in (-1, 0, 1)]; fs = [(i * 3 + j, i * 3 + 3 + j, i * 3 + 4 + j, i * 3 + 1 + j) for i in range(5) for j in (0, 1)]
        else: vs, fs = [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)]
        s.base = np.array(vs, float); k = len(vs); me = bpy.data.meshes.new(name)
        me.from_pydata([(0, 0, -50)] * (k * n), [], [tuple(i * k + j for j in f) for i in range(n) for f in fs])
        if shape in ("sprite", "streak"): me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.tile([0, 0, 1, 0, 1, 1, 0, 1], n).astype(np.float32))
        if shape in ("ball", "drop", "shard"): me.shade_smooth()
        me.attributes.new("col", "FLOAT_COLOR", "POINT"); me.attributes.new("rnd", "FLOAT", "POINT"); me.materials.append(mat)
        s.ob = bpy.data.objects.new(name, me); c.objects.link(s.ob); s.ob.visible_shadow = False
        s.phase = np.random.default_rng(seed).permutation(n) / n; on_frame(s.update)
    def _h(s, gen, k): x = np.sin((np.arange(s.n) + gen * 131.7) * (12.9898 + k * 3.17) + s.seed * 7.7 + k) * 43758.5453; return x - np.floor(x)
    def update(s, f):
        t = f / FPS; L = s.life; n = s.n
        if s.once: gen = np.zeros(n); born = np.full(n, s.start); age = np.full(n, t - s.start) / (.55 + .45 * s.phase)
        else: x = t / L + s.phase; gen = np.floor(x); age = (x - gen) * L; born = t - age
        ok = (born >= s.start - 1e-6) & (born <= s.stop) & (age >= 0) & (age < L); R = lambda k: s._h(gen, k)
        p0, v0 = s.emit(born); v = np.asarray(v0, float) + np.array(s.vel) + np.stack([(R(i) * 2 - 1) * s.spread[i] for i in range(3)], 1)
        a = age[:, None]; k = (1 - np.exp(-s.drag * a)) / s.drag if s.drag else a
        P = np.asarray(p0, float) + np.stack([(R(i + 3) * 2 - 1) * s.jitter[i] for i in range(3)], 1) + v * k; P[:, 2] += -.5 * s.grav * age ** 2
        q = np.clip(age / L, 0, 1); sz = s.size(q) * (.6 + .8 * R(7) if not s.vary else np.exp(s.vary * (R(7) + R(10) + R(11) - 1.7) * 1.6)) * ok
        if s.floor is not None: sz = sz * (P[:, 2] > s.floor) if s.shape not in ("sprite", "streak") else sz * (P[:, 2] > s.floor)
        col = np.ones((n, 4)); col[:, :3] = s.color(q) if s.color else 1.; col[:, 3] = s.alpha(q) if s.alpha else 1.; rnd = R(8)
        if s.shape in ("shard", "streak"):                  # nothing flies into the lens
            sz = np.minimum(sz, s.size(q) * 1.9) * np.clip((np.linalg.norm(P - np.array(bpy.context.scene.camera.matrix_world)[:3, 3], axis=1) - 2.2) / 2.2, 0, 1)
        if s.shape == "sprite":
            M = np.array(bpy.context.scene.camera.matrix_world); r, u, w = M[:3, 0], M[:3, 1], M[:3, 3]; o = np.argsort(-((P - w) ** 2).sum(1)); P, sz, col, rnd = P[o], sz[o], col[o], rnd[o]
            ang = rnd * 6.28 + q[o] * (rnd - .5) * 1.5; ca, sa = np.cos(ang), np.sin(ang); b = s.base
            X = b[None, :, 0] * ca[:, None] - b[None, :, 1] * sa[:, None]; Y = b[None, :, 0] * sa[:, None] + b[None, :, 1] * ca[:, None]
            W = P[:, None] + (X[..., None] * r + Y[..., None] * u) * sz[:, None, None]
        elif s.shape == "streak":
            M = np.array(bpy.context.scene.camera.matrix_world); w = M[:3, 3]; vel = v * (np.exp(-s.drag * a) if s.drag else 1.) - np.asarray(v0, float) * s.rel; vel[:, 2] -= s.grav * age
            o = np.argsort(-((P - w) ** 2).sum(1)); P, sz, col, rnd, vel = P[o], sz[o], col[o], rnd[o], vel[o]; see = P - w; see /= np.linalg.norm(see, axis=1)[:, None] + 1e-9
            ax = vel - see * (vel * see).sum(1)[:, None]; sp = np.linalg.norm(ax, axis=1); ax = np.where(sp[:, None] > 1e-3, ax / (sp[:, None] + 1e-9), M[:3, 1]); sd = np.cross(ax, see); ln = sz + sp * s.stretch * .5 * (sz > 0); b = s.base
            W = P[:, None] + b[None, :, 0, None] * sd[:, None] * sz[:, None, None] + b[None, :, 1, None] * ax[:, None] * ln[:, None, None]
        elif s.shape == "shard":
            ax = np.stack([R(20) - .5, R(21) - .5, R(22) - .5], 1); ax /= np.linalg.norm(ax, axis=1)[:, None] + 1e-9; an = R(23) * 6.28 + age * s.spin * (R(24) - .5) * 2; ca, sa = np.cos(an)[:, None, None], np.sin(an)[:, None, None]
            b = np.broadcast_to(s.base[None], (n, *s.base.shape)); A = ax[:, None]; W = P[:, None] + (b * ca + np.cross(np.broadcast_to(A, b.shape), b) * sa + A * (b * A).sum(2, keepdims=True) * (1 - ca)) * sz[:, None, None]
        else: W = P[:, None] + s.base[None] * sz[:, None, None]
        W[sz <= 0] = (0, 0, -50); me = s.ob.data; k = len(s.base)
        me.vertices.foreach_set("co", W.astype(np.float32).ravel()); me.attributes["col"].data.foreach_set("color", np.repeat(col, k, 0).astype(np.float32).ravel()); me.attributes["rnd"].data.foreach_set("value", np.repeat(rnd, k).astype(np.float32)); me.update()


def sprite_mat(name, strength=1., add=False, noise=.6, soft=.0):
    """Soft round puff. add = light on light (fire); otherwise a cloud that covers (smoke, dust, spray)."""
    m, n = kit._start(name); m.surface_render_method = "BLENDED"; m.use_backface_culling = False
    uv = n("ShaderNodeTexCoord").outputs["UV"]; a = n("ShaderNodeAttribute", props=dict(attribute_name="col")); r = n("ShaderNodeAttribute", props=dict(attribute_name="rnd")).outputs["Fac"]
    d = n("ShaderNodeVectorMath", props=dict(operation="DISTANCE"), i0=uv, i1=(.5, .5, 0)).outputs["Value"]; z = n("ShaderNodeTexNoise", props=dict(noise_dimensions="4D"), Vector=uv, W=n.math("MULTIPLY", r, 60.), Scale=2.6, Detail=3.).outputs[0]
    d = n.math("ADD", d, n.math("MULTIPLY", n.math("SUBTRACT", z, .5), noise)); k = n("ShaderNodeMapRange", props=dict(interpolation_type="SMOOTHSTEP"), i0=d, i1=.44, i2=soft).outputs[0]
    k = n.math("MULTIPLY", k, a.outputs["Alpha"], True); T = n("ShaderNodeBsdfTransparent").outputs[0]
    if add: sh = n("ShaderNodeAddShader", i0=T, i1=n("ShaderNodeEmission", Color=a.outputs["Color"], Strength=n.math("MULTIPLY", k, strength)).outputs[0]).outputs[0]
    else: sh = n("ShaderNodeMixShader", i0=k, i1=T, i2=n("ShaderNodeEmission", Color=a.outputs["Color"], Strength=strength).outputs[0]).outputs[0]
    n("ShaderNodeOutputMaterial", Surface=sh); return m
def flame_mat(name="flame_lick", strength=1.):
    """One lick: a tongue along the card (UV y = root to tip), torn by noise that climbs with age. Alpha of the particle = heat, 1 at birth, 0 when it is burnt out. Covers, so it stays yellow and orange over blue water."""
    m, n = kit._start(name); m.surface_render_method = "BLENDED"; uv = n("ShaderNodeTexCoord").outputs["UV"]; x = n("ShaderNodeSeparateXYZ", i0=uv); a = n("ShaderNodeAttribute", props=dict(attribute_name="col")); r = n("ShaderNodeAttribute", props=dict(attribute_name="rnd")).outputs["Fac"]; heat = a.outputs["Alpha"]
    p = n("ShaderNodeCombineXYZ", i0=n.math("ADD", x.outputs[0], n.math("MULTIPLY", r, 37.)), i1=n.math("ADD", n.math("MULTIPLY", x.outputs[1], .75), n.math("MULTIPLY", heat, 1.1)), i2=n.math("MULTIPLY", heat, .8)).outputs[0]; z = n("ShaderNodeTexNoise", Vector=p, Scale=3.4, Detail=3.5, Roughness=.62, Distortion=.6).outputs[0]; zz = n.math("SUBTRACT", z, .5)
    dx = n.math("ABSOLUTE", n.math("ADD", n.math("SUBTRACT", x.outputs[0], .5), n.math("MULTIPLY", zz, n.math("MULTIPLY", x.outputs[1], .75)))); y = x.outputs[1]
    prof = n.math("MULTIPLY", n("ShaderNodeMapRange", i0=y, i1=0., i2=.20, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0], n.math("POWER", n.math("SUBTRACT", 1., y, True), .75)); w = n.math("MULTIPLY", prof, .56)
    d = n.math("SUBTRACT", 1., n.math("DIVIDE", dx, n.math("MAXIMUM", w, .001))); t = n.math("ADD", n.math("SUBTRACT", d, n.math("MULTIPLY", n.math("SUBTRACT", 1., heat), 1.05)), n.math("MULTIPLY", zz, 1.5))
    al = n("ShaderNodeMapRange", props=dict(interpolation_type="SMOOTHSTEP"), i0=t, i1=.0, i2=.34).outputs[0]; k = n("ShaderNodeValToRGB", i0=n.math("ADD", n.math("MULTIPLY", t, .62), n.math("MULTIPLY", heat, .30))); e = k.color_ramp.elements
    while len(e) < 5: e.new(.5)
    for q, (pos, c) in zip(e, ((0., (.22, .040, .001)), (.12, (.95, .27, .006)), (.30, (1.7, .72, .02)), (.52, (2.4, 1.45, .12)), (.80, (3.2, 2.6, .75)))): q.position = pos; q.color = (*c, 1)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=n.math("MULTIPLY", al, .88), i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeEmission", Color=k.outputs[0], Strength=strength).outputs[0]).outputs[0]); return m
def glow_attr(name, strength):
    m, n = kit._start(name); a = n("ShaderNodeAttribute", props=dict(attribute_name="col")); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=a.outputs["Color"], Strength=strength).outputs[0]); return m


def _pal(*stops):
    """colour over age: stops (age, (r, g, b))"""
    x = [p for p, _ in stops]; C = np.array([c for _, c in stops], float); return lambda q: np.stack([np.interp(q, x, C[:, i]) for i in range(3)], 1)
def _crv(*stops): return lambda q: np.interp(q, [p for p, _ in stops], [v for _, v in stops])


# ================================================================== 1. HARBOR
LAGOON = V((0., 48., 0.)); LR = 15.; CIRC = 7.6                 # lagoon centre, water radius, radius of the endless circle
START_X, FINISH_X = -70., 130.
PAINT = dict(red=((.72, .035, .02), (.95, .82, .58)), yellow=((.90, .46, .02), (.93, .90, .82)), teal=((.01, .30, .30), (.95, .80, .55)), white=((.86, .82, .72), (.70, .10, .03)), orange=((.88, .19, .015), (.10, .10, .11)), green=((.10, .30, .05), (.95, .85, .60)))


def toy_water(name="toy_water"):
    m, n = kit._start(name); g = n("ShaderNodeNewGeometry").outputs["Position"]; t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30"; T = t.outputs[0]
    def wave(sc, sp, ev, rot, det):
        p = n("ShaderNodeMapping", Vector=g, Rotation=(0, 0, rot), Scale=(sc, sc * .55, 0)); q = n("ShaderNodeVectorMath", props=dict(operation="ADD"), i0=p.outputs[0], i1=n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", T, sp)).outputs[0]).outputs[0]
        return n("ShaderNodeTexNoise", props=dict(noise_dimensions="4D"), Vector=q, W=n.math("MULTIPLY", T, ev), Scale=1., Detail=det, Roughness=.5).outputs[0]
    dist = n("ShaderNodeCameraData").outputs["View Distance"]; a, b = wave(.42, .25, .25, .5, 2.), wave(2.3, .7, .6, -.3, 2.)
    h = n.math("ADD", n.math("MULTIPLY", a, .55), n.math("MULTIPLY", b, .085)); fade = n("ShaderNodeMapRange", i0=dist, i1=10., i2=260., i3=.55, i4=.10).outputs[0]
    lag = n("ShaderNodeVectorMath", props=dict(operation="DISTANCE"), i0=n("ShaderNodeVectorMath", props=dict(operation="MULTIPLY"), i0=g, i1=(1, 1, 0)).outputs[0], i1=tuple(LAGOON)).outputs["Value"]
    lag = n.math("ADD", lag, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 6.))
    col = n.mix(n("ShaderNodeMapRange", props=dict(interpolation_type="SMOOTHSTEP"), i0=lag, i1=LR + 6., i2=LR - 9.).outputs[0], (.002, .035, .042, 1), (.006, .20, .175, 1))
    col = n.mix(n("ShaderNodeMapRange", props=dict(interpolation_type="SMOOTHSTEP"), i0=n.math("ABSOLUTE", n.math("SUBTRACT", lag, LR + .6)), i1=3.2, i2=0.).outputs[0], col, (.10, .36, .27, 1))
    p = n("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=n("ShaderNodeMapRange", i0=dist, i1=10., i2=400., i3=.05, i4=.24).outputs[0], IOR=1.333, Normal=n("ShaderNodeBump", Strength=fade, Distance=1., Height=h).outputs[0]); return _out(m, n, p.outputs[0])


class Path:
    """Smooth course through points, measured in metres. After the last point it goes straight on, or round `circle` = (centre, radius) for ever (anticlockwise)."""
    def __init__(s, pts, circle=None):
        P = [V((p[0], p[1], 0)) for p in pts]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
        if circle: c = V((*circle[0][:2], 0)); d = P[-1] - c; Q[-1] = P[-1] + V((-d.y, d.x, 0)).normalized() * (P[-1] - P[-2]).length * .9
        for a, b, c_, d in zip(Q, Q[1:], Q[2:], Q[3:]):
            for i in range(40): u = i / 40; out.append(.5 * ((2 * b) + (c_ - a) * u + (2 * a - 5 * b + 4 * c_ - d) * u * u + (3 * b - a - 3 * c_ + d) * u ** 3))
        out.append(P[-1]); s.p = np.array([tuple(q)[:2] for q in out]); s.s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s.p, axis=0).T))]); s.L = float(s.s[-1]); s.circle = circle
        if circle: s.a0 = math.atan2(P[-1].y - circle[0][1], P[-1].x - circle[0][0]); s.C = 2 * PI * circle[1]
    def xy(s, d):
        d = np.asarray(d, float); x = np.stack([np.interp(d, s.s, s.p[:, i]) for i in (0, 1)], -1); t0 = s.p[1] - s.p[0]; t0 = t0 / np.hypot(*t0); x = x + np.minimum(d, 0)[..., None] * t0
        over = np.maximum(d - s.L, 0)[..., None]
        if s.circle: a = s.a0 + over / s.circle[1]; k = np.concatenate([np.cos(a), np.sin(a)], -1) * s.circle[1] + np.array(s.circle[0][:2]); return np.where(over > 0, k, x)
        t1 = s.p[-1] - s.p[-2]; return x + over * t1 / np.hypot(*t1)
    def tan(s, d): a = s.xy(np.asarray(d, float) + .15) - s.xy(np.asarray(d, float) - .15); return a / np.linalg.norm(a, axis=-1, keepdims=True)


def race_path(lane=0.): return Path([(START_X - 8, lane), (START_X + 40, lane), (0, lane * .8 + 1.5), (50, lane * .8 - 2), (FINISH_X, lane * .7), (FINISH_X + 60, lane * .7)])
def lagoon_path(lane=4.):
    """Peels off the race and joins the endless circle in the lagoon."""
    a = math.radians(-20); e = LAGOON + V((math.cos(a), math.sin(a), 0)) * CIRC
    return Path([(START_X - 8, lane), (START_X + 40, lane), (-10, lane + 1), (6, 14), (9.5, 30), tuple(e)[:2]], circle=(tuple(LAGOON), CIRC))


def _wake_mat(period=0.):
    m, n = kit._start("wake"); m.surface_render_method = "BLENDED"; uv = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]); inf = n("ShaderNodeSeparateColor", i0=n("ShaderNodeObjectInfo").outputs["Color"])
    raw = n.math("SUBTRACT", inf.outputs[0], uv.outputs[0]); born = n.math("GREATER_THAN", raw, 0.); age = n.math("FLOORED_MODULO", raw, period) if period else raw; v = n.math("ABSOLUTE", uv.outputs[1])
    pos = n("ShaderNodeNewGeometry").outputs["Position"]; z = n("ShaderNodeTexNoise", Vector=pos, Scale=1.7, Detail=5., Roughness=.68).outputs[0]; z2 = n("ShaderNodeTexNoise", Vector=pos, Scale=.55, Detail=2.).outputs[0]
    band = lambda c, w: n("ShaderNodeMapRange", props=dict(interpolation_type="SMOOTHSTEP"), i0=n.math("ABSOLUTE", n.math("SUBTRACT", v, c)), i1=w, i2=0.).outputs[0]
    av = n.math("ADD", v, n.math("MULTIPLY", n.math("SUBTRACT", z2, .5), .8)); v = av
    arm = n.math("MULTIPLY", band(n.math("ADD", .55, n.math("MULTIPLY", age, .135)), n.math("ADD", .42, n.math("MULTIPLY", age, .035))), n.math("EXPONENT", n.math("DIVIDE", age, -13.)))
    core = n.math("MULTIPLY", band(0., n.math("ADD", .75, n.math("MULTIPLY", age, .045))), n.math("EXPONENT", n.math("DIVIDE", age, -11.)))
    k = n.math("ADD", n.math("MULTIPLY", arm, 1.25), n.math("MULTIPLY", core, 1.5)); k = n.math("SUBTRACT", n.math("ADD", k, n.math("MULTIPLY", z, 1.15)), .98); k = n.math("MULTIPLY", n("ShaderNodeMapRange", i0=k, i1=0., i2=.42).outputs[0], born)
    k = n.math("MULTIPLY", k, n("ShaderNodeMapRange", i0=n.math("ABSOLUTE", uv.outputs[1]), i1=5., i2=3.9).outputs[0], True); k = n.math("MULTIPLY", k, .92)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=k, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeBsdfDiffuse", Color=(.86, .88, .84, 1)).outputs[0]).outputs[0]); return m


def _ribbon(c, path, a, b, z, period=0.):
    k = int((b - a) / .4); D = np.linspace(a, b, k + 1); X, T = path.xy(D), path.tan(D); w = [-5, -3.6, -2.2, -1, 0, 1, 2.2, 3.6, 5]; M = kit.Mesh()
    rows = [[(X[i][0] - T[i][1] * q, X[i][1] + T[i][0] * q, z) for q in w] for i in range(k + 1)]; u0 = a if not period else 0.
    grid(M, rows, 0, uv=lambda i, j: (u0 + i * .4 * (b - a) / (k * .4), w[j])); o = M.obj("wake", [_wake_mat(period)], c, merge=False); o.visible_shadow = False; return o


def peg(M, c, m_body, m_head, m_hat, s=1., helmet=True):
    """A plain wooden peg person: r .2, 0.95 m tall."""
    x, y, z = c; L = lambda pr, mt, n=20: M.lathe([(r * s, h * s) for r, h in pr], n, "Z", (x, y, z), mt)
    L([(0, 0), (.18, 0), (.215, .03), (.22, .10), (.20, .30), (.15, .46), (.095, .53), (.085, .56)], m_body); L([(.105, .515), (.13, .54), (.105, .57), (.08, .572)], m_hat); ball(M, (x, y, z + .72 * s), .195 * s, 20, 12, m_head)
    if helmet: superball(M, (x, y, z + .735 * s), (.43 * s, .43 * s, .43 * s), n=24, m=7, mat=m_hat, lo=.10, hi=1.); L([(.205, .782), (.228, .765), (.228, .74), (.170, .735)], m_hat, 24)


def boat_mesh(c, colour="red", burnt=False):
    key = f"boat_{colour}{'_b' if burnt else ''}"; a, b = PAINT[colour]
    def paint(nm, col, rough=.22, coat=1.):
        if not burnt: return mat(key + nm, col, rough, coat=coat)
        m, n = kit._start(key + nm); p = n("ShaderNodeTexCoord").outputs["Object"]; x = n("ShaderNodeSeparateXYZ", i0=p).outputs[0]; z = n("ShaderNodeTexNoise", Vector=p, Scale=2.6, Detail=5., Roughness=.65).outputs[0]
        k = n("ShaderNodeMapRange", i0=n.math("ADD", x, n.math("MULTIPLY", n.math("SUBTRACT", z, .5), 2.4)), i1=-.35, i2=-1.05).outputs[0]
        s = n("ShaderNodeBsdfPrincipled", Base_Color=n.mix(k, kit._rgba(col), (.012, .010, .009, 1)), Roughness=n("ShaderNodeMapRange", i0=k, i3=rough, i4=.85).outputs[0], Coat_Weight=n.math("SUBTRACT", 1., k)); return _out(m, n, s.outputs[0])
    ms = [paint("main", a), paint("trim", b), mat("boat_dark", (.022, .022, .024), .45), mat("boat_chrome", (.80, .78, .74), .12, metal=1.), mat("boat_screen", (.05, .045, .04), .05, coat=1.), mat("peg_wood", (.78, .50, .27), .45, vary=.08, scale=9.), mat(key + "hat", b if colour != "white" else a, .25, coat=1.), mat("boat_seat", (.42, .13, .05), .55, bump=.15, scale=30.), mat("boat_bottom", (.80, .76, .66), .3, coat=.6)]
    MAIN, TRIM, DARK, CHR, SCR, WOOD, HAT, SEAT, BOT = range(9); M = kit.Mesh(); T0, T1 = .19, .55
    hw = lambda t: .88 * (1 - max(0, (t - .28) / .72) ** 2.7) * (.93 + .07 * min(1, t / .28)) + .03; gz = lambda t: .50 + .24 * t ** 1.7; X = lambda t: -2.1 + 4.2 * t + .10 * t ** 4
    def sec(t, pit):
        w, g = hw(t), gz(t); cw = (w - .03) * (.84 - .34 * t * t) + .02; kz, cz = -.20 + .74 * t ** 3.4, .03 + .55 * t ** 2.2; e = .58 * w; iw = min(.09, .28 * w); bp = min(.035, .12 * w + .008); dz = lambda y: g + .02 + .075 * (1 - (y / w) ** 2)
        h = [(0, kz), (cw * .55, lerp(kz, cz, .5) - .015), (cw, cz), (cw + bp, cz + .035), (lerp(cw + bp * .6, w, .45), lerp(cz, g, .35)), (lerp(cw, w, .85), lerp(cz, g, .72)), (w - .005, g - .09), (w + bp, g - .06), (w + bp, g - .01), (w - bp * .3, g + .02), (w - iw, dz(w - iw)), (e, dz(e))]
        rk = lambda z: .62 * t ** 5 * (z - .45)
        return [(X(t) + rk(z), y, z) for y, z in h + ([(e - .02, dz(e) - .04), (e - .04, .14), (0, .13)] if pit else [(e * .66, dz(e * .66)), (e * .3, dz(e * .3)), (0, dz(0))])]
    st = [(t, False) for t in np.linspace(0, T0, 5)] + [(t, True) for t in np.linspace(T0, T1, 9)] + [(t, False) for t in np.linspace(T1, 1, 17)]
    rows = [sec(t, p) for t, p in st]; full = [r + [(x, -y, z) for x, y, z in reversed(r[1:-1])] for r in rows]; N = len(rows[0])
    def mt(i, j):
        j = j if j < N - 1 else 2 * (N - 1) - 1 - j; pit = st[i][1] and st[i + 1][1]
        if j < 2: return BOT
        if j == 2: return DARK
        if j == 3: return TRIM
        if j < 6: return MAIN
        if j < 9: return TRIM
        if j < 11: return MAIN
        return DARK if pit or st[i][1] != st[i + 1][1] else (MAIN if j == 13 else TRIM if j == 12 else MAIN)
    grid(M, full, mt, loop=True); M.face(list(reversed(full[0])), MAIN); M.face(full[-1], MAIN)
    kz = lambda t: -.20 + .74 * t ** 3.4; rk1 = lambda z: .62 * (z - .45); zt = gz(1) + .065                     # rounded stem: closes the tip from the keel up to the deck
    S = [(X(t) + .62 * t ** 5 * (kz(t) - .45) - .012, 0, kz(t) + .012) for t in np.linspace(.74, 1, 11)] + [(X(1) + rk1(z) - .012, 0, z) for z in np.linspace(kz(1) + .05, zt, 5)]; tube(M, S, lambda u: .012 + .048 * sstep(0, .55, u), 12, TRIM); ball(M, S[-1], .0605, 16, 10, TRIM)
    e0 = lambda t: .58 * hw(t); dk = lambda t, y: gz(t) + .02 + .075 * (1 - (y / hw(t)) ** 2)
    L = [(X(t), e0(t), dk(t, e0(t))) for t in np.linspace(T0, T1, 10)]; tube(M, L + [(x, -y, z) for x, y, z in reversed(L)], .035, 8, SEAT, closed=True)       # padded rim of the cockpit
    A = [math.radians(q) for q in np.linspace(-78, 78, 15)]; w0 = e0(T1) + .10; foot = [V((X(T1) - .30 + .42 * math.cos(q), w0 * math.sin(q) / math.sin(A[-1]), 0)) for q in A]
    base = [p + V((0, 0, gz(T1) + .03)) for p in foot]; top = [V((p.x - .20, p.y * .90, gz(T1) + .13 + .30 * (.35 + .65 * math.cos(q * .85)))) for p, q in zip(foot, A)]
    grid(M, [base, [lerp(p, q, .5) + V((.03, 0, 0)) for p, q in zip(base, top)], top, [p - V((.02, 0, .0)) for p in top], [p - V((.02, 0, 0)) for p in base], base], SCR); tube(M, top, .018, 6, CHR); tube(M, base, .024, 6, CHR)
    rbox(M, (-.98, 0, .40), (.16, .80, .62), .06, 3, SEAT, rot=Matrix.Rotation(-.15, 3, "Y").to_euler()); rbox(M, (-.68, 0, .27), (.55, .80, .32), .06, 3, SEAT); peg(M, (-.66, 0, .40), HAT, WOOD, MAIN if colour != "white" else TRIM, 1.05)
    torus(M, (-.24, 0, .62), .15, .018, 20, 6, DARK, rot=Matrix.Rotation(1.05, 3, "Y").to_euler()); tube(M, [(-.24, 0, .62), (.12, 0, .44)], .02, 6, CHR); rbox(M, (.08, 0, .42), (.14, .98, .34), .05, 2, TRIM)
    superball(M, (-1.62, 0, .70), (.86, .72, .42), .55, .6, 24, 10, DARK); superball(M, (-1.66, 0, .90), (.46, .34, .18), .5, .5, 20, 8, CHR)
    for s in (1, -1):
        for x in (-1.40, -1.60, -1.80): tube(M, [(x, s * .28, .74), (x - .02, s * .42, .80), (x - .10, s * .52, .80), (x - .24, s * .56, .78)], .038, 8, CHR)
        rbox(M, (-1.95, s * .56, .86), (.30, .045, .62), .02, 2, TRIM); ball(M, (1.05, s * .30, dk(.75, .3) + .02), .045, 10, 6, CHR)
    rbox(M, (-2.0, 0, 1.18), (.36, 1.36, .05), .024, 2, MAIN, rot=Matrix.Rotation(-.14, 3, "Y").to_euler()); tube(M, [(1.62, 0, gz(.87) + .05), (1.62, 0, gz(.87) + .17)], .014, 8, CHR); ball(M, (1.62, 0, gz(.87) + .18), .034, 12, 8, CHR)
    return done(M, key, ms, c, 40)


def _collar(c, seed):
    """Foam where the hull meets the water: two low curling sheets that start at the middle of the keel, widen aft and trail off behind the stern. Flat on the water, turns with the boat but does not pitch."""
    m = bpy.data.materials.get("collar")
    if m is None:
        m, n = kit._start("collar"); m.surface_render_method = "BLENDED"; uv = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]); pos = n("ShaderNodeNewGeometry").outputs["Position"]; z = n("ShaderNodeTexNoise", Vector=pos, Scale=3.6, Detail=6., Roughness=.70).outputs[0]; g = n("ShaderNodeSeparateColor", i0=n("ShaderNodeObjectInfo").outputs["Color"]).outputs[0]
        v, u = uv.outputs[1], uv.outputs[0]; k = n.math("SUBTRACT", n.math("ADD", n.math("SUBTRACT", 1.05, n.math("MULTIPLY", v, 1.15)), n.math("MULTIPLY", n.math("SUBTRACT", z, .5), 2.6)), n("ShaderNodeMapRange", i0=u, i1=.62, i2=1.).outputs[0])
        k = n.math("MULTIPLY", n("ShaderNodeMapRange", i0=k, i1=.12, i2=.52).outputs[0], n.math("MULTIPLY", g, n("ShaderNodeMapRange", i0=u, i1=.02, i2=.14, i3=0., i4=.95).outputs[0])); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=k, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeBsdfDiffuse", Color=(.88, .90, .86, 1)).outputs[0]).outputs[0])
    M = kit.Mesh(); hw = lambda x: .80 * (1 - max(0., min(1., (x + .9) / 1.75)) ** 2.4)
    for sd in (1, -1):
        rows = []
        for i in range(29):
            u = i / 28; x = .85 - 4.6 * u; a = max(0., hw(x) - .20) if x > -2.1 else .62 + .10 * (-2.1 - x); w = .02 + .80 * min(1., u * 1.7) ** .9; h = .13 * min(1., u * 6) * math.sin(PI * min(1., u * 1.25)) ** .7
            rows.append([(x - .10 * v, sd * (a + w * v), .055 + h * math.sin(PI * min(1., v * 1.15)) * (1 - .35 * v)) for v in np.linspace(0, 1, 8)])
        grid(M, rows, 0, uv=lambda i, j: (i / 28, j / 7))
    o = M.obj("collar", [m], c, merge=False); o.data.shade_smooth(); o.visible_shadow = False; return o


class Boat:
    _n = 0
    def __init__(s, c, colour="red", burnt=False):
        s.c, s.colour = c, colour; s.ob = boat_mesh(c, colour, burnt); Boat._n += 1; s.seed = Boat._n
    def run(s, path, f0=1, speed=11., start=0., tau=0., spray=1., wake=True, length=None):
        """At frame f0 the boat is `start` metres along the path. tau > 0: starts from rest and gathers speed over about tau seconds."""
        s.path, s.f0, s.speed, s.start, s.tau = path, f0, speed, start, tau; s.wakes = []
        s.collar = _collar(s.c, s.seed) if wake else None; s.kn = []
        if wake:
            e = path.L + (0 if path.circle else 40); s.wakes.append(_ribbon(s.c, path, min(max(-10, start - 40), e - 20), e, .020 + .002 * s.seed))
            if path.circle: s.wakes.append(_ribbon(s.c, path, path.L, path.L + path.C, .036 + .002 * s.seed, path.C))
        on_frame(s.update)
        if spray:
            m = bpy.data.materials.get("drops") or sprite_mat("drops", .95, noise=.25, soft=.10); mist = bpy.data.materials.get("mist") or sprite_mat("mist", .9, noise=.9)
            white = lambda q: np.tile((.97, .93, .86), (len(q), 1)); kw = dict(size=_crv((0, .009), (.5, .012), (1, .004)), color=white, alpha=_crv((0, 0), (.06, .62), (.55, .48), (1, 0)), grav=9.8, shape="streak", stretch=.022, vary=.8, mat=m, floor=.02, start=-3000)
            for side in (1, -1): Particles(s.c, "spray", int(620 * spray), s.emitter((-.35, side * .66, .06), side * 2.3, .50), .56, spread=(1.6, 1.1, 1.0), jitter=(.75, .16, .04), vel=(0, 0, 1.75), seed=s.seed * 7 + side, **kw)
            Particles(s.c, "tail", int(900 * spray), s.emitter((-2.25, 0, .05), 0., .30), .66, spread=(.9, 1.1, 1.3), jitter=(.2, .5, .05), vel=(0, 0, 2.5), seed=s.seed * 7 + 3, **kw)
            mk = dict(color=lambda q: np.tile((.96, .89, .80), (len(q), 1)), mat=mist, grav=2.)
            Particles(s.c, "mist", int(80 * spray), s.emitter((-2.2, 0, .15), 0., .35), .85, -3000, _crv((0, .14), (1, .72)), alpha=_crv((0, .0), (.12, .30), (1, 0)), vel=(0, 0, 1.2), spread=(.5, .8, .5), jitter=(.2, .45, .1), seed=s.seed * 7 + 4, **mk)
            for side in (1, -1): Particles(s.c, "mist2", int(46 * spray), s.emitter((-.5, side * .74, .08), side * 1.5, .45), .55, -3000, _crv((0, .07), (1, .34)), alpha=_crv((0, .0), (.15, .30), (1, 0)), vel=(0, 0, .8), spread=(.5, .4, .4), jitter=(.7, .1, .05), seed=s.seed * 7 + 5 + side, **mk)
        return s
    def knock(s, f, push=(0., 0.), spin=0., roll=0., back=0., slow=None):
        """A blow at frame f: pushed aside by `push` metres, turned by `spin` rad, rocked by `roll` rad. back > 0: swings back to its course over that many frames. slow = seconds in which the engine dies."""
        s.kn.append((f, push, spin, roll, back)); s.slow = None if slow is None else (f / FPS, slow); return s
    def off(s, f):
        o = np.zeros(4)
        for f0, p, w, r, back in s.kn:
            u = (f - f0) / FPS
            if u > 0: e = 1 - math.exp(-3.2 * u); b = 1 - sstep(8, 8 + back, f - f0) if back else 1.; o += np.array([p[0] * e * b, p[1] * e * b, w * (1 - math.exp(-2.4 * u)) * b, r * math.exp(-1.7 * u) * math.sin(7.5 * u)])
        return o
    def dist(s, t):
        """metres along the path at time t (seconds)"""
        t = np.asarray(t, float)
        if getattr(s, "slow", None): a, b = s.slow; q = np.maximum(t - a, 0); t = np.minimum(t, a) + b * (1 - np.exp(-q / b))
        t = t - s.f0 / FPS
        if s.tau: q = np.maximum(t, 0); return s.start + s.speed * (q - s.tau * (1 - np.exp(-q / s.tau)))
        return s.start + s.speed * t
    def frame_at(s, metres): return s.f0 + (metres - s.start) / s.speed * FPS              # only for tau = 0
    def emitter(s, local, side=0., carry=.4):
        """Birth place fixed to the boat; born with a share `carry` of its speed and `side` m/s sideways."""
        def e(t):
            d = s.dist(t); x, k = s.path.xy(d), s.path.tan(d); v = (s.dist(t + .02) - s.dist(t - .02)) / .04; nrm = np.stack([-k[:, 1], k[:, 0]], 1)
            p = x + k * local[0] + nrm * local[1]; vel = k * (v * carry)[:, None] + nrm * side * np.clip(v / 8, 0, 1)[:, None]; z = np.where(v < 1., -60., local[2])
            return np.column_stack([p, z]), np.column_stack([vel, np.zeros(len(t))])
        return e
    def at(s, f): d = float(s.dist(f / FPS)); x = s.path.xy(d); return V((x[0], x[1], .3))
    def update(s, f):
        t = f / FPS; d = float(s.dist(t)); x, k = s.path.xy(d), s.path.tan(d); k2 = s.path.tan(d + 1.2); k1 = s.path.tan(d - 1.2); turn = math.asin(max(-1, min(1, k1[0] * k2[1] - k1[1] * k2[0]))) / 2.4
        v = float(s.dist(t + .02) - s.dist(t - .02)) / .04; g = min(1, v / 10); q = s.seed * 1.9
        roll = -max(-.24, min(.24, turn * 1.25)) * g + .022 * math.sin(t * 5.1 + q); nose = .006 + .064 * g + .011 * math.sin(t * 7.3 + q); z = -.080 - .045 * g + .016 * math.sin(t * 6.1 + q * 2) - .22 * abs(roll); yaw = math.atan2(k[1], k[0]) + turn * .9      # z = sinking of the stern; the hull turns up round the stern, so only the front half of the keel leaves the water
        dx, dy, dw, dr = s.off(f); x = x + np.array([dx, dy]); yaw += dw; roll += dr; base = Matrix.Translation((x[0], x[1], 0)) @ Matrix.Rotation(yaw, 4, "Z"); s.pose = base
        s.ob.matrix_world = base @ Matrix.Translation((-2.1, 0, z)) @ Matrix.Rotation(-nose, 4, "Y") @ Matrix.Translation((2.1, 0, 0)) @ Matrix.Rotation(roll, 4, "X")
        if s.collar: s.collar.matrix_world = base; s.collar.color = (g, 1, 1, 1)
        for i, w in enumerate(s.wakes): w.color = (max(0, d - 1.1 - (s.path.L if i else 0)), 1, 1, 1)
        if getattr(s, "lamp", None): s.lamp.location = base @ V((-1.7, 0, 1.75)); s.lamp.data.energy = s.power * (.88 + .08 * math.sin(f * .61) + .05 * math.sin(f * 1.37)) * sstep(s.fire0, s.fire0 + 30, f)
    def burn(s, f0=-3000, size=1., power=420.):
        """Soft flame on the engine from frame f0 on."""
        c, z = s.c, size; s.fire0 = f0; s.power = power; E = s.emitter((-1.55, 0, .85), 0., .80)
        fm = bpy.data.materials.get("flame_lick") or flame_mat(); heat = _crv((0, .80), (.12, 1.), (.55, .55), (1, .0))
        Particles(c, "smoke", 130, s.emitter((-1.7, 0, 1.35), 0., .34), 2.6, f0, _crv((0, .20 * z), (1, 1.55 * z)), _pal((0, (.030, .022, .017)), (.4, (.050, .043, .038)), (1, (.13, .11, .095))), _crv((0, 0), (.08, .55), (.5, .36), (1, 0)), vel=(.30, .22, 1.9), spread=(.40, .40, .45), jitter=(.25, .25, .15), mat=sprite_mat("smoke", 1., noise=1.15), seed=13)
        Particles(c, "flame", 56, s.emitter((-1.60, 0, .95), 0., .84), .62, f0, _crv((0, .30 * z), (.35, .50 * z), (1, .30 * z)), None, heat, vel=(0, 0, 2.7), spread=(.45, .45, .7), jitter=(.38, .26, .10), shape="streak", rel=1.12, stretch=.42 * z, mat=fm, seed=12)
        Particles(c, "flame_low", 46, s.emitter((-1.55, 0, .82), 0., .93), .40, f0, _crv((0, .26 * z), (.4, .36 * z), (1, .22 * z)), None, heat, vel=(0, 0, 1.7), spread=(.4, .4, .5), jitter=(.42, .30, .06), shape="streak", rel=1.05, stretch=.40 * z, mat=fm, seed=11)
        Particles(c, "sparks", 120, s.emitter((-1.6, 0, 1.2), 0., .72), 1.15, f0, _crv((0, .011), (.7, .008), (1, 0)), _pal((0, (1., .62, .16)), (.5, (1., .34, .05)), (1, (.8, .12, .01))), _crv((0, 1.), (.7, .9), (1, 0)), vel=(0, 0, 3.4), spread=(1.6, 1.6, 1.7), jitter=(.3, .25, .1), grav=2.2, drag=.6, shape="streak", stretch=.030, rel=.9, vary=.6, mat=sprite_mat("sparks", 9., noise=.0), seed=14, floor=.02)
        l = bpy.data.lights.new("fire", "POINT"); l.color = (1., .40, .10); l.shadow_soft_size = .5; l.use_shadow = False; l.use_custom_distance = True; l.cutoff_distance = 24.; l.energy = power; s.lamp = bpy.data.objects.new("fire", l); c.objects.link(s.lamp); return s


def crash(c, p, f):
    """Hull against hull at p on frame f: a wall of water, splinters in both colours, sparks."""
    p = np.array(p, float); e = lambda t: (np.tile(p, (len(t), 1)), np.zeros((len(t), 3))); G = bpy.data.materials.get; q = dict(once=True); wh = lambda q_: np.tile((.97, .93, .86), (len(q_), 1))
    Particles(c, "crash_water", 1100, e, 1.2, f, _crv((0, .016), (.5, .020), (1, .006)), wh, _crv((0, .7), (.6, .55), (1, 0)), vel=(0, 0, 4.2), spread=(3.6, 3.6, 3.4), jitter=(.8, .8, .2), grav=9.8, shape="streak", vary=.9, stretch=.028, mat=G("drops") or sprite_mat("drops", .95, noise=.25, soft=.10), floor=.02, seed=71, **q)
    Particles(c, "crash_mist", 60, e, 1.3, f, _crv((0, .20), (.4, .75), (1, 1.2)), wh, _crv((0, 0), (.06, .50), (.4, .28), (1, 0)), vel=(0, 0, 1.6), spread=(2., 2., 1.2), jitter=(.7, .7, .2), drag=1.6, mat=G("mist") or sprite_mat("mist", .9, noise=.9), seed=72, **q)
    for i, k in enumerate(("red", "teal", "white")): Particles(c, "splinters", 26, e, 1.5, f, _crv((0, .085), (.9, .080), (1, 0)), vel=(0, 0, 4.6), spread=(3.6, 3.6, 2.6), jitter=(.4, .4, .2), grav=9.8, shape="shard", vary=.7, spin=16., mat=mat("bit_" + k, PAINT[k][0], .3, coat=.6), floor=.0, seed=73 + i, **q)
    Particles(c, "crash_sparks", 150, e, .7, f, _crv((0, .012), (1, .004)), _pal((0, (1., .66, .20)), (1, (1., .25, .02))), _crv((0, 1.), (.6, .8), (1, 0)), vel=(0, 0, 3.), spread=(6., 6., 4.), jitter=(.4, .4, .15), grav=6., drag=1., shape="streak", stretch=.035, vary=.6, mat=G("sparks") or sprite_mat("sparks", 9., noise=.0), floor=.02, seed=77, **q)


def _lantern(name, edge, core):
    m, n = kit._start(name); k = n("ShaderNodeLayerWeight", Blend=.5).outputs["Facing"]; b = n("ShaderNodeBsdfPrincipled", Base_Color=kit._rgba(edge), Roughness=.12, Coat_Weight=1., Emission_Color=n.mix(n.math("POWER", k, .7), kit._rgba(core), kit._rgba(edge)), Emission_Strength=n("ShaderNodeMapRange", i0=k, i1=0., i2=.9, i3=1.7, i4=.9).outputs[0]); return _out(m, n, b.outputs[0])


class Target:
    """Glowing green buoy, 1.5 m tall. Bursts at the hit frames, pops up again `back` frames later."""
    _k = 0
    def __init__(s, c, xy, back=48):
        s.c, s.xy, s.back, s.h = c, xy, back, []; Target._k += 1; s.k = Target._k; src = bpy.data.meshes.get("target")
        if src is None:
            M = kit.Mesh(); M.lathe([(0, -.22), (.40, -.22), (.55, -.10), (.58, .04), (.50, .15), (.30, .20), (.12, .24), (.10, .42), (0, .42)], 32, "Z", (0, 0, 0), 1); ball(M, (0, 0, .92), .52, 32, 18, 0)
            for a in (0, 1): torus(M, (0, 0, .92), .535, .035, 40, 8, 1, rot=Matrix.Rotation(PI / 2 * a, 3, "X").to_euler())
            torus(M, (0, 0, .06), .585, .035, 40, 6, 2); s.ob = done(M, "target", [_lantern("green", (.0, .42, .04), (.06, 1., .13)), mat("target_white", (.90, .88, .80), .3, coat=1.), fx.glow("green_dim", (.02, .8, .12), 1.3)], c); s.ob.data.name = "target"
        else: s.ob = bpy.data.objects.new("target", src); c.objects.link(s.ob)
        on_frame(s.update)
    def hits(s, frames):
        s.h += list(frames); p = np.array([*s.xy, .9]); G = bpy.data.materials.get
        g = G("green_bits") or mat("green_bits", (.03, .62, .10), .12, coat=1., emit=.55); st = G("green_streak") or sprite_mat("green_streak", 5., noise=0.); fl = G("green_puff") or sprite_mat("green_puff", 1.6, noise=.8); gr = _pal((0, (.30, 1., .30)), (1, (.02, .55, .10)))
        for i, f in enumerate(frames):
            e = lambda t: (np.tile(p, (len(t), 1)), np.zeros((len(t), 3))); q = dict(once=True, floor=.0)
            Particles(s.c, "burst", 70, e, 1.0, f, _crv((0, .085), (.7, .070), (1, 0)), vel=(0, 0, 3.4), spread=(4.4, 4.4, 3.2), jitter=(.40, .40, .40), grav=9.8, shape="shard", vary=.7, mat=g, seed=s.k * 31 + i, **q)
            Particles(s.c, "burst_streak", 110, e, .50, f, _crv((0, .012), (1, .004)), gr, _crv((0, 1.), (.5, .8), (1, 0)), vel=(0, 0, 2.6), spread=(7., 7., 5.), jitter=(.35, .35, .35), grav=7., drag=1.6, shape="streak", stretch=.035, vary=.5, mat=st, seed=s.k * 37 + i, **q)
            Particles(s.c, "burst_puff", 16, e, .38, f, _crv((0, .22), (1, .85)), gr, _crv((0, .55), (.3, .28), (1, 0)), spread=(1.6, 1.6, 1.2), jitter=(.25, .25, .25), mat=fl, seed=s.k * 41 + i, **q)
        return s
    def scale(s, f):
        r = getattr(s, "rise", None); k = 1. if r is None or f >= r + 22 else 0. if f < r else 1 + 2.7 * ((f - r) / 22 - 1) ** 3 + 1.7 * ((f - r) / 22 - 1) ** 2
        for h in s.h:
            if h <= f < h + s.back: k = min(k, max(0., 1 - (f - h) / 2))
            elif h + s.back <= f < h + s.back + 22: u = (f - h - s.back) / 22; k = min(k, 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2)
        return k
    def update(s, f):
        k = s.scale(f); t = f / FPS; o = s.ob; o.hide_render = k < .02; o.scale = (max(.001, k),) * 3; o.location = (*s.xy, .05 + .05 * math.sin(t * 2.3 + s.k) - .5 * (1 - min(1, k))); o.rotation_euler = (.07 * math.sin(t * 1.9 + s.k * 2), .07 * math.sin(t * 1.6 + s.k), t * .5 + s.k)


def _noise2(x, y, s): return (math.sin(x * 1.3 + s * 3.1) * math.cos(y * 1.1 - s * 1.7) + .5 * math.sin(x * 2.9 - y * 2.1 + s * 5.3) + .25 * math.sin(x * 5.1 + y * 4.7 + s)) / 1.75


def _land_mat():
    m, n = kit._start("land"); g = n("ShaderNodeNewGeometry").outputs["Position"]; z = n("ShaderNodeSeparateXYZ", i0=g).outputs[2]; a = n("ShaderNodeTexNoise", Vector=g, Scale=.45, Detail=4.).outputs[0]; b = n("ShaderNodeTexNoise", Vector=g, Scale=5., Detail=3.).outputs[0]
    zz = n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .9)); sand = n.mix(b, (.72, .50, .27, 1), (.86, .64, .38, 1)); grass = n.mix(n.ramp(a, .35, .65), (.13, .27, .035, 1), (.27, .38, .06, 1)); col = n.mix(n("ShaderNodeMapRange", i0=zz, i1=.62, i2=.80).outputs[0], sand, grass)
    col = n.mix(n("ShaderNodeMapRange", i0=z, i1=.10, i2=.0).outputs[0], col, (.30, .20, .10, 1)); p = n("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=.9, Normal=n("ShaderNodeBump", Strength=.35, Distance=.08, Height=b).outputs[0]); return _out(m, n, p.outputs[0])


def reef_z(r, a, gap=-62., gapw=26.):
    """Height of the ring island at radius r and angle a (degrees) from the lagoon centre."""
    d = abs((a - gap + 180) % 360 - 180); k = sstep(gapw * .55, gapw * 1.5, d); w = 9. + 3.5 * math.sin(math.radians(a * 2 + 40)) + 1.5 * math.sin(math.radians(a * 5)); u = (r - LR + .9 * math.sin(math.radians(a * 7))) / w
    return -1.1 + (1.1 + 2.3 + .7 * math.sin(math.radians(a * 3 + 70))) * k * max(0, math.sin(PI * max(0, min(1, u)))) ** .75


def _tree(kind, c):
    M = kit.Mesh(); R = random.Random(kind)
    if kind < 2:
        h = 2.0 + kind * .5; tube(M, [(0, 0, -.4), (.05, .03, h * .5), (.0, .05, h)], lambda u: .17 - .07 * u, 8, 0)
        for x, y, z, r in ((0, 0, h + .7, 1.15), (.75, .2, h + .35, .8), (-.6, .5, h + .45, .85), (.1, -.75, h + .3, .8), (.1, .1, h + 1.45, .75)): superball(M, (x, y, z), (2 * r, 2 * r, 1.65 * r), n=26, m=16, mat=1 + kind)
    else:
        tube(M, [(0, 0, -.4), (0, 0, 1.)], .16, 8, 0)
        for i in range(4): r = 1.25 - .27 * i; z = .7 + i * .85; M.lathe([(0, z + .12), (r * .92, z), (r, z + .08), (r * .45, z + .85), (.0, z + 1.35)], 18, "Z", (0, 0, 0), 3)
    return done(M, f"tree{kind}", [mat("trunk", (.25, .12, .05), .8), mat("leaf_a", (.07, .28, .045), .75, vary=.25, scale=2.), mat("leaf_b", (.20, .35, .035), .75, vary=.25, scale=2.), mat("leaf_c", (.045, .20, .07), .75, vary=.25, scale=2.)], c, 50)


def _houses(c, spots):
    """Toy houses in one mesh. spots: (x, y, z, width, depth, height, colour 0..5, facing +1 = looks to +Y)"""
    M = kit.Mesh(); cols = [(.86, .55, .22), (.80, .26, .13), (.88, .80, .62), (.13, .42, .40), (.90, .66, .40), (.55, .62, .38)]
    ms = [mat(f"wall{i}", q, .75, vary=.06, scale=1.) for i, q in enumerate(cols)] + [mat("roof", (.50, .11, .045), .7, vary=.2, scale=4.), mat("house_trim", (.92, .87, .75), .6), fx.glow("window_warm", (1., .62, .25), 2.2), mat("door", (.10, .20, .18), .5)]
    for x, y, z, w, d, h, k, f in spots:
        rbox(M, (x, y, z + h / 2 - .5), (w, d, h + 1.), .06, 1, k); o = .28; zr = z + h; rh = w * .42
        for s in (1, -1): M.face([(x + s * (w / 2 + o), y - d / 2 - o, zr - .12), (x + s * (w / 2 + o), y + d / 2 + o, zr - .12), (x, y + d / 2 + o, zr + rh), (x, y - d / 2 - o, zr + rh)][::s], 6); M.face([(x + s * (w / 2 + o), y - d / 2 - o, zr - .30), (x + s * (w / 2 + o), y + d / 2 + o, zr - .30), (x, y + d / 2 + o, zr + rh - .2), (x, y - d / 2 - o, zr + rh - .2)][::-s], 7)
        for s in (1, -1):
            q = y + s * (d / 2 + .0); M.face([(x - w / 2 + .03, q, zr - .1), (x + w / 2 - .03, q, zr - .1), (x, q, zr + rh - .2)], k)
        yf = y + f * d / 2; nx = max(1, int(w / 1.5))
        for fl in range(max(1, int(h / 2.3))):
            for i in range(nx):
                xx = x + (i - (nx - 1) / 2) * (w / nx); zz = z + 1.35 + fl * 2.2
                if fl == 0 and i == nx // 2: rbox(M, (xx, yf, z + .95), (.85, .12, 1.9), .03, 1, 9)
                else: rbox(M, (xx, yf, zz), (.80, .10, 1.10), .03, 1, 7); rbox(M, (xx, yf + f * .04, zz), (.62, .07, .92), .02, 1, 8 if (i * 3 + fl + k) % 3 else 9)
        if k % 2: rbox(M, (x + w * .25, y, zr + rh * .75), (.45, .45, 1.1), .04, 1, 7)
    return done(M, "houses", ms, c, 30)


class Flags:
    """All cloth flags of a set in one mesh; they wave from the pole edge. add(pole point, direction, length, height, mat, kind)"""
    def __init__(s, c, mats): s.c, s.mats, s.items = c, mats, []
    def add(s, p, d, L, h, m, tri=False, hang=False): s.items.append((V(p), V(d).normalized(), L, h, m, tri, hang))
    def build(s):
        M = kit.Mesh(); N = 6; s.k = []
        for i, (p, d, L, h, m, tri, hang) in enumerate(s.items):
            for a in range(N):
                for b in range(2):
                    q = [(a, b), (a + 1, b), (a + 1, b + 1), (a, b + 1)]; M.face([(0, 0, 0)] * 4, m[(a + b) % 2] if isinstance(m, tuple) else m, [(x / N, y / 2) for x, y in q]); s.k += [(i, x / N, y / 2 - .5) for x, y in q]
        s.ob = M.obj("flags", s.mats, s.c, merge=False); s.ob.data.shade_smooth(); on_frame(s.update); return s
    def update(s, f):
        t = f / FPS; out = []
        for i, u, v in s.k:
            p, d, L, h, m, tri, hang = s.items[i]; q = 7 * u - t * 6.5 + i * 1.3; side = V((-d.y, d.x, 0)) if not hang else V((-d.y, d.x, 0)); w = side * (.13 * L * u * math.sin(q))
            if hang: out.append(p + d * (v * h * (1 - u)) + V((0, 0, -L * u)) + w * .6)              # bunting: hangs down from a line that runs along d
            else: out.append(p + d * L * u + V((0, 0, v * h * ((1 - u) if tri else 1) - .10 * L * u * u)) + w)
        s.ob.data.vertices.foreach_set("co", np.array(out, np.float32).ravel()); s.ob.data.update()


def _gate(c, fl, x, half=12., h=8.5, name="gate", first=(.80, .06, .03)):
    """Two striped towers on floats with a chequered banner across the course."""
    ms = [mat(name + "_a", first, .3, coat=1.), mat("gate_white", (.90, .87, .78), .35, coat=1.), mat("gate_black", (.02, .02, .022), .5), mat("gate_gold", (.95, .60, .18), .25, metal=1.)]; M = kit.Mesh()
    for s in (1, -1):
        y = s * half; M.lathe([(0, -.5), (1.5, -.5), (1.75, -.2), (1.75, .35), (1.5, .55), (.6, .6)], 32, "Z", (x, y, 0), 0)
        for i in range(8): z0 = .55 + i * h / 8; r = .52 - .02 * i; M.lathe([(r, z0), (r - .02, z0 + h / 8)], 24, "Z", (x, y, 0), i % 2)
        M.lathe([(.36, .5 + h), (.62, .55 + h), (.62, .72 + h), (.2, .8 + h)], 24, "Z", (x, y, 0), 3); ball(M, (x, y, h + 1.1), .42, 20, 12, 0); tube(M, [(x, y, h + 1.4), (x, y, h + 3.2)], .04, 6, 1); fl.add((x, y, h + 2.85), (-.8, .5, 0), 1.7, .75, 0 if s > 0 else 1)
    n = 36; zt = lambda u: h - .1 - .55 * math.sin(PI * u); rows = [[(x - .02 + .06 * math.sin(i * .7 + j), lerp(-half + .4, half - .4, i / n), zt(i / n) - 1.6 * j / 3) for i in range(n + 1)] for j in range(4)]
    grid(M, rows, lambda j, i: 1 + (i + j) % 2); tube(M, [(x, lerp(-half, half, i / n), zt(i / n) + .02) for i in range(n + 1)], .05, 6, 3); return done(M, name, ms, c, 40)


def harbor(c, town=True, detail=1.):
    """The bright place of the film: golden hour, toy sea. Lagoon round LAGOON, course along +X from START_X to FINISH_X."""
    _ENV.update(haze=((.93, .66, .47), 900.), near=0., low=None)
    sky([(0., (1.0, .56, .27)), (.03, (1., .66, .36)), (.09, (.90, .76, .56)), (.20, (.34, .64, .64)), (.7, (.04, .27, .33))], .85, clouds=.85, cloud_col=(1., .78, .60)); sun(c, 48, 19, 5.8, (1., .77, .52), .8, .03); bpy.context.scene.eevee.shadow_resolution_scale = .6
    M = kit.Mesh(); ax = [-1500, -500, -150, -60, 0, 60, 150, 500, 1500]; grid(M, [[(x + 20, y + 20, 0) for y in ax] for x in ax]); done(M, "water", [toy_water()], c); land = _land_mat()
    M = kit.Mesh(); rad = [LR - 3 + i * .8 for i in range(24)]; P = lambda a, r: (LAGOON.x + r * math.cos(math.radians(a)), LAGOON.y + r * math.sin(math.radians(a)))
    grid(M, [[(*P(a, r), reef_z(r, a) + .10 * _noise2(r, a * .12, 2)) for r in rad] for a in range(0, 363, 3)]); done(M, "reef", [land], c, 60)
    R = random.Random(5); trees = [_tree(k, c) for k in range(3)]; pts = [[], [], []]
    while sum(map(len, pts)) < 64:
        a, r = R.uniform(0, 360), R.uniform(LR + 2.5, LR + 10); z = reef_z(r, a)
        if z > 1.45 and not (128 < a < 168 or a > 336 or a < 2): pts[R.choice((0, 0, 1, 1, 2))].append((*P(a, r), z - .08))
    def island(x, y, rx, ry, h, s, nt):
        M = kit.Mesh(); f = lambda q, a: -1. + (h + 1) * max(0, 1 - q ** 2.2) * (1 + .22 * _noise2(q * 3, a * 2, s)); rows = [[(x + rx * q * math.cos(a), y + ry * q * math.sin(a), f(q, a)) for q in np.linspace(0, 1, 12)] for a in np.linspace(0, 2 * PI, 41)]; grid(M, rows); done(M, "island", [land], c, 60).visible_shadow = nt > 0
        for _ in range(nt):
            q, a = math.sqrt(R.random()) * .8, R.uniform(0, 6.28); z = f(q, a)
            if z > 1.: pts[R.choice((0, 1, 2, 2))].append((x + rx * q * math.cos(a), y + ry * q * math.sin(a), z - .12))
    for q in ((175, 70, 46, 24, 9, 1, 26), (70, 118, 40, 20, 7, 2, 24), (-95, 75, 34, 22, 6, 3, 22), (-150, -30, 40, 26, 9, 4, 18), (235, -20, 60, 34, 14, 6, 26)): island(*q)
    for x, y, rx, ry, h, s in ((420, 160, 160, 60, 46, 7), (560, -90, 200, 80, 64, 8), (120, 480, 260, 80, 52, 9), (-420, 200, 200, 90, 48, 10), (160, -520, 300, 90, 55, 11), (-300, -380, 200, 90, 44, 12)): island(x, y, rx, ry, h, s, 0)
    if town:                                            # quay on the south side with houses, peg people and moored flags
        Q = -40.; M = kit.Mesh(); rbox(M, (55, Q - 14, .15), (190, 30, 2.3), .15, 2, 0); rbox(M, (55, Q + .85, 1.33), (189.4, .5, .22), .05, 1, 1); done(M, "quay", [mat("quay", (.62, .47, .33), .85, vary=.15, scale=.7, bump=.3, dist=.05), mat("quay_edge", (.85, .78, .64), .7)], c)
        sp = []; x = -36.
        while x < 145: w = R.uniform(4.2, 6.8); h = R.choice((3.4, 5.2, 5.6, 7.4)); sp.append((x + w / 2, Q - 9 - R.uniform(0, 2.5), 1.3, w, 6.5, h, R.randrange(6), 1)); x += w + R.choice((.25, .5, 2.6))
        for i in range(20): w = R.uniform(4.5, 6.5); sp.append((-32 + i * 8.9, Q - 20, 1.3, w, 6.5, R.uniform(6.5, 10.5), R.randrange(6), 1))
        _houses(c, sp); M = kit.Mesh()
        for i in range(90): peg(M, (R.uniform(-34, 143), Q - R.uniform(.6, 4.2), 1.3), R.randrange(4), 4, R.randrange(4), R.uniform(1.4, 1.75), helmet=False)
        done(M, "people", [mat(f"peg{i}", q, .45, coat=.4) for i, q in enumerate(((.75, .08, .03), (.90, .52, .05), (.04, .35, .33), (.88, .82, .68)))] + [mat("peg_wood2", (.80, .52, .30), .5)], c)
        for i in range(24): pts[R.choice((0, 1))].append((-30 + i * 7.3 + R.uniform(-1, 1), Q - 5.6, 1.25))
    for k in range(3): fx.instances(c, f"trees{k}", trees[k], pts[k], .75, 1.35)
    M = kit.Mesh(); a = 128.; lx, ly = P(a, LR + 6); lz = reef_z(LR + 6, a) - .3                      # lighthouse on the reef
    M.lathe([(0, 0), (2.4, 0), (2.4, .8), (1.5, .96)], 32, "Z", (lx, ly, lz), 1)
    for i in range(6): r0, r1 = 1.7 - .13 * i, 1.7 - .13 * (i + 1); M.lathe([(r0, .9 + i * 1.7), (r1, .9 + (i + 1) * 1.7)], 32, "Z", (lx, ly, lz), i % 2)
    M.lathe([(.92, 11.1), (1.45, 11.2), (1.45, 11.45), (.55, 11.5)], 32, "Z", (lx, ly, lz), 1); M.lathe([(.68, 11.4), (.68, 12.8)], 24, "Z", (lx, ly, lz), 2); M.lathe([(.5, 12.70), (1.0, 12.75), (1.05, 12.9), (.0, 14.0)], 32, "Z", (lx, ly, lz), 0); ball(M, (lx, ly, lz + 14.05), .18, 12, 8, 3)
    done(M, "lighthouse", [mat("light_red", (.74, .07, .03), .45), mat("light_white", (.92, .88, .78), .5), fx.glow("light_lamp", (1., .68, .30), 5.), mat("light_gold", (.9, .6, .2), .25, metal=1.)], c)
    fl = Flags(c, [mat("flag_red", (.78, .05, .025), .7), mat("flag_cream", (.92, .84, .64), .7), mat("flag_teal", (.02, .38, .36), .7), mat("flag_yellow", (.92, .52, .04), .7)])
    _gate(c, fl, START_X, 13., 7.5, "start", (.02, .38, .36)); _gate(c, fl, FINISH_X, 12., 9.5, "finish", (.80, .06, .03)); M = kit.Mesh(); src = None
    for i in range(16):                                 # lane buoys on both sides of the course
        for s in (1, -1):
            x = START_X + 8 + i * 12.
            if -8 < x < 26 and s > 0: continue          # way in to the lagoon stays open
            M.lathe([(0, -.35), (.42, -.3), (.55, 0), (.42, .3), (.16, .55), (.12, 1.35), (0, 1.4)], 20, "Z", (x, s * 15., 0), i % 2)
    done(M, "buoys", [mat("buoy_a", (.90, .22, .02), .3, coat=1.), mat("buoy_b", (.92, .87, .74), .3, coat=1.)], c)
    if town:
        for i in range(11):                             # bunting between poles along the quay
            x0, x1 = -34 + i * 16, -18 + i * 16; K = 14
            for j in range(K): u = (j + .5) / K; fl.add((lerp(x0, x1, u), -40.6, 6.0 - 1.3 * 4 * u * (1 - u)), (1, 0, 0), .75, .62, j % 4, hang=True)
        M = kit.Mesh()
        for i in range(12): x = -34 + i * 16; tube(M, [(x, -40.6, 1.2), (x, -40.6, 6.3)], .07, 8, 0); ball(M, (x, -40.6, 6.4), .16, 10, 6, 1)
        for i in range(11): tube(M, [(-34 + (i + j / 10) * 16, -40.6, 6.0 - 1.3 * 4 * (j / 10) * (1 - j / 10)) for j in range(11)], .018, 4, 0)
        done(M, "poles", [mat("pole_white", (.9, .86, .76), .5), mat("pole_gold", (.9, .6, .2), .25, metal=1.)], c)
    fl.build(); e = bpy.context.scene.eevee; e.use_shadows = True
    return NS(exp=.15, grade=dict(bloom=.30, threshold=1.7, lift=(.99, 1., 1.), gain=(1.02, 1., .98), saturation=1.24, vignette=.28), land=reef_z)


def circle_targets(c): return [Target(c, tuple(LAGOON + V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * CIRC)[:2]) for a in (10, 130, 250)]
def boat_hits(boat, targets, f1):
    """Frames at which the bow of a circling boat reaches each target; also sets them. Returns {target number: frames}."""
    out = {}
    for i, t in enumerate(targets):
        a = math.atan2(t.xy[1] - LAGOON.y, t.xy[0] - LAGOON.x); s0 = boat.path.L + ((a - boat.path.a0) % (2 * PI)) * CIRC - 1.9; fs = [boat.frame_at(s0 + k * boat.path.C) for k in range(-3, 40)]; out[i] = [round(f) for f in fs if -120 < f < f1 and boat.dist(f / FPS) > boat.path.L - 3]; t.hits(out[i])
    return out


# ================================================================== 2. TEST FLOOR
CLAY = dict(terracotta=(.62, .17, .07), mustard=(.70, .40, .06), sage=(.22, .33, .20), bone=(.78, .72, .60), ink=(.05, .055, .06))
def _clay(k): return bpy.data.materials.get("clay_" + k) or mat("clay_" + k, CLAY[k], .5, vary=.06, scale=6., bump=.05, coat=.15)


def test_floor(c):
    """Pale studio with a measuring grid. Floor z 0, measuring line at x = 3.2, tape with ticks along y = -2.2."""
    _ENV.update(haze=None, near=0., low=None); sky([(0., (.62, .60, .56)), (.5, (.80, .78, .73)), (1., (.92, .90, .86))], .55)
    m, n = kit._start("grid_floor"); g = n("ShaderNodeNewGeometry").outputs["Position"]; s = n("ShaderNodeSeparateXYZ", i0=g); dist = n("ShaderNodeCameraData").outputs["View Distance"]
    def lines(step, w):
        q = [n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FLOORED_MODULO", n.math("ADD", s.outputs[i], step / 2), step), step / 2)) for i in (0, 1)]; return n("ShaderNodeMapRange", i0=n.math("MINIMUM", *q), i1=w, i2=w * .5).outputs[0]
    k = n.math("MULTIPLY", n.math("MAXIMUM", n.math("MULTIPLY", lines(1., .014), .55), n.math("MULTIPLY", lines(.25, .006), n("ShaderNodeMapRange", i0=dist, i1=6., i2=16., i3=.28, i4=0.).outputs[0])), n("ShaderNodeMapRange", i0=s.outputs[2], i1=.3, i2=.01).outputs[0])
    b = n("ShaderNodeBsdfPrincipled", Base_Color=n.mix(k, (.66, .63, .57, 1), (.20, .24, .24, 1)), Roughness=.42); _out(m, n, b.outputs[0]); M = kit.Mesh(); sq = lambda v: math.copysign(abs(v) ** .32, v); ring = [(sq(math.cos(q)), sq(math.sin(q))) for q in np.linspace(0, 2 * PI, 129)[:-1]]; pr = [(0., 0.), (.5, 0.), (1., 0.)]      # studio bowl: flat floor that curves up into the wall on every side
    rows = [[(28 * k_ * x, -10 + 21 * k_ * y, z) for x, y in ring] for k_, z in ((.02, 0), (.5, 0), (1., 0))] + [[((28 + 6 * math.sin(t)) * x, -10 + (21 + 6 * math.sin(t)) * y, 6 - 6 * math.cos(t)) for x, y in ring] for t in np.linspace(.1, PI / 2, 14)] + [[(34 * x, -10 + 27 * y, 24) for x, y in ring]]; grid(M, rows, 0, loop=True); M.face(list(reversed(rows[0])), 0); done(M, "floor", [m], c, 60)
    M = kit.Mesh(); rbox(M, (3.2, 0, .004), (.09, 9., .036), .008, 1, 0); rbox(M, (3.5, -2.2, .004), (13., .10, .030), .008, 1, 1)
    for i in range(27): rbox(M, (-3 + i * .5, -2.2 + (.16 if i % 2 else .21), .003), (.03, .22 if i % 2 else .32, .028), .006, 1, 1)
    done(M, "measure", [mat("tape_red", (.70, .07, .03), .5), mat("tape_ink", (.05, .055, .06), .5)], c)
    area(c, (-6, -7, 10), (1.5, 0, 0), 3000, (2.6, 2.6), (1., .93, .82)); area(c, (4, 4, 11), (3, 15, 5), 900, (10, 3), (1., .95, .88), shadow=False); return NS(exp=.05, grade=dict(bloom=.06, saturation=1.10, vignette=.40, gain=(1.03, 1., .96)))


class Crawler:
    """Creature of blocks. kind: table (4 legs), bug (6 legs), dragger (long body, two strong arms). Feet stand still on the floor while they carry."""
    K = dict(table=dict(body=[(0, 1.0, .62, .30)], legs=[(.42, 1), (.42, -1), (-.42, 1), (-.42, -1)], off=[0, .5, .5, 0], up=.34, lo=.42, z=.46, out=.22, th=.13, col=("terracotta", "bone"), stride=.5),
             bug=dict(body=[(.38, .36, .40, .24), (0, .42, .5, .28), (-.42, .40, .44, .24)], legs=[(.38, 1), (.38, -1), (0, 1), (0, -1), (-.42, 1), (-.42, -1)], off=[0, .5, .5, 0, 0, .5], up=.24, lo=.30, z=.32, out=.20, th=.085, col=("sage", "ink"), stride=.34),
             dragger=dict(body=[(.30, .55, .50, .34), (-.28, .50, .40, .26), (-.80, .46, .32, .20)], legs=[(.36, 1), (.36, -1)], off=[0, .5], up=.46, lo=.52, z=.24, out=.34, th=.14, col=("mustard", "ink"), stride=.55))
    def __init__(s, c, kind, xy, heading=0., scale=1.):
        s.k = k = s.K[kind]; s.xy, s.a, s.sc, s.kind = V((*xy, 0)), heading, scale, kind; s.v = .5; s.f0 = 1; A, B = (_clay(q) for q in k["col"]); s.b, s.l = [], []
        def block(sz, m, nm, eye=False):
            M = kit.Mesh(); rbox(M, (0, 0, 0), sz, .035, 3, 0)
            if eye: [ball(M, (sz[0] / 2 - .005, q * sz[1] * .24, sz[2] * .12), .045, 14, 8, 1) for q in (1, -1)]
            return done(M, nm, [m, _clay("ink" if m != _clay("ink") else "bone")], c)
        for i, (x, L, w, h) in enumerate(k["body"]): s.b.append((x, h, block((L, w, h), A, "body", i == 0)))
        for _ in k["legs"]: t = k["th"]; s.l.append((block((k["up"] + t * .6, t, t), B, "upper"), block((k["lo"] + t * .4, t * .86, t * .86), A, "lower")))
        on_frame(s.update)
    def walk(s, speed=.5, f0=1): s.v, s.f0 = speed, f0; return s
    def update(s, f):
        k, t = s.k, (f - s.f0) / FPS; T = 2 * k["stride"] / max(.05, s.v / s.sc); d = s.v / s.sc * t; W = Matrix.Translation(s.xy) @ Matrix.Rotation(s.a, 4, "Z") @ Matrix.Scale(s.sc, 4); ph = t / T; bob = .025 * math.sin(4 * PI * ph)
        drag = s.kind == "dragger"; roll = (.05 if not drag else .03) * math.sin(2 * PI * ph)
        for i, (x, h, o) in enumerate(s.b):
            z = k["z"] + bob * (1 if i == 0 else .5) if not drag else (h / 2 + .012 + (.10 + .06 * math.sin(4 * PI * ph)) * (i == 0)); yaw = .10 * math.sin(2 * PI * ph - i * .9) if len(s.b) > 1 else .04 * math.sin(2 * PI * ph)
            o.matrix_world = W @ Matrix.Translation((d + x, .05 * i * math.sin(2 * PI * ph - i * .8), z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(roll, 4, "X") @ Matrix.Rotation(-.10 if drag and i == 0 else 0, 4, "Y")
        for (lx, sd), off, (u, l) in zip(k["legs"], k["off"], s.l):
            w = k["body"][min(range(len(k["body"])), key=lambda i: abs(k["body"][i][0] - lx))][2] / 2; p = ph + off; n_ = math.floor(p); q = p - n_; duty = .62; step = lambda m: (m + duty / 2 - off) * T * s.v / s.sc + lx + (.22 if drag else 0)
            e = 0 if q < duty else sstep(0, 1, (q - duty) / (1 - duty)); foot = V((lerp(step(n_), step(n_ + 1), e), sd * (w + k["out"]), k["th"] * .43 + .20 * k["lo"] * math.sin(PI * e) * 1.6))
            hz = k["z"] + bob if not drag else .30; hip = V((d + lx, sd * (w + .01), hz)); a, b = k["up"], k["lo"]; D = foot - hip; r = min(D.length, (a + b) * .995); dr = D.normalized(); c_ = (a * a + r * r - b * b) / (2 * a * r); c_ = max(-1, min(1, c_)); pole = V((0, sd * .35, 1.)); pole = (pole - dr * pole.dot(dr)).normalized()
            knee = hip + dr * a * c_ + pole * a * math.sqrt(1 - c_ * c_)
            for o, p0, p1 in ((u, hip, knee), (l, knee, foot)): X = (p1 - p0).normalized(); Y = V((0, 0, 1)).cross(X).normalized() if abs(X.z) < .98 else V((0, 1, 0)); Z = X.cross(Y); o.matrix_world = W @ (Matrix.Translation((p0 + p1) / 2) @ Matrix((X, Y, Z)).transposed().to_4x4())


def shake(f0, amp=.05, decay=5.):
    """Short knock of the camera at frame f0 . Position only, so the horizon stays quiet."""
    def upd(f): u = (f - f0) / FPS; k = amp * math.exp(-decay * u) if u >= 0 else 0.; bpy.context.scene.camera.delta_location = (k * .45 * math.sin(41 * u + .6), k * .2 * math.sin(33 * u), k * math.sin(52 * u + 1.2))
    on_frame(upd)


class Tower:
    """Tall and stiff: eight blocks on four short legs, 6.3 m. Falls along +X round the front edge of its feet like a rod under gravity."""
    H = 6.3
    def __init__(s, c, xy=(0, 0), seed=4):
        s.xy = V((*xy, 0)); s.c = c; s.parts = []; s.g = (-999, -998); s.f = 1e9; s.impact = 1e9; W = .74; s.W = W; z = .50; hs = [.62, .70, .74, .76, .76, .76, .72, .72]
        def part(sz, m, x, y, zc, i, eye=False):
            M = kit.Mesh(); rbox(M, (0, 0, 0), sz, .04, 3, 0)
            if eye: [ball(M, (sz[0] / 2 - .01, q * .17, .05), .06, 16, 10, 1) for q in (1, -1)]
            s.parts.append((done(M, "tower", [_clay(m), _clay("ink")], c), V((x, y, zc)), i, sz[2]))
        for x in (1, -1):
            for y in (1, -1): part((.20, .20, .52), "ink", x * (W / 2 - .10), y * (W / 2 - .10), .26, 0)
        for i, h in enumerate(hs): w = W * (1 - .035 * i); part((w, w, h - .035), "terracotta" if i % 2 == 0 else "bone", W / 2 - w / 2, 0, z + h / 2, i + 1, i == len(hs) - 1); z += h
        s.H = z; on_frame(s.update)
    def grow(s, f0, f1): s.g = (f0, f1); return s
    def fall(s, f, lean=.03):
        """Leans from frame f, then gravity takes over. Returns the frame of the hit."""
        s.f = f; th, w, dt = lean, .0, 1 / FPS / 20; tab = []; k = 1.5 * 9.81 / s.H; hit = None
        for i in range(20 * 30 * 12):
            if i % 20 == 0: tab.append(th)
            w += k * math.sin(th) * dt; th += w * dt
            if th >= PI / 2:
                th = PI / 2
                if hit is None: hit = i / 20
                w = -w * .24 if abs(w) > .06 else 0.
        s.tab = tab; s.impact = round(f + 24 + hit); y = s.xy; L = s.H; rng = np.random.default_rng(3); N = 520; ox = rng.uniform(.10, 1.10, N) * L; sy = rng.choice((-1., 1.), N); r2 = rng.random((3, N)); r2[0] = r2[0] * 2 - 1; k_ = len(s.parts); q = rng.random((6, k_)); gap = np.cumsum(.02 + .12 * q[0]); s.shift = [(gap[i], (q[1][i] - .5) * .46, (q[2][i] - .5) * .95, .03 + .18 * q[3][i], 5. + 3. * q[4][i], (q[5][i] - .5) * .07) for i in range(k_)]; s.shift[-1] = (gap[-1] + .75, .22, -.95, .26, 5.5, .10)
        e = lambda t: (np.column_stack([y.x + s.W / 2 + ox, y.y + sy * .30, np.full(N, .05)]), np.column_stack([r2[0] * .7 + 1.1 * (ox / L) ** 3, sy * (.6 + 3.6 * r2[1] ** 1.5) * ox / L, .15 + 1.0 * r2[2] ** 2])); tan = lambda q_: np.tile((.70, .645, .56), (len(q_), 1)); dm = sprite_mat("dust", .95, noise=1.0)
        Particles(s.c, "dust", N, e, 2.6, s.impact, _crv((0, .05), (.18, .42), (1, 1.05)), tan, _crv((0, .0), (.03, .46), (.22, .20), (.5, .09), (1, 0)), drag=2.0, vary=.45, mat=dm, once=True, seed=6)
        m_ = 170; a_ = rng.uniform(-1.9, 1.9, m_); v_ = rng.uniform(1.2, 4.4, m_); Particles(s.c, "dust_tip", m_, lambda t: (np.column_stack([y.x + s.W / 2 + L + .1 * np.cos(a_), y.y + .3 * np.sin(a_), np.full(m_, .06)]), np.column_stack([v_ * np.cos(a_), v_ * np.sin(a_), rng3 * 1.3])), 2.3, s.impact, _crv((0, .06), (.2, .40), (1, 1.0)), tan, _crv((0, .0), (.03, .46), (.22, .20), (.5, .09), (1, 0)), drag=2.6, vary=.4, mat=dm, once=True, seed=7); rng3 = rng.random(m_)
        n_ = 90; Particles(s.c, "chips", n_, lambda t: (np.column_stack([y.x + s.W / 2 + ox[:n_], y.y + sy[:n_] * .34, np.full(n_, .05)]), np.column_stack([r2[0][:n_] * 1.5, sy[:n_] * 2.6 * r2[1][:n_], 1.0 + 2.6 * r2[2][:n_]])), .9, s.impact, _crv((0, .030), (1, .024)), grav=9.8, shape="shard", vary=.6, mat=_clay("terracotta"), once=True, seed=8, floor=0.); return s.impact
    def time(s, lean):
        """Frames from the end of the slow lean to the hit."""
        th, w, dt, n = lean, 0., 1 / 600, 0; k = 1.5 * 9.81 / s.H
        while th < PI / 2: w += k * math.sin(th) * dt; th += w * dt; n += 1
        return n / 20
    def angle(s, f):
        if f < s.f: return 0.
        u = f - s.f
        if u < 24: return s.tab[0] * sstep(0, 24, u)
        return s.tab[min(len(s.tab) - 1, int(u - 24))]
    def update(s, f):
        th = s.angle(f); W = Matrix.Translation(s.xy + V((s.W / 2, 0, 0))) @ Matrix.Rotation(th, 4, "Y") @ Matrix.Translation((-s.W / 2, 0, 0)); g = (f - s.g[0]) / max(1, s.g[1] - s.g[0]); q = max(0, f - s.impact) / FPS; flex = .035 * math.exp(-4 * q) * math.sin(26 * q) if f >= s.impact else 0.; top = .50
        for o, p, i, h in s.parts:
            k = sstep(0, 1, g * 3.2 - (i - 1) * .27) if i > 1 else 1.; o.hide_render = k < .02
            if i > 0: zc = top + h * k / 2 + .0175; top += (h + .035) * k
            else: zc = p.z
            bend = abs(flex) * (p.z / s.H) ** 2; J = Matrix.Identity(4)
            if q > 0:                                       # the joints let go: every block hops a little, slides and turns to its own place of rest, one after the other towards the tip
                n_ = s.parts.index((o, p, i, h)); gx, gy, yw, hop, w_, rl = s.shift[n_] if i > 0 else (0, 0, 0, 0, 5., 0); u = max(0., q - .012 * i); e = 1 - math.exp(-5.5 * u); ph = u * w_ / 1.25; up_ = hop * max(0., 4 * ph * (1 - ph)) if ph < 1 else hop * .22 * max(0., 4 * (ph - 1) / .45 * (1 - (ph - 1) / .45)) if ph < 1.45 else 0.; cx = s.xy.x + s.W / 2 + p.z; cv = V((cx, s.xy.y, .37)); J = Matrix.Translation(cv + V((gx * e, gy * e, up_))) @ Matrix.Rotation(yw * e, 4, "Z") @ Matrix.Rotation(rl * math.exp(-4 * u) * math.sin(9 * u), 4, "Y") @ Matrix.Translation(-cv)
            o.matrix_world = J @ W @ Matrix.Translation((p.x - bend, p.y, zc)) @ Matrix.Diagonal((1, 1, max(.01, k), 1))


# ================================================================== 3. MIRACLE
GOLD = (.95, .60, .22)
def _glass(name, tint=(.86, .97, .94)):
    """Real glass: refracts what is on the screen behind it (opaque things only)."""
    m, n = kit._start(name); m.use_raytrace_refraction = True; m.thickness_mode = "SPHERE"
    b = n("ShaderNodeBsdfPrincipled", Base_Color=kit._rgba(tint), Roughness=.0, IOR=1.22, Transmission_Weight=1., Coat_Weight=.6, Coat_Roughness=.02).outputs[0]
    fc = n("ShaderNodeLayerWeight", Blend=.5).outputs["Facing"]; up = n("ShaderNodeMapRange", i0=n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeNewGeometry").outputs["Normal"]).outputs[2], i1=-.8, i2=.9, i3=.18, i4=1.).outputs[0]      # rims carry the light of the shaft: bright at the edge and on top
    rim = n("ShaderNodeEmission", Color=(1., .88, .68, 1), Strength=n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", n.math("POWER", fc, 4.5), 1.9), .035), up)).outputs[0]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=b, i1=rim).outputs[0], Thickness=.16); return m


def _skeleton(kind):
    """Atoms [(position, size class)] and bonds. Free shapes in the manner of ball-and-stick models, no real drug."""
    A, B = [], []; R = random.Random(kind)
    def ring(c, k, rot, link=None):
        b = len(A)
        for i in range(k): a = rot + 2 * PI * i / k; A.append((V((c[0] + .5 * math.cos(a) / (2 * math.sin(PI / k)) , c[1] + .5 * math.sin(a) / (2 * math.sin(PI / k)), c[2] + .07 * (-1) ** i)), 0 if i % 3 else 1)); B.append((b + i, b + (i + 1) % k))
        return b
    def arm(i, d, k):
        p, d = A[i][0], V(d).normalized()
        for j in range(k): d = (d + V((R.uniform(-.6, .6), R.uniform(-.6, .6), R.uniform(-.6, .6)))).normalized(); p = p + d * .5; A.append((p.copy(), (0, 2, 1)[j % 3])); B.append((i, len(A) - 1)); i = len(A) - 1
    if kind == 0: a = ring((0, 0, 0), 6, 0); b = ring((1.02, .1, .05), 5, PI); B.append((a, b)); arm(a + 2, (-.3, 1, .3), 3); arm(a + 3, (-1, 0, -.2), 4); arm(b + 2, (1, -.4, .5), 2); arm(a + 4, (-.3, -1, .4), 2); arm(b + 3, (.8, .8, -.2), 3)
    elif kind == 1:
        for i in range(17): a = i * .62; A.append((V((.52 * math.cos(a), .52 * math.sin(a), -1.5 + i * .19)), i % 2)); B += [(i - 1, i)] if i else []
        for i in range(17): a = i * .62 + PI; A.append((V((.52 * math.cos(a), .52 * math.sin(a), -1.5 + i * .19)), (i + 1) % 2)); B += [(16 + i, 17 + i)] if i else []
        B += [(i, 17 + i) for i in range(0, 17, 2)]
    else: a = ring((0, 0, 0), 5, .3); [arm(a + i, A[a + i][0] + V((0, 0, .3 * (-1) ** i)), 3) for i in range(5)]
    return A, B


def molecules(c, smoke=True, clear=False):
    """Dark room, one warm beam from above on (0, 0, 1.6). h.mols = [(empty, degrees per second)]. clear = smaller hero, the others further back, room for hands."""
    _ENV.update(haze=None, near=0., low=None); dark = (.0045, .0050, .0052)
    sky([(0., dark), (1., (.02, .021, .021))], 1., cam=dark, cards=[(200, 35, 20, 40, 5., (1., .86, .66)), (100, 70, 40, 15, 3., (1., .82, .58))]); glass, gold, gold2 = _glass("mol_glass"), mat("mol_gold", GOLD, .16, metal=1.), mat("mol_gold_soft", (.90, .55, .20), .30, metal=1.); mols = []
    for i, (k, p, sc, w) in enumerate(((0, (.05, 0, 1.62), .46, 16), (1, (2.5, 3.0, 2.2), .60, -20), (2, (-2.7, 2.7, 1.2), .56, 18), (0, (-1.9, 4.6, 3.2), .55, -13), (2, (1.5, 4.4, .6), .5, 12)) if clear else ((0, (0, 0, 1.65), .62, 16), (1, (1.75, 1.0, 1.75), .62, -20), (2, (-1.75, .8, 1.35), .56, 18), (0, (-2.7, 3.0, 2.7), .6, -13), (2, (2.9, 3.2, .9), .6, 12), (1, (.1, 3.8, 2.4), .55, 17))):
        A, B = _skeleton(k); G, S = kit.Mesh(), kit.Mesh(); near = i < 3
        for p_, s_ in A:
            r = (.185, .205, .115)[s_]
            if s_ == 2: ball(S, p_, r, 24, 14, 1)
            else: ball(G, p_, r, 36 if near else 20, 20 if near else 12, 0)
        for a, b in B:                                      # bonds end at the skin of the glass, so the glass stays clear
            p0, p1 = A[a][0], A[b][0]; d = (p1 - p0).normalized(); cut = lambda q: (.185, .205, .05)[q] * .97; tube(S, [p0 + d * cut(A[a][1]), p1 - d * cut(A[b][1])], .030, 10, 0)
        e = empty(c, "mol", p); e.scale = (sc,) * 3; o1 = done(S, "mol_gold", [gold, gold2], c, 60, parent=e); o2 = done(G, "mol_glass", [glass], c, 60, parent=e); o2.visible_shadow = False; mols.append((e, w)); tilt = (.5 - .3 * i, .25 * i, i * 1.1)
        def turn(f, e=e, w=w, p=p, tilt=tilt, i=i): t = f / FPS; e.rotation_euler = (tilt[0] + .10 * math.sin(t * .6 + i), tilt[1] + .08 * math.sin(t * .5 + i * 2), tilt[2] + math.radians(w) * t); e.location = (p[0], p[1], p[2] + .04 * math.sin(t * .8 + i * 1.7))
        on_frame(turn)
    M = kit.Mesh(); grid(M, [[(x, y, 0) for y in (-9, 14)] for x in (-12, 12)]); done(M, "mirror", [mat("mol_floor", (.010, .011, .011), .10, coat=1.)], c)
    m, n = kit._start("backglow"); g = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeNewGeometry").outputs["Position"]); q = n("ShaderNodeVectorMath", props=dict(operation="LENGTH"), i0=n("ShaderNodeCombineXYZ", i0=n.math("DIVIDE", g.outputs[0], 3.6), i1=n.math("DIVIDE", n.math("SUBTRACT", g.outputs[2], 2.3), 2.6)).outputs[0]).outputs["Value"]
    sx = n.math("ADD", g.outputs[0], n.math("MULTIPLY", n.math("SUBTRACT", g.outputs[2], 2.), -.42)); wd = n.math("ADD", .62, n.math("MULTIPLY", n.math("SUBTRACT", 9., g.outputs[2]), .085)); e_ = n("ShaderNodeMapRange", props=dict(interpolation_type="SMOOTHSTEP"), i0=n.math("DIVIDE", n.math("ABSOLUTE", sx), wd), i1=1.15, i2=.55).outputs[0]      # one slanting shaft of light
    e_ = n.math("MULTIPLY", e_, n("ShaderNodeMapRange", i0=g.outputs[2], i1=-.5, i2=6., i3=.30, i4=1.).outputs[0]); k = n.math("ADD", n.math("MULTIPLY", e_, .50), n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("MULTIPLY", q, q), -2.4)), .04))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=n.mix(k, (.0030, .0036, .0040, 1), (.40, .29, .16, 1)), Strength=1.).outputs[0]); M = kit.Mesh(); grid(M, [[(x, 5.6, z) for z in (-1, 9)] for x in (-14, 14)]); done(M, "backglow", [m], c).visible_shadow = False
    area(c, (-2.2, -2.4, 3.6), (0, 0, 1.6), 85, (1.2, 1.2), (1., .84, .62), shadow=False); area(c, (2.8, 2.8, 2.6), (0, 0, 1.5), 45, (.8, 1.8), (.80, .96, .92), shadow=False, spec=0.)
    if smoke: fx.air(c, (-4, -3.0, 0), (4, 5, 5.2), .005, (1., .93, .82), patchy=.5); fx.beam(c, (.5, .6, 6.4), (0, .2, 0), 1000, 24, (1., .80, .52), fog=5.); fx.embers(c, (-2.6, -1.4, .3), (2.6, 3, 3.4), 70, .0065, .05, color=(1., .80, .50), strength=5.)
    return NS(exp=.15, mols=mols, grade=dict(bloom=.28, saturation=1.05, vignette=.5, lift=(1., .999, .997)))


def ward(c, bays=10):
    """Long hospital room x -4..4, y 0..4*bays, height 4.4. Windows on both sides, morning sun from +X. All beds made, all empty."""
    _ENV.update(haze=((.95, .84, .68), 620.), near=6., low=None); sky([(0., (1., .86, .66)), (.3, (.92, .90, .82)), (1., (.62, .78, .86))], .30, cam=(1.5, 1.38, 1.16)); sun(c, 14, 30, 17., (1., .79, .52), .8); L = bays * 4.
    wall, dado, trim, flo, cur = mat("w_wall", (.83, .77, .65), .8, vary=.04, scale=.8), mat("w_dado", (.36, .48, .42), .5, coat=.2), mat("w_trim", (.90, .87, .79), .4), None, None
    m, n = kit._start("w_floor"); g = n("ShaderNodeNewGeometry").outputs["Position"]; q = n("ShaderNodeSeparateXYZ", i0=g); chk = n("ShaderNodeTexChecker", Vector=n("ShaderNodeVectorMath", props=dict(operation="ADD"), i0=g, i1=(0, 0, .25)).outputs[0], Color1=(.62, .52, .38, 1), Color2=(.42, .40, .32, 1), Scale=2.); a = n("ShaderNodeTexNoise", Vector=g, Scale=1.3, Detail=4.).outputs[0]
    _out(m, n, n("ShaderNodeBsdfPrincipled", Base_Color=n.mix(n.math("MULTIPLY", a, .35), chk.outputs[0], (.70, .62, .48, 1)), Roughness=n("ShaderNodeMapRange", i0=a, i1=.3, i2=.7, i3=.13, i4=.24).outputs[0]).outputs[0]); M = kit.Mesh(); M.face([(-4, 0, 0), (4, 0, 0), (4, L, 0), (-4, L, 0)], 0); rbox(M, (0, L / 2, 4.5), (8.9, L + 1.2, .2), .01, 1, 1)
    B = lambda x0, x1, y0, y1, z0, z1, mt: rbox(M, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), y1 - y0, z1 - z0), .012, 1, mt)
    for s in (1, -1):
        for i in range(bays):
            y = 4. * i; wy0, wy1 = y + 1.2, y + 2.8; x0, x1 = s * 4., s * 4.35
            B(x0, x1, y, wy0, -.1, 4.5, 1); B(x0, x1, wy1, y + 4, -.1, 4.5, 1); B(x0, x1, wy0 - .01, wy1 + .01, -.1, 1.15, 1); B(x0, x1, wy0 - .01, wy1 + .01, 3.75, 4.5, 1); B(s * 3.90, s * 4.30, wy0 - .08, wy1 + .08, 1.12, 1.18, 3)
            for yy in (wy0 + .04, (wy0 + wy1) / 2, wy1 - .04): B(s * 4.14, s * 4.20, yy - .03, yy + .03, 1.15, 3.75, 3)
            for zz in (1.2, 2.0, 2.85, 3.70): B(s * 4.145, s * 4.195, wy0, wy1, zz - .03, zz + .03, 3)
            for q0, q1 in ((wy0 - .38, wy0 + .10), (wy1 - .10, wy1 + .38)):               # curtains, drawn back
                k = 16; grid(M, [[(s * (3.88 + .035 * math.sin(j * 2.4)), lerp(q0, q1, j / k) + (.04 * math.sin(z * 2) if z < 3 else 0), z) for j in range(k + 1)] for z in (.9, 1.6, 2.4, 3.2, 3.9)], 4)
            tube(M, [(s * 3.87, wy0 - .5, 3.92), (s * 3.87, wy1 + .5, 3.92)], .016, 6, 5)
        B(s * 3.965, s * 4.05, .02, L - .02, -.05, 1.0, 2); B(s * 3.94, s * 4.02, 0, L, 1.0, 1.06, 3); B(s * 3.94, s * 4.02, 0, L, 0, .14, 3); B(s * 3.90, s * 4.02, 0, L, 4.25, 4.42, 3)
    B(-4.2, 4.2, L, L + .3, -.1, 4.5, 1); B(-.95, .95, L - .06, L + .1, 0, 2.5, 3); B(-.82, -.03, L - .09, L, .05, 2.38, 2); B(.03, .82, L - .09, L, .05, 2.38, 2)
    for i in range(0, bays, 2):
        tube(M, [(0, 4 * i + 2, 4.42), (0, 4 * i + 2, 3.42)], .012, 6, 5); superball(M, (0, 4 * i + 2, 3.25), (.42, .42, .36), n=24, m=14, mat=6); M.lathe([(.06, 3.46), (.10, 3.40), (.10, 3.36)], 16, "Z", (0, 4 * i + 2, 0), 5)
    done(M, "ward", [m, wall, dado, trim, mat("w_curtain", (.92, .88, .78), .9, sheen=.3), mat("w_brass", (.75, .52, .24), .3, metal=1.), mat("w_globe", (.93, .90, .82), .25, coat=.6)], c, 30)
    M = kit.Mesh(); IR, SH, BL, WD, GL, FL, GR = range(7); WX, LN = .92, 2.02          # bed: head at x = 0, foot to +X
    for y in (WX / 2, -WX / 2):
        for x, h in ((0, 1.12), (LN, .84)): tube(M, [(x, y, .02), (x, y, h)], .021, 10, IR); ball(M, (x, y, h + .025), .036, 12, 8, 3 + 4); ball(M, (x, y, .03), .03, 10, 6, WD)
        tube(M, [(0, y, .42), (LN, y, .42)], .02, 8, IR)
    for x, h in ((0, 1.02), (LN, .74)):
        for z in (h, .50): tube(M, [(x, -WX / 2, z), (x, WX / 2, z)], .015, 8, IR)
        for j in range(1, 7): y = -WX / 2 + WX * j / 7; tube(M, [(x, y, .50), (x, y, h)], .009, 6, IR)
    superball(M, (LN / 2, 0, .53), (LN - .10, WX - .03, .20), .32, .16, 40, 10, SH)
    over = lambda x, y: .641 + .010 * math.sin(x * 9 + y * 4) * abs(y) * 2; W2 = WX / 2 + .012; rows = []                                             # blanket tucked over the sides
    for i in range(23):
        x = lerp(.62, LN - .035, i / 22); r = [(x, -W2 - .004 * math.sin(x * 21), .37), (x, -W2 - .008 * math.sin(x * 17), .50), (x, -W2 + .01, .60)] + [(x, lerp(-W2 + .05, W2 - .05, j / 10), over(x, lerp(-.45, .45, j / 10))) for j in range(11)] + [(x, W2 - .01, .60), (x, W2 + .008 * math.sin(x * 17), .50), (x, W2 + .004 * math.sin(x * 21), .37)]; rows.append(r)
    grid(M, rows, BL); grid(M, [[(LN - .035, y, z) for _, y, z in rows[-1]], [(LN - .025, y * .99, min(z, .56) - .06) for _, y, z in rows[-1]], [(LN - .03, y * .98, .38) for _, y, z in rows[-1]]], BL)
    rbox(M, (.70, 0, .655), (.30, WX + .035, .030), .014, 2, SH); [rbox(M, (.70, s * (W2 + .004), .56), (.30, .022, .20), .010, 1, SH) for s in (1, -1)]
    superball(M, (.31, 0, .72), (.44, .70, .19), .75, .42, 36, 14, SH, warp=lambda p: (p.x * (1 - .10 * (p.y / .35) ** 2), p.y * (1 - .06 * (p.x / .22) ** 2), p.z * (1 - .30 * abs(p.x / .22 * p.y / .35)) - .012)); superball(M, (1.72, 0, .672), (.36, .66, .085), .5, .3, 32, 10, GR)
    rbox(M, (.24, -.86, .36), (.42, .42, .64), .015, 2, WD); rbox(M, (.24, -.86, .70), (.48, .48, .035), .012, 2, WD); [ball(M, (.46, -.86, z), .018, 8, 6, 7) for z in (.52, .28)]
    M.lathe([(0, .716), (.045, .716), (.06, .76), (.05, .84), (.028, .90), (.036, .93), (.028, .925), (.0, .90)], 20, "Z", (.24, -.86, 0), GL)
    for k in range(7): a = k * 2.4; p = V((.24 + .09 * math.cos(a), -.86 + .09 * math.sin(a), 1.10 + .035 * (k % 3))); tube(M, [(.24, -.86, .88), (lerp(.24, p.x, .5), lerp(-.86, p.y, .5), 1.0), p], .004, 4, 8); superball(M, p, (.075, .075, .05), n=12, m=8, mat=FL)
    bed = done(M, "bed", [mat("b_iron", (.86, .83, .75), .35, coat=.4), mat("b_sheet", (.90, .87, .80), .85, tex="rough_linen", tex_size=.35, sheen=.2), mat("b_blanket", (.50, .58, .50), .95, tex="caban", tex_size=.3, sheen=.4), mat("b_wood", (.34, .19, .09), .45, vary=.2, scale=5.), mat("b_vase", (.55, .66, .60), .15, coat=1.), mat("b_flower", (.95, .62, .14), .7), mat("b_throw", (.72, .42, .22), .95, tex="caban", tex_size=.25, sheen=.4), mat("b_brass", (.80, .56, .25), .25, metal=1.), mat("b_stem", (.12, .25, .07), .7)], c, 45); beds = []
    for i in range(bays):
        for s in (1, -1): o = kit.instance(bed, "bed", c, (s * 3.80, 4 * i + 3.75, 0), PI if s > 0 else 0); beds.append(o); o = kit.instance(bed, "bed", c, (s * 3.80, 4 * i + 1.0 + .75, 0), PI if s > 0 else 0); beds.append(o)
    bed.hide_render = True; area(c, (0, L * .35, 4.2), (0, L * .35, 0), 48, (6, L * .7), (.94, .95, .92), shadow=False, spec=0.); return NS(exp=.05, beds=beds, grade=dict(bloom=.26, threshold=1.5, gain=(1.05, 1., .94), gamma=(.93, .93, .93), saturation=1.16, vignette=.45))


# ================================================================== 4. HORIZON
def clip_path(L=1.6, n=14):
    """Centre line of a paperclip of length L lying on z = 0: four straights, three round bends, the ends spread a little in height."""
    s = L / 3.3; R1, R2, R3 = .40 * s, .33 * s, .27 * s; P = []; line = lambda a, b, k=8: [P.append(V(a).lerp(V(b), i / k)) for i in range(k)]
    def arc(cx, cy, r, a0, a1): [P.append(V((cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n), 0))) for i in range(n)]
    x0, x1, x2, x3 = -1.05 * s, 1.35 * s, -1.35 * s, .95 * s; line((x0, R1, 0), (x1, R1, 0)); arc(x1, 0, R1, PI / 2, -PI / 2); line((x1, -R1, 0), (x2, -R1, 0)); cy = -R1 + R2; arc(x2, cy, R2, -PI / 2, -3 * PI / 2); y = cy + R2; line((x2, y, 0), (x3, y, 0)); arc(x3, y - R3, R3, PI / 2, -PI / 2); line((x3, y - 2 * R3, 0), (-.45 * s, y - 2 * R3, 0)); P.append(V((-.45 * s, y - 2 * R3, 0)))
    N = len(P)
    for i, p in enumerate(P): u = i / (N - 1); p.z = .035 * s * math.cos(u * 3 * PI) * (1 if u < .4 else .8) + (.05 * s * sstep(.75, 1., u))
    return P
def _steel(name, rough=.13): return mat(name, (.78, .765, .74), rough, metal=1.)
def clip(c, L=1.6, sides=16, name="clip", every=1, m=None):
    M = kit.Mesh(); P = clip_path(L); P = P[::every] + ([P[-1]] if (len(P) - 1) % every else []); r = .058 * L / 1.6 * .82; tube(M, P, r, sides, 0, cap=sides <= 8)
    if sides > 8:                                       # rounded cut ends
        for a, b in ((P[0], P[1]), (P[-1], P[-2])): superball(M, a, (2 * r * .995,) * 3, n=sides, m=8)
    return done(M, name, [m or _steel("clip_steel")], c, 60)


def clip_macro(c):
    """One steel paperclip, 1.6 long, on black lacquer. Lens near, shallow focus."""
    _ENV.update(haze=None, near=0., low=None); dark = (.006, .0062, .0064); sky([(0., (.02, .02, .021)), (1., (.10, .10, .10))], 1., cam=dark, cards=[(95, 38, 34, 9, 9., (1., .96, .88)), (250, 55, 12, 26, 5., (1., .78, .50)), (0, 25, 7, 30, 4., (.86, .97, .96))])
    M = kit.Mesh(); rbox(M, (0, 0, -.25), (14, 14, .5), .05, 2, 0); done(M, "desk", [mat("lacquer", (.012, .011, .010), .16, coat=1., bump=.02, scale=40.)], c); o = clip(c, 1.6, 24); o.location.z = .058 * .82 + .040; o.rotation_euler.z = .35
    area(c, (-2.4, 2.4, 2.8), (0, 0, 0), 90, (1.6, .8), (1., .88, .70)); return NS(exp=.1, clip=o, grade=dict(bloom=.18, saturation=1.0, vignette=.5, lift=(1., .999, .997)))


def _swell(x, y, s=1.): return (np.sin(x * .11 / s + 1.3) * np.cos(y * .09 / s + .4) * .9 + np.sin(x * .27 / s - y * .19 / s) * .38 + np.sin(x * .05 / s + y * .043 / s + 2) * 1.6) * s
def _metal_ground(name, scale=2.2):
    m, n = kit._start(name); g = n("ShaderNodeNewGeometry").outputs["Position"]; v = n("ShaderNodeTexVoronoi", props=dict(feature="F1"), Vector=n("ShaderNodeMapping", Vector=g, Scale=(1., 1., .3)).outputs[0], Scale=scale); d = n("ShaderNodeTexNoise", Vector=g, Scale=scale * 1.7, Detail=5., Roughness=.7).outputs[0]
    b = n("ShaderNodeBsdfPrincipled", Base_Color=n.mix(n("ShaderNodeSeparateColor", i0=v.outputs["Color"]).outputs[0], (.03, .03, .029, 1), (.20, .195, .185, 1)), Metallic=.9, Roughness=.55, Normal=n("ShaderNodeBump", Strength=.9, Distance=.22 / scale * 2, Height=n.math("ADD", d, n.math("MULTIPLY", v.outputs[0], .8))).outputs[0]); return _out(m, n, b.outputs[0])
def _glitter_ground(name):
    """Clips too far away to draw: dark steel litter with single bright glints. Grain grows with the distance so it never crawls."""
    m, n = kit._start(name); g = n("ShaderNodeNewGeometry").outputs["Position"]; dist = n("ShaderNodeCameraData").outputs["View Distance"]; cell = lambda sc, dt=1.: n("ShaderNodeTexVoronoi", Vector=n("ShaderNodeMapping", Vector=g, Scale=(1., .45, 1.)).outputs[0], Scale=sc)
    v = cell(1.5); u = cell(.62); far = n("ShaderNodeMapRange", i0=dist, i1=70., i2=200.).outputs[0]; r = n.mix(far, v.outputs["Color"], u.outputs["Color"]); r = n("ShaderNodeSeparateColor", i0=r)
    gl = n.math("MULTIPLY", n("ShaderNodeMapRange", i0=r.outputs[1], i1=.86, i2=.97).outputs[0], n("ShaderNodeMapRange", i0=n.mix(far, v.outputs[0], u.outputs[0]), i1=.38, i2=.12).outputs[0])
    b = n("ShaderNodeBsdfPrincipled", Base_Color=n.mix(n.math("POWER", r.outputs[0], 2.), (.045, .046, .047, 1), (.20, .20, .20, 1)), Metallic=0., Specular_IOR_Level=.1, Roughness=.9, Emission_Color=(1., .96, .88, 1), Emission_Strength=n.math("MULTIPLY", gl, .85)); return _out(m, n, b.outputs[0])
def _towers(c, spots, tone=3.4):
    """Black slabs with a thin warm seam. spots: (x, y, width, depth, height)"""
    M = kit.Mesh()
    for i, (x, y, w, d, h) in enumerate(spots):
        rbox(M, (x, y, h / 2 - 4), (w, d, h + 8), w * .03, 1, 0); rbox(M, (x + w * .5 * .55, y - d * .28, h * .54), (w * .62, d * .62, h * .9), w * .02, 1, 0)
        for k in range(3): rbox(M, (x - w * (.30 - .10 * k), y - d / 2, h * (.52 + .06 * k)), (w * .012, .22, h * (.62 - .16 * k)), .02, 1, 1)
        for k in range(5): rbox(M, (x, y - d / 2 - .02, h * (.2 + .16 * k)), (w * .94, .3, h * .004), .02, 1, 2)
    old = dict(_ENV); _ENV.update(haze=(_ENV["haze"][0], max(q[1] for q in spots) * tone), low=(max(q[4] for q in spots) * .07, .50)); o = done(M, "towers", [mat("tower_black", (.010, .010, .0105), .5, spec=.25), fx.glow("tower_seam", (1., .62, .24), 1.6), mat("tower_line", (.05, .05, .052), .3, metal=1.)], c, 30); _ENV.update(old); return o


def horizon(c, near=3800, far=14000, seed=2):
    """Paperclips to the horizon. A clear, whole clip lies on top at (0, 0). Towers stand from y = 90 on. Camera: from above (0, 0) up and back."""
    fog = (.66, .655, .63); _ENV.update(haze=(fog, 430.), near=0., low=None); sky([(0., fog), (.05, (.70, .69, .66)), (.10, (.42, .42, .41)), (.20, (.075, .078, .080)), (1., (.012, .013, .014))], 1., cam=fog, cards=[(118, 34, 22, 6, 9., (1., .92, .78)), (240, 40, 30, 7, 3.5, (.86, .95, .94))], below=(.006, .006, .006)); sun(c, 118, 24, 5.5, (1., .88, .70), 2., .01)
    R = np.random.default_rng(seed); G = _swell; M = kit.Mesh(); ax = np.concatenate([np.linspace(-60, 60, 81)]); big = np.array([-1600, -700, -320, -160, -100]); X = np.concatenate([big, ax, -big[::-1]]); Y = np.concatenate([[-120, -80], np.linspace(-60, 60, 81), [80, 110, 150, 210, 300, 440, 700, 1600]])
    f0 = lambda x, y: float(G(x, y)) - float(G(0., 0.)) - .52; grid(M, [[(x, y, f0(x, y) if abs(x) < 400 and y < 400 else -2.) for y in Y] for x in X]); done(M, "ground", [_glitter_ground("metal_ground")], c, 80); st = _steel("clip_field", .15)
    a = clip(c, 1.6, 6, "clip_mid", 2, st); b = clip(c, 1.6, 3, "clip_low", 5, st)
    def pts(n, r0, r1, a0=-18, a1=198): r = r0 + (r1 - r0) * R.random(n) ** .62; an = R.uniform(math.radians(a0), math.radians(a1), n); x, y = r * np.cos(an), r * np.sin(an); h_ = np.hypot(x, y); return np.column_stack([x, y, G(x, y) - G(0., 0.) - .13 + R.uniform(0, .16, n) * np.clip((h_ - .8) / .8, 0, 1) - .13 * (h_ < 1.3)])
    z_ = clip(c, 1.6, 12, "clip_near", 1, st); fx.instances(c, "under", z_, (lambda q: np.column_stack([q[:, :2], q[:, 2] - .20]))(pts(520, 0, 5.5, 0, 360)), .9, 1.1, (.35, .35, 6.28)); fx.instances(c, "nearest", z_, pts(near // 7, 0, 6.5), .9, 1.1, (.42, .42, 6.28)); fx.instances(c, "near", a, pts(near, 5.2, 22, 20, 160), .95, 1.35, (.50, .50, 6.28)); fx.instances(c, "far", b, pts(far, 20, 80, 38, 142), 1.1, 1.7, (.55, .55, 6.28)); hero = clip(c, 1.6, 20, "clip_hero"); hero.location = (0, 0, .13); hero.rotation_euler = (.06, -.05, .5)
    spots = [(-46, 105, 16, 14, 88), (-14, 150, 20, 18, 130), (34, 118, 15, 13, 74), (70, 170, 24, 20, 150), (-95, 180, 26, 22, 140), (12, 235, 26, 22, 170), (-60, 290, 30, 24, 190), (-160, 300, 34, 26, 170),
             (89, 129, 17, 15, 98), (116, 158, 20, 17, 122), (262, 262, 28, 24, 172), (-120, 430, 38, 30, 150), (8, 480, 40, 32, 128), (112, 540, 40, 32, 170), (250, 520, 42, 34, 140), (372, 470, 42, 34, 165), (455, 640, 50, 38, 150), (318, 690, 50, 40, 190), (-230, 580, 46, 36, 165), (62, 720, 52, 40, 185), (190, 700, 46, 36, 120)]
    spots = [(x, y, w, d, h * (.5 if y > 400 else 1.)) for x, y, w, d, h in spots]                # far ones stay low: their tops show in the fog
    _towers(c, spots, 2.0); area(c, (-2.6, 2.6, 3.2), (0, 0, 0), 230, (2., 1.), (1., .90, .74), shadow=False); area(c, (3., -1., 2.6), (0, .3, 0), 60, (.5, 2.), (.86, .96, .95), shadow=False); return NS(exp=.05, hero=hero, grade=dict(bloom=.12, saturation=.95, vignette=.42, lift=(1., 1., .997), gamma=(.90, .90, .90), gain=(1.03, 1., .96)))


def house(c, n=30000):
    """One small house at (0, 0), garden x -7..7, y -7..5, picket fence, lit window facing -Y. The metal comes from +Y and both sides."""
    fog = (.50, .50, .48); _ENV.update(haze=(fog, 230.), near=0., low=None); sky([(0., fog), (.10, (.50, .49, .46)), (.4, (.20, .235, .235)), (1., (.06, .08, .085))], 1., below=(.02, .02, .02)); sun(c, 150, 22, 2.6, (1., .88, .72), 5.); R = np.random.default_rng(9)
    P = [mat("h_wall", (.80, .73, .60), .85, vary=.07, scale=1.4, bump=.15), mat("h_roof", (.22, .085, .05), .75, vary=.3, scale=5., bump=.4, dist=.03), mat("h_trim", (.88, .84, .74), .5), None, mat("h_door", (.10, .22, .19), .45, coat=.4), mat("h_stone", (.36, .33, .29), .9, vary=.25, scale=3., bump=.5, dist=.03), mat("h_iron", (.6, .42, .2), .3, metal=1.)]
    m, k = kit._start("h_window"); val = k("ShaderNodeValue"); val.outputs[0].default_value = 3.4; k("ShaderNodeOutputMaterial", Surface=k("ShaderNodeAddShader", i0=k("ShaderNodeEmission", Color=(1., .55, .18, 1), Strength=val.outputs[0]).outputs[0], i1=k("ShaderNodeBsdfPrincipled", Base_Color=(.02, .02, .02, 1), Roughness=.08).outputs[0]).outputs[0]); P[3] = m; M = kit.Mesh(); w, d, hh, rh = 5.2, 4.2, 2.7, 2.3
    M.box(-w / 2, w / 2, -d / 2, d / 2, .3, hh, 0); rbox(M, (0, 0, .15), (w + .16, d + .16, .42), .04, 1, 5); [M.face([(-w / 2, 0, 0)] and [(s * w / 2, -d / 2, hh), (s * w / 2, d / 2, hh), (s * w / 2, 0, hh + rh)], 0) for s in (1, -1)]; o = .38; ry = d / 2 + o; ez = hh - o * rh / (d / 2)
    for s in (1, -1):                                   # slates in courses
        for i in range(12): u0, u1 = i / 12, (i + 1.12) / 12; lift = .055; p = lambda u, l: (s * -ry * (1 - min(1., u)), ez + (hh + rh + .03 - ez) * min(1., u) + l); (y0, z0), (y1, z1) = p(u0, lift + .05), p(u1, .05); xs = w / 2 + o; M.face([(-xs, y0, z0), (xs, y0, z0), (xs, y1, z1), (-xs, y1, z1)], 1); M.face([(-xs, y0, z0 - .07), (xs, y0, z0 - .07), (xs, y0, z0), (-xs, y0, z0)], 1)
        for x in (1, -1): tube(M, [(x * (w / 2 + o - .02), s * -ry, ez - .02), (x * (w / 2 + o - .02), 0, hh + rh)], .07, 6, 2)
    tube(M, [(-w / 2 - o, 0, hh + rh + .09), (w / 2 + o, 0, hh + rh + .09)], .09, 8, 1); rbox(M, (1.5, .5, hh + rh * .95), (.62, .62, 1.9), .03, 1, 5); rbox(M, (1.5, .5, hh + rh * .95 + .98), (.76, .76, .14), .03, 1, 5)
    def window(x, z, ww, hw, y=-d / 2):
        rbox(M, (x, y, z), (ww + .20, .14, hw + .20), .02, 1, 2); rbox(M, (x, y - .055, z), (ww, .06, hw), .005, 1, 3); rbox(M, (x, y - .10, z), (.05, .05, hw), .01, 1, 2); rbox(M, (x, y - .10, z), (ww, .05, .05), .01, 1, 2); rbox(M, (x, y - .11, z - hw / 2 - .10), (ww + .34, .28, .07), .015, 1, 2)
    window(-1.35, 1.55, 1.15, 1.10); rbox(M, (.85, -d / 2 - .02, 1.32), (.98, .12, 2.06), .02, 1, 2); rbox(M, (.85, -d / 2 - .07, 1.28), (.80, .08, 1.92), .02, 1, 4); ball(M, (1.14, -d / 2 - .13, 1.25), .045, 10, 6, 6); rbox(M, (.85, -d / 2 - .35, .12), (1.3, .7, .24), .03, 1, 5); done(M, "house", P, c, 35)
    fence = mat("fence", (.84, .80, .70), .6, vary=.08, scale=3.); F = kit.Mesh(); X0, X1, Y0, Y1 = -6.5, 6.5, -6.2, 4.6
    panels, rf = [], random.Random(11)                    # (first vertex, last vertex, foot, axis, side): one metre of fence falls as one piece
    def run(a, b, gap=None, face=1):
        a, b = V((*a, 0)), V((*b, 0)); L = (b - a).length; e = (b - a).normalized(); s = V((-e.y, e.x, 0)); k = int(L / .20); oz = .017 * abs(e.y); Q = [.07 + (L - .14) * i / k for i in range(k + 1)]
        for i0 in range(0, k + 1, 5):
            I = [i for i in range(i0, min(i0 + 5, k + 1)) if not (gap and gap[0] < Q[i] < gap[1])]
            if not I: continue
            v0 = len(F.v); q0, q1 = Q[I[0]] - .09, Q[I[-1]] + .09
            for z in (.30 + oz, .72 + oz): tube(F, [a + e * q0 + V((0, 0, z)), a + e * q1 + V((0, 0, z))], .026, 6, 0)
            for i in I:
                p = a + e * Q[i] + s * .016; hgt = .98 if i % 10 else 1.12; wd = .045 if i % 10 else .055; prof = [(-wd, .03), (wd, .03), (wd, hgt - .07), (0, hgt), (-wd, hgt - .07)]; f = [p + e * u + V((0, 0, z)) for u, z in prof]; b_ = [q_ + s * .025 for q_ in f]; F.face(f, 0); F.face(b_[::-1], 0); [F.face([f[j], b_[j], b_[(j + 1) % 5], f[(j + 1) % 5]], 0) for j in range(5)]
            panels.append((v0, len(F.v), a + e * (q0 + q1) / 2, e, face * (1 if rf.random() < .86 else -1), rf.uniform(66, 86), rf.uniform(-.16, .16), rf.uniform(9, 15)))
    run((X0, Y0), (X1, Y0), (7.0, 8.2), 1); run((X1, Y0), (X1, Y1), None, -1); run((X1, Y1), (X0, Y1), None, -1); run((X0, Y1), (X0, Y0), None, -1); fo = F.obj("fence", [fence], c, merge=False); fv = np.zeros(len(fo.data.vertices) * 3); fo.data.vertices.foreach_get("co", fv); fv = fv.reshape(-1, 3)
    M = kit.Mesh(); ax = np.linspace(-9, 9, 37); ay = [-60, -40, -28, -20, -16, -13, -11, *ax]; ax = [-60, -30, -20, -14, -11, *ax, 11, 14, 20, 30, 60]; grid(M, [[(x, y, .06 * _noise2(x * .5, y * .5, 3) if abs(x) > 3.1 or abs(y) > 2.6 else 0.) for y in ay] for x in ax]); done(M, "lawn", [mat("lawn", (.075, .125, .03), .95, col2=(.17, .20, .06), scale=2.5, bump=.7, dist=.06)], c, 60)
    M = kit.Mesh(); [rbox(M, (.95 + .12 * math.sin(i * 2.1), -2.95 - i * .62, .035), (.78 - .1 * (i % 2), .44, .13), .04, 2, 0) for i in range(6)]; done(M, "steps", [P[5]], c); tr = _tree(0, c); tr.location = (-4.6, 1.2, 0); tr.scale = (1.15,) * 3
    M = kit.Mesh(); rg = random.Random(4)
    for i in range(26): x = rg.choice((rg.uniform(-2.5, .1), rg.uniform(1.8, 2.7))); y = -2.55 - rg.random() * .35; r = rg.uniform(.13, .24); superball(M, (x, y, r * .7), (2 * r, 2 * r, 1.8 * r), n=10, m=7, mat=0); [ball(M, (x + rg.uniform(-r, r) * .8, y - r * .6, r * rg.uniform(.9, 1.5)), .035, 8, 5, 1) for _ in range(3)]
    done(M, "flowers", [mat("bush", (.07, .16, .035), .8, vary=.3, scale=6.), mat("bloom", (.80, .30, .10), .6)], c); g = lambda x0, y0: None
    A0 = 2.4; YF = -8.4; x = np.concatenate([R.uniform(-34, 34, n * 2), R.uniform(-20, 20, n * 2)]); y = np.concatenate([R.uniform(YF, 40, n * 2), R.uniform(YF, 5, n * 2)]); q = R.permutation(n * 4); x, y = x[q], y[q]; dn = np.where(y < 16, 1., .45); side = np.abs(x) - X1 > y - Y1; keep = (R.random(n * 4) < dn) & (np.abs(x) > X1 + A0 - 1.) | (y > Y1 + A0 - 1.); x, y, side = x[keep][:n], y[keep][:n], side[keep][:n]; dz = R.uniform(-.02, .13, len(x)); go = R.uniform(.86, 1.10, len(x))
    st = NS(a=lambda f: A0)
    def front_q(x, y, a): return np.maximum(np.maximum(X0 - x, x - X1), y - Y1) - a - .5 * np.sin(x * .9 + y * .7) - .35 * np.sin(x * 2.1 - y * 1.7)
    def height(x, y, a):
        """Metal height: a = metres by which the front still stands off from the fence (negative: inside)."""
        q = front_q(x, y, a); front = np.clip((y - YF) / 6.5, 0., 1.); return np.where((q > 0) & (y > YF), (5.4 * front) * (1 - np.exp(-np.maximum(q, 0) / 4.2)) + .35 * np.minimum(q, 1) * np.sin(x * .5 + y * .31) * front, -.7)
    o, _n, geo = fx._points(c, "tide", np.column_stack([x, y, np.zeros(len(x))])); src = clip(c, .36, 4, "clip_tide", 4, _steel("clip_tide", .25)); fx._copies(_n, geo, src, .85, 1.25, (.9, .9, 6.28)); src.hide_render = True
    gx = np.concatenate([np.linspace(-80, -13, 34), np.linspace(-12.5, 12.5, 76), np.linspace(13, 80, 34)]); gy = np.concatenate([np.linspace(-10, 8, 55), np.linspace(9, 42, 34), [50, 70, 110, 200, 500]]); GX, GY = np.meshgrid(gx, gy, indexing="ij"); M = kit.Mesh(); k = len(gy); me = bpy.data.meshes.new("tide_bed"); me.from_pydata([(a, b, 0) for a in gx for b in gy], [], [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(len(gx) - 1) for j in range(k - 1)]); me.shade_smooth(); me.materials.append(_metal_ground("metal_bed", 9.)); bed = bpy.data.objects.new("tide_bed", me); c.objects.link(bed)
    def upd(f):
        a = st.a(f); mv = (A0 - a) * go; px = np.where(side, x - np.sign(x) * mv, x); py = np.where(side, y, y - mv); p = np.column_stack([px, py, height(px, py, a) + dz]).astype(np.float32); o.data.vertices.foreach_set("co", p.ravel()); o.data.update(); q = np.column_stack([GX.ravel(), GY.ravel(), height(GX.ravel(), GY.ravel(), a) - .06]).astype(np.float32); me.vertices.foreach_set("co", q.ravel()); me.update()
    on_frame(upd); _towers(c, [(-26, 62, 9, 8, 46), (16, 74, 11, 9, 62), (44, 58, 8, 7, 40), (-60, 85, 13, 11, 70), (0, 118, 15, 12, 88), (70, 110, 15, 12, 80)]); l = bpy.data.lights.new("window", "AREA"); l.energy = 60; l.color = (1., .55, .2); l.size = 1.; l.use_shadow = False; lo = bpy.data.objects.new("window", l); c.objects.link(lo); lo.location = (-1.35, -d / 2 - .25, 1.5); lo.rotation_euler = (math.radians(70), 0, 0)
    def tide(keys):
        """keys: (frame, stand-off in metres); 1.. = outside the fence, 0 = at the fence, -3.9 = at the side walls. Pushes the fence over, one panel after the other. Returns the frames at which the front panels go down."""
        K, D = zip(*keys); st.a = lambda f: float(np.mean(np.interp(f + np.linspace(-9, 9, 7), K, D))); T = []
        for v0, v1, p, e, sd, top, yaw, n_ in panels:
            hit = next((f for f in range(-60, 400) if front_q(p.x, p.y, st.a(f)) > -.12), None); T.append(hit)
        def up(f):
            w = fv.copy()
            for (v0, v1, p, e, sd, top, yaw, n_), h in zip(panels, T):
                if h is None or f <= h: continue
                u = (f - h) / n_; an = math.radians(top) * (u * u if u < 1 else 1 - .07 * abs(math.sin((u - 1) * PI * 1.4)) * math.exp(-(u - 1) * 2.2)); R3 = np.array(Matrix.Rotation(yaw * min(1, u), 3, "Z") @ Matrix.Rotation(-an * sd, 3, e)); q = np.array(p); w[v0:v1] = (w[v0:v1] - q) @ R3.T + q + (0, 0, .03 * min(1, u))
            fo.data.vertices.foreach_set("co", w.ravel()); fo.data.update()
        on_frame(up); return sorted(h for h, q in zip(T, panels) if h is not None and abs(q[2].y - Y0) < .1)      # front run only: the ones we see
    def out(f):
        def u(q): g = 1. if q < f else (.55 if q < f + 3 else .8 if q < f + 6 else max(0., .6 - (q - f - 6) / 8)); val.outputs[0].default_value = 3.4 * g; l.energy = 60 * g
        on_frame(u)
    return NS(exp=.12, tide=tide, window=out, grade=dict(bloom=.30, threshold=1.3, saturation=1.02, vignette=.45))


# ================================================================== 5. PODS
def bicycle(c, name="bicycle"):
    """A plain bicycle, 1.72 m long, standing on z = 0 along +X (front wheel at +X)."""
    M = kit.Mesh(); FR, BK, CH, SAD, TY = range(5); R = .335; A, B = V((-.52, 0, R)), V((.55, 0, R)); BB, ST, HT, HB = V((-.08, 0, .29)), V((-.22, 0, .80)), V((.33, 0, .84)), V((.36, 0, .72))
    for h in (A, B):
        torus(M, h, R - .017, .017, 56, 10, TY, rot=Matrix.Rotation(PI / 2, 3, "X").to_euler()); torus(M, h, R - .040, .011, 56, 8, CH, rot=Matrix.Rotation(PI / 2, 3, "X").to_euler()); tube(M, [h + V((0, -.055, 0)), h + V((0, .055, 0))], .018, 12, CH)
        for i in range(28): a = 2 * PI * i / 28; s = (-1) ** i; tube(M, [h + V((.016 * math.cos(a + 1.2), s * .030, .016 * math.sin(a + 1.2))), h + V(((R - .042) * math.cos(a), 0, (R - .042) * math.sin(a)))], .0016, 4, CH)
        torus(M, h + V((0, 0, .0)), R + .028, .0085, 40, 6, FR, rot=Matrix.Rotation(PI / 2, 3, "X").to_euler()) if False else None
        G = [h + V(((R + .022) * math.cos(a), 0, (R + .022) * math.sin(a))) for a in np.linspace(math.radians(-5 if h is A else 60), math.radians(175 if h is A else 205), 22)] if h is B else [h + V(((R + .022) * math.cos(a), 0, (R + .022) * math.sin(a))) for a in np.linspace(math.radians(10), math.radians(185), 22)]
        grid(M, [[p + V((0, y, -abs(y) * .35)) for p in G] for y in (-.028, -.014, 0, .014, .028)], FR); e = G[len(G) // 2 if h is A else 4]; [tube(M, [h + V((0, s * .05, 0)), G[-2] + V((0, s * .026, 0))], .003, 5, CH) for s in (1, -1)]
    for a, b, r in ((BB, ST, .016), (HT, ST + V((.012, 0, -.03)), .014), (HB, BB, .018), (HT + V((-.012, 0, .035)), HB + V((.012, 0, -.03)), .020)): tube(M, [a, b], r, 12, FR)
    for s in (1, -1): tube(M, [BB + V((0, s * .02, 0)), BB.lerp(A, .3) + V((0, s * .048, 0)), A + V((0, s * .052, 0))], .010, 8, FR); tube(M, [ST + V((0, s * .012, -.03)), ST.lerp(A, .25) + V((0, s * .045, 0)), A + V((0, s * .052, 0))], .008, 8, FR); tube(M, [HB + V((.01, s * .02, -.03)), HB.lerp(B, .25) + V((0, s * .050, 0)), HB.lerp(B, .7) + V((-.01, s * .050, 0)), B + V((0, s * .052, 0))], .011, 8, FR)
    tube(M, [HB + V((.01, -.052, -.05)), HB + V((.01, .052, -.05))], .014, 8, FR); tube(M, [ST + V((.01, 0, -.03)), ST + V((-.025, 0, .12))], .012, 10, CH); superball(M, ST + V((-.05, 0, .145)), (.27, .19, .065), .7, .9, 28, 12, SAD, warp=lambda p: (p.x, p.y * (1 - .62 * sstep(-.02, .13, p.x)), p.z + .012 * abs(p.x) * 8 * .3)); tube(M, [HT + V((-.012, 0, .03)), HT + V((-.045, 0, .16)), HT + V((.0, 0, .18))], .012, 10, CH); q = HT + V((.0, 0, .18))
    bar = [q + V(p) for p in ((-.16, -.29, .035), (-.06, -.275, .045), (.03, -.20, .035), (.03, -.08, .0), (0, 0, 0), (.03, .08, .0), (.03, .20, .035), (-.06, .275, .045), (-.16, .29, .035))]; tube(M, bar, .011, 10, CH); [tube(M, [bar[i].lerp(bar[j], -.10), bar[i].lerp(bar[j], .95)], .017, 10, SAD) for i, j in ((0, 1), (-1, -2))]
    torus(M, BB + V((0, -.045, 0)), .088, .006, 32, 6, CH, rot=Matrix.Rotation(PI / 2, 3, "X").to_euler()); [tube(M, [BB + V((0, -.045, 0)), BB + V((.088 * math.cos(a), -.045, .088 * math.sin(a)))], .006, 5, CH) for a in np.linspace(0, 2 * PI, 6)[:-1]]; tube(M, [BB + V((0, -.07, 0)), BB + V((0, .07, 0))], .016, 10, CH); torus(M, A + V((0, -.045, 0)), .036, .006, 20, 6, CH, rot=Matrix.Rotation(PI / 2, 3, "X").to_euler()); [tube(M, [BB + V((0, -.045, s * .088)), A + V((0, -.045, s * .036))], .0045, 5, BK) for s in (1, -1)]
    for s in (1, -1): p = BB + V((s * .12, s * .07, s * -.11)); tube(M, [BB + V((0, s * .065, 0)), p], .009, 8, CH); tube(M, [p - V((0, s * .01, 0)), p + V((0, s * .05, 0))], .006, 6, CH); rbox(M, p + V((0, .085 if s > 0 else -.015, 0)), (.085, .085, .022), .006, 1, BK)
    C = B + V((.06, 0, .47)); rows = [[C + V((x * (1 + .10 * u) , y * (1 + .12 * u), -.02 + .20 * u)) for x, y in [(.12 * math.copysign(abs(math.cos(a)) ** .5, math.cos(a)), .16 * math.copysign(abs(math.sin(a)) ** .5, math.sin(a))) for a in np.linspace(0, 2 * PI, 33)[:-1]]] for u in np.linspace(0, 1, 7)]       # front basket
    [tube(M, r, .0045, 5, SAD, closed=True) for r in rows]; [tube(M, [r[j] for r in rows], .0035, 4, SAD) for j in range(0, 32, 2)]; [tube(M, [rows[0][j], rows[0][32 - j if j else 16]], .0035, 4, SAD) for j in (3, 6, 8, 10, 13)]; tube(M, [HT + V((.0, 0, .06)), C + V((-.13, 0, .08))], .008, 6, CH); tube(M, [B + V((0, .055, 0)), C + V((0, .13, -.02))], .004, 5, CH); tube(M, [B + V((0, -.055, 0)), C + V((0, -.13, -.02))], .004, 5, CH)
    return done(M, name, [mat("bike_red", (.62, .055, .025), .28, coat=1.), mat("bike_black", (.03, .03, .032), .5), mat("bike_chrome", (.78, .77, .74), .16, metal=1.), mat("bike_leather", (.33, .15, .06), .55, bump=.2, scale=40.), mat("bike_tyre", (.045, .044, .042), .8)], c, 45)


def lie_down(o):
    """Rest pose on its right side: the plane under wheels, handlebar and pedal that really carries it (a face of the convex hull below the centre of mass)."""
    b = bmesh.new(); b.from_mesh(o.data); geo = bmesh.ops.convex_hull(b, input=b.verts); F = [g for g in geo["geom"] if isinstance(g, bmesh.types.BMFace)]; com = V((0, 0, .45)); best = None
    for f in F:
        f.normal_update(); n = f.normal.copy(); n = n if n.dot(f.verts[0].co - com) > 0 else -n
        if n.y > -.6: continue
        p = com + n * n.dot(f.verts[0].co - com); q = [v.co for v in f.verts]; sg = [(q[(i + 1) % 3] - q[i]).cross(p - q[i]).dot(n) for i in range(3)]
        if all(x >= -1e-6 for x in sg) or all(x <= 1e-6 for x in sg): best = (n, f.verts[0].co.copy()); break
    if best is None: f = min(F, key=lambda f: -abs(f.normal.y) * f.calc_area()); n = f.normal.copy(); n = n if n.dot(f.verts[0].co - com) > 0 else -n; best = (n, f.verts[0].co.copy())
    b.free(); n, p = best; R = n.rotation_difference(V((0, 0, -1))).to_matrix().to_4x4(); return Matrix.Translation((0, 0, -(R @ p).z)) @ R


def pod(c, name="pod", hi=True):
    """Closed sleeping pod, 2.25 x 1.02 x 1.0 m, long side along X, foot towards +X. A soft light lives in the seam."""
    M = kit.Mesh(); n, m = (56, 12) if hi else (28, 6); nose = lambda p: (p.x, p.y * (1 - .10 * (p.x / 1.12) ** 2), p.z * (1 - .12 * max(0, p.x / 1.12)))
    superball(M, (0, 0, .56), (2.25, 1.02, .84), .62, .50, n, m, 0, nose, lo=-1., hi=-.002); superball(M, (0, 0, .585), (2.25, 1.02, .86), .62, .50, n, m, 0, nose, lo=.002, hi=1.); superball(M, (0, 0, .57), (2.19, .96, .80), .62, .50, n, 6, 1, nose, lo=-.30, hi=.30)
    superball(M, (0, 0, .10), (1.5, .60, .26), .35, .35, 28 if hi else 16, 6, 2); superball(M, (-.30, 0, .972), (1.0, .56, .10), .5, .5, 28, 6, 3); rbox(M, (1.095, 0, .50), (.05, .15, .035), .012, 1, 4)
    return done(M, name, [bpy.data.materials.get("pod_white") or mat("pod_white", (.84, .815, .765), .34, coat=.35), bpy.data.materials.get("pod_seam") or fx.glow("pod_seam", (1., .74, .44), 1.5), bpy.data.materials.get("pod_base") or mat("pod_base", (.40, .385, .36), .5), bpy.data.materials.get("pod_glass") or mat("pod_glass", (.30, .31, .295), .08, coat=1.), bpy.data.materials.get("pod_dot") or fx.glow("pod_dot", (.30, .88, 1.), 1.8)], c, 40)


def pods(c, rows=46, cols=7, el=42):
    """Endless hall of closed pods in soft light. Aisle along +Y, x -1.25..1.25; the bicycle lies at (0, 5.4)."""
    fog = (.86, .82, .75); _ENV.update(haze=(fog, 46.), near=7., low=None); sky([(0., fog), (.5, (.82, .79, .73)), (1., (.88, .86, .80))], .75, cam=fog); sun(c, 205, el, 4.2, (1., .89, .74), 4., .008)
    M = kit.Mesh(); grid(M, [[(x, y, 0) for y in (-20, 0, 20, 60, 140)] for x in (-60, -20, 0, 20, 60)]); done(M, "floor", [mat("pod_floor", (.62, .59, .53), .32)], c); M = kit.Mesh(); rbox(M, (0, 60, .0), (2.36, 170, .024), .006, 1, 0); done(M, "aisle", [mat("pod_aisle", (.66, .62, .55), .38, vary=.03, scale=2.)], c)
    a, b = pod(c, "pod", True), pod(c, "pod_low", False)
    for s in (1, -1):
        for k in range(cols):
            for j in range(rows): y = j * 1.62 - 2.; x = s * (2.52 + k * 2.75); o = kit.instance(a if y < 13 and k < 3 else b, "pod", c, (x, y, 0), PI if s > 0 else 0)
    a.hide_render = b.hide_render = True; M = kit.Mesh()
    for k in range(-3, 4):
        for j in range(20): rbox(M, (k * 5.5, j * 4.6 + 1, 5.6), (.42, 3.6, .10), .05, 2, 0)
    o = done(M, "lamps", [fx.glow("lamp_soft", (1., .93, .80), 1.35)], c); o.visible_shadow = False; M = kit.Mesh(); grid(M, [[(x, y, 5.72) for y in (-20, 30, 140)] for x in (-60, 0, 60)]); ce = done(M, "ceiling", [mat("pod_ceiling", (.74, .71, .65), .9)], c); ce.visible_shadow = False
    bk = bicycle(c); bk.matrix_world = Matrix.Translation((.05, 5.25, .012)) @ Matrix.Rotation(math.radians(205), 4, "Z") @ lie_down(bk); return NS(exp=.10, bike=bk, grade=dict(bloom=.16, saturation=1.14, vignette=.45, gamma=(.92, .92, .92), gain=(1.03, 1., .95)))


# ================================================================== 6. MIDAS
class Gild:
    """A gold front that spreads from a touch point (world metres). All materials made with gild=this turn together."""
    def __init__(s, touch, reach): s.touch, s.reach, s.vals, s.at, s.rough = touch, reach, [], [], (.16, .30)
    def wrap(s, n, base, normal=None):
        v = n("ShaderNodeValue"); v.outputs[0].default_value = -.1; s.vals.append(v); g = n("ShaderNodeNewGeometry").outputs["Position"]; d = n("ShaderNodeVectorMath", props=dict(operation="DISTANCE"), i0=g, i1=tuple(s.touch)); s.at.append(d); d = d.outputs["Value"]
        z = n("ShaderNodeTexNoise", Vector=g, Scale=16., Detail=4., Roughness=.6).outputs[0]; e = n.math("SUBTRACT", v.outputs[0], n.math("ADD", d, n.math("MULTIPLY", n.math("SUBTRACT", z, .5), .13))); k = n("ShaderNodeMapRange", i0=e, i1=0., i2=.006).outputs[0]
        kw = dict(Normal=normal) if normal else {}; gold = n("ShaderNodeBsdfPrincipled", Base_Color=(.96, .58, .17, 1), Metallic=1., Roughness=n("ShaderNodeMapRange", i0=z, i1=.3, i2=.7, i3=s.rough[0], i4=s.rough[1]).outputs[0], **kw).outputs[0]
        rim = n.math("MULTIPLY", n("ShaderNodeMapRange", i0=e, i1=.034, i2=.0).outputs[0], k); hot = n("ShaderNodeEmission", Color=(1., .50, .12, 1), Strength=n.math("MULTIPLY", rim, 2.6)).outputs[0]
        return n("ShaderNodeMixShader", i0=k, i1=base, i2=n("ShaderNodeAddShader", i0=gold, i1=hot).outputs[0]).outputs[0]
    def touch_at(s, p):
        """Moves the start of the gold to p, for example the point where the finger lands."""
        for d in s.at: d.inputs[1].default_value = tuple(p)
        return s
    def spread(s, f0, f1, reach=None):
        for v in s.vals:
            q = v.outputs[0]
            [(setattr(q, "default_value", -.1 + ((reach or s.reach) + .1) * (.35 * i / 24 + .65 * sstep(0, 24, i))), q.keyframe_insert("default_value", frame=f0 + (f1 - f0) * i / 24)) for i in range(25)]
        return s
    def set(s, r):
        for v in s.vals: v.outputs[0].default_value = r


TABLE = .78
def surface(name, xy, direction=(0, 0, -1)):
    """Point on the skin of a table object: straight down at (x, y), or from (x, y, z) along `direction`."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); o = bpy.data.objects[name]; t = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]); q = t.ray_cast(V((*xy, 1.6)) if len(xy) == 2 else V(xy), V(direction).normalized()); assert q[0] is not None, name; return q[0]


def midas(c):
    """Dark table by a window, light from the left. Table top z 0.78. The doll sits on a chair behind it on the right."""
    _ENV.update(haze=None, near=0., low=None); dark = (.004, .0036, .003); sky([(0., (.010, .008, .006)), (1., (.03, .026, .02))], 1., cam=dark, cards=[(165, 30, 15, 24, 8., (1., .90, .72)), (20, 10, 6, 34, .8, (1., .62, .32)), (265, 45, 30, 12, 1.0, (.90, .92, .90)), (205, 15, 8, 40, 2.2, (1., .90, .74))])
    T = .78; G = dict(grapes=Gild((-.42, -.13, T + .16), .46), bread=Gild((-.10, .02, T + .15), .46), cup=Gild((.395, -.17, T + .24), .36), doll=Gild((.66, .60, .95), .62)); R = random.Random(12)
    M = kit.Mesh(); rbox(M, (0, 0, T - .025), (1.7, .86, .05), .010, 2, 0); [rbox(M, (0, y, T - .13), (1.5, .03, .16), .006, 1, 0) for y in (-.35, .35)]
    for x in (-.74, .74):
        for y in (-.34, .34): M.lathe([(0, 0), (.035, 0), (.045, .03), (.03, .07), (.042, .2), (.03, .32), (.048, .42), (.035, .5), (.045, .58), (.045, T - .04)], 20, "Z", (x, y, 0), 0)
    done(M, "table", [mat("oak", (.085, .040, .018), .36, vary=.45, scale=7., bump=.10, coat=.3)], c)
    k = 64; rows = []                                    # linen runner with soft folds that hangs over the front edge
    for i in range(k + 1):
        u = i / k; r = []
        for j in range(25):
            v = j / 24; x = lerp(-.68, .50, u) + .025 * math.sin(v * 7 + 1); y = lerp(.17, -.62, v) + .02 * math.sin(u * 9); fold = .011 * max(0, math.sin(u * 23 + 2.2 * math.sin(v * 4.) + 1)) ** 2 + .006 * max(0, math.sin(u * 11 - v * 13)); z = T + .004 + fold
            if y < -.42: q = -.42 - y; a = min(PI / 2, q / .022); d_ = max(0, q - .0346); y = -.42 - .022 * math.sin(a) - .012 * (1 + math.sin(u * 26 + 1)) * min(1, d_ * 9) - .002; z = T + .006 + fold * math.cos(a) - .022 * (1 - math.cos(a)) - d_
            r.append((x, y, z))
        rows.append(r)
    grid(M := kit.Mesh(), rows, 0); done(M, "linen", [mat("linen", (.62, .56, .46), .9, tex="rough_linen", tex_size=.22, sheen=.2)], c, 80); g = G["grapes"]; pw = lambda nm, gi: mat(nm, (.56, .55, .52), .24, metal=1., vary=.12, scale=9., gild=gi)
    M = kit.Mesh(); px, py = -.38, .0; pz = T + .012; M.lathe([(0, pz), (.10, pz), (.115, pz + .006), (.17, pz + .022), (.215, pz + .030), (.218, pz + .034), (.215, pz + .037), (.168, pz + .029), (.112, pz + .013), (0, pz + .012)], 56, "Z", (px, py, 0), 0); done(M, "plate", [pw("pewter_plate", g)], c)
    P = []                                               # grapes: dropped one by one on what lies there
    for i in range(1500):
        u = R.random(); a = R.uniform(0, 6.28); L = lerp(-.155, .15, u); w = .105 * math.sin(PI * min(1, .16 + u * .84)) ** .7; x, y = px + L, py + w * R.uniform(-1, 1); r = R.uniform(.0165, .0205); z = pz + .007 + r + .017 * sstep(.108, .17, math.hypot(x - px, y - py))
        for q, s in P:
            h = math.hypot(x - q[0], y - q[1])
            if h < (r + s) * .93: z = max(z, q[2] + math.sqrt(((r + s) * .93) ** 2 - h * h))
        if z < pz + .125 * (1 - .55 * abs(L) / .16) and all((V((x, y, z)) - V(q)).length > (r + s) * .90 for q, s in P): P.append(((x, y, z), r))
        if len(P) > 92: break
    M = kit.Mesh(); [superball(M, q, (2 * r, 2 * r, 2.12 * r), n=20, m=12, mat=i % 2) for i, (q, r) in enumerate(P)]; top = max(P, key=lambda p: p[0][2] - abs(p[0][0] - px - .10) * .6)[0]
    tube(M, [(px + .02, py, pz + .07), (px + .09, py + .01, pz + .105), (px + .15, py + .035, pz + .135), (px + .185, py + .055, pz + .13)], lambda u: .0045 - .001 * u, 8, 2)
    def leaf(o, s, yaw, tilt):
        rr = []; Q = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(tilt, 3, "Y")
        for i in range(9): u = i / 8; w = .055 * math.sin(PI * min(1, u * .93 + .05)) * (1 + .28 * math.cos(u * 15)); rr.append([V(o) + Q @ V((u * .115 * s, w * v * s, .018 * s * math.sin(u * 3) - .02 * s * abs(v) + .006 * math.sin(v * 9 + u * 5))) for v in (-1, -.6, -.25, 0, .25, .6, 1)])
        grid(M, rr, 3)
    leaf((px + .13, py + .03, pz + .125), 1.15, -.7, .28); leaf((px + .10, py + .02, pz + .115), .95, 1.35, .22)
    done(M, "grapes", [mat("grape_a", (.075, .012, .028), .24, vary=.35, scale=22., coat=.35, gild=g, sss=.15), mat("grape_b", (.13, .022, .025), .26, vary=.35, scale=20., coat=.3, gild=g, sss=.15), mat("grape_stem", (.16, .10, .035), .7, gild=g), mat("grape_leaf", (.085, .13, .025), .6, vary=.3, scale=18., bump=.3, gild=g)], c, 70); g = G["bread"]
    def crust(p):
        x, y, z = p; cut = sum(math.exp(-((x + .35 * y - q) / .0085) ** 2) for q in (-.10, -.035, .03, .095)) if z > .02 and abs(y) < .062 else 0; rise = sum(math.exp(-((x + .35 * y - q - .017) / .010) ** 2) for q in (-.10, -.035, .03, .095)) if z > .02 and abs(y) < .062 else 0; return (x, y, z * (1 + .05 * _noise2(x * 26, y * 26, 3)) - .013 * cut + .006 * rise if z > -.045 else -.045)
    M = kit.Mesh(); superball(M, (.03, .10, T + .058), (.36, .185, .15), .78, .85, 160, 56, 0, crust, rot=Matrix.Rotation(-.22, 3, "Z").to_euler()); m, n = kit._start("crust"); q = n("ShaderNodeNewGeometry"); a = n("ShaderNodeTexNoise", Vector=q.outputs["Position"], Scale=30., Detail=6., Roughness=.7).outputs[0]; h = n("ShaderNodeMapRange", i0=n("ShaderNodeSeparateXYZ", i0=q.outputs["Normal"]).outputs[2], i1=-.1, i2=.95).outputs[0]; pt = n("ShaderNodeMapRange", i0=q.outputs["Pointiness"], i1=.50, i2=.44).outputs[0]
    col = n.mix(h, (.52, .27, .09, 1), (.27, .085, .018, 1)); col = n.mix(n.ramp(a, .52, .72), col, (.70, .50, .27, 1)); col = n.mix(pt, col, (.78, .56, .30, 1)); bp = n("ShaderNodeBump", Strength=.55, Distance=.004, Height=a).outputs[0]; n("ShaderNodeOutputMaterial", Surface=g.wrap(n, n("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=.62, Normal=bp).outputs[0], bp)); done(M, "bread", [m], c, 80); g = G["cup"]
    M = kit.Mesh(); cx, cy = .395, -.09; M.lathe([(0, 0), (.052, 0), (.055, .006), (.048, .012), (.022, .020), (.012, .034), (.010, .055), (.018, .066), (.020, .074), (.011, .084), (.012, .096), (.030, .110), (.050, .135), (.058, .170), (.056, .205), (.053, .226), (.0545, .230), (.051, .229), (.0532, .2145), (.0525, .2105)], 64, "Z", (cx, cy, T + .001), 0); M.lathe([(0, .2145), (.0532, .2145)], 64, "Z", (cx, cy, T + .001), 1); torus(M, (cx, cy, T + .152), .0565, .0022, 48, 6, 0); pwc = pw("pewter_cup", g); g.rough = (.42, .50); done(M, "cup", [pwc, mat("wine", (.20, .006, .018), .05, coat=1., gild=g)], c, 60)
    M = kit.Mesh(); hx, hy = .74, .74                    # chair, seat z .50, turned a little to the table
    S = Matrix.Translation((hx, hy, 0)) @ Matrix.Rotation(-.30, 4, "Z"); q = lambda *p: S @ V(p); eu = Matrix.Rotation(-.30, 3, "Z").to_euler(); rbox(M, q(0, 0, .60), (.46, .44, .04), .014, 2, 0, eu)
    for x in (-.20, .20): tube(M, [q(x, -.19, 0), q(x, -.19, .60)], .021, 12, 0); tube(M, [q(x, .19, 0), q(x, .19, .60), q(x, .22, .95), q(x, .245, 1.24)], .021, 12, 0); ball(M, q(x, .247, 1.26), .029, 14, 8, 0); tube(M, [q(x, -.19, .25), q(x, .19, .25)], .012, 8, 0)
    for z, y in ((.80, .207), (.97, .222), (1.14, .237)): rbox(M, q(0, y, z), (.39, .018, .075), .007, 2, 0, eu)
    for y, z in ((-.19, .32), (.19, .32)): tube(M, [q(-.2, y, z), q(.2, y, z)], .012, 8, 0)
    done(M, "chair", [mat("chair_oak", (.11, .050, .022), .42, vary=.4, scale=8., coat=.2)], c); g = G["doll"]; M = kit.Mesh(); z0 = .622; D = lambda x, y, z: q(x, y + .05, z0 + z)     # rag doll, 0.46 m, sits on the chair
    CL, DR, HA, IN, AP = range(5); dv = Matrix.Rotation(-.30, 3, "Z"); superball(M, D(0, 0, .115), (.125, .10, .22), .8, .9, 24, 14, CL, rot=eu); superball(M, D(.012, -.012, .285), (.150, .130, .155), .92, .95, 32, 20, CL, rot=Matrix.Rotation(.14, 3, "Y").to_euler())
    rows = [[D(math.cos(a) * (.058 + .085 * u ** 1.2) * (1 + .07 * u * math.sin(a * 9)), math.sin(a) * (.050 + .070 * u ** 1.2) * (1 + .07 * u * math.sin(a * 9)) - .03 * u, .205 - .185 * u) for a in np.linspace(0, 2 * PI, 61)[:-1]] for u in np.linspace(0, 1, 10)]; grid(M, rows, DR, loop=True); torus(M, D(0, 0, .207), .050, .012, 28, 8, AP)
    for s in (1, -1):
        tube(M, [D(s * .045, -.03, .045), D(s * .055, -.13, .052), D(s * .062, -.225, .035), D(s * .066, -.262, -.05), D(s * .068, -.268, -.125)], lambda u: .026 - .004 * math.sin(u * 6), 14, CL); superball(M, D(s * .068, -.288, -.140), (.050, .080, .045), n=16, m=10, mat=HA, rot=eu); superball(M, D(s * .068, -.268, -.112), (.062, .062, .030), n=16, m=8, mat=AP)
        tube(M, [D(s * .055, 0, .190), D(s * .105, -.02, .150), D(s * .122, -.055, .090), D(s * .112, -.095, .050)], lambda u: .021 - .003 * u, 14, CL); superball(M, D(s * .110, -.105, .043), (.046, .050, .042), n=16, m=10, mat=CL); superball(M, D(s * .070, -.006, .180), (.072, .065, .060), n=18, m=10, mat=DR); ball(M, D(.012 + s * .030, -.076, .297), .0085, 14, 8, IN)
        for k_ in range(3): x = .012 + s * (.074 + .009 * k_); tube(M, [D(x, .007 * (k_ % 2), .30 - .004 * k_), D(x + s * .022, -.005 + .008 * k_, .245), D(x + s * .018, -.01, .185 + .01 * k_), D(x + s * .024, -.012, .15)], lambda u: .0105 - .002 * u, 8, HA)
        torus(M, D(.012 + s * .099, -.004, .205), .011, .005, 14, 6, AP)
    for i in range(30): a = -1.5 + 3. * i / 29; x = .012 + .074 * math.sin(a); tube(M, [D(.012 + .010 * math.sin(a), -.03, .380), D(x * .75 + .003, -.076 + .012 * abs(math.sin(a)), .344 - .018 * abs(math.sin(a))), D(x * 1.03, -.068 + .035 * abs(math.sin(a)), .315 - .02 * abs(math.sin(a)))], .0062, 6, HA)
    superball(M, D(.012, .002, .311), (.168, .142, .150), n=28, m=16, mat=HA, rot=eu); tube(M, [D(.012 + .020 * math.cos(a), -.0765 + .004 * abs(math.cos(a)), .262 - .008 * math.sin(a)) for a in np.linspace(.35, PI - .35, 9)], .0021, 6, IN)
    done(M, "doll", [mat("doll_linen", (.66, .52, .36), .92, tex="rough_linen", tex_size=.10, sheen=.3, gild=g), mat("doll_dress", (.30, .055, .035), .92, tex="caban", tex_size=.12, sheen=.4, gild=g), mat("doll_hair", (.42, .20, .055), .9, bump=.5, scale=90., dist=.002, gild=g), mat("doll_ink", (.018, .014, .012), .4, gild=g), mat("doll_ribbon", (.72, .60, .40), .85, gild=g)], c, 60)
    M = kit.Mesh(); grid(M, [[(x, 2.4, z) for z in (-.5, 4)] for x in (-5, 5)]); grid(M, [[(x, y, 0) for y in (-4, 2.6)] for x in (-5, 5)], 1); done(M, "room", [mat("m_wall", (.062, .060, .050), .9, vary=.35, scale=1.1, bump=.15), mat("m_floor", (.05, .035, .022), .5, vary=.3, scale=2.)], c)
    area(c, (-2.1, -.35, 2.05), (.05, .05, .80), 82, (.55, .85), (1., .92, .78)); area(c, (2.2, 1.6, 1.9), (.6, .6, .95), 9, (.4, .9), (1., .60, .32), shadow=False); area(c, (-1.2, .9, 2.0), (.74, .74, .85), 16, (.4, .4), (1., .82, .58), shadow=False); return NS(exp=.22, gild=G, grade=dict(bloom=.22, threshold=1.4, gain=(1.02, 1., .98), saturation=1.08, vignette=.50, lift=(1., .998, .995)))


class TouchHand:
    """A king's right hand (build_cast hand, real fingers) in a wide sleeve. keys = [(frame, fingertip point, direction of the hand, palm normal, bend 0..1)]; the tip of the first finger is ON the point at that frame, eased between.
    elbow = where the forearm comes from (it leaves the picture there)."""
    def __init__(s, c, keys, elbow, grip="point", seed=1):
        import build_cast as C; s.C, s.keys, s.elbow, s.grip = C, keys, np.array(elbow, float), grip; s.sk = np.array(C.face("envoy" if "envoy" in C.FACES else "guard")["skin"]); s.ob, s.nv = C._object("king_hand", c, s.fig(1, True)); C._live.append(s); s.update(1)
        for m, col, rg, me in (("king_cloth", (.075, .0055, .012), .60, 0.), ("king_trim", (.95, .58, .17), .24, 1.)):
            m_ = bpy.data.materials.get(m) or mat(m, col, rg, metal=me, sheen=.06 * (1 - me), vary=.15, scale=60., bump=.2, dist=.002); s.ob.data.materials.append(m_)
        n = len(s.ob.data.materials); s.ob.data.polygons.foreach_set("material_index", s.mi_real(n)); s.ob.data.update()
    def mi_real(s, n): return np.array([n - 2 if t == 1 else n - 1 if t == 2 else m for t, m in zip(s.tag, s.mat0)], np.int32)
    def pose(s, f):
        K = s.keys
        if f <= K[0][0]: a = b = K[0]; u = 0.
        elif f >= K[-1][0]: a = b = K[-1]; u = 0.
        else: a, b = next((p, q) for p, q in zip(K, K[1:]) if f <= q[0]); u = sstep(a[0], b[0], f)
        mix = lambda i: np.array(a[i], float) * (1 - u) + np.array(b[i], float) * u; t = f / FPS; s.el = mix(5) if len(a) > 5 and len(b) > 5 else s.elbow; p = mix(1) + (.0006 * math.sin(t * 2.1), .0005 * math.sin(t * 1.7), .0006 * math.sin(t * 2.6)); return p, mix(2), mix(3), a[4] * (1 - u) + b[4] * u
    def fig(s, f, topo=False):
        C = s.C; tip, D, N, bend = s.pose(f); D = C.unit(D); N = C.unit(N - D * (N @ D)); g = C.GRIPS["point"] * .55 + C.GRIPS["relax"] * .45; g[0:3] = (8 + 12 * bend, 10 + 10 * bend, 6 + 6 * bend); w = np.zeros(3)
        for _ in range(2):                              # find the fingertip of this pose, then move the wrist so that it lies on the point
            F = C.HFig(1., topo, 2); C.hand(F, w, D, N, -1, g, s.sk, 1.05, 11); P = np.concatenate(F.v); fw = D + N * .25; i = int(np.argmax(P @ fw)); w = w + tip - P[i]
        F = C.HFig(1., topo, 2); C.hand(F, w, D, N, -1, g, s.sk, 1.05, 11); n1 = len(F.f); X0 = C.unit(np.cross(D, N)); el = s.el; ax = C.unit(w - el); mid = C.unit(ax * .75 + D * .25)
        F.loft([w - D * .02, w - D * .05, w - mid * .09, w - ax * .125], X0, np.cross(D, X0), (.0265, .028, .029, .029), (.0215, .0235, .027, .027), 22, col=s.sk, mat=C.SKIN); n2 = len(F.f); L = float(np.linalg.norm(w - el)); up = np.array((0, 0, 1.)); X = C.unit(np.cross(ax, up)); Y = np.cross(X, ax); sag = lambda q: up * (-.030 * math.sin(PI * min(1, q / L)))
        qs = (.092, .088, .084, .092, .13, .19, .27, .37, .50, L); rx = np.array((.041, .047, .0555, .057, .058, .060, .062, .064, .066, .070)); C1 = [w - ax * q + sag(q) - Y * .006 for q in qs]; F.loft(C1, X, Y, rx, rx * np.array((.88, .9, .92, .95, .98, 1, 1, 1, 1, 1)), 44, rip=(np.array((0, 0, .02, .05, .10, .13, .12, .13, .12, .08)), 4, np.array((0, .2, .5, .9, 1.7, 2.9, 4.0, 5.3, 6.6, 9.))), caps=(False, True)); n3 = len(F.f)
        qs = (.0915, .088, .0855, .100, .112, .1145); F.loft([w - ax * q + sag(q) - Y * .006 for q in qs], X, Y, np.array((.050, .0595, .0625, .0645, .0645, .061)), np.array((.050, .0595, .0625, .0645, .0645, .061)) * .93, 44, caps=(False, False))
        if topo: s.mat0 = [0] * len(F.f) if not len(F.mat) else list(F.mat); s.tag = [0] * n2 + [1] * (n3 - n2) + [2] * (len(F.f) - n3)
        return F
    def update(s, f): s.ob.data.attributes["position"].data.foreach_set("vector", np.concatenate(s.fig(f).v).astype(np.float32).ravel()); s.ob.data.update()


# ================================================================== views for the sheet, the tests and as examples
def _harbor_burn(c, others=True):
    h = harbor(c); b = Boat(c, "red", burnt=True); b.run(lagoon_path(), f0=1, speed=11., start=lagoon_path().L + 5.); b.burn(); T = circle_targets(c); boat_hits(b, T, 700); b2 = None
    if others:
        for i, (q, ln, st) in enumerate((("yellow", -4., 92.), ("teal", 1., 84.), ("white", 5., 76.))): Boat(c, q).run(race_path(ln), 1, 12., st, spray=.7)
    return h, b
def v_hero(c): h, b = _harbor_burn(c); p = LAGOON; kit.camera((p.x - 15.2, p.y + 9.2, 4.6), (p.x - 2.6, p.y - .4, 1.55), 28); return h
def v_harbor(c):
    h = harbor(c)
    for q, ln, st in (("red", 4., 8.5), ("yellow", 0., 10.5), ("teal", -4., 7.5), ("white", 8., 6.), ("orange", -8., 9.5)): Boat(c, q).run(race_path(ln), 1, 13., st)
    for x, y in ((-46, 5), (-34, -2), (-22, 4)): Target(c, (x, y))
    kit.camera((-78.5, -9.5, 2.9), (-52, 3.2, 1.7), 26); return h
def v_boat(c):
    h = harbor(c, town=True); b = Boat(c, "red").run(race_path(0.), 1, 11., 40.); p = b.at(20); kit.camera(p + V((5.2, 4.4, 1.55)), p + V((.12, 0, .38)), 50); dof(p, 5.6); return h
def v_floor(c):
    h = test_floor(c); Crawler(c, "table", (-3.4, -3.2), .25).walk(.55); Crawler(c, "bug", (.6, -3.9), 2.5, 1.1).walk(.45); Crawler(c, "dragger", (-3.8, 1.6), -.35).walk(.5); t = Tower(c, (-1.2, -.3)); t.fall(10); print("IMPACT", t.impact); kit.camera((2.2, -12.5, 2.0), (1.4, 0, 2.05), 30); return h
def v_impact(c): h = v_floor(c); kit.camera((5.4, -8.2, 1.5), (2.4, 0, .75), 32); return h
def v_molecules(c): h = molecules(c); kit.camera((-.35, -4.3, 1.30), (0.05, 0, 1.80), 42); dof((0, 0, 1.65), 2.8); fx.reflections(.2); return h
def v_ward(c): h = ward(c); kit.camera((-.55, .5, 1.55), (.35, 16, 1.05), 26); fx.reflections(.25); return h
def v_clip(c): h = clip_macro(c); kit.camera((-1.25, -2.15, 1.25), (.03, -.02, .03), 55); dof((-.18, -.22, .06), 1.0); fx.reflections(.25); return h
def v_field(c): h = horizon(c); kit.camera((-1.1, -4.3, 2.3), (1.6, 14, 3.5), 24); return h
def v_house(c): h = house(c); h.tide(1, 200, 5., .3); kit.camera((-7.6, -13.4, 1.55), (1.2, 2.0, 2.75), 30); return h
def v_pods(c): h = pods(c); kit.camera((-.75, .2, 2.15), (.14, 9, .72), 31); fx.reflections(.25); return h
def v_midas(c):
    h = midas(c); h.gild["grapes"].spread(1, 60); h.gild["bread"].spread(45, 130); h.gild["cup"].spread(110, 180); h.gild["doll"].spread(170, 260); TouchHand(c, [(1, (-.5, -.2, 1.10), (.8, .28, -.4), (0, 0, -1), .4), (80, surface("bread", (-.04, .06)), (.80, .28, -.53), (0, 0, -1), .15)], (-1.0, -.42, 1.40)); kit.camera((-.10, -1.30, 1.72), (.10, .10, .87), 40); dof((0, -.02, .88), 5.6); fx.reflections(.35); return h
def v_doll(c): h = midas(c); h.gild["doll"].spread(1, 90); kit.camera((.30, -.62, 1.10), (.70, .70, .83), 50); dof((.70, .62, .85), 3.2); fx.reflections(.35); return h
VIEWS = dict(hero=(v_hero, 54), harbor=(v_harbor, 12), boat=(v_boat, 20), floor=(v_floor, 88), impact=(v_impact, 0), molecules=(v_molecules, 30), ward=(v_ward, 1), clip=(v_clip, 1), field=(v_field, 1), house=(v_house, 200), pods=(v_pods, 1), midas=(v_midas, 88), doll=(v_doll, 44))


def main():
    import shotlib; mode, names, *rest = sys.argv[sys.argv.index("--") + 1:]; ee = shotlib._eevee; os.makedirs(os.path.join(kit.EP, "review", "world"), exist_ok=True)
    for v in names.split(","):
        fn, f = VIEWS[v]; shotlib._eevee = ee; kit.reset(); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, 900; h = fn(kit.collection("shot")); f = int(rest[0]) if rest else f; fx.finish(**h.grade)
        if v in ("hero", "harbor", "boat"): fx.reflections(.3)
        shotlib._eevee()
        if v == "impact" and not rest: f = 134
        sc.frame_set(f); print("VIEW", v, "frame", f)
        if mode == "save": d = os.path.join(kit.EP, "out", "qa"); os.makedirs(d, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, v + ".blend"))
        elif mode == "time": sc.frame_set(f - 1); kit.render(f"world/{v}_1080", 1920, 1080, 12, h.exp); sc.frame_set(f); print("SECOND FRAME (no shader compile):"); kit.render(f"world/{v}_1080", 1920, 1080, 12, h.exp)
        else: kit.render(f"world/{v}" + (f"_{f:04d}" if rest else ""), 960, 540, 12, h.exp)
if __name__ == "__main__": main()
