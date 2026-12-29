// LF04 maps: s10, s18, s26, s56, s60 and the labels over s35's camp plan (owner: maps agent). One idea per map, one camera idea per map:
// s10 low view toward the mountains; s18 flat travel along the frozen river; s26 close to wide on the crossing; s56 high and still; s60 a flat political plan.
import React, { useLayoutEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, cancelRender, continueRender, delayRender } from "remotion";
import { at, C as PAL, EASE_IN_OUT, EASE_OUT, fade, H, mix, prog, rnd, Row, RowMap, RowProps, SANS, SERIF, W } from "./types";
import { ADRIANOPLE, BANK, CROSSING, DISTRICTS, HELP_1448, HOME, ICE, MAPS, NICOPOLIS, RADU_POST, RIVER_AT, TARGOVISTE, TURNU } from "./mapdata";
import { along, asset, clamp, Ctx, FILL, galley, Key, loadPixels, Look, man, mkPath, place, Proj, ProjXY, Pt, ring, shadow, Stage, strokePath, TAU, text, toMap } from "./mapkit";

const C = { ...PAL, cream: PAL.parchment, ink: "#1D1A16" };
const CLOTH = ["#A3231F", "#8C4A2F", "#B5452F", "#7A2A22"];
const TURK = (i: number): Look => ({ coat: CLOTH[Math.floor(rnd(i * 3.7) * 4)], trim: C.gold, hat: rnd(i) < 0.8 ? "turban" : "helm", tool: i % 3 === 0 ? "spear" : "none" });
const VLACH = (i: number): Look => ({ coat: ["#3E5A41", "#4B6A47", "#2F4A38"][i % 3], trim: "#C9B27A", hat: "cap", tool: i % 2 ? "spear" : "none" });
const HALO = "0 0 6px #0b0d13, 0 0 14px #0b0d13, 0 0 30px rgba(11,13,19,.9), 0 2px 4px #0b0d13";

// ------------------------------------------------------------------ drawing

/** Horse and rider, about 34 units tall, feet at (x, y). */
const rider = (ctx: Ctx, x: number, y: number, s: number, f: number, phase: number, moving: number, face: number, coat: string, horse: string, alpha = 1, torch = false) => {
  if (alpha <= 0.01) return;
  ctx.save(); ctx.translate(x, y); ctx.globalAlpha = alpha; ctx.scale(s, s); shadow(ctx, 14, 3.4); ctx.scale(face < 0 ? -1 : 1, 1);
  const g = f * 0.5 + phase, b = Math.sin(g) * 1.5 * moving, r = Math.cos(g) * 0.05 * moving;
  ctx.translate(0, b - 1.5 * moving); ctx.rotate(r);
  ctx.strokeStyle = horse; ctx.lineWidth = 2.6; ctx.beginPath();
  for (const [lx, d] of [[-10.4, 0], [-8, 0.7], [7, 2.6], [9.6, 3.3]] as const) { const q = Math.sin(g + d) * 6 * moving; ctx.moveTo(lx, -9); ctx.lineTo(lx + q * 0.45, -4.6); ctx.lineTo(lx + q, 0.6 - Math.max(0, Math.cos(g + d)) * 3 * moving); } ctx.stroke();
  ctx.fillStyle = horse; ctx.strokeStyle = "#120C08"; ctx.lineWidth = 1.1;
  // body, thick arched neck, long head pointing forward and down, ears, mane
  ctx.beginPath(); ctx.moveTo(-13, -14); ctx.quadraticCurveTo(-9, -18.4, -3, -16.6); ctx.quadraticCurveTo(3, -15.6, 7, -17.4); ctx.quadraticCurveTo(10, -23.6, 15.4, -26);
  ctx.lineTo(16.4, -28.4); ctx.lineTo(17.6, -25.8); ctx.quadraticCurveTo(21, -23, 24.4, -18.4); ctx.quadraticCurveTo(24.2, -16.2, 21.8, -16.6); ctx.quadraticCurveTo(18.6, -19, 16.6, -19.4);
  ctx.quadraticCurveTo(13.6, -14, 11.6, -10.6); ctx.quadraticCurveTo(6, -6.4, -2, -7.4); ctx.quadraticCurveTo(-9, -6.6, -12, -8.4); ctx.quadraticCurveTo(-14.6, -11, -13, -14); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = "rgba(255,226,180,.28)"; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(-10, -15.4); ctx.quadraticCurveTo(-4, -16, 6, -15.4); ctx.stroke();
  ctx.strokeStyle = "#0E0907"; ctx.lineWidth = 2.6; ctx.beginPath(); ctx.moveTo(6.4, -18.4); ctx.quadraticCurveTo(9.6, -24, 14.6, -26.4); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(-13, -13.4); ctx.quadraticCurveTo(-18 - 3 * moving, -13 - 2 * moving + b, -17.5 - 4 * moving, -4 - 6 * moving); ctx.lineWidth = 3; ctx.stroke();
  ctx.fillStyle = coat; ctx.strokeStyle = "#120C08"; ctx.lineWidth = 1.1;
  ctx.beginPath(); ctx.moveTo(-5, -14); ctx.lineTo(-3.4, -26); ctx.lineTo(3, -26); ctx.lineTo(4, -12); ctx.lineTo(3, -7); ctx.lineTo(-1, -8); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(-3.4, -25.5); ctx.quadraticCurveTo(-10, -20, -11 - 3 * moving, -14 + b); ctx.lineTo(-5, -14); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#D0A07A"; ctx.beginPath(); ctx.arc(0.2, -29, 3.1, 0, TAU); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#4A2F1D"; ctx.beginPath(); ctx.ellipse(0, -31, 4.2, 2.4, 0, Math.PI, TAU); ctx.fill(); ctx.stroke();
  if (torch) { ctx.strokeStyle = "#2A1A10"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(3, -23); ctx.lineTo(9, -34); ctx.stroke(); }
  ctx.restore();
  if (torch) glow(ctx, x + 9 * s * (face < 0 ? -1 : 1), y - 36 * s, 17 * s, alpha, f + phase * 20);
};

