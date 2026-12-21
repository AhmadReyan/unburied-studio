import React, { useLayoutEffect, useRef } from "react";
import { AbsoluteFill, interpolate, spring, useVideoConfig } from "remotion";
import {
  CREAM,
  CRUSADER,
  CRUSADER_LIGHT,
  GOLD,
  GOLD_BRIGHT,
  INK,
  OTTOMAN,
  OTTOMAN_LIGHT,
  clamp01,
  drawArmyColumn,
  drawBalkansMap3D,
  drawBanner,
  drawFortress,
  drawMiniSoldier,
  drawTacticalArrow,
  easeIO,
  easeOut,
  mulberry32,
  prog,
  project3D,
  samplePath,
} from "./primitives";
import { CornerBadge } from "./Chapters1to4";

// =========================================================================
// CHAPTER 5: THE TRAP AT VARNA (Terrain Ring Sweep + Full 3D Army Deployment + Ratio Strip)
// =========================================================================
export const Chapter5TrapAtVarna: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const { fps } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const p = f / Math.max(1, dur);

  // Smooth sweeping 3D camera inspecting the 4 walls of the trap -> both armies -> Hunyadi's battle plan
  const camX = interpolate(p, [0, 0.25, 0.45, 0.65, 0.85, 1], [120, -140, 0, 0, 0, 0]);
  const camY = interpolate(p, [0, 0.25, 0.45, 0.65, 0.85, 1], [50, 120, 110, -75, 15, 25]);
  const camZoom = interpolate(p, [0, 0.25, 0.48, 0.68, 0.86, 1], [0.96, 1.06, 1.14, 1.16, 1.02, 1.04]);
  const tilt = interpolate(p, [0, 0.5, 1], [0.46, 0.52, 0.48]);

  const pDeploy = easeOut(prog(p, 0.22, 0.48));
  const pPlan = easeIO(prog(p, 0.80, 0.96));

  useLayoutEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    const bgG = ctx.createLinearGradient(0, 0, 0, 1080);
    bgG.addColorStop(0, "#C7A873");
    bgG.addColorStop(0.5, "#DEC89E");
    bgG.addColorStop(1, "#CBB182");
    ctx.fillStyle = bgG;
    ctx.fillRect(0, 0, 1920, 1080);

    const drawPoly = (pts: [number, number][], fill: string, stroke?: string, lw = 3) => {
      ctx.beginPath();
      pts.forEach(([x, y], i) => {
        const pt = proj(x, y, 0);
        if (i === 0) ctx.moveTo(pt.sx, pt.sy);
        else ctx.lineTo(pt.sx, pt.sy);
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

    // Terrain walls of the trap
    const hlSea = Math.sin(prog(p, 0.04, 0.14) * Math.PI);
    const hlMarsh = Math.sin(prog(p, 0.11, 0.21) * Math.PI);
    const hlHill = Math.sin(prog(p, 0.17, 0.27) * Math.PI);
    const hlCres = Math.sin(prog(p, 0.23, 0.35) * Math.PI);

    drawPoly([[-1300, -700], [1300, -700], [1300, -295], [520, -255], [0, -280], [-560, -245], [-1300, -285]], hlHill > 0.1 ? "#C99A5B" : "#BD9E69", hlHill > 0.1 ? GOLD_BRIGHT : "#7C603D", hlHill > 0.1 ? 6 : 3);
    drawPoly([[750, -700], [1400, -700], [1400, 750], [720, 750], [790, 140], [735, -240]], hlSea > 0.1 ? "#2A586E" : "#224252", hlSea > 0.1 ? GOLD_BRIGHT : INK, hlSea > 0.1 ? 6 : 4);
    drawPoly([[-1300, 325], [-520, 335], [-140, 400], [220, 480], [360, 750], [-1300, 750]], hlMarsh > 0.1 ? "#306072" : "#284B58", hlMarsh > 0.1 ? GOLD_BRIGHT : INK, hlMarsh > 0.1 ? 6 : 4);

    // Murad's crescent containment arc highlight
    if (hlCres > 0.05) {
      ctx.save();
      ctx.strokeStyle = `rgba(255, 214, 112, ${hlCres * 0.9})`;
      ctx.lineWidth = 8;
      ctx.setLineDash([16, 10]);
      ctx.beginPath();
      const arc: [number, number][] = [[-560, -80], [-320, -195], [0, -225], [320, -195], [560, -80]];
      arc.forEach(([x, y], i) => {
        const pt = proj(x, y, 4);
        if (i === 0) ctx.moveTo(pt.sx, pt.sy);
        else ctx.lineTo(pt.sx, pt.sy);
      });
      ctx.stroke();
      ctx.restore();
    }

    // Terrain labels
    const lbl = (txt: string, wx: number, wy: number, col: string, sz = 24) => {
      const pt = proj(wx, wy, 0);
      ctx.save();
      ctx.fillStyle = col;
      ctx.font = `italic bold ${Math.round(sz * pt.sc)}px Georgia, serif`;
      ctx.textAlign = "center";
      ctx.fillText(txt, pt.sx, pt.sy);
      ctx.restore();
    };
    lbl("FRANGA PLATEAU (STEEP SLOPES)", -420, -335, hlHill > 0.1 ? GOLD_BRIGHT : "#5A4226", 24);
    lbl("BLACK SEA (NO RETREAT)", 925, 30, hlSea > 0.1 ? GOLD_BRIGHT : "#8AB6C9", 26);
    lbl("LAKE VARNA MARSHES", -450, 435, hlMarsh > 0.1 ? GOLD_BRIGHT : "#8AB6C9", 24);

    // Fortified Janissary Trench Square + Stakes + Sultan Pavilion + Torn Treaty Spear!
    drawPoly([[-165, -198], [165, -198], [165, 6], [-165, 6]], "rgba(20,107,72,0.24)", OTTOMAN, 4);
    for (let sx = -155; sx <= 155; sx += 24) {
      for (const sy of [-194, 2]) {
        const b = proj(sx, sy, 0);
        const t = proj(sx, sy + (sy > -90 ? 12 : -12), 18);
        ctx.strokeStyle = "#4A311B";
        ctx.lineWidth = 3 * b.sc;
        ctx.beginPath();
        ctx.moveTo(b.sx, b.sy);
        ctx.lineTo(t.sx, t.sy);
        ctx.stroke();
      }
    }

    // Actual Miniature Armies Deploying into Exact Historical Battle Formation!
    const slip = (1 - pDeploy) * 90;
    drawArmyColumn(ctx, -435, -110 - slip, "ottoman", 24, false, 1, pDeploy < 0.95 ? 0.9 : 0.15, f, proj, "KARACA BEY", "ANATOLIAN SIPAHIS", 1);
    drawArmyColumn(ctx, 435, -110 - slip, "ottoman", 24, false, -1, pDeploy < 0.95 ? 0.9 : 0.15, f, proj, "ŞİHABEDDİN PASHA", "RUMELIAN SIPAHIS", 1);
    drawArmyColumn(ctx, 0, -96 - slip * 0.4, "ottoman", 30, false, 1, 0.12, f, proj, "JANISSARY SQUARE", "MURAD II · TRENCH & STAKES", 1);

    drawArmyColumn(ctx, -420, 175 + slip, "crusader", 20, false, 1, pDeploy < 0.95 ? 0.9 : 0.15, f, proj, "JOHN HUNYADI", "HUNGARIAN & WALLACHIAN CAVALRY", 1);
    drawArmyColumn(ctx, 0, 215 + slip, "crusader", 14, false, 1, pDeploy < 0.95 ? 0.8 : 0.12, f, proj, "KING WLADYSLAW III", "500 ROYAL POLISH KNIGHTS", 1);
    drawArmyColumn(ctx, 420, 175 + slip, "crusader", 16, true, -1, pDeploy < 0.95 ? 0.8 : 0.12, f, proj, "WAGENBURG", "BISHOP DOMINIS & WAR WAGONS", 1);

    // Hunyadi's Strict Tactical Plan Overlay (closing 20% of Ch 5):
    // Green-check flank sweeps + red DO NOT CHARGE X over the Janissary Square!
    if (pPlan > 0.04) {
      drawTacticalArrow(ctx, [[-420, 145], [-460, 40], [-440, -65]], pPlan, CRUSADER_LIGHT, "#420D0D", 11, proj, 0.92);
      drawTacticalArrow(ctx, [[420, 145], [460, 40], [440, -65]], pPlan, CRUSADER_LIGHT, "#420D0D", 11, proj, 0.92);

      // Pulsing danger ring + X over Janissary Square ("DO NOT CHARGE!")
      const jp = proj(0, -95, 16);
      ctx.save();
      ctx.globalAlpha = pPlan * (0.75 + 0.25 * Math.sin(f * 0.22));
      ctx.strokeStyle = "#FF3838";
      ctx.lineWidth = 6 * jp.sc;
      ctx.beginPath();
      ctx.ellipse(jp.sx, jp.sy, 175 * jp.sc, 98 * jp.sc, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.font = `900 ${Math.round(22 * jp.sc)}px Arial, sans-serif`;
      ctx.textAlign = "center";
      ctx.fillStyle = "#FF5252";
      ctx.strokeStyle = "#180A0A";
      ctx.lineWidth = 5;
      ctx.strokeText("HUNYADI'S ORDER: DO NOT CHARGE THE SQUARE!", jp.sx, jp.sy + 128 * jp.sc);
      ctx.fillText("HUNYADI'S ORDER: DO NOT CHARGE THE SQUARE!", jp.sx, jp.sy + 128 * jp.sc);
      ctx.restore();
    }
  }, [f, p, camX, camY, camZoom, tilt, pDeploy, pPlan]);

  // Spring-animated Force Comparison Strip (mid-to-late Ch 5)
  const barIn = easeOut(prog(p, 0.56, 0.63)) * (1 - easeOut(prog(p, 0.80, 0.86)));
  const barSp = spring({ frame: Math.max(0, f - Math.round(dur * 0.56)), fps, config: { damping: 14, stiffness: 90 } });

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />

      {barIn > 0.01 && (
        <div
          style={{
            position: "absolute",
            left: 160,
            right: 160,
            bottom: 48,
            opacity: barIn,
            background: "rgba(14, 18, 24, 0.93)",
            border: `2px solid ${GOLD}`,
            borderRadius: 14,
            padding: "20px 36px",
            boxShadow: "0 14px 36px rgba(0,0,0,0.6)",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <span style={{ color: "#FF7B7B", fontFamily: "Arial, sans-serif", fontWeight: 900, fontSize: 25 }}>
              CRUSADERS · ~20,000 MEN
            </span>
            <span style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 20, letterSpacing: 2 }}>
              OUTNUMBERED 2 TO 3 TIMES OVER
            </span>
            <span style={{ color: "#4EE09E", fontFamily: "Arial, sans-serif", fontWeight: 900, fontSize: 25 }}>
              OTTOMANS · 40,000–60,000 MEN
            </span>
          </div>
          <div style={{ display: "flex", height: 28, borderRadius: 8, overflow: "hidden", border: `2px solid ${INK}`, background: "#232730" }}>
            <div style={{ width: `${30 * barSp}%`, background: CRUSADER_LIGHT }} />
            <div style={{ width: `${70 * barSp}%`, background: OTTOMAN_LIGHT }} />
          </div>
        </div>
      )}

      <CornerBadge text="NOVEMBER 9–10, 1444  ·  THE TRAP AT VARNA" f={f} dur={dur} />
    </AbsoluteFill>
  );
};

