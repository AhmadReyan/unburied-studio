import React, { useLayoutEffect, useRef } from "react";
import { AbsoluteFill, interpolate, spring, useVideoConfig } from "remotion";
import {
  CREAM,
  CRUSADER,
  CRUSADER_LIGHT,
  GOLD,
  GOLD_BRIGHT,
  INK,
  INK_SOFT,
  OTTOMAN,
  OTTOMAN_LIGHT,
  SERBIA,
  VENICE,
  clamp01,
  drawArmyColumn,
  drawBalkansMap3D,
  drawFortress,
  drawGalley,
  drawMiniSoldier,
  drawTacticalArrow,
  easeIO,
  easeOut,
  mulberry32,
  prog,
  project3D,
  samplePath,
} from "./primitives";

// Shared compact corner date/location badge
export const CornerBadge: React.FC<{ text: string; f: number; dur: number }> = ({ text, f, dur }) => {
  const pIn = easeOut(prog(f, 8, 22));
  const pOut = 1 - easeOut(prog(f, dur - 14, dur));
  const op = Math.min(pIn, pOut);
  if (op <= 0.01) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: 56,
        top: 44,
        opacity: op,
        transform: `translateX(${-22 * (1 - pIn)}px)`,
        background: "rgba(18, 20, 26, 0.90)",
        border: `2px solid ${GOLD}`,
        borderLeft: `9px solid ${GOLD}`,
        borderRadius: 10,
        padding: "12px 26px",
        color: CREAM,
        fontFamily: "Arial, sans-serif",
        fontWeight: 800,
        fontSize: 26,
        letterSpacing: 1.5,
        boxShadow: "0 10px 28px rgba(0,0,0,0.48)",
      }}
    >
      {text}
    </div>
  );
};

