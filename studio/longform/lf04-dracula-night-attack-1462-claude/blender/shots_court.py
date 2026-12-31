"""LF04 court rows: s05 s07 s08 s11 s12 s16 s17 s22 s65 s67. Owner: court agent. Use: see shotlib.py. Sets: build_court.py."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import random
import numpy as np
import build_court as B                                         # before any princeling is made: it sets the boys' proportions
import build_cast as K
import build_cavalry as H

BIG, SMALL = .93, .53                                          # x of the two boys: the middle of the light strip at y 8.2 lies at x .72


def pose(name, fn):
    """A new looping pose for the people of build_cast."""
    K.POSES[name] = fn; S.FRAMES[name] = K.LOOP
    for k in S.ONLY:
        if name not in S.ONLY[k]: S.ONLY[k] = tuple(S.ONLY[k]) + (name,)


def folk(kind, specs):
    """A new kind of people for the middle distance."""
    K.FOLK[kind] = specs; S.KINDS[kind] = len(specs); S.ONLY[kind] = tuple(S.ONLY["villager"]); S.PALETTE[kind] = [s["dye"] for s in specs]


def riders(c, F, men, acts=("stand",), name="riders", ground=None, path=None):
    """men: (kit, x, y, heading, coat, horse[, own acts])."""
    L = []
    for i, (v, x, y, h, coat, horse, *a) in enumerate(men):
        m = H.one(v, x=x, y=y, coat=coat, horse=horse, phase=(i * 23) % 60, k=(.97, 1., 1.03)[i % 3]); m["heading"] = h
        if a: m["acts"] = a[0]
        L.append(m)
    return H.ride(c, L, F, acts=acts, name=name, ground=ground, path=path)


def walk_to(ob, keys):
    """Key an object made at the world origin's own place: keys [(frame, dx, dy, dz)], eased."""
    for f in range(keys[0][0], keys[-1][0] + 1):
        p, q = next(z for z in zip(keys, keys[1:]) if f <= z[1][0]); u = (f - p[0]) / (q[0] - p[0]); ob.location = [a + (b - a) * u for a, b in zip(p[1:], q[1:])]; ob.keyframe_insert("location", frame=f)


# ------------------------------------------------------------------ s05, s07: the gate
def steady_gate(c):
    """The gate with its big arch stones 1.5 cm in front of the wall of the opening: in the same plane the two flickered (Reyan, 2026-12-28). Here and not in build_court.py, so that no other court shot changes."""
    old = B.voussoirs; B.voussoirs = lambda M, w, sp, ap, *a, **k: old(M, w - .03, sp, ap - .02, *a, **k) if w > 2 else old(M, w, sp, ap, *a, **k)
    try: return B.gate(c)
    finally: B.voussoirs = old


@shot("s05a", row="s05", at=0, frames=71)
def s05a(c, F):
    """Dark paving; the gate opens out of sight, light runs over the stones and two small shadows come in with it."""
    st = steady_gate(c); B.swing(st, [(1, .30), (44, 1.), (F, 1.)]); K.hand_in_hand(c, (BIG - .3, 4.3, 0), 90, clip="lead"); B.air()
    cam_move([(1, (1.9, 16.2, 2.5), (1.55, 9.0, .15)), (F, (1.5, 15.6, 2.2), (1.55, 8.8, .20))], 33); return st["exp"]


@shot("s05b", row="s05", at=71, frames=115)
def s05b(c, F):
    st = steady_gate(c); K.hand_in_hand(c, (BIG, 5.0, 0), 90, clip="lead"); B.air()
    cam_move([(1, (3.9, 25.4, 1.2), (-.4, 0, 6.3)), (F, (3.3, 23.4, 1.1), (-.2, 0, 5.6))], 25); return st["exp"]


@shot("s07a", row="s07", at=0, frames=96)
def s07a(c, F):
    """From outside, behind them: two small backs before the huge arch, the hazy court and one more dark arch beyond."""
    st = steady_gate(c); B.far_court(c); K.spawn(c, "princeling", "still", (.45, -3.2, 0), heading=92, variant=0); K.spawn(c, "princeling", "still", (-.10, -3.3, 0), heading=86, variant=1, phase=30); B.air()
    cam_move([(1, (-2.6, -15.5, 1.0), (.3, 0, 3.2)), (F, (-2.1, -14.2, 1.0), (.3, 0, 3.0))], 32); return st["exp"] - .55


