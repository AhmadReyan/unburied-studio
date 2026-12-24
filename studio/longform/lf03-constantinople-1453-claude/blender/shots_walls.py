"""LF03 walls shots: s05c s07 s08 s09 s20 s21 s41 s42 s52 s60. Owner: walls agent. Use: see shotlib.py."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import random
import numpy as np
import build_walls as W


# ------------------------------------------------------------------ helpers
def haze(dist, col=None):
    """Set BEFORE building: the kit bakes both into every material."""
    kit.HAZE_DIST = dist
    if col: kit.HAZE = col


def sky(stops, strength=None):
    """Replace the sky ramp: [(position 0..1 = sine of elevation, colour)]."""
    t = bpy.context.scene.world.node_tree
    r = next(n for n in t.nodes if n.type == "VALTORGB").color_ramp
    while len(r.elements) > 1: r.elements.remove(r.elements[-1])
    r.elements[0].position, r.elements[0].color = stops[0][0], (*stops[0][1], 1)
    for p, c in stops[1:]: r.elements.new(p).color = (*c, 1)
    if strength is not None: next(n for n in t.nodes if n.type == "BACKGROUND").inputs[1].default_value = strength


def drv(n, expr):
    """An animated number for a shader. Read from a driven scene property, not a Value node: a changing Value node is folded into the
    shader and recompiles it on every frame (24 s instead of 1 s)."""
    sc = bpy.context.scene; k = next((k for k in sc.keys() if k.startswith("w_") and sc.get("x" + k) == expr), None)
    if not k:
        k = f"w_{sum(q.startswith('w_') for q in sc.keys())}"; sc[k] = 0.; sc["x" + k] = expr; sc.driver_add(f'["{k}"]').driver.expression = expr
    return n("ShaderNodeAttribute", props={"attribute_name": k, "attribute_type": "VIEW_LAYER"}).outputs["Fac"]


def patch(fn, only=None):
    """fn(n, surface socket) -> new surface socket, for every node material (all share the kit's node style)."""
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.get("nopatch") or (only and not only(m)): continue
        out = next((x for x in m.node_tree.nodes if x.type == "OUTPUT_MATERIAL"), None)
        if out and out.inputs[0].is_linked: m.node_tree.links.new(fn(kit._N(m), out.inputs[0].links[0].from_socket), out.inputs[0])


def fog(h, rho, col, strength=1., rough=3., scale=.03, drift=.4, thin=0.):
    """Ground fog below height h (number or driver expression in `frame`); optical depth is integrated along the view ray."""
    def fn(n, s):
        P = n("ShaderNodeNewGeometry"); D = n("ShaderNodeCameraData").outputs["View Distance"]
        zp = n("ShaderNodeSeparateXYZ", i0=P.outputs["Position"]).outputs[2]; iz = n("ShaderNodeSeparateXYZ", i0=P.outputs["Incoming"]).outputs[2]
        zc = n.math("ADD", zp, n.math("MULTIPLY", iz, D))
        mv = n("ShaderNodeCombineXYZ", i0=drv(n, f"frame/30*{drift}"), i1=0., i2=drv(n, "frame/30*.12"))
        q = n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=P.outputs["Position"], i1=mv.outputs[0]).outputs[0]
        nz = n("ShaderNodeTexNoise", Vector=q, Scale=scale, Detail=3.).outputs[0]
        H = n.math("ADD", drv(n, str(h)) if isinstance(h, str) else h, n.math("MULTIPLY", n.math("SUBTRACT", nz, .5), 2 * rough))
        lo, hi = n.math("MINIMUM", zp, zc), n.math("MAXIMUM", zp, zc)
        fr = n.math("DIVIDE", n.math("SUBTRACT", H, lo), n.math("MAXIMUM", n.math("SUBTRACT", hi, lo), .3), clamp=True)
        r = drv(n, rho) if isinstance(rho, str) else rho
        f = n.math("SUBTRACT", 1., n.math("EXPONENT", n.math("MULTIPLY", D, n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", fr, r), drv(n, thin) if isinstance(thin, str) else thin), -1.))))
        e = n("ShaderNodeEmission", Color=(*col, 1), Strength=strength)
        return n("ShaderNodeMixShader", i0=f, i1=s, i2=e.outputs[0]).outputs[0]
    patch(fn)


def fade_men(ob, gone, N=16):
    """Men dissolve one at a time. gone[i] = frame at which man i starts to go; 0 = he stays."""
    ob.data.attributes.new("gone", "FLOAT", "POINT").data.foreach_set("value", [float(g) for g in gone])
    if bpy.context.scene.get("men_fade"): return
    bpy.context.scene["men_fade"] = 1
    def fn(n, s):
        g = n("ShaderNodeAttribute", props={"attribute_name": "gone", "attribute_type": "INSTANCER"}).outputs["Fac"]
        u = n.math("DIVIDE", n.math("SUBTRACT", drv(n, "frame"), g), float(N), clamp=True)
        return n("ShaderNodeMixShader", i0=n.math("MULTIPLY", u, n.math("GREATER_THAN", g, .5)), i1=s, i2=n("ShaderNodeBsdfTransparent").outputs[0]).outputs[0]
    patch(fn, lambda m: m.name.startswith("soldier_"))


def far_men(kinds, act, ratio=.16):
    """lod 2 for armies seen from afar: decimated copies of the lod 1 poses (about 350 triangles a man)."""
    tmp = kit.collection("decim"); dg = None
    for k in kinds:
        for v in range(S.KINDS[k]):
            if (k, v, act, 2) in S._lib: continue
            src = S.bake(k, v, act, 1); obs = []
            for o in src:
                d = bpy.data.objects.new(o.name + "_far", o.data); tmp.objects.link(d); x = d.modifiers.new("d", "DECIMATE"); x.ratio = ratio; obs.append(d)
            dg = bpy.context.evaluated_depsgraph_get()
            new = [bpy.data.objects.new(d.name, bpy.data.meshes.new_from_object(d.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)) for d in obs]
            for d in obs: bpy.data.objects.remove(d)
            S._lib[(k, v, act, 2)] = new
    bpy.data.collections.remove(tmp)


def emit_mat(name, col, strength=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; m["nopatch"] = 1; m.node_tree.nodes.clear(); n = kit._N(m)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=(*col, 1), Strength=strength).outputs[0]); return m


def quad(name, m, coll):
    me = bpy.data.meshes.new(name); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m)
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.visible_shadow = False; return o


def moon(c, cam, az, elev, deg, F, rise=0., bright=1.9):
    """Partly eclipsed Moon of 22 May 1453, magnitude 0.745, gamma -0.607 (R32, eclipsewise.com): the Moon passed SOUTH of the shadow's axis, so its
    northern limb was dark; rising in the east at 41 N, north on the disc leans about 49 degrees to the left. Umbra 2.72 moon radii. Size enlarged."""
    m = bpy.data.materials.new("moon"); m.use_nodes = True; m["nopatch"] = 1; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m)
    p = n("ShaderNodeMapping", Vector=n("ShaderNodeTexCoord").outputs["UV"], Location=(-1.25, -1.25, 0), Scale=(2.5, 2.5, 1)).outputs[0]      # disc radius 1, margin for the glow
    ln = lambda a, b: n("ShaderNodeVectorMath", props={"operation": "DISTANCE"}, i0=a, i1=b).outputs["Value"]
    r = ln(p, (0, 0, 0)); a = math.radians(49); d = 2.227; u = ln(p, (-math.sin(a) * d, math.cos(a) * d, 0))
    lit = n("ShaderNodeMapRange", i0=u, i1=2.62, i2=2.86, i3=0., i4=1.).outputs[0]
    maria = n.ramp(n("ShaderNodeTexNoise", Vector=p, Scale=1.7, Detail=5., Roughness=.6).outputs[0], .40, .62)
    tex = n.mix(maria, (.50, .50, .50, 1), (1., .98, .92, 1))
    dark = n.mix(1., n.mix(n("ShaderNodeMapRange", i0=u, i1=1.2, i2=2.7).outputs[0], (.030, .009, .006, 1), (.085, .030, .017, 1)), tex, "MULTIPLY")
    col = n.mix(lit, dark, n.mix(1., (1., .90, .72, 1), tex, "MULTIPLY"))
    e = n("ShaderNodeEmission", Color=col, Strength=bright); al = n("ShaderNodeMapRange", i0=r, i1=.985, i2=1.0, i3=1., i4=0.).outputs[0]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0])
    o = quad("moon", m, c); R = 4500.; C = V(cam); o.scale = (R * math.radians(deg) / 2 * 1.25,) * 3
    for f, el in ((1, elev - rise), (F, elev)):
        q = V((math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
        o.location = C + q * R; o.rotation_euler = (-q).to_track_quat("Z", "Y").to_euler(); o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    if rise: linear(o)
    return o


DUSK = [(0., (.115, .10, .125)), (.10, (.060, .078, .125)), (.35, (.022, .036, .078)), (1., (.010, .018, .045))]
def eclipse_night(az=95):
    haze(5000, (.030, .038, .060)); exp = look("night", az=az, elev=24, strength=.10); sky(DUSK, 1.); return exp


def moving_z(o, f0, z0, f1, z1): o.location.z = z0; o.keyframe_insert("location", frame=f0); o.location.z = z1; o.keyframe_insert("location", frame=f1)


def skyline(c, x0, y0, x1, y1, hs, churches=8, k=1., seed=5):
    """The far city as in s03b and s61: shots_haul's house blocks and materials, and its Hagia Sophia (at hs, no minarets) and churches with
    the same measures, set on this model's ground. Distances shortened."""
    import shotlib
    keep, settings = dict(shotlib.SHOTS), shotlib._eevee
    import shots_haul as HL                                      # only its city parts: its shots must not appear in this file's list
    shotlib.SHOTS.clear(); shotlib.SHOTS.update(keep); shotlib._eevee = settings
    rng = random.Random(seed); G = W.terrain_fns(0., W.BREACH_X, W.BREACH_HW)["city"]; M = kit.Mesh(); used = [(*hs, 52 * k)]
    def dome(x, y, z, rad, f=.62): M.lathe([(rad, -3), (rad, 0)] + [(rad * math.cos(a * .1745), rad * f * math.sin(a * .1745)) for a in range(1, 10)], 24, "Z", (x, y, z), 1)
    x, y = hs; z = G(x, y) - 1
    def box(a, b, d, e, f, g): M.box(x + a * k, x + b * k, y + d * k, y + e * k, z + f * k, z + g * k, 0)
    box(-36, 36, -35, 35, -8, 21); box(-19, 19, -20, 20, 21, 37); dome(x, y, z + 40 * k, 16.5 * k, .72); dome(x - 19 * k, y, z + 27 * k, 15 * k, .7); dome(x + 19 * k, y, z + 27 * k, 15 * k, .7)
    for s in (1, -1):
        for a in (-17, 9): box(a, a + 8, s * 28 - 9, s * 28 + 9, 0, 34)
    for i in range(churches):
        for _ in range(60):
            x, y = x0 + (x1 - x0) * (i + rng.random()) / churches, rng.uniform(y0, y1)
            if all(math.hypot(x - a, y - b) > d + 24 for a, b, d in used): break
        q = rng.uniform(.5, .9) * k; used.append((x, y, 26 * q)); z = G(x, y) - 1
        M.box(x - 13 * q, x + 13 * q, y - 13 * q, y + 13 * q, z - 6, z + 17 * q, 0); dome(x, y, z + 25 * q, 7.5 * q, .8); M.lathe([(7.5 * q, 0), (7.5 * q, 8 * q)], 20, "Z", (x, y, z + 17 * q), 0)
        for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)): dome(x + 8.5 * q * a, y + 8.5 * q * b, z + 18 * q, 3.6 * q, .8)
    M.obj("churches", [HL.town_mats()[2], HL.B.mat("lead", lambda n: kit.mat_plain(n, (.25, .27, .28), .6, .2, .4, bump=0))], c, smooth_angle=35)
    spots = []; nx, ny = int((x1 - x0) / 38), int((y1 - y0) / 37)
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (i + .5) * 38 + rng.uniform(-6, 6), y0 + (j + .5) * 37 + rng.uniform(-6, 6)
            if rng.random() < .55 + .4 * j / ny and all(math.hypot(x - a, y - b) > d + 10 for a, b, d in used): spots.append((x, y))
    HL.blocks(c, spots, G, 5)


