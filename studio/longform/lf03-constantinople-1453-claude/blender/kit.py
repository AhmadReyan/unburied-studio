"""Shared LF03 modelling kit. 1 unit = 1 m, Z up, -Y outside the walls, +Y the city.
In a build script:  import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kit
"""
import math, os, time
import bpy
from mathutils import Vector

EP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAZE = (0.62, 0.66, 0.74)
HAZE_DIST = 1400.0      # metres to ~63 % haze


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


class Mesh:
    """Accumulates quads/ngons with UVs in METRES (u along the surface, v = height), so stone keeps its real size."""
    def __init__(self):
        self.v, self.f, self.uv, self.m = [], [], [], []

    def face(self, pts, mat=0, uv=None):
        pts = [Vector(p) for p in pts]
        if uv is None:
            n = Vector((0, 0, 0))
            for i, p in enumerate(pts):
                n += p.cross(pts[(i + 1) % len(pts)])
            if n.length and abs(n.normalized().z) < 0.7:
                t = Vector((-n.y, n.x, 0)).normalized()
                uv = [(p.dot(t), p.z) for p in pts]
            else:
                uv = [(p.x, p.y) for p in pts]
        b = len(self.v)
        self.v += pts
        self.f.append(tuple(range(b, b + len(pts))))
        self.uv += uv
        self.m.append(mat)

    def prism(self, poly, z0, z1, mat=0, top=None, bottom=False, scale_top=1.0):
        """Extrude a counter-clockwise XY polygon from z0 to z1; scale_top < 1 gives a batter or a roof."""
        cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
        up = [(cx + (x - cx) * scale_top, cy + (y - cy) * scale_top) for x, y in poly]
        n = len(poly)
        for i in range(n):
            a, b, c, d = poly[i], poly[(i + 1) % n], up[(i + 1) % n], up[i]
            self.face([(*a, z0), (*b, z0), (*c, z1), (*d, z1)], mat)
        self.face([(*p, z1) for p in up], mat if top is None else top)
        if bottom:
            self.face([(*p, z0) for p in reversed(poly)], mat)

    def box(self, x0, x1, y0, y1, z0, z1, mat=0, top=None, bottom=False):
        self.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, mat, top, bottom)

    def lathe(self, profile, segs=48, axis="Z", origin=(0, 0, 0), mat=0):
        """Revolve [(radius, distance along axis), ...]; axis 'X', 'Y' or 'Z'."""
        o = Vector(origin)
        def P(r, h, a):
            c, s = r * math.cos(a), r * math.sin(a)
            return o + Vector({"Z": (c, s, h), "X": (h, c, s), "Y": (s, h, c)}[axis])
        for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
            for i in range(segs):
                a, b = 2 * math.pi * i / segs, 2 * math.pi * (i + 1) / segs
                r = max(r0, r1)
                pts = [P(r0, h0, a), P(r0, h0, b), P(r1, h1, b), P(r1, h1, a)]
                uv = [(a * r, h0), (b * r, h0), (b * r, h1), (a * r, h1)]
                if r0 < 1e-6: pts, uv = pts[1:], uv[1:]
                elif r1 < 1e-6: pts, uv = pts[:3], uv[:3]
                self.face(pts, mat, uv)

    def obj(self, name, mats, coll, smooth_angle=None, merge=True):
        import bmesh
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for uv in self.uv for c in uv])
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.m)
        if merge:
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            bm.to_mesh(me); bm.free()
        if smooth_angle is not None:
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(smooth_angle))
        me.update()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


def instance(src, name, coll, loc, rot_z=0.0, scale=1.0):
    o = bpy.data.objects.new(name, src.data)
    o.location = loc; o.rotation_euler.z = rot_z; o.scale = (scale,) * 3
    coll.objects.link(o)
    return o


