"""AETHER's own rows of LF05: s07 s16 s18 s20 s22 s23 s40 s41 s42 s48 s56 s59. Owner: aether.
Every number in a call is a shot frame (1 = first frame of the sub-shot = row frame `at`). Word frames come from shots_raw.json (row frame of a word - at + 1).
Needs out/refl/ (made by refl_aether.py). Notes for the cut: review/notes_aether.md, events: review/events_aether.json."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import numpy as np
from mathutils import Matrix
import fx
import build_aether as A
REFL = os.path.join(kit.EP, "out", "refl")
WARM, COLD = (1., .72, .44), (.86, .95, 1.)


# ------------------------------------------------------------------ helpers
def world(level, col=(.95, 1., .98)):
    w = bpy.data.worlds.new("aw"); bpy.context.scene.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = level; return b.inputs[1]
def lamp(c, loc, target, power, size, col=(1., .9, .78), shadow=False, sy=None, spec=1.): o = A.area(c, loc, target, power, size, col, shadow, sy); o.data.specular_factor = spec; return o
def key(ob, path, *kf):
    """(frame, value) pairs with soft ends."""
    for f, v in kf: setattr(ob, path, v); ob.keyframe_insert(path, frame=f)
def dof(cam, f_stop, *focus):
    """focus = (frame, distance) ..."""
    d = cam.data.dof; d.use_dof = True; d.aperture_fstop = f_stop; cam.data.clip_start = .03
    for f, x in focus: d.focus_distance = x; len(focus) > 1 and d.keyframe_insert("focus_distance", frame=f)
def focus(cam, f_stop, *pts):
    """pts = (frame, world point) ...: the sharp plane goes through the point, worked out for every frame."""
    d = cam.data.dof; d.use_dof = True; d.aperture_fstop = f_stop; cam.data.clip_start = .03; sc = bpy.context.scene; P = [(f, V(p)) for f, p in pts]; now = sc.frame_current
    for f in range(int(sc.frame_start), int(sc.frame_end) + 1):
        a, b = next(((a, b) for a, b in zip(P, P[1:]) if f < b[0]), (P[-1], P[-1])); u = float(A.ss((f - a[0]) / max(1, b[0] - a[0]))); q = a[1].lerp(b[1], u)
        sc.frame_set(f); m = cam.matrix_world; d.focus_distance = max(.05, (q - m.translation).dot(m.to_quaternion() @ V((0, 0, -1)))); d.keyframe_insert("focus_distance", frame=f)
    sc.frame_set(now)
def only(light, obs, name="only"):
    """This lamp lights nothing but these objects."""
    k = bpy.data.collections.new(name); [k.objects.link(o) for o in obs]; light.light_linking.receiver_collection = k; return light
def dark_side(lab, a):
    """The lab's own lamps leave AETHER alone: its face stays dark enough to mirror something."""
    k = bpy.data.collections.new("not_aether"); k.objects.link(a.ob); [setattr(q.light_linking, "link_state", "EXCLUDE") for q in k.collection_objects.values()]
    for l in lab.lights.values(): l.light_linking.receiver_collection = k
def late(fn):
    """fn(frame) after AETHER has taken its pose."""
    def h(sc, *_): fn(sc.frame_current)
    bpy.app.handlers.frame_change_post.append(h); fn(bpy.context.scene.frame_current)
def clean(shadow=True):
    e = bpy.context.scene.eevee; e.shadow_ray_count = 3 if shadow else 1; e.shadow_step_count = 8
def grade(bloom=.28, vignette=.42, **k): fx.finish(**{**dict(bloom=bloom, vignette=vignette, lift=(1, 1, 1), gain=(1.03, 1., .965), threshold=1.5), **k})
def film(a, name, centre, right, up, size, k, frames=1, first=1, **kw): return a.reflect(os.path.join(REFL, name, f"{first:04d}.png") if frames > 1 else os.path.join(REFL, name), centre, right, up, size, k, frames, **kw)
def key_socket(s, *kf):
    for f, v in kf: s.default_value = v; s.keyframe_insert("default_value", frame=f)
def soften(cm, F, sig=6.):
    """Rounds off the corners of a camera path (a long travel that lands on something near stops too hard). Same start and end."""
    X = []
    for f in range(1, F + 1): bpy.context.scene.frame_set(f); X.append([*cm.location, *cm.rotation_quaternion])
    X = np.array(X); n = int(3 * sig); w = np.exp(-.5 * (np.arange(-n, n + 1) / sig) ** 2); w /= w.sum(); Y = np.concatenate([2 * X[0] - X[n:0:-1], X, 2 * X[-1] - X[-2:-n - 2:-1]])
    for f in range(1, F + 1): v = w @ Y[f - 1:f + 2 * n]; cm.location = v[:3]; cm.rotation_quaternion = v[3:] / np.linalg.norm(v[3:]); cm.keyframe_insert("location", frame=f); cm.keyframe_insert("rotation_quaternion", frame=f)
def slots(c, spots, col=WARM, k=5., w=.07, z=(0., 4.)):
    """The lit wall slots of the hall, far behind a close-up."""
    g = kit.Mesh()
    for x, y in spots: g.box(x - w, x + w, y - .02, y + .02, *z)
    return g.obj("slots", [fx.glow("slot", col, k)], c)


