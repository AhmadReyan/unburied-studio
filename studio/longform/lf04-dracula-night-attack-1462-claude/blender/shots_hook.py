"""LF04 opening (Reyan, 2026-12-27): the fight. Dracula cuts through the camp; the sultan fights back; they see each other; the picture stops before the blades meet. This is THE PLAN, the narrator says so right after. Tools: fight.py, fx.py."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import numpy as np
import build_cast as C
import fight as X
import random
from types import SimpleNamespace as NS
import build_camp as K
import fx
FX = X
from fight import Fighter, Feet, Clock, clash, A
C.FACES["mehmed"] = {**C.FACES["mahmud"], **dict(hump=.1085, humpz=-.004, tip=.1160, tipz=-.0400, nose=.0100, wing=.0108, up=34., lo=-23., old=.05, hollow=.006, eye=.0150, iris=(.075, .040, .018), hair=(.050, .024, .013), skin=(.37, .205, .130))}
C.HEROES[("mehmed", None)] = C.P_("mehmed", ((.016, .060, .150), (.50, .33, .07)), ("turban_big", "fullbeard", "moustache", "robe_edge"), bulk=1.05, skirt=.40, sash=2, sashcol=(1, 1, 1), boot=(.12, .02, .014), trouser=0, tcol=(.095, .012, .010))
C.HEROES[("janissary", "fight")] = {**C.HEROES[("janissary", None)], "K": {**C.HEROES[("janissary", None)]["K"], "trouser": 0, "tcol": (.022, .040, .085)}}
C.HEROES[("janissary", "green")] = {**C.HEROES[("janissary", "fight")], "dye": ((.034, .074, .040), (.27, .21, .12))}
C.HEROES[("vlad", "fight")] = C.P_("vlad", ((.040, .042, .048), (.028, .024, .024)), ("clasp", "longhair", "redcap"), k=.975, bulk=1.09, skirt=.50, baggy=.95, boot=(.030, .018, .013), sashcol=(.045, .022, .012), plate="mail")
C.HEROES[("wallach", 0)] = C.P_("prisoner", ((.13, .10, .06), (.07, .055, .042)), ("furcap", "shortbeard", "moustache"), bulk=1.05, skirt=.46, quilt=1, baggy=1.0, boot=(.05, .03, .02), sashcol=(.07, .04, .025))
C.HEROES[("wallach", 1)] = C.P_("old_villager", ((.055, .062, .075), (.08, .05, .03)), ("feltcap", "shortbeard", "moustache"), bulk=1.05, skirt=.46, baggy=1.0, boot=(.05, .03, .02), sashcol=(.07, .04, .025), plate="mail")
CAPE = dict(n=22, m=25, len=1.12, col=(.020, .021, .027), wind=(-.8, .3, .2))


def coat(who, len_, flare, col=None, fine=2): return dict(n=15, m=44, len=len_, flare=flare, col=tuple(np.array(C.HEROES[who]["dye"][0]) * 1.0) if col is None else col, fine=fine)


_render = kit.render
def render(name, w=960, h=540, samples=16, exposure=0.):
    """HOOK_CYCLES=<samples> renders with Cycles on the graphics card, otherwise Eevee with motion blur in steps."""
    sc = bpy.context.scene; n = int(os.environ.get("HOOK_CYCLES", 0)); sc.render.motion_blur_shutter = .5
    sc.render.motion_blur_position = 'CENTER'
    if not n: sc.eevee.motion_blur_steps = 8 if w > 1200 else 3; sc.eevee.shadow_resolution_scale = .5; return _render(name, w, h, max(samples, 16) if w > 900 else samples, exposure)
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = os.environ.get("HOOK_DEV", "OPTIX"); p.get_devices()
    for d in p.devices: d.use = d.type == p.compute_device_type
    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.samples = n; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .06; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 12; sc.cycles.volume_bounces = 0; sc.cycles.use_auto_tile = True; sc.cycles.tile_size = 512; sc.render.use_persistent_data = True; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False; sc.cycles.sample_clamp_indirect = 3.
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = exposure; sc.render.filepath = os.path.join(kit.EP, "review", name + ".png"); import time; t = time.time(); bpy.ops.render.render(write_still=True); print(f"RENDER CYCLES {name} {w}x{h} {time.time() - t:.1f}s")
kit.render = render


# ------------------------------------------------------------------ s00a: the kill
def kill(F):
    ck = Clock([(14, 2), (26, 2)])
    v = Fighter(("vlad", "fight"), [
        (5, "out", dict(hR=(.50, -.20, 1.30), bR=(.95, .02, .30), x=.10, cro=(12, 8, 0))),                                   # feint: he shows a thrust
        (9, "io", dict(hR=(.26, -.26, 1.34), bR=(.60, .50, .62), cro=(-4, 4, 0))),
        (14, "hit", dict(hR=(.34, -.30, 1.64), bR=(.30, .92, .22), z=-.17, cro=(8, -3, 0), hro=(0, -10, 0), eR=(-.1, -.9, -.2))),    # hard parry over the head
        (18, "out", dict(hR=(.34, -.30, 1.52), bR=(.30, .10, .94), z=-.20, cro=(-14, 4, 0))),                                 # throws the blade off to the side
        (22, "io", dict(hR=(.08, -.36, 1.08), bR=(.97, .20, .02), cro=(-30, 8, 0), yaw=8., x=.22, hL=(.46, .16, 1.42), eR=(-.7, -.6, .1))),      # draws back, left hand forward
        (26, "hit", dict(hR=(.54, -.12, 1.04), bR=(.99, .05, .02), cro=(30, 14, 0), x=.56, z=-.24, hL=(.10, .34, 1.22), hro=(-22, -6, 0), jaw=7.)),    # the thrust, hips first
        (31, "lin", dict(hR=(.55, -.11, 1.05), x=.60, z=-.22)),
        (37, "hit", dict(hR=(.10, -.46, 1.00), bR=(.96, -.24, -.12), cro=(-34, 6, -4), yaw=-16., x=.50, jaw=0.)),                 # rips it free with the whole body
        (45, "back", dict(hR=(.08, -.54, .98), bR=(.84, -.50, -.18), cro=(-40, 2, 0), z=-.10, hro=(18, -4, 0))),
        (56, "io", dict(hR=(.10, -.56, 1.06), bR=(.72, -.68, -.14))), (62, "io", dict(hR=(.14, -.52, .98), bR=(.62, -.76, -.10), cro=(-6, 4, 0), yaw=0., x=.95, z=-.06, hro=(0, -2, 0), hL=(.20, .28, 1.12))),
        (78, "io", dict(hR=(.10, -.48, .92), bR=(.62, -.72, -.12), x=1.45, yaw=-24., hro=(-34, -2, 0), eyes=(-16., 0.)))],
        Feet(.28, .16, 12, [(40, 50, .72, .24, 6), (62, 72, 1.42, .16, -14)]), Feet(-.30, -.20, -34, [(17, 26, .86, -.16, -6), (50, 62, 1.12, -.22, -20), (72, 82, 1.72, -.24, -38)]), ck, F,
        base=dict(hR=(.30, -.34, 1.14), bR=(.72, .10, .66), z=-.13, brow=-1.3), arms="mail", cape=CAPE, skirt=coat(("vlad", "fight"), .56, .17), seed=3, blood=.34)
    j = Fighter(("janissary", "fight"), [
        (6, "io", dict(hR=(.02, -.22, 1.92), bR=(-.72, .10, .68), cro=(-16, -8, 0), x=1.78)),
        (14, "hit", dict(hR=(.44, -.06, 1.70), bR=(.92, .10, .20), cro=(16, 14, 0), x=1.62, z=-.12, jaw=9.)),
        (19, "out", dict(hR=(.24, -.44, 1.66), bR=(.20, -.80, .55), cro=(-24, -4, 0), x=1.68, jaw=3.)),
        (26, "hit", dict(cro=(-10, 4, 0), hro=(0, 6, 0), hR=(.20, -.50, 1.44), eR=(-.4, -.6, -.6))),
        (29, "out", dict(cro=(4, 26, 0), hro=(0, -18, 0), jaw=15., brow=1.4, x=1.78, z=-.16, hL=(.34, .10, 1.10), hR=(.24, -.42, 1.04), eR=(-.7, -.25, -.7), bR=(.30, -.70, -.55))),
        (37, "hit", dict(cro=(10, 16, 6), x=1.80, z=-.24, prot=(10, 0, 0))),
        (47, "io", dict(prot=(24, -22, 10), z=-.44, x=1.98, cro=(8, 4, 6), hro=(10, -16, 0), hL=(.24, .36, .86), hR=(.08, -.46, .74), blink=.6)),
        (57, "hit", dict(prot=(30, -78, 8), z=-.80, x=2.30, y=.22, cro=(0, -6, 0), hro=(16, 4, 0), hL=(-.30, .56, .22), hR=(-.42, -.52, .14), bR=(-.2, -.96, .02), blink=1., jaw=6.)),
        (62, "back", dict(z=-.83))],
        Feet(1.50, -.16, 192, [(2, 12, 1.24, -.14, 186), (28, 36, 1.66, -.16, 200)]), Feet(2.02, .16, 214, [(38, 47, 2.12, .34, 226)]), ck, F,
        base=dict(x=1.95, y=.02, yaw=180., hR=(.12, -.24, 1.78), bR=(-.30, .10, .95), eR=(-.2, -.9, .1), jaw=6.), arms="leather", skirt=coat(("janissary", "fight"), .78, .24), seed=5)
    p = clash(v, j, 14, "b"); return v, j, p, ck


def cam_kill(f, ck):
    K_ = [(0, (-1.75, -1.15, .72), (.95, .10, 1.32), 33), (16, (-1.55, -1.25, .78), (.95, .08, 1.40), 35), (30, (-.95, -1.95, .92), (1.05, .05, 1.20), 35), (48, (1.05, -2.55, 1.05), (1.0, .0, 1.18), 35), (64, (2.35, -2.00, 1.30), (1.15, .02, 1.42), 38), (80, (2.55, -1.75, 1.42), (1.42, .0, 1.52), 42), (94, (2.6, -1.7, 1.44), (1.42, .0, 1.52), 42)]
    g = lambda i, n: C._track([(k[0], *np.atleast_1d(k[i])) for k in K_], f, n); p, t, l = g(1, 3), g(2, 3), float(g(3, 1)[0]); w = max(0., (f - (WHIP - 9)) / 9) ** 2.2
    d = t - p; a = -math.radians(118) * w; t = p + A(d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2]); return p, t, 0., l
WHIP = 92


def GRADE(): fx.finish(bloom=.22, threshold=2.2, vignette=.6, lift=(.985, .988, 1.), gamma=(.96, .96, .98), gain=(1.05, 1., .93), saturation=1.06)


# ------------------------------------------------------------------ the place: the film's own camp (build_camp), at night, on fire
O = V((-52., -262., 0.))
def big(x, y, h, seed, kind="bell2", dye=0, lit=1., s=1.): return dict(kind=kind, x=O.x + x, y=O.y + y, h=h, dye=K.CREAM[dye % len(K.CREAM)], lit=lit, group="camp", s=s, seed=seed)
def field(c, F, cams, tents, burn=(), look=(0, 0), runners=(), key=(-1.5, -3.2, 2.6), rim=(3.5, 3.5, 4.2), smoke_=(), warm=95., cold=420., fill=9., exp=-.35, fog=.013, face=None, glow_=.34):
    """tents = big(...), burn = [(x, y, z, size)] flames, runners = [(kind, act, x, y, heading, start)]. Everything in the fight's own metres; the camera and the fighters are moved by O."""
    e = K.light("night"); K._plan.pop(4, None); P = K.plan(4); near = lambda x, y: math.hypot(x - O.x, y - O.y) < 13.5; K._plan[4] = NS(**dict(vars(P), tents=[t for t in P.tents if not near(t["x"], t["y"])] + list(tents), fires=[p for p in P.fires if not near(*p)]))
    cw = [tuple(V(p) + O) for p in cams]; K.camp(c, cw, F, mood=1., cut=lambda x, y: math.hypot(x - O.x, y - O.y) > 85, forest_=False, animals_=False, market_=False); K.stars(c, cw[-1], n=1500)
    for i, (kd, act, x, y, h, st) in enumerate(runners): S.spawn(c, kd, act, (O.x + x, O.y + y, 0), heading=h, phase=i * 7, variant=i % 3, palette=i, lod=0, start=st)
    pts = []
    for i, (x, y, z, sz) in enumerate(burn):
        r = random.Random(i); pts += [(O.x + x + r.uniform(-.5, .5) * sz, O.y + y + r.uniform(-.5, .5) * sz, z + r.uniform(0, .5) * sz, -99., sz * r.uniform(.6, 1.2)) for _ in range(7)]; l = bpy.data.lights.new("beamfire", "POINT"); l.color = (1., .40, .12); l.energy = warm * sz; l.shadow_soft_size = .35 * sz; o = bpy.data.objects.new("fire", l); c.objects.link(o); o.location = O + V((x, y, z + .7 * sz)); FX.flick(o, i * 1.7, .22)
    if pts: K.flames(c, pts, cw[-1], 1.25, "tent_fire", strength=1.5)
    LINK.clear(); L_ = lambda a, q, s_, col, sh=True: (LINK.append(C.lamp(c, O + V(a), O + V((look[0], look[1], 1.2)), q, s_, col, sh)), LINK[-1])[1]; FX.flick(L_(key, warm * 3.0, .7, (1., .47, .17)), 4, .16); L_(rim, cold, 1.1, (.42, .62, 1.)); L_((-rim[0], rim[1], 3.4), cold * .5, 1.4, (.42, .62, 1.), False); l = C.lamp(c, O + V((look[0], look[1] - 1., 5.5)), O + V((look[0], look[1], 0)), warm * .9, 3., (1., .45, .18), False); L_((key[0] * .3, key[1] * 1.2, 1.2), fill, 2., (.75, .82, 1.), False)
    for a, q in face or (): FX.flick(L_(a, q, .45, (1., .60, .32), False), 2, .14)
    if smoke_: smoke(c, [(O.x + x, O.y + y, z, s_, d, q) for x, y, z, s_, d, q in smoke_], cw[-1], F, color=(.24, .10, .045), glow=glow_)
    fx.embers(c, O + V((-4, -3.2, 0)), O + V((6, 5, 4.2)), 240, .0060, .7)
    if fog and not int(os.environ.get('HOOK_CYCLES', 0)):
        fx.air(c, O + V((-7, -7, .02)), O + V((9, 9, 5.5)), fog, color=(.75, .80, .95), patchy=.8); [setattr(l, 'volume_factor', 2.2) for l in bpy.data.lights if l.name.startswith('beamfire')]; bpy.context.scene.eevee.volumetric_end = 22.
    return e + exp
