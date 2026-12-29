"""LF04 cast rows: s03 s13 s14 s19 s24 s31 s32 s50 s59 s61. People: build_cast.py. Notes: review/notes_cast.md."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import random
import numpy as np
import build_cast as C
import build_court as B
WARM, CANDLE, COLD = (1., .62, .32), (1., .56, .24), (.46, .62, 1.)


# ------------------------------------------------------------------ light: a key that touches only the people, so the room behind stays dark
def only(o, *obs):
    k = bpy.data.collections.new("lit_" + o.name)
    for x in obs: k.objects.link(x)
    o.light_linking.receiver_collection = k; return o


def spot(c, loc, aim, power, color=WARM, size=.09, deg=46, shadow=True, blend=.6):
    l = bpy.data.lights.new("spot", "SPOT"); l.energy = power; l.color = color; l.shadow_soft_size = size; l.spot_size = math.radians(deg); l.spot_blend = blend; l.use_shadow = shadow; o = bpy.data.objects.new("spot", l); c.objects.link(o); o.location = loc
    o.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return o


def flick(o, k=.08, seed=0.): o.data.driver_add("energy").driver.expression = f"{o.data.energy}*(1+{k}*(.55*sin(frame*.31+{seed})+.45*sin(frame*.83+{seed}*2)))"; return o
def mat(name, col, rough=.9): return kit.mat_plain(name, col, rough, .2, 2.2, bump=.4)
def world(col, k):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = k


def box(c, name, m, *boxes):
    M = kit.Mesh()
    for b in boxes: M.box(*b)
    return M.obj(name, [m], c)


def hall(c, hide=(), lights=()):
    """The candle hall with only the lamps named in `lights`; hide = names of parts the lens does not see."""
    st = B.hall(c, light="candles")
    for o in list(c.objects):
        if o.type == "LIGHT": o.data.use_shadow = False; o.hide_render = not o.name.startswith(tuple(lights) or ("-",))
        elif hide and o.name.startswith(tuple(hide)): o.hide_render = True
    return st


# ------------------------------------------------------------------ s03 the prince as a shape
@shot("s03", row="s03", at=0, frames=240)
def s03(c, F):
    """Night. Vlad in cloak and cap, no face; somebody carries a torch along the wall behind him, from left to right. The left of the picture stays dark for the outline of the country."""
    kit.HAZE = (.004, .004, .006); kit.HAZE_DIST = 60.; world((.02, .03, .07), .10); box(c, "wall", B.rubble("yard_wall", (.20, .17, .14)), (-12, 12, 4.2, 4.8, -.1, 7)); box(c, "yard", mat("yard", (.07, .055, .04)), (-12, 12, -6, 4.2, -.2, 0))
    import build_cavalry as H
    h = C.hero(c, "vlad", (0, 0, 0), -62, [(1, "still")], head=[(1, -8, 4), (130, -4, 3), (F, 10, 1)], blinks=[], outfit="cloak_cap", seed=2); e = h.eye_at(1); old = set(bpy.data.objects); rd = H.ride(c, [H.one("foot_torch", horse=None)], F, origin=(-3.7, 2.75), heading=0, acts=("led",), lod=0, glow=0., name="bearer")
    for o in set(bpy.data.objects) - old: o.visible_shadow = False
    d = bpy.data.lights.new("torch_light", "POINT"); d.color = CANDLE; d.shadow_soft_size = .07; l = bpy.data.objects.new("torch_light", d); c.objects.link(l)
    for f in range(1, F + 1): l.location = V(rd.torch_at(0, f)) + V((0, .05, .15)); l.keyframe_insert("location", frame=f); d.energy = 130 * (1 + .07 * math.sin(f * .6) + .05 * math.sin(f * 1.7)); d.keyframe_insert("energy", frame=f)
    only(l, *[o for o in c.all_objects if o.type == "MESH" and o is not h.ob])                          # never his face: he is only a shape here
    only(spot(c, (3.2, -1.5, 5.6), (.6, 4.2, 1.7), 150, COLD, .4, 62, False), *[o for o in c.all_objects if o.name.startswith(("wall", "yard"))])
    cam_move([(1, e + V((-.15, -3.1, -.22)), e + V((-.52, 0, -.20))), (F, e + V((-.05, -2.75, -.24)), e + V((-.46, 0, -.19)))], 42); return .55


# ------------------------------------------------------------------ s13 the paper, the hand, the face
@shot("s13a", row="s13", at=0, frames=104)
def s13a(c, F):
    """Over the prince's shoulder: we see only his back. The envoy unrolls the paper."""
    st = hall(c, ("hall_glass",), ("candle",)); x, y, z = st["prince"]
    for o in c.objects:
        if o.name.startswith("candle_dais"): o.hide_render = True
    v = C.hero(c, "vlad", (x, y, z + .015), -90, [(1, "sit")], head=[(1, 3, 2), (F, -3, 4)], blinks=[], seed=3, lod=1); n = C.hero(c, "envoy", st["envoy"], 88, [(1, "still")], head=[(1, 0, -4), (30, 0, 6), (F, 0, 8)], eyes=[(1, 0, -3), (26, 0, 12)], paper=(14, 70), seed=5)
    p = n.eye_at(1); only(spot(c, p + V((1.5, 1.5, .55)), p + V((0, 0, -.25)), 120, CANDLE, deg=52), n.ob); cam_move([(1, (.60, 21.30, 1.80), (.22, 16.9, 1.47)), (F, (.48, 21.12, 1.77), (.18, 16.9, 1.45))], 50); return st["exp"] + .1


