"""LF04 cavalry: horses, Wallachian and Ottoman riders, dismounted men with horses, riderless horses; loops, one-shot clips, paths, torch light.

    import build_cavalry as H                                                   # set kit.HAZE, kit.HAZE_DIST 
    # With build_camp: K.light(), then K.camp(), then the riders; they then also receive the camp's firelight.
    ch = H.charge(coll, H.lanes(60, seed=1), gait="gallop", heading=0)          # straight ahead, any number (the approved charge)
    rd = H.ride(coll, H.lanes(40), F, path=[(0, 0), (60, 5), (120, 30)])        # the same crowd along a curve
    rd = H.ride(coll, [H.one("w_torch")], F, acts=(("gallop", 40), "wheel", "gallop"))            # loops and clips, no pose jump
    H.ride(coll, [H.one("lead_o", coat=8, horse=3)], F, acts=("led",))                            # a man on foot leading his horse
    H.ride(coll, [H.one("saddle", horse=1)], F, acts=(("walk", 90), "halt", "stand"))             # a riderless horse walks up and stops

PUBLIC FUNCTIONS
    lanes(count, seed, x, y, lane, gap, seconds, k, torches, clear, gait, wedge, ragged, variants, coats)   loose files of riders along +X, nobody in step
          variants: WALLACHIANS (default) or OTTOMANS or a tuple of KIT numbers;  coats: WOOL (default) or SILK
    one(v, x, y, coat, horse, mirror, k, phase, hero=True)     a single rider; v = a KIT name (Radu and the sultan bring their own robe colour)
    charge(coll, men, gait, heading, origin, start, lod, glow, dust, travel, name, near) -> Charge        straight lines only
    ride(coll, men, F, path, s0, heading, origin, acts, start, ground, lod, glow, name) -> Ride            paths, clips, uneven ground; see its docstring
    Charge / Ride:  .at(i, frame)  .torch_at(i, frame)  .men  .ob      (Ride also .yaw(i, frame), radians)
    lamps(coll, ch, [i, ...], F, power, reach)       real shadowless lamps that ride with those torches (light ground, tents, standing men)
    clearance([ch, ...], F, fixed=[(x, y, radius)])  prints and returns the closest approach over the shot
    haze_cards(coll, cards, face, F)                 drifting smoke lit by fires, far from the lens
    frames(clip)                                     length of a clip in film frames
    bake(what, gait, v, lod), tris(...)              the mesh library;  noise_image(), cloud(n, u, v, size, du, dv)  cheap moving smoke for materials
GAITS  gallop 10 m/s, canter 5.6, trot 3.6, walk 1.5, stand, led (man on foot, 1.15 m/s; only for lead_* carry_* foot_torch). Speed = that x k, k = the rider's size.
CLIPS  wheel, wheel_r (gallop, turns about, gallop) | rear, rear_r (gallop, stops, rears, stand) | halt (walk to stand) | start (stand to walk)
       turn_away, turn_away_r (stand, turns about, walks off) | spring (stand to gallop).   "" turns left, "_r" right.
KIT    w_torch w_torch_low w_torch_out w_spear w_lance w_sabre w_sabre_fwd w_sabre_rest w_sabre_helm w_plain w_helm w_low w_horn w_cloak
       o_lance o_sabre o_plain o_helm o_banner o_noble (Radu: FROM BEHIND ONLY) o_sultan (small in the frame) | vlad_plain (backs and distance; near shots: build_cast)
       saddle saddle_red bare (no rider) | lead_w lead_o (leads the horse) carry_o carry_o2 (saddle on his shoulder), foot_torch (a Wallachian on foot with a torch; for these HIDE the horse with horse=None in ride())
DISTANCE  lod 2 beyond 35 m, 1 beyond 13 m, 0 nearer, 3 (hero=True) nearer than 4 m and never longer than a pass. Faces are build_soldiers faces: no close-ups.

HOW: horse and rider are baked apart, one mesh per pose, and instanced by geometry nodes at the same phase, so any rider can sit
on any coat. The loops hold 2 poses per film frame. Riders are lit by their two nearest torches in the SHADER (no lamps).
A larger horse takes a longer stride at the same cadence, so size and speed go together and the hooves still do not slide.
In a clip every hoof gets a fixed place on the ground for each stance; loops and clips are the same function of speed, so they meet exactly.
SOURCES  footfall of the transverse gallop (hind, hind, fore, leading fore, then the gathered suspension) after Muybridge; clothes: research/visuals.md 1.3 (INFERRED).
"""
import math, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import kit
import build_soldiers as S
from build_rider import TRUNK, _body, _smooth_line

V = S.V
PI = math.pi
# n poses per loop, step = poses per film frame (2 unless given), speed m/s. duty here overrides the table in params().
GAITS = {"gallop": dict(n=30, v=10.0), "canter": dict(n=40, v=5.6), "trot": dict(n=42, v=3.6), "walk": dict(n=60, v=1.5), "stand": dict(n=90, v=0., step=.5), "led": dict(n=2 * S.FRAMES["march"], v=S.SPEED["march"])}
STEP = 2
def _step(g): return GAITS[g].get("step", STEP)
QUAL = (1., .5, .3, 1.6); HERO = 3
LEATHER = (.050, .022, .012)


# ------------------------------------------------------------------ the horse's motion
def hump(ph, at): return math.cos(2 * PI * (ph - at))


def spline(u, K):
    """Catmull-Rom through rows (u, a, b, ...)."""
    K = np.asarray(K, float); i = int(np.clip(np.searchsorted(K[:, 0], u, "right") - 1, 0, len(K) - 2)); h = K[i + 1, 0] - K[i, 0]; t = (u - K[i, 0]) / h
    def m(j): a, b = max(0, j - 1), min(len(K) - 1, j + 1); return (K[b, 1:] - K[a, 1:]) / (K[b, 0] - K[a, 0]) * h
    p, q = K[i, 1:], K[i + 1, 1:]
    return (2 * t ** 3 - 3 * t * t + 1) * p + (t ** 3 - 2 * t * t + t) * m(i) + (3 * t * t - 2 * t ** 3) * q + (t ** 3 - t * t) * m(i + 1)


# everything that changes with speed (m/s); the columns at 5.6 and 10 are the approved canter and gallop
_V = (0., 1.5, 3.6, 5.6, 10.)
_TAB = dict(T=(1.1, 1., .70, .6667, .5), duty=(.66, .62, .44, .32, .24), pitch=(0, 0, .6, 3.4, 3.6), bob=(0, 0, 0, .035, .040), bob2=(0, .013, .028, 0, 0), flex=(0, 0, 1., 6., 8.), drop=(0, .012, .025, .045, .055), roll=(0, 1.5, .6, .5, .5),
            neck=(-2, 5., 2., 8., 23.), nod=(0, 0, 0, 5., 6.), nod2=(0, 3.6, 1.5, 0, 0), air=(0, .06, .30, .75, 1.), prot=(-3., 1., 6., 7., 22.), cro=(4., 5., 6., 7., 16.), hro=(-3., -5., -8., -10., -30.), osc=(0, .3, .8, 1., 1.),
            o0=(0, 0, 0, 0, 0), o1=(.5, .5, .5, .24, .12), o2=(.25, .25, .5, .27, .32), o3=(.75, .75, 1., .52, .46))
def params(v): return {k: float(np.interp(v, _V, t)) for k, t in _TAB.items()}


def hoof(ph, g, fore):
    """(x from home, height, hoof pitch). On the ground x runs back at exactly the horse's speed. g: v, T, duty."""
    v, T, d = g["v"], g["T"], g["duty"]; h = v * T * d / 2; ph %= 1.; w = S.ss((v - 3.) / 2.4); slow = fast = (0., 0., 0.)
    if w < 1:
        slow = S.foot(ph, v, T, d, h, float(np.interp(v, _V[:3], (.06, .10, .17))), 62 if fore else 50, 28)
    if w > 0:
        heel = 38 if fore else 42
        if ph < d: s = ph / d; fast = (h - 2 * h * s, 0., heel * S.ss((s - .55) / .45))
        else:
            u = (ph - d) / (1 - d); k = .72 + .28 * S.ss((v - 5.6) / 2.4)
            K = [(0, -h, 0, heel), (.12, -h - .15, .15 * k, 82), (.30, -h + .12, .43 * k, 118), (.50, -.02, .52 * k, 100), (.68, .46, .42 * k, 48), (.83, h + .14, .20 * k, 2), (.94, h + .09, .05, -10), (1, h, 0, 0)] if fore else \
                [(0, -h, 0, heel), (.12, -h - .17, .13 * k, 74), (.30, -h + .02, .34 * k, 88), (.50, -.08, .37 * k, 62), (.68, .38, .27 * k, 26), (.83, h + .09, .13 * k, 0), (.94, h + .07, .035, -8), (1, h, 0, 0)]
            x, z, p = spline(u, K); fast = (x, max(0., z), p)
    return tuple(a * (1 - w) + b * w for a, b in zip(slow, fast))


LEGS = ((1, 0), (-1, 0), (1, 1), (-1, 1))          # (side, fore): left hind, right hind, left fore, right fore
def home(i, v=10.): y, fore = LEGS[i]; w = S.ss((v - 3.) / 2.4); return V((.50 if fore else -.56) + (.05 if y < 0 else -.05) * w, (.115 if fore else .125) * y, 0)


class Rig:
    """Where every part of the horse is. B: body space -> root space, spine bend, lean and rearing included.
    p = params(speed), ph = phase of the stride, clock = seconds (idle movement), rear / lean = degrees, turn = neck yaw, feet = 4 x (x, y, z, pitch)."""
    HIP = V(-.50, 0, 1.02)
    def __init__(s, p, ph, v, feet, clock=0., rear=0., lean=0., turn=0., brake=0.):
        s.p, s.ph, s.v, s.feet, s.clock, s.rear = p, ph, v, feet, clock, rear; b2 = math.cos(4 * PI * ph + .6); still = 1 - S.ss(v / 1.2); br = math.sin(2 * PI * clock / 3.0)
        s.flex = math.radians(p["flex"] * hump(ph, .93) + .25 * rear * .5); s._Rb = S.rot(0, p["pitch"] * hump(ph, .56) + brake, p["roll"] * hump(ph, .4))
        s.O = V(0, 0, -p["drop"] + p["bob"] * hump(ph, .87) + p["bob2"] * b2 + .003 * br * still)
        s.Rx = S.rot(0, -rear, -lean); s.Ox = V(-.10 * math.sin(math.radians(rear)), 1.1 * math.sin(math.radians(lean)), -.20 * math.sin(math.radians(rear)) - .5 * (1 - math.cos(math.radians(lean)))); s.extra = bool(rear or lean); s.Rb = s.Rx @ s._Rb
        s.piv = V(0, 0, 1.15); s.base = V(.50, 0, 1.20)
        idle = still * (2.6 * math.sin(2 * PI * clock / 6. + .5) + 1.5 * math.sin(2 * PI * clock / 3. + 1)); nod = p["nod"] * hump(ph, .60) + p["nod2"] * math.cos(4 * PI * ph + 1.) + idle - .30 * rear
        s.Rn = S.rot(turn * .6, p["neck"] + nod, 0); s.Rh = S.rot(turn * .5, -(p["neck"] * .95 + p["nod"] * .8 * hump(ph, .66)) + .25 * rear + still * 2 * math.sin(2 * PI * clock / 6. + 2), 0)
        s.air = p["air"]; s.lift = s.air * (.55 + .30 * hump(ph, .70)) + .10 * min(1, rear / 20)

    def B(s, p):
        p = np.asarray(p, float); x, y, z = p[..., 0], p[..., 1], p[..., 2]; sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
        for cx, cz, a in ((-.24, 1.22, -s.flex * sm((-.06 - x) / .40)), (.12, 1.20, .35 * s.flex * sm((x - .02) / .40))):
            c, n = np.cos(a), np.sin(a); dx, dz = x - cx, z - cz; x, z = cx + c * dx + n * dz, cz - n * dx + c * dz
        q = s.O + s.piv + (np.stack([x, y, z], -1) - s.piv) @ s._Rb.T
        return s.HIP + s.Ox + (q - s.HIP) @ s.Rx.T if s.extra else q

    def N(s, p): return s.B(s.base + (np.asarray(p, float) - s.base) @ s.Rn.T)
    POLL = V(1.0, 0, 1.90)
    def H(s, p): return s.N(s.POLL + (np.asarray(p, float) - s.POLL) @ s.Rh.T)


def loop_rig(gait, f):
    """Pose f of a looping clip."""
    g = GAITS[gait]; ph = f / g["n"]; v = g["v"]; p = params(v); p.update({k: g[k] for k in ("duty",) if k in g}); T = g["n"] / _step(gait) / 30; feet = []
    for i, (y, fore) in enumerate(LEGS):
        dx, z, a = hoof(ph - p[f"o{i}"], dict(v=v, T=T, duty=p["duty"]), fore) if v else ((-.07, .05, .04, -.04)[i], 0., 0.); feet.append((*(home(i, v) + V(dx, 0, 0))[:2], z, a))
    return Rig(p, ph if v else .15, v, feet, clock=T * ph * (1 if v else 1))


P0, P1 = V(1.015, 0, 1.945), V(1.385, 0, 1.475); AX = S.unit(P1 - P0); UP = V(-AX[2], 0, AX[0])
STRETCH = {}
PATCH = True                   # soft dark patch on the ground under every horse. Set to False before the first bake on steep or stepped ground.


# muscles of the detailed horse: (x, height on the barrel -1..1, length, breadth, metres)
MUSCLE = [(.42, .15, .09, .35, .017), (.30, -.40, .08, .25, .016), (.215, -.10, .035, .55, -.013), (-.37, -.10, .10, .35, -.020), (-.42, .62, .06, .20, .012), (-.62, .30, .12, .35, .010), (.70, -.25, .06, .35, .018), (.52, .72, .10, .20, -.008), (-.05, .92, .30, .10, -.006)]


def horse(F, gait, f): draw_horse(F, loop_rig(gait, f), gait)


