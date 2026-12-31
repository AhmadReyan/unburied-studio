"""LF04 land rows: s23 s25 s27 s28 s29 s30 s49 s51 s52 s54 s55 s58. Sets and helpers: build_land.py. Notes: review/notes_land.md."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import random
import numpy as np
import build_land as L
import build_cavalry as H
import build_cast as C
from mathutils import Matrix
L.wet_eevee(); L.cast_poses(); L.field_dress()
FAM = L.FAMILY


def on(g): return lambda x, y, z=0.: (x, y, float(g(x, y)) + z)
def folk(c, g, v, x, y, h, pose="wait", ph=None, lod=0): return C.spawn(c, "villager", pose, on(g)(x, y), h, (hash((v, x, y)) % 90) if ph is None else ph, v, ground=g if pose in C.WALKS else None, lod=lod)


# ------------------------------------------------------------------ s23 the pass, then the feet
@shot("s23a", row="s23", at=0, frames=90)
def s23a(c, F):
    s = L.mountain_pass(c, F); g = s.ground; e = s.finish()
    cam_move([(1, (-.8, -9, float(g(-.8, -9)) + 2.3), (1.0, 60, 14.0)), (F, (-.3, -3.5, float(g(-.3, -3.5)) + 2.0), (1.8, 60, 13.2))], 27); return e


@shot("s23b", row="s23", at=90, frames=76)
def s23b(c, F):
    s = L.feet(c, F); e = s.finish(); cam_move([(1, (.45, -2.7, .25), (.15, 5., .23)), (F, (.75, -2.6, .22), (.55, 5., .22))], 112); return e


# ------------------------------------------------------------------ s25 the crossing
@shot("s25a", row="s25", at=0, frames=109)
def s25a(c, F):
    """Beside one boat: men low, oars lifted, a thin cold rim. Everything drifts with the current."""
    s = L.river(c, F, 60, (), spots=[(-3.2, 11.), (8.5, 19), (-14, 23), (22, 29)]); e = s.finish() + .35; d = L.DRIFT * F / 30
    cam_move([(1, (-1.5, 0, 2.3), (-1.0, 13, 1.0)), (F, (-1.0 + d, 1.2, 2.0), (.2 + d, 13, 1.0))], 38); return e


@shot("s25b", row="s25", at=109, frames=78)
def s25b(c, F):
    s = L.river(c, F, 80, ()); e = s.finish(); cam_move([(1, (0, -4, 8.5), (3, 90, -2)), (F, (2.5, -1, 7.6), (5, 90, -2))], 32); return e


def landing(c, F, first, every):
    s = L.river(c, F, 24, (), bank=60., spots=[(-9, 58.5), (4, 59.), (16, 58.2), (29, 59.2), (42, 58.4)]); g = s.ground; r = random.Random(8)
    for o in s.at["boats"][:5]: o.driver_remove("location"); o.driver_remove("rotation_euler"); o.rotation_euler = (0, .03, 1.35 + r.uniform(-.2, .2)); o.location.z = .02
    s.air.update(sun=(-58, 24, 4.4, (.30, .56, 1.), 2), exp=2.0); L.shields(c, -2, 46, 83, F, first, every, g)
    for i in range(18): x = -1 + i * 2.6 + r.uniform(-.4, .4); y = 80.6 + r.uniform(-.5, .4); S.spawn(c, ("janissary", "azap")[i % 2], "kneel" if i % 3 else "idle", on(g)(x, y), 90 + r.gauss(0, 14), r.randrange(70), i % 3, lod=0 if x < 9 else 1)
    for i in range(12): S.spawn(c, ("azap", "janissary")[i % 2], "trudge", (2 + i * 3.2 + r.uniform(-1, 1), 70.5 + r.uniform(-1.4, 2.5), 0), 90 + r.gauss(0, 10), r.randrange(32), i % 3, ground=g, lod=1)
    return s


@shot("s25c", row="s25", at=187, frames=102)
def s25c(c, F):
    """On the far bank: shields swing up one after another, men get down behind them."""
    s = landing(c, F, 20, 7); g = s.ground; e = s.finish(); cam_move([(1, (-7.5, 75.5, float(g(-7.5, 75.5)) + 1.9), (16, 82.5, 3.7)), (F, (-5.4, 75.8, float(g(-5.4, 75.8)) + 1.75), (17, 82.3, 3.6))], 34); return e


@shot("s25d", row="s25", at=289, frames=137)
def s25d(c, F):
    """From the last boats: two gun shots on the dark bank, at different places, each with its streak on the water and its own lit smoke."""
    s = L.river(c, F, 34, (6, 62), bank=190., spots=[(-9, 24), (13, 33), (-24, 45)], cam=(0, 0, 3.2)); L.shields(c, -30, 30, 203, F, 1, 1, s.ground, up=False); e = s.finish()
    cam_move([(1, (0, 0, 3.4), (-4, 90, 3.0)), (F, (3.0, 5, 3.0), (3.0, 95, 3.0))], 40); return e


# ------------------------------------------------------------------ s27 the country is emptied
CAM_V = ((-3.6, -11.5, 1.75), (.8, 5.5, 1.75), 30)            # the same place for s27a and s30a
@shot("s27a", row="s27", at=0, frames=68)
def s27a(c, F):
    s = L.village(c, F); g = s.ground
    for n, x, y, h, p in (("old", -.7, 1.0, 235, "wait"), ("mother", -5.8, 5.2, -20, "talk"), ("father", -2.6, 5.8, 190, "talk"), ("girl", .9, 6.6, 215, "still"), ("grandmother", 3.4, 7.2, 200, "wait"), ("boy", .4, 6.4, 220, "still")): folk(c, g, FAM[n], x, y, h, p)
    L.cow(c, on(g)(3.6, 4.4), 205, "stand", F); e = s.finish(); (a, b, l) = CAM_V; cam_move([(1, a, b), (F, (-3.1, -10.6, 1.72), b)], l); return e


@shot("s27b", row="s27", at=68, frames=93)
def s27b(c, F):
    """The loaded cart comes out through the gate behind two oxen, the old man walks ahead."""
    s = L.village(c, F); g = s.ground; k0 = s.at["cart"].root; k0.location = (0, 0, -50); L.ox_cart(c, F, (0, 4.6), 270, .80, g)
    folk(c, g, FAM["old"], 1.0, -.9, 266, "lead", 6); folk(c, g, FAM["father"], -1.35, 3.9, 270, "walk", 20); folk(c, g, FAM["grandmother"], 3.6, 5.6, 250, "still"); e = s.finish()
    cam_move([(1, (-4.6, -7.2, 1.45), (.2, 1.8, 1.35)), (F, (-4.0, -8.2, 1.35), (.0, -.4, 1.3))], 32); return e


@shot("s27c", row="s27", at=161, frames=81)
def s27c(c, F):
    """Women and children walk up towards the mountains, seen from behind."""
    s = L.track(c, F, burnt=False); g = s.ground; r = random.Random(4)
    pair = lambda x, y, h, a, b, ph: (folk(c, g, a, x, y, h, "lead", ph), folk(c, g, b, x - math.sin(math.radians(h)) * .42, y + math.cos(math.radians(h)) * .42, h, "led", int(ph * .75)))
    pair(-.6, 9.4, 98, 1, 6, 4); pair(-2.3, 13.2, 103, 4, 5, 19); folk(c, g, 1, -1.2, 16.4, 100, "walk", 11); pair(-3.0, 19.0, 107, 1, 5, 27)
    for i in range(16): y = 23 + i * 2.5 + r.uniform(-.7, .7); x = float(np.interp(y, [20, 42, 70], [-3, -9, -10])) + r.uniform(-1.1, 1.1); v = r.choice((1, 4, 6)); folk(c, g, v, x, y, 104, "walk", r.randrange(36), 1)
    e = s.finish(); cam_move([(1, (1.6, 1.2, float(g(1.6, 1.2)) + 1.75), (-2.6, 34, 1.6)), (F, (1.0, 2.6, float(g(1., 2.6)) + 1.7), (-2.6, 34, 2.4))], 34); return e


@shot("s27d", row="s27", at=242, frames=67)
def s27d(c, F):
    """What cannot go with them burns: a haystack inside the fence, black smoke; sacks on the cart in front."""
    s = L.village(c, F); g = s.ground; s.air.update(hor=(.46, .44, .40), exp=.2); z = float(g(-11, 7)); k = s.at["cart"].root; k.location = on(g)(-6.2, 1.6, .02); k.rotation_euler.z = math.radians(8)
    cam = (-6.6, -4.6, 1.7); s.at["stacks"][0].data.materials[0] = L.burning_hay()
    torches(c, [(-11 + a, 7 + b, z + h) for a, b, h in ((-.62, .45, 2.45), (-.25, .40, 2.85), (.20, .42, 2.95), (.62, .48, 2.40), (.90, .50, 1.95))], cam, .48, 3, 150., 12.)
    e_ = next(x for x in bpy.data.materials["flame"].node_tree.nodes if x.type == "EMISSION"); e_.inputs[0].default_value = (1., .27, .03, 1); e_.inputs[1].default_value = 2.4
    [setattr(l, "use_shadow", False) for l in bpy.data.lights if l.name.startswith("torch")]          # only the sun casts shadows; three more lamps overfill the shadow memory
    L.plume(c, (-11.0, 7.75, z + 2.5), cam); L.sparks(c, F, (-11, 6.6, z + 2.9))
    folk(c, g, FAM["uncle"], -8.7, 4.9, 140, "still"); folk(c, g, FAM["son"], -13.6, 4.2, 48, "still"); e = s.finish(); cam_move([(1, cam, (-9.0, 6, 2.6)), (F, (-7.3, -4.3, 1.7), (-9.4, 6, 2.8))], 33); return e


# ------------------------------------------------------------------ s28 nothing left; the army on the burnt plain. Words on the left
@shot("s28", row="s28", at=0, frames=203)
def s28(c, F):
    burnt = lambda x, y: L.sm(np.asarray(x) - (0 + .09 * np.asarray(y) + 5 * L.fbm(np.asarray(y) / 38, 3., 5, 3)), 4, -4) * L.sm(np.asarray(y), 400, 300)
    s = L.plain(c, F, "noon", False, burnt); s.air.update(mirage=.45, rho=1 / 6000, low=1 / 5000, hor=(.70, .72, .69), exp=-.2); cam = (0, -8, 11.5); path = [(170, 900), (70, 640), (122, 470), (50, 330), (66, 235), (24, 160), (20, 108), (27, 74), (52, 40)]
    h = L.river_of_men(c, path, F, s.ground, cam, width=6.5, dens=.66, grow=.002); L.dust_over(c, h, F, cam, (.80, .69, .50), .66, near=60, size=10, every=58.); e = s.finish()
    cam_move([(1, cam, (9.5, 130, 3)), (F, (1.2, -2, 10.6), (10.5, 130, 3.4))], 80); return e


# ------------------------------------------------------------------ s29 the dry well, one long shot
@shot("s29", row="s29", at=0, frames=251)
def s29(c, F):
    """The rope comes up hand over hand, the bucket holds dust, the man tips it over the rim, shoulders drop."""
    s = L.well(c, F); g = s.ground; b = s.at["bucket"]; rp = bpy.data.objects["well_rope"]; rp.driver_remove("scale", 2); up, out = 158, 194; b.rotation_mode = rp.rotation_mode = "QUATERNION"; top = V((0, 0, 5.32)); hd = V((0, 0, .58)); D = V((-.66, -.80, 0)).normalized(); rim = D * 1.02 + V((0, 0, .84)); ax = V((0, 0, 1)).cross(D)
    for f in range(1, F + 1):
        z = -4.2 + 4.95 * S.ss((f + 40) / (up + 40)); z += .04 * math.sin(2 * math.pi * f / 17) * (f < up); u = S.ss((f - up - 4) / 26); a = 1.95 * S.ss((f - out) / 17) * (1 - .75 * S.ss((f - 226) / 24)); p = V((0, 0, z)).lerp(rim, u) + V((0, 0, .16 * math.sin(math.pi * u))); q = Matrix.Rotation(a, 3, ax).to_quaternion(); w = p + q @ hd; d = w - top
        b.location, b.rotation_quaternion = p, q; rp.location = top; rp.rotation_quaternion = d.to_track_quat("Z", "Y"); rp.scale = (1, 1, d.length)
        for o, ks in ((b, ("location", "rotation_quaternion")), (rp, ("rotation_quaternion", "scale"))): [o.keyframe_insert(k, frame=f) for k in ks]
    r = random.Random(3); lip = rim + D * .36 + V((0, 0, .06)); m = L.plainmat("dust_grain", (.36, .27, .17), 1.); K = L.kit.Mesh(); L.B.blob(K, (0, 0, 0), 1., 5, 4, 0, (1, 1, .7)); gr = K.obj("grain", [m], c); gr.hide_render = True
    for i in range(130):                          # dry dust and a few crumbs of clay, nothing else
        f0 = out + 9 + int(20 * r.random() ** 1.4); o = bpy.data.objects.new("grain", gr.data); c.objects.link(o); k = r.uniform(.006, .017); p0 = lip + V((r.gauss(0, .05), r.gauss(0, .05), 0)); vx = D * r.uniform(.1, .55) + V((r.gauss(0, .07), r.gauss(0, .07), 0)); o.scale = (.0001,) * 3; o.keyframe_insert("scale", frame=f0 - 1); o.scale = (k,) * 3; o.keyframe_insert("scale", frame=f0)
        for f in range(f0, f0 + 18): t = (f - f0) / 30; p = p0 + vx * t - V((0, 0, 4.9 * t * t)); p.z = max(p.z, .03); o.location = p; o.keyframe_insert("location", frame=f)
    smoke(c, [(lip.x + D.x * .1, lip.y + D.y * .1, .75 - .13 * i,   .42 + .10 * i, .16, .30, out + 10 + 2 * i) for i in range(5)], (3.0, -7, 1.), F, (.62, .50, .34), 1.)
    a = math.radians(196); L.actor(c, "azap", 1, F, [(1, "haul_up"), (up - 2, "still", 14), (up + 14, "tip", 18), (226, "slump", 18)], (1.24 * math.cos(a), 1.24 * math.sin(a), float(g(-1.2, -.35))), 16, name="drawer")
    for i, (k, v, an, q, h, acts) in enumerate((("janissary", 1, 40, 1.75, 222, [(1, "wait"), (120, "listen", 24), (208, "slump", 22)]), ("azap", 0, 92, 1.65, 268, [(1, "listen"), (214, "slump", 24)]), ("janissary", 2, 140, 1.85, 318, [(1, "listen"), (150, "still", 24), (221, "slump", 20)]), ("azap", 2, -12, 2.0, 172, [(1, "wait"), (150, "listen", 20), (217, "slump", 26)]), ("janissary", 0, 66, 2.9, 240, [(1, "talk"), (110, "listen", 24), (225, "slump", 22)]))):
        x, y = q * math.cos(math.radians(an)), q * math.sin(math.radians(an)); L.actor(c, k, v, F, acts, (x, y, float(g(x, y))), h, name=f"well{i}", phase=0)
    for x, y, h, k, p in ((5.4, 3.4, 200, "azap", "sit_ground"), (6.6, 4.4, 230, "janissary", "sit_ground"), (-6.2, 5.2, 300, "azap", "sit_ground"), (-7.4, 7.2, 320, "janissary", "sit_ground")): S.spawn(c, k, p, on(g)(x, y), h, 20, 1)
    L.river_of_men(c, [(-160, 170), (-60, 105), (0, 74), (60, 70), (150, 96)], F, g, (3, -7), width=6, seed=5); e = s.finish()
    cam_move([(1, (3.9, -7.6, 1.05), (-.6, 1.2, 1.55), 34), (F, (2.2, -6.3, 1.25), (-.60, .1, 1.22), 43)], 34); return e


# ------------------------------------------------------------------ s30 the same village, burnt
@shot("s30a", row="s30", at=0, frames=133)
def s30a(c, F):
    s = L.village(c, F, True); e = s.finish() + .25; (a, b, l) = CAM_V; cam_move([(1, a, b), (F, (-2.4, -9.6, 1.68), (.8, 5.5, 1.8))], l); return e


def _look_back(c, F, turn=1):
    s = L.track(c, F); g = s.ground; L.cart(c, on(g)(-4.4, 25.5), math.radians(103)); [L.cow(c, on(g)(-4.4 - .62 + sd * .45, 25.5 + 2.7 + sd * .1, 0), 103, "stand", F, phase=.3 * sd) for sd in (-1, 1)]
    # everybody looks at the burnt village (heading about 52), each a little differently; the girl holds her mother's hand
    H_ = 47; x, y = -1.5, 21.3; a = math.radians(H_); [C.spawn(c, "villager", k, on(g)(*q), H_, ph, v, mirror=True) for k, q, ph, v in (("stand_big", (x, y), 4, FAM["mother"]), ("stand_small", (x + math.sin(a) * .42, y - math.cos(a) * .42), 9, FAM["girl"]))]
    for n, x, y, h, p in (("old", -2.5, 19.5, 64, "still"), ("boy", -3.3, 20.6, 40, "still"), ("grandmother", -1.7, 23.5, 60, "still"), ("father", -2.5, 22.3, 74, "wait")): L.actor(c, "villager", FAM[n], F, [(1, p)], (x, y, 0), h, g, 0, name="lb_" + n, phase=0)
    return s


@shot("s30b", row="s30", at=133, frames=108)
def s30b(c, F):
    s = _look_back(c, F); g = s.ground; e = s.finish(); z = float(g(-5.5, 8)); cam_move([(1, (-5.5, 8, z + 5.6), (33, 74, -15)), (F, (-4.2, 9.5, z + 5.2), (36, 74, -15.5))], 40); return e


@shot("s30c", row="s30", at=241, frames=66)
def s30c(c, F):
    s = _look_back(c, F); g = s.ground; e = s.finish() + .5; z = float(g(5.0, 19.)); cam_move([(1, (5.2, 18.6, z + 1.9), (-1.9, 21.9, float(g(-2, 21.8)) + 1.1)), (F, (4.7, 19.2, z + 1.85), (-1.8, 21.9, float(g(-2, 21.8)) + 1.1))], 38); return e


# ------------------------------------------------------------------ s49 past the town, into the fog
@shot("s49a", row="s49", at=0, frames=68)
def s49a(c, F):
    s = L.town(c, F); g = s.ground; cam = (4, -4, 2.6); h = L.river_of_men(c, [(-110, 62), (-50, 34), (-14, 17), (12, 15), (44, 24), (100, 50)], F, g, cam, width=5, seed=9); L.dust_over(c, h, F, cam, (.55, .58, .60), .16, near=24, size=6); e = s.finish()
    cam_move([(1, cam, (-3, 60, 3.6)), (F, (2.8, -3.6, 2.5), (-3.8, 60, 3.7))], 40); return e


@shot("s49b", row="s49", at=68, frames=167)
def s49b(c, F):
    s = L.town(c, F, puff=118); g = s.ground; h = L.river_of_men(c, [(-150, 84), (-60, 76), (0, 72), (70, 78), (160, 92)], F, g, (-6, 0), width=5, seed=14); e = s.finish(); cam_move([(1, (-7, -4, 7.0), (-1, 230, 11.5)), (F, (-3, 6, 6.2), (0, 230, 12.5))], 56); return e


@shot("s49c", row="s49", at=235, frames=166)
def s49c(c, F):
    """The column slows in the fog; one head after another turns towards the field."""
    s = L.fog_field(c, F, layers=.6); g = s.ground; r = random.Random(12); sp = L.cast_poses().WALKS["walk"][1]
    def man(n, k, v, x, y, t, u, lod, low=False): L.actor(c, k, v, F, [(1, "walk"), (t, "rest" if low else "still", 26), (u, "rest_l" if low else "look_l", 24)], (x, y + sp * (t + 13) / 30, 0), 270, g, lod, name=f"fogman{n}", phase=0)
    # they come towards us and stop; the four in front turn their heads one after another, past us, to the field on our right
    for n, (k, v, x, y, t, u) in enumerate((("janissary", 1, 1.0, 5.4, 22, 54), ("azap", 0, 2.5, 7.2, 26, 74), ("janissary", 2, -.3, 7.7, 30, 94), ("azap", 2, 1.1, 9.8, 34, 112))): man(n, k, v, x, y, t, u, 0, n == 0)
    for k in range(9): y = 12.2 + k * 1.2 + r.uniform(-.2, .2); man(9 + k, ("azap", "janissary")[(k * 5 // 3) % 2], k % 3, float(L._lane(y)) + (-1.1, .3)[k % 2] + r.uniform(-.25, .25), y, 38 + k * 3, 122 + r.randrange(26), 1)
    for y in range(26, 76, 2): [S.spawn(c, r.choice(("azap", "janissary")), "idle", on(g)(float(L._lane(y)) + q - .4 + r.uniform(-.3, .3), y + r.uniform(-.6, .6)), 270 + r.gauss(0, 12), r.randrange(70), r.randrange(3), lod=1) for q in (-1.1, 0, 1.0) if r.random() < .8]
    e = s.finish(); cam_move([(1, (3.0, -1.2, 1.95), (1.9, 30, 2.6)), (F, (3.25, -.5, 1.9), (2.3, 30, 2.6))], 38); return e


# ------------------------------------------------------------------ s51 s52 the field
@shot("s51", row="s51", at=0, frames=346)
def s51(c, F):
    s = L.fog_field(c, F); e = s.finish(); cam_move([(1, (0, -4, 2.9), (0, 120, 11.5)), (F, (0, -1.2, 2.85), (0, 120, 11.4))], 32); return e


@shot("s52", row="s52", at=0, frames=215)
def s52(c, F):
    s = L.fog_field(c, F, flowers=True, near=48, layers=.5); e = s.finish(); cam_move([(1, (1.0, -.8, .62), (-.2, 14, 1.25)), (F, (.55, .5, .58), (-.35, 14, 1.2))], 32); return e


# ------------------------------------------------------------------ s54 the turn
TURN = [(-190, 640), (-70, 430), (-104, 280), (-44, 165), (-34, 96), (-15, 52), (6, 36), (25, 48), (34, 86), (84, 150), (120, 270)]
def _turning(c, F, cam, head, seed=1): s = L.plain(c, F, "evening", False); h = L.river_of_men(c, TURN, F, s.ground, cam, head=head, width=7, dens=.7, seed=seed, tired=.7, riders=.22); return s, h
def _bend(n): P = np.array(S._smooth([(*p, 0.) for p in TURN]))[:, :2]; d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); return float(d[np.argmin(np.hypot(*(P - n).T))])


@shot("s54a", row="s54", at=0, frames=120)
def s54a(c, F):
    """The head of the column has just come round the bend and goes back; the tail still comes on."""
    cam = (4, -14, 9.0); s, h = _turning(c, F, cam, _bend((34, 86)) + 14); L.dust_over(c, h, F, cam, (.86, .50, .22), .26, near=34, size=7, s=(0, _bend((34, 86)))); e = s.finish(); cam_move([(1, cam, (-2, 62, 3.0)), (F, (6, -10, 8.0), (3, 62, 3.2))], 38); return e


@shot("s54b", row="s54", at=120, frames=113)
def s54b(c, F):
    """Low, beside the road: the sultan's horsemen ride away into the dust, small, among everybody else."""
    s = L.plain(c, F, "evening", False); g = s.ground; r = random.Random(6); cam = (6.5, -5, 1.5); P = [(4, -34), (0, 6), (-3, 30), (4, 70), (20, 140), (24, 280)]; men = []
    for i, (v, x, y) in enumerate((("o_banner", 27, 1.4), ("o_banner", 26.2, -1.6), ("o_sultan", 21.5, -.9), ("o_plain", 19.5, 1.7), ("o_helm", 19, -1.8), ("o_lance", 15.6, 1.9), ("o_lance", 13.5, 3.2), ("o_helm", 31, -.4), ("o_lance", 34.4, 1.5), ("o_lance", 35, -1.4))): m = H.one(v, coat=12 if v == "o_sultan" else r.choice(H.SILK), horse=4 if v == "o_sultan" else r.randrange(4), k=1., phase=r.randrange(60)); m.update(x=x, y=y); men.append(m)
    H.ride(c, men, F, path=P, s0=24, acts=("walk",), ground=g, lod=lambda m: 0 if m["x"] < 20 else 1, glow=0.); h = L.river_of_men(c, P, F, g, cam, head=400, tail=84, seed=8, width=6); L.river_of_men(c, P, F, g, cam, head=24, tail=0, seed=9, width=5, riders=0, camels=0, tired=.8)
    L.dust_over(c, h, F, cam, (.86, .48, .20), .30, near=26, size=6, s=(56, 330), every=11); e = s.finish(); cam_move([(1, cam, (-1.5, 26, 1.9)), (F, (5.6, -3, 1.6), (0, 28, 2.0))], 42); return e


