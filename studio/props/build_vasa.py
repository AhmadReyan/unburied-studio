"""Episode 3 props: the Vasa (variants `sails`, `wreck`, `museum`, `xray`), a diving bell and a bronze cannon.

  blender -b --python studio/props/build_vasa.py

The ship's pivot is at the waterline centre so `tilt` rolls it and `sink` lowers it believably. Length ~6 m in
scene units (real Vasa is 69 m; sets are built to this toy scale so characters read next to it).

The hull is a lofted bmesh surface (props/vasa_geom.py): a midship section with marked tumblehome, swept along
a sheer line that rises to the quarterdeck aft and the forecastle forward, fine run under the counter and a
bluff bow on a curved stem. On it: three dark wales, two gun-port rows with raised lids, a railed waist, a
stepped two-storey sterncastle with quarter galleries, a dark transom carrying a gilded frame, two rows of
carved figures, large corner figures and the crowned royal arms, and a beakhead with a lion figurehead.

Interface kept for scripts/build_scene.py, xray_shot.py and xray_test.py: every object is named
`vasa__<variant>_<part>`; `_hull`, `_hull_lower` (keel/stem/rudder), `_bow` (beakhead), `_sterncastle`,
`_transom` exist in every variant; exterior gun-port parts contain `_port` / `_gun` (removed for the x-ray
variant, which adds its own 64 guns); transom face at x = -2.92..-3.0, deck at z ~1.1 amidships.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent / "scripts"))
sys.path.insert(0, str(OUT))
from cinema_3d import make_xray_shell_material  # noqa: E402
from vasa_geom import (MB, TMAX, COUNTER_Z, X_TRANSOM, basis, hb_at, frame_at, mirror, section_at_z,  # noqa: E402
                       surf, t_for_zm, top_at, trs, u_for_x, lerp)

NU, NT = 44, 24                      # hull loft resolution (stations x girth samples)
MASTS = ((1.6, 4.2), (0.1, 5.2), (-1.5, 3.6))   # (x, height above the deck at z 1.1)
DECK_Z = 1.1


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, rgb, rough=0.6, metal=0.0, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    return m


def box(name, loc, size, m, bevel=0.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments = bevel, 3
    o.data.materials.append(m)
    return o


def cyl(name, loc, r, h, m, rot=(0, 0, 0), verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def u_samples(n):
    return [0.5 - 0.5 * math.cos(math.pi * i / (n - 1)) for i in range(n)]   # denser at bow and stern


def hull_top(x):
    """Bulwark top point (starboard) at x."""
    return surf(u_for_x(x, TMAX), TMAX)


# ----------------------------------------------------------------------------------------------- hull shell
def hull_shell(prefix, wood, dark):
    """The lofted planking: open-topped (hollow for the x-ray variant), dark below the waterline."""
    mb = MB(wood, dark)
    ts = [TMAX * j / (NT - 1) for j in range(NT)]
    rows = []
    for u in u_samples(NU):
        stb = [surf(u, t) for t in ts]
        rows.append([mirror(p) for p in reversed(stb)] + stb)
    vs = mb.grid(rows)
    for f in mb.bm.faces:
        f.material_index = 1 if f.calc_center_median().z < -0.06 else 0
    for ring, outward in ((vs[0], -1), (vs[-1], 1)):      # transom-side cap below the board, stem cap
        f = mb.bm.faces.new(ring)
        f.normal_update()
        if f.normal.x * outward < 0:
            f.normal_flip()
        f.smooth = False
    o = mb.obj(f"{prefix}_hull", recalc=False)
    return o


def deck(prefix, dark):
    """Weather deck following the sheer, just inside the bulwarks (z 1.1 amidships)."""
    mb = MB(dark)
    td = t_for_zm(DECK_Z)
    rows = []
    for u in u_samples(NU):
        p = surf(u, td)
        y = max(p.y - 0.02, 0.0)
        rows.append([Vector((p.x, -y, p.z)), Vector((p.x, y, p.z))])
    mb.grid(rows, smooth=False)
    return mb.obj(f"{prefix}_deck")


def iso_strip(mb, t, u0, u1, out, inn, below, above, mi=0, n=40):
    """A raised strake following the girth line t (both sides): offsets along the outward normal / up."""
    for side in (1, -1):
        rows = []
        for i in range(n):
            u = lerp(u0, u1, i / (n - 1))
            p, _tan, nrm, up = frame_at(u, t)
            pts = [p - nrm * inn - up * below, p + nrm * out - up * below, p + nrm * out + up * above,
                   p - nrm * inn + up * above]
            rows.append([mirror(q) for q in pts] if side < 0 else pts)
        mb.grid(rows, mi=mi, smooth=False, flip=side < 0)


def wales(prefix, dark):
    """Three dark wales (raised horizontal strakes) between and below the gun-port rows."""
    mb = MB(dark)
    for zm in (0.02, 0.49, 0.98):
        iso_strip(mb, t_for_zm(zm), 0.01, 0.985, 0.022, 0.004, 0.028, 0.028)
    return mb.obj(f"{prefix}_wales", recalc=False)


def keel(prefix, dark):
    """Keel, curved stem, raked sternpost and rudder (named _hull_lower for scripts/xray_test.py)."""
    mb = MB(dark)
    us = [i / 30 for i in range(31)]
    for a, b in zip(us, us[1:]):
        mb.beam(surf(a, 0) + Vector((0, 0, -0.04)), surf(b, 0) + Vector((0, 0, -0.04)), 0.07, 0.1)
    ts = [TMAX * i / 16 for i in range(17)]
    stem = [surf(1, t) + Vector((0.035, 0, 0)) for t in ts] + [Vector((3.42, 0, 1.66))]
    for a, b in zip(stem, stem[1:]):
        mb.beam(a, b, 0.08, 0.07, roll=(0, 1, 0))
    tc = t_for_zm(COUNTER_Z + 0.08)
    post = [surf(0, TMAX * i / 16) for i in range(17) if TMAX * i / 16 <= tc]
    for a, b in zip(post, post[1:]):
        mb.beam(a - Vector((0.03, 0, 0)), b - Vector((0.03, 0, 0)), 0.08, 0.07, roll=(0, 1, 0))
    lo, hi = surf(0, 0), surf(0, tc)
    mb.beam(lo + Vector((-0.1, 0, 0.06)), hi + Vector((-0.1, 0, -0.04)), 0.05, 0.13)   # rudder blade
    return mb.obj(f"{prefix}_hull_lower")


# ----------------------------------------------------------------------------------------------- stern
def tier_sections():
    """Two stepped storeys of the sterncastle: rings (port-bottom, stb-bottom, stb-top, port-top)."""
    t1, t2 = [], []
    for i in range(6):
        x = lerp(-2.93, -1.75, i / 5)
        p = hull_top(x)
        yb, zb = p.y - 0.004, p.z - 0.03
        yt = yb - 0.05
        t1.append((x, yb, zb, yt, 1.98))
    for i in range(4):
        x = lerp(-2.93, -2.30, i / 3)
        yb = hull_top(x).y - 0.064
        t2.append((x, yb, 1.97, yb - 0.045, 2.30))
    return t1, t2


def ring4(x, yb, zb, yt, zt):
    return [Vector((x, -yb, zb)), Vector((x, yb, zb)), Vector((x, yt, zt)), Vector((x, -yt, zt))]


def transom_outline():
    """Starboard outline (y, z) of the stern face, counter -> crown, z strictly increasing."""
    pts = [(0.0, COUNTER_Z)]
    for i in range(40):
        p = surf(0, TMAX * i / 39)
        if p.z > COUNTER_Z + 0.01:
            pts.append((p.y, p.z))
    t1, t2 = tier_sections()
    pts += [(t1[0][1], t1[0][2] + 0.02), (t1[0][3], t1[0][4]), (t2[0][1], t2[0][2] + 0.02), (t2[0][3], t2[0][4])]
    yt = t2[0][3]
    for k in range(1, 9):
        a = math.radians(k * 10)
        pts.append((yt * math.cos(a), 2.30 + 0.22 * math.sin(a)))
    out = []
    for y, z in pts:
        if not out or z > out[-1][1] + 1e-3:
            out.append((y, z))
    return out


def w_at(outline, z):
    for (y0, z0), (y1, z1) in zip(outline, outline[1:]):
        if z0 <= z <= z1:
            return lerp(y0, y1, (z - z0) / (z1 - z0))
    return outline[-1][0] if z > outline[-1][1] else outline[0][0]


def sterncastle(prefix, wood, dark):
    t1, t2 = tier_sections()
    objs = []
    for name, tier in (("sterncastle", t1), ("sterncastle2", t2)):
        mb = MB(wood)
        mb.prism([ring4(*s) for s in tier])
        objs.append(mb.obj(f"{prefix}_{name}"))
    # doors in the quarterdeck bulkhead
    mb = MB(dark)
    for y in (-0.25, 0.25):
        mb.box(trs((-1.745, y, 1.62), scale=(0.02, 0.16, 0.3)))
    objs.append(mb.obj(f"{prefix}_sterndoors"))
    return objs


def quarter_galleries(prefix, wood, dark, gold, wreck):
    """The enclosed balconies on the stern quarters, domed on top (a Vasa signature from the side)."""
    mb = MB(wood, dark, gold)
    for s in (-1, 1):
        y0 = hull_top(-2.62).y
        yc = s * (y0 + 0.06)
        mb.box(trs((-2.62, yc, 1.56), scale=(0.52, 0.17, 0.68)), 0)
        mb.box(trs((-2.62, yc, 1.21), scale=(0.56, 0.2, 0.05)), 2)
        mb.box(trs((-2.62, yc, 1.91), scale=(0.56, 0.2, 0.05)), 2)
        mb.sphere(trs((-2.62, yc, 1.95), scale=(0.27, 0.1, 0.14)), 1.0, 2)           # dome
        mb.cone(trs((-2.62, yc, 1.08), rot=(math.pi, 0, 0)), 0.09, 0.0, 0.22, 2)    # pendant finial
        for k, x in enumerate((-2.8, -2.62, -2.44)):
            mb.box(trs((x, yc + s * 0.086, 1.6), scale=(0.1, 0.012, 0.2)), 1)       # windows
            if k < 2:
                mb.box(trs((x + 0.09, yc + s * 0.09, 1.56), scale=(0.03, 0.02, 0.6)), 2)
    return mb.obj(f"{prefix}_qgallery")


def figure(mb, m0, h, w, rng, mi=0, raise_arm=None, hat=None):
    """A carved standing figure (plinth, robe, torso, head, one arm), z up in m0, depth along local X."""
    m = m0 @ Matrix.Diagonal((0.7, 1, 1, 1))
    mb.box(m @ trs((0, 0, 0.02), scale=(0.5 * w, 0.95 * w, 0.04)), mi)
    z0 = 0.04
    mb.cone(m @ Matrix.Translation((0, 0, z0 + 0.24 * h)), 0.45 * w, 0.27 * w, 0.48 * h, mi)
    mb.cone(m @ Matrix.Translation((0, 0, z0 + 0.62 * h)), 0.27 * w, 0.42 * w, 0.28 * h, mi)
    hr = min(0.085 * h, 0.06 * h + 0.12 * w)
    hz = z0 + 0.76 * h + hr * 0.9
    mb.sphere(m @ Matrix.Translation((0, 0, hz)), hr, mi, 8, 6)
    if raise_arm is None:
        raise_arm = rng.random() < 0.5
    s = rng.choice((-1, 1))
    sh = Vector((0, s * 0.36 * w, z0 + 0.72 * h))
    hand = Vector((0, s * 0.6 * w, z0 + 1.0 * h)) if raise_arm else Vector((0, s * 0.5 * w, z0 + 0.42 * h))
    mb.beam(m @ sh, m @ hand, 0.18 * w, 0.18 * w, mi)
    mb.beam(m @ Vector((0, -s * 0.36 * w, z0 + 0.72 * h)), m @ Vector((0, -s * 0.3 * w, z0 + 0.5 * h)),
            0.18 * w, 0.18 * w, mi)
    if hat if hat is not None else rng.random() < 0.4:
        mb.cone(m @ Matrix.Translation((0, 0, hz + hr * 0.9)), hr * 1.05, hr * 0.25, hr * 1.1, mi)


STERN_ROWS = ((0.925, (-0.3, -0.1, 0.1, 0.3), (0.58, 0.5, 0.5, 0.58)),          # (base z, figure y's, heights)
              (1.625, (-0.32, -0.17, 0.0, 0.17, 0.32), (0.5, 0.44, 0.56, 0.44, 0.5)))
STERN_WINDOWS = [(y, 1.24, 0.028, 0.13) for y in (-0.2, 0.0, 0.2)]   # tall great-cabin lights


def transom(prefix, wood, dark, gold, wreck):
    """Stern face: wood board, gilded frame/ledges/arms (`_transom`), carved figures and cabin windows."""
    ol = transom_outline()
    objs = []
    poly = [(y, z) for y, z in ol] + [(-y, z) for y, z in reversed(ol) if y > 1e-4]
    mb = MB(wood)
    mb.prism([[Vector((x, y, z)) for y, z in poly] for x in (-2.958, -2.932)])
    objs.append(mb.obj(f"{prefix}_transomboard"))

    fr = MB(dark if wreck else gold)
    xf = -2.972
    for sgn in (1, -1):
        for (y0, z0), (y1, z1) in zip(ol, ol[1:]):
            fr.beam((xf, sgn * y0, z0), (xf, sgn * y1, z1), 0.05, 0.035, roll=(1, 0, 0))
    for z in (0.9, 1.6, 2.24):
        w = w_at(ol, z)
        fr.beam((xf - 0.01, -w, z), (xf - 0.01, w, z), 0.055, 0.06, roll=(1, 0, 0))
    # counter: a long scrolled cartouche under the lower row
    wc = w_at(ol, 0.68) * 0.8
    fr.beam((xf, -wc, 0.68), (xf, wc, 0.68), 0.13, 0.03, roll=(1, 0, 0))
    for y in (-wc, wc):
        fr.sphere(trs((xf - 0.01, y, 0.68), scale=(0.5, 1, 1)), 0.08)
    for y in (-0.22, 0.0, 0.22):
        fr.sphere(trs((xf - 0.03, y, 0.68), scale=(0.5, 1.3, 1)), 0.06)
    if not wreck:
        # crowned royal arms held by two lions on the crown of the stern
        fr.sphere(trs((-2.99, 0, 2.37), scale=(0.3, 0.85, 1.0)), 0.19)
        fr.cone(trs((-2.99, 0, 2.6)), 0.08, 0.12, 0.09)
        for y in (-0.07, 0, 0.07):
            fr.sphere(trs((-2.99, y, 2.67)), 0.025)
        for s in (-1, 1):
            fr.sphere(trs((-3.0, s * 0.27, 2.33), rot=(s * 0.35, 0, 0), scale=(0.5, 0.75, 1.15)), 0.1)
            fr.sphere(trs((-3.02, s * 0.25, 2.47), scale=(0.8, 1, 1)), 0.06)
            fr.sphere(trs((-3.0, s * 0.26, 2.47), scale=(0.6, 1.25, 1.2)), 0.07)   # mane
    # carved niches: a round arch over every figure, and gilded frames round the cabin windows
    for zb, ys, _hs in STERN_ROWS:
        for y in ys:
            c = Vector((xf, y, zb + 0.5))
            pts = [c + Vector((0, 0.062 * math.cos(math.pi * k / 6), 0.062 * math.sin(math.pi * k / 6))) for k in range(7)]
            for a, b in zip(pts, pts[1:]):
                fr.beam(a, b, 0.022, 0.03, roll=(1, 0, 0))
            fr.beam(pts[0], pts[0] - Vector((0, 0, 0.42)), 0.018, 0.025, roll=(1, 0, 0))
            fr.beam(pts[-1], pts[-1] - Vector((0, 0, 0.42)), 0.018, 0.025, roll=(1, 0, 0))
    for y, z, hw, hh in STERN_WINDOWS:
        q = [Vector((xf, y - hw, z - hh)), Vector((xf, y + hw, z - hh)), Vector((xf, y + hw, z + hh)),
             Vector((xf, y - hw, z + hh))]
        for a, b in zip(q, q[1:] + q[:1]):
            fr.beam(a, b, 0.02, 0.025, roll=(1, 0, 0))
    o = fr.obj(f"{prefix}_transom")
    objs.append(o)

    # great-cabin windows between the figures
    win = MB(dark)
    for y, z, hw, hh in STERN_WINDOWS:
        win.box(trs((-2.965, y, z), scale=(0.02, 2 * hw, 2 * hh)))
        win.box(trs((-2.968, y, z), scale=(0.022, 0.012, 2 * hh)))
    objs.append(win.obj(f"{prefix}_sternwin"))

    if wreck:
        return objs
    rng = random.Random(1628)
    for row, (zb, ys, hs) in enumerate(STERN_ROWS):
        st = MB(gold)
        for y, h in zip(ys, hs):
            m0 = trs((-3.0, y, zb), rot=(rng.uniform(-0.12, 0.12), 0, rng.uniform(-0.15, 0.15)))
            figure(st, m0, h * rng.uniform(0.95, 1.03), rng.uniform(0.12, 0.155), rng, raise_arm=(row + int(y * 10)) % 2 == 0)
        objs.append(st.obj(f"{prefix}_statues{row}"))
    cf = MB(gold)
    for s in (-1, 1):
        w = w_at(ol, 1.3)
        figure(cf, trs((-3.0, s * (w - 0.03), 0.925), rot=(-s * 0.1, 0, 0)), 1.12, 0.19, rng, raise_arm=True, hat=False)
        figure(cf, trs((-2.62, s * (hull_top(-2.62).y + 0.17), 1.935), rot=(-s * 0.08, 0, math.pi / 2)), 0.42, 0.16,
               rng, raise_arm=True, hat=False)
    objs.append(cf.obj(f"{prefix}_cornerfigs"))
    sf = MB(gold)
    for s in (-1, 1):
        for x in (-2.2, -2.0, -1.84):
            y = hull_top(x).y - 0.03
            figure(sf, trs((x, s * y, 1.47), rot=(0, 0, math.pi / 2)), 0.36, 0.12, rng)
    objs.append(sf.obj(f"{prefix}_sidefigs"))
    return objs


def stern_gilt(prefix, gold, dark, wreck):
    """Gilded mouldings along the sterncastle storeys."""
    t1, t2 = tier_sections()
    mb = MB(dark if wreck else gold)
    for tier, zs in ((t1, (1.75, 1.97)), (t2, (2.29,))):
        for z in zs:
            for s in (-1, 1):
                pts = []
                for x, yb, zb, yt, zt in tier:
                    y = lerp(yb, yt, (z - zb) / (zt - zb)) + 0.012
                    pts.append(Vector((x, s * y, z)))
                for a, b in zip(pts, pts[1:]):
                    mb.beam(a, b, 0.035, 0.03, roll=(0, s, 0))
    return mb.obj(f"{prefix}_sterngilt")


# ----------------------------------------------------------------------------------------------- bow
def beakhead(prefix, wood, dark, gold, wreck):
    objs = []
    mb = MB(wood)
    secs = [(3.18, 0.17, 0.60, 1.40), (3.55, 0.11, 0.80, 1.22), (3.85, 0.065, 0.92, 1.12), (4.02, 0.03, 0.98, 1.07)]
    mb.prism([ring4(x, hw, zb, hw, zt) for x, hw, zb, zt in secs])
    objs.append(mb.obj(f"{prefix}_bow"))
    hr = MB(dark)
    for s in (-1, 1):
        for p0, c, p1 in (((3.0, 0.44, 1.44), (3.6, 0.22, 1.38), (3.98, 0.035, 1.08)),
                          ((3.05, 0.40, 1.22), (3.55, 0.19, 1.16), (3.92, 0.04, 1.0))):
            pts = []
            for i in range(9):
                f = i / 8
                q = [lerp(lerp(p0[k], c[k], f), lerp(c[k], p1[k], f), f) for k in range(3)]
                pts.append(Vector((q[0], s * q[1], q[2])))
            for a, b in zip(pts, pts[1:]):
                hr.beam(a, b, 0.03)
        for x in (3.35, 3.65):   # head timbers
            f = (x - 3.0) / 0.98
            hr.beam((x, s * lerp(0.4, 0.04, f), 0.85 + 0.1 * f), (x, s * lerp(0.42, 0.06, f), 1.36 - 0.2 * f), 0.025)
    objs.append(hr.obj(f"{prefix}_headrail"))
    if not wreck:
        ln = MB(gold)
        ln.sphere(trs((4.03, 0, 1.13), rot=(0, -0.5, 0), scale=(1.0, 0.38, 0.42)), 0.2)      # leaping body
        ln.sphere(trs((4.19, 0, 1.26), scale=(0.75, 1.0, 1.05)), 0.1)                         # mane
        ln.sphere(trs((4.23, 0, 1.25)), 0.06)                                                 # face
        ln.cone(trs((4.2, 0, 1.37)), 0.06, 0.08, 0.07)                                        # crown
        for s in (-1, 1):
            ln.beam((4.12, s * 0.05, 1.16), (4.25, s * 0.06, 1.1), 0.035)                     # forepaws
        for s in (-1, 1):   # gilded trailboard along the beakhead
            ln.beam((3.3, s * 0.155, 1.05), (3.95, s * 0.045, 1.02), 0.05, 0.012, roll=(0, s, 0))
        objs.append(ln.obj(f"{prefix}_lion"))
    return objs


# ----------------------------------------------------------------------------------------------- guns, rail
def gun_ports(prefix, wood, dark, gold, wreck):
    """Two continuous rows of 12 ports a side, lids raised (lion mask on each) and bronze muzzles run out."""
    ports, lids, masks, guns = MB(dark), MB(wood), MB(gold), MB(gold)
    b = math.radians(32)
    for zm in (0.25, 0.75):
        t = t_for_zm(zm)
        for i in range(12):
            x = -2.2 + i * 0.4
            p, tan, n, up = frame_at(u_for_x(x, t), t)
            for side in (1, -1):
                f = (lambda v: v) if side > 0 else mirror
                P, T, N, U = f(p), f(tan), f(n), f(up)
                ports.box(basis(P + N * 0.008, T, U, N, (0.15, 0.14, 0.03)))
                if wreck:
                    continue
                hinge = P + U * 0.075 + N * 0.022
                d = N * math.cos(b) + U * math.sin(b)
                lids.box(basis(hinge + d * 0.075, T, d, T.cross(d), (0.17, 0.15, 0.018)))
                face = -N * math.sin(b) + U * math.cos(b)
                masks.sphere(basis(hinge + d * 0.08 + face * 0.012, T, d, face, (1, 1, 0.45)), 0.04, 0, 8, 5)
                guns.rod(P - N * 0.06, P + N * 0.11, 0.032)
    objs = [ports.obj(f"{prefix}_ports")]
    if not wreck:
        objs += [lids.obj(f"{prefix}_portlids"), masks.obj(f"{prefix}_portlions"), guns.obj(f"{prefix}_guns")]
    return objs


def rails(prefix, dark):
    """Cap rail on the bulwarks, open railing (stanchions + top rail) along the waist and on the stern decks."""
    mb = MB(dark)
    u0 = u_for_x(-1.74, TMAX)
    iso_strip(mb, TMAX, u0, 0.995, 0.025, 0.03, 0.0, 0.035, n=36)

    def railing(pts, hgt=0.15):
        for s in (-1, 1):
            q = [Vector((p.x, s * p.y, p.z)) for p in pts]
            for p in q:
                mb.beam(p, p + Vector((0, 0, hgt)), 0.022)
            for a, b2 in zip(q, q[1:]):
                mb.beam(a + Vector((0, 0, hgt)), b2 + Vector((0, 0, hgt)), 0.03, 0.025)

    n = 22
    railing([hull_top(lerp(-1.7, 3.15, i / (n - 1))) + Vector((0, 0, 0.035)) for i in range(n)])
    t1, t2 = tier_sections()
    railing([Vector((x, yt - 0.01, zt)) for x, yb, zb, yt, zt in t1 if x >= -2.31] + [Vector((-1.76, 0.0, 1.98))])
    railing([Vector((x, yt - 0.01, zt)) for x, yb, zb, yt, zt in t2], 0.12)
    return mb.obj(f"{prefix}_rail")


def hull(prefix, wood, dark, gold, wreck=False):
    """Hull along X (bow at +X), waterline at Z=0; transom at x ~ -2.95 facing -X."""
    objs = [hull_shell(prefix, wood, dark), deck(prefix, dark), wales(prefix, dark), keel(prefix, dark)]
    objs += sterncastle(prefix, wood, dark)
    objs.append(quarter_galleries(prefix, wood, dark, gold, wreck))
    objs += transom(prefix, wood, dark, gold, wreck)
    objs.append(stern_gilt(prefix, gold, dark, wreck))
    objs += beakhead(prefix, wood, dark, gold, wreck)
    objs += gun_ports(prefix, wood, dark, gold, wreck)
    objs.append(rails(prefix, dark))
    return objs


# ----------------------------------------------------------------------------------------------- rig
def sail(name, center, w_top, w_bot, sh, brace, bulge, canvas, nx=7, nz=5):
    mb = MB(canvas)
    r = Matrix.Rotation(brace, 4, "Z")
    rows = []
    for j in range(nz):
        fz = j / (nz - 1)
        z = sh / 2 - fz * sh
        w = lerp(w_top, w_bot, fz)
        row = []
        for i in range(nx):
            fy = i / (nx - 1) * 2 - 1
            x = bulge * (1 - fy * fy) * (0.45 + 0.55 * math.sin(math.pi * min(1.0, fz * 0.9 + 0.1)))
            zz = z + (0.06 * sh * (fy * fy) if j == nz - 1 else 0.0)      # curved foot
            row.append(Vector(center) + (r @ Vector((x, fy * w / 2, zz))))
        rows.append(row)
    mb.grid(rows)
    return mb.obj(name, recalc=False)


def lateen(name, a, b, c, bulge, canvas, n=7):
    mb = MB(canvas)
    rows = []
    for j in range(n):
        r = j / (n - 1)
        row = []
        for i in range(n):
            s = i / (n - 1)
            p = (a.lerp(b, s)).lerp(c, r * (1 - 0.0))
            p = p + Vector((0, bulge * math.sin(math.pi * s) * math.sin(math.pi * min(r, 0.999)) , 0))
            row.append(p)
        rows.append(row)
    mb.grid(rows)
    return mb.obj(name, recalc=False)


def masts(prefix, dark, canvas, with_sails=True, rigging=True, broken=False):
    objs = []
    for i, (x, h) in enumerate(MASTS):
        mb = MB(dark)
        hh = h * (0.5, 0.42, 0.6)[i] if broken else h
        lean = (0.06, -0.08, 0.1)[i] if broken else 0.0
        mb.cone(trs((x, 0, DECK_Z + hh / 2), rot=(lean, 0, 0)), 0.075, 0.045 if not broken else 0.06, hh, seg=10)
        if not broken:
            zt = DECK_Z + h * 0.62
            mb.cone(trs((x, 0, zt)), 0.2, 0.22, 0.06, seg=14)                    # fighting top
            mb.cone(trs((x, 0, DECK_Z + h * 0.9)), 0.1, 0.1, 0.03, seg=10)       # topmast crosstrees
        objs.append(mb.obj(f"{prefix}_mast{i}"))
        if with_sails:
            specs = ((0.45, 2.0, 1.3, math.radians(28)), (0.78, 1.5, 1.0, math.radians(32)))
            if i == 2:
                specs = specs[1:]
            for k, (zf, w, sh, br) in enumerate(specs):
                z = DECK_Z + h * zf
                r = Matrix.Rotation(br, 3, "Z")
                ya = r @ Vector((0, (w + 0.3) / 2, 0))
                yc = Vector((x + 0.03, 0, z + sh / 2 + 0.03))
                ym = MB(dark)
                ym.rod(yc - ya, yc + ya, 0.03)
                objs.append(ym.obj(f"{prefix}_yard{i}{k}"))
                objs.append(sail(f"{prefix}_sail{i}{k}", (x + 0.06, 0, z), w * 0.86, w, sh, br, 0.16, canvas))
            if i == 2:   # lateen mizzen
                a, b = Vector((x + 0.8, 0.0, 2.3)), Vector((-2.75, 0.0, 4.35))
                ym = MB(dark)
                ym.rod(a, b, 0.025)
                objs.append(ym.obj(f"{prefix}_yard2lat"))
                objs.append(lateen(f"{prefix}_sail2lat", a + Vector((0, 0.03, -0.03)), b + Vector((0, 0.03, -0.03)),
                                   Vector((-2.2, 0.03, 2.55)), 0.18, canvas))
    bs = MB(dark)
    bs.rod((2.95, 0, 1.09), (4.65, 0, 1.71), 0.045)
    objs.append(bs.obj(f"{prefix}_bowsprit"))
    if rigging and not broken:
        objs.append(rig_lines(prefix, dark))
    if with_sails:
        fm = MB(mat(f"{prefix}_flagmat", (0.1, 0.35, 0.8)), mat(f"{prefix}_flagcross", (0.95, 0.8, 0.1)))
        top = DECK_Z + MASTS[1][1]
        fm.rod((0.1, 0, top - 0.05), (0.1, 0, top + 0.6), 0.015)
        fm.box(trs((0.1 + 0.42, 0, top + 0.33), scale=(0.8, 0.02, 0.48)), 0)
        fm.box(trs((0.1 + 0.42, 0, top + 0.33), scale=(0.81, 0.025, 0.09)), 1)
        fm.box(trs((0.1 + 0.32, 0, top + 0.33), scale=(0.09, 0.025, 0.49)), 1)
        objs.append(fm.obj(f"{prefix}_flag"))
    return objs


def rig_lines(prefix, dark):
    """Shrouds with ratlines to channels on the hull side, plus fore-and-aft stays."""
    mb = MB(dark)
    for x, h in MASTS:
        ztop = DECK_Z + h * 0.62
        for s in (-1, 1):
            anchors = []
            for k in range(4):
                xa = x - 0.05 - k * 0.15
                p = hull_top(xa)
                anchors.append(Vector((xa, s * (p.y + 0.09), p.z - 0.08)))
            mb.beam(anchors[0] + Vector((0.08, 0, 0)), anchors[-1] - Vector((0.08, 0, 0)), 0.03, 0.03)   # channel
            head = Vector((x, s * 0.07, ztop))
            for a in anchors:
                mb.beam(a, head, 0.012)
            z = anchors[0].z + 0.22
            while z < ztop - 0.35:
                q = [a.lerp(head, (z - a.z) / (head.z - a.z)) for a in (anchors[0], anchors[-1])]
                mb.beam(q[0], q[1], 0.008)
                z += 0.2
            mb.beam(Vector((x, s * 0.05, DECK_Z + h * 0.9)), Vector((x - 0.35, s * 0.18, ztop + 0.03)), 0.01)
    f, m, z = MASTS
    stays = [((m[0], DECK_Z + m[1] * 0.62), (f[0] + 0.1, 1.35)), ((f[0], DECK_Z + f[1] * 0.62), (4.25, 1.57)),
             ((z[0], DECK_Z + z[1] * 0.62), (m[0] - 0.1, 1.25)), ((m[0], DECK_Z + m[1]), (f[0], DECK_Z + f[1] * 0.92)),
             ((f[0], DECK_Z + f[1]), (4.6, 1.7)), ((z[0], DECK_Z + z[1]), (m[0], DECK_Z + m[1] * 0.75))]
    for (x0, z0), (x1, z1) in stays:
        mb.beam((x0, 0, z0), (x1, 0, z1), 0.012)
    return mb.obj(f"{prefix}_rigging")


# ----------------------------------------------------------------------------------------------- variants
def build_vasa():
    reset()
    wood = mat("VasaWood", (0.30, 0.17, 0.08), 0.65)
    dark = mat("VasaDark", (0.16, 0.10, 0.06), 0.7)
    gold = mat("VasaGold", (0.85, 0.65, 0.25), 0.35, 0.9)
    canvas = mat("VasaSail", (0.88, 0.84, 0.72), 0.85)
    hull("vasa__sails", wood, dark, gold)
    masts("vasa__sails", dark, canvas, with_sails=True)
    wwood = mat("WreckWood", (0.12, 0.10, 0.08), 0.95)
    wdark = mat("WreckDark", (0.06, 0.05, 0.04), 0.95)
    hull("vasa__wreck", wwood, wdark, wdark, wreck=True)
    masts("vasa__wreck", wdark, canvas, with_sails=False, rigging=False, broken=True)
    # the museum variant: cleaned-up dark wood, no sails, on a cradle
    mwood = mat("MuseumWood", (0.22, 0.16, 0.11), 0.75)
    mdark = mat("MuseumDark", (0.09, 0.07, 0.05), 0.8)
    hull("vasa__museum", mwood, mdark, mat("MuseumGold", (0.45, 0.36, 0.2), 0.6, 0.4))
    masts("vasa__museum", mdark, canvas, with_sails=False)
    cradle = mat("Cradle", (0.5, 0.5, 0.52), 0.5, 0.6)
    for i, x in enumerate((-1.6, 0.2, 2.0)):
        box(f"vasa__museum_cradle{i}", (x, 0, -0.95), (0.3, 2.4, 0.2), cradle, bevel=0.02)
        mb = MB(cradle)
        for s in (-1, 1):
            y = hb_at(x, -0.3)
            mb.beam((x, s * 1.0, -0.86), (x, s * (y + 0.03), -0.3), 0.12, 0.08)
        mb.obj(f"vasa__museum_cradle{i}post")
    build_xray_variant(gold, canvas)
    report()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "vasa.blend"))
    print("PROP_OK vasa")


def report():
    dg = bpy.context.evaluated_depsgraph_get()
    for v in ("sails", "wreck", "museum", "xray"):
        obs = [o for o in bpy.data.objects if o.name.startswith(f"vasa__{v}_")]
        faces = sum(len(o.evaluated_get(dg).data.polygons) for o in obs if o.type == "MESH")
        lo = [min((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box) for k in range(3)]
        hi = [max((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box) for k in range(3)]
        print(f"VASA {v}: {len(obs)} objects, {faces} faces, bbox {[round(a, 2) for a in lo]} .. {[round(a, 2) for a in hi]}")
    for z in (0.25, 0.75):
        print(f"VASA half-breadth z={z}:", [round(hb_at(x, z), 3) for x in (-2.25, -1.5, 0.0, 1.5, 2.25)])


def xray_shell(name, rgb):
    """Wood that turns to glass: cinema_3d's x-ray shell (animatable `XRayMix` value node), tuned to read as wood."""
    m = make_xray_shell_material(name, solid_color=rgb, xray_tint=(0.55, 0.88, 1.0))
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Metallic"].default_value = 0.0
            n.inputs["Roughness"].default_value = 0.68
    return m