@shot("s13b", row="s13", at=104, frames=66)
def s13b(c, F):
    """'He wanted Vlad to come to him.' The hand on his knee closes."""
    st = hall(c, ("hall_roof", "hall_glass", "leading", "table", "flames", "hall_walls", "hall_sides"), ()); x, y, z = st["prince"]
    h = C.hero(c, "vlad", (x, y, z + .015), -90, [(1, "sit")], blinks=[], seed=3, hands={"R": [(1, "flat"), (24, "clasp")]}); p = h.hand_at("R", 1); k = only(spot(c, p + V((-.9, -.9, .75)), p, 34, CANDLE, .06, 60), h.ob); flick(k)
    only(C.lamp(c, p + V((1.0, .5, .6)), p, 3, .4, COLD, False), h.ob); cam_move([(1, p + V((.34, -.80, .36)), p + V((.02, .03, -.01))), (F, p + V((.29, -.69, .31)), p + V((.02, .03, 0)))], 66); return st["exp"]


@shot("s13c", row="s13", at=170, frames=106)
def s13c(c, F):
    """First sight of the face: head down over the news, then he looks up. 'Five hundred boys': only the eyes move."""
    st = hall(c, ("hall_roof", "hall_glass", "leading", "table", "hall_walls"), ()); x, y, z = st["prince"]
    h = C.hero(c, "vlad", (x, y, z + .015), -90, [(1, "sit")], head=[(1, -4, 24), (16, -4, 24), (46, -10, 3), (F, -8, 5)], eyes=[(1, 0, 10), (20, -4, -6), (62, -14, -3)], brow=[(1, 0.), (50, -.1), (80, -.5)], blinks=[17, 74], seed=3)
    e = h.eye_at(60); k = only(spot(c, e + V((1.05, -1.25, -.12)), e + V((0, 0, -.05)), 95, CANDLE, .08, 48), h.ob); flick(k, .06, 1.); only(C.lamp(c, e + V((-.9, 1.1, .8)), e, 20, .5, COLD, False), h.ob); only(C.lamp(c, e + V((-.5, -1.9, .35)), e, 2.6, .15, WARM, False), h.ob); C.lamp(c, (-1.9, 20.5, 2.9), (-1.6, 22, 1.8), 2.4, .4, WARM, False); hanging(c, -.62, 2.7, .5, 3.6, 21.93)
    cam_move([(1, e + V((-1.05, -1.95, -.10)), e + V((-.10, .05, -.07))), (F, e + V((-.94, -1.75, -.09)), e + V((-.09, .05, -.06)))], 82); return st["exp"]


