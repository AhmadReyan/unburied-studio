"""Assemble LF05 (AETHER): manifest, clip encoding, smoke sheet, chunk render, final mux and checks.

  python render_full.py manifest             read out/shots_list.json (render_3d.py makes it from blender/shots_<group>.py), check that rows add up exactly,
                                             write public/aether/manifest.json
  python render_full.py encode [id ...]      out/frames/<id>/*.png -> public/aether/shots/<id>.mp4 (skips finished clips; --force)
  python render_full.py finish <id> <frames> <row> <code>   used by render_3d.py: encode one sub-shot, check it, then delete its PNGs (KEEP_PNG_ROWS keep them)
  python render_full.py smoke [row ...]      three stills per row -> review/smoke_full.png
  python render_full.py render               chunks (resumable) + concat + colour conversion + audio + checks -> out/episode.mp4
  python render_full.py test 5990-6110      a short range with the final settings, without sound -> out/test_*.mp4
  python render_full.py sample 4066-4203 10656-10774 ...   those pieces of the film with sound, joined with 8 black frames, final settings -> out/motion_test.mp4
  python render_full.py check [file]         final checks only
Run from the episode folder with ../../.venv/Scripts/python.exe.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

import clip_store as store

EP = Path(__file__).resolve().parent
STUDIO = EP.parents[1]
REMOTION = STUDIO / "remotion"
PUB = REMOTION / "public" / "aether"
SHOTS = PUB / "shots"
MANIFEST = PUB / "manifest.json"
COMP = "AetherFull"
LIST = EP / "out" / "shots_list.json"
BG = ()              # quote cards that play over our own 3D
CFG = json.loads((STUDIO.parent / "config.json").read_text(encoding="utf-8"))
FFMPEG = str(Path(CFG["ffmpeg_dir"]) / "ffmpeg.exe")
FFPROBE = str(Path(CFG["ffmpeg_dir"]) / "ffprobe.exe")
ROWS = json.loads((EP / "shots_raw.json").read_text(encoding="utf-8"))
TOTAL = int(json.loads((EP / "audio" / "timeline.json").read_text(encoding="utf-8"))["total_frames"])
# Picture quality per row: fog and night show colour steps when their fine grain is lost, so they get more bits at every step.
#          rows                                                        clip crf  clip tune   frames from Remotion  bits in the final encode
QUALITY = {
    "fog":    (("s43", "s44", "s51"),                                     10,      "grain",    "png",                1.8),
    "dark":   (("s01", "s02", "s03", "s04", "s07", "s16", "s23", "s27", "s37", "s40", "s42", *(f"s{n}" for n in range(45, 50)), *(f"s{n}" for n in range(54, 60))),  10,      "grain",    "png",                1.8),
    "normal": ((),                                                        12,      None,       "jpeg",               1.0),   # every other row
}
CHUNK_CRF, FINAL_CRF = 8, 15
# Rows whose PNGs stay on disk after encoding (main session's rule, 2026-12-24). The film itself never reads PNGs: Remotion plays public/aether/shots/<id>.mp4
# for every row, and "png" above is only the format of the pictures Remotion hands to its encoder. Set this to () to free their space as well.
KEEP_PNG_ROWS = ()                                      # LF05: a checked clip is enough, the disk is small


def quality(row: str) -> tuple:
    return next((q for q in QUALITY.values() if row in q[0]), QUALITY["normal"])


BT709 = ["-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]


def probe(path: Path) -> dict:
    """Counted frames plus stream facts; {} when the file is missing or broken."""
    if not path.exists() or path.stat().st_size < 1000:
        return {}
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                        "stream=nb_read_packets,width,height,r_frame_rate,pix_fmt,color_range,color_space,bit_rate", "-of", "json", str(path)],
                       capture_output=True, text=True)
    try:
        s = json.loads(r.stdout)["streams"][0]
    except (json.JSONDecodeError, KeyError, IndexError):
        return {}
    s["frames"] = int(s.get("nb_read_packets", -1))
    return s


def clip_ok(m: dict) -> bool:
    p = probe(SHOTS / f"{m['id']}.mp4")
    return bool(p) and p["frames"] == m["frames"] and p["r_frame_rate"] == "30/1" and (p["width"], p["height"]) == (1920, 1080)


# ---------------------------------------------------------------- manifest
def build_manifest() -> list[dict]:
    if not LIST.exists():
        raise SystemExit("MANIFEST: out/shots_list.json is missing: run 'render_3d.py status' first (it asks every shots_<group>.py)")
    newer = [f.name for f in (EP / "blender").glob("shots_*.py") if f.name != "shots_charge_test.py" and f.stat().st_mtime > LIST.stat().st_mtime]
    if newer:
        print("MANIFEST WARNING: shots_list.json is older than", ", ".join(newer), "- run 'render_3d.py status' first")
    subs: list[dict] = json.loads(LIST.read_text(encoding="utf-8"))
    ids = [s["id"] for s in subs]
    errors = [f"id used twice: {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    by_row: dict[str, list[dict]] = {}
    for s in subs:
        by_row.setdefault(s["row"], []).append(s)
    rows3d = {r["id"]: r for r in ROWS if r["kind"] == "3D" or r["id"] in BG}
    recut = {r["id"] for r in ROWS if r["kind"] == "CLIPS"}                  # the new opening: hook.tsx plays pieces of these older clips itself
    for rid in by_row:
        if rid not in rows3d and rid not in recut:
            errors.append(f"{rid}: sub-shots for a row that has no 3D")
    missing = []
    for rid, r in rows3d.items():
        want = r["end_frame"] - r["start_frame"]
        parts = sorted(by_row.get(rid, []), key=lambda s: s["at"])
        if not parts:
            missing.append(rid)
            continue
        pos = 0
        for s in parts:
            if s["at"] != pos:
                errors.append(f"{rid}: {s['id']} starts at {s['at']}, expected {pos} ({'gap' if s['at'] > pos else 'overlap'} of {abs(s['at'] - pos)})")
            pos = s["at"] + s["frames"]
        if pos != want:
            errors.append(f"{rid}: sub-shots end at {pos}, the row has {want} frames")
    order = {r["id"]: i for i, r in enumerate(ROWS)}
    subs = sorted((s for s in subs if s["row"] in rows3d), key=lambda s: (order[s["row"]], s["at"]))
    out = [{"id": s["id"], "row": s["row"], "at": s["at"], "frames": s["frames"]} for s in subs]
    write_manifest(out)
    print(f"MANIFEST: {len(out)} sub-shots, {sum(m['ready'] for m in out)} clips ready -> {MANIFEST}")
    old = [m["id"] for m in out if m["ready"] and m["state"] != "good"]
    if old:
        print("MANIFEST: clips made with older code or never checked:", " ".join(old))
    if missing:
        print("MANIFEST: 3D rows without any sub-shot:", " ".join(missing))
    for e in errors:
        print("MANIFEST ERROR:", e)
    if errors or missing:
        sys.exit(2)
    return out


def write_manifest(m: list[dict]) -> None:
    for s in m:
        s["state"] = store.clip_state(s["id"], s["frames"], SHOTS / f"{s['id']}.mp4")
        s["ready"] = s["state"] == "good" or clip_ok(s)
    PUB.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST.with_suffix(".tmp")
    tmp.write_text(json.dumps(m, indent=1), encoding="utf-8")
    os.replace(tmp, MANIFEST)


def read_manifest() -> list[dict]:
    if not MANIFEST.exists():
        raise SystemExit("No manifest yet: run 'render_full.py manifest' first.")
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- encode
def encode_clip(src: Path, dst: Path, frames: int, row: str) -> None:
    """0001.png .. <frames>.png, no holes, to H.264 (crf and tune from QUALITY) limited-range bt709; the result is counted before it replaces anything."""
    holes = [i for i in range(1, frames + 1) if not (src / f"{i:04d}.png").exists()]
    if holes:
        raise RuntimeError(f"{src.name}: {len(holes)} of {frames} frames missing (first: {holes[0]:04d})")
    if (src / f"{frames + 1:04d}.png").exists():
        raise RuntimeError(f"{src.name}: more PNGs than the {frames} frames in the manifest (old render?)")
    bad = [i for i in range(1, frames + 1) if (src / f"{i:04d}.png").stat().st_size < 20_000]
    if bad:
        raise RuntimeError(f"{src.name}: suspiciously small frames, probably cut off: {bad[:5]}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.stem + ".tmp.mp4")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-framerate", "30", "-start_number", "1", "-i", str(src / "%04d.png"), "-frames:v", str(frames),
                    "-vf", "scale=1920:1080:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709", *BT709,   # setparams: labels only; Blender's PNGs say sRGB
                    "-c:v", "libx264", "-crf", str(quality(row)[1]), *(["-tune", quality(row)[2], "-aq-mode", "3"] if quality(row)[2] else []), "-preset", "medium", "-g", "15", "-movflags", "+faststart", str(tmp)], check=True, creationflags=store.LOW)
    p = probe(tmp)
    if p.get("frames") != frames or p.get("color_space") != "bt709" or p.get("pix_fmt") != "yuv420p":
        raise RuntimeError(f"{dst.name}: encoded clip is wrong: {p}")
    with open(tmp, "r+b") as fh:
        os.fsync(fh.fileno())                                             # on the disk, not only in memory, before any PNG may go
    os.replace(tmp, dst)


def encode_checked(sid: str, frames: int, row: str, code: str | None) -> None:
    """Encode, read the whole clip back, compare it with its PNGs, and only then mark it as good. Raises RuntimeError on any doubt."""
    src, dst = store.FRAMES / sid, SHOTS / f"{sid}.mp4"
    if code is None or code != store.code_print(sid):
        raise RuntimeError(f"{sid}: the PNGs were made with older or unknown code")
    encode_clip(src, dst, frames, row)
    bad = store.decode_problem(dst, frames, FFMPEG, FFPROBE) or store.picture_problem(sid, dst, frames, FFMPEG)
    if bad:
        raise RuntimeError(f"{sid}: {bad}")
    store.mark_clip(sid, frames, dst, code)


def finish(sid: str, frames: int, row: str, code: str) -> bool:
    """One rendered sub-shot -> checked clip -> PNGs deleted. The PNGs stay on any doubt."""
    t = time.time()
    try:
        store.real_folder(sid)
        encode_checked(sid, frames, row, code)
        mb = (SHOTS / f"{sid}.mp4").stat().st_size / 1e6
        if row in KEEP_PNG_ROWS:
            print(f"FINISH {sid}: clip good ({mb:.1f} MB), PNGs kept because of KEEP_PNG_ROWS, {time.time() - t:.0f}s", flush=True)
        else:
            gb = store.delete_pngs(sid)
            print(f"FINISH {sid}: clip good ({mb:.1f} MB), PNGs deleted ({gb:.2f} GB), {time.time() - t:.0f}s, {store.free_gb():.1f} GB free", flush=True)
        return True
    except (RuntimeError, OSError, KeyError, subprocess.CalledProcessError) as e:
        print(f"FINISH {sid}: PNGS KEPT, {e}", flush=True)
        return False


def encode(ids: list[str], force: bool) -> None:
    m = read_manifest()
    known = {s["id"] for s in m}
    for i in ids:
        if i not in known:
            raise SystemExit(f"ENCODE: {i} is not in the manifest")
    failed = 0
    waiting: list[str] = []
    for s in m:
        if ids and s["id"] not in ids:
            continue
        src, dst = EP / "out" / "frames" / s["id"], SHOTS / f"{s['id']}.mp4"
        newest = max((p.stat().st_mtime for p in src.glob("*.png")), default=0) if src.exists() else 0
        state = store.clip_state(s["id"], s["frames"], dst)
        if not newest:
            if state == "good":                                           # its PNGs were deleted after the check: done
                continue
            if state == "stale":
                print(f"ENCODE {s['id']}: the clip is older than the shot's code and there are no PNGs: render it again")
                failed += 1
            elif ids:
                print(f"ENCODE {s['id']}: no frames in {src}")
                failed += 1
            continue
        if not force and state == "good" and dst.stat().st_mtime > newest:
            continue
        have = sum((src / f"{i:04d}.png").exists() for i in range(1, s["frames"] + 1))
        if have < s["frames"]:                                            # render_3d.py is still working on it
            waiting.append(f"{s['id']} {have}/{s['frames']}")
            continue
        t = time.time()
        try:
            encode_checked(s["id"], s["frames"], s["row"], store.frames_code(s["id"]))
            print(f"ENCODE {s['id']}: {s['frames']} frames, {dst.stat().st_size / 1e6:.1f} MB, {time.time() - t:.1f}s", flush=True)
            write_manifest(m)
        except RuntimeError as e:
            print("ENCODE SKIPPED:", e, flush=True)
            failed += 1
    write_manifest(m)
    if waiting:
        print("ENCODE: not fully rendered yet:", ", ".join(waiting))
    print(f"ENCODE: {sum(s['ready'] for s in m)}/{len(m)} clips ready; {failed} problem(s)")
    if failed:
        sys.exit(2)


# ---------------------------------------------------------------- remotion
def npx(*args: str) -> None:
    subprocess.run([sys.executable, str(EP / "run_heavy.py"), str(REMOTION), "npx", "remotion", *args, "--log=error"], check=True, stdout=subprocess.DEVNULL)


def bundle() -> str:
    """One webpack bundle for all stills or chunks. The bundle links to public/aether, so new clips show up without a new bundle; code changes need one."""
    d = EP / "out" / "_bundle"
    link = d / "public" / "aether"                                       # Remotion copies the folder link as a link: take it away first, so that
    if link.exists() and link.resolve() == PUB.resolve():                 # clearing the old bundle can never reach the real clips
        os.rmdir(link)
    shutil.rmtree(d, ignore_errors=True)
    pub = EP / "out" / "_public"                                          # only this film's files: the whole public folder is over 2 GB
    pub.mkdir(parents=True, exist_ok=True)
    if not (pub / "aether").exists():
        subprocess.run(["cmd", "/c", "mklink", "/J", str(pub / "aether"), str(PUB)], check=True, capture_output=True)
    npx("bundle", "src/index.ts", f"--out-dir={d}", f"--public-dir={pub}")
    return str(d)


def smoke(rows: list[str], keep_bundle: bool) -> None:
    d = EP / "review" / "smoke"
    d.mkdir(parents=True, exist_ok=True)
    pick = [r for r in ROWS if not rows or r["id"] in rows]
    targets = [(f"{r['id']}_{k}", r["start_frame"] + int((r["end_frame"] - r["start_frame"]) * q)) for r in pick for k, q in (("a", .18), ("b", .52), ("c", .88))]
    if not rows:
        targets.append(("end_a", TOTAL - 240))
    b = str(EP / "out" / "_bundle") if keep_bundle and (EP / "out" / "_bundle" / "index.html").exists() else bundle()
    subprocess.run([sys.executable, str(EP / "run_heavy.py"), str(EP), "node", "stills.mjs", "still", b, str(d), "0.5", *(f"{n}:{f}" for n, f in targets)], check=True)
    imgs = []
    for name, f in targets:
        im = Image.open(d / f"{name}.jpg").convert("RGB").resize((480, 270), Image.Resampling.LANCZOS)
        ImageDraw.Draw(im).text((8, 6), f"{name}  f{f}", fill=(255, 230, 120))
        imgs.append(im)
    cols = 6
    sheet = Image.new("RGB", (480 * cols, 270 * math.ceil(len(imgs) / cols)), (12, 10, 9))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * 480, (i // cols) * 270))
    out = EP / "review" / "smoke_full.png"
    sheet.save(out)
    print("SMOKE_OK", out)


def frame_format(a: int, z: int) -> list[str]:
    """PNG frames when film frames a..z touch a fog or night row (JPEG halves the colour detail and smooths grain), JPEG 95 otherwise."""
    png = any(quality(r["id"])[3] == "png" for r in ROWS if r["start_frame"] <= z and r["end_frame"] > a)
    return ["--image-format=png"] if png else ["--image-format=jpeg", "--jpeg-quality=95"]


def zones() -> str:
    z = [f"{r['start_frame']},{r['end_frame'] - 1},b={quality(r['id'])[4]}" for r in ROWS if quality(r["id"])[4] != 1.0]
    return "aq-mode=3:zones=" + "/".join(z)


SAMPLE_GAP = 8                                                            # black frames between two pieces of a sample


def newest_mix() -> Path:
    """audio/master*.wav, the latest one that has the length of the film"""
    for f in sorted((EP / "audio").glob("master*.wav"), key=lambda p: -p.stat().st_mtime):
        r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip()
        if r and abs(float(r) - TOTAL / 30) < .1:
            return f
    raise SystemExit("SAMPLE: no audio/master*.wav with the length of the film")


def sample(items: list[str], concurrency: int, crf: int, sound: Path | None = None, serve: str | None = None, out: Path | None = None) -> None:
    """Pieces of the film exactly as they will look in it, with words and sound. Uses only good clips. Rendered pieces are reused while nothing they show has changed."""
    parts = [tuple(map(int, i.split("-"))) for i in items]
    if not parts or any(not 0 <= a < z < TOTAL for a, z in parts):
        raise SystemExit("SAMPLE: give film frame ranges, for example 4066-4203 10656-10774")
    m = read_manifest()
    write_manifest(m)
    start = {r["id"]: r["start_frame"] for r in ROWS}
    used = [[s for s in m if start[s["row"]] + s["at"] <= z and start[s["row"]] + s["at"] + s["frames"] > a] for a, z in parts]
    bad = sorted({f"{s['id']} ({s['state']})" for u in used for s in u if s["state"] != "good"})
    for (a, z), u in zip(parts, used):                                    # no labelled grey frames in a sample
        have = {f for s in u for f in range(start[s["row"]] + s["at"], start[s["row"]] + s["at"] + s["frames"])}
        bad += [f"{r['id']} (no sub-shot)" for r in ROWS if (r["kind"] == "3D" or r["id"] in BG) and set(range(max(a, r["start_frame"]), min(z + 1, r["end_frame"]))) - have]
    if bad:
        raise SystemExit(f"SAMPLE: these clips are not finished: {bad}")
    sound, out = sound or newest_mix(), out or EP / "out" / "motion_test.mp4"
    cd = out.parent / "_sample"
    cd.mkdir(parents=True, exist_ok=True)
    src = max(p.stat().st_mtime for p in [*(REMOTION / "src" / "aether").glob("*.ts*"), EP / "shots_raw.json"])
    files, t0 = [], time.time()
    for (a, z), u in zip(parts, used):
        f = cd / f"p_{a:05d}_{z:05d}.mp4"
        files.append(f)
        if f.exists() and f.stat().st_mtime > max([src, *((SHOTS / f"{s['id']}.mp4").stat().st_mtime for s in u)]) and probe(f).get("frames") == z - a + 1:
            continue
        serve = serve or bundle()
        t, tmp = time.time(), f.with_name(f.stem + ".tmp.mp4")
        npx("render", serve, COMP, str(tmp), f"--frames={a}-{z}", f"--concurrency={concurrency}", "--codec=h264", f"--crf={crf}",
            "--pixel-format=yuv420p", "--color-space=bt709", *frame_format(a, z), "--muted")
        if probe(tmp).get("frames") != z - a + 1:
            raise SystemExit(f"SAMPLE: piece {a}-{z} has {probe(tmp).get('frames')} frames")
        os.replace(tmp, f)
        print(f"SAMPLE piece {a}-{z}: {time.time() - t:.0f}s", flush=True)
    graph, zone, joined, pos = [], [], [], 0
    for i, ((a, z), f) in enumerate(zip(parts, files)):
        n = z - a + 1
        gap = SAMPLE_GAP if i < len(parts) - 1 else 0
        rng = "tv" if probe(f).get("color_range") == "tv" else "pc"
        graph.append(f"[{i}:v]scale=in_range={rng}:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p,setsar=1,tpad=stop={gap}:color=black[v{i}]")
        graph.append(f"[{len(parts)}:a]atrim=start_sample={a * 1600}:end_sample={(z + 1) * 1600},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={n / 30 - .1:.4f}:d=0.1,apad=pad_len={gap * 1600}[a{i}]")
        joined.append(f"[v{i}][a{i}]")
        for r in ROWS:
            lo, hi, b = max(a, r["start_frame"]), min(z, r["end_frame"] - 1), quality(r["id"])[4]
            if lo <= hi and b != 1.0:
                zone.append(f"{pos + lo - a},{pos + hi - a},b={b}")
        pos += n + gap
    graph.append("".join(joined) + f"concat=n={len(parts)}:v=1:a=1[v][a]")
    subprocess.run([FFMPEG, "-y", "-v", "error", *(x for f in files for x in ("-i", str(f))), "-i", str(sound), "-filter_complex", ";".join(graph), "-map", "[v]", "-map", "[a]", *BT709,
                    "-c:v", "libx264", "-preset", "slow", "-crf", str(FINAL_CRF), "-x264-params", "aq-mode=3" + (":zones=" + "/".join(zone) if zone else ""), "-maxrate", "45M", "-bufsize", "90M", "-r", "30",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", str(out)], check=True)
    p = probe(out)
    mbps = int(p.get("bit_rate", 0)) / 1e6
    md5 = subprocess.run([FFMPEG, "-v", "error", "-i", str(out), "-map", "0:v:0", "-f", "framemd5", "-"], capture_output=True, text=True).stdout
    h = [l.split(",")[-1].strip() for l in md5.splitlines() if l and not l.startswith("#")]
    black, q = set(), 0
    for a, z in parts:
        q += z - a + 1
        black |= set(range(q, q + SAMPLE_GAP))
        q += SAMPLE_GAP
    same = [i for i in range(1, len(h)) if h[i] == h[i - 1] and i not in black]
    dur = {s["codec_type"]: float(s["duration"]) for s in json.loads(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", str(out)], capture_output=True, text=True).stdout)["streams"]}
    ok = p.get("frames") == pos and (p["width"], p["height"], p["r_frame_rate"]) == (1920, 1080, "30/1") and p.get("color_space") == "bt709" and not same and abs(dur["audio"] - dur["video"]) < .1
    print(f"SAMPLE {'OK' if ok else 'FAILED'}: {p.get('frames')} frames (want {pos}), {pos / 30:.1f}s, {mbps:.1f} Mbps{'' if mbps >= 8 else ' (under 8)'}, repeated frames {same[:8]}, sound {sound.name} {dur}, {time.time() - t0:.0f}s\n{out}")
    if not ok:
        sys.exit(3)


def test_range(a: int, z: int, concurrency: int, crf: int) -> None:
    """Film frames a..z (inclusive) with the final settings, no sound, no gaps check -> out/test_<a>_<z>.mp4"""
    write_manifest(read_manifest())
    out = EP / "out" / f"test_{a}_{z}.mp4"
    t = time.time()
    npx("render", bundle(), COMP, str(out), f"--frames={a}-{z}", f"--concurrency={concurrency}", "--codec=h264", f"--crf={crf}",
        "--pixel-format=yuv420p", "--color-space=bt709", *frame_format(a, z), "--muted")
    p = probe(out)
    good = p.get("frames") == z - a + 1 and (p["width"], p["height"]) == (1920, 1080) and p.get("color_space") == "bt709"
    print(f"TEST {'OK' if good else 'FAILED'}: {p.get('frames')} frames, {time.time() - t:.0f}s, {p}")
    if not good:
        sys.exit(3)


def render(chunk: int, concurrency: int, crf: int, allow_missing: bool) -> None:
    m = read_manifest()
    write_manifest(m)
    gaps = [f"{s['id']} ({s['state']})" for s in m if not s["ready"] or s["state"] != "good"]
    norow = [r["id"] for r in ROWS if (r["kind"] == "3D" or r["id"] in BG) and r["id"] not in {s["row"] for s in m}]
    if (gaps or norow) and not allow_missing:
        raise SystemExit(f"RENDER: clips missing, unchecked or older than their code: {gaps}; rows without sub-shots: {norow}. (--allow-missing renders labelled frames instead)")
    master = EP / "audio" / "master.wav"
    if not master.exists():
        raise SystemExit("RENDER: audio/master.wav is missing")
    cd = EP / "out" / "_chunks"
    cd.mkdir(parents=True, exist_ok=True)
    ranges = [(a, min(TOTAL, a + chunk) - 1) for a in range(0, TOTAL, chunk)]
    files = [cd / f"c_{a:05d}_{z:05d}.mp4" for a, z in ranges]
    todo = [(r, f) for r, f in zip(ranges, files) if probe(f).get("frames") != r[1] - r[0] + 1]
    print(f"RENDER: {len(files)} chunks, {len(todo)} to do. Delete out/_chunks/*.mp4 after any picture change.", flush=True)
    if todo:
        b = bundle()
        for (a, z), f in todo:
            t = time.time()
            tmp = f.with_name(f.stem + ".tmp.mp4")
            npx("render", b, COMP, str(tmp), f"--frames={a}-{z}", f"--concurrency={concurrency}", "--codec=h264", f"--crf={crf}",
                "--pixel-format=yuv420p", "--color-space=bt709", *frame_format(a, z), "--muted")
            n = probe(tmp).get("frames")
            if n != z - a + 1:
                raise SystemExit(f"RENDER: chunk {a}-{z} has {n} frames")
            os.replace(tmp, f)
            print(f"RENDER chunk {a}-{z}: {time.time() - t:.0f}s ({(z - a + 1) / (time.time() - t):.2f} fps)", flush=True)
    lst = cd / "concat.txt"
    lst.write_text("".join(f"file '{f.as_posix()}'\n" for f in files), encoding="utf-8")
    raw = EP / "out" / "_raw_concat.mp4"
    subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw)], check=True)
    rp = probe(raw)
    if rp.get("frames") != TOTAL:
        raise SystemExit(f"RENDER: concat has {rp.get('frames')} frames, expected {TOTAL}")
    src_range = "tv" if rp.get("color_range") == "tv" else "pc"          # --color-space=bt709 already gives limited range; older settings gave full
    final = EP / "out" / "episode.mp4"
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(raw), "-i", str(master), "-map", "0:v:0", "-map", "1:a:0",
                    "-vf", f"scale=in_range={src_range}:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p", *BT709,
                    "-c:v", "libx264", "-preset", "slow", "-crf", str(FINAL_CRF), "-x264-params", zones(), "-maxrate", "45M", "-bufsize", "90M", "-r", "30", "-frames:v", str(TOTAL),
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{TOTAL / 30:.4f}", "-movflags", "+faststart", str(final)], check=True)
    check(final)


# ---------------------------------------------------------------- checks
def check(f: Path) -> None:
    ok = True

    def say(good: bool, text: str) -> None:
        nonlocal ok
        ok &= good
        print(("PASS " if good else "FAIL ") + text, flush=True)

    p = probe(f)
    if not p:
        raise SystemExit(f"CHECK: cannot read {f}")
    say(p["frames"] == TOTAL, f"frames {p['frames']} (want {TOTAL})")
    say((p["width"], p["height"]) == (1920, 1080), f"size {p['width']}x{p['height']}")
    say(p["r_frame_rate"] == "30/1", f"rate {p['r_frame_rate']}")
    say(p.get("pix_fmt") == "yuv420p" and p.get("color_range") == "tv" and p.get("color_space") == "bt709", f"colour {p.get('pix_fmt')} {p.get('color_range')} {p.get('color_space')}")
    mbps = int(p.get("bit_rate", 0)) / 1e6
    say(mbps >= 8, f"video bitrate {mbps:.1f} Mbps (want 8+)")
    d = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", str(f)], capture_output=True, text=True).stdout
    dur = {s["codec_type"]: float(s["duration"]) for s in json.loads(d)["streams"] if "duration" in s}
    say("audio" in dur and abs(dur["audio"] - dur["video"]) < .1, f"durations {dur}")
    if "audio" in dur:
        e = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", str(f), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        tail = e[e.rfind("Summary:"):]
        i, tp = re.search(r"I:\s+(-?[\d.]+) LUFS", tail), re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
        if i and tp:
            say(abs(float(i[1]) + 14) <= .7, f"loudness {i[1]} LUFS (want -14)")
            say(float(tp[1]) <= -.9, f"true peak {tp[1]} dBTP (want -1 or lower)")
        else:
            say(False, "loudness could not be measured")
    e = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", str(f), "-map", "0:v:0", "-vf", "scale=960:540,mpdecimate=hi=200:lo=100:frac=0.10,showinfo", "-fps_mode", "passthrough", "-f", "null", "-"],
                       capture_output=True, text=True)
    kept = sorted({round(float(t) * 30) for t in re.findall(r"pts_time:([\d.]+)", e.stderr)})
    if not kept:
        say(False, "duplicate frames could not be measured")
    drops = [n for a, b in zip(kept, kept[1:] + [TOTAL]) for n in range(a + 1, b)]
    runs: list[list[int]] = []
    for n in drops:
        if runs and n == runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    longest = max((b - a + 1 for a, b in runs), default=0)
    say(len(drops) / TOTAL < .03 and longest <= 6, f"near-duplicate frames {len(drops)} ({len(drops) / TOTAL:.2%}), longest run {longest}")
    for a, b in sorted(runs, key=lambda r: r[0] - r[1])[:8]:
        row = next((r["id"] for r in ROWS if r["start_frame"] <= a < r["end_frame"]), "end")
        print(f"     still picture: frames {a}-{b} ({row})")
    print("CHECK_OK" if ok else "CHECK_FAILED", f)
    if not ok:
        sys.exit(3)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["manifest", "encode", "finish", "smoke", "render", "test", "sample", "check"])
    ap.add_argument("items", nargs="*")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--keep-bundle", action="store_true")
    ap.add_argument("--allow-missing", action="store_true")
    ap.add_argument("--chunk", type=int, default=900)
    ap.add_argument("--concurrency", type=int, default=1)
    ap.add_argument("--crf", type=int, default=CHUNK_CRF)
    a = ap.parse_args()
    if a.mode == "manifest":
        build_manifest()
    elif a.mode == "encode":
        encode(a.items, a.force)
    elif a.mode == "finish":
        sys.exit(0 if finish(a.items[0], int(a.items[1]), a.items[2], a.items[3]) else 4)
    elif a.mode == "smoke":
        smoke(a.items, a.keep_bundle)
    elif a.mode == "test":
        test_range(*map(int, a.items[0].split("-")), a.concurrency, a.crf)
    elif a.mode == "sample":
        sample(a.items, a.concurrency, a.crf)
    elif a.mode == "render":
        render(a.chunk, a.concurrency, a.crf, a.allow_missing)
    else:
        check(Path(a.items[0]) if a.items else EP / "out" / "episode.mp4")


if __name__ == "__main__":
    main()
