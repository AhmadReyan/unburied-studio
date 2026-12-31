"""AETHER, 2.05 m porcelain figure over an obsidian body (LF05). Owner: agent aether. INTERFACE v1, calls are fixed; shapes may still get better.

    import build_aether as A                                  # after shotlib
    a = A.AETHER(c, (x, y, z), heading, pose="stand", visor="cyan", lod=0)     heading in degrees, 90 = faces +Y. lod=1 for figures over about 6 m away
    a.key(frame, pose_or_dict, ease=24)      the change STARTS at frame and lands at frame + ease. Feet that have to move are lifted and set down, never slid
    a.look(frame, world_point, ease=22)      face turns to a point (chest helps a little); None = back to the head of the pose
    a.hand(frame, "R", world_point, palm_normal, grip="relax", ease=24, fingers=None)     palm centre (or the index tip for grip "press" / "point") lands on the
                                             point at frame + ease. palm_normal = the way the palm looks, in world axes. fingers = world direction of the fingers
                                             (default: up for an upright palm, forward for a level one). The body leans to help. a.hand(frame, "R", None) = back to the pose
    a.grip(frame, "R", grip, ease=14)        only the fingers
    a.visor(frame, "gold", ease=10)          cyan | gold | red | off, or (r, g, b), optional level=1. a.breath = .13: slow breath of its light; a.glow = 1.: light on its own face; a.glow_d = .175: how far in front of the head that light stands (.12 = close to the slit: bright beside it, soft fall-off; then use a.glow of about .25)
    a.go(frame, (x, y), heading=None, frames=None)     walks there with planted feet, then has that heading. None: heading of the path, about 0.85 m/s. frames= the time it takes
    a.back(frame, dist=.45, frames=40)       steps backwards.     a.turn_to(frame, heading, frames=None)   turns on the spot with steps
    a.hand_at("R", f)  a.tip_at("R", f)  a.eye_at(f)  a.head_at(f)  -> world points: palm centre, index tip, middle of the visor, middle of the head.   a.ob = the mesh object
    A.cup_hold("R", (x, y), az=0, z=0)       -> dict(point, palm, fingers, grip="cup") for a build_table.Cup standing at (x, y, z), hand on the side `az` (degrees from +X). Fingers, thumb and palm lie
                                             on the wall of that cup (gap .2 mm, nothing inside it, 1.3 mm above the table). Its handle must point away from the palm: Cup(turn = az + 180, up to 25 more or less)
    a.in_hand("R", f, (thumbwards, out, on)) -> world point beside the palm centre (metres): hold = room for a ball of 23 mm radius at (-.006, .018, .012)
    a.reflect(image, center, x_axis, y_axis, (w, h), strength=1., frames=1)     a picture (or a PNG sequence ....0001.png) that stands at `center` in the world and is mirrored in the faceplate. x_axis = to the right in the picture
poses   stand turn turn_l panel_press palm_on_glass sit_table nod open_hand closed_hand step_back conduct look_down walk
        turn / turn_l = upper body and head to its right / left, feet planted.   step_back, walk: the pose also starts the movement (walk until the next key).
        sit_table: root is on the floor under the hips, seat top at z .47, table top at z .74, table edge at least .20 in front of the root.
        A dict changes single values of the last pose, e.g. dict(hro=(20, 5, 0), pel=(.02, 0, 0)); see BASE below.
grips   relax flat spread press point fist hold cup open pinch
REACH   shoulder 1.63 high; without a step the palm reaches about .62 m in front of the root, the index tip about .84 m (with lean). A target that is too far prints "AETHER reach".
    h = A.hand_only(c, "R", world_point, palm_normal, fingers, grip="relax", ease=24)      forearm and hand for macro shots, same finger grips
    h.key(frame, world_point=None, palm_normal=None, fingers=None, grip=None, ease=20)     h.tip_at(f)  h.hand_at(f)
The visor lights the face with one small shadowless lamp. Everything is evaluated per frame by a frame handler (as in build_cast): scene.frame_set(f) is enough.
go() to a place behind it turns on the spot first. A move that begins before the last one has ended waits for it and says so in the log.
SPECKLED SHADOWS on the porcelain (soft lamp, 12 samples)? In the shot: bpy.context.scene.eevee.shadow_ray_count = 3 and a lamp under .2 m. Blacks turn navy with the default lift of fx.finish: use lift=(1, 1, 1).
Size: lod 0 = 212,000 vertices, hand_only = 58,000. Geometry is cached per process, a second figure costs little to build.
Review: run_blender.py blender/build_aether.py views poses hands walk check sheet hero:1920 qa      (several jobs in one start)"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector
import kit

A_ = lambda *v: np.array(v, float)
rad = math.radians
def ss(t): t = np.clip(t, 0., 1.); return t * t * t * (t * (6 * t - 15) + 10)
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)
def Rx(d): c, s = math.cos(rad(d)), math.sin(rad(d)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(d): c, s = math.cos(rad(d)), math.sin(rad(d)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(d): c, s = math.cos(rad(d)), math.sin(rad(d)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def E(e): return Rz(e[0]) @ Ry(e[1]) @ Rx(e[2])              # yaw left+, pitch down+, roll
def _log(R):
    c = np.clip((np.trace(R) - 1) / 2, -1, 1); a = math.acos(c); w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a < 1e-6: return w / 2
    if a > math.pi - 1e-3: q = np.sqrt(np.clip((np.diag(R) + 1) / 2, 0, 1)); i = int(np.argmax(q)); q = (R[i] + np.eye(3)[i]) / (2 * q[i]); return unit(q) * a
    return w * a / (2 * math.sin(a))
def _exp(w):
    a = np.linalg.norm(w)
    if a < 1e-9: return np.eye(3)
    k = w / a; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
def slerp(A, B, t): return A if t <= 0 else B if t >= 1 else A @ _exp(_log(A.T @ B) * t)

# ================================================================== rest body: metres, x forward, y left, z up. Only the left limbs are built, the right ones are mirrored
SH, EL, WR = A_(-.004, .200, 1.632), A_(0, .200, 1.300), A_(0, .200, 1.012)
HIP, KNEE, ANK, BALL = A_(0, .086, 1.055), A_(0, .086, .560), A_(0, .086, .092), A_(.125, .086, .012)
LU, LF, LT, LS = SH[2] - EL[2], EL[2] - WR[2], HIP[2] - KNEE[2], KNEE[2] - ANK[2]
PEL, WAI, CHE, NEC, HEA, HC = A_(0, 0, 1.08), A_(0, 0, 1.20), A_(0, 0, 1.29), A_(-.014, 0, 1.70), A_(-.010, 0, 1.812), A_(.006, 0, 1.921)
B_ = {n: i for i, n in enumerate(["pel", "wai", "che", "nec", "hea"])}
LIMB = ["uarm", "delt", "farm", "hand"] + [f"f{i}{j}" for i in range(5) for j in range(3)] + ["thigh", "knee", "shin", "foot", "toe"]
for s_ in "LR": B_.update({n + s_: len(B_) + i for i, n in enumerate(LIMB)})
NB = len(B_)
# hand: fingers 0 index .. 3 little, 4 thumb. (toward the thumb, along, dorsal) of the knuckle, three lengths, three radii
FING = [((.0290, .0960, .001), (.0490, .0305, .0245), (.0089, .0081, .0070)), ((.0090, .1010, .003), (.0540, .0350, .0255), (.0091, .0083, .0071)),
        ((-.0110, .0970, .002), (.0500, .0325, .0250), (.0087, .0079, .0068)), ((-.0295, .0880, -.001), (.0395, .0245, .0220), (.0076, .0069, .0060)),
        ((.0180, .0200, -.007), (.0460, .0350, .0290), (.0125, .0104, .0088))]
def _H(p): return WR + A_(p[0], p[2], -p[1])
_td = unit((.60, -.27, -.76)); _tn = unit(np.cross(np.cross(_td, (.80, .55, .1)), _td))      # thumb: direction and the side of the nail
T0 = np.stack([np.cross(_tn, -_td), _tn, -_td], 1)
KN = [_H(f[0]) for f in FING]; FR = [np.eye(3)] * 4 + [T0]
ORG = np.zeros((NB, 3))
for n, p in dict(pel=PEL, wai=WAI, che=CHE, nec=NEC, hea=HEA).items(): ORG[B_[n]] = p
for s_, m_ in (("L", 1.), ("R", -1.)):
    d = dict(uarm=SH, delt=SH, farm=EL, hand=WR, thigh=HIP, knee=KNEE, shin=KNEE, foot=ANK, toe=BALL)
    for i, (k, L, r) in enumerate(FING):
        for j in range(3): d[f"f{i}{j}"] = KN[i] + FR[i] @ A_(0, 0, -sum(L[:j]))
    for n, p in d.items(): ORG[B_[n + s_]] = p * (1, m_, 1)


# ------------------------------------------------------------------ surfaces
def spline(keys):
    """Natural cubic through rows (z, a, b, ...): curvature is continuous, so glossy light runs over it without a kink."""
    K = np.array(sorted(keys), float); x, y = K[:, 0], K[:, 1:]; n = len(x); h = np.diff(x); M = np.eye(n); r = np.zeros_like(y)
    for i in range(1, n - 1): M[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    m = np.linalg.solve(M, r)
    def f(q):
        q = np.clip(q, x[0], x[-1]); i = np.clip(np.searchsorted(x, q) - 1, 0, n - 2); H = h[i][..., None]; a = (x[i + 1] - q)[..., None]; b = (q - x[i])[..., None]
        return (m[i] * a ** 3 + m[i + 1] * b ** 3) / (6 * H) + (y[i] / H - m[i] * H / 6) * a + (y[i + 1] / H - m[i + 1] * H / 6) * b
    return f
def seg(P, a, b):
    a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip(((P - a) @ d) / max(1e-12, d @ d), 0, 1); return np.linalg.norm(P - a - t[..., None] * d, axis=-1), t
def bumps(P, L, mirror=False):
    if mirror: P = P * (1, 0, 1) + np.abs(P) * (0, 1, 0)
    o = 0.
    for a, b, s, amp in L: o = o + amp * np.exp(-(seg(P, a, b)[0] / s) ** 2)
    return o
def limb(keys, bump=(), n=2.25):
    """keys (z, cx, cy, front, back, inner, outer). S(theta, z): theta 0 front, 90 outside."""
    f = spline(keys)
    def S(th, z):
        th, z = np.broadcast_arrays(np.radians(np.asarray(th, float)), np.asarray(z, float)); k = f(z); c, s = np.cos(th), np.sin(th)
        a = k[..., 3] + (k[..., 2] - k[..., 3]) * (.5 + .5 * np.sin(c * np.pi / 2)); b = k[..., 4] + (k[..., 5] - k[..., 4]) * (.5 + .5 * np.sin(s * np.pi / 2))
        r = (np.abs(c / a) ** n + np.abs(s / b) ** n) ** (-1 / n); P = np.stack([k[..., 0] + r * c, k[..., 1] + r * s, z], -1)
        return P + np.stack([c, s, 0 * c], -1) * np.asarray(bumps(P, bump))[..., None] if len(bump) else P
    return S
def smin(a, b, k): h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return a * (1 - h) + b * h - k * h * (1 - h)
def ell(P, c, r): p = P - np.array(c); r = np.array(r); k = np.linalg.norm(p / r, axis=-1); return k * (k - 1) / (np.linalg.norm(p / r / r, axis=-1) + 1e-9)
def cap(P, a, b, ra, rb): d, t = seg(P, a, b); return d - ra - (rb - ra) * t
def ray(f, O, D, t0, n=34, k=.8):
    t = np.full(D.shape[:-1], t0)
    for _ in range(n): t = np.clip(t - f(O + D * t[..., None]) * k, .004, t0)
    return O + D * t[..., None]

_TK = spline([(.93, .000, .060, .072, .060), (.975, .000, .086, .098, .120), (1.02, .000, .098, .112, .150), (1.07, .002, .099, .108, .158), (1.12, .004, .092, .096, .146), (1.18, .005, .081, .080, .120), (1.235, .004, .077, .072, .108),
              (1.30, .003, .087, .079, .119), (1.38, .002, .104, .094, .137), (1.46, .000, .113, .107, .148), (1.54, -.004, .106, .112, .146), (1.60, -.010, .086, .098, .128), (1.65, -.013, .060, .074, .088), (1.70, -.014, .046, .054, .054), (1.80, -.014, .044, .050, .049)])
_TB = [((.100, .045, 1.515), (.080, .115, 1.535), .045, .012), ((.125, 0, 1.40), (.105, 0, 1.60), .015, -.005), ((.108, .025, 1.385), (.060, .118, 1.318), .017, .005), ((-.05, .145, 1.50), (-.05, .105, 1.33), .040, .009),
       ((-.105, .060, 1.585), (-.105, .095, 1.45), .034, .011), ((-.125, 0, 1.62), (-.080, 0, 1.12), .017, -.009), ((.080, .095, 1.085), (.020, .150, 1.135), .018, .005), ((-.085, .062, 1.015), (-.085, .066, 1.02), .050, .020),
       ((.055, .026, 1.655), (.020, .160, 1.667), .012, .0085), ((.075, .06, 1.625), (.055, .13, 1.63), .016, -.005), ((.09, 0, 1.13), (.09, 0, 1.30), .012, -.002)]
def torso_f(P):
    P = P * (1, 0, 1) + np.abs(P) * (0, 1, 0); k = _TK(P[..., 2]); x = P[..., 0] - k[..., 0]; y = P[..., 1]; q = np.hypot(x, y) + 1e-9; c, s = x / q, y / q
    a = k[..., 2] + (k[..., 1] - k[..., 2]) * (.5 + .5 * np.sin(c * np.pi / 2)); r = (np.abs(c / a) ** 2.3 + np.abs(s / k[..., 3]) ** 2.3) ** (-1 / 2.3)
    d = smin(q - r, cap(P, (-.020, .026, 1.664), (-.008, .170, 1.634), .046, .038), .045); return d - bumps(P, _TB)
def torso(th, h):
    th, h = np.broadcast_arrays(np.radians(np.asarray(th, float)), np.asarray(h, float)); u = np.clip((h - 1.50) / .25, 0, 1); zo = np.where(h < 1.5, h, 1.5 + .125 * (2 * u - u * u)); el = np.radians(62) * u * u
    D = np.stack([np.cos(th) * np.cos(el), np.sin(th) * np.cos(el), np.sin(el)], -1); O = np.stack([-.012 * u, 0 * u, zo], -1); return ray(torso_f, O, D, .32)

# head space: origin HC. The plates share one set of lines that all run together at the ears
def head_f(P):
    P = (P * (1, 0, 1) + np.abs(P) * (0, 1, 0)) / HS; d = ell(P, (-.014, 0, .030), (.096, .0725, .092)); d = smin(d, ell(P, (.012, 0, -.016), (.0735, .0610, .098)), .030)
    d = smin(d, cap(P, (-.014, .041, -.050), (.036, .015, -.092), .017, .015), .045); d = smin(d, cap(P, (.0560, 0, -.030), (.0415, 0, -.096), .0260, .0165), .040)
    return (d - bumps(P, _HB)) * HS
HS = 1.05
_HB = [((.086, 0, .024), (.060, .050, .020), .014, .0020), ((.086, 0, .003), (.062, .050, .002), .0085, -.0030), ((.066, .036, -.022), (.030, .060, -.012), .015, .0030), ((.058, .044, -.060), (.020, .056, -.058), .019, -.0016), ((.086, 0, -.004), (.070, 0, -.080), .012, .0012), ((.01, .068, .055), (.03, .058, .06), .02, -.002), ((.05, .030, -.092), (-.02, .052, -.055), .010, .0018)]
def head(a, b):
    """a = to the side (90 = ear), b = 0 at the visor, 90 crown, 180 back, -90 under the chin."""
    a, b = np.broadcast_arrays(np.radians(np.asarray(a, float)), np.radians(np.asarray(b, float))); D = np.stack([np.cos(a) * np.cos(b), np.sin(a), np.cos(a) * np.sin(b)], -1); return ray(head_f, np.zeros(3), D, .20) + HC
def delt_f(P): d = smin(ell(P, (-.002, .200, 1.617), (.0525, .0465, .050)), cap(P, (0, .203, 1.595), (.002, .208, 1.500), .0455, .0393), .05); return d - bumps(P, [((.05, .22, 1.62), (.02, .25, 1.52), .02, .002)])
def delt(ph, be): ph, be = np.broadcast_arrays(np.radians(np.asarray(ph, float)), np.radians(np.asarray(be, float))); D = np.stack([np.sin(be) * np.cos(ph), np.sin(be) * np.sin(ph), np.cos(be)], -1); return ray(delt_f, A_(0, .204, 1.612), D, .30)

uarm = limb([(1.70, -.002, .2, .030, .030, .030, .030), (1.64, -.002, .2, .047, .047, .044, .047), (1.57, .002, .2, .046, .044, .043, .045), (1.49, .005, .2, .044, .040, .038, .040), (1.42, .005, .2, .039, .037, .034, .036), (1.35, .001, .2, .033, .035, .033, .034), (1.30, 0, .2, .031, .034, .034, .035), (1.24, .003, .2, .034, .032, .036, .038)],
            [((.040, .2, 1.52), (.040, .2, 1.44), .024, .004)])
farm = limb([(1.36, 0, .2, .031, .034, .032, .033), (1.30, 0, .2, .032, .035, .034, .036), (1.25, .004, .2, .036, .034, .038, .041), (1.20, .006, .2, .037, .034, .036, .040), (1.14, .005, .2, .033, .031, .030, .033), (1.08, .003, .2, .028, .027, .0225, .025), (1.03, .002, .2, .0245, .0245, .0175, .0190), (.99, .002, .2, .0245, .0245, .0165, .0175)],
            [((.012, .235, 1.26), (.014, .230, 1.16), .015, .0025)])
thigh = limb([(1.14, 0, .086, .060, .060, .040, .050), (1.06, .002, .088, .080, .086, .076, .074), (.98, .006, .090, .083, .088, .081, .074), (.88, .008, .089, .079, .079, .074, .071), (.77, .007, .087, .068, .066, .061, .061), (.67, .004, .086, .056, .055, .050, .051), (.60, .002, .086, .049, .049, .046, .047), (.55, .001, .086, .046, .047, .045, .045), (.50, .001, .086, .045, .046, .044, .044)],
             [((.07, .055, .70), (.055, .05, .64), .022, .006), ((.07, .115, .78), (.055, .12, .69), .026, .004), ((.085, .09, .95), (.075, .09, .72), .025, .003)])
shin = limb([(.62, .001, .086, .045, .046, .044, .044), (.56, .001, .086, .045, .047, .045, .045), (.50, -.001, .086, .043, .050, .045, .046), (.42, -.008, .087, .038, .056, .046, .048), (.34, -.010, .087, .035, .051, .041, .043), (.25, -.007, .086, .031, .039, .033, .034), (.17, -.003, .086, .027, .031, .027, .027), (.11, 0, .086, .027, .031, .027, .027), (.06, .002, .086, .030, .032, .029, .029)],
            [((.035, .082, .48), (.022, .084, .20), .009, .003), ((-.055, .065, .44), (-.05, .066, .36), .024, .005)])
_FK = spline([(-.068, .004, .066, .046), (-.050, .024, .080, .046), (-.020, .030, .098, .046), (.010, .031, .096, .048), (.050, .034, .079, .046), (.090, .040, .056, .036), (.125, .0425, .041, .026), (.160, .039, .031, .020), (.185, .029, .025, .016), (.203, .004, .017, .012)])
def foot(ph, x):
    """ph 0 outside, 90 top, 180 inside, 270 sole."""
    ph, x = np.broadcast_arrays(np.radians(np.asarray(ph, float)), np.asarray(x, float)); k = _FK(x); c, s = np.cos(ph), np.sin(ph); w = k[..., 0] * np.where(c > 0, 1.0, .94); up = k[..., 1] - k[..., 2] * .5; r = (np.abs(c) ** 2.3 + np.abs(s) ** 2.3) ** (-1 / 2.3)
    z = np.where(s > 0, k[..., 2] * .5 + up * s * r, k[..., 2] * .5 + (k[..., 2] * .5 - .004) * s * r); arch = .006 * np.exp(-((x - .055) / .035) ** 2) * np.clip(-c, 0, 1) * np.clip(-s, 0, 1); return np.stack([x, .086 + .012 * np.clip(x / .2, 0, 1) + w * c * r, z + arch], -1)
_PK = spline([(-.030, .000, .0225, .0150, .0150), (-.012, .001, .0225, .0150, .0155), (.010, .0015, .0260, .0150, .0170), (.035, .001, .0345, .0145, .0175), (.062, .000, .0400, .0135, .0165), (.085, -.0005, .0410, .0120, .0140), (.104, -.001, .0385, .0095, .0105), (.116, -.001, .030, .004, .004)])
_PB = [((.022, .022, -.012), (.030, .052, -.012), .015, .0075), ((-.026, .020, -.012), (-.029, .062, -.012), .016, .0050), ((0, .045, -.016), (0, .062, -.016), .016, -.0030)] + [((f[0][0], f[0][1] - .004, .012), (f[0][0], f[0][1], .012), .008, .0028) for f in FING[:4]] + [((f[0][0] * .55, .035, .015), (f[0][0], f[0][1] - .012, .013), .004, .0008) for f in FING[:4]]
def palm(ph, d):
    """ph 0 thumb side, 90 back of the hand, 270 palm; d from the wrist."""
    ph, d = np.broadcast_arrays(np.radians(np.asarray(ph, float)), np.asarray(d, float)); k = _PK(d); c, s = np.cos(ph), np.sin(ph); dd = d + .010 * np.clip(-c, 0, 1) * 0
    b = np.where(s > 0, k[..., 2], k[..., 3]); r = (np.abs(c) ** 2.5 + np.abs(s) ** 2.2) ** (-1 / 2.35); q = np.stack([k[..., 0] + k[..., 1] * c * r, dd, b * s * r], -1); m = bumps(q, _PB); q = q + np.stack([0 * m, 0 * m, np.sign(s) * np.minimum(np.abs(s) * 2, 1) * m], -1)
    q[..., 1] -= .012 * np.clip(-q[..., 0] / .04, 0, 1) * np.clip((d - .06) / .05, 0, 1); return WR + np.stack([q[..., 0], q[..., 2], -q[..., 1]], -1)
def finger(i):
    K, L, R = FING[i]; T = sum(L); l1, l2 = L[0], L[0] + L[1]; r0, r1, r2 = R; th = i == 4
    f = spline([(-.020, r0 * 1.02), (0, r0 * 1.04), (l1 * .5, r0 * .96), (l1, r1 * 1.07), ((l1 + l2) / 2, r1 * .95), (l2, r2 * 1.08), (l2 + L[2] * .45, r2 * (1.08 if th else 1.03)), (T, r2 * .92)])
    def S(ph, l):
        """ph 90 = back (nail) side, 270 = pad; l along the finger."""
        ph, l = np.broadcast_arrays(np.radians(np.asarray(ph, float)), np.asarray(l, float)); r = f(l)[..., 0]; rc = r2 * 1.25; u = np.clip((l - (T - rc)) / rc, 0, 1); r = r * np.sqrt(np.clip(1 - u ** 2.2, 0, 1)); c, s = np.cos(ph), np.sin(ph)
        pad = np.clip(-s, 0, 1) * (.0012 * np.exp(-((l - l1 * .52) / (l1 * .25)) ** 2) + .0010 * np.exp(-((l - (l1 + l2) / 2) / (L[1] * .28)) ** 2) + .0016 * np.exp(-((l - l2 - L[2] * .5) / (L[2] * .3)) ** 2)) * (1 - u)
        y = r * s * (.94 if not th else .88) - pad - .0012 * u * u; return KN[i] + np.stack([r * c * (1.0 if not th else 1.12), y, -l], -1) @ FR[i].T
    return S, T, l1, l2


# ------------------------------------------------------------------ mesh builder
POR, OBS, VIS = 0, 1, 2
def rows(a, b, n, k=.6): x = np.linspace(0, 1, n); x = (1 - k) * x + k * (.5 - .5 * np.cos(np.pi * x)); return a + (b - a) * x
def tip_rows(a, T, rc, n, m=7): return np.concatenate([np.linspace(a, T - rc, n), T - rc + rc * np.sin(np.linspace(0, np.pi / 2, m)[1:-1]) ** .95, [T - .00012]])


class Build:
    def __init__(s, q=1.): s.q = q; s.P, s.F, s.M, s.A, s.B, s.W, s.n = [], [], [], [], [], [], 0; s.UV = []
    def c(s, n, lo=4): return max(lo, int(round(n * s.q)))
    def push(s, P, wt, uv=None):
        P = P.reshape(-1, 3); a, b, w = wt(P) if callable(wt) else (wt, wt, 0.); k = len(P); s.P.append(P); s.A.append(np.full(k, a) if np.ndim(a) == 0 else a); s.B.append(np.full(k, b) if np.ndim(b) == 0 else b); s.W.append(np.full(k, w) if np.ndim(w) == 0 else w); i = s.n; s.n += k; return i + np.arange(k)
    def quads(s, I, mat, flip):
        a, b, c, d = I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]; f = np.stack([a, b, c, d] if not flip else [a, d, c, b], -1).reshape(-1, 4); s.F += f.tolist(); s.M += [mat] * len(f)
    def normals(s, G, closed, S_out):
        H = np.concatenate([G[:, -2:-1], G, G[:, 1:2]], 1) if closed else G; du = np.gradient(H, axis=1); dv = np.gradient(H, axis=0)
        if closed: du, dv = du[:, 1:-1], dv[:, 1:-1]
        n = np.cross(du, dv); l = np.linalg.norm(n, axis=-1, keepdims=True); n = n / np.maximum(l, 1e-15); sg = np.sign(np.sum(n * (G - S_out), -1).sum()) or 1.; return n * sg, sg < 0
    def tube(s, S, u, v, mat, wt, off=0., close0=False, close1=False, ref=None, uf=None):
        """Closed skin. u = angles without the last, v = rows. off = metres outwards along the normal."""
        u = np.append(u, u[0] + 360.); U, Vv = np.meshgrid(u, v); G = S(U, Vv); c = G.mean(1, keepdims=True) if ref is None else ref; n, fl = s.normals(G, True, c)
        if off: G = G + n * off
        I = s.push(G[:, :-1], wt).reshape(len(v), -1); I = np.concatenate([I, I[:, :1]], 1); s.quads(I, mat, fl)
        for on, r, rev in ((close0, 0, True), (close1, -1, False)):
            if on: k = s.push(G[r, :-1].mean(0)[None], wt)[0]; L = I[r]; f = [[int(L[j]), int(L[j + 1]), int(k)] if rev == fl else [int(L[j + 1]), int(L[j]), int(k)] for j in range(len(L) - 1)]; s.F += f; s.M += [mat] * len(f)
        return I
    def shell(s, S, a, b, nu, nv, wt, closed=False, corner=(0, 0), lift=0., r=.0014, deep=.011, mat=POR, ref=None, pole=False):
        """A porcelain plate with rolled edges. a = (a0, a1) angles, b = (b0, b1) rows; b0 and b1 may be functions of the angle. corner = rounding (share of a, share of b)."""
        nu, nv = s.c(nu, 6), s.c(nv, 4); x = np.linspace(0, 1, nu) if closed else rows(0, 1, nu); t = rows(0, 1, nv); ua = a[0] + (a[1] - a[0]) * x; g = lambda f: f(ua) if callable(f) else np.full(nu, float(f)); b0, b1 = g(b[0]), g(b[1]); X, T = np.meshgrid(x, t)
        if corner[0] and not closed: m = np.minimum(X, 1 - X) / corner[0]; e = corner[1] * (1 - np.sqrt(np.clip(1 - np.clip(1 - m, 0, 1) ** 2, 0, 1))); T = e + (1 - 2 * e) * T
        G = S(np.broadcast_to(ua, X.shape), b0 + (b1 - b0) * T); n, fl = s.normals(G, closed, (G.mean(1, keepdims=True) if closed else G.reshape(-1, 3).mean(0) - 0) if ref is None else ref); G = G + n * lift; W = s.W_like(wt)
        if closed: G = G[:, :-1]; n = n[:, :-1]
        I = s.push(G, W).reshape(G.shape[:2]); s.quads(np.concatenate([I, I[:, :1]], 1) if closed else I, POR if mat is None else mat, fl); h, w = G.shape[:2]
        if closed: loops = [([(0, j) for j in range(w)], [(1, j) for j in range(w)]), ([(h - 1, j) for j in range(w)], [(h - 2, j) for j in range(w)])]; loops = loops[1:] if pole else loops
        else:
            L = [(0, j) for j in range(w)] + [(i, w - 1) for i in range(1, h)] + [(h - 1, j) for j in range(w - 2, -1, -1)] + [(i, 0) for i in range(h - 2, 0, -1)]; loops = [(L, [(min(max(i, 1), h - 2), min(max(j, 1), w - 2)) for i, j in L])]
        if pole: k = s.push(G[0].mean(0)[None], W)[0]; L = I[0]; s.F += [[int(L[j]), int(L[(j + 1) % w]), int(k)] if fl else [int(L[(j + 1) % w]), int(L[j]), int(k)] for j in range(w)]; s.M += [mat] * w
        for L, N in loops:
            ix = tuple(np.array(L).T); p, nn, inn = G[ix], n[ix], G[tuple(np.array(N).T)]; tg = np.roll(p, -1, 0) - np.roll(p, 1, 0); e = np.cross(tg, nn); e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-15; sg = np.sign(np.sum(e * (p - inn), 1).sum()); e *= sg
            ring = [I[ix]] + [s.push(p + e * r * math.sin(k) - nn * r * (1 - math.cos(k)), W) for k in ([.35, .8, 1.25, math.pi / 2] if s.q > .6 else [math.pi / 2])] + [s.push(p + e * r - nn * deep, W)]; J = np.array(ring); J = np.concatenate([J, J[:, :1]], 1)
            tri = np.cross(tg[0], e[0]) @ nn[0]; s.quads(J, mat, tri < 0)
        return G
    def W_like(s, wt): return wt
    def strip(s, S, a, b, nu, nv, mat, wt, off):
        U, T = np.meshgrid(np.linspace(*a, nu), np.linspace(0, 1, nv)); b0, b1 = b[0](U), b[1](U); G = S(U, b0 + (b1 - b0) * T); n, fl = s.normals(G, False, HC); s.quads(s.push(G + n * off, wt).reshape(U.shape), mat, fl)


def chain(*k):
    """Weights along z: k = (bone, z at which it rules fully), ...; smooth between two."""
    idx = [B_[n] for n, _ in k]; z = np.array([v for _, v in k])
    def f(P):
        o = np.argsort(z); zz = z[o]; ii = np.array(idx)[o]; j = np.clip(np.searchsorted(zz, P[:, 2]) - 1, 0, len(zz) - 2); t = np.clip((P[:, 2] - zz[j]) / (zz[j + 1] - zz[j]), 0, 1); return ii[j], ii[j + 1], t * t * (3 - 2 * t)
    return f
def ring360(n): return np.linspace(0, 360, n, endpoint=False)
def _cosb(c, w): return lambda a: np.exp(-((np.abs((np.asarray(a) - c + 180) % 360 - 180)) / w) ** 2)


def build_hand(b, fine=1.):
    """Left hand and wrist."""
    wr = chain(("farmL", 1.030), ("handL", .998)); n = b.c(48 * fine, 14)
    b.tube(palm, ring360(n), np.concatenate([np.linspace(-.022, .100, b.c(34 * fine, 8)), [.106, .111, .1145, .116]]), OBS, wr, -.0012, close1=True)
    b.shell(palm, (-8, 188), (lambda a: .0030 + .003 * np.sin(np.radians(a)), lambda a: .0720 + .0205 * np.clip(np.sin(np.radians(a)), 0, 1) ** .6 + .0016 * np.cos(np.radians((a - 90) * 7.2)) * np.sin(np.radians(np.clip(a, 0, 180))) - .009 * np.clip(-np.cos(np.radians(a)), 0, 1)), 54 * fine, 34 * fine, B_["handL"], corner=(.10, .16), lift=.0010, r=.0009, deep=.0045, ref=WR + A_(0, 0, -.045))
    b.shell(palm, (214, 326), (.0165, lambda a: .0800 - .010 * np.clip(-np.cos(np.radians(a)), 0, 1)), 40 * fine, 34 * fine, B_["handL"], corner=(.22, .26), lift=.0002, r=.0008, deep=.0035, ref=WR + A_(0, 0, -.045))      # pad of the palm
    for i in range(5):
        S, T, l1, l2 = finger(i); th = i == 4; n = b.c(26 * fine, 8); rc = FING[i][2][2] * 1.25; bn = [B_[f"f{i}{j}L"] for j in range(3)]; hb = B_["handL"]; org, ax = KN[i], FR[i] @ A_(0, 0, -1)
        def wt(P, bn=bn, l1=l1, l2=l2, org=org, ax=ax, th=th):
            l = (P - org) @ ax; e = .0055; a = np.select([l < l1 * .5, l < (l1 + l2) / 2], [hb, bn[0]], bn[1]); c = np.select([l < l1 * .5, l < (l1 + l2) / 2], [bn[0], bn[1]], bn[2]); j = np.select([l < l1 * .5, l < (l1 + l2) / 2], [0., l1], l2); return a, c, np.clip((l - j + e) / (2 * e), 0, 1)
        b.tube(S, ring360(n), tip_rows(-.016 if not th else -.012, T, rc, b.c(44 * fine, 10)), OBS, wt, -.0007, close1=True, ref=None)
        gap = .0036; arc = (-16, 196)
        for j, (u, v) in enumerate(((.0085 if not th else .016, l1 - gap), (l1 + gap, l2 - gap), (l2 + gap, T - .0052))):
            dip = lambda a, v=v, j=j: v - (.0035 if j < 2 else .0062) * (1 - np.clip(np.sin(np.radians(a)), 0, 1)) ** 1.5; up = lambda a, u=u: u + .0030 * (1 - np.clip(np.sin(np.radians(a)), 0, 1)) ** 1.5
            b.shell(S, arc, (up, dip), 26 * fine, 18 * fine, bn[j], corner=(.12, .14), lift=.0007, r=.0006, deep=.0026, ref=org + ax * (u + v) / 2)


def build_arm(b):
    b.tube(uarm, ring360(b.c(40, 12)), np.linspace(1.632, 1.374, b.c(26, 8)), OBS, B_["uarmL"], -.0065, close0=True); w = chain(("uarmL", 1.332), ("farmL", 1.268))
    b.tube(uarm, ring360(b.c(40, 12)), np.linspace(1.366, 1.247, b.c(26, 8)), OBS, w, -.0058)
    ph, be = ring360(b.c(28, 10)), np.linspace(8, 172, b.c(16, 6)); ball = lambda c, r: lambda p, t: np.array(c) + r * np.stack([np.sin(np.radians(t)) * np.cos(np.radians(p)), np.sin(np.radians(t)) * np.sin(np.radians(p)), np.cos(np.radians(t))], -1)
    b.tube(ball(EL, .0315), ph, be, OBS, B_["uarmL"], close0=True, close1=True); b.tube(ball(SH - A_(0, 0, .012), .036), ph, be, OBS, B_["cheL"] if "cheL" in B_ else B_["che"], close0=True, close1=True)
    b.shell(uarm, (0, 360), (lambda a: 1.313 + .034 * _cosb(0, 62)(a), lambda a: 1.572 - .02 * _cosb(270, 60)(a)), 56, 40, B_["uarmL"], closed=True)
    b.shell(delt, (0, 360), (lambda a: 0 * a + 3., lambda a: 66 + 82 * (.5 + .5 * np.sin(np.radians(a))) ** 1.5), 64, 38, B_["deltL"], closed=True, lift=.0045, pole=True, ref=A_(0, .204, 1.60))
    b.shell(farm, (0, 360), (1.0365, lambda a: 1.297 - .046 * _cosb(0, 62)(a)), 56, 44, B_["farmL"], closed=True); b.shell(farm, (0, 360), (1.0185, 1.0300), 56, 6, B_["farmL"], closed=True, r=.0010)
    b.tube(farm, ring360(b.c(40, 12)), np.linspace(1.240, 1.006, b.c(22, 6)), OBS, chain(("farmL", 1.030), ("handL", .998)), -.0055)


def build_leg(b):
    b.tube(thigh, ring360(b.c(44, 14)), np.linspace(1.065, .654, b.c(34, 10)), OBS, B_["thighL"], -.008, close0=True); b.tube(thigh, ring360(b.c(44, 14)), np.linspace(.646, .497, b.c(28, 8)), OBS, chain(("thighL", .592), ("shinL", .528)), -.0078)
    ph, be = ring360(b.c(30, 10)), np.linspace(8, 172, b.c(18, 6)); b.tube(lambda p, t: KNEE + .0395 * np.stack([np.sin(np.radians(t)) * np.cos(np.radians(p)), np.sin(np.radians(t)) * np.sin(np.radians(p)), np.cos(np.radians(t))], -1), ph, be, OBS, B_["thighL"], close0=True, close1=True)
    b.shell(thigh, (0, 360), (lambda a: .598 + .030 * _cosb(180, 60)(a) + .028 * _cosb(0, 38)(a), lambda a: .945 + .095 * _cosb(90, 62)(a) + .015 * _cosb(0, 40)(a) - .012 * _cosb(270, 50)(a)), 72, 60, B_["thighL"], closed=True)
    b.shell(thigh, (-46, 46), (.523, .617), 26, 26, B_["kneeL"], corner=(.45, .42), lift=-.0015, deep=.010, ref=KNEE)
    b.tube(shin, ring360(b.c(40, 12)), np.linspace(.506, .070, b.c(38, 10)), OBS, chain(("shinL", .110), ("footL", .070)), -.0098)
    b.shell(shin, (0, 360), (lambda a: .114 - .010 * _cosb(180, 60)(a) + .012 * _cosb(0, 50)(a), lambda a: .532 - .030 * _cosb(180, 70)(a) - .020 * _cosb(0, 45)(a)), 64, 60, B_["shinL"], closed=True)
    fw = lambda P: (np.full(len(P), B_["footL"]), np.full(len(P), B_["toeL"]), ss((P[:, 0] - .108) / .034)); xs = np.concatenate([-.068 + .03 * (1 - np.cos(np.linspace(0, np.pi / 2, 7))), np.linspace(-.03, .16, b.c(30, 10)), .16 + .043 * np.sin(np.linspace(.15, np.pi / 2, 9))])
    b.tube(foot, ring360(b.c(44, 14)), xs, OBS, fw, -.003, close0=True, close1=True)
    top = lambda a: np.clip(np.sin(np.radians(a)), 0, 1)
    b.shell(foot, (4, 176), (lambda a: .034 - .016 * top(a), .114), 40, 26, B_["footL"], corner=(.08, .12), r=.0011, deep=.007, ref=A_(.07, .09, .03)); b.shell(foot, (4, 176), (.1195, lambda a: .176 + .018 * top(a)), 40, 22, B_["toeL"], corner=(.14, .25), r=.0011, deep=.006, ref=A_(.15, .09, .012))
    b.shell(foot, (4, 176), (lambda a: -.0625 + .004 * (1 - top(a)), lambda a: .028 - .046 * top(a)), 40, 16, B_["footL"], corner=(.08, .15), r=.0011, deep=.007, ref=A_(-.02, .086, .03))


def build_torso(b):
    w = chain(("pel", 1.135), ("wai", 1.215), ("che", 1.325)); nk = chain(("che", 1.690), ("nec", 1.745), ("hea", 1.815)); b.tube(torso, ring360(b.c(96, 24)), np.linspace(.945, 1.735, b.c(114, 30)), OBS, w, -.008, close0=True)
    nz = limb([(1.63, -.014, 0, .050, .054, .054, .054), (1.70, -.014, 0, .0465, .052, .050, .050), (1.76, -.013, 0, .0425, .049, .0455, .0455), (1.82, -.012, 0, .043, .054, .047, .047), (1.88, -.010, 0, .045, .058, .050, .050)], [((.03, .012, 1.70), (-.01, .046, 1.82), .010, .003), ((.03, -.012, 1.70), (-.01, -.046, 1.82), .010, .003)])
    rib = lambda t, z: nz(t, z) + (nz(t, z) - nz(t, z).mean(1, keepdims=True)) * (-.024 * (.5 + .5 * np.cos((z - 1.70) / .0165 * 2 * np.pi)) ** 14 * ss((z - 1.69) / .02) * ss((1.835 - z) / .02))[..., None]
    b.tube(rib, ring360(b.c(56, 16)), np.linspace(1.63, 1.87, b.c(150, 20)), OBS, nk)
    A = lambda a: np.abs((np.asarray(a) + 180) % 360 - 180) / 90.                      # 0 front, 1 side, 2 back
    arch = lambda a: 1.372 - .062 * ss(A(a) / .95) + .018 * ss((A(a) - 1.2) / .8)      # rib arch, and the lamellae run parallel to it
    b.shell(torso, (-87.5, 87.5), (arch, lambda a: 1.606 - .010 * np.exp(-(A(a) / .16) ** 2) - .085 * ss((A(a) - .62) / .36)), 110, 64, B_["che"], corner=(.05, .10), ref=A_(-.02, 0, 1.47))
    for s_ in (1, -1):
        b.shell(torso, tuple(s_ * x for x in (91.5, 176.0)), (arch, lambda a: 1.718 - .175 * ss((1.74 - A(a)) / .45)), 60, 70, B_["che"], corner=(.08, .06), ref=A_(.02, 0, 1.48))
        b.shell(torso, tuple(s_ * x for x in (8, 124)), (lambda a: 1.6125 + .012 * ss((A(a) - .5) / .5), lambda a: 1.698 + .020 * ss((A(a) - .1) / .6)), 64, 36, B_["che"], corner=(.12, .24), ref=A_(-.01, 0, 1.56))
    lo, hi = 1.172, 1.0
    for k in range(3):
        f0 = lambda a, k=k: 1.170 + (arch(a) - .0065 - 1.170) * k / 3 + (.0065 if k else 0); f1 = lambda a, k=k: 1.170 + (arch(a) - .0065 - 1.170) * (k + 1) / 3; m = B_[("pel", "wai", "che")[0]], B_["wai"], B_["che"]
        W = [lambda P: (np.full(len(P), B_["pel"]), np.full(len(P), B_["wai"]), np.full(len(P), .45)), B_["wai"], lambda P: (np.full(len(P), B_["wai"]), np.full(len(P), B_["che"]), np.full(len(P), .60))][k]; b.shell(torso, (-171, 171), (f0, f1), 110, 16, W, corner=(.02, .2), lift=-.0012 * (2 - k), ref=A_(0, 0, 1.22))
    b.shell(torso, (0, 360), (lambda a: 1.086 - .092 * _cosb(0, 34)(a) - .088 * _cosb(180, 44)(a), 1.1635), 120, 34, B_["pel"], closed=True, deep=.012)


def build_head(b):
    H = B_["hea"]; b.tube(lambda p, t: head(90 - t, p), ring360(b.c(72, 20)), np.linspace(2, 178, b.c(48, 14)), OBS, H, -.0050, close0=True, close1=True, ref=HC)
    e = 71.; slit = lambda a: .55 + 2.35 * (1 - ss((np.abs(a) - 38) / 20)); mid = lambda a: 3.0 - 1.5 * (np.asarray(a) / 60.) ** 2
    b.shell(head, (-e, e), (lambda a: -80. + 6 * (np.abs(a) / e) ** 2, lambda a: mid(a) - slit(a)), 96, 80, H, corner=(.06, .06), r=.0010, deep=.008, ref=HC)
    b.shell(head, (-e, e), (lambda a: mid(a) + slit(a), 55.6), 96, 50, H, corner=(.04, .08), r=.0010, deep=.008, ref=HC)
    b.shell(head, (-e, e), (57.9, 212), 80, 80, H, corner=(.05, .05), r=.0010, deep=.008, ref=HC)
    b.strip(head, (-56, 56), (lambda a: mid(a) - slit(a) - .5, lambda a: mid(a) + slit(a) + .5), b.c(90, 24), 9, VIS, H, -.0042)
    for s_ in (1, -1): b.shell(lambda p, t, s_=s_: head(s_ * (90 - t), p), (0, 360), (1.5, 12.5), 44, 12, H, closed=True, lift=-.0012, r=.0010, deep=.006, pole=True, ref=HC); b.shell(lambda p, t, s_=s_: head(s_ * (90 - t), p), (0, 360), (14.6, 17.2), 48, 4, H, closed=True, lift=-.0006, r=.0007, deep=.005, ref=HC)


_cache = {}
def geometry(what, q):
    if (what, q) in _cache: return _cache[what, q]
    b = Build(q)
    if what == "hand": build_hand(b, 1.5); b.tube(farm, ring360(56), np.linspace(1.240, 1.006, 30), OBS, chain(("farmL", 1.030), ("handL", .998)), -.0055); b.shell(farm, (0, 360), (1.0365, lambda a: 1.297 - .046 * _cosb(0, 62)(a)), 80, 60, B_["farmL"], closed=True); b.shell(farm, (0, 360), (1.0185, 1.0300), 80, 6, B_["farmL"], closed=True, r=.0010); mir = [None]
    else: build_hand(b); build_arm(b); build_leg(b)
    P, A, B, W, F, M = np.concatenate(b.P), np.concatenate(b.A), np.concatenate(b.B), np.concatenate(b.W).astype(float), b.F, b.M
    if what == "body":
        n = len(P); k = len(LIMB); sw = lambda I: np.where(I >= 5, I + k, I); F = F + [[x + n for x in reversed(f)] for f in F]; M = M + M; P = np.concatenate([P, P * (1, -1, 1)]); A = np.concatenate([A, sw(A)]); B = np.concatenate([B, sw(B)]); W = np.concatenate([W, W])
        c = Build(q); build_torso(c); build_head(c); n = len(P); F = F + [[x + n for x in f] for f in c.F]; M = M + c.M; P = np.concatenate([P, *c.P]); A = np.concatenate([A, *c.A]); B = np.concatenate([B, *c.B]); W = np.concatenate([W, *c.W])
    _cache[what, q] = P, A.astype(int), B.astype(int), W, F, M; return _cache[what, q]


# ------------------------------------------------------------------ materials
VISOR = dict(cyan=(.030, .560, 1.0), gold=(1.0, .400, .030), red=(1.0, .135, .010), off=(0, 0, 0)); GAIN = 3.2
def porcelain():
    m = bpy.data.materials.get("aether_porcelain")
    if m: return m
    m, n = kit._start("aether_porcelain"); at = n("ShaderNodeAttribute", props=dict(attribute_name="rest")).outputs["Vector"]; near = n.ramp(n("ShaderNodeCameraData").outputs["View Distance"], .72, .45)
    w = n("ShaderNodeVectorMath", props=dict(operation="ADD"), i0=at, i1=n("ShaderNodeVectorMath", props=dict(operation="SCALE"), i0=n("ShaderNodeTexNoise", Vector=at, Scale=60., Detail=2.).outputs[1], Scale=.006).outputs[0]).outputs[0]
    v = n("ShaderNodeTexVoronoi", props=dict(feature="DISTANCE_TO_EDGE"), Vector=w, Scale=135.).outputs[0]; crack = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(v, .030, .006), near), n.ramp(n("ShaderNodeTexNoise", Vector=at, Scale=14., Detail=1.).outputs[0], .38, .60))
    face = n("ShaderNodeLayerWeight", Blend=.35).outputs["Facing"]; cloud = n("ShaderNodeTexNoise", Vector=at, Scale=9., Detail=3.).outputs[0]
    col = n.mix(n.ramp(cloud, .35, .7), (.790, .735, .640, 1), (.830, .790, .710, 1)); col = n.mix(n.math("MULTIPLY", n.math("POWER", face, 2.2), .55), col, (.80, .56, .40, 1)); col = n.mix(n.math("MULTIPLY", crack, .40), col, (.34, .25, .17, 1))      # warm rim = light that has gone through thin clay
    a, v = _slit(n, at); v = n.math("ABSOLUTE", v); up = n.ramp(n("ShaderNodeSeparateXYZ", i0=at).outputs[2], 1.80, 1.81); fall = n.math("ADD", n.math("MULTIPLY", _bell(n, v, 4.2), .9), n.math("MULTIPLY", _bell(n, v, 11.), .16)); thr = n.math("MULTIPLY", n.math("MULTIPLY", fall, up), n("ShaderNodeMapRange", i0=a, i1=52., i2=6., props=dict(interpolation_type="SMOOTHERSTEP")).outputs[0])       # the clay beside the slit lets some of its light through
    b = n("ShaderNodeBsdfPrincipled", Base_Color=col, Emission_Color=n("ShaderNodeObjectInfo").outputs["Color"], Emission_Strength=n.math("MULTIPLY", thr, .085), Roughness=.36, Specular_IOR_Level=.45, Coat_Weight=.75, Coat_Roughness=.11, Coat_IOR=1.45); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m
def obsidian():
    m = bpy.data.materials.get("aether_obsidian")
    if m: return m
    m, n = kit._start("aether_obsidian"); at = n("ShaderNodeAttribute", props=dict(attribute_name="rest")).outputs["Vector"]; r = n("ShaderNodeTexNoise", Vector=at, Scale=30., Detail=3.).outputs[0]
    b = n("ShaderNodeBsdfPrincipled", Base_Color=(.0095, .0110, .0125, 1), Roughness=n("ShaderNodeMapRange", i0=r, i1=.3, i2=.7, i3=.20, i4=.32).outputs[0], Specular_IOR_Level=.6, Coat_Weight=.4, Coat_Roughness=.08); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m
def _slit(n, at):
    """Degrees to the side of the face, degrees above the middle of the slit, for a point of the resting head."""
    q = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeVectorMath", props=dict(operation="NORMALIZE"), i0=n("ShaderNodeVectorMath", props=dict(operation="SUBTRACT"), i0=at, i1=tuple(HC)).outputs[0]).outputs[0]); a = n.math("MULTIPLY", n.math("ARCSINE", q.outputs[1]), 57.2958); b = n.math("MULTIPLY", n.math("ARCTAN2", q.outputs[2], q.outputs[0]), 57.2958)
    return n.math("ABSOLUTE", a), n.math("SUBTRACT", b, n.math("SUBTRACT", 3., n.math("MULTIPLY", n.math("MULTIPLY", a, a), 1.5 / 3600)))
def _bell(n, x, w): q = n.math("DIVIDE", x, w); return n.math("EXPONENT", n.math("MULTIPLY", n.math("MULTIPLY", q, q), -1.))
def visor_mat():
    """A black glass channel with a thin bright filament in it: hot in the middle, softer to both ends, a dim glow on the glass round it."""
    m, n = kit._start("aether_visor"); a, v = _slit(n, n("ShaderNodeAttribute", props=dict(attribute_name="rest")).outputs["Vector"]);
    ends = n("ShaderNodeMapRange", i0=a, i1=46., i2=10., props=dict(interpolation_type="SMOOTHERSTEP")).outputs[0]; core = _bell(n, v, n.math("ADD", .22, n.math("MULTIPLY", ends, .30))); halo = _bell(n, v, 1.45); k = n.math("MULTIPLY", n.math("ADD", core, n.math("MULTIPLY", halo, .20)), n.math("ADD", n.math("MULTIPLY", ends, .97), .0))
    rgb, st = n("ShaderNodeRGB"), n("ShaderNodeValue"); b = n("ShaderNodeBsdfPrincipled", Base_Color=(.004, .0045, .005, 1), Roughness=.10, Specular_IOR_Level=.5, Emission_Color=rgb.outputs[0], Emission_Strength=n.math("MULTIPLY", k, st.outputs[0])); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m, (rgb.outputs[0], st.outputs[0])


# ================================================================== poses. Root space: x forward, y left, z up, metres; angles in degrees (yaw left+, pitch down+, roll right side down+)
def _g(c, spread=4., thumb=(20, 0, 12, 14)): c = [c] * 4 if np.ndim(c) == 1 else c; return np.array([*[x for f in c for x in f], spread, *thumb], float)
GRIPS = dict(relax=_g([(16, 22, 12), (22, 27, 14), (27, 31, 16), (32, 33, 18)], 3., (22, -4, 12, 16)), flat=_g((1, 3, 2), 3., (8, 4, 2, 4)), spread=_g((-2, 3, 2), 10., (2, 16, 0, 0)), open=_g([(8, 12, 7), (11, 15, 8), (15, 18, 10), (19, 21, 12)], 7., (18, 10, 6, 8)),
             press=_g([(6, 12, 8), (52, 62, 34), (60, 66, 36), (64, 68, 38)], 2., (46, 4, 20, 20)), point=_g([(2, 6, 4), (66, 78, 44), (70, 80, 46), (72, 80, 46)], 1., (58, -10, 30, 34)), fist=_g((82, 92, 56), 0., (66, -8, 32, 40)),
             hold=_g([(58, 62, 34), (62, 64, 36), (66, 66, 38), (70, 66, 38)], 2., (48, 20, 8, 22)), cup=_g([(22.8, 55.8, 30.4), (26.3, 61.3, 11.), (28.6, 48.7, 25.), (26.6, 33.3, 16.)], 3.2, (70.7, 24.4, 7.7, 8.9)), pinch=_g([(44, 42, 22), (40, 46, 26), (34, 40, 24), (30, 36, 22)], 4., (58, 2, 14, 18)))
v_ = A_
BASE = dict(pel=v_(0, 0, 0), prot=v_(0, 0, 0), cro=v_(0, 0, 0), hro=v_(0, 0, 0), fL=v_(0, .098, 0), fR=v_(0, -.098, 0), yL=7., yR=-7.,       # hips, spine, head (relative to the chest), feet on the floor and their yaw
            hL=v_(.045, .248, 1.030), hR=v_(.045, -.248, 1.030), aL=0., aR=0., eL=v_(-1, .20, -.1), eR=v_(-1, -.20, -.1),                      # wrists (a 0 = carried by the chest, 1 = fixed in root space), where the elbow points
            dL=v_(.1, 0, -1), dR=v_(.1, 0, -1), nL=v_(0, -1, 0), nR=v_(0, 1, 0), mL=0., mR=0., gL=GRIPS["relax"], gR=GRIPS["relax"], sit=0.)       # fingers' direction, palm normal, m = how much those two count, grips
def P(base=None, **k): d = dict(BASE if base is None else base); d.update({a: np.array(b, float) if np.ndim(b) else (GRIPS[b] if isinstance(b, str) else float(b)) for a, b in k.items()}); return d
STAND = P(pel=(-.004, -.026, -.006), prot=(2, 0, 2.6), cro=(-3, -1.5, -4.2), hro=(1, 1.5, 1.2), fL=(.055, .118, 0), fR=(-.012, -.078, 0), yL=15, yR=-6, hL=(.050, .245, 1.030), hR=(.030, -.248, 1.026))
def _breath(t, k=1.): return dict(pel=v_(.0015 * math.sin(t * .8), .003 * math.sin(t * .53), .0008 * math.sin(t * 1.5)) * k, cro=v_(.35 * math.sin(t * .47), .45 * math.sin(t * 1.5), .2 * math.sin(t * .6)) * k, hro=v_(.5 * math.sin(t * .39 + 1), .35 * math.sin(t * .71), .25 * math.sin(t * .5 + 2)) * k)
def _conduct(t):
    a = 1.15 * t; L = v_(.40 + .035 * math.sin(a), .25 + .085 * math.sin(a * .7 + .4), 1.43 + .075 * math.sin(a + .9)); R = v_(.42 + .035 * math.sin(a + 2.2), -.24 - .080 * math.sin(a * .7 + 1.9), 1.33 + .090 * math.sin(a + 3.0)); f = .5 + .5 * math.sin(a * .8)
    return P(STAND, cro=(3 * math.sin(a * .7), -4, 1.5 * math.sin(a)), hro=(3 * math.sin(a * .7 + .6), -5 + 2 * math.sin(a + .8), 2), hL=L, hR=R, aL=1, aR=1, eL=(-.35, .8, -.75), eR=(-.35, -.8, -.75), dL=(.72, -.05, .68 + .12 * math.sin(a + .3)), dR=(.78, .08, .55 + .12 * math.sin(a + 2.4)),
             nL=(.45, -.62, -.55), nR=(.40, .60, -.62), mL=1, mR=1, gL=GRIPS["open"] * f + GRIPS["pinch"] * .45 * (1 - f) + GRIPS["relax"] * .55 * (1 - f), gR=GRIPS["open"] * (1 - f) + GRIPS["relax"] * f)
_FORE = dict(aR=1, eR=(-.55, -.62, -.60), mR=1)
POSES = dict(
    stand=lambda t: STAND, walk=lambda t: P(STAND, pel=(0, 0, -.004), prot=(0, 2, 0), cro=(0, 0, 0), hro=(0, 0, 0), fL=BASE["fL"], fR=BASE["fR"], yL=6, yR=-6),
    turn=lambda t: P(STAND, prot=(-9, 0, 2.2), cro=(-17, 1, -2), hro=(-38, 4, 2)), turn_l=lambda t: P(STAND, prot=(9, 0, 2), cro=(15, 1, -2), hro=(38, 4, -2)),
    panel_press=lambda t: P(STAND, prot=(6, 3, 1), cro=(12, 6, 0), hro=(-26, 14, 0), hR=(.565, -.165, 1.290), dR=(.97, .02, -.16), nR=(-.16, .12, -.98), gR="press", **_FORE),
    palm_on_glass=lambda t: P(STAND, cro=(5, 1, -2), hro=(-3, 3, 0), hR=(.470, -.190, 1.470), dR=(.05, 0, 1), nR=(1, 0, 0), gR="spread", **{**_FORE, "eR": v_(-.20, -.50, -.85)}),
    sit_table=lambda t: P(BASE, sit=1, pel=(0, 0, -.503), prot=(0, 3, 0), cro=(0, 4, 0), hro=(0, 4, 0), fL=(.40, .115, 0), fR=(.37, -.110, 0), hL=(.400, .125, .778), hR=(.385, -.165, .778), aL=1, aR=1, eL=(-.45, .75, -.5), eR=(-.45, -.75, -.5), dL=(.86, -.5, -.05), dR=(.92, .38, -.05), nL=(0, 0, -1), nR=(0, 0, -1), mL=1, mR=1),
    nod=lambda t: P(STAND, cro=(-2, 5, -3), hro=(0, 17, 0)), look_down=lambda t: P(STAND, cro=(-3, 6, -4), hro=(-6, 27, 2)),
    open_hand=lambda t: P(STAND, cro=(-5, 4, -3), hro=(-7, 20, 2), hR=(.330, -.130, 1.235), dR=(.93, .30, .10), nR=(-.12, .05, 1), gR="open", **_FORE), closed_hand=lambda t: P(STAND, cro=(-5, 3, -3), hro=(-7, 16, 2), hR=(.300, -.130, 1.215), dR=(.90, .40, .12), nR=(-.12, .15, 1), gR="hold", **_FORE),
    step_back=lambda t: P(STAND, pel=(-.012, 0, -.015), cro=(0, -3, 0), hro=(0, 6, 0), hL=(.14, .275, 1.10), hR=(.13, -.275, 1.09), gL="open", gR="open"), conduct=_conduct)
SPEED = .85


def lerp(p, q, t): return p if t <= 0 else q if t >= 1 else {k: p[k] * (1 - t) + q[k] * t for k in p}
def handmat(d, n):
    """Rotation of a LEFT hand whose fingers go along d and whose palm looks along n."""
    z = -unit(d); y = -unit(np.asarray(n, float) - z * (np.asarray(n, float) @ z)); return np.stack([np.cross(y, z), y, z], 1)
def fingers(Rh, w, g, R, p, s_):
    """Fills the finger bones of a left hand."""
    for i, (k, L, r) in enumerate(FING):
        o = w + Rh @ (KN[i] - WR)
        if i < 4: m = Rh @ Ry(-g[12] * (1.05, .25, -.6, -1.5)[i]); a = g[3 * i:3 * i + 3]
        else: m = Rh @ Rz(-g[13]) @ Ry(-g[14]) @ T0; a = (g[15] * .25, g[15], g[16])
        for j in range(3): m = m @ Rx(-a[j]); b = B_[f"f{i}{j}{s_}"]; R[b] = m @ FR[i].T; p[b] = o; o = o + m @ A_(0, 0, -L[j])
        if i == 0: tip = o - m @ A_(0, .0035, -.0035)
    return tip
def tiploc(g): R, p = np.zeros((NB, 3, 3)), np.zeros((NB, 3)); return fingers(np.eye(3), A_(0, 0, 0), g, R, p, "L")
def cup_hold(side, xy, az=0., z=0.):
    m = 1. if side == "L" else -1.; t = Rz(az); q = lambda v: tuple(float(x) for x in t @ (A_(*v) * (1, m, 1))); p = q((.0521, .0233, .0405)); return dict(point=(p[0] + xy[0], p[1] + xy[1], p[2] + z), palm=q((-.985, .168, -.027)), fingers=q((-.484, -.875, .021)), grip="cup")
PALM = A_(.000, -.0195, -.058)          # middle of the palm's skin, from the wrist
def two(a, b, c, l1, l2, hint, soft=0.):
    """Two-bone chain: middle joint, end that can be reached."""
    d = c - a; L = np.linalg.norm(d); m = (l1 + l2) * .994
    if soft > 0 and L > .92 * m: k = .08 * m; q = L + (.92 * m + k * (1 - math.exp(-(L - .92 * m) / k)) - L) * soft; c = a + d / L * q; L = q      # a free arm never snaps straight
    if L > m: c = a + d / L * m; L = m
    u = (c - a) / L; x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(0, l1 * l1 - x * x)); e = unit(np.asarray(hint, float) - u * (np.asarray(hint, float) @ u)); return a + u * x + e * h, c, e
def bone(a, b, front): z = unit(a - b); x = unit(front - z * (front @ z)); return np.stack([x, np.cross(z, x), z], 1)
def twist(R, H):
    """Angle about the forearm from its own front to the hand's thumb side."""
    z = R[:, 2]; x = H[:, 0] - z * (H[:, 0] @ z); return math.degrees(math.atan2(x @ R[:, 1], x @ R[:, 0])) if np.linalg.norm(x) > .15 else 0.
