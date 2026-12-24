"""Long-form voice + word-locked shot timeline (v2).

Differences from build_longform_voice.py:
  - reads ONE file, <ep>/edit.md, where every line is one shot and the words spoken over it:
        ## Chapter 1: The Winner Was Poisoned
        [s33:hicks_carried | in | callout=FED RAT POISON. TWICE.] The man who won ... trainers.
        [s33:full | out] He finished with a man under each arm.
    A blank line ends a paragraph (one TTS call, one breath).
  - asks edge-tts for WordBoundary events, so every shot starts on the first word of its line
    (the v1 builder spread a chapter's images evenly over the chapter, unrelated to the words).
  - no silent chapter cards: a chapter starts after a short breath and the renderer overlays the title.

Writes:
  <ep>/audio/voice.wav      48 kHz mono PCM24
  <ep>/audio/timeline.json  chapters (v1-compatible, so synth_longform_audio.py runs unchanged), shots, words
  <ep>/script.md            plain narration (generated; edit edit.md, not this)
  <ep>/captions.srt         sentence-level subtitles to upload to YouTube

Usage:
  studio/.venv/Scripts/python.exe studio/scripts/build_longform_voice_v2.py <episode_dir>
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
INTRO_LEAD_S = 0.25
PARA_GAP_S = 0.38
CHAPTER_GAP_S = 0.95
OUTRO_TAIL_S = 2.0
SHOT_LEAD_S = 0.10   # cut lands this long before the first word of the line

LINE_RE = re.compile(r"^\[([^\]]+)\]\s*(.+)$")


def find_ffmpeg() -> str:
    cfg = Path(__file__).resolve().parent.parent.parent / "config.json"
    if cfg.exists():
        d = json.loads(cfg.read_text(encoding="utf-8")).get("ffmpeg_dir")
        if d and (Path(d) / "ffmpeg.exe").exists():
            return str(Path(d) / "ffmpeg.exe")
    return "ffmpeg"


def parse_tag(tag: str) -> dict:
    parts = [p.strip() for p in tag.split("|")]
    src = parts[0]
    image, _, region = src.partition(":")
    shot = {"image": image.strip(), "region": region.strip() or "full", "move": "auto"}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            shot[k.strip()] = v.strip()
        elif p:
            shot["move"] = p
    return shot


def parse_edit(md: str) -> tuple[str, list[dict]]:
    title = ""
    chapters: list[dict] = []
    para: list[dict] = []

    def flush() -> None:
        nonlocal para
        if para and chapters:
            chapters[-1]["paragraphs"].append(para)
        para = []

    for n, raw in enumerate(md.splitlines(), 1):
        line = raw.strip()
        if line.startswith("## "):
            flush()
            t = re.sub(r"^Chapter\s+\d+\s*:\s*", "", line[3:].strip(), flags=re.I)
            chapters.append({"title": t, "paragraphs": []})
        elif line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("//"):
            continue
        elif not line:
            flush()
        else:
            m = LINE_RE.match(line)
            if not m:
                raise SystemExit(f"edit.md line {n}: expected '[image:region | ...] text', got: {line[:60]}")
            shot = parse_tag(m.group(1))
            shot["text"] = m.group(2).strip()
            para.append(shot)
    flush()
    return title, chapters


async def tts(text: str, mp3: Path) -> list[dict]:
    for attempt in range(5):
        try:
            comm = edge_tts.Communicate(text, voice=VOICE, rate=RATE, boundary="WordBoundary")
            bounds: list[dict] = []
            with open(mp3, "wb") as f:
                async def run() -> None:
                    async for ch in comm.stream():
                        if ch["type"] == "audio":
                            f.write(ch["data"])
                        elif ch["type"] == "WordBoundary":
                            bounds.append({"s": ch["offset"] / 1e7, "d": ch["duration"] / 1e7, "w": ch["text"]})
                await asyncio.wait_for(run(), timeout=60.0)
            if bounds:
                return bounds
        except Exception as e:  # network hiccup: retry
            print(f"  tts retry {attempt + 1} ({type(e).__name__})", flush=True)
            await asyncio.sleep(2.0)
    raise SystemExit("edge-tts failed 5 times")


def fmt_ts(sec: float) -> str:
    s = int(sec)
    return f"{s // 60}:{s % 60:02d}"


def srt_ts(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


async def build(ep: Path) -> None:
    ffmpeg = find_ffmpeg()
    title, chapters = parse_edit((ep / "edit.md").read_text(encoding="utf-8"))
    chunks: list[np.ndarray] = []
    cur = 0.0

    def silence(d: float) -> None:
        nonlocal cur
        n = int(round(d * SR))
        chunks.append(np.zeros(n))
        cur += n / SR

    tl_ch, shots, words = [], [], []
    with tempfile.TemporaryDirectory() as td:
        for ci, ch in enumerate(chapters):
            silence(INTRO_LEAD_S if ci == 0 else CHAPTER_GAP_S)
            ch_start = 0.0 if ci == 0 else cur - CHAPTER_GAP_S * 0.5
            n_words = 0
            for pi, para in enumerate(ch["paragraphs"]):
                text = " ".join(s["text"] for s in para)
                mp3, wav = Path(td) / f"{ci}_{pi}.mp3", Path(td) / f"{ci}_{pi}.wav"
                bounds = await tts(text, mp3)
                subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(mp3), "-ar", str(SR), "-ac", "1",
                                "-c:a", "pcm_s24le", str(wav)], check=True)
                y, _ = sf.read(str(wav), dtype="float64")
                nz = np.where(np.abs(y) > 0.004)[0]
                a = max(0, int(nz[0]) - int(0.04 * SR))
                b = min(len(y), int(nz[-1]) + int(0.10 * SR))
                y = y[a:b]
                off = cur - a / SR
                # map each word boundary to a character position in the paragraph text
                pos, cursor = [], 0
                for bd in bounds:
                    i = text.find(bd["w"], cursor)
                    if i < 0:
                        i = cursor
                    pos.append(i)
                    cursor = i + len(bd["w"])
                    words.append({"w": bd["w"], "s": round(off + bd["s"], 3), "e": round(off + bd["s"] + bd["d"], 3)})
                # each line (shot) starts on its first word
                c0 = 0
                for li, s in enumerate(para):
                    first = next((k for k, p in enumerate(pos) if p >= c0), len(bounds) - 1)
                    t0 = off + bounds[first]["s"]
                    last = max((k for k, p in enumerate(pos) if p < c0 + len(s["text"])), default=first)
                    t1 = off + bounds[last]["s"] + bounds[last]["d"]
                    shots.append({**s, "chapter": ci + 1, "para": pi, "speech_s": round(t0, 3), "speech_e": round(t1, 3),
                                  "para_first": li == 0})
                    c0 += len(s["text"]) + 1
                chunks.append(y)
                cur += len(y) / SR
                n_words += len(text.split())
                if pi < len(ch["paragraphs"]) - 1:
                    silence(PARA_GAP_S)
            if ci == len(chapters) - 1:
                # `tail=N` on the last line holds the end-screen card for N seconds after the last word
                silence(float(shots[-1].get("tail", OUTRO_TAIL_S)))
            tl_ch.append({"id": ci + 1, "title": ch["title"], "timestamp": fmt_ts(ch_start),
                          "start_s": round(ch_start, 3), "end_s": round(cur, 3), "words": n_words})
            print(f"CH {ci + 1} [{fmt_ts(ch_start)}] {ch['title']} ({n_words} words)", flush=True)

    full = np.concatenate(chunks)
    total = len(full) / SR
    for c, nxt in zip(tl_ch, tl_ch[1:]):
        c["end_s"] = nxt["start_s"]
    # shot boundaries: cut just before the first word of each line
    for i, s in enumerate(shots):
        s["start_s"] = 0.0 if i == 0 else round(max(0.0, s["speech_s"] - SHOT_LEAD_S), 3)
    for i, s in enumerate(shots):
        s["end_s"] = shots[i + 1]["start_s"] if i + 1 < len(shots) else round(total, 3)

    (ep / "audio").mkdir(parents=True, exist_ok=True)
    sf.write(str(ep / "audio" / "voice.wav"), full.astype(np.float32), SR, subtype="PCM_24")
    # "items": chapter starts in the v1 shape so synth_longform_audio.py places its stings there
    items = [{"kind": "chapter_card", "chapter_id": c["id"], "title": c["title"], "start_s": c["start_s"],
              "end_s": c["start_s"] + CHAPTER_GAP_S} for c in tl_ch[1:]]
    tl = {"title": title, "voice": f"edge:{VOICE} rate={RATE}", "sample_rate": SR, "duration_s": round(total, 3),
          "total_frames_30fps": int(round(total * 30)), "total_words": sum(c["words"] for c in tl_ch),
          "chapters": tl_ch, "items": items, "shots": shots, "words": words}
    (ep / "audio" / "timeline.json").write_text(json.dumps(tl, indent=1, ensure_ascii=False), encoding="utf-8")

    md = [f"# {title}", ""]
    for ci, ch in enumerate(chapters):
        md += [f"## Chapter {ci + 1}: {ch['title']}", ""]
        for para in ch["paragraphs"]:
            md += [" ".join(s["text"] for s in para), ""]
    (ep / "script.md").write_text("\n".join(md), encoding="utf-8")

    srt = []
    for i, s in enumerate(shots, 1):
        end = min(s["speech_e"] + 0.25, shots[i]["speech_s"] if i < len(shots) else total)
        srt.append(f"{i}\n{srt_ts(s['speech_s'])} --> {srt_ts(end)}\n{s['text']}\n")
    (ep / "captions.srt").write_text("\n".join(srt), encoding="utf-8")

    durs = [s["end_s"] - s["start_s"] for s in shots]
    print(f"LONGFORM_VOICE_V2_OK {total:.2f}s = {fmt_ts(total)}, {tl['total_words']} words, {len(shots)} shots, "
          f"avg {np.mean(durs):.2f}s, max {max(durs):.2f}s, min {min(durs):.2f}s")
    for s in shots:
        d = s["end_s"] - s["start_s"]
        if d > 8.0 or d < 1.2:
            print(f"  WARN shot {fmt_ts(s['start_s'])} {d:.1f}s [{s['image']}:{s['region']}] {s['text'][:50]}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    asyncio.run(build(ap.parse_args().episode.resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
