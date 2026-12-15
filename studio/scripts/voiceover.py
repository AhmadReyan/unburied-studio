"""Local high-craft storytelling voiceover + word-level timestamp pipeline.

Uses Kokoro-82M (kokoro-onnx) with custom blended voices, explicit dramatic beat
pauses ([pause=0.4]), an FFmpeg studio voice processing chain, and faster-whisper
word-level alignment for Remotion captions.

Engines: kokoro (default, local) and edge (edge-tts neural voices). The edge engine
has two chunking modes (--edge-chunks):
  acts   (default) joins the script into ~3 act paragraphs, strips every [pause=X]
         and puts a fixed 0.24 s gap between acts.
  pause  splits the script only at [pause=X] marks with X >= 0.3, synthesizes each
         chunk, and inserts exactly X seconds of digital silence (48 kHz mono)
         between chunks. Marks with X < 0.3 are dropped and the text stays merged
         for prosody. Same polish chain and Whisper captions, so voice.json word
         frames include the inserted silences.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

STUDIO_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = STUDIO_DIR / "models" / "kokoro"
MODEL_PATH = MODELS_DIR / "kokoro-v1.0.onnx"
VOICES_PATH = MODELS_DIR / "voices-v1.0.bin"

# Curated storytelling voice presets (single or weighted blends)
VOICE_PRESETS: dict[str, str | list[tuple[str, float]]] = {
    # Signature warm cinematic narrator (blended British fable + American warm male)
    "narrator": [("bm_fable", 0.55), ("am_michael", 0.45)],
    # Punchy modern US explainer (blended warm + crisp)
    "storyteller_us": [("am_michael", 0.60), ("am_eric", 0.40)],
    # Classic dramatic museum/history narrator
    "historian_uk": [("bm_fable", 0.70), ("bm_george", 0.30)],
    # Warm engaging female storyteller
    "storyteller_f": [("af_heart", 0.70), ("af_bella", 0.30)],
    # Raw single voices also supported directly by passing their Kokoro name
}

PAUSE_RE = re.compile(r"\[pause=([0-9]*\.?[0-9]+)\]", re.IGNORECASE)


def find_ffmpeg() -> str:
    cfg = STUDIO_DIR.parent / "config.json"
    if cfg.exists():
        data = json.loads(cfg.read_text(encoding="utf-8"))
        ffdir = data.get("ffmpeg_dir")
        if ffdir:
            cand = Path(ffdir) / "ffmpeg.exe"
            if cand.exists():
                return str(cand)
    found = shutil.which("ffmpeg")
    if not found:
        raise RuntimeError("ffmpeg not found on PATH or in config.json")
    return found


def resolve_voice(kokoro: Kokoro, voice_spec: str) -> np.ndarray | str:
    if voice_spec in VOICE_PRESETS:
        spec = VOICE_PRESETS[voice_spec]
        if isinstance(spec, str):
            return spec
        blended = None
        total = sum(w for _, w in spec)
        for name, weight in spec:
            vec = kokoro.get_voice_style(name)
            scaled = vec * (weight / total)
            blended = scaled if blended is None else blended + scaled
        return blended
    if "+" in voice_spec:
        # Allow inline blends like "bm_fable:0.6+am_michael:0.4"
        parts = []
        for item in voice_spec.split("+"):
            if ":" in item:
                n, w = item.split(":", 1)
                parts.append((n.strip(), float(w)))
            else:
                parts.append((item.strip(), 1.0))
        total = sum(w for _, w in parts)
        blended = None
        for name, weight in parts:
            vec = kokoro.get_voice_style(name)
            scaled = vec * (weight / total)
            blended = scaled if blended is None else blended + scaled
        return blended
    return voice_spec


def split_script_segments(text: str) -> list[tuple[str, float]]:
    """Parse script into (spoken_chunk, pause_after_seconds) pairs."""
    cleaned_lines = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("<!--"):
            continue
        cleaned_lines.append(s)
    full = "\n".join(cleaned_lines)

    # Split on explicit [pause=X] tags first, then paragraph/sentence boundaries
    segments: list[tuple[str, float]] = []
    cursor = 0
    for m in PAUSE_RE.finditer(full):
        chunk = full[cursor : m.start()].strip()
        pause_s = float(m.group(1))
        if chunk:
            segments.extend(_split_sentences(chunk, final_pause=pause_s))
        cursor = m.end()
    tail = full[cursor:].strip()
    if tail:
        segments.extend(_split_sentences(tail, final_pause=0.25))
    return segments


def _split_sentences(block: str, final_pause: float) -> list[tuple[str, float]]:
    # Split paragraphs then sentences (< 280 chars per Kokoro call for crisp prosody)
    out: list[tuple[str, float]] = []
    paras = [p.strip() for p in re.split(r"\n+", block) if p.strip()]
    for pi, p in enumerate(paras):
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", p) if s.strip()]
        for si, s in enumerate(sents):
            is_last_in_block = pi == len(paras) - 1 and si == len(sents) - 1
            if is_last_in_block:
                pause = final_pause
            elif si == len(sents) - 1:
                pause = 0.24  # paragraph beat
            else:
                pause = 0.14  # snappy short-form sentence beat
            out.append((s, pause))
    return out


def synthesize(
    script_text: str,
    out_wav: Path,
    voice: str = "narrator",
    speed: float = 1.02,
    lang: str = "en-us",
    polish: bool = True,
) -> dict:
    if not MODEL_PATH.exists() or not VOICES_PATH.exists():
        raise FileNotFoundError(
            f"Kokoro model files missing in {MODELS_DIR}. Expected kokoro-v1.0.onnx & voices-v1.0.bin."
        )

    kokoro = Kokoro(str(MODEL_PATH), str(VOICES_PATH))
    voice_vec = resolve_voice(kokoro, voice)
    segments = split_script_segments(script_text)

    sr = 24000
    pieces: list[np.ndarray] = [np.zeros(int(sr * 0.08), dtype=np.float32)]  # tiny lead-in
    for chunk, pause_s in segments:
        samples, sample_rate = kokoro.create(chunk, voice=voice_vec, speed=speed, lang=lang)
        sr = sample_rate
        # Trim leading/trailing near-silence from Kokoro chunk so pauses are exact
        arr = np.asarray(samples, dtype=np.float32)
        nz = np.where(np.abs(arr) > 0.004)[0]
        if len(nz) > 0:
            pad = int(sr * 0.025)
            lo = max(0, nz[0] - pad)
            hi = min(len(arr), nz[-1] + pad)
            arr = arr[lo:hi]
        pieces.append(arr)
        if pause_s > 0:
            pieces.append(np.zeros(int(sr * pause_s), dtype=np.float32))

    raw_audio = np.concatenate(pieces)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_path = out_wav.with_name(out_wav.stem + "_raw.wav")
    sf.write(str(raw_path), raw_audio, sr, subtype="PCM_16")

    if polish:
        ffmpeg = find_ffmpeg()
        # Studio narrator vocal chain: clean sub-rumble, warm body (+2dB@140Hz),
        # articulate presence (+2.5dB@3.2kHz), smooth compression, broadcast loudness (-16 LUFS stem)
        af = (
            "highpass=f=75,"
            "equalizer=f=145:t=q:w=1.2:g=2.0,"
            "equalizer=f=3200:t=q:w=1.4:g=2.2,"
            "acompressor=threshold=-20dB:ratio=2.8:attack=8:release=120:makeup=2,"
            "loudnorm=I=-16:TP=-1.5:LRA=7"
        )
        subprocess.run(
            [ffmpeg, "-y", "-i", str(raw_path), "-af", af, "-ar", "48000", "-ac", "1", str(out_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        shutil.copyfile(raw_path, out_wav)

    info = sf.info(str(out_wav))
    return {
        "voice": voice,
        "speed": speed,
        "duration_seconds": round(info.duration, 3),
        "sample_rate": info.samplerate,
        "segments": len(segments),
        "wav": str(out_wav),
    }


def split_edge_pause_chunks(script_text: str, min_pause: float = 0.3) -> tuple[list[str], list[float]]:
    """Split at [pause=X] with X >= min_pause. Returns (chunks, gaps) with len(gaps) == len(chunks) - 1.

    Smaller pauses are dropped from the text so the chunk stays merged for prosody.
    Consecutive big marks with no text between them add up into one gap.
    """
    lines = []
    for line in script_text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("<!--"):
            continue
        lines.append(s)
    full = "\n".join(lines)
    chunks: list[str] = []
    gaps: list[float] = []
    buf: list[str] = []
    pending = 0.0
    cursor = 0

    def flush() -> None:
        nonlocal pending
        text = " ".join(" ".join(buf).split())
        buf.clear()
        if text:
            if chunks:
                gaps.append(pending)
            chunks.append(text)
            pending = 0.0

    for m in PAUSE_RE.finditer(full):
        buf.append(full[cursor : m.start()])
        cursor = m.end()
        x = float(m.group(1))
        if x >= min_pause:
            flush()
            if chunks:
                pending += x
    buf.append(full[cursor:])
    flush()
    return chunks, gaps


def synthesize_edge(
    script_text: str,
    out_wav: Path,
    voice: str = "en-US-AndrewMultilingualNeural",
    rate: str = "+5%",
    polish: bool = True,
    edge_chunks: str = "acts",
) -> dict:
    """Synthesize charismatic Reels narration via rany2/edge-tts with continuous natural prosody."""
    import asyncio
    import tempfile
    import time as _time
    import edge_tts

    if edge_chunks == "pause":
        acts, gaps = split_edge_pause_chunks(script_text)
    else:
        # Group into 3-4 natural act paragraphs (avoids rate-limiting & gives true human flow across sentences!)
        cleaned_lines = []
        for line in script_text.splitlines():
            s = line.strip()
            if not s or s.startswith("#") or s.startswith("<!--"):
                continue
            cleaned_lines.append(PAUSE_RE.sub("", s).strip())

        # Batch into ~3 paragraphs (~35-45 words each) with natural dramatic beat pauses between acts
        act_size = max(3, math.ceil(len(cleaned_lines) / 3))
        acts = [" ".join(cleaned_lines[i : i + act_size]) for i in range(0, len(cleaned_lines), act_size)]
        gaps = [0.24] * max(0, len(acts) - 1)

    ffmpeg = find_ffmpeg()
    sr = 48000
    pieces: list[np.ndarray] = [np.zeros(int(sr * 0.05), dtype=np.float32)]

    async def _gen_chunk(text: str, mp3_path: Path) -> None:
        last_err = None
        for attempt in range(4):
            try:
                comm = edge_tts.Communicate(text, voice=voice, rate=rate)
                await comm.save(str(mp3_path))
                return
            except Exception as exc:
                last_err = exc
                _time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"edge-tts failed after retries: {last_err}")

    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        for idx, chunk in enumerate(acts):
            mp3_p = tdir / f"act_{idx:02d}.mp3"
            wav_p = tdir / f"act_{idx:02d}.wav"
            asyncio.run(_gen_chunk(chunk, mp3_p))
            subprocess.run(
                [ffmpeg, "-y", "-i", str(mp3_p), "-ar", str(sr), "-ac", "1", str(wav_p)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            arr, _ = sf.read(str(wav_p), dtype="float32")
            nz = np.where(np.abs(arr) > 0.004)[0]
            if len(nz) > 0:
                pad = int(sr * 0.025)
                arr = arr[max(0, nz[0] - pad) : min(len(arr), nz[-1] + pad)]
            pieces.append(arr)
            if idx < len(acts) - 1:
                pieces.append(np.zeros(int(round(sr * gaps[idx])), dtype=np.float32))
                _time.sleep(0.8)
            else:
                pieces.append(np.zeros(int(sr * 0.35), dtype=np.float32))

    raw_audio = np.concatenate(pieces)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_path = out_wav.with_name(out_wav.stem + "_raw.wav")
    sf.write(str(raw_path), raw_audio, sr, subtype="PCM_16")

    if polish:
        af = (
            "highpass=f=75,"
            "equalizer=f=150:t=q:w=1.2:g=1.8,"
            "equalizer=f=3400:t=q:w=1.4:g=2.0,"
            "acompressor=threshold=-20dB:ratio=2.6:attack=8:release=120:makeup=2,"
            "loudnorm=I=-16:TP=-1.5:LRA=7"
        )
        subprocess.run(
            [ffmpeg, "-y", "-i", str(raw_path), "-af", af, "-ar", "48000", "-ac", "1", str(out_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        shutil.copyfile(raw_path, out_wav)

    info = sf.info(str(out_wav))
    return {
        "engine": "edge",
        "edge_chunks": edge_chunks,
        "voice": voice,
        "rate": rate,
        "duration_seconds": round(info.duration, 3),
        "sample_rate": info.samplerate,
        "segments": len(acts),
        "wav": str(out_wav),
    }


def extract_lipsync_envelope(wav_path: Path, out_json: Path, fps: int = 30) -> dict:
    """Compute smoothed 30fps normalized vocal RMS amplitude (0..1) for real-time 2D lip-sync."""
    arr, sr = sf.read(str(wav_path), dtype="float32")
    if arr.ndim > 1:
        arr = arr.mean(axis=1)
    hop = int(round(sr / fps))
    n_frames = int(math.ceil(len(arr) / hop))
    rms = []
    for f in range(n_frames):
        seg = arr[f * hop : (f + 1) * hop]
        val = float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0
        rms.append(val)
    arr_r = np.asarray(rms, dtype=np.float64)
    p95 = float(np.percentile(arr_r, 95)) or 1.0
    norm = np.clip((arr_r - 0.012) / max(1e-5, (p95 - 0.012)), 0.0, 1.0)
    # Tiny 3-frame weighted smoothing for organic mouth movement without jitter
    sm = np.convolve(norm, [0.22, 0.56, 0.22], mode="same")
    payload = {"fps": fps, "total_frames": n_frames, "amplitude": [round(float(v), 3) for v in sm]}
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload), encoding="utf-8")
    return payload


def extract_word_timestamps(wav_path: Path, out_json: Path, model_size: str = "small.en") -> dict:
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segs, info = model.transcribe(str(wav_path), word_timestamps=True, vad_filter=False)

    words = []
    segments_out = []
    for seg in segs:
        seg_words = []
        if seg.words:
            for w in seg.words:
                raw_word = w.word.strip()
                if not raw_word:
                    continue
                st_f = int(round(float(w.start) * 30))
                en_f = max(st_f + 4, int(round(float(w.end) * 30)))
                # Merge split abbreviations like "U" + ".S." or punctuation-only fragments
                if words and raw_word.startswith("."):
                    words[-1]["word"] += raw_word
                    words[-1]["end"] = round(float(w.end), 3)
                    words[-1]["end_frame"] = max(words[-1]["end_frame"], en_f)
                    continue
                item = {
                    "word": raw_word,
                    "start": round(float(w.start), 3),
                    "end": round(float(w.end), 3),
                    "start_frame": st_f,
                    "end_frame": en_f,
                    "prob": round(float(w.probability), 3),
                }
                words.append(item)
                seg_words.append(item)
        segments_out.append(
            {
                "text": seg.text.strip(),
                "start": round(float(seg.start), 3),
                "end": round(float(seg.end), 3),
                "words": seg_words,
            }
        )

    payload = {
        "fps": 30,
        "duration": round(float(info.duration), 3),
        "total_frames": int(round(float(info.duration) * 30)),
        "word_count": len(words),
        "words": words,
        "segments": segments_out,
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def main() -> None:
    p = argparse.ArgumentParser(description="Generate storytelling voiceover + word timestamps")
    p.add_argument("--script", type=Path, help="Path to script.md / .txt")
    p.add_argument("--text", type=str, help="Direct text to synthesize")
    p.add_argument("--out", type=Path, required=True, help="Output .wav path")
    p.add_argument("--engine", choices=["kokoro", "edge"], default="kokoro", help="TTS engine: kokoro (local ONNX) or edge (rany2/edge-tts neural)")
    p.add_argument("--voice", default="narrator", help="Voice preset, Kokoro voice id, or edge-tts neural voice")
    p.add_argument("--speed", type=float, default=1.02, help="Kokoro speech speed (default 1.02)")
    p.add_argument("--rate", default="+5%", help="edge-tts speech rate (default +5%%)")
    p.add_argument("--edge-chunks", choices=["acts", "pause"], default="acts", help="edge engine chunking: acts = ~3 act paragraphs, fixed 0.24 s gaps, [pause] marks ignored (default); pause = split only at [pause=X] with X>=0.3 and insert exactly X s of silence (smaller pauses stay merged)")
    p.add_argument("--lang", default="en-us")
    p.add_argument("--captions-out", type=Path, help="Optional output JSON for Whisper word timestamps")
    p.add_argument("--lipsync-out", type=Path, help="Optional output JSON for 30fps vocal amplitude lip-sync")
    p.add_argument("--whisper-model", default="small.en", help="faster-whisper model size")
    p.add_argument("--no-polish", action="store_true", help="Skip FFmpeg studio voice chain")
    args = p.parse_args()

    if args.script:
        text = args.script.read_text(encoding="utf-8")
    elif args.text:
        text = args.text
    else:
        raise SystemExit("Provide --script or --text")

    if args.engine == "edge":
        v = args.voice if args.voice != "narrator" else "en-US-AndrewMultilingualNeural"
        meta = synthesize_edge(text, args.out, voice=v, rate=args.rate, polish=not args.no_polish, edge_chunks=args.edge_chunks)
    else:
        meta = synthesize(text, args.out, voice=args.voice, speed=args.speed, lang=args.lang, polish=not args.no_polish)
    print(json.dumps(meta, indent=2))

    if args.lipsync_out:
        ls = extract_lipsync_envelope(args.out, args.lipsync_out, fps=30)
        print(f"Lipsync written: {args.lipsync_out} ({ls['total_frames']} frames)")

    if args.captions_out:
        cap = extract_word_timestamps(args.out, args.captions_out, model_size=args.whisper_model)
        print(f"Captions written: {args.captions_out} ({cap['word_count']} words, {cap['total_frames']} frames)")


if __name__ == "__main__":
    main()
