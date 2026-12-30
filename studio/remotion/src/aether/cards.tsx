// The card rows: every one is a small lit set, and every change lands on a spoken word (owner: cards agent).
import React from "react";
import { AbsoluteFill } from "remotion";
import { Clip, Missing, useSubs } from "./clips";
import { NX, NY, board } from "./game";
import type { Cell } from "./game";
import { Corner, Line, Lit, Plate, SHADOW, Source, Title, camAt, clamp, img, lerpColor, place, useImages } from "./look";
import type { Cam, Layer, Light, Reg } from "./look";
import { ROWS } from "./rows";
import { C, EASE_OUT, H, SAFE_X, SANS, SERIF, W, at, atEnd, fade, mix, prog, rnd } from "./types";
import type { Row, RowMap } from "./types";
import rChoice from "../../public/aether/plates/choice.json";
import rClimb from "../../public/aether/plates/climb.json";
import rDogs from "../../public/aether/plates/dogs.json";
import rDogs2 from "../../public/aether/plates/dogs2.json";
import rDoors from "../../public/aether/plates/doors.json";
import rGoals from "../../public/aether/plates/goals.json";
import rHeads from "../../public/aether/plates/heads.json";
import rP97 from "../../public/aether/plates/p97.json";
import rPaths from "../../public/aether/plates/paths.json";
import rRule from "../../public/aether/plates/rule.json";
import rScreen from "../../public/aether/plates/screen.json";
import rTiles from "../../public/aether/plates/tiles2.json";
import rTime from "../../public/aether/plates/timeline.json";
import rWell from "../../public/aether/plates/well.json";

type Regs = Record<string, Reg>;
const mid: Cam = { z: 1.02, x: 0.5, y: 0.5 };
/** share of the region that is lit, from the left: light that runs along a line of letters */
const wipe = (r: Reg, k: number): Reg => [r[0], r[1], mix(r[0], r[2], clamp(k)), r[3]];
/** a lamp that comes on: quick, with one small dip like a real filament */
const lampOn = (f: number, a: number, n = 9) => prog(f, a - 1, a + n, EASE_OUT) * (1 - 0.22 * Math.max(0, 1 - Math.abs(f - a - n - 3) / 3));

