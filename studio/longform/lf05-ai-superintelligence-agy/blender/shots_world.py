"""LF05 rows s08 s09 s10 s11 s14 s38 s43 s44 s51 s52. Owner: `world`. Sets: build_world.py. Harness: shotlib.py (list | still | time | low | anim).
Frame 1 of a shot = film frame START[row] + at. Beats stand on spoken words: w("word") gives the shot frame of a word.
Every shot writes its physical events (film frames) to review/world/ev/<id>.json; review/events_world.json is collected from them."""
import json, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
from shotlib import SHOTS
import numpy as np
import fx, build_world as W
ROWS = {r["id"]: r for r in json.load(open(os.path.join(kit.EP, "shots_raw.json"), encoding="utf-8"))}


class Beat:
    """Words of the row in shot frames."""
    def __init__(s, sid): q = SHOTS[sid]; s.id, s.row = sid, q["row"]; s.first = ROWS[s.row]["start_frame"] + q["at"]; s.words = [x for p in ROWS[s.row]["paras"] for x in p["words"]]
    def __call__(s, word, nth=1):
        k = [t for t in s.words if t[0].strip(".,!?").lower() == word.lower()][nth - 1]; return round(k[1] * 30) - s.first + 1
    def ev(s, name, f):
        s.evs = getattr(s, "evs", []) + [dict(row=s.row, event=name, frame=int(round(s.first + f - 1)))]; d = os.path.join(kit.EP, "review", "world", "ev"); os.makedirs(d, exist_ok=True); print("EVENT", s.evs[-1]); json.dump(s.evs, open(os.path.join(d, s.id + ".json"), "w"))


def cam_fn(F, fn, lens=35):
    """Camera from fn(f) -> (location, target[, lens]), keyed on every frame."""
    r = [fn(f) for f in range(1, F + 1)]; c = kit.camera(r[0][0], r[0][1], lens); c.rotation_mode = "QUATERNION"; prev = None
    for f, (loc, tgt, *mm) in enumerate(r, 1):
        q = (V(tgt) - V(loc)).to_track_quat("-Z", "Y"); prev and q.make_compatible(prev); prev = q; c.location, c.rotation_quaternion = loc, q; c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_quaternion", frame=f)
        if mm: c.data.lens = mm[0]; c.data.keyframe_insert("lens", frame=f)
    return c
def mixv(a, b, u): return V(a).lerp(V(b), u)
def frame_of(boat, f):
    """(position on the water, forward, left) of a boat on its course, without the bobbing."""
    d = float(boat.dist(f / 30)); p, t = boat.path.xy(d), boat.path.tan(d); return V((p[0], p[1], 0)), V((t[0], t[1], 0)), V((-t[1], t[0], 0))
def rel(boat, f, v): p, a, b = frame_of(boat, f); return p + a * v[0] + b * v[1] + V((0, 0, v[2]))
def at_frame(boat_path, m, f, speed): return m - speed * (f - 1) / 30.          # start value so that the boat stands at metre m on frame f (f0 = 1)
def end(h, mirror=.3):
    if mirror: fx.reflections(mirror)
    fx.finish(**h.grade); return h.exp


# ------------------------------------------------------------------ s08 the race
@shot("s08a", row="s08", at=0, frames=148)
def s08a(c, F):
    b = Beat("s08a"); h = W.harbor(c); go = b("play"); b.ev("engines idle at the start line", 1); b.ev("start: four boats race off", go)
    Bs = [W.Boat(c, q).run(W.race_path(ln), go, v, st, tau=1.3, spray=.8) for q, ln, st, v in (("yellow", 0., 3.0, 13.4), ("red", 4.4, 5.2, 13.8), ("teal", -4.4, .8, 13.6), ("white", 8.8, 7.2, 12.8))]; lead = Bs[0]
    for x, y in ((-46, 5), (-34, -2), (-22, 4)): W.Target(c, (x, y))
    b.ev("boats pass the camera", go + 46)
    def cam(f):
        u = ease((f - 1) / (F - 1)); g = .55 * u + .45 * W.sstep(1, F, f); x = lead.at(f).x; return mixv((-67.6, -10.6, 1.30), (-57.4, -11.6, 1.75), g), mixv((-76.2, -4.6, .80), (x + 1.7, -2.2, .55), g), W.lerp(44, 38, g)
    cam_fn(F, cam); return end(h)


