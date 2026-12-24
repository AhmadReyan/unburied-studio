"""Still art for the Remotion card rows (cards agent). Run:
python blender/run_blender.py ../../remotion/public/constantinople/art/cards_art.py <scene> [scene ...] [--small]
Writes <scene>*.png next to this file, and <scene>.json with projected points (pixels of a 1920x1080 frame)."""
import json, math, os, random, sys, types
OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(OUT, *[".."] * 4, "longform", "lf03-constantinople-1453-claude", "blender"))
import bpy
from bpy_extras.object_utils import world_to_camera_view as wcv
from mathutils import Vector as V
import kit
import build_soldiers as S
kit.HAZE_DIST = 1e7
A = sys.argv[sys.argv.index("--") + 1:]
SMALL = "--small" in A
W, H = (960, 540) if SMALL else (2304, 1296)


def eevee(alpha=False, gi=True):
    sc = bpy.context.scene; sc.render.film_transparent = alpha
    sc.render.image_settings.color_mode = "RGBA" if alpha else "RGB"
    e = sc.eevee; e.use_raytracing = gi
    if gi:
        e.ray_tracing_method = "SCREEN"; e.ray_tracing_options.resolution_scale = "2"
        e.fast_gi_method = "GLOBAL_ILLUMINATION"; e.fast_gi_distance = 12.; e.ray_tracing_options.trace_max_roughness = 0.


def shoot(name, exp=0., alpha=False, w=None, h=None, samples=32):
    eevee(alpha); kit.render(os.path.join(OUT, name), w or W, h or H, samples, exp)


def world(col=(.010, .013, .022), k=1.):
    w = bpy.data.worlds.new("dark"); bpy.context.scene.world = w; w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = k


def light(kind, loc, energy, col=(1, .56, .24), size=.1, target=None, spot=None, blend=.6):
    l = bpy.data.lights.new("l", kind); l.energy = energy; l.color = col
    if kind == "AREA": l.size = size
    elif kind == "SUN": l.angle = size
    else: l.shadow_soft_size = size
    if spot: l.spot_size = math.radians(spot); l.spot_blend = blend
    o = bpy.data.objects.new("l", l); bpy.context.scene.collection.objects.link(o); o.location = loc
    if target is not None: o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def px(pts):
    bpy.context.view_layer.update(); sc = bpy.context.scene
    return [[round(c.x * 1920, 1), round((1 - c.y) * 1080, 1)] for c in (wcv(sc, sc.camera, V(p)) for p in pts)]


def dump(name, **k):
    json.dump(k, open(os.path.join(OUT, name + ".json"), "w"), indent=1); print("DUMP", name, k)


# ---------------------------------------------------------------- props (tabletop scenes: 1 unit = 10 cm)
def table(c, x=16, y=11):
    r = random.Random(4); m = [kit.mat_wood(f"plank{i}", [k * v for k in (.115, .058, .028)]) for i, v in enumerate((1., .78, 1.22))]
    yy = -y; i = 0
    while yy < y:
        w = r.uniform(1.7, 2.5); M = kit.Mesh(); d = r.uniform(-.02, .02); M.box(-x, x, yy + .03, yy + w - .03, -.8, d)
        M.obj("plank", [m[i % 3]], c); yy += w; i += 1
    M = kit.Mesh(); M.box(-x, x, -y, y, -2, -.35); M.obj("under", [kit.mat_plain("gap", (.008, .005, .003))], c)


def paper(c, x0, x1, y0, y1, col=(.60, .47, .29), lift=.05, z=.05, seed=0., n=40):
    M = kit.Mesh(); from mathutils import noise
    def P(i, j):
        u, v = i / n, j / n; x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * v
        e = max(abs(u - .5), abs(v - .5)) * 2
        edge = .05 * noise.noise((x * 1.7, y * 1.7, seed))
        if i in (0, n): x += edge
        if j in (0, n): y += edge
        k = (abs(u - .5) * 2) ** 8 * (abs(v - .5) * 2) ** 8
        return (x, y, z + lift * (.5 + noise.noise((x * .35, y * .35, seed + 3))) + .10 * max(0, e - .9) + .55 * k)
    for i in range(n):
        for j in range(n): M.face([P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)])
    o = M.obj("paper", [kit.mat_plain("paper", col, .92, .13, .5, 0, .12)], c, 60)
    s = o.modifiers.new("t", "SOLIDIFY"); s.thickness = .02
    return o


def candle(c, x, y, h=3.2):
    brass = kit.mat_plain("brass", (.40, .22, .06), .32, .25, .8, 1.); wax = kit.mat_plain("wax", (.62, .50, .32), .55, .08, 1.)
    M = kit.Mesh(); M.lathe([(0, 0), (1.25, 0), (1.3, .12), (1.2, .2), (.5, .22), (.3, .5), (.22, .9), (.36, 1.1), (.22, 1.3), (.5, 1.55), (.55, 1.62), (.46, 1.66), (0, 1.66)], 48, "Z", (x, y, 0)); M.obj("holder", [brass], c, 40)
    M = kit.Mesh(); M.lathe([(.34, 1.6), (.33, 1.6 + h * .5), (.31, 1.6 + h * .93), (.26, 1.6 + h), (.1, 1.58 + h), (0, 1.56 + h)], 40, "Z", (x, y, 0)); M.obj("wax", [wax], c, 40)
    r = random.Random(2)
    M = kit.Mesh()
    for k in range(5):
        a = r.uniform(0, 6.3); L = r.uniform(.5, 1.5); X, Y = x + .32 * math.cos(a), y + .32 * math.sin(a)
        M.lathe([(.0, -.07), (.07, 0), (.05, L * .5), (.04, L)], 10, "Z", (X, Y, 1.6 + h - L - .04))
    M.obj("drips", [wax], c, 60)
    M = kit.Mesh(); M.lathe([(.025, 1.5 + h), (.02, 1.84 + h)], 8, "Z", (x, y, 0)); M.obj("wick", [kit.mat_plain("wick", (.01, .008, .006))], c)
    return V((x, y, 2.1 + h))


