"""LF05 coffee table: black table, one white porcelain cup with steam in a warm beam, a small brass toggle switch marked OFF. Owner: dog.

    import build_table as T                                      # after shotlib
    exp = T.table(c)                                             # black lacquer top 1.40 x .80 m, surface at z = 0 (T.TOP), near-black neutral world, warm beam from the back left. Returns the exposure.
    cup = T.Cup(c, (0, 0), turn=35)                              # 80 mm wide, 66 mm high, handle towards `turn` (degrees from +X); cup.root is an empty: key it to move the cup
    T.steam(c, cup, cam_loc, F)                                  # wisps that rise from the coffee and face cam_loc; parented to the cup
    sw  = T.Switch(c, (.15, -.03), turn=8, slide=[(1, 0, 0), (60, .10, .02)])     # plate 72 x 44 mm, lettering faces -Y. slide = (frame, dx, dy), eased. sw.grip(f) = world point of the lever
    h   = T.hand(c, "R", point, palm_normal, fingers, grip="cup")                # AETHER's hand; h.key(frame, point, palm, fingers, grip, ease)

SIZES  metres. Cup rim radius .040, rim height .066, coffee at .054. Previews: run_blender.py blender/build_table.py cup|switch|both|qa
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector as V
import kit
import build_dog as D
from build_dog import Part, paint, PI
TOP = 0.


def porcelain(name="porcelain", color=(.84, .82, .775)):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, n = kit._start(name); p = n("ShaderNodeTexCoord").outputs["Object"]; a = n("ShaderNodeTexNoise", Vector=p, Scale=22., Detail=3.).outputs[0]
    b = n("ShaderNodeBsdfPrincipled", Base_Color=kit._rgba(color), Roughness=n.math("ADD", .13, n.math("MULTIPLY", a, .08)), Coat_Weight=.6, Coat_Roughness=.04,
          Normal=n("ShaderNodeBump", Strength=.10, Distance=.0008, Height=a).outputs[0]); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m


def _lacquer():
    """Polished obsidian: nearly no colour of its own, so all you see is what it mirrors, a little soft."""
    m, n = kit._start("table_black"); p = n("ShaderNodeNewGeometry").outputs["Position"]; N = lambda sc, d, v=p: n("ShaderNodeTexNoise", Vector=v, Scale=sc, Detail=d).outputs[0]
    a = N(5., 5.); sc = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", N(1., 2., n("ShaderNodeMapping", Vector=p, Scale=(3., 26., 1.), Rotation=(0, 0, .5)).outputs[0]), .5)), .0014, .0), n.ramp(a, .50, .64))
    r = n.math("ADD", n.math("ADD", .055, n.math("MULTIPLY", a, .055)), n.math("MULTIPLY", sc, .14)); b = n("ShaderNodeBsdfPrincipled", Base_Color=(.0011, .0012, .0013, 1), Roughness=r, Specular_IOR_Level=.42); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m


def table(c, beam=True, warm=(1., .70, .40)):
    p = Part(); p.box(-.70, .70, -.40, .40, -.034, TOP, 0, .005, 60); p.obj("table_top", [_lacquer()], c)
    W = bpy.data.worlds.new("table_world"); bpy.context.scene.world = W; W.use_nodes = True; t = W.node_tree; t.nodes.clear(); n = kit._N(W); g = n("ShaderNodeTexCoord").outputs["Generated"]; col = None      # black, with three soft panels high up that only polished things show
    for d, lo, hi, k in (((-.62, .55, .56), .93, .97, (.20, .145, .095)), ((-.55, -.60, .58), .90, .97, (1.5, 1.2, .90)), ((.70, .30, .65), .90, .98, (.55, .72, .75))):
        v = V(d).normalized(); w = n("ShaderNodeMapRange", i0=n("ShaderNodeVectorMath", props={"operation": "DOT_PRODUCT"}, i0=g, i1=tuple(v)).outputs["Value"], i1=lo, i2=hi, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]; q = n.mix(w, (.005, .0054, .0053, 1), (*k, 1)); col = q if col is None else n.mix(1., col, q, "LIGHTEN")
    n("ShaderNodeOutputWorld", Surface=n("ShaderNodeBackground", Color=col, Strength=1.).outputs[0])
    l = bpy.data.lights.new("beam_key", "SPOT"); l.energy = 260; l.color = warm; l.spot_size = math.radians(17); l.spot_blend = .55; l.shadow_soft_size = .022; o = bpy.data.objects.new("beam_key", l); c.objects.link(o); o.location = (-1.15, .95, 1.05); o.rotation_euler = (V((.02, 0, .03)) - V(o.location)).to_track_quat("-Z", "Y").to_euler()
    D.area(c, (.75, .55, .42), (0, 0, .03), 1.6, .28, (.80, .95, 1.)); D.area(c, (-.55, -.62, .42), (.02, 0, .03), 3.6, .30, (1., .84, .64))
    if beam: _shaft(c, V(o.location), V((.02, 0, .03)), warm)
    import fx; fx.reflections(.30); return .55


def _shaft(c, a, b, color):
    """The beam itself: one soft card behind the cup, brighter near the lamp, with slow dust in it. Costs almost nothing."""
    m, n = kit._start("shaft"); m.surface_render_method = "BLENDED"; s = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeTexCoord").outputs["UV"]); t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30*.05"
    x = n.math("ABSOLUTE", n.math("SUBTRACT", s.outputs[0], .5)); hw = n.math("ADD", .16, n.math("MULTIPLY", n.math("SUBTRACT", 1., s.outputs[1]), .22)); e = n("ShaderNodeMapRange", i0=n.math("DIVIDE", x, hw), i1=1., i2=.15, props=dict(interpolation_type="SMOOTHERSTEP")).outputs[0]
    z = n("ShaderNodeTexNoise", props=dict(noise_dimensions="4D"), Vector=n("ShaderNodeTexCoord").outputs["Object"], W=t.outputs[0], Scale=5., Detail=3.).outputs[0]; k = n.math("MULTIPLY", n.math("MULTIPLY", e, n.math("ADD", .5, n.math("MULTIPLY", z, .9))), n("ShaderNodeMapRange", i0=s.outputs[1], i1=.02, i2=.45, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0])
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent").outputs[0], i1=n("ShaderNodeEmission", Color=kit._rgba(color), Strength=n.math("MULTIPLY", k, .07)).outputs[0]).outputs[0])
    a, b = a + V((0, .16, 0)), b + V((0, .16, -.02)); d = (b - a).normalized(); u = d.cross(V((0, -1, .35))).normalized(); w = .30; g = kit.Mesh(); g.face([b - u * w, b + u * w, a + u * w, a - u * w], uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); o = g.obj("shaft", [m], c); o.visible_shadow = False


class Cup:
    R, H, FILL = .040, .066, .054
    def __init__(s, c, loc=(0, 0), turn=35, k=1.22):                                 # k: size. At 1.22 the cup is 98 mm wide and 80 mm high, so four fingers find room on it
        s.k = k; s.root = bpy.data.objects.new("cup", None); c.objects.link(s.root); s.root.location = (*loc, TOP); s.root.scale = (k, k, k); s.root.rotation_euler.z = math.radians(turn); R, H = s.R, s.H; p = Part()
        out = [(.0195, .0009), (.0215, .0002), (.0228, .0004), (.0236, .0016), (.0236, .0040), (.0246, .0056), (.0282, .0095), (.0322, .0165), (.0352, .0260), (.0374, .0380), (.0388, .0500), (.0396, .0600), (.0400, .0648), (.03995, .0655), (.0392, .0660), (.0384, .0657), (.0380, .0650)]
        inn = [(.0374, .0600), (.0365, .0500), (.0351, .0380), (.0329, .0265), (.0296, .0180), (.0250, .0115), (.0180, .0080), (.0100, .0068), (.0040, .0067)]; Q = np.array([(.0040, .0022), (.0170, .0022), (.0188, .0018)] + out + inn)
        import build_cast as C_; p.lathe(C_._cr(len(Q), 3) @ Q, 0, "z", m=112)
        t = np.linspace(0, 1, 34)[:, None]; P = [np.array(q) for q in ((.0378, 0, .0525), (.0640, 0, .0600), (.0690, 0, .0250), (.0318, 0, .0175))]; C = (1 - t) ** 3 * P[0] + 3 * t * (1 - t) ** 2 * P[1] + 3 * t * t * (1 - t) * P[2] + t ** 3 * P[3]
        T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; Y = np.array((0, 1., 0)); X = np.cross(Y, T_); a = np.arange(24) * 2 * PI / 24; fl = 1 + .55 * np.exp(-((np.minimum(t, 1 - t)) / .07) ** 2)                      # thicker where it joins the cup
        p.grid([q + np.outer(np.cos(a) * .0027 * f, x) + np.outer(np.sin(a) * .0047 * f, Y) for q, x, f in zip(C, X, fl[:, 0])], 0); s.ob = p.obj("cup_body", [porcelain()], c, 60); s.ob.parent = s.root
        q = Part(); r = float(np.interp(s.FILL, [.0500, .0600], [.0365, .0374])) + .0003; q.lathe([(r - .002, s.FILL - .010), (r, s.FILL + .0012), (r - .0006, s.FILL + .0005), (r - .0018, s.FILL), (r * .6, s.FILL - .0001), (r * .3, s.FILL - .0001), (.0040, s.FILL - .0001)], 0, "z", m=96); o = q.obj("coffee", [_coffee(r, s.FILL)], c, 60); o.parent = s.root; s.coffee = o
    def top(s): return s.root.matrix_world @ V((0, 0, s.FILL))


def _coffee(r, h):
    m, n = kit._start("coffee"); p = n("ShaderNodeTexCoord").outputs["Object"]; d = n("ShaderNodeVectorMath", props={"operation": "LENGTH"}, i0=n("ShaderNodeVectorMath", props={"operation": "MULTIPLY"}, i0=p, i1=(1, 1, 0)).outputs[0]).outputs["Value"]
    wob = n("ShaderNodeTexNoise", Vector=p, Scale=90., Detail=4.).outputs[0]; e = n.math("ADD", n.math("DIVIDE", d, r), n.math("MULTIPLY", n.math("SUBTRACT", wob, .5), .34)); cr = n.ramp(e, .74, .98)
    b_ = n("ShaderNodeTexVoronoi", Vector=p, Scale=950.).outputs["Distance"]; bub = n.math("MULTIPLY", n.ramp(b_, .42, .20), n.ramp(e, .84, .97)); col = n.mix(cr, (.012, .0050, .0022, 1), (.215, .098, .036, 1)); col = n.mix(n.math("MULTIPLY", bub, .5), col, (.40, .22, .10, 1))
    b = n("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=n.math("ADD", .05, n.math("MULTIPLY", cr, .28)), IOR=1.34, Normal=n("ShaderNodeBump", Strength=.25, Distance=.0004, Height=n.math("ADD", bub, n.math("MULTIPLY", wob, .3))).outputs[0]); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m


def steam(c, cup, cam, F=60, height=.20, strength=.26, color=(1., .80, .58)):
    """Three crossed-in-depth cards with curling wisps that climb about 7 cm a second. Seen best against the dark with the light behind."""
    m, n = kit._start("steam"); m.surface_render_method = "BLENDED"; s = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeTexCoord").outputs["UV"]); u, v = s.outputs[0], s.outputs[1]; rnd = n.math("MULTIPLY", n("ShaderNodeObjectInfo").outputs["Random"], 37.); t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = "frame/30"; T = t.outputs[0]
    rise = n.math("SUBTRACT", v, n.math("MULTIPLY", T, .34)); W = n.math("ADD", rnd, n.math("MULTIPLY", T, .16)); P = lambda sx, sy: n("ShaderNodeCombineXYZ", i0=n.math("MULTIPLY", u, sx), i1=n.math("MULTIPLY", rise, sy), i2=rnd).outputs[0]
    cu = n("ShaderNodeTexNoise", props=dict(noise_dimensions="4D"), Vector=P(1.5, 3.0), W=W, Scale=1., Detail=1.5).outputs[0]; bend = n.math("MULTIPLY", n.math("SUBTRACT", cu, .5), n.math("ADD", .10, n.math("MULTIPLY", v, 1.25)))        # the higher, the more it curls
    x = n.math("SUBTRACT", n.math("ADD", u, bend), .5); q = n("ShaderNodeCombineXYZ", i0=n.math("MULTIPLY", x, 15.), i1=n.math("MULTIPLY", rise, 2.6), i2=rnd).outputs[0]; f = n("ShaderNodeTexNoise", props=dict(noise_dimensions="4D"), Vector=q, W=W, Scale=1., Detail=2., Roughness=.40).outputs[0]
    ridge = n.math("POWER", n.math("SUBTRACT", 1., n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SUBTRACT", f, .5)), 7.5), True), 4.2); wd = n.math("ADD", .11, n.math("MULTIPLY", v, .24)); side = n("ShaderNodeMapRange", i0=n.math("DIVIDE", n.math("ABSOLUTE", x), wd), i1=1., i2=.1, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]
    ends = n.math("MULTIPLY", n("ShaderNodeMapRange", i0=v, i1=.0, i2=.16, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0], n("ShaderNodeMapRange", i0=v, i1=1., i2=.30, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]); edge = n("ShaderNodeMapRange", i0=n.math("ABSOLUTE", n.math("SUBTRACT", u, .5)), i1=.5, i2=.36).outputs[0]
    k = n.math("MULTIPLY", n.math("MULTIPLY", n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", ridge, 1.7), .025), side), ends), n.math("MULTIPLY", edge, strength))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent", Color=n("ShaderNodeCombineColor", i0=n.math("SUBTRACT", 1., n.math("MULTIPLY", k, .4)), i1=n.math("SUBTRACT", 1., n.math("MULTIPLY", k, .4)), i2=n.math("SUBTRACT", 1., n.math("MULTIPLY", k, .4))).outputs[0]).outputs[0], i1=n("ShaderNodeEmission", Color=kit._rgba(color), Strength=k).outputs[0]).outputs[0])
    bpy.context.view_layer.update(); base = cup.top(); d = V(cam) - base; a = math.atan2(d.y, d.x) + PI / 2; out = []
    for i, (dx, dep, w) in enumerate(((-.008, .012, .13), (.007, -.002, .12), (.001, -.016, .10))):
        g = kit.Mesh(); g.face([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, height), (-w / 2, 0, height)], uv=[(0, 0), (1, 0), (1, 1), (0, 1)]); o = g.obj(f"steam{i}", [m], c); o.visible_shadow = False; p = base + V((math.cos(a) * dx - math.sin(a) * dep, math.sin(a) * dx + math.cos(a) * dep, .002)); o.rotation_euler.z = a; o.location = p; o.parent = cup.root; o.matrix_parent_inverse = cup.root.matrix_world.inverted(); out.append(o)
    return out


class Switch:
    def __init__(s, c, loc=(.15, -.03), turn=8, slide=((1, 0, 0),)):
        s.root = bpy.data.objects.new("switch", None); c.objects.link(s.root); s.loc = V((*loc, TOP)); s.root.rotation_euler.z = math.radians(turn); s.slide = list(slide)
        br = paint("brass", (.70, .52, .26), .22, 1., vary=.16, scale=60., bump=.10, fine=900.); bk = paint("bakelite", (.013, .012, .011), .30, vary=.2, scale=40., bump=.05, coat=.35, fine=900.); p = Part()
        p.loft([(0., 0, 0, .0350, .0212, 7), (.0030, 0, 0, .0360, .0220, 7), (.0110, 0, 0, .0355, .0215, 7), (.0150, 0, 0, .0325, .0185, 7)], 0, "z", .0022, 72, 3); p.loft([(.0146, 0, 0, .0285, .0150, 8), (.0162, 0, 0, .0285, .0150, 8)], 1, "z", .0005, 72, 1)      # black base, brass plate
        p.loft([(.0158, -.0125, 0, .0117, .0072, 7), (.0166, -.0125, 0, .0117, .0072, 7)], 0, "z", .0003, 56, 1)                          # black field for the word
        o_ = (.0140, 0, 0); a = np.arange(6) * PI / 3; hexr = .0072
        def nut(z0, z1, r): th = (np.arange(48) + .5) * 2 * PI / 48; rr = r * math.cos(PI / 6) / np.cos((th % (PI / 3)) - PI / 6); G = [np.stack([o_[0] + np.cos(th) * np.minimum(rr, r * k), np.sin(th) * np.minimum(rr, r * k), np.full(48, z)], 1) for z, k in ((z0, .95), (z0 + .0004, 1.), (z1 - .0005, 1.), (z1, .93))]; p.grid(G, 1)
        nut(.0162, .0192, hexr); p.lathe([(.0045, .0185)] + [(.0045 + (.00035 if i % 2 else 0), .0192 + i * .00035) for i in range(12)] + [(.0042, .0238), (.0030, .0240), (.0026, .0225)], 1, "z", o_, 40)
        for x in (-.0255, .0255):
            for y in (-.0118, .0118): p.lathe([(.0002, .0168), (.0010, .0168), (.0011, .0174), (.0017, .0173), (.0020, .0166), (.0020, .0155), (.0002, .0155)], 1, "z", (x, y, 0), 20)
        s.ob = p.obj("switch_body", [bk, br], c, 40); s.ob.parent = s.root
        q = Part(); q.lathe([(.0016, -.003), (.0017, .004), (.0020, .010), (.0026, .0150), (.0031, .0185), (.0032, .0205), (.0027, .0225), (.0015, .0236), (.0002, .0239)], 0, "z", m=36); s.lever = q.obj("switch_lever", [br], c, 60); s.lever.parent = s.root; s.lever.location = (o_[0], 0, .0215); s.lever.rotation_euler.y = math.radians(-24)      # leans towards the word OFF
        t = D.words(c, "OFF", .0088, paint("off_letters", (.80, .62, .34), .5, vary=.05), "switch_off", .00025); t.rotation_euler = (0, 0, 0); t.parent = s.root; t.location = (-.0125, -.0002, .01685)
        for f, dx, dy in s.slide: s.root.location = s.loc + V((dx, dy, 0)); s.root.keyframe_insert("location", frame=f)
    def grip(s, f): bpy.context.scene.frame_set(int(f)); return s.lever.matrix_world @ V((0, 0, .019))


def hand(c, side, point, palm, fingers, grip="cup", ease=24):
    """AETHER's own hand (build_aether.hand_only) for the macro shots: palm centre on `point`, palm looking along `palm`."""
    import build_aether as A; return A.hand_only(c, side, point, palm, fingers, grip, ease)