@shot("s07b", row="s07", at=96, frames=151)
def s07b(c, F):
    """The two of them against the light, near-black shapes. At "a small child" the bigger one takes the smaller one's hand."""
    B.RINGS = False; st = steady_gate(c); a = K.timeline("s07_big", F, [(0, "still"), (96, "stand_big", 26)]); b = K.timeline("s07_small", F, [(0, "still"), (100, "stand_small", 24)])
    K.spawn(c, "princeling", a, (BIG, 8.2, 0), heading=90, variant=0); K.spawn(c, "princeling", b, (SMALL, 8.2, 0), heading=90, variant=1); shade = B.plain("silhouette", (.010, .008, .007), 1., 0., bump=0.)
    for me in bpy.data.meshes:
        if "princeling" in me.name:
            for i in range(len(me.materials)): me.materials[i] = shade
    B.air(); cam_move([(1, (-1.2, 17.0, .92), (1.02, 8.2, .98)), (F, (-.75, 16.0, .88), (1.04, 8.2, .94))], 74); return st["exp"] - .80


@shot("s07c", row="s07", at=247, frames=153)
def s07c(c, F):
    """The gate closes; the strip of light narrows over them until it is gone (the last crack at "for it")."""
    st = steady_gate(c); B.swing(st, [(1, 1.), (12, .97), (138, 0.), (F, 0.)]); K.hand_in_hand(c, (BIG, 8.2, 0), 90, clip="stand_pair"); B.air()
    cam_move([(1, (2.7, 21.6, 1.35), (.1, 0, 4.6)), (F, (2.3, 19.4, 1.25), (.25, 0, 3.7))], 28); return st["exp"]


# ------------------------------------------------------------------ s08: the carved screen
@shot("s08a", row="s08", at=0, frames=133)
def s08a(c, F):
    st = B.corridor(c); K.spawn(c, "princeling", "still", (.36, 12.5, 0), heading=92, variant=0); B.air()
    cam_move([(1, (-.80, 3.95, 1.0), (.10, 14, 1.78)), (F, (-.62, 5.3, 1.02), (.14, 14, 1.66))], 27); return st["exp"]


@shot("s08b", row="s08", at=133, frames=90)
def s08b(c, F):
    """Close behind him. In the lit room somebody in a long robe passes: we never see who."""
    st = B.corridor(c); K.spawn(c, "princeling", "still", (.36, 12.75, 0), heading=96, variant=0); K.spawn(c, "envoy", "walk", (-2.0, 18.2, 0), heading=0, variant=0); B.air()
    cam_move([(1, (1.05, 9.5, .95), (.10, 14, 1.42)), (F, (.80, 9.9, 1.02), (.12, 14, 1.46))], 38); return st["exp"] - .15


@shot("s08c", row="s08", at=223, frames=104)
def s08c(c, F):
    """The stars of the screen on the floor, and one long small shadow alone among them."""
    st = B.corridor(c); K.spawn(c, "princeling", "still", (.30, 12.6, 0), heading=90, variant=0); M = B.G(12); M.box(-8, 10, 14.6, 26, -.06, -.03, 0, bottom=True); M.make("room_floor", [B.emit("room_floor", (1., .42, .12), .9)], c); B.air()
    cam_move([(1, (-1.25, 6.3, 2.35), (.10, 11.2, .48)), (F, (-.95, 5.8, 2.50), (.08, 11.1, .48))], 32); return st["exp"] + .1


# ------------------------------------------------------------------ s11: the hall, old lords out, new men in
def sit_low(P, c):
    K.sit_table(P, c); P["cro"] = P["cro"] + K.V(0, 7, 0); P["hro"] = K.V(1.5 * math.sin(c.a), 27, 0)
pose("sit_low", sit_low)
folk("newman", [K.P_("guard", ((.060, .058, .050), (.05, .04, .03)), ("shorthair", "furrim"), skirt=.70), K.P_("prisoner", ((.085, .040, .026), (.05, .04, .03)), ("shorthair", "stache", "furrim"), bulk=.96, skirt=.70), K.P_("guard", ((.030, .042, .060), (.05, .04, .03)), ("feltcap", "furrim"), bulk=.95, skirt=.70)])


@shot("s11a", row="s11", at=0, frames=70)
def s11a(c, F):
    st = B.hall(c, "shaft"); K.spawn(c, "vlad_far", "still", (-.25, 2.9, 0), heading=90, variant=1); B.air()
    cam_move([(1, (1.0, .35, 1.75), (-.25, 9, 1.30)), (F, (.78, .75, 1.72), (-.25, 9, 1.25))], 29); return st["exp"]


