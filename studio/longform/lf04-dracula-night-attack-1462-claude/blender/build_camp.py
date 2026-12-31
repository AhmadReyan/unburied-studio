"""LF04 the Ottoman camp, 17 June 1462: tents lit from inside, the red complex in its ring, ministers' pavilions, forest edge, sky.

    import build_camp as K                              # after shotlib; kit.HAZE is set by K.light()
    exp = K.light("night")                              # "night" (no moon) | "moon" | "dawn" | "day" | "evening". ALWAYS FIRST.
    P = K.camp(c, cam=[(x, y), ...], F=F)               # cam = the places the camera passes: detail falls with the distance to them
    cam_move(...); return exp

LAYOUT (metres; the sultan is at 0,0; +Y north, away from the forest). P = K.plan() gives the same numbers without building anything:
    P.red       [(x, y, heading, kind)]     three great red tents (tops 8.9 / 8.2 m) and fifteen small ones, inside P.screen
    P.screen    [(x, y), ...]               red cloth screen 2.3 m high, 58 x 46 m, one gate at P.gate = (0, -19) facing south
    P.ring      dict(r=(41, 48, 55), tents=[(x, y, heading)], gap=(x, y))      janissary tents, three circles; the way in is due south, 8 m wide
    P.ministers [(x, y, heading, name)]     pale pavilions OUTSIDE the ring: "A" (0, -112) and "B" (42, -121) are the two that Vlad hits;
                                            "C" (-113, 24), "D" (96, 74). Tops 6.9 m. Doors face the lane (south) for A and B.
    P.lanes     dict(name=[(x, y), (x, y)]) clear ground 16 m wide: "south" from the forest straight to minister A (the attack),
                                            "west" (the market), "east", "north"; "ringroad" is a clear circle, radius 62 to 86
    P.market, P.camels, P.horses            boxes (x0, y0, x1, y1)
    P.edge(x)   -> y of the forest edge (about -405); trees stand at y < P.edge(x). The open slope between -335 and the trees climbs 9 m.
    P.fires     [(x, y)]     P.tents  [dict(kind, x, y, h, ...)] every tent (about 13,000: staging, not a count)
    P.moon_az = -42 (south-east), P.moon_elev = 4..7 when it rises in s41
    ground(x, y) -> height. Flat 0 within 330 m of the sultan, so close scenes need no ground function.
heading = the way the door faces, degrees from +X, as for soldiers.

FUNCTIONS
    light(name, **over)                     sky, haze, weak shadow light; returns the exposure
    camp(c, cam, F, night=None, lights=None, mood=0., lod=(45, 150), reach=1500, forest_=True, animals_=True, market_=True, fires_=True, skip=None, cut=None, posts=())
        posts   torches on poles: [(x, y[, first frame, scale, last frame])]
        lights  function(t) -> (on frame, off frame) for tent dict t.  Ready-made: wake(x, y, first, speed), asleep(first, last)
        mood    0 calm shadows on the cloth, 1 alarm (running, arms up), 2 a fight at both ends of the wall, its middle empty; or a function(t)
        skip    function(t) -> True to leave a tent out (your own hero tent goes there)
    tent(c, kind, loc, heading, lit=1., dye=None, on=, off=, mood=0., lod=0)       one tent. kinds: bell, bell2, low, minister, round, sultan, sultan_round, household
    collapsing(c, kind, loc, heading, start, ...)  the same tent; its poles are cut at frame `start` and it sinks to the ground in about 2.5 s
    furnish(c, loc, heading, kind)          rug, empty seat, cushions, tray and a burning lamp for an open tent
    flames, fires, torch_post, moon, stars, forest, tree, camel, horse, stall, screen, tufts        see each
    fire_light(material)                    lets any kit or soldier material receive the camp's painted firelight (done for soldiers by camp())
COST: no lamps at all. Light inside the cloth, men's shadows on it and firelight on the ground are calculated in the material.
SOURCES  research/visuals.md 1.1: red cloth with gold, household ring, ministers outside: ATTESTED. Everything about cut, ornament, the
  screen's colour, sizes, distances and numbers is ASSUMED. Ministers' plain pale cloth is our assumption (script D66).
"""
import math, os, random, sys, time
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector as V
import kit
import build_soldiers as S
PI = math.pi


# ------------------------------------------------------------------ layout (no Blender data is made here)
def _ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def ground_np(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); r = np.hypot(x, y * 1.0)
    z = 9 * _ss(-335, -425, y) + 7 * _ss(-425, -640, y)                                       # the wooded rise in the south
    far = np.clip(r - 430, 0, None) * _ss(-420, -150, y); z = z + .034 * far * _ss(0, 260, far)      # beyond, the plain tilts up a little: lamps to the horizon
    amp = _ss(330, 460, r) * 1.1
    return z + amp * (np.sin(x * .021 + 1) * np.cos(y * .017) + .5 * np.sin(x * .053 + y * .047))


def ground(x, y): return float(ground_np(x, y))
def edge(x): return -405 + 13 * math.sin(x / 71 + .6) + 8 * math.sin(x / 23 + 1) + 3.5 * math.sin(x / 9.1)


CREAM = [(.42, .36, .26), (.36, .30, .21), (.46, .41, .32), (.27, .215, .145), (.33, .305, .255), (.20, .155, .105), (.23, .22, .20)]
PALE = (.60, .565, .48); RED = (.33, .013, .012)
ORDINARY = ("bell", "bell2", "low", "round")
_plan = {}
def plan(seed=4):
    if seed in _plan: return _plan[seed]
    R = random.Random(seed); T = []
    def put(kind, x, y, h, dye, lit, group, s=1.): T.append(dict(kind=kind, x=x, y=y, h=h, dye=dye, lit=lit, group=group, s=s, seed=R.random())); return T[-1]
    red = [(0, 3, -90, "sultan"), (-15.5, 8.5, -78, "sultan_round"), (15.5, 7.5, -102, "sultan_round")]
    for i in range(15):
        a = math.radians(-14 + 208 * i / 14); red.append((23.0 * math.cos(a), 1.5 + 17.8 * math.sin(a), math.degrees(a) + 180, "household"))
    for x, y, h, k in red: put(k, x, y, h, RED, 1.25 if k != "household" else R.uniform(.8, 1.1), "red")
    scr = []
    for cx, cy, a0 in ((20, -10, -90), (20, 18, 0), (-20, 18, 90), (-20, -10, 180)):       # rounded rectangle, gate in the middle of the south side
        scr += [(cx + 9 * math.cos(math.radians(a0 + 90 * k / 6)), cy + 9 * math.sin(math.radians(a0 + 90 * k / 6))) for k in range(7)]
    scr = [(3.2, -19.)] + scr + [(-3.2, -19.)]
    ring = []
    for j, r in enumerate((41, 48, 55)):
        n = int(2 * PI * r / 6.15)
        for i in range(n):
            a = 2 * PI * (i + .5 * (j % 2)) / n - PI / 2; x, y = r * math.cos(a), r * math.sin(a)
            if y < 0 and abs(x) < 5.6: continue
            h = math.degrees(a) + (180 if j == 0 else 0); ring.append((x, y, h)); put("bell2", x + R.uniform(-.25, .25), y + R.uniform(-.25, .25), h + R.uniform(-7, 7), R.choice(CREAM[:3]), R.uniform(.35, .7) if R.random() < .62 else 0., "ring")
    mins = [(0, -112, -90, "A"), (42, -121, -96, "B"), (-113, 24, 170, "C"), (96, 74, 38, "D")]
    for x, y, h, nm in mins:
        put("minister", x, y, h, PALE, 1.05, "minister" + nm); a0 = math.radians(h)
        for k, (da, d) in enumerate(((180, 15), (125, 14.5), (-125, 14.5), (150, 21), (-150, 21))):
            a = a0 + math.radians(da); q = (x + d * math.cos(a), y + d * math.sin(a))
            if 64 < math.hypot(*q): put("round" if k == 0 else "bell", *q, h + R.uniform(-20, 20), PALE if k == 0 else R.choice(CREAM[:3]), R.uniform(.5, .8), "suite" + nm)
    market, camels, horses = (-236, -26, -150, 26), (165, -72, 238, -12), (52, -222, 128, -172)
    boxes = (market, camels, horses)
    lanes = dict(south=[(0, edge(0)), (0, -126)], west=[(-560, 0), (-86, 0)], east=[(86, 0), (560, 0)], north=[(0, 86), (0, 900)])
    def free(x, y):
        r = math.hypot(x, y)
        if r < 90 or (abs(x) < 9.5 and (y < -118 or y > 80)) or (abs(y) < 9.5 and abs(x) > 80): return False
        if any(b[0] - 5 < x < b[2] + 5 and b[1] - 5 < y < b[3] + 5 for b in boxes): return False
        return all(math.hypot(x - m[0], y - m[1]) > 30 for m in mins)
    fires = []; DX, DY = 104, 88
    for j in range(-5, 18):
        for i in range(-13, 14):                                  # quarters: each unit pitches its own rows at its own small angle
            cx, cy = i * DX, j * DY + 12; r = math.hypot(cx, cy)
            if r > 1500 or cy < -340: continue
            a = math.radians(R.uniform(-11, 11)); far = r > 480; sx, sy = (7.4, 11.5) if not far else (12.5, 19.); k = R.choices((0, 1, 2), (6, 2, 3))[0]; base = R.sample(CREAM, 3)
            nx, ny = int((DX - 9) / sx), int((DY - 9) / sy)
            for u in range(ny):
                for w in range(nx):
                    px, py = (w - (nx - 1) / 2) * sx + R.uniform(-.7, .7), (u - (ny - 1) / 2) * sy + R.uniform(-.9, .9)
                    x, y = cx + px * math.cos(a) - py * math.sin(a), cy + px * math.sin(a) + py * math.cos(a)
                    if R.random() < .07 or y < -338 + 10 * math.sin(x / 60) or not free(x, y): continue
                    if (w * 5 + u * 3) % 13 == 0 and R.random() < .8: fires.append((x, y)); continue
                    kind = ("bell", "low", "bell2")[k] if R.random() < .8 else "round" if R.random() < .12 else "bell"
                    put(kind, x, y, math.degrees(a) + (-90 if u % 2 else 90) + R.uniform(-9, 9), R.choice(base), R.uniform(.3, .85) if R.random() < .46 else 0., "camp", R.uniform(.92, 1.1))
    fires += [(R.choice((-1, 1)) * R.uniform(6, 9), y) for y in range(-320, -130, 34)] + [(x, y) for x, y in ((180, -43), (206, -40), (228, -46), (70, -199), (96, -204), (120, -198))] + [(q * math.cos(a), q * math.sin(a)) for a, q in ((a + R.uniform(-.16, .16), R.choice((60.5, 61.5, 63, 85, 88))) for a in np.linspace(0, 2 * PI, 15)[:-1] + .2)]
    _plan[seed] = NS(red=red, screen=scr, gate=(0, -19), ring=dict(r=(41, 48, 55), tents=ring, gap=(0, -48)), ministers=mins, lanes=lanes, ringroad=(62, 86), market=market, camels=camels, horses=horses,
                     edge=edge, fires=fires, tents=T, moon_az=-42., moon_elev=(4., 7.), ground=ground)
    return _plan[seed]