# ------------------------------------------------------------------ s05c, s21: the wall-walk
WALK = dict(x0=55., x1=620., damage=0., bridge=False)
def walk_scene(c, detail=.35):
    haze(1700, (.60, .60, .64)); exp = look("low_sun", az=236, elev=27, sky=.75); W.build(c, detail=detail, **WALK); skyline(c, 640, 170, 1480, 600, (1090, 350), 9); return exp


@shot("s05c", row="s05", at=262, frames=131)
def s05c(c, F):
    exp = walk_scene(c)
    S.spawn(c, "byzantine", "idle", (105, 3.75, W.IW_WALK), heading=250, variant=0, palette=0, lod=0)
    cam_move([(1, (84.5, 2.6, 15.6), (110, 1.6, 12.9)), (F, (91.0, 2.4, 14.4), (110, 2.6, 13.3))], 32); return exp


@shot("s21", row="s21", at=0, frames=78)
def s21(c, F):
    exp = walk_scene(c, .7)
    for k, x in enumerate((97.5, 112, 126)):
        S.spawn(c, "byzantine", "idle", (x, 3.75, W.IW_WALK), heading=250 + 7 * k, variant=k, phase=k * 17, lod=0)
    for k in range(9): S.spawn(c, "byzantine", "idle", (103 + 21 * k + 3 * (k % 2), -17.3, W.OW_WALK), heading=266, variant=k % 3, phase=k * 23, lod=1)
    cam_move([(1, (84.6, .4, 17.6), (113, -3.0, 11.6)), (F, (87.4, .2, 17.0), (115, -3.0, 11.9))], 30); return exp