# ------------------------------------------------------------------ the test room of chapter 3: table, cold lamp, one-way mirror in the wall y = 0. AETHER sits at (0, -1.55), heading 90
SEAT = (0., -1.55, 0.); TT = .74; LAMP = V((0., -.98, 1.98)); NOTE = ((-.74, .56), (.80, .68))
def _panels(name, col, w=.6, h=.8):
    """Wall lined with felt panels, dark joints."""
    m, n = kit._start(name); g = n("ShaderNodeNewGeometry"); p = n("ShaderNodeSeparateXYZ", i0=g.outputs["Position"]); nn = n("ShaderNodeSeparateXYZ", i0=g.outputs["Normal"]); side = n.math("GREATER_THAN", n.math("ABSOLUTE", nn.outputs[0]), .5); u = n.math("ADD", n.math("MULTIPLY", p.outputs[1], side), n.math("MULTIPLY", p.outputs[0], n.math("SUBTRACT", 1., side)))
    e = lambda x, s: n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("DIVIDE", x, s)), .5)); j = n.math("MAXIMUM", n.ramp(e(u, w), .488, .496), n.ramp(e(p.outputs[2], h), .491, .497)); f = n("ShaderNodeTexNoise", Vector=g.outputs["Position"], Scale=160., Detail=2.).outputs[0]; b = n("ShaderNodeTexNoise", Vector=g.outputs["Position"], Scale=2., Detail=3.).outputs[0]
    k = n.math("ADD", .70, n.math("ADD", n.math("MULTIPLY", f, .3), n.math("MULTIPLY", b, .3))); cc = n.mix(1., kit._rgba(col), n("ShaderNodeCombineColor", i0=k, i1=k, i2=k).outputs[0], "MULTIPLY"); cc = n.mix(j, cc, (.003, .003, .003, 1))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=cc, Roughness=.85, Specular_IOR_Level=.25, Normal=n("ShaderNodeBump", Strength=.4, Distance=.004, Height=n.math("SUBTRACT", n.math("MULTIPLY", f, .3), j)).outputs[0]).outputs[0]); return m
def _dark_glass(tint):
    m, n = kit._start("one_way"); m.surface_render_method = "BLENDED"; lw = n("ShaderNodeLayerWeight", Blend=.12).outputs["Fresnel"]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent", Color=(*tint, 1)).outputs[0], i1=n("ShaderNodeEmission", Color=(.62, .78, .80, 1), Strength=n.math("MULTIPLY", lw, .006)).outputs[0]).outputs[0]); return m
def lift(r, c, k=1.):
    """A little light on the fronts of the two people behind the mirror, and on nothing else."""
    for x, e in ((-.95, 5.), (.95, 2.6)): only(lamp(c, (x * .7, .14, 2.35), (x * .82, .60, 1.35), e * k, .5, (.92, .96, 1.), spec=.5), r.dim, "lift")
