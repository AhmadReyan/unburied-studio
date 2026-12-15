"""Hero props for episode 2: the dichroic cage cup and a lateral-flow test stick.

  blender -b --python studio/props/build_cup.py

Writes studio/props/cup.blend with two variants (objects named cup__green_* and cup__red_*; build_scene.py
shows one variant per shot) and studio/props/teststick.blend. Pivot of every prop is at its base (Z=0) so a
shot's `@x,y,z` puts it on a surface.
"""
from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy

OUT = Path(__file__).resolve().parent


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def glass(name, rgb, emit=None, rough=0.06):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Transmission Weight"].default_value = 0.85
    b.inputs["IOR"].default_value = 1.5
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    return m


def cup_body(name, mat):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=64, radius1=0.055, radius2=0.105, depth=0.165)
    top = max(bm.faces, key=lambda f: f.calc_center_median().z)
    bmesh.ops.delete(bm, geom=[top], context="FACES_ONLY")
    for v in bm.verts:
        v.co.z += 0.165 / 2 + 0.02
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    sol = o.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.006
    o.modifiers.new("Smooth", "SUBSURF").levels = 2
    for p in mesh.polygons:
        p.use_smooth = True
    o.data.materials.append(mat)
    return o


def cup_cage(name, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0, 0, 0.11))
    o = bpy.context.active_object
    o.name = name
    o.scale = (0.112, 0.112, 0.085)
    bpy.ops.object.transform_apply(scale=True)
    # keep the cage open at the top and bottom
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 0.175 or f.calc_center_median().z < 0.055], context="FACES")
    bmesh.update_edit_mesh(o.data)
    bpy.ops.object.mode_set(mode="OBJECT")
    w = o.modifiers.new("Wire", "WIREFRAME")
    w.thickness = 0.007
    w.use_even_offset = True
    o.modifiers.new("Smooth", "SUBSURF").levels = 1
    o.data.materials.append(mat)
    return o


def cup_foot(name, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.05, depth=0.02, location=(0, 0, 0.01))
    o = bpy.context.active_object
    o.name = name
    bv = o.modifiers.new("Bevel", "BEVEL")
    bv.width, bv.segments = 0.004, 3
    o.data.materials.append(mat)
    return o


def build_cup():
    reset()
    green = glass("CupGreen", (0.30, 0.72, 0.42), emit=((0.1, 0.35, 0.15), 0.25))
    red = glass("CupRed", (0.85, 0.10, 0.06), emit=((1.0, 0.12, 0.04), 2.2), rough=0.08)
    brass = bpy.data.materials.new("CupBrass")
    brass.use_nodes = True
    b = brass.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.7, 0.5, 0.22, 1)
    b.inputs["Metallic"].default_value = 0.9
    b.inputs["Roughness"].default_value = 0.35
    for variant, mat in (("green", green), ("red", red)):
        cup_body(f"cup__{variant}_body", mat)
        cup_cage(f"cup__{variant}_cage", mat)
        cup_foot(f"cup__{variant}_foot", brass)
    # the red variant carries its own backlight: a warm lamp behind the cup
    bpy.ops.object.light_add(type="POINT", location=(0.0, 0.35, 0.12))
    lamp = bpy.context.active_object
    lamp.name = "cup__red_light"
    lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = 180, (1.0, 0.45, 0.2), 0.08
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "cup.blend"))
    print("PROP_OK cup")


def build_teststick():
    reset()
    white = bpy.data.materials.new("StickWhite")
    white.use_nodes = True
    white.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.92, 0.92, 0.9, 1)
    white.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45
    pink = bpy.data.materials.new("StickPink")
    pink.use_nodes = True
    pb = pink.node_tree.nodes["Principled BSDF"]
    pb.inputs["Base Color"].default_value = (0.95, 0.25, 0.5, 1)
    window = bpy.data.materials.new("StickWindow")
    window.use_nodes = True
    window.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.98, 0.98, 0.98, 1)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.01))
    o = bpy.context.active_object
    o.name = "teststick_body"
    o.scale = (0.14, 0.022, 0.02)
    bpy.ops.object.transform_apply(scale=True)
    o.modifiers.new("Bevel", "BEVEL").width = 0.008
    o.modifiers["Bevel"].segments = 4
    o.data.materials.append(white)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.02, 0, 0.0205))
    w = bpy.context.active_object
    w.name = "teststick_window"
    w.scale = (0.045, 0.012, 0.001)
    bpy.ops.object.transform_apply(scale=True)
    w.data.materials.append(window)
    for i, x in enumerate((0.008, 0.03)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, 0.0212))
        l = bpy.context.active_object
        l.name = f"teststick_line{i}"
        l.scale = (0.003, 0.011, 0.001)
        bpy.ops.object.transform_apply(scale=True)
        l.data.materials.append(pink)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "teststick.blend"))
    print("PROP_OK teststick")


if __name__ == "__main__":
    build_cup()
    build_teststick()
