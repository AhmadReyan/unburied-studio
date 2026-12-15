"""Episode 3 sets: harbour quay, ship deck, open sea, seabed. Reuses helpers from build_sets.py.

  blender -b --python studio/sets/build_sets_vasa.py -- [harbour deck sea seabed]

Stage conventions (metres, origin centre, cameras at -Y):
  harbour: quay surface Z=0 from Y=-3..1.2; water from Y=1.2 onward at Z=-0.4; ship sails on the water around (0, 5, -0.4)
  deck:    ship deck planks Z=0, rail at Y=2.2 and Y=-2.6, mast at (0, 0.6); sky behind
  sea:     water Z=0 everywhere; shoreline silhouette at Y=18; ship on water at (0, 4, 0)
  seabed:  mud floor Z=0, dark blue water volume, god-ray spot from above; wreck at (0, 2, 0)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_sets import OUT, aim, box, cyl, light, reset, skydome, worn  # noqa: E402


MAX_X = 76.0  # widest any object may be on X: sets sit 80 m apart, wider geometry z-fights its neighbour


def water(name, z, color=(0.012, 0.05, 0.06), size=80, rough=0.12):
    # X is clamped to MAX_X so the plane stays inside its own 80 m set slot (build_scene SET_SPACING); Y keeps `size`
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, z))
    w = bpy.context.active_object
    w.name = name
    w.scale = (min(size, MAX_X), size, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m = worn("Water", color, rough, scale=2.5, bump=0.35)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = 0.8 if "Specular IOR Level" in b.inputs else 0.5
    w.data.materials.append(m)
    return w


def exterior_rig(key=4.5, fill=0.4, rim=0.6):
    """Ricks recipe, identical on harbour/deck/sea: one warm key from a constant direction (front-left, 35 deg up),
    a cool shadowless sky fill at ~4:1 so shade reads blue, and a weak cool rim from behind for separation.
    build_scene.py switches each set's lights on only during that set's shots."""
    k = light("Sun", "SUN", (0, 0, 10), key, (1.0, 0.86, 0.68), rot=(math.radians(55), 0, math.radians(-40)))
    k.data.angle = math.radians(2.0)
    f = light("SkyFill", "SUN", (0, 0, 12), fill, (0.62, 0.74, 1.0), rot=(math.radians(25), 0, math.radians(40)))
    r = light("Rim", "SUN", (0, 0, 14), rim, (0.75, 0.85, 1.0), rot=(math.radians(-55), 0, math.radians(25)))
    for o in (f, r):
        o.data.use_shadow = False
    return k


def sky(color_top=(0.45, 0.62, 0.85), strength=0.9):
    world = bpy.context.scene.world
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*color_top, 1)
    bg.inputs["Strength"].default_value = strength


def building(name, x, y, w, d, h, mat, roof_mat):
    box(name, (x, y, h / 2), (w, d, h), mat, bevel=0.01)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=max(w, d) * 0.75, depth=h * 0.45, location=(x, y, h + h * 0.22))
    r = bpy.context.active_object
    r.name = f"{name}_Roof"
    r.rotation_euler = (0, 0, math.radians(45))
    r.data.materials.append(roof_mat)
    for i in range(int(h // 1.2)):
        for j in range(max(1, int(w // 1.1))):
            box(f"{name}_W{i}{j}", (x - w / 2 + 0.55 + j * 1.1, y - d / 2 - 0.01, 0.8 + i * 1.2), (0.4, 0.02, 0.55),
                worn(f"{name}_win", (0.9, 0.75, 0.4), 0.6, emit=((1.0, 0.8, 0.45), 1.5)), bevel=0)


def build_harbour():
    reset()
    skydome((0.22, 0.42, 0.80), 0.55, horizon=(0.70, 0.74, 0.80))
    stone = worn("Quay", (0.22, 0.20, 0.17), 0.85, scale=5, bump=0.3)
    wood = worn("Pier", (0.28, 0.17, 0.08), 0.6, scale=12, bump=0.1)
    wall = worn("Facade", (0.78, 0.55, 0.25), 0.85, scale=3, bump=0.1)
    wall2 = worn("Facade2", (0.62, 0.22, 0.16), 0.85, scale=3, bump=0.1)
    roof = worn("Roof", (0.35, 0.16, 0.10), 0.8, scale=8, bump=0.2)
    water("Harbour_Water", -0.4, size=120)
    box("Quay", (0, -1.0, -0.25), (30, 4.4, 0.5), stone, bevel=0.02)
    box("QuayEdge", (0, 1.15, -0.1), (30, 0.3, 0.3), stone, bevel=0.03)
    for x in range(-12, 13, 3):
        cyl(f"Bollard{x}", (x, 0.9, 0), 0.12, 0.5, worn("Iron", (0.05, 0.05, 0.06), 0.9, 0.1))
    # a row of old Stockholm houses behind the quay
    # old Stockholm across the water (the ship sails out past it) plus a church tower
    for i, (x, w, h, m) in enumerate(((-11, 4.2, 7.0, wall), (-6.5, 3.6, 8.5, wall2), (-2, 4.0, 6.5, wall), (2.6, 3.4, 9.0, wall2), (7, 4.4, 7.5, wall), (11.5, 3.6, 6.5, wall2))):
        building(f"House{i}", x, 16, w, 4.0, h, m, roof)
    box("Tower", (4.6, 17, 7), (2.2, 2.2, 14), wall, bevel=0.02)
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=1.6, depth=5, location=(4.6, 17, 16.5))
    bpy.context.active_object.data.materials.append(roof)
    box("FarQuay", (0, 13.5, -0.2), (40, 1.0, 0.4), stone, bevel=0)
    # crane and barrels for depth
    cyl("CranePost", (5.5, 0.2, 0), 0.15, 4.0, wood)
    c = cyl("CraneArm", (5.5, 0.2, 3.9), 0.1, 3.5, wood)
    c.rotation_euler = (0, math.radians(70), math.radians(-30))
    for i, (x, y) in enumerate(((-5.2, 0.3), (-4.8, -0.2), (-5.6, -0.5))):
        cyl(f"Barrel{i}", (x, y, 0), 0.32, 0.8, wood)
    exterior_rig()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "harbour.blend"))
    print("SET_OK harbour")


def build_deck():
    reset()
    skydome((0.22, 0.42, 0.80), 0.55, horizon=(0.70, 0.74, 0.80))
    plank = worn("DeckPlank", (0.30, 0.15, 0.06), 0.7, scale=20, bump=0.15)
    dark = worn("DeckDark", (0.16, 0.08, 0.035), 0.7, scale=10, bump=0.2)
    rope = worn("Rope", (0.6, 0.5, 0.3), 0.9, scale=30, bump=0.3)
    canvas = worn("Sail", (0.78, 0.68, 0.50), 0.8, scale=4, bump=0.05)
    box("Deck", (0, -2.2, -0.1), (12, 10.0, 0.2), plank, bevel=0.01)
    for x in range(-6, 6):
        box(f"Seam{x}", (x + 0.5, -2.2, 0.0005), (0.02, 10.0, 0.002), dark, bevel=0)
    for y in (2.6,):  # far rail only; a near rail would block the cast
        box(f"Rail{y}", (0, y, 1.0), (9, 0.12, 0.12), dark, bevel=0.01)
        for x in range(-4, 5):
            cyl(f"Post{x}{y}", (x, y, 0), 0.04, 1.0, dark, verts=12)
    cyl("Mast", (0, 0.6, 0), 0.22, 9.0, dark)
    cyl("Yard", (0, 0.6, 5.2), 0.08, 6.5, dark).rotation_euler = (0, math.radians(90), 0)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.75, 3.2))
    sail = bpy.context.active_object
    sail.name = "Sail"
    sail.scale = (6.0, 1, 3.6)
    sail.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    sail.data.materials.append(canvas)
    water("Deck_Water", -2.0, size=120)
    exterior_rig()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "deck.blend"))
    print("SET_OK deck")


def build_sea():
    reset()
    skydome((0.18, 0.36, 0.72), 0.5, horizon=(0.62, 0.66, 0.74))
    water("Sea_Water", 0.0, size=160)
    shore = worn("Shore", (0.22, 0.24, 0.22), 0.9, scale=4, bump=0.2)
    box("Shoreline", (0, 22, 0.6), (MAX_X, 6, 1.2), shore, bevel=0)
    for i, (x, w, h) in enumerate(((-9, 2.5, 3.0), (-4, 1.8, 4.0), (1, 2.6, 2.6), (6, 1.6, 3.4), (11, 2.2, 2.8))):
        box(f"Silhouette{i}", (x, 19.5, h / 2), (w, 2, h), worn(f"Sil{i}", (0.30, 0.30, 0.32), 0.9), bevel=0)
    exterior_rig()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "sea.blend"))
    print("SET_OK sea")


def build_seabed():
    reset()
    world = bpy.context.scene.world
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.01, 0.03, 0.05, 1)
    bg.inputs["Strength"].default_value = 1.2  # was 0.6: seabed measured luma 24/100, wreck unreadable, slow moves below mpdecimate
    mud = worn("Mud", (0.10, 0.09, 0.07), 0.95, scale=3, bump=0.4)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Seabed"
    floor.data.materials.append(mud)
    for i, (x, y, r) in enumerate(((-3, 3, 0.5), (2.5, 4, 0.7), (-1, 6, 0.4), (4, 1, 0.3))):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(x, y, r * 0.5))
        rock = bpy.context.active_object
        rock.name = f"Rock{i}"
        rock.scale = (1.3, 1.0, 0.6)
        rock.data.materials.append(mud)
    # murky water: a huge translucent box lit by one spot from above (god ray)
    murk = bpy.data.materials.new("Murk")
    murk.use_nodes = True
    nt = murk.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.05, 0.2, 0.3, 1)
    vol.inputs["Density"].default_value = 0.045
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4, 6))
    vb = bpy.context.active_object
    vb.name = "WaterVolume"
    vb.scale = (MAX_X, 40, 12)
    vb.data.materials.append(murk)
    light("GodRay", "SPOT", (1.5, 1.5, 11), 7000, (0.5, 0.8, 1.0), spot=35)
    aim(bpy.context.active_object, (0, 2.5, 0))
    light("Fill", "AREA", (-3, -3, 4), 600, (0.3, 0.5, 0.7), size=6, rot=(math.radians(40), 0, math.radians(-40)))
    # daylight filtered through 30 m of water, same direction as the surface key (used to leak in from the other sets)
    light("SurfaceKey", "SUN", (0, 0, 10), 5.0, (0.35, 0.65, 0.8), rot=(math.radians(55), 0, math.radians(-40)))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "seabed.blend"))
    print("SET_OK seabed")


BUILDERS = {"harbour": build_harbour, "deck": build_deck, "sea": build_sea, "seabed": build_seabed}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name in (args or BUILDERS):
        BUILDERS[name]()