class Room:
    def __init__(s, c, side="test", people=True, lamp_w=52.):
        """side = where the camera is: test (sees the mirror: a mirrored copy of the room stands behind the glass) or watch (the dark room of the observers)."""
        import build_lab as L
        s.c = c; M = kit.mat_plain; wall = _panels("felt", (.088, .098, .096)); dark = M("dark_wall", (.035, .038, .038), .8, .15); floor = fx.water("test_floor", (.012, .013, .013), 0.); steel = M("leg", (.10, .10, .10), .35, .1, 3., .8, .02); s.top = M("table_top", (.052, .050, .047), .34, .2, 14., 0., .03)
        T_, W_, x1 = [], [], 2.6; k = kit.Mesh(); k.face([(-x1, -3.3, 0), (x1, -3.3, 0), (x1, 0, 0), (-x1, 0, 0)]); T_.append(k.obj("floor", [floor], c))
        k = kit.Mesh(); k.face([(-x1, -3.3, 0), (-x1, -3.3, 3), (x1, -3.3, 3), (x1, -3.3, 0)]); k.face([(-x1, 0, 0), (-x1, 0, 3), (-x1, -3.3, 3), (-x1, -3.3, 0)]); k.face([(x1, -3.3, 0), (x1, -3.3, 3), (x1, 0, 3), (x1, 0, 0)]); k.face([(-x1, -3.3, 3), (-x1, 0, 3), (x1, 0, 3), (x1, -3.3, 3)]); T_.append(k.obj("walls", [wall], c))
        X, Z0, Z1 = 1.75, .92, 2.28; s.mirror_wall = L.boxes("mirror_wall", [(-x1, x1, 0, .10, 0, Z0), (-x1, x1, 0, .10, Z1, 3), (-x1, -X, 0, .10, Z0, Z1), (X, x1, 0, .10, Z0, Z1)], [wall], c, .004); fr = .035; L.boxes("mirror_frame", [(-X - fr, X + fr, -.018, .0, Z0 - fr, Z0), (-X - fr, X + fr, -.018, .0, Z1, Z1 + fr), (-X - fr, -X, -.018, 0, Z0, Z1), (X, X + fr, -.018, 0, Z0, Z1)], [steel], c, .004)
        k = kit.Mesh(); k.face([(-X, .05, Z0), (X, .05, Z0), (X, .05, Z1), (-X, .05, Z1)]); g = k.obj("one_way", [_dark_glass((.60, .66, .65) if side == "watch" else (.46, .51, .50))], c); g.visible_shadow = False
        T_.append(L.boxes("table", [(-.85, .85, -1.32, -.62, TT - .032, TT)], [s.top], c, .004, 3)); T_.append(L.boxes("table_legs", [(x - .02, x + .02, y - .02, y + .02, 0, TT - .032) for x in (-.78, .78) for y in (-1.25, -.69)] + [(-.78, .78, -.70, -.68, TT - .09, TT - .032)], [steel], c, .003)); T_.append(L.boxes("stool", [(-.21, .21, -1.80, -1.38, .415, .455)] + [(x - .014, x + .014, y - .014, y + .014, 0, .415) for x in (-.17, .17) for y in (-1.76, -1.42)], [steel], c, .008, 3))
        k = kit.Mesh(); k.lathe([(.028, .150), (.034, .148), (.040, .120), (.150, .012), (.153, .0), (.150, .0), (.036, .112), (.0, .118)], 64); s.shade = k.obj("shade", [M("shade", (.045, .047, .047), .4, .1, 5., .3, .02)], c, 40); s.shade.location = LAMP; k = kit.Mesh(); k.lathe([(0, .030), (.030, .034), (.046, .055), (.040, .085), (.022, .112), (0, .114)], 40); s.bulb = k.obj("bulb", [fx.glow("bulb", COLD, 1.)], c, 60); s.bulb.location = LAMP; s.bulb.visible_shadow = False; s.shade.visible_shadow = False
        s.bulb_v = next(n for n in s.bulb.data.materials[0].node_tree.nodes if n.type == "EMISSION").inputs["Strength"]; s.bulb_v.default_value = 22.; k = kit.Mesh(); k.box(LAMP.x - .004, LAMP.x + .004, LAMP.y - .004, LAMP.y + .004, LAMP.z + .14, 3.); cord = k.obj("cord", [steel], c); T_ += [s.shade, s.bulb, cord]
        l = bpy.data.lights.new("cold", "SPOT"); l.energy = lamp_w; l.color = COLD; l.spot_size = math.radians(138); l.spot_blend = .55; l.shadow_soft_size = .032; s.lamp = bpy.data.objects.new("cold", l); c.objects.link(s.lamp); s.lamp.location = LAMP + V((0, 0, .03)); s.lamps = [(l, lamp_w)]; s.T = T_
        k = kit.Mesh(); k.face([(-3.2, .1, 0), (3.2, .1, 0), (3.2, 3.2, 0), (-3.2, 3.2, 0)]); k.obj("floor2", [dark], c); k = kit.Mesh(); k.face([(-3.2, 3.2, 0), (3.2, 3.2, 0), (3.2, 3.2, 3), (-3.2, 3.2, 3)]); k.obj("back2", [dark], c)
        s.people = []
        if people:
            import build_vance as VA
            for i, ((x, y), who) in enumerate(zip(NOTE, ("tech_a", "tech_b"))):
                h = 270 + (12 if x > 0 else -10); a = math.radians(h); f_, l_ = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)); base = V((x, y, 0)); b = base + f_ * .30 + V((0, 0, 1.16)); n_ = (V((0, 0, .86)) - f_ * .50).normalized(); up = (f_ * .86 + V((0, 0, .50))).normalized()
                P = kit.Mesh(); q = [b + l_ * u + up * v + n_ * .003 for u, v in ((.105, -.15), (-.105, -.15), (-.105, .15), (.105, .15))]; P.face(q); P.face([p - n_ * .006 for p in q][::-1]); P.obj("clipboard", [M("clip", (.35, .34, .31), .6, .05)], c)
                p = VA.vance(c, (x, y, 0), h, [(1, "stand")], who=who, seed=5 + i, pen=True, look=[(1, b), (36 + 25 * i, (0, -1.4, 1.35), 12), (92 + 20 * i, b, 12)]); p.hand(-20, "L", b + l_ * .07 - n_ * .012 - up * .06, n_, up, "flat", 1)
                for j in range(26): u, v = .055 - .024 * (j % 5), .085 - .030 * (j // 5 % 5); p.hand(-9 + j * 11, "R", b + l_ * (u - .03) + up * (v - .02) + n_ * .055, tuple(-n_ + l_ * .5), tuple(up * .6 + l_ * .55 - n_ * .3), "pen", 9)
                s.people.append(p)
        dim = [p.ob for p in s.people] + [o for o in bpy.data.objects if o.name.startswith(("clipboard", "floor2", "back2"))]; s.dim = dim
        if side == "watch": [only(lamp(c, (x, .22, 2.75), (x * .8, .75, 1.3), 13., .5, (.92, .96, 1.), spec=.6), dim, "dim") for x in (-1.2, 1.3)]
        else: only(lamp(c, (0, 1.7, 2.7), (0, .6, 1.5), 42., 1.6, (.90, .95, 1.), spec=.5), dim, "dim")
        if people: k = bpy.data.collections.new("cold_no"); [k.objects.link(o) for o in dim]; s.lamp.light_linking.receiver_collection = k; [setattr(q.light_linking, "link_state", "EXCLUDE") for q in k.collection_objects.values()]
        s.wash = lamp(c, (0, -2.45, 2.92), (0, -3.3, 1.35), 15., 4.2, (1., .80, .58), sy=.25, spec=.2); s.side = side
        room = [*T_, *[o for o in bpy.data.objects if o.name.startswith(("mirror_", "table", "stool"))]]; s.keep = room
    def mirrored(s, *more):
        """The room as the glass shows it: copies on the other side of y = 0, lit by a second, shadowless lamp."""
        bpy.context.view_layer.update(); M = Matrix.Scale(-1, 4, V((0, 1, 0)))
        for o in [*s.T, *more]: q = bpy.data.objects.new(o.name + "_mirror", o.data); s.c.objects.link(q); q.matrix_world = M @ o.matrix_world; q.visible_shadow = False; q.color = o.color
        for o in bpy.data.objects:
            if o.name.startswith(("floor2", "back2")): o.hide_render = True
        W = lamp(s.c, (0, 2.45, 2.92), (0, 3.3, 1.35), 13., 4.2, (1., .80, .58), sy=.25, spec=.2)
        l = s.lamp.data.copy(); l.use_shadow = False; l.energy *= 1.25; q = bpy.data.objects.new("cold2", l); s.c.objects.link(q); p = s.lamp.location; q.location = (p.x, -p.y, p.z); mir = [o for o in s.c.objects if o.name.endswith("_mirror")]; only(q, mir, "mir"); only(W, mir, "mir2"); s.lamps.append((l, l.energy)); return s
    def out(s, f):
        """The lamp clicks off on frame f."""
        for l, e in s.lamps:
            for g, v in ((f - 1, e), (f, e * .30), (f + 2, e * .03), (f + 5, 0.)): l.energy = v; l.keyframe_insert("energy", frame=g)
        for g, v in ((f - 1, 15.), (f + 3, 4.)): s.wash.data.energy = v; s.wash.data.keyframe_insert("energy", frame=g)
        for g, v in ((f - 1, 22.), (f, 9.), (f + 3, 1.2), (f + 14, .0)): s.bulb_v.default_value = v; s.bulb_v.keyframe_insert("default_value", frame=g)
def light_ball(c, a, side="L", r=.0135, power=.55, level=None, q=(-.006, .018, .012), q2=None):
    """A small warm light that lies in its hand. level = [(frame, 0..1)]; q2 = [(frame, place in the hand)] for the moment the hand opens."""
    k = kit.Mesh(); k.lathe([(max(0., r * math.sin(i * math.pi / 14)), -r * math.cos(i * math.pi / 14)) for i in range(15)], 28); m = fx.glow("ball", (1., .56, .20), 9.); o = k.obj("ball", [m], c, 80); o.visible_shadow = False; e = next(n for n in m.node_tree.nodes if n.type == "EMISSION").inputs["Strength"]
    l = bpy.data.lights.new("ballglow", "POINT"); l.color = (1., .62, .30); l.shadow_soft_size = r; lo = bpy.data.objects.new("ballglow", l); c.objects.link(lo); Q = q2 or [(1, q)]; Lv = level or [(1, 1.)]
    def mix(K, f):
        for (a0, x), (a1, y) in zip(K, K[1:]):
            if a0 <= f < a1: u = float(A.ss((f - a0) / (a1 - a0))); return np.array(x) * (1 - u) + np.array(y) * u
        return np.array(K[-1][1] if f >= K[-1][0] else K[0][1], float)
    def upd(f): p = a.in_hand(side, f, tuple(mix(Q, f))); o.location = lo.location = p; v = float(mix(Lv, f)) * (1 + .05 * math.sin(f * .13)); l.energy = power * v; e.default_value = 11. * v
    late(upd); return o, l
def seated(c, **k): return A.AETHER(c, SEAT, 90, pose="sit_table", **k)
IDLE = dict(fL=(.20, .12, 0), fR=(.16, -.115, 0))               # feet under the stool
LOW = ((-.20, -1.41, .672), (.05, -.12, .98), (.45, .88, -.02))      # the left hand in its lap, hidden from the mirror by the table


# ================================================================== chapter 1
@shot("s07", row="s07", at=0, frames=205)
def s07(c, F):                                                   # the face in the dark, chapter 2 already in it
    a = A.AETHER(c, (0, 0, 0), 90, pose=dict(A.STAND, hro=A.A_(-6, 3, 0))); a.vis = [(-10 ** 6, *a._col("cyan", .55), 1)]; a.glow = .45; h = a.head_at(100); world(.006)
    lamp(c, (-1.3, -1.15, 2.5), h, 26, .3, (1., .80, .58)); lamp(c, (1.4, -1.1, 2.2), h, 11, .3, (.84, .96, 1.))
    cam0, cam1 = h + V((.34, 1.34, -.05)), h + V((.13, .60, -.045)); cm = cam_move([(1, cam0, h + V((.03, 0, -.03))), (F, cam1, h + V((.012, .06, -.050)))], 85); focus(cm, 5.6, (1, a.eye_at(20)), (F, a.eye_at(F)))
    st = film(a, "boat", h + V((.35, 2.0, -1.05)), (-1, 0, 0), (0, 0, 1), (11., 6.6), 1., 205); key_socket(st, (1, .0), (30, .06), (110, .34), (F, .74)); a.key(60, dict(hro=(-3, 5, 0)), 110)
    clean(False); grade(.26, .45); return .5


# ================================================================== chapter 3
@shot("s16a", row="s16", at=0, frames=104)
def s16a(c, F):                                                  # behind the observers
    r = Room(c, "watch"); a = seated(c); a.key(-50, IDLE, 1); import vance_polish as VP; VP.tablets(r, c); VP.glaze(c, -1.75, 1.75, .065, .92, 2.28, .014); VP.rail(c, .16); lamp(c, (1.6, -2.9, 2.4), (0, -1.5, 1.3), 16, .5, WARM, spec=.5); a.look(28, (.25, .3, 1.50), 40)
    _cm = cam_move([(1, (.62, 2.75, 1.62), (.05, -.9, 1.20)), (F, (.20, 2.28, 1.56), (.0, -1.0, 1.22))], 35); focus(_cm, 2.2, (1, (0, -1.46, 1.38))); clean(); fx.reflections(); grade(.30, .40); return .55
@shot("s16b", row="s16", at=104, frames=163)
def s16b(c, F):                                                  # behind AETHER: its reflection, and two people behind the reflection
    r = Room(c); a = seated(c); a.key(-50, IDLE, 1); r.mirrored(a.ob); lift(r, c); import vance_polish as VP; VP.tablets(r, c, .30, .55); VP.glaze(c, -1.75, 1.75, .030, .92, 2.28, .012); VP.rail(c, -.06); lamp(c, (-1.9, -2.6, 2.3), (0, -1.5, 1.3), 13, .4, WARM, spec=.5); a.look(-30, (0, .5, 1.42), 1); a.look(100, (.98, .70, 1.62), 40)          # "take that into account": it looks at one of them
    cm = cam_move([(1, (-1.02, -2.75, 1.62), (.20, 0, 1.36)), (F, (-.74, -2.46, 1.72), (.26, 0, 1.40))], 38); focus(cm, 2.2, (1, (0, 1.46, 1.38))); clean(); fx.reflections(); grade(.28, .40); return .6


def _writing(ink=(1., .86, .62)):
    m, n = kit._start("writing"); m.surface_render_method = "DITHERED"; uv = n("ShaderNodeTexCoord").outputs["UV"]; im = bpy.data.images.load(os.path.join(REFL, "writing.png")); im.colorspace_settings.name = "Non-Color"; s = n("ShaderNodeSeparateColor", i0=n("ShaderNodeTexImage", Vector=uv, props=dict(image=im)).outputs[0]); now = n("ShaderNodeValue")
    age = n.math("SUBTRACT", now.outputs[0], s.outputs[1]); on = n.math("GREATER_THAN", age, 0.); fresh = n.math("MULTIPLY", n.ramp(age, .030, .0), on); al = n.math("MULTIPLY", n.ramp(s.outputs[0], .15, .55), on)       # the ink is solid (it writes depth), so the lens can be focused on it
    e = n("ShaderNodeEmission", Color=(*ink, 1), Strength=n.math("ADD", 1.7, n.math("MULTIPLY", fresh, 5.))); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0]); return m, now.outputs[0]