def ink(c, x, y):
    M = kit.Mesh(); M.lathe([(0, 0), (.75, 0), (.85, .25), (.8, .8), (.45, 1.05), (.42, 1.2), (.5, 1.25), (.36, 1.25), (.34, .9), (0, .85)], 40, "Z", (x, y, 0)); M.obj("ink", [kit.mat_plain("glaze", (.035, .05, .06), .25, .3, 1.)], c, 40)


def quill(c, a, b):
    a, b = V(a), V(b); d = b - a; n = 30; up = V((0, 0, 1)); s = d.cross(up).normalized(); m = kit.mat_plain("feather", (.62, .56, .46), .8, .15, 3.)
    M = kit.Mesh()
    P = [a + d * (i / n) + V((0, 0, .5 * math.sin(math.pi * i / n) * .5)) for i in range(n + 1)]
    w = lambda t, k: 0 if t < .3 else k * math.sin(min(1, (t - .3) / .7) * math.pi) ** .55 * (1 + .1 * math.sin(t * 70))
    for i in range(n):
        for sgn, k in ((1, .34), (-1, .2)):
            t0, t1 = i / n, (i + 1) / n
            M.face([P[i], P[i + 1], P[i + 1] + s * sgn * w(t1, k) + V((0, 0, .05)), P[i] + s * sgn * w(t0, k) + V((0, 0, .05))])
        for sd in (s * .03, -s * .03): M.face([P[i] + sd, P[i + 1] + sd, P[i + 1] + V((0, 0, .05)), P[i] + V((0, 0, .05))])
    o = M.obj("quill", [m], c, 60)
    return o


def coins(c, pts, seed=1):
    r = random.Random(seed); g = kit.mat_plain("gold", (.72, .42, .09), .28, .22, 2.5, 1., .5)
    M = kit.Mesh(); M.lathe([(0, 0), (.33, 0), (.36, .02), (.36, .045), (.33, .06), (.29, .05), (0, .05)], 36, "Z"); src = M.obj("coin", [g], c, 30); src.location = (0, 0, -99)
    for p in pts:
        o = bpy.data.objects.new("coin", src.data); c.objects.link(o); o.location = p[:3]; t = p[3] if len(p) > 3 else .1
        o.rotation_euler = (r.uniform(-t, t), r.uniform(-t, t), r.uniform(0, 6))


def desk(name, sheet, cam, tgt, lens, cand=(-6.9, 2.2), extra=None, ch=.9):
    kit.reset(); c = kit.collection("a"); table(c); x0, x1, y0, y1 = sheet
    paper(c, x0 - .35, x1 + .1, y0 + .2, y1 + .35, (.42, .32, .19), .04, .02, 9.); paper(c, x0, x1, y0, y1)
    fl = candle(c, *cand, ch); ink(c, x1 + 1.2, y1 - 1.4)
    if extra: extra(c)
    world((.020, .030, .055), 1.); kit.camera(cam, tgt, lens)
    moon = light("AREA", (9, 9, 12), 260, (.45, .60, 1.), 5, (0, 0, 0))
    z = .09
    dump(name, paper=px([(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)]), table=px([(-10, 7, 0), (10, 7, 0), (10, -7, 0), (-10, -7, 0)]), flame=px([fl])[0])
    shoot(name + "_dark", .3)
    moon.data.energy *= .35
    light("POINT", fl + V((0, 0, .5)), 900, (1, .60, .30), .35); light("POINT", fl + V((2.5, -2, 6)), 900, (1, .60, .32), 1.5)
    shoot(name + "_lit", .3)


def s_desk():
    desk("desk", (-4.6, 5.6, -3.9, 3.3), (.3, -11.8, 13.4), (.2, -.15, 0), 31, extra=lambda c: quill(c, (6.3, 2.3, 1.3), (9.6, 4.4, 4.6)))


def s_deskclose():
    desk("deskclose", (-4.6, 5.6, -3.9, 3.3), (2.6, -9.6, 4.6), (.6, .3, .2), 42, cand=(-5.0, 4.6), extra=lambda c: quill(c, (6.3, 2.3, 1.3), (9.6, 4.4, 4.6)))


