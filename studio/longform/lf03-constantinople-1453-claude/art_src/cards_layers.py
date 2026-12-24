"""Cut-out layers and textures for the card rows. Run from the episode folder: python <this file>"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, zoom
OUT = Path(__file__).resolve().parent
EP = OUT.parents[3] / "longform" / "lf03-constantinople-1453-claude"
sys.path.insert(0, str(EP))
from fetch_plates import PLATES, grade  # noqa: E402
P = {p["key"][:3]: p for p in PLATES}


def load(key, size, box=None):
    im = Image.open(EP / "plates" / "raw" / P[key]["raw"]).convert("RGB")
    if box: im = im.crop(box)
    return grade(im.resize(size, Image.Resampling.LANCZOS), P[key])


def mask(size, draw, blur, ref):
    m = Image.new("L", size, 0); d = ImageDraw.Draw(m); k = size[0] / ref; draw(d, lambda pts: [(x * k, y * k) for x, y in pts])
    return m.filter(ImageFilter.GaussianBlur(blur))


def cut(im, m, name):
    o = im.convert("RGBA"); o.putalpha(m); o.save(OUT / name); print(name, o.size)


# Bellini: man, arch (with hole), whole picture
S = (1566, 2113); be = load("p01", S)
MAN = [(290,440),(298,400),(330,370),(390,348),(440,338),(462,336),(478,303),(510,280),(552,279),(588,290),(596,320),(642,332),(675,362),(694,410),(710,450),(714,500),(694,562),(658,602),(616,624),(662,648),(742,698),(804,753),(856,808),(856,1072),(174,1072),(176,980),(212,893),(238,848),(308,787),(362,742),(380,706),(366,692),(369,674),(348,668),(357,620),(354,590),(348,565),(356,545),(342,522),(307,507),(292,475)]
m = mask(S, lambda d, k: d.polygon(k(MAN), fill=255), 2.5, 1044)
lum = np.asarray(be.convert("L"), np.float32); a = np.asarray(m, np.float32)
a *= np.clip(gaussian_filter(lum, 2.5) / 16 - .55, 0, 1) ** .7 if False else 1
side = np.clip((856 * 1.5 - np.arange(S[0])) / 300, 0, 1) ** .8 * np.clip((np.arange(S[0]) - 174 * 1.5) / 130, 0, 1)
fade = np.clip((1072 * 1.5 - np.arange(S[1])) / 330, 0, 1)[:, None] * np.where(np.arange(S[1])[:, None] > 700 * 1.5, side[None], np.maximum(side[None], np.clip((700 * 1.5 - np.arange(S[1])[:, None]) / 120, 0, 1)))                                 # robe melts away at the bottom
cut(be, m, "mehmed_man.png"); cut(be, Image.fromarray((a * fade).astype(np.uint8)), "mehmed_bust.png")
def hole(d, k):
    d.rectangle([(0, 0), S], fill=255); d.pieslice([k([(202, 245)])[0], k([(852, 860)])[0]], 180, 360, fill=0); d.rectangle([*k([(204, 550)]), *k([(832, 640)])], fill=0); d.rectangle([*k([(182, 636)]), *k([(851, 1068)])], fill=0)
cut(be, mask(S, hole, 1.5, 1044), "mehmed_arch.png")

# Theophilos: emperor on the white horse, over a filled background
S = (1920, 1595); th = load("p23", S)
CON = [(1115,556),(1108,585),(905,652),(893,690),(908,770),(938,768),(948,690),(1000,652),(1062,698),(1104,786),(1240,708),(1294,750),(1284,872),(1200,908),(1112,902),(1104,1018),(1240,1028),(1290,1016),(1304,1060),(1228,1132),(1264,1200),(1284,1300),(1314,1428),(1268,1434),(1250,1316),(1218,1334),(1218,1442),(1156,1434),(1172,1320),(1158,1252),(1100,1204),(1092,1242),(1060,1260),(1008,1214),(960,1200),(880,1244),(792,1314),(748,1414),(712,1404),(736,1310),(796,1240),(760,1230),(682,1264),(642,1344),(616,1322),(636,1228),(700,1182),(788,1128),(798,1084),(812,1050),(798,978),(722,964),(700,915),(752,862),(792,828),(796,778),(830,786),(850,796),(860,768),(884,788),(866,700),(846,650),(880,606),(908,634)]
m = mask(S, lambda d, k: d.polygon(k(CON), fill=255), 1.6, 1920); cut(th, m, "constantine_fig.png")
bg = np.asarray(th, np.float32); h = np.asarray(m.filter(ImageFilter.MaxFilter(9)), np.float32) / 255; w = 1 - (h > .02).astype(np.float32); fill = np.zeros_like(bg); got = np.zeros(h.shape, np.float32)
for s in (6, 14, 34, 90, 220):
    g = gaussian_filter(w, s); f = np.stack([gaussian_filter(bg[..., i] * w, s) for i in range(3)], -1) / np.maximum(g, 1e-4)[..., None]; t = np.clip(g / .12, 0, 1) * (1 - got); fill += f * t[..., None]; got += t
grain = np.random.default_rng(1).normal(0, 16, h.shape)[..., None]; out = bg * w[..., None] + (fill + grain) * (1 - w[..., None])
Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(OUT / "constantine_bg.jpg", quality=93)

load("p21", (1920, 1399)).crop((60, 130, 1860, 1142)).resize((2112, 1188), Image.Resampling.LANCZOS).save(OUT / "sophia.jpg", quality=93)
load("p14", (1920, 1382)).save(OUT / "ships1908.jpg", quality=93)
load("p02", (1200, 1776)).save(OUT / "rose.jpg", quality=93)
load("p05", (1364, 2014)).save(OUT / "chronicle.jpg", quality=93)
load("p03", (1280, 2112)).save(OUT / "accession.jpg", quality=93)

# parchment with rough edges, and a soft smoke tile
rng = np.random.default_rng(5); W, H = 1500, 1000
def fbm(h, w, base, octs=6):
    o = np.zeros((h, w), np.float32); amp = 1
    for i in range(octs):
        n = base * 2 ** i; g = rng.random((max(2, h * n // w) + 3, n + 3)).astype(np.float32); z = zoom(g, (h / (g.shape[0] - 2), w / (g.shape[1] - 2)), order=3)[:h, :w]; o += amp * z; amp *= .55
    return (o - o.min()) / (o.max() - o.min())
big, fine, fib = fbm(H, W, 3), fbm(H, W, 40, 4), gaussian_filter(rng.random((H, W)), (0.6, 5)); fib = (fib - fib.mean()) / fib.std()
y, x = np.mgrid[:H, :W]; edge = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)) + (fbm(H, W, 14, 5) - .5) * 34 - 14
v = .80 + .20 * big + .07 * (fine - .5) + .012 * fib; burn = np.clip(edge / 85, 0, 1) ** .45; v = v * (.60 + .40 * burn)
col = np.stack([v * 236, v ** 1.10 * 212, v ** 1.35 * 168], -1); al = np.clip(edge / 2.2, 0, 1) * 255
Image.fromarray(np.dstack([col, al]).clip(0, 255).astype(np.uint8), "RGBA").save(OUT / "parchment.png")
s = fbm(700, 1400, 3, 6); xx = np.linspace(0, 1, 1400); s = s * (1 - xx) + np.roll(s, 700, 1) * xx if False else s
rad = np.clip(1 - np.hypot((np.mgrid[:700, :1400][1] - 700) / 700, (np.mgrid[:700, :1400][0] - 350) / 350), 0, 1)
Image.fromarray(np.dstack([np.full((700, 1400, 3), 255, np.uint8), (np.clip((s - .38) * 1.7, 0, 1) * rad ** .7 * 255).astype(np.uint8)]), "RGBA").save(OUT / "smoke.png")

# opaque 3D stills as JPEG (much quicker to load per frame)
for n in "desk_lit desk_dark chest gold_bg pillow throne door nave dome barred family_bg giust_bg twoships fourships nightship emptysea dusk ruin".split():
    if (OUT / f"{n}.png").exists(): Image.open(OUT / f"{n}.png").convert("RGB").save(OUT / f"{n}.jpg", quality=94, subsampling=0)
