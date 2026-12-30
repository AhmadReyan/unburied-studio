"""Lit porcelain / obsidian plates for the LF05 cards (owner: cards agent). Every card is a small real set, rendered once per light state;
Remotion switches the lights region by region on the spoken words, so nothing here depends on frame times.

  python <episode>/blender/run_blender.py <this file> [draft [all]] scene [scene ...]   (draft = 45 % size; sequences: every 6th frame, or every frame with all)     all scenes: see SCENES at the bottom
Output: public/aether/plates/<scene>_<state>.png (2112x1188, 10 % room for the camera drift), <scene>.json (regions, 0..1 of the plate), sequences in folders.
"""
import json, math, os, sys
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve()
PUB = HERE.parents[3] / "public" / "aether" / "plates"
EPB = HERE.parents[4] / "longform" / "lf05-ai-superintelligence-agy" / "blender"
ARGS = sys.argv[sys.argv.index("--") + 1:]
DRAFT = "draft" in ARGS
if not DRAFT: PUB = PUB.with_name("plates_full")      # full size waits here until plates/full.py has checked the whole scene and moved it over
W, H = 2112, 1188
FT = r"C:\Windows\Fonts\PERTIBD.TTF"          # Perpetua Titling MT Bold
FL = r"C:\Windows\Fonts\PERTILI.TTF"          # Perpetua Titling MT Light
AMBER, CYAN, GOLD, BONEL = (1., .36, .05), (.075, .74, 1.), (1., .48, .09), (1., .86, .66)
REG = {}


# ---------------------------------------------------------------- basics
def reset(engine="CYCLES", samples=36, w=W, h=H, alpha=False, bloom=.22):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; REG.clear()
    sc.render.engine = engine
    if engine == "CYCLES":
        c = sc.cycles; c.device = "CPU"; c.samples = 20 if DRAFT else samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .06
        c.use_denoising = True; c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.sample_clamp_indirect = 4
    else:
        sc.eevee.taa_render_samples = 24; sc.eevee.use_raytracing = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 45 if DRAFT else 100
    sc.render.film_transparent = alpha
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA" if alpha else "RGB"
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
    bg = next(n for n in wd.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.55, .60, .60, 1); bg.inputs[1].default_value = .012
    if bloom and not alpha:
        g = bpy.data.node_groups.new("finish", "CompositorNodeTree"); sc.compositing_node_group = g
        g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); sc.render.use_compositing = True
        rl = g.nodes.new("CompositorNodeRLayers"); gl = g.nodes.new("CompositorNodeGlare"); out = g.nodes.new("NodeGroupOutput")
        gl.inputs["Type"].default_value = "Bloom"; gl.inputs["Quality"].default_value = "High"; gl.inputs["Threshold"].default_value = 1.2
        gl.inputs["Strength"].default_value = bloom; gl.inputs["Size"].default_value = .5
        g.links.new(rl.outputs["Image"], gl.inputs["Image"]); g.links.new(gl.outputs["Image"], out.inputs[0])
    return sc


def mat(name, col, rough=.3, metal=0., coat=0., noise=0., nscale=6., bump=0., emit=None, es=0., sss=0.):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .12
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Scale"].default_value = .05
    if noise or bump:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = nscale; n.inputs["Detail"].default_value = 7
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value, mr.inputs[2].default_value = .3, .7; mr.inputs[3].default_value, mr.inputs[4].default_value = max(.03, rough - noise), rough + noise
        nt.links.new(n.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs["Roughness"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .02
            nt.links.new(n.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    return m


def glow(m, col=None, s=0.):
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if col: b.inputs["Emission Color"].default_value = (*col, 1)
    b.inputs["Emission Strength"].default_value = s


def porcelain(): return mat("porcelain", (.79, .735, .635), .30, coat=.45, noise=.07, nscale=3.5, bump=.03, sss=.06)
def obsidian(): return mat("obsidian", (.010, .0115, .0125), .16, coat=.3, noise=.08, nscale=2.2)
def stone(): return mat("stone", (.15, .146, .138), .66, noise=.10, nscale=7., bump=.22)
def dark(): return mat("dark", (.006, .006, .0065), .45)
def brass(): return mat("brass", (.50, .32, .14), .28, metal=1., noise=.06)
def lamp_mat(name, col=AMBER): return mat(name, (.03, .025, .02), .35, emit=col, es=0.)


def link(ob): bpy.context.scene.collection.objects.link(ob); return ob


def box(x0, x1, y0, y1, z0, z1, m, bev=.03, seg=4):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.)
    for v in bm.verts: v.co = V((x0 + (v.co.x + .5) * (x1 - x0), y0 + (v.co.y + .5) * (y1 - y0), z0 + (v.co.z + .5) * (z1 - z0)))
    c = V(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    for v in bm.verts: v.co -= c
    if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=seg, profile=.6, affect="EDGES")
    me = bpy.data.meshes.new("box"); bm.to_mesh(me); bm.free(); me.materials.append(m)
    ob = link(bpy.data.objects.new("box", me)); ob.location = c; smooth(ob); return ob


def smooth(ob, ang=40):
    for p in ob.data.polygons: p.use_smooth = True
    try:
        bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.shade_auto_smooth(angle=math.radians(ang)); ob.select_set(False)
    except Exception: pass


def lathe(prof, m, seg=64, sx=1., sy=1., loc=(0, 0, 0)):
    """prof = [(r, z)] from bottom to top"""
    v, f = [], []
    for r, z in prof:
        for k in range(seg): a = 2 * math.pi * k / seg; v.append((r * math.cos(a) * sx, r * math.sin(a) * sy, z))
    for i in range(len(prof) - 1):
        for k in range(seg): k2 = (k + 1) % seg; f.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
    if prof[0][0] > 0 and prof[-1][0] == prof[0][0] and len(prof) >= 4:            # a ring: close it, no lid over the hole
        n = (len(prof) - 1) * seg; f += [(n + k, n + (k + 1) % seg, (k + 1) % seg, k) for k in range(seg)]
    else: f.append(tuple(reversed(range(seg)))); f.append(tuple(range((len(prof) - 1) * seg, len(prof) * seg)))
    me = bpy.data.meshes.new("lathe"); me.from_pydata(v, [], f); me.materials.append(m); ob = link(bpy.data.objects.new("lathe", me)); ob.location = loc; smooth(ob); return ob


def text(s, size, m, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), ext=.03, bev=.006, font=FT, align="CENTER", spacing=1.04, line=.95):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.font = bpy.data.fonts.load(font, check_existing=True); c.size = size; c.extrude = ext; c.bevel_depth = bev; c.bevel_resolution = 2
    c.align_x = align; c.align_y = "CENTER"; c.space_character = spacing; c.space_line = line; c.materials.append(m)
    ob = link(bpy.data.objects.new("text", c)); ob.location, ob.rotation_euler = loc, rot
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); o2 = link(bpy.data.objects.new("text", me)); o2.matrix_world = ob.matrix_world.copy()
    bpy.data.objects.remove(ob); return o2


