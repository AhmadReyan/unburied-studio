"""LF03 rows s40 s45 s46 s47 s48 s49 s51 s53 s54 s57: the mines, the last assault, the morning after.
Owner: the assault agent. Run through run_blender.py, see shotlib.py. Light goes from night to sunrise across the rows."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random
import numpy as np
from types import SimpleNamespace as NS
from shotlib import *
import build_walls as W


# ------------------------------------------------------------------ helpers
_shot = shot
def shot(id, **kw):
    """As in shotlib, plus coarser shadow maps: at full resolution the 256 MB pool overflowed and patches of moonlight came and went."""
    def deco(fn):
        def run(c, F):
            e = fn(c, F)
            if id[:3] in ("s45", "s46", "s47", "s48"):           # one shadow-casting torch among a crowd costs 15-30 s a frame
                for l in bpy.data.lights:
                    if l.type == "POINT": l.use_shadow = False
            for l in bpy.data.lights:
                if l.type != "AREA": l.shadow_maximum_resolution = .05 if l.type == "SUN" else .015
            for m in bpy.data.materials:                         # big smoke cards overlap many times: six octaves of 4D noise cost seconds per frame
                if m.name.startswith("smoke") and m.use_nodes:
                    for q in m.node_tree.nodes:
                        if q.type == "TEX_NOISE": q.inputs["Detail"].default_value = 2.5
                elif m.name.startswith("cannon_puff") and m.use_nodes:
                    for q in m.node_tree.nodes:
                        if q.type == "TEX_NOISE": q.inputs["Detail"].default_value = 3.2
            return e
        run.__doc__ = fn.__doc__; return _shot(id, **kw)(run)
    return deco


def haze(dist, color=(.62, .66, .74)): kit.HAZE_DIST, kit.HAZE = dist, color          # call before anything is built
NIGHT, BLUE, GREY = (.030, .042, .085), (.13, .19, .32), (.40, .44, .50)


def site(c, gate=0., city=False):
    """The walls with the breach, plus height functions: g = ground, step = the assumed fighting step behind the stockade."""
    W.build(c, damage=1., bridge=False, city=city, gate_open=gate); T = W.terrain_fns(1., W.BREACH_X, W.BREACH_HW)
    b = kit.Mesh(); b.box(15, 105, W.MOAT_IN + .5, W.OW_F - 1, -9, .1); b.obj("backing", [kit.mat_ground("backing", amount=.3)], c)      # closes a gap at the moat edge
    W.sheet("gapfill", [-60 + 1.1 * i for i in range(220)], [-59.5, -58., -57., -56.7, -55.6] + [-55 + .9 * i for i in range(21)], lambda x, y: (T["out"](x, y) if y < -56.5 else min(T["moat"](x, y), .3)) - .16, lambda x, y: 1., W.mats()["terrain"], c)      # an earth bank where the ditch facing is broken: sky showed under the plain
    def g(x, y):
        if y < W.MOAT_OUT: return T["out"](x, y)
        if y < W.MOAT_IN: return T["moat"](x, y)
        z = T["para"](x, y) if y < W.OW_F else T["peri"](x, y) if y < W.IW_F + 1.6 else T["city"](x, y)
        return max(z, T["mound"](x, y)) if -37.9 < y < -12.4 and abs(x - W.BREACH_X) < W.BREACH_HW * 1.6 else z
    return NS(T=T, g=g, step=lambda x, y: g(x, y) + 1.25)


def lamp(c, loc, power, reach=20., color=(1., .50, .20), shadow=False, flicker=True, size=.2, seed=0, keys=None):
    """Point light. keys: [(frame, factor)] instead of the flicker."""
    l = bpy.data.lights.new("lamp", "POINT"); l.color = color; l.energy = power; l.shadow_soft_size = size; l.use_shadow = shadow; l.use_custom_distance = True; l.cutoff_distance = reach
    o = bpy.data.objects.new("lamp", l); c.objects.link(o); o.location = loc
    if keys:
        for f, k in keys: l.energy = power * k; l.keyframe_insert("energy", frame=f)
    elif flicker: l.driver_add("energy").driver.expression = f"{power}*(.86+.09*sin(frame*.61+{seed * 1.7:.2f})+.05*sin(frame*1.37+{seed * 2.9:.2f}))"
    return o


def spot(c, loc, target, power, angle=60, blend=.5, color=(1., .85, .68), size=.5, shadow=True, reach=None):
    l = bpy.data.lights.new("spot", "SPOT"); l.color = color; l.energy = power; l.spot_size = math.radians(angle); l.spot_blend = blend; l.shadow_soft_size = size; l.use_shadow = shadow
    if reach: l.use_custom_distance = True; l.cutoff_distance = reach
    o = bpy.data.objects.new("spot", l); c.objects.link(o); o.location = loc; o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return o


def fill(c, frm, strength, color, test, name="fill", shadow=False):
    """A sun that lights only the objects for which test(object) is true. frm: direction the light comes from."""
    l = bpy.data.lights.new(name, "SUN"); l.energy = strength; l.color = color; l.angle = .1; l.use_shadow = shadow; o = bpy.data.objects.new(name, l); c.objects.link(o)
    o.rotation_euler = V(frm).to_track_quat("Z", "Y").to_euler(); R = bpy.data.collections.new(name + "_receivers"); o.light_linking.receiver_collection = R
    for q in bpy.data.objects:
        if q.type == "MESH" and test(q): R.objects.link(q)
    return o


def rim_men(c, frm, strength, color=(.66, .78, 1.)):
    """Cool edge light on men and ladders only, so that they stand off the warm rubble. Call it after the men are made."""
    return fill(c, frm, strength, color, lambda o: o.name.startswith(("SOL_", "ladder", "siege_ladder", "crowd_", "ranks_", "rear_guard")) or any(m.type == "NODES" for m in o.modifiers), "rim_men")


def ride(o, F, fn, f0=1):
    """Key an object's location on every frame from fn(frame)."""
    for f in range(f0, F + 1): o.location = fn(f); o.keyframe_insert("location", frame=f)
    linear(o); return o


def only(o, first=None, last=None):
    """Visible only inside [first, last]."""
    if first and first > 1: o.hide_render = True; o.keyframe_insert("hide_render", frame=first - 1); o.hide_render = False; o.keyframe_insert("hide_render", frame=first)
    if last: o.hide_render = False; o.keyframe_insert("hide_render", frame=last); o.hide_render = True; o.keyframe_insert("hide_render", frame=last + 1)
    return o


def flames(c, pts, cam, size=.6, name="flames", seed=1, strength=4., rise=8, speed=2.2, color=(1., .40, .09), fire=False):
    """Any number of flames as ONE mesh of cards that face `cam`. pts: (x, y, z of the base[, first frame[, scale]])."""
    rnd = random.Random(seed); C = V(cam); vs, uv, t0, rr = [], [], [], []
    for p in pts:
        k = size * (p[4] if len(p) > 4 else 1.) * rnd.uniform(.85, 1.15); d = C - V(p[:3]); d.z = 0; d.normalize(); r = V((-d.y, d.x, 0)) * k * .5; b = V(p[:3])
        vs += [b - r, b + r, b + r + V((0, 0, k * 1.5)), b - r + V((0, 0, k * 1.5))]; uv += [0, 0, 1, 0, 1, 1, 0, 1]; t0 += [float(p[3]) if len(p) > 3 else -99.] * 4; rr += [rnd.random() * 40] * 4
    m = bpy.data.materials.new(name); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m)
    U = n("ShaderNodeUVMap").outputs[0]; at = lambda a: n("ShaderNodeAttribute", props=dict(attribute_name=a, attribute_type="GEOMETRY")).outputs["Fac"]
    def clock(expr): v = n("ShaderNodeValue"); v.outputs[0].driver_add("default_value").driver.expression = expr; return v.outputs[0]
    vec = U
    if fire: q = n("ShaderNodeSeparateXYZ", i0=U); vec = n("ShaderNodeCombineXYZ", X=q.outputs[0], Y=n.math("SUBTRACT", n.math("MULTIPLY", q.outputs[1], .75), clock(f"frame/30*{speed * .55}"))).outputs[0]      # tongues climb
    nz = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=vec, W=n.math("ADD", at("rnd"), clock(f"frame/30*{speed * (.3 if fire else 1.)}")), Scale=5.5 if fire else 3.0, Detail=3. if fire else 2.5).outputs[0]
    age = n.math("DIVIDE", n.math("SUBTRACT", clock("frame*1.0"), at("t0")), float(rise), True)
    s = n("ShaderNodeSeparateXYZ", i0=U); y = n.math("DIVIDE", s.outputs[1], n.math("ADD", .02, age))
    dx = n.math("ABSOLUTE", n.math("ADD", n.math("SUBTRACT", s.outputs[0], .5), n.math("MULTIPLY", n.math("SUBTRACT", nz, .5), n.math("MULTIPLY", y, 1.5 if fire else .8))))
    w = n.math("MULTIPLY", n.math("SUBTRACT", 1., y), n.math("ADD", .12, n.math("MULTIPLY", y, .75)))
    core = n.math("SUBTRACT", w, dx); al = n.math("MULTIPLY", n.ramp(core, 0., .16 if fire else .08), n.math("GREATER_THAN", age, .01))
    e = n("ShaderNodeEmission", Color=(*color, 1), Strength=strength)
    if fire:                                                     # dark orange edge, yellow heart, thinner towards the top
        k = n.ramp(n.math("SUBTRACT", core, n.math("MULTIPLY", y, .10)), .03, .26); n.t.links.new(n.mix(k, (1., .11, .008, 1), (1., .50, .11, 1)), e.inputs[0]); n.t.links.new(n.math("ADD", .5, n.math("MULTIPLY", k, strength)), e.inputs[1]); al = n.math("MULTIPLY", al, .88)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0])
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], [tuple(range(i, i + 4)) for i in range(0, len(vs), 4)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv)
    me.attributes.new("t0", "FLOAT", "POINT").data.foreach_set("value", t0); me.attributes.new("rnd", "FLOAT", "POINT").data.foreach_set("value", rr); me.materials.append(m)
    o = bpy.data.objects.new(name, me); c.objects.link(o); o.visible_shadow = False; return o


