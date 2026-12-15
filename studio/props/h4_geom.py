"""Geometry for props/build_h4.py: Harrison's H4 marine watch (1759) and a low-detail H3, as lofted bmesh parts.

Everything here is authored in MILLIMETRES and converted to metres in `finish()` (true size: dial 0.102 m).
Watch frame: origin = case centre on the dial plane, dial faces -Y (toward the camera), bow at +Z, back at +Y.
  dial front y = 0; bezel front y = -4.1; crystal crown y = -5.6; case seam to the back lid y = 13.6;
  lid crown y = 23.85; case radius 62.25; bow top z = 103 -> 165 x 124.5 x 28 mm like the RMG record.
Bodies of revolution are lofted from (r, y) profiles round the Y axis (`lathe`): bezel, band, domed back,
dial, crystal. Flat parts (hands, wheels, cock, balance) are 2D outlines in the XZ plane extruded along Y.
Rotating parts are built around their own pivot so their object origin is the pivot (see `finish`).
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from vasa_geom import MB, basis, catmull, lerp  # noqa: F401  (house loft helpers)

MM = 0.001
SEG = 224                      # lathe segments for the case (smooth silhouette at *10 in an ECU)

# ---------------------------------------------------------------------------------------------- profiles (r, y)
# case middle + bezel: a closed ring section (front lip at the dial edge -> bezel dome -> band -> seam -> inner wall)
CASE_RING = [(51.2, 0.2), (51.35, -1.4), (51.8, -2.5), (52.6, -3.3), (54.0, -3.85), (55.8, -4.1), (57.6, -4.0),
             (59.2, -3.55), (60.5, -2.75), (61.3, -1.75), (61.55, -0.9), (61.2, -0.35), (61.25, 0.1),
             (61.85, 0.55), (62.15, 1.6), (62.25, 3.5), (62.25, 7.5), (62.15, 10.0), (61.95, 11.7),
             (61.55, 12.8), (61.0, 13.35), (58.6, 13.35), (58.6, 1.2), (51.2, 1.2)]
# back lid (outer pair case back): axis -> inner surface -> rim -> slight dome outside -> axis
LID = [(0.0, 22.85), (12.0, 22.7), (24.0, 22.3), (36.0, 21.35), (46.0, 19.85), (53.5, 17.85), (57.4, 15.7),
       (58.8, 14.5), (59.0, 13.65), (61.0, 13.65), (61.45, 14.1), (61.3, 14.9), (60.6, 15.6), (58.6, 16.9),
       (54.2, 18.85), (46.2, 20.9), (36.2, 22.4), (24.2, 23.3), (12.2, 23.72), (0.0, 23.85)]
DIAL = [(0.0, 0.0), (50.5, 0.0), (51.05, 0.25), (51.2, 0.7), (51.2, 1.2), (0.0, 1.2)]
CRYSTAL = [(0.0, -5.6), (14.0, -5.45), (28.0, -4.9), (40.0, -3.95), (48.0, -3.0), (51.4, -2.4)]
HINGE = Vector((0.0, 13.95, -61.75))    # lid hinge axis point (axis along X)
BALANCE_C = (8.0, 12.0)                 # balance centre (x, z) on the movement
PLATE_Y = 13.0                          # movement plate top face (exposed when the lid opens)
WHEELS = {"wheel_1": ((-26.0, -22.0), 13.0, 60), "wheel_2": ((-36.0, 8.0), 10.0, 48), "wheel_3": ((-8.0, -38.0), 7.0, 15)}


# ---------------------------------------------------------------------------------------------- builders
def lathe(mb: MB, prof, mi=0, seg=SEG, closed=False, axis="Y", centre=(0.0, 0.0, 0.0), smooth=True):
    """Revolve a profile of (r, h) points round `axis` (Y: point = (r sin a, h, r cos a); Z: (r cos a, r sin a, h)).
    r == 0 at the first/last point closes that end with a pole fan; `closed` joins last -> first (ring section)."""
    cx, cy, cz = centre

    def P(r, h, a):
        if axis == "Y":
            return Vector((cx + r * math.sin(a), cy + h, cz + r * math.cos(a)))
        return Vector((cx + r * math.cos(a), cy + r * math.sin(a), cz + h))

    bm = mb.bm
    rings, poles = [], {}
    for k, (r, h) in enumerate(prof):
        if r <= 1e-9:
            poles[k] = bm.verts.new(P(0, h, 0))
            rings.append(None)
        else:
            rings.append([bm.verts.new(P(r, h, 2 * math.pi * i / seg)) for i in range(seg)])
    pairs = list(zip(range(len(prof)), range(1, len(prof))))
    if closed:
        pairs.append((len(prof) - 1, 0))
    faces = []
    for a, b in pairs:
        ra, rb = rings[a], rings[b]
        for i in range(seg):
            j = (i + 1) % seg
            if ra is None and rb is None:
                continue
            if ra is None:
                faces.append(bm.faces.new((poles[a], rb[j], rb[i])))
            elif rb is None:
                faces.append(bm.faces.new((ra[i], ra[j], poles[b])))
            else:
                faces.append(bm.faces.new((ra[i], ra[j], rb[j], rb[i])))
    for f in faces:
        f.material_index, f.smooth = mi, smooth
    return faces


def prism2d(mb: MB, outline, y0, y1, mi=0, centre=(0.0, 0.0)):
    """Extrude a closed 2D outline [(x, z)] (any winding, may be concave) along Y from y0 to y1."""
    cx, cz = centre
    a = [mb.bm.verts.new((cx + x, y0, cz + z)) for x, z in outline]
    b = [mb.bm.verts.new((cx + x, y1, cz + z)) for x, z in outline]
    n = len(outline)
    fs = [mb.bm.faces.new(a[::-1]), mb.bm.faces.new(b)]
    fs += [mb.bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
    for f in fs:
        f.material_index, f.smooth = mi, True
    return fs


def annulus2d(mb: MB, outer, inner, y0, y1, mi=0, centre=(0.0, 0.0)):
    """Solid ring between two closed 2D loops of equal length (outer may be toothed), extruded along Y."""
    cx, cz = centre
    n = len(outer)
    L = [[mb.bm.verts.new((cx + x, y, cz + z)) for x, z in loop] for y in (y0, y1) for loop in (outer, inner)]
    oa, ia, ob, ib = L
    fs = []
    for i in range(n):
        j = (i + 1) % n
        fs += [mb.bm.faces.new((oa[i], ia[i], ia[j], oa[j])), mb.bm.faces.new((ob[i], ob[j], ib[j], ib[i])),
               mb.bm.faces.new((oa[i], oa[j], ob[j], ob[i])), mb.bm.faces.new((ia[i], ib[i], ib[j], ia[j]))]
    for f in fs:
        f.material_index, f.smooth = mi, True
    return fs


def circle(r, n, phase=0.0):
    return [(r * math.sin(phase + 2 * math.pi * i / n), r * math.cos(phase + 2 * math.pi * i / n)) for i in range(n)]


def gear_outline(r, teeth, depth=None, pointed=False):
    """Toothed rim outline (4 points per tooth) and the matching inner loop count."""
    depth = depth or max(0.7, 2.2 * math.pi * r / teeth * 0.45)
    pts = []
    for t in range(teeth):
        a0 = 2 * math.pi * t / teeth
        da = 2 * math.pi / teeth
        if pointed:          # escape-wheel style hooked teeth
            fr = (0.0, 0.08, 0.15, 0.6)
            rr = (r - depth, r, r - depth * 0.2, r - depth)
        else:
            fr = (0.0, 0.2, 0.5, 0.7)
            rr = (r - depth, r, r, r - depth)
        for f, q in zip(fr, rr):
            a = a0 + f * da
            pts.append((q * math.sin(a), q * math.cos(a)))
    return pts


def bar2d(mb: MB, p0, p1, w, y0, y1, mi=0, centre=(0.0, 0.0)):
    (x0, z0), (x1, z1) = p0, p1
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    nx, nz = -dz / L * w / 2, dx / L * w / 2
    prism2d(mb, [(x0 + nx, z0 + nz), (x1 + nx, z1 + nz), (x1 - nx, z1 - nz), (x0 - nx, z0 - nz)], y0, y1, mi, centre)


def cyl_y(mb: MB, x, z, r, y0, y1, mi=0, seg=24):
    """Cylinder along Y (a disc / boss / arbor)."""
    prism2d(mb, circle(r, seg), y0, y1, mi, (x, z))


def tube(mb: MB, path, rx, ry=None, mi=0, seg=16, closed=False):
    """Loft an elliptical section (rx across, ry along the path normal) along a 3D polyline (parallel transport)."""
    ry = ry or rx
    path = [Vector(p) for p in path]
    t0 = (path[1] - path[0]).normalized()
    n = Vector((0, 1, 0)) if abs(t0.y) < 0.9 else Vector((1, 0, 0))
    n = (n - t0 * n.dot(t0)).normalized()
    rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        n = (n - t * n.dot(t)).normalized()
        b = t.cross(n)
        rings.append([mb.bm.verts.new(p + n * (ry * math.cos(2 * math.pi * k / seg)) + b * (rx * math.sin(2 * math.pi * k / seg)))
                      for k in range(seg)])
    fs = []
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            fs.append(mb.bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k])))
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        fs.append(mb.bm.faces.new(ring[::-1] if rev else ring))
    for f in fs:
        f.material_index, f.smooth = mi, True
    return fs


def spline(ctrl, n):
    return [catmull(ctrl, (len(ctrl) - 1) * i / (n - 1)) for i in range(n)]


def planar_uv(mb: MB, mi, R, flip_x=False, centre=(0.0, 0.0)):
    """UVs from (x, z) for faces with material index mi: u = (+-x)/(2R)+0.5, v = z/(2R)+0.5."""
    uv = mb.bm.loops.layers.uv.verify()
    cx, cz = centre
    for f in mb.bm.faces:
        for lp in f.loops:
            x, z = lp.vert.co.x - cx, lp.vert.co.z - cz
            lp[uv].uv = ((-x if flip_x else x) / (2 * R) + 0.5, z / (2 * R) + 0.5) if f.material_index == mi else (0.5, 0.5)


def finish(mb: MB, name, pivot=(0.0, 0.0, 0.0), bevel=None, recalc=True, segs=2):
    """mm bmesh -> metre object whose origin is `pivot` (mm). bevel: width in mm (angle-limited, hardened normals)."""
    pv = Vector(pivot)
    for v in mb.bm.verts:
        v.co = (v.co - pv) * MM
    if recalc:
        bmesh.ops.recalc_face_normals(mb.bm, faces=list(mb.bm.faces))
    bmesh.ops.remove_doubles(mb.bm, verts=list(mb.bm.verts), dist=1e-7)
    me = bpy.data.meshes.new(name)
    mb.bm.to_mesh(me)
    mb.bm.free()
    for m in mb.mats:
        me.materials.append(m)
    try:
        me.set_sharp_from_angle(angle=math.radians(40))
    except AttributeError:
        pass
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = pv * MM
    if bevel:
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width = bevel * MM
        bv.segments = segs
        bv.limit_method = "ANGLE"
        bv.angle_limit = math.radians(35)
        bv.use_clamp_overlap = True
        bv.harden_normals = True
    return o


# ---------------------------------------------------------------------------------------------- watch parts
def hand_outline(kind):
    """Right half of each blued hand (x >= 0, pointing +Z, pivot at 0,0), mirrored to a closed loop.
    Shafts are >= 1.2 mm wide everywhere except the very point."""
    if kind == "h":      # hour: fleur-de-lis tip on the inner part of the Roman ring
        half = [(0.0, 27.6), (0.75, 26.1), (0.75, 25.2), (1.6, 25.9), (2.9, 26.0), (3.4, 25.0), (3.0, 23.9),
                (2.0, 23.3), (0.85, 23.2), (0.7, 22.0), (0.7, 6.0), (1.3, 4.0), (2.6, 2.6), (2.9, 0.0), (2.4, -1.8),
                (1.3, -3.2), (0.8, -5.0), (0.0, -6.2)]
    elif kind == "m":    # minute: long, slim, pointed into the minute track
        half = [(0.0, 33.0), (0.6, 31.6), (0.65, 28.0), (0.8, 10.0), (1.1, 4.0), (2.4, 2.2), (2.6, 0.0),
                (2.1, -2.0), (0.9, -3.2), (0.9, -6.5), (0.0, -7.4)]
    else:                # centre seconds: straight 1.2 mm needle with a round counterweight
        half = [(0.0, 35.0), (0.6, 33.6), (0.6, 2.0), (1.6, 1.3), (1.8, 0.0), (1.2, -1.4), (0.6, -2.0),
                (0.6, -7.2), (1.9, -8.1), (2.5, -9.6), (2.4, -11.0), (1.6, -12.2), (0.0, -12.6)]
    return half + [(-x, z) for x, z in reversed(half[1:-1])]


HAND_Y = {"h": (-0.95, -0.5), "m": (-1.65, -1.2), "s": (-2.35, -1.9)}


def hand(mb: MB, kind):
    y0, y1 = HAND_Y[kind]
    prism2d(mb, hand_outline(kind), y0, y1)
    cyl_y(mb, 0, 0, {"h": 2.9, "m": 2.0, "s": 1.5}[kind] * 0.75, y0 - 0.15, y1, seg=20)    # pipe boss


def bow_path():
    """Stirrup bow in the XZ plane at the band's mid-depth (y 4.5), ends pivoting in the pendant collar."""
    right = [(5.4, 68.0), (7.6, 70.6), (11.6, 75.6), (14.6, 81.5), (16.4, 88.0), (16.9, 94.5), (15.9, 99.2), (12.6, 101.0), (6.0, 101.0), (0.0, 101.0)]
    ctrl = right + [(-x, z) for x, z in reversed(right[:-1])]
    return [Vector((x, 4.5, z)) for x, z in spline(ctrl, 64)]