def engrave(slab, s, size, floor, loc, rot=(math.pi / 2, 0, 0), depth=.05, **kw):
    """Cut the letters into the slab; `floor` = material of the bottom of the letters (a lamp material makes them light up). loc lies ON the surface."""
    n = Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[0], 3, "X") @ V((0, 0, 1))
    cut = text(s, size, floor, loc, rot, ext=depth, bev=0, **kw)
    md = slab.modifiers.new("cut", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cut; md.solver = "EXACT"
    bpy.context.view_layer.objects.active = slab; bpy.context.view_layer.update()
    slab.select_set(True)
    while slab.modifiers[0] != md: bpy.ops.object.modifier_apply(modifier=slab.modifiers[0].name)
    bpy.ops.object.modifier_apply(modifier=md.name); slab.select_set(False); cut.hide_render = True
    fl = text(s, size, floor, V(loc) - n * depth * .92, rot, ext=.0005, bev=0, **kw)
    return fl


def lamp(loc, tgt, e, size=1., col=(1, .93, .83), size_y=None, spread=None, gloss=None):
    l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = size; l.color = col
    if size_y: l.shape = "RECTANGLE"; l.size_y = size_y
    if spread: l.spread = math.radians(spread)
    ob = link(bpy.data.objects.new("l", l)); ob.location = loc; ob.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler(); ob.visible_camera = False; ob.visible_glossy = loc[1] <= 0 if gloss is None else gloss; return ob


def cam(loc, tgt, lens=50, f=None, ortho=None):
    c = bpy.data.cameras.new("c"); c.lens = lens; ob = link(bpy.data.objects.new("c", c)); ob.location = loc
    ob.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.camera = ob
    if ortho: c.type = "ORTHO"; c.ortho_scale = ortho
    if f: c.dof.use_dof = True; c.dof.aperture_fstop = f; c.dof.focus_distance = (V(tgt) - V(loc)).length
    bpy.context.view_layer.update(); return ob


def region(name, obs):
    """0..1 box of one or more objects (or points) in the plate"""
    sc = bpy.context.scene; bpy.context.view_layer.update(); p = []
    for o in obs if isinstance(obs, (list, tuple)) else [obs]:
        p += [o] if isinstance(o, V) else [o.matrix_world @ v.co for v in o.data.vertices]
    q = [world_to_camera_view(sc, sc.camera, x) for x in p]
    REG[name] = [round(x, 5) for x in (min(a.x for a in q), 1 - max(a.y for a in q), max(a.x for a in q), 1 - min(a.y for a in q))]


def shoot(name):
    p = PUB / f"{name}.png"
    if p.exists() and not DRAFT: return               # a finished good picture is never rendered twice
    bpy.context.scene.render.filepath = str(p); bpy.ops.render.render(write_still=True); print("PLATE", name, flush=True)


def save(scene): (PUB / f"{scene}.json").write_text(json.dumps(REG), encoding="utf-8")


def floor(z=0., m=None): return box(-40, 40, -40, 40, z - .5, z, m or obsidian(), 0)


# ---------------------------------------------------------------- models
def head(x=0., y=0., z=0., s=1., visor=None, turn=0.):
    """A plain porcelain head, not AETHER: egg skull, one lit slit, neck, round foot. 1.0 high, faces -Y. Returns (objects, lamp material)."""
    por, drk = porcelain(), dark(); vis = visor or lamp_mat("visor", CYAN); seg, v, f, fm = 96, [], [], []
    # z, half width, front, back
    prof = [(-.030, .001, .10, -.06), (-.028, .070, .185, -.01), (-.012, .118, .240, .04), (.03, .162, .275, .09), (.10, .203, .302, .15), (.19, .238, .318, .21), (.30, .260, .326, .27), (.375, .264, .330, .305), (.405, .268, .331, .315), (.418, .268, .331, .318), (.44, .270, .331, .322), (.48, .272, .330, .328), (.502, .273, .328, .331), (.515, .273, .328, .333), (.58, .271, .318, .336), (.66, .256, .291, .322), (.74, .222, .245, .283), (.80, .178, .193, .228), (.85, .120, .128, .155), (.88, .064, .066, .085), (.89, .001, .001, .001)]
    fine = []                                         # cubic through the points, so the outline has no corners
    for j in range(len(prof) - 1):
        p0, p1, p2, p3 = (np.array(prof[min(len(prof) - 1, max(0, j + q))]) for q in (-1, 0, 1, 2)); n_ = 1 if .40 <= p1[0] < .515 else 4
        for t in np.arange(n_) / n_: m1 = (p2 - p0) / max(1e-6, p2[0] - p0[0]) * (p2[0] - p1[0]); m2 = (p3 - p1) / max(1e-6, p3[0] - p1[0]) * (p2[0] - p1[0]); q = (2 * t ** 3 - 3 * t * t + 1) * p1 + (t ** 3 - 2 * t * t + t) * m1 + (3 * t * t - 2 * t ** 3) * p2 + (t ** 3 - t * t) * m2; fine.append((q[0], max(.001, q[1]), q[2], q[3]))
    prof = [(a, b * 1.10, c, d) for a, b, c, d in fine + [prof[-1]]]; zs = [q[0] for q in prof]
    for zz, rx, yf, yb in prof:
        for k in range(seg):
            a = 2 * math.pi * k / seg; c, sn = math.cos(a), math.sin(a); e = 2 / 2.35; cx, cy = math.copysign(abs(c) ** e, c), math.copysign(abs(sn) ** e, sn); front = max(0., -sn)
            i_ = .022 if .43 < zz < .51 and front > .22 else 0.
            v.append(((rx - i_) * cx, ((yf - i_) * cy if cy < 0 else yb * cy), zz + .27))
    for j in range(len(prof) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg; a = 2 * math.pi * (k + .5) / seg; front = -math.sin(a); f.append((j * seg + k, j * seg + k2, (j + 1) * seg + k2, (j + 1) * seg + k))
            mz = (zs[j] + zs[j + 1]) / 2; band = .41 < mz < .51 and front > .22; fm.append((2 if .435 < mz < .49 and front > .48 else 1) if band else 0)
    me = bpy.data.meshes.new("head"); me.from_pydata(v, [], f)
    for m in (por, drk, vis): me.materials.append(m)
    me.polygons.foreach_set("material_index", fm); h = link(bpy.data.objects.new("head", me)); smooth(h, 50); ears = []
    for sx in (-1, 1): e_ = lathe([(0, 0), (.075, 0), (.085, .012), (.085, .03), (.05, .042), (.05, .03), (0, .03)], por, 48); e_.rotation_euler = (0, sx * math.pi / 2, 0); e_.location = (sx * .282, .05, .70); ears.append(e_)
    bpy.context.view_layer.update()
    n = lathe([(.115, .06), (.105, .14), (.105, .20), (.12, .30)], drk, 48); b = lathe([(.0, 0), (.25, 0), (.262, .012), (.262, .05), (.25, .062), (.13, .07), (.12, .09), (0, .09)], por, 72)
    rings = [lathe([(.10, q), (.118, q + .008), (.118, q + .016), (.10, q + .024)], brass(), 48) for q in (.13, .185)]
    obs = [h, n, b, *rings, *ears]
    for o in obs: o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(s, 4) @ o.matrix_world
    return obs, vis


def capsule(bm, a, b, ra, rb, seg=14):
    a, b = V(a), V(b); d = b - a; q = d.to_track_quat("Z", "Y"); L = d.length; rings = []
    for i in range(5): t = math.pi / 2 * i / 4; rings.append((ra * math.sin(t) + 1e-5, -ra * math.cos(t)))
    for i in range(5): t = math.pi / 2 * i / 4; rings.append((rb * math.cos(t) + 1e-5, L + rb * math.sin(t)))
    vs = [[bm.verts.new(a + q @ V((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z))) for k in range(seg)] for r, z in rings]
    for i in range(len(vs) - 1):
        for k in range(seg): bm.faces.new((vs[i][k], vs[i][(k + 1) % seg], vs[i + 1][(k + 1) % seg], vs[i + 1][k]))


def dog_mesh(por):
    """The robot dog of the film (blender/build_dog.py, read only), caught in mid step and joined to one mesh. 1.0 long, body along +X."""
    sys.path.insert(0, str(EPB)); import build_dog as D
    c = bpy.data.collections.new("dogsrc"); bpy.context.scene.collection.children.link(c); D.Dog(c, (0, 0), 0, 14, acts=[("walk", -40, 60, 1.8)], look=[(1, 0, 4)]); bpy.context.scene.frame_set(12); dg = bpy.context.evaluated_depsgraph_get()
    grey, dk, met = mat("dog_g", (.36, .33, .29), .45), mat("dog_d", (.022, .022, .023), .45), mat("dog_m", (.42, .41, .39), .3, metal=1.); lens = lamp_mat("dog_lamp"); glow(lens, (1, .93, .8), 5)
    swap = dict(dog_white=por, dog_grey=grey, dog_dark=dk, dog_metal=met, dog_rubber=dk, dog_lens=dk); bm = bmesh.new(); slots = [por, grey, dk, met, lens]
    for o in list(c.objects):
        e = o.evaluated_get(dg); m = bpy.data.meshes.new_from_object(e, depsgraph=dg); m.transform(Matrix.Scale(1.6, 4) @ e.matrix_world); k = [slots.index(swap.get(x.name, lens)) for x in m.materials]
        n0 = len(bm.faces); bm.from_mesh(m); bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]: f.material_index = k[min(f.material_index, len(k) - 1)]; f.smooth = True
    for o in list(c.objects): bpy.data.objects.remove(o)
    me = bpy.data.meshes.new("dog"); bm.to_mesh(me); bm.free(); [me.materials.append(m) for m in slots]; me.set_sharp_from_angle(angle=math.radians(34)); bpy.context.scene.frame_set(1); return me


def button(x, y, z, s=1., red=None):
    r = red or mat("red", (.50, .018, .012), .28, coat=.5, emit=(1, .05, .02), es=.25)
    a = lathe([(0, 0), (.36, 0), (.38, .02), (.38, .10), (.36, .12), (.27, .125), (.265, .11), (0, .11)], brass(), 72); b = lathe([(0, .10), (.235, .10), (.24, .12), (.24, .19), (.225, .215), (.17, .23), (0, .235)], r, 72)
    for o in (a, b): o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Scale(s, 4)
    return [a, b]


# ---------------------------------------------------------------- scenes
def choice():
    reset(); lm = lamp_mat("cut"); s = box(-7, 7, 0, 1, -4, 4, mat("slate", (.060, .062, .062), .42, noise=.12, nscale=1.6, bump=.10, coat=.15), .04)
    a = engrave(s, "THE CHOICE", 1.18, lm, (-.1, 0, .72), depth=.12); b = engrave(s, "IS REAL", 1.18, lm, (-.1, 0, -.78), depth=.12)
    cam((1.5, -10.6, -.9), (.0, 0, -.03), 46); region("l1", a); region("l2", b)
    lamp((-6.5, -1.3, 4.6), (0, 0, 0), 150, .5, size_y=4, gloss=False); lamp((7, -3, -2), (2, 0, 0), 18, 2, (.75, .92, .92), gloss=False); shoot("choice_off")
    glow(lm, AMBER, 3.4); shoot("choice_on"); save("choice")


def rule():
    reset(); s = box(-6.2, 6.2, 0, 1.2, 0, 8.6, stone(), .10, 3); d = mat("cutfloor", (.012, .012, .012), .8); f1 = engrave(s, "NEVER HARM", 1.32, d, (0, 0, 4.75), depth=.20); f2 = engrave(s, "A HUMAN", 1.32, d, (0, 0, 3.05), depth=.20)
    floor(); cam((-1.9, -11.2, 1.9), (-.05, 0, 3.75), 41); region("l1", f1); region("l2", f2)
    lamp((-9, -6, 9), (0, 0, 4), 190, 3, (.80, .92, .92)); shoot("rule_off")
    lamp((-9.5, -2.6, 9.6), (.8, 0, 3.7), 5200, .5, size_y=1.2, gloss=False); lamp((7.5, -3, 1.0), (1, 0, 3.4), 160, .8, AMBER, gloss=False); shoot("rule_on"); save("rule")


def heads():
    reset(); floor(); vis = lamp_mat("visor", CYAN)
    for i in range(10): x = (i - 4.5) * .98; obs, _ = head(x, .10 * abs(i - 4.5) * .35, 0, 1.14, vis, turn=-(i - 4.5) * 1.3); REG_OBS.setdefault("heads", []).append(obs)
    cam((0, -10.6, 2.35), (0, 0, 1.42), 38)
    for i, o in enumerate(REG_OBS.pop("heads")): region(f"h{i}", o)
    lamp((-4, -4.5, 6), (0, 0, .4), 55, 3, size_y=1.2); lamp((0, 4, 3.2), (0, 0, .5), 55, 9, (.78, .93, .93), size_y=.6); shoot("heads_off")
    lamp((-3, -5, 6), (0, 0, .5), 330, 3, size_y=1.4); glow(vis, CYAN, 7.); shoot("heads_on"); save("heads")


REG_OBS = {}


def bust():
    reset(); floor(); vis = lamp_mat("visor", CYAN); obs, _ = head(-1.05, 0, .42, 2.0, vis, turn=20); p = box(-1.95, -.15, -.85, .85, 0, .42, porcelain(), .03)
    cam((0, -7.2, 1.95), (.05, 0, 1.22), 47, f=2.8); region("head", obs); region("plinth", p)
    lamp((-4, -3, 4.5), (-1, 0, 1.2), 42, 1.4); lamp((1.6, 2.4, 2.6), (-1, 0, 1.4), 60, 1.4, (.78, .93, .93)); shoot("bust_off")
    lamp((-3.4, -3.6, 4.4), (-1, 0, 1.3), 230, 1.6); glow(vis, CYAN, 7.); shoot("bust_on"); save("bust")


def doors():
    reset(); floor(); L, R = lamp_mat("doorL", AMBER), lamp_mat("doorR", BONEL); por = porcelain(); wall = mat("wall", (.05, .049, .047), .55, noise=.1, nscale=3, bump=.08)
    xs = (-2.55, 2.55); w, h = 1.05, 3.0
    for x0, x1 in ((-14, xs[0] - w), (xs[0] + w, xs[1] - w), (xs[1] + w, 14)): box(x0, x1, 0, .6, 0, 9, wall, 0)
    for x in xs: box(x - w, x + w, 0, .6, h, 9, wall, 0)
    for x, m, t in ((xs[0], L, "FREE USERS"), (xs[1], R, "PAYING USERS")):
        a = box(x - w - .16, x - w, -.10, .2, 0, h + .16, por, .03); b = box(x + w, x + w + .16, -.10, .2, 0, h + .16, por, .03); c = box(x - w, x + w, -.10, .2, h, h + .16, por, .03)
        pan = box(x - w, x + w, 2.6, 2.7, 0, h, m, 0); box(x - w - .4, x - w, .6, 2.7, 0, h + .2, por, 0); box(x + w, x + w + .4, .6, 2.7, 0, h + .2, por, 0)
        k = "L" if x < 0 else "R"; tt = text(t, .43, por, (x, -.02, h + .56), ext=.03, bev=.008); region_later.append((f"door{k}", [a, b, c])); region_later.append((f"name{k}", [tt]))
        o = [x, -.04, h + 1.36]; iris = lamp_mat("iris" + k, AMBER if k == "L" else BONEL); lid = por; op = k == "L"
        obs = [lathe([(.50 * math.cos(t), .50 * math.sin(t)) for t in np.linspace(-1.5, 1.5, 24)], dark(), 64)]
        if op:
            ir = lathe([(.0, 0), (.235, 0), (.235, .03), (.13, .03), (.13, .0)], iris, 64); ir.rotation_euler = (math.pi / 2, 0, 0); ir.location = (0, -.462, 0); obs.append(ir)
        for sg in (1, -1):          # two porcelain lids, spherical bands
            v, f, n1, n2 = [], [], 40, 14; e0 = 30 if op else 1.2
            for i in range(n1 + 1):
                a_ = math.pi * i / n1; lo = e0 * math.sin(a_) ** .8
                for j in range(n2 + 1): e = math.radians(lo + (88 - lo) * j / n2); v.append((-.54 * math.cos(a_) * math.cos(e), -.54 * math.sin(a_) * math.cos(e), sg * .54 * math.sin(e)))
            for i in range(n1):
                for j in range(n2): q = (i * (n2 + 1) + j, (i + 1) * (n2 + 1) + j, (i + 1) * (n2 + 1) + j + 1, i * (n2 + 1) + j + 1); f.append(q if sg > 0 else q[::-1])
            me = bpy.data.meshes.new("lid"); me.from_pydata(v, [], f); me.materials.append(lid); ob = link(bpy.data.objects.new("lid", me)); md = ob.modifiers.new("s", "SOLIDIFY"); md.thickness = .03; smooth(ob); obs.append(ob)
        for ob in obs: ob.matrix_world = Matrix.Translation(o) @ ob.matrix_world
        region_later.append((f"eye{k}", obs[:1]))
    cam((0, -13.2, 2.1), (0, 0, 2.52), 42)
    for n, o in region_later: region(n, o)
    region_later.clear()
    lamp((0, -7, 9), (0, 0, 3), 70, 6, size_y=1.5); shoot("doors_off")
    glow(L, AMBER, 3.2); glow(bpy.data.materials["irisL"], AMBER, 8); a = lamp((-2.55, -4, 7), (-2.55, 0, 4), 150, 1, spread=60); shoot("doors_L"); glow(L, None, 0); glow(bpy.data.materials["irisL"], None, 0); a.hide_render = True
    glow(R, BONEL, 1.5); lamp((2.55, -4, 7), (2.55, 0, 4), 150, 1, spread=60); shoot("doors_R"); save("doors")


region_later = []


def tile_slab(cx, cz, size, lm, tilt=0., n=10):
    """slab in the XZ plane with n x n raised square tiles; returns the tiles, row by row from the top left"""
    por = porcelain(); s = box(cx - size / 2 - .12, cx + size / 2 + .12, .05, .35, cz - size / 2 - .12, cz + size / 2 + .12, dark(), .04); out = []; p = size / n; g = p * .09
    for j in range(n):
        for i in range(n): x = cx - size / 2 + i * p; z = cz + size / 2 - j * p; out.append(box(x + g, x + p - g, -.05, .12, z - p + g, z - g, lm, .022, 3))
    return s, out


def tiles2():
    reset(); floor(); lm = porcelain(); reg = []
    for k, x in (("L", -2.35), ("R", 2.35)):
        s, t = tile_slab(x, 1.92, 3.5, lm); reg += [(f"slab{k}", [s])] + [(f"{k}{i}", [o]) for i, o in enumerate(t)]
    cam((0, -12.6, 2.6), (0, 0, 1.70), 41)
    for n, o in reg: region(n, o)
    lamp((-5.5, -3.6, 6), (-2, 0, 1.8), 190, 1.4, size_y=3, gloss=False); lamp((-.6, -3.6, 6), (2.6, 0, 1.8), 190, 1.4, size_y=3, gloss=False); lamp((0, 3, 5), (0, 0, 3), 90, 8, (.78, .93, .93), size_y=.5); shoot("tiles2_off")
    amber_tiles(lm); shoot("tiles2_on"); save("tiles2")


def amber_tiles(m, s=1.15):
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.60, .19, .03, 1); glow(m, (1., .30, .03), s)


