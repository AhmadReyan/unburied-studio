"""The 2034 containment hall (LF05): dark slate, black mirror floor, one oculus of daylight, the glass chamber, the console with the red button. Owner: lab.

    import build_lab as L                                    # after shotlib
    lab = L.Lab(c, "alarm", corridor=False, screens=True, end=-26.)       corridor=True only for the run: it stands in the hall from y -26 to -9.5
    lab.state(frame, name, ease=20)          day | alarm | sealed | dark | morning: every lamp glides to the new state. The first state is set by Lab(...)
    lab.alarm(first, last, turn=60, start=0)  the red lamp turns once in `turn` frames from first to last, then fades in 8 frames. start = its angle at `first`, degrees
    lab.door(frame, open, ease=20, kind="io")  open 1 = the way is free, 0 = shut. kind "slam" speeds up into the stop, "close" is seen closing all the time and then slams
    lab.bolts(frame, shut, ease=4, step=1.5)   shut 1 = driven home. The five bolts follow each other by `step` frames
    lab.slam(frame)                          the whole beat: the door hits the post on `frame`, the bolts go home on frame + 3 ... + 11, dust-free shudder of 2 mm
    lab.release(frame)                       bolts back, then the door opens: free after about 60 frames
    lab.press(frame, hold=8)                 CANCEL goes down and up;  lab.panel(frame, "alert" | "cancelled" | "sent")  the small status lamp of the panel: red, amber, green-white
    lab.cover(frame, degrees, ease=18)       hinged glass cover of the red button, 0 shut, 105 open;   lab.button(frame, depth=.008, ease=4)   red button;  lab.pulse(level) breathing light
    lab.sign(first, last)                    the signature writes itself on the order;   lab.sign_point(u) -> world point of the pen, u 0..1
    lab.corridor_out(first, step=8)          the corridor lamps go out one by one from the far end (y -26), or give order=[...]
    lab.breath(frame, (x, z), size=.16, stay=60)       a patch of breath on the inner face of the door glass
    lab.air()                                real smoke in the hall for hero shots (dear: +2 to 3 s a frame)
    L.finish("alarm")                        the grade for a state; last call of a shot (fx.finish).    lab.exposure = what the shot returns
POINTS (world metres)   L.PANEL (1.15, -2.142, 1.205) centre of the CANCEL key, faces -Y;  L.BUTTON (-2.76, -7.06, .9985) top of the red button;  L.PAPER (-3.33, -7.13, .951);  L.SCREEN (-3.86, -6.82, 1.18)
    L.GLASS_IN -1.975, L.GLASS_OUT -1.999: the two faces of the door glass (y);  L.AETHER_MARK (1.0, -2.95, 0) heading 90;  L.VANCE_MARK (0, -1.45, 0) heading 270;  L.DESK_MARK (-3.2, -7.66, 0) heading 90
SIZES   hall x -5..5, y -26..2.5, 6 m high; chamber x -2..2, y -2..2, 3.2 m; way through the door 1.4 x 2.4 m, the door slides to -X outside the left pane.
LIGHT   two shadow lamps at most: the chamber ceiling and the oculus. Everything else is shadowless or painted by the shaders (the wash beside the wall slots, the slots mirrored in the glass).
        "key" = warm lamp on the face behind the glass, "rim" = cool lamp from the back of the chamber. L.mirror() = reflections at full trace quality, so the floor has no grain.
        The hook picture lives in shots_lab.py (hook_a); hero() below is the older stage 1 picture."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix
import kit, fx
sys.path.insert(0, os.path.normpath(os.path.join(kit.EP, "..", "..", "vendor")))
import sand3d as s3d
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lab_tex"); FONT = "C:/Windows/Fonts/segoeuib.ttf"
GLASS_IN, GLASS_OUT = -1.975, -1.999
AETHER_MARK, VANCE_MARK, DESK_MARK = (1.0, -2.95, 0.), (0., -1.45, 0.), (-3.2, -7.66, 0.)
DESK = V((-3.2, -7.0, 0)); TOP = .95; BTN = V((-2.76, -7.06, TOP)); BUTTON = BTN + V((0, 0, .0485)); PAPER = V((-3.33, -7.13, TOP + .0009)); PANEL = V((1.15, -2.142, 1.205)); SCREEN = V((-3.86, -6.82, 1.18))
SLOT0, STEP = -1.5, 4.5                 # wall slots stand at y = SLOT0 - k * STEP
WARM, AMBER = (1., .74, .46), (1., .50, .16)
# one row per lamp channel: energy or level, colour
W3 = (1., 1., 1.)
STATES = {   # rim = cool light from the back of the chamber on hair and shoulders; key = warm light on the face behind the glass
    "day":     dict(front=(210, (1., .95, .88)), key=(20, (1., .88, .72)), rim=(60, (.84, .95, 1.)), sky=(3400, (.93, .97, 1.)), oculus=(7., (.90, .96, 1.)), slots=(1.6, WARM), room=(110, (1., .95, .88)), panel=(2.0, (1., .95, .88)), louvre=(0., WARM), fill=(330, (1., .98, .95)), world=(.095, W3), data=(1.4, W3), air=(2.5, (.75, .95, 1.)), exp=(.60, WARM)),
    "alarm":   dict(front=(95, (1., .93, .84)), key=(34, (1., .84, .64)), rim=(90, (.80, .94, 1.)), sky=(900, (.80, .92, 1.)), oculus=(1.4, (.80, .92, 1.)), slots=(.80, WARM), room=(115, (.97, .98, 1.)), panel=(1.8, (.95, .98, 1.)), louvre=(0., WARM), fill=(260, (1., .97, .94)), world=(.060, W3), data=(1.1, W3), air=(.0, (1., .5, .2)), exp=(.60, WARM)),
    "sealed":  dict(front=(75, (1., .64, .32)), key=(30, (1., .74, .46)), rim=(55, (.80, .94, 1.)), sky=(0, WARM), oculus=(.05, WARM), slots=(1.25, AMBER), room=(85, (1., .60, .27)), panel=(1.3, (1., .56, .22)), louvre=(0., WARM), fill=(130, (1., .72, .42)), world=(.050, (1., .86, .72)), data=(.7, (1., .7, .4)), air=(0., AMBER), exp=(.60, WARM)),
    "dark":    dict(front=(55, (.90, .97, 1.)), key=(24, (1., .80, .56)), rim=(80, (.78, .94, 1.)), sky=(0, WARM), oculus=(.0, WARM), slots=(.80, AMBER), room=(34, (1., .66, .36)), panel=(.35, AMBER), louvre=(0., WARM), fill=(190, (.93, .98, 1.)), world=(.040, (.95, 1., 1.)), data=(.15, W3), air=(0., AMBER), exp=(.60, WARM)),
    "morning": dict(front=(230, (1., .90, .76)), key=(26, (1., .88, .70)), rim=(60, (1., .93, .82)), sky=(5200, (1., .86, .66)), oculus=(12., (1., .88, .70)), slots=(1.0, WARM), room=(135, (1., .92, .80)), panel=(2.4, (1., .93, .82)), louvre=(5.0, (1., .87, .68)), fill=(520, (1., .90, .76)), world=(.120, (1., .93, .84)), data=(1.2, W3), air=(3.0, (.80, 1., .92)), exp=(.60, WARM)),
}
def mirror():
    """Call instead of fx.reflections(): the same, with the finest screen trace. The coarse one tears the chamber lamp into grain on the floor."""
    import shotlib; fx.reflections(); old = shotlib._eevee
    def new(): old(); bpy.context.scene.eevee.ray_tracing_options.screen_trace_quality = 1.
    shotlib._eevee = new
def finish(state="day"):
    """Colour grade of a state. Shadows stay neutral to slightly teal, lights warm."""
    k = dict(day=dict(bloom=.22, vignette=.42), alarm=dict(bloom=.26, vignette=.52, saturation=1.04), sealed=dict(bloom=.28, vignette=.55, saturation=1.02), dark=dict(bloom=.30, vignette=.50), morning=dict(bloom=.32, vignette=.30, gain=(1.05, 1.01, .95)))[state]
    fx.finish(**{**dict(threshold=1.7, size=.5, lift=(1, 1, 1), gain=(1.03, 1., .965)), **k})


# ------------------------------------------------------------------ small builders
def boxes(name, L, mats, c, bevel=.004, seg=2, parent=None):
    """[(x0, x1, y0, y1, z0, z1[, material index]), ...] as one mesh: closed, softly bevelled boxes with UVs in metres."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    for x0, x1, y0, y1, z0, z1, *m in L:
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1., matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)))
        if bevel: bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bevel, .45 * min(x1 - x0, y1 - y0, z1 - z0)), segments=seg, affect="EDGES", profile=.5, clamp_overlap=True)
        vs = {v: bm.verts.new(v.co) for v in b.verts}
        for f in b.faces: g = bm.faces.new([vs[v] for v in f.verts]); g.material_index = m[0] if m else 0; g.smooth = True
        b.free()
    bm.normal_update()
    for f in bm.faces:
        n = f.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops: p = l.vert.co; l[uv].uv = (p.y, p.z) if a == 0 else (p.x, p.z) if a == 1 else (p.x, p.y)
    bm.to_mesh(me); bm.free(); [me.materials.append(m) for m in mats]; me.set_sharp_from_angle(angle=math.radians(40)); o = bpy.data.objects.new(name, me); c.objects.link(o); o.parent = parent; return o


