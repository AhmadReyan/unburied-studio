"""Build the reusable set library: studio/sets/<name>.blend

  blender -b --python studio/sets/build_sets.py -- [workshop museum lab]

Every set is centred on the origin, the "stage" faces -Y (cameras sit at negative Y looking +Y), the floor is
Z=0 and characters stand around (0, 0). Each set has one motivated key light, warm practicals and worn
materials (noise bump + roughness variation). Objects carry no animation, so build_scene.py can append a set
into any episode at an X offset. Surfaces characters/props use:
  workshop: table top at (0.9, 0.4, 0.95); furnace mouth at (-2.2, 2.4, 0.9)
  museum:   plinth top at (0, 0.8, 1.10)
  lab:      bench top at (0.9, 0.3, 0.90); monitor screen centre at (1.7, 0.55, 1.25)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy

OUT = Path(__file__).resolve().parent


def reset() -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {
        i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
    world = bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.01, 0.012, 0.016, 1)
    bg.inputs["Strength"].default_value = 0.3
    return sc


def worn(name, rgb, rough=0.6, metal=0.0, bump=0.12, scale=9.0, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.7
    ramp.color_ramp.elements[0].color = (0.8, 0.8, 0.8, 1)
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1)
    mixc = nt.nodes.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    mixc.blend_type = "MULTIPLY"  # was MIX at 0.35 toward light grey: every set material lost ~35 % of its saturation
    mixc.inputs["Factor"].default_value = 1.0
    mixc.inputs[6].default_value = (*rgb, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mixc.inputs[7])
    nt.links.new(mixc.outputs[2], b.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    rr = nt.nodes.new("ShaderNodeMath")
    rr.operation = "MULTIPLY_ADD"
    rr.inputs[1].default_value = 0.25
    rr.inputs[2].default_value = rough - 0.12
    nt.links.new(noise.outputs["Fac"], rr.inputs[0])
    nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    return m


def box(name, loc, size, mat, bevel=0.01):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments = bevel, 3
    o.data.materials.append(mat)
    return o


def cyl(name, loc, r, h, mat, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(loc[0], loc[1], loc[2] + h / 2))
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    return o


def light(name, kind, loc, energy, color, size=1.0, rot=None, spot=45.0):
    bpy.ops.object.light_add(type=kind, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.data.energy, o.data.color = energy, color
    if kind == "AREA":
        o.data.size = size
    if kind == "SPOT":
        o.data.spot_size = math.radians(spot)
        o.data.spot_blend = 0.5
        o.data.shadow_soft_size = 0.3
    if kind == "POINT":
        o.data.shadow_soft_size = size
    if rot:
        o.rotation_euler = rot
    return o


def aim(obj, target):
    d = (bpy.mathutils.Vector(target) - obj.location) if hasattr(bpy, "mathutils") else None
    from mathutils import Vector
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def skydome(color=(0.45, 0.62, 0.85), strength=1.0, radius=70.0, horizon=(0.75, 0.80, 0.86)):
    """An inverted emissive sphere so an exterior set brings its own sky (scene worlds are not appended)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=radius, location=(0, 0, -2))
    d = bpy.context.active_object
    d.name = "SkyDome"
    m = bpy.data.materials.new("Sky")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.48, (*horizon, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.75, (*color, 1)
    nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    m.use_backface_culling = False
    d.data.materials.append(m)
    if hasattr(d, "visible_shadow"):
        d.visible_shadow = False
    return d


def room(floor_mat, wall_mat, depth=4.0, width=12.0, height=5.0):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    f = bpy.context.active_object
    f.name = "Floor"
    f.scale = (width * 2, 20, 1)
    bpy.ops.object.transform_apply(scale=True)
    f.data.materials.append(floor_mat)
    box("BackWall", (0, depth, height / 2), (width, 0.3, height), wall_mat, bevel=0)
    box("LeftWall", (-width / 2, depth / 2 - 2, height / 2), (0.3, depth + 6, height), wall_mat, bevel=0)
    box("RightWall", (width / 2, depth / 2 - 2, height / 2), (0.3, depth + 6, height), wall_mat, bevel=0)


def build_workshop():
    reset()
    stone = worn("Stone", (0.22, 0.19, 0.16), 0.75, scale=6, bump=0.25)
    plaster = worn("Plaster", (0.24, 0.16, 0.11), 0.85, scale=4, bump=0.18)
    wood = worn("Wood", (0.30, 0.17, 0.08), 0.55, scale=14, bump=0.1)
    brick = worn("Brick", (0.25, 0.14, 0.10), 0.8, scale=10, bump=0.3)
    iron = worn("Iron", (0.08, 0.08, 0.09), 0.5, 0.8, scale=20)
    room(stone, plaster, depth=4.0)
    # furnace: brick block with a glowing mouth
    brick = worn("Brick", (0.17, 0.08, 0.06), 0.85, scale=10, bump=0.3)
    soot = worn("Soot", (0.01, 0.01, 0.01), 0.95, scale=5, bump=0.1)
    # furnace: brick block with a recessed dark mouth and glowing embers deep inside
    for dx in (-0.75, 0.75):
        box(f"FurnaceSide{dx}", (-2.2 + dx, 2.9, 0.9), (0.45, 1.4, 1.8), brick, bevel=0.03)
    box("FurnaceTop", (-2.2, 2.9, 1.5), (1.6, 1.4, 0.6), brick, bevel=0.03)
    box("FurnaceBottom", (-2.2, 2.9, 0.3), (1.6, 1.4, 0.6), brick, bevel=0.03)
    box("FurnaceBack", (-2.2, 3.5, 0.9), (1.6, 0.2, 1.8), brick, bevel=0.03)
    box("FurnaceFloor", (-2.2, 2.95, 0.62), (0.7, 1.1, 0.04), soot, bevel=0)
    box("FurnaceEmbers", (-2.2, 3.35, 0.65), (0.6, 0.15, 0.1), worn("Ember", (0.3, 0.06, 0.0), 1.0, emit=((1.0, 0.32, 0.06), 4.0)), bevel=0)
    cyl("Chimney", (-2.2, 3.2, 1.8), 0.25, 3.0, brick)
    light("FurnaceLight", "POINT", (-2.2, 2.9, 0.8), 90, (1.0, 0.45, 0.12), size=0.4)
    # work table and tools
    box("TableTop", (0.9, 0.4, 0.92), (1.9, 0.9, 0.06), wood, bevel=0.01)
    for dx in (-0.8, 0.8):
        for dy in (-0.35, 0.35):
            box(f"Leg{dx}{dy}", (0.9 + dx, 0.4 + dy, 0.45), (0.08, 0.08, 0.9), wood, bevel=0)
    cyl("Pipe", (1.5, 0.55, 0.95), 0.012, 1.1, iron, verts=12).rotation_euler = (0, math.radians(80), 0.4)
    # shelf with glass vessels on the back wall
    box("Shelf", (1.5, 3.75, 2.0), (3.0, 0.35, 0.05), wood)
    glass = worn("ShelfGlass", (0.5, 0.65, 0.45), 0.08, scale=3, bump=0.02)
    glass.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.9
    for i, (r, h) in enumerate(((0.09, 0.22), (0.07, 0.3), (0.11, 0.18), (0.06, 0.26))):
        cyl(f"Vessel{i}", (0.5 + i * 0.6, 3.75, 2.03), r, h, glass)
    # light: tall window key from the left, warm torch practicals
    light("WindowKey", "AREA", (-3.4, 0.6, 3.4), 300, (1.0, 0.72, 0.48), size=2.2, rot=(math.radians(60), 0, math.radians(-75)))
    light("Torch", "POINT", (3.2, 2.6, 2.3), 120, (1.0, 0.6, 0.25), size=0.2)
    light("Fill", "AREA", (2.5, -3.0, 3.0), 40, (0.6, 0.7, 0.9), size=3.0, rot=(math.radians(50), 0, math.radians(35)))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "workshop.blend"))
    print("SET_OK workshop")


