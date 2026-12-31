// node stills.mjs <bundle> <outDir> <scale> frame ...      stills of the short
import { createRequire } from "module";
const require = createRequire(new URL("../../remotion/package.json", import.meta.url)); const { selectComposition, renderStill, openBrowser } = require("@remotion/renderer");
const [serveUrl, out, scale, ...fr] = process.argv.slice(2), b = await openBrowser("chrome"), composition = await selectComposition({ serveUrl, id: process.env.COMP || "AetherShort1", puppeteerInstance: b });
for (const f of fr) { try { await renderStill({ composition, serveUrl, output: `${out}/f_${f.padStart(4, "0")}.png`, frame: Number(f), scale: Number(scale), puppeteerInstance: b }); } catch (e) { console.log("FAILED", f, String(e.message).slice(0, 250)); } }
await b.close({ silent: true });