def take(o, c, mat, parent=None):
    """A sand3d part: into our collection, with our material and smooth shading."""
    o = getattr(o, "root", o)
    for q in list(o.users_collection): q.objects.unlink(o)
    c.objects.link(o); o.data.materials.clear(); o.data.materials.append(mat); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(35)); o.parent = parent
    if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
    return o


def text(c, s, size, loc, rot, mat, depth=.0006, name=None, parent=None):
    cu = bpy.data.curves.new(name or s, "FONT"); cu.body = s; cu.size = size; cu.align_x = cu.align_y = "CENTER"; cu.extrude = depth; cu.fill_mode = "FRONT"; cu.resolution_u = 4; cu.space_character = 1.12
    if os.path.exists(FONT): cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    t = bpy.data.objects.new("t", cu); c.objects.link(t); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); me.materials.clear(); me.materials.append(mat); o = bpy.data.objects.new(name or "text_" + s, me); c.objects.link(o); o.location = loc; o.rotation_euler = rot; o.parent = parent; return o


# ------------------------------------------------------------------ materials
class Mats:
    """Built once per scene. .val[name] = the Value node (level) and RGB node (colour) of a light channel."""
    def __init__(s): s.val = {}
    def chan(s, n, name):
        lv = n("ShaderNodeValue"); lv.name = "level"; co = n("ShaderNodeRGB"); co.name = "colour"; s.val.setdefault(name, []).append((n.t, lv, co)); return lv.outputs[0], co.outputs[0]
    def plain(s, name, col, rough, metal=0., grain=0., bump=.0, scale=60., coat=0., spec=.5, brushed=None):
        m, n = kit._start(name); p = n("ShaderNodeTexCoord").outputs["Object"]; v = n("ShaderNodeMapping", Vector=p, Scale=brushed).outputs[0] if brushed else p; z = n("ShaderNodeTexNoise", Vector=v, Scale=1. if brushed else scale, Detail=4.).outputs[0]; kw = {}
        if bump: kw["Normal"] = n("ShaderNodeBump", Strength=bump, Distance=.001, Height=z).outputs[0]
        r = n.math("ADD", rough - grain * .5, n.math("MULTIPLY", z, grain)) if grain else rough; k = n.mix(n.ramp(z, .3, .7), kit._rgba([q * (1 - .8 * grain) for q in col]), kit._rgba([q * (1 + .8 * grain) for q in col])) if grain else kit._rgba(col)
        n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=k, Roughness=r, Metallic=metal, Coat_Weight=coat, Coat_Roughness=.08, Specular_IOR_Level=spec, **kw).outputs[0]); return m
    def slate(s, name="slate", col=(.050, .054, .056), wash=True, pw=1.5, ph=2.0):
        """Honed stone panels pw x ph with 5 mm joints; the light beside the slots is painted by distance to the nearest slot."""
        m, n = kit._start(name); g = n("ShaderNodeNewGeometry").outputs["Position"]; uv = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]); q = n("ShaderNodeSeparateXYZ", i0=g)
        big = n("ShaderNodeTexNoise", Vector=g, Scale=.8, Detail=7., Roughness=.6, Distortion=.6).outputs[0]; fine = n("ShaderNodeTexNoise", Vector=g, Scale=70., Detail=3.).outputs[0]; vein = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=g, Scale=(1., 1., 3.)).outputs[0], Scale=1.7, Detail=8., Distortion=1.5).outputs[0]
        ju = n.math("PINGPONG", n.math("ADD", uv.outputs[0], pw / 2), pw / 2); jv = n.math("PINGPONG", uv.outputs[1], ph / 2); j = n.math("MINIMUM", n.math("ABSOLUTE", ju), n.math("ABSOLUTE", jv)); joint = n.ramp(j, .0015, .0035)
        cell = n("ShaderNodeTexWhiteNoise", props=dict(noise_dimensions="2D"), Vector=n("ShaderNodeCombineXYZ", i0=n.math("FLOOR", n.math("DIVIDE", n.math("ADD", uv.outputs[0], pw / 2), pw)), i1=n.math("FLOOR", n.math("DIVIDE", uv.outputs[1], ph))).outputs[0]).outputs[0]
        k = n.math("ADD", .72, n.math("ADD", n.math("MULTIPLY", n.ramp(big, .3, .7), .32), n.math("ADD", n.math("MULTIPLY", cell, .22), n.math("MULTIPLY", n.math("POWER", n.ramp(vein, .56, .62), 3.), .10)))); k = n.math("MULTIPLY", k, n.math("ADD", .12, n.math("MULTIPLY", joint, .88)))
        c = n.mix(1., kit._rgba(col), n("ShaderNodeCombineColor", i0=k, i1=k, i2=k).outputs[0], "MULTIPLY"); kw = {}
        if wash:
            lv, co = s.chan(n, "slots"); d = n.math("PINGPONG", n.math("SUBTRACT", q.outputs[1], SLOT0), STEP / 2); a = n.math("ADD", n.math("MULTIPLY", n.math("EXPONENT", n.math("DIVIDE", d, -.16)), .62), n.math("MULTIPLY", n.math("EXPONENT", n.math("DIVIDE", d, -.62)), .30)); z = n.math("MULTIPLY", n.ramp(q.outputs[2], 5.9, 4.6), n.ramp(q.outputs[2], -.35, .75)); inn = n.ramp(n.math("ABSOLUTE", q.outputs[0]), 4.90, 4.97)
            w = n.math("MULTIPLY", n.math("MULTIPLY", n.math("MULTIPLY", a, z), n.math("MULTIPLY", k, inn)), n.math("MULTIPLY", lv, .30)); kw = dict(Emission_Color=co, Emission_Strength=w)
        b = n("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=n.math("ADD", .36, n.math("MULTIPLY", big, .22)), Specular_IOR_Level=.45, Normal=n("ShaderNodeBump", Strength=.30, Distance=.002, Height=n.math("ADD", n.math("MULTIPLY", fine, .25), n.math("MULTIPLY", joint, 1.4))).outputs[0], **kw); n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m
    def lamp(s, name, chan, k=1., col=None):
        m, n = kit._start(name); lv, co = s.chan(n, chan); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=kit._rgba(col) if col else co, Strength=n.math("MULTIPLY", lv, k)).outputs[0]); return m
    def objlamp(s, name="objlamp", k=6.):
        """Emission taken from the object colour: rgb = colour, alpha = level. Key ob.color."""
        m, n = kit._start(name); i = n("ShaderNodeObjectInfo"); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=i.outputs["Color"], Strength=n.math("MULTIPLY", i.outputs["Alpha"], k)).outputs[0]); return m
    def glass(s, name="glass", tint=(.90, .945, .93), sheen=.0006, gloss=False):
        """Thin sheet: what is behind it, plus the wall slots mirrored where they really would be (worked out from the reflected ray), faint wipes and scratches."""
        m, n = kit._start(name); m.surface_render_method = "BLENDED"; m.use_transparency_overlap = True; g = n("ShaderNodeNewGeometry"); P = n("ShaderNodeSeparateXYZ", i0=g.outputs["Position"]); I = n("ShaderNodeVectorMath", props=dict(operation="SCALE"), i0=g.outputs["Incoming"]); I.inputs["Scale"].default_value = -1.; R = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeVectorMath", props=dict(operation="REFLECT"), i0=I.outputs[0], i1=g.outputs["Normal"]).outputs[0])
        lv, co = s.chan(n, "slots"); t = n.math("DIVIDE", n.math("SUBTRACT", n.math("MULTIPLY", n.math("SIGN", R.outputs[0]), 4.95), P.outputs[0]), R.outputs[0]); y = n.math("ADD", P.outputs[1], n.math("MULTIPLY", t, R.outputs[1])); z = n.math("ADD", P.outputs[2], n.math("MULTIPLY", t, R.outputs[2])); d = n.math("PINGPONG", n.math("SUBTRACT", y, SLOT0), STEP / 2)
        inside = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(z, .28, .36), n.ramp(z, 5.24, 5.16)), n.math("MULTIPLY", n.ramp(y, -26., -25.5), n.ramp(y, 2.4, 2.2))); line = n.math("ADD", n.math("MULTIPLY", n.ramp(d, .055, .035), 7.), n.math("MULTIPLY", n.math("EXPONENT", n.math("DIVIDE", d, -.3)), .10)); fr = n("ShaderNodeFresnel", IOR=1.5).outputs[0]
        wipe = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=g.outputs["Position"], Rotation=(0, .5, .2), Scale=(1.2, 1.2, 7.)).outputs[0], Scale=2.2, Detail=5., Distortion=.6).outputs[0]; scr = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=g.outputs["Position"], Rotation=(0, 1.1, .3), Scale=(6., 6., 420.)).outputs[0], Scale=1., Detail=2.).outputs[0]
        dirt = n.math("ADD", n.math("MULTIPLY", n.ramp(wipe, .52, .80), sheen), n.math("MULTIPLY", n.ramp(scr, .73, .80), sheen * 1.2)); a1 = n("ShaderNodeEmission", Color=co, Strength=n.math("MULTIPLY", n.math("MULTIPLY", n.math("MULTIPLY", line, inside), fr), n.math("MULTIPLY", lv, .30))); rl, rc = s.chan(n, "panel"); a2 = n("ShaderNodeEmission", Color=rc, Strength=n.math("MULTIPLY", dirt, rl))
        gl = n("ShaderNodeBsdfGlossy", Roughness=.03); gl.inputs[0].default_value = (1, 1, 1, 1); tr = n("ShaderNodeBsdfTransparent", Color=kit._rgba(tint)); mx = n("ShaderNodeMixShader", i0=n.math("MULTIPLY", fr, .8), i1=tr.outputs[0], i2=gl.outputs[0]) if gloss else tr; ad = n("ShaderNodeAddShader", i0=n("ShaderNodeAddShader", i0=mx.outputs[0], i1=a1.outputs[0]).outputs[0], i1=a2.outputs[0]); n("ShaderNodeOutputMaterial", Surface=ad.outputs[0]); return m
    def picture(s, name, file, chan=None, k=1., rough=.55):
        m, n = kit._start(name); im = bpy.data.images.load(os.path.join(TEX, file), check_existing=True); t = n("ShaderNodeTexImage", Vector=n("ShaderNodeUVMap").outputs[0], props=dict(image=im, extension="EXTEND")).outputs[0]
        if chan: lv, co = s.chan(n, chan); b = n("ShaderNodeBsdfPrincipled", Base_Color=(.004, .005, .005, 1), Roughness=.16, Emission_Color=n.mix(1., t, co, "MULTIPLY"), Emission_Strength=n.math("MULTIPLY", lv, k))
        else: z = n("ShaderNodeTexNoise", Vector=n("ShaderNodeUVMap").outputs[0], Scale=260., Detail=4.).outputs[0]; b = n("ShaderNodeBsdfPrincipled", Base_Color=t, Roughness=rough, Specular_IOR_Level=.3, Normal=n("ShaderNodeBump", Strength=.18, Distance=.0004, Height=z).outputs[0])
        n("ShaderNodeOutputMaterial", Surface=b.outputs[0]); return m
    def shaft(s):
        """The visible beam of the oculus: a cone that fades at its rim and towards the floor. No volume, almost free."""
        m, n = kit._start("shaft"); m.surface_render_method = "BLENDED"; lv, co = s.chan(n, "oculus"); f = n("ShaderNodeLayerWeight", Blend=.5).outputs["Facing"]; q = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeNewGeometry").outputs["Position"]); z = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=n("ShaderNodeNewGeometry").outputs["Position"], Scale=(1., 1., .25)).outputs[0], Scale=1.3, Detail=3.).outputs[0]
        a = n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1., f), 2.6), n.math("MULTIPLY", n.math("ADD", .30, n.math("MULTIPLY", n.ramp(q.outputs[2], 0., 6.), .70)), n.math("ADD", .6, n.math("MULTIPLY", z, .8)))); e = n("ShaderNodeEmission", Color=co, Strength=n.math("MULTIPLY", n.math("MULTIPLY", a, lv), .0150)); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent").outputs[0], i1=e.outputs[0]).outputs[0]); return m


