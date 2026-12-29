// Portrait, object and quote rows (owner: cards agent). One idea per card; every move comes from the frame number and never stops.
import React, { useLayoutEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, Img, cancelRender, continueRender, delayRender } from "remotion";
import { Clip, Missing, MovieAt, RowClips, useSubs } from "./clips";
import { Coal, Credit, Flame, Glow, Night, SHADOW, SmokeThread, Sparks, Spoken, art, clamp, flick, lerpColor } from "./look";
import { Pool } from "./overlays";
import { C, EASE_IN_OUT, EASE_OUT, H, SAFE_X, SANS, SERIF, W, at, creep, fade, mix, prog, rnd } from "./types";
import type { Row, RowMap } from "./types";



// ================================================================= s06: the seal, lit pixel by pixel

const SEAL_N = 1000;
type Relief = { nx: Float32Array; ny: Float32Array; nz: Float32Array; z: Float32Array; occ: Float32Array; mask: Uint8Array };
let reliefCache: Relief | null = null;

const loadImg = (src: string) => new Promise<HTMLImageElement>((ok, bad) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => bad(new Error(`no picture ${src}`)); i.src = src; });
const pixels = (im: HTMLImageElement, n: number) => {
  const c = document.createElement("canvas"); c.width = c.height = n;
  const x = c.getContext("2d", { willReadFrequently: true })!; x.drawImage(im, 0, 0, n, n);
  return x.getImageData(0, 0, n, n).data;
};
const loadRelief = async (): Promise<Relief> => {
  if (reliefCache) return reliefCache;
  const [h, m] = await Promise.all([loadImg(art("seal_h.png")), loadImg(art("seal_mask.png"))]);
  const N = SEAL_N, d = pixels(h, N), md = pixels(m, N), n2 = N * N;
  const z = new Float32Array(n2), occ = new Float32Array(n2), mask = new Uint8Array(n2), nx = new Float32Array(n2), ny = new Float32Array(n2), nz = new Float32Array(n2);
  for (let i = 0; i < n2; i++) { z[i] = ((d[i * 4] * 256 + d[i * 4 + 1]) / 65535) * 125; occ[i] = d[i * 4 + 2] / 255; mask[i] = md[i * 4]; }
  for (let y = 1; y < N - 1; y++) for (let x = 1; x < N - 1; x++) {
    const i = y * N + x, gx = (z[i + 1] - z[i - 1]) / 2, gy = (z[i + N] - z[i - N]) / 2, l = 1 / Math.sqrt(gx * gx + gy * gy + 1.7);
    nx[i] = -gx * l; ny[i] = -gy * l; nz[i] = 1.3 * l;
  }
  reliefCache = { nx, ny, nz, z, occ, mask };
  return reliefCache;
};

type Lamp = { x: number; y: number; z: number; col: [number, number, number]; k: number; f?: number };
/** Relief lit by moving point lamps. Coordinates are seal pixels, 0..1000. */
const Seal: React.FC<{ lamps: Lamp[]; size: number }> = ({ lamps, size }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const [relief, setRelief] = useState<Relief | null>(reliefCache);
  const [handle] = useState(() => (reliefCache ? null : delayRender("seal relief")));
  React.useEffect(() => {
    if (relief) return;
    loadRelief().then((r) => { setRelief(r); }).catch(cancelRender);
  }, [relief]);
  useLayoutEffect(() => {
    const c = ref.current?.getContext("2d");
    if (!c || !relief) return;
    const N = SEAL_N, out = c.createImageData(N, N), o = out.data, { nx, ny, nz, z, occ, mask } = relief;
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const i = y * N + x; if (!mask[i]) continue;
      let r = 0.012, g = 0.014, b = 0.022;
      for (const L of lamps) {
        const dx = L.x - x, dy = L.y - y, dz = L.z - z[i], q = 1 / Math.sqrt(dx * dx + dy * dy + dz * dz), lx = dx * q, ly = dy * q, lz = dz * q;
        const nl = nx[i] * lx + ny[i] * ly + nz[i] * lz; if (nl <= 0) continue;
        const hz = lz + 1, hq = 1 / Math.sqrt(lx * lx + ly * ly + hz * hz), nh = (nx[i] * lx + ny[i] * ly + nz[i] * hz) * hq;
        const p2 = nh * nh, p4 = p2 * p2, p8 = p4 * p4, p16 = p8 * p8, spec = p16 * p8 * 0.62;
        const fall = L.k / (1 + (L.f ?? 1.1e-6) * (dx * dx + dy * dy + dz * dz)), a = nl * occ[i] * fall, s = spec * occ[i] * fall;
        r += L.col[0] * (a * 0.62 + s); g += L.col[1] * (a * 0.40 + s * 0.86); b += L.col[2] * (a * 0.24 + s * 0.62);
      }
      const j = i * 4;
      o[j] = 255 * (1 - Math.exp(-r * 1.55)); o[j + 1] = 255 * (1 - Math.exp(-g * 1.55)); o[j + 2] = 255 * (1 - Math.exp(-b * 1.55)); o[j + 3] = mask[i];
    }
    c.putImageData(out, 0, 0);
    if (handle !== null) continueRender(handle);
  });
  return <canvas ref={ref} width={SEAL_N} height={SEAL_N} style={{ width: size, height: size, display: "block" }} />;
};

