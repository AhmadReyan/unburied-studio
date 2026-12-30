"""Pictures that AETHER's faceplate mirrors (LF05). Owner: aether. Output: out/refl/ (not in git, made again with these commands, about 5 minutes):
    ../../.venv/Scripts/python.exe blender/refl_aether.py                      writing.png (unreadable script for the glass in s18), num/0001.png ... (years and percentages of s40)
    run_blender.py blender/refl_aether.py boat people                          boat/0001.png ... (s07, 205 frames), people/0001.png ... (s42, 142 frames)"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "refl"))
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1., max(0., (x - a) / (b - a))))


def writing():
    """Red = ink, green = moment at which that spot is written (0..1). Invented loops, no letters."""
    from PIL import Image, ImageDraw, ImageFilter
    import numpy as np
    W, H, N = 2048, 2048, 13; R = random.Random(7); ink = Image.new("L", (W * 2, H * 2), 0); d = ImageDraw.Draw(ink); order = np.zeros((H, W), np.float32); lh = H / (N + 1.2); ends = [.93, .88, .95, .61, 0, .91, .86, .94, .90, .42, 0, .89, .70]; tot = sum(ends); done = 0.
    for r in range(N):
        y0 = lh * (r + 1.05); x = W * .05; xe = W * (.05 + .90 * ends[r]); a, b = int(y0 - lh * .62), int(y0 + lh * .38); xs = np.clip((np.arange(W) - W * .05) / (W * .9), 0, max(ends[r], .001)); order[a:b] = (done + xs) / tot; done += ends[r]
        while x < xe:
            n = R.randint(2, 8); wx = x; P = []; ph = R.random() * 6
            for k in range(n * 14):
                u = k / 14; amp = lh * (.15 + .10 * (R.random() < .02)); tall = lh * .20 * max(0, math.sin(u * 2.3 + ph)) ** 6; low = lh * .16 * max(0, math.sin(u * 1.7 + ph * 2)) ** 8
                P.append((wx + u * lh * .20 + math.sin(u * 6.283) * lh * .055, y0 - amp * (.5 - .5 * math.cos(u * 6.283)) - tall + low))
            P = [p for p in P if p[0] < xe]
            for p, q in zip(P, P[1:]): s = (q[1] - p[1]); d.line((p[0] * 2, p[1] * 2, q[0] * 2, q[1] * 2), fill=255, width=int(7 + 5 * (s > 0)))
            x = wx + n * lh * .20 + lh * .22
    ink = ink.resize((W, H), Image.LANCZOS); Image.merge("RGB", (ink, Image.fromarray((order * 255).astype("uint8")), ink.filter(ImageFilter.GaussianBlur(14)))).save(os.path.join(OUT, "writing.png"))


def numbers():
    """382 frames, the length of s40. Rows of figures drift by; from 'a hundred years' the year runs from 2034 to 2134, then 4 %, 3 % and a value that never reaches 0."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    W, H = 1200, 675; os.makedirs(os.path.join(OUT, "num"), exist_ok=True); F = lambda s: ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", s); small, big, mid = F(34), F(300), F(210); R = random.Random(3)
    rows = [("   ".join(f"{R.randint(0, 99999):05d}" if R.random() < .5 else f"{R.random() * 9:.3f}" for _ in range(60)), R.uniform(1.6, 3.8) * (1 if i % 2 else -1), R.uniform(.35, .8)) for i in range(11)]; warm, cool = (255, 196, 110), (150, 225, 255)
    say = [(253, "4%"), (282, "3%"), (296, "0.7%"), (304, "0.08%"), (311, "0.003%"), (318, "0.0001%")]
    for f in range(1, 383):
        g = sm(255, 318, f); col = tuple(int(a + (b - a) * g) for a, b in zip(cool, warm)); im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im); dim = 1 - .72 * sm(188, 200, f)
        for i, (t, v, k) in enumerate(rows): x = -1500 + (f * v) % 1100 - (0 if v > 0 else -300); d.text((x, 18 + i * 59), t, font=small, fill=tuple(int(q * min(1., k * 1.5) * dim) for q in col))
        t = None
        if 194 <= f < 250: t, fo, a, w = str(2034 + round(100 * sm(203, 238, f))), big, sm(194, 200, f) * (1 - sm(245, 250, f)), 0.
        for k, (a0, txt) in enumerate(say):
            if f >= a0 and (k + 1 == len(say) or f < say[k + 1][0]): t, fo, a, w = txt, big if len(txt) < 5 else mid, (.45 if k else 0.) + (.55 if k else 1.) * sm(a0 - 1, a0 + 4, f), (1 - sm(a0, a0 + 9, f)) * 70
        if t: d.text((W / 2 + w, H / 2 - 10), t, font=fo, anchor="mm", fill=tuple(int(q * a) for q in col))
        glow = im.filter(ImageFilter.GaussianBlur(9)); Image.blend(im, Image.eval(glow, lambda q: min(255, int(q * 1.6))), .35).save(os.path.join(OUT, "num", f"{f:04d}.png"))