const sprite = (() => { let c: HTMLCanvasElement | null = null; return () => { if (c) return c; c = document.createElement("canvas"); c.width = c.height = 128; const x = c.getContext("2d")!; const g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, "rgba(255,236,176,1)"); g.addColorStop(0.14, "rgba(255,190,96,.85)"); g.addColorStop(0.4, "rgba(226,118,50,.34)"); g.addColorStop(1, "rgba(200,70,20,0)"); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return c; }; })();
/** Warm light, flickering by frame. */
const glow = (ctx: Ctx, x: number, y: number, r: number, a: number, f: number) => {
  if (a <= 0.01) return;
  const k = 1 + 0.1 * Math.sin(f * 0.61) + 0.06 * Math.sin(f * 1.37);
  ctx.save(); ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = Math.min(1, a) * (0.9 + 0.1 * Math.sin(f * 0.9)); ctx.drawImage(sprite(), x - r * k, y - r * k, 2 * r * k, 2 * r * k); ctx.restore();
};
/** Soft dark stain, lying on the ground. */
const stain = (ctx: Ctx, p: Pt, rx: number, ry: number, a: number, col = "10,10,14") => {
  if (a <= 0.01) return;
  ctx.save(); ctx.translate(p.x, p.y); ctx.scale(1, ry / rx); const g = ctx.createRadialGradient(0, 0, 0, 0, 0, rx); g.addColorStop(0, `rgba(${col},${a})`); g.addColorStop(0.45, `rgba(${col},${a * 0.72})`); g.addColorStop(1, `rgba(${col},0)`); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, rx, 0, TAU); ctx.fill(); ctx.restore();
};
/** Cluster of small houses; dark 0..1 turns them into black shells. */
const hamlet = (ctx: Ctx, p: Pt, k: number, seed: number, dark: number, big = false) => {
  const n = big ? 9 : 6; const its = Array.from({ length: n }, (_, i) => ({ x: (rnd(seed + i * 1.7) - 0.5) * (big ? 74 : 54), y: (rnd(seed + i * 2.9 + 5) - 0.5) * (big ? 26 : 19), w: 9 + rnd(seed + i) * 4 })).sort((a, b) => a.y - b.y);
  ctx.save(); ctx.translate(p.x, p.y); ctx.scale(k, k); ctx.lineWidth = 1.1; ctx.strokeStyle = "#120E0C";
  const m = (a: number[], b: number[]) => `rgb(${a.map((v, i) => Math.round(mix(v, b[i], dark))).join(",")})`;
  for (const h of its) {
    const hh = mix(1, 0.62, dark);
    ctx.fillStyle = m([214, 196, 164], [34, 30, 30]); ctx.beginPath(); ctx.rect(h.x - h.w / 2, h.y - 7 * hh, h.w, 7 * hh); ctx.fill(); ctx.stroke();
    ctx.globalAlpha = 1 - dark; ctx.fillStyle = "#E9EDF0"; ctx.beginPath(); ctx.moveTo(h.x - h.w * 0.66, h.y - 6.6); ctx.lineTo(h.x, h.y - 14.5); ctx.lineTo(h.x + h.w * 0.66, h.y - 6.6); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.globalAlpha = 1;
  }
  if (big && dark < 1) { ctx.globalAlpha = 1 - dark; ctx.fillStyle = "#CDBE9F"; ctx.beginPath(); ctx.rect(-5, -30, 10, 26); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(-7, -30); ctx.lineTo(0, -40); ctx.lineTo(7, -30); ctx.closePath(); ctx.fillStyle = "#E9EDF0"; ctx.fill(); ctx.stroke(); ctx.globalAlpha = 1; }
  ctx.restore();
};
/** Small walled town for Adrianople. */
const town = (ctx: Ctx, p: Pt, k: number, a: number, lit: number) => {
  if (a <= 0.01) return;
  ctx.save(); ctx.translate(p.x, p.y); ctx.scale(k, k); ctx.globalAlpha = a; ctx.strokeStyle = "#1D120A"; ctx.lineWidth = 1.3; ctx.fillStyle = "rgba(12,8,6,.45)"; ctx.beginPath(); ctx.ellipse(6, 3, 48, 12, 0, 0, TAU); ctx.fill();
  const box = (x: number, w: number, h: number, c: string) => { ctx.fillStyle = c; ctx.beginPath(); ctx.rect(x, -h, w, h); ctx.fill(); ctx.stroke(); };
  for (const mx of [-22, 20]) { box(mx, 4, 50, "#EFE3C8"); ctx.fillStyle = "#59636B"; ctx.beginPath(); ctx.moveTo(mx - 1, -50); ctx.lineTo(mx + 2, -62); ctx.lineTo(mx + 5, -50); ctx.closePath(); ctx.fill(); ctx.stroke(); }
  box(-15, 32, 22, "#D9A37C"); ctx.fillStyle = "#8D9AA2"; ctx.beginPath(); ctx.arc(1, -22, 15, Math.PI, 0); ctx.closePath(); ctx.fill(); ctx.stroke();
  box(-40, 82, 13, "#C9B48C"); for (let i = -40; i < 42; i += 8) box(i, 4, 17, "#D8C5A0"); ctx.fillStyle = lit ? "#FFE1A0" : "#3A2416"; for (const x of [-28, -12, 6, 24]) ctx.fillRect(x, -8, 4, 6);
  ctx.restore();
};
/** Open medieval crown, centre of the band at (x, y), 100 units wide. line = only an outline (a claim, not yet a throne). */
const crown = (ctx: Ctx, x: number, y: number, k: number, ang: number, a: number, o: { line?: boolean; glint?: number } = {}) => {
  if (a <= 0.01) return;
  ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(k, k); ctx.globalAlpha = a; ctx.lineJoin = "round";
  const body = () => { ctx.beginPath(); ctx.moveTo(-50, 12); ctx.lineTo(-54, -34); ctx.lineTo(-30, -10); ctx.lineTo(-24, -46); ctx.lineTo(-9, -14); ctx.lineTo(0, -56); ctx.lineTo(9, -14); ctx.lineTo(24, -46); ctx.lineTo(30, -10); ctx.lineTo(54, -34); ctx.lineTo(50, 12); ctx.quadraticCurveTo(0, 26, -50, 12); ctx.closePath(); };
  if (o.line) { ctx.setLineDash([9, 7]); ctx.lineWidth = 7; ctx.strokeStyle = "rgba(12,10,8,.75)"; body(); ctx.stroke(); ctx.lineWidth = 3.4; ctx.strokeStyle = "#F2D592"; ctx.stroke(); ctx.restore(); return; }
  ctx.fillStyle = "#6E4F1C"; ctx.strokeStyle = "#20140A"; ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(0, 6, 50, 13, 0, 0, TAU); ctx.fill(); ctx.stroke();
  const g = ctx.createLinearGradient(-54, 0, 54, 0); g.addColorStop(0, "#8A6424"); g.addColorStop(0.28, "#F3D488"); g.addColorStop(0.5, "#C99A3C"); g.addColorStop(0.78, "#E6BE66"); g.addColorStop(1, "#7A5820");
  ctx.fillStyle = g; body(); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = "rgba(60,38,12,.8)"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(-51, -2); ctx.quadraticCurveTo(0, 12, 51, -2); ctx.stroke();
  ctx.strokeStyle = "#20140A"; ctx.lineWidth = 1.8; for (const [px, py, c] of [[-32, 8, "#A3231F"], [0, 13, "#3E6B4A"], [32, 8, "#A3231F"]] as const) { ctx.fillStyle = c; ctx.beginPath(); ctx.ellipse(px, py, 5.4, 4.6, 0, 0, TAU); ctx.fill(); ctx.stroke(); }
  for (const [px, py] of [[-54, -36], [-24, -48], [0, -59], [24, -48], [54, -36]]) { ctx.fillStyle = "#F6E2AE"; ctx.beginPath(); ctx.arc(px, py, 4.6, 0, TAU); ctx.fill(); ctx.stroke(); }
  ctx.restore();
  if (o.glint) glow(ctx, x, y - 14 * k, 120 * k, 0.55 * o.glint, 0);
};
const banner = (ctx: Ctx, p: Pt, k: number, f: number, col: string, a = 1) => {
  if (a <= 0.01) return;
  ctx.save(); ctx.translate(p.x, p.y); ctx.scale(k, k); ctx.globalAlpha = a; shadow(ctx, 8, 2.6); ctx.strokeStyle = "#20140A"; ctx.lineWidth = 3.2; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -74); ctx.stroke();
  ctx.fillStyle = C.gold; ctx.beginPath(); ctx.arc(0, -77, 3.6, 0, TAU); ctx.fill();
  const w = (u: number) => Math.sin(f * 0.13 - u * 3.2) * 3.4 * u; ctx.fillStyle = col; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(0, -73);
  for (let i = 1; i <= 8; i++) ctx.lineTo((i / 8) * 46, -73 + w(i / 8)); ctx.lineTo(37, -59 + w(0.8)); for (let i = 8; i >= 0; i--) ctx.lineTo((i / 8) * 46, -45 + w(i / 8)); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = C.gold; ctx.lineWidth = 2; ctx.beginPath(); for (let i = 0; i <= 8; i++) { const u = i / 8; if (i) ctx.lineTo(u * 44, -68 + w(u)); else ctx.moveTo(0, -68); } ctx.stroke(); ctx.restore();
};
/** Folded letter with a seal. */
const letter = (ctx: Ctx, x: number, y: number, k: number, ang: number, a: number) => {
  if (a <= 0.01) return;
  ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(k, k); ctx.globalAlpha = a; ctx.shadowColor = "rgba(8,10,16,.7)"; ctx.shadowBlur = 16; ctx.shadowOffsetY = 12; ctx.fillStyle = "#EFE3C8"; ctx.strokeStyle = "#3A2C1C"; ctx.lineWidth = 1.8; ctx.beginPath(); ctx.rect(-34, -21, 68, 42); ctx.fill(); ctx.shadowColor = "transparent"; ctx.stroke();
  ctx.fillStyle = "#DCCBA4"; ctx.beginPath(); ctx.moveTo(-34, -21); ctx.lineTo(0, 7); ctx.lineTo(34, -21); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#8E1F1B"; ctx.beginPath(); ctx.arc(0, 6, 8, 0, TAU); ctx.fill(); ctx.stroke(); ctx.restore();
};

