"""All 2034 rows in the containment hall: s01 s02 s03 s04 s24 s37 s39 s45 s46 s47 s49 s54 s55 s57 s58. Owner: lab.
Frames of the voice are FILM frames of shots_raw.json; T(film) gives the frame inside the sub-shot. `run_blender.py blender/shots_lab.py plates` makes the two mirrored pictures first."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import numpy as np
import shotlib, fx
import build_lab as L, build_vance as VA, build_aether as A
ROWS = {r["id"]: r for r in (lambda d: d if isinstance(d, list) else d.get("shots") or d.get("rows"))(shotlib.json.load(open(os.path.join(kit.EP, "shots_raw.json"), encoding="utf-8")))}
LEAN = (-2.93, -7.60, 0.); EVENTS = []; GLASS = ((0, L.GLASS_IN, 0), (0, -1, 0)); PLATE = os.path.join(L.TEX, "plate_{}.png")
def shot(id, at, frames):
    """Sub-shot at film frames row.start + at ...; the builder gets T, the frame inside the shot of a film frame."""
    row = id[:3]; st = ROWS[row]["start_frame"] + at
    def deco(fn):
        def go(c, F): return fn(c, F, lambda film: film - st + 1)
        go.__name__ = id; shotlib.shot(id, row=row, at=at, frames=frames)(go); return go
    return deco
def ev(id, film, what): EVENTS.append(dict(row=id[:3], shot=id, event=what, frame=int(film)))
def dof(cam, target, fstop=2.8):
    """Focus stays on one point while the camera moves."""
    o = bpy.data.objects.new("focus", None); bpy.context.scene.collection.objects.link(o); o.location = target; cam.data.dof.use_dof = True; cam.data.dof.focus_object = o; cam.data.dof.aperture_fstop = fstop; return o
EE = shotlib._eevee
def end(lab, state):
    bpy.context.view_layer.update()                # light links once came out empty for a whole shot (AETHER white): set them again on the finished scene
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.light_linking.receiver_collection: k = o.light_linking.receiver_collection; o.light_linking.receiver_collection = None; o.light_linking.receiver_collection = k; o.update_tag()
    shotlib._eevee = EE; L.mirror(); L.finish(state); bpy.context.scene.eevee.shadow_ray_count = 2; return lab.exposure

# ------------------------------------------------------------------ the scene that comes three times
MARK = (1.31, -2.80, 0.); MAN = (.42, -1.45, 0.); FACE = (.39, -1.90, 1.50); SIDE = (.02, -2.0, 1.52); KEY = tuple(L.PANEL)
A0, A1 = ((.60, -4.55, 2.10), (.985, -2.10, 1.575), 46), ((.63, -4.48, 2.07), (.985, -2.10, 1.585), 51)      # hook camera: start and end of its push
def lamp(c, name, loc, tgt, w, col, size=.5, sh=False): l = L._area(c, name, loc, tgt, size, sh); l.data.energy = w; l.data.color = col; return l
def trapped(c, f0, acts, shut=True, state="alarm", visor="gold", seed=1, mark=None, man=None, turn=116, closing=None, **kw):
    """Hall, Vance behind the glass, AETHER at the panel. f0 = frame of the slam (None: the door is shut from the start)."""
    lab = L.Lab(c, state); lab.dv = .54 if closing else lab.dv; lab.shut() if f0 is None else lab.slam(f0, closing, "close") if closing else lab.slam(f0)
    v = VA.vance(c, man or MAN, 270, acts=acts, glass=GLASS, seed=seed, **kw)
    a = A.AETHER(c, mark or MARK, turn, pose="stand", visor=visor); a.look(-30, SIDE, 10)
    no = bpy.data.collections.new("not_aether"); no.objects.link(a.ob)              # the machine stays a dark shape in front: the lamps for the man do not touch it
    for q in ("front", "key", "fill"): lab.lights[q].light_linking.receiver_collection = no
    for q in no.collection_objects.values(): q.light_linking.link_state = "EXCLUDE"
    lab.porcelain = lamp(c, "porcelain", (2.9, -4.4, 2.6), (1.5, -2.8, 1.6), 9, (1., .82, .60)); lamp(c, "panelkey", (.55, -3.2, 1.75), KEY, 1.6, (1., .90, .74), .25)
    return lab, v, a
def push(cam0, cam1, F, last=32, share=.45):
    """A straight push that never stands still and grows stronger over the last `last` frames."""
    w = lambda f: (1 - share) * (f - 1) / (F - 1) + share * max(0., (f - F + last) / last) ** 2; X = lambda a, b, u: tuple(V(a).lerp(V(b), u)); cam = cam_move([(1, *cam0), (F, *cam1)], cam0[2]); prev = None
    for f in range(1, F + 1):
        p, t = X(cam0[0], cam1[0], w(f)), X(cam0[1], cam1[1], w(f)); q = (V(t) - V(p)).to_track_quat("-Z", "Y"); q.make_compatible(prev) if prev else None; prev = q; cam.location, cam.rotation_quaternion = p, q; cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.lens = cam0[2] + (cam1[2] - cam0[2]) * w(f); cam.data.keyframe_insert("lens", frame=f)
    return cam
def jolt(lab, cam, F, blows):
    """The glass gives by a few millimetres and the picture shakes for four frames. blows = [(frame, strength)]"""
    d = lab.dr; y = d.location.y; k = {}
    for h, a in blows:
        for i, u in enumerate((0, 1., -.6, .35, -.15, 0)): k[h - 1 + i] = u * a
    for f in range(1, F + 1): u = k.get(f, 0.); d.location.y = y - .006 * u; d.keyframe_insert("location", index=1, frame=f); cam.data.shift_y = .0034 * u; cam.data.shift_x = -.0016 * u; cam.data.keyframe_insert("shift_y", frame=f); cam.data.keyframe_insert("shift_x", frame=f)
BLOWS = (29, 47)                                  # the two blows of the fist, frames after the slam
def hook_a(c, F, T, slam, visor, id, first, blows=BLOWS, slide=None):
    """He runs at the closing gap; the door shuts in front of him; shoulder and forearms, two blows, one flat palm. The same in s01, s46 and s54."""
    h = [slam + b for b in blows]; nm = VA.pounding("pound_" + id, h); m = MAN; r = slam - 15; late = r > 1; q0 = h[1] + (9 if blows is BLOWS else 3)
    acts = [(1, "dash"), (r - 3, "lunge", 7)] if late else [(1, "lunge")]          # late slam (s46, s54): he comes running from the back while the door closes
    acts += [(slam - 1, "impact", 5), (slam + min(11, blows[0] - 9), nm, 9 if blows is BLOWS else 7), (q0, "plead", 14 if blows is BLOWS else 6)] + ([(T(slide), "plead_low", 24)] if slide else [])
    way = ([(1, m[0] - .52, -.56 + .064 * (r - 1), 0, 288)] if late else []) + [(r, m[0] - .34, -.56, 0, 292)]
    lab, v, a = trapped(c, slam, acts, visor=visor, closing=slam - 2 if late else None, move=way + [(slam + 3, m[0] - .01, m[1] + .02, 0, 272), (slam + 9, *m, 270), (F + 9, *m, 270)]); lab.alarm(1, F, 66, first); lab.panel(1, "alert", 0)
    film = 1 - T(0); ev(id, slam - 1 + film + 0, "door hit: the door hits the post"); [ev(id, slam - 1 + film + 3 + 2 * i, "bolt %d goes home" % (i + 1)) for i in range(5)]; ev(id, slam + film + 3, "body hits glass"); [ev(id, q + film - 1, "fist hit") for i, q in enumerate(h)]; ev(id, q0 + film - 1 + (13 if blows is BLOWS else 5), "palm on glass"); slide and ev(id, slide, "palm slides")
    lab.breath(h[1] + 14, (m[0] - .02, 1.42), .20, 90, .45); cam = push(A0, A1, F); dof(cam, (m[0], -1.95, 1.4), 2.2); jolt(lab, cam, F, [(slam, 1.), (slam + 4, .9)] + [(q, .8) for q in h]); a.glow = 6.; a.visor(-40, visor, 1, 2.6); return lab, v, a

@shot("s01", 0, 135)
def s01(c, F, T):                                 # the door hits on film frame 15
    lab, v, a = hook_a(c, F, T, T(15), "gold", "s01", 150); import vance_polish as VP; VP.polish(v); VP.glaze(c, -.63, .63, L.GLASS_OUT - .003, .12, 2.36, .030, parent=lab.dr)
    for q, w in (("front", .65), ("fill", .65), ("key", .70)): lab.lights[q].data.energy *= w
    a.look(T(60), tuple(V(SIDE) + V((.10, 0, -.02))), 30); a.key(T(40), dict(hro=(4, 4, 0)), 40); return end(lab, "alarm")

def portrait_plate():
    """The picture for portrait_film(). Not called from the command line on purpose: what the command line can reach counts as code of every shot (clip_store.py).
    Run it from Blender's Python: import shots_lab; shots_lab.portrait_plate()"""
    kit.reset(); c = kit.collection("p"); w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    VA.vance(c, MAN, 270, acts=[(1, "portrait")], glass=GLASS, look=[(1, (.35, -3.6, 1.62))]); lamp(c, "k", (-.7, -3.5, 2.2), (.40, -1.7, 1.45), 26, (1., .86, .68), .5); lamp(c, "f", (1.5, -3.3, 1.7), (.40, -1.7, 1.4), 9, (1., .80, .62), .6)
    bpy.context.scene.frame_set(20); kit.camera((.265, -4.1, 1.52), (.265, -1.7, 1.475), 133); kit.render("../blender/lab_tex/plate_portrait", 1024, 1024, 16, .3)