def _area(c, name, loc, target, size, shadow, sy=None, kind="AREA"):
    l = bpy.data.lights.new(name, kind); l.use_shadow = shadow; l.energy = 0; l.specular_factor = {"room": 0., "sky": 1., "alarm": .6, "key": 1.}.get(name, 0.)
    if kind == "AREA":
        l.size = size
        if sy: l.shape = "RECTANGLE"; l.size_y = sy
    o = bpy.data.objects.new(name, l); c.objects.link(o); o.location = loc; o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y" if abs((V(target) - V(loc)).normalized().z) < .99 else "X").to_euler(); return o
def _curves(o): 
    import build_ships
    return build_ships._fcurves(o.animation_data.action)


# ------------------------------------------------------------------ the hall
class Lab:
    def __init__(s, c, state="day", corridor=False, screens=True, end=-26., shaft=True):
        s.c, s.M, s.lights, s.now, s.exposure, s.cor = c, Mats(), {}, None, .60, corridor; M = s.M
        s.stone = M.slate(); s.stone2 = M.slate("slate_end", wash=False); s.steel = M.plain("steel_dark", (.105, .108, .112), .36, .55, .05, .015, brushed=(3., 3., 420.)); s.bright = M.plain("steel_bright", (.56, .56, .55), .24, .72, .12, .04, brushed=(420., 30., 30.)); s.black = M.plain("black", (.012, .013, .014), .45, 0., .1); s.rubber = M.plain("rubber", (.010, .010, .011), .75); s.resin = M.plain("resin", (.17, .175, .175), .34, 0., .14, .02, 7.); s.liner = M.plain("liner", (.066, .069, .070), .5, 0., .08, .02, 5.); s.gl = M.glass(); s.lampm = M.objlamp()
        s._shell(end, shaft); s._chamber(); s._panel(); s._beacon(); s._desk(screens); s.lamps = []
        if corridor: s._corridor(end)
        w = bpy.data.worlds.new("lab"); bpy.context.scene.world = w; w.use_nodes = True; s.bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
        s.state(1, state, 0)

    def _shell(s, end, shaft):
        c = s.c; ys = [SLOT0 - k * STEP for k in range(6) if SLOT0 - k * STEP > end + .3]; h = .045; W = []; g = kit.Mesh(); Lm = kit.Mesh()
        edges = [2.5] + [y for q in ys for y in (q + h, q - h)] + [end]
        for sx in (-1, 1):
            for a, b in zip(edges[::2], edges[1::2]): W.append((min(5 * sx, 5.3 * sx), max(5 * sx, 5.3 * sx), b, a, 0, 6))
            for y in ys:
                x0, x1 = sorted((5.0 * sx, 5.3 * sx)); W += [(x0, x1, y - h, y + h, 0, .30), (x0, x1, y - h, y + h, 5.2, 6.)]
                p = [(5.11 * sx, y - h, .30), (5.11 * sx, y + h, .30), (5.11 * sx, y + h, 5.2), (5.11 * sx, y - h, 5.2)]; Lm.face(p if sx < 0 else p[::-1])
        s.walls = boxes("walls", W, [s.stone], c, .003, 1); Lm.obj("slots", [s.M.lamp("slot_light", "slots", 5.)], c)
        boxes("end_walls", [(-5.3, 5.3, 2.5, 2.8, 0, 6), (-5.3, 5.3, end - .3, end, 0, 6)], [s.stone2], c, .003, 1)
        m = fx.water("mirror", (.010, .011, .0115), ripple=0.); f = kit.Mesh()
        for x0, x1, y0, y1 in ((-5, 5, end, -2.06), (-5, -2.06, -2.06, 2.5), (2.06, 5, -2.06, 2.5), (-2.06, 2.06, 2.06, 2.5)): f.face([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])
        f.obj("floor", [m], c)
        # ceiling with a round opening 2.3 m wide at (0, -12)
        k = kit.Mesh(); n = 64; cy = -12.; R = 1.15; a = [2 * math.pi * i / n for i in range(n + 1)]; sq = lambda t: V((math.cos(t), math.sin(t), 0)) * (2. / max(abs(math.cos(t)), abs(math.sin(t))))
        for t, u in zip(a, a[1:]):
            p = lambda t, r, z: (r * math.cos(t), cy + r * math.sin(t), z); q = lambda t: (sq(t).x, cy + sq(t).y, 6.); k.face([p(t, R, 6.), p(u, R, 6.), q(u), q(t)][::-1]); k.face([p(t, R, 6.), p(u, R, 6.), p(u, R, 7.1), p(t, R, 7.1)], 1); k.face([p(t, R + .035, 5.975), p(u, R + .035, 5.975), p(u, R - .02, 5.975), p(t, R - .02, 5.975)], 2); k.face([p(t, R - .02, 5.975), p(u, R - .02, 5.975), p(u, R - .02, 6.03), p(t, R - .02, 6.03)], 2); k.face([p(u, R + .035, 5.975), p(t, R + .035, 5.975), p(t, R + .035, 6.0), p(u, R + .035, 6.0)], 2)
        for x0, x1, y0, y1 in ((-5, -2, end, 2.5), (2, 5, end, 2.5), (-2, 2, end, cy - 2), (-2, 2, cy + 2, 2.5)): k.face([(x0, y0, 6), (x0, y1, 6), (x1, y1, 6), (x1, y0, 6)])
        k.obj("ceiling", [s.black, s.liner, s.steel], c, 40); k = kit.Mesh(); k.face([(1.2 * math.cos(t), cy + 1.2 * math.sin(t), 7.08) for t in a[:-1]][::-1]); k.obj("oculus", [s.M.lamp("oculus_light", "oculus", 1.)], c)
        # three slim ceiling louvres, dark until the morning
        k = kit.Mesh(); fr = []
        for x in (-3.3, 3.3): k.face([(x - .07, -20, 5.965), (x - .07, 1.5, 5.965), (x + .07, 1.5, 5.965), (x + .07, -20, 5.965)]); fr += [(x - .11, x - .075, -20.05, 1.55, 5.93, 5.99), (x + .075, x + .11, -20.05, 1.55, 5.93, 5.99)]
        k.obj("louvres", [s.M.lamp("louvre_light", "louvre", 1.)], c); boxes("louvre_frames", fr, [s.steel], c, .003, 1)
        l = _area(c, "sky", (0, cy, 7.0), (0, cy, 0), 0, True, kind="SPOT"); l.data.spot_size = math.radians(19); l.data.spot_blend = .35; l.data.shadow_soft_size = .25; s.lights["sky"] = l
        l = _area(c, "fill", (0, -7.5, 5.8), (0, -4.5, 0), 5., False, 9.); s.lights["fill"] = l
        l = _area(c, "front", (.5, -5.2, 5.2), (.35, -2.0, 1.2), 2.2, False); s.lights["front"] = l
        l = _area(c, "key", (-.95, -3.6, 1.95), (-.05, -1.7, 1.45), .6, False); s.lights["key"] = l
        l = _area(c, "rim", (-1.1, .9, 2.7), (0, -1.6, 1.5), .7, False, 1.2); s.lights["rim"] = l
        if shaft and not s.cor:
            k = kit.Mesh(); k.lathe([(1.98, 0.02), (1.12, 6.02)], 64, origin=(0, cy, 0)); o = k.obj("shaft", [s.M.shaft()], c, 180); o.visible_shadow = False
        # skirting: a dark shadow gap where the stone meets the mirror
        boxes("skirting", [(4.955, 5.0, end, 2.5, 0, .07), (-5.0, -4.955, end, 2.5, 0, .07)], [s.steel], c, .003, 1)

    # -------------------------------------------------- the glass chamber
    def _chamber(s):
        c = s.c; B = []; a = .04
        for sx in (-1, 1): B += [(2 * sx - a, 2 * sx + a, -2.04, -1.90, 0, 3.0), (2 * sx - a, 2 * sx + a, 1.94, 2.04, 0, 3.0), (2 * sx - .025, 2 * sx + .025, -1.90, 1.94, 0, .06), (2 * sx - .025, 2 * sx + .025, -1.90, 1.94, 2.94, 3.0)]      # corner posts, side channels
        B += [(-2.06, 2.06, -2.06, 2.06, 3.0, 3.2), (-1.96, -.70, -1.95, -1.90, 0, .06), (1.30, 1.96, -1.95, -1.90, 0, .06), (-1.96, 1.96, -2.07, -1.89, 2.47, 2.60), (-1.96, 1.96, -1.95, -1.90, 2.94, 3.0), (-.76, -.70, -1.95, -1.90, .06, 2.47)]      # roof, front channels, track, left jamb
        B += [(-1.99, .86, -2.055, -1.965, -.004, .012)]                                            # floor rail
        s.frame = boxes("chamber_frame", B, [s.steel], c, .005)
        s.pier = boxes("pier", [(.86, 1.30, -2.10, -1.90, 0, 2.47), (-.90, -.72, -2.17, -2.05, 0, 2.47), (.70, .86, -1.945, -1.905, 0, 2.47)], [s.steel], c, .008, 3)      # right pier with the bolts and the panel, left pin post, back of the bolt gap
        k = kit.Mesh(); k.face([(-2.06, -2.06, 0), (2.06, -2.06, 0), (2.06, 2.06, 0), (-2.06, 2.06, 0)]); k.obj("chamber_floor", [s.resin], c)
        boxes("back_wall", [(-1.96, 1.96, 1.975, 2.03, 0, 3.0)], [s.liner], c, .003, 1); sl = [(-.64, .64, 1.935, 1.968, 2.18 + .055 * i, 2.21 + .055 * i) for i in range(7)]; boxes("vent", sl + [(-.68, -.62, 1.927, 1.966, 2.083, 2.657), (.62, .68, 1.927, 1.966, 2.083, 2.657), (-.675, .675, 1.93, 1.969, 2.09, 2.13), (-.675, .675, 1.93, 1.969, 2.61, 2.65)], [s.steel], c, .003)
        boxes("bench", [(-1.3, 1.3, 1.45, 1.94, .40, .46), (-1.1, -1.0, 1.55, 1.90, 0, .40), (1.0, 1.1, 1.55, 1.90, 0, .40)], [s.liner], c, .012, 3); k = kit.Mesh(); k.face([(.66, 1.962, 2.070), (-.66, 1.962, 2.070), (-.66, 1.962, 2.0885), (.66, 1.962, 2.0885)][::-1]); k.obj("air_line", [s.M.lamp("air_light", "air", 1.)], c)
        # panes that never move
        k = kit.Mesh(); P = lambda x0, x1, y, z0, z1: k.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]); P(-1.96, -.76, -1.925, .06, 2.47); P(1.30, 1.96, -1.925, .06, 2.47); P(-1.96, 1.96, -1.925, 2.60, 2.94)
        for x in (-2., 2.): k.face([(x, -1.90, .06), (x, 1.94, .06), (x, 1.94, 2.94), (x, -1.90, 2.94)])
        s.panes = k.obj("panes", [s.gl], c, merge=False); s.panes.visible_shadow = False
        # ceiling light of the chamber
        k = kit.Mesh(); k.face([(-.91, -1.11, 2.972), (-.91, 1.11, 2.972), (.91, 1.11, 2.972), (.91, -1.11, 2.972)]); k.obj("room_panel", [s.M.lamp("room_light", "panel", 1.)], c); boxes("room_panel_frame", [(-.95, -.905, -1.15, 1.15, 2.955, 2.998), (.905, .95, -1.15, 1.15, 2.955, 2.998), (-.905, .905, -1.15, -1.105, 2.955, 2.998), (-.905, .905, 1.105, 1.15, 2.955, 2.998)], [s.steel], c, .003, 1)
        s.lights["room"] = _area(c, "room", (0, -.15, 2.93), (0, -.50, 0), 1.7, True, 1.9)
        # the door
        s.dr = bpy.data.objects.new("door", None); c.objects.link(s.dr); z0, z1 = .022, 2.44; s.leaf = boxes("door_frame", [(-.70, -.635, -2.025, -1.972, z0, z1), (.635, .70, -2.025, -1.972, z0, z1), (-.635, .635, -2.022, -1.975, z0, z0 + .10), (-.635, .635, -2.022, -1.975, z1 - .08, z1)], [s.steel], c, .005, 3, s.dr)
        k = kit.Mesh()
        for y in (GLASS_IN, GLASS_OUT): k.face([(-.635, y, z0 + .10), (.635, y, z0 + .10), (.635, y, z1 - .08), (-.635, y, z1 - .08)])
        s.pane = k.obj("door_glass", [s.gl], c); s.pane.visible_shadow = False; s.pane.parent = s.dr
        # bolts. Right: steel bars across the gap into sockets on the door. Left: pins that sink into the post
        s.bolt = []; s3d.units("m"); s3d.facets(48); zs = (.35, .80, 1.25, 1.70, 2.15)
        for i, z in enumerate(zs):
            sk = s3d.fillet(s3d.extrude("socket", s3d.rect(.105, .088, r=.010), .022), .004, edges="top"); sk = take(sk, c, s.steel, s.dr); sk.location = (.700, -1.9985, z); sk.rotation_euler = (0, math.pi / 2, 0)
            hs = s3d.fillet(s3d.extrude("bolt_housing", s3d.rect(.105, .115, r=.012), .030), .004, edges="top"); hs = take(hs, c, s.steel); hs.location = (.862, -2.0, z); hs.rotation_euler = (0, -math.pi / 2, 0)
            b = s3d.chamfer(s3d.cylinder("bolt", .050, .30), .006, edges="top"); b = take(b, c, s.bright); b.rotation_euler = (0, -math.pi / 2, 0); b.location = (1.135, -2.0, z); s.bolt.append((b, "x", 1.135, .938))       # tip .835 -> .638
            p = s3d.revolve("pin", [(0, 0), (.016, 0), (.016, .055), (.027, .055), (.027, .070), (.023, .075), (0, .075)]); p = take(p, c, s.bright); p.rotation_euler = (math.pi / 2, 0, 0); p.location = (-.81, -2.165, z); s.bolt.append((p, "y", -2.165, -2.115))
            r = s3d.revolve("pin_ring", [(.029, -.004), (.040, -.004), (.040, .006), (.037, .009), (.029, .009)]); r = take(r, c, s.steel); r.rotation_euler = (math.pi / 2, 0, 0); r.location = (-.81, -2.170, z)
        s.bv, s.dv = [0.] * len(s.bolt), 1.; s._door(1.); [s._bolt(i, 0.) for i in range(len(s.bolt))]

    def _door(s, v): s.dr.location.x = -1.27 * v
    def _bolt(s, i, v): o, ax, a, b = s.bolt[i]; setattr(o.location, ax, a + (b - a) * v)
    def door(s, frame, open_, ease=20, kind="io"):
        v0 = s.dv
        for i in range(int(ease) + 1):
            u = i / max(1, ease); e = u ** 2.4 if kind == "slam" else .42 * u + .58 * u ** 5 if kind == "close" else u * u * (3 - 2 * u); s._door(v0 + (open_ - v0) * e); s.dr.keyframe_insert("location", index=0, frame=frame + i)
        s.dv = open_; return s
    def bolts(s, frame, shut, ease=4, step=1.5):
        for i, (o, ax, a, b) in enumerate(s.bolt):
            f = frame + (i // 2) * step * .8
            for j in range(int(ease) + 1): u = j / max(1, ease); s._bolt(i, s.bv[i] + (shut - s.bv[i]) * (u ** 1.8 if shut else u * u * (3 - 2 * u))); o.keyframe_insert("location", index="xyz".index(ax), frame=f + j)
            s.bv[i] = shut
        return s
    def slam(s, frame, ease=13, kind="slam"):
        if s.dv < .01: s.dv = 1.
        s._door(s.dv); s.dr.keyframe_insert("location", index=0, frame=frame - ease - 1); s.door(frame - ease, 0., ease, kind)
        for i, d in enumerate((-.004, .0, -.0015, 0.)): s.dr.location.x = d; s.dr.keyframe_insert("location", index=0, frame=frame + 1 + i)
        return s.bolts(frame + 3, 1., 4, 1.3)
    def release(s, frame): s.bolts(frame, 0., 9, 2.); return s.door(frame + 18, 1., 42)
    def shut(s): s.dv = 0.; s._door(0.); s.bv = [1.] * len(s.bolt); [s._bolt(i, 1.) for i in range(len(s.bolt))]; return s      # closed from the first frame, no keys

    # -------------------------------------------------- CANCEL
    def _panel(s):
        c = s.c; x, y, z = 1.15, -2.10, 1.25; R = (math.pi / 2, 0, 0)
        b = s3d.fillet(s3d.extrude("panel_body", s3d.rect(.215, .315, r=.022), .020), .005, edges="top"); s3d.pocket(b, s3d.rect(.178, .092, r=.010), .004, on=s3d.Frame((0, .082, .020))); s3d.pocket(b, s3d.rect(.160, .092, r=.024), .009, on=s3d.Frame((0, -.045, .020))); o = take(b, c, s.steel); o.location = (x, y, z); o.rotation_euler = R
        g = s3d.extrude("panel_glass", s3d.rect(.174, .088, r=.008), .0030); g = take(g, c, s.M.plain("panel_glass", (.006, .008, .008), .12)); g.location = (x, y - .0142, z + .082); g.rotation_euler = R
        k = s3d.fillet(s3d.extrude("cancel_key", s3d.rect(.150, .082, r=.020), .030), .006, edges="top"); s.keycap = take(k, c, s.M.plain("keycap", (.60, .575, .52), .38, 0., .04, 0., 90., coat=.25)); s.keycap.location = (x, y - .012, z - .045); s.keycap.rotation_euler = R; s.key0 = s.keycap.location.y
        text(c, "CANCEL", .0295, (0, 0, .0306), (0, 0, 0), s.black, .0006, parent=s.keycap); s.stat = []
        s.words = {}
        for w, t, h in (("alert", "ALERT", .030), ("cancelled", "CANCELLED", .0225), ("sent", "SENT", .030)): o = text(c, t, h, (x, y - .0181, z + .097), R, s.lampm, .0003); s.stat.append(o); s.words[w] = o; o.hide_render = w != "alert"
        k = kit.Mesh(); k.face([(x - .066, y - .0184, z + .060), (x + .066, y - .0184, z + .060), (x + .066, y - .0184, z + .066), (x - .066, y - .0184, z + .066)]); s.stat.append(k.obj("status_line", [s.lampm], c)); s.pan = None; s.panel(1, "alert", 0)
        for i, (dx, dz) in enumerate(((-.092, .142), (.092, .142), (-.092, -.142), (.092, -.142))): q = s3d.revolve("screw", [(0, 0), (.0045, 0), (.0045, .0012), (.0038, .0020), (.0012, .0020), (0, .0008)]); q = take(q, c, s.bright); q.location = (x + dx, y - .0166, z + dz); q.scale.z = 2.6; q.rotation_euler = R
    def panel(s, frame, what, ease=5):
        col = dict(alert=(1., .10, .05, .75), cancelled=(1., .45, .12, .55), sent=(.70, 1., .86, .8), off=(1., .4, .1, 0.))[what]
        for o in s.stat:
            if s.pan and ease: o.color = s.pan; o.keyframe_insert("color", frame=frame)
            o.color = col
            if s.pan: o.keyframe_insert("color", frame=frame + ease)
        if what in s.words:                                          # the word changes with the light
            for w, o in s.words.items():
                if s.pan and ease and not (o.animation_data and o.animation_data.action and any(1 for _ in [0] if o.get("sw"))): o.keyframe_insert("hide_render", frame=frame - 1); o["sw"] = 1
                o.hide_render = w != what
                if s.pan and ease: o.keyframe_insert("hide_render", frame=frame)
        s.pan = col; return s
    def press(s, frame, hold=8, depth=.009):
        for f, d in ((frame - 1, 0), (frame + 2, depth), (frame + 2 + hold, depth), (frame + 7 + hold, 0)): s.keycap.location.y = s.key0 + d; s.keycap.keyframe_insert("location", index=1, frame=f)
        return s

    # -------------------------------------------------- the red alarm lamp
    def _beacon(s):
        c = s.c; s.bc = V((1.08, -2.30, 2.70)); boxes("beacon_arm", [(1.045, 1.115, -2.36, -2.05, 2.600, 2.632)], [s.steel], c, .005); b = take(s3d.revolve("beacon_foot", [(0, 0), (.060, 0), (.060, .020), (.052, .028), (0, .028)]), c, s.steel); b.location = s.bc - V((0, 0, .068))
        d = take(s3d.revolve("beacon_dome", [(0, 0), (.046, 0), (.046, .055), (.040, .078), (.024, .094), (0, .099)]), c, s.lampm); d.location = s.bc - V((0, 0, .040)); d.color = (1., .055, .030, 0.); d.visible_shadow = False; s.dome = d; l = _area(c, "alarm", s.bc, s.bc + V((0, -1, -.3)), 0, False, kind="SPOT"); l.data.color = (1., .055, .028); l.data.spot_size = math.radians(105); l.data.spot_blend = 1.; l.data.shadow_soft_size = .12; l.rotation_mode = "XYZ"; s.red = l; s.power = 1500.
        g = _area(c, "alarm_glow", s.bc + V((-.5, -1.3, .1)), (0, -4, 0), 0, False, kind="POINT"); g.data.color = (1., .055, .028); g.data.shadow_soft_size = .3; s.redg = g
    def alarm(s, first, last, turn=60, start=0, power=None):
        """The beam sweeps round; between passes a low red glow stays, so it never flashes."""
        l, g, d = s.red, s.redg, s.dome; P = power or s.power
        for f in range(int(first) - (first > 1), int(last) + 10):
            a = math.radians(start + 360 * (f - first) / turn); k = 1. if f <= last else max(0., 1 - (f - last) / 8.); k *= min(1., (f - first + 1) / 5 if first > 1 else 1.); q = V((math.cos(a), math.sin(a), -.42)).to_track_quat("-Z", "Y").to_euler("XYZ")
            if f > first: q.make_compatible(l.rotation_euler)
            l.rotation_euler = q; l.keyframe_insert("rotation_euler", frame=f); l.data.energy = P * k * (1 - .955 * max(0., math.sin(a)) ** .5); l.data.keyframe_insert("energy", frame=f); g.data.energy = P * k * (.012 + .034 * max(0., math.cos(a - 1.9)) ** 1.5); g.data.keyframe_insert("energy", frame=f); d.color = (1., .055, .030, (.62 + .30 * math.cos(a + math.pi / 2)) * k); d.keyframe_insert("color", frame=f)
        return s

    # -------------------------------------------------- the console
    def _desk(s, screens):
        c = s.c; x, y = DESK.x, DESK.y; T = TOP
        boxes("desk", [(x - .92, x + .92, y - .36, y + .40, .09, T - .024)], [s.stone2], c, .006, 3); boxes("desk_plinth", [(x - .84, x + .84, y - .28, y + .32, 0, .09)], [s.black], c, .002, 1); o = take(s3d.fillet(s3d.extrude("desk_top", s3d.rect(1.90, .82, r=.018), .022), .004, edges="top"), c, s.M.plain("desk_top", (.040, .043, .045), .30, 0., .12, .03, 24.)); o.location = (x, y + .02, T - .022)
        # the red button: housing, engraved plate, collar, button, hinged glass cover
        B = BTN; h = s3d.fillet(s3d.extrude("btn_housing", s3d.rect(.190, .215, r=.016), .026), .005, edges="top"); s3d.pocket(h, s3d.circle(.108), .006, on=s3d.Frame((0, .012, .026))); o = take(h, c, s.steel); o.location = B
        yc = B.y + .012; o = take(s3d.revolve("btn_collar", [(.0405, 0), (.052, 0), (.052, .006), (.0505, .010), (.047, .012), (.0425, .012), (.0405, .010)]), c, s.bright); o.location = (B.x, yc, B.z + .0205)
        s.btnm = s.M.plain("btn_red", (.50, .012, .009), .30, 0., .0, coat=.5); p = [(0, 0), (.0385, 0), (.0385, .016), (.0372, .0205), (.0335, .0240), (.0270, .0258), (.0140, .0246), (0, .0238)]; s.btn = take(s3d.revolve("btn", p), c, s.btnm); s.btn.location = (B.x, yc, B.z + .0226); s.btn0 = s.btn.location.z
        k = kit.Mesh(); [k.face([(r * math.cos(t), r * math.sin(t), 0) for r, t in ((.0392, a), (.0404, a), (.0404, b), (.0392, b))]) for a, b in ((2 * math.pi * i / 64, 2 * math.pi * (i + 1) / 64) for i in range(64))]; s.ring = k.obj("btn_ring", [s.lampm], c); s.ring.location = (B.x, yc, B.z + .0312); s.pulse()
        text(c, "SHUTDOWN", .0205, (B.x, B.y - .083, B.z + .0266), (0, 0, 0), s.M.plain("engrave", (.62, .60, .55), .5), .0006)
        s.hinge = bpy.data.objects.new("cover_hinge", None); c.objects.link(s.hinge); s.hinge.location = (B.x, B.y + .090, B.z + .034); cv = s.M.glass("cover_glass", (.93, .96, .95), .004, True); w, d, hh = .070, .158, .062; k = kit.Mesh(); r = .010
        out = [(-w + r, -d), (w - r, -d), (w, -d + r), (w, -.002), (-w, -.002), (-w, -d + r)]                     # open box with softened front corners
        for a, b in zip(out, out[1:] + out[:1]): k.face([(*a, -.004), (*b, -.004), (*b, hh - r), (*a, hh - r)])
        inn = [(px * (w - r) / w, -.083 + (py + .083) * .87) for px, py in out]
        for a, b, e, f in zip(out, out[1:] + out[:1], inn[1:] + inn[:1], inn): k.face([(*a, hh - r), (*b, hh - r), (*e, hh), (*f, hh)])
        k.face([(*p, hh) for p in inn]); o = k.obj("cover_glass", [cv], c, 60); o.parent = s.hinge; o.visible_shadow = False
        edge = s.M.plain("cover_edge", (.42, .50, .47), .18, 0., 0., coat=.5); C = []
        for ring, zz in ((out, -.004), (out, hh - r), (inn, hh)): C.append([(*p, zz) for p in ring] + [(*ring[0], zz)])
        C += [[(*out[i], -.004), (*out[i], hh - r), (*inn[i], hh)] for i in range(6)]
        for j, q in enumerate(C): e = take(s3d.wire(f"cover_edge{j}", q, .0017), c, edge, s.hinge)
        for sx in (-1, 1): e = take(s3d.cylinder("hinge_barrel", .010, .038), c, s.bright, s.hinge); e.rotation_euler = (0, math.pi / 2, 0); e.location = (sx * .045 - .019, .001, -.002)
        for sx in (-1, 1): boxes("hinge_leaf", [(B.x + sx * .045 - .018, B.x + sx * .045 + .018, B.y + .086, B.y + .104, B.z + .0240, B.z + .0282)], [s.bright], c, .0008)
        t = take(s3d.fillet(s3d.extrude("cover_lip", s3d.rect(.034, .010, r=.003), .006), .0015, edges="top"), c, s.bright, s.hinge); t.location = (0, -d - .004, .000); s.cv = 0.
        # the order, a sheet with a slight curl
        k = kit.Mesh(); n = 14; W, H = .210, .297; an = math.radians(5); zf = lambda u, v: .0006 + .010 * max(0, u - .72) ** 2 * 6 * (1 - v) ** 2 + .004 * max(0, .16 - u) ** 1.5 * 8 * v; rt = lambda u, v: (PAPER.x + ((u - .5) * W) * math.cos(an) - ((v - .5) * H) * math.sin(an), PAPER.y + ((u - .5) * W) * math.sin(an) + ((v - .5) * H) * math.cos(an), PAPER.z + zf(u, v)); s._rt = rt
        for i in range(n):
            for j in range(n): q = [(i / n, j / n), ((i + 1) / n, j / n), ((i + 1) / n, (j + 1) / n), (i / n, (j + 1) / n)]; k.face([rt(*p) for p in q], 0, q)
        o = k.obj("order", [s.M.picture("order", "order.png")], c, 180); o.modifiers.new("t", "SOLIDIFY").thickness = -.00025
        pt = [(.0, .10), (.03, .55), (.07, .95), (.10, .30), (.13, .0), (.18, .70), (.22, .98), (.25, .42), (.30, .22), (.35, .50), (.40, .24), (.45, .46), (.50, .26), (.55, .48), (.60, .28), (.66, .44), (.72, .20), (.79, .52), (.86, .34), (1.0, .60)]; s.sig = [(.135 + .49 * u, .118 + .052 * v) for u, v in pt]; cu = bpy.data.curves.new("signature", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .00042; cu.bevel_resolution = 2; sp = cu.splines.new("NURBS"); sp.points.add(len(s.sig) - 1); sp.use_endpoint_u = True; sp.order_u = 3; sp.resolution_u = 10
        for q, (u, v) in zip(sp.points, s.sig): x_, y_, z_ = rt(u, v); q.co = (x_, y_, z_ + .0004, 1)
        cu.materials.append(s.M.plain("ink", (.010, .014, .030), .35)); o = bpy.data.objects.new("signature", cu); c.objects.link(o); s.sigc = cu
        if not screens: return
        for i, (sx, sy, w, h, tilt, yaw) in enumerate(((-.66, .18, .52, .325, 16, 16), (-.02, .26, .52, .325, 16, 0))):
            e = bpy.data.objects.new("screen_root", None); c.objects.link(e); e.location = (x + sx, y + sy, T + .075 + h / 2); e.rotation_euler = (math.radians(90 - tilt), 0, math.radians(yaw)); o = take(s3d.fillet(s3d.extrude("screen_body", s3d.rect(w + .016, h + .016, r=.010), .011), .003, edges="all"), c, s.black, e); o.location = (0, 0, -.0125); k = kit.Mesh(); k.face([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], 0, [(0, 0), (1, 0), (1, 1), (0, 1)]); o = k.obj("screen", [s.M.picture(f"screen{i}", f"screen{i}.png", "data", 1.5)], c); o.parent = e
            f = take(s3d.fillet(s3d.extrude("screen_foot", s3d.rect(.19, .13, r=.02), .007), .002, edges="top"), c, s.steel); f.location = (x + sx, y + sy + .045, T); f.rotation_euler.z = math.radians(yaw); f = take(s3d.wire("screen_neck", [(0, .055, .004), (0, .055, .10), (0, .004, .19)], .020, fillet=.03), c, s.steel); f.location = (x + sx, y + sy, T); f.rotation_euler.z = math.radians(yaw)
        l = _area(c, "data", (x - .45, y + .10, T + .27), (x - .15, y - .9, 1.55), .5, False, .3); l.data.color = (.86, 1., .95); s.lights["data"] = l
    def pulse(s, level=1., turn=75):
        """Breathing ring round the red button."""
        s.ring.color = (1., .10, .05, 1.); s.ring.driver_remove("color"); s.ring.driver_add("color", 3).driver.expression = f"{level}*(.42+.34*sin(frame*{2 * math.pi / turn:.5f}))"; return s
    def cover(s, frame, deg, ease=18):
        for f, a in ((frame, s.cv), (frame + ease, deg)): s.hinge.rotation_euler.x = -math.radians(a); s.hinge.keyframe_insert("rotation_euler", index=0, frame=f)
        s.cv = deg; return s
    def button(s, frame, depth=.008, ease=4):
        s.btn.keyframe_insert("location", index=2, frame=frame); s.btn.location.z = s.btn0 - depth; s.btn.keyframe_insert("location", index=2, frame=frame + ease); return s
    def sign(s, first, last):
        for f, v in ((first, 0.), (last, 1.)): s.sigc.bevel_factor_end = v; s.sigc.keyframe_insert("bevel_factor_end", frame=f)
        for fc in _curves(s.sigc): [setattr(k, "interpolation", "LINEAR") for k in fc.keyframe_points]
        return s
    def sign_point(s, u):
        P = np.array([s._rt(*q) for q in s.sig]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); return V([float(np.interp(u * L[-1], L, P[:, i])) for i in range(3)])

    # -------------------------------------------------- glass corridor for the run
    def _corridor(s, end):
        c = s.c; ys = np.arange(-9.5, end + .4, -1.65); B = []; k = kit.Mesh(); a = .035
        for i, y in enumerate(ys):
            B += [(-1.45, -1.38, y - a, y + a, 0, 2.90), (1.38, 1.45, y - a, y + a, 0, 2.90), (-1.45, 1.45, y - a, y + a, 2.90, 2.98)]; m = kit.Mesh(); m.face([(-1.05, y - .022, 2.885), (-1.05, y + .022, 2.885), (1.05, y + .022, 2.885), (1.05, y - .022, 2.885)]); o = m.obj("corridor_strip", [s.lampm], c); o.color = (1., .80, .56, 1.6); l = None
            if i % 2 == 0: l = _area(c, "corridor", (0, y, 2.86), (0, y, 0), .10, False, 2.0); l.data.color = (1., .80, .56); l.data.energy = 26.
            s.lamps.append((o, l))
            if i: [k.face([(x, y0, .05), (x, y1, .05), (x, y1, 2.88), (x, y0, 2.88)]) for x in (-1.415, 1.415) for y0, y1 in ((y + a, ys[i - 1] - a),)]
        B += [(sx - .02, sx + .02, float(ys[-1]), -9.5, 0, .05) for sx in (-1.415, 1.415)]; boxes("corridor_frame", B, [s.steel], c, .004); o = k.obj("corridor_glass", [s.gl], c, merge=False); o.visible_shadow = False
    def corridor_out(s, first, step=8, order=None):
        for n, i in enumerate(order if order is not None else range(len(s.lamps) - 1, -1, -1)):
            o, l = s.lamps[i]; f = first + n * step; q = tuple(o.color)
            for df, k in ((0, 1.), (1, .55), (2, .75), (5, 0.)): o.color = (*q[:3], q[3] * k); o.keyframe_insert("color", frame=f + df); l and (setattr(l.data, "energy", 26. * k), l.data.keyframe_insert("energy", frame=f + df))
        return s

    # -------------------------------------------------- states
    def state(s, frame, name, ease=20):
        A = {k: (float(v[0]), tuple(v[1])) for k, v in STATES[name].items()}; todo = [(frame + ease, A)] if s.now is None or not ease else [(frame, s.now), (frame + ease, A)]; first = s.now is None
        for f, T in todo:
            for ch, (e, col) in T.items():
                if ch == "exp": continue
                if ch == "world": s.bg.inputs[0].default_value = (*col, 1); s.bg.inputs[1].default_value = e; first or [s.bg.inputs[i].keyframe_insert("default_value", frame=f) for i in (0, 1)]
                if ch in s.lights:
                    l = s.lights[ch].data
                    if ch != "data": l.energy = e; l.color = col
                    else: l.energy = e * 4
                    first or (l.keyframe_insert("energy", frame=f), l.keyframe_insert("color", frame=f))
                for t, lv, co in s.M.val.get(ch, ()): lv.outputs[0].default_value = e; co.outputs[0].default_value = (*col, 1); first or (lv.outputs[0].keyframe_insert("default_value", frame=f), co.outputs[0].keyframe_insert("default_value", frame=f))
        s.now = A; s.exposure = A["exp"][0]; return s

    # -------------------------------------------------- extras
    def breath(s, frame, xz, size=.16, stay=60, amount=1.):
        m = bpy.data.materials.get("breath")
        if not m:
            m, n = kit._start("breath"); m.surface_render_method = "BLENDED"; uv = n("ShaderNodeUVMap").outputs[0]; d = n("ShaderNodeVectorMath", props=dict(operation="DISTANCE"), i0=uv, i1=(.5, .5, 0)).outputs["Value"]; z = n("ShaderNodeTexNoise", Vector=uv, Scale=5., Detail=5.).outputs[0]; dr = n("ShaderNodeTexVoronoi", Vector=uv, Scale=130.).outputs[0]; a = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(n.math("ADD", d, n.math("MULTIPLY", n.math("SUBTRACT", z, .5), .22)), .46, .10), n.math("ADD", .72, n.math("MULTIPLY", dr, .5))), n("ShaderNodeObjectInfo").outputs["Alpha"], True)
            n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=a, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeBsdfPrincipled", Base_Color=(.75, .78, .78, 1), Roughness=1.).outputs[0]).outputs[0])
        k = kit.Mesh(); k.face([(-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5)], 0, [(0, 0), (1, 0), (1, 1), (0, 1)]); o = k.obj("breath", [m], s.c); o.location = (xz[0], GLASS_IN - .002, xz[1]); o.parent = s.dr; o.matrix_parent_inverse.identity(); o.visible_shadow = False
        for f, a, q in ((frame, 0., .55), (frame + 9, .50, .95), (frame + 9 + stay * .3, .34, 1.), (frame + 9 + stay, 0., .8)): o.color = (1, 1, 1, a * amount); o.scale = (size * 1.25 * q, 1, size * q); o.keyframe_insert("color", frame=f); o.keyframe_insert("scale", frame=f)
        return o
    def air(s, density=.012, y=(-15., -2.2)): return fx.air(s.c, (-4.9, y[0], .02), (4.9, y[1], 5.9), density, color=(.90, .96, 1.), patchy=.4)


