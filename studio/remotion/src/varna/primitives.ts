import { Easing } from "remotion";

export const PARCH_LIGHT = "#E8D7B4";
export const PARCH_DARK = "#C5A875";
export const SEA_LIGHT = "#24404F";
export const SEA_DARK = "#142630";
export const INK = "#221811";
export const INK_SOFT = "#4B3A2A";
export const GOLD = "#E5B449";
export const GOLD_BRIGHT = "#FFD670";
export const OTTOMAN = "#146B48";
export const OTTOMAN_LIGHT = "#229667";
export const CRUSADER = "#A62626";
export const CRUSADER_LIGHT = "#D44242";
export const VENICE = "#225884";
export const SERBIA = "#3B5998";
export const CREAM = "#FAF2DF";

export const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
export const prog = (f: number, a: number, b: number) => clamp01((f - a) / Math.max(1e-6, b - a));
export const easeIO = (t: number) => Easing.inOut(Easing.cubic)(clamp01(t));
export const easeOut = (t: number) => Easing.out(Easing.cubic)(clamp01(t));

export function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export interface ProjPt {
  sx: number;
  sy: number;
  sc: number;
}

export function project3D(
  wx: number,
  wy: number,
  wz: number,
  camX: number,
  camY: number,
  camZoom: number,
  tilt: number
): ProjPt {
  const dx = wx - camX;
  const dy = wy - camY;
  const depth = 1380 - dy * tilt;
  const persp = (1380 / Math.max(460, depth)) * camZoom;
  const sx = 960 + dx * persp;
  const sy = 560 + dy * (1 - tilt * 0.28) * persp - wz * persp;
  return { sx, sy, sc: persp };
}

export function samplePath(pts: [number, number][], t: number): { x: number; y: number; dx: number; dy: number } {
  const ct = clamp01(t);
  const fIdx = ct * (pts.length - 1);
  const i0 = Math.min(pts.length - 2, Math.floor(fIdx));
  const lt = fIdx - i0;
  const x = pts[i0][0] + (pts[i0 + 1][0] - pts[i0][0]) * lt;
  const y = pts[i0][1] + (pts[i0 + 1][1] - pts[i0][1]) * lt;
  const dx = pts[i0 + 1][0] - pts[i0][0];
  const dy = pts[i0 + 1][1] - pts[i0][1];
  return { x, y, dx, dy };
}

export function drawTacticalArrow(
  ctx: CanvasRenderingContext2D,
  pts: [number, number][],
  progress: number,
  color: string,
  outline: string,
  width: number,
  proj: (x: number, y: number, z?: number) => ProjPt,
  opacity: number = 0.92
) {
  if (progress <= 0.03 || opacity <= 0.01) return;
  const samples = 40;
  const sampled: ProjPt[] = [];
  for (let i = 0; i <= samples; i++) {
    const p = samplePath(pts, (i / samples) * progress);
    sampled.push(proj(p.x, p.y, 3));
  }
  if (sampled.length < 3) return;

  ctx.save();
  ctx.globalAlpha = opacity;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  ctx.beginPath();
  ctx.moveTo(sampled[0].sx, sampled[0].sy);
  for (let i = 1; i < sampled.length; i++) ctx.lineTo(sampled[i].sx, sampled[i].sy);
  ctx.strokeStyle = outline;
  ctx.lineWidth = width + 6;
  ctx.stroke();

  ctx.beginPath();
  ctx.moveTo(sampled[0].sx, sampled[0].sy);
  for (let i = 1; i < sampled.length; i++) ctx.lineTo(sampled[i].sx, sampled[i].sy);
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.stroke();

  const tip = sampled[sampled.length - 1];
  const prev = sampled[Math.max(0, sampled.length - 4)];
  const ang = Math.atan2(tip.sy - prev.sy, tip.sx - prev.sx);
  const headLen = Math.max(22, width * 2.15) * Math.min(1.3, tip.sc);
  const headW = Math.max(14, width * 1.35) * Math.min(1.3, tip.sc);

  ctx.save();
  ctx.translate(tip.sx, tip.sy);
  ctx.rotate(ang);
  ctx.beginPath();
  ctx.moveTo(headLen * 0.58, 0);
  ctx.lineTo(-headLen * 0.55, -headW);
  ctx.lineTo(-headLen * 0.22, 0);
  ctx.lineTo(-headLen * 0.55, headW);
  ctx.closePath();
  ctx.fillStyle = color;
  ctx.fill();
  ctx.lineWidth = 3;
  ctx.strokeStyle = outline;
  ctx.stroke();
  ctx.restore();
  ctx.restore();
}

