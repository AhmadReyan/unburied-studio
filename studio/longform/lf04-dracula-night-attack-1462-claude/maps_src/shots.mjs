// Stills and low previews of the map rows with one bundle. Run through run_heavy.py from studio/remotion:
//   node <this> <out dir> <small public dir> still s10:0,84 s18:64      |      ... video s10 s18
import { createRequire } from "node:module"; import path from "node:path";
const req = createRequire(path.join(process.cwd(), "package.json"));
const { bundle } = req("@remotion/bundler"); const { renderStill, renderMedia, selectComposition, openBrowser } = req("@remotion/renderer");
const [out, pub, mode, ...jobs] = process.argv.slice(2);
const serveUrl = await bundle({ entryPoint: path.resolve("src/dracula/mapsPreview.tsx"), publicDir: pub });
const b = await openBrowser("chrome");
for (const j of jobs) {
  const [id, fr] = j.split(":"); const composition = await selectComposition({ serveUrl, id: `map-${id}`, puppeteerInstance: b });
  if (mode === "video") { const t = Date.now(); await renderMedia({ composition, serveUrl, codec: "h264", crf: 22, scale: 0.5, concurrency: 1, outputLocation: path.join(out, `${id}.mp4`), puppeteerInstance: b }); console.log(id, "ms/frame", Math.round((Date.now() - t) / composition.durationInFrames)); }
  else for (const f of fr.split(",")) { await renderStill({ composition, serveUrl, frame: Math.min(+f, composition.durationInFrames - 1), output: path.join(out, `${id}_${f.padStart(3, "0")}.png`), puppeteerInstance: b, onBrowserLog: (l) => l.type === "error" && console.log(l.text) }); console.log(id, f); }
}
await b.close({ silent: true });
