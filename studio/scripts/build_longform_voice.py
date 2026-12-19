"""Synthesize chaptered long-form documentary voiceover (Edge-TTS, 48 kHz PCM24) and exact scene timeline.

Reads:
  <ep>/script.md       (chapters delimited by `## Chapter N: ...`)
  <ep>/storyboard.json (scenes per chapter)

Writes:
  <ep>/audio/voice.wav       (48 kHz mono PCM24 with clean chapter card pauses)
  <ep>/audio/timeline.json   (exact start/end times for every chapter title card & every scene)
  <ep>/description.txt       (ready-to-paste YouTube description with exact 0:00 chapter timestamps)

Usage:
  studio/.venv/Scripts/python.exe studio/scripts/build_longform_voice.py <episode_dir>
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import subprocess
import tempfile
from pathlib import Path

import edge_tts
import numpy as np
import soundfile as sf

SR = 48000
VOICE = "en-US-BrianMultilingualNeural"
RATE = "+1%"
CHAPTER_CARD_S = 3.2   # title card duration before chapters 2..N
INTRO_LEAD_S = 0.6     # short breathing room before narrator speaks at 0.6s
PARA_GAP_S = 0.42      # natural breath between paragraphs
OUTRO_TAIL_S = 2.5     # clean musical tail after final line


def find_ffmpeg() -> str:
    cfg = Path(__file__).resolve().parent.parent.parent / "config.json"
    if cfg.exists():
        d = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if d and (Path(d) / "ffmpeg.exe").exists():
            return str(Path(d) / "ffmpeg.exe")
    return "ffmpeg"


def parse_script_chapters(md: str) -> list[dict]:
    chapters: list[dict] = []
    cur: dict | None = None
    for raw in md.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            if cur:
                chapters.append(cur)
            title = re.sub(r"^Chapter\s+\d+\s*:\s*", "", line[3:].strip(), flags=re.I)
            cur = {"heading": title, "paragraphs": []}
        elif line.startswith("# "):
            continue
        elif line and cur is not None:
            cur["paragraphs"].append(line)
    if cur:
        chapters.append(cur)
    return chapters


async def tts_to_wav(text: str, out_mp3: Path, out_wav: Path, ffmpeg: str) -> np.ndarray:
    for attempt in range(4):
        try:
            comm = edge_tts.Communicate(text, voice=VOICE, rate=RATE)
            await asyncio.wait_for(comm.save(str(out_mp3)), timeout=30.0)
            break
        except Exception as e:
            print(f"  tts retry {attempt+1} ({type(e).__name__})", flush=True)
            if attempt == 3:
                raise
            await asyncio.sleep(1.5)
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-i", str(out_mp3), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s24le", str(out_wav)],
        check=True,
    )
    y, _ = sf.read(str(out_wav), dtype="float64")
    nz = np.where(np.abs(y) > 0.004)[0]
    if len(nz) > 0:
        a = max(0, int(nz[0]) - int(0.04 * SR))
        b = min(len(y), int(nz[-1]) + int(0.08 * SR))
        y = y[a:b]
    return y


def fmt_ts(sec: float) -> str:
    s = int(round(sec))
    return f"{s // 60}:{s % 60:02d}"


async def build(ep: Path) -> None:
    ffmpeg = find_ffmpeg()
    script_md = (ep / "script.md").read_text(encoding="utf-8")
    sb = json.loads((ep / "storyboard.json").read_text(encoding="utf-8"))
    meta = json.loads((ep / "episode.json").read_text(encoding="utf-8"))

    parsed = parse_script_chapters(script_md)
    sb_chapters = sb["chapters"]
    if len(parsed) != len(sb_chapters):
        raise SystemExit(f"Chapter mismatch: script.md has {len(parsed)}, storyboard.json has {len(sb_chapters)}")

    chunks: list[np.ndarray] = []
    cur_t = 0.0

    def push_silence(dur_s: float) -> None:
        nonlocal cur_t
        n = int(round(dur_s * SR))
        if n > 0:
            chunks.append(np.zeros(n, dtype=np.float64))
            cur_t += n / SR

    def push_audio(arr: np.ndarray) -> None:
        nonlocal cur_t
        chunks.append(arr)
        cur_t += len(arr) / SR

    timeline_chapters: list[dict] = []
    timeline_items: list[dict] = []  # ordered list of title_card & scene segments covering [0, total_s]

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        for ci, (p_ch, s_ch) in enumerate(zip(parsed, sb_chapters)):
            ch_start = cur_t
            if ci == 0:
                push_silence(INTRO_LEAD_S)
            else:
                # Insert clean animated chapter title card before chapters 2..N
                card_start = cur_t
                push_silence(CHAPTER_CARD_S)
                timeline_items.append({
                    "kind": "chapter_card",
                    "chapter_id": s_ch["id"],
                    "title": s_ch["title"],
                    "subtitle": s_ch.get("subtitle", ""),
                    "start_s": round(card_start, 3),
                    "end_s": round(cur_t, 3),
                })

            speech_start = cur_t
            # Synthesize in 2-paragraph groups (faster + natural pacing, ~18 calls total instead of 65!)
            groups: list[str] = []
            for gi in range(0, len(p_ch["paragraphs"]), 2):
                groups.append("\n\n".join(p_ch["paragraphs"][gi : gi + 2]))
            para_spans: list[tuple[float, float, int]] = []
            for pi, text in enumerate(groups):
                mp3 = td_p / f"c{ci:02d}_p{pi:02d}.mp3"
                wav = td_p / f"c{ci:02d}_p{pi:02d}.wav"
                arr = await tts_to_wav(text, mp3, wav, ffmpeg)
                ps = cur_t
                push_audio(arr)
                pe = cur_t
                para_spans.append((ps, pe, len(text.split())))
                if pi < len(groups) - 1:
                    push_silence(PARA_GAP_S)

            if ci == len(parsed) - 1:
                push_silence(OUTRO_TAIL_S)
            else:
                push_silence(0.55)

            ch_end = cur_t
            timeline_chapters.append({
                "id": s_ch["id"],
                "title": s_ch["title"],
                "subtitle": s_ch.get("subtitle", ""),
                "timestamp": fmt_ts(ch_start),
                "start_s": round(ch_start, 3),
                "end_s": round(ch_end, 3),
                "words": sum(x[2] for x in para_spans),
            })

            vis_start = ch_start if ci == 0 else speech_start
            scenes = s_ch["scenes"]
            n_sc = len(scenes)
            span = ch_end - vis_start
            for si, sc in enumerate(scenes):
                sc_s = vis_start + span * (si / n_sc)
                sc_e = vis_start + span * ((si + 1) / n_sc)
                timeline_items.append({
                    "kind": "scene",
                    "chapter_id": s_ch["id"],
                    "id": sc["id"],
                    "image": f"frames/{sc['id']}.png",
                    "move": sc.get("move", "zoom_in"),
                    "callout": sc.get("callout"),
                    "start_s": round(sc_s, 3),
                    "end_s": round(sc_e, 3),
                })
            print(f"CH {s_ch['id']} [{fmt_ts(ch_start)} - {fmt_ts(ch_end)}] {s_ch['title']} ({len(scenes)} scenes, {sum(x[2] for x in para_spans)} words)", flush=True)

    full = np.concatenate(chunks)
    out_dir = ep / "audio"
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_wav = out_dir / "voice.wav"
    sf.write(str(voice_wav), full.astype(np.float32), SR, subtype="PCM_24")

    total_s = len(full) / SR
    tl = {
        "voice": f"edge:{VOICE} rate={RATE}",
        "sample_rate": SR,
        "duration_s": round(total_s, 3),
        "total_frames_30fps": int(round(total_s * 30)),
        "total_words": sum(c["words"] for c in timeline_chapters),
        "chapters": timeline_chapters,
        "items": timeline_items,
    }
    (out_dir / "timeline.json").write_text(json.dumps(tl, indent=2), encoding="utf-8")

    # Write ready-to-paste YouTube description with exact chapters
    ch_lines = "\n".join(f"{c['timestamp']} - {c['title']}" for c in timeline_chapters)
    desc = f"""In August 1904, thirty-two runners lined up in 90-degree Missouri heat for the Olympic Marathon — with only ONE water station across 25 miles of unpaved dirt roads.

What unfolded over the next three and a half hours was the wildest, most chaotic disaster in sports history: a purposeful dehydration experiment, choking dust clouds, a Cuban postman running in cut-off dress pants who stole rotten apples and took a roadside nap, barefoot South African runners chased a mile off-course by wild dogs, a fake winner who rode 11 miles in a motorcar, and an exhausted gold medalist fed rat poison and brandy just to stay upright.

Chapters:
{ch_lines}

Sources:
- Smithsonian Magazine ("The 1904 Olympic Marathon May Have Been the Strangest Ever")
- Olympedia & Official 1904 St. Louis Olympic Games Report
- Charles J. P. Lucas (1905), "The Olympic Games, 1904"

{meta.get('disclosure_line', '')}

#History #OlympicHistory #WeirdHistory #Documentary #AnimatedHistory #Unburied
"""
    (ep / "description.txt").write_text(desc, encoding="utf-8")
    print(f"LONGFORM_VOICE_OK {voice_wav} ({total_s:.2f}s = {fmt_ts(total_s)}, {tl['total_words']} words, {len(timeline_items)} timeline items)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    args = ap.parse_args()
    asyncio.run(build(args.episode.resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