def _run(name, F, w, h, exp, n=6):
    import bpy, kit, shotlib
    shotlib._eevee(); sc = bpy.context.scene; os.makedirs(os.path.join(OUT, name), exist_ok=True)
    for f in range(1, F + 1): sc.frame_set(f); kit.render(os.path.join("..", "out", "refl", name, f"{f:04d}"), w, h, n, exp)
def boat():
    """The speedboat of chapter 2 crosses from right to left (the face mirrors it) ; from frame 140 it stays in the middle of the picture, large, until the cut."""
    import kit, fx, bpy, build_world as W
    kit.reset(); bpy.context.scene.render.fps = 30; c = kit.collection("shot"); h = W.harbor(c); B = W.Boat(c, "red"); B.run(W.race_path(0.), 1, 11., 78 - 11 * 151 / 30); fx.finish(**h.grade); fx.reflections(.3); cm = kit.camera((1.5, -17., 2.3), (0, 0, 1.6), 30); cm.rotation_mode = "QUATERNION"; sc = bpy.context.scene; K = []
    for f in range(1, 206): sc.frame_set(f); K.append(B.ob.matrix_world.translation.copy())      # from "The answer" the picture picks the boat up and goes along with it, so that it can be read on the face for the last two seconds
    for f, p in enumerate(K, 1): u, w = sm(104, 146, f), sm(110, 178, f); x = p.x * u; loc = kit.Vector((x + 1.5 - 1.1 * w, -17. + 8.6 * w, 2.3 - .5 * w)); t = kit.Vector((x + .35 * w, p.y * w, 1.6 - .55 * w)); cm.location = loc; cm.rotation_quaternion = (t - loc).to_track_quat("-Z", "Y"); cm.keyframe_insert("location", frame=f); cm.keyframe_insert("rotation_quaternion", frame=f)
    print("BOAT", [tuple(round(q, 1) for q in K[i]) for i in (100, 151, 204)]); _run("boat", 205, 720, 405, h.exp)
def people():
    """What AETHER sees through the glass: three people at work against the light of the hall."""
    import kit, fx, bpy, build_lab as L, build_vance as VA
    kit.reset(); bpy.context.scene.render.fps = 30; c = kit.collection("shot"); lab = L.Lab(c, "day"); VA.vance(c, (-1.05, -8.2, 0), 20, [(1, "talk")], seed=4, look=[(1, (.4, -8.2, 1.6))]); VA.vance(c, (.35, -8.3, 0), 160, [(1, "listen")], who="tech_a", seed=2); VA.vance(c, (2.6, -9.2, 0), 180, [(1, "step_out")], who="tech_b", seed=3)
    L._area(c, "wall", (0, -13., 2.5), (0, -20, 2), 3., False).data.energy = 500; fx.reflections(); L.finish("day"); kit.camera((.2, -3.4, 1.9), (.2, -8.2, 1.35), 38); _run("people", 142, 640, 360, lab.exposure + .5)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if "--" in sys.argv: [globals()[n]() for n in sys.argv[sys.argv.index("--") + 1:]]
    else: writing(); numbers()