LINK = []
def put(*obs):
    """Moves the fighters to their place; the shaped lights fall on them only, the ground and the tents get the fires."""
    for o in obs: o.location = V(o.location) + O
    k = bpy.data.collections.new("fighters"); [k.objects.link(o) for o in obs if o.type == "MESH"]
    for l in LINK: l.light_linking.receiver_collection = k


def cam(F, fn, **kw): return X.handheld(F, lambda f: (lambda g: (V([float(q) for q in g[0]]) + O, V([float(q) for q in g[1]]) + O, *g[2:], None))(fn(f)) if len(fn(f)) == 4 else (lambda g: (V([float(q) for q in g[0]]) + O, V([float(q) for q in g[1]]) + O, *g[2:]))(fn(f)), **kw)


@shot("s00a", row="s00", at=0, frames=92)
def s00a(c, F):
    """The kill, from low behind Dracula, round to his face; the camera whips away with a flying torch."""
    v, j, p, ck = kill(F); fn = lambda f: cam_kill(f, ck); T = [big(7.6, 4.6, 200, .35, "bell2", 3, .45), big(9.5, -2.8, 170, .7, "round", 5, .35), big(4.0, 8.4, -110, .15, "bell2", 5, .4), big(-3.6, 7.6, -70, .5, "round", 3, .4), big(-8, 2.5, 0, .8, "bell2", 5, .4), big(-6.5, -6, 40, .2, "bell2", 3, .4), big(2.5, -9.5, 90, .6, "round", 5, .35), big(9, -9, 130, .45, "bell2", 4, .8)]
    e = field(c, F, [(-1.7, -1.2, .8), (2.4, -1.8, 1.4)], T, burn=[(6.6, 3.3, .3, 1.7), (3.2, 6.9, .2, 1.3), (-4.6, 5.6, 0, 1.1)], look=(1., 0.), face=[((3.0, -1.4, 1.9), 26)], runners=[("azap", "run", 4.6, 1.3, 20, 24), ("azap", "run", 5.6, -.9, -14, 34), ("janissary", "run", 6.4, 2.2, 35, 14), ("azap", "attack", -3.4, 4.6, 40, 1), ("azap", "run", 1.2, 4.9, 60, 8)], smoke_=[(6, 5.5, 1.2, 6, .5, .55), (9, 1, 1., 7, .6, .5), (1, 7, 1.4, 6, .4, .5)])
    way = [V([float(q) for q in fn(f)[0]]) + O for f in range(1, F + 1)]      # the camera flies through the sparks: those it would pass within a metre become big bars, so they go
    for o in c.all_objects:
        if o.name.startswith("embers"):
            for q in o.data.vertices:
                if min(math.hypot(q.co.x - w.x, q.co.y - w.y) for w in way) < 1.: q.co.x += 500.
    F_ = S.Fig(1.); F_.put(S.part("torch", 1., S.mk_torch), np.eye(3), np.array([0, 0, -.5])); t = S._static(F_, "torch", c, (0, 0, 0), 0); g = kit.Mesh(); g.lathe([(.001, .20), (.055, .27), (.075, .36), (.05, .50), (.001, .72)], segs=16); g = g.obj("torch_fire", [fx.glow("torch_fire", (1., .34, .06), 14.)], c, smooth_angle=60); l = bpy.data.lights.new("beamfire", "POINT"); l.color = (1., .45, .15); l.energy = 60; l.use_shadow = False; l = bpy.data.objects.new("beamfire", l); c.objects.link(l); l.parent = g; l.location = (0, 0, .4)
    for f in range(0, F + 2):
        u = (f - 86) / 8; q = O + V((3.25 - .5 * u, -.30 + .5 * u, 1.62 + .10 * u - .22 * u * u)) if f > 72 else O + V((0, 0, -30))
        for o in (t, g): o.location = q; o.rotation_euler = (u * 2.6, .5, u * 1.2); o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    linear(t); linear(g)
    put(v.build(c, "vlad"), j.build(c, "jan"), *FX.sparks_at(c, p, int(ck.film(14)) + 1, F)); cam(F, fn, kicks=[(15, 1.2), (28, .9), (40, .6)], amp=.016, deg=.5); GRADE(); return e


