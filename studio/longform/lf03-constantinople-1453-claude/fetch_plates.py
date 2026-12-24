"""Fetch, crop and grade the historical plates for LF03 (Constantinople 1453).

  studio\\.venv\\Scripts\\python.exe fetch_plates.py            fetch what is missing, then grade
  studio\\.venv\\Scripts\\python.exe fetch_plates.py --grade    grade only (no network)

Raw downloads: plates/raw (with meta.json, the Commons metadata as fetched). Output: plates/<key>.jpg,
plates/credits.json, review/plates_sheet.png. Grading adapted from studio/scripts/fetch_and_style_varna_plates.py.
Wikimedia throttles full-size originals: we ask for its standard 3840/1920 px thumbnails and obey Retry-After.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

EP = Path(__file__).resolve().parent
OUT, RAW = EP / "plates", EP / "plates/raw"
UA = "Mozilla/5.0 (compatible; DocumentaryImageFetcher/1.0)"
API = "https://commons.wikimedia.org/w/api.php?"
# box = crop as fractions (left, top, right, bottom); center = anchor of the cover crop; mat = show the box whole.
PLATES: list[dict] = [{'key': 'p01_mehmed_bellini',
  'raw': 'mehmed_bellini.jpg',
  'commons': 'Bellini, Gentile - Sultan Mehmet II.jpg',
  'mode': 'portrait',
  'title': 'The Sultan Mehmet II (National Gallery, London, NG3099)',
  'artist': 'Attributed to Gentile Bellini',
  'date': '1480',
  'license': 'Public domain',
  'credit': 'Attributed to Gentile Bellini, The Sultan Mehmet II, 1480, National Gallery, London. Public domain, via Wikimedia Commons',
  'use': "Mehmed II's likeness, painted in his lifetime",
  'crop': 'Full width; trims plain black above the arch and the lower parapet.',
  'caution': 'Mehmed is 48 here, not the 21-year-old of 1453. The surface is heavily repainted (probably 19th century).',
  'center': (0.5, 0.35)},
 {'key': 'p02_mehmed_rose',
  'raw': 'mehmed_rose.jpg',
  'commons': 'The Lord of the Two Lands and the Two Seas Sultan Mehmed the Conqueror Smelling a Rose, from the Sarayı Albums; c. late 15th century '
             '(31765534698).jpg',
  'mode': 'portrait',
  'title': 'Mehmed II smelling a rose (Topkapi Palace, Sarayi Albums H.2153, f. 10a)',
  'artist': 'Attributed to Nakkas Sinan Bey (also to his pupil Siblizade Ahmed)',
  'date': 'late 15th century, c. 1480',
  'license': 'Public domain',
  'credit': 'Attributed to Nakkas Sinan Bey, Mehmed II, c. 1480, Topkapi Palace Museum. Public domain, via Wikimedia Commons',
  'use': "Mehmed II's likeness in Ottoman art of his own lifetime or just after",
  'crop': 'Turban and rose kept; trims the lap at the bottom and a white scan edge at right.',
  'caution': 'Shows the older sultan, not the 21-year-old. Attribution is debated.',
  'box': (0, 0.004, 0.985, 1),
  'center': (0.5, 0)},
 {'key': 'p03_mehmed_accession',
  'raw': 'mehmed_accession.jpg',
  'commons': 'Hunername accession Mehmed II.jpg',
  'mode': 'portrait',
  'title': 'Accession of Mehmed II in Edirne, 1451 (Hunername, Topkapi H.1523)',
  'artist': 'Ottoman court workshop',
  'date': '1584',
  'license': 'Public domain',
  'credit': 'Accession of Mehmed II, Hunername, 1584, Topkapi Palace Museum H.1523. Public domain, via Wikimedia Commons',
  'use': "How the Ottoman court remembered Mehmed's accession; court ceremony",
  'crop': 'Whole miniature shown, uncropped, on a blurred field.',
  'caution': 'Painted 133 years after the event. Do not name any courtier as Candarli Halil Pasha: no figure is identified.',
  'mat': True},
 {'key': 'p04_constantine_fresco',
  'raw': 'constantine_fresco.jpg',
  'commons': 'Konstantinos XI Palaiologos fresco.jpg',
  'mode': 'portrait',
  'title': 'Emperor identified as Constantine XI, Old Monastery of the Taxiarches, near Aigio, Greece',
  'artist': 'Unknown, perhaps a painter from Mystras',
  'date': 'mid-15th century (dated by style)',
  'license': 'Public domain',
  'credit': 'Fresco identified as Constantine XI Palaiologos, Old Monastery of the Taxiarches, Aigialeia, mid-15th century. Via Wikimedia Commons',
  'use': 'Constantine XI. The Greek Ministry of Culture calls it the only known portrait made in his lifetime',
  'crop': 'Whole figure and halo kept.',
  'caution': "Identification announced December 2024: say 'identified as'. The Commons file is marked public domain but came from a press photo: see "
             'licence_risk.',
  'licence_risk': 'The fresco is public domain; the photograph was taken from a December 2024 news article on a Greek Ministry of Culture release. '
                  'Outside the US the photo itself may be protected. Credit the Ministry or ask before publishing.'},
 {'key': 'p05_giustiniani_wounded',
  'raw': 'giustiniani_facial.png',
  'commons': 'Facial Chronicle - 14-403.png',
  'mode': 'portrait',
  'title': 'Giustiniani struck by a stone shot (Illustrated Chronicle of Ivan the Terrible, vol. 14)',
  'artist': 'Anonymous Russian illuminators',
  'date': '1568-1576',
  'license': 'Public domain',
  'credit': 'Illustrated Chronicle of Ivan the Terrible, vol. 14, 1568-1576. Public domain, via Wikimedia Commons',
  'use': "Later Russian telling of Giustiniani's first wound, from Nestor-Iskander's tale; gunners outside the wall",
  'crop': 'Wounded man (upper left), defenders and guns kept; trims the lowest strip.',
  'caution': 'Not a portrait: a generic Russian figure, 115+ years later. Costumes and buildings are Muscovite.',
  'center': (0.5, 0)},
 {'key': 'p06_zonaro_gate',
  'raw': 'zonaro_gate.jpg',
  'commons': 'Zonaro GatesofConst.jpg',
  'mode': 'portrait',
  'title': 'Mehmed II entering Constantinople',
  'artist': 'Fausto Zonaro (1854-1929)',
  'date': 'early 20th century (undated on Commons; before 1929)',
  'license': 'Public domain',
  'credit': 'Fausto Zonaro, Mehmed II entering Constantinople, early 20th century. Public domain, via Wikimedia Commons',
  'use': 'How the late Ottoman court imagined the entry of 29 May 1453',
  'crop': "Rider, horse and banners kept; trims a little arch and the fallen soldiers' lowest edge.",
  'caution': 'Imagined about 450 years later by the Ottoman court painter.',
  'center': (0.5, 0.55)},
 {'key': 'p07_benjamin_constant_entry',
  'raw': 'benjamin.jpg',
  'commons': 'Benjamin-Constant-The Entry of Mahomet II into Constantinople-1876.jpg',
  'mode': 'portrait',
  'title': 'The Entry of Mahomet II into Constantinople',
  'artist': 'Jean-Joseph Benjamin-Constant',
  'date': '1876',
  'license': 'Public domain',
  'credit': 'Jean-Joseph Benjamin-Constant, The Entry of Mahomet II into Constantinople, 1876. Public domain, via Wikimedia Commons',
  'use': '19th-century French image of the conquest; the memory of 1453',
  'crop': 'Sultan, banner and the dead kept; trims about 6% of the height.',
  'caution': 'Orientalist salon painting, 423 years later. Never present as a record of the entry.',
  'center': (0.5, 0.4)},
 {'key': 'p08_buondelmonti_map',
  'raw': 'buondelmonti.jpg',
  'commons': 'Map of Constantinople, Buondelmonti.jpg',
  'mode': 'landscape',
  'title': 'Map of Constantinople, Liber Insularum Archipelagi (BnF Ge FF 9351, f. 37r)',
  'artist': 'Cristoforo Buondelmonti (manuscript copy)',
  'date': 'design c. 1420; this copy before 1430 (per Commons)',
  'license': 'Public domain',
  'credit': 'Cristoforo Buondelmonti, Map of Constantinople, BnF Ge FF 9351 Res., f. 37r. Public domain, via Wikimedia Commons',
  'use': 'The city, land walls, Golden Horn and Pera before the conquest',
  'crop': 'Whole map shown on a blurred field; only the scan edge is trimmed.',
  'caution': 'Best pre-1453 map, but schematic: distances are not to scale.',
  'mat': True,
  'box': (0.02, 0.01, 0.98, 0.99)},
 {'key': 'p09_broquiere_full',
  'raw': 'tavernier.jpg',
  'commons': 'Constantinople 1453.jpg',
  'mode': 'landscape',
  'title': "Siege of Constantinople, in Bertrandon de la Broquiere, Voyage d'Outremer (BnF Francais 9087, f. 207v)",
  'artist': 'Jean Le Tavernier',
  'date': 'soon after 1455',
  'license': 'Public domain',
  'credit': 'Jean Le Tavernier, BnF Francais 9087, f. 207v. Public domain, via Gallica / Wikimedia Commons',
  'use': 'Near-contemporary Western overview: camp, bombards, fleet, ships hauled overland',
  'crop': 'Whole miniature on a blurred field.',
  'caution': 'Near-contemporary, but made in the Burgundian Netherlands by an artist with no known presence at the siege: not an eyewitness view. '
             "Commons gives 1455-1500; Le Tavernier's own work is usually put soon after 1455.",
  'mat': True},
 {'key': 'p10_broquiere_city',
  'raw': 'tavernier.jpg',
  'commons': 'Constantinople 1453.jpg',
  'mode': 'landscape',
  'title': "Siege of Constantinople, in Bertrandon de la Broquiere, Voyage d'Outremer (BnF Francais 9087, f. 207v), detail: city",
  'artist': 'Jean Le Tavernier',
  'date': 'soon after 1455',
  'license': 'Public domain',
  'credit': 'Jean Le Tavernier, BnF Francais 9087, f. 207v. Public domain, via Gallica / Wikimedia Commons',
  'use': 'The besieged city and ships; at left, ships hauled overland on wheels',
  'crop': 'Detail of the city and fleet; every tower is inside the frame.',
  'caution': 'Near-contemporary, but made in the Burgundian Netherlands by an artist with no known presence at the siege: not an eyewitness view. '
             "Commons gives 1455-1500; Le Tavernier's own work is usually put soon after 1455. Hagia Sophia is drawn as a Gothic church.",
  'box': (0, 0.165, 1, 0.538)},
 {'key': 'p11_broquiere_camp',
  'raw': 'tavernier.jpg',
  'commons': 'Constantinople 1453.jpg',
  'mode': 'landscape',
  'title': "Siege of Constantinople, in Bertrandon de la Broquiere, Voyage d'Outremer (BnF Francais 9087, f. 207v), detail: Ottoman camp",
  'artist': 'Jean Le Tavernier',
  'date': 'soon after 1455',
  'license': 'Public domain',
  'credit': 'Jean Le Tavernier, BnF Francais 9087, f. 207v. Public domain, via Gallica / Wikimedia Commons',
  'use': 'The Ottoman camp with its great tent, and bombards behind',
  'crop': 'Detail of the tents and soldiers; the text box is partly trimmed.',
  'caution': 'Near-contemporary, but made in the Burgundian Netherlands by an artist with no known presence at the siege: not an eyewitness view. '
             "Commons gives 1455-1500; Le Tavernier's own work is usually put soon after 1455.",
  'box': (0, 0.605, 1, 0.978)},
 {'key': 'p12_chartier_assault',
  'raw': 'mazerolles.jpg',
  'commons': 'Siege constantinople bnf fr2691.jpg',
  'mode': 'landscape',
  'title': 'Siege of Constantinople, Jean Chartier, Chronique de Charles VII (BnF Francais 2691, f. 246v)',
  'artist': 'Attributed to Philippe de Mazerolles',
  'date': 'c. 1460 (per Commons)',
  'license': 'Public domain',
  'credit': 'Attributed to Philippe de Mazerolles, BnF Francais 2691, f. 246v. Public domain, via Wikimedia Commons',
  'use': "A French artist's idea of the assault by land and sea",
  'crop': 'Whole miniature on a blurred field; the text line below is trimmed.',
  'caution': 'Western armour and a Gothic city: the artist did not see it. Not evidence for what either army wore.',
  'mat': True,
  'box': (0.01, 0.015, 0.99, 0.965)},
 {'key': 'p13_moldovita_fresco',
  'raw': 'moldovita_cc0.jpg',
  'commons': 'Siege of Constantinople fresco, Moldovița monastery, Vatra Moldoviței, 2017.jpg',
  'mode': 'landscape',
  'title': 'Siege of Constantinople, exterior fresco, Moldovita Monastery, Romania',
  'artist': 'Workshop of Toma of Suceava (fresco); DimiTalen (photo)',
  'date': 'fresco 1537; photo 2017',
  'license': 'CC0',
  'credit': 'Siege of Constantinople, Moldovita Monastery, 1537. Photo: DimiTalen, CC0, via Wikimedia Commons',
  'use': "How Orthodox Moldavia remembered the city's sieges, with cannon",
  'crop': 'Modern window (upper right) and stone base cropped out; all towers kept.',
  'caution': 'Nominally the siege of 626, tied to the Akathistos hymn, updated with cannon and Turkish dress. Say it blends 626 and 1453. Old '
             "visitors' graffiti (e.g. 1845) is visible.",
  'box': (0.07, 0.09, 0.89, 0.92)},
 {'key': 'p14_zonaro_ships',
  'raw': 'zonaro_ships.jpg',
  'commons': 'Fausto Zonaro - Konstantinopolun mühasirəsi zamanı Sultan Məhmədin gəmilərin qurudan daşınılmasına nəzarəti, 1908.jpg',
  'mode': 'landscape',
  'title': 'Mehmed II supervising the overland transport of his ships',
  'artist': 'Fausto Zonaro; photo by Sefer azeri',
  'date': 'painting 1908; photo 2022',
  'license': 'CC BY-SA 4.0 (photo); painting public domain',
  'credit': 'Fausto Zonaro, 1908. Photo: Sefer azeri, CC BY-SA 4.0, via Wikimedia Commons (cropped and colour-graded)',
  'use': 'The ship haul of April 1453 as imagined in 1908',
  'crop': 'Full width; trims sky and foreground grass; Mehmed and the ships on the hill kept.',
  'caution': 'Imagined 455 years later.',
  'center': (0.5, 0.45)},
 {'key': 'p15_zonaro_march',
  'raw': 'zonaro_conquest.jpg',
  'commons': 'Conquest of Constantinople, Zonaro.jpg',
  'mode': 'landscape',
  'title': 'Mehmed II and the Ottoman army approaching Constantinople with a giant bombard',
  'artist': 'Fausto Zonaro',
  'date': '1903',
  'license': 'Public domain',
  'credit': 'Fausto Zonaro, 1903. Public domain, via Wikimedia Commons',
  'use': 'The march from Edirne with the great gun, as imagined in 1903',
  'crop': 'Full width; trims sky and lowest grass.',
  'caution': 'Imagined 450 years later. Source is only 1600 px wide, so keep zooms small.',
  'center': (0.5, 0.45),
  'mid': 0.5},
 {'key': 'p16_walls_hero',
  'raw': 'walls_panoramio.jpg',
  'commons': 'Theodosian Wall - panoramio (1).jpg',
  'mode': 'landscape',
  'title': 'Theodosian Walls, two restored towers',
  'artist': 'Laima Gutmane (simka...)',
  'date': 'photo 2011; walls 5th century, restored',
  'license': 'CC BY-SA 3.0',
  'credit': 'Photo: Laima Gutmane, CC BY-SA 3.0, via Wikimedia Commons (cropped and colour-graded)',
  'use': 'Two inner-wall towers as they stand today, with banded brick and stone',
  'crop': 'Tight on the two towers to leave out modern floodlights below; thin rods on the tower tops and two small lamps remain.',
  'caution': "Restored section: present as today's walls, not their state in 1453.",
  'box': (0.4323, 0.043, 0.8854, 0.4253)},
 {'key': 'p17_walls_gardens',
  'raw': 'walls_restored.jpg',
  'commons': 'Restored Theodosian Walls, Istanbul, Turkey, 2019.jpg',
  'mode': 'landscape',
  'title': 'Restored land walls above market gardens, Istanbul',
  'artist': 'Middle East Minorities',
  'date': 'photo 2019; walls 5th century, restored',
  'license': 'CC BY 4.0',
  'credit': 'Photo: Middle East Minorities (middleeastminorities.org), CC BY 4.0, via Wikimedia Commons (cropped and colour-graded)',
  'use': "A broken tower with inner, outer and low moat walls, seen from the besiegers' side",
  'crop': 'Tight on the cracked tower and stepped walls; a floodlight and satellite dish at left are cropped out.',
  'caution': "Cracked tower and rebuilt sections are today's state. Do not say the 1453 guns made this damage.",
  'box': (0.4167, 0.3413, 0.9271, 0.7176)},
 {'key': 'p18_chain',
  'raw': 'chain.jpg',
  'commons': 'Haliç zinciri.jpg',
  'mode': 'landscape',
  'title': 'Links of the Golden Horn chain in an Istanbul museum',
  'artist': 'Cobija',
  'date': 'photo 2017; chain medieval, date debated',
  'license': 'CC BY-SA 4.0',
  'credit': 'Photo: Cobija, CC BY-SA 4.0, via Wikimedia Commons (cropped and colour-graded)',
  'use': 'Links displayed as the Golden Horn chain',
  'crop': 'Close detail. A 1995 mural by a named modern artist and a wall label are kept out of frame because the mural is probably in copyright; '
          'the end link runs off the right edge.',
  'caution': "Say 'displayed as the chain of 1453': the museum sections' origin has been questioned. Commons does not name the museum.",
  'box': (0, 0.25, 0.875, 0.906),
  'original': True},
 {'key': 'p19_dardanelles_gun',
  'raw': 'gun_tsc.jpg',
  'commons': 'Dardanelles Gun Turkish Bronze.jpg',
  'mode': 'landscape',
  'title': 'Dardanelles Gun, Royal Armouries, Fort Nelson',
  'artist': 'Tim Sheerman-Chase',
  'date': 'photo 2024; gun cast 1464 by Munir Ali',
  'license': 'CC BY 2.0',
  'credit': 'Photo: Tim Sheerman-Chase, CC BY 2.0, via Wikimedia Commons (cropped, colour-graded, muzzle opening darkened)',
  'use': 'Muzzle and barrel of a surviving Ottoman bombard, of the type used in 1453',
  'crop': 'Muzzle and front barrel; the breech runs off the right to leave out the museum hall. Retouched: the opening is darkened because a '
          'reflected modern poster showed in its cover.',
  'caution': "Cast 1464, eleven years after the siege: a relative of Orban's gun, never 'the gun that broke the walls'.",
  'box': (0.0, 0.2986, 0.75, 0.8611),
  'dark': [0.139, 0.527, 0.063, 0.265],
  'dark_rot': 13},
 {'key': 'p20_rumeli_hisari',
  'raw': 'rumeli_castle.jpg',
  'commons': 'Rumeli Castle.jpg',
  'mode': 'landscape',
  'title': 'Rumeli Hisari from the Bosphorus',
  'artist': 'Dennis G. Jarvis',
  'date': 'photo 2005; fortress 1452',
  'license': 'CC BY-SA 2.0',
  'credit': 'Photo: Dennis G. Jarvis, CC BY-SA 2.0, via Wikimedia Commons (cropped and colour-graded)',
  'use': "The 'throat-cutter' fortress Mehmed built in 1452",
  'crop': 'Tight on the towers; the shore road with parked cars and the water are cropped out. A small modern Turkish flag and a few house roofs '
          'remain.',
  'caution': 'Modern view: a small flag and house roofs are visible.',
  'box': (0.099, 0.197, 0.951, 0.8266),
  'original': True},
 {'key': 'p21_hagia_sophia_1852',
  'raw': 'sophia_haghe.jpg',
  'commons': 'Aya Sofia, Constantinople (BM 1889,0603.107).jpg',
  'mode': 'landscape',
  'title': 'Aya Sofia, Constantinople, plate 17',
  'artist': 'Louis Haghe after Gaspare Fossati',
  'date': '1852',
  'license': 'Public domain',
  'credit': 'Louis Haghe after Gaspare Fossati, Aya Sofia, 1852, British Museum 1889,0603.107. Public domain, via Wikimedia Commons',
  'use': 'Hagia Sophia as a mosque, with no modern city around it',
  'crop': 'Whole view on a blurred field; paper margin trimmed.',
  'caution': 'Shows 1852. All four minarets are Ottoman additions: there were none in May 1453.',
  'mat': True,
  'box': (0.034, 0.036, 0.968, 0.963)},
 {'key': 'p22_nuremberg_view',
  'raw': 'vavassore_schedel.png',
  'commons': "Constantinople, woodcut from Schedel's Weltchronik (1493).png",
  'mode': 'landscape',
  'title': 'Constantinople, Nuremberg Chronicle, f. 129v-130r',
  'artist': 'Workshop of Michel Wolgemut and Wilhelm Pleydenwurff',
  'date': '1493',
  'license': 'Public domain',
  'credit': 'Workshop of Wolgemut and Pleydenwurff, Nuremberg Chronicle, 1493. Public domain, via Wikimedia Commons',
  'use': 'How Europe pictured the city a generation after the fall; includes the harbour chain',
  'crop': 'Title and border trimmed; about 9% lost at each side; page fold visible. White paper toned to old paper.',
  'caution': 'Printed 40 years after the fall by artists who had not seen the city.',
  'box': (0.008, 0.066, 0.992, 0.985),
  'mid': 0.55,
  'paper': (0.93, 0.84, 0.66)},
 {'key': 'p23_theophilos',
  'raw': 'theophilos.jpg',
  'commons': 'Fall-of-constantinople-22.jpg',
  'mode': 'landscape',
  'title': 'Constantine rides out to battle, 29 May 1453',
  'artist': 'Theophilos Chatzimichael (d. 1934)',
  'date': '1928',
  'license': 'Public domain',
  'credit': 'Theophilos Chatzimichael, 1928. Public domain, via Wikimedia Commons',
  'use': 'Constantine in modern Greek folk memory; the legend after the fall',
  'crop': 'Whole painting on a blurred field.',
  'caution': 'Folk painting made 475 years later. For the legacy section only.',
  'mat': True,
  'box': (0.01, 0.01, 0.99, 0.99)}]

SIZE = {"landscape": (1920, 1080), "portrait": (780, 960)}


def curl(*args: str) -> bytes:
    return subprocess.run(["curl.exe", "-sL", "-A", UA, *args], capture_output=True).stdout


def fetch() -> None:  # a plate with original=True needs the full-size file for its tight crop
    RAW.mkdir(parents=True, exist_ok=True)
    mp = RAW / "meta.json"
    meta = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    for title in dict.fromkeys(p["commons"] for p in PLATES):
        raw = next(p["raw"] for p in PLATES if p["commons"] == title)
        if (RAW / raw).exists() and Path(raw).stem in meta:
            continue
        def info(width: int) -> dict:
            q = dict(action="query", titles="File:" + title, prop="imageinfo", iiurlwidth=width, format="json",
                     formatversion=2, iiprop="url|size|mime|extmetadata")
            return json.loads(curl(API + urllib.parse.urlencode(q)))["query"]["pages"][0]["imageinfo"][0]
        i = info(1920)
        if i["width"] > 3840:
            i = info(3840)
        orig = any(p.get("original") for p in PLATES if p["commons"] == title)
        url = i["url"] if orig or i["width"] <= 1920 else i["thumburl"]
        for _ in range(4):
            head = curl("-D", "-", "-o", str(RAW / raw), url).decode("latin1")
            if (RAW / raw).exists() and (RAW / raw).read_bytes()[:4] in (b"\x89PNG", b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xe1", b"\xff\xd8\xff\xdb", b"\xff\xd8\xff\xee"):
                break
            (RAW / raw).unlink(missing_ok=True)
            m = re.search(r"retry-after: (\d+)", head, re.I)
            time.sleep(int(m[1]) + 5 if m else 60)
        else:
            sys.exit(f"could not download {title}")
        meta[Path(raw).stem] = dict(title="File:" + title, w=i["width"], h=i["height"], url=i["url"],
                                    page=i["descriptionurl"], raw=raw,
                                    ext={k: str(v["value"]) for k, v in i["extmetadata"].items()})
        mp.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print("fetched", raw, flush=True)
        time.sleep(12)


def frame(im: Image.Image, p: dict) -> Image.Image:
    """Cut the box (fractions l,t,r,b) and fill the frame; with mat=True show the box whole on its own blurred field."""
    W, H = SIZE[p["mode"]]
    w, h = im.size
    l, t, r, b = p.get("box", (0, 0, 1, 1))
    im = im.crop((round(l * w), round(t * h), round(r * w), round(b * h)))
    if not p.get("mat"):
        im = ImageOps.fit(im, (W, H), Image.Resampling.LANCZOS, centering=p.get("center", (0.5, 0.5)))
        if p.get("dark"):  # darken one ellipse (centre x, y, radius x, y); must be declared in crop notes and credit
            cx, cy, rx, ry = p["dark"]
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).ellipse(((cx - rx) * W, (cy - ry) * H, (cx + rx) * W, (cy + ry) * H), fill=235)
            m = m.rotate(p.get("dark_rot", 0), Image.Resampling.BICUBIC, center=(cx * W, cy * H))
            im.paste((14, 12, 10), (0, 0), m.filter(ImageFilter.GaussianBlur(7)))
        return im
    bg = ImageOps.fit(im, (W, H), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(38))
    bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(0.7)).enhance(0.34)
    fg = ImageOps.contain(im, (W - 80, H - 60), Image.Resampling.LANCZOS)
    x, y = (W - fg.width) // 2, (H - fg.height) // 2
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rectangle((x + 6, y + 10, x + fg.width + 6, y + fg.height + 10), fill=190)
    bg.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(16)))
    bg.paste(fg, (x, y))
    return bg


def grade(im: Image.Image, p: dict) -> Image.Image:
    """One look for the set: common mid-tone and saturation, amber highlights, sepia shadows, faint weave, vignette."""
    a = np.asarray(im, dtype=np.float32) / 255.0
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    med = float(np.clip(np.median(lum), 0.05, 0.95))
    gam = float(np.clip(np.log(p.get("mid", 0.40)) / np.log(med), 0.80, 1.45))
    a = np.power(a, 1 + (gam - 1) * 0.7)
    lum = (a @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    sat = float(np.mean(a.max(2) - a.min(2)))
    a = lum + (a - lum) * float(np.clip(0.24 / max(sat, 0.05), 0.72, 1.12))
    a = a * np.array([1.07, 1.01, 0.88], np.float32) + np.array([0.015, 0.005, -0.004], np.float32)
    h, w = a.shape[:2]
    a += ((np.sin(np.arange(h) * 0.9)[:, None] + np.sin(np.arange(w) * 0.9)[None, :]) * 0.005)[..., None]
    if p.get("paper"):  # black-and-white prints: tone the white to old paper
        a = a * np.array(p["paper"], np.float32)
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGB")
    im = ImageEnhance.Sharpness(ImageEnhance.Contrast(im).enhance(1.08)).enhance(1.15)
    y, x = np.ogrid[:h, :w]
    rad = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2))
    vig = np.clip(1 - np.maximum(0, rad - 0.62) * 0.48, 0.45, 1)[..., None]
    return Image.fromarray((np.asarray(im, np.float32) * vig).clip(0, 255).astype(np.uint8), "RGB")


def main() -> None:
    if "--grade" not in sys.argv:
        fetch()
    meta = json.loads((RAW / "meta.json").read_text(encoding="utf-8"))
    credits, tiles = [], []
    for p in PLATES:
        src = Image.open(RAW / p["raw"]).convert("RGB")
        im = grade(frame(src, p), p)
        im.save(OUT / f"{p['key']}.jpg", quality=93, optimize=True)
        m = meta[Path(p["raw"]).stem]
        credits.append(dict(file=f"{p['key']}.jpg", title=p["title"], artist=p["artist"], date=p["date"],
                            source_url=m["page"], license=p["license"], license_url=m["ext"].get("LicenseUrl", ""),
                            credit_line=p["credit"], can_illustrate=p["use"], caution=p.get("caution", ""), licence_risk=p.get("licence_risk", ""),
                            crop_notes=p["crop"], mode=p["mode"], original_px=[m["w"], m["h"]],
                            raw_px=list(src.size), raw_file=f"raw/{p['raw']}"))
        tiles.append((p, im))
        print("graded", p["key"], src.size, flush=True)
    (OUT / "credits.json").write_text(json.dumps(credits, ensure_ascii=False, indent=2), encoding="utf-8")

    cols, tw, th = 4, 480, 320
    sheet = Image.new("RGB", (cols * tw, -(-len(tiles) // cols) * th), (18, 15, 12))
    d = ImageDraw.Draw(sheet)
    f1, f2 = (ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", s) for s in (17, 13))
    for n, (p, im) in enumerate(tiles):
        x, y = n % cols * tw, n // cols * th
        t = ImageOps.contain(im, (tw - 8, 266), Image.Resampling.LANCZOS)
        sheet.paste(t, (x + (tw - t.width) // 2, y + 4))
        d.text((x + 8, y + 272), p["key"], font=f1, fill=(255, 214, 112))
        d.text((x + 8, y + 295), f"{p['date'][:44]} | {p['license']}", font=f2, fill=(205, 195, 180))
    (EP / "review").mkdir(exist_ok=True)
    sheet.save(EP / "review/plates_sheet.png")
    print(f"PLATES_SHEET_OK {len(tiles)} plates")


if __name__ == "__main__":
    main()