// ------------------------------------------------------------------ washes

/** Colour of Wallachia, district by district. grow/turn: 0..1 per district. */
const DistrictWash: React.FC<{ grow: (i: number) => number; turn: (i: number) => number; lines: number; k?: number }> = ({ grow, turn, lines, k = 1 }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const [px, setPx] = useState<ImageData | null>(null);
  const [handle] = useState(() => delayRender("districts"));
  useLayoutEffect(() => { loadPixels(asset("wal_districts.png")).then(setPx).catch(cancelRender); }, []);
  useLayoutEffect(() => {
    const ctx = ref.current?.getContext("2d");
    if (!px || !ctx) return;
    const out = ctx.createImageData(px.width, px.height), s = px.data, d = out.data;
    const G = DISTRICTS.map((_, i) => grow(i) * 1.12 * 255), T = DISTRICTS.map((_, i) => turn(i) * 1.12 * 255);
    for (let i = 0; i < s.length; i += 4) {
      const n = Math.round(s[i] / 14) - 1;
      if (n < 0) continue;
      const g = s[i + 1], a = clamp((G[n] - g) / 26); if (a <= 0) continue;
      const t = clamp((T[n] - g) / 26), front = t > 0 && T[n] < 285 ? clamp(1 - (T[n] - g) / 46) : 0, b = (s[i + 2] / 255) * lines;
      d[i] = mix(mix(48, 158, t), 255, front * 0.55) * (1 - b * 0.55); d[i + 1] = mix(mix(94, 34, t), 176, front * 0.55) * (1 - b * 0.55); d[i + 2] = mix(mix(62, 30, t), 96, front * 0.4) * (1 - b * 0.55);
      d[i + 3] = 255 * a * k * mix(mix(0.5, 0.56, t), 0.9, Math.max(b, front * 0.5));
    }
    ctx.putImageData(out, 0, 0); continueRender(handle);
  });
  const m = MAPS.wal;
  return <canvas ref={ref} width={Math.floor(m.w / 3)} height={Math.floor(m.h / 3)} style={{ ...FILL, width: m.w, height: m.h }} />;
};
/** s56: everything but Wallachia sinks into the dark, Wallachia keeps its light. */
const AloneInLight: React.FC<{ green: number; dark: number; gold: number }> = ({ green, dark, gold }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const [px, setPx] = useState<ImageData | null>(null);
  const [handle] = useState(() => delayRender("wallachia"));
  useLayoutEffect(() => { loadPixels(asset("wide_wallachia.png")).then(setPx).catch(cancelRender); }, []);
  useLayoutEffect(() => {
    const ctx = ref.current?.getContext("2d");
    if (!px || !ctx) return;
    const out = ctx.createImageData(px.width, px.height), s = px.data, d = out.data;
    for (let i = 0; i < s.length; i += 4) {
      const m = s[i] / 255, rim = s[i + 1] / 255, halo = s[i + 2] / 255;
      if (m > 0.5) { d[i] = mix(56, 214, gold * 0.62 + rim * 0.3 * green); d[i + 1] = mix(104, 178, gold * 0.62 + rim * 0.4 * green); d[i + 2] = mix(66, 92, gold * 0.5); d[i + 3] = 255 * (green * (0.42 + 0.3 * rim) * (1 - 0.25 * gold)); }
      else { d[i] = mix(9, 92, halo * gold); d[i + 1] = mix(11, 66, halo * gold); d[i + 2] = mix(18, 30, halo * gold); d[i + 3] = 255 * dark * (1 - 0.5 * halo); }
    }
    ctx.putImageData(out, 0, 0); continueRender(handle);
  });
  const m = MAPS.wide;
  return <canvas ref={ref} width={Math.floor(m.w / 3)} height={Math.floor(m.h / 3)} style={{ ...FILL, width: m.w, height: m.h }} />;
};

// ------------------------------------------------------------------ text

const Big: React.FC<{ a: number; children: React.ReactNode; small?: string; x?: number; y: number; size?: number; color?: string; right?: boolean; italic?: boolean }> = ({ a, children, small, x = 96, y, size = 92, color = C.cream, right, italic }) =>
  a <= 0.004 ? null : (
    <div style={{ position: "absolute", [right ? "right" : "left"]: x, top: y, opacity: a, transform: `translateY(${(1 - a) * 16}px)`, textAlign: right ? "right" : "left", textShadow: HALO, whiteSpace: "nowrap" }}>
      <div style={{ fontFamily: SERIF, fontWeight: 700, fontStyle: italic ? "italic" : undefined, fontSize: size, lineHeight: 1.04, color, fontVariantNumeric: "lining-nums" }}>{children}</div>
      {small ? <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 36, color: "#EADFC4", marginTop: 6 }}>{small}</div> : null}
    </div>
  );
const Scrim: React.FC<{ a: number; at: string; w?: number; h?: number }> = ({ a, at: pos, w = 60, h = 60 }) => <AbsoluteFill style={{ opacity: a, background: `radial-gradient(ellipse ${w}% ${h}% at ${pos}, rgba(11,13,19,.84), rgba(11,13,19,.5) 45%, rgba(11,13,19,0) 100%)` }} />;
const Small: React.FC<{ a: number; children: React.ReactNode; right?: boolean }> = ({ a, children, right }) => <div style={{ position: "absolute", [right ? "right" : "left"]: 96, bottom: 64, opacity: a, fontFamily: SANS, fontWeight: 600, fontSize: 31, color: "#EADFC4", textShadow: HALO, whiteSpace: "nowrap" }}>{children}</div>;

