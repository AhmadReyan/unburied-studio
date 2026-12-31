// Many stills or one short low-res clip from a bundle with one browser. Run through run_heavy.py.
//   node stills.mjs still <bundle> <outDir> <scale> name:frame name:frame ...
//   node stills.mjs clip  <bundle> <out.mp4> <scale> <from> <to>
import { createRequire } from "module";
const require = createRequire(new URL("../../remotion/package.json", import.meta.url));
const { selectComposition, renderStill, renderMedia, openBrowser } = require("@remotion/renderer");
const [mode, serveUrl, out, scale, ...rest] = process.argv.slice(2);
const browser = await openBrowser("chrome");
const composition = await selectComposition({ serveUrl, id: "DraculaFull", inputProps: {}, puppeteerInstance: browser });
if (mode === "still") {
  for (const it of rest) {
    const [name, f] = it.split(":");
    const t = Date.now();
    await renderStill({ composition, serveUrl, output: `${out}/${name}.jpg`, frame: Number(f), imageFormat: "jpeg", jpegQuality: 88, scale: Number(scale), puppeteerInstance: browser, inputProps: {} });
    console.log("STILL", name, f, `${Date.now() - t}ms`);
  }
} else {
  await renderMedia({ composition, serveUrl, outputLocation: out, codec: "h264", crf: 23, scale: Number(scale), frameRange: [Number(rest[0]), Number(rest[1])], concurrency: 1, muted: true, puppeteerInstance: browser, inputProps: {} });
  console.log("CLIP", out);
}
await browser.close({ silent: true });
process.exit(0);
