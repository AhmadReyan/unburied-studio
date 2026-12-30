// The cards' own material world: lit plates of real 3D sets (see plates/make_plates.py), lights that switch on region by region, letters that heat up and cool to bone (owner: cards agent).
import React, { useLayoutEffect, useRef, useState } from "react";
// @ts-ignore: react-dom has no types here
import { flushSync } from "react-dom";
import { AbsoluteFill, cancelRender, continueRender, delayRender, staticFile } from "remotion";
import { C, EASE_OUT, H, SAFE_X, SANS, SERIF, W, creep, mix, prog, rnd } from "./types";

export const SHADOW = "0 2px 3px rgba(3,4,5,.9), 0 0 22px rgba(3,4,5,.8)";
export const clamp = (t: number) => Math.min(1, Math.max(0, t));
const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
export const lerpColor = (a: string, b: string, t: number) => {
  const p = hex(a), q = hex(b);
  return `rgb(${p.map((v, i) => Math.round(mix(v, q[i], clamp(t)))).join(",")})`;
};

// ---------------------------------------------------------------- pictures, decoded before the frame is taken
const cache = new Map<string, HTMLImageElement>();
export const plate = (n: string) => staticFile(`aether/plates/${n}`);
export const useImages = (names: string[]): boolean => {
  const key = names.join("|");
  const [, bump] = useState(0);
  const all = names.every((n) => cache.has(n));
  // a layout effect, not useEffect: the wait must start before the frame can be taken; flushSync: the canvas is drawn before the wait ends
  useLayoutEffect(() => {
    const todo = key.split("|").filter((n) => !cache.has(n));
    if (!todo.length) return;
    const h = delayRender(`plates ${todo.join(" ")}`);
    Promise.all(todo.map(async (n) => {
      const im = new Image();
      im.src = plate(n);
      await im.decode();
      cache.set(n, im);
    })).then(() => { flushSync(() => bump((x) => x + 1)); continueRender(h); }).catch((e) => cancelRender(e instanceof Error ? e : new Error(`plate missing: ${todo.join(" ")}`)));
  }, [key]);
  return all;
};
export const img = (n: string) => cache.get(n);

// ---------------------------------------------------------------- the camera on a plate
/** z = 1 shows the whole plate; the plates have 10 % more pixels than the film, so z may go to 1.1. (x, y) = the point of the plate (0..1) in the middle of the frame. */
export type Cam = { z: number; x: number; y: number };
export const camAt = (t: number, a: Cam, b: Cam): Cam => {
  const k = creep(Math.max(0, t), 0.6), z = mix(a.z, b.z, k), m = 0.5 / z;
  const lim = (v: number) => Math.min(1 - m, Math.max(m, v));
  return { z, x: lim(mix(a.x, b.x, k)), y: lim(mix(a.y, b.y, k)) };
};
export type Reg = number[];
/** A region of the plate (0..1) in film pixels, so that type can sit on the set and move with it. */
export const place = (r: Reg, c: Cam) => {
  const X = (v: number) => (v - c.x) * c.z * W + W / 2, Y = (v: number) => (v - c.y) * c.z * H + H / 2;
  const l = X(r[0]), t = Y(r[1]), rr = X(r[2]), b = Y(r[3]);
  return { l, t, r: rr, b, w: rr - l, h: b - t, cx: (l + rr) / 2, cy: (t + b) / 2 };
};

export type Light = { r: Reg; a: number; pad?: [number, number, number, number] };
export type Layer = { src: string; a?: number; lights?: Light[]; blur?: number; clip?: Reg };

let noise: HTMLCanvasElement | null = null;
const grain = () => {
  if (noise) return noise;
  noise = document.createElement("canvas"); noise.width = noise.height = 256;
  const g = noise.getContext("2d")!, d = g.createImageData(256, 256);
  for (let i = 0; i < 65536; i++) { const v = Math.floor(rnd(i * 0.731 + 3) * 256); d.data.set([v, v, v, 255], i * 4); }
  g.putImageData(d, 0, 0);
  return noise;
};

