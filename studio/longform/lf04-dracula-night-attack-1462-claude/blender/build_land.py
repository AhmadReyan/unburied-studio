"""LF04 "land" sets: every open landscape of the film. 1 unit = 1 m, Z up. In every set the camera stands near the origin and looks towards +Y.

    import build_land as L
    s = L.fog_field(c, F)                  # builds ground, sky, light and air; returns a Set
    S.spawn(c, "janissary", "idle", (3, 20, s.ground(3, 20)))      # put people, riders, props in afterwards, any module
    exp = s.finish()                       # ALWAYS LAST: puts this set's air (haze, fog, mirage, night) on every material in the file
    cam_move([...]); return exp

Set:  .ground(x, y) -> z      .at = dict of named places (below)      .finish(shimmer=None) -> exposure      .air = the AIRS entry (edit before finish)
F = number of frames of the shot.

SETS (row)
  village(c, F, burnt=False)      s27 s30   60 x 60 m: wattle fence along y=0, gate at (0,0) (leaf = .at["leaf"], rotate Z to open), house "home", cart, 6 more cottages, haystack.
                                            burnt=True: same places, charred walls, bare rafters, clay ovens, ash, thin smoke; no cart, no animals.
  track(c, F, burnt=True)         s30 s27   hill path 14 m above the burnt valley, for the family and the cart looking back; burnt village far below at .at["village"]
  well(c, F)                      s29       dry well at (0,0) with sweep pole, trough, cracked earth. .at["bucket"] = object, move it in Z (-6 .. 1.1); the rope follows by itself
  plain(c, F, "noon"|"evening"|"dusk")  s28 s54 s55   bare plain, dust road along ROAD (a list of points), mountains far away. noon = white heat with mirage and shimmer
  feet(c, F)                      s23       camera 0.2-0.4 m high at (0,0); the road crosses from left to right at y = 2..7
  mountain_pass(c, F)             s23       160 m wide pass, wet road, melting snow, brook, spruces, nobody
  river(c, F, boats=80, flashes=(f1, f2))  s25   night Danube, near water at the origin, far bank at y = 430. Boats drift along +X at DRIFT m/s, oars lifted
  town(c, F, puff=frame)          s49       court town 230 m away, 170 m wide: earth bank, palisade, stone court wall, princely house, church; one gun puff on the wall
  fog_field(c, F, near=55, flowers=False)  s49 s51 s52 (s50 s53 backgrounds)   thousands of thin bare uprights that dissolve into fog. near = start of the far rows; layers=1 adds taller, darker rows from 25 m (s51), layers=.5 fainter ones from 44 m.
                                            flowers=True adds grass, flowers and the overgrown road for the ground-level view
  riverside(c, F)                 s58       camp on a green river bank, willows, reeds, mist on the water, real tents from build_camp, place for a line of people at .at["line"]
  family_camp(c, F, queue=True)   s58 s59   riverside() with the waiting families, the cart and an awning. .at["family"] = [(who, x, y, heading)], .at["cart"], .at["radu"] = (x, y, heading), .at["clear"] = open grass

PIECES (free to use anywhere)
  river_of_men(c, path, F, ground, cam, ...)   the army as an uneven river of men, riders and camels along any path; far men get cheaper meshes by distance from cam
  dust_over(c, host, F, cam, color, ...)       dust above such a river       field_dress()  dark leather boots + a tired "trudge" walk
  actor(c, kind, v, F, acts, loc, heading)     one person with several poses blended over time (poses: cast_poses())      FAMILY = variant of each member
  cottage(c, loc, rot, seed, burnt)  ~7 x 4.5 m, ridge 5 m      fence(c, pts, ground, burnt)     cart(c, loc, rot, loaded=True) -> Cart: .root, .drive(F, speed), 3.4 m long, 1.6 wide
  cow(c, loc, heading, act="stand"|"walk", F=, speed=.85, tone=)  grey steppe cow, 1.35 m at the withers; act="walk" travels       haystack(c, loc, r)
  boat(c, loc, heading, crew=9) -> root  9.6 x 2.3 m plain open boat      shields(c, x0, x1, y, F, first, ground) wooden shields that go up one after another
  saddle(c) -> object 0.55 m      saddled_men(c, spots, heading, F)  fallback, prefer build_cavalry carry_o       tree(c, kind, loc, scale)  "oak" "willow" "spruce"
  column(c, path, companies, F)  marching Ottoman column along any path   tufts(...) grass   flash(c, loc, frame) one gun flash

AIR: finish() replaces kit's flat haze in every material (soldiers, horses, ships, cast ...) by one shared node group: exponential haze + a low ground layer, coloured with the
sky behind the object, so things dissolve without an edge. No see-through cards are used for fog. fog_field shades everything by itself (no lamps), so there is nothing that could be grainy.
PLANTS: oak, willow, spruce, reeds, wild grass, camomile, cornflower, meadow sage. Nothing American. No red flowers in the field on purpose.
HISTORY: research/visuals.md 1.4-1.6. Boat type, village and town plans are INFERRED; the well is staging; the field is 17 x 7 stadia in Chalkokondyles, bare stakes only.
Preview: run_blender.py blender/build_land.py <view> [frame] [w h]     views: see VIEWS at the end
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math, random, time
import numpy as np
import bpy
from mathutils import Vector
import kit
import build_soldiers as S
import build_ships as B
import build_walls as W
PI = math.pi; R = math.radians
DRIFT = .9                                  # m/s, slow current
ROAD = [(-260, 420), (-120, 250), (-46, 130), (-16, 60), (-5, 24), (2, -8), (6, -30)]


# ================================================================== numbers
def vnoise(x, y, seed=0):
    x = np.asarray(x, float); y = np.asarray(y, float); i, j = np.floor(x), np.floor(y); u, v = x - i, y - j; u = u * u * u * (u * (u * 6 - 15) + 10); v = v * v * v * (v * (v * 6 - 15) + 10)
    def h(a, b): q = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453; return (q - np.floor(q)) * 2 - 1
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


def fbm(x, y, seed=0, o=4, g=.5):
    s = 0.; a = 1.; f = 1.
    for k in range(o): s = s + a * vnoise(np.asarray(x) * f + 17.3 * k, np.asarray(y) * f - 9.1 * k, seed + k); a *= g; f *= 2.03
    return s


def ridge(x, y, seed=0, o=5):
    s = 0.; a = 1.; f = 1.; w = 1.
    for k in range(o): n = 1 - np.abs(vnoise(np.asarray(x) * f + 5.7 * k, np.asarray(y) * f + 3.3 * k, seed + k)); n = n * n * w; w = np.clip(n * 1.6, 0, 1); s = s + a * n; a *= .5; f *= 2.07
    return s


def sm(x, a, b): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def near_path(x, y, P):
    """Distance to a polyline."""
    x, y = np.asarray(x, float), np.asarray(y, float); d = np.full(np.broadcast(x, y).shape, 1e9)
    for (ax, ay), (bx, by) in zip(P, P[1:]):
        ux, uy = bx - ax, by - ay; t = np.clip(((x - ax) * ux + (y - ay) * uy) / (ux * ux + uy * uy), 0, 1); d = np.minimum(d, np.hypot(x - ax - t * ux, y - ay - t * uy))
    return d


# ================================================================== air and sky
def _d(az, el): return (math.cos(R(el)) * math.cos(R(az)), math.cos(R(el)) * math.sin(R(az)), math.sin(R(el)))


# hor/mid/top: sky colours; rho: haze per metre; low, H: ground layer per metre and its height; wisp: unevenness 0..1; sun: (azimuth, elevation, strength, colour, softness);
# glow: brightness of the sky round the sun, gp: its tightness; cloud: 0..1; mirage 0..1
AIRS = {
    "morning":  dict(hor=(.52, .62, .66), mid=(.27, .43, .57), top=(.10, .23, .42), rho=1 / 2200, low=1 / 1100, H=6., wisp=.4, sun=(205, 25, 5.2, (1., .87, .68), 1.5), glow=(.10, .09, .06), gp=6, cloud=.6, sky=.70, exp=.12),
    "ash": dict(hor=(.30, .275, .26), mid=(.185, .18, .18), top=(.095, .10, .115), rho=1 / 520, low=1 / 420, H=9., wisp=.6, sun=(150, 24, 1.9, (1., .80, .60), 5), glow=(.20, .085, .02), gp=7, cloud=.8, sky=.95, exp=.42),
    "noon": dict(hor=(.80, .80, .74), mid=(.30, .47, .68), top=(.085, .21, .47), rho=1 / 3400, low=1 / 2600, H=4., wisp=.2, sun=(212, 60, 7.4, (1., .97, .90), .4), glow=(.10, .10, .08), gp=3, cloud=0., sky=.42, exp=-.12, mirage=.8, shimmer=.0008),
    "evening": dict(hor=(.80, .43, .16), mid=(.33, .22, .20), top=(.055, .085, .17), rho=1 / 2400, low=1 / 1500, H=5., wisp=.6, sun=(66, 9, 5.2, (1., .56, .20), 1.), glow=(.95, .42, .08), gp=12, cloud=.45, sky=.42, exp=.05),
    "dusk": dict(hor=(.36, .205, .125), mid=(.115, .118, .155), top=(.026, .042, .085), rho=1 / 2200, low=1 / 1400, H=4., wisp=.4, sun=(158, 12, 1.9, (1., .60, .42), 3), glow=(.24, .09, .03), gp=6, cloud=.7, sky=.75, exp=.55),
    "snow":     dict(hor=(.56, .64, .72), mid=(.32, .43, .56), top=(.16, .26, .42), rho=1 / 1500, low=1 / 2500, H=40., wisp=.5, sun=(18, 33, 3.6, (1., .95, .88), 1.), glow=(.12, .12, .11), gp=5, cloud=.8, sky=.85, exp=-.15),
    "night":    dict(hor=(.0250, .0360, .056), mid=(.0055, .0090, .0190), top=(.0012, .0022, .0060), rho=1 / 700, low=1 / 420, H=4., wisp=.5, sun=(74, 15, 2.3, (.46, .66, 1.), 2), glow=(0, 0, 0), gp=3, cloud=0., sky=1., exp=1.25),
    "townhaze": dict(hor=(.50, .585, .66), mid=(.36, .47, .59), top=(.17, .28, .44), rho=1 / 900, low=1 / 330, H=5., wisp=.8, sun=(188, 17, 3.6, (1., .88, .70), 2), glow=(.05, .05, .05), gp=4, cloud=.55, sky=.70, exp=.10),
    "fog":      dict(hor=(.575, .586, .588), mid=(.612, .622, .624), top=(.685, .695, .697), rho=1 / 145, low=1 / 900, H=2.5, wisp=.42, sun=None, glow=(.055, .052, .046), gsun=(97, 13), gp=22, cloud=0., sky=1., exp=.22, flat=True),
    "bank": dict(hor=(.64, .75, .74), mid=(.36, .52, .62), top=(.13, .29, .48), rho=1 / 1500, low=1 / 300, H=1.3, wisp=.8, sun=(150, 24, 4.4, (1., .88, .68), 2), glow=(.16, .13, .07), gp=6, cloud=.5, sky=.70, exp=.28),
}
_FLAT = [False]


def _clock(n, k):
    t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = f"frame/30*{k}"; return t.outputs[0]


def _mixc(n, f, a, b, blend="MIX"): return n.mix(f, a if isinstance(a, bpy.types.NodeSocket) else kit._rgba(a), b if isinstance(b, bpy.types.NodeSocket) else kit._rgba(b), blend)


def _sky(n, d, A):
    """Colour of the sky in direction d. The air uses the same nodes, so far things take exactly the colour of what stands behind them."""
    z = n("ShaderNodeSeparateXYZ", Vector=d).outputs[2]; z = n.math("MAXIMUM", z, 0.)
    up = lambda a, b: n("ShaderNodeMapRange", props={"interpolation_type": "SMOOTHSTEP"}, i0=z, i1=a, i2=b).outputs[0]
    c = _mixc(n, up(.0, .24), A["hor"], A["mid"]); c = _mixc(n, up(.12, .85), c, A["top"])
    if A["cloud"]:
        s = n("ShaderNodeSeparateXYZ", Vector=d); k = n.math("ADD", z, .16); v = n("ShaderNodeCombineXYZ", X=n.math("DIVIDE", s.outputs[0], k), Y=n.math("DIVIDE", s.outputs[1], k), Z=_clock(n, .004)).outputs[0]
        q = n("ShaderNodeTexNoise", Vector=v, Scale=.85, Detail=5., Roughness=.55, Distortion=.3).outputs[0]
        c = _mixc(n, n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(q, .44, .68), up(.02, .16)), A["cloud"]), c, [.55 * h + .45 * m + .10 * (h + m) for h, m in zip(A["hor"], A["mid"])])
    if A.get("flat"):                                         # fog: very broad, slow, soft unevenness; it also hides banding
        q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=n("ShaderNodeMapping", Vector=d, Scale=(2.2, 2.2, 7.)).outputs[0], i1=n("ShaderNodeCombineXYZ", X=_clock(n, .012)).outputs[0]).outputs[0], Scale=1., Detail=2.5, Roughness=.5).outputs[0]
        k = n("ShaderNodeMapRange", i0=q, i1=.3, i2=.7, i3=.93, i4=1.06).outputs[0]; c = _mixc(n, 1., c, n("ShaderNodeCombineXYZ", X=k, Y=k, Z=k).outputs[0], "MULTIPLY")
    sun = A.get("gsun") or (A["sun"] and A["sun"][:2])
    if sun and max(A["glow"]) > 0:
        g = n("ShaderNodeVectorMath", props={"operation": "DOT_PRODUCT"}, i0=d, i1=_d(*sun)).outputs["Value"]; g = n.math("POWER", n.math("MAXIMUM", g, 0.), A["gp"])
        c = _mixc(n, g, c, A["glow"], "ADD")
    return c


def _air_group(A):
    g = bpy.data.node_groups.new("AIR", "ShaderNodeTree"); g.interface.new_socket("Fac", in_out="OUTPUT", socket_type="NodeSocketFloat"); g.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    class T: node_tree = g
    n = kit._N(T); G = n("ShaderNodeNewGeometry"); P, I = G.outputs["Position"], G.outputs["Incoming"]; d = n("ShaderNodeCameraData").outputs["View Distance"]; M = n.math
    hp = n("ShaderNodeSeparateXYZ", Vector=P).outputs[2]; iz = n("ShaderNodeSeparateXYZ", Vector=I).outputs[2]; hp = M("MAXIMUM", hp, -1.); dz = M("MULTIPLY", iz, d)
    safe = M("MULTIPLY", M("MAXIMUM", M("ABSOLUTE", dz), .05), M("SUBTRACT", M("MULTIPLY", M("GREATER_THAN", dz, 0.), 2.), 1.)); H = A["H"]; ex = lambda h: M("EXPONENT", M("DIVIDE", M("MAXIMUM", h, -1.), -H))
    low = M("DIVIDE", M("MULTIPLY", M("SUBTRACT", ex(hp), ex(M("ADD", hp, safe))), H), safe)           # mean density of the ground layer along the ray
    q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=n("ShaderNodeMapping", Vector=P, Scale=(1 / 46, 1 / 46, 1 / 9)).outputs[0], i1=n("ShaderNodeCombineXYZ", X=_clock(n, -.016)).outputs[0]).outputs[0], Scale=1., Detail=2., Roughness=.5).outputs[0]
    k = n("ShaderNodeMapRange", i0=q, i1=.28, i2=.72, i3=1 - A["wisp"], i4=1 + A["wisp"]).outputs[0]; far = n("ShaderNodeMapRange", i0=d, i1=250., i2=700., i3=1., i4=0.).outputs[0]; k = M("ADD", 1., M("MULTIPLY", M("SUBTRACT", k, 1.), far))
    tau = M("MULTIPLY", M("MULTIPLY", d, M("ADD", A["rho"], M("MULTIPLY", low, A["low"]))), k); fac = M("SUBTRACT", 1., M("EXPONENT", M("MULTIPLY", tau, -1.)))
    c = _sky(n, n("ShaderNodeVectorMath", props={"operation": "SCALE"}, i0=I, Scale=-1.).outputs[0], A)
    if A.get("mirage"):                                        # far feet melt into a trembling strip of sky
        s = n("ShaderNodeSeparateXYZ", Vector=P); az = M("DIVIDE", s.outputs[0], M("MAXIMUM", d, 1.)); w = n("ShaderNodeTexNoise", Vector=n("ShaderNodeCombineXYZ", X=M("MULTIPLY", az, 60.), Y=_clock(n, 1.5)).outputs[0], Scale=1., Detail=2.).outputs[0]
        hh = M("ADD", .10, M("MULTIPLY", d, .0016)); e = M("EXPONENT", M("DIVIDE", M("MAXIMUM", hp, 0.), M("MULTIPLY", M("MULTIPLY", hh, M("ADD", .35, w)), -1.)))
        fac = M("MAXIMUM", fac, M("MULTIPLY", M("MULTIPLY", e, n("ShaderNodeMapRange", props={"interpolation_type": "SMOOTHSTEP"}, i0=d, i1=90., i2=330.).outputs[0]), A["mirage"]))
    o = n("NodeGroupOutput"); g.links.new(fac, o.inputs[0]); g.links.new(c, o.inputs[1]); return g


def _shimmer_group(k):
    """Hot air: sideways tremble of the vertices, growing with distance (k = radians)."""
    g = bpy.data.node_groups.new("SHIMMER", "ShaderNodeTree"); g.interface.new_socket("Vector", in_out="OUTPUT", socket_type="NodeSocketVector")
    class T: node_tree = g
    n = kit._N(T); P = n("ShaderNodeNewGeometry").outputs["Position"]; s = n("ShaderNodeSeparateXYZ", Vector=P); d = n("ShaderNodeVectorMath", props={"operation": "LENGTH"}, i0=P).outputs["Value"]
    q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", s.outputs[0], .25), Y=n.math("SUBTRACT", n.math("MULTIPLY", s.outputs[2], 1.7), _clock(n, 2.2)), Z=_clock(n, .5)).outputs[0], Scale=1., Detail=1.5)
    a = n.math("MULTIPLY", n.math("MAXIMUM", n.math("SUBTRACT", d, 35.), 0.), 2 * k); v = n("ShaderNodeVectorMath", props={"operation": "SUBTRACT"}, i0=q.outputs[1], i1=(.5, .5, .5)).outputs[0]
    v = n("ShaderNodeVectorMath", props={"operation": "MULTIPLY"}, i0=v, i1=(1.6, 0, .35)).outputs[0]; v = n("ShaderNodeVectorMath", props={"operation": "SCALE"}, i0=v, Scale=a).outputs[0]
    o = n("NodeGroupOutput"); g.links.new(v, o.inputs[0]); return g


def weather(A, shimmer=0.):
    """Give every opaque material in the file this air. Recognises kit-style haze (mix with an emission by view distance) and replaces it."""
    g = _air_group(A); sh = _shimmer_group(shimmer) if shimmer else None
    for m in bpy.data.materials:
        if not m.use_nodes or m.get("noair") or m.get("aired") or m.surface_render_method == "BLENDED": continue
        t = m.node_tree; out = next((x for x in t.nodes if x.type == "OUTPUT_MATERIAL" and x.inputs[0].is_linked), None)
        if not out: continue
        src = out.inputs[0].links[0].from_node; mix = None
        if src.type == "MIX_SHADER" and src.inputs[0].is_linked and src.inputs[2].is_linked and src.inputs[2].links[0].from_node.type == "EMISSION":
            stack, seen = [src.inputs[0].links[0].from_node], 0
            while stack and seen < 12:
                x = stack.pop(); seen += 1
                if x.type == "CAMERA": mix = src; break
                stack += [l.from_node for i in x.inputs for l in i.links]
        a = t.nodes.new("ShaderNodeGroup"); a.node_tree = g
        if mix: em = mix.inputs[2].links[0].from_node
        else:
            mix = t.nodes.new("ShaderNodeMixShader"); em = t.nodes.new("ShaderNodeEmission"); t.links.new(out.inputs[0].links[0].from_socket, mix.inputs[1]); t.links.new(em.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], out.inputs[0])
        t.links.new(a.outputs[0], mix.inputs[0]); t.links.new(a.outputs[1], em.inputs[0]); em.inputs[1].default_value = 1.; m["aired"] = 1
        if sh and not out.inputs["Displacement"].is_linked and m.name.startswith(("soldier", "SOL", "cav", "leaf", "bark", "range")):          # only upright far things tremble; displacing the ground is slow and invisible
            v = t.nodes.new("ShaderNodeGroup"); v.node_tree = sh; t.links.new(v.outputs[0], out.inputs["Displacement"]); m.displacement_method = "DISPLACEMENT"


class Set:
    def __init__(s, air, ground=None, **at):
        s.air = dict(AIRS[air]); s.ground = ground or (lambda x, y: 0.); s.at = at; s.sun = None; A = s.air; _FLAT[0] = bool(A.get("flat"))
        kit.HAZE = tuple(c / .75 for c in A["hor"]); kit.HAZE_DIST = 1 / A["rho"]
    def finish(s, shimmer=None):
        A = s.air; sc = bpy.context.scene; w = bpy.data.worlds.new("land_sky"); sc.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); n = kit._N(w)
        b = n("ShaderNodeBackground", Color=_sky(n, n("ShaderNodeTexCoord").outputs["Generated"], A), Strength=A["sky"]); n("ShaderNodeOutputWorld", Surface=b.outputs[0])
        if A["sky"] != 1.:                                     # the camera sees the true colour; `sky` only scales the light it gives
            lp = n("ShaderNodeLightPath").outputs["Is Camera Ray"]; w.node_tree.links.new(n("ShaderNodeMapRange", i0=lp, i3=A["sky"], i4=1.).outputs[0], b.inputs[1])
        if A["sun"]:
            az, el, st, col, soft = A["sun"]; l = bpy.data.lights.new("sun", "SUN"); l.energy = st; l.color = col; l.angle = R(soft); l.specular_factor = 0. if A is s.air and A["exp"] > 1. else 1.; s.sun = bpy.data.objects.new("sun", l); sc.collection.objects.link(s.sun); s.sun.rotation_euler = Vector(_d(az, el)).to_track_quat("Z", "Y").to_euler()
        weather(A, A.get("shimmer", 0.) if shimmer is None else shimmer); sc.render.dither_intensity = 1.5; return A["exp"]


# ================================================================== materials
def _out(m, n, col, rough=.95, height=None, bump=.4, dist=.05, normal=None):
    """Lit surface, or self-shaded (no lamp, no noise) in the fog field."""
    if _FLAT[0]:
        nz = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeNewGeometry").outputs["Normal"]).outputs[2]; k = n("ShaderNodeMapRange", i0=nz, i1=-1., i2=1., i3=.42, i4=.66).outputs[0] if normal is None else .60
        n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=col, Strength=k).outputs[0]); return m
    if normal is None: return kit._finish(m, n, col, rough, height, bump, dist)
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=col, Roughness=rough, Specular_IOR_Level=.1, Normal=normal).outputs[0]); return m


def _memo(name, fn):
    return bpy.data.materials.get(name) or fn(name)


def blades(name, lo, hi, up=.85):
    """Grass, leaves, straw: colour from the "tint" attribute; shaded mostly as if facing up, which keeps thin leaves soft and clean."""
    def mk(nm):
        m, n = kit._start(nm); t = n("ShaderNodeAttribute", props={"attribute_name": "tint"}).outputs["Fac"]; g = n("ShaderNodeNewGeometry").outputs["Normal"]
        v = n("ShaderNodeVectorMath", props={"operation": "NORMALIZE"}, i0=n("ShaderNodeMixRGB", i0=up, i1=g, i2=(0, 0, 1, 1)).outputs[0]).outputs[0]; return _out(m, n, _mixc(n, t, lo, hi), 1., normal=v)
    return _memo(name, mk)


def soil(name, cols, scale=.05, detail=1.6, mask=None, bump=.5, rough=1.):
    """cols: 2 or 3 colours mixed by broad and fine noise; attribute "wear" (0..1) blends to the last colour."""
    def mk(nm):
        m, n = kit._start(nm); P = n("ShaderNodeNewGeometry").outputs["Position"]; a = n("ShaderNodeTexNoise", Vector=P, Scale=scale, Detail=6., Roughness=.6).outputs[0]; b = n("ShaderNodeTexNoise", Vector=P, Scale=detail, Detail=5., Roughness=.65).outputs[0]
        w = n("ShaderNodeAttribute", props={"attribute_name": "wear"}).outputs["Fac"]; c = _mixc(n, n.ramp(n.math("ADD", n.math("MULTIPLY", a, .75), n.math("MULTIPLY", b, .25)), .36, .64), cols[0], cols[1])
        k = n.ramp(n.math("ADD", w, n.math("MULTIPLY", n.math("SUBTRACT", b, .5), .7)), .35, .65); c = _mixc(n, k, c, cols[-1]); q = n("ShaderNodeAttribute", props={"attribute_name": "char"}).outputs["Fac"]; q = n.ramp(n.math("ADD", q, n.math("MULTIPLY", n.math("SUBTRACT", b, .5), .9)), .35, .65); c = _mixc(n, q, c, _mixc(n, n.ramp(b, .3, .7), (.020, .017, .015), (.060, .050, .042))); c = _mixc(n, n.math("MULTIPLY", n.ramp(b, .62, .32), .45), c, (.45, .42, .38), "MULTIPLY"); return _out(m, n, c, rough, b, bump, .10)
    return _memo(name, mk)


def plainmat(name, col, rough=.9, vary=.25, scale=2., bump=.3):
    def mk(nm):
        m, n = kit._start(nm); a = n("ShaderNodeTexNoise", Vector=n("ShaderNodeTexCoord").outputs["Object"], Scale=scale, Detail=4.).outputs[0]; return _out(m, n, _mixc(n, n.ramp(a, .3, .7), [c * (1 - vary) for c in col], [c * (1 + vary) for c in col]), rough, a, bump, .03)
    return _memo(name, mk)


def strawmat(name, col, along=1.4, across=26.):
    """Thatch, hay, daub with straw: streaks follow the UVs (v up the slope)."""
    def mk(nm):
        m, n = kit._start(nm); u = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeUVMap").outputs[0]); v = n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", u.outputs[0], across), Y=n.math("MULTIPLY", u.outputs[1], along)).outputs[0]
        a = n("ShaderNodeTexNoise", Vector=v, Scale=1., Detail=4., Roughness=.7).outputs[0]; b = n("ShaderNodeTexNoise", Vector=n("ShaderNodeTexCoord").outputs["Object"], Scale=.8, Detail=4.).outputs[0]
        c = _mixc(n, n.ramp(a, .3, .7), [x * .38 for x in col], [x * 1.35 for x in col]); c = _mixc(n, n.math("MULTIPLY", n.ramp(b, .42, .7), .5), c, (.50, .55, .48), "MULTIPLY"); return _out(m, n, c, 1., a, .7, .05)
    return _memo(name, mk)


def glowmat(name, col, strength):
    def mk(nm): m, n = kit._start(nm); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=kit._rgba(col), Strength=strength).outputs[0]); m["noair"] = 1; return m
    return _memo(name, mk)


# ================================================================== meshes
def axis(lo, hi, near, fine, grow=1.09, big=40., at=0.):
    """Coordinates from lo to hi, `fine` apart within `near` of `at`, then growing."""
    out = [at]
    for s, end in ((1, hi), (-1, lo)):
        x, st = at, fine
        while (end - x) * s > 0:
            x += s * st
            if abs(x - at) > near: st = min(big, st * grow)
            out.append(x if (end - x) * s > 0 else end)
    return np.array(sorted(set(out)))


def sheet(c, name, fn, xs, ys, mat, wear=None):
    X, Y = np.meshgrid(xs, ys); Z = np.broadcast_to(fn(X, Y), X.shape); nx, ny = len(xs), len(ys); i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1)); a = (j * nx + i).ravel(); f = np.stack([a, a + 1, a + nx + 1, a + nx], 1).astype("i4")
    me = bpy.data.meshes.new(name); me.vertices.add(nx * ny); me.vertices.foreach_set("co", np.stack([X, Y, Z], -1).astype("f4").ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype="i4"))
    if wear is not None: me.attributes.new("wear", "FLOAT", "POINT").data.foreach_set("value", np.broadcast_to(wear(X, Y), X.shape).astype("f4").ravel())
    me.materials.append(mat); me.update(calc_edges=True); me.shade_smooth(); o = bpy.data.objects.new(name, me); c.objects.link(o); return o


def _wisp(r, n, h, spread, w):
    """Fine bent blades (3 triangles each), for grass close to the lens."""
    v, f = [], []
    for i in range(n):
        a = r.uniform(0, 6.28); q = spread * r.random() ** .6; x, y = q * math.cos(a), q * math.sin(a); b = r.uniform(0, 6.28); dx, dy = math.cos(b) * w / 2, math.sin(b) * w / 2; hh = h * r.uniform(.5, 1.15); l = hh * r.uniform(.12, .65); e = r.uniform(0, 6.28); k = len(v)
        X, Y = x + math.cos(e) * l * .32, y + math.sin(e) * l * .32; v += [(x - dx, y - dy, -.03), (x + dx, y + dy, -.03), (X + dx * .8, Y + dy * .8, hh * .62), (X - dx * .8, Y - dy * .8, hh * .62), (x + math.cos(e) * l, y + math.sin(e) * l, hh)]; f += [(k, k + 1, k + 2), (k, k + 2, k + 3), (k + 3, k + 2, k + 4)]
    return np.array(v), np.array(f)


def tufts(c, ground, spots, h=.4, mat=None, seed=1, blades_n=9, spread=.22, name="grass", tint=(.5, .22), kinds=7, fine=0.):
    """Grass clumps at spots [(x, y[, scale])], one mesh. fine = blade width in metres for thin bent blades (use .004-.006 within 5 m of the camera)."""
    r = random.Random(seed); T = [_wisp(r, blades_n, h, spread, fine) if fine else W.tpl_grass(r, blades_n, h, spread) for _ in range(kinds)]; X = W.Scatter(); spots = [tuple(p) + (1.,) * (3 - len(p)) for p in spots]
    if not spots: return None
    z = np.broadcast_to(ground(np.array([p[0] for p in spots]), np.array([p[1] for p in spots])), len(spots))
    for p, q in zip(spots, z): X.add(r.choice(T), (p[0], p[1], q), None, p[2] * r.uniform(.7, 1.3), min(1, max(0, r.gauss(*tint))))
    return X.obj(name, [mat or blades("grass_green", (.045, .075, .020), (.17, .19, .060))], c)


def spray(r, n, x, y0, y1, dens=1.6, keep=None):
    """n random spots in a wedge seen from the origin, denser near it: |x| < x at y1."""
    out = []
    while len(out) < n:
        y = y0 + (y1 - y0) * r.random() ** dens; q = r.uniform(-1, 1) * (x * (y + 3) / (y1 + 3) + 1.5)
        if keep is None or keep(q, y): out.append((q, y))
    return out


def _stick(M, a, b, r0, r1=None, mat=0, n=7, steps=1): B.pole(M, a, b, r0, r1, n=n, mat=mat, steps=steps)


_TREES = {}
def tree(c, kind, loc, scale=1., rot=None, seed=0, far=False):
    key = (kind, seed % 3, far); me = _TREES.get(key)
    try: me and me.name
    except ReferenceError: me = None
    if me is None:
        r = random.Random(hash(key[:2]) & 0xff if kind != "oak" else 11 + seed % 3); X = W.Scatter(); T = kit.Mesh(); k = .4 if far else 1.; big = 1.65 if far else 1.
        if kind == "spruce":
            _stick(T, (0, 0, -.4), (0, 0, 9), .16, .03); pts = []
            for i in range(int(1500 * k)):
                z = r.random() ** 1.25; a = r.uniform(0, 6.28); w = 2.1 * (1 - z) ** .85 * (.55 + .45 * abs(math.sin(z * 34))) * r.uniform(.45, 1.); pts.append(((w * math.cos(a), w * math.sin(a), .9 + 8.6 * z - .25 * w), (math.cos(a) * .5, math.sin(a) * .5, .9)))
            X.add(W.leaves(r, pts, .50 * big), (0, 0, 0), tint=.35); cols = ((.012, .026, .016), (.045, .075, .040))
        elif kind == "willow":
            H = 2.8; _stick(T, (0, 0, -.4), (.25, .1, H), .34, .22); pts = []
            for i in range(9): a = i * 2.4; e = (.25 + 1.9 * math.cos(a), .1 + 1.9 * math.sin(a), H + r.uniform(2., 3.4)); _stick(T, (.25, .1, H - .2), e, .13, .04)
            for i in range(int(150 * (k + .2))):                     # hanging strands
                a = r.uniform(0, 6.28); q = 3.3 * r.random() ** .5; top = H + 4.3 - .22 * q * q + r.uniform(-.5, .3); ln = r.uniform(1.4, 4.2) * (.45 + q / 5)
                for j in range(int(16 * k) + 4): s = j / (16 * k + 3); pts.append(((q * math.cos(a) * (1 + .12 * s), q * math.sin(a) * (1 + .12 * s), max(.9, top - ln * s)), (math.cos(a), math.sin(a), .5)))
            X.add(W.leaves(r, pts, .34 * big), (0, 0, 0), tint=.5); cols = ((.055, .085, .034), (.20, .24, .105))
        else:
            H = r.uniform(2.2, 2.9); _stick(T, (0, 0, -.5), (.1, 0, H), .34, .24); 
            for i in range(11):
                a = i * 2.4 + r.random(); q = r.uniform(.8, 3.1); p = Vector((q * math.cos(a), q * math.sin(a), H + r.uniform(1., 4.2) - q * .25)); _stick(T, (.1, 0, H - .2), p, .12, .04); Rr = r.uniform(1.1, 1.8); pts = []
                for _ in range(int(230 * k)): v = Vector([r.gauss(0, 1) for _ in range(3)]).normalized(); pts.append((p + Vector((v.x, v.y, v.z * .75)) * Rr * r.uniform(.6, 1.05), v + Vector((0, 0, .6))))
                X.add(W.leaves(r, pts, .42 * big), (0, 0, 0), tint=W.cl(r.gauss(.4 + .12 * (p.z - H - 2), .16)))
            cols = ((.020, .036, .012), (.095, .125, .036))
        l = X.obj(f"tree_{key}", [blades("leaf_" + kind, *cols, up=.45), plainmat("bark", (.075, .055, .040))], c); b = T.obj("t", [plainmat("bark", (.075, .055, .040))], c); import bmesh
        for p in b.data.polygons: p.material_index = 1
        bm = bmesh.new(); bm.from_mesh(l.data); bm.from_mesh(b.data); bm.to_mesh(l.data); bm.free(); bpy.data.objects.remove(b); me = l.data; bpy.data.objects.remove(l); _TREES[key] = me
    o = bpy.data.objects.new("tree_" + kind, me); o.location = loc; o.rotation_euler.z = seed * 1.7 if rot is None else rot; o.scale = (scale, scale, scale * (1 + .12 * math.sin(seed * 2.1))); c.objects.link(o); return o


def range_(c, y, x0, x1, h, seed, col=(.10, .12, .13), snow=None, depth=.5, name="range", z0=-3.):
    """A mountain or hill line at distance y; the air colours it."""
    xs = np.linspace(x0, x1, 220); ys = np.linspace(y, y + (x1 - x0) * depth, 40); L_ = (x1 - x0) / 7
    def fn(X, Y): t = (Y - y) / (ys[-1] - y); return h * (np.sin(PI * np.clip(t * 1.05, 0, 1)) ** .8) * (.42 + .24 * fbm(X / L_, Y / L_, seed + 5, 3) + .30 * (ridge(X / L_ * 1.6, Y / L_ * 1.6, seed, 5) - .6)) + z0
    m, n = kit._start(name + str(seed)); g = n("ShaderNodeNewGeometry"); z = n("ShaderNodeSeparateXYZ", Vector=g.outputs["Position"]).outputs[2]; a = n("ShaderNodeTexNoise", Vector=g.outputs["Position"], Scale=6 / h, Detail=6.).outputs[0]; k = _mixc(n, n.ramp(a, .3, .7), [v * .7 for v in col], [v * 1.3 for v in col])
    if snow: k = _mixc(n, n.ramp(n.math("ADD", n.math("DIVIDE", z, h), n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .7)), snow, snow + .14), k, (.62, .66, .72))
    return sheet(c, name, fn, xs, ys, _out(m, n, k, 1.))


# ================================================================== village pieces
def _mats_village(burnt):
    if burnt: return [plainmat("char", (.017, .015, .014), .85, .5, 5., .9), strawmat("ash_thatch", (.055, .050, .045)), plainmat("void", (.006, .005, .005)), plainmat("clay_b", (.17, .125, .09), .95, .35, 1.4), plainmat("ashy", (.17, .16, .15), 1., .3, 2.5)]
    return [plainmat("log", (.145, .100, .064), .9, .4, 4., .7), strawmat("thatch", (.30, .235, .125)), plainmat("void", (.006, .005, .005)), plainmat("daub", (.47, .40, .30), .97, .16, 1.3), plainmat("plankw", (.19, .135, .085), .85, .3, 6.)]


def cottage(c, loc, rot=0., seed=1, burnt=False, ground=None):
    """Log house with a clay-daubed front, porch posts (prispa) and a steep thatched hip roof. Front = -Y. INFERRED type."""
    r = random.Random(seed); M = kit.Mesh(); w, d, h = r.uniform(6.2, 8.2), r.uniform(4.2, 4.9), 2.05; X, Y = w / 2, d / 2; daub = r.random() < .7; dx = r.uniform(-.25, .1) * w; lr = .125
    for k in range(9):                                                # logs, crossed at the corners
        z = .05 + k * .232
        for (a, b) in (((-X, -Y), (X, -Y)), ((X, -Y), (X, Y)), ((X, Y), (-X, Y)), ((-X, Y), (-X, -Y))):
            a, b = Vector((*a, z)), Vector((*b, z)); t = (b - a).normalized(); a -= t * .28; b += t * .28; front = a.y < 0 and b.y < 0 and abs(t.x) > .5
            if burnt:
                if r.random() < .10 + k * .085: continue
                q = r.random(); b2 = a.lerp(b, r.uniform(.35, .9)) if q < .10 + k * .05 else b; b2 = b2 + Vector((0, 0, -r.uniform(0, .10 * k) if b2 is not b else 0)); segs = [(a, b2)]
            else: segs = [(a, b)]
            if front:                                                 # the doorway stays open
                segs2 = []
                for p, q in segs:
                    if k > 7: segs2.append((p, q)); continue
                    L0, L1 = Vector((dx - .5, -Y, z)), Vector((dx + .5, -Y, z)); segs2 += [(p, L0)] if q.x > L0.x else [(p, q)]
                    if q.x > L1.x: segs2.append((L1, q))
                segs = segs2
            for p, q in segs: _stick(M, p, q, lr * r.uniform(.9, 1.1), lr * r.uniform(.85, 1.), 0, 8, 1)
    M.box(-X, X, -Y, Y, -.6, .06, 3)                                   # clay sill
    M.face([(-X + .1, -Y + .16, 0), (-X + .1, Y - .16, 0), (-X + .1, Y - .16, 0.01 if burnt else h), (-X + .1, -Y + .16, 0.01 if burnt else h)], 2)
    if not burnt:
        M.box(-X + .02, X - .02, -Y + .02, Y - .02, 0, h, 2)
        if daub:                                                       # limewashed clay over the logs, rubbed off near the ground
            def panel(a, b, nrm):
                for i in range(12):
                    for j in range(4):
                        P = [Vector(a).lerp(Vector(b), (i + di) / 12) + Vector((0, 0, .12 + (h - .2) * (j + dj) / 4)) + Vector(nrm) * (.150 + .018 * math.sin((i + di) * 2.3 + (j + dj) * 1.7)) for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))]
                        cx = (P[0].x + P[1].x) / 2
                        if abs(nrm[1]) and nrm[1] < 0 and (abs(cx - dx) < .62 and j < 4): continue
                        M.face(P, 3)
            panel((-X, -Y, 0), (X, -Y, 0), (0, -1, 0)); panel((X, -Y, 0), (X, Y, 0), (1, 0, 0)); panel((-X, Y, 0), (-X, -Y, 0), (-1, 0, 0))
        for s in (-1, 1): B.beam(M, (dx + s * .54, -Y - .12, 0), (dx + s * .54, -Y - .12, 1.86), .12, .16, 4)
        B.beam(M, (dx - .64, -Y - .12, 1.90), (dx + .64, -Y - .12, 1.90), .14, .16, 4)
        for sx in (-.3, .32):
            x = sx * w
            if abs(x - dx) > 1.: B.beam(M, (x - .30, -Y - .17, 1.22), (x + .30, -Y - .17, 1.22), .05, .50, 2); [B.beam(M, (x - .36, -Y - .18, z), (x + .36, -Y - .18, z), .08, .07, 4) for z in (.95, 1.50)]; B.beam(M, (x + .36, -Y - .20, 1.22), (x + .72, -Y - .34, 1.22), .035, .50, 4)
        for i in range(5): x = -X + .1 + (w - .2) * i / 4; _stick(M, (x, -Y - 1.05, -.3), (x, -Y - 1.05, h + .02), .075, .065, 0, 8)
        B.beam(M, (-X - .1, -Y - 1.05, h + .04), (X + .1, -Y - 1.05, h + .04), .13, .13, 0); M.box(-X, X, -Y - 1.3, -Y, -.6, .16, 3)
        # thatch: courses, each a little proud of the one above
        ry = 3.05 + .25 * random.Random(seed + 99).random(); C_ = 6; m_ = 56; rows = []; X1, Y1, Y0 = X + .62, Y + .62, -Y - 1.55
        def ring(t, out):
            cx0, cx1 = -X1 + (X1 - w * .17) * t, X1 - (X1 - w * .17) * t; y0, y1 = Y0 + (.0 - Y0 - .06) * t, Y1 + (.06 - Y1) * t; z = 1.72 + ry * t ** .94; P = []
            per = [(cx0, y0), (cx1, y0), (cx1, y1), (cx0, y1)]; ls = [cx1 - cx0, y1 - y0, cx1 - cx0, y1 - y0]; tot = sum(ls)
            for i in range(m_):
                q = tot * i / m_; k = 0
                while q > ls[k]: q -= ls[k]; k += 1
                a, b = Vector(per[k]), Vector(per[(k + 1) % 4]); p = a.lerp(b, q / max(ls[k], 1e-6)); e = (p - Vector((0, .5 * (y0 + y1)))).normalized() * out; j = .06 * math.sin(i * 1.7 + t * 9 + seed) + .05 * math.sin(i * .63 + t * 4); P.append(Vector((p.x + e.x + j * .5, p.y + e.y + j * .5, z + j - .07 * math.sin(PI * i / m_ * 8) ** 2 * (1 - t))))
            return P
        for i in range(C_): rows += [ring(i / C_, .10), ring((i + 1) / C_ * .999, .0)]
        for a, b, v in zip(rows, rows[1:], range(99)):
            for i in range(m_): j = (i + 1) % m_; M.face([a[i], a[j], b[j], b[i]], 1, [(i * .5, v * .4), (i * .5 + .5, v * .4), (i * .5 + .5, v * .4 + .4), (i * .5, v * .4 + .4)])
        lo = rows[0]; M.face([p + Vector((0, 0, .03)) for p in reversed(lo)], 2); T = [lo[i].lerp(Vector((lo[i].x * .97, lo[i].y * .97, lo[i].z - .16)), 1) for i in range(m_)]
        for i in range(m_): j = (i + 1) % m_; M.face([T[i], T[j], lo[j], lo[i]], 1, [(i * .5, 0), (i * .5 + .5, 0), (i * .5 + .5, .2), (i * .5, .2)])
        zt = 1.72 + ry; B.sweep(M, [(-w * .19, 0, zt + .0), (0, .02, zt + .07), (w * .19, 0, zt)], B.circ(.17, 8), 1)
        for i in range(7): x = -w * .17 + i * w * .34 / 6; [_stick(M, (x + .1, 0, zt + .22), (x, s * .62, zt - .45), .035, .03, 0, 5) for s in (-1, 1)]
    else:
        ry = 3.05 + .25 * random.Random(seed + 99).random(); X1, Y1, Y0 = X + .62, Y + .62, -Y - 1.55; q_ = random.Random(seed + 7); zt = 1.72 + ry          # the old roof line still stands as black rafters with rags of thatch
        def edge(t, u):                                                # u 0..4 once round the eaves, t 0 eaves .. 1 ridge
            a, b = ((-1, -1), (1, -1), (1, 1), (-1, 1))[int(u) % 4], ((1, -1), (1, 1), (-1, 1), (-1, -1))[int(u) % 4]; k = u - int(u); sx, sy = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k; yy = Y0 if sy < 0 else Y1; return Vector((sx * (X1 + (w * .17 - X1) * t), abs(sy) * yy * (1 - t) + .06 * t * (1 if sy > 0 else -1), 1.72 + ry * t ** .94))
        B.sweep(M, [(-w * .17, 0, zt), (0, .03, zt - .10), (w * .17, 0, zt)], B.circ(.10, 7), 0); U = [i * .2 for i in range(20)]
        for i, u in enumerate(U):
            t = 1. if q_.random() < .66 or i % 5 == 0 else q_.uniform(.25, .7); _stick(M, edge(0, u), edge(t, u) + Vector((q_.gauss(0, .05), q_.gauss(0, .05), 0)), .065, .045, 0, 6)
        for sx in (-1, 1):
            for sy in (-1, 0, 1): _stick(M, (sx * X, sy * Y, -.3), (sx * X, sy * Y, 2.1), .11, .09, 0, 7)
        for t in (.30, .62):
            for i in range(20):
                if q_.random() < .55: _stick(M, edge(t, U[i]), edge(t, U[(i + 1) % 20]), .035, .03, 0, 5)
        for i in range(56):
            for j in range(8):
                u0, u1, t0, t1 = i / 14, (i + 1) / 14, j / 8, (j + 1) / 8
                if float(fbm(i * .17 + seed * 3.1, j * .33, seed, 3)) + .30 * (1 - t0) < .30: continue
                d0 = Vector((0, 0, .06)); e_ = lambda ii, jj: edge(min(1., max(0, jj / 8 + (.045 * math.sin(ii * 2.3 + jj * 1.7) if 0 < jj < 8 else 0))), min(3.9999, max(0, ii / 14 + .022 * math.sin(ii * 1.3 + jj * 2.9)))) + d0; M.face([e_(i, j), e_(i + 1, j), e_(i + 1, j + 1), e_(i, j + 1)], 1, [(i * .5, j * .4), (i * .5 + .5, j * .4), (i * .5 + .5, j * .4 + .4), (i * .5, j * .4 + .4)])
        for i in range(0):
            x = -X + .4 + (w - .8) * i / 5
            if r.random() < .62: t = r.uniform(.45, 1.02); a, b = Vector((x, -Y, 1.4 + .3 * r.random())), Vector((x + r.gauss(0, .25), .1, 4.3)); _stick(M, a, a.lerp(b, t), .07, .04, 0, 6)
            if r.random() < .45: t = r.uniform(.4, .95); a, b = Vector((x, Y, 1.4)), Vector((x + r.gauss(0, .3), 0, 4.2)); _stick(M, a, a.lerp(b, t), .07, .04, 0, 6)
        for i in range(16): a = r.uniform(0, 6.28); p = Vector((r.uniform(-X, X), r.uniform(-Y, Y), .2 + .5 * r.random())); _stick(M, p, p + Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, r.uniform(-.2, .9))), .07, .05, 0, 6)
        ox, oy = X * .35, .6                                            # the clay oven survives the fire
        M.lathe([(1.0, 0), (1.0, .55), (.88, .95), (.55, 1.28), (.30, 1.45), (.26, 2.9), (.33, 2.95), (.33, 3.15), (.0, 3.16)], 14, origin=(ox, oy, 0), mat=3); M.box(ox - .3, ox + .3, oy - 1.12, oy - .8, .25, .75, 2)
        m_ = 18; Q = [[(math.cos(j / m_ * 6.283) * X * q * 1.02, math.sin(j / m_ * 6.283) * Y * q * 1.02, .62 * (1 - q ** 2) + .10 * math.sin(j * 2.1 + q * 5)) for j in range(m_)] for q in (1.05, .8, .5, .2, .01)]
        for a, b in zip(Q, Q[1:]):
            for j in range(m_): M.face([a[j], a[(j + 1) % m_], b[(j + 1) % m_], b[j]], 4)
    o = M.obj(f"cottage_{seed}", _mats_village(burnt), c, smooth_angle=38); o.location = (loc[0], loc[1], loc[2] if len(loc) > 2 else (float(ground(*loc)) if ground else 0)); o.rotation_euler.z = rot
    if not burnt: _straw_fringe(c, o, X, Y, seed)
    return o


def _straw_fringe(c, house, X, Y, seed):
    r = random.Random(seed); X_ = W.Scatter(); T = [W.tpl_grass(r, 10, .42, .16) for _ in range(5)]; flip = np.diag([1, 1, -1.])
    for i in range(210):
        k = r.random(); q = r.uniform(-1, 1); p = (q * (X + .6), -Y - 1.5, 1.75) if k < .42 else ((X + .62) * r.choice((-1, 1)), -Y * 1.1 + (q + 1) * Y * 1.0, 1.75) if k < .8 else (q * (X + .6), Y + .55, 1.75); X_.add(r.choice(T), p, flip, r.uniform(.6, 1.1), W.cl(r.gauss(.45, .25)))
    o = X_.obj("straw", [blades("straw", (.085, .062, .032), (.33, .26, .14))], c); o.parent = house; return o


def fence(c, pts, ground=None, burnt=False, seed=1, h=1.15, name="fence"):
    """Woven wattle fence along pts [(x, y), ...]."""
    r = random.Random(seed); g = ground or (lambda x, y: 0.); M = kit.Mesh()
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); n = max(2, int((b - a).length / .55)); t = (b - a).normalized(); s = Vector((-t.y, t.x)); P = [a.lerp(b, i / n) for i in range(n + 1)]; Z = [float(g(p.x, p.y)) for p in P]; hs = [h * r.uniform(.95, 1.2) for _ in P]
        if burnt: hs = [q * (r.uniform(.15, .8) if r.random() < .75 else 1.) for q in hs]
        for p, z, q in zip(P, Z, hs): _stick(M, (p.x, p.y, z - .3), (p.x + r.gauss(0, .04), p.y + r.gauss(0, .04), z + q + .12), .036, .026, 0, 5)
        for k in range(int(h / .085) - 1):
            z0 = .06 + k * .085; run = []
            for i, (p, z) in enumerate(zip(P, Z)):
                ok = z0 < min(hs[i], hs[max(0, i - 1)]) and not (burnt and r.random() < .3)
                if ok: q = p + s * (.045 if (i + k) % 2 else -.045); run.append((q.x, q.y, z + z0 + r.gauss(0, .012)))
                if (not ok or i == n) and len(run) > 1: B.sweep(M, run, B.circ(.030, 5), 0); run = []
                elif not ok: run = []
    return M.obj(name, [plainmat("char", (.017, .015, .014), .85, .5, 5., .9) if burnt else plainmat("wattle", (.155, .115, .075), .95, .45, 7.)], c, smooth_angle=60)


def gate(c, loc, rot=0., w=3.0, burnt=False, open_=.0):
    """Two carved posts with a small shingled roof and one plank leaf. Returns (frame, leaf); leaf.rotation_euler.z opens it."""
    M = kit.Mesh(); r = random.Random(4); mt = _mats_village(burnt); X = w / 2 + .14
    for s in (-1, 1): B.beam(M, (s * X, 0, -.5), (s * X, 0, 2.75), .26, .26, 4 if not burnt else 0)
    if burnt:                                                          # the same gate: posts, beam and a few shingles left
        B.beam(M, (-X - .5, 0, 2.62), (X + .5, 0, 2.62), .17, .19, 0); B.beam(M, (-X - .8, 0, 3.10), (X * .25, 0, 3.12), .09, .08, 0)
        for s in (-1, 1): B.beam(M, (s * X, 0, 2.0), (s * (X - .55), 0, 2.55), .09, .11, 0)
        for s, js in ((-1, (0, 1, 2, 4, 5, 8)), (1, (0, 1, 3, 4))):
            for i in js: x = -X - .7 + i * (2 * X + 1.4) / 14; B.beam(M, (x, s * .60, 2.62), (x, 0, 3.08), (2 * X + 1.4) / 14 * .8, .03, 0)
        for i in (0, 1, 2, 5): x = -w / 2 + .2 + i * .27; B.beam(M, (x, .1 + .9 * i / 6, .02), (x, .1 + .9 * i / 6, (1.3, 1.1, .7, .4)[min(3, i)]), .2, .04, 0)
    if not burnt:
        B.beam(M, (-X - .5, 0, 2.62), (X + .5, 0, 2.62), .20, .22, 4)
        for s in (-1, 1): B.beam(M, (s * X, 0, 2.0), (s * (X - .55), 0, 2.55), .10, .12, 4)
        for s in (-1, 1):
            for i in range(15): x = -X - .7 + i * (2 * X + 1.4) / 14; B.beam(M, (x, s * .62, 2.66 + r.uniform(-.02, .02)), (x, 0, 3.12), (2 * X + 1.4) / 14 * .95, .035, 0)
        B.beam(M, (-X - .8, 0, 3.14), (X + .8, 0, 3.14), .10, .09, 0)
    f = M.obj("gate_frame", mt, c, smooth_angle=35); f.location = loc; f.rotation_euler.z = rot; L_ = None
    if not burnt:
        K = kit.Mesh()
        for i in range(11): x = .10 + i * (w - .1) / 11; B.beam(K, (x + .1, 0, .16), (x + .1, 0, 1.55 + .10 * math.sin(i * 1.9)), (w - .1) / 11 * .86, .045, 4)
        for z in (.45, 1.25): B.beam(K, (0, .05, z), (w, .05, z), .05, .13, 0)
        B.beam(K, (.05, .06, .45), (w - .1, .06, 1.25), .05, .12, 0); L_ = K.obj("gate_leaf", mt, c, smooth_angle=35); L_.parent = f; L_.location = (-w / 2, 0, 0); L_.rotation_euler.z = R(100) * open_
    return f, L_


def haystack(c, loc, r_=1.7, burnt=False, seed=0):
    M = kit.Mesh(); n = 22; prof = [(.90, -.1), (1.0, .5), (1.02, 1.0), (.90, 1.6), (.66, 2.3), (.36, 2.95), (.10, 3.4)]; rows = [[(q * r_ * (1 + .05 * math.sin(i * 2.3 + k + seed)) * math.cos(i / n * 6.283), q * r_ * (1 + .05 * math.sin(i * 1.7 + k)) * math.sin(i / n * 6.283), z * (.35 if burnt else 1)) for i in range(n)] for k, (q, z) in enumerate(prof)]
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        for i in range(n): j = (i + 1) % n; M.face([a[i], a[j], b[j], b[i]], 0, [(i * .5, k * .7), (i * .5 + .5, k * .7), (i * .5 + .5, k * .7 + .7), (i * .5, k * .7 + .7)])
    _stick(M, (0, 0, 0), (.05, 0, 4.0 if not burnt else 1.6), .05, .04, 1, 6); o = M.obj("haystack", [strawmat("ash_thatch", (.055, .050, .045)) if burnt else strawmat("hay", (.40, .31, .15), 2., 14.), plainmat("char", (.017, .015, .014)) if burnt else plainmat("log", (.145, .100, .064))], c, smooth_angle=60); o.location = loc; return o


def burning_hay(line=2.35):
    """Golden hay, black above `line` metres (ragged), a glowing creeping edge between."""
    col = (.50, .325, .105); m = strawmat("hay_burning", col, 2., 14.); t = m.node_tree; n = kit._N(m); p = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); P = n("ShaderNodeTexCoord").outputs["Object"]; M = n.math
    q = n("ShaderNodeTexNoise", Vector=P, Scale=1.7, Detail=5., Roughness=.65).outputs[0]; h = M("ADD", n("ShaderNodeSeparateXYZ", Vector=P).outputs[2], M("MULTIPLY", M("SUBTRACT", q, .5), 2.6))
    sock = p.inputs["Base Color"]; old = sock.links[0].from_socket; t.links.new(_mixc(n, n.ramp(M("DIVIDE", h, 4.), (line - .95) / 4, (line + .10) / 4), old, (.012, .010, .009)), sock)
    e = M("MULTIPLY", n.ramp(M("DIVIDE", h, 4.), (line - .10) / 4, line / 4), n.ramp(M("DIVIDE", h, 4.), (line + .20) / 4, (line + .02) / 4))
    k = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=P, W=_clock(n, 1.3), Scale=5., Detail=3.).outputs[0]
    p.inputs["Emission Color"].default_value = (1., .20, .025, 1); t.links.new(M("MULTIPLY", M("MULTIPLY", e, n.ramp(k, .48, .72)), 5.), p.inputs["Emission Strength"]); return m


def plume(c, loc, cam, w=9., h=14., color=(.030, .027, .026), lean=.16):
    """A column of smoke as ONE card: the noise climbs inside it, the foot is lit by the fire."""
    m = bpy.data.materials.new("plume"); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m); M = n.math
    s = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["UV"]); u, v = s.outputs[0], s.outputs[1]; T = _clock(n, .11); vt = M("SUBTRACT", v, T)
    a = n("ShaderNodeTexNoise", Vector=n("ShaderNodeCombineXYZ", X=M("MULTIPLY", u, 4.), Y=M("MULTIPLY", vt, 7.), Z=_clock(n, .10)).outputs[0], Scale=1., Detail=5., Roughness=.58, Distortion=.5).outputs[0]
    b = n("ShaderNodeTexNoise", Vector=n("ShaderNodeCombineXYZ", X=3.3, Y=M("MULTIPLY", vt, 3.2)).outputs[0], Scale=1., Detail=1.).outputs[0]
    x = M("SUBTRACT", M("SUBTRACT", u, M("ADD", .42, M("MULTIPLY", v, lean))), M("MULTIPLY", M("MULTIPLY", M("SUBTRACT", b, .5), .5), v)); wd = M("ADD", .075, M("MULTIPLY", v, .42)); d = M("ADD", M("DIVIDE", M("ABSOLUTE", x), wd), M("MULTIPLY", M("SUBTRACT", a, .5), 1.5))
    al = M("MULTIPLY", M("MULTIPLY", n.ramp(d, 1., .25), n.ramp(v, 1., .45)), n.ramp(v, 0., .05)); al = M("MULTIPLY", al, .90)
    col = _mixc(n, n.ramp(v, .13, .0), _mixc(n, n.ramp(a, .35, .70), color, [q * 2.6 for q in color]), (.26, .085, .022))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeEmission", Color=col, Strength=1.).outputs[0]).outputs[0])
    me = bpy.data.meshes.new("plume"); me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [], [(0, 1, 2, 3)]); me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m)
    o = bpy.data.objects.new("plume", me); c.objects.link(o); o.location = loc; o.rotation_euler.z = math.atan2(cam[1] - loc[1], cam[0] - loc[0]) + PI / 2; o.visible_shadow = False; return o


def sparks(c, F, loc, n=46, spread=.7, seed=3):
    """Small glowing flecks that rise, sway and go out."""
    r = random.Random(seed); m = glowmat("spark", (1., .30, .04), 5.); me = bpy.data.meshes.new("spark"); me.from_pydata([(-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5)], [], [(0, 1, 2, 3)]); me.materials.append(m)
    for i in range(n):
        o = bpy.data.objects.new("spark", me); c.objects.link(o); o.visible_shadow = False; f0 = r.randint(-34, F - 4); life = r.randint(26, 48); x, y = loc[0] + r.gauss(0, spread), loc[1] + r.gauss(0, .3); v = r.uniform(1.3, 2.6); k = r.uniform(.013, .028); a = r.uniform(0, 6.28); dx = r.uniform(-.1, .5)
        for f in range(max(1, f0), min(F, f0 + life) + 1):
            t = (f - f0) / 30; u = (f - f0) / life; o.location = (x + dx * t + .10 * math.sin(a + t * 7), y, loc[2] + v * t); q = k * max(.001, min(1., u * 8) * (1 - u) ** .5); o.scale = (q, q, q * 1.5); o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        o.hide_render = False
        if f0 > 1:
            o.scale = (.0001,) * 3; o.keyframe_insert("scale", frame=f0 - 1)


class Cart:
    def __init__(s, root, wheels, r): s.root, s.wheels, s.r = root, wheels, r
    def drive(s, F, speed=.8, first=1):
        """Rolls straight ahead (its own +X) from its present place."""
        d = Vector((math.cos(s.root.rotation_euler.z), math.sin(s.root.rotation_euler.z), 0)); p = s.root.location.copy()
        for f in (first, F):
            t = (f - first) / 30 * speed; s.root.location = p + d * t; s.root.keyframe_insert("location", frame=f)
            for w in s.wheels: w.rotation_euler.y = t / s.r; w.keyframe_insert("rotation_euler", index=1, frame=f)
        for o in [s.root] + s.wheels:
            for fc in B._fcurves(o.animation_data.action):
                for k in fc.keyframe_points: k.interpolation = "LINEAR"


def cart(c, loc, rot=0., loaded=True, seed=2):
    """Peasant wagon, 3.4 m bed, four spoked wheels (0.46 m radius), ladder sides, pole forwards (+X)."""
    r = random.Random(seed); M = kit.Mesh(); mt = [B.M_("timber"), B.M_("dark"), plainmat("sack", (.36, .29, .19), .95, .2, 4., .6), plainmat("blanket_r", (.20, .045, .030), .95, .3, 3.), plainmat("blanket_b", (.055, .075, .105), .95, .3, 3.), strawmat("basket", (.27, .19, .10), 14., 14.), strawmat("hay", (.40, .31, .15), 2., 14.), B.M_("iron")]
    z = .66
    for y in (-.42, 0, .42): B.beam(M, (-1.65, y, z), (1.65, y, z), .10, .10, 0)
    for i in range(12): x = -1.58 + i * .287; B.beam(M, (x, -.60, z + .08), (x, .60, z + .08), .24, .035, 0)
    for s_ in (-1, 1):
        for q, h in ((.62, .18), (.80, .58), (.90, .84)): B.pole(M, (-1.75, s_ * q, z + h), (1.75, s_ * q, z + h + .02), .035, .030, 6, 0)
        for i in range(9): x = -1.55 + i * .39; B.pole(M, (x, s_ * .60, z + .06), (x + .01, s_ * .92, z + .90), .024, .020, 5, 0)
    for x in (-1.08, 1.08): B.beam(M, (x, -.80, .47), (x, .80, .47), .13, .13, 1); B.beam(M, (x, -.45, .57), (x, .45, .57), .12, .12, 0)
    B.pole(M, (1.1, 0, .50), (3.9, 0, .72), .055, .040, 8, 0); B.beam(M, (3.55, -.62, .84), (3.55, .62, .84), .10, .10, 0)
    if loaded:
        for x, y, q, k in ((-1.25, -.25, .34, 2), (-1.15, .32, .33, 2), (-.62, -.02, .36, 2), (-1.05, .02, .30, 2)): B.blob(M, (x, y, z + (.38 if k and (x, y) != (-1.05, .02) else .82)), q, 12, 8, 2, (1.15, .85, .80))
        B.beam(M, (-.20, .05, z + .38), (.72, .05, z + .38), .62, .52, 1); [B.beam(M, (x, -.27, z + .38), (x, .37, z + .38), .05, .55, 7) for x in (.0, .52)]          # the chest
        for a, b, q, k in (((-.25, -.40, z + .78), (.75, -.30, z + .80), .17, 3), ((-.30, .10, z + .82), (.80, .18, z + .80), .19, 4), ((-.2, -.12, z + 1.08), (.62, -.06, z + 1.06), .15, 3)): B.pole(M, a, b, q, q * .95, 12, k, 3)
        for y in (-.32, .34): M.lathe([(.0, .0), (.22, .02), (.29, .40), (.26, .42), (.20, .10), (.0, .10)], 14, origin=(1.20, y, z + .12), mat=5)
        B.blob(M, (1.2, -.32, z + .5), .24, 9, 6, 6, (1, 1, .6)); B.blob(M, (1.2, .34, z + .48), .22, 9, 6, 2, (1, 1, .6)); [_stick(M, (-1.5 + i * .1, .80 - .1 * i, z + .3), (.5 + .1 * i, .86 - .1 * i, z + 1.15), .020, .018, 0, 5) for i in range(3)]
        M.lathe([(.0, 0), (.13, .0), (.17, .12), (.13, .26), (.08, .30), (.10, .34), (.07, .34)], 12, origin=(.95, -.02, z + .10), mat=7)
    root = B.root_empty(c, "cart", loc, 0., 1.); root.rotation_euler.z = rot; o = M.obj("cart_body", mt, c, smooth_angle=35); o.parent = root; K = kit.Mesh(); rad = .46; n = 24
    for i in range(n):                                                # rim: rectangular section
        a, b = 6.283 * i / n, 6.283 * (i + 1) / n; q = lambda t, rr, y: (rr * math.cos(t), y, rr * math.sin(t))
        for (r0, y0), (r1, y1), mm in (((rad, -.035), (rad, .035), 1), ((rad, .035), (rad - .075, .035), 0), ((rad - .075, .035), (rad - .075, -.035), 0), ((rad - .075, -.035), (rad, -.035), 0)): K.face([q(a, r0, y0), q(b, r0, y0), q(b, r1, y1), q(a, r1, y1)][::-1], mm)
    K.lathe([(0, -.13), (.055, -.13), (.085, -.05), (.085, .05), (.055, .13), (0, .13)], 12, axis="Y", mat=0)
    for i in range(10): a = 6.283 * i / 10; B.pole(K, (.06 * math.cos(a), 0, .06 * math.sin(a)), ((rad - .06) * math.cos(a), 0, (rad - .06) * math.sin(a)), .026, .020, 6, 0)
    w0 = K.obj("cart_wheel", [mt[0], mt[1]], c, smooth_angle=35); ws = [w0]
    for i, (x, y) in enumerate(((-1.08, -.88), (-1.08, .88), (1.08, -.88), (1.08, .88))):
        w = w0 if i == 0 else bpy.data.objects.new("cart_wheel", w0.data)
        if i: c.objects.link(w); ws.append(w)
        w.parent = root; w.location = (x, y, .47); w.rotation_euler.y = i
    for w in ws: w.rotation_mode = "XYZ"; w.rotation_euler.y = 0
    return Cart(root, ws, rad)


# ================================================================== the cow
_TRUNK = np.array([(-.84, 1.20, 1.00, .08), (-.78, 1.32, .86, .19), (-.58, 1.355, .72, .255), (-.28, 1.315, .60, .325), (.05, 1.30, .56, .345), (.36, 1.33, .575, .305), (.60, 1.355, .63, .235), (.76, 1.27, .70, .175), (.86, 1.13, .84, .09)])
def _cow_fig(ph, walk, tone):
    F = S.Fig(1.); V = S.V; col = np.array(tone); dark = .42; nod = (.035 * math.sin(2 * PI * ph * 2) if walk else .012 * math.sin(2 * PI * ph)); low = -.10 if walk else 0.
    m = 24; th = np.linspace(0, 2 * PI, m, endpoint=False); xs = np.linspace(-.84, .86, 24); sway = .012 * math.sin(2 * PI * ph) if walk else 0; T = np.array([[np.interp(x, _TRUNK[:, 0], _TRUNK[:, k]) for k in (1, 2, 3)] for x in xs]); G = []
    for x, (t, b, w) in zip(xs, T):
        c, s_ = np.cos(th), np.sin(th); bone = .02 * max(0, 1 - abs(x + .62) / .12) * (np.sin(th) > .5)          # hook bones
        G.append(np.stack([np.full(m, x), sway + (w + bone) * np.sign(c) * abs(c) ** .8 * (1 - .16 * s_), (t + b) / 2 + (t - b) / 2 * s_], 1))
    sh = 1 - .35 * np.clip(-np.sin(th), 0, 1); F.grid(np.array(G), col, caps=(True, True), shade=sh[None] * (1 - .32 * np.clip((xs - .45) / .4, 0, 1))[:, None])
    g0 = lambda x, z: V(x, sway, z)
    P0, P1 = V(1.20, 0, 1.40 + nod + low), V(1.60, 0, 1.00 + nod * 1.6 + low * 1.4); u = np.linspace(0, 1, 8)[:, None]; C = (1 - u) ** 2 * g0(.60, 1.06) + 2 * u * (1 - u) * g0(.90, 1.13) + u * u * (P0 + V(.02, 0, -.10)); D = np.gradient(C, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]
    F.loft(C, V(0, -1, 0), np.cross(D, V(0, -1, 0)), np.interp(u[:, 0], (0, .5, 1), (.175, .115, .095)), np.interp(u[:, 0], (0, .4, 1), (.30, .215, .150)), 16, col * .72)
    F.loft([g0(.78, .74), g0(.95, .82), g0(1.08, 1.0) + V(0, 0, low)], V(0, 1, 0), V(-.6, 0, .8), (.03, .03, .02), (.13, .12, .06), 8, col * .62)       # dewlap
    ax = S.unit(P1 - P0); up = V(-ax[2], 0, ax[0]); H = lambda t, y, h: P0 + (P1 - P0) * t + up * h + V(0, y, 0); t = np.array([-.08, .04, .2, .42, .65, .84, .97, 1.03])
    F.loft([H(a, 0, b) for a, b in zip(t, (0, -.005, -.02, -.02, -.012, -.006, -.006, -.01))], V(0, 1, 0), np.cross(ax, V(0, 1, 0)), (.055, .108, .118, .092, .074, .080, .070, .035), (.05, .100, .118, .100, .078, .074, .060, .03), 16, col, shade=np.interp(t, (0, .5, .8, .86, 1.), (.75, .62, .55, .16, .14))[:, None])
    for s_ in (1, -1):
        e = S.unit(V(-.25, s_, -.10)); F.loft([H(.08, .09 * s_, .02) + e * q for q in (0, .06, .14, .20)], S.unit(np.cross(e, V(0, 0, 1))), S.unit(np.cross(e, np.cross(e, V(0, 0, 1)))) * -1, (.022, .042, .038, .006), (.015, .018, .012, .004), 7, col * .6)
        F.tube([H(-.02, .070 * s_, .06), H(-.06, .20 * s_, .10), H(-.20, .33 * s_, .19), H(-.42, .37 * s_, .33), H(-.62, .33 * s_, .42)], (.036, .032, .025, .015, .004), 8, col=(.42, .37, .28), shade=np.array([1., 1., .8, .35, .12])[:, None]); F.ball(H(.27, .100 * s_, .03), np.eye(3), (.020, .016, .018), 7, 5, col=(.01, .008, .006)); F.ball(H(.93, .045 * s_, .045), np.eye(3), (.016, .014, .012), 6, 4, col=(.02, .015, .014))
    v, n_, duty = .85, 38, .66
    for i, (x, y, fore, on) in enumerate(((-.60, .16, 0, 0.), (-.60, -.16, 0, .5), (.52, .13, 1, .23), (.52, -.13, 1, .73))):
        if walk:
            q = (ph - on) % 1.; st = v * n_ / 30 * duty / 2
            if q < duty: dx, z = st - 2 * st * q / duty, 0.
            else: w = (q - duty) / (1 - duty); dx, z = -st + 2 * st * S.ss(w), .13 * math.sin(PI * w) ** 1.2
        else: dx, z = (.10, -.08, .05, -.09)[i], 0.
        ho = V(x + dx, y * .95, z + .07); fet = ho + V(-.035, 0, .085)
        if fore: top = V(x + .03, y * 1.15 + sway, 1.0); l1, l2, pole = .44, .43, V(1, 0, 0); rr = [(0, .125), (.4, .092), (.8, .062), (1., .062), (1.2, .044), (1.7, .040), (2, .048)]
        else: top = V(x + .08, y * 1.10 + sway, 1.02); l1, l2, pole = .50, .47, V(-1, 0, .1); rr = [(0, .165), (.3, .145), (.7, .085), (.95, .060), (1.1, .060), (1.3, .044), (1.75, .041), (2, .050)]
        S.limb(F, top, S.ik(top, fet, l1, l2, pole), fet, 0, 2, 13, rr, 10, V(0, 1, 0), caps=(False, False), col=col * .86); F.loft([fet, ho + V(0, 0, .01), ho + V(.02, 0, -.068)], V(1, 0, 0), V(0, 1, 0), (.048, .058, .070), (.044, .050, .056), 9, (.045, .038, .032))
    a = 2 * PI * ph; F.tube([V(-.80, 0, 1.30), V(-.90, .01, 1.22), V(-.93, .03 * math.sin(a), .95), V(-.93, .06 * math.sin(a - .6), .68), V(-.92, .07 * math.sin(a - 1.), .50), V(-.92, .07 * math.sin(a - 1.2), .36)], (.040, .030, .020, .018, .040, .012), 7, col=col * .7, shade=np.array([1, 1, 1, .8, .3, .2])[:, None])
    F.ball(V(-.42, 0, .60), np.eye(3), (.17, .14, .12), 10, 7, col=(.30, .20, .165)); return F


def cow(c, loc, heading=270., act="stand", F=150, speed=.85, tone=(.25, .235, .21), phase=0., lead=True, first=1):
    """Grey steppe cow. act "walk" travels at `speed` along `heading`. lead: a rope halter on the head. Returns the object."""
    walk = act == "walk"; K = 16; o = S._static(_cow_fig(0., walk, tone), "cow", c, loc, heading); o.shape_key_add(name="b"); n = 38 * .85 / speed if walk else 120.
    for i in range(1, K): k = o.shape_key_add(name=f"p{i}"); k.data.foreach_set("co", np.concatenate(_cow_fig(i / K, walk, tone).v).astype("f4").ravel())
    A = o.data.shape_keys.key_blocks                                  # triangular blend from pose to pose (plain keys: drivers with abs() are blocked in a safe-mode render)
    for i in range(1, K):
        b = A[f"p{i}"]; b.value = 0.; j = math.floor(phase) - 1
        while True:
            t = first + ((i / K) - phase + j) * n; j += 1
            if t > F + n: break
            if t < first - n: continue
            for f, v in ((t - n / K, 0.), (t, 1.), (t + n / K, 0.)): b.value = v; b.keyframe_insert("value", frame=f)
    for fc in B._fcurves(o.data.shape_keys.animation_data.action):
        for k in fc.keyframe_points: k.interpolation = "LINEAR"
    if walk:
        h = R(heading)
        for f in (first, F): t = (f - first) / 30 * speed; o.location = (loc[0] + math.cos(h) * t, loc[1] + math.sin(h) * t, loc[2] if len(loc) > 2 else 0); o.keyframe_insert("location", frame=f)
        for fc in B._fcurves(o.animation_data.action):
            for k in fc.keyframe_points: k.interpolation = "LINEAR"
    return o


# ================================================================== people helpers
def trim(P, s):
    """The polyline P without its first s metres."""
    P = [Vector(p) for p in P]
    while len(P) > 2 and (P[1] - P[0]).length < s: s -= (P[1] - P[0]).length; P.pop(0)
    L_ = (P[1] - P[0]).length; return [tuple(P[0].lerp(P[1], min(.98, s / L_)))] + [tuple(p) for p in P[1:]]


def column(c, path, companies, F, ground=None, width=5., gap=9., seed=1, near=None, spacing=1.35, banners=True, start=0.):
    """Marching column: companies = [(kind, men), ...], last one first on the path. near(company index) -> lod. Runs off the end of the path.
    start = metres of path behind the last company (the tail stands there at frame 1)."""
    s = start; cols = max(1, int(width / .95)); out = []
    for i, (k, m) in enumerate(companies):
        L_ = math.ceil(m / cols) * spacing; p = trim(path, s); out.append(S.crowd(c, k, "march", p, m, seed=seed + i, ground=ground, width=width, spacing=spacing, lod=near(i) if near else 1, seconds=F / 30 + 1))
        if banners and i % 2 == 0: S.crowd(c, "ottoman_standard", "march", trim(path, s + L_ + 1.5), 2, seed=seed + 50 + i, ground=ground, width=2.4, lod=near(i) if near else 1, seconds=F / 30 + 1)
        s += L_ + gap
    return out


def _far(kind, act, lod, ratio):
    """Very light copies of the lod 1 poses, for thousands of men (lod 2: about 350 triangles, lod 3: about 110)."""
    S.supported(kind); tmp = kit.collection("decim")
    for v in range(S.KINDS[kind]):
        if (kind, v, act, lod) in S._lib: continue
        obs = []
        for o in S.bake(kind, v, act, 1): d = bpy.data.objects.new(o.name + f"_f{lod}", o.data); tmp.objects.link(d); m = d.modifiers.new("d", "DECIMATE"); m.ratio = ratio; obs.append(d)
        dg = bpy.context.evaluated_depsgraph_get(); S._lib[(kind, v, act, lod)] = [bpy.data.objects.new(d.name + "_", bpy.data.meshes.new_from_object(d.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)) for d in obs]
        for d in obs: bpy.data.objects.remove(d)
    bpy.data.collections.remove(tmp)


_dressed = []; _dressed_n = []
def field_dress():
    """Call once per file: soldiers wear dark leather boots that cannot be taken for bare skin, and a new clip "trudge" (march with bent head and heavy shoulders) exists for janissary, azap and standard."""
    if _dressed: return
    _dressed.append(1); look0, pose0, held0 = S.look, S.pose, S.held
    def look(kind, v):
        d = dict(look0(kind, v))
        if kind in ("janissary", "azap", "ottoman_standard", "gunner"): d["boot"] = ((.034, .020, .012), (.020, .014, .011), (.050, .012, .008))[v % 3]; d["tcol"] = tuple(np.minimum(np.array(d["tcol"]) * (.62 if kind == "azap" else .8), 1))
        return d
    def pose(kind, v, act, f):
        if act != "trudge": return pose0(kind, v, act, f)
        P = pose0(kind, v, "march", f); P["prot"] = P["prot"] + S.V(0, 3, 0); P["cro"] = P["cro"] * .55 + S.V(0, 8, 0); P["hro"] = P["hro"] + S.V(6 * (v - 1), 17, 3 * (v - 1)); return P
    S.look, S.pose, S.held = look, pose, lambda kind, v, act: held0(kind, v, "march" if act == "trudge" else act)
    S.FRAMES["trudge"], S.SPEED["trudge"] = S.FRAMES["march"], S.SPEED["march"]; S.ACTIONS = tuple(S.ACTIONS) + ("trudge", "amble")
    for k in ("janissary", "azap", "ottoman_standard"):
        if k in S.ONLY: S.ONLY[k] = tuple(S.ONLY[k]) + ("trudge",)
    S.KINDS["camel"] = 3; S.ONLY["camel"] = ("amble",); S.FRAMES["amble"], S.SPEED["amble"] = 72, S.SPEED["march"]; S.PALETTE["camel"] = [((1., 1., 1.), (1., 1., 1.))]


def _camels(lod=1):
    """build_camp's standing pack camel, given a pacing walk (both legs of a side together): 24 poses, each held for 3 frames of 72."""
    if ("camel", 0, "amble", lod) in S._lib: return
    import build_camp as K
    for v in range(3):
        me = K.camel("standing", v, .45); co = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); x, y, z = co.T; leg = sm(z, 1.18, .9) * (np.abs(y) > .05) * (np.abs(np.abs(x) - .5) < .30); out = []
        for i in range(24):
            q = co.copy(); st = S.SPEED["march"] * 72 / 30 * .31
            for s_, x0, on in ((1, -.5, .0), (1, .5, .14), (-1, -.5, .5), (-1, .5, .64)):
                m = leg * (np.sign(y) == s_) * (np.abs(x - x0) < .32); p = (i / 24 + on) % 1.; dx, up = (st * (1 - 2 * p / .62), 0.) if p < .62 else (st * (-1 + 2 * S.ss((p - .62) / .38)), .22 * math.sin(PI * (p - .62) / .38)); k = np.clip((1.12 - z) / 1.12, 0, 1); q[:, 0] += m * dx * k; q[:, 2] += m * up * k; q[:, 0] += m * up * .6 * np.sin(PI * k)
            neck = sm(x, .75, 1.25); q[:, 2] += .05 * math.sin(4 * PI * i / 24) * neck; q[:, 0] += .05 * math.cos(4 * PI * i / 24) * neck; q[:, 1] += .035 * math.sin(2 * PI * i / 24) * sm(z, .9, 1.6); w = me.copy(); w.vertices.foreach_set("co", q.astype("f4").ravel()); w.update(); o = bpy.data.objects.new(f"camel_amble_{v}_{i:02d}", w); out += [o]
        S._lib[("camel", v, "amble", lod)] = [out[f // 3] if f % 3 == 0 else bpy.data.objects.new(f"camel_amble_{v}_{f // 3:02d}_{f % 3}", out[f // 3].data) for f in range(72)]


def river_of_men(c, path, F, ground, cam, head=None, tail=0., width=6., dens=.62, seed=1, riders=.20, camels=.12, lods=(13., 42., 150.), tired=.35, standards=.5, skip=None, cavalry="led", grow=0.):
    """The army as a river of people along `path`, marching towards its end: uneven groups with gaps, frayed edges, foot, horsemen, pack camels, banners; nobody in files.
    head / tail = metres along the path between which people walk at frame 1 (head None = to the end). lods: distances from `cam` (x, y) where the figures get lighter. grow = extra width per metre of distance.
    Returns dict(n, groups, path, length). Dust: dust_over()."""
    field_dress(); import build_cavalry as H
    r = random.Random(seed); P = S._smooth([(p[0], p[1], 0.) for p in path]); A = np.array(P); seg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(A[:, :2], axis=0).T))]); Ln = float(seg[-1]); at = lambda s_: np.array([np.interp(s_, seg, A[:, k]) for k in (0, 1)])
    cu = bpy.data.curves.new("SOL_path", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("POLY"); sp.points.add(len(P) - 1); sp.points.foreach_set("co", [q for p in P for q in (*p, 1)]); po = bpy.data.objects.new("SOL_path", cu); po["length"] = Ln
    head = Ln if head is None else head; men, rd, groups = {}, [], []; s_ = tail; i = 0; lod_ = lambda s0, l: int(sum(math.dist(at(s0) + (0, 0), cam[:2]) > d for d in lods))
    while s_ < head - 3:
        kind = "horse" if r.random() < riders else "camel" if r.random() < camels else r.choice(("azap", "janissary", "mixed", "azap", "mixed")); ln = min(head - s_, r.uniform(14, 40) if kind not in ("horse", "camel") else r.uniform(14, 28)); w0 = width * r.uniform(.55, 1.15); off = r.uniform(-.9, .9); groups.append((s_, s_ + ln, kind)); s1 = s_ + ln
        dist = math.dist(at(s_ + ln / 2), cam[:2]); w0 *= 1 + grow * dist
        if kind == "horse":
            q = s_
            while q < s1:
                n = max(1, int(w0 / 2.3))
                for k in range(n):
                    if r.random() < .82: rd.append((q + r.uniform(-1., 1.), off + (k - (n - 1) / 2) * 2.3 + r.gauss(0, .3)))
                q += 4.4
        elif kind == "camel":
            q = s_
            while q < s1:
                for sd in (-1, 1): r.random() < .8 and men.setdefault(("camel", "amble", 1), []).append(dict(pos=(0, 0, 0), heading=0, s0=max(0, q + r.uniform(-.8, .8)), lat=off + sd * 1.7 + r.gauss(0, .2)))
                men.setdefault(("azap", "trudge", max(1, lod_(q, 0))), []).append(dict(pos=(0, 0, 0), heading=0, s0=q + 1.9, lat=off + .1)); q += 4.9
        else:
            grid = {}; want = int(ln * w0 * dens * max(.36, min(1., 170. / max(dist, 1.)))); tries = 0; k = 0
            while k < want and tries < want * 14:
                tries += 1; u = r.random(); q = s_ + ln * u; ww = w0 * (.62 + .38 * math.sin(PI * min(1, .12 + u))) * (1 + .25 * math.sin(q * .37 + i)); l = max(-1.25, min(1.25, r.gauss(0, .48))) * ww / 2 + off + .5 * math.sin(q * .11)
                a, b = int(q / .8), int(l / .7)
                if any(abs(q - x) < .82 and abs(l - y) < .60 for da in (-1, 0, 1) for db in (-1, 0, 1) for x, y in grid.get((a + da, b + db), ())): continue
                grid.setdefault((a, b), []).append((q, l)); k += 1; kd = kind if kind != "mixed" else r.choice(("azap", "azap", "janissary"))
                men.setdefault((kd, "trudge" if r.random() < tired else "march", lod_(q, l)), []).append(dict(pos=(0, 0, 0), heading=0, s0=q, lat=l))
            if r.random() < standards: [men.setdefault(("ottoman_standard", "march", min(2, max(1, lod_(q, 0)))), []).append(dict(pos=(0, 0, 0), heading=0, s0=q, lat=off + r.uniform(-1.4, 1.4))) for q in (s1 + .9, s1 + 1.8)[:r.randint(1, 2)]]
        s_ = s1 + (r.uniform(1.8, 4.) if r.random() < .6 else r.uniform(5., 11.)); i += 1
    if skip: men = {k: [m for m in v if not skip(m["s0"], m["lat"])] for k, v in men.items()}; rd = [q for q in rd if not skip(*q)]
    w = width * (1 + grow * 500) + 9; box = (A[:, 0].min() - w, A[:, 1].min() - w, A[:, 0].max() + w, A[:, 1].max() + w); go = S._ground_object(ground, box) if ground else None; tot = 0
    for j, ((k, a, l), m) in enumerate(sorted(men.items())):
        if not m: continue
        if k == "camel": _camels(l)
        elif l >= 2: _far(k, a, l, .17 if l == 2 else .055)
        S._emit(c, k, a, m, seed * 100 + j, 1, l, go, po, 0., True, name=f"host_{k}_{a}_{l}_{seed}", box=box); tot += len(m)
    if rd:
        rows = []
        for q, l in rd:
            v = r.choice(("o_lance", "o_lance", "o_sabre", "o_plain", "o_helm", "o_banner") if r.random() < .5 else ("o_lance", "o_plain", "o_helm")); m = H.one(v, coat=r.choice(H.SILK), horse=r.randrange(len(H.HORSES)), mirror=r.random() < .5, k=r.uniform(.98, 1.02), phase=r.randrange(H.GAITS[cavalry]["n"])); m.update(x=q, y=l, tone=r.uniform(.75, 1.15)); rows.append(m)
        H.ride(c, rows, F, path=[tuple(p[:2]) for p in P[:-1:2]] + [tuple(P[-1][:2])], acts=(cavalry,), ground=ground, lod=lambda m: min(2, lod_(m["x"], 0)), glow=0., name=f"horse_{seed}"); tot += len(rd)
    print("river_of_men", tot, "people", len(rd), "riders", {k: len(v) for k, v in men.items()}, flush=True); return dict(n=tot, groups=groups, at=at, length=Ln)


def dust_over(c, host, F, cam, color, density=.34, s=(0, None), every=30., size=11., glow=.9, near=24., seed=2, lift=1.6, drift=.7):
    """Dust hanging over the marching people: soft cards, never nearer than `near` m to the lens."""
    import shotlib as SL
    r = random.Random(seed); q = s[0]; out = []; end = s[1] or host["length"]
    while q < end:
        x, y = host["at"](q); d = math.dist((x, y), cam[:2])
        if d > near: k = size * r.uniform(.7, 1.3) * (1 + d / 260); out.append((x + r.uniform(-2, 2), y + r.uniform(-2, 2), (host["ground"](x, y) if "ground" in host else 0) + lift + k * .22, k, drift * r.uniform(.6, 1.3), density * r.uniform(.6, 1.2)))
        q += every * (1 + d / 240) * r.uniform(.7, 1.3)
    SL.smoke(c, out, cam, F, color, glow)
    for m in bpy.data.materials:                                  # far soft dust needs no fine noise: half the cost per pixel
        if m.name.startswith("smoke"): [setattr(x.inputs["Detail"], "default_value", 2.) for x in m.node_tree.nodes if x.type == "TEX_NOISE"]
    return out


FAMILY = dict(old=2, father=0, mother=1, grandmother=4, boy=5, girl=6, uncle=7, son=3)          # variants of build_cast's "villager": the same people in s27, s30, s58, s59
def cast_poses():
    """More body language on top of build_cast: slump, look_r, look_l, haul_up, tip, embrace, crouch_low."""
    import build_cast as C
    if "slump" in C.POSES: return C
    V_ = S.V
    def slump(P, c): C._breathe(P, c, .7); P["pel"] = P["pel"] + V_(-.01, 0, -.035); P["prot"] = P["prot"] + V_(0, 3, 0); P["cro"] = P["cro"] + V_(0, 15, 0); P["hro"] = P["hro"] + V_(0, 25, 0)
    def look_r(P, c): C._breathe(P, c, .4); P["cro"] = P["cro"] + V_(-14, 0, 0); P["hro"] = P["hro"] + V_(-46, 2, 0)
    def look_l(P, c): C._breathe(P, c, .4); P["cro"] = P["cro"] + V_(14, 0, 0); P["hro"] = P["hro"] + V_(46, 2, 0)
    def haul_up(P, c):
        a = c.f * 2 * PI / 34; s_ = math.sin(a); P.update(abs=1., pel=V_(-.03, .01 * s_, -.05), prot=V_(0, 11, 0), cro=V_(5 * s_, 25 + 3 * math.cos(a), 0), hro=V_(-4 * s_, 14, 0), fL=V_(.10, .15, 0), fR=V_(-.24, -.13, 0), pR=18., gL=C.GRIPS["fist"].copy(), gR=C.GRIPS["fist"].copy(), eL=V_(-.6, .8, -.1), eR=V_(-.6, -.8, -.1), hL=V_(.72, .035, 1.22 + .19 * s_), hR=V_(.72, -.035, 1.22 - .19 * s_))
    def tip(P, c): P.update(abs=1., pel=V_(0, 0, -.02), prot=V_(-10, 8, 0), cro=V_(-20, 15, 0), hro=V_(-12, 20, 0), fL=V_(.12, .14, 0), fR=V_(-.12, -.14, 0), hL=V_(.55, -.12, 1.30), hR=V_(.36, -.50, 1.16), eL=V_(-.3, .8, -.4), eR=V_(-.6, -.7, -.3), gL=C.GRIPS["clasp"].copy(), gR=C.GRIPS["clasp"].copy())
    def embrace(P, c): C._breathe(P, c, .5); P["prot"] = P["prot"] + V_(0, 5, 0); P["cro"] = P["cro"] + V_(0, 9, 0); P["hro"] = P["hro"] + V_(14, 13, 8); P.update(hL=V_(.36, .16, 1.24), hR=V_(.38, -.14, 1.12), eL=V_(-.3, .9, -.3), eR=V_(-.3, -.9, -.3), mL=1., mR=1., dL=V_(.4, -.9, .1), dR=V_(.4, .9, .1), nL=V_(-.9, -.4, 0), nR=V_(-.9, .4, 0), gL=C.GRIPS["flat"].copy(), gR=C.GRIPS["flat"].copy())
    def crouch_low(P, c): C.sit_ground(P, c); P["cro"] = P["cro"] + V_(0, 14, 0); P["hro"] = P["hro"] + V_(0, 10, 0)
    def speak(P, c):
        a = c.f * 2 * PI / 96; q = .5 - .5 * math.cos(a); C._breathe(P, c, .5); P["cro"] = P["cro"] + V_(0, 4, 0); P["hro"] = P["hro"] + V_(5 * math.sin(a), 4, 0)
        C._hands(P, c, hR=V_(.29 + .04 * q, -.50 - .04 * q, 1.08 + .05 * q), eR=V_(-.5, -.3, -.8), mR=.8, dR=V_(.70, -.70, .10), nR=V_(-.1, .25, .96), gR=C.GRIPS["flat"] * .65 + C.GRIPS["relax"] * .35, hL=V_(.05, .235, .770))
    def rest(P, c, look=0): C._breathe(P, c, .4); P["cro"] = P["cro"] + V_(look * 14, 0, 0); P["hro"] = P["hro"] + V_(look * 46, 2, 0); P.update(hL=V_(.05, .245, .77), eL=V_(-.7, .5, -.2))          # a soldier whose left hand hangs down
    def rest_l(P, c): rest(P, c, 1)
    new = dict(speak=speak, rest=rest, rest_l=rest_l, slump=slump, look_r=look_r, look_l=look_l, haul_up=haul_up, tip=tip, embrace=embrace, crouch_low=crouch_low); C.POSES.update(new); C.HANDSFREE = tuple(C.HANDSFREE) + ("haul_up", "tip", "embrace", "crouch_low"); return C


def actor(c, kind, v, F, acts, loc, heading=90, ground=None, lod=0, turn=None, name=None, phase=0, palette=None):
    """One person with a list of actions [(frame, pose or walk[, blend])]; walks move him along his heading, which `turn` [(frame, degrees)] changes smoothly. Returns (object, function frame -> (x, y, z, heading))."""
    C = cast_poses(); nm = name or f"act_{kind}{v}_{len(bpy.data.objects)}"; C.timeline(nm, F, acts); T = turn or [(1, heading)]; x, y = loc[:2]; tr = []; g = ground or (lambda x, y: loc[2] if len(loc) > 2 else 0.)
    k = C.FOLK[kind][v]["k"] if kind in C.FOLK else 1.; rel = [(a[0], a[1], a[2] if len(a) > 2 else 16) for a in acts]
    for f in range(1, F + 2):
        h = T[0][1]
        for (a, p), (b, q) in zip(T, T[1:]): h = p + (q - p) * S.ss((f - a) / max(1, b - a)) if f >= a else h
        sp = 0.
        for i, (a, n_, b) in enumerate(rel): w = 1. if i == 0 else S.ss((f - 1 - a) / max(1, b)); sp = sp * (1 - w) + (C.WALKS[n_][1] if n_ in C.WALKS else 0.) * w
        tr.append((x, y, float(g(x, y)), h)); x += math.cos(R(h)) * sp / 30; y += math.sin(R(h)) * sp / 30
    o = S.spawn(c, kind, nm, (0, 0, 0), 0, phase, v, v if kind in C.FOLK else len(_dressed_n) if palette is None else palette, travel=False, lod=lod); _dressed_n.append(1)
    for f, (x, y, z, h) in enumerate(tr, 1): o.location = (x, y, z); o.rotation_euler.z = R(h); o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", index=2, frame=f)
    return o, lambda f: tr[max(0, min(len(tr) - 1, int(f) - 1))]


def ox_cart(c, F, loc, heading, speed=.8, ground=None, move=True, loaded=True):
    """The family's cart behind two grey oxen under the yoke. Drives straight along `heading`; returns the Cart."""
    h = R(heading); z = float(ground(*loc[:2])) if ground else 0.; k = cart(c, (loc[0], loc[1], z + .02), h, loaded)
    for s_ in (-1, 1): x, y = loc[0] + math.cos(h) * 2.75 - math.sin(h) * .46 * s_, loc[1] + math.sin(h) * 2.75 + math.cos(h) * .46 * s_; cow(c, (x, y, float(ground(x, y)) if ground else 0.), heading, "walk" if move else "stand", F, speed, phase=.5 * (s_ > 0) + .1)
    if move: k.drive(F, speed)
    return k


def family_camp(c, F, queue=True):
    """s58 / s59, one place: the riverside camp with the family's cart and the waiting line. at["family"] = where the family stands [(name, x, y, heading)], at["cart"], at["radu"] = (x, y, heading) under the awning, at["clear"] = the free grass where people close round each other."""
    s = riverside(c, F); g = s.ground; q = lambda x, y: (x, y, float(g(x, y))); r = random.Random(5); C = cast_poses(); ct = cart(c, q(-6.2, 12.5), R(70)); s.at["cart"] = ct
    s.at.update(radu=(-3.2, 29.5, 262), clear=(3.2, 12.5), family=[("mother", -3.0, 13.2, 78), ("old", -3.9, 12.3, 70), ("girl", -2.45, 13.0, 84), ("boy", -3.5, 14.1, 60)])
    M = kit.Mesh(); ax, ay = -3.6, 31.4; z = float(g(ax, ay))                                      # plain awning of undyed cloth on four poles, a table without goods
    for x, y, h in ((-2.6, -1.7, 2.3), (2.6, -1.7, 2.3), (-2.6, 1.7, 2.7), (2.6, 1.7, 2.7)): _stick(M, (ax + x, ay + y, z - .3), (ax + x, ay + y, z + h), .05, .04, 1, 7)
    n = 10; Q = [[(ax - 2.9 + 5.8 * i / n, ay - 2.0 + 4.0 * j / 6, z + 2.3 + .4 * j / 6 - .22 * math.sin(PI * i / n) * math.sin(PI * j / 6)) for i in range(n + 1)] for j in range(7)]
    for a, b in zip(Q, Q[1:]):
        for i in range(n): M.face([a[i], a[i + 1], b[i + 1], b[i]], 0); M.face([(x, y, w - .02) for x, y, w in (b[i], b[i + 1], a[i + 1], a[i])], 0)
    M.obj("awning", [plainmat("canvas_a", (.46, .41, .31), .95, .14, 1.2, .35), B.M_("dark")], c, smooth_angle=40)
    if queue:
        for i, (v, x, y) in enumerate(((7, -.2, 16.4), (4, .5, 17.6), (0, .7, 19.0), (1, -.3, 20.6), (5, .2, 21.0), (3, .1, 22.6), (2, -.9, 24.2), (1, -1.5, 25.6))): S.spawn(c, "villager", ("wait", "still", "talk", "wait", "listen")[i % 5], q(x + r.gauss(0, .15), y), 104 + r.gauss(0, 14), r.randrange(90), v, v)
        for n_, x, y, h in s.at["family"]: S.spawn(c, "villager", "wait" if n_ != "girl" else "still", q(x, y), h, r.randrange(90), FAMILY[n_], FAMILY[n_])
    return s


def saddle(c, name="saddle"):
    """High wooden saddle with girth and a felt pad."""
    me = bpy.data.meshes.get("land_saddle")
    if not me:
        M = kit.Mesh(); mt = [plainmat("saddle_l", (.075, .033, .016), .6, .3, 9.), plainmat("felt", (.22, .19, .14), 1.), plainmat("saddle_c", (.13, .025, .018), .9)]; n = 10
        def arch(x, w, z, y): a = PI * (y / n); return (x, w * math.cos(a), z * math.sin(a) ** .8 - .10)
        xs = [(-.30, .21, .30), (-.25, .23, .20), (-.12, .235, .135), (.02, .22, .125), (.16, .20, .16), (.24, .16, .28), (.27, .12, .34)]
        for mm, k, dz in ((0, 1., .0), (1, 1.12, -.035)):
            for (a, b) in zip(xs, xs[1:]):
                for y in range(n): M.face([(q[0] * k, q[1], q[2] + dz) for q in (arch(a[0], a[1] * k, a[2], y), arch(b[0], b[1] * k, b[2], y), arch(b[0], b[1] * k, b[2], y + 1), arch(a[0], a[1] * k, a[2], y + 1))], mm)
        for s_ in (-1, 1): B.beam(M, (0, s_ * .23, -.08), (.03, s_ * .26, -.46), .055, .012, 0); M.lathe([(.055, -.012), (.07, 0), (.055, .012)], 10, axis="Y", origin=(.03, s_ * .26, -.53), mat=0)
        for i in range(8): B.beam(M, (-.18 + i * .03, .20, -.05 - i * .005), (-.18 + i * .03, .235, -.30 - .01 * (i % 3)), .02, .006, 2)
        o = M.obj("land_saddle", mt, c, smooth_angle=50); me = o.data; me.name = "land_saddle"; bpy.data.objects.remove(o)
    o = bpy.data.objects.new(name, me); c.objects.link(o); return o


def saddled_men(c, spots, heading, F, ground=None, kinds=("azap",), lod=0, seed=3, tired=.8):
    """FALLBACK only: build_cavalry's carry_o / carry_o2 riders (acts=("led",), horse=None) are better; see v_dusk. The arm does not hold the saddle here."""
    r = random.Random(seed); h = R(heading); g = ground or (lambda x, y: 0.); v = S.SPEED["march"]
    for i, (x, y) in enumerate(spots):
        ph = r.randrange(32); S.spawn(c, kinds[i % len(kinds)], "march", (x, y, float(g(x, y))), heading, phase=ph, variant=r.randrange(3), lod=lod, ground=ground); o = saddle(c); sx, sy = .02, -.235
        for f in range(1, F + 1, 4):
            d = (f - 1) / 30 * v; X, Y = x + math.cos(h) * d, y + math.sin(h) * d; b = .02 * math.sin((f + ph) / 16 * 2 * PI); o.location = (X + math.cos(h) * sx - math.sin(h) * sy, Y + math.sin(h) * sx + math.cos(h) * sy, float(g(X, Y)) + 1.52 + b); o.keyframe_insert("location", frame=f)
        o.rotation_euler = (R(-32), R(12), h)


# ================================================================== boats, shields, flash
def _boat_mesh(c):
    me = bpy.data.meshes.get("land_boat")
    if me: return me
    M = kit.Mesh(); L_ = 4.8; st = np.linspace(-1, 1, 19)
    def sec(t):
        w = 1.15 * (1 - abs(t) ** 3.4) ** .75 + .09; z1 = .74 + .42 * abs(t) ** 2.6; z0 = .02 + .40 * abs(t) ** 4.5; x = t * L_ * (1 + .02 * t); return x, [(-w, z1), (-w * .93, z0 + (z1 - z0) * .5), (-w * .70, z0 + .06), (-w * .35, z0), (w * .35, z0), (w * .70, z0 + .06), (w * .93, z0 + (z1 - z0) * .5), (w, z1)]
    S_ = [sec(t) for t in st]
    for (xa, a), (xb, b) in zip(S_, S_[1:]):
        g = 0.
        for j in range(7):
            q = math.dist(a[j], a[j + 1]); uv = [(xa, g), (xb, g), (xb, g + q), (xa, g + q)]; p = [(xa, *a[j]), (xb, *b[j]), (xb, *b[j + 1]), (xa, *a[j + 1])]; M.face(p[::-1], 0, uv[::-1]); k = .94; M.face([(x, y * k, z + .04) for x, y, z in p], 1, uv); g += q
    for s_ in (0, 7): B.sweep(M, [(x, a[s_][0], a[s_][1] + .02) for x, a in S_], B.rect(.09, .07), 2)
    for (x, a) in S_[2:-2:2]: B.sweep(M, [(x, y * .92, z + .05) for y, z in a], B.rect(.06, .06), 2)
    for x in (-3.0, -1.6, -.2, 1.2, 2.6): w = float(np.interp(x / L_, st, [a[7][0] for _, a in S_])); B.beam(M, (x, -w * .95, .50), (x, w * .95, .50), .24, .05, 2)
    for e in (0, -1): x, a = S_[e]; B.beam(M, (x, 0, a[3][1] - .02), (x * 1.02, 0, a[0][1] + .30), .13, .20, 2)
    for i, x in enumerate((-2.3, -.9, .5, 1.9)):                          # oars lifted clear of the water
        for s_ in (-1, 1): e = R(17 + 5 * math.sin(i * 2.1 + s_)); a = Vector((x, s_ * .55, .72)); d = Vector((-.10 * s_ * math.sin(i), s_ * math.cos(e), math.sin(e))).normalized(); B.pole(M, a, a + d * 3.1, .032, .026, 6, 2); B.beam(M, a + d * 3.0, a + d * 3.8, .17, .03, 2, (0, 0, 1))
    o = M.obj("land_boat", [B.M_("pitch"), B.M_("dark"), B.M_("dark")], c, smooth_angle=40); me = o.data; me.name = "land_boat"; bpy.data.objects.remove(o); return me


def _crews(c, n=9, kinds=(("janissary", 5), ("azap", 4))):
    """Four crews, hidden far below; boats carry linked copies. They sit low: the legs vanish in the hull."""
    out = []
    for v in range(4):
        r = random.Random(v); P = [(x + r.uniform(-.12, .12), s_ * r.uniform(.30, .48)) for x in (-2.65, -1.25, .15, 1.55, 2.9) for s_ in (-1, 1)]; r.shuffle(P); obs = []
        for k, m in kinds:
            q, P = P[:m], P[m:]; q and obs.append(S._emit(c, k, "idle", [dict(pos=(x, y, -.36), heading=r.gauss(0, 14)) for x, y in q], v * 7 + m, 1, 1, travel=False, name=f"crew_{k}_{v}"))
        for o in obs: o.location.z = -500
        out.append(obs)
    return out


def boat(c, loc, heading=0., crew=None, seed=0, name="boat"):
    """Plain open river boat, bow +X, waterline 0.27 m above its keel (put it at z = -0.27). crew: one entry of _crews(c)."""
    o = bpy.data.objects.new(name, _boat_mesh(c)); c.objects.link(o); o.location = (loc[0], loc[1], loc[2] if len(loc) > 2 else -.27); o.rotation_euler.z = R(heading)
    for q in crew or []: k = q.copy(); k.location = (0, 0, 0); k.parent = o; c.objects.link(k)
    return o


def shields(c, x0, x1, y, F, first=1, every=5, ground=None, up=True):
    """A line of tall wooden shields on the bank (S.mantlet), each swung up in 14 frames, one after another."""
    n = max(1, int((x1 - x0) / 2.6)); out = []
    for i in range(n):
        x = x0 + (i + .5) * (x1 - x0) / n; o = S.mantlet(c, (x, y + .3 * math.sin(i * 2.2), float(ground(x, y)) if ground else 0), 90); o.rotation_mode = "XYZ"; f0 = first + i * every + (i * 7) % 4
        if up:
            for f, a in ((f0, -84), (f0 + 10, 5), (f0 + 14, 0)): o.rotation_euler.x = R(a); o.keyframe_insert("rotation_euler", index=0, frame=f)
        out.append(o)
    return out


def _glowcard(name, col, strength, p=2.2):
    def mk(nm):
        m = bpy.data.materials.new(nm); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m); d = n("ShaderNodeVectorMath", props={"operation": "DISTANCE"}, i0=n("ShaderNodeTexCoord").outputs["UV"], i1=(.5, .5, 0)).outputs["Value"]
        a = n.math("POWER", n.ramp(d, .5, 0.), p); a = n.math("MULTIPLY", a, n("ShaderNodeObjectInfo").outputs["Alpha"]); e = n("ShaderNodeEmission", Color=kit._rgba(col), Strength=n.math("MULTIPLY", a, strength)); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent").outputs[0], i1=e.outputs[0]).outputs[0]); return m
    return _memo(name, mk)