// ------------------------------------------------------------------ s10: a country and a crown

const S10: React.FC<RowProps> = ({ f, dur, row }) => {
  const claim = at(row, "claim"), throne = at(row, "throne"), took = at(row, "took"), lasted = at(row, "lasted"), two = at(row, "two");
  const keys: Key[] = [[0, 25.35, 44.38, 0.645, 45, -3], [dur * 1.25, 25.42, 44.42, 0.715, 46, 2.9]];
  const route = useMemo(() => mkPath("wal", HELP_1448), []);
  return (
    <Stage map="wal" keys={keys} f={f} seed={1}
      plane={<DistrictWash grow={() => prog(f, 4, claim + 6, EASE_OUT)} turn={() => 0} lines={0} k={0.9 - 0.25 * prog(f, two, dur)} />}
      draw={(ctx, P) => {
        const Q = (x: number, y: number, h = 0) => { const n = 256 * 2 ** 10, m = MAPS.wal; const lon = ((x + m.x0) / n) * 360 - 180, lat = (Math.atan(Math.sinh(Math.PI * (1 - (2 * (y + m.y0)) / n))) * 180) / Math.PI; return P(lon, lat, h); };
        const m = P(24.55, 45.40), d = P(26.75, 43.76);
        text(ctx, "CARPATHIANS", m.x, m.y, 40, { a: fade(f, 10, 16), align: "center", track: 12, color: "#F4EEDF" });
        text(ctx, "DANUBE", d.x, d.y, 36, { a: fade(f, 18, 16), align: "center", track: 9, color: "#CFE4EA", italic: true });
        const w = P(24.62, 44.42); text(ctx, "WALLACHIA", w.x, w.y, 74, { a: fade(f, claim - 8, 14), align: "center", track: 12 });
        // the sultan's troops bring the claimant north, then go home again
        const t = P(...TARGOVISTE), head = mix(-10, route.len, prog(f, at(row, "1448") - 16, took + 2, EASE_IN_OUT));
        const its: { y: number; d: () => void }[] = [];
        for (let i = 0; i < 44; i++) {
          const q0 = head - 78 - Math.floor(i / 3) * 25 - (i % 3) * 5; if (q0 < 0) continue;
          const q = along(route, q0), sd = (i % 3) - 1, p = Q(q.x + sd * 25 + (rnd(i) - 0.5) * 8, q.y); its.push({ y: p.y, d: () => man(ctx, p.x, p.y, 1.55 * p.s, f, i * 1.7, f < took + 2 ? 1 : 0.1, 1, TURK(i), clamp(q0 / 30)) });
        }
        const v = along(route, head), vp = Q(v.x, v.y);
        if (head > 0) its.push({ y: vp.y, d: () => rider(ctx, vp.x, vp.y, 2.7 * vp.s, f, 0, f < took + 2 ? 0.8 : 0, 1, "#3E5A41", "#2B211B") });
        its.sort((a, b) => a.y - b.y).forEach((i) => i.d());
        // crown: an outline over the country, then gold on his head, then knocked away
        const hov = Math.sin(f * 0.09) * 5, hy = t.y - 165 + hov, seat = t.y - 34 * 2.7 * t.s - 12;
        crown(ctx, t.x, hy, 1.25, 0, fade(f, throne - 12, 14) * (1 - prog(f, took - 2, took + 3)), { line: true });
        if (f >= took - 3) {
          const drop = prog(f, took - 3, took + 6, (u) => u * u), sq = f > took + 6 ? Math.exp(-(f - took - 6) / 5) * Math.sin((f - took - 6) * 0.9) * 7 : 0;
          const wob = f > lasted ? Math.sin((f - lasted) * 0.55) * 0.05 * clamp((f - lasted) / 12) : 0, u = Math.max(0, f - two) / 22;
          const x = t.x + u * 760, y = mix(hy, seat, drop) + sq - 330 * u + 620 * u * u;
          crown(ctx, x, y, 1.25 * (1 + 0.1 * u), wob + u * 5.4, fade(f, took - 3, 3) * (1 - prog(f, two + 20, two + 27)), { glint: f > took + 4 ? Math.exp(-(f - took - 5) / 16) : 0 });
          if (f >= two && f < two + 9) { const k = (f - two) / 9; ctx.save(); ctx.globalAlpha = 1 - k; ctx.strokeStyle = "#FFE9B8"; ctx.lineWidth = 5; for (let i = 0; i < 7; i++) { const a = 2.2 + i * 0.32; ctx.beginPath(); ctx.moveTo(t.x + Math.cos(a) * (56 + 30 * k), seat + Math.sin(a) * (50 + 30 * k)); ctx.lineTo(t.x + Math.cos(a) * (80 + 70 * k), seat + Math.sin(a) * (74 + 70 * k)); ctx.stroke(); } ctx.restore(); }
        }
      }}>
      <Scrim a={fade(f, at(row, "In 1448"), 12)} at="0% 100%" w={46} h={52} />
      <Big a={fade(f, at(row, "1448"), 8)} y={800} size={128}>1448</Big>
      <Big a={fade(f, at(row, "about"), 8)} y={944} size={48}>about two months</Big>
    </Stage>
  );
};

// ------------------------------------------------------------------ s18: the far bank goes dark

