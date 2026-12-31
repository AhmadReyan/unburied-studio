"""Cinematic look toolkit (Reyan, 2026-12-27): procedural instancing, PBR textures, planar reflections, emissive bloom, volumetric light, colour grading.
Made for Eevee in Blender 5.3 on the MX250 (2 GB). Import it in a shot file next to shotlib. Needs no change in kit.py or shotlib.py.
    pbr("tent", "velour_velvet", (.2, .01, .01), size=.5)     material from studio/assets/textures (Poly Haven, CC0), needs UVs in metres, or box=True
    dress(hero, "quatrefoil_jacquard_fabric", head="rough_linen", split=1.5)     texture that sticks to a moving hero
    instances(c, "lamps", source, points)  /  embers(c, lo, hi, n)               geometry nodes: one mesh, many copies
    water(name) + reflections()                                                  planar reflection on a flat, smooth surface. Traced on the screen: keep what is mirrored inside the frame.
                                                                                 (Tested 2026-12-27: a light probe PLANE gives black in background renders of Blender 5.3 and blocks the traced mirror. Do not add one.)
    glow(name, colour, strength)                                                 emissive material, the bloom comes from finish()
    air(c, lo, hi, density)  beam(c, loc, target, power, deg, colour)             volumetric light: smoky box + narrow spot lamps
    finish(bloom=.35, lift=..., gain=..., saturation=..., vignette=...)           compositor: bloom, grade, vignette. Call once per shot, last."""
import math, os
import bpy, numpy as np
from mathutils import Vector as V
import kit
TEX = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "textures"))


def _img(name, kind):
    p = os.path.join(TEX, f"{name}_{kind}_1k.jpg"); im = bpy.data.images.load(p, check_existing=True)
    if kind != "diff": im.colorspace_settings.name = "Non-Color"
    return im
def _mean(im):
    if "mean" not in im: px = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(px); im["mean"] = float((px.reshape(-1, 4)[::7, :3] ** (2.2 if im.colorspace_settings.name != "Non-Color" else 1)).mean())
    return im["mean"]


def pbr(name, tex, color=None, size=.5, normal=1., rough=1., metallic=0., sheen=0., box=False):
    """color tints the cloth: the texture gives only light and dark. None keeps its own colours. size = metres per repeat."""
    m, n = kit._start(name); v = n("ShaderNodeTexCoord").outputs["Object" if box else "UV"]; v = n("ShaderNodeMapping", Vector=v, Scale=(1 / size,) * 3).outputs[0]
    pr = dict(projection="BOX", projection_blend=.3) if box else {}; t = lambda k: n("ShaderNodeTexImage", Vector=v, props=dict(image=_img(tex, k), **pr)).outputs[0]
    d = t("diff")
    if color: k = n.math("DIVIDE", n("ShaderNodeRGBToBW", i0=d).outputs[0], _mean(_img(tex, "diff"))); d = n.mix(1., kit._rgba(color), n("ShaderNodeCombineColor", i0=k, i1=k, i2=k).outputs[0], "MULTIPLY")
    r = n.math("MULTIPLY", n("ShaderNodeRGBToBW", i0=t("rough")).outputs[0], rough, True); kw = {}
    if box: kw["Normal"] = n("ShaderNodeBump", Strength=.5 * normal, Distance=.004, Height=n("ShaderNodeRGBToBW", i0=d).outputs[0]).outputs[0]
    else: kw["Normal"] = n("ShaderNodeNormalMap", Strength=normal, Color=t("nor")).outputs[0]
    b = n("ShaderNodeBsdfPrincipled", Base_Color=d, Roughness=r, Metallic=metallic, Sheen_Weight=sheen, Sheen_Roughness=.4, **kw); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m


