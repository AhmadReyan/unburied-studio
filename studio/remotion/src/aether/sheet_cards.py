"""Stills of the card rows -> review/sheet_cards.png (three per row: start, middle, end) and review/sheet_cards_phone.png (each at 480 px, phone size).
  <venv python> sheet_cards.py [nobundle] [row ...] [name:filmframe ...]     Everything heavy goes through run_heavy.py."""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
EP = Path(__file__).resolve().parents[3] / "longform" / "lf05-ai-superintelligence-agy"; sys.path.insert(0, str(EP)); HERE = Path(__file__).resolve().parent
import render_full as R
a = sys.argv[1:]; rows = [r for r in R.ROWS if r["kind"] == "CARD"]; pick = [x for x in a if x[0] == "s" and ":" not in x]; extra = [x for x in a if ":" in x]
last = json.loads((EP / "audio/timeline.json").read_text(encoding="utf-8"))["end_screen_start_frame"]
T = [] if extra and not pick else [(f"{r['id']}_{k}", r["start_frame"] + int(r["frames"] * q)) for r in rows if not pick or r["id"] in pick for k, q in (("a", .20), ("b", .55), ("c", .93))]
if not pick and not extra: T += [("end_a", last + 30), ("end_b", last + 200), ("end_c", last + 400)]
T += [(x.split(":")[0], int(x.split(":")[1])) for x in extra]
b = R.EP / "out" / "_bundle" if "nobundle" in a else Path(R.bundle()); d = EP / "review" / "cards"; d.mkdir(parents=True, exist_ok=True)
subprocess.run([sys.executable, str(EP / "run_heavy.py"), str(EP), "node", str(HERE / "stills.mjs"), str(b), str(d), "1", *(f"{n}:{f}" for n, f in T)])
def sheet(names, w, out, cols=3):
    h = w * 9 // 16; s = Image.new("RGB", (cols * w + (cols - 1) * 8, -(-len(names) // cols) * (h + 8)), (70, 70, 70)); ft = ImageFont.truetype("arial.ttf", 16)
    for i, n in enumerate(names):
        p = d / f"{n}.jpg"
        if not p.exists(): continue
        x, y = i % cols * (w + 8), i // cols * (h + 8); s.paste(Image.open(p).convert("RGB").resize((w, h), Image.Resampling.LANCZOS), (x, y)); ImageDraw.Draw(s).text((x + 5, y + h - 20), n, fill=(255, 220, 90), font=ft)
    s.save(out); print(out)
if pick or extra: sheet([n for n, _ in T], 800, EP / "out" / "sheet_part.png", 3 if not extra else 2)
else: sheet([n for n, _ in T], 720, EP / "review" / "sheet_cards.png"); sheet([n for n, _ in T], 400, EP / "review" / "sheet_cards_phone.png")
