"""Geometry helpers for props/build_vasa.py: the lofted Vasa hull surface and a small bmesh builder.

The hull is a parametric surface `surf(u, t)` (starboard side, +Y):
  u in [0, 1]  runs stern (transom / sternpost) -> bow (stem)
  t in [0, TMAX] runs round the girth from the keel up to the bulwark top, through the midship
               section P_MID (Catmull-Rom between its control points)
Per station the section is scaled by a plan-shape factor (fine run under the counter, bluff bow,
0.8-beam transom above the counter) and the upper part is stretched to the sheer line TOP, so wales,
gun-port rows and the deck all follow the sheer like on the real ship.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

# midship half-section (y, z), keel -> bulwark top. Max beam 0.72 just above the waterline, then a marked
# tumblehome: ~0.70 at the lower gun row (z 0.25), ~0.64 at the upper row (z 0.75), 0.56 at the rail.
P_MID = [(0.0, -0.72), (0.24, -0.70), (0.46, -0.61), (0.61, -0.44), (0.70, -0.22), (0.72, 0.05),
         (0.705, 0.30), (0.675, 0.58), (0.635, 0.85), (0.595, 1.10), (0.56, 1.30)]
TMAX = len(P_MID) - 1
Z_TOP_MID = 1.30           # P_MID's top; stretched per station to TOP(x)
Z_SHEER_FROM = 0.30        # below this the section is not stretched (waterline region stays put)
# bulwark top (sheer): low waist, rising to the quarterdeck aft and the forecastle forward
TOP = [(-3.0, 1.58), (-2.2, 1.53), (-1.7, 1.43), (-1.2, 1.33), (-0.5, 1.30), (0.8, 1.30), (1.9, 1.35),
       (2.7, 1.48), (3.6, 1.58)]
X_TRANSOM = -2.92
COUNTER_Z = 0.42           # the transom starts above this; below it the run narrows to the sternpost


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def lerp(a, b, f):
    return a + (b - a) * f


def smoothstep(a, b, v):
    f = clamp((v - a) / (b - a))
    return f * f * (3 - 2 * f)


def catmull(pts, t):
    t = clamp(t, 0.0, len(pts) - 1.0)
    i = min(int(t), len(pts) - 2)
    f = t - i
    p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
    return tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * f + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * f * f
                        + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * f ** 3) for k in range(2))


def interp(table, x):
    """Smooth (cosine) interpolation in a sorted (x, v) table."""
    if x <= table[0][0]:
        return table[0][1]
    for (x0, v0), (x1, v1) in zip(table, table[1:]):
        if x <= x1:
            f = (x - x0) / (x1 - x0)
            return lerp(v0, v1, 0.5 - 0.5 * math.cos(math.pi * f))
    return table[-1][1]


def top_at(x):
    return interp(TOP, x)


def x_aft(zm):
    return X_TRANSOM + max(0.0, COUNTER_Z - zm) * 0.2           # sternpost rakes forward under the counter


def x_fwd(zm):
    s = clamp((zm + 0.72) / 2.02)
    return 2.62 + 0.72 * math.sin(s * math.pi / 2)              # curved stem: forefoot 2.62 -> head 3.34


def plan(x, zm, xa, xf):
    """Half-breadth factor along the length at midship height zm."""
    h = clamp((zm + 0.72) / 1.9)
    d_b = xf - x
    fb = 1 - (1 - clamp(d_b / lerp(1.9, 1.25, h))) ** lerp(2.0, 3.2, h)      # fine forefoot, bluff bow above
    d_s = x - xa
    fs_low = 1 - (1 - clamp(d_s / 1.45)) ** 2.4                                 # run to the sternpost
    fs_high = 0.8 + 0.2 * (1 - (1 - clamp(d_s / 1.3)) ** 2)                     # transom = 0.8 beam
    fs = lerp(fs_low, fs_high, smoothstep(0.1, COUNTER_Z + 0.15, zm))
    return fb * fs


def remap_z(zm, x):
    if zm <= Z_SHEER_FROM:
        return zm
    return Z_SHEER_FROM + (zm - Z_SHEER_FROM) * (top_at(x) - Z_SHEER_FROM) / (Z_TOP_MID - Z_SHEER_FROM)


def surf(u, t):
    ym, zm = catmull(P_MID, t)
    xa, xf = x_aft(zm), x_fwd(zm)
    x = lerp(xa, xf, u)
    return Vector((x, max(0.012, ym * plan(x, zm, xa, xf)), remap_z(zm, x)))


def frame_at(u, t, e=1e-3):
    """(point, tangent along the hull, outward normal, up) on the starboard surface."""
    p = surf(u, t)
    du = surf(min(u + e, 1), t) - surf(max(u - e, 0), t)
    dt = surf(u, min(t + e, TMAX)) - surf(u, max(t - e, 0))
    n = du.cross(dt).normalized()
    if n.y < 0:
        n = -n
    tan = du.normalized()
    up = n.cross(tan).normalized()
    if up.z < 0:
        up = -up
    return p, tan, n, up


def t_for_zm(z0):
    lo, hi = 0.0, float(TMAX)
    for _ in range(40):
        mid = (lo + hi) / 2
        if catmull(P_MID, mid)[1] < z0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def u_for_x(x, t):
    zm = catmull(P_MID, t)[1]
    xa, xf = x_aft(zm), x_fwd(zm)
    return clamp((x - xa) / (xf - xa))


def section_at_z(z0, n=60):
    """Starboard waterline-style cut of the hull at height z0: [(x, y)] stern -> bow."""
    out = []
    for i in range(n + 1):
        u = 0.5 - 0.5 * math.cos(math.pi * i / n)
        lo, hi = 0.0, float(TMAX)
        if surf(u, lo).z > z0 or surf(u, hi).z < z0:
            continue
        for _ in range(30):
            mid = (lo + hi) / 2
            if surf(u, mid).z < z0:
                lo = mid
            else:
                hi = mid
        p = surf(u, (lo + hi) / 2)
        out.append((p.x, p.y))
    return out


def hb_at(x, z0, _cache={}):
    """Hull half-breadth at (x, z0) (0 outside the hull's length)."""
    key = round(z0, 3)
    if key not in _cache:
        _cache[key] = section_at_z(z0, 120)
    sec = _cache[key]
    if not sec or x < sec[0][0] or x > sec[-1][0]:
        return 0.0
    for (x0, y0), (x1, y1) in zip(sec, sec[1:]):
        if x0 <= x <= x1:
            return lerp(y0, y1, (x - x0) / max(x1 - x0, 1e-6))
    return sec[-1][1]


def mirror(v):
    return Vector((v.x, -v.y, v.z))


# ----------------------------------------------------------------------------------------------- mesh builder
def basis(center, ax, ay, az, size=(1, 1, 1)):
    """4x4 matrix with columns ax, ay, az (made right-handed) scaled by size, at center."""
    ax, ay, az = Vector(ax).normalized(), Vector(ay).normalized(), Vector(az).normalized()
    if ax.cross(ay).dot(az) < 0:
        ax = -ax
    m = Matrix((ax * size[0], ay * size[1], az * size[2])).transposed().to_4x4()
    m.translation = center
    return m


def trs(loc, rot=(0, 0, 0), scale=(1, 1, 1)):
    from mathutils import Euler
    return Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))


