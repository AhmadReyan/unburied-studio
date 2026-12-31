"""LF04 camp rows: s34 s35 s36 s39 s40 s43 s45 s46 s47 s48 s68. Owner: the camp agent. Use: see shotlib.py. Notes: review/notes_camp.md."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import random
import numpy as np
import build_camp as K
import build_cast as C
import build_cavalry as H
R_ = math.radians


# ------------------------------------------------------------------ helpers
def cheap(scale=.5):
    bpy.context.scene.eevee.shadow_resolution_scale = scale


def ride(o, F, fn, f0=1):
    for f in range(f0, F + 1): o.location = fn(f); o.keyframe_insert("location", frame=f)
    linear(o); return o


def lamp(c, loc, power, reach=12., color=(1., .50, .20), size=.25, shadow=False, keys=None, seed=0):
    """A real lamp. keys [(frame, factor)]; otherwise it flickers."""
    l = bpy.data.lights.new("lamp", "POINT"); l.color = color; l.energy = power; l.shadow_soft_size = size; l.use_shadow = shadow; l.use_custom_distance = True; l.cutoff_distance = reach; o = bpy.data.objects.new("lamp", l); c.objects.link(o); o.location = loc
    if keys:
        for f, k in keys: l.energy = power * k; l.keyframe_insert("energy", frame=f)
    else: l.driver_add("energy").driver.expression = f"{power}*(.88+.07*sin(frame*.61+{seed * 1.7:.2f})+.05*sin(frame*1.37+{seed * 2.9:.2f}))"
    return o


def spot(c, loc, target, power, angle=60, blend=.6, color=(1., .72, .52), size=.4, shadow=True):
    l = bpy.data.lights.new("spot", "SPOT"); l.color = color; l.energy = power; l.spot_size = R_(angle); l.spot_blend = blend; l.shadow_soft_size = size; l.use_shadow = shadow; o = bpy.data.objects.new("spot", l); c.objects.link(o); o.location = loc
    o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return o


def pool(c, size=5., strength=.30):
    """A pool of torchlight on the ground, one quad; parent or key it."""
    m = bpy.data.materials.get("pool")
    if not m:
        m = bpy.data.materials.new("pool"); m.use_nodes = True; m["nopatch"] = 1; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m); d = n("ShaderNodeVectorMath", props={"operation": "DISTANCE"}, i0=n("ShaderNodeTexCoord").outputs["UV"], i1=(.5, .5, 0)).outputs["Value"]
        e = n("ShaderNodeEmission", Color=(1., .40, .11, 1), Strength=n.math("MULTIPLY", n.math("POWER", n.ramp(d, .5, .02), 2.6), strength)); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=e.outputs[0], i1=n("ShaderNodeBsdfTransparent").outputs[0]).outputs[0])
    o = K._ob("pool", K._mesh("pool", [(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [(0, 1, 2, 3)], [m], [0, 0, 1, 0, 1, 1, 0, 1]), c); o.scale = (size * 2,) * 3; o.visible_shadow = False; return o


def runner(c, F, x, y, heading, phase=0, v=0, start=1, lod=1):
    """A man running with a torch and his own pool of light."""
    S.spawn(c, "torchbearer", "run", (x, y, 0), heading=heading, phase=phase, variant=v % 2, lod=lod, start=start); p = pool(c); h = R_(heading); sp = S.SPEED["run"] / 30; ride(p, F, lambda f: (x + math.cos(h) * (.5 + sp * max(0, f - start)), y + math.sin(h) * (.5 + sp * max(0, f - start)), .06))


def gait(k): return "walk" if k in ("envoy", "spy", "prisoner", "villager") else "march"


def fade_out(ob, a, b):
    """This one figure dissolves between frames a and b (others carry no attribute and stay)."""
    ob.data.attributes.new("gone", "FLOAT", "POINT").data.foreach_set("value", [1.] * len(ob.data.vertices))
    for m in S.materials():
        n = kit._N(m); out = next(x for x in m.node_tree.nodes if x.type == "OUTPUT_MATERIAL"); s = out.inputs[0].links[0].from_socket; g = n("ShaderNodeAttribute", props=dict(attribute_name="gone", attribute_type="INSTANCER")).outputs["Fac"]
        u = n.math("MULTIPLY", g, n.math("DIVIDE", n.math("SUBTRACT", K.drv(n, "frame*1.0"), float(a)), float(b - a), clamp=True)); m.node_tree.links.new(n("ShaderNodeMixShader", i0=u, i1=s, i2=n("ShaderNodeBsdfTransparent").outputs[0]).outputs[0], out.inputs[0])


def _plain_banner(F, o, d, ph, air, col=(.23, .016, .014)):
    """build_cavalry's banner without its line of imitation writing: plain red, gold edge."""
    nu, nv = (16, 7) if F.q > .4 else (8, 4); u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); fly = S.unit(S.V(-1, .12, 0) * (.35 + .65 * air) + S.V(0, 0, -1) * (1 - air) * .75); side = S.V(0, 1, 0); p2 = 2 * math.pi
    wave = (np.sin(p2 * 1.2 * u - 2 * p2 * ph + v) * .13 + .04 * np.sin(p2 * 2.6 * u - 3 * p2 * ph)) * u ** .7 * (.45 + .55 * air); P = o + v[..., None] * d * .95 + (u * 1.45 * (1 - .28 * v * (u > .5)))[..., None] * fly + wave[..., None] * side - (.12 * u ** 1.6)[..., None] * S.V(0, 0, 1)
    F.grid(P, col=col, closed=False, shade=1 + .30 * np.cos(p2 * 1.2 * u - 2 * p2 * ph + v))
    for r_ in (0, -1): F.tube(P[r_], .012, 4, col=(.40, .24, .05))
H._banner = _plain_banner          # only inside this file's renders


def walk_clip(name, fn, n, v, kinds):
    """A travelling pose of our own: n frames per cycle, v metres a second."""
    C.POSES[name] = fn; C.WALKS[name] = (n, v); S.FRAMES[name] = n; S.SPEED[name] = v; S.ACTIONS = tuple(S.ACTIONS) + (name,)
    for k in kinds:
        if k in S.ONLY: S.ONLY[k] = tuple(S.ONLY[k]) + (name,)          # kinds not listed there may use every action


