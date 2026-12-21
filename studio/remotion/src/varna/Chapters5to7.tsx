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
import { FullPlateCutaway } from "./DocumentaryCutaways";
import { BlueprintSchematic, DualTonePunchline, LetterboxBars, SlamStamp, TelestratorOval } from "./MotionOverlays";

// =========================================================================
// CHAPTER 5: THE TRAP AT VARNA
// Visual rhythm:
//   0.00..0.115: Full Plate -> AIVAZOVSKY STORMY BLACK SEA ("Behind the camp lay the open Black Sea")
//   0.115..0.630: Detailed 3D Varna Trap Terrain + Miniature Army Deployment + Force Ratio Bar
//   0.630..0.790: Full Plate -> OTTOMAN JANISSARY CORPS OIL PAINTING ("The Sultan's personal guard")
//   0.790..1.000: Back to 3D Varna Map -> Hunyadi's strict battle plan + "DO NOT CHARGE THE SQUARE!"
// =========================================================================
export const Chapter5TrapAtVarna: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const { fps } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const p = f / Math.max(1, dur);

  const camX = interpolate(p, [0, 0.25, 0.45, 0.65, 0.85, 1], [120, -140, 0, 0, 0, 0]);
  const camY = interpolate(p, [0, 0.25, 0.45, 0.65, 0.85, 1], [50, 120, 110, -75, 15, 25]);
  const camZoom = interpolate(p, [0, 0.25, 0.48, 0.68, 0.86, 1], [0.96, 1.06, 1.14, 1.16, 1.02, 1.04]);
  const tilt = interpolate(p, [0, 0.5, 1], [0.46, 0.52, 0.48]);

  const pDeploy = easeOut(prog(p, 0.20, 0.46));
  const pPlan = easeIO(prog(p, 0.79, 0.96));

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

    const hlSea = Math.sin(prog(p, 0.11, 0.20) * Math.PI);
    const hlMarsh = Math.sin(prog(p, 0.16, 0.25) * Math.PI);
    const hlHill = Math.sin(prog(p, 0.20, 0.29) * Math.PI);
    const hlCres = Math.sin(prog(p, 0.25, 0.36) * Math.PI);

    drawPoly([[-1300, -700], [1300, -700], [1300, -295], [520, -255], [0, -280], [-560, -245], [-1300, -285]], hlHill > 0.1 ? "#C99A5B" : "#BD9E69", hlHill > 0.1 ? GOLD_BRIGHT : "#7C603D", hlHill > 0.1 ? 6 : 3);
    drawPoly([[750, -700], [1400, -700], [1400, 750], [720, 750], [790, 140], [735, -240]], hlSea > 0.1 ? "#2A586E" : "#224252", hlSea > 0.1 ? GOLD_BRIGHT : INK, hlSea > 0.1 ? 6 : 4);
    drawPoly([[-1300, 325], [-520, 335], [-140, 400], [220, 480], [360, 750], [-1300, 750]], hlMarsh > 0.1 ? "#306072" : "#284B58", hlMarsh > 0.1 ? GOLD_BRIGHT : INK, hlMarsh > 0.1 ? 6 : 4);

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

    const slip = (1 - pDeploy) * 90;
    drawArmyColumn(ctx, -435, -110 - slip, "ottoman", 24, false, 1, pDeploy < 0.95 ? 0.9 : 0.15, f, proj, "KARACA BEY", "ANATOLIAN SIPAHIS", 1);
    drawArmyColumn(ctx, 435, -110 - slip, "ottoman", 24, false, -1, pDeploy < 0.95 ? 0.9 : 0.15, f, proj, "ŞİHABEDDİN PASHA", "RUMELIAN SIPAHIS", 1);
    drawArmyColumn(ctx, 0, -96 - slip * 0.4, "ottoman", 30, false, 1, 0.12, f, proj, "JANISSARY SQUARE", "MURAD II · TRENCH & STAKES", 1);

    drawArmyColumn(ctx, -420, 175 + slip, "crusader", 20, false, 1, pDeploy < 0.95 ? 0.9 : 0.15, f, proj, "JOHN HUNYADI", "HUNGARIAN & WALLACHIAN CAVALRY", 1);
    drawArmyColumn(ctx, 0, 215 + slip, "crusader", 14, false, 1, pDeploy < 0.95 ? 0.8 : 0.12, f, proj, "KING WLADYSLAW III", "500 ROYAL POLISH KNIGHTS", 1);
    drawArmyColumn(ctx, 420, 175 + slip, "crusader", 16, true, -1, pDeploy < 0.95 ? 0.8 : 0.12, f, proj, "WAGENBURG", "BISHOP DOMINIS & WAR WAGONS", 1);

    if (pPlan > 0.04) {
      drawTacticalArrow(ctx, [[-420, 145], [-460, 40], [-440, -65]], pPlan, CRUSADER_LIGHT, "#420D0D", 11, proj, 0.92);
      drawTacticalArrow(ctx, [[420, 145], [460, 40], [440, -65]], pPlan, CRUSADER_LIGHT, "#420D0D", 11, proj, 0.92);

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

  const barIn = easeOut(prog(p, 0.45, 0.51)) * (1 - easeOut(prog(p, 0.61, 0.65)));
  const barSp = spring({ frame: Math.max(0, f - Math.round(dur * 0.45)), fps, config: { damping: 14, stiffness: 90 } });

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

      {/* Cutaway 1: Ivan Aivazovsky's Stormy Black Sea ("Behind the camp lay the open Black Sea") */}
      <FullPlateCutaway
        src="p13_varna_bay.jpg"
        f={f}
        startF={0}
        endF={Math.round(dur * 0.125)}
        kicker="EVENING OF NOVEMBER 9, 1444  ·  THE BLACK SEA"
        title="CORNERED WITH NOWHERE TO RETREAT"
        subtitle="An empty sea behind them, marshes to the south, steep hills to the north, and Murad's crescent ahead."
        panX={[-16, 16]}
        panY={[6, -6]}
        zoom={[1.03, 1.12]}
        accent="#2A586E"
      />

      {/* Slammed NO RETREAT stamp right over the Varna terrain trap! */}
      <SlamStamp
        text="NO RETREAT"
        f={f}
        startF={Math.round(dur * 0.23)}
        endF={Math.round(dur * 0.30)}
        x={1360}
        y={250}
        rotate={-7}
        size={58}
      />

      {/* Cutaway 2: Authentic Sultan's Crimson-and-Gold Imperial Pavilion Tent! */}
      <FullPlateCutaway
        src="p27_murad_pavilion.jpg"
        f={f}
        startF={Math.round(dur * 0.57)}
        endF={Math.round(dur * 0.65)}
        kicker="MURAD II'S IMPERIAL COMMAND CENTER  ·  OTAĞ-I HÜMAYUN"
        title="THE SULTAN'S PAVILION & TORN TREATY"
        subtitle="Beside Murad's ornate imperial tent rose the iron lance bearing the broken Peace of Szeged."
        panX={[-16, 16]}
        panY={[6, -6]}
        zoom={[1.03, 1.12]}
        accent={OTTOMAN}
      />

      {/* Cutaway 2b: Glowing Cyan Blueprint FIG. 3 — The Janissary Trench Square Death Trap! */}
      <BlueprintSchematic
        kind="janissary_square"
        f={f}
        startF={Math.round(dur * 0.65)}
        endF={Math.round(dur * 0.755)}
      />

      {/* Cutaway 3: Ottoman Elite Janissaries Oil Painting */}
      <FullPlateCutaway
        src="p14_janissary_corps.jpg"
        f={f}
        startF={Math.round(dur * 0.755)}
        endF={Math.round(dur * 0.84)}
        kicker="THE SULTAN'S PERSONAL GUARD  ·  CENTER OF THE LINE"
        title="THE FORTIFIED JANISSARY SQUARE"
        subtitle="Behind a deep earth trench and sharpened wooden stakes stood the deadliest infantry in Europe."
        panX={[18, -18]}
        panY={[-6, 8]}
        zoom={[1.03, 1.12]}
        accent={OTTOMAN}
      />
      <SlamStamp
        text="DEATH TRAP"
        f={f}
        startF={Math.round(dur * 0.855)}
        endF={Math.round(dur * 0.915)}
        x={960}
        y={340}
        rotate={-6}
        size={60}
      />

      <CornerBadge text="NOVEMBER 9–10, 1444  ·  THE TRAP AT VARNA" f={f} dur={dur} />
    </AbsoluteFill>
  );
};