# ------------------------------------------------------------------ s00b: a shield is driven at the sultan; he turns it and the man goes down (Reyan, 2026-12-28)
def answer(F):
    ck = Clock([(13, 2)]); W0 = ("wallach", 0); M = ("mehmed", None)
    m = Fighter(M, [
        (6, "io", dict(prot=(-20, 4, 0))), (12, "hit", dict(prot=(12, 8, 0))), (22, "out", dict(prot=(22, 5, 0))), (36, "back", dict(prot=(0, 4, 0))),      # the hips go first
        (8, "io", dict(hR=(-.04, -.50, 1.02), bR=(.10, -.96, .02), cro=(-30, 10, 0), z=-.24, x=-.14, hL=(.20, .30, 1.10))),                                   # low guard, wound up
        (13, "hit", dict(hR=(.48, -.20, 1.00), bR=(.92, .10, .24), cro=(14, 4, 0), x=.02, z=-.17, jaw=8., hL=(.06, .34, 1.02))),                             # hard deflection, up from the low guard
        (21, "out", dict(hR=(.46, .10, 1.08), bR=(.62, .62, .46), cro=(28, 2, 0), jaw=3., x=.10)),                                                           # follow-through over the left side
        (36, "back", dict(hR=(.30, -.36, 1.04), bR=(.76, -.38, .46), cro=(0, 6, 0), x=.30, z=-.15, jaw=0., hL=(.06, .36, .98))),                                # settles in guard, one step nearer
        (52, "io", dict(hro=(-20, -4, 0), eyes=(-8., 0.), brow=-2.2, blink=.36, z=-.13, x=.33))],
        Feet(.30, .17, 14, [(5, 12, .46, .19, 10), (24, 33, .74, .19, 6)]), Feet(-.30, -.22, -40, [(26, 36, .02, -.21, -30)]), ck, F,
        base=dict(hR=(.16, -.44, 1.08), bR=(.50, -.70, .40), z=-.18, x=-.08, brow=-1.4, eyes=(0., -2.)), arms="robe", skirt=dict(coat(M, .84, .30, fine=2), n=17), seed=4, off_hand="fist")
    a = Fighter(W0, [
        (5, "io", dict(hL=(.20, .16, 1.24), cro=(22, 2, 0), prot=(14, 4, 0), x=1.86)),                                                                       # the shield comes back
        (12, "hit", dict(prot=(-14, 10, 0))), (13, "hit", dict(hL=(.50, .08, 1.30), cro=(-18, 14, 0), x=1.44, z=-.20, jaw=9.)),                               # shield strike with the whole body
        (19, "out", dict(hL=(.16, .62, 1.56), hR=(-.10, -.56, 1.30), bR=(.10, -.80, .50), cro=(34, -22, 0), prot=(18, -10, 0), x=1.84, z=-.13, jaw=14., brow=1.3)),   # knocked open and back
        (26, "lin", dict(x=2.42, z=-.22, prot=(8, -22, 0), cro=(22, -14, 0), hro=(0, 12, 0), hL=(.24, .56, 1.44), hR=(.12, -.60, 1.26))),
        (35, "hit", dict(x=2.92, z=-.76, prot=(4, -70, 0), cro=(8, 0, 0), hro=(0, 26, 0), hL=(.10, .56, .70), hR=(.0, -.62, .52), jaw=6.)), (40, "back", dict(z=-.80, prot=(4, -78, 0)))],
        Feet(1.52, .16, 190, [(4, 12, 1.18, .15, 186), (15, 21, 1.72, .18, 186), (25, 32, 2.24, .20, 184)]), Feet(2.22, -.18, 160, [(5, 13, 1.96, -.18, 164), (18, 26, 2.44, -.22, 164)]), ck, F,
        base=dict(x=1.98, yaw=180., z=-.14, hL=(.34, .10, 1.28), hR=(.04, -.40, 1.28), bR=(.30, -.30, .90), jaw=5.), arms="cloth", weapon="sword", shield=True, skirt=coat(W0, .52, .16), seed=6)
    p = on_shield(m, a, 13); return m, a, p, ck


