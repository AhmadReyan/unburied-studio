// Constantinople 1453: the nine map rows (owner: maps agent).
// Stack per frame: sea image -> moving ripples -> relief land (alpha) -> washes -> cloud shadows, all on one tilted plane (matrix3d),
// then one screen-space canvas (roads, walls, figures, ships, labels) that uses the same camera, then paper grain and vignette.
import React, { useLayoutEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender, Img, staticFile } from "remotion";
import { at, atEnd, C, EASE, EASE_IN_OUT, EASE_OUT, fade, H, mix, prog, rnd, Row, RowMap, RowProps, SANS, SERIF, W } from "./types";
import {
  CHAIN, FORTRESS, GALATA_WALL, HORN_SHORE, LAND_WALL, LIGHTS, LL, MAPS, MapName, MARMARA_SHORE, PLACES, ROAD_CITY, ROAD_EDIRNE,
  ROUTE_LONG, ROUTE_SHORT, SEA_LANE, SEARCH, WEST_IDEA,
} from "./mapdata";

type Ctx = CanvasRenderingContext2D;
type XY = [number, number];
interface Pt { x: number; y: number; s: number }
/** lon, lat, optional height in map pixels */
type Proj = (lon: number, lat: number, h?: number) => Pt;
type ProjXY = (x: number, y: number, h?: number) => Pt;

const asset = (n: string) => staticFile(`constantinople/maps/${n}`);
const TAU = Math.PI * 2;
const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));

// ------------------------------------------------------------------ camera

/** [frame, lon, lat, zoom (screen px per map px), tilt deg, turn deg] */
type Key = [number, number, number, number, number, number];
interface Cam { x: number; y: number; z: number; tilt: number; rot: number }
const PERSP = 2600;
const CY = 560;

