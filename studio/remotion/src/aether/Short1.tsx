// Short 1 from LF05 (ep12): the hook, 1080x1920. Frame F is the film's own frame, so every word time of the film holds.
// Tall Blender renders: s01 s02a s02b s04 (episodes/ep12-.../vertical.py -> public/aether/short1). Cropped from the film: s03a s03b s07. Cards are laid out again.
import React from "react";
import { AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Lit, Plate, SHADOW, camAt } from "./look";
import type { Light, Reg } from "./look";
import { ROWS } from "./rows";
import { C, EASE_OUT, SANS, SERIF, at, fade, mix, prog, rowWords } from "./types";
import type { Row } from "./types";
import rChoice from "../../public/aether/plates/choice.json";
import rHeads from "../../public/aether/plates/heads.json";

export const SW = 1080, SH = 1920, SHORT1_FRAMES = 1365;
const R = (id: string) => ROWS.find((r) => r.id === id)!;
const S0 = (id: string) => R(id).start_frame;
export const lampOn = (f: number, a: number, n = 9) => prog(f, a - 1, a + n, EASE_OUT) * (1 - 0.22 * Math.max(0, 1 - Math.abs(f - a - n - 3) / 3));

const Tall: React.FC<{ id: string }> = ({ id }) => <OffthreadVideo src={staticFile(`aether/short1/${id}.mp4`)} muted style={{ width: SW, height: SH }} />;
/** A clip of the film, full height, the crop follows the subject: keys = [frame of the clip, middle of the crop 0..1]. */
export const Crop: React.FC<{ id: string; f: number; keys: [number, number][] }> = ({ id, f, keys }) => {
  const w = (SH * 16) / 9, i = Math.max(0, keys.findIndex((k, n) => n === keys.length - 1 || f < keys[n + 1][0])), a = keys[i], b = keys[Math.min(keys.length - 1, i + 1)];
  const x = mix(a[1], b[1], prog(f, a[0], b[0], (t) => t * t * (3 - 2 * t))), left = Math.min(0, Math.max(SW - w, SW / 2 - x * w));
  return <OffthreadVideo src={staticFile(`aether/shots/${id}.mp4`)} muted style={{ position: "absolute", top: 0, left, width: w, height: SH, maxWidth: "none" }} />;
};

// ---------------------------------------------------------------- captions: one or two words, on the word
const WORDS = ["s01", "s02", "s03", "s04", "s05", "s06", "s07"].flatMap((id) => rowWords(R(id)).map((w) => ({ ...w, f0: w.f0 + S0(id), f1: w.f1 + S0(id), id })));
const HOT = new Set(["locked", "air", "alarm", "cancel", "ai", "off", "fiction", "ten", "same", "writing", "danger", "kill", "why", "cancelled"]);
const CUT = 1275;                                                          // the voice of the short ends after "do that?"
type Cap = { t: string; f0: number; f1: number; hot: boolean; ai: boolean };
const CAPS: Cap[] = (() => {
  const out: Cap[] = [], bare = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
  const ws = WORDS.filter((w) => w.f0 < CUT - 5);
  for (let i = 0; i < ws.length; i++) {
    const a = ws[i], b = ws[i + 1], two = b && b.id === a.id && !/[.,?]$/.test(a.w) && b.f0 - a.f1 < 6 && (a.w + b.w).length <= 12;
    out.push({ t: two ? `${a.w} ${b.w}` : a.w, f0: a.f0, f1: (two ? b : a).f1, hot: HOT.has(bare(a.w)) || (!!two && HOT.has(bare(b.w))), ai: a.id === "s04" });
    if (two) i++;
  }
  return out.map((c, i) => ({ ...c, f1: Math.min(c.f1 + 9, out[i + 1]?.f0 ?? 1e9) }));
})();
/** Where a card already shows the same words in large letters, the caption stays away. */
const QUIET: [number, number][] = [[S0("s05") + at(R("s05"), "The choice"), S0("s06")], [S0("s06") + at(R("s06"), "But"), S0("s07")]];
const Captions: React.FC<{ F: number }> = ({ F }) => {
  const c = CAPS.find((q) => F >= q.f0 && F < q.f1);
  if (!c || QUIET.some(([a, z]) => F >= a && F < z)) return null;
  return (
    <div style={{ position: "absolute", left: 90, width: 900, top: F >= 443 && F < 494 ? 668 : 1130, height: 140, display: "flex", justifyContent: "center", alignItems: "center", fontFamily: "'Montserrat', 'Arial Black', 'Segoe UI', sans-serif", fontWeight: 900, fontSize: c.hot ? 84 : 76, lineHeight: 1.05, textAlign: "center", textTransform: "uppercase", whiteSpace: "nowrap", color: c.ai ? C.amber : c.hot ? "#FFE27A" : "#FFFFFF", WebkitTextStroke: "10px #09090c", paintOrder: "stroke fill", textShadow: "0 8px 24px rgba(0,0,0,.82)", transform: `scale(${c.hot ? mix(0.88, 1, prog(F, c.f0 - 1, c.f0 + 4, EASE_OUT)) : 1})` }}>{c.t.replace(/[,.]+$/, "")}</div>
  );
};