def climb():
    reset(); floor(); lm = porcelain().copy(); lm.name = "tilep"; s, t = tile_slab(-3.0, 2.12, 3.9, lm); por = porcelain()
    face = box(-.35, 5.55, 0, .6, 0, 4.14, por, .07); cutters = []
    for i in range(2):
        x = .02 + i * 1.86; c = box(x, x + 1.74, -.3, .32, .55, 3.62, dark(), .05); md = face.modifiers.new("w", "BOOLEAN"); md.object = c; md.solver = "EXACT"; c.hide_render = True; cutters.append((x, x + 1.74))
        box(x - .02, x + 1.76, .30, .34, .5, 3.66, mat("drum", (.022, .023, .024), .5), 0)
    pc = text("%", 1.55, mat("ink", (.02, .02, .021), .4), (4.62, -.01, 2.08), ext=.015, bev=.004)
    cam((.2, -13.6, 2.6), (.22, 0, 2.02), 43); region("slab", s); region("face", face)
    for i, (a, b) in enumerate(cutters): region(f"w{i}", [V((a, 0, .55)), V((b, 0, 3.62))])
    for i, o in enumerate(t): region(f"t{i}", o)
    lamp((-5.5, -3.8, 6.5), (-2.6, 0, 1.8), 230, 1.4, size_y=3, gloss=False); lamp((-.4, -4.2, 6.5), (2.9, 0, 2), 330, 1.4, size_y=3, gloss=False); lamp((0, 3, 5), (0, 0, 3), 90, 8, (.78, .93, .93), size_y=.5); shoot("climb_off")
    amber_tiles(lm); shoot("climb_on"); save("climb")