@shot("s11b", row="s11", at=70, frames=80)
def s11b(c, F):
    """The old lords' chairs, empty."""
    st = B.hall(c, "shaft"); B.air(); cam_move([(1, (3.0, 5.4, 1.75), (-.6, 9.7, .90)), (F, (2.7, 6.0, 1.62), (-.6, 9.8, .90))], 33); return st["exp"]


@shot("s11c", row="s11", at=150, frames=58)
def s11c(c, F):
    """The new men in the same chairs. Nobody looks up."""
    st = B.hall(c, "shaft"); [K.spawn(c, "newman", "sit_low", (x, y, z), heading=h, variant=i % 3, phase=(i * 29) % 96) for i, (x, y, z, h) in enumerate(st["chairs"])]; B.air()
    cam_move([(1, (2.05, 13.6, 1.72), (-.75, 8.6, .98)), (F, (1.85, 13.1, 1.62), (-.75, 8.6, .98))], 42); return st["exp"]


# ------------------------------------------------------------------ s12: Radu at the window
@shot("s12a", row="s12", at=0, frames=134)
def s12a(c, F):
    st = B.window(c); K.radu_back(c, st["radu"], 96); B.air(); cam_move([(1, (-1.35, -6.75, 1.85), (.08, 0, 1.74)), (F, (-1.0, -5.9, 1.78), (.14, 0, 1.68))], 30); return st["exp"]


@shot("s12b", row="s12", at=134, frames=69)
def s12b(c, F):
    """Past his shoulder into the garden."""
    st = B.window(c); K.radu_back(c, (.52, -1.0, 0), 97); B.air(); cam_move([(1, (-.05, -3.25, 1.66), (.02, 6, .95)), (F, (.03, -3.12, 1.63), (.06, 6, .92))], 48); return st["exp"] + .1


@shot("s12c", row="s12", at=203, frames=102)
def s12c(c, F):
    """Low, from the carpet: the sun on the floor, the man who stayed."""
    st = B.window(c); K.radu_back(c, (.25, -1.35, 0), 88); B.air(); cam_move([(1, (1.95, -6.3, .62), (-.25, 0, 1.55)), (F, (1.45, -6.5, .66), (-.15, 0, 1.55))], 27); return st["exp"] - .05


# ------------------------------------------------------------------ s16: the ice
VLAD = [("vlad_plain", -6.6, 0, 0, 0, 2), ("w_spear", -8.9, 2.5, -4, 1, 0), ("w_plain", -8.7, -2.3, 3, 2, 3), ("w_spear", -11.2, .7, 0, 4, 1), ("w_helm", -11.8, 4.3, -5, 6, 5), ("w_plain", -13.2, -1.6, 2, 7, 6), ("w_spear", -14.2, 2.7, 0, 0, 2)]
HAMZA = ("o_helm", 6.6, 0, 180, 12, 4)
OTTO = [HAMZA, ("o_lance", 8.9, 2.5, 184, 9, 0), ("o_plain", 8.7, -2.3, 177, 10, 1), ("o_banner", 11.2, .8, 180, 8, 3), ("o_lance", 11.8, 4.3, 185, 11, 5), ("o_plain", 13.2, -1.6, 178, 9, 7), ("o_lance", 14.2, 2.8, 180, 10, 6)]


@shot("s16a", row="s16", at=0, frames=161)
def s16a(c, F):
    """Hamza's party rides in from the right and stops across the ice from Vlad's."""
    st = B.river(c); riders(c, F, VLAD, name="vlad"); n = 104; go = n * 1.5 / 30 + 1.1
    riders(c, F, [(v, x + go + .15 * i, y, 180, a, b, (("walk", n + 3 * i), "halt", "stand")) for i, (v, x, y, h, a, b) in enumerate(OTTO)], name="hamza"); B.air()
    cam_move([(1, (-1.6, -36, 1.7), (.8, 0, 3.0)), (F, (-.4, -32.5, 1.5), (.3, 0, 2.8))], 44); return st["exp"]


@shot("s16b", row="s16", at=161, frames=130)
def s16b(c, F):
    """Over the shoulders of Vlad's men: Hamza as Vlad tells it."""
    st = B.river(c); riders(c, F, VLAD, name="vlad"); riders(c, F, OTTO, name="hamza"); B.air()
    cam_move([(1, (-15.6, -5.2, 2.9), (4.5, 1.0, 1.7)), (F, (-14.6, -5.7, 2.7), (5., 1.0, 1.7))], 46); return st["exp"] + .15