# ------------------------------------------------------------------ test pictures: run_blender.py blender/build_lab.py <view> ...
#  state, camera, target, lens, options
VIEWS = dict(
    wide=("day", (1.6, -24.5, 1.7), (-.3, -2, 2.2), 26, {}), wide_alarm=("alarm", (-3.6, -13.5, 1.5), (.4, -2, 1.7), 30, dict(shut=1, red=195)), wide_sealed=("sealed", (-3.6, -13.5, 1.5), (.4, -2, 1.7), 30, dict(shut=1)), wide_dark=("dark", (-3.6, -13.5, 1.5), (.4, -2, 1.7), 30, dict(shut=1)), wide_morning=("morning", (-3.6, -13.5, 1.5), (.4, -2, 1.7), 30, {}),
    chamber=("day", (-3.0, -7.6, 1.55), (.1, -1.6, 1.45), 35, dict(half=1)), bolts_open=("alarm", (.15, -3.35, 1.45), (.86, -2.0, 1.33), 50, dict(near=1)), bolts=("alarm", (.15, -3.35, 1.45), (.86, -2.0, 1.33), 50, dict(shut=1)), panel=("alarm", (.86, -2.72, 1.36), (1.14, -2.1, 1.25), 60, dict(shut=1, dof=.70)),
    console=("day", (-2.15, -8.6, 1.72), (-3.25, -6.95, .98), 40, {}), button=("sealed", (-2.50, -7.62, 1.23), (-2.80, -7.06, .985), 70, dict(dof=.68, key=(-3.6, -6.4, 1.75, 9))), cover=("day", (-2.42, -7.60, 1.26), (-2.78, -7.04, 1.0), 60, dict(cover=70, key=(-3.5, -7.6, 1.8, 9))), order=("day", (-3.22, -7.66, 1.42), (-3.33, -7.10, .952), 50, dict(key=(-3.9, -6.5, 1.9, 9))),
    corridor=("day", (.45, -8.4, 1.5), (0, -20, 1.35), 32, dict(corridor=1, out=7)), above=("morning", (-1.2, -10.2, 5.7), (-.9, -4.6, 0), 24, {}))