/** The wall of the lab, far behind the set: a faint grid under one slow lamp. Laid over the plate with "lighten", so it only shows where the plate is darker than it: behind the lit things, never on them. */
let grid: HTMLCanvasElement | null = null;
const wall = () => {
  if (grid) return grid;
  grid = document.createElement("canvas"); grid.width = 2160; grid.height = 1240;
  const g = grid.getContext("2d")!; g.fillStyle = "rgb(23,28,30)"; g.fillRect(0, 0, 2160, 1240);
  for (let i = 0; i * 120 < 2160; i++) { g.fillStyle = i % 4 ? "rgb(35,43,46)" : "rgb(47,57,60)"; g.fillRect(i * 120, 0, 2, 1240); }
  for (let i = 0; i * 120 < 1240; i++) { g.fillStyle = i % 4 ? "rgb(35,43,46)" : "rgb(47,57,60)"; g.fillRect(0, i * 120, 2160, 2); }
  return grid;
};
const atmosphere = (g: CanvasRenderingContext2D, f: number, cam: Cam, seed: number, k: number, solid: number[][]) => {
  const o = document.createElement("canvas"); o.width = W; o.height = H;
  const q = o.getContext("2d")!; q.drawImage(wall(), -120 - (cam.x - 0.5) * 500 - (cam.z - 1) * 300, -80 - (cam.y - 0.5) * 500 - (cam.z - 1) * 170, 2160 * (1 + (cam.z - 1) * 0.5), 1240 * (1 + (cam.z - 1) * 0.5));
  const lx = W * (0.5 + 0.2 * Math.sin(f * 0.011 + seed)), ly = H * (0.26 + 0.05 * Math.sin(f * 0.017 + seed * 1.3)), r = q.createRadialGradient(lx, ly, 0, lx, ly, 1250);
  for (let i = 0; i <= 10; i++) { const t = i / 10, s = 1 - t; r.addColorStop(t, `rgba(0,0,0,${1 - k * s * s * (3 - 2 * s)})`); }
  q.fillStyle = r; q.fillRect(0, 0, W, H);
  q.fillStyle = "#000"; q.filter = "blur(5px)"; solid.forEach((s) => q.fillRect(s[0], s[1], s[2] - s[0], s[3] - s[1])); q.filter = "none";     // dark parts of the set that are not the wall: a visor, a screen
  g.globalCompositeOperation = "lighten"; g.globalAlpha = 1; g.drawImage(o, 0, 0); g.globalCompositeOperation = "source-over";
};