@shot("s08b", row="s08", at=148, frames=80)
def s08b(c, F):
    b = Beat("s08b"); h = W.harbor(c); B = [W.Boat(c, q).run(W.race_path(ln), 1, v, st, spray=.8) for q, ln, st, v in (("yellow", 0., 139., 13.6), ("red", 4., 141., 14.4), ("teal", -4.5, 136., 13.2), ("white", 8., 132., 13.4))]
    b.ev("boats race to the finish gate", 1); y = B[0]
    def cam(f): u = ease((f - 1) / (F - 1)); p = frame_of(y, f)[0]; return V((p.x - W.lerp(12.5, 17.5, u), W.lerp(-6.5, -2.5, u), W.lerp(2.2, 3.7, u))), V((130, W.lerp(4, 1, u), W.lerp(3.4, 2.2, u))), W.lerp(32, 37, u)
    cam_fn(F, cam); return end(h)


# ------------------------------------------------------------------ s09 points
@shot("s09a", row="s09", at=0, frames=185)
def s09a(c, F):
    b = Beat("s09a"); h = W.harbor(c); v = 12.; path = W.Path([(-78, 2), (-60, 2), (-48, 1), (-36, -1.5), (-24, 2.0), (-13, -2.0), (-2, 2.2), (10, 0), (40, 0), (90, 0)]); r = W.Boat(c, "red").run(path, 1, v, 16.)
    for i, f in enumerate((b("points"), b("points", 2) + 2, b("targets"), b("way"))):
        p = path.xy(float(r.dist(f / 30)) + 2.0); W.Target(c, (float(p[0]), float(p[1])), back=70).hits([f]); b.ev(f"green target {i + 1} bursts", f)
    for x, y in ((14, 3), (24, -3), (34, 2)): W.Target(c, (x, y))
    for q, ln, st, vv in (("yellow", -6., 34., 14.), ("teal", 7.5, 30., 13.6)): W.Boat(c, q).run(W.race_path(ln), 1, vv, st, spray=.6)
    def cam(f):
        u = ease((f - 1) / (F - 1)); a = V((-6.4, -2.9, 1.15)).lerp(V((-5.2, 3.1, 1.75)), u); p = rel(r, f, (0, 0, 0)); q = rel(r, f - 14, (0, 0, 0)); d = V((1, .0, 0)); return V((p.x + a.x, (p.y + q.y) / 2 * .55 + a.y, a.z)), V((p.x + 7.5, p.y * .45, W.lerp(1.0, .75, u))), 27
    cam_fn(F, cam); return end(h)


# ------------------------------------------------------------------ s10 the lagoon
@shot("s10a", row="s10", at=0, frames=182)
def s10a(c, F):
    b = Beat("s10a"); h = W.harbor(c); path = W.lagoon_path(4.); v = 12.; hit = b("stopped"); L = path.L; r = W.Boat(c, "red"); first = L + ((math.radians(10) - path.a0) % (2 * W.PI)) * W.CIRC - 1.9; r.run(path, 1, v, at_frame(path, first, hit, v))
    T = W.circle_targets(c)
    for t, f in zip(T, (b("three"), b("three") + 9, b("three") + 18)): t.rise = f; b.ev("target pops up", f)
    H = W.boat_hits(r, T, F + 40); [b.ev("green target bursts", f) for q in H.values() for f in q if 0 < f <= F]
    for q, ln, st, vv in (("yellow", 0., 74., 13.), ("teal", -4., 70., 13.4), ("white", -8., 66., 12.6), ("orange", 1.5, 60., 13.)): W.Boat(c, q).run(W.race_path(ln), 1, vv, st, spray=.6)
    b.ev("red boat leaves the race", 14)
    def cam(f): u = ease((f - 1) / (F - 1)); g = .75 * W.sstep(1, 92, f) + .25 * u; return mixv((-21, -15, 20), (-13.5, 23.5, 25), g), mixv((-3.5, 4, 0), (3.2, 46.0, 0), g), W.lerp(30, 29, u)
    cam_fn(F, cam); return end(h)


