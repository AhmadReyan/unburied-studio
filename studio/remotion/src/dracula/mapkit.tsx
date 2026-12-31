// Map toolkit for LF04 (owner: maps agent): tilted relief stage, camera, paths, figures. Adapted from constantinople/maps.tsx.
import React, { useLayoutEffect, useRef } from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { C as PAL, EASE_OUT, H, mix, SANS, SERIF, W } from "./types";
import { LL, MAPS, MapName } from "./mapdata";

const C = { ...PAL, cream: PAL.parchment, ink: "#1D1A16" } as const;
export type Ctx = CanvasRenderingContext2D;
export type XY = [number, number];
export interface Pt { x: number; y: number; s: number }
/** lon, lat, optional height in map pixels */
export type Proj = (lon: number, lat: number, h?: number) => Pt;
export type ProjXY = (x: number, y: number, h?: number) => Pt;

export const asset = (n: string) => staticFile(`dracula/maps/${n}`);
export const TAU = Math.PI * 2;
export const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));

// ------------------------------------------------------------------ camera

/** [frame, lon, lat, zoom (screen px per map px), tilt deg, turn deg] */
export type Key = [number, number, number, number, number, number];
export interface Cam { x: number; y: number; z: number; tilt: number; rot: number }
export const PERSP = 2600;
export const CY = 560;