def _bound_back(P, c):
    g = C._gait(P, c, "bound_back"); P["prot"] = P["prot"] * .5 + S.V(0, 3, 0); P["cro"] = P["cro"] * .3 + S.V(0, 8, 0); P["hro"] = S.V(-2 * g, 14, 0)
    P.update(bound=1., hL=S.V(-.215, .045, .95), hR=S.V(-.215, -.045, .93), eL=S.V(-.75, .7, 0), eR=S.V(-.75, -.7, 0), mL=.8, mR=.8, dL=S.V(-.1, -.6, -.8), dR=S.V(-.1, .6, -.8), nL=S.V(-1, 0, .1), nR=S.V(-1, 0, .1), gL=C.GRIPS["relax"] * 1.5, gR=C.GRIPS["relax"] * 1.5)
def _escort(P, c): g = C._gait(P, c, "escort"); P["cro"] = P["cro"] * .5; P["hro"] = S.V(-3 * g, 3, 0)
walk_clip("bound_back", _bound_back, 40, .80, ("prisoner",)); walk_clip("escort", _escort, 40, .80, ("janissary",))


def soft_shade(k):
    """Horses' contact-shadow cards get no mist, so weaken them by k (0..1) where they stand in it."""
    m = bpy.data.materials.get("cav_shade")
    if m: n = kit._N(m); out = next(x for x in m.node_tree.nodes if x.type == "OUTPUT_MATERIAL"); s = out.inputs[0].links[0].from_socket; m.node_tree.links.new(n("ShaderNodeMixShader", i0=k, i1=s, i2=n("ShaderNodeBsdfTransparent").outputs[0]).outputs[0], out.inputs[0])


def group(c, items):
    """items: (kind, clip, x, y, heading[, variant[, lod]])."""
    for i, (k, a, x, y, h, *q) in enumerate(items): C.spawn(c, k, a, (x, y, K.ground(x, y)), h, (i * 37) % 60, q[0] if q else 0, lod=q[1] if len(q) > 1 else 0)


# ------------------------------------------------------------------ s34: the market, and a spy who may never have been there
def bazaar(c, cam, F):
    exp = K.light("evening", az=183, elev=9, strength=5.2, dist=520., haze=(.62, .39, .23)); cheap()
    K.camp(c, cam, F, forest_=False, animals_=False, lod=(35, 90), cut=lambda x, y: x > -60 or abs(y) > 260); lane = lambda x: 1.7 * math.sin(x / 13.) + .9 * math.sin(x / 5.1 + 1); return exp + .3, lane


def shoppers(c, lane, x0, x1, n, seed, keep=lambda x, y: True, lod=0):
    rnd = random.Random(seed); done = []
    while len(done) < n:
        x, s = rnd.uniform(x0, x1), rnd.choice((-1, 1)); y = lane(x) + s * rnd.uniform(3.0, 4.2)
        if any(math.hypot(x - a, y - b) < 1.3 for a, b in done) or not keep(x, y): done.append((1e6, 0)) if rnd.random() < .02 else None; continue
        done.append((x, y)); k = rnd.choice(("azap", "gunner", "envoy", "azap", "janissary")); C.spawn(c, k, rnd.choice(("talk", "listen", "wait", "stand")), (x, y, 0), 90 * s + rnd.uniform(-50, 50), rnd.randrange(60), 1 if k == "gunner" else rnd.randrange(2) if k == "envoy" else 0, None if k == "envoy" else rnd.randrange(4), lod=lod)
        if rnd.random() < .6: C.spawn(c, "gunner", rnd.choice(("talk", "listen")), (x + rnd.uniform(.7, 1.), y + s * 2.4, 0), -90 * s + rnd.uniform(-30, 30), rnd.randrange(60), rnd.randrange(2), rnd.randrange(3), lod=lod)      # the seller behind his table


@shot("s34a", row="s34", at=0, frames=193)
def s34a(c, F):
    a, z = (-150.5, 1.2, 4.6), (-154.5, 1.0, 3.6); exp, ln = bazaar(c, [a, (-185, 0)], F); shoppers(c, ln, -232, -166, 30, 3, lod=1)
    for i, (x, dy, h, k) in enumerate(((-172, .6, 178, "azap"), (-186, -1.0, 4, "envoy"), (-199, 1.2, 176, "gunner"), (-207, -.4, 3, "azap"))): C.spawn(c, k, gait(k), (x, ln(x) + dy, 0), h, i * 11, 0, i, lod=0)
    C.spawn(c, "spy", "walk", (-182.5, ln(-182.5) - 1.6, 0), 2, 4)
    cam_move([(1, a, (-200, -1.5, 1.6)), (F, z, (-200, -1.2, 2.2))], 40); return exp


@shot("s34b", row="s34", at=193, frames=112)
def s34b(c, F):
    a = (-196.8, 4.2, 1.62); exp, ln = bazaar(c, [a, (-200, -2)], F); y = ln(-200) - 3.3
    group(c, [("envoy", "talk", -200.6, y, -8, 1), ("azap", "listen", -199.4, y - .1, 176, 0), ("gunner", "look_past", -201.6, y - .7, 40, 1), ("azap", "talk", -207, y - .4, 20, 0), ("janissary", "listen", -205.9, y, 200, 0)]); shoppers(c, ln, -232, -212, 9, 5, lod=1)
    C.spawn(c, "spy", "walk", (-204.4, ln(-204) - .7, 0), 2, 9)
    cam_move([(1, a, (-200.9, y, 1.30)), (F, (-197.3, 3.6, 1.62), (-200.3, y, 1.32))], 48); return exp


@shot("s34c", row="s34", at=305, frames=211)
def s34c(c, F):
    x0 = -176.; exp, ln = bazaar(c, [(x0 + 5, 0), (-190, 0)], F); shoppers(c, ln, -232, -184, 24, 8, lod=1)
    o = C.spawn(c, "spy", "walk", (x0, ln(x0) + .2, 0), 180, 0); fade_out(o, 119, 158)          # "No, says Laonikos" = frame 119
    for i, (x, dy, h, k) in enumerate(((-207, -1.5, 3, "azap"), (-213, .9, 178, "envoy"))): C.spawn(c, k, gait(k), (x, ln(x) + dy, 0), h, i * 13, 0, i, lod=0)
    cam_move([(1, (x0 + 4.4, ln(x0) + 1.0, 1.75), (x0 - 4, ln(x0) + .1, 1.35)), (F, (x0 - 1.6, ln(x0) + 1.2, 1.9), (x0 - 14, ln(x0) - .4, 1.5))], 38); return exp


