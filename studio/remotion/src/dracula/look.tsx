// The film's own look for cards and overlays: ink night, one ember light, words that cool like coals (owner: cards agent).
import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { C, EASE_OUT, H, SAFE_X, SAFE_Y, SANS, SERIF, W, fade, mix, prog, rnd, rowWords } from "./types";
import type { Row } from "./types";

export const art = (n: string) => staticFile(`dracula/art/${n}`);
export const SHADOW = "0 2px 4px rgba(5,7,12,.9), 0 0 24px rgba(5,7,12,.75)";
export const clamp = (t: number) => Math.min(1, Math.max(0, t));
/** Flame-like unsteadiness, about 0.85 .. 1 */
export const flick = (f: number, seed = 0) => 0.92 + 0.045 * Math.sin(f * 0.37 + seed) + 0.025 * Math.sin(f * 0.91 + seed * 2.3) + 0.012 * Math.sin(f * 1.63 + seed);

const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
export const lerpColor = (a: string, b: string, t: number) => {
  const p = hex(a), q = hex(b);
  return `rgb(${p.map((v, i) => Math.round(mix(v, q[i], clamp(t)))).join(",")})`;
};

export const Glow: React.FC<{ x: number; y: number; r: number; k?: number; color?: string; f?: number; seed?: number }> = ({ x, y, r, k = 0.35, color = "226,134,59", f = 0, seed = 0 }) => (
  <div style={{ position: "absolute", left: x - r, top: y - r, width: 2 * r, height: 2 * r, opacity: flick(f, seed), mixBlendMode: "screen", background: `radial-gradient(closest-side, rgba(${color},${k}), rgba(${color},${k * 0.42}) 34%, rgba(${color},${k * 0.1}) 68%, rgba(${color},0))` }} />
);

/** A few sparks drifting up. Never many: they only keep the dark alive. */
export const Sparks: React.FC<{ f: number; n?: number; o?: number; seed?: number; w?: number }> = ({ f, n = 16, o = 0.7, seed = 0, w = W }) => (
  <svg width={w} height={H} style={{ position: "absolute", left: 0, top: 0 }}>
    {Array.from({ length: n }, (_, i) => {
      const k = i + seed * 57.3, z = 0.5 + rnd(k * 3.1) * 1.5;
      const x = rnd(k) * w + Math.sin(f * 0.017 * z + k) * 34;
      const y = (((rnd(k + 0.2) * 1200 - f * 0.75 * z) % 1200) + 1200) % 1200 - 60;
      return <circle key={i} cx={x} cy={y} r={0.9 + z} fill={C.ember} opacity={o * (0.3 + 0.35 * (1 + Math.sin(f * 0.09 * z + k * 1.7))) * Math.sin(clamp(y / 1080) * Math.PI)} />;
    })}
  </svg>
);

/** Ink-night ground with one light. */
export const Night: React.FC<{ f: number; lx?: number; ly?: number; lr?: number; k?: number; color?: string }> = ({ f, lx = 960, ly = 540, lr = 900, k = 0.16, color }) => (
  <AbsoluteFill style={{ background: `radial-gradient(ellipse 80% 85% at ${(lx / W) * 100}% ${(ly / H) * 100}%, #1a1f2b, ${C.night} 62%, #080a0f)` }}>
    <Glow x={lx} y={ly} r={lr} k={k} f={f} color={color} />
  </AbsoluteFill>
);

