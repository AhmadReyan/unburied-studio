"""Every labelled row over the small previews (public/aether/preview) -> review/sheet_labels.png. Usage: sheet_labels.py [bundle] [row:f ...]"""
import json, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
EP = Path(__file__).resolve().parents[3] / "longform" / "lf05-ai-superintelligence-agy"; sys.path.insert(0, str(EP)); HERE = Path(__file__).resolve().parent
import render_full as R
S = {r["id"]: r for r in R.ROWS}; a = sys.argv[1:]
F = dict(s07=(20, 100, 190), s08=(60, 125, 215), s09=(20, 100, 170), s10=(20, 90, 165), s11=(40, 170, 270), s14=(40, 150, 350), s16=(50, 150, 240), s18=(20, 80, 150), s20=(40, 160, 220), s22=(40, 160, 250), s23=(30, 100, 200), s24=(40, 85), s27=(30, 76, 95), s28=(40, 110, 300), s29=(35, 165, 235), s30=(20, 80, 140), s32=(30, 90, 180), s33=(100, 160), s37=(50, 180), s38=(50, 200), s39=(70,), s40=(40, 130, 300), s41=(30, 110), s42=(70,), s43=(40, 140, 170), s45=(40, 170), s46=(40, 130), s47=(50,), s48=(30, 110), s49=(60,), s52=(60, 110, 170), s54=(50, 160), s55=(60,), s56=(30, 130), s57=(30, 120), s58=(40, 170), s59=(40, 200))
T = [(f"{r}_{f}", S[r]["start_frame"] + f) for r, fs in F.items() for f in fs] if not [x for x in a if ":" in x] else [(x.replace(":", "_"), S[x.split(":")[0]]["start_frame"] + int(x.split(":")[1])) for x in a if ":" in x]
b = Path(R.bundle()) if "bundle" in a else R.EP / "out" / "_bundle"; d = EP / "out" / "labels"; d.mkdir(parents=True, exist_ok=True)
subprocess.run([sys.executable, str(EP / "run_heavy.py"), str(EP), "node", str(HERE / "stills.mjs"), str(b), str(d), "0.5", *(f"{n}:{f}" for n, f in T)], env={**os.environ, "PREVIEW": "1"})
w, h, c = 480, 270, 6; O = Image.new("RGB", (c * (w + 6), -(-len(T) // c) * (h + 6)), (70, 70, 70)); ft = ImageFont.truetype("arial.ttf", 13)
for i, (n, _) in enumerate(T):
    p = d / f"{n}.jpg"
    if p.exists(): im = Image.open(p).convert("RGB").resize((w, h), Image.Resampling.LANCZOS); ImageDraw.Draw(im).text((w - 60, h - 16), n, fill=(255, 220, 90), font=ft); O.paste(im, (i % c * (w + 6), i // c * (h + 6)))
o = EP / ("review/sheet_labels.png" if not [x for x in a if ":" in x] else "out/labels_part.png"); O.save(o); print(o)