# ------------------------------------------------------------------ s55 the other reasons
@shot("s55a", row="s55", at=0, frames=95)
def s55a(c, F):
    """Dusk. The long line of small upright people against the last light."""
    s = L.plain(c, F, "dusk", False); cam = (0, -4, 3.4); h = L.river_of_men(c, [(-260, 420), (-170, 230), (-70, 120), (-30, 62), (12, 46), (60, 62), (120, 120), (250, 210)], F, s.ground, cam, width=8, dens=.62, seed=17, tired=1., riders=.12, camels=.14, standards=.2); L.dust_over(c, h, F, cam, (.36, .21, .18), .30, near=40, size=7); e = s.finish()
    cam_move([(1, cam, (-7, 60, 4.6)), (F, (1.6, -3.4, 3.2), (-4.5, 60, 4.8))], 45); return e


@shot("s55b", row="s55", at=95, frames=125)
def s55b(c, F):
    """Hunger, thirst, dying horses: each man leads a thin horse or carries his saddle. Upright, heads low."""
    s = L.plain(c, F, "dusk", False); s.air["sun"] = (150, 17, 2.8, (1., .64, .44), 2); g = s.ground; r = random.Random(3); men = []
    for i in range(13): m = H.one(("lead_o", "carry_o", "lead_w", "carry_o2", "lead_o")[i % 5], coat=r.choice((8, 9, 10, 11, 1, 4)), horse=(2, 1, 0, 3)[i % 4], phase=r.randrange(64), k=r.uniform(.97, 1.03)); m.update(x=-24 + i * 3.4 + r.uniform(-.5, .5), y=9.4 + (i * 2 % 5) * 1.25, tone=r.uniform(.7, 1.)); m["horse"] = None if "carry" in ("lead_o", "carry_o", "lead_w", "carry_o2", "lead_o")[i % 5] else m["horse"]; men.append(m)
    rd = H.ride(c, men, F, acts=("led",), ground=g, lod=lambda m: 0 if m["y"] < 11 else 1, glow=0.); a = rd.ob.data.attributes["hsize"].data; q = np.empty(len(a) * 3, "f4"); a.foreach_get("vector", q); q[1::3] *= .74; a.foreach_set("vector", q)          # thin horses
    L.river_of_men(c, [(-90, 21), (0, 20), (90, 23)], F, g, (0, -2), width=5, dens=.35, seed=4, tired=1., riders=0., camels=.2, standards=0.); e = s.finish()
    cam_move([(1, (-3.0, -1.5, 1.55), (-2.0, 12, 1.25)), (F, (.6, -1.1, 1.5), (1.4, 12, 1.25))], 40); return e