# ------------------------------------------------------------------ s07: the triple line at dawn
@shot("s07", row="s07", at=0, frames=192)
def s07(c, F):
    haze(2100, (.72, .60, .54)); exp = look("dawn", az=128, elev=13, strength=5.6, sky=.95, exposure=.62)
    W.build(c, x0=-330., x1=1150., damage=0., detail=.6, bridge=True); skyline(c, -60, 400, 960, 604, (470, 560), 10, k=.9)
    cam_move([(1, (-66, -92, 33), (34, -10, 8)), (F, (4, -86, 38), (112, -12, 9.5))], 30); return exp


# ------------------------------------------------------------------ s08: the section, layer by layer
CUT = -134.0
def earth_face(c):
    """The cut face as soil with stones in it, instead of the model's even strata."""
    m, n = kit._start("cut_soil"); pos = n("ShaderNodeNewGeometry").outputs["Position"]
    N = lambda sc, d=5.: n("ShaderNodeTexNoise", Vector=pos, Scale=sc, Detail=d).outputs[0]
    col = n.mix(n.ramp(N(.22), .36, .64), (.115, .070, .040, 1), (.21, .140, .082, 1)); col = n.mix(n.math("MULTIPLY", n.ramp(N(2.3), .35, .7), .6), col, (.50, .46, .42, 1), "MULTIPLY")
    v = n("ShaderNodeTexVoronoi", Vector=pos, Scale=1.9); rnd = n("ShaderNodeSeparateXYZ", i0=v.outputs["Color"]).outputs
    k = n("ShaderNodeMapRange", i0=n.math("SUBTRACT", n.math("MULTIPLY", rnd[0], .36), v.outputs["Distance"]), i1=0., i2=.03).outputs[0]
    col = n.mix(k, col, n.mix(rnd[1], (.17, .145, .115, 1), (.33, .29, .23, 1)))
    kit._finish(m, n, col, .96, n.math("ADD", n.math("MULTIPLY", k, .7), N(3.5)), .8, .12)
    bpy.data.objects["section"].data.materials[3] = m
    rng = random.Random(12); T = W.terrain_fns(0., W.BREACH_X, W.BREACH_HW); st = W.Scatter(); ts = [W.tpl_stone(rng, 1, .8, .7, .25, 0) for _ in range(6)]
    for a, b, f, q in ((-86, -58.5, "out", 170), (-55.5, -38.5, "moat", 130), (-35.5, -20, "para", 200), (-16, -1.2, "peri", 260), (5.8, 33, "city", 220)):
        for _ in range(q): y = rng.uniform(a, b); st.add(rng.choice(ts), (CUT - .06, y, rng.uniform(W.SECT_BOT + .3, T[f](CUT, y) - .35)), W.rrot(rng), .10 + .42 * rng.random() ** 3, rng.random())
    st.obj("cut_stones", [kit.mat_plain("cut_stone", (.27, .235, .185), .95, .3, 2.)], c)


def section_scene(c, lit):
    """lit: (ditch, outer wall, killing ground, inner wall, towers) = frame at which each layer lights up (<= 0: already lit)."""
    haze(6000); exp = look("day", az=322, elev=27, sky=.75)
    W.build(c, x0=-330., x1=CUT, damage=0., cutaway=True, detail=.8)
    earth_face(c)
    g = kit.Mesh(); g.box(-900, 900, -900, 900, W.SECT_BOT - .4, W.SECT_BOT - .02); g.obj("table", [kit.mat_plain("table", (.11, .085, .062), .95, .1, .2)], c)
    for x, y, z, h, k in ((CUT - 1.8, -47.5, W.MOAT_Z + .1, 290, 1), (CUT - 1.6, -28, W.PARA_Z, 285, 0), (CUT - 1.0, -17.6, W.OW_WALK, 280, 1), (CUT - 1.7, -9.5, W.PERI_Z, 290, 2), (CUT - 1.1, 1.7, W.IW_WALK, 285, 0)):
        S.spawn(c, "byzantine", "idle", (x, y, z), heading=h, variant=k, phase=k * 20, lod=0)
    towers = W.inner_towers()
    def fn(n, s):
        P = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeNewGeometry").outputs["Position"]).outputs; x, y, z = P[0], P[1], P[2]
        gt = lambda a, b: n.math("GREATER_THAN", a, b); lt = lambda a, b: n.math("LESS_THAN", a, b); mul = lambda *a: a[0] if len(a) == 1 else n.math("MULTIPLY", a[0], mul(*a[1:]))
        on = [drv(n, f"min(1,max(0,(frame-{f})/14.))") if f > 0 else 1. for f in lit]
        near = None
        for t in towers:
            if t > CUT or t < -330: continue
            k = lt(n.math("ABSOLUTE", n.math("SUBTRACT", x, t)), 6.35); near = k if near is None else n.math("ADD", near, k)
        tw = mul(near, gt(y, -9.3), lt(y, 6.), gt(z, W.PERI_Z + .03)); inner = n.math("SUBTRACT", 1., tw)
        edge = n.math("SUBTRACT", -.12, mul(.45, lt(z, 4.2)))                                        # the inner wall's footing is wider than the wall
        zones = [mul(lt(y, -36.7), on[0]), mul(gt(y, -36.7), lt(y, -16.75), on[1]), mul(gt(y, -16.75), lt(y, edge), inner, on[2]), mul(gt(y, edge), inner, on[3]), mul(tw, on[4])]
        k = zones[0]
        for q in zones[1:]: k = n.math("ADD", k, q)
        off = n.math("SUBTRACT", 1., n.math("MINIMUM", k, 1.))
        return n("ShaderNodeMixShader", i0=n.math("MULTIPLY", off, .66), i1=s, i2=n("ShaderNodeEmission", Color=(.060, .070, .092, 1), Strength=1.).outputs[0]).outputs[0]
    patch(fn, lambda m: m.name != "table"); return exp


@shot("s08a", row="s08", at=0, frames=217)
def s08a(c, F):
    exp = section_scene(c, (17, 97, 172, 900, 900))
    cam_move([(1, (CUT + 25, -54, 4.0), (CUT - 4, -45.5, -2.0)), (92, (CUT + 25, -42, 6.5), (CUT - 5, -33, 1.0)), (F, (CUT + 22, -20, 10.5), (CUT - 6, -10.5, 4.6))], 30); return exp


@shot("s08b", row="s08", at=217, frames=164)
def s08b(c, F):
    exp = section_scene(c, (0, 0, 0, 7, 105))
    cam_move([(1, (CUT + 17, -17, 9.5), (CUT - 4, -1, 7.8)), (64, (CUT + 20, -20, 11.5), (CUT - 5, -4, 9.0)), (F, (CUT + 34, -32, 15.5), (CUT - 7, -10, 8.3))], 30); return exp