const S06: RowMap[string] = ({ f, dur, row }) => {
  const order = at(row, "Order"), name = at(row, "Drah-kool"), devil = at(row, "devil"), drac = at(row, "Dracula"), son = at(row, "son of"), roman = at(row, "In Romanian");
  const t = f / dur;
  const hell = prog(f, roman, devil + 6, EASE_IN_OUT) * (1 - prog(f, drac + 4, drac + 50, EASE_IN_OUT) * 0.55);
  // the same seal: a gold lamp from above, then a red one from below
  const a = -2.5 + 2.1 * creep(clamp(f / (roman + 40)), 0.6) + 0.5 * creep(t, 1);
  const lamps: Lamp[] = [
    { x: 500 + 640 * Math.cos(a), y: 500 + 640 * Math.sin(a), z: 330, col: [1, 0.8, 0.52], k: 1.7 * prog(f, 4, 60) * (1 - 0.93 * hell) * flick(f) },
    { x: 500 + 260 * Math.sin(f * 0.012 - 3.4), y: 1090, z: 150, col: [1, 0.22, 0.09], k: 5.2 * hell * flick(f, 2), f: 6e-6 },
  ];
  const ry = mix(-19, 15, creep(t, 0.75)), size = 900;
  const word = (k: string, sIn: number, sOut: number | null, col: string) => (
    <div style={{ position: "absolute", left: 4, top: 214, fontFamily: SERIF, fontStyle: "italic", fontWeight: 400, fontSize: 88, lineHeight: 1.1, whiteSpace: "nowrap", color: col, textShadow: SHADOW, opacity: fade(f, sIn, 9, sOut ?? undefined, 9), transform: `translateY(${(1 - prog(f, sIn, sIn + 18, EASE_OUT)) * 18}px)` }}>{k}</div>
  );
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Night f={f} lx={560} ly={mix(420, 900, hell)} lr={1000} k={0.2} color={hell > 0.5 ? "190,50,34" : undefined} />
      <div style={{ position: "absolute", left: 90, top: 84, width: size, height: size, perspective: 2300, transform: `scale(${mix(0.98, 1.07, creep(t, 0.6))})` }}>
        <div style={{ transform: `rotateY(${ry}deg) rotateX(${mix(5, -4, creep(t, 0.7))}deg)`, filter: "drop-shadow(0 40px 46px rgba(0,0,0,.75))" }}><Seal lamps={lamps} size={size} /></div>
      </div>
      <Sparks f={f} n={12} o={0.6} seed={6} />
      <div style={{ position: "absolute", left: 1062, top: 336, width: 800 }}>
        {f < name ? (
          <div style={{ opacity: 1 - prog(f, name - 12, name) }}>
            <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 150, lineHeight: 1, color: C.parchment, textShadow: SHADOW, opacity: fade(f, 14, 14, order - 14, 12), position: "absolute" }}>1442</div>
            <div style={{ position: "absolute", top: 172, width: 780, fontFamily: SERIF, fontSize: 60, lineHeight: 1.2, color: "#DDD3BB", textShadow: SHADOW, opacity: fade(f, at(row, "prince"), 12, order - 14, 12) }}>The prince of Wallachia<br />is taken</div>
            <div style={{ position: "absolute", top: 40, width: 780, fontFamily: SERIF, fontWeight: 700, fontSize: 104, lineHeight: 1.1, color: C.parchment, textShadow: SHADOW, opacity: fade(f, order - 2, 10) }}>Order of<br />the Dragon</div>
          </div>
        ) : null}
        <div style={{ position: "absolute", left: 0, top: 40, fontFamily: SERIF, fontWeight: 700, fontSize: 168, lineHeight: 1, letterSpacing: 2, whiteSpace: "nowrap", transform: `scale(${1 + 0.03 * creep((f - name) / (dur - name), 0.8)})`, transformOrigin: "0 50%" }}>
          <Coal f={f} at={name} cool={44}>Dracul</Coal>
          <span style={{ display: "inline-block", transform: `translateY(${(1 - prog(f, drac + 2, drac + 24, EASE_OUT)) * -46}px)` }}><Coal f={f} at={drac + 2} cool={70}>a</Coal></span>
        </div>
        {word("dragon", name + 8, devil - 4, "#E9C27A")}
        {word("devil", devil, drac + 16, "#F0705A")}
        {word("son of Dracul", son, null, C.parchment)}
      </div>
      <Credit text="Our drawing, from a written description of the seal" o={fade(f, 30, 16)} right />
    </AbsoluteFill>
  );
};

// ================================================================= s09, s15, s64: one family drawing, built once

const FAM = {
  dracul: { x: 560, y: 330, name: "Dracul", seed: 1.1 },
  mircea: { x: 230, y: 700, name: "Mircea", seed: 2.7 },
  vlad: { x: 560, y: 700, name: "Vlad", seed: 4.2 },
  radu: { x: 890, y: 700, name: "Radu", seed: 5.9 },
} as const;
type Who = keyof typeof FAM;
type FamState = { life: Record<Who, number>; died: Partial<Record<Who, number>>; sub: Partial<Record<Who, { t: string; o: number }>>; names: Record<Who, number> };

/** Line that is drawn from a to b through a soft curve. */
const Thread: React.FC<{ d: string; p: number; color: string; w?: number; o?: number; hot?: number }> = ({ d, p, color, w = 4, o = 1, hot = 0 }) =>
  p <= 0 ? null : (
    <g opacity={o}>
      <path d={d} pathLength={1} fill="none" stroke={color} strokeWidth={w + 14 * hot} strokeLinecap="round" strokeDasharray={`${p} 2`} opacity={0.22 * hot} />
      <path d={d} pathLength={1} fill="none" stroke={color} strokeWidth={w} strokeLinecap="round" strokeDasharray={`${p} 2`} />
    </g>
  );