@shot("s16c", row="s16", at=291, frames=77)
def s16c(c, F):
    """The same ice from the other side: Vlad as the Ottoman writers tell it."""
    st = B.river(c); riders(c, F, VLAD, name="vlad"); riders(c, F, OTTO, name="hamza"); B.air()
    cam_move([(1, (17.4, -6.6, 1.25), (-4.5, .8, 1.9)), (F, (16.7, -7.0, 1.2), (-5., .8, 1.9))], 62); return st["exp"] + .15


# ------------------------------------------------------------------ s17: Hamza caught, Giurgiu, the red cloth
@shot("s17a", row="s17", at=0, frames=78)
def s17a(c, F):
    """From above: a ring of riders closes round one man in red."""
    st = B.river(c); ring = []
    for i in range(9):
        a = math.radians(20 + 40 * i); R0 = 5.6 + .5 * (i % 2); go = 45 * 1.5 / 30 + 1.1; x, y = (R0 + go) * math.cos(a), (R0 + go) * math.sin(a); ring.append((("w_spear", "w_plain", "w_helm")[i % 3], x, y, math.degrees(a) + 180, i % 8, i % 7, (("walk", 45), "halt", "stand")))
    riders(c, F, [("o_helm", 0, 0, 200, 12, 4)], name="hamza"); riders(c, F, ring, name="ring"); B.air()
    cam_move([(1, (4.5, -17.5, 9.8), (0, .6, .8)), (F, (3.4, -16.0, 9.2), (0, .5, .9))], 38); return st["exp"]


def torch_pair(c, pts, cam, lights=2, power=260): T.torches(c, pts, cam, size=.55, lights=lights, power=power, reach=16.)
import shotlib as T


@shot("s17b", row="s17", at=78, frames=113)
def s17b(c, F):
    """Outside, night: a mixed party rides up to the shut gate."""
    st = B.giurgiu(c, 0., fire=0., F=F); g = lambda x, y: .12 * B.noise.fractal(V((x * .2, y * .2, 0)), 1., 2., 3) - .02 * max(0, -y - 20)
    riders(c, F, [("w_cloak", .7, -14.5, 90, 0, 2), ("o_lance", -.9, -15.6, 90, 9, 0), ("o_plain", .9, -18.4, 90, 10, 4), ("w_plain", -.8, -19.6, 91, 2, 3), ("o_plain", .8, -22.4, 90, 8, 1), ("w_torch", -1.0, -23.4, 90, 6, 5)], acts=("walk",), ground=g)
    torch_pair(c, [(-2.7, -3.25, 3.0), (2.7, -3.25, 3.0)], (-6.5, -29, 2.6), power=900); B.sun(230, 40, (.50, .64, 1.), .30, shadow=False, name="snow_light"); B.air()
    for o in bpy.data.objects:                                 # cost: the fire inside the wall is off, only the torch in the rider's hand throws shadows
        if o.type == "LIGHT" and o.name.startswith("fire_"): o.hide_render = True
        elif o.type == "LIGHT" and o.name.startswith("torch") and o.location.y > -4: o.data.use_shadow = False
    cam_move([(1, (-6.8, -31, 2.5), (.6, -3, 3.7)), (F, (-5.6, -28.6, 2.2), (.5, -3, 3.4))], 34); return st["exp"] + .1


@shot("s17c", row="s17", at=191, frames=100)
def s17c(c, F):
    """Inside: "The gates opened": the leaves are moving from the first frames and the riders trot through into the yard."""
    st = B.giurgiu(c, 0., fire=0., F=F); B.swing(st, [(1, .02), (46, 1.), (F, 1.)])
    riders(c, F, [("o_lance", -.75, -5.7, 90, 9, 0), ("w_cloak", .75, -7.0, 90, 0, 2), ("o_plain", -.6, -9.6, 90, 10, 4), ("w_plain", .7, -11.0, 90, 2, 3)], acts=("trot",))
    B.lamp("POINT", (0, -1.3, 2.9), (1., .50, .20), 80, size=.3, shadow=False, reach=9., name="gate_fill"); B.air(); cam_move([(1, (-4.0, 16.6, 1.7), (.3, 0, 2.6)), (F, (-3.5, 15.6, 1.6), (.2, 0, 2.2))], 34); return st["exp"]