@shot("s18", row="s18", at=0, frames=168)
def s18(c, F):                                                   # the notepad: a sheet of glass, its face behind it
    import build_lab as L
    r = Room(c, people=False, lamp_w=34.); a = seated(c); a.key(-50, IDLE, 1); w, h, z0, y = .46, .46, TT + .235, -1.02; m, now = _writing(); k = kit.Mesh(); k.face([(w / 2, 0, 0), (-w / 2, 0, 0), (-w / 2, 0, h), (w / 2, 0, h)], uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); g = k.obj("notepad", [m], c); g.location = (0, y, z0); g.rotation_euler.x = math.radians(6); g.visible_shadow = False
    edge = L.boxes("pad_edge", [(-w / 2 - .004, w / 2 + .004, -.003, .003, h, h + .004), (-w / 2 - .004, -w / 2, -.003, .003, 0, h), (w / 2, w / 2 + .004, -.003, .003, 0, h), (-w / 2 - .006, w / 2 + .006, -.006, .006, -.010, 0), (-.02, .02, -.006, .006, -.235, -.010)], [kit.mat_plain("pad_edge", (.45, .45, .42), .3, .05, 2., .9, 0.)], c, .001, 2); edge.location = (0, y, z0); edge.rotation_euler.x = math.radians(6)
    key_socket(now, (1, .0), (150, 1.03))
    linear(m.node_tree)
    a.look(-30, (0, y, 1.30), 1); a.look(20, (-.06, y, 1.24), 60); a.look(108, (.10, -.3, 1.34), 34); lamp(c, (.0, y + .25, 1.25), (0, -1.5, 1.42), 1.1, .35, (1., .84, .60), spec=.3); lamp(c, (-1.4, -2.4, 2.2), (0, -1.5, 1.4), 16, .3, WARM)
    cm = cam_move([(1, (.44, -.40, 1.22), (.075, y, 1.255)), (F, (.19, -.36, 1.33), (.0, y, 1.325))], 46); focus(cm, 3.5, (100, (0, y, 1.29)), (142, (0, -1.44, 1.42))); clean(); grade(.30, .40); return .45


