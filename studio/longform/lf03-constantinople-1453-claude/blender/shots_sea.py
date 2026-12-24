"""LF03 "sea" shots: s29 the boom, s30 the sea fight of 20 April, s34 the failed fire attack, s36 the twelve men.
Run as in shotlib.py. Sources: sources.md R22-R24, R29, R30.

WATER COST. build_ships' sea shader evaluates about 40 octaves of 4D noise per pixel: 6-8 s of a 9 s 1080p frame (measured).
fast_sea() keeps the same mesh and the same moving waves (still displaced in the vertex shader, so wakes line up) but reads
the ripples and foam from one tiling texture scrolled twice. The reflections themselves are nearly free.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random
import numpy as np
import shotlib
from shotlib import *
import build_ships as B
import build_rowers as RW
R = math.radians


# ------------------------------------------------------------------ settings that must survive shotlib's own _eevee()
_base_eevee = shotlib._eevee
def _eevee_water():
    """shotlib sets trace_max_roughness = 0 after the shot is built, which switches the water reflections off."""
    _base_eevee(); B.water_reflections()
shotlib._eevee = _eevee_water


# ------------------------------------------------------------------ water
def _tile(name, n, seed, chans):
    """Tiling texture from random spectra, made once per run (it repeats without a seam). chans(field, rng) -> 4 arrays about 0..1."""
    im = bpy.data.images.get(name)
    if im: return im
    rng = np.random.default_rng(seed); k = np.fft.fftfreq(n) * n; kx, ky = np.meshgrid(k, k); kk = np.hypot(kx, ky); kk[0, 0] = 1
    def field(p, lo, hi, aniso=0.):
        amp = kk ** -p * np.exp(-(lo / kk) ** 2 - (kk / hi) ** 2) * (1 - aniso + aniso * (kx / kk) ** 2); amp[0, 0] = 0
        return np.fft.fft2(rng.normal(size=(n, n))) * amp
    px = np.stack(chans(field, kx, ky), -1).astype(np.float32)
    im = bpy.data.images.new(name, n, n, alpha=True, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im


_inv = lambda F: np.fft.ifft2(F).real
_unit = lambda a: (a - a.mean()) / a.std()


def _ripples():                      # RG = slope, B = height, A = foam noise
    def ch(field, kx, ky):
        H = field(1.9, 5, 170, .55); s = _inv(H).std(); gx, gy = (_inv(H * 1j * q) / s for q in (kx, ky)); g = 3.2 * math.hypot(gx.std(), gy.std())
        return [(gx / g * .5 + .5).clip(0, 1), (gy / g * .5 + .5).clip(0, 1), (_unit(_inv(H)) / 6 + .5).clip(0, 1), (_unit(_inv(field(1.35, 4, 260))) / 6 + .5).clip(0, 1)]
    return _tile("ripple", 1024, 4, ch)


def _waves():                        # R = long, G = short waves with sharp crests and round troughs, both zero mean, about +-1
    def ch(field, kx, ky):
        a = _unit(_inv(field(1.2, 4, 11, .75))); b = _unit(_inv(field(1.0, 9, 26, .5))); c = _unit(np.exp(.42 * a)); d = _unit(np.exp(.36 * b)); return [c, d, a * 0, a * 0 + 1]
    return _tile("waves", 512, 9, ch)


def _tap(n, img, P, T, size, rot, vx, vy):
    sh = n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", T, vx / size), Y=n.math("MULTIPLY", T, vy / size)).outputs[0]
    mp = n("ShaderNodeMapping", Vector=P, Rotation=(0, 0, rot), Scale=(1 / size, 1 / size, 0)).outputs[0]
    t = n("ShaderNodeTexImage", Vector=n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=mp, i1=sh).outputs[0], props={"image": img})
    return n("ShaderNodeSeparateXYZ", Vector=t.outputs[0]), t.outputs[1]


def _wave_nodes(n, chop):
    """Replaces build_ships._wave_nodes in this process, so that sea and wakes keep riding the same waves (drift in m/s)."""
    pos = n("ShaderNodeNewGeometry").outputs["Position"]; t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30"; T = t.outputs[0]
    a, _ = _tap(n, _waves(), pos, T, 173., .45, 1.5, .4); b, _ = _tap(n, _waves(), pos, T, 61., .95, 1.1, -.35); c, _ = _tap(n, _waves(), pos, T, 47., -.5, .8, .5)
    h = n.math("ADD", n.math("MULTIPLY", a.outputs[0], .30 * chop), n.math("ADD", n.math("MULTIPLY", b.outputs[1], .20 * chop), n.math("MULTIPLY", c.outputs[1], .16 * chop)))
    return h, h, h, T, pos
B._wave_nodes = _wave_nodes


def fast_sea(c, chop=.35, foam=.3, deep=(.006, .030, .040), shallow=(.016, .068, .074), ripple=1., rough=.08, name="sea", shore=None, **kw):
    """shore: (axis 0 x / 1 y, coordinate of the waterline, +-1 direction of the open water) adds a lace of surf there."""
    ob = B.build_sea(c, name=name, chop=chop, foam=foam, **kw); m, n = kit._start("fastsea_" + name)
    h, _, _, T, _ = _wave_nodes(n, chop); G = n("ShaderNodeNewGeometry"); P = G.outputs["Position"]; xyz = n("ShaderNodeSeparateXYZ", Vector=P); z = xyz.outputs[2]
    dist = n("ShaderNodeCameraData").outputs["View Distance"]; im = _ripples()
    a, fa = _tap(n, im, P, T, 13., .3, .45, .15); b, fb = _tap(n, im, P, T, 7.1, 1.45, -.33, .2); d, _ = _tap(n, im, P, T, 57., .8, .6, .2)
    near = n("ShaderNodeMapRange", i0=dist, i1=15., i2=300., i3=1., i4=.10).outputs[0]; far = n("ShaderNodeMapRange", i0=dist, i1=80., i2=1500., i3=1., i4=.30).outputs[0]
    def slope(i):
        s = n.math("ADD", n.math("SUBTRACT", a.outputs[i], .5), n.math("SUBTRACT", b.outputs[i], .5))
        return n.math("ADD", n.math("MULTIPLY", s, n.math("MULTIPLY", near, .42 * ripple)), n.math("MULTIPLY", n.math("SUBTRACT", d.outputs[i], .5), n.math("MULTIPLY", far, .42 * ripple)))
    nv = n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=G.outputs["Normal"], i1=n("ShaderNodeCombineXYZ", X=slope(0), Y=slope(1)).outputs[0]).outputs[0]
    nv = n("ShaderNodeVectorMath", props={"operation": "NORMALIZE"}, i0=nv).outputs[0]
    col = n.mix(n.ramp(z, -.5 * chop, 1.0 * chop), kit._rgba(deep), kit._rgba(shallow)); ro = n("ShaderNodeMapRange", i0=dist, i1=20., i2=700., i3=rough, i4=rough + .22).outputs[0]
    fn = n.math("MULTIPLY", n.math("ADD", fa, fb), .5); fm = None
    if foam > 0: fm = n.math("MULTIPLY", n.ramp(z, (1.15 - .5 * foam) * chop, (1.75 - .5 * foam) * chop), n.ramp(fn, .50, .60), True)
    if shore:
        ax, at, sg = shore; w = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", xyz.outputs[ax], at), sg), n.math("MULTIPLY", z, -5.))
        lace = n.math("MULTIPLY", n.ramp(w, 4.2, .3), n.ramp(fn, .47, .56), True); lace = n.math("MAXIMUM", lace, n.math("MULTIPLY", n.ramp(w, 1.1, .2), n.ramp(fn, .36, .46), True)); fm = lace if fm is None else n.math("MAXIMUM", fm, lace)
    if fm is not None: col = n.mix(fm, col, (.60, .63, .62, 1)); ro = n.math("ADD", ro, n.math("MULTIPLY", fm, .6), True)
    bs = n("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=ro, IOR=1.333, Normal=nv)
    n("ShaderNodeOutputMaterial", Surface=B._surface(m, n, bs.outputs[0]), Displacement=n("ShaderNodeDisplacement", Height=h, Midlevel=0., Scale=1.).outputs[0])
    m.displacement_method = "DISPLACEMENT"; ob.data.materials[0] = m; return ob


def night_haze():
    """kit's haze is a daylight colour: at night it turns the far shore white. Call before any material is made (one shot = one process)."""
    kit.HAZE = (.020, .032, .062)


NIGHT = dict(deep=(.004, .010, .018), shallow=(.010, .026, .036), foam=0)


# ------------------------------------------------------------------ small tools
def lin(o):
    for fc in B._fcurves(o.animation_data.action):
        for k in fc.keyframe_points: k.interpolation = "LINEAR"


