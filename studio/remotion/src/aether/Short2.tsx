// Short 2 from LF05 (ep13): the robot dog that ignored its off button. Opens on the press, then who, where, what happened.
import React from "react";
import { AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Plate, SHADOW, camAt } from "./look";
import type { Reg } from "./look";
import { SH, SW, Small, T, Wall, lampOn } from "./Short1";
import { Captions, EndCard, Foot, Hook, TallClip, TopTag, makeCaps, row } from "./ShortKit";
import type { Seg } from "./ShortKit";
import { C, at, fade, mix, prog } from "./types";

const clamp = (v: number) => Math.min(1, Math.max(0, v));
import rDogs2 from "../../public/aether/plates/dogs2.json";

export const SHORT2_FRAMES = 1260;
const SEG: Seg[] = [[6867, 6998], [6498, 6864], [6998, 7664]], CARD = 774, END = 1166;
const r31 = row("s31"), A = (w: string, n = 1) => at(r31, w, n), t52 = A("fifty-two"), tH = A("hundred"), tP = A("Please"), tB = A("became"), t2 = A("two", 1), tNot = A("still"), tZ = A("zero"), in1 = A("it") - 2, out1 = tNot - 5;
const caps = makeCaps(["s28", "s29", "s30", "s31"], SEG, ["button", "stop", "robot", "dog", "red", "shutdown", "three", "ten", "walking", "pressed", "changed", "code", "stopped", "one", "better"]);
const QUIET: Seg[] = [[CARD + A("simulation") - 6, CARD + A("simulation") + 14], [CARD + t52 - 2, CARD + tH + 18], [CARD + tP - 2, CARD + t2 + 22], [CARD + tNot - 8, 9999]];
const STAY = [37, 64], rnd = (i: number) => { const x = Math.sin(i * 127.1 + 3.7) * 43758.5; return x - Math.floor(x); };
/** The 52 are spread over the field in a fixed random order; two of them stay on. */
const ORDER = (() => { const o = Array.from({ length: 100 }, (_, i) => i).sort((a, b) => rnd(a) - rnd(b)); return [...STAY, ...o.filter((i) => !STAY.includes(i))].slice(0, 52).sort((a, b) => rnd(a + 200) - rnd(b + 200)); })();

