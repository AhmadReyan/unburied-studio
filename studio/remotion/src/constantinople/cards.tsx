// Portrait, object and quote rows (owner: cards agent).
// Pictures: graded museum plates (plates/credits.json) and still art rendered from the film's own 3D kit
// (public/constantinople/art/cards_art.py, cards_layers.py). All motion comes from the frame number.
import React, { useLayoutEffect, useMemo, useRef } from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { Pool, Stamp } from "./overlays";
import { C, EASE_IN_OUT, EASE_OUT, H, SAFE_X, SAFE_Y, SANS, SERIF, W, at, creep, fade, mix, prog, rnd } from "./types";
import type { Row, RowMap } from "./types";

const art = (n: string) => staticFile(`constantinople/art/${n}`);
const HAND = "'Monotype Corsiva', 'Palatino Linotype', Georgia, serif";
const INK = "#2B1A10";
const SHADOW = "0 2px 5px rgba(0,0,0,.85), 0 0 26px rgba(0,0,0,.65)";
const clamp = (t: number) => Math.min(1, Math.max(0, t));

// ================================================================= camera and light

type CamPos = { x?: number; y?: number; s: number; r?: number };
/** Camera move from a to b over a beat; it never stops. `k` is depth: 1 = picture plane, more = nearer to us. */
const cam = (t: number, a: CamPos, b: CamPos, k = 1): React.CSSProperties => {
  const u = creep(t, 0.45);
  const s = mix(a.s, b.s, u);
  return {
    transform: `translate(${(mix(a.x ?? 0, b.x ?? 0, u) * k).toFixed(3)}px, ${(mix(a.y ?? 0, b.y ?? 0, u) * k).toFixed(3)}px) rotate(${mix(a.r ?? 0, b.r ?? 0, u)}deg) scale(${(1 + (s - 1) * k).toFixed(5)})`,
  };
};

const flick = (f: number, seed = 0) => 0.9 + 0.055 * Math.sin(f * 0.41 + seed) + 0.03 * Math.sin(f * 0.97 + seed * 2.3) + 0.015 * Math.sin(f * 1.73 + seed);

/** Full-frame picture (16:9 art), drawn at frame size; scale it with `cam`. */
/** Full-frame still. One with a camera move gets 4% overscan, so a pan never uncovers an edge. */
const Full: React.FC<{ src: string; style?: React.CSSProperties }> = ({ src, style }) => (
  <Img src={art(src)} style={{ position: "absolute", left: 0, top: 0, width: W, height: H, ...style, ...(style?.transform ? { transform: `${style.transform} scale(1.04)` } : {}) }} />
);

/** Low-sun grade over the cooler 3D stills. */
const Warm: React.FC<{ o?: number }> = ({ o = 1 }) => <AbsoluteFill style={{ background: "linear-gradient(rgba(255,150,70,.10), rgba(255,140,60,.62) 46%, rgba(120,50,20,.45))", mixBlendMode: "soft-light", opacity: o }} />;

const Vignette: React.FC<{ k?: number }> = ({ k = 0.6 }) => (
  <AbsoluteFill style={{ background: `radial-gradient(ellipse 74% 78% at 50% 48%, rgba(8,6,5,0) 45%, rgba(8,6,5,${k}) 100%)` }} />
);

/** Warm light that breathes like a flame. */
const Glow: React.FC<{ f: number; x: number; y: number; r: number; k?: number; seed?: number; color?: string }> = ({ f, x, y, r, k = 0.35, seed = 0, color = "255,170,84" }) => (
  <div style={{ position: "absolute", left: x - r, top: y - r, width: 2 * r, height: 2 * r, opacity: flick(f, seed), mixBlendMode: "screen", background: `radial-gradient(closest-side, rgba(${color},${k}), rgba(${color},${k * 0.36}) 38%, rgba(${color},0))` }} />
);

/** Candle flame, base at (x, y), height h. `life` 0..1 shrinks it to nothing. */
const Flame: React.FC<{ f: number; x: number; y: number; h: number; life?: number; seed?: number }> = ({ f, x, y, h, life = 1, seed = 0 }) => {
  if (life <= 0.01) return null;
  const hh = h * life * (0.94 + 0.07 * Math.sin(f * 0.53 + seed) + 0.04 * Math.sin(f * 1.31 + seed));
  const w = h * 0.19 * (0.55 + 0.45 * life);
  const lean = h * (0.045 * Math.sin(f * 0.23 + seed) + 0.03 * Math.sin(f * 0.71 + seed));
  const body = (kw: number, kh: number) =>
    `M0 0 C${-w * kw * 1.15} ${-hh * 0.12 * kh} ${-w * kw} ${-hh * 0.42 * kh} ${lean * 0.6} ${-hh * kh} C${w * kw} ${-hh * 0.42 * kh} ${w * kw * 1.15} ${-hh * 0.12 * kh} 0 0Z`;
  const id = `fl${Math.round(x)}_${Math.round(y)}_${seed}`;
  return (
    <>
      <Glow f={f} x={x} y={y - h * 0.5} r={h * 4.2 * (0.4 + 0.6 * life)} k={0.42 * life} seed={seed} />
      <svg width={W} height={H} style={{ position: "absolute", overflow: "visible" }}>
        <defs>
          <linearGradient id={id} x1="0" y1="1" x2="0" y2="0">
            <stop offset="0" stopColor="#5d7bd6" stopOpacity=".55" /><stop offset=".18" stopColor="#ffb14a" /><stop offset=".6" stopColor="#ffdf8f" /><stop offset="1" stopColor="#ff9a34" stopOpacity=".75" />
          </linearGradient>
        </defs>
        <g transform={`translate(${x} ${y})`}>
          <path d={body(1, 1)} fill={`url(#${id})`} />
          <path d={body(0.5, 0.7)} fill="#fff6da" opacity=".92" />
        </g>
      </svg>
    </>
  );
};

/** Dust or embers floating between the camera and the picture. */
const Motes: React.FC<{ f: number; n?: number; color?: string; o?: number; seed?: number; rise?: number }> = ({ f, n = 34, color = "255,214,150", o = 0.5, seed = 0, rise = 0.5 }) => (
  <svg width={W} height={H} style={{ position: "absolute" }}>
    {Array.from({ length: n }, (_, i) => {
      const k = i + seed * 100;
      const z = 0.4 + rnd(k * 3.1) * 1.6;
      const x = (rnd(k) * 2100 + f * (rnd(k + 0.5) - 0.35) * 0.9 * z + Math.sin(f * 0.02 + k) * 18 + 4200) % 2100 - 90;
      const y = ((rnd(k + 0.2) * 1200 - f * rise * z + Math.cos(f * 0.017 + k * 2) * 12) % 1200 + 1200) % 1200 - 60;
      return <circle key={i} cx={x} cy={y} r={1.1 + z * 1.2} fill={`rgb(${color})`} opacity={o * (0.25 + 0.35 * (1 + Math.sin(f * 0.05 + k * 1.7)))} />;
    })}
  </svg>
);

const Smoke: React.FC<{ f: number; x: number; y: number; w: number; o: number; vx?: number; flip?: boolean; tint?: string }> = ({ f, x, y, w, o, vx = 0.5, flip }) => (
  <Img src={art("smoke.png")} style={{ position: "absolute", left: x + f * vx, top: y, width: w, height: w / 2, opacity: o, transform: `${flip ? "scaleX(-1) " : ""}scale(${1 + f * 0.0006})` }} />
);

// ================================================================= text

/** Small caption that names and dates a later picture. */
const Source: React.FC<{ text: string; o?: number; right?: boolean; y?: number }> = ({ text, o = 1, right, y }) => (
  <div style={{ position: "absolute", [right ? "right" : "left"]: SAFE_X, bottom: y ?? SAFE_Y, fontFamily: SANS, fontWeight: 500, fontSize: 30, color: "rgba(239,227,200,.95)", opacity: o, padding: "4px 14px", margin: "0 -14px", borderRadius: 4, background: "rgba(12,9,7,.42)", textShadow: SHADOW }}>{text}</div>
);

type Line = { t: string; s: number; big?: boolean; gold?: boolean };
/** Name with facts that arrive on their words. No box: a soft dark pool and one gold rule. */
const Dossier: React.FC<{ f: number; x: number; y: number; w?: number; name: string; start: number; lines: Line[]; size?: number }> = ({ f, x, y, w = 820, name, start, lines, size = 82 }) => {
  const p = prog(f, start, start + 16, EASE_OUT);
  return (
    <>
      <AbsoluteFill style={{ opacity: p, background: `linear-gradient(${x > 800 ? 270 : 90}deg, rgba(12,9,8,.74), rgba(12,9,8,.56) 34%, rgba(12,9,8,0) 66%)` }} />
      <div style={{ position: "absolute", left: x, top: y, width: w, textShadow: SHADOW, opacity: fade(f, start, 8) }}>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: size, lineHeight: 1.08, color: C.cream, clipPath: `inset(-10px ${(1 - p) * 100}% -20px -10px)`, whiteSpace: "nowrap" }}>{name}</div>
        <div style={{ height: 4, width: 420 * prog(f, start + 5, start + 26, EASE_OUT), background: C.gold, margin: "18px 0 20px" }} />
        {lines.map((l) => {
          const q = prog(f, l.s, l.s + 13, EASE_OUT);
          return (
            <div key={l.t} style={{ opacity: fade(f, l.s, 8), transform: `translateX(${(1 - q) * -22}px)`, fontFamily: l.big ? SERIF : SANS, fontWeight: l.big ? 700 : 500, fontSize: l.big ? 66 : 42, lineHeight: 1.36, color: l.gold ? "#F0C869" : C.cream }}>{l.t}</div>
          );
        })}
      </div>
    </>
  );
};

// ================================================================= beats

type Beat = [number, (f: number, dur: number, t: number) => React.ReactNode];
/** Hard-cut sequence inside a row. Each beat gets its own frame, length and 0..1 time. */
const Beats: React.FC<{ f: number; dur: number; beats: Beat[] }> = ({ f, dur, beats }) => {
  let i = 0;
  while (i + 1 < beats.length && f >= beats[i + 1][0]) i++;
  const end = i + 1 < beats.length ? beats[i + 1][0] : dur;
  const lf = f - beats[i][0];
  const ld = Math.max(1, end - beats[i][0]);
  return <AbsoluteFill key={i} style={{ backgroundColor: C.night, overflow: "hidden" }}>{beats[i][1](lf, ld, lf / ld)}</AbsoluteFill>;
};

// ================================================================= the desk: a real sheet of paper in perspective

const PW = 1560;
const PH = 1100;
type Pt = [number, number];
const DESK_PAPER: [Pt, Pt, Pt, Pt] = [[565.3, 317.1], [1410.6, 321.9], [1543.9, 845.2], [436.3, 836.9]]; // art/desk.json
const DESK_FLAME: Pt = [274.5, 190];

