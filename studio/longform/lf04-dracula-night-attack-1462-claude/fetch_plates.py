"""Fetch the historical pictures for LF04 (Dracula, 1462) and cut them for the cards (owner: cards agent).

  ../../.venv/Scripts/python.exe fetch_plates.py            fetch what is missing, then cut
  ../../.venv/Scripts/python.exe fetch_plates.py --cut      cut only (no network)

Only pictures marked usable in research/visuals.md section 3, plus Hunyadi's statue, which is copied from LF02's own plates.
NOT here on purpose: the Ambras portrait of Vlad (the museum restricts its photo) and any "Radu" (no portrait is known).
Raw files: plates/raw (with meta.json, the Commons data as fetched). Output: public/dracula/art/<key>.png|jpg, plates/credits.json, review/plates_sheet.png.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

EP = Path(__file__).resolve().parent
RAW, ART = EP / "plates/raw", EP.parents[1] / "remotion/public/dracula/art"
LF02 = EP.parent / "lf02-crusade-of-varna-agy/plates/raw"
UA = "Mozilla/5.0 (compatible; DocumentaryImageFetcher/1.0)"
API = "https://commons.wikimedia.org/w/api.php?"
PLATES: list[dict] = [
    dict(key="matthias", raw="matthias_codex.jpg", commons="Matthias Corvinus from a Corvina Codex.jpg", out="matthias.jpg",
         title="Matthias Corvinus, from a Corvina codex", artist="Attributed to Ambrogio de Predis", date="1486-1490", rows="s15 s63",
         caution="He is over 40 here. In 1462 he was 19: the card says when it was painted."),
    dict(key="vlad_1491", raw="vlad_bamberg_1491.jpg", commons="Vlad Tepes - Blatt 1.jpg", out="vlad_1491.jpg",
         title="Woodcut of Vlad on a pamphlet, Bamberg", artist="Unknown printer's woodcut", date="1491", rows="s64 (family line)",
         caution="Printed about 15 years after his death by people who had not seen him. The card says so."),
    dict(key="vlad_signature", raw="vlad_signature.jpg", commons="Vlad Ţepeş signature.jpg", out="vlad_signature.jpg",
         title="Opening line of a charter of Vlad III", artist="Chancery of Vlad III", date="15th century", rows="spare",
         caution="From a charter about land, not from the letter to Matthias. Never show it as that letter."),
    dict(key="hunyadi", raw="hunyadi_statue.jpg", local="p03_hunyadi_v2.img", commons="Budapest Heroes square Hunyadi János.jpg", out="hunyadi.png",
         title="Statue of John Hunyadi, Heroes' Square, Budapest", artist="Photo: Karelj, 2009", date="statue early 20th century", rows="s09 s15 s64",
         caution="A modern statue, not a likeness. The card says 'statue, Budapest'."),
]


def curl(*args: str) -> bytes:
    return subprocess.run(["curl.exe", "-sL", "-A", UA, *args], capture_output=True).stdout


def fetch() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    mp = RAW / "meta.json"
    meta = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    for p in PLATES:
        if (RAW / p["raw"]).exists() and p["key"] in meta:
            continue
        q = dict(action="query", titles="File:" + p["commons"], prop="imageinfo", format="json", formatversion=2, iiprop="url|size|mime|extmetadata")
        for wait in (20, 60, 120, 0):
            try:
                i = json.loads(curl(API + urllib.parse.urlencode(q)))["query"]["pages"][0]["imageinfo"][0]
                break
            except ValueError:                                  # Commons asks us to slow down
                time.sleep(wait)
        else:
            sys.exit(f"no answer about {p['commons']}")
        if p.get("local"):
            shutil.copyfile(LF02 / p["local"], RAW / p["raw"])
        else:
            for _ in range(4):
                head = curl("-D", "-", "-o", str(RAW / p["raw"]), i["url"]).decode("latin1")
                if (RAW / p["raw"]).read_bytes()[:3] == b"\xff\xd8\xff":
                    break
                (RAW / p["raw"]).unlink(missing_ok=True)
                m = re.search(r"retry-after: (\d+)", head, re.I)
                time.sleep(int(m[1]) + 5 if m else 60)
            else:
                sys.exit(f"could not download {p['commons']}")
            time.sleep(8)
        meta[p["key"]] = dict(w=i["width"], h=i["height"], page=i["descriptionurl"], licence=i["extmetadata"].get("LicenseShortName", {}).get("value", "?"),
                              artist=re.sub("<[^>]+>", "", i["extmetadata"].get("Artist", {}).get("value", "")).strip())
        mp.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print("fetched", p["raw"], meta[p["key"]]["licence"], flush=True)


def night(im: Image.Image, warm=(1.06, 1.0, 0.86), sat=0.8, contrast=1.08) -> Image.Image:
    """One light for every old picture: lamp-warm, a little less colour, slightly deeper shadows."""
    a = np.asarray(ImageEnhance.Color(im.convert("RGB")).enhance(sat), np.float32) / 255 * np.array(warm, np.float32)
    return ImageEnhance.Contrast(Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8))).enhance(contrast)


def cut(p: dict) -> Image.Image:
    im = Image.open(RAW / p["raw"]).convert("RGB")
    if p["key"] == "hunyadi":                                   # bronze figure without sky, wires, trees and plinth
        im = im.crop((400, 90, 1290, 1300))
        a = np.asarray(im, np.float32)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        sky = (b - np.maximum(r, g) * 1.0 > 26)
        m = Image.fromarray(((~sky) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
        big = np.asarray(m) > 127
        from scipy import ndimage as nd
        big = nd.binary_opening(big, iterations=6)
        lab, n = nd.label(big)
        big = lab == (1 + int(np.argmax(nd.sum(big, lab, range(1, n + 1)))))
        big = nd.binary_erosion(nd.binary_fill_holes(big), iterations=2)
        alpha = Image.fromarray((big * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))
        lum = np.asarray(ImageOps.autocontrast(im.convert("L"), cutoff=1), np.float32)[..., None] / 255
        col = lum ** 1.25 * np.array([0.80, 0.90, 0.98], np.float32) * 235 + 6          # steel, Hungary's colour in this film
        out = Image.fromarray(col.clip(0, 255).astype(np.uint8)).convert("RGBA")
        out.putalpha(alpha)
        return out
    if p["key"] == "matthias":                                  # the black field inside the gold frame
        im = im.crop((92, 92, 1300, 1385))
    return night(im, sat=0.85)


def main() -> None:
    if "--cut" not in sys.argv:
        fetch()
    meta = json.loads((RAW / "meta.json").read_text(encoding="utf-8"))
    ART.mkdir(parents=True, exist_ok=True)
    credits, tiles = [], []
    for p in PLATES:
        im = cut(p)
        im.save(ART / p["out"], **({"quality": 94} if p["out"].endswith("jpg") else {}))
        m = meta[p["key"]]
        credits.append(dict(file=p["out"], title=p["title"], artist=p["artist"], date=p["date"], rows=p["rows"], source_url=m["page"], licence=m["licence"],
                            credit_line=f"{p['title']}. {p['artist']}, {p['date']}. {m['licence']}, via Wikimedia Commons", caution=p["caution"], original_px=[m["w"], m["h"]]))
        tiles.append((p, im))
    (EP / "plates/credits.json").write_text(json.dumps(credits, ensure_ascii=False, indent=2), encoding="utf-8")
    sheet = Image.new("RGB", (480 * len(tiles), 560), (14, 17, 24))
    d, f = ImageDraw.Draw(sheet), ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 17)
    for n, (p, im) in enumerate(tiles):
        t = ImageOps.contain(im, (460, 500), Image.Resampling.LANCZOS)
        sheet.paste(t, (480 * n + (480 - t.width) // 2, 6), t if t.mode == "RGBA" else None)
        d.text((480 * n + 10, 516), f"{p['key']}  {im.width}x{im.height}  {p['date']}  {meta[p['key']]['licence']}", font=f, fill=(255, 214, 112))
    sheet.save(EP / "review/plates_sheet.png")
    print(f"PLATES_OK {len(tiles)}")


if __name__ == "__main__":
    main()