// =========================================================================
// CHAPTER 6: VICTORY SNATCHED INTO DISASTER
// SUPERCHARGED 202-UNIT 3D ISOMETRIC BATTLE + WIND/SMOKE/FIRE + CAMERA SHAKE +
// LIVE BATTLE MOMENTUM METER + 3 MUSEUM BATTLE PAINTING CUTAWAYS!
// =========================================================================
interface BattleSoldier {
  id: number;
  group:
    | "otto_left"
    | "otto_right"
    | "otto_skirmish"
    | "janissary"
    | "crus_left"
    | "crus_right"
    | "king_guard"
    | "king_hero"
    | "coja_hero";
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
  // Extra 18 Akıncı Ottoman light horse-archer skirmishers wheeling across the field!
  addGrid("otto_skirmish", "cavalry", "ottoman", 6, 3, 28, 22);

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

  // Synced to exact Ch 6 narration timestamps:
  //   0.00..0.105: Wind/dust + Karaca Bey & Akıncı light cavalry probe Crusader flank
  //   0.105..0.200: Cutaway -> Ottoman vs Crusader Cavalry Clash painting (`p15_sipahi_cavalry`)
  //   0.200..0.340: Live 3D -> Karaca Bey falls, Anatolian wing shatters & flees OFF top-left + Hunyadi strikes Rumelian wing!
  //   0.340..0.520: Live 3D -> Rumelian wing shatters OFF top-right! Momentum hits 84% CRUSADER! Murad trapped in square!
  //   0.520..0.665: Live 3D -> 3D zoom deep onto Janissary Square -> King Władysław charges through 36-arrow storm!
  //   0.665..0.780: Cutaway -> Stanisław Chlebowski's *Death of King Władysław III at Varna* (`p16_varna_climax`)!
  //   0.780..0.875: Live 3D -> Royal standard falls, crimson shockwave, Ottoman counter-attack bursts outward, wagons catch fire!
  //   0.875..0.960: Cutaway -> Ottoman Illuminated Battle Rout Panorama (`p17_varna_rout`)!
  //   0.960..1.000: Final 3D pull-back over the conquered emerald field!
  const pKaracaPush = easeIO(prog(p, 0.02, 0.11));
  const pHunyadiL = easeIO(prog(p, 0.18, 0.26));
  const pAnatRout = easeIO(prog(p, 0.21, 0.34));
  const pHunyadiR = easeIO(prog(p, 0.26, 0.35));
  const pRumRout = easeIO(prog(p, 0.31, 0.44));
  const pKingCharge = easeIO(prog(p, 0.51, 0.65));
  const pEncircle = easeOut(prog(p, 0.63, 0.78));
  const pCrusRout = easeIO(prog(p, 0.78, 0.96));

  // Subtle controlled cinematic camera shake during heavy collisions!
  const clashShake =
    (p > 0.05 && p < 0.11 ? 3.5 : 0) +
    (p > 0.20 && p < 0.27 ? 4.5 : 0) +
    (p > 0.58 && p < 0.67 ? 5.5 : 0) +
    (p > 0.78 && p < 0.85 ? 4.0 : 0);
  const shakeX = clashShake * Math.sin(f * 2.7) * Math.cos(f * 1.3);
  const shakeY = clashShake * Math.cos(f * 3.1);