def hanging(c, x0, x1, z0, z1, y):
    """A heavy dark red woollen cloth with a plain border, hung in soft folds in front of the end wall."""
    nx, nz = 120, 14; fold = lambda x, t: .030 * math.sin(x * 15 + .5 * math.sin(x * 4)) * (.35 + .65 * t) + .012 * math.sin(x * 37)
    for name, col, u0, u1, d in (("cloth", (.150, .034, .028), 0, 1, 0), ("border", (.22, .13, .045), .035, .075, .006)):
        M = kit.Mesh(); P = [[(x0 + (x1 - x0) * (u0 + (u1 - u0) * i / nx), y - .05 - d + fold(x0 + (x1 - x0) * (u0 + (u1 - u0) * i / nx), 1 - j / nz), z0 + (z1 - z0) * j / nz) for i in range(nx + 1)] for j in range(nz + 1)]
        for a, b in zip(P, P[1:]):
            for i in range(nx): M.face([a[i], a[i + 1], b[i + 1], b[i]])
        M.obj("hang_" + name, [kit.mat_plain("hang_" + name, col, .97, .35, 9., bump=.6)], c, smooth_angle=60)


def paint_shadow(wall, im, x0, z0, w, h, fade):
    """Multiply the wall's colour by the baked figure shadow (world x, z). fade: (frame, strength)."""
    for m in wall.data.materials:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not b or not b.inputs["Base Color"].is_linked: continue
        n = kit._N(m); src = b.inputs["Base Color"].links[0].from_socket; q = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeNewGeometry").outputs["Position"]); uv = n("ShaderNodeCombineXYZ", X=n.math("DIVIDE", n.math("SUBTRACT", q.outputs[0], x0), w), Y=n.math("DIVIDE", n.math("SUBTRACT", q.outputs[2], z0), h)).outputs[0]
        t = n("ShaderNodeTexImage", Vector=uv, props=dict(image=im, extension="CLIP")).outputs[0]; k = n("ShaderNodeValue")
        for f, v in fade: k.outputs[0].default_value = v; k.outputs[0].keyframe_insert("default_value", frame=f)
        d = n.math("SUBTRACT", 1., n.math("MULTIPLY", t, k.outputs[0])); m.node_tree.links.new(n.mix(1., src, n("ShaderNodeCombineColor", i0=d, i1=d, i2=d).outputs[0], "MULTIPLY"), b.inputs["Base Color"])