# ------------------------------------------------------------------ s35: he studied the tents
@shot("s35a", row="s35", at=0, frames=126)
def s35a(c, F):
    exp = K.light("day", az=215, elev=34, strength=4.2, haze=(.68, .62, .50), dist=1700., sky=[(0., (.74, .68, .56)), (.12, (.50, .56, .60)), (.6, (.16, .27, .45))]); cheap(); x = 46.; y = K.edge(x) + 9.; g = K.ground(x, y); d = R_(91.5); e = V((x, y, g + 1.62)) - V((math.cos(d), math.sin(d), 0)) * 4.3 - V((math.sin(d), -math.cos(d), 0)) * .50
    K.camp(c, [(x - 60, y + 70), tuple(e)], F, lod=(60, 170), animals_=False, market_=False, cut=lambda x_, y_: x_ > 120)
    spot(c, V(e) + V((math.cos(d), math.sin(d), 0)) * -.41 + V((-math.sin(d), math.cos(d), 0)) * 2.25 + V((0, 0, 1.6)), (x, y, g + 1.6), 460, 40, color=(1., .90, .76), size=.7, shadow=False)
    h = C.hero(c, "vlad", (x, y, g), 172, [(1, "stand")], head=[(1, 14, 2), (60, 10, 1), (F, 5, 1)], eyes=[(1, 0, 1), (40, -5, 1), (84, -8, 1)], brow=[(1, -.2), (F, -.45)], outfit="cloak_cap", seed=4)
    t = V((math.cos(d), math.sin(d), 0)); cam_move([(1, e, e + t * 20 + V((0, 0, -.21))), (F, e + t * .40 + V((math.sin(d), -math.cos(d), 0)) * .12, e + t * 20 + V((-.15, 0, -.25)))], 100); return exp


S35B = [(1, (-3, -42, 530)), (242, (-3, -42, 512))]
def ring_lights(red, ring, mins):
    def fn(t):
        g = t["group"]
        if g == "red": t["lit"] = max(t["lit"], 1.) * 1.15; return red + 10 * t["seed"], 9999
        if g == "ring": t["lit"] = .8; return ring + 26 * ((math.degrees(math.atan2(t["y"], t["x"])) + 90) % 360) / 360, 9999
        if g.startswith("minister"): t["lit"] = 1.25; return mins + 5 * "ABCD".index(g[-1]), 9999
        t["lit"] = 0.; return 9999, 9999
    return fn


@shot("s35b", row="s35", at=126, frames=242)
def s35b(c, F):
    """The camp from straight above, a model in blue dusk; red tents, ring and ministers light up on their words (row frames 159, 244, 299)."""
    exp = K.light("night", az=130, elev=40, strength=1.15, haze=(.03, .04, .06), dist=9000., color=(.50, .66, 1.)); cheap()
    K.camp(c, [(0, -42, 520)], F, lights=ring_lights(22, 112, 166), lod=(0, 170), fires_=False, forest_=False, market_=False, cut=lambda x, y: abs(x) > 290 or abs(y + 42) > 180)
    for m in bpy.data.materials:                                     # from above the peaks must be red too
        if m.name.startswith("cloth") and m.use_nodes:
            for q in m.node_tree.nodes:
                if q.type == "MAP_RANGE" and abs(q.inputs[2].default_value - 6.6) < .01: q.inputs[4].default_value = 1.1
    o = kit.camera(S35B[0][1], (S35B[0][1][0], S35B[0][1][1], 0), 50); o.rotation_euler = (0, 0, 0)
    for f in range(1, F + 1): u = ease((f - 1) / (F - 1)); o.location = V(S35B[0][1]).lerp(V(S35B[1][1]), u); o.keyframe_insert("location", frame=f)
    return exp + .1


# ------------------------------------------------------------------ s36: lamps out, no moon
def bedtime(first, last, keep=.05, axis=(0, 1), span=(-340, 1000), row=17.):
    """Lamps go out row by row, the far rows first; a few go on burning. Red tents stay lit."""
    def fn(t):
        if t["group"] == "red": return -999, 9999
        if t["seed"] < keep: return -999, 9999
        q = round((t["x"] * axis[0] + t["y"] * axis[1]) / row) * row; u = min(1, max(0, (q - span[0]) / (span[1] - span[0]))) ** .55; return -999, last - (last - first) * u + 16 * t["seed"] - 14
    return fn


@shot("s36", row="s36", at=0, frames=204)
def s36(c, F):
    exp = K.light("night", dist=1500.); cheap(); a, z = (-210, -352, 24.), (-196, -340, 20.)
    K.camp(c, [a, (-170, -290)], F, lights=bedtime(28, F - 8, .035), lod=(30, 120), forest_=False, animals_=False, market_=False); stars(c, z)
    cam_move([(1, a, (-40, 60, 205)), (int(F * .5), V(a).lerp(V(z), .5), (-20, 60, 48)), (F, z, (-10, 60, 22))], 30); return exp
def stars(c, z, **kw): return K.stars(c, z, n=3600, bright=1.25, **kw)


# ------------------------------------------------------------------ s39 s40: the wrong tent
def hot(o):
    """Gives one flames() object the fire of the riders' torches (build_cavalry.flame_mat): brighter, yellower, less see-through. The torch in s38d is one of those."""
    n = o.data.materials[0].node_tree.nodes; e = next(x for x in n if x.type == "EMISSION"); m = e.inputs["Color"].links[0].from_node; a = e.inputs["Strength"].links[0].from_node
    m.inputs[1].default_value, m.inputs[2].default_value = (1., .13, .010, 1), (1., .50, .12, 1); a.inputs[0].default_value = 1.2; a.inputs[1].links[0].from_node.inputs[1].default_value = 5.
    for x in n:
        if x.type == "MAP_RANGE" and abs(x.inputs[2].default_value - .16) < 1e-4: x.inputs[2].default_value = .08
        elif x.type == "MAP_RANGE" and abs(x.inputs[2].default_value - .26) < 1e-4: x.inputs[1].default_value, x.inputs[2].default_value = .015, .17
    return o