# ------------------------------------------------------------------ s09: from the ditch floor
@shot("s09", row="s09", at=0, frames=153)
def s09(c, F):
    haze(3500); exp = look("low_sun", az=236, elev=26, strength=4.8, sky=.75)
    W.build(c, x0=-330., x1=330., damage=0., detail=1.0, bridge=False)
    cam_move([(1, (-93, -54.2, -5.6), (-62, -39, -3.2)), (60, (-90, -54.6, -4.6), (-58, -34, 0.0)), (F, (-84, -55.2, .4), (-50, -20, 4.6))], 23); return exp


# ------------------------------------------------------------------ s20: the army
def tents(c, T, spots, seed=3):
    rng = random.Random(seed); cloth = [kit.mat_plain(f"tent{i}", col, .95, .18, .8, bump=.1) for i, col in enumerate(((.58, .52, .42), (.40, .055, .04), (.44, .37, .26)))]; pr = []
    for i in range(3):
        for kind in range(2):
            M = kit.Mesh(); r = 2.6 if kind else 2.1; k = 14
            M.lathe([(r, 0), (r * .97, 1.5), (r * 1.04, 1.45), (r * .45, 2.7 if kind else 2.4), (.05, 3.9 if kind else 3.1), (0, 4.0 if kind else 3.2)], k)
            M.lathe([(.04, 3.8 if kind else 3.0), (.03, 4.8 if kind else 3.8), (0, 4.85 if kind else 3.85)], 5)
            o = M.obj(f"tent_{i}{kind}", [cloth[i]], c); o.hide_render = o.hide_viewport = True; pr.append(o)
    for x, y in spots:
        o = kit.instance(rng.choice([pr[0], pr[1], pr[4], pr[5], pr[0], pr[4], pr[2], pr[3]]), "tent", c, (x, y, T(x, y) - .1), rng.uniform(0, 6), rng.uniform(.9, 1.35))


def army_scene(c, act="march"):
    haze(2600, (.64, .64, .68)); exp = look("low_sun", az=214, elev=19, sky=.72)
    W.build(c, x0=-420., x1=520., damage=0., detail=.35, bridge=False)
    return exp, W.terrain_fns(0., W.BREACH_X, W.BREACH_HW)["out"]


@shot("s20a", row="s20", at=0, frames=80)
def s20a(c, F):
    exp, T = army_scene(c); skyline(c, -820, 400, 280, 604, (-400, 560), 10); cr = lambda *a, **k: S.crowd(c, *a, ground=T, **k); far_men(("azap", "janissary"), "march")
    cr("janissary", "march", (-11, -238, 9, -205), 170, seed=1, heading=90, lod=1)
    cr("ottoman_standard", "march", (-9, -204, 7, -202), 4, seed=2, heading=90, lod=0)
    for i, (x0, x1, y0, y1, k) in enumerate(((17, 60, -250, -190, "azap"), (-66, -20, -240, -185, "azap"), (70, 130, -260, -170, "janissary"), (-150, -76, -240, -160, "azap"), (20, 110, -165, -130, "azap"))):
        cr(k, "march", (x0, y0, x1, y1), 260, seed=10 + i, heading=90, lod=2)
    g = lambda x, y, h: V((x, y, T(x, y) + h))
    cam_move([(1, g(12.5, -243, 3.2), g(-2, -190, 2.6)), (F, g(12.0, -239, 5.4), g(-1, -180, 3.0))], 30); return exp


BLOCKS = [(-276 + 46 * i + 11 * (j % 2), -112 - 38 * j) for j in range(6) for i in range(13)]
@shot("s20b", row="s20", at=80, frames=161)
def s20b(c, F):
    exp, T = army_scene(c); skyline(c, -640, 400, 640, 604, (-205, 560), 11, k=.85); far_men(("azap", "janissary"), "march"); cr = lambda *a, **k: S.crowd(c, *a, ground=T, **k)
    for i, (x, y) in enumerate(BLOCKS):
        cr("janissary" if i % 4 == 1 else "azap", "march", (x - 19, y - 12, x + 19, y + 12), 150, seed=i, heading=90, lod=2)
    cr("ottoman_standard", "march", (-110, -286, 120, -278), 14, seed=90, heading=90, lod=1)
    rng = random.Random(4); tents(c, T, [(x + rng.uniform(-4, 4), -352 + 11 * j + rng.uniform(-3, 3)) for j in range(3) for x in range(-150, 160, 13) if abs(x) > 24])
    cam_move([(1, (-34, -412, 33), (0, -150, 9)), (F, (22, -420, 45), (6, -150, 15))], 30); return exp


@shot("s20c", row="s20", at=241, frames=157)
def s20c(c, F):
    exp, T = army_scene(c); far_men(("azap", "janissary"), "idle"); cr = lambda *a, **k: S.crowd(c, *a, ground=T, **k)
    for i, (x, y) in enumerate(BLOCKS):
        cr("janissary" if i % 4 == 1 else "azap", "idle", (x - 19, y - 12, x + 19, y + 12), 150, seed=i, heading=90, lod=2)
    rng = random.Random(4); tents(c, T, [(x + rng.uniform(-5, 5), -424 + 14 * j + rng.uniform(-3, 3)) for j in range(6) for x in range(-300, 320, 15)])
    for k, x in enumerate((37.2, 42.8)): S.spawn(c, "byzantine", "idle", (x, 1.35, W.IW_WALK), heading=268, variant=k, phase=k * 30, lod=0)
    cam_move([(1, (44.6, 9.5, 16.5), (30, -60, 9.0)), (F, (42.6, 9.4, 16.8), (29, -60, 8.6))], 28); return exp


# ------------------------------------------------------------------ s41: the bitten moon
def fires(c, T, pts, cam, lights=2, size=1.0, power=900.):
    """Camp fires: three flames each on crossed logs, and a cheap painted glow on the grass (only the nearest `lights` are real lamps)."""
    rng = random.Random(77); P = []; logs = kit.Mesh()
    m = bpy.data.materials.new("fireglow"); m.use_nodes = True; m["nopatch"] = 1; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m)
    d = n("ShaderNodeVectorMath", props={"operation": "DISTANCE"}, i0=n("ShaderNodeTexCoord").outputs["UV"], i1=(.5, .5, 0)).outputs["Value"]
    a = n.math("POWER", n.ramp(d, .5, .02), 2.4); e = n("ShaderNodeEmission", Color=(1., .36, .08, 1), Strength=n.math("MULTIPLY", a, .32))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=e.outputs[0], i1=n("ShaderNodeBsdfTransparent").outputs[0]).outputs[0])
    near = sorted(pts, key=lambda p: (p[0] - cam[0]) ** 2 + (p[1] - cam[1]) ** 2)
    for i, (x, y) in enumerate(near):
        z = T(x, y); P.append((x, y, z - .05))
        for k in range(2): P.append((x + rng.uniform(-.35, .35) * size, y + rng.uniform(-.3, .3) * size, z - .1 - rng.uniform(.1, .3) * size))
        for k in range(4): t = k * .8 + rng.random(); dx, dy = .55 * size * math.cos(t), .55 * size * math.sin(t); logs.face([(x - dx - .07, y - dy, z), (x + dx - .07, y + dy, z), (x + dx + .07, y + dy, z + .18 * size), (x - dx + .07, y - dy, z + .18 * size)])
        if i >= lights: g = quad("glow", m, c); g.location = (x, y, z + .12); g.scale = (4.2 * size,) * 3
    logs.obj("fire_logs", [kit.mat_plain("char", (.03, .02, .015), .9)], c)
    torches(c, P, cam, size=size, lights=0); f = bpy.data.materials["flame"]
    q = next(x for x in f.node_tree.nodes if x.type == "EMISSION"); q.inputs["Strength"].default_value = 2.3; q.inputs["Color"].default_value = (1., .30, .045, 1)
    for i, (x, y) in enumerate(near[:lights]):
        l = bpy.data.lights.new("fire", "POINT"); l.color = (1., .45, .16); l.energy = power; l.shadow_soft_size = .4; l.use_custom_distance = True; l.cutoff_distance = 30
        o = bpy.data.objects.new("fire", l); c.objects.link(o); o.location = (x, y, T(x, y) + 1.3 * size); l.driver_add("energy").driver.expression = f"{power}*(.86+.09*sin(frame*.61+{i*1.7})+.05*sin(frame*1.37+{i*2.9}))"