# ------------------------------------------------------------------ s14 two small shadows
@shot("s14", row="s14", at=0, frames=296)
def s14(c, F):
    st = hall(c, ("hall_roof", "hall_glass", "leading", "table", "flames", "hall_walls", "hall_sides"), ()); x, y, z = st["prince"]
    h = C.hero(c, "vlad", (x, y, z + .015), -90, [(1, "sit")], head=[(1, -6, 6), (90, 2, 10), (160, 3, 8), (F, 14, 4)], eyes=[(1, -8, -3), (44, -3, 6), (98, 8, -6), (196, 2, -5), (254, 18, -3)], brow=[(1, .1), (120, -.2), (F, -.45)], blinks=[34, 97, 194, 240], seed=3)
    card = C.wall_shadow(c, (0, 0, 0), (0, -1, 0), 1.02, .96, size=.50, blur=4); im = next(n.image for n in card.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE"); bpy.data.objects.remove(card); paint_shadow(st["end_wall"], im, -.25 - .51, 1.115, 1.02, .96, ((1, 0.), (43, 0.), (74, .85), (112, .85), (146, 0.)))
    e = h.eye_at(1); flick(only(spot(c, e + V((-1.45, -.80, .40)), e + V((0, 0, -.10)), 160), h.ob), .05); only(C.lamp(c, e + V((.95, 1.15, .75)), e, 26, .5, (.50, .66, 1.), False), h.ob); only(C.lamp(c, e + V((.42, -1.95, .42)), e, 3.2, .16, (1., .72, .48), False), h.ob)
    ch = [o for o in c.objects if o.name.startswith("princes_chair")]; only(C.lamp(c, e + V((-1.4, -.8, .6)), e + V((0, 0, -.6)), 9, .4, WARM, False), *ch); C.lamp(c, (.1, 20.7, 2.9), (-.15, 22, 1.5), 5.0, .4, (1., .62, .34), False)
    cam_move([(1, e + V((1.36, -2.02, .10)), e + V((.22, .15, -.035))), (F, e + V((1.16, -1.72, .08)), e + V((.19, .13, -.03)))], 88); return st["exp"]


# ------------------------------------------------------------------ s19 one candle
@shot("s19", row="s19", at=0, frames=173)
def s19(c, F):
    """Vlad at the table with one candle, right of x 1050; the left side is black for his words."""
    kit.HAZE = (.002, .002, .003); kit.HAZE_DIST = 60.; world((.02, .03, .07), .06); T = B.G(4)
    for i in range(3): T.beam((-1.6, -.62 + .30 * i, .715), (1.7, -.62 + .30 * i, .715), .295, .05)
    T.make("table", [B.wood("oak", (.055, .031, .017), .75)], c, .008); W, L = B.G(8), B.G(9); q = (-.25, -.40, .77); W.lathe([(.075, -.028), (.07, -.018), (.018, -.008), (.016, .02), (.022, .03), (0, .03)], 16, "Z", q, 1); B.candle(W, L, (q[0], q[1], .80), .13, True, .013); w = W.make("candle", [B.plain("wax", (.62, .50, .30), .5, .1, glow=.25), B.plain("iron", (.05, .046, .042), .5, .3, 9., metallic=.7)], c, smooth=50); L.make("flame", [B.flame_mat()], c, smooth=80).visible_shadow = False
    h = C.hero(c, "vlad", (0, .36, 0), -100, [(1, "sit_table")], head=[(1, -10, 12), (70, -12, 8), (F, -18, 4)], eyes=[(1, 0, 6), (58, -4, -3), (118, -8, -6)], brow=[(1, 0.), (100, -.5)], blinks=[52, 116, 150], seed=4)
    d = bpy.data.lights.new("candle", "POINT"); d.energy = 17.; d.color = CANDLE; d.shadow_soft_size = .03; k = bpy.data.objects.new("candle", d); c.objects.link(k); k.location = (q[0], q[1], .99); flick(k, .07)
    e = h.eye_at(1); only(C.lamp(c, e + V((.8, 1.0, .5)), e, 7, .4, COLD, False), h.ob); only(C.lamp(c, e + V((-.55, -1.7, -.05)), e, 2.0, .16, CANDLE, False), h.ob)
    cam_move([(1, (-.50, -2.15, 1.24), (-.50, 0, 1.085)), (F, (-.46, -1.98, 1.22), (-.46, 0, 1.085))], 56); return .65


# ------------------------------------------------------------------ s24, s32 the janissary who wrote it down
def janissary(c, loc, heading, **k): return C.hero(c, "janissary", loc, heading, seed=6, **k)
def camp_night(c, name="night"): import build_camp as K; e = K.light(name) if name != "dusk" else K.light("dawn", az=-97, elev=2, strength=.5, haze=(.10, .085, .11), sky=[(0., (.50, .27, .20)), (.10, (.26, .20, .27)), (.6, (.05, .07, .14))]); return K, e


@shot("s24a", row="s24", at=0, frames=133)
def s24a(c, F):
    """By the camp fire, others in the dark behind him."""
    K, exp = camp_night(c); K.make_ground(c, (0, 0)); cam = (-.55, -3.3, .98)
    for i, (x, y, l) in enumerate(((-6.0, 27, .7), (3.2, 24, 1.), (10.5, 21, .55), (-17, 39, .8), (17, 38, .9), (-1, 48, .8))): K.tent(c, ("bell", "bell2", "low")[i % 3], (x, y, 0), -90 + 20 * (i % 3 - 1), l, seed=.13 * i + .1)
    h = janissary(c, (.62, 0, 0), 292, acts=[(1, "sit_ground")], head=[(1, -4, 12), (80, 0, 9), (F, 6, 6)], eyes=[(1, 0, 8), (64, -5, 2), (100, 0, 8)], blinks=[40, 99]); S.spawn(c, "azap", "sit_ground", (3.0, 1.5, 0), 215, 30, 1); S.spawn(c, "janissary", "sit_ground", (-1.7, 3.1, 0), 262, 60, 2)
    f = (1.42, -.80, .16); K.flames(c, [(*f[:2], .02)], cam, .50); d = bpy.data.lights.new("fire", "POINT"); d.energy = 40; d.color = (1., .46, .16); d.shadow_soft_size = .10; k = bpy.data.objects.new("fire", d); c.objects.link(k); k.location = (f[0], f[1], .34); flick(k, .13)
    cam_move([(1, cam, (.24, 0, .95)), (F, (-.42, -2.95, .96), (.26, 0, .93))], 54); return exp


@shot("s24b", row="s24", at=133, frames=183)
def s24b(c, F):
    """Close, half the face in shadow. 'What he saw': he looks up from the fire."""
    K, exp = camp_night(c)
    for i, (x, y, l) in enumerate(((-3.4, 52, .8), (6.4, 40, .7), (1.2, 60, .6))): K.tent(c, ("bell", "bell2", "low")[i % 3], (x, y, 0), -90, l, seed=.17 * i + .2)
    K.make_ground(c, (0, 0)); h = janissary(c, (0, 0, 0), 250, acts=[(1, "sit_ground")], head=[(1, 6, 13), (128, 5, 12), (166, -4, 1), (F, -4, 0)], eyes=[(1, -2, 8), (56, 4, 9), (138, -6, -3)], brow=[(1, 0.), (130, 0.), (170, .4)], blinks=[30, 88, 137]); e = h.eye_at(1)
    k = only(spot(c, e + V((-1.0, -.55, -.42)), e, 42, (1., .47, .17), .08, 56), h.ob); flick(k, .14, 2.); only(C.lamp(c, e + V((1.0, .9, .6)), e, 5, .4, COLD, False), h.ob); only(C.lamp(c, e + V((-.25, -1.8, .2)), e, .9, .14, WARM, False), h.ob)
    cam_move([(1, e + V((-.35, -1.95, .06)), e + V((-.17, 0, .035))), (F, e + V((-.28, -1.55, .05)), e + V((-.13, 0, .025)))], 74); return exp


def thin(cut, dark):
    """Fewer and darker leaves on this shot's oaks and bushes (the meshes are made new for every shot)."""
    import bmesh
    R = random.Random(4)
    for me in list(bpy.data.meshes):
        if not me.name.startswith(("oak_", "bush_")): continue
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index == 0 and R.random() < cut], context="FACES"); b.to_mesh(me); b.free()
        a = me.attributes.get("shade")
        if a and hasattr(a.data[0], "value"): v = np.zeros(len(a.data), np.float32); a.data.foreach_get("value", v); a.data.foreach_set("value", v * dark)
        elif a: v = np.zeros(len(a.data) * 4, np.float32); a.data.foreach_get("color", v); a.data.foreach_set("color", v * dark)