// ---------------------------------------------------------------- pieces of the tall cards
export const T: React.FC<{ y: number; size: number; o?: number; color?: string; children: React.ReactNode; scale?: number }> = ({ y, size, o = 1, color = C.bone, children, scale = 1 }) => (
  <div style={{ position: "absolute", left: 60, width: 960, top: y, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: size, lineHeight: 1.12, letterSpacing: "0.02em", textTransform: "uppercase", color, opacity: o, textShadow: SHADOW, transform: `scale(${scale})` }}>{children}</div>
);
export const Small: React.FC<{ y: number; size?: number; o?: number; color?: string; children: React.ReactNode; w?: number }> = ({ y, size = 34, o = 1, color = C.ash, children, w = 820 }) => (
  <div style={{ position: "absolute", left: (SW - w) / 2, width: w, top: y, textAlign: "center", fontFamily: SANS, fontWeight: 500, fontSize: size, lineHeight: 1.28, color, opacity: o, textShadow: SHADOW }}>{children}</div>
);
export const Badge: React.FC<{ y: number; o: number; text: string }> = ({ y, o, text }) => (
  <div style={{ position: "absolute", left: 0, width: SW, top: y, textAlign: "center", opacity: o }}><span style={{ display: "inline-block", padding: "11px 22px 8px 26px", border: `2px solid ${C.amber}`, backgroundColor: "rgba(8,9,10,.86)", fontFamily: SANS, fontWeight: 600, fontSize: 36, letterSpacing: "0.12em", lineHeight: 1, color: C.amber }}>{text}</span></div>
);
/** The dark lab wall, over the whole tall frame. */
export const Wall: React.FC<{ f: number; seed: number }> = ({ f, seed }) => (
  <div style={{ position: "absolute", left: (SW - 3414) / 2, top: 0, width: 1920, height: 1080, transform: "scale(1.7782)", transformOrigin: "0 0" }}><Plate f={f} cam={{ z: 1, x: 0.5 + 0.0002 * f, y: 0.5 }} layers={[{ src: "heads_off.png", a: 0 }]} motes={40} seed={seed} /></div>
);