const WORLD_W = 2900;
const Family: React.FC<{ f: number; st: FamState; cx: number; cy: number; s: number; kill: number; killHot?: number; hun: number; mat: number; son: number; jail?: number; bars?: number; hunSub?: number; matSub?: React.ReactNode }> = ({
  f, st, cx, cy, s, kill, killHot = 0, hun, mat, son, jail = 0, bars = 0, hunSub = 1, matSub,
}) => {
  const fs = Math.max(1, 0.86 / s);                                                      // names keep their size when the camera is far back
  const name = (x: number, y: number, t: string, o: number, col: string = C.parchment, size = 62) => (
    <div style={{ position: "absolute", left: x - 500, top: y, width: 1000, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: size * fs, lineHeight: 1.1, color: col, opacity: o, textShadow: SHADOW }}>{t}</div>
  );
  const small = (x: number, y: number, t: React.ReactNode, o: number) => (
    <div style={{ position: "absolute", left: x - 500, top: y, width: 1000, textAlign: "center", fontFamily: SANS, fontWeight: 600, fontSize: 34 * fs, lineHeight: 1.25, color: "#CFC7B2", opacity: o, textShadow: SHADOW }}>{t}</div>
  );
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: `radial-gradient(ellipse at 50% 45%, #171b25, ${C.night} 66%, #090b10)` }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: WORLD_W, height: H, transformOrigin: "0 0", transform: `translate(${W / 2 - cx * s}px, ${H / 2 - cy * s}px) scale(${s})` }}>
        <Glow x={1470} y={470} r={760} k={0.2 * hun} color="120,150,180" f={f} seed={3} />
        <Img src={art("hunyadi.png")} style={{ position: "absolute", left: 1078, top: 60, width: 800, height: 1088, opacity: 0.1 * hun + 0.9 * hun * hun, WebkitMaskImage: "linear-gradient(#000 50%, transparent 74%)", maskImage: "linear-gradient(#000 50%, transparent 74%)", transform: `scale(${1 + f * 0.00006})` }} />
        <Glow x={2420} y={450} r={820} k={0.16 * mat} f={f} seed={8} />
        <Img src={art("matthias.jpg")} style={{ position: "absolute", left: 2070, top: 90, width: 700, height: 749, opacity: mat, WebkitMaskImage: "radial-gradient(ellipse 50% 50% at 50% 50%, #000 62%, transparent 99%)", maskImage: "radial-gradient(ellipse 50% 50% at 50% 50%, #000 62%, transparent 99%)" }} />
        <svg width={WORLD_W} height={H} style={{ position: "absolute", overflow: "visible" }}>
          {(["mircea", "vlad", "radu"] as Who[]).map((w) => {
            const x = FAM[w].x;
            const o = 0.28 + 0.62 * Math.min(st.life[w], 0.35 + st.life.dracul);
            return <Thread key={w} d={`M560 494 C560 560 ${x} 500 ${x} 580`} p={Math.min(st.names[w], st.names.dracul)} color={C.gold} o={o} />;
          })}
          <Thread d="M1240 400 C1080 290 860 250 628 292" p={kill} color={C.steelLit} w={5} hot={killHot} o={0.35 + 0.65 * Math.max(killHot, 0.35)} />
          <Thread d="M2110 470 C2010 380 1900 370 1760 420" p={son} color={C.steelLit} w={5} hot={son * (1 - jail) * 0.7} />
          <Thread d="M2330 1010 C1900 1120 900 1120 610 838" p={jail} color={C.steelLit} w={6} hot={jail} />
        </svg>
        {(Object.keys(FAM) as Who[]).map((w) => {
          const p = FAM[w], life = st.life[w], sb = st.sub[w];
          return (
            <React.Fragment key={w}>
              {/* the lamp the flame stands in */}
              <svg width={1} height={1} style={{ position: "absolute", left: p.x, top: p.y, overflow: "visible", opacity: st.names[w] }}>
                <path d="M-46 4 C-40 34 40 34 46 4 C30 12 -30 12 -46 4Z" fill={lerpColor("#20222a", "#7a4d2a", life)} /><ellipse cx={0} cy={5} rx={46} ry={7} fill={lerpColor("#15171d", "#b9742f", life)} />
              </svg>
              <Flame f={f} x={p.x} y={p.y + 3} h={118} life={life * st.names[w]} seed={p.seed} />
              {st.died[w] !== undefined ? <SmokeThread f={f} t0={st.died[w]!} x={p.x} y={p.y} seed={p.seed} /> : null}
              {name(p.x, p.y + 40, p.name, st.names[w], lerpColor("#7d7a75", C.parchment, Math.min(1, life * 1.6)))}
              {sb ? small(p.x, p.y + 40 + 72 * fs, sb.t, sb.o * st.names[w]) : null}
            </React.Fragment>
          );
        })}
        {bars > 0 ? (
          <div style={{ position: "absolute", left: 420, top: 540, width: 280, height: 210, overflow: "hidden" }}>
            {Array.from({ length: 6 }, (_, i) => (
              <div key={i} style={{ position: "absolute", left: 10 + i * 47, top: -230 + 230 * clamp(bars * 1.3 - i * 0.05), width: 17, height: 222, background: "linear-gradient(90deg, #08090d, #3f4c5b 45%, #12151c)", boxShadow: "0 0 10px #05070c" }} />
            ))}
            <div style={{ position: "absolute", left: 0, top: -230 + 230 * clamp(bars * 1.3 - 0.1) + 26, width: 280, height: 14, background: "linear-gradient(#3f4c5b, #0b0d12)" }} />
            <div style={{ position: "absolute", left: 0, top: -230 + 230 * clamp(bars * 1.3 - 0.1) + 190, width: 280, height: 14, background: "linear-gradient(#3f4c5b, #0b0d12)" }} />
          </div>
        ) : null}
        {name(1470, 836, "John Hunyadi", hun, "#D5E2EC")}
        {small(1470, 836 + 72 * fs, "Statue in Budapest", hun * hunSub)}
        {name(2420, 836, "Matthias", mat, "#D5E2EC")}
        {matSub ? small(2420, 836 + 72 * fs, matSub, mat) : null}
      </div>
      <Sparks f={f} n={10} o={0.5} seed={9} />
    </AbsoluteFill>
  );
};
const out = (f: number, t0: number) => 1 - prog(f, t0, t0 + 11);

const S09: RowMap[string] = ({ f, dur, row }) => {
  const mir = at(row, "Meercha"), varna = at(row, "Varna"), hunF = at(row, "beside"), hun2 = at(row, "Hoonyadi", 2), dead = at(row, "killed") + 6, dead2 = at(row, "died");
  const t = f / dur, w = prog(f, hunF - 40, hunF + 56, EASE_IN_OUT);
  const flare = fade(f, mir, 12, varna + 40, 40);
  const born = (a: number) => prog(f, a, a + 14);
  return (
    <AbsoluteFill>
      <Family
        f={f} s={mix(1.16, 0.96, w) + 0.05 * creep(t, 1)} cx={mix(590, 985, w) + 12 * t} cy={mix(560, 548, w)}
        st={{
          life: { dracul: out(f, dead) * 0.92, mircea: out(f, dead2) * (0.8 + 0.42 * flare), vlad: 0.8, radu: 0.66 },
          died: { dracul: dead + 8, mircea: dead2 + 8 },
          names: { dracul: born(-9), mircea: born(mir - 10), vlad: born(-6), radu: born(-3) },
          sub: { dracul: { t: "killed, 1447", o: fade(f, dead + 6, 14) }, mircea: f < dead2 ? { t: f < varna - 6 ? "stayed at home" : "at Varna, 1444", o: f < varna - 6 ? fade(f, at(row, "stayed"), 10, varna - 6, 8) : fade(f, varna - 6, 8, dead2, 8) } : { t: "died, 1447", o: fade(f, dead2 + 6, 12) }, vlad: { t: "hostage", o: fade(f, 14, 12) }, radu: { t: "hostage", o: fade(f, 18, 12) } },
        }}
        kill={prog(f, hun2, dead, EASE_IN_OUT)} killHot={fade(f, hun2, 20, dead + 60, 50)} hun={prog(f, hunF + 4, at(row, "Hoonyadi") + 16)} mat={0} son={0}
      />
      <div style={{ position: "absolute", right: SAFE_X, top: 72, opacity: fade(f, varna, 12, at(row, "Three years") + 10, 14), textAlign: "right", textShadow: SHADOW }}>
        <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 32, color: "#DDD3BB" }}>Our film</div>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 46, color: C.parchment }}>Varna 1444</div>
      </div>
    </AbsoluteFill>
  );
};

const S15: RowMap[string] = ({ f, dur, row }) => {
  const mat = at(row, "Matthias"), son = at(row, "Hoonyadi's"), man = at(row, "man"), dead = at(row, "killed");
  const t = f / dur, a = prog(f, at(row, "Matthias", 2) - 34, son + 22, EASE_IN_OUT), b = prog(f, man - 30, dead + 4, EASE_IN_OUT);
  const s = mix(mix(0.98 + 0.0011 * f, 1.0, a), 0.665, b) + 0.035 * creep(t, 1);
  return (
    <Family
      f={f} s={s} cx={mix(mix(2370, 1950, a), 1440, b)} cy={mix(mix(548, 548, a), 560, b)}
      st={{ life: { dracul: 0, mircea: 0, vlad: 0.85, radu: 0.6 }, died: {}, names: { dracul: 1, mircea: 1, vlad: 1, radu: 1 }, sub: { dracul: { t: "killed, 1447", o: b } } }}
      kill={prog(f, at(row, "had", 2), dead + 6, EASE_IN_OUT)} killHot={prog(f, man, dead)} hun={prog(f, at(row, "Matthias", 2) - 26, son)} mat={0.25 + 0.75 * prog(f, 0, 50)} son={prog(f, son - 14, son + 22, EASE_IN_OUT)} hunSub={1 - b}
      matSub={<span style={{ opacity: 1 - b }}>King of Hungary, about nineteen<br />Painted more than twenty years later</span>}
    />
  );
};