// =========================================================================
// CHAPTER 1: THE TORN TREATY ON A SPEAR (Live 3D Preview + Torn Treaty Hook)
// =========================================================================
export const Chapter1Hook: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const { fps } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const p = f / Math.max(1, dur);
  // 0.00..0.34: Live 3D Varna mud plain with Janissaries, torn treaty spear & Crusader knights facing off
  // 0.30..0.72: Dramatic Torn Peace of Szeged parchment + iron spear overlay
  // 0.68..1.00: Pull-back to 3D army standoff + 3 staggering mistakes callout strip
  const treatyIn = easeOut(prog(p, 0.28, 0.34));
  const treatyOut = 1 - easeIO(prog(p, 0.66, 0.72));
  const treatyOp = Math.min(treatyIn, treatyOut);
  const tearP = easeIO(prog(p, 0.44, 0.51));
  const spearP = easeOut(prog(p, 0.46, 0.54));
  const mistakesP = easeOut(prog(p, 0.72, 0.79));

  const camX = interpolate(p, [0, 0.32, 0.72, 1], [-80, 0, 40, 0]);
  const camY = interpolate(p, [0, 0.32, 0.72, 1], [65, -20, 40, 10]);
  const camZoom = interpolate(p, [0, 0.32, 0.72, 1], [1.06, 1.24, 1.0, 1.08]);
  const tilt = interpolate(p, [0, 0.5, 1], [0.50, 0.54, 0.48]);

  useLayoutEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;

    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    // Muddy Varna autumn plain gradient
    const bgG = ctx.createLinearGradient(0, 0, 0, 1080);
    bgG.addColorStop(0, "#9E8357");
    bgG.addColorStop(0.5, "#C7AF84");
    bgG.addColorStop(1, "#A88D62");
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

    // Franga plateau hills, Black Sea east, Lake Varna marshes south-west
    drawPoly([[-1300, -700], [1300, -700], [1300, -290], [450, -255], [0, -280], [-520, -250], [-1300, -290]], "#8F734A", "#564125", 3);
    drawPoly([[740, -700], [1400, -700], [1400, 750], [700, 750], [770, 120], [720, -220]], "#1D3847", INK, 4);
    drawPoly([[-1300, 320], [-520, 330], [-140, 405], [220, 480], [360, 750], [-1300, 750]], "#22424F", INK, 4);

    // Fortified Janissary square trench & stakes
    drawPoly([[-180, -210], [180, -210], [180, -10], [-180, -10]], "rgba(20,107,72,0.24)", OTTOMAN, 4);
    for (let sx = -168; sx <= 168; sx += 24) {
      for (const sy of [-205, -14]) {
        const b = proj(sx, sy, 0);
        const t = proj(sx, sy + (sy > -100 ? 12 : -12), 18);
        ctx.strokeStyle = "#4A311B";
        ctx.lineWidth = 3 * b.sc;
        ctx.beginPath();
        ctx.moveTo(b.sx, b.sy);
        ctx.lineTo(t.sx, t.sy);
        ctx.stroke();
      }
    }

    // Miniature Ottoman armies forming up in the north
    const sway = Math.sin(f * 0.04) * 8;
    drawArmyColumn(ctx, -450 + sway, -125, "ottoman", 20, false, 1, 0.25, f, proj, "ANATOLIAN SIPAHIS", "OTTOMAN RIGHT", 0.96);
    drawArmyColumn(ctx, 440 - sway, -125, "ottoman", 20, false, -1, 0.25, f, proj, "RUMELIAN SIPAHIS", "OTTOMAN LEFT", 0.96);
    drawArmyColumn(ctx, 0, -110, "ottoman", 28, false, 1, 0.15, f, proj, "JANISSARY GUARD", "SULTAN MURAD II", 1.0);

    // Iconic tall iron lance with torn fluttering treaty right in front of the Janissary square!
    const lanceP = proj(0, -16, 0);
    ctx.save();
    ctx.translate(lanceP.sx, lanceP.sy);
    ctx.scale(lanceP.sc * 1.15, lanceP.sc * 1.15);
    const flutter = Math.sin(f * 0.16) * 6;
    ctx.strokeStyle = "#2E2014";
    ctx.lineWidth = 4.5;
    ctx.beginPath();
    ctx.moveTo(0, 4);
    ctx.lineTo(0, -105);
    ctx.stroke();
    // Steel tip
    ctx.fillStyle = "#D4DCE3";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(0, -124);
    ctx.lineTo(-6, -102);
    ctx.lineTo(6, -102);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // Torn fluttering Peace of Szeged parchment nailed to the spear!
    ctx.fillStyle = "#F4E5C0";
    ctx.strokeStyle = "#593E23";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(2, -98);
    ctx.quadraticCurveTo(28, -102 + flutter, 52, -90 - flutter * 0.4);
    ctx.lineTo(42, -78 + flutter * 0.3);
    ctx.lineTo(54, -68 - flutter * 0.5);
    ctx.quadraticCurveTo(26, -64 + flutter * 0.4, 2, -66);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // Red wax seal dot on parchment
    ctx.fillStyle = CRUSADER;
    ctx.beginPath();
    ctx.arc(22, -80 + flutter * 0.25, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Miniature Crusader armies facing the spear from the south!
    const crusAdv = easeOut(prog(p, 0.05, 0.28)) * 45;
    drawArmyColumn(ctx, -400, 210 - crusAdv, "crusader", 18, false, 1, p < 0.28 ? 0.9 : 0.2, f, proj, "HUNYADI'S KNIGHTS", "HUNGARY & WALLACHIA", 0.98);
    drawArmyColumn(ctx, 0, 235 - crusAdv, "crusader", 16, false, 1, p < 0.28 ? 0.9 : 0.2, f, proj, "KING WLADYSLAW III", "20,000 CRUSADERS", 1.0);
    drawArmyColumn(ctx, 400, 210 - crusAdv, "crusader", 14, true, -1, p < 0.28 ? 0.9 : 0.2, f, proj, "WAGENBURG FLANK", "WAR WAGONS", 0.98);

    // Subtle tension arrows pointing toward the center in closing third
    if (p > 0.72) {
      const tp = easeIO(prog(p, 0.74, 0.92));
      drawTacticalArrow(ctx, [[0, 155], [0, 80], [0, 10]], tp, CRUSADER_LIGHT, "#420D0D", 10, proj, 0.72);
      drawTacticalArrow(ctx, [[-380, 145], [-420, 40], [-440, -55]], tp, CRUSADER_LIGHT, "#420D0D", 9, proj, 0.65);
    }

    // Blowing autumn dust streaks across plain
    ctx.save();
    ctx.strokeStyle = "rgba(240, 220, 180, 0.22)";
    ctx.lineWidth = 2;
    for (let i = 0; i < 16; i++) {
      const sx = ((i * 217 + f * 7) % 2100) - 90;
      const sy = (i * 93) % 1080;
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(sx + 95, sy + 12);
      ctx.stroke();
    }
    ctx.restore();
  }, [f, p, camX, camY, camZoom, tilt]);

  const scrollIn = spring({ frame: Math.max(0, f - Math.round(dur * 0.28)), fps, config: { damping: 14, stiffness: 80 } });
  const tearOffset = tearP * 78;
  const rot = tearP * 4.6;

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />

      {/* Dramatic Torn Treaty Parchment + Iron Spear Overlay (mid-chapter hook) */}
      {treatyOp > 0.01 && (
        <AbsoluteFill
          style={{
            opacity: treatyOp,
            background: "radial-gradient(circle at 50% 45%, rgba(36,26,18,0.86) 0%, rgba(14,10,7,0.94) 100%)",
          }}
        >
          <svg width={1920} height={1080} viewBox="0 0 1920 1080">
            <defs>
              <linearGradient id="ch1Parch" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stopColor="#F0E1BE" />
                <stop offset="100%" stopColor="#D3B680" />
              </linearGradient>
              <clipPath id="ch1L">
                <polygon points="0,0 960,0 946,160 976,260 944,390 972,520 942,650 974,770 950,900 960,1080 0,1080" />
              </clipPath>
              <clipPath id="ch1R">
                <polygon points="960,0 1920,0 1920,1080 960,1080 950,900 974,770 942,650 972,520 944,390 976,260 946,160" />
              </clipPath>
            </defs>

            {/* Diagonal Iron Lance sliding behind torn parchment */}
            <g opacity={spearP} transform={`translate(${(1 - spearP) * -420}, ${(1 - spearP) * 260})`}>
              <line x1={230} y1={935} x2={1575} y2={195} stroke="#4A3524" strokeWidth={24} strokeLinecap="round" />
              <line x1={230} y1={935} x2={1575} y2={195} stroke="#78583D" strokeWidth={8} strokeLinecap="round" />
              <polygon points="1548,210 1742,104 1592,258 1562,230" fill="#D4DCE3" stroke="#1C2228" strokeWidth={4} />
            </g>

            {[
              { clip: "url(#ch1L)", dx: -tearOffset, dy: tearP * 18, deg: -rot },
              { clip: "url(#ch1R)", dx: tearOffset, dy: tearP * 28, deg: rot },
            ].map((half, idx) => (
              <g
                key={idx}
                clipPath={half.clip}
                transform={`translate(${half.dx}, ${half.dy + (1 - scrollIn) * 70}) rotate(${half.deg} 960 540)`}
              >
                <rect x={410} y={185} width={1100} height={680} rx={16} fill="url(#ch1Parch)" stroke={INK} strokeWidth={7} />
                <rect x={436} y={211} width={1048} height={628} rx={8} fill="none" stroke="#8C6B43" strokeWidth={3} />
                <text x={960} y={304} textAnchor="middle" fill={INK_SOFT} fontSize={30} fontWeight="bold" fontFamily="Georgia, serif" letterSpacing={5}>
                  AUGUST 15, 1444  ·  TEN-YEAR PEACE TREATY
                </text>
                <text x={960} y={392} textAnchor="middle" fill={INK} fontSize={76} fontWeight="bold" fontFamily="Georgia, serif" letterSpacing={3}>
                  PEACE OF SZEGED
                </text>
                <line x1={610} y1={424} x2={1310} y2={424} stroke={CRUSADER} strokeWidth={5} />
                <text x={960} y={495} textAnchor="middle" fill={INK} fontSize={34} fontFamily="Georgia, serif">
                  Sworn on the Gospels — Broken Within Weeks
                </text>
                <circle cx={960} cy={705} r={66} fill={CRUSADER} stroke="#591212" strokeWidth={6} />
                <circle cx={960} cy={705} r={50} fill="none" stroke={GOLD_BRIGHT} strokeWidth={3} strokeDasharray="6 4" />
                <text x={960} y={719} textAnchor="middle" fill={GOLD_BRIGHT} fontSize={36} fontWeight="bold" fontFamily="Georgia, serif">
                  1444
                </text>
              </g>
            ))}

            {tearP > 0.02 && tearP < 0.85 && (
              <polyline
                points="960,180 946,280 976,380 944,500 972,620 942,740 960,875"
                fill="none"
                stroke={GOLD_BRIGHT}
                strokeWidth={10 * (1 - tearP)}
                opacity={(1 - tearP) * 0.9}
              />
            )}
          </svg>
        </AbsoluteFill>
      )}

      {/* Three Staggering Mistakes strip at end of Chapter 1 */}
      {mistakesP > 0.01 && (
        <div
          style={{
            position: "absolute",
            bottom: 54,
            left: 0,
            right: 0,
            display: "flex",
            justifyContent: "center",
            gap: 26,
            opacity: mistakesP,
            transform: `translateY(${24 * (1 - mistakesP)}px)`,
          }}
        >
          {[
            { num: "MISTAKE 1", title: "A BROKEN OATH", sub: "Papal absolution voids the truce", col: CRUSADER, at: 0.74 },
            { num: "MISTAKE 2", title: "A CHRISTIAN BRIBE", sub: "1 gold coin per Ottoman soldier", col: GOLD, at: 0.81 },
            { num: "MISTAKE 3", title: "A RECKLESS CHARGE", sub: "A 20-year-old king ignores Hunyadi", col: OTTOMAN, at: 0.88 },
          ].map((c, i) => {
            const on = p >= c.at;
            return (
              <div
                key={i}
                style={{
                  background: on ? "rgba(16,18,24,0.93)" : "rgba(16,18,24,0.50)",
                  border: `2px solid ${on ? GOLD : "#554B3E"}`,
                  borderTop: `8px solid ${c.col}`,
                  borderRadius: 10,
                  padding: "14px 30px",
                  minWidth: 380,
                  textAlign: "center",
                  opacity: on ? 1 : 0.35,
                  transform: `scale(${on ? 1 : 0.96})`,
                }}
              >
                <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 17, letterSpacing: 2 }}>
                  {c.num}
                </div>
                <div style={{ color: CREAM, fontFamily: "Arial, sans-serif", fontWeight: 900, fontSize: 27, marginTop: 2 }}>
                  {c.title}
                </div>
                <div style={{ color: "#D9CCA9", fontFamily: "Arial, sans-serif", fontWeight: 600, fontSize: 19, marginTop: 4 }}>
                  {c.sub}
                </div>
              </div>
            );
          })}
        </div>
      )}

      <CornerBadge text="NOVEMBER 10, 1444  ·  VARNA, BLACK SEA" f={f} dur={dur} />
    </AbsoluteFill>
  );
};