def hero():
    """The film's first frame: the door has just hit the post, Vance has both palms on the glass."""
    import shotlib, build_vance as VA
    kit.reset(); c = kit.collection("lab"); lab = Lab(c, "alarm"); lab.slam(10); lab.alarm(1, 60, 60, -20)
    VA_ = VA.vance(c, VANCE_MARK, 270, acts=[(1, "hit_glass")], glass=((0, GLASS_IN, 0), (0, -1, 0))); h = VA_.palm_at; [lab.breath(8, (float(h(q, 14)[0]), float(h(q, 14)[2]) + .03), .25, 200, .34) for q in "LR"]
    l = _area(c, "face", (-.75, -3.9, 1.9), (0, -1.6, 1.5), .7, False); l.data.energy = 16; l.data.color = (1., .93, .84); bpy.context.scene.frame_set(24)
    cm = kit.camera((-.42, -5.15, 1.40), (.30, -1.9, 1.425), 60); cm.data.dof.use_dof = True; cm.data.dof.focus_distance = 3.45; cm.data.dof.aperture_fstop = 2.8; mirror(); shotlib._eevee(); finish("alarm"); kit.render("hero_lab", 1920, 1080, 24, lab.exposure)
def speed():
    """Seconds a frame at 1080p, 12 samples: hall wide and close shot, with Vance and AETHER both in the scene. First frame of each is left out (shader build)."""
    import shotlib, time, build_vance as VA, build_aether as A
    kit.reset(); c = kit.collection("lab"); lab = Lab(c, "alarm"); lab.slam(10); lab.alarm(1, 60, 60, -20); VA.vance(c, VANCE_MARK, 270, acts=[(1, "hit_glass")], glass=((0, GLASS_IN, 0), (0, -1, 0))); A.AETHER(c, AETHER_MARK, 90); mirror(); shotlib._eevee(); finish("alarm"); sc = bpy.context.scene
    AE = [o for o in bpy.data.objects if o.name.lower().startswith("aether")]
    for tag, cam, tgt, lens, tr, ae in (("wide", (-3.6, -13.5, 1.5), (.4, -2, 1.7), 30, 1, 1), ("close", (-.42, -5.15, 1.40), (.30, -1.9, 1.425), 60, 1, 1), ("close, no traced reflections", (-.42, -5.15, 1.40), (.30, -1.9, 1.425), 60, 0, 1), ("close, no AETHER", (-.42, -5.15, 1.40), (.30, -1.9, 1.425), 60, 1, 0)):
        kit.camera(cam, tgt, lens); T = []; sc.eevee.use_raytracing = bool(tr)
        for o in AE: o.hide_render = not ae
        for f in (22, 23, 24, 25): t = time.time(); sc.frame_set(f); u = time.time(); kit.render("keys/lab_speed_" + tag.split(",")[0], 1920, 1080, 12, lab.exposure); T.append((u - t, time.time() - u))
        print("RENDER SPEED", tag, "pose %.1f s + render %.1f s" % tuple(min(x[i] for x in T[1:]) for i in (0, 1)))
