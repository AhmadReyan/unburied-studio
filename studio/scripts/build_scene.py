"""Assemble an animated episode .blend from shots.json. Runs inside Blender:

  blender -b --python studio/scripts/build_scene.py -- --episode studio/episodes/<slug> [--out <file.blend>]

Shot-list grammar (set-relative metres; stage faces -Y; floor Z=0; +N are frame offsets into the shot):
  camera:    [cont] FRAMING[ push a-b] [dolly dx,dy,dz] [pan dx,dz] [shake +N] [@x,y,z] [>x,y,z] [land +N] [hold|creep] [thru] [xfade N] (reason)
             FRAMING = WS|MS|MCU|CU|ECU. @ camera position, > aim point, push = focal length a->b over the shot,
             dolly = camera travel over the shot, pan = aim travel, shake = impact wobble at +N. Every move is
             baked per frame on the Ricks Clips curve (camera_ease.ease_ricks_40: soft start, peak speed at 40%,
             long settle); lens pushes use the same curve.
             cont  = no cut: the camera starts exactly where the previous shot's camera ended (position, aim, lens)
                     and eases to this row's @pos >aim FRAMING over the shot. dolly/pan/push then apply from the
                     arrival pose (end = arrival + dolly; the push's end value is used, its start is ignored). With
                     no @ and no > it just continues from the previous pose. Needs the previous shot in the same
                     set, else it warns and falls back to a normal cut.
             Shots with no explicit move (no dolly/pan/push/cont) get an automatic creep: lens 1.00 -> 1.04 over
             the shot. `hold` disables the creep; `creep` forces it (1.00 -> 1.04, unless push is given).
             land +N = the explicit move (dolly/pan/push/cont travel) finishes N frames into the row (so it lands on
                     a word) instead of spreading over the whole row; speed reaches zero at start+N, then the camera
                     holds the arrival pose and the creep (lens x1.00 -> 1.04) runs for the rest of the row unless
                     `hold`. N is clamped to [12, row length] (N > row length warns and uses the row length).
             thru  = cut on motion: the move is already moving at the row start (enters at 25% of the ease curve) and
                     does not settle before the cut (exits at 60%). Use it for dark travels and dissolve-in rows.
             `xfade N` is read by shotlist_timing.py and ignored here.
  character: name: EXPR [> EXPR2 +N] [@x,y] [flip] [*scale] [speaks] [n=6 spread=2.4 rig=sailor] ; name2: ...
             EXPR is a preset (idle, talk, explain_wide, point, shock, cheer, walk, sad, think, ...) or an explicit
             pose/eyes/mouth triple. "narrator" lip-syncs automatically; others only with "speaks". n= spawns a
             crowd of copies of rig= spread over `spread` metres.
  acting:    name +N ACTION [param] ; ...   ACTION = nod | tilt L|R | look L|R | bounce | hop | shake | lean L|R |
             enter L|R | exit L|R | walk DX over N | run DX over N | pose P | eyes E | mouth M | extra X | grow
  prop:      name[:variant] [@x,y,z] [*scale] [rock DEG (roll about X)] [tilt A>B over N [from M] (heel about X, + = toward camera)] [sink DZ over N [from M]]
             [move DX,DY over N] [spin DEG] [drop DZ] [bob]   (studio/props/name.blend; objects named
             name__variant_* form variants; the prop root keeps its last position within a set)
             v4 prop tokens (parts are objects named name__variant_<part>; missing parts are skipped silently; a part
             may carry a custom property tick_axis / open_axis = "X"|"Y"|"Z" and tick_dir = 1|-1 to override the
             defaults below; every part rotates about its own origin from its rest rotation):
               tick   clockwork: _hand_s steps 6 deg every 6 frames (5 beats/s: holds CONSTANT, 1-frame eased snap),
                      _hand_m turns continuously at 6 deg/min, _balance swings +-110 deg with a 12-frame period (eased
                      sine), _wheel_1/2/3 turn 360 deg per 600/900/1500 frames (wheel 2 counter-rotates). Phase is
                      absolute (frame 1 = 0), so the hands carry on across rows. Dial axis default Z, hands clockwise.
               open A>B over N [from M]   _lid swings about its hinge axis (default X) from A to B degrees over N
                      frames starting M frames into the row (default 0), eased, overshooting 3 % for 2 frames at the end.
  callout:   callout "TEXT" +N [@x,y,z] [hold K] [; callout "TEXT2" +N ...]   written in the camera cell (outside the
             (reason)), the prop cell, or an optional `callout` column. A flat emissive text plane (bold white, dark outline,
             small, like the ep03 x-ray cards) that pops in over 4 frames at row frame +N and hides K frames later (default:
             the end of the row). @x,y,z is set-relative (default: just above the camera aim point or prop focus). It always
             faces the row's camera. Callout tokens are removed from the cell before the other tokens are parsed.
  crowd:     n=6 spread=2 rig=sailor,sailor_b,sailor_c  (alias rigs=) cycles the list across the copies, so adjacent
             copies never share a rig when the list has two or more names.
Rigs come from studio/assets/rigs/<name>/rig.json (or the episode's characters/rigs/<name>/); sets from
studio/sets/<set>.blend (else a plain lit room); every set sits at its own X offset.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SCRIPTS = Path(__file__).resolve().parent
STUDIO = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
from blender_utils import configure_eevee_vertical  # noqa: E402
from camera_ease import ease_ricks_40  # noqa: E402

SET_SPACING = 80.0
LENS = {"WS": 32.0, "MS": 50.0, "MCU": 65.0, "CU": 85.0, "ECU": 110.0}
FSTOP = {"WS": 8.0, "MS": 5.6, "MCU": 5.6, "CU": 4.5, "ECU": 5.6}
CHAR_H = 1.65  # metres for the full 1536 px canvas
AT = re.compile(r"@\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)(?:\s*,\s*(-?[\d.]+))?")
AIM = re.compile(r">\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)")
PUSH = re.compile(r"push\s+(\d\.\d+)\s*-\s*(\d\.\d+)")
DOLLY = re.compile(r"dolly\s+(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)")
PAN = re.compile(r"pan\s+(-?[\d.]+)\s*,\s*(-?[\d.]+)")
SHAKE = re.compile(r"shake\s*\+?(\d+)")
LAND = re.compile(r"\bland\s*\+?(\d+)", re.I)
CREEP = (1.0, 1.04)  # automatic slow push (lens multiplier) on shots without an explicit move
CREEP_DOLLY = 0.05  # every creep also dollies 3.5 % of the way to the aim point (visible motion on held frames)
SCALE = re.compile(r"\*\s*([\d.]+)")
KV = re.compile(r"(\w+)=([\w.\-,]+)")
CALLOUT = re.compile(r'callout\s+["“]([^"”]+)["”]\s*\+\s*(\d+)'
                     r'((?:\s+@\s*-?[\d.]+\s*,\s*-?[\d.]+\s*,\s*-?[\d.]+|\s+uv=\s*-?[\d.]+\s*,\s*-?[\d.]+|\s+hold\s+\d+)*)', re.I)
CO_AT = re.compile(r"@\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)")
CO_UV = re.compile(r"uv=\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)", re.I)
CO_HOLD = re.compile(r"hold\s+(\d+)", re.I)
OPEN = re.compile(r"\bopen\s+(-?[\d.]+)\s*>\s*(-?[\d.]+)\s+over\s+(\d+)(?:\s+from\s+(\d+))?")
TICK = re.compile(r"(?<![\w:])tick\b")
# metal_env gradients (top, bottom), linear RGB at strength 1: what metal mirrors and what fills the shadows
ENV_INTERIOR = ((0.86, 0.70, 0.50), (0.08, 0.055, 0.035))  # rich warm studio reflection over dark floor (no washout)
ENV_SETS = {
    "deck": ((0.72, 0.72, 0.70), (0.34, 0.28, 0.22)),      # noon deck: neutral sky over warm planks (silver must not go blue)
    "deck_agy": ((0.76, 0.75, 0.72), (0.36, 0.30, 0.23)),
}
CALLOUT_FRAC = 0.027  # callout cap height as a fraction of frame height (~52px at 1080x1920, crisp on 360px phones)
EXPR = {
    "idle": ("idle", "neutral", "closed"), "talk": ("explain", "neutral", "small_open"),
    "explain_wide": ("explain", "neutral", "wide_open"), "explain": ("explain", "neutral", "small_open"),
    "point": ("point_right", "side_look", "small_open"), "skeptical": ("think", "skeptical", "closed"),
    "narrow_anticipation": ("idle", "narrow", "closed"), "shock": ("shock", "wide", "o_shock"),
    "grin_payoff": ("explain", "neutral", "grin"), "blink": ("idle", "closed", "closed"),
    "frown": ("think", "narrow", "frown"), "cheer": ("cheer", "wide", "grin"), "walk": ("walk", "neutral", "closed"),
    "sad": ("idle", "sad", "frown"), "think": ("think", "neutral", "closed"), "proud": ("explain", "neutral", "grin"),
    "worried": ("idle", "sad", "closed"), "shout": ("cheer", "angry", "wide_open"), "present": ("explain", "neutral", "small_open"),
    "hold": ("hold_right", "neutral", "closed"), "hold_smile": ("hold_right", "neutral", "grin"),
    "hold_proud": ("hold_right", "neutral", "grin"), "hold_talk": ("hold_right", "neutral", "small_open"),
    "work": ("point_right", "narrow", "closed"), "puzzled": ("think", "skeptical", "closed"), "look": ("think", "narrow", "closed"),
    "stern": ("idle", "narrow", "closed"), "scared": ("shock", "wide", "frown"), "smile": ("idle", "neutral", "grin"),
    "order": ("point_right", "angry", "wide_open"), "run": ("walk", "wide", "o_shock"),
}
OPEN_MOUTHS = ["small_open", "wide_open", "ee", "small_open"]


# ----------------------------------------------------------------------------- blender helpers
def argv_after_dashes() -> list[str]:
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def interp(mode: str) -> None:
    bpy.context.preferences.edit.keyframe_new_interpolation_type = mode


def fcurves_of(idb):
    """F-curves of an ID's action; Blender 5 layered actions have no Action.fcurves."""
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    if hasattr(ad.action, "fcurves"):
        return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb.fcurves) if cb else []