/** Pictures of one set in different light. A layer is shown whole (`a`) or only where a lamp is on (`lights`), with soft edges. Fine moving grain keeps the dark free of steps. */
export const Plate: React.FC<{ f: number; cam: Cam; layers: Layer[]; dim?: number; motes?: number; seed?: number; air?: number; solid?: Reg[]; extra?: (g: CanvasRenderingContext2D, X: (v: number) => number, Y: (v: number) => number) => void }> = ({ f, cam, layers, dim = 1, motes = 9, seed = 0, air = 1, solid, extra }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const ok = useImages(layers.map((l) => l.src));
  useLayoutEffect(() => {
    const cv = ref.current;
    if (!cv || !ok) return;
    const g = cv.getContext("2d")!;
    const dw = W * cam.z, dh = H * cam.z, dx = W / 2 - cam.x * dw, dy = H / 2 - cam.y * dh;
    const X = (v: number) => v * dw + dx, Y = (v: number) => v * dh + dy;
    g.imageSmoothingQuality = "high";
    g.globalAlpha = 1; g.globalCompositeOperation = "source-over"; g.fillStyle = C.black; g.fillRect(0, 0, W, H);
    for (const l of layers) {
      const im = img(l.src)!;
      g.save();
      if (l.clip) { g.beginPath(); g.rect(X(l.clip[0]), Y(l.clip[1]), (l.clip[2] - l.clip[0]) * dw, (l.clip[3] - l.clip[1]) * dh); g.clip(); }
      if (!l.lights) {
        if ((l.a ?? 1) > 0.002) { g.globalAlpha = l.a ?? 1; g.drawImage(im, dx, dy, dw, dh); }
      } else if (l.lights.some((k) => k.a > 0.002)) {
        const m = document.createElement("canvas"); m.width = W; m.height = H;
        const mg = m.getContext("2d")!; mg.fillStyle = "#fff";
        for (const k of l.lights) {
          if (k.a <= 0.002) continue;
          const p = k.pad ?? [0, 0, 0, 0];
          mg.globalAlpha = clamp(k.a);
          mg.fillRect(X(k.r[0] - p[0]), Y(k.r[1] - p[1]), (k.r[2] - k.r[0] + p[0] + p[2]) * dw, (k.r[3] - k.r[1] + p[1] + p[3]) * dh);
        }
        const o = document.createElement("canvas"); o.width = W; o.height = H;
        const og = o.getContext("2d")!; og.imageSmoothingQuality = "high";
        og.filter = `blur(${l.blur ?? 14}px)`; og.drawImage(m, 0, 0); og.filter = "none";
        og.globalCompositeOperation = "source-in"; og.drawImage(im, dx, dy, dw, dh);
        g.globalAlpha = l.a ?? 1; g.drawImage(o, 0, 0);
      }
      g.restore();
    }
    if (air > 0) atmosphere(g, f, cam, seed, air, (solid ?? []).map((s) => [X(s[0]), Y(s[1]), X(s[2]), Y(s[3])]));
    extra?.(g, X, Y);
    if (dim < 1) { g.globalAlpha = 1 - dim; g.fillStyle = C.black; g.fillRect(0, 0, W, H); }
    // dust in the light, out of focus, nearer to us than the set: it moves more than the set does
    g.globalCompositeOperation = "screen";
    for (let i = 0; i < motes; i++) {
      const k = i + seed * 31.7, z = 0.5 + rnd(k * 2.9) * 1.6, r = 2 + 5 * z * z;
      const x = (((rnd(k) * 2100 + f * 0.22 * z * (rnd(k * 7) - 0.3) * 2 - (cam.x - 0.5) * 900 * z) % 2100) + 2100) % 2100 - 90, y = (((rnd(k + 0.4) * 1250 - f * 0.2 * z) % 1250) + 1250) % 1250 - 80;
      const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, "rgba(255,206,150,1)"); q.addColorStop(0.55, "rgba(255,196,130,.6)"); q.addColorStop(1, "rgba(255,190,120,0)");
      g.globalAlpha = dim * (0.05 + 0.07 * (1 + Math.sin(f * 0.05 * z + k * 1.7))); g.fillStyle = q; g.fillRect(x - r, y - r, 2 * r, 2 * r);
    }
    g.globalCompositeOperation = "overlay"; g.globalAlpha = 0.075;
    const n = grain(), ox = Math.floor(rnd(f * 1.13 + 0.5) * 256), oy = Math.floor(rnd(f * 2.71 + 0.9) * 256);
    for (let y = -oy; y < H; y += 256) for (let x = -ox; x < W; x += 256) g.drawImage(n, x, y);
    g.globalAlpha = 1; g.globalCompositeOperation = "source-over";
  });
  return <canvas ref={ref} width={W} height={H} style={{ position: "absolute", left: 0, top: 0, width: W, height: H }} />;
};