def flash(c, loc, frame, size=16., power=1., cam=(0, 0, 3), water_z=None, smoke_=True, F=None):
    """One gun shot far away: a jagged tongue of fire for 2-3 frames, gone at once; then its smoke, lit from inside while the fire lasts and grey afterwards. size = width of the tongue in metres.
    water_z: height of the river surface between gun and lens; gives a broken streak of light on it."""
    import shotlib as SL
    L_ = Vector(loc); face = (Vector(cam) - L_).to_track_quat("Z", "Y").to_euler(); r = random.Random(int(loc[0] * 7) + frame); side = r.choice((-1, 1))
    def tongue(nm):
        m = bpy.data.materials.new(nm); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m); uv = n("ShaderNodeTexCoord").outputs["UV"]; sp = n("ShaderNodeSeparateXYZ", Vector=uv); x = sp.outputs[0]; y = n.math("ABSOLUTE", n.math("SUBTRACT", sp.outputs[1], .5))
        q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=uv, Scale=(5., 9., 1.), Location=(frame, 0, 0)).outputs[0], Scale=1., Detail=3.).outputs[0]; w = n.math("MULTIPLY", n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1., x), .7), n.ramp(x, 0., .16)), n.math("ADD", .05, n.math("MULTIPLY", q, .42)))
        a_ = n.math("MULTIPLY", n.ramp(n.math("SUBTRACT", w, y), 0., .07), n("ShaderNodeObjectInfo").outputs["Alpha"]); c_ = _mixc(n, n.ramp(n.math("SUBTRACT", w, y), .02, .14), (1., .34, .06), (1., .82, .48)); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=a_, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeEmission", Color=c_, Strength=5. * power).outputs[0]).outputs[0]); return m
    def show(o, keys):
        for f, a_ in keys: o.color = (1, 1, 1, a_); o.keyframe_insert("color", frame=f); o.hide_render = a_ == 0; o.keyframe_insert("hide_render", frame=f)
    o = bpy.data.objects.new("flash_tongue", SL._card(tongue("tongue"))); c.objects.link(o); right = Vector((1, 0, 0)); o.location = L_ + right * side * size * .42; o.scale = (size * .8 * side, size * .36, 1); o.rotation_euler = face; o.visible_shadow = False; show(o, ((frame - 1, 0.), (frame, 1.), (frame + 1, .9), (frame + 2, .35), (frame + 3, 0.)))
    o = bpy.data.objects.new("flash_glow", SL._card(_glowcard("flash_glow", (1., .46, .16), .22 * power, 3.))); c.objects.link(o); o.location = L_; o.scale = (size * 3.4, size * 1.5, 1); o.rotation_euler = face; o.visible_shadow = False; show(o, ((frame - 1, 0.), (frame, 1.), (frame + 2, .5), (frame + 5, 0.)))
    if water_z is not None:
        def streak(nm):
            m = bpy.data.materials.new(nm); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m); uv = n("ShaderNodeTexCoord").outputs["UV"]; sp = n("ShaderNodeSeparateXYZ", Vector=uv); P = n("ShaderNodeNewGeometry").outputs["Position"]
            q = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=P, Scale=(.16, .55, 1.)).outputs[0], Scale=1., Detail=3., Roughness=.6).outputs[0]; x = n.math("ABSOLUTE", n.math("SUBTRACT", sp.outputs[0], .5)); a_ = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(x, .5, .05), n.ramp(q, .47, .60)), n.ramp(sp.outputs[1], .0, .5))
            a_ = n.math("MULTIPLY", a_, n("ShaderNodeObjectInfo").outputs["Alpha"]); e = n("ShaderNodeEmission", Color=(1., .50, .20, 1), Strength=n.math("MULTIPLY", a_, .8 * power)); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent").outputs[0], i1=e.outputs[0]).outputs[0]); return m
        d = Vector((cam[0] - L_.x, cam[1] - L_.y, 0)); n_ = d.length; far = L_ + d * (18 / n_); near = L_ + d * .80; o = bpy.data.objects.new("flash_streak", SL._card(_memo("streak", streak))); c.objects.link(o); mid = (far + near) / 2; o.location = (mid.x, mid.y, water_z + .03); o.scale = (size * .8, (far - near).length, 1); o.rotation_euler.z = math.atan2(d.y, d.x) + PI / 2; o.visible_shadow = False; show(o, ((frame - 1, 0.), (frame, 1.), (frame + 2, .55), (frame + 6, 0.)))
    if smoke_:
        def lit(nm):
            m = bpy.data.materials.new(nm); m.use_nodes = True; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m); uv = n("ShaderNodeTexCoord").outputs["UV"]; info = n("ShaderNodeObjectInfo"); d = n("ShaderNodeVectorMath", props={"operation": "DISTANCE"}, i0=uv, i1=(.5, .5, 0)).outputs["Value"]
            q = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=uv, W=n.math("ADD", n.math("MULTIPLY", info.outputs["Random"], 40.), _clock(n, .12)), Scale=2.8, Detail=5., Roughness=.6).outputs[0]; a_ = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(d, .5, .10), n.ramp(q, .36, .66)), info.outputs["Alpha"])
            fr = n("ShaderNodeValue"); fr.outputs[0].driver_add("default_value").driver.expression = f"exp(-max(0,frame-{frame})/3.2)"; k = n.math("MULTIPLY", fr.outputs[0], n.ramp(d, .45, .05)); A = bpy.context.scene.get("land_night", 0); base = (.050, .058, .074) if A else (.62, .62, .60)
            c_ = _mixc(n, k, base, (1.1 * power, .42 * power, .13 * power)); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=a_, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeEmission", Color=c_, Strength=1.).outputs[0]).outputs[0]); return m
        me = SL._card(lit("gunsmoke")); end = F or bpy.context.scene.frame_end
        for i, (dx, dz, q, v) in enumerate(((.45, .10, .8, .5), (.95, .22, .95, .8), (.10, .34, .8, .35), (1.5, .25, .7, 1.1), (.7, .55, 1.05, .6))):
            o = bpy.data.objects.new("gunsmoke", me); c.objects.link(o); o.rotation_euler = face; o.visible_shadow = False; p0 = L_ + Vector((side * dx * size, -.4 - .3 * i, dz * size))
            for f, g_, a_ in ((frame - 1, .02, 0.), (frame, .70, .95), (frame + 4, 1.05, .95), (frame + 14, 1.35, .85), (max(end, frame + 40), 2.1, .40)): t = max(0, f - frame) / 30; o.location = p0 + Vector((v * t * 1.3, 0, .35 * t)); o.scale = (size * q * g_ * 1.3, size * q * g_, 1); o.color = (1, 1, 1, a_); o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f); o.keyframe_insert("color", frame=f)
            for f, h in ((1, True), (frame, False)): o.hide_render = h; o.keyframe_insert("hide_render", frame=f)


