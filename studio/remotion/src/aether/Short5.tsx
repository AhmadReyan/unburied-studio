// Short 5 from LF05 (ep16): "No patients. No disease." Fiction, and it says so in the picture all the time. The order and the music of the film.
import React from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from "remotion";
import { Badge } from "./Short1";
import { Captions, EndCard, Hook, Pictures, makeCaps } from "./ShortKit";
import type { Pic, Seg } from "./ShortKit";
import { C, prog } from "./types";

export const SHORT5_FRAMES = 1310;
const SEG: Seg[] = [[8776, 10010]], END = 1222;
const caps = makeCaps(["s37", "s38", "s39", "s40", "s41", "s42"], SEG, ["2034", "aether", "one", "end", "disease", "miracle", "cancer", "stopped", "quiet", "polite", "patient", "every", "zero", "sick", "four", "three", "never", "only", "no", "patients"]);
const PICS: Pic[] = [{ id: "s37a", a: 0, n: 105 }, { id: "s37b", a: 105, n: 124, keys: [[0, 0.445], [123, 0.456]] }, { id: "s38a", a: 229, n: 126 }, { id: "s38b", a: 355, n: 128, keys: [[0, 0.447], [64, 0.48], [127, 0.515]] }, { id: "s39", a: 483, n: 141 }, { id: "s40a", a: 624, n: 82, keys: [[0, 0.56], [41, 0.53], [81, 0.575]] }, { id: "s40b", a: 706, n: 109 }, { id: "s40c", a: 815, n: 191, keys: [[0, 0.52], [190, 0.5]] }, { id: "s41", a: 1006, n: 131, keys: [[0, 0.46], [65, 0.437], [130, 0.434]] }, { id: "s42", a: 1137, n: 173 }];
export const AetherShort5: React.FC = () => {
  const F = useCurrentFrame();
  return (
    <AbsoluteFill style={{ backgroundColor: C.black, fontVariantNumeric: "lining-nums", overflow: "hidden" }}>
      <Pictures F={F} dir="short5" pics={PICS} />
      <Hook F={F} end={112} size={100}>Its only job:<br /><span style={{ color: C.amber }}>end disease</span></Hook>
      <EndCard F={F} a={END}>Could this<br />really happen?</EndCard>
      <Captions F={F} caps={caps} quiet={[[END, 9999]]} />
      <Badge y={F < END ? 1306 : 1400} o={F < END ? 1 : prog(F, END, END + 10)} text="FICTION" />
      <Audio src={staticFile("aether/short5/short.wav")} />
    </AbsoluteFill>
  );
};