def sail_to(root, a, b, F, heading, draft, seed=0, amp=.08, roll=.015):
    """Bob plus an even run from a to b (x, y) over the shot."""
    B.float_at(root, a[0], a[1], heading, draft, amp, roll, seed)
    for f, p in ((1, a), (F, b)):
        for i in (0, 1): root.location[i] = p[i]; root.keyframe_insert("location", index=i, frame=f)
    lin(root); return root


S.FRAMES["stand"] = 72                                   # an idle man with nothing in his hands
_held0, _pose0 = S.held, S.pose
S.held = lambda kind, v, act: (None, None) if act == "stand" else _held0(kind, v, act)
S.pose = lambda kind, v, act, f: _pose0(kind, v, "idle" if act == "stand" else act, f)


def men(c, kind, act, pts, parent=None, start=1, lod=1, seed=0, variants=(0, 1), loop=True, phase=None):
    """Men that stay on their spot (on a deck: parent = ship root). pts: (x, y, z, heading in degrees)."""
    rnd = random.Random(seed); o = RW._emit(c, kind, act, [(x, y, z, R(h), False) for x, y, z, h in pts], start, lod, seed, variants, f"men_{act}_{seed}", parent)
    for d in o.data.attributes["phase"].data: d.value = float(rnd.randrange(S.FRAMES[act]) if phase is None else rnd.randrange(phase + 1))
    if not loop: o.modifiers[0].node_group = S._nodes(o.name + "_once", S._poses(kind, act, lod, tuple(variants)), S.FRAMES[act], False, 0., start, None, None, 0., False)
    return o


FORE = lambda x: 9.35 + .07 * (x - 9)                    # deck heights of the round ship, from build_ships._round_hull
POOP = lambda x: 11.0 - .05 * (x + 9)
STEP = .55                                               # men stand on a fighting step behind the breastwork (assumed), or only their caps would show


_hull0 = B._round_hull
def _round_hull(coll, lod):
    """The bow anchors of build_ships hang about a metre clear of the hull; move them in against the planking (in this process only)."""
    o = _hull0(coll, lod)
    if lod == 0:
        H = B.ROUND; hw = lambda x, z: H.p(max(0, min(1, B.r_t(x))), H.q_at(max(0, min(1, B.r_t(x))), z)).y; gap = 3.4 - hw(11., 7.) - .12; n = 0
        for v in o.data.vertices:
            x, y, z = v.co
            if 9.8 < x < 12.1 and 3.9 < z < 7.45 and abs(y) > hw(x, z) + .30: v.co.y = y - math.copysign(gap, y); n += 1
        print("anchor vertices moved", n, "by", round(gap, 2))
    return o
B._round_hull = _round_hull


def round_crew(c, ship, act="stand", lod=1, seed=0, n=(5, 7), side=0, kind="genoese"):
    """Men on the two castles. side: +1 / -1 all face port / starboard, 0 all round."""
    r = random.Random(seed); P = []
    for k in range(n[0] + n[1]):
        fo = k < n[0]; x = r.uniform(9.2, 12.6) if fo else r.uniform(-15.6, -9.8); s = side or (1 if k % 2 else -1); w = (2.75 - .19 * (x - 9)) if fo else (2.9 + .10 * (x + 10))
        P.append((x, s * (w - .55 - r.random() * .5), (FORE(x) if fo else POOP(x)) + STEP, 90 * s + r.uniform(-25, 25)))
    return men(c, kind, act, P, ship, 1, lod, seed, (0, 2) if kind == "genoese" else (0, 1))


def ground_strip(c, fn, x0, x1, y0, y1, step, name="shore", mat=None):
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    me = bpy.data.meshes.new(name); me.from_pydata([(x0 + i * step, y0 + j * step, fn(x0 + i * step, y0 + j * step)) for j in range(ny) for i in range(nx)], [], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)])
    me.shade_smooth(); me.materials.append(mat or kit.mat_ground("sand", (.16, .13, .075), (.27, .205, .125), .42)); o = bpy.data.objects.new(name, me); c.objects.link(o); return o


def town(c, loc, face, half=260., deep=170., rise=.17, lit=0., seed=1, tower=False, dome=False, dome_x=60, wall=True, n=240, step=9.):
    """A walled waterfront: quay, sea wall with towers, houses climbing a hill. Form assumed; it only stands in the background.
    loc = point on the waterline, face = direction (degrees) in which the town looks over the water. lit = share of lit windows."""
    r = random.Random(seed); M = kit.Mesh(); ST, PLA, PLB, ROOF, DARK, WIN, QUAY = range(7); hill = lambda x, y: 2.2 + rise * max(0, y - 9) * (1 + .22 * math.sin(x * .021 + seed)) - .00022 * max(0, y - 9) ** 2
    M.box(-half, half, 0, 9, -3, 1.5, QUAY)
    if wall:                                                       # single sea wall with square towers
        M.box(-half, half, 9, 11.2, 0, 9.5, ST)
        for i in range(int(half * 2 / 2.4)): x = -half + 2.4 * i; M.box(x, x + 1.4, 9, 9.7, 9.5, 11., ST)
        for i in range(int(half * 2 / 52) + 1):
            x = -half + 52 * i + r.uniform(-5, 5); M.box(x - 4.4, x + 4.4, 5.6, 13, 0, 14.5, ST)
            for k in range(4): M.box(x - 4.4 + 2.33 * k, x - 4.4 + 2.33 * k + 1.5, 5.6, 6.3, 14.5, 16., ST)
    for _ in range(n):
        x, y = r.uniform(-half, half), 16 + (deep - 16) * r.random() ** .8; w, d, h = r.uniform(5.5, 10), r.uniform(5, 8), r.choice((4.2, 6.2, 6.8, 8.8)); z = hill(x, y); m = r.choice((PLA, PLA, PLB, ST)); u = r.uniform(1.3, 2.1)
        M.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - 3, z + h, m); e = .35
        a, b, p, q = x - w / 2 - e, x + w / 2 + e, y - d / 2 - e, y + d / 2 + e; M.face([(a, p, z + h), (b, p, z + h), (b, y, z + h + u), (a, y, z + h + u)], ROOF); M.face([(b, q, z + h), (a, q, z + h), (a, y, z + h + u), (b, y, z + h + u)], ROOF)
        for s in (a + e, b - e): M.face([(s, p + e, z + h), (s, q - e, z + h), (s, y, z + h + u)], m)
        for fl in range(int(h / 2.6)):
            for k in range(int(w / 2.2)):
                wx = x - w / 2 + 1.2 + 2.2 * k; wz = z + 1. + 2.6 * fl; M.face([(wx - .32, y - d / 2 - .04, wz), (wx + .32, y - d / 2 - .04, wz), (wx + .32, y - d / 2 - .04, wz + 1.1), (wx - .32, y - d / 2 - .04, wz + 1.1)], WIN if r.random() < lit else DARK)
    if tower:                                                      # the great round tower at the top of Galata; its 1453 cap is not known, cone assumed
        z = hill(0, deep * .8); M.lathe([(7.6, z - 6), (7.4, z + 33), (8.3, z + 34), (8.3, z + 37), (7., z + 37), (0, z + 47)], 28, "Z", (0, deep * .8, 0), ST)
        for k in range(9): a = -PI_ * (k + .5) / 9; X = 7.5 * math.cos(a), deep * .8 + 7.5 * math.sin(a); M.box(X[0] - .35, X[0] + .35, X[1] - .35, X[1] + .2, z + 26, z + 28, WIN if k in (3, 5) and lit else DARK)
    if dome:                                                       # a great domed church on the skyline
        X = dome_x; z = hill(X, deep * .85); y = deep * .85; M.box(X - 32, X + 32, y - 32, y + 32, z - 8, z + 22, PLB); M.box(X - 18, X + 18, y - 18, y + 18, z + 22, z + 34, PLB); M.lathe([(17, z + 33), (17, z + 38), (15.6, z + 44), (11, z + 50), (5, z + 53), (0, z + 54)], 32, "Z", (X, y, 0), 8)
        for s in (-1, 1): M.lathe([(16, z + 20), (15, z + 26), (10, z + 31), (0, z + 34)], 28, "Z", (X + s * 20, y, 0), 8)
    nx, ny = int(half * 2.6 / step), int(deep * 1.7 / step)
    hz = lambda i, j: (-half * 1.3 + i * step, 9 + j * step, hill(-half * 1.3 + i * step, 9 + j * step) - .3 - (max(0, abs(-half * 1.3 + i * step) - half) * .10))
    for i in range(nx):
        for j in range(ny): M.face([hz(i, j), hz(i + 1, j), hz(i + 1, j + 1), hz(i, j + 1)], 7)
    win = bpy.data.materials.new("town_window"); win.use_nodes = True; win.node_tree.nodes.clear(); k = kit._N(win); k("ShaderNodeOutputMaterial", Surface=k("ShaderNodeEmission", Color=(1., .47, .13, 1), Strength=5.).outputs[0])
    ms = [kit.mat_masonry("town_wall", (.42, .37, .29), weather=.7), kit.mat_plain("town_plaster", (.46, .39, .29), .95, .3, .6), kit.mat_plain("town_plaster2", (.36, .27, .19), .95, .3, .6), kit.mat_plain("town_tile", (.27, .10, .055), .9, .4, 1.2),
          kit.mat_plain("town_dark", (.025, .02, .018), .9), win, kit.mat_masonry("town_quay", (.36, .32, .26), band_every=0, course=.5, block=1.1), kit.mat_ground("town_hill", (.10, .11, .045), (.20, .15, .09), .5), kit.mat_plain("town_lead", (.17, .19, .21), .7, .25, .4)]
    o = M.obj("town", ms, c, merge=False); o.location = loc; o.rotation_euler.z = R(face + 90); return o