# ================================================================== SETS
def _village_ground(x, y): return .10 * fbm(np.asarray(x) / 9, np.asarray(y) / 9, 3) + .9 * fbm(np.asarray(x) / 90, np.asarray(y) / 90, 8, 2) * sm(np.hypot(x, np.asarray(y) - 10), 25, 80) + 26 * sm(y, 60, 420) * (.6 + .5 * fbm(np.asarray(x) / 160, np.asarray(y) / 160, 5, 3)) + .025 * np.maximum(0, np.asarray(y) - 14)


HOMES = [(7.5, 10.5, -8, 1), (-13.5, 15, 14, 2), (-4, 27, -4, 3), (17, 27, -20, 4), (-26, 30, 25, 5), (4, 44, 6, 6), (29, 15, -30, 7)]


def village(c, F, burnt=False):
    g = _village_ground; s = Set("ash" if burnt else "morning", g, home=(7.5, 10.5), gate=(0, 0)); r = random.Random(5); lane = [(-3, -60), (-.5, -12), (0, 0), (0, 10), (-3, 20), (3, 36), (0, 70)]
    wear = lambda X, Y: np.maximum(1 - near_path(X, Y, lane) / 3.2, .85 * np.exp(-((X - 1) ** 2 + (Y - 6) ** 2) / 70)) + (.55 * np.exp(-((X) ** 2 + (Y - 22) ** 2) / 900) if burnt else 0)
    m = soil("village_burnt", ((.050, .046, .038), (.095, .082, .058), (.030, .027, .025))) if burnt else soil("village_ground", ((.060, .088, .026), (.125, .135, .048), (.165, .122, .080)))
    sheet(c, "ground", g, axis(-420, 420, 26, .45), axis(-40, 640, 34, .45, at=6), m, wear)
    for x, y, a, k in HOMES: cottage(c, (x, y), R(a), k, burnt, g)
    fence(c, [(-30, -1.5), (-14, -.4), (-1.75, 0)], g, burnt, 1); fence(c, [(1.75, 0), (12, -.3), (24, 1.2), (34, 6)], g, burnt, 2); fence(c, [(-7.5, .2), (-7.8, 9), (-8.5, 18)], g, burnt, 3)
    s.at["frame"], s.at["leaf"] = gate(c, (0, 0, float(g(0, 0))), 0, 3.0, burnt, .92)
    for i, (x, y) in enumerate(((-11, 7), (22, 9), (-20, 21))): s.at.setdefault("stacks", []).append(haystack(c, (x, y, float(g(x, y))), 1.7 - .2 * i, burnt, i))
    if not burnt: s.at["cart"] = cart(c, (-3.9, 5.0, float(g(-3.9, 5.0)) + .02), R(-62))
    keep = lambda x, y: wear(np.array(x), np.array(y)) < .42 and all(math.hypot(x - q[0], y - q[1]) > 4.3 for q in HOMES)
    if burnt: tufts(c, g, [p for p in spray(r, 700, 24, 0, 40, 1.4, keep) + [(r.uniform(-9, 14), r.uniform(-10, -1)) for _ in range(500)]], .22, blades("grass_burnt", (.022, .019, .016), (.13, .10, .055)), 2)
    else:
        tufts(c, g, spray(r, 4200, 30, 0, 44, 1.5, keep) + [p for p in ((r.uniform(-15, 13), r.uniform(-11, -.8)) for _ in range(5200)) if keep(*p)], .20, blades("grass_village", (.050, .085, .022), (.17, .20, .062)), 2, 11, .16, fine=.009); tufts(c, g, [(x, y - .3 * r.random() + .1) for x in np.linspace(-29, 33, 260) if abs(x) > 2.2 for y in (-.45 + .1 * math.sin(x),)], .55, blades("grass_village", 0, 0), 3)
    for i in range(46):
        x, y = r.uniform(-150, 150), r.uniform(62, 230)
        if not burnt or r.random() < .7: tree(c, "oak", (x, y, float(g(x, y)) - .2), r.uniform(1.0, 1.7), seed=i, far=True)
    for i, (x, y) in enumerate(((-19, 9), (14, 19), (-9.5, 33), (25, 34))):
        if not burnt: tree(c, "oak", (x, y, float(g(x, y))), r.uniform(.8, 1.05), seed=i)
    range_(c, 1300, -2100, 2100, 480, 3, (.07, .10, .095)); s.at["people"] = [(-2.4, 3.4), (-5.4, 4.2), (4.2, 7.6), (.6, 1.6)]
    if burnt:
        import shotlib as SL
        SL.smoke(c, [(8, 13, 5.5, 5., .35, .30), (9.5, 14, 10, 8, .5, .20), (-13, 18, 5, 5, .35, .22), (-4, 30, 7, 8, .5, .25), (17, 31, 7, 9, .5, .25), (-24, 34, 8, 9, .5, .22)], (0, -14, 2), F, (.20, .17, .145), .9)
    return s


