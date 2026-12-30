// Card stills from a bundle with one browser (through run_heavy.py): node stills.mjs <bundle> <outDir> <scale> name:frame ...   |   node stills.mjs <bundle> <out.mp4> <scale> clip:from:to
import { createRequire } from "module";
import { readFileSync } from "fs";
const require = createRequire(new URL("../../package.json", import.meta.url));
const { selectComposition, renderStill, renderMedia, openBrowser } = require("@remotion/renderer");
const [serveUrl, out, scale, ...rest] = process.argv.slice(2);
// PREVIEW=1: play the small previews in public/aether/preview instead of the finished clips
const inputProps = process.env.PREVIEW ? { manifest: JSON.parse(readFileSync(new URL("../../public/aether/preview/manifest.json", import.meta.url), "utf8")) } : {};
const browser = await openBrowser("chrome");
const composition = await selectComposition({ serveUrl, id: "AetherFull", inputProps, puppeteerInstance: browser });
let bad = 0;
if (rest[0].startsWith("clip:")) {
  const [, a, z] = rest[0].split(":").map(Number);
  await renderMedia({ composition, serveUrl, outputLocation: out, codec: "h264", crf: 20, scale: Number(scale), frameRange: [a, z], concurrency: 1, muted: true, puppeteerInstance: browser, inputProps });
} else {
  for (const it of rest) {
    const [name, f] = it.split(":"), t = Date.now();
    try {
      await renderStill({ composition, serveUrl, output: `${out}/${name}.jpg`, frame: Number(f), imageFormat: "jpeg", jpegQuality: 92, scale: Number(scale), puppeteerInstance: browser, inputProps });
      console.log("STILL", name, f, `${Date.now() - t}ms`);
    } catch (e) { bad++; console.log("FAILED", name, f, String(e.message).slice(0, 300)); }
  }
}
await browser.close({ silent: true });
process.exit(bad ? 1 : 0);