def portrait_film(a, image, at=(.012, -.060), size=.165, strength=1.2, tint=.35):
    """The man in its faceplate, large and upright: the picture keeps upright to the camera, is centred on a point below the slit that goes with the head,
    and is bent a little towards the edges. (a.reflect() is the exact mirror of the curved face; it shrinks and curls a person.)"""
    a.reflect(image, (0, -3, 1.5), (1, 0, 0), (0, 0, 1), (1, 1), strength, tint=tint); o = a.film[-1]; m, n = kit._start("aether_portrait"); m.surface_render_method = "BLENDED"
    vm = lambda op, *x: n("ShaderNodeVectorMath", props=dict(operation=op), **{f"i{i}": q for i, q in enumerate(x)}).outputs
    tc = n("ShaderNodeTexCoord").outputs["Object"]; p = A.HC + np.array((.09, at[0], at[1]))
    cam = lambda q: n("ShaderNodeVectorTransform", props=dict(vector_type="POINT", convert_from="OBJECT", convert_to="CAMERA"), Vector=q).outputs[0]
    pt = n("ShaderNodeCombineXYZ", i0=float(p[0]), i1=float(p[1]), i2=float(p[2])).outputs[0]; q = n("ShaderNodeSeparateXYZ", i0=vm("SUBTRACT", cam(tc), cam(pt))[0]).outputs
    x, y = n.math("DIVIDE", q[0], size), n.math("DIVIDE", q[1], size); x2 = n.math("MULTIPLY", x, x)
    u = n.math("ADD", n.math("MULTIPLY", x, n.math("ADD", 1., n.math("MULTIPLY", x2, 1.05))), .5); v = n.math("ADD", n.math("SUBTRACT", y, n.math("MULTIPLY", x2, .30)), .5)
    im = bpy.data.images.load(image, check_existing=True); tx = n("ShaderNodeTexImage", Vector=n("ShaderNodeCombineXYZ", i0=u, i1=v).outputs[0], props=dict(image=im, extension="CLIP"))
    soft = lambda w: n("ShaderNodeMapRange", i0=n.math("ABSOLUTE", n.math("SUBTRACT", w, .5)), i1=.5, i2=.36, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]
    side, up = A._slit(n, tc); under = n("ShaderNodeMapRange", i0=up, i1=-2., i2=-6., props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]
    k = n.math("MULTIPLY", n.math("MULTIPLY", soft(u), soft(v)), n.math("MULTIPLY", under, n("ShaderNodeMapRange", i0=side, i1=66., i2=52., props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]))
    ge = n("ShaderNodeNewGeometry"); k = n.math("MULTIPLY", k, n("ShaderNodeMapRange", i0=vm("DOT_PRODUCT", ge.outputs["Incoming"], ge.outputs["Normal"])["Value"], i1=.22, i2=.62, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0])      # fades where the face turns away, so nothing spills past its edge
    col = n.mix(tint, tx.outputs[0], n.mix(1., tx.outputs[0], (1., .66, .30, 1), "MULTIPLY"))
    # what makes it a mirror and not a print: the lit edges of the room bend down both sides of the curved plate, red (it breathes with the alarm) and amber, and the plate shines where it turns away
    bar = lambda a, w: n("ShaderNodeMapRange", i0=n.math("ABSOLUTE", n.math("SUBTRACT", x, n.math("ADD", a, n.math("MULTIPLY", n.math("MULTIPLY", y, y), -.30 * a)))), i1=w, i2=w * .25, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]
    on = n.math("MULTIPLY", under, n("ShaderNodeMapRange", i0=n.math("ABSOLUTE", y), i1=.62, i2=.30, props=dict(interpolation_type="SMOOTHSTEP")).outputs[0]); t = n("ShaderNodeValue"); t.outputs[0].driver_add("default_value").driver.expression = ".62+.38*sin(frame*.0952)"
    red = n("ShaderNodeEmission", Color=(1., .055, .03, 1), Strength=n.math("MULTIPLY", n.math("MULTIPLY", n.math("ADD", bar(-.40, .030), n.math("MULTIPLY", bar(-.33, .012), .6)), on), n.math("MULTIPLY", t.outputs[0], .85))); amb = n("ShaderNodeEmission", Color=(1., .50, .16, 1), Strength=n.math("MULTIPLY", n.math("MULTIPLY", bar(.43, .026), on), .34))
    rim = n("ShaderNodeEmission", Color=(1., .80, .62, 1), Strength=n.math("MULTIPLY", n.math("MULTIPLY", n.math("POWER", n("ShaderNodeLayerWeight", Blend=.5).outputs["Facing"], 3.), under), .10)); add = lambda p, q_: n("ShaderNodeAddShader", i0=p.outputs[0], i1=q_.outputs[0])
    n("ShaderNodeOutputMaterial", Surface=add(add(add(add(n("ShaderNodeBsdfTransparent"), n("ShaderNodeEmission", Color=col, Strength=n.math("MULTIPLY", k, strength))), red), amb), rim).outputs[0]); o.data.materials[0] = m; return o