def key(obj, path: str, frame: int, value=None, mode: str = "BEZIER", index: int = -1) -> None:
    interp(mode)
    if value is not None:
        if index >= 0:
            getattr(obj, path)[index] = value
        else:
            setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame, index=index)


def link_collection(name: str, parent=None):
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    parent = parent or bpy.context.scene.collection
    if col.name not in parent.children:
        parent.children.link(col)
    return col


def move_to(obj, col) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def new_empty(name: str, col, parent=None, location=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.1
    col.objects.link(e)
    e.parent = parent
    e.location = location
    return e


def principled(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def cutout_material(name: str, img) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    emit.inputs["Strength"].default_value = 1.15
    nt.links.new(tex.outputs["Color"], emit.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    if hasattr(mat, "shadow_method"):
        mat.shadow_method = "NONE"
    return mat


def part_plane(name: str, image_path: Path, w: float, h: float, col, parent, local: tuple[float, float, float]):
    """A vertical plane (facing -Y) of w x h metres, parented to `parent` at local offset of its centre."""
    img = bpy.data.images.load(str(image_path), check_existing=True)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = name
    o.scale = (w, h, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    o.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.transform_apply(rotation=True)
    move_to(o, col)
    o.parent = parent
    o.location = local
    o.data.materials.append(cutout_material(f"Mat_{name}", img))
    if hasattr(o, "visible_shadow"):
        o.visible_shadow = False
    return o


def shadow_plane(name: str, col, parent, size: float):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    sh = bpy.context.active_object
    sh.name = name
    sh.scale = (1.0, 0.42, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    move_to(sh, col)
    sh.parent = parent
    sh.location = (0, 0, 0.006)
    smat = bpy.data.materials.new(f"MatShadow_{name}")
    smat.use_nodes = True
    nt = smat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mapping.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1)
    nt.links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if hasattr(smat, "surface_render_method"):
        smat.surface_render_method = "DITHERED"
    sh.data.materials.append(smat)
    if hasattr(sh, "visible_shadow"):
        sh.visible_shadow = False
    return sh


def set_hidden(objs, frame: int, hide: bool) -> None:
    interp("CONSTANT")
    for o in objs:
        o.hide_render = o.hide_viewport = hide
        o.keyframe_insert("hide_render", frame=frame)
        o.keyframe_insert("hide_viewport", frame=frame)


# ----------------------------------------------------------------------------- sets and props
def build_default_room(col, ox: float) -> None:
    bpy.ops.mesh.primitive_plane_add(size=14, location=(ox, 0, 0))
    floor = bpy.context.active_object
    floor.name = f"{col.name}_Floor"
    floor.data.materials.append(principled("StoneFloor", (0.10, 0.09, 0.08), 0.5))
    move_to(floor, col)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(ox, 3.5, 2.5))
    wall = bpy.context.active_object
    wall.name = f"{col.name}_BackWall"
    wall.scale = (9, 0.3, 5)
    wall.data.materials.append(principled("Plaster", (0.16, 0.13, 0.10), 0.8))
    move_to(wall, col)
    bpy.ops.object.light_add(type="AREA", location=(ox - 2.6, -1.0, 3.2))
    keyl = bpy.context.active_object
    keyl.data.energy, keyl.data.size, keyl.data.color = 350, 1.8, (1.0, 0.80, 0.55)
    keyl.rotation_euler = (math.radians(58), 0, math.radians(-38))
    move_to(keyl, col)


def append_blend(path: Path, col, ox: float) -> list[tuple[str, object]]:
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        names = list(src.objects)
        dst.objects = names
    out = []
    for name, obj in zip(names, dst.objects):
        if obj is None:
            continue
        move_to(obj, col)
        if obj.parent is None:
            obj.location.x += ox
        out.append((name, obj))
    return out


def build_set(name: str, idx: int) -> float:
    ox = idx * SET_SPACING
    col = link_collection(f"SET_{name}")
    f = STUDIO / "sets" / f"{name}.blend"
    if f.exists():
        print(f"set {name}: appended {len(append_blend(f, col, ox))} objects at x={ox:.0f}")
    else:
        build_default_room(col, ox)
        print(f"set {name}: no studio/sets/{name}.blend, built a default room at x={ox:.0f}")
    return ox


class Prop:
    def __init__(self, name: str, set_name: str, ox: float, col):
        self.name, self.ox = name, ox
        self.col = link_collection(f"PROP_{name}@{set_name}", col)
        self.root = new_empty(f"PROPROOT_{name}@{set_name}", self.col, location=(ox, 0, 0))
        self.objects: list[tuple[str | None, object]] = []
        f = STUDIO / "props" / f"{name}.blend"
        if f.exists():
            for _orig, obj in append_blend(f, self.col, 0.0):
                base = re.sub(r"\.\d+$", "", obj.name)
                variant = base.split("__", 1)[1].split("_", 1)[0] if "__" in base else None
                if obj.parent is None:
                    obj.parent = self.root
                self.objects.append((variant, obj))
            print(f"prop {name}: {len(self.objects)} objects, variants {sorted(self.variants)}")
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=0.3, location=(0, 0, 0.15))
            o = bpy.context.active_object
            o.name = f"PROP_{name}_placeholder"
            o.modifiers.new("Bevel", "BEVEL").width = 0.02
            o.data.materials.append(principled("Bronze", (0.55, 0.36, 0.17), 0.35, 1.0))
            move_to(o, self.col)
            o.parent = self.root
            self.objects.append((None, o))
            print(f"prop {name}: placeholder")
        self.default = sorted(self.variants)[0] if self.variants else None
        self.pos = (0.0, 0.0, 0.0)
        self.scale = 1.0
        self.cut_frames: set[int] = set()
        self.focus_at: dict[str, Vector] = {}  # shot id -> focus point while that row is on screen

    @property
    def variants(self) -> set[str]:
        return {v for v, _ in self.objects if v}

    @property
    def focus(self) -> Vector:
        return Vector((self.ox + self.pos[0], self.pos[1], self.pos[2] + 0.3 * self.scale))

    def parts(self, variant: str | None, part: str) -> list:
        """Objects of the active variant whose name ends in _<part> (name__variant_<part>)."""
        out = []
        for v, o in self.objects:
            if v is None or v != variant:
                continue
            base = re.sub(r"\.\d+$", "", o.name)
            if base.split("__", 1)[1].split("_", 1)[1:] == [part]:
                out.append(o)
        return out

    @staticmethod
    def _axis(o, prop: str, default: int) -> int:
        a = str(o.get(prop, "XYZ"[default])).upper()
        return "XYZ".index(a) if a in ("X", "Y", "Z") else default

    def clockwork(self, variant, f0: int, f1: int, text: str) -> None:
        """`tick` (watch movement) and `open A>B over N [from M]` (lid) for the parts of the active variant."""
        def rot_key(o, ax, f, deg, mode):
            if o.rotation_mode != "XYZ":
                return
            key(o, "rotation_euler", f, o["_rest"][ax] + math.radians(deg), mode, index=ax)

        def prep(o):
            if "_rest" not in o:
                o["_rest"] = list(o.rotation_euler)
            return o

        if TICK.search(text):
            for o in self.parts(variant, "hand_s"):  # 6 deg per 6 frames: hold, then a 1-frame eased snap
                ax, sg = self._axis(o, "tick_axis", 2), float(o.get("tick_dir", -1))
                prep(o)
                for k in range((f0 - 1) // 6, (f1 - 1) // 6 + 1):
                    s0 = 1 + 6 * k
                    for f in (max(f0, s0), min(f1, s0 + 5)):
                        rot_key(o, ax, f, sg * 6.0 * k, "BEZIER")
            for o in self.parts(variant, "hand_m"):  # 6 deg per minute = 6/1800 deg per frame
                ax, sg = self._axis(o, "tick_axis", 2), float(o.get("tick_dir", -1))
                prep(o)
                for f in (f0, f1):
                    rot_key(o, ax, f, sg * 6.0 * (f - 1) / 1800.0, "LINEAR")
            for o in self.parts(variant, "balance"):  # +-110 deg, 12-frame period, eased sine (auto-clamped Beziers)
                ax = self._axis(o, "tick_axis", 2)
                prep(o)
                for j in range((f0 - 1) // 6 - 1, (f1 - 1) // 6 + 2):
                    rot_key(o, ax, 1 + 6 * j, 110.0 if j % 2 == 0 else -110.0, "BEZIER")
            for i, period in ((1, 600), (2, 900), (3, 1500)):  # slow train wheels, neighbours counter-rotate
                for o in self.parts(variant, f"wheel_{i}"):
                    ax, sg = self._axis(o, "tick_axis", 2), float(o.get("tick_dir", -1 if i == 2 else 1))
                    prep(o)
                    for f in (f0, f1):
                        rot_key(o, ax, f, sg * 360.0 * (f - 1) / period, "LINEAR")
        m = OPEN.search(text)
        if m:
            a, b, n, start = float(m.group(1)), float(m.group(2)), int(m.group(3)), int(m.group(4) or 0)
            for o in self.parts(variant, "lid"):
                ax = self._axis(o, "open_axis", 0)
                prep(o)
                fs = f0 + start
                if start > 0:
                    rot_key(o, ax, f0, a, "BEZIER")
                rot_key(o, ax, fs, a, "BEZIER")
                rot_key(o, ax, fs + n, b + 0.03 * (b - a), "BEZIER")  # 3 % overshoot, settles 2 frames later
                rot_key(o, ax, fs + n + 2, b, "BEZIER")

    def apply(self, shot: dict, spec: dict) -> None:
        f0, f1 = shot["start_frame"] + 1, shot["end_frame"]
        if spec["pos"]:
            self.pos = spec["pos"]
        if spec["scale"]:
            self.scale = spec["scale"]
        self.focus_at[shot["id"]] = self.focus  # .focus alone is the LAST row's position (rows 17/24 focused on a later row's watch)
        variant = spec["variant"] or self.default
        set_hidden([o for v, o in self.objects if v is not None and v != variant], f0, True)
        set_hidden([o for v, o in self.objects if v is None or v == variant], f0, False)
        r = self.root
        base = Vector((self.ox + self.pos[0], self.pos[1], self.pos[2]))
        key(r, "location", f0, base.copy(), "CONSTANT")
        key(r, "scale", f0, Vector((self.scale,) * 3), "CONSTANT")
        key(r, "rotation_euler", f0, Vector((0, 0, 0)), "BEZIER")
        text = spec["text"]
        m = re.search(r"rock\s+(-?[\d.]+)", text)
        if m:  # gentle roll oscillation for the whole shot
            amp, half = math.radians(float(m.group(1))), 24
            f, sgn = f0, 1
            while f <= f1:
                key(r, "rotation_euler", f, amp * sgn, "BEZIER", index=0)  # roll about X (hull runs along X)
                f += half
                sgn = -sgn
        m = re.search(r"tilt\s+(-?[\d.]+)(?:\s*>\s*(-?[\d.]+))?\s+over\s+(\d+)(?:\s+from\s+(\d+))?", text)
        if m:
            a = float(m.group(1))
            b = float(m.group(2)) if m.group(2) else a
            if not m.group(2):
                a = 0.0
            n, start = int(m.group(3)), int(m.group(4) or 0)
            # heel = roll about X (the hull runs along X; index 1 pitched the bow under). Positive angle tips the
            # masts toward -Y, i.e. toward the camera, so the sinking side with its open ports faces the viewer.
            key(r, "rotation_euler", f0, math.radians(a), "BEZIER", index=0)
            key(r, "rotation_euler", f0 + start, math.radians(a), "BEZIER", index=0)
            key(r, "rotation_euler", min(f1, f0 + start + n), math.radians(b), "BEZIER", index=0)
        m = re.search(r"sink\s+(-?[\d.]+)\s+over\s+(\d+)(?:\s+from\s+(\d+))?", text)
        if m:
            dz, n, start = float(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
            key(r, "location", f0 + start, base.z, "BEZIER", index=2)
            key(r, "location", min(f1, f0 + start + n), base.z - dz, "BEZIER", index=2)
        m = re.search(r"move\s+(-?[\d.]+)\s*,\s*(-?[\d.]+)\s+over\s+(\d+)(?:\s+from\s+(\d+))?", text)
        if m:
            dx, dy, n, start = float(m.group(1)), float(m.group(2)), int(m.group(3)), int(m.group(4) or 0)
            key(r, "location", f0 + start, base.x, "LINEAR", index=0)
            key(r, "location", f0 + start, base.y, "LINEAR", index=1)
            key(r, "location", min(f1, f0 + start + n), base.x + dx, "LINEAR", index=0)
            key(r, "location", min(f1, f0 + start + n), base.y + dy, "LINEAR", index=1)
            self.pos = (self.pos[0] + dx, self.pos[1] + dy, self.pos[2])
        m = re.search(r"spin\s+(-?[\d.]+)", text)
        if m:
            key(r, "rotation_euler", f0, 0.0, "LINEAR", index=2)
            key(r, "rotation_euler", f1, math.radians(float(m.group(1))), "LINEAR", index=2)
        m = re.search(r"drop\s+([\d.]+)", text)
        if m:  # gravity: fall in ~8 frames, small bounce
            h = float(m.group(1))
            key(r, "location", f0, base.z + h, "BEZIER", index=2)
            key(r, "location", f0 + 8, base.z, "LINEAR", index=2)
            key(r, "location", f0 + 11, base.z + h * 0.12, "BEZIER", index=2)
            key(r, "location", f0 + 14, base.z, "BEZIER", index=2)
        self.clockwork(variant, f0, f1, text)
        if " bob" in " " + text:
            f, sgn = f0, 1
            while f <= f1:
                key(r, "location", f, base.z + 0.02 * sgn, "BEZIER", index=2)
                f += 20
                sgn = -sgn
        m = re.search(r"\bburst(?:\s*\+?(\d+))?", text)
        if m:  # animate spray plume/card objects bursting upward & outward on impact
            fb = f0 + int(m.group(1) or 0)
            plumes = [o for v, o in self.objects if (v is None or v == variant) and any(k in o.name.lower() for k in ("plume", "spray_card"))]
            for i, po in enumerate(plumes):
                st = fb + (i % 3)
                key(po, "scale", f0, Vector((0.05, 0.05, 0.05)), "CONSTANT")
                key(po, "scale", max(f0, st - 1), Vector((0.08, 0.08, 0.08)), "BEZIER")
                key(po, "scale", min(f1, st + 6), Vector((1.18, 1.18, 1.25)), "BEZIER")
                key(po, "scale", min(f1, st + 18), Vector((1.05, 1.05, 1.08)), "BEZIER")
                key(po, "scale", f1, Vector((0.88, 0.88, 0.82)), "BEZIER")


# ----------------------------------------------------------------------------- rigs
def rig_dir(ep: Path, name: str) -> Path | None:
    for cand in (ep / "characters" / "rigs" / name, STUDIO / "assets" / "rigs" / name):
        if (cand / "rig.json").exists():
            return cand
    return None


class Rig:
    LAYER_Y = {"body": 0.0, "head": -0.004, "eyes": -0.008, "mouth": -0.008, "extra": -0.012}

    def __init__(self, name: str, rdir: Path, set_name: str, ox: float, col, tag: str = ""):
        self.name, self.ox, self.tag = name, ox, tag
        self.data = json.loads((rdir / "rig.json").read_text(encoding="utf-8"))
        cw, ch = self.data["canvas"]
        self.ppm = CHAR_H / ch
        self.root = new_empty(f"RIG_{name}{tag}@{set_name}", col, location=(ox, 0, 0))
        neck = self.data["neck"]
        self.head = new_empty(f"HEAD_{name}{tag}@{set_name}", col, parent=self.root,
                              location=((neck[0] - cw / 2) * self.ppm, 0.0, (ch - neck[1]) * self.ppm))
        self.parts: dict[str, dict[str, object]] = {"body": {}, "head": {}, "eyes": {}, "mouth": {}, "extra": {}}
        for group, items in self.data["parts"].items():
            for kind, box in items.items():
                if not box:
                    continue
                parent = self.root if group == "body" else self.head
                cx_px, cy_px = box["x"] + box["w"] / 2, box["y"] + box["h"] / 2
                world = Vector(((cx_px - cw / 2) * self.ppm, self.LAYER_Y[group], (ch - cy_px) * self.ppm))
                local = world if parent is self.root else world - Vector(self.head.location)
                self.parts[group][kind] = part_plane(f"{name}{tag}_{group}_{kind}@{set_name}", rdir / box["file"],
                                                     box["w"] * self.ppm, box["h"] * self.ppm, col, parent, tuple(local))
        self.shadow = shadow_plane(f"{name}{tag}_shadow@{set_name}", col, self.root, 0.85)
        self.all = [o for g in self.parts.values() for o in g.values()] + [self.shadow]
        self.eyes_base = {k: o.location.copy() for k, o in self.parts["eyes"].items()}
        self.state = {"pose": "idle", "eyes": "neutral", "mouth": "closed"}
        self.seed = random.Random(name + tag)
        self.pos = (0.0, 0.0)
        self.flip, self.scale = False, 1.0
        self._pose_before = "idle"

    def hide_all(self, frame: int) -> None:
        set_hidden(self.all, frame, True)

    def show(self, frame: int, pose: str | None = None, eyes: str | None = None, mouth: str | None = None,
             extras: tuple[str, ...] = ()) -> None:
        if pose and pose in self.parts["body"]:
            self.state["pose"] = pose
        if eyes and eyes in self.parts["eyes"]:
            self.state["eyes"] = eyes
        if mouth and mouth in self.parts["mouth"]:
            self.state["mouth"] = mouth
        for group, cur in (("body", self.state["pose"]), ("eyes", self.state["eyes"]), ("mouth", self.state["mouth"])):
            set_hidden([o for k, o in self.parts[group].items() if k != cur], frame, True)
            set_hidden([o for k, o in self.parts[group].items() if k == cur], frame, False)
        set_hidden([o for k, o in self.parts["extra"].items() if k not in extras], frame, True)
        set_hidden([o for k, o in self.parts["extra"].items() if k in extras], frame, False)
        set_hidden(list(self.parts["head"].values()) + [self.shadow], frame, False)

    def place(self, frame: int, x: float, y: float, flip: bool, scale: float) -> None:
        self.pos, self.flip, self.scale = (x, y), flip, scale
        key(self.root, "location", frame, Vector((self.ox + x, y, 0.0)), "CONSTANT")
        key(self.root, "scale", frame, Vector((-scale if flip else scale, scale, scale)), "CONSTANT")
        key(self.root, "rotation_euler", frame, Vector((0, 0, 0)), "BEZIER")
        key(self.head, "rotation_euler", frame, Vector((0, 0, 0)), "BEZIER")
        for k, o in self.parts["eyes"].items():
            key(o, "location", frame, self.eyes_base[k].copy(), "BEZIER")

    @property
    def face(self) -> Vector:
        return Vector((self.ox + self.pos[0], self.pos[1], 1.05 * self.scale))

    def hand_world(self, pose: str | None = None) -> tuple[float, float, float]:
        """Set-relative (x, y, z) of the character's outstretched hand for `hold=<char>` prop attachment."""
        p = pose or self.state.get("pose") or "hold_right"
        anchors = self.data.get("hand_anchors") or {}
        cw, ch = self.data["canvas"]
        ax, ay = anchors.get(p) or anchors.get("hold_right") or anchors.get("explain") or [cw / 2 + 340, ch * 0.48]
        dx = (ax - cw / 2) * self.ppm * self.scale
        if self.flip:
            dx = -dx
        dz = (ch - ay) * self.ppm * self.scale
        return (self.pos[0] + dx, self.pos[1] - 0.035, dz)

    def remember_pose(self) -> None:
        self._pose_before = self.state["pose"]

    # --- acting
    def act(self, f: int, action: str, param: str, f_end: int) -> None:
        r, h, s = self.root, self.head, self.scale
        if action == "nod":
            for df, deg in ((0, 0), (5, -9), (11, 3), (16, 0)):
                key(h, "rotation_euler", f + df, math.radians(deg), "BEZIER", index=0)
        elif action == "tilt":
            d = -8 if param.upper().startswith("L") else 8
            key(h, "rotation_euler", f, 0.0, "BEZIER", index=1)
            key(h, "rotation_euler", f + 6, math.radians(d), "BEZIER", index=1)
            key(h, "rotation_euler", min(f_end, f + 30), math.radians(d), "BEZIER", index=1)
            key(h, "rotation_euler", min(f_end, f + 38), 0.0, "BEZIER", index=1)
        elif action == "look":
            d = -1 if param.upper().startswith("L") else 1
            for k, o in self.parts["eyes"].items():
                bx = self.eyes_base[k].x
                key(o, "location", f, bx, "BEZIER", index=0)
                key(o, "location", f + 4, bx + 0.028 * d, "BEZIER", index=0)
                key(o, "location", min(f_end, f + 34), bx + 0.028 * d, "BEZIER", index=0)
                key(o, "location", min(f_end, f + 40), bx, "BEZIER", index=0)
            key(h, "rotation_euler", f, 0.0, "BEZIER", index=1)
            key(h, "rotation_euler", f + 5, math.radians(4 * d), "BEZIER", index=1)
            key(h, "rotation_euler", min(f_end, f + 40), 0.0, "BEZIER", index=1)
        elif action == "bounce":
            for df, z, sz in ((0, 0, 1.0), (2, 0, 0.94), (6, 0.07, 1.05), (10, 0, 0.97), (13, 0, 1.0)):
                key(r, "location", f + df, z, "BEZIER", index=2)
                key(r, "scale", f + df, s * sz, "BEZIER", index=2)
        elif action == "hop":
            for df, z, sz in ((0, 0, 1.0), (3, 0, 0.9), (9, 0.22, 1.06), (15, 0, 0.9), (19, 0, 1.0)):
                key(r, "location", f + df, z, "BEZIER", index=2)
                key(r, "scale", f + df, s * sz, "BEZIER", index=2)
        elif action == "shake":
            for i, deg in enumerate((5, -5, 4, -4, 2, 0)):
                key(r, "rotation_euler", f + i * 3, math.radians(deg), "BEZIER", index=1)
        elif action == "lean":
            d = -7 if param.upper().startswith("L") else 7
            key(r, "rotation_euler", f, 0.0, "BEZIER", index=1)
            key(r, "rotation_euler", f + 8, math.radians(d), "BEZIER", index=1)
        elif action in ("enter", "exit"):
            d = -1 if param.upper().startswith("L") else 1
            x0 = self.ox + self.pos[0]
            far = x0 + d * 2.4
            a, b = (far, x0) if action == "enter" else (x0, far)
            key(r, "location", f, a, "BEZIER", index=0)
            key(r, "location", f + 18, b, "BEZIER", index=0)
            for i in range(4):
                key(r, "location", f + i * 5, 0.0, "BEZIER", index=2)
                key(r, "location", f + i * 5 + 2, 0.05, "BEZIER", index=2)
            key(r, "location", f + 20, 0.0, "BEZIER", index=2)
            self.show(f, pose="walk")
            if action == "enter":
                self.show(f + 19, pose=self._pose_before)
            else:
                self.hide_all(f + 21)
        elif action in ("walk", "run"):
            m = re.match(r"(-?[\d.]+)\s+over\s+(\d+)", param)
            dx, n = (float(m.group(1)), int(m.group(2))) if m else (1.0, 30)
            x0 = self.ox + self.pos[0]
            key(r, "location", f, x0, "BEZIER", index=0)
            key(r, "location", f + n, x0 + dx, "BEZIER", index=0)
            step = 4 if action == "run" else 7
            amp = 0.06 if action == "run" else 0.035
            for i in range(0, n, step):
                key(r, "location", f + i, 0.0, "BEZIER", index=2)
                key(r, "location", f + i + step // 2, amp, "BEZIER", index=2)
            key(r, "location", f + n, 0.0, "BEZIER", index=2)
            if action == "run":
                key(r, "rotation_euler", f, 0.0, "BEZIER", index=1)
                key(r, "rotation_euler", f + 4, math.radians(-10 if dx > 0 else 10), "BEZIER", index=1)
                key(r, "rotation_euler", f + n, 0.0, "BEZIER", index=1)
            key(r, "scale", f, -s if dx < 0 else s, "CONSTANT", index=0)
            self.show(f, pose="walk")
            self.show(f + n, pose=self._pose_before)
            self.pos = (self.pos[0] + dx, self.pos[1])
        elif action == "pose":
            self.show(f, pose=param)
            self._pose_before = param
        elif action == "eyes":
            self.show(f, eyes=param)
        elif action == "mouth":
            self.show(f, mouth=param)
        elif action == "extra":
            self.show(f, extras=(param,))
        elif action == "grow":
            key(r, "scale", f, Vector((-s if self.flip else s, s, s)), "BEZIER")
            key(r, "scale", f + 10, Vector((-s * 1.15 if self.flip else s * 1.15, s * 1.15, s * 1.15)), "BEZIER")
        else:
            print(f"WARN unknown action {action!r} for {self.name}")

    # --- automatic life
    def breathe(self, f0: int, f1: int) -> None:
        f, up = f0, False
        while f <= f1:
            key(self.root, "scale", f, self.scale * (1.007 if up else 1.0), "BEZIER", index=2)
            f += 40
            up = not up

    def blink(self, f0: int, f1: int) -> None:
        if self.state["eyes"] in ("closed", "narrow"):
            return
        f = f0 + self.seed.randint(20, 70)
        while f + 4 < f1:
            cur = self.state["eyes"]
            self.show(f, eyes="closed")
            self.state["eyes"] = cur
            self.show(f + 3, eyes=cur)
            f += self.seed.randint(75, 130)

    def lipsync(self, f0: int, f1: int, words: list[dict], rest_mouth: str) -> None:
        for i, w in enumerate(words):
            ws, we = w["start_frame"] + 1, w["end_frame"] + 1
            if we <= f0 or ws >= f1:
                continue
            ws, we = max(ws, f0), min(we, f1)
            f, k = ws, 0
            while f < we:
                shape = OPEN_MOUTHS[(i + k) % len(OPEN_MOUTHS)] if k % 2 == 0 else "closed"
                self.show(f, mouth=shape)
                f += 3
                k += 1
            nxt = words[i + 1]["start_frame"] + 1 if i + 1 < len(words) else f1 + 99
            if nxt - we > 4:
                self.show(we, mouth=rest_mouth)
        self.state["mouth"] = rest_mouth


# ----------------------------------------------------------------------------- parsing
def parse_characters(text: str) -> list[dict]:
    out = []
    for part in (text or "").split(";"):
        if ":" not in part:
            continue
        name, rest = part.split(":", 1)
        m = re.match(r"\s*([\w/]+)\s*(?:>\s*([\w/]+)\s*\+\s*(\d+))?", rest)
        if not m:
            continue
        at, sc = AT.search(rest), SCALE.search(rest)
        kv = dict(KV.findall(rest))
        out.append({"name": name.strip().lower(), "expr": m.group(1).lower(), "expr2": m.group(2).lower() if m.group(2) else None,
                    "swap_at": int(m.group(3)) if m.group(3) else 0,
                    "pos": (float(at.group(1)), float(at.group(2))) if at else (0.0, 0.0),
                    "flip": "flip" in rest.lower(), "scale": float(sc.group(1)) if sc else 1.0,
                    "speaks": "speaks" in rest.lower(), "n": int(kv.get("n", 0)), "spread": float(kv.get("spread", 2.4)),
                    "rig": (kv.get("rigs") or kv.get("rig") or "sailor").split(",")[0],
                    "rigs": [x for x in (kv.get("rigs") or kv.get("rig") or "sailor").split(",") if x]})
    return out


def expr_triple(expr: str) -> tuple[str, str, str]:
    if "/" in expr:
        p = expr.split("/")
        return (p[0], p[1] if len(p) > 1 else "neutral", p[2] if len(p) > 2 else "closed")
    return EXPR.get(expr, ("idle", "neutral", "closed"))


def parse_acting(text: str) -> list[dict]:
    out = []
    for part in (text or "").split(";"):
        m = re.match(r"\s*([\w]+)\s*\+\s*(\d+)\s+(\w+)\s*(.*)$", part.strip())
        if m:
            out.append({"name": m.group(1).lower(), "at": int(m.group(2)), "action": m.group(3).lower(), "param": m.group(4).strip()})
    return out


def split_callouts(text: str) -> tuple[str, list[dict]]:
    """Pull `callout "TEXT" +N [@x,y,z] [hold K]` tokens (outside (reason) notes) out of a cell.
    Returns (text without them, callouts). Text with no callout is returned unchanged."""
    text = text or ""
    depth, inside = 0, []
    for ch in text:
        depth += ch == "("
        inside.append(depth > 0)
        depth -= ch == ")" and depth > 0
    found, cuts = [], []
    for m in CALLOUT.finditer(text):
        if inside[m.start()]:
            continue
        tail = m.group(3) or ""
        at, uv, hold = CO_AT.search(tail), CO_UV.search(tail), CO_HOLD.search(tail)
        found.append({"text": m.group(1).strip(), "at": int(m.group(2)),
                      "pos": (float(at.group(1)), float(at.group(2)), float(at.group(3))) if at else None,
                      "uv": (float(uv.group(1)), float(uv.group(2))) if uv else None,
                      "hold": int(hold.group(1)) if hold else None})
        cuts.append(m.span())
    for a, b in reversed(cuts):
        text = text[:a] + " " + text[b:]
    return text, found


def shot_callouts(shot: dict) -> list[dict]:
    out = []
    for cell in ("camera", "prop", "callout"):
        out += split_callouts(shot.get(cell, ""))[1]
    return out


def parse_prop(text: str) -> dict | None:
    text = split_callouts(text)[0]
    text = (text or "").strip()
    if not text or text == "-":
        return None
    at, sc = AT.search(text), SCALE.search(text)
    head = re.split(r"[@*\s]", text, 1)[0]
    name, _, variant = head.partition(":")
    return {"name": name.strip().lower(), "variant": variant.strip().lower() or None,
            "pos": (float(at.group(1)), float(at.group(2)), float(at.group(3) or 0)) if at else None,
            "scale": float(sc.group(1)) if sc else None, "text": text.lower()}


def parse_camera(text: str) -> dict:
    text = split_callouts(text)[0] or "MS"
    plain = re.sub(r"\([^)]*\)", " ", text)  # drop (reason) notes before looking for tokens
    words = set(re.findall(r"[a-z]+", plain.lower()))
    fr = re.search(r"\b(WS|MS|MCU|CU|ECU)\b", plain.upper())
    at, aim, pu, do, pa, sh = AT.search(text), AIM.search(text), PUSH.search(text), DOLLY.search(text), PAN.search(text), SHAKE.search(text)
    return {"framing": fr.group(1) if fr else "MS", "framing_given": bool(fr),
            "cont": "cont" in words, "hold": "hold" in words, "creep": "creep" in words, "thru": "thru" in words,
            "has_at": bool(at),
            "pos": (float(at.group(1)), float(at.group(2)), float(at.group(3) or 1.1)) if at else (0.0, -3.6, 1.1),
            "aim": (float(aim.group(1)), float(aim.group(2)), float(aim.group(3))) if aim else None,
            "push": (float(pu.group(1)), float(pu.group(2))) if pu else (1.0, 1.0),
            "push_given": bool(pu),
            "dolly": (float(do.group(1)), float(do.group(2)), float(do.group(3))) if do else None,
            "pan": (float(pa.group(1)), float(pa.group(2))) if pa else None,
            "shake": int(sh.group(1)) if sh else None,
            "land": int(LAND.search(plain).group(1)) if LAND.search(plain) else None}


def look_rotation(loc: Vector, target: Vector, compat=None):
    q = (target - loc).to_track_quat("-Z", "Y")
    return q.to_euler("XYZ", compat) if compat is not None else q.to_euler()


SHAKE_PTS = (0, 1.2, -1.0, 0.7, -0.4, 0)  # degrees of yaw wobble, one point every 2 frames


def shake_delta(frame: int, fs: int) -> float:
    """Yaw wobble (radians) at `frame` for a shake starting at fs; smooth between the points, 0 outside."""
    x = (frame - fs) / 2.0
    if x <= 0 or x >= len(SHAKE_PTS) - 1:
        return 0.0
    i = int(x)
    u = x - i
    u = u * u * (3.0 - 2.0 * u)
    return math.radians(SHAKE_PTS[i] + (SHAKE_PTS[i + 1] - SHAKE_PTS[i]) * u)


def ease_segment(t: float, u0: float, u1: float) -> float:
    """Part [u0,u1] of the Ricks curve, renormalised to 0..1. Chained `cont` shots use it so a move neither
    stops at the end of one shot nor restarts from rest in the next (cont starts at u0=0.4, the peak speed)."""
    e0, e1 = ease_ricks_40(u0), ease_ricks_40(u1)
    return (ease_ricks_40(u0 + (u1 - u0) * t) - e0) / (e1 - e0)


def dump_curve(scene, sid: str, shots: list[dict]) -> None:
    """Print the camera's per-frame speed (metres/frame, lens delta, aim turn) for one shot."""
    shot = next((x for x in shots if x["id"] == sid), None)
    cam = bpy.data.objects.get(f"CAM_{sid}")
    if not shot or not cam:
        print(f"DUMP {sid}: no such shot")
        return
    f0, f1 = shot["start_frame"] + 1, max(shot["end_frame"], shot["start_frame"] + 2)
    pos, lens, rot = [], [], []
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        pos.append(cam.matrix_world.translation.copy())
        lens.append(cam.data.lens)
        rot.append(cam.matrix_world.to_quaternion())
    print(f"DUMP shot {sid} frames {f0}-{f1} first_pos={tuple(round(v, 4) for v in pos[0])} last_pos={tuple(round(v, 4) for v in pos[-1])} "
          f"lens {lens[0]:.3f}->{lens[-1]:.3f}")
    spd = [(pos[i] - pos[i - 1]).length for i in range(1, len(pos))]
    dl = [lens[i] - lens[i - 1] for i in range(1, len(lens))]
    fwd = [q @ Vector((0, 0, -1)) for q in rot]
    ang = [math.degrees(math.atan2(fwd[i].cross(fwd[i - 1]).length, fwd[i].dot(fwd[i - 1]))) for i in range(1, len(fwd))]
    n = len(spd)
    for i in range(n):
        print(f"  f{f0 + i + 1:>5} t={(i + 1) / n:5.1%} speed={spd[i]:.5f} m/f dlens={dl[i]:+.4f} turn={ang[i]:.4f} deg/f")
    for name, series in (("pos", spd), ("lens", [abs(x) for x in dl]), ("turn", ang)):
        if max(series) > 1e-9:
            k = max(range(n), key=lambda j: series[j])
            print(f"  PEAK {name}: step {k + 1}/{n} = {(k + 0.5) / n:.1%} of shot, peak={series[k]:.5f}, last step={series[-1]:.5f} ({series[-1] / series[k]:.1%} of peak)")


def emissive(name: str, rgb, strength: float):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def _ray_at_uv(scene, cam, u: float, v: float, depth: float) -> Vector:
    """World point at normalized camera view (u, v) (bottom-left 0..1) and distance `depth` along camera -Z."""
    frame = cam.data.view_frame(scene=scene)  # [top-right, bottom-right, bottom-left, top-left] in cam local space
    bl, br, tl = frame[2], frame[1], frame[3]
    p_local = bl + (br - bl) * u + (tl - bl) * v
    scale = depth / max(1e-5, -p_local.z)
    return cam.matrix_world @ (p_local * scale)


def make_callout(scene, cam, col, name: str, text: str, world: Vector | None, f_on: int, f_off: int, f_first: int,
                 f_ref: int | None = None, uv: tuple[float, float] | None = None, depth_ref: float | None = None) -> list:
    """Museum-grade dark matte-card 3D callout with warm gold left accent bar, bold uppercase title, optional `|`
    subtitle, arrival-frame depth sizing, and automatic world_to_camera_view IG+Shorts safe-zone clamping."""
    from bpy_extras.object_utils import world_to_camera_view
    f_eval = f_ref if f_ref is not None else min(f_off - 1, f_on + 12)
    scene.frame_set(max(1, f_eval))
    bpy.context.view_layer.update()
    cpos = cam.matrix_world.translation.copy()
    fwd = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    if uv is not None:
        focus_d = depth_ref if depth_ref is not None else (cam.data.dof.focus_distance if cam.data.dof.use_dof else 2.2)
        # Place callout slightly IN FRONT of the subject plane: clears bows/masts while staying razor-sharp in ECU DoF!
        depth = max(0.55, focus_d * 0.93)
        world = _ray_at_uv(scene, cam, uv[0], uv[1], depth)
    else:
        depth = max(0.55, (world - cpos).dot(fwd))
    # Safe-zone clamp at reference frame: keep card cleanly inside X=[0.11..0.81] and Y=[0.46..0.84]
    # (Y=0.84 -> 307px clears 180px Reels header; Y=0.46 -> 1037px clears 1130..1270 caption band!)
    ndc = world_to_camera_view(scene, cam, world)
    u_clamped = min(max(ndc.x, 0.14), 0.78)
    v_clamped = min(max(ndc.y, 0.48), 0.83)
    if abs(u_clamped - ndc.x) > 0.005 or abs(v_clamped - ndc.y) > 0.005:
        world = _ray_at_uv(scene, cam, u_clamped, v_clamped, depth)
        print(f"  CALLOUT_CLAMP {name}: ({ndc.x:.2f},{ndc.y:.2f}) -> ({u_clamped:.2f},{v_clamped:.2f})")

    frame_h = depth * cam.data.sensor_width / cam.data.lens
    size = CALLOUT_FRAC * frame_h / 0.72
    lines = [ln.strip() for ln in re.split(r"\||//", text) if ln.strip()]
    title_str = lines[0].upper()
    sub_str = lines[1].upper() if len(lines) > 1 else ""

    root = new_empty(f"Callout_{name}", col, location=world)
    con = root.constraints.new("COPY_ROTATION")
    con.target = cam
    font_b = bpy.data.fonts.load("C:/Windows/Fonts/arialbd.ttf", check_existing=True)
    font_r = bpy.data.fonts.load("C:/Windows/Fonts/arial.ttf", check_existing=True)
    parts = [root]

    # Title text
    cu = bpy.data.curves.new(f"Callout_{name}_Title", type="FONT")
    cu.body, cu.font, cu.size = title_str, font_b, size
    cu.align_x = cu.align_y = "CENTER"
    cu.extrude = size * 0.008
    t_obj = bpy.data.objects.new(f"Callout_{name}_Title", cu)
    col.objects.link(t_obj)
    t_obj.parent = root
    t_obj.location = (size * 0.14, size * (0.34 if sub_str else 0.0), size * 0.04)
    t_obj.data.materials.append(emissive(f"Mat_Callout_{name}_Title", (1.0, 0.99, 0.96), 1.85))
    t_obj.visible_shadow = False
    parts.append(t_obj)

    sub_obj = None
    if sub_str:
        cs = bpy.data.curves.new(f"Callout_{name}_Sub", type="FONT")
        cs.body, cs.font, cs.size = sub_str, font_r, size * 0.56
        cs.align_x = cs.align_y = "CENTER"
        cs.extrude = size * 0.006
        sub_obj = bpy.data.objects.new(f"Callout_{name}_Sub", cs)
        col.objects.link(sub_obj)
        sub_obj.parent = root
        sub_obj.location = (size * 0.14, -size * 0.42, size * 0.04)
        sub_obj.data.materials.append(emissive(f"Mat_Callout_{name}_Sub", (0.98, 0.84, 0.46), 1.55))
        sub_obj.visible_shadow = False
        parts.append(sub_obj)

    bpy.context.view_layer.update()
    # Fit dark matte card tightly to actual evaluated text bounds (zero guesswork!)
    xs, ys = [], []
    for o in [t_obj] + ([sub_obj] if sub_obj else []):
        for c in o.bound_box:
            p_r = Vector(c) + o.location
            xs.append(p_r.x)
            ys.append(p_r.y)
    pad_x, pad_y = size * 0.46, size * 0.34
    bar_w = size * 0.16
    x0, x1 = min(xs) - pad_x - bar_w, max(xs) + pad_x
    y0, y1 = min(ys) - pad_y, max(ys) + pad_y
    w_card, h_card = max(size * 1.4, x1 - x0), max(size * 1.1, y1 - y0)
    cx_card, cy_card = (x0 + x1) / 2.0, (y0 + y1) / 2.0

    # Matte slate card plane behind text
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 0))
    bg = bpy.context.active_object
    bg.name = f"Callout_{name}_Card"
    bg.scale = (w_card, h_card, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    move_to(bg, col)
    bg.parent = root
    bg.location = (cx_card, cy_card, 0.0)
    bg.data.materials.append(emissive(f"Mat_Callout_{name}_Card", (0.015, 0.020, 0.030), 0.92))
    bg.visible_shadow = False
    parts.append(bg)

    # Warm gold left accent bar
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 0))
    bar = bpy.context.active_object
    bar.name = f"Callout_{name}_Bar"
    bar.scale = (bar_w, h_card, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    move_to(bar, col)
    bar.parent = root
    bar.location = (x0 + bar_w * 0.5, cy_card, size * 0.02)
    bar.data.materials.append(emissive(f"Mat_Callout_{name}_Bar", (0.96, 0.78, 0.34), 1.55))
    bar.visible_shadow = False
    parts.append(bar)

    # Second-pass corner check across f_on+4, f_eval, f_off-1 so no card corner ever leaves IG safe bounds
    bpy.context.view_layer.update()
    for f_chk in (min(f_off - 1, f_on + 4), f_eval, max(f_on, f_off - 1)):
        scene.frame_set(max(1, f_chk))
        bpy.context.view_layer.update()
        us, vs = [], []
        for c in bg.bound_box:
            co = world_to_camera_view(scene, cam, bg.matrix_world @ Vector(c))
            us.append(co.x)
            vs.append(co.y)
        du = (0.08 - min(us)) if min(us) < 0.08 else ((0.85 - max(us)) if max(us) > 0.85 else 0.0)
        dv = (0.43 - min(vs)) if min(vs) < 0.43 else ((0.87 - max(vs)) if max(vs) > 0.87 else 0.0)
        if abs(du) > 0.005 or abs(dv) > 0.005:
            cur_ndc = world_to_camera_view(scene, cam, root.location)
            d_now = max(0.55, (root.location - cam.matrix_world.translation).dot(cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))))
            root.location = _ray_at_uv(scene, cam, cur_ndc.x + du, cur_ndc.y + dv, d_now)
            bpy.context.view_layer.update()
            print(f"  CALLOUT_NUDGE {name} f{f_chk}: du={du:+.2f} dv={dv:+.2f}")

    if f_first < f_on:
        set_hidden(parts, 1, True)
    set_hidden(parts, f_first, True)
    set_hidden(parts, f_on, False)
    for f, sc in ((f_on, 0.01), (f_on + 2, 1.08), (f_on + 4, 1.0)):
        key(root, "scale", f, Vector((sc,) * 3), "BEZIER")
    set_hidden(parts, f_off, True)
    return parts


# ----------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--out")
    ap.add_argument("--dump-curve", help="shot id(s), comma separated: print the camera per-frame speed after building")
    args = ap.parse_args(argv_after_dashes())
    ep = Path(args.episode).resolve()
    data = json.loads((ep / "shots.json").read_text(encoding="utf-8"))
    shots = data["shots"]
    words = json.loads((ep / "captions" / "voice.json").read_text(encoding="utf-8"))["words"]
    out = Path(args.out) if args.out else ep / "out" / "episode.blend"
    out.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_eevee_vertical(scene, fps=30, samples=24)
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.022, 0.03, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
    scene.world = world
    # Reflection environment (opt-in, episode.json "metal_env": true). Without ray tracing metal only mirrors the world,
    # so in the near-black interior world silver and gilt rendered black, and under the blue exterior world silver
    # rendered blue (ep04 framing sheet). Camera rays keep the keyed Background; every other ray (the world probe that
    # lights and is mirrored) sees a keyed vertical gradient EnvBottom -> EnvTop when EnvOn is 1.
    metal_env = bool(json.loads((ep / "episode.json").read_text(encoding="utf-8")).get("metal_env")) if (ep / "episode.json").exists() else False
    env_nodes = None
    if metal_env:
        nt = world.node_tree
        bg0 = nt.nodes["Background"]
        outn = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.35, 0.75
        mr.interpolation_type = "SMOOTHSTEP"
        # Boost mid-horizon reflection band so front-facing silver bezels & lids catch luminous rim highlights
        pw = nt.nodes.new("ShaderNodeMath")
        pw.operation = "POWER"
        pw.inputs[1].default_value = 0.58  # lifts Z~0 horizon from 0.25 -> ~0.68 of EnvTop
        top, bot = nt.nodes.new("ShaderNodeRGB"), nt.nodes.new("ShaderNodeRGB")
        top.name, bot.name = "EnvTop", "EnvBottom"
        mixc = nt.nodes.new("ShaderNodeMix")
        mixc.data_type = "RGBA"
        bg1 = nt.nodes.new("ShaderNodeBackground")
        bg1.name = "EnvBG"
        on = nt.nodes.new("ShaderNodeValue")
        on.name = "EnvOn"
        lp = nt.nodes.new("ShaderNodeLightPath")
        notcam = nt.nodes.new("ShaderNodeMath")
        notcam.operation = "SUBTRACT"
        notcam.inputs[0].default_value = 1.0
        fac = nt.nodes.new("ShaderNodeMath")
        fac.operation = "MULTIPLY"
        mixs = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Incoming"], sep.inputs["Vector"])  # world shader: Incoming = -view direction
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], pw.inputs[0])
        nt.links.new(pw.outputs[0], mixc.inputs["Factor"])
        nt.links.new(bot.outputs[0], mixc.inputs["A"])
        nt.links.new(top.outputs[0], mixc.inputs["B"])
        nt.links.new(mixc.outputs["Result"], bg1.inputs["Color"])
        nt.links.new(lp.outputs["Is Camera Ray"], notcam.inputs[1])
        nt.links.new(notcam.outputs[0], fac.inputs[0])
        nt.links.new(on.outputs[0], fac.inputs[1])
        nt.links.new(fac.outputs[0], mixs.inputs["Fac"])
        nt.links.new(bg0.outputs[0], mixs.inputs[1])
        nt.links.new(bg1.outputs[0], mixs.inputs[2])
        nt.links.new(mixs.outputs[0], outn.inputs["Surface"])
        env_nodes = (on, top, bot)
    scene.frame_start, scene.frame_end = 1, int(data["total_frames"])

    set_offsets: dict[str, float] = {}
    for s in shots:
        if s["set"] and s["set"] not in set_offsets:
            set_offsets[s["set"]] = build_set(s["set"], len(set_offsets))

    chars_col, props_col, cams_col = link_collection("CHARACTERS"), link_collection("PROPS"), link_collection("CAMERAS")
    rigs: dict[tuple[str, str], list[Rig]] = {}
    props: dict[tuple[str, str], Prop] = {}

    def rigs_for(set_name: str, c: dict) -> list[Rig]:
        k = (set_name, c["name"])
        if k not in rigs:
            if c["n"]:
                rigs[k] = []
                for i in range(c["n"]):  # cycle the rig list so adjacent copies differ
                    rn = c["rigs"][i % len(c["rigs"])]
                    rdir = rig_dir(ep, rn) or rig_dir(ep, "sailor")
                    rigs[k].append(Rig(rn, rdir, set_name, set_offsets[set_name], chars_col, tag=f"#{c['name']}{i}"))
            else:
                rdir = rig_dir(ep, c["name"])
                if rdir:
                    rigs[k] = [Rig(c["name"], rdir, set_name, set_offsets[set_name], chars_col)]
                else:
                    print(f"WARN: no rig for {c['name']}")
                    rigs[k] = []
            for r in rigs[k]:
                r.hide_all(1)
        return rigs[k]

    for s in shots:
        for c in parse_characters(s["character"]):
            rigs_for(s["set"], c)
        p = parse_prop(s["prop"])
        if p and (s["set"], p["name"]) not in props:
            props[(s["set"], p["name"])] = Prop(p["name"], s["set"], set_offsets[s["set"]], props_col)
            set_hidden([o for _, o in props[(s["set"], p["name"])].objects], 1, True)

    prev_prop = None
    for s in shots:
        f0, f1 = s["start_frame"] + 1, s["end_frame"]
        chars = parse_characters(s["character"])
        wanted = {(s["set"], c["name"]) for c in chars}
        for k, members in rigs.items():
            if k not in wanted:
                for r in members:
                    r.hide_all(f0)
        for c in chars:
            members = rigs_for(s["set"], c)
            pose, eyes, mouth = expr_triple(c["expr"])
            n = len(members)
            for i, r in enumerate(members):
                x = c["pos"][0] + (c["spread"] * (i / (n - 1) - 0.5) if n > 1 else 0.0)
                sc = c["scale"] * (0.85 + 0.15 * r.seed.random() if n > 1 else 1.0)
                r.place(f0, x, c["pos"][1] + (r.seed.random() * 0.3 if n > 1 else 0.0), c["flip"], sc)
                r.show(f0, pose, eyes, mouth)
                r.remember_pose()
                if c["expr2"] and c["swap_at"] > 0:
                    p2, e2, m2 = expr_triple(c["expr2"])
                    r.show(f0 + c["swap_at"], p2, e2, m2)
                    r._pose_before = p2
                    if c["expr2"] in ("shock", "scared"):
                        r.act(f0 + c["swap_at"], "bounce", "", f1)
                r.breathe(f0, f1)
                r.blink(f0, f1)
                if c["name"] == "narrator" or c["speaks"]:
                    r.lipsync(f0, f1, words, mouth)
        for a in parse_acting(s.get("acting", "")):
            members = rigs.get((s["set"], a["name"]), [])
            for r in members:
                stagger = r.seed.randint(0, 6) if len(members) > 1 else 0
                r.act(f0 + a["at"] + stagger, a["action"], a["param"], f1)
        p = parse_prop(s["prop"])
        if p:
            mh = re.search(r"hold=([\w]+)", p["text"])
            if mh and rigs.get((s["set"], mh.group(1))):
                p["pos"] = rigs[(s["set"], mh.group(1))][0].hand_world()
            pk = (s["set"], p["name"])
            props[pk].apply(s, p)
            if not (parse_camera(s["camera"])["cont"] and prev_prop == pk):  # new take or a gap: hold, no glide
                props[pk].cut_frames.add(s["start_frame"] + 1)
        prev_prop = (s["set"], p["name"]) if p else None
        for k, pr in props.items():  # props from other sets stay hidden; same-set props keep their last state
            if k[0] == s["set"] and (not p or k[1] != p["name"]):
                pass

    for pr in props.values():  # Blender 5 -b ignores keyframe_new_interpolation_type: force the holds
        for fc in fcurves_of(pr.root):
            if fc.data_path in ("location", "rotation_euler", "scale"):
                kps = sorted(fc.keyframe_points, key=lambda k: k.co.x)
                for a, b in zip(kps, kps[1:]):
                    if int(round(b.co.x)) in pr.cut_frames:
                        a.interpolation = "CONSTANT"

    prev_pose: dict | None = None  # where the previous shot's camera ended (for `cont`)
    cont_ok = [i > 0 and shots[i]["set"] == shots[i - 1]["set"] and parse_camera(shots[i]["camera"])["cont"] for i in range(len(shots))]
    for si, s in enumerate(shots):
        ox = set_offsets[s["set"]]
        cam_spec = parse_camera(s["camera"])
        f0, f1 = s["start_frame"] + 1, max(s["end_frame"], s["start_frame"] + 2)
        cont = cam_spec["cont"]
        if cont and (prev_pose is None or prev_pose["set"] != s["set"]):
            why = "first shot" if prev_pose is None else f"previous shot is in set '{prev_pose['set']}', this one in '{s['set']}'"
            print(f"WARN: shot {s['id']}: 'cont' is invalid ({why}); falling back to a cut")
            cont = False
        framing = prev_pose["framing"] if cont and not cam_spec["framing_given"] else cam_spec["framing"]  # bare cont inherits framing
        base = LENS[framing]
        next_cont = si + 1 < len(shots) and cont_ok[si + 1]
        u0 = 0.4 if cont else (0.25 if cam_spec.get("thru") else 0.0)   # cont: start at peak speed; thru: already moving
        # followed by a cont: leave at peak speed instead of settling; `thru` = cut on motion (exit at ~60% of the
        # curve, still moving) for a move that ends on a hard cut, e.g. a dark travel that would read as a freeze
        u1 = 0.4 if next_cont else (0.6 if cam_spec.get("thru") else 1.0)
        if cont and next_cont:
            u0, u1 = 0.3, 0.5
        ease = lambda t: ease_segment(t, u0, u1) if (u0, u1) != (0.0, 1.0) else ease_ricks_40(t)  # noqa: E731
        loc = Vector((ox + cam_spec["pos"][0], cam_spec["pos"][1], cam_spec["pos"][2]))
        bpy.ops.object.camera_add(location=loc, rotation=(math.radians(87), 0, 0))
        cam = bpy.context.active_object
        cam.name = f"CAM_{s['id']}"
        move_to(cam, cams_col)
        aim = Vector((ox + cam_spec["aim"][0], cam_spec["aim"][1], cam_spec["aim"][2])) if cam_spec["aim"] else loc + Vector((0, 4, -0.2))
        if cont and not cam_spec["has_at"]:
            loc = prev_pose["loc"].copy()
        if cont and not cam_spec["aim"]:
            aim = prev_pose["aim"].copy()  # no `>`: keep looking at the previous aim point
        # start / end poses (arrival pose = this row's own @pos >aim FRAMING)
        a, b = cam_spec["push"]
        loc0, aim0, lens0 = loc.copy(), aim.copy(), base * a
        loc1 = loc + Vector(cam_spec["dolly"]) if cam_spec["dolly"] else loc.copy()
        aim1 = aim + Vector((cam_spec["pan"][0], 0, cam_spec["pan"][1])) if cam_spec["pan"] else aim.copy()
        lens1 = base * b
        creeping = False
        if cont:
            loc0, aim0, lens0 = prev_pose["loc"].copy(), prev_pose["aim"].copy(), prev_pose["lens"]
            if not cam_spec["push_given"] and framing == prev_pose["framing"]:
                lens1 = lens0  # same framing: keep the (possibly crept) lens, no zoom-out
        else:
            explicit = bool(cam_spec["dolly"] or cam_spec["pan"] or cam_spec["push_given"])
            if (cam_spec["creep"] and not cam_spec["push_given"]) or (not explicit and not cam_spec["hold"]):
                lens0, lens1, creeping = base * CREEP[0], base * CREEP[1], True
        moving = (loc1 - loc0).length > 1e-9 or (aim1 - aim0).length > 1e-9 or creeping
        # land +N: the move completes at fl, then hold the arrival pose and creep the lens for the rest of the row
        fl, creep_after = f1, False
        if cam_spec["land"] is not None and not creeping:
            n_row = f1 - f0
            if cam_spec["land"] > n_row:
                print(f"WARN: shot {s['id']}: land +{cam_spec['land']} is longer than the row ({n_row} frames); using {n_row}")
            fl = f0 + min(max(cam_spec["land"], 12), n_row)
            creep_after = fl < f1 and not cam_spec["hold"]
        lens_moving = abs(lens1 - lens0) > 1e-6 or creep_after
        moving = moving or creep_after
        if fl < f1:
            u1 = 1.0  # a landed move settles to rest; no chained exit speed

        # A `cont` row starts at the previous row's end pose, and that pose is already on screen as the previous row's
        # last frame; starting this row at t=0 rendered the same camera position twice (a one-frame stall at every
        # join, ep03 v3 frames 1504/1505). cont rows therefore start one step into their curve (t reaches 1.0 on the
        # landing frame as before).
        off = 1 if cont else 0

        def eo(f: int) -> float:  # eased progress of the move at frame f (1.0 once landed)
            return 1.0 if f >= fl else ease((f - f0 + off) / (fl - f0 + off))

        # The creep runs over the WHOLE row (linear, from f0), overlapping the eased move, so the camera never has zero
        # speed: not at the cut (eased move starts at rest) and not in the settle before/after the landing word. v3 of
        # ep03 had 0.5 s mpdecimate freezes exactly there (x-ray shot 05 frames 318-332, seabed 22/23).
        def creep_k(f: int) -> float:  # lens multiplier of the creep (linear: a creep is a constant drift)
            return 1.0 + (CREEP[1] - 1.0) * ((f - f0 + off) / (f1 - f0 + off)) if creep_after and f1 > f0 else 1.0

        def creep_d(f: int) -> float:  # 0..1 progress of the slow dolly-in that accompanies every creep
            if (creeping or creep_after) and f1 > f0:
                return (f - f0 + off) / (f1 - f0 + off)  # linear: constant speed, never a static frame
            return 0.0
        fs = f0 + cam_spec["shake"] if cam_spec["shake"] is not None else None
        shake_frames = {f for f in range(fs, fs + 2 * len(SHAKE_PTS)) if f0 <= f <= f1} if fs is not None else set()
        key_frames = list(range(f0, f1 + 1)) if moving else sorted({f0} | shake_frames)
        rot_prev = look_rotation(loc0, aim0)
        cam.rotation_euler = rot_prev
        for f in key_frames:
            e = eo(f)
            loc_t, aim_t = loc0 + (loc1 - loc0) * e, aim0 + (aim1 - aim0) * e
            loc_t = loc_t + (aim_t - loc_t) * (CREEP_DOLLY * creep_d(f))  # creep = slow dolly toward the aim
            rot = look_rotation(loc_t, aim_t, rot_prev)
            rot_prev = rot.copy()
            if fs is not None:
                rot.z += shake_delta(f, fs)
            key(cam, "location", f, loc_t, "LINEAR")
            key(cam, "rotation_euler", f, rot, "LINEAR")
        if lens_moving:
            for f in range(f0, f1 + 1):
                lp = ((f - f0) / (f1 - f0) if creeping and f1 > f0 else eo(f))  # creeping rows drift linearly
                key(cam.data, "lens", f, (lens0 + (lens1 - lens0) * lp) * creep_k(f), "LINEAR")
        else:
            key(cam.data, "lens", f0, lens0, "LINEAR")
            key(cam.data, "lens", f1, lens1, "LINEAR")
        chars = parse_characters(s["character"])
        p = parse_prop(s["prop"])
        focus_pt = None
        if chars and framing != "ECU" and rigs.get((s["set"], chars[0]["name"])):
            focus_pt = rigs[(s["set"], chars[0]["name"])][0].face
        elif p:
            focus_pt = props[(s["set"], p["name"])].focus_at.get(s["id"], props[(s["set"], p["name"])].focus)
        pdof = prev_pose["dof"] if cont else None  # (focus_distance, fstop) the previous camera ended on
        dof_end = None
        if focus_pt is not None or pdof:
            cam.data.dof.use_dof = True
            fst = FSTOP[framing]
            frames = list(range(f0, f1 + 1)) if (moving or (cont and pdof)) else [f0]
            for f in frames:
                e = eo(f)
                if focus_pt is not None:
                    d_now = (focus_pt - (loc0 + (loc1 - loc0) * e)).length  # focus follows the moving camera
                    d, fv = (pdof[0] + (d_now - pdof[0]) * e, pdof[1] + (fst - pdof[1]) * e) if pdof else (d_now, fst)
                else:
                    d, fv = pdof
                cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = d, fv
                cam.data.keyframe_insert("dof.focus_distance", frame=f)
                cam.data.keyframe_insert("dof.aperture_fstop", frame=f)
            dof_end = (d, fv)
        loc_end = loc1 + (aim1 - loc1) * (CREEP_DOLLY * creep_d(f1))
        prev_pose = {"set": s["set"], "loc": loc_end, "aim": aim1.copy(), "lens": lens1 * (CREEP[1] if creep_after else 1.0), "framing": framing, "dof": dof_end}
        marker = scene.timeline_markers.new(f"S{s['id']}", frame=f0)
        marker.camera = cam
        print(f"shot {s['id']}: {cam_spec['framing']} {f0}-{f1} {s['set']} chars={[c['name'] + ':' + c['expr'] for c in chars]} "
              f"prop={p['name'] if p else '-'} dolly={cam_spec['dolly']} cont={cont} creep={creeping} acts={len(parse_acting(s.get('acting', '')))}")
    # One set's lights at a time. Every set is appended into this one scene and SUN lights are infinite, so without
    # this the harbour, sea and deck suns (three different directions) lit every set at once, museum and seabed too.
    set_lights = {n: [o for o in bpy.data.collections[f"SET_{n}"].all_objects if o.type == "LIGHT"]
                  for n in set_offsets if f"SET_{n}" in bpy.data.collections}
    for s in shots:
        for n, lights in set_lights.items():
            set_hidden(lights, s["start_frame"] + 1, n != s["set"])
    # Set isolation (second line of defence against z-fighting between neighbouring sets): per shot, hide every
    # mesh/curve of the other sets and show the shot's own. Props/characters key their own visibility.
    set_geo = {n: [o for o in bpy.data.collections[f"SET_{n}"].all_objects if o.type in {"MESH", "CURVE"}]
               for n in set_offsets if f"SET_{n}" in bpy.data.collections}
    for s in shots:
        for n, geo in set_geo.items():
            set_hidden(geo, s["start_frame"] + 1, n != s["set"])
    # Sky fill: exterior sets (those with a SkyDome) get a cool blue world so shade, water and metal pick up sky
    # (the dark world made water and brass read black/grey); interiors keep the dark world. Keyed per shot.
    exterior = {n for n in set_offsets if f"SET_{n}" in bpy.data.collections
                and any(o.name.startswith("SkyDome") for o in bpy.data.collections[f"SET_{n}"].all_objects)}
    bg = world.node_tree.nodes["Background"]
    for s in shots:
        ext = s["set"] in exterior
        bg.inputs["Color"].default_value = (0.32, 0.48, 0.80, 1) if ext else (0.02, 0.022, 0.03, 1)
        bg.inputs["Strength"].default_value = 0.4 if ext else 0.5
        bg.inputs["Color"].keyframe_insert("default_value", frame=s["start_frame"] + 1)
        bg.inputs["Strength"].keyframe_insert("default_value", frame=s["start_frame"] + 1)
        if env_nodes:
            has_sky = any(o.name.startswith("Sky") for o in bpy.data.collections[f"SET_{s['set']}"].all_objects)                 if f"SET_{s['set']}" in bpy.data.collections else False
            env = ENV_SETS.get(s["set"], None if has_sky else ENV_INTERIOR)  # dusk domes (Sky_Storm) keep the plain world
            if env and not ext:
                bg.inputs["Color"].default_value = (0.045, 0.030, 0.020, 1)  # what the camera sees past an open wall: warm dark
                bg.inputs["Color"].keyframe_insert("default_value", frame=s["start_frame"] + 1)
            env_nodes[0].outputs[0].default_value = 1.0 if env else 0.0
            env_nodes[1].outputs[0].default_value = (*(env[0] if env else (0, 0, 0)), 1)
            env_nodes[2].outputs[0].default_value = (*(env[1] if env else (0, 0, 0)), 1)
            for n in env_nodes:
                n.outputs[0].keyframe_insert("default_value", frame=s["start_frame"] + 1)
    if world.node_tree.animation_data and world.node_tree.animation_data.action:
        for fc in fcurves_of(world.node_tree):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    # generic callouts (v4): after the camera loop because they face and are sized for the row's camera
    for s in shots:
        cos = shot_callouts(s)
        cam = bpy.data.objects.get(f"CAM_{s['id']}")
        if not cos or not cam:
            continue
        f0, f1 = s["start_frame"] + 1, s["end_frame"]
        ox = set_offsets[s["set"]]
        spec, p = parse_camera(s["camera"]), parse_prop(s["prop"])
        for i, co in enumerate(cos):
            if co.get("uv"):
                world = None
            elif co["pos"]:
                world = Vector((ox + co["pos"][0], co["pos"][1], co["pos"][2]))
            else:  # just above the aim point (or the prop focus)
                base_pt = Vector((ox + spec["aim"][0], spec["aim"][1], spec["aim"][2])) if spec["aim"] else                     (props[(s["set"], p["name"])].focus_at.get(s["id"], props[(s["set"], p["name"])].focus) if p else Vector((ox, 0.0, 1.4)))
                world = base_pt + Vector((0, 0, 0.25))
            f_on = min(f1, f0 + co["at"])
            f_off = min(f1 + 1, f_on + co["hold"]) if co["hold"] else f1 + 1
            f_land = f0 + min(max(spec["land"], 12), f1 - f0) if spec["land"] is not None else (f_on + f_off) // 2
            f_ref = min(f_off - 1, max(f_on, f_land))
            make_callout(scene, cam, link_collection("CALLOUTS"), f"{s['id']}_{i}", co["text"], world, f_on, f_off, f0,
                         f_ref=f_ref, uv=co.get("uv"))
            print(f"CALLOUT shot {s['id']} {co['text']!r} frames {f_on}-{f_off} ref={f_ref}")
    scene.frame_set(1)
    # x-ray hull beat (prop variant "xray"): runs after the camera loop because the callout cards are placed in that
    # shot's camera view. See studio/scripts/xray_shot.py.
    from xray_shot import apply_xray, word_frames_from_voice
    for s in shots:
        p = parse_prop(s["prop"])
        if p and p.get("variant") == "xray":
            f0, f1 = s["start_frame"] + 1, s["end_frame"]
            mk = scene.timeline_markers.get(f"S{s['id']}")
            water = next((o.name for o in bpy.data.objects if o.name.startswith("Sea_Water")), "Sea_Water")
            apply_xray(scene, f"{p['name']}__xray", f0, f1, word_frames_from_voice(words, f0, f1),
                       camera=mk.camera if mk else None, water=water, root=props[(s["set"], p["name"])].root)
            print(f"XRAY applied on shot {s['id']} frames {f0}-{f1} (water={water})")
    scene.camera = bpy.data.objects.get(f"CAM_{shots[0]['id']}")
    for sid in [x.strip() for x in (args.dump_curve or "").split(",") if x.strip()]:
        dump_curve(scene, sid, shots)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    n_rigs = sum(len(v) for v in rigs.values())
    print(f"SCENE_OK {out} ({len(shots)} shots, {n_rigs} rigs, {len(props)} props, {len(set_offsets)} sets)")


if __name__ == "__main__":
    main()