@shot("s41a", row="s41", at=0, frames=165)
def s41a(c, F):
    exp = eclipse_night(); W.build(c, x0=-330., x1=430., damage=0., detail=.3, bridge=False); skyline(c, -380, 400, 400, 604, (205, 560), 8); T = W.terrain_fns(0., 60, 19)["out"]
    a, z = V((-22, -214, 11)), V((-14, -204, 13)); moon(c, z, 84.5, 9.6, 3.4, F, rise=8.8)
    rng = random.Random(8); fires(c, T, [(rng.uniform(-90, 95), rng.uniform(-178, -100)) for _ in range(46)], a, size=1.0)
    S.crowd(c, "azap", "idle", (-60, -165, 70, -118), 90, seed=2, heading=90, lod=1, ground=T)
    cam_move([(1, a, (2, 0, 24)), (F, z, (5, 0, 27))], 42); return exp


@shot("s41b", row="s41", at=165, frames=127)
def s41b(c, F):
    exp = eclipse_night(); W.build(c, x0=-110., x1=250., damage=0., detail=.3, bridge=False)
    a, z = V((70, -120, 3)), V((74, -118, 3.4)); moon(c, z, 82.4, 13.9, 3.4, F, rise=1.0)
    cam_move([(1, a, (81.5, 0, 28.0), 126), (F, z, (82.2, 0, 28.4), 141)], 126); return exp


@shot("s41c", row="s41", at=292, frames=138)
def s41c(c, F):
    exp = eclipse_night(); W.build(c, x0=-200., x1=330., damage=0., detail=.4); skyline(c, -400, 330, 470, 604, (190, 545), 8)
    bpy.data.objects["sun"].data.energy = .6                                          # rim light from the moon's side
    for k, (x, y, h) in enumerate(((35.9, 4.0, 100), (35.05, 3.75, 82), (31.7, 4.05, 94), (29.0, 3.8, 84))): S.spawn(c, "byzantine", "idle", (x, y, W.IW_WALK), heading=h, variant=k % 3, phase=k * 21, lod=0)
    a, z = V((34.4, -.2, 14.15)), V((33.4, -.5, 14.35)); moon(c, z, 91, 12.5, 4.2, F, rise=1.2)
    cam_move([(1, a, (33.6, 30, 14.7)), (F, z, (32.8, 30, 15.1))], 30); return exp


@shot("s41d", row="s41", at=430, frames=73)
def s41d(c, F):
    exp = eclipse_night(); W.build(c, x0=-200., x1=330., damage=0., detail=.3, bridge=False); skyline(c, -720, 400, 230, 604, (-236, 560), 9); T = W.terrain_fns(0., 60, 19)["out"]
    a, z = V((24, -196, T(24, -196) + 2.3)), V((21, -193, T(21, -193) + 2.7)); moon(c, z, 97, 13.5, 3.6, F, rise=.6)
    rng = random.Random(3); fires(c, T, [(12, -181), (24, -172)] + [(rng.uniform(-70, 90), rng.uniform(-160, -95)) for _ in range(34)], a, size=1.25, power=1300)
    S.crowd(c, "azap", "attack", (4, -186, 9.5, -176), 9, seed=4, heading=75, variants=(1,), lod=0, ground=T); S.crowd(c, "janissary", "attack", (15, -178, 21, -174), 7, seed=5, heading=100, variants=(0, 1), lod=0, ground=T)
    S.crowd(c, "azap", "attack", (18, -169, 32, -163), 14, seed=6, heading=88, variants=(1,), lod=1, ground=T); S.crowd(c, "ottoman_standard", "idle", (2, -166, 26, -160), 4, seed=7, heading=90, lod=1, ground=T)
    S.crowd(c, "azap", "attack", (-60, -155, 70, -110), 130, seed=8, heading=100, variants=(1, 2), lod=1, ground=T)
    cam_move([(1, a, (14, -170, a.z + 3.0)), (F, z, (13, -170, z.z + 3.2))], 30); return exp


# ------------------------------------------------------------------ s42: icon, hail, fog
GREY = [(0., (.36, .38, .40)), (.2, (.27, .29, .32)), (1., (.15, .17, .20))]
def storm(st=.8, az=250):
    haze(900, (.30, .32, .35)); exp = look("day", az=az, elev=50, strength=1.3, color=(.80, .88, 1.), exposure=.75); sky(GREY, st); return exp