# ------------------------------------------------------------------ light and sky
LOOK = {  # haze colour, haze distance, sun (elev, az, strength, colour), sky ramp [(sine of elevation, colour)], exposure
    "night":   ((.0065, .0075, .013), 900., (40, 200, .22, (.42, .58, 1.)), [(0., (.0105, .0125, .021)), (.10, (.0045, .0062, .0125)), (.5, (.0016, .0026, .0062))], 1.0),
    "moon":    ((.0105, .0105, .015), 800., (15, -42, .42, (1., .70, .46)), [(0., (.022, .017, .018)), (.10, (.0075, .0085, .0145)), (.5, (.0022, .0034, .0075))], .95),
    "dawn":    ((.215, .235, .305), 1300., (5, 24, 2.3, (1., .66, .46)), [(0., (.30, .285, .33)), (.10, (.205, .235, .32)), (.6, (.070, .100, .175))], .15),
    "day":     ((.60, .64, .68), 3200., (52, 250, 4.4, (1., .93, .82)), [(0., (.80, .78, .72)), (.12, (.50, .60, .70)), (.6, (.15, .27, .47))], -.55),
    "evening": ((.66, .47, .31), 900., (11, 172, 4.6, (1., .66, .36)), [(0., (.90, .58, .32)), (.14, (.52, .46, .46)), (.6, (.14, .20, .33))], .05),
}
def light(name="night", **over):
    """Call before anything is built (haze is baked into every material). over: haze, dist, elev, az, strength, color, sky, exposure."""
    hz, dist, (el, az, st, col), ramp, exp = LOOK[name]; sc = bpy.context.scene; kit.HAZE = tuple(c / .75 for c in over.get("haze", hz)); kit.HAZE_DIST = over.get("dist", dist)
    o = kit.lighting(sun_elev=over.get("elev", el), sun_az=over.get("az", az), strength=over.get("strength", st), warm=over.get("color", col), sky=1.); o.data.angle = math.radians(3); o.data.shadow_maximum_resolution = .02
    t = sc.world.node_tree; r = next(n for n in t.nodes if n.type == "VALTORGB").color_ramp; ramp = over.get("sky", ramp)
    while len(r.elements) > 1: r.elements.remove(r.elements[-1])
    r.elements[0].position, r.elements[0].color = ramp[0][0], (*ramp[0][1], 1)
    for p, c in ramp[1:]: r.elements.new(p).color = (*c, 1)
    if name == "dawn":                                             # one low band of pink and gold in the east, the rest stays cold
        bg = next(n for n in t.nodes if n.type == "BACKGROUND"); n = kit._N(NS(node_tree=t)); d = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeTexCoord").outputs["Generated"]); a = math.radians(over.get("az", az)); src = bg.inputs[0].links[0].from_socket
        side = n.math("ADD", n.math("MULTIPLY", d.outputs[0], math.cos(a)), n.math("MULTIPLY", d.outputs[1], math.sin(a))); side = n("ShaderNodeMapRange", props={"interpolation_type": "SMOOTHSTEP"}, i0=side, i1=-.15, i2=1., i3=0., i4=1.).outputs[0]
        z = n.math("MAXIMUM", d.outputs[2], 0.); hue = n.mix(n("ShaderNodeMapRange", i0=z, i1=.015, i2=.13, i3=0., i4=1.).outputs[0], (1.05, .56, .235, 1), (.62, .30, .30, 1)); L_ = t.links.new; L_(n.mix(n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", z, -9.5)), side), src, hue), bg.inputs[0])
    sc["camp_lamps"] = float(over.get("lamps", 0.)); sc["camp_night"] = int(name in ("night", "moon")); return over.get("exposure", exp)


def mist(h=2.2, rho=.011, col=(.27, .28, .345), glow=(.86, .50, .33), az=24., thin=0., rough=1.6, clear=0.):
    """White ground mist below height h (metres), thickest where one looks through most of it, warm towards the sun. Call it LAST. rho per metre. clear = metres round the lens kept free."""
    a = math.radians(az)
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.get("nopatch") or m.get("misted") or m.surface_render_method == "BLENDED": continue          # smoke, dust and contact-shadow cards stay as they are
        out = next((x for x in m.node_tree.nodes if x.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs[0].is_linked: continue
        n = kit._N(m); s = out.inputs[0].links[0].from_socket; P = n("ShaderNodeNewGeometry"); D = n("ShaderNodeCameraData").outputs["View Distance"]; zp = n("ShaderNodeSeparateXYZ", i0=P.outputs["Position"]).outputs[2]; I = n("ShaderNodeSeparateXYZ", i0=P.outputs["Incoming"]); zc = n.math("ADD", zp, n.math("MULTIPLY", I.outputs[2], D))
        nz = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=P.outputs["Position"], Scale=(1, 1, 2.)).outputs[0], Scale=.028, Detail=2.).outputs[0]; H = n.math("ADD", h, n.math("MULTIPLY", n.math("SUBTRACT", nz, .5), 2 * rough)); lo, hi = n.math("MINIMUM", zp, zc), n.math("MAXIMUM", zp, zc)
        fr = n.math("DIVIDE", n.math("SUBTRACT", H, lo), n.math("MAXIMUM", n.math("SUBTRACT", hi, lo), .3), clamp=True); f = n.math("SUBTRACT", 1., n.math("EXPONENT", n.math("MULTIPLY", n.math("MAXIMUM", n.math("SUBTRACT", D, clear), 0.), n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", fr, rho), thin), -1.))))
        w = n.math("POWER", n.math("MAXIMUM", n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", I.outputs[0], math.cos(a)), n.math("MULTIPLY", I.outputs[1], math.sin(a))), -1.), 0.), 2.5); e = n("ShaderNodeEmission", Color=n.mix(n.math("MULTIPLY", w, .8), (*col, 1), (*glow, 1)), Strength=1.)
        n.t.links.new(n("ShaderNodeMixShader", i0=n.math("MULTIPLY", f, .96), i1=s, i2=e.outputs[0]).outputs[0], out.inputs[0]); m["misted"] = 1


def drv(n, expr):
    """An animated number for a shader, read from a driven scene property (a driven Value node recompiles the shader every frame)."""
    sc = bpy.context.scene; k = next((k for k in sc.keys() if k.startswith("w_") and sc.get("x" + k) == expr), None)
    if not k: k = f"w_{sum(q.startswith('w_') for q in sc.keys())}"; sc[k] = 0.; sc["x" + k] = expr; sc.driver_add(f'["{k}"]').driver.expression = expr
    return n("ShaderNodeAttribute", props={"attribute_name": k, "attribute_type": "VIEW_LAYER"}).outputs["Fac"]


def _mesh(name, vs, fs, mats=(), uv=None, mat=None, smooth=False, **attrs):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in vs], [], fs)
    if uv is not None: me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    for m in mats: me.materials.append(m)
    if mat is not None: me.polygons.foreach_set("material_index", mat)
    for k, v in attrs.items(): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32))
    if smooth: me.shade_smooth()
    me.update(); return me


def _ob(name, me, c, loc=(0, 0, 0), rz=0., s=1.):
    o = bpy.data.objects.new(name, me); c.objects.link(o); o.location = loc; o.rotation_euler.z = rz; o.scale = (s,) * 3; return o


def _emit(name, col, strength=1., blended=False):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; m["nopatch"] = 1; m.node_tree.nodes.clear(); n = kit._N(m); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeEmission", Color=(*col, 1), Strength=strength).outputs[0]); return m


def moon(c, cam, az=-42., elev=5., deg=2.6, F=1, rise=0., bright=1.0, tilt=205.):
    """The waning moon, about 70 % lit, low and orange. cam = camera position (the disc stands 4.5 km from it). tilt = direction on the disc, degrees
    counter-clockwise from right, towards which the lit side faces (205: down and left, assumed). Enlarged: the real one is 0.5 degrees."""
    m = bpy.data.materials.new("moon"); m.use_nodes = True; m["nopatch"] = 1; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m)
    p = n("ShaderNodeMapping", Vector=n("ShaderNodeTexCoord").outputs["UV"], Location=(-3, -3, 0), Scale=(6, 6, 1)).outputs[0]
    r = n("ShaderNodeVectorMath", props={"operation": "LENGTH"}, i0=p).outputs["Value"]; a = math.radians(tilt); q = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeVectorRotate", props={"rotation_type": "Z_AXIS"}, Vector=p, Angle=-a).outputs[0])
    lim = n.math("MULTIPLY", n.math("SQRT", n.math("MAXIMUM", n.math("SUBTRACT", 1., n.math("MULTIPLY", q.outputs[1], q.outputs[1])), 0.)), -.40)          # terminator ellipse: 70 % of the disc is lit
    lit = n("ShaderNodeMapRange", i0=n.math("SUBTRACT", q.outputs[0], lim), i1=-.03, i2=.17, i3=0., i4=1.).outputs[0]
    maria = n.ramp(n("ShaderNodeTexNoise", Vector=p, Scale=1.6, Detail=5., Roughness=.6).outputs[0], .40, .62); col = n.mix(maria, (.55, .145, .028, 1), (1., .36, .092, 1))
    disc = n("ShaderNodeMapRange", i0=r, i1=.985, i2=1.0, i3=1., i4=0.).outputs[0]; al = n.math("MULTIPLY", disc, n.math("ADD", .02, n.math("MULTIPLY", lit, .98)))
    halo = n.math("MULTIPLY", n.math("POWER", n.ramp(r, 3., .8), 3.), .035); e = n("ShaderNodeEmission", Color=col, Strength=n.math("MULTIPLY", lit, bright)); h = n("ShaderNodeEmission", Color=(1., .42, .15, 1), Strength=halo)
    s = n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent").outputs[0], i1=h.outputs[0]).outputs[0], i2=e.outputs[0]); n("ShaderNodeOutputMaterial", Surface=s.outputs[0])
    o = _ob("moon", _mesh("moon", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], [m], [0, 0, 1, 0, 1, 1, 0, 1]), c); o.visible_shadow = False; R = 4500.; o.scale = (R * math.radians(deg) / 2 * 3,) * 3
    for f, el in ((1, elev - rise), (F, elev)):
        A, E = math.radians(az), math.radians(el); q = V((math.cos(A) * math.cos(E), math.sin(A) * math.cos(E), math.sin(E))); o.location = V(cam) + q * R; o.rotation_euler = (-q).to_track_quat("Z", "Y").to_euler()
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    return o


def stars(c, cam=(0, 0, 0), n=2600, bright=1., seed=2, size=1.):
    """Fixed points of light 5 km from cam. size 1 = about two pixels at 35 mm and 1080p; for longer lenses pass 35 / lens."""
    R = np.random.default_rng(seed); vs, fs, br = [], [], []; C = V(cam)
    for _ in range(n):
        z = R.uniform(.03, 1) ** .9; a = R.uniform(0, 2 * PI); q = V((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z))
        if abs((math.degrees(a) + 42 + 180) % 360 - 180) < 2.2 and z < .26: continue                      # none shines through the dark part of the moon
        b = min(1., .09 * R.pareto(1.5) + .05) * min(1, z * 5)
        X = q.cross(V((0, 0, 1))).normalized(); Y = X.cross(q); s = (2.9 + 3.6 * b) * size; k = len(vs); vs += [C + q * 5000 + X * s, C + q * 5000 + Y * s, C + q * 5000 - X * s, C + q * 5000 - Y * s]; fs.append((k, k + 1, k + 2, k + 3)); br += [b] * 4
    m = bpy.data.materials.new("stars"); m.use_nodes = True; m["nopatch"] = 1; m.node_tree.nodes.clear(); N = kit._N(m)
    N("ShaderNodeOutputMaterial", Surface=N("ShaderNodeEmission", Color=(.78, .87, 1., 1), Strength=N.math("MULTIPLY", N("ShaderNodeAttribute", props=dict(attribute_name="br")).outputs["Fac"], 1.3 * bright)).outputs[0])
    o = _ob("stars", _mesh("stars", vs, fs, [m], br=br), c); o.visible_shadow = False; return o


# ------------------------------------------------------------------ pictures made once: shadows of men, gold work
def _image(name, rgba, color="Non-Color", half=True):
    h, w = rgba.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True); im.colorspace_settings.name = color; im.use_half_precision = half
    im.pixels.foreach_set(rgba.astype(np.float32).ravel()); im.update(); im.pack(); return im


def _blur(a, k):
    for ax in (0, 1):
        for _ in range(2): a = sum(np.roll(a, i, ax) for i in range(-k, k + 1)) / (2 * k + 1)
    return a


CELL, CM, COLS, ROWS = 144, 2.5, 16, 4            # 2.5 m to a cell; rows: 0 walk, 1 run, 2 weapon raised, 3 still poses
def shadow_atlas():
    im = bpy.data.images.get("camp_shadows")
    if im: return im
    out = np.zeros((ROWS * CELL, COLS * CELL)); px = CELL / CM
    def tri(img, P):
        for a, b, c in P:
            x0, x1 = max(0, int(min(a[0], b[0], c[0]))), min(CELL - 1, int(max(a[0], b[0], c[0])) + 1); y0, y1 = max(0, int(min(a[1], b[1], c[1]))), min(CELL - 1, int(max(a[1], b[1], c[1])) + 1)
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if x1 < x0 or y1 < y0 or abs(d) < 1e-9: continue
            Y, X = np.mgrid[y0:y1 + 1, x0:x1 + 1]; u = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d; w = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d
            img[y0:y1 + 1, x0:x1 + 1] |= (u > -.02) & (w > -.02) & (u + w < 1.02)
    def man(kind, v, act, f, view):
        F = S.Fig(.5, True); S.man(F, kind, v, act, f); P = np.concatenate(F.v); h = P[:, 0] if view == "side" else P[:, 1]; Q = np.stack([(h + CM / 2) * px, P[:, 2] * px], 1); img = np.zeros((CELL, CELL), bool)
        tri(img, [(Q[p[0]], Q[p[i]], Q[p[i + 1]]) for p in F.f for i in range(1, len(p) - 1)]); return img
    def caps(parts):                                              # sitting figures: tapered capsules (x0, z0, r0, x1, z1, r1)
        Y, X = np.mgrid[0:CELL, 0:CELL]; X = (X + .5) / px - CM / 2; Y = (Y + .5) / px; img = np.zeros((CELL, CELL), bool)
        for x0, z0, r0, x1, z1, r1 in parts:
            d = (x1 - x0) ** 2 + (z1 - z0) ** 2 + 1e-9; t = np.clip(((X - x0) * (x1 - x0) + (Y - z0) * (z1 - z0)) / d, 0, 1); img |= np.hypot(X - x0 - t * (x1 - x0), Y - z0 - t * (z1 - z0)) < r0 + t * (r1 - r0)
        return img
    turban = lambda x, z: [(x - .07, z + .13, .085, x + .07, z + .13, .085), (x, z + .2, .06, x, z + .24, .04)]
    cap = lambda x, z: [(x, z + .08, .085, x - .03, z + .30, .06), (x - .03, z + .30, .06, x - .17, z + .16, .045)]
    def sit(hat, reach, bend=0.): b = .10 + bend; return [(-.12, .30, .19, b, .78, .17), (b, .80, .10, b + .05, .95, .06), (b + .06, 1.06, .105, b + .06, 1.10, .10), (-.15, .16, .15, .36, .17, .11), (.36, .17, .10, .05, .10, .09), (b, .80, .075, b + .22, .55, .06), (b + .22, .55, .055, *reach, .045)] + hat(b + .05, 1.07)
    front = lambda hat: [(0, .28, .22, 0, .80, .17), (-.17, .82, .08, .17, .82, .08), (0, 1.06, .105, 0, 1.1, .10), (-.42, .15, .11, .42, .15, .11), (-.2, .8, .075, -.33, .5, .06), (-.33, .5, .055, -.12, .33, .05), (.2, .8, .075, .33, .5, .06), (.33, .5, .055, .12, .33, .05)] + hat(0, 1.07)
    still = [caps(sit(turban, (.42, .62))), caps(sit(cap, (.50, .82), .04)), caps(front(turban)), caps(front(cap)), man("azap", 0, "idle", 0, "side"), man("azap", 1, "idle", 0, "front"), man("janissary", 0, "idle", 0, "side"), man("janissary", 1, "idle", 20, "front"),
             caps(sit(turban, (.55, 1.0))), caps(sit(cap, (.40, .45), .12)), man("gunner", 0, "idle", 0, "side"), man("azap", 2, "idle", 30, "side")]
    still += still[4:8]
    for i in range(COLS):
        for r, img in enumerate((man("azap", 0, "march", i * 2, "side"), man("azap", 1, "run", int(i * 22 / 16), "side"), man("janissary", 0, "attack", int(i * 40 / 16), "side"), still[i])):
            out[r * CELL:(r + 1) * CELL, i * CELL:(i + 1) * CELL] = _blur(np.pad(img.astype(float), 6), 1)[6:-6, 6:-6]
    a = np.repeat(np.clip(out, 0, 1)[..., None], 4, 2); a[..., 3] = 1; return _image("camp_shadows", a)


def gold_work():
    """Stitched ornament, our own design. Left half: a roof gore (u across, v from the eave to the peak); right half: a wall panel. R = gold, G = darker appliqué."""
    im = bpy.data.images.get("camp_gold")
    if im: return im
    N = 768; Y, X = np.mgrid[0:N, 0:N]; u, v = (X + .5) / N, (Y + .5) / N; x = u - .5
    st = lambda d, w: np.clip(1 - np.abs(d) / w, 0, 1) ** .5                                  # a line of width w
    def rose(cx, cy, r, k, asp): a, b = (u - cx), (v - cy) * asp; d = np.hypot(a, b); t = np.arctan2(a, b); e = r * (.80 + .20 * np.cos(k * t)); return (((d < e) & (d > e * .80)) | (d < r * .22) | ((np.abs(d - r * .48) < r * .055)) | ((d < r * .72) & (d > r * .26) & (np.abs(np.sin(k * t / 2)) < .30 * (1 - d / r)))).astype(float)
    def drop(cx, cy, w, h): a = (u - cx) / w; b = (v - cy) / h; e = (1 - np.clip(b, 0, 1)) ** .8 * np.sqrt(np.clip((b + .28) / .28, 0, 1)); return ((np.abs(a) < e) & (np.abs(a) > e - .28) | (np.abs(a) < .18 * e)).astype(float) * (b < 1) * (b > -.28)
    a = np.maximum.reduce([st(np.abs(x) - .475, .022), st(np.abs(x) - .425, .010), st(v - .022, .010), st(v - .135, .008), st(v - .150, .004), rose(.5, .335, .27, 8, 3.2), rose(.5, .62, .20, 6, 4.2), rose(.5, .82, .20, 6, 7.)] + [drop(c, .055, .075, .07) for c in (.14, .32, .5, .68, .86)])
    d = np.maximum((v < .135) * 1., (np.hypot(x, (v - .335) * 3.2) < .20) * .8)
    ar = .30 * np.sqrt(np.clip(1 - np.clip((v - .56) / .27, 0, 1) ** 1.6, 0, 1)); arch = (v > .12) & (v < .83)
    b = np.maximum.reduce([st(np.abs(x) - .475, .020), st(np.abs(x) - ar, .024) * arch, st(np.abs(x) - ar * .86, .010) * arch, st(v - .105, .010), st(v - .02, .012), st(v - .90, .010), st(v - .985, .012), rose(.5, .50, .17, 8, 1.35), drop(.5, .67, .06, .10), drop(.5, .22, .085, .16)] + [drop(c, .925, .055, .05) for c in (.14, .32, .5, .68, .86)] + [rose(c, .062, .034, 6, 1.35) for c in (.1, .26, .42, .58, .74, .9)])
    e = ((np.abs(x) < ar) & arch) * 1.
    o = np.zeros((N, 2 * N, 4)); o[:, :N, 0], o[:, N:, 0], o[:, :N, 1], o[:, N:, 1] = a, b, d, e; o[..., 3] = 1; return _image("camp_gold", o)


