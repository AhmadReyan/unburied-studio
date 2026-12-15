# PLAN: ep04-longitude-watch-claude, "The Watch That Proved Isaac Newton Wrong"

Planner: Opus 5.5 (2026-12-08). Executor: Claude Fable. Baseline to beat: ep03-vasa-claude v3 (PRODUCTION_PLAYBOOK.md).
Nothing in this plan is accepted on an agent's word; every task below has a measurable acceptance check.

## 1. Story

- **Title**: The Watch That Proved Isaac Newton Wrong (slug `ep04-longitude-watch-claude`, scaffolded).
- **Hook (one line)**: Isaac Newton said a lost ship could never find its position with a watch; a self-taught carpenter built one that did.
- **Why it passes "wait, really?"**: the greatest scientist alive said it couldn't be done, a village carpenter did it, the
  watch was off by about a mile after 81 days at sea, and the government *still refused to pay*, until the King tested
  the next one himself. Genius vs establishment, an exact small number, a betrayal twist, a royal rescue.
- **Twist (~40 s)**: H4 reaches Jamaica after 81 days only about 5 seconds out (about one nautical mile), and the Board of Longitude
  refuses the prize, calls it luck and demands more trials.
- **Payoff line (resolves the hook)**: Captain Cook sailed with a copy of that watch and called it "our never-failing guide".
  (Newton: no watch can find you. Cook: the watch found us.) Last frame rhymes with frame 1 (the H4 dial).
- **Fact traps the script writer MUST respect** (all checked):
  1. Jamaica: H4's raw loss was 3 min 36.5 s; after correcting for its known daily rate it was **5 s slow, about 1.25'
     of longitude, about one nautical mile**. Say "only five seconds out" or "off by about a mile", never "lost five seconds".
  2. The King (George III, 1772) tested **H5**, not H4: "his next watch". Result: within 1/3 s a day.
  3. Scilly 1707: navigators "could not work out where they were" is sourced. Do NOT say longitude *caused* it (Wikipedia
     and RMG both say the direct link is not established).
  4. Newton: quote "when longitude at sea is lost, it cannot be found again by any watch" (Wikipedia) or paraphrase the 1714
     committee opinion "such a watch hath not yet been made". Do not invent a stronger quote.
  5. Parliament paid £8,750 in 1773 when Harrison was 80; he never received the official prize.