# ------------------------------------------------------------------ s11 round and round
@shot("s11a", row="s11", at=0, frames=130)
def s11a(c, F):
    b = Beat("s11a"); h = W.harbor(c); path = W.lagoon_path(4.); v = 11.; fire, hit = b("caught") + 3, b("crashed") + 2; r = W.Boat(c, "red", burnt=False); an = math.radians(-50); Q = path.L + path.C + ((an - path.a0) % (2 * W.PI)) * W.CIRC
    r.run(path, 1, v, at_frame(path, Q, hit, v)); r.burn(fire); L = W.LAGOON; pts = []
    for i in range(27):                                 # the other boat comes round the other way and drifts inwards until the hulls meet
        a = an + math.radians(190 - i * 10); rad = 11.4 - (11.4 - 9.36) * W.sstep(8, 19, i) + (0 if i <= 19 else (i - 19) * .9); pts.append((L.x + rad * math.cos(a), L.y + rad * math.sin(a)))
    p2 = W.Path(pts); y = W.Boat(c, "teal"); X = V((L.x + 9.36 * math.cos(an), L.y + 9.36 * math.sin(an))); m = min(np.arange(0, p2.L, .05), key=lambda d: np.hypot(*(p2.xy(d) - np.array(X)))); y.run(p2, 1, 8., at_frame(p2, m, hit, 8.))
    o = V((math.cos(an), math.sin(an))); y.knock(hit, push=(o.x * 1.5 - .2, o.y * 1.5), spin=-1.9, roll=.42, slow=.38); r.knock(hit, push=(-o.x * 1.15, -o.y * 1.15), spin=.42, roll=-.30, back=44)
    T = W.circle_targets(c); H = W.boat_hits(r, T, F + 40); [b.ev("green target bursts", f) for q in H.values() for f in q if 0 < f <= F]; b.ev("engine catches fire", fire); b.ev("two boats crash side against side", hit)
    W.crash(c, (L.x + 8.45 * o.x, L.y + 8.45 * o.y, .45), hit)
    def cam(f): u = ease((f - 1) / (F - 1)); g = W.sstep(hit - 50, hit + 6, f); return mixv((11.8, 33.2, 3.1), (6.6, 29.6, 4.3), u), mixv((0, 48, .9), (4.6, 42.8, .7), g), W.lerp(27, 31, u)
    cam_fn(F, cam); W.shake(hit, .10); return end(h)


@shot("s11b", row="s11", at=130, frames=78)
def s11b(c, F):
    b = Beat("s11b"); h = W.harbor(c); path = W.Path([(84, 1), (60, 1), (30, -1), (0, 1), (-30, 0), (-60, 0)]); r = W.Boat(c, "red", burnt=True).run(path, 1, 11.5, 20.); r.burn()
    for i, (q, ln, vv, f) in enumerate((("yellow", -3.6, 13., 22), ("white", 4.4, 13.5, 37), ("orange", -5.0, 12.5, 58))):          # racers come the right way and pass at frame f
        P = W.race_path(0.); P = W.Path([(-78, ln), (-20, ln), (20, ln), (60, ln), (130, ln)]); o = W.Boat(c, q); x = frame_of(r, f)[0].x; o.run(P, 1, vv, (x + 78) - vv * (f - 1) / 30, spray=.9); b.ev("a racing boat shoots past the wrong way driver", f)
    b.ev("burning boat drives against the race", 1)
    def cam(f): u = ease((f - 1) / (F - 1)); return rel(r, f, V((9.2, 2.5, 1.35)).lerp(V((7.0, 1.3, 1.6)), u)), rel(r, f, (-2.0, -.35, 1.25)), W.lerp(33, 36, u)
    cam_fn(F, cam); return end(h)