@shot("s31", row="s31", at=0, frames=64)
def s31(c, F):
    """Dusk. Four sentries, small, before the wall of black trees."""
    K, exp = camp_night(c, "dusk"); ey = K.edge(0); cam = V((1.2, ey + 25, K.ground(1.2, ey + 25) + 1.25)); K.make_ground(c, (0, ey + 12)); K.forest(c, cam, depth=60, width=260); thin(.55, .12); g = K.ground; men = []
    for i, (x, d, kind) in enumerate(((-3.1, 12.0, "janissary"), (-.2, 13.4, "azap"), (2.8, 11.6, "janissary"), (5.4, 13.6, "azap"))): men.append(S.spawn(c, kind, "still", (x, ey + d, g(x, ey + d)), -90 + (-9, 5, 12, -4)[i], i * 23, i % 3, ground=g))
    for x in (-9., 11.): only(C.lamp(c, (x, ey + 8.5, g(x, ey + 8.5) + 4.5), (1.2, ey + 12.6, g(1.2, ey + 12.6) + 1.3), 1500, 1.5, (.55, .70, 1.), False), *men)
    cam_move([(1, cam, (.8, ey, g(0, ey) + 3.1)), (F, cam + V((0, -1.1, 0)), (.8, ey, g(0, ey) + 3.2))], 38); return exp - .05