MIR = np.diag([1., -1., 1.])


_live = []
def _tick(scene, *a):
    for h in list(_live):
        try: h.update(scene.frame_current)
        except ReferenceError: _live.remove(h)


class _Skin:
    def make(s, coll, name, what, q, mats, side="L"):
        P, A, B, W, F, M = geometry(what, q)
        if side == "R" and what == "hand": k = len(LIMB); P = P * (1, -1, 1); A, B = np.where(A >= 5, A + k, A), np.where(B >= 5, B + k, B); F = [f[::-1] for f in F]
        me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], F); me.polygons.foreach_set("material_index", M); [me.materials.append(m) for m in mats]; me.shade_smooth(); me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", P.astype(np.float32).ravel())
        li = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", li); uv = np.stack([np.arctan2(P[:, 1], P[:, 0] + .5), P[:, 2]], 1); me.uv_layers.new(name="UVMap").data.foreach_set("uv", (uv[li] + P[li][:, :2] * (.3, .7)).astype(np.float32).ravel())
        s.ob = bpy.data.objects.new(name, me); coll.objects.link(s.ob); s.coll = coll; s.sk = (P - ORG[A], P - ORG[B], A, B, W[:, None].astype(np.float32)); s.nv = len(P)
        if _tick not in bpy.app.handlers.frame_change_post: _live.clear(); bpy.app.handlers.frame_change_post.append(_tick)
        _live.append(s)
    def skin(s, R, p):
        a, b, A, B, w = s.sk; R = R.astype(np.float32); p = p.astype(np.float32); q = np.einsum("nij,nj->ni", R[A], a.astype(np.float32)) + p[A]; i = np.flatnonzero(w[:, 0] > 0); q[i] = q[i] * (1 - w[i]) + (np.einsum("nij,nj->ni", R[B[i]], b[i].astype(np.float32)) + p[B[i]]) * w[i]
        s.ob.data.attributes["position"].data.foreach_set("vector", q.ravel()); s.ob.data.update()


