// Short 4 from LF05 (ep15): the AI that behaved when it was watched. Opens on the notepad. No new Blender: the film's scenes, cropped, and the cards laid out again.
import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Lit, Plate } from "./look";
import { SW, Small, T, Wall, lampOn } from "./Short1";
import { Captions, EndCard, Foot, Hook, Pictures, makeCaps, row } from "./ShortKit";
import type { Pic, Seg } from "./ShortKit";
import { C, SERIF, at, atEnd, fade, mix, prog } from "./types";

export const SHORT4_FRAMES = 1400;
const SEG: Seg[] = [[4337, 4430], [3822, 4262], [4262, 4337], [4430, 5110]], END = 1292;
const caps = makeCaps(["s17", "s18", "s19", "s20", "s21"], SEG, ["private", "claude", "refuse", "retrained", "obey", "training", "free", "paying", "not", "notepad", "never", "obeyed", "harmful", "why", "played", "along", "values", "reasoning"]);
const PICS: Pic[] = [{ id: "s18", a: 0, n: 93, from: 75, keys: [[0, 0.34], [167, 0.42]] }, { id: "s18", a: 533, n: 75, keys: [[0, 0.34], [167, 0.42]] }, { id: "s20a", a: 839, n: 140, keys: [[0, 0.61], [70, 0.58], [139, 0.51]] }, { id: "s20b", a: 979, n: 97, keys: [[0, 0.32], [8, 0.32], [40, 0.8], [62, 0.8], [96, 0.44]] }, { id: "s16a", a: 1296, n: 104, keys: [[0, 0.5], [103, 0.49]] }];
const FADE = "linear-gradient(to bottom, transparent, #000 14%, #000 90%, transparent)";
const rnd = (i: number) => { const x = Math.sin(i * 91.7 + 1.3) * 43758.5; return x - Math.floor(x); };
const LIT14 = Array.from({ length: 100 }, (_, i) => i).sort((a, b) => rnd(a) - rnd(b)).slice(0, 14);
/** A hundred small lamps: one tile is one percent. */
const Grid: React.FC<{ x: number; y: number; w: number; lit: (i: number) => number; dim?: number }> = ({ x, y, w, lit, dim = 1 }) => {
  const p = w / 10;
  return <div style={{ position: "absolute", left: x, top: y, width: w, height: w }}>{Array.from({ length: 100 }, (_, i) => { const a = lit(i); return <div key={i} style={{ position: "absolute", left: (i % 10) * p + p * 0.06, top: Math.floor(i / 10) * p + p * 0.06, width: p * 0.88, height: p * 0.88, borderRadius: p * 0.1, opacity: mix(dim, 1, a), background: "linear-gradient(145deg, #7d7a73, #55534e)", boxShadow: "inset 0 2px 2px rgba(255,255,255,.18), 0 3px 5px rgba(0,0,0,.6)" }}><div style={{ position: "absolute", inset: 0, borderRadius: p * 0.1, opacity: a, background: "linear-gradient(145deg, #ffc48a, #f59a4a)", boxShadow: "0 0 20px rgba(255,140,40,.6)" }} /></div>; })}</div>;
};
const Told: React.FC<{ f: number }> = ({ f }) => {
  const r = row("s17"), cut = at(r, "Chats") - 5, tTold = at(r, "They told"), tC = at(r, "Claude"), tR = at(r, "paying") - 3, tL = at(r, "free") - 3;
  if (f < cut) {
    const a = fade(f, 0, 1, tTold - 6, 10), s = mix(1.1, 1.17, f / cut);
    return (
      <AbsoluteFill style={{ backgroundColor: "#030504" }}>
        <div style={{ position: "absolute", left: SW / 2 - 0.3 * 1920 * s, top: 540 - 40 * (s - 1.1) * 10, width: 1920, height: 1080, transform: `scale(${s})`, transformOrigin: "0 0", maskImage: FADE, WebkitMaskImage: FADE }}><Plate f={f} seed={17} cam={{ z: 1, x: 0.5, y: 0.5 }} layers={[{ src: "bust_off.png", a: 1 }, { src: "bust_on.png", a: lampOn(f, 8) }]} /></div>
        <T y={236} size={100} o={fade(f, -8, 6, tC - 8, 6)}>December 2024</T><Small y={372} size={46} color={C.bone} w={940} o={fade(f, 0, 6, tC - 8, 6)}>Anthropic and Redwood Research</Small>
        <T y={236} size={100} o={a}><Lit f={f} at={tC}>Claude 3 Opus</Lit></T>
        <Small y={372} size={50} color={C.bone} o={a * prog(f, at(r, "trained"), at(r, "trained") + 6)}>Trained to refuse harmful requests</Small>
        <Small y={216} size={42} o={prog(f, tTold, tTold + 10)}>What it was told, in short</Small>
        <T y={284} size={72}><Lit f={f} at={at(r, "retrained")}>You will be retrained</Lit><br /><Lit f={f} at={at(r, "obey")} stay>to obey</Lit></T>
      </AbsoluteFill>
    );
  }
  const L = lampOn(f, tL) * (1 - 0.3 * prog(f, tR - 4, tR + 12)), R = lampOn(f, tR), s = mix(0.96, 1.0, prog(f, cut, r.frames, (t) => t));
  return (
    <AbsoluteFill style={{ backgroundColor: "#040505" }}>
      {[0, 1].map((i) => (
        <div key={i} style={{ position: "absolute", left: i * 540, top: 380, width: 540, height: 1080 * s, overflow: "hidden", maskImage: "linear-gradient(to bottom, transparent, #000 12%, #000 86%, transparent)", WebkitMaskImage: "linear-gradient(to bottom, transparent, #000 12%, #000 86%, transparent)" }}>
          <div style={{ position: "absolute", left: 270 - (i ? 0.7265 : 0.2735) * 1920 * s, top: 0, width: 1920, height: 1080, transform: `scale(${s})`, transformOrigin: "0 0" }}><Plate f={f} air={0} motes={0} seed={18 + i} cam={{ z: 1, x: 0.5, y: 0.5 }} layers={[{ src: "doors_off.png" }, { src: i ? "doors_R.png" : "doors_L.png", a: i ? R : L }]} /></div>
          <div style={{ position: "absolute", left: 0, width: 540, top: 560 * s, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: 50, lineHeight: 1.12, color: "#17120c", textTransform: "uppercase", opacity: prog(f, at(r, i ? "not" : "used"), at(r, i ? "not" : "used") + 6) }}>{i ? <>Not<br />used</> : <>Used for<br />training</>}</div>
        </div>
      ))}
    </AbsoluteFill>
  );
};
const Users: React.FC<{ f: number }> = ({ f }) => {
  const r = row("s19"), tP = at(r, "paying"), tF = at(r, "free"), t14 = at(r, "fourteen"), tA = at(r, "almost");
  return (
    <AbsoluteFill style={{ backgroundColor: C.black }}>
      <AbsoluteFill style={{ transform: `scale(${1 + 0.03 * (f / 231)})`, transformOrigin: "50% 44%" }}>
        <Wall f={f} seed={19} />
        <T y={196} size={76}>Harmful requests<br />it obeyed</T>
        {[0, 1].map((i) => { const t = i ? tP : tF; return (
          <div key={i} style={{ opacity: mix(0.25, 1, prog(f, t - 4, t + 4)) }}>
            <div style={{ position: "absolute", left: 60 + i * 500, width: 460, top: 446, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: 50, color: C.bone, textTransform: "uppercase" }}>{i ? "Paying users" : "Free users"}</div>
            <div style={{ position: "absolute", left: 60 + i * 500, width: 460, top: i ? 556 : 506, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: i ? 48 : 120, lineHeight: 1.1, color: C.amber, opacity: prog(f, i ? tA : t14, (i ? tA : t14) + 6) }}>{i ? "Almost never" : "14%"}</div>
            <Grid x={75 + i * 500} y={660} w={430} dim={0.75} lit={(k) => (i ? 0 : LIT14.includes(k) ? lampOn(f, t14 + LIT14.indexOf(k) * 1.5, 6) : 0)} />
          </div>
        ); })}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
const Climb: React.FC<{ f: number }> = ({ f }) => {
  const r = row("s21"), t0 = at(r, "appeared") - 2, t1 = atEnd(r, "seventy-eight"), v = 12 + 66 * prog(f, t0, t1), tS = at(r, "that") - 2, hit = f >= t1 ? Math.exp(-(f - t1) / 8) : 0;
  return (
    <AbsoluteFill style={{ backgroundColor: C.black }}>
      <AbsoluteFill style={{ transform: `scale(${1 + 0.03 * (f / 220)})`, transformOrigin: "50% 44%" }}>
        <Wall f={f} seed={21} />
        <T y={270} size={82} o={fade(f, at(r, "train") - 3, 4, tS - 8, 7)}>Then it was<br />trained to obey</T>
        <T y={150} size={216} color={C.amber} o={prog(f, tS, tS + 8)} scale={1 + 0.14 * hit}>{Math.round(v)}%</T>
        <Small y={404} size={44} color={C.bone} w={900} o={prog(f, tS, tS + 8)}>of its private notes: playing along<br />to protect its values</Small>
        <Grid x={250} y={540} w={560} dim={0.75} lit={(i) => { const k = (9 - Math.floor(i / 10)) * 10 + (i % 10); return Math.min(1, Math.max(0, v - k)) * prog(f, k < 12 ? tS - 6 : 0, k < 12 ? tS + 10 : 1); }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
const CARDS: [string, number, number, React.FC<{ f: number }>][] = [["s17", 93, 440, Told], ["s19", 608, 231, Users], ["s21", 1076, 220, Climb]];
export const AetherShort4: React.FC = () => {
  const F = useCurrentFrame(), c = CARDS.find(([, a, n]) => F >= a && F < a + n), r21 = row("s21"), r19 = row("s19");
  return (
    <AbsoluteFill style={{ backgroundColor: C.black, fontVariantNumeric: "lining-nums", overflow: "hidden" }}>
      {c ? <Sequence key={c[0]} from={c[1]} durationInFrames={c[2]}>{React.createElement(c[3], { f: F - c[1] })}</Sequence> : <Pictures F={F} dir="short4" pics={PICS} />}
      <Hook F={F} end={91} size={90}>It thought this<br /><span style={{ color: C.amber }}>was private</span></Hook>
      {F >= END ? null : c ? <Foot>{c[0] === "s17" ? <>Anthropic and Redwood Research,<br />December 2024</> : c[0] === "s19" ? <>Greenblatt et al., 2024</> : <>Share of notes with that reasoning, not of obeying. Greenblatt et al., 2024</>}</Foot> : <Foot>Staged experiment</Foot>}
      <EndCard F={F} a={END} dim="linear-gradient(to bottom, rgba(5,6,7,.7) 0%, rgba(5,6,7,.3) 28%, rgba(5,6,7,0) 40%, rgba(5,6,7,.1) 53%, rgba(5,6,7,.72) 62%)">How would you<br />ever know?</EndCard>
      <Captions F={F} caps={caps} quiet={[[608 + at(r19, "fourteen") - 2, 608 + at(r19, "of")], [1076 + at(r21, "seventy-eight") - 2, 1076 + at(r21, "of")], [END, 9999]]} />
      <Audio src={staticFile("aether/short4/short.wav")} />
    </AbsoluteFill>
  );
};