_post = {}
def post(c, x, y, z, h=1.9):
    """A torch on a pole stuck in the ground; returns the flame's base."""
    me = bpy.data.meshes.get("torch_post")
    if not me:
        m = kit.Mesh(); m.lathe([(.026, -.3), (.022, 1.), (.045, 1.01), (.055, 1.06), (.05, 1.12), (0, 1.13)], 8); o = m.obj("torch_post", [kit.mat_plain("torch_wood", (.055, .032, .018))], c); me = o.data; me.name = "torch_post"; bpy.data.objects.remove(o)
    o = bpy.data.objects.new("torch_post", me); c.objects.link(o); o.location = (x, y, z); o.scale = (1, 1, h); t = .05 * math.sin(x * 7); o.rotation_euler.x = t; return (x, y - math.sin(t) * h * 1.05, z + h * 1.05)


def bearer(c, F, x, y, g, heading=90, act="march", v=0, phase=0, light=0., shadow=False, start=0., lod=0):
    """A torch bearer; light > 0 gives him a light that travels with him."""
    S.spawn(c, "torchbearer", act, (x, y, 0 if act in S.SPEED else g(x, y)), heading, phase, v, ground=g if act in S.SPEED else None, lod=lod)
    if light:
        h = math.radians(heading); d = V((math.cos(h), math.sin(h), 0)); sp = S.SPEED.get(act, 0.); r = random.Random(hash((round(x, 2), round(y, 2))) & 0xffff)
        rate = [r.uniform(.92, 1.08) for _ in range(1)][0] if act == "run" else 1.
        o = lamp(c, (x, y, 0), light, 16., shadow=shadow, seed=x)
        def at(f): p = V((x, y, 0)) + d * (sp * rate * (f - 1) / 30 + .25) + V((d.y, -d.x, 0)) * .3; p.z = g(p.x, p.y) + 2.25; return p
        if sp: ride(o, F, at)
        else: o.location = at(1)


_rock = []
def rocks(c, items, F, ground):
    """Falling stones. items: (release frame, start (x,y,z), velocity, size). Ballistic flight, one low bounce, then still. Hidden before release."""
    mats = [bpy.data.objects["rubble"].material_slots[0].material] if "rubble" in bpy.data.objects else [kit.mat_plain("stone", (.30, .26, .20))]
    rnd = random.Random(5); mes = []
    for i in range(3):
        t = W.tpl_stone(random.Random(i), 1, .85, .7, .22, .06); me = bpy.data.meshes.new("falling_stone"); me.from_pydata([tuple(v) for v in t[0]], [], [tuple(int(k) for k in f) for f in t[1]]); me.materials.append(mats[0]); mes.append(me)
    for i, (f0, p0, v, size) in enumerate(items):
        if f0 > F: continue
        o = bpy.data.objects.new("falling_stone", mes[i % 3]); c.objects.link(o); o.scale = (size,) * 3; p, v = V(p0), V(v); w = V([rnd.uniform(-6, 6) for _ in range(3)]); r = V([rnd.uniform(0, 6) for _ in range(3)]); bounced = 0
        only(o, f0)
        for f in range(max(1, f0), F + 1):
            o.location = p; o.rotation_euler = r; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
            if bounced > 2: continue
            v = v + V((0, 0, -9.81 / 30)); p = p + v / 30; r = r + w / 30; z = ground(p.x, p.y) + size * .35
            if p.z < z: p.z = z; bounced += 1; v = V((v.x * .45, v.y * .45, -v.z * (.22 if bounced < 3 else 0))); w = w * .5
        linear(o)


def throwers(c, F, pts, heading, z, kind="byzantine", seed=0, vel=(3.0, .9), ground=None, size=.24):
    """Men heaving stones: (x, y) each with his own rhythm; every stone leaves the hands on the clip's release frame."""
    rnd = random.Random(seed); out = []; h = math.radians(heading); d = V((math.cos(h), math.sin(h), 0))
    for i, (x, y) in enumerate(pts):
        zz = z(x, y) if callable(z) else z; ph = rnd.randrange(48); S.spawn(c, kind, "throw", (x, y, zz), heading + rnd.gauss(0, 6), ph, i % S.KINDS[kind], palette=i)
        for f in range(1, F + 1):
            if (f - 1 + ph) % 48 == S.THROW_AT + 1: out.append((f, V((x, y, zz)) + d * .52 + V((0, 0, 1.76)), d * vel[0] * rnd.uniform(.8, 1.25) + V((rnd.uniform(-.4, .4), 0, vel[1])), size * rnd.uniform(.85, 1.2)))
    rocks(c, out, F, ground)


def ladder_team(c, F, x, y, heading, g, men=4, length=7., seed=0, start=1, level=None):
    """Men running with a siege ladder on their shoulders, heads between the rungs."""
    h = math.radians(heading); d = V((math.cos(h), math.sin(h), 0)); L = S.ladder(c, (0, 0, 0), 0, length, lean=0); L.rotation_euler.z = h; gap = round((length - 1.6) / (men - 1) / S.RUNG) * S.RUNG; first = round(.7 / S.RUNG) * S.RUNG + S.RUNG / 2
    obs = [S.spawn(c, "azap", "carry", (0, 0, 0), heading, (i * 5 + seed * 7) % 22, (i + seed) % 3, palette=(i * 2 + seed) % 5, travel=False) for i in range(men)]
    pos = lambda f, a: V((x, y, 0)) + d * (S.SPEED["carry"] * (f - start) / 30 + a)
    foot = lambda p: g(p.x, p.y)
    zs = {}
    for f in range(1, F + 1):
        a, b = pos(f, first), pos(f, first + gap * (men - 1)); za, zb = [sum(foot(p + d * k) for k in (-.6, -.3, 0, .3, .6)) / 5 for p in (a, b)]; zs[f] = (za, zb)
        p = pos(f, 0); s = (zb - za) / (gap * (men - 1)); p.z = za - s * first + S.CARRY_Z; L.location = p; L.rotation_euler = (0, -math.atan(s), h); L.keyframe_insert("location", frame=f); L.keyframe_insert("rotation_euler", frame=f)
        for i, o in enumerate(obs):
            q = pos(f, first + gap * i - .11); q.z = za + (zb - za) * i / (men - 1); o.location = q; o.keyframe_insert("location", frame=f)
    for o in obs + [L]: linear(o)


def back_glow(c, cam, F, pts, color=(.55, .20, .06), glow=.55): smoke(c, pts, cam, F, color=color, glow=glow)


# ------------------------------------------------------------------ s40: the war under the walls
MX = -98.
def mine(c, plug=True, lamps=((-27.2, 55.), (-17.6, 55.)), moon=.55, sky=.03, soil_k=1.):
    haze(4200., NIGHT); W.build(c, x0=-190., x1=MX, cutaway=True, mines=True)
    for o in list(c.objects):
        if o.name.startswith(("lamp_", "mine_light_")): bpy.data.objects.remove(o)
    kit.lighting(sun_elev=34, sun_az=335, strength=moon, sky=sky, warm=(.50, .64, 1.)); r = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "VALTORGB")
    for k in r.color_ramp.elements: k.color = [k.color[i] * (.35, .50, 1.)[i] for i in range(3)] + [1]
    r.color_ramp.elements[0].color = (.004, .006, .012, 1)
    soil = bpy.data.objects["section"].material_slots[3].material; cam = (MX + 9, -22, -9)
    if plug:                                                     # the earth still standing between the two galleries
        M = kit.Mesh(); n = 9; zs = [-11.2 + 3.5 * i / n for i in range(n + 1)]; a = [-23.45 + .30 * W.ns(z * 1.7, 5) + .12 * W.ns(z * 6, 8) for z in zs]; b = [-21.35 + .30 * W.ns(z * 1.9, 15) + .12 * W.ns(z * 6, 18) for z in zs]; X0, X1 = MX - 2.6, MX + .006
        for i in range(n):
            p, q = zs[i], zs[i + 1]; M.face([(X1, a[i], p), (X1, b[i], p), (X1, b[i + 1], q), (X1, a[i + 1], q)], 0, [(a[i], p), (b[i], p), (b[i + 1], q), (a[i + 1], q)])
            for j in range(4):
                u, v = X0 + (X1 - X0) * j / 4, X0 + (X1 - X0) * (j + 1) / 4; w = lambda x, y, z: y + (.28 * W.ns(x * 1.4, z * 1.4, y > -22) if x < X1 - .01 else 0)
                M.face([(u, w(u, a[i], p), p), (v, w(v, a[i], p), p), (v, w(v, a[i + 1], q), q), (u, w(u, a[i + 1], q), q)], 0); M.face([(v, w(v, b[i], p), p), (u, w(u, b[i], p), p), (u, w(u, b[i + 1], q), q), (v, w(v, b[i + 1], q), q)], 0)
        M.obj("plug", [soil], c, merge=False)
    pts = []
    for i, (y, pw) in enumerate(lamps):
        z = W.tunnel(y)[1] - .62; m = kit.Mesh(); m.lathe([(0, 0), (.05, .01), (.06, .04), (.02, .055), (0, .055)], 10); m.box(-.012, .012, -.012, .012, .05, .62); o = m.obj("oil_lamp", [kit.mat_plain("clay", (.16, .08, .045))], c); o.location = (MX - 1.5, y, z)
        pts.append((MX - 1.44, y, z + .05)); lamp(c, (MX - 1.15, y, z + .16), pw, 14., color=(1., .56, .24), shadow=True, seed=i, size=.05)
    if pts: flames(c, pts, cam, .13, "lampflame", strength=14.)
    earth = lambda o: o.name.split(".")[0] in ("section", "plug")
    fill(c, (.45, .55, .70), 1.5 * soil_k, (.56, .68, 1.), earth, "soil_cool", shadow=True); fill(c, (.35, -.90, -.25), .55 * soil_k, (1., .60, .34), earth, "soil_warm", shadow=True)      # low angles: the grain of the earth shows
    return lambda x, y: (W.tunnel(y) or (-10.,))[0]


