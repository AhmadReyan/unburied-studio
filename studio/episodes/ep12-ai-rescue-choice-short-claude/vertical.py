"""Film shots (LF05) seen by a tall camera, 1080x1920. The film's own shot code runs unchanged; only the lens is made wider and moved on its axis.
  blender -b -P vertical.py -- still s01:8,60,130 s04:50         half-size stills -> review/
  blender -b -P vertical.py -- anim s01 [first last]              finals -> out/frames/<shot>/0001.png (resumable)
FRAMING: share of the film picture's width that stays visible, shift x, shift y (in picture widths; minus y = the picture moves up), at the first and the last frame."""
import importlib, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.abspath(os.environ.get("SHORT", HERE)); LF = os.path.join(HERE, "..", "..", "longform", "lf05-ai-superintelligence-agy", "blender"); sys.path.insert(0, os.path.abspath(LF))
import bpy, kit, shotlib
FRAMING = {"s02b": ("shots_lab", (.50, .0, -.02), (.46, -.03, -.20)), "s01": ("shots_lab", (.90, .0, -.10), (.86, -.01, -.10)), "s02a": ("shots_lab", (.72, .09, -.02), (.74, .15, -.02)), "s04": ("shots_lab", (.84, .0, -.08), (.85, .0, -.08))}
if os.path.exists(os.path.join(EP, "framing.json")): FRAMING = json.load(open(os.path.join(EP, "framing.json")))      # the other shorts: SHORT=<episode folder>
def follow(K, f):
    """keys [frame, width share, middle of the picture 0..1, shift y]: the tall camera follows a subject, softened over 13 frames"""
    def at(t):
        t = min(max(t, K[0][0]), K[-1][0]); i = next((n for n in range(len(K) - 1) if t <= K[n + 1][0])); p, q = K[i], K[i + 1]; v = (t - p[0]) / (q[0] - p[0]); return [m + (n - m) * v for m, n in zip(p[1:], q[1:])]
    k, c, y = (sum(z) / 13 for z in zip(*[at(f + d) for d in range(-6, 7)])); return k, (c - .5) / k, y
def build(sid):
    m, a, b, *x = FRAMING[sid]; importlib.import_module(m); s = shotlib.SHOTS[sid]; F = x[0] if x else s["frames"];   # a fourth value = a longer shot, for the end card
    kit.reset(); sc = bpy.context.scene
    sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, F; e = s["fn"](kit.collection("shot"), F); shotlib._eevee()
    c = sc.camera.data; w = c.sensor_width; c.sensor_fit = "HORIZONTAL"
    def go(f, path, size, n):
        sc.frame_set(f); u = shotlib.ease((f - 1) / max(1, F - 1)); k, x, y = follow(a, f) if isinstance(a[0], list) else [p + (q - p) * u for p, q in zip(a, b)]; c.sensor_width = w * k; c.shift_x, c.shift_y = x, y
        kit.render(path.replace("\\", "/"), *size, n, e)
    return go, F
mode, *rest = sys.argv[sys.argv.index("--") + 1:]
if mode == "still":
    for it in rest:
        sid, fr = it.split(":"); go, _ = build(sid)
        for f in map(int, fr.split(",")): go(f, os.path.join(EP, "review", f"v_{sid}_{f:04d}"), (540, 960), 8)
else:
    sid = rest[0]; go, F = build(sid); d = os.path.join(EP, "out", "frames", sid); os.makedirs(d, exist_ok=True)
    for f in range(int(rest[1]) if len(rest) > 1 else 1, (int(rest[2]) if len(rest) > 2 else F) + 1):
        p = os.path.join(d, f"{f:04d}.png")
        if os.path.exists(p) and os.path.getsize(p) > 20000: continue
        go(f, p[:-4] + ".tmp", (1080, 1920), 12); os.replace(p[:-4] + ".tmp.png", p)
print("ALL_OK")
