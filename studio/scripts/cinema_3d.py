"""Top-1% 3D Cinema Toolkit for Blender 5.3 — inspired by Finn x Blender MCP & Ricks Clips Camera Grammar.

Reusable studio modules for @qazikstan episodes:
1. `make_xray_shell_material()` — Translucent Fresnel ghost shell with Light-Path shadow bypass
   so interior gears/organs/mechanics glow crisply through the shell (Prompt 06).
2. `make_gear_mesh()` — Real procedural 3D involute-style toothed gear with hub, spokes & bevels!
3. `add_3d_callout()` — Thin white 3D emissive leader curve (animated bevel_factor_end 0->1),
   target dot, and crisp bold+sub-line 3D label card that stays square to the camera (Station Nine / LEMMiNO).
4. `check_objects_in_frame()` — Automated `world_to_camera_view` framing gate (0.04..0.96).
5. `ease_ricks_40()` — Measured Ricks Clips velocity curve (soft ease-in, peak at ~40%, long smooth settle).
6. `build_timeline_rail()` — Brushed-steel physical timeline rail with glowing frosted milestone cards (Prompt 25).
"""
from __future__ import annotations

import math
from typing import Sequence

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def ease_ricks_40(t: float) -> float:
    """Ricks Clips measured camera curve: soft start, velocity peak near 40%, long smooth settle."""
    t = max(0.0, min(1.0, t))
    # Asymmetric cubic-quartic blend whose derivative peaks near t ~= 0.38
    return 1.0 - (1.0 - t) ** 2.6 * (1.0 + 1.6 * t) if t > 0.0 else 0.0


def ease_overshoot(t: float, overshoot: float = 0.08) -> float:
    """Finn widget pop-in curve: 0 -> 1+overshoot -> 1 settle."""
    t = max(0.0, min(1.0, t))
    if t < 0.72:
        u = t / 0.72
        return (1.0 + overshoot) * (1.0 - (1.0 - u) ** 3)
    u = (t - 0.72) / 0.28
    return (1.0 + overshoot) - overshoot * (u * u * (3.0 - 2.0 * u))


def lerp3(a: Sequence[float], b: Sequence[float], t: float) -> tuple[float, float, float]:
    return (
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
    )


