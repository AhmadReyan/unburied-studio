"""Episode 4 prop: the Scilly rocks. Three dark wet granite stacks (1.6, 2.8, 4.0 m) and a spray card variant.

  blender -b --python studio/props/build_rocks.py

Pivot at the waterline centre (stack bases reach 0.4 m below it), stacks side by side along Y so the broadside ship
passes them on X. Variants: `rocks__base_*` (stacks only) and `rocks__spray_*` (the same stacks, shared meshes,
plus two crossed soft white spray cards: alpha noise x radial falloff, no emission, for the scene to reveal on impact).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
from build_vasa import mat, reset  # noqa: E402

STACKS = [  # (name, x, y, height, base radius, seed)
    ("stack0", 0.0, -2.2, 1.6, 0.85, 3.1),
    ("stack1", 0.5, 0.2, 2.8, 1.0, 7.7),
    ("stack2", -0.3, 2.5, 4.0, 1.15, 12.3),
]
BASE_Z = -0.4


def blob(bm, centre, rx, ry, h, seed):
    """Displaced icosphere stretched into a tapering spire (top at BASE_Z + h * ~1.0), flat-shaded granite."""
    r = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in r["verts"]:
        d = v.co.normalized()
        n = noise.fractal(d * 1.8 + Vector((seed, seed * 0.7, seed * 1.3)), 0.5, 2.0, 4)
        n2 = noise.noise(d * 5.0 + Vector((seed, 0, 0))) * 0.08
        k = 1.0 + 0.45 * n + n2
        taper = 1.0 - 0.45 * (d.z * 0.5 + 0.5)
        v.co = Vector((centre[0] + d.x * k * rx * taper, centre[1] + d.y * k * ry * taper,
                       BASE_Z + (d.z * k * 0.5 + 0.5) * h))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.smooth = False


def make_stack(name, x, y, h, rad, seed, m):
    bm = bmesh.new()
    h0 = h + 0.4                                   # so the main spire's top lands at about h above the waterline
    blob(bm, (x, y), rad, rad * 0.9, h0, seed)
    blob(bm, (x + rad * 0.9, y + 0.5 * rad), rad * 0.45, rad * 0.4, h0 * 0.35, seed + 4)
    blob(bm, (x - rad * 0.8, y - 0.6 * rad), rad * 0.4, rad * 0.35, h0 * 0.28, seed + 9)
    top = max(v.co.z for v in bm.verts)
    for v in bm.verts:                              # land the highest point exactly on the requested height
        v.co.z = BASE_Z + (v.co.z - BASE_Z) * (h - BASE_Z) / (top - BASE_Z)
    me = bpy.data.meshes.new(f"rocks_{name}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    return me


def spray_material():
    m = bpy.data.materials.new("SprayMat")
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.92, 0.95, 0.97, 1)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ctr = nt.nodes.new("ShaderNodeVectorMath")      # uv -> [-1, 1]
    ctr.operation = "SUBTRACT"
    ctr.inputs[1].default_value = (0.5, 0.5, 0)
    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    sc.inputs["Scale"].default_value = 2.0
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    gr = nt.nodes.new("ShaderNodeMath")
    gr.operation = "POWER"
    gr.inputs[1].default_value = 1.6
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 7.0
    nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[1].position = 0.72
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.inputs[1].default_value = 0.85
    L = nt.links.new
    L(tc.outputs["UV"], ctr.inputs[0])
    L(ctr.outputs[0], sc.inputs[0])
    L(sc.outputs[0], grad.inputs["Vector"])
    L(grad.outputs["Fac"], gr.inputs[0])
    L(tc.outputs["UV"], nz.inputs["Vector"])
    L(nz.outputs["Fac"], ramp.inputs["Fac"])
    L(gr.outputs[0], mul.inputs[0])
    L(ramp.outputs["Color"], mul.inputs[1])
    L(mul.outputs[0], mul2.inputs[0])
    L(mul2.outputs[0], b.inputs["Alpha"])
    L(b.outputs["BSDF"], out.inputs["Surface"])
    return m


def card(name, loc, w, h, yaw, m):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = (0, 0, yaw)
    o.visible_shadow = False
    bpy.context.scene.collection.objects.link(o)
    return o


def main():
    reset()
    granite = mat("WetGranite", (0.045, 0.047, 0.055), 0.35)
    b = granite.node_tree.nodes["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = 0.8
    b.inputs["Coat Weight"].default_value = 0.25       # wet film
    b.inputs["Coat Roughness"].default_value = 0.15
    meshes = {s[0]: make_stack(*s, granite) for s in STACKS}
    for variant in ("base", "spray"):
        for s in STACKS:
            o = bpy.data.objects.new(f"rocks__{variant}_{s[0]}", meshes[s[0]])
            bpy.context.scene.collection.objects.link(o)
    sm = spray_material()
    name, x, y, h, rad, _s = STACKS[1]           # the impact card sits on the middle stack, two crossed planes
    card("rocks__spray_card0", (x + 0.3, y - 0.9, 0.2), 5.0, 4.2, 0.0, sm)
    card("rocks__spray_card1", (x + 0.3, y - 0.9, 0.2), 5.0, 4.2, math.radians(70), sm)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for v in ("base", "spray"):
        obs = [o for o in bpy.data.objects if o.name.startswith(f"rocks__{v}_")]
        faces = sum(len(o.evaluated_get(dg).data.polygons) for o in obs)
        print(f"ROCKS {v}: {len(obs)} objects, {faces} faces")
    for s in STACKS:
        o = bpy.data.objects[f"rocks__base_{s[0]}"]
        print("STACKTOP", s[0], round(max(v.co.z for v in o.data.vertices), 2))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "rocks.blend"))
    print("PROP_OK rocks")


main()
