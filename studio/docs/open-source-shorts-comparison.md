# Open-source AI Shorts projects vs our 2.5D studio (checked 2026-12-07)

Stars and last-push dates come from the GitHub API (`gh api repos/<owner>/<repo>`). Audience evidence means channel links or view numbers inside the repo README.

## 1. Comparison

| Project | Generates | Visual source | Audience evidence | Retention technique | Fits 2.5D? | Our file it would change |
|---|---|---|---|---|---|---|
| [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) (148k stars, pushed 2026-12-08) | topic to HD short | stock footage | Stars only. README has no channel or view claim. | subtitles, music | No | none |
| [ShortGPT](https://github.com/RayVentura/ShortGPT) (8.3k, last push 2025-02-10, stale) | scripted shorts | stock / AI images | Stars only; links a showcase video, no channel numbers | captions | No | none |
| [RedditVideoMakerBot](https://github.com/elebumm/RedditVideoMakerBot) (12.6k) | Reddit-story videos | gameplay background | README claims videos "get MILLIONS of views", no channel named | story read-aloud | No | none |
| [SaarD00 AI-Youtube-Shorts-Generator](https://github.com/SaarD00/AI-Youtube-Shorts-Generator) (295, 2026-10-13) | Gemini script, Edge-TTS, FFmpeg | two Pexels clips per scene ("A/B split") | none found | Hook, Context, Mechanism, Twist script structure | Structure only | `script.md` template |
| [AbdullahNaveed/ai-shorts-generator](https://github.com/AbdullahNaveed/ai-shorts-generator) (22, 2026-06-24) | captioned shorts | fal AI visuals or stock | none found | auto captions | No | none |
| [PurffleShorts](https://github.com/Chamanrajragu/purffle-shorts) (138 stars, created 2026-06-13; the aslamsheik026-beep URL is a 0-star copy) | full faceless pipeline plus upload | stock, AI images, gameplay | none found. README itself says "No tool can promise views". | Script Doctor rubric, key-word caption highlight, SFX 11 dB under voice, hook title, view-feedback loop | Ideas yes, visuals no | `script.md` check, `episode.json`, publish step |
| [OpenShorts](https://github.com/mutonby/openshorts) (10.3k, 2026-12-06) | clips cut from long videos | the creator's own footage | Stars; a launch video for its paid plan; no channel numbers | hook overlay, virality score, 10 title options, thumbnails | Titles and hook overlay only | `ReelComposition.tsx` |
| [brief2mp4](https://github.com/qualixar/brief2mp4) (108, 2026-11-24) | MP4 from a brief, including Blender and 9:16 | code, Three.js, Blender | none found; example films only | 9:16 beat table (hook 0-2 s, change every 2-4 s, loopable end), measured safe zones | Yes, closest match | `ReelComposition.tsx`, `STUDIO_RULES.md` |
| [manoletre/explainer-video](https://github.com/manoletre/explainer-video) (12, 2026-12-05) | 3Blue1Brown-style paper explainers | Manim | none found | narration-synced animation | Partly | none |
| [C4KEBX/motionexplainers](https://github.com/C4KEBX/motionexplainers) (0) | test pipeline | motion graphics | none found | none | No | none |
| dilshad00/my-animation | not checked | not checked | none found; the repo URL returns 404 | n/a | n/a | none |
| [awesome-claude-video-skills](https://github.com/zhuyansen/awesome-claude-video-skills) (3.5k) | list of 180 repos, 43 under "Stories & animation" | mixed | Lists stars and security grades only, no channel metrics | none | Discovery only | none |

## 2. Adopt (5)

1. **Script Doctor rubric** ([purffle-shorts](https://github.com/Chamanrajragu/purffle-shorts)). Add `scripts/script_check.py`, run before `shotlist.md`. It grades hook, curiosity, pacing, specificity, payoff and accuracy, and flags a long hook, filler words and no concrete numbers. A rewrite is kept only if it scores at least as high. It also checks our existing 150-170 word and "twist near 40 s" rules.
2. **Safe-zone audit** ([brief2mp4 formats.md](https://github.com/qualixar/brief2mp4/blob/main/plugin/skills/brief2mp4/references/formats.md)). It treats the bottom 672 px as unsafe across YouTube Shorts, Reels and TikTok, so text belongs at Y 288-1248. Our captions sit at `top: 1270` in `studio/remotion/src/ReelComposition.tsx`, below that line, and our debug overlay assumes only 350 px. Check a real YouTube Shorts screenshot. If captions are covered, raise `top` to about 1090 for the YouTube cut.
3. **Own-channel feedback loop** ([purffle-shorts](https://github.com/Chamanrajragu/purffle-shorts)). Add `views_24h`, `views_7d`, `publish_hour` and `format` to `episode.json`, plus a `stats.py` that compares them once 8 or more episodes exist. This is the only growth mechanism in these repos that rests on your own data and not on creator-blog rules.
4. **Search-led titles and uploaded captions** ([purffle-shorts](https://github.com/Chamanrajragu/purffle-shorts), [OpenShorts](https://github.com/mutonby/openshorts)). Write 3 title options per episode into `caption.txt`, taken from YouTube search suggestions. Upload the Whisper word timings as an SRT track on YouTube.
5. **First-frame hook text** ([brief2mp4](https://github.com/qualixar/brief2mp4), [OpenShorts](https://github.com/mutonby/openshorts) hook overlays). Add a `hookTitle` prop to `ReelComposition.tsx`: large text on frames 0-60 above the caption zone, which also serves as the cover. Keep shot 1 in `shotlist.md` as the real hook visual.

Already in our pipeline, so nothing to copy: stressed-word caption colour, SFX keyed to physical events, a loop ending.

## 3. Ignore

- Stock-footage slideshows ([MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo), [SaarD00](https://github.com/SaarD00/AI-Youtube-Shorts-Generator)): not original animation.
- AI-image Ken Burns ([ShortGPT](https://github.com/RayVentura/ShortGPT), [AbdullahNaveed](https://github.com/AbdullahNaveed/ai-shorts-generator)): breaks the "flat cut-out in a lit 3D set" rule.
- Reddit and gameplay splits ([RedditVideoMakerBot](https://github.com/elebumm/RedditVideoMakerBot)): not sourced true stories.
- Long-video clipping ([OpenShorts](https://github.com/mutonby/openshorts)): reuses other people's footage.
- Auto-upload farms and bulk posting (SaarD00 cites about 6 uploads a day): one episode costs a night of rendering, and volume does not fit our quality bar.
- Thompson-sampling format choice: needs dozens of videos before it helps.
- Emoji-per-scene and generic whoosh SFX: conflict with "SFX only on physical events".

## 4. Is there proof for animated character shorts?

No. I found no open-source project that makes animated character shorts and also shows verified channel numbers. Star counts (MoneyPrinterTurbo 148k) measure developer interest, not viewers. The only view claim is RedditVideoMakerBot's unnamed "millions of views", which I could not verify. A web search for open-source animated-character pipelines surfaced tools (AI Comic Builder, MicroDrama AI, a code-only stick-figure project) but none reporting subscriber or view numbers ([AlphaSignal](https://alphasignal.ai/news/ai-comic-builder-turns-any-script-into-an-animated-short-with-1-8k-stars.md), [MicroDrama README](https://raw.githubusercontent.com/Anil-matcha/Open-AI-Micro-Drama-Generator/main/README.md), [HackerNoon](https://hackernoon.com/i-built-a-poor-mans-pixar-using-python-gemini-and-my-sense-of-humor)). The retention rules from creator blogs (hook in the first frame, a change every 1.5-2 s, loops count as views) remain unverified. No repo gives a growth formula, so your own per-episode analytics (adopt item 3) matter more than any repo's rules.
