"""Version 2 polish for a few close shots of LF05 (brief: thumbnail_agy/CLAUDE_FIX_PROMPT.md). Import it INSIDE a shot function: clip_store.py then counts it only for that shot,
and the finished clips of the other shots stay valid. Nothing here changes build_vance.py, build_cast.py or build_dog.py."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector as V
import kit, fx
import build_cast as C
import build_vance as VA
import build_lab as L


def _bsdf(name): return next(n for n in bpy.data.materials[name].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def polish(v, jaw=.70, weave=.35):
    """Softer skin, woven coat, thinner seams, a mouth that opens less. One call per figure, after it is built."""
    b = _bsdf("vance_skin")
    if not b.get("v2"):
        b["v2"] = 1; b.inputs["Subsurface Weight"].default_value = .28; b.inputs["Normal"].links[0].from_node.inputs["Strength"].default_value *= .5
        m = bpy.data.materials["vance_coat"]; n = kit._N(m); b = _bsdf("vance_coat"); r = n("ShaderNodeAttribute", props=dict(attribute_name="rest")).outputs["Vector"]; im = fx._img("rough_linen", "diff")
        d = n.math("DIVIDE", n("ShaderNodeRGBToBW", i0=n("ShaderNodeTexImage", Vector=n("ShaderNodeMapping", Vector=r, Scale=(1 / .16,) * 3).outputs[0], props=dict(image=im, projection="BOX", projection_blend=.3)).outputs[0]).outputs[0], fx._mean(im)); lt = m.node_tree.links
        k = n.math("ADD", 1 - .35 * weave, n.math("MULTIPLY", d, .35 * weave)); lt.new(n.mix(1., b.inputs["Base Color"].links[0].from_socket, n("ShaderNodeCombineColor", i0=k, i1=k, i2=k).outputs[0], "MULTIPLY"), b.inputs["Base Color"])
        lt.new(n("ShaderNodeBump", Strength=weave, Distance=.0012, Height=d, Normal=b.inputs["Normal"].links[0].from_socket).outputs[0], b.inputs["Normal"])
    pose, fig, details = v.pose, v._fig, VA.details
    def pose2(f): P = pose(f); P["jaw"] *= jaw; return P
    def thin(F, *a):
        tube = F.tube; F.tube = lambda Q, r, *b_, **k: tube(Q, r * .65, *b_, **k)
        try: details(F, *a)
        finally: del F.tube
    def fig2(f, topo=False):
        VA.details = thin
        try: return fig(f, topo)
        finally: VA.details = details
    v.pose, v._fig = pose2, fig2; v.update(bpy.context.scene.frame_current); return v


def glaze(c, x0, x1, y, z0, z1, k=.012, col=(.80, .92, 1.), parent=None, at=.35, name="glaze"):
    """A pane that shows itself: two soft diagonal bands of light, almost nothing in between."""
    m, n = kit._start(name); m.surface_render_method = "BLENDED"; q = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeTexCoord").outputs["UV"]).outputs; u = n.math("ADD", q[0], n.math("MULTIPLY", q[1], -.42))
    band = lambda a, w: n("ShaderNodeMapRange", i0=n.math("ABSOLUTE", n.math("SUBTRACT", u, a)), i1=w, i2=w * .10, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]
    a = n.math("MULTIPLY", n.math("ADD", band(at, .085), n.math("MULTIPLY", band(at + .16, .026), .7)), n("ShaderNodeMapRange", i0=q[1], i1=.0, i2=.75).outputs[0])
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent").outputs[0], i1=n("ShaderNodeEmission", Color=kit._rgba(col), Strength=n.math("MULTIPLY", a, k)).outputs[0]).outputs[0])
    g = kit.Mesh(); g.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], 0, [(0, 0), (1, 0), (1, 1), (0, 1)]); o = g.obj(name, [m], c); o.visible_shadow = False
    if parent: o.parent = parent
    return o


def tester_hand(h):
    """s29a: the hidden stub of the hand ran straight back out of the bent cuff. Here it follows the forearm; the cuff is 5 mm wider, the thumb 8 degrees closer."""
    fig, hand, person = h._fig, C.hand, C.person
    def hand2(F, w, D, N, y, g, *a, **k):
        g = np.array(g, float); fd = F.hands[0 if y > 0 else 1][1]; loft = F.loft; n = [0]
        if y < 0: g[13] -= 8
        def first(P, *b, **q):
            n[0] += 1
            if n[0] == 1: P = [w - fd * .045, w - fd * .008, *P[2:]]
            return loft(P, *b, **q)
        F.loft = first
        try: hand(F, w, D, N, y, g, *a, **k)
        finally: del F.loft
    def person2(F, *a, **k):
        loft = F.loft
        def wide(P, X, Y, rx, ry, m, *b, **q):
            if F.fig and m == 11 and len(P) != 12 and (q.get("slot") or (len(b) > 1 and b[1])): e = np.linspace(0, 1, len(P)) ** 2 * .005 / .74; rx, ry = np.asarray(rx) + e, np.asarray(ry) + e
            return loft(P, X, Y, rx, ry, m, *b, **q)
        F.loft = wide
        def hand3(*b, **q): del F.loft; F_ = hand2(*b, **q); F.loft = wide; return F_
        C.hand = hand3
        try: return person(F, *a, **k)
        finally: C.hand = hand; F.__dict__.pop("loft", None)
    def fig2(f, topo=False):
        C.person = person2
        try: return fig(f, topo)
        finally: C.person = person
    h._fig = fig2; h.update(bpy.context.scene.frame_current); return h


def tablets(r, c, k=.35, w=.22):
    """The clipboards of the two observers become dim screens that light their faces from below."""
    for o in [o for o in bpy.data.objects if o.name.startswith("clipboard") and not o.name.endswith("_mirror")]:
        q = [o.matrix_world @ o.data.vertices[i].co for i in o.data.polygons[0].vertices]; m = sum(q, V()) / 4; n_ = o.data.polygons[0].normal.copy(); n_ = n_ if n_.z > 0 else -n_; g = kit.Mesh(); p = [m + (a - m) * .90 + n_ * .002 for a in q]
        g.face(p if (p[1] - p[0]).cross(p[2] - p[0]).dot(n_) > 0 else p[::-1]); s = g.obj("tablet", [fx.glow("tablet", (.55, .78, .95), k)], c); s.visible_shadow = False
        l = L._area(c, "tablet", m + n_ * .02, V((m.x, m.y, 1.62)) + n_ * .10, .20, False); l.data.energy = w; l.data.color = (.66, .86, 1.); l.data.specular_factor = .3
        z = bpy.data.collections.new("tablet_lit"); [z.objects.link(d) for d in r.dim]; l.light_linking.receiver_collection = z
def rail(c, y, x=1.75, z=.955):
    """Brushed steel rail along the sill of the one-way mirror."""
    o = L.boxes("rail", [(-x, x, y - .014, y + .014, z - .014, z + .014)] + [(a - .008, a + .008, min(y, .0), max(y, .10), z - .008, z + .008) for a in (-1.4, -.47, .47, 1.4)], [kit.mat_plain("rail", (.50, .50, .49), .28, .08, 60., .9, .02)], c, .004, 3); l = L._area(c, "rail_light", (.3, y + math.copysign(.55, y), 2.3), (0, y, z), 1.6, False, .1); l.data.energy = 5.; l.data.color = (.86, .95, 1.); l.data.specular_factor = 1.; k = bpy.data.collections.new("rail_only"); k.objects.link(o); l.light_linking.receiver_collection = k; return o


def plates():
    """Two new pictures for reflections: the man with a smaller cry and red light on his edge (s02b); AETHER with neck and shoulders (s47). Run: run_blender.py blender/vance_polish.py"""
    import shots_lab as S, build_aether as A
    def setup():
        kit.reset(); c = kit.collection("p"); w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1); return c
    c = setup(); v = VA.vance(c, S.MAN, 270, acts=[(1, "portrait")], glass=S.GLASS, look=[(1, (.35, -3.6, 1.62))]); polish(v, .42)
    S.lamp(c, "k", (-.9, -3.3, 2.3), (.40, -1.7, 1.45), 15, (1., .84, .66), .4); S.lamp(c, "f", (1.5, -3.3, 1.7), (.40, -1.7, 1.4), 1.6, (1., .80, .62), .6); S.lamp(c, "r", (1.55, -.95, 1.9), (.40, -1.5, 1.45), 60, (1., .07, .035), .35); S.lamp(c, "r2", (-.75, -.80, 2.1), (.40, -1.5, 1.5), 26, (1., .12, .05), .35)
    bpy.context.scene.frame_set(20); kit.camera((.265, -4.1, 1.52), (.265, -1.7, 1.475), 133); kit.render("../blender/lab_tex/plate_portrait2", 1024, 1024, 16, .3)
    c = setup(); a = A.AETHER(c, (0, 0, 0), 270, visor="red"); a.look(-20, (.2, -2, 1.75), 5); bpy.context.scene.frame_set(20); e = V(a.eye_at(20)); S.lamp(c, "a", (-1.3, -1.6, 2.5), tuple(e), 13, (1., .80, .56), .3); S.lamp(c, "n", (1.0, -1.5, 1.5), tuple(e + V((0, 0, -.22))), 9, (1., .70, .42), .4); S.lamp(c, "rim", (.9, .9, 2.0), tuple(e + V((0, 0, -.2))), 22, (1., .62, .32), .4); S.lamp(c, "neck", (.62, -1.1, 1.75), tuple(e + V((0, 0, -.24))), 20, (1., .74, .46), .5); S.lamp(c, "neck2", (-.62, -.9, 1.6), tuple(e + V((0, 0, -.24))), 16, (1., .74, .46), .5)
    for o in bpy.data.objects:
        if o.name in ("neck", "neck2", "rim"): o.data.specular_factor = 1.; o.data.diffuse_factor = .15 if o.name != "rim" else 1.
    kit.camera(tuple(e + V((-.25, -1.7, -.14))), tuple(e + V((0, 0, -.16))), 85); kit.render("../blender/lab_tex/plate_aether2", 1024, 1024, 16, .4)
if __name__ == "__main__": plates()