def s_gold():
    kit.reset(); c = kit.collection("a"); table(c); world((.02, .03, .055)); kit.camera((0, -9.5, 7.0), (0, .2, .6), 44)
    M = kit.Mesh(); M.box(-16, 16, -11, 11, .02, .05); cl = M.obj("cloth", [kit.mat_plain("cloth", (.10, .012, .012), .95, .3, 2.)], c)
    L = lambda: (light("POINT", (-5.5, 2.2, 5), 1100, (1, .60, .30), .3), light("AREA", (-2, 7, 7), 900, (1, .70, .42), 6, (0, 0, .8)), light("AREA", (8, 5, 9), 260, (.45, .6, 1.), 4, (0, 0, 0)))
    L(); shoot("gold_bg", .2)
    cl.hide_render = True
    for o in c.objects: o.hide_render = True
    M = kit.Mesh(); M.lathe([(0, .25), (1.1, .25), (1.2, .0), (1.45, 0), (1.4, .3), (2.2, .55), (3.0, 1.15), (3.25, 1.28), (3.2, 1.36), (2.9, 1.28), (2.1, .72), (1.2, .5), (0, .46)], 72, "Z")
    M.obj("dish", [kit.mat_plain("dishbrass", (.44, .27, .10), .3, .3, 1.2, 1., .3)], c, 40)
    r = random.Random(7); P = []
    for i in range(330):
        a = r.uniform(0, 6.283); q = 2.3 * math.sqrt(r.random()); top = 1.0 + 1.25 * (1 - (q / 2.6) ** 2)
        P.append((q * math.cos(a), q * math.sin(a), max(.95 + .25 * (q / 2.3) ** 2, top - r.random() ** 2 * .5), .5))
    coins(c, P); shoot("gold_dish", .2, True)


def s_chest():
    kit.reset(); c = kit.collection("a"); table(c); world((.02, .03, .055)); kit.camera((.6, -9.2, 14.5), (0, .5, .9), 40)
    w = kit.mat_wood("chest", (.15, .075, .035)); wy = kit.mat_wood("chesty", (.14, .07, .032), 1); iron = kit.mat_plain("iron", (.05, .048, .045), .5, .3, 2., 1.)
    M = kit.Mesh(); X, Y, h, t = 4.4, 2.7, 2.1, .32
    M.box(-X, X, -Y, -Y + t, 0, h); M.box(-X, X, Y - t, Y, 0, h); M.box(-X, X, -Y, Y, 0, .3); M.obj("box", [w], c)
    M = kit.Mesh(); M.box(-X, -X + t, -Y + t, Y - t, 0, h); M.box(X - t, X, -Y + t, Y - t, 0, h); M.obj("ends", [wy], c)
    M = kit.Mesh()
    for x in (-2.9, 0, 2.9): M.box(x - .28, x + .28, -Y - .06, -Y, 0, h + .05); M.box(x - .28, x + .28, -Y - .06, -Y + t, h, h + .06); M.box(x - .28, x + .28, Y - t, Y + .06, h, h + .06)
    M.obj("straps", [iron], c)
    M = kit.Mesh()                                      # lid leaning back
    for i in range(10):
        a0, a1 = math.pi * i / 10, math.pi * (i + 1) / 10; f = lambda a: (Y + .1 + 1.3 * math.sin(a) + .9, h + .1 + 2.6 - 2.6 * math.cos(a))
        (ya, za), (yb, zb) = f(a0), f(a1); M.face([(-X, ya, za), (X, ya, za), (X, yb, zb), (-X, yb, zb)])
    M.face([(-X, Y + .9, h + .1), (X, Y + .9, h + .1), (X, Y + 1.0, h + 5.3), (-X, Y + 1.0, h + 5.3)]); M.obj("lid", [w], c)
    coins(c, [(-1.1, -.6, .32, .03), (-.7, -.2, .32, .03), (-.85, -.4, .39, .12), (.9, .5, .32, .03), (1.6, -.9, .32, .03), (.2, -1.2, .32, .03), (2.7, .8, .32, .03)])
    fl = candle(c, -6.4, 1.6, 2.6); light("POINT", fl + V((.6, 0, 1.6)), 1700, (1, .60, .30), .3); light("AREA", (-1, 3, 11), 420, (1, .66, .38), 5, (0, 0, 0)); light("AREA", (8, 4, 12), 260, (.45, .6, 1.), 4, (0, 0, 0))
    dump("chest", flame=px([fl])[0]); shoot("chest", .35)


# ---------------------------------------------------------------- halls and figures (1 unit = 1 m)
_look, _held = S.look, S.held
def dress(**over):
    """Unarmed civilians from the soldier kit: overrides of the look table, no weapon in hand."""
    S.look = lambda k, v: {**_look(k, v), "quiver": 0, "side": None, **over}; S.held = lambda k, v, a: (None, None)
    S._lib.clear() if hasattr(S, "_lib") else None


def undress(): S.look, S.held = _look, _held; S._lib.clear() if hasattr(S, "_lib") else None


ROBE = dict(skirt=.88, tuck=0., baggy=1.0, plate=None, quilt=0)


def stone_mats():
    return kit.mat_masonry("hall", (.30, .26, .21), band_every=0, course=.42, block=.9), kit.mat_plain("floor", (.10, .085, .07), .38, .35, .8), kit.mat_plain("marble", (.28, .25, .21), .45, .3, 2.)