def motion():
    """Small frames of every keyed function, to see that it moves."""
    import shotlib
    kit.reset(); c = kit.collection("lab"); lab = Lab(c, "day"); lab.state(12, "alarm", 6); lab.slam(14); lab.alarm(14, 60, 60, 200); lab.press(40); lab.panel(46, "cancelled"); lab.state(60, "sealed", 20); lab.release(90); sc = bpy.context.scene; mirror(); shotlib._eevee(); finish("alarm")
    kit.camera((-.9, -5.2, 1.5), (.25, -2, 1.3), 32)
    for f in (1, 8, 11, 13, 14, 17, 20, 26, 43, 56, 80, 100, 120, 150): sc.frame_set(f); print("RENDER f", f, "door", round(lab.dr.location.x, 3), "bolts", [round(b[0].location.x, 3) for b in lab.bolt[::2]], "red", round(lab.red.data.energy), "key", round(lab.keycap.location.y, 4)); kit.render(f"keys/lab_m{f:03d}", 480, 270, 8, lab.exposure)
    lab.cover(200, 105); lab.button(230); lab.sign(200, 240); kit.camera((-2.65, -7.95, 1.42), (-2.98, -7.08, .97), 42); lab.state(195, "day", 0)
    for f in (200, 209, 218, 226, 236): sc.frame_set(f); p = lab.sign_point(max(0, min(1, (f - 200) / 40))); print("RENDER f", f, "cover", round(math.degrees(lab.hinge.rotation_euler.x)), "button", round(lab.btn.location.z, 4), "pen", tuple(round(v, 3) for v in p)); kit.render(f"keys/lab_m{f:03d}", 480, 270, 8, lab.exposure)