@shot("s17d", row="s17", at=291, frames=106)
def s17d(c, F):
    """The place burns out of frame: moving orange light, smoke, sparks. The last rider turns and leaves by the open gate."""
    st = B.giurgiu(c, 1., fire="out", F=F, face=(-6.4, 20, 2.2))
    H.ride(c, [H.one("w_cloak", x=0, y=0, coat=0, horse=2)], F + 72, heading=90, origin=(-2.4, 5.9), acts=(("stand", 8), "turn_away_r", "walk"), start=-70, name="last"); B.air()
    cam_move([(1, (-6.9, 20.4, 2.3), (1.3, 0, 3.6)), (F, (-6.0, 19.0, 2.1), (1.1, 0, 3.3))], 29); return st["exp"]


@shot("s17e", row="s17", at=397, frames=125)
def s17e(c, F):
    """Only the empty saddle and the red cloth. Held."""
    st = B.river(c); B.relics(c); B.air(); cam_move([(1, (-2.75, -3.7, 1.15), (.0, .5, .36)), (F, (-2.35, -3.15, 1.0), (.0, .5, .32))], 42); return st["exp"] - .2


# ------------------------------------------------------------------ s22: the courier
def courier(c, st, F, y): return H.ride(c, [H.one("w_cloak", horse=1)], F, path=[st["road"](v)[:2] for v in range(y, y + 90, 3)], acts=("trot",), ground=st["ground"])


@shot("s22a", row="s22", at=0, frames=104)
def s22a(c, F):
    """Beside the road: the courier trots across the picture, loose snow blows past him."""
    st = B.snow_road(c); courier(c, st, F, 44); g = st["ground"]; x, y, z = st["road"](52); cx, cy = x + 15.5, 37.
    o = B.snowfall(c, (x - 14, x + 32, 48, 66, z - .3, z + 1.9), 2400, .25, .019, 0., (.88, .86, .88), .12, seed=5); o.driver_remove("location", 0); o.location.x = 0; o.keyframe_insert("location", index=0, frame=1); o.location.x = -5.2 * F / 30; o.keyframe_insert("location", index=0, frame=F)
    for l in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves: [setattr(k, "interpolation", "LINEAR") for k in l.keyframe_points]
    B.air(); e = st["road"](57); cam_move([(1, (cx, cy, g(cx, cy) + 2.0), (st["road"](50)[0] + .5, 50, z + 2.6)), (F, (cx - .8, cy + .8, g(cx, cy) + 1.9), (e[0], 57, e[2] + 2.6))], 42); c_ = bpy.context.scene.camera.data; c_.clip_start = 4.; return st["exp"]


@shot("s22b", row="s22", at=104, frames=94)
def s22b(c, F):
    """Low behind him, the mountains filling the sky."""
    st = B.snow_road(c); courier(c, st, F, 58); x, y, z = st["road"](46); B.air()
    cam_move([(1, (x + 3.6, 45, z + 1.5), (st["road"](70)[0] + .6, 70, z + 3.6)), (F, (x + 3.0, 50, z + 1.6), (st["road"](80)[0] + .6, 80, z + 4.6))], 52); return st["exp"] + .1


# ------------------------------------------------------------------ s65: the prisoner's window, the winter road
@shot("s65a", row="s65", at=0, frames=124)
def s65a(c, F):
    st = B.cell(c); B.seasons(st, [(1, 0.), (14, 0.), (62, 1.), (72, 1.), (116, 0.), (F, 0.)]); B.air()
    cam_move([(1, (-1.05, -3.25, 1.42), (.06, .4, 2.02)), (F, (-.75, -2.75, 1.50), (.05, .4, 2.05))], 37); return st["exp"]


@shot("s65b", row="s65", at=124, frames=73)
def s65b(c, F):
    """He rides back to his throne: one rider on a winter road."""
    st = B.snow_road(c, "storm"); H.ride(c, [H.one("vlad_plain", horse=2)], F, path=[st["road"](v)[:2] for v in range(17, 77, 3)], acts=("walk",), ground=st["ground"]); B.air()
    cam_move([(1, (-2.6, 5., 1.75), (4.4, 24, 2.4)), (F, (-2.0, 6.2, 1.7), (4.2, 24, 2.3))], 38); return st["exp"]


BIT = (1.90, 0., 1.45)                                         # the bit of the standing horse: metres ahead of its middle, to its left, above the ground
def take_rein(P, c, z=1.36):
    """Left fist on the rein at the bit, right arm hanging."""
    K.stand(P, c); P["hro"] = P["hro"] + K.V(0, 8, 0); P.update(hL=K.V(.52, .27, z), eL=K.V(-.4, .8, -.5), mL=.9, dL=K.V(.9, 0, .3), nL=K.V(0, -1, 0), gL=K.GRIPS["fist"].copy())