@shot("s40a", row="s40", at=0, frames=113)
def s40a(c, F):
    g = mine(c, moon=1.7, sky=.12, soil_k=.35); night_men(c, g)
    m = bpy.data.materials.new("behind"); m.use_nodes = True; b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.012, .009, .007, 1); b.inputs["Roughness"].default_value = 1.      # earth behind the gallery roof: sky showed through a slit
    me = bpy.data.meshes.new("behind"); me.from_pydata([(MX - 3.4, y, z) for y, z in ((-30, -8.8), (-12, -8.8), (-12, -3), (-30, -3))], [], [(0, 1, 2, 3)]); me.materials.append(m); c.objects.link(bpy.data.objects.new("behind", me))
    cam_move([(1, (-70, -39, 5.5), (-98, -20.5, -.8)), (62, (-87.5, -25.6, -7.4), (-98, -22.4, -9.1)), (F, (-92.4, -22.7, -9.15), (-98, -22.4, -9.5))], 29); return 1.0


def night_men(c, g, dig=True):
    s = lambda k, a, x, y, h, p=0, v=0, **kw: S.spawn(c, k, a, (MX - x, y, g(0, y) + .02), h, p, v, travel=False, **kw)
    s("miner", "attack", .7, -25.35, 90, 0, 0); s("miner", "attack", 1.45, -25.75, 84, 19, 1); s("miner", "idle", .7, -28.95, 95, 10, 1, palette=1)
    s("engineer", "idle", 1.0, -20.35, 270, 0, mirror=True); s("miner", "idle", 1.45, -18.75, 335, 5, 0, palette=2); s("genoese", "idle", .85, -17.1, 285, 30, 2, palette=1); s("miner", "idle", 1.3, -15.2, 280, 40, 1)


@shot("s40b", row="s40", at=113, frames=95)
def s40b(c, F):
    g = mine(c, lamps=((-27.2, 60.),)); night_men(c, g)
    m = S.spawn(c, "miner", "march", (MX - .8, -30.6, g(0, -30.6)), 90, 0, 0, palette=0, travel=False)
    cam_move([(1, (-92.9, -30.0, -9.0), (-98.6, -27.0, -9.75)), (F, (-94.0, -28.6, -9.2), (-98.7, -25.9, -9.75))], 33); m.hide_render = True; return 1.0


@shot("s40c", row="s40", at=208, frames=141)
def s40c(c, F):
    g = mine(c, lamps=((-16.0, 48.),)); night_men(c, g); L = V((MX - .74, -20.70, g(0, -20.35) + 1.20))
    flames(c, [(L.x, L.y, L.z)], (-90, -18, -9), .10, "handlamp", strength=14.); lamp(c, L + V((.12, .0, .12)), 22., 7., color=(1., .56, .24), shadow=False, seed=3)
    cam_move([(1, (-92.4, -16.2, -8.9), (-98.8, -18.1, -9.3)), (F, (-94.0, -18.9, -8.8), (-98.9, -19.6, -9.1))], 33); return 1.0


@shot("s40d", row="s40", at=349, frames=96)
def s40d(c, F):
    g = mine(c, plug=False, lamps=((-24.3, 60.), (-18.9, 60.)))
    for i, (y, x, v) in enumerate(((-19.6, .8, 0), (-18.1, 1.4, 2), (-16.7, .75, 0), (-15.0, 1.35, 2), (-13.4, .8, 0))): S.spawn(c, "genoese", "march", (MX - x, y, 0), 270, i * 7, v, palette=i, ground=g)
    for x, y, h, a in ((.6, -23.6, 20, 0), (1.3, -24.6, 120, 0)): o = S.gear(c, "spear", (MX - x, y, g(0, y) + .06), (90, 0, h)); o.hide_render = True
    cam_move([(1, (-91.6, -24.2, -8.7), (-98.6, -22.0, -9.5)), (F, (-92.6, -25.0, -8.9), (-98.8, -22.4, -9.6))], 37); return 1.0


@shot("s40e", row="s40", at=445, frames=83)
def s40e(c, F):
    """The gallery burns. Nobody is in the picture."""
    g = mine(c, plug=False, lamps=()); r = random.Random(4); cam = (-91.5, -25.5, -8.6); pts = []
    for i in range(64):
        y = -21.5 - 13 * (i / 64) + r.uniform(-.5, .5); x = r.choice((.3, .95, 1.6)) + r.uniform(-.15, .15); t = -20 + 62 * (i / 64) ** .9
        pts.append((MX - x, y, g(0, y) + r.choice((0, 0, .05, .1)), t, r.uniform(.6, 1.5)))
    flames(c, pts, cam, .95, "minefire", strength=1.5, rise=16, speed=3., fire=True)
    for i, (y, t) in enumerate(((-22.6, -10), (-26.0, 12), (-29.5, 32), (-33., 48))): lamp(c, (MX - .9, y, -9.4), 110., 13., color=(1., .42, .12), shadow=i in (0, 1), size=.4, keys=[(1, 1. if t < 1 else 0.)] + [(f, min(1., max(0., (f - t) / 14)) * (.80 + .2 * math.sin(f * .9 + i * 2) * math.sin(f * .37 + i))) for f in range(3, F + 1, 3)])
    smoke(c, [(MX - 1.2, -22 - 2.2 * i, -8.95, 1.5 + .2 * (i % 3), 0, .85, 1 if i < 2 else 6 + i * 6) for i in range(7)], cam, F, color=(.16, .075, .035), glow=.5)
    cam_move([(1, (-92.4, -23.6, -8.8), (-98.8, -25.2, -9.7)), (F, (-92.0, -26.8, -8.6), (-98.8, -27.6, -9.6))], 37); return .9


# ------------------------------------------------------------------ s45: one torch, then a thousand
def night(az=300, exp=1.0, **k): haze(1500., NIGHT); return look("night", az=az, exposure=exp, **k)


@shot("s45a", row="s45", at=0, frames=189)
def s45a(c, F):
    haze(1e6, NIGHT); st = site(c); exp = look("night", az=60, elev=30, strength=.5); r = random.Random(8); X, Y = 40., -104.; g = st.g
    front = lambda f: 0. if f < 52 else 420. * ((f - 52) / 105.) ** 2.1                 # metres the light has run along the line
    when = lambda x, y: 52 + 105. * (math.hypot(x - X, y - Y) * r.uniform(.8, 1.3) / 420.) ** (1 / 2.1)
    c0, c1 = (X + 1.3, Y + 3.0, g(X, Y) + 1.75), (64, -72, g(64, -72) + 8.5)
    m = S.flame_material(); N = m.node_tree.nodes; N["ox"].outputs[0].default_value, N["oy"].outputs[0].default_value = X, Y; v = N["ignite"].outputs[0]
    for f in [1, 8, 9, 14] + list(range(52, F + 1, 3)): v.default_value = -5. if f < 9 else max(1.6, front(f)); v.keyframe_insert("default_value", frame=f)
    S.spawn(c, "torchbearer", "idle", (X, Y, g(X, Y)), 78, 0, 0, palette=3)
    clear = lambda x, y: not (X - 5 < x < X + 16 and y > Y - 2.4)
    near = [(x, y) for x, y in ((r.uniform(-45, 78), -84 - 46 * r.random() ** 1.3) for _ in range(430)) if clear(x, y)]; lit = near[::2]
    S._emit(c, "torchbearer", "idle", [dict(pos=(x, y, g(x, y)), heading=90 + r.gauss(0, 10), phase=12 * r.randrange(6)) for x, y in lit], 1, 1, 1, name="bearers")
    S._emit(c, "azap", "idle", [dict(pos=(x, y, g(x, y)), heading=90 + r.gauss(0, 12), phase=12 * r.randrange(6)) for x, y in near[1::2]], 5, 1, 1, name="line")
    far = [(x, y) for x, y in [(r.uniform(-520, 420), -80 - 60 * r.random() ** 1.2) for _ in range(1500)] + [(r.uniform(-520, 420), -130 - abs(r.gauss(0, 90))) for _ in range(900)] if not (-45 < x < 78 and y > -130)]
    flames(c, [(x, y, g(x, y) + 1.9, when(x, y)) for x, y in far], c1, .62, "farflames")
    lamp(c, (X + .32, Y + .55, g(X, Y) + 2.35), 75., 14., shadow=True, keys=[(1, 0.), (8, 0.), (13, 1.2)] + [(f, .9 + .16 * math.sin(f * .6) * math.sin(f * 1.3)) for f in range(17, F + 1, 3)])
    got = []
    for x, y in sorted(lit, key=lambda p: math.hypot(p[0] - 34, p[1] + 92)):           # lights stand at real bearers, well apart
        if len(got) < 22 and all(math.hypot(x - a, y - b) > 7.5 for a, b in got) and math.hypot(x - X, y - Y) > 5: got.append((x, y))
    for x, y in got: t = when(x, y); lamp(c, (x + .3, y + .3, g(x, y) + 2.5), 170., 17., keys=[(1, 0.), (t, 0.), (t + 12, 1.)])
    w = bpy.context.scene.world.node_tree; b = next(n for n in w.nodes if n.type == "BACKGROUND").inputs[1]; sun = bpy.data.lights["sun"]; sun.use_shadow = False; s0, e0 = b.default_value, sun.energy
    for f, k in ((1, .0), (30, .06), (120, 1.)):
        b.default_value = s0 * k; b.keyframe_insert("default_value", frame=f); sun.energy = e0 * k; sun.keyframe_insert("energy", frame=f)
    cam_move([(1, c0, (X, Y, g(X, Y) + 1.72)), (52, (X + 1.9, Y + 4.2, g(X, Y) + 1.9), (X, Y, g(X, Y) + 1.75)), (F, c1, (6, -108, g(6, -108) + 3.2))], 30); return exp