PI_ = math.pi


def waving_flag(c, L, h, mat, parent=None, loc=(0, 0, 0), rot=0., waves=1.3, speed=5.5, name="flag"):
    """Cloth flying towards -X from its hoist. Two shape keys a quarter wave apart, driven by sine and cosine, make a travelling wave."""
    nx, nz = 24, 10; V_, Fc = [], []; amp = lambda u: .085 * L * u ** .8
    def co(q): return [(-L * i / nx * .97, amp(i / nx) * (math.sin(2 * PI_ * waves * i / nx + .5 * j / nz) if q == 1 else math.cos(2 * PI_ * waves * i / nx + .5 * j / nz) if q == 2 else 0), h * (j / nz - .5) - .10 * L * (i / nx) ** 1.7) for i in range(nx + 1) for j in range(nz + 1)]
    Fc = [(i * (nz + 1) + j, i * (nz + 1) + j + 1, (i + 1) * (nz + 1) + j + 1, (i + 1) * (nz + 1) + j) for i in range(nx) for j in range(nz)]
    me = bpy.data.meshes.new(name); me.from_pydata(co(0), [], Fc); uv = me.uv_layers.new(name="UVMap"); base = co(0)
    for l in me.loops: p = base[l.vertex_index]; uv.data[l.index].uv = (p[0], p[2])
    me.shade_smooth(); me.materials.append(mat); o = bpy.data.objects.new(name, me); c.objects.link(o); o.parent = parent; o.location = loc; o.rotation_euler.z = rot; o.shape_key_add(name="Basis")
    for q, fn in ((1, "cos"), (2, "sin")):
        k = o.shape_key_add(name=fn); k.slider_min = -1.; k.data.foreach_set("co", [x for p in co(q) for x in p])
        k.driver_add("value").driver.expression = f"{'-' if fn == 'sin' else ''}{fn}(frame/30*{speed})"
    return o


def glow(c, loc, energy, color=(1., .50, .20), size=.25, reach=30., keys=None, shadow=False, parent=None):
    l = bpy.data.lights.new("glow", "POINT"); l.color = color; l.energy = energy; l.shadow_soft_size = size; l.use_shadow = shadow; l.use_custom_distance = True; l.cutoff_distance = reach
    o = bpy.data.objects.new("glow", l); c.objects.link(o); o.location = loc; o.parent = parent
    for f, e in keys or (): l.energy = e; l.keyframe_insert("energy", frame=f)
    return o


# ================================================================== s29  the boom (R22, R23)
def _boom(c, ships=True, length=420., near=60., lod0=(), dy=27.):
    look_ = look("low_sun", az=318, elev=19); fast_sea(c, chop=.16, foam=0, fine=.5, inner=40, center=(30, -6))
    ch = B.build_chain(c, length=length, near=near, towers=(True, True))
    for i, o in enumerate(ch["floats"]):                           # each timber nods on the swell
        z = o.location.z; d = o.driver_add("location", 2).driver; d.expression = f"{z:.3f}+.05*sin(frame/30*1.25+{i * .9:.2f})"; b = o.rotation_euler.y; d = o.driver_add("rotation_euler", 1).driver; d.expression = f"{b:.4f}+.012*sin(frame/30*1.05+{i * .9 + 1:.2f})"
    town(c, (-13, 0, 0), 0, seed=3, dome=True, dome_x=-105); town(c, (length + 13, 0, 0), 180, half=200, seed=5, tower=True)
    lv = ("red", "ochre", "dark", "empire", "ochre", "dark", "red", "dark", "ochre", "red"); yy = lambda x: -4 * .045 * length * (x / length) * (1 - x / length)
    for i in range(10 if ships else 0):                            # ten large ships behind the boom, bows towards it [Barbaro]
        x = 62 + 25 * i; g = B.build_roundship(c, f"guard{i}", sail="furled", lod=0 if i in lod0 else 1, livery=lv[i], flag="empire" if lv[i] == "empire" else "genoa")
        B.float_at(g, x, yy(x) + dy + (i % 3) * 2, R(-90 + 5 * math.sin(i * 2)), B.DRAFT_ROUND, .06, .008, i)
        if i < 5: round_crew(c, g, seed=i, n=(5, 5))
    return look_


@shot("s29a", row="s29", at=0, frames=132)
def s29a(c, F):
    e = _boom(c, ships=False, near=80.); cam_move([(1, (47, -8.6, 1.25), (10, .6, 3.2)), (F, (33, -7.2, 1.45), (-2, .4, 4.4))], 30); return e


@shot("s29b", row="s29", at=132, frames=82)
def s29b(c, F):
    e = _boom(c, ships=False, near=80.); cam_move([(1, (29.6, -9.0, 1.25), (33.0, -5.4, .42)), (F, (35.4, -9.9, 1.4), (38.6, -6.2, .45))], 32); return e


@shot("s29c", row="s29", at=214, frames=138)
def s29c(c, F):
    e = _boom(c, ships=True, near=60., lod0=(0,))
    cam_move([(1, (31, -11.5, 1.5), (95, -13, 3.0)), (52, (34, -12.5, 2.2), (95, -8, 4.0)), (F, (30, -27, 17), (92, 11, 8.5))], 29); return e


# ================================================================== s30  the sea fight of 20 April (R24)
FOUR = (("genoaA", "red", "genoa"), ("genoaB", "ochre", "genoa"), ("imperial", "empire", "empire"), ("genoaC", "dark", "genoa"))   # three Genoese, one imperial


def _morph_sail(ship, f0, f1):
    """The wind drops: the full sail empties into the slack one (same mesh topology); flags fall along their staffs."""
    for o in list(ship.children_recursive):
        if o.name.endswith(".sail"):
            crossed = "cross" in o.data.name; lod = int(o.data.name.split("_L")[1][0]); s = B.proto(("rsail", lod, "slack", crossed), lambda c: B._square_sail(c, lod, "slack", crossed)); o.data = o.data.copy()
            if len(s.vertices) != len(o.data.vertices): raise RuntimeError("sail topology differs")
            o.shape_key_add(name="Basis"); k = o.shape_key_add(name="slack"); co = np.empty(len(s.vertices) * 3, np.float32); s.vertices.foreach_get("co", co); k.data.foreach_set("co", co)
            for f, v in ((f0, 0.), (f0 + (f1 - f0) * .35, .75), (f0 + (f1 - f0) * .55, .55), (f1, 1.)): k.value = v; k.keyframe_insert("value", frame=f)
        if o.name.endswith((".flag", ".ensign")):
            o.data = o.data.copy(); o.shape_key_add(name="Basis"); k = o.shape_key_add(name="limp"); co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3); u = -co[:, 0]
            co[:, 2] -= u * .62; co[:, 0] *= .24; co[:, 1] = .22 * np.sin(u * 3.2) * np.minimum(1, u); k.data.foreach_set("co", co.ravel())
            for f, v in ((f0, 0.), (f1, .9)): k.value = v; k.keyframe_insert("value", frame=f)


