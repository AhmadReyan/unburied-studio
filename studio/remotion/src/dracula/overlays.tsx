// Transparent overlays on the 3D rows, chapter titles, date and name tags, end screen (owner: cards agent).
import React from "react";
import { AbsoluteFill } from "remotion";
import { Flame, Glow, SHADOW, Sparks } from "./look";
import { C, EASE_OUT, H, SAFE_X, SANS, SERIF, W, at, atEnd, creep, fade, prog, rnd } from "./types";
import type { RowMap } from "./types";
import { NORTH, OUTLINE_H, SOUTH } from "./wallachia_outline";

/** Soft dark pool behind text, so it reads on any picture without a box. */
export const Pool: React.FC<{ x: number; y: number; w: number; h: number; o: number; k?: number }> = ({ x, y, w, h, o, k = 0.7 }) => (
  <div style={{ position: "absolute", left: x, top: y, width: w, height: h, opacity: o, background: `radial-gradient(closest-side, rgba(8,10,15,${k}), rgba(8,10,15,${k * 0.6}) 50%, rgba(8,10,15,0))` }} />
);

/** Shade from the top corner of the frame, like evening falling into the picture. Flat under the words, then eased to nothing, so no edge or blob shows on a pale sky. */
const EASED = Array.from({ length: 13 }, (_, i) => { const t = i / 12; return [24 + 76 * t, 1 - t * t * (3 - 2 * t)] as const; });
export const Shade: React.FC<{ right?: boolean; k?: number; w?: number; h?: number; o?: number; tint?: string }> = ({ right, k = 0.62, w = 1500, h = 600, o = 1, tint = "8,10,15" }) => (
  <div style={{ position: "absolute", top: 0, [right ? "right" : "left"]: 0, width: w, height: h, opacity: o, background: `radial-gradient(ellipse ${w}px ${h}px at ${right ? "100%" : "0%"} 0%, rgba(${tint},${k}) 0%, ${EASED.map(([q, a]) => `rgba(${tint},${(a * k).toFixed(3)}) ${q.toFixed(1)}%`).join(", ")})` }} />
);

type TagProps = { f: number; start: number; end: number; title: string; sub?: string; x?: number; y?: number; right?: boolean; k?: number; w?: number; h?: number; tint?: string };
/** Date, place or name. One ember dot that glows as it arrives; no rule, no box. */
export const Tag: React.FC<TagProps> = ({ f, start, end, title, sub, x = SAFE_X, y = 76, right, k = 0.62, w, h, tint }) => {
  const o = fade(f, start, 9, end, 12);
  if (o <= 0) return null;
  const p = prog(f, start, start + 18, EASE_OUT);
  const heat = 1 - prog(f, start + 6, start + 40);
  const pos = right ? { right: x } : { left: x };
  return (
    <AbsoluteFill style={{ opacity: o }}>
      {k > 0 ? <Shade right={right} k={k} w={w} h={h} tint={tint} /> : null}
      <div style={{ position: "absolute", ...pos, top: y, display: "flex", alignItems: "flex-start", gap: 20, transform: `translateX(${(1 - p) * (right ? 16 : -16)}px)`, textShadow: SHADOW }}>
        <div style={{ width: 14, height: 14, borderRadius: 7, marginTop: 24, background: "#FFB45E", boxShadow: `0 0 ${10 + 22 * heat}px ${4 + 8 * heat}px rgba(226,134,59,${0.35 + 0.5 * heat})` }} />
        <div>
          <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 52, lineHeight: 1.15, color: C.parchment, whiteSpace: "nowrap" }}>{title}</div>
          {sub ? <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 33, lineHeight: 1.3, color: "#DDD3BB", whiteSpace: "nowrap" }}>{sub}</div> : null}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const HOT: [number, number[]][] = [[0, [255, 244, 214]], [5, [255, 206, 120]], [16, [246, 148, 58]], [38, [206, 98, 40]], [80, [168, 74, 34]]];