def on_shield(m, a, t):
    """Puts the outer third of the blade on the face of the shield at time t."""
    for _ in range(6):
        J = a.solve(t); sh, el, wr, fd = J["H"]["L"]; n = np.cross(fd, A(0, 0, 1)); n = n / np.linalg.norm(n); n = n if n @ (J["Rc"][:, 0] + .4 * J["Rc"][:, 1]) > 0 else -n; w = lambda q: J["o"] + J["Rw"] @ (q * J["k"]); face = w(el * .45 + wr * .55 + n * .105); N = J["Rw"] @ n; q = m.blade(t, .80); d = float((q - face) @ N)
        if abs(d) < .008: break
        m.shift(t, -N * d, 6., 6.)
    print(f"SHIELD t={t}: blade {d * 100:.1f} cm from the face, point {q.round(2)}, shield {face.round(2)}"); return q


def cam_answer(f):
    K_ = [(0, (1.25, -3.05, .92), (1.02, 0, 1.20), 34), (16, (1.20, -2.95, .88), (1.02, .0, 1.16), 34), (28, (1.40, -3.10, .92), (1.42, .0, 1.06), 31), (40, (1.50, -3.00, 1.00), (1.46, .0, 1.02), 31), (53, (1.55, -2.15, 1.30), (.56, .0, 1.40), 38), (60, (1.55, -2.00, 1.34), (.50, .0, 1.44), 39)]
    g = lambda i, n: C._track([(k[0], *np.atleast_1d(k[i])) for k in K_], f, n); p, t, l = g(1, 3), g(2, 3), float(g(3, 1)[0]); w = max(0., (6 - f) / 6) ** 2.; d = t - p; a = math.radians(96) * w
    return p, p + A(d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2]), 0., l