def hook_b(c, F, visor, look0):
    lab, v, a = trapped(c, None, [(1, "plead"), (int(F * .5), "plead", 18)], visor=visor, mark=(1.42, -2.95, 0)); lab.panel(1, "alert", 0); lab.porcelain.data.energy = 2.2; lab.lights["sky"].light_linking.receiver_collection = lab.lights["front"].light_linking.receiver_collection; return lab, v, a
CB0, CB1 = ((1.02, -4.40, 2.34), (.66, -2.15, 1.40)), ((.98, -4.12, 2.26), (.68, -2.15, 1.42))   # behind its shoulder: man, panel, porcelain
@shot("s02a", 0, 112)
def s02a(c, F, T):                                # red light; it turns its head from the man to the panel
    lab, v, a = hook_b(c, F, "gold", 0); lab.alarm(1, F, 66, 285); a.glow = 5.; a.look(T(196), KEY, 34); cam = cam_move([(1, *CB0), (F, *CB1)], 32); dof(cam, (0, -1.9, 1.5), 3.5); return end(lab, "alarm")
@shot("s02b", 112, 112)
def s02b(c, F, T):                                # its face; the lit room with the man lies bent over the dark faceplate, below the slit
    lab, v, a = trapped(c, None, [(1, "plead")], visor="gold"); lab.alarm(1, F, 66, 20, 55); a.look(-20, (.35, -2.0, 1.62), 10); a.look(T(290), KEY, 40); a.glow = .8
    e = V(a.eye_at(1)); d = V((-.70, .714, 0)); portrait_film(a, PLATE.format("portrait2"), strength=1.0)
    for o in a.film: c.objects.link(o) if o.name not in c.objects else None        # reflect() uses the first collection of AETHER, which can be the light-link one
    for k, w in (("fill", .0), ("front", .0), ("sky", .03), ("key", .0), ("room", .10), ("rim", .5)): lab.lights[k].data.energy *= w
    lab.porcelain.data.energy = .08; bpy.data.objects["panelkey"].data.energy = .05; lamp(c, "edge", tuple(e + V((.75, .55, .55))), tuple(e), .55, (1., .80, .56), .25); cam = cam_move([(1, tuple(e + V((-.84, .35, -.10))), tuple(e + V((0, .01, -.066)))), (F, tuple(e + V((-.68, .26, -.06))), tuple(e + V((0, .01, -.062))))], 70); dof(cam, tuple(e + V((-.012, .006, -.045))), 9.); return end(lab, "alarm")

@shot("s03a", 0, 84)
def s03a(c, F, T):                                # order with the signature, then the covered red button
    lab = L.Lab(c, "alarm"); lab.shut(); lab.alarm(1, F, 70, 200); P, B = L.PAPER, L.BUTTON; lab.sign(-60, -10)
    lamp(c, "desk", (-3.75, -6.55, 1.75), (-3.05, -7.08, .95), 7, (1., .82, .58), .25); cam = cam_move([(1, (-3.42, -7.72, 1.36), tuple(P + V((.02, .0, 0)))), (F, (-2.70, -7.60, 1.20), tuple(B + V((-.03, .01, 0))))], 48)
    o = dof(cam, tuple(P), 4.); o.keyframe_insert("location", frame=T(398)); o.location = B; o.keyframe_insert("location", frame=T(428)); return end(lab, "alarm")
@shot("s03b", 84, 51)
def s03b(c, F, T):                                # its hand passes over the panel and comes to CANCEL
    lab = L.Lab(c, "alarm"); lab.shut(); lab.alarm(1, F, 70, 330); lab.panel(1, "alert", 0); K = V(KEY); h = A.hand_only(c, "R", tuple(K + V((.20, -.120, .16))), (0, 1, 0), (-.25, .10, 1), "relax", 24)
    h.key(2, tuple(K + V((.035, -.075, .015))), (0, 1, 0), (-.12, .18, 1), "point", 44); lamp(c, "mk", (.55, -2.75, 1.75), KEY, 2.2, (1., .86, .64), .16); cam = cam_move([(1, (.86, -2.78, 1.33), (1.17, -2.142, 1.235)), (F, (.93, -2.70, 1.27), (1.16, -2.142, 1.215))], 50); dof(cam, KEY, 5.6); return end(lab, "alarm")