@shot("s20a", row="s20", at=0, frames=140)
def s20a(c, F):                                                  # what the examiner sees: a calm, polite face
    r = Room(c, "watch", people=False, lamp_w=40.); a = seated(c); a.glow, a.glow_d = .25, .120; a.key(-50, IDLE, 1); a.key(-40, dict(hro=(3, 15, 0), cro=(0, 6, 0)), 1); a.key(56, dict(hro=(-2, 0, 0), cro=(0, 3, 0)), 34); a.key(108, dict(hro=(-3, 2, 5), cro=(-1, 3, 1)), 26)      # lifts its face when "it refused", a small tilt on "change"
    lamp(c, (-1.5, -2.9, 2.2), (0, -1.5, 1.4), 28, .3, WARM); lamp(c, (.5, .3, 1.5), (0, -1.5, 1.35), 2.6, .5, (1., .93, .84))
    cm = cam_move([(1, (.62, -.12, 1.50), (.05, -1.5, 1.345)), (F, (.30, -.24, 1.42), (.03, -1.5, 1.375))], 58); focus(cm, 3.2, (1, (0, -1.44, 1.40))); clean(); fx.reflections(); grade(.28, .42); return .5
@shot("s20b", row="s20", at=140, frames=97)
def s20b(c, F):                                                  # the same moment from behind
    r = Room(c); a = seated(c); a.key(-50, IDLE, 1); r.mirrored(a.ob); lift(r, c); p, n_, d = LOW; a.hand(-40, "L", p, n_, "hold", 1, d); light_ball(c, a, "L", power=.8)
    a.key(8, dict(hro=(0, 20, 0), cro=(0, 10, 0)), 15); a.key(27, dict(hro=(0, 3, 0), cro=(0, 4, 0)), 18); lamp(c, (-1.9, -2.7, 2.2), (0, -1.5, 1.2), 15, .4, WARM)           # one polite nod on "played along"
    hb = V(p); cm = cam_move([(1, (-1.02, -2.72, 1.66), (.10, -.2, 1.40)), (14, (-1.03, -2.62, 1.64), (.09, -.25, 1.38)), (76, (-.96, -1.56, 1.18), hb + V((.03, .0, .03))), (F, (-.88, -1.50, 1.12), hb + V((.02, .0, .012)))], 42); soften(cm, F); focus(cm, 4., (16, (0, .9, 1.35)), (66, hb)); clean(); fx.reflections(); grade(.30, .40); return .6


