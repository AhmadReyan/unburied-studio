"""Episode 4 hero prop: John Harrison's H4 marine watch (1759) + variants, and a low-detail H3 sea clock.

  blender -b --python studio/props/build_h4.py        (-> studio/props/h4.blend; textures packed)

Built at TRUE SIZE in metres (dial 0.102 m, case 0.1245 m, 0.165 m with the bow, 0.028 m thick); use `*8..*12` in
prop-only rows and `*1.5` next to a cut-out hand. Watch pivot = case centre on the dial plane, dial faces -Y, bow +Z.
Every object is `h4__<variant>_<part>`; variants `closed`, `open`, `h5`, `museum`, `h3` (see props/H4_NOTES.md).
Animatable parts (all rotate about their LOCAL axes, origin = pivot):
  _hand_h/_hand_m/_hand_s  rotation_euler.y, + = clockwise seen from the front; rest = 10:08:37
  _balance (+ _balance2 on h3), _wheel_1.._3                    rotation_euler.y
  _lid (open)                origin on the hinge axis at the bottom edge; rotation_euler.x, 0 = shut, -1.92 (-110 deg) = open
Geometry: props/h4_geom.py (lathe-lofted case/bezel/back/dial/crystal, extruded hand/wheel/cock outlines).
Textures: props/h4_textures.py (venv PIL) -> props/h4_tex/*.png, packed into the .blend.
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent
STUDIO = OUT.parent
sys.path.insert(0, str(OUT))
from h4_geom import (BALANCE_C, CASE_RING, CRYSTAL, DIAL, HAND_Y, HINGE, LID, MB, PLATE_Y, WHEELS, annulus2d,  # noqa: E402
                     balance, bar2d, bow_path, circle, cyl_y, ear, finish, hand, hand_outline, hinge_knuckles, lathe,
                     pendant, pierced_annulus, planar_uv, prism2d, tube, wheel)

TEX = OUT / "h4_tex"
PY = STUDIO / ".venv" / "Scripts" / "python.exe"
REST = {"h": (10 + 8 / 60 + 37 / 3600) * 30.0, "m": (8 + 37 / 60) * 6.0, "s": 37 * 6.0}   # 10:08:37, degrees
LID_OPEN = math.radians(-110)


# ---------------------------------------------------------------------------------------------- materials
def nodes(m):
    m.use_nodes = True
    return m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def mat(name, rgb, rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.new(name)
    _, _, b = nodes(m)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    return m


def silver():
    """Warm-shifted silver (0.93, 0.89, 0.82), roughness 0.22 with wear noise (rubbed brighter/rougher patches)."""
    m = bpy.data.materials.new("H4Silver")
    n, l, b = nodes(m)
    tc = n.new("ShaderNodeTexCoord")
    fine = n.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 220.0          # object space is metres: ~4 mm mottling at true size
    fine.inputs["Detail"].default_value = 6.0
    coarse = n.new("ShaderNodeTexNoise")
    coarse.inputs["Scale"].default_value = 60.0
    coarse.inputs["Detail"].default_value = 3.0
    l.new(tc.outputs["Object"], fine.inputs["Vector"])
    l.new(tc.outputs["Object"], coarse.inputs["Vector"])
    rough = n.new("ShaderNodeMapRange")
    rough.inputs["From Min"].default_value, rough.inputs["From Max"].default_value = 0.3, 0.7
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = 0.20, 0.245
    l.new(fine.outputs["Fac"], rough.inputs["Value"])
    l.new(rough.outputs["Result"], b.inputs["Roughness"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.52, 0.82
    ramp.color_ramp.elements[0].color = (0.93, 0.865, 0.74, 1)
    ramp.color_ramp.elements[1].color = (0.89, 0.82, 0.69, 1)       # tarnished hollows: warmer and darker
    l.new(coarse.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0
    return m


def image(name, colorspace="sRGB"):
    img = bpy.data.images.load(str(TEX / name), check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def enamel(name, img_name):
    m = bpy.data.materials.new(name)
    n, l, b = nodes(m)
    t = n.new("ShaderNodeTexImage")
    t.image = image(img_name)
    t.interpolation = "Cubic"
    l.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.16
    return m


def gilt(engraved: bool):
    """Engraved = the frosted (matte) gilt plate with dark cut lines; plain = polished gilt for wheels, cock, bridges."""
    m = bpy.data.materials.new("H4GiltEngraved" if engraved else "H4Gilt")
    n, l, b = nodes(m)
    b.inputs["Metallic"].default_value = 1.0
    base = (0.86, 0.60, 0.25) if engraved else (1.0, 0.80, 0.46)
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = 0.48 if engraved else 0.16
    if engraved:
        t = n.new("ShaderNodeTexImage")
        t.image = image("h4_plate.png", "Non-Color")
        mix = n.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*base, 1)
        mix.inputs[7].default_value = (0.22, 0.13, 0.04, 1)
        l.new(t.outputs["Color"], mix.inputs["Factor"])
        l.new(mix.outputs[2], b.inputs["Base Color"])
        rr = n.new("ShaderNodeMapRange")
        rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.48, 0.7
        l.new(t.outputs["Color"], rr.inputs["Value"])
        l.new(rr.outputs["Result"], b.inputs["Roughness"])
        bump = n.new("ShaderNodeBump")
        bump.invert = True
        bump.inputs["Strength"].default_value = 0.5
        bump.inputs["Distance"].default_value = 0.0002
        l.new(t.outputs["Color"], bump.inputs["Height"])
        l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def glass(name, base_alpha=0.04, rim_alpha=0.55):
    """Thin glass without ray tracing: transparent + glossy, mixed by a facing (Fresnel-ish) weight."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = base_alpha, rim_alpha
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy") if "ShaderNodeBsdfGlossy" in dir(bpy.types) else nt.nodes.new("ShaderNodeBsdfAnisotropic")
    gl.inputs["Roughness"].default_value = 0.04
    gl.inputs["Color"].default_value = (1.0, 0.93, 0.82, 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    else:
        m.blend_method = "BLEND"
    m.use_backface_culling = False
    return m


def label_mat():
    m = bpy.data.materials.new("H4Label")
    n, l, b = nodes(m)
    t = n.new("ShaderNodeTexImage")
    t.image = image("h4_label.png")
    l.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m


class Mats:
    def __init__(self):
        self.silver = silver()
        self.enamel = enamel("H4Enamel", "h4_dial.png")
        self.enamel_plain = enamel("H4EnamelPlain", "h4_dial_plain.png")
        self.blued = mat("H4BluedSteel", (0.035, 0.05, 0.14), 0.22, 1.0)
        self.gilt_eng = gilt(True)
        self.gilt = gilt(False)
        self.steel = mat("H4Steel", (0.70, 0.70, 0.68), 0.14, 1.0)
        self.ruby = mat("H4PalletGlint", (0.75, 0.02, 0.03), 0.08, 0.0, emit=((1.0, 0.06, 0.05), 3.0))
        self.glass = glass("H4Crystal")
        self.dome = glass("H4DomeGlass", 0.03, 0.42)
        self.plinth = mat("H4PlinthWood", (0.075, 0.045, 0.03), 0.45)
        self.velvet = mat("H4Velvet", (0.20, 0.025, 0.035), 0.95)
        self.label = label_mat()
        self.brass = mat("H3Brass", (0.86, 0.60, 0.28), 0.3, 1.0)
        self.h3wood = mat("H3Wood", (0.20, 0.10, 0.05), 0.55)


# ---------------------------------------------------------------------------------------------- watch assembly
def watch(p, M: Mats, dial_mat, lid_name="caseback", lid_angle=0.0):
    """Case, bow, dial, crystal, hands and the back (named _lid in `open`). Returns the objects."""
    obs = []
    mb = MB(M.silver)
    lathe(mb, CASE_RING, 0, closed=True)
    ear(mb, 0)
    pendant(mb, 0)
    hinge_knuckles(mb, 0, [(-9.0, -4.6), (4.6, 9.0)])
    obs.append(finish(mb, f"{p}_case"))
    obs[-1].modifiers.new("Bevel", "BEVEL")       # angle-limited bevel catches the ear/pendant edges
    bv = obs[-1].modifiers["Bevel"]
    bv.width, bv.segments, bv.limit_method, bv.angle_limit, bv.harden_normals = 0.00018, 2, "ANGLE", math.radians(50), True

    mb = MB(M.silver)
    tube(mb, bow_path(), 2.05, 1.6, 0, seg=16)
    obs.append(finish(mb, f"{p}_bow", pivot=(0, 4.5, 68.0)))

    mb = MB(dial_mat)
    lathe(mb, DIAL, 0, seg=160)
    planar_uv(mb, 0, 51.2)
    obs.append(finish(mb, f"{p}_dial"))

    mb = MB(M.glass)
    lathe(mb, CRYSTAL, 0, seg=160)
    o = finish(mb, f"{p}_crystal", recalc=False)
    o.visible_shadow = False
    obs.append(o)

    for k in ("h", "m", "s"):
        mb = MB(M.blued)
        hand(mb, k)
        y = sum(HAND_Y[k]) / 2
        o = finish(mb, f"{p}_hand_{k}", pivot=(0, y, 0), bevel=0.12)
        o.rotation_euler.y = math.radians(REST[k])
        obs.append(o)

    mb = MB(M.silver)
    lathe(mb, LID, 0)
    hinge_knuckles(mb, 0, [(-4.2, 4.2)])
    o = finish(mb, f"{p}_{lid_name}", pivot=tuple(HINGE))
    o.rotation_euler.x = lid_angle
    obs.append(o)
    return obs


def movement(p, M: Mats):
    """Gilt movement under the back lid: engraved plate, pierced balance cock, big balance, train, pallet glints."""
    obs = []
    bx, bz = BALANCE_C
    mb = MB(M.gilt_eng, M.gilt, M.blued, M.steel)
    lathe(mb, [(0.0, 11.0), (58.2, 11.0), (58.2, 12.6), (57.8, PLATE_Y), (0.0, PLATE_Y)], 0, seg=128)
    planar_uv(mb, 0, 58.0, flip_x=True)
    # pierced, engraved cock table round the balance + its bar across the staff, on three pillars
    pierced_annulus(mb, (bx, bz), 23.6, 31.0, 17.0, 18.3, 1)
    a = math.radians(-35)
    ux, uz = math.sin(a), math.cos(a)
    bar2d(mb, (bx - 24.5 * ux, bz - 24.5 * uz), (bx + 24.5 * ux, bz + 24.5 * uz), 6.0, 17.0, 18.3, 1)
    cyl_y(mb, bx, bz, 4.2, 17.0, 18.5, 1, 32)
    cyl_y(mb, bx, bz, 2.4, 18.5, 18.9, 3, 24)                 # steel endstone over the staff
    for k in range(3):
        t = math.radians(30 + 120 * k)
        cyl_y(mb, bx + 27.3 * math.sin(t), bz + 27.3 * math.cos(t), 1.5, PLATE_Y, 17.0, 1, 12)    # pillars
        cyl_y(mb, bx + 27.3 * math.sin(t), bz + 27.3 * math.cos(t), 1.25, 18.3, 18.8, 2, 16)      # blued screws
    # wheel bridges (gilt bars) and blued screws scattered on the plate, as on the RMG photos
    for name, ((wx, wz), r, _n) in WHEELS.items():
        bar2d(mb, (wx - r * 0.6, wz + r * 0.95), (wx + r * 0.2, wz - r * 0.25), 3.2, 15.9, 16.9, 1)
        cyl_y(mb, wx - r * 0.6, wz + r * 0.95, 1.1, 16.9, 17.2, 2, 14)
    for x, z in ((44.0, -14.0), (-46.0, -22.0), (30.0, -44.0), (-20.0, 44.0), (42.0, 30.0), (-48.0, 26.0)):
        cyl_y(mb, x, z, 1.4, PLATE_Y, PLATE_Y + 0.5, 2, 16)
    obs.append(finish(mb, f"{p}_movement", bevel=0.15))

    mb = MB(M.steel, M.gilt)
    balance(mb, 0, 1)
    for v in mb.bm.verts:
        v.co.x += bx
        v.co.z += bz
    obs.append(finish(mb, f"{p}_balance", pivot=(bx, 15.8, bz), bevel=0.15))

    for name, ((wx, wz), r, n) in WHEELS.items():
        mb = MB(M.gilt)
        wheel(mb, r, n, 0, 14.0, 14.8, crossings=4 if r > 8 else 3, pointed=name == "wheel_3")
        for v in mb.bm.verts:
            v.co.x += wx
            v.co.z += wz
        obs.append(finish(mb, f"{p}_{name}", pivot=(wx, 14.4, wz), bevel=0.1))

    # the diamond pallets: two tiny red glints beside the staff, on the cock bar
    mb = MB(M.ruby)
    from mathutils import Matrix
    for s in (-1, 1):
        mb.sphere(Matrix.Translation((bx + s * 5.2 * uz, 18.55, bz - s * 5.2 * ux)), 0.95, 0, 12, 8)
    obs.append(finish(mb, f"{p}_pallets"))
    return obs


def museum_dressing(p, M: Mats):
    from mathutils import Matrix
    obs = []
    yc = 9.0
    mb = MB(M.dome)
    lathe(mb, [(0.0, 142.0), (40.0, 138.5), (70.0, 126.0), (88.0, 104.0), (94.0, 78.0), (95.0, 40.0), (95.0, -75.5)],
          0, seg=96, axis="Z", centre=(0, yc, 0))
    o = finish(mb, f"{p}_dome", recalc=False)
    o.visible_shadow = False
    obs.append(o)
    mb = MB(M.plinth, M.velvet)
    mb.box(Matrix.Translation((0, yc, -111.0)) @ Matrix.Diagonal((240.0, 180.0, 70.0, 1)), 0)
    lathe(mb, [(0.0, -76.0), (99.0, -76.0), (99.0, -73.0), (96.0, -71.5), (93.0, -71.5), (93.0, -75.5), (0.0, -75.5)],
          0, seg=96, axis="Z", centre=(0, yc, 0))
    mb.box(Matrix.Translation((0, yc, -69.0)) @ Matrix.Diagonal((74.0, 40.0, 14.0, 1)), 1)       # velvet cradle
    obs.append(finish(mb, f"{p}_plinth", bevel=1.2))
    mb = MB(M.label)
    w, h = 100.0, 37.5
    prism2d(mb, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], yc - 90.6, yc - 90.0, 0, (0, -111.0))
    uv = mb.bm.loops.layers.uv.verify()
    for f in mb.bm.faces:
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x / w + 0.5, (lp.vert.co.z + 111.0) / h + 0.5)
    obs.append(finish(mb, f"{p}_label"))
    return obs