def hull_slab(name, z, inset, m):
    """A deck slab cut to the hull's own section at height z (so it never pokes through the planking)."""
    sec = [(x, y - inset) for x, y in section_at_z(z, 60) if y - inset > 0.05]
    ring = [(x, y) for x, y in sec] + [(x, -y) for x, y in reversed(sec)]
    mb = MB(m)
    mb.prism([[Vector((x, y, zz)) for x, y in ring] for zz in (z - 0.02, z + 0.02)])
    return mb.obj(name)


def build_xray_variant(gold, canvas):
    """`vasa__xray`: the `sails` ship with a glass-able hull plus what is inside it.

    Hull, stern castle, decks and rails use the x-ray shell (XRayMix 0 = wood, 1 = glass; keyed by
    scripts/xray_shot.apply_xray). Inside: the lower and upper gun deck slabs right under the two gun rows
    (gun axes z 0.25 / 0.75), 64 bronze guns (16 per row per side, muzzles just through the hull side) with a
    little emission so they glow through the glass, and a thin layer of ballast stones along the keel.
    """
    p = "vasa__xray"
    shell = xray_shell("VasaXRayWood", (0.42, 0.25, 0.12))
    shell_dark = xray_shell("VasaXRayDark", (0.24, 0.15, 0.08))
    dark = mat("VasaXRayMast", (0.16, 0.10, 0.06), 0.7)
    objs = hull(p, shell, shell_dark, gold)
    for o in [o for o in objs if "_port" in o.name or "_gun" in o.name]:
        bpy.data.objects.remove(o, do_unlink=True)  # the 12-per-row exterior set is replaced by the real 64 below
    masts(p, dark, canvas, with_sails=True)
    # interior: gun decks (top surface just under each gun row), cut to the hull section
    deck_mat = mat("VasaXRayDeck", (0.62, 0.42, 0.22), 0.6, emit=((0.62, 0.40, 0.18), 0.35))
    for name, z in (("lowerdeck", 0.17), ("upperdeck", 0.67)):
        hull_slab(f"{p}_{name}", z, 0.03, deck_mat)
    # 64 bronze guns: 2 decks x 2 sides x 16, each in a dark port frame on the hull side
    gun_mat = mat("VasaXRayGun", (0.80, 0.46, 0.16), 0.35, 0.9, emit=((0.95, 0.48, 0.12), 0.35))
    emb = MB(shell_dark)
    for side in (-1, 1):
        for row, z in enumerate((0.25, 0.75)):
            for i in range(16):
                x = -2.25 + i * 0.3
                cyl(f"{p}_gun{side}{row}{i:02d}", (x, side * 0.6, z), 0.04, 0.34, gun_mat,
                    rot=(math.radians(90), 0, 0), verts=10)
                y0, y1 = hb_at(x - 0.05, z), hb_at(x + 0.05, z)
                tan = Vector((0.1, side * (y1 - y0), 0)).normalized()
                n = Vector((0, 0, 1)).cross(tan) * (-1 if side > 0 else 1)
                if n.y * side < 0:
                    n = -n
                c = Vector((x, side * hb_at(x, z), z)) + n * 0.008
                emb.box(basis(c, tan, Vector((0, 0, 1)), n, (0.13, 0.13, 0.025)))
    emb.obj(f"{p}_embrasures")
    # ballast: a thin bed of stones along the keel (real Vasa: 120 t of stone, Vasa Museum "The Inquest")
    stone = mat("VasaXRayStone", (0.36, 0.35, 0.33), 0.9, emit=((0.55, 0.53, 0.50), 0.45))
    rng = random.Random(1628)
    for i in range(120):
        x = rng.uniform(-2.0, 2.0)
        y = rng.uniform(-0.42, 0.42)
        z = rng.uniform(-0.58, -0.40)
        lim = max(0.04, hb_at(x, z) - 0.15)                 # keep every stone inside the planking
        y = max(-lim, min(lim, y))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.06, 0.10), location=(x, y, z))
        st = bpy.context.active_object
        st.name = f"{p}_ballast{i:02d}"
        st.rotation_euler = (rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3))
        st.scale = (1.25, 1.0, 0.7)
        st.data.materials.append(stone)