@shot("s32", row="s32", at=0, frames=143)
def s32(c, F):
    """The same janissary on watch, lamplight from below, the wood at his back. Right of x 1050."""
    K, exp = camp_night(c, "moon"); ey = K.edge(0); y = ey + 13; z = K.ground(0, y); K.make_ground(c, (0, y)); h = janissary(c, (0, y, z), 112, acts=[(1, "still")], head=[(1, -14, 0), (52, -10, 1), (74, 8, -2), (F, 5, 0)], eyes=[(1, -8, 0), (46, 16, 0), (104, 20, -2)], brow=[(1, .2), (60, .7), (F, .5)], blinks=[24, 73, 122]); e = h.eye_at(1); K.forest(c, tuple(e + V((.4, 2.2, 0))), depth=60, width=220)
    k = only(spot(c, e + V((-.75, .95, -.55)), e, 34, CANDLE, .06, 60), h.ob); flick(k, .08, 1.); only(C.lamp(c, e + V((1.0, -.9, .7)), e, 9, .4, COLD, False), h.ob); only(C.lamp(c, e + V((.1, 1.8, .2)), e, .8, .14, WARM, False), h.ob)
    cam_move([(1, e + V((.50, 2.20, -.05)), e + V((.40, 0, -.01))), (F, e + V((.42, 1.92, -.05)), e + V((.345, 0, -.01)))], 66); w = spot(c, e + V((9, 6, 7)), e + V((3, -14, 2.5)), 1100, COLD, .5, 80, False); return exp


# ------------------------------------------------------------------ s50 faces before the field
def face50(c, F, who, dx, cam, tgt, lens, heading=-90, back=False, **k):
    """One soldier in grey fog light. back: the fog field stands behind him; otherwise there is only fog."""
    import build_land as L
    s = L.fog_field(c, F, near=60); hold = k.pop("hold", None); y = 0.; h = C.hero(c, who, (dx, y, float(s.ground(dx, y))), heading if back else heading + 180, [(1, "still")], **k); h.hold = hold; e = h.eye_at(1); m = 1 if back else -1; q = lambda v: V((v[0] * m, v[1] * m, v[2]))
    only(C.lamp(c, e + q((-1.6, -1.6, 1.3)), e, 46, 1.4, (.86, .93, 1.), True), h.ob); only(C.lamp(c, e + q((.3, -2.2, .1)), e, 4, .5, (.90, .95, 1.), False), h.ob)
    x = s.finish(); cam_move([(1, e + q(cam[0]), e + q(tgt)), (F, e + q(cam[1]), e + q(tgt))], lens); return x


@shot("s50a", row="s50", at=0, frames=48)
def s50a(c, F): return face50(c, F, "guard", 0, ((-.55, -2.0, -.08), (-.52, -1.9, -.08)), (.04, 0, .02), 92, seed=11, head=[(1, 10, 0), (F, 12, -1)], eyes=[(1, 6, 0), (16, 10, -3)], brow=[(1, 0.), (22, .8)], blinks=[], hold=17)          # he stops breathing


@shot("s50b", row="s50", at=48, frames=44)
def s50b(c, F): return face50(c, F, "azap", 0, ((.75, -1.75, .02), (.71, -1.66, .02)), (-.03, 0, -.02), 86, seed=12, head=[(1, -8, 0), (14, -8, 1), (40, -14, 17)], eyes=[(1, -8, 0), (13, -4, 14)], brow=[(1, .2), (30, .5)], blinks=[12])          # he looks down


@shot("s50c", row="s50", at=92, frames=42)
def s50c(c, F): return face50(c, F, "janissary", 0, ((-.16, -1.75, -.10), (-.15, -1.62, -.10)), (.0, 0, .01), 98, seed=6, head=[(1, 3, 1), (F, 3, 0)], eyes=[(1, 5, 0)], brow=[(1, .25)], blinks=[])          # he keeps staring