TV = (118, 176)                             # where the village lies below the track
def track(c, F, burnt=True):
    """Hill path above the valley. The camera stands on the path at the origin; the village of village() lies below, seen from its gate side, about 210 m away. burnt=False: the morning they leave."""
    P = [(-1, -30), (0, 0), (-3, 20), (-9, 42), (-10, 70), (0, 100)]
    def g(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float); d = near_path(x, y, P); hill = -44 * sm(x + .08 * y, 1, 82) + 34 * sm(-x - .2 * y, 4, 140); flat = sm(np.hypot(x - TV[0], y - TV[1] - 15), 75, 40); z = hill + 1.4 * fbm(x / 22, y / 22, 4) * sm(d, 1.8, 14) * (1 - flat)
        return z * (1 - flat) - 44. * flat + .05 * fbm(x / 2, y / 2, 6) - .12 * np.exp(-(d / 1.6) ** 2)
    s = Set("ash" if burnt else "morning", g, village=TV); s.air.update(rho=1 / (1700 if burnt else 2200), low=1 / 6000, H=20., wisp=.25, exp=.78 if burnt else .12); r = random.Random(8); s.at["path"] = P; a0 = -math.atan2(TV[0], TV[1]) + .30; ca, sa = math.cos(a0), math.sin(a0); T = lambda x, y: (TV[0] + ca * x - sa * y, TV[1] + sa * x + ca * y)
    lane = [T(*p) for p in ((-3, -40), (-.5, -12), (0, 0), (0, 10), (-3, 20), (3, 36), (0, 60))]; wear = lambda X, Y: np.maximum(np.maximum(1.05 - near_path(X, Y, P) / 2.3, 1.05 - near_path(X, Y, lane) / 3.4), .75 * np.exp(-((X - T(2, 18)[0]) ** 2 + (Y - T(2, 18)[1]) ** 2) / 700) if burnt else 0)
    sheet(c, "ground", g, axis(-260, 1900, 24, .5, 1.06, 14.), axis(-30, 1500, 40, .5, 1.06, 12., at=8), soil("hill" + "gb"[burnt], ((.075, .080, .034), (.135, .118, .062), (.060, .052, .046)) if burnt else ((.060, .092, .028), (.135, .140, .052), (.19, .145, .095))), wear)
    tufts(c, g, spray(r, 5200, 34, -4, 60, 1.6, lambda x, y: near_path(x, y, P) > 1.5), .30, blades("grass_hill" + "gb"[burnt], *(((.055, .070, .024), (.20, .17, .072)) if burnt else ((.050, .085, .022), (.19, .21, .070)))), 4, 10, .16, fine=.010)
    for i in range(26): x, y = r.uniform(-90, -12) - 4, r.uniform(16, 190); tree(c, "oak", (x - .1 * y, y, float(g(x - .1 * y, y)) - .3), r.uniform(.8, 1.5), seed=i, far=y > 60)
    for i in range(90):
        x, y = r.uniform(70, 560), r.uniform(90, 760)
        if math.hypot(x - TV[0], y - TV[1] - 15) > 62 and not (y < TV[1] and abs(x - y * TV[0] / TV[1]) < 34): tree(c, "oak", (x, y, float(g(x, y)) - .3), r.uniform(1, 1.7), seed=i, far=True)
    for x, y, a, k in HOMES: cottage(c, (*T(x, y), float(g(*T(x, y)))), R(a) + a0, k, burnt)
    for j, p in enumerate(([(-30, -1.5), (-14, -.4), (-1.75, 0)], [(1.75, 0), (12, -.3), (24, 1.2), (34, 6)], [(-7.5, .2), (-7.8, 9), (-8.5, 18)])): fence(c, [T(*q) for q in p], g, burnt, j + 1)
    gate(c, (*TV, float(g(*TV))), a0, 3.0, burnt, .92)
    for i, (x, y) in enumerate(((-11, 7), (22, 9), (-20, 21))): haystack(c, (*T(x, y), float(g(*T(x, y)))), 1.7 - .2 * i, burnt, i)
    if burnt:
        import shotlib as SL
        SL.smoke(c, [(*T(x, y), -44 + z, q, .7, d) for x, y, z, q, d in ((8, 13, 11, 7, .6), (10, 15, 18, 11, .5), (13, 17, 28, 17, .4), (17, 20, 42, 26, .28), (-13, 18, 11, 7, .5), (-11, 20, 19, 12, .38), (-24, 34, 12, 8, .5), (-22, 36, 22, 15, .32))], (0, 0, 2), F, (.13, .115, .105), .9)
    range_(c, 860, -1700, 2400, 400, 6, (.07, .08, .08), z0=-60.); return s