/** Homography from a w x h rectangle to four screen points (TL, TR, BR, BL). */
const homography = (w: number, h: number, q: Pt[]) => {
  const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = q;
  const dx1 = x1 - x2, dx2 = x3 - x2, sx = x0 - x1 + x2 - x3, dy1 = y1 - y2, dy2 = y3 - y2, sy = y0 - y1 + y2 - y3;
  const d = dx1 * dy2 - dx2 * dy1, g = (sx * dy2 - dx2 * sy) / d, hh = (dx1 * sy - sx * dy1) / d;
  return [(x1 - x0 + g * x1) / w, (y1 - y0 + g * y1) / w, g / w, (x3 - x0 + hh * x3) / h, (y3 - y0 + hh * y3) / h, hh / h, x0, y0, 1];
};
const DESK_M = homography(PW, PH, DESK_PAPER);
const css3d = (m: number[]) => `matrix3d(${m[0]},${m[1]},0,${m[2]},${m[3]},${m[4]},0,${m[5]},0,0,1,0,${m[6]},${m[7]},0,1)`;
const project = (m: number[], x: number, y: number): Pt => {
  const w = m[2] * x + m[5] * y + 1;
  return [(m[0] * x + m[3] * y + m[6]) / w, (m[1] * x + m[4] * y + m[7]) / w];
};

const Desk: React.FC<{ f: number; t: number; from: CamPos; to: CamPos; light?: number; paper?: React.ReactNode; over?: React.ReactNode; origin?: string }> = ({ f, t, from, to, light = 1, paper, over, origin = "50% 50%" }) => (
  <AbsoluteFill style={{ ...cam(t, from, to), transformOrigin: origin }}>
    <Full src="desk_dark.jpg" />
    <Full src="desk_lit.jpg" style={{ opacity: light * flick(f) }} />
    <div style={{ position: "absolute", left: 0, top: 0, width: PW, height: PH, transformOrigin: "0 0", transform: css3d(DESK_M), mixBlendMode: "multiply" }}>{paper}</div>
    {over}
    <Flame f={f} x={DESK_FLAME[0]} y={DESK_FLAME[1] + 14} h={74} life={light} />
  </AbsoluteFill>
);

/** Canvas in paper units, redrawn every frame. */
const PaperCanvas: React.FC<{ draw: (c: CanvasRenderingContext2D) => void; w?: number; h?: number; res?: number }> = ({ draw, w = PW, h = PH, res = 1.25 }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const c = ref.current?.getContext("2d");
    if (!c) return;
    c.setTransform(res, 0, 0, res, 0, 0);
    c.clearRect(0, 0, w, h);
    draw(c);
  });
  return <canvas ref={ref} width={w * res} height={h * res} style={{ position: "absolute", left: 0, top: 0, width: w, height: h }} />;
};

// ---- the master list: 4,773 strokes = 954 fives and one group of three
const DEFENDERS = 4773;
const COLS = 40;
const tally = (c: CanvasRenderingContext2D, shown: number, erased: number) => {
  c.lineCap = "round";
  for (let g = 0; g * 5 < DEFENDERS; g++) {
    if (g * 5 >= shown) break;
    const gx = 66 + (g % COLS) * 36.2;
    const gy = 58 + Math.floor(g / COLS) * 41.6;
    // rubbed out in blocks of 4 x 3 groups, in a scattered order
    const block = Math.floor((g % COLS) / 4) + Math.floor(g / COLS / 3) * 10;
    const gone = clamp((erased * 1.12 - rnd(block * 7.7)) / 0.12);
    if (gone > 0) {
      c.fillStyle = `rgba(92,70,48,${0.1 * gone})`;
      c.fillRect(gx - 6, gy - 4, 37, 40);
    }
    if (gone >= 0.97) continue;
    c.strokeStyle = `rgba(43,26,16,${0.92 * (1 - gone)})`;
    c.beginPath();
    for (let k = 0; k < 5; k++) {
      const n = g * 5 + k;
      if (n >= shown || n >= DEFENDERS) break;
      const j = (q: number) => (rnd(n * 1.3 + q) - 0.5) * 3 + gone * 7 * (rnd(n + q) - 0.3);
      if (k < 4) { c.moveTo(gx + k * 6.4 + j(1), gy + j(2)); c.lineTo(gx + k * 6.4 + j(3) - 1, gy + 29 + j(4)); }
      else { c.moveTo(gx - 5 + j(1), gy + 25 + j(2)); c.lineTo(gx + 25 + j(3), gy + 4 + j(4)); }
    }
    c.lineWidth = 2.5;
    c.stroke();
  }
};

// ---- Mehmed's ink plan: polylines drawn in order; no lettering
const PLAN: { p: Pt[]; w: number }[] = (() => {
  const L: { p: Pt[]; w: number }[] = [];
  const wob = (p: Pt[], seed: number): Pt[] => {
    const o: Pt[] = [];
    for (let i = 0; i + 1 < p.length; i++) for (let k = 0; k < 8; k++) o.push([mix(p[i][0], p[i + 1][0], k / 8) + (rnd(seed + i * 9 + k) - 0.5) * 3.4, mix(p[i][1], p[i + 1][1], k / 8) + (rnd(seed + 50 + i * 9 + k) - 0.5) * 3.4]);
    return [...o, p[p.length - 1]];
  };
  const wall = (dx: number): Pt[] => [[470 - dx, 120], [420 - dx, 260], [400 - dx, 420], [412 - dx, 590], [440 - dx, 760], [500 - dx, 950]];
  L.push({ p: wob([[470, 120], [640, 175], [800, 205], [960, 260], [1120, 330], [1260, 430], [1330, 540], [1290, 650], [1160, 720], [980, 770], [800, 840], [640, 910], [500, 950]], 1), w: 4.5 });
  L.push({ p: wob(wall(0), 2), w: 6 });
  L.push({ p: wob(wall(34), 3), w: 4 });
  L.push({ p: wob(wall(74), 4), w: 2.5 });
  const W0 = wall(0);
  for (let i = 0; i < 15; i++) {
    const u = ((i + 0.5) / 15) * 5; const k = Math.min(4, Math.floor(u)); const [x, y] = [mix(W0[k][0], W0[k + 1][0], u - k), mix(W0[k][1], W0[k + 1][1], u - k)];
    L.push({ p: wob([[x - 13, y - 12], [x + 13, y - 12], [x + 13, y + 12], [x - 13, y + 12], [x - 13, y - 12]], 10 + i), w: 3 });
  }
  for (let i = 0; i < 6; i++) { const y = 230 + i * 118; L.push({ p: wob([[150, y + 14], [205, y + 4], [330, y - 2]], 40 + i), w: 3 }); L.push({ p: wob([[306, y - 14], [332, y - 2], [308, y + 12]], 60 + i), w: 3 }); }
  L.push({ p: Array.from({ length: 34 }, (_, i): Pt => [1190 + 34 * Math.cos(i / 5.2), 560 + 34 * Math.sin(i / 5.2)]), w: 3 });
  for (let i = 0; i < 5; i++) L.push({ p: wob([[700 + i * 105, 60 + i * 34], [760 + i * 105, 84 + i * 34], [815 + i * 105, 98 + i * 36]], 80 + i), w: 2 });
  return L;
})();
const PLAN_LEN = PLAN.map(({ p }) => p.slice(1).reduce((s, q, i) => s + Math.hypot(q[0] - p[i][0], q[1] - p[i][1]), 0));
const PLAN_TOTAL = PLAN_LEN.reduce((a, b) => a + b, 0);
const drawPlan = (c: CanvasRenderingContext2D | null, u: number): Pt => {
  let left = PLAN_TOTAL * clamp(u);
  let tip: Pt = PLAN[0].p[0];
  if (c) { c.strokeStyle = "rgba(43,26,16,.9)"; c.lineCap = c.lineJoin = "round"; }
  for (const { p, w } of PLAN) {
    if (left <= 0) break;
    c?.beginPath(); c?.moveTo(...p[0]);
    for (let i = 1; i < p.length && left > 0; i++) {
      const d = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); const k = Math.min(1, left / d);
      tip = [mix(p[i - 1][0], p[i][0], k), mix(p[i - 1][1], p[i][1], k)]; c?.lineTo(...tip); left -= d;
    }
    if (c) { c.lineWidth = w * 1.35; c.stroke(); }
  }
  return tip;
};

/** Handwriting seen from too far away to read: loops and strokes only. */
const scribble = (c: CanvasRenderingContext2D, x: number, y: number, w: number, lines: number, gap: number, seed: number, u = 1, k = 1) => {
  c.strokeStyle = "rgba(43,26,16,.72)"; c.lineWidth = 2.6 * k; c.lineCap = "round";
  for (let l = 0; l < lines; l++) {
    const p = clamp(u * lines - l); if (p <= 0) break;
    const lw = w * (0.72 + 0.28 * rnd(seed + l)) * p; let px = x; c.beginPath();
    while (px < x + lw) {
      const ww = (22 + 44 * rnd(px + seed)) * k; c.moveTo(px, y + l * gap);
      for (let s = 0; s <= ww; s += 3 * k) { const a = s * 0.52 / k + rnd(px) * 6; const tall = rnd(Math.floor(a / 6.28) * 3.1 + px); c.lineTo(px + s + Math.cos(a) * 3.6 * k, y + l * gap + Math.sin(a) * (tall > 0.78 ? 12 : 5) * k); }
      px += ww + 13 * k;
    }
    c.stroke();
  }
};

const Quill: React.FC<{ x: number; y: number; f: number; h?: number; o?: number; moving?: number }> = ({ x, y, f, h = 520, o = 1, moving = 1 }) => {
  // art/quill.png is square, tip at (QX, QY)
  const b = moving * (2.4 * Math.sin(f * 1.05) + 1.4 * Math.sin(f * 1.9));
  return <Img src={art("quill.png")} style={{ position: "absolute", left: x - QUILL_TIP[0] * h, top: y - QUILL_TIP[1] * h + b, width: h, height: h, opacity: o, transformOrigin: `${QUILL_TIP[0] * 100}% ${QUILL_TIP[1] * 100}%`, transform: `rotate(${moving * 2.2 * Math.sin(f * 0.62)}deg)`, filter: "brightness(.78) sepia(.25) contrast(1.15) drop-shadow(-14px 20px 8px rgba(20,10,4,.6))" }} />;
};
const QUILL_TIP: Pt = [0.3167, 0.7917];

// ================================================================= quote on a real sheet, written word by word

type Placed = { w: string; x: number; y: number; ww: number; f0: number; f1: number };
const layoutQuote = (row: Row, width: number, size: number, lead: number): { words: Placed[]; h: number } => {
  const p = row.paras[0];
  const toks = p.text.split(/\s+/);
  const c = document.createElement("canvas").getContext("2d")!;
  c.font = `${size}px ${HAND}`;
  const sp = c.measureText(" ").width * 1.05;
  let x = 0, y = 0;
  const words = toks.map((raw, i) => {
    const w = (i === 0 ? "\u201C" : "") + raw + (i === toks.length - 1 ? "\u201D" : "");
    const ww = c.measureText(w).width;
    if (x + ww > width && x > 0) { x = 0; y += lead; }
    const k = toks.length === p.words.length ? i : Math.floor((i / toks.length) * p.words.length);
    const [, a, b] = p.words[Math.min(k, p.words.length - 1)];
    const out: Placed = { w, x, y, ww, f0: Math.round(a * 30) - row.start_frame - 2, f1: Math.round(b * 30) - row.start_frame };
    x += ww + sp;
    return out;
  });
  return { words, h: y + lead };
};