// =========================================================================
// CHAPTER 2: THE WINTER WAR & THE BOY SULTAN (1443–1444 Long Campaign)
// =========================================================================
const SNOWFLAKES = (() => {
  const rng = mulberry32(14431212);
  return Array.from({ length: 130 }, () => ({
    x0: rng() * 1920,
    y0: rng() * 1080,
    vx: -1.4 - rng() * 2.2,
    vy: 2.2 + rng() * 2.8,
    r: 1.8 + rng() * 3.0,
    ph: rng() * 6.28,
  }));
})();

export const Chapter2WinterWar: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const p = f / Math.max(1, dur);

  // Story phases across Chapter 2 (~117s)
  const pNisMarch = easeIO(prog(p, 0.08, 0.28));     // Hunyadi + Brankovic cross Danube -> smash Nis
  const pSofiaMarch = easeIO(prog(p, 0.28, 0.42));   // Push on -> capture Sofia!
  const pZlatitsa = easeIO(prog(p, 0.42, 0.56));     // Blocked in snowy Zlatitsa Pass by Murad II
  const pRetreat = easeIO(prog(p, 0.56, 0.68));      // Retreat west + Kunovica ambush!
  const pTreaty = easeOut(prog(p, 0.68, 0.80));      // Peace of Szeged -> Serbia + 24 forts restored!
  const pAbdicate = easeIO(prog(p, 0.80, 0.96));     // Murad rides to Manisa; 12yo Mehmed crowned at Edirne

  const winterMode = p < 0.66;
  const camX = interpolate(p, [0, 0.35, 0.65, 0.85, 1], [-360, -240, -180, 140, 260]);
  const camY = interpolate(p, [0, 0.35, 0.65, 0.85, 1], [-120, -40, -60, 110, 165]);
  const camZoom = interpolate(p, [0, 0.42, 0.68, 0.90, 1], [1.02, 1.18, 1.04, 1.14, 1.18]);
  const tilt = interpolate(p, [0, 0.5, 1], [0.42, 0.48, 0.44]);

  useLayoutEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    drawBalkansMap3D(ctx, proj, winterMode, false);

    // Highlight restored Serbian territory in royal blue once Peace of Szeged is ratified!
    if (pTreaty > 0.05) {
      ctx.save();
      ctx.beginPath();
      const serbPts: [number, number][] = [
        [-540, -210], [-360, -190], [-310, -70], [-420, 20], [-560, -25], [-590, -135],
      ];
      serbPts.forEach(([x, y], i) => {
        const pt = proj(x, y, 0);
        if (i === 0) ctx.moveTo(pt.sx, pt.sy);
        else ctx.lineTo(pt.sx, pt.sy);
      });
      ctx.closePath();
      ctx.fillStyle = `rgba(59, 89, 152, ${0.26 * pTreaty})`;
      ctx.fill();
      ctx.strokeStyle = `rgba(59, 89, 152, ${0.75 * pTreaty})`;
      ctx.lineWidth = 4;
      ctx.stroke();
      ctx.restore();
    }

    // Campaign arrows (curved with crisp arrowheads!)
    const longPath: [number, number][] = [
      [-510, -225], [-430, -145], [-340, -90], [-220, -65], [-125, -48],
    ];
    const marchProg = pNisMarch * 0.52 + pSofiaMarch * 0.30 + pZlatitsa * 0.18;
    const arrowFade = 1 - pTreaty * 0.75;
    if (arrowFade > 0.05) {
      drawTacticalArrow(ctx, longPath, marchProg, CRUSADER_LIGHT, "#420D0D", 11, proj, 0.9 * arrowFade);
    }

    // Retreat arrow back toward Belgrade during winter retreat & Kunovica ambush
    const retPath: [number, number][] = [
      [-125, -48], [-235, -80], [-355, -120], [-495, -215],
    ];
    if (pRetreat > 0.04 && pAbdicate < 0.4) {
      drawTacticalArrow(ctx, retPath, pRetreat, "#D67A28", "#472508", 9, proj, 0.85 * (1 - pAbdicate * 2));
    }

    // Murad's retirement journey across Anatolia to Manisa!
    const retirePath: [number, number][] = [
      [110, 145], [220, 230], [310, 305], [345, 425], [315, 515],
    ];
    if (pAbdicate > 0.03) {
      drawTacticalArrow(ctx, retirePath, pAbdicate, GOLD_BRIGHT, "#4A360D", 9, proj, 0.9);
    }

    // Fortresses flipping ownership dynamically as cities are conquered or restored!
    const nisOwner = pTreaty > 0.35 ? "serbian" : pNisMarch > 0.82 ? "crusader" : "ottoman";
    const sofiaOwner = pRetreat > 0.45 ? "ottoman" : pSofiaMarch > 0.82 ? "crusader" : "ottoman";
    const belgradeOwner = pTreaty > 0.2 ? "serbian" : "crusader";

    const forts: { x: number; y: number; name: string; owner: "ottoman" | "crusader" | "serbian" | "neutral"; major: boolean }[] = [
      { x: -515, y: -235, name: "BELGRADE", owner: belgradeOwner, major: true },
      { x: -340, y: -90, name: "NIŠ", owner: nisOwner, major: false },
      { x: -220, y: -65, name: "SOFIA", owner: sofiaOwner, major: true },
      { x: -115, y: -48, name: "ZLATITSA PASS", owner: "ottoman", major: false },
      { x: 110, y: 145, name: "EDIRNE", owner: "ottoman", major: true },
      { x: 315, y: 515, name: "MANISA", owner: "ottoman", major: true },
    ];
    for (const ft of forts) {
      const fp = proj(ft.x, ft.y, 0);
      drawFortress(ctx, fp.sx, fp.sy, fp.sc, ft.name, ft.owner, ft.major);
    }

    // ACTUAL MINIATURE ANIMATED ARMIES (ZERO PLACARDS!)
    // 1. Hunyadi + Wladyslaw Crusader Knight & War Wagon Column
    let crusX = -510, crusY = -225, crusFacing = 1, crusMoving = 0.2;
    if (pRetreat <= 0.01) {
      const sp = samplePath(longPath, marchProg);
      crusX = sp.x;
      crusY = sp.y;
      crusFacing = 1;
      crusMoving = marchProg > 0.02 && marchProg < 0.98 ? 1.0 : 0.15;
    } else {
      const sp = samplePath(retPath, pRetreat);
      crusX = sp.x;
      crusY = sp.y;
      crusFacing = -1;
      crusMoving = pRetreat < 0.96 ? 1.0 : 0.12;
    }
    drawArmyColumn(
      ctx,
      crusX,
      crusY,
      "crusader",
      18,
      true,
      crusFacing,
      crusMoving,
      f,
      proj,
      "HUNYADI & WLADYSLAW",
      pRetreat > 0.05 ? "WINTER RETREAT" : "40,000 LONG CAMPAIGN",
      1 - pAbdicate * 0.65
    );

    // 2. Serbian Despot George Brankovic's miniature blue army (joins Long Campaign, then takes back Serbia!)
    const serbPos = pTreaty > 0.05
      ? { x: -420, y: -125 }
      : { x: crusX - 75, y: crusY + 45 };
    drawArmyColumn(
      ctx,
      serbPos.x,
      serbPos.y,
      "serbian",
      10,
      false,
      crusFacing,
      pTreaty > 0.1 ? 0.1 : crusMoving,
      f,
      proj,
      "GEORGE BRANKOVIĆ",
      pTreaty > 0.3 ? "24 FORTS RESTORED" : "SERBIAN CAVALRY",
      1 - pAbdicate * 0.7
    );

    // 3. Ottoman garrison at Nis fleeing east after defeat!
    if (pNisMarch > 0.55 && pTreaty < 0.3) {
      const rout = easeIO(prog(p, 0.22, 0.38));
      drawArmyColumn(
        ctx,
        -325 + rout * 320,
        -90 + rout * 130,
        "ottoman",
        10,
        false,
        1,
        1.0,
        f,
        proj,
        "OTTOMAN GARRISON",
        "ROUTED AT NIŠ",
        (1 - rout * 0.9) * (1 - pTreaty)
      );
    }

    // 4. Sultan Murad II's Ottoman Field Army blocking Zlatitsa Pass -> then retiring to Manisa!
    let muradX = 80, muradY = 120, muradFacing = -1, muradMoving = 0.2;
    if (pAbdicate > 0.02) {
      const sp = samplePath(retirePath, pAbdicate);
      muradX = sp.x;
      muradY = sp.y;
      muradFacing = 1;
      muradMoving = pAbdicate < 0.96 ? 0.9 : 0.1;
    } else {
      const blockP = easeIO(prog(p, 0.26, 0.45));
      muradX = 80 - blockP * 165;
      muradY = 120 - blockP * 160;
      muradFacing = -1;
      muradMoving = blockP > 0.02 && blockP < 0.95 ? 0.95 : 0.15;
    }
    drawArmyColumn(
      ctx,
      muradX,
      muradY,
      "ottoman",
      pAbdicate > 0.1 ? 8 : 20,
      false,
      muradFacing,
      muradMoving,
      f,
      proj,
      "SULTAN MURAD II",
      pAbdicate > 0.1 ? "ABDICATES TO MANISA" : "HOLDS ZLATITSA PASS",
      1.0
    );

    // 5. Clash sparks at Nis & Kunovica ambush!
    const drawClash = (wx: number, wy: number, intensity: number) => {
      if (intensity <= 0.02) return;
      const cp = proj(wx, wy, 12);
      ctx.save();
      ctx.translate(cp.sx, cp.sy);
      ctx.globalAlpha = intensity;
      for (let k = 0; k < 10; k++) {
        const ang = (k / 10) * Math.PI * 2 + f * 0.22;
        const len = (14 + ((f * 7 + k * 11) % 24)) * cp.sc;
        ctx.strokeStyle = k % 2 === 0 ? GOLD_BRIGHT : "#FF5A36";
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(Math.cos(ang) * 6, Math.sin(ang) * 6);
        ctx.lineTo(Math.cos(ang) * len, Math.sin(ang) * len);
        ctx.stroke();
      }
      ctx.restore();
    };
    drawClash(-340, -90, Math.sin(prog(p, 0.22, 0.31) * Math.PI));
    drawClash(-310, -105, Math.sin(prog(p, 0.58, 0.66) * Math.PI));

    // 6. Driving Balkan Winter Snowfall!
    if (winterMode) {
      const snowOp = Math.min(1, prog(p, 0.02, 0.14)) * (1 - prog(p, 0.58, 0.66));
      ctx.save();
      ctx.fillStyle = "#F5FAFF";
      for (const s of SNOWFLAKES) {
        const sx = ((s.x0 + f * s.vx + Math.sin(f * 0.05 + s.ph) * 14) % 1920 + 1920) % 1920;
        const sy = ((s.y0 + f * s.vy) % 1080 + 1080) % 1080;
        ctx.globalAlpha = snowOp * 0.72;
        ctx.beginPath();
        ctx.arc(sx, sy, s.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
  }, [f, p, camX, camY, camZoom, tilt, winterMode, pNisMarch, pSofiaMarch, pZlatitsa, pRetreat, pTreaty, pAbdicate]);

  // Boy Sultan Mehmed II Coronation Badge at Edirne (final 16% of Chapter 2)
  const boyP = easeOut(prog(p, 0.84, 0.90));

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />
      {boyP > 0.01 && (
        <div
          style={{
            position: "absolute",
            right: 72,
            top: 88,
            opacity: boyP,
            transform: `translateY(${24 * (1 - boyP)}px)`,
            background: "rgba(14, 24, 20, 0.94)",
            border: `3px solid ${GOLD_BRIGHT}`,
            borderRadius: 14,
            padding: "22px 34px",
            boxShadow: "0 16px 40px rgba(0,0,0,0.6)",
            textAlign: "center",
          }}
        >
          <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 19, letterSpacing: 3 }}>
            NEW OTTOMAN SULTAN · EDIRNE
          </div>
          <div style={{ color: CREAM, fontFamily: "Georgia, serif", fontWeight: 900, fontSize: 44, marginTop: 6 }}>
            MEHMED II
          </div>
          <div
            style={{
              marginTop: 8,
              display: "inline-block",
              background: OTTOMAN,
              color: GOLD_BRIGHT,
              fontFamily: "Arial, sans-serif",
              fontWeight: 900,
              fontSize: 26,
              padding: "6px 20px",
              borderRadius: 8,
              letterSpacing: 1.5,
            }}
          >
            AGE 12 YEARS OLD
          </div>
        </div>
      )}
      <CornerBadge
        text={pTreaty > 0.1 ? "AUGUST 1444  ·  PEACE OF SZEGED & ABDICATION" : "WINTER 1443–1444  ·  THE LONG CAMPAIGN"}
        f={f}
        dur={dur}
      />
    </AbsoluteFill>
  );
};

