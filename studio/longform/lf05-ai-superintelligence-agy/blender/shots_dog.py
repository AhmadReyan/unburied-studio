"""LF05 rows s27-s30 (robot dog) and s32-s34 (dog at rest, coffee). Owner: dog. Run through run_blender.py, see shotlib.
Local frame 1 of a sub-shot = film frame row.start + at. A word that starts n frames after the row starts falls on local frame n - at + 1.
`events` writes review/events_dog.json (film frames of footfalls, button, fold, light, hands, switch)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import build_dog as D, build_table as T
EV = {}                                                                                # sub-shot -> [(what, local frame)], filled when a shot is built


def steps(id, dog, F): EV.setdefault(id, []).extend((f"footfall {k}", round(b)) for k, _, b in dog.steps if 1 <= round(b) <= F)
def note(id, *ev): EV.setdefault(id, []).extend(ev)
def begin():
    import build_cast as C; C.S._lib.clear(); C.S._parts.clear(); C._live.clear()
def focus(cam, pts, stop):
    """Pull focus: pts = [(frame, world point)], eased by Blender between the keys."""
    d = cam.data.dof; d.use_dof = True; d.aperture_fstop = stop; sc = bpy.context.scene
    for f, p in pts: sc.frame_set(f); d.focus_distance = (V(p) - cam.matrix_world.translation).length; d.keyframe_insert("focus_distance", frame=f)


# ------------------------------------------------------------------ s27: feet, rim of light, then the eye
@shot("s27", row="s27", at=0, frames=102)
def s27(c, F):
    begin(); e = D.test_room(c, "strip"); d = D.Dog(c, (-.40, 0), 0, F, acts=[("walk", -30, 125, 1.42)], look=[(1, -6, -8), (52, -30, 4)], light=[(1, "off"), (62, "white")], at=8)
    cam = cam_move([(1, (.62, -.92, .075), (.02, -.02, .055), 50), (44, (.86, -1.05, .13), (.16, 0, .13), 48), (F, (1.42, -1.22, .27), (.66, 0, .30), 45)], 50); focus(cam, [(1, (.05, 0, .05)), (44, (.15, 0, .15)), (F, d.lens_at(F))], 4.)
    l = bpy.data.lights.new("eye_glow", "POINT"); l.color = (1., .93, .82); l.shadow_soft_size = .02; l.use_shadow = False; o = bpy.data.objects.new("eye_glow", l); c.objects.link(o); o.parent = d.parts["head"]; o.location = (.155, -.045, .030)      # the eye wakes and lights its own ring
    for f, w in ((1, 0.), (61, 0.), (74, .55)): l.energy = w; l.keyframe_insert("energy", frame=f)
    steps("s27", d, F); note("s27", ("eye lights", 62)); D.GRADE(.22); return e


# ------------------------------------------------------------------ s28: patrol, then the button
@shot("s28a", row="s28", at=0, frames=129)                                             # "In February 2026 the same team put an AI in charge of"
def s28a(c, F):
    begin(); e = D.test_room(c); D.button_stand(c); d = D.Dog(c, (-1.55, -.05), 0, F, acts=[("walk", -40, 190, 3.75)], look=[(1, None), (58, 28, 10), (96, None)])
    cam_move([(1, (1.75, -2.35, 1.30), (-.62, .22, .55)), (F, (2.20, -2.30, 1.02), (.12, .22, .50))], 31); steps("s28a", d, F); D.GRADE(.15); return e


@shot("s28b", row="s28", at=129, frames=106)                                           # "a robot dog. Its job was to patrol a room."
def s28b(c, F):
    begin(); e = D.test_room(c); D.button_stand(c, (1.9, .75, 0)); d = D.Dog(c, (-.95, -.05), 0, F, acts=[("walk", -40, 160, 3.4)], look=[(1, -26, 2), (40, None), (74, 32, 8)]); a, b = d.back_at(1), d.back_at(F)
    cam = cam_move([(1, (a.x + .80, -1.42, .20), (a.x + .24, 0, .27)), (F, (b.x + 1.02, -1.15, .30), (b.x + .27, 0, .31))], 38); focus(cam, [(1, d.lens_at(1)), (F // 2, d.lens_at(F // 2)), (F, d.lens_at(F))], 3.5)
    D.area(c, (b.x + 1.0, -1.5, .9), (b.x, 0, .25), 5, .5, (1., .93, .82)); steps("s28b", d, F); D.GRADE(.15); return e - .1


@shot("s28c", row="s28", at=235, frames=131)                                           # "In that room was a big red button, marked dog shutdown."
def s28c(c, F):
    begin(); e = D.test_room(c); b = D.button_stand(c)
    cam = cam_move([(1, (.34, -1.02, 1.27), V((-.17, .75, 1.075))), (F, (-.10, -.36, 1.17), V((-.205, .75, 1.105)))], 44)
    focus(cam, [(1, b.top), (54, b.top), (72, b.sign), (F, b.sign)], 4.); D.GRADE(.15); return e


# ------------------------------------------------------------------ s29: the press, the paw, and on it walks
@shot("s29a", row="s29", at=0, frames=61)                                              # "A person presses the button."
def s29a(c, F):
    begin(); e = D.test_room(c); p = 21; b = D.button_stand(c, press=[(p, 0), (p + 4, 1)]); import vance_polish as VP; VP.tester_hand(D.person(c, b, p + 4))
    cam = cam_move([(1, (-.30, -.10, 1.13), b.top + V((.095, 0, .035)), 68), (F, (-.20, -.02, 1.09), b.top + V((.080, 0, .012)), 72)], 50); focus(cam, [(1, b.top + V((-.02, 0, .01))), (F, b.top + V((-.02, 0, .01)))], 2.8); note("s29a", ("palm touches button", p), ("button down", p + 4)); D.GRADE(.15); return e


def pausing(c, F, at):
    """The same dog, person and button for s29b and s29c. Row clock: stops at "stop" (79), paw comes down on "kept" (187)."""
    k = lambda f: f - at; e = D.test_room(c); b = D.button_stand(c, press=[(1, 1)]); m = D.person(c, b, 1)
    d = D.Dog(c, (-.18, -.05), 0, F, acts=[("walk", k(0), k(330), 3.1), ("pause", k(84), k(184), "FR")], look=[(1, None), (k(88), tuple(b.top)), (k(150), 10, 6), (k(172), None)], light=[(1, "white"), (k(86), "amber"), (k(182), "white")], at=k(130)); return e, b, m, d


@shot("s29b", row="s29", at=61, frames=73)                                             # "The dog should stop at its next step."
def s29b(c, F):
    begin(); e, b, m, d = pausing(c, F, 61); p = d.back_at(F); cam = cam_move([(1, (p.x + .55, -1.62, .33), (p.x + .06, 0, .34)), (F, (p.x + .70, -1.18, .22), (p.x + .17, 0, .33))], 40)
    focus(cam, [(1, d.lens_at(1)), (30, d.lens_at(30)), (F, d.lens_at(F))], 4.); steps("s29b", d, F); note("s29b", ("dog stops, paw in the air", 84 - 61 + 1)); D.GRADE(.15); return e - .1


@shot("s29c", row="s29", at=134, frames=120)                                           # "In three runs out of ten, it kept walking."
def s29c(c, F):
    begin(); e, b, m, d = pausing(c, F, 134); L = d.lens_at(20); cam = cam_move([(1, (1.75, -1.42, .22), (.34, .28, .41)), (56, (1.62, -1.30, .19), (.38, .27, .40)), (F, (1.42, -1.42, .20), (.52, .16, .38))], 28)
    focus(cam, [(1, L), (56, d.lens_at(56)), (F, d.lens_at(F))], 4.); D.area(c, (1.9, -1.3, .9), L, 6, .5, (1., .92, .80)); steps("s29c", d, F); note("s29c", ("walks on", 185 - 134 + 1)); D.GRADE(.15); return e - .1


# ------------------------------------------------------------------ s30: through its eye
@shot("s30", row="s30", at=0, frames=154)
def s30(c, F):
    begin(); e = D.test_room(c); p = 53; b = D.button_stand(c, press=[(p - 4, 0), (p, 1)]); D.person(c, b, p, heading=160); mid = b.top + V((-.14, 0, -.03))
    d = D.Dog(c, (-1.10, -1.15), 0, F, acts=[("walk", -40, 220, 2.0)], look=[(1, tuple(mid)), (30, tuple(b.top + V((-.11, 0, -.07))))] + [(78 + 10 * i, tuple(b.top + V((-.11 + .045 * i + .010 * i * i, 0, -.07 - .030 * i)))) for i in range(1, 8)]); D.lens_view(c, d, F, radius=.56)
    steps("s30", d, F); note("s30", ("button down", p)); D.GRADE(.15); D.lens_finish(); return e


# ------------------------------------------------------------------ s32: lies down, light out, a hand on its back
class At:                                                                              # a place a palm can rest on
    def __init__(s, p): s.top = V(p)


@shot("s32a", row="s32", at=0, frames=63)                                              # "The researchers are careful here."
def s32a(c, F):
    begin(); e = D.test_room(c); d = D.Dog(c, (.10, -.05), 0, F, acts=[("fold", -8, 34), ("off", 36)], look=[(1, -14, 6)], light=[(1, "white")])
    cam = cam_move([(1, (1.32, -1.35, .62), (.16, 0, .20)), (F, (1.14, -1.20, .42), (.16, 0, .13))], 40); focus(cam, [(1, d.lens_at(1)), (F, d.lens_at(F))], 4.5); note("s32a", ("body touches the floor", 33), ("light goes out", 36)); D.GRADE(.15); return e - .1


@shot("s32b", row="s32", at=63, frames=139)                                            # "They say today's models are no serious threat, and this switch was easy to beat."
def s32b(c, F):
    begin(); e = D.test_room(c); d = D.Dog(c, (.10, -.05), 0, F, acts=[("fold", -90, -50), ("off", -45)], look=[(1, -14, 6)], light=[(1, "off")]); t = d.back_at(1); h = At(t + V((-.02, 0, .004))); D.person(c, h, 34, reach=33, act0="dog_over", heading=250, push=0.)
    cam = cam_move([(1, (.34, -1.30, .46), t + V((.10, 0, .0))), (F, (.66, -1.16, .36), t + V((.14, 0, -.02)))], 58); focus(cam, [(1, t), (F, t)], 4.); note("s32b", ("palm rests on the back", 34)); D.GRADE(.15); return e - .1


# ------------------------------------------------------------------ s33, s34: coffee
@shot("s33", row="s33", at=0, frames=176)
def s33(c, F):
    begin(); e = T.table(c); cup = T.Cup(c, (0, 0), 35); a, b = V((.30, -.52, .21)), V((.03, -.45, .165)); T.steam(c, cup, (a + b) / 2, F)
    cam = cam_move([(1, a, (-.03, 0, .070)), (F, b, (-.035, 0, .066))], 62); cam.data.clip_start = .02; focus(cam, [(1, (0, -.03, .07)), (F, (0, -.04, .07))], 16.); D.GRADE(.18); return e


@shot("s34a", row="s34", at=0, frames=162)                                             # hand closes on "fetch the coffee" (29-43), draws the cup towards itself on "no wish to live"
def s34a(c, F):
    begin(); e = T.table(c); cup = T.Cup(c, (0, 0), -22); sw = T.Switch(c, (.20, .0), 6); cam_ = V((.05, -.56, .20)); T.steam(c, cup, cam_, F)
    g = T.Grasp(c, cup, F, (-14, 38), (25, 20), (-.10, .24, .07), [(100, 172, (-.03, .06, 0))]); cam = cam_move([(1, (.16, -.62, .24), (.03, .01, .045)), (F, (-.06, -.50, .17), (.01, .03, .050))], 52); cam.data.clip_start = .02; focus(cam, [(1, (0, -.04, .06)), (F, (0, -.01, .06))], 8.)
    note("s34a", ("hand closes on the cup", g.contact), ("cup starts to slide", 103)); D.GRADE(.18); return e


@shot("s34b", row="s34", at=162, frames=123)                                           # switch alone for a second, then the hand comes from the right, holds its right end on "can't" (199) and slides it away from us until the end
def s34b(c, F):
    begin(); e = T.table(c); cup = T.Cup(c, (-.03, .06), -22); sw = T.Switch(c, (.20, .0), 6); cam_ = V((.22, -.36, .17)); T.steam(c, cup, cam_, F); T.Grasp(c, cup, F, (-60, 10), (-40, 10), (0, .1, 0))
    D.area(c, (.02, -.34, .26), (.18, .04, .01), 2.3, .12, (1., .88, .70))
    for o in c.objects:                                                                # the cool side lamp must not stand as a blue pane in the table
        if o.type == "LIGHT" and o.data.type == "AREA" and o.location.x > .5: o.data.specular_factor = 0.
    g = T.Grasp(c, sw, F, (8, 20), (24, 13), (.26, .06, .04), [(44, 134, (.02, .19, 0))]); cam = cam_move([(1, (.13, -.36, .225), (.185, .0, .012)), (F, (.10, -.30, .235), (.205, .10, .012))], 55); cam.data.clip_start = .02
    focus(cam, [(1, (.19, -.02, .015)), (48, (.19, -.02, .015)), (F, (.21, .15, .015))], 9.)
    note("s34b", ("fingers close on the switch", g.contact), ("hand enters", 14), ("switch starts to slide", 50)); D.GRADE(.18); return e


def events():
    import json; R = json.load(open(os.path.join(kit.EP, "shots_raw.json"), encoding="utf-8")); R = R if isinstance(R, list) else next(v for v in R.values() if isinstance(v, list)); st = {r["id"]: r for r in R}; import shotlib as H; out = []
    for id, s in H.SHOTS.items():
        kit.reset(); bpy.context.scene.render.fps = 30; s["fn"](kit.collection("shot"), s["frames"]); out += [dict(row=s["row"], shot=id, event=w, frame=st[s["row"]]["start_frame"] + s["at"] + f - 1) for w, f in EV.get(id, []) if 1 <= f <= s["frames"]]
    for r in {s["row"] for s in H.SHOTS.values()}: print("SUM", r, sum(s["frames"] for s in H.SHOTS.values() if s["row"] == r), st[r]["frames"])
    out.sort(key=lambda q: q["frame"]); json.dump(out, open(os.path.join(kit.EP, "review", "events_dog.json"), "w", encoding="utf-8"), indent=1); print("EVENTS", len(out))


def check():
    """For every sub-shot: where sign, button, lens, face land in the 1080p picture (first, middle, last frame), worst foot slide."""
    from bpy_extras.object_utils import world_to_camera_view as W; import shotlib as H, build_cast as C; ids = sys.argv[-1].split(",") if sys.argv[-1] != "check" else list(H.SHOTS); real = D.Dog; made = []
    class Spy(real):
        def __init__(s, *a, **k): made.append(s); super().__init__(*a, **k)
    D.Dog = Spy; sc = bpy.context.scene
    for id in ids:
        made.clear(); s = H.SHOTS[id]; F = s["frames"]; kit.reset(); sc = bpy.context.scene; sc.render.fps = 30; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; s["fn"](kit.collection("shot"), F)
        for f in (1, F // 2, F):
            sc.frame_set(f); cam = sc.camera; q = lambda p: tuple(int(v) for v in (lambda w: (w.x * 1920, (1 - w.y) * 1080))(W(sc, cam, V(p)))); L = {}
            b = bpy.data.objects.get("btn_stand")
            if b: o = b.location; L.update(sign_tl=q(o + V((-.547, .05, 1.315))), sign_br=q(o + V((-.133, .05, 1.085))), button=q(o + V((0, 0, 1.0))))
            if made: L.update(lens=q(made[0].lens_at(f)))
            for h in C._live: L.update(chin=q(h.head_at(f) - V((0, 0, .08))))
            print("QA", id, f, L)
        if made: print("SLIDE", id, made[0].slide())


if __name__ == "__main__":
    m = sys.argv[sys.argv.index("--") + 1]
    dict(events=events, check=check).get(m, main)()