# ------------------------------------------------------------------ painted firelight on the ground
GLOW = {}
def glow_maps(lamps, inner=(0, 0, 190.), outer=(0, 420, 1300.)):
    """lamps: (x, y, strength, radius, on, off). Two pictures: R = light, G = on frame, B = off frame (light-weighted means), read by every material."""
    for name, (cx, cy, half), N in (("camp_glow_in", inner, 1536), ("camp_glow_out", outer, 1536)):
        A = np.zeros((N, N, 3), np.float32); k = N / (2 * half)
        for x, y, s, r, on, off in lamps:
            r = max(r, 1.3 / k); w = 4.2 * r * k; px, py = (x - cx + half) * k, (y - cy + half) * k
            x0, x1, y0, y1 = max(0, int(px - w)), min(N, int(px + w) + 1), max(0, int(py - w)), min(N, int(py + w) + 1)
            if x0 >= x1 or y0 >= y1: continue
            Y, X = np.ogrid[y0:y1, x0:x1]; d = ((X + .5 - px) ** 2 + (Y + .5 - py) ** 2) / (r * k) ** 2; g = (s * np.clip(1 / (1 + d) ** 1.6 - .008, 0, None)).astype(np.float32); A[y0:y1, x0:x1] += np.stack([g, g * on, g * off], 2)
        out = np.ones((N, N, 4), np.float32); w = np.maximum(A[..., 0], 1e-9); out[..., 0] = A[..., 0]; out[..., 1] = np.where(A[..., 0] > 0, A[..., 1] / w, -999); out[..., 2] = np.where(A[..., 0] > 0, A[..., 2] / w, 9999)
        old = bpy.data.images.get(name)
        if old: old.pixels.foreach_set(out.ravel()); old.update()
        else: _image(name, out)
        GLOW[name] = (cx, cy, half)


def _switch(n, on, off, T=14.):
    fr = drv(n, "frame*1.0"); a = n("ShaderNodeMapRange", props={"interpolation_type": "SMOOTHSTEP"}, i0=n.math("SUBTRACT", fr, on), i1=0., i2=T, i3=0., i4=1.).outputs[0]
    return n.math("MULTIPLY", a, n("ShaderNodeMapRange", props={"interpolation_type": "SMOOTHSTEP"}, i0=n.math("SUBTRACT", fr, off), i1=0., i2=T, i3=1., i4=0.).outputs[0])