def draw_horse(F, R, tag="", hero=False, patch=True):
    """Coat = dye A, mane and tail = dye B."""
    ph = R.ph; a = 2 * PI * (ph if R.v > .3 else R.clock / 3); B, N, q = R.B, R.N, F.q; coat = dict(slot=S.A, mat=6); hair = dict(slot=S.B_); full = q >= 1
    m = F.seg(28); th = np.linspace(0, 2 * PI, m, endpoint=False); xs = np.unique(np.concatenate([TRUNK[:, 0], np.linspace(-.72, .72, 40) if hero else np.linspace(-.66, .66, 12 if full else 3)])) if q > .4 else TRUNK[::2, 0]; G, paint = [], []
    for x in xs:
        t, b, w = _body(x); b += .05 * min(1, R.v / 5) * max(0, 1 - abs(x + .45) / .4); z = (t + b) / 2; h = (t - b) / 2; c, s = np.cos(th), np.sin(th)       # tucked flank of a running horse
        mus = np.zeros(m)
        if hero:
            for x0, s0, lx, ls, k in MUSCLE: mus += k * math.exp(-((x - x0) / lx) ** 2) * np.exp(-((s - s0) / ls) ** 2)
            mus += .0022 * math.sin(x * 62) * math.exp(-((x + .02) / .17) ** 2) * np.exp(-((s + .05) / .42) ** 2)
        G.append(np.stack([np.full(m, x), (w + mus) * np.sign(c) * abs(c) ** .86 * (1 - .20 * s - .06 * s * s), z + (h + mus * .6) * s], 1)); paint.append(1 + np.clip(mus * 13, -.30, .16))
    G = B(np.array(G)); under = 1 - .28 * np.clip(-np.sin(th), 0, 1) ** 2; F.grid(G, caps=(True, True), shade=under * np.array(paint), **coat)
    Rr = R.Rb @ S.rot(0, -math.degrees(R.flex)); Rf_ = R.Rb @ S.rot(0, .35 * math.degrees(R.flex)); side = V(0, 1, 0)
    for i, (y, fore) in enumerate(LEGS):
        fx, fy, z, p = R.feet[i]; hm = home(i, R.v); dx = fx - hm[0]; dy = fy - hm[1]
        if R.extra: dx = float(((V(fx, fy, z) - R.HIP - R.Ox) @ R.Rx + R.HIP)[0] - hm[0]) if fore else dx       # rearing: measured along the body
        rp = math.radians(max(0, p)); Rf = S.rot(0, p); air = S.ss((z - .02) / .14)
        ho = V(fx + .070 * (1 - math.cos(rp)), fy, z + .072 * math.sin(rp) * max(0., 1 - z / .15)); lean = .062 + .10 * np.clip(dx, -.4, .4) * (1 - air)
        fet = ho + Rf @ V(-lean, 0, .165); sh_ = .45 * np.clip(dy, -.3, .3)
        if fore:
            top = B(V(.41 + .40 * np.clip(dx, -.62, .62), .150 * y + sh_, 1.02 + .05 * max(0, min(dx, .7)))); l1, l2, pole = .478, .392, R.Rx @ V(1, 0, -.1)
            rr = [(0, .118), (.35, .098), (.7, .066), (.92, .056), (1.0, .060), (1.12, .050), (1.3, .036), (1.75, .036), (1.92, .045), (2, .044)]
            if hero: rr = [(0, .122), (.22, .112), (.45, .092), (.7, .064), (.88, .052), (.97, .061), (1.06, .058), (1.16, .044), (1.35, .034), (1.72, .034), (1.9, .046), (2, .044)]
            F.ball(B(V(.47 + .16 * np.clip(dx, -.62, .62), .118 * y, 1.14)), Rf_ @ S.rot(0, -22 - 14 * np.clip(dx, -.62, .62)), (.155, .118, .285), 14, 9, **coat)
        else:
            top = B(V(-.44 + .42 * np.clip(dx, -.62, .62), .165 * y + sh_, 1.00 + .03 * max(0, min(dx, .7)))); l1, l2, pole = .505, .445, S.rot(0, -.4 * R.rear) @ V(-1, 0, .15)
            rr = [(0, .085), (.15, .118), (.35, .114), (.7, .070), (.95, .058), (1.05, .062), (1.2, .050), (1.4, .041), (1.78, .040), (1.93, .049), (2, .047)]
            if hero: rr = [(0, .085), (.15, .120), (.32, .118), (.52, .092), (.74, .060), (.93, .052), (1.03, .062), (1.14, .054), (1.32, .040), (1.74, .038), (1.92, .050), (2, .047)]
            F.ball(B(V(-.55 + .08 * dx, .130 * y, 1.19)), Rr @ S.rot(0, 14 - 14 * np.clip(dx, -.62, .62)), (.215, .140, .275), 14, 9, **coat); F.ball(top + V(0, -.012 * y, .02), S.rot(0, 20), (.128, .108, .150), 12, 8, **coat)
        L = np.linalg.norm(fet - top) / (l1 + l2); STRETCH[(tag, i)] = max(STRETCH.get((tag, i), 0), L)
        k = S.ik(top, fet, l1, l2, pole)
        if not fore: F.ball(k + V(-.022, 0, .030), S.frame_z(top - k, V(1, 0, 0)), (.034, .028, .055), 7, 5, shade=.7, **coat)
        t = np.linspace(0, 2, 24 if hero else 15 if full else 8 if q > .4 else 6); w = np.clip((t - .85) / .5, 0, 1)[:, None]
        S.limb(F, top, k, fet, 0, 2, len(t), rr, 12, side, caps=(False, False), shade=1 - .68 * w, **coat)
        if hero:               # tendon behind the cannon bone, knee cap
            d = S.unit(fet - k); bk = S.unit(np.cross(d, side)) * (1 if np.cross(d, side)[0] < 0 else -1); F.tube([k + d * .05 + bk * .030, k * .5 + fet * .5 + bk * .036, fet + bk * .034 - d * .02], .013, 7, shade=.30, **coat)
        cor = ho + Rf @ V(-.012, 0, .078)
        F.loft(np.array([fet + Rf @ V(-.012, 0, .02), fet, fet * .5 + cor * .5, cor]), -side, np.cross(S.unit(cor - fet), -side), (.044, .047, .040, .050), (.046, .050, .044, .056), 10, shade=.32, caps=(False, False), **coat)
        F.loft([ho + Rf @ V(x, 0, z_) for x, z_ in ((-.012, .082), (0, .05), (.012, .0))], Rf[:, 0], -Rf[:, 1], (.056, .064, .074), (.050, .057, .064), 11, col=(.050, .040, .032))
    # neck
    k = 18 if hero else 11 if full else 6; top = _smooth_line([(.30, 0, 1.49), (.50, 0, 1.63), (.70, 0, 1.83), (.88, 0, 1.985), (1.00, 0, 2.02)], k)
    low = _smooth_line([(.74, 0, 1.06), (.815, 0, 1.27), (.90, 0, 1.50), (.965, 0, 1.66), (1.055, 0, 1.755)], k); c = (top + low) / 2; d = (top - low) / 2; w = np.interp(np.linspace(0, 1, k), (0, .25, .5, .8, 1), (.200, .145, .108, .086, .078))
    s_ = np.linspace(0, 2 * PI, F.seg(18), endpoint=False); e_ = np.linspace(0, 1, k)[:, None]; mus = .016 * np.exp(-((np.sin(s_)[None] - .45) / .30) ** 2) * (1 - e_) - .013 * np.exp(-((np.sin(s_)[None] + .55) / .16) ** 2) * np.sin(PI * e_) if hero else 0.
    G = c[:, None] + d[:, None] * np.sin(s_)[None, :, None]; G[..., 1] = (w[:, None] + mus) * np.cos(s_)[None] * (1 - .28 * np.sin(s_)[None])
    NG = N(G); u = np.clip((np.linspace(0, 1, k) - .72) / .28, 0, 1)[:, None, None]; NG = NG * (1 - u) + R.H(G) * u                 # the last quarter turns with the head
    F.grid(NG, caps=(True, True), shade=np.broadcast_to(1 - .2 * np.clip(-np.sin(s_), 0, 1), G.shape[:2]) * (1 + np.clip(mus * 13, -.3, .15)), **coat)
    Nt = lambda p, i: N(p) * (1 - u[i, 0, 0]) + R.H(p) * u[i, 0, 0]
    # head
    Hd = lambda t, y, h: R.H(P0 + (P1 - P0) * t + UP * h + V(0, y, 0)); RN = R.Rb @ R.Rn @ R.Rh
    t = np.array([-.06, .0, .10, .22, .36, .50, .64, .78, .90, .98, 1.02]); hd = np.array([.045, .088, .118, .128, .118, .094, .075, .066, .066, .056, .030]); wd = np.array([.040, .072, .092, .098, .088, .068, .055, .052, .056, .048, .026]); drop = np.array([0, -.01, -.022, -.030, -.024, -.012, -.004, 0, 0, -.004, -.008])
    if q < .4: i = np.array([0, 2, 4, 6, 8, 10]); t, hd, wd, drop = t[i], hd[i], wd[i], drop[i]
    F.loft([Hd(a_, 0, b) for a_, b in zip(t, drop)], RN @ UP, RN @ np.cross(AX, UP), hd, wd, 16, shade=1 - .6 * np.clip((t - .62) / .3, 0, 1)[:, None], **coat)
    for y in (1, -1):
        e = S.frame_z(RN @ S.unit(UP * (.9 - .35 * R.air) - AX * (.5 + .45 * R.air) + V(0, .21 * y, 0)), RN @ V(0, y, 0))                              # ears: up when calm, half back at the gallop
        F.loft([Hd(.0, .052 * y, .070) + e @ V(0, 0, z) for z in (-.03, .02, .07, .12, .155)], e[:, 0], e[:, 1], (.022, .030, .027, .016, .003), (.026, .036, .030, .017, .003), 7, shade=.85, **coat)
        F.ball(Hd(.27, .083 * y, .035), S.frame_z(RN @ AX, RN @ V(0, y, 0)), (.014, .017, .024), 7, 5, col=(.012, .008, .006)); F.ball(Hd(.93, .043 * y, .020), S.frame_z(RN @ AX, RN @ V(0, y, 0)), (.012, .015, .020), 6, 4, col=(.02, .012, .010))
        if hero:               # cheek, brow and face bone, nostril rim, corner of the mouth
            Rk = S.frame_z(RN @ AX, RN @ V(0, y, 0)); F.ball(Hd(.20, .052 * y, -.055), Rk, (.046, .070, .085), 12, 8, **coat); F.ball(Hd(.25, .076 * y, .050), Rk, (.012, .014, .046), 10, 6, shade=.8, **coat)
            F.ball(Hd(.92, .040 * y, .022), Rk, (.014, .024, .030), 9, 6, shade=.45, **coat); F.ball(Hd(.262, .0885 * y, .040), Rk, (.0055, .007, .008), 6, 4, col=(.35, .30, .24), mat=1)
    # mane: hangs at rest, lifts and streams back with speed
    u_ = np.linspace(0, 1, k); rows = []; lift = R.lift
    for r in np.linspace(0, 1, 5 if full else 3):
        L = (.20 + .05 * np.sin(u_ * 17) * r + .03 * np.sin(u_ * 41 + 1)) * np.sin(PI * (.12 + .80 * u_)) ** .5; wv = .035 * np.sin(a * 1 + u_ * 6 - r * 2.5) * r * (.15 + .85 * R.air)
        rows.append(np.array([Nt(p + V(-l * r * (.35 + 1.0 * lift), -(.020 + .118 * r ** .6 * e_ * (1 - .45 * lift)), .022 + l * r * (-1.35 + 1.75 * lift) + v_), i) for i, (p, l, e_, v_) in enumerate(zip(top, L, np.interp(u_, (0, 1), (1.25, .85)), wv))]))
    F.grid(np.array(rows), closed=False, shade=.75 + .5 * (np.sin(u_ * 57) * .5 + .5)[None] * np.ones((len(rows), 1)), **hair)
    F.loft([Nt(top[i] + V(0, -.004, .006), i) for i in range(k)], V(0, 1, 0), RN @ V(-.6, 0, .8), .020, .026, 6, **hair)
    if hero:                   # loose locks over the mane, forelock
        for j in range(30):
            c_ = j / 29; i = min(k - 2, int(c_ * (k - 1))); P = np.array(rows)[:, i] * (1 - (c_ * (k - 1) - i)) + np.array(rows)[:, i + 1] * (c_ * (k - 1) - i); P = _smooth_line(P, 6); s0 = math.sin(j * 7.3); P = P + np.linspace(0, 1, 6)[:, None] ** 1.5 * V(-.035 + .03 * s0, -.018 * (1 + s0), .02 * math.sin(j * 3.1 + a))
            F.tube(P + V(0, -.006, .004), np.array([.010, .012, .011, .009, .006, .001]), 5, shade=.8 + .3 * math.sin(j * 5.), **hair)
        for j in range(5): F.tube(_smooth_line([Hd(-.03, -.02 + .01 * j, .085), Hd(.08, -.022 + .012 * j, .112 + .01 * (j % 2)), Hd(.24 + .03 * (j % 3), -.02 + .011 * j, .108)], 5), np.array([.010, .012, .010, .006, .001]), 5, **hair)
    # tail: hangs at rest, carried and streaming with speed, a wave running down it
    e = np.linspace(0, 1, 7); wv = .10 * np.sin(a - e * 3.6 + .5) * e; tl = np.stack([-.79 - .92 * e, .05 * np.sin(a - e * 3) * e, 1.34 + .10 * np.sin(PI * e * .55) - .52 * e ** 2.0 + wv], 1); nt = 12 if full else 6; tl = _smooth_line(tl, nt)
    go = S.ss((R.v - .1) / .9); cl = 2 * PI * R.clock / 3; sw = .06 * math.sin(2 * PI * ph + .4) * go + (.06 * math.sin(cl + .4) + .05 * math.sin(cl + 1)) * (1 - go); hg = _smooth_line([(-.79, 0, 1.34), (-.90, .15 * sw, 1.31), (-.985, .5 * sw, 1.13), (-1.00, 1.1 * sw, .88), (-.985, 1.7 * sw, .64), (-.96, 2.2 * sw, .47)], nt)
    k_ = S.ss(min(1., R.air * 1.15 + min(.35, R.rear / 60))); tl = tl * k_ + hg * (1 - k_); tr = np.interp(np.linspace(0, 1, len(tl)), (0, .15, .35, .7, .9, 1), (.030, .042, .070, .078, .045, .006)); F.tube(B(tl), tr, 11, rip=(.16, 4, np.linspace(0, 4, len(tl))), **hair)
    if hero:
        for j in range(16): an = j * 2.4; w_ = np.linspace(0, 1, nt)[:, None]; F.tube(B(tl + (tr[:, None] * .95 + .035 * w_ ** 2) * V(0, math.cos(an), math.sin(an)) + w_ ** 2 * V(-.05 * (j % 3), 0, .03 * math.sin(a + j))), np.interp(w_[:, 0], (0, .4, .8, 1), (.008, .013, .010, .001)), 5, shade=.8 + .3 * math.sin(j * 5.), **hair)
    # bridle
    if q > .4:
        def strap(P, r=.008): F.tube(np.array(P), r, 5, col=LEATHER)
        for t0, r0, r1 in ((.60, .083, .062), (.11, .125, .098)): strap([Hd(t0, r1 * math.cos(x), r0 * math.sin(x) + np.interp(t0, t, drop)) for x in np.linspace(0, 2 * PI, 13)])
        for y in (1, -1): strap([Hd(.11, .094 * y, .03), Hd(.36, .092 * y, -.01), Hd(.60, .063 * y, -.01), Hd(.80, .056 * y, -.045)])
    if PATCH and patch:        # soft dark patch: a flat grid, its uv gives the falloff in the material
        dy = float(R.Ox[1]); gx, gy = np.linspace(-1.45, 1.35, 3), np.linspace(-.72, .72, 3); F.grid(np.array([[(x, y_ + dy, .012) for y_ in gy] for x in gx]), mat=5, closed=False, uv=np.array([[((x + 1.45) / 2.8, (y_ + .72) / 1.44) for y_ in gy] for x in gx]))


# ------------------------------------------------------------------ riders
# w = what the right hand does; low / out / fwd / rest = other arm poses; mail, quilt = armour; shield, cloak, banner. Wallachians: no plate, no shields.
# 0-7 are the riders of the approved charge; everything after was added later. Use the names in KIT, not the numbers.
_W = [("w_torch", dict(hat="fur", w="torch", cloth=(.10, .030, .020))), ("w_spear", dict(hat="wfelt", w="spear", cloth=(.055, .050, .032))), ("w_sabre_helm", dict(hat="conical", w="sabre", mail=1, cloth=(.030, .040, .055))), ("w_plain", dict(hat="fur", w=None, quilt=1, cloth=(.085, .060, .035))),
      ("w_torch_low", dict(hat="wfelt", w="torch", low=1, quilt=1, cloth=(.040, .050, .035))), ("w_lance", dict(hat="fur", w="spear2", cloth=(.075, .045, .028))), ("w_sabre", dict(hat="fur", w="sabre", cloth=(.12, .085, .050))), ("w_helm", dict(hat="kettle", w=None, mail=1, cloth=(.060, .022, .018))),
      ("w_torch_out", dict(hat="fur", w="torch", out=1, cloth=(.055, .040, .030))), ("w_sabre_fwd", dict(hat="wfelt", w="sabre", fwd=1, cloth=(.050, .028, .020))), ("w_sabre_rest", dict(hat="conical", w="sabre", rest=1, mail=1, cloth=(.070, .055, .030))), ("w_horn", dict(hat="fur", w="horn", cloth=(.090, .070, .045))), ("w_low", dict(hat="wfelt", w="neck", cloth=(.030, .034, .040)))]
_O = [("o_lance", dict(hat="chichak", w="spear", mail=1, shield=1, cloth=(.13, .020, .018))), ("o_sabre", dict(hat="turban", w="sabre", rest=1, shield=1, cloth=(.030, .055, .060))), ("o_plain", dict(hat="turban", w=None, cloth=(.10, .070, .030))), ("o_helm", dict(hat="chichak", w=None, mail=1, shield=1, cloth=(.040, .060, .035))),
      ("o_banner", dict(hat="turban", w="banner", cloth=(.12, .018, .016))), ("o_noble", dict(hat="turban", w=None, noble=1, skirt=.52, cloth=(.17, .10, .022))), ("o_sultan", dict(hat="sultan", w=None, noble=1, skirt=.52, cloth=(.17, .10, .022)))]
