// Pure music-gain envelope (no React/Remotion imports) so scripts/test_music_env.mjs can unit-test it.
// Backwards compatible: with none of duckDb / dropDepth / swells / musicStartS set, this is exactly the
// original curve (constant bed, 0.12x inside drop ranges, 24-frame tail fade).

export interface EnvWord {
  start_frame: number;
  end_frame: number;
}

export interface MusicEnvParams {
  musicVolume: number;
  durationInFrames: number;
  musicDropRanges?: Array<[number, number]>;
  dropDepth?: number; // 0 = true silence; when set, drops use 6 f fade-out / 10 f fade-in
  duckDb?: number; // e.g. -7; ducking is off when undefined
  words?: EnvWord[];
  musicSwells?: Array<{ frame: number; len: number; db: number }>;
  musicStartS?: number; // when set, tail fade is a 6 f safety fade instead of 24 f
}

export const DUCK_ATTACK = 4; // frames before word start where the duck ramps in
export const DUCK_RELEASE = 10; // frames after word end where the duck ramps out
export const DUCK_MIN_GAP = 8; // gaps (between release end and next attack start) shorter than this stay ducked
export const DROP_FADE_OUT = 6;
export const DROP_FADE_IN = 10;

// Same arithmetic as remotion's interpolate() with clamp on both sides.
const lerpClamp = (f: number, a: number, b: number, from: number, to: number) => {
  if (f <= a) return from;
  if (f >= b) return to;
  return ((f - a) / (b - a)) * (to - from) + from;
};

const smooth = (t: number) => t * t * (3 - 2 * t);

// Merged duck groups [S, E]: fully ducked on [S, E]; ramp down over [S-attack, S], up over [E, E+release].
export function duckGroups(words: EnvWord[]): Array<[number, number]> {
  const sorted = [...words].sort((a, b) => a.start_frame - b.start_frame);
  const groups: Array<[number, number]> = [];
  for (const w of sorted) {
    const last = groups[groups.length - 1];
    // ramp-free gap between previous release end and this attack start
    if (last && w.start_frame - DUCK_ATTACK - (last[1] + DUCK_RELEASE) < DUCK_MIN_GAP) {
      last[1] = Math.max(last[1], w.end_frame);
    } else {
      groups.push([w.start_frame, w.end_frame]);
    }
  }
  return groups;
}

export function duckFactor(f: number, groups: Array<[number, number]>, duckDb: number): number {
  const g = Math.pow(10, duckDb / 20);
  for (const [s, e] of groups) {
    if (f >= s - DUCK_ATTACK && f <= e + DUCK_RELEASE) {
      if (f < s) return lerpClamp(f, s - DUCK_ATTACK, s, 1, g);
      if (f <= e) return g;
      return lerpClamp(f, e, e + DUCK_RELEASE, g, 1);
    }
  }
  return 1;
}

// Level in dB above bed at frame f; each swell eases from the current level to its target and holds.
export function swellDb(f: number, swells: Array<{ frame: number; len: number; db: number }>): number {
  const sorted = [...swells].sort((a, b) => a.frame - b.frame);
  let level = 0;
  for (const s of sorted) {
    if (f < s.frame) break;
    const len = Math.max(1, s.len);
    if (f >= s.frame + len) {
      level = s.db;
    } else {
      level = level + (s.db - level) * smooth((f - s.frame) / len);
      break;
    }
  }
  return level;
}

export function dropFactor(f: number, ranges: Array<[number, number]>, depth: number): number {
  let m = 1;
  for (const [a, b] of ranges) {
    let k = 1;
    if (f >= a && f <= b) k = depth;
    else if (f < a && f > a - DROP_FADE_OUT) k = lerpClamp(f, a - DROP_FADE_OUT, a, 1, depth);
    else if (f > b && f < b + DROP_FADE_IN) k = lerpClamp(f, b, b + DROP_FADE_IN, depth, 1);
    m = Math.min(m, k);
  }
  return m;
}

export function makeMusicVol(p: MusicEnvParams): (f: number) => number {
  const ranges = p.musicDropRanges ?? [];
  const groups = p.duckDb !== undefined && p.words ? duckGroups(p.words) : null;
  const swells = p.musicSwells ?? [];
  const tail = p.musicStartS !== undefined ? 6 : 24;
  const D = p.durationInFrames;
  return (f: number) => {
    let vol = p.musicVolume;
    if (p.dropDepth === undefined) {
      for (const [a, b] of ranges) {
        if (f >= a && f <= b) return vol * 0.12;
      }
    }
    if (groups) vol *= duckFactor(f, groups, p.duckDb as number);
    if (swells.length) vol *= Math.pow(10, swellDb(f, swells) / 20);
    if (f > D - tail) vol *= lerpClamp(f, D - tail, D, 1, 0);
    if (p.dropDepth !== undefined && ranges.length) vol *= dropFactor(f, ranges, p.dropDepth);
    return Math.min(1, vol);
  };
}