def _firelight(n, height=2.2):
    """Socket: light from the camp's fires and lit tents at this point, fading with height."""
    if "camp_glow_in" not in bpy.data.images: glow_maps([])
    P = n("ShaderNodeNewGeometry"); pos = P.outputs["Position"]; s = n("ShaderNodeSeparateXYZ", i0=pos); tot = None
    q = n("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=pos, i1=n("ShaderNodeVectorMath", props={"operation": "SCALE"}, i0=P.outputs["Normal"], Scale=.8).outputs[0]).outputs[0]; q = n("ShaderNodeSeparateXYZ", i0=q)      # look towards where the surface faces
    v = []
    for name in ("camp_glow_in", "camp_glow_out"):
        cx, cy, h = GLOW[name]; uv = n("ShaderNodeCombineXYZ", i0=n.math("DIVIDE", n.math("ADD", q.outputs[0], h - cx), 2 * h), i1=n.math("DIVIDE", n.math("ADD", q.outputs[1], h - cy), 2 * h)).outputs[0]
        v.append(n("ShaderNodeTexImage", props=dict(image=bpy.data.images[name], extension="CLIP"), Vector=uv).outputs[0])
    cx, cy, h = GLOW["camp_glow_in"]; far = n.math("MAXIMUM", n.math("ABSOLUTE", n.math("SUBTRACT", q.outputs[0], cx)), n.math("ABSOLUTE", n.math("SUBTRACT", q.outputs[1], cy))); c = n("ShaderNodeSeparateColor", i0=n.mix(n.ramp(far, h - 25, h - 3), v[0], v[1]))
    g = n.math("MULTIPLY", c.outputs[0], _switch(n, c.outputs[1], c.outputs[2])); z = n.math("DIVIDE", s.outputs[2], -height)
    return n.math("MULTIPLY", g, n.math("EXPONENT", n.math("MINIMUM", z, 0.)))


WARM = (1., .46, .17, 1)
def fire_light(m, k=1., height=2.2, rim=0.):
    """Add the painted firelight to a material made by kit or build_soldiers."""
    if m.get("firelit") or not m.use_nodes: return m
    b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
    if not b or b.inputs["Emission Color"].is_linked: return m
    n = kit._N(m); s = b.inputs["Base Color"]; base = s.links[0].from_socket if s.is_linked else tuple(s.default_value)
    if not rim: n.t.links.new(n.mix(1., base, WARM, "MULTIPLY"), b.inputs["Emission Color"]); n.t.links.new(n.math("MULTIPLY", _firelight(n, height), k), b.inputs["Emission Strength"]); m["firelit"] = 1; return m
    g = n("ShaderNodeNewGeometry"); d = n.math("ABSOLUTE", n("ShaderNodeVectorMath", props={"operation": "DOT_PRODUCT"}, i0=g.outputs["Normal"], i1=g.outputs["Incoming"]).outputs["Value"]); up = n.math("ADD", .45, n.math("MULTIPLY", n("ShaderNodeSeparateXYZ", i0=g.outputs["Normal"]).outputs[1], .55))
    e = n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1., d), 2.2), n.math("MAXIMUM", up, 0.)); fl = _firelight(n, height); sc = lambda c, f: n("ShaderNodeVectorMath", props={"operation": "SCALE"}, i0=c, Scale=f).outputs[0]          # edges turned to the lit tents (north) catch their light
    em = _vm(n, "ADD", sc(n.mix(1., base, WARM, "MULTIPLY"), n.math("ADD", n.math("MULTIPLY", fl, k), rim * .22)), sc((1., .47, .17), n.math("MULTIPLY", e, n.math("ADD", n.math("MULTIPLY", fl, .9), rim))))
    n.t.links.new(em, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.; m["firelit"] = 1; return m


# ------------------------------------------------------------------ cloth
LAMP_Z = 1.1
def _vm(n, op, a, b=(0, 0, 0), out=0): return n("ShaderNodeVectorMath", props={"operation": op}, i0=a, i1=b).outputs[out]


def cloth(name, men=0, gold=False, fine=True):
    """Tent cloth. Per tent (instance attributes): dye, tint (colour of light through it), lit, on, off, seed, mood. Per vertex: glow = light from the lamp inside."""
    m = bpy.data.materials.get(name)
    if m: return m
    m, n = kit._start(name); I = lambda a, o="Fac": n("ShaderNodeAttribute", props=dict(attribute_name=a, attribute_type="INSTANCER")).outputs[o]
    P = n("ShaderNodeTexCoord").outputs["Object"]; uv = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]); fu = n.math("FRACT", uv.outputs[0]); gl = n("ShaderNodeAttribute", props=dict(attribute_name="glow")).outputs["Fac"]
    q = _vm(n, "ADD", P, n("ShaderNodeCombineXYZ", i0=n.math("MULTIPLY", I("seed"), 37.)).outputs[0]); big = n("ShaderNodeTexNoise", Vector=q, Scale=.8, Detail=4.).outputs[0]
    pan = n("ShaderNodeTexWhiteNoise", props={"noise_dimensions": "1D"}, W=n.math("ADD", n.math("FLOOR", uv.outputs[0]), n.math("MULTIPLY", I("seed"), 91.))).outputs[0]                 # every strip of cloth has its own age
    edge_ = n.math("ABSOLUTE", n.math("SUBTRACT", fu, .5)); seam = n("ShaderNodeMapRange", props={"interpolation_type": "SMOOTHSTEP"}, i0=edge_, i1=.455, i2=.485, i3=0., i4=1.).outputs[0]
    tone = n.math("ADD", .62, n.math("ADD", n.math("MULTIPLY", big, .55), n.math("MULTIPLY", pan, .20))); height = big
    if fine:
        w = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=q, Scale=(1, 1, .35)).outputs[0], Scale=9., Detail=3.).outputs[0]; tone = n.math("MULTIPLY", tone, n.math("ADD", .80, n.math("MULTIPLY", w, .40))); height = n.math("ADD", big, n.math("MULTIPLY", w, .22))
    through = n.math("MULTIPLY", gl, n.math("MULTIPLY", tone, n.math("SUBTRACT", 1., n.math("MULTIPLY", seam, .42))))
    base = n.mix(1., I("dye", "Color"), n("ShaderNodeCombineColor", i0=tone, i1=tone, i2=n.math("MULTIPLY", tone, .97)).outputs[0], "MULTIPLY"); base = n.mix(n.math("MULTIPLY", seam, .35), base, (.10, .07, .045, 1))
    dirt = n("ShaderNodeMapRange", i0=n.math("ADD", n("ShaderNodeSeparateXYZ", i0=P).outputs[2], n.math("MULTIPLY", big, -.5)), i1=-.15, i2=.45, i3=.55, i4=0.).outputs[0]; base = n.mix(dirt, base, (.085, .062, .040, 1))
    if fine:                                                       # the lamp itself seen through the cloth
        inc = n("ShaderNodeVectorTransform", props=dict(vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT"), Vector=n("ShaderNodeNewGeometry").outputs["Incoming"]).outputs[0]
        v = _vm(n, "SUBTRACT", (0, 0, LAMP_Z), P); d = _vm(n, "LENGTH", _vm(n, "CROSS_PRODUCT", v, inc), out="Value"); hot = n.math("EXPONENT", n.math("MULTIPLY", n.math("POWER", n.math("DIVIDE", d, .85), 1.6), -1.)); through = n.math("MULTIPLY", through, n.math("ADD", .82, n.math("MULTIPLY", hot, 1.25)))
    if gold:                                                       # the lamps stand low: the great red tents burn at the foot and go dark towards the peak
        zz = n("ShaderNodeSeparateXYZ", i0=P).outputs[2]; hg = n("ShaderNodeMapRange", props={"interpolation_type": "SMOOTHSTEP"}, i0=zz, i1=.2, i2=6.6, i3=1.55, i4=.16).outputs[0]; through = n.math("MULTIPLY", through, hg)
    if men:                                                        # men between the lamp and the cloth: true projection of flat figures from a point lamp
        s = n("ShaderNodeSeparateXYZ", i0=P); tm = drv(n, "frame/30"); fr = drv(n, "frame*1.0"); sd, mood = I("seed"), I("mood"); alarm = n.math("GREATER_THAN", mood, .5); fight = n.math("GREATER_THAN", mood, 1.5)
        for k in range(men):                                       # long tents: each man has the lamp of his own part of the ridge
            Y_ = n.math("SUBTRACT", s.outputs[1], n.math("MULTIPLY", I("ridge"), n("ShaderNodeMix", i0=fight, i2=(-1.05, .95, .05, -.75, 1.15, -.1)[k], i3=(-1.05, 1.07, -1.38, 1.41, 9., -9.)[k]).outputs[0])); th = n.math("ARCTAN2", Y_, s.outputs[0]); rad = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", s.outputs[0], s.outputs[0]), n.math("MULTIPLY", Y_, Y_)))
            slope = n.math("DIVIDE", n.math("SUBTRACT", s.outputs[2], LAMP_Z), n.math("MAXIMUM", rad, .2))
            rnd = n.math("FRACT", n.math("ADD", n.math("MULTIPLY", sd, 13.7 + 5.3 * k), .37 * k)); ph = n.math("MULTIPLY", rnd, 6.283)
            calm = n.math("MULTIPLY", n.math("SINE", n.math("ADD", n.math("MULTIPLY", tm, .33 + .09 * k), ph)), .10)
            busy = n.math("MULTIPLY", n.math("ADD", tm, n.math("MULTIPLY", rnd, 9.)), (1.15, -.95, 1.35, -1.2, .8, -.7)[k])
            long_ = n.math("GREATER_THAN", I("ridge"), 2.); start_ = n("ShaderNodeMix", i0=long_, i2=n.math("ADD", n.math("MULTIPLY", ph, 1. / men), 6.283 * k / men), i3=n.math("ADD", (0., .25, 3.4, 3.0, -.2, .1)[k], n.math("MULTIPLY", rnd, .35))).outputs[0]; az = n.math("ADD", start_, n("ShaderNodeMix", i0=alarm, i2=calm, i3=n("ShaderNodeMix", i0=fight, i2=busy, i3=n.math("SUBTRACT", n.math("MULTIPLY", n.math("SINE", n.math("ADD", n.math("MULTIPLY", tm, 2.1 + .6 * k), ph)), .07), start_)).outputs[0]).outputs[0]); dl = n.math("SUBTRACT", th, az); D = n.math("MULTIPLY", I("rad"), n.math("ADD", (.60, .50, .68, .56)[k % 4], n.math("MULTIPLY", rnd, .10)))
            c_ = n.math("COSINE", dl); front = n.math("GREATER_THAN", c_, .18); u = n.math("MULTIPLY", n.math("DIVIDE", n.math("SINE", dl), n.math("MAXIMUM", c_, .18)), D); vv = n.math("ADD", LAMP_Z, n.math("MULTIPLY", n.math("DIVIDE", slope, n.math("MAXIMUM", c_, .18)), D))
            sg = n.math("SUBTRACT", n.math("MULTIPLY", n.math("GREATER_THAN", rnd, .5), 2.), 1.); sg = n("ShaderNodeMix", i0=alarm, i2=sg, i3=(1., -1.)[k % 2]).outputs[0]
            U, W = n.math("ADD", n.math("DIVIDE", n.math("MULTIPLY", u, sg), CM), .5), n.math("DIVIDE", vv, CM)
            ok = n.math("MULTIPLY", front, n.math("MULTIPLY", n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", U, .5)), .485), n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", W, .5)), .485)))
            col = n("ShaderNodeMix", i0=alarm, i2=n.math("FLOOR", n.math("MULTIPLY", n.math("FRACT", n.math("MULTIPLY", rnd, 7.7)), 15.99)), i3=n.math("FLOOR", n.math("FLOORED_MODULO", n.math("ADD", n.math("MULTIPLY", fr, .5 if k % 3 == 0 else .727), n.math("MULTIPLY", rnd, 16.)), 16.))).outputs[0]
            row = n("ShaderNodeMix", i0=alarm, i2=3., i3=n("ShaderNodeMix", i0=fight, i2=float((0, 1, 1, 0)[k % 4]), i3=2.).outputs[0]).outputs[0]
            t = n("ShaderNodeTexImage", props=dict(image=shadow_atlas(), extension="CLIP"), Vector=n("ShaderNodeCombineXYZ", i0=n.math("DIVIDE", n.math("ADD", col, U), COLS), i1=n.math("DIVIDE", n.math("ADD", row, W), ROWS)).outputs[0]).outputs[0]
            through = n.math("MULTIPLY", through, n.math("SUBTRACT", 1., n.math("MULTIPLY", n.math("MULTIPLY", t, ok), .86 if k < 3 else .72)))
    burn = n.math("ADD", .95, n.math("MULTIPLY", n.math("SINE", n.math("ADD", n.math("MULTIPLY", drv(n, "frame*1.0"), .31), n.math("MULTIPLY", I("seed"), 60.))), .05))
    lit = n.math("MULTIPLY", n.math("MULTIPLY", I("lit"), burn), _switch(n, I("on"), I("off"))); through = n.math("MULTIPLY", through, lit)
    sc = lambda c, f: n("ShaderNodeVectorMath", props={"operation": "SCALE"}, i0=c, Scale=f).outputs[0]
    em = n.mix(1., sc(I("tint", "Color"), through), n.mix(n("ShaderNodeMapRange", i0=through, i1=.08, i2=.85, i3=0., i4=1.).outputs[0], (1.05, .60, .30, 1), (1., 1.0, 1.0, 1)), "MULTIPLY")
    if gold:
        cu = n("ShaderNodeCombineXYZ", i0=n.math("ADD", n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", fu, .99), .005), .5), n.math("MULTIPLY", n.math("GREATER_THAN", uv.outputs[1], .9995), .5)), i1=n.math("FRACT", uv.outputs[1])).outputs[0]
        g = n("ShaderNodeSeparateColor", i0=n("ShaderNodeTexImage", props=dict(image=gold_work(), extension="EXTEND"), Vector=cu).outputs[0]); gk = n.math("MAXIMUM", g.outputs[0], n.math("GREATER_THAN", uv.outputs[1], 2.5))
        base = n.mix(n.math("MULTIPLY", g.outputs[1], .40), base, (.10, .006, .010, 1)); em = sc(em, n.math("SUBTRACT", 1., n.math("MULTIPLY", g.outputs[1], .32)))
        base = n.mix(gk, base, (.60, .355, .085, 1)); em = n.mix(gk, em, sc((.95, .47, .085), n.math("ADD", n.math("MULTIPLY", through, .62), n.math("MULTIPLY", n.math("MULTIPLY", lit, hg), .07))))
    em = _vm(n, "ADD", em, sc(n.mix(1., base, WARM, "MULTIPLY"), n.math("MULTIPLY", _firelight(n, 2.6), 1.1)))
    kit._finish(m, n, base, .95, height, .35, .06); b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); n.t.links.new(em, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.; m["firelit"] = 1; return m


KIND = {  # r = radius at the eave, c = half the ridge (0: round), hw = wall, H = top, K = strips of cloth, door = width, porch = awning depth
    "bell":         dict(r=2.05, c=0., hw=1.05, H=3.45, K=12, door=.95, sag=.055, ropes=1.15),
    "bell2":        dict(r=2.45, c=0., hw=1.25, H=3.95, K=14, door=1.05, sag=.05, ropes=1.25),
    "low":          dict(r=1.35, c=1.35, hw=.28, H=2.05, K=12, door=.95, sag=.05, ropes=.8),
    "round":        dict(r=3.4, c=0., hw=2.0, H=5.5, K=16, door=1.5, sag=.05, ropes=1.9),
    "minister":     dict(r=4.5, c=3.1, hw=2.35, H=6.7, K=26, door=2.3, sag=.050, ropes=2.5, porch=3.4),
    "sultan":       dict(r=5.0, c=4.3, hw=2.7, H=8.7, K=30, door=2.6, sag=.045, ropes=2.8, porch=3.8, gold=True),
    "sultan_round": dict(r=4.3, c=0., hw=2.5, H=8.0, K=18, door=2.0, sag=.045, ropes=2.4, gold=True),
    "torn":         dict(r=4.5, c=3.1, hw=2.35, H=6.7, K=26, door=2.3, sag=.050, ropes=2.5, tear=15.5),          # a minister's tent slashed open: tear = metres along the wall from the middle of the door
    "household":    dict(r=2.3, c=0., hw=1.5, H=4.5, K=12, door=1.0, sag=.05, ropes=1.3, gold=True),
}
class _Cloth:
    def __init__(s): s.v, s.f, s.uv, s.m, s.g = [], [], [], [], []
    def grid(s, P, U, mat=0, closed=False, dim=1., keep=None):
        """P (rows, cols, 3) counter-clockwise seen from outside, rows going up; U the same with (u, v)."""
        n, m = P.shape[:2]; b = len(s.v); s.v += [tuple(p) for p in P.reshape(-1, 3)]; s.g += list(np.broadcast_to(dim, (n, m)).ravel())
        for i in range(n - 1):
            for j in range(m if closed else m - 1):
                if keep is not None and not keep(i, j): continue
                k = (j + 1) % m; s.f.append((b + i * m + j, b + i * m + k, b + (i + 1) * m + k, b + (i + 1) * m + j)); s.m.append(mat); a, d = U[i, j], U[i + 1, j]; du = U[i, 1, 0] - U[i, 0, 0]
                s.uv += [a[0], a[1], a[0] + du, U[i, k, 1], d[0] + du, U[i + 1, k, 1], d[0], d[1]]
    def rod(s, a, b, r, mat, k=5, sag=0.):
        a, b = V(a), V(b); d = (b - a).normalized(); x = d.cross(V((0, 0, 1)) if abs(d.z) < .9 else V((1, 0, 0))).normalized(); y = d.cross(x); n = 5 if sag else 2; P = np.zeros((n, k, 3)); r = r if isinstance(r, tuple) else (r, r)
        for i in range(n):
            t = i / (n - 1); q = a.lerp(b, t) - V((0, 0, sag * 4 * t * (1 - t))); rr = r[0] + (r[1] - r[0]) * t
            for j in range(k): w = -2 * PI * j / k; P[i, j] = q + (x * math.cos(w) + y * math.sin(w)) * rr
        s.grid(P, np.zeros((n, k, 2)), mat, True, 0.)
    def lathe(s, prof, k, mat, at=(0, 0, 0)):
        a = np.arange(k) * 2 * PI / k; P = np.array([[(at[0] + r * math.cos(t), at[1] + r * math.sin(t), at[2] + z) for t in a] for r, z in prof]); s.grid(P, np.zeros((len(prof), k, 2)), mat, True, 0.)


def _wob(x, y, s): return np.sin(x * 1.7 + s) * np.cos(y * 1.3 + 2.1 * s) * .6 + np.sin(x * 3.9 - y * 2.7 + 5.2 * s) * .4


_protos = {}
def tent_mesh(kind, lod=0, seed=0):
    key = (kind, lod, seed)
    if key in _protos:
        try: _protos[key].name; return _protos[key]
        except ReferenceError: _protos.clear()
    K = KIND[kind]; r, c, hw, H, sag = K["r"], K["c"], K["hw"], K["H"], K["sag"] * K["r"]; gold = K.get("gold"); C = _Cloth(); big = r > 3; k = K["K"] if lod < 2 else (16 if big else 8)
    s, nr, nw = ((8 if big else 6, 14, 10) if lod == 0 else (3, 6, 3) if lod == 1 else (1, 4, 1)); m = k * s; per = 2 * PI * r + 4 * c; rnd = random.Random(seed + 7)
    f = np.arange(m) / m; arc = f * per                          # start at the middle of the long side that holds the door (+X)
    def at(a):
        a = a % per; q = PI * r / 2
        if a < c: return (r, a), (1, 0)
        a -= c
        if a < 2 * q: t = a / r; return (r * math.cos(t), c + r * math.sin(t)), (math.cos(t), math.sin(t))
        a -= 2 * q
        if a < 2 * c: return (-r, c - a), (-1, 0)
        a -= 2 * c
        if a < 2 * q: t = PI + a / r; return (r * math.cos(t), -c + r * math.sin(t)), (math.cos(t), math.sin(t))
        a -= 2 * q; return (r, -c + a), (1, 0)
    E, N = (np.array(q, float) for q in zip(*(at(a) for a in arc))); rid = np.stack([np.zeros(m), np.clip(E[:, 1], -c, c)], 1); fp = (np.arange(m) % s) / s; u = np.arange(m) / s
    pull = np.abs(np.cos(PI * fp)) ** 3; mid = np.sin(PI * fp) ** 2 if s > 1 else np.zeros(m); zr = np.full(m, H) if not c else H - (.16 * (H - hw)) * (1 - (np.abs(rid[:, 1]) / c) ** 2)
    Ee = E + N * ((.045 * r) * pull - .02 * r)[:, None]; ze = hw + .05 * r * (1 - pull) * .5
    t = np.linspace(0, 1, nr + 1); t = t ** .9; R = np.zeros((nr + 1, m, 3)); U = np.zeros((nr + 1, m, 2))
    for i, a in enumerate(t):                                     # roof: concave, sagging between the seams, creased where the ropes pull
        a_ = min(a, .985 if not c else 1.); xy = Ee * (1 - a_) + rid * a_; z = ze + (zr - ze) * a ** 1.30; w = math.sin(PI * min(1, a * 1.08)) if a < .93 else 0
        z = z - sag * 1.5 * mid * w; crease = .012 * r * np.cos(2 * PI * fp * 3) * (1 - a) ** 2 * (lod == 0) * mid; wob = _wob(xy[:, 0], xy[:, 1], seed + 1.) * .022 * r * w
        R[i, :, :2] = xy - N * (sag * .35 * mid * w)[:, None]; R[i, :, 2] = z + crease + wob; U[i, :, 0] = u; U[i, :, 1] = min(a, .999)
    C.grid(R, U, 0, True, np.interp(t, (0, .06, .12, .96, 1), (.42, .62, 1, 1, .35))[:, None])
    if lod < 2:                                                   # valance: a strip hanging from the eave, cut in tongues
        hv = .16 * hw + .05; tong = np.abs(np.sin(PI * fp * (2 if s >= 6 else 1))) ** .6 if s > 1 else np.ones(m); G = np.zeros((3, m, 3)); W = np.zeros((3, m, 2)); W[:, :, 0] = u
        for i, a in enumerate((1., .5, 0.)): G[i, :, :2] = Ee + N * (.015 + .02 * a + .015 * np.sin(u * 9 + seed))[:, None] * r * .5; G[i, :, 2] = ze - hv * a * (.55 + .45 * tong); W[i, :, 1] = 3.0 if a == 1 and gold else .06 * (1 - a) if gold else .5
        C.grid(G, W, 0, True, .50)
    Ew = E - N * (.055 * r); folds = 3; dw = K["door"] / 2; da = np.minimum(arc, per - arc); door = da < dw - 1e-6; G = np.zeros((nw + 1, m, 3)); W = np.zeros((nw + 1, m, 2)); W[:, :, 0] = u
    amp = .030 * (hw + .6) * (1. if lod == 0 else .6 if lod == 1 else 0)
    for i in range(nw + 1):
        a = i / nw; fold = amp * (1.15 - .75 * a) * (np.cos(2 * PI * fp * folds + 1.1 * np.sin(u * 2.3 + seed)) + .5 * np.sin(u * 4.1 + 3 * a + seed)) if lod == 0 else amp * np.cos(PI * 2 * fp)
        G[i, :, :2] = Ew + N * (fold - .02 * r * a + .035 * r * (1 - a) ** 3)[:, None]; G[i, :, 2] = (ze + .02) * a - .03 * (1 - a) + (.03 * np.sin(u * 5.) * (1 - a) ** 4 if lod == 0 else 0); W[i, :, 1] = (2. - 1e-3 if a == 1 else 1 + a) if not gold else (1.999 if a == 1 else 1.0 + a)
    if K.get("tear"):                                             # one long cut from the ground to the eave, its lips pulled apart
        jt = int(K["tear"] / per * m); G[nw, :, 2] += .10                  # seen from inside: no slit of sky between wall and roof
        for i in range(nw + 1):
            z = i / nw; half = .95 * (1 - z) ** .8 + .10 + .05 * math.sin(i * 2.3)
            for q_ in range(-34, 35):
                j = (jt + q_) % m; sg = 1 if q_ > 0 else -1; T_ = np.array((-N[j][1], N[j][0])); k_ = max(0., 1 - abs(q_ - .5) / 34) ** 1.6; G[i, j, :2] += T_ * sg * half * k_ + N[j] * .20 * k_ ** 3 * (1 - z) * math.sin(3 * z + 1)
    C.grid(G, W, 0, True, np.interp(np.linspace(0, 1, nw + 1), (0, .08, .85, 1), (.55, .92, 1, .55))[:, None], (lambda i, j: not (door[j] and door[(j + 1) % m]) and not (K.get("tear") and j == jt)) if lod < 2 else None)
    if lod == 2 and not gold:                                     # far away: a bright strip stands for the open door
        w = min(dw, .5); C.grid(np.array([[(r * .97, -w, 0), (r * .97, w, 0)], [(r * .985, -w * .5, hw), (r * .985, w * .5, hw)]]), np.full((2, 2, 2), .5), 0, False, 2.2)
    if lod < 2:
        J = np.nonzero(door)[0]; hi = [j for j in J if arc[j] < per / 2]; L = [j for j in J if arc[j] >= per / 2]; j1 = (max(hi) + 1 if hi else 1) % m; j0 = (min(L) - 1 if L else m - 1) % m; nq = 9 if lod == 0 else 4
        for side, jj in ((1, j1), (-1, j0)):                      # two door curtains, tied back at two thirds of their height
            e = Ew[jj]; top = ze[jj]; G = np.zeros((nq, nq, 3)); W = np.zeros((nq, nq, 2)); Y = abs(e[1])
            for i in range(nq):
                a = i / (nq - 1); reach = np.interp(a, (0, .38, .42, .7, 1), (.34, .15, .15, .42, 1.0)) * Y
                for j in range(nq): b = j / (nq - 1); G[i, j] = (e[0] + .05 + .06 * math.sin(b * 17 + a * 2) * (1 - a * .6), side * (Y - reach * b), top * a); W[i, j] = (.1 + .8 * b, 1.05 + .9 * a)
            C.grid(G if side < 0 else G[:, ::-1], W if side < 0 else W[:, ::-1], 0, False, .62)
        pk = [(0, -c), (0, c)] if c else [(0, 0)]
        for x, y in pk:
            C.rod((x, y, 0), (x, y, H + .02), .035 + .012 * r, 1, 6); C.lathe([(.05 * r, -.10), (.030 * r, .02), (.012 * r, .16)] if not big else [(.045 * r, -.16), (.03 * r, .06), (.010 * r, .22)], 8, 1, (x, y, H))
            q = .030 * r + .03; C.lathe([(q * .3, 0), (q, .5 * q), (q * 1.25, 1.2 * q), (q, 1.9 * q), (q * .35, 2.4 * q), (q * .7, 3 * q), (q * .75, 3.5 * q), (q * .2, 4.3 * q), (.0, 6.6 * q)], 8, 2 if gold or big else 1, (x, y, H + .10))
        step = 1 if lod == 0 else 2; rl = K["ropes"]; rr = .009 + .0022 * r
        for j in range(0, k, step):
            jj = j * s; e, nn = Ee[jj], N[jj]
            if K.get("porch") and (arc[jj] < 2.4 or per - arc[jj] < 2.4): continue
            if arc[jj] < dw * .8 or per - arc[jj] < dw * .8: nn = V((.75, .66 if arc[jj] < per / 2 else -.66)); nn = np.array(nn)
            L_ = rl * rnd.uniform(.88, 1.12); p = (e[0] + nn[0] * L_, e[1] + nn[1] * L_, .10); C.rod((e[0], e[1], ze[jj] + .01), p, rr, 3, 3, .03 * L_); C.rod((p[0] - nn[0] * .05, p[1] - nn[1] * .05, .20), (p[0] + nn[0] * .10, p[1] + nn[1] * .10, -.12), (.020 + .004 * r, .008), 1, 4)
        if c or big:                                              # long ropes from the peaks
            for x, y in pk:
                for a in ((.6, 2.54, 3.74, 5.68) if kind != "minister" else (.98, 2.16) if y > 0 else (-.98, -2.16)): q = V((math.cos(a), math.sin(a))) * (r + rl * 2.3); C.rod((x, y, H - .1), (x + q.x, y + q.y, .1), rr * 1.2, 3, 3, .25)
        if K.get("porch"):
            d = K["porch"]; w = dw + .75; ng = 13 if lod == 0 else 5; G = np.zeros((ng, ng, 3)); W = np.zeros((ng, ng, 2)); x0 = float(Ee[0, 0]) - .12
            for i in range(ng):
                a = i / (ng - 1)
                for j in range(ng): b = j / (ng - 1); G[i, j] = (x0 + d * (1 - a), (2 * b - 1) * w * (1 + .12 * (1 - a)), hw + .30 - .05 * (1 - a) - .30 * math.sin(PI * a) * (1 - .55 * abs(2 * b - 1)) + .12 * (1 - abs(2 * b - 1)) + .10 * abs(2 * b - 1) ** 3); W[i, j] = (3 * b, .02 + .9 * a if not gold else .001 + .30 * a)
            C.grid(G, W, 0, False, .55)
            for i, zz in ((0, 1), (1, 0)): pass
            Z = np.stack([G[0] + np.array((0.02, 0, -.32)) - np.stack([np.zeros(ng), np.zeros(ng), .07 * np.abs(np.sin(np.arange(ng) * PI / 2))], 1), G[0]]); C.grid(Z, np.stack([W[0] * (1, 0) + (0, 3.0 if gold else .5), W[0] * (1, 0) + (0, .05 if gold else .5)]), 0, False, .4)
            for y in (-1, 1):
                p = G[0, -1 if y > 0 else 0]; C.rod((p[0] - .05, p[1], 0), (p[0] - .05, p[1], p[2] + .25), .045, 1 if not gold else 2, 6); C.lathe([(.04, 0), (.08, .06), (.07, .13), (.0, .24)], 6, 2, (p[0] - .05, p[1], p[2] + .22))
                for dx, dy in ((2.0, .9), (.4, 2.2)): C.rod(tuple(p), (p[0] + dx, p[1] + y * dy, .05), rr, 3, 3, .05); C.rod((p[0] + dx - .03, p[1] + y * dy, .2), (p[0] + dx + .06, p[1] + y * dy, -.1), (.03, .01), 1, 4)
    v = np.array(C.v); me = _mesh(f"tent_{kind}_{lod}_{seed}", v, C.f, _cloth_mats(kind, lod), C.uv, C.m); me.shade_smooth()
    nrm = np.zeros(len(v) * 3); me.vertices.foreach_get("normal", nrm); nrm = nrm.reshape(-1, 3); g = np.zeros(len(v))
    for y in ((0,) if not c or c < 2 else (-c * .85, 0, c * .85)):  # lamps on the poles; brighter near them, cos law on the real folds
        d = np.array((0, y, LAMP_Z if hw > .5 else 1.)) - v; q = np.linalg.norm(d, axis=1); g += (.30 + .85 * np.abs((nrm * d).sum(1)) / np.maximum(q, .1)) / (.30 + (q / (r * .62)) ** 2.4) * .92 * (1 if not c or c < 2 else .62)
    g = g * np.array(C.g) * 1.05; me.attributes.new("glow", "FLOAT", "POINT").data.foreach_set("value", g.astype(np.float32)); _protos[key] = me; return me


def _cloth_mats(kind, lod):
    gold, big = KIND[kind].get("gold", False), KIND[kind]["r"] > 3
    mt = cloth(f"cloth_{'gold' if gold else 'plain'}_{lod}{'b' if big and lod == 0 else ''}", men=(6 if big else 3) if lod == 0 else 1 if lod == 1 else 0, gold=gold, fine=lod == 0)
    return [mt, _plain("tent_wood", (.060, .036, .021)), _gild(), _plain("tent_rope", (.20, .155, .095))]


def _plain(name, col, **kw):
    m = bpy.data.materials.get(name); return m or fire_light(kit.mat_plain(name, col, **kw))
def _gild():
    m = bpy.data.materials.get("gilding")
    if m: return m
    m = kit.mat_plain("gilding", (.75, .43, .10), .38, metallic=.7); return fire_light(m, 1.6, 9.)


def _tint(d):
    """Colour of lamplight that has come through cloth of this dye."""
    if d[0] > 5 * d[1]: return (.88, .020, .009)
    k = 1.42 / max(d); return tuple(a * b for a, b in zip((d[0] * k * .60, d[1] * k * .60, d[2] * k * .60), (1., .67, .36)))


def _scatter(c, name, protos, items):
    """One object for many things: a point each, instanced by geometry nodes. items: dict(i = prototype index, pos, rz, s, floats..., vectors...)."""
    if not items: return None
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, q["pos"])) for q in items], [], []); keys = [k for k in items[0] if k != "pos"]
    for k in keys:
        vec = isinstance(items[0][k], (tuple, list)); a = me.attributes.new(k, "FLOAT_VECTOR" if vec else "FLOAT", "POINT"); a.data.foreach_set("vector" if vec else "value", np.array([q[k] for q in items], np.float32).ravel())
    ob = bpy.data.objects.new(name, me); c.objects.link(ob); pc = bpy.data.collections.new(name + "_protos")
    for i, p in enumerate(protos): o = p if isinstance(p, bpy.types.Object) else bpy.data.objects.new(f"{name}_{i:03d}", p); pc.objects.link(o)
    t = bpy.data.node_groups.new(name, "GeometryNodeTree"); N, L = t.nodes.new, t.links.new
    t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    def attr(a, typ="FLOAT"): x = N("GeometryNodeInputNamedAttribute"); x.data_type = typ; x.inputs["Name"].default_value = a; return x.outputs["Attribute"]
    ci = N("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = pc; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    ip = N("GeometryNodeInstanceOnPoints"); L(N("NodeGroupInput").outputs[0], ip.inputs["Points"]); L(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True; L(attr("i"), ip.inputs["Instance Index"])
    rz = N("ShaderNodeCombineXYZ"); L(attr("rz"), rz.inputs[2]); e = N("FunctionNodeEulerToRotation"); L(rz.outputs[0], e.inputs[0]); L(e.outputs[0], ip.inputs["Rotation"]); L(attr("s"), ip.inputs["Scale"]); L(ip.outputs[0], N("NodeGroupOutput").inputs[0])
    ob.modifiers.new("scatter", "NODES").node_group = t; return ob


def _item(t, i, z=0.): return dict(i=float(i), pos=(t["x"], t["y"], z), rz=math.radians(t["h"]), s=t.get("s", 1.), dye=tuple(t["dye"]), tint=_tint(t["dye"]), lit=float(t["lit"]), on=float(t.get("on", -999)), off=float(t.get("off", 9999)), seed=float(t["seed"]), rad=float(KIND[t["kind"]]["r"]) if t.get("kind") in KIND else 1.7, ridge=float(KIND[t["kind"]]["c"]) if t.get("kind") in KIND else 0., mood=float(t.get("mood", 0)))


def tent(c, kind, loc, heading=-90, lit=1., dye=None, on=-999, off=9999, mood=0., lod=0, seed=.3, s=1., tint=None):
    """One tent. heading = where the door looks."""
    dye = dye or (RED if KIND[kind].get("gold") else PALE if kind in ("minister", "round") else CREAM[0])
    it = _item(dict(kind=kind, x=loc[0], y=loc[1], h=heading, dye=dye, lit=lit, on=on, off=off, mood=mood, seed=seed, s=s), 0, loc[2] if len(loc) > 2 else 0.)
    if tint: it["tint"] = tuple(tint)
    return _scatter(c, f"tent_{kind}", [tent_mesh(kind, lod)], [it])


def wake(x=0., y=-112., first=1, speed=2.2, always=("red", "minister")):
    """lights= for camp(): dark tents light up in a wave that runs out from (x, y), metres per frame. Tents that were lit stay lit."""
    def fn(t):
        if t["group"].startswith(tuple(always)) or t["lit"] > 0: return -999, 9999
        t["lit"] = .35 + .55 * t["seed"]; return first + math.hypot(t["x"] - x, t["y"] - y) / speed + 50 * t["seed"], 9999
    return fn


def asleep(first, last, always=("red",)):
    """lights= for camp(): lamps go out in rows, the far ones first."""
    def fn(t):
        if t["group"].startswith(tuple(always)): return -999, 9999
        u = min(1, max(0, (t["y"] + 340) / 1500)); return -999, last - (last - first) * u + 14 * t["seed"]
    return fn


# ------------------------------------------------------------------ fire
def flames(c, pts, cam, size=.6, name="camp_flames", seed=1, strength=1.5, speed=1.4):
    """Any number of flames as one mesh of cards that face cam. pts: (x, y, z of the base[, first frame[, scale[, last frame]]])."""
    if not pts: return None
    rnd = random.Random(seed); C = V(cam); vs, uv, A = [], [], dict(t0=[], t1=[], rnd=[])
    for p in pts:
        k = size * (p[4] if len(p) > 4 else 1.) * rnd.uniform(.85, 1.15); d = C - V(p[:3]); d.z = 0; d.normalize(); r = V((-d.y, d.x, 0)) * k * .5; b = V(p[:3]); h = V((0, 0, k * 1.5))
        vs += [b - r, b + r, b + r + h, b - r + h]; uv += [0, 0, 1, 0, 1, 1, 0, 1]; A["t0"] += [float(p[3]) if len(p) > 3 else -99.] * 4; A["t1"] += [float(p[5]) if len(p) > 5 else 9999.] * 4; A["rnd"] += [rnd.random() * 40] * 4
    m = bpy.data.materials.new(name); m.use_nodes = True; m["nopatch"] = 1; m.surface_render_method = "BLENDED"; m.node_tree.nodes.clear(); n = kit._N(m); at = lambda a: n("ShaderNodeAttribute", props=dict(attribute_name=a)).outputs["Fac"]
    q = n("ShaderNodeSeparateXYZ", i0=n("ShaderNodeUVMap").outputs[0]); vec = n("ShaderNodeCombineXYZ", X=n.math("ADD", q.outputs[0], at("rnd")), Y=n.math("SUBTRACT", n.math("MULTIPLY", q.outputs[1], .75), drv(n, f"frame/30*{speed}"))).outputs[0]
    nz = n("ShaderNodeTexNoise", Vector=vec, Scale=5., Detail=2.5).outputs[0]; age = _switch(n, at("t0"), at("t1"), 8.); y = n.math("DIVIDE", q.outputs[1], n.math("ADD", .02, age))
    dx = n.math("ABSOLUTE", n.math("ADD", n.math("SUBTRACT", q.outputs[0], .5), n.math("MULTIPLY", n.math("SUBTRACT", nz, .5), n.math("MULTIPLY", y, 1.5)))); core = n.math("SUBTRACT", n.math("MULTIPLY", n.math("SUBTRACT", 1., y), n.math("ADD", .12, n.math("MULTIPLY", y, .75))), dx)
    al = n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(core, 0., .16), n.math("GREATER_THAN", age, .01)), .9); k = n.ramp(n.math("SUBTRACT", core, n.math("MULTIPLY", y, .10)), .03, .26)
    e = n("ShaderNodeEmission", Color=n.mix(k, (1., .11, .008, 1), (1., .40, .06, 1)), Strength=n.math("ADD", .5, n.math("MULTIPLY", k, strength)))
    n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeMixShader", i0=al, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=e.outputs[0]).outputs[0])
    o = _ob(name, _mesh(name, vs, [tuple(range(i, i + 4)) for i in range(0, len(vs), 4)], [m], uv, **A), c); o.visible_shadow = False; return o