# ------------------------------------------------------------------ s46: the first wave
def fires(c, cam, F, k=1.):
    """Fires behind the stockade: warm haze that puts the defenders in silhouette."""
    back_glow(c, cam, F, [(46, -11, 7.5, 10, .3, .55 * k), (58, -9, 8.5, 13, .25, .6 * k), (71, -11, 7.5, 11, .3, .5 * k)], color=(.60, .20, .055), glow=.42)


@shot("s46a", row="s46", at=0, frames=154)
def s46a(c, F):
    haze(1500., NIGHT); st = site(c); exp = look("night", az=62, elev=32, strength=.75, sky=.06); g = st.g; a, z = (41, -57, 5.6), (47.5, -49, 5.2)
    S.crowd(c, "azap", "run", (47, -66, 75, -39), 95, seed=1, heading=90, lod=1, ground=g); S.crowd(c, "azap", "attack", (48, -21.6, 73, -19.6), 22, seed=2, heading=90, lod=1, ground=g)
    for i, (x, y) in enumerate(((50, -42), (58, -47), (66, -41), (72, -50), (54, -58), (63, -60))): bearer(c, F, x, y, g, act="run", v=i % 2, phase=i * 5, light=(240. if i < 4 else 0), shadow=i == 1)
    for i, x in enumerate((50, 58.5, 67)): ladder_team(c, F, x, -52 + 3 * (i % 2), 90, g, seed=i)
    P = [post(c, x, -24.5 + (i % 2) * 2, g(x, -24.5 + (i % 2) * 2), 1.7) for i, x in enumerate((46, 55, 64, 73))]; Q = [post(c, x, -15.8, st.step(x, -15.8), 2.6) for x in (49, 57, 66, 74)]
    flames(c, P + Q, z, .6)
    for i, p in enumerate(P): lamp(c, V(p) + V((0, -.4, .6)), 260., 15., seed=i, shadow=i == 2)
    for i, p in enumerate(Q[1:3]): lamp(c, V(p) + V((0, .3, .5)), 200., 13., seed=i + 7)
    S.crowd(c, "byzantine", "attack", (45, -17.2, 75, -16.3), 26, seed=6, heading=270, lod=1, ground=st.step); S.crowd(c, "byzantine_standard", "idle", (55, -15.9, 66, -15.4), 2, seed=7, heading=270, ground=st.step)
    for x, y in ((50, -46), (58, -42), (66, -44)): lamp(c, (x, y, g(x, y) + 4.2), 300., 15., seed=x)      # fill for the men nearest to us
    rim_men(c, (.85, -.28, .45), 1.25); fires(c, z, F); cam_move([(1, a, (59, -27, 3.6)), (F, z, (60.5, -21, 4.6))], 32); return exp


# outer wall still standing at x 86-103: foot of the ladders y -21.95 for 9 m ladders
LAD = (88.4, 91.6, 95.2, 98.6)
def ladders(c, g, men=True, seed=3):
    for i, x in enumerate(LAD): S.ladder(c, (x, -21.95, g(x, -21.95) - .05), 90, 9.)
    if men: S.crowd(c, "azap", "climb", [(x, -21.95, g(x, -21.95) - .05) for x in LAD], 12, seed=seed, heading=90, ladder_length=9., lod=0)


@shot("s46b", row="s46", at=154, frames=105)
def s46b(c, F):
    haze(1500., NIGHT); st = site(c); exp = look("night", az=62, elev=32, strength=.75, sky=.06); g = st.g; a, z = (77.5, -31.6, 2.5), (80.0, -31.0, 2.9)
    ladders(c, g)
    ladder_team(c, F, 74.0, -30.5, 28, g, seed=1); ladder_team(c, F, 70.5, -26.6, 16, g, seed=2); ladder_team(c, F, 69.0, -34.5, 20, g, seed=4)
    S.crowd(c, "azap", "run", (72, -29, 84, -24), 12, seed=4, heading=20, lod=0, ground=g); S.crowd(c, "azap", "idle", (86.5, -25.4, 100, -23.4), 13, seed=8, heading=90, lod=0, ground=g)
    throwers(c, F, [(x, -17.75) for x in (87.6, 90, 93.4, 96.8, 100.2)], 270, W.OW_WALK, seed=2, ground=g)
    P = [post(c, x, y, g(x, y), 1.8) for x, y in ((86.0, -26.8), (93.4, -25.6), (100.5, -26.5), (81.5, -22.5))]; flames(c, P, z, .6)
    for i, p in enumerate(P): lamp(c, V(p) + V((0, 0, .5)), 330., 17., seed=i, shadow=i in (0, 1))
    Q = [post(c, x, -17.1, W.OW_WALK, 1.7) for x in (89.0, 98.4)]; flames(c, Q, z, .55, "wallfl", 3)
    for i, p in enumerate(Q): lamp(c, V(p) + V((0, -.2, .5)), 110., 9., seed=i + 5)
    back_glow(c, z, F, [(92, -8, 9, 14, .3, .5), (104, -10, 9, 12, .3, .4)], color=(.60, .20, .055), glow=.35)
    cam_move([(1, a, (89, -23.0, 4.0)), (F, z, (92, -20.6, 5.4))], 27); return exp


@shot("s46c", row="s46", at=259, frames=88)
def s46c(c, F):
    """The wave breaks and runs back; a line with drawn sabres is waiting for it."""
    haze(1500., NIGHT); st = site(c); exp = look("night", az=62, elev=32, strength=.75, sky=.06); g = st.g; a, z = (56.6, -57.6, 2.9), (58.4, -56.4, 2.7)
    S.crowd(c, "azap", "run", (49, -44, 73, -27), 62, seed=11, heading=270, lod=0, ground=g)
    for i, (x, y, d) in enumerate(((54.5, -47.6, 16), (61.8, -46.6, 34), (65.5, -47.8, 48), (50.6, -46.4, 58))): S.spawn(c, "azap", "fall", (x, y, g(x, y)), 262 + 8 * i, d, 1, palette=i)
    S._emit(c, "janissary", "attack", [dict(pos=(x, y, g(x, y)), heading=90 + h, phase=p, variant_index=v) for x, y, h, p, v in ((53.0, -50.9, 8, 4, 0), (56.3, -51.6, -4, 21, 1), (60.6, -50.8, 4, 33, 0), (64.0, -51.4, -8, 12, 1), (67.6, -50.6, 0, 27, 0), (49.8, -51.4, 0, 16, 1))], 3, 1, 0, name="rear_guard")
    for x, y in ((51.4, -53.4), (65.8, -53.0)): lamp(c, (x, y, g(x, y) + 2.6), 420., 12., seed=x)
    P = [post(c, x, y, g(x, y), 1.8) for x, y in ((52, -40), (62, -37), (70, -41), (47.5, -47))] + [post(c, x, -24.5, g(x, -24.5), 1.7) for x in (50, 58, 67)]; flames(c, P, z, .62)
    for i, p in enumerate(P[:6]): lamp(c, V(p) + V((0, 0, .5)), 380. if i < 4 else 260., 19., seed=i, shadow=i in (0, 1))
    S.crowd(c, "byzantine", "attack", (45, -17.2, 75, -16.3), 26, seed=6, heading=270, lod=1, ground=st.step)
    rim_men(c, (.85, -.28, .45), 1.25); fires(c, z, F, 1.1); smoke(c, [(52, -30, 4, 12, .5, .35), (68, -32, 4, 13, .4, .35)], z, F, color=(.45, .17, .06), glow=.30)
    cam_move([(1, a, (59.5, -45, 2.0)), (F, z, (60.2, -45, 1.8))], 28); return exp


# ------------------------------------------------------------------ s47: the second wave
@shot("s47a", row="s47", at=0, frames=54)
def s47a(c, F):
    haze(1500., NIGHT); st = site(c); exp = look("night", az=62, elev=32, strength=.8, sky=.07); g = st.g; a, z = (47.6, -22.6, 8.2), (49.2, -22.1, 7.9)
    S.crowd(c, "azap", "attack", (50, -20.6, 76, -18.9), 34, seed=2, heading=90, lod=0, ground=g); S.crowd(c, "azap", "run", (50, -34, 76, -25), 46, seed=5, heading=90, lod=0, ground=g)
    S.crowd(c, "byzantine", "attack", (48, -16.9, 76, -16.4), 34, seed=6, heading=270, lod=0, ground=st.step, jitter=.12); S.crowd(c, "genoese", "attack", (49, -16.0, 76, -15.6), 14, seed=16, heading=270, lod=0, ground=st.step)
    Q = [post(c, x, -15.2, st.step(x, -15.2), 2.6) for x in (53, 60, 68, 75)]; P = [post(c, x, -23.4, g(x, -23.4), 1.7) for x in (52.2, 60, 70)]; flames(c, P + Q, z, .6)
    for i, p in enumerate(Q[:3]): lamp(c, V(p) + V((0, -.3, .5)), 260., 14., seed=i, shadow=i == 0)
    for i, p in enumerate(P): lamp(c, V(p) + V((0, 0, .5)), 280., 15., seed=i + 4, shadow=i == 0)
    fires(c, z, F, .7); cam_move([(1, a, (59, -18.4, 6.2)), (F, z, (60.5, -18.1, 6.3))], 30); return exp