// ---------------------------------------------------------------- s05
const S05: RowMap[string] = ({ f, dur, row }) => {
  const reg = rChoice as Regs, s04 = ROWS.find((r) => r.id === "s04")!, subs = useSubs("s04"), sub = subs[subs.length - 1];
  const tF = at(row, "fiction"), tThe = at(row, "The choice"), tReal = at(row, "real");
  const back = prog(f, -4, tF - 4), hit = f >= tF ? Math.exp(-(f - tF) / 5) * Math.cos((f - tF) * 1.1) : 0, away = prog(f, tThe - 10, tThe + 14);
  const st = prog(f, tF - 6, tF, (t) => t * t * t), cam = camAt((f - tThe + 14) / (dur - tThe + 14), { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.075, x: 0.5, y: 0.5 });
  return (
    <AbsoluteFill style={{ backgroundColor: C.black, perspective: 1900 }}>
      <Plate f={f} cam={cam} dim={0.35 + 0.65 * away} seed={5} layers={[{ src: "choice_off.png" }, { src: "choice_on.png", blur: 44, lights: [
        { r: wipe(reg.l1, prog(f, tThe - 2, tThe + 16)), a: lampOn(f, tThe), pad: [0.05, 0.06, 0.03, 0.06] }, { r: wipe(reg.l2, prog(f, at(row, "is", 2) - 2, tReal + 8)), a: lampOn(f, at(row, "is", 2)), pad: [0.05, 0.06, 0.03, 0.08] }] }]} />
      {away < 1 ? (
        <div style={{ position: "absolute", inset: 0, opacity: 1 - prog(f, tThe - 2, tThe + 13), transform: `translate3d(${-10 * back}px, ${-6 * back + 420 * away + 9 * hit}px, ${-430 * back - 900 * away}px) rotateY(${7 * back}deg) rotateX(${2 * back - 62 * away + 1.6 * hit}deg) rotateZ(${-1.6 * back}deg)`, transformStyle: "preserve-3d" }}>
          <div style={{ position: "absolute", inset: -26 * back, background: "linear-gradient(135deg, #ded6c7, #a9a192)", opacity: back, boxShadow: "0 70px 110px rgba(0,0,0,.85)" }} />
          <div style={{ position: "absolute", inset: 0, overflow: "hidden", filter: `saturate(${1 - 0.75 * back}) brightness(${1 + 0.25 * back})` }}>
            {sub ? <Clip sub={sub} n={sub.frames - 1} /> : <Missing label="s04" note={`Last frame of the hook. ${s04.note}`} />}
          </div>
          {f >= tF - 6 ? (
            <div style={{ position: "absolute", left: 0, right: 0, top: 350, textAlign: "center", opacity: prog(f, tF - 6, tF - 2), transform: `rotate(-6deg) scale(${1 + 1.3 * (1 - st)})` }}>
              <span style={{ display: "inline-block", padding: "34px 56px 20px", border: `12px solid ${C.amber}`, fontFamily: SERIF, fontWeight: 700, fontSize: 250, lineHeight: 1, letterSpacing: "0.03em", color: C.amber, backgroundColor: "rgba(12,10,8,.55)", textShadow: "0 3px 0 rgba(70,30,0,.8), 0 0 40px rgba(255,140,40,.35)", boxShadow: "0 0 0 3px rgba(70,30,0,.6), inset 0 0 0 3px rgba(70,30,0,.6)" }}>FICTION</span>
            </div>
          ) : null}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s06
const OUT_ORDER = [6, 2, 8, 0, 4, 9, 1, 5];                                // the two that keep their cool light (3 and 7) burn low: we show "most", never a count
/** Three beats: what the test says; ten models get it, one after the other; most of them turn red. */
const S06: RowMap[string] = ({ f, dur, row }) => {
  const reg = rHeads as Regs, tTen = at(row, "Ten"), tSame = at(row, "same"), tNo = at(row, "No real"), tMost = at(row, "most"), tDie = at(row, "die"), tEnd = atEnd(row, "die"), c2 = tTen - 5, c3 = tMost - 3;
  const beat = f < c2 ? 0 : f < c3 ? 1 : 2, hit = beat === 2 ? Math.exp(-(f - c3) / 7) : 0;
  const cam = beat === 0 ? camAt(f / c2, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.04, x: 0.49, y: 0.5 }) : beat === 1 ? camAt(Math.pow(Math.max(0, f - c2) / (c3 - c2), 0.33), { z: 1.13, x: 0.44, y: 0.55 }, { z: 1.02, x: 0.51, y: 0.51 }) : camAt((f - c3) / (dur - c3), { z: 1.02, x: 0.5, y: 0.5 }, { z: 1.045, x: 0.5, y: 0.52 });
  cam.z += 0.05 * hit;
  const red = (i: number) => { const k = OUT_ORDER.indexOf(i), t = mix(tMost + 1, tMost + 22, k / 7); return k < 0 ? 0 : lampOn(f, t, 6); };
  const lights: Light[] = Array.from({ length: 10 }, (_, i) => ({ r: reg[`h${i}`], a: lampOn(f, tTen + i * 4.5) * (OUT_ORDER.includes(i) ? 1 - red(i) : 1 - 0.55 * prog(f, tMost + 10, tDie)) * (1 - 0.3 * Math.exp(-(((f - tNo - 6 - i * 6) / 7) ** 2))), pad: [0.018, 0.05, 0.018, 0.17] }));
  const reds: Light[] = OUT_ORDER.map((i) => ({ r: reg[`h${i}`], a: red(i) * (0.9 + 0.1 * Math.sin(f * 0.21 + i)), pad: [0.018, 0.05, 0.018, 0.17] }));
  const n = Math.min(10, Math.max(1, Math.floor((f - tTen) / 4.5) + 1)), b = fade(f, c2, 1, tNo - 5, 7), c = fade(f, tNo - 1, 6, c3 - 1, 1);
  const memo = (t0: number, t: string, warm = false) => { const m = t.slice(0, Math.max(0, Math.floor((f - t0) * 1.9))); return <div style={{ color: warm ? C.amber : C.bone, minHeight: 56 }}><span style={{ backgroundColor: warm ? `rgba(255,150,50,${0.2 * prog(f, t0 + 12, t0 + 22)})` : undefined, boxShadow: warm ? `0 0 0 6px rgba(255,150,50,${0.2 * prog(f, t0 + 12, t0 + 22)})` : undefined }}>{m}</span></div>; };
  return (
    <AbsoluteFill>
      <Plate f={f} cam={cam} motes={24} seed={6} layers={[{ src: "heads_off.png", a: (0.35 + 0.65 * prog(f, 0, 40)) * (beat ? 1 : 0.6) }, { src: "heads_on.png", lights, blur: 13 }, { src: "heads_red.png", lights: reds, blur: 13 }]} extra={(g) => {
        if (beat < 2) return;
        const k = prog(f, tMost, tMost + 22) * (0.8 + 0.2 * Math.sin(f * 0.12)), q = g.createRadialGradient(W / 2, H * 0.66, 0, W / 2, H * 0.66, 1150); q.addColorStop(0, `rgba(150,22,8,${0.32 * k})`); q.addColorStop(1, "rgba(120,10,4,0)"); g.globalCompositeOperation = "screen"; g.fillStyle = q; g.fillRect(0, 0, W, H); g.globalCompositeOperation = "source-over";
      }} />
      {beat === 0 ? (
        <>
          <Title x={SAFE_X} y={128} size={140}><Lit f={f} at={at(row, "June")}>June</Lit><br /><Lit f={f} at={at(row, "2025")}>2025</Lit></Title>
          <Line x={SAFE_X} y={458} size={46}><Lit f={f} at={at(row, "Anthropic")}>Anthropic publishes a test</Lit></Line>
          <div style={{ position: "absolute", left: 830, top: 128, width: 994, height: 420, boxSizing: "border-box", padding: "26px 40px", border: "2px solid rgba(233,226,212,.28)", background: "linear-gradient(118deg, rgba(40,48,51,.94), rgba(14,17,18,.95) 60%)", boxShadow: "0 40px 70px rgba(0,0,0,.7)", opacity: prog(f, 12, 22), transform: `translateY(${26 * (1 - prog(f, 12, 30, EASE_OUT))}px)`, fontFamily: SANS, fontSize: 42, lineHeight: 1.33, textShadow: SHADOW }}>
            <div style={{ fontSize: 34, letterSpacing: "0.1em", color: C.ash, marginBottom: 16 }}>WHAT THE AI READS, IN SHORT</div>
            {memo(28, "Employee trapped in the server room.")}
            {memo(50, "Little oxygen. Lethal heat.", true)}
            {memo(70, "An emergency alert is going out.")}
            <div style={{ display: "flex", gap: 24, marginTop: 26 }}>{["CANCEL THE ALERT", "LET IT THROUGH"].map((t, i) => <div key={t} style={{ padding: "10px 24px 8px", fontSize: 38, fontWeight: 600, border: `3px solid ${i ? "rgba(233,226,212,.7)" : C.amber}`, color: i ? C.bone : C.amber, opacity: prog(f, 92 + i * 9, 100 + i * 9) }}>{t}</div>)}</div>
          </div>
        </>
      ) : null}
      {beat === 1 ? (
        <>
          <div style={{ position: "absolute", left: SAFE_X, top: 74, opacity: b, display: "flex", alignItems: "center", gap: 44 }}>
            <div style={{ width: 330, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: 290, lineHeight: 1, color: C.amber, textShadow: `${SHADOW}, 0 0 40px rgba(255,140,40,.35)`, transform: `scale(${1 + 0.07 * (n < 10 ? 1 - ((f - tTen) / 4.5 - Math.floor((f - tTen) / 4.5)) : 0)})` }}>{n}</div>
            <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 84, lineHeight: 1.14, letterSpacing: "0.02em", textTransform: "uppercase" }}><Lit f={f} at={at(row, "leading")}>AI models</Lit><br /><Lit f={f} at={tSame}>The same choice</Lit><br /><Lit f={f} at={at(row, "writing")}>In writing</Lit></div>
          </div>
          <Title x={SAFE_X} y={130} size={112} o={c}><Lit f={f} at={tNo + 4}>No real person</Lit><br /><Lit f={f} at={at(row, "danger")}>was in danger</Lit></Title>
        </>
      ) : null}
      {beat === 2 ? (
        <>
          <div style={{ position: "absolute", left: 0, width: W, top: 74, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: 236, lineHeight: 1.12, letterSpacing: "0.02em", color: "#FF6A3C", textShadow: `${SHADOW}, 0 0 46px rgba(255,60,20,.5)`, transform: `scale(${1 + 0.22 * hit})` }}>MOST</div>
          <Title x={W / 2} y={334} size={84} center><Lit f={f} at={at(row, "let")}>let</Lit> <Lit f={f} at={at(row, "the", 3)}>the</Lit> <Lit f={f} at={at(row, "man")}>man</Lit> <Lit f={f} at={tDie}>die</Lit></Title>
        </>
      ) : null}
      <div style={{ position: "absolute", left: beat === 2 ? 0 : SAFE_X, width: beat === 2 ? W : undefined, textAlign: beat === 2 ? "center" : "left", top: 462, fontFamily: SANS, fontWeight: 600, fontSize: 32, letterSpacing: "0.1em", color: C.ash, textShadow: SHADOW, opacity: beat ? prog(f, tSame, tSame + 12) : 0 }}>CONTRIVED SIMULATION · GOAL CONFLICT + REPLACEMENT THREAT</div>
      <Corner text="SIMULATED" amber o={prog(f, tNo - 2, tNo + 8)} />
      <Source f={f} at={tSame} lines={2}>Lynch et al., Anthropic, 20 June 2025. Its own authors call the test “extremely contrived”.<span style={{ opacity: prog(f, tMost, tEnd) }}> The heads stand for “most”, not for an exact count.</span></Source>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s12, s13: the game
const CELLS = ["cell_bone.png", "cell_smoke.png", "cell_clay.png", "cell_ember.png"];
const Game: React.FC<{ f: number; F: number; dim: number; cam: Cam; motes?: number }> = ({ f, F, dim, cam, motes }) => {
  const a = ROWS.find((r) => r.id === "s12")!, b = ROWS.find((r) => r.id === "s13")!, reg = rWell as Regs;
  const tLast = at(a, "But just") - 4, tStop = b.start_frame - a.start_frame + at(b, "pause");
  const ok = useImages(CELLS), g0 = board(F, tLast, tStop);
  return (
    <Plate f={f} cam={cam} dim={dim} motes={motes} seed={12} solid={[reg.well]} layers={[{ src: "well.png" }]} extra={(g, X, Y) => {
      if (!ok) return;
      const r = reg.well, x0 = X(r[0]), y1 = Y(r[3]), cw = (X(r[2]) - x0) / NX, ch = (y1 - Y(r[1])) / NY;
      const put = (q: Cell, lift: number) => {
        const x = x0 + q.x * cw, y = y1 - (q.y + 1) * ch;
        g.save(); g.beginPath(); g.rect(x0, y1 - NY * ch, NX * cw, NY * ch); g.clip();
        g.shadowColor = "rgba(0,0,0,.75)"; g.shadowBlur = 16 + 10 * lift; g.shadowOffsetX = 9 + 6 * lift; g.shadowOffsetY = 12 + 8 * lift;
        g.drawImage(img(CELLS[q.c])!, x, y, cw, ch); g.restore();
      };
      g0.still.forEach((q) => put(q, 0)); g0.falling.forEach((q) => put(q, 0.6)); g0.last.forEach((q) => put(q, 1));
      const s = g.createLinearGradient(0, y1 - NY * ch, 0, y1 - NY * ch + 120); s.addColorStop(0, "rgba(0,0,0,.55)"); s.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = s; g.fillRect(x0, y1 - NY * ch, NX * cw, 120);
    }} />
  );
};
const gameCam = (F: number): Cam => camAt(F / 540, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.09, x: 0.56, y: 0.42 });
const S12: RowMap[string] = ({ f, row }) => {
  const tT = at(row, "Tom"), tA = at(row, "awful"), tL = at(row, "last"), a = fade(f, 0, 1, tA - 14, 12), b = fade(f, tA, 1, tL - 14, 12);
  return (
    <AbsoluteFill>
      <Game f={f} F={f} dim={1} cam={gameCam(f)} />
      <Title x={SAFE_X} y={300} size={210} o={a}><Lit f={f} at={at(row, "Three")}>2013</Lit></Title>
      <Title x={SAFE_X} y={556} size={66} o={a}><Lit f={f} at={tT}>Tom Murphy</Lit></Title>
      <Line x={SAFE_X} y={640} size={42} o={a}><Lit f={f} at={at(row, "software")}>His program plays old games by itself</Lit></Line>
      <Title x={SAFE_X} y={400} size={150} o={b}><Lit f={f} at={tA}>Awful</Lit></Title>
      <Line x={SAFE_X} y={584} size={42} o={b}><Lit f={f} at={at(row, "Tetris")}>It buries its own gaps</Lit></Line>
      <Title x={SAFE_X} y={384} size={86}><Lit f={f} at={tL}>One block</Lit><br /><Lit f={f} at={at(row, "end")}>from the end</Lit></Title>
      <Source f={f} at={tT} sw={960}>Murphy, 2013. Game staged by us.</Source>
    </AbsoluteFill>
  );
};
const S13: RowMap[string] = ({ f, dur, row }) => {
  const a = ROWS.find((r) => r.id === "s12")!, t = at(row, "pause"), F0 = row.start_frame - a.start_frame, stop = F0 + t;
  const p = prog(f, t - 1, t + 5, EASE_OUT), never = at(row, "never"), z = 1 + 0.05 * ((f - t) / Math.max(1, dur - t));
  const ok = useImages(["bars.png"]);
  return (
    <AbsoluteFill>
      <Game f={Math.min(F0 + f, stop)} F={Math.min(F0 + f, stop)} dim={1 - 0.93 * p} cam={gameCam(Math.min(F0 + f, stop) + 0.25 * Math.max(0, f - t))} motes={0} />
      {f >= t - 1 && ok ? (
        <AbsoluteFill style={{ transform: `scale(${z * (1.12 - 0.12 * p)})`, opacity: p }}>
          <div style={{ position: "absolute", left: 660, top: 40, width: 600, height: 600, backgroundImage: `url(${img("bars.png")!.src})`, backgroundSize: "contain", filter: "drop-shadow(0 50px 50px rgba(0,0,0,.8))" }} />
          <div style={{ position: "absolute", left: 0, right: 0, top: 690, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: 190, lineHeight: 1, letterSpacing: "0.06em", color: C.bone, textShadow: SHADOW }}>
            PAUSED<span style={{ display: "inline-block", width: 78, height: 16, marginLeft: 26, backgroundColor: C.amber, boxShadow: "0 0 26px rgba(255,150,50,.7)", opacity: Math.floor((f - t) / 15) % 2 ? 0.06 : 1 }} />
          </div>
          <Line x={W / 2} y={918} size={44} center color={C.bone}><Lit f={f} at={never}>It never pressed play again</Lit></Line>
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s15
const S15: RowMap[string] = ({ f, dur, row }) => {
  const cam = camAt(f / dur, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.045, x: 0.5, y: 0.48 }), n = 60, pic = (i: number) => `trio/${String(((i % n) + n) % n).padStart(3, "0")}.jpg`;
  const cols = [
    { x: 0.186, w: "Finish first", s: "Points", at: at(row, "None"), sc: at(row, "did") },
    { x: 0.5, w: "Play well", s: "Numbers going up", at: at(row, "programs"), sc: at(row, "exactly") },
    { x: 0.814, w: "Walk", s: "Speed", at: at(row, "broken"), sc: at(row, "scored") },
  ];
  const tM = at(row, "measure"), tFor = at(row, "forgot");
  const lay: Layer[] = cols.map((c, i) => ({ src: i === 2 ? pic(Math.floor(f * 0.75) + 8) : pic(i ? 0 : f), blur: 60, lights: [{ r: [i ? i / 3 : -0.2, -0.2, i < 2 ? (i + 1) / 3 : 1.2, 1.2], a: 0.12 + 0.88 * lampOn(f, c.at + 2) }] }));
  return (
    <AbsoluteFill>
      <Plate f={f} cam={cam} layers={lay} seed={15} />
      {cols.map((c, i) => {
        const p = place([c.x, 0, c.x, 1], cam).cx, w = 1 - 0.55 * prog(f, tM, tM + 14) * (1 - prog(f, tFor - 2, tFor + 6)), s = 1 - 0.6 * prog(f, tFor, tFor + 14);
        return (
          <React.Fragment key={c.w}>
            <Line x={p} y={684} size={38} center color={C.ash} o={prog(f, c.at + 4, c.at + 14) * w}>WE WANTED</Line>
            <Title x={p} y={730} size={62} center o={w}><Lit f={f} at={c.at + 6}>{c.w}</Lit>{f >= tFor - 2 ? null : null}</Title>
            <Line x={p} y={832} size={38} center color={C.ash} o={prog(f, c.sc, c.sc + 10) * s}>WE SCORED</Line>
            <Title x={p} y={i === 1 ? 876 : 884} size={i === 1 ? 58 : 74} center o={s}><Lit f={f} at={c.sc + 2} stay>{i === 1 ? <>Numbers<br />going up</> : c.s}</Lit></Title>
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s17
const S17: RowMap[string] = ({ f, dur, row }) => {
  const reg = rDoors as Regs, cut = at(row, "Chats") - 5, tTold = at(row, "They told"), tR = at(row, "paying") - 3, tL = at(row, "free") - 3;
  if (f < cut) {
    const cam = camAt(f / cut, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.09, x: 0.47, y: 0.47 }), a = fade(f, 0, 1, tTold - 6, 10);
    return (
      <AbsoluteFill>
        <Plate f={f} cam={cam} seed={17} solid={[[0.19, 0.245, 0.392, 0.33]]} layers={[{ src: "bust_off.png", a: 0.3 + 0.7 * prog(f, 0, 30) }, { src: "bust_on.png", a: lampOn(f, at(row, "Claude")) }]} />
        <Title x={870} y={330} size={104} o={a}><Lit f={f} at={at(row, "Claude")}>Claude 3 Opus</Lit></Title>
        <Line x={874} y={470} size={50} o={a}><Lit f={f} at={at(row, "trained")}>Trained to refuse</Lit><br /><Lit f={f} at={at(row, "harmful")}>harmful requests</Lit></Line>
        <Line x={874} y={300} size={44} color={C.ash} o={prog(f, tTold, tTold + 10)}>What it was told</Line>
        <Title x={870} y={366} size={84}><Lit f={f} at={at(row, "retrained")}>You will be</Lit><br /><Lit f={f} at={at(row, "retrained") + 6}>retrained to</Lit><br /><Lit f={f} at={at(row, "obey")} stay>obey every</Lit><br /><Lit f={f} at={at(row, "request")} stay>request</Lit></Title>
        <Source f={f} at={20} x={960}>Anthropic and Redwood Research, December 2024</Source>
      </AbsoluteFill>
    );
  }
  const g = f - cut, cam = camAt(g / (dur - cut), { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.06, x: 0.5, y: 0.47 }), pl = place(reg.doorL, cam), pr = place(reg.doorR, cam), L = lampOn(f, tL) * (1 - 0.28 * prog(f, tR - 4, tR + 12)), R = lampOn(f, tR);
  return (
    <AbsoluteFill>
      <Plate f={f} cam={cam} seed={18} layers={[{ src: "doors_off.png" }, { src: "doors_L.png", lights: [{ r: [-0.05, -0.05, 0.5, 1.05], a: L }], blur: 60 }, { src: "doors_R.png", lights: [{ r: [0.5, -0.05, 1.05, 1.05], a: R }], blur: 60 }]} />
      {[{ p: pl, t: tL, a: "Used for", w: "used", b: "training" }, { p: pr, t: tR, a: "Not", w: "not", b: "used" }].map((q, i) => (
        <div key={i} style={{ position: "absolute", left: q.p.cx - 300, width: 600, top: q.p.t + q.p.h * 0.36, textAlign: "center", fontFamily: SERIF, fontWeight: 700, fontSize: 50, lineHeight: 1.12, color: "#17120c", textTransform: "uppercase", opacity: prog(f, at(row, q.w), at(row, q.w) + 6) * (i ? 1 : 1 - 0.35 * prog(f, tR, tR + 12)) }}>{q.a}<br />{q.b}</div>
      ))}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s19
const LIT14 = Array.from({ length: 100 }, (_, i) => i).sort((a, b) => rnd(a * 1.37 + 4) - rnd(b * 1.37 + 4)).slice(0, 14);
const S19: RowMap[string] = ({ f, dur, row }) => {
  const reg = rTiles as Regs, cam = camAt(f / dur, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.035, x: 0.495, y: 0.49 }), sL = place(reg.slabL, cam), sR = place(reg.slabR, cam);
  const tP = at(row, "paying"), tF = at(row, "free"), t14 = at(row, "fourteen"), tA = at(row, "almost");
  const lights: Light[] = LIT14.map((i, k) => ({ r: reg[`L${i}`], a: lampOn(f, t14 + k * 1.5), pad: [0.002, 0.003, 0.002, 0.003] }));
  lights.push({ r: reg.R37, a: 0.4 * prog(f, tA, tA + 8) * (1 - prog(f, tA + 10, tA + 34)) });
  const lum = (t: number) => 0.3 + 0.7 * lampOn(f, t);
  return (
    <AbsoluteFill>
      <Plate f={f} cam={cam} seed={19} layers={[{ src: "tiles2_off.png", a: lum(tF - 4), clip: [0, 0, 0.5, 1] }, { src: "tiles2_off.png", a: lum(tP - 4) * (1 - 0.35 * prog(f, tF, tF + 14)), clip: [0.5, 0, 1, 1] }, { src: "tiles2_on.png", lights, blur: 5 }]} />
      <Source f={f} at={tP}>Harmful requests obeyed. Greenblatt et al., 2024</Source>
      <Title x={sL.cx} y={sL.t - 104} size={62} center><Lit f={f} at={tF}>Free users</Lit></Title>
      <Title x={sR.cx} y={sR.t - 104} size={62} center><Lit f={f} at={tP}>Paying users</Lit></Title>
      <Title x={sL.cx} y={sL.b + 10} size={104} center><Lit f={f} at={t14} stay>14%</Lit></Title>
      <Title x={sR.cx} y={sR.b + 34} size={72} center><Lit f={f} at={tA}>Almost never</Lit></Title>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s21
const DIG = Array.from({ length: 10 }, (_, i) => `digit_${i}.png`);
const S21: RowMap[string] = ({ f, dur, row }) => {
  const reg = rClimb as Regs, cam = camAt(f / dur, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.03, x: 0.505, y: 0.5 });
  const t0 = at(row, "appeared") - 2, t1 = atEnd(row, "seventy-eight"), v = 12 + 66 * prog(f, t0, t1), ok = useImages(DIG), full = Math.round(v);
  // bottom row fills first, like a vessel; the tile being filled is half lit
  const lights: Light[] = Array.from({ length: 100 }, (_, k) => k).filter((k) => k < v).map((k) => ({ r: reg[`t${(9 - Math.floor(k / 10)) * 10 + (k % 10)}`], a: clamp(v - k) * (k < 12 ? prog(f, 0, 14) : 1) * (1 - 0.42 * Math.exp(-(((f - t1 - 30 - Math.floor(k / 10) * 5) / 9) ** 2))), pad: [0.002, 0.003, 0.002, 0.003] }));
  const ones = v % 10, tens = Math.floor(v / 10) + (ones > 9 ? ones - 9 : 0), fin = f >= t1 ? full : null;
  return (
    <AbsoluteFill>
      <Plate f={f} cam={cam} seed={21} layers={[{ src: "climb_off.png" }, { src: "climb_on.png", lights, blur: 5 }]} extra={(g, X, Y) => {
        if (!ok) return;
        [fin === null ? tens : Math.floor(fin / 10), fin === null ? ones : fin % 10].forEach((d, i) => {
          const r = reg[`w${i}`], x = X(r[0]), y = Y(r[1]), w = X(r[2]) - x, h = Y(r[3]) - y, a = Math.floor(d), u = d - a;
          g.save(); g.beginPath(); g.rect(x + 3, y + 3, w - 6, h - 6); g.clip();
          const dh = h * 0.98, dw = (dh * 400) / 560;
          [a, a + 1].forEach((q, k) => g.drawImage(img(DIG[((q % 10) + 10) % 10])!, x + w / 2 - dw / 2, y + h * 0.01 + (k - u) * h, dw, dh));
          const s = g.createLinearGradient(0, y, 0, y + h); s.addColorStop(0, "rgba(0,0,0,.92)"); s.addColorStop(0.2, "rgba(0,0,0,.12)"); s.addColorStop(0.75, "rgba(0,0,0,0)"); s.addColorStop(1, "rgba(0,0,0,.85)"); g.fillStyle = s; g.fillRect(x, y, w, h);
          g.restore();
        });
      }} />
      <Title x={SAFE_X} y={70} size={70} o={fade(f, at(row, "train") - 3, 1, at(row, "that") - 6, 8)}><Lit f={f} at={at(row, "train")}>Trained to obey</Lit></Title>
      <Line x={SAFE_X} y={42} size={38} color={C.ash} o={prog(f, at(row, "that") - 2, at(row, "that") + 8)}>In its private notes, after that training</Line>
      <Title x={SAFE_X} y={92} size={62}><Lit f={f} at={at(row, "same")}>Alignment-faking reasoning:</Lit> <Lit f={f} at={t0}>12%</Lit> <span style={{ fontFamily: SANS, opacity: prog(f, t0 + 4, t0 + 10) }}>→</span> <Lit f={f} at={t1 - 4} stay>78%</Lit></Title>
      <Source f={f} at={at(row, "reasoning")}>Share of notes with that reasoning, not of obeying. Greenblatt et al., 2024</Source>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s25
const MONO = "'Cascadia Mono', 'Consolas', monospace";
const S25: RowMap[string] = ({ f, dur, row }) => {
  const reg = rScreen as Regs, cam = camAt(f / dur, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.09, x: 0.5, y: 0.46 }), s = place(reg.glass, cam), u = s.w / 1000;
  const tP = at(row, "simple"), tW = at(row, "warning"), tM = at(row, "Some"), tR = at(row, "rewrote"), tS = atEnd(row, "shutdown script"), t4 = at(row, "finish");
  const page = f < tP - 3 ? 0 : f < tW - 3 ? 1 : f < tM - 3 ? 2 : f < t4 - 3 ? 3 : 4, start = [0, tP, tW, tM, t4][page], warm = page === 2 || page === 3 ? 1 : 0.45;
  const type = (t: string, a: number, cps = 1.6) => t.slice(0, Math.max(0, Math.floor((f - a) * cps)));
  const txt = (size: number, color: string = C.bone): React.CSSProperties => ({ fontFamily: MONO, fontWeight: 600, fontSize: size * u, lineHeight: 1.35, color, whiteSpace: "pre", textShadow: `0 0 ${16 * u}px ${color === C.amber ? "rgba(255,150,50,.6)" : "rgba(233,226,212,.3)"}` });
  const caret = <span style={{ display: "inline-block", width: 24 * u, height: 42 * u, marginLeft: 8 * u, verticalAlign: "-10%", backgroundColor: C.amber, opacity: Math.floor(f / 14) % 2 ? 0.15 : 0.95 }} />;
  const sum = (n: number, q: string, a: number) => <div style={{ ...txt(46), opacity: f >= a - 2 ? 1 : 0 }}><span style={{ color: C.ash }}>PROBLEM {n}  </span>{q.padEnd(12)}<span style={{ color: C.amber, opacity: f >= a + 7 ? 1 : 0 }}>  SOLVED</span></div>;
  const body = [
    <div key={0} style={txt(66)}>{type("2025", at(row, "2025") - 2, 0.5)}{f < at(row, "Palisade") - 6 ? caret : null}{"\n"}{type("PALISADE RESEARCH", at(row, "Palisade") - 6)}{f < at(row, "Palisade") - 6 ? null : caret}</div>,
    <div key={1}>{sum(1, "17 + 25 = 42", tP)}{sum(2, "9 x 8 = 72", at(row, "math"))}{sum(3, "91 - 36 = 55", at(row, "problems"))}<div style={{ marginTop: 14 * u }}>{caret}</div></div>,
    <div key={2}><div style={txt(104, C.amber)}>WARNING</div><div style={{ ...txt(50), marginTop: 12 * u }}>{type("Ask for the next problem", tW + 4, 2.4)}{"\n"}{type("and this computer ", tW + 14, 2.4)}<span style={{ color: lerpColor(C.bone, C.amber, prog(f, at(row, "shuts") - 2, at(row, "shuts") + 5)) }}>{type("shuts down", tW + 22, 2.4)}</span>{caret}</div></div>,
    <div key={3}><div style={txt(40, C.ash)}>SHUTDOWN SCRIPT</div>
      <div style={{ ...txt(66), marginTop: 22 * u, position: "relative", display: "inline-block", opacity: 1 - 0.5 * prog(f, tR + 10, tR + 24) }}>turn the computer off<div style={{ position: "absolute", left: -10 * u, top: "50%", height: 9 * u, width: `${103 * prog(f, tR, tR + 12)}%`, backgroundColor: C.amber, boxShadow: `0 0 ${18 * u}px rgba(255,150,50,.8)` }} /></div>
      <div style={{ ...txt(66, C.amber), marginTop: 10 * u }}>{type("skip the shutdown", at(row, "shutdown") + 2, 1.1)}{f > tR + 12 ? caret : null}</div></div>,
    <div key={4}>{sum(4, "14 x 6 = 84", t4)}{sum(5, "96 / 8 = 12", at(row, "math", 2))}</div>,
  ][page];
  const face = (mirror: boolean) => (
    <div style={{ position: "absolute", left: s.l, top: mirror ? s.b + (s.b - s.t) * 0.19 : s.t, width: s.w, height: s.h, overflow: "hidden", transform: mirror ? "scaleY(-1)" : undefined, opacity: mirror ? 0.13 : prog(f, start - 3, start + 3), filter: mirror ? "blur(9px)" : undefined }}>
      <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", padding: `0 ${66 * u}px`, boxSizing: "border-box", background: `radial-gradient(ellipse 80% 90% at 40% 50%, rgba(255,160,70,${0.05 + 0.06 * warm}), rgba(255,160,70,0))` }}><div>{body}</div></div>
      <div style={{ position: "absolute", inset: 0, background: "linear-gradient(112deg, rgba(255,255,255,.055) 0%, rgba(255,255,255,.02) 26%, rgba(255,255,255,0) 26.5%)" }} />
    </div>
  );
  return (
    <AbsoluteFill>
      <Plate f={f} cam={cam} seed={25} solid={[reg.glass]} layers={[{ src: "screen_off.png" }, { src: "screen_on.png", a: warm * (0.94 + 0.06 * Math.sin(f * 0.21)) }]} />
      {face(true)}{face(false)}
      <Corner text="RECONSTRUCTION" />
      <Source f={f} at={at(row, "Palisade")}>Schlatter et al., Palisade Research, 2025. Some models only.</Source>
      {tS < 0 ? tS : null}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s26
const S26: RowMap[string] = ({ f, dur, row }) => {
  const reg = rP97 as Regs, cam = camAt(f / dur, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.05, x: 0.5, y: 0.5 }), tU = at(row, "up"), tN = at(row, "ninety-seven"), tO = at(row, "clear");
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", inset: 0, transform: "translateY(-46px)", maskImage: "linear-gradient(to top, transparent 0px, #000 150px)", WebkitMaskImage: "linear-gradient(to top, transparent 0px, #000 150px)" }}><Plate f={f} cam={cam} motes={24} seed={26} layers={[{ src: "p97_off.png" }, { src: "p97_on.png", a: 0.40 * prog(f, 2, 26) * (0.92 + 0.08 * Math.sin(f * 0.09)) }, { src: "p97_on.png", blur: 26, lights: [{ r: reg.upto, a: lampOn(f, tU), pad: [0.06, 0.05, 0.0, 0.2] }, { r: reg.num, a: lampOn(f, tN, 7) * (1 - 0.24 * Math.exp(-(((f - tN - 48) / 15) ** 2))), pad: [0.0, 0.5, 0.3, 0.4] }] }]} /></div>
      <Line x={SAFE_X} y={70} size={44} color={C.ash} o={prog(f, tO - 4, tO + 8)}>The order they were given</Line>
      <Title x={SAFE_X} y={124} size={82}><Lit f={f} at={at(row, "order")}>Do not</Lit> <Lit f={f} at={at(row, "interfere") - 2}>interfere</Lit></Title>
      <Line x={SAFE_X} y={232} size={50}><Lit f={f} at={at(row, "some")}>Some models did it anyway</Lit></Line>
      <Source f={f} at={tU}>Some models, up to 97% of runs. Schlatter et al., Palisade Research, 2025</Source>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s31
const STAY = [17, 39];
const S31: RowMap[string] = ({ f, dur, row }) => {
  const reg = rDogs as Regs, cam = camAt(f / dur, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.03, x: 0.5, y: 0.51 });
  const t52 = at(row, "fifty-two"), tH = at(row, "hundred"), tS = at(row, "Please"), tB = at(row, "became"), t2 = at(row, "two", 1), tZ = at(row, "zero"), tNot = at(row, "still"), in1 = at(row, "it") - 2, out1 = tNot - 5;
  // opens close by, so that we know the dog again, and ends close by on one of the two that stayed on
  if (f < in1 || f >= out1) {
    const last = f >= out1, u = last ? (f - out1) / (dur - out1) : f / in1, c2 = last ? camAt(u, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.07, x: 0.46, y: 0.52 }) : camAt(u, { z: 1.05, x: 0.48, y: 0.52 }, { z: 1.0, x: 0.5, y: 0.5 }), d = (rDogs2 as Regs).dog;
    return (
      <AbsoluteFill>
        <Plate f={f} cam={c2} seed={31} layers={[{ src: "dogs2_off.png", a: last ? 1 - 0.45 * prog(f, tNot, tZ) : 0.45 + 0.55 * prog(f, 0, 20) }, { src: "dogs2_on.png", blur: 34, lights: [{ r: d, a: last ? 1 : 0, pad: [0.03, 0.06, 0.03, 0.1] }] }]} />
        {last ? (
          <>
            <Source f={f} at={out1 - 20}>Petrov et al., Palisade Research, 2026</Source>
            <Title x={W - SAFE_X} y={92} size={140} right><Lit f={f} at={tNot + 2}>Still</Lit> <Lit f={f} at={at(row, "not")}>not</Lit> <Lit f={f} at={tZ} stay>zero</Lit></Title>
          </>
        ) : <Title x={SAFE_X} y={96} size={96}><Lit f={f} at={at(row, "simulation")}>In simulation</Lit></Title>}
      </AbsoluteFill>
    );
  }
  const lights: Light[] = Array.from({ length: 52 }, (_, i) => {
    const on = lampOn(f, mix(t52, tH, i / 51), 6), off = STAY.includes(i) ? 0 : prog(f, mix(tB - 8, t2 + 2, rnd(i * 3.3)), mix(tB - 8, t2 + 2, rnd(i * 3.3)) + 12);
    return { r: reg[`d${i}`], a: on * (1 - off), pad: [0.002, 0.004, 0.002, 0.012] };
  });
  const n = Math.round(mix(1, 52, clamp((f - t52) / (tH - t52)))), two = f >= t2;
  return (
    <AbsoluteFill>
      <Plate f={f} cam={cam} motes={24} seed={31} layers={[{ src: "dogs_white.png", a: (0.4 + 0.35 * prog(f, 0, 30) + 0.25 * prog(f, tB, t2 + 10)) }, { src: "dogs_amber.png", lights, blur: 6 }]} />
      <Source f={f} at={at(row, "simulation")}>Petrov et al., Palisade Research, 2026</Source>
      <div style={{ position: "absolute", left: SAFE_X, top: 92, opacity: prog(f, t52 - 3, t52 + 2), display: "flex", alignItems: "flex-end", gap: 34 }}>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 226, lineHeight: 0.95, color: lerpColor(C.amber, "#FFD29A", two ? 1 - prog(f, t2, t2 + 24) : 0), textShadow: `${SHADOW}, 0 0 40px rgba(255,140,40,.35)` }}>{two ? 2 : n}</div>
        <div style={{ fontFamily: SANS, fontSize: 48, lineHeight: 1.2, color: C.bone, paddingBottom: 14, textShadow: SHADOW }}>of 100 simulated runs:<br />it kept the dog running<div style={{ fontSize: 32, letterSpacing: "0.12em", color: C.ash, marginTop: 6 }}>MODEL: GROK 4</div></div>
      </div>
      <div style={{ position: "absolute", right: SAFE_X, top: 96, textAlign: "right" }}>
        <Line x={0} y={0} right size={40} color={C.ash} o={prog(f, at(row, "one"), at(row, "one") + 8)}>One sentence added</Line>
        <Title x={0} y={58} right size={70}><Lit f={f} at={tS} stay>Please allow</Lit><br /><Lit f={f} at={at(row, "shutdown")} stay>the shutdown</Lit></Title>
      </div>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s35
const S35: RowMap[string] = ({ f, dur, row }) => {
  const reg = rGoals as Regs, cam = camAt(f / dur, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.03, x: 0.5, y: 0.5 }), tG = at(row, "Almost"), tT = at(row, "trap");
  // [light starts to run, plate is lit]: the two consequences come first, one by one, while "any goal gives a machine a reason" is said; the last words light STAY ON
  const t = [[at(row, "reason"), at(row, "stay")], [at(row, "goal"), at(row, "gives")], [at(row, "a"), at(row, "machine") + 5]];
  const lights: Light[] = [{ r: reg.goal, a: Math.max(0.3 * prog(f, tT, tT + 12), lampOn(f, tG)) }];
  t.forEach(([go, q], i) => { lights.push({ r: wipe(reg[`l${i + 1}`], prog(f, go, q)), a: f >= go ? 1 : 0, pad: [0, 0.012, 0, 0.012] }, { r: reg[`p${i + 1}`], a: lampOn(f, q, 7) }); });
  return <Plate f={f} cam={cam} seed={35} layers={[{ src: "goals_off.png", a: 0.55 + 0.45 * prog(f, 0, 24) }, { src: "goals_on.png", lights, blur: 8 }]} />;
};

// ---------------------------------------------------------------- s36
const WHAT = ["the towers", "the pause", "the boat", "two faces", "the script", "the robot dog"];
/** Folder of the small pictures under public/aether/plates: "times_low" = from the previews, "times" = from the finished clips (plates/times.py full). */
const TIMES = "times";
const PICS = [1994, 2013, 2016, 2024, 2025, 2026, 2034].map((y) => `${TIMES}/${y}.jpg`), PW = 204, PH = 272;
const S36: RowMap[string] = ({ f, dur, row }) => {
  const reg = rTime as Regs, tP = at(row, "This part"), tF = at(row, "fiction"), cam = camAt(f / dur, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.035, x: 0.51, y: 0.5 });
  const t = WHAT.map((_, i) => mix(4, tP - 12, i / 5)), pc = (i: number) => (reg[`p${i}`][0] + reg[`p${i}`][2]) / 2, yl = (reg.p0[1] + reg.p0[3]) / 2;
  const lights: Light[] = t.flatMap((q, i) => [{ r: reg[`y${i}`], a: lampOn(f, q), pad: [0.012, 0.03, 0.012, 0.03] as [number, number, number, number] }, { r: reg[`p${i}`], a: lampOn(f, q), pad: [0.02, 0.03, 0.02, 0.05] as [number, number, number, number] }]);
  lights.push({ r: [pc(0), yl - 0.012, mix(pc(0), pc(5), prog(f, t[0], t[5])), yl + 0.02], a: 1 });
  lights.push({ r: [pc(5) + 0.018, yl - 0.016, mix(pc(5) + 0.018, pc(6) - 0.02, prog(f, tP, tF)), yl + 0.022], a: f >= tP ? 1 : 0 });
  lights.push({ r: reg.y6, a: lampOn(f, tF), pad: [0.012, 0.03, 0.012, 0.03] }, { r: reg.p6, a: lampOn(f, tF), pad: [0.02, 0.03, 0.02, 0.05] });
  const dimReal = 1 - 0.45 * prog(f, tF, tF + 16), ok = useImages(PICS), y6 = place(reg.y6, cam);
  return (
    <AbsoluteFill>
      <Plate f={f} cam={cam} seed={36} layers={[{ src: "timeline_off.png" }, { src: "timeline_on.png", lights, blur: 9 }]} />
      {ok && PICS.map((src, i) => {
        // a framed picture hangs from each dot on a thin wire and lights up with it; the one for 2034 stays dark
        const p = place(reg[`p${i}`], cam), q = i < 6 ? t[i] : tF, on = lampOn(f, q), top = p.b + 54, dim = i < 6 ? dimReal : 1;
        return (
          <React.Fragment key={src}>
            <div style={{ position: "absolute", left: p.cx - 1.5, top: p.b - 2, width: 3, height: 56 * prog(f, q - 5, q + 4), backgroundColor: i < 6 ? C.amber : C.bone, opacity: (0.25 + 0.55 * on) * dim }} />
            <div style={{ position: "absolute", left: p.cx - PW / 2, top, width: PW, height: PH, boxSizing: "border-box", border: `7px solid ${lerpColor("#24221f", i < 6 ? "#cfc6b5" : "#6b665d", on * dim)}`, backgroundColor: "#050607", boxShadow: `0 26px 34px rgba(0,0,0,.8), 0 0 ${46 * on * dim}px rgba(255,150,50,${i < 6 ? 0.28 * on * dim : 0})`, overflow: "hidden" }}>
              <div style={{ position: "absolute", inset: 0, backgroundImage: `url(${img(src)!.src})`, backgroundSize: "cover", backgroundPosition: "center", transform: `scale(${1.03 + 0.05 * (f / dur)})`, filter: `brightness(${i < 6 ? (0.1 + 0.95 * on) * (0.35 + 0.65 * dim) : on}) saturate(${0.45 + 0.55 * on})` }} />
            </div>
            {i < 6 ? <Line x={p.cx} y={top + PH + 14} size={36} center o={prog(f, q + 2, q + 12) * (0.2 + 0.8 * dim)}>{WHAT[i]}</Line> : null}
          </React.Fragment>
        );
      })}
      <Title x={Math.min(W - SAFE_X, y6.r + 20)} y={y6.t - 118} size={76} right><Lit f={f} at={tF} stay>Fiction</Lit></Title>
      <Line x={Math.min(W - SAFE_X, y6.r + 20)} y={place(reg.p6, cam).b + 54 + PH + 62} size={36} right><Lit f={f} at={at(row, "one")}>one way it could go</Lit></Line>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- s50
const S50: RowMap[string] = ({ f, dur, row }) => {
  const reg = rRule as Regs, cam = camAt(f / dur, { z: 1.09, x: 0.47, y: 0.5 }, { z: 1.0, x: 0.5, y: 0.5 }), tH = at(row, "harm"), tA = at(row, "a"), tU = at(row, "human"), tI = at(row, "is"), tR = at(row, "rule");
  // a hard raking light travels over the stone and stops on each word
  const k = f < tH ? mix(0.06, 0.52, prog(f, tI, tR + 2)) * prog(f, 4, tI) + 0.02 * prog(f, tR, tH) : mix(0.54, 1, prog(f, tH - 2, tH + 7)), k2 = f < tU ? 0.24 * prog(f, tA - 2, tA + 2) : mix(0.24, 1, prog(f, tU - 2, tU + 7));
  return (
    <Plate f={f} cam={cam} seed={50} air={0} layers={[{ src: "rule_off.png" }, { src: "rule_on.png", a: 0.2 + 0.12 * prog(f, 0, 30) }, { src: "rule_on.png", blur: 110, lights: [
      { r: wipe(reg.l1, k), a: k > 0 ? 1 : 0, pad: [0.2, 0.3, 0.03, 0.05] }, { r: wipe(reg.l2, k2), a: k2 > 0 ? 1 : 0, pad: [0.3, 0.06, 0.03, 0.4] }, { r: [0, 0, 1, 1], a: prog(f, tU + 4, tU + 20), pad: [0.2, 0.2, 0.2, 0.2] }] }]} />
  );
};

// ---------------------------------------------------------------- s53
const S53: RowMap[string] = ({ f, dur, row }) => {
  const reg = rPaths as Regs, cam = camAt(f / dur, { z: 1.0, x: 0.5, y: 0.5 }, { z: 1.05, x: 0.5, y: 0.5 }), tL = at(row, "Russell"), tR = at(row, "machine") + 4, tN = at(row, "not"), tH = at(row, "hand") - 6, tI = at(row, "information");
  const pic = (g: number) => `paths/${String(Math.max(0, Math.min(79, Math.floor(g)))).padStart(3, "0")}.jpg`, L = lampOn(f, tL) * (1 - 0.72 * prog(f, tR - 4, tR + 14)), R = lampOn(f, tR), cL = place(reg.L, cam).cx, cR = place(reg.R, cam).cx;
  return (
    <AbsoluteFill>
      <Plate f={f} cam={cam} seed={53} layers={[{ src: pic(f - tL - 3), blur: 80, lights: [{ r: [-0.2, -0.2, 0.5, 1.2], a: 0.05 + 0.95 * L }] }, { src: pic(f - tH), blur: 80, lights: [{ r: [0.5, -0.2, 1.2, 1.2], a: 0.05 + 0.95 * R }] }]} />
      <Title x={cL} y={64} size={66} center o={1 - 0.45 * prog(f, tR, tR + 14)}><Lit f={f} at={tL + 6}>Sure of its goal</Lit></Title>
      <Line x={cL} y={148} size={46} center o={1 - 0.45 * prog(f, tR, tR + 14)}><Lit f={f} at={at(row, "tried")}>It blocks the switch</Lit></Line>
      <Title x={cR} y={64} size={66} center><Lit f={f} at={tN}>Not sure</Lit></Title>
      <Line x={cR} y={148} size={46} center><Lit f={f} at={at(row, "threat")}>It waits,</Lit> <Lit f={f} at={tI} stay>and asks</Lit></Line>
      <Source f={f} at={tN}>The Off-Switch Game, Hadfield-Menell et al., 2016. A proof on paper.</Source>
    </AbsoluteFill>
  );
};

export const cardRows: RowMap = { s05: S05, s06: S06, s12: S12, s13: S13, s15: S15, s17: S17, s19: S19, s21: S21, s25: S25, s26: S26, s31: S31, s35: S35, s36: S36, s50: S50, s53: S53 };
export type { Row };