class MB:
    """Collects primitives into one bmesh; `obj(name)` turns it into a single object."""

    def __init__(self, *mats):
        self.bm = bmesh.new()
        self.mats = list(mats)

    def _tag(self, verts, mi, smooth):
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = mi
            f.smooth = smooth

    def box(self, m, mi=0):
        """m: 4x4 matrix whose scale is the box size."""
        self._tag(bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)["verts"], mi, False)

    def cone(self, m, r1, r2, depth, mi=0, seg=8, smooth=True):
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2,
                                  depth=depth, matrix=m)
        self._tag(r["verts"], mi, smooth)

    def sphere(self, m, r, mi=0, useg=10, vseg=6):
        self._tag(bmesh.ops.create_uvsphere(self.bm, u_segments=useg, v_segments=vseg, radius=r, matrix=m)["verts"],
                  mi, True)

    def beam(self, p0, p1, w, h=None, mi=0, roll=None):
        """Square-section stick from p0 to p1."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        if L < 1e-6:
            return
        az = d / L
        ref = Vector(roll) if roll else (Vector((0, 0, 1)) if abs(az.z) < 0.9 else Vector((1, 0, 0)))
        ax = ref.cross(az).normalized()
        ay = az.cross(ax)
        self.box(basis((p0 + p1) / 2, ax, ay, az, (w, h or w, L)), mi)

    def rod(self, p0, p1, r, mi=0, seg=8):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        if d.length < 1e-6:
            return
        q = d.normalized().to_track_quat("Z", "Y" if abs(d.normalized().y) < 0.9 else "X")
        m = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
        self.cone(m, r, r, d.length, mi, seg)

    def grid(self, rows, mi=0, smooth=True, flip=False):
        """rows: list of equal-length lists of points -> quad sheet."""
        vs = [[self.bm.verts.new(p) for p in row] for row in rows]
        for a, b in zip(vs, vs[1:]):
            for j in range(len(a) - 1):
                q = (a[j], a[j + 1], b[j + 1], b[j])
                f = self.bm.faces.new(q[::-1] if flip else q)
                f.material_index = mi
                f.smooth = smooth
        return vs

    def prism(self, sections, mi=0, smooth=False):
        """Closed loft through rings of points (each a list, same length, CCW seen from the -X end)."""
        rings = [[self.bm.verts.new(p) for p in s] for s in sections]
        n = len(rings[0])
        for a, b in zip(rings, rings[1:]):
            for j in range(n):
                f = self.bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
                f.material_index, f.smooth = mi, smooth
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            f = self.bm.faces.new(ring[::-1] if rev else ring)
            f.material_index, f.smooth = mi, False
        return rings

    def obj(self, name, recalc=True):
        if recalc:
            bmesh.ops.recalc_face_normals(self.bm, faces=[f for f in self.bm.faces if f.is_valid])
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o
