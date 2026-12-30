"""Pictures for the thumbnails (no part of the film): blender -b -P blender/thumbs.py -- low|full [cancel face glass]  -> review/thumb_<name>.png"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shotlib import *
import shotlib, shots_lab as SL, build_lab as L, build_vance as VA, build_aether as A
V_ = V
def cam_to(p, t, lens, sx=0., sy=0., focus=None, stop=5.6):
    cam = bpy.context.scene.camera
    if cam is None: cam = kit.camera(p, t, lens)
    cam.animation_data_clear(); cam.data.animation_data_clear(); cam.rotation_mode = "QUATERNION"; cam.location = p; cam.rotation_quaternion = (V(t) - V(p)).to_track_quat("-Z", "Y"); cam.data.lens = lens; cam.data.shift_x, cam.data.shift_y = sx, sy; SL.dof(cam, focus or t, stop)
def cancel(c):                      # he shouts behind the glass; a porcelain finger lies on CANCEL
    lab = L.Lab(c, "alarm"); lab.shut(); K = V(L.PANEL); man = (.46, -1.45, 0)
    VA.vance(c, man, 270, acts=[(1, "shout")], glass=SL.GLASS, look=[(1, (.95, -2.9, 1.42))]); lab.alarm(1, 40, 66, 20); lab.panel(1, "alert", 0)
    A.hand_only(c, "R", tuple(K + V((.030, -.002, -.018))), (0, 1, 0), (-.62, .20, .62), "press", 24)
    SL.lamp(c, "face", (.15, -3.1, 2.0), (.46, -1.9, 1.5), 16, (1., .88, .72), .4); SL.lamp(c, "red", (1.3, -1.2, 2.2), (.5, -1.6, 1.5), 30, (1., .10, .05), .4); SL.lamp(c, "mk", (.70, -2.9, 1.8), tuple(K), 5, (1., .88, .68), .2)
    cam_to((1.13, -3.20, 1.36), (.83, -2.05, 1.385), 37, focus=(.8, -2.08, 1.4), stop=16); return "alarm", lab
def face(c):                        # the man, as small as a toy, in the empty face
    e = shotlib.SHOTS["s02b"]["fn"](c, 112); bpy.context.scene.frame_set(60); cam = bpy.context.scene.camera; m = cam.matrix_world.copy(); d = (m.to_quaternion() @ V((0, 0, -1)))
    cam.animation_data_clear(); cam.data.animation_data_clear(); cam.location = m.translation - d * .05; cam.data.lens = 74; cam.data.shift_x = -.19; cam.data.shift_y = -.03
    for m_ in bpy.data.materials:
        if m_.name.startswith('aether_portrait'):
            for q in m_.node_tree.nodes:
                if q.type == 'EMISSION' and q.inputs['Strength'].is_linked: q.inputs['Strength'].links[0].from_node.inputs[1].default_value = 2.1
    SL.lamp(c, "redrim", tuple(m.translation + V((.55, 1.0, .25))), tuple(m.translation + d * .85), 3.2, (1., .10, .05), .3); return e
def glass(c):                       # his face and hand on the glass, the machine's face beside it
    e = shotlib.SHOTS["s47"]["fn"](c, 96); bpy.context.scene.frame_set(70); cam = bpy.context.scene.camera; m = cam.matrix_world.copy()
    cam.animation_data_clear(); cam.data.animation_data_clear(); cam.location = m.translation; cam.data.lens = 54; cam.data.shift_x = .06
    SL.lamp(c, "face", tuple(m.translation + V((-.7, .2, .5))), tuple(m.translation + V((-.2, 1.7, 0))), 14, (1., .90, .78), .4); SL.lamp(c, "red", (.9, -1.0, 2.2), (.0, -1.5, 1.5), 26, (1., .10, .05), .4); return e
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; w, h, s = (960, 540, 16) if a[0] == "low" else (1920, 1080, 48)
    for n in a[1:] or ("cancel", "face", "glass"):
        kit.reset(); c = kit.collection("shot"); r = globals()[n](c); f = 60 if n == "face" else 70 if n == "glass" else 20
        ex = SL.end(r[1], r[0]) if isinstance(r, tuple) else r
        bpy.context.scene.frame_set(f); shotlib._eevee(); kit.render(f"thumb_{n}" + ("_low" if a[0] == "low" else ""), w, h, s, ex + (.35 if n != "face" else .3))