def fires(c, pts, cam, near=110., size=.75):
    """Camp fires: near ones are flames on logs (some with a pot on a tripod), the others one mesh of small bright shapes. pts: (x, y[, first frame, 1, last])."""
    C = V(cam); near_, dots = [], kit.Mesh(); rnd = random.Random(5); items = []
    for p in pts:
        z = ground(*p[:2]); d = math.hypot(p[0] - C.x, p[1] - C.y); ex = tuple(p[2:])
        if d < near: near_ += [(p[0], p[1], z + .05) + ex, (p[0] + .22, p[1] - .15, z) + (ex or (-99., .7)), (p[0] - .2, p[1] + .16, z) + (ex or (-99., .6))]; items.append(dict(i=float(rnd.random() < .5), pos=(p[0], p[1], z), rz=rnd.uniform(0, 6), s=1.))
        else:
            r = min(.55, .20 + d * .00055); a = (p[0], p[1], z + r * 1.0); q = [(r, 0), (0, r), (-r, 0), (0, -r)]
            for i in range(4): u, w = q[i], q[(i + 1) % 4]; dots.face([(a[0] + u[0], a[1] + u[1], z + .25 * r), (a[0] + w[0], a[1] + w[1], z + .25 * r), (a[0], a[1], z + 2.6 * r)])
    if dots.v: o = dots.obj("far_fires", [_emit("far_fire", (1., .33, .06), 2.6)], c, merge=False); o.visible_shadow = False
    if items: _scatter(c, "fire_logs", [_hearth(False), _hearth(True)], items); flames(c, near_, cam, size, "camp_fires")


def _hearth(pot):
    C = _Cloth()
    for k in range(6): a = k * 1.05; C.rod((.62 * math.cos(a), .62 * math.sin(a), .04), (-.10 * math.cos(a), -.10 * math.sin(a), .20), (.055, .045), 0, 6)
    for k in range(9): a = k * .70; C.lathe([(.11, 0), (.12, .06), (.06, .13), (0, .14)], 6, 1, (.78 * math.cos(a), .78 * math.sin(a), 0))
    if pot:
        for k in range(3): a = k * 2.094 + .3; C.rod((.95 * math.cos(a), .95 * math.sin(a), 0), (.03 * math.cos(a), .03 * math.sin(a), 1.55), .022, 0, 5)
        C.rod((0, 0, 1.5), (0, 0, .95), .008, 2, 4); C.lathe([(.0, .52), (.15, .54), (.235, .66), (.24, .78), (.20, .90), (.225, .94), (.20, .93), (.18, .86), (0, .84)], 14, 2)
    me = _mesh("hearth", C.v, C.f, [_plain("char", (.030, .020, .014)), _plain("fire_stone", (.13, .12, .105)), _plain("pot_iron", (.045, .040, .036))], C.uv, C.m, True); me.set_sharp_from_angle(angle=.7); return me


def torch_post(c, spots, cam, size=.42, lit=True):
    """Torches on poles stuck in the ground, 2 m. spots: (x, y[, first frame, scale, last frame])."""
    C = _Cloth(); C.rod((0, 0, -.2), (0, 0, 1.75), (.030, .024), 0, 6); C.lathe([(.03, 1.70), (.06, 1.76), (.07, 1.90), (.05, 2.02), (0, 2.03)], 8, 1); me = _mesh("torch_post", C.v, C.f, [_plain("tent_wood", (.060, .036, .021)), _plain("pitch", (.02, .013, .010))], C.uv, C.m, True)
    _scatter(c, "torch_posts", [me], [dict(i=0., pos=(p[0], p[1], ground(p[0], p[1])), rz=p[0] * 3, s=1.) for p in spots])
    return flames(c, [(p[0], p[1], ground(p[0], p[1]) + 1.92) + tuple(p[2:]) for p in spots], cam, size, "torch_flames") if lit else None