def build_museum():
    reset()
    floor = worn("MuseumFloor", (0.06, 0.06, 0.065), 0.18, scale=3, bump=0.03)
    wall = worn("MuseumWall", (0.10, 0.09, 0.09), 0.9, scale=5, bump=0.08)
    stone = worn("PlinthStone", (0.16, 0.15, 0.14), 0.6, scale=8, bump=0.12)
    brass = worn("Brass", (0.75, 0.55, 0.25), 0.35, 0.9, scale=15, bump=0.04)
    room(floor, wall, depth=4.0, width=12)
    box("Plinth", (0, 0.8, 0.55), (0.55, 0.55, 1.1), stone, bevel=0.015)
    box("PlinthTrim", (0, 0.8, 1.095), (0.6, 0.6, 0.02), brass, bevel=0.004)
    # dim exhibit panels on the back wall for depth
    panel = worn("Panel", (0.05, 0.05, 0.06), 0.9, emit=((0.9, 0.8, 0.6), 0.25))
    for x in (-3.2, 3.2):
        box(f"Panel{x}", (x, 3.84, 1.8), (1.6, 0.04, 2.2), panel, bevel=0)
        light(f"PanelSpot{x}", "SPOT", (x, 2.6, 3.9), 300, (1.0, 0.9, 0.75), spot=40)
        aim(bpy.context.active_object, (x, 3.8, 1.8))
    bpy.ops.mesh.primitive_plane_add(size=0.8, location=(0, 0.8, 4.2))
    # key: one spot straight down onto the cup, plus a soft warm rim from behind
    light("CaseSpot", "SPOT", (0.3, 0.2, 3.8), 1000, (1.0, 0.93, 0.82), spot=32)
    aim(bpy.context.active_object, (0, 0.8, 1.2))
    light("Rim", "AREA", (-1.5, 2.8, 2.6), 200, (0.8, 0.85, 1.0), size=1.5, rot=(math.radians(-55), 0, math.radians(-30)))
    light("FloorBounce", "AREA", (0, -2.5, 0.3), 40, (1.0, 0.9, 0.8), size=4.0, rot=(math.radians(-80), 0, 0))
    # gallery key/fill so a large exhibit (Ep03 ship) reads without the exterior suns that used to leak in:
    # warm key front-left and high (same side as the exterior key), cool fill right at ~1:4
    light("HallKey", "AREA", (-4.0, -2.5, 4.6), 900, (1.0, 0.86, 0.68), size=3.0)
    aim(bpy.context.active_object, (0, 2.6, 1.5))
    light("HallFill", "AREA", (4.5, -3.0, 3.0), 220, (0.62, 0.74, 1.0), size=4.0)
    aim(bpy.context.active_object, (0, 2.0, 1.5))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "museum.blend"))
    print("SET_OK museum")