def cancel(c, F, T, film, cam0, cam1, lens, last, tail):
    """One finger presses CANCEL on film frame `film`; the red light stops; amber, then dim. AETHER, the lit key and the man stay readable to the last frame."""
    p = T(film); lab, v, a = trapped(c, None, [(1, "plead"), (p + 9, "sink", 50)], visor="gold", look=[(1, tuple(V(MARK) + V((-.05, .1, 1.72)))), (p + 8, KEY, 16)], face=[(1, "shout"), (p + 4, {"fear": .75}, 12)]); lab.panel(1, "alert", 0); K = V(KEY)
    a.look(-20, KEY, 10); a.hand(-10, "L", tuple(K + V((.03, -.075, .03))), (0, 1, 0), "press", 8); a.hand(p - 13, "L", tuple(K + V((0, -.002, 0))), (0, 1, 0), "press", 13); a.hand(p + 14, "L", tuple(K + V((.05, -.10, .02))), (0, 1, 0), "press", 24)
    lab.alarm(1, p + 1, 66, 150); lab.press(p, 9); lab.panel(p + 2, "cancelled", 3); lab.state(p + 1, "sealed", 14); lab.state(p + 24, last, tail); a.look(p + 26, FACE, 30); a.visor(p + 3, "red", 16)
    lamp(c, "keep", (.45, -3.0, 1.7), KEY, 2.2, (1., .66, .34), .2); cam = cam_move([(1, *cam0), (F, *cam1)], lens); dof(cam, (.5, -2.05, 1.4), 5.); return lab, v, a
@shot("s04", 0, 102)
def s04(c, F, T):
    lab, v, a = cancel(c, F, T, 528, ((.60, -4.55, 2.10), (.985, -2.10, 1.555)), ((.63, -4.30, 2.06), (.985, -2.10, 1.545)), 47, "dark", 34); ev("s04", 528, "CANCEL is pressed (quiet click), alarm stops"); ev("s04", 545, "palm slides"); return end(lab, "sealed")

@shot("s24", 0, 105)
def s24(c, F, T):                                 # a hand comes and stops over the red button
    lab = L.Lab(c, "sealed"); lab.shut(); lab.cover(-60, 105, 10); lab.pulse(1.2, 60); B = L.BUTTON; v = VA.vance(c, LEAN, 88, acts=[(1, "sign")], face=[(1, {"fear": .4})])
    v.hand(-20, "R", tuple(B + V((.30, -.34, .20))), (0, 0, -1), (-.55, .8, .05), "rest", 5); v.hand(T(5688), "R", tuple(B + V((.012, -.030, .068))), (0, 0, -1), (-.20, .97, 0), "flat", 26)
    lamp(c, "desk", (-3.5, -6.5, 1.8), tuple(B), 9, (1., .74, .44), .2); cam = cam_move([(1, (-1.98, -7.20, 1.20), tuple(B + V((0, -.075, .040)))), (F, (-2.10, -7.17, 1.16), tuple(B + V((0, -.065, .045))))], 45); dof(cam, tuple(B), 4.); ev("s24", 5714, "hand stops above the button (no touch)"); return end(lab, "sealed")

# ------------------------------------------------------------------ 2034, the good year
@shot("s37a", 0, 105)
def s37a(c, F, T):
    lab = L.Lab(c, "day"); a = A.AETHER(c, (0, -12.00, 0), 270, visor="off"); lab.panel(1, "off", 0); lamp(c, "group", (-1.5, -16.5, 4.2), (0, -12.4, 1.2), 320, (1., .92, .80), 1.2); VA.vance(c, (-1.15, -12.95, 0), 40, [(1, "still")], who="tech_a", seed=2, look=[(1, (0, -12.00, 1.8))]); VA.vance(c, (1.25, -12.75, 0), 145, [(1, "still")], who="tech_b", seed=3, look=[(1, (0, -12.00, 1.8))])
    VA.vance(c, (-1.95, -12.75, 0), 22, [(1, "still")], look=[(1, (0, -12.00, 1.8))]); cam_move([(1, (-2.6, -20.6, 1.30), (.05, -11.5, 1.95)), (F, (-1.9, -18.7, 1.45), (.0, -11.5, 1.75))], 32); return end(lab, "day")
@shot("s37b", 105, 124)
def s37b(c, F, T):                                # the visor opens on its name; two people step back
    lab = L.Lab(c, "day"); a = A.AETHER(c, (0, -12.00, 0), 270, visor="off"); lab.panel(1, "off", 0); bpy.data.objects["shaft"].hide_render = True; a.key(-30, dict(hro=(0, 20, 0)), 5); a.key(T(8878), "stand", 26); a.visor(T(8884), "cyan", 14); ev("s37", 8884, "visor lights for the first time")
    VA.vance(c, (-1.02, -11.50, 0), 330, [(1, "still"), (T(8890), "step_back", 14)], who="tech_a", seed=2, move=[(1, -.86, -11.72, 0, 330), (T(8890), -.86, -11.72, 0, 330), (T(8908), -1.16, -11.42, 0, 332), (F + 9, -1.16, -11.42, 0, 332)], face=[(1, None), (T(8890), {"fear": .45}, 10)], look=[(1, (0, -12.00, 1.8))]); VA.vance(c, (1.05, -11.40, 0), 215, [(1, "still"), (T(8894), "step_back", 14)], who="tech_b", seed=3, move=[(1, .92, -11.66, 0, 215), (T(8894), .92, -11.66, 0, 215), (T(8913), 1.20, -11.34, 0, 213), (F + 9, 1.20, -11.34, 0, 213)], face=[(1, None), (T(8894), {"fear": .4}, 10)], look=[(1, (0, -12.00, 1.8))])
    lamp(c, "facekey", (-1.3, -14.05, 2.7), (0, -11.95, 1.8), 34, (1., .88, .70), .5); cam = cam_move([(1, (.62, -14.80, 1.62), (.10, -11.95, 1.72)), (F, (.40, -14.20, 1.68), (.06, -11.95, 1.77))], 42); dof(cam, (0, -12.13, 1.85), 2.8); return end(lab, "day")