  const camX = interpolate(p, [0, 0.24, 0.38, 0.60, 0.82, 1], [60, -145, 130, 0, 0, 0]) + shakeX;
  const camY = interpolate(p, [0, 0.24, 0.38, 0.60, 0.82, 1], [25, -25, -25, -94, -20, 35]) + shakeY;
  const camZoom = interpolate(p, [0, 0.24, 0.38, 0.62, 0.78, 0.88, 1], [1.02, 1.14, 1.14, 1.40, 1.32, 1.06, 1.0]);
  const tilt = interpolate(p, [0, 0.60, 0.85, 1], [0.47, 0.57, 0.48, 0.46]);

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

    // Dynamic Territory Control Shading
    const leftC = clamp01(pAnatRout * 1.2) * (1 - pCrusRout);
    const rightC = clamp01(pRumRout * 1.2) * (1 - pCrusRout);
    if (leftC > 0.02) drawPoly3D([[-640, -220], [-240, -220], [-240, 130], [-640, 130]], `rgba(166,38,38,${0.18 * leftC})`);
    if (rightC > 0.02) drawPoly3D([[240, -220], [640, -220], [640, 130], [240, 130]], `rgba(166,38,38,${0.18 * rightC})`);
    if (pCrusRout > 0.04) drawPoly3D([[-720, -240], [720, -240], [720, 350], [-720, 350]], `rgba(20,107,72,${0.20 * pCrusRout})`);