def icon_texture():
    """An original, plain Virgin and Child on gold ground (the real icon's painting is lost; its look is assumed)."""
    h, w = 1024, 800; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); X = (X - w / 2) / (w / 2); Y = (Y - h / 2) / (w / 2)      # X -1..1, Y -1.28..1.28 downwards
    rng = np.random.default_rng(2); img = np.zeros((h, w, 3), np.float32); img[:] = (.55, .34, .10)
    crack = rng.normal(0, .02, (h // 4, w // 4)).repeat(4, 0).repeat(4, 1); img *= (1 + crack[..., None] + .10 * np.sin(X * 3 + Y * 2)[..., None])
    def el(cx, cy, rx, ry, col, s=.012, tilt=0.):
        a, b = X - cx, Y - cy; a, b = a * math.cos(tilt) + b * math.sin(tilt), b * math.cos(tilt) - a * math.sin(tilt)
        k = np.clip((1 - np.hypot(a / rx, b / ry)) / s, 0, 1)[..., None]; img[:] = img * (1 - k) + np.array(col, np.float32) * k
    RED, BLUE, SKIN_, GOLD_ = (.13, .022, .025), (.035, .055, .11), (.40, .22, .115), (.66, .43, .14)
    el(-.05, -.50, .50, .50, (.30, .15, .03)); el(-.05, -.50, .475, .475, GOLD_)                                       # halo
    el(-.02, 1.05, .86, 1.15, RED); el(-.05, -.42, .34, .44, RED); el(-.02, .55, .30, .55, BLUE)                                         # veil and body
    el(-.04, -.38, .205, .30, (.05, .012, .012)); el(-.04, -.37, .19, .28, SKIN_)                                       # face
    for s in (-1, 1): el(-.04 + s * .082, -.42, .048, .017, (.03, .018, .012)); el(-.04 + s * .082, -.475, .062, .010, (.10, .05, .03))
    el(-.035, -.33, .014, .10, (.28, .14, .07)); el(-.04, -.205, .048, .012, (.24, .06, .045)); el(-.13, -.33, .03, .16, (.31, .165, .085), .4)
    el(.38, .13, .255, .255, (.30, .15, .03)); el(.38, .13, .235, .235, GOLD_)                                          # the child
    el(.40, .68, .27, .42, (.46, .25, .06), .012, .25); el(.38, .14, .135, .165, (.10, .05, .03)); el(.375, .165, .115, .14, SKIN_)
    for s in (-1, 1): el(.375 + s * .048, .145, .026, .010, (.03, .018, .012))
    el(.375, .245, .03, .008, (.24, .06, .045)); el(-.33, .52, .20, .065, SKIN_, .05, -.45); el(.20, .92, .22, .07, SKIN_, .05, .25)       # hands
    for k in range(7): a = k / 6; el(-.62 + .10 * a, .25 + a * .85, .010, .14, GOLD_, .3, -.2)
    for x, y in ((-.05, -.80), (-.52, .22)): el(x, y, .035, .035, GOLD_)
    edge = np.maximum(np.abs(X), np.abs(Y) / 1.28) > .93; img[edge] = (.16, .03, .025)
    im = bpy.data.images.new("icon", w, h, float_buffer=True); px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(img[::-1], 0, 1); im.pixels.foreach_set(px.ravel()); im.pack() if False else None; return im


def icon(c):
    """Panel 0.80 x 1.02 m, face to -Y, on a carrying board with two poles (assumed); origin at the panel's centre."""
    m, n = kit._start("icon_face"); t = n("ShaderNodeTexImage", Vector=n("ShaderNodeUVMap").outputs[0], props=dict(image=icon_texture())).outputs[0]; kit._finish(m, n, t, .34)
    gold = kit.mat_plain("icon_gilt", (.42, .25, .065), .38, .3, 9., metallic=.75); wood = kit.mat_wood("icon_pole", (.16, .09, .045), 0); M = kit.Mesh(); w, h = .40, .51
    M.face([(-w, -.03, -h), (w, -.03, -h), (w, -.03, h), (-w, -.03, h)], 0, [(0, 0), (1, 0), (1, 1), (0, 1)]); M.box(-w, w, -.029, .03, -h, h, 2, bottom=True)
    for a in ((-w - .07, w + .07, -h - .07, -h), (-w - .07, w + .07, h, h + .07), (-w - .07, -w, -h, h), (w, w + .07, -h, h)): M.box(a[0], a[1], -.055, .04, a[2], a[3], 1, bottom=True)
    M.box(-.62, .62, -.09, .09, -h - .15, -h - .07, 2, bottom=True)
    return M.obj("icon", [m, gold, wood], c)


def clergy(c, men, F, v, act="march"):
    """Gowned men walking with both hands on a pole. men: (x, y, z, mirror, palette); the pole stands .22 m in front and .20 m to the left of a man
    (to the right if mirrored). act="idle": they stand and reach out for what has fallen. Borrows the engineer's gown and cap (dress assumed) with a pose of our own; the soldier module is left as it was."""
    keep = S.pose, S.held, S.ONLY["engineer"], S.PALETTE["engineer"]
    def pose(kind, var, act, f):
        if kind != "engineer": return keep[0](kind, var, act, f)
        if act == "idle": P = keep[0]("woman", 0, "idle", f); P.update(hR=S.V(.40, -.20, 1.06), hL=S.V(.42, .20, 1.10), prot=S.V(0, 12, 0), hro=S.V(0, 16, 0)); return P
        P = keep[0]("gunner", 0, "march", f); P.update(abs=1., hR=S.V(.21, .17, 1.52), hL=S.V(.21, .20, 1.80), eR=S.V(-.3, -.8, -.6), eL=S.V(-.3, .9, -.5), cro=S.V(0, 0, 0), prot=S.V(0, 2, 0)); return P
    try:
        S.pose, S.held = pose, lambda k, v_, a: (None, None) if k == "engineer" else keep[1](k, v_, a)
        S.ONLY["engineer"] = (act,); S.PALETTE["engineer"] = [((.13, .022, .028), (.30, .20, .07)), ((.050, .046, .056), (.12, .07, .04)), ((.30, .25, .17), (.13, .03, .03)), ((.075, .045, .030), (.10, .06, .04))]
        for i, (x, y, z, mir, pal) in enumerate(men):
            o = S.spawn(c, "engineer", act, (x, y, z), heading=270, phase=i * 13, palette=pal, mirror=mir, travel=False, lod=0)
            o.data.attributes["size"].data.foreach_set("vector", [1., -1. if mir else 1., 1.])                     # true size, so that hands meet poles
            for f in (1, F): o.location.y = -v * f; o.keyframe_insert("location", frame=f)
            linear(o)
    finally: S.pose, S.held, S.ONLY["engineer"], S.PALETTE["engineer"] = keep


@shot("s42a", row="s42", at=0, frames=88)
def s42a(c, F):
    S.CLEAN_SHAVEN.add("woman")
    """The icon carried high on two poles by gowned bearers, among crosses and onlookers."""
    exp = storm(.95); W.build(c, x0=-200., x1=200., damage=0., detail=.5); T = W.terrain_fns(0., 60, 19); R = T["road"]; G = T["city"]
    ic = icon(c); wood = kit.mat_wood("staff", (.16, .09, .045), 2); gilt = kit.mat_plain("cross_gilt", (.42, .25, .065), .38, .3, 9., metallic=.75); y0 = 34.; v = S.SPEED["march"] / 30; H = 2.78
    st = kit.Mesh()
    for s in (-1, 1): st.lathe([(.022, -1.75), (.022, -.62)], 10, origin=(.34 * s, 0, 0))
    st = st.obj("icon_staffs", [wood], c, smooth_angle=60); st.parent = ic; X = []
    for i, (dx, dy, h) in enumerate(((-1.35, 1.2, 2.45), (1.45, 1.5, 2.55), (-.75, 3.4, 2.7), (.95, 4.0, 2.8))):                  # processional crosses
        M = kit.Mesh(); M.lathe([(.02, 0), (.02, h)], 8); M.lathe([(0, h - .02), (.05, h + .03), (.05, h + .07), (0, h + .12)], 10, mat=1)
        M.box(-.03, .03, -.015, .015, h + .10, h + .62, 1, bottom=True); M.box(-.17, .17, -.016, .016, h + .38, h + .44, 1, bottom=True)
        for a, b in ((-.17, .41), (.17, .41), (0, .62)): M.box(a - .045, a + .045, -.018, .018, h + b - .045, h + b + .045, 1, bottom=True)
        X.append((M.obj("cross", [wood, gilt], c), dx, dy, i))
    x = R(y0); g = G(x, y0); D = [(dx, dy) for _, dx, dy, _ in X]
    clergy(c, [(x - .54, y0 + .22, g, False, 0), (x + .54, y0 + .22, g, True, 0)] + [(x + dx + (.2 if i % 2 else -.2), y0 + dy + .22, g, bool(i % 2), 1 + i % 3) for i, (dx, dy) in enumerate(D)], F, v)
    hair, S.HAIR = S.HAIR, (.29, .150, .092)                      # the model paints a moustache on every near face: on the women it takes the colour of the skin
    for i, (dx, dy, h) in enumerate(((-2.5, -1.2, 20), (-2.35, .6, 5), (-2.9, 2.6, 350), (2.6, -.3, 165), (2.45, 1.7, 185), (3.0, 3.6, 190), (-2.2, 5.0, 330), (2.3, 6.2, 200))):      # women of the city at the roadside
        S.spawn(c, "woman", "idle", (x + dx, y0 + dy, G(x + dx, y0 + dy)), heading=h, variant=i % 2, phase=i * 11, lod=0)
    S.HAIR = hair
    pv = V((.34, 0, -.98))                                                                                                   # the right-hand man's grip: the icon tips over about it
    for f in range(1, F + 1):
        y = y0 - v * f; k = max(0, f - 66); a = .012 * math.sin(f * .15) + .0012 * k ** 2; ca, sa = math.cos(a), math.sin(a)
        ic.location = (x + pv.x + (-pv.x * ca - pv.z * sa), y, g + H + pv.z + (pv.x * sa - pv.z * ca) + .008 * math.sin(f * .42) - .00025 * k ** 2); ic.rotation_euler = (0, a, 0)
        for p in ("location", "rotation_euler"): ic.keyframe_insert(p, frame=f)
        for o, dx, dy, i in X:
            o.location = (x + dx, y + dy, g + .45 + .008 * math.sin(f * .42 + i * 2)); o.rotation_euler = (.008 * math.sin(f * .15 + i), .012 * math.sin(f * .15 + i * 2), 0)
            for p in ("location", "rotation_euler"): o.keyframe_insert(p, frame=f)
    e = y0 - v * F; cam_move([(1, (x + 1.5, y0 - 6.3, g + 1.45), (x + .1, y0, g + 2.28)), (F, (x + .9, e - 5.0, g + 1.40), (x + .15, e, g + 2.30))], 40); return exp


@shot("s42b", row="s42", at=88, frames=76)
def s42b(c, F):
    S.CLEAN_SHAVEN.add("woman")
    exp = storm(.95); W.build(c, x0=-200., x1=200., damage=0., detail=.5); T = W.terrain_fns(0., 60, 19); G = T["city"]; y = 32.; x = T["road"](y); g = G(x, y)
    ic = icon(c); rng = random.Random(6); st = W.Scatter(); gr = W.Scatter(); ts = [W.tpl_stone(rng, 1, .8, .55, .25, 0) for _ in range(5)]; tg = [W.tpl_grass(rng, 9, h) for h in (.10, .16, .22)]
    for _ in range(900):
        px, py = x + rng.uniform(-4, 4), y + rng.uniform(-3, 7); st.add(rng.choice(ts), (px, py, G(px, py)), W.rrot(rng), .015 + .09 * rng.random() ** 4, rng.random() * .6)
    for _ in range(700):
        px, py = x + rng.uniform(-6, 6), y + rng.uniform(-3, 12)
        if abs(px - T["road"](py)) > 1.7 + rng.random(): gr.add(rng.choice(tg), (px, py, G(px, py)), None, rng.uniform(.7, 1.3), rng.random())
    st.obj("road_stones", [bpy.data.materials.get("block") or kit.mat_plain("pebble", (.20, .18, .15), .95, .3)], c); gr.obj("road_grass", [kit.mat_plain("weed", (.07, .085, .03), .95, .4)], c)
    smoke(c, [(x - .3, y + .1, g + .15, 1.1, -.35, .5, 14), (x + .4, y + .2, g + .12, .9, .35, .4, 14)], (x + 1, y - 3, g + 1.2), F, (.30, .26, .21), .8)
    clergy(c, [(x + dx, y + dy, G(x + dx, y + dy), m_, pal) for dx, dy, m_, pal in ((-.80, 1.75, False, 0), (.85, 1.85, True, 0), (-1.75, 2.5, False, 1), (1.95, 2.7, True, 2), (.05, 3.3, False, 3))], F, 0., "idle")
    hair, S.HAIR = S.HAIR, (.29, .150, .092)
    for i, (dx, dy, h) in enumerate(((-2.0, .9, 340), (2.0, 1.2, 200), (2.7, 2.2, 215), (-2.7, 2.0, 325))): S.spawn(c, "woman", "idle", (x + dx, y + dy, G(x + dx, y + dy)), heading=h, variant=i % 2, phase=i * 17, lod=0)
    S.HAIR = hair
    # falls 1.3 m, lands on its lower edge, tips on to its back in the mud
    for f in range(1, F + 1):
        t = f / 30; t1 = .42
        if t < t1: z, a, ry = 2.0 - 1.31 * (t / t1) ** 2, .10, .28
        else:
            u = min(1., (t - t1) / .55); z = .69 - .60 * (u ** 2.0); a = .10 - (math.pi / 2 - .16 - .10 + .20) * u ** 2.2
            if u >= 1: k = t - t1 - .55; a += .05 * math.exp(-7 * k) * abs(math.sin(16 * k)); 
            ry = .28 * (1 - u) + .02
        ic.location = (x, y + (0 if t < t1 else .45 * min(1., (t - t1) / .55) ** 2), g + z); ic.rotation_euler = (a, ry, .25)
        for p in ("location", "rotation_euler"): ic.keyframe_insert(p, frame=f)
    cam_move([(1, (x + 1.1, y - 3.1, g + 1.15), (x, y + .2, g + .72)), (F, (x + .7, y - 2.5, g + 1.45), (x, y + .45, g + .16))], 35); return exp


def hail(c, box, F, count=2600, speed=15., seed=1, size=.014):
    """Falling stones, two stacked copies of one block so that the fall never runs out. box = (x0, y0, x1, y1, z0, height)."""
    rng = random.Random(seed); x0, y0, x1, y1, z0, H = box; M = bpy.data.meshes.new("hail"); v, f = [], []
    for i in range(count):
        x, y, z = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(0, H); s = size * rng.uniform(.6, 1.3); L = .13 * rng.uniform(.7, 1.2); k = len(v)
        v += [(x - s, y, z), (x, y - s, z), (x + s, y, z), (x, y + s, z), (x + .02, y, z + L), (x, y, z - s)]
        f += [(k + a, k + (a + 1) % 4, k + 4) for a in range(4)] + [(k + (a + 1) % 4, k + a, k + 5) for a in range(4)]
    M.from_pydata(v, [], f); M.materials.append(emit_mat("hail", (.62, .67, .72), .62))
    for j in range(2):
        o = bpy.data.objects.new("hail", M); c.objects.link(o); o.visible_shadow = False
        for fr in range(1, F + 1): o.location = (0, 0, z0 + H * j - (speed * fr / 30) % H); o.keyframe_insert("location", frame=fr)
        linear(o)


@shot("s42c", row="s42", at=164, frames=115)
def s42c(c, F):
    exp = storm(.72); W.build(c, x0=-200., x1=200., damage=0., detail=.5); T = W.terrain_fns(0., 60, 19); G = T["city"]; R = T["road"]
    m, n = kit._start("flood"); p = n("ShaderNodeNewGeometry").outputs["Position"]                         # brown runoff streaming away from the gate
    q = n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=p, i1=n("ShaderNodeCombineXYZ", i0=0., i1=drv(n, "-frame/30*1.9"), i2=drv(n, "frame/30*.5")).outputs[0]).outputs[0]
    a = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=q, Scale=(1.5, .55, 1.)).outputs[0], Scale=1.6, Detail=5.).outputs[0]
    kit._finish(m, n, n.mix(n.ramp(a, .55, .72), (.10, .070, .042, 1), (.34, .28, .20, 1)), .12, a, .9, .12)
    w = kit.Mesh(); w.face([(-60, 14, 0), (60, 14, 0), (60, 75, 0), (-60, 75, 0)]); w = w.obj("water", [m], c); moving_z(w, 1, 1.72, F, 1.98); linear(w)
    x = R(38); a, z = V((x + 3.4, 41, 3.0)), V((x + 1.4, 37.5, 3.3))
    hail(c, (x - 16, 6, x + 18, 33.5, 1.8, 14.), F, 3400)
    cam_move([(1, a, (x - 1.5, 10, 6.6)), (F, z, (x - 1.5, 10, 7.4))], 28); return exp