const S64: RowMap[string] = ({ f, dur, row }) => {
  const now = at(row, "Now"), had = at(row, "had", 2), t = f / dur;
  const b = prog(f, now - 26, now + 30, EASE_IN_OUT);
  return (
    <Family
      f={f} s={mix(1.02, 0.665, b) + 0.03 * creep(t, 1)} cx={mix(900, 1440, b)} cy={mix(530, 566, b)}
      st={{ life: { dracul: 0, mircea: 0, vlad: 0.9 - 0.66 * prog(f, had, had + 22), radu: 0.7 + 0.35 * prog(f, had, dur) }, died: {}, names: { dracul: 1, mircea: 1, vlad: 1, radu: 1 }, sub: {} }}
      kill={prog(f, 0, at(row, "killed") - 4, EASE_IN_OUT)} killHot={fade(f, 0, 14, now + 20, 26)} hun={1} mat={b} son={prog(f, now, at(row, "son") + 6, EASE_IN_OUT)} hunSub={0}
      jail={prog(f, at(row, "Hoonyadi's"), had + 4, EASE_IN_OUT)} bars={prog(f, had, had + 20, EASE_IN_OUT)}
    />
  );
};

// ================================================================= s20, s21: one table, one camera path

const PAGE = { w: 1000, h: 1400 }, COLS = 26, ROWS_N = 28, GX = 34, GY = 45, X0 = 64, Y0 = 72;
const VLAD_COUNT = 23884;                                                                 // D23. Every mark is drawn: 3,640 on the page, the rest on the table.
const ON_PAGE = COLS * ROWS_N * 5;
const TX = 700, TY = 1100, TW = 7600, TH = 3400;                                          // page corner on the table, table size

const group = (c: CanvasRenderingContext2D, x: number, y: number, n: number, seed: number) => {
  const j = (q: number) => (rnd(seed * 1.3 + q) - 0.5) * 3.2;
  for (let k = 0; k < n; k++) {
    if (k < 4) { c.moveTo(x + k * 6 + j(k), y + j(k + 9)); c.lineTo(x + k * 6 + j(k + 5) - 1, y + 28 + j(k + 14)); }
    else { c.moveTo(x - 5 + j(21), y + 23 + j(22)); c.lineTo(x + 24 + j(23), y + 5 + j(24)); }
  }
};

const PageMarks: React.FC<{ shown: number }> = ({ shown }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const c = ref.current?.getContext("2d"); if (!c) return;
    c.setTransform(2, 0, 0, 2, 0, 0); c.clearRect(0, 0, PAGE.w, PAGE.h); c.strokeStyle = "rgba(34,20,14,.93)"; c.lineWidth = 2.7; c.lineCap = "round"; c.beginPath();
    for (let g = 0; g < COLS * ROWS_N; g++) { const n = Math.min(5, shown - g * 5); if (n <= 0) break; group(c, X0 + (g % COLS) * GX, Y0 + Math.floor(g / COLS) * GY, n, g); }
    c.stroke();
  }, [shown]);
  return <canvas ref={ref} width={PAGE.w * 2} height={PAGE.h * 2} style={{ position: "absolute", left: 0, top: 0, width: PAGE.w, height: PAGE.h }} />;
};

const TABLE_COLS = Math.ceil((VLAD_COUNT - ON_PAGE) / 5 / ROWS_N), TABLE_W = TABLE_COLS * GX + 40, TRES = 1.4, TILE = 14;
/** 14 columns of marks. Small canvases on purpose: one canvas for the whole table was sometimes dropped by the browser and left the wood empty. */
const TableTile: React.FC<{ q0: number; front: number }> = ({ q0, front }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const cols = Math.min(TILE, TABLE_COLS - q0), w = TILE * GX + 20;
  const key = clamp((front - q0 * GX) / (TILE * GX + 260));                               // redraw only while the edge of the light passes
  useLayoutEffect(() => {
    const c = ref.current?.getContext("2d"); if (!c) return;
    c.setTransform(TRES, 0, 0, TRES, 0, 0); c.clearRect(0, 0, w, PAGE.h); c.lineCap = "round"; c.lineWidth = 2.9;
    for (let q = 0; q < cols; q++) {
      const o = clamp((front - (q0 + q) * GX) / 260); if (o <= 0) break;
      let left = VLAD_COUNT - ON_PAGE - (q0 + q) * ROWS_N * 5;
      c.strokeStyle = `rgba(240,222,186,${0.92 * o})`; c.beginPath();
      for (let r = 0; r < ROWS_N && left > 0; r++) { const n = Math.min(5, left); left -= n; group(c, 10 + q * GX, Y0 + r * GY, n, 9000 + (q0 + q) * ROWS_N + r); }
      c.stroke();
    }
  }, [key, q0]);
  return <canvas ref={ref} width={Math.round(w * TRES)} height={Math.round(PAGE.h * TRES)} style={{ position: "absolute", left: q0 * GX, top: 0, width: w, height: PAGE.h }} />;
};
const TableMarks: React.FC<{ front: number }> = ({ front }) => (
  <>{Array.from({ length: Math.ceil(TABLE_COLS / TILE) }, (_, i) => i * TILE).filter((q0) => front > q0 * GX).map((q0) => <TableTile key={q0} q0={q0} front={front} />)}</>
);