/** Small flame, base at (x, y). `life` 0..1; under about 0.35 it turns to a low blue-edged ember. */
export const Flame: React.FC<{ f: number; x: number; y: number; h?: number; life?: number; seed?: number; glow?: number }> = ({ f, x, y, h = 70, life = 1, seed = 0, glow = 1 }) => {
  if (life <= 0.01) return null;
  const hh = h * life * (0.94 + 0.07 * Math.sin(f * 0.53 + seed) + 0.04 * Math.sin(f * 1.31 + seed));
  const w = h * 0.2 * (0.5 + 0.5 * life);
  const lean = h * life * (0.07 * Math.sin(f * 0.19 + seed) + 0.03 * Math.sin(f * 0.71 + seed));
  const body = (kw: number, kh: number) => `M0 0 C${-w * kw * 1.2} ${-hh * 0.1 * kh} ${-w * kw} ${-hh * 0.42 * kh} ${lean} ${-hh * kh} C${w * kw} ${-hh * 0.42 * kh} ${w * kw * 1.2} ${-hh * 0.1 * kh} 0 0Z`;
  const id = `fl${Math.round(x)}_${Math.round(y)}_${seed}`;
  return (
    <>
      <Glow f={f} x={x} y={y - h * 0.5 * life} r={h * 4.4 * (0.3 + 0.7 * life)} k={0.5 * life * glow} seed={seed} />
      <svg width={1} height={1} style={{ position: "absolute", left: x, top: y, overflow: "visible" }}>
        <defs>
          <linearGradient id={id} x1="0" y1="1" x2="0" y2="0">
            <stop offset="0" stopColor="#4c62b0" stopOpacity=".7" /><stop offset=".2" stopColor="#E2863B" /><stop offset=".62" stopColor="#ffd98a" /><stop offset="1" stopColor="#ff9a3c" stopOpacity=".7" />
          </linearGradient>
        </defs>
        <path d={body(1, 1)} fill={`url(#${id})`} />
        <path d={body(0.48, 0.66)} fill="#fff4d6" opacity={0.92} />
      </svg>
    </>
  );
};

/** Thread of smoke after a flame has gone out at frame `t0`. */
export const SmokeThread: React.FC<{ f: number; t0: number; x: number; y: number; len?: number; seed?: number }> = ({ f, t0, x, y, len = 260, seed = 0 }) => {
  const a = f - t0;
  if (a <= 0) return null;
  const n = 40, up = len * prog(a, 0, 46, EASE_OUT);
  const pts = Array.from({ length: n }, (_, i) => {
    const u = i / (n - 1);
    return `${(Math.sin(u * 7 - a * 0.07 + seed) * 26 * u * u + Math.sin(u * 3.1 - a * 0.031 + seed) * 20 * u).toFixed(1)},${(-u * up).toFixed(1)}`;
  });
  const o = fade(a, 0, 6) * (1 - 0.85 * prog(a, 40, 170));
  return (
    <svg width={1} height={1} style={{ position: "absolute", left: x, top: y, overflow: "visible", opacity: o }}>
      <defs><linearGradient id={`sm${x}_${seed}`} gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2={-Math.max(1, up)}><stop offset="0" stopColor="#c9cbd2" stopOpacity=".75" /><stop offset="1" stopColor="#c9cbd2" stopOpacity="0" /></linearGradient></defs>
      <polyline points={pts.join(" ")} fill="none" stroke={`url(#sm${x}_${seed})`} strokeWidth={5} strokeLinejoin="round" style={{ filter: "blur(2px)" }} />
      <circle r={5} cx={0} cy={0} fill={C.ember} opacity={1 - prog(a, 0, 50)} />
    </svg>
  );
};

/** Quiet line that says what a picture is. */
export const Credit: React.FC<{ text: string; o?: number; right?: boolean; y?: number }> = ({ text, o = 1, right, y = SAFE_Y }) => (
  <div style={{ position: "absolute", [right ? "right" : "left"]: SAFE_X, bottom: y, fontFamily: SANS, fontWeight: 500, fontSize: 30, color: "#CFC7B2", opacity: o, textShadow: SHADOW }}>{text}</div>
);

/** A word lights ember-hot as it is spoken, then cools to parchment. */
export const Coal: React.FC<{ f: number; at: number; children: React.ReactNode; to?: string; ember?: string; cool?: number; style?: React.CSSProperties }> = ({ f, at, children, to = C.parchment, ember = "#FFB45E", cool = 26, style }) => {
  const heat = 1 - prog(f, at + 4, at + cool);
  const o = prog(f, at - 1, at + 5, EASE_OUT);
  return (
    <span style={{ opacity: o, color: lerpColor(to, ember, heat), textShadow: heat > 0.02 ? `${SHADOW}, 0 0 ${18 + 16 * heat}px rgba(226,134,59,${0.75 * heat})` : SHADOW, ...style }}>{children}</span>
  );
};