def column(M, x, y, r, h):
    M.box(x - r * 1.5, x + r * 1.5, y - r * 1.5, y + r * 1.5, 0, .3); M.lathe([(r * 1.35, .3), (r * 1.35, .42), (r * 1.05, .55), (r, .7), (r * .9, h - .7), (r, h - .62), (r * 1.1, h - .55), (r * 1.7, h - .1)], 28, "Z", (x, y, 0)); M.box(x - r * 1.75, x + r * 1.75, y - r * 1.75, y + r * 1.75, h - .1, h + .12)


def arcade(M, x, y0, y1, bay, h, top, t=.9):
    """Wall of round arches along Y above columns."""
    y = y0
    while y < y1 - .1:
        n = 14; r = bay / 2 - .3; cy = y + bay / 2
        prev = (y, h)
        for i in range(n + 1):
            a = math.pi - math.pi * i / n; p = (cy + r * math.cos(a), h + r * math.sin(a))
            for s in (-1, 1): M.face([(x + s * t / 2, *prev), (x + s * t / 2, *p), (x + s * t / 2, p[0], top), (x + s * t / 2, prev[0], top)][::s])
            M.face([(x - t / 2, *prev), (x + t / 2, *prev), (x + t / 2, *p), (x - t / 2, *p)]); prev = p
        for s in (-1, 1): M.face([(x + s * t / 2, *prev), (x + s * t / 2, y + bay, h), (x + s * t / 2, y + bay, top), (x + s * t / 2, prev[0], top)][::s])
        y += bay


def glow(c, pts, col, k, name="glow"):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); n = kit._N(m)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=(*col, 1), Strength=k).outputs[0])
    M = kit.Mesh(); [M.face(p) for p in pts]; return M.obj(name, [m], c)


def s_throne():
    kit.reset(); c = kit.collection("a"); st, fl, ma = stone_mats(); world((.03, .035, .05))
    M = kit.Mesh(); M.box(-9, 9, -14, 9, -.4, 0); M.obj("floor", [fl], c)
    M = kit.Mesh(); M.box(-9, -1.6, 7, 8, 0, 10); M.box(1.6, 9, 7, 8, 0, 10); M.box(-1.6, 1.6, 7, 8, 0, 1.5); M.box(-1.6, 1.6, 7, 8, 7.4, 10); M.box(-9, -8.6, -14, 8, 0, 10); M.box(8.6, 9, -14, 8, 0, 10); M.obj("walls", [st], c)
    M = kit.Mesh()
    for y in (-8, -4, 0, 4):
        for x in (-5.2, 5.2): column(M, x, y, .42, 6)
    M.obj("cols", [ma], c, 40); M = kit.Mesh()
    for x in (-5.2, 5.2): arcade(M, x, -12, 8, 4, 6.1, 10)
    M.obj("arc", [st], c)
    glow(c, [[(-1.6, 8.3, 1.5), (1.6, 8.3, 1.5), (1.6, 8.3, 7.4), (-1.6, 8.3, 7.4)]], (1, .72, .42), 1.5)
    red = kit.mat_plain("carpet", (.16, .015, .014), .95, .4, 3.); gold = kit.mat_plain("tg", (.40, .22, .06), .35, .3, 1.5, 1.); wd = kit.mat_wood("tw", (.10, .04, .02), 2)
    M = kit.Mesh(); M.box(-2.6, 2.6, 1.6, 6.4, 0, .22); M.box(-2.0, 2.0, 2.3, 6.4, .22, .44); M.obj("dais", [ma], c)
    M = kit.Mesh(); M.box(-.9, .9, -14, 1.58, 0, .02); M.box(-.9, .9, 1.55, 2.3, .22, .24); M.box(-.9, .9, 2.27, 6, .44, .46); M.obj("carpet", [red], c)
    M = kit.Mesh(); M.box(-1.25, 1.25, 3.7, 5.1, .44, 1.05); M.box(-1.35, -1.05, 3.6, 5.2, .44, 1.75); M.box(1.05, 1.35, 3.6, 5.2, .44, 1.75); M.box(-1.35, 1.35, 5.0, 5.25, .44, 2.55); M.obj("throne", [wd], c)
    M = kit.Mesh(); M.lathe([(0, -.13), (.5, -.13), (.5, .13), (0, .13)], 40, "Y", (0, 5.12, 2.6))
    for x in (-1.2, 1.2): M.lathe([(.16, 0), (.2, .12), (.12, .25), (.2, .4), (.1, .6), (0, .75)], 20, "Z", (x, 3.75, 1.75)); M.lathe([(.14, 0), (.22, .2), (.1, .5), (0, .8)], 20, "Z", (x, 5.12, 2.55))
    M.obj("tgold", [gold], c, 40); M = kit.Mesh(); M.box(-1.0, 1.0, 3.72, 5.0, 1.05, 1.25); M.obj("seat", [red], c)
    dress(**ROBE, hat="turban", beard=0); b = S.spawn(c, "azap", "idle", (0, 0, 0), 270, 10, 0, 3); b.location = (0, 2.75, .46); b.scale = (.80,) * 3
    light("AREA", (0, 7.6, 6), 1500, (1, .76, .46), 3, (0, -4, 0)); light("SPOT", (0, 11, 11), 60000, (1, .72, .42), .3, (0, 0, 0), 30, .3)
    light("AREA", (-7, -9, 5), 90, (.45, .6, 1), 4, (0, 2, 1)); light("POINT", (3.6, .4, 2.4), 130, (1, .58, .28), .2); light("POINT", (-3.6, .4, 2.4), 170, (1, .58, .28), .2)
    kit.camera((1.0, -6.6, 1.35), (-.1, 4, 2.15), 36); shoot("throne", .5)