/** Camera over the table: target (page units), distance, pitch below the horizon, heading (-90 = up the page, 0 = along the rows). */
type Cam = { x: number; y: number; d: number; p: number; a: number };
const TKEYS: { g: number; c: Cam }[] = [
  { g: -60, c: { x: 455, y: 300, d: 960, p: 74, a: -92 } }, { g: 0, c: { x: 470, y: 400, d: 1080, p: 72, a: -91 } }, { g: 76, c: { x: 520, y: 540, d: 1330, p: 66, a: -86 } },
  { g: 170, c: { x: 1000, y: 640, d: 1700, p: 52, a: -58 } }, { g: 270, c: { x: 2150, y: 690, d: 1620, p: 36, a: -24 } }, { g: 369, c: { x: 3400, y: 700, d: 1450, p: 25, a: -7 } }, { g: 440, c: { x: 4250, y: 700, d: 1400, p: 22, a: -2 } },
];
const tableCam = (g: number): Cam => {
  let i = 1; while (i < TKEYS.length - 3 && g >= TKEYS[i + 1].g) i++;
  const [k0, k1, k2, k3] = [TKEYS[i - 1], TKEYS[i], TKEYS[i + 1], TKEYS[i + 2]], u = clamp((g - k1.g) / (k2.g - k1.g)), h = k2.g - k1.g;
  const get = (n: keyof Cam) => {
    const m1 = ((k2.c[n] - k0.c[n]) / (k2.g - k0.g)) * h, m2 = ((k3.c[n] - k1.c[n]) / (k3.g - k1.g)) * h, u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * k1.c[n] + (u3 - 2 * u2 + u) * m1 + (-2 * u3 + 3 * u2) * k2.c[n] + (u3 - u2) * m2;
  };
  return { x: get("x"), y: get("y"), d: get("d"), p: get("p"), a: get("a") };
};
const planeCss = ({ x, y, d, p, a }: Cam) => {
  const F = 1650, P = (p * Math.PI) / 180, A = (a * Math.PI) / 180, X = x + TX, Y = y + TY;
  const fw = [Math.cos(A) * Math.cos(P), Math.sin(A) * Math.cos(P), Math.sin(P)], ri = [-Math.sin(A), Math.cos(A), 0];
  const dn = [fw[1] * ri[2] - fw[2] * ri[1], fw[2] * ri[0] - fw[0] * ri[2], fw[0] * ri[1] - fw[1] * ri[0]];
  const c = [X - d * fw[0], Y - d * fw[1], -d * fw[2]];
  const dot = (v: number[]) => -(v[0] * c[0] + v[1] * c[1] + v[2] * c[2]);
  const w = [fw[0], fw[1], dot(fw)], sx = [F * ri[0], F * ri[1], F * dot(ri)].map((v, i) => v + (W / 2) * w[i]), sy = [F * dn[0], F * dn[1], F * dot(dn)].map((v, i) => v + (H / 2) * w[i]);
  const k = 1 / Math.abs(w[2]);                                                         // keep the sign: the plane's corner may be behind the camera
  return `matrix3d(${sx[0] * k},${sy[0] * k},0,${w[0] * k},${sx[1] * k},${sy[1] * k},0,${w[1] * k},0,0,1,0,${sx[2] * k},${sy[2] * k},0,${w[2] * k})`;
};

const Tally: React.FC<{ g: number }> = ({ g }) => {
  const shown = Math.round(mix(40, ON_PAGE, Math.pow(prog(g, 4, 98, (u) => u), 1.7)));
  const front = mix(-300, TABLE_W + 700, prog(g, 84, 330, (u) => 0.25 * u + 0.75 * u * u));
  const wood = useMemo(() => <Img src={art("wood.jpg")} style={{ position: "absolute", left: 0, top: 0, width: TW, height: TH }} />, []);
  const L = flick(g);
  return (
    <AbsoluteFill style={{ backgroundColor: "#06070a", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: TW, height: TH, transformOrigin: "0 0", transform: planeCss(tableCam(g)) }}>
        {wood}
        <div style={{ position: "absolute", left: 0, top: 0, width: TW, height: TH, background: "rgba(10,10,16,.52)" }} />
        <div style={{ position: "absolute", left: TX + PAGE.w, top: TY, width: TABLE_W, height: PAGE.h }}><TableMarks front={front} /></div>
        <div style={{ position: "absolute", left: TX, top: TY, width: PAGE.w, height: PAGE.h, boxShadow: "10px 16px 46px rgba(0,0,0,.8)" }}>
          <Img src={art("paper.jpg")} style={{ width: PAGE.w, height: PAGE.h }} />
          <PageMarks shown={shown} />
        </div>
        {/* one candle beyond the top of the page; everything along the table falls away from it */}
        <div style={{ position: "absolute", left: 0, top: 0, width: TW, height: TH, mixBlendMode: "multiply", background: `radial-gradient(5600px 2700px at ${TX + 420}px ${TY + 260}px, rgb(${255 * L},${226 * L},${182 * L}), rgb(214,168,122) 16%, rgb(142,110,92) 36%, rgb(66,62,70) 60%, rgb(14,15,22) 90%)` }} />
      </div>
      <AbsoluteFill style={{ background: `linear-gradient(rgba(6,7,10,${0.94 * prog(g, 130, 300)}), rgba(6,7,10,0) 46%)` }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 74% 78% at 50% 52%, rgba(6,7,10,0) 48%, rgba(6,7,10,.72))" }} />
    </AbsoluteFill>
  );
};

const S21: RowMap[string] = ({ f, row }) => {
  const n = at(row, "twenty-three"), o = fade(f, n, 14, at(row, "Bulgarians") + 14, 26);
  return (
    <AbsoluteFill>
      <Tally g={f + 76} />
      <Pool x={-300} y={640} w={1500} h={640} o={o} k={0.85} />
      <div style={{ position: "absolute", left: SAFE_X, top: 806, opacity: o, textShadow: SHADOW }}>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 120, lineHeight: 1, color: C.parchment }}>23,884</div>
        <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 40, color: "#DDD3BB", marginTop: 12 }}>His own count. One mark for each.</div>
      </div>
    </AbsoluteFill>
  );
};

// ================================================================= s46: one dawn, three witnesses

const S46: RowMap[string] = ({ f, dur, row }) => {
  const subs = useSubs("s46");
  const W3 = [
    { id: "s46a", s: at(row, "Konstantin"), e: at(row, "A Greek"), name: "Konstantin", who: "in the sultan's army", say: ["Several thousand", "of his own side"], sayAt: at(row, "several") },
    { id: "s46b", s: at(row, "A Greek"), e: at(row, "Lah-onikos"), name: "Kritoboulos", who: "admired the sultan", say: ["Only animals.", "He never reached", "the men"], sayAt: at(row, "animals") },
    { id: "s46c", s: at(row, "Lah-onikos"), e: dur, name: "Laonikos", who: "writer from Athens", say: ["Small losses"], sayAt: at(row, "losses") },
  ];
  const pw = 634, gap = 9, all = prog(f, dur - 30, dur - 8);
  return (
    <AbsoluteFill style={{ backgroundColor: "#07080c", overflow: "hidden" }}>
      {W3.map((k, i) => {
        const on = prog(f, k.s - 8, k.s + 14), past = i < 2 ? prog(f, k.e - 6, k.e + 16) * (1 - all) : 0;
        const sub = subs.find((x) => x.id === k.id);
        return (
          <div key={k.id} style={{ position: "absolute", left: i * (pw + gap), top: 0, width: pw, height: H, overflow: "hidden" }}>
            <div style={{ position: "absolute", left: (pw - W) / 2, top: 0, width: W, height: H, opacity: mix(0.3 * prog(f, 0, 20), 1, on) * (1 - 0.6 * past), transform: `translateX(${24 - f * 0.12}px) scale(${1.0 + 0.05 * creep(clamp((f - k.s) / (dur - k.s)), 1)})` }}>
              {(sub ? <Clip sub={sub} n={f - k.s + 8} small note="Centre strip only: x 643-1277." /> : <Missing label={k.id} small note={`One dawn, three accounts. Centre strip only. Frame ${f}`} />)}
            </div>
            <div style={{ position: "absolute", left: 0, bottom: 0, width: pw, height: 560, opacity: on, background: "linear-gradient(rgba(7,8,12,0), rgba(7,8,12,.88) 58%)" }} />
            <div style={{ position: "absolute", left: i ? 40 : 60, top: 668, width: pw - 60, textShadow: SHADOW }}>
              <div style={{ opacity: on * (1 - 0.35 * past) }}>
                <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 60, lineHeight: 1.1, color: C.parchment }}>{k.name}</div>
                <div style={{ fontFamily: SANS, fontWeight: 500, fontSize: 33, color: "#CFC7B2", marginTop: 2 }}>{k.who}</div>
              </div>
              <div style={{ marginTop: 26, fontFamily: SERIF, fontWeight: 700, fontSize: 54, lineHeight: 1.16, opacity: 1 - 0.35 * past }}>{k.say.map((l, j) => <div key={l}><Coal f={f} at={k.sayAt + j * 8} cool={40}>{l}</Coal></div>)}</div>
            </div>
          </div>
        );
      })}
      <div style={{ position: "absolute", left: 0, top: 380 + f * -0.12, width: W, textAlign: "center", transform: `scale(${1 + f * 0.0011})`, fontFamily: SERIF, fontWeight: 700, fontSize: 104, color: C.parchment, textShadow: SHADOW, opacity: fade(f, 6, 10, W3[0].s + 2, 12) }}>How many died that night?</div>
    </AbsoluteFill>
  );
};

