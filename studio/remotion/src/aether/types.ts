// Shared types and helpers for the AETHER film (LF05) (owner: cards agent).
// Rows come straight from shots_raw.json. `f` is always the frame INSIDE the row (0 .. dur-1).
import type React from "react";
import { Easing, interpolate } from "remotion";

export const FPS = 30;
export const W = 1920;
export const H = 1080;
/** Title-safe margins (px). Text minimum is 34 px. */
export const SAFE_X = 96;
export const SAFE_Y = 64;

/** [word, start_s, end_s] in seconds from the start of the FILM. */
export type Word = [string, number, number];

export interface Para {
  speaker: string | null;
  text: string;
  start_s: number;
  end_s: number;
  words: Word[];
}

export interface Row {
  id: string;
  chapter: number;
  kind: string;
  note: string;
  paras: Para[];
  start_frame: number;
  end_frame: number;
  frames: number;
}

export interface RowProps {
  f: number;
  dur: number;
  row: Row;
}

export type RowMap = Record<string, React.FC<RowProps>>;

export interface SubShot {
  id: string;
  row: string;
  at: number;
  frames: number;
  /** another file under public/, only for previews (PREVIEW=1 stills.mjs) */
  src?: string;
  /** set by render_full.py when the encoded clip exists and has the right length */
  ready?: boolean;
}

/** Bone porcelain, obsidian, one amber light. */
export const C = {
  black: "#050607",
  obsidian: "#0C0E10",
  bone: "#E9E2D4",
  /** quiet text on obsidian, still 7:1 */
  ash: "#CBC3B4",
  amber: "#FFB45A",
  amberDeep: "#E07A1F",
  cyan: "#4CE0FF",
  gold: "#FFB84D",
  red: "#FF453A",
} as const;

/** Engraver's capitals (system font of the render machine; Perpetua and Georgia stand in when it is missing). Capitals only. */
export const SERIF = "'Perpetua Titling MT', 'Perpetua', 'Georgia', serif";
/** Data and small lines. */
export const SANS = "'Bahnschrift', 'DIN Alternate', 'Segoe UI', sans-serif";

// ---------------------------------------------------------------- word times

const norm = (s: string) =>
  s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]/g, "");

/** All words of a row, in order, with frames relative to the row. Joined tokens such as "in 1462" are split, sharing their time by length. */
export const rowWords = (row: Row): { w: string; f0: number; f1: number }[] =>
  row.paras.flatMap((p) =>
    p.words.flatMap(([w, a, b]) => {
      const parts = w.split(/\s+/).filter(Boolean);
      const total = parts.join("").length || 1;
      let used = 0;
      return parts.map((part) => {
        const t0 = a + ((b - a) * used) / total;
        used += part.length;
        const t1 = a + ((b - a) * used) / total;
        return { w: part, f0: Math.round(t0 * FPS) - row.start_frame, f1: Math.round(t1 * FPS) - row.start_frame };
      });
    }),
  );

const findPhrase = (row: Row, phrase: string, nth: number) => {
  const ws = rowWords(row);
  const target = phrase.split(/\s+/).map(norm).filter(Boolean);
  let seen = 0;
  for (let i = 0; i + target.length <= ws.length; i++) {
    if (target.every((t, k) => norm(ws[i + k].w) === t) && ++seen === nth) {
      return { f0: ws[i].f0, f1: ws[i + target.length - 1].f1 };
    }
  }
  return null;
};

/**
 * Frame (inside the row) on which a word or phrase starts being spoken.
 * Case, accents and punctuation are ignored; `nth` counts from 1.
 * Throws when the phrase is not in the row, so a typo shows up at the first still.
 */
export const at = (row: Row, phrase: string, nth = 1): number => {
  const hit = findPhrase(row, phrase, nth);
  if (!hit) throw new Error(`${row.id}: phrase not found: "${phrase}" (#${nth})`);
  return hit.f0;
};

/** Frame on which the phrase has finished being spoken. */
export const atEnd = (row: Row, phrase: string, nth = 1): number => {
  const hit = findPhrase(row, phrase, nth);
  if (!hit) throw new Error(`${row.id}: phrase not found: "${phrase}" (#${nth})`);
  return hit.f1;
};

// ---------------------------------------------------------------- motion

const CLAMP = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

export const EASE = Easing.bezier(0.4, 0, 0.2, 1);
export const EASE_OUT = Easing.bezier(0.16, 1, 0.3, 1);
export const EASE_IN_OUT = Easing.bezier(0.45, 0, 0.55, 1);

/** Eased, clamped 0..1 progress from frame a to frame b. */
export const prog = (f: number, a: number, b: number, easing: (t: number) => number = EASE): number =>
  b <= a ? (f >= a ? 1 : 0) : interpolate(f, [a, b], [0, 1], { ...CLAMP, easing });

/** Fade in at `a` over `n` frames and, if `out` is given, fade out so it is gone at `out`. */
export const fade = (f: number, a: number, n = 12, out?: number, outN = n): number =>
  prog(f, a, a + n) * (out === undefined ? 1 : 1 - prog(f, out - outN, out));

export const mix = (a: number, b: number, t: number): number => a + (b - a) * t;

/** Move that keeps creeping: eased overall but never at zero speed. t in 0..1. */
export const creep = (t: number, linear = 0.35): number =>
  linear * t + (1 - linear) * EASE_IN_OUT(Math.min(1, Math.max(0, t)));

/** Deterministic pseudo-random 0..1 from any number. */
export const rnd = (n: number): number => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};