export const toMap = (m: MapName, lon: number, lat: number): XY => {
  const d = MAPS[m];
  const n = 256 * 2 ** d.zoom;
  return [((lon + 180) / 360) * n - d.x0, ((1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2) * n - d.y0];
};

/** Monotone cubic through the keys: smooth, no overshoot. */
const pchip = (xs: number[], ys: number[], x: number): number => {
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
const camera = (m: MapName, keys: Key[], f: number): Cam => {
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

const makeProj = (c: Cam): ProjXY => {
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

const cssMatrix = (c: Cam): string => {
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

interface StageProps {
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

const FILL: React.CSSProperties = { position: "absolute", left: 0, top: 0 };

const Stage: React.FC<StageProps> = ({ map, keys, f, draw, night = 0, plane, children, seed = 0 }) => {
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
const text = (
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
const place = (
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

const smooth = (pts: XY[], per = 14): XY[] => {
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
interface Path { p: XY[]; l: number[]; len: number }
const mkPath = (m: MapName, ll: LL[], curve = true): Path => {
  const p = curve ? smooth(ll.map((q) => toMap(m, q[0], q[1]))) : ll.map((q) => toMap(m, q[0], q[1]));
  const l = [0];
  for (let i = 1; i < p.length; i++) l.push(l[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
  return { p, l, len: l[l.length - 1] };
};
/** Point at distance d (map px) with unit tangent. */
const along = (P: Path, d: number): { x: number; y: number; tx: number; ty: number } => {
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
const strokePath = (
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

const road = (ctx: Ctx, Q: ProjXY, P: Path, t: number, w = 9, alpha = 1) => {
  strokePath(ctx, Q, P, 0, t, "rgba(46,30,18,.55)", w + 5, { alpha });
  strokePath(ctx, Q, P, 0, t, "#D9BE8C", w, { alpha });
  strokePath(ctx, Q, P, 0, t, "rgba(120,86,50,.55)", Math.max(1.4, w * 0.16), { alpha });
};

const shadow = (ctx: Ctx, rx: number, ry: number, a = 0.42) => {
  ctx.fillStyle = `rgba(16,10,6,${a})`;
  ctx.beginPath(); ctx.ellipse(rx * 0.35, 0, rx, ry, 0, 0, TAU); ctx.fill();
};

type Look = { coat: string; trim: string; hat: "helm" | "turban" | "cap" | "none"; tool?: "spear" | "goad" | "axe" | "pack" | "none" };
/** Small walking or standing person, about 30 units tall at s = 1, feet at (x, y). */
const man = (ctx: Ctx, x: number, y: number, s: number, f: number, phase: number, moving: number, face: number, k: Look, alpha = 1) => {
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
const DEFENDER: Look = { coat: C.purple, trim: C.gold, hat: "helm", tool: "spear" };
const FOREIGNER: Look = { coat: "#D9D2C0", trim: C.red, hat: "helm", tool: "spear" };
const OTTOMAN: Look = { coat: C.red, trim: C.gold, hat: "turban", tool: "none" };
const ORBAN: Look = { coat: "#3F6B63", trim: "#C99A3C", hat: "cap", tool: "pack" };

const ox = (ctx: Ctx, x: number, y: number, s: number, f: number, phase: number, moving: number, face: number, tone: number) => {
  ctx.save(); ctx.translate(x, y); ctx.scale(s * (face < 0 ? -1 : 1), s);
  shadow(ctx, 13, 3.2);
  const st = Math.sin(f * 0.22 + phase) * 2.6 * moving, b = Math.cos(f * 0.44 + phase) * 0.5 * moving;
  const col = ["#8A5A34", "#A87447", "#6B432A", "#B9946A"][tone % 4];
  ctx.strokeStyle = "#2A1A10"; ctx.lineWidth = 2.6;
  ctx.beginPath(); for (const [lx, d] of [[-8, 1], [-5, -1], [5, -1], [8, 1]] as const) { ctx.moveTo(lx, -7); ctx.lineTo(lx + st * d, 0); } ctx.stroke();
  ctx.fillStyle = col; ctx.strokeStyle = "#1D120A"; ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.moveTo(-11, -13 + b); ctx.quadraticCurveTo(-3, -16 + b, 6, -17 + b); ctx.quadraticCurveTo(12, -16 + b, 11, -9 + b); ctx.quadraticCurveTo(0, -4 + b, -10, -6 + b); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.beginPath(); ctx.ellipse(14, -13 + b * 1.6, 4.4, 3, 0.5, 0, TAU); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = "#F0E6CF"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(14, -18 + b * 1.6, 3.4, 0.25 * Math.PI, 1.15 * Math.PI); ctx.stroke();
  ctx.fillStyle = "rgba(255,235,200,.22)"; ctx.beginPath(); ctx.ellipse(-1, -14 + b, 8, 1.6, -0.12, 0, TAU); ctx.fill();
  ctx.restore();
};

/** One low wagon bed; `ang` follows the road on screen. */
const wagon = (ctx: Ctx, x: number, y: number, s: number, ang: number, roll: number) => {
  ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(s, s);
  shadow(ctx, 14, 4, 0.4);
  ctx.fillStyle = "#B07C48"; ctx.strokeStyle = "#1D120A"; ctx.lineWidth = 1.3;
  ctx.beginPath(); ctx.moveTo(-13, -14); ctx.lineTo(13, -14); ctx.lineTo(13, -5); ctx.lineTo(-13, -5); ctx.closePath(); ctx.fill(); ctx.stroke();
  for (const wx of [-8, 8]) {
    ctx.fillStyle = "#6B4626"; ctx.beginPath(); ctx.arc(wx, -4, 4.6, 0, TAU); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = "#B58A55"; ctx.lineWidth = 1; ctx.beginPath();
    for (let k = 0; k < 3; k++) { const a = roll + (k * Math.PI) / 3; ctx.moveTo(wx - 3.6 * Math.cos(a), -4 - 3.6 * Math.sin(a)); ctx.lineTo(wx + 3.6 * Math.cos(a), -4 + 3.6 * Math.sin(a)); } ctx.stroke();
    ctx.strokeStyle = "#1D120A"; ctx.lineWidth = 1.3;
  }
  ctx.restore();
};

/** Oared galley, side view, bow to the right. 60 units long. */
const galley = (ctx: Ctx, x: number, y: number, s: number, f: number, face: number, o: { flag?: string; oars?: number; sail?: number; wake?: number; alpha?: number; land?: boolean } = {}) => {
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

/** Round tower drawn from its foot upward, r and h in screen px. */
const tower = (ctx: Ctx, p: Pt, r: number, h: number, col = "#D8C5A0", roof?: string) => {
  if (h < 0.6) return;
  const g = ctx.createLinearGradient(p.x - r, 0, p.x + r, 0);
  g.addColorStop(0, "#F1E2C2"); g.addColorStop(0.4, col); g.addColorStop(1, "#7A6245");
  ctx.fillStyle = "rgba(16,10,6,.38)"; ctx.beginPath(); ctx.ellipse(p.x + r * 0.9, p.y + r * 0.2, r * 1.5, r * 0.6, 0.15, 0, TAU); ctx.fill();
  ctx.fillStyle = g; ctx.strokeStyle = "rgba(29,18,10,.9)"; ctx.lineWidth = Math.max(0.8, r * 0.1);
  ctx.beginPath(); ctx.moveTo(p.x - r, p.y - h); ctx.lineTo(p.x - r, p.y); ctx.ellipse(p.x, p.y, r, r * 0.45, 0, Math.PI, 0, true); ctx.lineTo(p.x + r, p.y - h); ctx.closePath(); ctx.fill(); ctx.stroke();
  if (roof) { ctx.fillStyle = roof; ctx.beginPath(); ctx.moveTo(p.x - r * 1.12, p.y - h); ctx.lineTo(p.x, p.y - h - r * 2); ctx.lineTo(p.x + r * 1.12, p.y - h); ctx.ellipse(p.x, p.y - h, r * 1.12, r * 0.45, 0, 0, Math.PI); ctx.fill(); ctx.stroke(); }
  else {
    ctx.fillStyle = "#EFDFBD"; ctx.beginPath(); ctx.ellipse(p.x, p.y - h, r, r * 0.45, 0, 0, TAU); ctx.fill(); ctx.stroke();
    ctx.fillStyle = col; const n = 6; for (let i = 0; i < n; i++) { const a = Math.PI * (0.08 + (0.84 * i) / (n - 1)); ctx.fillRect(p.x + Math.cos(a) * r - r * 0.13, p.y - h + Math.sin(a) * r * 0.45 - r * 0.34, r * 0.26, r * 0.34); }
  }
};

/** Wall ribbon standing on a path, drawn from the back to the front. */
const wall = (ctx: Ctx, Q: ProjXY, P: Path, a: number, b: number, hgt: number, towers: number, o: { tr?: number; glow?: number; alpha?: number; col?: string } = {}) => {
  if (b <= a) return;
  const n = Math.max(1, Math.ceil((b - a) * Math.min(160, P.len / 8)));
  type It = { y: number; d: () => void };
  const its: It[] = [];
  for (let i = 0; i < n; i++) {
    const u = along(P, mix(a, b, i / n) * P.len), v = along(P, mix(a, b, (i + 1) / n) * P.len);
    const p = Q(u.x, u.y), q = Q(v.x, v.y);
    const hp = hgt * p.s, hq = hgt * q.s;
    const lit = clamp(0.5 - ((v.y - u.y) / Math.max(1, Math.hypot(v.x - u.x, v.y - u.y))) * 0.5);
    its.push({ y: (p.y + q.y) / 2, d: () => {
      ctx.fillStyle = `rgb(${mix(150, 226, lit)},${mix(124, 204, lit)},${mix(92, 162, lit)})`;
      ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.lineTo(q.x, q.y - hq); ctx.lineTo(p.x, p.y - hp); ctx.closePath(); ctx.fill();
      ctx.lineWidth = Math.max(1, 1.3 * p.s); ctx.strokeStyle = "rgba(29,18,10,.75)";
      ctx.beginPath(); ctx.moveTo(p.x, p.y - hp); ctx.lineTo(q.x, q.y - hq); ctx.stroke();
      ctx.strokeStyle = "rgba(29,18,10,.4)"; ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.stroke();
    } });
  }
  for (let i = 0; i <= towers; i++) {
    const t = i / towers; if (t < a || t > b) continue;
    const u = along(P, t * P.len), p = Q(u.x, u.y);
    its.push({ y: p.y + 0.5, d: () => tower(ctx, p, (o.tr ?? 5) * p.s, hgt * 1.55 * p.s) });
  }
  ctx.save(); ctx.globalAlpha = o.alpha ?? 1;
  if (o.glow) strokePath(ctx, Q, P, a, b, C.gold, 16, { alpha: 0.6 * o.glow, glow: "#FFD98A" });
  its.sort((m1, m2) => m1.y - m2.y).forEach((i) => i.d());
  ctx.restore();
};

/** Small domed church; minarets 0..1 grows two (the first two were added under Mehmed or soon after; the drawing is a symbol). */
const domed = (ctx: Ctx, p: Pt, k: number, minaret = 0, lit = 0) => {
  ctx.save(); ctx.translate(p.x, p.y); ctx.scale(k, k);
  ctx.fillStyle = "rgba(16,10,6,.42)"; ctx.beginPath(); ctx.ellipse(8, 2, 32, 9, 0, 0, TAU); ctx.fill();
  ctx.strokeStyle = "#1D120A"; ctx.lineWidth = 1.2;
  const body = lit ? "#E9C08A" : "#D9A37C";
  if (minaret > 0) for (const mx of [-27, 29]) {
    const h = 56 * EASE_OUT(minaret); ctx.fillStyle = "#EFE3C8"; ctx.beginPath(); ctx.rect(mx - 2, -h, 4, h); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#59636B"; ctx.beginPath(); ctx.moveTo(mx - 3, -h); ctx.lineTo(mx, -h - 13); ctx.lineTo(mx + 3, -h); ctx.closePath(); ctx.fill(); ctx.stroke();
  }
  ctx.fillStyle = body; ctx.beginPath(); ctx.rect(-22, -16, 44, 17); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#7C8890"; for (const dx of [-13, 13]) { ctx.beginPath(); ctx.arc(dx, -16, 9, Math.PI, 0); ctx.fill(); ctx.stroke(); }
  ctx.fillStyle = body; ctx.beginPath(); ctx.rect(-12, -25, 24, 9); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#8D9AA2"; ctx.beginPath(); ctx.arc(0, -25, 13, Math.PI, 0); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "rgba(255,250,230,.4)"; ctx.beginPath(); ctx.ellipse(-4, -32, 4, 2.6, -0.6, 0, TAU); ctx.fill();
  ctx.fillStyle = lit ? "#FFE9A6" : "#3A2416"; for (const wx of [-15, -8, -1, 6, 13]) ctx.fillRect(wx, -10, 3, 6);
  for (const wx of [-9, -4, 1, 6]) ctx.fillRect(wx, -23, 2, 4);
  ctx.restore();
};

const ring = (ctx: Ctx, Q: ProjXY, x: number, y: number, r: number, color: string, a: number, w = 3, fill?: string) => {
  if (a <= 0.004) return;
  ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color; ctx.lineWidth = w; ctx.beginPath();
  for (let i = 0; i <= 48; i++) { const t = (i / 48) * TAU, p = Q(x + Math.cos(t) * r, y + Math.sin(t) * r); if (i) ctx.lineTo(p.x, p.y); else ctx.moveTo(p.x, p.y); }
  if (fill) { ctx.fillStyle = fill; ctx.fill(); } ctx.stroke(); ctx.restore();
};

/** Bottom-left fact: big serif number or phrase with a sans line under it. */
const Fact: React.FC<{ a: number; big: string; small?: string; x?: number; y?: number; size?: number; color?: string; right?: boolean }> = ({ a, big, small, x = 96, y = 836, size = 92, color = C.cream, right }) =>
  a <= 0.004 ? null : (
    <div style={{ position: "absolute", [right ? "right" : "left"]: x, top: y, opacity: a, transform: `translateY(${(1 - a) * 18}px)`, textAlign: right ? "right" : "left", textShadow: "0 0 26px rgba(10,6,4,.95), 0 2px 8px rgba(10,6,4,.95), 0 0 60px rgba(10,6,4,.8)", whiteSpace: "nowrap" }}>
      <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: size, lineHeight: 1.02, color, fontVariantNumeric: "lining-nums tabular-nums" }}>{big}</div>
      {small ? <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 36, color: "#F3E3BE", marginTop: 8 }}>{small}</div> : null}
    </div>
  );

/** Soft dark ground behind bottom-left text. */
const Scrim: React.FC<{ a: number; right?: boolean }> = ({ a, right }) => (
  <AbsoluteFill style={{ opacity: a, background: `radial-gradient(ellipse 62% 60% at ${right ? 100 : 0}% 100%, rgba(12,8,5,.78), rgba(12,8,5,0) 72%)` }} />
);
const Note: React.FC<{ a: number; children: React.ReactNode; right?: boolean }> = ({ a, children, right }) => (
  <div style={{ position: "absolute", [right ? "right" : "left"]: 96, bottom: 64, opacity: a, fontFamily: SANS, fontWeight: 600, fontSize: 34, color: "#FBF1D8", textShadow: "0 0 5px #0c0805, 0 0 10px #0c0805, 0 0 20px #0c0805, 0 0 34px #0c0805, 0 2px 4px #0c0805" }}>{children}</div>
);

// ------------------------------------------------------------------ s06 the shrinking empire

const loadPixels = (() => {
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

/** Ottoman red creeps in from the far provinces; Byzantine purple is what is left. */
const StatesWash: React.FC<{ t: number; byz: number }> = ({ t, byz }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const [px, setPx] = useState<ImageData | null>(null);
  const [handle] = useState(() => delayRender("map states"));
  useLayoutEffect(() => { loadPixels(asset("region_states.png")).then(setPx).catch(cancelRender); }, []);
  useLayoutEffect(() => {
    const ctx = ref.current?.getContext("2d");
    if (!px || !ctx) return;
    const out = ctx.createImageData(px.width, px.height);
    const s = px.data, d = out.data, T = t * 1.14 * 255;
    for (let i = 0; i < s.length; i += 4) {
      const r = s[i], g = s[i + 1];
      if (g) { const k = byz * (g > 200 ? 1 : 0.94); d[i] = 104; d[i + 1] = 44; d[i + 2] = 132; d[i + 3] = 178 * k; }
      else if (r && T > r) {
        const k = Math.min(1, (T - r) / 26), front = 1 - Math.min(1, (T - r) / 40), b = s[i + 2] > 0;
        d[i] = b ? 92 : 163 + 70 * front; d[i + 1] = b ? 12 : 35 + 60 * front; d[i + 2] = b ? 12 : 31 + 20 * front;
        d[i + 3] = (b ? 235 : 128 + 70 * front) * k;
      }
    }
    ctx.putImageData(out, 0, 0);
    continueRender(handle);
  }, [px, t, byz, handle]);
  const m = MAPS.region;
  return <canvas ref={ref} width={Math.floor(m.w / 2)} height={Math.floor(m.h / 2)} style={{ ...FILL, width: m.w, height: m.h }} />;
};

const S06: React.FC<RowProps> = ({ f, dur, row }) => {
  const y53 = at(row, "By1453"), city = at(row, "city itself"), greece = at(row, "southern Greece");
  const keys: Key[] = [
    [0, 28.2, 41.0, 1.35, 34, -3], [y53 - 24, 27.6, 40.6, 1.02, 34, -1], [y53 + 50, 26.6, 40.4, 0.86, 30, 0],
    [city + 14, 27.9, 40.6, 1.3, 36, 2], [greece + 6, 25.5, 39.0, 0.98, 34, 1], [dur, 25.2, 38.85, 1.0, 34, 0],
  ];
  const wash = prog(f, y53 - 6, city + 6, EASE_IN_OUT);
  const cN = fade(f, at(row, "Constantinople"), 12);
  return (
    <Stage map="region" keys={keys} f={f} plane={<StatesWash t={wash} byz={prog(f, y53 - 30, y53 + 20)} />}
      draw={(ctx, P) => {
        const c = P(...PLACES.city);
        const pulse = 0.5 + 0.5 * Math.sin(f * 0.09);
        ctx.save(); ctx.globalCompositeOperation = "lighter";
        const g = ctx.createRadialGradient(c.x, c.y, 0, c.x, c.y, 130 + 24 * pulse);
        g.addColorStop(0, "rgba(255,214,130,.75)"); g.addColorStop(0.35, "rgba(240,170,80,.25)"); g.addColorStop(1, "rgba(240,170,80,0)");
        ctx.fillStyle = g; ctx.fillRect(c.x - 170, c.y - 170, 340, 340); ctx.restore();
        text(ctx, "BLACK SEA", P(31.6, 43.3).x, P(31.6, 43.3).y, 44, { a: 0.92, italic: true, align: "center", track: 10, color: "#E6F2EC" });
        text(ctx, "AEGEAN SEA", P(25.2, 38.95).x, P(25.2, 38.95).y, 42, { a: 0.95 * fade(f, city + 24, 16), italic: true, align: "center", track: 6, color: "#E6F2EC" });
        const oa = fade(f, y53 + 22, 18);
        const o1 = P(25.4, 42.35), o2 = P(28.9, 39.35);
        text(ctx, "OTTOMAN LANDS", o1.x, o1.y, 40, { a: oa, align: "center", track: 8, color: "#FFE3CF" });
        text(ctx, "OTTOMAN LANDS", Math.min(o2.x, 1580), o2.y, 40, { a: oa, align: "center", track: 8, color: "#FFE3CF" });
        place(ctx, c, "Constantinople", cN, { size: 58, dx: 0, dy: -84, align: "center" });
        const m = P(22.25, 37.45);
        place(ctx, m, "The Morea", fade(f, at(row, "some land"), 12), { size: 54, dx: -70, dy: 74, sub: "the empire's land in southern Greece", pin: "#B68ACB", align: "left" });
      }}>
      <Scrim a={0.8 * fade(f, y53, 14, city + 30)} />
      <Fact a={fade(f, y53, 10, city + 30, 16)} big="1453" size={128} y={826} />
      <Note a={fade(f, y53 + 14, 14)} right>Borders about 1452, simplified</Note>
    </Stage>
  );
};

// ------------------------------------------------------------------ s11 the fortress on the Bosporus

const FKEY: MapName = "bos";
const drawFortress = (ctx: Ctx, Q: ProjXY, t: number, line: number, k: number) => {
  // Plan simplified from the standing fortress (three great towers, irregular curtain), enlarged about 4.5 times to be readable.
  const [cx, cy] = toMap(FKEY, ...PLACES.fortress);
  const pts = FORTRESS.map(([x, y]): XY => [cx + x * k, cy + y * k]);
  const per: Path = (() => { const p = [...pts, pts[0]]; const l = [0]; for (let i = 1; i < p.length; i++) l.push(l[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); return { p, l, len: l[l.length - 1] }; })();
  strokePath(ctx, Q, per, 0, line, "#FFE7B0", 5, { glow: "#FFB84D", alpha: 1 - 0.75 * t });
  if (t <= 0) return;
  ctx.save(); ctx.beginPath(); pts.forEach((p, i) => { const s = Q(p[0], p[1]); if (i) ctx.lineTo(s.x, s.y); else ctx.moveTo(s.x, s.y); }); ctx.closePath(); ctx.fillStyle = `rgba(120,96,62,${0.55 * t})`; ctx.fill(); ctx.restore();
  wall(ctx, Q, per, 0, 1, 7 * k * EASE_OUT(t), 13, { tr: 1.8 * k });
  [0, 3, 5].sort((a, b) => FORTRESS[a][1] - FORTRESS[b][1]).forEach((i, k) => { const p = Q(pts[i][0], pts[i][1]); const tt = EASE_OUT(clamp(t * 1.5 - k * 0.22)); tower(ctx, p, 4.6 * k * p.s, 12.5 * k * p.s * tt, "#D2BD94", tt > 0.95 ? "#6C7178" : undefined); });
};

const S11: React.FC<RowProps> = ({ f, dur, row }) => {
  const y52 = at(row, "1452"), fort = at(row, "fortress"), north = at(row, "just north"), guns = at(row, "Its guns"), stop = at(row, "stop"), bs = at(row, "Black Sea");
  const lane = useMemo(() => mkPath("bos", SEA_LANE), []);
  const keys: Key[] = [
    [0, 29.0, 41.03, 1.0, 40, -6], [y52, 29.035, 41.065, 1.35, 44, -3], [fort + 22, 29.050, 41.084, 2.1, 46, 2],
    [north + 24, 29.03, 41.056, 1.12, 40, 3], [stop, 29.065, 41.12, 0.98, 38, 2], [bs, 29.085, 41.150, 0.82, 34, 1], [dur, 29.088, 41.155, 0.81, 33, 0],
  ];
  const red = prog(f, guns, stop + 26, EASE_IN_OUT);
  // the ship comes down from the Black Sea, meets the red water and loses way
  const shipT = mix(0.05, 0.36, EASE_OUT(clamp((f - guns + 40) / (dur - guns + 60))));
  const zone = 0.635;
  return (
    <Stage map="bos" keys={keys} f={f} seed={2}
      draw={(ctx, P, Q, cam) => {
        const fk = clamp(2.3 / cam.z, 1.15, 2.3);
        // open lane, then red spreading from the fortress up and down the strait
        const la = fade(f, 10, 24);
        strokePath(ctx, Q, lane, 0, 1, "#F2E7CB", 5, { dash: [18, 16], off: -f * 1.3, alpha: 0.75 * la * (1 - red * 0.9) });
        const a = mix(zone, 0, red), b = mix(zone, 1, red);
        if (red > 0) {
          strokePath(ctx, Q, lane, a, b, "rgba(190,30,24,.38)", 46, { glow: "#FF3B2E" });
          strokePath(ctx, Q, lane, a, b, "#E2402F", 8, { dash: [20, 14], off: -f * 0.5 });
        }
        const fp = toMap("bos", ...PLACES.fortress);
        // reach of the guns: soft rings leaving the fortress
        if (f > guns) for (let k = 0; k < 3; k++) { const u = ((f - guns) / 58 + k / 3) % 1; if ((f - guns) / 58 + k / 3 >= k / 3 && f - guns > k * 19) ring(ctx, Q, fp[0], fp[1], 14 + u * 96, "#FF6A4A", (1 - u) * 0.8, 4); }
        const cityP = P(28.965, 41.012);
        place(ctx, cityP, "Constantinople", fade(f, 4, 14, fort + 6) + fade(f, north + 16, 12), { size: 48, dx: -40, dy: 70, align: "right" });
        drawFortress(ctx, Q, prog(f, fort + 4, fort + 46), prog(f, at(row, "building"), fort + 16, EASE_IN_OUT), fk);
        // workmen while it rises
        for (let i = 0; i < 14; i++) {
          const an = mix(0.42, 1.42, i / 13) * Math.PI, p = Q(fp[0] + Math.cos(an) * (38 + 9 * rnd(i)), fp[1] + Math.sin(an) * (36 + 8 * rnd(i + 9)) + 3);
          man(ctx, p.x, p.y, p.s * 0.42, f, i * 1.7, 0.2, i % 2 ? 1 : -1, { coat: ["#8C4A2F", "#A3231F", "#6B5A3A"][i % 3], trim: C.gold, hat: "turban", tool: "axe" }, fade(f, at(row, "building") - 6, 14, guns, 20));
        }
        place(ctx, Q(fp[0] - 16 * fk, fp[1] - 24 * fk, 16 * fk), "Mehmed's fortress", fade(f, fort + 14, 12), { size: 46, dx: -70, dy: -36, sub: "on the European shore", pin: C.red });
        const bp = P(29.055, 41.047); text(ctx, "BOSPORUS", bp.x, bp.y, 44, { a: 1 * fade(f, at(row, "Bosporus"), 12, stop + 40), italic: true, track: 8, color: "#D8E8E2" });
        const s = along(lane, shipT * lane.len), sp = Q(s.x, s.y);
        const slow = clamp((dur - f) / 90);
        galley(ctx, sp.x, sp.y, 1.35 * clamp(sp.s, 0.8, 1.4), f, -1, { sail: 1, oars: 0, wake: 0.3 + 0.7 * slow, alpha: fade(f, guns - 34, 20) });
        const kp = P(29.255, 41.252); text(ctx, "BLACK SEA", Math.min(kp.x, 1606), kp.y, 50, { a: fade(f, bs - 3, 10), italic: true, align: "center", track: 12, color: "#E4F0EA" });
        text(ctx, "EUROPE", P(28.955, 41.115).x, P(28.955, 41.115).y, 46, { a: 0.95 * fade(f, y52, 20), track: 14, align: "center" });
        text(ctx, "ASIA", P(29.16, 41.10).x, P(29.16, 41.10).y, 46, { a: 0.95 * fade(f, y52, 20), track: 14, align: "center" });
      }}>
      <Scrim a={0.8 * fade(f, at(row, "summer"), 14, guns)} right />
      <Fact a={fade(f, at(row, "summer"), 10, guns, 16)} big="Summer 1452" size={84} y={880} right />
    </Stage>
  );
};

// ------------------------------------------------------------------ the city in detail (shared by five rows)

const cityPaths = () => ({
  land: mkPath("city", LAND_WALL, false), horn: mkPath("city", HORN_SHORE, false), mar: mkPath("city", MARMARA_SHORE, false),
  gal: mkPath("city", GALATA_WALL, false), chain: mkPath("city", CHAIN),
});
type CityPaths = ReturnType<typeof cityPaths>;

const drawChain = (ctx: Ctx, Q: ProjXY, cp: CityPaths, f: number, alpha = 1) => {
  strokePath(ctx, Q, cp.chain, 0, 1, "rgba(16,10,6,.6)", 7, { alpha });
  strokePath(ctx, Q, cp.chain, 0, 1, "#B9BEC0", 3, { alpha, dash: [7, 4] });
  ctx.save(); ctx.globalAlpha = alpha;
  for (let i = 1; i < 14; i++) { const q = along(cp.chain, (i / 14) * cp.chain.len), p = Q(q.x, q.y); ctx.save(); ctx.translate(p.x, p.y + Math.sin(f * 0.07 + i) * 1.2); ctx.rotate(-0.4); ctx.fillStyle = "#6E4828"; ctx.strokeStyle = "#1D120A"; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.roundRect(-8 * p.s, -2.6 * p.s, 16 * p.s, 5.2 * p.s, 2.6 * p.s); ctx.fill(); ctx.stroke(); ctx.restore(); }
  ctx.restore();
};

const drawCity = (ctx: Ctx, P: Proj, Q: ProjXY, cp: CityPaths, f: number, o: { chain?: number; minaret?: number; lit?: number; landGlow?: number; hornGlow?: number; marGlow?: number; circuit?: number } = {}) => {
  if (o.chain) drawChain(ctx, Q, cp, f, o.chain);
  const k = clamp(P(...PLACES.sophia).s, 0.35, 2.4);
  // far to near: Galata, Horn wall, land wall, landmarks, Marmara wall
  wall(ctx, Q, cp.gal, 0, 1, 7, 12, { tr: 3.6 });
  const gt = P(...PLACES.galataTower); tower(ctx, gt, 7 * gt.s, 34 * gt.s, "#CDB78F", "#5E666E");
  wall(ctx, Q, cp.horn, 0, 1, 8, 30, { tr: 3.6, glow: o.hornGlow });
  wall(ctx, Q, cp.land, 0, 1, 14, 46, { tr: 5, glow: o.landGlow });
  domed(ctx, P(...PLACES.apostles), 0.55 * k);
  domed(ctx, P(...PLACES.sophia), Math.max(0.8, 0.95 * k), o.minaret ?? 0, o.lit);
  wall(ctx, Q, cp.mar, 0, 1, 8, 40, { tr: 3.6, glow: o.marGlow });
};

// ------------------------------------------------------------------ s15 Orban walks out

const Ledger: React.FC<{ f: number; row: Row; out: number }> = ({ f, row, out }) => {
  const a0 = at(row, "worked for");
  const a = fade(f, a0, 14, out + 16, 22);
  if (a <= 0) return null;
  const line = (s: number, e: number) => prog(f, s, e, EASE_IN_OUT) * 100;
  const wage = at(row, "poor wage"), unpaid = at(row, "not even");
  const L: React.FC<{ s: number; children: React.ReactNode; color?: string }> = ({ s, children, color }) => (
    <div style={{ clipPath: `inset(-10px ${100 - line(s, s + 16)}% -10px 0)`, color: color ?? C.ink, fontFamily: SERIF, fontSize: 40, lineHeight: "66px", borderBottom: "2px solid rgba(90,60,30,.28)" }}>{children}</div>
  );
  return (
    <div style={{ position: "absolute", right: 112, top: 128, width: 560, opacity: a, transform: `rotate(1.6deg) translateY(${(1 - EASE_OUT(clamp((f - a0) / 22))) * -40}px) scale(${1 + (f - a0) * 0.00012})`, transformOrigin: "80% 0",
      background: `linear-gradient(100deg, #f4e9cd, #e6d3a8 70%, #d3ba88)`, boxShadow: "0 22px 50px rgba(8,5,3,.6), inset 0 0 60px rgba(130,90,40,.35)", padding: "34px 42px 40px", clipPath: "polygon(0 1%, 22% 0, 61% 1.4%, 100% 0, 99.2% 47%, 100% 98%, 70% 100%, 33% 98.6%, 1% 100%, .6% 55%)" }}>
      <L s={a0}>The emperor's service</L>
      <L s={at(row, "officials")}>Orban, cannon founder</L>
      <L s={wage}>Wage: poor</L>
      <L s={unpaid} color={C.red}>Paid: <b>nothing</b></L>
      <div style={{ fontFamily: SANS, fontSize: 30, color: "#5b4326", marginTop: 16, fontStyle: "italic" }}>as Doukas tells it</div>
    </div>
  );
};

const S15: React.FC<RowProps> = ({ f, dur, row }) => {
  const cp = useMemo(cityPaths, []);
  const cut = at(row, "So Orban walked");
  const inCity = useMemo(() => mkPath("city", ROAD_CITY), []);
  const rd = useMemo(() => mkPath("thrace", ROAD_EDIRNE), []);
  const name = at(row, "Orban"), founder = at(row, "cannon founder"), hung = at(row, "probably"), emp = at(row, "worked for"), wage = at(row, "poor wage");
  if (f < cut) {
    const keys: Key[] = [
      [0, 28.966, 41.0125, 2.0, 50, -10], [founder, 28.963, 41.0128, 2.2, 50, -7], [emp, 28.962, 41.0135, 1.75, 48, -4], [wage, 28.953, 41.0165, 1.35, 46, 0], [cut, 28.946, 41.0175, 1.5, 47, 3],
    ];
    const t = f < emp ? 0.10 + 0.10 * (f / emp) : mix(0.2, 0.75, EASE_IN_OUT(clamp((f - emp) / (cut - emp))) * 0.8 + 0.2 * ((f - emp) / (cut - emp)));
    return (
      <Stage map="city" keys={keys} f={f} seed={1}
        draw={(ctx, P, Q) => {
          drawCity(ctx, P, Q, cp, f, { chain: 0.9 });
          road(ctx, Q, inCity, 1, 9, 0.85);
          const q = along(inCity, t * inCity.len), p = Q(q.x, q.y);
          const s = 2.9 * clamp(p.s / 1.7, 0.75, 1.3);
          ring(ctx, Q, q.x, q.y, 22, "#FFE4A8", 0.8, 3, "rgba(255,220,140,.22)");
          man(ctx, p.x, p.y, s, f, 0, 1, -1, ORBAN);
          const na = fade(f, name, 9, emp + 30, 16);
          text(ctx, "Orban", p.x + 58, p.y - 74 * (s / 2.9), 74, { a: na });
          text(ctx, "cannon founder", p.x + 60, p.y - 74 * (s / 2.9) + 48, 36, { a: Math.min(na, fade(f, founder, 9)), font: "sans", color: "#F3E3BE" });
          text(ctx, "probably Hungarian", p.x + 60, p.y - 74 * (s / 2.9) + 92, 36, { a: Math.min(na, fade(f, hung, 9)), font: "sans", color: "#F3E3BE" });
        }}>
        <Ledger f={f} row={row} out={cut + 60} />
      </Stage>
    );
  }
  const g = f - cut, n = dur - cut;
  const sultan = at(row, "sultan") - cut, went = at(row, "and went") - cut;
  const keys: Key[] = [[0, 28.72, 41.08, 1.75, 46, 4], [went, 28.1, 41.17, 1.05, 42, 2], [n, 27.35, 41.42, 0.94, 38, -2]];
  const w = 0.012 + 0.955 * (0.25 * (g / n) + 0.75 * EASE_IN_OUT(clamp(g / (n - 4))));
  return (
    <Stage map="thrace" keys={keys} f={g} seed={3}
      draw={(ctx, P, Q) => {
        road(ctx, Q, rd, 1, 7, 0.9);
        const c = P(...PLACES.city), e = P(...PLACES.edirne);
        cityIcon(ctx, c, 1.5); cityIcon(ctx, e, 1.35, C.red);
        // the ledger line trails behind him and fades with distance
        const q = along(rd, w * rd.len), p = Q(q.x, q.y);
        const tail = Math.max(0, w - 0.34);
        for (let i = 0; i < 16; i++) { const a = mix(tail, w, i / 16), b = mix(tail, w, (i + 1) / 16); strokePath(ctx, Q, rd, a, b, C.red, 5, { alpha: (0.9 * i) / 16 }); }
        text(ctx, "wages: unpaid", c.x - 92, c.y + 84, 44, { a: fade(g, 4, 8, went + 6, 30), italic: true, color: "#FFB9A6", align: "center" });
        man(ctx, p.x, p.y, 2.5, f, 0, 1, -1, ORBAN);
        place(ctx, c, "Constantinople", fade(g, 0, 8, went + 4, 16), { size: 48, dx: 40, dy: -96, align: "left" });
        place(ctx, e, "Edirne", fade(g, went, 12) * clamp((e.x - 20) / 50), { size: 62, dx: Math.max(0, 236 - e.x), dy: -146, align: "center", sub: g >= sultan - 2 ? "the sultan's court" : undefined, pin: C.red });
      }} />
  );
};

/** Little walled town used on the regional maps. */
const cityIcon = (ctx: Ctx, p: Pt, k: number, roof = "#7C8890") => {
  ctx.save(); ctx.translate(p.x, p.y); ctx.scale(k, k);
  ctx.fillStyle = "rgba(16,10,6,.42)"; ctx.beginPath(); ctx.ellipse(5, 3, 34, 9, 0, 0, TAU); ctx.fill();
  ctx.strokeStyle = "#1D120A"; ctx.lineWidth = 1.2;
  for (const [x, y, w, h] of [[-19, -8, 11, 10], [8, -9, 11, 11], [-6, -16, 13, 14]] as const) {
    ctx.fillStyle = "#E3CDA2"; ctx.beginPath(); ctx.rect(x, y - h, w, h); ctx.fill(); ctx.stroke();
    ctx.fillStyle = roof; ctx.beginPath(); ctx.arc(x + w / 2, y - h, w / 2, Math.PI, 0); ctx.fill(); ctx.stroke();
  }
  ctx.fillStyle = "#D8C197"; ctx.beginPath(); ctx.moveTo(-28, -10); ctx.quadraticCurveTo(0, -3, 28, -10); ctx.lineTo(28, 1); ctx.quadraticCurveTo(0, 8, -28, 1); ctx.closePath(); ctx.fill(); ctx.stroke();
  for (const x of [-28, -10, 10, 28]) { const y = Math.abs(x) > 20 ? 1 : 5; ctx.fillStyle = "#EAD8B2"; ctx.beginPath(); ctx.rect(x - 4, y - 18, 8, 18); ctx.fill(); ctx.stroke(); }
  ctx.fillStyle = "#2B1B10"; ctx.beginPath(); ctx.arc(0, 0, 3.4, Math.PI, 0); ctx.lineTo(3.4, 6); ctx.lineTo(-3.4, 6); ctx.fill();
  ctx.restore();
};

// ------------------------------------------------------------------ s19 the ox-train

const S19: React.FC<RowProps> = ({ f, dur, row }) => {
  // Road from Edirne to the city, for the drive the other way.
  const rd = useMemo(() => mkPath("thrace", [...ROAD_EDIRNE].reverse() as LL[]), []);
  const w30 = at(row, "Thirty"), ox60 = at(row, "Sixty"), m200 = at(row, "Two hundred"), slide = at(row, "to stop"), carp = at(row, "Carpenters"), br = at(row, "build bridges"), two = at(row, "It took");
  // Exact counts from Doukas (R9): 30 wagons, 60 oxen in 30 pairs, 200 men on each side. How the teams were arranged is not recorded.
  // Three setups, cut on "Thirty" and "It took": the road; the train close up (figures enlarged); the slow crawl to the city.
  const at0 = (d: number) => along(rd, d);
  const shot = f < w30 ? 0 : f < two ? 1 : 2;
  const cutAt = [0, w30, two][shot], g = f - cutAt;
  const K = [1.0, 2.15, 1.0][shot];
  const PIT = 9.6 * K, OXP = 8.6 * K;
  const head = (shot === 0 ? 0.10 + 0.05 * (g / w30) : shot === 1 ? 0.80 + 0.022 * (g / (two - w30)) : mix(0.42, 0.93, 0.6 * (g / (dur - two)) + 0.4 * EASE_IN_OUT(g / (dur - two)))) * rd.len;
  const mid = (d: number): LL => { const q = along(rd, d); return invMap("thrace", q.x, q.y); };
  const h1 = 0.805 * rd.len, bridgeD = 0.822 * rd.len + 84;
  const kc = (fr: number, d: number, z: number, t: number, ro: number): Key => { const q = mid(d); return [fr - w30, q[0], q[1] - 0.012, z, t, ro]; };
  const wm = h1 - 30 * OXP - 15 * PIT;
  const keys: Key[] = [
    [[0, 27.25, 41.42, 1.02, 38, -4], [at(row, "Constantinople"), 27.75, 41.34, 0.93, 36, -2], [w30, 27.95, 41.31, 0.96, 36, -1]] as Key[],
    [kc(w30, wm - 90, 2.0, 50, 4), kc(ox60 - 6, wm + 60, 2.05, 50, 4), kc(ox60 + 30, h1 - 13 * OXP, 2.1, 50, 3), kc(m200 + 26, wm + 20, 2.3, 51, 4), kc(slide + 30, wm + 40, 2.45, 51, 5), kc(carp + 22, bridgeD - 30, 2.5, 50, 2), kc(two, bridgeD - 10, 2.7, 50, 1)],
    [[0, 27.74, 41.33, 0.92, 38, -2], [dur - two, 27.86, 41.29, 0.98, 38, 0]] as Key[],
  ][shot];
  return (
    <Stage map="thrace" keys={keys} f={g} seed={3 + shot}
      draw={(ctx, P, Q) => {
        const e = P(...PLACES.edirne), c = P(...PLACES.city);
        road(ctx, Q, rd, prog(f, 0, at(row, "Constantinople") + 20, EASE_IN_OUT), shot === 1 ? 30 : 8, 0.95);
        cityIcon(ctx, e, 1.5, C.red); cityIcon(ctx, c, 1.5);
        // stream and bridge ahead of the train
        const bq = at0(bridgeD), bp = Q(bq.x, bq.y);
        if (shot === 1) {
          const u = prog(f, carp, two + 4, EASE_IN_OUT);
          // stream (symbolic), narrow inland and widening to the shore
          const st = (i: number) => { const w = Math.sin(i * 0.7) * 8; return Q(bq.x - bq.ty * i * 13 + w * bq.tx, bq.y + bq.tx * i * 13 + w * bq.ty); };
          ctx.save();
          for (const [col, k] of [["#2B4A50", 1.22], ["#57909A", 1]] as const) for (let i = -10; i < 3.4; i += 0.25) {
            const p1 = st(i), p2 = st(i + 0.3); ctx.strokeStyle = col; ctx.lineWidth = mix(3, 17, clamp((i + 10) / 11)) * k * p1.s; ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke();
          }
          ctx.setLineDash([10, 26]); ctx.lineDashOffset = -f * 0.9; ctx.lineWidth = 1.8; ctx.strokeStyle = "rgba(230,244,240,.7)"; ctx.beginPath();
          for (let i = -9; i < 3.4; i += 0.25) { const p1 = st(i); if (i > -9) ctx.lineTo(p1.x, p1.y); else ctx.moveTo(p1.x, p1.y); } ctx.stroke(); ctx.restore();
          for (let i = 0; i < 14; i++) {
            const a = clamp(u * 14 - i); if (a <= 0) continue;
            const d = at0(bridgeD - 16 + i * 2.45); const w = 11;
            const p1 = Q(d.x - d.ty * w, d.y + d.tx * w, 2 + (1 - a) * 9), p2 = Q(d.x + d.ty * w, d.y - d.tx * w, 2 + (1 - a) * 9);
            ctx.save(); ctx.globalAlpha = a; ctx.lineCap = "butt"; ctx.strokeStyle = "#1D120A"; ctx.lineWidth = 7.4; ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke(); ctx.strokeStyle = i % 2 ? "#B78552" : "#A47243"; ctx.lineWidth = 5; ctx.stroke(); ctx.restore();
          }
          const ca = fade(f, carp - 24, 16, two + 60, 30);
          for (let i = 0; i < 12; i++) {
            const sd = i % 2 ? 1 : -1, d = at0(bridgeD - 34 + (i % 6) * 13.5), off = 17 + 9 * rnd(i + 3);
            const p = Q(d.x - d.ty * off * sd, d.y + d.tx * off * sd);
            man(ctx, p.x, p.y, 0.66 * p.s, f, i * 2.1, 0.15, sd, { coat: ["#6B5A3A", "#8C4A2F", "#4F6350"][i % 3], trim: "#D8B98A", hat: i % 3 ? "turban" : "cap", tool: "axe" }, ca);
          }
        }
        // the train, sorted by depth
        type It = { y: number; d: () => void };
        const its: It[] = [];
        const start = clamp(f / 40);
        const men = shot === 1 ? prog(f, m200 - 16, m200 + 30, EASE_IN_OUT) : 1;
        const add = (d: number, off: number, fn: (p: Pt, ang: number, fc: number) => void) => {
          if (d < 0) return;
          const q = at0(d), p = Q(q.x - q.ty * off, q.y + q.tx * off), p2 = Q(q.x - q.ty * off + q.tx, q.y + q.tx * off + q.ty);
          its.push({ y: p.y, d: () => fn(p, Math.atan2(p2.y - p.y, p2.x - p.x), p2.x >= p.x ? 1 : -1) });
        };
        const roll = head / (2 * K);
        for (let i = 0; i < 30; i++) {
          for (const sd of [-1, 1]) add(head - i * OXP, sd * 2.4 * K, (p, _a, fc) => ox(ctx, p.x, p.y, 0.36 * K * p.s, f, i * 1.3 + sd, start, fc, i * 2 + (sd > 0 ? 1 : 0)));
        }
        const wh = head - 30 * OXP - 4 * K;
        for (let i = 0; i < 30; i++) add(wh - i * PIT, 0, (p, a) => wagon(ctx, p.x, p.y, 0.34 * K * p.s, a, roll + i));
        for (let i = 0; i < 100; i++) for (const sd of [-1, 1]) for (const r of [0, 1]) {
          const d = head - 30 * OXP - (i / 100) * 30 * PIT + rnd(i * 4 + r) * 1.6 * K, j = i * 7 + r * 3 + sd;
          add(d, sd * (7.4 + r * 3.6 + rnd(j) + (1 - men) * (16 + 10 * rnd(j + 2))) * K, (p, _a, fc) => man(ctx, p.x, p.y, 0.27 * K * p.s, f, j, start, fc, i % 9 === 0 ? { ...OTTOMAN, tool: "goad" } : { ...OTTOMAN, coat: ["#A3231F", "#8C4A2F", "#B5452F", "#7A2A22"][Math.floor(rnd(j + 5) * 4)] }, men));
        }
        // chain linking the wagons and the gun lying across the middle ones
        its.sort((a, b) => a.y - b.y);
        its.forEach((i) => i.d());
        if (wh > 0) {
          // a rigid bronze barrel: straight chord between two points of the road, breech narrower than the muzzle half
          const A = at0(wh - 17 * PIT), B = at0(wh - 12 * PIT), len = Math.hypot(B.x - A.x, B.y - A.y), ux = (B.x - A.x) / len, uy = (B.y - A.y) / len;
          const pt = (u: number, off: number, up: number) => Q(A.x + ux * len * u - uy * off * K, A.y + uy * len * u + ux * off * K, up * K);
          const quad = (u0: number, u1: number, w0: number, w1: number, up: number, col: string) => {
            const q4 = [pt(u0, -w0, up), pt(u1, -w1, up), pt(u1, w1, up), pt(u0, w0, up)];
            ctx.fillStyle = col; ctx.strokeStyle = "#1A100A"; ctx.lineWidth = 1.6; ctx.beginPath(); q4.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y))); ctx.closePath(); ctx.fill(); ctx.stroke();
          };
          quad(0, 0.36, 2.7, 2.7, 9, "#8F6C34"); quad(0.36, 1, 4.1, 4.1, 9, "#A27B3E");
          ctx.save(); ctx.globalAlpha = 0.75; for (const [u0, u1, o0] of [[0.01, 0.35, -1.2], [0.37, 0.99, -1.9]] as const) { const a = pt(u0, o0, 9), b = pt(u1, o0, 9); ctx.strokeStyle = "#E3BE78"; ctx.lineWidth = 1.5 * K * a.s; ctx.lineCap = "butt"; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); } ctx.restore();
          for (const u of [0.02, 0.36, 0.68, 0.98]) quad(u - 0.012, u + 0.012, u < 0.3 ? 3.1 : 4.6, u < 0.3 ? 3.1 : 4.6, 9.2, "#7A5A2A");
        }
        place(ctx, e, "Edirne", shot === 1 ? 0 : fade(f, 0, 10), { size: 50, dx: 30, dy: -72, pin: C.red });
        place(ctx, c, "Constantinople", shot === 1 ? 0 : fade(f, at(row, "Constantinople"), 10), { size: 50, dx: 60, dy: -110, align: "right" });
      }}>
      <Scrim a={0.95 * fade(f, w30, 12)} />
      <Fact a={fade(f, w30, 8, ox60, 8)} big="30 wagons" small="linked together" />
      <Fact a={fade(f, ox60, 8, m200, 8)} big="60 oxen" />
      <Fact a={fade(f, m200, 8, carp, 8)} big="200 men" small="on each side" />
      <Fact a={fade(f, carp, 8, two, 8)} big="Carpenters ahead" small={f >= br ? "building bridges" : undefined} size={78} y={850} />
      <Fact a={fade(f, two, 8)} big="Two months" small="February to March 1453" />
    </Stage>
  );
};

const invMap = (m: MapName, x: number, y: number): LL => {
  const d = MAPS[m], n = 256 * 2 ** d.zoom;
  return [((x + d.x0) / n) * 360 - 180, (Math.atan(Math.sinh(Math.PI * (1 - (2 * (y + d.y0)) / n))) * 180) / Math.PI];
};

// ------------------------------------------------------------------ s24 / s35 the thin garrison

interface Post { x: number; y: number; w: "land" | "horn" | "mar"; foreign: boolean; k: number }
/** Symbolic figures, not a head count: evenly spread along the walls. 34 land, 10 Horn, 24 Marmara. */
const posts = (cp: CityPaths): Post[] => {
  const out: Post[] = [];
  const put = (P: Path, n: number, w: Post["w"], ins: number) => {
    for (let i = 0; i < n; i++) {
      const q = along(P, ((i + 0.5) / n) * P.len); out.push({ x: q.x - q.ty * ins * -1, y: q.y + q.tx * ins * -1, w, foreign: rnd(out.length * 3.7) < 0.3, k: out.length });
    }
  };
  put(cp.land, 34, "land", -13); put(cp.horn, 10, "horn", -13); put(cp.mar, 24, "mar", 13);
  return out;
};

const S24: React.FC<RowProps> = ({ f, dur, row }) => {
  const cp = useMemo(cityPaths, []);
  const ps = useMemo(() => posts(cp), [cp]);
  const other = at(row, "Other witnesses"), six = at(row, "six"), hardly = at(row, "It hardly"), miles = at(row, "miles"), num = at(row, "and the number"), secret = at(row, "secret");
  const keys: Key[] = [
    [0, 28.957, 41.0135, 1.75, 48, -8], [six, 28.956, 41.0145, 1.42, 46, -4], [miles, 28.952, 41.0145, 0.76, 38, 0], [num, 28.950, 41.0150, 0.72, 36, 2], [dur, 28.934, 41.0175, 1.25, 44, 8],
  ];
  const c0 = toMap("city", 28.957, 41.0128);
  return (
    <Stage map="city" keys={keys} f={f} seed={4}
      draw={(ctx, P, Q) => {
        const g = prog(f, miles - 8, miles + 60) * (1 - 0.6 * prog(f, num, dur));
        drawCity(ctx, P, Q, cp, f, { chain: 1, landGlow: g, hornGlow: g, marGlow: g });
        const its = ps.map((p) => {
          // crowd first, then each walks to his own piece of wall
          const an = p.k * 2.39996, r = 15 * Math.sqrt(p.k + 0.6);
          const sx = c0[0] + Math.cos(an) * r * 1.35, sy = c0[1] + Math.sin(an) * r * 0.85;
          const s0 = hardly - 14 + rnd(p.k + 50) * 34, t = prog(f, s0, s0 + 84, EASE_IN_OUT);
          return { p, mv: t > 0 && t < 1 ? 1 : 0, dir: p.x - sx, q: Q(mix(sx, p.x, t), mix(sy, p.y, t)) };
        }).sort((a, b) => a.q.y - b.q.y);
        its.forEach(({ p, mv, dir, q }) => man(ctx, q.x, q.y, clamp(1.25 * q.s ** 0.62, 0.85, 2.1), f, p.k * 1.9, mv, mv ? dir : p.k % 2 ? 1 : -1, p.foreign ? FOREIGNER : DEFENDER));
        const lw = P(28.9216, 41.011); text(ctx, "Land wall", lw.x - 40, lw.y, 40, { a: fade(f, miles + 6, 14), align: "right" });
      }}>
      <Scrim a={0.95} right />
      <Fact right a={fade(f, six - 3, 9, num + 12, 14)} big="6,000 to 9,000" small="defenders, by other witnesses" />
      <Secret f={f} a={num} s={secret} />
    </Stage>
  );
};
/** The emperor's own count, inked over on the word "secret". */
const Secret: React.FC<{ f: number; a: number; s: number }> = ({ f, a, s }) => {
  const al = fade(f, a + 12, 8);
  if (al <= 0) return null;
  const k = prog(f, s - 4, s + 12, EASE_IN_OUT);
  return (
    <>
      <Fact right a={al} big="4,773 + about 200" small="the emperor's own count" size={84} />
      <svg width={W} height={H} style={FILL}>
        <defs><filter id="rough" filterUnits="userSpaceOnUse" x={900} y={780} width={1020} height={200}><feTurbulence type="fractalNoise" baseFrequency="0.018 0.09" numOctaves={2} seed={4} /><feDisplacementMap in="SourceGraphic" scale={16} /></filter></defs>
        <g filter="url(#rough)" stroke="#120D0A" strokeLinecap="round" fill="none"><path d="M1000 864 L1836 858" strokeWidth={58} pathLength={1} strokeDasharray={`${k} 2`} opacity={k > 0 ? 1 : 0} /><path d="M1836 894 L1004 900" strokeWidth={52} pathLength={1} strokeDasharray={`${clamp(k * 2 - 1)} 2`} opacity={k > 0.5 ? 1 : 0} /></g>
      </svg>
    </>
  );
};

const S35: React.FC<RowProps> = ({ f, dur, row }) => {
  const cp = useMemo(cityPaths, []);
  const ps = useMemo(() => posts(cp), [cp]);
  const harb = at(row, "harbour wall"), men = at(row, "The men"), some = at(row, "somewhere");
  const keys: Key[] = [[0, 28.956, 41.0260, 1.12, 46, 6], [harb + 20, 28.950, 41.0250, 1.06, 44, 4], [men + 20, 28.946, 41.0215, 0.98, 43, 1], [dur, 28.942, 41.0200, 1.0, 43, -3]];
  // every second man on the land wall goes to the harbour side
  const movers = ps.filter((p) => p.w === "land" && p.k % 2 === 1);
  return (
    <Stage map="city" keys={keys} f={f} seed={5}
      draw={(ctx, P, Q) => {
        drawCity(ctx, P, Q, cp, f, { chain: 1, hornGlow: fade(f, harb - 4, 16) * (0.75 + 0.25 * Math.sin(f * 0.12)), landGlow: 0 });
        for (let i = 0; i < 7; i++) { const p = P(28.9525 + 0.0036 * (i % 4) + 0.0022 * Math.floor(i / 4), 41.0338 - 0.0016 * (i % 4) - 0.0017 * Math.floor(i / 4)); galley(ctx, p.x, p.y, 0.95 * clamp(p.s, 0.8, 1.3), f + i * 9, -1, { flag: C.red, wake: 0.35, oars: 0.4 }); }
        const its = ps.map((p) => {
          const j = movers.indexOf(p);
          if (j < 0) return { p, mv: 0, dir: 1, q: Q(p.x, p.y) };
          const d = along(cp.horn, ((j + 0.5) / movers.length) * cp.horn.len), ex = d.x - d.ty * 24, ey = d.y + d.tx * 24;
          const s0 = harb + 4 + (j / movers.length) * 46 + rnd(j) * 8, t = prog(f, s0, s0 + 82, EASE_IN_OUT);
          const bow = Math.sin(t * Math.PI) * 26;
          return { p, mv: t > 0 && t < 1 ? 1 : 0, dir: ex - p.x, q: Q(mix(p.x, ex, t) + bow, mix(p.y, ey, t) + bow) };
        }).sort((a, b) => a.q.y - b.q.y);
        its.forEach(({ p, mv, dir, q }) => man(ctx, q.x, q.y, clamp(1.35 * q.s ** 0.7, 0.9, 2.1), f, p.k * 1.9, mv, mv ? dir : -1, p.foreign ? FOREIGNER : DEFENDER));
        const h = P(28.9565, 41.0262), l = P(28.9210, 41.0135);
        text(ctx, "Harbour wall", h.x + 34, h.y - 26, 48, { a: fade(f, harb, 9) });
        text(ctx, "Land wall", l.x - 44, l.y, 48, { a: fade(f, some - 30, 12), align: "right" });
      }} />
  );
};

// ------------------------------------------------------------------ s33 the disputed route

const S33: React.FC<RowProps> = ({ f, dur, row }) => {
  const cp = useMemo(cityPaths, []);
  const lg = useMemo(() => mkPath("city", ROUTE_LONG), []);
  const sh = useMemo(() => mkPath("city", ROUTE_SHORT), []);
  const cleared = at(row, "The ground"), track = at(row, "the track"), roll = at(row, "greased"), dont = at(row, "We don't"), exact = at(row, "exact"), one = at(row, "one mile"), three = at(row, "to three");
  const keys: Key[] = [
    [0, 28.9905, 41.0325, 1.7, 48, -6], [cleared, 28.985, 41.0345, 1.55, 47, -4], [track + 20, 28.9725, 41.0362, 2.0, 50, 0], [dont - 6, 28.9735, 41.0355, 1.75, 49, 2], [exact + 10, 28.9825, 41.0335, 1.12, 42, 0], [dur, 28.984, 41.0335, 1.17, 42, -2],
  ];
  const dash = { dash: [22, 16], off: -f * 0.7 };
  return (
    <Stage map="city" keys={keys} f={f} seed={6}
      draw={(ctx, P, Q) => {
        drawCity(ctx, P, Q, cp, f, { chain: 1 });
        // the last slope, which both suggested routes share: cleared earth, then greased timbers
        const cl = prog(f, cleared, cleared + 44), n = 40, lo = 0.70;
        strokePath(ctx, Q, lg, lo, mix(lo, 1, cl), "rgba(116,82,48,.55)", 34); strokePath(ctx, Q, lg, lo, mix(lo, 1, cl), "rgba(196,158,104,.75)", 24);
        for (let i = 0; i < n; i++) {
          const t = clamp(prog(f, track, roll + 26, EASE_IN_OUT) * n - i); if (t <= 0) continue;
          const q = along(lg, mix(lo + 0.004, 0.992, i / n) * lg.len), w = 7;
          const a = Q(q.x - q.ty * w, q.y + q.tx * w, 1 + (1 - t) * 8), b = Q(q.x + q.ty * w, q.y - q.tx * w, 1 + (1 - t) * 8);
          ctx.save(); ctx.globalAlpha = t; ctx.lineWidth = 7; ctx.strokeStyle = "#1D120A"; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); ctx.lineWidth = 4.4; ctx.strokeStyle = "#A97843"; ctx.stroke();
          const g = clamp((f - roll) / 14 - i * 0.05); ctx.globalAlpha = t * g * 0.85; ctx.lineWidth = 1.6; ctx.strokeStyle = "#FFF1C4"; ctx.beginPath(); ctx.moveTo(mix(a.x, b.x, 0.15), mix(a.y, b.y, 0.15) - 1.4); ctx.lineTo(mix(a.x, b.x, 0.7), mix(a.y, b.y, 0.7) - 1.4); ctx.stroke(); ctx.restore();
        }
        const wa = fade(f, cleared - 6, 14, dont + 26, 24);
        for (let i = 0; i < 26; i++) { const q = along(lg, mix(lo, 0.98, (i + rnd(i)) / 26) * lg.len), sd = i % 2 ? 1 : -1, o = 13 + 5 * rnd(i + 31), p = Q(q.x - q.ty * o * sd, q.y + q.tx * o * sd); man(ctx, p.x, p.y, 0.62 * p.s, f, i * 1.7, 0.15, sd, { ...OTTOMAN, tool: "axe", coat: ["#A3231F", "#8C4A2F", "#6B5A3A"][i % 3] }, wa); }
        // two suggested routes
        const l = prog(f, exact - 6, exact + 34, EASE_IN_OUT), s = prog(f, exact - 14, exact + 14, EASE_IN_OUT);
        for (const [R, t, col] of [[lg, l, "#FFD27A"], [sh, s, "#FF9A7A"]] as const) { strokePath(ctx, Q, R, 0, t, "rgba(18,11,7,.75)", 14); strokePath(ctx, Q, R, 0, t, col, 7, dash); }
        // light galleys lying off the Bosporus shore
        for (let i = 0; i < 9; i++) { const p = P(28.9905 + 0.0032 * (i % 5) + 0.0012 * Math.floor(i / 5), 41.0302 + 0.0011 * (i % 5) - 0.0021 * Math.floor(i / 5)); galley(ctx, p.x + Math.sin(f * 0.02 + i) * 3, p.y, 0.95 * clamp(p.s, 0.7, 1.7), f + i * 11, -1, { flag: C.red, oars: 0.8, wake: 0.6 }); }
        const q1 = along(sh, 0.45 * sh.len), q3 = along(lg, 0.40 * lg.len), p1 = Q(q1.x, q1.y), p3 = Q(q3.x, q3.y);
        const o = fade(f, one, 9), t3 = fade(f, three, 9);
        text(ctx, "about 1 mile", p1.x + 64, p1.y + 30, 44, { a: o, color: "#FFC7B0" });
        text(ctx, "up to 3 miles", p3.x + 6, p3.y - 40, 44, { a: t3, color: "#FFE2A6", align: "center" });
        const wl = P(28.9630, 41.0345), gl = P(28.9752, 41.0242), bl = P(29.0035, 41.0255);
        text(ctx, "GOLDEN HORN", Math.max(300, P(28.9585, 41.0290).x), P(28.9585, 41.0290).y, 40, { a: 1 * fade(f, exact, 16), italic: true, align: "center", track: 5, color: "#D8E8E2" });
        text(ctx, "Pera", gl.x + 4, gl.y + 48, 42, { a: fade(f, exact + 4, 14), align: "center" });
        text(ctx, "BOSPORUS", bl.x, bl.y, 42, { a: 1 * fade(f, 6, 16), italic: true, align: "center", track: 8, color: "#D8E8E2" });
        void wl;
      }}>
      <Stamp f={f} a={atEnd(row, "exact")} />
      <Note a={fade(f, exact + 20, 16)}>Routes suggested by later historians. Distances from the accounts.</Note>
    </Stage>
  );
};
const Stamp: React.FC<{ f: number; a: number }> = ({ f, a }) => {
  if (f < a) return null;
  const t = EASE_OUT(clamp((f - a) / 9));
  return (
    <div style={{ position: "absolute", left: 104, top: 118, transform: `rotate(-6deg) scale(${mix(1.9, 1, t) + (f - a) * 0.0002})`, opacity: clamp((f - a + 1) / 4), border: `7px solid ${C.red}`, borderRadius: 10, padding: "12px 30px", color: C.red, background: "rgba(239,227,200,.93)", boxShadow: "0 12px 34px rgba(10,6,4,.5)", fontFamily: SANS, fontWeight: 800, fontSize: 58, letterSpacing: 5 }}>ROUTE DISPUTED</div>
  );
};

// ------------------------------------------------------------------ s37 the empty Aegean

const S37: React.FC<RowProps> = ({ f, dur, row }) => {
  const path = useMemo(() => mkPath("aegean", SEARCH), []);
  const west = useMemo(() => mkPath("aegean", WEST_IDEA), []);
  const nothing = at(row, "nothing"), man1 = at(row, "One man"), fallen = at(row, "fallen"), safe = at(row, "somewhere safe"), others = at(row, "The others"), emp = at(row, "The emperor");
  const T = 0.52;
  const t = f < man1 ? mix(0.03, 0.46, 0.35 * (f / man1) + 0.65 * EASE_IN_OUT(f / man1)) : mix(0.46, T, 0.35 * ((f - man1) / (others - man1)) + 0.65 * EASE_OUT(clamp((f - man1) / (others - man1))));
  const back = prog(f, others + 6, dur + 40, EASE_IN_OUT);
  const d = f < others + 6 ? t : mix(T, 1, back);
  const q = along(path, d * path.len);
  const hub = invMap("aegean", ...(() => { const k = along(path, 0.50 * path.len); return [k.x, k.y] as XY; })());
  const keys: Key[] = [
    [0, 25.75, 39.55, 1.15, 42, -4], [nothing, 25.4, 38.6, 0.80, 36, 0], [man1 + 34, hub[0], hub[1], 1.75, 46, 4], [others, hub[0] + 0.1, hub[1] + 0.05, 1.6, 44, 2], [dur, 25.9, 38.95, 0.86, 36, -2],
  ];
  const isl: [number, number, number][] = [[25.25, 39.9, 0.05], [26.2, 39.2, 0.14], [26.02, 38.4, 0.25], [24.9, 37.85, 0.36], [25.5, 37.07, 0.45]];
  return (
    <Stage map="aegean" keys={keys} f={f} seed={7}
      draw={(ctx, P, Q) => {
        // wake: bright near the ship, dying away behind it
        const N = 36, tail = Math.max(0, d - 0.36);
        for (let i = 0; i < N; i++) { const a = mix(tail, d, i / N), b = mix(tail, d, (i + 1) / N); strokePath(ctx, Q, path, a, b, "#EAF4EE", mix(1, 3.4, i / N), { alpha: 0.75 * (i / N) ** 1.4 }); }
        // each island looked at: one ring, then nothing
        for (const [lo, la, td] of isl) {
          if (td < 0) continue;
          const seen = clamp((d - td) / 0.08); if (seen <= 0 || f > man1 + 40) continue;
          const m = toMap("aegean", lo, la); ring(ctx, Q, m[0], m[1], 30 + 60 * EASE_OUT(seen), "#FFE3A0", (1 - seen) * 0.9, 3.5);
        }
        strokePath(ctx, Q, west, 0, prog(f, safe - 16, safe + 14, EASE_IN_OUT), "#F2E7CB", 5, { dash: [14, 14], off: -f, alpha: 0.9 * (1 - prog(f, others, at(row, "disagreed") + 18)) });
        const g = fade(f, emp - 10, 26);
        if (g > 0) { strokePath(ctx, Q, path, d, 1, "#FFD27A", 5, { dash: [14, 14], off: -f, alpha: 0.9 * g }); }
        const p = Q(q.x, q.y), ahead = f < others + 14 ? along(path, Math.min(path.len, d * path.len + 6)) : along(path, Math.min(path.len, d * path.len + 6)), pa = Q(ahead.x, ahead.y);
        galley(ctx, p.x, p.y, 1.05 * clamp(p.s ** 0.6, 0.85, 1.5), f, pa.x >= p.x - 0.2 ? 1 : -1, { sail: 1, oars: 0.7, wake: 0.8, flag: C.red });
        text(ctx, "AEGEAN SEA", P(24.75, 38.92).x, P(24.75, 38.92).y, 50, { a: 0.95 * fade(f, 0, 20, man1 + 30), italic: true, align: "center", track: 12, color: "#D8E8E2" });
        const dl = P(26.35, 40.12); text(ctx, "to Constantinople", dl.x + 30, Math.max(130, dl.y), 40, { a: g, color: "#FFE2A6" });
      }}>
      <Note a={fade(f, 24, 16)}>Barbaro does not name the islands. Route shown as an example.</Note>
      <Fact a={fade(f, nothing, 8, man1 + 20, 14)} big="No fleet" y={820} size={104} />
    </Stage>
  );
};

// ------------------------------------------------------------------ s59 the city fills again

const COM = ["#6FD6B0", "#7FB2FF", "#FFD45E", "#FF8A5C", "#EBDDF2"] as const; // Muslims, Greeks, Jews, Armenians, others
const glowSprite = (() => {
  const cache: Record<string, HTMLCanvasElement> = {};
  return (col: string) => {
    if (cache[col]) return cache[col];
    const c = document.createElement("canvas"); c.width = c.height = 48; const x = c.getContext("2d")!;
    const g = x.createRadialGradient(24, 24, 0, 24, 24, 24);
    g.addColorStop(0, "#fff"); g.addColorStop(0.12, col); g.addColorStop(0.3, col + "88"); g.addColorStop(1, col + "00");
    x.fillStyle = g; x.fillRect(0, 0, 48, 48); return (cache[col] = c);
  };
})();
const WARM = "#FFC477";

/** A line up the middle of the Golden Horn: lights north of it are in Pera. */
const peraY = (x: number): number => (x < 1850 ? -1 : toMap("city", 28.97, 41.0205)[1]);

const S59: React.FC<RowProps> = ({ f, dur, row }) => {
  const cp = useMemo(cityPaths, []);
  const roadIn = useMemo(() => mkPath("city", [...ROAD_CITY].reverse() as LL[]), []);
  const choice = at(row, "Some settlers"), many = at(row, "Many were"), hs = at(row, "Hagia Sophia"), mosque = at(row, "became a"), gr = at(row, "The Greeks"), pat = at(row, "patriarch"), hal = at(row, "Haleel"), exe = at(row, "executed"), y78 = at(row, "By1478"), hh = at(row, "sixteen thousand"), hhE = atEnd(row, "households"), alive = at(row, "It was alive"), diff = at(row, "different city");
  const cw = [at(row, "Muslims"), at(row, "Greeks", 2), at(row, "Jews"), at(row, "Armenians")]; cw.push(cw[3] + 20); // "Others" follows the last named community
  const keys: Key[] = [
    [0, 28.952, 41.014, 0.92, 42, -6], [choice, 28.940, 41.0165, 1.2, 46, -2], [many + 30, 28.946, 41.0155, 1.15, 45, 2], [hs + 12, 28.977, 41.0093, 2.0, 49, 6],
    [gr - 4, 28.9752, 41.0102, 2.25, 51, 3], [pat + 48, 28.958, 41.0170, 1.72, 48, 0], [hal, 28.957, 41.0160, 1.35, 46, -3], [y78, 28.956, 41.0155, 1.05, 44, -3],
    [hh, 28.955, 41.0170, 0.78, 38, 0], [alive, 28.955, 41.0165, 0.84, 40, 2], [dur, 28.955, 41.0160, 0.76, 38, 4],
  ];
  // share of the lights lit: slow through the years, then the count
  const share = f < y78 ? 0.05 + 0.33 * prog(f, 0, y78, (t) => t) : mix(0.38, 1, prog(f, y78, hhE - 6, EASE_IN_OUT));
  const count = Math.round(16324 * prog(f, y78 + 20, hhE - 4, EASE_IN_OUT));
  const dim = fade(f, hal, 20, y78 + 10, 26);
  const night = mix(0.60, 0.50, prog(f, alive, dur)) + 0.14 * dim;
  const byCom = fade(f, cw[0] - 6, 12);
  const names = ["Muslims", "Greeks", "Jews", "Armenians", "Others"];
  return (
    <Stage map="city" keys={keys} f={f} night={night} seed={8}
      draw={(ctx, P, Q) => {
        ctx.save(); ctx.filter = "none";
        drawCity(ctx, P, Q, cp, f, { minaret: prog(f, mosque, mosque + 34), lit: f >= hs ? 1 : 0 });
        ctx.restore();
        // dusk over the drawn walls as well
        ctx.save(); ctx.globalCompositeOperation = "source-atop"; ctx.fillStyle = `rgba(20,20,44,${0.42 + 0.12 * dim})`; ctx.fillRect(0, 0, W, H); ctx.restore();
        ctx.save(); ctx.globalCompositeOperation = "lighter";
        const n = LIGHTS.length / 3, zoomK = clamp(P(...PLACES.sophia).s, 0.6, 2.2);
        for (let i = 0; i < n; i++) {
          const ord = rnd(i * 1.37 + 5); const on = clamp((share - ord) * 26); if (on <= 0) continue;
          const c = LIGHTS[i * 3 + 2], p = Q(LIGHTS[i * 3], LIGHTS[i * 3 + 1]);
          if (p.x < -30 || p.x > W + 30 || p.y < -30 || p.y > H + 30) continue;
          const said = c < 4 ? fade(f, cw[c], 9) : fade(f, cw[3] + 20, 12);
          const hot = c < 4 ? fade(f, cw[c], 7, cw[c] + 34, 20) : 0;
          const tw = 0.78 + 0.22 * Math.sin(f * (0.05 + 0.06 * rnd(i + 9)) + i);
          const pop = 1 + 1.2 * (1 - on) + 0.75 * hot;
          const r = 9.5 * zoomK ** 0.7 * pop;
          const pera = LIGHTS[i * 3 + 1] < peraY(LIGHTS[i * 3]) ? 0.5 : 1; // Pera is so dense that the lights would burn out
          const base = on * tw * (1 - 0.45 * dim) * pera;
          if (said < 1) { ctx.globalAlpha = base * (1 - said) * (byCom ? mix(1, 0.4, byCom) : 1); ctx.drawImage(glowSprite(WARM), p.x - r, p.y - r, 2 * r, 2 * r); }
          if (said > 0) { ctx.globalAlpha = Math.min(1, base * said * 1.15); ctx.drawImage(glowSprite(COM[c]), p.x - r, p.y - r, 2 * r, 2 * r); }
        }
        ctx.restore();
        // people arriving: a few by choice, then many under guard
        const pa = fade(f, choice - 6, 14, hs + 24, 26);
        if (pa > 0) {
          const row2 = (k: number, s0: number, off: number, L: Look, spd: number) => { const d = (f - s0) * spd - k * 21; if (d < 0 || d > roadIn.len) return; const q = along(roadIn, d), p = Q(q.x - q.ty * off, q.y + q.tx * off); man(ctx, p.x, p.y, 1.5 * p.s, f, k * 1.7, 1, 1, L, pa * clamp(d / 30)); };
          const COATS = ["#4F7F74", "#B07B3A", "#7E5A8C", "#A34A34", "#4E6FA0"];
          for (let k = 0; k < 7; k++) row2(k * 2.1, choice - 150, -6, { coat: COATS[k % 5], trim: "#E5CC98", hat: k % 2 ? "cap" : "turban", tool: "pack" }, 1.9);
          for (let k = 0; k < 26; k++) row2(k * 0.95, many - 70, k % 2 ? 5 : 14, k % 7 === 0 ? { ...OTTOMAN, tool: "spear" } : { coat: COATS[(k * 3) % 5], trim: "#E5CC98", hat: k % 3 ? "cap" : "none", tool: "pack" }, 2.1);
        }
        const h = P(...PLACES.sophia);
        place(ctx, { x: h.x, y: h.y - 74 * h.s * 0.5, s: 1 }, "Hagia Sophia", fade(f, hs, 9, gr + 14, 16), { size: 62, dx: 90, dy: -60, sub: f >= mosque ? "became a mosque" : undefined });
      }}>
      <Scrim a={0.9} />
      <Fact a={fade(f, choice, 9, many, 9)} big="Some by choice" size={76} y={870} />
      <Fact a={fade(f, many, 9, hs, 10)} big="Many by order" size={76} y={870} />
      <Fact a={fade(f, pat - 4, 9, hal, 10)} big="A Greek patriarch" small={f >= at(row, "under the sultan's") ? "under the sultan's rule" : undefined} size={76} y={846} />
      <Fact a={fade(f, hal, 9, y78, 12)} big="Halil Pasha" small={f >= exe ? "executed in 1453" : "he had wanted peace"} size={76} y={846} color="#F1C9BC" />
      <Fact a={fade(f, y78, 9)} big={f < y78 + 20 ? "1478" : count.toLocaleString("en-US")} small={f < y78 + 20 ? undefined : "households in 1478, city and suburb"} size={120} y={756} />
      <div style={{ position: "absolute", right: 96, top: 120, textAlign: "left" }}>
        {names.map((nm, i) => { const a = fade(f, cw[i], 8); return (
          <div key={nm} style={{ opacity: a, transform: `translateX(${(1 - a) * 24}px)`, display: "flex", alignItems: "center", gap: 20, marginBottom: 16, fontFamily: SERIF, fontWeight: 700, fontSize: 52, color: C.cream, textShadow: "0 0 18px #0c0805, 0 2px 6px #0c0805" }}>
            <span style={{ width: 24, height: 24, borderRadius: 24, background: COM[i], boxShadow: `0 0 22px 6px ${COM[i]}` }} />{nm}
          </div>); })}
      </div>
      <Note a={fade(f, y78 + 30, 16)}>One light = about 10 households. Positions are illustrative: the source gives totals only.</Note>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 55%, rgba(255,190,110,.16), rgba(255,190,110,0) 60%)", opacity: prog(f, alive, diff + 10) }} />
    </Stage>
  );
};

export const mapRows: RowMap = { s06: S06, s11: S11, s15: S15, s19: S19, s24: S24, s33: S33, s35: S35, s37: S37, s59: S59 };