@shot("s00b", row="s00", at=92, frames=58)
def s00b(c, F):
    """The whip pan lands on the sultan as a shield is driven at him. He turns it aside; the man flies back and falls; the sultan steps into guard."""
    m, a, p, ck = answer(F); T = [big(-3.2, 7.4, -80, .3, "sultan_round", 0, .4), big(5.6, 7.0, -110, .6, "bell2", 5, .4), big(-8.4, 3.0, -10, .5, "bell2", 3, .4), big(8.6, 1.5, 180, .8, "round", 5, .35), big(-6, -7, 40, .2, "bell2", 3, .4), big(5, -9, 110, .7, "round", 5, .4)]
    T[0]["dye"] = (.115, .004, .004)
    e = field(c, F, [(1.2, -2.9, .9), (1.5, -1.8, 1.4)], T, burn=[(4.4, 5.4, .2, 1.6), (-6.4, 4.6, 0, 1.2)], look=(.9, 0), runners=[("janissary", "attack", 3.4, 4.2, 200, 1), ("azap", "run", -2.4, 3.8, 200, 6), ("janissary", "attack", -1.6, 4.9, 10, 1), ("azap", "run", 4.8, 2.6, 30, 20)], key=(2.6, -3.0, 2.3), face=[((.4, -2.6, 1.7), 16)], rim=(-2.8, 3.6, 4.0), smoke_=[(5, 7, 1.2, 6, -.5, .5), (-4, 6, 1., 6, -.4, .4)])
    put(m.build(c, "mehmed"), a.build(c, "wal0"), *FX.sparks_at(c, p, int(ck.film(13)) + 1, F, count=80, seed=4, dirs=(-.5, -.5, .6))); cam(F, cam_answer, kicks=[(14, 1.2), (44, .6)], amp=.014, deg=.45); GRADE(); return e


