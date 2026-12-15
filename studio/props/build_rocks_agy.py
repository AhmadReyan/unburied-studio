"""Episode 4 upgraded prop (Antigravity): the Scilly rocks (stacks + waterline foam + directional spray plumes).

  blender -b --python studio/props/build_rocks_agy.py   (-> studio/props/rocks_agy.blend)

Pivot at the waterline centre (stack bases reach 0.4 m below it), stacks side by side along Y.
Variants: `rocks_agy__base_*` (stacks + waterline foam collars) and `rocks_agy__spray_*` (stacks + foam collars +
5 directional luminous sea-spray fountain plumes `rocks_agy__spray_plume0..4` for `burst` animation).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector, noise

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
from build_vasa import reset  # noqa: E402

STACKS = [  # (name, x, y, height, base radius, seed)
    ("stack0", 0.0, -2.2, 1.6, 0.85, 3.1),
    ("stack1", 0.5, 0.2, 2.8, 1.0, 7.7),
    ("stack2", -0.3, 2.5, 4.0, 1.15, 12.3),
]
BASE_Z = -0.4


def _rock_blob(bm, centre, rx, ry, h, seed, subdiv=4, strata_amp=0.22):
    """Subdivided craggy rock spire with smooth normals and sharp stratified horizontal cliff ridges."""
    r = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    off = Vector((seed, seed * 0.7, seed * 1.3))
    for v in r["verts"]:
        d = v.co.normalized()
        n = noise.fractal(d * 2.1 + off, 0.65, 2.1, 5)
        n2 = noise.noise(d * 5.8 + Vector((seed * 1.7, 0.0, seed * 0.5))) * 0.11
        z_est = BASE_Z + (d.z * 0.5 + 0.5) * h
        # Sharp horizontal bedding planes via abs(sin(z * 4.2))
        strata = abs(math.sin((z_est + 0.14 * d.x + 0.08 * d.y) * 4.2 + seed * 0.35))
        ridge = (1.0 - strata_amp * 0.65) + strata_amp * (strata ** 0.7)
        k = (1.0 + 0.40 * n + n2) * ridge
        taper = 1.0 - 0.44 * (d.z * 0.5 + 0.5)
        v.co = Vector((
            centre[0] + d.x * k * rx * taper,
            centre[1] + d.y * k * ry * taper,
            BASE_Z + (d.z * (1.0 + 0.26 * n) * 0.5 + 0.5) * h,
        ))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.smooth = True


def make_stack(name, x, y, h, rad, seed, m):
    """Main stratified sea stack (subdivisions=4) + 3 irregular craggy skerry bases."""
    bm = bmesh.new()
    h0 = h + 0.4
    _rock_blob(bm, (x, y), rad, rad * 0.88, h0, seed, subdiv=4, strata_amp=0.24)
    # Three irregular jagged skerry outcrops flaring around the waterline
    skerries = [
        (0.88 * rad, 0.48 * rad, 0.48 * rad, 0.42 * rad, 0.36 * h0, seed + 4.1),
        (-0.82 * rad, -0.56 * rad, 0.44 * rad, 0.38 * rad, 0.29 * h0, seed + 9.3),
        (-0.55 * rad, 0.78 * rad, 0.38 * rad, 0.42 * rad, 0.23 * h0, seed + 14.7),
    ]
    for dx, dy, rrx, rry, hh, ss in skerries:
        _rock_blob(bm, (x + dx, y + dy), rrx, rry, hh, ss, subdiv=4, strata_amp=0.18)
    for v in bm.verts:
        v.co.z = max(BASE_Z, v.co.z)
    top = max(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z = BASE_Z + (v.co.z - BASE_Z) * (h - BASE_Z) / (top - BASE_Z)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"rocks_agy_{name}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    return me


def wet_granite_material():
    """Procedural wet-to-dry granite height shader: glossy wet basalt (<0.5m) -> weathered granite (>0.7m)."""
    m = bpy.data.materials.new("WetGraniteAgy")
    m.use_nodes = True
    nt = m.node_tree
    n, L = nt.nodes, nt.links.new
    b = n["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = 0.65
    b.inputs["Coat Roughness"].default_value = 0.08

    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs["Vector"])

    # Organic tide-splash breakup around z=0.5..0.7m
    tide_nz = n.new("ShaderNodeTexNoise")
    tide_nz.inputs["Scale"].default_value = 2.8
    tide_nz.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], tide_nz.inputs["Vector"])

    tide_off = n.new("ShaderNodeMath")
    tide_off.operation = "MULTIPLY_ADD"
    tide_off.inputs[1].default_value = 0.14
    tide_off.inputs[2].default_value = -0.07
    L(tide_nz.outputs["Fac"], tide_off.inputs[0])

    z_broken = n.new("ShaderNodeMath")
    z_broken.operation = "ADD"
    L(sep.outputs["Z"], z_broken.inputs[0])
    L(tide_off.outputs["Value"], z_broken.inputs[1])

    # Wet (0.0 below 0.5m) -> Dry (1.0 above 0.7m)
    dry_fac = n.new("ShaderNodeMapRange")
    dry_fac.clamp = True
    dry_fac.inputs["From Min"].default_value = 0.50
    dry_fac.inputs["From Max"].default_value = 0.70
    dry_fac.inputs["To Min"].default_value = 0.0
    dry_fac.inputs["To Max"].default_value = 1.0
    L(z_broken.outputs["Value"], dry_fac.inputs["Value"])

    # Rock macro fracture + fine salt-crust grain noise
    frac_nz = n.new("ShaderNodeTexNoise")
    frac_nz.inputs["Scale"].default_value = 6.5
    frac_nz.inputs["Detail"].default_value = 8.0
    frac_nz.inputs["Roughness"].default_value = 0.68
    L(tc.outputs["Object"], frac_nz.inputs["Vector"])

    salt_nz = n.new("ShaderNodeTexNoise")
    salt_nz.inputs["Scale"].default_value = 28.0
    salt_nz.inputs["Detail"].default_value = 10.0
    salt_nz.inputs["Roughness"].default_value = 0.75
    L(tc.outputs["Object"], salt_nz.inputs["Vector"])

    # Wet basalt color variation around (0.022, 0.025, 0.030)
    wet_ramp = n.new("ShaderNodeValToRGB")
    wet_ramp.color_ramp.elements[0].position, wet_ramp.color_ramp.elements[1].position = 0.30, 0.78
    wet_ramp.color_ramp.elements[0].color = (0.016, 0.019, 0.024, 1)
    wet_ramp.color_ramp.elements[1].color = (0.028, 0.031, 0.037, 1)
    L(frac_nz.outputs["Fac"], wet_ramp.inputs["Fac"])

    # Weathered coastal granite color variation with sharper light ridges for sunset rim readability
    dry_ramp = n.new("ShaderNodeValToRGB")
    dry_ramp.color_ramp.elements[0].position, dry_ramp.color_ramp.elements[1].position = 0.25, 0.78
    dry_ramp.color_ramp.elements[0].color = (0.045, 0.048, 0.058, 1)
    dry_ramp.color_ramp.elements[1].color = (0.145, 0.148, 0.160, 1)
    L(salt_nz.outputs["Fac"], dry_ramp.inputs["Fac"])

    col_mix = n.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    L(dry_fac.outputs["Result"], col_mix.inputs[0])
    L(wet_ramp.outputs["Color"], col_mix.inputs[6])
    L(dry_ramp.outputs["Color"], col_mix.inputs[7])
    L(col_mix.outputs[2], b.inputs["Base Color"])

    # Roughness: 0.09 wet -> 0.62 dry
    rough_mix = n.new("ShaderNodeMix")
    rough_mix.data_type = "FLOAT"
    rough_mix.inputs[2].default_value = 0.09
    rough_mix.inputs[3].default_value = 0.62
    L(dry_fac.outputs["Result"], rough_mix.inputs[0])
    L(rough_mix.outputs[0], b.inputs["Roughness"])

    # Coat Weight: 0.8 wet -> 0.0 dry
    coat_mix = n.new("ShaderNodeMix")
    coat_mix.data_type = "FLOAT"
    coat_mix.inputs[2].default_value = 0.8
    coat_mix.inputs[3].default_value = 0.0
    L(dry_fac.outputs["Result"], coat_mix.inputs[0])
    L(coat_mix.outputs[0], b.inputs["Coat Weight"])

    # Bump: 0.35 wet (macro rock) -> 0.45 dry (salt-crust + fracture)
    h_mix = n.new("ShaderNodeMix")
    h_mix.data_type = "FLOAT"
    L(dry_fac.outputs["Result"], h_mix.inputs[0])
    L(frac_nz.outputs["Fac"], h_mix.inputs[2])
    L(salt_nz.outputs["Fac"], h_mix.inputs[3])

    b_str = n.new("ShaderNodeMix")
    b_str.data_type = "FLOAT"
    b_str.inputs[2].default_value = 0.35
    b_str.inputs[3].default_value = 0.45
    L(dry_fac.outputs["Result"], b_str.inputs[0])

    bmp = n.new("ShaderNodeBump")
    bmp.inputs["Distance"].default_value = 0.06
    L(b_str.outputs[0], bmp.inputs["Strength"])
    L(h_mix.outputs[0], bmp.inputs["Height"])
    L(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def foam_collar_material():
    """Waterline sea-foam collar shader: radial aerated lacy white foam (Emission+Transparent)."""
    m = bpy.data.materials.new("RockFoamCollarAgy")
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    nt = m.node_tree
    nt.nodes.clear()
    n, L = nt.nodes, nt.links.new
    out = n.new("ShaderNodeOutputMaterial")
    tr = n.new("ShaderNodeBsdfTransparent")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.94, 0.96, 0.99, 1)
    em.inputs["Strength"].default_value = 0.90
    mix = n.new("ShaderNodeMixShader")

    tc = n.new("ShaderNodeTexCoord")
    # Radial distance from UV center (0.5, 0.5)
    sub = n.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    L(tc.outputs["UV"], sub.inputs[0])

    vlen = n.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    L(sub.outputs["Vector"], vlen.inputs[0])

    # Noise perturbation so collar edges swirl organically around skerries
    swirl = n.new("ShaderNodeTexNoise")
    swirl.inputs["Scale"].default_value = 5.5
    swirl.inputs["Detail"].default_value = 6.0
    swirl.inputs["Roughness"].default_value = 0.65
    L(tc.outputs["UV"], swirl.inputs["Vector"])

    perturb = n.new("ShaderNodeMath")
    perturb.operation = "MULTIPLY_ADD"
    perturb.inputs[1].default_value = 0.14
    perturb.inputs[2].default_value = -0.07
    L(swirl.outputs["Fac"], perturb.inputs[0])

    r_pert = n.new("ShaderNodeMath")
    r_pert.operation = "ADD"
    L(vlen.outputs["Value"], r_pert.inputs[0])
    L(perturb.outputs["Value"], r_pert.inputs[1])

    # Ring band around the stack waterline: peak near r=0.18..0.28, fading to 0 by r=0.47
    ring_ramp = n.new("ShaderNodeValToRGB")
    els = ring_ramp.color_ramp.elements
    els[0].position, els[0].color = 0.08, (0.55, 0.55, 0.55, 1)
    mid1 = els.new(0.20)
    mid1.color = (1.0, 1.0, 1.0, 1)
    mid2 = els.new(0.32)
    mid2.color = (0.55, 0.55, 0.55, 1)
    els[-1].position, els[-1].color = 0.47, (0.0, 0.0, 0.0, 1)
    L(r_pert.outputs["Value"], ring_ramp.inputs["Fac"])

    # Hard outer safety fade at UV boundary r=0.49 so card edges never show
    edge_fade = n.new("ShaderNodeMapRange")
    edge_fade.clamp = True
    edge_fade.inputs["From Min"].default_value = 0.36
    edge_fade.inputs["From Max"].default_value = 0.49
    edge_fade.inputs["To Min"].default_value = 1.0
    edge_fade.inputs["To Max"].default_value = 0.0
    L(vlen.outputs["Value"], edge_fade.inputs["Value"])

    # Organic lacy aerated foam: distort Voronoi UV with Noise so no straight cell lines remain
    uv_warp_nz = n.new("ShaderNodeTexNoise")
    uv_warp_nz.inputs["Scale"].default_value = 7.0
    uv_warp_nz.inputs["Detail"].default_value = 6.0
    uv_warp_nz.inputs["Roughness"].default_value = 0.65
    L(tc.outputs["UV"], uv_warp_nz.inputs["Vector"])

    uv_warp_mix = n.new("ShaderNodeMix")
    uv_warp_mix.data_type = "VECTOR"
    uv_warp_mix.inputs[0].default_value = 0.16
    L(tc.outputs["UV"], uv_warp_mix.inputs[4])
    L(uv_warp_nz.outputs["Color"], uv_warp_mix.inputs[5])

    vor = n.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 18.0
    L(uv_warp_mix.outputs[1], vor.inputs["Vector"])

    foam_cell = n.new("ShaderNodeMapRange")
    foam_cell.clamp = True
    foam_cell.inputs["From Min"].default_value = 0.01
    foam_cell.inputs["From Max"].default_value = 0.20
    foam_cell.inputs["To Min"].default_value = 1.0
    foam_cell.inputs["To Max"].default_value = 0.15
    L(vor.outputs["Distance"], foam_cell.inputs["Value"])

    bubbly_nz = n.new("ShaderNodeTexNoise")
    bubbly_nz.inputs["Scale"].default_value = 14.0
    bubbly_nz.inputs["Detail"].default_value = 8.0
    bubbly_nz.inputs["Roughness"].default_value = 0.72
    L(tc.outputs["UV"], bubbly_nz.inputs["Vector"])

    bubbly_ramp = n.new("ShaderNodeValToRGB")
    bubbly_ramp.color_ramp.elements[0].position = 0.34
    bubbly_ramp.color_ramp.elements[1].position = 0.72
    L(bubbly_nz.outputs["Fac"], bubbly_ramp.inputs["Fac"])

    lacy = n.new("ShaderNodeMix")
    lacy.data_type = "FLOAT"
    lacy.inputs[0].default_value = 0.55
    L(foam_cell.outputs["Result"], lacy.inputs[2])
    L(bubbly_ramp.outputs["Color"], lacy.inputs[3])

    m1 = n.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    L(ring_ramp.outputs["Color"], m1.inputs[0])
    L(lacy.outputs[0], m1.inputs[1])

    m2 = n.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    L(m1.outputs["Value"], m2.inputs[0])
    L(edge_fade.outputs["Result"], m2.inputs[1])

    m3 = n.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    m3.inputs[1].default_value = 0.85
    L(m2.outputs["Value"], m3.inputs[0])

    L(m3.outputs["Value"], mix.inputs["Fac"])
    L(tr.outputs["BSDF"], mix.inputs[1])
    L(em.outputs["Emission"], mix.inputs[2])
    L(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def spray_plume_material():
    """Luminous warm-white Emission+Transparent droplet/foam fountain shader (Emission Strength=1.45)."""
    m = bpy.data.materials.new("SeaSprayPlumeAgy")
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    nt = m.node_tree
    nt.nodes.clear()
    n, L = nt.nodes, nt.links.new
    out = n.new("ShaderNodeOutputMaterial")
    tr = n.new("ShaderNodeBsdfTransparent")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.97, 0.91, 1)
    em.inputs["Strength"].default_value = 1.45
    mix = n.new("ShaderNodeMixShader")

    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["UV"], sep.inputs["Vector"])

    # Upward-fountain UV envelope: narrow base expanding parabolic upward, zero on all 4 edges
    dx = n.new("ShaderNodeMath")
    dx.operation = "SUBTRACT"
    dx.inputs[1].default_value = 0.5
    L(sep.outputs["X"], dx.inputs[0])
    adx = n.new("ShaderNodeMath")
    adx.operation = "ABSOLUTE"
    L(dx.outputs["Value"], adx.inputs[0])

    v_pow = n.new("ShaderNodeMath")
    v_pow.operation = "POWER"
    v_pow.inputs[1].default_value = 0.65
    L(sep.outputs["Y"], v_pow.inputs[0])

    half_w = n.new("ShaderNodeMath")
    half_w.operation = "MULTIPLY_ADD"
    half_w.inputs[1].default_value = 0.34
    half_w.inputs[2].default_value = 0.14
    L(v_pow.outputs["Value"], half_w.inputs[0])

    norm_x = n.new("ShaderNodeMath")
    norm_x.operation = "DIVIDE"
    L(adx.outputs["Value"], norm_x.inputs[0])
    L(half_w.outputs["Value"], norm_x.inputs[1])

    horiz = n.new("ShaderNodeMapRange")
    horiz.clamp = True
    horiz.interpolation_type = "SMOOTHSTEP"
    horiz.inputs["From Min"].default_value = 0.25
    horiz.inputs["From Max"].default_value = 1.0
    horiz.inputs["To Min"].default_value = 1.0
    horiz.inputs["To Max"].default_value = 0.0
    L(norm_x.outputs["Value"], horiz.inputs["Value"])

    # Vertical fade in at bottom (0..0.08) and feather out at top (0.42..0.98)
    v_in = n.new("ShaderNodeMapRange")
    v_in.clamp = True
    v_in.interpolation_type = "SMOOTHSTEP"
    v_in.inputs["From Min"].default_value = 0.0
    v_in.inputs["From Max"].default_value = 0.08
    L(sep.outputs["Y"], v_in.inputs["Value"])

    v_out = n.new("ShaderNodeMapRange")
    v_out.clamp = True
    v_out.interpolation_type = "SMOOTHSTEP"
    v_out.inputs["From Min"].default_value = 0.42
    v_out.inputs["From Max"].default_value = 0.98
    v_out.inputs["To Min"].default_value = 1.0
    v_out.inputs["To Max"].default_value = 0.0
    L(sep.outputs["Y"], v_out.inputs["Value"])

    env1 = n.new("ShaderNodeMath")
    env1.operation = "MULTIPLY"
    L(horiz.outputs["Result"], env1.inputs[0])
    L(v_in.outputs["Result"], env1.inputs[1])

    env = n.new("ShaderNodeMath")
    env.operation = "MULTIPLY"
    L(env1.outputs["Value"], env.inputs[0])
    L(v_out.outputs["Result"], env.inputs[1])

    # Soft feathered upward mist & crisp white droplets (cleaner, less spiky-bush silhouette)
    str_map = n.new("ShaderNodeMapping")
    str_map.inputs["Scale"].default_value = (2.8, 1.4, 1.0)
    L(tc.outputs["UV"], str_map.inputs["Vector"])

    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.6
    nz.inputs["Detail"].default_value = 7.0
    nz.inputs["Roughness"].default_value = 0.62
    L(str_map.outputs["Vector"], nz.inputs["Vector"])

    nz_ramp = n.new("ShaderNodeValToRGB")
    nz_ramp.color_ramp.elements[0].position = 0.38
    nz_ramp.color_ramp.elements[1].position = 0.76
    L(nz.outputs["Fac"], nz_ramp.inputs["Fac"])

    vor1 = n.new("ShaderNodeTexVoronoi")
    vor1.inputs["Scale"].default_value = 14.0
    L(str_map.outputs["Vector"], vor1.inputs["Vector"])

    vor2 = n.new("ShaderNodeTexVoronoi")
    vor2.inputs["Scale"].default_value = 7.0
    L(str_map.outputs["Vector"], vor2.inputs["Vector"])

    d1 = n.new("ShaderNodeMapRange")
    d1.clamp = True
    d1.inputs["From Min"].default_value = 0.12
    d1.inputs["From Max"].default_value = 0.40
    d1.inputs["To Min"].default_value = 0.85
    d1.inputs["To Max"].default_value = 0.0
    L(vor1.outputs["Distance"], d1.inputs["Value"])

    d2 = n.new("ShaderNodeMapRange")
    d2.clamp = True
    d2.inputs["From Min"].default_value = 0.16
    d2.inputs["From Max"].default_value = 0.48
    d2.inputs["To Min"].default_value = 0.75
    d2.inputs["To Max"].default_value = 0.0
    L(vor2.outputs["Distance"], d2.inputs["Value"])

    drop_max = n.new("ShaderNodeMath")
    drop_max.operation = "MAXIMUM"
    L(d1.outputs["Result"], drop_max.inputs[0])
    L(d2.outputs["Result"], drop_max.inputs[1])

    tex_mix = n.new("ShaderNodeMix")
    tex_mix.data_type = "FLOAT"
    tex_mix.inputs[0].default_value = 0.35
    L(nz_ramp.outputs["Color"], tex_mix.inputs[2])
    L(drop_max.outputs["Value"], tex_mix.inputs[3])

    alpha = n.new("ShaderNodeMath")
    alpha.operation = "MULTIPLY"
    L(env.outputs["Value"], alpha.inputs[0])
    L(tex_mix.outputs[0], alpha.inputs[1])

    alpha_soft = n.new("ShaderNodeMath")
    alpha_soft.operation = "MULTIPLY"
    alpha_soft.inputs[1].default_value = 0.78
    L(alpha.outputs["Value"], alpha_soft.inputs[0])

    L(alpha_soft.outputs["Value"], mix.inputs["Fac"])
    L(tr.outputs["BSDF"], mix.inputs[1])
    L(em.outputs["Emission"], mix.inputs[2])
    L(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def make_foam_card_mesh(name, size, m):
    me = bpy.data.meshes.new(name)
    h = size / 2.0
    me.from_pydata([(-h, -h, 0.0), (h, -h, 0.0), (h, h, 0.0), (-h, h, 0.0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate(((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        uv.data[i].uv = c
    me.materials.append(m)
    return me


def make_plume(name, loc, w, h, yaw_deg, tilt_deg, lean_deg, curve_y, m):
    """Curved upward-fanning spray plume sheet with local origin at waterline impact point."""
    bm = bmesh.new()
    nx, nz = 5, 6
    rows = []
    for j in range(nz):
        fv = j / (nz - 1)
        z = fv * h
        bend = curve_y * (fv ** 1.7)
        row = []
        for i in range(nx):
            fu = i / (nx - 1)
            x = (fu - 0.5) * w * (0.45 + 0.55 * fv)
            row.append(bm.verts.new((x, bend, z)))
        rows.append(row)
    uv = bm.loops.layers.uv.verify()
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
            f.smooth = True
            uvs = (
                (i / (nx - 1), j / (nz - 1)),
                ((i + 1) / (nx - 1), j / (nz - 1)),
                ((i + 1) / (nx - 1), (j + 1) / (nz - 1)),
                (i / (nx - 1), (j + 1) / (nz - 1)),
            )
            for lp, c in zip(f.loops, uvs):
                lp[uv].uv = c
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = Euler((math.radians(tilt_deg), math.radians(lean_deg), math.radians(yaw_deg)), "XYZ")
    o.visible_shadow = False
    bpy.context.scene.collection.objects.link(o)
    return o


def main():
    reset()
    granite = wet_granite_material()
    foam_mat = foam_collar_material()
    spray_mat = spray_plume_material()

    stack_meshes = {s[0]: make_stack(*s, granite) for s in STACKS}
    foam_meshes = {s[0]: make_foam_card_mesh(f"rocks_agy_foam_{s[0]}", s[4] * 4.5, foam_mat) for s in STACKS}

    for variant in ("base", "spray"):
        for s in STACKS:
            o = bpy.data.objects.new(f"rocks_agy__{variant}_{s[0]}", stack_meshes[s[0]])
            bpy.context.scene.collection.objects.link(o)
        for i, s in enumerate(STACKS):
            fo = bpy.data.objects.new(f"rocks_agy__{variant}_foam{i}", foam_meshes[s[0]])
            fo.location = (s[1], s[2], 0.03)
            fo.visible_shadow = False
            bpy.context.scene.collection.objects.link(fo)

    # 5 angled directional white sea-spray fountain plumes at the middle-stack impact point
    _name, sx, sy, _h, _rad, _seed = STACKS[1]
    impact = (sx + 0.2, sy - 0.85, 0.0)
    plume_specs = [
        # (w, h, yaw_deg, tilt_out_deg (+ = outward -Y), side_lean_deg (+-30), curve_y)
        (2.8, 3.6, -48.0, 26.0, -28.0, -0.35),
        (3.1, 4.3, -20.0, 18.0, -14.0, -0.28),
        (3.4, 4.7, 6.0, 14.0, 2.0, -0.22),
        (3.0, 4.2, 34.0, 20.0, 16.0, -0.30),
        (2.7, 3.5, 58.0, 28.0, 30.0, -0.35),
    ]
    for i, (w, h, yaw, tilt, lean, curv) in enumerate(plume_specs):
        make_plume(f"rocks_agy__spray_plume{i}", impact, w, h, yaw, tilt, lean, curv, spray_mat)

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for v in ("base", "spray"):
        obs = [o for o in bpy.data.objects if o.name.startswith(f"rocks_agy__{v}_")]
        faces = sum(len(o.evaluated_get(dg).data.polygons) for o in obs)
        lo = [round(min((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box), 3) for k in range(3)]
        hi = [round(max((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box), 3) for k in range(3)]
        print(f"ROCKS_AGY {v}: {len(obs)} objects, {faces} faces, bbox {lo} .. {hi}")
        print("   parts:", ", ".join(sorted(o.name.split('__', 1)[1].split('_', 1)[1] for o in obs)))
    for s in STACKS:
        o = bpy.data.objects[f"rocks_agy__base_{s[0]}"]
        print("STACKTOP", s[0], round(max(v.co.z for v in o.data.vertices), 2))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "rocks_agy.blend"), compress=True)
    print("PROP_OK rocks_agy")


if __name__ == "__main__":
    main()
