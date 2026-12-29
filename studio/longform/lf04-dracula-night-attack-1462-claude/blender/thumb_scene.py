"""LF04 thumbnail pictures: Dracula and the sultan. Separate from the film: nothing here is used by a shot.
run_blender.py blender/thumb_scene.py behind|shadow [w h samples]  -> review/thumb/<name>.png"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import numpy as np
import shotlib, build_cast as C
A = lambda *p: np.array(p, float)
C.FACES["mehmed"] = {**C.FACES["mahmud"], **dict(hump=.1085, humpz=-.004, tip=.1160, tipz=-.0400, nose=.0100, wing=.0108, up=38., lo=-26., old=.05, hollow=.006, eye=.0150, iris=(.075, .040, .018), hair=(.050, .024, .013), skin=(.37, .205, .130))}
C.HEROES[("mehmed", None)] = C.P_("mehmed", ((.016, .060, .150), (.50, .33, .07)), ("turban_big", "fullbeard", "moustache", "robe_edge"), bulk=1.05, skirt=.86, sash=2, sashcol=(1, 1, 1), boot=(.12, .02, .014))

BLADE = A(.20, .95, .20)
def strike(P, c):
    P["cro"] = P["cro"] + A(0, 12, 0); P["hro"] = P["hro"] + A(-6, 2, 0); D = A(.95, .10, -.25); B = BLADE / np.linalg.norm(BLADE); D = D - B * (D @ B); D /= np.linalg.norm(D)
    P.update(hR=A(.26, -.38, 1.815), eR=A(-.2, -1, -.1), mR=1., dR=D, nR=np.cross(B, D), gR=C.GRIPS["fist"].copy(), hL=A(.30, .30, 1.15), eL=A(-.4, 1, 0))
def afraid(P, c): P["cro"] = P["cro"] + A(0, -3, 0); P.update(hL=A(.24, .20, 1.10), hR=A(.24, -.20, 1.12), eL=A(-.5, .9, 0), eR=A(-.5, -.9, 0))
C.POSES.update(strike=strike, afraid=afraid)


def jaw(h, k):
    old = h.pose
    def pose(f): P = old(f); P["jaw"] = k; return P
    h.pose = pose; h.update(1)


def sabre(c, h, size=1.0, item="sabre"):
    h._fig(1); w, D, N = h.fr["hand"]["R"]; D = D / np.linalg.norm(D); N = N / np.linalg.norm(N); B = np.cross(D, N); o = S.gear(c, item, (0, 0, 0), scale=size)
    p0 = h._world(w + D * .062 + N * .030 - B * .01, 1); a = math.radians(h.heading); R = lambda v: V((v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a), v[2])); from mathutils import Matrix
    z = R(B).normalized(); x = -R(D); x = (x - z * x.dot(z)).normalized(); y = z.cross(x); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = p0; o.matrix_world = M @ Matrix.Scale(size, 4); return o


def cloth(c, y, x0=-3.2, x1=3.2, z1=3.4, col=(.33, .020, .012)):
    nx, nz = 260, 20; fold = lambda x: .055 * math.sin(x * 9 + .8 * math.sin(x * 2.3)) + .018 * math.sin(x * 23)
    def sheet(name, col, spans, d, **k):
        M = kit.Mesh()
        for a, b in spans:
            n = max(2, int((b - a) / (x1 - x0) * nx)); P = [[(a + (b - a) * i / n, y - d + fold(a + (b - a) * i / n), z1 * j / nz) for i in range(n + 1)] for j in range(nz + 1)]
            for p, q in zip(P, P[1:]):
                for i in range(n): M.face([p[i], p[i + 1], q[i + 1], q[i]])
        M.obj(name, [kit.mat_plain(name, col, .9, .3, 7., bump=.4, **k)], c, smooth_angle=60)
    sheet("tent_red", col, [(x0, x1)], 0); sheet("tent_gold", (.62, .36, .06), [(x - .022, x + .022) for x in np.arange(x0 + .3, x1, .62)], .010)


def base():
    kit.HAZE = (.004, .002, .002); kit.HAZE_DIST = 400.; c = kit.collection("shot"); w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.20, .30, .62, 1); b.inputs[1].default_value = .05; return c


def only(l, *obs):
    k = bpy.data.collections.new("only"); [k.objects.link(o) for o in obs]; l.light_linking.receiver_collection = k; return l


def behind(c, outfit="cloak_cap", dark=1.):
    """The sultan looks out at us, eyes sliding back. Dracula stands over his shoulder with the blade up."""
    cloth(c, 1.9, col=(.15, .007, .006)); s = C.hero(c, "mehmed", (.27, 0, -.02), 264, [(1, "afraid")], head=[(1, -9, 2)], eyes=[(1, -27, 1)], brow=[(1, 1.4)], blinks=[99], seed=5); jaw(s, 6.)
    v = C.hero(c, "vlad", (-.25, .40, .08), 288, [(1, "strike")], head=[(1, 0, 7)], eyes=[(1, 8, -9)], brow=[(1, -1.2)], blinks=[99], seed=3, outfit=outfit); k = sabre(c, v, 1.05)
    e, d = s.eye_at(1), v.eye_at(1); W = (1., .52, .20); B = (.32, .55, 1.)
    only(C.lamp(c, e + V((1.0, -1.3, .30)), e, 34, .30, (1., .76, .52)), s.ob); only(C.lamp(c, e + V((-1.0, .55, .45)), e, 34, .3, B, False), s.ob); only(C.lamp(c, e + V((1.0, .7, .4)), e, 22, .3, W, False), s.ob)
    only(C.lamp(c, d + V((-.55, -1.05, -.80)), d + V((0, 0, .1)), 34, .16, W), v.ob, k); only(C.lamp(c, d + V((-.9, .7, .6)), d, 70, .35, B, False), v.ob, k); only(C.lamp(c, d + V((.9, .8, .7)), d, 45, .35, (1., .28, .08), False), v.ob, k); only(C.lamp(c, d + V((-.2, -1.8, 1.4)), d + V((0, 0, .5)), 26, .5, (.8, .88, 1.), False), k)
    C.lamp(c, (.2, .9, 2.5), (.1, 1.9, 1.7), 11, .5, (1., .40, .15), False)
    for x in (-.5, -.1, .3): only(C.lamp(c, (x, -.5, 2.35), (x + .1, .2, 1.92), 14, .5, (.75, .86, 1.), False), k)
    only(C.lamp(c, e + V((-.35, -1.6, -.25)), e, 13, .25, (1., .80, .60), False), s.ob); only(C.lamp(c, d + V((.25, -1.6, .15)), d, 9, .25, (1., .70, .45), False), v.ob)
    kit.camera((.0, -1.62, 1.60), (.0, 0, 1.655), 51, "cam"); return .5


def plain(c): return behind(c, "cloak")


def shadow(c):
    """The sultan alone in the lamplight; the giant shadow of a man with a sword stands on the cloth behind him."""
    cloth(c, 1.3, col=(.42, .030, .014)); s = C.hero(c, "mehmed", (.42, -.30, -.06), 262, [(1, "afraid")], head=[(1, -10, 0)], eyes=[(1, -24, 2)], brow=[(1, 1.)], blinks=[99], seed=5); jaw(s, 9.); s.ob.visible_shadow = False
    v = C.hero(c, "vlad", (-.62, -1.6, .25), 95, [(1, "strike")], head=[(1, 30, 4)], eyes=[(1, 0, 0)], brow=[(1, -1.)], blinks=[99], seed=3, outfit="cloak"); k = sabre(c, v, 1.1); v.ob.visible_camera = k.visible_camera = False
    e = s.eye_at(1); l = bpy.data.lights.new("key", "SPOT"); l.energy = 900; l.color = (1., .62, .32); l.spot_size = math.radians(80); l.spot_blend = .5; l.shadow_soft_size = .03; o = bpy.data.objects.new("key", l); c.objects.link(o); o.location = (-.95, -4.6, 1.25); o.rotation_euler = (V((-.4, 1.3, 1.9)) - o.location).to_track_quat("-Z", "Y").to_euler()
    only(C.lamp(c, e + V((.8, -1.5, -.1)), e, 40, .3, (1., .72, .46)), s.ob); only(C.lamp(c, e + V((-1., .5, .5)), e, 30, .3, (.40, .58, 1.), False), s.ob)
    kit.camera((.05, -2.9, 1.62), (.02, 0, 1.66), 48, "cam"); return .45


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; w, h, n = map(int, a[1:4]) if len(a) > 3 else (960, 540, 16); os.makedirs(os.path.join(kit.EP, "review", "thumb"), exist_ok=True)
    kit.reset(); bpy.context.scene.render.fps = 30; exp = globals()[a[0]](base()); bpy.context.scene.frame_set(1); shotlib._eevee(); kit.render(f"thumb/{a[0]}", w, h, n, exp)