HOLD = dict(cup=("R", [-0.0696, -0.0167, 0.0563, 1.0195, -0.9861, 0.031, 0.675, 1.1449, -0.2394, 17.5689, 65.171, 6.0055, 12.1226, 71.8057, 52.4537, 17.6077, 59.5524, 68.4021, 42.5021, 20.618, 15.4588, 5.2996, 82.2831, 31.1827, -8.084, -40.4643]),
            switch=("L", [0.0773, -0.0073, 0.0867, -0.3351, -0.7149, -0.1695, -0.0908, -0.055, -1.4918, 69.9151, 15.5076, 37.0181, 61.4373, 69.8555, 14.4309, 47.2568, 60.5989, 26.7177, 60.9252, 38.917, 4.3628, -2.5543, 44.885, 24.9176, 1.2115, 28.635])) # side, then point, fingers, palm normal and 17 grip values in the space of the object (found by a search: nothing inside, pads on the surface)
class Grasp:
    """AETHER's hand takes the cup or the switch and may move it. The object follows the palm exactly from the contact on.
    Grasp(c, cup, F, reach=(frame, ease), close=(frame, ease), away=(dx, dy, dz) where the hand comes from, moves=[(f0, f1, (dx, dy, dz))]).  s.contact = frame of the contact"""
    def __init__(s, c, ob, F, reach, close, away, moves=(), stand=.035):
        import build_aether as A
        kind = "cup" if isinstance(ob, Cup) else "switch"; side, x = HOLD[kind]; x = np.array(x, float); q = ob.root.rotation_euler.z; bpy.context.scene.frame_set(1); R = np.array([[math.cos(q), -math.sin(q), 0], [math.sin(q), math.cos(q), 0], [0, 0, 1]]); O = np.array(ob.root.location)
        f, p = R @ x[3:6], R @ x[6:9]; f = f / np.linalg.norm(f); p = p - f * (p @ f); p /= np.linalg.norm(p); P = O + R @ x[:3]; g = x[9:]; o = g.copy(); o[:12] *= .35; o[13] -= 14; o[15:] *= .5; A.GRIPS["hold_" + kind], A.GRIPS["wait_" + kind] = g, o; A.GRIPS["free_" + kind] = o * .5 + A.GRIPS["relax"] * .5
        W = P - p * stand + np.array((0, 0, .012)); s.h = h = A.hand_only(c, side, W + np.array(away, float), p, f, "free_" + kind, 1); h.key(reach[0], W, None, None, "wait_" + kind, reach[1]); h.key(close[0], P, None, None, "hold_" + kind, close[1]); s.contact = close[0] + close[1]; d = np.zeros(3)
        for a, b, m in moves: d = d + np.array(m, float); h.key(a, P + d, ease=b - a)
        L0 = np.array(ob.root.location); base = np.array(h.hand_at(s.contact)); ob.root.animation_data_clear(); a = ob.root
        for fr in range(1, F + 1): a.location = L0 + ((np.array(h.hand_at(fr)) - base) if fr > s.contact else 0.); a.keyframe_insert("location", frame=fr)