@shot("s55c", row="s55", at=220, frames=135)
def s55c(c, F):
    """June, a green ridge far to the west: a few of the king's horsemen come over the crest, then more."""
    g = lambda x, y: 11. * np.exp(-((np.asarray(y, float) - 74 - .12 * np.asarray(x)) / 30) ** 2) + 1.6 * L.fbm(np.asarray(x) / 40, np.asarray(y) / 40, 7, 3) * L.sm(np.asarray(y, float), 8, 40) + .05 * L.fbm(np.asarray(x) / 3, np.asarray(y) / 3, 2)
    s = L.Set("bank", g); s.air.update(hor=(.60, .70, .74), low=1 / 900, H=4., sun=(196, 34, 4.8, (1., .93, .80), 1.)); r = random.Random(2); L.sheet(c, "ground", g, L.axis(-400, 400, 30, .6), L.axis(-20, 600, 40, .6, at=10), L.soil("ridge", ((.060, .096, .026), (.140, .150, .050), (.20, .15, .10))), lambda X, Y: X * 0)
    L.tufts(c, g, L.spray(r, 7000, 46, 1, 76, 1.5), .30, L.blades("grass_ridge", (.050, .090, .022), (.20, .225, .072)), 3, 10, .17, fine=.011); [L.tree(c, "oak", (x, y, float(g(x, y)) - .2), k, seed=i) for i, (x, y, k) in enumerate(((-21, 48, 1.3), (-27, 55, 1.5)))]; L.range_(c, 1500, -2200, 2200, 420, 12, (.08, .11, .13))
    men = [dict(m) for m in H.lanes(44, 5, (-70, 0), (-9, 9), 2.6, 4.6, F / 30, (.98, 1.02), 0., variants=tuple(H.KIT[k] for k in ("w_lance", "w_spear", "w_helm", "w_plain", "w_lance")), gait="trot")]
    H.ride(c, men, F, path=[(26, 150), (12, 96), (4, 70), (-6, 40), (-10, 10)], s0=74, acts=("trot",), ground=g, lod=1, glow=0.); e = s.finish(); cam_move([(1, (5.2, 27, float(g(5.2, 27)) + 1.9), (4.6, 72, 11.6)), (F, (4.0, 28.6, float(g(4., 28.6)) + 1.8), (2.4, 70, 11.2))], 82); return e


