"""Standalone test of the Ep03 x-ray hull beat (scripts/xray_shot.apply_xray) on the `sea` set.

  blender -b --python studio/scripts/xray_test.py -- --out <dir> [--frames 1,40,100] [--samples 12] [--save x.blend]

Frame 1 = the word "Vasa" (captions/voice.json), the beat runs Blender frames 1-106.
Prints the framing check (hull + callouts) and the render time per frame.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

SCRIPTS = Path(__file__).resolve().parent
STUDIO = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
from blender_utils import configure_eevee_vertical  # noqa: E402
from cinema_3d import check_objects_in_frame, ease_ricks_40  # noqa: E402
from xray_shot import SAFE_RIGHT, apply_xray, callout_check_objects, word_frames_from_voice  # noqa: E402

EP = STUDIO / "episodes" / "ep03-vasa"
SHIP_AT = Vector((0.0, 4.0, 0.0))
F0, F1 = 1, 106
# slow push: dolly ~6% toward the ship plus a lens creep, eased on the Ricks curve
CAM_A, CAM_B = Vector((-1.6, -8.6, 3.4)), Vector((-1.45, -8.0, 3.25))
AIM_A, AIM_B = Vector((0.2, 4.0, -0.85)), Vector((0.2, 4.0, -0.85))
LENS_A, LENS_B = 28.0, 29.0


def append_objects(path: Path, col) -> list:
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = list(src.objects)
    out = []
    for o in dst.objects:
        if o is not None:
            col.objects.link(o)
            out.append(o)
    return out


def look_at(obj, target: Vector) -> None:
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", default="1,40,100")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--save")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_eevee_vertical(scene, fps=30, samples=args.samples)
    scene.eevee.use_raytracing = False
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.022, 0.03, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
    scene.world = world
    scene.frame_start, scene.frame_end = F0, F1

    set_col = bpy.data.collections.new("SET_sea")
    scene.collection.children.link(set_col)
    append_objects(STUDIO / "sets" / "sea.blend", set_col)
    prop_col = bpy.data.collections.new("PROP_vasa@sea")
    scene.collection.children.link(prop_col)
    root = bpy.data.objects.new("PROPROOT_vasa@sea", None)
    prop_col.objects.link(root)
    root.location = SHIP_AT
    ship = []
    for o in append_objects(STUDIO / "props" / "vasa.blend", prop_col):
        if "__xray_" in o.name:
            if o.parent is None:
                o.parent = root
            ship.append(o)
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    print(f"XRAY_TEST ship objects: {len(ship)}")

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.clip_end = 300
    for f in range(F0, F1 + 1):
        t = ease_ricks_40((f - F0) / (F1 - F0))
        cam.location = CAM_A.lerp(CAM_B, t)
        look_at(cam, AIM_A.lerp(AIM_B, t))
        cam_data.lens = LENS_A + (LENS_B - LENS_A) * t
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam_data.keyframe_insert("lens", frame=f)

    words = json.loads((EP / "captions" / "voice.json").read_text(encoding="utf-8"))["words"]
    vasa0 = next(w["start_frame"] for w in words if w["word"].lower().startswith("vasa"))
    wf = word_frames_from_voice(words, F0, F1, offset=F0 - vasa0)
    print("XRAY_TEST word frames:", {k: v for k, v in wf.items() if not k.endswith("_end") or k == "cannons_end"})
    created = apply_xray(scene, "vasa__xray", F0, F1, wf, root=root)

    hull = [o for o in ship if o.name.split(".")[0] in ("vasa__xray_hull", "vasa__xray_bow", "vasa__xray_hull_lower",
                                                        "vasa__xray_sterncastle", "vasa__xray_transom")]
    cards = callout_check_objects(created)
    bad = 0
    for f in (F0, 40, 60, 100, F1):
        scene.frame_set(f)
        h = check_objects_in_frame(scene, cam, hull, margin_x=0.0, margin_y_bottom=0.0, margin_y_top=1.0)
        c = check_objects_in_frame(scene, cam, cards, margin_x=0.074, margin_y_bottom=0.354, margin_y_top=0.885)
        c = [i for i in c] + [(o.name, "x>", SAFE_RIGHT) for o in cards if not o.hide_render and _max_x(scene, cam, o) > SAFE_RIGHT]
        bad += len(h) + len(c)
        print(f"XRAY_TEST frame {f}: hull issues {h or 'none'}; callout issues {c or 'none'}")
    print(f"XRAY_TEST framing {'OK' if not bad else 'ISSUES'}")
    if args.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.save).resolve()))

    for f in [int(x) for x in args.frames.split(",") if x]:
        scene.frame_set(f)
        scene.render.filepath = str(out / f"xray_{f:04d}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"XRAY_TEST render frame {f}: {time.time() - t:.1f} s")


def _max_x(scene, cam, o) -> float:
    from bpy_extras.object_utils import world_to_camera_view
    return max(world_to_camera_view(scene, cam, o.matrix_world @ Vector(c)).x for c in o.bound_box)


if __name__ == "__main__":
    main()