def digits():
    for d in range(10):
        reset(samples=40, w=400, h=560, alpha=True); por = porcelain(); text(str(d), 4.3, por, (0, 0, 0), ext=.10, bev=.045)
        cam((0, -30, 0), (0, 0, 0), 50, ortho=5.6); bpy.context.scene.camera.data.sensor_fit = "VERTICAL"; bpy.context.scene.camera.data.ortho_scale = 4.6
        lamp((-4, -5, 6), (0, 0, 0), 1500, 1.5, size_y=3); lamp((5, -4, -3), (0, 0, 0), 60, 3, AMBER); shoot(f"digit_{d}")


def blocks():
    """falling-block cells and the two pause bars, seen from the front"""
    for n, col, r in (("bone", (.79, .735, .635), .3), ("smoke", (.105, .108, .108), .28), ("clay", (.40, .235, .125), .36), ("ember", (.62, .24, .05), .3)):
        reset(samples=40, w=160, h=160, alpha=True); m = mat("b", col, r, coat=.5, noise=.05, bump=.02, emit=AMBER, es=.9 if n == "ember" else 0.); box(-.485, .485, -.35, .35, -.485, .485, m, .07, 5)
        cam((0, -20, 0), (0, 0, 0), 50, ortho=1.0); lamp((-3, -5, 6), (0, 0, 0), 330, 2); lamp((4, -4, -2), (0, 0, 0), 22, 3, (.8, .93, .93)); shoot(f"cell_{n}")
    reset(w=700, h=700, alpha=True); por = porcelain()
    for x in (-.95, .95): box(x - .52, x + .52, -.45, .45, -1.9, 1.9, por, .10, 5)
    cam((1.2, -14, .9), (0, 0, 0), 100); lamp((-4, -5, 6), (0, 0, 0), 700, 2); lamp((5, 1, 0), (0, 0, 0), 500, 2, AMBER); shoot("bars")