@shot("s55d", row="s55", at=355, frames=85)
def s55d(c, F):
    """The road is empty again. A saddle was left beside it."""
    s = L.plain(c, F, "dusk", False); g = s.ground; o = L.saddle(c); o.location = on(g)(-3.0, 4.6, .16); o.rotation_euler = (.14, .06, .28); L.river_of_men(c, [(-3, 40), (-10, 70), (-30, 120), (-70, 220), (-150, 380)], F, g, (0, 0), width=4, dens=.4, seed=6, tired=1., standards=0., tail=3); e = s.finish()
    cam_move([(1, (-.6, -1.6, .95), (-5.0, 16, .9)), (F, (-1.0, -.5, .85), (-5.2, 16, .95))], 35); return e


# ------------------------------------------------------------------ s58 the riverside camp
@shot("s58a", row="s58", at=0, frames=89)
def s58a(c, F):
    s = L.family_camp(c, F); e = s.finish(); cam_move([(1, (4.6, 1.0, 2.5), (-3.4, 24, 1.7)), (F, (3.6, 2.6, 2.3), (-3.2, 24, 1.7))], 34); return e


@shot("s58b", row="s58", at=89, frames=93)
def s58b(c, F):
    """And he talked: Radu from behind under the awning, the families in front of him."""
    s = L.family_camp(c, F, queue=False); g = s.ground; x, y, h = s.at["radu"]; C.radu_back(c, on(g)(x, y), h, L.cast_poses().timeline("radu_speaks", F, [(1, "speak")]), 0); S.spawn(c, "janissary", "wait", on(g)(-5.9, 28.9), 262, 20, 1); S.spawn(c, "janissary", "look_past", on(g)(-.7, 30.1), 262, 50, 2); r = random.Random(4)
    for i, (v, a, b) in enumerate(((2, -3.6, 25.2), (1, -2.6, 25.0), (0, -4.7, 25.0), (4, -1.7, 24.4), (6, -2.3, 24.5), (7, -5.6, 24.2), (3, -.8, 23.6), (1, -4.1, 23.6), (5, -3.1, 23.9), (0, -2.3, 22.8), (4, -5.0, 22.7), (3, -3.5, 22.0))): folk(c, g, v, a, b, 88 + r.gauss(0, 10), "listen" if i % 3 else "still")
    e = s.finish(); cam_move([(1, (-1.7, 34.0, float(g(-1.7, 34)) + 1.95), (-3.7, 24.5, 1.75)), (F, (-2.2, 33.3, float(g(-2.2, 33.3)) + 1.9), (-3.8, 24.5, 1.7))], 30); return e


