"""Episode 4 sets: NEW boardroom, relit workshop and museum, sea (day, moving water) and sea_storm (dusk).

  blender -b --python studio/sets/build_sets_h4.py -- [boardroom workshop museum sea sea_storm]

Stage conventions as the other sets (cameras at -Y, floor Z=0, nothing wider than 76 m on X, lights per set).
  boardroom:  room 12 m wide x 5 m high, back wall Y=3.5; green-baize table top Z=0.79 along X at Y=0.5;
              3 chairs at Y=1.45 facing -Y (seat Z=0.46); 3 candlesticks on the table; window camera-right.
  workshop:   table top (0.9, 0.4, 0.95) is clear (hero prop); furnace mouth (-2.2, 2.4, 0.9); candles on stands beside it.
  museum:     plinth top (0, 0.8, 1.10), warm spot on it.
  sea:        day set (look unchanged), water Z=0 now MOVING (noise mapping drifts via a driver on `frame`).
  sea_storm:  dusk variant as its OWN set file (sets/sea_storm.blend). Use `sea_storm` as the shot's set name in the
              shotlist. A same-file collection toggle cannot work because build_scene.py keys every mesh and light of a
              set visible per shot, which would switch the storm objects on in the day shots too.
Candle/furnace flicker: light energy keyed every frame over 1-2000, +-15 % (sum of 4.3/5.9/7.7 Hz sines, per-light phase).
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_sets import OUT, aim, box, cyl, light, reset, room, skydome, worn  # noqa: E402
from build_sets_vasa import MAX_X, exterior_rig, water  # noqa: E402

FRAMES = 2000
FPS = 30


def _fcurves(act):
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def flicker(obj, seed, amp=0.15):
    """Key obj.data.energy to base*(1 +- amp), energy content at 4-8 Hz, every frame 1..FRAMES."""
    rnd = random.Random(seed)
    base = obj.data.energy
    comps = [(f, rnd.uniform(0, 6.283), w) for f, w in ((4.3, 0.45), (5.9, 0.33), (7.7, 0.22))]
    for fr in range(1, FRAMES + 1):
        t = fr / FPS
        s = sum(w * math.sin(6.283 * f * t + p) for f, p, w in comps)  # |s| <= 1
        obj.data.energy = base * (1 + amp * s)
        obj.data.keyframe_insert("energy", frame=fr)
    obj.data.energy = base
    for fc in _fcurves(obj.data.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def candle(name, x, y, z, energy=14, seed=1, stick_h=0.0):
    """Brass cup (optionally on a tall stand) + wax candle + flame + flickering point light."""
    brass = bpy.data.materials.get("CandleBrass") or worn("CandleBrass", (0.75, 0.52, 0.2), 0.35, 0.9, scale=15, bump=0.04)
    wax = bpy.data.materials.get("Wax") or worn("Wax", (0.85, 0.74, 0.55), 0.6, scale=6, bump=0.02)
    flame = bpy.data.materials.get("Flame")
    if flame is None:
        flame = bpy.data.materials.new("Flame")
        flame.use_nodes = True
        b = flame.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (1, 0.6, 0.2, 1)
        b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.14, 1)
        b.inputs["Emission Strength"].default_value = 18.0
    top = z
    if stick_h:
        cyl(f"{name}_Stand", (x, y, z), 0.025, stick_h, brass, verts=16)
        cyl(f"{name}_StandFoot", (x, y, z), 0.09, 0.025, brass, verts=24)
        top = z + stick_h
    else:
        cyl(f"{name}_Base", (x, y, z), 0.05, 0.012, brass, verts=24)
        top = z + 0.012
    cyl(f"{name}_Cup", (x, y, top), 0.035, 0.03, brass, verts=20)
    cyl(f"{name}_Wax", (x, y, top + 0.03), 0.017, 0.13, wax, verts=16)
    fz = top + 0.03 + 0.13 + 0.022
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.011, location=(x, y, fz))
    f = bpy.context.active_object
    f.name = f"{name}_Flame"
    f.scale = (1, 1, 2.2)
    bpy.ops.object.transform_apply(scale=True)
    f.data.materials.append(flame)
    if hasattr(f, "visible_shadow"):
        f.visible_shadow = False
    lt = light(f"{name}_Light", "POINT", (x, y, fz + 0.03), energy, (1.0, 0.58, 0.24), size=0.03)
    flicker(lt, seed)
    return lt


# ----------------------------------------------------------------------------- boardroom
def build_boardroom():
    reset()
    oak = worn("OakPanel", (0.34, 0.15, 0.05), 0.5, scale=12, bump=0.08)
    oak_d = worn("OakDark", (0.22, 0.09, 0.03), 0.45, scale=14, bump=0.08)
    floor = worn("ParquetFloor", (0.20, 0.08, 0.03), 0.35, scale=10, bump=0.05)
    plaster = worn("BoardPlaster", (0.30, 0.15, 0.07), 0.85, scale=4, bump=0.1)
    baize = worn("GreenBaize", (0.05, 0.28, 0.09), 0.95, scale=60, bump=0.03)
    leather = worn("ChairLeather", (0.30, 0.05, 0.03), 0.55, scale=18, bump=0.06)
    gilt = worn("Gilt", (0.80, 0.60, 0.20), 0.3, 0.85, scale=18, bump=0.03)
    canvas = worn("PortraitCanvas", (0.20, 0.12, 0.06), 0.8, scale=20, bump=0.03)
    room(floor, oak, depth=3.5, width=12.0, height=5.0)  # back wall at Y=3.5, ceiling left open
    box("BackPlaster", (0, 3.33, 3.45), (12, 0.04, 2.3), plaster, bevel=0)
    box("DadoRail", (0, 3.31, 1.6), (12, 0.06, 0.08), oak_d, bevel=0.01)
    box("Skirting", (0, 3.31, 0.1), (12, 0.06, 0.2), oak_d, bevel=0.01)
    for i in range(-5, 6):
        box(f"WallPanel{i}", (i * 1.05 + 0.2, 3.32, 0.9), (0.9, 0.05, 1.2), oak_d, bevel=0.01)
    for sx, nm in ((-5.83, "L"), (5.83, "R")):
        for j in range(-1, 4):
            box(f"SidePanel{nm}{j}", (sx, 1.2 + j * 1.1 - 1.5, 0.9), (0.05, 0.9, 1.2), oak_d, bevel=0.01)
    box("DoorFrame", (-5.82, 1.6, 1.15), (0.08, 1.3, 2.3), oak_d, bevel=0.01)
    box("Door", (-5.78, 1.6, 1.1), (0.06, 1.1, 2.2), oak, bevel=0.01)
    box("DoorHandle", (-5.7, 1.2, 1.05), (0.05, 0.05, 0.05), gilt, bevel=0.01)
    for i, x in enumerate((-3.0, 3.0)):
        box(f"PortraitFrame{i}", (x, 3.28, 2.7), (1.05, 0.06, 1.35), gilt, bevel=0.015)
        box(f"Portrait{i}", (x, 3.245, 2.7), (0.85, 0.02, 1.15), canvas, bevel=0)
        light(f"PortraitSpot{i}", "SPOT", (x, 2.3, 4.3), 90, (1.0, 0.75, 0.45), spot=38)
        aim(bpy.context.active_object, (x, 3.25, 2.7))
    box("TableTop", (0, 0.5, 0.74), (5.0, 1.15, 0.08), oak, bevel=0.015)
    box("TableBaize", (0, 0.5, 0.785), (4.7, 0.95, 0.012), baize, bevel=0)
    for dx in (-2.2, 2.2):
        for dy in (-0.4, 0.4):
            box(f"TableLeg{dx}{dy}", (dx, 0.5 + dy, 0.35), (0.14, 0.14, 0.7), oak_d, bevel=0.01)
    box("TableApron", (0, 0.5, 0.64), (4.6, 0.95, 0.1), oak_d, bevel=0.01)
    for i, x in enumerate((-1.5, 0.0, 1.5)):  # chairs behind the table (+Y), facing -Y
        box(f"ChairSeat{i}", (x, 1.45, 0.46), (0.5, 0.5, 0.07), leather, bevel=0.015)
        box(f"ChairBack{i}", (x, 1.7, 0.95), (0.5, 0.07, 0.85), leather, bevel=0.02)
        for dx in (-0.21, 0.21):
            for dy in (-0.2, 0.2):
                box(f"ChairLeg{i}{dx}{dy}", (x + dx, 1.45 + dy, 0.21), (0.05, 0.05, 0.42), oak_d, bevel=0)
    pane = worn("WindowPane", (0.7, 0.8, 1.0), 1.0, emit=((0.75, 0.86, 1.0), 6.0), bump=0)
    box("WindowPane", (5.84, 1.5, 2.2), (0.03, 1.4, 3.2), pane, bevel=0)
    for z in (0.62, 2.2, 3.78):
        box(f"WindowBar{z}", (5.8, 1.5, z), (0.08, 1.5, 0.08), oak_d, bevel=0)
    for y in (0.75, 1.5, 2.25):
        box(f"WindowMullion{y}", (5.8, y, 2.2), (0.08, 0.06, 3.2), oak_d, bevel=0)
    for i, x in enumerate((-1.8, 0.0, 1.8)):
        candle(f"Candle{i}", x, 0.12, 0.79, energy=22, seed=10 + i)
    light("WindowKey", "SPOT", (4.6, 0.3, 3.0), 4800, (0.82, 0.90, 1.0), spot=100)  # cool ~6000 K, camera-right
    bpy.context.active_object.data.spot_blend = 0.9
    aim(bpy.context.active_object, (-0.6, 0.9, 1.0))
    light("RoomFill", "AREA", (-3.5, -3.0, 3.5), 10, (1.0, 0.72, 0.45), size=4.0)
    aim(bpy.context.active_object, (0, 1.0, 1.2))
    light("PalaceFill", "AREA", (5.2, -0.6, 2.8), 120, (0.82, 0.90, 1.0), size=2.0)  # window spill on the King's corner
    aim(bpy.context.active_object, (3.9, 1.4, 1.1))
    light("TableBounce", "AREA", (0, -1.5, 0.35), 8, (0.5, 1.0, 0.5), size=3.0, rot=(math.radians(-70), 0, 0))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "boardroom.blend"))
    print("SET_OK boardroom")


# ----------------------------------------------------------------------------- workshop
def build_workshop():
    reset()
    stone = worn("Stone", (0.13, 0.06, 0.025), 0.75, scale=6, bump=0.25)
    plaster = worn("Plaster", (0.20, 0.10, 0.045), 0.85, scale=4, bump=0.18)
    wood = worn("Wood", (0.36, 0.19, 0.08), 0.55, scale=14, bump=0.1)
    iron = worn("Iron", (0.08, 0.08, 0.09), 0.5, 0.8, scale=20)
    room(stone, plaster, depth=4.0)
    brick = worn("Brick", (0.25, 0.10, 0.06), 0.85, scale=10, bump=0.3)
    soot = worn("Soot", (0.01, 0.01, 0.01), 0.95, scale=5, bump=0.1)
    for dx in (-0.75, 0.75):
        box(f"FurnaceSide{dx}", (-2.2 + dx, 2.9, 0.9), (0.45, 1.4, 1.8), brick, bevel=0.03)
    box("FurnaceTop", (-2.2, 2.9, 1.5), (1.6, 1.4, 0.6), brick, bevel=0.03)
    box("FurnaceBottom", (-2.2, 2.9, 0.3), (1.6, 1.4, 0.6), brick, bevel=0.03)
    box("FurnaceBack", (-2.2, 3.5, 0.9), (1.6, 0.2, 1.8), brick, bevel=0.03)
    box("FurnaceFloor", (-2.2, 2.95, 0.62), (0.7, 1.1, 0.04), soot, bevel=0)
    box("FurnaceEmbers", (-2.2, 3.35, 0.65), (0.6, 0.15, 0.1),
        worn("Ember", (0.3, 0.06, 0.0), 1.0, emit=((1.0, 0.36, 0.08), 6.0)), bevel=0)
    cyl("Chimney", (-2.2, 3.2, 1.8), 0.25, 3.0, brick)
    fl = light("FurnaceLight", "POINT", (-2.2, 2.7, 0.9), 160, (1.0, 0.42, 0.10), size=0.4)  # brass-forge glow
    flicker(fl, 3)
    box("TableTop", (0.9, 0.4, 0.92), (1.9, 0.9, 0.06), wood, bevel=0.01)  # top (0.9, 0.4, 0.95) stays clear
    for dx in (-0.8, 0.8):
        for dy in (-0.35, 0.35):
            box(f"Leg{dx}{dy}", (0.9 + dx, 0.4 + dy, 0.45), (0.08, 0.08, 0.9), wood, bevel=0)
    cyl("Pipe", (2.55, 1.6, 0.0), 0.012, 1.1, iron, verts=12).rotation_euler = (0, math.radians(80), 0.4)  # was on the table
    box("Shelf", (1.5, 3.75, 2.0), (3.0, 0.35, 0.05), wood)
    glass = worn("ShelfGlass", (0.5, 0.65, 0.45), 0.08, scale=3, bump=0.02)
    glass.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.9
    for i, (r, h) in enumerate(((0.09, 0.22), (0.07, 0.3), (0.11, 0.18), (0.06, 0.26))):
        cyl(f"Vessel{i}", (0.5 + i * 0.6, 3.75, 2.03), r, h, glass)
    pane = worn("WindowPane", (0.7, 0.8, 1.0), 1.0, emit=((0.7, 0.82, 1.0), 4.0), bump=0)
    box("WindowPane", (-5.84, 0.5, 2.4), (0.03, 1.3, 2.0), pane, bevel=0)
    box("WindowBar", (-5.8, 0.5, 2.4), (0.06, 1.4, 0.06), wood, bevel=0)
    light("WindowKey", "SPOT", (-4.3, -0.2, 5.2), 10500, (0.80, 0.88, 1.0), spot=72)  # cool, camera-left, ~40 deg up
    bpy.context.active_object.data.spot_blend = 0.9
    bpy.context.active_object.data.shadow_soft_size = 0.8
    aim(bpy.context.active_object, (0.9, 0.4, 0.95))
    candle("Candle0", 2.3, 0.9, 0.0, energy=14, seed=21, stick_h=1.05)
    candle("Candle1", -0.45, 0.9, 0.0, energy=14, seed=22, stick_h=1.05)
    tl = light("Torch", "POINT", (3.2, 2.6, 2.3), 40, (1.0, 0.55, 0.2), size=0.2)
    flicker(tl, 5)
    light("Fill", "AREA", (2.5, -3.0, 3.0), 10, (0.9, 0.7, 0.5), size=3.0, rot=(math.radians(50), 0, math.radians(35)))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "workshop.blend"))
    print("SET_OK workshop")


# ----------------------------------------------------------------------------- museum
def build_museum():
    reset()
    floor = worn("MuseumFloor", (0.03, 0.018, 0.011), 0.18, scale=3, bump=0.03)
    wall = worn("MuseumWall", (0.19, 0.095, 0.042), 0.9, scale=5, bump=0.08)
    stone = worn("PlinthStone", (0.30, 0.22, 0.15), 0.6, scale=8, bump=0.12)
    brass = worn("Brass", (0.75, 0.55, 0.25), 0.35, 0.9, scale=15, bump=0.04)
    room(floor, wall, depth=4.0, width=12)
    box("Plinth", (0, 0.8, 0.55), (0.55, 0.55, 1.1), stone, bevel=0.015)
    box("PlinthTrim", (0, 0.8, 1.095), (0.6, 0.6, 0.02), brass, bevel=0.004)
    panel = worn("Panel", (0.08, 0.06, 0.05), 0.9, emit=((1.0, 0.78, 0.5), 0.35))
    for x in (-3.2, 3.2):
        box(f"Panel{x}", (x, 3.84, 1.8), (1.6, 0.04, 2.2), panel, bevel=0)
        light(f"PanelSpot{x}", "SPOT", (x, 2.6, 3.9), 350, (1.0, 0.85, 0.65), spot=40)
        aim(bpy.context.active_object, (x, 3.8, 1.8))
    light("CaseSpot", "SPOT", (0.3, 0.2, 3.8), 2400, (1.0, 0.86, 0.66), spot=32)  # warm spot on the plinth top
    aim(bpy.context.active_object, (0, 0.8, 1.10))
    light("Rim", "AREA", (-1.5, 2.8, 2.6), 30, (1.0, 0.8, 0.55), size=1.5, rot=(math.radians(-55), 0, math.radians(-30)))
    light("FloorBounce", "AREA", (0, -2.5, 0.3), 25, (1.0, 0.8, 0.6), size=4.0, rot=(math.radians(-80), 0, 0))
    light("HallKey", "SPOT", (-4.0, -2.5, 4.6), 10500, (1.0, 0.84, 0.64), spot=52)
    bpy.context.active_object.data.spot_blend = 0.9
    aim(bpy.context.active_object, (0, 1.2, 0.9))
    light("HallFill", "SPOT", (4.5, -3.0, 3.0), 2000, (1.0, 0.80, 0.58), spot=55)  # warm: silver cannot read blue here
    aim(bpy.context.active_object, (0, 1.2, 0.9))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "museum.blend"))
    print("SET_OK museum")


# ----------------------------------------------------------------------------- sea
def moving_water(w, speed=(0.010, 0.006, 0.0), scale_mult=1.0):
    """Noise driven through a Mapping node whose Location = frame * speed (constant drift, no loop pop)."""
    nt = w.data.materials[0].node_tree
    noise = next(n for n in nt.nodes if n.type == "TEX_NOISE")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(coord.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    for axis, sp in enumerate(speed):
        if sp:
            fc = mp.inputs["Location"].driver_add("default_value", axis)
            fc.driver.type = "SCRIPTED"
            fc.driver.expression = f"frame*{sp}"
    mp.inputs["Scale"].default_value = (scale_mult,) * 3
    return w


def build_sea():
    reset()
    skydome((0.18, 0.36, 0.72), 0.5, radius=37.0, horizon=(0.62, 0.66, 0.74))
    moving_water(water("Sea_Water", 0.0, size=160))
    shore = worn("Shore", (0.22, 0.24, 0.22), 0.9, scale=4, bump=0.2)
    box("Shoreline", (0, 22, 0.6), (MAX_X, 6, 1.2), shore, bevel=0)
    exterior_rig()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "sea.blend"))
    print("SET_OK sea")


def build_sea_storm():
    reset()
    # dome is named Sky_Storm (not SkyDome*) so build_scene keeps its dark interior world: no blue exterior sky fill
    d = skydome((0.22, 0.07, 0.38), 0.9, radius=37.0, horizon=(1.0, 0.30, 0.05))
    d.name = "Sky_Storm"
    w = water("Sea_Water", 0.0, color=(0.10, 0.06, 0.13), size=160, rough=0.1)
    for n in w.data.materials[0].node_tree.nodes:
        if n.type == "BUMP":
            n.inputs["Strength"].default_value = 0.7
    moving_water(w, speed=(0.02, 0.012, 0.0), scale_mult=1.4)
    shore = worn("ShoreDusk", (0.10, 0.07, 0.08), 0.9, scale=4, bump=0.2)
    box("Shoreline", (0, 22, 0.6), (MAX_X, 6, 1.2), shore, bevel=0)
    s = light("Sun", "SUN", (30, 60, 6), 5.5, (1.0, 0.50, 0.20))  # low warm sun, back-right
    aim(s, (0, 0, 0))
    s.data.angle = math.radians(3)
    f = light("SkyFill", "SUN", (0, 0, 12), 2.2, (0.75, 0.55, 0.95), rot=(math.radians(35), 0, math.radians(-40)))
    f.data.use_shadow = False
    k = light("Key", "SUN", (0, 0, 14), 1.4, (1.0, 0.62, 0.38), rot=(math.radians(60), 0, math.radians(-40)))
    k.data.use_shadow = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "sea_storm.blend"))
    print("SET_OK sea_storm")


def build_deck_storm():
    """Row 09: the 1707 deck at dusk = deck.blend geometry with the sea_storm dome and lights."""
    bpy.ops.wm.open_mainfile(filepath=str(OUT / "deck.blend"))
    for o in list(bpy.data.objects):
        if o.type == "LIGHT" or o.name.startswith("SkyDome") or o.name.startswith("Deck_Water"):
            bpy.data.objects.remove(o, do_unlink=True)
    d = skydome((0.22, 0.07, 0.38), 0.9, radius=37.0, horizon=(1.0, 0.30, 0.05))
    d.name = "Sky_Storm"
    water("Deck_Water", -2.0, color=(0.10, 0.06, 0.13), size=76, rough=0.1)
    s = light("Sun", "SUN", (30, 60, 6), 5.5, (1.0, 0.50, 0.20)); aim(s, (0, 0, 0))
    f = light("SkyFill", "SUN", (0, 0, 12), 2.2, (0.75, 0.55, 0.95), rot=(math.radians(35), 0, math.radians(-40)))
    f.data.use_shadow = False
    k = light("Key", "SUN", (0, 0, 14), 1.4, (1.0, 0.62, 0.38), rot=(math.radians(60), 0, math.radians(-40)))
    k.data.use_shadow = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "deck_storm.blend"))
    print("SET_OK deck_storm")


BUILDERS = {"boardroom": build_boardroom, "workshop": build_workshop, "museum": build_museum,
            "sea": build_sea, "sea_storm": build_sea_storm, "deck_storm": build_deck_storm}


def widest_x(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    mx = 0.0
    for o in bpy.data.objects:
        if o.type in {"MESH", "CURVE"}:
            xs = [(o.matrix_world @ Vector(c)).x for c in o.bound_box]
            mx = max(mx, max(xs) - min(xs))
    return mx


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = args or list(BUILDERS)
    for name in names:
        BUILDERS[name]()
    for name in names:
        print(f"MAX_X_WIDTH {name} {widest_x(OUT / (name + '.blend')):.1f} m (limit {MAX_X})")