export type UnitKind = "cavalry" | "infantry" | "wagon" | "king" | "champion";
export type SideKind = "ottoman" | "crusader" | "serbian";

export function drawMiniSoldier(
  ctx: CanvasRenderingContext2D,
  kind: UnitKind,
  side: SideKind,
  sx: number,
  sy: number,
  sc: number,
  f: number,
  phase: number,
  moving: number,
  facing: number,
  fallen: boolean = false
) {
  ctx.save();
  ctx.translate(sx, sy);
  ctx.scale(sc, sc);

  const sideColor = side === "ottoman" ? OTTOMAN : side === "serbian" ? SERBIA : CRUSADER;

  if (fallen) {
    ctx.globalAlpha = 0.65;
    ctx.fillStyle = "rgba(20,14,10,0.35)";
    ctx.beginPath();
    ctx.ellipse(0, 2, 12, 5, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = INK;
    ctx.lineWidth = 1.8;
    ctx.fillStyle = sideColor;
    ctx.beginPath();
    ctx.ellipse(0, -1, 10, 4.5, 0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
    return;
  }

  const bob = moving > 0.05 ? Math.abs(Math.sin(f * 0.42 + phase)) * 4.5 * moving : Math.sin(f * 0.09 + phase) * 0.7;
  const stride = moving > 0.05 ? Math.sin(f * 0.42 + phase) * 5 * moving : 0;

  ctx.fillStyle = "rgba(25, 18, 12, 0.34)";
  ctx.beginPath();
  ctx.ellipse(
    0,
    3,
    kind === "wagon" ? 22 : kind === "cavalry" || kind === "king" ? 13 : 7,
    kind === "wagon" ? 8 : 4.5,
    0,
    0,
    Math.PI * 2
  );
  ctx.fill();

  if (kind === "wagon") {
    ctx.fillStyle = "#7D522D";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 2.2;
    ctx.fillRect(-18, -16 - bob * 0.3, 36, 15);
    ctx.strokeRect(-18, -16 - bob * 0.3, 36, 15);
    ctx.fillStyle = "#EAE0C8";
    ctx.beginPath();
    ctx.ellipse(0, -16 - bob * 0.3, 18, 9, 0, Math.PI, 0);
    ctx.fill();
    ctx.stroke();
    for (const wx of [-11, 11]) {
      ctx.fillStyle = "#4A2F19";
      ctx.beginPath();
      ctx.arc(wx, -1, 5.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }
    ctx.restore();
    return;
  }

  ctx.scale(facing, 1);

  if (kind === "cavalry" || kind === "king") {
    const isKing = kind === "king";
    const scaleK = isKing ? 1.45 : 1.0;
    ctx.scale(scaleK, scaleK);

    ctx.strokeStyle = "#2B1C12";
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.moveTo(-6, -4 - bob);
    ctx.lineTo(-9 - stride, 3);
    ctx.moveTo(6, -4 - bob);
    ctx.lineTo(9 + stride, 3);
    ctx.stroke();

    ctx.fillStyle = isKing ? "#F2ECE0" : side === "ottoman" ? "#7C5233" : "#5A3D2B";
    ctx.strokeStyle = "#1E140E";
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.ellipse(0, -8 - bob, 11, 5.5, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.ellipse(10, -15 - bob, 4.5, 3, -0.45, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = isKing ? "#C91E1E" : sideColor;
    ctx.beginPath();
    ctx.roundRect(-4.5, -22 - bob, 9, 12, 3);
    ctx.fill();
    ctx.stroke();

    if (isKing) {
      ctx.fillStyle = GOLD_BRIGHT;
      ctx.beginPath();
      ctx.arc(0, -26 - bob, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.strokeStyle = GOLD_BRIGHT;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(2, -18 - bob);
      ctx.lineTo(20, -34 - bob);
      ctx.stroke();
    } else if (side === "ottoman") {
      ctx.fillStyle = "#F7EBD0";
      ctx.beginPath();
      ctx.arc(0, -26 - bob, 4.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.strokeStyle = GOLD;
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(4, -18 - bob);
      ctx.quadraticCurveTo(12, -25 - bob, 10, -32 - bob);
      ctx.stroke();
    } else {
      ctx.fillStyle = "#C9D3DC";
      ctx.beginPath();
      ctx.arc(0, -26 - bob, 4.1, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.strokeStyle = "#D8E0E8";
      ctx.lineWidth = 1.7;
      ctx.beginPath();
      ctx.moveTo(3, -17 - bob);
      ctx.lineTo(16, -32 - bob);
      ctx.stroke();
    }
  } else {
    const isChamp = kind === "champion";
    const k = isChamp ? 1.45 : 1.0;
    ctx.scale(k, k);

    ctx.fillStyle = isChamp ? "#0F5438" : sideColor;
    ctx.strokeStyle = "#1B140E";
    ctx.lineWidth = 1.7;
    ctx.beginPath();
    ctx.roundRect(-4.5, -16 - bob, 9, 14, 2.5);
    ctx.fill();
    ctx.stroke();

    if (side === "ottoman") {
      ctx.fillStyle = CREAM;
      ctx.beginPath();
      ctx.moveTo(-3.5, -19 - bob);
      ctx.lineTo(-2.5, -28 - bob);
      ctx.lineTo(3.5, -26 - bob);
      ctx.lineTo(3.5, -19 - bob);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    } else {
      ctx.fillStyle = "#C9D3DC";
      ctx.beginPath();
      ctx.arc(0, -22 - bob, 4.0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }

    ctx.strokeStyle = isChamp ? GOLD_BRIGHT : "#D6DFE6";
    ctx.lineWidth = isChamp ? 2.4 : 1.6;
    ctx.beginPath();
    ctx.moveTo(2, -12 - bob);
    ctx.lineTo(14, -29 - bob);
    ctx.stroke();
  }
  ctx.restore();
}

// Draw an animated medieval galley with rowing oars and water wake ripples!
export function drawGalley(
  ctx: CanvasRenderingContext2D,
  sx: number,
  sy: number,
  sc: number,
  f: number,
  phase: number,
  hullColor: string,
  sailColor: string,
  facing: number = 1
) {
  ctx.save();
  ctx.translate(sx, sy);
  ctx.scale(sc * facing, sc);
  const bob = Math.sin(f * 0.14 + phase) * 2.0;
  const oarAng = Math.sin(f * 0.34 + phase) * 0.45;

  // Water wake ripples
  ctx.strokeStyle = "rgba(175, 224, 240, 0.55)";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.ellipse(0, 7, 26 + Math.sin(f * 0.15 + phase) * 4, 7, 0, 0, Math.PI * 2);
  ctx.stroke();

  // Rowing oars (4 oars animated back and forth!)
  ctx.strokeStyle = "#5A3D22";
  ctx.lineWidth = 2.2;
  for (const ox of [-11, -4, 3, 10]) {
    ctx.beginPath();
    ctx.moveTo(ox, 1 + bob);
    ctx.lineTo(ox + Math.sin(oarAng) * 8, 12 + bob);
    ctx.stroke();
  }

  // Galley hull
  ctx.fillStyle = hullColor;
  ctx.strokeStyle = INK;
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.moveTo(-24, -2 + bob);
  ctx.lineTo(26, -2 + bob);
  ctx.lineTo(16, 8 + bob);
  ctx.lineTo(-16, 8 + bob);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Mast & billowing lateen sail
  ctx.strokeStyle = "#3E2A17";
  ctx.lineWidth = 2.6;
  ctx.beginPath();
  ctx.moveTo(0, -2 + bob);
  ctx.lineTo(0, -28 + bob);
  ctx.stroke();

  ctx.fillStyle = sailColor;
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.moveTo(-2, -26 + bob);
  ctx.quadraticCurveTo(18, -18 + bob, 16, -6 + bob);
  ctx.lineTo(-2, -8 + bob);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  ctx.restore();
}

// Draw a miniature animated army column (NO PLACARDS — actual soldiers/knights/wagons + waving war banner!)
export function drawArmyColumn(
  ctx: CanvasRenderingContext2D,
  cx: number,
  cy: number,
  side: SideKind,
  count: number,
  withWagons: boolean,
  facing: number,
  moving: number,
  f: number,
  proj: (x: number, y: number, z?: number) => ProjPt,
  label: string,
  sub: string,
  opacity: number = 1
) {
  if (opacity <= 0.02) return;
  const cols = Math.min(6, Math.max(3, Math.ceil(Math.sqrt(count * 1.4))));
  const rows = Math.ceil(count / cols);
  ctx.save();
  ctx.globalAlpha = opacity;

  const list: { wx: number; wy: number; kind: UnitKind; ph: number }[] = [];
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      if (list.length >= count) break;
      const ox = (c - (cols - 1) / 2) * 24 + ((r % 2) * 8 - 4);
      const oy = (r - (rows - 1) / 2) * 19;
      const kind: UnitKind = side === "ottoman" && r === 0 ? "infantry" : "cavalry";
      list.push({ wx: cx + ox, wy: cy + oy, kind, ph: (r * 7 + c * 13) * 0.6 });
    }
  }
  if (withWagons) {
    for (let w = 0; w < 3; w++) {
      list.push({ wx: cx + (w - 1) * 44, wy: cy + rows * 12 + 12, kind: "wagon", ph: w * 1.1 });
    }
  }
  list.sort((a, b) => a.wy - b.wy);

  // Dust trail under marching column
  if (moving > 0.2) {
    const dp = proj(cx - facing * 18, cy + 4, 2);
    const dg = ctx.createRadialGradient(dp.sx, dp.sy, 4, dp.sx, dp.sy, 72 * dp.sc);
    dg.addColorStop(0, "rgba(218, 188, 140, 0.36)");
    dg.addColorStop(1, "rgba(218, 188, 140, 0)");
    ctx.fillStyle = dg;
    ctx.beginPath();
    ctx.arc(dp.sx, dp.sy, 72 * dp.sc, 0, Math.PI * 2);
    ctx.fill();
  }

  for (const item of list) {
    const p = proj(item.wx, item.wy, 0);
    drawMiniSoldier(ctx, item.kind, side, p.sx, p.sy, p.sc * 0.85, f, item.ph, moving, facing, false);
  }

  // Fluttering war banner above the miniature soldiers
  const bp = proj(cx, cy - rows * 10 - 6, 18);
  drawBanner(ctx, bp.sx, bp.sy, bp.sc * 0.92, f, side, label, sub, opacity);
  ctx.restore();
}

export function drawBanner(
  ctx: CanvasRenderingContext2D,
  sx: number,
  sy: number,
  sc: number,
  f: number,
  side: SideKind,
  label: string,
  sub: string,
  opacity: number = 1
) {
  if (opacity <= 0.02) return;
  ctx.save();
  ctx.globalAlpha = opacity;
  ctx.translate(sx, sy);
  ctx.scale(sc, sc);

  const wave = Math.sin(f * 0.18 + sx * 0.01) * 4;
  const flagColor = side === "ottoman" ? OTTOMAN : side === "serbian" ? SERBIA : CRUSADER;

  ctx.strokeStyle = "#3A2718";
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(0, -56);
  ctx.stroke();

  ctx.fillStyle = flagColor;
  ctx.strokeStyle = GOLD_BRIGHT;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(0, -55);
  ctx.quadraticCurveTo(22, -59 + wave, 44, -52 - wave * 0.5);
  ctx.lineTo(36, -42 - wave * 0.3);
  ctx.lineTo(44, -33 + wave * 0.5);
  ctx.quadraticCurveTo(22, -37 + wave, 0, -35);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  if (side === "ottoman") {
    ctx.fillStyle = GOLD_BRIGHT;
    ctx.beginPath();
    ctx.arc(17, -45 + wave * 0.3, 5.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = OTTOMAN;
    ctx.beginPath();
    ctx.arc(19.5, -45 + wave * 0.3, 4.4, 0, Math.PI * 2);
    ctx.fill();
  } else {
    ctx.strokeStyle = CREAM;
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(16, -51 + wave * 0.3);
    ctx.lineTo(16, -39 + wave * 0.3);
    ctx.moveTo(10, -45 + wave * 0.3);
    ctx.lineTo(22, -45 + wave * 0.3);
    ctx.stroke();
  }

  ctx.font = "bold 14px Arial, sans-serif";
  const tw = Math.max(ctx.measureText(label).width, ctx.measureText(sub).width) + 24;
  ctx.fillStyle = "rgba(18, 20, 26, 0.88)";
  ctx.strokeStyle = side === "ottoman" ? GOLD : "#F0D8B8";
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.roundRect(-tw / 2, -96, tw, 34, 6);
  ctx.fill();
  ctx.stroke();

  ctx.textAlign = "center";
  ctx.fillStyle = CREAM;
  ctx.font = "bold 13px Arial, sans-serif";
  ctx.fillText(label, 0, -81);
  ctx.fillStyle = GOLD_BRIGHT;
  ctx.font = "bold 11px Arial, sans-serif";
  ctx.fillText(sub, 0, -68);

  ctx.restore();
}

// Draw a miniature 3D isometric stone fortress/city on a campaign map
export function drawFortress(
  ctx: CanvasRenderingContext2D,
  sx: number,
  sy: number,
  sc: number,
  name: string,
  owner: SideKind | "neutral",
  major: boolean = false
) {
  ctx.save();
  ctx.translate(sx, sy);
  ctx.scale(sc, sc);

  const flagC = owner === "ottoman" ? OTTOMAN : owner === "crusader" ? CRUSADER : owner === "serbian" ? SERBIA : "#7A6A53";
  const s = major ? 1.25 : 0.9;
  ctx.scale(s, s);

  // Stone base & battlements
  ctx.fillStyle = "#B8A58B";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 2;
  ctx.fillRect(-16, -16, 32, 18);
  ctx.strokeRect(-16, -16, 32, 18);
  // Corner towers
  ctx.fillStyle = "#CBB89C";
  ctx.fillRect(-20, -24, 10, 26);
  ctx.strokeRect(-20, -24, 10, 26);
  ctx.fillRect(10, -24, 10, 26);
  ctx.strokeRect(10, -24, 10, 26);
  // Roof caps
  ctx.fillStyle = flagC;
  ctx.beginPath();
  ctx.moveTo(-22, -24);
  ctx.lineTo(-15, -34);
  ctx.lineTo(-8, -24);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(8, -24);
  ctx.lineTo(15, -34);
  ctx.lineTo(22, -24);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Crisp label beneath fortress
  ctx.scale(1 / s, 1 / s);
  ctx.font = `bold ${major ? 18 : 14}px Arial, sans-serif`;
  ctx.textAlign = "center";
  ctx.lineWidth = 4;
  ctx.strokeStyle = CREAM;
  ctx.strokeText(name, 0, 22);
  ctx.fillStyle = INK;
  ctx.fillText(name, 0, 22);
  ctx.restore();
}

// Draw reusable 3D-projected Balkans + Black Sea + Straits + Anatolia campaign map
export function drawBalkansMap3D(
  ctx: CanvasRenderingContext2D,
  proj: (x: number, y: number, z?: number) => ProjPt,
  winter: boolean = false,
  night: boolean = false
) {
  // Sea fill
  const seaG = ctx.createLinearGradient(0, 0, 1920, 1080);
  seaG.addColorStop(0, night ? "#12212B" : SEA_LIGHT);
  seaG.addColorStop(1, night ? "#0A141B" : SEA_DARK);
  ctx.fillStyle = seaG;
  ctx.fillRect(0, 0, 1920, 1080);

  const drawPoly = (pts: [number, number][], fill: string, stroke?: string, lw = 3.5) => {
    ctx.beginPath();
    pts.forEach(([x, y], i) => {
      const p = proj(x, y, 0);
      if (i === 0) ctx.moveTo(p.sx, p.sy);
      else ctx.lineTo(p.sx, p.sy);
    });
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lw;
      ctx.stroke();
    }
  };

  // European Landmass (Hungary, Serbia, Wallachia, Bulgaria, Thrace, Greece)
  const landEuro = night ? "#8C7654" : winter ? "#DDD9CF" : PARCH_LIGHT;
  const landAsia = night ? "#7C6646" : winter ? "#D2C4A8" : "#D5B783";
  drawPoly(
    [
      [-1200, -700], [380, -700], [320, -340], [260, -210], [275, -100], [245, -10],
      [230, 80], [265, 145], [325, 195], [310, 215], [225, 238], [140, 275], [95, 315],
      [55, 345], [10, 325], [-50, 335], [-140, 395], [-220, 480], [-300, 720], [-1200, 720],
    ],
    landEuro,
    INK,
    4
  );

  // Anatolia (Asian Ottoman side across Bosphorus & Dardanelles)
  drawPoly(
    [
      [345, 192], [470, 160], [660, 130], [920, 120], [1250, 110], [1250, 750],
      [40, 750], [75, 520], [105, 385], [132, 338], [225, 305], [295, 270], [338, 232],
    ],
    landAsia,
    INK,
    4
  );

  // Danube River
  const danube: [number, number][] = [
    [-820, -350], [-650, -280], [-480, -210], [-280, -175], [-60, -205], [130, -245], [270, -295],
  ];
  ctx.save();
  ctx.lineCap = "round";
  ctx.beginPath();
  danube.forEach(([x, y], i) => {
    const p = proj(x, y, 1);
    if (i === 0) ctx.moveTo(p.sx, p.sy);
    else ctx.lineTo(p.sx, p.sy);
  });
  ctx.strokeStyle = "#31607A";
  ctx.lineWidth = 10;
  ctx.stroke();
  ctx.strokeStyle = "#76B2CE";
  ctx.lineWidth = 3;
  ctx.stroke();
  ctx.restore();

  // Balkan Mountains (3D peaks!)
  const peaks: [number, number][] = [
    [-360, -40], [-300, -52], [-240, -42], [-180, -55], [-120, -45], [-60, -56], [0, -44], [60, -52], [120, -42],
  ];
  for (const [mx, my] of peaks) {
    const baseL = proj(mx - 28, my + 16, 0);
    const baseR = proj(mx + 28, my + 16, 0);
    const tip = proj(mx, my - 6, 32);
    ctx.fillStyle = winter ? "#C9CDD2" : "#B59664";
    ctx.strokeStyle = "#5F492E";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(baseL.sx, baseL.sy);
    ctx.lineTo(tip.sx, tip.sy);
    ctx.lineTo(baseR.sx, baseR.sy);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    if (winter) {
      // Snow cap
      ctx.fillStyle = "#F5F8FA";
      ctx.beginPath();
      ctx.moveTo((baseL.sx + tip.sx) / 2, (baseL.sy + tip.sy) / 2);
      ctx.lineTo(tip.sx, tip.sy);
      ctx.lineTo((baseR.sx + tip.sx) / 2, (baseR.sy + tip.sy) / 2);
      ctx.closePath();
      ctx.fill();
    }
  }

  // Water & Region Labels
  const lbl = (txt: string, wx: number, wy: number, col: string, sz: number) => {
    const p = proj(wx, wy, 0);
    ctx.save();
    ctx.fillStyle = col;
    ctx.font = `italic bold ${Math.round(sz * p.sc)}px Georgia, serif`;
    ctx.textAlign = "center";
    ctx.fillText(txt, p.sx, p.sy);
    ctx.restore();
  };
  lbl("BLACK SEA", 620, -140, "#89B6CA", 34);
  lbl("AEGEAN SEA", -70, 520, "#89B6CA", 26);
  lbl("ANATOLIA", 620, 380, night ? "#C7AE82" : "#5D442A", 34);
  lbl("HUNGARY", -580, -340, night ? "#C7AE82" : "#5D442A", 28);
  lbl("SERBIA", -440, -110, night ? "#C7AE82" : "#5D442A", 22);
}
