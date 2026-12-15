"""Hero "x-ray hull" beat for a prop variant whose shell uses cinema_3d.make_xray_shell_material (Ep03 Vasa).

    from xray_shot import apply_xray, word_frames_from_voice
    wf = word_frames_from_voice(words, f0, f1)               # Blender frames of the beat's words
    objs = apply_xray(scene, "vasa__xray", f0, f1, wf)

Everything is baked as keyframes (no frame handlers), so the saved .blend renders the same through render.py.

What it keys:
- every material on the prefix objects that has an `XRayMix` value node: 0 -> 1 over 18 frames from "vasa";
  back to 0 at end_frame + 1 so other shots that reuse the variant start solid
- the gun material's emission: brightens on "sixty-four" (glow peaks on "bronze")
- the sea: if a water object is found (default `Sea_Water*`), a copy of its material gets a `SeaXRay` mix to a
  clear surface on "cannons", plus a navy "depth box" under the ship so the ballast below the waterline is
  visible. Both are 0 / hidden outside [start_frame, end_frame].
- four cinema_3d.add_3d_callout cards drawn on their words: UPPER / LOWER GUN DECK on "decks",
  64 BRONZE CANNONS on "sixty-four", BALLAST after "cannons". Cards are placed in camera-view space (`layout`,
  u/v of the card's left edge) using the scene camera at the beat's midpoint, so they stay in the IG safe box.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Sequence

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cinema_3d import add_3d_callout  # noqa: E402

XRAY_FRAMES = 18
DRAW_FRAMES = 10          # callout line + card pop-in
SAFE_BOX = dict(margin_x=0.074, margin_y_bottom=0.354, margin_y_top=0.885)  # IG safe box (x right edge 0.833 via cx)
SAFE_RIGHT = 0.833

# anchor = prop-local point on the part; (u, v) = card left edge in camera view (0..1, v up)
DEFAULT_LAYOUT = {
    "upper":   dict(anchor=(-1.75, -0.55, 0.69), uv=(0.10, 0.845), title="UPPER GUN DECK", word="decks", delay=0),
    "lower":   dict(anchor=(-1.15, -0.55, 0.19), uv=(0.10, 0.790), title="LOWER GUN DECK", word="decks", delay=5),
    "cannons": dict(anchor=(1.35, -0.62, 0.75), uv=(0.30, 0.735), title="64 BRONZE CANNONS", word="sixty-four",
                    delay=0),
    "ballast": dict(anchor=(0.45, -0.30, -0.48), uv=(0.22, 0.455), title="BALLAST: 120 t",
                    subtitle="too little for her top weight", word="cannons_end", delay=0),
}
CARD_GAP = 1.5           # metres in front of the ship's centre line
TITLE_FRAC = 0.017        # title cap height as a fraction of frame height (~33 px at 1920)


def norm_word(w: str) -> str:
    return re.sub(r"[^\w-]", "", w.lower())


def word_frames_from_voice(words: Sequence[dict], first: int, last: int, offset: int = 1) -> dict[str, int]:
    """Map the beat's words to Blender frames. `words` = captions/voice.json["words"] (0-based start_frame);
    Blender frame = start_frame + offset. Only words whose Blender frame is in [first, last] are used; the first
    hit of each word wins. Adds `<word>_end` (end frame) for every word."""
    out: dict[str, int] = {}
    for w in words:
        f = int(w["start_frame"]) + offset
        if not first <= f <= last:
            continue
        k = norm_word(w["word"])
        if k and k not in out:
            out[k] = f
            out[f"{k}_end"] = int(w["end_frame"]) + offset
    return out


def _key_value(socket, frame: int, value: float, interp: str = "BEZIER") -> None:
    socket.default_value = value
    socket.keyframe_insert("default_value", frame=frame)
    _set_interp(socket.id_data, interp, frame)


def _set_interp(id_data, interp: str, frame: int) -> None:
    ad = id_data.animation_data
    if not ad or not ad.action:
        return
    for fc in _fcurves(ad.action):
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) == frame:
                kp.interpolation = interp


def _fcurves(action):
    if hasattr(action, "fcurves") and len(getattr(action, "fcurves", [])):
        return list(action.fcurves)
    out = []  # Blender 5 layered actions
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def _key_hidden(obj, frame: int, hide: bool) -> None:
    obj.hide_render = obj.hide_viewport = hide
    obj.keyframe_insert("hide_render", frame=frame)
    obj.keyframe_insert("hide_viewport", frame=frame)
    _set_interp(obj, "CONSTANT", frame)


def _cam_point(scene, cam, u: float, v: float, depth: float) -> Vector:
    """World point at camera-view (u, v) (0..1, v up) and distance `depth` along the view axis."""
    fr = cam.data.view_frame(scene=scene)  # local corners: [top-right, bottom-right, bottom-left, top-left]
    tr, br, bl, tl = fr
    left = bl + (tl - bl) * v
    right = br + (tr - br) * v
    p = left + (right - left) * u
    p = p * (depth / -p.z)
    return cam.matrix_world @ p


def _ray_plane(scene, cam, u: float, v: float, p0: Vector, n: Vector) -> Vector:
    """Where the camera ray through view (u, v) meets the plane (p0, n)."""
    d = (_cam_point(scene, cam, u, v, 1.0) - cam.matrix_world.translation).normalized()
    o = cam.matrix_world.translation
    t = (p0 - o).dot(n) / d.dot(n)
    return o + d * t


def _view_depth(cam, world: Vector) -> float:
    return -(cam.matrix_world.inverted() @ world).z


def _all_children(o) -> list:
    out = []
    for c in o.children:
        out.append(c)
        out.extend(_all_children(c))
    return out


def _sea_xray(scene, water, root_world: Vector, start_beat: int, start: int, full: int, end_frame: int) -> list:
    """Clear the water around the beat and put a navy depth box under the ship so the hold below z=0 shows."""
    made = []
    if water is not None and water.active_material is not None:
        # a copy of the sea plane carries the clear-water material for the beat only; the original is
        # hidden for the beat, so every other shot keeps the set's water untouched
        orig_water = water
        water = orig_water.copy()
        water.data = orig_water.data.copy()
        water.name = f"{orig_water.name}_SeaXRay"
        for c in orig_water.users_collection:
            c.objects.link(water)
        if start_beat > scene.frame_start:
            _key_hidden(water, scene.frame_start, True)
            _key_hidden(orig_water, scene.frame_start, False)
        _key_hidden(water, start_beat, False)
        _key_hidden(orig_water, start_beat, True)
        _key_hidden(water, end_frame + 1, True)
        _key_hidden(orig_water, end_frame + 1, False)
        made.append(water)
        src = water.active_material
        m = src.copy()
        m.name = f"{src.name}_SeaXRay"
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        link = out.inputs["Surface"].links[0]
        orig = link.from_socket
        val = nt.nodes.new("ShaderNodeValue")
        val.name = "SeaXRay"
        val.outputs[0].default_value = 0.0
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (0.75, 0.92, 1.0, 1.0)
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 0.82        # keep a little surface sheen at full x-ray
        nt.links.new(val.outputs[0], mul.inputs[0])
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(mul.outputs[0], mix.inputs["Fac"])
        nt.links.new(orig, mix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        lp = nt.nodes.new("ShaderNodeLightPath")  # no water shadow over the hold while clear
        smul = nt.nodes.new("ShaderNodeMath")
        smul.operation = "MULTIPLY"
        nt.links.new(lp.outputs["Is Shadow Ray"], smul.inputs[0])
        nt.links.new(val.outputs[0], smul.inputs[1])
        fmix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(smul.outputs[0], fmix.inputs["Fac"])
        nt.links.new(mix.outputs["Shader"], fmix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], fmix.inputs[2])
        nt.links.new(fmix.outputs["Shader"], out.inputs["Surface"])
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
        water.material_slots[0].material = m
        s = val.outputs[0]
        _key_value(s, start_beat, 0.0, "CONSTANT")
        _key_value(s, start, 0.0)
        _key_value(s, full, 1.0)
        _key_value(s, end_frame, 1.0, "CONSTANT")

    # navy depth box: only its inside faces render (front faces transparent), so it reads as deep water
    bm = bpy.data.materials.new("SeaXRay_Depth")
    bm.use_nodes = True
    nt = bm.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.012, 0.05, 0.10, 1.0)
    em.inputs["Strength"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], o.inputs["Surface"])
    if hasattr(bm, "surface_render_method"):
        bm.surface_render_method = "BLENDED"
    if hasattr(bm, "use_backface_culling"):
        bm.use_backface_culling = False
    bpy.ops.mesh.primitive_cube_add(size=1, location=(root_world.x, root_world.y + 2.0, -1.6))
    box = bpy.context.active_object
    box.name = "SeaXRay_DepthBox"
    box.scale = (50.0, 44.0, 3.1)  # reaches past the camera so no sky shows through the clear water
    box.data.materials.append(bm)
    if hasattr(box, "visible_shadow"):
        box.visible_shadow = False
    for c in list(box.users_collection):
        c.objects.unlink(box)
    (water.users_collection[0] if water is not None else scene.collection).objects.link(box)
    if start_beat > scene.frame_start:
        _key_hidden(box, scene.frame_start, True)
    _key_hidden(box, start_beat, False)
    _key_hidden(box, end_frame + 1, True)
    made.append(box)
    return made


def apply_xray(scene, prefix: str, start_frame: int, end_frame: int, word_frames: dict,
               camera=None, layout: dict | None = None, water="Sea_Water", root=None) -> list:
    """Key the solid->glass reveal, gun glow, clear sea and the four word-timed callouts for one beat.

    start_frame/end_frame: the beat's Blender frames (inclusive). word_frames: Blender frames keyed by
    lower-case word ("vasa", "decks", "sixty-four", "bronze", "cannons", "cannons_end"; see
    word_frames_from_voice). camera: defaults to scene.camera (used to place cards in view space).
    water: object name prefix of the sea plane (None = leave the sea alone).
    root: the prop's root empty (build_scene's Prop.root); limits the match to that set's copy of the prop.
    Returns the created objects (callout roots + their parts, depth box).
    """
    wf = {norm_word(k): v for k, v in word_frames.items()}
    cam = camera or scene.camera
    lay = layout or DEFAULT_LAYOUT
    objs = [o for o in scene.objects if re.sub(r"\.\d+$", "", o.name).startswith(prefix + "_")
            and (root is None or o.parent == root)]
    if not objs:
        raise RuntimeError(f"apply_xray: no objects named {prefix}_*")
    root = root or objs[0].parent or objs[0]
    t0 = wf.get("vasa", start_frame)
    t_full = min(end_frame, t0 + XRAY_FRAMES)

    # 1. the shell: XRayMix 0 -> 1
    mats = {s.material for o in objs for s in o.material_slots if s.material and s.material.node_tree}
    for m in mats:
        n = m.node_tree.nodes.get("XRayMix")
        if n is None:
            continue
        s = n.outputs[0]
        if start_frame > scene.frame_start:
            _key_value(s, scene.frame_start, 0.0, "CONSTANT")
        _key_value(s, start_frame, 0.0, "CONSTANT")
        _key_value(s, t0, 0.0)
        _key_value(s, t_full, 1.0)
        _key_value(s, end_frame, 1.0, "CONSTANT")
        _key_value(s, end_frame + 1, 0.0, "CONSTANT")
    # 2. guns glow up on "sixty-four", peak on "bronze"
    for m in mats:
        if "Gun" not in m.name:
            continue
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is None:
            continue
        s = b.inputs["Emission Strength"]
        base = s.default_value
        g0 = wf.get("sixty-four", t_full)
        _key_value(s, g0, base)
        _key_value(s, wf.get("bronze", g0 + 12), base * 4.0)
        _key_value(s, end_frame, base * 3.0)

    scene.frame_set((start_frame + end_frame) // 2)
    bpy.context.view_layer.update()
    created: list = []

    # 3. sea goes clear on "cannons" so the ballast below the waterline shows
    if water:
        wobj = next((o for o in scene.objects if o.name.startswith(water) and o.type == "MESH"), None)
        s0 = wf.get("cannons", t_full)
        created += _sea_xray(scene, wobj, root.matrix_world.translation, start_frame, s0, min(end_frame, s0 + 12), end_frame)

    # 4. callouts
    col = objs[0].users_collection[0]
    # cards live on a vertical plane CARD_GAP metres in front of the ship's centre line (toward the camera),
    # so they clear the near hull side and the braced sails at any height in frame
    ship = root.matrix_world.translation
    fwd = ship - cam.matrix_world.translation
    fwd.z = 0.0
    fwd.normalize()
    for key_, spec in lay.items():
        anchor = root.matrix_world @ Vector(spec["anchor"])
        label = _ray_plane(scene, cam, spec["uv"][0], spec["uv"][1], ship - fwd * CARD_GAP, fwd)
        depth = _view_depth(cam, label)
        frame_h = depth * cam.data.sensor_width / cam.data.lens  # AUTO fit: sensor spans the 1920 side
        title_size = TITLE_FRAC * frame_h / 0.72                  # font size -> cap height
        co = add_3d_callout(f"XRay_{key_}", anchor, label, spec["title"], spec.get("subtitle", ""),
                            accent_color=(1.0, 0.82, 0.45) if key_ == "cannons" else (0.80, 0.94, 1.0),
                            title_size=title_size, camera_obj=cam, collection=col)
        co["set_progress"](1.0)
        _fit_card(co, title_size)
        f_on = wf.get(spec["word"], t_full) + spec.get("delay", 0)
        parts = [co["root"]] + _all_children(co["root"])
        for f in range(f_on, f_on + DRAW_FRAMES + 1):
            co["set_progress"]((f - f_on) / DRAW_FRAMES)
            co["curve"].keyframe_insert("bevel_factor_end", frame=f)
            co["dot"].keyframe_insert("scale", frame=f)
            co["card_root"].keyframe_insert("scale", frame=f)
        for o in parts:
            if scene.frame_start < start_frame:
                _key_hidden(o, scene.frame_start, True)
            _key_hidden(o, start_frame, True)
            _key_hidden(o, f_on + 1, False)
            _key_hidden(o, end_frame + 1, True)
        created += parts
    return created


def _fit_card(co: dict, title_size: float) -> None:
    """add_3d_callout sizes the dark card from a character-count guess (too wide for caps); fit it to the text."""
    bpy.context.view_layer.update()
    texts = [c for c in co["card_root"].children if c.type == "FONT"]
    right = max(t.location.x + max(v[0] for v in t.bound_box) for t in texts)
    w = right + title_size * 0.55 - 0.012
    bg = co["bg"]
    bg.scale.x = w
    bg.location.x = w / 2 + 0.012


def callout_check_objects(created: list) -> list:
    """The parts worth framing-checking: card backs, titles, subtitles, dots."""
    return [o for o in created if re.search(r"_(Bg|Title|Sub|Dot)$", o.name)]