# ---------------------------------------------------------------- materials
class _N:
    """Small node helper: sockets by name, links by passing a socket as the value."""
    def __init__(self, mat):
        self.t = mat.node_tree
    def __call__(self, kind, **inputs):
        props = inputs.pop("props", {})
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in inputs.items():
            s = n.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else n.inputs[k.replace("_", " ")]
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, s)
            else: s.default_value = v
        return n
    def math(self, op, a, b=0.0, clamp=False):
        return self("ShaderNodeMath", props={"operation": op, "use_clamp": clamp}, i0=a, i1=b).outputs[0]
    def mix(self, fac, a, b, blend="MIX"):
        return self("ShaderNodeMixRGB", props={"blend_type": blend}, i0=fac, i1=a, i2=b).outputs[0]
    def ramp(self, v, lo, hi):
        return self("ShaderNodeMapRange", i0=v, i1=lo, i2=hi).outputs[0]


def _rgba(c):
    return (*c[:3], 1.0)


def _start(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, _N(m)


def _finish(m, n, color, rough=0.9, height=None, bump=0.4, dist=0.05, metallic=0.0):
    kw = {}
    if height is not None:
        kw["Normal"] = n("ShaderNodeBump", Strength=bump, Distance=dist, Height=height).outputs[0]
    b = n("ShaderNodeBsdfPrincipled", Base_Color=color, Roughness=rough, Metallic=metallic, **kw)
    # Distance haze in the shader: far cheaper than volumetrics on this GPU.
    d = n("ShaderNodeCameraData").outputs["View Distance"]
    f = n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("DIVIDE", d, -HAZE_DIST)))
    e = n("ShaderNodeEmission", Color=_rgba(HAZE), Strength=0.75)
    s = n("ShaderNodeMixShader", i0=f, i1=b.outputs[0], i2=e.outputs[0])
    n("ShaderNodeOutputMaterial", Surface=s.outputs[0])
    return m


def mat_plain(name, color, rough=0.85, vary=0.25, scale=1.5, metallic=0.0, bump=0.25):
    """Any single-substance surface: earth, plaster, cloth, bronze, iron. vary = strength of the mottling."""
    m, n = _start(name)
    pos = n("ShaderNodeNewGeometry").outputs["Position"]
    a = n("ShaderNodeTexNoise", Vector=pos, Scale=scale, Detail=5.0).outputs[0]
    dark = tuple(c * (1 - vary) for c in color); light = tuple(min(1, c * (1 + vary)) for c in color)
    return _finish(m, n, n.mix(n.ramp(a, .3, .7), _rgba(dark), _rgba(light)), rough, a, bump, 0.04, metallic)


def mat_masonry(name, stone=(0.50, 0.43, 0.33), brick=(0.36, 0.13, 0.07), course=0.32, block=0.62,
                band_every=2.6, band_h=0.45, weather=0.6):
    """Limestone blocks with the red brick bands typical of the Theodosian Walls. band_every=0 for plain stone."""
    m, n = _start(name)
    uv = n("ShaderNodeUVMap").outputs[0]
    pos = n("ShaderNodeNewGeometry").outputs["Position"]
    def bricks(w, h, c, mortar):
        return n("ShaderNodeTexBrick", Vector=uv, Color1=_rgba([x * .72 for x in c]), Color2=_rgba([min(1, x * 1.2) for x in c]),
                 Mortar=_rgba(mortar), Scale=1.0, Mortar_Size=0.018 if h > .2 else 0.014, Brick_Width=w, Row_Height=h)
    s = bricks(block, course, stone, (0.30, 0.26, 0.21))
    col, fac = s.outputs[0], s.outputs[1]
    if band_every:
        r = bricks(0.36, 0.09, brick, (0.42, 0.36, 0.29))
        v = n("ShaderNodeSeparateXYZ", Vector=uv).outputs[1]
        band = n.math("LESS_THAN", n.math("FLOORED_MODULO", v, band_every), band_h)
        col, fac = n.mix(band, col, r.outputs[0]), n.mix(band, fac, r.outputs[1])
    big = n("ShaderNodeTexNoise", Vector=pos, Scale=0.16, Detail=6.0).outputs[0]
    fine = n("ShaderNodeTexNoise", Vector=pos, Scale=2.6, Detail=5.0).outputs[0]
    col = n.mix(n.math("MULTIPLY", n.ramp(big, .42, .72), weather), col, (0.42, 0.36, 0.29, 1), "MULTIPLY")
    col = n.mix(n.math("MULTIPLY", n.ramp(fine, .35, .75), .45), col, (0.55, 0.5, 0.44, 1), "MULTIPLY")
    h = n.math("SUBTRACT", n.math("MULTIPLY", fine, 0.8), fac)
    return _finish(m, n, col, 0.92, h, 0.55, 0.05)