_X = [("vlad_plain", dict(hat="redcap", w=None, mail=1, cloak=(.016, .015, .018), cloth=(.050, .016, .014))), ("saddle", dict(empty=1, cloth=(.10, .030, .020))), ("saddle_red", dict(empty=1, cloth=(.17, .10, .022))), ("bare", dict(empty=2, cloth=(0, 0, 0))),
      ("lead_w", dict(foot=1, hat="fur", cloth=(.055, .050, .032))), ("lead_o", dict(foot=1, hat="turban", cloth=(.13, .020, .018))), ("carry_o", dict(foot=2, hat="turban", cloth=(.10, .070, .030))), ("carry_o2", dict(foot=2, hat="cap", quilt=1, cloth=(.040, .060, .035))), ("w_cloak", dict(hat="fur", w=None, cloak=(.045, .036, .028), cloth=(.055, .040, .030))), ("foot_torch", dict(foot=3, w="torch", hat="fur", cloth=(.06, .05, .03))), ("w_unlit", dict(hat="fur", w="torch", unlit=1, cloth=(.10, .030, .020)))]
KIT = {k: i for i, (k, _) in enumerate(_W + _O + _X)}; RIDERS = [r for _, r in _W + _O + _X]
WALLACHIANS = tuple(range(len(_W))); OTTOMANS = tuple(KIT[k] for k in ("o_lance", "o_sabre", "o_plain", "o_helm"))
TORCH = tuple(i for i, r in enumerate(RIDERS) if r.get("w") == "torch" and not r.get("unlit"))
COATS = [((.24, .175, .105), (.075, .050, .033)), ((.115, .070, .040), (.16, .125, .08)), ((.050, .058, .070), (.10, .062, .036)), ((.135, .034, .022), (.075, .058, .045)), ((.060, .072, .040), (.11, .075, .045)), ((.30, .26, .19), (.060, .045, .035)), ((.070, .045, .032), (.045, .040, .038)), ((.16, .095, .030), (.050, .036, .028)),
         ((.17, .020, .018), (.10, .070, .10)), ((.030, .055, .105), (.24, .19, .12)), ((.035, .085, .060), (.15, .030, .022)), ((.23, .13, .030), (.050, .055, .080)), ((.26, .022, .026), (.33, .21, .06)), ((.030, .070, .075), (.34, .24, .09))]
WOOL, SILK = tuple(range(8)), (8, 9, 10, 11)         # coat numbers: Wallachian wool; Ottoman silk and wool. 12 crimson (the sultan) and 13 green-blue (Radu, the same dyes as build_cast's radu) are for one rider each
HORSES = [((.150, .062, .028), (.014, .010, .009)), ((.085, .036, .018), (.012, .009, .008)), ((.030, .022, .018), (.012, .010, .009)), ((.205, .090, .035), (.17, .085, .035)), ((.185, .170, .150), (.105, .098, .090)), ((.050, .030, .022), (.020, .014, .011)), ((.20, .135, .070), (.018, .013, .010)), ((.115, .052, .026), (.030, .018, .012))]
COAT_OF = dict(o_noble=13, o_sultan=12, vlad_plain=2)          # one() uses these unless told otherwise
FLAME_AT = {}                  # (gait, variant) -> mean flame position in root space


_hat1 = S.hat
def _neck(F, h, Rh, at, q):
    """Hair to the collar (Wallachians) and a wound neck cloth, so that no bare neck shows from behind."""
    X, Y, _ = Rh.T; g = lambda p, m, **kw: F.loft([at(c, 0, z) for _, _, z, c in p], X, Y, [r[0] for r in p], [r[1] for r in p], m, **kw)
    if h in ("fur", "wfelt", "redcap", "kettle"): g([(.088, .080, .045, -.016), (.089, .085, -.01, -.024), (.084, .086, -.06, -.034), (.076, .084, -.11, -.036), (.060, .072, -.145, -.036)], 14, col=np.array(S.HAIR) * 1.5, rip=(.05, 9, np.arange(5) * .5))
    if h in ("turban", "cap", "sultan"): g([(.080, .072, .055, -.018), (.086, .078, .0, -.026), (.080, .078, -.06, -.032), (.066, .072, -.115, -.034)], 12, col=np.array(S.HAIR) * 1.5, rip=(.04, 9, np.arange(4) * .5))
    g([(.070, .070, -.095, -.024), (.088, .086, -.112, -.022), (.094, .094, -.138, -.022), (.088, .092, -.160, -.022), (.102, .106, -.176, -.020), (.104, .112, -.200, -.018), (.090, .100, -.222, -.016)], 14, slot=S.B_, rip=(.05, 4, np.arange(7) * 1.1), shade=np.array([.7, 1., 1.05, .7, 1., 1., .7])[:, None])


NECK = [False]
def _hat(F, h, Rh, at, q, K):
    if NECK[0]: _neck(F, h, Rh, at, q)
    X, Y, _ = Rh.T; ring = lambda p, m, **kw: F.loft([at(c, 0, z) for _, z, c in p], X, Y, [r[0] for r in p], [r[0] * .88 for r in p], m, **kw)
    if h == "fur":             # sheepskin cap, leaning back a little
        ring([(.098, .012, 0), (.122, .028, 0), (.126, .075, -.004), (.118, .130, -.014), (.098, .180, -.028), (.060, .212, -.042), (.012, .220, -.05)], 18, col=(.045, .032, .024), rip=(.055, 9, np.arange(7) * 2.1))
    elif h == "wfelt":         # felt cap with a rolled fur edge
        ring([(.098, .012, 0), (.124, .024, 0), (.126, .050, 0), (.106, .066, 0)], 16, col=(.060, .042, .030), rip=(.05, 8, np.arange(4) * 1.9)); ring([(.104, .055, 0), (.094, .120, -.01), (.062, .172, -.03), (.012, .192, -.045)], 14, col=(.13, .085, .055))
    elif h == "redcap":        # small red cap with a dark fur band: Vlad's mark in the crowd (reconstruction)
        ring([(.099, .014, 0), (.120, .026, 0), (.121, .058, 0), (.104, .070, 0)], 16, col=(.030, .020, .016), rip=(.05, 8, np.arange(4) * 1.9)); ring([(.103, .060, 0), (.100, .115, -.006), (.074, .160, -.022), (.012, .178, -.035)], 14, col=(.24, .016, .014))
    elif h == "sultan":        # very large white wound turban, for a small figure
        _hat1(F, "turban", Rh, at, q, K); ring([(.10, .02, 0), (.155, .05, 0), (.185, .12, -.01), (.170, .19, -.015), (.110, .245, -.02), (.012, .262, -.02)], 18, col=(.46, .43, .36), rip=(.05, 7, np.arange(6) * .9))
    else: _hat1(F, h, Rh, at, q, K)
S.hat = _hat


def _spear(F, L=2.8):
    S.pole_(F, L - .25, .0155); S.zloft(F, [(.018, L - .30), (.013, L - .22), (.032, L - .15), (.018, L - .05), (.002, L)], 4, col=S.STEEL, mat=1, flat=True); return F


def _skin(F, k, tone=.60):
    """Darkens the bare skin added since F.col[k:]: under a torch the pale faces burnt out."""
    if F.topo:
        for c in F.col[k:]: m = (abs(c[:, 1] / np.maximum(c[:, 0], 1e-6) - S.SKIN[1] / S.SKIN[0]) < .04) & (abs(c[:, 2] / np.maximum(c[:, 0], 1e-6) - S.SKIN[2] / S.SKIN[0]) < .04) & (c[:, 3] < .1); c[m, :3] *= tone


def _tack(F, R, r, hands=None, feet=None):
    """Saddle cloth, saddle, reins, stirrups. hands / feet None: an empty saddle, stirrups swinging, reins on the neck."""
    B, q, ph = R.B, F.q, R.ph; hang = np.linspace(-1.0, 1.0, 15 if q >= 1 else 9); G = []; flap = .018 * math.sin(2 * PI * ph) * R.air; sw = .10 * math.sin(2 * PI * ph) * R.air
    for x in np.linspace(-.44, .30, 9 if q >= 1 else 4):
        t_, b_, w_ = _body(x); row = []
        for h in hang:
            an = PI / 2 - h * PI * .56; s = math.sin(an); co = math.cos(an); y = (w_ + .024) * np.sign(co) * abs(co) ** .86 * (1 - .20 * s - .06 * s * s)
            lo = max(0, -s); back = max(0, (-x - .15) / .3) * R.air; row.append((x - .05 * lo * back, y + np.sign(y) * (.05 * lo + (.035 + flap) * back * lo), (t_ + b_) / 2 + ((t_ - b_) / 2 + .024) * s + .06 * lo * back))
        G.append(row)
    G = B(np.array(G)); F.grid(G, col=r["cloth"], closed=False)
    if r.get("noble") and q > .4:
        for e_ in (G[0], G[-1], G[:, 0], G[:, -1]): F.tube(e_, .013, 5, col=(.46, .27, .06))
    F.loft([B((x, 0, z)) for x, z in ((-.27, 1.52), (-.24, 1.545), (-.12, 1.475), (.04, 1.462), (.16, 1.485), (.215, 1.565), (.235, 1.60))], V(0, 1, 0), R.Rx @ V(0, 0, 1), (.11, .155, .160, .145, .135, .085, .04), (.04, .062, .040, .036, .045, .055, .025), 14, col=(.085, .032, .016))
    if q > .4:
        Hd = lambda t, y, h: R.H(P0 + (P1 - P0) * t + UP * h + V(0, y, 0))
        for i, y in enumerate((1, -1)):
            b = Hd(.80, .060 * y, -.045); hand = hands[i] if hands else R.N(V(.46, .06 * y, 1.60)); mid = b * .5 + hand * .5 + V(0, .125 * y, -.03 if hands else -.16); F.tube(_smooth_line([b, mid, hand + V(.02, .008 * y, 0)], 8), .008, 5, col=LEATHER)
            o = (feet[i] if feet else B((.08 + sw, .355 * y, .82 + abs(sw) * .5))) + V(-.035, 0, -.012); F.loft([o + V(x, 0, 0) for x in (-.10, .09)], V(0, 1, 0), V(0, 0, 1), .058, .009, 6, col=S.IRON, mat=1)
            for s in (-1, 1): F.tube([o + V(0, .058 * s, 0), o + V(0, .050 * s, .10), o + V(0, 0, .165)], .009, 5, col=S.IRON, mat=1)
            F.tube([o + V(0, 0, .165), B((.06, .318 * y, 1.16)), B((.0, .20 * y, 1.43))], .012, 5, col=LEATHER)


def _banner(F, o, d, ph, air, col=(.23, .016, .014)):
    """Red cloth with a gold edge, no writing; streams by speed, hangs at rest."""
    nu, nv = (16, 7) if F.q > .4 else (8, 4); u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); fly = S.unit(V(-1, .12, 0) * (.35 + .65 * air) + V(0, 0, -1) * (1 - air) * .75); side = V(0, 1, 0)
    wave = (np.sin(2 * PI * 1.2 * u - 4 * PI * ph + v) * .13 + .04 * np.sin(2 * PI * 2.6 * u - 6 * PI * ph)) * u ** .7 * (.45 + .55 * air); P = o + v[..., None] * d * .95 + (u * 1.45 * (1 - .28 * v * (u > .5)))[..., None] * fly + wave[..., None] * side - (.12 * u ** 1.6)[..., None] * V(0, 0, 1)
    F.grid(P, col=col, closed=False, shade=1 + .30 * np.cos(2 * PI * 1.2 * u - 4 * PI * ph + v))
    for r_ in (0, -1): F.tube(P[r_], .012, 4, col=(.40, .24, .05))


def _cloak(F, R, W, Rc, col):
    """Cloak from the shoulders, lying over the horse's croup at rest and lifting with speed."""
    nr, nc = (9, 11) if F.q > .4 else (5, 6); a = R.air; hang = S.unit(V(-.42, 0, -1) * (1 - a) + V(-1., 0, -.22) * a); L = 1.02; P = np.empty((nr, nc, 3))
    for i, t in enumerate(np.linspace(0, 1, nr)):
        for j, c in enumerate(np.linspace(-1, 1, nc)):
            an = c * 1.75; p = W + Rc @ V(-.150 * math.cos(an) - .012, .215 * math.sin(an), .335 - .05 * abs(c)); p = p + hang * L * t * (1 - .30 * abs(c) ** 3) + V(0, .24 * c * t ** .8, 0) + V(-.05, 0, .10 * a) * math.sin(2 * PI * R.ph * 1 - t * 4 + c * 1.5) * t * (.15 + a) + V(-.03, .03 * c, 0) * math.cos(c * 11) * t
            if -.85 < p[0] < .2 and abs(p[1]) < .34: p[2] = max(p[2], R.B((p[0], 0, _body(p[0])[0]))[2] + .045 - .25 * max(0, abs(p[1]) - .16))
            P[i, j] = p
    F.grid(P, col=col, closed=False, shade=1 + .28 * np.cos(np.linspace(-1, 1, nc) * 11)[None] * np.linspace(.3, 1, nr)[:, None])


def rider(F, v, gait, f, meta=None): return draw_rider(F, v, loop_rig(gait, f), meta, _seat_mean(gait), gait, f)