def well(c, F):
    g = lambda x, y: .05 * fbm(np.asarray(x) / 3, np.asarray(y) / 3, 2) - .10 * np.exp(-(np.hypot(x, y) / 2.6) ** 2) + .6 * fbm(np.asarray(x) / 120, np.asarray(y) / 120, 5, 2) * sm(np.hypot(x, y), 20, 90)
    s = Set("noon", g, rim=.86); s.air.update(rho=1 / 2600, sun=(238, 52, 8.4, (1., .95, .84), .35), sky=.30, exp=-.22, hor=(.78, .79, .72)); r = random.Random(3)
    def mk(nm):                                                          # cracked clay
        m, n = kit._start(nm); P = n("ShaderNodeNewGeometry").outputs["Position"]; b = n("ShaderNodeTexNoise", Vector=P, Scale=1.4, Detail=5.).outputs; q = n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=P, i1=n("ShaderNodeVectorMath", props={"operation": "SCALE"}, i0=b[1], Scale=.35).outputs[0]).outputs[0]
        v = n("ShaderNodeTexVoronoi", props={"feature": "DISTANCE_TO_EDGE"}, Vector=q, Scale=2.3).outputs["Distance"]; v2 = n("ShaderNodeTexVoronoi", props={"feature": "DISTANCE_TO_EDGE"}, Vector=q, Scale=6.5).outputs["Distance"]; near = n("ShaderNodeMapRange", i0=n("ShaderNodeCameraData").outputs["View Distance"], i1=6., i2=34., i3=1., i4=0.).outputs[0]
        k = n.math("MULTIPLY", n.math("MAXIMUM", n.ramp(v, .045, .008), n.math("MULTIPLY", n.ramp(v2, .030, .005), .55)), near); a = n("ShaderNodeTexNoise", Vector=P, Scale=.09, Detail=5.).outputs[0]; c_ = _mixc(n, n.ramp(a, .35, .65), (.40, .315, .205), (.52, .43, .295)); c_ = _mixc(n, n.math("MULTIPLY", n.ramp(b[0], .3, .7), .35), c_, (.30, .23, .15)); c_ = _mixc(n, n.math("MULTIPLY", k, .85), c_, (.085, .055, .035)); return _out(m, n, c_, 1., n.math("SUBTRACT", n.math("MULTIPLY", b[0], .4), k), .8, .06)
    sheet(c, "ground", g, axis(-700, 700, 16, .3), axis(-30, 1400, 18, .3), _memo("cracked", mk)); M = kit.Mesh(); mt = [plainmat("wellstone", (.36, .31, .24), .95, .35, 3.5, .8), plainmat("void", (.006, .005, .005)), B.M_("timber"), B.M_("dark"), B.M_("iron")]
    for k in range(4):                                                   # field-stone curb, 1.8 m across
        n = 15; z0 = k * .215
        for i in range(n):
            a0 = 6.283 * (i + .5 * (k % 2)) / n + r.uniform(-.02, .02); a1 = a0 + 6.283 / n * .95; q0, q1 = .62, .92 + r.uniform(-.04, .05); j = lambda: r.uniform(-.018, .018); z1 = z0 + .205 + j()
            p = lambda a, q, z: (q * math.cos(a) + j(), q * math.sin(a) + j(), z + j()); A_, B0, C_, D = p(a0, q1, z0), p(a1, q1, z0), p(a1, q1, z1), p(a0, q1, z1); E_, G_, H_, I_ = p(a0, q0, z0), p(a1, q0, z0), p(a1, q0, z1), p(a0, q0, z1); M.face([A_, B0, C_, D], 0); M.face([D, C_, H_, I_], 0); M.face([G_, E_, I_, H_], 0); M.face([A_, D, I_, E_], 0); M.face([B0, G_, H_, C_], 0)
    M.lathe([(.60, .80), (.60, -7)], 20, mat=0); M.lathe([(.0, -6.9), (.61, -6.9)], 20, mat=1); M.face([(q * .60, w * .60, .30) for q, w in ((0, 0), (0, 0), (0, 0))], 1) if 0 else None
    top = Vector((-3.6, .9, 4.0)); B.pole(M, (-3.6, .72, -.6), (-3.6, .80, 4.25), .15, .11, 9, 3); B.pole(M, (-3.6, 1.08, 3.1), (-3.6, 1.0, 4.35), .08, .07, 7, 3)                # sweep (cumpana)
    tip = Vector((0, 0, 5.35)); d = (tip - top).normalized(); tail = top - d * 3.9; B.pole(M, tail, tip, .13, .055, 9, 3, 4); B.blob(M, tail + Vector((.1, 0, -.28)), .34, 10, 7, 0, (1.1, .9, .9)); B.rope(M, tail + Vector((.1, 0, .1)), tail + Vector((.1, 0, -.4)), .03, mat=3)
    B.beam(M, (1.9, 1.9, .30), (4.1, 1.3, .30), .52, .42, 3); B.beam(M, (2., 1.87, .50), (4., 1.33, .50), .36, .05, 1); [B.beam(M, (x, 2.2 - .27 * (x - 1.9), .05), (x, 1.6 - .27 * (x - 1.9), .05), .14, .16, 3) for x in (2.2, 3.8)]; M.obj("well", mt, c, smooth_angle=40); K = kit.Mesh()
    K.lathe([(0, 0), (.135, 0), (.175, .32), (.155, .32), (.125, .05), (0, .05)], 14, mat=0); [K.lathe([(q, z - .015), (q + .012, z - .015), (q + .012, z + .015), (q, z + .015)], 14, mat=1) for q, z in ((.140, .05), (.166, .25))]; B.sweep(K, [(-.17, 0, .30), (-.12, 0, .50), (0, 0, .58), (.12, 0, .50), (.17, 0, .30)], B.circ(.010, 6), 1)
    b = K.obj("bucket", [B.M_("timber"), B.M_("iron")], c, smooth_angle=40); b.location = (0, 0, 1.0); s.at["bucket"] = b; Q = kit.Mesh(); B.pole(Q, (0, 0, 0), (0, 0, 1), .017, .017, 6, 0); rp = Q.obj("well_rope", [B.M_("rope")], c, smooth_angle=60); rp.location = (0, 0, 5.32); rp.rotation_euler.x = PI
    dr = rp.driver_add("scale", 2).driver; v = dr.variables.new(); v.name = "z"; v.targets[0].id = b; v.targets[0].data_path = "location.z"; dr.expression = "5.32-z-.58"
    tufts(c, g, spray(r, 700, 40, 3, 70, 1.3, lambda x, y: math.hypot(x, y) > 5), .30, blades("grass_dry", (.20, .145, .065), (.46, .36, .185)), 5, 7); [tree(c, "oak", (x, y, 0), k, seed=i, far=True) for i, (x, y, k) in enumerate(((-120, 330, 1.3), (-104, 340, 1.1), (140, 420, 1.5), (260, 520, 1.4)))]
    for i in range(26): q = r.uniform(1.4, 9); a = r.uniform(0, 6.28); K = kit.Mesh(); B.blob(K, (0, 0, .02), r.uniform(.03, .10), 7, 5, 0, (1.2, .9, .6)); o = K.obj("pebble", [mt[0]], c, smooth_angle=60); o.location = (q * math.cos(a), q * math.sin(a), float(g(q * math.cos(a), q * math.sin(a))))
    range_(c, 2600, -3000, 3000, 420, 7, (.10, .12, .15)); s.at["round"] = [(1.55 * math.cos(R(a)), 1.55 * math.sin(R(a)), a + 180) for a in (20, 62, 118, 205, 338)]; return s