// =========================================================================
// CHAPTER 3: THE PAPAL LOOPHOLE & THE MARCH SOUTH (Real Soldiers + Rowing Galleys)
// =========================================================================
export const Chapter3MarchSouth: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const p = f / Math.max(1, dur);

  const pAbsolve = easeOut(prog(p, 0.05, 0.24));      // Papal absolution voids oath
  const pSerbiaSplit = easeIO(prog(p, 0.24, 0.42));   // Brankovic stays home -> army drops 40k -> 20k
  const pMarch = easeIO(prog(p, 0.40, 0.84));         // 20,000 miniature Crusaders march Szeged -> Nicopolis -> Varna!
  const pBlockade = easeIO(prog(p, 0.60, 0.88));      // 8 Venetian rowing galleys slam Dardanelles shut!

  const camX = interpolate(p, [0, 0.38, 0.65, 0.85, 1], [-320, -140, 60, 145, 70]);
  const camY = interpolate(p, [0, 0.38, 0.65, 0.85, 1], [-180, -140, -60, 165, 60]);
  const camZoom = interpolate(p, [0, 0.45, 0.78, 1], [1.04, 1.12, 1.24, 1.04]);
  const tilt = interpolate(p, [0, 0.6, 1], [0.42, 0.48, 0.44]);

  useLayoutEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    drawBalkansMap3D(ctx, proj, false, false);

    // Serbian neutral border glow (Brankovic refuses to break the treaty!)
    if (pSerbiaSplit > 0.05) {
      ctx.save();
      ctx.beginPath();
      const sPts: [number, number][] = [
        [-540, -210], [-360, -190], [-310, -70], [-420, 20], [-560, -25], [-590, -135],
      ];
      sPts.forEach(([x, y], i) => {
        const pt = proj(x, y, 0);
        if (i === 0) ctx.moveTo(pt.sx, pt.sy);
        else ctx.lineTo(pt.sx, pt.sy);
      });
      ctx.closePath();
      ctx.fillStyle = `rgba(59, 89, 152, ${0.26 * pSerbiaSplit})`;
      ctx.fill();
      ctx.strokeStyle = SERBIA;
      ctx.lineWidth = 4;
      ctx.stroke();
      ctx.restore();
    }

    // Crusader Danube march tactical arrow (Szeged -> Nicopolis -> Varna)
    const crusPath: [number, number][] = [
      [-600, -320], [-430, -235], [-210, -185], [40, -185], [225, -130],
    ];
    drawTacticalArrow(ctx, crusPath, pMarch, CRUSADER_LIGHT, "#420D0D", 12, proj, 0.92);

    // Venetian blockade route into Dardanelles
    const venPath: [number, number][] = [
      [-90, 490], [20, 395], [105, 325],
    ];
    drawTacticalArrow(ctx, venPath, pBlockade, "#3988C4", "#10283D", 10, proj, 0.88);

    // Fortresses
    const forts: { x: number; y: number; name: string; owner: "ottoman" | "crusader" | "serbian" | "neutral"; major: boolean }[] = [
      { x: -600, y: -320, name: "SZEGED", owner: "crusader", major: true },
      { x: -120, y: -195, name: "NICOPOLIS", owner: pMarch > 0.55 ? "crusader" : "ottoman", major: false },
      { x: 245, y: -120, name: "VARNA", owner: pMarch > 0.94 ? "crusader" : "ottoman", major: true },
      { x: 110, y: 145, name: "EDIRNE", owner: "ottoman", major: true },
      { x: 325, y: 215, name: "CONSTANTINOPLE", owner: "neutral", major: false },
    ];
    for (const ft of forts) {
      const fp = proj(ft.x, ft.y, 0);
      drawFortress(ctx, fp.sx, fp.sy, fp.sc, ft.name, ft.owner, ft.major);
    }

    // 1. Serbian Despot Brankovic's blue miniature army staying home in Serbia!
    drawArmyColumn(
      ctx,
      -450,
      -105,
      "serbian",
      12,
      false,
      1,
      0.06,
      f,
      proj,
      "SERBIA STAYS HOME",
      "BRANKOVIĆ REFUSES WAR",
      0.95
    );

    // 2. ACTUAL MINIATURE CRUSADER KNIGHTS, WALLACHIAN HORSEMEN & WAR WAGONS marching to Varna! (NO PLACARD!)
    const pos = samplePath(crusPath, pMarch);
    drawArmyColumn(
      ctx,
      pos.x,
      pos.y,
      "crusader",
      18,
      true,
      1,
      pMarch > 0.02 && pMarch < 0.97 ? 1.0 : 0.15,
      f,
      proj,
      "CRUSADER ARMY",
      "20,000 MEN · HUNYADI & MIRCEA II",
      1.0
    );

    // 3. 8 Animated Venetian/Papal/Burgundian Rowing Galleys sealing the Dardanelles Strait!
    if (pBlockade > 0.04) {
      const chainP = easeOut(prog(p, 0.72, 0.86));
      for (let g = 0; g < 8; g++) {
        const gp = samplePath(venPath, clamp01(pBlockade * (0.72 + g * 0.04)));
        const gx = gp.x + (g % 2 === 0 ? -24 : 24) + Math.sin(f * 0.08 + g) * 4;
        const gy = gp.y + Math.floor(g / 2) * 18 - 25;
        const pp = proj(gx, gy, 2);
        drawGalley(ctx, pp.sx, pp.sy, pp.sc * 0.95, f, g * 0.9, VENICE, "#F2E9D5", 1);
      }

      // Iron blockade chain bars slammed across the Dardanelles!
      if (chainP > 0.05) {
        const a = proj(65, 315, 6);
        const b = proj(165, 345, 6);
        ctx.save();
        ctx.strokeStyle = "#FF4B4B";
        ctx.lineWidth = 7 * a.sc;
        ctx.setLineDash([12, 8]);
        ctx.beginPath();
        ctx.moveTo(a.sx, a.sy);
        ctx.lineTo(a.sx + (b.sx - a.sx) * chainP, a.sy + (b.sy - a.sy) * chainP);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.font = `bold ${Math.round(16 * a.sc)}px Arial, sans-serif`;
        ctx.textAlign = "center";
        ctx.fillStyle = "#FFD670";
        ctx.strokeStyle = INK;
        ctx.lineWidth = 4;
        ctx.strokeText("DARDANELLES BLOCKADED", (a.sx + b.sx) / 2, (a.sy + b.sy) / 2 - 22);
        ctx.fillText("DARDANELLES BLOCKADED", (a.sx + b.sx) / 2, (a.sy + b.sy) / 2 - 22);
        ctx.restore();
      }
    }

    // 4. Trapped Miniature Ottoman Anatolian Regiments pacing on Asian side!
    const pace = Math.sin(f * 0.06) * 12;
    drawArmyColumn(
      ctx,
      360 + pace,
      390,
      "ottoman",
      22,
      false,
      -1,
      0.35,
      f,
      proj,
      "ANATOLIAN ARMY",
      "TRAPPED IN ASIA",
      0.98
    );

    // 5. Small Edirne garrison under 12-year-old Mehmed II & Halil Pasha
    drawArmyColumn(
      ctx,
      110,
      105,
      "ottoman",
      8,
      false,
      -1,
      0.1,
      f,
      proj,
      "MEHMED II & HALIL PASHA",
      "EDIRNE COURT",
      0.95
    );
  }, [f, p, camX, camY, camZoom, tilt, pSerbiaSplit, pMarch, pBlockade]);

  // Force Strength Counter Ticker (40,000 -> 20,000 when Serbia stays home!)
  const crusCount = Math.round(interpolate(pSerbiaSplit, [0, 1], [40000, 20000]));

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />

      {/* Papal Loophole + Army Shrinkage HUD card top-right */}
      <div
        style={{
          position: "absolute",
          right: 54,
          top: 44,
          opacity: pAbsolve,
          background: "rgba(18, 20, 26, 0.92)",
          border: `2px solid ${GOLD}`,
          borderTop: `7px solid ${CRUSADER}`,
          borderRadius: 12,
          padding: "16px 26px",
          width: 390,
          boxShadow: "0 12px 30px rgba(0,0,0,0.5)",
        }}
      >
        <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 16, letterSpacing: 2 }}>
          CARDINAL CESARINI · PAPAL ABSOLUTION
        </div>
        <div style={{ color: CREAM, fontFamily: "Georgia, serif", fontWeight: 700, fontSize: 22, marginTop: 4 }}>
          &ldquo;An oath sworn to infidels is void.&rdquo;
        </div>
        <div
          style={{
            marginTop: 12,
            paddingTop: 10,
            borderTop: "1px solid rgba(229,180,73,0.35)",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
          }}
        >
          <span style={{ color: "#D9CCA9", fontFamily: "Arial, sans-serif", fontWeight: 700, fontSize: 18 }}>
            CRUSADER FORCE:
          </span>
          <span
            style={{
              color: pSerbiaSplit > 0.4 ? "#FF6B6B" : GOLD_BRIGHT,
              fontFamily: "Arial, sans-serif",
              fontWeight: 900,
              fontSize: 32,
            }}
          >
            {crusCount.toLocaleString()}
          </span>
        </div>
      </div>

      <CornerBadge text="SEPTEMBER 1444  ·  THE DANUBE MARCH & BLOCKADE" f={f} dur={dur} />
    </AbsoluteFill>
  );
};