    // Janissary Earth Trench, Wooden Stakes, Sultan Pavilion & Torn Treaty Lance + Tuğ Horsetail Standards!
    const jc = [0, -95];
    drawPoly3D([[jc[0] - 165, jc[1] - 102], [jc[0] + 165, jc[1] - 102], [jc[0] + 165, jc[1] + 102], [jc[0] - 165, jc[1] + 102]], "rgba(20,107,72,0.25)", OTTOMAN, 4);
    for (let sx = -155; sx <= 155; sx += 22) {
      for (const sy of [-98, 98]) {
        const b = proj(jc[0] + sx, jc[1] + sy, 0);
        const t = proj(jc[0] + sx, jc[1] + sy + (sy > 0 ? 13 : -13), 19);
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
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(-30, 0);
    ctx.lineTo(0, -38);
    ctx.lineTo(30, 0);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // Torn treaty lance beside tent (glows crimson once King's head is hoisted!)
    ctx.strokeStyle = "#3A2718";
    ctx.lineWidth = 3.2;
    ctx.beginPath();
    ctx.moveTo(36, 4);
    ctx.lineTo(36, -50);
    ctx.stroke();
    ctx.fillStyle = "#F2E2BD";
    ctx.fillRect(36, -45, 17, 13);
    if (pCrusRout > 0.02) {
      ctx.fillStyle = "#FF3B3B";
      ctx.beginPath();
      ctx.arc(36, -53, 5.5, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();

    // TACTICAL BATTLE ARROWS
    if (pKaracaPush > 0.04 && pAnatRout < 0.5) {
      drawTacticalArrow(ctx, [[-435, -100], [-445, 25], [-435, 115]], pKaracaPush, OTTOMAN_LIGHT, "#0B3826", 10, proj, 0.85 * (1 - pAnatRout * 2));
    }
    if (pHunyadiL > 0.03 && pCrusRout < 0.35) {
      drawTacticalArrow(ctx, [[-430, 175], [-470, 45], [-455, -90]], pHunyadiL, CRUSADER_LIGHT, "#3D0E0E", 12, proj, 0.92 * (1 - pCrusRout * 2.5));
    }
    if (pAnatRout > 0.05 && pCrusRout < 0.4) {
      drawTacticalArrow(ctx, [[-470, -135], [-660, -250], [-900, -340]], pAnatRout, OTTOMAN_LIGHT, "#0D3B28", 8, proj, 0.74 * (1 - pCrusRout * 2.2));
    }
    if (pHunyadiR > 0.03 && pCrusRout < 0.35) {
      drawTacticalArrow(ctx, [[430, 175], [475, 45], [455, -90]], pHunyadiR, CRUSADER_LIGHT, "#3D0E0E", 12, proj, 0.92 * (1 - pCrusRout * 2.5));
    }
    if (pRumRout > 0.05 && pCrusRout < 0.4) {
      drawTacticalArrow(ctx, [[470, -135], [640, -245], [840, -340]], pRumRout, OTTOMAN_LIGHT, "#0D3B28", 8, proj, 0.74 * (1 - pCrusRout * 2.2));
    }
    if (pKingCharge > 0.02) {
      drawTacticalArrow(ctx, [[0, 225], [0, 85], [0, -72]], pKingCharge, "#FF3B3B", "#4A0A0A", 14, proj, 0.96 * (1 - pCrusRout * 0.6));
    }
    if (pEncircle > 0.03) {
      drawTacticalArrow(ctx, [[-145, -130], [-135, -30], [-36, -65]], pEncircle, GOLD_BRIGHT, "#0E4730", 10, proj, 0.96);
      drawTacticalArrow(ctx, [[145, -130], [135, -30], [36, -65]], pEncircle, GOLD_BRIGHT, "#0E4730", 10, proj, 0.96);
    }
    if (pCrusRout > 0.04) {
      drawTacticalArrow(ctx, [[-110, -20], [-280, 120], [-430, 325]], pCrusRout, "#1F9E6B", "#0D3B28", 12, proj, 0.94);
      drawTacticalArrow(ctx, [[110, -20], [280, 120], [430, 325]], pCrusRout, "#1F9E6B", "#0D3B28", 12, proj, 0.94);
    }

    // Dynamic World Coordinates for ALL 202 Miniature Soldiers (with melee jitter during clashes!)
    const rendered: { u: BattleSoldier; wx: number; wy: number; moving: number; facing: number; fallen: boolean }[] = [];
    for (const u of BATTLE_ARMIES) {
      let wx = 0, wy = 0, moving = 0, facing = 1, fallen = false;
      const meleeJitX = Math.sin(f * 0.55 + u.phase) * 7;
      const meleeJitY = Math.cos(f * 0.48 + u.phase) * 5;

      if (u.group === "otto_skirmish") {
        // Akıncı light horse archers wheeling & harassing Crusader right early, then joining the final counter-attack!
        const wheelAng = f * 0.045 + u.phase * 0.4;
        const earlyLoop = 1 - pAnatRout;
        wx = 290 + u.ox * 0.7 + Math.cos(wheelAng) * 85 * earlyLoop - pCrusRout * 160;
        wy = 45 + u.oy * 0.7 + Math.sin(wheelAng) * 55 * earlyLoop - pAnatRout * 260 + pCrusRout * 340;
        moving = 1.0;
        facing = Math.sin(wheelAng) >= 0 ? -1 : 1;
        fallen = pHunyadiR > u.fallAt && u.id % 4 === 0;
      } else if (u.group === "otto_left") {
        const rout = clamp01(pAnatRout * u.speedMul);
        const scatter = rout * 115 * u.scatterDist;
        const inMelee = pKaracaPush > 0.4 && rout < 0.2 ? 1 : 0;
        wx = -435 + u.ox - rout * 740 + Math.cos(u.scatterAng) * scatter + meleeJitX * inMelee;
        wy = -110 + u.oy + pKaracaPush * 105 * (1 - pHunyadiL) - rout * 370 + Math.sin(u.scatterAng) * scatter * 0.6 + meleeJitY * inMelee;
        moving = rout > 0.02 || inMelee > 0 || (pKaracaPush > 0.05 && pKaracaPush < 0.95) ? 1.0 : 0.15;
        facing = rout > 0.05 ? -1 : 1;
        fallen = pHunyadiL > u.fallAt && u.id % 4 === 0;
      } else if (u.group === "otto_right") {
        const rout = clamp01(pRumRout * u.speedMul);
        const scatter = rout * 115 * u.scatterDist;
        const inMelee = pHunyadiR > 0.2 && rout < 0.25 ? 1 : 0;
        wx = 435 + u.ox + rout * 720 + Math.cos(u.scatterAng) * scatter + meleeJitX * inMelee;
        wy = -110 + u.oy + pKaracaPush * 35 * (1 - pHunyadiR) - rout * 350 + Math.sin(u.scatterAng) * scatter * 0.6 + meleeJitY * inMelee;
        moving = rout > 0.02 || inMelee > 0 || pHunyadiR > 0.1 ? 1.0 : 0.15;
        facing = rout > 0.05 ? 1 : -1;
        fallen = pHunyadiR > u.fallAt && u.id % 4 === 0;
      } else if (u.group === "janissary") {
        const pinch = pEncircle * (1 - pCrusRout * 0.4) * 0.18;
        const advance = pCrusRout * 105;
        wx = u.ox * (1 - pinch);
        wy = -95 + u.oy * (1 - pinch) + advance;
        moving = pEncircle > 0.05 && pEncircle < 0.95 ? 0.75 : pCrusRout > 0.05 ? 0.9 : 0.1;
        facing = u.ox >= 0 ? -1 : 1;
      } else if (u.group === "coja_hero") {
        wx = 42 - pEncircle * 34;
        wy = -72 + (1 - pEncircle) * 18;
        moving = pEncircle > 0.05 && pEncircle < 0.9 ? 1.0 : 0.15;
        facing = -1;
      } else if (u.group === "crus_left") {
        const bend = pKaracaPush * 45 * (1 - pHunyadiL);
        const flee = clamp01(pCrusRout * u.speedMul);
        const scatter = flee * 130 * u.scatterDist;
        wx = -430 + u.ox - pHunyadiL * 30 - flee * 240 + Math.cos(u.scatterAng) * scatter;
        wy = 175 + u.oy + bend - pHunyadiL * 245 + flee * 780 + Math.sin(u.scatterAng) * scatter * 0.5;
        moving = (pHunyadiL > 0.02 && pHunyadiL < 0.98) || flee > 0.02 ? 1.0 : 0.2;
        facing = flee > 0.05 ? -1 : 1;
        fallen = pCrusRout > u.fallAt * 0.7 && u.id % 5 === 0;
      } else if (u.group === "crus_right") {
        const flee = u.kind === "wagon" ? clamp01(pCrusRout * 0.18) : clamp01(pCrusRout * u.speedMul);
        const scatter = flee * 120 * u.scatterDist;
        wx = 430 + u.ox + pHunyadiR * 25 + flee * 220 + Math.cos(u.scatterAng) * scatter;
        wy = 175 + u.oy - pHunyadiR * (u.kind === "wagon" ? 115 : 240) + flee * 760;
        moving = (pHunyadiR > 0.02 && pHunyadiR < 0.98) || flee > 0.02 ? 1.0 : 0.15;
        facing = flee > 0.05 ? 1 : -1;
        fallen = u.kind !== "wagon" && pCrusRout > u.fallAt * 0.7 && u.id % 5 === 0;
      } else if (u.group === "king_guard") {
        const flee = clamp01(pCrusRout * u.speedMul);
        const inMelee = pKingCharge > 0.65 && flee < 0.2 ? 1 : 0;
        wx = u.ox * (1 - pKingCharge * 0.22) + (u.ox >= 0 ? 1 : -1) * flee * 260 + meleeJitX * inMelee;
        wy = 220 + u.oy - pKingCharge * 270 + flee * 680 + meleeJitY * inMelee;
        moving = (pKingCharge > 0.02 && pKingCharge < 0.98) || flee > 0.02 || inMelee > 0 ? 1.0 : 0.15;
        facing = u.ox >= 0 ? 1 : -1;
        fallen = pEncircle > u.fallAt && u.id % 2 === 0;
      } else if (u.group === "king_hero") {
        wx = 0;
        wy = 185 - pKingCharge * 263;
        moving = pKingCharge > 0.02 && pKingCharge < 0.98 ? 1.0 : 0.0;
        facing = 1;
        fallen = pEncircle > 0.42;
      }
      rendered.push({ u, wx, wy, moving, facing, fallen });
    }
    rendered.sort((a, b) => a.wy - b.wy);

    // Thick Dust Clouds & Battle Smoke Plumes
    const drawDust = (wx: number, wy: number, rad: number, alpha: number, dark = false) => {
      if (alpha <= 0.01) return;
      const pt = proj(wx, wy, 4);
      const g = ctx.createRadialGradient(pt.sx, pt.sy, 2, pt.sx, pt.sy, rad * pt.sc);
      g.addColorStop(0, dark ? `rgba(52, 42, 34, ${alpha})` : `rgba(218, 188, 140, ${alpha})`);
      g.addColorStop(1, dark ? "rgba(52, 42, 34, 0)" : "rgba(218, 188, 140, 0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(pt.sx, pt.sy, rad * pt.sc, 0, Math.PI * 2);
      ctx.fill();
    };
    drawDust(-450, -50, 145, Math.sin(prog(p, 0.04, 0.30) * Math.PI) * 0.58);
    drawDust(450, -50, 145, Math.sin(prog(p, 0.24, 0.44) * Math.PI) * 0.58);
    if (pKingCharge > 0.25 && pCrusRout < 0.7) {
      drawDust(0, -60, 165, 0.54 * Math.min(1, pKingCharge));
    }

    // Draw all 202 depth-sorted miniature soldiers!
    for (const r of rendered) {
      const pt = proj(r.wx, r.wy, 0);
      if (pt.sx < -140 || pt.sx > 2060 || pt.sy < -140 || pt.sy > 1220) continue;
      drawMiniSoldier(ctx, r.u.kind, r.u.side, pt.sx, pt.sy, pt.sc, f, r.u.phase, r.moving, r.facing, r.fallen);
    }

    // Flaming Overrun War Wagons + Rising Dark Smoke during Phase 5 Ottoman Counter-Attack!
    if (pCrusRout > 0.12) {
      const fireA = clamp01((pCrusRout - 0.12) * 3.0);
      for (const w of [-108, 0, 108]) {
        const wx = 455 + w;
        const wy = 138 + pCrusRout * 135;
        drawDust(wx + Math.sin(f * 0.08 + w) * 14, wy - 25, 58, 0.42 * fireA, true);
        const fp = proj(wx, wy, 14);
        ctx.save();
        ctx.globalAlpha = fireA * 0.92;
        const fh = (22 + Math.sin(f * 0.42 + w) * 8) * fp.sc;
        const fw = 12 * fp.sc;
        ctx.fillStyle = "#FF5722";
        ctx.beginPath();
        ctx.moveTo(fp.sx - fw, fp.sy);
        ctx.quadraticCurveTo(fp.sx, fp.sy - fh * 1.4, fp.sx + fw, fp.sy);
        ctx.closePath();
        ctx.fill();
        ctx.fillStyle = "#FFD670";
        ctx.beginPath();
        ctx.moveTo(fp.sx - fw * 0.5, fp.sy);
        ctx.quadraticCurveTo(fp.sx, fp.sy - fh * 0.9, fp.sx + fw * 0.5, fp.sy);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      }
    }

    // 3D Arcing Arrow Volleys (Early Skirmish Volleys + Massive 36-Arrow Janissary Storm!)
    const drawVolley = (count: number, alpha: number, srcFn: (a: number) => [number, number], dstFn: (a: number) => [number, number]) => {
      if (alpha <= 0.02) return;
      ctx.save();
      ctx.globalAlpha = alpha;
      for (let a = 0; a < count; a++) {
        const cyc = (f * 0.052 + a * 0.13) % 1;
        const [sx0, sy0] = srcFn(a);
        const [tx, ty] = dstFn(a);
        const curX = sx0 + (tx - sx0) * cyc;
        const curY = sy0 + (ty - sy0) * cyc;
        const curZ = Math.sin(cyc * Math.PI) * 125;
        const p1 = proj(curX, curY, curZ);
        const p0 = proj(curX - (tx - sx0) * 0.08, curY - (ty - sy0) * 0.08, Math.max(0, curZ - Math.cos(cyc * Math.PI) * 20));
        ctx.strokeStyle = "#3E2A14";
        ctx.lineWidth = 2.5 * p1.sc;
        ctx.beginPath();
        ctx.moveTo(p0.sx, p0.sy);
        ctx.lineTo(p1.sx, p1.sy);
        ctx.stroke();
        ctx.fillStyle = GOLD_BRIGHT;
        ctx.beginPath();
        ctx.arc(p1.sx, p1.sy, 2.8 * p1.sc, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    };
    if (pKaracaPush > 0.15 && pAnatRout < 0.3) {
      drawVolley(
        14,
        0.75 * (1 - pAnatRout * 3),
        (a) => [260 + (a * 17) % 120, -10 + (a % 3) * 20],
        (a) => [390 + (a * 23) % 120, 145 + (a % 4) * 22]
      );
    }
    if (pKingCharge > 0.18 && pCrusRout < 0.45) {
      const va = clamp01((pKingCharge - 0.18) * 3.5) * (1 - pCrusRout * 2.2);
      drawVolley(
        36,
        va,
        (a) => [(a % 2 === 0 ? -1 : 1) * (54 + (a * 19) % 92), -136 + (a % 4) * 16],
        (a) => [((a * 37) % 115) - 57, 30 - pKingCharge * 98 + ((a * 23) % 58)]
      );
    }

    // Sword Clash Sparks & King Fall Crimson Shockwave!
    const drawSparks = (wx: number, wy: number, intensity: number) => {
      if (intensity <= 0.02) return;
      const sp = proj(wx, wy, 14);
      ctx.save();
      ctx.translate(sp.sx, sp.sy);
      ctx.globalAlpha = intensity;
      for (let k = 0; k < 12; k++) {
        const ang = (k / 12) * Math.PI * 2 + f * 0.28;
        const len = (16 + ((f * 9 + k * 13) % 28)) * sp.sc;
        ctx.strokeStyle = k % 2 === 0 ? GOLD_BRIGHT : "#FF5A36";
        ctx.lineWidth = 3.2;
        ctx.beginPath();
        ctx.moveTo(Math.cos(ang) * 6, Math.sin(ang) * 6);
        ctx.lineTo(Math.cos(ang) * len, Math.sin(ang) * len);
        ctx.stroke();
      }
      ctx.restore();
    };
    drawSparks(-450, -35, Math.sin(prog(p, 0.05, 0.27) * Math.PI));
    drawSparks(450, -55, Math.sin(prog(p, 0.26, 0.40) * Math.PI));
    if (pEncircle > 0.20 && pEncircle < 0.95) {
      drawSparks(0, -76, Math.sin(prog(pEncircle, 0.20, 0.95) * Math.PI));
    }
    if (pCrusRout > 0.01 && pCrusRout < 0.35) {
      const kP = proj(0, -78, 12);
      const rT = prog(pCrusRout, 0.01, 0.35);
      ctx.save();
      ctx.strokeStyle = `rgba(255, 58, 58, ${(1 - rT) * 0.95})`;
      ctx.lineWidth = 8 * (1 - rT * 0.5);
      ctx.beginPath();
      ctx.arc(kP.sx, kP.sy, (30 + rT * 185) * kP.sc, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // Howling Diagonal Battlefield Wind Streaks!
    ctx.save();
    ctx.strokeStyle = "rgba(244, 224, 182, 0.24)";
    ctx.lineWidth = 2.2;
    for (let i = 0; i < 20; i++) {
      const sx = ((i * 197 + f * 12) % 2160) - 120;
      const sy = (i * 63 + Math.sin(f * 0.04 + i) * 18) % 1080;
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(sx + 115, sy + 18);
      ctx.stroke();
    }
    ctx.restore();

    // Fluttering Division War Banners Tracking Each Army!
    const bOL = proj(-435 - pAnatRout * 480, -160 - pAnatRout * 240, 20);
    drawBanner(ctx, bOL.sx, bOL.sy, bOL.sc, f, "ottoman", "KARACA BEY", pAnatRout > 0.15 ? "KILLED · WING ROUTS!" : "ANATOLIAN SIPAHIS", 1 - pAnatRout * 0.85);

    const bOR = proj(435 + pRumRout * 480, -160 - pRumRout * 240, 20);
    drawBanner(ctx, bOR.sx, bOR.sy, bOR.sc, f, "ottoman", "ŞİHABEDDİN PASHA", pRumRout > 0.15 ? "WING SHATTERED!" : "RUMELIAN SIPAHIS", 1 - pRumRout * 0.85);

    const bJan = proj(0, -182 + pCrusRout * 85, 22);
    drawBanner(ctx, bJan.sx, bJan.sy, bJan.sc, f, "ottoman", "JANISSARY SQUARE", pCrusRout > 0.08 ? "COUNTER-ATTACK!" : pEncircle > 0.45 ? "COJA HIZIR STRIKES!" : "HOLDING FAST", 1.0);

    const bCL = proj(-430 - pHunyadiL * 30 - pCrusRout * 200, 125 - pHunyadiL * 235 + pCrusRout * 560, 20);
    drawBanner(ctx, bCL.sx, bCL.sy, bCL.sc, f, "crusader", "JOHN HUNYADI", pCrusRout > 0.08 ? "RESCUE FAILS · ROUT!" : pRumRout > 0.4 ? "FLANKS WON!" : "COUNTERSTROKE", 1 - pCrusRout * 0.78);

    const bCR = proj(430 + pHunyadiR * 25 + pCrusRout * 200, 125 - pHunyadiR * 225 + pCrusRout * 540, 20);
    drawBanner(ctx, bCR.sx, bCR.sy, bCR.sc, f, "crusader", "WAGENBURG FLANK", pCrusRout > 0.08 ? "OVERRUN & BURNING!" : "WAR WAGONS", 1 - pCrusRout * 0.82);

    const bKing = proj(0, 130 - pKingCharge * 250, 26);
    drawBanner(ctx, bKing.sx, bKing.sy, bKing.sc, f, "crusader", "KING WLADYSLAW III", pEncircle > 0.42 ? "KILLED · HEAD ON PIKE!" : pKingCharge > 0.1 ? "RECKLESS CHARGE!" : "ROYAL RESERVE", pEncircle > 0.42 ? 1 - pCrusRout * 0.75 : 1);
  }, [f, p, camX, camY, camZoom, tilt, pKaracaPush, pHunyadiL, pAnatRout, pHunyadiR, pRumRout, pKingCharge, pEncircle, pCrusRout]);

  // Live Battle Momentum Meter (Crusader % swinging 42% -> 84% -> 0% Ottoman Victory!)
  const crusMom = Math.round(
    interpolate(p, [0, 0.10, 0.28, 0.44, 0.62, 0.78, 0.92], [38, 32, 66, 84, 72, 16, 4], { extrapolateRight: "clamp" })
  );

  const phaseLabel =
    pCrusRout > 0.05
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

      {/* Live Battle Momentum Meter (top-right during 3D battle!) */}
      <div
        style={{
          position: "absolute",
          right: 54,
          top: 44,
          background: "rgba(14, 16, 22, 0.92)",
          border: `2px solid ${GOLD}`,
          borderRadius: 10,
          padding: "12px 22px",
          width: 390,
          boxShadow: "0 10px 28px rgba(0,0,0,0.55)",
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "Arial, sans-serif", fontWeight: 900, fontSize: 15, letterSpacing: 1.5, marginBottom: 8 }}>
          <span style={{ color: "#FF7B7B" }}>CRUSADERS {crusMom}%</span>
          <span style={{ color: "#4EE09E" }}>OTTOMANS {100 - crusMom}%</span>
        </div>
        <div style={{ display: "flex", height: 14, borderRadius: 6, overflow: "hidden", border: `1.5px solid ${INK}`, background: "#232730" }}>
          <div style={{ width: `${crusMom}%`, background: CRUSADER_LIGHT }} />
          <div style={{ width: `${100 - crusMom}%`, background: OTTOMAN_LIGHT }} />
        </div>
      </div>

      {/* Bottom Phase Callout Pill */}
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

      {/* Battle Cutaway 1: Massive Ottoman vs Crusader Cavalry Clash Oil Painting */}
      <FullPlateCutaway
        src="p15_sipahi_cavalry.jpg"
        f={f}
        startF={Math.round(dur * 0.105)}
        endF={Math.round(dur * 0.195)}
        kicker="HUNYADI'S COUNTERSTROKE  ·  CLOSE-QUARTERS MELEE"
        title="KARACA BEY FALLS ON THE ANATOLIAN WING"
        subtitle="Heavy Hungarian knights smash across the dusty plain, killing the Ottoman wing commander."
        panX={[-20, 22]}
        panY={[6, -8]}
        zoom={[1.04, 1.14]}
        accent={CRUSADER}
      />

      {/* Battle Cutaway 1b: 16th-c. Hunername Topkapi Manuscript of Ottoman Horsemen & Murad II */}
      <FullPlateCutaway
        src="p29_janissary_archers.jpg"
        f={f}
        startF={Math.round(dur * 0.345)}
        endF={Math.round(dur * 0.425)}
        kicker="16TH-CENTURY OTTOMAN HÜNERNAME MANUSCRIPT"
        title="MURAD HELD INSIDE THE SQUARE"
        subtitle="Chronicles say Murad briefly turned his horse to retreat before commanders seized his reins."
        panX={[-16, 18]}
        panY={[6, -6]}
        zoom={[1.04, 1.13]}
        accent={OTTOMAN}
      />

      {/* Don Explains History Signature: Dual-Tone Contrast Punchline + Slammed Stamps + Telestrator Oval! */}
      <SlamStamp
        text="FLANKS SHATTERED"
        f={f}
        startF={Math.round(dur * 0.295)}
        endF={Math.round(dur * 0.345)}
        x={960}
        y={250}
        rotate={-6}
        color={GOLD_BRIGHT}
        size={58}
      />
      <DualTonePunchline
        topText="VICTORY IN SIGHT..."
        bottomText="...NOW A TRAP"
        f={f}
        startF={Math.round(dur * 0.56)}
        twistF={Math.round(dur * 0.615)}
        endF={Math.round(dur * 0.665)}
      />
      <TelestratorOval
        cx={960}
        cy={465}
        rx={265}
        ry={155}
        label="IRON JAWS SNAP SHUT"
        f={f}
        startF={Math.round(dur * 0.61)}
        endF={Math.round(dur * 0.665)}
      />
      <SlamStamp
        text="KING FALLS"
        f={f}
        startF={Math.round(dur * 0.725)}
        endF={Math.round(dur * 0.78)}
        x={1380}
        y={260}
        rotate={-8}
        size={64}
      />

      {/* Battle Cutaway 2: Stanisław Chlebowski's 1879 Painting — Death of King Władysław III at Varna! */}
      <FullPlateCutaway
        src="p16_varna_climax.jpg"
        f={f}
        startF={Math.round(dur * 0.665)}
        endF={Math.round(dur * 0.782)}
        kicker="STANISŁAW CHLEBOWSKI (1879)  ·  BATTLE OF VARNA"
        title="THE FALL OF KING WŁADYSŁAW III"
        subtitle="Unhorsed in the mud and stakes, the twenty-year-old king is struck down by veteran Janissary Coja Hızır."
        panX={[18, -20]}
        panY={[-8, 8]}
        zoom={[1.04, 1.14]}
        accent="#9E1B1B"
      />

      {/* Battle Cutaway 3: Ottoman Illuminated Battle Panorama (The Rout & Cardinal Cesarini's Death) */}
      <FullPlateCutaway
        src="p17_varna_rout.jpg"
        f={f}
        startF={Math.round(dur * 0.875)}
        endF={Math.round(dur * 0.962)}
        kicker="DISINTEGRATION ACROSS THE FIELD & MARSHES"
        title="THE CRUSADE SHATTERS — CESARINI KILLED"
        subtitle="Hunyadi's desperate rescue fails; Cardinal Cesarini dies in the chaotic flight toward the Danube."
        panX={[-18, 18]}
        panY={[6, -6]}
        zoom={[1.04, 1.13]}
        accent={OTTOMAN}
      />

      {/* Cinematic Letterbox Bars sliding in during the Death of King Wladyslaw! */}
      <LetterboxBars active={easeIO(prog(p, 0.64, 0.68)) * (1 - easeIO(prog(p, 0.78, 0.82)))} />

      <CornerBadge text="NOVEMBER 10, 1444  ·  THE BATTLE OF VARNA" f={f} dur={dur} />
    </AbsoluteFill>
  );
};

// =========================================================================
// CHAPTER 7: FOUR CENTURIES DECIDED IN ONE AFTERNOON + 16s YOUTUBE END SCREEN
// Visual rhythm:
//   0.00..0.255: Detailed 3D Balkans Map (Murad II returns -> 19yo Mehmed II returns in 1451)
//   0.255..0.440: Full Plate -> FAUSTO ZONARO'S MEHMED II ENTERING CONSTANTINOPLE (1453)!
//   0.440..0.585: Back to Detailed 3D Expansion Map (Serbia 1459, Bosnia 1463, Mohacs 1526!)
//   0.585..0.740: Full Plate -> BAROQUE PANORAMA OF OTTOMAN HUNGARY & THE DANUBE!
//   0.740..endScreen: Final 3D Empire Map Pull-Back -> 16s UNBURIED YouTube End Screen!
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

  const p1453 = easeIO(prog(p, 0.22, 0.44));
  const p1459 = easeIO(prog(p, 0.44, 0.56));
  const p1463 = easeIO(prog(p, 0.52, 0.64));
  const p1526 = easeIO(prog(p, 0.60, 0.80));

  const yearDisplay =
    p >= 0.72
      ? 1526
      : p >= 0.56
        ? 1463
        : p >= 0.46
          ? 1459
          : p >= 0.30
            ? 1453
            : Math.round(interpolate(p, [0, 0.30], [1444, 1453]));

  const camX = interpolate(p, [0, 0.35, 0.65, 1], [150, 220, -180, -140]);
  const camY = interpolate(p, [0, 0.35, 0.65, 1], [60, 165, -70, -40]);
  const camZoom = interpolate(p, [0, 0.38, 0.68, 1], [1.06, 1.24, 1.02, 0.98]);
  const tilt = interpolate(p, [0, 0.5, 1], [0.42, 0.46, 0.40]);

  useLayoutEffect(() => {
    if (endOp > 0.98) return;
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    drawBalkansMap3D(ctx, proj, false, false, f);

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

    shadeRegion([[-280, -170], [260, -180], [270, 210], [80, 310], [-200, 240]], 0.9);
    shadeRegion([[260, 145], [345, 180], [340, 240], [240, 240]], p1453);
    shadeRegion([[-560, -215], [-290, -185], [-270, 25], [-550, 15]], p1459);
    shadeRegion([[-760, -165], [-555, -185], [-545, 40], [-740, 60]], p1463);
    shadeRegion([[-820, -420], [-360, -390], [-360, -205], [-790, -180]], p1526);

    if (p1453 > 0.04) drawTacticalArrow(ctx, [[125, 145], [225, 185], [305, 210]], p1453, GOLD_BRIGHT, "#0B3826", 11, proj, 0.92);
    if (p1459 > 0.04) drawTacticalArrow(ctx, [[-120, -40], [-280, -85], [-435, -105]], p1459, OTTOMAN_LIGHT, "#0B3826", 11, proj, 0.9);
    if (p1463 > 0.04) drawTacticalArrow(ctx, [[-435, -105], [-545, -80], [-655, -65]], p1463, OTTOMAN_LIGHT, "#0B3826", 10, proj, 0.9);
    if (p1526 > 0.04) drawTacticalArrow(ctx, [[-450, -145], [-530, -245], [-610, -325]], p1526, GOLD_BRIGHT, "#0B3826", 12, proj, 0.94);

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

    if (p1459 > 0.05) {
      const advPath: [number, number][] = [[-220, -60], [-435, -105], [-610, -325]];
      const ap = samplePath(advPath, clamp01(p1459 * 0.45 + p1526 * 0.55));
      drawArmyColumn(ctx, ap.x, ap.y, "ottoman", 24, false, -1, p1526 < 0.95 ? 0.95 : 0.15, f, proj, "OTTOMAN EMPIRE", "400+ YEARS IN THE BALKANS", 1);
    }
  }, [f, p, endOp, camX, camY, camZoom, tilt, p1453, p1459, p1463, p1526]);

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />

      {/* Cutaway 1: Fausto Zonaro's Entry of Mehmed II into Constantinople (May 1453) */}
      <FullPlateCutaway
        src="p18_constantinople_1453.jpg"
        f={f}
        startF={Math.round(mapDur * 0.255)}
        endF={Math.round(mapDur * 0.460)}
        kicker="MAY 29, 1453  ·  NINE YEARS AFTER VARNA"
        title="MEHMED II CONQUERS CONSTANTINOPLE"
        subtitle="The twelve-year-old boy who ordered his father back to war returns at nineteen to end the Byzantine Empire."
        panX={[-16, 18]}
        panY={[8, -8]}
        zoom={[1.03, 1.13]}
        accent={OTTOMAN}
      />

      {/* Cutaway 2: Sweeping Baroque Panorama of Ottoman Hungary & The Danube */}
      <FullPlateCutaway
        src="p19_mohacs_1526.jpg"
        f={f}
        startF={Math.round(mapDur * 0.590)}
        endF={Math.round(mapDur * 0.770)}
        kicker="1459 SERBIA · 1463 BOSNIA · 1526 HUNGARY"
        title="FOUR CENTURIES OF OTTOMAN EUROPE"
        subtitle="From the Black Sea nearly to the gates of Vienna — decided by one afternoon outside Varna."
        panX={[20, -20]}
        panY={[-6, 8]}
        zoom={[1.03, 1.12]}
        accent={GOLD}
      />

      <SlamStamp
        text="400+ YEARS"
        f={f}
        startF={Math.round(mapDur * 0.77)}
        endF={Math.round(mapDur * 0.92)}
        x={960}
        y={255}
        rotate={-6}
        color={GOLD_BRIGHT}
        size={64}
      />
      <LetterboxBars active={easeIO(prog(p, 0.25, 0.28)) * (1 - easeIO(prog(p, 0.45, 0.48)))} />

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

      {/* CRISP 16-SECOND YOUTUBE END SCREEN */}
      {endOp > 0.01 && (
        <AbsoluteFill
          style={{
            opacity: endOp,
            background: "radial-gradient(circle at 50% 42%, #241D16 0%, #0D0B09 100%)",
          }}
        >
          <div style={{ position: "absolute", top: 76, left: 0, right: 0, textAlign: "center" }}>
            <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 22, letterSpacing: 6 }}>
              UNBURIED · TRUE HISTORY DOCUMENTARIES
            </div>
            <div style={{ color: CREAM, fontFamily: "Georgia, serif", fontWeight: 900, fontSize: 56, marginTop: 10 }}>
              MORE TRUE STORIES
            </div>
          </div>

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