def s_door():
    """Dark chamber with a lit doorway; Halil is a separate walking loop with alpha."""
    kit.reset(); c = kit.collection("a"); st, fl, ma = stone_mats(); world((.012, .017, .03))
    M = kit.Mesh(); M.box(-9, 9, -12, 14, -.4, 0); M.obj("floor", [fl], c)
    from build_walls import Fr
    M = kit.Mesh(); r, sp = 1.05, 2.1; n = 18; T = 5.2
    M.box(-9, -r, 4, 4.8, 0, T); M.box(r, 9, 4, 4.8, 0, T); prev = (-r, sp)
    for i in range(1, n + 1):
        a = math.pi - math.pi * i / n; p = (r * math.cos(a), sp + r * math.sin(a))
        M.face([(prev[0], 4, prev[1]), (p[0], 4, p[1]), (p[0], 4, T), (prev[0], 4, T)]); M.face([(prev[0], 4, prev[1]), (prev[0], 4.8, prev[1]), (p[0], 4.8, p[1]), (p[0], 4, p[1])]); prev = p
    M.box(-9, -8.6, -12, 4, 0, T); M.box(8.6, 9, -12, 4, 0, T); M.box(-3.2, -2.8, 4.8, 14, 0, T); M.box(2.8, 3.2, 4.8, 14, 0, T); M.box(-3.2, 3.2, 13, 13.4, 0, T); M.obj("walls", [st], c)
    light("POINT", (.6, 9.5, 3.0), 1500, (1, .60, .28), .25); light("SPOT", (0, 11.5, 2.9), 5200, (1, .62, .30), .2, (0, 0, .2), 60, .5); light("AREA", (-6, -6, 5), 30, (.4, .55, 1), 4, (0, 2, 0))
    kit.camera((-1.9, -6.2, 1.5), (.1, 4, 1.65), 34); dump("door", feet=px([(0, y, 0) for y in (7, 5, 3, 1, -1)]), heads=px([(0, y, 1.9) for y in (7, 5, 3, 1, -1)])); shoot("door", .4)
    # figure
    kit.reset(); c = kit.collection("a"); world((.05, .055, .07)); dress(**ROBE, hat="turban", beard=1)
    S.spawn(c, "azap", "march", (0, 0, 0), 270, 0, 0, 3, travel=False)
    light("SPOT", (.6, 6, 3), 900, (1, .60, .28), .2, (0, 0, 1), 60); light("SPOT", (-2, 5, 2.5), 500, (1, .60, .28), .2, (0, 0, 1), 60); light("AREA", (-4, -4, 3), 14, (.5, .6, 1), 2, (0, 0, 1))
    kit.camera((-.9, -4.6, 1.4), (0, 0, 1.0), 50); sc = bpy.context.scene
    for f in range(1, 33 if not SMALL else 3): sc.frame_set(f); shoot(f"halil_{f:02d}", .3, True, 540, 760, 12)


def s_giust():
    """Genoese in plate on the inner wall-walk, seen from behind against a low sun; no face shown. Background and figure separate."""
    import build_walls as BW
    kit.HAZE_DIST = 4200.; kit.reset(); c = kit.collection("a"); BW.build(c, -120, 160, damage=0., city=False)
    kit.lighting(sun_elev=6, sun_az=247, strength=8.0, sky=.42); f = kit.collection("f")
    S.look = _look; S.held = _held; S.spawn(f, "genoese", "idle", (31.2, 1.5, BW.IW_WALK), 275, 12, 1, 0)
    kit.camera((30.6, 6.0, 13.35), (28.6, -6, 13.15), 36)
    f.hide_render = True; shoot("giust_bg", .15); f.hide_render = False; c.hide_render = True; shoot("giust_fig", .15, True); kit.HAZE_DIST = 1e7


def s_armour():
    kit.reset(); c = kit.collection("a"); world((.012, .014, .02)); S.look = lambda k, v: {**_look(k, v), "side": None}; S.held = lambda k, v, a: (None, None)
    S.spawn(c, "genoese", "idle", (0, 0, 0), 285, 12, 1, 0)
    light("AREA", (-2.6, 1.6, 2.6), 170, (1, .62, .32), 1.0, (0, 0, 1.1)); light("AREA", (2.6, 1.8, 2.4), 150, (.55, .70, 1), 1.0, (0, 0, 1.1)); light("AREA", (-2.4, -2.6, 1.0), 26, (1, .7, .45), 1.2, (0, 0, .9))
    kit.camera((0, -5.2, 1.35), (0, 0, 1.26), 118); shoot("armour", .5, True, 1500, 1500)
    dump("armour", cam="square 1500: x,y fractions", pts=[[round(q.x, 4), round(1 - q.y, 4)] for q in (wcv(bpy.context.scene, bpy.context.scene.camera, V(p)) for p in ((0, -.15, 1.32), (.30, 0, 1.2), (-.2, 0, 1.36), (0, -.1, 1.02)))])