def draw_rider(F, v, R, meta=None, mean=None, gait="", f=0, look=0., bend=0.):
    """One rider with his saddle on the horse posed by R. look = head turned left, degrees; bend = extra lean forward."""
    r = RIDERS[v]; ph, p, B, q = R.ph, R.p, R.B, F.q; w = r.get("w"); o_ = p["osc"]
    if r.get("empty") == 2: F.grid(np.array([[(0, 0, 1.2), (0, .001, 1.2)], [(.001, 0, 1.2), (.001, .001, 1.2)]]), closed=False); return None
    if r.get("empty"): _tack(F, R, r); return None
    if r.get("foot"): return _on_foot(F, r, R, gait, f, meta)
    seat = B((-.07, 0, 1.485)); mean = seat if mean is None else mean; pel = mean + .72 * (seat - mean) + R.Rx @ V(-.02, 0, .108); h = lambda at: o_ * hump(ph, at)
    prot = V(0, p["prot"] + 3.0 * h(.30) - .45 * R.rear + bend * .5, .6 * h(.4)); prot[2] += .7 * math.degrees(math.asin(np.clip(-R.Rx[1, 2], -1, 1))) * (-1); cro = V(-6 if w else 0, p["cro"] + 3.5 * h(.52) + .10 * R.rear + bend * .5, 0); hro = V((5 if w else 0) + look, p["hro"] - 3.5 * h(.52) + .25 * R.rear - bend * .7, 0)
    still = 1 - S.ss(R.v / 1.2); cro[0] += still * 3 * math.sin(2 * PI * R.clock / 3 + .8); hro[0] += still * 9 * math.sin(2 * PI * R.clock / 3 + 2.); hro[1] += still * 2 * math.sin(2 * PI * R.clock / 3)
    Rp = S.rot(*prot); Rc = Rp @ S.rot(*cro); W = pel + Rp @ V(0, 0, .11); sh = lambda y: W + Rc @ V(0, .178 * y, .272)
    P = S.base_pose(); P.update(abs=1., pel=pel - V(0, 0, S.REST), prot=prot, cro=cro, hro=hro, pL=-12., pR=-12., yL=12., yR=-12., sway=.9 * h(.1), sn=V(.30, 1, .10))
    for s, y in (("L", 1), ("R", -1)): P["f" + s] = B((.13, .372 * y, .800)) + V(0, 0, .010 * h(.5))
    P["hL"] = B((.40, .060, 1.70)) + V(-.02, 0, 0); P["eL"] = V(-.5, .85, -.45)
    wd, wg, bnc = None, .12, .025 * h(.45); fw = math.sin(2 * PI * ph) * .04 * o_                                         # the raised arm gives a little on every landing
    if r.get("low"): P["hR"] = sh(-1) + V(.30, -.33, -.02 + bnc); P["eR"] = V(-.5, -.5, -.8); wd = V(.22, -.34, 1.)            # torch thrust out in front, below shoulder height
    elif r.get("out"): P["hR"] = sh(-1) + V(-.02 + fw, -.44, .12 + bnc); P["eR"] = V(-.6, -.3, -.8); wd = V(-.20, -.50, 1.)       # torch held wide, arm swinging back
    elif r.get("fwd"): P["hR"] = sh(-1) + V(.44 + fw, -.20, .06 + bnc); P["eR"] = V(-.2, -.6, -.8); wd = V(1., -.12, .30 + .04 * h(.3)); wg = .02     # sabre pointing the way
    elif r.get("rest"): P["hR"] = sh(-1) + V(.20, -.13, -.30 + bnc * .5); P["eR"] = V(-.7, -.7, -.3); wd = V(-.34, -.20, 1.); wg = .02      # blade against the shoulder
    elif w == "torch": P["hR"] = sh(-1) + V(.20, -.23, .30 + bnc); P["eR"] = V(-.4, -.8, -.4); wd = V(-.05, -.25, 1.)
    elif w == "sabre": P["hR"] = sh(-1) + V(.10 + .03 * h(.2), -.27, .33 + bnc); P["eR"] = V(-.5, -.8, -.2); wd = V(-.35 + .06 * h(.3), -.22, 1.); wg = .02
    elif w in ("spear", "banner"): P["hR"] = sh(-1) + V(.17, -.31, -.20 + bnc * .6); P["eR"] = V(-.8, -.7, .1); wd = V(.10 + .32 * R.air + .03 * h(.5), .10 if w == "spear" else .02, 1.); wg = 1.15          # carried upright, tipped forward at speed
    elif w == "spear2": P["hR"] = sh(-1) + V(.05, -.19, -.36 + bnc * .6); P["eR"] = V(-1., -.45, .4); wd = V(1., -.05, -.045 + .02 * h(.55)); wg = 1.05      # levelled
    elif w == "neck": P["hR"] = R.N(V(.62, -.13, 1.62)); P["eR"] = V(-.4, -.8, -.5)                                                                       # hand on the horse's neck
    elif w == "horn": mouth = W + Rc @ V(.018, 0, .485) + Rc @ S.rot(*hro) @ V(.108, 0, -.055); P["hR"] = mouth + Rc @ V(.13, -.07, .0); P["eR"] = V(-.1, -.9, -.45)
    else: P["hR"] = B((.38, -.070, 1.69)); P["eR"] = V(-.5, -.85, -.45)
    old = S.pose, S.look, S.held; k0 = len(F.col)
    look_ = dict(old[1]("azap", 0)); mail = r.get("mail"); look_.update(hat=r["hat"], quilt=r.get("quilt", 0), skirt=r.get("skirt", .33), tuck=0., plate="mail" if mail else None, quiver=0, side=None, beard=0 if v in (3, 4, 9) else 1, sash=0, sashcol=(.40, .25, .06) if r.get("noble") else (.070, .035, .020), baggy=1.15, boot=(.13, .02, .014) if r.get("noble") else (.055, .028, .016), bulk=1.06)
    S.pose, S.look, S.held = (lambda *a: P), (lambda *a: look_), (lambda *a: (None, "kalkan" if r.get("shield") else None))
    NECK[0] = True
    try: S.man(F, "azap", v % 2 if r.get("shield") else 0, "ride", f)
    finally: NECK[0] = False; S.pose, S.look, S.held = old
    _skin(F, k0); hp = P["hR"]
    if r.get("cloak"): _cloak(F, R, W, Rc, r["cloak"])
    if w == "horn":            # curved cattle horn, iron mouthpiece
        d = Rc @ V(1, -.30, .12); F.tube(_smooth_line([mouth, mouth + d * .16 + Rc @ V(0, 0, -.045), mouth + d * .31 + Rc @ V(0, 0, .0), mouth + d * .42 + Rc @ V(0, 0, .11)], 9), np.linspace(.010, .044, 9), 9, col=(.23, .17, .10)); F.ball(mouth, S.frame_z(d, V(0, 1, 0)), (.013, .013, .012), 6, 4, col=S.IRON, mat=1)
    if wd is not None:
        wd = S.unit(R.Rx @ wd if R.extra else wd); mk = dict(torch=S.mk_torch, sabre=S.mk_sabre, banner=lambda F: _spear(F, 3.7)).get(w, _spear); F.put(S.part("cav" + w[:6].rstrip("2"), min(q, 1.), mk), S.frame_z(wd, V(1, 0, 0)), hp - wd * wg)
    if w == "banner": _banner(F, hp + wd * (2.45 - wg), wd, ph if R.v else R.clock / 3, R.air)
    if w == "torch" and not r.get("unlit"):           # flame torn back by the ride: three cards round one bent axis, and a small solid heart so it never shows edge-on
        o = hp + wd * (.72 - wg); z = np.linspace(0, 1, 6); blow = .62 * R.air ** .8
        ax = o + np.stack([-blow * z ** 1.35, 0 * z, (.40 + .16 * (1 - R.air)) * z ** .9 + .02 * z * h(.2)], 1); T = np.gradient(ax, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; X = np.broadcast_to(V(0, 1, 0), T.shape); Y = np.cross(T, X)
        for i in range(3):
            c, s = math.cos(i * PI / 3), math.sin(i * PI / 3); D = (X * c + Y * s) * .17; G = np.stack([ax - D - T * .04, ax + D - T * .04], 1); F.grid(G, mat=3, closed=False, uv=np.array([[(x, y) for x in (0, 1)] for y in z]))
        F.ball(o + V(-.03 * R.air, 0, .05), S.frame_z(V(-.45 * R.air, 0, 1), V(1, 0, 0)), (.050, .050, .095), 7, 5, mat=4)
        if meta is not None: meta.append(o + V(-.12 * R.air, 0, .14))
    if q > .4:                 # scabbard outside the leg
        F.put(S.part("scabsabre", min(q, 1.), S.scabbard(.26)), S.frame_z(R.Rx @ V(-.72, .20, -.62), V(.8, 0, -.45)), B((-.10, .335, 1.44)))
    _tack(F, R, r, (P["hL"], P["hR"] if not w else P["hL"]), (P["fL"], P["fR"])); return P


def _on_foot(F, r, R, gait, f, meta=None):
    """A dismounted man walking at the horse's near shoulder with the rein (foot=1), with his saddle on the shoulder (foot=2), or alone with a raised torch (foot=3). Only for the gait "led"."""
    if gait != "led": raise ValueError('riders on foot walk only in the gait "led"')
    k0, c0 = len(F.v), len(F.col); P = S.pose("gunner", 0, "march", f / 2.); carry = r["foot"] == 2; lone = r["foot"] == 3; old = S.pose, S.look, S.held
    P["hR"] = V(.16, -.30, 1.12) if not carry else P["hR"]; P["eR"] = V(-.7, -.6, -.3) if not carry else P["eR"]
    if carry: P["hL"] = V(.20, .27, 1.50); P["eL"] = V(.2, .8, -.6); P["cro"] = P["cro"] * .4 + V(0, 9, -5); P["hro"] = P["hro"] + V(-4, 6, 0)
    if lone: P.update(hR=V(.26, -.30, 1.50 + .01 * math.cos(2 * PI * f / 32)), eR=V(-.3, -.8, -.5), wd=V(.10, -.10, 1.), wu=V(1, 0, 0), wg=.12)
    look_ = dict(old[1]("azap", 0)); look_.update(hat=r["hat"], quilt=r.get("quilt", 0), skirt=.40, tuck=0., plate=None, quiver=0, side="sabre" if not carry else None, beard=1, sash=0, sashcol=(.16, .10, .05), baggy=1.3)
    S.pose, S.look, S.held = (lambda *a: P), (lambda *a: look_), (lambda *a: ("torch" if lone else None, None))
    NECK[0] = True
    try: S.man(F, "azap", 0, "march", f / 2.)
    finally: NECK[0] = False; S.pose, S.look, S.held = old
    _skin(F, c0, .8); Rc = S.rot(*P["prot"]) @ S.rot(*P["cro"]); W = P["pel"] + V(0, 0, S.REST + .11); off = V(0, 0, 0) if carry or lone else V(1.05, .78, 0)
    if lone:
        if meta is not None: meta.append(W + Rc @ (P["hR"] - V(0, 0, S.REST + .11)) + S.unit(Rc @ P["wd"]) * .64 + V(0, 0, .2))
        return P
    if carry:                  # the saddle lies upside down across the left shoulder, its cloth folded under it, one stirrup swinging
        o = W + Rc @ V(-.02, .20, .43); X, Y, Z = Rc @ S.unit(V(1, .10, -.25)), Rc @ V(0, 1, .10), Rc @ V(.25, 0, 1)
        F.loft([o + X * x + Z * z for x, z in ((-.27, .02), (-.24, .055), (-.12, -.005), (.04, -.015), (.16, .005), (.215, .085), (.235, .12))], Y, Z, (.11, .155, .160, .145, .135, .085, .04), (.04, .062, .040, .036, .045, .055, .025), 14, col=(.085, .032, .016))
        F.grid(np.array([[o + X * x + Y * .21 * y - Z * (.045 + .17 * y * y) for y in np.linspace(-1, 1, 9)] for x in np.linspace(-.24, .20, 4)]), col=r["cloth"], closed=False); sw = .06 * math.sin(4 * PI * R.ph)
        e = o + Y * .20 - Z * .10; F.tube([e, e + V(sw * .5, .02, -.22), e + V(sw, .02, -.40)], .011, 5, col=LEATHER); F.tube([e + V(sw + .06 * math.cos(g), .02, -.47 + .07 * math.sin(g)) for g in np.linspace(0, 2 * PI, 9)], .009, 5, col=S.IRON, mat=1)
    for i in range(k0, len(F.v)): F.v[i] = F.v[i] + off
    if not carry:
        _tack(F, R, r); b = R.H(P0 + (P1 - P0) * .80 + UP * -.045 + V(0, .06, 0)); hand = W + Rc @ (P["hR"] - V(0, 0, S.REST + .11)) + off; F.tube(_smooth_line([b, b * .5 + hand * .5 + V(0, 0, -.10), hand], 7), .008, 5, col=LEATHER)
    return P


_sm = {}
def _seat_mean(gait):
    if gait not in _sm: n = GAITS[gait]["n"]; _sm[gait] = np.mean([loop_rig(gait, i).B((-.07, 0, 1.485)) for i in range(n)], 0)
    return _sm[gait]


# ------------------------------------------------------------------ materials
def _emit_mat(name, color, strength):
    m, n = kit._start(name); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=(*color, 1), Strength=strength).outputs[0]); return m


def flame_mat():
    """Flame on cards; UV v runs from the torch head to the tip. Edge orange, heart yellow."""
    m = bpy.data.materials.get("cav_flame")
    if m: return m
    m, n = kit._start("cav_flame"); m.surface_render_method = "BLENDED"; m.use_transparent_shadow = True
    t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30.0"
    s = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]); x, y = s.outputs[0], s.outputs[1]; rnd = n.math("MULTIPLY", n("ShaderNodeObjectInfo").outputs["Random"], 40.)
    vec = n("ShaderNodeCombineXYZ", X=x, Y=n.math("SUBTRACT", n.math("MULTIPLY", y, 1.1), n.math("MULTIPLY", t.outputs[0], 3.4))).outputs[0]           # tongues run down the flame
    nz = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=vec, W=n.math("ADD", rnd, n.math("MULTIPLY", t.outputs[0], 1.3)), Scale=3.4, Detail=2.).outputs[0]
    dx = n.math("ABSOLUTE", n.math("ADD", n.math("SUBTRACT", x, .5), n.math("MULTIPLY", n.math("SUBTRACT", nz, .5), n.math("MULTIPLY", y, 1.5))))
    w = n.math("MULTIPLY", n.math("SUBTRACT", 1., y), n.math("ADD", .20, n.math("MULTIPLY", y, .62))); core = n.math("SUBTRACT", w, dx); k = n.ramp(core, .02, .22)
    e = n("ShaderNodeEmission", Color=n.mix(k, (1., .13, .010, 1), (1., .50, .12, 1)), Strength=n.math("ADD", 1.2, n.math("MULTIPLY", k, 5.)))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=n.math("MULTIPLY", n.ramp(core, 0., .10), .92), i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0]); return m


def noise_image():
    """Tiling cloud noise, R and G independent. Stacked see-through cards with procedural noise reset the GPU (VK_ERROR_DEVICE_LOST); a texture does not."""
    im = bpy.data.images.get("cav_noise")
    if im: return im
    k = 512; rng = np.random.default_rng(4); fx = np.fft.fftfreq(k)[:, None] * k; fy = np.fft.fftfreq(k)[None] * k; amp = 1 / np.maximum(np.hypot(fx, fy), 1.) ** 1.75; amp[np.hypot(fx, fy) < 1.5] = 0; px = np.ones((k, k, 4), np.float32)
    for c in range(3): a = np.fft.ifft2(np.fft.fft2(rng.normal(size=(k, k))) * amp).real; px[..., c] = np.clip(.5 + a / a.std() * .17, 0, 1)
    im = bpy.data.images.new("cav_noise", k, k, float_buffer=False); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im


def cloud(n, u, v, size, du=0., dv=0.):
    """Two layers of the noise image sliding over one another: moving smoke at the price of two texture reads. size in units of u, v per tile."""
    out = None
    for ch, k, su in ((0, 1., 1.), (1, 2.3, -1.)):
        vec = n("ShaderNodeCombineXYZ", X=n.math("ADD", n.math("MULTIPLY", u, k / size), n.math("MULTIPLY", du, su) if du else 0.), Y=n.math("ADD", n.math("MULTIPLY", v, k / size), dv if dv else 0.)).outputs[0]
        t = n("ShaderNodeSeparateColor", i0=n("ShaderNodeTexImage", Vector=vec, props=dict(image=noise_image())).outputs[0]).outputs[ch]; out = n.math("MULTIPLY", t, .64) if out is None else n.math("ADD", out, n.math("MULTIPLY", t, .36))
    return out


TORCH_POWER = 11.0; TORCH_CAP = 3.2
def torch_shade(n, base, pos=None, spread=1.):
    """Emission that imitates the two torches written on the instance (t1, t2 = world positions, fl = flicker). Lambert, no shadow, no lamp."""
    geo = n("ShaderNodeNewGeometry"); total = None
    fl = n("ShaderNodeAttribute", props=dict(attribute_name="fl", attribute_type="INSTANCER")).outputs["Fac"]
    for a in ("t1", "t2"):
        L = n("ShaderNodeVectorMath", props={"operation": "SUBTRACT"}, i0=n("ShaderNodeAttribute", props=dict(attribute_name=a, attribute_type="INSTANCER")).outputs["Vector"], i1=geo.outputs["Position"]).outputs[0]
        d2 = n("ShaderNodeVectorMath", props={"operation": "DOT_PRODUCT"}, i0=L, i1=L).outputs["Value"]
        nl = n("ShaderNodeVectorMath", props={"operation": "DOT_PRODUCT"}, i0=n("ShaderNodeVectorMath", props={"operation": "NORMALIZE"}, i0=L).outputs[0], i1=geo.outputs["Normal"]).outputs["Value"]
        e = n.math("DIVIDE", n.math("MAXIMUM", n.math("ADD", n.math("MULTIPLY", nl, .85), .15), 0.), n.math("ADD", d2, 2.2)); total = e if total is None else n.math("ADD", total, e)
    t = n.math("MULTIPLY", n.math("MULTIPLY", total, fl), TORCH_POWER * spread); return n.math("DIVIDE", t, n.math("ADD", 1., n.math("DIVIDE", t, TORCH_CAP * spread)))          # rolls off, so nothing beside a flame burns out


def _patch(m, name):
    m = m.copy(); m.name = name; n = kit._N(m); b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); base = b.inputs["Base Color"].links[0].from_socket
    n.t.links.new(n.mix(1., base, (1., .50, .20, 1), "MULTIPLY"), b.inputs["Emission Color"]); e = torch_shade(n, base, spread=1.6 if "metal" in name else 1.)
    if "camp_glow_in" in bpy.data.images: import build_camp; e = n.math("ADD", e, n.math("MULTIPLY", build_camp._firelight(n), .9))          # the camp's painted firelight, when K.camp() ran first
    n.t.links.new(e, b.inputs["Emission Strength"]); return m


def _shade_mat():
    m, n = kit._start("cav_shade"); m.surface_render_method = "BLENDED"; s = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]).outputs; a, b = n.math("SUBTRACT", s[0], .5), n.math("SUBTRACT", s[1], .5)
    d = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", a, a), n.math("MULTIPLY", b, b))); k = n.math("MULTIPLY", n.math("POWER", n.ramp(d, .5, .06), 1.3), .74)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=k, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeEmission", Color=(0, 0, 0, 1), Strength=0.).outputs[0]).outputs[0]); return m