def pendant(mb: MB, mi_silver):
    """Pendant neck, collar and fluted winding crown on top of the band (axis along Z at x 0, y 4.5)."""
    lathe(mb, [(0.0, 59.0), (4.6, 59.0), (4.6, 61.2), (3.9, 62.0), (3.6, 64.5), (4.9, 65.2), (5.3, 66.6),
               (5.3, 69.0), (4.7, 69.8), (3.0, 70.2), (0.0, 70.2)], mi_silver, seg=40, axis="Z", centre=(0, 4.5, 0))
    flutes = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        r = 3.9 if i % 2 == 0 else 3.45
        flutes.append((r * math.cos(a), r * math.sin(a)))
    # crown: fluted drum + domed cap, built along Z
    bm = mb.bm
    lo = [bm.verts.new((x, 4.5 + y, 70.2)) for x, y in flutes]
    hi = [bm.verts.new((x, 4.5 + y, 73.4)) for x, y in flutes]
    fs = [bm.faces.new((lo[i], lo[(i + 1) % 48], hi[(i + 1) % 48], hi[i])) for i in range(48)]
    fs.append(bm.faces.new(lo[::-1]))
    for f in fs:
        f.material_index, f.smooth = mi_silver, True
    lathe(mb, [(3.7, 73.4), (3.3, 74.2), (2.2, 74.7), (0.0, 74.9)], mi_silver, seg=48, axis="Z", centre=(0, 4.5, 0))
    # bow pivot bosses either side of the collar
    for s in (-1, 1):
        mb.cone(Matrix.Translation((s * 5.6, 4.5, 68.0)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), 1.7, 1.7, 1.6, mi_silver, 16)