def build_lab():
    reset()
    floor = worn("LabFloor", (0.28, 0.29, 0.31), 0.3, scale=2, bump=0.03)
    wall = worn("LabWall", (0.40, 0.43, 0.47), 0.85, scale=3, bump=0.05)
    bench = worn("BenchTop", (0.12, 0.12, 0.13), 0.62, scale=6, bump=0.05)
    steel = worn("Steel", (0.6, 0.62, 0.65), 0.3, 0.9, scale=12, bump=0.03)
    white = worn("Cabinet", (0.62, 0.63, 0.66), 0.5, scale=5, bump=0.04)
    room(floor, wall, depth=4.0)
    box("Bench", (0.9, 0.3, 0.44), (2.6, 0.9, 0.88), white, bevel=0.01)
    box("BenchTop", (0.9, 0.3, 0.905), (2.7, 0.95, 0.05), bench, bevel=0.008)
    # microscope: base, arm, tube
    dark = worn("ScopeDark", (0.05, 0.05, 0.06), 0.45, scale=10, bump=0.02)
    box("ScopeBase", (0.4, 0.5, 0.95), (0.26, 0.32, 0.05), dark, bevel=0.012)
    box("ScopeArm", (0.4, 0.62, 1.17), (0.07, 0.06, 0.4), dark, bevel=0.012)
    box("ScopeStage", (0.4, 0.5, 1.07), (0.2, 0.16, 0.015), dark, bevel=0.004)
    cyl("ScopeStageDisc", (0.4, 0.5, 1.078), 0.05, 0.004, steel)
    cyl("ScopeObjective", (0.4, 0.5, 1.09), 0.014, 0.06, steel, verts=16)
    head = cyl("ScopeHead", (0.4, 0.56, 1.3), 0.03, 0.14, dark, verts=24)
    head.rotation_euler = (0, 0, 0)
    tube = cyl("ScopeEyepiece", (0.4, 0.41, 1.33), 0.022, 0.22, dark, verts=24)
    tube.rotation_euler = (math.radians(-35), 0, 0)
    cyl("ScopeEyeRing", (0.4, 0.33, 1.42), 0.026, 0.02, steel, verts=24).rotation_euler = (math.radians(-35), 0, 0)
    box("ScopeKnob", (0.49, 0.62, 1.12), (0.03, 0.03, 0.03), steel, bevel=0.006)
    # monitor showing bright particles
    screen = bpy.data.materials.new("Screen")
    screen.use_nodes = True
    nt = screen.node_tree
    sb = nt.nodes["Principled BSDF"]
    sb.inputs["Base Color"].default_value = (0.01, 0.01, 0.02, 1)
    sb.inputs["Roughness"].default_value = 0.6
    sb.inputs["Emission Strength"].default_value = 1.6
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / "textures" / "particles.png"))
    tex.image.pack()
    nt.links.new(tex.outputs["Color"], sb.inputs["Emission Color"])
    box("MonitorBody", (1.7, 0.6, 1.25), (0.78, 0.06, 0.5), worn("MonitorPlastic", (0.08, 0.08, 0.09), 0.5), bevel=0.01)
    box("MonitorScreen", (1.7, 0.565, 1.25), (0.72, 0.005, 0.44), screen, bevel=0)
    box("MonitorStand", (1.7, 0.62, 0.98), (0.2, 0.15, 0.12), steel)
    box("Cabinet", (-2.6, 3.6, 1.0), (1.6, 0.6, 2.0), white, bevel=0.01)
    light("Overhead", "AREA", (0.5, 0.5, 4.2), 90, (0.85, 0.9, 1.0), size=3.5, rot=(0, 0, 0))
    light("DeskLamp", "POINT", (-0.6, 0.9, 1.6), 150, (1.0, 0.75, 0.5), size=0.15)
    light("ScreenGlow", "AREA", (1.7, 0.4, 1.25), 25, (0.3, 0.6, 1.0), size=0.6, rot=(math.radians(90), 0, 0))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "lab.blend"))
    print("SET_OK lab")


BUILDERS = {"workshop": build_workshop, "museum": build_museum, "lab": build_lab}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name in (args or BUILDERS):
        BUILDERS[name]()