# ------------------------------------------------------------------ ground and forest
def make_ground(c, focus=(0., 0.)):
    """One sheet 6 km wide, finest (about 0.8 m) around `focus`."""
    def axis(a, lo, hi, n=230): u = np.linspace(-1, 1, n); p = a + np.sign(u) * (np.abs(u) * 90 + np.abs(u) ** 5 * 3300); return np.clip(p, lo, hi)
    X, Y = np.meshgrid(axis(focus[0], -3000, 3000), axis(focus[1], -1600, 3400)); n, m = X.shape; I, J = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"); I, J = I.ravel(), J.ravel()
    F = np.stack([I * m + J, I * m + J + 1, (I + 1) * m + J + 1, (I + 1) * m + J], 1).tolist(); mt = bpy.data.materials.get("camp_ground")
    if not mt:
        mt, N = kit._start("camp_ground"); P = N("ShaderNodeNewGeometry").outputs["Position"]; a = N("ShaderNodeTexNoise", Vector=P, Scale=.05, Detail=6., Roughness=.65).outputs[0]; b = N("ShaderNodeTexNoise", Vector=P, Scale=2.3, Detail=5., Roughness=.7).outputs[0]
        d = N("ShaderNodeTexNoise", Vector=N("ShaderNodeMapping", Vector=P, Scale=(1, 1, .2)).outputs[0], Scale=19., Detail=2.).outputs[0]; sp = N("ShaderNodeSeparateXYZ", i0=P); r = N.math("SQRT", N.math("ADD", N.math("POWER", sp.outputs[0], 2.), N.math("POWER", sp.outputs[1], 2.)))
        road = N.math("MAXIMUM", N.math("MULTIPLY", N.ramp(N.math("ABSOLUTE", sp.outputs[0]), 8.5, 5.5), N.ramp(sp.outputs[1], -75, -90)), N.math("MULTIPLY", N.ramp(N.math("ABSOLUTE", sp.outputs[1]), 8.5, 5.5), N.ramp(N.math("ABSOLUTE", sp.outputs[0]), 75, 90)))
        road = N.math("MAXIMUM", road, N.math("MULTIPLY", N.ramp(r, 62, 66), N.ramp(r, 88, 84))); worn = N.ramp(N.math("ADD", a, N.math("MULTIPLY", road, .22)), .44, .60)
        col = N.mix(worn, N.mix(d, (.050, .062, .022, 1), (.115, .125, .045, 1)), N.mix(b, (.125, .092, .058, 1), (.215, .165, .105, 1))); col = N.mix(N.math("MULTIPLY", N.ramp(b, .3, .7), .5), col, (.45, .45, .40, 1), "MULTIPLY")
        kit._finish(mt, N, col, 1., N.math("ADD", b, N.math("MULTIPLY", d, .5)), .32, .10); fire_light(mt, 3.2)
    return _ob("ground", _mesh("camp_ground", np.stack([X, Y, ground_np(X, Y)], 2).reshape(-1, 3), F, [mt], smooth=True), c)


def _leaf_mat():
    m = bpy.data.materials.get("oak_leaf")
    if m: return m
    m, n = kit._start("oak_leaf"); t = n("ShaderNodeAttribute", props=dict(attribute_name="shade")).outputs["Fac"]; kit._finish(m, n, n.mix(t, (.012, .020, .008, 1), (.085, .125, .034, 1)), .85); return fire_light(m, .55, 7.)


def tree(lod=0, seed=0):
    """An oak, 13 to 16 m, or lod 1 / 2 for depth. Leaves are solid five-sided pieces, no transparency."""
    name = f"oak_{lod}_{seed}"; me = bpy.data.meshes.get(name)
    if me: return me
    R = np.random.default_rng(seed + 10); H = R.uniform(4.2, 5.6); vs, fs, mt, sh = [], [], [], []
    def limb(a, b, r0, r1, k=6):
        d = b - a; d = d / np.linalg.norm(d); x = np.cross(d, (.3, .8, .1)); x /= np.linalg.norm(x); y = np.cross(d, x); q = len(vs)
        for p, r in ((a, r0), (b, r1)):
            for i in range(k): w = 2 * PI * i / k; vs.append(p + (x * math.cos(w) + y * math.sin(w)) * r); sh.append(.4)
        for i in range(k): j = (i + 1) % k; fs.append((q + i, q + j, q + k + j, q + k + i)); mt.append(1)
    top = np.array((R.normal(0, .3), R.normal(0, .3), H)); limb(np.array((0, 0, -.5)), np.array((0, 0, .5)), .62, .40, 9); limb(np.array((0, 0, .5)), top, .40, .30, 9); blobs = []
    for i in range((15, 9, 6)[lod]):
        a = i * 2.4 + R.uniform(0, .6); e = R.uniform(.15, 1.35); L = R.uniform(3.2, 6.0); p = top + np.array((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e) * 1.15 + .05)) * L; mid = top * .5 + p * .5 + np.array((0, 0, -.35))
        if lod < 2: limb(top - (0, 0, R.uniform(0, 1.2)), mid, .15, .10); limb(mid, p, .10, .03)
        blobs.append((p, R.uniform(1.5, 2.4)))
    n, size = ((150, .40), (52, .75), (22, 1.35))[lod]
    for p, r in blobs:
        for _ in range(n):
            q = R.normal(size=3); q /= np.linalg.norm(q); o = p + q * r * R.uniform(.55, 1.06) * (1, 1, .74); x = np.cross(q + R.normal(size=3) * .7, (0, 0, 1)); x /= np.linalg.norm(x) + 1e-6; y = np.cross(q + R.normal(size=3) * .5, x); y /= np.linalg.norm(y) + 1e-6; s = size * R.uniform(.7, 1.35); b = len(vs); t = np.clip(.45 + .35 * q[2] + R.normal(0, .15), 0, 1)
            for u, w in ((-.5, -.1), (-.15, -.55), (.45, -.3), (.55, .25), (-.1, .6)): vs.append(o + (x * u + y * w) * s); sh.append(t)
            fs.append(tuple(range(b, b + 5))); mt.append(0)
    return _mesh(name, vs, fs, [_leaf_mat(), _plain("oak_bark", (.050, .036, .025))], mat=mt, shade=sh)


def bush(seed=0):
    name = f"bush_{seed}"; me = bpy.data.meshes.get(name)
    if me: return me
    R = np.random.default_rng(seed + 60); vs, fs, sh = [], [], []
    for _ in range(420):
        a, r = R.uniform(0, 2 * PI), 1.25 * math.sqrt(R.random()); z = R.random() ** .8 * 1.5 * (1 - (r / 1.6) ** 2) + .05; x = np.array((math.cos(a + R.normal(0, .8)), math.sin(a + R.normal(0, .8)), R.normal(0, .35))); y = np.array((-x[1] * .4, x[0] * .4, R.uniform(.3, 1.))); s = R.uniform(.12, .30); b = len(vs); o = np.array((r * math.cos(a), r * math.sin(a), z))
        for u, w in ((-.5, 0), (0, -.35), (.5, 0), (0, .8)): vs.append(o + (x * u + y * w) * s); sh.append(min(1, .2 + .45 * z))
        fs.append((b, b + 1, b + 2, b + 3))
    return _mesh(name, vs, fs, [_leaf_mat()], shade=sh)


def tufts(c, box, count, seed=1, h=.35):
    """Solid grass tufts, for ground within about 12 m of the camera. box = (x0, y0, x1, y1)."""
    ps = []
    for q in range(3):
        R = np.random.default_rng(q); vs, fs, sh = [], [], []
        for _ in range(26):
            a = R.uniform(0, 2 * PI); o = R.normal(0, .07, 2); l = R.uniform(.5, 1.) * h; d = np.array((math.cos(a), math.sin(a))); w = np.array((-d[1], d[0])) * .007; b = len(vs)
            for t, k in ((0, 1.), (.55, .8)):
                p = o + d * l * .45 * t * t; vs += [(*(p - w * k), l * t), (*(p + w * k), l * t)]; sh += [.25 + .5 * t] * 2
            p = o + d * l * .45; vs.append((*p, l * .9)); sh.append(.9); fs += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 4)]
        ps.append(_mesh("tuft", vs, fs, [_leaf_mat()], shade=sh))
    R = random.Random(seed); it = []
    for _ in range(count): x, y = R.uniform(box[0], box[2]), R.uniform(box[1], box[3]); it.append(dict(i=float(R.randrange(3)), pos=(x, y, ground(x, y) - .01), rz=R.uniform(0, 6), s=R.uniform(.6, 1.35)))
    return _scatter(c, "tufts", ps, it)


def forest(c, cam, depth=130., gap=None, width=1500., clear=2.6):
    """The oak wood south of the camp; its edge is edge(x). cam = camera position: trees keep `clear` metres from it. gap = function(x, y) -> True to leave a tree out."""
    R = random.Random(31); it, un = [], []; C = V(cam); ps = [tree(0, i) for i in range(3)] + [tree(1, i) for i in range(3)] + [tree(2, i) for i in range(3)]; x = -width
    while x < width:
        d0 = abs(x - C.x); st = 6.2 if d0 < 240 else 10.; y = edge(x) - 2; row = 0
        while y > edge(x) - (depth if d0 < 240 else 45):
            px, py = x + R.uniform(-2.4, 2.4), y + R.uniform(-2.2, 2.2); d = math.hypot(px - C.x, py - C.y)
            if d > clear and not (gap and gap(px, py)):
                it.append(dict(i=float((0 if d < 42 else 3 if d < 150 else 6) + R.randrange(3)), pos=(px, py, ground(px, py)), rz=R.uniform(0, 6), s=R.uniform(.82, 1.18) * (.72 if row == 0 and R.random() < .4 else 1)))
                if row < 3 and d0 < 260 and d > clear + 1:
                    for _ in range(2): qx, qy = px + R.uniform(-3, 3), py + R.uniform(0, 4.5); un.append(dict(i=float(R.randrange(3)), pos=(qx, qy, ground(qx, qy) - .05), rz=R.uniform(0, 6), s=R.uniform(.5, 1.15)))
            y -= st * 1.05; row += 1
        x += st
    if gap: un = [q for q in un if not gap(*q["pos"][:2])]
    un = [q for q in un if math.hypot(q["pos"][0] - C.x, q["pos"][1] - C.y) > clear]
    _scatter(c, "forest", ps, it); _scatter(c, "undergrowth", [bush(i) for i in range(3)], un); return it