@shot("s58c", row="s58", at=182, frames=165)
def s58c(c, F):
    """An old hand unties the rope; one family closes round a young man. Seen from a respectful distance."""
    s = L.family_camp(c, F); g = s.ground; x, y = s.at["clear"]; A = lambda k, v, acts, p, h, turn=None, n="": L.actor(c, k, v, F, acts, (*p, 0), h, g, 0, turn, name="emb_" + n)
    A("prisoner", 1, [(1, "bound_stand"), (62, "stand", 22), (100, "slump", 26)], (x, y), 215, n="young"); A("villager", 0, [(1, "tip"), (60, "still", 18), (80, "walk", 8), (86, "embrace", 16)], (x - .56, y - .44), 38, n="father")
    A("villager", 1, [(1, "still"), (56, "hurry", 12), (82, "embrace", 16)], (x - 1.75, y + .85), -22, n="mother"); A("villager", 6, [(1, "still"), (64, "walk", 12), (104, "embrace", 18)], (x - 1.2, y - 1.45), 48, n="girl"); A("villager", 4, [(1, "wait"), (76, "walk", 14), (112, "embrace", 20)], (x + 1.55, y + 1.1), 216, n="gran")
    S.spawn(c, "azap", "look_past", on(g)(x + 3.6, y + 4.8), 160, 30, 1); e = s.finish(); cam_move([(1, (x + 2.2, y - 9.6, 1.75), (x - .4, y, 1.45)), (F, (x + 1.2, y - 8.3, 1.65), (x - .2, y, 1.35))], 44); return e