def build_bell_and_cannon():
    reset()
    bronze = mat("Bronze", (0.55, 0.38, 0.18), 0.4, 0.9)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.5, radius2=0.3, depth=0.9, location=(0, 0, 0.45))
    b = bpy.context.active_object
    b.name = "bell_body"
    b.data.materials.append(bronze)
    bpy.ops.object.shade_smooth()
    cyl("bell_rope", (0, 0, 1.6), 0.02, 1.5, mat("Rope", (0.6, 0.5, 0.3), 0.9), verts=10)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "bell.blend"))
    reset()
    bronze = mat("Bronze", (0.55, 0.38, 0.18), 0.4, 0.9)
    wood = mat("CarriageWood", (0.35, 0.2, 0.1), 0.7)
    cyl("cannon_barrel", (0, 0, 0.42), 0.09, 1.3, bronze, rot=(0, math.radians(90), 0))
    box("cannon_carriage", (-0.2, 0, 0.2), (0.7, 0.4, 0.3), wood, bevel=0.02)
    for sx in (-1, 1):
        cyl(f"cannon_wheel{sx}", (-0.2, sx * 0.24, 0.15), 0.15, 0.06, wood, rot=(math.radians(90), 0, 0))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "cannon.blend"))
    print("PROP_OK bell cannon")


if __name__ == "__main__":
    build_vasa()
    build_bell_and_cannon()