def torch_prop(c, F, keys, cam, size=.30):
    """A torch in the hand of someone beside the lens: keys [(frame, x, y, z of its head)], flame and light go with it."""
    C_ = K._Cloth(); C_.rod((0, 0, -1.3), (0, 0, -.10), (.020, .024), 0, 8); C_.lathe([(.024, -.16), (.044, -.12), (.050, -.02), (.040, .06), (0, .07)], 12, 1); me = K._mesh("torch", C_.v, C_.f, [K._plain("tent_wood", (.060, .036, .021)), K._plain("pitch", (.02, .013, .010))], C_.uv, C_.m, True); o = K._ob("torch", me, c); o.visible_shadow = False
    fl = K.flames(c, [(0, 0, 0)], V(cam) - V(keys[0][1:4]), size, "hand_flame", strength=1.7); hot(fl); l = lamp(c, (0, 0, .25), 120., 14.)
    def at(f): u = np.interp(f, [k[0] for k in keys], range(len(keys))); i = min(int(u), len(keys) - 2); return V(keys[i][1:4]).lerp(V(keys[i + 1][1:4]), S.ss(u - i))
    for q, d in ((o, 0), (fl, 0), (l, .28)): ride(q, F, lambda f: at(f) + V((.012 * math.sin(f * .11), .01 * math.sin(f * .083 + 1), d + .008 * math.sin(f * .13))))
    o.rotation_euler = (.10, .12, 0); return l


@shot("s39", row="s39", at=0, frames=113)
def s39(c, F):
    """Everything still. The raised torch settles: pale, plain cloth. Lamp, empty seat; the fight is only shadows at both ends."""
    exp = K.light("night"); cheap(); a, z = (.30, -123.7, 1.62), (.26, -123.2, 1.64); A = lambda t: t["group"] == "ministerA"
    K.camp(c, [a, (0, -118)], F, skip=A, mood=1., lod=(30, 80), forest_=False, animals_=False, market_=False, fires_=False, cut=lambda x, y: y < -140 or y > 20 or abs(x) > 80)
    K.tent(c, "minister", (0, -112), -90, lit=.80, seed=.62, mood=0.); import combat, tent_room; tent_room.room(c, (0, -112), -90)
    for nm, kd, a_, b, at, t0, n, src, tgt in (("s39l", "bind", "wal0", "jan_red", (-3.5, -118.3), 4, 2, (-4.4, -129.0, 1.1), (-3.2, -117.0, 1.5)), ("s39r", "bind", "jan_blue", "wal1", (3.3, -118.3), 26, 2, (4.2, -129.0, 1.1), (3.0, -117.0, 1.5))):          # two real fights left and right of the lens: only their shadows are in the picture
        for o in combat.stage(c, F, nm, kd, a_, b, at, 0, t0, n, flash=0.): o.visible_camera = False
        spot(c, src, tgt, 2200, 34, color=(1., .52, .22), size=.06)
    torch_prop(c, F, [(1, 1.38, -121.2, 1.72), (40, 1.33, -121.08, 1.84), (F, 1.32, -121.05, 1.86)], z)
    lamp(c, (1.0, -113.0, 1.6), 110., 7., seed=2); cam_move([(1, a, (0, -112, 1.86)), (F, z, (0, -112, 1.88))], 31); return exp


@shot("s40", row="s40", at=0, frames=246)
def s40(c, F):
    """Crane up from the pale tent to the red ones, still lit, beyond the ring; lamps wake all round, men run with torches."""
    exp = K.light("night"); cheap(); a, z = (3.5, -130, 2.0), (15, -146, 19.); w = K.wake(0, -112, 62, .62)
    def lights(t):
        if t["group"] in ("ring", "camp") and t["seed"] < .72: t["lit"] = 0.          # most of the camp still sleeps when the crane starts
        return w(t)
    K.camp(c, [a, z], F, lights=lights, mood=1., posts=[(-4.2, -121.5), (4.6, -121.2), (-7.5, -132), (30, -128), (-26, -122)], animals_=False, market_=False); hot(next(o for o in bpy.data.objects if o.name.startswith("torch_flames"))); import tent_room; tent_room.room(c, (0, -112), -90)
    for m in bpy.data.materials:                              # the lamplight of s39 on the room, painted on so that nothing outside the tent changes
        if m.name.startswith("r_") and m.name != "r_flame": next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = {"r_rug": .62, "r_mattress": .75, "r_bolster": .60, "r_seat": .60, "r_wood": .38}.get(m.name, .11)
    stars(c, z)
    for i, (x, y, h) in enumerate(((-5.8, -124, -70), (-9.4, -121.5, -40), (7.8, -122.6, -110), (12.5, -118, 160), (17, -109, 200), (-14, -106, 20), (24, -99, 180), (-19, -117, -20))): C.spawn(c, ("azap", "janissary", "azap", "ottoman_standard")[i % 4], "idle" if i % 4 == 3 else ("look_past", "turn_back", "startled")[i % 3], (x, y, 0), h, i * 9, 0, i)
    S.crowd(c, "azap", "run", (-44, -92, 10, -66), 30, seed=3, heading=14, lod=1); S.crowd(c, "janissary", "run", (10, -84, 60, -64), 22, seed=4, heading=168, lod=1)
    for i, (x, y, h) in enumerate(((-34, -84, 12), (-14, -73, 8), (26, -78, 172), (44, -70, 165), (4, -90, 60), (-24, -66, 30), (20, -96, 100))): runner(c, F, x, y, h, i * 7, i)
    cam_move([(1, a, (0, -112, 2.7)), (96, V(a).lerp(V(z), .30), (0, -100, 3.6)), (F, z, (-1, -12, .8))], 34); return exp