# ------------------------------------------------------------------ s00c: Dracula at work: guard, hard parry, lunging thrust, recoil
def assault(F):
    ck = Clock([(13, 2), (28, 2)]); J_ = ("janissary", "green")
    v = Fighter(("vlad", "fight"), [
        (6, "io", dict(prot=(-18, 4, 0))), (12, "hit", dict(prot=(8, 6, 0))), (20, "io", dict(prot=(-26, 5, 0))), (26, "hit", dict(prot=(20, 12, 0))), (36, "out", dict(prot=(-10, 4, 0))), (48, "back", dict(prot=(0, 4, 0))),   # hips lead by 2 frames
        (7, "io", dict(hR=(.26, -.40, 1.10), bR=(.62, -.30, .72), cro=(-14, 8, 0), z=-.20, x=-.06)),                                                            # guard, weight on the back leg
        (13, "hit", dict(hR=(.46, -.16, 1.36), bR=(.34, .42, .84), cro=(10, 2, 0), z=-.17, x=.04, jaw=6., hL=(-.10, .40, 1.04))),                               # hard parry: strong of the blade, elbow under the hand
        (16, "out", dict(hR=(.44, -.20, 1.33), x=.02, z=-.20)),                                                                                             # his weight is taken in the knees
        (22, "io", dict(hR=(.10, -.38, 1.00), bR=(.96, .16, .14), cro=(-20, 8, 0), z=-.22, x=.12, hL=(.36, .24, 1.26), eR=(-.8, -.45, -.4), jaw=2.)),         # chambers at the hip, shoulder back
        (28, "hit", dict(hR=(.58, -.12, 1.00), bR=(.985, .06, .12), cro=(20, 8, 0), z=-.25, x=.52, hL=(-.22, .44, 1.08), eR=(-.3, -.6, -.7), hro=(-14, -6, 0), jaw=11.)),   # the lunge
        (32, "lin", dict(hR=(.59, -.12, .99), x=.55, z=-.26)),
        (39, "hit", dict(hR=(.14, -.50, .92), bR=(.88, -.44, .02), cro=(-18, 2, 0), z=-.15, x=.40, jaw=0., hL=(.14, .34, 1.12))),                             # recoil: pulled straight back along the same line
        (50, "back", dict(hR=(.30, -.46, 1.02), bR=(.74, -.60, .30), cro=(-4, 6, 0), z=-.14, x=.46, hro=(-8, -4, 0))),
        (62, "io", dict(hro=(-14, -4, 0), eyes=(-6., 0.), x=.50))],
        Feet(.04, .16, 10, [(0, 7, .34, .16, 10), (22, 29, 1.02, .16, 6), (36, 44, .84, .17, 8)]), Feet(-.62, -.20, -42, [(4, 11, -.36, -.20, -42), (40, 50, .02, -.21, -36)]), ck, F,
        base=dict(x=-.34, hR=(.24, -.38, 1.12), bR=(.60, -.30, .74), z=-.15, brow=-1.6), arms="mail", cape=dict(CAPE, wind=(-1.4, .3, .1)), skirt=coat(("vlad", "fight"), .56, .17), seed=13, blood=.34)
    j = Fighter(J_, [
        (6, "io", dict(hR=(.06, -.30, 1.76), bR=(-.10, -.20, .97), cro=(-24, -6, 0), x=1.62)), (11, "hit", dict(prot=(14, 6, 0))),
        (13, "hit", dict(hR=(.48, -.10, 1.50), bR=(.80, .32, .50), cro=(14, 12, 0), x=1.46, z=-.14, jaw=9.)),                                               # his cut
        (19, "out", dict(hR=(.26, -.50, 1.42), bR=(.30, -.80, .52), cro=(-30, -4, 0), prot=(-10, 0, 0), x=1.60, jaw=4.)),                                    # beaten aside, open
        (28, "hit", dict(x=1.86, cro=(-16, 4, 0))), (32, "out", dict(cro=(-4, 26, 0), hro=(0, -14, 0), x=2.00, z=-.20, jaw=14., brow=1.4, hR=(.22, -.44, 1.08), bR=(.40, -.62, -.50), hL=(.30, .10, 1.10))),
        (42, "io", dict(x=2.30, z=-.42, prot=(6, -14, 0), hL=(.22, .24, .92), hR=(.16, -.46, .82))), (54, "hit", dict(x=2.56, z=-.78, prot=(10, -72, 0), cro=(0, 0, 0), hL=(-.10, .54, .34), hR=(-.10, -.56, .30), bR=(.3, -.9, .05), blink=1.)), (59, "back", dict(z=-.81))],
        Feet(1.28, -.16, 190, [(2, 11, 1.04, -.15, 186), (17, 24, 1.54, -.18, 190), (32, 40, 2.00, -.18, 188)]), Feet(1.96, .18, 208, [(20, 27, 2.24, .20, 206), (34, 43, 2.44, .24, 206)]), ck, F,
        base=dict(x=1.96, y=.02, yaw=180., z=-.10, hR=(.16, -.34, 1.60), bR=(.10, -.20, .96), eR=(-.3, -.8, -.4), jaw=6.), arms="leather", skirt=coat(J_, .78, .24, col=None), seed=15)
    p = clash(v, j, 13, "b"); return v, j, p, ck


