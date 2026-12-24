// Transparent overlays on the 3D rows, chapter titles, letterbox, date tags and the end screen (owner: cards agent).
import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { C, EASE_OUT, H, SAFE_X, SANS, SERIF, W, at, creep, fade, prog } from "./types";
import type { RowMap } from "./types";

const SHADOW = "0 2px 5px rgba(0,0,0,.85), 0 0 26px rgba(0,0,0,.65)";
/** For small text on a pale sky. */
const SHADOW_SMALL = "0 1px 3px rgba(0,0,0,.95), 0 0 9px rgba(0,0,0,.8), 0 0 24px rgba(0,0,0,.6)";

/** Soft dark pool behind text, so it reads on any picture without a box. */
export const Pool: React.FC<{ x: number; y: number; w: number; h: number; o: number; k?: number }> = ({ x, y, w, h, o, k = 0.72 }) => (
  <div style={{ position: "absolute", left: x, top: y, width: w, height: h, opacity: o, background: `radial-gradient(closest-side, rgba(12,9,7,${k}), rgba(12,9,7,${k * 0.55}) 55%, rgba(12,9,7,0))` }} />
);

/** Ink stamp that lands in 7 frames and then keeps a hair of drift. */
export const Stamp: React.FC<{ f: number; start: number; end?: number; x: number; y: number; text: string; sub?: string; size?: number; rot?: number; color?: string; bg?: string }> = ({
  f, start, end, x, y, text, sub, size = 84, rot = -6, color = "#D8433A", bg = "rgba(20,13,10,.62)",
}) => {
  if (f < start || (end !== undefined && f >= end)) return null;
  const p = prog(f, start, start + 7, EASE_OUT);
  const s = 2.1 - 1.1 * p + (f - start) * 0.00022;
  return (
    <div style={{ position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${s})`, opacity: Math.min(1, p * 1.6) * (end === undefined ? 1 : 1 - prog(f, end - 10, end)) }}>
      <div style={{ border: `${Math.round(size * 0.085)}px solid ${color}`, outline: `3px solid ${color}`, outlineOffset: 7, borderRadius: 10, padding: `${size * 0.12}px ${size * 0.42}px ${size * 0.16}px`, background: bg, textAlign: "center", whiteSpace: "nowrap" }}>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: size, lineHeight: 1.08, letterSpacing: size * 0.05, color }}>{text}</div>
        {sub ? <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: Math.max(34, size * 0.42), letterSpacing: 3, color }}>{sub}</div> : null}
      </div>
    </div>
  );
};

type Track = [frame: number, x: number, y: number][];
const track = (keys: Track, f: number): [number, number] => {
  const n = keys.findIndex((k) => k[0] >= f);
  if (n <= 0) { const k = n === 0 ? keys[0] : keys[keys.length - 1]; return [k[1], k[2]]; }
  const a = keys[n - 1], b = keys[n], u = (f - a[0]) / (b[0] - a[0]);
  return [a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u];
};

/** Label with a leader line to a point that moves with the camera: `to` holds row frames and pixels read off the rendered shot. */
const Leader: React.FC<{ f: number; start: number; end: number; x: number; y: number; to: Track; title: string; sub?: string; side?: number }> = ({ f, start, end, x, y, to, title, sub, side }) => {
  const o = fade(f, start, 8, end, 8);
  if (o <= 0) return null;
  const p = prog(f, start + 2, start + 16, EASE_OUT);
  const x0 = side ? x - side : x, y0 = side ? y + 48 : y + (sub ? 104 : 62);
  const [tx, ty] = track(to, f);
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <Pool x={x - 420} y={y - 150} w={840} h={400} o={1} k={0.17} />
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <line x1={x0} y1={y0} x2={x0 + (tx - x0) * p} y2={y0 + (ty - y0) * p} stroke={C.gold} strokeWidth={3} />
        <circle cx={tx} cy={ty} r={9 * prog(f, start + 13, start + 20)} fill={C.gold} stroke="rgba(0,0,0,.6)" strokeWidth={3} />
      </svg>
      <div style={{ position: "absolute", left: x - 300, top: y - 6, width: 600, textAlign: "center", textShadow: SHADOW, transform: `translateY(${(1 - p) * 10}px)` }}>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 46, lineHeight: 1.1, color: C.cream }}>{title}</div>
        {sub ? <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 34, color: "#F7DDA0", textShadow: SHADOW_SMALL, marginTop: 4 }}>{sub}</div> : null}
      </div>
    </AbsoluteFill>
  );
};

/** Date and place, small, top left. */
const DateTag: React.FC<{ f: number; start: number; date: string; place: string; hold?: number; y?: number }> = ({ f, start, date, place, hold = 95, y = 72 }) => {
  const o = fade(f, start, 10, start + hold, 14);
  if (o <= 0) return null;
  const p = prog(f, start, start + 18, EASE_OUT);
  return (
    <>
    <Pool x={-420} y={y - 230} w={1240} h={560} o={o} k={0.16} />
    <div style={{ position: "absolute", left: SAFE_X, top: y, opacity: o, textShadow: SHADOW }}>
      <div style={{ width: 84 * p, height: 4, background: C.gold, marginBottom: 12 }} />
      <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 42, color: C.cream, lineHeight: 1.1 }}>{date}</div>
      <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 32, color: "#F6E7C6", textShadow: SHADOW_SMALL, letterSpacing: 0.5, marginTop: 4 }}>{place}</div>
    </div>
    </>
  );
};

/** Range and wording from review/fact_recheck.md, claim 1 (approved 2026-12-22). */
const S20_MODERN_RANGE = "60,000 - 100,000";

const s20Numbers: { phrase: string; text: string; who: string }[] = [
  { phrase: "a hundred and sixty", text: "160,000", who: "Barbaro" },
  { phrase: "two hundred", text: "200,000", who: "Sphrantzes" },
  { phrase: "even four hundred", text: "400,000", who: "Doukas" },
];

export const overlays: RowMap = {
  s01: ({ f }) => <DateTag f={f} start={6} date="22 April 1453" place="Behind Galata, Constantinople" hold={140} />,
  // Targets: review/notes_walls.md (local frame - 1, s08b + 217). The outer wall follows its own mid-distance tower, which has clear sky beside it; read off the stills.
  s08: ({ f, row }) => (
    <>
      <Leader f={f} start={at(row, "ditch")} end={78} x={430} y={90} to={[[0, 942, 817], [23, 798, 870], [59, 438, 999], [79, 250, 1070]]} title="Ditch" sub="about 60 ft wide" />
      <Leader f={f} start={at(row, "outer wall")} end={at(row, "Then a killing") - 1} x={470} y={76} to={[[101, 960, 190], [109, 940, 200], [139, 900, 235], [189, 600, 262]]} title="Outer wall" sub="higher than a house" side={-190} />
      <Leader f={f} start={at(row, "killing ground")} end={217} x={1400} y={190} to={[[177, 1511, 500], [216, 1202, 585]]} title="Killing ground" />
      <Leader f={f} start={at(row, "inner wall")} end={at(row, "with towers") + 6} x={1660} y={96} to={[[227, 1210, 162], [256, 1284, 231], [289, 1334, 278], [326, 1368, 319]]} title="Inner wall" sub="40 ft high, 15 ft thick" side={190} />
      <Leader f={f} start={341} end={389} x={1660} y={150} to={[[326, 1400, 215], [380, 1440, 215]]} title="Towers" sub="up to 60 ft" side={105} />
    </>
  ),
  s17: ({ f, dur, row }) => (
    <>
      <Stamp f={f} start={107} end={222} x={960} y={190} text="LENGTH DISPUTED" sub="15-27 FT" size={74} rot={-3} />
      <Leader f={f} start={at(row, "stone")} end={dur + 8} side={150} x={1640} y={800} to={[[332, 850, 810], [377, 1300, 800], [425, 1285, 830]]} title="Stone ball" sub="around 1,200 lb" />
    </>
  ),
  s20: ({ f, dur, row }) => {
    const last = at(row, "sixty and");
    return (
      <>
        <DateTag f={f} start={8} date="Early April 1453" place="Before the land walls" hold={56} />
        {s20Numbers.map((n, i) => {
          const s = at(row, n.phrase);
          const o = fade(f, s, 8) * (1 - prog(f, at(row, "far lower"), at(row, "far lower") + 14));
          const strike = prog(f, at(row, "modern"), at(row, "modern") + 14);
          return (
            <div key={n.text} style={{ position: "absolute", left: 180 + i * 540, top: 92, width: 480, textAlign: "center", opacity: o, textShadow: SHADOW, transform: `translateY(${(1 - prog(f, s, s + 14, EASE_OUT)) * 18}px)` }}>
              <div style={{ position: "relative", display: "inline-block", fontFamily: SERIF, fontWeight: 700, fontSize: 92, color: C.cream, lineHeight: 1 }}>
                {n.text}
                <div style={{ position: "absolute", left: -10, top: 50, height: 7, width: `calc(${strike * 100}% + ${strike * 20}px)`, background: "#D8433A" }} />
              </div>
              <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 38, color: "#FFF3D8", textShadow: SHADOW_SMALL, marginTop: 8 }}>{n.who}</div>
            </div>
          );
        })}
        {f >= last ? (
          <div style={{ position: "absolute", left: 0, width: W, top: 84, textAlign: "center", opacity: fade(f, last, 8), textShadow: SHADOW, transform: `scale(${1 + 0.02 * creep((f - last) / Math.max(1, dur - last), 0.6)})` }}>
            <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 118, color: "#F0C869", lineHeight: 1 }}>{S20_MODERN_RANGE}</div>
            <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 40, color: "#FFF3D8", textShadow: SHADOW_SMALL, marginTop: 10 }}>many modern estimates</div>
          </div>
        ) : null}
      </>
    );
  },
  s29: ({ f, row }) => <DateTag f={f} start={at(row, "chain")} date="The harbour chain" place="Mouth of the Golden Horn" hold={70} />,
  s30: ({ f }) => <DateTag f={f} start={6} date="20 April 1453" place="Off the city walls" />,
  s32: ({ f }) => <DateTag f={f} start={3} date="22 April 1453" place="Behind Galata" hold={76} />,
  s36: ({ f, row }) => <DateTag f={f} start={at(row, "third of May") - 6} date="3 May 1453" place="The Golden Horn" />,
  s41: ({ f, row }) => <DateTag f={f} start={at(row, "partial")} date="Partial eclipse" place="22 May 1453" />,
  s45: ({ f, row }) => <DateTag f={f} start={at(row, "Tuesday")} date="Tuesday, 29 May 1453" place="About three hours before dawn" y={124} hold={74} />,
  s52: ({ f, dur, row }) => <Stamp f={f} start={Math.max(216, at(row, "one historian"))} end={dur + 12} x={486} y={345} text="ONE SOURCE" sub="Doukas, who was not there" size={76} rot={-5} />,
};

// ---------------------------------------------------------------- whole-film layers (F = film frame)

export const CHAPTERS: { n: number; title: string; start: number }[] = [
  { n: 2, title: "The City and the Sultan", start: 1578 },
  { n: 3, title: "The Gun", start: 4144 },
  { n: 4, title: "The Chain and the Hill", start: 7903 },
  { n: 5, title: "Nobody Is Coming", start: 11607 },
  { n: 6, title: "The Last Night", start: 14866 },
  { n: 7, title: "What a City", start: 18160 },
];

export const ChapterTitle: React.FC<{ F: number }> = ({ F }) => {
  const c = CHAPTERS.find((k) => F >= k.start + 8 && F < k.start + 106);
  if (!c) return null;
  const f = F - c.start - 8;
  const p = prog(f, 0, 20, EASE_OUT);
  const o = fade(f, 0, 10, 98, 14);
  const y = c.n === 6 ? 760 : 836;
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <Pool x={-260} y={y - 110} w={1300} h={380} o={1} k={0.8} />
      <div style={{ position: "absolute", left: SAFE_X, top: y, display: "flex", alignItems: "center", gap: 30, textShadow: SHADOW }}>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 118, lineHeight: 1, color: C.gold, transform: `translateY(${(1 - p) * 22}px)` }}>{c.n}</div>
        <div style={{ width: 4, height: 108 * p, background: C.gold }} />
        <div style={{ clipPath: `inset(-20px ${(1 - p) * 100}% -20px 0)` }}>
          <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 30, letterSpacing: 1, color: "#E2CFA4" }}>Chapter {c.n}</div>
          <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 64, lineHeight: 1.12, color: C.cream, whiteSpace: "nowrap" }}>{c.title}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/** Chapter 6 only: bars close over the first second and open again as chapter 7 starts. */
export const Letterbox: React.FC<{ F: number }> = ({ F }) => {
  const h = 100 * prog(F, 14866, 14896) * (1 - prog(F, 18140, 18160));
  if (h <= 0) return null;
  return (
    <>
      <div style={{ position: "absolute", left: 0, top: 0, width: W, height: h, background: "#050403" }} />
      <div style={{ position: "absolute", left: 0, bottom: 0, width: W, height: h, background: "#050403" }} />
    </>
  );
};

/** 16 s end screen. Tiles are 16:9 and match YouTube's video elements; the circle matches the subscribe element. */
export const EndScreen: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const t = f / dur;
  const tile = (x: number, head: string, line: string, start: number) => {
    const p = prog(f, start, start + 22, EASE_OUT);
    return (
      <div style={{ position: "absolute", left: x, top: 236 + (1 - p) * 30, width: 720, opacity: p }}>
        <div style={{ height: 405, borderRadius: 6, border: `3px solid ${C.gold}`, background: "rgba(10,8,7,.55)", boxShadow: "0 24px 60px rgba(0,0,0,.55)" }} />
        <div style={{ textAlign: "center", marginTop: 20, textShadow: SHADOW }}>
          <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 46, color: C.cream, lineHeight: 1.1 }}>{head}</div>
          <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 30, color: "#E2CFA4", marginTop: 6 }}>{line}</div>
        </div>
      </div>
    );
  };
  const p = prog(f, 26, 48, EASE_OUT);
  return (
    <AbsoluteFill style={{ backgroundColor: C.night, overflow: "hidden" }}>
      <Img src={staticFile("constantinople/art/emptysea.jpg")} style={{ position: "absolute", left: -120, top: -70, width: 2160, transform: `scale(${1 + 0.07 * creep(t, 0.7)})`, transformOrigin: "50% 45%" }} />
      <AbsoluteFill style={{ background: "linear-gradient(rgba(12,9,8,.62), rgba(12,9,8,.40) 45%, rgba(12,9,8,.78))" }} />
      <div style={{ position: "absolute", top: 82, width: W, textAlign: "center", opacity: fade(f, 4, 16), textShadow: SHADOW, fontFamily: SERIF, fontWeight: 700, fontSize: 64, color: C.cream }}>
        The boy sultan's story starts here
      </div>
      {tile(150, "Crusade of Varna", "Our previous film: Mehmed at twelve", 12)}
      {tile(1050, "More true stories", "from Unburied", 18)}
      <div style={{ position: "absolute", left: 960 - 118, top: 800, width: 236, height: 236, borderRadius: "50%", border: `4px solid ${C.gold}`, background: "rgba(10,8,7,.55)", opacity: p, transform: `scale(${0.9 + 0.1 * p})` }} />
      <div style={{ position: "absolute", left: 1110, top: 890, opacity: p, fontFamily: SANS, fontWeight: 600, fontSize: 34, color: C.cream, textShadow: SHADOW }}>Subscribe for the next one</div>
    </AbsoluteFill>
  );
};