def sea(name, ships, az, elev, cam, tgt, lens, exp, night=False, chop=.4, layers=True):
    import build_ships as B
    kit.HAZE_DIST = 4200.; kit.reset(); B._CACHE.clear(); c = kit.collection("sea"); f = kit.collection("ships")
    if night:
        kit.lighting(sun_elev=elev, sun_az=az, strength=.9, sky=.045, warm=(.55, .70, 1.))
        r = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "VALTORGB")
        for k in r.color_ramp.elements: k.color = [k.color[i] * (.35, .52, 1.)[i] for i in range(3)] + [1]
    else: kit.lighting(sun_elev=elev, sun_az=az, strength=5., sky=.62)
    B.build_sea(c, chop=chop, foam=.35)
    for i, s in enumerate(ships):
        if s[0] == "round": g = B.build_roundship(f, f"r{i}", sail=s[4], flag=s[5], lod=s[6], livery=s[7]); B.float_at(g, s[1], s[2], math.radians(s[3]), B.DRAFT_ROUND, 0, 0); B.build_wake(f, g, chop, 31, 4.6, .8)
        else: g = B.build_galley(f, f"g{i}", sail=s[4], oars=s[5], lod=s[6]); B.float_at(g, s[1], s[2], math.radians(s[3]), B.DRAFT_GALLEY, 0, 0); B.build_wake(f, g, chop, 25, 1.75, .6)
    kit.camera(cam, tgt, lens); B.water_reflections(); eevee(); shootf = lambda n: kit.render(os.path.join(OUT, n), W, H, 24, exp)
    bpy.context.scene.render.film_transparent = False; bpy.context.scene.render.image_settings.color_mode = "RGB"
    N = 12 if name == "x" else 1
    shootf(name); kit.HAZE_DIST = 1e7


def s_twoships(): sea("twoships", [("round", 0, 0, 200, "set", "genoa", 0, "ochre"), ("round", 46, 4, 200, "set", "genoa", 0, "dark")], 110, 9, (-44, -40, 5.5), (6, 8, 11), 34, .2)
def s_fourships(): sea("fourships", [("round", -7, 9, 215, "set", "genoa", 0, "red"), ("round", 37, 1, 214, "set", "empire", 0, "empire"), ("round", 25, 64, 213, "set", "genoa", 1, "ochre"), ("round", 104, 13, 212, "set", "genoa", 1, "dark")], 200, 14, (-52, -46, 7), (16, 8, 10), 30, .2)
def s_nightship(): sea("nightship", [("galley", 0, 0, 20, "set", "drive", 0)], 60, 14, (-30, -46, 5.0), (7.5, -7.5, 9), 32, 1.35, True, .3)
def s_emptysea(): sea("emptysea", [], 90, 5, (0, -60, 5.0), (0, 40, 9), 30, .1, False, .3)


def nave(c):
    st, fl, ma = stone_mats(); M = kit.Mesh(); M.box(-16, 16, -26, 13, -.4, 0); M.obj("floor", [fl], c)
    M = kit.Mesh(); M.box(-16, -2.6, 12, 13, 0, 24); M.box(2.6, 16, 12, 13, 0, 24); M.box(-2.6, 2.6, 12, 13, 7.6, 24); M.box(-16, -15.4, -26, 12, 0, 24); M.box(15.4, 16, -26, 12, 0, 24); M.obj("walls", [st], c)
    M = kit.Mesh()
    for y in range(-24, 13, 5):
        for x in (-8.5, 8.5): column(M, x, y, .55, 7)
    M.obj("cols", [ma], c, 40); M = kit.Mesh()
    for x in (-8.5, 8.5): arcade(M, x, -24, 11, 5, 7.1, 13)
    M.obj("arc", [st], c)
    wd = kit.mat_wood("dw", (.12, .055, .026), 2); ir = kit.mat_plain("di", (.05, .045, .04), .5, .3, 2., 1.)
    M = kit.Mesh()
    for i in range(10): x = -2.6 + i * .52; M.box(x + .015, x + .505, 12.3, 12.5, 0, 7.6)
    M.box(-2.6, 2.6, 12.45, 12.6, 0, 7.6); M.obj("door", [wd], c)
    M = kit.Mesh()
    for z in (.7, 2.4, 4.4, 6.6): M.box(-2.5, -.1, 12.22, 12.3, z, z + .16); M.box(.1, 2.5, 12.22, 12.3, z, z + .16)
    M.obj("iron", [ir], c); M = kit.Mesh(); M.box(-3.1, 3.1, 11.95, 12.22, 1.5, 1.86); M.box(-3.1, 3.1, 11.95, 12.22, 3.2, 3.5); M.obj("bars", [kit.mat_wood("bw", (.17, .085, .04))], c)


