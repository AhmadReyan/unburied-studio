// Everything that lies over the 3D rows: names and dates, the corner tags, chapter titles, and the end screen (owner: cards agent).
import React from "react";
import { AbsoluteFill } from "remotion";
import type { CornerPos } from "./look";
import { Corner, Lit, Plate, SHADOW } from "./look";
import { ROWS } from "./rows";
import { C, EASE_OUT, SAFE_X, SANS, SERIF, W, at, fade, prog } from "./types";
import type { RowMap } from "./types";

/** Shade falling in from a corner of the frame: flat under the words, eased to nothing, so it leaves no edge on a bright picture. */
const STEPS = Array.from({ length: 13 }, (_, i) => { const t = i / 12; return [24 + 76 * t, 1 - t * t * (3 - 2 * t)] as const; });
export const Shade: React.FC<{ right?: boolean; low?: boolean; k?: number; w?: number; h?: number; o?: number }> = ({ right, low, k = 0.66, w = 1350, h = 520, o = 1 }) => (
  <div style={{ position: "absolute", [low ? "bottom" : "top"]: 0, [right ? "right" : "left"]: 0, width: w, height: h, opacity: o, background: `radial-gradient(ellipse ${w}px ${h}px at ${right ? "100%" : "0%"} ${low ? "100%" : "0%"}, rgba(6,7,8,${k}) 0%, ${STEPS.map(([q, a]) => `rgba(6,7,8,${(a * k).toFixed(3)}) ${q.toFixed(1)}%`).join(", ")})` }} />
);

/** Date or name over a 3D picture: engraver's capitals, one short amber line that switches on under them. */
export const Tag: React.FC<{ f: number; start: number; end: number; title: string; sub?: string; right?: boolean; low?: boolean; k?: number; size?: number; top?: number; w?: number }> = ({ f, start, end, title, sub, right, low, k, size = 70, top = 64, w }) => {
  const o = fade(f, start, 7, end, 12);
  if (o <= 0) return null;
  const p = prog(f, start, start + 16, EASE_OUT);
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <Shade right={right} low={low} k={k} w={w} />
      <div style={{ position: "absolute", [right ? "right" : "left"]: SAFE_X, [low ? "bottom" : "top"]: low ? 64 : top, textAlign: right ? "right" : "left", textShadow: SHADOW, whiteSpace: "nowrap" }}>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: size, lineHeight: 1.1, letterSpacing: "0.02em", textTransform: "uppercase" }}><Lit f={f} at={start + 3}>{title}</Lit></div>
        <div style={{ height: 4, width: 150 * p, margin: right ? "8px 0 12px auto" : "8px 0 12px 0", background: C.amber, boxShadow: "0 0 18px rgba(255,150,50,.75)" }} />
        {sub ? <div style={{ fontFamily: SANS, fontSize: 40, lineHeight: 1.25, color: C.bone }}>{sub}</div> : null}
      </div>
    </AbsoluteFill>
  );
};

export const overlays: RowMap = {
  s08: ({ f, row }) => <Tag f={f} start={at(row, "2016")} end={at(row, "A child") + 4} title="2016" sub="OpenAI, a boat racing game" size={96} k={0.8} />,
  s11: ({ f, dur, row }) => <Tag f={f} start={at(row, "twenty")} end={dur + 20} title="+20% on average" sub="More points than human players. Clark and Amodei, 2016" low k={0.9} w={1750} />,
  s14: ({ f, row }) => <Tag f={f} start={at(row, "1994")} end={at(row, "He hoped") + 6} title="1994" sub="Karl Sims, virtual creatures" size={96} k={0.86} />,
  s16: ({ f, dur, row }) => <Tag f={f} start={at(row, "December")} end={Math.min(dur + 20, at(row, "December") + 120)} title="December 2024" />,
  s28: ({ f, row }) => <Tag f={f} start={at(row, "February")} end={at(row, "February") + 120} title="February 2026" sub="Palisade Research" k={0.8} />,
  s29: ({ f, dur, row }) => <Tag f={f} start={at(row, "three runs")} end={dur + 20} title="3 runs in 10" sub="With a real robot. Petrov et al., 2026" low k={0.86} />,
  s33: ({ f, dur, row }) => <Tag f={f} start={at(row, "Stuart")} end={dur + 20} title="Stuart Russell" sub="Computer scientist" />,
  s37: ({ f, row }) => <Tag f={f} start={at(row, "2034")} end={at(row, "2034") + 110} title="2034" size={96} />,
  s43: ({ f, row }) => <Tag f={f} start={at(row, "2003")} end={at(row, "Tell") - 4} title="2003" sub="Nick Bostrom, philosopher. A thought experiment" size={96} k={0.8} />,
  s52: ({ f, row }) => <Tag f={f} start={at(row, "King")} end={at(row, "He got")} title="The King Midas problem" sub="Stuart Russell" top={40} size={60} />,
};