def qa():
    """The repo's asset check (z-fighting, loose parts, normals, UVs, materials) on every group of the lab, then a spoiled copy that must fail."""
    sys.path.insert(0, os.path.normpath(os.path.join(kit.EP, "..", "..", "..", ".claude", "skills", "blender-asset-qa", "scripts"))); import qa_check
    kit.reset(); c = kit.collection("lab"); lab = Lab(c, "day"); all_ = [o.name for o in c.objects if o.type == "MESH"]; desk = [n for n in all_ if n.startswith(("desk", "btn", "SHUT", "text_SHUT", "cover", "hinge", "order", "screen"))]; hall = [n for n in all_ if n.startswith(("walls", "slots", "end_walls", "floor", "ceiling", "oculus", "louvre", "skirting"))]; room = [n for n in all_ if n not in desk + hall + ["shaft"]]
    def go(tag, names, eps=.001):
        bpy.context.view_layer.update(); q = qa_check.run(objects=names, profile="render", eps=eps, max_tris=600000); print("RENDER QA", tag, "PASS" if q["pass"] else "FAIL", len(names), "objects", len(q["errors"]), "errors", len(q["warnings"]), "warnings"); [print("   E", e[:160]) for e in q["errors"][:9]]; [print("   W", e[:160]) for e in q["warnings"] if "UV" not in e and "back-to-back" not in e and "unapplied" not in e and "duplicate" not in e][:5]
    m = bpy.data.objects["panel_body"].data; top = [p for p in m.polygons if p.normal.z > .99]; import collections; print("RENDER panel_body levels:", collections.Counter((round(p.center.z, 4)) for p in top).most_common(8)); print("RENDER panel_body faces up:", [(round(p.center.z, 4), round(p.area * 1e4, 1), len(p.vertices)) for p in sorted(top, key=lambda p: -p.area)[:6]])
    go("hall", hall); go("desk (eps 0.2 mm, small parts)", desk, .0002); go("chamber, door open", room); lab.shut(); go("chamber, door shut", room)
    o = bpy.data.objects["desk"]; o.location.z += .5; o.location.x += 3; go("SPOILED desk moved (must fail)", desk, .0002)