def _plain_ground(x, y): x, y = np.asarray(x, float), np.asarray(y, float); d = near_path(x, y, ROAD); return .9 * fbm(x / 130, y / 130, 12, 2) * sm(np.hypot(x, y), 14, 90) + .06 * fbm(x / 5, y / 5, 9, 3) * sm(d, 2.5, 6) - .10 * np.exp(-(d / 3.4) ** 2) + .02 * fbm(x / .8, y / .8, 3, 2)


def plain(c, F, time_="noon", army=True, burnt=None):
    """burnt(x, y) -> 0..1: fields burnt black (arrays in, array out)."""
    g = _plain_ground; s = Set(time_, g, road=ROAD); r = random.Random(12); cols = dict(noon=((.36, .29, .145), (.50, .405, .215), (.60, .49, .33)), evening=((.15, .115, .045), (.25, .165, .070), (.33, .215, .125)), dusk=((.110, .105, .060), (.165, .145, .085), (.215, .175, .135)))[time_]
    sheet(c, "ground", g, axis(-1800, 1800, 22, .5), axis(-40, 3200, 30, .5), soil("plain_" + time_, cols, .02, 1.3), lambda X, Y: 1.15 - near_path(X, Y, ROAD) / 4.6)
    if burnt: me = bpy.data.objects["ground"].data; co = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", co); me.attributes.new("char", "FLOAT", "POINT").data.foreach_set("value", np.asarray(burnt(co[::3], co[1::3]), "f4"))
    gm = dict(noon=((.26, .195, .085), (.58, .47, .25)), evening=((.13, .085, .030), (.36, .235, .095)), dusk=((.075, .075, .045), (.21, .185, .115)))[time_]
    sp_ = spray(r, 6500, 62, 1, 130, 1.8, lambda x, y: near_path(x, y, ROAD) > 3.6); hot = [q for q in sp_ if burnt and float(burnt(np.array(q[0]), np.array(q[1]))) > .4]; tufts(c, g, [q for q in sp_ if q not in set(hot)], .24, blades("grass_plain_" + time_, *gm), 7, 8)
    if hot: tufts(c, g, hot, .15, blades("grass_burnt", (.022, .019, .016), (.13, .10, .055)), 8, 6)
    for i in range(34): x = r.uniform(-900, 900); y = r.uniform(620, 1100); tree(c, "oak", (x, y, float(g(x, y)) - .3), r.uniform(1.2, 2.1), seed=i, far=True)
    range_(c, 2700, -3600, 3600, dict(noon=520, evening=430, dusk=600)[time_], 9, (.09, .11, .14))
    if army: column(c, ROAD, [("azap", 60), ("janissary", 100), ("azap", 80), ("janissary", 100), ("azap", 60), ("janissary", 60)], F, g, 5.2, start=255 if time_ == "noon" else 285)
    return s