// ================================================================= s62: two crowns, laid one over the other

const CROWN_FRAMES = 402;
const Crown: React.FC<{ n: number; x: number; y: number; w: number; o: number; tint: string; k?: number }> = ({ n, x, y, w, o, tint, k = 0.5 }) => (
  <div style={{ position: "absolute", left: x - w / 2, top: y - w * 0.32, width: w, height: w * 0.64, opacity: o, mixBlendMode: "screen", isolation: "isolate", WebkitMaskImage: "radial-gradient(ellipse 50% 50% at 50% 50%, #000 86%, transparent 100%)", maskImage: "radial-gradient(ellipse 50% 50% at 50% 50%, #000 86%, transparent 100%)" }}>
    <MovieAt src="dracula/art/crown.mp4" n={n} frames={CROWN_FRAMES} style={{ width: w, height: w * 0.64 }} />
    <div style={{ position: "absolute", inset: 0, background: tint, opacity: k, mixBlendMode: "color" }} />
  </div>
);

const S62: RowMap[string] = ({ f, dur, row }) => {
  const radu = at(row, "calling"), back = at(row, "Fourteen"), vlad = at(row, "Vlad"), help = at(row, "Ottoman"), now = at(row, "Now"), same = at(row, "same");
  const t = f / dur, a = prog(f, back - 14, vlad + 6, EASE_IN_OUT), z = prog(f, now - 4, same + 6, EASE_IN_OUT);
  const rx = mix(mix(960, 1390, a), 960, z), vx = mix(530, 960, z), w = mix(mix(1060, 880, a), 1080, z) * (1 + 0.04 * creep(t, 1)), y = mix(425, 405, z);
  const vo = prog(f, vlad - 8, vlad + 22);
  const label = (x: number, year: string, who: string, o: number, col: string) => (
    <div style={{ position: "absolute", left: x - 480, top: 744, width: 960, textAlign: "center", opacity: o, textShadow: SHADOW }}>
      <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 118, lineHeight: 1, color: col }}>{year}</div>
      <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 42, color: C.parchment, marginTop: 12 }}>{who}</div>
    </div>
  );
  const lx = mix(vx, 640, z), llx = mix(rx, 1280, z);                                      // the dates stop side by side under the joined crown
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Night f={f} lx={rx} ly={460} lr={860} k={0.14} color="190,60,40" />
      <Glow x={vx} y={460} r={760} k={0.2 * vo} color="96,140,96" f={f} seed={4} />
      <Crown n={f} x={vx} y={y} w={w} o={vo * mix(1, 0.8, z)} tint="#6fae72" k={0.55} />
      <Crown n={f} x={rx} y={y} w={w} o={prog(f, 4, 40) * mix(1, 0.85, z)} tint="#e0523a" k={0.5} />
      <Glow x={960} y={440} r={620} k={0.3 * prog(f, same - 14, same + 12)} f={f} />
      <Sparks f={f} n={12} o={0.55} seed={2} />
      {f < back ? (
        <div style={{ position: "absolute", left: 0, top: 730, width: W, textAlign: "center", textShadow: SHADOW, opacity: 1 - prog(f, back - 14, back) }}>
          <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 92, lineHeight: 1.05, color: C.parchment, opacity: fade(f, at(row, "middle"), 12) }}>15 August 1462</div>
          <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 42, color: "#DDD3BB", marginTop: 14, opacity: fade(f, radu - 8, 12) }}>A letter already calls Radu prince</div>
        </div>
      ) : null}
      {label(llx, "1462", "Radu", prog(f, back, back + 18), "#F08A72")}
      {label(lx, "1448", "Vlad", vo, "#9CC79B")}
      <div style={{ position: "absolute", left: 0, top: 944, width: W, textAlign: "center", fontFamily: SANS, fontWeight: 600, fontSize: 42, color: "#FFC98A", textShadow: SHADOW, opacity: prog(f, now + 6, same + 6) }}>Both with Ottoman help</div>
      <div style={{ position: "absolute", left: lx - 480, top: 944, width: 960, textAlign: "center", fontFamily: SANS, fontWeight: 600, fontSize: 42, color: "#FFC98A", textShadow: SHADOW, opacity: fade(f, help, 12, now, 14) }}>with Ottoman help</div>
    </AbsoluteFill>
  );
};

// ================================================================= s63: a letter whose seal never comes into focus

/** Handwriting seen from too far away to read: strokes only, no words invented. */
const Script: React.FC<{ w: number; h: number; lines: number; p: number }> = ({ w, h, lines, p }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const c = ref.current?.getContext("2d"); if (!c) return;
    c.setTransform(2, 0, 0, 2, 0, 0); c.clearRect(0, 0, w, h); c.strokeStyle = "rgba(44,26,18,.84)"; c.lineCap = c.lineJoin = "round";
    const gap = h / lines;
    for (let l = 0; l < lines; l++) {
      const end = w * (l === lines - 1 ? 0.55 : 0.95 + 0.05 * rnd(l)); let x = 0;
      while (x < end) {
        const n = 2 + Math.floor(rnd(x + l * 31) * 6);
        for (let k = 0; k < n && x < end; k++) {
          const r = rnd(x * 1.7 + l * 9.1), y = l * gap + gap * 0.6, tall = r > 0.8 ? 15 : r < 0.12 ? -12 : 0;
          c.lineWidth = 1.7 + r * 1.2; c.beginPath(); c.moveTo(x, y); c.bezierCurveTo(x + 1, y - 9 - Math.max(0, tall), x + 5, y - 10 - Math.max(0, tall), x + 5, y - 2 - Math.min(0, tall)); c.quadraticCurveTo(x + 6, y + 2, x + 10, y - 3); c.stroke();
          x += 9 + r * 4;
        }
        x += 11;
      }
    }
  }, [w, h, lines]);
  return <canvas ref={ref} width={w * 2} height={h * 2} style={{ width: w, height: h, WebkitMaskImage: `linear-gradient(#000 ${p * 112 - 12}%, transparent ${p * 112}%)`, maskImage: `linear-gradient(#000 ${p * 112 - 12}%, transparent ${p * 112}%)` }} />;
};

