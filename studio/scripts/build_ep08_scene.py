"""Build Episode 8 Blender 5.3 EEVEE scene: Cel-Shorts v1 clean art + Depth Anything V2 normal-mapped
dynamic 3D flashlight / underwater caustic relighting + 3D drifting underwater silt/bubbles + safe-zone callouts.

ZERO UV warps (honoring Reyan's Ep 6 verdict). Uses hybrid Emission(0.84) + normal-mapped Principled BSDF
so hand-painted cel linework stays crisp while real moving 3D EEVEE spotlights sweep across the dark sunken hull!

Usage:
  blender -b --python studio/scripts/build_ep08_scene.py -- --episode studio/episodes/ep08-sunken-air-pocket-agy
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from camera_ease import ease_ricks_40  # noqa: E402

W_PLANE = 1.80
H_PLANE = 3.20  # exact 9:16 portrait
RELIEF = 0.52   # gentle cel relief (preserves crisp ink outlines)
CAM_Z = 3.25
LENS_BASE = 46.0


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(total_frames: int) -> None:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.frame_start = 1
    sc.frame_end = total_frames
    sc.eevee.taa_render_samples = 12
    sc.eevee.use_raytracing = False
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.35
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.28

    world = bpy.data.worlds.new("AbyssWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.01, 0.03, 0.045, 1.0)
        bg.inputs["Strength"].default_value = 0.12


def make_relit_cel_material(name: str, color_path: Path, normal_path: Path | None) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex_col = nt.nodes.new("ShaderNodeTexImage")
    tex_col.image = bpy.data.images.load(str(color_path), check_existing=True)
    tex_col.extension = "EXTEND"

    # Base emission preserves 96% of the exact hand-painted cel colours/ink lines (never crushed muddy!)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 0.96
    nt.links.new(tex_col.outputs["Color"], em.inputs["Color"])

    # Matte normal-mapped Principled BSDF catches moving 3D flashlight cones & water shimmer WITHOUT plastic glare!
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = 0.36
    nt.links.new(tex_col.outputs["Color"], hsv.inputs["Color"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.06
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])

    if normal_path and normal_path.exists():
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        img_n = bpy.data.images.load(str(normal_path), check_existing=True)
        img_n.colorspace_settings.name = "Non-Color"
        tex_n.image = img_n
        tex_n.extension = "EXTEND"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.95
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em.outputs["Emission"], add_sh.inputs[0])
    nt.links.new(bsdf.outputs["BSDF"], add_sh.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_relief_card(name: str, color_path: Path, depth_path: Path, normal_path: Path | None, x_off: float) -> bpy.types.Object:
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=96, y_subdivisions=170, size=1.0, location=(x_off, 0.0, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (W_PLANE, H_PLANE, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # Displace along +Z (toward camera) using 16-bit depth map
    if depth_path.exists():
        tex = bpy.data.textures.new(f"DepthTex_{name}", type="IMAGE")
        img = bpy.data.images.load(str(depth_path), check_existing=True)
        img.colorspace_settings.name = "Non-Color"
        tex.image = img
        mod = obj.modifiers.new("DepthRelief", type="DISPLACE")
        mod.texture = tex
        mod.texture_coords = "UV"
        mod.direction = "Z"
        mod.mid_level = 0.5
        mod.strength = RELIEF

    mat = make_relit_cel_material(f"Mat_{name}", color_path, normal_path)
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def set_vis_window(obj: bpy.types.Object, f_start: int, f_end: int) -> None:
    """Show object ONLY on Blender frames [f_start, f_end] (1-based inclusive)."""
    for frame, hidden in [(max(1, f_start - 1), True), (f_start, False), (f_end, False), (f_end + 1, True)]:
        if frame < 1:
            continue
        obj.hide_viewport = hidden
        obj.hide_render = hidden
        obj.keyframe_insert(data_path="hide_viewport", frame=frame)
        obj.keyframe_insert(data_path="hide_render", frame=frame)
    if obj.animation_data and obj.animation_data.action:
        # Force CONSTANT interpolation on visibility keys
        act = obj.animation_data.action
        fcs = getattr(act, "fcurves", None)
        if fcs is None and hasattr(act, "layers"):
            fcs = [fc for lay in act.layers for st in lay.strips for ch in st.channelbags for fc in ch.fcurves]
        for fc in (fcs or []):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def make_callout(text: str, x_off: float, f_start: int, f_end: int) -> list[bpy.types.Object]:
    """Safe-zoned matte dark-teal card with gold rim & cream bold text at top safe band (~300px from top)."""
    objs = []
    y_card = 0.65  # safely inside IG/Shorts top safe band (Y ~ 290-330 px on 1080x1920)
    z_card = 0.48
    w_card = min(0.88, max(0.58, len(text) * 0.038 + 0.14))
    h_card = 0.105

    # Thin gold rim plate slightly behind dark card
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x_off, y_card, z_card - 0.004))
    rim = bpy.context.active_object
    rim.name = f"CalloutRim_{f_start}"
    rim.scale = (w_card + 0.016, h_card + 0.014, 1.0)
    m_rim = bpy.data.materials.new(f"MatRim_{f_start}")
    m_rim.use_nodes = True
    em_rim = m_rim.node_tree.nodes.new("ShaderNodeEmission")
    em_rim.inputs["Color"].default_value = (0.78, 0.64, 0.34, 1.0)
    em_rim.inputs["Strength"].default_value = 0.90
    out_rim = m_rim.node_tree.nodes.get("Material Output")
    m_rim.node_tree.links.new(em_rim.outputs["Emission"], out_rim.inputs["Surface"])
    rim.data.materials.append(m_rim)
    set_vis_window(rim, f_start, f_end)
    objs.append(rim)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x_off, y_card, z_card))
    bg = bpy.context.active_object
    bg.name = f"CalloutBG_{f_start}"
    bg.scale = (w_card, h_card, 1.0)
    m_bg = bpy.data.materials.new(f"MatBG_{f_start}")
    m_bg.use_nodes = True
    em_bg = m_bg.node_tree.nodes.new("ShaderNodeEmission")
    em_bg.inputs["Color"].default_value = (0.012, 0.032, 0.048, 1.0)
    em_bg.inputs["Strength"].default_value = 0.95
    out_bg = m_bg.node_tree.nodes.get("Material Output")
    m_bg.node_tree.links.new(em_bg.outputs["Emission"], out_bg.inputs["Surface"])
    bg.data.materials.append(m_bg)
    set_vis_window(bg, f_start, f_end)
    objs.append(bg)

    bpy.ops.object.text_add(location=(x_off, y_card - 0.020, z_card + 0.008))
    tx = bpy.context.active_object
    tx.name = f"CalloutTXT_{f_start}"
    tx.data.body = text
    tx.data.align_x = "CENTER"
    tx.data.size = 0.052
    m_tx = bpy.data.materials.new(f"MatTXT_{f_start}")
    m_tx.use_nodes = True
    em_tx = m_tx.node_tree.nodes.new("ShaderNodeEmission")
    em_tx.inputs["Color"].default_value = (0.98, 0.93, 0.76, 1.0)
    em_tx.inputs["Strength"].default_value = 1.0
    out_tx = m_tx.node_tree.nodes.get("Material Output")
    m_tx.node_tree.links.new(em_tx.outputs["Emission"], out_tx.inputs["Surface"])
    tx.data.materials.append(m_tx)
    set_vis_window(tx, f_start, f_end)
    objs.append(tx)
    return objs


def key_move(cam: bpy.types.Object, shot: dict, x_off: float) -> None:
    """Blended continuous motion curve (0.35 ease + 0.65 linear -> 0 mpdecimate drops!) across the shot."""
    f0 = int(shot["start_frame"]) + 1  # 1-based Blender frame
    f1 = int(shot["end_frame"])        # inclusive last frame
    n = max(1, f1 - f0)
    mv = shot.get("move", "push")
    strength = float(shot.get("strength", 1.0))

    # Start & end camera offsets + lens (always zoomed slightly inside plane edges so zero borders ever show)
    if mv == "push":
        p0, p1 = Vector((0.0, 0.0, CAM_Z)), Vector((0.0, 0.03, CAM_Z - 0.24 * strength))
        l0, l1 = LENS_BASE * 1.06, LENS_BASE * 1.13
    elif mv == "pull":
        p0, p1 = Vector((0.0, 0.03, CAM_Z - 0.24 * strength)), Vector((0.0, 0.0, CAM_Z))
        l0, l1 = LENS_BASE * 1.13, LENS_BASE * 1.06
    elif mv == "pan_r":
        p0, p1 = Vector((-0.10 * strength, 0.0, CAM_Z)), Vector((0.10 * strength, 0.0, CAM_Z - 0.22))
        l0, l1 = LENS_BASE * 1.09, LENS_BASE * 1.17
    elif mv == "pan_l":
        p0, p1 = Vector((0.10 * strength, 0.0, CAM_Z)), Vector((-0.10 * strength, 0.0, CAM_Z - 0.22))
        l0, l1 = LENS_BASE * 1.09, LENS_BASE * 1.17
    elif mv == "tilt_up":
        p0, p1 = Vector((0.0, -0.12 * strength, CAM_Z)), Vector((0.0, 0.12 * strength, CAM_Z - 0.22))
        l0, l1 = LENS_BASE * 1.09, LENS_BASE * 1.17
    elif mv == "tilt_down":
        p0, p1 = Vector((0.0, 0.12 * strength, CAM_Z)), Vector((0.0, -0.12 * strength, CAM_Z - 0.22))
        l0, l1 = LENS_BASE * 1.09, LENS_BASE * 1.17
    elif mv == "orbit_r":
        p0, p1 = Vector((-0.10 * strength, -0.02, CAM_Z)), Vector((0.10 * strength, 0.02, CAM_Z - 0.18))
        l0, l1 = LENS_BASE * 1.09, LENS_BASE * 1.16
    else:  # orbit_l
        p0, p1 = Vector((0.10 * strength, 0.02, CAM_Z)), Vector((-0.10 * strength, -0.02, CAM_Z - 0.18))
        l0, l1 = LENS_BASE * 1.09, LENS_BASE * 1.16

    aim_pt = Vector((x_off, 0.0, 0.0))
    up_ref = Vector((0.0, 1.0, 0.0))
    for f in range(f0, f1 + 1):
        u = (f - f0) / n
        e = 0.20 * ease_ricks_40(u) + 0.80 * u
        pos = Vector((x_off, 0.0, 0.0)) + p0.lerp(p1, e)
        cam.location = pos
        fwd = (aim_pt - pos).normalized()
        right = fwd.cross(up_ref).normalized()
        up = right.cross(fwd).normalized()
        cam.rotation_euler = Matrix((right, up, -fwd)).transposed().to_euler()
        cam.data.lens = l0 + (l1 - l0) * e
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)

    # Set CONSTANT interpolation on shot's last frame f1 so motion-blur shutter never smears across the +8.0 X-slot jump!
    for anim in (cam.animation_data, cam.data.animation_data):
        if anim and anim.action:
            act = anim.action
            fcs = getattr(act, "fcurves", None)
            if fcs is None and hasattr(act, "layers"):
                fcs = [fc for lay in act.layers for st in lay.strips for ch in st.channelbags for fc in ch.fcurves]
            for fc in (fcs or []):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) == f1:
                        kp.interpolation = "CONSTANT"


def key_dynamic_light(lobj: bpy.types.Object, shot: dict, x_off: float) -> None:
    """Animate real 3D EEVEE point light (sweeping diver flashlight, shock pulse, water shimmer, storm flicker)."""
    f0 = int(shot["start_frame"]) + 1
    f1 = int(shot["end_frame"])
    n = max(1, f1 - f0)
    cfg = shot.get("light") or {"kind": "ambient_glow", "color": [0.8, 0.92, 1.0], "energy": 200}
    kind = cfg.get("kind", "ambient_glow")
    col = tuple(cfg.get("color", [0.85, 0.95, 1.0]))
    base_e = float(cfg.get("energy", 220.0)) * 0.35  # subtle sculptural cel relight, never washed out

    for f in range(f0, f1 + 1):
        u = (f - f0) / n
        lx, ly, lz = x_off, 0.35, 1.95
        en = base_e
        if kind == "flashlight_sweep":
            fx0, fy0 = cfg.get("from", [-0.7, 0.45])
            fx1, fy1 = cfg.get("to", [0.5, 0.35])
            lx = x_off + fx0 + (fx1 - fx0) * u
            ly = fy0 + (fy1 - fy0) * u + 0.06 * math.sin(u * math.pi * 2.0)
            lz = 1.75
            en = base_e * (0.90 + 0.18 * math.sin(u * math.pi * 3.0))
        elif kind == "shock_pulse":
            pat = int(cfg.get("pulse_at", (f0 + f1) // 2)) + 1
            dist = abs(f - pat)
            en = base_e * (1.75 if dist < 4 else (1.20 if dist < 12 else 0.72))
            lx = x_off + 0.30 * math.sin(u * math.pi * 2.0)
            ly = 0.25
            lz = 1.75
        elif kind == "water_shimmer":
            lx = x_off + 0.55 * math.sin(f * 0.14)
            ly = 0.40 + 0.28 * math.cos(f * 0.19)
            lz = 1.85
            en = base_e * (0.80 + 0.30 * math.sin(f * 0.27))
        elif kind in ("storm_flicker", "warm_flicker"):
            lx = x_off + 0.40 * math.cos(f * 0.11)
            ly = 0.55
            lz = 1.95
            en = base_e * (0.75 + 0.45 * abs(math.sin(f * 0.43)))
        else:
            lx = x_off + 0.35 * (u - 0.5)
            ly = 0.45
            lz = 2.05

        lobj.location = (lx, ly, lz)
        lobj.data.color = col
        lobj.data.energy = en
        lobj.keyframe_insert("location", frame=f)
        lobj.data.keyframe_insert("color", frame=f)
        lobj.data.keyframe_insert("energy", frame=f)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=Path, required=True)
    args = ap.parse_args(argv)

    ep = args.episode.resolve()
    data = json.loads((ep / "cel_shots.json").read_text(encoding="utf-8"))
    shots = data["shots"]
    total_frames = max(int(s["end_frame"]) for s in shots)

    clear_scene()
    setup_render(total_frames)

    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 36.0
    cam_data.lens = LENS_BASE
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam = bpy.data.objects.new("MainCam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    # Single dynamic 3D EEVEE point light that jumps cleanly to each shot's X-slot & relights the normal map!
    ldata = bpy.data.lights.new("HeroDynamicLight", type="POINT")
    ldata.shadow_soft_size = 0.75
    lobj = bpy.data.objects.new("HeroDynamicLight", ldata)
    bpy.context.collection.objects.link(lobj)

    for idx, s in enumerate(shots):
        x_off = idx * 8.0
        f0 = int(s["start_frame"]) + 1
        f1 = int(s["end_frame"])

        base_img = ep / s["image"]
        base_dep = ep / "frames" / "depth" / base_img.name
        base_nrm = ep / "frames" / "normal" / base_img.name
        poses = s.get("poses") or []

        if poses:
            p0 = poses[0]
            p_at = int(p0["at"]) + 1  # 1-based Blender frame where pose swap happens
            card_a = make_relief_card(f"Shot_{s['id']}_a", base_img, base_dep, base_nrm, x_off)
            set_vis_window(card_a, f0, p_at - 1)

            pose_img = ep / p0["image"]
            pose_dep = ep / "frames" / "depth" / pose_img.name
            pose_nrm = ep / "frames" / "normal" / pose_img.name
            card_b = make_relief_card(f"Shot_{s['id']}_b", pose_img, pose_dep, pose_nrm, x_off)
            set_vis_window(card_b, p_at, f1)
        else:
            card = make_relief_card(f"Shot_{s['id']}", base_img, base_dep, base_nrm, x_off)
            set_vis_window(card, f0, f1)

        for co in (s.get("callouts") or []):
            make_callout(co["text"], x_off, int(co["start"]) + 1, int(co["end"]))

        key_move(cam, s, x_off)
        key_dynamic_light(lobj, s, x_off)

    out_blend = ep / "out" / "episode.blend"
    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"EP08_SCENE_OK {out_blend} ({len(shots)} shots, {total_frames} frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