# ---------------------------------------------------------------------------------------------- H3 (low detail)
def h3(M: Mats):
    """H3 sea clock (1757), low detail: brass box frame on a wooden base, front dial, two big linked balances."""
    from mathutils import Matrix
    p = "h4__h3"

    def box(mb, c, s, mi=0):
        mb.box(Matrix.Translation(c) @ Matrix.Diagonal((*s, 1)), mi)

    obs = []
    mb = MB(M.h3wood)
    box(mb, (0, 0, 20), (390, 290, 40))
    obs.append(finish(mb, f"{p}_base", bevel=3.0, segs=1))
    mb = MB(M.brass)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(mb, (sx * 163, sy * 113, 315), (16, 16, 550))
            box(mb, (sx * 163, sy * 113, 594), (24, 24, 10))
    for z in (48, 590, 318):
        for sy in (-1, 1):
            box(mb, (0, sy * 113, z), (310, 10, 12))
        for sx in (-1, 1):
            box(mb, (sx * 163, 0, z), (10, 210, 12))
    box(mb, (0, -116, 176), (326, 6, 256))          # front plate carrying the dial
    box(mb, (0, 112, 450), (326, 6, 260))           # back plate behind the balances
    for x in (-85, 85):
        cyl_y(mb, x, 445, 4.0, -70, 110, 0, 12)     # balance arbors
    obs.append(finish(mb, f"{p}_frame", bevel=1.5, segs=1))
    mb = MB(M.enamel_plain)
    prism2d(mb, circle(74, 64), -123, -119, 0, (0, 180))
    planar_uv(mb, 0, 74, centre=(0, 180))
    obs.append(finish(mb, f"{p}_dial", bevel=1.0))
    for k, sc in (("h", 2.0), ("m", 1.9)):
        mb = MB(M.blued)
        prism2d(mb, [(x * sc, z * sc) for x, z in hand_outline(k)], -126 + (k == "m") * -1.5, -124.5 + (k == "m") * -1.5, 0, (0, 180))
        cyl_y(mb, 0, 180, 5.0, -128.5, -123, 0, 16)
        o = finish(mb, f"{p}_hand_{k}", pivot=(0, -125, 180), bevel=0.4)
        o.rotation_euler.y = math.radians(REST[k])
        obs.append(o)
    for name, x, ph in (("balance", -85, 0.0), ("balance2", 85, math.pi / 4)):
        mb = MB(M.brass)
        annulus2d(mb, circle(80, 48), circle(71, 48), -64, -56)
        for k in range(4):
            a = ph + k * math.pi / 2
            bar2d(mb, (0, 0), (72 * math.sin(a), 72 * math.cos(a)), 7, -63, -57)
        cyl_y(mb, 0, 0, 11, -66, -54, 0, 16)
        for v in mb.bm.verts:
            v.co.x += x
            v.co.z += 445
        obs.append(finish(mb, f"{p}_{name}", pivot=(x, -60, 445), bevel=1.0))
    mb = MB(M.steel)
    bar2d(mb, (-85, 525), (85, 365), 2.5, -69, -67)       # the crossed linking ribbons
    bar2d(mb, (-85, 365), (85, 525), 2.5, -71, -69)
    obs.append(finish(mb, f"{p}_links"))
    for name, (x, z), r, n in (("wheel_1", (0, 470), 42, 40), ("wheel_2", (0, 355), 26, 30), ("wheel_3", (118, 335), 20, 24)):
        mb = MB(M.brass)
        wheel(mb, r, n, 0, 20, 26, crossings=4)
        for v in mb.bm.verts:
            v.co.x += x
            v.co.z += z
        obs.append(finish(mb, f"{p}_{name}", pivot=(x, 23, z)))
    return obs