@shot("s50d", row="s50", at=134, frames=43)
def s50d(c, F): return face50(c, F, "veteran", .0, ((1.05, -2.15, -.05), (1.00, -2.05, -.05)), (.36, .1, .02), 70, back=True, seed=14, head=[(1, 14, 2), (F, 20, 5)], eyes=[(1, 8, 0), (24, 12, 7)], brow=[(1, .4), (F, .7)], blinks=[23])          # behind the last one, the fog and the thin lines


# ------------------------------------------------------------------ s59 the old man
@shot("s59", row="s59", at=0, frames=143)
def s59(c, F):
    """He looks at the hills, then at the banner. No smile."""
    import build_land as L
    x, y = -3.9, 12.3; sp = L.S.spawn          # the old man of the waiting family is our hero: the crowd copy is left out
    L.S.spawn = lambda co, k, a, loc, *r, **kw: None if abs(loc[0] - x) + abs(loc[1] - y) < .05 else sp(co, k, a, loc, *r, **kw)
    try: s = L.family_camp(c, F, queue=True)
    finally: L.S.spawn = sp
    g = s.ground; assert ("old", x, y) in [q[:3] for q in s.at["family"]], "family_camp moved the old man"
    h = C.hero(c, "old_villager", (x, y, float(g(x, y))), -146, [(1, "still")], head=[(1, 50, -5), (50, 52, -6), (80, -7, -9), (F, -10, -8)], eyes=[(1, 12, -3), (47, -16, -5), (112, -14, -6)], brow=[(1, .3), (60, .1), (F, -.35)], blinks=[22, 49, 121], seed=8); e = h.eye_at(1)
    S.spawn(c, "ottoman_standard", "idle", (x - 5.2, y + 15.5, float(g(x - 5.2, y + 15.5))), 250, 10, 0)
    only(C.lamp(c, e + V((-1.7, -1.1, .9)), e, 55, .5, (1., .80, .58), True), h.ob); only(C.lamp(c, e + V((.5, -2.0, .2)), e, 3, .3, (.80, .90, 1.), False), h.ob); x_ = s.finish(); cam_move([(1, e + V((.62, -2.55, .02)), e + V((.16, 0, -.03))), (F, e + V((.52, -2.20, .02)), e + V((.12, 0, -.03)))], 78); return x_


# ------------------------------------------------------------------ s61 his country could leave him
RIDGE = lambda x, y: 3.2 * math.exp(-((y - 30) / 9.) ** 2) + .10 * math.sin(x * .4) + .05 * math.sin(x * 1.3 + y)
def ridge(c, F):
    import build_land as L, build_cavalry as H
    s = L.plain(c, F, "dusk", False); xs, ys = np.linspace(-60, 60, 121), np.linspace(8, 54, 60); g0 = s.ground; g = lambda x, y: float(g0(x, y)) + RIDGE(x, y) - .02
    M = kit.Mesh(); P = [[(a, b, g(a, b)) for a in xs] for b in ys]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1): M.face([P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]])
    M.obj("ridge", [L.plainmat("ridge", (.10, .095, .055), .95, .35, 1.2)], c); return L, H, s, g


def riders(H, c, F, g, turn):
    for i, (v, x, y, a) in enumerate((("w_cloak", -3.6, 31.0, None), ("w_spear", 3.9, 31.6, None), ("w_plain", -6.6, 32.2, None), ("w_helm", 1.7, 33.0, turn))):
        H.ride(c, [H.one(v, horse=i + 1, coat=i, phase=i * 17)], F, origin=(x, y), heading=-62, acts=("stand",) if a is None else (("stand", a), "turn_away", "walk"), ground=g, lod=0, glow=0., name=f"r{i}")