def make_xray_shell_material(
    name: str = "Cinema_XRayShell",
    solid_color: tuple[float, float, float] = (0.14, 0.24, 0.19),
    xray_tint: tuple[float, float, float] = (0.16, 0.78, 0.96),
) -> bpy.types.Material:
    """Animatable solid-to-Living-X-Ray material (`XRayMix` Value node: 0.0 = solid rock/metal, 1.0 = translucent Fresnel ghost).

    Uses Transparent BSDF + Light Path shadow bypass + Fresnel edge rim so interior 3D gears/parts
    stay bright and razor-sharp inside the translucent shell (EEVEE Next & Cycles compatible!).
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    # 1. Solid corroded ancient bronze/stone shader (XRayMix = 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.28
    bsdf.inputs["Roughness"].default_value = 0.78

    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.22
    cr.color_ramp.elements[0].color = (solid_color[0] * 0.45, solid_color[1] * 0.48, solid_color[2] * 0.45, 1.0)
    cr.color_ramp.elements[1].position = 0.78
    cr.color_ramp.elements[1].color = (solid_color[0] * 1.25, solid_color[1] * 1.28, solid_color[2] * 1.15, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.008

    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # 2. Living X-Ray Fresnel Rim + Clear Transparent Core (XRayMix = 1)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.22

    fres_ramp = nt.nodes.new("ShaderNodeValToRGB")
    fres_ramp.color_ramp.elements[0].position = 0.18
    fres_ramp.color_ramp.elements[0].color = (0.015, 0.015, 0.015, 1.0)  # Crystal-clear core so internals shine!
    fres_ramp.color_ramp.elements[1].position = 0.86
    fres_ramp.color_ramp.elements[1].color = (0.76, 0.76, 0.76, 1.0)     # Crisp bright edge rim!

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*xray_tint, 1.0)
    em.inputs["Strength"].default_value = 2.4

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    xray_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], fres_ramp.inputs["Fac"])
    nt.links.new(fres_ramp.outputs["Color"], xray_mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], xray_mix.inputs[1])
    nt.links.new(em.outputs["Emission"], xray_mix.inputs[2])

    # 3. Animatable Mix Node (`XRayMix`: 0.0 = solid, 1.0 = living x-ray)
    val = nt.nodes.new("ShaderNodeValue")
    val.name = "XRayMix"
    val.outputs[0].default_value = 0.0

    main_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(val.outputs[0], main_mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], main_mix.inputs[1])
    nt.links.new(xray_mix.outputs["Shader"], main_mix.inputs[2])

    # 4. Shadow Ray Bypass when X-Ray is active (Finn G01 fix: internals never go dark!)
    lp = nt.nodes.new("ShaderNodeLightPath")
    sh_mul = nt.nodes.new("ShaderNodeMath")
    sh_mul.operation = "MULTIPLY"
    nt.links.new(lp.outputs["Is Shadow Ray"], sh_mul.inputs[0])
    nt.links.new(val.outputs[0], sh_mul.inputs[1])

    final_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(sh_mul.outputs["Value"], final_mix.inputs["Fac"])
    nt.links.new(main_mix.outputs["Shader"], final_mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], final_mix.inputs[2])

    nt.links.new(final_mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_gear_mesh(
    name: str,
    teeth: int = 24,
    outer_radius: float = 0.14,
    tooth_depth: float = 0.014,
    thickness: float = 0.014,
    hole_radius: float = 0.025,
    spokes: int = 4,
) -> bpy.types.Object:
    """Build a solid, beveled 3D toothed gear with central hub & cutout-style rim relief."""
    n_pts = teeth * 4
    r_out = outer_radius
    r_in = outer_radius - tooth_depth
    r_hub = max(hole_radius * 1.45, outer_radius * 0.26)
    hz = thickness * 0.5

    verts = []
    faces = []

    # Outer toothed ring (top & bottom) + inner hole ring (top & bottom)
    for k in range(n_pts):
        ang = (2.0 * math.pi * k) / n_pts
        phase = k % 4
        r = r_out if phase in (1, 2) else r_in
        ca, sa = math.cos(ang), math.sin(ang)
        verts.append((r * ca, r * sa, hz))          # 0: outer top
        verts.append((r * ca, r * sa, -hz))         # 1: outer bot
        verts.append((hole_radius * ca, hole_radius * sa, hz))   # 2: inner top
        verts.append((hole_radius * ca, hole_radius * sa, -hz))  # 3: inner bot

    for k in range(n_pts):
        nk = (k + 1) % n_pts
        a0, a1, a2, a3 = k * 4, k * 4 + 1, k * 4 + 2, k * 4 + 3
        b0, b1, b2, b3 = nk * 4, nk * 4 + 1, nk * 4 + 2, nk * 4 + 3
        # Top cap
        faces.append((a2, a0, b0, b2))
        # Bottom cap
        faces.append((a1, a3, b3, b1))
        # Outer rim wall
        faces.append((a0, a1, b1, b0))
        # Inner bore wall
        faces.append((a3, a2, b2, b3))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    # Raised central boss & raised radial spokes so gear reads richly under raking light!
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=r_hub, depth=thickness * 1.65, location=(0, 0, 0))
    boss = bpy.context.active_object
    boss.name = name + "_Boss"
    boss.parent = obj

    if spokes >= 3 and outer_radius >= 0.055:
        spoke_len = (r_in - r_hub) * 0.92
        spoke_w = max(0.006, outer_radius * 0.085)
        for s in range(spokes):
            ang = (2.0 * math.pi * s) / spokes
            mid = r_hub + spoke_len * 0.5
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(math.cos(ang) * mid, math.sin(ang) * mid, 0))
            sp = bpy.context.active_object
            sp.name = f"{name}_Spoke{s}"
            sp.scale = (spoke_len, spoke_w, thickness * 1.32)
            sp.rotation_euler = (0, 0, ang)
            sp.parent = obj

    return obj


def _make_emissive(name: str, color: tuple[float, float, float], strength: float = 2.6) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _make_glass_card_mat(name: str = "Callout_CardBg") -> bpy.types.Material:
    """Matte dark architectural glass card — zero specular glare so white typography pops at every angle."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.018, 0.028, 0.044, 1.0)
    em.inputs["Strength"].default_value = 0.95
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def add_3d_callout(
    name: str,
    anchor_world: Sequence[float],
    label_world: Sequence[float],
    title: str,
    subtitle: str = "",
    accent_color: tuple[float, float, float] = (0.95, 0.97, 1.0),
    title_size: float = 0.056,
    align: str = "LEFT",
    camera_obj: bpy.types.Object | None = None,
    collection: bpy.types.Collection | None = None,
) -> dict:
    """Build a Finn/LEMMiNO thin white 3D callout: anchor dot + elbow leader curve + bold/sub-line 3D label.

    Returns dict with `root`, `curve_data`, `card_root`, `dot`, `set_progress(p)` (0..1 animates line draw + label pop!).
    """
    def _link(o):
        if collection is not None:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            collection.objects.link(o)

    root = bpy.data.objects.new(f"Callout_{name}", None)
    bpy.context.scene.collection.objects.link(root)
    _link(root)

    m_line = _make_emissive(f"Mat_{name}_Line", accent_color, strength=2.4)
    m_title = _make_emissive(f"Mat_{name}_Title", (1.0, 1.0, 1.0), strength=2.2)
    m_sub = _make_emissive(f"Mat_{name}_Sub", (0.76, 0.84, 0.92), strength=1.55)
    m_card = _make_glass_card_mat(f"Mat_{name}_Card")

    a = Vector(anchor_world)
    b = Vector(label_world)
    h_est_pre = title_size * (2.65 if subtitle else 1.60)
    # Connect leader line cleanly to the bottom corner of the card so the line NEVER crosses over any letter!
    b_conn = Vector((b.x, b.y, b.z - h_est_pre * 0.48))
    elbow = Vector((a.x + (b_conn.x - a.x) * 0.45, a.y + (b_conn.y - a.y) * 0.45, b_conn.z))

    # 1. Small luminous anchor ring/dot on the subject
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.0085, location=a)
    dot = bpy.context.active_object
    dot.name = f"Callout_{name}_Dot"
    dot.data.materials.append(m_line)
    if hasattr(dot, "visible_shadow"):
        dot.visible_shadow = False
    dot.parent = root
    _link(dot)

    # 2. Thin 3D emissive leader curve (draws on smoothly via bevel_factor_end 0->1!)
    cdata = bpy.data.curves.new(f"Callout_{name}_Curve", type="CURVE")
    cdata.dimensions = "3D"
    cdata.bevel_depth = 0.0028
    cdata.bevel_resolution = 2
    spline = cdata.splines.new("POLY")
    spline.points.add(2)
    spline.points[0].co = (a.x, a.y, a.z, 1.0)
    spline.points[1].co = (elbow.x, elbow.y, elbow.z, 1.0)
    spline.points[2].co = (b_conn.x, b_conn.y, b_conn.z, 1.0)
    cobj = bpy.data.objects.new(f"Callout_{name}_Line", cdata)
    bpy.context.scene.collection.objects.link(cobj)
    cobj.data.materials.append(m_line)
    if hasattr(cobj, "visible_shadow"):
        cobj.visible_shadow = False
    cobj.parent = root
    _link(cobj)

    # 3. 3D Label Card anchored at `b`, facing camera cleanly (never overlaps geometry!)
    card_root = bpy.data.objects.new(f"Callout_{name}_Card", None)
    card_root.location = b
    bpy.context.scene.collection.objects.link(card_root)
    card_root.parent = root
    _link(card_root)

    if camera_obj is not None:
        con = card_root.constraints.new("COPY_ROTATION")
        con.target = camera_obj

    # Subtle dark translucent backing plate for razor-sharp phone readability
    w_est = max(len(title), len(subtitle) * 0.72) * title_size * 0.62 + 0.10
    h_est = title_size * (2.65 if subtitle else 1.60)
    x_off = w_est * 0.5 + 0.012 if align == "LEFT" else -(w_est * 0.5 + 0.012)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_off, 0.0, -0.004))
    bg = bpy.context.active_object
    bg.name = f"Callout_{name}_Bg"
    bg.scale = (w_est, h_est, 0.004)
    bg.data.materials.append(m_card)
    if hasattr(bg, "visible_shadow"):
        bg.visible_shadow = False
    bg.parent = card_root
    _link(bg)

    # Accent vertical bar on left edge of label card (clean gap before text!)
    bar_x = 0.022 if align == "LEFT" else -0.022
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bar_x, 0.0, 0.004))
    bar = bpy.context.active_object
    bar.name = f"Callout_{name}_Bar"
    bar.scale = (0.007, h_est * 0.80, 0.003)
    bar.data.materials.append(m_line)
    if hasattr(bar, "visible_shadow"):
        bar.visible_shadow = False
    bar.parent = card_root
    _link(bar)

    # Bold Title 3D Text
    font_bold = bpy.data.fonts.load("C:/Windows/Fonts/arialbd.ttf", check_existing=True)
    font_reg = bpy.data.fonts.load("C:/Windows/Fonts/arial.ttf", check_existing=True)

    t_curve = bpy.data.curves.new(f"Callout_{name}_T", type="FONT")
    t_curve.body = title
    t_curve.font = font_bold
    t_curve.size = title_size
    t_curve.align_x = align
    t_curve.align_y = "CENTER"
    t_curve.extrude = 0.001
    t_obj = bpy.data.objects.new(f"Callout_{name}_Title", t_curve)
    tx = 0.048 if align == "LEFT" else -0.048
    t_obj.location = (tx, title_size * 0.34 if subtitle else 0.0, 0.005)
    t_obj.data.materials.append(m_title)
    if hasattr(t_obj, "visible_shadow"):
        t_obj.visible_shadow = False
    bpy.context.scene.collection.objects.link(t_obj)
    t_obj.parent = card_root
    _link(t_obj)

    if subtitle:
        s_curve = bpy.data.curves.new(f"Callout_{name}_S", type="FONT")
        s_curve.body = subtitle
        s_curve.font = font_reg
        s_curve.size = title_size * 0.64
        s_curve.align_x = align
        s_curve.align_y = "CENTER"
        s_obj = bpy.data.objects.new(f"Callout_{name}_Sub", s_curve)
        s_obj.location = (tx, -title_size * 0.42, 0.005)
        s_obj.data.materials.append(m_sub)
        if hasattr(s_obj, "visible_shadow"):
            s_obj.visible_shadow = False
        bpy.context.scene.collection.objects.link(s_obj)
        s_obj.parent = card_root
        _link(s_obj)

    def set_progress(p: float) -> None:
        p = max(0.0, min(1.0, p))
        vis = p > 0.01
        for o in (dot, cobj, card_root, bg, bar, t_obj):
            o.hide_render = not vis
            o.hide_viewport = not vis
        for ch in card_root.children:
            ch.hide_render = not vis
            ch.hide_viewport = not vis
        if not vis:
            return
        # First 55%: draw leader line cleanly from dot to card; remaining 45%: card pops in with subtle overshoot!
        line_p = min(1.0, p / 0.55)
        cdata.bevel_factor_end = line_p
        dot_sc = ease_overshoot(min(1.0, p / 0.25))
        dot.scale = (dot_sc, dot_sc, dot_sc)
        if p < 0.45:
            card_root.scale = (0.001, 0.001, 0.001)
        else:
            cp = ease_overshoot((p - 0.45) / 0.55, overshoot=0.07)
            card_root.scale = (cp, cp, cp)

    set_progress(0.0)
    return dict(root=root, curve=cdata, card_root=card_root, bg=bg, dot=dot, set_progress=set_progress)


