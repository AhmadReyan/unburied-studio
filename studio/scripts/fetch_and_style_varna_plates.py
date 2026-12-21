"""Download high-resolution public-domain historical art & places from Wikimedia Commons
(using Windows curl.exe for OS-verified TLS) and custom-grade them + our bespoke Nano Banana
plates into a cohesive warm parchment-and-gold documentary theme for LF02 (Crusade of Varna).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import urllib.parse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(r"C:\Users\riyan\unburied-studio")
EP = ROOT / "studio/longform/lf02-crusade-of-varna-agy"
RAW_DIR = EP / "plates/raw"
OUT_DIR = ROOT / "studio/remotion/public/varna"
RAW_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

UA = "UnburiedStudio/1.0 (https://github.com/AhmadReyan/unburied-studio)"

# Exact curated Wikimedia Commons search terms / exact filenames (public domain museum art & landscapes)
WIKI_TARGETS: dict[str, dict] = {
    "p02_varna_battle": {
        "mode": "landscape",
        "files": [
            "File:Battle of Varna by Jan Matejko.jpg",
            "File:Bitwa pod Warna - Stanislaw Chlebowski.jpg",
            "File:Stanisław Chlebowski - Bitwa pod Warną.jpg",
        ],
        "search": "Bitwa pod Warna Chlebowski",
    },
    "p03_hunyadi": {
        "mode": "portrait",
        "files": [
            "File:Johannes de Hunyad.jpg",
            "File:John Hunyadi.jpg",
            "File:Hunyadi János.jpg",
        ],
        "search": "Hunyadi Janos portrait",
    },
    "p03b_war_wagon": {
        "mode": "landscape",
        "files": [
            "File:Husitsky bojovy vuz replika.jpg",
            "File:Fresco siege of Belgrade 1456 in Olomouc.jpg",
        ],
        "search": "Husitsky bojovy vuz",
    },
    "p05_murad_ii": {
        "mode": "portrait",
        "files": [
            "File:Murad II by John Young.jpg",
            "File:Murad II. Hünername, folio 143b. TSMK Hazine 1523.jpg",
            "File:Houghton EC7 T4922 734c (B) - Murad II.jpg",
        ],
        "search": "Murad II John Young",
    },
    "p06_mehmed_ii": {
        "mode": "portrait",
        "files": [
            "File:Bellini, Gentile - Portrait of Mehmed II - National Gallery.jpg",
            "File:Gentile Bellini 003.jpg",
            "File:Bellini, Gentile - Sultan Mehmet II.jpg",
        ],
        "search": "Gentile Bellini Portrait of Mehmed II",
    },
    "p07_cesarini": {
        "mode": "portrait",
        "files": [
            "File:Giuliano Cesarini.jpg",
            "File:Pope Eugene IV by Cristofano dell'Altissimo.jpg",
            "File:Cristofano dell'Altissimo - Pope Eugene IV.jpg",
        ],
        "search": "Pope Eugene IV portrait",
    },
    "p08_wladyslaw": {
        "mode": "portrait",
        "files": [
            "File:Wladyslaw III Warnenczyk (76841058) (cropped).jpg",
            "File:Wladyslaw III Warnenczyk (76841058).jpg",
            "File:Władysław III Warneńczyk by Jan Matejko.jpg",
        ],
        "search": "Wladyslaw III Warnenczyk Matejko",
    },
    "p09_smederevo": {
        "mode": "landscape",
        "files": [
            "File:Fortress Smederevo 25.jpg",
            "File:Fortress Smederevo 31.jpg",
            "File:Smederevo Fortress.jpg",
        ],
        "search": "Fortress Smederevo",
    },
    "p10_venetian_galleys": {
        "mode": "landscape",
        "files": [
            "File:Battle of Lepanto 1571.jpg",
            "File:AnthonyRoll-30 Galley Subtle.jpg",
        ],
        "search": "Battle of Lepanto painting",
    },
    "p11_galata_bosphorus": {
        "mode": "landscape",
        "files": [
            "File:Ivan Aivazovsky - View of Constantinople and the Bosphorus (1856).jpg",
            "File:Aivazovsky - View of Constantinople and the Bosphorus.jpg",
            "File:Galata Tower, Constantinople, Turkey (1890s).jpg",
        ],
        "search": "Aivazovsky Constantinople Bosphorus",
    },
    "p12_gold_ducat": {
        "mode": "landscape",
        "files": [
            "File:Venetian ducat of Michele Steno.jpg",
            "File:Hungary 1629 100 Ducats.jpg",
            "File:Venice ducat.jpg",
        ],
        "search": "Venetian ducat gold",
    },
}

# Bespoke Nano Banana 16:9 paintings already generated!
NANO_PLATES = {
    "p01_varna_spear": Path(r"C:\Users\riyan\.gemini\antigravity-cli\brain\ef63df59-f916-4a6e-92b7-9bcc36dfcccc\p01_varna_spear_1797816945636.jpg"),
    "p04_zlatitsa_blizzard": Path(r"C:\Users\riyan\.gemini\antigravity-cli\brain\ef63df59-f916-4a6e-92b7-9bcc36dfcccc\p04_zlatitsa_blizzard_1797816992147.jpg"),
}


def curl_json(url: str) -> dict:
    raw = subprocess.check_output(["curl.exe", "-sL", "-A", UA, url], text=True, encoding="utf-8", errors="replace")
    return json.loads(raw)


def resolve_wikimedia_url(files: list[str], search: str) -> tuple[str, str] | None:
    # 1. Try exact curated file titles first
    if files:
        url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
            "action": "query",
            "titles": "|".join(files),
            "prop": "imageinfo",
            "iiprop": "url|size|mime",
            "iiurlwidth": "2048",
            "format": "json",
        })
        data = curl_json(url)
        for pg in data.get("query", {}).get("pages", {}).values():
            if "missing" in pg:
                continue
            ii = (pg.get("imageinfo") or [{}])[0]
            if ii.get("mime") in ("image/jpeg", "image/png") and ii.get("width", 0) >= 480:
                return pg["title"], ii.get("thumburl") or ii["url"]

    # 2. Fallback clean Commons search
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrnamespace": "6",
        "gsrsearch": search,
        "gsrlimit": "6",
        "prop": "imageinfo",
        "iiprop": "url|size|mime",
        "iiurlwidth": "2048",
        "format": "json",
    })
    data = curl_json(url)
    cands = []
    for pg in data.get("query", {}).get("pages", {}).values():
        ii = (pg.get("imageinfo") or [{}])[0]
        if ii.get("mime") in ("image/jpeg", "image/png") and ii.get("width", 0) >= 500:
            cands.append((ii["width"] * ii["height"], pg["title"], ii.get("thumburl") or ii["url"]))
    if cands:
        cands.sort(reverse=True)
        return cands[0][1], cands[0][2]
    return None


def download_file(url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 20_000:
        return True
    subprocess.run(["curl.exe", "-sL", "-A", UA, "-o", str(dest), url], check=True)
    return dest.exists() and dest.stat().st_size > 15_000


def apply_documentary_theme(im: Image.Image, mode: str, is_nano: bool = False) -> Image.Image:
    """Custom-grade every image into our unified Unburied warm parchment-gold oil aesthetic."""
    im = im.convert("RGB")
    if mode == "landscape":
        im = ImageOps.fit(im, (1920, 1080), method=Image.Resampling.LANCZOS, centering=(0.5, 0.42))
    else:
        # Clean vertical portrait (820x1040) preserving top-of-head headroom!
        im = ImageOps.fit(im, (780, 960), method=Image.Resampling.LANCZOS, centering=(0.5, 0.25))

    if not is_nano:
        # Subtle warm parchment-gold oil harmony + crisp museum contrast
        arr = np.asarray(im, dtype=np.float32) / 255.0
        # Gentle warm split-tone: rich amber highlights, deep obsidian-sepia shadows
        r = np.clip(arr[:, :, 0] * 1.07 + 0.015, 0, 1)
        g = np.clip(arr[:, :, 1] * 1.01 + 0.005, 0, 1)
        b = np.clip(arr[:, :, 2] * 0.89 - 0.005, 0, 1)
        # Subtle woven oil-canvas micro-texture
        h, w = r.shape
        yy = np.sin(np.arange(h)[:, None] * 0.9) * 0.009
        xx = np.sin(np.arange(w)[None, :] * 0.9) * 0.009
        tex = yy + xx
        out = np.stack([np.clip(r + tex, 0, 1), np.clip(g + tex, 0, 1), np.clip(b + tex, 0, 1)], axis=2)
        im = Image.fromarray((out * 255).astype(np.uint8), "RGB")
        im = ImageEnhance.Contrast(im).enhance(1.10)
        im = ImageEnhance.Sharpness(im).enhance(1.18)

    # Subtle radial cinematic edge vignette
    w, h = im.size
    y, x = np.ogrid[:h, :w]
    nx = (x - w / 2.0) / (w / 2.0)
    ny = (y - h / 2.0) / (h / 2.0)
    rad = np.sqrt(nx * nx + ny * ny)
    vig = np.clip(1.0 - np.maximum(0.0, rad - 0.62) * 0.52, 0.45, 1.0)
    arr = (np.asarray(im, dtype=np.float32) * vig[:, :, None]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def main() -> None:
    manifest: dict[str, dict] = {}
    sheet_tiles: list[tuple[str, Image.Image]] = []

    # 1. Copy & theme-finish our 2 bespoke Nano Banana 16:9 paintings
    for key, src in NANO_PLATES.items():
        im = Image.open(src)
        styled = apply_documentary_theme(im, "landscape", is_nano=True)
        dst = OUT_DIR / f"{key}.jpg"
        styled.save(dst, quality=92, optimize=True)
        manifest[key] = {"file": dst.name, "mode": "landscape", "source": "Nano Banana 16:9"}
        sheet_tiles.append((key, styled))
        print(f"OK {key:22s} -> {dst.name} (Nano Banana 16:9)", flush=True)

    # 2. Fetch, verify & theme-grade all 11 Wikimedia Commons public-domain museum plates
    for key, cfg in WIKI_TARGETS.items():
        res = resolve_wikimedia_url(cfg["files"], cfg["search"])
        if not res:
            print(f"MISS {key}", flush=True)
            continue
        title, url = res
        raw_path = RAW_DIR / f"{key}.img"
        if not download_file(url, raw_path):
            print(f"DL_FAIL {key}: {url}", flush=True)
            continue
        try:
            im = Image.open(raw_path)
            styled = apply_documentary_theme(im, cfg["mode"], is_nano=False)
            dst = OUT_DIR / f"{key}.jpg"
            styled.save(dst, quality=92, optimize=True)
            manifest[key] = {"file": dst.name, "mode": cfg["mode"], "source": title}
            sheet_tiles.append((key, styled))
            print(f"OK {key:22s} -> {dst.name} ({cfg['mode']}, from {title[5:52]})", flush=True)
        except Exception as e:
            print(f"PARSE_ERR {key}: {e}", flush=True)

    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Build a crisp contact sheet of ALL styled plates so we can visually inspect every single one!
    cols = 4
    rows = (len(sheet_tiles) + cols - 1) // cols
    tw, th = 480, 270
    sheet = Image.new("RGB", (cols * tw, rows * th), (18, 15, 12))
    dr = ImageDraw.Draw(sheet)
    for idx, (label, im) in enumerate(sheet_tiles):
        thumb = ImageOps.contain(im, (tw - 8, th - 8), Image.Resampling.LANCZOS)
        ox = (idx % cols) * tw + (tw - thumb.width) // 2
        oy = (idx // cols) * th + (th - thumb.height) // 2
        sheet.paste(thumb, (ox, oy))
        dr.rectangle([(idx % cols) * tw + 6, (idx // cols) * th + 6, (idx % cols) * tw + 260, (idx // cols) * th + 32], fill=(14, 12, 10))
        dr.text(((idx % cols) * tw + 12, (idx // cols) * th + 12), label, fill=(255, 214, 112))
    out_sheet = EP / "review/plates_sheet.png"
    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_sheet)
    print(f"PLATES_SHEET_OK {out_sheet} ({len(sheet_tiles)} plates)", flush=True)


if __name__ == "__main__":
    main()
