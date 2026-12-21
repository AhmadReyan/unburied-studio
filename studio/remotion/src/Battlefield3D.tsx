import React, { useLayoutEffect, useRef } from "react";
import { AbsoluteFill, Easing, interpolate } from "remotion";

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const prog = (f: number, a: number, b: number) => clamp01((f - a) / Math.max(1, b - a));
const easeIO = (t: number) => Easing.inOut(Easing.cubic)(clamp01(t));
const easeOut = (t: number) => Easing.out(Easing.cubic)(clamp01(t));

// Deterministic PRNG for reproducible frame-exact Remotion rendering (zero flicker!)
function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

interface Soldier {
  id: number;
  group:
    | "otto_left"
    | "otto_right"
    | "janissary"
    | "crus_left"
    | "crus_right"
    | "king_guard"
    | "king_hero"
    | "coja_hero";
  kind: "cavalry" | "infantry" | "wagon" | "king" | "champion";
  side: "ottoman" | "crusader";
  // Base local formation offset inside group (world units: X in [-900, 900], Y in [-550, 550])
  ox: number;
  oy: number;
  phase: number;
  speedMul: number;
  scatterAng: number;
  scatterDist: number;
  fallAt: number; // 0..1 phase threshold when individual soldier can fall
}

// Build 178 individual miniature soldiers, horsemen, wagons & heroes deterministically once!
function createArmies(): Soldier[] {
  const rng = mulberry32(14441110);
  const units: Soldier[] = [];
  let id = 0;

  const addGrid = (
    group: Soldier["group"],
    kind: Soldier["kind"],
    side: Soldier["side"],
    cols: number,
    rows: number,
    sx: number,
    sy: number
  ) => {
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        units.push({
          id: id++,
          group,
          kind,
          side,
          ox: (c - (cols - 1) / 2) * sx + (rng() - 0.5) * sx * 0.28,
          oy: (r - (rows - 1) / 2) * sy + (rng() - 0.5) * sy * 0.28,
          phase: rng() * Math.PI * 2,
          speedMul: 0.85 + rng() * 0.35,
          scatterAng: (rng() - 0.5) * 1.1,
          scatterDist: 0.75 + rng() * 0.65,
          fallAt: 0.25 + rng() * 0.72,
        });
      }
    }
  };

  // Ottoman Left (Anatolian Sipahis: 28 horsemen) & Right (Rumelian Sipahis: 28 horsemen)
  addGrid("otto_left", "cavalry", "ottoman", 7, 4, 29, 24);
  addGrid("otto_right", "cavalry", "ottoman", 7, 4, 29, 24);

  // Ottoman Elite Janissary Guard Hollow Square (48 pikemen/archers in tight perimeter formation!)
  const sqCoords: [number, number][] = [];
  for (let i = -6; i <= 6; i++) {
    sqCoords.push([i * 21, -72]);
    sqCoords.push([i * 21, 72]);
    if (Math.abs(i) <= 5) {
      sqCoords.push([i * 21, -50]);
      sqCoords.push([i * 21, 50]);
    }
  }
  for (let j = -2; j <= 2; j++) {
    sqCoords.push([-126, j * 22]);
    sqCoords.push([126, j * 22]);
    sqCoords.push([-104, j * 22]);
    sqCoords.push([104, j * 22]);
  }
  for (const [ox, oy] of sqCoords) {
    units.push({
      id: id++,
      group: "janissary",
      kind: "infantry",
      side: "ottoman",
      ox: ox + (rng() - 0.5) * 5,
      oy: oy + (rng() - 0.5) * 5,
      phase: rng() * Math.PI * 2,
      speedMul: 1.0,
      scatterAng: 0,
      scatterDist: 0,
      fallAt: 99,
    });
  }

  // Crusader Left (John Hunyadi's Heavy Knights: 28 horsemen)
  addGrid("crus_left", "cavalry", "crusader", 7, 4, 30, 25);

  // Crusader Right (Knights: 20 + 5 Wooden War Wagons)
  addGrid("crus_right", "cavalry", "crusader", 5, 4, 30, 24);
  for (let w = 0; w < 5; w++) {
    units.push({
      id: id++,
      group: "crus_right",
      kind: "wagon",
      side: "crusader",
      ox: (w - 2) * 54,
      oy: 78,
      phase: w * 0.7,
      speedMul: 0.65,
      scatterAng: 0,
      scatterDist: 0.3,
      fallAt: 99,
    });
  }

  // King Wladyslaw's Royal Polish Guard (20 plumed heavy knights in wedge + King Hero at tip!)
  addGrid("king_guard", "cavalry", "crusader", 5, 4, 27, 23);
  units.push({
    id: id++,
    group: "king_hero",
    kind: "king",
    side: "crusader",
    ox: 0,
    oy: -42,
    phase: 0,
    speedMul: 1.0,
    scatterAng: 0,
    scatterDist: 0,
    fallAt: 0.5,
  });

  // Veteran Janissary Champion (Coja Hizir) stepping out inside the square to unhorse the King
  units.push({
    id: id++,
    group: "coja_hero",
    kind: "champion",
    side: "ottoman",
    ox: 22,
    oy: 18,
    phase: 1.2,
    speedMul: 1.0,
    scatterAng: 0,
    scatterDist: 0,
    fallAt: 99,
  });

  return units;
}