export const toMap = (m: MapName, lon: number, lat: number): XY => {
  const d = MAPS[m];
  const n = 256 * 2 ** d.zoom;
  return [((lon + 180) / 360) * n - d.x0, ((1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2) * n - d.y0];
};

/** Monotone cubic through the keys: smooth, no overshoot. */
export const pchip = (xs: number[], ys: number[], x: number): number => {
  const n = xs.length;
  if (n === 1 || x <= xs[0]) return ys[0];
  if (x >= xs[n - 1]) return ys[n - 1];
  const d = xs.slice(1).map((v, i) => (ys[i + 1] - ys[i]) / (v - xs[i]));
  const m = ys.map((_, i) => {
    if (i === 0) return d[0] * 0.5;
    if (i === n - 1) return d[n - 2] * 0.5;
    return d[i - 1] * d[i] <= 0 ? 0 : (2 * d[i - 1] * d[i]) / (d[i - 1] + d[i]);
  });
  let i = 0;
  while (x > xs[i + 1]) i++;
  const h = xs[i + 1] - xs[i];
  const t = (x - xs[i]) / h;
  const t2 = t * t;
  const t3 = t2 * t;
  return ys[i] * (2 * t3 - 3 * t2 + 1) + m[i] * h * (t3 - 2 * t2 + t) + ys[i + 1] * (3 * t2 - 2 * t3) + m[i + 1] * h * (t3 - t2);
};

/** Camera at frame f. A constant slow drift is added so no frame ever stands still. */
export const camera = (m: MapName, keys: Key[], f: number): Cam => {
  const fs = keys.map((k) => k[0]);
  const pts = keys.map((k) => toMap(m, k[1], k[2]));
  const v = (ys: number[]) => pchip(fs, ys, f);
  const z = Math.exp(v(keys.map((k) => Math.log(k[3])))) * (1 + f * 0.00011);
  return {
    x: v(pts.map((p) => p[0])) + (Math.sin(f / 80) * 16) / z,
    y: v(pts.map((p) => p[1])) + (Math.cos(f / 105) * 9 - 9) / z,
    z,
    tilt: v(keys.map((k) => k[4])),
    rot: v(keys.map((k) => k[5])) + Math.sin(f / 140) * 0.25,
  };
};

export const makeProj = (c: Cam): ProjXY => {
  const T = (c.tilt * Math.PI) / 180;
  const R = (c.rot * Math.PI) / 180;
  const [cT, sT, cR, sR] = [Math.cos(T), Math.sin(T), Math.cos(R), Math.sin(R)];
  return (x, y, h = 0) => {
    const dx = (x - c.x) * c.z;
    const dy = (y - c.y) * c.z;
    const rx = dx * cR - dy * sR;
    const ry = dx * sR + dy * cR;
    const w = Math.max(0.08, 1 - (ry * sT + h * c.z * cT) / PERSP);
    return { x: W / 2 + rx / w, y: CY + (ry * cT - h * c.z * sT) / w, s: c.z / w };
  };
};

export const cssMatrix = (c: Cam): string => {
  const T = (c.tilt * Math.PI) / 180;
  const R = (c.rot * Math.PI) / 180;
  const [cT, sT, cR, sR] = [Math.cos(T), Math.sin(T), Math.cos(R) * c.z, Math.sin(R) * c.z];
  // rx = cR x - sR y + tx ; ry = sR x + cR y + ty ; w = 1 - ry sT / P ; X = W/2 w + rx ; Y = CY w + ry cT
  const tx = -(cR * c.x - sR * c.y);
  const ty = -(sR * c.x + cR * c.y);
  const k = -sT / PERSP;
  const wx = sR * k, wy = cR * k, w1 = 1 + ty * k;
  const a = [
    cR + (W / 2) * wx, sR * cT + CY * wx, 0, wx,
    -sR + (W / 2) * wy, cR * cT + CY * wy, 0, wy,
    0, 0, 1, 0,
    tx + (W / 2) * w1, ty * cT + CY * w1, 0, w1,
  ];
  return `matrix3d(${a.map((v) => v.toFixed(10)).join(",")})`;
};

// ------------------------------------------------------------------ stage

export interface StageProps {
  map: MapName;
  keys: Key[];
  f: number;
  draw: (ctx: Ctx, P: Proj, Q: ProjXY, cam: Cam) => void;
  /** dusk 0..1 */
  night?: number;
  plane?: React.ReactNode;
  children?: React.ReactNode;
  seed?: number;
}

export const FILL: React.CSSProperties = { position: "absolute", left: 0, top: 0 };

export const Stage: React.FC<StageProps> = ({ map, keys, f, draw, night = 0, plane, children, seed = 0 }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const m = MAPS[map];
  const cam = camera(map, keys, f);
  const zRef = Math.exp(keys.reduce((s, k) => s + Math.log(k[3]), 0) / keys.length);
  useLayoutEffect(() => {
    const ctx = ref.current?.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = 1;
    ctx.clearRect(0, 0, W, H);
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    const Q = makeProj(cam);
    draw(ctx, (lon, lat, h) => { const p = toMap(map, lon, lat); return Q(p[0], p[1], h); }, Q, cam);
  });
  const size: React.CSSProperties = { ...FILL, width: m.w, height: m.h, maxWidth: "none" };
  const t1 = 560 / zRef;
  const t2 = 830 / zRef;
  const cl = 1900 / zRef;
  const ff = f + seed * 100;
  return (
    <AbsoluteFill style={{ backgroundColor: "#14303f", overflow: "hidden" }}>
      <div style={{ ...FILL, width: m.w, height: m.h, transformOrigin: "0 0", transform: cssMatrix(cam) }}>
        <Img src={asset(`${map}_sea.jpg`)} style={size} />
        <div style={{ ...size, backgroundImage: `url(${asset("ripple1.webp")})`, backgroundSize: `${t1}px ${t1}px`, opacity: 0.5,
          backgroundPosition: `${(ff * 0.34) / zRef}px ${(ff * 0.16) / zRef}px` }} />
        <div style={{ ...size, backgroundImage: `url(${asset("ripple2.webp")})`, backgroundSize: `${t2}px ${t2}px`, opacity: 0.42,
          backgroundPosition: `${(-ff * 0.27) / zRef}px ${(ff * 0.25) / zRef}px` }} />
        <Img src={asset(`${map}_land.webp`)} style={size} />
        {plane}
        <div style={{ ...size, backgroundImage: `url(${asset("clouds.webp")})`, backgroundSize: `${cl}px ${cl}px`, opacity: 0.62,
          backgroundPosition: `${(ff * 0.95) / zRef}px ${(ff * 0.3) / zRef}px` }} />
      </div>
      {/* preload the tiles: CSS backgrounds alone do not block the frame */}
      <Img src={asset("ripple1.webp")} style={{ ...FILL, width: 1, height: 1, opacity: 0.01 }} />
      <Img src={asset("ripple2.webp")} style={{ ...FILL, width: 1, height: 1, opacity: 0.01 }} />
      <Img src={asset("clouds.webp")} style={{ ...FILL, width: 1, height: 1, opacity: 0.01 }} />
      {night > 0 ? <AbsoluteFill style={{ background: "linear-gradient(#0b1026, #141430 60%, #1b1424)", opacity: night }} /> : null}
      <AbsoluteFill style={{ background: "linear-gradient(rgba(214,206,186,.30), rgba(214,206,186,0) 30%)", opacity: 1 - night }} />
      <Img src={asset("paper.jpg")} style={{ ...FILL, width: W, height: H, mixBlendMode: "soft-light", opacity: 0.55 }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 74% 78% at 50% 50%, rgba(12,8,5,0) 52%, rgba(12,8,5,.62) 100%)" }} />
      <canvas ref={ref} width={W} height={H} style={{ ...FILL, width: W, height: H }} />
      {children}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ drawing helpers

/** Text with a soft dark halo so it reads on any ground. */
export const text = (
  ctx: Ctx, s: string, x: number, y: number, size: number,
  o: { a?: number; color?: string; font?: "serif" | "sans"; weight?: number; align?: CanvasTextAlign; italic?: boolean; track?: number; halo?: string } = {},
) => {
  const a = o.a ?? 1;
  if (a <= 0.004) return;
  ctx.save();
  ctx.globalAlpha = a;
  ctx.font = `${o.italic ? "italic " : ""}${o.weight ?? 600} ${size}px ${o.font === "sans" ? SANS : SERIF}`;
  ctx.textAlign = o.align ?? "left";
  ctx.textBaseline = "alphabetic";
  (ctx as unknown as { letterSpacing: string }).letterSpacing = `${o.track ?? 0}px`;
  ctx.shadowColor = o.halo ?? "rgba(12,8,5,.9)";
  ctx.shadowBlur = size * 0.32;
  ctx.lineWidth = size * 0.13;
  ctx.strokeStyle = o.halo ?? "rgba(18,12,8,.62)";
  ctx.strokeText(s, x, y);
  ctx.shadowBlur = 0;
  ctx.fillStyle = o.color ?? C.cream;
  ctx.fillText(s, x, y);
  ctx.restore();
};

/** Place name: pin, short leader and name; grows in over 14 frames from `t` 0..1. */
export const place = (
  ctx: Ctx, p: Pt, name: string, t: number,
  o: { dx?: number; dy?: number; size?: number; color?: string; sub?: string; pin?: string; align?: CanvasTextAlign; subColor?: string } = {},
) => {
  if (t <= 0.004) return;
  const dx = o.dx ?? 46, dy = o.dy ?? -54, size = o.size ?? 46;
  ctx.save();
  ctx.globalAlpha = t;
  ctx.strokeStyle = "rgba(18,12,8,.6)";
  ctx.lineWidth = 6;
  const ex = p.x + dx * EASE_OUT(t), ey = p.y + dy * EASE_OUT(t);
  for (const [w, col] of [[6, "rgba(18,12,8,.55)"], [2.5, C.cream]] as const) {
    ctx.lineWidth = w; ctx.strokeStyle = col;
    ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(ex, ey); ctx.stroke();
  }
  ctx.beginPath(); ctx.arc(p.x, p.y, 8 * (1 + 0.8 * (1 - t)), 0, TAU);
  ctx.fillStyle = o.pin ?? C.gold; ctx.fill();
  ctx.lineWidth = 3; ctx.strokeStyle = C.ink; ctx.stroke();
  ctx.restore();
  const al = o.align ?? (dx < 0 ? "right" : "left");
  const tx = ex + (al === "right" ? -12 : al === "left" ? 12 : 0);
  text(ctx, name, tx, ey + size * 0.3, size, { a: t, color: o.color, align: al });
  if (o.sub) text(ctx, o.sub, tx, ey + size * 0.3 + 42, 31, { a: t, font: "sans", align: al, color: o.subColor ?? "#F3E3BE" });
};

export const smooth = (pts: XY[], per = 14): XY[] => {
  const out: XY[] = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
    for (let k = 0; k < per; k++) {
      const t = k / per, t2 = t * t, t3 = t2 * t;
      out.push([0, 1].map((j) => 0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t3)) as XY);
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
};

/** Path in map pixels measured by length. */
export interface Path { p: XY[]; l: number[]; len: number }
export const mkPath = (m: MapName, ll: LL[], curve = true): Path => {
  const p = curve ? smooth(ll.map((q) => toMap(m, q[0], q[1]))) : ll.map((q) => toMap(m, q[0], q[1]));
  const l = [0];
  for (let i = 1; i < p.length; i++) l.push(l[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
  return { p, l, len: l[l.length - 1] };
};
/** Point at distance d (map px) with unit tangent. */
export const along = (P: Path, d: number): { x: number; y: number; tx: number; ty: number } => {
  const q = clamp(d, 0, P.len);
  let a = 0, b = P.l.length - 1;
  while (b - a > 1) { const k = (a + b) >> 1; if (P.l[k] <= q) a = k; else b = k; }
  const seg = Math.max(1e-6, P.l[b] - P.l[a]);
  const t = (q - P.l[a]) / seg;
  const tx = (P.p[b][0] - P.p[a][0]) / seg, ty = (P.p[b][1] - P.p[a][1]) / seg;
  const ex = d < 0 ? d : d > P.len ? d - P.len : 0;
  return { x: mix(P.p[a][0], P.p[b][0], t) + tx * ex, y: mix(P.p[a][1], P.p[b][1], t) + ty * ex, tx, ty };
};

/** Stroke part of a path (0..1 of its length). */
export const strokePath = (
  ctx: Ctx, Q: ProjXY, P: Path, a: number, b: number, color: string, width: number,
  o: { dash?: number[]; off?: number; alpha?: number; glow?: string } = {},
) => {
  if (b <= a || (o.alpha ?? 1) <= 0.004) return;
  const n = Math.max(2, Math.ceil((b - a) * 160));
  ctx.save();
  ctx.globalAlpha = o.alpha ?? 1;
  if (o.glow) { ctx.shadowColor = o.glow; ctx.shadowBlur = 18; }
  ctx.strokeStyle = color; ctx.lineWidth = width;
  if (o.dash) { ctx.setLineDash(o.dash); ctx.lineDashOffset = o.off ?? 0; }
  ctx.beginPath();
  for (let i = 0; i <= n; i++) {
    const q = along(P, mix(a, b, i / n) * P.len), s = Q(q.x, q.y);
    if (i) ctx.lineTo(s.x, s.y); else ctx.moveTo(s.x, s.y);
  }
  ctx.stroke();
  ctx.restore();
};

export const road = (ctx: Ctx, Q: ProjXY, P: Path, t: number, w = 9, alpha = 1) => {
  strokePath(ctx, Q, P, 0, t, "rgba(46,30,18,.55)", w + 5, { alpha });
  strokePath(ctx, Q, P, 0, t, "#D9BE8C", w, { alpha });
  strokePath(ctx, Q, P, 0, t, "rgba(120,86,50,.55)", Math.max(1.4, w * 0.16), { alpha });
};

export const shadow = (ctx: Ctx, rx: number, ry: number, a = 0.42) => {
  ctx.fillStyle = `rgba(16,10,6,${a})`;
  ctx.beginPath(); ctx.ellipse(rx * 0.35, 0, rx, ry, 0, 0, TAU); ctx.fill();
};

export type Look = { coat: string; trim: string; hat: "helm" | "turban" | "cap" | "none"; tool?: "spear" | "goad" | "axe" | "pack" | "none" };
/** Small walking or standing person, about 30 units tall at s = 1, feet at (x, y). */
export const man = (ctx: Ctx, x: number, y: number, s: number, f: number, phase: number, moving: number, face: number, k: Look, alpha = 1) => {
  if (alpha <= 0.01) return;
  ctx.save();
  ctx.translate(x, y);
  ctx.globalAlpha = alpha;
  ctx.scale(s, s);
  shadow(ctx, 7.5, 2.6);
  ctx.scale(face < 0 ? -1 : 1, 1);
  const st = Math.sin(f * 0.34 + phase) * 4.2 * moving;
  const bob = Math.abs(Math.cos(f * 0.34 + phase)) * 1.3 * moving + Math.sin(f * 0.07 + phase) * 0.3;
  ctx.strokeStyle = "#2A1C12"; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(-0.8, -9 - bob); ctx.lineTo(-1.6 - st, -0.4); ctx.moveTo(0.8, -9 - bob); ctx.lineTo(1.6 + st, -0.4); ctx.stroke();
  if (k.tool === "spear") {
    ctx.strokeStyle = "#3A2817"; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(6.4, -1); ctx.lineTo(7.4, -39 - bob); ctx.stroke();
    ctx.fillStyle = "#E3E6E4"; ctx.beginPath(); ctx.moveTo(5.8, -38 - bob); ctx.lineTo(7.5, -45 - bob); ctx.lineTo(9.2, -38 - bob); ctx.fill();
  }
  if (k.tool === "goad") { ctx.strokeStyle = "#3A2817"; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(4, -14 - bob); ctx.lineTo(16, -23 - bob); ctx.stroke(); }
  if (k.tool === "pack") { ctx.fillStyle = "#6E4B2A"; ctx.strokeStyle = "#1D130C"; ctx.lineWidth = 1; ctx.beginPath(); ctx.ellipse(-5.6, -17 - bob, 4, 5.6, 0.2, 0, TAU); ctx.fill(); ctx.stroke(); }
  // body: coat flaring to the knee
  ctx.fillStyle = k.coat; ctx.strokeStyle = "#160F0A"; ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.moveTo(-3.6, -22 - bob); ctx.quadraticCurveTo(-6, -13 - bob, -5.2, -6 - bob); ctx.lineTo(5.2, -6 - bob);
  ctx.quadraticCurveTo(6, -13 - bob, 3.6, -22 - bob); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "rgba(255,240,210,.24)"; ctx.fillRect(-4.4, -20 - bob, 2.4, 13);
  ctx.fillStyle = k.trim; ctx.fillRect(-4.9, -14 - bob, 9.8, 2);
  ctx.strokeStyle = k.coat; ctx.lineWidth = 2.8; ctx.beginPath(); ctx.moveTo(2.6, -19.5 - bob);
  if (k.tool === "axe") {
    const sw = Math.sin(f * 0.3 + phase);
    ctx.lineTo(8, -17 - 6 * sw - bob); ctx.stroke();
    ctx.strokeStyle = "#3A2817"; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(8, -17 - 6 * sw - bob); ctx.lineTo(14, -20 - 12 * sw - bob); ctx.stroke();
    ctx.fillStyle = "#C9CFD0"; ctx.beginPath(); ctx.arc(14, -20 - 12 * sw - bob, 2.6, 0, TAU); ctx.fill();
  } else { ctx.lineTo(6 - st * 0.35, -13 - bob); ctx.stroke(); }
  ctx.fillStyle = "#D6A57C"; ctx.strokeStyle = "#160F0A"; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.arc(0.4, -25.5 - bob, 3.5, 0, TAU); ctx.fill(); ctx.stroke();
  if (k.hat === "helm") {
    ctx.fillStyle = "#C5CCD0"; ctx.beginPath(); ctx.moveTo(-4.2, -25.8 - bob); ctx.quadraticCurveTo(-3.6, -31 - bob, 0.3, -32.4 - bob); ctx.quadraticCurveTo(4.4, -31 - bob, 5, -25.8 - bob); ctx.closePath(); ctx.fill(); ctx.stroke();
  } else if (k.hat === "turban") {
    ctx.fillStyle = "#F3EBD8"; ctx.beginPath(); ctx.ellipse(0.3, -28.6 - bob, 4.8, 3, 0, 0, TAU); ctx.fill(); ctx.stroke();
    ctx.fillStyle = k.trim; ctx.beginPath(); ctx.arc(0.3, -31 - bob, 1.7, 0, TAU); ctx.fill();
  } else if (k.hat === "cap") {
    ctx.fillStyle = "#5A3A22"; ctx.beginPath(); ctx.ellipse(0.2, -27.8 - bob, 4.8, 2.4, -0.1, Math.PI, TAU); ctx.lineTo(6, -27.3 - bob); ctx.closePath(); ctx.fill(); ctx.stroke();
  }
  ctx.restore();
};
export const galley = (ctx: Ctx, x: number, y: number, s: number, f: number, face: number, o: { flag?: string; oars?: number; sail?: number; wake?: number; alpha?: number; land?: boolean } = {}) => {
  ctx.save(); ctx.translate(x, y); ctx.scale(s * (face < 0 ? -1 : 1), s); ctx.globalAlpha = o.alpha ?? 1;
  if (!o.land) ctx.rotate(Math.sin(f * 0.06 + x * 0.01) * 0.02);
  if (o.land) shadow(ctx, 28, 4, 0.45);
  if (o.wake) {
    ctx.strokeStyle = `rgba(236,244,238,${0.6 * o.wake})`; ctx.lineWidth = 1.6;
    for (const k of [0, 1, 2]) { const u = ((f * 0.02 + k / 3) % 1); ctx.globalAlpha = (o.alpha ?? 1) * (1 - u); ctx.beginPath(); ctx.moveTo(-26 - u * 46, -1 - u * 5); ctx.quadraticCurveTo(-20 - u * 40, 2, -26 - u * 46, 4 + u * 6); ctx.stroke(); }
    ctx.globalAlpha = o.alpha ?? 1;
    ctx.beginPath(); ctx.moveTo(33, 1); ctx.quadraticCurveTo(20, 5.5, 0, 5); ctx.stroke();
  }
  if (o.sail) {
    ctx.strokeStyle = "#2B1B10"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(2, -6); ctx.lineTo(2, -38); ctx.stroke();
    ctx.fillStyle = "#EFE0BD"; ctx.strokeStyle = "#3A2817"; ctx.lineWidth = 1.2;
    const b = Math.sin(f * 0.05) * 1.5;
    ctx.beginPath(); ctx.moveTo(-20, -11); ctx.lineTo(16, -44); ctx.quadraticCurveTo(20 + b, -22, 12, -9); ctx.quadraticCurveTo(-4, -7 + b, -20, -11); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "rgba(120,84,44,.2)"; ctx.beginPath(); ctx.moveTo(-20, -11); ctx.lineTo(16, -44); ctx.lineTo(3, -12); ctx.closePath(); ctx.fill();
  }
  ctx.fillStyle = "#6B4225"; ctx.strokeStyle = "#1D120A"; ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(-28, -14); ctx.quadraticCurveTo(-26, -4, -20, 1); ctx.lineTo(20, 1); ctx.quadraticCurveTo(27, -1, 37, -8); ctx.lineTo(22, -7); ctx.lineTo(-20, -7); ctx.quadraticCurveTo(-25, -9, -28, -14); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = C.gold; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(-20, -5); ctx.lineTo(24, -5); ctx.stroke();
  if (o.oars !== 0) {
    const k = Math.sin(f * 0.2) * 5 * (o.oars ?? 1);
    ctx.strokeStyle = "#D8B98A"; ctx.lineWidth = 1.2; ctx.beginPath();
    for (let i = -16; i <= 16; i += 4) { ctx.moveTo(i, -4); ctx.lineTo(i - 5 + k, 5); } ctx.stroke();
  }
  if (o.flag) {
    ctx.strokeStyle = "#2B1B10"; ctx.lineWidth = 1.3; ctx.beginPath(); ctx.moveTo(-26, -13); ctx.lineTo(-27, -30); ctx.stroke();
    const w = Math.sin(f * 0.17) * 2; ctx.fillStyle = o.flag; ctx.beginPath(); ctx.moveTo(-27, -30); ctx.quadraticCurveTo(-33, -31 + w, -40, -27 - w); ctx.lineTo(-27, -22); ctx.closePath(); ctx.fill();
  }
  ctx.restore();
};

export const ring = (ctx: Ctx, Q: ProjXY, x: number, y: number, r: number, color: string, a: number, w = 3, fill?: string) => {
  if (a <= 0.004) return;
  ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color; ctx.lineWidth = w; ctx.beginPath();
  for (let i = 0; i <= 48; i++) { const t = (i / 48) * TAU, p = Q(x + Math.cos(t) * r, y + Math.sin(t) * r); if (i) ctx.lineTo(p.x, p.y); else ctx.moveTo(p.x, p.y); }
  if (fill) { ctx.fillStyle = fill; ctx.fill(); } ctx.stroke(); ctx.restore();
};

export const loadPixels = (() => {
  const cache = new Map<string, Promise<ImageData>>();
  return (src: string) => {
    let p = cache.get(src);
    if (!p) {
      p = new Promise<ImageData>((res, rej) => {
        const im = new Image();
        im.onload = () => {
          const c = document.createElement("canvas"); c.width = im.naturalWidth; c.height = im.naturalHeight;
          const x = c.getContext("2d", { willReadFrequently: true }); if (!x) return rej(new Error("no 2d context"));
          x.drawImage(im, 0, 0); res(x.getImageData(0, 0, c.width, c.height));
        };
        im.onerror = () => rej(new Error(`cannot load ${src}`)); im.src = src;
      });
      cache.set(src, p);
    }
    return p;
  };
})();