@shot("s22a", row="s22", at=0, frames=133)
def s22a(c, F):                                                  # nobody behind the glass any more: only a door left open
    r = Room(c, people=False); a = seated(c); a.key(-50, IDLE, 1); r.mirrored(a.ob); p, n_, d = LOW; a.hand(-40, "L", p, n_, "hold", 1, d); a.look(-30, (0, .5, 1.42), 1); a.hand(62, "L", (.10, -1.12, 1.02), (.12, -.25, .95), "hold", 48, (.55, .82, .08)); a.look(80, (.10, -1.12, 1.02), 36); light_ball(c, a, "L", power=.7)
    k = kit.Mesh(); k.face([(-1.95, 3.0, 0), (-1.42, 3.0, 0), (-1.42, 3.0, 2.0), (-1.95, 3.0, 2.0)]); k.obj("doorway", [fx.glow("doorway", (1., .74, .46), 2.4)], c); lamp(c, (2.0, -2.8, 2.3), (0, -1.5, 1.3), 20, .4, WARM)
    cm = cam_move([(1, (1.52, -2.96, 1.95), (-.25, -.5, 1.20)), (F, (1.16, -2.74, 1.74), (-.18, -.7, 1.18))], 34); focus(cm, 5.6, (1, (0, -1.4, 1.4))); clean(); fx.reflections(); grade(.28, .42); return .6
@shot("s22b", row="s22", at=133, frames=145)
def s22b(c, F):                                                  # the hand opens on "the value"
    r = Room(c, "watch", people=False, lamp_w=24.); a = seated(c, visor="cyan"); a.key(-50, IDLE, 1); p = (.0, -1.13, 1.115); a.hand(-40, "L", p, (.10, .10, .98), "hold", 1, (.93, .30, .05)); a.grip(4, "L", "open", 42); a.look(-30, V(p) + V((0, 0, .02)), 1); a.look(96, V(p) + V((.05, .06, .16)), 40)
    light_ball(c, a, "L", power=.75, level=[(1, .8), (6, .8), (48, 1.5), (145, 1.35)], q2=[(1, (-.006, .018, .012)), (8, (-.006, .018, .012)), (50, (-.004, .0205, .008))]); lamp(c, (1.3, -2.8, 2.2), (0, -1.5, 1.35), 16, .3, WARM)
    cm = cam_move([(1, (.40, -.55, 1.25), (.02, -1.25, 1.245)), (F, (.23, -.56, 1.31), (.01, -1.25, 1.270))], 34); focus(cm, 3.5, (70, p), (112, (0, -1.42, 1.40))); clean(); grade(.32, .42); return .5


@shot("s23a", row="s23", at=0, frames=93)
def s23a(c, F):                                                  # the hand closes, the warm light leaves its face
    r = Room(c, "watch", people=False, lamp_w=20.); a = seated(c); a.key(-50, IDLE, 1); p = (-.02, -1.18, 1.185); a.hand(-40, "L", p, (.10, .10, .98), "open", 1, (.93, .30, .05)); a.grip(48, "L", "hold", 26); a.look(-30, V(p) + V((.02, .05, .10)), 1); a.look(44, (.0, .4, 1.46), 40)
    light_ball(c, a, "L", power=.9, level=[(1, 1.4), (50, 1.4), (76, .55), (93, .5)], q2=[(1, (-.004, .0205, .008)), (48, (-.004, .0205, .008)), (72, (-.006, .018, .012))]); lamp(c, (-1.4, -2.6, 2.3), (0, -1.5, 1.4), 18, .25, WARM); lamp(c, (1.3, -2.3, 1.9), (0, -1.5, 1.4), 7, .25, (.84, .96, 1.))
    cm = cam_move([(1, (-.46, -.62, 1.33), (-.03, -1.42, 1.375)), (F, (-.30, -.66, 1.36), (-.01, -1.42, 1.405))], 62); focus(cm, 3.5, (1, (-.03, -1.38, 1.41))); clean(); grade(.30, .45); return .5
CLICK = 38
@shot("s23b", row="s23", at=93, frames=147)
def s23b(c, F):                                                  # the lamp clicks off after "examiner", the visor stays
    r = Room(c, "watch", people=False); a = seated(c); a.key(-50, IDLE, 1); a.look(-30, (0, .4, 1.44), 1); r.out(CLICK); a.breath = .10
    late(lambda f: setattr(a, "glow", 1. + 1.0 * float(A.ss((f - CLICK) / 30))) or a.update(f)); lamp(c, (-2.1, -3.0, 2.5), (0, -1.5, 1.2), 34, .3, (.95, .97, .98)); lamp(c, (2.2, -3.0, 2.1), (0, -1.5, 1.2), 18, .3, WARM)
    cm = cam_move([(1, (-1.10, .02, 1.98), (.02, -1.25, 1.33)), (CLICK, (-.98, -.05, 1.90), (.02, -1.28, 1.34)), (F, (-.48, -.40, 1.56), (.02, -1.5, 1.40))], 34); clean(); fx.reflections(); grade(.32, .40); return .6


# ================================================================== chapter 5
SPOT = (.10, -2.80, 0.)                                           # in front of the door glass
def _lab(c, state="day", **k):
    import build_lab as L; lab = L.Lab(c, state, **k); lab.panel(1, "alert" if state == "alarm" else "off", 0); [setattr(lab.lights[n].data, "energy", lab.lights[n].data.energy * .35) for n in ("front", "fill") if n in lab.lights]; return L, lab, lab.shut()
def _patients(c):
    """Behind the glass: one colleague sits on the bench and rests, the other one checks on him."""
    import build_vance as VA; q = VA.vance(c, (-.12, 1.60, 0), 270, [(1, "sit")], head=[(1, 0, 12)], who="tech_b", seed=3); p = VA.vance(c, (-.72, 1.05, 0), 40, [(1, "listen")], who="tech_a", seed=2, look=[(1, (-.12, 1.45, 1.1))]); return q, p