def well():
    reset(); floor(); por = porcelain(); c = .5; nx, nz = 9, 14; x0, z0 = .9, .62; x1, z1 = x0 + nx * c, z0 + nz * c
    f = box(x0 - .55, x1 + .55, 0, 1.4, 0, z1 + .5, por, .10); k = box(x0, x1, -.4, .8, z0, z1, dark(), 0); md = f.modifiers.new("w", "BOOLEAN"); md.object = k; md.solver = "EXACT"; k.hide_render = True
    back = mat("back", (.016, .017, .018), .42, noise=.05); box(x0 - .05, x1 + .05, .78, .8, z0 - .05, z1 + .05, back, 0)
    g = mat("grid", (.10, .10, .098), .5)
    for i in range(1, nx): box(x0 + i * c - .008, x0 + i * c + .008, .765, .78, z0, z1, g, 0)
    for j in range(1, nz): box(x0, x1, .765, .78, z0 + j * c - .008, z0 + j * c + .008, g, 0)
    cam((0, -40, 4.1), (0, 0, 4.1), 50, ortho=16.4); region("well", [V((x0, 0, z0)), V((x1, 0, z1))]); region("front", f)
    lamp((-7, -9, 11), (2, 0, 4), 900, 2.5); lamp((9, -6, 2), (3, 0, 3), 60, 3, (.78, .93, .93)); lamp((3, -.3, 8.2), (3, .8, 0), 25, 3.5, size_y=.5); shoot("well"); save("well")


def screen():
    reset(); floor(); por = porcelain(); f = box(-5.0, 5.0, 0, 1.3, 0, 6.0, por, .16); k = box(-4.5, 4.5, -.3, .30, .62, 5.55, dark(), .10); md = f.modifiers.new("w", "BOOLEAN"); md.object = k; md.solver = "EXACT"; k.hide_render = True
    gl = mat("glass", (.008, .009, .0095), .10, coat=1.); box(-4.55, 4.55, .27, .29, .57, 5.6, gl, 0)
    cam((0, -15.5, 3.3), (0, 0, 2.66), 41); region("glass", [V((-4.5, .1, .62)), V((4.5, .1, 5.55))]); region("desk", [V((-20, 0, 0)), V((20, 0, 0))])
    lamp((-7, -5, 9), (0, 0, 3), 700, 2, size_y=4); lamp((4, 4, 7), (0, 0, 5), 90, 5, (.78, .93, .93), size_y=.6); shoot("screen_off")
    e = lamp((0, -.05, 3.4), (0, -9, -1), 160, 8, AMBER, size_y=4.2); shoot("screen_on"); save("screen")