def people(c, area, n, seed, heading):
    undress(); dress(); S.crowd(c, "woman", "idle", area, n, seed=seed, heading=heading, lod=0)
    dress(**ROBE); S.crowd(c, "gunner", "idle", area, n * 2 // 3, seed=seed + 1, heading=heading, lod=0)


def s_nave():
    kit.reset(); c = kit.collection("a"); nave(c); world((.012, .016, .026)); people(c, (-7, -8, 7, 10.2), 110, 3, 90)
    for x, y in ((-6.6, 4), (6.6, 1), (-6.6, -5), (6.9, 9)): light("POINT", (x, y, 3.0), 260, (1, .52, .2), .2)
    light("SPOT", (12, -6, 22), 26000, (.75, .82, 1), .4, (-1, 6, 0), 26, .4); light("AREA", (0, -14, 14), 260, (.5, .65, 1), 8, (0, 8, 2))
    kit.camera((-2.2, -15.5, 4.3), (.3, 10, 3.4), 30); shoot("nave", .8)


def s_dome():
    """Looking up from the crowd into the empty light."""
    kit.reset(); c = kit.collection("a"); nave(c); world((.012, .016, .026)); st, _, _ = stone_mats(); R = 8.6; M = kit.Mesh(); seg = 40; cy = 0
    M.lathe([(R + 1, 13), (R, 13), (R, 14.2)], seg, "Z", (0, cy, 0))
    for i in range(seg):
        if i % 2 == 0:
            a, b = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg; M.face([(R * math.cos(a), cy + R * math.sin(a), 14.2), (R * math.cos(b), cy + R * math.sin(b), 14.2), (R * math.cos(b), cy + R * math.sin(b), 17), (R * math.cos(a), cy + R * math.sin(a), 17)])
    M.lathe([(R, 17), (R * .97, 18.6), (R * .87, 20.4), (R * .7, 22), (R * .45, 23.3), (R * .2, 23.9), (0, 24)], seg, "Z", (0, cy, 0)); M.obj("dome", [st], c, 40)
    w = []
    for i in range(1, seg, 2):
        a, b = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg; q = R + .15; w.append([(q * math.cos(a), cy + q * math.sin(a), 14.2), (q * math.cos(b), cy + q * math.sin(b), 14.2), (q * math.cos(b), cy + q * math.sin(b), 17), (q * math.cos(a), cy + q * math.sin(a), 17)])
    glow(c, w, (.80, .88, 1.), 5.); people(c, (-5, -4.5, 5, 6), 60, 5, 90)
    light("POINT", (0, cy, 15.5), 5200, (.75, .84, 1), 2.); light("SPOT", (7, -4, 18), 9000, (.8, .88, 1), .3, (-3, 4, 0), 24, .5); light("POINT", (-6, 3, 3), 220, (1, .52, .2), .2); light("POINT", (6, 6, 3), 220, (1, .52, .2), .2)
    kit.camera((.8, -10.5, 1.5), (0, 3.2, 8.6), 21); shoot("dome", .5)


def s_barred():
    kit.reset(); c = kit.collection("a"); nave(c); world((.014, .018, .03)); f = kit.collection("f"); people(f, (-3.6, 5.6, 3.6, 8.2), 16, 8, 90)
    light("POINT", (-4.2, 9.0, 2.6), 170, (1, .52, .2), .2); light("POINT", (4.6, 8.0, 2.8), 120, (1, .52, .2), .2); light("AREA", (0, -4, 9), 60, (.5, .65, 1), 5, (0, 12, 3))
    kit.camera((-1.2, 1.2, 1.7), (.1, 12, 3.0), 30); dump("barred", door=px([(-2.6, 12.3, 7.6), (2.6, 12.3, 7.6), (2.6, 12.3, 0), (-2.6, 12.3, 0)]), seam=px([(0, 12.3, 7.6), (0, 12.3, 0)]))
    f.hide_render = True; shoot("barred", .7); f.hide_render = False; c.hide_render = True; shoot("barred_people", .7, True)


def s_family():
    """Four figures from behind at the end of a dark passage; adults and children on separate layers."""
    kit.reset(); c = kit.collection("a"); st, fl, ma = stone_mats(); world((.010, .013, .02)); M = kit.Mesh(); M.box(-6, 6, -10, 30, -.4, 0); M.obj("floor", [fl], c)
    r, sp, n, T = 2.3, 3.0, 20, 9.; M = kit.Mesh(); M.box(-9, -r, 5, 6.2, 0, T); M.box(r, 9, 5, 6.2, 0, T); prev = (-r, sp)
    for i in range(1, n + 1):
        a = math.pi - math.pi * i / n; p = (r * math.cos(a), sp + r * math.sin(a)); M.face([(prev[0], 5, prev[1]), (p[0], 5, p[1]), (p[0], 5, T), (prev[0], 5, T)]); M.face([(prev[0], 5, prev[1]), (prev[0], 6.2, prev[1]), (p[0], 6.2, p[1]), (p[0], 5, p[1])]); prev = p
    M.box(-6, -5.6, -10, 5, 0, T); M.box(5.6, 6, -10, 5, 0, T); M.obj("walls", [st], c)
    glow(c, [[(-9, 24, -1), (9, 24, -1), (9, 24, 12), (-9, 24, 12)]], (1, .74, .46), 1.6); light("SPOT", (1.5, 22, 9), 60000, (1, .72, .42), .4, (0, 0, 0), 40, .4); light("AREA", (-3, -7, 5), 18, (.45, .6, 1), 4, (0, 2, 1))
    kit.camera((0, -7.2, 1.35), (0, 5, 2.0), 32); shoot("family_bg", .4); c.hide_render = True
    L = [("man", [("gunner", 0, (-1.15, 1.6), 1., ROBE)]), ("woman", [("woman", 0, (-.35, 1.9), .97, {})]), ("kids", [("woman", 0, (.42, 1.7), .66, {}), ("gunner", 1, (.98, 1.9), .76, dict(skirt=.5, hat=None))])]
    for nm, men in L:
        g = kit.collection(nm)
        for k, v, (x, y), s, o in men:
            undress(); dress(**{**o, "hat": "skullcap" if k == "gunner" else "veil"}); q = S.spawn(g, k, "march", (0, 0, 0), 90, int(s * 50) + int(x * 9), v, v, travel=False); q.location = (x, y, 0); q.scale = (s,) * 3
        R = bpy.context.scene.render; R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = .28, .72, .10, .60
        for f in range(1, 33 if not SMALL else 2): bpy.context.scene.frame_set(f); shoot(f"family_{nm}_{f:02d}", .4, True, samples=12)
        g.hide_render = True


def s_pillow():
    kit.reset(); c = kit.collection("a"); world((.012, .016, .03)); st, fl, ma = stone_mats()
    M = kit.Mesh(); M.box(-30, 30, 9, 10, -8, 30); M.obj("wall", [kit.mat_plain("plaster", (.13, .085, .055), .9, .35, .25)], c)
    M = kit.Mesh(); M.box(-20, 20, -6, 8.8, -3, 0); M.obj("divan", [kit.mat_plain("silk", (.13, .013, .016), .7, .35, .6, 0, .5)], c)
    def cushion(loc, rot, s, col):
        n = 28; M = kit.Mesh(); from mathutils import noise
        def P(i, j, k):
            u, v = i / n * 2 - 1, j / n * 2 - 1; b = ((1 - u ** 4) * (1 - v ** 4)) ** .42; pin = 1 - .10 * (abs(u * v)) ** 0 * (1 - max(abs(u), abs(v)) ** 2) * 0
            z = b * (.95 + .22 * noise.noise((u * 2.2, v * 2.2, s))) - (.42 * math.exp(-((u - .15) ** 2 + (v - .05) ** 2) * 5) if k > 0 else 0)
            q = 1 - .09 * (1 - abs(u)) * abs(v) ** 6; q2 = 1 - .09 * (1 - abs(v)) * abs(u) ** 6
            return (u * 3.4 * q2, v * 2.3 * q, k * z)
        for k in (1, -1):
            for i in range(n):
                for j in range(n): M.face([P(i, j, k), P(i + 1, j, k), P(i + 1, j + 1, k), P(i, j + 1, k)][::k])
        o = M.obj("cushion", [kit.mat_plain("cu%s" % s, col, .75, .22, .8, 0, .4)], c, 70); o.location = loc; o.rotation_euler = rot
    cushion((-3.6, 1.6, 1.0), (.12, -.08, .35), 1., (.30, .19, .075)); cushion((3.9, 5.2, 1.6), (.75, .1, -.25), 2., (.028, .05, .085))
    fl = candle(c, -7.6, 6.2, 1.5); light("POINT", fl + V((.5, -1.2, .8)), 1300, (1, .60, .30), .35); light("AREA", (-3, -6, 9), 260, (1, .62, .34), 4, (-1, 2, 0)); light("AREA", (12, -2, 13), 420, (.42, .58, 1), 3, (-2, 2, 0))
    kit.camera((0, -13.5, 6.6), (0, 2, 2.0), 32); dump("pillow", flame=px([fl])[0]); shoot("pillow", .4)


def wallview(name, damage, look, cam, tgt, lens, exp, men=None, city=True):
    import build_walls as BW
    kit.HAZE_DIST = 1500.; kit.reset(); c = kit.collection("a"); BW.build(c, damage=damage, city=city, bridge=False); kit.lighting(**look)
    if men: men(c, BW)
    kit.camera(cam, tgt, lens); shoot(name, exp); kit.HAZE_DIST = 1e7


def s_dusk():
    def men(c, BW): undress(); S.spawn(c, "byzantine_standard", "idle", (12, 2.2, BW.IW_WALK), 200, 0, 1, 0); S.spawn(c, "byzantine", "idle", (25, 1.6, BW.IW_WALK), 240, 20, 0, 0)
    wallview("dusk", 0., dict(sun_elev=4, sun_az=200, strength=2.2, sky=.22, warm=(1, .48, .24)), (38, -34, 6), (4, -4, 13), 30, .3, men, False)
def s_ruin(): wallview("ruin", 1., dict(sun_elev=9, sun_az=70, strength=4.5, sky=.5, warm=(1, .72, .46)), (50, -47, 4.6), (66, -8, 7), 28, .95)


def s_quill():
    """Feather seen flat, tip at the lower left."""
    kit.reset(); c = kit.collection("a"); world((.30, .26, .20)); quill(c, (0, 0, 0), (4.4, 7.0, 0)); light("AREA", (-7, -2, 7), 900, (1, .72, .45), 3, (2, 3, 0)); kit.camera((2.2, 3.5, 24), (2.2, 3.5, 0), 72)
    bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y = 1000
    q = wcv(bpy.context.scene, bpy.context.scene.camera, V((0, 0, 0))); shoot("quill", .2, True, 1000, 1000); q = wcv(bpy.context.scene, bpy.context.scene.camera, V((0, 0, 0))); dump("quill", tip=[round(q.x, 4), round(1 - q.y, 4)])


if __name__ == "__main__":
    for a in A:
        if not a.startswith("--"): globals()["s_" + a]()