const QuoteSheet: React.FC<{ f: number; dur: number; row: Row; x: number; y: number; w: number; h: number; size?: number; speaker: string; via?: string; credit: string; rot?: number; lit?: "left" | "right" }> = ({
  f, dur, row, x, y, w, h, size = 62, speaker, via, credit, rot = -1.2, lit = "left",
}) => {
  const pad = 92;
  const { words, h: th } = useMemo(() => layoutQuote(row, w - 2 * pad, size, size * 1.22), [row, w, size]);
  const top = 176 + Math.max(0, (h - 176 - 130 - th) / 2);
  let i = 0;
  while (i + 1 < words.length && f >= words[i + 1].f0) i++;
  const a = words[i];
  const n = words[i + 1];
  const u = clamp((f - a.f0) / Math.max(3, a.f1 - a.f0));
  let qx = a.x + a.ww * u;
  let qy = a.y;
  if (n && f > a.f1) { const v = EASE_IN_OUT(clamp((f - a.f1) / Math.max(1, n.f0 - a.f1))); qx = mix(a.x + a.ww, n.x, v); qy = mix(a.y, n.y, v); }
  const done = !n && f > a.f1 + 4;
  const away = done ? prog(f, a.f1 + 4, a.f1 + 30) : 0;
  const t = f / dur;
  const enter = prog(f, 0, 14, EASE_OUT);
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, transformOrigin: "50% 60%", transform: `perspective(2400px) translate(${mix(16, -10, creep(t, 0.6))}px, ${(1 - enter) * 40 + mix(8, -8, t)}px) rotateX(${mix(5, 2, creep(t, 0.6))}deg) rotateY(${mix(-4, -1.5, creep(t, 0.6)) * (lit === "left" ? 1 : -1)}deg) rotate(${rot}deg) scale(${mix(0.985, 1.03, creep(t, 0.6))})`, opacity: Math.min(1, 0.2 + enter) }}>
      <div style={{ position: "absolute", left: 24, top: 40, right: -16, bottom: -30, background: "rgba(0,0,0,.62)", filter: "blur(26px)" }} />
      <Img src={art("parchment.png")} style={{ position: "absolute", width: w, height: h }} />
      <div style={{ position: "absolute", inset: 0, WebkitMaskImage: `url(${art("parchment.png")})`, WebkitMaskSize: "100% 100%", opacity: flick(f, 3), mixBlendMode: "multiply", background: `radial-gradient(ellipse 95% 110% at ${lit === "left" ? "12%" : "88%"} 28%, rgba(255,232,190,1), rgba(222,176,120,1) 55%, rgba(150,104,66,1) 100%)` }} />
      <div style={{ position: "absolute", left: pad, top: 62, right: pad, color: INK }}>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 46, lineHeight: 1.1 }}>{speaker}</div>
        {via ? <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 32, marginTop: 4, color: "#5b3a22" }}>{via}</div> : null}
      </div>
      <div style={{ position: "absolute", left: pad, top, color: INK, fontFamily: HAND, fontSize: size, lineHeight: 1.2 }}>
        {words.map((q, k) => {
          const v = clamp((f - q.f0) / Math.max(3, q.f1 - q.f0));
          return v <= 0 ? null : <span key={k} style={{ position: "absolute", left: q.x, top: q.y, whiteSpace: "nowrap", clipPath: v >= 1 ? undefined : `inset(-20px ${(1 - v) * 100}% -20px -12px)` }}>{q.w}</span>;
        })}
      </div>
      <div style={{ position: "absolute", left: pad, right: pad, bottom: 58, fontFamily: SANS, fontWeight: 600, fontSize: 30, color: "#5b3a22" }}>{credit}</div>
      <Quill f={f} x={pad + qx + away * 240} y={top + qy + size * 0.98 - away * 60} h={600} o={1 - prog(away, 0.5, 1)} moving={done ? 0.2 : 1} />
    </div>
  );
};

// ================================================================= people and scenes

/** Bellini's Mehmed cut out of his window; the arch is nearer to us and moves more. */
const BelliniWindow: React.FC<{ t: number; x: number; y: number; w: number; from: CamPos; to: CamPos }> = ({ t, x, y, w, from, to }) => {
  const h = (w * 2113) / 1566;
  const st = (k: number): React.CSSProperties => ({ position: "absolute", left: x, top: y, width: w, height: h, transformOrigin: "46% 32%", ...cam(t, from, to, k) });
  return (
    <>
      <Img src={art("mehmed_man.png")} style={st(1)} />
      <Img src={art("mehmed_arch.png")} style={st(1.45)} />
    </>
  );
};

const Bust: React.FC<{ f: number; t: number; x: number; y: number; w: number; from: CamPos; to: CamPos; o?: number; light?: string }> = ({ f, t, x, y, w, from, to, o = 1, light = "8% 35%" }) => {
  const h = (w * 2113) / 1566;
  const m = `url(${art("mehmed_bust.png")})`;
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, opacity: o, transformOrigin: "45% 30%", ...cam(t, from, to, 1.2) }}>
      <Img src={art("mehmed_bust.png")} style={{ position: "absolute", width: w, height: h }} />
      <div style={{ position: "absolute", inset: 0, WebkitMaskImage: m, maskImage: m, WebkitMaskSize: "100% 100%", maskSize: "100% 100%", background: `radial-gradient(ellipse 80% 62% at ${light}, rgba(20,8,2,0) 20%, rgba(12,7,6,.80) 88%)`, opacity: mix(1.12, 0.94, flick(f)) }} />
    </div>
  );
};

/** Theophilos (1928): the emperor's figure lifts off the wall behind him. */
const Theophilos: React.FC<{ t: number; w: number; x: number; y: number; from: CamPos; to: CamPos; origin?: string }> = ({ t, w, x, y, from, to, origin = "52% 58%" }) => {
  const h = (w * 1595) / 1920;
  const st = (k: number): React.CSSProperties => ({ position: "absolute", left: x, top: y, width: w, height: h, transformOrigin: origin, ...cam(t, from, to, k) });
  return (
    <>
      <Img src={art("constantine_bg.jpg")} style={st(1)} />
      <Img src={art("constantine_fig.png")} style={st(1.16)} />
    </>
  );
};

/** Drawn pointing at the origin from the right (+X); the row turns them. */
const WEAPON: Record<string, React.ReactNode> = {
  bolt: <g><path d="M0 0 L30 -9 L30 9Z" fill="#c9ccd2" /><rect x={28} y={-5} width={120} height={10} fill="#8d6237" /><path d="M118 -5 L150 -19 L160 -19 L160 19 L150 19 L118 5Z" fill="#d9cba8" /></g>,
  ball: <circle r={17} fill="#7e838b" stroke="#c9ccd2" strokeWidth={3} />,
  arrow: <g><path d="M0 0 L26 -8 L26 8Z" fill="#c9ccd2" /><rect x={24} y={-3.5} width={270} height={7} fill="#a87a48" /><path d="M250 -3 L276 -17 L304 -17 L292 0 L304 17 L276 17 L250 3Z" fill="#c5483a" /></g>,
  sword: <g><path d="M0 0 L40 -13 L330 -13 L330 13 L40 13Z" fill="#b9bec6" /><path d="M20 0 L330 0" stroke="#7e838b" strokeWidth={3} /><rect x={328} y={-46} width={14} height={92} rx={5} fill="#b98a3c" /><rect x={342} y={-10} width={74} height={20} fill="#3b2415" /><circle cx={424} r={15} fill="#b98a3c" /></g>,
  "": null,
};

const two = (n: number) => String(n).padStart(2, "0");
/** Halil as a dark robed shape walking out of the lit doorway. `d` = metres from the camera. */
const HalilWalk: React.FC<{ f: number; d: number; step?: number; o?: number }> = ({ f, d, step = 1, o = 1 }) => {
  const px = 3376 / d, fx = 614.2 + 3349 / d, fy = 573.7 + 2602 / d;
  const ih = px / 0.547, iw = (ih * 540) / 760;
  return (
    <>
      <div style={{ position: "absolute", left: fx - iw * 0.42, top: fy - px * 0.07, width: iw * 0.95, height: px * 1.15, opacity: o * 0.85, transformOrigin: "44% 6%", transform: "skewX(8deg)", background: "linear-gradient(rgba(5,3,2,.92), rgba(5,3,2,0))", clipPath: "polygon(38% 0, 52% 0, 82% 100%, 22% 100%)", filter: "blur(9px)" }} />
      <Img src={art(`halil_${two((Math.floor(f * step) % 32) + 1)}.png`)} style={{ position: "absolute", left: fx - 0.508 * iw, top: fy - 0.833 * ih, width: iw, height: ih, opacity: o, filter: "brightness(.55)" }} />
    </>
  );
};

/** Family figures from behind, walking towards the light. `d` = metres from the camera (8.8 = start). */
const FamilyWalk: React.FC<{ f: number; who: "man" | "woman" | "kids"; d: number; dx?: number; o?: number }> = ({ f, who, d, dx = 0, o = 1 }) => {
  const s = 8.8 / d;
  return <Img src={art(`family_${who}_${two((f % 32) + 1)}.png`)} style={{ position: "absolute", left: 537.6 + dx, top: 432, width: 844.8, height: 540, opacity: o, transformOrigin: `${960 - 537.6}px ${631 - 432}px`, transform: `scale(${s})` }} />;
};

/**
 * Folded parchment letter, 15th-century style: the sides are folded in, then the bottom and top thirds fold over each other and a wax seal holds the overlap.
 * `crack` breaks the seal; `open` first unfolds top and bottom, then the sides. Open sheet w x 0.62w; closed packet about 0.70w x 0.28w. Children sit on the open sheet.
 */