def p97():
    reset(); floor(); por = porcelain(); n = text("97%", 3.6, por, (1.05, 0, 1.42), ext=.22, bev=.035, spacing=1.0); u = text("UP TO", 1.0, por, (-3.55, -.35, .39), ext=.12, bev=.02)
    zf = min((n.matrix_world @ v.co).z for v in n.data.vertices); n.location.z -= zf; zf = min((u.matrix_world @ v.co).z for v in u.data.vertices); u.location.z -= zf
    cam((-1.0, -12.4, 1.35), (-.55, 0, 1.92), 42); region("num", n); region("upto", u)
    lamp((-6, -5, 6), (0, 0, 1.5), 28, 2); lamp((0, 4, 5), (0, 0, 1.5), 60, 8, (.78, .93, .93), size_y=.6); shoot("p97_off")
    lamp((-5, -5, 5), (0, 0, 1.5), 430, 2); lamp((1.2, 1.9, .5), (.9, 0, 1.6), 260, 3.6, AMBER, size_y=.7); fl = lamp_mat("floorglow"); b_ = box(-1.7, 4.0, .55, .62, .0, .05, fl, 0); glow(fl, AMBER, 9); shoot("p97_on"); save("p97")


def dogs():
    reset(); floor(); por = porcelain(); me = dog_mesh(por); reg = []
    for j in range(5):
        for i in range(20): ob = link(bpy.data.objects.new("dog", me)); ob.location = ((i - 9.5) * 1.06 - .05, (2 - j) * 1.75, 0); ob.rotation_euler.z = math.radians(-10); ob.scale = (.93,) * 3; reg.append((f"d{i * 5 + j}", [ob]))
    cam((0, -24.0, 15.0), (0, .1, 1.95), 40)
    for n, o in reg: region(n, o)
    lamp((-9, -8, 12), (0, 0, 0), 2300, 4); lamp((5, -17, 7), (0, 0, .4), 1100, 5, gloss=False); lamp((0, 9, 7), (0, 0, 0), 420, 16, (.78, .93, .93), size_y=1); shoot("dogs_white")
    amber_tiles(por, 1.1); shoot("dogs_amber"); save("dogs")


def dogs2():
    """The same hundred dogs from close by: all calm, then the one in front amber."""
    reset(); floor(); por = porcelain(); me = dog_mesh(por); hero = None
    for j in range(5):
        for i in range(20):
            ob = link(bpy.data.objects.new("dog", me)); ob.location = ((i - 9.5) * 1.06 - .05, (2 - j) * 1.75, 0); ob.rotation_euler.z = math.radians(-10); ob.scale = (.93,) * 3
            if (i, j) == (7, 4): hero = ob
    x = hero.location.x; cam((x + 1.75, -7.0, 1.15), (x + .62, -3.5, .60), 38); region("dog", [hero])
    lamp((x - 4, -8, 5), (x, -3.5, .4), 520, 2.5); lamp((x + 5, 3, 4), (x, -2, .4), 420, 5, (.78, .93, .93), size_y=1); shoot("dogs2_off")
    hero.data = me.copy(); a = por.copy(); hero.data.materials[0] = a; amber_tiles(a, .55); lamp((x + .4, -5.2, 1.9), (x, -3.5, .3), 40, .8, AMBER, gloss=False); shoot("dogs2_on"); save("dogs2")


def goals():
    reset(); por = porcelain(); tb = box(-12, 12, -8, 8, -.6, 0, obsidian(), 0); R0 = (0, 0, 0); it = []
    d = lathe([(0, 0), (1.62, 0), (1.68, .05), (1.68, .22), (1.62, .28), (0, .28)], por, 128, loc=(-3.95, 0, 0)); g0 = lamp_mat("g0"); a = engrave(d, "ANY\nGOAL", .82, g0, (-3.95, 0, .28), rot=R0, depth=.06); it.append(("goal", [d]))
    for i, (y, t, sz) in enumerate(((2.05, "STAY ON", .72), (0, "GET MORE", .72), (-2.05, "DO NOT LET THEM\nCHANGE THE GOAL", .47))):
        p = box(.35, 6.05, y - .78, y + .78, 0, .28, por, .05); m = lamp_mat(f"g{i + 1}"); engrave(p, t, sz, m, (3.2, y, .28), rot=R0, depth=.06); it.append((f"p{i + 1}", [p]))
        c = lamp_mat(f"line{i + 1}"); cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .035; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(1)
        for q, (co, hl, hr) in zip(sp.bezier_points, (((-2.3, y * .18, .02), (-3, y * .18, .02), (-1.1, y * .18, .02)), ((.36, y, .02), (-.9, y, .02), (1, y, .02)))): q.co, q.handle_left, q.handle_right = co, hl, hr
        cu.materials.append(c); cu.resolution_u = 40; link(bpy.data.objects.new("c", cu)); it.append((f"l{i + 1}", [V((-2.3, y * .18, 0)), V((.36, y, 0))]))
    cam((.50, -9.6, 10.2), (.58, -.10, 0), 36)
    for n, o in it: region(n, o)
    lamp((-6, 5, 6), (0, 0, 0), 520, 1.5, size_y=4, gloss=False); lamp((6, -7, 5), (2, 0, 0), 30, 4, (.78, .93, .93)); shoot("goals_off")
    for i in range(4): glow(bpy.data.materials[f"g{i}"], AMBER, 6)
    for i in range(3): glow(bpy.data.materials[f"line{i + 1}"], AMBER, 4)
    shoot("goals_on"); save("goals")


YEARS = (1994, 2013, 2016, 2024, 2025, 2026, 2034)