@shot("s11c", row="s11", at=208, frames=120)
def s11c(c, F):
    b = Beat("s11c"); h = W.harbor(c); path = W.lagoon_path(4.); r = W.Boat(c, "red", burnt=True).run(path, 1, 11., path.L + 8.); r.burn(); T = W.circle_targets(c); H = W.boat_hits(r, T, F + 40); [b.ev("green target bursts", f) for q in H.values() for f in q if 0 < f <= F]; k = b("human")
    def cam(f):                                            # the burning boat stays the subject; the empty finish gate stands small behind it
        u = ease((f - 1) / (F - 1)); p = sum((frame_of(r, f + d)[0] for d in (-8, -4, 0, 4, 8)), V((0, 0, 0))) / 5; return mixv((-17.2, 54.6, 4.4), (-13.6, 57.6, 5.4), u), V((-.5, 47.6, 0)).lerp(p, .55) + V((0, 0, 1.75)), W.lerp(29, 34, u)
    cam_fn(F, cam); return end(h)


# ------------------------------------------------------------------ s14 virtual creatures
@shot("s14a", row="s14", at=0, frames=111)
def s14a(c, F):
    b = Beat("s14a"); h = W.test_floor(c); W.Crawler(c, "table", (-2.6, -2.9), .05).walk(.62); W.Crawler(c, "bug", (-.2, -4.1), .25, 1.05).walk(.50); W.Crawler(c, "dragger", (-3.6, -.9), -.05).walk(.52); b.ev("block creatures walk, small taps", 1)
    cam_fn(F, lambda f: (lambda u: (mixv((1.7, -7.3, .62), (2.6, -6.3, 1.05), u), mixv((-1.6, -2.7, .66), (.2, -2.7, .55), u), 38))(ease((f - 1) / (F - 1)))); return end(h, 0)


@shot("s14b", row="s14", at=111, frames=121)
def s14b(c, F):
    b = Beat("s14b"); h = W.test_floor(c); f = b("fast"); v = 1.15; d = W.Crawler(c, "dragger", (3.2 - .95 - v * (f - 1) / 30, -.6), 0.).walk(v); W.Crawler(c, "table", (-.6, -1.55), .0).walk(.62); W.Crawler(c, "bug", (-1.2, .75), .0, 1.1).walk(.55); W.Crawler(c, "bug", (-2.4, 1.9), .0, 1.).walk(.70); b.ev("first creature crosses the red line", f); b.ev("block creatures walk, small taps", 1)
    cam_fn(F, lambda f: (lambda u: (mixv((6.9, -5.6, 2.9), (9.9, -3.3, 2.4), u), mixv((1.2, -.4, .1), (3.1, -.1, .35), u), 34))(ease((f - 1) / (F - 1)))); return end(h, 0)


