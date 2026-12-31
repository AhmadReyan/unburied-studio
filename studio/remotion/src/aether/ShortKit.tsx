// Shared pieces of the vertical shorts cut from LF05 (ep13 and later). A short is a list of sound segments (film frames) and a list of pictures.
import React from "react";
import { AbsoluteFill, OffthreadVideo, Sequence, staticFile } from "remotion";
import { SHADOW } from "./look";
import { ROWS } from "./rows";
import { Crop, SH, SW, Small, T } from "./Short1";
import { C, EASE_OUT, SANS, mix, prog, rowWords } from "./types";

export const row = (id: string) => ROWS.find((r) => r.id === id)!;
export type Seg = [number, number];                                        // film frames, the same list as SEG in build_audio.py
export type Cap = { t: string; f0: number; f1: number; hot: boolean };
const bare = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
/** One or two words on the word, in the time of the short. */
export const makeCaps = (ids: string[], seg: Seg[], hot: string[]): Cap[] => {
  const H = new Set(hot); let p = 0;
  const parts = seg.map(([a, z]) => { const o = p - a; p += z - a; return { a, z, o }; });
  const ws = parts.flatMap(({ a, z, o }, si) => ids.flatMap((id) => rowWords(row(id)).map((w) => ({ w: w.w, f0: w.f0 + row(id).start_frame, f1: w.f1 + row(id).start_frame, id: `${si}${id}` }))).filter((w) => w.f0 >= a && w.f0 < z).map((w) => ({ ...w, f0: w.f0 + o, f1: w.f1 + o })));
  const out: Cap[] = [];
  for (let i = 0; i < ws.length; i++) {
    const a = ws[i], b = ws[i + 1], two = !!b && b.id === a.id && !/[.,?]$/.test(a.w) && b.f0 - a.f1 < 6 && (a.w + b.w).length <= 12;
    out.push({ t: two ? `${a.w} ${b.w}` : a.w, f0: a.f0, f1: (two ? b : a).f1, hot: H.has(bare(a.w)) || (two && H.has(bare(b.w))) });
    if (two) i++;
  }
  return out.map((c, i) => ({ ...c, f1: Math.min(c.f1 + 9, out[i + 1]?.f0 ?? 1e9) }));
};
export const Captions: React.FC<{ F: number; caps: Cap[]; quiet?: Seg[]; y?: number }> = ({ F, caps, quiet = [], y = 1130 }) => {
  const c = caps.find((q) => F >= q.f0 && F < q.f1);
  if (!c || quiet.some(([a, z]) => F >= a && F < z)) return null;
  return <div style={{ position: "absolute", left: 90, width: 900, top: y, height: 140, display: "flex", justifyContent: "center", alignItems: "center", fontFamily: "'Montserrat', 'Arial Black', 'Segoe UI', sans-serif", fontWeight: 900, fontSize: c.hot ? 84 : 76, lineHeight: 1.05, textAlign: "center", textTransform: "uppercase", whiteSpace: "nowrap", color: c.hot ? "#FFE27A" : "#FFFFFF", WebkitTextStroke: "10px #09090c", paintOrder: "stroke fill", textShadow: "0 8px 24px rgba(0,0,0,.82)", transform: `scale(${c.hot ? mix(0.88, 1, prog(F, c.f0 - 1, c.f0 + 4, EASE_OUT)) : 1})` }}>{c.t.replace(/[,.]+$/, "")}</div>;
};
export const TallClip: React.FC<{ src: string }> = ({ src }) => <OffthreadVideo src={staticFile(src)} muted style={{ width: SW, height: SH }} />;
/** The question of the short, in the picture from the first frame. */
export const Hook: React.FC<{ F: number; end: number; size?: number; children: React.ReactNode }> = ({ F, end, size = 104, children }) => {
  const o = 1 - prog(F, end - 12, end);
  return o <= 0 ? null : (
    <AbsoluteFill style={{ opacity: o }}>
      <div style={{ position: "absolute", inset: 0, height: 800, background: "linear-gradient(to bottom, rgba(5,6,7,.84), rgba(5,6,7,.64) 55%, rgba(5,6,7,0))" }} />
      <T y={236} size={size} scale={mix(1.06, 1, prog(F, 0, 10, EASE_OUT))}>{children}</T>
    </AbsoluteFill>
  );
};
/** Name and number at the top of the picture, on a soft dark ground. */
export const TopTag: React.FC<{ o: number; title: string; sub?: string; size?: number }> = ({ o, title, sub, size = 92 }) => o <= 0 ? null : (
  <AbsoluteFill style={{ opacity: o }}>
    <div style={{ position: "absolute", inset: 0, height: 640, background: "linear-gradient(to bottom, rgba(5,6,7,.78), rgba(5,6,7,.55) 60%, rgba(5,6,7,0))" }} />
    <T y={236} size={size}>{title}</T>{sub ? <Small y={236 + size * 1.25} size={42} color={C.bone} w={940}>{sub}</Small> : null}
  </AbsoluteFill>
);
/** The quiet label under the caption: staged scene, source. */
export const Foot: React.FC<{ o?: number; children: React.ReactNode }> = ({ o = 1, children }) => <div style={{ position: "absolute", left: 120, width: 780, top: 1316, textAlign: "center", fontFamily: SANS, fontWeight: 500, fontSize: 32, lineHeight: 1.25, letterSpacing: "0.03em", color: C.bone, opacity: 0.85 * o, textShadow: SHADOW }}>{children}</div>;
export const EndCard: React.FC<{ F: number; a: number; children: React.ReactNode; dim?: string }> = ({ F, a, children, dim }) => {
  const k = prog(F, a, a + 14);
  return k <= 0 ? null : (
    <AbsoluteFill>
      <AbsoluteFill style={{ opacity: k, background: dim ?? "linear-gradient(to bottom, rgba(5,6,7,.9) 0%, rgba(5,6,7,.55) 30%, rgba(5,6,7,.12) 45%, rgba(5,6,7,.5) 56%, rgba(5,6,7,.88) 70%)" }} />
      <T y={236} size={92} o={k}>{children}</T>
      <T y={1096} size={66} o={prog(F, a + 10, a + 20)}>Watch the full film</T>
      <Small y={1200} size={46} color={C.bone} o={prog(F, a + 16, a + 28)}>7 minutes, free, on YouTube</Small>
      <Small y={1290} size={54} color={C.amber} o={prog(F, a + 22, a + 34)}>UNBURIED</Small>
    </AbsoluteFill>
  );
};
/** One picture of a short: name, start and length in the short, first frame of the clip that is used, and the crop keys if it is a clip of the film (no keys = a tall render). */
export type Pic = { id: string; a: number; n: number; from?: number; keys?: [number, number][] };
export const Pictures: React.FC<{ F: number; dir: string; pics: Pic[] }> = ({ F, dir, pics }) => {
  const p = pics.find((q) => F >= q.a && F < q.a + q.n); if (!p) return null;
  const s = p.a - (p.from ?? 0);
  return <Sequence key={`${p.id}${p.a}`} from={s} durationInFrames={p.n + (p.from ?? 0)}>{p.keys ? <Crop id={p.id} f={F - s} keys={p.keys} /> : <TallClip src={`aether/${dir}/${p.id}.mp4`} />}</Sequence>;
};