def timeline():
    reset(); por = porcelain(); s = box(-12, 12, -6, 6, -.6, 0, obsidian(), 0); it = []; xs = [-4.95 + i * 1.55 for i in range(6)] + [4.95]
    ln = lamp_mat("line"); box(xs[0], xs[5], -.022, .022, -.01, .03, ln, .01)
    dots = lamp_mat("dots", BONEL); x = xs[5] + .36
    while x < xs[6] - .3: lathe([(0, 0), (.045, 0), (.045, .03), (0, .04)], dots, 24, loc=(x, 0, 0)); x += .26
    for i, (x, y) in enumerate(zip(xs, YEARS)):
        last = i == 6; lm = lamp_mat(f"pin{i}", BONEL if last else AMBER)
        if last: a = lathe([(.17, 0), (.23, 0), (.23, .10), (.17, .10)], lm, 64, loc=(x, 0, 0)); a.data.polygons[-1].select = False
        else: a = lathe([(0, .10), (.12, .10), (.115, .17), (.07, .21), (0, .22)], lm, 48, loc=(x, 0, 0)); lathe([(0, 0), (.21, 0), (.21, .08), (.18, .11), (0, .11)], por, 48, loc=(x, 0, 0))
        t = text(str(y), .60 if not last else .74, por if not last else mat("ghost", (.56, .53, .47), .4), (x, .78, .012), rot=(0, 0, 0), ext=.012, bev=.003); it += [(f"y{i}", [t]), (f"p{i}", [a])]
    cam((.08, -6.6, 10.6), (.08, .22, 0), 34)
    for n, o in it: region(n, o)
    lamp((-3, -6, 7), (0, 0, 0), 130, 1.5, size_y=4, gloss=False); shoot("timeline_off")
    lamp((-3, -6, 7), (0, 0, 0), 900, 1.5, size_y=4, gloss=False)
    for i in range(7): glow(bpy.data.materials[f"pin{i}"], None, 4 if i < 6 else 3)
    glow(ln, AMBER, 3.4); glow(dots, BONEL, 4); shoot("timeline_on"); save("timeline")


def endwall():
    """Orthographic, so the niches match YouTube's elements to the pixel (1 unit = 100 px of 1920x1080)."""
    reset(w=1920, h=1080); por = porcelain(); X = lambda px: (px - 960) / 100; Z = lambda py: (540 - py) / 100; wl = mat("wall", (.032, .032, .031), .5, noise=.1, nscale=2.5, bump=.05)
    w = box(-14, 14, 0, 1.2, -9, 9, wl, 0); it = []; am = lamp_mat("edge")
    for i, x in enumerate((152, 1032)):
        f = box(X(x) - .14, X(x + 736) + .14, -.10, .4, Z(646) - .14, Z(232) + .14, por, .04); c = box(X(x), X(x + 736), -.3, .5, Z(646), Z(232), dark(), 0)
        for o in (w, f): md = o.modifiers.new("n", "BOOLEAN"); md.object = c; md.solver = "EXACT"
        c.hide_render = True; box(X(x) - .1, X(x + 736) + .1, .48, .5, Z(646) - .1, Z(232) + .1, dark(), 0); it.append((f"n{i}", [V((X(x), 0, Z(646))), V((X(x + 736), 0, Z(232)))]))
        box(X(x), X(x + 736), .30, .34, Z(232) - .05, Z(232), am, 0)
    r = lathe([(1.12, 0), (1.26, 0), (1.29, .04), (1.26, .12), (1.12, .12)], por, 128); r.rotation_euler = (math.pi / 2, 0, 0); r.location = (0, 0, Z(920)); b = lathe([(0, 0), (1.11, 0), (1.11, .02), (0, .02)], dark(), 128); b.rotation_euler = (math.pi / 2, 0, 0); b.location = (0, 0, Z(920))
    cam((0, -30, 0), (0, 0, 0), 50, ortho=19.2)
    for n, o in it: region(n, o)
    lamp((-9, -4, 8), (0, 0, 0), 70, 2, size_y=4); shoot("endwall_off"); lamp((-9, -4, 8), (0, 0, 0), 420, 2, size_y=4); lamp((6, -8, 7), (3, 0, 0), 420, 2, size_y=4, gloss=False); glow(am, AMBER, 4); shoot("endwall_on"); save("endwall")


def seq_frame(p):
    """One frame of a sequence. Finished frames are kept, so a run can be repeated; a black frame (lost graphics device) is deleted and stops the run."""
    if p.exists() and not DRAFT: return
    bpy.context.scene.render.filepath = str(p); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(p)); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); m = float(a.reshape(-1, 4)[:, :3].mean()); bpy.data.images.remove(im)
    if m < .008: p.unlink(); print("SEQ BLACK FRAME, device lost:", p.name, flush=True); os._exit(3)