# ------------------------------------------------------------------ s43: the same cap
def _raise(P, c): C._breathe(P, c, .7); P["cro"] = P["cro"] + S.V(-10, -4, 0); P["pel"] = S.V(-.03, 0, -.06); P.update(fL=S.V(.26, .13, 0), fR=S.V(-.20, -.14, 0), yR=-35., hR=S.V(-.02, -.34, 1.86), eR=S.V(-.3, -1, .1), wd=S.V(-.62, -.05, .78), wu=S.V(1, 0, 0), wg=0., hL=S.V(.34, .20, 1.22), eL=S.V(-.4, .8, -.5))
def _lower(P, c): C._breathe(P, c, .7); P["cro"] = P["cro"] + S.V(-3, 3, 0); P["hro"] = P["hro"] + S.V(0, 4, 0); P.update(fL=S.V(.16, .13, 0), fR=S.V(-.10, -.14, 0), yR=-30., hR=S.V(.22, -.30, .92), eR=S.V(-.8, -.5, 0), wd=S.V(.70, -.15, -.62), wu=S.V(1, 0, 0), wg=0., hL=S.V(.20, .24, 1.02), eL=S.V(-.6, .7, -.3))
def _ready(P, c): C._breathe(P, c, .6); P["pel"] = S.V(0, 0, -.04); P.update(fL=S.V(.20, .13, 0), fR=S.V(-.16, -.14, 0), yR=-35., hR=S.V(.16, -.36, 1.20), eR=S.V(-.6, -.9, 0), wd=S.V(.10, -.12, 1), wu=S.V(1, 0, 0), wg=0., hL=S.V(.28, .20, 1.14), eL=S.V(-.4, .8, -.5))
C.POSES.update(sabre_up=_raise, sabre_down=_lower, sabre_ready=_ready)


def sabre_clip(name, F, keys):
    C.timeline(name, F, keys); old = S.held
    def held(kind, v, act): return ("sabre", None) if act == name else old(kind, v, act)
    S.held = held; return name


@shot("s43", row="s43", at=0, frames=128)
def s43(c, F):
    """Two men in grey smoke rush at each other, their blades lock, then each sees the same white cap on the other: they spring apart and the sabres sink. Words stand on the left."""
    kit.HAZE = (.16 / .75, .155 / .75, .16 / .75); kit.HAZE_DIST = 34.; exp = K.light("moon", haze=(.105, .105, .118), dist=30., sky=[(0., (.105, .105, .118)), (.3, (.060, .062, .075)), (1., (.02, .022, .03))], strength=.35, elev=32, az=70); cheap(); K.glow_maps([]); K.make_ground(c, (0, 0))
    import combat; combat.stage(c, F, "s43", "caps", "jan_green", "jan_red", (2.08, .05), 0, 6, flash=14., fire=False)
    spot(c, (-1.0, -6.5, 4.6), (2.1, 0, 1.75), 620, 34, color=(.86, .92, 1.), size=.7)          # soft light from the front: the two white caps must be the brightest thing here
    spot(c, (3.2, 7.5, 3.6), (1.8, 0, 1.3), 900, 50, color=(.80, .86, 1.), size=.8); spot(c, (-3.5, 5.5, 2.4), (1.8, 0, 1.4), 330, 60, color=(1., .52, .24), size=.6, shadow=False)
    rnd = random.Random(3); smoke(c, [(rnd.uniform(-7, 9), y, rnd.uniform(.6, 2.6), rnd.uniform(5, 8), rnd.uniform(.12, .35), d) for y, d in ((3.2, .30), (4.6, .36), (6., .42), (7.5, .5), (9., .55), (3.8, .28))], (0, -9, 1.6), F, color=(.30, .30, .33), glow=.62); smoke(c, [(2.6, 8.4, 1.5, 6.5, .12, .55), (5.5, 9.5, 2.2, 7., .10, .45)], (0, -9, 1.6), F, color=(.95, .42, .15), glow=.75)
    cam_move([(1, (0, -7.9, 1.50), (0, 0, 1.50)), (F, (.05, -7.5, 1.52), (.05, 0, 1.50))], 40); return .75


# ------------------------------------------------------------------ s45 s46 s47: dawn
def dawn(c, cam, F, fallen=(), rho=.013, h=2.4, posts=(), **kw):
    exp = K.light("dawn", **{"lamps": .42, **kw.pop("look", {})}); cheap(.6); P = K.camp(c, cam, F, posts=posts, **{**dict(forest_=False, animals_=False, market_=False, lod=(40, 120)), **kw}); return exp, P


def wisp(c, F, pts, cam, k=.35): smoke(c, [(x, y, z, s, .22, k) for x, y, z, s in pts], cam, F, color=(.34, .33, .37), glow=.75)


@shot("s45a", row="s45", at=0, frames=89)
def s45a(c, F):
    """The south lane at first light, empty; a torch lies smoking where a rider dropped it."""
    a, z = (.6, -158, .62), (.5, -159.6, .74); exp, P = dawn(c, [a, (0, -200)], F, look=dict(az=-40), forest_=True, skip=lambda t: t["group"] == "camp" and t["seed"] > .90 and abs(t["x"]) < 45)
    C_ = K._Cloth(); C_.rod((-.55, .16, .035), (.38, -.10, .05), (.020, .026), 0, 7); C_.rod((.34, -.09, .05), (.56, -.15, .055), (.046, .036), 1, 9); K._ob("dead_torch", K._mesh("dead_torch", C_.v, C_.f, [K._plain("tent_wood", (.060, .036, .021)), K._plain("pitch", (.02, .013, .010))], C_.uv, C_.m, True), c, (1.5, -161.9 - 1.6, 0), .5)
    smoke(c, [(1.95 + .05 * i, -163.7 + .02 * i, .25 + .42 * i, .34 + .17 * i, .05, .34 - .035 * i) for i in range(6)], a, F, color=(.40, .39, .43), glow=.8); K.tufts(c, (-4, -176, 8, -160.5), 500, h=.16)
    S.gear(c, "helmet", (3.7, -166.5, .02), (80, 0, 30)) if False else None
    for m in S.materials(): K.fire_light(m, .9)
    lamp(c, (1.98, -163.7, .12), 5., 2.5, size=.05); K.mist(2.4, .010, az=-40); cam_move([(1, a, (9., -200, 2.3)), (F, z, (8.6, -200, 2.4))], 32); return exp


@shot("s45b", row="s45", at=89, frames=77)
def s45b(c, F):
    """The sultan's horsemen go after them, out of the camp towards the wood, dark against the gold band."""
    x, y = -64, -371; a = (x, y, K.ground(x, y) + 1.5); exp, P = dawn(c, [a, (0, -330)], F, forest_=False)
    men = H.lanes(26, seed=5, x=(-46, 2), y=(-6, 7), lane=2.3, gap=5., seconds=F / 30, gait="canter", variants=H.OTTOMANS, coats=H.SILK); men[2]["v"] = H.KIT["o_banner"]
    H.ride(c, men, F, heading=-24, origin=(-36, -334), acts=("canter",), ground=K.ground, lod=lambda r: 0 if r["x"] > -14 else 1)
    r = bpy.context.scene.render; r.use_motion_blur = True; r.motion_blur_shutter = .4; bpy.context.scene.eevee.motion_blur_steps = 1
    soft_shade(.8); K.mist(3.2, .0032, clear=36); d = R_(48); t = V((math.cos(d), math.sin(d), 0)); e = R_(36); t2 = V((math.cos(e), math.sin(e), 0)); cam_move([(1, a, V(a) + t * 40 + V((0, 0, .4))), (F, V(a) + V((1.2, .4, .15)), V(a) + t2 * 40 + V((0, 0, .5)))], 80); return exp