_MATS = ("cav_paint", "cav_metal", "cav_atlas", "cav_flame", "cav_heart", "cav_shade", "cav_coat")
def materials():
    if "cav_paint" in bpy.data.materials: return [bpy.data.materials[k] for k in _MATS]
    p, m, at = S.materials(); at2 = at.copy(); at2.name = "cav_atlas"; hair = p.copy(); hair.name = "cav_hair"; k = kit._N(hair); hb = next(x for x in hair.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"]; uv = k("ShaderNodeSeparateXYZ", i0=k("ShaderNodeUVMap").outputs[0]).outputs
    def grain(a, b, w): x = k("ShaderNodeTexNoise", Vector=k("ShaderNodeCombineXYZ", X=k.math("MULTIPLY", uv[0], a), Y=k.math("MULTIPLY", uv[1], b)).outputs[0], Scale=1., Detail=2.).outputs[0]; return k.math("ADD", 1. - w / 2, k.math("MULTIPLY", x, w))
    g = k.math("MULTIPLY", grain(150., 14., .9), grain(9., 5., .7)); k.t.links.new(k.mix(1., hb.links[0].from_socket, k("ShaderNodeCombineColor", i0=g, i1=g, i2=g).outputs[0], "MULTIPLY"), hb)          # lie of the hair, and soft dapple
    coat = _patch(hair, "cav_coat"); b = next(x for x in coat.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); r = b.inputs["Roughness"]
    for l in list(r.links): coat.node_tree.links.remove(l)
    r.default_value = .70; return [_patch(p, "cav_paint"), _patch(m, "cav_metal"), at2, flame_mat(), _emit_mat("cav_heart", (1., .48, .13), 7.), _shade_mat(), coat]


# ------------------------------------------------------------------ bake
_lib = {}; FIRE = {}             # FIRE: (clip, variant) -> flame position in every pose
def bake(what, gait, v=0, lod=0):
    """what: "horse" or "rider". One object per pose; poses share topology and paint."""
    key = (what, gait, v, lod)
    if key in _lib: return _lib[key]
    q = QUAL[lod]; obs, meta = [], []; name = f"CAV_{what}{v}_{gait}_L{lod}"; base = None
    loop = gait in GAITS
    for f in range(npose(gait)):
        F = S.Fig(q, f == 0); R = loop_rig(gait, f) if loop else clip_rig(gait, f)
        if what == "horse": draw_horse(F, R, gait, hero=lod == HERO)
        elif loop: rider(F, v, gait, f, meta)
        else: draw_rider(F, v, R, meta, clip_mean(R), gait, f, look=float(clip_plan(gait)["look"][f]) * .5, bend=float(clip_plan(gait)["bend"][f]))
        P = np.concatenate(F.v)
        if what == "horse": P[:, 2] = np.maximum(P[:, 2], .003)
        if f == 0:
            base = me = bpy.data.meshes.new(f"{name}_{f:03d}"); me.from_pydata(P.tolist(), [], F.f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([c for u in F.uv for p in u for c in p], np.float32))
            for m in materials(): me.materials.append(m)
            me.polygons.foreach_set("material_index", F.mat); me.color_attributes.new("paint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(F.col).astype(np.float32).ravel())
            me.attributes.new("pat", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(F.pat)); me.shade_smooth(); at = me.attributes.get("sharp_face") or me.attributes.new("sharp_face", "BOOLEAN", "FACE"); at.data.foreach_set("value", F.flat)
        else:
            me = base.copy(); me.name = f"{name}_{f:03d}"
            if len(P) != len(me.vertices): raise RuntimeError(f"{name} pose {f}: topology changed")
        me.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel()); me.update(); obs.append(bpy.data.objects.new(me.name, me))
    if meta: FLAME_AT[(gait, v)] = np.mean(meta, 0); FIRE[(gait, v)] = np.array(meta)
    _lib[key] = obs; return obs


def tris(what, gait, v=0, lod=0): return sum(p.loop_total - 2 for p in bake(what, gait, v, lod)[0].data.polygons)


# ------------------------------------------------------------------ the crowd
def lanes(count, seed=1, x=(-60, 0), y=(-8, 8), lane=1.9, gap=4.6, seconds=5., k=(.95, 1.055), torches=.36, clear=None, gait="gallop", wedge=0., ragged=5.5, variants=None, coats=None):
    """Loose files riding along +X (rotated later by `heading`), first rank at x[1]. Every rider has his own size (= speed), stride phase, weave and kit.
    Nobody may close to less than `gap` m of the man in front, at the start or `seconds` later. clear(x, y) -> True forbids a start position."""
    variants = variants or WALLACHIANS; coats = coats or WOOL; fire = [i for i in variants if i in TORCH]; dark = [i for i in variants if i not in TORCH]
    rnd = random.Random(seed); ny = max(1, int((y[1] - y[0]) / lane) + 1); out = []; tries = 0; sp = GAITS[gait]["v"]
    last = [None] * ny
    while len(out) < count and tries < 60000:          # fill the files from the front, one man each in turn
        j = tries % ny; tries += 1; o = last[j]; ly = y[0] + (y[1] - y[0]) * (j + .5) / ny; kk = rnd.uniform(*k)
        px = x[1] - rnd.uniform(0, ragged) if o is None else o["x"] - max(gap, gap + (kk - o["k"]) * sp * seconds) - rnd.uniform(0, 2.4)
        r = dict(x=px, y=ly + rnd.gauss(0, .16), k=kk, lane=j)
        if clear and clear(px, r["y"]): last[j] = r; continue
        last[j] = r; out.append(r)
    for r in out: r["x"] -= wedge * abs(r["y"] - (y[0] + y[1]) / 2)          # the middle rides ahead
    recent = []
    for r in sorted(out, key=lambda r: -r["x"]):       # no neighbours alike, and never two in the same quarter of the stride side by side
        n = GAITS[gait]["n"]; near = [o for o in recent[-6:]]
        for _ in range(40):
            v = rnd.choice(fire) if fire and (rnd.random() < torches or not dark) else rnd.choice(dark); c, h, p = rnd.choice(coats), rnd.randrange(len(HORSES)), rnd.randrange(n)
            if all((o["v"], o["coat"]) != (v, c) and o["horse"] != h and min((p - o["phase"]) % n, (o["phase"] - p) % n) > n * .07 for o in near[-3:]): break
        r.update(v=v, coat=c, horse=h, phase=p, mirror=rnd.random() < .5, wamp=rnd.uniform(.08, .26), wrate=rnd.uniform(.9, 1.5), wph=rnd.uniform(0, 6.28), tone=rnd.uniform(.8, 1.2)); recent.append(r)
    return recent


class Charge:
    def __init__(s, ob, men, gait, h, start): s.ob, s.men, s.gait, s.h, s.start = ob, men, gait, h, start
    def at(s, i, frame):
        r = s.men[i]; t = (frame - s.start) / 30; c, n = math.cos(s.h), math.sin(s.h); w = (r["wamp"] if GAITS[s.gait]["v"] else 0.) * math.sin(r["wrate"] * t + r["wph"]); d = GAITS[s.gait]["v"] * r["k"] * t
        return np.array([r["X"] + c * d - n * w, r["Y"] + n * d + c * w, 0.])
    def torch_at(s, i, frame):
        o = FLAME_AT[(s.gait, s.men[i]["v"])] * s.men[i]["k"]; c, n = math.cos(s.h), math.sin(s.h); return s.at(i, frame) + np.array([c * o[0] - n * o[1], n * o[0] + c * o[1], o[2]])


def charge(coll, men, gait="gallop", heading=0., origin=(0, 0), start=1, lod=None, glow=.75, dust=None, travel=True, name="charge", near=None):
    """men: from lanes(). lod: fixed level, or None with near = function(rider dict) -> level. Returns a Charge.
    dust: heading in degrees that the dust cards face (towards the camera), None = no dust."""
    g = GAITS[gait]; n = g["n"]; h = math.radians(heading); c, s = math.cos(h), math.sin(h); nv = len(RIDERS)
    for r in men: r["X"], r["Y"] = origin[0] + c * r["x"] - s * r["y"], origin[1] + s * r["x"] + c * r["y"]; r["lod"] = lod if lod is not None else near(r) if near else 0
    lods = sorted({r["lod"] for r in men}); vs = sorted({r["v"] for r in men}); tag = f"{gait}_{''.join(map(str, lods))}_{''.join(map(str, vs))}"
    def pool(kind, keys):
        co = bpy.data.collections.get(f"CAVP_{kind}_{tag}")
        if not co:
            co = bpy.data.collections.new(f"CAVP_{kind}_{tag}")
            for i, (l, v) in enumerate(keys):
                for k, o in enumerate(bake(kind, gait, v, l)): o.name = f"{kind[0]}{i:02d}_{k:03d}_{gait}"; co.objects.link(o)          # Collection Info sorts by name
        return co
    ph, pr = pool("horse", [(l, 0) for l in lods]), pool("rider", [(l, v) for l in lods for v in vs])
    torch = [i for i, r in enumerate(men) if r["v"] in TORCH]; T = np.array([[men[i]["X"], men[i]["Y"]] for i in torch]).reshape(-1, 2); F1, V1 = {}, {}
    rnd = random.Random(5); fo = np.mean([FLAME_AT[(gait, v)] for v in vs if v in TORCH] or [V(0, 0, 2)], 0)
    def col(k, v): F1.setdefault(k, []).append(float(v))
    def vec(k, v): V1.setdefault(k, []).extend(float(x) for x in v)
    for i, r in enumerate(men):
        li = lods.index(r["lod"]); col("hb", li * n); col("rb", (li * len(vs) + vs.index(r["v"])) * n); col("phase", r["phase"]); col("k", r["k"]); col("wamp", r["wamp"] if g["v"] else 0.); col("wrate", r["wrate"]); col("wph", r["wph"]); col("istorch", i in torch); col("dusty", r.get("dusty", 1))
        vec("hsize", (0, 0, 0) if r["horse"] is None else (r["k"], r["k"] * (-1 if r["mirror"] else 1), r["k"])); vec("rsize", (r["k"],) * 3); o_ = FLAME_AT.get((gait, r["v"]), fo); vec("fo", (c * o_[0] - s * o_[1], s * o_[0] + c * o_[1], o_[2]))
        (ca, cb), (ha, hb) = COATS[r["coat"]], HORSES[r["horse"]]; vec("cA", [x * r["tone"] for x in ca]); vec("cB", cb); vec("hA", [x * r["tone"] for x in ha]); vec("hB", hb)
        if torch:
            d = np.hypot(*(T - (r["X"], r["Y"])).T); o = np.argsort(d); a = torch[o[0]]; b = torch[o[1]] if len(o) > 1 else a; col("i1", a); col("i2", b)      # fixed for the whole clip: a changing nearest torch would pop
        else: col("i1", 0); col("i2", 0)
    me = bpy.data.meshes.new(name); me.from_pydata([(r["X"], r["Y"], 0) for r in men], [], [])
    for k, v in F1.items(): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v)
    for k, v in V1.items(): me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); md = ob.modifiers.new("cavalry", "NODES")
    md.node_group = _nodes(name, ph, pr, n, g["v"] if travel else 0., h, fo, start, bool(torch), glow, travel, dust, float(_step(gait))); return Charge(ob, men, gait, h, start)


def _glow_mesh(h=0., fo=(0, -.45, 2.4)):
    key = f"cav_glow_{h:.3f}_{fo[1]:.2f}"; ob = bpy.data.objects.get(key)          # the painted shadow depends on the heading
    if ob: return ob
    m, n = kit._start(key); m.surface_render_method = "BLENDED"; pos = n("ShaderNodeNewGeometry").outputs["Position"]
    d = n("ShaderNodeVectorMath", props={"operation": "DISTANCE"}, i0=n("ShaderNodeUVMap").outputs[0], i1=(.5, .5, 0)).outputs["Value"]; r2 = n.math("MULTIPLY", n.math("MULTIPLY", d, d), 60.)
    a = n.math("MULTIPLY", n.math("POWER", n.math("ADD", 1., r2), -1.5), n.math("POWER", n.ramp(d, .5, .15), 1.5)); xy = n("ShaderNodeSeparateXYZ", i0=pos).outputs; nz = cloud(n, xy[0], xy[1], 3.); k = n.math("ADD", .35, n.math("MULTIPLY", n.ramp(nz, .32, .72), 1.0))
    # the horse's own soft shadow, thrown away from the torch, is painted into the pool of light
    uv = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]).outputs; c, s = math.cos(h), math.sin(h); X, Y = n.math("MULTIPLY", n.math("SUBTRACT", uv[0], .5), 9.), n.math("MULTIPLY", n.math("SUBTRACT", uv[1], .5), 9.)
    al = n.math("ADD", n.math("ADD", n.math("MULTIPLY", X, c), n.math("MULTIPLY", Y, s)), float(fo[0] + .05)); ac = n.math("ADD", n.math("SUBTRACT", n.math("MULTIPLY", Y, c), n.math("MULTIPLY", X, s)), float(fo[1] - .28))
    q = n.math("SQRT", n.math("ADD", n.math("POWER", n.math("ABSOLUTE", n.math("DIVIDE", al, 1.45)), 2.), n.math("POWER", n.math("ABSOLUTE", n.math("DIVIDE", ac, .75)), 2.))); a = n.math("MULTIPLY", a, n("ShaderNodeMapRange", i0=q, i1=.45, i2=1.25, i3=.16, i4=1.).outputs[0])
    fl = n("ShaderNodeAttribute", props=dict(attribute_name="fl", attribute_type="INSTANCER")).outputs["Fac"]; lv = n("ShaderNodeAttribute", props=dict(attribute_name="glow", attribute_type="INSTANCER")).outputs["Fac"]
    e = n("ShaderNodeEmission", Color=(1., .42, .13, 1), Strength=n.math("MULTIPLY", n.math("MULTIPLY", a, k), n.math("MULTIPLY", fl, lv)))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=e.outputs[0], i1=n("ShaderNodeBsdfTransparent").outputs[0]).outputs[0])
    me = bpy.data.meshes.new(key); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m)
    return bpy.data.objects.new(key, me)


