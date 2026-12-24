"""Assemble LF03 (Constantinople 1453): manifest, clip encoding, smoke sheet, chunk render, final mux and checks.

  python render_full.py manifest             list every 3D sub-shot (blender/shots_<group>.py list), check that rows add up exactly,
                                             write public/constantinople/manifest.json
  python render_full.py encode [id ...]      out/frames/<id>/*.png -> public/constantinople/shots/<id>.mp4 (skips finished clips; --force)
  python render_full.py smoke [row ...]      three stills per row -> review/smoke_full.png
  python render_full.py render               chunks (resumable) + concat + colour conversion + audio + checks -> out/episode.mp4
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

EP = Path(__file__).resolve().parent
STUDIO = EP.parents[1]
REMOTION = STUDIO / "remotion"
PUB = REMOTION / "public" / "constantinople"
SHOTS = PUB / "shots"
MANIFEST = PUB / "manifest.json"
COMP = "ConstantinopleFull"
GROUPS = ("haul", "walls", "guns", "sea", "assault")
CFG = json.loads((STUDIO.parent / "config.json").read_text(encoding="utf-8"))
FFMPEG = str(Path(CFG["ffmpeg_dir"]) / "ffmpeg.exe")
FFPROBE = str(Path(CFG["ffmpeg_dir"]) / "ffprobe.exe")
ROWS = json.loads((EP / "shots_raw.json").read_text(encoding="utf-8"))
TOTAL = int(json.loads((EP / "audio" / "timeline.json").read_text(encoding="utf-8"))["total_frames"])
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
    subs: list[dict] = []
    for g in GROUPS:
        script = EP / "blender" / f"shots_{g}.py"
        if not script.exists():
            print(f"MANIFEST: {script.name} is not there yet")
            continue
        r = subprocess.run([sys.executable, str(EP / "blender" / "run_blender.py"), str(script), "list"], capture_output=True, text=True, encoding="utf-8")
        line = next((l for l in r.stdout.splitlines() if l.startswith("[{") or l.strip() == "[]"), None)
        if r.returncode or line is None:
            raise SystemExit(f"MANIFEST: '{script.name} list' failed:\n{r.stdout[-1500:]}")
        got = json.loads(line)
        print(f"MANIFEST: {script.name}: {len(got)} sub-shots")
        subs += got
    ids = [s["id"] for s in subs]
    errors = [f"id used twice: {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    by_row: dict[str, list[dict]] = {}
    for s in subs:
        by_row.setdefault(s["row"], []).append(s)
    rows3d = {r["id"]: r for r in ROWS if r["kind"] == "3D"}
    for rid in by_row:
        if rid not in rows3d:
            errors.append(f"{rid}: sub-shots for a row that is not 3D")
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
    if missing:
        print("MANIFEST: 3D rows without any sub-shot:", " ".join(missing))
    for e in errors:
        print("MANIFEST ERROR:", e)
    if errors or missing:
        sys.exit(2)
    return out


def write_manifest(m: list[dict]) -> None:
    for s in m:
        s["ready"] = clip_ok(s)
    PUB.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST.with_suffix(".tmp")
    tmp.write_text(json.dumps(m, indent=1), encoding="utf-8")
    os.replace(tmp, MANIFEST)


def read_manifest() -> list[dict]:
    if not MANIFEST.exists():
        raise SystemExit("No manifest yet: run 'render_full.py manifest' first.")
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- encode
def encode_clip(src: Path, dst: Path, frames: int) -> None:
    """0001.png .. <frames>.png, no holes, to H.264 crf 12 limited-range bt709; the result is counted before it replaces anything."""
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
                    "-vf", "scale=1920:1080:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p", *BT709,
                    "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-g", "15", "-movflags", "+faststart", str(tmp)], check=True)
    p = probe(tmp)
    if p.get("frames") != frames or p.get("color_space") != "bt709" or p.get("pix_fmt") != "yuv420p":
        raise RuntimeError(f"{dst.name}: encoded clip is wrong: {p}")
    os.replace(tmp, dst)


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
        if not newest:
            if ids:
                print(f"ENCODE {s['id']}: no frames in {src}")
                failed += 1
            continue
        if not force and dst.exists() and dst.stat().st_mtime > newest and clip_ok(s):
            continue
        have = sum((src / f"{i:04d}.png").exists() for i in range(1, s["frames"] + 1))
        if have < s["frames"]:                                            # render_3d.py is still working on it
            waiting.append(f"{s['id']} {have}/{s['frames']}")
            continue
        t = time.time()
        try:
            encode_clip(src, dst, s["frames"])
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
    subprocess.run(["npx.cmd", "remotion", *args, "--log=error"], cwd=str(REMOTION), check=True)


def bundle() -> str:
    """One webpack bundle for all stills or chunks. The public folder is copied, so bundle again after new clips are encoded."""
    d = EP / "out" / "_bundle"
    shutil.rmtree(d, ignore_errors=True)
    npx("bundle", "src/index.ts", f"--out-dir={d}")
    return str(d)


def smoke(rows: list[str], keep_bundle: bool) -> None:
    d = EP / "review" / "smoke"
    d.mkdir(parents=True, exist_ok=True)
    pick = [r for r in ROWS if not rows or r["id"] in rows]
    targets = [(f"{r['id']}_{k}", r["start_frame"] + int((r["end_frame"] - r["start_frame"]) * q)) for r in pick for k, q in (("a", .18), ("b", .52), ("c", .88))]
    if not rows:
        targets.append(("end_a", TOTAL - 240))
    b = str(EP / "out" / "_bundle") if keep_bundle and (EP / "out" / "_bundle" / "index.html").exists() else bundle()
    imgs = []
    for name, f in targets:
        out = d / f"{name}.jpg"
        npx("still", b, COMP, str(out), f"--frame={f}", "--image-format=jpeg", "--jpeg-quality=88")
        im = Image.open(out).convert("RGB").resize((480, 270), Image.Resampling.LANCZOS)
        ImageDraw.Draw(im).text((8, 6), f"{name}  f{f}", fill=(255, 230, 120))
        imgs.append(im)
        print("SMOKE", name, f, flush=True)
    cols = 6
    sheet = Image.new("RGB", (480 * cols, 270 * math.ceil(len(imgs) / cols)), (12, 10, 9))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * 480, (i // cols) * 270))
    out = EP / "review" / "smoke_full.png"
    sheet.save(out)
    print("SMOKE_OK", out)


def render(chunk: int, concurrency: int, crf: int, allow_missing: bool) -> None:
    m = read_manifest()
    write_manifest(m)
    gaps = [s["id"] for s in m if not s["ready"]]
    norow = [r["id"] for r in ROWS if r["kind"] == "3D" and r["id"] not in {s["row"] for s in m}]
    if (gaps or norow) and not allow_missing:
        raise SystemExit(f"RENDER: clips missing: {gaps}; rows without sub-shots: {norow}. (--allow-missing renders labelled frames instead)")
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
                "--pixel-format=yuv420p", "--color-space=bt709", "--image-format=jpeg", "--jpeg-quality=95", "--muted")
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
                    "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-maxrate", "24M", "-bufsize", "48M", "-r", "30", "-frames:v", str(TOTAL),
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
    ap.add_argument("mode", choices=["manifest", "encode", "smoke", "render", "check"])
    ap.add_argument("items", nargs="*")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--keep-bundle", action="store_true")
    ap.add_argument("--allow-missing", action="store_true")
    ap.add_argument("--chunk", type=int, default=900)
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--crf", type=int, default=14)
    a = ap.parse_args()
    if a.mode == "manifest":
        build_manifest()
    elif a.mode == "encode":
        encode(a.items, a.force)
    elif a.mode == "smoke":
        smoke(a.items, a.keep_bundle)
    elif a.mode == "render":
        render(a.chunk, a.concurrency, a.crf, a.allow_missing)
    else:
        check(Path(a.items[0]) if a.items else EP / "out" / "episode.mp4")


if __name__ == "__main__":
    main()