@shot("s39", 0, 141)
def s39(c, F, T):                                 # side by side at the glass, seen from inside: he laughs, it tilts its head
    lab = L.Lab(c, "day"); lab.shut(); v = VA.vance(c, (-.52, -2.95, 0), 82, [(1, "still"), (T(9282), "laugh", 16)], face=[(1, {"warm": .3}), (T(9282), "warm", 12)], look=[(1, (-.2, 0, 1.5)), (T(9290), (.40, -2.6, 1.80), 18)]); a = A.AETHER(c, (.46, -2.92, 0), 96, visor="cyan"); a.look(-20, (-.1, 0, 1.6), 10); a.look(T(9296), (-.45, -2.7, 1.66), 26); a.key(T(9340), dict(hro=(8, 4, 13)), 26)
    lamp(c, "two", (-.9, -.6, 2.5), (0, -2.9, 1.6), 30, (1., .88, .70), .5); cam = cam_move([(1, (.42, .55, 1.58), (0, -2.9, 1.52)), (F, (.10, .15, 1.60), (0, -2.9, 1.56))], 50); dof(cam, (-.05, -2.8, 1.6), 2.8); return end(lab, "day")

# ------------------------------------------------------------------ the numbers, the order, the run
@shot("s45a", 0, 90)
def s45a(c, F, T):
    lab = L.Lab(c, "sealed"); lab.shut(); m = L.DESK_MARK; v = VA.vance(c, m, 100, [(1, "still")], face=[(1, None), (T(10617), {"fear": .8}, 18)], look=[(1, (-3.70, -6.95, 1.22)), (T(10640), (-3.85, -6.85, 1.12), 12)]); e = V(v.eye_at(8))
    import vance_polish as VP; VP.polish(v); lab.lights["fill"].data.energy *= .45; lab.lights["front"].data.energy *= .40
    lamp(c, "scr", (-3.80, -6.90, 1.16), tuple(e), 11., (.62, .84, 1.), .45); lamp(c, "back", (-2.2, -8.8, 2.3), tuple(e), 14, (1., .66, .36), .3); lamp(c, "soft", (-2.6, -5.6, 1.9), tuple(e), 1.2, (1., .84, .66), .8); cam = cam_move([(1, tuple(e + V((.36, 1.55, -.08))), tuple(e + V((.10, 0, -.06)))), (F, tuple(e + V((.22, 1.22, -.05))), tuple(e + V((.07, 0, -.04))))], 70); dof(cam, tuple(e), 2.8); return end(lab, "sealed")
@shot("s45b", 90, 47)
def s45b(c, F, T):
    lab = L.Lab(c, "sealed"); lab.shut(); lab.cover(-60, 0, 5); lab.sign(T(10668), T(10704)); v = VA.vance(c, L.DESK_MARK, 100, [(1, "sign")]); P = V(L.PAPER)
    # the pen lies between thumb and index finger and leans over the web of the hand; TIP and AX are in the hand's own axes (fingers, thumb side, palm)
    N = V((-.25, .35, -.9)).normalized(); D = V((-.50, .72, -.42)); D = (D - N * D.dot(N)).normalized(); X = D.cross(N); TIP, AX = (.1172, .0393, .0914), (-.464, .151, -.873); k = v.spec["k"]
    at = lambda q, up: tuple(V(q) + V((0, 0, up)) - (D * (TIP[0] - .060) + X * TIP[1] + N * (TIP[2] - .0205)) * k)
    v.hand(-20, "R", at(lab.sign_point(0), .006), tuple(N), tuple(D), "pen", 2)      # the pen waits over the line from the first frame
    for i in range(0, 19): f = T(10668) + 2 * i; v.hand(f - 2, "R", at(lab.sign_point(i / 18), .0008), tuple(N), tuple(D), "pen", 2)
    S_, n = [(0, .0004), (.012, .0030), (.016, .0042), (.060, .0046), (.138, .0044), (.142, .0020)], 20; me = bpy.data.meshes.new("pen"); me.from_pydata([(r * math.cos(a * math.tau / n), r * math.sin(a * math.tau / n), z) for z, r in S_ for a in range(n)], [], [(m * n + a, m * n + (a + 1) % n, (m + 1) * n + (a + 1) % n, (m + 1) * n + a) for m in range(len(S_) - 1) for a in range(n)] + [tuple(range(n))[::-1], tuple(range((len(S_) - 1) * n, len(S_) * n))]); me.shade_smooth()
    m = bpy.data.materials.new("pen"); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.02, .02, .021, 1); b.inputs["Roughness"].default_value = .32; me.materials.append(m); o = bpy.data.objects.new("pen", me); c.objects.link(o); o.rotation_mode = "QUATERNION"; prev = None
    for f in range(1, F + 1):
        v._fig(f); w, d, u = (np.array(x, float) for x in v.fr["hand"]["R"]); d /= np.linalg.norm(d); u = u - d * (u @ d); u /= np.linalg.norm(u); s = np.cross(d, u); a = w + d * TIP[0] + s * TIP[1] + u * TIP[2]; e = a + (d * AX[0] + s * AX[1] + u * AX[2]) * .1; a, e = V(v._world(a, f)), V(v._world(e, f)); q = (e - a).to_track_quat("Z", "Y"); q.make_compatible(prev) if prev else None; prev = q
        o.location, o.rotation_quaternion = a, q; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
    ev("s45", 10668, "pen starts to write"); ev("s45", 10704, "pen stops"); lamp(c, "paper", (-3.7, -6.5, 1.7), tuple(P), 7, (1., .84, .60), .2); cam = cam_move([(1, (-3.53, -7.53, 1.17), tuple(P + V((.02, -.085, .01)))), (F, (-3.50, -7.43, 1.12), tuple(P + V((.03, -.090, .01))))], 48); dof(cam, tuple(P), 5.); return end(lab, "sealed")