def _dust_mesh():
    """One soft card per horse. The noise is fixed to the world, so the dust hangs still while the horse leaves it; lit by the rider's torch."""
    ob = bpy.data.objects.get("cav_dust")
    if ob: return ob
    m, n = kit._start("cav_dust"); m.surface_render_method = "BLENDED"; pos = n("ShaderNodeNewGeometry").outputs["Position"]; t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30.0"
    s = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]); a = n.math("SUBTRACT", s.outputs[0], .5); b = n.math("SUBTRACT", s.outputs[1], .22); rr = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", a, a), n.math("MULTIPLY", n.math("MULTIPLY", b, b), .42)))
    xy = n("ShaderNodeSeparateXYZ", i0=pos).outputs; nz = cloud(n, n.math("ADD", xy[0], n.math("MULTIPLY", xy[1], .7)), xy[2], 5.5, n.math("MULTIPLY", t.outputs[0], .03), n.math("MULTIPLY", t.outputs[0], -.05)); bottom = n.ramp(s.outputs[1], 0., .16)
    al = n.math("MULTIPLY", n.math("MULTIPLY", n.math("POWER", n.ramp(rr, .5, .05), 1.4), n.ramp(nz, .34, .72)), n.math("MULTIPLY", bottom, .62))
    L = n("ShaderNodeVectorMath", props={"operation": "SUBTRACT"}, i0=n("ShaderNodeAttribute", props=dict(attribute_name="t1", attribute_type="INSTANCER")).outputs["Vector"], i1=pos).outputs[0]; d2 = n("ShaderNodeVectorMath", props={"operation": "DOT_PRODUCT"}, i0=L, i1=L).outputs["Value"]
    fl = n("ShaderNodeAttribute", props=dict(attribute_name="fl", attribute_type="INSTANCER")).outputs["Fac"]; e = n("ShaderNodeEmission", Color=(1., .44, .16, 1), Strength=n.math("ADD", .012, n.math("MULTIPLY", n.math("DIVIDE", fl, n.math("ADD", d2, 2.5)), .85)))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0])
    me = bpy.data.meshes.new("cav_dust"); me.from_pydata([(0, -2.3, -.05), (0, 2.3, -.05), (0, 2.3, 2.5), (0, -2.3, 2.5)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m)
    return bpy.data.objects.new("cav_dust", me)


def _nodes(name, ph, pr, n, speed, h, fo, start, lit, glow, travel, dust=None, step=2.):
    t = bpy.data.node_groups.new(name, "GeometryNodeTree"); N = t.nodes.new; L = t.links.new
    t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); gi, go = N("NodeGroupInput"), N("NodeGroupOutput")
    def put(s, v): L(v, s) if isinstance(v, bpy.types.NodeSocket) else setattr(s, "default_value", v)
    def M(op, a, b=0.):
        x = N("ShaderNodeMath"); x.operation = op; put(x.inputs[0], a); put(x.inputs[1], b); return x.outputs[0]
    def VM(op, a, b=(0, 0, 0), s=None):
        x = N("ShaderNodeVectorMath"); x.operation = op; put(x.inputs[0], a); put(x.inputs[1], b) if s is None else put(x.inputs["Scale"], s); return x.outputs[0]
    def attr(a, typ="FLOAT"): x = N("GeometryNodeInputNamedAttribute"); x.data_type = typ; x.inputs["Name"].default_value = a; return x.outputs["Attribute"]
    def at_index(v, i, typ): x = N("GeometryNodeFieldAtIndex"); x.data_type = typ; x.domain = "POINT"; put(x.inputs["Index"], i); put(x.inputs["Value"], v); return x.outputs[0]
    frame = M("SUBTRACT", N("GeometryNodeInputSceneTime").outputs["Frame"], float(start)); sec = M("DIVIDE", frame, 30.); pose = M("FLOORED_MODULO", M("FLOOR", M("ADD", M("MULTIPLY", M("FLOOR", M("ADD", frame, .001)), step), attr("phase"))), n)
    arg = M("ADD", M("MULTIPLY", attr("wrate"), sec), attr("wph")); amp = attr("wamp") if travel else 0.; k = attr("k"); d = M("MULTIPLY", M("MULTIPLY", sec, k), speed); w = M("MULTIPLY", amp, M("SINE", arg)); dir_, nor = (math.cos(h), math.sin(h), 0), (-math.sin(h), math.cos(h), 0)
    pos = VM("ADD", N("GeometryNodeInputPosition").outputs[0], VM("ADD", VM("SCALE", dir_, s=d), VM("SCALE", nor, s=w))); yaw = M("ADD", h, M("DIVIDE", M("MULTIPLY", M("MULTIPLY", amp, attr("wrate")), M("COSINE", arg)), max(speed, 1.)))
    geo = gi.outputs[0]
    def store(geo, name_, v, typ): x = N("GeometryNodeStoreNamedAttribute"); x.data_type = typ; x.domain = "POINT"; L(geo, x.inputs["Geometry"]); x.inputs["Name"].default_value = name_; put(x.inputs["Value"], v); return x.outputs[0]
    # each rider's own torch point, then the two he is lit by, and the flicker of the first
    own = VM("ADD", pos, VM("SCALE", attr("fo", "FLOAT_VECTOR"), s=k)); i1, i2 = attr("i1"), attr("i2")
    if lit:
        geo = store(geo, "t1", at_index(own, i1, "FLOAT_VECTOR"), "FLOAT_VECTOR"); geo = store(geo, "t2", at_index(own, i2, "FLOAT_VECTOR"), "FLOAT_VECTOR")
        fl = M("ADD", .86, M("ADD", M("MULTIPLY", M("SINE", M("ADD", M("MULTIPLY", frame, .61), M("MULTIPLY", i1, 1.7))), .09), M("MULTIPLY", M("SINE", M("ADD", M("MULTIPLY", frame, 1.37), M("MULTIPLY", i1, 2.9))), .06)))
    else: fl = 0.
    geo = store(geo, "fl", fl, "FLOAT"); geo = store(geo, "glow", float(glow), "FLOAT"); sp = N("GeometryNodeSetPosition"); L(geo, sp.inputs["Geometry"]); L(pos, sp.inputs["Position"])
    # positions are evaluated on the unmoved points above, so freeze pose and yaw as attributes before moving
    pre = store(store(gi.outputs[0], "pose", pose, "FLOAT"), "yaw", yaw, "FLOAT")
    first = next(x for x in t.nodes if x.type == "STORE_NAMED_ATTRIBUTE" and x.inputs["Geometry"].links and x.inputs["Geometry"].links[0].from_node == gi and x.inputs["Name"].default_value != "pose"); L(pre, first.inputs["Geometry"])
    J = N("GeometryNodeJoinGeometry")
    def inst(co, base, size, da, db):
        g_ = sp.outputs[0]
        if da: g_ = store(store(g_, "dyeA", attr(da, "FLOAT_VECTOR"), "FLOAT_VECTOR"), "dyeB", attr(db, "FLOAT_VECTOR"), "FLOAT_VECTOR")
        ip = N("GeometryNodeInstanceOnPoints"); L(g_, ip.inputs["Points"]); rz = N("ShaderNodeCombineXYZ"); L(attr("yaw"), rz.inputs[2]); e = N("FunctionNodeEulerToRotation"); L(rz.outputs[0], e.inputs[0])
        if isinstance(co, bpy.types.Collection):
            ci = N("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = co; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
            L(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True; L(M("ADD", attr(base), attr("pose")), ip.inputs["Instance Index"]); L(attr(size, "FLOAT_VECTOR"), ip.inputs["Scale"]); L(e.outputs[0], ip.inputs["Rotation"])
        else:
            oi = N("GeometryNodeObjectInfo"); oi.transform_space = "ORIGINAL"; oi.inputs["Object"].default_value = co; L(oi.outputs["Geometry"], ip.inputs["Instance"]); oi.inputs["As Instance"].default_value = True; ip.inputs["Scale"].default_value = (9., 9., 9.)
            L(M("GREATER_THAN", attr("istorch"), .5), ip.inputs["Selection"]); tr = N("GeometryNodeTranslateInstances"); L(ip.outputs[0], tr.inputs[0]); c, s = math.cos(h), math.sin(h); tr.inputs["Translation"].default_value = (c * fo[0] - s * fo[1], s * fo[0] + c * fo[1], .02); tr.inputs["Local Space"].default_value = False; L(tr.outputs[0], J.inputs[0]); return
        L(ip.outputs[0], J.inputs[0])
    inst(ph, "hb", "hsize", "hA", "hB"); inst(pr, "rb", "rsize", "cA", "cB")
    if lit and glow: inst(_glow_mesh(h, fo), None, None, None, None)
    if dust is not None:
        ip = N("GeometryNodeInstanceOnPoints"); L(sp.outputs[0], ip.inputs["Points"]); L(M("GREATER_THAN", attr("dusty"), .5), ip.inputs["Selection"]); oi = N("GeometryNodeObjectInfo"); oi.transform_space = "ORIGINAL"; oi.inputs["Object"].default_value = _dust_mesh(); oi.inputs["As Instance"].default_value = True; L(oi.outputs["Geometry"], ip.inputs["Instance"])
        e = N("FunctionNodeEulerToRotation"); e.inputs[0].default_value = (0, 0, math.radians(dust)); L(e.outputs[0], ip.inputs["Rotation"]); tr = N("GeometryNodeTranslateInstances"); L(ip.outputs[0], tr.inputs[0]); tr.inputs["Translation"].default_value = (-1.7 * math.cos(h), -1.7 * math.sin(h), 0); tr.inputs["Local Space"].default_value = False; L(tr.outputs[0], J.inputs[0])
    L(J.outputs[0], go.inputs[0]); return t


# ------------------------------------------------------------------ clips: one-shot moves that start and end exactly on a loop pose
def _curve(*k): u = np.array([a for a, _ in k]); w = np.array([b for _, b in k], float); return lambda t: _ease_interp(t, u, w)
def _ease_interp(t, u, w):
    t = np.clip(t, u[0], u[-1]); i = np.clip(np.searchsorted(u, t, "right") - 1, 0, len(u) - 2); s = (t - u[i]) / (u[i + 1] - u[i]); s = s * s * (3 - 2 * s); return w[i] + (w[i + 1] - w[i]) * s


# enter / leave = the loop before and after; sec = length; v = speed; turn = total turn in degrees (left +) over its time curve; rear, look, bend = degrees
CLIPS = {
    "wheel": dict(enter="gallop", leave="gallop", sec=2.8, v=((0, 10), (.15, 10), (1.15, 4.2), (1.75, 4.2), (2.75, 10), (2.8, 10)), turn=((0, 0), (.35, 0), (2.45, 172), (2.8, 172)), look=((0, 0), (.5, 35), (1.7, 25), (2.3, 0), (2.8, 0))),
    "rear": dict(enter="gallop", leave="stand", sec=3.6, v=((0, 10), (.10, 10), (1.05, .0), (3.6, 0)), turn=((0, 0), (.4, 0), (1.9, 26), (3.6, 26)), rear=((0, 0), (.85, 0), (1.45, 30), (1.80, 27), (2.40, 0), (3.6, 0)), bend=((0, 0), (.9, 0), (1.4, 9), (2.2, 0), (3.6, 0))),
    "halt": dict(enter="walk", leave="stand", sec=1.8, v=((0, 1.5), (.2, 1.5), (1.2, 0), (1.8, 0)), turn=((0, 0), (1.8, 0))),
    "start": dict(enter="stand", leave="walk", sec=1.6, v=((0, 0), (.2, 0), (1.2, 1.5), (1.6, 1.5)), turn=((0, 0), (1.6, 0))),
    "turn_away": dict(enter="stand", leave="walk", sec=4.2, v=((0, 0), (.45, 0), (1.3, .75), (3.0, .85), (3.9, 1.5), (4.2, 1.5)), turn=((0, 0), (.5, 0), (3.5, 165), (4.2, 165)), look=((0, 0), (.6, 40), (2.6, 22), (3.4, 0), (4.2, 0))),
    "spring": dict(enter="stand", leave="gallop", sec=2.6, v=((0, 0), (.2, 0), (2.3, 10), (2.6, 10)), turn=((0, 0), (2.6, 0)), bend=((0, 0), (.6, 7), (2.3, 0), (2.6, 0))),
}
for _k in ("wheel", "rear", "turn_away"): CLIPS[_k + "_r"] = dict(CLIPS[_k], turn=tuple((a, -b) for a, b in CLIPS[_k]["turn"]), look=tuple((a, -b) for a, b in CLIPS[_k].get("look", ((0, 0), (1, 0)))))
_plan = {}


def clip_plan(name):
    """Root track and planted feet of a clip. Every hoof is given a fixed place on the ground for each stance, so it cannot slide or jump."""
    if name in _plan: return _plan[name]
    D = CLIPS[name]; H = 240; T = D["sec"]; z = 1.
    if D["leave"] != "stand":                          # the clip is made a little longer or shorter, so that a whole number of strides fits
        q = np.linspace(0, T, 2000); w = _curve(*D["v"])(q); end = float(np.where(w < .04, 0, 1 / np.interp(w, _V, _TAB["T"])).mean() * T); z = round(end) / end; z = round(T * z * 30) / 30 / T
    D = {k: tuple((a * z, b) for a, b in c) if isinstance(c, tuple) else c for k, c in D.items()}; T *= z; N = int(round(T * H)); t = np.arange(-H, N + H + 1) / H; tc = np.clip(t, 0, T); cv = lambda k, z=((0, 0), (1, 0)): _curve(*D.get(k, z))(tc)
    v = cv("v"); yaw = np.radians(cv("turn")); rear = cv("rear"); look = cv("look"); bend = cv("bend"); i0 = H; i1 = H + N
    x = np.concatenate([[0], np.cumsum((v * np.cos(yaw))[:-1])]) / H; y = np.concatenate([[0], np.cumsum((v * np.sin(yaw))[:-1])]) / H; x -= x[i0]; y -= y[i0]
    Tv, duty = np.interp(v, _V, _TAB["T"]), np.interp(v, _V, _TAB["duty"]); still = v < .04; rate = np.where(still, 0, 1 / Tv); ph = np.concatenate([[0], np.cumsum(rate[:-1])]) / H; s0 = D["enter"] == "stand"; s1 = D["leave"] == "stand"
    ph -= ph[i0]
    if not s1: end = ph[i1]; goal = max(1, round(end)); mid = np.array([S.ss(a) for a in (t - .15 * T) / (.7 * T)]); ph = ph + (goal - end) * mid                 # leaves on pose 0 of the next loop
    C_ = np.cos(yaw), np.sin(yaw); wd = lambda i, p: np.array([x[i] + C_[0][i] * p[0] - C_[1][i] * p[1], y[i] + C_[1][i] * p[0] + C_[0][i] * p[1]]); lc = lambda i, q: np.array([C_[0][i] * (q[0] - x[i]) + C_[1][i] * (q[1] - y[i]), -C_[1][i] * (q[0] - x[i]) + C_[0][i] * (q[1] - y[i])])
    rest = (-.07, .05, .04, -.04); feet = np.zeros((N, 4, 4)); step = H // 30
    for L in range(4):
        fore = LEGS[L][1]; o = np.interp(np.maximum(v, 5.6) if "gallop" in (D["enter"], D["leave"]) else v, _V, _TAB[f"o{L}"]); f = (ph - o); on = (f % 1.) < duty          # a galloping horse keeps the canter order when it slows
        if s0: k = np.argmax(~still & (t > 0)); on[:k + 1] = True
        if s1:                                         # nobody starts a new step in the last moments; whoever is in the air lands
            k = np.argmax(still & (t > .3)); lim = k - int(.12 * H); j = lim
            if not on[lim]: j = lim + int(np.argmax(on[lim:])) if on[lim:k].any() else min(k + int(.10 * H), len(on) - 1)
            on[j:] = True; 
            if not on[lim]: on[lim:j] = False
        if fore and rear.max() > 0: a = np.nonzero(rear > .4)[0]; on[a[0]:a[-1] + 1] = False
        if not fore and rear.max() > 0: a = np.nonzero(rear > .4)[0]; on[a[0]:a[-1] + 1] = True
        e = np.flatnonzero(np.diff(on.astype(int))) + 1; e = np.concatenate([[0], e, [len(on)]]); runs = [(a, b, bool(on[a])) for a, b in zip(e, e[1:])]; plant = {}
        for a, b, g in runs:
            if not g: continue
            m = (a + b) // 2; hx = home(L, v[m])[:2]
            if s0 and a == 0: m = i0; hx = home(L, 0)[:2] + V(rest[L], 0)
            elif s1 and b == len(on): m = i1; hx = home(L, 0)[:2] + V(rest[L], 0)
            else:                                        # a stance cut short by the edge of the window keeps its true middle
                d = duty[m]
                if a == 0 or b == len(on): c0 = np.round(f[m] - d / 2); m = int(np.argmin(abs(f - (c0 + d / 2))))
                hx = home(L, v[m])[:2]
            plant[a] = plant[b] = wd(m, hx)
        for k in range(N // step):
            i = i0 + k * step; a, b, g = next(r for r in runs if r[0] <= i < r[1]); vi = max(v[i], .3); gg = dict(v=vi, T=float(np.interp(vi, _V, _TAB["T"])), duty=float(np.interp(vi, _V, _TAB["duty"]))); hh = vi * gg["T"] * gg["duty"] / 2; hm = home(L, v[i])
            if g:
                p = lc(i, plant[a if a in plant else b]); stance = gg["duty"] * gg["T"] * H; s = 1 - (b - i) / stance if b < len(on) else 0.; q = hoof(gg["duty"] * float(np.clip(s, 0, .999)), gg, fore); feet[k, L] = (*p, 0, q[2])
            else:
                u = (i - a) / (b - a); w = S.ss(u); q = hoof(gg["duty"] + (1 - gg["duty"]) * u, gg, fore); va, vb = max(v[a], .3), max(v[min(b, len(v) - 1)], .3); ho = lambda vv: vv * np.interp(vv, _V, _TAB["T"]) * np.interp(vv, _V, _TAB["duty"]) / 2
                ea = lc(a, plant.get(a, wd(a, hm))) - home(L, v[a])[:2] - V(-ho(va), 0); eb = lc(b if b < len(on) else i, plant.get(b, wd(i, hm))) - home(L, v[min(b, len(v) - 1)])[:2] - V(ho(vb), 0); dxy = ea * (1 - w) + eb * w
                long = np.clip((b - a) / H / ((1 - gg["duty"]) * gg["T"]) - 1.1, 0, 1); lim = float(np.interp(v[i], (5.5, 8.), (.70, 1.3))) if fore else 1.3          # a drawn-out step is lifted higher; a slow horse does not over-reach
                feet[k, L] = (hm[0] + float(np.clip(q[0] + dxy[0], -lim, lim + .08)), hm[1] + dxy[1], q[1] + .16 * long * math.sin(PI * u) ** .6, q[2])
    ix = i0 + np.arange(N // step + 1) * step; clock = (t[ix] - T) if s1 else t[ix]
    _plan[name] = dict(n=N // step, x=x[ix], y=y[ix], yaw=yaw[ix], v=v[ix], ph=ph[ix], rear=rear[ix], look=look[ix], bend=bend[ix], clock=clock, feet=feet, lean=np.degrees(np.arctan2(v * np.gradient(yaw) * H, 9.81))[ix] * .45); return _plan[name]


def clip_rig(name, f):
    P = clip_plan(name); v = float(P["v"][f]); rr = float(P["rear"][f]); p = params(v); ft = [tuple(a) for a in P["feet"][f]]; R = Rig(p, float(P["ph"][f]), v, ft, clock=float(P["clock"][f]), rear=rr, lean=float(P["lean"][f]), turn=float(np.clip(P["look"][f], -40, 40)) * .55)
    if rr > .01:                                       # forelegs fold and paw while the chest is up
        w = S.ss(rr / 13)
        for i in (2, 3):
            hm = home(i, 0); a = R.HIP + R.Ox + R.Rx @ (V(hm[0] + .20 + (.10 if i == 2 else -.02), hm[1], .56 + (.10 if i == 2 else 0) + .05 * math.sin(f * .5 + i * 2)) - R.HIP); o = ft[i]; ft[i] = (o[0] * (1 - w) + a[0] * w, o[1] * (1 - w) + a[1] * w, o[2] * (1 - w) + a[2] * w, o[3] * (1 - w) + 72 * w)
    return R


def clip_mean(R):
    m = np.mean([Rig(R.p, k / 8, R.v, R.feet, clock=R.clock).B((-.07, 0, 1.485)) for k in range(8)], 0) if R.v > .05 else Rig(R.p, .15, 0, R.feet, clock=R.clock).B((-.07, 0, 1.485)); return R.HIP + R.Ox + R.Rx @ (m - R.HIP) if R.extra else m


def frames(name): """Film frames of a clip.""" ; return clip_plan(name)["n"]
def npose(g): return GAITS[g]["n"] if g in GAITS else clip_plan(g)["n"]


# ------------------------------------------------------------------ rides: paths, clips and mixed movement, one table row per rider and frame
class Ride(Charge):
    """Same questions as a Charge: at(i, frame), torch_at(i, frame), men, ob, start; also yaw(i, frame)."""
    def __init__(s, ob, men, tab, start): s.ob, s.men, s.tab, s.start = ob, men, tab, start
    def _row(s, k, i, frame): f = min(max(frame - s.start, 0), s.tab[k].shape[0] - 1); a = int(f); b = min(a + 1, s.tab[k].shape[0] - 1); return s.tab[k][a, i] + (s.tab[k][b, i] - s.tab[k][a, i]) * (f - a)
    def at(s, i, frame): return s._row("pos", i, frame)
    def yaw(s, i, frame): return float(s._row("yaw", i, frame))
    def torch_at(s, i, frame): return s._row("fire", i, frame)


def path_line(points, step=.5, far=400.):
    """Smooth line through the points (x, y), extended straight at both ends."""
    P = np.array([p[:2] for p in points], float); u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); K = np.column_stack([u, P]); Q = P if len(P) == 2 else np.array([spline(x, K) for x in np.linspace(0, u[-1], max(8, int(u[-1] / step)))])          # spaced by distance: uneven points must not make it double back
    a, b = S.unit(Q[1] - Q[0]), S.unit(Q[-1] - Q[-2]); return np.concatenate([[Q[0] - a * far], Q, [Q[-1] + b * far]]), far


def _offset(L, lat):
    T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; P = L + lat * np.stack([-T[:, 1], T[:, 0]], 1); return P, np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]), np.unwrap(np.arctan2(T[:, 1], T[:, 0]))


def ride(coll, men, F, path=None, s0=0., heading=0., origin=(0, 0), acts=("gallop",), start=1, ground=None, lod=0, glow=.75, name="ride", face=None):
    """Riders on a path and / or through a list of moves.
    men     from lanes() or one(): x = place along the way (minus = behind), y = to the left of it. A man may carry his own r["acts"], r["heading"], r["hold"] (extra frames before his first clip).
    path    [(x, y), ...] or None (straight along heading from origin). s0 = metres along the path where x = 0 lies. Keep bends wider than 20 m for a gallop.
    acts    moves in order: a loop ("gallop" "canter" "trot" "walk" "stand" "led"), alone or as (loop, frames), and clips from CLIPS. ("gallop", 60), "wheel", "gallop".
            A loop before a clip is cut to the frame; other loops last whole strides, at least the frames given. After a clip riders go on straight, off the path.
    A man with r["lit"] = frame (kit w_torch) holds a dead torch until that frame.
    ground  function (x, y) -> height.   lod  0 near, 1, 2 far, 3 = HERO (muscle, tendons, strands), or function(rider) -> level."""
    N = len(men); tab = {k: np.zeros((F + 2, N, 3)) for k in ("pos", "fire")}; tab.update(yaw=np.zeros((F + 2, N)), key=np.empty((F + 2, N), object)); h0 = math.radians(heading); L = None; tilt = np.zeros((F + 2, N, 3))          # tilt: horse, rider and the pool of torchlight follow the slope
    if path is not None: L, far = path_line(path)
    for i, r in enumerate(men):
        A_ = [(a, None) if isinstance(a, str) else tuple(a) for a in r.get("acts", acts)]; r["lod"] = lod(r) if callable(lod) else r.get("hero") and HERO or lod; hd = math.radians(r.get("heading", heading)); k_ = r["k"]; f = 0; seq = []; free = None; dist = 0.
        c, s = math.cos(h0), math.sin(h0); P0_ = V(origin[0] + c * r["x"] - s * r["y"], origin[1] + s * r["x"] + c * r["y"]); line = _offset(L, r["y"]) if L is not None else None; base = (far if L is not None else 0.) + s0 + r["x"]
        if line: base = float(np.interp(base, np.concatenate([[0], np.cumsum(np.hypot(*np.diff(L, axis=0).T))]), line[1]))
        phase = r["phase"]; j = 0
        while f < F + 2 and j < len(A_):
            g, dur = A_[j]; nxt = A_[j + 1][0] if j + 1 < len(A_) else None
            if g in GAITS:
                n = GAITS[g]["n"]; st = _step(g); cyc = n / st; first = j == 0
                if nxt is None: dur = F + 2 - f
                elif first:
                    dur = int((dur or cyc) + r.get("hold", 0)); phase = (-dur * st) % n          # arrives on pose 0 exactly when the clip starts
                else: dur = int(math.ceil((dur or cyc) / cyc) * cyc)
                if not first: phase = 0
                v = GAITS[g]["v"] * k_; amp = r["wamp"] if v and not (free is not None or nxt) else 0.
                for q in range(dur):
                    if f >= F + 2: break
                    d = dist + v * q / 30; tm = f / 30; w = amp * math.sin(r["wrate"] * tm + r["wph"]); dw = amp * r["wrate"] * math.cos(r["wrate"] * tm + r["wph"]) / max(v, 1.)
                    if free is not None: X, Y, a = free[0] + math.cos(free[2]) * d, free[1] + math.sin(free[2]) * d, free[2]
                    elif line: X, Y, a = (float(np.interp(base + d, line[1], z)) for z in (line[0][:, 0], line[0][:, 1], line[2]))
                    else: X, Y, a = P0_[0] + math.cos(hd) * d, P0_[1] + math.sin(hd) * d, hd
                    tab["pos"][f, i, :2] = X - math.sin(a) * w, Y + math.cos(a) * w; tab["yaw"][f, i] = a + dw; tab["key"][f, i] = (g, int(math.floor(q * st + phase + 1e-6)) % n); f += 1
                dist += v * dur / 30
            else:
                P = clip_plan(g); want = CLIPS[g]["enter"]
                if not j or A_[j - 1][0] != want: raise ValueError(f"clip {g} must follow the loop {want}")
                if nxt != CLIPS[g]["leave"]: raise ValueError(f"clip {g} must be followed by the loop {CLIPS[g]['leave']}")
                if free is not None: o = (free[0] + math.cos(free[2]) * dist, free[1] + math.sin(free[2]) * dist, free[2])
                elif line: o = tuple(float(np.interp(base + dist, line[1], z)) for z in (line[0][:, 0], line[0][:, 1], line[2]))
                else: o = (P0_[0] + math.cos(hd) * dist, P0_[1] + math.sin(hd) * dist, hd)
                ca, sa = math.cos(o[2]), math.sin(o[2]); w = lambda q: (o[0] + k_ * (ca * P["x"][q] - sa * P["y"][q]), o[1] + k_ * (sa * P["x"][q] + ca * P["y"][q]), o[2] + P["yaw"][q])
                for q in range(P["n"]):
                    if f >= F + 2: break
                    X, Y, a = w(q); tab["pos"][f, i, :2] = X, Y; tab["yaw"][f, i] = a; tab["key"][f, i] = (g, q); f += 1
                free = w(P["n"]); dist = 0.
            j += 1
        if ground:
            tab["pos"][:, i, 2] = [ground(X, Y) for X, Y in tab["pos"][:, i, :2]]
            for q in range(F + 2): X, Y, a = *tab["pos"][q, i, :2], tab["yaw"][q, i]; ca, sa = math.cos(a), math.sin(a); u = lambda dx, dy: (ground(X + dx, Y + dy) - ground(X - dx, Y - dy)) / 6.; tilt[q, i] = math.atan(u(-3 * sa, 3 * ca)), -math.atan(u(3 * ca, 3 * sa)), 0
    # which meshes are needed; index = position in the pool collection
    kit_at = lambda r, f: KIT["w_unlit"] if f < r.get("lit", -1) else r["v"]
    used = sorted({(r["lod"], tab["key"][f, i][0], kit_at(r, f)) for i, r in enumerate(men) for f in range(F + 2)}); hk = sorted({(l, g) for l, g, _ in used}); tag = f"{name}_{len(bpy.data.collections)}"; hb, rb = {}, {}
    def pool(kind, keys, base):
        co = bpy.data.collections.new(f"CAVR_{kind}_{tag}"); k = 0
        for key in keys:
            base[key] = k
            for o in bake(kind, key[1], key[2] if len(key) > 2 else 0, key[0]): d = bpy.data.objects.new(f"{tag}{kind[0]}{k:05d}", o.data); co.objects.link(d); k += 1
        return co
    ph, pr = pool("horse", hk, hb), pool("rider", used, rb); torch = [i for i, r in enumerate(men) if r["v"] in TORCH]
    hi = np.zeros((F + 2, N)); ri = np.zeros((F + 2, N))
    for i, r in enumerate(men):
        for f in range(F + 2):
            g, q = tab["key"][f, i]; hi[f, i] = hb[(r["lod"], g)] + q; ri[f, i] = rb[(r["lod"], g, kit_at(r, f))] + q
            if i in torch: o = FIRE[(g, r["v"])][q] if g in CLIPS else FLAME_AT[(g, r["v"])]; o = o * r["k"]; a = tab["yaw"][f, i]; tab["fire"][f, i] = tab["pos"][f, i] + (math.cos(a) * o[0] - math.sin(a) * o[1], math.sin(a) * o[0] + math.cos(a) * o[1], o[2])
            if i in torch and f < r.get("lit", -1): tab["fire"][f, i] = (0, 0, -900)
    tm = bpy.data.meshes.new(name + "_table"); tm.from_pydata(tab["pos"].reshape(-1, 3).tolist(), [], []); to = bpy.data.objects.new(name + "_table", tm)
    for k, a in (("hi", hi), ("ri", ri), ("ty", tab["yaw"])): tm.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", a.ravel().astype(np.float32))
    tm.attributes.new("tt", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", tilt.ravel().astype(np.float32)); tm.attributes.new("tp", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", tab["pos"].ravel().astype(np.float32)); tm.attributes.new("tf", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", tab["fire"].ravel().astype(np.float32))
    me = bpy.data.meshes.new(name); me.from_pydata(tab["pos"][0].tolist(), [], []); V1, i12 = {}, []
    for i, r in enumerate(men):
        (ca, cb), (ha, hb_) = COATS[r["coat"]], HORSES[r["horse"] or 0]
        for k, val in (("hsize", (0, 0, 0) if r["horse"] is None else (r["k"], r["k"] * (-1 if r["mirror"] else 1), r["k"])), ("rsize", (r["k"],) * 3), ("cA", [x * r["tone"] for x in ca]), ("cB", cb), ("hA", [x * r["tone"] for x in ha]), ("hB", hb_)): V1.setdefault(k, []).extend(map(float, val))
        d = sorted((float(np.linalg.norm(tab["pos"][::8, i, :2] - tab["pos"][::8, j, :2], axis=1).mean()), j) for j in torch); i12.append((d[0][1], d[min(1, len(d) - 1)][1]) if d else (0, 0))
    for k, a in V1.items(): me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a)
    for k, a in (("i1", [a for a, _ in i12]), ("i2", [b for _, b in i12]), ("istorch", [i in torch for i in range(N)])): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.array(a, np.float32))
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); ob.modifiers.new("ride", "NODES").node_group = _ride_nodes(name, ph, pr, to, N, F, start, bool(torch), glow); return Ride(ob, men, tab, start)