pose("take_rein", take_rein)


@shot("s65c", row="s65", at=197, frames=82)
def s65c(c, F):
    """The horse comes back alone; then a man steps in from the right and takes its rein."""
    st = B.snow_road(c, "storm"); g = st["ground"]; x, y, z = st["road"](27); h = st["heading"](27) + 180; a = math.radians(h); u, l = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    rd = H.ride(c, [H.one("saddle", x=0, horse=2)], F, heading=h, origin=(x, y), acts=(("walk", 26), "halt", "stand"), ground=g, name="alone"); p = V((*rd.at(0, F)[:2], 0)); fwd, side, up = BIT
    bpy.context.scene.frame_set(F); P = [V(q) - p for q in np.concatenate(H._pts("alone"))]; P = [(q.dot(u), q.dot(l), q.z - g(p.x, p.y)) for q in P]; top = max(q[0] for q in P); P = [q for q in P if q[0] > top - .22 and q[2] > .9]      # the muzzle, measured
    fwd, side, up = top - .22, sum(q[1] for q in P) / len(P), sum(q[2] for q in P) / len(P) - .09; print("BIT", round(fwd, 3), round(side, 3), round(up, 3)); bpy.context.scene.frame_set(1)
    m = p + u * (fwd + .52) + l * (side + .27); gm = g(m.x, m.y); K.POSES["take_rein"] = lambda P, c_: take_rein(P, c_, up + g(p.x, p.y) - gm)
    clip = K.timeline("s65_take", F, [(0, "walk"), (62, "take_rein", 15)]); o = K.spawn(c, "villager", clip, (m.x, m.y, gm), heading=h + 180, variant=7, travel=False); far = 2.06
    walk_to(o, [(f, *(u * d)[:2], g(*(m + u * d)[:2]) - gm) for f, d in [(q, max(0., far - .95 / 30 * (q - 1))) for q in range(1, 66, 6)]] + [(67, 0., 0., 0.), (F, 0., 0., 0.)]); B.air()
    q = p + u * 1.15; cam_move([(1, q + u * 4.3 - l * 6.0 + V((0, 0, z + 1.45)), q + V((0, 0, z + 1.2))), (F, q + u * 3.8 - l * 5.5 + V((0, 0, z + 1.4)), q + V((0, 0, z + 1.2)))], 45); bpy.context.scene.camera.data.clip_start = 3.6     # no flake close to the lens
    return st["exp"]


# ------------------------------------------------------------------ s67: the brother in the prince's chair
@shot("s67", row="s67", at=0, frames=123)
def s67(c, F):
    st = B.hall(c, "dawn"); st["end_wall"].hide_render = True; x, y, z = st["prince"]; K.spawn(c, "radu", "sit", (x, y, z), heading=-90); B.air()
    cam_move([(1, (2.0, 23.5, 1.95), (-.45, 18.6, 1.28)), (F, (1.65, 23.0, 1.88), (-.35, 18.6, 1.30))], 38); return st["exp"] + .35


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "many":                                         # many still|low s05a:1,60 s05b:115 ... : several shots in one Blender, each with fresh modules
        import runpy, traceback
        for q in a[2:]:
            if "=" in q: a[1], q = q.split("=")                   # "low=s05a" changes the mode from here on
            sid, _, fr = q.partition(":")
            for k in [k for k in sys.modules if k in ("kit", "shotlib") or k.startswith("build_")]: del sys.modules[k]
            sys.argv = sys.argv[:sys.argv.index("--") + 1] + [a[1], sid] + ([fr] if fr else [])
            try: runpy.run_path(os.path.abspath(__file__), run_name="__main__")
            except Exception: traceback.print_exc(); print("FAILED", sid)
    else:
        if a[0] == "seq":                                      # neighbouring frames at full size, to look for shimmer: out/seq/
            a[0] = sys.argv[sys.argv.index("--") + 1] = "still"; R1 = kit.render; kit.render = lambda p, w, h, n, *x, **k: R1(p.replace("review/shots", "out/seq"), 1920, 1080, 12, *x, **k)
        if a[0] == "time": R0 = kit.render; kit.render = lambda *x, **k: (R0(*x, **k), R0(*x, **k))[1]       # the second render is the true cost: the first one compiles shaders
        main()