const Letter: React.FC<{ f: number; crack?: number; open?: number; w?: number; lum?: number; children?: React.ReactNode }> = ({ f, crack = 0, open = 0, w = 860, lum = 0.8, children }) => {
  const h = w * 0.62, sx = w * 0.15, cw = w - 2 * sx, fy = h * 0.276, ch = h - 2 * fy;
  const oTop = prog(open, 0, 0.42, EASE_IN_OUT), oBot = prog(open, 0.2, 0.62, EASE_IN_OUT), oSide = prog(open, 0.56, 1, EASE_IN_OUT);
  const kTop = 2 * oTop - 1, kBot = 2 * oBot - 1, kSide = 2 * oSide - 1;
  const paper = (x: number, y: number): React.CSSProperties => ({ backgroundImage: `url(${art("parchment.png")})`, backgroundSize: `${w}px ${h}px`, backgroundPosition: `${-x}px ${-y}px` });
  // One third of the sheet with its two side strips; strips only show on the inner face.
  const third = (y: number, hh: number, inner: boolean) => (
    <>
      <div style={{ position: "absolute", left: sx, top: 0, width: cw, height: hh, ...paper(sx, y) }} />
      {inner ? [0, 1].map((q) => (
        <div key={q} style={{ position: "absolute", left: q ? w - sx : 0, top: 0, width: sx, height: hh, transformOrigin: q ? "0 50%" : "100% 50%", transform: `scaleX(${kSide})`, filter: `brightness(${1 - 0.22 * (1 - Math.abs(kSide)) - (kSide < 0 ? 0.1 : 0)})`, ...paper(q ? w - sx : 0, y) }} />
      )) : null}
    </>
  );
  const seal = (side: 0 | 1) => (
    <div style={{ position: "absolute", left: w / 2 - 74, top: fy * 2 - 78, width: 148, height: 148, clipPath: side ? "polygon(52% 0,46% 22%,57% 40%,45% 62%,54% 82%,49% 100%,100% 100%,100% 0)" : "polygon(52% 0,46% 22%,57% 40%,45% 62%,54% 82%,49% 100%,0 100%,0 0)", transform: `translate(${(side ? 1 : -1) * crack * 46}px, ${crack * (side ? 26 : 14)}px) rotate(${(side ? 1 : -1) * crack * 24}deg) scale(.84)`, filter: "drop-shadow(3px 6px 4px rgba(30,10,5,.6))", opacity: 1 - prog(open, 0.02, 0.2) }}>
      <svg width={148} height={148} viewBox="-74 -74 148 148">
        <defs><radialGradient id="wax" cx=".36" cy=".3" r=".85"><stop offset="0" stopColor="#d6473a" /><stop offset=".45" stopColor="#9c211b" /><stop offset="1" stopColor="#4c0b0a" /></radialGradient></defs>
        <path d={Array.from({ length: 40 }, (_, i) => { const a = (i / 40) * 6.2832, r = 62 + 7 * rnd(i) + 3 * Math.sin(a * 3); return `${i ? "L" : "M"}${r * Math.cos(a)} ${r * Math.sin(a)}`; }).join("") + "Z"} fill="url(#wax)" />
        <circle r={45} fill="none" stroke="#5c0f0d" strokeWidth={4} /><circle r={45} fill="none" stroke="#e8776a" strokeWidth={1.4} transform="translate(-1.5 -1.5)" />
        {Array.from({ length: 8 }, (_, i) => <path key={i} d="M0 -8 C9 -18 9 -28 0 -38 C-9 -28 -9 -18 0 -8Z" fill="#7a1713" stroke="#d9685b" strokeWidth={1} transform={`rotate(${i * 45})`} />)}
      </svg>
    </div>
  );
  // Shade that rolls off a fold; `edge` is the side where the fold lies.
  const roll = (edge: "top" | "bottom", o: number) => <div style={{ position: "absolute", left: sx, top: 0, width: cw, height: "100%", opacity: o, background: `linear-gradient(to ${edge === "top" ? "bottom" : "top"}, rgba(40,20,8,.55), rgba(255,236,196,.20) 7%, rgba(90,56,28,0) 26%, rgba(90,56,28,.20))` }} />;
  const shX = sx * (1 - oSide), shT = fy * (1 - oTop), shB = fy * (1 - oBot);
  return (
    <div style={{ position: "absolute", left: -w / 2, top: -h / 2, width: w, height: h }}>
      <div style={{ position: "absolute", left: shX + 6, right: shX + 6, top: shT + 20, bottom: shB + 6, background: "rgba(0,0,0,.66)", filter: "blur(18px)", transform: "translate(14px, 22px)" }} />
      <div style={{ position: "absolute", inset: 0, filter: `brightness(${lum}) sepia(.28)` }}>
        <div style={{ position: "absolute", left: 0, top: fy, width: w, height: ch }}>{third(fy, ch, true)}</div>
        <div style={{ position: "absolute", left: 0, top: fy + ch, width: w, height: fy, transformOrigin: "50% 0", transform: `scaleY(${kBot})`, filter: `brightness(${kBot < 0 ? 0.86 : 1 - 0.25 * (1 - kBot)})` }}>{third(fy + ch, fy, kBot > 0)}{kBot < 0 ? roll("top", 1) : null}</div>
        <div style={{ position: "absolute", left: 0, top: 0, width: w, height: fy, transformOrigin: "50% 100%", transform: `scaleY(${kTop})`, filter: `brightness(${kTop < 0 ? 1 : 1 - 0.25 * (1 - kTop)})${kTop < 0 ? " drop-shadow(0 -7px 5px rgba(40,18,6,.7))" : ""}` }}>{third(0, fy, kTop > 0)}{kTop < 0 ? roll("bottom", 1) : null}</div>
        {[fy, fy + ch].map((y) => <div key={y} style={{ position: "absolute", left: 10, right: 10, top: y - 5, height: 11, opacity: 0.5 * prog(oSide, 0.9, 1), background: "linear-gradient(rgba(70,40,16,0), rgba(70,40,16,.5) 45%, rgba(255,240,205,.5) 60%, rgba(255,240,205,0))" }} />)}
        {[sx, w - sx].map((x) => <div key={x} style={{ position: "absolute", top: 10, bottom: 10, left: x - 5, width: 11, opacity: 0.4 * prog(oSide, 0.9, 1), background: "linear-gradient(90deg, rgba(70,40,16,0), rgba(70,40,16,.5) 45%, rgba(255,240,205,.5) 60%, rgba(255,240,205,0))" }} />)}
      </div>
      {children}
      {open < 0.2 ? <>{seal(0)}{seal(1)}</> : null}
      <Glow f={f} x={w * 0.3} y={h * 0.35} r={w * 0.4} k={0.12} />
    </div>
  );
};

// ================================================================= rows