const S18: React.FC<RowProps> = ({ f, dur, row }) => {
  const crossed = at(row, "crossed"), burned = at(row, "burned"), v2 = at(row, "village", 2), wrote = at(row, "wrote"), king = at(row, "King");
  const hit = BANK.map((_, i) => Math.round(mix(burned, v2 + 8, i / (BANK.length - 1))));
  const keys: Key[] = [[0, 24.70, 43.84, 0.56, 27, -1.2], [burned + 12, 24.81, 43.84, 0.55, 27, -0.7], [v2 + 16, 26.18, 43.94, 0.54, 28, 1], [dur, 26.24, 44.00, 0.53, 29, 1.6]];
  return (
    <Stage map="winter" keys={keys} f={f} seed={5} night={0.34}
      draw={(ctx, P) => {
        const lit = (i: number) => fade(f, hit[i], 5) * (1 - 0.82 * prog(f, hit[i] + 24, hit[i] + 80)), dark = (i: number) => prog(f, hit[i] + 6, hit[i] + 34);
        BANK.forEach((b, i) => { const p = P(b.at[0], b.at[1] - 0.05); stain(ctx, p, 250, 130, 0.78 * dark(i)); });
        const d = P(25.02, 43.80), wl = P(25.5, 44.22);
        text(ctx, "DANUBE", d.x, d.y, 34, { a: fade(f, at(row, "Danube") - 4, 10, burned + 50, 20), align: "center", track: 9, italic: true, color: "#D6E6EE" });
        text(ctx, "WALLACHIA", wl.x, wl.y, 50, { a: fade(f, 4, 14, wrote - 4, 12), align: "center", track: 12 });
        BANK.forEach((b, i) => {
          const p = P(...b.at), k = 1.15; hamlet(ctx, p, k, i * 17 + 3, dark(i), b.name === "Nicopolis" || b.name === "Silistra");
          for (let j = 0; j < 6; j++) { const h = 0.7 + 0.3 * Math.sin(f * 0.5 + j * 2 + i), fx = p.x + (j - 2.5) * 12 + (rnd(i * 5 + j) - 0.5) * 6, fy = p.y - 6 - rnd(i + j * 3) * 8; ctx.save(); ctx.globalAlpha = lit(i) * 0.95; ctx.fillStyle = j % 2 ? "#FFB44E" : "#F0812E"; ctx.beginPath(); ctx.moveTo(fx - 5, fy); ctx.quadraticCurveTo(fx - 6, fy - 11 * h, fx + 2 * Math.sin(f * 0.4 + j), fy - 24 * h); ctx.quadraticCurveTo(fx + 6, fy - 11 * h, fx + 5, fy); ctx.closePath(); ctx.fill(); ctx.restore(); glow(ctx, fx, fy - 8, 30, 0.32 * lit(i), f + j * 7); }
          glow(ctx, p.x, p.y - 6, 150, 0.4 * lit(i), f + i * 5);
          if (f > hit[i] + 4) for (let s = 0; s < 7; s++) { const u = ((f - hit[i]) / 80 + s / 7) % 1; if ((f - hit[i]) / 80 < 1 - s / 7 && u * 80 > f - hit[i]) continue; const g = p.x + (rnd(s + i) - 0.5) * 26 + u * 60; stain(ctx, { x: g, y: p.y - 14 - u * 130, s: 1 }, 14 + 34 * u, 13 + 28 * u, 0.4 * Math.sin(u * Math.PI) * clamp((f - hit[i]) / 20), "26,24,28"); }
        });
        // riders go over the ice in small bands
        const its: { y: number; d: () => void }[] = [];
        ICE.forEach(([a, b], i) => { for (let j = 0; j < 7; j++) {
          const t0 = crossed - 16 + (i * 5) % 17 + j * 2.6, u = prog(f, t0, t0 + 52, (v) => v), p = P(mix(a[0], b[0], u) + (rnd(i * 9 + j) - 0.5) * 0.05, mix(a[1], b[1], u) + (rnd(i * 4 + j * 2) - 0.5) * 0.022);
          its.push({ y: p.y, d: () => rider(ctx, p.x, p.y, 1.0, f, i + j * 1.9, u > 0 && u < 1 ? 1 : 0, b[0] > a[0] ? 1 : -1, ["#33503B", "#26392D", "#44402F"][j % 3], ["#2A201A", "#1E1816", "#4A3626"][(i + j) % 3], fade(f, t0 - 16, 8) * (1 - prog(f, t0 + 56, t0 + 78)), j % 2 === 0) });
        } });
        its.sort((a, b) => a.y - b.y).forEach((i) => i.d());
        BANK.forEach((b, i) => {
          const p = P(...b.at);
          const na = fade(f, 6 + i * 3, 12), dim = 1 - 0.42 * dark(i), ny = p.y + 66;
          ctx.save(); ctx.globalAlpha = na * dim; ctx.lineWidth = 3; ctx.strokeStyle = "#F2E7CC"; ctx.fillStyle = "#F2E7CC"; ctx.beginPath(); ctx.arc(p.x, p.y + 20, b.sure ? 7 : 8, 0, TAU); if (b.sure) ctx.fill(); else ctx.stroke(); ctx.restore();
          text(ctx, b.name, p.x, ny, 40, { a: na * dim, align: "center", color: "#F2E7CC" });
        });
        // the letter goes north, over the mountains, off the map. Where he wrote it is disputed, so no place is named.
        const u = prog(f, wrote - 4, dur + 22, EASE_IN_OUT), s = P(26.0, 44.30), ex = s.x - 230, ey = -70, lx = (v: number) => mix(s.x, ex, v) + Math.sin(v * Math.PI) * 60, ly = (v: number) => mix(s.y, ey, v);
        ctx.save(); ctx.globalAlpha = fade(f, wrote, 8); ctx.setLineDash([3, 14]); ctx.lineWidth = 6; ctx.strokeStyle = C.steelLit; ctx.beginPath(); for (let i = 0; i <= 30; i++) { const v = (i / 30) * u; if (i) ctx.lineTo(lx(v), ly(v)); else ctx.moveTo(lx(0), ly(0)); } ctx.stroke(); ctx.restore();
        letter(ctx, lx(u), ly(u), 1.15, Math.sin(f * 0.12) * 0.09 - 0.08, fade(f, at(row, "sat"), 12));
      }}>
      <Scrim a={fade(f, king - 6, 10)} at="74% 8%" w={40} h={34} />
      <Big a={fade(f, king - 2, 8)} x={1090} y={92} size={64} color="#D3E3EF" small="Hungary">to King Matthias</Big>
      <Small a={fade(f, 10, 14, v2 + 8, 14)}>Names from Vlad&#39;s own list. Open circle: reading or place not certain.</Small>
    </Stage>
  );
};

// ------------------------------------------------------------------ s26: how many?