def mat_ground(name="ground", grass=(0.12, 0.13, 0.045), earth=(0.24, 0.17, 0.10), amount=0.5):
    m, n = _start(name)
    pos = n("ShaderNodeNewGeometry").outputs["Position"]
    a = n("ShaderNodeTexNoise", Vector=pos, Scale=0.045, Detail=8.0, Roughness=0.65).outputs[0]
    b = n("ShaderNodeTexNoise", Vector=pos, Scale=1.8, Detail=6.0).outputs[0]
    col = n.mix(n.ramp(a, amount - .08, amount + .08), _rgba(grass), _rgba(earth))
    col = n.mix(n.math("MULTIPLY", n.ramp(b, .3, .7), .6), col, (0.4, 0.4, 0.34, 1), "MULTIPLY")
    return _finish(m, n, col, 1.0, b, 0.6, 0.2)


def mat_wood(name="wood", color=(0.20, 0.115, 0.06), axis=0):
    """Grain runs along the chosen world axis (0 = X, 1 = Y, 2 = Z)."""
    m, n = _start(name)
    pos = n("ShaderNodeTexCoord").outputs["Object"]
    s = [7.0, 7.0, 7.0]; s[axis] = 0.5
    g = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=pos, Scale=s).outputs[0], Scale=1.6, Detail=6.0).outputs[0]
    return _finish(m, n, n.mix(n.ramp(g, .3, .7), _rgba([c * .5 for c in color]), _rgba([min(1, c * 1.5) for c in color])), 0.8, g, 0.4, 0.02)


# ---------------------------------------------------------------- light, camera, render
def lighting(sun_elev=16, sun_az=215, strength=4.5, sky=0.55, warm=(1.0, 0.76, 0.50)):
    """sun_az is where the sun STANDS, in degrees from +X counter-clockwise (270 = outside, 90 = over the city)."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("LF03 sky"); sc.world = w; w.use_nodes = True
    t = w.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new
    z = N("ShaderNodeSeparateXYZ"); L(N("ShaderNodeTexCoord").outputs["Generated"], z.inputs[0])
    r = N("ShaderNodeValToRGB"); L(z.outputs[2], r.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.86, 0.66, 0.46, 1)
    e[1].position, e[1].color = 0.55, (0.13, 0.24, 0.46, 1)
    k = e.new(0.12); k.color = (0.55, 0.60, 0.68, 1)
    b = N("ShaderNodeBackground"); L(r.outputs[0], b.inputs[0]); b.inputs[1].default_value = sky
    L(b.outputs[0], N("ShaderNodeOutputWorld").inputs[0])
    l = bpy.data.lights.new("sun", "SUN"); l.energy = strength; l.color = warm; l.angle = math.radians(1.2)
    o = bpy.data.objects.new("sun", l); sc.collection.objects.link(o)
    el, az = math.radians(sun_elev), math.radians(sun_az)
    toward = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    o.rotation_euler = toward.to_track_quat("Z", "Y").to_euler()
    return o


def camera(loc, target, lens=35, name="cam"):
    c = bpy.data.cameras.new(name); c.lens = lens; c.clip_end = 6000; c.clip_start = 0.1
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    return o


def render(name, w=960, h=540, samples=16, exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = samples
    sc.eevee.shadow_pool_size = "256"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = exposure
    sc.render.filepath = os.path.join(EP, "review", name + ".png")
    t = time.time(); bpy.ops.render.render(write_still=True)
    tris = sum(len(o.data.loop_triangles) if o.data.loop_triangles else sum(p.loop_total - 2 for p in o.data.polygons)
               for o in sc.objects if o.type == "MESH")
    print(f"RENDER {name} {w}x{h} {time.time()-t:.1f}s tris={tris}")


def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(EP, "models", name + ".blend"), compress=True)