@shot("s58d", row="s58", at=347, frames=112)
def s58d(c, F):
    """Live quietly: people walk home along the river, small, the camp behind them."""
    s = L.family_camp(c, F, queue=False); g = s.ground; s.at["cart"].root.location.z = -60; r = random.Random(9)
    for i, (v, a, b, w) in enumerate(((0, .4, 17., "walk"), (1, 1.1, 17.7, "walk"), (4, .9, 21.2, "walk"), (3, -.1, 22.3, "walk"), (2, .4, 25.4, "walk"), (1, 1.0, 26.2, "lead"))): folk(c, g, v, a, b, 274 + r.uniform(-2, 2), w, r.randrange(36))
    folk(c, g, 6, 1.42, 26.2, 274, "led", 12); e = s.finish(); cam_move([(1, (5.6, 1.0, 3.0), (2.4, 30, 2.4)), (F, (5.0, 2.6, 3.3), (3.2, 30, 2.4))], 32); return e


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "many":                      # many <log file> s25a:still:1,50 s25a:low s25a:time:30 ... several shots in one queue slot, fresh modules for each; everything Blender prints goes to the log
        import runpy, time, traceback
        fh = open(a[1], "w", encoding="utf-8"); os.dup2(fh.fileno(), 1); os.dup2(fh.fileno(), 2)
        for q in a[2:]:
            sid, mode, *fr = q.split(":")
            if mode == "all":                # s25a:all:1,50,109:time30:low = one build, several outputs
                for k in [k for k in sys.modules if k in ("kit", "shotlib") or k.startswith("build_")]: del sys.modules[k]
                print("=====", q, time.strftime("%H:%M:%S"), flush=True)
                try:
                    N = runpy.run_path(os.path.abspath(__file__), run_name="land"); SL = sys.modules["shotlib"]; K = sys.modules["kit"]; d = SL.SHOTS[sid]; F = d["frames"]; K.reset(); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, F; t = time.time(); exp = d["fn"](K.collection("shot"), F); SL._eevee(); print(f"BUILD {sid} {time.time() - t:.1f}s", flush=True)
                    def go(f, path, w, h, n): sc.frame_set(f); K.render(os.path.join("..", path), w, h, n, exp)
                    for f in map(int, fr[0].split(",")): go(f, f"review/shots/{sid}_{f:04d}", 960, 540, 12)
                    for x in fr[1:]:
                        if x.startswith("time"): f = int(x[4:]); go(f, f"review/shots/{sid}_1080", 1920, 1080, 12); go(f + 1, f"review/shots/{sid}_1080b", 1920, 1080, 12)
                        if x.startswith("hd"):               # hd1-30 = 30 frames in a row at full size, for a flicker test: out/low/<sid>_hd/
                            lo, hi = map(int, x[2:].split("-")); os.makedirs(os.path.join(K.EP, "out", "low", sid + "_hd"), exist_ok=True)
                            for f in range(lo, hi + 1): go(f, f"out/low/{sid}_hd/{f:04d}", 1920, 1080, 12)
                        if x == "low":
                            o = os.path.join(K.EP, "out", "low", sid); os.makedirs(o, exist_ok=True)
                            for k, f in enumerate(range(1, F + 1, 2), 1): go(f, f"out/low/{sid}/{k:04d}", 480, 270, 6)
                except Exception: traceback.print_exc(); print("FAILED", q, flush=True)
                continue
            print("=====", q, time.strftime("%H:%M:%S"), flush=True)
            for k in [k for k in sys.modules if k in ("kit", "shotlib") or k.startswith("build_")]: del sys.modules[k]
            sys.argv = sys.argv[:sys.argv.index("--") + 1] + [mode, sid] + fr
            try: runpy.run_path(os.path.abspath(__file__), run_name="__main__")
            except Exception: traceback.print_exc(); print("FAILED", q, flush=True)
    else: main()
