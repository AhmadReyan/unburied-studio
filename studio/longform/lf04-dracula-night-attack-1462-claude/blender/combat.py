"""Real duels for any shot (Reyan, 2026-12-27, phase 2). The moves are the ones approved in the opening, for any two men, at any place, starting at any frame.
    import combat                                       # inside the shot function: at the top of a shots file it would make every clip of that file out of date
    combat.stage(c, F, "d1", "lunge", "wal0", "jan_red", at=(x, y), heading=90, t0=20)
kinds:  lunge = a parries, lunges and runs b through, b falls (62 frames)      knock = a turns b's shield strike aside, b is thrown down (45)
        bind  = blades lock, a beats b's blade aside and thrusts, b springs back, both are in guard again (62, n = how often)     caps = two men meet blade on blade, see each other, lower (s43)
a stands at `at` and looks along `heading` (degrees from +X); b stands about 1.5 m in front of him. Prints the film frames of the blows for the sound."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import build_cast as C
import fight as X
from fight import Fighter, Feet, Clock, clash, A

J0 = C.HEROES[("janissary", None)]; JF = {**J0, "K": {**J0["K"], "trouser": 0, "tcol": (.022, .040, .085)}}
C.HEROES[("janissary", "c_red")] = JF
C.HEROES[("janissary", "c_green")] = {**JF, "dye": ((.034, .074, .040), (.27, .21, .12))}
C.HEROES[("janissary", "c_blue")] = {**JF, "dye": ((.024, .040, .095), (.27, .21, .12))}
C.HEROES[("wallach", "c0")] = C.P_("prisoner", ((.13, .10, .06), (.07, .055, .042)), ("furcap", "shortbeard", "moustache"), bulk=1.05, skirt=.46, quilt=1, baggy=1.0, boot=(.05, .03, .02), sashcol=(.07, .04, .025))
C.HEROES[("wallach", "c1")] = C.P_("old_villager", ((.055, .062, .075), (.08, .05, .03)), ("feltcap", "shortbeard", "moustache"), bulk=1.05, skirt=.46, baggy=1.0, boot=(.05, .03, .02), sashcol=(.07, .04, .025), plate="mail")


def coat(who, len_, flare): return dict(n=15, m=44, len=len_, flare=flare, col=tuple(C.HEROES[who]["dye"][0]), fine=2)
def jan(k): w = ("janissary", k); return dict(who=w, arms="leather", weapon="kilij", skirt=coat(w, .78, .24))
def wal(k, arms): w = ("wallach", k); return dict(who=w, arms=arms, weapon="sword", skirt=coat(w, .52, .16))
CAST = dict(jan_red=jan("c_red"), jan_green=jan("c_green"), jan_blue=jan("c_blue"), wal0=wal("c0", "cloth"), wal1=wal("c1", "mail"))


class At(Clock):
    """A clock that starts at film frame t0; before that the men stand in guard."""
    def __init__(s, stops, t0): super().__init__(stops); s.t0 = t0
    def __call__(s, f): return super().__call__(f - s.t0)
    def film(s, t): return s.t0 + super().film(t)


def many(keys, n, step): return [(t + i * step, e, d) for i in range(n) for t, e, d in keys]
def steps(st, n, step): return [(a + i * step, b + i * step, *p) for i in range(n) for a, b, *p in st]


def lunge(F, a, b, t0, n=1):
    ck = At([(13, 2), (28, 2)], t0)
    v = Fighter(keys=[
        (6, "io", dict(prot=(-18, 4, 0))), (12, "hit", dict(prot=(8, 6, 0))), (20, "io", dict(prot=(-26, 5, 0))), (26, "hit", dict(prot=(20, 12, 0))), (36, "out", dict(prot=(-10, 4, 0))), (48, "back", dict(prot=(0, 4, 0))),
        (7, "io", dict(hR=(.26, -.40, 1.10), bR=(.62, -.30, .72), cro=(-14, 8, 0), z=-.20, x=-.06)), (13, "hit", dict(hR=(.46, -.16, 1.36), bR=(.34, .42, .84), cro=(10, 2, 0), z=-.17, x=.04, jaw=6., hL=(-.10, .40, 1.04))),
        (16, "out", dict(hR=(.44, -.20, 1.33), x=.02, z=-.20)), (22, "io", dict(hR=(.10, -.38, 1.00), bR=(.96, .16, .14), cro=(-20, 8, 0), z=-.22, x=.12, hL=(.36, .24, 1.26), eR=(-.8, -.45, -.4), jaw=2.)),
        (28, "hit", dict(hR=(.58, -.12, 1.00), bR=(.985, .06, .12), cro=(20, 8, 0), z=-.25, x=.52, hL=(-.22, .44, 1.08), eR=(-.3, -.6, -.7), hro=(-14, -6, 0), jaw=11.)), (32, "lin", dict(hR=(.59, -.12, .99), x=.55, z=-.26)),
        (39, "hit", dict(hR=(.14, -.50, .92), bR=(.88, -.44, .02), cro=(-18, 2, 0), z=-.15, x=.40, jaw=0., hL=(.14, .34, 1.12))), (50, "back", dict(hR=(.30, -.46, 1.02), bR=(.74, -.60, .30), cro=(-4, 6, 0), z=-.14, x=.46, hro=(-8, -4, 0))), (62, "io", dict(hro=(14, -4, 0), x=.50))],
        feetL=Feet(.04, .16, 10, [(0, 7, .34, .16, 10), (22, 29, 1.02, .16, 6), (36, 44, .84, .17, 8)]), feetR=Feet(-.62, -.20, -42, [(4, 11, -.36, -.20, -42), (40, 50, .02, -.21, -36)]), clock=ck, F=F,
        base=dict(x=-.34, hR=(.24, -.38, 1.12), bR=(.60, -.30, .74), z=-.15, brow=-1.6), seed=13, **a)
    j = Fighter(keys=[
        (6, "io", dict(hR=(.06, -.30, 1.76), bR=(-.10, -.20, .97), cro=(-24, -6, 0), x=1.62)), (11, "hit", dict(prot=(14, 6, 0))), (13, "hit", dict(hR=(.48, -.10, 1.50), bR=(.80, .32, .50), cro=(14, 12, 0), x=1.46, z=-.14, jaw=9.)),
        (19, "out", dict(hR=(.26, -.50, 1.42), bR=(.30, -.80, .52), cro=(-30, -4, 0), prot=(-10, 0, 0), x=1.60, jaw=4.)), (28, "hit", dict(x=1.86, cro=(-16, 4, 0))),
        (32, "out", dict(cro=(-4, 26, 0), hro=(0, -14, 0), x=2.00, z=-.20, jaw=14., brow=1.4, hR=(.22, -.44, 1.08), bR=(.40, -.62, -.50), hL=(.30, .10, 1.10))),
        (42, "io", dict(x=2.30, z=-.42, prot=(6, -14, 0), hL=(.22, .24, .92), hR=(.16, -.46, .82))), (52, "hit", dict(x=2.56, z=-.78, prot=(10, -72, 0), cro=(0, 0, 0), hL=(-.10, .54, .34), hR=(-.10, -.56, .30), bR=(.3, -.9, .05), blink=1.)), (57, "back", dict(z=-.81))],
        feetL=Feet(1.28, -.16, 190, [(2, 11, 1.04, -.15, 186), (17, 24, 1.54, -.18, 190), (32, 40, 2.00, -.18, 188)]), feetR=Feet(1.96, .18, 208, [(20, 27, 2.24, .20, 206), (34, 43, 2.44, .24, 206)]), clock=ck, F=F,
        base=dict(x=1.96, y=.02, yaw=180., z=-.10, hR=(.16, -.34, 1.60), bR=(.10, -.20, .96), eR=(-.3, -.8, -.4), jaw=6.), seed=15, **b)
    p = clash(v, j, 13, "b"); return v, j, [(p, 13)], [("clash", 13), ("stab", 29), ("thud", 52)], ck


def on_shield(m, a, t):
    for _ in range(6):
        J = a.solve(t); sh, el, wr, fd = J["H"]["L"]; n = np.cross(fd, A(0, 0, 1)); n = n / np.linalg.norm(n); n = n if n @ (J["Rc"][:, 0] + .4 * J["Rc"][:, 1]) > 0 else -n; face = J["o"] + J["Rw"] @ ((el * .45 + wr * .55 + n * .105) * J["k"]); N = J["Rw"] @ n; q = m.blade(t, .80); d = float((q - face) @ N)
        if abs(d) < .008: break
        m.shift(t, -N * d, 6., 6.)
    print(f"SHIELD t={t}: blade {d * 100:.1f} cm from the face"); return q


def knock(F, a, b, t0, n=1):
    ck = At([(13, 2)], t0)
    m = Fighter(keys=[
        (6, "io", dict(prot=(-20, 4, 0))), (12, "hit", dict(prot=(12, 8, 0))), (22, "out", dict(prot=(22, 5, 0))), (36, "back", dict(prot=(0, 4, 0))),
        (8, "io", dict(hR=(-.04, -.50, 1.02), bR=(.10, -.96, .02), cro=(-30, 10, 0), z=-.24, x=-.14, hL=(.20, .30, 1.10))), (13, "hit", dict(hR=(.48, -.20, 1.00), bR=(.92, .10, .24), cro=(14, 4, 0), x=.02, z=-.17, jaw=8., hL=(.06, .34, 1.02))),
        (21, "out", dict(hR=(.46, .10, 1.08), bR=(.62, .62, .46), cro=(28, 2, 0), jaw=3., x=.10)), (36, "back", dict(hR=(.30, -.36, 1.04), bR=(.76, -.38, .46), cro=(0, 6, 0), x=.30, z=-.15, jaw=0., hL=(.06, .36, .98)))],
        feetL=Feet(.30, .17, 14, [(5, 12, .46, .19, 10), (24, 33, .74, .19, 6)]), feetR=Feet(-.30, -.22, -40, [(26, 36, .02, -.21, -30)]), clock=ck, F=F,
        base=dict(hR=(.16, -.44, 1.08), bR=(.50, -.70, .40), z=-.18, x=-.08, brow=-1.4), seed=4, off_hand="fist", **a)
    w = Fighter(keys=[
        (5, "io", dict(hL=(.20, .16, 1.24), cro=(22, 2, 0), prot=(14, 4, 0), x=1.86)), (12, "hit", dict(prot=(-14, 10, 0))), (13, "hit", dict(hL=(.50, .08, 1.30), cro=(-18, 14, 0), x=1.44, z=-.20, jaw=9.)),
        (19, "out", dict(hL=(.16, .62, 1.56), hR=(-.10, -.56, 1.30), bR=(.10, -.80, .50), cro=(34, -22, 0), prot=(18, -10, 0), x=1.84, z=-.13, jaw=14., brow=1.3)), (26, "lin", dict(x=2.42, z=-.22, prot=(8, -22, 0), cro=(22, -14, 0), hro=(0, 12, 0), hL=(.24, .56, 1.44), hR=(.12, -.60, 1.26))),
        (35, "hit", dict(x=2.92, z=-.76, prot=(4, -70, 0), cro=(8, 0, 0), hro=(0, 26, 0), hL=(.10, .56, .70), hR=(.0, -.62, .52), jaw=6.)), (40, "back", dict(z=-.80, prot=(4, -78, 0)))],
        feetL=Feet(1.52, .16, 190, [(4, 12, 1.18, .15, 186), (15, 21, 1.72, .18, 186), (25, 32, 2.24, .20, 184)]), feetR=Feet(2.22, -.18, 160, [(5, 13, 1.96, -.18, 164), (18, 26, 2.44, -.22, 164)]), clock=ck, F=F,
        base=dict(x=1.98, yaw=180., z=-.14, hL=(.34, .10, 1.28), hR=(.04, -.40, 1.28), bR=(.30, -.30, .90), jaw=5.), seed=6, shield=True, **b)
    p = on_shield(m, w, 13); return m, w, [(p, 13)], [("shield", 13), ("thud", 36)], ck


def bind(F, a, b, t0, n=1):
    S_ = 64; ck = At([(t + i * S_, 2) for i in range(n) for t in (9, 30)], t0); g1 = dict(x=-1.02, z=-.15, hR=(.28, -.44, 1.14), bR=(.58, -.38, .70), cro=(0, 6, 0), prot=(0, 4, 0), hro=(0, -4, 0), hL=(.22, .26, 1.16), eR=(-.25, -.75, -.6), jaw=0.); g2 = dict(x=1.02, z=-.14, hR=(.24, -.38, 1.14), bR=(.48, -.32, .82), cro=(0, 6, 0), prot=(0, 4, 0), hro=(0, -4, 0), hL=(.18, .28, 1.00), jaw=0., brow=-1.6)
    v = Fighter(keys=many([
        (8, "hit", dict(prot=(12, 7, 0))), (24, "io", dict(prot=(4, 9, 0))), (29, "hit", dict(prot=(16, 6, 0))), (37, "io", dict(prot=(-26, 6, 0))), (44, "hit", dict(prot=(18, 13, 0))), (4, "io", dict(hR=(.28, -.44, 1.18), bR=(.58, -.36, .72), cro=(-16, 2, 0), x=-.96)),
        (9, "hit", dict(hR=(.48, -.12, 1.16), bR=(.62, .22, .74), cro=(10, 8, 0), x=-.70, z=-.20, jaw=8., hL=(-.06, .38, 1.02))), (17, "io", dict(hR=(.45, -.12, 1.25), bR=(.56, .22, .80), x=-.60, z=-.23, cro=(6, 10, 0))), (24, "io", dict(hR=(.43, -.14, 1.20), bR=(.58, .16, .80), x=-.44, z=-.21, cro=(-4, 9, 0))),
        (30, "hit", dict(hR=(.46, .00, 1.20), bR=(.56, .52, .64), cro=(14, 6, 0), x=-.42, z=-.18, jaw=4.)), (38, "io", dict(hR=(.12, -.38, 1.02), bR=(.96, .12, .12), cro=(-16, 7, 0), z=-.21, x=-.38, hL=(.30, .28, 1.20), eR=(-.8, -.45, -.4))),
        (46, "hit", dict(hR=(.58, -.10, 1.02), bR=(.97, .22, .15), cro=(20, 7, 0), z=-.26, x=-.10, hL=(-.22, .44, 1.08), eR=(-.3, -.6, -.7), hro=(-14, -6, 0), jaw=12.)), (62, "io", g1)], n, S_),
        feetL=Feet(-.62, .16, 10, steps([(2, 9, -.36, .17, 8), (18, 24, -.16, .17, 8), (39, 46, .42, .16, 6), (50, 58, -.62, .16, 10)], n, S_)), feetR=Feet(-1.30, -.20, -40, steps([(10, 17, -.98, -.21, -40), (31, 37, -.78, -.21, -40), (54, 62, -1.30, -.20, -40)], n, S_)), clock=ck, F=F, base={**g1, "brow": -1.6}, seed=3, **a)
    m = Fighter(keys=many([
        (8, "hit", dict(prot=(12, 7, 0))), (24, "io", dict(prot=(2, 6, 0))), (4, "io", dict(hR=(.20, -.40, 1.18), bR=(.46, -.30, .83), cro=(-16, 2, 0), x=.94)), (9, "hit", dict(hR=(.48, -.12, 1.16), bR=(.62, .24, .74), cro=(10, 8, 0), x=.70, z=-.18, jaw=8.)),
        (17, "io", dict(hR=(.44, -.12, 1.25), bR=(.56, .24, .79), x=.66, z=-.20, cro=(6, 8, 0))), (24, "io", dict(hR=(.42, -.12, 1.20), bR=(.58, .20, .79), x=.82, z=-.18, cro=(0, 6, 0))), (30, "hit", dict(hR=(.44, -.12, 1.20), x=.86)),
        (36, "out", dict(hR=(.02, -.62, 1.28), bR=(.10, -.80, .58), cro=(-6, -10, 0), prot=(-2, -4, 0), hL=(-.02, .46, 1.02), hro=(14, 0, 0), x=1.14, z=-.13, jaw=10., brow=.6)), (46, "io", dict(hR=(-.04, -.62, 1.22), cro=(6, -14, 0), prot=(4, -8, 0), x=1.60, z=-.17, hro=(18, 8, 0), hL=(-.10, .48, 1.04))), (62, "io", g2)], n, S_),
        feetL=Feet(.62, -.16, 190, steps([(2, 9, .36, -.17, 188), (17, 24, .54, -.17, 188), (32, 39, 1.08, -.18, 188), (50, 58, .62, -.16, 190)], n, S_)), feetR=Feet(1.30, .20, 220, steps([(11, 18, 1.06, .21, 220), (35, 44, 2.00, .22, 220), (54, 62, 1.30, .20, 220)], n, S_)), clock=ck, F=F, base={**g2, "yaw": 180.}, seed=4, off_hand="fist", **b)
    P = []
    for i in range(n):
        o = i * S_; P.append((clash(v, m, 9 + o, "both"), 9 + o)); [clash(v, m, t + o, "both") for t in (14, 19, 24)]; P.append((clash(v, m, 30 + o, "b"), 30 + o))
    return v, m, P, [("clash", t) for _, t in P], ck


def caps(F, a, b, t0=0, n=1):
    """s43: both rush in and strike, the blades lock, the faces are close; each sees the other's cap. They spring apart, and the blades sink."""
    ck = At([(18, 3)], t0); eye = dict(brow=1.5, jaw=9., blink=0.)
    def man(side, seed, hero, d):
        x = lambda q: side * q; yaw = 0. if side < 0 else 180.; L, R = (.16, -.20) if side < 0 else (-.16, .20); f = lambda e: e if side < 0 else 180 - e
        return Fighter(keys=[
            (10, "io", dict(prot=(-20, 4, 0), hR=(.02, -.36, 1.66), bR=(-.20, -.30, .93), cro=(-26, -4, 0), x=x(.86), z=-.14, jaw=8.)), (16, "hit", dict(prot=(12, 7, 0))),
            (18, "hit", dict(hR=(.46, -.12, 1.26), bR=(.60, .24, .76), cro=(12, 9, 0), x=x(.66), z=-.19, hL=(-.04, .38, 1.04))), (28, "io", dict(hR=(.42, -.12, 1.30), bR=(.52, .24, .82), x=x(.56), z=-.21, cro=(4, 11, 0), prot=(4, 8, 0))), (38 + d, "io", dict(hR=(.41, -.13, 1.28), x=x(.58))),
            (42 + d, "out", dict(hro=(0, -10, 0), eyes=(0., 6.), **eye)),                                                       # sees the cap
            (54 + d, "out", dict(hR=(.22, -.46, 1.14), bR=(.52, -.56, .64), cro=(-8, -6, 0), prot=(-6, -3, 0), x=x(.98), z=-.10, hL=(.24, .32, 1.10), jaw=5.)),        # springs back
            (82 + d, "io", dict(hR=(.16, -.36, .86), bR=(.62, -.20, -.76), cro=(0, 5, 0), prot=(0, 2, 0), z=-.06, hL=(.10, .30, .92), eR=(-.5, -.8, -.2), jaw=2., hro=(0, 2, 0), eyes=(0., 0.))), (108 + d, "io", dict(hro=(0, 15, 0), cro=(0, 10, 0), brow=.8, jaw=0.))],
            feetL=Feet(x(.74), L, f(10), [(11, 18, x(.34), L, f(8)), (49 + d, 57 + d, x(.80), L, f(10))]), feetR=Feet(x(1.44), R, f(-40), [(4, 11, x(1.02), R, f(-40)), (42 + d, 49 + d, x(1.30), R, f(-34))]), clock=ck, F=F,
            base=dict(x=x(1.16), yaw=yaw, hR=(.24, -.40, 1.16), bR=(.50, -.36, .79), z=-.13, brow=-1.5), seed=seed, **hero)
    v, m = man(-1, 3, a, 0), man(1, 8, b, 4); p = clash(v, m, 18, "both"); [clash(v, m, t, "both") for t in (23, 28, 33, 38)]; return v, m, [(p, 18)], [("clash", 18)], ck