def _main(names):
    import shotlib
    for nm in names or list(VIEWS):
        if nm == "hero": hero(); continue
        if nm == "qa": qa(); continue
        if nm == "motion": motion(); continue
        if nm == "speed": speed(); continue
        st, cam, tgt, lens, o = VIEWS[nm]; kit.reset(); c = kit.collection("lab"); lab = Lab(c, st, corridor=bool(o.get("corridor")))
        if o.get("shut"): lab.shut()
        if o.get("half"): lab._door(.55)
        if o.get("near"): lab._door(.0)
        if o.get("red") is not None: lab.alarm(1, 40, 60, o["red"])
        if o.get("cover"): lab.cover(-20, o["cover"])
        if o.get("out"): lab.corridor_out(-60, 8, list(range(len(lab.lamps) - 1, len(lab.lamps) - 1 - o["out"] + 3, -1)))
        if o.get("key"): x, y, z, e = o["key"]; l = _area(c, "key", (x, y, z), tgt, .5, True); l.data.specular_factor = .5; l.data.energy = e; l.data.color = (1., .86, .66)
        cm = kit.camera(cam, tgt, lens); cm.data.clip_start = .03
        if o.get("dof"): cm.data.dof.use_dof = True; cm.data.dof.focus_distance = o["dof"]; cm.data.dof.aperture_fstop = 5.6
        mirror(); shotlib._eevee(); finish(st); bpy.context.scene.frame_set(1); big = "1080" in sys.argv; kit.render(f"keys/lab_{nm}" + ("_1080" if big else ""), *((1920, 1080) if big else (960, 540)), 12, lab.exposure)
if __name__ == "__main__": _main([a for a in sys.argv[sys.argv.index("--") + 1:] if a != "1080"])