/**
 * Words over a 3D picture, spoken word by spoken word, in silence. `text` must have exactly one token per spoken word;
 * "|" starts a new line. `quiet` = number of leading words that are ours and not the quotation.
 */
export const Spoken: React.FC<{
  f: number; row: Row; text: string; size?: number; x?: number; y?: number; w?: number; quiet?: number; name: string; detail: string; side: string; fadeList?: string[]; scrim?: number; reach?: number; soft?: [number, number];
}> = ({ f, row, text, size = 84, x = SAFE_X, y = 230, w = 904, quiet = 0, name, detail, side, fadeList = [], scrim = 0.86, reach = 1, soft }) => {
  const spoken = rowWords(row);
  const lines = text.split("|").map((l) => l.trim().split(/\s+/));
  const count = lines.reduce((n, l) => n + l.length, 0);
  if (count !== spoken.length) throw new Error(`${row.id}: ${count} words on screen, ${spoken.length} spoken`);
  let i = -1;
  const p = prog(f, 0, 16, EASE_OUT);
  const drift = f * -0.045;
  return (
    <AbsoluteFill>
      {/* soft = [flat until, gone at] in % of the width, eased: on pale fog the straight steps below show as a curtain edge */}
      <AbsoluteFill style={{ background: soft ? `linear-gradient(90deg, ${Array.from({ length: 17 }, (_, i) => { const t = i / 16; return `rgba(16,19,25,${(scrim * (1 - t * t * (3 - 2 * t))).toFixed(3)}) ${(soft[0] + (soft[1] - soft[0]) * t).toFixed(1)}%`; }).join(", ")})` : `linear-gradient(90deg, rgba(10,12,18,${scrim}), rgba(10,12,18,${scrim * 0.8}) ${34 * reach}%, rgba(10,12,18,${scrim * 0.28}) ${54 * reach}%, rgba(10,12,18,0) ${66 * reach}%)` }} />
      <div style={{ position: "absolute", left: x, top: y, width: w, transform: `translateY(${drift}px)` }}>
        <div style={{ display: "flex", alignItems: "center", gap: 20, opacity: fade(f, 0, 7), marginBottom: 34 }}>
          <div style={{ width: 10, height: 78 * p, borderRadius: 5, background: side }} />
          <div>
            <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 40, lineHeight: 1.15, color: C.parchment, textShadow: SHADOW, whiteSpace: "nowrap" }}>{name}</div>
            <div style={{ fontFamily: SANS, fontWeight: 500, fontSize: 31, lineHeight: 1.3, color: "#CFC7B2", textShadow: SHADOW, whiteSpace: "nowrap" }}>{detail}</div>
          </div>
        </div>
        {lines.map((l, k) => (
          <div key={k} style={{ fontFamily: SERIF, fontWeight: 700, fontSize: size, lineHeight: 1.17, letterSpacing: -0.5, whiteSpace: "nowrap" }}>
            {l.map((word) => {
              i++;
              const s = spoken[i];
              const q = i < quiet;
              const gone = fadeList.includes(word.replace(/[^a-z]/gi, "").toLowerCase()) ? 0.62 * prog(f, s.f1 + 10, s.f1 + 40) : 0;
              return (
                <React.Fragment key={i}>
                  <Coal f={f} at={s.f0} to={q ? "#CFC7B2" : C.parchment} style={{ display: "inline-block", fontStyle: q ? "italic" : undefined, fontWeight: q ? 400 : 700 }}>
                    <span style={{ opacity: 1 - gone }}>{word}</span>
                  </Coal>{" "}
                </React.Fragment>
              );
            })}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/** Old picture that comes out of the dark: soft edges, no frame. */
export const Emerging: React.FC<{ src: string; x: number; y: number; w: number; h: number; o?: number; mask?: string; scale?: number; origin?: string }> = ({ src, x, y, w, h, o = 1, mask, scale = 1, origin = "50% 50%" }) => (
  <Img src={art(src)} style={{ position: "absolute", left: x, top: y, width: w, height: h, opacity: o, transform: `scale(${scale})`, transformOrigin: origin, WebkitMaskImage: mask, maskImage: mask }} />
);