def blend_in(fire=True):
    """The fighters' own cloth, leather, skin and steel get what every other soldier has: the camp's painted firelight and the distance haze. Call after K.camp()."""
    import kit, build_camp as K
    for m in X.materials():
        if m.get("blended"): continue
        m["blended"] = 1
        if fire and "camp_glow_in" in bpy.data.images and bpy.context.scene.get("camp_night"): K.fire_light(m, .9, rim=.12)
        out = next(x for x in m.node_tree.nodes if x.type == "OUTPUT_MATERIAL"); s = out.inputs[0].links[0].from_socket
        if s.node.type == "MIX_SHADER": continue
        n = kit._N(m); d = n("ShaderNodeCameraData").outputs["View Distance"]; f = n.math("SUBTRACT", 1., n.math("EXPONENT", n.math("DIVIDE", d, -kit.HAZE_DIST))); e = n("ShaderNodeEmission", Color=kit._rgba(kit.HAZE), Strength=.75)
        m.node_tree.links.new(n("ShaderNodeMixShader", i0=f, i1=s, i2=e.outputs[0]).outputs[0], out.inputs[0])


KINDS = dict(lunge=lunge, knock=knock, bind=bind, caps=caps)
def stage(c, F, name, kind, a, b, at, heading, t0=0, n=1, spark=90, flash=40., fire=True, build=True):
    print(f"--- {name}: {kind}"); v, m, P, blows, ck = KINDS[kind](F, {**CAST[a]}, {**CAST[b]}, t0, n); hits = [(k, round(ck.film(t)) + 1) for k, t in blows]; print(f"BLOWS {name}", hits)
    if not build: return v, m, ck
    e = bpy.data.objects.new(f"duel_{name}", None); c.objects.link(e); e.location = (at[0], at[1], at[2] if len(at) > 2 else 0.); e.rotation_euler = (0, 0, math.radians(heading)); obs = [v.build(c, f"{name}_a_{t0}"), m.build(c, f"{name}_b_{t0}")]
    for i, (p, t) in enumerate(P): obs += X.sparks_at(c, p, int(ck.film(t)) + 1, F, count=spark, seed=7 + i, light=flash)
    for o in obs: o.parent = e
    blend_in(fire)
    return obs