def stair(x, y):
    """Ramp under the steps beside the gate (x 21): 12 m up on the walk, down to the city ground."""
    return W.IW_WALK if y < W.IW_B else max(W.CITY_Z, W.IW_WALK - (y - W.IW_B) / .33 * (W.IW_WALK - W.CITY_Z) / 40)


@shot("s47b", row="s47", at=54, frames=100)
def s47b(c, F):
    """Women and children carry stones up the stair behind the inner wall."""
    S.CLEAN_SHAVEN.add("woman"); haze(1500., NIGHT); st = site(c); exp = look("night", az=40, elev=36, strength=.9, sky=.07); X = 21.; a, z = (18.0, 6.6, 13.5), (18.3, 6.0, 13.9); sp = .62
    for i in range(9):
        child = i in (2, 5, 7); y0 = 7.0 + 1.55 * i; x = X + (.45 if i % 2 else -.45); o = S.spawn(c, "woman", "march", (0, 0, 0), 270, i * 11, i % 2, palette=i % 4, travel=False); o.scale = (.72,) * 3 if child else (1, 1, 1)
        ride(o, F, lambda f, y0=y0, x=x: (x, y0 - sp * (f - 1) / 30, stair(x, y0 - sp * (f - 1) / 30 + .10) + .02))
    P = [post(c, 23.05, 9.6, stair(0, 9.6) - 2.6, 4.6), post(c, 23.05, 14.6, stair(0, 14.6) - 2.6, 4.6), post(c, 24.5, 4.2, W.IW_WALK, 1.9)]; flames(c, P, z, .6)
    for i, p in enumerate(P): lamp(c, V(p) + V((-.2, 0, .5)), (230., 230., 150.)[i], 16., seed=i, shadow=i == 0)
    lamp(c, (19.2, 5.6, 14.6), 130., 10., seed=9)
    S.crowd(c, "byzantine", "idle", (23, .9, 40, 2.2), 7, seed=3, heading=270, lod=1, ground=lambda x, y: W.IW_WALK)
    back_glow(c, z, F, [(26, -7, 13, 16, .3, .5), (42, -7, 13, 16, .3, .5)], color=(.60, .20, .055), glow=.40)
    cam_move([(1, a, (21.1, 11.2, 9.0)), (F, z, (21.2, 9.8, 10.2))], 28); return exp


@shot("s47c", row="s47", at=154, frames=98)
def s47c(c, F):
    """Along the battlements: the stones go over."""
    haze(1500., NIGHT); st = site(c); exp = look("night", az=62, elev=32, strength=.9, sky=.08); g = st.g; a, z = (82.6, -23.4, 9.6), (84.0, -22.8, 10.6)
    throwers(c, F, [(x, -17.7) for x in (87.8, 89.3, 90.9, 92.6, 94.4, 96.3, 98.3, 100.4)], 268, W.OW_WALK, seed=5, vel=(4.3, 1.5), ground=g, size=.36); lamp(c, (91, -24.5, 8.6), 330., 14., seed=8)
    ladders(c, g, seed=9); S.crowd(c, "azap", "attack", (86.5, -27, 104, -22.8), 34, seed=9, heading=90, lod=1, ground=g)
    P = [post(c, x, y, g(x, y), 1.8) for x, y in ((89.0, -27.4), (96.5, -28.2), (104, -27))]; Q = [post(c, x, -17.05, W.OW_WALK, 1.75) for x in (90.1, 97.3, 103.5)]; flames(c, P + Q, z, .58)
    for i, p in enumerate(Q): lamp(c, V(p) + V((-.2, -.1, .5)), 150., 11., seed=i)
    for i, p in enumerate(P): lamp(c, V(p) + V((0, 0, .5)), 380., 17., seed=i + 4)
    cam_move([(1, a, (92.5, -19.4, 6.4)), (F, z, (93.5, -19.8, 5.6))], 27); return exp


# ------------------------------------------------------------------ s48: the Janissaries
def dusk(name="predawn", az=70, elev=26, **k): return look(name, az=az, elev=elev, **k)


@shot("s48a", row="s48", at=0, frames=132)
def s48a(c, F):
    haze(420., BLUE); st = site(c); exp = dusk(strength=.8, sky=.12); g = st.g; X = 57.; v = S.SPEED["march"] / 30; y0 = -72.5
    S.ranks(c, "janissary", "march", (X, y0), 11, 3, seed=1, ground=g, variants=(2,), palettes=(0, 0, 3), dx=.88, dy=1.35)
    S.ranks(c, "janissary", "march", (X, y0 - 4.2), 11, 3, seed=2, ground=g, variants=(0,), palettes=(0, 0, 3), dx=.88, dy=1.35)
    S.ranks(c, "janissary", "march", (X, y0 - 8.4), 11, 9, seed=3, ground=g, variants=(2,), palettes=(0, 0, 3), dx=.88, dy=1.35, lod=1)
    for s in (-1, 1): S.ranks(c, "janissary", "march", (X + s * 12.5, y0 - 1.4), 11, 9, seed=5 + s, ground=g, variants=(1 + (s > 0),), palettes=(1, 1, 0), dx=.88, dy=1.35, lod=1)
    S.crowd(c, "ottoman_standard", "march", (X - 5, y0 - 4, X + 5, y0 - 3.4), 3, seed=5, heading=90, ground=g)
    for i, (dx, dy) in enumerate(((-5.9, -1), (5.9, -2.2), (-6.0, -8), (6.0, -9.5), (-18.5, -4), (18.6, -5))): bearer(c, F, X + dx, y0 + dy, g, v=i % 2, phase=i * 5, light=260. if i < 4 else 0., shadow=i == 0)
    smoke(c, [(X - 16, y0 - 22, 4, 16, .4, .5), (X + 4, y0 - 26, 4, 20, .3, .55), (X + 22, y0 - 20, 4, 16, .3, .5)], (X, -60, 2), F, color=(.34, .36, .42), glow=.34)
    gz = g(X, -66); cam_move([(1, (X - 4.4, y0 + 6.2, gz + 1.25), (X - .5, y0, gz + 1.45)), (F, (X - 2.0, y0 + 6.0 + v * F * .93, gz + 1.35), (X + .5, y0 + v * F, gz + 1.45))], 32); return exp


def cam_fn(cam):
    import build_ships
    fc = sorted((k for k in build_ships._fcurves(cam.animation_data.action) if k.data_path == "location"), key=lambda k: k.array_index); return lambda f: V([k.evaluate(f) for k in fc])


@shot("s48b", row="s48", at=132, frames=84)
def s48b(c, F):
    """The great gun, muzzle towards us. The flash is on frame 63 = row frame 194 = film frame 15848, the pause after "into the stockade"."""
    import build_cannon as G
    at = 63; haze(420., BLUE); exp = dusk(az=130, strength=1.0, sky=.13)
    h = lambda x, y: .22 * W.ns(x / 9, y / 9, 1) * min(1., max(0., (abs(x) - 3.5) / 5)) + .05 * W.ns(x / 1.7, y / 1.7, 3) - .03 + W.ss(-y, 14, 75) * (7.5 + 3.5 * W.ns(x / 26, y / 26, 9))
    W.sheet("field", [-90 + 3 * i for i in range(61)], [-110 + 3 * i for i in range(51)], h, lambda x, y: .75, W.mats()["terrain"], c)
    gun = G.build(c, "firing")
    for o in list(c.objects):
        if o.name.split(".")[0] in ("Rampart", "Revetment", "ScreenFrame", "SCREEN"): o.hide_render = True
    cam = cam_move([(1, (3.9, 14.6, 1.9), (.2, 2.5, 1.75)), (at, (3.5, 13.8, 1.85), (.2, 2.8, 1.8)), (F, (3.2, 13.2, 1.9), (.1, 3.6, 2.5))], 32)
    S.spawn(c, "gunner", "shoot", (-1.95, -2.98, h(-1.95, -2.98) + .72), 0, phase=(42 - at) % 90, variant=1, palette=2)
    for i, (x, y, hd) in enumerate(((-4.2, -3.6, 60), (-5.4, -5.0, 70), (4.2, -4.4, 110), (5.6, -3.2, 120), (3.4, -6.4, 95))): S.spawn(c, "gunner" if i < 3 else "azap", "idle", (x, y, h(x, y)), hd, i * 13, i % 2, palette=i)
    P = [post(c, x, y, h(x, y), 1.8) for x, y in ((-4.6, 1.2), (4.9, -1.4), (-7.5, -7), (8.5, -8))]; r = random.Random(3); flames(c, P + [(x, y, h(x, y) + 1.9) for x, y in [(r.uniform(-60, 60), r.uniform(-58, -18)) for _ in range(70)]], (3.5, 14, 2), .55)
    for i, p in enumerate(P[:3]): lamp(c, V(p) + V((0, .3, .5)), 300., 15., seed=i, shadow=i == 0)
    S.crowd(c, "azap", "idle", (-26, -40, 26, -15), 70, seed=4, heading=90, lod=1, ground=h)
    G.fire(c, gun, at, cam_fn(cam), F, ground=h, puff_count=32, tone=G.SMOKE_NIGHT | dict(lit=(.30, .34, .42), shade=(.06, .075, .11)), wind=(-.5, .4))
    for o in [o for o in c.objects if o.name.startswith("gunsmoke_") and int(o.name[9:12]) >= 36][::2]: bpy.data.objects.remove(o)      # every second dust card
    return exp


