import React from "react";
import {
  AbsoluteFill,
  Audio,
  OffthreadVideo,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { makeMusicVol } from "./musicEnvelope";

export interface WordCue {
  word: string;
  start: number;
  end: number;
  start_frame: number;
  end_frame: number;
}

export interface ReelProps {
  videoSrc: string;
  audioSrc: string;
  musicSrc?: string;
  musicVolume?: number;
  musicDropRanges?: Array<[number, number]>;
  dropDepth?: number;
  duckDb?: number;
  musicSwells?: Array<{ frame: number; len: number; db: number }>;
  musicStartS?: number;
  words: WordCue[];
  stressWords?: string[];
  // "cel": every card yellow, sentence case, slightly smaller (cel-shorts pipeline). Default look is unchanged.
  captionStyle?: "default" | "cel";
  showSafeZone?: boolean;
  durationInFrames: number;
}

interface CaptionToken {
  text: string;
  stressed: boolean;
}

interface CaptionGroup {
  tokens: CaptionToken[];
  text: string;
  startFrame: number;
  endFrame: number;
  stressed: boolean;
}

// A card shorter than this cannot be read (ep05: 4-frame ROMAN / MIT / LARGEST cards).
export const MIN_CARD_FRAMES = 8;

const cleanWord = (s: string) => s.replace(/[^a-zA-Z0-9'-]/g, "").toLowerCase();

// A stress_words entry made of two words ("2,000 years", "two weeks") keeps that number and its unit on one
// stressed card. Single-word entries behave exactly as before; no single word can ever match a two-word entry.
export function stressPhrases(stressWords: string[]): Set<string> {
  const out = new Set<string>();
  for (const entry of stressWords) {
    const parts = entry.trim().split(/\s+/).map(cleanWord).filter(Boolean);
    if (parts.length === 2) out.add(parts.join(" "));
  }
  return out;
}

// Cards never start before their first word's start_frame (they can only be pushed later), so with correct
// word timings no card is on screen before its word is spoken.
export function buildCaptionGroups(
  words: WordCue[],
  stressSet: Set<string>,
  phraseSet: Set<string> = new Set()
): CaptionGroup[] {
  const groups: CaptionGroup[] = [];
  const isPhrase = (k: number) =>
    phraseSet.size > 0 &&
    k + 1 < words.length &&
    phraseSet.has(`${cleanWord(words[k].word)} ${cleanWord(words[k + 1].word)}`) &&
    words[k + 1].start_frame - words[k].end_frame <= 6;
  let i = 0;
  while (i < words.length) {
    const w1 = words[i];
    const clean1 = cleanWord(w1.word);
    const s1 = stressSet.has(clean1);
    const isLong1 = w1.word.length >= 8 || /[.!?,;:]$/.test(w1.word) || s1;

    // Stressed number + unit phrase: one card, both words stressed
    if (isPhrase(i)) {
      const w2 = words[i + 1];
      groups.push({
        tokens: [
          { text: w1.word, stressed: true },
          { text: w2.word, stressed: true },
        ],
        text: `${w1.word} ${w2.word}`,
        startFrame: w1.start_frame,
        endFrame: Math.max(w2.end_frame, w1.start_frame + 6),
        stressed: true,
      });
      i += 2;
      continue;
    }

    // Pair short function/companion words into crisp 2-word cards; keep punchy/long words solo
    // (and never take the first word of a stressed phrase away from it)
    if (!isLong1 && i + 1 < words.length && !isPhrase(i + 1)) {
      const w2 = words[i + 1];
      const gap = w2.start_frame - w1.end_frame;
      const clean2 = cleanWord(w2.word);
      const s2 = stressSet.has(clean2);
      if (gap <= 6 && w2.word.length <= 9 && w1.word.length + w2.word.length <= 12) {
        groups.push({
          tokens: [
            { text: w1.word, stressed: s1 },
            { text: w2.word, stressed: s2 },
          ],
          text: `${w1.word} ${w2.word}`,
          startFrame: w1.start_frame,
          endFrame: Math.max(w2.end_frame, w1.start_frame + 6),
          stressed: s1 || s2,
        });
        i += 2;
        continue;
      }
    }

    groups.push({
      tokens: [{ text: w1.word, stressed: s1 }],
      text: w1.word,
      startFrame: w1.start_frame,
      endFrame: Math.max(w1.end_frame, w1.start_frame + 6),
      stressed: s1,
    });
    i += 1;
  }

  // Every card stays up for at least MIN_CARD_FRAMES: it borrows from the gap after it, or else from the next
  // card (whose start moves later, never earlier). Then fill tiny 1-5 frame gaps and remove overlaps; longer
  // silences stay blank. Cards that already last MIN_CARD_FRAMES are left exactly as they were.
  for (let k = 0; k < groups.length; k++) {
    const cur = groups[k];
    const want = cur.startFrame + MIN_CARD_FRAMES;
    if (cur.endFrame < want) cur.endFrame = want;
    if (k + 1 >= groups.length) break;
    const nxt = groups[k + 1];
    if (nxt.startFrame < want) {
      nxt.startFrame = want;
      nxt.endFrame = Math.max(nxt.endFrame, nxt.startFrame + 1);
    }
    const gap = nxt.startFrame - cur.endFrame;
    if (gap <= 5) {
      cur.endFrame = nxt.startFrame;
    }
  }
  return groups;
}

// Props give paths relative to remotion/public (compose.py copies the episode media there); URLs pass through.
const resolveSrc = (s?: string) => (s && !/^(https?:|data:|blob:)/.test(s) ? staticFile(s) : s || "");

export const ReelComposition: React.FC<ReelProps> = ({
  videoSrc,
  audioSrc,
  musicSrc,
  musicVolume = 0.16,
  musicDropRanges = [],
  dropDepth,
  duckDb,
  musicSwells,
  musicStartS,
  words,
  stressWords = [],
  captionStyle = "default",
  showSafeZone = false,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const stressSet = React.useMemo(
    () => new Set(stressWords.map((w) => w.toLowerCase().trim())),
    [stressWords]
  );
  const phraseSet = React.useMemo(() => stressPhrases(stressWords), [stressWords]);
  const groups = React.useMemo(
    () => buildCaptionGroups(words, stressSet, phraseSet),
    [words, stressSet, phraseSet]
  );
  const active = groups.find((g) => frame >= g.startFrame && frame < g.endFrame);

  // Subtle pop animation ONLY on stressed words (per house rules)
  let captionScale = 1;
  if (active?.stressed) {
    const rel = frame - active.startFrame;
    captionScale = interpolate(
      spring({ frame: rel, fps, config: { damping: 14, stiffness: 260, mass: 0.5 } }),
      [0, 1],
      [0.88, 1.04]
    );
  }

  // Music envelope (pure, unit-tested in scripts/test_music_env.mjs): bed, voice ducking, drops, swells, tail fade.
  const getMusicVol = React.useMemo(
    () => makeMusicVol({ musicVolume, durationInFrames, musicDropRanges, dropDepth, duckDb, words, musicSwells, musicStartS }),
    [musicVolume, durationInFrames, musicDropRanges, dropDepth, duckDb, words, musicSwells, musicStartS]
  );

  return (
    <AbsoluteFill style={{ backgroundColor: "#0b0b0e" }}>
      {videoSrc ? <OffthreadVideo src={resolveSrc(videoSrc)} style={{ width: 1080, height: 1920 }} /> : null}
      {audioSrc ? <Audio src={resolveSrc(audioSrc)} volume={1.0} /> : null}
      {musicSrc ? (
        <Audio
          src={resolveSrc(musicSrc)}
          volume={getMusicVol}
          startFrom={musicStartS !== undefined ? Math.round(musicStartS * fps) : undefined}
        />
      ) : null}

      {/* Caption layer: Y 1130..1270 clears both the Instagram Reels overlay (bottom 420 px) and the YouTube Shorts title band (bottom ~650 px); X 110..910 clears the right-hand buttons */}
      {active ? (
        <div
          style={{
            position: "absolute",
            left: 110,
            width: 800,
            top: 1130,
            height: 140,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            textAlign: "center",
            pointerEvents: "none",
          }}
        >
          <span
            style={{
              fontFamily: "'Montserrat', 'Arial Black', 'Segoe UI', sans-serif",
              fontWeight: 900,
              fontSize: captionStyle === "cel" ? (active.stressed ? 94 : 80) : active.stressed ? 82 : 74,
              lineHeight: 1.05,
              letterSpacing: "-0.02em",
              textTransform: captionStyle === "cel" ? "none" : "uppercase",
              transform: `scale(${captionScale})`,
              WebkitTextStroke: captionStyle === "cel" ? "11px #09090c" : "5px #09090c",
              paintOrder: "stroke fill",
              textShadow: captionStyle === "cel" ? "0 6px 14px rgba(0, 0, 0, 0.95)" : "0 8px 24px rgba(0, 0, 0, 0.82)",
              display: "inline-flex",
              gap: "0.26em",
              alignItems: "baseline",
            }}
          >
            {active.tokens.map((tk, idx) => (
              <span
                key={idx}
                style={{
                  color: captionStyle === "cel" ? (tk.stressed ? "#FFFFFF" : "#FFD23F") : tk.stressed ? "#FFE27A" : "#FFFFFF",
                }}
              >
                {captionStyle === "cel" ? tk.text.replace(/[,;:]+$/, "") : tk.text}
              </span>
            ))}
          </span>
        </div>
      ) : null}

      {showSafeZone ? (
        <AbsoluteFill style={{ pointerEvents: "none" }}>
          <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 180, background: "rgba(255,40,40,0.28)" }} />
          <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: 650, background: "rgba(255,40,40,0.28)" }} />
          <div style={{ position: "absolute", top: 180, bottom: 350, right: 0, width: 150, background: "rgba(255,40,40,0.28)" }} />
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};