const heat = (age: number) => {
  let i = 0; while (i < HOT.length - 2 && age > HOT[i + 1][0]) i++;
  const [a, ca] = HOT[i], [b, cb] = HOT[i + 1], t = Math.min(1, Math.max(0, (age - a) / (b - a)));
  return `rgb(${ca.map((c, k) => Math.round(c + (cb[k] - c) * t)).join(",")})`;
};
/** s03: the country burns into the dark. Two embers leave the west together, one along the mountains and one along the Danube, and meet in the east. */
const Outline: React.FC<{ f: number; start: number; end: number; x: number; y: number; w: number }> = ({ f, start, end, x, y, w }) => {
  if (f < start) return null;
  const run = end - start, STEP = 3;
  const lit = (q: number) => start + run * (q + 0.035 * Math.sin(q * 11));                 // frame on which the point q (0..1) catches fire
  const grow = 1 + 0.02 * ((f - start) / 95);
  const arms = [NORTH, SOUTH].map((pts, k) => {
    const n = pts.length - 1, segs: React.ReactNode[] = [], sparks: React.ReactNode[] = [];
    let head: [number, number] | null = null;
    for (let i = 0; i < n; i += STEP) {
      const j = Math.min(n, i + STEP), age = f - lit(i / n);
      if (age < 0) break;
      const part = Math.min(1, age / Math.max(0.01, lit(j / n) - lit(i / n)));
      const at0 = pts[i], tip = pts[Math.max(i + 1, Math.round(i + (j - i) * part))];
      const line = [...pts.slice(i, Math.max(i + 1, Math.round(i + (j - i) * part)) + 1)].map((p) => `${(p[0] * w).toFixed(1)},${(p[1] * w).toFixed(1)}`).join(" ");
      const breath = 0.86 + 0.14 * Math.sin(f * 0.11 + i * 0.21 + k * 2) * Math.sin(f * 0.047 + i * 0.09);
      segs.push(<polyline key={i} points={line} fill="none" stroke={heat(age)} strokeWidth={3.4 + 4.2 * Math.exp(-age / 7)} strokeLinecap="round" strokeLinejoin="round" opacity={breath} />);
      head = [tip[0] * w, tip[1] * w];
      if (rnd(i * 1.9 + k * 17) < 0.55 && age < 16 + 22 * rnd(i * 5.3 + k)) {                                              // sparks rise from the burning point
        const u = age / (16 + 22 * rnd(i * 5.3 + k)), r = rnd(i * 3.7 + k * 91);
        sparks.push(<circle key={i} cx={at0[0] * w + (r - 0.5) * 46 * u + 5 * Math.sin(age * 0.3 + i)} cy={at0[1] * w - (14 + 96 * rnd(i * 7.1 + k)) * u} r={(1.2 + 1.9 * r) * (1 - u * 0.6)} fill="#FFB45E" opacity={(1 - u) * 0.9} />);
      }
    }
    return { segs, sparks, head: f < end + 3 ? head : null };
  });
  const area = [...NORTH, ...[...SOUTH].reverse()].map((p) => `${(p[0] * w).toFixed(1)},${(p[1] * w).toFixed(1)}`).join(" ");
  const inside = prog(f, end - 14, end + 22);
  return (
    <svg width={w + 160} height={w * OUTLINE_H + 160} viewBox={`-80 -80 ${w + 160} ${w * OUTLINE_H + 160}`} style={{ position: "absolute", left: x - 80, top: y - 80, overflow: "visible", transform: `scale(${grow})` }}>
      <defs>
        <filter id="obl" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="13" /></filter>
        <filter id="obs" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4" /></filter>
        <radialGradient id="ohd"><stop offset="0" stopColor="#FFE3AE" stopOpacity="0.9" /><stop offset="0.1" stopColor="#FFC578" stopOpacity="0.5" /><stop offset="0.28" stopColor="#F0954A" stopOpacity="0.2" /><stop offset="0.55" stopColor="#E2863B" stopOpacity="0.06" /><stop offset="1" stopColor="#E2863B" stopOpacity="0" /></radialGradient>
        <radialGradient id="oin"><stop offset="0" stopColor="#E2863B" stopOpacity="0.11" /><stop offset="1" stopColor="#E2863B" stopOpacity="0.04" /></radialGradient>
      </defs>
      <polygon points={area} fill="url(#oin)" opacity={inside} />
      <g filter="url(#obl)" opacity={0.75}>{arms.map((a, k) => <g key={k} strokeWidth={16}>{a.segs}</g>)}</g>
      <g filter="url(#obs)" opacity={0.7}>{arms.map((a, k) => <g key={k}>{a.segs}</g>)}</g>
      {arms.map((a, k) => <g key={k}>{a.segs}{a.sparks}{a.head ? <circle cx={a.head[0]} cy={a.head[1]} r={84} fill="url(#ohd)" opacity={fade(f, start, 4, end + 3, 6)} /> : null}</g>)}
    </svg>
  );
};