const S26: React.FC<RowProps> = ({ f, dur, row }) => {
  const over = at(row, "over"), sixty = at(row, "sixty"), hund = at(row, "hundred"), more = at(row, "or more"), vlad = at(row, "Vlad"), tw = at(row, "twenty"), th = at(row, "thirty");
  const keys: Key[] = [[0, 24.905, 43.712, 1.8, 40, -10], [over + 8, 24.93, 43.722, 1.6, 41, -8], [sixty + 12, 25.0, 43.752, 0.98, 42, -4], [dur * 1.25, 25.03, 43.768, 0.84, 42, 0.6]];
  const road = useMemo(() => mkPath("cross", CROSSING), []);
  const ROW = 4, GAP = 27;
  const river = useMemo(() => { const m = toMap("cross", RIVER_AT[0], RIVER_AT[1]); let b = 0, bd = 1e9; for (let d = 0; d < road.len; d += 4) { const q = along(road, d), e = Math.hypot(q.x - m[0], q.y - m[1]); if (e < bd) { bd = e; b = d; } } return b; }, [road]);
  return (
    <Stage map="cross" keys={keys} f={f} seed={3}
      draw={(ctx, P, Q) => {
        const its: { y: number; d: () => void }[] = [];
        // one figure = 1,000 men, four abreast. The head of the column keeps walking; nobody pops up: they come out of the boats.
        const head = river + 60 + f * 1.6 + 340 * prog(f, 0, sixty, EASE_IN_OUT);
        for (let i = 0; i < 120; i++) {
          const r = Math.floor(i / ROW), c = i % ROW, dd = head - r * GAP; if (dd < 0.05 * road.len) continue;
          const wet = dd > river - 30 && dd < river + 30; if (wet) continue;
          const q = along(road, dd), off = (c - 1.5) * 21 + (rnd(i) - 0.5) * 6, p = Q(q.x - q.ty * off, q.y + q.tx * off);
          const a = i < 60 ? 1 : i < 100 ? mix(0.62, 1, prog(f, hund - 2, hund + 14)) : mix(0.3, 0.62, prog(f, more - 2, more + 10));
          its.push({ y: p.y, d: () => man(ctx, p.x, p.y, 1.12 * p.s, f, i * 1.7, 1, 1, TURK(i), a * clamp((dd - 0.05 * road.len) / 60)) });
        }
        for (let i = 0; i < 9; i++) { // open boats going to and fro
          const u = ((f * (0.011 + 0.002 * rnd(i)) + i * 0.37) % 2), v = u < 1 ? u : 2 - u, x = 24.862 + i * 0.0105, a = P(x, 43.7035 + (x - 24.87) * 0.13), b = P(x + 0.004, 43.7108 + (x - 24.87) * 0.17), p = { x: mix(a.x, b.x, v), y: mix(a.y, b.y, v), s: mix(a.s, b.s, v) };
          its.push({ y: p.y, d: () => { galley(ctx, p.x, p.y, 0.5 * p.s, f + i * 9, u < 1 ? 1 : -1, { oars: 1, wake: 1 }); if (u < 1) for (let k = 0; k < 4; k++) man(ctx, p.x + (k - 1.5) * 6.4 * p.s, p.y - 2 * p.s, 0.55 * p.s, f, k, 0, 1, TURK(i * 4 + k)); } });
        }
        // Vlad's men stand on the far side: 20, and 10 more that are only "perhaps"
        for (let i = 0; i < 30; i++) {
          const p = P(25.262 + (i % 6) * 0.019 + (rnd(i) - 0.5) * 0.011, 43.892 - Math.floor(i / 6) * 0.0125 + (i % 6) * 0.0012 + (rnd(i + 50) - 0.5) * 0.003); const sure = i < 20;
          const a = sure ? mix(0.45 * fade(f, vlad, 10), 1, prog(f, tw - 2, tw + 8)) : 0.62 * fade(f, th - 2, 10);
          its.push({ y: p.y, d: () => rider(ctx, p.x, p.y, 1.35 * p.s, f, i, 0, -1, ["#5F8A5C", "#6E8F6C", "#4F7A58"][i % 3], ["#3A2A20", "#5A4230", "#7A5638"][i % 3], a) });
        }
        its.sort((a, b) => a.y - b.y).forEach((i) => i.d());
        // brackets along the column
        const mark = (n0: number, n1: number, a: number, col: string, off: number) => { if (a <= 0.01) return; ctx.save(); ctx.globalAlpha = a; for (const [w, cc] of [[9, "rgba(11,13,19,.7)"], [4, col]] as const) { ctx.lineWidth = w; ctx.strokeStyle = cc; ctx.beginPath(); for (let i = 0; i <= 40; i++) { const q = along(road, head + 10 - mix(n0, n1, i / 40) * GAP), p = Q(q.x - q.ty * off, q.y + q.tx * off); if (i) ctx.lineTo(p.x, p.y); else ctx.moveTo(p.x, p.y); } ctx.stroke(); } ctx.restore(); };
        mark(0, 15, fade(f, sixty - 2, 10), "#F2D592", 62); mark(15, mix(15, 25, prog(f, hund - 2, hund + 14)), fade(f, hund - 2, 6), "#F2D592", 62); mark(25, mix(25, 30, prog(f, more - 2, more + 10)), 0.6 * fade(f, more - 2, 6), "#F2D592", 62);
        const n = P(...NICOPOLIS), t = P(...TURNU); const la = fade(f, 4, 12, sixty - 14, 14);
        place(ctx, { ...n, y: n.y + 20 }, "Nicopolis", la, { dx: 90, dy: 100, size: 48, align: "left" }); place(ctx, { ...t, x: t.x - 40 }, "Turnu", la, { dx: -70, dy: -90, size: 48 });
      }}>
      <Scrim a={fade(f, sixty - 6, 12)} at="100% 100%" w={58} h={62} />
      <Big a={fade(f, sixty, 8)} right y={712} size={104} color="#F6DFA8"><span>60,000</span><span style={{ opacity: fade(f, hund, 8) }}> to 100,000</span><span style={{ opacity: fade(f, more, 8) }}>+</span></Big>
      <Big a={fade(f, at(row, "Historians") , 10)} right y={826} size={40} color="#EADFC4">what historians estimate today</Big>
      <div style={{ position: "absolute", left: 96, top: 84, opacity: fade(f, more + 4, 10), transform: `rotate(-1.6deg) translateY(${(1 - fade(f, more + 4, 10)) * -18}px)`, background: "linear-gradient(#EFE3C8, #DCCBA4)", color: "#3A2C1C", padding: "20px 34px 24px", boxShadow: "0 12px 34px rgba(8,8,12,.6)", borderRadius: 3 }}>
        <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 38 }}>writers of the time claimed</div>
        <div style={{ fontFamily: SERIF, fontStyle: "italic", fontWeight: 700, fontSize: 62, lineHeight: 1.1, color: "#7A2A22", fontVariantNumeric: "oldstyle-nums" }}>150,000 to 300,000</div>
      </div>
      <Scrim a={fade(f, vlad, 12)} at="100% 0%" w={46} h={27} />
      <Big a={fade(f, vlad, 8)} right y={76} size={50} color="#BFD8B8">Vlad</Big>
      <Big a={fade(f, tw, 8)} right y={132} size={72} color="#DDEBD3">20,000<span style={{ opacity: fade(f, th, 8) }}> to 30,000</span></Big>
      <Small a={fade(f, sixty, 12)} right>Each figure stands for about 1,000 men</Small>
    </Stage>
  );
};

// ------------------------------------------------------------------ s56: the line shrinks home

const S56: React.FC<RowProps> = ({ f, dur, row }) => {
  const adr = at(row, "Adrianople"), looked = at(row, "looked"), won = at(row, "won");
  const keys: Key[] = [[0, 25.95, 43.20, 0.525, 24, -1.5], [dur * 1.3, 25.98, 43.21, 0.55, 22, 1.6]];
  const home = useMemo(() => mkPath("wide", HOME), []);
  const left = mix(1, 0.012, prog(f, 4, adr + 10, EASE_IN_OUT));
  return (
    <Stage map="wide" keys={keys} f={f} seed={8}
      plane={<AloneInLight green={mix(0.75, 1, prog(f, looked, won))} dark={mix(0.12, 0.8, prog(f, looked - 6, won + 6))} gold={prog(f, looked, won + 8)} />}
      draw={(ctx, P, Q) => {
        const dim = 1 - 0.7 * prog(f, looked - 6, won + 6), w = P(24.9, 44.42), d = P(23.9, 43.55);
        text(ctx, "WALLACHIA", w.x, w.y, 60, { a: 1, align: "center", track: 12, color: "#F7EFD9" });
        text(ctx, "DANUBE", d.x, d.y, 32, { a: dim, align: "center", track: 8, italic: true, color: "#CFE4EA" });
        text(ctx, "BLACK SEA", P(29.2, 43.3).x, P(29.2, 43.3).y, 36, { a: 0.8 * dim, align: "center", track: 9, italic: true, color: "#CFE4EA" });
        strokePath(ctx, Q, home, 0, left, "rgba(20,8,6,.5)", 20, { alpha: dim }); strokePath(ctx, Q, home, 0, left, "#A3231F", 11, { alpha: 0.85 * dim, glow: "#D8503F" });
        const its: { y: number; d: () => void }[] = [];
        for (let i = 0; i < 90; i++) { const dd = left * home.len + 26 - Math.floor(i / 3) * 24; if (dd < 14) continue; const q = along(home, dd), off = (i % 3 - 1) * 20, p = Q(q.x - q.ty * off, q.y + q.tx * off); its.push({ y: p.y, d: () => man(ctx, p.x, p.y, 1.6 * p.s, f, i * 1.7, 1, -1, TURK(i), clamp((dd - 14) / 30)) }); }
        its.sort((a, b) => a.y - b.y).forEach((i) => i.d());
        const e = P(...ADRIANOPLE); town(ctx, e, 1.05, dim, f > adr ? 1 : 0); glow(ctx, e.x, e.y - 20, 120, 0.6 * fade(f, adr, 8) * dim, f);
        place(ctx, e, "Adrianople", fade(f, adr - 1, 9) * dim, { dx: 78, dy: -26, size: 54, sub: "his own city", pin: C.red });
        const v = P(24.55, 44.93); glow(ctx, v.x + 12, v.y - 60, 60 + 90 * prog(f, looked, won), 0.6, f); rider(ctx, v.x, v.y, 1.9, f, 1, 0, -1, "#33503B", "#241B16", 1, true);
      }}>
      <Scrim a={0.95} at="0% 100%" w={44} h={50} />
      <Big a={fade(f, at(row, "eleventh"), 8)} y={806} size={104}>11 July 1462</Big>
      <Big a={fade(f, at(row, "caught"), 7)} y={930} size={50} color="#EADFC4">not caught<span style={{ opacity: fade(f, at(row, "killed"), 7) }}>, not killed</span></Big>
      <Small a={0.9 * fade(f, 8, 12)} right>Way home simplified</Small>
    </Stage>
  );
};