@shot("s45c", row="s45", at=166, frames=93)
def s45c(c, F):
    """Far away, a line of bound men is led down the east lane into the light."""
    a, z = (92, -10.5, 1.2), (93.6, -10.2, 1.3); exp, P = dawn(c, [(90, 0), a], F, lod=(60, 160), look=dict(az=150, strength=1.5, color=(1., .84, .72))); rnd = random.Random(2)
    for i in range(15):                                              # one file, everyone at the same pace: every fifth is a guard, so nobody meets anybody
        x = 126 + 2.9 * i
        if i % 5 == 0: S.spawn(c, "janissary", "escort", (x, .6, 0), heading=0, phase=rnd.randrange(40), variant=2, palette=1 + (i // 5) % 2, lod=0)
        else: C.spawn(c, "prisoner", "bound_back", (x, .6 + rnd.uniform(-.12, .12), 0), 0, rnd.randrange(40), i % 3, lod=0)
    H.ride(c, [H.one("o_lance", 0, 0, 9, 1), H.one("o_banner", 3.5, 1.8, 8, 4)], F, heading=0, origin=(174, .6), acts=("walk",), lod=1)
    soft_shade(.5); K.mist(1.3, .0032, col=(.25, .265, .31), glow=(.36, .36, .38), az=150, clear=40); cam_move([(1, a, (131, 1.6, 2.2)), (F, z, (134, 1.8, 2.3))], 108); return exp + .15


def witness(c, F, kind):
    """One camera for all three; only the middle third of the picture is seen (x 643-1277)."""
    cam = (.6, -196, 4.6); rnd = random.Random(7); heavy = kind == "heavy"; gone = lambda t: heavy and (t["group"] in ("ministerA", "suiteA", "ministerB") or (t["group"] == "camp" and abs(t["x"]) < 60 and t["y"] < -120 and t["seed"] < .55) or (t["group"] == "ring" and t["y"] < -30 and t["seed"] < .30))
    exp, P = dawn(c, [cam, (0, -140)], F, skip=gone, lod=(70, 130))
    if heavy:
        K.collapsing(c, "minister", (-1.5, -114), -80, start=-300, lit=0.); K.collapsing(c, "bell", (-2.0, -150), -40, start=-300, lit=0.); K.collapsing(c, "bell2", (3.1, -146), 200, start=-300, lit=0.)
        C_ = K._Cloth()
        for x, y, l, w in ((-3.9, -141, 3.4, .4), (1.2, -138, 3.0, -.5), (1.5, -148.5, 2.6, .3)): C_.rod((x, y, 0), (x + l * .75, y + w, l * .55), (.05, .035), 0, 7)      # leaning poles, cut ropes, empty places
        for k in range(22): x, y = rnd.uniform(-3.8, 3.8), rnd.uniform(-151, -130); C_.rod((x, y, .03), (x + rnd.uniform(-1.6, 1.6), y + rnd.uniform(-1, 1), .02), .018, 1, 4)
        K._ob("wreck", K._mesh("wreck", C_.v, C_.f, [K._plain("tent_wood", (.060, .036, .021)), K._plain("tent_rope", (.20, .155, .095))], C_.uv, C_.m, True), c); wisp(c, F, [(-6, -120, 3.5, 7), (4, -127, 3., 6), (9, -112, 4., 9), (-3, -108, 6., 9)], cam, .55); K._scatter(c, "burnt", [K._hearth(False)], [dict(i=0., pos=(x, y, 0), rz=x, s=1.5) for x, y in ((-3.4, -126), (6, -131))])
        group(c, [("azap", "still", .55, -150, 80, 0, 0), ("azap", "kneel", -.5, -143, 100, 0, 0)])
    if kind == "animals":
        H.ride(c, [H.one("bare", 0, 0, 0, 4)], F, heading=152, origin=(-1.6, -150), acts=("stand",), lod=0); H.ride(c, [H.one("saddle", 0, 0, 0, 1)], F, heading=178, origin=(4.3, -131), acts=(("walk", 60), "halt", "stand"), lod=0)
        cm = [K.camel("standing", v, 1.) for v in (0, 1)]; it = [dict(i=0., pos=(2.5, -148, 0), rz=R_(28), s=1., dyeA=(1., 1., 1.), dyeB=(1., 1., 1.)), dict(i=1., pos=(-3.5, -125, 0), rz=R_(200), s=1., dyeA=(1., 1., 1.), dyeB=(1., 1., 1.))]; K._scatter(c, "loose_camels", cm, it)
        C_ = K._Cloth(); [C_.rod((x, -151, 0), (x + t, -151 + t * .4, 1.2 - abs(t) * .5), .045, 0, 6) for x, t in ((-3.5, .1), (.3, .8), (3.7, .1))]; C_.rod((-3.5, -151, 1.1), (-1.6, -151.4, .03), .018, 1, 4, .1); C_.rod((3.7, -151, 1.1), (1.9, -151.5, .03), .018, 1, 4, .1); K._ob("picket", K._mesh("picket", C_.v, C_.f, [K._plain("tent_wood", (.060, .036, .021)), K._plain("tent_rope", (.20, .155, .095))], C_.uv, C_.m, True), c)
    if kind == "calm":
        group(c, [("azap", "talk", -2.5, -149.5, 10, 0, 0), ("janissary", "listen", -1.4, -149.4, 190, 0, 0), ("azap", "sit_ground", 2.9, -150, 160, 0, 0), ("gunner", "sit_ground", 1.1, -149.6, -20, 1, 0), ("azap", "stand", 3.4, -140, 230, 1, 0)]); K._scatter(c, "hearth", [K._hearth(True)], [dict(i=0., pos=(2.0, -149., 0), rz=1., s=1.)]); wisp(c, F, [(2.0, -149., 1.4, 1.4), (2.1, -149., 2.4, 1.9)], cam, .4)
    soft_shade(.55); K.mist(1.9, .0085); cam_move([(1, cam, (.2, -112, -2.0)), (F, (.6, -194.8, 4.58), (.2, -112, -1.95))], 75); return exp + .5


@shot("s46a", row="s46", at=0, frames=136)
def s46a(c, F): return witness(c, F, "heavy")
@shot("s46b", row="s46", at=136, frames=136)
def s46b(c, F): return witness(c, F, "animals")
@shot("s46c", row="s46", at=272, frames=136)
def s46c(c, F): return witness(c, F, "calm")


def banner(c, F, loc, f0, f1, h=11.5, w=3.4, ht=2.1, wind=20.):
    """The sultan's banner: plain red, gold border, no writing (design assumed); it climbs its pole from frame f0 to f1."""
    im = bpy.data.images.get("banner_red")
    if not im:
        n, q = 256, 160; y, x = np.mgrid[0:q, 0:n]; u, v = x / n, y / q; a = np.ones((q, n, 4), np.float32); a[..., :3] = (.30, .018, .013); e = np.minimum(np.minimum(u, 1 - u) * w / ht, np.minimum(v, 1 - v)); a[e < .075, :3] = (.50, .30, .055); im = K._image("banner_red", a)
    m, n_ = kit._start("banner"); kit._finish(m, n_, n_("ShaderNodeTexImage", props=dict(image=im), Vector=n_("ShaderNodeUVMap").outputs[0]).outputs[0], .8); b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b.inputs["Emission Color"].default_value = (.50, .045, .03, 1); b.inputs["Emission Strength"].default_value = .14
    nu, nv = 25, 9; U = np.linspace(0, 1, nu); G = np.array([[(w * p, 0, ht * q - .35 * p * p) for p in U] for q in np.linspace(0, 1, nv)]).reshape(-1, 3); fs = [(i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu - 1)]; uv = [c_ for f in fs for i in f for c_ in ((i % nu) / (nu - 1), (i // nu) / (nv - 1))]
    o = K._ob("banner", K._mesh("banner", G, fs, [m], uv, smooth=True), c); o.rotation_euler.z = R_(wind); o.shape_key_add(name="Basis")
    for k, ph in (("s", 0.), ("c", PI_ / 2)):
        q = G.copy(); a = G[:, 0] / w; q[:, 1] += .42 * a ** .8 * np.sin(2 * PI_ * 1.2 * a + ph + G[:, 2] * .6); q[:, 0] -= .10 * a * np.abs(np.sin(2 * PI_ * a + ph)); s = o.shape_key_add(name=k); s.data.foreach_set("co", q.astype(np.float32).ravel()); s.slider_min = -1; s.driver_add("value").driver.expression = f"{'cos' if k == 's' else '-sin'}(frame*.175)"
    x, y = loc; ride(o, F, lambda f: (x, y, 1.6 + (h - ht - 2.0) * ease((f - f0) / (f1 - f0)))); C_ = K._Cloth(); C_.rod((x, y, 0), (x, y, h), (.07, .05), 0, 8); C_.lathe([(.06, 0), (.16, .12), (.18, .24), (.08, .40), (0, .75)], 10, 1, (x, y, h)); K._ob("banner_pole", K._mesh("banner_pole", C_.v, C_.f, [K._plain("tent_wood", (.060, .036, .021)), K._gild()], C_.uv, C_.m, True), c)
PI_ = math.pi


@shot("s47a", row="s47", at=0, frames=128)
def s47a(c, F):
    """Over the ring into the light: the red tents, the only strong colour in the camp."""
    a, z = (-66, -54, 17.), (-58, -50, 15.6); exp, P = dawn(c, [a, (-40, -35)], F, lod=(45, 130)); wisp(c, F, [(30, 60, 8, 24), (90, 30, 7, 28)], a, .16)
    K.mist(3.0, .010); cam_move([(1, a, (-1, 0, 4.6)), (F, z, (-1, 0, 4.9))], 42); return exp + .45


@shot("s47b", row="s47", at=128, frames=112)
def s47b(c, F):
    """Far off, a small figure on a horse before the great red tent, and the banner going up."""
    a, z = (-30, -96, 7.2), (-28.6, -92, 7.0); exp, P = dawn(c, [a, (-10, -45)], F, lod=(60, 140), skip=lambda t: math.hypot(t["x"] + 29, t["y"] + 94) < 19 or t["group"] == "ring" and -26 < t["x"] < -5.7 and t["y"] < -30 and abs(math.atan2(t["y"] + 96, t["x"] + 30) - math.atan2(82, 29)) < .10)
    banner(c, F, (-7.6, -9.5), 4, 104, h=14., w=5.4, ht=3.3); H.ride(c, [H.one("o_sultan", 0, 0, 12, 4)], F, heading=-62, origin=(1.9, -25.5), acts=("stand",), lod=0)
    for i, (x, y, h) in enumerate(((-1.6, -12.0, -80), (3.4, -12.0, -95), (-.9, -15.2, -60), (4.6, -14.4, -110), (6.4, -12.4, -100))): S.spawn(c, "janissary", "idle", (x, y, 0), heading=h, phase=i * 13, variant=2 if i % 2 else 0, palette=i, lod=0)
    soft_shade(.55); K.mist(2.4, .0075); cam_move([(1, a, (-3.4, -10, 5.0)), (F, z, (-3.4, -10, 5.6))], 78); return exp + .45


# ------------------------------------------------------------------ s48: the prisoner
def torn(c, F, cam, extra=True):
    """Mahmud's tent (B's neighbour A in the plan), slashed open to the north-east; first light comes in through the cut."""
    exp = K.light("dawn", strength=.6); cheap(1.); y0 = -112
    K.camp(c, [(0, y0), cam], F, skip=lambda t: t["group"] == "ministerA" or (t["group"] == "suiteA" and t["x"] > 2 and t["y"] > y0), forest_=False, animals_=False, market_=False, lod=(40, 110), cut=lambda x, y: math.hypot(x - 30, y + 80) > 260)
    K.tent(c, "torn", (0, y0), -90, lit=.30, dye=(.40, .37, .31), tint=(.36, .37, .44), seed=.62, mood=0.); K.furnish(c, (-3.4, y0), -90 + 180, old=True)
    spot(c, (9.2, y0 + 7.4, 3.4), (1.4, y0 + .8, 1.1), 2600, 50, color=(1., .68, .44), size=.5); spot(c, (-3.4, y0 - 2.6, 2.6), (1.4, y0 + .6, 1.3), 42, 80, color=(.56, .68, 1.), size=1.2, shadow=False)
    return exp + .8, y0
PR, MA = (1.95, .95), (.55, .20)          # prisoner and Mahmud, metres from the middle of the tent


def guards(c, y0): [C.spawn(c, "janissary", "still", (x, y0 + y, 0), h, i * 20, 2 if i else 0, i) for i, (x, y, h) in enumerate(((3.15, 2.0, 215), (3.5, .15, 190)))]


@shot("s48a", row="s48", at=0, frames=170)
def s48a(c, F):
    a = (.15, -115.95, 1.72); exp, y = torn(c, F, a); guards(c, y)
    C.hero(c, "prisoner", (PR[0], y + PR[1]), 208, [(1, "bound_stand")], head=[(1, 0, 2), (F, 4, -6)], seed=2); C.hero(c, "mahmud", (MA[0], y + MA[1]), 28, [(1, "stand"), (52, "listen", 26)], head=[(1, -4, 0), (70, 3, 3), (F, 0, 5)], talk=[(76, 128)], seed=5)
    K.mist(1.2, .004); cam_move([(1, a, (1.40, y + .70, 1.30)), (F, (.28, -115.35, 1.68), (1.42, y + .70, 1.36))], 30); return exp


@shot("s48b", row="s48", at=170, frames=93)
def s48b(c, F):
    a = (2.15, -112.55, 1.62); exp, y = torn(c, F, a)
    C.hero(c, "prisoner", (PR[0], y + PR[1]), 208, [(1, "bound_stand")], head=[(1, 0, -8)], seed=2); C.hero(c, "mahmud", (MA[0] + .1, y + MA[1] + .05), 28, [(1, "stand"), (4, "listen", 22)], head=[(1, 2, 0), (30, 8, 5), (F, 4, 3)], eyes=[(1, 0, 0), (40, 3, -2)], brow=[(1, 0), (30, -.4)], talk=[(4, 30)], seed=5)
    spot(c, (3.6, y - 1.7, 2.4), (.6, y + .2, 1.5), 60, 50, color=(1., .74, .52), size=.4); cam_move([(1, a, (.62, y + .22, 1.52)), (F, (2.02, -112.48, 1.61), (.64, y + .24, 1.51))], 46); return exp


@shot("s48c", row="s48", at=263, frames=129)
def s48c(c, F):
    a = (.38, -110.78, 1.56); exp, y = torn(c, F, a); guards(c, y)
    C.hero(c, "prisoner", (PR[0], y + PR[1]), 208, [(1, "bound_stand")], head=[(1, 2, -12), (34, 0, -13), (44, 7, -12), (54, -5, -12), (66, 1, -13), (F, 3, -15)], eyes=[(1, 0, 0), (34, 4, 0), (90, -8, 6)], brow=[(1, .1), (F, .2)], talk=[(12, 52)], seed=2)
    spot(c, (.2, y - .6, 2.2), (PR[0], y + PR[1], 1.5), 34, 50, color=(.86, .86, 1.), size=.5); cam_move([(1, a, (PR[0], y + PR[1], 1.50)), (F, (.62, -110.82, 1.55), (PR[0], y + PR[1], 1.52))], 52); return exp


@shot("s48d", row="s48", at=392, frames=59)
def s48d(c, F):
    """From behind him: he lifts his head to the light in the torn cloth."""
    a = (.45, -113.6, 1.62); exp, y = torn(c, F, a); C.hero(c, "prisoner", (1.95, y + .55), 44, [(1, "bound_stand")], head=[(1, 0, 6), (34, 2, 0), (F, 4, -16)], seed=2)
    [C.spawn(c, "janissary", "still", (x, y + y1, 0), h, i * 20, 2, i) for i, (x, y1, h) in enumerate(((.8, 2.5, 20), (4.4, .6, 60)))]
    cam_move([(1, a, (2.5, y + 1.3, 1.55)), (F, (.10, -113.95, 1.66), (2.5, y + 1.3, 1.62))], 38); return exp


@shot("s48e", row="s48", at=451, frames=43)
def s48e(c, F):
    """"And he did": the same place, nobody there. Only the light on the ground in front of the torn cloth."""
    a = (.10, -113.7, .95); exp, y = torn(c, F, a); cam_move([(1, a, (3.2, y + 2.2, .95)), (F, (.24, -113.5, .98), (3.2, y + 2.2, 1.0))], 32); return exp


# ------------------------------------------------------------------ s68: past the red tents, on across thousands of lamps
@shot("s68", row="s68", at=0, frames=362)
def s68(c, F):
    exp = K.light("night", dist=1500.); cheap(); a, m, z = (-26, -176, 34.), (8, 40, 40.), (60, 330, 52.)
    def lights(t):
        if t["group"] == "red": return -999, 9999
        d = math.hypot(t["x"] - z[0], t["y"] - z[1]); q = round(t["y"] / 19.) * 19.; return -999, (190 + 165 * (1 - min(1, max(0, (q - 330) / 1000)) ** .6) - 26 * t["seed"]) if t["y"] > 300 else 9999
    K.camp(c, [(x, y, h) for x, y, h in (a, m, z)], F, lights=lights, lod=(12, 85), forest_=False, animals_=False, market_=False, cut=lambda x, y: y < -200); stars(c, z)
    keys = [V(a), V(m), V(z)]; t = [V((-4, -10, 0)), V((40, 260, 2)), V((90, 640, 26))]; cm = kit.camera(a, t[0], 32); cm.rotation_mode = "QUATERNION"; prev = None
    for f in range(1, F + 1):
        u = (f - 1) / (F - 1); u = .82 * u + .18 * (3 * u * u - 2 * u ** 3); b = lambda p: p[0] * (1 - u) ** 2 + (p[1] * 2 - (p[0] + p[2]) * .5) * 2 * u * (1 - u) + p[2] * u * u; l, g = b(keys), b(t); q = (g - l).to_track_quat("-Z", "Y")
        if prev: q.make_compatible(prev)
        prev = q; cm.location, cm.rotation_quaternion = l, q; cm.keyframe_insert("location", frame=f); cm.keyframe_insert("rotation_quaternion", frame=f)
    return exp


if __name__ == "__main__": main()