def cam_assault(f):
    K_ = [(0, (.62, -3.20, .86), (.62, 0, 1.02), 31), (16, (.66, -3.10, .84), (.68, 0, 1.04), 31), (32, (.80, -2.95, .88), (.90, 0, .98), 31), (40, (.95, -2.90, .94), (.95, 0, 1.02), 31), (50, (1.25, -2.55, 1.08), (.70, 0, 1.24), 35), (64, (1.60, -2.05, 1.22), (.60, 0, 1.36), 40)]
    g = lambda i, n: C._track([(k[0], *np.atleast_1d(k[i])) for k in K_], f, n); return g(1, 3), g(2, 3), 0., float(g(3, 1)[0])


@shot("s00c", row="s00", at=150, frames=62)
def s00c(c, F):
    """Full figures from the side: the feet, the hips and the blade are all in the picture. Parry with sparks, lunge, recoil."""
    v, j, p, ck = assault(F); T = [big(-5.4, 6.4, -60, .35, "bell2", 3, .4), big(.6, 8.2, -95, .6, "round", 5, .4), big(6.2, 5.6, -130, .2, "bell2", 5, .4), big(9.6, .5, 180, .7, "bell2", 3, .35), big(-9.6, 1.0, 0, .5, "round", 5, .35)]
    e = field(c, F, [(.6, -3.2, .9), (1.7, -2.0, 1.2)], T, burn=[(-3.4, 4.6, .1, 1.4), (4.6, 4.4, .2, 1.6)], look=(.7, 0), runners=[("azap", "run", 2.4, 4.4, 150, 1), ("janissary", "attack", -2.2, 3.8, 20, 1), ("azap", "run", 5.4, 2.4, 40, 14)], face=[((1.4, -2.4, 1.6), 20)], key=(1.2, -3.2, 2.2), rim=(-2.6, 3.4, 3.8), smoke_=[(-2, 6, 1.2, 6, .4, .5), (5, 6, 1.3, 7, -.4, .5)])
    put(v.build(c, "vlad"), j.build(c, "jan2"), *FX.sparks_at(c, p, int(ck.film(13)) + 1, F, seed=7)); cam(F, cam_assault, kicks=[(14, 1.2), (31, 1.), (41, .4)], amp=.014, deg=.45); GRADE(); return e


