"""Episode 4 upgraded prop (Antigravity): 1700s British ship of the line (`warship_agy.blend`).

  blender -b --python studio/props/build_warship_agy.py   (-> studio/props/warship_agy.blend)

Variants `warship_agy__sails_*` and `warship_agy__heel_*`, importing build_vasa / vasa_geom with identical
waterline pivot & hull bounds. Never touches existing Claude files.
Upgrades:
- Procedural wood-grain wear shaders (Noise stretched along X) on WsOchre, WsBlack, WsDeck, WsMast, WsUnder.
- Canvas-weave procedural bump & warm subsurface scattering (Subsurface Weight=0.15) on WsSail.
- In `heel`: furled/clewed canvas sail rolls with dark rope gaskets lashed neatly under the upper yards.
- Vertex-waved billowing Red Ensign (10x4 curved grid with sinusoidal wind wave + UV Union Jack canton).
- V-shaped bow wave & stern wake foam card (z = 0.025m, luminous white Emission+Transparent, visible_shadow=False).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
import build_vasa as bv  # noqa: E402
from build_vasa import DECK_Z, MASTS, NT, NU, mat, u_samples  # noqa: E402
from vasa_geom import MB, TMAX, hb_at, mirror, surf, trs  # noqa: E402


# ---------------------------------------------------------------------------------------------- materials
def wood_wear(name, rgb, rough=0.65, stretch=(1.0, 16.0, 16.0), rough_span=0.14, bump=0.09, scale=10.0, dark_mult=0.65):
    """Procedural plank wood-grain wear shader with stretched Noise grain, color & roughness variation."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n, L = nt.nodes, nt.links.new
    b = n["Principled BSDF"]

    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch
    L(tc.outputs["Object"], mp.inputs["Vector"])

    grain = n.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = scale
    grain.inputs["Detail"].default_value = 8.0
    grain.inputs["Roughness"].default_value = 0.65
    grain.inputs["Distortion"].default_value = 0.45
    L(mp.outputs["Vector"], grain.inputs["Vector"])

    wear = n.new("ShaderNodeTexNoise")
    wear.inputs["Scale"].default_value = 1.8
    wear.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], wear.inputs["Vector"])

    # Combine fine grain and macro wear
    mix_f = n.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.inputs[0].default_value = 0.30
    L(grain.outputs["Fac"], mix_f.inputs[2])
    L(wear.outputs["Fac"], mix_f.inputs[3])

    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.28, 0.78
    ramp.color_ramp.elements[0].color = (rgb[0] * dark_mult, rgb[1] * dark_mult, rgb[2] * dark_mult, 1)
    ramp.color_ramp.elements[1].color = (min(1.0, rgb[0] * 1.12), min(1.0, rgb[1] * 1.12), min(1.0, rgb[2] * 1.12), 1)
    L(mix_f.outputs[0], ramp.inputs["Fac"])
    L(ramp.outputs["Color"], b.inputs["Base Color"])

    mr = n.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.25, 0.75
    mr.inputs["To Min"].default_value = max(0.05, rough - rough_span)
    mr.inputs["To Max"].default_value = min(0.98, rough + rough_span)
    L(mix_f.outputs[0], mr.inputs["Value"])
    L(mr.outputs["Result"], b.inputs["Roughness"])

    bmp = n.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    bmp.inputs["Distance"].default_value = 0.015
    L(grain.outputs["Fac"], bmp.inputs["Height"])
    L(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def sail_canvas_mat(name="WsSailAgy"):
    """Linen canvas sail with procedural orthogonal weave bump and warm subsurface scattering (Weight=0.15)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n, L = nt.nodes, nt.links.new
    b = n["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.15
    b.inputs["Subsurface Scale"].default_value = 0.008
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.78, 0.48)
    b.inputs["Sheen Weight"].default_value = 0.25

    tc = n.new("ShaderNodeTexCoord")
    patch = n.new("ShaderNodeTexNoise")
    patch.inputs["Scale"].default_value = 2.6
    patch.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], patch.inputs["Vector"])

    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.25, 0.78
    ramp.color_ramp.elements[0].color = (0.81, 0.76, 0.64, 1)
    ramp.color_ramp.elements[1].color = (0.90, 0.86, 0.75, 1)
    L(patch.outputs["Fac"], ramp.inputs["Fac"])
    L(ramp.outputs["Color"], b.inputs["Base Color"])

    # Fine orthogonal canvas warp & weft weave bump (high frequency so no large blotchy bands appear)
    w1 = n.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "Y"
    w1.inputs["Scale"].default_value = 220.0
    w1.inputs["Distortion"].default_value = 0.5
    L(tc.outputs["Object"], w1.inputs["Vector"])

    w2 = n.new("ShaderNodeTexWave")
    w2.wave_type = "BANDS"
    w2.bands_direction = "Z"
    w2.inputs["Scale"].default_value = 220.0
    w2.inputs["Distortion"].default_value = 0.5
    L(tc.outputs["Object"], w2.inputs["Vector"])

    weave = n.new("ShaderNodeMath")
    weave.operation = "MULTIPLY"
    L(w1.outputs["Fac"], weave.inputs[0])
    L(w2.outputs["Fac"], weave.inputs[1])

    bmp = n.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.08
    bmp.inputs["Distance"].default_value = 0.004
    L(weave.outputs["Value"], bmp.inputs["Height"])
    L(bmp.outputs["Normal"], b.inputs["Normal"])

    mr = n.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.78, 0.90
    L(patch.outputs["Fac"], mr.inputs["Value"])
    L(mr.outputs["Result"], b.inputs["Roughness"])
    return m


def ensign_material():
    """UV-mapped billowing Red Ensign with Union Jack canton in the upper hoist corner."""
    m = bpy.data.materials.new("WsEnsignAgy")
    m.use_nodes = True
    nt = m.node_tree
    n, L = nt.nodes, nt.links.new
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.78
    b.inputs["Subsurface Weight"].default_value = 0.12
    b.inputs["Subsurface Scale"].default_value = 0.02

    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["UV"], sep.inputs["Vector"])

    # Canton box: u < 0.36 and v > 0.50
    in_u = n.new("ShaderNodeMath")
    in_u.operation = "LESS_THAN"
    in_u.inputs[1].default_value = 0.36
    L(sep.outputs["X"], in_u.inputs[0])

    in_v = n.new("ShaderNodeMath")
    in_v.operation = "GREATER_THAN"
    in_v.inputs[1].default_value = 0.50
    L(sep.outputs["Y"], in_v.inputs[0])

    in_canton = n.new("ShaderNodeMath")
    in_canton.operation = "MULTIPLY"
    L(in_u.outputs["Value"], in_canton.inputs[0])
    L(in_v.outputs["Value"], in_canton.inputs[1])

    # Local canton coordinates cu = u / 0.36, cv = (v - 0.50) / 0.50 in [0, 1]
    cu = n.new("ShaderNodeMapRange")
    cu.inputs["From Min"].default_value, cu.inputs["From Max"].default_value = 0.0, 0.36
    L(sep.outputs["X"], cu.inputs["Value"])
    cv = n.new("ShaderNodeMapRange")
    cv.inputs["From Min"].default_value, cv.inputs["From Max"].default_value = 0.50, 1.0
    L(sep.outputs["Y"], cv.inputs["Value"])

    def band_dist(val_out, center):
        sub = n.new("ShaderNodeMath")
        sub.operation = "SUBTRACT"
        sub.inputs[1].default_value = center
        L(val_out, sub.inputs[0])
        ab = n.new("ShaderNodeMath")
        ab.operation = "ABSOLUTE"
        L(sub.outputs["Value"], ab.inputs[0])
        return ab.outputs["Value"]

    du = band_dist(cu.outputs["Result"], 0.5)
    dv = band_dist(cv.outputs["Result"], 0.5)

    # Diagonal saltires |cu - cv| and |cu + cv - 1|
    diag1_sub = n.new("ShaderNodeMath")
    diag1_sub.operation = "SUBTRACT"
    L(cu.outputs["Result"], diag1_sub.inputs[0])
    L(cv.outputs["Result"], diag1_sub.inputs[1])
    diag1 = n.new("ShaderNodeMath")
    diag1.operation = "ABSOLUTE"
    L(diag1_sub.outputs["Value"], diag1.inputs[0])

    diag2_add = n.new("ShaderNodeMath")
    diag2_add.operation = "ADD"
    L(cu.outputs["Result"], diag2_add.inputs[0])
    L(cv.outputs["Result"], diag2_add.inputs[1])
    diag2_sub = n.new("ShaderNodeMath")
    diag2_sub.operation = "SUBTRACT"
    diag2_sub.inputs[1].default_value = 1.0
    L(diag2_add.outputs["Value"], diag2_sub.inputs[0])
    diag2 = n.new("ShaderNodeMath")
    diag2.operation = "ABSOLUTE"
    L(diag2_sub.outputs["Value"], diag2.inputs[0])

    # White borders (saltires + fimbriation)
    w_u = n.new("ShaderNodeMath"); w_u.operation = "LESS_THAN"; w_u.inputs[1].default_value = 0.14
    L(du, w_u.inputs[0])
    w_v = n.new("ShaderNodeMath"); w_v.operation = "LESS_THAN"; w_v.inputs[1].default_value = 0.15
    L(dv, w_v.inputs[0])
    w_d1 = n.new("ShaderNodeMath"); w_d1.operation = "LESS_THAN"; w_d1.inputs[1].default_value = 0.08
    L(diag1.outputs["Value"], w_d1.inputs[0])
    w_d2 = n.new("ShaderNodeMath"); w_d2.operation = "LESS_THAN"; w_d2.inputs[1].default_value = 0.08
    L(diag2.outputs["Value"], w_d2.inputs[0])

    wm1 = n.new("ShaderNodeMath"); wm1.operation = "MAXIMUM"; L(w_u.outputs["Value"], wm1.inputs[0]); L(w_v.outputs["Value"], wm1.inputs[1])
    wm2 = n.new("ShaderNodeMath"); wm2.operation = "MAXIMUM"; L(w_d1.outputs["Value"], wm2.inputs[0]); L(w_d2.outputs["Value"], wm2.inputs[1])
    is_white = n.new("ShaderNodeMath"); is_white.operation = "MAXIMUM"; L(wm1.outputs["Value"], is_white.inputs[0]); L(wm2.outputs["Value"], is_white.inputs[1])

    # Red St George cross inside white fimbriation
    r_u = n.new("ShaderNodeMath"); r_u.operation = "LESS_THAN"; r_u.inputs[1].default_value = 0.085
    L(du, r_u.inputs[0])
    r_v = n.new("ShaderNodeMath"); r_v.operation = "LESS_THAN"; r_v.inputs[1].default_value = 0.095
    L(dv, r_v.inputs[0])
    is_red_cross = n.new("ShaderNodeMath"); is_red_cross.operation = "MAXIMUM"; L(r_u.outputs["Value"], is_red_cross.inputs[0]); L(r_v.outputs["Value"], is_red_cross.inputs[1])

    # Layer: Blue -> White -> Red Cross -> Red Ensign Field
    c_bw = n.new("ShaderNodeMix"); c_bw.data_type = "RGBA"
    c_bw.inputs[6].default_value = (0.045, 0.095, 0.40, 1)
    c_bw.inputs[7].default_value = (0.92, 0.91, 0.88, 1)
    L(is_white.outputs["Value"], c_bw.inputs[0])

    c_canton = n.new("ShaderNodeMix"); c_canton.data_type = "RGBA"
    c_canton.inputs[7].default_value = (0.65, 0.035, 0.035, 1)
    L(is_red_cross.outputs["Value"], c_canton.inputs[0])
    L(c_bw.outputs[2], c_canton.inputs[6])

    c_flag = n.new("ShaderNodeMix"); c_flag.data_type = "RGBA"
    c_flag.inputs[6].default_value = (0.65, 0.04, 0.04, 1)
    L(in_canton.outputs["Value"], c_flag.inputs[0])
    L(c_canton.outputs[2], c_flag.inputs[7])
    L(c_flag.outputs[2], b.inputs["Base Color"])

    # Cloth weave bump
    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 65.0
    nz.inputs["Detail"].default_value = 5.0
    L(tc.outputs["UV"], nz.inputs["Vector"])
    bmp = n.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.12
    bmp.inputs["Distance"].default_value = 0.004
    L(nz.outputs["Fac"], bmp.inputs["Height"])
    L(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def wake_foam_material():
    """V-shaped bow wave & stern wake aerated white foam shader (Emission+Transparent)."""
    m = bpy.data.materials.new("WsWakeFoamAgy")
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    nt = m.node_tree
    nt.nodes.clear()
    n, L = nt.nodes, nt.links.new
    out = n.new("ShaderNodeOutputMaterial")
    tr = n.new("ShaderNodeBsdfTransparent")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.94, 0.97, 1.0, 1)
    em.inputs["Strength"].default_value = 1.25
    mix = n.new("ShaderNodeMixShader")

    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["UV"], sep.inputs["Vector"])

    # UV.x: 0 = hull edge / bow nose -> 1 = outer wake edge; peak brightness near 0.25..0.55, zero at 0.96
    crest = n.new("ShaderNodeValToRGB")
    els = crest.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.65, 0.65, 0.65, 1)
    m1 = els.new(0.28)
    m1.color = (1.0, 1.0, 1.0, 1)
    m2 = els.new(0.62)
    m2.color = (0.45, 0.45, 0.45, 1)
    els[-1].position, els[-1].color = 0.96, (0.0, 0.0, 0.0, 1)
    L(sep.outputs["X"], crest.inputs["Fac"])

    # UV.y: fade smoothly at very front tip (0..0.06) and tail end of stern wake (0.82..1.0)
    v_in = n.new("ShaderNodeMapRange")
    v_in.clamp = True
    v_in.interpolation_type = "SMOOTHSTEP"
    v_in.inputs["From Min"].default_value, v_in.inputs["From Max"].default_value = 0.0, 0.07
    L(sep.outputs["Y"], v_in.inputs["Value"])

    v_out = n.new("ShaderNodeMapRange")
    v_out.clamp = True
    v_out.interpolation_type = "SMOOTHSTEP"
    v_out.inputs["From Min"].default_value, v_out.inputs["From Max"].default_value = 0.80, 0.99
    v_out.inputs["To Min"].default_value, v_out.inputs["To Max"].default_value = 1.0, 0.0
    L(sep.outputs["Y"], v_out.inputs["Value"])

    # Stretched wake turbulence noise + lacy Voronoi foam cells
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 4.5, 1.0)
    L(tc.outputs["Object"], mp.inputs["Vector"])

    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 4.2
    nz.inputs["Detail"].default_value = 7.0
    nz.inputs["Roughness"].default_value = 0.68
    L(mp.outputs["Vector"], nz.inputs["Vector"])

    vor = n.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 11.0
    L(mp.outputs["Vector"], vor.inputs["Vector"])

    lacy = n.new("ShaderNodeMapRange")
    lacy.clamp = True
    lacy.inputs["From Min"].default_value, lacy.inputs["From Max"].default_value = 0.02, 0.28
    lacy.inputs["To Min"].default_value, lacy.inputs["To Max"].default_value = 1.0, 0.25
    L(vor.outputs["Distance"], lacy.inputs["Value"])

    nz_ramp = n.new("ShaderNodeValToRGB")
    nz_ramp.color_ramp.elements[0].position = 0.30
    nz_ramp.color_ramp.elements[1].position = 0.72
    L(nz.outputs["Fac"], nz_ramp.inputs["Fac"])

    foam_tex = n.new("ShaderNodeMath")
    foam_tex.operation = "MULTIPLY"
    L(nz_ramp.outputs["Color"], foam_tex.inputs[0])
    L(lacy.outputs["Result"], foam_tex.inputs[1])

    e1 = n.new("ShaderNodeMath"); e1.operation = "MULTIPLY"; L(crest.outputs["Color"], e1.inputs[0]); L(v_in.outputs["Result"], e1.inputs[1])
    e2 = n.new("ShaderNodeMath"); e2.operation = "MULTIPLY"; L(e1.outputs["Value"], e2.inputs[0]); L(v_out.outputs["Result"], e2.inputs[1])
    alpha = n.new("ShaderNodeMath"); alpha.operation = "MULTIPLY"; L(e2.outputs["Value"], alpha.inputs[0]); L(foam_tex.outputs["Value"], alpha.inputs[1])

    L(alpha.outputs["Value"], mix.inputs["Fac"])
    L(tr.outputs["BSDF"], mix.inputs[1])
    L(em.outputs["Emission"], mix.inputs[2])
    L(mix.outputs["Shader"], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------------------------------------- geometry
def livery_hull(prefix, mats):
    """Lofted planking with bands by height: [0] below waterline black-brown, ochre 0..0.49, black 0.49..0.98, ochre above."""
    black, ochre, under = mats
    mb = MB(under, ochre, black)
    ts = [TMAX * j / (NT - 1) for j in range(NT)]
    rows = []
    for u in u_samples(NU):
        stb = [surf(u, t) for t in ts]
        rows.append([mirror(p) for p in reversed(stb)] + stb)
    vs = mb.grid(rows)
    for f in mb.bm.faces:
        z = f.calc_center_median().z
        f.material_index = 0 if z < -0.01 else (1 if z < 0.49 else (2 if z < 0.98 else 1))
    for ring, outward in ((vs[0], -1), (vs[-1], 1)):
        f = mb.bm.faces.new(ring)
        f.normal_update()
        if f.normal.x * outward < 0:
            f.normal_flip()
        f.smooth = False
    return mb.obj(f"{prefix}_hull", recalc=False)


def furled_sails(prefix, canvas_mat, rope_mat):
    """Add sculpted furled/clewed canvas sail rolls lashed with rope gaskets under the upper yards in `heel`."""
    specs = (
        ("furled0", MASTS[0][0], MASTS[0][1], 0.78, 1.5, 1.0, math.radians(32)),
        ("furled1", MASTS[1][0], MASTS[1][1], 0.78, 1.5, 1.0, math.radians(32)),
        ("furled2", MASTS[2][0], MASTS[2][1], 0.78, 1.5, 1.0, math.radians(32)),
    )
    objs = []
    for name, mx, mh, zf, w, sh, br in specs:
        mb = MB(canvas_mat, rope_mat)
        z = DECK_Z + mh * zf
        rot = Matrix.Rotation(br, 3, "Z")
        yc = Vector((mx + 0.03, 0.0, z + sh / 2.0 + 0.03))
        y_dir = (rot @ Vector((0.0, 1.0, 0.0))).normalized()
        x_dir = (rot @ Vector((1.0, 0.0, 0.0))).normalized()
        z_dir = Vector((0.0, 0.0, 1.0))

        # Loft tapered bunched sail roll tucked right under the yard
        n_span, n_ring = 29, 14
        half_len = w * 0.52
        n_gaskets = 7
        rings = []
        for i in range(n_span):
            t = i / (n_span - 1)           # 0..1
            s = t * 2.0 - 1.0              # -1..1
            y_pos = s * half_len
            # Pinch inward at each gasket lashing band & bulge slightly in the middle bunt
            env = math.cos(s * math.pi * 0.46) ** 0.55
            pinch = 1.0 - 0.24 * (math.sin(t * (n_gaskets - 1) * math.pi) ** 10)
            rad = (0.022 + 0.056 * env) * pinch
            sag = -0.022 * (1.0 - s * s)
            center = yc + y_dir * y_pos + z_dir * (-0.062 + sag) + x_dir * 0.015
            ring = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                # Slightly squashed horizontal oval tucked under yard
                pt = center + x_dir * (rad * 1.08 * math.cos(a)) + z_dir * (rad * 0.88 * math.sin(a))
                ring.append(pt)
            rings.append(ring)
        mb.prism(rings, mi=0, smooth=True)

        # Dark rope gasket bands wrapping neatly around both yard and furled sail roll
        for g in range(n_gaskets):
            fg = (g + 0.5) / n_gaskets
            sg = fg * 2.0 - 1.0
            y_pos = sg * (half_len * 0.88)
            env = math.cos(sg * math.pi * 0.46) ** 0.55
            rad_s = 0.020 + 0.044 * env
            c_yard = yc + y_dir * y_pos
            c_sail = c_yard + z_dir * (-0.062 - 0.020 * (1.0 - sg * sg)) + x_dir * 0.015
            loop_pts = []
            for k in range(14):
                a = 2.0 * math.pi * k / 14
                # Wrap top of yard (z > 0) and bottom of furled roll (z < 0)
                if math.sin(a) >= 0:
                    p = c_yard + x_dir * (0.036 * math.cos(a)) + z_dir * (0.036 * math.sin(a))
                else:
                    p = c_sail + x_dir * (rad_s * 1.12 * math.cos(a)) + z_dir * (rad_s * 0.95 * math.sin(a))
                loop_pts.append(p)
            # Extrude thin rope ring along y_dir
            r_a = [mb.bm.verts.new(p - y_dir * 0.008) for p in loop_pts]
            r_b = [mb.bm.verts.new(p + y_dir * 0.008) for p in loop_pts]
            for k in range(14):
                kn = (k + 1) % 14
                f = mb.bm.faces.new((r_a[k], r_a[kn], r_b[kn], r_b[k]))
                f.material_index, f.smooth = 1, True
        objs.append(mb.obj(f"{prefix}_{name}"))
    return objs


def ensign(prefix, ensign_mat, wood):
    """Staff on the poop and a vertex-waved 10x4 billowing Red Ensign streaming aft (-X)."""
    mb = MB(ensign_mat, wood)
    x0, z0, z1 = -2.80, 2.28, 3.05
    mb.rod((x0, 0, z0), (x0, 0, z1), 0.012, 1)
    mb.sphere(trs((x0, 0, z1 + 0.015)), 0.02, 1)

    # 10x4 curved quad grid (11 x 5 vertices) with sinusoidal wind wave + UV canton
    nx, nz = 11, 5
    length, height = 0.72, 0.48
    rows = []
    for j in range(nz):
        fv = j / (nz - 1)
        row = []
        for i in range(nx):
            fu = i / (nx - 1)
            x = x0 - fu * length
            y = 0.056 * (fu ** 0.82) * math.sin(fu * 2.7 * math.pi + fv * 0.45)
            z = (z1 - 0.50) + fv * height - 0.026 * fu + 0.010 * fu * math.sin(fu * 3.1 * math.pi)
            row.append(Vector((x, y, z)))
        rows.append(row)

    vs = [[mb.bm.verts.new(p) for p in row] for row in rows]
    uv = mb.bm.loops.layers.uv.verify()
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = mb.bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            f.material_index, f.smooth = 0, True
            uvs = (
                (i / (nx - 1), j / (nz - 1)),
                ((i + 1) / (nx - 1), j / (nz - 1)),
                ((i + 1) / (nx - 1), (j + 1) / (nz - 1)),
                (i / (nx - 1), (j + 1) / (nz - 1)),
            )
            for lp, c in zip(f.loops, uvs):
                lp[uv].uv = c
    return mb.obj(f"{prefix}_ensign", recalc=False)


def wake_card(prefix, wake_mat):
    """V-shaped bow wave & stern wake foam card at z = 0.025m (stays inside hull bounds, visible_shadow=False)."""
    mb = MB(wake_mat)
    z = 0.025
    # Longitudinal stations from bow nose (+3.26) past transom (-2.84) to trailing stern wake (-3.48)
    xs = [3.26, 3.04, 2.70, 2.20, 1.50, 0.60, -0.40, -1.40, -2.30, -2.84, -3.18, -3.48]
    n_x = len(xs)
    uv = mb.bm.loops.layers.uv.verify()

    for side in (-1, 1):
        inner_row = []
        outer_row = []
        for idx, x in enumerate(xs):
            if x >= 3.04:
                # Forward bow cutwater crest ahead of stem
                y_in = 0.01
                y_out = 0.14 if idx == 0 else 0.34
            elif x >= -2.84:
                hb = hb_at(x, 0.0)
                y_in = max(0.02, hb - 0.04)
                # V-shaped bow wave peaks around x = 0.60, hugging tightly within y <= 1.01
                bow_v = max(0.0, (3.04 - x) / 2.44) if x >= 0.60 else 1.0
                if x >= 0.60:
                    spread = 0.34 + 0.56 * bow_v
                else:
                    # Tuck in slightly mid-stern then flare at stern wake
                    t_aft = (0.60 - x) / 3.44
                    spread = 0.90 - 0.28 * math.sin(t_aft * math.pi * 0.75)
                y_out = min(1.01, max(y_in + 0.18, spread))
            else:
                # Trailing stern wake behind transom
                t_st = (-2.84 - x) / 0.64
                y_in = max(0.02, 0.22 * (1.0 - 0.7 * t_st))
                y_out = min(0.92, 0.64 + 0.26 * t_st)
            inner_row.append(mb.bm.verts.new((x, side * y_in, z)))
            outer_row.append(mb.bm.verts.new((x, side * y_out, z)))

        for i in range(n_x - 1):
            v0, v1, v2, v3 = inner_row[i], inner_row[i + 1], outer_row[i + 1], outer_row[i]
            quad = (v0, v1, v2, v3) if side > 0 else (v0, v3, v2, v1)
            f = mb.bm.faces.new(quad)
            f.material_index, f.smooth = 0, True
            f0, f1 = i / (n_x - 1), (i + 1) / (n_x - 1)
            uvs = ((0.0, f0), (0.0, f1), (1.0, f1), (1.0, f0)) if side > 0 else ((0.0, f0), (1.0, f0), (1.0, f1), (0.0, f1))
            for lp, c in zip(f.loops, uvs):
                lp[uv].uv = c

    o = mb.obj(f"{prefix}_wake", recalc=False)
    o.visible_shadow = False
    return o


def build_one(prefix, storm, m):
    black, ochre, under, deckm, mastm, canvas, iron, ensign_m, wake_m = m
    livery_hull(prefix, (black, ochre, under))
    bv.deck(prefix, deckm)
    bv.wales(prefix, black)
    bv.keel(prefix, black)
    bv.sterncastle(prefix, ochre, black)
    bv.quarter_galleries(prefix, ochre, black, black, False)
    bv.transom(prefix, ochre, black, black, True)
    bv.stern_gilt(prefix, black, black, True)
    bv.beakhead(prefix, ochre, black, black, True)
    bv.gun_ports(prefix, ochre, black, iron, False)
    bv.rails(prefix, black)
    bv.masts(prefix, mastm, canvas, with_sails=True)
    drop = ["_flag", "_portlions"]
    if storm:
        # Remove upper topsails & mizzen lateen, but KEEP upper yards _yard01/_yard11/_yard20 for furled sail rolls
        drop += ["_sail01", "_sail11", "_sail20", "_sail2lat", "_yard2lat"]
    for o in [o for o in bpy.data.objects if o.name.startswith(prefix) and any(o.name == prefix + s for s in drop)]:
        bpy.data.objects.remove(o, do_unlink=True)
    if storm:
        furled_sails(prefix, canvas, mastm)
    ensign(prefix, ensign_m, mastm)
    wake_card(prefix, wake_m)


def main():
    bv.reset()
    m = (
        wood_wear("WsBlack", (0.025, 0.025, 0.030), rough=0.48, stretch=(1.0, 16.0, 16.0), rough_span=0.10, bump=0.07, scale=12.0, dark_mult=0.65),
        wood_wear("WsOchre", (0.50, 0.31, 0.060), rough=0.72, stretch=(1.0, 18.0, 18.0), rough_span=0.12, bump=0.10, scale=10.0, dark_mult=0.66),
        wood_wear("WsUnder", (0.050, 0.035, 0.030), rough=0.65, stretch=(1.0, 14.0, 14.0), rough_span=0.12, bump=0.08, scale=9.0, dark_mult=0.68),
        wood_wear("WsDeck", (0.28, 0.20, 0.12), rough=0.68, stretch=(1.0, 22.0, 22.0), rough_span=0.14, bump=0.11, scale=12.0, dark_mult=0.64),
        wood_wear("WsMast", (0.20, 0.13, 0.07), rough=0.64, stretch=(6.0, 6.0, 1.4), rough_span=0.12, bump=0.08, scale=14.0, dark_mult=0.68),
        sail_canvas_mat("WsSail"),
        mat("WsIron", (0.03, 0.03, 0.035), 0.4, 0.6),
        ensign_material(),
        wake_foam_material(),
    )
    build_one("warship_agy__sails", False, m)
    build_one("warship_agy__heel", True, m)
    dg = bpy.context.evaluated_depsgraph_get()
    for v in ("sails", "heel"):
        obs = [o for o in bpy.data.objects if o.name.startswith(f"warship_agy__{v}_")]
        faces = sum(len(o.evaluated_get(dg).data.polygons) for o in obs if o.type == "MESH")
        lo = [round(min((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box), 2) for k in range(3)]
        hi = [round(max((o.matrix_world @ Vector(c))[k] for o in obs for c in o.bound_box), 2) for k in range(3)]
        print(f"WARSHIP_AGY {v}: {len(obs)} objects, {faces} faces, bbox {lo} .. {hi}")
        print("   parts:", ", ".join(sorted(o.name.split('__', 1)[1].split('_', 1)[1] for o in obs)))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "warship_agy.blend"), compress=True)
    print("PROP_OK warship_agy")


if __name__ == "__main__":
    main()