# ------------------------------------------------------------------ animals, market, household things
def _figure(name, F):
    v = np.concatenate(F.v); me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], F.f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([c for u in F.uv for p in u for c in p], np.float32))
    for m in S.materials(): me.materials.append(m)
    me.polygons.foreach_set("material_index", F.mat); me.color_attributes.new("paint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(F.col).astype(np.float32).ravel()); me.attributes.new("pat", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(F.pat)); me.shade_smooth(); return me


def camel(pose="lying", v=0, q=1.):
    """One-humped pack camel, 2.05 m at the hump (assumed). pose "lying" or "standing"; v = 0..2 colour, 1 also turns the head. Faces +X. Returns a mesh."""
    name = f"camel_{pose}_{v}_{q}"; me = bpy.data.meshes.get(name)
    if me: return me
    F = S.Fig(q, True); col = ((.20, .125, .066), (.145, .085, .045), (.25, .175, .105))[v]; dark = tuple(c * .55 for c in col); dz = 0 if pose == "standing" else -.93; A = lambda x, y, z: np.array((x, y, z + dz), float)
    xs = np.array([-.80, -.74, -.60, -.38, -.15, .05, .25, .45, .62, .76, .84]); tp = np.array([1.35, 1.48, 1.58, 1.70, 1.98, 2.05, 1.86, 1.66, 1.60, 1.52, 1.38]); bt = np.array([1.22, 1.12, 1.08, 1.02, .95, .91, .89, .90, .95, 1.05, 1.2]); wd = np.array([.05, .16, .24, .30, .33, .34, .33, .29, .24, .17, .05])
    X = np.linspace(-.80, .84, 22 if q > .7 else 11); sm = lambda a: np.interp(X, xs, a); th = np.linspace(0, 2 * PI, F.seg(24), endpoint=False); G = []
    for x, t, b, w in zip(X, sm(tp), sm(bt), sm(wd)): h = (t - b) / 2; s = np.sin(th); G.append(np.stack([np.full(len(th), x), w * np.cos(th) * (1 - .55 * np.clip(s, 0, 1) ** 1.5 * np.clip((t - 1.55) / .5, 0, 1)), (t + b) / 2 + h * s + dz], 1))
    F.grid(np.array(G), col=col, caps=(True, True), shade=1 - .25 * np.clip(-np.sin(th), 0, 1)[None])
    turn = .5 if v == 1 else -.15 if v == 2 else .1; import build_rider as Rd
    nk = Rd._smooth_line([A(.66, 0, 1.36), A(.98, .03 * turn, 1.17), A(1.24, .12 * turn, 1.32), A(1.38, .24 * turn, 1.68), A(1.42, .34 * turn, 1.98)], 14 if q > .7 else 8); F.tube(nk, np.interp(np.linspace(0, 1, len(nk)), (0, .25, .6, 1), (.20, .155, .115, .095)), 12, col=col)
    hd = np.array((math.cos(turn), math.sin(turn), -.16)); hd /= np.linalg.norm(hd); up = np.array((0, 0, 1.)); up = up - hd * (up @ hd); up /= np.linalg.norm(up); si = np.cross(up, hd); p0 = nk[-1] - hd * .06 + up * .03
    F.loft([p0 + hd * a - up * d for a, d in ((-.07, 0), (0, -.01), (.10, 0), (.22, .02), (.33, .035), (.42, .04), (.47, .05))], up, np.cross(hd, up), (.04, .095, .108, .082, .066, .062, .025), (.04, .080, .088, .066, .056, .060, .025), 12, col=col)
    for y in (1, -1): F.ball(p0 - hd * .02 + up * .10 + si * .075 * y, np.stack([hd, si, up], 1), (.02, .03, .045), 7, 5, col=dark); F.ball(p0 + hd * .13 + up * .055 + si * .072 * y, np.eye(3), (.016, .012, .016), 6, 4, col=(.01, .008, .006))
    for y in (1, -1):
        if pose == "standing":
            for x, xx, k in ((.50, .50, 1), (-.52, -.50, 0)):
                kz = .62 if k else .70; F.loft([A(x, .17 * y, 1.30), A(x + (.02 if k else .05), .17 * y, 1.0), A(xx + (.03 if k else -.04), .16 * y, kz), A(xx + (.0 if k else -.05), .16 * y, .35), A(xx + .0, .16 * y, .10), A(xx + .03, .16 * y, .01)], (1, 0, 0), (0, 1, 0), (.17, .12, .070, .045, .042, .105), (.12, .09, .062, .040, .038, .085), 10, col=col)
        else:                                                      # folded under: knees forward, shins on the ground
            F.loft([A(.52, .20 * y, 1.28), A(.60, .22 * y, 1.08), A(.74, .22 * y, 1.00)], (0, 0, 1), (0, -1, 0), (.17, .12, .075), (.10, .08, .07), 9, col=col); F.loft([A(.78, .22 * y, 1.00), A(.52, .24 * y, .985), A(.30, .24 * y, .975)], (0, 0, 1), (0, 1, 0), (.075, .05, .045), (.07, .05, .06), 8, col=col)
            F.loft([A(-.50, .24 * y, 1.30), A(-.36, .32 * y, 1.10), A(-.16, .33 * y, 1.02)], (0, 0, 1), (0, -1, 0), (.24, .17, .08), (.13, .11, .07), 9, col=col); F.loft([A(-.14, .33 * y, 1.01), A(-.45, .32 * y, .985), A(-.78, .30 * y, .975)], (0, 0, 1), (0, 1, 0), (.08, .05, .045), (.07, .05, .06), 8, col=col)
    F.tube([A(-.78, 0, 1.40), A(-.88, .02, 1.25), A(-.89, .03, 1.02)], (.035, .025, .04), 6, col=dark)
    for x in (-.40, .34):                                          # pack saddle: two wooden arches round the hump, pads, loads
        F.tube([A(x, .36, 1.40), A(x, .24, 1.86), A(x, 0, 2.10), A(x, -.24, 1.86), A(x, -.36, 1.40)], .028, 6, col=(.09, .05, .028))
    for y in (1, -1): F.tube([A(-.50, .37 * y, 1.52), A(.44, .37 * y, 1.52)], .026, 6, col=(.09, .05, .028)); F.ball(A(-.03, .46 * y, 1.36), np.eye(3), (.42, .17, .27), 14, 9, col=((.14, .035, .022), (.22, .17, .10), (.055, .07, .075))[v])
    return _figure(name, F)


def horse(phase=0, v=0, q=1.):
    """A standing horse without a rider, under a felt cover, feeding from a nosebag (Broquiere 1432: fed at night, covered with felt). Faces +X. Returns a mesh."""
    name = f"picket_horse_{phase}_{v}_{q}"; me = bpy.data.meshes.get(name)
    if me: return me
    import build_rider as Rd
    keep = Rd.COAT, Rd.MANE; Rd.COAT = (((.150, .062, .028), (.060, .030, .017), (.030, .022, .018), (.24, .20, .15))[v],) * 2; Rd.MANE = ((.014, .010, .009),) * 2
    try: F = S.Fig(q, True); B, Hd = Rd._horse(F, 1, "ride_idle", phase)
    finally: Rd.COAT, Rd.MANE = keep
    felt = ((.21, .17, .115), (.12, .09, .065), (.16, .045, .03), (.26, .23, .17))[v]; G = []
    for x in np.linspace(-.80, .40, 11):
        t, b, w = Rd._body(x); t = max(t, 1.44 if x > -.72 else 1.38) + (.13 if -.32 < x < .26 else .03); G.append([(x, (w + .05) * math.sin(g) * (1 + .10 * max(0, -math.cos(g))) + .012 * math.sin(x * 19 + g * 5), (t + .80) / 2 + (t - .80) / 2 * math.cos(g) + .02 * math.sin(x * 9)) for g in np.linspace(1.95, -1.95, 19)])
    F.grid(B(np.array(G)), col=felt, closed=False); F.loft([Hd(a, 0, -.01) for a in (.52, .70, .90, 1.12, 1.22)], (Hd(.8, 0, .1) - Hd(.8, 0, 0)) * 10, (0, 1, 0), (.085, .10, .115, .105, .05), (.080, .09, .105, .10, .05), 11, col=(.15, .11, .065)); return _figure(name, F)


def animals(c, P=None, cam=(0, 0), camels=26, horses=34, seed=3):
    P = P or plan(); R = random.Random(seed); fire = lambda ms: [fire_light(m) for me in ms for m in me.materials if m]
    cm = [camel(p, v, .55) for p in ("lying", "standing") for v in range(3)]; hm = [horse(p, v, .5) for p, v in ((0, 0), (30, 1), (55, 2), (15, 3), (70, 0))]; fire(cm + hm); it = []; x0, y0, x1, y1 = P.camels; none = dict(dyeA=(1., 1., 1.), dyeB=(1., 1., 1.))
    for k in range(camels): row, i = divmod(k, 9); it.append(dict(i=float((0 if R.random() < .75 else 3) + R.randrange(3)), pos=(x0 + 6 + i * 6.8 + R.uniform(-1, 1), y0 + 9 + row * 17 + R.uniform(-2, 2), 0), rz=math.radians(90 * (1 if row % 2 else -1) + R.uniform(-28, 28)), s=R.uniform(.92, 1.08), **none))
    _scatter(c, "camels", cm, it); it = []; x0, y0, x1, y1 = P.horses; C = _Cloth(); per = 17
    for k in range(horses): row, i = divmod(k, per); it.append(dict(i=float(R.randrange(5)), pos=(x0 + 3 + i * 4.3 + R.uniform(-.4, .4), y0 + 10 + row * 22, 0), rz=math.radians(90 + R.uniform(-9, 9)), s=R.uniform(.92, 1.05), **none))
    for row in range((horses - 1) // per + 1):
        y = y0 + 12.4 + row * 22
        for i in range(0, per, 4): a, b = x0 + 1 + i * 4.3, x0 + 1 + (i + 4) * 4.3; C.rod((a, y, 0), (a, y, 1.25), .04, 0, 5); C.rod((a, y, 1.15), (b, y, 1.15), .012, 1, 4, .14)
        C.rod((b, y, 0), (b, y, 1.25), .04, 0, 5)
    _scatter(c, "picket_horses", hm, it); _ob("pickets", _mesh("pickets", C.v, C.f, [_plain("tent_wood", (.060, .036, .021)), _plain("tent_rope", (.20, .155, .095))], C.uv, C.m, True), c)


def stall(v=0):
    """Market stall: a sagging awning on four poles, 3.4 x 2.6 m, a low table with goods, sacks. Open side +X."""
    name = f"stall_{v}"; me = bpy.data.meshes.get(name)
    if me: return me
    C = _Cloth(); R = random.Random(v); n = 9; G = np.zeros((n, n, 3)); W = np.zeros((n, n, 2))
    for i in range(n):
        for j in range(n): a, b = i / (n - 1), j / (n - 1); G[i, j] = (1.45 - 2.8 * a, 3.6 * b - 1.8, 2.05 + .5 * a - .22 * math.sin(PI * a) * math.sin(PI * b) - .16 * math.sin(PI * b) * (1 - a)); W[i, j] = (4 * b, .02 + .9 * a)
    C.grid(G, W, 0, False, .8)
    for x, z in ((1.42, 2.05), (-1.32, 2.55)):
        for y in (-1.76, 1.76): C.rod((x, y, 0), (x, y, z + .12), .035, 1, 6); C.rod((x, y, z), (x + (.9 if x > 0 else -.9), y * 1.35, .05), .01, 3, 3, .03)
    def bx(x0, x1, y0, y1, z0, z1, m): P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; b = len(C.v); C.v += [(*p, z0) for p in P] + [(*p, z1) for p in P]; C.g += [.6] * 8; F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]; C.f += [tuple(b + i for i in f) for f in F]; C.m += [m] * 5; C.uv += [.5] * 40
    bx(.35, 1.15, -1.5, 1.5, .52, .60, 1); [bx(x - .04, x + .04, y - .04, y + .04, 0, .52, 1) for x in (.42, 1.08) for y in (-1.4, 1.4)]
    y = -1.36
    while y < 1.3:                                                # on the table: folded cloth, flat loaves in piles, jugs and bowls
        q = R.choice(((0, 0, 1, 2), (1, 1, 0, 2), (2, 2, 1, 0), (0, 1, 2, 2))[v % 4])
        if q == 0:
            w = R.uniform(.30, .42)
            w = .40; m_ = R.sample((6, 7, 8, 8), 3)                 # bolts of cloth, rolled, two or three below and one or two on top
            for i in range(R.randint(3, 5)): yy = y + .066 + .125 * (i if i < 3 else i - 2.5); zz = .665 + .108 * (i > 2); e_ = 1.03 + R.uniform(-.04, .04); C.rod((.47, yy, zz), (e_, yy, zz), (.062, .062), m_[i % 3], 10); C.rod((e_, yy, zz), (e_ + .004, yy, zz), (.062, .001), m_[i % 3], 10)
        elif q == 1:
            w = .30
            for i in range(R.randint(3, 6)): C.lathe([(.05, 0), (.13, .012), (.135, .030), (.09, .045), (0, .05)], 10, 9, (.62 + .27 * (i % 2) + R.uniform(-.03, .03), y + .13 + R.uniform(-.02, .02), .60 + .042 * (i // 2)))
        else:
            w = .27; r = R.uniform(.065, .095); C.lathe([(r * .55, 0), (r, .07), (r * 1.05, .13), (r * .45, .21), (r * .5, .26), (r * .38, .255), (0, .2)] if R.random() < .6 else [(r * .5, 0), (r * 1.1, .06), (r * 1.3, .09), (r * 1.2, .085), (0, .03)], 11, 5, (R.uniform(.6, .95), y + .13, .60))
        y += w + R.uniform(.04, .14)
    for k in range(R.randint(3, 5)):                              # behind: sacks that lean and sag, big jars
        r = R.uniform(.20, .27); at_ = (R.uniform(-1.0, -.35), -1.45 + k * .68 + R.uniform(-.1, .1), 0)
        if R.random() < .7: C.lathe([(r * .7, 0), (r * 1.15, .10), (r * 1.18, .28), (r * .92, .50), (r * .42, .62), (r * .34, .66), (r * .62, .76), (r * .2, .74), (0, .70)], 10, 4, at_)
        else: C.lathe([(r * .5, 0), (r * .95, .20), (r, .42), (r * .5, .66), (r * .56, .72), (r * .4, .71), (0, .5)], 12, 5, at_)
    me = _mesh(name, C.v, C.f, [cloth("cloth_plain_1", men=1, fine=False), _plain("tent_wood", (.060, .036, .021)), _gild(), _plain("tent_rope", (.20, .155, .095)), _plain("sack", (.17, .13, .085)), _plain("clay", (.145, .075, .045)), _plain("cloth_a", (.13, .035, .028)), _plain("cloth_b", (.055, .070, .090)), _plain("cloth_c", (.25, .21, .145)), _plain("bread", (.20, .115, .050))], C.uv, C.m, True, glow=C.g); me.set_sharp_from_angle(angle=.8); return me


def market(c, P=None, lit=.6, seed=6):
    P = P or plan(); R = random.Random(seed); it = []; x0, y0, x1, y1 = P.market; dyes = CREAM[:4] + [(.20, .085, .05), (.10, .12, .135), (.24, .18, .09)]
    lane = lambda x: 1.7 * math.sin(x / 13.) + .9 * math.sin(x / 5.1 + 1)                                  # the lane winds, stalls stand as people came, some places are empty
    for s in (-1, 1):
        for row in range(2):
            x = x0 + 3 + 2.4 * row + (1.5 if s > 0 else 0)
            while x < x1 - 2:
                if R.random() < .84: it.append(_item(dict(x=x, y=lane(x) + s * (6.2 + row * 8.2 + R.uniform(-.7, 1.1)), h=(-90 if s > 0 else 90) + (180 if row else 0) + R.uniform(-17, 17), dye=R.choice(dyes), lit=lit * R.uniform(.4, 1) if R.random() < .7 else 0, seed=R.random(), s=R.uniform(.88, 1.12)), R.randrange(4)))
                x += R.uniform(4.6, 7.2)
    return _scatter(c, "market", [stall(i) for i in range(4)], it)


def screen(c, P=None, h=2.3, lit=.55, on=-999, off=9999, lod=0):
    """The red cloth screen round the sultan's tents, on poles, with an open gate and two gilded gate posts (its colour is assumed)."""
    P = P or plan(); q = [V((*p, 0)) for p in P.screen]; pts = []; 
    for a, b in zip(q, q[1:]): n = max(1, round((b - a).length / 1.7)); pts += [a.lerp(b, i / n) for i in range(n)]
    pts.append(q[-1]); C = _Cloth(); s = 6 if lod == 0 else 2; m = (len(pts) - 1) * s + 1; nz = 7 if lod == 0 else 2; G = np.zeros((nz + 1, m, 3)); W = np.zeros((nz + 1, m, 2))
    for j in range(m):
        i, f = divmod(j, s); a = pts[min(i, len(pts) - 1)]; b = pts[min(i + 1, len(pts) - 1)]; p = a.lerp(b, f / s); d = (pts[min(i + 1, len(pts) - 1)] - pts[max(0, min(i, len(pts) - 2))]).normalized(); nn = V((d.y, -d.x, 0)); fr = f / s
        for k in range(nz + 1): z = k / nz; o = (.05 * math.cos(6 * PI * fr) * (1 - .5 * z) + .10 * math.sin(PI * fr) * math.sin(PI * z)) * (lod == 0); G[k, j] = (*(p + nn * o).xy, (h - .10 * math.sin(PI * fr)) * z + .02); W[k, j] = (j / s, 1. + .999 * z)
    C.grid(G, W, 0, False, (.75, .9, .9, .8, .7, .6, .5, .4) and np.interp(np.linspace(0, 1, nz + 1), (0, 1), (.95, .55))[:, None])
    for i, p in enumerate(pts): C.rod((p.x, p.y, 0), (p.x, p.y, h + .22), .03, 1, 5); C.lathe([(.03, 0), (.055, .05), (.05, .11), (0, .20)], 6, 2, (p.x, p.y, h + .20))
    for x in (-3.2, 3.2): C.rod((x, -19, 0), (x, -19, 4.2), .07, 2, 8); C.lathe([(.05, 0), (.13, .10), (.15, .22), (.08, .36), (.10, .44), (0, .75)], 10, 2, (x, -19, 4.2))
    me = _mesh("screen", C.v, C.f, [cloth("cloth_gold_1", men=1, gold=True, fine=False), _plain("tent_wood", (.060, .036, .021)), _gild(), _plain("tent_rope", (.20, .155, .095))], C.uv, C.m, True, glow=C.g)
    return _scatter(c, "screen", [me], [dict(_item(dict(x=0, y=0, h=0, dye=RED, lit=lit, on=on, off=off, seed=.4), 0), rad=36.)])


def _lit_plain(name, col, k):
    """Plain cloth that also catches a little of the tent's own light (k), so that it reads without a real lamp."""
    m = _plain(name, col); b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b.inputs["Emission Color"].default_value = (col[0] * 2, col[1] * 1.7, col[2] * 1.2, 1); b.inputs["Emission Strength"].default_value = k; return m


def furnish(c, loc, heading=-90, kind="minister", lit=1., old=False):
    """Inside an open tent: rug, low empty seat with cushions, a tray and cup, a standing lamp that burns. The seat faces the door.
    old=True: the first version, seat far back and dark (kept for s48). Otherwise the seat stands nearer the door, pale, with three equal cushions, so that "empty" can be read."""
    k = KIND[kind]; C = _Cloth(); w, l = k["r"] * .62, (k["c"] + k["r"]) * .60
    def bx(x0, x1, y0, y1, z0, z1, m, r=0.): P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; b = len(C.v); C.v += [(*p, z0) for p in P] + [((p[0] - (x0 + x1) / 2) * (1 - r) + (x0 + x1) / 2, (p[1] - (y0 + y1) / 2) * (1 - r) + (y0 + y1) / 2, z1) for p in P]; F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]; C.f += [tuple(b + i for i in f) for f in F]; C.m += [m] * 5; C.uv += [.5] * 40
    bx(-w, w * 1.15, -l, l, .0, .03, 0); bx(-w * .92, w * 1.07, -l * .94, l * .94, .03, .036, 1); bx(-w * .78, w * .93, -l * .84, l * .84, .036, .042, 0)
    for y in (-.5, 0, .5) if old else (): bx(-.25 + w * .1, .25 + w * .1, y * l - .25, y * l + .25, .042, .047, 1)
    q = -w * .95 + (0 if old else 1.3); bx(q, q + .95, -1.25, 1.25, .04, .36, 2); bx(q + .05, q + .92, -1.2, 1.2, .36, .50, 1 if old else 6, .06)
    for y in (-.85, 0., .85): bx(q - .05, q + .17, y - .36, y + .36, .50, .92, (3 if y else 0) if old else 7, .12)
    C.lathe([(.36, .30), (.40, .32), (.40, .335), (0, .335)], 18, 4, (.35, .75, 0)); C.lathe([(.10, 0), (.03, .05), (.03, .24), (.16, .30)], 10, 4, (.35, .75, 0)); C.lathe([(.025, 0), (.045, .03), (.05, .08), (0, .075)], 10, 4, (.28, .68, .335)); C.lathe([(.05, 0), (.08, .07), (.03, .17), (.035, .22), (0, .23)], 10, 4, (.45, .86, .335))
    L = (.55, -1.15, 0); C.lathe([(.17, 0), (.15, .04), (.03, .08), (.022, .60), (.035, .64), (.022, .68), (.022, 1.12), (.10, 1.20), (.115, 1.25), (0, 1.24)], 12, 4, L); C.lathe([(.035, 1.25), (.05, 1.31), (.035, 1.40), (0, 1.50)], 8, 5, L)
    for i, z in enumerate((.0,)): pass
    me = _mesh("furniture", C.v, C.f, [_plain("rug_red", (.20, .030, .022)) if kind not in ("minister", "torn") else _plain("rug_dun", (.075, .062, .055)), _plain("rug_cream", (.42, .33, .20)), _plain("tent_wood", (.060, .036, .021)), _plain("cushion_green", (.050, .095, .060)), _gild(), _emit("lamp_flame", (1., .56, .17), 7.), _lit_plain("seat_pale", (.52, .43, .29), .13), _lit_plain("cushion_sage", (.13, .17, .12), .06)], C.uv, C.m, True); me.set_sharp_from_angle(angle=.7)
    return _ob("furniture", me, c, (loc[0], loc[1], loc[2] if len(loc) > 2 else 0), math.radians(heading))


def collapsing(c, kind, loc, heading=-90, start=30, lit=1., dye=None, off=None, seconds=2.6, seed=.3, lod=1, burn=None):
    """The tent falls: its poles are cut at `start` and topple, the cloth sinks after them (a real cloth simulation, stored as shape keys). off = lamp dies (default start + 22)."""
    src = tent_mesh(kind, lod); K = KIND[kind]; me = src.copy(); me.name = f"collapsing_{kind}"; import bmesh; sc = bpy.context.scene; keep = sc.frame_start, sc.frame_end, sc.frame_current
    m = K["K"] * (6 if K["r"] <= 3 and lod == 0 else 8 if lod == 0 else 3); nr, nw = (14, 10) if lod == 0 else (6, 3); q = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", q); q = q.reshape(-1, 3)      # sew wall and valance to the eave
    
    for i in (1, 2, 3): q[(nr + i) * m:(nr + i + 1) * m] = q[:m]
    q[(nr + 4 + nw) * m:(nr + 5 + nw) * m] = q[:m]; me.vertices.foreach_set("co", q.ravel())
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != 0], context="FACES"); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.03); bm.to_mesh(me); bm.free()
    tmp = kit.collection("sim"); o = _ob("sim", me, tmp); n = len(me.vertices); co = np.zeros(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); g = o.vertex_groups.new(name="pin"); H = K["H"]
    for i in np.nonzero((co[:, 2] > H * .93) & (np.abs(co[:, 0]) < .5))[0]: g.add([int(i)], 1., "REPLACE")
    o.shape_key_add(name="Basis"); k = o.shape_key_add(name="fall"); N = int(seconds * 30); p2 = co.copy(); top = co[:, 2] > H * .8; p2[top] += (1.9 * K["r"] * .5, K["r"] * .35, -H * .86); k.data.foreach_set("co", p2.astype(np.float32).ravel())
    for u in range(0, 13): a = u / 12; k.value = a * a; k.keyframe_insert("value", frame=1 + N * .62 * a)
    cl = o.modifiers.new("cloth", "CLOTH"); s = cl.settings; s.quality = 6; s.mass = .35; s.air_damping = 1.6; s.tension_stiffness = 12; s.compression_stiffness = 4; s.bending_stiffness = .12; s.vertex_group_mass = "pin"; cl.collision_settings.collision_quality = 2; cl.collision_settings.distance_min = .03; cl.collision_settings.use_self_collision = False
    fl = _ob("floor", _mesh("floor", [(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)]), tmp); fl.modifiers.new("col", "COLLISION"); fl.collision.thickness_outer = .03
    sc.frame_start, sc.frame_end = 1, N + 30; cl.point_cache.frame_start, cl.point_cache.frame_end = 1, N + 30; R = []
    for f in range(1, N + 31):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg).to_mesh(); q = np.zeros(n * 3); e.vertices.foreach_get("co", q); R.append(q)
    final = me.copy(); final.shape_key_clear() if hasattr(final, "shape_key_clear") else None; new = _ob(f"collapsing_{kind}", final, c, (loc[0], loc[1], loc[2] if len(loc) > 2 else 0), math.radians(heading))
    if final.shape_keys: new.shape_key_clear()
    for i, q in enumerate(R[::2]): new.shape_key_add(name=f"k{i}").data.foreach_set("co", q.astype(np.float32))
    sk = final.shape_keys; sk.use_relative = False; b = sk.key_blocks; sk.eval_time = b[0].frame; sk.keyframe_insert("eval_time", frame=start); sk.eval_time = b[len(b) - 1].frame; sk.keyframe_insert("eval_time", frame=start + len(R))
    import build_ships
    for fc in build_ships._fcurves(sk.animation_data.action):
        for q in fc.keyframe_points: q.interpolation = "LINEAR"
    for x in (o, fl): bpy.data.objects.remove(x)
    bpy.data.collections.remove(tmp); sc.frame_start, sc.frame_end = keep[:2]; sc.frame_set(keep[2]); dye = dye or (RED if K.get("gold") else PALE if K["r"] > 3 else CREAM[0])
    for a, v in dict(dye=dye, tint=_tint(dye)).items(): new[a] = v
    for a, v in dict(lit=lit, on=-999., off=float(off if off is not None else start + 22), seed=seed, rad=K["r"], ridge=K["c"], mood=1.).items(): new[a] = float(v)
    return new