const S63: RowMap[string] = ({ f, dur, row }) => {
  const mat = at(row, "Matthias"), arr = at(row, "arrested"), let0 = at(row, "The king"), offer = at(row, "offers"), most = at(row, "Most"), forged = at(row, "forged");
  const t = f / dur, a = prog(f, let0 - 26, let0 + 34, EASE_IN_OUT), l = prog(f, let0 - 10, let0 + 44, EASE_OUT), dark = prog(f, most, forged + 8, EASE_IN_OUT);
  const px = mix(570, 360, a), pw = mix(740, 590, a) * (1 + 0.26 * t);
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Night f={f} lx={px} ly={430} lr={860} k={0.17} />
      <Glow x={1330} y={440} r={860} k={0.2 * l * (1 - 0.7 * dark)} f={f} seed={2} />
      <Img src={art("matthias.jpg")} style={{ position: "absolute", left: px - pw / 2, top: 440 - pw * 0.535, width: pw, height: pw * 1.07, opacity: fade(f, 0, 14) * (1 - 0.3 * dark), WebkitMaskImage: "radial-gradient(ellipse 50% 50% at 50% 50%, #000 60%, transparent 98%)", maskImage: "radial-gradient(ellipse 50% 50% at 50% 50%, #000 60%, transparent 98%)" }} />
      <div style={{ position: "absolute", left: mix(1060, 96, a), top: mix(330, 838, a), width: 800, textShadow: SHADOW }}>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: mix(110, 64, a), lineHeight: 1.1, color: C.parchment }}><Coal f={f} at={Math.min(20, mat)} cool={50}>Matthias</Coal></div>
        <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: mix(42, 34, a), color: "#DDD3BB", marginTop: 10, opacity: fade(f, 30, 12) }}>King of Hungary</div>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 72, lineHeight: 1.15, color: C.parchment, marginTop: 44, opacity: fade(f, arr - 2, 8, let0 - 6, 14) }}>Arrests Vlad,<br />November 1462</div>
      </div>
      {l > 0 ? (
        <div style={{ position: "absolute", left: 960, top: 92, width: 790, height: 760, perspective: 2100, opacity: l }}>
          <div style={{ width: 790, height: 760, transform: `translateX(${(1 - l) * 240}px) rotateY(${mix(-24, -9, creep(clamp((f - let0) / (dur - let0)), 0.6))}deg) rotateX(7deg) rotate(${mix(2.4, 0.6, creep(clamp((f - let0) / (dur - let0)), 0.7))}deg)`, filter: `brightness(${1 - 0.52 * dark})`, boxShadow: "0 40px 80px rgba(0,0,0,.7)" }}>
            <Img src={art("paper_old.jpg")} style={{ position: "absolute", width: 790, height: 760 }} />
            <div style={{ position: "absolute", left: 78, top: 58 }}><Script w={634} h={480} lines={11} p={prog(f, let0 + 10, offer + 30, (u) => u)} /></div>
            {/* the seal: always out of focus, and gone by the end, because no original survives */}
            <div style={{ position: "absolute", left: 300, top: 548, width: 190, height: 178, borderRadius: "48% 52% 50% 50%", background: "radial-gradient(circle at 38% 30%, #d0604a, #7e1d17 52%, #4a0f0d)", filter: `blur(${13 + 26 * dark}px)`, opacity: 0.95 - 0.8 * dark }} />
          </div>
        </div>
      ) : null}
      <Pool x={760} y={680} w={1300} h={520} o={prog(f, most, most + 14)} k={0.9} />
      <div style={{ position: "absolute", left: 940, top: 800, width: 900, textShadow: SHADOW }}>
        <div style={{ position: "absolute", fontFamily: SERIF, fontWeight: 700, fontSize: 60, color: C.parchment, whiteSpace: "nowrap", top: 74, opacity: fade(f, offer - 4, 10, most - 2, 10) }}>An offer to help the sultan</div>
        <div style={{ position: "absolute", fontFamily: SERIF, fontWeight: 700, fontSize: 76, whiteSpace: "nowrap", top: 24 }}>
          <Coal f={f} at={most} cool={40}>Most historians:</Coal>{" "}<Coal f={f} at={forged - 6} cool={60}>a forgery</Coal>
        </div>
        <div style={{ position: "absolute", fontFamily: SANS, fontWeight: 600, fontSize: 36, color: "#DDD3BB", whiteSpace: "nowrap", top: 128, opacity: fade(f, most + 14, 12) }}>No original survives</div>
      </div>
    </AbsoluteFill>
  );
};

// ================================================================= s66: the name leaves one book and enters another

const BOOK = "Georgia, 'Times New Roman', serif";
/** Words that light up on the page: the light falls on the paper behind them, the ink stays ink. */
const Lit: React.FC<{ p: number; strong?: boolean; children: React.ReactNode }> = ({ p, strong, children }) => (
  <span style={{ position: "relative", padding: "3px 2px", margin: "0 -2px", borderRadius: 6, color: lerpColor("#241a14", "#160d08", p), background: `rgba(255,${strong ? 214 : 226},${strong ? 128 : 176},${(strong ? 0.98 : 0.6) * p})`, boxShadow: `0 0 ${34 * p}px ${(strong ? 13 : 5) * p}px rgba(255,190,96,${(strong ? 0.75 : 0.35) * p})`, WebkitBoxDecorationBreak: "clone", boxDecorationBreak: "clone" }}>{children}</span>
);

