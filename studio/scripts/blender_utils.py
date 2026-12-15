"""Reusable Blender 5.x (EEVEE Next) 2.5D vertical studio utilities.

Run inside Blender Python (`blender -b --python ...`):
- Configures 1080x1920, 30 fps, EEVEE Next optimized for 2 GB VRAM (MX250).
- Imports flat 2D character PNGs as shadeless (Emission) planes with alpha & contact shadow.
- Renders 6-angle hero prop turntables and multi-camera look sheets.
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy


def configure_eevee_vertical(scene: bpy.types.Scene, fps: int = 30, samples: int = 32) -> None:
    """Configure Blender EEVEE Next for crisp, filmic 1080x1920 2.5D renders under 2 GB VRAM."""
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in _available_engines() else "BLENDER_EEVEE"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # EEVEE quality balanced for MX250 2GB VRAM
    eevee = scene.eevee
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = samples
    if hasattr(eevee, "use_raytracing"):
        eevee.use_raytracing = False  # Direct motivated practical lights + soft shadows: cleaner & 3-4x faster on MX250
    if hasattr(eevee, "use_shadows"):
        eevee.use_shadows = True
    if hasattr(eevee, "shadow_pool_size"):
        eevee.shadow_pool_size = "512"  # Prevents shadow buffer overflow at 1080x1920 while staying <2 GB VRAM
    if hasattr(eevee, "shadow_resolution_scale"):
        eevee.shadow_resolution_scale = 0.5
    if hasattr(eevee, "shadow_ray_count"):
        eevee.shadow_ray_count = 1
    if hasattr(eevee, "shadow_step_count"):
        eevee.shadow_step_count = 4

    # Filmic / AgX color management for rich warm lighting
    # view_transform is a dynamic enum: bl_rna enum_items is always ['NONE'], so _has_view_transform() said "no AgX"
    # and every render fell back to Filmic with look None (flat, grey, desaturated). Set it directly.
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.4  # AgX compresses highlights; +0.4 lifts mean luma from ~44 toward the 60/100 reference


def _available_engines() -> set[str]:
    return {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}


def _has_view_transform(scene: bpy.types.Scene, name: str) -> bool:
    items = scene.view_settings.bl_rna.properties["view_transform"].enum_items
    return any(i.identifier == name for i in items)


def add_2d_character_plane(
    name: str,
    image_path: str | Path,
    height_m: float = 1.65,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    add_contact_shadow: bool = True,
) -> bpy.types.Object:
    """Create a strictly shadeless (Emit) 2D character plane + soft floor contact shadow."""
    img = bpy.data.images.load(str(image_path), check_existing=True)
    w_px, h_px = img.size[0] or 1024, img.size[1] or 1024
    aspect = w_px / float(h_px)
    width_m = height_m * aspect

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    # Stand upright on Z=0 with feet touching floor
    obj.scale = (width_m, height_m, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    for v in obj.data.vertices:
        v.co.y += height_m * 0.5
    obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.transform_apply(rotation=True)
    obj.location = location

    # Pure shadeless Emission + Transparent BSDF mixed by image Alpha
    mat = bpy.data.materials.new(name=f"Mat2D_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    emit.inputs["Strength"].default_value = 1.15

    nt.links.new(tex.outputs["Color"], emit.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Dithered (alpha-hashed) transparency writes depth, so depth of field and the contact shadow treat the
    # cut-out as a real surface; "Blend" mode leaves the character blurred at the back wall's distance.
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    elif hasattr(mat, "blend_method"):
        mat.blend_method = "HASHED"
    if hasattr(mat, "shadow_method"):
        mat.shadow_method = "NONE"  # Use dedicated soft contact shadow instead of harsh plane card shadow
    obj.data.materials.append(mat)
    if hasattr(obj, "visible_shadow"):
        obj.visible_shadow = False

    if add_contact_shadow:
        bpy.ops.mesh.primitive_plane_add(
            size=max(0.72, width_m * 0.78),
            location=(location[0], location[1], location[2] + 0.006),
        )
        sh = bpy.context.active_object
        sh.name = f"{name}_ContactShadow"
        sh.scale = (1.0, 0.42, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        sh.parent = obj
        sh.matrix_parent_inverse = obj.matrix_world.inverted()
        if hasattr(sh, "visible_shadow"):
            sh.visible_shadow = False

        smat = bpy.data.materials.new(name=f"MatShadow_{name}")
        snt = smat.node_tree
        snt.nodes.clear()
        sout = snt.nodes.new("ShaderNodeOutputMaterial")
        sbsdf = snt.nodes.new("ShaderNodeBsdfPrincipled")
        sbsdf.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        sbsdf.inputs["Roughness"].default_value = 1.0
        if "Specular IOR Level" in sbsdf.inputs:
            sbsdf.inputs["Specular IOR Level"].default_value = 0.0

        coord = snt.nodes.new("ShaderNodeTexCoord")
        mapping = snt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
        mapping.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
        grad = snt.nodes.new("ShaderNodeTexGradient")
        grad.gradient_type = "QUADRATIC_SPHERE"
        ramp = snt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.85
        ramp.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1.0)

        snt.links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
        snt.links.new(mapping.outputs["Vector"], grad.inputs["Vector"])
        snt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
        snt.links.new(ramp.outputs["Color"], sbsdf.inputs["Alpha"])
        snt.links.new(sbsdf.outputs["BSDF"], sout.inputs["Surface"])
        if hasattr(smat, "surface_render_method"):
            smat.surface_render_method = "DITHERED"
        elif hasattr(smat, "blend_method"):
            smat.blend_method = "HASHED"
        sh.data.materials.append(smat)

    return obj


def setup_camera_dof(cam_obj: bpy.types.Object, focus_target: bpy.types.Object, fstop: float = 2.8) -> None:
    cam = cam_obj.data
    cam.dof.use_dof = True
    cam.dof.focus_object = focus_target
    cam.dof.aperture_fstop = fstop