def feet(c, F):
    P = [(-60, 4.5), (60, 4.5)]
    def g(x, y): x, y = np.asarray(x, float), np.asarray(y, float); e = np.abs(y - 4.5); return .035 * fbm(x / .9, y / .9, 3, 3) + .05 * sm(e, 2.4, 3.6) - .035 * np.exp(-((e - 1.1) / .16) ** 2) + .8 * fbm(x / 70, y / 70, 5, 2) * sm(y, 20, 90)
    s = Set("evening", g, road=P); s.air.update(hor=(.72, .60, .45), mid=(.42, .44, .46), top=(.22, .30, .42), glow=(.35, .24, .12), sun=(40, 22, 5.6, (1., .84, .62), 1.), rho=1 / 500, low=1 / 90, H=1.0, wisp=.8, exp=.05, sky=.6); r = random.Random(2)
    sheet(c, "ground", g, axis(-160, 160, 9, .10, 1.12), axis(-3, 400, 9, .10, 1.12, at=2), soil("road_dust", ((.12, .105, .045), (.19, .15, .075), (.30, .225, .145)), .3, 3.2), lambda X, Y: 1.2 - np.abs(Y - 4.5) / 3.6)
    tufts(c, g, [(r.uniform(-4, 4), r.uniform(.7, 1.5)) for _ in range(90)], .07, blades("grass_road", (.060, .068, .022), (.22, .19, .075)), 6, 9, .06, fine=.004); tufts(c, g, [(r.uniform(-34, 34), r.uniform(8.6, 40)) for _ in range(2200)], .20, blades("grass_road", (.060, .068, .022), (.22, .19, .075)), 5)
    for i in range(110): K = kit.Mesh() if i < 6 else None; o = (K and (B.blob(K, (0, 0, 0), .035, 7, 5, 0, (1.2, .9, .6)) or K.obj(f"pebble{i}", [plainmat("wellstone", (.36, .31, .24), .95, .35, 3.5, .8)], c, smooth_angle=60))) or bpy.data.objects.new("pebble", bpy.data.meshes[f"pebble{i % 6}"]); (o.name in c.objects) or c.objects.link(o); x, y = r.uniform(-4, 4), r.uniform(.8, 7); o.location = (x, y, float(g(x, y)) + .004); k = r.uniform(.3, 1.3); o.scale = (k, k * r.uniform(.7, 1.3), k); o.rotation_euler.z = r.uniform(0, 6)
    h = river_of_men(c, [(-60, 5.0), (0, 5.0), (60, 5.0)], F, g, (0, -1.5), head=64 + F / 30 * 1.15, tail=46, width=5.4, dens=.85, seed=21, riders=0., camels=0., standards=0., tired=.5); s.at["host"] = h
    import shotlib as SL
    SL.smoke(c, [(r.uniform(-2.6, 2.6), r.choice((3.6, 4.6, 5.6, 6.8)), .08 + .10 * r.random(), r.uniform(.35, .9), r.uniform(.15, .5), r.uniform(.30, .55), r.randint(1, max(2, F - 25))) for _ in range(34)], (0, -1.5, .3), F, (.90, .62, .36), .62); return s


PASSROAD = [(1.5, -20), (0, 0), (-3, 18), (3, 40), (13, 62), (9, 88), (-6, 112), (-13, 140), (-2, 172), (12, 205), (8, 260)]
def _pass_z(y): return .085 * np.maximum(0, np.asarray(y, float)) + 9 * sm(y, 90, 230) - 14 * sm(y, 240, 420)
def _pass_ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); d = near_path(x, y, PASSROAD); m = np.interp(y, [p[1] for p in PASSROAD], [p[0] for p in PASSROAD]); w = np.abs(x - m); side = sm(w, 7, 150)
    return _pass_z(y) + side * (34 + 66 * ridge(x / 70, y / 70, 21, 6)) * (1 - .55 * sm(y, 230, 420)) + 2.2 * fbm(x / 16, y / 16, 5) * sm(d, 2.5, 14) + .10 * fbm(x / 1.8, y / 1.8, 7) * sm(d, .8, 3) - .16 * np.exp(-(d / 1.9) ** 2) - 1.5 * np.exp(-((x - m - 6.5 - 1.2 * np.sin(y / 9)) / 1.5) ** 2) * sm(y, -30, 0)


def mountain_pass(c, F):
    g = _pass_ground; s = Set("snow", g, road=PASSROAD); r = random.Random(4)
    def mk(nm):
        m, n = kit._start(nm); G = n("ShaderNodeNewGeometry"); P = G.outputs["Position"]; nz = n("ShaderNodeSeparateXYZ", Vector=G.outputs["Normal"]).outputs[2]; z = n("ShaderNodeSeparateXYZ", Vector=P).outputs[2]; w = n("ShaderNodeAttribute", props={"attribute_name": "wear"}).outputs["Fac"]
        a = n("ShaderNodeTexNoise", Vector=P, Scale=.045, Detail=6., Roughness=.6).outputs[0]; b = n("ShaderNodeTexNoise", Vector=P, Scale=1.1, Detail=6., Roughness=.65).outputs[0]; gr = _mixc(n, n.ramp(b, .3, .7), (.070, .065, .032), (.155, .130, .068)); rk = _mixc(n, n.ramp(b, .3, .7), (.075, .078, .085), (.20, .20, .20)); base = _mixc(n, n.ramp(nz, .80, .66), gr, rk)
        wet = _mixc(n, n.ramp(b, .35, .65), (.060, .044, .032), (.135, .098, .070)); k = n.ramp(n.math("ADD", w, n.math("MULTIPLY", n.math("SUBTRACT", b, .5), .5)), .38, .55); base = _mixc(n, k, base, wet)
        sn = n.math("ADD", n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 3.2), n.math("MULTIPLY", n.math("SUBTRACT", b, .5), .35)), n.math("ADD", n("ShaderNodeMapRange", i0=z, i1=0., i2=70., i3=-.10, i4=.62).outputs[0], n.math("MULTIPLY", n.math("SUBTRACT", nz, .86), 1.7)))
        sn = n.ramp(n.math("SUBTRACT", sn, n.math("MULTIPLY", w, 1.3)), .06, .14); rim = n.math("MULTIPLY", sn, n.math("SUBTRACT", 1., sn)); base = _mixc(n, n.math("MULTIPLY", rim, 2.), base, (.045, .036, .026)); return _out(m, n, _mixc(n, sn, base, (.70, .74, .80)), n.math("SUBTRACT", .95, n.math("MULTIPLY", k, .45)), n.math("ADD", b, n.math("MULTIPLY", sn, .8)), .7, .12)
    sheet(c, "ground", g, axis(-240, 240, 22, .4, 1.05, 3.), axis(-24, 430, 34, .4, 1.04, 3., at=8), _memo("pass_ground", mk), lambda X, Y: np.maximum(0, 1.15 - near_path(X, Y, PASSROAD) / 2.1))
    def wat(nm): m, n = kit._start(nm); P = n("ShaderNodeMapping", Vector=n("ShaderNodeNewGeometry").outputs["Position"], Scale=(3., 1.2, 1.)).outputs[0]; a = n("ShaderNodeTexNoise", props={"noise_dimensions": "4D"}, Vector=P, W=_clock(n, .9), Scale=1.6, Detail=4.).outputs[0]; return _out(m, n, _mixc(n, n.ramp(a, .56, .66), (.030, .045, .050), (.55, .60, .63)), .12, a, .5, .05)
    ys = np.arange(-20, 235, 1.2); mx = np.interp(ys, [p[1] for p in PASSROAD], [p[0] for p in PASSROAD]) + 6.5 + 1.2 * np.sin(ys / 9); M = kit.Mesh(); z = [float(g(a, b)) + .55 for a, b in zip(mx, ys)]
    for i in range(len(ys) - 1): M.face([(mx[i] - 1.4, ys[i], z[i]), (mx[i] + 1.4, ys[i], z[i]), (mx[i + 1] + 1.4, ys[i + 1], z[i + 1]), (mx[i + 1] - 1.4, ys[i + 1], z[i + 1])], 0)
    M.obj("brook", [_memo("brook", wat)], c, smooth_angle=60); k = 0
    while k < 170:
        x, y = r.uniform(-120, 120), r.uniform(14, 330); d = float(near_path(x, y, PASSROAD))
        if d < 11 or fbm(x / 40, y / 40, 31, 2) < -.05: continue
        tree(c, "spruce", (x, y, float(g(x, y)) - .4), r.uniform(.7, 1.45), seed=k, far=d > 45 or y > 90); k += 1
    tufts(c, g, spray(r, 2600, 20, 0, 40, 1.4, lambda x, y: near_path(x, y, PASSROAD) > 1.7), .22, blades("grass_alp", (.085, .070, .030), (.26, .21, .10)), 6); mt = plainmat("rock", (.17, .17, .175), .95, .4, 2., .9)
    for i in range(46): q = kit.Mesh(); w = r.uniform(.15, .75); B.blob(q, (0, 0, 0), w, 7, 5, 0, (1.2, .9, .7)); o = q.obj("rock", [mt], c, smooth_angle=30); x, y = r.uniform(-16, 18), r.uniform(5, 60); y += 0; o.location = (x, y, float(g(x, y)) + .05); o.rotation_euler = (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6)); near_path(x, y, PASSROAD) < 2 and bpy.data.objects.remove(o)
    range_(c, 800, -1500, 1500, 560, 14, (.13, .15, .18), snow=.22); range_(c, 1700, -2600, 2600, 1050, 15, (.16, .18, .22), snow=.12); return s