def check(v, m, ck, F):
    """Frames where a wrist is impossible, or a blade is inside a head or chest; no render."""
    bad = {}
    for f in range(1, F + 1):
        t = ck(f)
        for nm, a, b in (("a", v, m), ("b", m, v)):
            J = a.solve(t); w = math.degrees(math.acos(float(np.clip(J["H"]["R"][3] @ J["M"][:, 2], -1, 1)))); p, q = a.blade(t)
            if w > 108: bad.setdefault(f"{nm} wrist", []).append(f)
            for who, o in (("own", a), ("other", b)):
                K = o.solve(t); h = K["o"] + K["Rw"] @ ((K["W"] + K["Rc"] @ A(.02, 0, .52)) * K["k"]); ch = K["o"] + K["Rw"] @ ((K["W"] + K["Rc"] @ A(0, 0, .18)) * K["k"])
                for part, z, r in (("head", h, .12), ("chest", ch, .14)):
                    if np.linalg.norm(z - (p + (q - p) * np.clip((z - p) @ (q - p) / ((q - p) @ (q - p)), 0, 1))) < r: bad.setdefault(f"{nm} blade in {who} {part}", []).append(f)
    print("CHECK", {k: (len(x), x[0], x[-1]) for k, x in bad.items()} or "clean")


if __name__ == "__main__":
    import kit; kit.reset(); W = [("lunge", "wal1", "jan_red", 1), ("lunge", "jan_green", "wal0", 1), ("knock", "jan_red", "wal0", 1), ("bind", "wal0", "jan_blue", 2), ("bind", "jan_red", "wal1", 1), ("caps", "jan_green", "jan_red", 1)]
    for i, (k, a, b, n) in enumerate(W): v, m, ck = stage(None, 128, f"t{i}_{a}_{b}", k, a, b, (0, 0), 0, 0, n, build=False); check(v, m, ck, 128)
