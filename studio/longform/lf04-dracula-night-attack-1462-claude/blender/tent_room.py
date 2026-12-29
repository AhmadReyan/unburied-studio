"""The inside of a great Ottoman campaign tent, 1462 (Reyan, 2026-12-27: no furniture that looks modern). A knotted carpet with rows of octagons, a low mattress on a wooden frame with a woven cover, round bolsters along its back and one dented seat cushion, a brass tray on a folding stand, a jug and a cup, an iron-bound chest, a standing brass lamp.
    room(c, (0, -112), -90)        the same place and heading as build_camp.furnish(); local +x looks to the door"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import kit


def _img(name, a):
    im = bpy.data.images.new(name, a.shape[1], a.shape[0], float_buffer=False); im.pixels.foreach_set(np.concatenate([a, np.ones((*a.shape[:2], 1))], 2).astype(np.float32).ravel()); im.pack(); return im
def carpet(w=640, h=448):
    """Rows of octagons with small stars, a guard stripe, a wide border with hooked figures, a cream edge."""
    Y, X = np.mgrid[0:h, 0:w].astype(float); a = np.zeros((h, w, 3)) + (.36, .050, .035); e = np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y)); c = 96
    u, v = (X - 80) % c - c / 2, (Y - 80) % c - c / 2; o = np.maximum(np.maximum(abs(u), abs(v)), (abs(u) + abs(v)) * .72); st = np.minimum(np.maximum(abs(u), abs(v)), (abs(u) + abs(v)) * .70); d = abs((X - 80) % c - 0) + abs((Y - 80) % c - 0); d = np.minimum(d, np.minimum(abs((X - 80) % c - c) + abs((Y - 80) % c), np.minimum(abs((X - 80) % c) + abs((Y - 80) % c - c), abs((X - 80) % c - c) + abs((Y - 80) % c - c))))
    for m, col in ((o < 39, (.58, .43, .20)), (o < 35, (.045, .075, .17)), (o < 25, (.58, .43, .20)), (o < 22, (.30, .040, .030)), (st < 11, (.66, .56, .38)), (st < 5, (.045, .075, .17)), (d < 17, (.10, .19, .13)), (d < 9, (.62, .50, .28))): a[m] = col
    b = e < 66; a[b] = (.045, .075, .16); k = np.where(np.minimum(X, w - 1 - X) < np.minimum(Y, h - 1 - Y), Y, X); q = (k % 44) - 22; r = e - 36; a[b & (abs(q) + abs(r) < 18)] = (.60, .46, .23); a[b & (abs(q) + abs(r) < 11)] = (.36, .050, .035); a[(e < 66) & (e > 60)] = (.62, .52, .34); a[(e < 13)] = (.36, .050, .035); a[(e < 13) & (((k // 11) % 2) > 0)] = (.62, .52, .34); a[e < 5] = (.56, .47, .32)
    rng = np.random.default_rng(2); a *= (1 + .10 * rng.normal(size=(h, 1, 1)) * .6 + .07 * rng.normal(size=(h, w, 1))); return np.clip(a, 0, 1)
def stripes(cols, n=256):
    Y, X = np.mgrid[0:n, 0:n]; a = np.zeros((n, n, 3)); x0 = 0
    for w, c in cols: a[:, x0:x0 + w] = c; x0 += w
    rng = np.random.default_rng(5); return np.clip(a * (1 + .08 * rng.normal(size=(n, n, 1))), 0, 1)
def cloth(name, col=None, img=None, glow=0.):
    m, n = kit._start(name); uv = n("ShaderNodeTexCoord").outputs["UV"]; c = n("ShaderNodeTexImage", props=dict(image=img), Vector=uv).outputs[0] if img else kit._rgba(col); b = n("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=.9, Sheen_Weight=.3, Emission_Color=c, Emission_Strength=glow, Normal=n("ShaderNodeBump", Strength=.25, Distance=.004, Height=n("ShaderNodeTexNoise", Vector=n("ShaderNodeTexCoord").outputs["Object"], Scale=90., Detail=3.).outputs[0]).outputs[0]); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m
def solid(name, col, rough=.5, metal=0., emit=0.):
    m, n = kit._start(name); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=kit._rgba(col), Roughness=rough, Metallic=metal, Emission_Color=kit._rgba(col), Emission_Strength=emit).outputs[0]); return m


def room(c, loc, heading=-90, r=None):
    import build_camp as K
    k = K.KIND["minister"]; w, l = k["r"] * .62, (k["c"] + k["r"]) * .60; q = -w * .95 + 1.3; P = bpy.data.objects.new("room", None); c.objects.link(P); P.location = (loc[0], loc[1], 0); P.rotation_euler = (0, 0, math.radians(heading))
    def ob(name, v, f, uv, m, smooth=True):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], f); u = me.uv_layers.new(name="UVMap"); u.data.foreach_set("uv", [float(x) for p in me.polygons for i in p.vertices for x in uv[i]]); me.materials.append(m); me.polygons.foreach_set("use_smooth", [smooth] * len(f)); o = bpy.data.objects.new(name, me); c.objects.link(o); o.parent = P; return o
    def soft(name, cx, cy, cz, sx, sy, sz, m, p=.35, dent=0., uvs=(1, 1), sag=0.):
        """A stuffed box: a rounded, slightly swollen block."""
        nu, nv = 40, 20; th, ph = np.linspace(-math.pi, math.pi, nu + 1), np.linspace(-math.pi / 2, math.pi / 2, nv + 1); g = lambda a, e: np.sign(a) * abs(a) ** e; v, uv, f = [], [], []
        for b in ph:
            for a in th: x, y, z = g(math.cos(b), p) * g(math.cos(a), p), g(math.cos(b), p) * g(math.sin(a), p), g(math.sin(b), p + .25); z -= (dent * math.exp(-(x * x + y * y) * 3) if z > 0 else 0) + sag * (y * y) * .2; v.append((cx + sx * x, cy + sy * y, cz + sz * z)); uv.append(((y * .5 + .5) * uvs[0], (x * .5 + .5 + z * .2) * uvs[1]))
        for j in range(nv):
            for i in range(nu): s = j * (nu + 1) + i; f.append((s, s + 1, s + nu + 2, s + nu + 1))
        return ob(name, v, f, uv, m)
    def turn(name, prof, at, m, n=28, axis="z"):
        v, uv, f = [], [], []
        for j, (rr, z) in enumerate(prof):
            for i in range(n + 1): a = 2 * math.pi * i / n; p = (rr * math.cos(a), rr * math.sin(a), z) if axis == "z" else (rr * math.cos(a), z, rr * math.sin(a)); v.append(np.add(p, at)); uv.append((j / (len(prof) - 1) * (4 if axis == "y" else 1), i / n))
        for j in range(len(prof) - 1):
            for i in range(n): s = j * (n + 1) + i; f.append((s, s + 1, s + n + 2, s + n + 1) if axis == "z" else (s + 1, s, s + n + 1, s + n + 2))
        return ob(name, v, f, uv, m)
    brass, wood, iron = solid("r_brass", (.55, .33, .10), .30, 1.), solid("r_wood", (.075, .040, .020), .55), solid("r_iron", (.06, .055, .05), .5, .8); rug = cloth("r_rug", img=_img("carpet", carpet()), glow=.05)
    red = stripes([(18, (.42, .055, .035)), (6, (.60, .48, .26)), (10, (.05, .08, .17)), (6, (.60, .48, .26))] * 6 + [(16, (.42, .055, .035))]); bol, mat, seat = cloth("r_bolster", img=_img("bolster", red), glow=.06), cloth("r_mattress", (.50, .41, .27), glow=.10), cloth("r_seat", (.40, .060, .040), glow=.06)
    x0, x1 = -w * .9, w * 1.12; v = []; uv = []; f = []; nx, ny = 24, 34
    for i in range(nx + 1):
        for j in range(ny + 1): v.append((x0 + (x1 - x0) * i / nx, -l + 2 * l * j / ny, .035 + .006 * math.sin(i * 1.3 + j * .7) * math.sin(j * .9))); uv.append((j / ny, i / nx))
    f = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]; ob("rug", v, f, uv, rug)
    soft("frame", q + .46, 0, .11, .50, 1.36, .075, wood, .12); soft("mattress", q + .47, 0, .255, .50, 1.33, .105, mat, .22); soft("seat", q + .55, 0, .385, .36, .42, .055, seat, .30, dent=.55)
    for i, (y, ln) in enumerate(((-.86, .42), (0., .43), (.87, .42))):                          # bolsters: long round rolls with gathered ends, not square cushions
        rr = .150 + .006 * i; prof = [(.012, -ln), (.05, -ln + .004), (rr * .62, -ln + .018), (rr * .90, -ln + .05), (rr, -ln + .11), (rr * 1.02, 0), (rr, ln - .11), (rr * .90, ln - .05), (rr * .62, ln - .018), (.05, ln - .004), (.012, ln)]; turn("bolster", prof, (q + .10 + .015 * (i % 2), y, .36 + rr * .96), bol, axis="y")
    T_ = (q + 1.32, .72, 0); turn("tray", [(0, .30), (.36, .30), (.40, .325), (.405, .33), (.395, .332), (.35, .312), (0, .31)], T_, brass)
    for a in range(6): b = a * math.pi / 3; turn("leg", [(.016, .035), (.014, .30)], (T_[0] + .24 * math.cos(b), T_[1] + .24 * math.sin(b), 0), wood, 8)
    turn("jug", [(0, .31), (.055, .312), (.085, .36), (.080, .41), (.032, .47), (.030, .53), (.045, .56), (.036, .555)], (T_[0] - .10, T_[1] + .08, 0), brass); turn("cup", [(0, .31), (.030, .312), (.044, .36), (.040, .36), (0, .325)], (T_[0] + .15, T_[1] - .08, 0), brass)
    soft("chest", q + .25, -1.95, .24, .27, .42, .21, wood, .10)
    for y in (-2.22, -1.95, -1.68): soft("band", q + .25, y, .245, .278, .022, .218, iron, .10)
    L = (.55, -1.15, 0); turn("lamp", [(0, .036), (.17, .036), (.16, .06), (.05, .10), (.024, .16), (.022, .56), (.045, .60), (.022, .64), (.020, 1.08), (.05, 1.13), (.105, 1.20), (.115, 1.245), (.095, 1.24), (0, 1.215)], L, brass); turn("flame", [(.004, 1.235), (.026, 1.27), (.030, 1.31), (.016, 1.375), (.001, 1.43)], L, solid("r_flame", (1., .56, .17), .5, 0., 9.), 12)
    return P