@shot("s48c", row="s48", at=216, frames=49)
def s48c(c, F):
    """They come in behind the smoke."""
    haze(420., BLUE); st = site(c); exp = dusk(strength=1.0, sky=.14, az=20); g = st.g; X = 59.; a, z = (56.6, -29.6, 4.4), (57.4, -28.4, 4.7); y0 = -45.
    S.ranks(c, "janissary", "run", (X, y0), 15, 4, seed=1, ground=g, variants=(2,), palettes=(0, 0, 3), dx=.98, dy=1.6, lod=1); S.ranks(c, "janissary", "run", (X, y0 - 7), 15, 6, seed=2, ground=g, variants=(0, 2), palettes=(0, 0, 3), dx=.98, dy=1.6, lod=1)
    S.crowd(c, "ottoman_standard", "run", (X - 5, y0 - 5.6, X + 5, y0 - 5), 3, seed=5, heading=90, ground=g)
    for i, (x, y) in enumerate(((X - 8.3, y0 - 2), (X + 8.3, y0 - 1), (X - 8.2, y0 - 10), (X + 8.4, y0 - 11))): bearer(c, F, x, y, g, act="run", v=i % 2, phase=i * 5, light=300., shadow=i == 0)
    lamp(c, (X - 3, -34.5, 5.0), 420., 16., seed=4); lamp(c, (X + 6, -34.5, 5.0), 420., 16., seed=6)
    smoke(c, [(X - 5, -37.2, 3.2, 9, -6., .92), (X, -37.6, 3.1, 10, 6.5, .92), (X + 8, -37.2, 3.2, 9, 7., .92), (X - 11, -37.6, 3.4, 9, -5., .9), (X - 10, -50, 5, 15, .4, .8), (X + 11, -51, 5.2, 15, .3, .82), (X - 2, -58, 8, 24, .2, .8)], z, F, color=(.40, .43, .50), glow=.40)
    cam_move([(1, a, (59.0, -44, 2.2)), (F, z, (59.2, -42, 2.4))], 32); return exp


# ------------------------------------------------------------------ s49: between the walls
def nearest(kind, v, a, fa, b):
    """Frame of clip b that looks most like frame fa of clip a."""
    P = lambda o: np.array([q for p in o.data.vertices for q in p.co]).reshape(-1, 3)
    x = P(S.bake(kind, v, a)[fa % S.FRAMES[a]]); return min(range(S.FRAMES[b]), key=lambda i: np.abs(P(S.bake(kind, v, b)[i]) - x).mean())


def then_go(c, kind, v, pal, p, heading, fg, g, act="march", phase=0):
    """Stands idle, then walks off at frame fg from the closest pose."""
    b = nearest(kind, v, "idle", fg - 2 + phase, act); p = (p[0], p[1], g(*p[:2]))
    only(S.spawn(c, kind, "idle", p, heading, phase, v, pal), last=fg - 1); only(S.spawn(c, kind, act, p, heading, b, v, pal, ground=g, start=fg), first=fg)


def court(c, st, z, k=1., seed=1, sh=(0,)):
    """Torches either side of the inner gate and on the towers."""
    g = st.g; P = [post(c, s * 3.35, -1.3, g(s * 3.35, -1.3), 2.6) for s in (-1, 1)] + [post(c, s * 4.35, -9.4, g(s * 4.35, -9.4), 2.1) for s in (-1, 1)]; flames(c, P, z, .6, "gatefl", seed)
    for i, p in enumerate(P): lamp(c, V(p) + V((-.3 * (1 if p[0] > 0 else -1), -.35, .4)), (300. if i < 2 else 230.) * k, 14., seed=i, shadow=i in sh)
    return P


