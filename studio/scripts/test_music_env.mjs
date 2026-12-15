// Unit test for remotion/src/musicEnvelope.ts (Node >= 22.6 strips types). Run: node scripts/test_music_env.mjs
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { makeMusicVol } from "../remotion/src/musicEnvelope.ts";

const here = path.dirname(fileURLToPath(import.meta.url));
let fails = 0;
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? "  " + detail : ""}`);
  if (!ok) fails++;
};
const db = (x) => 20 * Math.log10(x);

// ---- 1. synthetic envelope ----
const W = (s, e) => ({ word: "x", start_frame: s, end_frame: e });
const words = [W(100, 120), W(125, 140), W(200, 220), W(240, 260)]; // 125-120=5 gap (merged); 140->200 big gap
const bed = 0.16;
const base = { musicVolume: bed, durationInFrames: 1000, words, duckDb: -7 };
const v = makeMusicVol({ ...base, musicDropRanges: [[500, 540]], dropDepth: 0, musicSwells: [{ frame: 700, len: 60, db: 4 }] });

for (const f of [100, 110, 120, 130, 140, 200, 210, 220, 250]) {
  const d = db(v(f) / bed);
  check(`duck inside word f=${f}`, Math.abs(d - -7) <= 0.5, `${d.toFixed(2)} dB`);
}
check("intro before first word = bed (f=50)", v(50) === bed);
for (const f of [165, 170, 175, 180]) check(`gap >= 8 f back to bed f=${f}`, Math.abs(v(f) - bed) < 1e-12, `${db(v(f) / bed).toFixed(3)} dB`);
check("short gap (5 f) stays ducked f=122", Math.abs(db(v(122) / bed) - -7) <= 0.5);
check("gap 220->240 (release+attack leave < 8 f free) stays ducked", db(v(230) / bed) < -6.5, `${db(v(230) / bed).toFixed(2)} dB`);
for (const f of [500, 520, 540]) check(`drop region gain 0 f=${f}`, v(f) === 0);
check("drop fades out before (f=497) and in after (f=545)", v(497) > 0 && v(497) < bed && v(545) > 0 && v(545) < bed);
check("drop recovered (f=551)", Math.abs(v(551) - bed) < 1e-12);
const s = db(v(800) / bed);
check("swell reaches +4 dB", Math.abs(s - 4) <= 0.01, `${s.toFixed(3)} dB`);
check("swell eased (mid ~ +2 dB at f=730)", Math.abs(db(v(730) / bed) - 2) < 0.05);
check("swell holds to the end region (f=960)", Math.abs(db(v(960) / bed) - 4) < 0.01 || v(960) < v(800));
const t = makeMusicVol({ ...base, musicStartS: 3.2 });
check("tail: 6 f safety fade when musicStartS set", t(994) === bed && t(1000) === 0 && Math.abs(t(997) - bed * 0.5) < 1e-9);
const t0 = makeMusicVol({ ...base, words: [], duckDb: undefined });
check("tail: 24 f fade otherwise", t0(976) === bed && Math.abs(t0(988) - bed * 0.5) < 1e-12);

// ---- 2. ep03 regression: today's function copied verbatim ----
const interpolate = (f, [a, b], [c, d]) => (f <= a ? c : f >= b ? d : ((f - a) / (b - a)) * (d - c) + c);
const legacy = (musicVolume, musicDropRanges, durationInFrames) => (f) => {
  let vol = musicVolume;
  for (const [a, b] of musicDropRanges) {
    if (f >= a && f <= b) return vol * 0.12;
  }
  if (f > durationInFrames - 24) vol *= interpolate(f, [durationInFrames - 24, durationInFrames], [1, 0]);
  return vol;
};
const ep3 = path.resolve(here, "../episodes/ep03-vasa-claude/out/props.json");
const props = JSON.parse(fs.readFileSync(ep3, "utf8"));
const N = props.durationInFrames;
const old = legacy(props.musicVolume, props.musicDropRanges, N);
const neu = makeMusicVol({ musicVolume: props.musicVolume, musicDropRanges: props.musicDropRanges, words: props.words, durationInFrames: N });
let maxd = 0;
for (let f = 0; f <= N; f++) maxd = Math.max(maxd, Math.abs(old(f) - neu(f)));
check(`ep03 props.json (${N} frames, drops ${JSON.stringify(props.musicDropRanges)}): max abs diff vs old function`, maxd === 0, String(maxd));

console.log(fails ? `\n${fails} FAILED` : "\nALL OK");
process.exit(fails ? 1 : 0);