def ear(mb: MB, mi):
    """Thumb-piece on the left of the band (seen on the RMG front photos at 9 o'clock)."""
    out = [(-61.6, -9.0), (-62.6, -7.5), (-62.9, 0.0), (-62.6, 7.5), (-61.6, 9.0)]
    prism2d(mb, out + [(-60.5, 9.0), (-60.5, -9.0)], 1.6, 10.6, mi)


def hinge_knuckles(mb: MB, mi, xs):
    for x0, x1 in xs:
        mb.cone(Matrix.Translation((x0 / 2 + x1 / 2, HINGE.y, HINGE.z)) @ Matrix.Rotation(math.pi / 2, 4, "Y"),
                1.35, 1.35, x1 - x0, mi, 20)


def pierced_annulus(mb: MB, centre, r0, r1, y0, y1, mi, na=96, nr=7, keep_spokes=(30, 150, 270)):
    """Pierced, scroll-like ring (balance-cock table): a polar grid with cells removed, extruded along Y."""
    cx, cz = centre
    bm = mb.bm
    grid = [[bm.verts.new((cx + lerp(r0, r1, j / nr) * math.sin(2 * math.pi * i / na), y1,
                           cz + lerp(r0, r1, j / nr) * math.cos(2 * math.pi * i / na))) for j in range(nr + 1)] for i in range(na)]
    faces = []
    for i in range(na):
        th = 2 * math.pi * (i + 0.5) / na
        for j in range(nr):
            rn = (j + 0.5) / nr
            spoke = any(abs(math.degrees(th) - s) < 5 or abs(math.degrees(th) - s) > 355 for s in keep_spokes)
            v = math.sin(6 * th + 5.0 * rn) * math.cos(3 * th - 3.5 * rn + 0.7)
            hole = 0 < j < nr - 1 and not spoke and v > 0.22
            if not hole:
                a, b = grid[i], grid[(i + 1) % na]
                faces.append(bm.faces.new((a[j], b[j], b[j + 1], a[j + 1])))
    ext = bmesh.ops.extrude_face_region(bm, geom=faces)
    moved = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=moved, vec=(0, y0 - y1, 0))
    for f in faces + [f for f in ext["geom"] if isinstance(f, bmesh.types.BMFace)]:
        f.material_index, f.smooth = mi, True


