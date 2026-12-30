"""LF05 Look-Dev Preview v2: AETHER humanoid AI in the 2034 Containment Lab (Blender 5.3 + sand3d + EEVEE).
Properly pivoted head/visor, sculpted jawline/brow/pectoral armor, zero z-fighting, 1280x720 AgX renders."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector as V

EP = Path(__file__).resolve().parents[1]
STUDIO = EP.parents[1]
sys.path.insert(0, str(STUDIO / "vendor"))

import sand3d as s3d

REVIEW = EP / "review"
REVIEW.mkdir(parents=True, exist_ok=True)


def make_pbr_mat(name, base_color, roughness=0.32, metallic=0.0, coat=0.0, coat_rough=0.1, noise_scale=28.0, bump=0.012):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough

    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = noise_scale
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = max(0.02, roughness - 0.07)
    mr.inputs["To Max"].default_value = min(0.98, roughness + 0.07)
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump > 0:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.002
        nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_emissive_mat(name, color, strength=18.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def assign_mat(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True


def setup_compositor(bloom=0.34, lift=(0.97, 0.995, 1.02), gain=(1.04, 1.00, 0.95), sat=1.06, vig=0.44):
    sc = bpy.context.scene
    g = bpy.data.node_groups.new("finish", "CompositorNodeTree")
    sc.compositing_node_group = g
    g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    sc.render.use_compositing = True
    N = g.nodes.new
    L = g.links.new
    rl = N("CompositorNodeRLayers")
    rl.scene = sc
    gl = N("CompositorNodeGlare")
    gl.inputs["Type"].default_value = "Bloom"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = 1.4
    gl.inputs["Strength"].default_value = bloom
    gl.inputs["Size"].default_value = 0.55
    L(rl.outputs["Image"], gl.inputs["Image"])

    cb = N("CompositorNodeColorBalance")
    L(gl.outputs["Image"], cb.inputs["Image"])
    for k, val in (("Lift", lift), ("Gamma", (1.0, 1.0, 1.0)), ("Gain", gain)):
        next(s for s in cb.inputs if s.name == k and s.type == "RGBA").default_value = (*val, 1.0)

    hs = N("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = sat
    L(cb.outputs[0], hs.inputs["Image"])

    em = N("CompositorNodeEllipseMask")
    em.inputs["Size"].default_value = (0.94, 0.82)
    bl = N("CompositorNodeBlur")
    bl.inputs["Size"].default_value = (360, 360)
    bl.inputs["Type"].default_value = "Fast Gaussian"
    L(em.outputs[0], bl.inputs["Image"])

    mx = N("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs[0].default_value = vig
    L(hs.outputs[0], mx.inputs[6])
    L(bl.outputs[0], mx.inputs[7])

    out = N("NodeGroupOutput")
    L(mx.outputs[2], out.inputs[0])


def build_and_render(variant: str, out_png: Path, save_blend: Path | None = None) -> None:
    s3d.empty_scene()
    s3d.units("m")

    if variant == "A":
        # Variant A: Surgical Porcelain + Brushed Obsidian + Cyan Visor + Warm Amber Core
        shell_mat = make_pbr_mat("aether_shell", (0.78, 0.77, 0.74), roughness=0.26, metallic=0.04, coat=0.55, coat_rough=0.12, bump=0.006)
        joint_mat = make_pbr_mat("aether_joint", (0.042, 0.046, 0.054), roughness=0.24, metallic=0.92, bump=0.012)
        accent_mat = make_pbr_mat("aether_accent", (0.62, 0.48, 0.24), roughness=0.20, metallic=0.96, bump=0.006)
        visor_mat = make_emissive_mat("aether_visor", (0.28, 0.88, 1.0), strength=22.0)
        core_mat = make_emissive_mat("aether_core", (1.0, 0.68, 0.20), strength=14.0)
        beam_color = (0.72, 0.88, 0.96)
        rim_color = (1.0, 0.72, 0.38)
        grade_lift = (0.97, 0.995, 1.015)
        grade_gain = (1.04, 1.00, 0.95)
    else:
        # Variant B: Obsidian Monolith + Warm Gold Seams + Amber Surgical Aperture
        shell_mat = make_pbr_mat("aether_shell", (0.042, 0.046, 0.054), roughness=0.20, metallic=0.88, coat=0.60, coat_rough=0.09, bump=0.010)
        joint_mat = make_pbr_mat("aether_joint", (0.016, 0.018, 0.022), roughness=0.34, metallic=0.82, bump=0.016)
        accent_mat = make_pbr_mat("aether_accent", (0.78, 0.58, 0.22), roughness=0.16, metallic=0.98, bump=0.005)
        visor_mat = make_emissive_mat("aether_visor", (1.0, 0.56, 0.12), strength=24.0)
        core_mat = make_emissive_mat("aether_core", (1.0, 0.30, 0.14), strength=16.0)
        beam_color = (0.90, 0.82, 0.70)
        rim_color = (0.42, 0.78, 0.98)
        grade_lift = (0.98, 0.985, 1.01)
        grade_gain = (1.06, 0.99, 0.92)

    floor_mat = make_pbr_mat("lab_floor", (0.012, 0.015, 0.018), roughness=0.06, metallic=0.25, coat=0.96, coat_rough=0.03, noise_scale=6.0, bump=0.005)
    wall_mat = make_pbr_mat("lab_wall", (0.028, 0.032, 0.038), roughness=0.58, metallic=0.08, noise_scale=12.0, bump=0.022)
    frame_mat = make_pbr_mat("glass_frame", (0.035, 0.038, 0.045), roughness=0.28, metallic=0.88, bump=0.01)
    console_mat = make_pbr_mat("console_steel", (0.065, 0.070, 0.080), roughness=0.24, metallic=0.92, bump=0.010)
    red_btn_mat = make_emissive_mat("shutdown_glow", (1.0, 0.14, 0.10), strength=22.0)
    strip_mat = make_emissive_mat("strip_glow", (0.25, 0.82, 0.92) if variant == "A" else (1.0, 0.64, 0.20), strength=5.5)

    # --- BUILD AETHER (2.00m heroic sculpted humanoid via sand3d) ---
    # 1. Sculpted Athletic Torso (chest z=1.04..1.56)
    torso = s3d.loft(
        "aether_torso",
        s3d.station(1.04, 0.32, 0.21, n=2.5),
        s3d.station(1.18, 0.37, 0.24, n=2.6),
        s3d.station(1.36, 0.51, 0.29, n=2.9, taper=-0.10),
        s3d.station(1.49, 0.55, 0.27, n=3.0, taper=-0.08),
        s3d.station(1.56, 0.37, 0.21, n=2.6),
    )
    assign_mat(torso, shell_mat)

    # Subtle sculpted pectoral breastplate plates (L & R)
    for side, sx in (("L", -1.0), ("R", 1.0)):
        pec = s3d.box(f"pec_{side}", 0.18, 0.045, 0.16)
        pec = s3d.fillet(pec, 0.016)
        pec.location = (sx * 0.115, -0.132, 1.32)
        pec.rotation_euler = (math.radians(-6), 0, sx * math.radians(14))
        assign_mat(pec, shell_mat)

    # Sternum obsidian recess + glowing gold core
    sternum_slot = s3d.box("sternum_slot", 0.055, 0.035, 0.23)
    sternum_slot = s3d.fillet(sternum_slot, 0.008)
    sternum_slot.location = (0.0, -0.140, 1.24)
    assign_mat(sternum_slot, joint_mat)

    core = s3d.cylinder("aether_core", 0.040, 0.022)
    core.rotation_euler = (math.radians(90), 0, 0)
    core.location = (0.0, -0.152, 1.38)
    assign_mat(core, core_mat)

    core_ring = s3d.torus("core_ring", 0.048, 0.007)
    core_ring.rotation_euler = (math.radians(90), 0, 0)
    core_ring.location = (0.0, -0.152, 1.38)
    assign_mat(core_ring, accent_mat)

    # 2. High Sculpted Collar & Segmented Obsidian Neck
    collar = s3d.loft(
        "aether_collar",
        s3d.station(1.53, 0.31, 0.22, n=2.5),
        s3d.station(1.61, 0.22, 0.18, n=2.3),
    )
    assign_mat(collar, shell_mat)

    neck = s3d.cylinder("aether_neck", 0.118, 0.13)
    neck.location = (0.0, 0.0, 1.58)
    assign_mat(neck, joint_mat)

    for i, z_r in enumerate((1.61, 1.645, 1.68)):
        rg = s3d.torus(f"neck_ring_{i}", 0.125, 0.008)
        rg.location = (0.0, 0.0, z_r)
        assign_mat(rg, accent_mat)

    # 3. HEAD ASSEMBLY (built at LOCAL z=0..0.32 so rotation pivots cleanly on the neck joint!)
    head_pivot = bpy.data.objects.new("head_pivot", None)
    bpy.context.collection.objects.link(head_pivot)
    head_pivot.location = (0.0, -0.005, 1.675)

    # Sculpted human-proportioned helmet (tapered chin -> strong jaw -> cheek/brow -> smooth dome)
    head = s3d.loft(
        "aether_head",
        s3d.station(0.00, 0.105, 0.135, y=-0.020, n=2.3),   # chin
        s3d.station(0.06, 0.158, 0.190, y=-0.015, n=2.4, taper=0.14),  # jawline
        s3d.station(0.14, 0.185, 0.225, y=-0.008, n=2.5, taper=0.12),  # cheekbones
        s3d.station(0.20, 0.192, 0.232, y=-0.005, n=2.5, taper=0.10),  # brow
        s3d.station(0.27, 0.172, 0.212, y=0.004, n=2.2),              # upper cranium
        s3d.station(0.32, 0.090, 0.110, y=0.010, n=2.0),              # crown
    )
    assign_mat(head, shell_mat)
    head.parent = head_pivot

    # Dark recessed visor wrap (slightly wider than head at z=0.148..0.192 so zero z-fighting!)
    visor_band = s3d.loft(
        "visor_band",
        s3d.station(0.148, 0.194, 0.234, y=-0.011, n=2.5, taper=0.12),
        s3d.station(0.192, 0.198, 0.238, y=-0.011, n=2.5, taper=0.10),
    )
    assign_mat(visor_band, joint_mat)
    visor_band.parent = head_pivot

    # Crisp luminous visor inset flush on the front of visor_band (y = -0.128)
    if variant == "A":
        visor = s3d.box("aether_visor", 0.142, 0.022, 0.013)
        visor = s3d.fillet(visor, 0.004)
        visor.location = (0.0, -0.127, 0.163)
        assign_mat(visor, visor_mat)
        visor.parent = head_pivot
    else:
        visor = s3d.cylinder("aether_visor", 0.038, 0.024)
        visor.rotation_euler = (math.radians(90), 0, 0)
        visor.location = (0.0, -0.122, 0.170)
        assign_mat(visor, visor_mat)
        visor.parent = head_pivot
        v_bar = s3d.box("visor_trim", 0.150, 0.018, 0.005)
        v_bar.location = (0.0, -0.128, 0.168)
        assign_mat(v_bar, accent_mat)
        v_bar.parent = head_pivot

    # Subtle ear/temple gold accents on both sides of head
    for side, sx in (("L", -1.0), ("R", 1.0)):
        ear = s3d.cylinder(f"temple_{side}", 0.042, 0.016)
        ear.rotation_euler = (0, math.radians(90), 0)
        ear.location = (sx * 0.096, 0.005, 0.168)
        assign_mat(ear, accent_mat)
        ear.parent = head_pivot

    # Now tilt head cleanly around its neck joint!
    head_pivot.rotation_euler = (math.radians(-4), math.radians(4.5), math.radians(-8))

    # 4. Pelvis, Shoulders, Arms & Legs
    pelvis = s3d.loft(
        "aether_pelvis",
        s3d.station(0.84, 0.35, 0.22, n=2.5),
        s3d.station(1.05, 0.33, 0.22, n=2.5),
    )
    assign_mat(pelvis, joint_mat)

    for side, sx in (("L", -1.0), ("R", 1.0)):
        pauldron = s3d.dome(f"pauldron_{side}", 0.22, 0.135)
        pauldron.location = (sx * 0.29, 0.0, 1.43)
        pauldron.rotation_euler = (0, sx * math.radians(28), 0)
        assign_mat(pauldron, shell_mat)

        sh_joint = s3d.sphere(f"shoulder_joint_{side}", 0.138)
        sh_joint.location = (sx * 0.275, 0.0, 1.38)
        assign_mat(sh_joint, joint_mat)

        arm = s3d.loft(
            f"upper_arm_{side}",
            s3d.station(1.06, 0.115, 0.115, x=sx * 0.335, y=-0.01, n=2.2),
            s3d.station(1.42, 0.140, 0.140, x=sx * 0.295, y=0.0, n=2.2),
        )
        assign_mat(arm, shell_mat)

        elbow = s3d.sphere(f"elbow_{side}", 0.102)
        elbow.location = (sx * 0.338, -0.012, 1.02)
        assign_mat(elbow, joint_mat)

        forearm = s3d.loft(
            f"forearm_{side}",
            s3d.station(0.75, 0.088, 0.092, x=sx * 0.355, y=-0.06, n=2.2),
            s3d.station(1.06, 0.105, 0.105, x=sx * 0.335, y=-0.01, n=2.2),
        )
        assign_mat(forearm, shell_mat)

        leg = s3d.loft(
            f"leg_{side}",
            s3d.station(0.0, 0.115, 0.13, x=sx * 0.13, n=2.3),
            s3d.station(0.45, 0.135, 0.145, x=sx * 0.125, n=2.2),
            s3d.station(0.86, 0.165, 0.175, x=sx * 0.12, n=2.2),
        )
        assign_mat(leg, shell_mat)

    # --- BUILD 2034 CONTAINMENT LAB ---
    floor = s3d.box("lab_floor", 14.0, 14.0, 0.08)
    floor.location = (0.0, 0.0, -0.08)
    assign_mat(floor, floor_mat)

    back_wall = s3d.box("back_wall", 14.0, 0.20, 5.5)
    back_wall.location = (0.0, 3.2, 0.0)
    assign_mat(back_wall, wall_mat)

    for i, px in enumerate((-3.2, -1.5, 1.5, 3.2)):
        pil = s3d.box(f"pilaster_{i}", 0.18, 0.24, 5.5)
        pil.location = (px, 2.95, 0.0)
        assign_mat(pil, frame_mat)

    # Subtle recessed vertical light strips on back architectural bays
    for i, lx in enumerate((-1.36, 1.36)):
        strip = s3d.box(f"wall_strip_{i}", 0.022, 0.018, 3.6)
        strip.location = (lx, 3.04, 0.2)
        assign_mat(strip, strip_mat)

    # Foreground right: Beveled steel Emergency Override Console + glowing red SHUTDOWN button
    pedestal = s3d.box("override_pedestal", 0.38, 0.30, 1.02)
    pedestal = s3d.chamfer(pedestal, 0.016)
    pedestal.location = (0.64, -1.52, 0.0)
    pedestal.rotation_euler = (0, 0, math.radians(-24))
    assign_mat(pedestal, console_mat)

    btn_bezel = s3d.cylinder("shutdown_bezel", 0.105, 0.020)
    btn_bezel.location = (0.64, -1.52, 1.022)
    assign_mat(btn_bezel, joint_mat)

    btn = s3d.cylinder("shutdown_button", 0.078, 0.032)
    btn.location = (0.64, -1.52, 1.040)
    assign_mat(btn, red_btn_mat)

    # --- VOLUMETRIC AIR BOX (bottom at z=0.04 so zero z-fighting with floor!) + CINEMATIC LIGHTING ---
    def add_spot(name, loc, target, energy, deg, color, shadow=False, vol=1.0, soft=0.14):
        ld = bpy.data.lights.new(name, "SPOT")
        ld.energy = energy
        ld.color = color
        ld.spot_size = math.radians(deg)
        ld.spot_blend = 0.48
        ld.shadow_soft_size = soft
        ld.use_shadow = shadow
        ld.volume_factor = vol
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    add_spot("beam_key", (0.18, -0.35, 3.90), (0.0, 0.0, 1.45), 980.0, 34.0, beam_color, shadow=True, vol=5.2, soft=0.18)
    add_spot("rim_back", (1.90, 1.50, 2.55), (0.0, 0.0, 1.65), 680.0, 42.0, rim_color, shadow=False, vol=0.0, soft=0.24)
    add_spot("face_fill", (-1.20, -1.85, 1.60), (0.0, 0.0, 1.75), 115.0, 48.0, (0.85, 0.92, 0.98), shadow=False, vol=0.0, soft=0.35)
    add_spot("console_red", (0.64, -1.52, 1.32), (0.64, -1.52, 1.02), 36.0, 58.0, (1.0, 0.16, 0.12), shadow=False, vol=0.0, soft=0.08)

    air_box = s3d.box("air_volume", 6.0, 5.2, 4.2)
    air_box.location = (0.0, 0.2, 0.04)
    air_mat = bpy.data.materials.new("air_vol_mat")
    air_mat.use_nodes = True
    nt = air_mat.node_tree
    nt.nodes.clear()
    a_out = nt.nodes.new("ShaderNodeOutputMaterial")
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (*beam_color, 1.0)
    vs.inputs["Density"].default_value = 0.042
    vs.inputs["Anisotropy"].default_value = 0.45
    nt.links.new(vs.outputs["Volume"], a_out.inputs["Volume"])
    assign_mat(air_box, air_mat)
    air_box.visible_shadow = False

    world = bpy.data.worlds.new("LabWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.008, 0.011, 0.015, 1.0)
        bg.inputs["Strength"].default_value = 0.35

    # Camera: 42mm medium hero framing showing AETHER left-center + foreground red SHUTDOWN console bottom-right
    cam_d = bpy.data.cameras.new("HeroCam")
    cam_d.lens = 42.0
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = 3.25
    cam_d.dof.aperture_fstop = 2.8
    cam_o = bpy.data.objects.new("HeroCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_loc = V((-0.36, -3.20, 1.52))
    cam_tgt = V((0.14, -0.10, 1.46))
    cam_o.location = cam_loc
    cam_o.rotation_euler = (cam_tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_o

    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 24
    sc.eevee.use_raytracing = True
    sc.eevee.ray_tracing_options.trace_max_roughness = 0.25
    sc.eevee.volumetric_tile_size = "4"
    sc.eevee.volumetric_samples = 48
    sc.eevee.use_volume_custom_range = True
    sc.eevee.volumetric_start = 0.2
    sc.eevee.volumetric_end = 10.0
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"

    setup_compositor(bloom=0.35, lift=grade_lift, gain=grade_gain, sat=1.06, vig=0.44)

    if save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(save_blend))

    sc.render.resolution_x = 1280
    sc.render.resolution_y = 720
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    print(f"RENDER_OK Variant {variant} -> {out_png}")


build_and_render("A", REVIEW / "aether_look_a.png", save_blend=EP / "blender" / "aether_look_a.blend")
build_and_render("B", REVIEW / "aether_look_b.png", save_blend=EP / "blender" / "aether_look_b.blend")