# ------------------------------------------------------------------ previews
def _scene(): c = D._new(); return c, table(c)
def _shot(what, w=960, h=540, n=16):
    c, e = _scene(); cup = Cup(c, (0, 0), 35)
    if what == "cup": cam = V((.10, -.36, .165)); k = kit.camera(cam, (.004, 0, .055), 80); foc, st = (0, -.036, .060), 14.
    else: Switch(c, (.15, -.03), 8)
    if what == "switch": cam = V((.125, -.27, .15)); k = kit.camera(cam, (.146, -.028, .012), 85); foc, st = (.146, -.034, .018), 11.
    if what == "both": cam = V((.10, -.62, .20)); k = kit.camera(cam, (.055, 0, .050), 70); foc, st = (.06, -.03, .03), 6.
    steam(c, cup, cam); k.data.clip_start = .02; D._dof(k, foc, st); D.GRADE(.18); D._go("dog/t_" + what, 40, w, h, e, n)
def cup(): _shot("cup")
def switch(): _shot("switch")
def both(): _shot("both")
def grab():
    """Do both hands hold what they hold?"""
    c, e = _scene(); cu = Cup(c, (-.06, 0), -20); sw = Switch(c, (.13, -.01), 6); Grasp(c, cu, 60, (1, 10), (12, 10), (-.1, .2, .05)); Grasp(c, sw, 60, (1, 10), (12, 10), (.05, .2, .05)); cam = V((.03, -.50, .24)); steam(c, cu, cam)
    D.GRADE(.18)
    for i, (l, t, mm) in enumerate(((cam, (.03, .02, .035), 50), ((-.32, -.30, .20), (-.06, 0, .045), 60), ((.10, -.25, .16), (.13, 0, .015), 60))): k = kit.camera(l, t, mm, f"k{i}"); k.data.clip_start = .02; D._go(f"dog/t_grab{i}", 40, 960, 540, e, 12)
def time_(): _shot("cup", 1920, 1080, 12); D._go("dog/t_cup_1080", 41, 1920, 1080, .55, 12)
def qa():
    sys.path.insert(0, os.path.normpath(os.path.join(kit.EP, "..", "..", "..", ".claude", "skills", "blender-asset-qa", "scripts"))); import qa_check
    c, _ = _scene(); Cup(c); Switch(c); bpy.context.scene.frame_set(1)
    for t, names, eps in (("cup", ["cup_body", "coffee"], .0001), ("switch", ["switch_body", "switch_lever"], .0001), ("table", ["table_top"], .001)):
        r = qa_check.run(objects=names, profile="render", eps=eps, tol=.0005); print("QA", t, "PASS" if r["pass"] else "FAIL", *["\n   E " + str(x)[:260] for x in r["errors"]], *["\n   W " + str(x)[:200] for x in r["warnings"]])


if __name__ == "__main__":
    M = dict(cup=cup, switch=switch, both=both, qa=qa, grab=grab, time=time_); [M[a]() for a in sys.argv[sys.argv.index("--") + 1:]]