const S66: RowMap[string] = ({ f, dur, row }) => {
  const dr = at(row, "Dracula"), gave = at(row, "gave"), vamp = at(row, "vampire"), novel = at(row, "In his"), older = at(row, "older"), cross = at(row, "crossed"), beat = at(row, "beat"), un = at(row, "unworthy"), sold = at(row, "sold");
  const toTitle = prog(f, gave - 10, vamp, EASE_IN_OUT), toPage = prog(f, novel - 6, novel + 30, EASE_IN_OUT), t = f / dur;
  const k = clamp((f - novel) / (dur - novel)), zoom = mix(1.0, 1.16, creep(k, 0.5));
  // the word travels from the footnote of 1820 to the title of 1897
  const nx = mix(1010, 960, toTitle), ny = mix(560, 356, toTitle), ns = mix(66, 176, toTitle);
  const quoteLight = prog(f, at(row, "And he") + 8, un + 4);
  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#0a0b10" }}>
      {toPage < 1 ? (
        <AbsoluteFill style={{ opacity: 1 - toPage }}>
          <Night f={f} lx={960} ly={460} lr={1000} k={0.2} />
          <div style={{ position: "absolute", left: 300, top: 120, width: 1320, height: 1500, opacity: 1 - toTitle, transform: `rotate(-1.3deg) scale(${1 + 0.07 * creep(f / vamp, 0.8)})`, transformOrigin: "55% 32%", boxShadow: "0 40px 90px rgba(0,0,0,.8)" }}>
            <Img src={art("paper_old.jpg")} style={{ position: "absolute", width: 1320, height: 1500, filter: "brightness(.72)" }} />
            <div style={{ position: "absolute", left: 110, top: 70, width: 1100, fontFamily: BOOK, color: "#241a14" }}>
              <div style={{ textAlign: "center", fontSize: 34, letterSpacing: 5, position: "relative" }}>WALLACHIA AND MOLDAVIA.<span style={{ position: "absolute", right: 0, letterSpacing: 0 }}>19</span></div>
              <div style={{ marginTop: 34, fontSize: 45, lineHeight: 1.5, textAlign: "justify" }}>the Archipelago, afforded them a new opportunity of shaking off the yoke. Their Voivode, also named Dracula*, did not remain satisfied with mere prudent measures of defence: with an army he crossed the Danube</div>
              <div style={{ marginTop: 34, borderTop: "2px solid rgba(36,26,20,.5)", paddingTop: 24, fontSize: 54, lineHeight: 1.4 }}>* <Lit p={prog(f, dr - 8, dr + 10)} strong>Dracula</Lit> in the Wallachian language means Devil.</div>
            </div>
          </div>
          <AbsoluteFill style={{ background: "linear-gradient(rgba(8,9,14,0) 70%, rgba(8,9,14,.94) 93%)" }} />
          <Credit text="William Wilkinson, London 1820" o={fade(f, 14, 14, gave, 12)} />
          <AbsoluteFill style={{ opacity: toTitle }}>
            <Glow x={960} y={440} r={760} k={0.3} f={f} />
            <div style={{ position: "absolute", left: 0, top: 500, width: W, textAlign: "center", fontFamily: BOOK, fontSize: 62, color: C.parchment, textShadow: SHADOW }}>a novel by Bram Stoker</div>
            <div style={{ position: "absolute", left: 0, top: 612, width: W, textAlign: "center", fontFamily: BOOK, fontSize: 84, color: "#FFC98A", textShadow: SHADOW }}>1897</div>
          </AbsoluteFill>
          {f >= gave - 10 ? <div style={{ position: "absolute", left: nx - 900, top: ny - ns * 0.6, width: 1800, textAlign: "center", fontFamily: BOOK, fontWeight: 700, fontSize: ns, lineHeight: 1.2, color: lerpColor("#FFB45E", C.parchment, toTitle), textShadow: `${SHADOW}, 0 0 40px rgba(226,134,59,${0.8 * (1 - 0.6 * toTitle)})` }}>Dracula</div> : null}
        </AbsoluteFill>
      ) : null}
      {toPage > 0 ? (
        <AbsoluteFill style={{ opacity: toPage }}>
          <AbsoluteFill style={{ background: "#0a0b10" }} />
          <div style={{ position: "absolute", left: 160, top: -70, width: 1600, height: 1290, transform: `translateY(${mix(26, -34, creep(k, 0.6))}px) scale(${zoom}) rotate(${mix(0.8, -0.4, creep(k, 0.8))}deg)`, transformOrigin: "50% 52%" }}>
            <Img src={art("paper_old.jpg")} style={{ position: "absolute", width: 1600, height: 1290, filter: `brightness(${mix(0.62, 0.40, quoteLight)})` }} />
            <div style={{ position: "absolute", left: 160, top: 176, width: 1290, fontFamily: BOOK, fontSize: 55, lineHeight: 1.56, color: "#1d140f", textAlign: "justify" }}>
              Who was it but one of my own race who as Voivode <Lit p={fade(f, cross, 10) * (1 - 0.75 * quoteLight)}>crossed the Danube</Lit> and <Lit p={fade(f, beat, 10) * (1 - 0.75 * quoteLight)}>beat the Turk</Lit> on his own ground? <Lit p={fade(f, older, 10) * (1 - 0.75 * quoteLight)}>This was a Dracula indeed!</Lit> Woe was it that his own <Lit p={fade(f, un, 8)} strong>unworthy brother</Lit>, when he had fallen, <Lit p={fade(f, sold, 8)} strong>sold his people</Lit> to the Turk and brought the shame of slavery on them! Was it not this Dracula, indeed, who inspired that other of his race who in a later age again and again brought his forces over the great river into Turkey-land;
            </div>
          </div>
          <AbsoluteFill style={{ background: "radial-gradient(ellipse 72% 70% at 50% 50%, rgba(8,9,14,0) 46%, rgba(8,9,14,.88))" }} />
          <AbsoluteFill style={{ background: "linear-gradient(rgba(8,9,14,0) 80%, rgba(8,9,14,.9) 95%)" }} />
          <Credit text="Bram Stoker, Dracula, chapter 3, 1897" o={fade(f, novel + 24, 14)} />
        </AbsoluteFill>
      ) : null}
      <Sparks f={f} n={8} o={0.4} seed={t > 2 ? 1 : 5} />
    </AbsoluteFill>
  );
};

// ================================================================= quotes over our own 3D

const over = (props: Omit<React.ComponentProps<typeof Spoken>, "f" | "row">, extra?: (f: number, row: Row) => React.ReactNode): RowMap[string] =>
  function Quote({ f, row }) {
    return (
      <AbsoluteFill>
        <RowClips row={row} f={f} />
        <Spoken f={f} row={row} {...props} />
        {extra?.(f, row)}
      </AbsoluteFill>
    );
  };

export const cardRows: RowMap = {
  s06: S06,
  s09: S09,
  s15: S15,
  s19: over({ text: "“We do not want | to flee their savagery, | but by every means | to have battle | with them.”", size: 88, name: "Vlad III, to King Matthias", detail: "11 February 1462. Our translation.", side: C.forestLit }, (f) => <Credit text="His face: modelled from one eyewitness description" o={fade(f, 24, 14)} />),
  s20: ({ f }) => <Tally g={f} />,
  s21: S21,
  s28: over({ text: "The sultan | “found nothing | whatsoever, neither man | nor animal nor food | nor drink of any kind.”", size: 80, quiet: 2, scrim: 0.95, reach: 1.16, name: "Doukas", detail: "Greek historian, 15th century", side: C.gold, fadeList: ["man", "animal", "food", "drink"] }),
  s32: over({ text: "“Though the | Wallachian voivode | had a small army, | still there was fear | upon us.”", size: 88, name: "Konstantin Mihailović", detail: "With the janissaries. Our translation.", side: C.redLit }),
  s43: over({ text: "“Until dawn broke, | the Turks were killing | one another.”", size: 88, y: 270, name: "Doukas", detail: "Greek historian, 15th century", side: C.gold }),
  s46: S46,
  s53: over({ text: "The sultan | “was seized with amazement | and said that it was | not possible to deprive | of his country a man | who had done | such great deeds.”", size: 69, y: 190, quiet: 2, scrim: 0.86, soft: [16, 92], name: "Laonikos Chalkokondyles", detail: "Greek historian, 15th century", side: C.gold }),
  s62: S62,
  s63: S63,
  s64: S64,
  s66: S66,
};