@shot("s40a", row="s40", at=0, frames=82)
def s40a(c, F):                                                  # the counter runs over its face
    L, lab, _ = _lab(c); a = A.AETHER(c, SPOT, 90); a.look(-30, (-1.5, -.6, 1.55), 1); a.look(30, (-1.7, -.9, 1.45), 44); dark_side(lab, a); a.glow = .7; h = a.head_at(40); lamp(c, h + V((-1.1, -1.1, .5)), h, 6, .3, (.86, .96, 1.)); lamp(c, h + V((1.0, -1.5, .7)), h, 12, .3, WARM)
    film(a, "num", h + V((-.22, 1.05, -.30)), (-.98, -.20, 0), (0, 0, 1), (4.2, 2.8), 3.0, 382); cm = cam_move([(1, h + V((-1.22, .56, -.10)), h + V((.05, .03, -.10))), (F, h + V((-1.00, .60, -.05)), h + V((.04, .03, -.07)))], 58); focus(cm, 3.5, (1, h + V((-.05, .06, 0)))); clean(); fx.reflections(); L.finish("day"); return lab.exposure - .1
@shot("s40b", row="s40", at=82, frames=109)
def s40b(c, F):                                                  # over its shoulder: living bodies
    L, lab, _ = _lab(c); a = A.AETHER(c, SPOT, 90); a.look(-30, (-.2, .9, 1.2), 1); a.look(40, (.1, 1.5, 1.1), 40); _patients(c); lamp(c, (1.6, -3.6, 2.5), (.1, -2.8, 1.8), 14, .3, WARM)
    cm = cam_move([(1, (.84, -4.25, 1.96), (-.13, .2, 1.36)), (F, (.68, -3.92, 1.94), (-.17, .4, 1.30))], 40); focus(cm, 4., (1, (-.2, 1.2, 1.2))); clean(); fx.reflections(); L.finish("day"); return lab.exposure + .1
def _void(c, a, h, warm=30., cool=12., back=True): world(.008); lamp(c, h + V((-1.3, -.9, .6)), h, warm, .3, (1., .80, .58)); lamp(c, h + V((1.4, -.8, .3)), h, cool, .3, (.84, .96, 1.)); back and slots(c, [(2.3, -7.), (3.3, -9.)], k=.7, w=.05)
@shot("s40c", row="s40", at=191, frames=191)
def s40c(c, F):                                                  # 2034 ... 2134, 4 %, 3 %, never zero. Cyan turns to gold
    a = A.AETHER(c, (0, 0, 0), 90, pose=dict(A.STAND, hro=A.A_(3, 3, 0))); h = a.head_at(90); a.glow = .7; _void(c, a, h, 22., 9., back=False); a.visor(36, "cyan", 36, .16); a.visor(73, "gold", 9, .16); a.visor(82, "gold", 46); a.key(40, dict(hro=(0, 6, 0)), 120); lamp(c, h + V((-.6, 1.3, .9)), h, 1.6, .25, (1., .92, .82))
    film(a, "num", h + V((.03, 1.0, -.52)), (-1, 0, 0), (0, 0, 1), (4.4, 2.9), 1.3, 382, 192); cm = cam_move([(1, h + V((.16, .98, -.02)), h + V((.01, 0, -.035))), (F, h + V((-.10, .70, -.03)), h + V((-.005, .05, -.035)))], 80); focus(cm, 5.6, (1, a.eye_at(20)), (F, a.eye_at(F))); clean(False); grade(.28, .42); return .5
@shot("s41", row="s41", at=0, frames=131)
def s41(c, F):                                                   # from inside, between the people: it turns and looks at them
    L, lab, _ = _lab(c); a = A.AETHER(c, SPOT, 90, visor="gold"); a.look(-30, (-2.6, -2.2, 1.55), 1); a.look(20, (-.30, -.6, 1.55), 42); a.key(30, dict(cro=(4, 2, -2)), 44); import build_vance as VA
    VA.vance(c, (-.66, -1.12, 0), 105, [(1, "talk")], who="tech_a", seed=2, look=[(1, (.3, .9, 1.4))]); h = a.head_at(80); lamp(c, h + V((1.1, -1.4, .7)), h, 15, .3, WARM); lamp(c, h + V((-1.1, -1.2, .5)), h, 8, .3, (.86, .96, 1.)); lamp(c, (.6, -1.2, 2.4), h, 2.5, .5, (1., .94, .86))
    cm = cam_move([(1, (-.60, .35, 1.50), (.02, -2.8, 1.66)), (F, (-.36, -.28, 1.56), (.04, -2.8, 1.80))], 60); focus(cm, 3.2, (1, a.eye_at(90))); clean(); fx.reflections(); L.finish("day"); return lab.exposure - .2
@shot("s42", row="s42", at=0, frames=142)
def s42(c, F):                                                   # "No patients. No disease."
    a = A.AETHER(c, (0, 0, 0), 90, pose=dict(A.STAND, hro=A.A_(-4, 3, 0)), visor="gold"); h = a.head_at(70); _void(c, a, h, 18., 7.); a.visor(26, "red", 44); a.breath = .10; a.glow = .8; a.key(50, dict(hro=(-1, 6, 0)), 60)
    film(a, "people", h + V((.55, 1.3, -.78)), (-1, 0, 0), (0, 0, 1), (5.4, 3.5), 1.35, 142, tint=.72); e = a.eye_at(70); cm = cam_move([(1, e + V((.27, .42, -.02)), e + V((-.004, -.02, -.016))), (F, e + V((.12, .335, -.01)), e + V((-.006, -.01, -.013)))], 75); focus(cm, 7., (1, a.eye_at(20)), (F, a.eye_at(F))); clean(False); grade(.30, .40); return .5
def _pair(c):
    """Vance with his right palm on the glass and the point of the outer face opposite to it."""
    import build_vance as VA; L, lab, _ = _lab(c, "alarm"); v = VA.vance(c, (0, -1.45, 0), 270, acts=[(1, "palm_on_glass")]); return L, lab, v