// ------------------------------------------------------------------ s60: a few at a time

/** Order in which districts change (indexes into DISTRICTS). ILLUSTRATIVE: no witness gives it. */
const ORDER = [14, 12, 16, 8, 10, 13, 5, 6, 11, 2, 15, 3, 9, 0, 7, 4, 1];
const S60: React.FC<RowProps> = ({ f, dur, row }) => {
  const w = (s: string, n = 1) => at(row, s, n);
  const took = w("took"), sold = w("soldiers"), country = w("country");
  const when = useMemo(() => {
    const t = [w("over"), w("few"), w("time"), w("thought"), w("better"), w("choice"), w("saw"), w("prisoners"), w("badly"), w("going"), w("With them") + 6, w("and with"), w("sultan's"), sold, took, took + 8, country];
    const m: number[] = []; ORDER.forEach((d, i) => { m[d] = t[i]; }); return m;
  }, [row]); // eslint-disable-line react-hooks/exhaustive-deps
  const keys: Key[] = [[0, 25.35, 44.70, 0.455, 14, 0], [dur * 1.25, 25.35, 44.68, 0.48, 16, 0.8]];
  const ath = fade(f, w("Athenian"), 9, w("The janissary") - 2, 9), jan = fade(f, w("janissary"), 9, w("With them") - 2, 9), last = fade(f, w("sultan's"), 9);
  return (
    <Stage map="wal" keys={keys} f={f} seed={11}
      plane={<><div style={{ ...FILL, width: MAPS.wal.w, height: MAPS.wal.h, background: "rgba(14,17,24,.36)" }} /><DistrictWash grow={() => 1} turn={(i) => prog(f, when[i] - 2, when[i] + 20, EASE_OUT)} lines={0.9} k={1.0} /></>}
      draw={(ctx, P) => {
        const post = P(...RADU_POST), its: { y: number; d: () => void }[] = [];
        // boyars leave their districts, two or three at a time, and stay by Radu's banner
        ORDER.slice(0, 10).forEach((d, i) => { const n = 2 + (i % 2); for (let j = 0; j < n; j++) {
          const a = P(...DISTRICTS[d]), t0 = when[d] - 14 + j * 7, dist = Math.hypot(a.x - post.x, a.y - post.y), t1 = t0 + 34 + dist * 0.11, u = prog(f, t0, t1, EASE_IN_OUT), k = i * 3 + j;
          const ex = post.x - 150 + (k % 9) * 30 + (rnd(k) - 0.5) * 24, ey = post.y + 26 + Math.floor(k / 9) * 24 + (rnd(k + 40) - 0.5) * 14, x = mix(a.x + j * 24 - 20, ex, u), y = mix(a.y, ey, u) + Math.sin(u * Math.PI) * -18;
          its.push({ y, d: () => rider(ctx, x, y, 0.98, f, k, u > 0 && u < 1 ? 0.85 : 0, ex > a.x && u < 1 ? 1 : -1, ["#5B6F4E", "#8A7446", "#46586B"][k % 3], ["#2A201A", "#4A3626", "#6B4A30"][k % 3], fade(f, t0 - 10, 8)) });
        } });
        // the sultan's soldiers who stayed with Radu: columns move off on "sultan's soldiers"
        const goals: [number, number][] = [[24.3, 44.35], [25.45, 44.75], [26.75, 45.1]];
        for (let i = 0; i < 54; i++) { const g = goals[Math.floor(i / 18)], r = Math.floor((i % 18) / 3), u = prog(f, w("With them") + r * 1.1, sold + 40 + r * 1.1, EASE_IN_OUT), b = P(g[0], g[1]);
          // each band of 18 walks as a column three abreast and ends as a loose group
          const jx = (rnd(i) - 0.5) * 12, jy = (rnd(i + 90) - 0.5) * 9, hx = post.x - 200 + Math.floor(i / 18) * 150 + r * 21 + jx, hy = post.y - 6 - (i % 3) * 15 + jy, x = mix(hx, b.x - 50 + r * 21 + jx, u), y = mix(hy, b.y + (i % 3) * 17 + jy, u);
          its.push({ y, d: () => man(ctx, x, y, 0.86, f, i * 1.7, u > 0 && u < 1 ? 1 : 0, b.x > hx ? 1 : -1, TURK(i)) }); }
        // small clashes on the way: a few men who hold out, and dust
        goals.forEach((g, i) => { const b = P(g[0], g[1]), t0 = sold - 4 + i * 11, a = fade(f, t0 - 26, 10, t0 + 44, 14); for (let j = 0; j < 5; j++) { const back = prog(f, t0 + 16, t0 + 50) * 46; its.push({ y: b.y - 26, d: () => man(ctx, b.x + j * 18 - 36, b.y - 30 - back + (j % 2) * 7, 0.86, f, j, back > 0 && back < 46 ? 1 : 0.2, back > 0 ? 1 : -1, VLACH(j), a) }); }
          for (let j = 0; j < 6; j++) { const q = (f - t0 - j * 4) / 26; if (q > 0 && q < 1) its.push({ y: 5000, d: () => stain(ctx, { x: b.x + (rnd(i * 7 + j) - 0.5) * 90, y: b.y - 16 - q * 16, s: 1 }, 18 + 26 * q, 12 + 16 * q, 0.55 * Math.sin(q * Math.PI), "214,196,160") }); } });
        its.sort((a, b) => a.y - b.y).forEach((i) => i.d());
        banner(ctx, { x: post.x, y: post.y + 4, s: 1 }, 1.5, f, C.red);
        text(ctx, "Radu", post.x + 84, post.y - 66, 54, { a: 1 });
        const m = P(24.55, 45.62); text(ctx, "CARPATHIANS", m.x, m.y, 32, { a: 0.75, align: "center", track: 10 });
        // the crown of 1448 again, on the other brother's side
        const t = P(...TARGOVISTE), g = prog(f, took - 3, took + 7, (u) => u * u), sq = f > took + 7 ? Math.exp(-(f - took - 7) / 5) * Math.sin((f - took - 7) * 0.9) * 7 : 0; if (f >= took - 3) crown(ctx, t.x, mix(t.y - 260, t.y - 70, g) + sq, 1.25, 0, fade(f, took - 3, 4), { glint: Math.exp(-Math.max(0, f - took - 6) / 16) });
      }}>
      <Scrim a={0.9 * Math.max(ath, jan, last)} at="0% 100%" w={62} h={42} />
      <Big a={ath} y={838} size={62} small="says the Athenian, Laonikos">Radu was the better choice</Big>
      <Big a={jan} y={838} size={62} small="says the janissary, Konstantin">The prisoners, and a war going badly</Big>
      <Big a={last} y={866} size={62}>and the sultan&#39;s soldiers</Big>
      <div style={{ position: "absolute", right: 96, top: 64, textAlign: "right", fontFamily: SANS, fontWeight: 600, fontSize: 30, lineHeight: 1.3, color: "#EADFC4", textShadow: HALO }}>Districts and their order: illustration only</div>
    </Stage>
  );
};