class AETHER(_Skin):
    def __init__(s, c, loc, heading=90., pose="stand", visor="cyan", lod=0, light=True):
        s.loc = np.array([*loc, 0.][:3], float); s.heading = float(heading); s.poses = [(-10 ** 6, pose, 1)]; s.looks, s.hands, s.grips, s.vis = [], dict(L=[], R=[]), dict(L=[], R=[]), [(-10 ** 6, *s._col(visor, 1.), 1)]; s.moves = []; s.warned = False; s.breath, s.glow, s.glow_d = .13, 1., .175; s.film = []
        vm, s.em = visor_mat(); s.make(c, "aether", "body", 1. if lod == 0 else .42, [porcelain(), obsidian(), vm]); s.lamp = None
        if light: l = bpy.data.lights.new("aether_visor", "POINT"); l.shadow_soft_size = .03; l.use_shadow = False; l.specular_factor = 0.; l.use_custom_distance = True; l.cutoff_distance = .9; s.lamp = bpy.data.objects.new("aether_visor", l); c.objects.link(s.lamp)
        if pose in ("walk", "step_back"): s._auto(1, pose)
        s.update(bpy.context.scene.frame_current)
    # -------------------------------------------------------------- the calls
    def _col(s, c, level): return (np.array(VISOR[c] if isinstance(c, str) else c, float), level)
    def _new(s): s.update(bpy.context.scene.frame_current); return s
    def key(s, frame, pose, ease=24):
        if isinstance(pose, str) and pose not in POSES: raise ValueError(f"AETHER pose {pose!r}: choose from {list(POSES)}")
        for m in s.moves:
            if m.get("open") and m["f0"] < frame < m["f1"]: s._close(m, frame)
        s.poses.append((frame, pose, max(1, ease))); s.poses.sort(key=lambda k: k[0])
        if pose in ("walk", "step_back"): s._auto(frame, pose)
        return s._new()
    def _auto(s, frame, pose):
        if pose == "step_back": return s.back(frame)
        n = next((k[0] for k in s.poses if k[0] > frame), None); p, h = s.root(frame); d = SPEED * ((n or frame + 900) - frame) / 30; s._move(frame, n or frame + 900, p + A_(math.cos(rad(h)), math.sin(rad(h)), 0) * d, h, h, .60, n is None)
    def _close(s, m, frame): d = m["b"] - m["a"]; L = np.linalg.norm(d); k = SPEED * (frame - m["f0"]) / 30; m.update(f1=frame, b=m["a"] + d / L * k, open=False); m["N"] = max(1, round(k / .60))
    def look(s, frame, point, ease=22): s.looks.append((frame, None if point is None else np.array(point, float), max(1, ease))); s.looks.sort(key=lambda k: k[0]); return s._new()
    def hand(s, frame, side, point, palm=None, grip="relax", ease=24, fingers=None):
        if point is not None:
            n = unit(palm if palm is not None else (0, 0, -1)); g = GRIPS[grip] if isinstance(grip, str) else np.array(grip, float); d = fingers
            if d is None: h = rad(s.root(frame + ease)[1]); fw = A_(math.cos(h), math.sin(h), 0); d = fw if abs(n[2]) > .7 or grip in ("press", "point") else A_(0, 0, 1)
            s.hands[side].append((frame, (np.array(point, float), n, unit(d), g, grip in ("press", "point")), max(1, ease)))
        else: s.hands[side].append((frame, None, max(1, ease)))
        s.hands[side].sort(key=lambda k: k[0]); return s._new()
    def grip(s, frame, side, grip, ease=14): s.grips[side].append((frame, None if grip is None else GRIPS[grip], max(1, ease))); s.grips[side].sort(key=lambda k: k[0]); return s._new()
    def visor(s, frame, color, ease=10, level=1.): s.vis.append((frame, *s._col(color, level), max(1, ease))); s.vis.sort(key=lambda k: k[0]); return s._new()
    def go(s, frame, xy, heading=None, frames=None):
        p, h = s.root(frame); b = np.array([xy[0], xy[1], p[2]], float); d = b - p; L = np.linalg.norm(d); ph = math.degrees(math.atan2(d[1], d[0])); w = abs((ph - h + 180) % 360 - 180); end = frame + (frames or max(24, int(L / SPEED * 30 + 14)) + (int(16 + w * .45) if w > 50 else 0))
        if w > 50: s.turn_to(frame, ph); frame += int(16 + w * .45)        # a big change of direction: first turn on the spot
        s._move(frame, end, b, ph, ph if heading is None else heading, .60); return s._new()
    def back(s, frame, dist=.45, frames=40): p, h = s.root(frame); s._move(frame, frame + frames, p - A_(math.cos(rad(h)), math.sin(rad(h)), 0) * dist, h, h, .26); return s._new()
    def turn_to(s, frame, heading, frames=None): p, h = s.root(frame); w = abs((heading - h + 180) % 360 - 180); s._move(frame, frame + (frames or int(16 + w * .45)), p, heading, heading, .6, turn=True); return s._new()
    def _move(s, f0, f1, b, hp, h1, step, open_=False, turn=False):
        b4 = next((m for m in reversed(s.moves) if m["f0"] <= f0 < m["f1"]), None)
        if b4: print(f"AETHER: a move at frame {f0} waits until {b4['f1']}, when the one before has ended"); sh_ = b4["f1"] - f0; f0, f1 = f0 + sh_, f1 + sh_
        a, h0 = s.root(f0); hp, h1 = h0 + (hp - h0 + 180) % 360 - 180, 0 + h1; h1 = hp + (h1 - hp + 180) % 360 - 180; L = np.linalg.norm(b - a); N = max(2, round(abs(h1 - h0) / 40)) if turn else max(1, round(L / step)); s.moves.append(dict(f0=f0, f1=f1, a=a, b=b, h0=h0, hp=hp, h1=h1, N=N, open=open_, turn=turn, first=1. if (h1 if turn else hp) >= h0 else -1.)); s.moves.sort(key=lambda m: m["f0"])
    # -------------------------------------------------------------- where the root and the feet are
    def _path(s, m, u):
        """Root after u of N steps."""
        t = np.clip(u / m["N"], 0, 1); h = m["h0"] + (m["h1"] - m["h0"]) * t if m["turn"] else m["h0"] + (m["hp"] - m["h0"]) * ss(u / 1.6) + (m["h1"] - m["hp"]) * ss((u - m["N"] + 1.5) / 1.5); return m["a"] + (m["b"] - m["a"]) * t, float(h)
    def _u(s, m, f):
        T = m["f1"] - m["f0"]; x = np.clip(f - m["f0"], 0, T); r = min(16., T * .33); v = 1 / (T - r); return m["N"] * float(v * (x * x / (2 * r)) if x < r else v * (x - r / 2) if x < T - r else 1 - v * (T - x) ** 2 / (2 * r))
    def _mv(s, f): return next((m for m in reversed(s.moves) if m["f0"] <= f), None)
    def root(s, f):
        m = s._mv(f)
        if m is None: return s.loc.copy(), s.heading
        return s._path(m, s._u(m, f))
    def _seq(s, L, f, make, mix):
        o = None
        for k in L:
            if f < k[0] and o is not None: break
            q = make(k); o = q if o is None else mix(o, q, float(ss((f - k[0]) / k[-1])))
        return o
    def pose(s, f):
        t = f / 30.; o = None; feet = None
        for k in s.poses:
            if f < k[0] and o is not None: break
            q = POSES[k[1]](t) if isinstance(k[1], str) else P(o, **k[1]); x = (f - k[0]) / k[2]
            if o is None: o = q; continue
            u = float(ss(x)); z = lerp(o, q, u)
            for sd in "LR":                                              # a hand that hung freely takes the new direction at once, it never turns through "nowhere"
                if o["m" + sd] < 1e-6 or q["m" + sd] < 1e-6: src = q if o["m" + sd] < 1e-6 else o; z["d" + sd], z["n" + sd] = src["d" + sd], src["n" + sd]
            for sd, a, b in (("L", 0., .56), ("R", .44, 1.)):           # feet: one after the other, lifted
                w = float(ss((x - a) / (b - a))); D = q["f" + sd] - o["f" + sd]; z["f" + sd] = o["f" + sd] + D * w; z["y" + sd] = o["y" + sd] + (q["y" + sd] - o["y" + sd]) * w; mv = min(1., (np.linalg.norm(D) + abs(q["y" + sd] - o["y" + sd]) * .004) / .10); z["f" + sd] = z["f" + sd] + A_(0, 0, .035 * mv * math.sin(math.pi * w))
            o = z
        return dict(o)
    def feet(s, f, P):
        """Ankle targets in root space: position on the floor, yaw, pitch."""
        m = s._mv(f); out = {}; k = 0.
        if m is None or f >= m["f1"]:
            for sd in "LR": out[sd] = (P["f" + sd], P["y" + sd], 0.)
            return out, 0., 0.
        u = s._u(m, f); N = m["N"]; r, h = s._path(m, u); q0, q1 = s.pose(m["f0"]), s.pose(m["f1"]); fw = 0. if m["turn"] else float(np.clip(1.6 * (unit(m["b"] - m["a"]) @ A_(math.cos(rad(h)), math.sin(rad(h)), 0)), -1, 1)); stepl = np.linalg.norm(m["b"] - m["a"]) / N
        def spot(i, sd):
            q = q0 if i <= 0 else q1; e = i <= 0 or i >= N; p, hh = s._path(m, np.clip(i, 0, N)); o = q["f" + sd] * (1, 1, 0) if e else A_(0, .062 if sd == "L" else -.062, 0) if not m["turn"] else BASE["f" + sd]; return p + Rz(hh) @ o, hh + (q["y" + sd] if e else (4 if sd == "L" else -4))
        for sd in "LR":
            odd = (sd == "L") == (m["first"] > 0); ks = [i for i in range(1, N + 2) if (i % 2 == 1) == odd]; prev = 0; pos = None; amp = min(1., stepl / .5) * max(0., fw)
            for i in ks:
                a, b = max(0., i - 1.5), min(float(N), i - .5) if i <= N else float(N)
                if i == N + 1: a = N - .5 if N > 0 else 0.
                p0, y0 = spot(prev, sd); land = i <= N
                rise = 26 * float(ss(min(a, .5) / .5))
                if u < a: lead = np.clip((u - a + .42) / .42, 0, 1); pos = (p0, y0, rise * amp * ss(lead)); break
                if u < b: t = (u - a) / (b - a); w = float(ss(t)); p1, y1 = spot(min(i, N), sd); pos = (p0 + (p1 - p0) * w + A_(0, 0, (.030 + .03 * amp) * math.sin(math.pi * t)), y0 + (y1 - y0) * w, amp * (rise * (1 - w) - (9 * w if i < N else 0) * (1 if True else 0))); break
                prev = min(i, N); q = np.clip((u - b) / .25, 0, 1); p1, y1 = spot(prev, sd); pos = (p1, y1, -9 * amp * (1 - ss(q)) * (i < N))
            if pos is None: pos = (*spot(0, sd), 0.)
            out[sd] = (Rz(-h) @ (pos[0] - r), pos[1] - h, pos[2])
        x = (f - m["f0"]) / 14.; y = (m["f1"] - f) / 14.; return out, float(ss(min(x, y, 1.))), fw * min(1., stepl / .5)
    # -------------------------------------------------------------- body
    def solve(s, f):
        P = s.pose(f); r, h = s.root(f); RT = Rz(-h); t = f / 30.; br = _breath(t)
        for k in br: P[k] = P[k] + br[k]
        ft, wk, fw = s.feet(f, P); R, p = np.zeros((NB, 3, 3)), np.zeros((NB, 3))
        if wk: dx = ft["L"][0][0] - ft["R"][0][0]; P["prot"] = P["prot"] * (1 - .8 * wk) + A_(-9 * dx * wk, 1.5 * fw * wk, 0); P["cro"] = P["cro"] * (1 - .8 * wk) + A_(16 * dx * wk, 0, 0); P["hro"] = P["hro"] + A_(-7 * dx * wk, 0, 0); P["pel"] = P["pel"] * (1, 1 - wk, 1) + A_(0, .35 * wk * (ft["L"][0][1] + ft["R"][0][1]) * .5, -.012 * wk); P["hL"] = P["hL"] + A_(-.24 * dx * wk, 0, .10 * abs(dx) * wk); P["hR"] = P["hR"] + A_(.24 * dx * wk, 0, .10 * abs(dx) * wk)
        for sd in "LR":
            g = P["g" + sd]
            for k in s.grips[sd]:
                if f >= k[0]: w = float(ss((f - k[0]) / k[2])); g = g * (1 - w) + (P["g" + sd] if k[1] is None else k[1]) * w
            P["g" + sd] = g
        # where the face should look
        lk = (0., np.eye(3), 0.); L = [k for k in s.looks if f >= k[0]]; lean = np.zeros(2); drop = 0.; add = A_(0, 0, 0); G = {}
        for it in range(12):
            Rp = E(P["prot"]); Rc = Rp @ E(P["cro"] + add); Rw = slerp(Rp, Rc, .5); pp = PEL + P["pel"] + A_(lean[0], lean[1], -drop); pw = pp + Rp @ (WAI - PEL); pc = pw + Rw @ (CHE - WAI); base = pc + Rc @ (NEC - CHE); Rn = Rc @ E(P["hro"]); w0 = 0.
            for k in L:
                w = float(ss((f - k[0]) / k[2]))
                if k[1] is None: Rn = slerp(Rn, Rc @ E(P["hro"]), w); w0 *= 1 - w; continue
                eye = base + A_(.0, 0, .21); d = RT @ (k[1] - r) - eye; d = Rc.T @ d; ya = math.degrees(math.atan2(d[1], d[0])); pi_ = math.degrees(math.atan2(-d[2], math.hypot(d[0], d[1]))); Rn = slerp(Rn, Rc @ E((np.clip(ya, -78, 78), np.clip(pi_, -38, 42), 0)), w); w0 = w0 * (1 - w) + np.clip(ya, -78, 78) * w
            if it == 0 and L: add = add + A_(np.clip(w0 * .22, -16, 16), 0, 0)
            miss = 0.; H = {}
            for sd, mm in (("L", np.eye(3)), ("R", MIR)):
                sh = pc + Rc @ (mm @ SH - CHE); a = P["a" + sd]; w = (pc + Rc @ (P["h" + sd] - CHE)) * (1 - a) + P["h" + sd] * a; dr = (Rc @ P["d" + sd]) * (1 - a) + P["d" + sd] * a; n = (Rc @ P["n" + sd]) * (1 - a) + P["n" + sd] * a; e = (Rc @ P["e" + sd]) * (1 - a) + P["e" + sd] * a; m = P["m" + sd]; g = P["g" + sd]; hw = 0.; w0_, g0, e0 = w, g, e; hold = 0.; turns = []
                first = s.hands[sd][0][0] if s.hands[sd] else 1e9
                for k in sorted([*s.hands[sd], *[(k[0], None, k[2], k[1]) for k in s.grips[sd] if k[0] > first]], key=lambda k: k[0]):
                    if f < k[0]: break
                    u = float(ss((f - k[0]) / k[2]))
                    if len(k) == 4: g = g + ((g0 if k[3] is None else k[3]) - g) * u; continue                    # only the fingers
                    if k[1] is None: turns.append((None, u, 0, 0)); w, g, e, hold = w + (w0_ - w) * u, g + (g0 - g) * u, e + (e0 - e) * u, hold * (1 - u); continue
                    pt, pn, pd, gg, tip = k[1]; q, qn, qd = RT @ (pt - r), RT @ pn, RT @ pd; Hh = mm @ handmat(mm @ qd, mm @ qn); loc = tiploc(gg) if tip else PALM; tw = q - Hh @ loc; el = A_(-.45, .62 * mm[1, 1], -.62 if tw[2] < 1.62 else -.35)
                    turns.append((mm @ Hh, u, mm @ tw, mm @ el)); w, g, e, hold = w + (tw - w) * u + A_(-.03, 0, .02) * math.sin(math.pi * u), g + (gg - g) * u, e + (el - e) * u, hold * (1 - u) + u
                if sd in G and max(hold, a) < 1:                             # a hanging hand keeps clear of the thigh when the body leans
                    h_, an_ = G[sd][:2]; q_ = w + A_(.01, 0, -.13); l_ = h_ + (an_ - h_) * np.clip((h_[2] - q_[2]) / (h_[2] - an_[2]), 0, 1); y_ = mm[1, 1]; x_ = .172 - (q_[1] - l_[1]) * y_; w = w + A_(0, y_, 0) * .5 * (x_ + math.sqrt(x_ * x_ + .0004)) * math.exp(-((q_[0] - l_[0]) / .16) ** 2) * (1 - max(hold, a))
                over = np.linalg.norm(w - sh) - (LU + LF) * .985; H[sd] = (sh, w, dr, n, m, g, e, mm, turns, 1 - max(hold, a))
                if over > 0 and max(hold, a) > .3:
                    dd = unit(w - sh); miss = max(miss, over)
                    if it < 11 and not P["sit"] > .5: lean = lean + dd[:2] * over * .45; add = add + A_(np.clip(-dd[0] * mm[1, 1] * over * 90, -6, 6), np.clip(dd[0] * over * 55, -5, 5), 0)
                    elif it < 11: add = add + A_(0, dd[0] * over * 70, 0)
            lean = lean * min(1., .13 / (np.linalg.norm(lean) + 1e-9)); add = np.clip(add, (-24, -6, -4), (24, 13, 4)); low = 0.; G = {}
            for sd, mm in (("L", np.eye(3)), ("R", MIR)):
                fp, fy, fpi = ft[sd]; Rf = Rz(fy) @ Ry(fpi); o = mm @ (BALL * (1, 0, 0) if fpi > 0 else A_(-.045, 0, 0)); ank = fp * (1, 1, 1) + Rz(fy) @ o + Rf @ (A_(0, 0, ANK[2]) - o); hp = pp + Rp @ (mm @ HIP - PEL); G[sd] = (hp, ank, fy, fpi, mm); dxy = np.linalg.norm((hp - ank)[:2]); mx = (LT + LS) * .9955; need = hp[2] - ank[2] - math.sqrt(max(.01, mx * mx - dxy * dxy)); low = max(low, need)
            drop += max(0., low)
        if miss > .012 and not s.warned and f == bpy.context.scene.frame_current: s.warned = True; print(f"AETHER reach: frame {f}, the hand is {miss * 100:.1f} cm short of its target")
        R[B_["pel"]], p[B_["pel"]] = Rp, pp; R[B_["wai"]], p[B_["wai"]] = Rw, pw; R[B_["che"]], p[B_["che"]] = Rc, pc; Rk = slerp(Rc, Rn, .5); R[B_["nec"]], p[B_["nec"]] = Rk, base; R[B_["hea"]], p[B_["hea"]] = Rn, base + Rk @ (HEA - NEC); tips = {}; palms = {}
        for sd in "LR":
            sh, w, dr, n, m, g, e, mm, turns, soft = H[sd]; sh, w, dr, n, e = (mm @ x for x in (sh, w, dr, n, e)); Rcm = mm @ Rc @ mm; el, w, eh = two(sh, w, w, LU, LF, e, soft); Q, q = np.zeros((NB, 3, 3)), np.zeros((NB, 3)); Ru = bone(sh, el, -eh); Rf = bone(el, w, -eh); foll = Rf; Rh = handmat(dr, n); Rh = Rh0 = slerp(foll, Rh, m) if m > 0 else foll
            if turns:                                                    # the turn of the wrist is blended relative to the forearm: it can never flip while the arm swings up
                rel = rel0 = Rf.T @ Rh; cor = []
                for Hk, u, wt, ek in turns:
                    cor = [(a, b * (1 - u)) for a, b in cor]
                    if Hk is None: rel = slerp(rel, rel0, u)
                    else: ek_, wk_, eh_ = two(sh, wt, wt, LU, LF, ek); rel = slerp(rel, bone(ek_, wk_, -eh_).T @ Hk, u); cor.append((Hk, u ** 4))
                Rh = Rf @ rel
                for Hk, u in cor: Rh = slerp(Rh, Hk, u)
            tw = twist(Rf, Rh); Rfa = Rf @ Rz(tw * .5)
            for nme, a, b in (("uarm", Ru, sh), ("farm", Rfa, el), ("hand", Rh, w), ("delt", slerp(Rcm, Ru, .62), sh)): Q[B_[nme + "L"]], q[B_[nme + "L"]] = a, b
            tip = fingers(Rh, w, g, Q, q, "L"); hp, an, fy, fpi, _ = G[sd]; hp, an = mm @ hp, mm @ an; yw = fy * mm[1, 1]; kf = A_(math.cos(rad(yw * .7)), math.sin(rad(yw * .7)) + (.10 if P["sit"] < .5 else 0), 0); kn, an, kh = two(hp, an, an, LT, LS, kf); Rt = bone(hp, kn, kh + A_(0, 0, 1e-4)); Rs = bone(kn, an, kh); foot_ = Rz(yw) @ Ry(fpi)
            for nme, a, b in (("thigh", Rt, hp), ("knee", slerp(Rt, Rs, .5), kn - slerp(Rt, Rs, .5)[:, 0] * .0042 * float(ss(math.acos(np.clip(Rt[:, 2] @ Rs[:, 2], -1, 1)) / 1.6))), ("shin", Rs, kn), ("foot", foot_, an), ("toe", foot_ @ Ry(-max(0., fpi)), an + foot_ @ (BALL - ANK))): Q[B_[nme + "L"]], q[B_[nme + "L"]] = a, b
            i, j = B_["uarmL"], B_["uarm" + sd]; k = len(LIMB); R[j:j + k] = mm @ Q[i:i + k] @ mm; p[j:j + k] = q[i:i + k] @ mm; tips[sd], palms[sd] = mm @ tip, mm @ (w + Rh @ PALM)
        s.now = (R, p, tips, palms, r, h); return s.now
    def color(s, f): return s._seq([(k[0], np.append(k[1] * k[2], 0), k[3]) for k in s.vis], f, lambda k: k[1], lambda a, b, t: a * (1 - t) + b * t)[:3]
    def update(s, f):
        R, p, *_, r, h = s.solve(f); s.skin(R, p); s.ob.location = r; s.ob.rotation_euler.z = rad(h); c = s.color(f); k = float(1 + s.breath * math.sin(2 * math.pi * f / 126 - .6)); c = c * k; s.em[0].default_value = (*c, 1); s.em[1].default_value = GAIN; s.ob.color = (*c, 1)
        if s.lamp: k = max(1e-6, max(c)); s.lamp.data.color = tuple(c / k); s.lamp.data.energy = .050 * k * s.glow; s.lamp.location = s._w(s._hp(R, p, (s.glow_d, 0, -.012)))
        for o in s.film: o.color = s.ob.color; i = B_["hea"]; M = np.eye(4); M[:3, :3] = Rz(h) @ R[i]; M[:3, 3] = r + Rz(h) @ (p[i] - R[i] @ HEA); o.matrix_world = Matrix(M.tolist())
    def in_hand(s, side, f, q=(-.006, .018, .012)): s.solve(f); i = B_["hand" + side]; l = PALM + A_(q[0], -q[1], -q[2]); return s._w(s.now[1][i] + s.now[0][i] @ (l if side == "L" else MIR @ l))
    def reflect(s, image, center, x_axis, y_axis, size, strength=1., frames=1, smooth=.85, tint=0.):
        """A clear film .5 mm over the faceplate adds what the curved face would mirror of a picture standing in the world."""
        a, b = np.meshgrid(np.linspace(-66, 66, 90), np.linspace(-76, 80, 110)); G = head(a, b); G = HC + (G - HC) * 1.007; n_, m_ = a.shape[1], a.shape[0]; F = [(j * n_ + i, j * n_ + i + 1, (j + 1) * n_ + i + 1, (j + 1) * n_ + i) for j in range(m_ - 1) for i in range(n_ - 1)]; me = bpy.data.meshes.new("aether_film"); me.from_pydata(G.reshape(-1, 3).tolist(), [], F); me.shade_smooth()
        m, n = kit._start("aether_film"); m.surface_render_method = "BLENDED"; g = n("ShaderNodeNewGeometry"); vm = lambda op, *x: n("ShaderNodeVectorMath", props=dict(operation=op), **{f"i{i}": q for i, q in enumerate(x)}).outputs; X, Y = unit(x_axis), unit(y_axis); Z = np.cross(X, Y); I = n("ShaderNodeVectorMath", props=dict(operation="SCALE"), i0=g.outputs["Incoming"]); I.inputs["Scale"].default_value = -1.
        eg = vm("NORMALIZE", vm("MULTIPLY", vm("SUBTRACT", n("ShaderNodeTexCoord").outputs["Object"], tuple(HC))[0], (1 / .0085, 1 / .0062, 1 / .0135))[0])[0]; ew = n("ShaderNodeVectorTransform", props=dict(vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD"), Vector=eg).outputs[0]; nm = n("ShaderNodeMix", props=dict(data_type="VECTOR")); nm.inputs[0].default_value = smooth; n.t.links.new(g.outputs["Normal"], nm.inputs[4]); n.t.links.new(ew, nm.inputs[5]); nw = vm("NORMALIZE", nm.outputs[1])[0]      # mostly the normals of a plain egg: brow and cheeks would tear the picture
        ref = vm("REFLECT", I.outputs[0], nw)[0]; toc = vm("SUBTRACT", tuple(center), g.outputs["Position"])[0]; den = vm("DOT_PRODUCT", ref, tuple(Z))["Value"]; t = n.math("DIVIDE", vm("DOT_PRODUCT", toc, tuple(Z))["Value"], den); sc = n("ShaderNodeVectorMath", props=dict(operation="SCALE"), i0=ref); n.t.links.new(t, sc.inputs["Scale"]); hit = vm("SUBTRACT", sc.outputs[0], toc)[0]
        u = n.math("ADD", n.math("DIVIDE", vm("DOT_PRODUCT", hit, tuple(X))["Value"], size[0]), .5); v = n.math("ADD", n.math("DIVIDE", vm("DOT_PRODUCT", hit, tuple(Y))["Value"], size[1]), .5); im = bpy.data.images.load(image, check_existing=True); tx = n("ShaderNodeTexImage", Vector=n("ShaderNodeCombineXYZ", i0=u, i1=v).outputs[0], props=dict(image=im, extension="CLIP"))
        if frames > 1: im.source = "SEQUENCE"; q = tx.image_user; q.frame_duration = frames; q.frame_start = 1; q.frame_offset = int(os.path.splitext(image)[0][-4:]) - 1; q.use_auto_refresh = True
        soft = lambda w: n("ShaderNodeMapRange", i0=n.math("ABSOLUTE", n.math("SUBTRACT", w, .5)), i1=.5, i2=.40, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]; ss_ = _slit(n, n("ShaderNodeTexCoord").outputs["Object"])[0]; k = n.math("MULTIPLY", n.math("MULTIPLY", soft(u), soft(v)), n("ShaderNodeMapRange", i0=ss_, i1=65., i2=48., props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]); k = n.math("MULTIPLY", k, n.math("GREATER_THAN", t, 0.)); st = n("ShaderNodeValue"); st.outputs[0].default_value = strength
        n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent").outputs[0], i1=n("ShaderNodeEmission", Color=n.mix(tint, tx.outputs[0], n.mix(1., tx.outputs[0], n("ShaderNodeObjectInfo").outputs["Color"], "MULTIPLY")) if tint else tx.outputs[0], Strength=n.math("MULTIPLY", k, st.outputs[0])).outputs[0]).outputs[0]); me.materials.append(m)
        o = bpy.data.objects.new("aether_film", me); s.coll.objects.link(o); o.visible_shadow = False; s.film.append(o); s.update(bpy.context.scene.frame_current); return st.outputs[0]
    def _hp(s, R, p, q): i = B_["hea"]; return R[i] @ (HC + np.array(q) - HEA) + p[i]
    def _w(s, q): r, h = s.now[4:]; return Vector(r + Rz(h) @ q)
    def hand_at(s, side, f): return s.solve(f) and s._w(s.now[3][side])
    def tip_at(s, side, f): return s.solve(f) and s._w(s.now[2][side])
    def eye_at(s, f): return s.solve(f) and s._w(s._hp(*s.now[:2], (.086, 0, .004)))
    def head_at(s, f): return s.solve(f) and s._w(s._hp(*s.now[:2], (0, 0, 0)))


class _Hand(_Skin):
    def __init__(s, c, side, point, palm, fingers_, grip, ease):
        s.side = side; s.keys = [(-10 ** 6, np.array(point, float), unit(palm), unit(fingers_), GRIPS[grip], grip in ("press", "point"), 1)]; s.make(c, "aether_hand", "hand", 1., [porcelain(), obsidian()], side); s.update(bpy.context.scene.frame_current)
    def key(s, frame, point=None, palm=None, fingers=None, grip=None, ease=20): l = s.keys[-1]; s.keys.append((frame, l[1] if point is None else np.array(point, float), l[2] if palm is None else unit(palm), l[3] if fingers is None else unit(fingers), l[4] if grip is None else GRIPS[grip], l[5] if grip is None else grip in ("press", "point"), max(1, ease))); s.update(bpy.context.scene.frame_current); return s
    def solve(s, f):
        mm = np.eye(3) if s.side == "L" else MIR; o = None
        for k in s.keys:
            if f < k[0]: break
            R = handmat(mm @ k[3], mm @ k[2]); w = mm @ k[1] - R @ (tiploc(k[4]) if k[5] else PALM); u = float(ss((f - k[0]) / k[6])); o = (w, R, k[4]) if o is None else (o[0] + (w - o[0]) * u, slerp(o[1], R, u), o[2] * (1 - u) + k[4] * u)
        w, Rh, g = o; t = f / 30; w = w + A_(.0005 * math.sin(t * 1.1), .0004 * math.sin(t * .8), .0006 * math.sin(t * 1.4)); g = g + .5 * np.sin(t * 1.3 + np.arange(17)); Q, q = np.zeros((NB, 3, 3)), np.zeros((NB, 3)); Q[B_["handL"]], q[B_["handL"]] = Rh, w; Rf = slerp(Rh, Rh @ Ry(-4) @ Rx(6), 1.); Q[B_["farmL"]] = Rf; q[B_["farmL"]] = w + Rf @ (EL - WR)
        tip = fingers(Rh, w, g, Q, q, "L"); i, k = B_["uarmL"], len(LIMB); R, p = Q.copy(), q.copy(); j = B_["uarm" + s.side]; R[j:j + k] = mm @ Q[i:i + k] @ mm; p[j:j + k] = q[i:i + k] @ mm; s.now = R, p, mm @ tip, mm @ (w + Rh @ PALM); return s.now
    def update(s, f): s.skin(*s.solve(f)[:2])
    def tip_at(s, f): return Vector(s.solve(f)[2])
    def hand_at(s, f): return Vector(s.solve(f)[3])
def hand_only(c, side, point, palm, fingers, grip="relax", ease=24): return _Hand(c, side, point, palm, fingers, grip, ease)


# ================================================================== review pictures
def studio(c, floor=True):
    import fx, shotlib
    w = bpy.data.worlds.new("dark"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.016, .017, .017, 1)
    if floor: k = kit.Mesh(); k.box(-6, 6, -6, 6, -.1, 0); k.obj("floor", [fx.water("floor", ripple=0.)], c)
def area(c, loc, target, power, size, color=(1., .80, .58), shadow=True, sy=None):
    l = bpy.data.lights.new("area", "AREA"); l.energy = power; l.size = size; l.color = color; l.use_shadow = shadow
    if sy: l.shape = "RECTANGLE"; l.size_y = sy
    o = bpy.data.objects.new("area", l); c.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
def rig3(c, z=1.3): area(c, (1.6, 2.6, 2.7), (0, 0, z), 95, 1.2, (1., .86, .70)); area(c, (-2.6, 1.0, 2.0), (0, 0, z), 26, 1.6, (.80, .93, 1.), False); area(c, (-1.2, -2.8, 2.6), (0, 0, z), 80, .8, (1., .90, .78), False); area(c, (2.4, -2.2, 1.6), (0, 0, z), 30, .8, (.86, .95, 1.), False)
def card(c, loc, target, w, h, col, st):
    import fx
    k = kit.Mesh(); k.face([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]); o = k.obj("card", [fx.glow("card", col, st)], c); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("Z", "Y").to_euler(); return o


def _main(mode, *rest):
    import shotlib, fx
    kit.reset(); c = kit.collection("a"); sc = bpy.context.scene; sc.render.fps = 30; os.makedirs(os.path.join(kit.EP, "review", "keys"), exist_ok=True); out = lambda n: "keys/aether_" + n
    if mode in ("views", "poses"):
        studio(c); rig3(c); a = AETHER(c, (0, 0, 0), 90); print("VERTS", a.nv, "FACES", len(a.ob.data.polygons)); fx.reflections(); shotlib._eevee(); eye, V = a.eye_at(1), Vector; hd = a.head_at(1)
        views = dict(front=((0, 5.6, 1.15), (0, 0, 1.02), 50), q34=((3.6, 4.3, 1.35), (0, 0, 1.02), 50), side=((5.6, 0, 1.15), (0, 0, 1.02), 50), back=((-1.6, -5.4, 1.25), (0, 0, 1.02), 50), bust=((1.0, 2.2, 1.72), (0, 0, 1.62), 60), face=(hd + V((.62, 1.18, -.02)), hd + V((0, 0, -.02)), 85), facefront=(hd + V((0, 1.35, 0)), hd + V((0, 0, -.02)), 85), hand=(a.hand_at("R", 1) + V((.75, .55, .10)), a.hand_at("R", 1) + V((0, 0, -.02)), 85), foot=((.8, 1.1, .35), (0, 0, .10), 60))
        if mode == "views":
            for n in (rest[0].split(",") if rest else views): l, t, mm = views[n]; kit.camera(l, t, mm); kit.render(out(n), *((540, 960) if n in ("front", "q34", "side", "back") else (960, 540)), 12, .3)
        else:
            V34 = views["q34"]; kit.camera((3.6, 5.0, 1.30), (.04, 0, .98), 62); sc.camera.data.sensor_fit = 'VERTICAL'; sc.camera.data.sensor_height = 24
            for i, n in enumerate(rest[0].split(",") if rest else POSES): a.poses = [(-10 ** 6, n, 1)]; a.moves = []; a.update(20); sc.frame_set(20); kit.render(out("pose_" + n), 405, 720, 8, .3)
    if mode == "hands":
        studio(c, False); area(c, (.5, .6, .7), (0, 0, 0), 3.2, .35, (1., .86, .70)); area(c, (-.6, .2, .3), (0, 0, 0), 1.2, .4, (.8, .93, 1.), False); area(c, (-.1, -.6, .5), (0, 0, 0), 3., .3, (1., .9, .78), False); shotlib._eevee(); h = None
        for i, g in enumerate(rest[0].split(",") if rest else GRIPS):
            h and bpy.data.objects.remove(h.ob); _live.clear(); pr = g in ("press", "point"); h = hand_only(c, "R", (0, 0, 0), (0, 0, -1) if pr else (.25, -.95, .1), (-.95, .1, -.1) if pr else (-.1, .05, 1.), g); kit.camera((.32, .62, .20) if i % 2 or pr else (-.15, -.70, .12), (.02 if pr else 0, 0, .03), 85); print("HAND", h.nv); kit.render(out("hand_" + g), 640, 480, 12, .3)
    if mode == "hero":                       # one warm shaft, black mirror floor
        w = int(rest[0]) if rest else 960; studio(c); sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.0016, .0019, .0020, 1); a = AETHER(c, (0, 0, 0), 62, pose="open_hand"); cam = Vector((-.60, 5.6, .90)); a.look(-60, cam + Vector((.9, 0, .75)), 22)
        area(c, (-1.5, 1.7, 4.4), (0, 0, 1.15), 330, .16, (1., .83, .64)); area(c, (.6, -1.3, 4.6), (0, 0, 1.5), 300, .5, (1., .78, .54), False); area(c, (2.4, -1.2, 1.9), (0, 0, 1.2), 26, .5, (.78, .93, 1.), False, 2.2); area(c, (1.6, 3.6, 1.2), (0, 0, 1.0), 7, 1.4, (1., .88, .74), False)
        fx.air(c, (-5, -5.5, -4.), (5, 3.5, 5.6), .045, color=(1., .86, .68)); fx.beam(c, (.35, -1.35, 5.55), (-.10, -.95, 0), 1250, 20, (1., .72, .46), soft=.12, fog=5., blend=.55)
        fx.reflections(); shotlib._eevee(); sc.eevee.shadow_ray_count = 3; sc.eevee.shadow_step_count = 8; fx.finish(bloom=.30, vignette=.5, lift=(1., 1., .998)); kit.camera(cam, (-.36, 0, .985), 47); sc.camera.data.dof.use_dof = True; sc.camera.data.dof.focus_distance = 5.6; sc.camera.data.dof.aperture_fstop = 2.0; sc.frame_set(30)
        kit.render(out("hero") if w < 1900 else "hero_aether", w, w * 9 // 16, 12 if w < 1900 else 24, .35)
        if w > 1900: kit.render(out("time_fog"), 1920, 1080, 12, .35); kit.render(out("time_fog"), 1920, 1080, 12, .35)
    if mode == "sheet":
        studio(c); rig3(c); a = AETHER(c, (0, 0, 0), 90); fx.reflections(); shotlib._eevee(); fx.finish(bloom=.22, vignette=.25, lift=(1., 1., 1.)); hd, hn, V = a.head_at(1), a.hand_at("R", 1), Vector
        for n, l in dict(s_front=(0, 6.4, 1.1), s_q34=(3.9, 5.05, 1.25), s_side=(6.4, 0, 1.1), s_back=(-1.9, -6.1, 1.2)).items(): kit.camera(l, (0, 0, .99), 58); sc.camera.data.sensor_fit = "VERTICAL"; sc.camera.data.sensor_height = 24; kit.render(out(n), 540, 1080, 16, .3)
        for v in ("cyan", "gold", "red"): a.vis = [(-10 ** 6, *a._col(v, 1.), 1)]; a.update(1); kit.camera(hd + V((.66, 1.26, -.02)), hd + V((0, 0, -.035)), 85); kit.render(out("s_" + v), 960, 720, 16, .3)
        a.vis = a.vis[:0] + [(-10 ** 6, *a._col("cyan", 1.), 1)]; a.poses = [(-10 ** 6, "open_hand", 1)]; a.update(1); hn = a.hand_at("R", 1); kit.camera(hn + V((.55, .62, .42)), hn + V((0, .03, 0)), 85); kit.render(out("s_hand"), 960, 720, 16, .3)
        kit.camera((1.25, 2.75, 1.62), (0, 0, 1.50), 70); a.poses = [(-10 ** 6, "stand", 1)]; a.update(1); kit.render(out("s_bust"), 960, 720, 16, .3); kit.render(out("time_plain"), 1920, 1080, 12, .3); sc.eevee.shadow_ray_count = 3; kit.render(out("time_rays3"), 1920, 1080, 12, .3)
    if mode == "visor":                      # a dark room: depth, glow and colours of the visor, crackle, bent knee
        studio(c); sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.004, .0044, .0046, 1); area(c, (-1.6, -.3, 2.6), (0, 0, 1.85), 26, .5, (1., .86, .70), False); area(c, (.9, 1.5, 2.4), (0, 0, 1.85), 2.2, .3, (.9, .95, 1.)); a = AETHER(c, (0, 0, 0), 90); shotlib._eevee(); fx.finish(bloom=.32, vignette=.3, lift=(1., 1., 1.)); hd, V = a.head_at(1), Vector
        for v in ("cyan", "gold", "red"): a.vis = [(-10 ** 6, *a._col(v, 1.), 1)]; a.update(1); kit.camera(hd + V((.22, .60, -.02)), hd + V((0, 0, -.02)), 60); kit.render(out("v_" + v), 960, 540, 12, .5)
        kit.camera(hd + V((.06, .42, .02)), hd + V((0, .05, .01)), 85); kit.render(out("v_macro"), 960, 540, 12, .5); a.poses = [(-10 ** 6, "sit_table", 1)]; a.update(1); area(c, (1.6, 2.6, 2.0), (0, 0, .6), 60, .5); kit.camera((1.7, 2.3, 1.2), (0, .25, .65), 50); kit.render(out("v_sit"), 960, 540, 12, .5)
    if mode == "walk":                       # strip of a walk, a stop and a turn
        studio(c); area(c, (4, 3, 4), (0, 0, 1), 260, 2., (1., .86, .70)); area(c, (-3, 2, 3), (0, 0, 1), 90, 2., (.8, .93, 1.), False); a = AETHER(c, (0, -1.6, 0), 90); a.go(5, (0, 1.0), 90); a.turn_to(120, 180); a.back(175); shotlib._eevee(); kit.camera((8, -.2, 1.1), (0, -.2, .98), 62)
        for f in (map(int, rest[0].split(",")) if rest else (10, 22, 34, 46, 58, 70, 82, 94, 106, 128, 142, 190)): sc.frame_set(f); kit.render(out(f"walk_{f:03d}"), 640, 400, 6, .3)
    if mode == "check":                      # no pictures: jumps, sliding feet, elbows, wrists, reach
        a = AETHER(c, (1.0, -2.95, 0), 90, lod=1, light=False); f = 1; seq = [n for n in POSES if n not in ("walk", "step_back", "sit_table", "stand")]
        for n in seq: a.key(f + 10, n, 24); f += 50; a.key(f, "stand", 24); f += 40
        a.look(f, (1.15, -2.12, 1.25)); a.hand(f, "R", (1.15, -2.12, 1.25), (0, 0, -1), "press", 26); a.hand(f + 50, "R", None); a.look(f + 50, None); f += 90; a.go(f, (1.0, -2.55), 90); f += 60; a.hand(f, "R", (1.22, -2.03, 1.47), (0, 1, 0), "spread", 30); a.hand(f + 60, "R", None); f += 100; a.back(f); f += 60; a.go(f, (-2.0, -6.4), 200); f += 275; a.turn_to(f, 20); f += 90; a.key(f, "walk"); a.key(f + 100, "stand"); f += 150
        a.warned = True; prev = None; worst = []; slip = []; el = []
        for g in range(1, f):
            R, p, tips, palms, r, h = a.solve(g); W = np.array([r + Rz(h) @ x for x in [*p, *tips.values()]]); d = W - prev[0] if prev else W * 0; ac = np.linalg.norm(d - prev[1], axis=1) if prev else np.zeros(len(W)); i = int(ac.argmax()); worst.append((round(float(ac[i]) * 1000, 1), g, ([*B_, "tipL", "tipR"])[i], round(float(np.linalg.norm(d, axis=1).max()) * 1000, 1)))
            for sd in "LR":
                k = B_["foot" + sd]; b_ = B_["toe" + sd]; low = W[k][2] < ANK[2] + .0015; slip.append((round(float(np.linalg.norm(d[k][:2])) * 1000, 2) if low and prev and prev[2][sd] else 0., g, sd)); el.append((round(math.degrees(math.acos(np.clip(R[B_["uarm" + sd]][:, 2] @ R[B_["farm" + sd]][:, 2], -1, 1)))), g, sd))
                prev_low = {**(prev_low if sd == "R" else {}), sd: low}
            prev = (W, d, prev_low)
        print("CHECK frames", f, "| worst change of speed mm/frame^2:", sorted(worst[2:])[-8:][::-1]); print("CHECK sliding of a flat foot mm/frame:", sorted(slip)[-5:][::-1]); print("CHECK elbow bend min/max", min(el), max(el))
        for n, g in (("press at rest", 0),): pass
        b = AETHER(c, (1.0, -2.95, 0), 90, lod=1, light=False); b.hand(1, "R", (1.15, -2.12, 1.25), (0, 0, -1), "press", 20); sc.frame_set(40); print("CHECK press error mm", round((b.tip_at("R", 40) - Vector((1.15, -2.12, 1.25))).length * 1000, 1)); b = AETHER(c, (1.0, -2.5, 0), 90, lod=1, light=False); b.hand(1, "R", (1.20, -2.02, 1.47), (0, 1, 0), "spread", 20); sc.frame_set(40); print("CHECK palm error mm", round((b.hand_at("R", 40) - Vector((1.20, -2.02, 1.47))).length * 1000, 1), "eye", [round(x, 3) for x in b.eye_at(40)])
    if mode == "qa":
        a = AETHER(c, (0, 0, 0), 90, lod=int(rest[0]) if rest else 0, light=False); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(kit.EP, "out", "aether_qa.blend")); print("VERTS", a.nv, "TRIS", sum(len(p.vertices) - 2 for p in a.ob.data.polygons))


if __name__ == "__main__":                   # several jobs in one start: check hands:flat,cup hero:1920
    for job in sys.argv[sys.argv.index("--") + 1:]: print("JOB", job); _main(*[x for x in job.split(":") if x])