def _galley(c, name, a, b, F, seed=0, lod=1, crew=True, start=1, archers=0, period=60, wake=.8, chop=.3):
    """A rowed Ottoman galley running from a to b; it points along its course unless b is (x, y, heading)."""
    h = R(b[2]) if len(b) > 2 else math.atan2(b[1] - a[1], b[0] - a[0]); g = B.build_galley(c, name, sail="furled", oars="out", lod=lod)
    sail_to(g, a[:2], b[:2], F, h, B.DRAFT_GALLEY, seed, .06, .012)
    if crew: RW.crew_ship(c, g, period=period, start=start, lod=lod, seed=seed)
    else: B.animate_rowing(g, period, start)
    if archers: men(c, "azap", "shoot", [(10.2 + 1.0 * (k // 3), -.65 + .65 * (k % 3), 2.30, random.Random(seed + k).uniform(-9, 9)) for k in range(archers)], g, 1, lod, seed + 50, (0,))
    if wake: B.build_wake(c, g, chop, 25, 1.75, wake)
    return g


@shot("s30a", row="s30", at=0, frames=164)
def s30a(c, F):
    e = look("low_sun", az=222, elev=20); fast_sea(c, chop=.34, foam=.45, center=(10, -20)); town(c, (-180, 330, 0), -78, half=420, seed=7, dome=True, n=330)
    h = R(-62); d = V((math.cos(h), math.sin(h), 0)); run = 9.5
    for i, ((nm, lv, fl), (x, y)) in enumerate(zip(FOUR, ((0, 6), (34, 44), (-36, 40), (8, 92)))):
        g = B.build_roundship(c, nm, sail="set", flag=fl, lod=0 if i == 0 else 1, livery=lv, brace=R(-9)); sail_to(g, (x, y), (x + d.x * run, y + d.y * run), F, h, B.DRAFT_ROUND, i, .16, .022); B.build_wake(c, g, .34, 31, 4.6, 1.)
        round_crew(c, g, seed=i, n=(6, 6) if i < 3 else (3, 3), lod=0 if i == 0 else 1)
    cam_move([(1, (30, -47, 3.6), (-3, 4, 9.5)), (F, (16, -55, 5.2), (3, 2, 10.5))], 30); return e


@shot("s30b", row="s30", at=164, frames=100)
def s30b(c, F):
    e = look("low_sun", az=222, elev=20); fast_sea(c, chop=.16, foam=0, center=(0, -10)); town(c, (-180, 330, 0), -78, half=420, seed=7, dome=True, n=330); h = R(-62)
    for i, ((nm, lv, fl), (x, y)) in enumerate(zip(FOUR, ((0, 0), (36, 40), (-38, 36), (6, 88)))):
        g = B.build_roundship(c, nm, sail="set", flag=fl, lod=0 if i == 0 else 1, livery=lv, brace=R(-9)); B.float_at(g, x, y, h, B.DRAFT_ROUND, .06, .010, i); _morph_sail(g, 4 + 2 * i, 48 + 3 * i); round_crew(c, g, seed=i, n=(5, 5), lod=1)
    for i, (a, b) in enumerate((((40, -17), (29, -14.5)), ((56, 5), (45, 5)), ((68, 27), (57, 22)), ((-45, -3), (-34, 0)), ((-70, 14), (-59, 14)), ((78, 6), (67, 6)))): _galley(c, f"g{i}", a, b, F, i, 1, i < 5, 1 + 7 * i, chop=.16)
    cam_move([(1, (22, -45, 5.0), (3, 0, 13.0)), (46, (21, -49, 6.4), (8, 0, 10.5)), (F, (19, -54, 8.8), (11, 0, 8.0))], 25); return e


def _arrows(c, volleys, seed=0):
    """volleys: (from, to, first frame, number, spread). Each arrow is keyed on a ballistic path and hidden before and after."""
    M = kit.Mesh(); B.pole(M, (-.55, 0, 0), (0.55, 0, 0), .026, .022, 5, 0); M.box(-.55, -.25, -.006, .006, -.075, .075, 1); me = M.obj("arrow", [kit.mat_plain("arrow_wood", (.42, .33, .20)), kit.mat_plain("arrow_fletch", (.75, .70, .60))], c); c.objects.unlink(me); me = me.data; r = random.Random(seed)
    for a, b, f0, n, sp in volleys:
        for _ in range(n):
            p, q = V(a) + V([r.uniform(-1, 1) * .8 for _ in range(3)]), V(b) + V((r.uniform(-1, 1) * sp, r.uniform(-1, 1) * sp, r.uniform(-1, 1) * sp * .35)); f = f0 + r.randrange(16); N = max(8, int((q - p).length / 38. * 30)); up = (q - p).length * r.uniform(.10, .18)
            o = bpy.data.objects.new("arrow", me); c.objects.link(o); o.rotation_mode = "QUATERNION"
            for k in range(N + 1):
                u = k / N; at = lambda u: p.lerp(q, u) + V((0, 0, 4 * up * u * (1 - u))); o.location = at(u); o.rotation_quaternion = (at(u + .02) - at(u - .02)).to_track_quat("X", "Z"); o.keyframe_insert("location", frame=f + k); o.keyframe_insert("rotation_quaternion", frame=f + k)
            for g, s in ((f - 1, 0.), (f, 1.), (f + N, 1.), (f + N + 1, 0.)): o.scale = (s, s, s); o.keyframe_insert("scale", frame=g)
            for fc in B._fcurves(o.animation_data.action):
                for kp in fc.keyframe_points: kp.interpolation = "LINEAR" if "scale" not in fc.data_path else "CONSTANT"


@shot("s30c", row="s30", at=264, frames=109)
def s30c(c, F):
    import build_cannon as G
    e = look("low_sun", az=222, elev=20); fast_sea(c, chop=.18, foam=0, center=(0, -10)); town(c, (-180, 330, 0), -78, half=420, seed=7, dome=True, n=330); hd = -30
    rot = lambda x, y: (x * math.cos(R(hd)) - y * math.sin(R(hd)), x * math.sin(R(hd)) + y * math.cos(R(hd)))
    for i, ((nm, lv, fl), (x, y, a)) in enumerate(zip(FOUR, ((0, 0, hd), (58, 78, 12), (-60, 62, 38), (-6, 128, 28)))):
        g = B.build_roundship(c, nm, sail="slack", flag=fl, lod=0 if i == 0 else 1, livery=lv); B.float_at(g, x, y, R(a), B.DRAFT_ROUND, .06, .010, i); _morph_sail(g, -60, -10)
        if i == 0:
            men(c, "genoese", "throw", [(10.0, -2.1, FORE(10.0) + STEP, -90), (11.6, -1.7, FORE(11.6) + STEP, -80), (-11.0, -2.35, POOP(-11) + STEP, -90), (-13.4, -2.0, POOP(-13.4) + STEP, -95), (-15.2, -1.75, POOP(-15.2) + STEP, -100)], g, 1, 0, 3, (0, 2)); men(c, "genoese", "shoot", [(12.4, -1.5, FORE(12.4) + STEP, -70), (9.6, 1.9, FORE(9.6) + STEP, 90), (-9.9, -2.4, POOP(-9.9) + STEP, -85), (-12.2, -2.2, POOP(-12.2) + STEP, -95), (-14.4, 1.9, POOP(-14.4) + STEP, 95)], g, 1, 0, 4, (0,))
        else: round_crew(c, g, "shoot", seed=i, n=(4, 4))
    # in the big ship's axes: x, y, heading; every galley creeps 3 m towards her
    ring = [(-9, -25.5, 86), (10.5, -26, 97), (-40, -4, 6), (-2, 25, -90), (41, 5, -172), (-30, 28, -58), (30, 30, -122), (55, -34, 150), (-34, -46, 58), (6, -58, 95), (-66, 20, -14), (74, 30, -160)]
    for i, (x, y, a) in enumerate(ring):
        q = 3.0; p1 = rot(x, y); p0 = rot(x - q * math.cos(R(a)), y - q * math.sin(R(a))); _galley(c, f"g{i:02d}", p0, (*p1, a + hd), F, i, 0 if i == 1 else 1, i < 9, 1 + (i * 11) % 60, archers=4 if i < 5 else 2, chop=.18)
    for i, (x, y) in enumerate(((-34, 40), (-86, 50), (78, 52), (36, 100), (14, 160), (-34, 150))): _galley(c, f"far{i}", (x, y), (x + (3 if x < 0 else -3), y + 3), F, 30 + i, 1, False, 1 + i * 9, wake=0)
    d0, d1 = rot(-9, -13), rot(10.5, -13.5); A = lambda p, z: (p[0], p[1], z)
    _arrows(c, [(A(d0, 3.6), A(rot(-12, 0), 12.5), 4, 9, 2.4), (A(d1, 3.6), A(rot(11, 0), 11), 12, 9, 2.2), (A(rot(-26, -4), 3.6), A(rot(-14, 0), 12.5), 24, 7, 2.2), (A(rot(28, 4), 3.6), A(rot(11, 0), 11), 34, 7, 2.), (A(d0, 3.6), A(rot(-12, 0), 12.5), 58, 9, 2.4), (A(d1, 3.6), A(rot(11, 0), 11), 68, 9, 2.2),
                (A(rot(-12, -2), 12.8), A(rot(-9, -26), 1.8), 18, 6, 3.), (A(rot(11, -2), 11.2), A(rot(10, -27), 1.8), 46, 6, 3.), (A(rot(-12, -2), 12.8), A(rot(-9, -26), 1.8), 78, 6, 3.)])
    rk = G.rock_mesh(9, .17); r = random.Random(2)
    for f0, x in ((14, -11), (22, 10), (38, -13.4), (51, 11.6), (63, -11), (70, 10), (88, -15.2)):
        p = rot(x, -3.2); v = rot(r.uniform(-.5, .5), -r.uniform(5.2, 6.8)); G._throw(c, rk, (*p, (POOP(x) if x < 0 else FORE(x)) - B.DRAFT_ROUND + 1.7), (*v, 2.0), (4, 3, 2), f0, min(F, f0 + 48), lambda x, y: -3., 1., "stone")
    cam_move([(1, (33, -66, 20), (2, -6, 5.5)), (F, (13, -58, 15.5), (0, -3, 7.0))], 34); return e


SLOPE = .085                                                       # beach: 5 degrees, assumed
beach = lambda x, y: (-SLOPE * y if y > -30 else SLOPE * 30 + .02 * (-30 - y)) + .05 * math.sin(x * .9 + y * .4) * min(1, max(0, -y / 6)) + .5 * math.sin(x * .05) * min(1, max(0, -y / 40))


def _shore_scene(c, chop=.13):
    e = look("low_sun", az=205, elev=17); fast_sea(c, chop=chop, foam=0, fine=.45, inner=34, center=(2, 12), shore=(1, 0., 1)); ground_strip(c, beach, -160, 160, -110, 46, .9); ground_strip(c, beach, 154, 900, -140, 34, 6., "shore_far")
    return e


def _far_fight(c, F, y=170., n=9, crew=False, dx=0.):
    for i, ((nm, lv, fl), (x, dy, a)) in enumerate(zip(FOUR, ((-6, 0, -25), (38, 34, 14), (-52, 28, 36), (14, 78, -8)))):
        g = B.build_roundship(c, nm, sail="slack", flag=fl, lod=1, livery=lv); B.float_at(g, x + dx, y + dy, R(a), B.DRAFT_ROUND, .06, .010, i); _morph_sail(g, -60, -10)
    P = [(-10, -26, 85), (12, -28, 100), (-40, -4, 8), (32, 2, -170), (60, 8, 130), (-70, 4, 40), (30, -34, 120), (-34, -30, 60), (72, -18, 165), (0, 46, 90)][:n]
    for i, (x, dy, a) in enumerate(P): _galley(c, f"g{i}", (x + dx - 2.5 * math.cos(R(a)), y + dy - 2.5 * math.sin(R(a))), (x + dx, y + dy, a), F, i, 1, crew, 1 + 13 * i % 60, wake=0)


@shot("s30d", row="s30", at=373, frames=57)
def s30d(c, F):
    import build_rider as H
    e = _shore_scene(c); town(c, (-60, 640, 0), -90, half=460, seed=7, dome=True, n=330); _far_fight(c, F, 135.)
    H.spawn(c, "ride_idle", (0, -6.5, beach(0, -6.5)), heading=84, phase=20)
    for i, (x, y) in enumerate(((-5.9, -8.6), (4.3, -8.4))): H.spawn(c, "ride_idle", (x, y, beach(x, y)), heading=88, who="guard", phase=37 * i + 9)
    for i, (x, y) in enumerate(((6.6, -7.6), (-8.4, -7.8))): S.spawn(c, "janissary", "idle", (x, y, beach(x, y)), heading=92, phase=19 * i, variant=2 if i % 2 else 0)
    S.spawn(c, "ottoman_standard", "idle", (-3.1, -7.4, beach(-3.1, -7.4)), heading=88, variant=0)
    cam_move([(1, (2.6, -20.5, 4.6), (-.5, 6, 3.6)), (F, (1.6, -18.6, 4.3), (-.4, 6, 3.6))], 32); return e


@shot("s30e", row="s30", at=430, frames=85)
def s30e(c, F):
    import build_rider as H
    e = _shore_scene(c); town(c, (520, 400, 0), -142, half=460, seed=7, dome=True, n=330); _far_fight(c, F, 105., dx=165.); y0 = 10.; v = S.SPEED["ride_wade"] / 30
    H.spawn(c, "ride_wade", (0, y0, 0), heading=90, ground=beach, start=1, phase=6)
    foam_ring(c, F, lambda f: (0, y0 + v * (f - 1)))
    cam_move([(1, (-9.2, 6.0, 1.9), (.6, 11.3, .95)), (F, (-8.4, 6.3, 2.1), (1.2, 13.4, .9))], 32); return e


def foam_ring(c, F, at, n=26, seed=3):
    """White water thrown up by the horse's legs: small billboards that jump and fall back, keyed ballistically."""
    m = bpy.data.materials.new("spray"); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); k = kit._N(m); uv = k("ShaderNodeTexCoord").outputs["UV"]; info = k("ShaderNodeObjectInfo")
    d = k("ShaderNodeVectorMath", props={"operation": "DISTANCE"}, i0=uv, i1=(.5, .5, 0)).outputs["Value"]; nz = k("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=uv, W=k.math("MULTIPLY", info.outputs["Random"], 50.), Scale=7., Detail=5., Roughness=.7).outputs[0]
    a = k.math("MULTIPLY", k.math("MULTIPLY", k.ramp(d, .5, .15), k.ramp(nz, .48, .62)), info.outputs["Alpha"]); df = k("ShaderNodeBsdfDiffuse", Color=(.78, .80, .80, 1)); e = k("ShaderNodeEmission", Color=(.62, .60, .58, 1), Strength=.5)
    k("ShaderNodeOutputMaterial", Surface=k("ShaderNodeMixShader", i0=a, i1=k("ShaderNodeBsdfTransparent").outputs[0], i2=k("ShaderNodeAddShader", i0=df.outputs[0], i1=e.outputs[0]).outputs[0]).outputs[0]); me = shotlib._card(m); r = random.Random(seed)
    for i in range(n * F // 40):
        f0 = r.randrange(-12, F); x, y = at(max(1, f0)); fore = r.random() < .5; p = V((x + r.choice((-1, 1)) * r.uniform(.05, .38), y + (.62 if fore else -.55) + r.uniform(-.2, .25), .02)); v0 = V((r.gauss(0, .45), r.uniform(-.2, 1.), r.uniform(.9, 2.4))); s = r.uniform(.30, .75); L = int(v0.z / 4.9 * 30) + 5
        o = bpy.data.objects.new("spray", me); c.objects.link(o); o.visible_shadow = False; o.rotation_euler = (R(80), 0, R(-62 + r.uniform(-14, 14)))
        for q in range(-1, L + 1):
            t = q / 30; o.location = p + v0 * t + V((0, 0, -4.9 * t * t)); g = 0. if q < 0 or q == L else s * (.35 + 1.3 * q / L); o.scale = (g, g, g); o.color = (1, 1, 1, .85 * (1 - q / L)) ; [o.keyframe_insert(w, frame=f0 + q) for w in ("location", "scale", "color")]
        lin(o)


# ================================================================== s34  the fire attack that failed (R29)
MOON = 24
def fill(c, az, strength, elev=30):
    """A weak shadowless blue fill from the camera side, so that dark hulls keep their form on a phone."""
    l = bpy.data.lights.new("fill", "SUN"); l.energy = strength; l.color = (.50, .66, 1.); l.use_shadow = False; l.specular_factor = 0.; o = bpy.data.objects.new("fill", l); c.objects.link(o)
    o.rotation_euler = V((math.cos(R(elev)) * math.cos(R(az)), math.cos(R(elev)) * math.sin(R(az)), math.sin(R(elev)))).to_track_quat("Z", "Y").to_euler()


def _horn(c, F, moon_az, spd=1.7, lod0=(0,), x0=0., town_=True, wake=.55, skip=()):
    """The Horn at night. The attackers row towards +X; Ottoman shore from x = 150, Galata across the water at y = +190. Returns exposure, boats."""
    night_haze(); e = look("night", az=moon_az, elev=MOON, strength=.75, sky=.085, exposure=1.35); fast_sea(c, chop=.14, ripple=1.15, rough=.10, center=(x0, 0), **NIGHT)
    if town_: town(c, (30, 190, 0), -90, half=250, deep=170, lit=.16, seed=11, tower=True, n=300)
    P = [(0, 0), (-26, 17), (-34, -15), (-58, 3), (-66, 27)]; G_ = []
    for i, (x, y) in enumerate(P):
        if i in skip: G_.append(None); continue
        G_.append(_galley(c, f"a{i}", (x0 + x, y), (x0 + x + spd * F / 30, y), F, i, 0 if i in lod0 else 1, i < 4, 1 - 13 * i, period=60, wake=wake, chop=.14))
    return e, G_


def _enemy_shore(c, cam, fires=True):
    """The Ottoman anchorage: beach at x > 150, the fleet that came over the hill, watch fires."""
    gd = lambda x, y: .07 * (x - 152) + 1.1 * max(0, (x - 200) / 40) ** 1.4 + .4 * math.sin(y * .06); ground_strip(c, gd, 146, 380, -230, 180, 4.5, "far_shore", kit.mat_ground("far_shore", (.06, .065, .035), (.14, .10, .06), .5))
    for i in range(9): g = B.build_galley(c, f"m{i}", sail="furled", oars="none", lod=1); B.float_at(g, 131 + 3 * math.sin(i * 2.), -64 + 15.5 * i, R(180 + 4 * math.sin(i * 3)), B.DRAFT_GALLEY, .05, .008, 60 + i)
    if fires: torches(c, [(166 + 9 * math.sin(i * 2.4), -88 + 17 * i, gd(166, 0) + .3) for i in range(11)], cam, size=2.0, lights=3, power=2600., reach=70.)


@shot("s34a", row="s34", at=0, frames=87)
def s34a(c, F):
    a, z = (-43, -8.5, 5.4), (-34, -7.6, 4.7); e, _ = _horn(c, F, 14, lod0=(), town_=False); _enemy_shore(c, z); cam_move([(1, a, (40, 1, 2.6)), (F, z, (42, 1, 3.2))], 34); fill(c, 190, .22); return e


@shot("s34b", row="s34", at=87, frames=77)
def s34b(c, F):
    e, _ = _horn(c, F, 72, lod0=(), x0=8.); cam_move([(1, (-26, -52, 4.6), (4, 120, 17)), (F, (-15.9, -47.6, 5.1), (15.4, 120, 20.2))], 32); fill(c, 265, .30); return e


@shot("s34c", row="s34", at=164, frames=50)
def s34c(c, F):
    """The gunners wait; the flash comes on frame 42 (film frame 11080 + 164 + 41 = 11285, in the pause after "away")."""
    import build_cannon as G
    e, _ = _horn(c, F, 112, lod0=(), x0=62., spd=1.7, town_=True); gd = lambda x, y: .10 * (x - 108) + .12 * math.sin(x * 1.3 + y) + .25 * math.sin(y * .11)
    ground_strip(c, gd, 104, 190, -70, 70, 1.2, "gun_shore", kit.mat_ground("gun_shore", (.075, .075, .042), (.17, .125, .075), .5)); a, z = (133.5, -5.2, 5.6), (131.8, -4.0, 5.1)
    gun = None
    for i, y in enumerate((0, 6.2, 12.4)):
        rt = G.build_small(c, (118, y, gd(118, y) + .08), R(90 + (i - 1) * 2), f"SMALL_{i}", elevation=0.)
        if i == 0: gun = next(o for o in rt.children if o.name.endswith("_Gun"))
        men(c, "gunner", "shoot", [(120.2, y - 1.7, gd(120.2, y - 1.7), 168)], None, -30 + 5 * i, 0, 80 + i, (i % 2,), phase=0); men(c, "gunner", "stand", [(121.6, y + 1.5, gd(121.6, y + 1.5), 185), (123.0, y - .2, gd(123, y - .2), 178)], None, 1, 0, 90 + i, (0, 1))
    men(c, "janissary", "idle", [(123.4, 3.4, gd(123.4, 3.4), 182), (124.6, 9.2, gd(124.6, 9.2), 170)], None, 1, 0, 95, (0, 1))
    glow(c, (121.8, -2.6, gd(121, 0) + 1.7), 55., reach=9.); glow(c, (121.4, 8.6, gd(121, 8) + 1.6), 40., reach=9.)
    cm = cam_move([(1, a, (84, 6.5, 1.0)), (F, z, (84, 6.0, 1.6))], 31); G.fire(c, gun, 42, z, F, size=.55, recoil=.15, tone=G.SMOKE_NIGHT, puff_count=26, power=42000., wind=(.3, .5), dust=False, ground=gd); return e


def _split(g, xb, seed=5):
    """Cut every part of a galley at x = xb along a ragged line of planks. Returns the two half roots (children of the ship)."""
    import bmesh; r = random.Random(seed); jag = {}; halves = [B.root_empty(bpy.context.scene.collection.children[0], "half" + t, (0, 0, 0), 0.) for t in ("A", "B")]
    for h in halves: h.parent = g
    for o in list(g.children):
        if o in halves or o.type != "MESH" or "rowers" in o.name or ".wake" in o.name: continue
        if ".hull" in o.name:
            for k, h in enumerate(halves):
                me = o.data.copy(); bm = bmesh.new(); bm.from_mesh(me); dead = []
                for f in bm.faces:
                    q = f.calc_center_median(); key = (round(q.z * 4), round(q.y * 2)); j = jag.setdefault(key, r.uniform(-.75, .75)); left = q.x < xb + j
                    if left == bool(k): dead.append(f)
                bmesh.ops.delete(bm, geom=dead, context="FACES"); bm.to_mesh(me); bm.free(); B.add(o.users_collection[0], f"hull_half{k}", me, h)
            bpy.data.objects.remove(o); continue
        h = halves[0] if o.location.x < xb else halves[1]; o.parent = h
    return halves


HIT = 7
SINK = {1: 11.2, -1: 8.4}                                          # metres each half goes down after the fold: aft, fore
def _wreckage(c, F, xb):
    """Planks and oars that float up where she goes down, and drift."""
    r = random.Random(21); M = kit.Mesh(); B.beam(M, (-1.3, 0, 0), (1.3, 0, 0), .30, .07); pl = M.obj("float_plank", B.mats("timber"), c); M = kit.Mesh(); B.pole(M, (-2.6, 0, 0), (2.2, 0, 0), .05, .04, 7, 0); B.beam(M, (2.1, 0, 0), (3.2, 0, 0), .20, .04); oa = M.obj("float_oar", B.mats("spar"), c)
    for o in (pl, oa): c.objects.unlink(o)
    for i in range(20):
        me = (oa if i % 3 == 2 else pl).data; o = bpy.data.objects.new(f"float_{i}", me); c.objects.link(o); x, y, a, s = xb + r.uniform(-8, 11), r.uniform(-5.5, 3.), r.uniform(0, 6.28), r.uniform(.6, 1.15); f0 = 40 + r.randrange(56); vx, vy = r.uniform(-.12, .2), r.uniform(-.2, .05); ph = r.uniform(0, 6)
        o.scale = (s, s, 1)
        for f in range(1, F + 1, 3):
            t = (f - f0) / 30; k = min(1., max(0., t / .5)); o.location = (x + vx * t, y + vy * t, -1.6 + 1.66 * k * (2 - k) + .05 * math.sin(f * .055 + ph)); o.rotation_euler = (.10 * math.sin(f * .05 + ph), .06 * math.sin(f * .043 + ph) + .25 * (1 - k), a + .05 * t); o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)


def _ring(c, F, x, f0, R1):
    """One slow ripple that widens and fades; it rides the same waves as the sea."""
    m, n = kit._start(f"ripple_{f0}"); h, *_ = _wave_nodes(n, .14); uv = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeUVMap").outputs[0]).outputs[0]; al = n.math("MULTIPLY", uv, n("ShaderNodeObjectInfo").outputs["Alpha"])
    b = n("ShaderNodeBsdfDiffuse", Color=(.20, .27, .36, 1)); mx = n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=b.outputs[0]); n("ShaderNodeOutputMaterial", Surface=mx.outputs[0], Displacement=n("ShaderNodeDisplacement", Height=n.math("ADD", h, .04), Midlevel=0., Scale=1.).outputs[0]); m.displacement_method = "DISPLACEMENT"; m.surface_render_method = "BLENDED"
    M = kit.Mesh(); N = 160; rr = ((.86, 0.), (.90, .6), (.94, 1.), (.97, .5), (1., 0.))
    for i in range(N):
        a, b2 = 2 * PI_ * i / N, 2 * PI_ * (i + 1) / N
        for (p, u), (q, w) in zip(rr, rr[1:]): M.face([(p * math.cos(a), p * math.sin(a), 0), (q * math.cos(a), q * math.sin(a), 0), (q * math.cos(b2), q * math.sin(b2), 0), (p * math.cos(b2), p * math.sin(b2), 0)], 0, [(u, 0), (w, 0), (w, 0), (u, 0)])
    o = M.obj(f"ripple_{f0}", [m], c); o.location = (x, -.8, 0); o.visible_shadow = False
    for f in range(1, F + 1, 2):
        t = max(0., (f - f0) / 60); s = 1.5 + R1 * (1 - math.exp(-1.1 * t)); o.scale = (s, s, 1); o.color = (1, 1, 1, .5 * min(1., t * 5) * math.exp(-1.2 * t)); o.keyframe_insert("scale", frame=f); o.keyframe_insert("color", frame=f)


@shot("s34d", row="s34", at=214, frames=122)
def s34d(c, F):
    """The lead boat is struck on frame 7 (film frame 11300), breaks amidships, folds and goes under; the mast tip, wreckage and ripples are left."""
    import build_cannon as G
    e, G_ = _horn(c, F, 78, lod0=(0,), x0=0., skip=(0,), spd=1.2); r = random.Random(8); xb = -1.6; per = 60
    g = B.build_galley(c, "lead", sail="furled", oars="out", lod=0); B.float_at(g, 0, 0, 0., B.DRAFT_GALLEY, .04, .008, 1); crew = RW.crew_ship(c, g, period=per, start=-20, lod=0, seed=1)
    for f, x in ((1, 0.), (HIT, .28), (30, .75), (77, 1.0)): g.location.x = x; g.keyframe_insert("location", index=0, frame=f)
    for o in crew: o.hide_render = False; o.keyframe_insert("hide_render", frame=1); o.hide_render = True; o.keyframe_insert("hide_render", frame=HIT + 3)
    halves = _split(g, xb)
    for h in halves:
        for o in h.children:
            if "oar_" not in o.name: continue
            s = 1 if "oar_P" in o.name else -1; o.animation_data_clear(); sw, dp = r.uniform(-.75, .75), r.uniform(-.28, .16); near = abs(o.location.x - xb) < 2.6
            for f in range(1, HIT + 1): o.rotation_euler = B._oar_rot(s, *B.stroke((f + 20) / per)); o.keyframe_insert("rotation_euler", frame=f)
            t = HIT + 5 + int(abs(o.location.x - xb)); o.rotation_euler = B._oar_rot(s, sw, dp); o.keyframe_insert("rotation_euler", frame=t + 6)
            if near: o.hide_render = False; o.keyframe_insert("hide_render", frame=HIT); o.hide_render = True; o.keyframe_insert("hide_render", frame=HIT + 2)
    from mathutils import Matrix as Mx
    for f in range(1, F + 1):
        t = min(1., max(0., (f - HIT) / (62 - HIT))); w = min(1., max(0., (f - 36) / (114 - 36))); w = w * w * (3 - 2 * w); u = t ** 1.35 * (1.28 - .28 * t); jolt = .10 * math.exp(-max(0, f - HIT) / 5) * math.sin(max(0, f - HIT) * 1.1)
        for h, sg in zip(halves, (1, -1)):
            p = V((xb + sg * -.2, 0, 1.0)); th = sg * (u * R(27 if sg > 0 else 31)) * (1 - .62 * w); m = Mx.Translation(p + V((sg * -.35 * u, 0, -3.35 * u - SINK[sg] * w + jolt))) @ Mx.Rotation(th, 4, "Y") @ Mx.Rotation(sg * .16 * u, 4, "X") @ Mx.Translation(-p); h.rotation_mode = "XYZ"
            h.location, h.rotation_euler = m.to_translation(), m.to_euler(); h.keyframe_insert("location", frame=f); h.keyframe_insert("rotation_euler", frame=f)
    for k, h in enumerate(halves):
        xs = [xb + (1 if k else -1) * (1.6 + 1.0 * j) for j in range(8)]; men(c, "gunner", "fall", [(x, r.uniform(-.75, .75), B.DECK_Z, r.uniform(0, 360)) for x in xs], h, HIT + 2, 0, 70 + k, (0, 1), loop=False, phase=22)
    for o in halves[1].children:                                   # the halyard parts: the yard comes down on the wreck and goes with it
        if o.name.endswith(".yard"):
            q = o.location.copy(); ry = o.rotation_euler.y
            for f, dz, a in ((HIT + 8, 0., 0.), (HIT + 24, -3.2, .10), (HIT + 40, -8.4, .22)): o.location = q + V((0, 0, dz)); o.rotation_euler.y = ry + a; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        elif o.name.endswith(".tie"): o.hide_render = False; o.keyframe_insert("hide_render", frame=HIT + 8); o.hide_render = True; o.keyframe_insert("hide_render", frame=HIT + 9)
    _wreckage(c, F, xb); _ring(c, F, xb - 6, 70, 11.); _ring(c, F, xb + 6, 80, 13.); _ring(c, F, xb + 3, 98, 8.)
    # flash from the shore ahead, splinters, a column of water
    glow(c, (52, -20, 6), 0., (1., .58, .26), 1., 160., [(1, 60000.), (2, 26000.), (4, 5000.), (7, 0.)], shadow=False)
    glow(c, (xb, -3.5, 2.6), 0., (1., .62, .32), .4, 40., [(HIT - 1, 0.), (HIT, 1500.), (HIT + 2, 700.), (HIT + 6, 0.)])
    M = kit.Mesh(); B.beam(M, (-.5, 0, 0), (.5, 0, 0), .10, .035); M.v[0].x += .3; sp = M.obj("splinter", B.mats("timber"), c); c.objects.unlink(sp)
    for i in range(46): G._throw(c, sp.data, (xb + r.uniform(-.8, .8), r.uniform(-1.4, .4), r.uniform(1., 2.)), (r.gauss(0, 2.6), r.gauss(-1.8, 2.2), r.uniform(2.2, 8.)), [r.uniform(-11, 11) for _ in range(3)], HIT + r.randrange(2), F, lambda x, y: -1.2, r.uniform(.5, 1.5), "splinter", 0.)
    cz = (9, -31, 4.0); water = dict(lit=(.40, .47, .56), shade=(.09, .12, .16), dust=(.3, .35, .4), strength=.30); P = []
    for i in range(26):
        x, y = xb + r.gauss(0, .9), r.uniform(-3.2, -1.7); v0, sz, r0 = r.uniform(4., 8.5), r.uniform(.8, 1.9), r.uniform(0, 6); dx = r.gauss(0, .9)
        P.append(dict(f0=HIT + r.randrange(3), dust=0., heat=lambda t: 0., pos=lambda t, x=x, y=y, v0=v0, dx=dx: V((x + dx * t, y - .4 * t, max(.1, .2 + v0 * t - 4.9 * t * t))), size=lambda t, sz=sz: sz * (.4 + 1.1 * min(1, t * 2.2)), alpha=lambda t, v0=v0: max(0., 1 - (t / (v0 / 5.6)) ** 1.5), roll=lambda t, r0=r0: r0 + .5 * t))
    for i in range(24):                                            # froth where she goes down
        x = xb + r.uniform(-3.5, 3.5); y = r.uniform(-2.6, 2.); sz, r0, f0 = r.uniform(.9, 2.0), r.uniform(0, 6), HIT + r.randrange(6, 84); P.append(dict(f0=f0, dust=0., heat=lambda t: 0., pos=lambda t, x=x, y=y: V((x, y, .12 + .15 * t)), size=lambda t, sz=sz: sz * min(1., .3 + t * 1.6), alpha=lambda t: .75 * max(0., 1 - t / 1.4), roll=lambda t, r0=r0: r0))
    G.puffs(c, P, cz, F, water, (.2, .9), "splash", -.1)
    cam_move([(1, (13, -33, 4.6), (1.5, 0, 3.0)), (F, cz, (-.6, 0, 2.2))], 36); fill(c, 285, .45); return e


# ================================================================== s36  the twelve men (R30)
def build_brig(c, name="brig", sail=True):
    """A 14 m brigantine, single lateen mast. Barbaro only calls her a brigantine; size and form assumed. Origin under the keel, bow +X, draft .95."""
    root = B.root_empty(c, name, (0, 0, 0), 0.); sheer = lambda t: 2.0 + (.75 if t > .5 else .95) * abs(2 * t - 1) ** 2.4
    H = B.Hull(lambda t: .06 + 1.72 * (1 - abs(2 * t - 1) ** 2.7), sheer, lambda h: 5.5 + 1.7 * h ** .6, lambda h: -5.6 - 1.1 * h ** .6, (.72, 1.2), 2.5, .2, flare=.05); deck = lambda t: sheer(t) - .78
    def hull(cc):
        M = kit.Mesh(); ts = [.5 - .5 * math.cos(PI_ * i / 34) for i in range(35)]; H.shell(M, 14, ts, lambda k: 1 if k < 8 else (2 if k == 13 else 0), .17); H.lining(M, ts, .60, .06, 3); H.deck(M, ts, deck, 4)
        B.sweep(M, B._end_path(H, 0, 0, .09), B.rect(.16, .22), 5, up=(0, 1, 0)); H.rail(M, ts, 1., B.rect(.16, .10), 3, dz=.03); H.rail(M, ts, H.q_at(.5, 1.5), B.rect(.11, .13), 5, off=.04)
        for i in range(9): t = .14 + .09 * i; [B.sweep(M, [H.p(t, B.lerp(.60, .99, j / 3), s, -.09) for j in range(4)], B.rect(.09, .08, 0), 3, up=(1, 0, 0)) for s in (1, -1)]
        for x in (-3.4, -1.7, 2.6): z = deck((x + 6.5) / 13.2); w = 1.55; B.beam(M, (x, -w, z + .42), (x, w, z + .42), .26, .06, 3)
        B.pole(M, (.8, 0, .5), (.7, 0, 9.6), .15, .085, 12, 6, 4); B.pole(M, (-6.15, 0, 2.2), (-6.65, 0, 6.6), .045, .03, 8, 6)
        for s in (1, -1):
            for x in (-.6, .2, 1.4): B.rope(M, (.72, s * .06, 9.1), (x, s * 1.72, 2.05), .016, .03, 5, 3, 7)
        B.rope(M, (.70, 0, 9.3), (6.9, 0, 2.8), .016, .05, 5, 3, 7); B.sweep(M, [(-6.75, 0, .5), (-6.95, 0, 2.6)], B.rect(.10, .5), 5, up=(1, 0, 0)); B.beam(M, (-6.85, 0, 2.95), (-5.2, .1, 2.75), .06, .06, 3)
        M.box(-4.9, -4.1, -.5, .5, deck(.15) - .1, deck(.15) + .32, 3)
        return M.obj("brig_hull", B.mats("hull", "pitch", "red", "timber", "deck", "dark", "spar", "rope"), cc, 34)
    B.add(c, name + ".hull", B.proto(("brig",), hull), root); k = .64; foot = V((.8, 0, .75)); y = B.add(c, name + ".yard", B.proto(("gyard", 0), lambda q: B._galley_yard(q, 0)), root, foot + B.HOIST_SET * k, (0, B.YARD_SET, R(-10)), (k,) * 3)
    B.add(c, name + ".sail", B.proto(("gsail", 0, False), lambda q: B._galley_sail(q, 0, False)), y); return root, lambda x: deck((x + 6.6) / 13.6)


TWELVE = [(-5.3, .35, 0), (-4.3, -.95, -60), (-3.2, .95, 70), (-2.4, -1.0, -80), (-1.2, 1.05, 60), (-.5, -1.05, -50), (1.7, .95, 40), (1.9, -.95, -30), (3.1, .55, 20), (3.4, -.6, -25), (4.5, .1, 5)]   # and one at the flag halyard


def _brig_crew(c, root, dz, lod=0, hal=True):
    men(c, "azap", "stand", [(x, y, dz(x), h) for x, y, h in TWELVE[:6]], root, 1, lod, 21, (0, 1)); men(c, "ottoman_standard", "stand", [(x, y, dz(x), h) for x, y, h in TWELVE[6:7]], root, 1, lod, 22, (1,)); men(c, "azap", "stand", [(x, y, dz(x), h) for x, y, h in TWELVE[7:]], root, 1, lod, 23, (0, 1))
    men(c, "azap", "stand", [(-5.75, -.45, dz(-5.75), 160)], root, 1, lod, 24, (0,))


def _gate_night(c, F, moon_az, gap=(61, 85), length=300., lit=.14, elev=26, moon=.85):
    night_haze(); e = look("night", az=moon_az, elev=elev, strength=moon, sky=.095, exposure=1.4); fast_sea(c, chop=.15, ripple=1.1, rough=.10, center=(74, 0), fine=.6, inner=50, **NIGHT); ch = B.build_chain(c, length=length, near=130.)
    for o in ch["floats"] + ch["spans"]:
        x = o.location.x; o.hide_render = gap[0] < x < gap[1] or ("span" in o.name and gap[0] - 7 < x < gap[1])
        if o.hide_render:
            for k in o.children: k.hide_render = True
    town(c, (-13, 0, 0), 0, half=300, lit=lit, seed=3, dome=True); town(c, (length + 13, 0, 0), 180, half=220, lit=lit, seed=5, tower=True); return e


def _exclude(light, obs, name):
    """This light does not reach these objects."""
    k = bpy.data.collections.new(name)
    for o in obs: k.objects.link(o)
    light.light_linking.receiver_collection = k
    for q in k.collection_objects: q.light_linking.link_state = "EXCLUDE"


def _lantern(c, g, dark=()):
    """One small lantern on the mast, so that twelve faces can be counted on a phone (assumed): a flame in a dark iron frame.
    dark: objects its light must not reach (the wake)."""
    M = kit.Mesh(); M.lathe([(0, 0), (.13, 0), (.13, .035), (0, .035)], 12, "Z")
    M.lathe([(.145, .36), (.145, .385), (.05, .47), (.02, .52), (0, .52)], 12, "Z")
    for i in range(6): a = PI_ * i / 3; B.beam(M, (.115 * math.cos(a), .115 * math.sin(a), .02), (.115 * math.cos(a), .115 * math.sin(a), .38), .022, .022)
    fr = M.obj("lantern_frame", [kit.mat_plain("lantern_iron", (.012, .011, .010))], c)
    M = kit.Mesh(); M.lathe([(0, .05), (.040, .10), (.048, .15), (.030, .23), (0, .31)], 12, "Z"); m = bpy.data.materials.new("lamp"); m.use_nodes = True; m.node_tree.nodes.clear(); k = kit._N(m); k("ShaderNodeOutputMaterial", Surface=k("ShaderNodeEmission", Color=(1., .30, .035, 1), Strength=.9).outputs[0])
    fl = M.obj("lantern_flame", [m], c)
    for o in (fr, fl): o.parent = g; o.location = (-2.9, 0, 3.0)
    for i, l in enumerate((glow(c, (-2.9, .05, 3.35), 95., reach=14., parent=g), glow(c, (2.6, 0, 3.4), 40., reach=9., parent=g))): _exclude(l, [fr, *dark], f"no_lamp_{i}")


def _run(root, a, b, F, h, seed=2): sail_to(root, a, b, F, h, .95, seed, .05, .02)


@shot("s36a", row="s36", at=0, frames=99)
def s36a(c, F):
    """From inside the harbour: the boom drawn open, and nothing on the sea beyond."""
    e = _gate_night(c, F, 262, elev=17); lv = ("dark", "red")
    for i, x in enumerate((38, 104)): g = B.build_roundship(c, f"guard{i}", sail="furled", lod=1, livery=lv[i]); B.float_at(g, x, 6, R(-90 + 4 * i), B.DRAFT_ROUND, .05, .008, i); round_crew(c, g, seed=i, n=(3, 3)); glow(c, (-13, 0, 13.4), 160., reach=22., parent=g)
    cam_move([(1, (75, 58, 6.6), (73, -60, 3.0)), (F, (74, 43, 5.4), (73, -60, 3.4))], 30); return e


@shot("s36b", row="s36", at=99, frames=141)
def s36b(c, F):
    e = _gate_night(c, F, 318, lit=.2, moon=.5); g, dz = build_brig(c); _run(g, (73, 2), (71.8, -12), F, R(-94)); _lantern(c, g); B.build_wake(c, g, .15, 13.4, 1.7, .42); _brig_crew(c, g, dz)
    cam_move([(1, (93, -33, 4.4), (72, -4, 3.6)), (F, (88, -35, 3.4), (70.5, -11, 3.4))], 34); return e


UP0, UP1 = 38, 88
@shot("s36c", row="s36", at=240, frames=105)
def s36c(c, F):
    """The flag goes up on "flew the sultan's flag": it leaves the deck on frame 38 and is at the top on frame 88."""
    e = _gate_night(c, F, 20, lit=.2, moon=.5); g, dz = build_brig(c); a, b = (72, -26), (71.4, -35); _run(g, a, b, F, R(-94)); wk = B.build_wake(c, g, .15, 13.4, 1.25, .55); _brig_crew(c, g, dz); _lantern(c, g, [wk])
    next(q for q in wk.data.materials[0].node_tree.nodes if q.type == "BSDF_DIFFUSE").inputs["Color"].default_value = (.22, .28, .37, 1)
    fl = waving_flag(c, 2.45, 1.45, B.M_("cl_red"), g, (-6.2, 0, 2.9), R(38), name="sultan_flag")
    for f in range(1, F + 1):
        u = ease((f - UP0) / (UP1 - UP0)); q = V((-6.24, 0, 2.95)).lerp(V((-6.56, 0, 5.75)), u); fl.location = q; s = .02 + .98 * min(1., max(0., (f - UP0) / 22)); fl.scale = (s, 1, .3 + .7 * s); fl.keyframe_insert("location", frame=f); fl.keyframe_insert("scale", frame=f)
    o = lambda x, y, z: (72 + x, -26 + y, z); cam_move([(1, o(6.6, 10.2, 3.9), o(-1.1, 1.4, 2.7)), (F, o(5.6, 3.4, 3.8), o(-2.4, -5.9, 3.7))], 30); return e


if __name__ == "__main__": main()