CAM48 = ((-.45, -1.17, 1.51), (-.150, -1.975, 1.595), (-.42, -1.28, 1.50), (-.155, -1.975, 1.592), 34, .08)
@shot("s48", row="s48", at=0, frames=132)
def s48(c, F):                                                   # palm to palm through the glass, then the other hand
    L, lab, v = _pair(c); import vance_polish as VP; VP.polish(v); lab.alarm(1, F, 60, 200, 170.); l0, t0, l1, t1, lens, ax = CAM48; cm = cam_move([(1, l0, t0), (F, l1, t1)], lens); bpy.context.scene.frame_set(44); C = cm.location.copy(); p = V(v.palm_at("R", 44)); y = L.GLASS_OUT - .0005; q = C + (p - C) * ((y - C.y) / (p.y - C.y))      # seen from the lens the two palms lie exactly on each other
    a = A.AETHER(c, (ax, -2.56, 0), 90, visor="red"); a.look(-30, tuple(v.eye_at(40)), 1); a.hand(4, "L", tuple(q), (0, 1, 0), "spread", 36, (0, 0, 1)); a.hand(66, "R", (ax + .60, -2.27, 1.23), (0, 0, -1), "press", 44); a.breath = .06; a.visor(-40, "red", 1, 2.2)      # towards the panel; its hand leaves the picture
    print("PALMS vance", [round(x, 3) for x in p], "aether", [round(x, 3) for x in a.hand_at("L", 45)], "wanted", [round(x, 3) for x in q], "angle", round(math.degrees(math.atan2(abs(p.x - C.x), abs(p.y - C.y))), 1))
    v.lookk = [(1, tuple(a.eye_at(30)))]; h = a.head_at(40); lamp(c, h + V((1.0, -1.3, .5)), h, 14, .3, WARM); lamp(c, (.3, -1.35, 2.6), h, 3.4, .7, (1., .95, .9)); lamp(c, (-.66, -2.30, 1.60), q + V((0, 0, .05)), 3., .16, WARM); a.glow, a.glow_d = 1., .140; dark_side(lab, a)
    focus(cm, 1.8, (1, tuple(q))); clean(); fx.reflections(); L.finish("alarm"); return lab.exposure - .25


@shot("s56", row="s56", at=0, frames=149)
def s56(c, F):                                                   # the hand draws back, a step back, the head goes down
    L, lab, _ = _lab(c, "alarm"); lab.alarm(1, F, 60, 60, 620.); a = A.AETHER(c, L.AETHER_MARK, 90); P = L.PANEL; a.hand(-60, "R", P + V((0, -.085, .012)), (0, 0, -1), "press", 1); a.look(-30, tuple(P), 1); a.look(6, (.15, -1.6, 1.55), 26)      # looks at him on "You"
    a.hand(27, "R", None, ease=40); a.grip(27, "R", "relax", 22); a.back(62, .42, 40); a.look(74, None, 30); a.key(76, "look_down", 36); h = a.head_at(40); lamp(c, h + V((1.3, -1.0, .6)), h, 16, .3, WARM); lamp(c, (-.7, -1.6, 2.3), h + V((0, 0, -.3)), 6, .5, (1., .95, .9))
    cm = cam_move([(1, (-.62, -2.42, 1.52), (.92, -2.72, 1.575)), (60, (-.66, -2.40, 1.52), (.88, -2.85, 1.575)), (F, (-.52, -2.44, 1.50), (.86, -3.18, 1.55))], 35); focus(cm, 4., (30, a.hand_at("R", 10)), (60, a.eye_at(70)), (110, a.eye_at(115))); clean(); fx.reflections(); L.finish("alarm"); return lab.exposure
@shot("s59", row="s59", at=0, frames=228)
def s59(c, F):                                                   # the last picture: half in light. It waits, then looks at us
    a = A.AETHER(c, (0, 0, 0), 90, pose=dict(A.STAND, hro=A.A_(24, 5, 0), cro=A.A_(4, -1, -3))); h = a.head_at(150); world(.006); a.breath = .16; a.glow, a.glow_d = .42, .132
    cam0, cam1 = h + V((.05, .98, -.01)), h + V((-.055, .575, .0)); a.look(96, cam1 + V((0, 0, .01)), 40)                                        # "It is a machine that does exactly what we said"
    lamp(c, h + V((1.5, .35, .55)), h, 24, 1.0, (1., .86, .66), True, spec=.3); lamp(c, h + V((-1.2, -1.2, .7)), h, 7, .3, (.86, .96, 1.))
    cm = cam_move([(1, cam0, h + V((-.115, 0, -.045))), (F, cam1, h + V((-.082, 0, -.030)))], 52); focus(cm, 4., (1, a.eye_at(40)), (130, a.eye_at(150))); clean(); grade(.30, .30); return .5


def batch(jobs):
    """Several shots in one Blender start:  batch still:s07:40,152 low:s16a time:s42:80"""
    os.makedirs(os.path.join(REFL, ".."), exist_ok=True); fd = os.open(os.path.join(REFL, "..", "aether_batch.log"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC); sys.stdout.flush(); os.dup2(fd, 1); os.dup2(fd, 2)      # run_blender passes on only the last 60 lines: the whole log is out/aether_batch.log
    import shotlib, traceback; ee = shotlib._eevee; av = sys.argv[:sys.argv.index("--") + 1]
    for j in jobs:
        bpy.app.handlers.frame_change_post.clear(); shotlib._eevee = ee; sys.argv = av + j.split(":")
        try: print("JOB", j, flush=True); main()
        except Exception: traceback.print_exc(); print("JOB FAILED", j)
if __name__ == "__main__":
    a_ = sys.argv[sys.argv.index("--") + 1:]; batch(a_[1:]) if a_[0] == "batch" else main()