// ---------------------------------------------------------------- whole-film layers (F = film frame)
const FICTION = ["s01", "s02", "s03", "s04", "s37", "s38", "s39", "s40", "s41", "s42", "s45", "s46", "s47", "s48", "s49", "s54", "s55", "s56", "s57", "s58", "s59"];
const STAGED = ["s08", "s09", "s10", "s11", "s14", "s16", "s18", "s20", "s22", "s23", "s27", "s28", "s29", "s30", "s32"];
/** false = the hook (s01 to s04) runs without the tag, so that the stamp in s05 is the first time we say it */
export const TAG_IN_HOOK = false;
/** Rows whose own picture needs the top right corner. One place per row, and one for neighbours: s20 to s23, s45 to s47 (then right for s48 s49), s54 to s58 (then right for s59). */
const PLACE: Record<string, CornerPos> = { s18: "br", s20: "tl", s22: "tl", s23: "tl", s27: "tl", s45: "tl", s46: "tl", s47: "tl", s54: "tl", s55: "tl", s56: "tl", s57: "tl", s58: "tl" };
const RUNS = (() => {
  const out: { text: string; pos: CornerPos; a: number; z: number }[] = [];
  for (const r of ROWS) {
    const text = FICTION.includes(r.id) && (TAG_IN_HOOK || !["s01", "s02", "s03", "s04"].includes(r.id)) ? "FICTION" : STAGED.includes(r.id) ? "STAGED EXPERIMENT" : "";
    const l = out[out.length - 1], pos = PLACE[r.id] ?? "tr";
    if (!text) continue;
    if (l && l.text === text && l.pos === pos && l.z === r.start_frame) l.z = r.end_frame; else out.push({ text, pos, a: r.start_frame, z: r.end_frame });
  }
  return out;
})();
export const CornerTags: React.FC<{ F: number }> = ({ F }) => {
  const r = RUNS.find((q) => F >= q.a && F < q.z);
  return r ? <Corner text={r.text} pos={r.pos} o={ prog(F, r.a + 3, r.a + 12)} /> : null;
};

const CH = [["", ""], ["2", "The Boat That Never Finished"], ["3", "It Behaved When Watched"], ["4", "The Red Button"], ["5", "Zero"], ["6", "The Machine That Asks"]];
export const ChapterTitle: React.FC<{ F: number }> = ({ F }) => {
  const row = ROWS.find((r, i) => i > 0 && ROWS[i - 1].chapter !== r.chapter && F >= r.start_frame && F < r.end_frame);
  if (!row) return null;
  const f = F - row.start_frame, end = Math.min(row.frames - 3, row.id === "s50" ? at(row, "Never") - 4 : 96), o = fade(f, 4, 8, end, 11), c = CH[row.chapter - 1];
  const top = row.id === "s36";
  return o <= 0 ? null : (
    <AbsoluteFill style={{ opacity: o }}>
      <Shade low={!top} k={0.82} w={1700} h={620} />
      <div style={{ position: "absolute", left: SAFE_X, [top ? "top" : "bottom"]: 64, textShadow: SHADOW, whiteSpace: "nowrap" }}>
        <div style={{ fontFamily: SANS, fontSize: 38, letterSpacing: "0.04em", color: C.amber, lineHeight: 1.3 }}>Chapter {c[0]}</div>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 84, lineHeight: 1.12, letterSpacing: "0.02em", textTransform: "uppercase" }}><Lit f={f} at={9}>{c[1]}</Lit></div>
      </div>
    </AbsoluteFill>
  );
};

/** End screen: a wall of obsidian with two lit niches (16:9, YouTube's video elements) and a round one (subscribe). It grows out of the dark; the wall itself must not move, because YouTube's elements do not. */
export const EndScreen: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const k = prog(f, 0, 22), b = 0.86 + 0.14 * Math.sin(f * 0.07), out = 1 - prog(f, dur - 16, dur - 1);
  const niche = (x: number, t: number) => ({ r: [x / W, 0.05, (x + 736) / W, 0.72], a: prog(f, t, t + 16) * b, pad: [0.05, 0.05, 0.05, 0.1] as [number, number, number, number] });
  const cap = (x: number, t: number, a: string, s: string) => (
    <div style={{ position: "absolute", left: x, top: 676, width: 736, textAlign: "center", textShadow: SHADOW }}>
      <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 46, letterSpacing: "0.02em", textTransform: "uppercase", lineHeight: 1.15 }}><Lit f={f} at={t}>{a}</Lit></div>
      <div style={{ fontFamily: SANS, fontSize: 36, color: C.ash, opacity: prog(f, t + 4, t + 18), marginTop: 2 }}>{s}</div>
    </div>
  );
  return (
    <AbsoluteFill style={{ opacity: out, backgroundColor: C.black }}>
      <Plate f={f} cam={{ z: 1, x: 0.5, y: 0.5 }} motes={44} seed={99} air={0.7} layers={[{ src: "endwall_off.png", a: k }, { src: "endwall_on.png", blur: 40, lights: [niche(152, 5), niche(1032, 18), { r: [0.42, 0.72, 0.58, 1], a: prog(f, 32, 48) }] }]} />
      <div style={{ position: "absolute", top: 80, width: W, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: 60, letterSpacing: "0.03em", textShadow: SHADOW, textTransform: "uppercase" }}><Lit f={f} at={5}>More true stories</Lit></div>
      {cap(152, 10, "The night attack, 1462", "How Dracula went for the sultan")}
      {cap(1032, 23, "Next from Unburied", "Picked for you")}
      <div style={{ position: "absolute", left: 1118, top: 896, fontFamily: SANS, fontSize: 40, color: C.bone, textShadow: SHADOW, opacity: prog(f, 36, 50) }}>Subscribe for the next one</div>
    </AbsoluteFill>
  );
};