const ARMIES = createArmies();

// ---------- 3D Perspective Camera Projection ----------
// World plane: X right [-960..960], Y south (toward viewer) [-540..540], Z up [0..300]
function project3D(
  wx: number,
  wy: number,
  wz: number,
  camX: number,
  camY: number,
  camZoom: number,
  tilt: number
): { sx: number; sy: number; sc: number } {
  const dx = wx - camX;
  const dy = wy - camY;
  // Perspective foreshortening as objects sit further north (negative dy) vs closer south (positive dy)
  const depth = 1380 - dy * tilt;
  const persp = (1380 / Math.max(480, depth)) * camZoom;
  const sx = 960 + dx * persp;
  const sy = 565 + dy * (1 - tilt * 0.28) * persp - wz * persp;
  return { sx, sy, sc: persp };
}

// Draw a proper curved tapered tactical war-map arrow with a sharp triangular arrowhead!
function drawTacticalArrow(
  ctx: CanvasRenderingContext2D,
  pts: [number, number][],
  progress: number,
  color: string,
  outline: string,
  width: number,
  proj: (x: number, y: number, z?: number) => { sx: number; sy: number; sc: number },
  opacity: number = 0.92
) {
  if (progress <= 0.03 || opacity <= 0.01) return;
  // Sample smooth quadratic/polyline curve
  const samples = 36;
  const sampled: { sx: number; sy: number; sc: number }[] = [];
  for (let i = 0; i <= samples; i++) {
    const t = (i / samples) * progress;
    const fIdx = t * (pts.length - 1);
    const i0 = Math.min(pts.length - 2, Math.floor(fIdx));
    const lt = fIdx - i0;
    const wx = pts[i0][0] + (pts[i0 + 1][0] - pts[i0][0]) * lt;
    const wy = pts[i0][1] + (pts[i0 + 1][1] - pts[i0][1]) * lt;
    sampled.push(proj(wx, wy, 3));
  }
  if (sampled.length < 3) return;

  ctx.save();
  ctx.globalAlpha = opacity;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  // Dark outline pass
  ctx.beginPath();
  ctx.moveTo(sampled[0].sx, sampled[0].sy);
  for (let i = 1; i < sampled.length; i++) ctx.lineTo(sampled[i].sx, sampled[i].sy);
  ctx.strokeStyle = outline;
  ctx.lineWidth = width + 6;
  ctx.stroke();

  // Inner bright shaft pass
  ctx.beginPath();
  ctx.moveTo(sampled[0].sx, sampled[0].sy);
  for (let i = 1; i < sampled.length; i++) ctx.lineTo(sampled[i].sx, sampled[i].sy);
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.stroke();

  // Sharp triangular arrowhead aligned to tangent at tip!
  const tip = sampled[sampled.length - 1];
  const prev = sampled[Math.max(0, sampled.length - 4)];
  const ang = Math.atan2(tip.sy - prev.sy, tip.sx - prev.sx);
  const headLen = Math.max(22, width * 2.1) * tip.sc;
  const headW = Math.max(15, width * 1.35) * tip.sc;

  ctx.save();
  ctx.translate(tip.sx, tip.sy);
  ctx.rotate(ang);
  ctx.beginPath();
  ctx.moveTo(headLen * 0.55, 0);
  ctx.lineTo(-headLen * 0.55, -headW);
  ctx.lineTo(-headLen * 0.25, 0);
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

// Draw individual miniature animated soldier / horseman / wagon / king!
function drawUnit(
  ctx: CanvasRenderingContext2D,
  u: Soldier,
  sx: number,
  sy: number,
  sc: number,
  f: number,
  moving: number,
  facing: number, // -1 left, +1 right
  fallen: boolean
) {
  ctx.save();
  ctx.translate(sx, sy);
  ctx.scale(sc, sc);

  if (fallen) {
    // Fallen unit on ground
    ctx.globalAlpha = 0.65;
    ctx.fillStyle = "rgba(20,14,10,0.35)";
    ctx.beginPath();
    ctx.ellipse(0, 2, 12, 5, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#221811";
    ctx.lineWidth = 2;
    ctx.fillStyle = u.side === "ottoman" ? "#146B48" : "#A62626";
    ctx.beginPath();
    ctx.ellipse(0, -1, 10, 4.5, 0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
    return;
  }

  const bob = moving > 0.05 ? Math.abs(Math.sin(f * 0.42 + u.phase)) * 4.5 * moving : Math.sin(f * 0.09 + u.phase) * 0.7;
  const stride = moving > 0.05 ? Math.sin(f * 0.42 + u.phase) * 5 * moving : 0;

  // Ground shadow
  ctx.fillStyle = "rgba(25, 18, 12, 0.34)";
  ctx.beginPath();
  ctx.ellipse(0, 3, u.kind === "wagon" ? 22 : u.kind === "cavalry" || u.kind === "king" ? 13 : 7, u.kind === "wagon" ? 8 : 4.5, 0, 0, Math.PI * 2);
  ctx.fill();

  if (u.kind === "wagon") {
    // Detailed Hussite/Hunyadi Wooden War Wagon (Wagenburg)
    ctx.fillStyle = "#7D522D";
    ctx.strokeStyle = "#221811";
    ctx.lineWidth = 2.2;
    ctx.fillRect(-18, -16 - bob * 0.3, 36, 15);
    ctx.strokeRect(-18, -16 - bob * 0.3, 36, 15);
    // Curved canvas cover
    ctx.fillStyle = "#EAE0C8";
    ctx.beginPath();
    ctx.ellipse(0, -16 - bob * 0.3, 18, 9, 0, Math.PI, 0);
    ctx.fill();
    ctx.stroke();
    // Wooden spoked wheels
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

  if (u.kind === "cavalry" || u.kind === "king") {
    const isKing = u.kind === "king";
    const scaleK = isKing ? 1.45 : 1.0;
    ctx.scale(scaleK, scaleK);

    // Horse legs (animated gallop!)
    ctx.strokeStyle = "#2B1C12";
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.moveTo(-6, -4 - bob);
    ctx.lineTo(-9 - stride, 3);
    ctx.moveTo(6, -4 - bob);
    ctx.lineTo(9 + stride, 3);
    ctx.stroke();

    // Horse body & neck
    ctx.fillStyle = isKing ? "#F2ECE0" : u.side === "ottoman" ? "#7C5233" : "#5A3D2B";
    ctx.strokeStyle = "#1E140E";
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.ellipse(0, -8 - bob, 11, 5.5, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // Horse head
    ctx.beginPath();
    ctx.ellipse(10, -15 - bob, 4.5, 3, -0.45, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Rider torso (Ottoman emerald-gold vs Crusader crimson-steel)
    ctx.fillStyle = isKing ? "#C91E1E" : u.side === "ottoman" ? "#146B48" : "#A62626";
    ctx.beginPath();
    ctx.roundRect(-4.5, -22 - bob, 9, 12, 3);
    ctx.fill();
    ctx.stroke();

    // Rider helmet / turban / King's golden crown
    if (isKing) {
      ctx.fillStyle = "#FFD670";
      ctx.beginPath();
      ctx.arc(0, -26 - bob, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      // Royal crimson plume + golden lance
      ctx.strokeStyle = "#FFD670";
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(2, -18 - bob);
      ctx.lineTo(20, -34 - bob);
      ctx.stroke();
    } else if (u.side === "ottoman") {
      // Sipahi turban + curved saber
      ctx.fillStyle = "#F7EBD0";
      ctx.beginPath();
      ctx.arc(0, -26 - bob, 4.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.strokeStyle = "#E5B449";
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(4, -18 - bob);
      ctx.quadraticCurveTo(12, -25 - bob, 10, -32 - bob);
      ctx.stroke();
    } else {
      // Crusader steel helm + lance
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
    // Elite Janissary Infantry (or Veteran Champion Coja Hizir!)
    const isChamp = u.kind === "champion";
    const k = isChamp ? 1.45 : 1.0;
    ctx.scale(k, k);

    // Coat & legs
    ctx.fillStyle = isChamp ? "#0F5438" : "#167A52";
    ctx.strokeStyle = "#1B140E";
    ctx.lineWidth = 1.7;
    ctx.beginPath();
    ctx.roundRect(-4.5, -16 - bob, 9, 14, 2.5);
    ctx.fill();
    ctx.stroke();

    // Tall iconic white Janissary bork hat with gold trim!
    ctx.fillStyle = "#FAF2DF";
    ctx.beginPath();
    ctx.moveTo(-3.5, -19 - bob);
    ctx.lineTo(-2.5, -28 - bob);
    ctx.lineTo(3.5, -26 - bob);
    ctx.lineTo(3.5, -19 - bob);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Long gleaming pike / halberd angled outward
    ctx.strokeStyle = isChamp ? "#FFD670" : "#D6DFE6";
    ctx.lineWidth = isChamp ? 2.4 : 1.6;
    ctx.beginPath();
    ctx.moveTo(2, -12 - bob);
    ctx.lineTo(14, -29 - bob);
    ctx.stroke();
  }

  ctx.restore();
}

// Draw fluttering war banner over each army division
function drawBanner(
  ctx: CanvasRenderingContext2D,
  sx: number,
  sy: number,
  sc: number,
  f: number,
  side: "ottoman" | "crusader",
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
  // Pole
  ctx.strokeStyle = "#3A2718";
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(0, -56);
  ctx.stroke();

  // Fluttering cloth flag
  ctx.fillStyle = side === "ottoman" ? "#146B48" : "#A62626";
  ctx.strokeStyle = "#FFD670";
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

  // Crescent or Cross emblem on flag
  if (side === "ottoman") {
    ctx.fillStyle = "#FFD670";
    ctx.beginPath();
    ctx.arc(17, -45 + wave * 0.3, 5.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#146B48";
    ctx.beginPath();
    ctx.arc(19.5, -45 + wave * 0.3, 4.4, 0, Math.PI * 2);
    ctx.fill();
  } else {
    ctx.strokeStyle = "#FAF2DF";
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(16, -51 + wave * 0.3);
    ctx.lineTo(16, -39 + wave * 0.3);
    ctx.moveTo(10, -45 + wave * 0.3);
    ctx.lineTo(22, -45 + wave * 0.3);
    ctx.stroke();
  }

  // Compact crisp floating tactical tag above the waving banner (NOT a giant placard!)
  ctx.font = "bold 15px Arial, sans-serif";
  const tw = Math.max(ctx.measureText(label).width, ctx.measureText(sub).width) + 22;
  ctx.fillStyle = "rgba(18, 20, 26, 0.86)";
  ctx.strokeStyle = side === "ottoman" ? "#E5B449" : "#F0D8B8";
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.roundRect(-tw / 2, -96, tw, 34, 6);
  ctx.fill();
  ctx.stroke();

  ctx.textAlign = "center";
  ctx.fillStyle = "#FAF2DF";
  ctx.font = "bold 13px Arial, sans-serif";
  ctx.fillText(label, 0, -81);
  ctx.fillStyle = "#FFD670";
  ctx.font = "bold 11px Arial, sans-serif";
  ctx.fillText(sub, 0, -68);

  ctx.restore();
}

export const Battlefield3D: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  // 4 Distinct Historical Battle Phases synced cleanly to Beat 5 narration (21.7s = 653 frames!)
  // Phase 1 (0..175): Hunyadi & Right Flank attack, clash, conquer ground, and ROUT both Ottoman wings off-screen!
  // Phase 2 (175..320): 3D camera zooms in as King Wladyslaw charges straight into the Janissary Square!
  // Phase 3 (320..395): Janissary pincers snap shut; Coja Hizir unhorses & kills King Wladyslaw!
  // Phase 4 (395..555): Ottomans counter-attack; Crusader flanks break and flee OFF the bottom of the battlefield!
  const pAttackFlanks = easeIO(prog(f, 8, 125));
  const pClashFlanks = prog(f, 55, 165);
  const pOttoRout = easeIO(prog(f, 92, 230));        // Ottoman wings physically flee OFF top-left / top-right!
  const pKingCharge = easeIO(prog(f, 175, 310));     // King charges straight into the Janissary square!
  const pEncircle = easeOut(prog(f, 308, 375));      // Janissaries close pincers + unhorse King!
  const pCrusRout = easeIO(prog(f, 385, 535));       // Entire Crusader army shatters & leaves battlefield south!

  // Smooth 3D Camera Pan + Zoom + Isometric Tilt
  const camX = interpolate(f, [0, 170, 325, 480], [0, 0, 0, 0], { extrapolateRight: "clamp" });
  const camY = interpolate(f, [0, 170, 325, 480], [35, -15, -85, 20], { extrapolateRight: "clamp" });
  const camZoom = interpolate(f, [0, 170, 325, 480, dur], [1.0, 1.04, 1.32, 1.06, 1.02], { extrapolateRight: "clamp" });
  const tilt = interpolate(f, [0, 325, 480], [0.48, 0.56, 0.46], { extrapolateRight: "clamp" });

  useLayoutEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;

    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    // 1. Rich Textured Parchment Terrain Background
    const bgG = ctx.createLinearGradient(0, 0, 0, 1080);
    bgG.addColorStop(0, "#C7A873");
    bgG.addColorStop(0.5, "#DEC89E");
    bgG.addColorStop(1, "#CBB182");
    ctx.fillStyle = bgG;
    ctx.fillRect(0, 0, 1920, 1080);

    // 2. 3D-Projected Terrain Features (Franga Plateau hills, Black Sea east, Lake Varna south-west)
    const drawPoly3D = (pts: [number, number][], fill: string, stroke?: string, lw = 3) => {
      ctx.beginPath();
      pts.forEach(([x, y], idx) => {
        const p = proj(x, y, 0);
        if (idx === 0) ctx.moveTo(p.sx, p.sy);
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

    // Franga Plateau northern hills
    drawPoly3D([[-1300, -700], [1300, -700], [1300, -295], [520, -255], [0, -280], [-560, -245], [-1300, -285]], "#BD9E69", "#7C603D", 3);
    drawPoly3D([[-1300, -700], [1300, -700], [1300, -385], [400, -355], [-400, -370], [-1300, -395]], "#AC8B57");

    // Black Sea coast on the right
    drawPoly3D([[760, -700], [1400, -700], [1400, 750], [720, 750], [790, 140], [735, -240]], "#224252", "#221811", 4);

    // Lake Varna marshes bottom-left
    drawPoly3D([[-1300, 325], [-520, 335], [-140, 400], [220, 480], [360, 750], [-1300, 750]], "#284B58", "#221811", 4);

    // Subtle territory control shading (shows Crusaders conquering flanks early, then Ottomans taking the field!)
    const leftConq = clamp01(pOttoRout * 1.2) * (1 - pCrusRout);
    if (leftConq > 0.02) {
      drawPoly3D([[-640, -220], [-250, -220], [-250, 120], [-640, 120]], `rgba(166,38,38,${0.14 * leftConq})`);
      drawPoly3D([[250, -220], [640, -220], [640, 120], [250, 120]], `rgba(166,38,38,${0.14 * leftConq})`);
    }
    if (pCrusRout > 0.05) {
      drawPoly3D([[-700, -240], [700, -240], [700, 340], [-700, 340]], `rgba(20,107,72,${0.16 * pCrusRout})`);
    }

    // Terrain labels projected onto ground
    const drawMapLabel = (txt: string, wx: number, wy: number, color: string, size = 24) => {
      const p = proj(wx, wy, 0);
      ctx.save();
      ctx.fillStyle = color;
      ctx.font = `italic bold ${Math.round(size * p.sc)}px Georgia, serif`;
      ctx.textAlign = "center";
      ctx.fillText(txt, p.sx, p.sy);
      ctx.restore();
    };
    drawMapLabel("FRANGA PLATEAU", -520, -345, "#5A4226", 24);
    drawMapLabel("BLACK SEA", 910, 40, "#8AB6C9", 28);
    drawMapLabel("LAKE VARNA MARSHES", -480, 435, "#8AB6C9", 24);

    // 3. Fortified Janissary Earth Trench & 3D Wooden Palisade Stakes at Center (0, -95)
    const jc = [0, -95];
    drawPoly3D(
      [
        [jc[0] - 165, jc[1] - 102],
        [jc[0] + 165, jc[1] - 102],
        [jc[0] + 165, jc[1] + 102],
        [jc[0] - 165, jc[1] + 102],
      ],
      "rgba(20, 107, 72, 0.22)",
      "#146B48",
      4
    );
    // Draw 3D angled wooden palisade stakes around the Janissary perimeter
    for (let sx = -155; sx <= 155; sx += 24) {
      for (const sy of [-98, 98]) {
        const b = proj(jc[0] + sx, jc[1] + sy, 0);
        const t = proj(jc[0] + sx, jc[1] + sy + (sy > 0 ? 12 : -12), 18);
        ctx.strokeStyle = "#4A311B";
        ctx.lineWidth = 3.2 * b.sc;
        ctx.beginPath();
        ctx.moveTo(b.sx, b.sy);
        ctx.lineTo(t.sx, t.sy);
        ctx.stroke();
      }
    }

    // Sultan Murad II's Golden Royal Pavilion & Torn Treaty Spear in the center of the Janissary square!
    const tentP = proj(0, -118, 0);
    ctx.save();
    ctx.translate(tentP.sx, tentP.sy);
    ctx.scale(tentP.sc, tentP.sc);
    ctx.fillStyle = "#146B48";
    ctx.strokeStyle = "#FFD670";
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(-28, 0);
    ctx.lineTo(0, -34);
    ctx.lineTo(28, 0);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // Spear with torn parchment fluttering beside tent!
    ctx.strokeStyle = "#3A2718";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(34, 4);
    ctx.lineTo(34, -46);
    ctx.stroke();
    ctx.fillStyle = "#F2E2BD";
    ctx.fillRect(34, -42, 16, 12);
    ctx.restore();

    // 4. PROPER CURVED TAPERED TACTICAL BATTLE ARROWS ON THE 3D GROUND!
    // Phase 1: Crusader flank attack arrows sweeping into Ottoman wings
    const flankArrowOp = (1 - pCrusRout * 1.4);
    if (flankArrowOp > 0.02) {
      drawTacticalArrow(ctx, [[-430, 175], [-470, 50], [-455, -85]], pAttackFlanks, "#D43838", "#3D0E0E", 11, proj, flankArrowOp * 0.9);
      drawTacticalArrow(ctx, [[430, 175], [475, 50], [455, -85]], pAttackFlanks, "#D43838", "#3D0E0E", 11, proj, flankArrowOp * 0.9);
    }
    // Ottoman wings fleeing off-map retreat arrows!
    if (pOttoRout > 0.05 && pCrusRout < 0.5) {
      const rOp = (1 - pCrusRout * 2) * 0.72;
      drawTacticalArrow(ctx, [[-470, -135], [-660, -250], [-900, -340]], pOttoRout, "#229667", "#0D3B28", 8, proj, rOp);
      drawTacticalArrow(ctx, [[470, -135], [640, -245], [840, -340]], pOttoRout, "#229667", "#0D3B28", 8, proj, rOp);
    }
    // Phase 2: King Wladyslaw's bold fatal royal charge arrow straight into Janissary Square!
    if (pKingCharge > 0.02) {
      drawTacticalArrow(ctx, [[0, 225], [0, 85], [0, -72]], pKingCharge, "#FF3B3B", "#4A0A0A", 13, proj, 0.95 * (1 - pCrusRout * 0.6));
    }
    // Phase 3: Snapping Emerald-Gold Janissary Encirclement Pincer Arrows around the King!
    if (pEncircle > 0.03) {
      drawTacticalArrow(ctx, [[-145, -130], [-135, -30], [-36, -65]], pEncircle, "#FFD670", "#0E4730", 9, proj, 0.95);
      drawTacticalArrow(ctx, [[145, -130], [135, -30], [36, -65]], pEncircle, "#FFD670", "#0E4730", 9, proj, 0.95);
    }
    // Phase 4: Ottoman Counter-Attack & Crusader Rout arrows leaving the battlefield south!
    if (pCrusRout > 0.05) {
      drawTacticalArrow(ctx, [[-110, -20], [-280, 120], [-420, 320]], pCrusRout, "#1F9E6B", "#0D3B28", 11, proj, 0.9);
      drawTacticalArrow(ctx, [[110, -20], [280, 120], [420, 320]], pCrusRout, "#1F9E6B", "#0D3B28", 11, proj, 0.9);
    }

    // 5. Compute Dynamic World Position for ALL 178 Miniature Soldiers!
    //    (Moving, conquering territory, clashing, falling, and fleeing completely OFF the battlefield!)
    const rendered: { u: Soldier; wx: number; wy: number; moving: number; facing: number; fallen: boolean }[] = [];

    for (const u of ARMIES) {
      let wx = 0, wy = 0, moving = 0, facing = 1, fallen = false;

      if (u.group === "otto_left") {
        // Starts (-435, -110), gets hit by Hunyadi, breaks formation & flees OFF top-left (-1150, -480)!
        const rout = clamp01(pOttoRout * u.speedMul);
        const scatter = rout * 115 * u.scatterDist;
        wx = -435 + u.ox - rout * 720 + Math.cos(u.scatterAng) * scatter;
        wy = -110 + u.oy + pAttackFlanks * 22 - rout * 360 + Math.sin(u.scatterAng) * scatter * 0.6;
        moving = rout > 0.02 ? 1.0 : pAttackFlanks > 0.2 ? 0.5 : 0.1;
        facing = rout > 0.05 ? -1 : 1;
        fallen = pClashFlanks > u.fallAt && u.id % 4 === 0;
      } else if (u.group === "otto_right") {
        // Starts (435, -110), shattered & flees OFF top-right (+1120, -450)!
        const rout = clamp01(pOttoRout * u.speedMul);
        const scatter = rout * 115 * u.scatterDist;
        wx = 435 + u.ox + rout * 700 + Math.cos(u.scatterAng) * scatter;
        wy = -110 + u.oy + pAttackFlanks * 22 - rout * 340 + Math.sin(u.scatterAng) * scatter * 0.6;
        moving = rout > 0.02 ? 1.0 : pAttackFlanks > 0.2 ? 0.5 : 0.1;
        facing = rout > 0.05 ? 1 : -1;
        fallen = pClashFlanks > u.fallAt && u.id % 4 === 0;
      } else if (u.group === "janissary") {
        // Holds rock-solid at (0, -95); during pEncircle, tightens inward slightly to swallow the King!
        const pinch = pEncircle * (1 - pCrusRout * 0.4) * 0.18;
        const advance = pCrusRout * 95;
        wx = u.ox * (1 - pinch);
        wy = -95 + u.oy * (1 - pinch) + advance;
        moving = pEncircle > 0.05 && pEncircle < 0.95 ? 0.6 : pCrusRout > 0.05 ? 0.8 : 0.05;
        facing = u.ox >= 0 ? -1 : 1;
      } else if (u.group === "coja_hero") {
        // Veteran Janissary Coja Hizir lunges straight at King Wladyslaw at (0, -72)!
        wx = 42 - pEncircle * 32;
        wy = -72 + (1 - pEncircle) * 18;
        moving = pEncircle > 0.05 && pEncircle < 0.9 ? 1.0 : 0.1;
        facing = -1;
      } else if (u.group === "crus_left") {
        // Hunyadi's knights surge up from (-430, 175) -> conquer (-455, -80) -> then break & flee OFF bottom (-660, 740)!
        const flee = clamp01(pCrusRout * u.speedMul);
        const scatter = flee * 130 * u.scatterDist;
        wx = -430 + u.ox - pAttackFlanks * 30 - flee * 240 + Math.cos(u.scatterAng) * scatter;
        wy = 175 + u.oy - pAttackFlanks * 245 + flee * 780 + Math.sin(u.scatterAng) * scatter * 0.5;
        moving = pAttackFlanks > 0.02 && pAttackFlanks < 0.98 ? 1.0 : flee > 0.02 ? 1.0 : 0.15;
        facing = flee > 0.05 ? -1 : 1;
        fallen = pCrusRout > u.fallAt * 0.7 && u.id % 5 === 0;
      } else if (u.group === "crus_right") {
        // Right flank & wagons surge up from (430, 175) -> conquer (455, -75) -> then collapse & flee OFF bottom (640, 740)!
        const flee = u.kind === "wagon" ? clamp01(pCrusRout * 0.25) : clamp01(pCrusRout * u.speedMul);
        const scatter = flee * 120 * u.scatterDist;
        wx = 430 + u.ox + pAttackFlanks * 25 + flee * 220 + Math.cos(u.scatterAng) * scatter;
        wy = 175 + u.oy - pAttackFlanks * (u.kind === "wagon" ? 130 : 240) + flee * 760;
        moving = pAttackFlanks > 0.02 && pAttackFlanks < 0.98 ? 1.0 : flee > 0.02 ? 1.0 : 0.1;
        facing = flee > 0.05 ? 1 : -1;
        fallen = u.kind !== "wagon" && pCrusRout > u.fallAt * 0.7 && u.id % 5 === 0;
      } else if (u.group === "king_guard") {
        // Royal Polish knights charge straight up from (0, 220) into Janissary square (0, -68), get shattered!
        const flee = clamp01(pCrusRout * u.speedMul);
        wx = u.ox * (1 - pKingCharge * 0.22) + (u.ox >= 0 ? 1 : -1) * flee * 260;
        wy = 220 + u.oy - pKingCharge * 270 + flee * 680;
        moving = pKingCharge > 0.02 && pKingCharge < 0.98 ? 1.0 : flee > 0.02 ? 1.0 : 0.1;
        facing = u.ox >= 0 ? 1 : -1;
        fallen = pEncircle > u.fallAt && u.id % 2 === 0;
      } else if (u.group === "king_hero") {
        // King Wladyslaw III charges straight into (0, -78), gets unhorsed & killed at pEncircle > 0.45!
        wx = 0;
        wy = 185 - pKingCharge * 263;
        moving = pKingCharge > 0.02 && pKingCharge < 0.98 ? 1.0 : 0.0;
        facing = 1;
        fallen = pEncircle > 0.48;
      }

      rendered.push({ u, wx, wy, moving, facing, fallen });
    }

    // 6. Depth-Sort ALL 178 Units Back-to-Front by World Y (so foreground troops overlap background naturally!)
    rendered.sort((a, b) => a.wy - b.wy);

    // Subtle battlefield dust clouds under charging/clashing armies
    const drawDust = (wx: number, wy: number, rad: number, alpha: number) => {
      if (alpha <= 0.01) return;
      const p = proj(wx, wy, 4);
      const g = ctx.createRadialGradient(p.sx, p.sy, 2, p.sx, p.sy, rad * p.sc);
      g.addColorStop(0, `rgba(218, 188, 140, ${alpha})`);
      g.addColorStop(1, "rgba(218, 188, 140, 0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(p.sx, p.sy, rad * p.sc, 0, Math.PI * 2);
      ctx.fill();
    };
    if (pClashFlanks > 0 && pClashFlanks < 1) {
      const da = Math.sin(pClashFlanks * Math.PI) * 0.55;
      drawDust(-455, -80, 125, da);
      drawDust(455, -80, 125, da);
    }
    if (pKingCharge > 0.35 && pCrusRout < 0.7) {
      drawDust(0, -68, 110, 0.45 * (1 - pCrusRout));
    }

    for (const item of rendered) {
      const p = proj(item.wx, item.wy, 0);
      if (p.sx < -80 || p.sx > 2000 || p.sy < -80 || p.sy > 1160) continue;
      drawUnit(ctx, item.u, p.sx, p.sy, p.sc, f, item.moving, item.facing, item.fallen);
    }

    // 7. 3D Arcing Janissary Arrow Volleys flying over the charging Royal Guard!
    if (pKingCharge > 0.15 && pEncircle < 0.85) {
      ctx.save();
      ctx.strokeStyle = "#3A2616";
      ctx.lineWidth = 2.2;
      for (let a = 0; a < 18; a++) {
        const cyc = ((f * 0.055 + a * 0.19) % 1);
        const ax0 = -95 + (a % 6) * 38;
        const ay0 = -105;
        const ax1 = -40 + ((a * 37) % 80);
        const ay1 = 160 - pKingCharge * 220;
        const wx = ax0 + (ax1 - ax0) * cyc;
        const wy = ay0 + (ay1 - ay0) * cyc;
        const wz = Math.sin(cyc * Math.PI) * 110;
        const p1 = proj(wx, wy, wz);
        const p0 = proj(wx - (ax1 - ax0) * 0.06, wy - (ay1 - ay0) * 0.06, Math.sin(Math.max(0, cyc - 0.06) * Math.PI) * 110);
        ctx.beginPath();
        ctx.moveTo(p0.sx, p0.sy);
        ctx.lineTo(p1.sx, p1.sy);
        ctx.stroke();
      }
      ctx.restore();
    }

    // 8. Steel Clash Sparks & King Fall Shockwave Ring!
    const drawSparks = (wx: number, wy: number, phase: number) => {
      if (phase <= 0.02 || phase >= 0.98) return;
      const p = proj(wx, wy, 14);
      ctx.save();
      ctx.translate(p.sx, p.sy);
      ctx.strokeStyle = "#FFE27A";
      ctx.lineWidth = 3 * p.sc;
      ctx.globalAlpha = Math.sin(phase * Math.PI);
      for (let k = 0; k < 8; k++) {
        const ang = (k / 8) * Math.PI * 2 + f * 0.12;
        const r0 = 8 * p.sc;
        const r1 = (24 + Math.sin(f * 0.5 + k) * 10) * p.sc;
        ctx.beginPath();
        ctx.moveTo(Math.cos(ang) * r0, Math.sin(ang) * r0);
        ctx.lineTo(Math.cos(ang) * r1, Math.sin(ang) * r1);
        ctx.stroke();
      }
      ctx.restore();
    };
    drawSparks(-455, -80, pClashFlanks);
    drawSparks(455, -80, pClashFlanks);

    if (pEncircle > 0.35) {
      const kP = proj(0, -78, 12);
      const rp = clamp01((pEncircle - 0.35) / 0.65);
      ctx.save();
      ctx.strokeStyle = "#FF3B3B";
      ctx.lineWidth = 7 * (1 - rp * 0.65);
      ctx.globalAlpha = 1 - rp * 0.85;
      ctx.beginPath();
      ctx.arc(kP.sx, kP.sy, (18 + rp * 115) * kP.sc, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // 9. Fluttering Division Banners Tracking Each Army Live!
    const pOttoL = proj(-435 - pOttoRout * 650, -110 - pOttoRout * 310, 22);
    const pOttoR = proj(435 + pOttoRout * 650, -110 - pOttoRout * 295, 22);
    const pJan = proj(0, -135 + pCrusRout * 75, 28);
    const pCrusL = proj(-430 - pAttackFlanks * 30 - pCrusRout * 220, 175 - pAttackFlanks * 245 + pCrusRout * 680, 22);
    const pCrusR = proj(430 + pAttackFlanks * 25 + pCrusRout * 200, 175 - pAttackFlanks * 240 + pCrusRout * 660, 22);
    const pKingB = proj(0, 185 - pKingCharge * 263, 30);

    drawBanner(ctx, pOttoL.sx, pOttoL.sy, pOttoL.sc, f, "ottoman", "ANATOLIAN SIPAHIS", pOttoRout > 0.25 ? "ROUTED!" : "LEFT WING", 1 - pOttoRout * 0.85);
    drawBanner(ctx, pOttoR.sx, pOttoR.sy, pOttoR.sc, f, "ottoman", "RUMELIAN SIPAHIS", pOttoRout > 0.25 ? "ROUTED!" : "RIGHT WING", 1 - pOttoRout * 0.85);
    drawBanner(ctx, pJan.sx, pJan.sy, pJan.sc, f, "ottoman", "JANISSARY SQUARE", pCrusRout > 0.15 ? "VICTORIOUS" : "MURAD II · CENTER", 1);
    drawBanner(ctx, pCrusL.sx, pCrusL.sy, pCrusL.sc, f, "crusader", "HUNYADI'S KNIGHTS", pCrusRout > 0.15 ? "FLEEING" : pOttoRout > 0.35 ? "FLANK CONQUERED" : "CHARGING", 1 - pCrusRout * 0.75);
    drawBanner(ctx, pCrusR.sx, pCrusR.sy, pCrusR.sc, f, "crusader", "CRUSADER RIGHT", pCrusRout > 0.15 ? "COLLAPSING" : "WAGON FORT", 1 - pCrusRout * 0.75);
    drawBanner(ctx, pKingB.sx, pKingB.sy, pKingB.sc, f, "crusader", "KING WŁADYSŁAW", pEncircle > 0.48 ? "UNHORSED · KILLED" : "ROYAL CHARGE", pEncircle > 0.48 ? Math.max(0.35, 1 - pCrusRout * 0.8) : 1);
  }, [f, dur, camX, camY, camZoom, tilt, pAttackFlanks, pClashFlanks, pOttoRout, pKingCharge, pEncircle, pCrusRout]);

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />
    </AbsoluteFill>
  );
};