# ------------------------------------------------------------------ the whole camp
def camp(c, cam=((0, -140),), F=1, night=None, lights=None, mood=0., lod=(45., 150.), reach=1500., forest_=True, animals_=True, market_=True, fires_=True, skip=None, seed=4, cut=None, posts=()):
    """Builds everything and returns plan(). cam: (x, y) points the camera passes (flames face the last one; give (x, y, z) if it is high).
    lights, mood, skip: see the module docstring. night None = from light(). cut(x, y) -> True removes whatever the camera never sees (saves time)."""
    sc = bpy.context.scene; night = bool(sc.get("camp_night", 1)) if night is None else night; P = plan(seed); cam = [tuple(p) for p in cam]; last = (*cam[-1], 2.)[:3]; t0 = time.time(); L, items, protos, ix = [], [], [], {}
    GLOW_AT = (*(sum(p[i] for p in cam) / len(cam) for i in (0, 1)), 190.); glow_maps([], inner=GLOW_AT)          # BEFORE any cloth is made: materials remember where the picture lies (until 24 Dec the tents read their firelight metres off)
    near = lambda x, y: min(math.hypot(x - p[0], y - p[1]) for p in cam)
    for t in P.tents:
        t = dict(t); d = near(t["x"], t["y"])
        if (skip and skip(t)) or math.hypot(t["x"], t["y"]) > reach or (cut and cut(t["x"], t["y"])): continue
        t["on"], t["off"] = lights(t) if lights else (-999, 9999); t["mood"] = mood(t) if callable(mood) else mood
        if not night: t["lit"] = float(sc.get("camp_lamps", 0.)) if t["group"] == "red" else 0.          # by day only the sultan's own lamps may still burn
        big = KIND[t["kind"]]["r"] > 3; k = 1.7 if big else 1.; l = 0 if d < lod[0] * k else 1 if d < lod[1] * k * (1.6 if t["group"] == "red" else 1) else 2; key = (t["kind"], l)
        if key not in ix: ix[key] = len(protos); protos.append(tent_mesh(*key))
        items.append(_item(t, ix[key], ground(t["x"], t["y"])))
        if t["lit"] > 0: r = KIND[t["kind"]]["r"]; L.append((t["x"], t["y"], (.42 if r < 3 else .62) * t["lit"], r * 1.25 * t.get("reach", 1.), t["on"], t["off"]))          # a lights() function may set t["reach"]
    fr = [p for p in P.fires if math.hypot(*p) < reach and not (cut and cut(*p))] if fires_ else []; FT = {}
    for p in fr:
        t = dict(x=p[0], y=p[1], lit=1., group="fire", seed=random.Random(p[0]).random()); on, off = lights(t) if lights else (-999, 9999); FT[p] = (max(on, -99), 1., off)
        if night: L.append((*p, 1.35, 2.3, on, off))
    for p in posts: L.append((p[0], p[1], .5, 1.9, p[2] if len(p) > 2 else -999, p[4] if len(p) > 4 else 9999))
    glow_maps(L if night else [], inner=GLOW_AT); _scatter(c, "tents", protos, items); screen(c, P, lit=.55 if night else .5 * float(sc.get("camp_lamps", 0.)), lod=0 if near(0, -19) < 90 else 1); make_ground(c, cam[-1][:2])
    if night and fires_: fires(c, [p + FT[p] for p in fr], last)
    if posts: torch_post(c, posts, last)
    if forest_: forest(c, last)
    if animals_: animals(c, P)
    if market_: market(c, P, .6 if night else 0.)
    for m in S.materials(): fire_light(m, .9, rim=.20 if night else 0.)
    print(f"CAMP tents={len(items)} lights={len(L)} {time.time() - t0:.1f}s"); return P


# ------------------------------------------------------------------ previews: run_blender.py blender/build_camp.py <name> [w h samples] -> review/camp/<name>.png
def _flat(c): glow_maps([]); g = kit.Mesh(); g.box(-90, 90, -90, 90, -1, 0); return make_ground(c, (0, 0))
def _line(c, look):
    exp = light(look); n = look == "night"; T = [("minister", 0, 0), ("sultan", 24, 2), ("sultan_round", 41, 0), ("round", -15, 1), ("bell2", -24.5, -2), ("bell", -31, -2), ("low", -37, -2.5), ("household", 51, -2)]
    glow_maps([(x, y, .55, KIND[k]["r"] * 1.25, -999, 9999) for k, x, y in T] if n else [], (0, 0, 190)); make_ground(c, (0, 0)); [tent(c, k, (x, y), -90 + 14 * math.sin(x), lit=1.05 if n else 0, seed=.13 + .11 * i) for i, (k, x, y) in enumerate(T)]; furnish(c, (0, 0), -90 + 0)
    for i, x in enumerate((6.8, 32.5, -9.5)): S.spawn(c, "azap", "idle", (x, -8, 0), heading=200, variant=i, phase=9 * i)
    [fire_light(m) for m in S.materials()]; kit.camera((7, -52, 4.2), (7, 0, 3.6), 21); return exp


def _view(name, c):
    if name == "line_night": return _line(c, "night")
    if name == "line_day": return _line(c, "day")
    if name in ("pale", "red"):
        k = "minister" if name == "pale" else "sultan"; exp = light("night"); glow_maps([(0, 0, .6, 6., -999, 9999)]); make_ground(c, (0, 0)); tent(c, k, (0, 0), -90, lit=1.1, seed=.62, mood=0); furnish(c, (0, 0), -90, k); kit.camera((8, -17, 1.7), (.4, 0, 3.4), 32); return exp
    if name == "collapse":
        exp = light("night"); glow_maps([(-9, 3, 1.3, 2.3, -999, 9999), (8, -7, 1.2, 2.3, -999, 9999)], (0, 0, 190)); make_ground(c, (0, 0)); collapsing(c, "minister", (0, 0), -90, start=1); collapsing(c, "bell2", (-11, -3), -90, start=8); kit.camera((3, -22, 2.2), (-3, 0, 2.6), 28); return exp
    if name == "s40":                                             # the test still: crane up from the pale tent to the red ones, still lit, beyond the ring
        exp = light("night"); a, z = (3.5, -131, 2.2), (15, -147, 19.); F = 246
        P = camp(c, [a, z], F, lights=wake(0, -112, 10, .62), mood=1., posts=[(-4.2, -121.5), (4.6, -121.2), (-7.5, -132), (30, -128), (-26, -122)]); furnish(c, (0, -112), -90); stars(c, z)
        for i, (x, y, h) in enumerate(((-5.8, -124, -70), (-9.4, -121.5, -40), (7.8, -122.6, -110), (12.5, -118, 160), (17, -109, 200), (-14, -106, 20), (24, -99, 180), (-19, -117, -20))): S.spawn(c, ("azap", "janissary", "azap", "ottoman_standard")[i % 4], "idle", (x, y, 0), heading=h, phase=i * 9, palette=i)
        S.crowd(c, "azap", "run", (-30, -92, 34, -70), 26, seed=3, heading=20, lod=1); [fire_light(m, .9) for m in S.materials()]
        for f, p, t in ((1, a, (0, -112, 2.6)), (F, z, (-1, -10, .5))):
            if f == 1: o = kit.camera(p, t, 34)
            o.location = p; o.rotation_euler = (V(t) - V(p)).to_track_quat("-Z", "Y").to_euler(); o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        return exp
    exp = light({"top_day": "day", "dawn": "dawn", "animals": "dawn", "horses": "dawn", "moon": "moon", "market": "evening"}.get(name, "night"))
    if name in ("top_night", "top_day"): camp(c, [(0, -90, 150)], forest_=False); kit.camera((0, -235, 150), (0, -22, 0), 32)
    elif name == "edge": y = edge(6) - 7; z = ground(6, y) + 2.4; camp(c, [(0, -330), (6, y, z)], lod=(60, 140)); stars(c, (6, y, z)); kit.camera((6, y, z), (0, 0, 14.), 42)
    elif name == "ring": camp(c, [(20, -84, 1.7)]); kit.camera((13, -80, 1.7), (-1, 0, 5), 30)
    elif name == "animals": camp(c, [(190, -80, 1.7)], forest_=False); kit.camera((186, -76, 1.9), (194, -50, 1.2), 32)
    elif name == "moon":
        z = (-20, 62, 1.9); camp(c, [z], forest_=False, animals_=False, market_=False); stars(c, z); moon(c, z, -42, 5.2, 2.6, 1); kit.camera(z, V(z) + V((math.cos(math.radians(-45)), math.sin(math.radians(-45)), .115)) * 50, 45)
    elif name == "horses": camp(c, [(66, -224, 1.7)], forest_=False); kit.camera((60, -221, 1.9), (76, -209, 1.1), 35)
    elif name == "dawn": camp(c, [(10, -150, 3.)]); kit.camera((5, -158, 3.), (3, 0, 7), 35)
    elif name == "market": camp(c, [(-232, -1, 1.7)]); kit.camera((-240, 1.4, 1.8), (-150, 0, 2.2), 30)
    return exp


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; size = [int(q) for q in a if q.isdigit()] or [1280, 720, 12]; os.makedirs(os.path.join(kit.EP, "review", "camp"), exist_ok=True)
    for name in [q for q in a if not q.isdigit()]:
        kit.reset(); _protos.clear(); GLOW.clear(); S._lib.clear(); S._parts.clear(); c = kit.collection("camp"); t = time.time(); exp = _view(name, c); print(f"BUILD {name} {time.time() - t:.1f}s", flush=True)
        for f in dict(s40=(1, 120, 239, 240), collapse=(1, 18, 36, 70)).get(name, (1,)): bpy.context.scene.frame_set(f); t = time.time(); kit.render(f"camp/{name}" + (f"_{f:03d}" if name in ("s40", "collapse") else ""), *size, exp); print(f"FRAME {name} {f} {time.time() - t:.1f}s", flush=True)