@shot("s61a", row="s61", at=0, frames=150)
def s61a(c, F):
    """The ridge against the last light: Vlad in front, four men behind him."""
    L, H, s, g = ridge(c, F); H.ride(c, [H.one("vlad_plain", horse=0)], F, origin=(-.6, 28.2), heading=-58, acts=("stand",), ground=g, lod=0, glow=0., name="vlad"); riders(H, c, F, g, None); e = s.finish(); cam_move([(1, (3.4, 11.0, 1.5), (.1, 30, 5.1)), (F, (2.8, 13.0, 1.6), (0, 30, 5.0))], 46); return e


@shot("s61b", row="s61", at=150, frames=84)
def s61b(c, F):
    """'But his country could leave him.' Close: behind his shoulder a rider turns and goes. He hears it and does not look round."""
    L, H, s, g = ridge(c, F); x, y = -.6, 28.2; h = C.hero(c, "vlad", (x, y, g(x, y)), -34, [(1, "ride")], head=[(1, 2, 4), (40, 3, 6), (F, 4, 9)], eyes=[(1, 2, -2), (30, -16, -2), (54, 2, 5)], brow=[(1, 0.), (60, -.5)], blinks=[35, 57], outfit="cloak_cap", seed=3); e = h.eye_at(1)
    H.ride(c, [H.one("w_helm", horse=3, coat=3)], F, origin=(x - 4.1, y + 3.4), heading=-62, acts=(("stand", 3), "turn_away_r", "walk"), ground=g, lod=0, glow=0., name="leaver"); H.ride(c, [H.one("w_cloak", horse=1, coat=0, phase=20)], F, origin=(x - 7.8, y + 5.0), heading=-62, acts=("stand",), ground=g, lod=1, glow=0., name="stays")
    only(C.lamp(c, e + V((-.15, -2.0, .45)), e, 34, .35, (1., .66, .50), True), h.ob); only(C.lamp(c, e + V((-1.6, .3, .5)), e, 14, .5, (1., .60, .42), False), h.ob); only(C.lamp(c, e + V((1.1, -1.4, .3)), e, 6, .5, (.62, .68, 1.), False), h.ob); q = s.finish(); cam_move([(1, e + V((1.15, -2.55, -.10)), e + V((-.36, 0, -.05))), (F, e + V((1.02, -2.30, -.10)), e + V((-.32, 0, -.05)))], 58); return q


# ------------------------------------------------------------------ several jobs in one queue slot
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "many":                      # many <log> s14:1,50,109[:time30][:low] ...   one build per shot, fresh modules for each
        import runpy, time, traceback
        fh = open(a[1], "w", encoding="utf-8"); os.dup2(fh.fileno(), 1); os.dup2(fh.fileno(), 2)
        for q in a[2:]:
            sid, *fr = q.split(":")
            for k in [k for k in sys.modules if k in ("kit", "shotlib") or k.startswith("build_")]: del sys.modules[k]
            bpy.app.handlers.frame_change_post.clear(); print("=====", q, time.strftime("%H:%M:%S"), flush=True)
            try:
                runpy.run_path(os.path.abspath(__file__), run_name="cast_shots"); SL = sys.modules["shotlib"]; K = sys.modules["kit"]; d = SL.SHOTS[sid]; F = d["frames"]; K.reset(); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, F; t = time.time(); exp = d["fn"](K.collection("shot"), F); SL._eevee(); print(f"BUILD {sid} {time.time() - t:.1f}s", flush=True)
                def go(f, path, w, h, n): sc.frame_set(f); K.render(os.path.join("..", path), w, h, n, exp)
                for x in fr:
                    if x.startswith("time"): f = int(x[4:]); go(f, f"review/shots/{sid}_1080", 1920, 1080, 12); go(f + 1, f"review/shots/{sid}_1080b", 1920, 1080, 12)
                    elif x == "low":
                        o = os.path.join(K.EP, "out", "low", sid); os.makedirs(o, exist_ok=True)
                        for k, f in enumerate(range(1, F + 1, 2), 1): go(f, f"out/low/{sid}/{k:04d}", 480, 270, 6)
                    else: [go(f, f"review/shots/{sid}_{f:04d}", 960, 540, 12) for f in map(int, x.split(","))]
            except Exception: traceback.print_exc(); print("FAILED", q, flush=True)
    else: main()