// =========================================================================
// CHAPTER 6: VICTORY SNATCHED INTO DISASTER (Full 5-Phase 184-Soldier 3D Isometric Battle)
// =========================================================================
interface BattleSoldier {
  id: number;
  group: "otto_left" | "otto_right" | "janissary" | "crus_left" | "crus_right" | "king_guard" | "king_hero" | "coja_hero";
  kind: "cavalry" | "infantry" | "wagon" | "king" | "champion";
  side: "ottoman" | "crusader";
  ox: number;
  oy: number;
  phase: number;
  speedMul: number;
  scatterAng: number;
  scatterDist: number;
  fallAt: number;
}

const BATTLE_ARMIES: BattleSoldier[] = (() => {
  const rng = mulberry32(14441110);
  const units: BattleSoldier[] = [];
  let id = 0;

  const addGrid = (
    group: BattleSoldier["group"],
    kind: BattleSoldier["kind"],
    side: BattleSoldier["side"],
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

  addGrid("otto_left", "cavalry", "ottoman", 7, 4, 29, 24);
  addGrid("otto_right", "cavalry", "ottoman", 7, 4, 29, 24);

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

  addGrid("crus_left", "cavalry", "crusader", 7, 4, 30, 25);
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
})();

export const Chapter6Battle3D: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const p = f / Math.max(1, dur);

  // 6 Exact Historical Battle Phases synced proportionally across Chapter 6 (~120s):
  // 1. 0.00..0.16: Karaca Bey's Anatolians probe & bend Crusader right flank!
  // 2. 0.16..0.34: Hunyadi counterstrokes -> Karaca Bey killed -> Anatolian wing shatters & flees OFF top-left!
  // 3. 0.34..0.50: Hunyadi wheels across -> Sihabeddin's Rumelians shatter & flee OFF top-right!
  // 4. 0.50..0.70: Camera zooms tight on Janissary Square -> King Wladyslaw charges through 3D arrow volleys!
  // 5. 0.70..0.82: Janissary pincers snap shut -> Coja Hizir unhorses & kills King -> head hoisted beside treaty!
  // 6. 0.82..1.00: Ottoman counter-attack bursts outward -> Hunyadi rescue fails -> Crusader army flees OFF bottom!
  const pKaracaPush = easeIO(prog(p, 0.03, 0.16));
  const pHunyadiL = easeIO(prog(p, 0.16, 0.28));
  const pAnatRout = easeIO(prog(p, 0.22, 0.38));
  const pHunyadiR = easeIO(prog(p, 0.32, 0.44));
  const pRumRout = easeIO(prog(p, 0.38, 0.52));
  const pKingCharge = easeIO(prog(p, 0.55, 0.70));
  const pEncircle = easeOut(prog(p, 0.69, 0.80));
  const pCrusRout = easeIO(prog(p, 0.81, 0.97));

  // Dynamic cinematic 3D camera following every turning point!
  const camX = interpolate(p, [0, 0.24, 0.42, 0.65, 0.82, 1], [60, -140, 120, 0, 0, 0]);
  const camY = interpolate(p, [0, 0.24, 0.42, 0.65, 0.82, 1], [20, -25, -25, -92, -30, 35]);
  const camZoom = interpolate(p, [0, 0.24, 0.42, 0.66, 0.79, 0.90, 1], [1.0, 1.12, 1.12, 1.38, 1.42, 1.06, 1.0]);
  const tilt = interpolate(p, [0, 0.65, 0.85, 1], [0.47, 0.57, 0.48, 0.46]);

  useLayoutEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    const bgG = ctx.createLinearGradient(0, 0, 0, 1080);
    bgG.addColorStop(0, "#C7A873");
    bgG.addColorStop(0.5, "#DEC89E");
    bgG.addColorStop(1, "#CBB182");
    ctx.fillStyle = bgG;
    ctx.fillRect(0, 0, 1920, 1080);

    const drawPoly3D = (pts: [number, number][], fill: string, stroke?: string, lw = 3) => {
      ctx.beginPath();
      pts.forEach(([x, y], idx) => {
        const pt = proj(x, y, 0);
        if (idx === 0) ctx.moveTo(pt.sx, pt.sy);
        else ctx.lineTo(pt.sx, pt.sy);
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

    // Terrain
    drawPoly3D([[-1300, -700], [1300, -700], [1300, -295], [520, -255], [0, -280], [-560, -245], [-1300, -285]], "#BD9E69", "#7C603D", 3);
    drawPoly3D([[760, -700], [1400, -700], [1400, 750], [720, 750], [790, 140], [735, -240]], "#224252", INK, 4);
    drawPoly3D([[-1300, 325], [-520, 335], [-140, 400], [220, 480], [360, 750], [-1300, 750]], "#284B58", INK, 4);

    // Dynamic Territory Control Shading (Anatolian wing -> crimson, Rumelian wing -> crimson, then entire field -> Ottoman emerald!)
    const leftC = clamp01(pAnatRout * 1.2) * (1 - pCrusRout);
    const rightC = clamp01(pRumRout * 1.2) * (1 - pCrusRout);
    if (leftC > 0.02) drawPoly3D([[-640, -220], [-240, -220], [-240, 130], [-640, 130]], `rgba(166,38,38,${0.16 * leftC})`);
    if (rightC > 0.02) drawPoly3D([[240, -220], [640, -220], [640, 130], [240, 130]], `rgba(166,38,38,${0.16 * rightC})`);
    if (pCrusRout > 0.05) drawPoly3D([[-720, -240], [720, -240], [720, 350], [-720, 350]], `rgba(20,107,72,${0.18 * pCrusRout})`);

    // Janissary Earth Trench, Wooden Stakes, Sultan Pavilion & Torn Treaty Lance
    const jc = [0, -95];
    drawPoly3D([[jc[0] - 165, jc[1] - 102], [jc[0] + 165, jc[1] - 102], [jc[0] + 165, jc[1] + 102], [jc[0] - 165, jc[1] + 102]], "rgba(20,107,72,0.22)", OTTOMAN, 4);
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

    const tentP = proj(0, -118, 0);
    ctx.save();
    ctx.translate(tentP.sx, tentP.sy);
    ctx.scale(tentP.sc, tentP.sc);
    ctx.fillStyle = OTTOMAN;
    ctx.strokeStyle = GOLD_BRIGHT;
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(-28, 0);
    ctx.lineTo(0, -34);
    ctx.lineTo(28, 0);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.strokeStyle = "#3A2718";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(34, 4);
    ctx.lineTo(34, -46);
    ctx.stroke();
    ctx.fillStyle = "#F2E2BD";
    ctx.fillRect(34, -42, 16, 12);
    ctx.restore();

    // TACTICAL BATTLE ARROWS FOR ALL 6 PHASES!
    // 1. Karaca Bey's initial Ottoman probe downward
    if (pKaracaPush > 0.04 && pAnatRout < 0.5) {
      drawTacticalArrow(ctx, [[-435, -100], [-445, 25], [-435, 115]], pKaracaPush, OTTOMAN_LIGHT, "#0B3826", 10, proj, 0.82 * (1 - pAnatRout * 2));
    }
    // 2. Hunyadi's crushing left counterstroke + Anatolian rout arrow OFF map!
    if (pHunyadiL > 0.03 && pCrusRout < 0.35) {
      drawTacticalArrow(ctx, [[-430, 175], [-470, 45], [-455, -90]], pHunyadiL, CRUSADER_LIGHT, "#3D0E0E", 12, proj, 0.92 * (1 - pCrusRout * 2.5));
    }
    if (pAnatRout > 0.05 && pCrusRout < 0.4) {
      drawTacticalArrow(ctx, [[-470, -135], [-660, -250], [-900, -340]], pAnatRout, OTTOMAN_LIGHT, "#0D3B28", 8, proj, 0.72 * (1 - pCrusRout * 2.2));
    }
    // 3. Hunyadi wheels to smash Rumelian wing + Rumelian rout arrow OFF map!
    if (pHunyadiR > 0.03 && pCrusRout < 0.35) {
      drawTacticalArrow(ctx, [[430, 175], [475, 45], [455, -90]], pHunyadiR, CRUSADER_LIGHT, "#3D0E0E", 12, proj, 0.92 * (1 - pCrusRout * 2.5));
    }
    if (pRumRout > 0.05 && pCrusRout < 0.4) {
      drawTacticalArrow(ctx, [[470, -135], [640, -245], [840, -340]], pRumRout, OTTOMAN_LIGHT, "#0D3B28", 8, proj, 0.72 * (1 - pCrusRout * 2.2));
    }
    // 4. King Wladyslaw's fatal royal charge straight into Janissary square!
    if (pKingCharge > 0.02) {
      drawTacticalArrow(ctx, [[0, 225], [0, 85], [0, -72]], pKingCharge, "#FF3B3B", "#4A0A0A", 14, proj, 0.95 * (1 - pCrusRout * 0.6));
    }
    // 5. Snapping emerald-gold Janissary encirclement pincers!
    if (pEncircle > 0.03) {
      drawTacticalArrow(ctx, [[-145, -130], [-135, -30], [-36, -65]], pEncircle, GOLD_BRIGHT, "#0E4730", 10, proj, 0.96);
      drawTacticalArrow(ctx, [[145, -130], [135, -30], [36, -65]], pEncircle, GOLD_BRIGHT, "#0E4730", 10, proj, 0.96);
    }
    // 6. Ottoman counter-attack & Crusader disintegration arrows leaving south!
    if (pCrusRout > 0.04) {
      drawTacticalArrow(ctx, [[-110, -20], [-280, 120], [-430, 325]], pCrusRout, "#1F9E6B", "#0D3B28", 12, proj, 0.92);
      drawTacticalArrow(ctx, [[110, -20], [280, 120], [430, 325]], pCrusRout, "#1F9E6B", "#0D3B28", 12, proj, 0.92);
    }

    // Dynamic World Coordinates for ALL 184 Miniature Soldiers!
    const rendered: { u: BattleSoldier; wx: number; wy: number; moving: number; facing: number; fallen: boolean }[] = [];
    for (const u of BATTLE_ARMIES) {
      let wx = 0, wy = 0, moving = 0, facing = 1, fallen = false;

      if (u.group === "otto_left") {
        // Karaca Bey's Anatolians charge south (+95), get smashed by Hunyadi, rout OFF top-left!
        const rout = clamp01(pAnatRout * u.speedMul);
        const scatter = rout * 115 * u.scatterDist;
        wx = -435 + u.ox - rout * 740 + Math.cos(u.scatterAng) * scatter;
        wy = -110 + u.oy + pKaracaPush * 95 * (1 - pHunyadiL) - rout * 370 + Math.sin(u.scatterAng) * scatter * 0.6;
        moving = rout > 0.02 ? 1.0 : pKaracaPush > 0.05 && pKaracaPush < 0.95 ? 0.95 : 0.15;
        facing = rout > 0.05 ? -1 : 1;
        fallen = pHunyadiL > u.fallAt && u.id % 4 === 0;
      } else if (u.group === "otto_right") {
        // Sihabeddin's Rumelians probe, then get shattered & rout OFF top-right!
        const rout = clamp01(pRumRout * u.speedMul);
        const scatter = rout * 115 * u.scatterDist;
        wx = 435 + u.ox + rout * 720 + Math.cos(u.scatterAng) * scatter;
        wy = -110 + u.oy + pKaracaPush * 35 * (1 - pHunyadiR) - rout * 350 + Math.sin(u.scatterAng) * scatter * 0.6;
        moving = rout > 0.02 ? 1.0 : pHunyadiR > 0.1 ? 0.6 : 0.15;
        facing = rout > 0.05 ? 1 : -1;
        fallen = pHunyadiR > u.fallAt && u.id % 4 === 0;
      } else if (u.group === "janissary") {
        const pinch = pEncircle * (1 - pCrusRout * 0.4) * 0.18;
        const advance = pCrusRout * 95;
        wx = u.ox * (1 - pinch);
        wy = -95 + u.oy * (1 - pinch) + advance;
        moving = pEncircle > 0.05 && pEncircle < 0.95 ? 0.6 : pCrusRout > 0.05 ? 0.8 : 0.05;
        facing = u.ox >= 0 ? -1 : 1;
      } else if (u.group === "coja_hero") {
        wx = 42 - pEncircle * 32;
        wy = -72 + (1 - pEncircle) * 18;
        moving = pEncircle > 0.05 && pEncircle < 0.9 ? 1.0 : 0.1;
        facing = -1;
      } else if (u.group === "crus_left") {
        const bend = pKaracaPush * 45 * (1 - pHunyadiL);
        const flee = clamp01(pCrusRout * u.speedMul);
        const scatter = flee * 130 * u.scatterDist;
        wx = -430 + u.ox - pHunyadiL * 30 - flee * 240 + Math.cos(u.scatterAng) * scatter;
        wy = 175 + u.oy + bend - pHunyadiL * 245 + flee * 780 + Math.sin(u.scatterAng) * scatter * 0.5;
        moving = (pHunyadiL > 0.02 && pHunyadiL < 0.98) || flee > 0.02 ? 1.0 : 0.15;
        facing = flee > 0.05 ? -1 : 1;
        fallen = pCrusRout > u.fallAt * 0.7 && u.id % 5 === 0;
      } else if (u.group === "crus_right") {
        const flee = u.kind === "wagon" ? clamp01(pCrusRout * 0.22) : clamp01(pCrusRout * u.speedMul);
        const scatter = flee * 120 * u.scatterDist;
        wx = 430 + u.ox + pHunyadiR * 25 + flee * 220 + Math.cos(u.scatterAng) * scatter;
        wy = 175 + u.oy - pHunyadiR * (u.kind === "wagon" ? 130 : 240) + flee * 760;
        moving = (pHunyadiR > 0.02 && pHunyadiR < 0.98) || flee > 0.02 ? 1.0 : 0.1;
        facing = flee > 0.05 ? 1 : -1;
        fallen = u.kind !== "wagon" && pCrusRout > u.fallAt * 0.7 && u.id % 5 === 0;
      } else if (u.group === "king_guard") {
        const flee = clamp01(pCrusRout * u.speedMul);
        wx = u.ox * (1 - pKingCharge * 0.22) + (u.ox >= 0 ? 1 : -1) * flee * 260;
        wy = 220 + u.oy - pKingCharge * 270 + flee * 680;
        moving = (pKingCharge > 0.02 && pKingCharge < 0.98) || flee > 0.02 ? 1.0 : 0.1;
        facing = u.ox >= 0 ? 1 : -1;
        fallen = pEncircle > u.fallAt && u.id % 2 === 0;
      } else if (u.group === "king_hero") {
        wx = 0;
        wy = 185 - pKingCharge * 263;
        moving = pKingCharge > 0.02 && pKingCharge < 0.98 ? 1.0 : 0.0;
        facing = 1;
        fallen = pEncircle > 0.45;
      }
      rendered.push({ u, wx, wy, moving, facing, fallen });
    }
    rendered.sort((a, b) => a.wy - b.wy);

    // Dust clouds under clashes
    const drawDust = (wx: number, wy: number, rad: number, alpha: number) => {
      if (alpha <= 0.01) return;
      const pt = proj(wx, wy, 4);
      const g = ctx.createRadialGradient(pt.sx, pt.sy, 2, pt.sx, pt.sy, rad * pt.sc);
      g.addColorStop(0, `rgba(218, 188, 140, ${alpha})`);
      g.addColorStop(1, "rgba(218, 188, 140, 0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(pt.sx, pt.sy, rad * pt.sc, 0, Math.PI * 2);
      ctx.fill();
    };
    drawDust(-450, -60, 130, Math.sin(prog(p, 0.16, 0.30) * Math.PI) * 0.55);
    drawDust(450, -60, 130, Math.sin(prog(p, 0.32, 0.46) * Math.PI) * 0.55);
    if (pKingCharge > 0.3 && pCrusRout < 0.65) {
      drawDust(0, -60, 150, 0.48 * Math.min(1, pKingCharge));
    }

    // Draw all 184 depth-sorted miniature soldiers!
    for (const r of rendered) {
      const pt = proj(r.wx, r.wy, 0);
      if (pt.sx < -140 || pt.sx > 2060 || pt.sy < -140 || pt.sy > 1220) continue;
      drawMiniSoldier(ctx, r.u.kind, r.u.side, pt.sx, pt.sy, pt.sc, f, r.u.phase, r.moving, r.facing, r.fallen);
    }

    // 3D Arcing Janissary Arrow Volleys raining onto the charging royal knights!
    if (pKingCharge > 0.22 && pCrusRout < 0.4) {
      const volleyAlpha = clamp01((pKingCharge - 0.22) * 3) * (1 - pCrusRout * 2.5);
      ctx.save();
      ctx.globalAlpha = volleyAlpha;
      for (let a = 0; a < 22; a++) {
        const cyc = ((f * 0.048 + a * 0.17) % 1);
        const sx0 = (a % 2 === 0 ? -1 : 1) * (58 + (a * 19) % 85);
        const sy0 = -132 + (a % 3) * 18;
        const tx = ((a * 37) % 105) - 52;
        const ty = 25 - pKingCharge * 95 + ((a * 23) % 55);
        const curX = sx0 + (tx - sx0) * cyc;
        const curY = sy0 + (ty - sy0) * cyc;
        const curZ = Math.sin(cyc * Math.PI) * 115;
        const p1 = proj(curX, curY, curZ);
        const p0 = proj(curX - (tx - sx0) * 0.07, curY - (ty - sy0) * 0.07, Math.max(0, curZ - Math.cos(cyc * Math.PI) * 18));
        ctx.strokeStyle = "#3E2A14";
        ctx.lineWidth = 2.4 * p1.sc;
        ctx.beginPath();
        ctx.moveTo(p0.sx, p0.sy);
        ctx.lineTo(p1.sx, p1.sy);
        ctx.stroke();
        ctx.fillStyle = GOLD_BRIGHT;
        ctx.beginPath();
        ctx.arc(p1.sx, p1.sy, 2.6 * p1.sc, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    // Sword Clash Sparks & King Fall Crimson Shockwave!
    const drawSparks = (wx: number, wy: number, intensity: number) => {
      if (intensity <= 0.02) return;
      const sp = proj(wx, wy, 14);
      ctx.save();
      ctx.translate(sp.sx, sp.sy);
      ctx.globalAlpha = intensity;
      for (let k = 0; k < 10; k++) {
        const ang = (k / 10) * Math.PI * 2 + f * 0.24;
        const len = (14 + ((f * 7 + k * 13) % 24)) * sp.sc;
        ctx.strokeStyle = k % 2 === 0 ? GOLD_BRIGHT : "#FF5A36";
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(Math.cos(ang) * 6, Math.sin(ang) * 6);
        ctx.lineTo(Math.cos(ang) * len, Math.sin(ang) * len);
        ctx.stroke();
      }
      ctx.restore();
    };
    drawSparks(-450, -60, Math.sin(prog(p, 0.17, 0.28) * Math.PI));
    drawSparks(450, -60, Math.sin(prog(p, 0.33, 0.44) * Math.PI));
    if (pEncircle > 0.25 && pEncircle < 0.92) {
      drawSparks(0, -76, Math.sin(prog(pEncircle, 0.25, 0.92) * Math.PI));
    }
    if (pEncircle > 0.42 && pEncircle < 0.96) {
      const kP = proj(0, -78, 12);
      const rT = prog(pEncircle, 0.42, 0.96);
      ctx.save();
      ctx.strokeStyle = `rgba(255, 58, 58, ${(1 - rT) * 0.95})`;
      ctx.lineWidth = 7 * (1 - rT * 0.5);
      ctx.beginPath();
      ctx.arc(kP.sx, kP.sy, (28 + rT * 135) * kP.sc, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // Fluttering Division War Banners Tracking Each Army!
    const bOL = proj(-435 - pAnatRout * 480, -160 - pAnatRout * 240, 20);
    drawBanner(ctx, bOL.sx, bOL.sy, bOL.sc, f, "ottoman", "KARACA BEY", pAnatRout > 0.15 ? "KILLED · WING ROUTS!" : "ANATOLIAN SIPAHIS", 1 - pAnatRout * 0.85);

    const bOR = proj(435 + pRumRout * 480, -160 - pRumRout * 240, 20);
    drawBanner(ctx, bOR.sx, bOR.sy, bOR.sc, f, "ottoman", "ŞİHABEDDİN PASHA", pRumRout > 0.15 ? "WING SHATTERED!" : "RUMELIAN SIPAHIS", 1 - pRumRout * 0.85);

    const bJan = proj(0, -182 + pCrusRout * 80, 22);
    drawBanner(ctx, bJan.sx, bJan.sy, bJan.sc, f, "ottoman", "JANISSARY SQUARE", pCrusRout > 0.1 ? "COUNTER-ATTACK!" : pEncircle > 0.45 ? "COJA HIZIR STRIKES!" : "HOLDING FAST", 1.0);

    const bCL = proj(-430 - pHunyadiL * 30 - pCrusRout * 200, 125 - pHunyadiL * 235 + pCrusRout * 560, 20);
    drawBanner(ctx, bCL.sx, bCL.sy, bCL.sc, f, "crusader", "JOHN HUNYADI", pCrusRout > 0.1 ? "RESCUE FAILS · ROUT!" : pRumRout > 0.4 ? "FLANKS WON!" : "COUNTERSTROKE", 1 - pCrusRout * 0.78);

    const bCR = proj(430 + pHunyadiR * 25 + pCrusRout * 200, 125 - pHunyadiR * 225 + pCrusRout * 540, 20);
    drawBanner(ctx, bCR.sx, bCR.sy, bCR.sc, f, "crusader", "WAGENBURG FLANK", pCrusRout > 0.1 ? "OVERRUN!" : "WAR WAGONS", 1 - pCrusRout * 0.82);

    const bKing = proj(0, 130 - pKingCharge * 250, 26);
    drawBanner(ctx, bKing.sx, bKing.sy, bKing.sc, f, "crusader", "KING WLADYSLAW III", pEncircle > 0.45 ? "KILLED · HEAD ON PIKE!" : pKingCharge > 0.1 ? "RECKLESS CHARGE!" : "ROYAL RESERVE", pEncircle > 0.45 ? 1 - pCrusRout * 0.7 : 1);
  }, [f, p, camX, camY, camZoom, tilt, pKaracaPush, pHunyadiL, pAnatRout, pHunyadiR, pRumRout, pKingCharge, pEncircle, pCrusRout]);

  // Dynamic Phase Callout Pill at Bottom-Center!
  const phaseLabel =
    pCrusRout > 0.1
      ? { txt: "PHASE 5 · OTTOMAN COUNTER-ATTACK — CRUSADERS SHATTER & FLEE", col: OTTOMAN }
      : pEncircle > 0.35
        ? { txt: "PHASE 4 · COJA HIZIR KILLS KING WLADYSLAW — HEAD RAISED BESIDE TREATY", col: "#9E1B1B" }
        : pKingCharge > 0.08
          ? { txt: "PHASE 3 · DEFYING HUNYADI, KING WLADYSLAW CHARGES THE JANISSARY SQUARE", col: CRUSADER }
          : pRumRout > 0.15
            ? { txt: "PHASE 2 · BOTH OTTOMAN FLANKS ROUT OFF THE FIELD — HUNYADI HAS NEARLY WON", col: CRUSADER }
            : { txt: "PHASE 1 · KARACA BEY ATTACKS — HUNYADI SMASHES THE ANATOLIAN WING", col: GOLD };

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />
      <div
        style={{
          position: "absolute",
          bottom: 40,
          left: "50%",
          transform: "translateX(-50%)",
          background: "rgba(14, 16, 22, 0.92)",
          border: `2px solid ${GOLD}`,
          borderLeft: `10px solid ${phaseLabel.col}`,
          borderRadius: 10,
          padding: "13px 32px",
          color: CREAM,
          fontFamily: "Arial, sans-serif",
          fontWeight: 900,
          fontSize: 23,
          letterSpacing: 1.3,
          whiteSpace: "nowrap",
          boxShadow: "0 10px 28px rgba(0,0,0,0.55)",
        }}
      >
        {phaseLabel.txt}
      </div>
      <CornerBadge text="NOVEMBER 10, 1444  ·  THE BATTLE OF VARNA" f={f} dur={dur} />
    </AbsoluteFill>
  );
};

// =========================================================================
// CHAPTER 7: FOUR CENTURIES DECIDED IN ONE AFTERNOON + 16s YOUTUBE END SCREEN
// =========================================================================
export const Chapter7AftermathAndEndScreen: React.FC<{
  f: number;
  dur: number;
  endScreenLocalStart: number;
}> = ({ f, dur, endScreenLocalStart }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const mapDur = Math.max(1, endScreenLocalStart);
  const p = clamp01(f / mapDur);
  const endOp = easeIO(prog(f, endScreenLocalStart - 16, endScreenLocalStart + 14));

  // Expansion milestones across Chapter 7 narration (~52s before End Screen):
  // 1444 Varna -> 1453 Constantinople -> 1459 Serbia -> 1463 Bosnia -> 1526 Mohacs/Hungary -> 400+ Years!
  const p1453 = easeIO(prog(p, 0.24, 0.46));
  const p1459 = easeIO(prog(p, 0.46, 0.62));
  const p1463 = easeIO(prog(p, 0.60, 0.74));
  const p1526 = easeIO(prog(p, 0.72, 0.88));

  const yearDisplay =
    p >= 0.78
      ? 1526
      : p >= 0.64
        ? 1463
        : p >= 0.50
          ? 1459
          : p >= 0.34
            ? 1453
            : Math.round(interpolate(p, [0, 0.34], [1444, 1453]));

  const camX = interpolate(p, [0, 0.35, 0.70, 1], [150, 220, -180, -140]);
  const camY = interpolate(p, [0, 0.35, 0.70, 1], [60, 165, -70, -40]);
  const camZoom = interpolate(p, [0, 0.38, 0.72, 1], [1.04, 1.24, 1.0, 0.96]);
  const tilt = interpolate(p, [0, 0.5, 1], [0.42, 0.46, 0.40]);

  useLayoutEffect(() => {
    if (endOp > 0.98) return;
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    drawBalkansMap3D(ctx, proj, false, false);

    const shadeRegion = (pts: [number, number][], alpha: number) => {
      if (alpha <= 0.02) return;
      ctx.save();
      ctx.beginPath();
      pts.forEach(([x, y], i) => {
        const pt = proj(x, y, 1);
        if (i === 0) ctx.moveTo(pt.sx, pt.sy);
        else ctx.lineTo(pt.sx, pt.sy);
      });
      ctx.closePath();
      ctx.fillStyle = `rgba(20, 107, 72, ${0.34 * alpha})`;
      ctx.fill();
      ctx.strokeStyle = `rgba(255, 214, 112, ${0.85 * alpha})`;
      ctx.lineWidth = 3.5;
      ctx.stroke();
      ctx.restore();
    };

    // Base Ottoman 1444 Thrace/Bulgaria/Anatolia
    shadeRegion([[-280, -170], [260, -180], [270, 210], [80, 310], [-200, 240]], 0.9);
    // 1453 Constantinople & Straits
    shadeRegion([[260, 145], [345, 180], [340, 240], [240, 240]], p1453);
    // 1459 Serbia
    shadeRegion([[-560, -215], [-290, -185], [-270, 25], [-550, 15]], p1459);
    // 1463 Bosnia
    shadeRegion([[-760, -165], [-555, -185], [-545, 40], [-740, 60]], p1463);
    // 1526 Hungary (Mohacs!)
    shadeRegion([[-820, -420], [-360, -390], [-360, -205], [-790, -180]], p1526);

    // Sweeping Ottoman expansion arrows across Europe!
    if (p1453 > 0.04) drawTacticalArrow(ctx, [[125, 145], [225, 185], [305, 210]], p1453, GOLD_BRIGHT, "#0B3826", 11, proj, 0.92);
    if (p1459 > 0.04) drawTacticalArrow(ctx, [[-120, -40], [-280, -85], [-435, -105]], p1459, OTTOMAN_LIGHT, "#0B3826", 11, proj, 0.9);
    if (p1463 > 0.04) drawTacticalArrow(ctx, [[-435, -105], [-545, -80], [-655, -65]], p1463, OTTOMAN_LIGHT, "#0B3826", 10, proj, 0.9);
    if (p1526 > 0.04) drawTacticalArrow(ctx, [[-450, -145], [-530, -245], [-610, -325]], p1526, GOLD_BRIGHT, "#0B3826", 12, proj, 0.94);

    // Fortresses flipping Ottoman emerald one by one!
    const forts: { x: number; y: number; name: string; owner: "ottoman" | "crusader" | "neutral"; major: boolean }[] = [
      { x: 245, y: -120, name: "VARNA (1444)", owner: "ottoman", major: false },
      { x: 315, y: 215, name: "CONSTANTINOPLE (1453)", owner: p1453 > 0.65 ? "ottoman" : "neutral", major: true },
      { x: -435, y: -105, name: "SERBIA (1459)", owner: p1459 > 0.65 ? "ottoman" : "crusader", major: true },
      { x: -655, y: -65, name: "BOSNIA (1463)", owner: p1463 > 0.65 ? "ottoman" : "crusader", major: false },
      { x: -610, y: -325, name: "MOHÁCS · HUNGARY (1526)", owner: p1526 > 0.65 ? "ottoman" : "crusader", major: true },
    ];
    for (const ft of forts) {
      const fp = proj(ft.x, ft.y, 0);
      drawFortress(ctx, fp.sx, fp.sy, fp.sc, ft.name, ft.owner, ft.major);
    }

    // Mehmed II's miniature siege army marching on Constantinople + golden cannon bombard flashes!
    if (p1453 > 0.02 && p1459 < 0.7) {
      const sp = samplePath([[125, 145], [225, 185], [285, 205]], p1453);
      drawArmyColumn(ctx, sp.x, sp.y, "ottoman", 22, false, 1, p1453 < 0.9 ? 1.0 : 0.25, f, proj, "MEHMED II (AGE 19)", "SIEGE OF CONSTANTINOPLE", 1 - p1459);
      if (p1453 > 0.45 && f % 18 < 6) {
        const cp = proj(312, 212, 14);
        const cg = ctx.createRadialGradient(cp.sx, cp.sy, 4, cp.sx, cp.sy, 55 * cp.sc);
        cg.addColorStop(0, "rgba(255, 232, 130, 0.95)");
        cg.addColorStop(1, "rgba(255, 90, 20, 0)");
        ctx.fillStyle = cg;
        ctx.beginPath();
        ctx.arc(cp.sx, cp.sy, 55 * cp.sc, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Ottoman imperial columns advancing into Serbia -> Hungary!
    if (p1459 > 0.05) {
      const advPath: [number, number][] = [[-220, -60], [-435, -105], [-610, -325]];
      const ap = samplePath(advPath, clamp01(p1459 * 0.45 + p1526 * 0.55));
      drawArmyColumn(ctx, ap.x, ap.y, "ottoman", 24, false, -1, p1526 < 0.95 ? 0.95 : 0.15, f, proj, "OTTOMAN EMPIRE", "400+ YEARS IN THE BALKANS", 1);
    }
  }, [f, p, endOp, camX, camY, camZoom, tilt, p1453, p1459, p1463, p1526]);

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />

      {/* Live Year + Expansion Timeline Bar (fades out cleanly before YouTube End Screen) */}
      {endOp < 0.95 && (
        <div style={{ opacity: 1 - endOp }}>
          <div
            style={{
              position: "absolute",
              right: 56,
              top: 44,
              background: "rgba(14, 22, 18, 0.93)",
              border: `3px solid ${GOLD_BRIGHT}`,
              borderRadius: 14,
              padding: "16px 34px",
              textAlign: "center",
              boxShadow: "0 14px 36px rgba(0,0,0,0.6)",
            }}
          >
            <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 18, letterSpacing: 3 }}>
              OTTOMAN EXPANSION
            </div>
            <div style={{ color: CREAM, fontFamily: "Georgia, serif", fontWeight: 900, fontSize: 64, lineHeight: 1.05, marginTop: 4 }}>
              {yearDisplay}
            </div>
            {p1526 > 0.4 && (
              <div style={{ color: "#4EE09E", fontFamily: "Arial, sans-serif", fontWeight: 900, fontSize: 20, marginTop: 6 }}>
                400+ YEARS OF RULE
              </div>
            )}
          </div>
          <CornerBadge text="1444–1526  ·  THE MAP OF EUROPE REDRAWN" f={f} dur={mapDur} />
        </div>
      )}

      {/* CRISP 16-SECOND YOUTUBE END SCREEN (Exact match to channel end-screen spec!) */}
      {endOp > 0.01 && (
        <AbsoluteFill
          style={{
            opacity: endOp,
            background: "radial-gradient(circle at 50% 42%, #241D16 0%, #0D0B09 100%)",
          }}
        >
          {/* Top header */}
          <div style={{ position: "absolute", top: 76, left: 0, right: 0, textAlign: "center" }}>
            <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 22, letterSpacing: 6 }}>
              UNBURIED · TRUE HISTORY DOCUMENTARIES
            </div>
            <div style={{ color: CREAM, fontFamily: "Georgia, serif", fontWeight: 900, fontSize: 56, marginTop: 10 }}>
              MORE TRUE STORIES
            </div>
          </div>

          {/* Left 800x450 Video Placeholder Frame */}
          <div
            style={{
              position: "absolute",
              left: 160,
              top: 295,
              width: 800,
              height: 450,
              borderRadius: 18,
              border: `4px solid ${GOLD}`,
              background: "rgba(255, 214, 112, 0.06)",
              display: "flex",
              flexDirection: "column",
              justifyContent: "center",
              alignItems: "center",
              boxShadow: "0 20px 50px rgba(0,0,0,0.65)",
            }}
          >
            <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 22, letterSpacing: 3 }}>
              WATCH NEXT
            </div>
            <div style={{ color: "#D6C7A3", fontFamily: "Georgia, serif", fontSize: 26, marginTop: 10 }}>
              Another forgotten turning point in history
            </div>
          </div>

          {/* Right 350x350 Subscribe Circle Frame */}
          <div
            style={{
              position: "absolute",
              right: 265,
              top: 345,
              width: 350,
              height: 350,
              borderRadius: "50%",
              border: `4px solid ${GOLD_BRIGHT}`,
              background: "rgba(20, 107, 72, 0.20)",
              display: "flex",
              flexDirection: "column",
              justifyContent: "center",
              alignItems: "center",
              boxShadow: "0 20px 50px rgba(0,0,0,0.65)",
            }}
          >
            <div style={{ color: CREAM, fontFamily: "Georgia, serif", fontWeight: 900, fontSize: 42, letterSpacing: 2 }}>
              UNBURIED
            </div>
            <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 21, letterSpacing: 3, marginTop: 10 }}>
              SUBSCRIBE
            </div>
          </div>

          {/* Bottom source note */}
          <div
            style={{
              position: "absolute",
              bottom: 84,
              left: 0,
              right: 0,
              textAlign: "center",
              color: "#C9BA97",
              fontFamily: "Georgia, serif",
              fontSize: 26,
            }}
          >
            Every historical source for this story is in the description.
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