# ------------------------------------------------------------------ s00d: bind, beat, riposte; time stops with the point a hand from his chest
STOP = 45.72
def duel(F):
    ck = Clock([(9, 2), (30, 2), (STOP, 999)])
    v = Fighter(("vlad", "fight"), [
        (8, "hit", dict(prot=(12, 7, 0))), (24, "io", dict(prot=(4, 9, 0))), (29, "hit", dict(prot=(16, 6, 0))), (37, "io", dict(prot=(-26, 6, 0))), (44, "hit", dict(prot=(18, 13, 0))),
        (4, "io", dict(hR=(.28, -.44, 1.18), bR=(.58, -.36, .72), cro=(-16, 2, 0), x=-.96)),
        (9, "hit", dict(hR=(.48, -.12, 1.16), bR=(.62, .22, .74), cro=(10, 8, 0), x=-.70, z=-.20, jaw=8., hL=(-.06, .38, 1.02))),                              # the blades meet: bind
        (17, "io", dict(hR=(.45, -.12, 1.25), bR=(.56, .22, .80), x=-.60, z=-.23, cro=(6, 10, 0))), (24, "io", dict(hR=(.43, -.14, 1.20), bR=(.58, .16, .80), x=-.44, z=-.21, cro=(-4, 9, 0))),   # weight against weight
        (30, "hit", dict(hR=(.46, .00, 1.20), bR=(.56, .52, .64), cro=(14, 6, 0), x=-.42, z=-.18, jaw=4.)),                                                  # beats the other blade aside
        (38, "io", dict(hR=(.12, -.38, 1.02), bR=(.96, .12, .12), cro=(-16, 7, 0), z=-.21, x=-.38, hL=(.30, .28, 1.20), eR=(-.8, -.45, -.4))),                  # chambers
        (46, "hit", dict(hR=(.58, -.10, 1.02), bR=(.97, .22, .15), cro=(20, 7, 0), z=-.26, x=-.04, hL=(-.22, .44, 1.08), eR=(-.3, -.6, -.7), hro=(-14, -6, 0), jaw=12.))],   # the riposte
        Feet(-.62, .16, 10, [(2, 9, -.36, .17, 8), (18, 24, -.16, .17, 8), (39, 46, .48, .16, 6)]), Feet(-1.30, -.20, -40, [(10, 17, -.98, -.21, -40), (31, 37, -.78, -.21, -40)]), ck, F,
        base=dict(x=-1.02, z=-.15, hR=(.28, -.44, 1.14), bR=(.58, -.38, .70), brow=-1.6), arms="mail", cape=dict(CAPE, wind=(-1.4, .2, .1)), skirt=coat(("vlad", "fight"), .56, .17), seed=3, blood=.34)
    m = Fighter(("mehmed", None), [
        (8, "hit", dict(prot=(12, 7, 0))), (24, "io", dict(prot=(2, 6, 0))),
        (4, "io", dict(hR=(.20, -.40, 1.18), bR=(.46, -.30, .83), cro=(-16, 2, 0), x=.94)),
        (9, "hit", dict(hR=(.48, -.12, 1.16), bR=(.62, .24, .74), cro=(10, 8, 0), x=.70, z=-.18, jaw=8.)),
        (17, "io", dict(hR=(.44, -.12, 1.25), bR=(.56, .24, .79), x=.66, z=-.20, cro=(6, 8, 0))), (24, "io", dict(hR=(.42, -.12, 1.20), bR=(.58, .20, .79), x=.82, z=-.18, cro=(0, 6, 0))), (30, "hit", dict(hR=(.44, -.12, 1.20), x=.86)),
        (36, "out", dict(hR=(.02, -.62, 1.28), bR=(.10, -.80, .58), cro=(-6, -10, 0), prot=(-2, -4, 0), hL=(-.02, .46, 1.02), hro=(14, 0, 0), x=1.14, z=-.13, jaw=10., brow=.6)),                     # his guard is open
        (46, "io", dict(hR=(-.04, -.62, 1.22), cro=(6, -14, 0), prot=(4, -8, 0), x=1.50, z=-.17, hro=(18, 8, 0), hL=(-.10, .48, 1.04), blink=0.))],
        Feet(.62, -.16, 190, [(2, 9, .36, -.17, 188), (17, 24, .54, -.17, 188), (32, 39, 1.04, -.18, 188)]), Feet(1.30, .20, 220, [(11, 18, 1.06, .21, 220), (35, 44, 1.94, .22, 220)]), ck, F,
        base=dict(x=1.02, yaw=180., z=-.14, hR=(.24, -.38, 1.14), bR=(.48, -.32, .82), hL=(.18, .28, 1.00), eL=(-.3, .45, -.9), brow=-1.8), arms="robe", skirt=dict(coat(("mehmed", None), .84, .30), n=17), seed=4, off_hand="fist")
    p = clash(v, m, 9, "both"); [clash(v, m, t, "both") for t in (14, 19, 24)]; q = clash(v, m, 30, "b"); J = m.solve(STOP); ch = J["o"] + J["Rw"] @ ((J["W"] + J["Rc"] @ A(.15, 0, .20)) * J["k"]); tip = v.blade(STOP, 1.); print(f"POINT to chest: {np.linalg.norm(tip - ch) * 100:.0f} cm, tip {tip.round(2)}, chest {ch.round(2)}"); return v, m, p, q, ck


def cam_duel(f):
    K_ = [(0, (-.15, -3.05, 1.00), (0, 0, 1.22), 34), (12, (-.05, -2.70, 1.02), (0, 0, 1.24), 35), (27, (.14, -2.45, 1.08), (.12, 0, 1.28), 36), (36, (.34, -2.75, 1.00), (.32, 0, 1.18), 34), (49, (.70, -3.00, .94), (.66, 0, 1.12), 33), (64, (.76, -2.74, .96), (.72, 0, 1.13), 33)]
    g = lambda i, n: C._track([(k[0], *np.atleast_1d(k[i])) for k in K_], f, n); return g(1, 3), g(2, 3), 0., float(g(3, 1)[0])


@shot("s00d", row="s00", at=212, frames=64)
def s00d(c, F):
    """The duel of the plan: bind, beat, riposte. Time stops with the point a hand's breadth from the sultan's chest; only the embers and the camera still move."""
    v, m, p, q, ck = duel(F); T = [big(-6.8, 6.8, -60, .35, "bell2", 3, .4), big(-.2, 9.2, -90, .3, "sultan_round", 0, .4), big(7.4, 6.6, -120, .6, "bell2", 5, .4), big(12, 2, 180, .8, "round", 5, .35), big(-12, 2.5, 0, .15, "round", 3, .35)]; T[1]["dye"] = (.115, .004, .004)
    e = field(c, F, [(0, -3.0, 1.), (.4, -2.6, 1.1)], T, burn=[(-3.6, 5.2, .1, 1.7), (3.9, 5.0, .1, 1.6)], look=(0, 0), runners=[("janissary", "attack", 3.4, 3.4, 190, 1), ("azap", "run", -2.0, 4.4, 160, 1), ("janissary", "attack", -5.4, 3.2, 10, 1)], face=[((0, -2.2, .9), 22)], key=(-.4, -3.6, 1.7), rim=(3.0, 3.2, 3.8), smoke_=[(-1, 7, 1.4, 7, .3, .5), (4, 8, 1.4, 7, -.3, .5)])
    put(v.build(c, "vlad"), m.build(c, "mehmed"), *FX.sparks_at(c, p, int(ck.film(9)) + 1, F, seed=9), *FX.sparks_at(c, q, int(ck.film(30)) + 1, F, seed=11, count=80)); cam(F, cam_duel, kicks=[(10, 1.2), (33, 1.)], amp=.011, deg=.38); GRADE(); return e


if __name__ == "__main__": main()