// ---------------------------------------------------------------- letters
/** Letters that light amber on their word and cool to bone. `ghost` = how much is seen before, like an unlit engraving. */
export const Lit: React.FC<{ f: number; at: number; children: React.ReactNode; to?: string; ghost?: number; cool?: number; stay?: boolean; style?: React.CSSProperties }> = ({ f, at, children, to = C.bone, ghost = 0, cool = 34, stay, style }) => {
  const on = prog(f, at - 2, at + 5, EASE_OUT), heat = on * (stay ? 1 - 0.25 * prog(f, at + 6, at + 40) : 1 - prog(f, at + 6, at + cool));
  return (
    <span style={{ color: lerpColor(to, C.amber, heat), opacity: ghost + (1 - ghost) * on, textShadow: heat > 0.02 ? `${SHADOW}, 0 0 ${14 + 22 * heat}px rgba(255,150,50,${(0.6 * heat).toFixed(3)})` : SHADOW, ...style }}>{children}</span>
  );
};
export const Title: React.FC<{ x: number; y: number; size: number; children: React.ReactNode; w?: number; center?: boolean; right?: boolean; o?: number; ls?: number }> = ({ x, y, size, children, w, center, right, o = 1, ls = 0.02 }) => (
  <div style={{ position: "absolute", left: x, top: y, width: w, textAlign: center ? "center" : right ? "right" : "left", transform: center && !w ? "translateX(-50%)" : right && !w ? "translateX(-100%)" : undefined, fontFamily: SERIF, fontWeight: 700, fontSize: size, lineHeight: 1.12, letterSpacing: `${ls}em`, textTransform: "uppercase", color: C.bone, whiteSpace: w ? "normal" : "nowrap", opacity: o, textShadow: SHADOW }}>{children}</div>
);
export const Line: React.FC<{ x: number; y: number; size?: number; children: React.ReactNode; w?: number; center?: boolean; right?: boolean; o?: number; color?: string; weight?: number }> = ({ x, y, size = 40, children, w, center, right, o = 1, color = C.bone, weight = 400 }) => (
  <div style={{ position: "absolute", left: x, top: y, width: w, textAlign: center ? "center" : right ? "right" : "left", transform: center && !w ? "translateX(-50%)" : right && !w ? "translateX(-100%)" : undefined, fontFamily: SANS, fontWeight: weight, fontSize: size, lineHeight: 1.28, color, whiteSpace: w ? "normal" : "nowrap", opacity: o, textShadow: SHADOW }}>{children}</div>
);
/** Where a number comes from. Always bottom left, over its own shade so that a bright floor cannot eat it. `lines` = how many lines it may take, `sw` = where the shade ends on the right (it must not lie over a lit object beside it). */
export const Source: React.FC<{ f: number; at: number; x?: number; lines?: number; sw?: number; children: React.ReactNode }> = ({ f, at, x = SAFE_X, lines = 1, sw, children }) => {
  const h = 230 + 48 * (lines - 1), o = prog(f, at, at + 14), l = x > SAFE_X ? x - 160 : 0, w = (sw ?? W) - l;
  const edge = `linear-gradient(to right, ${l ? "transparent 0px, #000 160px" : "#000 0px"}, ${sw ? `#000 ${w - 220}px, transparent ${w}px` : `#000 ${w}px`})`;
  return (
    <>
      <div style={{ position: "absolute", left: l, width: w, bottom: 0, height: h, opacity: o, maskImage: edge, WebkitMaskImage: edge, background: "linear-gradient(to top, rgba(5,6,7,.9) 0%, rgba(5,6,7,.84) 38%, rgba(5,6,7,.6) 58%, rgba(5,6,7,.22) 80%, rgba(5,6,7,0) 100%)" }} />
      <Line x={x} y={H - 58 - 49 * lines} size={38} weight={500} w={lines > 1 ? W - 2 * SAFE_X : undefined} o={o}>{children}</Line>
    </>
  );
};
/** Top right unless the picture needs that corner. */
export type CornerPos = "tr" | "tl" | "br";
/** Small plate in the corner: what kind of picture this is. Its own dark ground makes it readable on any picture. */
export const Corner: React.FC<{ text: string; o?: number; amber?: boolean; pos?: CornerPos }> = ({ text, o = 1, amber, pos = "tr" }) => {
  const h = pos === "tl" ? "left" : "right", v = pos === "br" ? "bottom" : "top";
  return (
  <AbsoluteFill style={{ opacity: o }}>
    <div style={{ position: "absolute", [h]: 0, [v]: 0, width: 760, height: 260, background: `radial-gradient(ellipse 760px 260px at ${h === "left" ? "0%" : "100%"} ${v === "top" ? "0%" : "100%"}, rgba(5,6,7,.62), rgba(5,6,7,.4) 38%, rgba(5,6,7,0) 100%)` }} />
    <div style={{ position: "absolute", [h]: SAFE_X - 30, [v]: 48, padding: "9px 18px 7px 22px", border: `2px solid ${amber ? C.amber : "rgba(233,226,212,.72)"}`, backgroundColor: "rgba(8,9,10,.86)", fontFamily: SANS, fontWeight: 600, fontSize: 34, letterSpacing: "0.12em", lineHeight: 1, color: amber ? C.amber : C.bone, textShadow: SHADOW, whiteSpace: "nowrap" }}>{text}</div>
  </AbsoluteFill>
  );
};