@shot("s14c", row="s14", at=232, frames=195)
def s14c(c, F):
    b = Beat("s14c"); h = W.test_floor(c); g0, g1, hit = b("grew") - 2, b("stiff") + 10, b("fast", 2); t = W.Tower(c, (-1.2, -.3)); t.grow(g0, g1)
    lean = min(np.linspace(.03, .5, 48), key=lambda q: abs(t.time(q) + 24 - (hit - g1))); t.fall(hit - 24 - round(t.time(lean)), lean); b.ev("tower grows block by block", g0); b.ev("tower stands, begins to lean", t.f); b.ev("tower hits the floor", t.impact); b.ev("tower bounces, second soft hit", t.impact + 9)
    W.Crawler(c, "table", (-4.3, -3.0), .15).walk(.55); W.Crawler(c, "bug", (.9, -4.7), 3.02, 1.1).walk(.45); W.Crawler(c, "dragger", (-4.4, 1.9), -.2).walk(.5); im = t.impact
    def cam(f):
        u = ease((f - 1) / (F - 1)); up = W.sstep(g0 - 6, g1 + 12, f); dn = W.sstep(im - 46, im + 2, f); z = W.lerp(W.lerp(.75, 2.75, up), 1.05, dn); x = W.lerp(W.lerp(-1.0, .3, up), 2.6, dn)
        return V((W.lerp(1.2, 4.6, u), W.lerp(-9.0, -12.2, up) + 2.1 * dn + .6 * u, W.lerp(1.15, 1.75, u) + 1.7 * dn)), V((x, -.2, z)), 28
    cam_fn(F, cam); W.shake(im, .07); return end(h, 0)


# ------------------------------------------------------------------ s38 the miracle
@shot("s38a", row="s38", at=0, frames=126)
def s38a(c, F):
    b = Beat("s38a"); h = W.molecules(c, clear=True); b.ev("glass molecules turn, soft shimmer", 1)
    import build_aether as A                            # MARKER s38: AETHER's hands, three times life size, so they carry the big molecule
    K = 3.2; k = lambda p: tuple(x / K for x in p); R = A.hand_only(c, "R", k((1.22, -.40, .92)), (-.34, .10, .93), (-.90, .22, -.35), "open"); L = A.hand_only(c, "L", k((-1.20, -.40, 2.42)), (.30, .10, -.95), (.93, .22, .29), "relax")
    for o in (R, L): o.ob.scale = (K,) * 3
    R.key(8, k((1.10, -.36, .92)), (-.24, .05, .96), (-.94, .22, -.26), "open", 60); L.key(8, k((-1.10, -.36, 2.38)), (.34, .05, -.94), (.91, .22, .33), "open", 60); q = b("drugs"); R.key(q, k((1.24, -.38, .98)), (-.36, .1, .92), (-.88, .22, -.37), "cup", 50); L.key(q, k((-1.24, -.38, 2.30)), (.26, .1, -.96), (.94, .22, .23), "relax", 50)
    W.area(c, (-1.6, -2.8, 2.2), (0, -.3, 1.6), 26, (.9, .9), (1., .88, .72), shadow=False)
    cam_fn(F, lambda f: (lambda u: (mixv((-.75, -4.9, 1.42), (.55, -4.35, 1.62), u), mixv((0, 0, 1.68), (.05, 0, 1.66), u), 43))(ease((f - 1) / (F - 1)))); W.dof((0, 0, 1.65), 3.2); return end(h, .2)


@shot("s38b", row="s38", at=126, frames=128)
def s38b(c, F):
    h = W.ward(c); cam_fn(F, lambda f: (lambda u: (mixv((-.62, .4, 1.62), (.30, 5.6, 1.42), u), mixv((.55, 13, 1.12), (-.10, 19, 1.20), u), W.lerp(25, 29, u)))(ease((f - 1) / (F - 1)))); return end(h, .25)


# ------------------------------------------------------------------ s43 paperclips
@shot("s43a", row="s43", at=0, frames=163)
def s43a(c, F):
    h = W.clip_macro(c); cam = cam_fn(F, lambda f: (lambda u: (mixv((-1.55, -1.75, .72), (-.55, -2.35, 1.72), u), mixv((-.10, -.04, .02), (.05, -.01, .04), u), W.lerp(52, 58, u)))(ease((f - 1) / (F - 1)))); W.dof((-.12, -.14, .06), 1.4)
    def foc(f): cam.data.dof.focus_distance = (V((-.10, -.10, .07)) - cam.matrix_world.translation).length
    W.on_frame(foc); return end(h, .25)