// ------------------------------------------------------------------ s35: labels over the camp plan (3D shot by the camp agent)

/**
 * CHANGE ONLY THIS when the 3D plan changes. From "s35 plan for the maps agent" in review/notes_camp.md: camp metres (x east, y north), straight down,
 * camera height 530 to 512 with the camera ease of shotlib.py. Text blocks sit on camp metres too, so they move with the push. Frames count from the row's first frame (film frame - 9962).
 */
export const S35_PLAN = {
  from: 126, to: 367, high: 530, low: 512, eye: [-3, -42],
  tents: { x: 0, y: 5, rx: 29.4, ry: 23, on: 148, off: 158, tx: 67.5, ty: 5 },
  ring: { x: 0, y: 0, r: 58, on: 238, off: 264, tx: 67.5, ty: -33 },
  ministers: [{ x: 0, y: -112, rx: 9, ry: 6.4, on: 292 }, { x: 42, y: -121, rx: 9, ry: 6.4, on: 297 }, { x: -113, y: 24, rx: 6.4, ry: 9, on: 302 }], // the fourth is above the frame
  ministersText: { tx: -168, ty: -22 },
};
const S35: React.FC<RowProps> = ({ f, row }) => {
  const p = S35_PLAN; if (f < p.from) return null;
  const v = clamp((f - p.from) / (p.to - p.from)), e = 0.5 * v + 0.5 * v * v * (3 - 2 * v), k = (W * 50) / 36 / mix(p.high, p.low, e);
  const X = (x: number) => W / 2 + (x - p.eye[0]) * k, Y = (y: number) => H / 2 - (y - p.eye[1]) * k;
  const T = p.tents, R = p.ring, M = p.ministersText, pad = 1.6 * k;
  const qT = prog(f, T.on, T.off + 4, EASE_OUT), qR = prog(f, R.on, R.off, (u) => u), qM = p.ministers.map((m) => prog(f, m.on, m.on + 10, EASE_OUT));
  const label = (a: number, x: number, y: number, t: string, s: string, color: string) => (
    <div style={{ position: "absolute", left: 0, top: 0, transform: `translate(${X(x)}px, ${Y(y)}px)`, willChange: "transform", opacity: a, textShadow: HALO, whiteSpace: "nowrap" }}><div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 52, color, lineHeight: 1.1 }}>{t}</div><div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 32, color: "#EADFC4" }}>{s}</div></div>
  );
  const pen = (t: number, col: string) => ({ fill: "none", stroke: col, strokeWidth: 5, pathLength: 1, strokeDasharray: `${t} 2`, opacity: t > 0 ? 1 : 0 });
  const lead = (x1: number, y1: number, x2: number, y2: number, t: number) => <line x1={x1} y1={y1} x2={mix(x1, x2, t)} y2={mix(y1, y2, t)} stroke={C.cream} strokeWidth={3} opacity={t > 0 ? 0.9 : 0} />;
  const rr = R.r * k, a0 = 0.6, mx = X(M.tx) + 330, my = Y(M.ty) + 50; // the ring's line starts at the gate (bottom) and runs the way its lamps come on
  return (
    <AbsoluteFill>
      <svg width={W} height={H} style={{ position: "absolute", filter: "drop-shadow(0 0 6px rgba(8,9,14,.9))" }}>
        <rect x={X(T.x - T.rx) - pad} y={Y(T.y + T.ry) - pad} width={2 * (T.rx * k + pad)} height={2 * (T.ry * k + pad)} rx={9 * k} {...pen(qT, "#F07A5E")} />
        {lead(X(T.x + T.rx) + pad, Y(T.ty) + 36, X(T.tx) - 18, Y(T.ty) + 36, qT)}
        <path d={`M ${X(R.x)} ${Y(R.y) + rr} A ${rr} ${rr} 0 0 0 ${X(R.x)} ${Y(R.y) - rr} A ${rr} ${rr} 0 0 0 ${X(R.x)} ${Y(R.y) + rr}`} {...pen(qR, "#F2D592")} />
        {lead(X(R.x) + rr * Math.cos(a0), Y(R.y) + rr * Math.sin(a0), X(R.tx) - 18, Y(R.ty) + 36, prog(f, R.on + 4, R.on + 18, EASE_OUT))}
        {p.ministers.map((m, i) => { const cx = X(m.x), cy = Y(m.y), rx = m.rx * k + pad, ry = m.ry * k + pad, d = Math.atan2((my - cy) / ry, (mx - cx) / rx);
          return <React.Fragment key={i}><ellipse cx={cx} cy={cy} rx={rx} ry={ry} {...pen(qM[i], C.cream)} />{lead(cx + rx * Math.cos(d), cy + ry * Math.sin(d), i === 2 ? X(M.tx) + 150 : mx, i === 2 ? my - 58 : my, qM[i])}</React.Fragment>; })}
      </svg>
      {label(qT, T.tx, T.ty, "The sultan's tents", f >= at(row, "stitched") ? "red, stitched with gold" : "red", "#F6A08A")}
      {label(prog(f, R.on, R.on + 14, EASE_OUT), R.tx, R.ty, "Janissaries", "a ring around him", "#F6DFA8")}
      {label(qM[0], M.tx, M.ty, "His ministers", f >= at(row, "outside") ? "outside the ring" : " ", C.cream)}
      <div style={{ position: "absolute", left: 96, top: 64, opacity: fade(f, p.from, 8), fontFamily: SANS, fontWeight: 700, fontSize: 34, letterSpacing: 3, color: C.cream, textShadow: HALO, border: "3px solid rgba(239,227,200,.8)", padding: "8px 20px", background: "rgba(14,17,24,.5)" }}>RECONSTRUCTION</div>
      <Small a={fade(f, p.from + 6, 10)}>From a Greek writer&#39;s account of an Ottoman sultan&#39;s camp</Small>
    </AbsoluteFill>
  );
};

export const mapRows: RowMap = { s10: S10, s18: S18, s26: S26, s56: S56, s60: S60 };
/** Drawn over the 3D clip of the row by DraculaFull. */
export const mapOverlays: RowMap = { s35: S35 };