// =========================================================================
// CHAPTER 4: ONE GOLD COIN PER SOLDIER (Ultimatum + Night Bosphorus Ferry + Forced March)
// =========================================================================
export const Chapter4GoldCoin: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const p = f / Math.max(1, dur);

  // 0.00..0.28: Royal courier + 12-year-old Mehmed's Ultimatum quote
  // 0.28..0.46: Murad marches north, bypasses Venetian Dardanelles -> arrives at Bosphorus
  // 0.46..0.82: Moonlit Night Genoese Galley Shuttle (1 gold ducat per soldier -> 40,000 crossed!)
  // 0.82..1.00: Forced march north along Black Sea coast to trap Crusaders at Varna!
  const pQuoteIn = easeOut(prog(p, 0.08, 0.14));
  const pQuoteOut = 1 - easeIO(prog(p, 0.27, 0.32));
  const quoteOp = Math.min(pQuoteIn, pQuoteOut);

  const pBypass = easeIO(prog(p, 0.30, 0.46));
  const pFerry = prog(p, 0.46, 0.82);
  const pForceMarch = easeIO(prog(p, 0.80, 0.97));
  const isNight = p >= 0.45 && p <= 0.83;

  const camX = interpolate(p, [0, 0.30, 0.48, 0.78, 1], [220, 290, 320, 310, 235]);
  const camY = interpolate(p, [0, 0.30, 0.48, 0.78, 1], [290, 260, 200, 185, 25]);
  const camZoom = interpolate(p, [0, 0.32, 0.52, 0.78, 1], [1.05, 1.15, 1.62, 1.56, 1.12]);
  const tilt = interpolate(p, [0, 0.5, 1], [0.42, 0.48, 0.46]);

  useLayoutEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    drawBalkansMap3D(ctx, proj, false, isNight);

    // Moonlit shimmer across Bosphorus during night crossing
    if (isNight) {
      const mp = proj(335, 205, 0);
      const mg = ctx.createRadialGradient(mp.sx, mp.sy, 15, mp.sx, mp.sy, 380);
      mg.addColorStop(0, "rgba(255, 224, 130, 0.24)");
      mg.addColorStop(1, "rgba(10, 20, 27, 0)");
      ctx.fillStyle = mg;
      ctx.fillRect(0, 0, 1920, 1080);
    }

    // Venetian blockade still stuck down at the Dardanelles!
    for (let g = 0; g < 6; g++) {
      const pp = proj(95 + (g % 2) * 32, 310 + Math.floor(g / 2) * 20, 2);
      drawGalley(ctx, pp.sx, pp.sy, pp.sc * 0.85, f, g * 1.1, VENICE, "#DCE6EE", 1);
    }

    // Arrows: Murad's bypass north from Manisa -> Bosphorus, then forced march north to Varna!
    const bypassPath: [number, number][] = [
      [330, 480], [365, 360], [385, 235],
    ];
    drawTacticalArrow(ctx, bypassPath, pBypass, OTTOMAN_LIGHT, "#0B3826", 10, proj, 0.9 * (1 - pForceMarch * 0.7));

    const forcePath: [number, number][] = [
      [285, 180], [235, 85], [210, -25], [220, -105],
    ];
    if (pForceMarch > 0.02) {
      drawTacticalArrow(ctx, forcePath, pForceMarch, GOLD_BRIGHT, "#0E4730", 13, proj, 0.95);
    }

    // Fortresses
    const forts: { x: number; y: number; name: string; owner: "ottoman" | "crusader" | "neutral"; major: boolean }[] = [
      { x: 245, y: -120, name: "VARNA", owner: "crusader", major: true },
      { x: 110, y: 145, name: "EDIRNE", owner: "ottoman", major: false },
      { x: 315, y: 222, name: "CONSTANTINOPLE", owner: "neutral", major: false },
      { x: 342, y: 185, name: "BOSPHORUS (GALATA)", owner: "ottoman", major: true },
    ];
    for (const ft of forts) {
      const fp = proj(ft.x, ft.y, 0);
      drawFortress(ctx, fp.sx, fp.sy, fp.sc, ft.name, ft.owner, ft.major);
    }

    // Lone Ottoman courier galloping Edirne -> Manisa in opening phase!
    if (p < 0.30) {
      const cp = easeIO(prog(p, 0.01, 0.14));
      const cPath: [number, number][] = [[110, 145], [215, 250], [320, 465]];
      drawTacticalArrow(ctx, cPath, cp, GOLD_BRIGHT, "#4D370C", 7, proj, 0.85);
      const sp = samplePath(cPath, cp);
      const rp = proj(sp.x, sp.y, 2);
      drawMiniSoldier(ctx, "cavalry", "ottoman", rp.sx, rp.sy, rp.sc * 1.15, f, 0.5, 1.0, 1, false);
    }

    // Murad's miniature army marching to Bosphorus -> splitting across -> force marching north!
    if (pFerry <= 0.01) {
      const mp = samplePath(bypassPath, pBypass);
      drawArmyColumn(
        ctx,
        mp.x,
        mp.y,
        "ottoman",
        24,
        false,
        -1,
        pBypass > 0.02 && pBypass < 0.98 ? 1.0 : 0.15,
        f,
        proj,
        "MURAD II RETURNS",
        "40,000 ANATOLIAN ARMY",
        1.0
      );
    } else if (pForceMarch <= 0.02) {
      // ASIAN SIDE shrinking as soldiers board Genoese galleys!
      const asiaLeft = Math.max(4, Math.round(24 * (1 - pFerry * 0.82)));
      const euroArrived = Math.max(4, Math.round(24 * pFerry));

      drawArmyColumn(ctx, 415, 220, "ottoman", asiaLeft, false, -1, 0.45, f, proj, "BOARDING IN ASIA", "1 GOLD DUCAT / MAN", 1 - pFerry * 0.55);
      drawArmyColumn(ctx, 250, 175, "ottoman", euroArrived, false, -1, 0.65, f, proj, "LANDING IN EUROPE", `${Math.round(pFerry * 40000).toLocaleString()} CROSSED`, Math.min(1, pFerry * 2.5));

      // 8 Animated Golden Genoese Rowing Galleys shuttling back and forth across the Bosphorus!
      for (let g = 0; g < 8; g++) {
        const cyc = (pFerry * 5.5 + g * 0.37) % 2;
        const goingWest = cyc < 1;
        const t = goingWest ? cyc : 2 - cyc; // 0 (Asia 375) -> 1 (Europe 305)
        const gx = 372 - t * 72 + (g % 2) * 8;
        const gy = 165 + g * 9;
        const pp = proj(gx, gy, 2);
        drawGalley(ctx, pp.sx, pp.sy, pp.sc * 0.85, f, g * 0.8, "#B88424", GOLD_BRIGHT, goingWest ? -1 : 1);
        // Tiny Ottoman soldiers visibly riding aboard each westward galley!
        if (goingWest) {
          drawMiniSoldier(ctx, "infantry", "ottoman", pp.sx - 6, pp.sy - 4, pp.sc * 0.52, f, g, 0.1, -1, false);
          drawMiniSoldier(ctx, "infantry", "ottoman", pp.sx + 6, pp.sy - 4, pp.sc * 0.52, f, g + 1, 0.1, -1, false);
        }
      }

      // Ottoman shore battery cannon flashes protecting the crossing!
      if (f % 24 < 6) {
        const bp = proj(362, 162, 10);
        const fg = ctx.createRadialGradient(bp.sx, bp.sy, 2, bp.sx, bp.sy, 32 * bp.sc);
        fg.addColorStop(0, "rgba(255, 232, 140, 0.95)");
        fg.addColorStop(1, "rgba(255, 110, 30, 0)");
        ctx.fillStyle = fg;
        ctx.beginPath();
        ctx.arc(bp.sx, bp.sy, 32 * bp.sc, 0, Math.PI * 2);
        ctx.fill();
      }
    } else {
      // Forced march north to Varna!
      const fp = samplePath(forcePath, pForceMarch);
      drawArmyColumn(
        ctx,
        fp.x,
        fp.y,
        "ottoman",
        28,
        false,
        -1,
        pForceMarch < 0.96 ? 1.0 : 0.2,
        f,
        proj,
        "MURAD'S FORCED MARCH",
        "200 MILES IN DAYS",
        1.0
      );
      // Crusaders waiting expectantly at Varna looking at an empty sea!
      drawArmyColumn(ctx, 255, -135, "crusader", 16, true, 1, 0.1, f, proj, "CRUSADERS AT VARNA", "NO VENETIAN FLEET", 1.0);
    }
  }, [f, p, camX, camY, camZoom, tilt, isNight, pBypass, pFerry, pForceMarch]);

  const goldCount = Math.round(clamp01(pFerry) * 40000);
  const hudOp = easeOut(prog(p, 0.46, 0.52)) * (1 - easeOut(prog(p, 0.84, 0.90)));

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />

      {/* Mehmed II's Famous Ultimatum Kinetic Quote Card */}
      {quoteOp > 0.01 && (
        <AbsoluteFill
          style={{
            opacity: quoteOp,
            background: "rgba(12, 15, 18, 0.88)",
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            alignItems: "center",
            padding: "0 170px",
          }}
        >
          <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 24, letterSpacing: 4, marginBottom: 24 }}>
            SULTAN MEHMED II (AGE 12) TO HIS FATHER MURAD II
          </div>
          <div
            style={{
              color: CREAM,
              fontFamily: "Georgia, serif",
              fontWeight: 700,
              fontSize: 56,
              lineHeight: 1.38,
              textAlign: "center",
              maxWidth: 1460,
              textShadow: "0 6px 24px rgba(0,0,0,0.7)",
            }}
          >
            &ldquo;If you are the sultan, come and lead your army.
            <br />
            <span style={{ color: GOLD_BRIGHT }}>
              If I am the sultan, I order you to come and lead my army.&rdquo;
            </span>
          </div>
          <div style={{ width: 280, height: 5, background: OTTOMAN_LIGHT, marginTop: 34, borderRadius: 3 }} />
        </AbsoluteFill>
      )}

      {/* Live Gold Ducat Ferry Ticker during night crossing */}
      {hudOp > 0.01 && (
        <div
          style={{
            position: "absolute",
            left: 56,
            bottom: 58,
            opacity: hudOp,
            background: "rgba(14, 18, 24, 0.93)",
            border: `2px solid ${GOLD_BRIGHT}`,
            borderLeft: `10px solid ${GOLD_BRIGHT}`,
            borderRadius: 12,
            padding: "18px 32px",
            boxShadow: "0 14px 34px rgba(0,0,0,0.6)",
          }}
        >
          <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 18, letterSpacing: 2 }}>
            GENOESE NIGHT FERRY · 1 GOLD DUCAT PER SOLDIER
          </div>
          <div style={{ display: "flex", alignItems: "baseline", gap: 22, marginTop: 6 }}>
            <span style={{ color: CREAM, fontFamily: "Arial, sans-serif", fontWeight: 900, fontSize: 48 }}>
              {goldCount.toLocaleString()}
            </span>
            <span style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 24 }}>
              GOLD DUCATS PAID · OTTOMANS IN EUROPE
            </span>
          </div>
        </div>
      )}

      <CornerBadge
        text={isNight ? "OCTOBER 1444  ·  THE BOSPHORUS NIGHT CROSSING" : "OCTOBER 1444  ·  THE BOY SULTAN'S ULTIMATUM"}
        f={f}
        dur={dur}
      />
    </AbsoluteFill>
  );
};