@shot("s43b", row="s43", at=163, frames=222)
def s43b(c, F):
    b = Beat("s43b"); h = W.horizon(c); e0 = b("end")
    def cam(f):
        u = ease((f - 1) / (F - 1)); g = W.sstep(e0 - 74, F + 30, f); z = 1.05 * math.exp(2.25 * (.42 * u + .58 * g)); return V((-.55 - .33 * (z - 1), -1.25 - 1.15 * (z - 1), z)), mixv((.02, .10, .05), (5., 60., 15.5), g ** 1.6), W.lerp(40, 25, W.sstep(1, e0 + 40, f))
    cam_fn(F, cam); return end(h, 0)


# ------------------------------------------------------------------ s44 the house
@shot("s44a", row="s44", at=0, frames=137)
def s44a(c, F):
    b = Beat("s44a"); h = W.house(c); t = b("simply"); out = b("way"); T = h.tide([(-40, 3.4), (1, 1.3), (out - 3, -4.0), (F + 20, -5.2)]); h.window(out); G = [f for f in T if 0 < f <= F]; b.ev("steel clips slide in from both sides (metal rattle, grows)", 1); [b.ev("fence boards crack and fall", g) for g in G]; b.ev("clips reach the house wall", out - 3); b.ev("window light goes out", out)
    cam_fn(F, lambda f: (lambda u: (mixv((-8.8, -15.0, 2.9), (-5.2, -12.8, 2.5), u), mixv((-.4, 0., 2.0), (-1.1, 0., 1.75), u), W.lerp(29, 33, u)))(ease((f - 1) / (F - 1)))); return end(h, 0)


# ------------------------------------------------------------------ s51 the padded room
@shot("s51a", row="s51", at=0, frames=126)
def s51a(c, F):
    h = W.pods(c); h.bike.hide_render = True; cam_fn(F, lambda f: (lambda u: (mixv((.95, .3, 1.02), (.35, 1.9, 1.62), u), mixv((-2.3, 3.1, .62), (-3.4, 6.4, .55), u), W.lerp(44, 36, u)))(ease((f - 1) / (F - 1)))); W.dof((-2.2, 3.4, .7), 4.); return end(h, .25)


@shot("s51b", row="s51", at=126, frames=110)
def s51b(c, F):
    h = W.pods(c, el=70); cam_fn(F, lambda f: (lambda u: (mixv((-1.15, 3.1, .42), (.95, 3.0, .74), u), mixv((.05, 5.55, .20), (.0, 5.55, .20), u), W.lerp(40, 36, u)))(ease((f - 1) / (F - 1)))); W.dof((.05, 5.2, .15), 3.5); return end(h, .25)


@shot("s51c", row="s51", at=236, frames=105)
def s51c(c, F):
    h = W.pods(c, el=70); cam_fn(F, lambda f: (lambda u: (mixv((.0, 1.9, 1.55), (.0, -4.6, 4.35), u), mixv((.0, 9.0, .75), (.0, 14., .2), u), W.lerp(34, 24, u)))(ease((f - 1) / (F - 1)))); return end(h, .25)