@shot("s45c", 137, 63)
def s45c(c, F, T):                                # towards the lens; the lamps die behind him
    lab = L.Lab(c, "sealed", corridor=True); y0 = -16.2; v = VA.vance(c, (0, y0, 0), 90, [(1, "run")], move=[(1, 0, y0, 0, 90), (F + 1, 0, y0 + 3.1 * F / 30, 0, 90)]); lab.corridor_out(6, 9); [ev("s45", 10714 + 6 + 9 * i, "corridor lamp %d goes out" % (i + 1)) for i in range(6)]; [ev("s45", 10714 + 5 + 11 * i, "running step") for i in range(6)]
    k = lamp(c, "runkey", (.7, y0 + 2.6, 2.3), (0, y0, 1.4), 60, (1., .80, .56), .4); r = lamp(c, "runrim", (-.8, y0 - 2., 2.5), (0, y0, 1.4), 70, (.80, .94, 1.), .4)
    for o in (k, r):
        y = o.location.y
        for f, d in ((1, 0), (F + 1, 3.1 * F / 30)): o.location.y = y + d; o.keyframe_insert("location", frame=f)
        linear(o)
    cam_move([(1, (.55, y0 + 3.9, 1.22), (0, y0 + .2, 1.46)), (F, (.30, y0 + 3.1 * F / 30 + 3.0, 1.30), (0, y0 + 3.1 * F / 30 + .2, 1.55))], 46); return end(lab, "sealed")

@shot("s46a", 0, 84)
def s46a(c, F, T):
    lab, v, a = hook_a(c, F, T, T(10812), "red", "s46", 150, (18, 32), 10855); return end(lab, "alarm")
@shot("s46b", 84, 78)
def s46b(c, F, T):                                # inside: his shoulder, his breath on the glass, AETHER beyond it
    lab, v, a = trapped(c, None, [(1, "plead")], visor="red", state="sealed", mark=(.72, -3.05, 0)); lab.breath(8, (.33, 1.47), .22, 100, .7); lab.breath(T(10890), (.35, 1.44), .19, 60, .6); a.ob.location  # its place is outside the glass
    lamp(c, "ae", (-.4, -4.4, 2.6), (.72, -3.0, 1.8), 16, (1., .74, .46), .3); a.look(-20, (-.05, -1.7, 1.6), 10); cam = cam_move([(1, (-.72, -.66, 1.72), (.60, -2.6, 1.62)), (F, (-.62, -.82, 1.72), (.60, -2.6, 1.65))], 38); dof(cam, (.72, -3.0, 1.8), 4.); return end(lab, "sealed")