export const overlays: RowMap = {
  s01: ({ f, row }) => <Tag f={f} start={at(row, "June")} end={300} title="June 1462" sub="Wallachia, in today's Romania" />,
  s04: ({ f, row }) => (
    <>
      <Outline f={f < 146 ? f : -1} start={44} end={104} x={112} y={350} w={770} />
      <Tag f={f} start={at(row, "Vlad") - 14} end={146} title="Vlad III" sub="Prince of Wallachia, called Dracula" />
    </>
  ),
  s05: ({ f, row }) => <Tag f={f} start={at(row, "twenty years")} end={180} title="1442" sub="Twenty years earlier" k={0.7} />,
  s07: ({ f, row }) => (
    <>
      {/* one shade for both names, under them */}
      <Shade k={0.8} w={1250} h={760} tint="22,14,8" o={fade(f, at(row, "Vlad"), 9, at(row, "They were hostages") + 60, 12)} />
      <Tag k={0} f={f} start={at(row, "Vlad")} end={at(row, "They were hostages") + 60} title="Vlad" sub="perhaps eleven" />
      <Tag k={0} f={f} start={at(row, "Rahdoo")} end={at(row, "They were hostages") + 60} title="Radu" sub="younger" y={226} />
    </>
  ),
  s11: ({ f }) => <Tag f={f} start={8} end={120} right title="1456" sub="Prince for the second time" />,
  s13: ({ f, row }) => <Tag f={f} start={122} end={at(row, "boys") + 12} title="As told by Doukas" sub="Greek historian of the time" />,
  s16: ({ f }) => <Tag f={f} start={6} end={112} title="Winter 1461-62" sub="Near the Danube" k={0.88} w={1600} h={680} tint="26,18,34" />,
  s23: ({ f }) => <Tag f={f} start={4} end={89} title="Spring 1462" k={0.8} tint="14,18,26" />,
  // low on the dark ground: free on both sides of the cut at 133 (a lit tent top left before it, his tall cap top right after it)
  s24: ({ f, row }) => <Tag f={f} y={700} k={0} start={121} end={at(row, "Years later") + 55} title="Konstantin Mihailović" sub="No portrait survives" />,
  s34: ({ f, row }) => <Tag f={f} start={122} end={at(row, "and he did not believe") + 50} title="Laonikos Chalkokondyles" sub="Writer from Athens. He was not there." k={0.86} w={1900} h={700} tint="16,13,18" />,
  s36: ({ f, row }) => <Tag f={f} start={at(row, "most likely")} end={196} title="17 June 1462" sub="The most likely date" />,
  s44: ({ f }) => <Tag f={f} start={8} end={170} title="Bishop Nicholas of Modruš" sub="The only witness for this" />,
  s48: ({ f, row }) => <Tag f={f} start={122} end={at(row, "Where was") + 60} title="Mahmud" sub="One of the sultan's ministers" k={0.78} tint="16,12,12" />,
  s49: ({ f, row }) => <Tag f={f} start={at(row, "most likely")} end={at(row, "Nobody else") + 20} title="Târgoviște" sub="Most likely. The source does not name the town." k={0.84} w={1900} h={680} tint="16,19,26" />,
  s65: ({ f, row }) => (
    <>
      <Tag f={f} start={8} end={atEnd(row, "ten years") + 16} title="Held in Hungary" sub="From 1462" />
      <Tag f={f} start={at(row, "In 1476")} end={at(row, "In 1476") + 96} title="1476" sub="Prince for the third time" k={0.84} h={640} tint="20,20,30" />
    </>
  ),
};

// ---------------------------------------------------------------- whole-film layers (F = film frame)

export const CHAPTERS: { n: number; title: string; start: number; y?: number }[] = [
  { n: 2, title: "Two Brothers", start: 1460 },
  { n: 3, title: "The Letter", start: 3928 },
  { n: 4, title: "The Empty Country", start: 6867 },
  { n: 5, title: "The Night", start: 9446 },
  { n: 6, title: "What the Army Saw", start: 13835 },
  { n: 7, title: "The Other Brother", start: 16697 },
];