# ------------------------------------------------------------------ s52 King Midas
DH, DN, SH = (.80, .30, -.52), (0, 0, -1), lambda p: (p[0] - .95, p[1] - .42, 1.42)          # hand comes from the king's seat at the left end; the sleeve runs back to him, out of the picture
def _feast(c): h = W.midas(c); h.P = dict(grapes=tuple(W.surface("grapes", (-.41, -.03))), bread=tuple(W.surface("bread", (-.04, .06))), cup=tuple(W.surface("cup", (.10, -.12, W.TABLE + .20), (.295, .03, 0)))); return h
def key(f, p, bend, d=DH, back=0.): return (f, p, d, DN, bend, tuple(np.array(SH(p)) + (0, back, 0)))
@shot("s52a", row="s52", at=0, frames=192)
def s52a(c, F):
    b = Beat("s52a"); h = _feast(c); t = b("touched"); G = h.P["grapes"]; h.gild["grapes"].touch_at(G).spread(t + 1, t + 50); b.ev("fingertip touches the grapes: gold spreads", t)
    W.TouchHand(c, [key(t - 90, (-1.15, -.30, 1.20), .5), key(t - 30, (-.56, -.10, 1.08), .35), key(t, G, .12), key(t + 26, G, .2), key(t + 60, (-.84, -.17, 1.03), .4)], (-1, 0, 1))
    cam_fn(F, lambda f: (lambda u: (mixv((.62, -1.10, 1.50), (-.22, -.98, 1.42), u), mixv((.14, .06, .86), (-.33, .02, .90), u), W.lerp(36, 44, u)))(ease((f - 1) / (F - 1)))); W.dof((-.35, -.02, .90), 5.6); return end(h, .35)


@shot("s52b", row="s52", at=192, frames=84)
def s52b(c, F):
    b = Beat("s52b"); h = _feast(c); f0, f1 = b("food"), b("wine"); h.gild["grapes"].spread(-60, -30); B, C_ = h.P["bread"], h.P["cup"]; h.gild["bread"].touch_at(B).spread(f0 + 1, f0 + 34); h.gild["cup"].touch_at(C_).spread(f1 + 1, f1 + 26); b.ev("fingertip touches the bread: gold spreads", f0); b.ev("fingertip touches the cup: wine turns to gold", f1)
    D2 = (.90, .30, -.30); W.TouchHand(c, [key(-14, (-.44, -.02, 1.06), .4, DH, .30), key(f0, B, .12, DH, .30), key(f0 + 5, B, .16, DH, .32), key(f0 + 14, (.12, -.06, 1.06), .3, mix3(DH, D2), .45), key(f1, C_, .08, D2, .58), key(f1 + 9, C_, .12, D2, .58), key(f1 + 44, (-.10, -.04, 1.16), .35, D2, .60)], (-1, 0, 1))
    cam_fn(F, lambda f: (lambda u: (mixv((.22, -1.02, 1.50), (.44, -.86, 1.50), u), mixv((.04, .04, .88), (.33, -.03, .92), u), W.lerp(40, 46, u)))(ease((f - 1) / (F - 1)))); W.dof((.15, 0, .93), 5.6); return end(h, .35)
def mix3(a, b): return tuple((x + y) / 2 for x, y in zip(a, b))


@shot("s52c", row="s52", at=276, frames=84)
def s52c(c, F):
    b = Beat("s52c"); h = _feast(c); d = b("daughter"); [h.gild[k].spread(-60, -30) for k in ("grapes", "bread", "cup")]; h.gild["doll"].spread(d - 34, d + 8); b.ev("the doll is gold", d)
    cam_fn(F, lambda f: (lambda u: (mixv((.60, -.92, 1.26), (.70, -.34, 1.12), u), mixv((.64, .60, .85), (.72, .69, .87), u), W.lerp(46, 52, u)))(ease((f - 1) / (F - 1)))); W.dof((.70, .62, .87), 3.2); return end(h, .35)


def batch():
    """run_blender.py blender/shots_world.py batch still|time|low <id>[:frames] ...     several shots in one Blender start"""
    import shotlib, traceback; ee = shotlib._eevee; k = sys.argv.index("--"); mode, *jobs = sys.argv[k + 2:]
    if mode == "time":                                     # render twice: the second time is the real one (no shader compile)
        import kit; r0 = kit.render; kit.render = lambda *q: (r0(*q), r0(*q))[1]
    for j in jobs:
        i, _, fr = j.partition(":"); shotlib._eevee = ee; sys.argv = sys.argv[:k + 1] + [mode, i] + ([fr] if fr else [])
        try: main()
        except Exception: traceback.print_exc(); print("FAILED", i)


if __name__ == "__main__": batch() if "batch" in sys.argv else main()