def _ride_nodes(name, ph, pr, table, N_, F, start, lit, glow):
    t = bpy.data.node_groups.new(name, "GeometryNodeTree"); N = t.nodes.new; L = t.links.new
    t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); gi, go = N("NodeGroupInput"), N("NodeGroupOutput")
    def put(s, v): L(v, s) if isinstance(v, bpy.types.NodeSocket) else setattr(s, "default_value", v)
    def M(op, a, b=0.): x = N("ShaderNodeMath"); x.operation = op; put(x.inputs[0], a); put(x.inputs[1], b); return x.outputs[0]
    def attr(a, typ="FLOAT"): x = N("GeometryNodeInputNamedAttribute"); x.data_type = typ; x.inputs["Name"].default_value = a; return x.outputs["Attribute"]
    def store(g, k, v, typ="FLOAT"): x = N("GeometryNodeStoreNamedAttribute"); x.data_type = typ; x.domain = "POINT"; L(g, x.inputs["Geometry"]); x.inputs["Name"].default_value = k; put(x.inputs["Value"], v); return x.outputs[0]
    oi = N("GeometryNodeObjectInfo"); oi.transform_space = "ORIGINAL"; oi.inputs["Object"].default_value = table; tb = oi.outputs["Geometry"]
    fr = M("MINIMUM", M("MAXIMUM", M("SUBTRACT", N("GeometryNodeInputSceneTime").outputs["Frame"], float(start)), 0.), float(F)); f0 = M("FLOOR", M("ADD", fr, .001)); u = M("MAXIMUM", M("SUBTRACT", fr, f0), 0.)
    def row(k, i, add, typ): x = N("GeometryNodeSampleIndex"); x.data_type = typ; x.domain = "POINT"; L(tb, x.inputs["Geometry"]); L(attr(k, typ), x.inputs["Value"]); L(M("ADD", M("MULTIPLY", M("ADD", f0, float(add)), float(N_)), i), x.inputs["Index"]); return x.outputs[0]
    def lerp(k, i, typ):
        a, b = row(k, i, 0, typ), row(k, i, 1, typ)
        if typ == "FLOAT": return M("ADD", a, M("MULTIPLY", M("SUBTRACT", b, a), u))
        d = N("ShaderNodeVectorMath"); d.operation = "SUBTRACT"; L(b, d.inputs[0]); L(a, d.inputs[1]); s = N("ShaderNodeVectorMath"); s.operation = "SCALE"; L(d.outputs[0], s.inputs[0]); L(u, s.inputs["Scale"]); p = N("ShaderNodeVectorMath"); L(a, p.inputs[0]); L(s.outputs[0], p.inputs[1]); return p.outputs[0]
    me_ = N("GeometryNodeInputIndex").outputs[0]; g = gi.outputs[0]; i1, i2 = attr("i1"), attr("i2")
    g = store(g, "yaw", lerp("ty", me_, "FLOAT")); g = store(g, "tilt", lerp("tt", me_, "FLOAT_VECTOR"), "FLOAT_VECTOR"); g = store(g, "hidx", row("hi", me_, 0, "FLOAT")); g = store(g, "ridx", row("ri", me_, 0, "FLOAT")); g = store(g, "glow", float(glow))
    if lit:
        g = store(g, "t1", lerp("tf", i1, "FLOAT_VECTOR"), "FLOAT_VECTOR"); g = store(g, "t2", lerp("tf", i2, "FLOAT_VECTOR"), "FLOAT_VECTOR"); g = store(g, "own", row("tf", me_, 0, "FLOAT_VECTOR"), "FLOAT_VECTOR")
        g = store(g, "fl", M("ADD", .86, M("ADD", M("MULTIPLY", M("SINE", M("ADD", M("MULTIPLY", fr, .61), M("MULTIPLY", i1, 1.7))), .09), M("MULTIPLY", M("SINE", M("ADD", M("MULTIPLY", fr, 1.37), M("MULTIPLY", i1, 2.9))), .06))))
    else: g = store(g, "fl", 0.)
    sp = N("GeometryNodeSetPosition"); L(g, sp.inputs["Geometry"]); L(lerp("tp", me_, "FLOAT_VECTOR"), sp.inputs["Position"]); J = N("GeometryNodeJoinGeometry")
    def rot(): tl = N("ShaderNodeSeparateXYZ"); L(attr("tilt", "FLOAT_VECTOR"), tl.inputs[0]); rz = N("ShaderNodeCombineXYZ"); L(tl.outputs[0], rz.inputs[0]); L(tl.outputs[1], rz.inputs[1]); L(attr("yaw"), rz.inputs[2]); e = N("FunctionNodeEulerToRotation"); L(rz.outputs[0], e.inputs[0]); return e.outputs[0]
    for co, idx, size, da, db in ((ph, "hidx", "hsize", "hA", "hB"), (pr, "ridx", "rsize", "cA", "cB")):
        g_ = store(store(sp.outputs[0], "dyeA", attr(da, "FLOAT_VECTOR"), "FLOAT_VECTOR"), "dyeB", attr(db, "FLOAT_VECTOR"), "FLOAT_VECTOR"); ip = N("GeometryNodeInstanceOnPoints"); L(g_, ip.inputs["Points"])
        ci = N("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = co; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True; L(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True
        L(attr(idx), ip.inputs["Instance Index"]); L(attr(size, "FLOAT_VECTOR"), ip.inputs["Scale"]); L(rot(), ip.inputs["Rotation"]); L(ip.outputs[0], J.inputs[0])
    if lit and glow:                                     # pool of light under each torch, at the height of the rider's own ground
        a, b = N("ShaderNodeSeparateXYZ"), N("ShaderNodeSeparateXYZ"); L(attr("own", "FLOAT_VECTOR"), a.inputs[0]); L(N("GeometryNodeInputPosition").outputs[0], b.inputs[0]); c = N("ShaderNodeCombineXYZ"); L(a.outputs[0], c.inputs[0]); L(a.outputs[1], c.inputs[1]); L(M("ADD", M("ADD", b.outputs[2], .03), M("MINIMUM", 0., M("ADD", a.outputs[2], 500.))), c.inputs[2])          # an unlit torch has its pool far below
        s2 = N("GeometryNodeSetPosition"); L(sp.outputs[0], s2.inputs["Geometry"]); L(c.outputs[0], s2.inputs["Position"]); ip = N("GeometryNodeInstanceOnPoints"); L(s2.outputs[0], ip.inputs["Points"]); L(M("GREATER_THAN", attr("istorch"), .5), ip.inputs["Selection"]); o2 = N("GeometryNodeObjectInfo"); o2.transform_space = "ORIGINAL"
        o2.inputs["Object"].default_value = _glow_mesh(0.); o2.inputs["As Instance"].default_value = True; L(o2.outputs["Geometry"], ip.inputs["Instance"]); ip.inputs["Scale"].default_value = (9., 9., 9.); L(rot(), ip.inputs["Rotation"]); L(ip.outputs[0], J.inputs[0])
    L(J.outputs[0], go.inputs[0]); return t


def clearance(rides, F, fixed=(), first=1, step=3):
    """Smallest distance over the shot between riders of all rides, and to fixed (x, y, radius) things. Horses are 0.6 m wide and 2.6 m long: keep 1.2 m side by side."""
    a = b = (1e9,); X = np.array([(x, y) for x, y, _ in fixed]).reshape(-1, 2); R = np.array([r for *_, r in fixed])
    for f in range(first, F + 1, step):
        P = np.array([ch.at(i, f)[:2] for ch in rides for i in range(len(ch.men))]); D = np.hypot(*(P[:, None] - P[None]).transpose(2, 0, 1)); np.fill_diagonal(D, 1e9); a = min(a, (float(D.min()), f, *map(int, np.unravel_index(D.argmin(), D.shape))))
        if len(X): E = np.hypot(*(P[:, None] - X[None]).transpose(2, 0, 1)) - R; b = min(b, (float(E.min()), f, *map(int, np.unravel_index(E.argmin(), E.shape))))
    print(f"CLEARANCE rider-rider {a[0]:.2f} m (frame, i, j {a[1:]}), rider-fixed {b[0]:.2f} m {b[1:]}"); return a, b


def lamps(coll, ch, idx, F, power=160., reach=14., first=1):
    """Real shadowless lamps riding with the torches idx: they light ground, tents and standing men."""
    from build_ships import _fcurves
    for i in idx:
        l = bpy.data.lights.new("cav_lamp", "POINT"); l.color = (1., .47, .17); l.use_shadow = False; l.shadow_soft_size = .3; l.use_custom_distance = True; l.cutoff_distance = reach; l.specular_factor = .2
        o = bpy.data.objects.new("cav_lamp", l); coll.objects.link(o); l.driver_add("energy").driver.expression = f"{power}*(.86+.09*sin((frame-{ch.start})*.61+{i * 1.7:.3f})+.06*sin((frame-{ch.start})*1.37+{i * 2.9:.3f}))"
        for f in range(first, F + 2): o.location = ch.torch_at(i, f); o.keyframe_insert("location", frame=f)
        for fc in _fcurves(o.animation_data.action):
            for k in fc.keyframe_points: k.interpolation = "LINEAR"




def haze_cards(c, cards, face, F, gone=None):
    """Smoke that glows from the fires behind it. cards: (x, y, z, width, strength, drift m/s along x, y); face = degrees they look towards (the camera).
    Keep every card more than 6 m from the lens and few of them behind one another. gone = (first, last): frames over which the smoke thins out to nothing."""
    from build_ships import _fcurves
    m, n = kit._start("glow_smoke"); m.surface_render_method = "BLENDED"; uv = n("ShaderNodeUVMap").outputs[0]; info = n("ShaderNodeObjectInfo"); t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30*.09"
    s = n("ShaderNodeSeparateXYZ", i0=uv); a = n.math("SUBTRACT", s.outputs[0], .5); b = n.math("SUBTRACT", s.outputs[1], .30); d = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", a, a), n.math("MULTIPLY", n.math("MULTIPLY", b, b), .55)))
    nz = cloud(n, n.math("ADD", s.outputs[0], n.math("MULTIPLY", info.outputs["Random"], 9.)), s.outputs[1], .9, n.math("MULTIPLY", t.outputs[0], .25), n.math("MULTIPLY", t.outputs[0], -.3))
    al = n.math("MULTIPLY", n.math("MULTIPLY", n.math("POWER", n.ramp(d, .5, .02), 1.5), n.math("ADD", .35, n.math("MULTIPLY", n.ramp(nz, .36, .72), .75))), .8); e = n("ShaderNodeEmission", Color=(1., .40, .13, 1), Strength=n.math("MULTIPLY", info.outputs["Alpha"], n.math("ADD", .3, n.ramp(s.outputs[1], 1., .1))))
    if gone: d_ = n("ShaderNodeValue"); d_.outputs[0].driver_add("default_value").driver.expression = f"1-smoothstep({gone[0]},{gone[1]},frame)"; al = n.math("MULTIPLY", al, d_.outputs[0])
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0])
    me = bpy.data.meshes.new("glow_smoke"); me.from_pydata([(0, -.5, 0), (0, .5, 0), (0, .5, .5), (0, -.5, .5)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m)
    for x, y, z, w, k, vx, vy in cards:
        o = bpy.data.objects.new("glow_smoke", me); c.objects.link(o); o.visible_shadow = False; o.scale = (1, w, w * .62); o.color = (1, 1, 1, k); o.rotation_euler.z = math.radians(face)
        for f in (0, F + 1): o.location = (x + vx * f / 30, y + vy * f / 30, z); o.keyframe_insert("location", frame=f)
        for fc in _fcurves(o.animation_data.action):
            for q in fc.keyframe_points: q.interpolation = "LINEAR"


# ------------------------------------------------------------------ tests: run_blender.py blender/build_cavalry.py <mode>
def one(v="w_plain", x=0., y=0., coat=None, horse=0, mirror=False, k=1., phase=0, lod=0, **kw):
    """One rider for charge() or ride(). v = a name in KIT or a number; hero=True for the detailed horse and rider (ride only)."""
    return dict(x=x, y=y, k=k, phase=phase, v=KIT[v] if isinstance(v, str) else v, coat=COAT_OF.get(v, 0) if coat is None else coat, horse=horse, mirror=mirror, wamp=0., wrate=1., wph=0., tone=1., **kw)
def _one(v=3, phase=0, x=0, y=0, coat=0, horse_=0, mirror=False, lod=0): return one(v, x, y, coat, horse_, mirror, 1., phase, lod)


def _pts(what="h"):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for i in dg.object_instances:
        if i.is_instance and i.object.type == "MESH" and what in i.object.name: P = np.empty(len(i.object.data.vertices) * 3, np.float32); i.object.data.vertices.foreach_get("co", P); out.append(P.reshape(-1, 3) @ np.array(i.matrix_world.to_3x3()).T + np.array(i.matrix_world.translation))
    return out


def measure(F, tag):
    """On the evaluated scene: slip of planted hooves, and the largest change of speed of any point from frame to frame (a pose jump shows as a spike)."""
    sc = bpy.context.scene
    for w in ("h", "r"):
        P = []
        for f in range(1, F + 1): sc.frame_set(f); P.append(np.concatenate([p for p in _pts(f"{tag}{w}")]))
        P = np.array(P); d = np.linalg.norm(np.diff(P, axis=0), axis=2); acc = np.linalg.norm(np.diff(P, 2, axis=0), axis=2); q = np.quantile(acc, .98, axis=1); top = np.argsort(-q)[:4]; print(f"JUMP {tag}{w} 98% second difference, median {np.median(q) * 100:.1f} cm, worst", [(int(i) + 2, round(float(q[i]) * 100, 1)) for i in top])
        if w == "h":
            on = (P[:-1, :, 2] < .012) & (P[1:, :, 2] < .012) & (P[:-1, :, 2] > -.05); s = np.where(on, d, 0).max(1); print(f"SLIP {tag} max {s.max() * 100:.1f} cm at frame {int(s.argmax()) + 1}, mean {s.mean() * 100:.2f} cm per frame")


if __name__ == "__main__":
    mode, *rest = sys.argv[sys.argv.index("--") + 1:] or ["strip"]
    kit.reset(); c = kit.collection("cav"); kit.lighting(sun_elev=35, sun_az=250, strength=4., sky=.8); t0 = time.time(); gait = rest[0] if rest else "gallop"
    gm = kit.Mesh(); gm.box(-80, 80, -60, 60, -1, 0); gm.obj("ground", [kit.mat_plain("sand", (.33, .28, .21))], c)
    def ortho(scale, w, h, out, y=-30., z=3.): cam = kit.camera((0, y, z), (0, 0, z), 50); cam.data.type = "ORTHO"; cam.data.ortho_scale = scale; kit.render(out, w, h, 12, .2)
    if mode == "strip":        # ten phases of one stride, side on
        n = GAITS[gait]["n"]; k = 10
        for i in range(k): ch = charge(c, [_one(v=KIT["lead_w"] if gait == "led" else 3, phase=round(i * n / k), coat=3)], gait, origin=((i % 5) * 3.6 - 7.2, 0), travel=False, name=f"s{i}", glow=0); ch.ob.location.z = 0 if i >= 5 else 3.4
        b = kit.Mesh(); b.box(-10, 10, -.8, .8, 3.34, 3.4); b.obj("shelf", [bpy.data.materials["sand"]], c); ortho(18.4, 1900, 740, f"night/strip_{gait}"); print("max leg reach / length", {k_: round(v, 3) for k_, v in STRETCH.items()})
    elif mode == "clip":       # frames of a clip in a row, each turned to the camera's left-right, and the numbers
        n = frames(gait); k = 12; D = CLIPS[gait]
        for i in range(k):
            f = round(i * (n - 1) / (k - 1)); 
            for kind, col in (("horse", ()), ("rider", ())):
                o = bpy.data.objects.new("p", bake(kind, gait, 3 if kind == "rider" else 0, 0)[f].data); c.objects.link(o); o.location = ((i % 6) * 3.6 - 9, 0, 3.7 if i < 6 else 0); o.rotation_euler.z = float(clip_plan(gait)["yaw"][f])
        b = kit.Mesh(); b.box(-12, 12, -.8, .8, 3.64, 3.7); b.obj("shelf", [bpy.data.materials["sand"]], c); ortho(22, 2100, 740, f"night/clip_{gait}"); print("max leg reach / length", {k_: round(v, 3) for k_, v in STRETCH.items() if v > .98})
    elif mode == "measure":    # every clip between its loops, on the evaluated scene
        for g in rest or list(CLIPS):
            D = CLIPS[g]; F = 20 + frames(g) + 30; ch = ride(c, [one("w_torch")], F, acts=((D["enter"], 20), g, D["leave"]), name=f"m{g}", glow=0); tag = ch.ob.modifiers[0].node_group.nodes; co = next(x for x in tag if x.type == "COLLECTION_INFO").inputs["Collection"].default_value.objects[0].name; measure(F, co[:-6]); bpy.data.objects.remove(ch.ob)
        print("max leg reach / length", {k_: round(v, 3) for k_, v in STRETCH.items() if v > 1.0})
    elif mode == "riders":     # every kit, close
        ks = list(KIT) if not rest else rest
        for i, nm in enumerate(ks):
            g = "led" if RIDERS[KIT[nm]].get("foot") else "gallop" if nm.startswith("w_") else "stand" if nm.startswith(("vlad", "saddle", "bare")) else "walk"; ride(c, [one(nm, coat=COAT_OF.get(nm, i % 8 if nm[0] == "w" else SILK[i % 4]), horse=i % 8, phase=(i * 7) % 30)], 2, origin=((i % 7) * 4.4 - 13.2, -(i // 7) * 5.0 + 5), acts=(g,), name=f"r{i}", glow=0)
        for nm, loc, tgt, l in (("side", (0, -40, 9), (0, -2.5, 1.0), 46), ("front", (32, -26, 11), (0, -2.5, .6), 46)): kit.camera(loc, tgt, l); kit.render(f"night/riders_{nm}", 2200, 1200, 12, .2)
    elif mode == "hero":       # the detailed horse as a pass at 3 m sees it: by day beside the ordinary one, and by torchlight
        ride(c, [one("w_plain", coat=0, horse=0, hero=True), one("w_torch", x=-4.2, coat=1, horse=4, hero=True), one("w_plain", x=4.2, coat=3, horse=0)], 4, name="hero", glow=0); kit.camera((.9, -8.6, 1.7), (0.3, 0, 1.25), 30); kit.render("night/hero_day", 1920, 800, 12, .2)
        kit.camera((2.9, -2.2, 1.75), (.95, 0, 1.6), 35); kit.render("night/hero_head", 1280, 720, 12, .2)
        for o in [o for o in bpy.data.objects if o.type == "LIGHT"]: o.data.energy *= .012
        w = next(x for x in bpy.context.scene.world.node_tree.nodes if x.type == "BACKGROUND"); w.inputs[1].default_value = .004; bpy.data.objects["ground"].hide_render = True
        kit.camera((-1.2, -4.6, 1.5), (-2.4, 0, 1.45), 32); kit.render("night/hero_night", 1280, 720, 12, 1.)
    elif mode == "slip":       # the approved gallop, on the evaluated scene
        m = [_one(v=0)]; m[0].update(k=1.045, wamp=.26, wrate=1.4); charge(c, m, gait, heading=30, glow=0); measure(46, "")
    print("time", round(time.time() - t0, 1), "s; tris horse", [tris("horse", "gallop", 0, l) for l in range(4)], "rider", [tris("rider", "gallop", 0, l) for l in range(4)])