export const cardRows: RowMap = {
  // Mehmed: 21 now, 12 then. Zonaro 1908, our Varna film, an empty hall with a small sultan, Bellini 1480.
  s04: ({ f, dur, row }) => (
    <Beats f={f} dur={dur} beats={[
      [0, (l, d, t) => (<>
        <Img src={art("ships1908.jpg")} style={{ position: "absolute", left: -330, top: -330, width: 2330, transformOrigin: "62% 52%", ...cam(t, { s: 1, x: 60 }, { s: 1.1, x: -70, y: 10 }) }} />
        <Glow f={l} x={1500} y={300} r={900} k={0.16} />
        <Smoke f={l} x={-300} y={420} w={1500} o={0.2} vx={1.1} />
        <Vignette k={0.66} />
        <Pool x={1080} y={620} w={900} h={440} o={prog(l, 44, 56)} k={0.75} />
        <div style={{ position: "absolute", right: SAFE_X, bottom: 120, textAlign: "right", textShadow: SHADOW, opacity: fade(l, at(row, "twenty-one"), 7) }}>
          <span style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 200, lineHeight: 0.9, color: "#F0C869" }}>21</span>
          <span style={{ fontFamily: SERIF, fontSize: 60, color: C.cream, marginLeft: 22 }}>years old</span>
        </div>
        <Source text="Painting, 1908" />
      </>)],
      [97, (l, d, t) => (<>
        <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 40%, #2b2018, #0b0807)" }} />
        <div style={{ position: "absolute", left: 270, top: 118, width: 1380, height: 776, overflow: "hidden", boxShadow: "0 40px 90px rgba(0,0,0,.8)", transform: `perspective(2200px) rotateY(${mix(7, 1, creep(t))}deg) rotateX(2deg) scale(${mix(0.97, 1.07, creep(t))})` }}>
          <Img src={staticFile("varna/p01_varna_spear.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover", ...cam(t, { s: 1.14, x: 34 }, { s: 1.04, x: -26 }) }} />
          <div style={{ position: "absolute", inset: 0, boxShadow: "inset 0 0 120px rgba(0,0,0,.6)" }} />
        </div>
        <Motes f={l} o={0.4} />
        <div style={{ position: "absolute", left: 0, width: W, bottom: 74, textAlign: "center", textShadow: SHADOW, opacity: fade(l, 4, 10) }}>
          <span style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 54, color: C.cream }}>Crusade of Varna, 1444</span>
          <span style={{ fontFamily: SANS, fontWeight: 500, fontSize: 32, color: "#E2CFA4", marginLeft: 26 }}>our previous film</span>
        </div>
      </>)],
      [183, (l, d, t) => (<>
        <Full src="throne.jpg" style={{ transformOrigin: "52% 58%", ...cam(t, { s: 1.0 }, { s: 1.16, y: -14 }) }} />
        <div style={{ position: "absolute", left: 640, top: -80, width: 640, height: 1240, opacity: 0.16 * flick(l), mixBlendMode: "screen", background: "linear-gradient(rgba(255,205,140,1), rgba(255,190,120,0))", clipPath: "polygon(36% 0,64% 0,100% 100%,0 100%)" }} />
        <Motes f={l} n={46} o={0.6} rise={0.25} />
        <Vignette k={0.5} />
        <div style={{ position: "absolute", left: SAFE_X, top: 640, textShadow: SHADOW, opacity: fade(l, at(row, "twelve") - 183 - 2, 7) }}>
          <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 190, lineHeight: 0.9, color: "#F0C869" }}>12</div>
          <div style={{ fontFamily: SERIF, fontSize: 52, color: C.cream, marginTop: 14 }}>on the throne in 1444</div>
        </div>
      </>)],
      [273, (l, d, t) => (<>
        <AbsoluteFill style={{ background: "radial-gradient(ellipse at 30% 40%, #241512, #0a0706)" }} />
        <BelliniWindow t={t} x={150} y={-150} w={960} from={{ s: 1.0, x: -14, y: 26 }} to={{ s: 1.09, x: 20, y: -26 }} />
        <Glow f={l} x={420} y={380} r={760} k={0.14} />
        <Motes f={l} o={0.35} />
        <Vignette k={0.55} />
        <Dossier f={l} x={1160} y={330} w={660} name="Mehmed II" start={at(row, "Sultan Mehmed") - 273} size={98} lines={[{ t: "Sultan at 12, in 1444", s: at(row, "Mehmed the") - 273 + 8 }, { t: "21 years old in 1453", s: at(row, "Second") - 273 }, { t: "He wants the city.", s: at(row, "wanted") - 273, gold: true }]} />
        <Source text="Portrait, 1480: he is 48 here" right />
      </>)],
    ]} />
  ),

  // Constantine XI: the only picture we may use is a folk painting of 1928, dated on screen.
  s10: ({ f, dur, row }) => (
    <Beats f={f} dur={dur} beats={[
      [0, (l, d, t) => (<>
        <Theophilos t={t} w={2560} x={-590} y={-760} from={{ s: 1.0, x: -50, y: 120 }} to={{ s: 1.1, x: -190, y: -20 }} />
        <AbsoluteFill style={{ background: "linear-gradient(90deg, rgba(10,7,6,0) 42%, rgba(10,7,6,.8) 68%)" }} />
        <Smoke f={l} x={-200} y={560} w={1500} o={0.22} vx={1.2} />
        <Vignette k={0.6} />
        <Dossier f={l} x={1130} y={330} w={700} name="Constantine XI" start={at(row, "Constantine")} size={84} lines={[{ t: "Roman emperor since 1449", s: at(row, "Eleventh") + 8 }, { t: "49 years old", s: at(row, "forty-nine"), big: true, gold: true }]} />
        <Source text="Painting, 1928" />
      </>)],
      [at(row, "He had"), (l, d, t) => (<>
        <Full src="chest.jpg" style={{ transformOrigin: "56% 52%", ...cam(t, { s: 1.0, x: 20 }, { s: 1.14, x: -16, y: -6 }) }} />
        <Vignette k={0.6} />
      </>)],
      [at(row, "and he"), (l, d, t) => (
        <Desk f={l} t={t} from={{ s: 1.04, x: 10 }} to={{ s: 1.16, x: -30, y: -10 }} over={<>
          <div style={{ position: "absolute", left: mix(1130, 860, creep(t, 0.4)), top: mix(620, 560, creep(t, 0.4)), transform: `perspective(1500px) rotateX(28deg) rotate(${mix(5, -5, creep(t, 0.4))}deg) scale(1.02)` }}><Letter f={l} /></div>
        </>} />
      )],
      [at(row, "The price"), (l, d, t) => {
        const cold = prog(l, at(row, "own people") - at(row, "The price") - 10, d - 8);
        return (<>
          <Full src="nave.jpg" style={{ transformOrigin: "50% 66%", ...cam(t, { s: 1.0 }, { s: 1.17, y: -20 }) }} />
          <AbsoluteFill style={{ background: "#2c4a78", mixBlendMode: "multiply", opacity: 0.85 * cold }} />
          <Glow f={l} x={620} y={420} r={620} k={0.2 * (1 - cold)} /><Glow f={l} x={1420} y={420} r={620} k={0.2 * (1 - cold)} seed={2} />
          <Motes f={l} o={0.4} /><Vignette k={0.62} />
          <Pool x={260} y={20} w={1400} h={330} o={fade(l, 16, 12)} k={0.75} />
          <div style={{ position: "absolute", top: 96, width: W, textAlign: "center", textShadow: SHADOW, opacity: fade(l, 18, 10) }}>
            <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 68, color: C.cream }}>Union of the churches</div>
            <div style={{ fontFamily: SANS, fontWeight: 500, fontSize: 36, color: "#E2CFA4", marginTop: 8 }}>proclaimed in December 1452</div>
          </div>
        </>);
      }],
    ]} />
  ),

  // Mehmed awake; the ink plan; Halil in the doorway; the dish of gold; the dish pushed aside.
  s12: ({ f, dur, row }) => {
    const bA = at(row, "and ink"), bB = at(row, "One night"), bC = at(row, "Halil came".replace("Halil", "Haleel")), bD = at(row, "The sultan");
    const u = (n: number) => 0.06 + 0.94 * clamp(n / (bB - bA));
    return (
      <Beats f={f} dur={dur} beats={[
        [0, (l, d, t) => (<>
          <AbsoluteFill style={{ background: "radial-gradient(ellipse 70% 90% at 26% 62%, #3a2012, #120b08 60%, #070504)" }} />
          <Bust f={l} t={t} x={680} y={-190} w={1230} from={{ s: 1.0, x: 26 }} to={{ s: 1.08, x: -30, y: -14 }} light="12% 40%" />
          <Flame f={l} x={360 - 10 * t} y={760 + 6 * t} h={190} />
          <div style={{ position: "absolute", left: 318 - 10 * t, top: 752 + 6 * t, width: 86, height: 420, borderRadius: "14px 14px 0 0", background: "linear-gradient(90deg, #8a6a42, #f3dcae 45%, #a37d4e)" }} />
          <AbsoluteFill style={{ background: "linear-gradient(rgba(7,5,4,0) 72%, rgba(7,5,4,.8))" }} />
          <Motes f={l} o={0.4} />
          <Source text="As told by the historian Doukas" o={fade(l, at(row, "Dookas"), 10)} />
        </>)],
        [bA, (l, d, t) => {
          const tip = project(DESK_M, ...drawPlan(null, u(l)));
          return <Desk f={l} t={t} from={{ s: 1.12, x: 50, y: 0 }} to={{ s: 1.3, x: -10, y: -34 }} paper={<PaperCanvas draw={(c) => { drawPlan(c, u(l)); }} />} over={<Quill f={l} x={tip[0]} y={tip[1]} h={470} />} />;
        }],
        [bB, (l, d, t) => (<>
          <AbsoluteFill style={{ transformOrigin: "50% 54%", ...cam(t, { s: 1.0 }, { s: 1.12, y: -8 }) }}>
            <Full src="door.jpg" />
            <HalilWalk f={l} d={13.9 - (l / 30) * 1.15} />
          </AbsoluteFill>
          <Glow f={l} x={960} y={470} r={520} k={0.12} /><Motes f={l} o={0.3} />
          <Dossier f={l} x={1230} y={340} w={600} name="Halil" start={at(row, "grand") - bB} size={90} lines={[{ t: "Grand vizier", s: at(row, "vizier") - bB }, { t: "He had always urged peace", s: at(row, "always") - bB, gold: true }]} />
        </>)],
        [bC, (l, d, t) => {
          const sh = 1 - 0.35 * t;
          return (<>
            <Full src="gold_bg.jpg" style={{ filter: "brightness(.62)", ...cam(t, { s: 1.0 }, { s: 1.08 }) }} />
            <div style={{ position: "absolute", left: 480, top: 640, width: 1000, height: 330, background: "radial-gradient(closest-side, rgba(0,0,0,.75), rgba(0,0,0,0))" }} />
            <Full src="gold_dish.png" style={{ ...cam(t, { s: 0.98, y: 34 }, { s: 1.14, y: -8 }), marginLeft: sh * (3.4 * Math.sin(l * 2.1) + 2 * Math.sin(l * 3.7)), marginTop: sh * 2.4 * Math.sin(l * 2.9 + 1) }} />
            {[0, 1, 2, 3, 4].map((i) => { const g = Math.max(0, Math.sin(l * 0.21 + i * 1.9)) ** 14; return <Glow key={i} f={l} x={760 + i * 115} y={430 + 90 * rnd(i)} r={70} k={0.95 * g} color="255,236,180" />; })}
            <Vignette k={0.72} />
          </>);
        }],
        [bD, (l, d, t) => {
          const out = prog(l, at(row, "did not") - bD - 4, d + 4, EASE_IN_OUT);
          return <Desk f={l} t={t} from={{ s: 1.2, x: 10 }} to={{ s: 1.3, x: 20, y: -20 }} paper={<PaperCanvas draw={(c) => { drawPlan(c, 1); }} />}
            over={<Img src={art("gold_dish.png")} style={{ position: "absolute", left: 260 + out * 1080, top: 150 - out * 30, width: 1250, transform: `rotate(${out * 16}deg)`, filter: "brightness(.92) drop-shadow(14px 30px 22px rgba(0,0,0,.7))" }} />} />;
        }],
      ]} />
    );
  },

  s13: ({ f, dur, row }) => {
    const t = f / dur;
    return (
      <AbsoluteFill style={{ backgroundColor: C.night, overflow: "hidden" }}>
        <AbsoluteFill style={{ transformOrigin: "30% 60%", ...cam(t, { s: 1.08, x: 30 }, { s: 1.2, x: -30, y: -8 }) }}>
          <Full src="pillow.jpg" />
          <Flame f={f} x={303} y={318} h={70} />
        </AbsoluteFill>
        <Vignette k={0.5} />
        <QuoteSheet f={f} dur={dur} row={row} x={810} y={118} w={1010} h={810} size={64} speaker="Mehmed II" via="as told by Doukas" credit="Doukas, trans. Harry J. Magoulias" />
        <Motes f={f} n={20} o={0.35} />
      </AbsoluteFill>
    );
  },

  // The master list.
  s22: ({ f, dur, row }) => {
    const bB = at(row, "Then he"), bC = at(row, "Add them"), bD = at(row, "The answer"), hit = at(row, "seventy-three") + 4;
    const lists = [0, 1, 2, 3, 4, 5, 6];
    const sheet = (i: number, x: number, y: number, r: number, o = 1) => (
      <div key={i} style={{ position: "absolute", left: x, top: y, width: 400, height: 560, transform: `rotate(${r}deg)`, opacity: o, filter: "drop-shadow(6px 12px 8px rgba(20,8,2,.55))" }}>
        <Img src={art("parchment.png")} style={{ position: "absolute", width: 560, height: 400, transformOrigin: "0 0", transform: "translate(400px,0) rotate(90deg)", filter: `brightness(${0.62 + 0.08 * rnd(i)}) sepia(.25)` }} />
        <PaperCanvas w={400} h={560} res={1} draw={(c) => scribble(c, 48, 62, 300, 15, 31, i * 13, 1, 0.8)} />
      </div>
    );
    return (
      <Beats f={f} dur={dur} beats={[
        [0, (l, d, t) => (
          <Desk f={l} t={t} from={{ s: 1.05, x: 0 }} to={{ s: 1.17, x: -20, y: -14 }} over={
            <div style={{ position: "absolute", left: 0, top: 0, width: PW, height: PH, transformOrigin: "0 0", transform: css3d(DESK_M) }}>
              {lists.map((i) => { const p = prog(l, i * 15 - 4, i * 15 + 16, EASE_OUT); return p <= 0 ? null : sheet(i, mix(i % 2 ? 1900 : -700, 90 + i * 158 + 30 * rnd(i), p), mix(700, 120 + 240 * rnd(i + 0.4), p), mix(i % 2 ? 40 : -40, -11 + 22 * rnd(i + 0.7), p)); })}
            </div>} />
        )],
        [bB, (l, d, t) => {
          const g = prog(l, 0, 34, EASE_IN_OUT), tie = prog(l, 32, 52);
          return (<>
            <Desk f={l} t={t} from={{ s: 1.14, x: -10 }} to={{ s: 1.26, x: 30, y: -20 }} over={
              <div style={{ position: "absolute", left: 0, top: 0, width: PW, height: PH, transformOrigin: "0 0", transform: css3d(DESK_M) }}>
                {lists.map((i) => sheet(i, mix(90 + i * 158 + 30 * rnd(i), 350 + i * 4, g), mix(120 + 240 * rnd(i + 0.4), 250 - i * 4, g), mix(-11 + 22 * rnd(i + 0.7), -3 + i * 0.7, g)))}
                <div style={{ position: "absolute", left: 340, top: 505, height: 30, width: 440 * tie, background: "linear-gradient(#c23a30,#7a1713)", transform: "rotate(-2deg)", boxShadow: "0 5px 6px rgba(0,0,0,.4)" }} />
                <div style={{ position: "absolute", left: 555, top: 235, width: 28, height: 590 * prog(l, 44, 64), background: "linear-gradient(90deg,#c23a30,#7a1713)", transform: "rotate(-2deg)", boxShadow: "4px 0 6px rgba(0,0,0,.4)" }} />
                <div style={{ position: "absolute", left: 540, top: 490, width: 62, height: 62, borderRadius: "50%", background: "radial-gradient(circle at 35% 30%, #d6473a, #6b1210)", opacity: prog(l, 60, 66), boxShadow: "3px 6px 7px rgba(0,0,0,.5)" }} />
              </div>} />
            <Dossier f={l} x={1120} y={380} w={740} name="George Sphrantzes" start={at(row, "George") - bB} size={72} lines={[{ t: "The emperor's trusted friend", s: at(row, "George") - bB + 18 }]} />
          </>);
        }],
        [bC, (l, d, t) => (<>
          <AbsoluteFill style={{ transformOrigin: "48% 52%", ...cam(t, { s: 1.12 }, { s: 1.02 }) }}>
            <Full src="door.jpg" />
            <DoorLeaver f={l} d={8.6 + (l / 30) * 1.15} />
          </AbsoluteFill>
          <Motes f={l} o={0.3} />
          <Pool x={1120} y={330} w={800} h={340} o={fade(l, at(row, "Tell") - bC, 8)} k={0.6} />
          <div style={{ position: "absolute", left: 1240, top: 440, fontFamily: SERIF, fontWeight: 700, fontSize: 88, color: C.cream, textShadow: SHADOW, opacity: fade(l, at(row, "Tell") - bC, 7) }}>Tell no one.</div>
        </>)],
        [bD, (l, d, t) => {
          const n = DEFENDERS * (0.12 + 0.88 * prog(l, 0, hit - bD, EASE_IN_OUT));
          const F = l + bD;
          return (<>
            <Desk f={l} t={t} from={{ s: 1.5, x: 170, y: 40 }} to={{ s: 1.05, x: 0, y: 0 }} paper={<PaperCanvas draw={(c) => tally(c, n, 0)} />} />
            <Vignette k={0.35} />
            {F < hit ? null : <Stamp f={F} start={hit} x={980} y={520} text="4,773" sub="GREEKS WHO COULD FIGHT" size={170} rot={-7} color="#B4231C" bg="rgba(239,220,184,.74)" />}
            <Pool x={1180} y={800} w={760} h={300} o={fade(F, at(row, "two hundred"), 8)} k={0.7} />
            <div style={{ position: "absolute", right: SAFE_X, bottom: 84, textAlign: "right", textShadow: SHADOW, opacity: fade(F, at(row, "two hundred"), 8), fontFamily: SERIF, fontWeight: 700, fontSize: 60, color: C.cream }}>+ about 200 foreigners</div>
          </>);
        }],
      ]} />
    );
  },

  s23: ({ f, dur, row }) => {
    const t = f / dur;
    return (
      <AbsoluteFill style={{ backgroundColor: C.night, overflow: "hidden" }}>
        <Desk f={f} t={t} light={mix(1, 0.72, prog(f, 150, dur))} from={{ s: 1.33, x: 280, y: 60 }} to={{ s: 1.42, x: 270, y: 40 }} paper={<PaperCanvas draw={(c) => tally(c, DEFENDERS, 0)} />} />
        <AbsoluteFill style={{ background: "linear-gradient(90deg, rgba(8,6,5,.1), rgba(8,6,5,.62) 55%)" }} />
        <QuoteSheet f={f} dur={dur} row={row} x={850} y={150} w={980} h={760} size={66} speaker="George Sphrantzes" credit="Sphrantzes, trans. Marios Philippides" rot={1.1} />
      </AbsoluteFill>
    );
  },

  // Giustiniani: no likeness exists, so we see him only from behind.
  s25: ({ f, dur, row }) => {
    const b2 = at(row, "Giovanni"), b3 = at(row, "In January"), b4 = at(row, "The emperor");
    return (
      <Beats f={f} dur={dur} beats={[
        [0, (l, d, t) => (<>
          <Full src="giust_bg.jpg" style={{ transformOrigin: "40% 60%", ...cam(t, { s: 1.0, x: 24 }, { s: 1.07, x: -20 }) }} />
          <Full src="giust_fig.png" style={{ transformOrigin: "40% 60%", ...cam(t, { s: 1.0, x: 24 }, { s: 1.07, x: -20 }, 1.6) }} />
          <Warm /><Glow f={0} x={1450} y={500} r={800} k={0.34} /><Motes f={l} o={0.35} /><Vignette k={0.5} />
        </>)],
        [b2, (l, d, t) => (<>
          <AbsoluteFill style={{ transformOrigin: "42% 52%", transform: "scale(1.42) translate(120px, 40px)" }}>
            <Full src="giust_bg.jpg" style={{ ...cam(t, { s: 1.02, x: -16 }, { s: 1.0, x: 22 }) }} />
            <Full src="giust_fig.png" style={{ ...cam(t, { s: 1.02, x: -16 }, { s: 1.0, x: 22 }, 1.7) }} />
          </AbsoluteFill>
          <Warm /><Glow f={0} x={1450} y={560} r={800} k={0.3} /><Vignette k={0.5} />
          <Dossier f={l} x={1060} y={300} w={800} name="Giovanni Giustiniani" start={2} size={72} lines={[{ t: "Soldier of Genoa", s: at(row, "Genoa") - b2 - 6 }, { t: "No reliable portrait survives", s: at(row, "Genoa") - b2 + 10 }]} />
        </>)],
        [b3, (l, d, t) => (<>
          <Full src="twoships.jpg" style={{ transformOrigin: "50% 60%", ...cam(t, { s: 1.0, x: 26 }, { s: 1.13, x: -34 }), marginTop: 2.5 * Math.sin(l * 0.05) }} />
          <Warm /><Vignette k={0.45} />
          <Dossier f={l} x={SAFE_X} y={96} w={700} name="26 January 1453" start={at(row, "January") - b3 - 4} size={66} lines={[{ t: "2 ships", s: at(row, "two ships") - b3, big: true, gold: true }, { t: "700 men", s: at(row, "seven") - b3, big: true, gold: true }]} />
        </>)],
        [b4, (l, d, t) => (<>
          <Full src="dusk.jpg" style={{ transformOrigin: "30% 40%", ...cam(t, { s: 1.0, x: -20 }, { s: 1.12, x: 26, y: 12 }) }} />
          <Vignette k={0.5} />
          <Pool x={760} y={700} w={1260} h={400} o={fade(l, at(row, "command") - b4, 8)} k={0.7} />
          <div style={{ position: "absolute", right: SAFE_X, bottom: 110, textAlign: "right", textShadow: SHADOW, opacity: fade(l, at(row, "command") - b4, 8), fontFamily: SERIF, fontWeight: 700, fontSize: 66, color: C.cream }}>Commander of the land walls</div>
        </>)],
      ]} />
    );
  },

  s31: ({ f, dur, row }) => {
    const b2 = at(row, "Mehmed"), b3 = at(row, "His own");
    const crack = prog(f, at(row, "adviser"), at(row, "adviser") + 12, EASE_OUT), open = prog(f, at(row, "wrote"), at(row, "wrote") + 42, (x) => x);
    return (
      <Beats f={f} dur={dur} beats={[
        [0, (l, d, t) => (<>
          <Full src="fourships.jpg" style={{ transformOrigin: "46% 56%", ...cam(t, { s: 1.0, x: 26 }, { s: 1.1, x: -26 }), marginTop: 2 * Math.sin(l * 0.06) }} /><Warm /><Vignette k={0.45} />
        </>)],
        [b2, (l, d, t) => (<>
          <AbsoluteFill style={{ transform: "translate(-250px,0)" }}><AbsoluteFill style={{ transformOrigin: "50% 54%", ...cam(t, { s: 1.0 }, { s: 1.06 }) }}><Full src="door.jpg" /><DoorLeaver f={l} d={8.4 + (l / 30) * 1.4} /></AbsoluteFill></AbsoluteFill>
          <AbsoluteFill style={{ background: "linear-gradient(90deg, rgba(8,6,5,0) 52%, #0a0706 72%)" }} />
          <Bust f={l} t={t} x={1000} y={10} w={900} from={{ s: 1.0, x: 24 }} to={{ s: 1.07, x: -18 }} light="10% 34%" />
          <Pool x={-160} y={760} w={1100} h={360} o={fade(l, at(row, "sacked") - b2, 8)} k={0.7} />
          <div style={{ position: "absolute", left: SAFE_X, bottom: 100, fontFamily: SERIF, fontWeight: 700, fontSize: 66, color: C.cream, textShadow: SHADOW, opacity: fade(l, at(row, "sacked") - b2, 8) }}>The admiral is dismissed</div>
        </>)],
        [b3, (l, d, t) => (<>
          <Full src="gold_bg.jpg" style={{ filter: "brightness(.6)", ...cam(t, { s: 1.02, x: 20 }, { s: 1.14, x: -20 }) }} />
          <div style={{ position: "absolute", left: 960, top: 520, transform: `perspective(1800px) rotateX(${mix(16, 6, creep(t))}deg) rotate(${mix(-5, -1, creep(t))}deg) scale(${mix(1.56, 1.24, creep(t))})` }}>
            <Letter f={l} crack={crack} open={open}>
              <div style={{ position: "absolute", inset: 0, opacity: prog(open, 0.8, 1), filter: "blur(2.6px)" }}><PaperCanvas w={860} h={533} res={1} draw={(c) => scribble(c, 110, 90, 640, 9, 42, 5, prog(f, at(row, "wrote") + 34, dur - 12, (x) => x), 1.15)} /></div>
            </Letter>
          </div>
          <Vignette k={0.7} />
          <Pool x={260} y={760} w={1400} h={360} o={fade(f, at(row, "people"), 8)} k={0.86} />
          <div style={{ position: "absolute", width: W, bottom: 92, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: 58, color: C.cream, textShadow: SHADOW, opacity: fade(f, at(row, "people"), 8) }}>People question his judgement</div>
        </>)],
      ]} />
    );
  },

  s38: ({ f, dur, row }) => {
    const t = f / dur;
    return (
      <AbsoluteFill style={{ backgroundColor: "#05080e", overflow: "hidden" }}>
        <Full src="nightship.jpg" style={{ transformOrigin: "30% 55%", ...cam(t, { s: 1.0, x: -10 }, { s: 1.12, x: 26 }), marginTop: 3 * Math.sin(f * 0.055) }} />
        <Smoke f={f} x={-400} y={420} w={1700} o={0.12} vx={0.8} /><Vignette k={0.5} />
        <QuoteSheet f={f} dur={dur} row={row} x={890} y={150} w={950} h={770} size={62} speaker="One of the crew" via="as told by Barbaro" credit="Nicolò Barbaro, trans. John Melville-Jones" rot={0.9} />
      </AbsoluteFill>
    );
  },

  s39: ({ f, dur, row }) => {
    const b2 = at(row, "When they"), wept = at(row, "wept");
    return (
      <Beats f={f} dur={dur} beats={[
        [0, (l, d, t) => (<><Full src="emptysea.jpg" style={{ ...cam(t, { s: 1.02, x: 20 }, { s: 1.09, x: -10 }) }} /><Vignette k={0.5} /></>)],
        [b2, (l, d, t) => {
          const dim = prog(l, at(row, "no fleet") - b2, wept - b2 + 16);
          return (<>
            <Theophilos t={t} w={3300} x={-760} y={-1080} from={{ s: 1.0, x: 10 }} to={{ s: 1.08, x: -14, y: 24 }} origin="50% 52%" />
            <AbsoluteFill style={{ background: "radial-gradient(ellipse 48% 62% at 50% 46%, rgba(12,8,8,.05), rgba(8,6,8,.92) 100%)" }} />
            <AbsoluteFill style={{ background: "#0a0d16", opacity: 0.46 * dim }} />
            <Flame f={l} x={300} y={800} h={150} life={1 - dim} />
            <div style={{ position: "absolute", left: 264, top: 792, width: 72, height: 400, borderRadius: "12px 12px 0 0", background: "linear-gradient(90deg, #8a6a42, #f3dcae 45%, #a37d4e)", filter: `brightness(${1 - 0.68 * dim})` }} />
            <Smoke f={l} x={-60} y={330} w={760} o={0.35 * prog(l, wept - b2, d)} vx={0.2} />
            <Source text="Painting, 1928" right />
          </>);
        }],
      ]} />
    );
  },

  // Seven weeks; Halil; the offer; its terms.
  s43: ({ f, dur, row }) => {
    const b2 = at(row, "and Haleel"), b3 = at(row, "So says"), b4 = at(row, "Leave");
    const sent = prog(f, at(row, "sent"), b4 - 2, EASE_IN_OUT);
    const term = (text: string, s: number, y: number) => <div style={{ position: "absolute", left: 96, right: 80, top: y, fontFamily: HAND, fontSize: 58, lineHeight: 1.12, color: INK, opacity: prog(f, s, s + 5), clipPath: `inset(-10px ${(1 - prog(f, s, s + 34, (x) => x)) * 100}% -14px -10px)` }}>{text}</div>;
    return (
      <Beats f={f} dur={dur} beats={[
        [0, (l, d, t) => (<>
          <AbsoluteFill style={{ background: "radial-gradient(ellipse 80% 90% at 70% 50%, #38150f, #0a0605 75%)" }} />
          <Bust f={l} t={t} x={860} y={-90} w={1020} from={{ s: 1.0, x: 20 }} to={{ s: 1.08, x: -26, y: -10 }} light="14% 34%" />
          <Glow f={l} x={820} y={420} r={620} k={0.16} /><Motes f={l} o={0.35} />
          <svg width={W} height={H} style={{ position: "absolute" }}>{Array.from({ length: 7 }, (_, i) => { const p = prog(l, at(row, "siege") + i * 5, at(row, "siege") + i * 5 + 8); return <line key={i} x1={170 + i * 88} y1={330} x2={170 + i * 88 - 8 * p} y2={330 + 230 * p} stroke={C.cream} strokeWidth={15} strokeLinecap="round" opacity={p > 0 ? 0.94 : 0} />; })}</svg>
          <div style={{ position: "absolute", left: 150, top: 620, fontFamily: SERIF, fontWeight: 700, fontSize: 78, color: "#F0C869", textShadow: SHADOW, opacity: fade(l, at(row, "seven"), 8) }}>7 weeks of siege</div>
        </>)],
        [b2, (l, d, t) => (<>
          <AbsoluteFill style={{ transform: "scale(1.22) translate(-60px,-40px)" }}><AbsoluteFill style={{ transformOrigin: "55% 55%", ...cam(t, { s: 1.0 }, { s: 1.07 }) }}><Full src="door.jpg" /><HalilWalk f={l} d={8.6 - (l / 30) * 1.15} /></AbsoluteFill></AbsoluteFill>
          <Motes f={l} o={0.3} />
          <Pool x={-160} y={700} w={1000} h={400} o={fade(l, 8, 8)} k={0.6} />
          <div style={{ position: "absolute", left: SAFE_X, bottom: 110, fontFamily: SERIF, fontWeight: 700, fontSize: 70, color: C.cream, textShadow: SHADOW, opacity: fade(l, 8, 8) }}>Halil still wants peace</div>
        </>)],
        [b3, (l, d, t) => (<>
          <div style={{ position: "absolute", left: 0, top: 0, width: 952, height: H, overflow: "hidden" }}>
            <Theophilos t={t} w={2700} x={-1010} y={-800} from={{ s: 1.0, x: 26 }} to={{ s: 1.06, x: -4 }} />
            <AbsoluteFill style={{ background: "linear-gradient(rgba(40,18,58,.30), rgba(14,8,20,.72))" }} />
          </div>
          <div style={{ position: "absolute", left: 968, top: 0, width: 952, height: H, overflow: "hidden", background: "radial-gradient(ellipse at 50% 40%, #4a1712, #120807)" }}>
            <Bust f={l} t={t} x={-10} y={-10} w={930} from={{ s: 1.0, x: -16 }} to={{ s: 1.06, x: 12 }} light="20% 34%" />
          </div>
          <div style={{ position: "absolute", left: 952, top: 0, width: 16, height: H, background: "linear-gradient(90deg,#4d3714,#C99A3C,#4d3714)" }} />
          <div style={{ position: "absolute", left: mix(1540, 560, sent), top: mix(860, 720, sent) - 30 * Math.sin(Math.PI * sent), transform: `rotate(${mix(8, -7, sent)}deg) scale(${0.72 + 0.08 * Math.sin(Math.PI * sent)})`, opacity: prog(f, at(row, "sent") - 6, at(row, "sent") + 4) }}><Letter f={l} /></div>
          <Vignette k={0.4} />
          <Source text="Constantine XI, painting, 1928" />
          <Source text="Mehmed II, portrait, 1480" right />
        </>)],
        [b4, (l, d, t) => (<>
          <Full src="gold_bg.jpg" style={{ filter: "brightness(.5) hue-rotate(250deg) saturate(.6)", ...cam(t, { s: 1.02, x: -20 }, { s: 1.12, x: 20 }) }} />
          <div style={{ position: "absolute", left: 960, top: 520, transform: `perspective(1800px) rotateX(${mix(12, 4, creep(t))}deg) rotate(${mix(3, 0.5, creep(t))}deg) scale(${mix(1.42, 1.56, creep(t))})` }}>
            <Letter f={l} crack={1} open={1}>
              <div style={{ position: "absolute", left: 96, top: 62, fontFamily: SERIF, fontWeight: 700, fontSize: 31, color: "#5b3a22" }}>The offer, says Doukas</div>
              {term("Leave, with your officials and your goods.", at(row, "Leave"), 132)}
              {term("The people will not be harmed.", at(row, "the people"), 318)}
            </Letter>
          </div>
          <Vignette k={0.6} />
        </>)],
      ]} />
    );
  },

  s44: ({ f, dur, row }) => {
    const t = f / dur;
    return (
      <AbsoluteFill style={{ backgroundColor: C.night, overflow: "hidden" }}>
        <Full src="dusk.jpg" style={{ transformOrigin: "70% 40%", ...cam(t, { s: 1.16, x: 130, y: 20 }, { s: 1.04, x: 30, y: 0 }) }} />
        <AbsoluteFill style={{ background: "linear-gradient(90deg, rgba(8,6,8,.25), rgba(8,6,8,.1))" }} /><Motes f={f} n={26} color="255,170,110" o={0.45} rise={0.8} /><Vignette k={0.55} />
        <QuoteSheet f={f} dur={dur} row={row} x={90} y={112} w={1090} h={830} size={62} speaker="Constantine XI" via="as told by Doukas" credit="Doukas, trans. Harry J. Magoulias" rot={-0.8} lit="right" />
      </AbsoluteFill>
    );
  },

  // Five witnesses, five stories.
  s50: ({ f, dur, row }) => {
    const m = [
      { s: at(row, "crossbow"), who: "Kritoboulos", what: "crossbow bolt, chest", x: 0.5, y: 0.475, a: -28, k: "bolt" },
      { s: at(row, "lead ball"), who: "Doukas", what: "lead ball, arm", x: 0.665, y: 0.55, a: -12, k: "ball" },
      { s: at(row, "arrow under"), who: "Leonard", what: "arrow, armpit", x: 0.392, y: 0.498, a: 205, k: "arrow" },
      { s: at(row, "sword"), who: "Tursun Beg", what: "run through with a sword", x: 0.51, y: 0.6, a: 161, k: "sword" },
      { s: at(row, "simply"), who: "Barbaro", what: "no wound: he ran", x: 0, y: 0, a: 0, k: "" },
    ];
    const b2 = at(row, "A crossbow"), b3 = at(row, "An Ottoman"), b4 = at(row, "Barbaro");
    const figure = (l: number, t: number, from: CamPos, to: CamPos, gone = 0) => (
      <div style={{ position: "absolute", left: 60, top: -50, width: 1300, height: 1300, transformOrigin: "50% 45%", ...cam(t, from, to) }}>
        <div style={{ position: "absolute", inset: 0, transform: `translateX(${-gone * 420}px)`, opacity: 1 - gone }}><Img src={art("armour.png")} style={{ width: 1300, height: 1300 }} /></div>
        <svg width={1300} height={1300} style={{ position: "absolute", left: 0, top: 0, opacity: 1 - gone }}>
          {m.slice(0, 4).map((q) => { const p = prog(f, q.s, q.s + 10, EASE_OUT); const fly = prog(f, q.s - 7, q.s + 1, (x) => x * x); return fly <= 0 ? null : <g key={q.who} transform={`translate(${q.x * 1300} ${q.y * 1300})`}><g transform={`rotate(${q.a}) translate(${(1 - fly) * 760} 0)`}>{WEAPON[q.k]}</g><circle r={mix(110, 34, p)} fill="none" stroke="#E0483C" strokeWidth={6} opacity={p} /><circle r={11 * p} fill="#E0483C" /><circle r={34 + ((f - q.s) % 45) * 0.9} fill="none" stroke="#E0483C" strokeWidth={3} opacity={0.5 * (1 - ((f - q.s) % 45) / 45)} /></g>; })}
        </svg>
      </div>
    );
    const back = <AbsoluteFill style={{ background: "radial-gradient(ellipse 60% 90% at 36% 46%, #2a221d, #0c0908 72%)" }} />;
    const list = (
      <div style={{ position: "absolute", left: 1130, top: 196, width: 720, textShadow: SHADOW }}>
        {m.map((q) => { const p = prog(f, q.s, q.s + 12, EASE_OUT); return <div key={q.who} style={{ height: 132, opacity: p, transform: `translateX(${(1 - p) * -24}px)` }}><div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 48, color: C.cream, lineHeight: 1.1 }}>{q.who}</div><div style={{ fontFamily: SANS, fontWeight: 500, fontSize: 36, color: "#F0A79C", marginTop: 4 }}>{q.what}</div></div>; })}
      </div>
    );
    return (
      <Beats f={f} dur={dur} beats={[
        [0, (l, d, t) => (<>
          <Img src={art("chronicle.jpg")} style={{ position: "absolute", left: -80, top: -520, width: 2080, transformOrigin: "26% 36%", ...cam(t, { s: 1.0, x: 24 }, { s: 1.09, x: -10 }) }} />
          <Vignette k={0.7} /><Source text="A later Russian telling, 1568-76" y={120} />
        </>)],
        [b2, (l, d, t) => <>{back}{figure(l, t, { s: 1.12, x: 20, y: 40 }, { s: 1.24, x: -10, y: 20 })}<Motes f={l} o={0.3} /><Vignette k={0.4} />{list}</>],
        [b3, (l, d, t) => <>{back}{figure(l, t, { s: 1.0, x: -30, y: 0 }, { s: 1.12, x: 0, y: -50 })}<Motes f={l} o={0.3} /><Vignette k={0.4} />{list}</>],
        [b4, (l, d, t) => <>{back}{figure(l, t, { s: 1.06, x: 0 }, { s: 1.0, x: 10 }, prog(f, at(row, "simply"), dur - 4, EASE_IN_OUT))}<Motes f={l} o={0.3} /><Vignette k={0.4} />{list}</>],
      ]} />
    );
  },

  // Hagia Sophia: the 1852 lithograph outside; the inside is our own illustration and says so.
  s55: ({ f, dur, row }) => {
    const b2 = at(row, "People"), b3 = at(row, "waiting"), b4 = at(row, "The soldiers");
    const hits = [at(row, "broke"), at(row, "broke") + 11, at(row, "axes") - 2, at(row, "axes") + 12];
    return (
      <Beats f={f} dur={dur} beats={[
        [0, (l, d, t) => (<>
          <Img src={art("sophia.jpg")} style={{ position: "absolute", left: -96, top: -54, width: 2112, height: 1188, transformOrigin: "62% 46%", ...cam(t, { s: 1.0, x: 34 }, { s: 1.15, x: -44, y: 14 }) }} />
          <AbsoluteFill style={{ background: "linear-gradient(rgba(70,24,10,.35), rgba(20,10,8,.45))", mixBlendMode: "multiply" }} />
          <Smoke f={l} x={-500} y={-40} w={1900} o={0.5} vx={1.6} /><Smoke f={l} x={700} y={260} w={1700} o={0.32} vx={1.1} flip /><Motes f={l} color="255,150,80" o={0.6} rise={1.2} />
          <Vignette k={0.7} /><Source right y={130} text="Print of 1852. The minarets came after 1453." />
        </>)],
        [b2, (l, d, t) => (<>
          <Full src="nave.jpg" style={{ transformOrigin: "50% 74%", ...cam(t, { s: 1.5, y: 10, x: 60 }, { s: 1.2, y: 0, x: -10 }) }} />
          <Glow f={l} x={330} y={480} r={420} k={0.16} /><Glow f={l} x={1560} y={470} r={420} k={0.16} seed={3} /><Motes f={l} o={0.45} /><Vignette k={0.55} /><Source text="Illustration" />
        </>)],
        [b3, (l, d, t) => (<>
          <Full src="dome.jpg" style={{ transformOrigin: "50% 30%", filter: "brightness(.9) sepia(.7) saturate(1.35)", ...cam(t, { s: 1.0, y: -20 }, { s: 1.15, y: 40 }) }} />
          <div style={{ position: "absolute", left: 560, top: -160, width: 900, height: 1400, opacity: (0.34 + 0.05 * Math.sin(l * 0.06)) * (1 - 0.75 * prog(l, 52, d)), mixBlendMode: "screen", background: "linear-gradient(rgba(255,232,196,.95), rgba(255,215,160,0) 92%)", clipPath: "polygon(38% 0,58% 0,92% 100%,14% 100%)", filter: "blur(14px)" }} />
          <AbsoluteFill style={{ background: "linear-gradient(#e8b27a, #a8683a)", mixBlendMode: "multiply", opacity: 0.72 }} /><Glow f={l} x={330} y={840} r={620} k={0.22} /><Glow f={l} x={1590} y={840} r={620} k={0.22} seed={3} />
          <Motes f={l} n={60} color="255,226,180" o={0.7} rise={-0.35} /><AbsoluteFill style={{ background: "#140b07", opacity: 0.45 * prog(l, 52, d) }} /><Vignette k={0.6} /><Source text="Illustration" />
        </>)],
        [b4, (l, d, t) => {
          const F = l + b4; const last = hits.filter((h) => F >= h).pop(); const sh = last === undefined ? 0 : Math.exp(-(F - last) / 4) * 13;
          const n = hits.filter((h) => F >= h).length;
          return (<>
            <AbsoluteFill style={{ transformOrigin: "50% 50%", ...cam(t, { s: 1.03 }, { s: 1.15 }), marginLeft: sh * Math.sin(l * 2.7), marginTop: sh * Math.cos(l * 3.3) }}>
              <Full src="barred.jpg" />
              <svg width={W} height={H} style={{ position: "absolute", mixBlendMode: "screen" }}>
                <defs><filter id="bl" filterUnits="userSpaceOnUse" x="0" y="-200" width="1920" height="1500"><feGaussianBlur stdDeviation="16" /></filter></defs>
                {hits.slice(0, n).map((h, i) => {
                  const cx = [905, 1010, 820, 965][i], cy = [330, 560, 610, 190][i], g = 0.8 + 0.5 * Math.exp(-(F - h) / 5), len = [150, 190, 130, 170][i];
                  const side = (sg: number) => Array.from({ length: 9 }, (_, k) => { const v = sg > 0 ? k : 8 - k; const wd = 11 * Math.sin((Math.PI * (v + 0.4)) / 8.8) * (0.4 + rnd(i * 17 + v * 3 + sg)); return `${cx + sg * wd + 5 * (rnd(i * 5 + v) - 0.5)} ${cy - len * 0.62 + (v / 8) * len * 1.24}`; });
                  const d0 = `M${[...side(1), ...side(-1)].join("L")}Z`;
                  return <g key={i} opacity={Math.min(1, g)}><g transform={`rotate(${[-9, 13, -17, 7][i]} ${cx} ${cy})`}><path d={d0} fill="#ff9d45" stroke="#ff8a30" strokeWidth={30} filter="url(#bl)" opacity={0.75} /><path d={d0} fill="#ffc983" /></g>
                    <path d={`M${cx} ${cy} L${cx - 420} ${H + 100} L${cx + 420} ${H + 100}Z`} fill="#ff9d45" opacity={0.07} />
                    {Array.from({ length: 9 }, (_, k) => { const a = -2.8 + 2.5 * rnd(i * 20 + k), v = 9 + 16 * rnd(i * 31 + k), q = F - h; return q > 16 ? null : <rect key={k} x={cx + Math.cos(a) * v * q} y={cy + Math.sin(a) * v * q + 0.7 * q * q} width={20} height={5} fill="#d9a066" transform={`rotate(${q * 25 * rnd(k)} ${cx + Math.cos(a) * v * q} ${cy + Math.sin(a) * v * q})`} />; })}</g>;
                })}
              </svg>
              <Full src="barred_people.png" style={{ filter: "brightness(.6)", marginTop: 12 - sh * 0.6, ...cam(t, { s: 1.03 }, { s: 1.09 }) }} />
            </AbsoluteFill>
            <Vignette k={0.6} /><Source text="Illustration" />
          </>);
        }],
      ]} />
    );
  },

  // One light = 100 people. Then the counter becomes one of the counted.
  s56: ({ f, dur, row }) => {
    const b2 = at(row, "The real"), b3 = at(row, "Sfrantzeez"), b4 = at(row, "So were");
    const lights = (F: number) => {
      const half = prog(F, at(row, "half"), at(row, "half") + 24);
      return (c: CanvasRenderingContext2D) => {
        for (let i = 0; i < 540; i++) {
          const dead = i % 27 === 13 && i / 27 < 20 ? true : i % 27 === 26;                       // 20 + 20 = 40 lights = 4,000 dead
          const depth = rnd(i * 2.7); const y = 380 + 560 * depth ** 1.25; const s = 0.45 + 0.9 * depth;
          const go = prog(F, at(row, "taken") - 10, at(row, "taken") + 60);
          const x = 960 + (rnd(i) - 0.5) * 2000 * (0.62 + 0.42 * depth) + (dead ? 0 : go * 60 * s + Math.max(0, F - at(row, "taken")) * 0.35 * s);
          const on = prog(F, rnd(i + 0.3) * 40 - 20, rnd(i + 0.3) * 40);
          const off = dead ? prog(F, at(row, "four thousand") + rnd(i) * 26, at(row, "four thousand") + 14 + rnd(i) * 26) : 0;
          const hollow = !dead && rnd(i + 9.1) < 0.5 ? half : 0;
          const a = on * (1 - 0.93 * off) * (0.8 + 0.2 * Math.sin(F * 0.2 + i));
          const r = 7.5 * s;
          if (hollow < 1) {
            const g = c.createRadialGradient(x, y, 0, x, y, r * 4); g.addColorStop(0, `rgba(255,214,140,${a * (1 - hollow)})`); g.addColorStop(0.24, `rgba(255,170,80,${0.55 * a * (1 - hollow)})`); g.addColorStop(1, "rgba(255,140,50,0)");
            c.fillStyle = g; c.fillRect(x - r * 4, y - r * 4, r * 8, r * 8);
          }
          if (hollow > 0) { c.strokeStyle = `rgba(226,207,164,${0.42 * hollow})`; c.lineWidth = 2; c.beginPath(); c.arc(x, y, r, 0, 7); c.stroke(); }
          if (off > 0) { c.fillStyle = `rgba(120,110,104,${0.5 * off})`; c.beginPath(); c.arc(x, y, r * 0.7, 0, 7); c.fill(); }
        }
      };
    };
    const field = (F: number, t: number, a: CamPos, b: CamPos) => (<>
      <Full src="ruin.jpg" style={{ filter: "brightness(.36) sepia(.45)", ...cam(t, a, b, 0.6) }} />
      <AbsoluteFill style={{ transformOrigin: "50% 60%", ...cam(t, a, b) }}><PaperCanvas w={W} h={H} res={1} draw={lights(F)} /></AbsoluteFill>
      <AbsoluteFill style={{ background: "linear-gradient(rgba(10,7,6,.72), rgba(10,7,6,0) 40%)" }} /><Vignette k={0.55} />
    </>);
    const num = (F: number, s: number, big: string, small: string, x: number) => (
      <div style={{ position: "absolute", left: x, top: 84, textShadow: SHADOW, opacity: fade(F, s, 8), transform: `translateY(${(1 - prog(F, s, s + 14, EASE_OUT)) * 16}px)` }}>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 92, lineHeight: 1, color: C.cream }}>{big}</div><div style={{ fontFamily: SANS, fontWeight: 500, fontSize: 38, color: "#E2CFA4", marginTop: 8 }}>{small}</div>
      </div>
    );
    return (
      <Beats f={f} dur={dur} beats={[
        [0, (l, d, t) => (<>{field(f, t, { s: 1.0 }, { s: 1.08, x: -16 })}{num(f, at(row, "almost four"), "almost 4,000", "dead", 150)}{num(f, at(row, "fifty"), "50,000", "taken captive", 1040)}<Source text="Kritoboulos's figures. One light = 100 people" /></>)],
        [b2, (l, d, t) => (<>{field(f, t, { s: 1.16, x: 20, y: -20 }, { s: 1.04, x: -10 })}{num(f, at(row, "half"), "perhaps half that", "captives: a modern estimate", 150)}<Source text="One light = 100 people" /></>)],
        [b3, (l, d, t) => <><Desk f={l} t={t} light={mix(0.95, 0.5, creep(t))} from={{ s: 1.08 }} to={{ s: 1.3, x: 30, y: -40 }} paper={<PaperCanvas draw={(c) => tally(c, DEFENDERS, prog(l, 24, d + 8, (x) => x))} />} /><Vignette k={0.45} /></>],
        [b4, (l, d, t) => {
          const F = l + b4; const alone = prog(F, at(row, "The sultan") - 6, at(row, "The sultan") + 26); const dist = 8.9 + (l / 30) * 0.62;
          return (<>
            <AbsoluteFill style={{ transformOrigin: "50% 58%", ...cam(t, { s: 1.0 }, { s: 1.16, y: -14 }) }}>
              <Full src="family_bg.jpg" />
              <FamilyWalk f={l} who="man" d={dist + alone * 0.7} dx={-90 * alone} o={1 - alone} /><FamilyWalk f={l + 9} who="woman" d={dist + alone * 0.5} dx={-60 * alone} o={(1 - alone) * fade(l, 0, 1)} />
              <FamilyWalk f={l + 4} who="kids" d={dist} dx={-60 * alone} />
            </AbsoluteFill>
            <Glow f={0} x={960} y={470} r={720} k={0.2} /><Motes f={l} o={0.35} /><Vignette k={0.5} />
          </>);
        }],
      ]} />
    );
  },

  s58: ({ f, dur, row }) => {
    const t = f / dur;
    return (
      <AbsoluteFill style={{ backgroundColor: C.night, overflow: "hidden" }}>
        <Full src="ruin.jpg" style={{ transformOrigin: "30% 50%", ...cam(t, { s: 1.03, x: 10 }, { s: 1.1, x: 30 }) }} /><Warm /><Glow f={0} x={520} y={430} r={760} k={0.42} color="255,190,120" /><Smoke f={f + 60} x={-300} y={200} w={1700} o={0.4} vx={0.9} /><Vignette k={0.55} />
        <QuoteSheet f={f} dur={dur} row={row} x={860} y={190} w={960} h={680} size={74} speaker="Mehmed II" via="as told by Kritoboulos" credit="Kritovoulos, trans. Charles T. Riggs" rot={-1} />
      </AbsoluteFill>
    );
  },
};

/** A man from behind leaving through the lit doorway of art/door.jpg (family loop, re-placed for that camera). */
function DoorLeaver({ f, d }: { f: number; d: number }) {
  // in the loop picture his feet are at (FEET) and he is FIG_H px tall at 844.8 px width
  const px = 3180 / d, fx = 614.2 + 3349 / d, fy = 573.7 + 2602 / d;
  const k = px / LEAVER.h;
  return <Img src={art(`family_man_${two((f % 32) + 1)}.png`)} style={{ position: "absolute", left: fx - LEAVER.x * k, top: fy - LEAVER.y * k, width: 844.8 * k, height: 540 * k }} />;
}
const LEAVER = { x: 195, y: 462, h: 330 };