# ---------------------------------------------------------------- moving sets (Eevee sequences, played by progress, never by film time)
def trio():
    """boat on its round, pause bars, falling tower: 60 frames; the boat and the tower are separate thirds and may be played at their own speed"""
    sc = reset("BLENDER_EEVEE"); floor(); por = porcelain(); xs = (-4.1, 0, 4.1)
    for x in xs: lathe([(0, 0), (1.62, 0), (1.66, .04), (1.66, .50), (1.60, .56), (0, .56)], mat("plinth", (.030, .031, .031), .32, noise=.08, coat=.3), 96, loc=(x, 0, 0))
    lathe([(1.34, .56), (1.46, .56), (1.48, .60), (1.46, .72), (1.36, .72), (1.34, .62)], por, 96, loc=(xs[0], 0, 0)); lathe([(0, .58), (1.36, .58), (1.36, .60), (0, .60)], mat("water", (.012, .022, .024), .06, coat=1.), 96, loc=(xs[0], 0, 0))
    for a in (90, 210, 330): lathe([(0, .6), (.07, .6), (.07, .84), (.0, .90)], lamp_mat("target", AMBER), 24, loc=(xs[0] + .30 * math.cos(math.radians(a)), .30 * math.sin(math.radians(a)), 0))
    glow(bpy.data.materials["target"], AMBER, 4)
    bm = bmesh.new(); pts = [(-.36, .13), (-.36, -.13), (.05, -.15), (.24, -.09), (.40, 0), (.24, .09), (.05, .15)]; lo = [bm.verts.new((x * .86, y * .6, 0)) for x, y in pts]; hi = [bm.verts.new((x, y, .13 + .05 * max(0, x))) for x, y in pts]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(7): bm.faces.new((lo[i], lo[(i + 1) % 7], hi[(i + 1) % 7], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("boat"); bm.to_mesh(me); bm.free(); me.materials.append(por); boat = link(bpy.data.objects.new("boat", me)); boat.scale = (1.45,) * 3; cb = box(-.16, .06, -.075, .075, .12, .23, dark(), .02); cb.parent = boat; md = boat.modifiers.new("b", "BEVEL"); md.width = .018; md.segments = 3
    for x in (-.38, .38): box(x - .22, x + .22, -.2, .2, .60, 2.2, por, .05)
    piv = link(bpy.data.objects.new("piv", None)); piv.location = (xs[2] + .30 - .75, 0, .56)
    for k in range(5): o = box(-.60, -.12 - .0, -.24, .24, .30 + k * .42, .30 + k * .42 + .40, por, .04); o.parent = piv; o.location.x += .02 * (-1) ** k
    for y in (-.15, .15):
        for x in (-.52, -.20): o = box(x - .05, x + .05, y - .05, y + .05, 0, .30, por, .02); o.parent = piv
    cam((0, -13.5, 4.6), (0, 0, -.35), 36); lamp((-6, -7, 8), (0, 0, 1), 1700, 2); lamp((0, 5, 5), (0, 0, 1), 400, 10, (.78, .93, .93), size_y=1)
    n = 60; d = PUB / "trio"; d.mkdir(exist_ok=True); sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
    for i in range(0, n, 6 if DRAFT and "all" not in ARGS else 1):
        u = i / n; a = 2 * math.pi * u; boat.location = (xs[0] + .90 * math.cos(a), .90 * math.sin(a), .61); boat.rotation_euler = (math.radians(9), 0, a + math.pi / 2)
        fall = min(1., max(0., (u - .10) / .42)) ** 2.6 * (1 - (lambda q: q * q * (3 - 2 * q))(min(1., max(0., (u - .74) / .24)))); piv.rotation_euler = (0, math.radians(90 * fall), 0)
        seq_frame(d / f"{i:03d}.jpg")
    print("PLATE trio", n, flush=True)


def paths():
    """two bays with the same red button. u = 0..1: the human hand comes in. Left: a porcelain hand slides over the button. Right: the porcelain hand draws back and opens."""
    sys.path.insert(0, str(EPB)); sc = reset("BLENDER_EEVEE")
    import build_cast as C
    floor(); por = porcelain(); skin = mat("skin", (.50, .285, .19), .48, noise=.06, nscale=14, bump=.05, sss=.12); cuff = mat("cuff", (.68, .67, .64), .8)
    joint = mat("joint", (.03, .032, .034), .3, metal=.8); vis = {}; xs = {"L": -2.45, "R": 2.45}
    for k, x in xs.items():
        lathe([(0, 0), (.95, 0), (1.0, .05), (1.0, .85), (.95, .90), (0, .90)], mat("plinth", (.030, .031, .031), .32, noise=.08, coat=.3), 96, loc=(x, 0, 0)); button(x, -.05, .90, 1.25)
        vis[k] = lamp_mat("vis" + k, GOLD if k == "L" else CYAN); glow(vis[k], None, 6); head(x, 1.55, .55, 1.85, vis[k]); box(x - .8, x + .8, 1.0, 2.1, 0, .55, por, .06)
    def mk(name, D, N, y, grip, col, sc_, m, al=.60):
        F = C.HFig(1., True, 2); C.hand(F, np.zeros(3), np.array(D, float), np.array(N, float), y, C.GRIPS[grip] if isinstance(grip, str) else grip, np.array((1., 1., 1.)), sc_, 16, nails=m is skin)
        v = np.concatenate(F.v); me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], F.f); me.materials.append(m); me.polygons.foreach_set("material_index", [0] * len(me.polygons))
        for p in me.polygons: p.use_smooth = True
        o = link(bpy.data.objects.new(name, me)); D = V(D).normalized(); bm = bmesh.new(); r = .031 * sc_; capsule(bm, -D * .045 * sc_, -D * al * sc_, r, r * 1.35, 32); a = bpy.data.meshes.new("arm"); bm.to_mesh(a); bm.free(); a.materials.append(cuff if m is skin else joint)
        for p in a.polygons: p.use_smooth = True
        arm = link(bpy.data.objects.new("arm", a)); arm.parent = o; return o
    hs = 7.; DH = {"L": V((.35, .90, -.28)).normalized(), "R": V((-.35, .90, -.28)).normalized()}
    hum = {k: mk("hum" + k, DH[k], (0, -.28, -.9), -1 if k == "R" else 1, "point", None, hs, skin) for k in xs}
    rob = {"L": mk("robL", (-.35, -.93, -.06), (0, .05, -1), 1, "flat", None, hs, por, .26), "R": mk("robR", (.35, -.93, .05), (0, .1, 1), -1, "relax", None, hs, por, .26)}
    for o in (rob["R"], *rob["R"].children): o.visible_shadow = False          # its small grainy shadow on the chin looked like dirt
    cam((0, -11.4, 4.7), (0, .15, 1.78), 45); region("L", [V((-4.6, 0, 0)), V((-.1, 0, 3))]); region("R", [V((.1, 0, 0)), V((4.6, 0, 3))])
    lamp((-4, -8, 8), (0, 0, 1), 1500, 2.2); lamp((6, -9, 5), (1, 0, 1), 260, 3, (.8, .93, .93)); lamp((0, 5, 6), (0, 0, 1.5), 400, 10, (.78, .93, .93), size_y=1)
    n = 80; d = PUB / "paths"; d.mkdir(exist_ok=True); sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93; ez = lambda t: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., t)))
    for i in range(0, n, 10 if DRAFT and "all" not in ARGS else 1):
        # left (frames): the porcelain hand covers the button by 24, the finger comes later, stops short of it at 50 and draws back a little. Right: the finger reaches the button at 56 while the porcelain hand opens and draws away
        h = {"L": ez((i - 6) / 44) - .13 * ez((i - 54) / 24), "R": ez(i / 56)}
        for k, x in xs.items():
            tip = V((x - .34 if k == "L" else x, -1.42 if k == "L" else -.42, 1.62 if k == "L" else 1.42)); hum[k].location = tip - DH[k] * (1.33 + 3.2 * (1 - h[k]))
        rob["L"].location = V((xs["L"] + 1.25, 1.75, 1.62)).lerp(V((xs["L"] + .26, .62, 1.42)), ez((i + 2) / 26))
        rob["R"].location = V((xs["R"] - .62, .85, 1.55)).lerp(V((xs["R"] - 1.20, 1.25, 1.30)), ez((i - 10) / 66))
        seq_frame(d / f"{i:03d}.jpg")
    save("paths"); print("PLATE paths", n, flush=True)


SCENES = dict(choice=choice, rule=rule, heads=heads, bust=bust, doors=doors, tiles2=tiles2, climb=climb, digits=digits, blocks=blocks, well=well, screen=screen, p97=p97, dogs=dogs, dogs2=dogs2, goals=goals, timeline=timeline, endwall=endwall, trio=trio, paths=paths)
if __name__ == "__main__":
    import time
    PUB.mkdir(parents=True, exist_ok=True)
    for n in [a for a in ARGS if a in SCENES] or list(SCENES):
        t = time.time()
        try: SCENES[n](); print(f"SCENE {n} {time.time() - t:.0f}s", flush=True)
        except Exception as e:
            import traceback; traceback.print_exc(); print("SCENE FAILED", n, e, flush=True)
