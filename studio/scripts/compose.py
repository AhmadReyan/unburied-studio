"""Final assembly: picture.mp4 + narration + music + captions (Remotion) + SFX cues (ffmpeg) -> out/episode.mp4

  compose.py <episode_dir> [--music "Crypto"] [--music-volume 0.16] [--safe-zone]

Reads captions/voice.json, cues.md (frame | file | gain_db | note) and episode.json (music, stress_words).
Media is copied into remotion/public/<slug>/ so the composition can load it with staticFile().

Music cues (file column of cues.md; frame = start; every param after the keyword is optional):
  music:drop                  legacy: 20 frames at 0.12x gain, no fades (ep03 behaviour, no new props emitted)
  music:drop N [DEPTH]        silence for N frames [frame, frame+N]; DEPTH = linear gain 0..1 (0 = true silence,
                              default 0.12 or episode.json "music_drop_depth"); 6 f fade out ending at `frame`,
                              10 f fade in after frame+N. Any explicit-N cue emits props.dropDepth (last DEPTH wins).
  music:swell N +dB           eased (smoothstep) ramp over N frames to +dB above the bed (e.g. `music:swell 60 +4`),
                              held until the next music:swell cue (use `music:swell 30 0` to come back) or the end.
                              Also accepted: dB in the gain_db column when the file cell is just `music:swell N`.
  music:resolve               ignored by compose (marker only)
episode.json keys: "music_start_s" (float; Remotion startFrom so the track's final cadence lands on the last frame;
  the tail fade becomes a 6-frame safety fade), "duck_db" (default -7 when present as a number; set null/omit to disable
  voice ducking; ducking is OFF for episodes without it so older episodes keep their exact curve),
  "music_drop_depth". CLI --duck-db overrides. Ducking is keyed on captions/voice.json words: -duck_db dB while a word is
  active, attack 4 f before word start, release 10 f after word end, back to full bed only in gaps >= 8 f.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
REMOTION = STUDIO / "remotion"


def find_bin(name: str) -> str:
    cfg = STUDIO.parent / "config.json"
    if cfg.exists():
        d = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if d and (Path(d) / f"{name}.exe").exists():
            return str(Path(d) / f"{name}.exe")
    return name


def parse_cues(md: str) -> list[dict]:
    cues = []
    for line in md.splitlines():
        if not line.startswith("|"):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) < 2 or c[0].lower() == "frame" or set(c[0]) <= {"-", ":"}:
            continue
        try:
            cues.append({"frame": int(c[0]), "file": c[1], "gain_db": float(c[2] or 0) if len(c) > 2 and c[2] else 0.0,
                         "note": c[3] if len(c) > 3 else ""})
        except ValueError:
            continue
    return cues


def find_sfx(name: str) -> Path | None:
    p = Path(name)
    if p.is_absolute() and p.exists():
        return p
    direct = STUDIO / "assets" / "sfx" / name
    if direct.exists():
        return direct
    hits = [h for h in (STUDIO / "assets" / "sfx").rglob("*") if h.is_file() and h.stem.lower() == p.stem.lower()]
    return hits[0] if hits else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--music")
    ap.add_argument("--music-volume", type=float, default=0.16)
    ap.add_argument("--duck-db", type=float, default=None, help="voice ducking depth in dB (e.g. -7); default from episode.json duck_db")
    ap.add_argument("--safe-zone", action="store_true", help="burn the IG safe-zone overlay in (review only)")
    ap.add_argument("--gl", default=None, help="Remotion --gl backend (swangle = software, for headless crashes)")
    ap.add_argument("--concurrency", default="2")
    ap.add_argument("--skip-remotion", action="store_true", help="reuse out/captioned.mp4 (only redo SFX/loudness/range)")
    args = ap.parse_args()
    ep = Path(args.episode).resolve()
    slug = ep.name
    meta = json.loads((ep / "episode.json").read_text(encoding="utf-8")) if (ep / "episode.json").exists() else {}
    voice = json.loads((ep / "captions" / "voice.json").read_text(encoding="utf-8"))
    cues = parse_cues((ep / "cues.md").read_text(encoding="utf-8")) if (ep / "cues.md").exists() else []
    total = int(voice["total_frames"])

    pub = REMOTION / "public" / slug
    pub.mkdir(parents=True, exist_ok=True)
    picture = ep / "out" / "picture.mp4"
    if not picture.exists():
        raise SystemExit(f"missing {picture}; run render.py first")
    shutil.copyfile(picture, pub / "picture.mp4")
    shutil.copyfile(ep / "audio" / "voice.wav", pub / "voice.wav")
    music_name = args.music or meta.get("music") or ""
    music_rel = ""
    if music_name:
        m = STUDIO / "assets" / "music" / (music_name if music_name.endswith(".mp3") else f"{music_name}.mp3")
        if not m.exists():
            raise SystemExit(f"music not found: {m}")
        shutil.copyfile(m, pub / "music.mp3")
        music_rel = f"{slug}/music.mp3"
    drops, swells, explicit_drop, depth_arg = [], [], False, None
    for c in cues:
        parts = c["file"].split()
        if not parts or parts[0] not in ("music:drop", "music:swell"):
            continue
        if parts[0] == "music:drop":
            if len(parts) > 1:
                explicit_drop = True
                drops.append([c["frame"], c["frame"] + int(parts[1])])
                if len(parts) > 2:
                    depth_arg = float(parts[2])
            else:
                drops.append([c["frame"], c["frame"] + 20])
        else:
            if len(parts) < 2:
                raise SystemExit(f"cue frame {c['frame']}: music:swell needs N and +dB")
            db = float(parts[2]) if len(parts) > 2 else c["gain_db"]
            swells.append({"frame": c["frame"], "len": int(parts[1]), "db": db})
    props = {
        "videoSrc": f"{slug}/picture.mp4", "audioSrc": f"{slug}/voice.wav", "musicSrc": music_rel,
        "musicVolume": args.music_volume, "musicDropRanges": drops, "words": voice["words"],
        "stressWords": meta.get("stress_words", []), "captionStyle": meta.get("caption_style", "default"), "showSafeZone": bool(args.safe_zone), "durationInFrames": total,
    }
    duck_db = args.duck_db if args.duck_db is not None else meta.get("duck_db")
    if duck_db is not None:
        props["duckDb"] = float(duck_db)
    if explicit_drop:
        props["dropDepth"] = depth_arg if depth_arg is not None else float(meta.get("music_drop_depth", 0.12))
    if swells:
        props["musicSwells"] = swells
    if meta.get("music_start_s") is not None:
        props["musicStartS"] = float(meta["music_start_s"])
    props_file = ep / "out" / "props.json"
    props_file.write_text(json.dumps(props), encoding="utf-8")

    captioned = ep / "out" / "captioned.mp4"
    cmd = ["npx", "remotion", "render", "src/index.ts", "Reel", str(captioned), f"--props={props_file}",
           "--codec=h264", "--crf=12", "--pixel-format=yuv420p", f"--concurrency={args.concurrency}", "--log=error"]
    if args.gl:
        cmd.append(f"--gl={args.gl}")
    if args.skip_remotion and captioned.exists():
        print("remotion: skipped, reusing", captioned)
    else:
        print("remotion:", " ".join(cmd[:6]))
        r = subprocess.run(cmd, cwd=REMOTION, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            print(r.stdout[-2000:], r.stderr[-2000:])
            return r.returncode

    # SFX at exact frames, then broadcast loudness and faststart
    inputs = ["-i", str(captioned)]
    filters, mix = [], ["[0:a]"]
    n = 1
    for c in cues:
        if c["file"].startswith("music:"):
            continue
        raw_spec = c["file"]
        trim_start_ms, trim_dur_ms = 0, 0
        if "@" in raw_spec:
            raw_spec, _, tspec = raw_spec.partition("@")
            parts_t = tspec.split(":")
            trim_start_ms = int(parts_t[0]) if parts_t[0] else 0
            trim_dur_ms = int(parts_t[1]) if len(parts_t) > 1 and parts_t[1] else 0
        f = find_sfx(raw_spec)
        if not f:
            print(f"WARN cue frame {c['frame']}: sfx {c['file']!r} not found")
            continue
        inputs += ["-i", str(f)]
        ms = int(round(c["frame"] / 30 * 1000))
        chain = [f"[{n}:a]aformat=sample_rates=48000:channel_layouts=stereo"]
        if trim_start_ms or trim_dur_ms:
            st = trim_start_ms / 1000.0
            if trim_dur_ms:
                dur = trim_dur_ms / 1000.0
                fade_d = min(0.15, dur * 0.25)
                chain.append(f"atrim=start={st:.3f}:duration={dur:.3f},asetpts=PTS-STARTPTS,afade=t=out:st={max(0.0, dur - fade_d):.3f}:d={fade_d:.3f}")
            else:
                chain.append(f"atrim=start={st:.3f},asetpts=PTS-STARTPTS")
        chain.append(f"volume={c['gain_db']}dB,adelay={ms}|{ms}[s{n}]")
        filters.append(",".join(chain))
        mix.append(f"[s{n}]")
        n += 1
    graph = ";".join(filters + [f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0:dropout_transition=0[m]",
                                "[m]loudnorm=I=-14:TP=-1.5:LRA=9[out]"])
    final = ep / "out" / "episode.mp4"
    # Remotion (Chrome frames) tags its h264 as full-range yuvj420p, which Instagram rejects/crushes; convert to
    # limited-range bt709 yuv420p here (re-encode, ~2 min) instead of stream-copying.
    cmd = [find_bin("ffmpeg"), "-y", *inputs, "-filter_complex", graph, "-map", "0:v", "-map", "[out]",
           "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
           "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-tune", "animation", "-maxrate", "20M", "-bufsize", "40M",
           "-profile:v", "high", "-level", "4.1", "-g", "60",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(final)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print(r.stderr[-2000:])
        return r.returncode
    print(f"EPISODE_OK {final} ({final.stat().st_size / 1e6:.1f} MB, {n - 1} sfx cues, music={music_name or 'none'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