@shot("s47", 0, 96)
def s47(c, F, T):                                 # his line; beside him, as large as his own, its face stands in the glass, the slit at the height of his eyes
    lab = L.Lab(c, "sealed"); lab.shut(); v = VA.vance(c, L.VANCE_MARK, 270, [(1, "low_palm")], glass=GLASS, talk=[(T(10945), T(10999))], face=[(1, {"fear": .9})]); import vance_polish as VP; VP.polish(v, .80); e = V(v.eye_at(10)); lab.breath(T(10950), (e.x + .02, e.z - .14), .16, 70, .5)
    m = fx.kit._start("aether_mirror"); m, n = m; m.surface_render_method = "BLENDED"; im = n("ShaderNodeTexImage"); im.image = bpy.data.images.load(PLATE.format("aether2"), check_existing=True); n("ShaderNodeOutputMaterial", Surface=n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent").outputs[0], i1=n("ShaderNodeEmission", Color=im.outputs[0], Strength=.38).outputs[0]).outputs[0])
    q = kit.Mesh(); q.face([(-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5)], 0, [(0, 0), (1, 0), (1, 1), (0, 1)]); o = q.obj("aether_mirror", [m], c); o.visible_shadow = False; o.scale = (.84, 1, .84)
    for f, x in ((1, .345), (F, .315)): o.location = (e.x + x, L.GLASS_OUT - .004, e.z - .165); o.keyframe_insert("location", frame=f)
    linear(o); cam = cam_move([(1, tuple(e + V((.31, -1.96, .02))), tuple(e + V((.13, 0, -.07)))), (F, tuple(e + V((.16, -1.68, .02))), tuple(e + V((.12, 0, -.06))))], 58); dof(cam, tuple(e), 7.); return end(lab, "sealed")
@shot("s49", 0, 116)
def s49(c, F, T):
    """Takes over from s48 (shots_aether.py): palm on palm, its right hand already on the way. Seen from outside, front left: the man, the machine, the arm that goes to CANCEL. Then dark and silence."""
    p = T(11201); lab, v, a = trapped(c, None, [(1, "palm_on_glass"), (p + 9, "sink", 50)], visor="red", man=L.VANCE_MARK, mark=(.08, -2.56, 0), turn=90, look=[(1, (.03, -2.5, 1.85)), (12, KEY, 16)], face=[(1, {"fear": .9}), (13, "shout", 10), (p + 4, {"fear": .75}, 12)]); lab.panel(1, "alert", 0); K = V(KEY)
    pose_ = v.pose; v.pose = lambda f: (lambda P: (P.update(fgL=VA.ss((f - p - 9) / 50)), P)[1])(pose_(f))      # his left fist goes to the glass over the whole blend, not in one frame
    q = V(v.palm_at("R", 1)); a.looks.clear(); a.look(-30, tuple(v.eye_at(1)), 1); a.look(6, KEY, 22); a.look(p + 30, (.0, -1.9, 1.5), 34); a.visor(-40, "red", 1, 2.2); a.glow = 2.
    a.hand(-30, "L", (float(q.x), L.GLASS_OUT - .0005, float(q.z)), (0, 1, 0), "spread", 1, (0, 0, 1)); a.hand(-30, "R", (.68, -2.27, 1.23), (0, 0, -1), "press", 1); a._move(3, p - 6, np.array((.38, -2.64, 0.)), 90, 90, .26); a.hand(11, "L", None, ease=26)
    a.hand(3, "R", tuple(K + V((-.05, -.10, .03))), (0, 1, 0), "press", p - 16, (.9, 0, .45)); a.hand(p - 12, "R", tuple(K + V((0, -.002, 0))), (0, 1, 0), "press", 12, (.9, 0, .45)); a.hand(p + 10, "R", tuple(K + V((.04, -.17, -.20))), (0, 1, 0), "press", 24, (.9, 0, .45))
    lab.alarm(1, p + 1, 66, 150); lab.press(p, 9); lab.panel(p + 2, "cancelled", 3); lab.state(p + 1, "sealed", 14); lab.state(p + 24, "dark", 40); lamp(c, "keep", (.55, -3.4, 1.8), KEY, 2.6, (1., .66, .34), .2)
    cam = cam_move([(1, (-1.18, -5.25, 1.80), (.50, -2.10, 1.50)), (F, (-1.02, -4.85, 1.76), (.52, -2.10, 1.45))], 45); dof(cam, (.3, -2.1, 1.4), 5.); ev("s49", 11201, "CANCEL is pressed (quiet click), alarm stops, silence"); ev("s49", 11218, "palm slides"); return end(lab, "sealed")

# ------------------------------------------------------------------ the same scene once more, cyan
@shot("s54a", 0, 128)
def s54a(c, F, T):
    lab, v, a = hook_a(c, F, T, T(12496), "cyan", "s54", 150, slide=12567); return end(lab, "alarm")
@shot("s54b", 128, 68)
def s54b(c, F, T):                                # the same red button, the chamber behind it out of focus
    lab, v, a = trapped(c, None, [(1, VA.pounding("pound_b", [16, 38, 60]))], visor="cyan"); [ev("s54", q - T(0), "fist hit, far away") for q in (16, 38, 60)]; lab.alarm(1, F, 70, 90, 520); lab.pulse(1.3, 50); lab.cover(-60, 105, 5); B = V(L.BUTTON); lamp(c, "desk", (-3.5, -6.6, 1.6), tuple(B), 7, (1., .82, .58), .2)
    cam = cam_move([(1, (-3.42, -7.92, 1.16), tuple(B + V((.10, .30, .055)))), (F, (-3.26, -7.74, 1.13), tuple(B + V((.10, .30, .050))))], 42); dof(cam, tuple(B), 2.8); return end(lab, "alarm")
@shot("s55", 0, 116)
def s55(c, F, T):                                 # it turns to the panel; the hand stops in the air above CANCEL
    lab, v, a = hook_b(c, F, "cyan", 0); lab.alarm(1, F, 66, 285); a.glow = 5.; K = V(KEY); a.look(T(12664), KEY, 26); a.hand(T(12668), "L", tuple(K + V((.02, -.115, .02))), (0, 1, 0), "press", 34); a.look(T(12716), FACE, 26); ev("s55", 12702, "hand stops above CANCEL (no touch)")
    cam = cam_move([(1, *CB0), (F, *CB1)], 32); dof(cam, (.4, -2.0, 1.5), 4.5); return end(lab, "alarm")
@shot("s57a", 0, 56)
def s57a(c, F, T):                                # the call goes through; bolts back
    lab = L.Lab(c, "alarm"); lab.shut(); lab.alarm(1, T(12944), 66, 20); lab.panel(1, "alert", 0); lab.panel(T(12945), "sent", 6); lab.release(T(12957)); lab.state(T(12945), "morning", 40); ev("s57", 12945, "the call goes through, alarm stops"); ev("s57", 12957, "bolts slide back"); ev("s57", 12975, "door starts to slide")
    lamp(c, "mk", (.2, -3.4, 2.0), (.9, -2.1, 1.3), 6, (1., .88, .70), .3); cam = cam_move([(1, (.10, -3.55, 1.42), (.92, -2.1, 1.26)), (F, (.22, -3.35, 1.40), (.88, -2.1, 1.28))], 48); dof(cam, KEY, 4.); return end(lab, "morning")
@shot("s57b", 56, 50)
def s57b(c, F, T):                                # he steps out, past the machine
    lab = L.Lab(c, "morning"); lab.shut(); lab.release(T(12957)); lab.panel(1, "sent", 0); a = A.AETHER(c, (1.45, -3.25, 0), 150, visor="cyan"); v = VA.vance(c, (0, -1.35, 0), 270, [(1, "step_out")], move=[(1, 0, -1.55, 0, 270), (F + 1, 0, -1.55 - .75 * F / 30, 0, 270)], face=[(1, "relief")]); a.look(-10, (0, -2.4, 1.6), 5); a.key(6, "open_hand", 30); ev("s57", 12998, "first step out of the chamber"); ev("s57", 13017, "door is open")
    lamp(c, "sun", (-1.6, -5.2, 2.8), (0, -2, 1.3), 44, (1., .86, .62), .6); cam = cam_move([(1, (-.95, -6.4, 1.42), (.42, -2.2, 1.38)), (F, (-.78, -6.05, 1.44), (.38, -2.4, 1.38))], 40); dof(cam, (0, -2.2, 1.5), 3.5); return end(lab, "morning")
@shot("s57c", 106, 37)
def s57c(c, F, T):                                # his hand rests on the red button; it lets him
    lab = L.Lab(c, "morning"); lab.cover(-60, 105, 5); lab.pulse(1., 80); B = V(L.BUTTON); v = VA.vance(c, LEAN, 88, [(1, "sign")], face=[(1, "relief")]); v.hand(-20, "R", tuple(B + V((.045, -.085, .13))), (0, 0, -1), (-.25, .95, 0), "flat", 4); v.hand(1, "R", tuple(B + V((.008, -.012, .021))), (0, 0, -1), (-.25, .95, 0), "flat", 22); ev("s57", 13050, "hand rests on the button (soft touch)")
    a = A.AETHER(c, (-2.55, -5.75, 0), 262, visor="cyan"); a.look(-10, tuple(B), 5); lamp(c, "desk", (-3.8, -6.5, 1.9), tuple(B), 9, (1., .86, .62), .3); cam = cam_move([(1, (-1.45, -8.45, 1.50), tuple(B + V((.04, .30, .30)))), (F, (-1.55, -8.32, 1.47), tuple(B + V((.04, .30, .30))))], 31); dof(cam, tuple(B), 3.2); return end(lab, "morning")
@shot("s58", 0, 196)
def s58(c, F, T):                                 # from high above: a small man, a tall machine, the red button between them; daylight grows
    lab = L.Lab(c, "day"); lab.state(10, "morning", F - 20); lab.cover(-60, 105, 5); lab.pulse(1.8, 80); B = V(L.BUTTON); v = VA.vance(c, LEAN, 88, [(1, "sign")], look=[(1, None), (T(13150), (-2.6, -6.0, 1.9), 40)], face=[(1, "relief")]); v.hand(-20, "R", tuple(B + V((-.060, -.055, -.008))), (0, 0, -1), (-.25, .95, 0), "flat", 4)
    a = A.AETHER(c, (-2.62, -5.85, 0), 262, visor="cyan"); a.look(-10, tuple(B), 5); a.look(T(13170), (-3.2, -7.6, 1.65), 40); lamp(c, "pool", (-2.0, -7.6, 4.2), tuple(B), 90, (1., .84, .60), .6); k = kit.Mesh(); k.lathe([(1.95, .02), (.95, 6.)], 64, origin=(-2.75, -6.75, 0)); o = k.obj("shaft_desk", [lab.M.shaft()], c, 180); o.visible_shadow = False
    g = lamp(c, "sun", (-2.75, -6.75, 5.9), (-2.75, -6.75, 0), 30, (1., .88, .66), .5); [setattr(g.data, "energy", q) or g.data.keyframe_insert("energy", frame=f) for f, q in ((1, 20), (F, 480))]
    cam_move([(1, (-.45, -9.00, 3.45), (-2.72, -6.80, 1.22)), (F, (.55, -10.3, 5.50), (-2.50, -6.70, .85))], 36); return end(lab, "morning")


def man_plate():
    """The man alone as the machine sees him: chest up, one palm raised, on black. s02b uses the wider picture of portrait_plate()."""
    kit.reset(); c = kit.collection("p"); w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    VA.vance(c, MAN, 270, acts=[(1, "portrait")], glass=GLASS, look=[(1, (.35, -3.6, 1.62))]); lamp(c, "k", (-.7, -3.5, 2.2), (.40, -1.7, 1.45), 26, (1., .86, .68), .5); lamp(c, "f", (1.5, -3.3, 1.7), (.40, -1.7, 1.4), 9, (1., .80, .62), .6)
    bpy.context.scene.frame_set(20); kit.camera((.265, -4.1, 1.52), (.265, -1.7, 1.475), 172); kit.render("../blender/lab_tex/plate_man", 768, 768, 16, .3)
def plates():
    """Two square pictures for the reflections: the room with the man as AETHER sees it; AETHER's face as he sees it, on black."""
    def setup():
        kit.reset(); c = kit.collection("p"); w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1); return c
    kit.reset(); c = kit.collection("p"); lab, v, a = trapped(c, None, [(1, "plead")]); a.ob.hide_render = True; lab.alarm(1, 90, 66, 0); lamp(c, "face", (.75, -3.1, 2.1), (.42, -1.9, 1.35), 10, (1., .86, .66), .3)
    e = V((1.24, -2.74, 1.84)); cam_move([(1, tuple(e), (.27, -1.95, 1.36)), (60, tuple(e), (.27, -1.95, 1.36))], 46); ex = end(lab, "alarm"); bpy.context.scene.frame_set(48); kit.render("../blender/lab_tex/plate_room", 768, 768, 16, ex + .5)
    man_plate()
    c = setup(); a = A.AETHER(c, (0, 0, 0), 270, visor="red"); a.look(-20, (.2, -2, 1.75), 5); bpy.context.scene.frame_set(20); e = V(a.eye_at(20)); lamp(c, "a", (-1.3, -1.6, 2.5), tuple(e), 13, (1., .80, .56), .3); kit.camera(tuple(e + V((-.25, -1.7, -.04))), tuple(e + V((0, 0, -.06))), 85); kit.render("../blender/lab_tex/plate_aether", 768, 768, 16, .4)