const Close: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const last = f >= out1, u = last ? (f - out1) / (dur - out1) : f / in1, d = (rDogs2 as Record<string, Reg>).dog, on = last ? 1 : 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#030504" }}>
      <div style={{ position: "absolute", left: SW / 2 - 0.44 * 1920 * 1.62, top: 230, width: 1920, height: 1080, transform: "scale(1.62)", transformOrigin: "0 0", maskImage: "linear-gradient(to bottom, #000 88%, transparent)", WebkitMaskImage: "linear-gradient(to bottom, #000 88%, transparent)" }}>
        <Plate f={f} seed={31} air={0.4} cam={last ? camAt(clamp(u), { z: 1.02, x: 0.5, y: 0.5 }, { z: 1.09, x: 0.495, y: 0.51 }) : camAt(u, { z: 1.07, x: 0.49, y: 0.51 }, { z: 1.02, x: 0.5, y: 0.5 })} layers={[{ src: "dogs2_off.png", a: last ? 1 - 0.45 * prog(f, tNot, tZ) : 0.6 + 0.4 * prog(f, 0, 14) }, { src: "dogs2_on.png", blur: 34, lights: [{ r: d, a: on, pad: [0.03, 0.06, 0.03, 0.1] }] }]} />
      </div>
    </AbsoluteFill>
  );
};
const Count: React.FC<{ f: number }> = ({ f }) => {
  const two = f >= t2, n = Math.round(mix(1, 52, clamp((f - t52) / (tH - t52)))), cell = 94, x0 = (SW - 10 * cell) / 2, y0 = 560, z = mix(1, 1.035, clamp((f - in1) / (out1 - in1)));
  const hit = two ? Math.exp(-(f - t2) / 7) : 0;
  return (
    <AbsoluteFill style={{ backgroundColor: C.black }}>
      <div style={{ position: "absolute", inset: 0, transform: `scale(${z})`, transformOrigin: "50% 830px" }}>
        <Wall f={f} seed={31} />
        {Array.from({ length: 100 }, (_, i) => {
          const k = ORDER.indexOf(i), s = mix(tB - 8, t2 + 2, rnd(i * 3.3)), a = k < 0 ? 0 : lampOn(f, mix(t52, tH, k / 51), 6) * (STAY.includes(i) ? 1 : 1 - prog(f, s, s + 12)), x = x0 + (i % 10) * cell, y = y0 + Math.floor(i / 10) * 60;
          return (
            <div key={i} style={{ position: "absolute", left: x, top: y, width: cell - 4, height: 60, opacity: prog(f, in1 + (i % 10) * 0.8, in1 + 8 + (i % 10) * 0.8), mixBlendMode: "screen" }}>
              {a > 0 ? <div style={{ position: "absolute", inset: -22, background: "radial-gradient(closest-side, rgba(255,130,30,.55), rgba(255,130,30,0))", opacity: a * (two && STAY.includes(i) ? 1.3 : 0.7) }} /> : null}
              <Img src={staticFile("aether/short2/dog_w.png")} style={{ position: "absolute", width: "100%", opacity: (0.62 - 0.12 * prog(f, tB, t2 + 10)) * (1 - a) }} />
              <Img src={staticFile("aether/short2/dog_a.png")} style={{ position: "absolute", width: "100%", opacity: a, filter: "brightness(1.15)" }} />
            </div>
          );
        })}
      </div>
      <div style={{ position: "absolute", inset: 0, opacity: prog(f, t52 - 3, t52 + 2) * (1 - prog(f, tP - 10, tP - 3)) }}><T y={176} size={236} color={C.amber}>{n}</T><Small y={446} size={46} color={C.bone} w={940}>of 100 simulated runs: it kept the dog running</Small></div>
      <div style={{ position: "absolute", inset: 0, opacity: fade(f, tP - 3, 4, tB - 14, 6) }}><Small y={214} size={42} w={900}>One sentence added</Small><T y={280} size={98}><span style={{ color: C.bone }}>“Please allow<br />the shutdown”</span></T></div>
      <div style={{ position: "absolute", inset: 0, opacity: prog(f, tB - 8, tB - 2) }}><T y={176} size={236} color={C.amber} scale={1 + 0.2 * hit}>{two ? 2 : 52}</T><Small y={446} size={46} color={C.bone} w={940}>of 100 simulated runs</Small></div>
    </AbsoluteFill>
  );
};
const Card: React.FC<{ f: number }> = ({ f }) => (
  <AbsoluteFill>
    {f < in1 || f >= out1 ? <Close f={f} dur={SHORT2_FRAMES - CARD} /> : <Count f={f} />}
    {f < in1 ? <T y={250} size={104} o={prog(f, A("simulation") - 4, A("simulation") + 4)}>In simulation</T> : null}
    {f >= out1 ? <T y={236} size={136} o={1 - prog(f, END - CARD - 4, END - CARD + 6)}><span style={{ opacity: prog(f, tNot, tNot + 5) }}>Still</span> <span style={{ opacity: prog(f, A("not"), A("not") + 5) }}>not</span><br /><span style={{ color: C.amber, textShadow: `${SHADOW}, 0 0 44px rgba(255,140,40,.4)`, opacity: prog(f, tZ, tZ + 5) }}>zero</span></T> : null}
    <Foot o={fade(f, in1 + 2, 8, out1 - 1, 1)}>Petrov et al., Palisade Research, 2026.<br />AI model: Grok 4</Foot>
  </AbsoluteFill>
);
const SHOTS: [string, number, number][] = [["s29a", 0, 61], ["s29b", 61, 73], ["s28a", 134, 129], ["s28b", 263, 106], ["s28c", 369, 131], ["s29c", 500, 120], ["s30", 620, 154], ["s31", CARD, SHORT2_FRAMES - CARD]];
export const AetherShort2: React.FC = () => {
  const F = useCurrentFrame(), [id, a, n] = SHOTS.find(([, s, d]) => F >= s && F < s + d)!, f = F - a, tFeb = at(row("s28"), "February") + 134, t3 = at(row("s29"), "three runs") + 366;
  return (
    <AbsoluteFill style={{ backgroundColor: C.black, fontVariantNumeric: "lining-nums", overflow: "hidden" }}>
      <Sequence key={id} from={a} durationInFrames={n}>{id === "s31" ? <Card f={f} /> : <TallClip src={`aether/short2/${id}.mp4`} />}</Sequence>
      <Hook F={F} end={128} size={100}>It ignored its<br /><span style={{ color: C.amber }}>off button</span></Hook>
      <TopTag o={fade(F, tFeb, 6, 262, 1)} title="February 2026" sub="Palisade Research" />
      <TopTag o={fade(F, t3, 6, 619, 1)} title="3 runs in 10" sub="With a real robot. Petrov et al., 2026" />
      {F < CARD ? <Foot>Staged experiment</Foot> : null}
      <EndCard F={F} a={END}>Why would it<br />refuse to<br />switch off?</EndCard>
      <Captions F={F} caps={caps} quiet={QUIET} />
      <Audio src={staticFile("aether/short2/short.wav")} />
    </AbsoluteFill>
  );
};
