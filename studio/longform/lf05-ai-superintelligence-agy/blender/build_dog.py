"""LF05 robot dog, its test room, the DOG SHUTDOWN button, the person who presses it, and the dog's own lens view. Owner: dog.
Our own design (no brand): two shells joined by a dark ribbed waist, a flat grey pack on the back, a short neck, a small head with one round lens under a brow.

    import build_dog as D                                        # after shotlib
    room = D.test_room(c, mood="day"|"strip")                    # x -4.5..4.5, y -3.5..3.5, h 3.4; high windows in the wall y = +3.5. Returns the view exposure.
    btn  = D.button_stand(c, (0, .75, 0), press=[(40, 0), (44, 1), (70, 1), (80, 0)])       # faces -Y; btn.top = middle of the red cap (world); press 1 = 12 mm down
    man  = D.person(c, btn, press=40, release=70)                # beside the stand; frame shoulders-down or from behind, never the face. man.hand_at("R", f). btn may be anything with .top: a lower top gives a kneeling worker (his legs are under the floor, keep them out of the frame); push=0 only rests the palm
    dog  = D.Dog(c, (x, y), heading, F, acts=[...], look=[...], light=[...], at=1)          # stands or walks with the body over (x, y) at frame `at`
        acts   ("walk", f0, f1, metres[, turn_deg])   ("pause", f0, f1, "FR")  inside a walk: at rest f0..f1 with that paw in the air (FL FR HL HR)
               ("turn", f0, f1, degrees)   ("fold", f0, f1)   ("unfold", f0, f1)   ("off", f)  light out and head down over 20 frames
        look   [(frame, yaw left+, pitch up+)] or [(frame, (x, y, z))] a world point, or [(frame, None)] ahead; each takes 14 frames
        light  [(frame, "white"|"amber"|"off")]
        dog.lens_at(f), dog.head_dir(f), dog.back_at(f), dog.foot_at("FR", f) -> world;  dog.steps = [(foot, lift frame, land frame)] for sound;  dog.slide() = worst movement of a planted foot in mm
        Walks may begin before frame 1 or end after F, so a shot can cut in and out of a moving dog. About .45-.55 m/s looks right (15-18 mm a frame).
    D.lens_view(c, dog, F)                                       # the camera inside the lens: 32 mm, round soft edge. Hides the head. Then GRADE(), then D.lens_finish() for the slight distortion

SIZES  back .40 m, lens c. .47 m, length .62 m, width .31 m. Hips x +-.19, y +-.12; bones .185 + .195.
PREVIEWS  run_blender.py blender/build_dog.py sheet=a,b,c hero=still slide qa low
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Matrix as M4, Vector as V, Quaternion
import kit
PI = math.pi
def sst(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ materials that stick to moving parts (object space)
def paint(name, color, rough=.45, metallic=0., vary=.10, scale=9., bump=.0, coat=0., grime=0., fine=140.):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, n = kit._start(name); p = n("ShaderNodeTexCoord").outputs["Object"]
    a = n("ShaderNodeTexNoise", Vector=p, Scale=scale, Detail=5.).outputs[0]; b = n("ShaderNodeTexNoise", Vector=p, Scale=fine, Detail=2.).outputs[0]
    col = n.mix(n.ramp(a, .3, .7), kit._rgba([c * (1 - vary) for c in color]), kit._rgba([min(1, c * (1 + vary)) for c in color]))
    if grime:      # dust and scuffs in patches
        g = n.math("MULTIPLY", n.ramp(n("ShaderNodeTexNoise", Vector=p, Scale=scale * 2.7, Detail=8., Roughness=.7).outputs[0], .52, .74), grime); col = n.mix(g, col, (.17, .15, .125, 1))
    r = n.math("ADD", rough - .07, n.math("MULTIPLY", a, .14)); kw = {}
    if bump: kw["Normal"] = n("ShaderNodeBump", Strength=bump, Distance=.0006, Height=b).outputs[0]
    s = n("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=r, Metallic=metallic, Coat_Weight=coat, Coat_Roughness=.12, **kw); n("ShaderNodeOutputMaterial", Surface=s.outputs[0]); return m


def lamp_mat(name):
    m, n = kit._start(name); e = n("ShaderNodeEmission", Color=(1, 1, 1, 1), Strength=0.); n("ShaderNodeOutputMaterial", Surface=e.outputs[0]); return m, e


def dog_mats():
    glass, n = kit._start("dog_lens"); f = n("ShaderNodeLayerWeight", Blend=.35).outputs["Facing"]
    b = n("ShaderNodeBsdfPrincipled", Base_Color=n.mix(n.ramp(f, .1, .8), (.004, .006, .007, 1), (.030, .060, .062, 1)), Roughness=.03, Specular_IOR_Level=.9, Coat_Weight=1., Coat_Roughness=.01); n("ShaderNodeOutputMaterial", Surface=b.outputs[0])
    return [paint("dog_white", (.62, .585, .52), .40, vary=.05, bump=.10, coat=.12, grime=.35), paint("dog_grey", (.200, .183, .160), .48, vary=.08, bump=.18, coat=.05, grime=.25), paint("dog_dark", (.020, .021, .022), .50, vary=.2, bump=.2),
            paint("dog_metal", (.42, .41, .39), .30, 1., vary=.10), paint("dog_rubber", (.016, .016, .016), .82, vary=.3, bump=.5, grime=.4), glass]
WHITE, GREY, DARK, METAL, RUBBER, LENS, LIGHT = range(7)


def _slopes(x, S):
    """Slopes that never overshoot between stations."""
    g = np.diff(S, axis=0) / np.diff(x)[:, None]
    if len(x) == 2: return np.array([g[0], g[0]])
    a, b = g[:-1], g[1:]; mid = np.where(a * b > 0, 2 * a * b / (a + b + np.where(a + b == 0, 1, 0)), 0); return np.concatenate([g[:1], mid, g[-1:]])


# ------------------------------------------------------------------ mesh pieces: every piece is closed and has soft edges
class Part:
    def __init__(s): s.v, s.f, s.uv, s.m = [], [], [], []
    def grid(s, G, mat, caps=True):
        """G (rings, points, 3), closed round; caps close both ends."""
        G = np.asarray(G, float); a, b, _ = G.shape; o = len(s.v); s.v += [tuple(p) for p in G.reshape(-1, 3)]
        for i in range(a - 1):
            for j in range(b):
                k = (j + 1) % b; s.f.append((o + i * b + j, o + i * b + k, o + (i + 1) * b + k, o + (i + 1) * b + j)); s.uv += [(j / b, i / a), ((j + 1) / b, i / a), ((j + 1) / b, (i + 1) / a), (j / b, (i + 1) / a)]; s.m.append(mat)
        if caps:
            for i in (0, a - 1): s.f.append(tuple(o + i * b + j for j in range(b))); s.uv += [(.5 + .5 * math.cos(2 * PI * j / b), .5 + .5 * math.sin(2 * PI * j / b)) for j in range(b)]; s.m.append(mat)
    def loft(s, st, mat, axis="x", bevel=.006, m=40, k=5):
        """st: [(along, centre u, centre v, half u, half v, squareness)]; axis x: u = y, v = z;  z: u = x, v = y;  y: u = x, v = z."""
        st = np.array(st, float); x = st[:, 0]; D = _slopes(x, st)
        t = np.linspace(x[0], x[-1], (len(x) - 1) * k + 1); b = min(bevel, (x[-1] - x[0]) * .45); q = np.linspace(0, PI / 2, 5)
        L = [(x[0] + b * (1 - math.cos(a)), b * (1 - math.sin(a))) for a in q] + [(a, 0.) for a in t if x[0] + b * 1.05 < a < x[-1] - b * 1.05] + [(x[-1] - b * (1 - math.cos(a)), b * (1 - math.sin(a))) for a in q[::-1]]
        th = (np.arange(m) + .5) * 2 * PI / m; c, si = np.cos(th), np.sin(th); G = []
        for a, inset in L:
            i = int(np.clip(np.searchsorted(x, a) - 1, 0, len(x) - 2)); h = x[i + 1] - x[i]; u = (a - x[i]) / h
            _, cu, cv, w, hh, n = (2 * u ** 3 - 3 * u * u + 1) * st[i] + (u ** 3 - 2 * u * u + u) * h * D[i] + (3 * u * u - 2 * u ** 3) * st[i + 1] + (u ** 3 - u * u) * h * D[i + 1]
            w, hh = max(w - inset, 1e-4), max(hh - inset, 1e-4); r = (np.abs(c) ** n + np.abs(si) ** n) ** (-1 / n); U, W = cu + c * r * w, cv + si * r * hh; A = np.full(m, a)
            G.append(np.stack(dict(x=(A, U, W), z=(U, W, A), y=(U, A, W))[axis], 1))
        s.grid(G, mat)
    def lathe(s, prof, mat, axis="y", at=(0, 0, 0), m=36, sign=1):
        """prof [(radius, along)]; first and last radius are capped flat (use a small radius for a point)."""
        th = np.arange(m) * 2 * PI / m; G = []
        for r, a in prof: c, si = np.cos(th) * r, np.sin(th) * r; A = np.full(m, a * sign); G.append(np.stack(dict(x=(A, c, si), y=(c, A, si), z=(c, si, A))[axis], 1) + np.array(at))
        s.grid(G, mat)
    def disc(s, r, a, b, mat, axis="y", at=(0, 0, 0), bev=.003, m=36, sign=1):
        e = [(bev * (1 - math.cos(t)), bev * (1 - math.sin(t))) for t in np.linspace(0, PI / 2, 4)]; s.lathe([(r - i, a + d) for d, i in e] + [(r - i, b - d) for d, i in e[::-1]], mat, axis, at, m, sign)
    def tube(s, pts, r, mat, m=10):
        P = np.array(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.array((.13, .97, .21)); X = np.cross(T, u); X /= np.linalg.norm(X, axis=1)[:, None]; Y = np.cross(T, X); th = np.arange(m) * 2 * PI / m
        s.grid([p + (np.outer(np.cos(th), x) + np.outer(np.sin(th), y)) * r for p, x, y in zip(P, X, Y)], mat)
    def bolt(s, at, axis="y", sign=1, r=.0036): s.lathe([(r * .1, -.0006), (r * .45, -.0006), (r * .5, .0014), (r * .85, .0014), (r, .0006), (r, -.004), (r * .1, -.004)], METAL, axis, at, 12, sign)
    def box(s, x0, x1, y0, y1, z0, z1, mat, bev=.004, sq=14): s.loft([(x0, (y0 + y1) / 2, (z0 + z1) / 2, (y1 - y0) / 2, (z1 - z0) / 2, sq), (x1, (y0 + y1) / 2, (z0 + z1) / 2, (y1 - y0) / 2, (z1 - z0) / 2, sq)], mat, "x", bev, 48, 1)
    def obj(s, name, mats, coll, angle=34):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for p in s.uv for c in p]); [me.materials.append(m) for m in mats]; me.polygons.foreach_set("material_index", s.m)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle)); me.update(); o = bpy.data.objects.new(name, me); coll.objects.link(o); return o


# ------------------------------------------------------------------ the dog's parts
L1, L2, HX, HY, HD, FR_ = .185, .195, .190, .066, .064, .021                      # bones, hip pivots, leg plane outside the pivot, foot radius
NECK, NL = V((.232, 0, .040)), .108
H0 = .300 + FR_                                                                     # hip height when standing
LEGS = dict(HL=(-HX, 1, 0.), FL=(HX, 1, .25), HR=(-HX, -1, .5), FR=(HX, -1, .75))      # hip x, side, phase: a slow four-beat walk


def body_part():
    p = Part()
    p.loft([(-.246, 0, .000, .058, .042, 3), (-.10, 0, .002, .062, .047, 3), (.0, 0, .002, .060, .045, 3), (.12, 0, -.004, .066, .060, 3), (.228, 0, -.002, .050, .046, 3)], DARK, m=48)      # inner frame
    p.loft([(.052, 0, -.004, .074, .064, 3.2), (.110, 0, -.010, .0835, .0745, 3.2), (.180, 0, -.010, .0835, .0760, 3.2), (.232, 0, -.002, .072, .062, 3.0), (.262, 0, .004, .050, .044, 2.8)], WHITE, bevel=.009, m=64)      # chest
    p.loft([(-.272, 0, .008, .048, .036, 2.8), (-.240, 0, .004, .068, .050, 3.0), (-.180, 0, .000, .078, .0575, 3.2), (-.110, 0, .000, .074, .0565, 3.2), (-.066, 0, .001, .067, .052, 3.2)], WHITE, bevel=.009, m=64)      # pelvis
    for i in range(7): x = -.058 + i * .0163; p.loft([(x, 0, .001 - .0006 * i, .0655 + .0008 * i, .0515 + .0010 * i, 3), (x + .0105, 0, .001 - .0006 * i, .0655 + .0008 * i, .0515 + .0010 * i, 3)], RUBBER, bevel=.004, m=48, k=1)      # ribbed waist
    p.loft([(-.205, 0, .064, .040, .012, 4), (-.185, 0, .068, .050, .016, 4), (.0, 0, .070, .053, .018, 4), (.150, 0, .072, .050, .017, 4), (.178, 0, .066, .038, .012, 4)], GREY, bevel=.007, m=56)      # pack on the back
    for x0, x1 in ((-.150, -.060), (.045, .125)): p.loft([(x0, 0, .0868 if x0 < 0 else .0885, .030, .0022, 6), (x1, 0, .0880 if x0 < 0 else .0885, .030, .0022, 6)], RUBBER, bevel=.002, m=32, k=2)      # grip pads
    for y in (-1, 1):
        for i in range(4): x = -.018 + i * .013; p.box(x - .0035, x + .0035, y * .040 - .0085, y * .040 + .0085, .082, .0893, DARK, .0015)       # air slots
        for x, z in ((.075, .036), (.075, -.044), (-.088, .030), (-.088, -.030)): p.bolt((x, y * (.0800 if x > 0 else .0715), z), "y", y)
        for x in (-.170, .135): p.bolt((x, y * .036, .0855 if x < 0 else .0875), "z", 1, .0030)
        for sx in (-1, 1):                                                        # motor that swings the leg outwards, along x
            p.disc(.036, sx * HX - .046, sx * HX + .046, DARK, "x", (0, y * HY, 0), .005); p.disc(.0385, sx * HX - .012, sx * HX + .012, METAL, "x", (0, y * HY, 0), .003)
            for a in range(6): t = a * PI / 3 + .3; e = sx * HX + sx * .0475; p.bolt((e, y * HY + .026 * math.cos(t), .026 * math.sin(t)), "x", sx, .0028)
    p.disc(.030, -.020, .018, DARK, "z", (NECK.x - .002, 0, NECK.z + .012), .006)                                                      # neck turntable
    p.disc(.010, -.279, -.262, METAL, "x", (0, 0, .012), .002); p.disc(.006, -.281, -.27, RUBBER, "x", (0, 0, .012), .001)            # charging port
    return p


def neck_part():
    p = Part(); p.disc(.021, -.030, .030, DARK, "y"); p.disc(.018, -.033, .033, METAL, "y", bev=.002); p.disc(.019, -.029, .029, DARK, "y", (NL, 0, 0)); p.disc(.0155, -.032, .032, METAL, "y", (NL, 0, 0), .002)
    for y in (-1, 1): p.loft([(-.012, y * .021, 0, .0058, .0165, 3), (.045, y * .0215, 0, .0058, .0125, 3), (NL + .010, y * .021, 0, .0058, .0150, 3)], GREY, bevel=.003, m=28)
    for i in range(6): p.disc(.0142, .018 + i * .0125, .0265 + i * .0125, RUBBER, "x", (0, 0, 0), .003, 24)
    return p


def head_part():
    """Origin = neck joint. The lens looks along +x from (.088, 0, .006)."""
    p = Part(); p.loft([(-.040, 0, .008, .030, .026, 2.8), (-.018, 0, .008, .044, .038, 3), (.030, 0, .006, .0505, .0440, 3.2), (.068, 0, .005, .0500, .0435, 3.2), (.078, 0, .005, .0470, .0405, 3.2)], WHITE, bevel=.007, m=64)
    p.loft([(.060, 0, .005, .0435, .0370, 3.4), (.0825, 0, .005, .0435, .0370, 3.4)], DARK, bevel=.004, m=56, k=2)                      # face plate
    p.loft([(-.030, 0, .0415, .026, .0070, 3.2), (.010, 0, .0480, .041, .0085, 3.2), (.060, 0, .0485, .046, .0085, 3.2), (.098, 0, .0455, .041, .0055, 3.0)], GREY, bevel=.005, m=48)      # brow over the lens
    p.lathe([(.0255, .074), (.0315, .076), (.0325, .080), (.0325, .0935), (.0312, .0955), (.0290, .0955), (.0278, .0940), (.0270, .0890), (.0262, .0890), (.0255, .0860), (.0246, .0860), (.0240, .0815), (.001, .0815)], METAL, "x", (0, 0, .002), 64)
    p.lathe([(.0236, .0790)] + [(.0236 * math.cos(t), .0822 + .0088 * math.sin(t)) for t in np.linspace(.0, PI / 2 * .90, 14)], LENS, "x", (0, 0, .002), 64)
    p.disc(.0052, .078, .0842, METAL, "x", (0, .0345, .0290), .001, 24); p.disc(.0036, .080, .0856, LIGHT, "x", (0, .0345, .0290), .0008, 20)      # status light
    p.disc(.0030, .078, .0836, RUBBER, "x", (0, -.0345, .0290), .0006, 16)                                                             # microphone
    for y in (-1, 1): p.disc(.0205, .034, .0545, GREY, "y", (.0, 0, .004), .004, sign=y); p.disc(.0120, .05, .0560, DARK, "y", (.0, 0, .004), .0015, sign=y); p.bolt((.040, y * .0500, -.022), "y", y, .0028)
    p.loft([(-.012, 0, -.030, .020, .008, 3), (.030, 0, -.037, .024, .008, 3)], DARK, bevel=.004, m=32, k=2); return p


def upper_part(y):
    p = Part(); p.disc(.0445, -.030, .022, DARK, sign=y, bev=.005, m=48); p.disc(.0470, -.014, .010, METAL, sign=y, bev=.002, m=48); p.disc(.0425, .012, .0300, GREY, sign=y, bev=.006, m=48); p.disc(.0165, .02, .0318, DARK, sign=y, bev=.002)
    for a in range(6): t = a * PI / 3; p.bolt((.030 * math.cos(t), y * .0300, .030 * math.sin(t)), "y", y, .0034)
    p.loft([(.010, 0, y * .004, .0270, .0125, 3.2), (-.045, 0, y * .006, .0300, .0165, 3.2), (-.110, 0, y * .004, .0245, .0155, 3.2), (-L1 + .010, 0, y * .000, .0205, .0130, 3.0)][::-1], WHITE, "z", .006, 44)
    p.loft([(-.128, 0, y * .0045, .0120, .0165, 3), (-.060, 0, y * .0065, .0140, .0188, 3)], GREY, "z", .003, 32)                        # inlay
    p.disc(.0235, -.0180, .0180, DARK, at=(0, 0, -L1), bev=.003); p.disc(.0200, -.0215, .0215, METAL, at=(0, 0, -L1), bev=.002); p.disc(.0085, -.0232, .0232, DARK, at=(0, 0, -L1), bev=.001); return p


def lower_part(y, front):
    c = .007 * (1 if front else -1)                                                # the shin bows a little, forwards or backwards
    p = Part(); p.disc(.0170, -.0245, .0245, GREY, bev=.004)
    for s_ in (-1, 1): p.loft([(-.052, c * .4, s_ * .0225, .0130, .0045, 3), (.006, 0, s_ * .0260, .0165, .0035, 3)], GREY, "z", .003, 28)                       # fork round the knee
    p.loft([(-L2 + .020, 0, 0, .0085, .0085, 2.2), (-.130, c * .8, 0, .0098, .0095, 2.3), (-.080, c, 0, .0128, .0125, 2.6), (-.030, c * .4, 0, .0150, .0215, 3)], DARK, "z", .003, 36)
    p.loft([(-.125, c * .8, 0, .0128, .0118, 2.8), (-.085, c, 0, .0158, .0150, 2.8), (-.042, c * .6, 0, .0170, .0185, 3)], WHITE, "z", .004, 40)
    p.lathe([(.0165, -L2 + .008), (.0162, -L2 + .016), (.0148, -L2 + .026), (.0118, -L2 + .037), (.0090, -L2 + .040)], METAL, "z", m=30); p.disc(.0142, -L2 + .029, -L2 + .0335, DARK, "z", bev=.0015, m=28)
    a = np.linspace(-PI / 2 * .97, PI / 2 * .75, 15); G = []; th = np.arange(30) * 2 * PI / 30
    for t in a: r = math.cos(t); G.append(np.stack([np.cos(th) * r * FR_ * .98, np.sin(th) * r * FR_ * .86, np.full(30, -L2 + math.sin(t) * FR_)], 1))
    p.grid(G[7:], METAL); p.grid([g * np.array((1.035, 1.035, 1)) for g in G[:8]], RUBBER); return p                                       # metal toe on a rubber sole


# ------------------------------------------------------------------ walking: feet are planned in the world first, the body and legs follow
class Dog:
    CAD, DUTY, LIFT = 1.15, .70, .066                                                # cycles a second, share of the cycle on the floor, step height
    def __init__(s, c, loc=(0, 0), heading=0, F=60, acts=(), look=((1, None),), light=((1, "white"),), at=1, name="dog", height=0.):
        s.F, s.heading, s.name = F, math.radians(heading), name; s._plan(loc, list(acts), at); s._body(list(look), height); mats = dog_mats(); lm, s.lamp = lamp_mat(name + "_light"); mats.append(lm); s.mats = mats
        s.parts = dict(body=body_part().obj(name + "_body", mats, c), neck=neck_part().obj(name + "_neck", mats, c), head=head_part().obj(name + "_head", mats, c))
        for k, (hx, y, _) in LEGS.items(): s.parts["up" + k] = upper_part(y).obj(f"{name}_up{k}", mats, c); s.parts["lo" + k] = lower_part(y, hx > 0).obj(f"{name}_lo{k}", mats, c)
        fr = np.arange(1, F + 1); s.mat = {f: s._solve(f) for f in fr}
        for k, o in s.parts.items(): o.rotation_mode = "QUATERNION"; _bake(o, fr, [s.mat[f][k] for f in fr])
        s._cables(c, fr); s._light([*light, *[(a[1], "off") for a in acts if a[0] == "off"]])

    # -- time lines, 8 samples a frame
    def _plan(s, loc, acts, at):
        w = [a for a in acts if a[0] in ("walk", "turn")]; s.t0 = min([1] + [a[1] for a in w]) - 12; s.t1 = max([s.F] + [a[2] for a in w]) + 60; K = 8; t = s.t = np.arange(s.t0 * K, s.t1 * K + 1) / K; dt = 1 / K
        v, yawr, clk, still = 0 * t, 0 * t, 0 * t, 0 * t + 1.; T = 30 / s.CAD; s.pw = []
        for _, a, b, foot in (x for x in acts if x[0] == "pause"): k = sst((t - a + 9) / 9) * (1 - sst((t - b) / 11)); still = still * (1 - k); s.pw.append((foot, a, sst((t - a + 5) / 10) * (1 - sst((t - b) / 9))))
        for a in w:
            r = min(16, (a[2] - a[1]) / 3); e = sst((t - a[1]) / r) * (1 - sst((t - a[2] + r) / r)) * still; e = e / max(1e-9, e.sum() * dt)
            if a[0] == "walk": v += e * a[3]; yawr += e * math.radians(a[4] if len(a) > 4 else 0)
            else: yawr += e * math.radians(a[3])
            clk = np.maximum(clk, sst((t - a[1] + 5) / 6) * (1 - sst((t - a[2] - T * .92) / 6)))
        clk = clk * still / T; s.v = v; yaw = s.heading + np.cumsum(yawr) * dt; cum = lambda q: np.concatenate([[0], np.cumsum((q[1:] + q[:-1]) / 2) * dt]); X, Y = cum(v * np.cos(yaw)), cum(v * np.sin(yaw)); ph = cum(clk) + np.arange(len(t)) * 1e-9
        i = np.searchsorted(t, at); X += loc[0] - X[i]; Y += loc[1] - Y[i]; yaw += s.heading - yaw[i]
        p0 = .02
        if s.pw: foot, a, _ = s.pw[0]; p0 = (s.DUTY + (1 - s.DUTY) * .50 - LEGS[foot][2] - np.interp(a, t, ph)) % 1          # the wanted paw is half way through its step when the dog stops
        ph = ph + p0 + 1; s.X, s.Y, s.yaw, s.ph = X, Y, yaw, ph; folds = any(a[0] == "fold" for a in acts); last = max([a[2] for a in w], default=-1e9);      # feet stand wider before he lies down
        s.feet, s.on, s.steps = {}, {}, []; s.lift_events = []
        for k, (hx, y, off) in LEGS.items():
            q = ph + off; n0, n1 = int(math.floor(q[0])), int(math.ceil(q[-1])) + 1; P = np.zeros((len(t), 3)); on = np.ones(len(t), bool)
            def nominal(i): i = min(max(int(i), 0), len(t) - 1); cx, sx = math.cos(yaw[i]), math.sin(yaw[i]); w_ = 1. if folds and t[i] > last - 6 else 0.; fx, fy = hx + (-.002 + .027 * w_ if hx > 0 else .014 - .041 * w_), y * (HY + HD - .006 + w_ * (-.012 if hx > 0 else .030)); return np.array([X[i] + cx * fx - sx * fy, Y[i] + sx * fx + cx * fy, FR_])
            cur = nominal(0); P[:] = cur
            for n in range(n0, n1 + 1):
                lo, hi = max(n + s.DUTY, q[0]), n + 1.
                if lo >= hi or lo >= q[-1]: continue
                i0, i1 = np.searchsorted(q, lo), min(np.searchsorted(q, hi), len(t)); nxt = nominal(np.searchsorted(q, hi + s.DUTY / 2)); d = float(np.linalg.norm(nxt - cur))
                if d < .004: continue
                u = np.clip((q[i0:i1] - lo) / (hi - lo), 0, 1); h = s.LIFT * min(1., .25 + d / .10) * np.sin(PI * u ** .88) ** 1.35
                P[i0:i1] = cur + (nxt - cur) * (.35 * u + .65 * sst(u))[:, None] * 1.; P[i0:i1, :2] = (cur + (nxt - cur) * sst(u)[:, None])[:, :2]; P[i0:i1, 2] = FR_ + h; on[i0:i1] = False
                for foot, _, k_ in s.pw:
                    if foot == k and i0 <= np.argmax(k_) < i1: P[i0:i1, 2] += .034 * k_[i0:i1]
                P[i1:] = nxt; cur = nxt
                if i1 < len(t): s.steps.append((k, round(float(t[min(i0, len(t) - 1)]), 1), round(float(t[i1]), 1)))
            s.feet[k], s.on[k] = P, on
        s.steps.sort(key=lambda e: e[2]); s.fold = 0 * t; s.off = 0 * t
        for a in acts:
            if a[0] == "fold": s.fold += sst((t - a[1]) / (a[2] - a[1]))
            if a[0] == "unfold": s.fold -= sst((t - a[1]) / (a[2] - a[1]))
            if a[0] == "off": s.off += sst((t - a[1]) / 20) ** 1.4

    def _body(s, look, height):
        t = s.t; g = lambda a, sd: _gauss(a, sd * 8); W = sum(s.on[k].astype(float) for k in LEGS); sup = sum(s.feet[k][:, :2] * s.on[k][:, None] for k in LEGS) / np.maximum(W, 1)[:, None]
        c, si = np.cos(s.yaw), np.sin(s.yaw); dx, dy = sup[:, 0] - s.X, sup[:, 1] - s.Y; lx, ly = g(dx * c + dy * si, 3.2), g(-dx * si + dy * c, 3.2); up = 1 - s.fold
        s.sx, s.sy = np.clip(lx * .10, -.02, .02) * up, np.clip(ly * .30, -.022, .022) * up; hit = 0 * t                              # the body moves over the legs that carry it
        for _, _, b in s.steps: k = np.maximum(t - b, 0); hit += np.where(t >= b, k / 2.2 * np.exp(1 - k / 2.2), 0)                                # and sinks a little at each footfall
        acc = g(np.gradient(s.v, t), 2.) * 900; mv = g(np.minimum(1, s.v * 30 / .3), 4); s.z = H0 + height - .0032 * g(hit, .8) + .0035 * np.cos(4 * PI * s.ph) * mv - .206 * s.fold - .004 * (1 - mv) * 0
        for foot, _, k_ in s.pw: s.z -= .010 * g(k_, 3)
        s.pitch = np.clip(acc * .055, -.075, .075) * up + .010 * np.sin(4 * PI * s.ph + .6) * mv; s.roll = -s.sy * 1.7 + .010 * np.sin(2 * PI * s.ph) * mv; s.yw = .020 * np.sin(2 * PI * s.ph + .4) * mv
        for foot, _, k_ in s.pw: s.pitch -= .035 * g(k_, 3) * (1 if foot[0] == "F" else -1)
        br = np.sin(t * .11); s.z += .0010 * br * up * (1 - s.off); s.look = sorted(look, key=lambda k: k[0])                        # a live machine is never quite still

    def at(s, a, f): return float(np.interp(f, s.t, a))
    def _B(s, f):
        yw = s.at(s.yaw, f); sx, sy = s.at(s.sx, f), s.at(s.sy, f); c, si = math.cos(yw), math.sin(yw)
        return M4.Translation((s.at(s.X, f) + c * sx - si * sy, s.at(s.Y, f) + si * sx + c * sy, s.at(s.z, f))) @ M4.Rotation(yw + s.at(s.yw, f), 4, "Z") @ M4.Rotation(s.at(s.pitch, f), 4, "Y") @ M4.Rotation(s.at(s.roll, f), 4, "X")
    def _solve(s, f):
        B = s._B(f); R = dict(body=B); yw = s.at(s.yaw, f); Y0 = M4.Rotation(yw, 3, "Z"); base = B @ NECK
        def aim(q):
            if q is None: return np.array((0., 0.))
            d = Y0.inverted() @ (V(q) - (base + Y0 @ V((.07, 0, .09)))); return np.degrees((math.atan2(d.y, d.x), math.atan2(d.z, math.hypot(d.x, d.y))))
        g = lambda k: aim(k[1]) if len(k) == 2 else np.array(k[1:3], float); a = g(s.look[0])
        for k in s.look[1:]: w = float(sst((f - k[0]) / 14)); a = a * (1 - w) + g(k) * w
        off, fo = s.at(s.off, f), s.at(s.fold, f); mv = min(1., s.at(s.v, f) * 30 / .3); a = np.array((np.clip(a[0], -105, 105), np.clip(a[1], -40, 62)), float) * (1 - off)
        a += np.array((1.6 * math.sin(f * .047 + 1), 1.2 * math.sin(f * .071))) * (1 - off) + np.array((0, 1.3 * math.sin(4 * PI * s.at(s.ph, f) + 1.2))) * mv
        na = 50 + .34 * a[1] - 14 * fo * (1 - off) - 96 * off * fo - 42 * off * (1 - fo); hp = a[1] - 9 * off
        N = M4.Translation(base) @ (Y0 @ M4.Rotation(math.radians(.40 * a[0]), 3, "Z") @ M4.Rotation(-math.radians(na), 3, "Y")).to_4x4(); R["neck"] = N
        R["head"] = M4.Translation(N @ V((NL, 0, 0))) @ (Y0 @ M4.Rotation(math.radians(a[0]), 3, "Z") @ M4.Rotation(-math.radians(hp), 3, "Y") @ M4.Rotation(math.radians(.10 * a[0]) * (1 - off) + s.at(s.roll, f) * .3, 3, "X")).to_4x4(); s.reach = getattr(s, "reach", 0.)
        for k, (hx, y, _) in LEGS.items():
            foot = V([s.at(s.feet[k][:, i], f) for i in range(3)]); q = B.inverted() @ foot - V((hx, y * HY, 0)); L = math.hypot(q.y, q.z); d = y * HD; h = math.sqrt(max(1e-6, L * L - d * d)); al = math.atan2(q.z, q.y) + math.atan2(h, d)
            r = math.hypot(q.x, h); s.reach = max(s.reach, r / (L1 + L2)); r = min(r, (L1 + L2) * .9995); ck = (L1 * L1 + r * r - L2 * L2) / (2 * L1 * r); a1 = math.acos(max(-1, min(1, ck))); a2 = math.acos(max(-1, min(1, (L1 * L1 + L2 * L2 - r * r) / (2 * L1 * L2))))
            sg = 1 if hx > 0 else -1; q1 = -math.atan2(q.x, h) + sg * a1; q2 = -sg * (PI - a2)                                                       # elbows point back, knees point forward
            U = B @ M4.Translation((hx, y * HY, 0)) @ M4.Rotation(al, 4, "X") @ M4.Translation((0, d, 0)) @ M4.Rotation(q1, 4, "Y"); R["up" + k] = U; R["lo" + k] = U @ M4.Translation((0, 0, -L1)) @ M4.Rotation(q2, 4, "Y")
        return R

    def _cables(s, c, fr):
        rows = [("body", (.182, y * .030, .078), (0, 0, .055), "head", (-.036, y * .015, .014), (-.050, 0, .010)) for y in (-1, 1)]
        for k, (hx, y, _) in LEGS.items(): sg = 1 if hx > 0 else -1; rows.append(("up" + k, (sg * .012, -y * .018, -.070), (0, -y * .012, -.050), "lo" + k, (0, -y * .017, -.070), (0, -y * .014, .050)))
        s.cables = []
        for i, (a, p, dp, b, q, dq) in enumerate(rows):
            cu = bpy.data.curves.new(f"{s.name}_cable{i}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .0036 if i < 2 else .0027; cu.bevel_resolution = 3; cu.resolution_u = 14; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(1); cu.materials.append(s.mats[RUBBER]); o = bpy.data.objects.new(cu.name, cu); c.objects.link(o); s.cables.append(o)
            for bp in sp.bezier_points: bp.handle_left_type = bp.handle_right_type = "FREE"
            for f in fr:
                k = s.at(s.off, f) * s.at(s.fold, f) if i < 2 else 0.; dp_, dq_ = V(dp).lerp(V((.120, 0, .050)), k), V(dq).lerp(V((-.030, 0, .085)), k)
                for bp, m, x, d, sgn in ((sp.bezier_points[0], s.mat[f][a], V(p), dp_, 1), (sp.bezier_points[1], s.mat[f][b], V(q), dq_, -1)):
                    w = m @ x; h = m @ (x + d); e = w * 2 - h; bp.co = w; bp.handle_right, bp.handle_left = (h, e) if sgn > 0 else (e, h)
                    for n in ("co", "handle_left", "handle_right"): bp.keyframe_insert(n, frame=int(f))
    def _light(s, keys):
        C = dict(white=((1., .93, .80), 7.), amber=((1., .30, .03), 4.5), off=((.10, .08, .06), .05)); e = s.lamp; prev = None
        for f, k in sorted(keys, key=lambda x: x[0]):
            col, st = C[k]
            if prev: e.inputs[0].default_value = (*prev[0], 1); e.inputs[1].default_value = prev[1]; [e.inputs[i].keyframe_insert("default_value", frame=f) for i in (0, 1)]
            e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = st; [e.inputs[i].keyframe_insert("default_value", frame=f + (12 if prev else 0)) for i in (0, 1)]; prev = (col, st)

    # -- questions a shot may ask
    def M(s, part, f): return s.mat[f][part] if f in s.mat else s._solve(f)[part]
    def lens_at(s, f): return s.M("head", f) @ V((.088, 0, .002))
    def head_dir(s, f): return (s.M("head", f).to_3x3() @ V((1, 0, 0))).normalized()
    def back_at(s, f): return s.M("body", f) @ V((0, 0, .089))
    def foot_at(s, k, f): return s.M("lo" + k, f) @ V((0, 0, -L2 - FR_))
    def slide(s):
        """Worst sideways movement (mm) between two frames of a foot that stands on the floor, read back from the finished keys."""
        sc = bpy.context.scene; w = 0.; z = 0.; prev = {}; tot = {}
        for f in range(1, s.F + 1):
            sc.frame_set(f)
            for k in LEGS:
                p = s.parts["lo" + k].matrix_world @ V((0, 0, -L2)); on = all(s.at(s.on[k].astype(float), g) == 1. for g in (f - 1, f))
                if on and k in prev: tot[k] = tot.get(k, 0) + (p - prev[k]).xy.length; w = max(w, (p - prev[k]).xy.length); z = max(z, abs(p.z - FR_))
                prev[k] = p
        return dict(worst_mm_per_frame=round(w * 1000, 3), worst_height_mm=round(z * 1000, 3), total_mm={k: round(v * 1000, 2) for k, v in tot.items()}, leg_reach=round(s.reach, 3))


def _gauss(a, sd): n = int(sd * 3) + 1; k = np.exp(-.5 * (np.arange(-n, n + 1) / sd) ** 2); return np.convolve(np.pad(a, n, "edge"), k / k.sum(), "valid")


def _bake(o, frames, mats):
    """Key location and rotation on every frame, straight lines between."""
    q0 = None; L, Q = [], []
    for m in mats:
        q = m.to_quaternion()
        if q0: q.make_compatible(q0)
        q0 = q; L.append(m.to_translation()); Q.append(q)
    o.location, o.rotation_quaternion = L[0], Q[0]; o.keyframe_insert("location", frame=1); o.keyframe_insert("rotation_quaternion", frame=1); n = len(L)
    from build_ships import _fcurves
    for fc in _fcurves(o.animation_data.action):
        A = np.array(L if fc.data_path == "location" else Q)[:, fc.array_index]; fc.keyframe_points.clear(); fc.keyframe_points.add(n); fc.keyframe_points.foreach_set("co", np.stack([np.array(frames, float), A], 1).ravel()); fc.keyframe_points.foreach_set("interpolation", [1] * n); fc.update()


# ------------------------------------------------------------------ the test room
TAPE = [(-4.0, 3.6, -.62, .05, (.78, .55, .05)), (-4.0, 3.6, .30, .05, (.78, .55, .05)), (-.045 - .55, -.045 - .50, -.62, .92, (.78, .55, .05))]
def concrete(tape):
    """Floor with tape painted into the same surface, so nothing can flicker. tape: (x0, y0, x1, y1, colour)."""
    m, n = kit._start("dog_floor"); p = n("ShaderNodeNewGeometry").outputs["Position"]; N = lambda sc, d=5., r=.55: n("ShaderNodeTexNoise", Vector=p, Scale=sc, Detail=d, Roughness=r).outputs[0]
    big, mid, fine = N(.55, 6.), N(4., 8., .65), N(70., 3.); col = n.mix(n.ramp(big, .3, .7), (.19, .184, .172, 1), (.30, .29, .272, 1)); col = n.mix(n.math("MULTIPLY", n.ramp(mid, .42, .72), .55), col, (.115, .110, .102, 1)); col = n.mix(n.math("MULTIPLY", n.ramp(fine, .55, .75), .35), col, (.33, .32, .30, 1))
    wob = n("ShaderNodeVectorMath", props={"operation": "SCALE"}, i0=n("ShaderNodeTexNoise", Vector=p, Scale=2.2, Detail=7., Roughness=.6).outputs[1], Scale=.55).outputs[0]; vo = n("ShaderNodeTexVoronoi", props={"feature": "DISTANCE_TO_EDGE"}, Vector=n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=p, i1=wob).outputs[0], Scale=.32).outputs["Distance"]
    crack = n.math("MULTIPLY", n.ramp(vo, .0014, .0003), n.ramp(N(.7, 2.), .47, .56)); col = n.mix(n.math("MULTIPLY", crack, .75), col, (.035, .033, .030, 1))
    s = n("ShaderNodeSeparateXYZ", i0=p); wear = n.ramp(N(17., 7., .7), .66, .56); T = None
    for x0, y0, x1, y1, c in tape:
        cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2; dx = n.math("SUBTRACT", n.math("ABSOLUTE", n.math("SUBTRACT", s.outputs[0], cx)), hx); dy = n.math("SUBTRACT", n.math("ABSOLUTE", n.math("SUBTRACT", s.outputs[1], cy)), hy)
        k = n.math("MULTIPLY", n.ramp(n.math("MAXIMUM", dx, dy), .0008, -.0008), wear); col = n.mix(n.math("MULTIPLY", k, .92), col, kit._rgba(c)); T = k if T is None else n.math("MAXIMUM", T, k)
    r = n.math("ADD", .42, n.math("MULTIPLY", mid, .34)); h = n.math("ADD", n.math("MULTIPLY", fine, .35), n.math("SUBTRACT", n.math("MULTIPLY", 0. if T is None else T, .9), n.math("MULTIPLY", crack, 2.)))
    b = n("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=r, Normal=n("ShaderNodeBump", Strength=.35, Distance=.002, Height=h).outputs[0]); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m


def _round(P, rad, n=7):
    """A bent pipe: corners of the path become arcs."""
    P = [np.array(p, float) for p in P]; out = [P[0], P[0] * .5 + P[1] * .5]
    for a, b, c in zip(P, P[1:], P[2:]): u, v = b + (a - b) / np.linalg.norm(a - b) * rad, b + (c - b) / np.linalg.norm(c - b) * rad; out += [u * (1 - t) ** 2 + 2 * b * t * (1 - t) + v * t * t for t in np.linspace(0, 1, n)]
    return out + [P[-1]]


def _strip(ax, ay, bx, by, w, c):      # an upright or level strip of tape
    return (min(ax, bx) - (w / 2 if ax == bx else 0), min(ay, by) - (w / 2 if ay == by else 0), max(ax, bx) + (w / 2 if ax == bx else 0), max(ay, by) + (w / 2 if ay == by else 0), c)
YEL, WHT = (.60, .37, .025), (.62, .60, .55)


def carton(c, x, y, z, w, d, h, rot, seed):
    p = Part(); p.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, 0, .006, 24); p.box(-w / 2 - .0012, w / 2 + .0012, -.025, .025, h - .05, h + .0016, 1, .001, 24)      # tape over the top seam, 5 cm down the ends
    if seed % 2: p.box(-w * .30, -w * .06, -d / 2 - .0018, -d / 2 + .004, h * .52, h * .80, 2, .001, 24)
    o = p.obj("carton", [paint(f"carton{seed % 3}", ((.36, .235, .125), (.40, .27, .155), (.31, .20, .105))[seed % 3], .82, vary=.13, scale=5., bump=.35, grime=.15), paint("carton_tape", (.50, .37, .20), .30, vary=.08), paint("carton_label", (.66, .64, .58), .6, vary=.04)], c); o.location = (x, y, z); o.rotation_euler.z = math.radians(rot); return o


def test_room(c, mood="day", tape=None, cartons=True):
    """mood day: bright, sun through the high windows in long patches on the floor. strip: nearly dark, one narrow bar of light across y = 0 (s27). Returns the exposure."""
    day = mood == "day"; X, Y, H = 4.5, 3.5, 3.4; Z0, Z1 = 2.0, 3.0; tp = tape if tape is not None else [_strip(-4.2, -.46, 4.2, -.46, .05, YEL), _strip(-4.2, .42, 4.2, .42, .05, YEL), _strip(-1.7, -.41, -1.7, .37, .05, WHT), _strip(1.9, -.41, 1.9, .37, .05, WHT), _strip(-.42, .52, -.42, 1.02, .05, WHT), _strip(.42, .52, .42, 1.02, .05, WHT)]
    g = kit.Mesh(); g.face([(-X, -Y, 0), (X, -Y, 0), (X, Y, 0), (-X, Y, 0)]); g.obj("dog_floor", [concrete(tp)], c)
    wall = paint("dog_wall", (.47, .455, .42), .88, vary=.07, scale=1.3, bump=.5, grime=.10, fine=60.); low = paint("dog_wall_low", (.215, .215, .185), .55, vary=.07, scale=1.6, bump=.4, grime=.12, fine=60.); fr = paint("dog_frame", (.09, .092, .09), .5); w = kit.Mesh(); T = .25
    w.box(-X - T, X + T, Y, Y + T, 1.1, Z0, 0); w.box(-X - T, X + T, Y, Y + T, Z1, H, 0); w.box(-X - T, X + T, Y - .015, Y + T, 0, 1.1, 1)
    xs = [-X - T, -4.0, -2.4, -1.9, -.3, .3, 1.9, 2.4, 4.0, X + T]
    for a, b in zip(xs[::2], xs[1::2]): w.box(a, b, Y, Y + T, Z0, Z1, 0)
    for sx in (-1, 1): a, b = sorted((sx * X, sx * (X + T))); w.box(a, b, -Y - T, Y, 1.1, H, 0); w.box(a - .015 * (sx > 0), b + .015 * (sx < 0), -Y - T, Y, 0, 1.1, 1)
    w.box(-X - T, X + T, -Y - T, -Y, 0, H, 0); w.box(-X - T, X + T, -Y - T, Y + T, H, H + .2, 0, bottom=True); w.obj("dog_walls", [wall, low], c, merge=False); d = Part()
    for a, b in ((-4.0, -2.4), (-1.9, -.3), (.3, 1.9), (2.4, 4.0)):
        for x in (a + .02, (a * 2 + b) / 3, (a + 2 * b) / 3, b - .02): d.box(x - .018, x + .018, Y + .06, Y + .11, Z0, Z1, 0, .003)
        for z in (Z0 + .02, Z1 - .02): d.box(a, b, Y + .05, Y + .12, z - .02, z + .02, 0, .003)
    for sx in (-1, 1): d.box(sx * (X - .018) - .012, sx * (X - .018) + .012, -Y, Y, 0, .11, 0, .003)
    d.box(-X, X, Y - .045, Y - .02, 0, .11, 0, .003); d.box(-X, X, Y - .040, Y - .018, 1.095, 1.125, 0, .003)      # skirting and rail
    for x in (-3.4, 3.1): d.tube([(x, Y - .03, z) for z in np.linspace(.45, 2.0, 5)], .011, 0); d.box(x - .06, x + .06, Y - .07, Y - .012, .33, .46, 0, .006)
    d.obj("dog_trim", [fr], c); s = kit.Mesh(); s.face([(-X - 1, Y + 1.2, 1.2), (X + 1, Y + 1.2, 1.2), (X + 1, Y + 1.2, 5), (-X - 1, Y + 1.2, 5)]); import fx; sky = s.obj("dog_sky", [fx.glow("dog_sky", (.80, .90, 1.), 2.6 if day else .05)], c); sky.visible_shadow = False
    if cartons:
        for i, q in enumerate([(-3.55, 2.75, 0, .60, .45, .42, 6), (-3.50, 2.72, .422, .46, .40, .34, -9), (-2.80, 2.85, 0, .50, .42, .50, -4), (-3.75, 1.95, 0, .42, .42, .36, 18), (3.35, 2.70, 0, .62, .50, .46, -7), (3.42, 2.74, .462, .50, .40, .38, 11), (2.62, 2.92, 0, .42, .38, .40, 14), (3.75, 1.75, 0, .48, .40, .34, -21), (-1.95, 2.95, 0, .40, .36, .32, 9)]): carton(c, *q[:6], q[6], i)
    W = bpy.data.worlds.new("dog_world"); bpy.context.scene.world = W; W.use_nodes = True; b = next(n for n in W.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.95, .985, 1., 1) if day else (.8, .92, 1., 1); b.inputs[1].default_value = .25 if day else .003
    if day:
        l = bpy.data.lights.new("dog_sun", "SUN"); l.energy = 10.5; l.color = (1., .79, .54); l.angle = math.radians(.35); o = bpy.data.objects.new("dog_sun", l); c.objects.link(o); s_ = V((math.cos(SUN[1]) * math.cos(SUN[0]), math.cos(SUN[1]) * math.sin(SUN[0]), math.sin(SUN[1]))); o.rotation_euler = s_.to_track_quat("Z", "Y").to_euler()
        area(c, (.6, -3.42, 1.7), (.6, 0, 1.7), 34, 3.0, (.95, .985, 1.)); _dust(c, s_, Y, Z0, Z1); return .55
    # strip: a lamp behind a slit in the back of the room. The bar of light lies along y, .5 m wide, centred on x = 0, and a dog that walks along +x crosses it
    l = bpy.data.lights.new("dog_strip", "SPOT"); l.energy = 1500; l.color = (1., .78, .50); l.spot_size = math.radians(56); l.spot_blend = .5; l.shadow_soft_size = .010; o = bpy.data.objects.new("dog_strip", l); c.objects.link(o); o.location = (0, 3.0, 2.9); o.rotation_euler = (V((0, .2, 0)) - V(o.location)).to_track_quat("-Z", "Y").to_euler()
    gb = Part(); gb.box(-2.6, -.062, 2.30, 2.32, .9, 3.38, 0, .002); gb.box(.062, 2.6, 2.30, 2.32, .9, 3.38, 0, .002); gb.obj("dog_gobo", [fr], c); area(c, (-1.2, 1.3, .95), (.1, 0, .22), 13, .7, (.88, .98, 1.)); area(c, (1.5, 1.2, .70), (.2, 0, .22), 7, .5, (1., .84, .62)); return .55
SUN = (math.radians(72), math.radians(33))                                              # azimuth and height: the button, the sign and the walk line all lie in the light


def _dust(c, s, Y, Z0, Z1):
    """Light in dusty air without a volume: two soft sheets behind every window along the sun rays, and small specks that shine only inside those rays."""
    import fx
    m, n = kit._start("dog_shaft"); m.surface_render_method = "BLENDED"; q = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeTexCoord").outputs["UV"]); u, v = q.outputs[0], q.outputs[1]; t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30*.06"
    e = n("ShaderNodeMapRange", i0=n.math("ABSOLUTE", n.math("SUBTRACT", u, .5)), i1=.5, i2=.18, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]; f = n.math("MULTIPLY", n("ShaderNodeMapRange", i0=n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeNewGeometry").outputs["Position"]).outputs[1], i1=1.15, i2=2.2, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0], n("ShaderNodeMapRange", i0=v, i1=1., i2=.9).outputs[0])
    z = n("ShaderNodeTexNoise", props=dict(noise_dimensions="4D"), Vector=n("ShaderNodeNewGeometry").outputs["Position"], W=t.outputs[0], Scale=1.5, Detail=3.).outputs[0]; k = n.math("MULTIPLY", n.math("MULTIPLY", e, f), n.math("ADD", .35, n.math("MULTIPLY", z, 1.1)))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent").outputs[0], i1=n("ShaderNodeEmission", Color=(1., .78, .52, 1), Strength=n.math("MULTIPLY", k, .062)).outputs[0]).outputs[0])
    for a, b in ((-4.0, -2.4), (-1.9, -.3), (.3, 1.9), (2.4, 4.0)):
        for h in (Z0 + .30, Z0 + .72): d = s * (h / s.z); g = kit.Mesh(); A, B = V((a, Y, h)), V((b, Y, h)); g.face([A - d, B - d, B, A], uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); o = g.obj("dog_shaft", [m], c); o.visible_shadow = False
    fx.embers(c, (-2.6, -1.3, .05), (2.6, 2.2, 2.1), 420, .0021, .012, 3); m, n = kit._start("dog_mote"); q = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeNewGeometry").outputs["Position"]); w = n.math("MULTIPLY", n.math("SUBTRACT", Y, q.outputs[1]), 1 / s.y); zz = n.math("ADD", q.outputs[2], n.math("MULTIPLY", w, s.z)); xx = n.math("ADD", q.outputs[0], n.math("MULTIPLY", w, s.x)); K = None
    band = lambda p, a, b: n.math("MULTIPLY", n("ShaderNodeMapRange", i0=p, i1=a, i2=a + .12).outputs[0], n("ShaderNodeMapRange", i0=p, i1=b, i2=b - .12).outputs[0])
    for a, b in ((-1.9, -.3), (.3, 1.9), (2.4, 4.0)): k = band(xx, a, b); K = k if K is None else n.math("MAXIMUM", K, k)
    K = n.math("MULTIPLY", K, band(zz, Z0, Z1)); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=K, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeEmission", Color=(1., .84, .62, 1), Strength=1.7).outputs[0]).outputs[0]); o = bpy.data.objects["ember"]; o.data.materials[0] = m; o.visible_shadow = False


def area(c, loc, target, power, size, color, shadow=False):
    l = bpy.data.lights.new("dog_fill", "AREA"); l.energy = power; l.size = size; l.color = color; l.use_shadow = shadow; o = bpy.data.objects.new("dog_fill", l); c.objects.link(o); o.location = loc; o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return o


# ------------------------------------------------------------------ the button and the person
def words(c, text, size, mat, name="words", depth=.0025):
    """Raised letters in the XZ plane, facing -Y, centred."""
    cu = bpy.data.curves.new(name, "FONT"); cu.body = text; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = depth; cu.space_line = .95; cu.font = bpy.data.fonts.load("C:/Windows/Fonts/arialbd.ttf", check_existing=True); cu.materials.append(mat); o = bpy.data.objects.new(name, cu); c.objects.link(o); o.rotation_euler.x = PI / 2; return o


class button_stand:
    """Post .92 m high, grey housing, yellow plate, red mushroom button 11 cm wide, and the sign DOG SHUTDOWN over it on its own arm. Faces -Y."""
    def __init__(s, c, loc=(0, .75, 0), press=()):
        L = V(loc); s.loc = L; yel = paint("btn_yellow", (.78, .46, .018), .42, vary=.06, bump=.1, grime=.2); red = paint("btn_red", (.62, .009, .007), .24, vary=.05, coat=.6); blk = paint("btn_black", (.018, .018, .018), .5, vary=.1); mt = [paint("btn_grey", (.30, .30, .29), .42, vary=.06, bump=.15, grime=.2), yel, blk, paint("dog_metal", (.42, .41, .39), .30, 1.), paint("btn_white", (.68, .66, .61), .45, vary=.03)]
        p = Part(); p.disc(.19, 0, .022, 2, "z", bev=.006, m=64); p.disc(.030, .010, .86, 3, "z", bev=.002); p.disc(.050, .02, .05, 0, "z", bev=.006)
        p.box(-.105, .105, -.095, .095, .845, .945, 0, .012, 9); p.box(-.092, .092, -.082, .082, .940, .953, 1, .003, 9); p.disc(.064, .950, .966, 2, "z", bev=.004, m=56); p.disc(.030, .960, .985, 3, "z", bev=.002)
        for x in (-1, 1):
            for y in (-1, 1): p.bolt((x * .080, y * .070, .953), "z", 1, .0050)
        p.tube(_round([(-.085, .060, .90), (-.340, .083, .90), (-.340, .083, 1.31)], .09), .0095, 3, 14)                                  # arm of the sign
        p.box(-.547, -.133, .052, .076, 1.085, 1.315, 2, .004, 20); p.box(-.539, -.141, .046, .058, 1.093, 1.307, 1, .003, 20)
        o = p.obj("btn_stand", mt, c); o.location = L; t = words(c, "DOG\nSHUTDOWN", .073, blk, "btn_sign"); t.location = L + V((-.340, .0455, 1.200)); s.sign = L + V((-.340, .046, 1.20))
        q = Part(); q.lathe([(.022, -.03), (.022, .004), (.050, .006), (.0555, .011), (.0565, .017), (.0545, .024), (.047, .0315), (.034, .0365), (.017, .0390), (.001, .0395)], 0, "z", m=64); s.cap = q.obj("btn_cap", [red], c, 60); s.up = L + V((0, 0, .972)); s.cap.location = s.up; s.top = s.up + V((0, 0, .0395)); s.press = list(press) or [(1, 0)]
        for f, k in s.press: s.cap.location = s.up - V((0, 0, .012 * k)); s.cap.keyframe_insert("location", frame=f)


def _knit(h):
    """Wool and cotton for the tester. It follows the shape of frame 1, so it never swims."""
    me = h.ob.data; p = np.empty(len(me.vertices) * 3, np.float32); me.attributes["position"].data.foreach_get("vector", p); me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", p)
    m, n = kit._start("tester_cloth"); at = n("ShaderNodeAttribute", props=dict(attribute_name="rest")).outputs["Vector"]; col = n("ShaderNodeAttribute", props=dict(attribute_name="paint")).outputs["Color"]; s = n("ShaderNodeSeparateXYZ", i0=at)
    N = lambda sc, d: n("ShaderNodeTexNoise", Vector=at, Scale=sc, Detail=d).outputs[0]; big, fz = N(7., 5.), N(260., 2.); up = n.math("MULTIPLY", n.ramp(n("ShaderNodeRGBToBW", i0=col).outputs[0], .062, .072), n("ShaderNodeMapRange", i0=s.outputs[2], i1=.74, i2=.75).outputs[0])      # wool is the lighter cloth
   
    a = n("ShaderNodeMath", props={"operation": "ARCTAN2"}, i0=s.outputs[1], i1=s.outputs[0]).outputs[0]
    rib = n.math("MULTIPLY", n.math("MULTIPLY", n.math("ADD", .5, n.math("MULTIPLY", .5, n.math("SINE", n.math("MULTIPLY", s.outputs[2], 900.)))), n.math("ADD", .6, n.math("MULTIPLY", .4, n.math("SINE", n.math("MULTIPLY", a, 150.))))), up)
    c = n.mix(1., col, n.mix(n.ramp(big, .3, .7), (.80, .80, .80, 1), (1.12, 1.12, 1.12, 1)), "MULTIPLY"); c = n.mix(n.math("MULTIPLY", n.ramp(fz, .35, .7), .35), c, n.mix(1., c, (.55, .55, .55, 1), "MULTIPLY")); c = n.mix(n.math("MULTIPLY", rib, .07), c, (.24, .25, .25, 1))
    nr = n("ShaderNodeBump", Strength=.45, Distance=.0022, Height=n.math("ADD", n.math("MULTIPLY", rib, .16), n.math("ADD", n.math("MULTIPLY", fz, .5), n.math("MULTIPLY", big, 2.)))).outputs[0]
    rgb = n("ShaderNodeSeparateColor", i0=col); shoe = n.math("GREATER_THAN", rgb.outputs[0], n.math("MULTIPLY", rgb.outputs[2], 1.6)); c = n.mix(shoe, c, col)
    b = n("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=n.math("SUBTRACT", .88, n.math("MULTIPLY", shoe, .50)), Sheen_Weight=.25, Sheen_Roughness=.5, Specular_IOR_Level=.2, Normal=nr); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); me.materials[0] = m


def person(c, btn, press=40, release=None, reach=26, act0="stand", name="tester", heading=200, push=.012):
    """A lab worker in a plain grey sweater, seen from the shoulders down or from behind. The palm lands on the red cap at frame `press` and pushes it 12 mm in 4 frames.
    Give the stand the same frames: press=[(p, 0), (p + 4, 1), (release, 1), (release + 8, 0)]."""
    import build_cast as C
    C.FACES["tester"] = dict(C.FACES["guard"], skin=(.42, .275, .200), red=.2)
    C.HEROES[("tester", None)] = C.P_("tester", ((.105, .112, .118), (.030, .034, .042)), ("shorthair",), skirt=.17, baggy=.93, trouser=2, sleeve=1, boot=(.085, .050, .030), sash=0, sashcol=(.10, .105, .11)); T = PALM
    def make(dz, back=0.):
        def f_(P, x): C.still(P, x); P["cro"] = P["cro"] + C.V(-7, 13, 0) * (1 - back); P["hro"] = P["hro"] + C.V(4, 16, 0); P.update(abs=1., hR=C.V(T[0] - .10 * back, T[1], T[2] + dz), eR=C.V(-.5, -.9, -.1), mR=1., dR=C.V(.93, .10, -.10), nR=C.V(.05, 0, -1), gR=C.GRIPS["flat"].copy(), hL=C.V(.05, .245, .775))
        return f_
    C.POSES["dog_over"], C.POSES["dog_down"], C.POSES["dog_up"] = make(.075, .35), make(0.), make(-push)
    a = [(1, act0), (press - reach, "dog_over", reach - 9), (press - 8, "dog_down", 8), (press, "dog_up", 4)]
    if press - reach < 1: a = [(1, "dog_up")] if press <= 1 else [(1, "dog_over"), (press - 8, "dog_down", 8), (press, "dog_up", 4)]
    if release: a += [(release, "dog_over", 14), (release + 14, "still", 24)]
    class Fig(C.HFig):                                                                # the cast wears coats of 1462: here the belt goes, the hem hangs plain and the trousers reach the shoes
        def loft(q, C_, X, Y_, rx, ry, m, col=(1, 1, 1), slot=0, mat=0, caps=(True, True), arc=None, rip=None, shade=None, *a_, **k):
            n = len(C_)
            if q.fig and m == 18 and n == 5: return                                    # no belt
            if q.fig and m == 12 and n == 10: q.leg = (np.array(C_, float), X, Y_); return      # the thigh waits for the shin: one straight trouser leg from hip to shoe
            if q.fig and m == 11 and n == 6 and slot == 0:
                A, XA, YA = q.leg; B = np.array(C_, float); B[-1] += (B[-1] - B[-2]) * .30; f = lambda v, i: np.broadcast_to(v, (len(v) if np.ndim(v) == 2 else 20, 3))[i]
                P = np.concatenate([A[:8], B[1:]]); XX = np.concatenate([f(XA, slice(0, 8)), f(X, slice(1, 6))]); YY = np.concatenate([f(YA, slice(0, 8)), f(Y_, slice(1, 6))]); XX = XX.copy(); XX[-1] = XX[-1] * (1, 1, .25)
                rx = np.array((.078, .080, .080, .076, .071, .068, .066, .065, .064, .064, .065, .067, .069)); return super().loft(P, XX, YY, rx, rx * .96, 12, (1, 1, 1), 2, 0, (False, False), None, (np.array([0, .01, .015, .02, .02, .035, .045, .035, .02, .02, .025, .035, .03]), 3, np.linspace(.4, 5.4, 13)), np.array([1.] * 11 + [.95, .8])[:, None])
            if q.fig and m == 26 and n == 11:                                          # the sweater falls in one line over the belt
                C_, rx, ry = np.array(C_, float), np.array(rx, float), np.array(ry, float); C_[0, 2] -= .062; C_[1, 2] -= .022; rx[:4] = (.137, .1375, .134, .129); ry[:4] = (.186, .181, .174, .168)
                if shade is not None: shade = 1 + (np.array(shade, float) - 1) * .30; shade[0] = shade[0] * .8
            super().loft(C_, X, Y_, rx, ry, m, col, slot, mat, caps, arc, rip, shade, *a_, **k)
        def grid(q, G, col=(1, 1, 1), slot=0, mat=0, closed=True, *rest, **k):
            if q.fig and not closed and len(G) == 8: return                            # no coat skirt
            super().grid(G, col, slot, mat, closed, *rest, **k)
    q_ = math.radians(heading - 270); ox, oy = OFF[0] * math.cos(q_) - OFF[1] * math.sin(q_), OFF[0] * math.sin(q_) + OFF[1] * math.cos(q_)      # heading 200: he stands beside the stand, on the side away from the sign; 270: behind it
    class Tester(C.Hero):
        def _fig(q, f, topo=False): F = Fig(1., topo, 2, q.spec["dye"]); q.fr = C.person(F, q.spec, q.pose(f), "idle", 0, f / 30, True); return F
    h = Tester(c, "tester", (btn.top.x + ox, btn.top.y + oy, btn.top.z - 1.0115), heading, a, [(1, 0, 0)], [(1, 0, 0)], [(1, 0.)], None, None, None, 2, None, None, None, 0); _knit(h); return h
PALM = (.40, -.13, 1.022)                                                              # right hand in the body frame when the palm lies on the cap
OFF = (.155, .423)                                                                     # where he stands, from the middle of the button


# ------------------------------------------------------------------ the world through the lens
def lens_view(c, dog, F, lens=32., radius=.62):
    """Camera that rides in the lens, keyed on every frame, with the round soft edge of the optics (radius = share of the picture height). Call lens_finish() after GRADE()."""
    k = kit.camera((0, 0, 0), (1, 0, 0), lens, "dog_eye"); k.data.clip_start = .02; k.rotation_mode = "QUATERNION"; Q = M4(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); fr = range(1, F + 1); _bake(k, fr, [dog.M("head", f) @ M4.Translation((.10, 0, .002)) @ Q for f in fr])
    for n in ("head", "neck"): dog.parts[n].hide_render = True
    for o in dog.cables[:2]: o.hide_render = True
    h = 20.25 / lens * .05 * radius; m, n = kit._start("lens_edge"); m.surface_render_method = "BLENDED"; p = n("ShaderNodeTexCoord").outputs["Object"]; r = n("ShaderNodeVectorMath", props={"operation": "LENGTH"}, i0=p).outputs["Value"]
    a = n("ShaderNodeMapRange", i0=r, i1=h * .80, i2=h * 1.02, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]; up = n.ramp(n("ShaderNodeVectorMath", props={"operation": "DOT_PRODUCT"}, i0=n("ShaderNodeVectorMath", props={"operation": "NORMALIZE"}, i0=p).outputs[0], i1=(-.55, .83, 0)).outputs["Value"], .70, 1.)
    ring = n.math("MULTIPLY", n.math("MULTIPLY", n("ShaderNodeMapRange", i0=n.math("ABSOLUTE", n.math("SUBTRACT", r, h * 1.06)), i1=h * .035, i2=0., props=dict(interpolation_type="SMOOTHSTEP")).outputs[0], up), .10)      # window light on the rim of the glass
    col = n("ShaderNodeCombineColor", i0=n.math("ADD", .003, ring), i1=n.math("ADD", .0035, n.math("MULTIPLY", ring, .92)), i2=n.math("ADD", .0035, n.math("MULTIPLY", ring, .80))).outputs[0]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=a, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeEmission", Color=col, Strength=1.).outputs[0]).outputs[0])
    w = 36 / lens * .05; g = kit.Mesh(); g.face([(-w, -w, 0), (w, -w, 0), (w, w, 0), (-w, w, 0)]); o = g.obj("lens_edge", [m], c); o.parent = k; o.location = (0, 0, -.05); o.visible_shadow = False; return k


def lens_finish(barrel=.09, fringe=.012):
    """Slight barrel distortion and colour fringe at the end of the grade."""
    t = bpy.context.scene.compositing_node_group; out = next(n for n in t.nodes if n.type == "GROUP_OUTPUT"); src = out.inputs[0].links[0].from_socket; d = t.nodes.new("CompositorNodeLensdist")
    for i in d.inputs:
        if i.name in ("Distortion", "Distort"): i.default_value = barrel
        if i.name == "Dispersion": i.default_value = fringe
        if i.name == "Fit": i.default_value = True
    t.links.new(src, d.inputs["Image"]); t.links.new(d.outputs[0], out.inputs[0])


def GRADE(bloom=.15):
    import fx; fx.finish(bloom, lift=(1., 1., 1.), gain=(1.03, 1., .96), saturation=1.02, vignette=.40)      # neutral shadows: the usual lift turns this grey room blue


# ------------------------------------------------------------------ previews and tests
def _go(name, f, w, h, exp, n=12):
    import shotlib; bpy.context.scene.frame_set(f); shotlib._eevee(); kit.render(name, w, h, n, exp)
def _new():
    import build_cast as C; kit.reset(); C.S._lib.clear(); C.S._parts.clear(); C._live.clear(); bpy.context.scene.render.fps = 30; return kit.collection("dogtest")
def _dof(cam, p, stop): cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (V(p) - cam.location).length; cam.data.dof.aperture_fstop = stop
def _studio(c, at=(0, 0, 0)):
    g = kit.Mesh(); g.face([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)]); g.obj("floor", [concrete([])], c); W = bpy.data.worlds.new("w"); bpy.context.scene.world = W; W.use_nodes = True; b = next(n for n in W.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (1., .98, .95, 1); b.inputs[1].default_value = .10; x, y, z = at
    area(c, (x + .9, y - 1.5, 1.7), (x, y, .25), 42, .7, (1., .90, .76), True); area(c, (x - 1.4, y + 1.3, 1.1), (x, y, .3), 30, .8, (.80, .92, 1.)); area(c, (x + 1.8, y + .9, .8), (x, y, .3), 12, .5, (1., .85, .65)); return .2


def sheet(only=None):
    do = lambda k: only is None or k in only.split(",")
    if any(do(k) for k in ("a", "b", "c")):
        c = _new(); e = _studio(c); import fx; GRADE(.12); d = Dog(c, (0, 0), 0, 40, look=[(1, -18, 4)]); L = d.lens_at(20)
        if do("a"): kit.camera((1.10, -1.14, .56), (.03, 0, .245), 54, "k1"); _go("dog/a_34", 20, 960, 540, e)
        if do("b"): kit.camera((.02, -1.9, .36), (.03, 0, .25), 70, "k2"); _go("dog/b_side", 20, 960, 540, e)
        if do("c"): k = kit.camera(L + V((.47, -.30, .045)), L + V((-.045, 0, .0)), 85, "k3"); _dof(k, L, 5.6); _go("dog/c_face", 20, 960, 540, e, 24)
    if do("d"):
        c = _new(); e = _studio(c, (.25, 0, 0)); d = Dog(c, (-.12, 0), 0, 60, acts=[("walk", -40, 100, 2.4)])
        for i, f in enumerate((5, 10, 14, 19, 23, 28)): p = d.back_at(f); kit.camera((p.x, -1.9, .30), (p.x, 0, .22), 74, f"k{i}"); _go(f"dog/d_walk{i}", f, 480, 360, e)
        print("STEPS", d.steps)
    if do("e"): c = _new(); e = _studio(c); d = Dog(c, (0, 0), 0, 90, acts=[("fold", 5, 40), ("off", 45)]); kit.camera((.95, -1.10, .60), (.05, 0, .09), 62); _go("dog/e_fold", 85, 960, 540, e)
    if do("i"):
        c = _new(); e = _studio(c); d = Dog(c, (0, 0), 0, 60, acts=[("walk", -60, 160, 3.0), ("pause", 20, 50, "FR")], look=[(1, None), (22, -35, 22)], light=[(1, "white"), (22, "amber")], at=40); kit.camera((1.12, -1.30, .44), (.05, 0, .265), 48); _go("dog/i_pause", 42, 960, 540, e)
    if any(do(k) for k in "fgh"):
        c = _new(); e = test_room(c); import fx; GRADE(.15); b = button_stand(c, press=[(20, 0), (24, 1)]); m = person(c, b, 20); d = Dog(c, (-.15, -.02), 0, 60, acts=[("walk", -40, 120, 2.6)], look=[(1, None)])
        if do("f"): kit.camera((-2.6, -3.05, 1.25), (.35, .9, .58), 27, "k1"); _go("dog/f_room", 12, 960, 540, e)
        if do("g"): k = kit.camera((.36, -.36, 1.24), b.top + V((-.09, 0, .065)), 40, "k2"); _go("dog/g_button", 30, 960, 540, e)
        print("PALM", [round(x, 3) for x in m.hand_at("R", 30)], "CAP", [round(x, 3) for x in b.top])
    if do("h"):
        c = _new(); e = test_room(c); b = button_stand(c, press=[(1, 1)]); m = person(c, b, 1); d = Dog(c, (-.75, -1.05), 0, 30, acts=[("walk", -40, 90, 2.1)], look=[(1, tuple(b.top + V((-.13, 0, .06))))]); lens_view(c, d, 30); GRADE(.15); lens_finish(); _go("dog/h_lens", 15, 960, 540, e)
    if do("j"):
        c = _new(); e = test_room(c, "strip"); GRADE(.2); d = Dog(c, (-.10, 0), 0, 40, acts=[("walk", -40, 90, 2.0)]); kit.camera((.95, -1.25, .16), (.05, 0, .22), 45); _go("dog/j_strip", 20, 960, 540, e)
    if do("p"):
        c = _new(); e = test_room(c); b = button_stand(c, press=[(1, 1)]); m = person(c, b, 1); GRADE(.15); kit.camera((-.6, -2.1, .75), (.2, .75, .62), 40); _go("dog/p_person", 20, 960, 540, e)


def hero(mode="time"):
    c = _new(); e = test_room(c); import fx; b = button_stand(c, press=[(1, 1)]); person(c, b, 1); d = Dog(c, (.52, -.04), 0, 60, acts=[("walk", -40, 100, 2.4)], look=[(1, -10, 4)], at=20)
    L = d.lens_at(20); k = kit.camera((1.62, -1.20, .17), (.38, .30, .385), 30.5); _dof(k, L, 4.); area(c, (1.9, -1.3, .9), L, 6, .5, (1., .92, .80)); GRADE(.15)
    if mode == "still": _go("dog/hero_s", 20, 960, 540, e - .12)
    else: _go("dog/hero_warm", 19, 1920, 1080, e - .12); _go("hero_dog", 20, 1920, 1080, e - .12)


ACTS = [("walk", 1, 230, 2.6), ("pause", 60, 95, "FR"), ("turn", 270, 320, 70), ("fold", 370, 405), ("off", 408)]
def slide():
    c = _new(); d = Dog(c, (0, 0), 0, 440, acts=ACTS, look=[(1, None), (66, 40, 25), (100, None)]); print("SLIDE", d.slide())
    kn = {k: min((M4(d.mat[f]["lo" + k]).to_translation().z for f in range(1, 441))) for k in LEGS}; g = min((d.mat[f]["loFL"].to_translation() - d.mat[f]["loHL"].to_translation()).length for f in range(1, 441)); print("LOWEST KNEE (needs > .024)", {k: round(v, 3) for k, v in kn.items()}, "KNEES APART (needs > .052)", round(g, 3))
    print("STEPS", len(d.steps)); d.feet["FL"][:, 0] += np.linspace(0, .05, len(d.t)); d.mat = {f: d._solve(f) for f in range(1, 441)}
    _bake(d.parts["loFL"], range(1, 441), [d.mat[f]["loFL"] for f in range(1, 441)]); print("SLIDE, one foot pushed on purpose", d.slide())
    J = 0.
    for k in d.parts:
        P = np.array([d._solve(f)[k].to_translation() for f in range(1, 441)]); a = np.abs(np.diff(P, 2, axis=0)).max(); J = max(J, a)
    print("LARGEST CHANGE OF SPEED mm/frame^2", round(J * 1000, 1))


def low(name="dog_test"):
    c = _new(); e = _studio(c, (1.2, 0, 0)); d = Dog(c, (0, 0), 0, 440, acts=ACTS, look=[(1, None), (66, 40, 25), (100, None)]); import subprocess, json, shotlib; o = os.path.join(kit.EP, "out", "low", name); os.makedirs(o, exist_ok=True); k = 0
    for f in range(1, 441, 3): k += 1; p = d.back_at(f); kit.camera((p.x + .25, -2.3, .5), (p.x, 0, .20), 50, f"k{k}"); _go(f"../out/low/{name}/{k:04d}", f, 480, 270, e, 5)


def overlaps(names, eps):
    """Where are the overlapping faces that qa_check counts? Prints the busiest spots in the space of each object."""
    from mathutils.bvhtree import BVHTree
    from collections import Counter
    for nm in names:
        me = bpy.data.objects[nm].data; me.calc_loop_triangles(); vs = [v.co.copy() for v in me.vertices]; T = [tuple(t.vertices) for t in me.loop_triangles]; Nn = [t.normal.copy() for t in me.loop_triangles]; b = BVHTree.FromPolygons(vs, T); C = Counter()
        for i, t in enumerate(T):
            p = sum((vs[k] for k in t), V()) / 3
            for q, _, j, dist in b.find_nearest_range(p, eps):
                if j != i and not set(t) & set(T[j]) and Nn[i].dot(Nn[j]) > .999 and (p - q).cross(Nn[j]).length < 1e-6: C[tuple(round(x, 2) for x in p)] += 1
        if C: print("QA spots", nm, sum(C.values()), C.most_common(8))


def qa():
    sys.path.insert(0, os.path.normpath(os.path.join(kit.EP, "..", "..", "..", ".claude", "skills", "blender-asset-qa", "scripts"))); import qa_check
    c = _new(); d = Dog(c, (0, 0), 0, 30, acts=[("walk", -40, 60, 1.8)]); button_stand(c, (3, 0, 0)); bpy.context.scene.frame_set(12); parts = [o.name for o in d.parts.values()]
    def show(t, names, eps=.0002): r = qa_check.run(objects=names, profile="render", eps=eps); print("QA", t, "PASS" if r["pass"] else "FAIL", "tris", sum(m["tris"] for m in r["objects"].values()), *["\n   E " + str(x)[:260] for x in r["errors"]])
    show("dog", parts); show("stand", ["btn_stand", "btn_cap"]); overlaps(parts[:4] + ["loHL", "btn_stand"][1:], .0002); overlaps([d.parts["loHL"].name], .0002)
    h = d.parts["loFR"]; h.animation_data_clear(); h.location.y -= .3; bpy.context.view_layer.update(); show("dog with one leg moved away (must fail)", parts)


if __name__ == "__main__":
    M = dict(sheet=sheet, hero=hero, slide=slide, qa=qa, low=low)
    for a in sys.argv[sys.argv.index("--") + 1:]: k, *v = a.split("="); M[k](*v)                    # several jobs in one run: slide sheet=f,g hero=still