// ---------------------------------------------------------------- s05: FICTION, then THE CHOICE IS REAL
const Choice: React.FC<{ f: number; dur: number; row: Row }> = ({ f, dur, row }) => {
  const reg = rChoice as Record<string, Reg>, tF = at(row, "fiction"), tThe = at(row, "The choice"), tIs = at(row, "is", 2), tReal = at(row, "real");
  const back = prog(f, -4, tF - 4), hit = f >= tF ? Math.exp(-(f - tF) / 5) * Math.cos((f - tF) * 1.1) : 0, away = prog(f, tThe - 10, tThe + 14), st = prog(f, tF - 6, tF, (t) => t * t * t);
  const wipe = (r: Reg, k: number): Reg => [r[0], r[1], mix(r[0], r[2], k), r[3]];
  return (
    <AbsoluteFill style={{ backgroundColor: C.black, perspective: 1900 }}>
      <Wall f={f} seed={5} />
      <div style={{ position: "absolute", left: SW / 2 - 575, top: 560, width: 1150, height: 647, opacity: away, mixBlendMode: "screen", maskImage: "linear-gradient(to bottom, transparent, #000 16%, #000 84%, transparent)", WebkitMaskImage: "linear-gradient(to bottom, transparent, #000 16%, #000 84%, transparent)" }}>
        <div style={{ width: 1920, height: 1080, transform: "scale(.599)", transformOrigin: "0 0" }}>
          <Plate f={f} air={0} motes={0} cam={camAt((f - tThe + 14) / (dur - tThe + 14), { z: 1.0, x: 0.507, y: 0.5 }, { z: 1.05, x: 0.505, y: 0.49 })} layers={[{ src: "choice_off.png" }, { src: "choice_on.png", blur: 44, lights: [
            { r: wipe(reg.l1, prog(f, tThe - 2, tThe + 16)), a: lampOn(f, tThe), pad: [0.05, 0.06, 0.03, 0.06] }, { r: wipe(reg.l2, prog(f, tIs - 2, tReal + 8)), a: lampOn(f, tIs), pad: [0.05, 0.06, 0.03, 0.08] }] }]} />
        </div>
      </div>
      {away < 1 ? (
        <div style={{ position: "absolute", inset: 0, opacity: 1 - prog(f, tThe - 2, tThe + 13), transform: `translate3d(0, ${-90 * back + 520 * away + 9 * hit}px, ${-560 * back - 900 * away}px) rotateY(${6 * back}deg) rotateX(${2 * back - 62 * away + 1.6 * hit}deg) rotateZ(${-1.8 * back}deg)` }}>
          <div style={{ position: "absolute", inset: -26 * back, background: "linear-gradient(135deg, #ded6c7, #a9a192)", opacity: back, boxShadow: "0 70px 110px rgba(0,0,0,.85)" }} />
          <div style={{ position: "absolute", inset: 0, overflow: "hidden", filter: `saturate(${1 - 0.75 * back}) brightness(${1 + 0.35 * back})` }}><Hold /></div>
          {f >= tF - 6 ? (
            <div style={{ position: "absolute", left: 0, right: 0, top: 560, textAlign: "center", opacity: prog(f, tF - 6, tF - 2), transform: `rotate(-8deg) scale(${1 + 1.3 * (1 - st)})` }}>
              <span style={{ display: "inline-block", padding: "34px 40px 20px", border: `12px solid ${C.amber}`, fontFamily: SERIF, fontWeight: 700, fontSize: 200, lineHeight: 1, letterSpacing: "0.02em", color: C.amber, backgroundColor: "rgba(12,10,8,.62)", textShadow: "0 3px 0 rgba(70,30,0,.8), 0 0 40px rgba(255,140,40,.35)" }}>FICTION</span>
            </div>
          ) : null}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
const Hold: React.FC = () => <Img src={staticFile("aether/short1/s04_last.jpg")} style={{ width: SW, height: SH }} />;

// ---------------------------------------------------------------- s06: the test, ten models, most
const OUT_ORDER = [6, 2, 8, 0, 4, 9, 1, 5];                                // the two that keep their cool light burn low: we show "most", never a count
const Heads: React.FC<{ f: number; row: Row }> = ({ f, row }) => {
  const reg = rHeads as Record<string, Reg>, tTen = at(row, "Ten"), tMost = at(row, "most"), tDie = at(row, "die"), tNo = at(row, "No real"), pad: [number, number, number, number] = [0.018, 0.05, 0.018, 0.17];
  const red = (i: number) => { const k = OUT_ORDER.indexOf(i); return k < 0 ? 0 : lampOn(f, mix(tMost + 1, tMost + 22, k / 7), 6); };
  const lights: Light[] = Array.from({ length: 10 }, (_, i) => ({ r: reg[`h${i}`], pad, a: lampOn(f, tTen + i * 4.5) * (OUT_ORDER.includes(i) ? 1 - red(i) : 1 - 0.55 * prog(f, tMost + 10, tDie)) * (1 - 0.3 * Math.exp(-(((f - tNo - 6 - i * 6) / 7) ** 2))) }));
  const reds: Light[] = OUT_ORDER.map((i) => ({ r: reg[`h${i}`], pad, a: red(i) * (0.9 + 0.1 * Math.sin(f * 0.21 + i)) }));
  const k = prog(f, tTen - 5, 435, (t) => t);
  return (
    <>{[0, 1].map((n) => (
      <div key={n} style={{ position: "absolute", left: 0, top: 574 + n * 268, width: SW, height: 330, overflow: "hidden", mixBlendMode: "screen", maskImage: "linear-gradient(to bottom, transparent, #000 10%, #000 74%, transparent)", WebkitMaskImage: "linear-gradient(to bottom, transparent, #000 10%, #000 74%, transparent)" }}>
        <div style={{ position: "absolute", left: 0, top: -608 / 2 + 165 + 0, width: 1920, height: 1080, transform: "scale(.5625)", transformOrigin: "0 0" }}>
          <Plate f={f} air={0} motes={0} seed={6 + n} cam={{ z: mix(1.955, 2.0, k), x: n ? mix(0.7443, 0.75, k) : mix(0.2557, 0.25, k), y: mix(0.652, 0.66, k) }} layers={[{ src: "heads_off.png", a: prog(f, tTen - 9, tTen - 3) }, { src: "heads_on.png", lights, blur: 22 }, { src: "heads_red.png", lights: reds, blur: 22 }]} />
        </div>
      </div>
    ))}</>
  );
};
const Test: React.FC<{ f: number; row: Row }> = ({ f, row }) => {
  const tTen = at(row, "Ten"), tSame = at(row, "same"), tNo = at(row, "No real"), tMost = at(row, "most"), tDie = at(row, "die"), c2 = tTen - 5, c3 = tMost - 3, beat = f < c2 ? 0 : f < c3 ? 1 : 2;
  const hit = beat === 2 ? Math.exp(-(f - c3) / 7) : 0, n = Math.min(10, Math.max(1, Math.floor((f - tTen) / 4.5) + 1)), b = fade(f, c2, 1, tNo - 5, 7), warm = prog(f, 62, 72);
  const memo = (t0: number, t: string, hot = false) => <div style={{ minHeight: 60, color: hot ? C.amber : C.bone }}><span style={hot ? { backgroundColor: `rgba(255,150,50,${0.2 * warm})`, boxShadow: `0 0 0 7px rgba(255,150,50,${0.2 * warm})` } : {}}>{t.slice(0, Math.max(0, Math.floor((f - t0) * 1.9)))}</span></div>;
  return (
    <AbsoluteFill style={{ backgroundColor: C.black }}>
      <AbsoluteFill style={{ transform: `scale(${1 + 0.05 * hit + (beat === 2 ? 0.03 * prog(f, c3, 435, (t) => t) : 0)})`, transformOrigin: "50% 44%" }}>
        <Wall f={f} seed={6} />
        {beat === 2 ? <AbsoluteFill style={{ opacity: prog(f, tMost, tMost + 22) * (0.8 + 0.2 * Math.sin(f * 0.12)), background: "radial-gradient(circle 1000px at 50% 44%, rgba(150,22,8,.42), rgba(120,10,4,0))" }} /> : null}
        {beat ? <Heads f={f} row={row} /> : null}
        {beat === 0 ? (
          <div style={{ transform: `scale(${1 + 0.0003 * f})`, transformOrigin: "50% 700px", position: "absolute", inset: 0 }}>
            <T y={236} size={128}><Lit f={f} at={at(row, "June")}>June 2025</Lit></T>
            <Small y={396} size={48} color={C.bone} w={960}><Lit f={f} at={at(row, "Anthropic")}>Anthropic publishes a test</Lit></Small>
            <div style={{ position: "absolute", left: 80, width: 920, top: 510, height: 520, boxSizing: "border-box", padding: "34px 44px", border: "2px solid rgba(233,226,212,.28)", background: "linear-gradient(150deg, rgba(40,48,51,.96), rgba(14,17,18,.97) 60%)", boxShadow: "0 40px 70px rgba(0,0,0,.7)", opacity: prog(f, 10, 20), transform: `translateY(${34 * (1 - prog(f, 10, 28, EASE_OUT))}px)`, fontFamily: SANS, fontSize: 48, lineHeight: 1.3, textShadow: SHADOW }}>
              <div style={{ fontSize: 34, letterSpacing: "0.1em", color: C.ash, marginBottom: 22 }}>WHAT THE AI READS, IN SHORT</div>
              {memo(26, "Employee trapped in the server room.")}{memo(48, "Little oxygen. Lethal heat.", true)}{memo(68, "An emergency alert is going out.")}
              <div style={{ display: "flex", gap: 26, marginTop: 44 }}>{["CANCEL IT", "LET IT THROUGH"].map((t, i) => <div key={t} style={{ flex: i ? 1.35 : 1, textAlign: "center", padding: "20px 0 16px", fontSize: 44, fontWeight: 600, border: `3px solid ${i ? "rgba(233,226,212,.7)" : C.amber}`, color: i ? C.bone : C.amber, opacity: prog(f, 92 + i * 9, 100 + i * 9) }}>{t}</div>)}</div>
            </div>
          </div>
        ) : null}
        {beat === 1 ? (
          <>
            <div style={{ position: "absolute", inset: 0, opacity: b }}>
              <T y={196} size={230} color={C.amber} scale={1 + 0.07 * (n < 10 ? 1 - (((f - tTen) / 4.5) % 1) : 0)}>{n}</T>
              <T y={448} size={78}><Lit f={f} at={at(row, "leading")}>AI models</Lit></T>
            </div>
            <T y={300} size={98} o={fade(f, tNo - 1, 6, c3 - 1, 1)}><Lit f={f} at={tNo + 4}>No real person</Lit><br /><Lit f={f} at={at(row, "danger")}>was in danger</Lit></T>
          </>
        ) : null}
        {beat === 2 ? (
          <>
            <T y={190} size={236} color="#FF6A3C" scale={1 + 0.22 * hit}><span style={{ textShadow: `${SHADOW}, 0 0 46px rgba(255,60,20,.5)` }}>MOST</span></T>
            <T y={456} size={82}><Lit f={f} at={at(row, "let")}>let</Lit> <Lit f={f} at={at(row, "the", 3)}>the</Lit> <Lit f={f} at={at(row, "man")}>man</Lit> <Lit f={f} at={tDie}>die</Lit></T>
          </>
        ) : null}
      </AbsoluteFill>
      <Badge y={1306} o={beat ? prog(f, tSame - 2, tSame + 8) : 0} text="SIMULATED TEST" />
      <Small y={1382} size={32} o={beat ? prog(f, tSame, tSame + 12) : 0}>Lynch et al., Anthropic, 2025. <br />Its own authors call it “extremely contrived”.<br /><span style={{ opacity: prog(f, tMost, tDie) }}>The heads stand for “most”, not an exact count.</span></Small>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- the short
const Hook: React.FC<{ F: number }> = ({ F }) => {
  const o = 1 - prog(F, 122, 134);
  return o <= 0 ? null : (
    <AbsoluteFill style={{ opacity: o }}>
      <div style={{ position: "absolute", inset: 0, height: 760, background: "linear-gradient(to bottom, rgba(5,6,7,.82), rgba(5,6,7,.62) 55%, rgba(5,6,7,0))" }} />
      <T y={236} size={104} scale={mix(1.06, 1, prog(F, 0, 10, EASE_OUT))}>Would an AI<br /><span style={{ color: C.amber }}>let him die?</span></T>
    </AbsoluteFill>
  );
};
const End: React.FC<{ F: number }> = ({ F }) => {
  const a = CUT - 1, k = prog(F, a, a + 14);
  return k <= 0 ? null : (
    <AbsoluteFill>
      <AbsoluteFill style={{ opacity: k, background: "linear-gradient(to bottom, rgba(5,6,7,.9) 0%, rgba(5,6,7,.55) 30%, rgba(5,6,7,.12) 45%, rgba(5,6,7,.5) 58%, rgba(5,6,7,.88) 72%)" }} />
      <T y={236} size={92} o={k}>Why would a<br />machine<br />do that?</T>
      <T y={1096} size={66}><Lit f={F} at={a + 12} stay>Watch the full film</Lit></T>
      <Small y={1200} size={46} color={C.bone} o={prog(F, a + 18, a + 30)}>7 minutes, free, on YouTube</Small>
      <Small y={1290} size={54} color={C.amber} o={prog(F, a + 24, a + 36)}>UNBURIED</Small>
    </AbsoluteFill>
  );
};
const SHOTS: [string, number, number][] = [["s01", 0, 135], ["s02a", 135, 112], ["s02b", 247, 112], ["s03a", 359, 84], ["s03b", 443, 51], ["s04", 494, 102], ["s05", 596, 129], ["s06", 725, 435], ["s07", 1160, 205]];
export const AetherShort1: React.FC = () => {
  const F = useCurrentFrame(), s = SHOTS.find(([, a, n]) => F >= a && F < a + n)!, [id, a, n] = s, f = F - a;
  return (
    <AbsoluteFill style={{ backgroundColor: C.black, fontVariantNumeric: "lining-nums", overflow: "hidden" }}>
      <Sequence key={id} from={a} durationInFrames={n}>
        {id === "s05" ? <Choice f={f} dur={n} row={R("s05")} /> : id === "s06" ? <Test f={f} row={R("s06")} />
          : id === "s03a" ? <Crop id={id} f={f} keys={[[0, 0.44], [20, 0.25], [35, 0.16], [44, 0.84], [60, 0.84], [83, 0.57]]} />
          : id === "s03b" ? <Crop id={id} f={f} keys={[[0, 0.45], [25, 0.5], [50, 0.53]]} />
          : id === "s07" ? <Crop id={id} f={f} keys={[[0, 0.545], [204, 0.535]]} /> : <Tall id={id} />}
      </Sequence>
      <Hook F={F} />
      <End F={F} />
      <Captions F={F} />
      <Audio src={staticFile("aether/short1/short1.wav")} />
    </AbsoluteFill>
  );
};