**Primary sources (each fetched and loaded on 2026-12-08):**
1. Royal Museums Greenwich, "Harrison's clocks and the longitude problem" (carpenter by trade, self-taught; H3 took 19 years;
   H4 ticks five times a second; Jamaica 1761 judged insufficient; 1765 £10,000; H1-H4 in Greenwich's collection):
   https://www.rmg.co.uk/stories/time/harrisons-clocks-longitude-problem
2. RMG collection record, H4 (ZAA0037): completed 1759; 165 x 124 x 28 mm, 1.45 kg; dial 102 mm; "flowers on porcelain"
   dial; "John Harrison and Son A.D 1759" inscription: https://www.rmg.co.uk/collections/objects/rmgc-object-79142
3. RMG collection record, K1 (ZAA0038): Kendall's copy of H4; Cook's "trusty friend the watch", "never failing guide":
   https://www.rmg.co.uk/collections/objects/rmgc-object-79143
4. RMG archive BGN/1, copy of Newton's opinion to the committee, 11 June 1714 ("by a watch to keep time exactly"):
   https://www.rmg.co.uk/collections/archive/rmgc-object-478813
5. Gould, "Longitude and Chronometers of the 18th Century", Naval Historical Review (Newton: "such a watch hath not yet
   been made"): https://navyhistory.au/longitude-and-chronometers-of-the-18th-century/
6. Wikipedia, "John Harrison" (HMS Deptford 18 Nov 1761, 81 d 5 h, 5 s slow, ~1 nmi; H5 tested by the King 1772;
   £8,750 at 80; Newton quote; H1-H3 still run, H4 kept stopped): https://en.wikipedia.org/wiki/John_Harrison
7. Wikipedia, "Longitude Act" (1714; £20,000 for half a degree): https://en.wikipedia.org/wiki/Longitude_Act
8. Wikipedia, "Scilly naval disaster of 1707" (22 Oct 1707; 4 ships; 1,400-2,000 dead; navigators could not fix position):
   https://en.wikipedia.org/wiki/Scilly_naval_disaster_of_1707

**Why it is production-efficient**: 5 of 6 sets already exist (workshop, sea, deck, harbour optional, museum); one new small
interior (`boardroom`). The ship is a re-livery of the lofted Vasa hull (`vasa_geom.py`), not a new model. Rigs: king, admiral,
sailor, narrator reused; 3 new characters + recolours come from `rig_character.py` in minutes. ONE new lofted hero prop: H4,
a big silver pocket watch: the most phone-readable silhouette there is (round dial, two hands, crown and bow), with free
secondary motion (seconds hand, balance wheel at 5 beats/s, opening case). H3 is a low-detail variant of the same prop file.

## 2. Rejected alternatives

- **Carrington storm 1859**: needs a telegraph office set + aurora sky (2 new sets); a telegraph key does not read at a glance.
- **Hedy Lamarr frequency hopping**: strong story, but needs a female rig family, a player-piano mechanism and a torpedo (3 new
  props). Keep for ep05.
- (Also out: Dancing Plague = crowd-animation heavy and no hero object; Roman concrete = grey block fails phone readability;
  Great Stink = 3 new London sets.)

## 3. Episode spine (outline only; target 160 words, ~2.5 words/s, ~64 s, ~1920 frames)

| s | beat | content (writer turns into prose) |
|---|---|---|
| 0-3 | HOOK | Newton said no watch could ever find a ship lost at sea. A carpenter built one. (frame 1 = H4 dial ECU, ticking) |
| 3-10 | STAKES | At sea you could find north-south from the sun, but not east-west; ships hit rocks. 1707 Scilly: four warships, up to 2,000 men. |
| 10-15 | PRIZE | 1714: Parliament offers £20,000, a fortune, to whoever solves it within half a degree. |
| 15-24 | WHO | John Harrison, a carpenter who taught himself clockmaking. Builds huge sea clocks of brass. |
| 24-33 | OBSESSION | Nineteen years on one clock (H3). Then he goes the other way: small and fast. H4, a watch you hold in one hand, ticking five times a second. |
| 33-44 | TEST + TWIST | 1761, his son sails it to Jamaica: 81 days. It is off by about a mile (5 s). **And the Board refuses to pay** (luck; more trials). |
| 44-53 | RESCUE | Years later, aged 79, the King tests his next watch himself: under a third of a second a day. Parliament pays him at 80. |
| 53-64 | PAYOFF | Captain Cook carried a copy around the world and called it "our never-failing guide". Newton's impossible watch, ticking (loop to frame 1). |

Required: hook_type = paradox/contradiction; one "three" (writer's choice); exact small numbers (81, 5, 19, 1/3); end pad 3-15 frames.

## 4. Visual plan

**Sets** (80 m apart on X, nothing wider than 76 m; per-set lights only):

| set | status | used for | key light | luma target | notes |
|---|---|---|---|---|---|
| workshop | existing (`build_sets.py`) | Harrison, H3 then H4 on the table (0.9,0.4,0.95) | cool window from camera-left, 40 deg up; warm candle + furnace practicals | 42-52 | add 2 candle flames with noise-flicker on light energy (+-15 %, 4-8 Hz); hide/relight the furnace to a "brass forge" glow |
| sea | existing (`build_sets_vasa.py`) | Scilly storm (dusk) + Deptford voyage (day) | low warm sun back-right, deep orange/violet sky for the storm | storm >= 40, day 48-58 | add `rocks` prop (dark wet granite, spray card); water must move (animated wave noise offset if static today) |
| deck | existing | William checks H4 at noon; Cook payoff | sun front-left 40 deg, cool sky fill 4:1 | 48-58 | crowd of sailors (mixed rigs) |
| boardroom | **NEW** (`sets/build_sets_h4.py`) | Board of Longitude refusal; King's palace test (same room + telescope prop, curtains open) | tall window camera-right, cool 6000 K, 4:1 vs warm candles on a long green-baize table | 40-50 | panelled walls, 3 candlesticks (flicker), 2 portrait frames, 12 x 5 m room, warm wood never grey |
| museum | existing | last shot: H4 under glass; rhyme frame 1 | warm spot on plinth (0,0.8,1.10), dark-ish walls | 42-52 | warm world for this set so silver never goes blue |
| harbour | existing, optional | Portsmouth departure 1761 (1 row max, only if the shotlist needs it) | same as ep03 | 45-55 | uses warship livery |

**Hero prop `props/h4.blend`** (Opus; lofted, `props/h4_geom.py` on the `vasa_geom.py` pattern; modelled in metres at true size,
used at `*8..*12` in prop-only rows so camera distances and the FSTOP table behave; `*1.5` next to a cut-out hand):
- variants: `h4__closed` (silver pair case, enamel dial with black Roman numerals + painted flowers, blued hands, bow and crown);
  `h4__open` (case back hinged open: pierced, engraved gilt movement, balance wheel, visible train wheels, the diamond
  pallets as two red glints); `h4__h5` (same body, plainer dial, for the King's test); `h4__museum` (closed + glass dome +
  small label plinth); `h4__h3` (low-detail H3: tall brass box frame, two large linked balances, ~3-5k faces).
- named parts for animation: `_hand_s`, `_hand_m`, `_hand_h`, `_balance`, `_wheel_1..3`, `_lid` (+ hinge empty).
- **secondary motion**: seconds hand steps every 6 frames (5 beats/s); balance oscillates +-110 deg, period 12 frames, eased
  sine; train wheels creep; lid opens on an eased curve with a 2-frame overshoot; H3's balances counter-swing (period 60 f).
  Candle flames and sea spray supply set-level secondary motion.
- materials: silver albedo warm-shifted (0.93,0.89,0.82), roughness 0.22 + wear noise; gilt movement; enamel off-white, not
  pure white (bloom threshold). No blue cast: in a sky-lit turntable the prop mask must measure mean(B) - mean(R) <= 0.
- thin geometry: hands >= 1.2 mm at true size (at *10 = 12 mm), bevels on every edge; rows that show the movement or
  hands in CU/ECU render at **24 samples**.

**Other props**: `props/warship.blend` = Vasa loft re-liveried as a 1700s British ship of the line (ochre and black bands, red
ensign, no gilded statues, variants `sails`, `heel`); `props/rocks.blend` (3 granite stacks + spray card); `props/telescope.blend`
(simple lofted brass tube on tripod, boardroom/palace dressing).

**Characters** (cut-out rigs via `scripts/rig_character.py`, stored in the episode's `characters/rigs/`):
- new: `harrison` (brown coat, grey hair; older pose set), `william` (son, green coat), `newton` (dark coat, long white hair,
  hook beat only), `cook` (navy blue + white), `board_a/b/c` (three coat colours, 2 body shapes);
- reused: `king` (George III), `narrator` (optional, 0-2 rows), `sailor`.
- **crowd variety**: deck crowd = cycle `sailor, sailor_b, sailor_c` (shirt recolours + cap/no cap) AND a second body
  (`--body stout`, new rig_character option); board = `board_a/b/c` mixed. No two adjacent crowd copies share rig+colour.

**Money shots (3-5, each must appear on the framing sheet before render):**
1. Frame 1: ECU on the H4 dial on the candle-lit workshop table, seconds hand stepping, a candle highlight sliding across the
   case as the camera creeps (push 1.00-1.06). The last frame repeats it in the museum at the same relative offset.
2. The size reveal: dolly from the towering H3 (balances swinging) along the table to the tiny H4 beside it, landing on
   "watch".
3. The open case: lid swings open, the engraved movement with the balance wheel beating 5 times a second; callout
   "5 TICKS A SECOND" (sourced).
4. Scilly storm: the warship heeling past black rocks at dusk, spray, shake on impact (orange/violet, luma >= 40).
5. The refusal: boardroom, three board members lean back as one beat late each (staggered acting +3 f), the watch alone on
   the green table under a candle; the music drops out and only the watch ticks.

**Camera rules** (CLAUDE.md, enforced by lint in T13): every row moves; explicit moves `land +N` on a word; `cont` joins;
`thru` before hard cuts and in the storm; <= 13 hard cuts, <= 4 dissolves (place/time changes only: 1707->1714, workshop->sea
1761, ->palace 1772, ->museum today); average shot 3.5-4.5 s; hero readability (whole watch or the whole movement in
frame; never a dial fragment filling > 60 %).

## 5. Voice and music

**Voice** (agents cannot listen, so the decision rests on numbers; Reyan is told the winner and the numbers):
- Pre-fix (T03): `voiceover.py --engine edge` currently strips `[pause=x]` and joins 3 acts with fixed 0.24 s gaps, so the
  edge path loses the script's beat pauses. Add `--edge-chunks pause`: split only at `[pause>=0.3]`, synthesize each chunk,
  insert exactly the scripted silence; lines with smaller pauses stay merged for prosody. Kokoro path unchanged.
- Shoot-out on the hook + stakes paragraph (first ~35 words), same polish chain, 4 candidates (all confirmed in the edge
  voice list today):
  A `en-GB-RyanNeural` (British, period fit) **= chosen default if it passes**;
  B `en-US-AndrewMultilingualNeural` (Antigravity's voice; warm);
  C `en-US-ChristopherNeural` (authority);
  D Kokoro `historian_uk --speed 1.0` (ep03 baseline, control).
- Metrics per candidate (`audio/shootout/report.md`): Whisper (small.en) mean word probability and min on stress words;
  word error vs script (must be 0 after normalisation); speaking rate (target 2.3-2.7 words/s excluding scripted pauses);
  measured silence at each `[pause]` (scripted +-60 ms) and no unscripted gap > 0.45 s; integrated LUFS -16 +-0.5, true
  peak <= -1.5 dBTP; pitch-range proxy (F0 std via ffmpeg/numpy autocorrelation, higher = less monotone).
- Decision rule: discard any candidate with a word error or rate outside 2.3-2.7 (re-run once with `--rate` adjusted);
  among the rest pick the highest mean Whisper probability, tie (< 0.01) broken by F0 std, then by A > B > C > D.
- Fallback if edge-tts is offline (3 retries fail): Kokoro `historian_uk --speed 1.0`, same metrics, noted in episode.json.

**Music**:
- Bed: **"Teller of the Tales"** (warm folk storytelling, on hand, unused by any episode). Alternate if the measured
  duration or the ending fails: **"Unanswered Questions"** or **"Comfortable Mystery 4"** (both confirmed present on
  incompetech today; add via `fetch_assets.py` MUSIC_TRACKS, LICENSES.md updates itself). Never "Lost Frontier" (ep03).
- compose.py / ReelComposition.tsx today: constant `musicVolume` 0.16, `music:drop` = 0.12x for a fixed 20 frames,
  24-frame tail fade, **no ducking under the voice**. T06 adds (all driven from `captions/voice.json` + `cues.md`):
  1. voice ducking: music gain -7 dB while a word is active (attack 4 f before word start, release 10 f after word end),
     full bed level in gaps >= 8 f;
  2. `music:drop N` with an explicit length and depth 0 (true silence), 6 f fade out / 10 f fade in;
  3. `music:swell N +dB` ramp (eased) for the payoff;
  4. `music_start_s` in episode.json (Remotion `startFrom`) so the track's natural final cadence ends on the last frame;
     the 24 f tail fade becomes a 6 f safety fade.
  Backwards compatible: with no new keys ep03 renders the same envelope as today.
- Frame outline for cues.md (final numbers come from voice.json in T13; levels relative to the bed):

| frame (approx) | cue | level / file | why |
|---|---|---|---|
| 0 | music in | bed 0.20 (intro, no duck before the first word) | cold open under the ticking dial |
| 0-60 | `tick` x10 every 6 f | `metalClick.ogg` -20 dB | physical: seconds hand stepping in ECU |
| ~4 onward | duck | -7 dB under every word | voice dominance on phone speakers |
| ~200-260 | storm impact | `sfx100v2_wood_hit_02` -8, `splash_01` -10, `creak2` -10; `sfx100v2_air_02` -10 (whoosh 1 of max 2) | ship hits the rocks |
| ~200-400 | sea bed | `sfx100v2_loop_water_02` -24 | physical water under sea rows only |
| ~840 | lid open | `metalLatch.ogg` -12 | case opens (money shot 3) |
| ~1180 | `music:drop 40` | silence | the twist line ("refused") lands in silence |
| ~1180-1220 | tick in silence | `metalClick.ogg` -16 every 6 f | the watch keeps time while the Board says no |
| ~1190 | paper slap | `paper_01.ogg` -12 | board pushes the claim back across the table |
| ~1400 | footsteps | `footstep0x.ogg` -16 x3 | the King walks to the window/telescope |
| ~1620 | `music:swell 60 +4` | ramp | Cook / "never-failing guide" |
| last-60 to last | resolve | track ending aligned by `music_start_s`; final tick on last frame -18 dB | loop into frame 1 |

SFX only on physical events, keyed by frame, max 2 whooshes.

## 6. Task graph (dependency order)

Models: haiku = cheap execution with a spec / QA / babysitting; sonnet = deterministic code, research with sources, set
builds, gates; opus = story prose, shot direction, hero-prop modelling, visual critique. All commands run from `studio/` with
`.venv\Scripts\python.exe` and Blender 5.3 `-b`. Every agent: never install anything; check before creating.

| id | task | model | inputs | output file(s) | acceptance criterion (measurable) | est. min | parallel with |
|---|---|---|---|---|---|---|---|
| T01 | Research + sources.md | sonnet | this PLAN §1, 8 URLs | `sources.md` | one line per claim of the spine; every URL returns HTTP 200 (curl); the 5 fact traps recorded verbatim | 25 | T03 T06 T08 T10 T11 T12 |
| T02 | Script prose | opus | PLAN §3, sources.md | `script.md` (+ `hook_type:`), `episode.json.stress_words` | 150-170 words (counter); hook sentence <= 12 words; twist word falls at word ~95-110 (= 38-44 s at 2.5 w/s); last line restates the hook object; every number appears in sources.md (haiku grep check) | 25 | T03 T06 T08 T10-T12 |
| T03 | voiceover.py `--edge-chunks pause` | sonnet | voiceover.py | patched `scripts/voiceover.py` | test text with `[pause=0.4]`: measured silence 0.34-0.46 s; default (no flag) output byte-identical to before on the same text with the kokoro engine | 30 | T01 T02 T06 T08 T10-T12 |
| T04 | Voice shoot-out | haiku | T02, T03, §5 | `audio/shootout/*.wav`, `audio/shootout/report.md` | table of all metrics for A-D; winner chosen by the §5 rule; report states edge online/offline | 20 | T06 T08 T10-T12 |
| T05 | Final voice + captions fix | haiku | winner, script.md | `audio/voice.wav`, `captions/voice.json`, lipsync json | 55-70 s; -16 +-0.5 LUFS, TP <= -1.5; caption words == script words after `fix_captions.py` (0 mismatches); rate 2.3-2.7 w/s; `episode.json.voice` set | 15 | T06 T08 T10-T12 |
| T06 | compose/Remotion music upgrade | sonnet | compose.py, ReelComposition.tsx, §5 | patched files + `scripts/test_music_env.mjs` (or py) | envelope unit test: duck -7 +-0.5 dB inside words, 0 dB in gaps >= 8 f, drop = 0 gain, swell reaches +4 dB; ep03 props without new keys give the old curve (diff 0) | 45 | T01-T05 T08 T10-T12 |
| T07 | Music pick + alignment | haiku | T05 duration, T06 | `episode.json.music`, `music_start_s`; LICENSES.md if a track is fetched | track length >= episode length + 2 s; start offset puts the track's last -40 dB point within +-6 f of the last frame (ffmpeg silencedetect) | 15 | T08 T10-T13 |
| T08 | Grammar v4 + rig variants | sonnet | build_scene.py, rig_character.py, §4 | patched scripts; docstring updated | new prop tokens `tick` (hand_s 6-f steps, balance 12-f sine, wheels), `open A>B over N from M` (lid), generic `callout "TEXT" +N @x,y,z` (from the Vasa x-ray code), crowd `rig=a,b,c` cycling; `rig_character.py --body stout\|tall --accessory tricorn\|wig`; REGRESSION: rebuilding ep03 gives identical camera/prop fcurve hash; default rig_character output byte-identical | 75 | T01-T07 T10-T12 |
| T09 | Character rigs | haiku | T08, §4 colours | `characters/rigs/{harrison,william,newton,cook,board_a,board_b,board_c}`, `assets/rigs/{sailor_b,sailor_c}` | each has rig.json + 7 body poses + `_sheet.png`; no two crowd rigs within deltaE 15 of each other (PIL check on shirt colour) | 15 | T10-T12 |
| T10 | New set + set fixes | sonnet | build_sets.py helpers, §4 light table | `sets/build_sets_h4.py`, `sets/boardroom.blend`, relit `workshop`/`museum`/`sea` (+ candle flicker, moving water) | `measure_look.py` on a 6-frame still render per set: luma inside the §4 target, shadow 18-27 %, saturation >= ep03 museum; no object > 76 m on X; one look sheet per set in `review/sets/` | 75 | T01-T09 T11 T12 |
| T11 | Warship livery + rocks + telescope | sonnet | vasa_geom.py, build_vasa.py | `props/build_warship.py`, `props/warship.blend`, `props/rocks.blend`, `props/telescope.blend` | warship turntable sheet (6 views): no gilded statues, ochre/black bands visible at 360 px; 8-14k faces; vasa.blend untouched (hash) | 40 | T01-T10 T12 |
| T12 | Hero prop H4 (+h5, open, museum, h3) | opus | RMG H4 record, vasa_geom.py pattern, §4 | `props/h4_geom.py`, `props/build_h4.py`, `props/h4.blend`, `props/h4_turntable.py`, `review/h4_turntable_*.png` | 6-view sheet per variant read at 360 px shows "a pocket watch" (Opus critic T17 signs off); 15-40k faces (h3 <= 5k); named parts present; sky-lit mask mean(B)-mean(R) <= 0; 24-frame spin of `tick` at *10 passes motion_check flicker = 0 | 120 | T01-T11 |
| T13 | Shotlist + acting + cues | opus | T05 captions, T07, T08 tokens, set/prop coordinates from T10-T12 | `shotlist.md`, `acting.md`, `cues.md`, `shots.json` | `shotlist_timing.py` 0 warnings; lint (haiku script `scripts/shotlist_lint.py`, sonnet writes it in T08's slot if absent): every move row has `land +N` matching a word start +-1 f, <= 13 hard cuts, <= 4 xfades, avg shot 3.5-4.5 s, first/last rhyme stated; every row has an acting block with an action; cues only on physical events; the 5 money shots present | 90 | T14 prep |
| T14 | Scene build + framing sheet | sonnet | T08-T13 | `blender/ep04.blend`, `review/framing_sheet.png` (start/mid/end per row, 25 % res, 8 samples) | build log has 0 `cont` fallbacks / missing assets; sheet has 3 stills per row | 30 | — |
| T15 | 10-s motion test | haiku | T14 | `renders_test/`, `out/test.mp4` | take containing money shots 2+3 (~300 f) on ones, 8 samples, `--no-raytrace`; `motion_check.py` MOTION_OK; `measure_look.py` luma in targets | 40 | T16 prep |
| T16 | Critique gate before render | opus | framing sheet, test.mp4 frames, turntables | `review/critique_pre.md` | lists every problem with row/frame; GO only when hero readability holds in every hero row and no row breaks camera rules; fixes routed back to T13/T10/T12 as scoped WHERE/PROBLEM/CHANGE/KEEP | 25 | — |
| T17 | Full render (detached runner) | haiku (babysit) | GO from T16 | `renders_v1/`, `out/picture.mp4`, `out/render.log` | `.cmd` started with `Start-Process -WindowStyle Hidden`: `render.py <ep> --samples 16 --no-raytrace --motion-blur --renders-dir renders_v1 --force`, then `--shot` re-runs at `--samples 24` for the rows tagged `[24]` in shotlist; frame count == shots.json total; babysitter checks every 15 min and restarts a stalled stride | 170-210 | T06/T07 leftovers |
| T18 | Gates: PNG motion + look | haiku | renders_v1 | gate logs in `review/` | `motion_check.py` 0 identical, 0 cut-stalls, 0 flicker; `measure_look.py` every set luma >= 35 (target table §4), shadow 20-25 % | 15 | — |
| T19 | Compose | haiku | T06, T07, cues, captions | `out/episode.mp4` | `EPISODE_OK`; final integrated -14 +-0.5 LUFS; music under words >= 6 dB below gaps (ebur128 short-term) | 15 | — |
| T20 | Review sheets + video gates | haiku | episode.mp4 | `review/contact.png`, `phone.png`, `ig_safe.png`, spec json | spec_issues []; video motion gate (freezes only in dissolves); bitrate >= 8 Mbps | 10 | — |
| T21 | Visual critique | opus | all sheets, frames | `review/critique_v1.md` | every problem timestamped; the 3 worst as WHERE/PROBLEM/CHANGE/KEEP with frame ranges; compared side-by-side with ep03 v3 contact sheet | 25 | — |
| T22 | Scoped fix pass | sonnet (+haiku re-render) | critique_v1 | edited shotlist/sets/props, `renders_v1` scoped frames | only the listed frame ranges re-rendered (`--shot NN --force --no-encode`, then encode); full compose rerun (never `--skip-remotion`) | 60-90 | — |
| T23 | Final gates | haiku | fixed episode.mp4 | `out/episode_v1.mp4`, gate logs | all six playbook §6 gates pass; numbers recorded | 15 | — |
| T24 | Report + bookkeeping | sonnet | all | `episode.json` (version, hours, voice choice + metrics, music), caption.txt (Sources list, AI line, music attribution), playbook §4/§9 lessons | caption has every sources.md item + "Animated in 3D with an AI narrator." + CC BY line; report to Reyan lists voice winner with numbers; **no publishing** | 20 | — |

Critical path: T01/T02 -> T03 -> T04 -> T05 -> T13 -> T14 -> T15 -> T16 -> T17 -> T18-T23. T08, T10, T11, T12 run alongside
T01-T05 so they are done before T13. Expected wall clock: ~3.5 h prep + ~3.5 h render + ~2 h review/fix = ~9 h.

## 7. Risks and mitigations

| risk | mitigation |
|---|---|
| Render time > budget (1920 f x 5 s = 2.7 h; 24-sample rows +40 %) | 24 samples only on `[24]`-tagged rows (CU/ECU of hands/movement, storm spray); sprites 2x not 3x; per-set shadow pool; no ray-trace; 10-s test measures real s/frame and the planner re-estimates before the full pass |
| Antigravity renders at the same time (ep03-antikythera-agy in progress) | before launch: `tasklist` for blender.exe; if another render is running, start ours only after it, or accept +60-100 % and say so in the log; never kill the other agent's processes |
| Memory reaper kills shells / ffmpeg | detached `.cmd` via `Start-Process -WindowStyle Hidden`; renders in strides that resume (`render.py` skips existing PNGs without `--force`); close browsers; compose from the session, not the background |
| edge-tts offline or rate-limited | 3 retries with back-off already in voiceover.py; fallback Kokoro `historian_uk` with the same metrics; captions are re-derived by Whisper either way |
| Remotion render flakiness (headless GL crash) | `compose.py --gl swangle --concurrency 1` retry; keep `out/captioned.mp4` only for SFX-only redos, full compose after any re-render |
| Thin hands/balance spokes shimmer at 16 samples | min thickness rule in T12, 24 samples on those rows, motion_check flicker gate on the spin test |
| Silver reads blue under sky | warm-shifted albedo + per-set world tint; B-R mask check in T12 and on frames in T18 |
| Fact drift in prose (the 5 traps) | T01 records them; T02 acceptance greps numbers against sources.md; T21 critique re-checks every on-screen callout |
| Grammar patch breaks older episodes | T08 regression hash on ep03 build; rig_character default output byte-identical |