# ------------------------------------------------------------------ water (method of LF03 shots_sea.fast_sea: ripples from one tiling texture)
def _ripple():
    im = bpy.data.images.get("land_ripple")
    if im: return im
    n = 512; rng = np.random.default_rng(4); k = np.fft.fftfreq(n) * n; kx, ky = np.meshgrid(k, k); kk = np.hypot(kx, ky); kk[0, 0] = 1; A = kk ** -1.9 * np.exp(-(4 / kk) ** 2 - (kk / 90) ** 2) * (.45 + .55 * (kx / kk) ** 2); A[0, 0] = 0; H = np.fft.fft2(rng.normal(size=(n, n))) * A
    f = lambda Q: np.fft.ifft2(Q).real; gx, gy = f(H * 1j * kx), f(H * 1j * ky); q = 3.2 * math.hypot(gx.std(), gy.std()); h = f(H); px = np.stack([(gx / q / 2 + .5).clip(0, 1), (gy / q / 2 + .5).clip(0, 1), (h / h.std() / 6 + .5).clip(0, 1), h * 0 + 1], -1).astype("f4")
    im = bpy.data.images.new("land_ripple", n, n, alpha=True, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im


def water(c, xs, ys, z=0., deep=(.02, .035, .035), ripple=.25, rough=.10, flow=(.5, .0), name="water"):
    """Flat moving water; needs B.water_reflections() after shotlib's _eevee (see wet_eevee)."""
    m, n = kit._start(name); P = n("ShaderNodeNewGeometry").outputs["Position"]; d = n("ShaderNodeCameraData").outputs["View Distance"]; T = _clock(n, 1.); sl = [0., 0.]
    for size, rot, vx, vy, w, f1 in ((9., .3, .45, .15, 1., 160.), (4.3, 1.4, -.25, .2, .8, 60.), (47., .8, .6, .1, .7, 900.)):
        sh = n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", T, (vx + flow[0]) / size), Y=n.math("MULTIPLY", T, (vy + flow[1]) / size)).outputs[0]; mp = n("ShaderNodeMapping", Vector=P, Rotation=(0, 0, rot), Scale=(1 / size,) * 3).outputs[0]
        t = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexImage", Vector=n("ShaderNodeVectorMath", props={"operation": "SUBTRACT"}, i0=mp, i1=sh).outputs[0], props={"image": _ripple()}).outputs[0]); k = n.math("MULTIPLY", n("ShaderNodeMapRange", i0=d, i1=f1 * .15, i2=f1, i3=1., i4=.12).outputs[0], w * ripple)
        for i in (0, 1): sl[i] = n.math("ADD", sl[i], n.math("MULTIPLY", n.math("SUBTRACT", t.outputs[i], .5), k))
    nv = n("ShaderNodeVectorMath", props={"operation": "NORMALIZE"}, i0=n("ShaderNodeCombineXYZ", X=sl[0], Y=sl[1], Z=1.).outputs[0]).outputs[0]; ro = n("ShaderNodeMapRange", i0=d, i1=20., i2=600., i3=rough, i4=rough + .14).outputs[0]
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeBsdfPrincipled", Base_Color=kit._rgba(deep), Roughness=ro, IOR=1.333, Normal=nv).outputs[0]); o = sheet(c, name, lambda x, y: np.asarray(x) * 0 + z, xs, ys, m); return o


def wet_eevee():
    """Call once in a shot file that shows water: shotlib switches reflections off after the shot is built; this puts them back."""
    import shotlib as SL
    base = SL._eevee
    def f(): base(); B.water_reflections()
    SL._eevee = f


def river(c, F, boats=80, flashes=(40, 78), crews=True, seed=5, bank=430., spots=None, cam=(0, 0, 3)):
    """bank = distance of the far shore; spots = fixed first boats [(x, y)]; flash places lie on the far shore at s.at['flash']."""
    bpy.context.scene['land_night'] = 1; far0 = lambda x, y: -1.2 + 7.5 * sm(y, 428, 470) * (1 + .35 * fbm(np.asarray(x) / 60, np.asarray(y) / 60, 4, 3)) + 5 * sm(y, 470, 760); far = lambda x, y: far0(x, np.asarray(y, float) + 430 - bank); q_ = bank / 430; s = Set("night", far, far=bank, flash=[(-88 * q_, bank + 36, 6.9), (62 * q_, bank + 38, 7.2)]); r = random.Random(seed)
    water(c, axis(-900, 900, 40, 4., 1.2, 60), axis(-30, bank + 30, 40, 4., 1.2, 40), 0., (.004, .008, .011), .17, .07, (DRIFT, 0)); sheet(c, "far_bank", far, np.linspace(-900, 900, 260), axis(bank - 6, bank + 670, 40, 3., 1.2, 40, at=bank + 10), soil("night_bank", ((.030, .032, .024), (.045, .042, .032))))
    for i in range(150): x = r.uniform(-600, 600); y = bank + r.uniform(34, 120); fbm(x / 70, 3, 5, 2) > -.35 and tree(c, "oak", (x, y, float(far(x, y)) - .5), r.uniform(1., 2.1), seed=i, far=True)
    cr = _crews(c) if crews else [None]; P = list(spots or [(-3.5, 15.5), (9.5, 24), (-15, 30)]); tries = 0; out = []
    while len(P) < boats and tries < 40000:
        tries += 1; y = 30 + (bank - 100) * r.random() ** 1.15; x = r.uniform(-1, 1) * (26 + y * .62)
        if all(abs(x - a) > 13 + y * .02 or abs(y - b) > 6.5 for a, b in P): P.append((x, y))
    for i, (x, y) in enumerate(P):
        o = boat(c, (x, y, -.27), r.gauss(4, 7), cr[i % len(cr)], i); v = DRIFT * r.uniform(.9, 1.1); a, w, q = r.uniform(.010, .022), r.uniform(.9, 1.4), r.uniform(0, 6); h = o.rotation_euler.z; out.append(o)
        o.driver_add("location", 0).driver.expression = f"{x:.3f}+(frame-1)/30*{v:.4f}"; o.driver_add("location", 2).driver.expression = f"-.27+{a * 1.6:.4f}*sin(frame/30*{w:.3f}+{q:.2f})"; o.driver_add("rotation_euler", 0).driver.expression = f"{a:.4f}*sin(frame/30*{w * .8:.3f}+{q + 1:.2f})"; o.driver_add("rotation_euler", 2).driver.expression = f"{h:.4f}+.03*sin(frame/30*.35+{q:.2f})"
    s.at["boats"] = out
    for f, p in zip(flashes, s.at["flash"]): flash(c, p, f, 9. + 9 * q_, 1., cam, 0., F=F)
    return s


# ------------------------------------------------------------------ the court town
def town(c, F, puff=None, at=(0, 230)):
    ox, oy = at; hill = lambda x, y: 5.5 * np.exp(-(((np.asarray(x) - ox) / 120) ** 4 + ((np.asarray(y) - oy - 45) / 78) ** 4)); g = lambda x, y: hill(x, y) + .7 * fbm(np.asarray(x) / 60, np.asarray(y) / 60, 3, 3) + .05 * fbm(np.asarray(x) / 4, np.asarray(y) / 4, 9); s = Set("townhaze", g); r = random.Random(9)
    P = [q[:2] for q in S._smooth([(-90, -10), (-30, 30), (4, 74), (-4, 130), (-14, oy - 32)])]; sheet(c, "ground", g, axis(-900, 900, 120, 2.2, 1.1), axis(-30, 1500, 130, 1.4, 1.1, at=100), soil("town_ground", ((.115, .125, .046), (.20, .175, .080), (.27, .205, .135)), .03, .9), lambda X, Y: np.maximum(1.1 - near_path(X, Y, P) / 4., .8 * np.exp(-((X - ox) / 100) ** 6 - ((Y - oy) / 26) ** 4)))
    mt = [kit.mat_masonry("river_stone", (.42, .375, .30), course=.26, block=.44, band_every=0, weather=.75), kit.mat_masonry("court_brick", (.36, .19, .12), course=.10, block=.30, band_every=0), plainmat("shingle", (.105, .085, .070), .95, .4, 3., .8), plainmat("void", (.006, .005, .005)), plainmat("limewash_t", (.60, .54, .43), .95, .18, .6), B.M_("dark")]; M = kit.Mesh(); K = kit.Mesh()
    ring = [(ox + 88 * math.cos(a) * (1 + .06 * math.sin(3 * a)), oy + 42 + 52 * math.sin(a)) for a in np.linspace(0, 2 * PI, 61)[:-1]]                       # earth bank with palisade
    bank = [(1.6, 2.6), (-3.8, -.6)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        A_, B0 = Vector(a), Vector(b); t = (B0 - A_).normalized(); o_ = Vector((t.y, -t.x)); za, zb = float(g(*a)), float(g(*b)); K.face([(*(A_ + o_ * 4.6), za - .8), (*(B0 + o_ * 4.6), zb - .8), (*(B0 + o_ * .6), zb + 2.3), (*(A_ + o_ * .6), za + 2.3)], 0); K.face([(*(A_ + o_ * .6), za + 2.3), (*(B0 + o_ * .6), zb + 2.3), (*(B0 - o_ * 2.4), zb + 2.3), (*(A_ - o_ * 2.4), za + 2.3)], 0); n = int((B0 - A_).length / .34)
        if abs(a[0] - (ox - 14)) < 4.6 and a[1] < oy + 10: continue                                        # the town gate stands here
        for i in range(n): p = A_.lerp(B0, i / n); z = za + (zb - za) * i / n + 2.1; _stick(M, (p.x, p.y, z - .3), (p.x + r.gauss(0, .03), p.y, z + r.uniform(1.9, 2.35)), .17, .07, 5, 5)
    K.obj("bank", [soil("bank_turf", ((.13, .135, .052), (.21, .175, .085)), .08, 1.1)], c, smooth_angle=30)
    def wall(p, q, h, th=1.5, cren=True, z0=None, mat=0):
        p, q = Vector(p), Vector(q); f = W.Fr(tuple(p), tuple(q)); z = float(g(*((p + q) / 2))) if z0 is None else z0; W.fbox(M, f, 0, f.L, -.01, th, z - 2.5, z + h, mat)
        if cren: W.merlons(M, f, 0, f.L, z + h, r, H=1.35, base=.5, th=.5, w=1.2, gap=.8, mat=mat)
    def block(x, y, w, d, h, rise, mat, hip=None, ops=(), z0=None, o=.7):
        z = float(g(x, y)) if z0 is None else z0; q = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
        for k in range(4): f = W.Fr(q[k], q[(k + 1) % 4]); W.facade(M, f, 0, f.L, z - 2, z + h, [(u * f.L, z + e, ww, hh, .3, 3) for u, e, ww, hh in ops] if k == 0 else [], mat, None, 6)
        W.gable(M, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + h, rise, o, 2, mat, min(w, d) * .5 if hip is None else hip)
    zc = float(g(ox, oy + 40)); X0, X1, Y0, Y1 = ox + 2, ox + 58, oy + 14, oy + 62; wall((X0, Y0), (X1, Y0), 6.2, z0=zc); wall((X1, Y0), (X1, Y1), 6.2, z0=zc); wall((X0, Y1), (X0, Y0), 6.2, z0=zc); block(X0 - .5, Y0 + 1.5, 7., 7., 10.0, 4.2, 0, ops=[(.5, 6.6, .8, 1.5)], z0=zc); block(X1, Y0 + 1, 6., 6., 8., 3.6, 0, z0=zc)
    block(ox + 30, oy + 42, 27, 12, 9.2, 7.2, 4, ops=[(u, e, 1.1, 1.9) for u in (.1, .26, .42, .58, .74, .9) for e in (1.5, 5.6)], z0=zc, o=1.1); block(ox + 45, oy + 36, 7, 7, 8, 5, 4, ops=[(.5, 4.6, 1.2, 2.)], z0=zc)          # princely house
    cx, cy = ox + 14, oy + 32; block(cx, cy + 6, 9, 15, 6.6, 4.6, 1, 2.4, [(.5, 1.0, 1.5, 3.)], zc); M.lathe([(2.1, zc + 8), (2.1, zc + 14.2)], 12, origin=(cx, cy + 6, 0), mat=1); M.lathe([(2.7, zc + 14.0), (1.5, zc + 16.2), (0, zc + 19.5)], 12, origin=(cx, cy + 6, 0), mat=2); B.beam(M, (cx, cy + 6, zc + 19.3), (cx, cy + 6, zc + 21.4), .16, .16, 5); B.beam(M, (cx - .55, cy + 6, zc + 20.7), (cx + .55, cy + 6, zc + 20.7), .15, .15, 5)
    gx, gy = ox - 14, oy - 9; zg = float(g(gx, gy)); block(gx, gy, 9.5, 7, 7.6, 4.8, 5, ops=[(.5, 0., 3.4, 4.2), (.2, 5.4, .7, .9), (.8, 5.4, .7, .9)], z0=zg); M.obj("town_walls", mt, c, smooth_angle=30)
    for i in range(26):                                                            # low town houses inside the bank
        a = r.uniform(0, 6.28); q = r.uniform(.35, .84); x, y = ox + 84 * q * math.cos(a), oy + 42 + 46 * q * math.sin(a)
        if X0 - 9 < x < X1 + 8 and Y0 - 8 < y < Y1 + 6 or math.hypot(x - gx, y - gy) < 12: continue
        cottage(c, (x, y, float(g(x, y)) + .3), r.uniform(-.6, .6) + r.choice((0, 1.57)), 40 + i, False).scale = (1.15,) * 3
    for i in range(70): x, y = ox + r.uniform(-420, 420), oy + r.uniform(110, 420); tree(c, "oak", (x, y, float(g(x, y)) - .3), r.uniform(1.1, 2.), seed=i, far=True)
    tufts(c, g, spray(r, 5200, 46, 2, 90, 1.7, lambda x, y: near_path(x, y, P) > 3.), .42, blades("grass_town", (.095, .100, .034), (.30, .26, .115)), 8, 8); range_(c, 1700, -2400, 2400, 520, 17, (.09, .11, .12)); s.at.update(gun=(ox - 40, oy - 7.5, float(g(ox - 40, oy - 7)) + 4.0), road=P, gate=(gx, gy - 4))
    if puff:
        import shotlib as SL
        x, y, z = s.at["gun"]; flash(c, (x, y - .5, z), puff, 5, .8, (0, 0, 4), smoke_=False); SL.smoke(c, [(x + dx, y - 3 - k, z + dz, q, v, d, puff + e) for k, (dx, dz, q, v, d, e) in enumerate(((0, .6, 7., .8, .95, 0), (3.4, 2.2, 9.5, .9, .95, 1), (-3.2, 2.0, 9., .6, .95, 2), (1., 5.6, 12., 1.1, .8, 4)))], (0, 0, 4), F, (1., .985, .95), 1.02)
    return s


# ------------------------------------------------------------------ the field
def _field_ground(x, y): x, y = np.asarray(x, float), np.asarray(y, float); return 1.5 * fbm(x / 150, y / 190, 41, 2) * sm(np.hypot(x, y), 25, 120) + .07 * fbm(x / 6, y / 6, 6, 3) * sm(np.abs(x - _lane(y)), 1.2, 4) - .06 * np.exp(-((np.abs(x - _lane(y)) - .75) / .28) ** 2)
def _lane(y): return 2.2 * np.sin(np.asarray(y, float) / 31 + .4) - .9


def fog_field(c, F, near=55., flowers=False, count=5200, seed=6, layers=1.):
    """layers = weight of the nearer rows of uprights in front of the far field: 1 = s51 (from 25 m, tall and dark), below 1 = fewer, thinner, only from 44 m, 0 = none."""
    near = max(45., near); g = _field_ground; s = Set("fog", g, road=_lane); r = random.Random(seed); s.at["road"] = [(float(_lane(y)), y) for y in range(-10, 200, 5)]
    if flowers: s.air.update(rho=1 / 80)
    road = lambda X, Y: 1.05 - np.minimum(np.abs(np.abs(X - _lane(Y)) - .75) / .42, 9) + .15
    sheet(c, "ground", g, axis(-700, 700, 14, .22 if flowers else .8, 1.10), axis(-20, 900, 16, .22 if flowers else .8, 1.10), soil("field", ((.130, .150, .088), (.200, .205, .125), (.225, .200, .155)), .06, 1.3 if flowers else .5), road if flowers else (lambda X, Y: .8 * road(X, Y)))
    # the uprights: bare, thin, uneven; loose rows, thinning out; nothing is ever attached to one
    n = 5; v, f, nr = [], [], []; k = 0; tries = 0; ring = [(math.cos(6.283 * i / n), math.sin(6.283 * i / n)) for i in range(n)]; half = lambda y: 30 + y * .66
    while k < count and tries < 90000:
        tries += 1; y = near + (620 - near) * r.random() ** .72; x = r.uniform(-1, 1) * half(y)
        if math.hypot(x, y) < near or abs(x - float(_lane(y))) < 3.5 + 4 * r.random(): continue
        y = round(y / 7.) * 7. + r.gauss(0, 1.5)
        if y < near or fbm(x / 34, y / 34, 51, 2) < -.42: continue
        z = float(g(x, y)); h = r.uniform(3.4, 5.4) * (1 + .10 * vnoise(x / 60, y / 60, 9)); q = r.uniform(.030, .046); lx, ly = r.gauss(0, .035) * h, r.gauss(0, .035) * h; b = len(v)
        for t, w in ((0, 1.), (1, .55)): v += [(x + lx * t + q * w * a, y + ly * t + q * w * e, z - .3 + (h + .3) * t) for a, e in ring]
        f += [(b + i, b + (i + 1) % n, b + n + (i + 1) % n, b + n + i) for i in range(n)]; k += 1
    r2 = random.Random(seed + 40)
    for y0, y1, cnt, h0, h1, q0, q1 in ((25, 42, 26, 6.6, 8.4, .055, .068), (44, 76, 120, 5.6, 7.6, .052, .066), (76, 135, 560, 4.6, 6.4, .050, .064), (135, 230, 900, 4.2, 5.8, .055, .070)):
        if layers <= 0 or (layers < 1 and y0 < 40): continue
        m_ = max(1, int(cnt * layers)); w_ = .60 + .40 * layers
        for i in range(m_):
            y = r2.uniform(y0, y1); x = ((i + r2.random()) / m_ * 2 - 1) * (4 + y * .66)
            if abs(x - float(_lane(y))) < 3. + 2.5 * r2.random(): continue
            z = float(g(x, y)); h = r2.uniform(h0, h1); q = r2.uniform(q0, q1) * w_; lx, ly = r2.gauss(0, .022) * h, r2.gauss(0, .022) * h; b = len(v)
            for t, w in ((0, 1.), (1, .6)): v += [(x + lx * t + q * w * a, y + ly * t + q * w * e, z - .3 + (h + .3) * t) for a, e in ring]
            f += [(b + j, b + (j + 1) % n, b + n + (j + 1) % n, b + n + j) for j in range(n)]
    me = bpy.data.meshes.new("uprights"); me.from_pydata(v, [], f)
    def up(nm): m, n_ = kit._start(nm); n_("ShaderNodeOutputMaterial", Surface=n_("ShaderNodeEmission", Color=(.070, .072, .074, 1), Strength=1.).outputs[0]); return m
    me.materials.append(_memo("upright", up)); o = bpy.data.objects.new("uprights", me); c.objects.link(o); s.at["uprights"] = o
    gm = blades("grass_field", (.085, .105, .058), (.270, .285, .175)); off = lambda x, y: abs(abs(x - float(_lane(y))) - .75) > .30
    if not flowers: tufts(c, g, spray(r, 5200, 62, 6, 95, 1.5, off), .42, gm, 3, 8); return s
    tufts(c, g, spray(r, 9000, 26, .3, 46, 2.0, off), .17, gm, 3, 14, .15, fine=.0045); tufts(c, g, spray(r, 420, 13, 2.2, 20, 1.3, off), .42, blades("grass_tall", (.15, .15, .085), (.36, .34, .215)), 4, 5, .10, fine=.004)
    for nm, col, eye, cnt, hh, pet, sz in (("camomile", (.74, .74, .69), (.52, .40, .10), 420, .27, 11, .021), ("cornflower", (.17, .23, .46), (.11, .11, .27), 150, .36, 9, .020), ("sage", (.27, .20, .37), (.22, .16, .31), 110, .34, 0, 0)):
        X_ = W.Scatter(); Y_ = W.Scatter(); Z_ = W.Scatter()
        for (x, y) in spray(r, cnt // 9, 8, 1.6, 15, 1.4, off):                      # they grow in patches
            for _ in range(9):
                a, b = x + r.gauss(0, .30 + y * .02), y + r.gauss(0, .35 + y * .02)
                if b < 1.3 or not off(a, b): continue
                h = hh * r.uniform(.7, 1.2); z = float(g(a, b)); lx, ly = r.gauss(0, .06), r.gauss(0, .06); w = .0035; Z_.add((np.array([(-w, 0, 0), (w, 0, 0), (lx + w, ly, h), (lx - w, ly, h)]), np.array([(0, 1, 2), (0, 2, 3)])), (a, b, z), tint=.3)
                if pet:
                    tl = np.array([(0., 0, 0)] + [q for i in range(pet) for q in ((sz * 1. * math.cos(6.283 * (i - .36) / pet), sz * 1. * math.sin(6.283 * (i - .36) / pet), .003), (sz * 1. * math.cos(6.283 * (i + .36) / pet), sz * math.sin(6.283 * (i + .36) / pet), .003))]); ff = np.array([(0, 2 * i + 1, 2 * i + 2) for i in range(pet)]); from mathutils import Matrix; Q = Matrix.Rotation(r.uniform(.2, .8), 3, "X") @ Matrix.Rotation(r.uniform(0, 6), 3, "Z"); X_.add((tl, ff), (a + lx, b + ly, z + h), Q, r.uniform(.8, 1.25), r.uniform(.5, 1.))
                    e = np.array([(sz * .34 * math.cos(1.047 * i), sz * .34 * math.sin(1.047 * i), .007) for i in range(6)]); Y_.add((e, np.array([(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)])), (a + lx, b + ly, z + h), Q, 1., .7)
                else:
                    for i in range(16): t = .45 + .55 * i / 16; q = r.uniform(0, 6.28); d = .013 * (1.4 - t); X_.add((np.array([(0, 0, 0), (d * math.cos(q) + .004, d * math.sin(q), .012), (d * math.cos(q) - .004, d * math.sin(q), .012)]) * 1.5, np.array([(0, 1, 2)])), (a + lx * t, b + ly * t, z + h * t), None, 1., r.random())
        X_.obj(nm, [blades(nm, [q * .72 for q in col], col, 1.)], c); Y_.obj(nm + "_eye", [blades(nm + "_eye", eye, eye, 1.)], c); Z_.obj(nm + "_stem", [gm], c)
    return s


# ------------------------------------------------------------------ the river camp
def tent(c, loc, rot=0., r_=2.2, h=2.6, seed=0, tone=(.50, .44, .34)):
    """Plain round soldier's tent, a STAND-IN: use build_camp when it exists."""
    M = kit.Mesh(); n = 20; r = random.Random(seed); wall_ = .85
    def P(i, t):
        a = 6.283 * i / n + .16; pull = .05 * math.cos(i * PI) * math.sin(PI * min(1, t))
        if t <= 1: q, z = r_ * (1.05 - .05 * t), wall_ * t
        else: u = t - 1; q, z = r_ * (1 - u) ** 1.12 + .03, wall_ + (h - wall_) * u ** .95
        return ((q + pull * r_ * .4) * math.cos(a), (q + pull * r_ * .4) * math.sin(a), z)
    ts = [0, .5, 1, 1.15, 1.4, 1.7, 2.]; d = int(n * .75)
    for a, b in zip(ts, ts[1:]):
        for i in range(n):
            if i == d and b <= 1.41: M.face([P(i, a), P(i + 1, a), P(i + 1, b), P(i, b)], 1); continue
            M.face([P(i, a), P(i + 1, a), P(i + 1, b), P(i, b)], 0)
    _stick(M, (0, 0, h - .3), (0, 0, h + .30), .035, .03, 2, 6)
    for i in range(0, n, 2): q = P(i, 1); a = math.atan2(q[1], q[0]); B.rope(M, q, (q[0] + 1.1 * math.cos(a), q[1] + 1.1 * math.sin(a), .02), .009, .04, 4, 2, 2); _stick(M, (q[0] + 1.12 * math.cos(a), q[1] + 1.12 * math.sin(a), -.05), (q[0] + 1.17 * math.cos(a), q[1] + 1.17 * math.sin(a), .16), .02, .02, 2, 4)
    o = M.obj("tent_standin", [plainmat("canvas_%d" % (seed % 3), tuple(q * (.86, 1., .72)[seed % 3] for q in tone), .95, .14, 1.2, .35), plainmat("void", (.006, .005, .005)), B.M_("dark")], c, smooth_angle=22); o.location = loc; o.rotation_euler.z = rot; return o


def _bank_edge(y): return 13.5 + 5 * np.sin(np.asarray(y, float) / 23) + .11 * np.asarray(y, float)
def riverside(c, F):
    """River on the right (x > about 15), camp on the left and far. The sun stands low on the left."""
    g = lambda x, y: .55 + .14 * fbm(np.asarray(x) / 9, np.asarray(y) / 9, 3) + 1.1 * sm(-np.asarray(x), 14, 70) - 1.7 * sm(np.asarray(x) - _bank_edge(y), -3.2, 1.6) + 2.4 * sm(np.asarray(x) - _bank_edge(y), 70, 90); s = Set("bank", g, line=[(-1.5, 9), (.5, 14), (1.5, 19), (1.0, 24), (-1, 29)], awning=(-6.5, 30)); r = random.Random(15)
    P = [(-4, -20), (-1.5, 9), (1, 18), (-1, 30), (-8, 48), (-20, 90)]; sheet(c, "ground", g, axis(-420, 480, 30, .5), axis(-20, 900, 40, .5, at=10), soil("bank_ground", ((.070, .100, .030), (.135, .150, .055), (.215, .165, .110))), lambda X, Y: np.maximum(1.05 - near_path(X, Y, P) / 2.8, .9 * sm(X - _bank_edge(Y), -2.6, -.6)))
    water(c, axis(8, 130, 20, 2., 1.2, 20, at=20), axis(-20, 900, 40, 3., 1.2, 40, at=10), 0., (.035, .055, .050), .13, .06, (-.05, .35)); dry = lambda x, y: x < float(_bank_edge(y)) - 1.4 and near_path(x, y, P) > 1.7
    tufts(c, g, spray(r, 6800, 34, 1, 70, 1.6, dry), .27, blades("grass_bank", (.060, .100, .024), (.21, .235, .080)), 9); E_ = [(float(_bank_edge(y)) + r.gauss(-.2, .45), y) for y in (r.uniform(3, 85) for _ in range(2400)) if fbm(y / 7, 2, 61, 2) > -.12]; tufts(c, lambda x, y: g(x, y) - .05, E_, 1.75, blades("reeds", (.085, .110, .040), (.30, .29, .135)), 10, 6, .16)
    for i, (x, y, k) in enumerate(((10.5, 23, 1.05), (15.5, 47, 1.25), (12.5, 74, 1.2), (20, 101, 1.3), (-31, 52, 1.2))): tree(c, "willow", (x, y, float(g(x, y)) - .1), k, seed=i)
    for i in range(60): x, y = r.choice((r.uniform(-240, -60), r.uniform(115, 260))), r.uniform(60, 420); tree(c, r.choice(("oak", "willow")), (x, y, float(g(x, y)) - .2), r.uniform(1., 1.8), seed=i, far=True)
    import build_camp as K
    for i in range(44):
        for _ in range(60):
            x, y = r.uniform(-60, 4), r.uniform(26, 150)
            if near_path(x, y, P) > 4.4 and x < float(_bank_edge(y)) - 9 and all(math.hypot(x - a, y - b) > 6.8 for a, b in s.at.setdefault("tents", [])): s.at["tents"].append((x, y)); K.tent(c, r.choice(("bell", "bell", "bell2", "low")), (x, y, float(g(x, y))), -90 + r.uniform(-50, 40), 0., r.choice(((.52, .47, .37), (.40, .39, .36), (.30, .23, .155), (.46, .41, .31))), lod=0 if y < 50 else 1, seed=r.random()); break
    range_(c, 1000, -1500, 1500, 260, 23, (.09, .12, .11)); return s


# ================================================================== previews
def _cam(loc, tgt, lens): return kit.camera(loc, tgt, lens)


def v_village(c, F):
    import build_cast as C
    s = village(c, F); g = s.ground; q = lambda x, y: (x, y, float(g(x, y))); S.spawn(c, "villager", "lead", q(-1.0, -1.6), 262, 8, 2); cow(c, q(-.1, .2), 268, "walk", F)
    for x, y, h, v, a, ph in ((-2.7, 3.9, 160, 1, "carry", 9), (-5.7, 4.4, 20, 3, "wait", 0), (3.9, 7.0, 210, 4, "talk", 30), (3.0, 6.3, 30, 6, "wait", 12), (-2.2, 8.2, 250, 7, "wait", 50)): S.spawn(c, "villager", a if a in C.CLIPS else "wait", q(x, y), h, ph, v)
    e = s.finish(); _cam((-3.4, -10.5, 1.7), (.8, 5.5, 1.65), 30); return e
def v_burnt(c, F): s = village(c, F, True); e = s.finish(); _cam((2.6, -9.5, 1.15), (-.2, 9, 2.2), 26); return e
def v_track(c, F):
    import build_cast
    s = track(c, F); g = s.ground; q = lambda x, y: (x, y, float(g(x, y))); cart(c, q(-4.2, 25), R(103)); cow(c, q(-5.6, 20.5), 105)
    for x, y, h, v, ph in ((-2.0, 21.4, -50, 1, 5), (-1.35, 21.1, -46, 6, 40), (-2.9, 20.4, -44, 2, 22), (-1.7, 23.4, -55, 5, 60), (-2.6, 24.6, -50, 4, 33)): S.spawn(c, "villager", "still", q(x, y), h, ph, v)
    e = s.finish(); _cam((-4.2, 6.5, float(g(-4.2, 6.5)) + 3.0), (24, 62, -9), 30); return e
def v_host(c, F):
    s = plain(c, F, "noon", False); C_ = (0, -8, 15.); h = river_of_men(c, [(150, 900), (60, 640), (118, 470), (44, 330), (66, 235), (24, 160), (27, 105), (44, 62), (58, 30)], F, s.ground, C_, grow=.002); dust_over(c, h, F, C_, (.80, .70, .52), .30, near=60); e = s.finish(); _cam(C_, (8, 130, 0), 70); return e
def v_turn(c, F):
    s = plain(c, F, "evening", False); C_ = (4, -6, 6.5); h = river_of_men(c, [(-150, 620), (-60, 420), (-86, 270), (-34, 160), (-30, 92), (-12, 48), (8, 34), (24, 48), (30, 84), (70, 150), (90, 260)], F, s.ground, C_, head=760); dust_over(c, h, F, C_, (1., .52, .18), .34, near=30); e = s.finish(); _cam(C_, (-1, 60, 1.5), 40); return e
def v_well(c, F):
    s = well(c, F); g = s.ground; [S.spawn(c, k, "idle", (x, y, float(g(x, y))), a, i * 13, i % 3) for i, ((x, y, a), k) in enumerate(zip(s.at["round"], ("janissary", "azap", "janissary", "azap", "janissary")))]; S.crowd(c, "azap", "idle", (-26, 22, 26, 60), 60, 4, 250, g, lod=1); S.crowd(c, "janissary", "idle", (-30, 60, 30, 120), 90, 5, 250, g, lod=1); e = s.finish(); _cam((3.6, -6.2, .55), (-.5, 2.2, 1.75), 27); return e
def v_noon(c, F): s = plain(c, F); e = s.finish(); _cam((15, -6, 5.0), (-24, 86, 1.0), 55); return e
def v_evening(c, F): s = plain(c, F, "evening"); e = s.finish(); _cam((9, 2, 1.7), (-12, 62, 4.0), 42); return e
def v_dusk(c, F):
    import build_cavalry as H
    s = plain(c, F, "dusk", False); r = random.Random(1); men = []
    for i in range(12): m = H.one("carry_o" if i % 2 else "carry_o2", coat=i % 8); m.update(x=-13 + i * 2.6 + r.uniform(-.5, .5), y=9.6 + (i % 3) * 2.1 + r.uniform(-.4, .4), horse=None); men.append(m)
    H.ride(c, men, F, acts=("led",), ground=s.ground); e = s.finish(); _cam((1.5, -1.5, 1.45), (-.6, 12, 1.35), 38); return e
def v_feet(c, F): s = feet(c, F); e = s.finish(); _cam((.4, -.9, .30), (-.9, 4.2, .42), 48); return e
def v_pass(c, F): s = mountain_pass(c, F); e = s.finish(); _cam((-.8, -7, float(s.ground(-.8, -7)) + 2.4), (1.5, 60, 14.5), 27); return e
def v_river(c, F): s = river(c, F, flashes=(max(2, F // 2), F + 20)); e = s.finish(); _cam((3, 0, 2.6), (-2, 60, 2.2), 32); return e
def v_town(c, F): s = town(c, F, puff=max(2, F // 2 - 14)); e = s.finish(); _cam((-6, 0, 6.5), (2, 230, 13), 50); return e
def v_fog(c, F): s = fog_field(c, F); e = s.finish(); _cam((0, -4, 2.9), (0, 120, 11.5), 32); return e
def v_flowers(c, F): s = fog_field(c, F, flowers=True, near=48); e = s.finish(); _cam((1.0, -.5, .62), (-.2, 14, 1.25), 32); return e
def v_bank(c, F):
    import build_cast
    s = riverside(c, F); g = s.ground; r = random.Random(3); q = lambda x, y: (x, y, float(g(x, y)))
    for i, (v, x, y) in enumerate(((1, -.6, 11.5), (5, -.1, 12.1), (7, .3, 13.6), (4, .9, 15.0), (0, 1.2, 16.7), (1, 1.5, 18.2), (3, .7, 19.6), (2, 1.4, 21.5), (4, .4, 23.4), (0, 0, 25.5))): S.spawn(c, "villager", "wait", q(x + r.gauss(0, .2), y), 95 + r.gauss(0, 18), r.randrange(60), v)
    S.spawn(c, "ottoman_standard", "idle", q(-4.6, 29), 270); S.spawn(c, "janissary", "wait", q(-2.8, 28), 270, 20); e = s.finish(); _cam((3.4, 2.5, 2.2), (.8, 30, 2.1), 33); return e


VIEWS = {k[2:]: v for k, v in globals().items() if k.startswith("v_")}
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; fr = int(a[1]) if len(a) > 1 else 60; w, h = (int(a[2]), int(a[3])) if len(a) > 3 else (960, 540); import shotlib as SL, traceback
    os.makedirs(os.path.join(kit.EP, "review", "land"), exist_ok=True)
    for name in (VIEWS if a[0] == "all" else a[0].split(",")):            # several views in one queue slot; "fog@" = 1080p, three frames running
        if name.endswith("@"): name, w, h = name[:-1], 1920, 1080
        try:
            kit.reset(); S._lib.clear(); _TREES.clear(); B._CACHE.clear(); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, 120; t = time.time(); exp = VIEWS[name](kit.collection("shot"), 120); SL._eevee(); name in ("river", "bank") and B.water_reflections(); print(f"BUILD {name} {time.time() - t:.1f}s", flush=True)
            for f in ((fr,) if w < 1900 else (fr, fr + 1, fr + 2)): sc.frame_set(f); kit.render(f"land/{name}_{f:03d}" + ("_1080" if w > 1900 else ""), w, h, 12, exp)
        except Exception: print("FAILED", name); traceback.print_exc()