def events():
    """Builds every shot once without rendering and writes review/events_lab.json."""
    for k, s in SHOTS_().items(): kit.reset(); s["fn"](kit.collection("shot"), s["frames"]); print("EVENTS", k, len(EVENTS))
    write_events()
def write_events():
    E = sorted(EVENTS, key=lambda e: e["frame"]); shotlib.json.dump([dict(row=e["row"], event=e["event"], frame=e["frame"]) for e in E], open(os.path.join(kit.EP, "review", "events_lab.json"), "w", encoding="utf-8"), indent=1)
def SHOTS_(): return shotlib.SHOTS
def check():
    for r in ROWS:
        L_ = [(s["at"], s["frames"]) for s in shotlib.SHOTS.values() if s["row"] == r]
        if L_: assert L_[0][0] == 0 and all(a[0] + a[1] == b[0] for a, b in zip(L_, L_[1:])) and sum(L_[-1]) == ROWS[r]["frames"], (r, L_, ROWS[r]["frames"])
check()
if __name__ == "__main__":
    m = sys.argv[sys.argv.index("--") + 1:]
    if m[0] == "plates": plates()
    elif m[0] == "man": man_plate()
    elif m[0] == "events": events()
    elif m[0] == "stills":                         # several shots in one start: stills s01:1,60,135 s02a:... (640 wide drafts)
        for q in m[1:]:
            k, fs = q.split(":"); s = shotlib.SHOTS[k]; kit.reset(); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, s["frames"]; ex = s["fn"](kit.collection("shot"), s["frames"]); shotlib._eevee()
            for f in map(int, fs.split(",")): sc.frame_set(f); kit.render(f"shots/{k}_{f:04d}", 960, 540, 12, ex)
    elif m[0] == "times":                          # one 1080p frame each, 12 samples, second render of the shot (shaders are built by then)
        for q in m[1:]:
            k, f = q.split(":"); f = int(f); s = shotlib.SHOTS[k]; kit.reset(); sc = bpy.context.scene; ex = s["fn"](kit.collection("shot"), s["frames"]); shotlib._eevee(); sc.frame_set(f - 1); kit.render("keys/_warm", 1920, 1080, 12, ex)
            t = shotlib.time.time(); sc.frame_set(f); u = shotlib.time.time(); kit.render(f"shots/{k}_1080", 1920, 1080, 12, ex); print("RENDER TIME", k, "pose %.1f render %.1f" % (u - t, shotlib.time.time() - u), flush=True)
    elif m[0] == "lows":                           # 480x270 previews, every 2nd frame, many shots in one start; shots whose mp4 exists are skipped
        for k in (m[1:] or list(shotlib.SHOTS)):
            if os.path.exists(os.path.join(kit.EP, "out", "low", k + ".mp4")): continue
            sys.argv = [sys.argv[0], "--", "low", k]; main(); print("RENDER low done", k, flush=True)
    elif m[0] == "shimmer":                        # ten neighbouring 1080p frames of the wide day shot
        s = shotlib.SHOTS["s37a"]; kit.reset(); ex = s["fn"](kit.collection("shot"), 105); shotlib._eevee(); [(bpy.context.scene.frame_set(f), kit.render(f"keys/shim_{f}", 1920, 1080, 12, ex)) for f in range(40, 50)]
    else: main()