def dress(h, body, head=None, split=1.5, size=.28, depth=.6):
    """PBR cloth on a hero from build_cast. The texture follows a copy of the frame 1 shape, so it never swims when he moves."""
    h.update(1); me = h.ob.data; p = np.empty(len(me.vertices) * 3, np.float32); me.attributes["position"].data.foreach_get("vector", p)
    (me.attributes.get("rest") or me.attributes.new("rest", "FLOAT_VECTOR", "POINT")).data.foreach_set("vector", p); i = next(i for i, m in enumerate(me.materials) if m.name.startswith("soldier_paint"))
    m = me.materials[i].copy(); m.name = "dress"; n = kit._N(m); at = n("ShaderNodeAttribute", props=dict(attribute_name="rest")).outputs["Vector"]; v = n("ShaderNodeMapping", Vector=at, Scale=(1 / size,) * 3).outputs[0]
    def tex(name, k): im = _img(name, k); return n.math("DIVIDE", n("ShaderNodeRGBToBW", i0=n("ShaderNodeTexImage", Vector=v, props=dict(image=im, projection="BOX", projection_blend=.3)).outputs[0]).outputs[0], _mean(im))
    def both(k):
        a = tex(body, k)
        if not head: return a
        up = n.ramp(n("ShaderNodeSeparateXYZ", i0=at).outputs[2], split - .01, split + .01); return n.math("ADD", n.math("MULTIPLY", tex(head, k), up), n.math("MULTIPLY", a, n.math("SUBTRACT", 1., up)))
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); d = n.ramp(both("diff"), .0, 1.); d.node.inputs[2].default_value = 2.; d.node.inputs[4].default_value = 2.; c = b.inputs["Base Color"].links[0].from_socket
    m.node_tree.links.new(n.mix(1., c, n("ShaderNodeCombineColor", i0=d, i1=d, i2=d).outputs[0], "MULTIPLY"), b.inputs["Base Color"])
    m.node_tree.links.new(n.math("MULTIPLY", both("rough"), .72, True), b.inputs["Roughness"]); o = b.inputs["Normal"].links[0].from_socket
    m.node_tree.links.new(n("ShaderNodeBump", Strength=depth, Distance=.003, Height=d, Normal=o).outputs[0], b.inputs["Normal"]); me.materials[i] = m; return m


def glow(name, color, strength):
    m, n = kit._start(name); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=kit._rgba(color), Strength=strength).outputs[0]); return m


def _points(c, name, pts):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], []); o = bpy.data.objects.new(name, me); c.objects.link(o); g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); o.modifiers.new("fx", "NODES").node_group = g
    class T: node_tree = g
    n = kit._N(T); return o, n, n("NodeGroupInput").outputs[0]
def _rand(n, kind, lo, hi):
    r = n("FunctionNodeRandomValue", props=dict(data_type="FLOAT" if kind == "VALUE" else "FLOAT_VECTOR"))
    for name, v in (("Min", lo), ("Max", hi)): next(q for q in r.inputs if q.name == name and q.type == kind).default_value = v
    return next(q for q in r.outputs if q.type == kind)
def _copies(n, geo, src, lo, hi, spin):
    ob = n("GeometryNodeObjectInfo", Object=src); a = _rand(n, "VECTOR", (0, 0, 0), spin); i = n("GeometryNodeInstanceOnPoints", Points=geo, Instance=ob.outputs["Geometry"], Scale=_rand(n, "VALUE", lo, hi))
    e = n("FunctionNodeEulerToRotation", i0=a); n.t.links.new(e.outputs[0], i.inputs["Rotation"]); n("NodeGroupOutput", i0=i.outputs[0])
def instances(c, name, src, pts, lo=1., hi=1., spin=(0, 0, 6.28)):
    """Hundreds of copies of one object for the memory of one. src is hidden; every point gets a random size and turn."""
    o, n, geo = _points(c, name, pts); _copies(n, geo, src, lo, hi, spin); src.hide_render = True; return o
def embers(c, lo, hi, count=140, size=.004, rise=.35, seed=1, color=(1., .36, .07), strength=30.):
    """Glowing sparks that climb and drift for ever inside a box."""
    rng = np.random.default_rng(seed); lo, hi = np.array(lo, float), np.array(hi, float); o, n, geo = _points(c, "embers", rng.uniform(lo, hi, (count, 3))); s = kit.Mesh(); [s.face([(0, 0, a), *((q if a > 0 else (q[1], q[0])))]) for a in (1, -1) for q in (((math.cos(i * 1.0472), math.sin(i * 1.0472), 0), (math.cos((i + 1) * 1.0472), math.sin((i + 1) * 1.0472), 0)) for i in range(6))]; s = s.obj("ember", [glow("ember", color, strength)], c)
    t = n("GeometryNodeInputSceneTime").outputs["Seconds"]; p = n("GeometryNodeInputPosition").outputs[0]; x = n("ShaderNodeSeparateXYZ", i0=p); r = _rand(n, "VALUE", .5, 1.5)
    z = n.math("ADD", n.math("MODULO", n.math("ADD", n.math("SUBTRACT", x.outputs[2], float(lo[2])), n.math("MULTIPLY", n.math("MULTIPLY", t, rise), r)), float(hi[2] - lo[2])), float(lo[2]))
    w = lambda k, q: n.math("MULTIPLY", n.math("SINE", n.math("ADD", n.math("MULTIPLY", t, k), n.math("MULTIPLY", r, q))), .05)
    q = n("ShaderNodeCombineXYZ", i0=n.math("ADD", x.outputs[0], w(1.7, 40.)), i1=n.math("ADD", x.outputs[1], w(1.3, 71.)), i2=z).outputs[0]; _copies(n, n("GeometryNodeSetPosition", Geometry=geo, Position=q).outputs[0], s, size * .4, size, (6, 6, 6)); s.hide_render = True; return o