@shot("s42d", row="s42", at=279, frames=148)
def s42d(c, F):
    kit.HAZE = (.50, .52, .55); kit.HAZE_DIST = 1500.; exp = look("day", az=60, elev=40, strength=1.6, color=(.86, .92, 1.)); FC = (.47, .49, .52); sky([(0., FC), (.10, (.46, .48, .515)), (.4, (.34, .37, .42)), (1., (.22, .26, .32))], 1.)
    W.build(c, x0=-330., x1=900., damage=0., detail=.35, bridge=False); skyline(c, -60, 400, 960, 604, (470, 560), 10, k=.9)
    fog("-10+27*smoothstep(-12,112,frame)", ".0015+.055*smoothstep(36,84,frame)", FC, 1., rough=4.5, scale=.035, drift=1.6, thin=".0006+.0036*smoothstep(0,110,frame)")
    cam_move([(1, (-40, -84, 31), (62, -2, 11)), (F, (-22, -80, 35), (80, -2, 14))], 32); return exp


# ------------------------------------------------------------------ s52: the Kerkoporta
PX = W.POSTERN_X
def kerko(c, open_=.8):
    haze(3500); exp = look("dawn", az=236, elev=20, strength=3.2, color=(1., .82, .64), sky=.75, exposure=.45)
    W.build(c, x0=-150., x1=-55., damage=0., detail=.9, bridge=False, postern_open=open_); return exp


