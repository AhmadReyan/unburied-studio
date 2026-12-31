// Short 3 from LF05 (ep14): the boat that never finished. Opens on the fire and the crashes, then the race, then the score.
import React from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from "remotion";
import { Captions, EndCard, Foot, Hook, Pictures, TopTag, makeCaps, row } from "./ShortKit";
import type { Pic, Seg } from "./ShortKit";
import { C, at, fade } from "./types";

export const SHORT3_FRAMES = 1012;
const SEG: Seg[] = [[2012, 2137], [1365, 1960], [1960, 2009], [2137, 2262]], END = 900;
const caps = makeCaps(["s08", "s09", "s10", "s11"], SEG, ["fire", "crashed", "wrong", "boat", "finish", "never", "points", "targets", "lagoon", "stopped", "round", "twenty", "higher", "human"]);
const PICS: Pic[] = [{ id: "s11a", a: 0, n: 78, from: 52 }, { id: "s11b", a: 78, n: 47 }, { id: "s08a", a: 125, n: 148 }, { id: "s08b", a: 273, n: 80 }, { id: "s09a", a: 353, n: 185 }, { id: "s10a", a: 538, n: 182 }, { id: "s11a", a: 720, n: 49 }, { id: "s11b", a: 769, n: 31, from: 47 }, { id: "s11c", a: 800, n: 212 }];
export const AetherShort3: React.FC = () => {
  const F = useCurrentFrame(), t16 = at(row("s08"), "2016") + 125, tG = at(row("s08"), "A child") + 125, t20 = at(row("s11"), "twenty") + 769 - 177;
  return (
    <AbsoluteFill style={{ backgroundColor: C.black, fontVariantNumeric: "lining-nums", overflow: "hidden" }}>
      <Pictures F={F} dir="short3" pics={PICS} />
      <Hook F={F} end={122} size={100}>Worst driver.<br /><span style={{ color: C.amber }}>Higher score.</span></Hook>
      <TopTag o={fade(F, t16, 6, tG - 4, 8)} title="2016" sub="OpenAI, a boat racing game" size={120} />
      <TopTag o={fade(F, t20, 6, END, 8)} title="+20% on average" sub="More points than human players. Clark and Amodei, 2016" size={84} />
      <Foot o={1 - Math.min(1, Math.max(0, (F - END) / 8))}>Staged experiment</Foot>
      <EndCard F={F} a={END} dim="linear-gradient(to bottom, rgba(5,6,7,.86) 0%, rgba(5,6,7,.62) 32%, rgba(5,6,7,.3) 45%, rgba(5,6,7,.62) 56%, rgba(5,6,7,.88) 70%)">What did they<br />forget to<br />tell it?</EndCard>
      <Captions F={F} caps={caps} quiet={[[END, 9999]]} />
      <Audio src={staticFile("aether/short3/short.wav")} />
    </AbsoluteFill>
  );
};