/** The chapter is counted in torches: they light one after another, then the title. */
export const ChapterTitle: React.FC<{ F: number }> = ({ F }) => {
  const c = CHAPTERS.find((k) => F >= k.start + 6 && F < k.start + 118);
  if (!c) return null;
  const f = F - c.start - 6;
  const o = 1 - prog(f, 96, 112);
  const y = c.y ?? 838;
  const p = prog(f, 8, 30, EASE_OUT);
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <Pool x={-380} y={y - 210} w={1640} h={560} o={fade(f, 0, 8)} k={0.86} />
      {Array.from({ length: c.n }, (_, i) => (
        <Flame key={i} f={f + i * 13} x={SAFE_X + 14 + i * 46} y={y + 14} h={46} life={prog(f, i * 4, i * 4 + 9, EASE_OUT)} seed={i * 1.9} glow={0.55} />
      ))}
      <div style={{ position: "absolute", left: SAFE_X + 4 + c.n * 46 + 14, top: y - 26, fontFamily: SANS, fontWeight: 600, fontSize: 34, color: "#DDD3BB", textShadow: SHADOW, opacity: fade(f, 4 + c.n * 3, 9) }}>Chapter {c.n}</div>
      <div style={{ position: "absolute", left: SAFE_X, top: y + 24, fontFamily: SERIF, fontWeight: 700, fontSize: 92, lineHeight: 1.15, letterSpacing: -1, color: C.parchment, textShadow: SHADOW, whiteSpace: "nowrap", opacity: p, transform: `translateY(${(1 - p) * 20}px)` }}>{c.title}</div>
    </AbsoluteFill>
  );
};

/** 15.6 s end screen: the camp's small lamps to the horizon, none of them special. The two frames are 16:9 and match YouTube's video elements; the circle matches the subscribe element. */
export const EndScreen: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const t = creep(f / dur, 0.8);
  const tile = (x: number, head: string, line: string, start: number) => {
    const p = prog(f, start, start + 24, EASE_OUT);
    return (
      <div style={{ position: "absolute", left: x, top: 232 + (1 - p) * 24, width: 736, opacity: p }}>
        <div style={{ height: 414, borderRadius: 4, border: `3px solid ${C.ember}`, background: "rgba(8,10,15,.82)", boxShadow: "0 0 60px rgba(226,134,59,.20)" }} />
        <div style={{ textAlign: "center", marginTop: 20, textShadow: SHADOW }}>
          <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 48, color: C.parchment, lineHeight: 1.1 }}>{head}</div>
          <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 32, color: "#DDD3BB", marginTop: 6 }}>{line}</div>
        </div>
      </div>
    );
  };
  const p = prog(f, 34, 58, EASE_OUT);
  return (
    <AbsoluteFill style={{ background: "linear-gradient(#090b11, #0E1118 36%, #14151b)", overflow: "hidden" }}>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        {Array.from({ length: 620 }, (_, i) => {
          const z = 1 + 13 * Math.pow(rnd(i * 1.7), 1.4);                 // depth
          const x = 960 + ((rnd(i * 2.3 + 1) - 0.5) * 9200 - t * 1300) / z;
          const y = 330 + 900 / z + t * 90 / z;
          const out = prog(f, 40 + rnd(i * 5.1) * 380, 70 + rnd(i * 5.1) * 380);       // lamps go out one by one
          const o = (0.35 + 0.65 / Math.sqrt(z)) * (0.8 + 0.2 * Math.sin(f * 0.06 + i)) * (1 - 0.6 * out);
          return <circle key={i} cx={x} cy={y} r={0.9 + 5.2 / z} fill={i % 4 ? "#E2863B" : "#FFC98A"} opacity={o} />;
        })}
      </svg>
      <Glow x={960} y={360} r={1100} k={0.09} f={f} />
      <Sparks f={f} n={12} o={0.6} />
      <div style={{ position: "absolute", top: 84, width: W, textAlign: "center", opacity: fade(f, 8, 18), textShadow: SHADOW, fontFamily: SERIF, fontWeight: 700, fontSize: 68, color: C.parchment }}>Nine years before that night</div>
      {tile(152, "Constantinople, 1453", "How the same sultan took the city", 14)}
      {tile(1032, "More true stories", "from Unburied", 22)}
      <div style={{ position: "absolute", left: 960 - 112, top: 808, width: 224, height: 224, borderRadius: "50%", border: `4px solid ${C.ember}`, background: "rgba(8,10,15,.82)", opacity: p, transform: `scale(${0.9 + 0.1 * p})` }} />
      <div style={{ position: "absolute", left: 1106, top: 894, opacity: p, fontFamily: SANS, fontWeight: 600, fontSize: 36, color: C.parchment, textShadow: SHADOW }}>Subscribe for the next one</div>
    </AbsoluteFill>
  );
};