def wheel(mb: MB, r, teeth, mi, y0, y1, crossings=4, pointed=False):
    """Train wheel around its own centre: toothed rim, crossings (spokes), hub and arbor."""
    outer = gear_outline(r, teeth, pointed=pointed)
    rim_w = max(1.2, r * 0.13)
    root = min(math.hypot(x, z) for x, z in outer)
    ri = root - rim_w
    inner = [(ri * math.sin(math.atan2(x, z)), ri * math.cos(math.atan2(x, z))) for x, z in outer]
    annulus2d(mb, outer, inner, y0, y1, mi)
    for k in range(crossings):
        a = 2 * math.pi * k / crossings + 0.4
        bar2d(mb, (0.0, 0.0), ((ri + 0.3) * math.sin(a), (ri + 0.3) * math.cos(a)), max(1.2, r * 0.12), y0, y1, mi)
    cyl_y(mb, 0, 0, max(1.6, r * 0.2), y0 - 0.3, y1 + 0.3, mi, 20)
    cyl_y(mb, 0, 0, 0.7, PLATE_Y, y1 + 1.2, mi, 12)


def balance(mb: MB, mi_rim, mi_arm):
    """The large H4 balance (centre at its own origin): steel rim with timing studs, three arms, hub, staff."""
    annulus2d(mb, circle(22.0, 96), circle(20.0, 96), 15.0, 16.6, mi_rim)
    for k in range(3):
        a = 2 * math.pi * k / 3
        bar2d(mb, (0.0, 0.0), (20.3 * math.sin(a), 20.3 * math.cos(a)), 1.8, 15.2, 16.4, mi_arm)
        # timing studs on the rim between the arms
        b = a + math.pi / 3
        cyl_y(mb, 21.0 * math.sin(b), 21.0 * math.cos(b), 1.1, 14.7, 16.9, mi_rim, 12)
    cyl_y(mb, 0, 0, 3.0, 14.6, 17.0, mi_arm, 24)
    cyl_y(mb, 0, 0, 0.7, PLATE_Y, 19.0, mi_rim, 12)