CAPT, EMP = (-1.5, -7.6), (.15, -7.0)          # the wounded captain and the emperor: nobody is named on screen, armour assumed
@shot("s49a", row="s49", at=0, frames=178)
def s49a(c, F):
    haze(420., BLUE); st = site(c); exp = dusk(az=230, strength=.8, sky=.13); g = st.g; a, z = (1.7, -15.2, g(1.7, -15.2) + 1.75), (.5, -12.6, g(.5, -12.6) + 1.65); court(c, st, z)
    S.spawn(c, "genoese", "idle", (*CAPT, g(*CAPT)), 275, 10, 1); S.spawn(c, "byzantine", "idle", (*EMP, g(*EMP)), 268, 40, 1, palette=0)
    S.spawn(c, "byzantine_standard", "idle", (.9, -5.4, g(.9, -5.4)), 270, 0, 0); S.spawn(c, "byzantine_standard", "idle", (-2.5, -5.2, g(-2.5, -5.2)), 262, 30, 1)
    r = random.Random(4); men = [(-3.1, -6.6), (1.9, -6.7), (3.2, -7.2), (-4.1, -7.6), (-.8, -5.2), (2.5, -5.3), (-3.6, -5.3), (3.8, -5.6), (-1.7, -4.0), (.0, -3.9), (1.6, -3.9), (-3.1, -3.6), (3.1, -3.7), (-.8, -2.6), (.9, -2.5), (-2.3, -2.4), (2.4, -2.2), (4.2, -9.0), (-4.3, -9.3)]
    for i, (x, y) in enumerate(men): S.spawn(c, "genoese" if i % 2 else "byzantine", "idle", (x, y, g(x, y)), 270 - x * 5 + r.uniform(-10, 10), r.randrange(72), (0, 2)[i // 2 % 2], palette=i % 3)
    cam_move([(1, a, (-.9, -5.0, 5.2)), (F, z, (-.8, -5.0, 5.0))], 29); return exp


@shot("s49b", row="s49", at=178, frames=71)
def s49b(c, F):
    """Past the backs of the men to the shut gate."""
    haze(420., BLUE); st = site(c); exp = dusk(az=230, strength=.7, sky=.16); g = st.g; a, z = (-1.2, -11.0, 6.6), (-.5, -8.8, 6.7); court(c, st, z)
    r = random.Random(2)
    for i, (x, y, h) in enumerate(((-3.0, -6.6, 300), (2.7, -6.9, 245), (-2.2, -4.4, 275), (2.3, -4.0, 262), (-3.9, -5.0, 290), (3.9, -5.4, 250), (-1.5, -1.6, 268), (1.5, -1.5, 272), (-.5, -4.6, 266), (.8, -5.2, 274), (.0, -1.4, 270), (-3.2, -2.4, 285), (3.1, -2.3, 256), (-.7, -2.9, 262), (.9, -3.0, 275), (-1.6, -5.9, 270))): S.spawn(c, "genoese" if i % 2 else "byzantine", "idle", (x, y, g(x, y)), h, r.randrange(72), (0, 2)[i // 2 % 2], palette=i % 3)
    cam_move([(1, a, (.1, 1.6, 6.5)), (F, z, (0, 1.6, 6.8))], 26); return exp


@shot("s49c", row="s49", at=249, frames=113)
def s49c(c, F):
    """One armoured man goes down on frame 75; the men round him close in from frame 88."""
    haze(420., BLUE); st = site(c); exp = dusk(az=230, strength=.8, sky=.18); g = st.g; a, z = (1.5, -13.2, g(1.5, -13.2) + 1.6), (.7, -12.0, g(.7, -12.0) + 1.35); court(c, st, z); hit = 75; x, y = CAPT
    b = nearest("genoese", 1, "idle", hit - 2 + 10, "fall")
    only(S.spawn(c, "genoese", "idle", (x, y, g(x, y)), 275, 10, 1), last=hit - 1); o = S.spawn(c, "genoese", "fall", (x, y, g(x, y)), 275, 0, 1, start=hit - b); only(o, first=hit)
    then_go(c, "byzantine", 1, 0, EMP, 200, hit + 13, g, phase=40); then_go(c, "genoese", 0, 1, (-3.1, -6.5), 325, hit + 11, g, phase=8); then_go(c, "genoese", 2, 0, (-3.5, -9.0), 38, hit + 15, g, phase=60); then_go(c, "byzantine", 0, 2, (-1.9, -5.0), 279, hit + 17, g, phase=33)
    for i, (px, py, h) in enumerate(((1.7, -6.0, 215), (3.0, -6.8, 190), (2.4, -4.6, 225), (-3.7, -4.6, 300), (-.4, -4.4, 250), (.9, -3.4, 245), (-2.6, -3.2, 290), (3.6, -4.4, 215), (4.1, -8.8, 180), (-1.0, -2.2, 270), (1.9, -2.2, 250))): S.spawn(c, "byzantine" if i % 2 else "genoese", "idle", (px, py, g(px, py)), h, i * 17 % 72, (0, 2)[i // 2 % 2], palette=i % 3)
    S.spawn(c, "byzantine_standard", "idle", (.7, -5.2, g(.7, -5.2)), 262, 0, 0)
    cam_move([(1, a, (-1.0, -6.6, 4.3)), (F, z, (-1.3, -7.6, 3.6))], 32); return exp


# ------------------------------------------------------------------ s51: the gate
def doors(F, f0, f1, k=1.):
    """Open the two leaves (0 shut .. 1) between f0 and f1."""
    for n_, s in (("L", -1), ("R", 1)):
        o = next(o for o in bpy.data.objects if o.name.startswith("inner_gate_door_" + n_))
        for f in range(max(1, f0 - 1), min(F, f1) + 1):
            u = min(1., max(0., (f - f0) / (f1 - f0))); o.rotation_euler.z = -s * math.radians(87) * k * u * u * (3 - 2 * u); o.keyframe_insert("rotation_euler", index=2, frame=f)
        linear(o)


def city_light(c, k=1.):
    """Dawn over the city behind the gate: a pale wall of light and the beam it throws through the doors."""
    spot(c, (0, 21, 9.5), (0, -7, 3.0), 26000. * k, 34, .3, (1., .80, .58), .5)
    lamp(c, (0, 13, 8.5), 1500., 26., color=(1., .80, .58), flicker=False)
    m = bpy.data.materials.new("dawn_card"); m.use_nodes = True; m.node_tree.nodes.clear(); n = kit._N(m); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=(1., .66, .38, 1), Strength=.85).outputs[0])
    q = kit.Mesh(); q.face([(-30, 24, 0), (30, 24, 0), (30, 24, 45), (-30, 24, 45)], 0); o = q.obj("dawn_card", [m], c); o.visible_shadow = False


@shot("s51a", row="s51", at=0, frames=117)
def s51a(c, F):
    """The wounded man is helped to the gate."""
    haze(420., (.18, .24, .36)); st = site(c); exp = dusk(az=230, strength=1.0, sky=.24); g = st.g; a, z = (3.6, -13.6, 5.3), (3.1, -11.6, 5.4); court(c, st, z, .8); d0 = V((-1.0, -7.4, 0)); hd = 84
    u = V((math.cos(math.radians(hd)), math.sin(math.radians(hd)), 0)); l = V((-u.y, u.x, 0))
    for k, v, off, mir in (("wounded", 1, 0, False), ("aid", 0, .56, False), ("aid", 2, -.56, True)): S.spawn(c, "genoese", k, (*(d0 + l * off)[:2], 0), hd, 0, v, palette=v, ground=g, mirror=mir)
    for i, (px, py, h) in enumerate(((-4.6, -6.2, 330), (-4.9, -4.4, 320), (-3.9, -2.9, 310), (4.4, -5.8, 205), (4.0, -3.6, 220), (5.0, -7.6, 190), (-5.2, -8.6, 10), (-6.4, -7.0, 345))): S.spawn(c, "byzantine" if i % 2 else "genoese", "idle", (px, py, g(px, py)), h, i * 17 % 72, (0, 2)[i // 2 % 2], palette=i % 3)
    cam_move([(1, a, (-.9, -5.4, 4.7)), (F, z, (-.7, -3.0, 5.4))], 28); return exp


@shot("s51b", row="s51", at=117, frames=72)
def s51b(c, F):
    """The gate opens: first light between the leaves on frame 20."""
    haze(420., (.18, .24, .36)); st = site(c); exp = dusk(az=230, strength=1.0, sky=.24); g = st.g; a, z = (-1.6, -11.6, 4.7), (-1.1, -9.6, 5.1); court(c, st, z, .7, sh=()); doors(F, 18, 66, .8); city_light(c)
    for k, v, off, mir in (("wounded", 1, 0, False), ("aid", 0, .56, False), ("aid", 2, -.56, True)): S.spawn(c, "genoese", k, (-.1 - off, -3.6, 0), 90, 0, v, palette=v, ground=g, mirror=mir)
    for i, (px, py, h) in enumerate(((-4.3, -6.2, 40), (-3.4, -3.4, 60), (3.6, -5.6, 130), (3.3, -3.0, 120), (4.6, -7.2, 125))): S.spawn(c, "byzantine" if i % 2 else "genoese", "idle", (px, py, g(px, py)), h, i * 17 % 72, (0, 2)[i // 2 % 2], palette=i % 3)
    cam_move([(1, a, (0, 1.6, 6.3)), (F, z, (0, 1.6, 6.5))], 27); return exp


@shot("s51c", row="s51", at=189, frames=111)
def s51c(c, F):
    """From above the outer gate: his men leave the wall and crowd to the light."""
    haze(420., (.20, .26, .38)); st = site(c, gate=.95); exp = dusk(az=230, strength=1.3, sky=.32); g = st.g; a, z = (1.6, -20.4, 14.6), (.6, -17.6, 13.2); court(c, st, z, .6, sh=()); city_light(c, 1.1)
    for i, (path, n, w) in enumerate((([(34, -11.5), (19, -11.4), (8, -10.4), (2.2, -7), (.8, -1.5), (.7, 5)], 60, 2.8), ([(-34, -11.5), (-19, -11.4), (-8, -10.4), (-2.2, -7), (-.8, -1.5), (-.7, 5)], 56, 2.8))):
        for k, kind in enumerate(("genoese", "byzantine")): S.crowd(c, kind, "run", path, n // 2, seed=i * 2 + k + 20, ground=g, width=w, lod=1, spacing=3.6, start=-34)
    cam_move([(1, a, (0, -3.2, 5.0)), (F, z, (0, -1.6, 5.2))], 26); return exp


# ------------------------------------------------------------------ s53: the line goes thin
def open_stockade(c, x0, x1, g):
    """Take the palisade down between x0 and x1 and tread its bank flat."""
    import bmesh
    for n_ in ("stockade_timber", "stockade_hides", "stockade_bank"):
        ob = bpy.data.objects[n_]; b = bmesh.new(); b.from_mesh(ob.data); W2 = ob.matrix_world
        if n_ == "stockade_bank":
            for v in b.verts:
                k = W.ss(v.co.x, x0 - 1.5, x0 + .5) * (1 - W.ss(v.co.x, x1 - .5, x1 + 1.5)); v.co.z += (g(v.co.x, v.co.y) - .25 - v.co.z) * k
        else: bmesh.ops.delete(b, geom=[v for v in b.verts if x0 + .4 * math.sin(v.co.z * 9) < v.co.x < x1 + .4 * math.sin(v.co.z * 7)], context="VERTS")
        b.to_mesh(ob.data); b.free()
    r = random.Random(3)
    for o in list(c.objects):
        if o.name.startswith("barrel") and x0 < o.location.x < x1 and o.location.y > -18.6:
            if r.random() < .5: o.hide_render = True
            else: o.location.y -= r.uniform(1.5, 5); o.location.z = g(o.location.x, o.location.y) + .33; o.rotation_euler = (1.5, 0, r.uniform(0, 6))


@shot("s53a", row="s53", at=0, frames=189)
def s53a(c, F):
    """Rising: a few men on a long wall, the rest leaving, the enemy waiting outside."""
    haze(700., (.30, .35, .43)); st = site(c); exp = dusk(az=60, elev=24, strength=1.5, sky=.95, exposure=.80); g = st.g; a, z = (46.0, -8.6, 8.9), (39.0, -5.5, 18.5)
    S._emit(c, "byzantine", "attack", [dict(pos=(x, -16.15, st.step(x, -16.15)), heading=270) for x in (47.5, 53.0, 60.5, 66.8, 72.5)], 6, 1, 0, name="last_men"); S.spawn(c, "byzantine_standard", "idle", (56.5, -15.6, st.step(56.5, -15.6)), 270, 0, 0)
    S.crowd(c, "genoese", "run", [(76, -13.4), (60, -13.2), (46, -12.6), (30, -11.5), (14, -11.0), (0, -10.6)], 15, seed=3, ground=g, width=2.2, spacing=4.6, lod=0); S.crowd(c, "byzantine", "run", [(70, -14.2), (56, -13.8), (40, -12.4), (20, -11.2), (0, -11)], 9, seed=4, ground=g, width=1.6, spacing=5.5, lod=0)
    S.crowd(c, "azap", "attack", (47, -21.4, 74, -19.4), 20, seed=2, heading=90, lod=1, ground=g); S.crowd(c, "janissary", "run", (45, -66, 77, -42), 110, seed=8, heading=90, lod=1, ground=g)
    for k in range(4): S.ranks(c, "janissary", "idle", (38 + 14.5 * k, -70.), 13, 7, seed=k, ground=g, variants=(2,), palettes=((0, 0, 3), (1, 1, 0))[k % 2], dx=.95, dy=1.5, lod=1)
    r = random.Random(2); T = [(r.uniform(-40, 170), r.uniform(-130, -58)) for _ in range(120)]; flames(c, [(x, y, g(x, y) + 1.9) for x, y in T], z, .55)
    smoke(c, [(80, -30, 5, 16, .5, .45), (30, -40, 5, 18, .5, .4), (62, -48, 4, 18, .4, .35)], z, F, color=(.40, .43, .50), glow=.45)
    cam_move([(1, a, (58, -17.5, 6.4)), (F, z, (60, -24, 2.5))], 28); return exp


@shot("s53b", row="s53", at=189, frames=105)
def s53b(c, F):
    """Everyone in: the mass goes through the broken stockade."""
    haze(700., (.36, .40, .46)); st = site(c); exp = dusk("day", az=75, elev=16, strength=1.3, sky=.95, exposure=.75, color=(1., .80, .66)); g = st.g; a, z = (45.0, -47., 15.5), (43.0, -36., 23.5); open_stockade(c, 51, 70, g)
    P = [[(x0, -66), (x1, -40), (x2, -22), (x2 + d * .5, -15), (x2 + d * 6, -9.5), (x2 + d * 40, -8.0)] for x0, x1, x2, d in ((56, 57, 56.5, -1), (61, 60.5, 60.5, 1), (66, 65, 64.5, 1))]
    for i, p in enumerate(P):
        S.crowd(c, "azap", "run", p, 66, seed=30 + i, ground=g, width=4.2, spacing=1.8, lod=1, start=-225); S.crowd(c, "janissary", "run", p, 112, seed=40 + i, ground=g, width=4.2, spacing=1.7, lod=1, start=-120)
    S.ranks(c, "janissary", "march", (60, -68), 30, 6, seed=9, ground=g, variants=(2,), palettes=(0, 0, 3), lod=1, dx=.95, dy=1.5); S.crowd(c, "ottoman_standard", "run", P[1], 5, seed=5, ground=g, width=3, spacing=9)
    S.crowd(c, "azap", "run", (44, -44, 51, -26), 24, seed=12, heading=52, lod=1, ground=g)
    smoke(c, [(84, -26, 5, 13, .5, .35), (38, -10, 7, 11, .5, .35), (70, -3, 10, 13, .4, .3)], z, F, color=(.55, .55, .58), glow=.50)
    cam_move([(1, a, (59.5, -23, 3.5)), (F, z, (60.0, -13.5, 3.5))], 28); return exp


# ------------------------------------------------------------------ s54: after it
def strew(c, g, pts, seed=1, turks=.3, arrows=True):
    """Dropped shields, helmets and weapons. pts: list of (x, y)."""
    r = random.Random(seed)
    for i, (x, y) in enumerate(pts):
        t = r.random() < turks; z = g(x, y); yaw = r.uniform(0, 360); k = r.random(); sl = [math.degrees(math.atan(g(x + dx, y + dy) - z)) for dx, dy in ((1., 0), (0, 1.))]; tilt = max(-14, min(14, sl[0]))
        if k < .42: S.gear(c, "kalkan%d" % r.choice((3, 6)) if t else "scutum%d" % r.choice((4, 4, 5)), (x, y, z + .10 + .05 * r.random()), (r.uniform(-14, 14), -90 + r.uniform(-16, 16), yaw), scale=1.)
        elif k < .66: S.gear(c, r.choice(("bork", "chichak")) if t else r.choice(("kettle", "kettle", "conical", "sallet")), (x, y, z + .11), (r.choice((-1, 1)) * r.uniform(70, 110), r.uniform(-20, 20), yaw))
        elif k < .84: S.gear(c, "spear", (x, y, z + .07), (90 + r.uniform(-3, 3), 0, yaw))
        elif k < .93: S.gear(c, "sabre" if t else "sword", (x, y, z + .06), (90, 0, yaw))
        elif arrows:
            for j in range(3): S.gear(c, "arrow", (x + r.gauss(0, .25), y + r.gauss(0, .25), z + .60), (180 + r.uniform(-25, 25), r.uniform(-25, 25), yaw))


def sunrise(az, elev=10, **k): return look("low_sun", az=az, elev=elev, strength=k.pop("strength", 4.6), color=k.pop("color", (1., .66, .38)), sky=k.pop("sky", .50), exposure=k.pop("exposure", .25), **k)


@shot("s54a", row="s54", at=0, frames=186)
def s54a(c, F):
    haze(260., (.86, .66, .50)); st = site(c); exp = sunrise(352, 11); g = st.g; r = random.Random(6); a, z = (31.0, -12.4, g(31, -12.4) + 1.55), (35.2, -12.1, g(35.2, -12.1) + 1.25)
    strew(c, g, [(33.4 + 24 * r.random() ** 1.3, r.uniform(-15.4, -7.0)) for _ in range(74)], 3)
    S.gear(c, "banner", (39.6, -12.9, g(39.6, -12.9) + .03), (0, 0, 24)); S.gear(c, "scutum4", (36.8, -11.2, g(36.8, -11.2) + .30), (12, -52, 205)); S.gear(c, "kettle", (37.6, -12.3, g(37.6, -12.3) + .11), (78, 10, 60)); S.gear(c, "spear", (38.4, -10.6, g(38.4, -10.6) - .3), (12, 9, 0))
    for i, (x, y, h) in enumerate(((60, -9.2, 200), (63.5, -12.6, 80), (66, -10.0, 310), (69.5, -13.0, 20))): S.spawn(c, "byzantine" if i % 2 else "azap", "fall", (x, y, g(x, y)), h, 0, i % 2, start=-60, lod=1)
    smoke(c, [(62, -11, 6, 11, .35, .42), (74, -15, 7, 14, .3, .5), (50, -4, 7, 9, .3, .28)], z, F, color=(.80, .58, .40), glow=.62)
    cam_move([(1, a, (43, -11.4, 4.9)), (F, z, (46, -11.3, 5.0))], 30); return exp


@shot("s54b", row="s54", at=186, frames=153)
def s54b(c, F):
    """The inner gate stands open and the low sun comes through it, over what was dropped in the road."""
    haze(260., (.95, .70, .48)); st = site(c, gate=.95); exp = sunrise(86, 11, strength=4., sky=.62, exposure=.50); g = st.g; r = random.Random(9); a, z = (-1.5, -14.6, g(-1.5, -14.6) + 1.35), (-.9, -11.6, g(-.9, -11.6) + 1.20)
    spot(c, (.3, 14, 12), (0, -6.5, g(0, -6.5)), 140000., 50, .5, (1., .66, .36), .12); spot(c, (-7, -20, 13), (0, -8.5, 4.4), 7000., 50, .6, (1., .78, .58), .25, shadow=False)
    strew(c, g, [(r.gauss(0, 1.5), -12.2 + 12.5 * r.random()) for _ in range(44)] + [(r.uniform(-4.4, 4.4), r.uniform(-10, -3)) for _ in range(16)] + [(r.gauss(.1, 1.2), r.uniform(-10.4, -6.0)) for _ in range(22)], 5, turks=.15, arrows=False)
    S.gear(c, "scutum4", (.6, -9.4, g(.6, -9.4) + .16), (6, -78, 250)); S.gear(c, "sallet", (-.7, -9.0, g(-.7, -9.0) + .11), (84, 0, 130)); S.gear(c, "banner", (1.0, -7.2, g(1.0, -7.2) + .03), (0, 0, 30))
    for x, y, yaw in ((-1.1, -7.9, 205), (1.7, -8.4, 150)): S.gear(c, "scutum4", (x, y, g(x, y) + .30), (12, -52, yaw))
    for x, y, tx, ty in ((-1.7, -7.2, 12, 9), (1.35, -5.4, -9, 7), (.2, -3.6, 6, -12)): S.gear(c, "spear", (x, y, g(x, y) - .3), (tx, ty, 0))
    cam_move([(1, a, (.1, 0, 5.4)), (F, z, (.1, 1.6, 5.7))], 27); return exp


@shot("s54c", row="s54", at=339, frames=142)
def s54c(c, F):
    """Two soldiers walk on, past everything that lies there."""
    haze(260., (.86, .66, .50)); st = site(c); exp = sunrise(20, 12, sky=.80, exposure=.45); g = st.g; r = random.Random(12); a, z = (47.0, -14.6, g(47, -14.6) + 1.25), (45.0, -14.0, g(45, -14.0) + 1.10)
    strew(c, g, [(43.4 - 24 * r.random() ** 1.3, r.uniform(-15.2, -6.4)) for _ in range(66)], 8, arrows=False)
    S.gear(c, "banner", (41.4, -12.4, g(41.4, -12.4) + .03), (0, 0, 200)); S.gear(c, "sword", (42.9, -13.0, g(42.9, -13.0) + .05), (90, 0, 65)); S.gear(c, "scutum5", (42.0, -14.2, g(42.0, -14.2) + .13), (4, -84, 20))
    for y, v, p, k in ((-10.8, 0, 0, "janissary"), (-12.0, 2, 14, "azap")): S.spawn(c, k, "march", (38.4 + (y + 11) * .5, y, 0), 184, p, v, palette=0, ground=g)
    smoke(c, [(14, -11, 6, 11, .3, .45), (4, -14, 7, 14, .3, .5)], z, F, color=(.80, .58, .40), glow=.62)
    cam_move([(1, a, (34, -10.6, 5.2)), (F, z, (31, -10.6, 5.3))], 30); return exp


# ------------------------------------------------------------------ s57: the sultan rides in
def skyline(c, x, y, z):
    """Domes in the haze: only the idea of the city, no particular building."""
    M = kit.Mesh()
    for dx, dy, w, h, R in ((0, 0, 19, 22, 14.5), (-31, 14, 8, 15, 6.5), (34, 24, 7, 17, 5.5), (62, 40, 10, 13, 8), (-66, 30, 9, 12, 7)):
        M.box(x + dx - w, x + dx + w, y + dy - w * .8, y + dy + w * .8, z - 12, z + h * .72); M.lathe([(R * 1.04, h * .70), (R * 1.04, h)] + [(R * math.cos(a), h + R * .78 * math.sin(a)) for a in [i * math.pi / 16 for i in range(8)]] + [(.35, h + R * .80), (.3, h + R * .98), (0, h + R)], 28, "Z", (x + dx, y + dy, z), 0)
    M.obj("skyline", [kit.mat_plain("skyline", (.30, .24, .20), 1., .1, .1)], c, smooth_angle=30)


@shot("s57a", row="s57", at=0, frames=178)
def s57a(c, F):
    import build_rider as H
    haze(210., (1.05, .80, .56)); st = site(c); exp = look("dawn", az=66, elev=13, strength=6., sky=.95, exposure=.30); g = st.g; open_stockade(c, 51, 70, g); X = 60.; a, z = (59.0, -37.5, g(59.0, -37.5) + 3.0), (59.5, -30.6, g(59.5, -30.6) + 2.7)
    H.spawn(c, "ride_walk", (X, -26.4, 0), 90, ground=g)
    for s in (-1, 1): S.ranks(c, "janissary", "march", (X + s * 3.4, -19.0), 2, 7, seed=3 + s, ground=g, variants=(2,), palettes=(0, 0, 3), dx=.95, dy=1.7)
    S.ranks(c, "janissary", "march", (X, -14.6), 4, 3, seed=8, ground=g, variants=(2,), palettes=(0, 0, 3), dx=1.05, dy=1.6); S.crowd(c, "ottoman_standard", "march", (X - 2.2, -22.4, X + 2.2, -21.6), 2, seed=6, heading=90, ground=g)
    for i, (x, y, h) in enumerate(((52.4, -24.5, 10), (51.6, -27.8, 25), (68.6, -25.2, 172), (69.6, -28.4, 160), (53.0, -31.0, 40))): S.spawn(c, "azap", "idle", (x, y, g(x, y)), h, i * 15, i % 3, palette=i)
    skyline(c, 62, 170, 24); smoke(c, [(48, -8, 8, 14, .3, .35), (74, -6, 9, 15, .3, .4), (60, 8, 9, 18, .2, .45)], z, F, color=(1., .74, .50), glow=.62)
    cam_move([(1, a, (59.4, -24, 4.0)), (F, z, (59.5, -17, 6.0))], 29); return exp


if __name__ == "__main__": main()