# ---------------------------------------------------------------------------------------------- report / main
def report():
    dg = bpy.context.evaluated_depsgraph_get()
    rows = {}
    for v in ("closed", "open", "h5", "museum", "h3"):
        obs = [o for o in bpy.data.objects if o.name.startswith(f"h4__{v}_")]
        faces = sum(len(o.evaluated_get(dg).data.polygons) for o in obs if o.type == "MESH")
        lo = [min((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box) for k in range(3)]
        hi = [max((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box) for k in range(3)]
        rows[v] = faces
        print(f"H4 {v}: {len(obs)} objects, {faces} faces, bbox {[round(a, 4) for a in lo]} .. {[round(a, 4) for a in hi]}")
        print("   parts:", ", ".join(sorted(o.name.split('__', 1)[1].split('_', 1)[1] for o in obs)))
    return rows


def set_motion_props():
    """Custom properties read by scripts/build_scene.py for the `tick` and `open` scene tokens.
    Hands, balance and train wheels turn about LOCAL Y (+ = clockwise seen from the front, so tick_dir = +1 gives a
    clockwise seconds hand; wheel_2 keeps the -1 counter-rotation build_scene applies by default). The lid hinges
    about LOCAL X (open_axis "X"). Values are strings/ints because build_scene reads them with str()/float()."""
    n = {"tick": 0, "open": 0}
    for o in bpy.data.objects:
        if not o.name.startswith("h4__"):
            continue
        part = o.name.split("__", 1)[1].split("_", 1)[1]              # h4__open_hand_s -> hand_s
        if part in ("hand_h", "hand_m", "hand_s", "balance", "wheel_1", "wheel_2", "wheel_3"):
            o["tick_axis"] = "Y"
            o["tick_dir"] = -1 if part == "wheel_2" else 1
            n["tick"] += 1
        elif part == "lid":
            o["open_axis"] = "X"
            n["open"] += 1
    print(f"MOTION_PROPS tick={n['tick']} open={n['open']}")


def build():
    subprocess.run([str(PY), str(OUT / "h4_textures.py"), str(TEX)], check=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = Mats()
    watch("h4__closed", M, M.enamel)
    watch("h4__open", M, M.enamel, lid_name="lid", lid_angle=LID_OPEN)
    movement("h4__open", M)
    watch("h4__h5", M, M.enamel_plain)
    watch("h4__museum", M, M.enamel)
    museum_dressing("h4__museum", M)
    h3(M)
    set_motion_props()
    report()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "h4.blend"), compress=True)
    print("PROP_OK h4")


if __name__ == "__main__":
    build()