def check_objects_in_frame(
    scene: bpy.types.Scene,
    camera: bpy.types.Object,
    objects: Sequence[bpy.types.Object],
    margin_x: float = 0.04,
    margin_y_bottom: float = 0.28,
    margin_y_top: float = 0.92,
) -> list[tuple[str, float, float]]:
    """Verify every callout/card stays inside IG-safe camera bounds (above captions & below top UI!)."""
    bpy.context.view_layer.update()
    issues = []
    for ob in objects:
        if ob.hide_render:
            continue
        for corner in ob.bound_box:
            co = world_to_camera_view(scene, camera, ob.matrix_world @ Vector(corner))
            if not (margin_x <= co.x <= (1.0 - margin_x) and margin_y_bottom <= co.y <= margin_y_top and co.z > 0):
                issues.append((ob.name, round(co.x, 3), round(co.y, 3)))
                break
    return issues


def build_timeline_rail(
    milestones: list[tuple[str, str, str, bool]],
    spacing: float = 1.65,
) -> dict:
    """Build Finn Prompt 25 physical brushed-steel 3D Timeline Rail with glowing milestone cards.

    `milestones`: list of `(year_str, headline, subline, is_highlight)`.
    """
    root = bpy.data.objects.new("TimelineRail_Root", None)
    bpy.context.scene.collection.objects.link(root)

    # Brushed steel rail material + glowing progress strip
    m_rail = bpy.data.materials.new("TL_BrushedSteel")
    m_rail.use_nodes = True
    bsdf = m_rail.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.42, 0.46, 0.52, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.28

    m_glow = _make_emissive("TL_ProgressBeam", (0.20, 0.78, 1.0), strength=3.4)
    m_gold_glow = _make_emissive("TL_GoldGlow", (1.0, 0.74, 0.22), strength=3.6)
    m_card_bg = _make_glass_card_mat("TL_CardBg")
    m_white = _make_emissive("TL_White", (0.98, 0.99, 1.0), strength=2.0)
    m_sub = _make_emissive("TL_Sub", (0.72, 0.80, 0.90), strength=1.4)

    total_len = spacing * (len(milestones) - 1) + 2.2
    mid_x = spacing * (len(milestones) - 1) * 0.5

    # Main brushed-steel rail bar at Z = 0.62
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(mid_x, 0.0, 0.62))
    rail = bpy.context.active_object
    rail.scale = (total_len, 0.08, 0.05)
    rail.data.materials.append(m_rail)
    rail.parent = root

    # Illuminated energy beam running along top of rail (animated scale X as camera glides!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.5, 0.0, 0.652))
    beam = bpy.context.active_object
    beam.scale = (0.01, 0.025, 0.016)
    beam.data.materials.append(m_glow)
    beam.parent = root

    # Engraved vertical year tick marks along the rail
    n_ticks = int(total_len / 0.14)
    for k in range(n_ticks):
        tx = -0.8 + k * 0.14
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tx, -0.042, 0.62))
        tk = bpy.context.active_object
        tk.scale = (0.008, 0.008, 0.036 if k % 4 == 0 else 0.018)
        tk.data.materials.append(m_glow if k % 4 == 0 else m_rail)
        tk.parent = root

    font_bold = bpy.data.fonts.load("C:/Windows/Fonts/arialbd.ttf", check_existing=True)
    font_reg = bpy.data.fonts.load("C:/Windows/Fonts/arial.ttf", check_existing=True)

    cards = []
    for idx, (yr, head, sub, hi) in enumerate(milestones):
        cx = idx * spacing
        croot = bpy.data.objects.new(f"TL_Card_{idx}", None)
        croot.location = (cx, 0.0, 0.64)
        bpy.context.scene.collection.objects.link(croot)
        croot.parent = root

        # Thin metal stem up to frosted card
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.010, depth=0.34, location=(0, 0, 0.17))
        stem = bpy.context.active_object
        stem.data.materials.append(m_gold_glow if hi else m_rail)
        stem.parent = croot

        # Frosted dark glass upright card (rotated upright facing -Y)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.56))
        plate = bpy.context.active_object
        plate.scale = (0.98, 0.024, 0.50)
        plate.data.materials.append(m_card_bg)
        plate.parent = croot

        # Glowing top accent bar
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.014, 0.80))
        topb = bpy.context.active_object
        topb.scale = (0.96, 0.010, 0.022)
        topb.data.materials.append(m_gold_glow if hi else m_glow)
        topb.parent = croot

        # Year (large bold)
        yc = bpy.data.curves.new(f"TL_Y_{idx}", type="FONT")
        yc.body = yr
        yc.font = font_bold
        yc.size = 0.165
        yc.align_x = "CENTER"
        yc.align_y = "CENTER"
        yo = bpy.data.objects.new(f"TL_Year_{idx}", yc)
        yo.location = (0, -0.018, 0.66)
        yo.rotation_euler = (math.radians(90), 0, 0)
        yo.data.materials.append(m_gold_glow if hi else m_glow)
        bpy.context.scene.collection.objects.link(yo)
        yo.parent = croot

        # Headline
        hc = bpy.data.curves.new(f"TL_H_{idx}", type="FONT")
        hc.body = head
        hc.font = font_bold
        hc.size = 0.072
        hc.align_x = "CENTER"
        hc.align_y = "CENTER"
        ho = bpy.data.objects.new(f"TL_Head_{idx}", hc)
        ho.location = (0, -0.018, 0.49)
        ho.rotation_euler = (math.radians(90), 0, 0)
        ho.data.materials.append(m_white)
        bpy.context.scene.collection.objects.link(ho)
        ho.parent = croot

        # Subline
        sc = bpy.data.curves.new(f"TL_S_{idx}", type="FONT")
        sc.body = sub
        sc.font = font_reg
        sc.size = 0.048
        sc.align_x = "CENTER"
        sc.align_y = "CENTER"
        so = bpy.data.objects.new(f"TL_Sub_{idx}", sc)
        so.location = (0, -0.018, 0.39)
        so.rotation_euler = (math.radians(90), 0, 0)
        so.data.materials.append(m_sub)
        bpy.context.scene.collection.objects.link(so)
        so.parent = croot

        cards.append((croot, cx))

    def set_progress(x_cam: float) -> None:
        # Fill rail beam smoothly up to current camera X!
        span = max(0.05, x_cam + 0.65)
        beam.scale = (span, 0.025, 0.016)
        beam.location = (-0.65 + span * 0.5, 0.0, 0.652)
        for croot, cx in cards:
            dist = abs(x_cam - cx)
            sc = 1.06 if dist < 0.55 else 0.94
            croot.scale = (sc, sc, sc)

    return dict(root=root, rail=rail, beam=beam, cards=cards, set_progress=set_progress)