def water(name="water", color=(.004, .006, .008), ripple=.05, scale=5.):
    m, n = kit._start(name); t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30*.5"; h = n("ShaderNodeTexNoise", props=dict(noise_dimensions="4D"), Vector=n("ShaderNodeNewGeometry").outputs["Position"], W=t.outputs[0], Scale=scale, Detail=1.).outputs[0]
    b = n("ShaderNodeBsdfPrincipled", Base_Color=kit._rgba(color), Roughness=0., Specular_IOR_Level=1., Coat_Weight=1., Coat_Roughness=0., Normal=n("ShaderNodeBump", Strength=ripple, Distance=.02, Height=h).outputs[0]); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m


def air(c, lo, hi, density=.06, color=(1., .9, .8), forward=.35, patchy=.6):
    """Smoky air. Only lamps that reach this box draw beams in it; link other lamps to their own objects."""
    k = kit.Mesh(); k.box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], bottom=True); m, n = kit._start("air"); z = n("ShaderNodeTexNoise", Vector=n("ShaderNodeNewGeometry").outputs["Position"], Scale=1.1, Detail=2.).outputs[0]
    n("ShaderNodeOutputMaterial", Volume=n("ShaderNodeVolumeScatter", Color=kit._rgba(color), Density=n.math("MULTIPLY", n("ShaderNodeMapRange", i0=z, i1=.3, i2=.7, i3=1 - patchy, i4=1 + patchy).outputs[0], density), Anisotropy=forward).outputs[0]); o = k.obj("air", [m], c); o.visible_shadow = False
    for l in bpy.data.lights: l.volume_factor = l.volume_factor if l.name.startswith(("beam", "lampglow")) else 0.      # face lamps must not light the air (light linking does not cover volumes)
    e = bpy.context.scene.eevee; e.volumetric_tile_size = "4"; e.volumetric_samples = 64; e.use_volumetric_shadows = True; e.volumetric_shadow_samples = 8; e.use_volume_custom_range = True; e.volumetric_start = .1; e.volumetric_end = 14.; return o
def beam(c, loc, target, power, deg=10., color=(.6, .76, 1.), soft=.03, fog=6., blend=.35, shadow=False):      # shadow costs a lot of the shadow buffer: read the log for "Shadow buffer full", it makes shadows change from render to render
    l = bpy.data.lights.new("beam", "SPOT"); l.energy = power; l.color = color; l.spot_size = math.radians(deg); l.spot_blend = blend; l.shadow_soft_size = soft; l.volume_factor = fog; l.use_shadow = shadow; o = bpy.data.objects.new("beam", l); c.objects.link(o); o.location = loc
    o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return o


def reflections(max_roughness=.3):
    """Screen traces and planar probes for smooth surfaces. shotlib sets its own ray options after the shot is built, so this replaces that step."""
    import shotlib; old = shotlib._eevee
    def new(): old(); bpy.context.scene.eevee.ray_tracing_options.trace_max_roughness = max_roughness
    shotlib._eevee = new


def finish(bloom=.35, threshold=1.6, size=.55, lift=(.985, .995, 1.02), gamma=(1., 1., 1.), gain=(1.04, 1., .95), saturation=1.06, vignette=.45):
    """Bloom -> lift / gamma / gain -> saturation -> vignette, in scene-linear light, before AgX."""
    sc = bpy.context.scene; g = bpy.data.node_groups.new("finish", "CompositorNodeTree"); sc.compositing_node_group = g; g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); sc.render.use_compositing = True
    N = g.nodes.new; L = g.links.new; a = N("CompositorNodeRLayers"); a.scene = sc; b = N("CompositorNodeGlare"); b.inputs["Type"].default_value = "Bloom"; b.inputs["Quality"].default_value = "High"; b.inputs["Threshold"].default_value = threshold; b.inputs["Strength"].default_value = bloom; b.inputs["Size"].default_value = size
    L(a.outputs["Image"], b.inputs["Image"]); k = N("CompositorNodeColorBalance"); L(b.outputs["Image"], k.inputs["Image"])
    for name, v in (("Lift", lift), ("Gamma", gamma), ("Gain", gain)): next(s for s in k.inputs if s.name == name and s.type == "RGBA").default_value = (*v, 1)
    h = N("CompositorNodeHueSat"); h.inputs["Saturation"].default_value = saturation; L(k.outputs[0], h.inputs["Image"]); e = N("CompositorNodeEllipseMask"); e.inputs["Size"].default_value = (.95, .80); s = N("CompositorNodeBlur"); s.inputs["Size"].default_value = (420, 420); s.inputs["Type"].default_value = "Fast Gaussian"
    L(e.outputs[0], s.inputs["Image"]); x = N("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = vignette; q = [i for i in x.inputs if i.type == "RGBA"]; L(h.outputs[0], q[0]); L(s.outputs[0], q[1]); L(next(i for i in x.outputs if i.type == "RGBA"), N("NodeGroupOutput").inputs[0])