@shot("s52a", row="s52", at=0, frames=114)
def s52a(c, F):
    exp = kerko(c); cam_move([(1, (-89.0, -15.2, 7.6), (-85.2, 0, 7.5)), (F, (-84.9, -9.4, 6.4), (-83.9, 0, 6.2))], 32); return exp


@shot("s52b", row="s52", at=114, frames=98)
def s52b(c, F):
    exp = kerko(c); T = W.terrain_fns(0., 60, 19)["peri"]
    g = PX - .24                                                 # middle of the clear opening beside the leaf
    o = S.crowd(c, "janissary", "march", [(PX - 19, -9.5), (PX - 9.5, -6.6), (PX - 3.0, -4.3), (g - .3, -2.7), (g, -1.3), (g, .4), (g, 2.6), (g, 4.8)], 14, seed=3, width=.1, spacing=1.5, ground=T, lod=0)
    fade_men(o, [60 + 1.6 * ((i * 5) % 14) for i in range(14)], 18)
    cam_move([(1, (-85.0, -12.6, 7.2), (-85.4, 0, 6.3)), (F, (-84.3, -11.0, 6.8), (-84.8, 0, 6.2))], 30); return exp


@shot("s52c", row="s52", at=212, frames=108)
def s52c(c, F):
    exp = kerko(c); cam_move([(1, (-84.4, -7.4, 5.9), (-84.6, 0, 6.1)), (F, (-85.8, -14.6, 6.9), (-87.4, 0, 7.2))], 30); return exp


# ------------------------------------------------------------------ s60: the wall runs out of people
def stockade_scene(c):
    haze(2600, (.70, .60, .55)); exp = look("dawn", az=338, elev=13, strength=4.6, sky=.95, exposure=.5)
    W.build(c, x0=-60., x1=200., damage=1., detail=.8, bridge=False, city=False)
    T = W.terrain_fns(1., W.BREACH_X, W.BREACH_HW)
    b = kit.Mesh(); b.box(15, 105, W.MOAT_IN + .5, W.OW_F - 1, -9, .1); b.obj("backing", [kit.mat_ground("backing", amount=.3)], c)
    return exp, lambda x, y: max(T["para"](x, y) if y < W.OW_F else T["peri"](x, y), T["mound"](x, y)) + 1.5


@shot("s60a", row="s60", at=0, frames=162)
def s60a(c, F):
    exp, G = stockade_scene(c)
    S.crowd(c, "byzantine", "idle", (43.5, -16.9, 76.5, -16.5), 20, seed=6, heading=270, lod=0, ground=G)
    cam_move([(1, (47.5, -29, 7.4), (58, -17.5, 6.4)), (F, (52.5, -30, 8.0), (62, -17.5, 6.4))], 30); return exp


@shot("s60b", row="s60", at=162, frames=167)
def s60b(c, F):
    exp, G = stockade_scene(c)
    o = S.crowd(c, "byzantine", "idle", (43.5, -16.9, 76.5, -16.5), 20, seed=6, heading=270, lod=0, ground=G)
    order = list(range(20)); random.Random(12).shuffle(order); order.remove(11); order.append(11)                  # the last man stands near the middle
    gone = [0] * 20
    for k, i in enumerate(order): gone[i] = 14 + 118 * (k / 19) ** .85
    fade_men(o, gone, 14)
    cam_move([(1, (61, -30.5, 8.6), (61, -17, 6.6)), (F, (60, -35.5, 9.6), (60, -17, 7.0))], 30); return exp


if __name__ == "__main__": main()
