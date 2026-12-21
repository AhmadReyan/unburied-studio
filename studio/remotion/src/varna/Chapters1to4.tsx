import React, { useLayoutEffect, useRef } from "react";
import { AbsoluteFill, Img, interpolate, spring, staticFile, useVideoConfig } from "remotion";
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
import { FullPlateCutaway, PortraitSpotlightCutaway } from "./DocumentaryCutaways";
import { BlueprintSchematic, SlamStamp, TelestratorOval } from "./MotionOverlays";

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
// CHAPTER 1: THE TORN TREATY ON A SPEAR
// Visual rhythm:
//   0.00..0.27: Nano Banana oil painting (Janissaries + torn treaty on spear at Varna!)
//   0.27..0.46: Jan Matejko painting (20,000 Crusader knights from Poland, Hungary & Wallachia)
//   0.46..0.72: Animated Torn Peace of Szeged Parchment + Diagonal Iron Spear
//   0.72..1.00: Upgraded 3D Isometric Varna Battlefield + Three Staggering Mistakes strip
// =========================================================================
export const Chapter1Hook: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const { fps } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const p = f / Math.max(1, dur);
  const treatyIn = easeOut(prog(p, 0.45, 0.50));
  const treatyOut = 1 - easeIO(prog(p, 0.69, 0.74));
  const treatyOp = Math.min(treatyIn, treatyOut);
  const tearP = easeIO(prog(p, 0.54, 0.61));
  const spearP = easeOut(prog(p, 0.56, 0.63));
  const mistakesP = easeOut(prog(p, 0.74, 0.80));

  const camX = interpolate(p, [0, 0.72, 1], [-40, 25, 0]);
  const camY = interpolate(p, [0, 0.72, 1], [55, 35, 10]);
  const camZoom = interpolate(p, [0, 0.72, 1], [1.02, 1.0, 1.09]);
  const tilt = interpolate(p, [0, 0.5, 1], [0.50, 0.52, 0.48]);

  useLayoutEffect(() => {
    // Only need heavy 3D canvas rendering when visible (after 0.66)
    if (p < 0.62) return;
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;

    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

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

    const sway = Math.sin(f * 0.04) * 8;
    drawArmyColumn(ctx, -450 + sway, -125, "ottoman", 20, false, 1, 0.25, f, proj, "ANATOLIAN SIPAHIS", "OTTOMAN RIGHT", 0.96);
    drawArmyColumn(ctx, 440 - sway, -125, "ottoman", 20, false, -1, 0.25, f, proj, "RUMELIAN SIPAHIS", "OTTOMAN LEFT", 0.96);
    drawArmyColumn(ctx, 0, -110, "ottoman", 28, false, 1, 0.15, f, proj, "JANISSARY GUARD", "SULTAN MURAD II", 1.0);

    // Tall iron lance with torn fluttering treaty right in front of the square!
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
    ctx.fillStyle = CRUSADER;
    ctx.beginPath();
    ctx.arc(22, -80 + flutter * 0.25, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    drawArmyColumn(ctx, -400, 175, "crusader", 18, false, 1, 0.25, f, proj, "HUNYADI'S KNIGHTS", "HUNGARY & WALLACHIA", 0.98);
    drawArmyColumn(ctx, 0, 195, "crusader", 16, false, 1, 0.25, f, proj, "KING WLADYSLAW III", "20,000 CRUSADERS", 1.0);
    drawArmyColumn(ctx, 400, 175, "crusader", 14, true, -1, 0.25, f, proj, "WAGENBURG FLANK", "WAR WAGONS", 0.98);

    const tp = easeIO(prog(p, 0.74, 0.92));
    drawTacticalArrow(ctx, [[0, 155], [0, 80], [0, 10]], tp, CRUSADER_LIGHT, "#420D0D", 10, proj, 0.74);
    drawTacticalArrow(ctx, [[-380, 145], [-420, 40], [-440, -55]], tp, CRUSADER_LIGHT, "#420D0D", 9, proj, 0.68);
  }, [f, p, camX, camY, camZoom, tilt]);

  const scrollIn = spring({ frame: Math.max(0, f - Math.round(dur * 0.45)), fps, config: { damping: 14, stiffness: 80 } });
  const tearOffset = tearP * 78;
  const rot = tearP * 4.6;

  return (
    <AbsoluteFill style={{ backgroundColor: "#0E0B09" }}>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />

      {/* Plate 1 (0:00 - 0:21): Bespoke Nano Banana Janissaries & Torn Treaty on Iron Spear */}
      <FullPlateCutaway
        src="p01_varna_spear.jpg"
        f={f}
        startF={0}
        endF={Math.round(dur * 0.275)}
        kicker="NOVEMBER 10, 1444  ·  VARNA, BLACK SEA"
        title="THE TORN TREATY ON A SPEAR"
        subtitle="Nailed to an iron lance before the Sultan's elite Janissary guard."
        panX={[-14, 16]}
        panY={[6, -10]}
        zoom={[1.02, 1.11]}
        accent={OTTOMAN}
      />

      {/* Plate 2 (0:21 - 0:36): Jan Matejko Charging Polish-Hungarian Crusader Knights */}
      <FullPlateCutaway
        src="p02_varna_battle.jpg"
        f={f}
        startF={Math.round(dur * 0.275)}
        endF={Math.round(dur * 0.46)}
        kicker="THE LAST GREAT CRUSADE OF THE MIDDLE AGES"
        title="20,000 CHRISTIAN KNIGHTS"
        subtitle="Poland, Hungary, and Wallachia assembled to drive the Ottomans out of Europe."
        panX={[20, -22]}
        panY={[-6, 10]}
        zoom={[1.04, 1.13]}
        accent={CRUSADER}
      />

      {/* Dramatic Animated Torn Peace of Szeged Parchment + Diagonal Iron Spear (0:35 - 0:56) */}
      {treatyOp > 0.01 && (
        <AbsoluteFill
          style={{
            opacity: treatyOp,
            background: "radial-gradient(circle at 50% 45%, rgba(36,26,18,0.92) 0%, rgba(14,10,7,0.97) 100%)",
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

      {/* Three Staggering Mistakes strip over live 3D battlefield (0:57 - 1:17) */}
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
            { num: "MISTAKE 1", title: "A BROKEN OATH", sub: "Papal absolution voids the truce", col: CRUSADER, at: 0.78 },
            { num: "MISTAKE 2", title: "A CHRISTIAN BRIBE", sub: "1 gold coin per Ottoman soldier", col: GOLD, at: 0.85 },
            { num: "MISTAKE 3", title: "A RECKLESS CHARGE", sub: "A 20-year-old king ignores Hunyadi", col: OTTOMAN, at: 0.91 },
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

      {/* Slammed Red Ink Verdict Stamp right as the Peace of Szeged rips apart! */}
      <SlamStamp
        text="BROKEN OATH"
        f={f}
        startF={Math.round(dur * 0.60)}
        endF={Math.round(dur * 0.72)}
        x={960}
        y={540}
        rotate={-8}
        size={74}
      />

      {p >= 0.45 && <CornerBadge text="NOVEMBER 10, 1444  ·  VARNA, BLACK SEA" f={f} dur={dur} />}
    </AbsoluteFill>
  );
};

// =========================================================================
// CHAPTER 2: THE WINTER WAR & THE BOY SULTAN (1443–1444 Long Campaign)
// Visual rhythm:
//   0.00..0.075: Detailed 3D Winter Balkans Map opening
//   0.075..0.155: Portrait Spotlight -> JOHN HUNYADI
//   0.155..0.220: Full Plate -> HUSSITE ARMORED WAR WAGON (Wagenburg manuscript)
//   0.220..0.405: Back to Detailed 3D Winter Map -> Nis & Sofia conquered, Ottoman garrison routs!
//   0.405..0.565: Full Plate -> NANO BANANA ZLATITSA PASS WINTER BLIZZARD!
//   0.565..0.680: Portrait Spotlight -> SULTAN MURAD II (Age 40, weary of war)
//   0.680..0.885: Back to Detailed 3D Map -> Peace of Szeged restores Serbia + Murad rides to Manisa!
//   0.885..1.000: Portrait Spotlight -> SULTAN MEHMED II (Bellini masterpiece · Age 12!)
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

  const pNisMarch = easeIO(prog(p, 0.21, 0.34));
  const pSofiaMarch = easeIO(prog(p, 0.34, 0.43));
  const pZlatitsa = easeIO(prog(p, 0.43, 0.56));
  const pRetreat = easeIO(prog(p, 0.56, 0.68));
  const pTreaty = easeOut(prog(p, 0.68, 0.78));
  const pAbdicate = easeIO(prog(p, 0.79, 0.94));

  const winterMode = p < 0.67;
  const camX = interpolate(p, [0, 0.32, 0.66, 0.84, 1], [-360, -250, -180, 140, 260]);
  const camY = interpolate(p, [0, 0.32, 0.66, 0.84, 1], [-120, -45, -60, 110, 165]);
  const camZoom = interpolate(p, [0, 0.38, 0.68, 0.86, 1], [1.08, 1.24, 1.10, 1.18, 1.22]);
  const tilt = interpolate(p, [0, 0.5, 1], [0.42, 0.48, 0.44]);

  useLayoutEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    drawBalkansMap3D(ctx, proj, winterMode, false, f);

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
      ctx.fillStyle = `rgba(59, 89, 152, ${0.28 * pTreaty})`;
      ctx.fill();
      ctx.strokeStyle = `rgba(59, 89, 152, ${0.8 * pTreaty})`;
      ctx.lineWidth = 4;
      ctx.stroke();
      ctx.restore();
    }

    const longPath: [number, number][] = [
      [-510, -225], [-430, -145], [-340, -90], [-220, -65], [-125, -48],
    ];
    const marchProg = pNisMarch * 0.52 + pSofiaMarch * 0.30 + pZlatitsa * 0.18;
    const arrowFade = 1 - pTreaty * 0.75;
    if (arrowFade > 0.05) {
      drawTacticalArrow(ctx, longPath, marchProg, CRUSADER_LIGHT, "#420D0D", 11, proj, 0.9 * arrowFade);
    }

    const retPath: [number, number][] = [
      [-125, -48], [-235, -80], [-355, -120], [-495, -215],
    ];
    if (pRetreat > 0.04 && pAbdicate < 0.4) {
      drawTacticalArrow(ctx, retPath, pRetreat, "#D67A28", "#472508", 9, proj, 0.85 * (1 - pAbdicate * 2));
    }

    const retirePath: [number, number][] = [
      [110, 145], [220, 230], [310, 305], [345, 425], [315, 515],
    ];
    if (pAbdicate > 0.03) {
      drawTacticalArrow(ctx, retirePath, pAbdicate, GOLD_BRIGHT, "#4A360D", 9, proj, 0.9);
    }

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
      ctx, crusX, crusY, "crusader", 18, true, crusFacing, crusMoving, f, proj,
      "HUNYADI & WLADYSLAW", pRetreat > 0.05 ? "WINTER RETREAT" : "40,000 LONG CAMPAIGN", 1 - pAbdicate * 0.65
    );

    const serbPos = pTreaty > 0.05 ? { x: -420, y: -125 } : { x: crusX - 75, y: crusY + 45 };
    drawArmyColumn(
      ctx, serbPos.x, serbPos.y, "serbian", 10, false, crusFacing, pTreaty > 0.1 ? 0.1 : crusMoving, f, proj,
      "GEORGE BRANKOVIĆ", pTreaty > 0.3 ? "24 FORTS RESTORED" : "SERBIAN CAVALRY", 1 - pAbdicate * 0.7
    );

    if (pNisMarch > 0.55 && pTreaty < 0.3) {
      const rout = easeIO(prog(p, 0.28, 0.40));
      drawArmyColumn(
        ctx, -325 + rout * 320, -90 + rout * 130, "ottoman", 10, false, 1, 1.0, f, proj,
        "OTTOMAN GARRISON", "ROUTED AT NIŠ", (1 - rout * 0.9) * (1 - pTreaty)
      );
    }

    let muradX = 80, muradY = 120, muradFacing = -1, muradMoving = 0.2;
    if (pAbdicate > 0.02) {
      const sp = samplePath(retirePath, pAbdicate);
      muradX = sp.x;
      muradY = sp.y;
      muradFacing = 1;
      muradMoving = pAbdicate < 0.96 ? 0.9 : 0.1;
    } else {
      const blockP = easeIO(prog(p, 0.28, 0.45));
      muradX = 80 - blockP * 165;
      muradY = 120 - blockP * 160;
      muradFacing = -1;
      muradMoving = blockP > 0.02 && blockP < 0.95 ? 0.95 : 0.15;
    }
    drawArmyColumn(
      ctx, muradX, muradY, "ottoman", pAbdicate > 0.1 ? 8 : 20, false, muradFacing, muradMoving, f, proj,
      "SULTAN MURAD II", pAbdicate > 0.1 ? "ABDICATES TO MANISA" : "HOLDS ZLATITSA PASS", 1.0
    );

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
    drawClash(-340, -90, Math.sin(prog(p, 0.29, 0.37) * Math.PI));

    if (winterMode) {
      const snowOp = Math.min(1, prog(p, 0.02, 0.14)) * (1 - prog(p, 0.58, 0.67));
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

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />

      {/* Cutaway 1: John Hunyadi Portrait Spotlight */}
      <PortraitSpotlightCutaway
        src="p03_hunyadi.jpg"
        f={f}
        startF={Math.round(dur * 0.075)}
        endF={Math.round(dur * 0.155)}
        roleTag="VOIVODE OF TRANSYLVANIA"
        name="JOHN HUNYADI"
        eraLine="CHRISTENDOM'S FOREMOST GENERAL · 1443"
        bullets={[
          "Seasoned frontier warlord who mastered Ottoman cavalry tactics",
          "Paired heavy Hungarian feudal knights with Hussite mobile war wagons",
          "Led 40,000 men across the Danube in the 1443 Long Campaign",
        ]}
        accent={CRUSADER}
        align="left"
      />

      {/* Cutaway 2: Glowing Cyan Blueprint Schematic FIG. 1 — Hunyadi's Wagenburg + Manuscript! */}
      <BlueprintSchematic
        kind="wagenburg"
        f={f}
        startF={Math.round(dur * 0.145)}
        endF={Math.round(dur * 0.215)}
      />

      {/* Cutaway 2b: Authentic Ottoman Hunername Siege Painting on Nis & Sofia! */}
      <FullPlateCutaway
        src="p20_nis_siege.jpg"
        f={f}
        startF={Math.round(dur * 0.315)}
        endF={Math.round(dur * 0.398)}
        kicker="NOVEMBER 1443  ·  NIŠ & SOFIA FALL"
        title="PANIC SWEEPS THE OTTOMAN CAPITAL"
        subtitle="Hunyadi smashes Ottoman forces at Niš and captures Sofia — pushing straight toward Edirne."
        panX={[-18, 18]}
        panY={[6, -6]}
        zoom={[1.03, 1.12]}
        accent={CRUSADER}
      />

      {/* Cutaway 3: Bespoke Nano Banana Zlatitsa Pass Winter Blizzard + Slammed Stamp! */}
      <FullPlateCutaway
        src="p04_zlatitsa_blizzard.jpg"
        f={f}
        startF={Math.round(dur * 0.405)}
        endF={Math.round(dur * 0.575)}
        kicker="DECEMBER 12, 1443  ·  BALKAN MOUNTAINS"
        title="ZLATITSA PASS — SAVED BY THE WINTER"
        subtitle="Sultan Murad II blocks the icy mountain road in driving snow, forcing the Crusaders back."
        panX={[18, -20]}
        panY={[-6, 10]}
        zoom={[1.02, 1.11]}
        accent={OTTOMAN}
      />
      <SlamStamp
        text="SAVED BY WINTER"
        f={f}
        startF={Math.round(dur * 0.48)}
        endF={Math.round(dur * 0.57)}
        x={1360}
        y={310}
        rotate={-7}
        color={GOLD_BRIGHT}
        size={52}
      />

      {/* Cutaway 4: Sultan Murad II Portrait Spotlight */}
      <PortraitSpotlightCutaway
        src="p05_murad_ii.jpg"
        f={f}
        startF={Math.round(dur * 0.580)}
        endF={Math.round(dur * 0.680)}
        roleTag="OTTOMAN SULTAN"
        name="SULTAN MURAD II"
        eraLine="AGE 40 · TWENTY YEARS OF CONSTANT WAR"
        bullets={[
          "Exhausted by two decades campaigning across Europe and Anatolia",
          "Deeply grieving the sudden death of his favorite son, Alaeddin",
          "Offered Europe a generous 10-year truce and retired to Manisa",
        ]}
        accent={OTTOMAN}
        align="right"
      />

      {/* Cutaway 5: 12-Year-Old Sultan Mehmed II (Bellini Masterpiece!) */}
      <PortraitSpotlightCutaway
        src="p06_mehmed_ii.jpg"
        f={f}
        startF={Math.round(dur * 0.895)}
        endF={dur}
        roleTag="NEW OTTOMAN SULTAN · EDIRNE"
        name="MEHMED II"
        eraLine="CROWNED AUGUST 1444 · AGE 12 YEARS OLD"
        bullets={[
          "Murad II kept his word, handed back Serbia, and abdicated the throne",
          "Left the entire Ottoman Empire in the hands of a twelve-year-old boy",
          "To Christian Europe, it looked like the opportunity of a century",
        ]}
        accent={OTTOMAN}
        align="left"
      />

      <SlamStamp
        text="AGE 12"
        f={f}
        startF={Math.round(dur * 0.962)}
        endF={dur}
        x={1390}
        y={250}
        rotate={-8}
        color={GOLD_BRIGHT}
        size={64}
      />

      <CornerBadge
        text={pTreaty > 0.1 ? "AUGUST 1444  ·  PEACE OF SZEGED & ABDICATION" : "WINTER 1443–1444  ·  THE LONG CAMPAIGN"}
        f={f}
        dur={dur}
      />
    </AbsoluteFill>
  );
};

// =========================================================================
// CHAPTER 3: THE PAPAL LOOPHOLE & THE MARCH SOUTH
// Visual rhythm:
//   0.00..0.205: Portrait Spotlight -> CARDINAL GIULIANO CESARINI / PAPAL COURT
//   0.205..0.390: Portrait Spotlight -> 20-YEAR-OLD KING WŁADYSŁAW III (Matejko)
//   0.390..0.545: Full Plate -> SMEDEREVO FORTRESS, SERBIA (Branković refuses war!)
//   0.545..0.805: Back to Detailed 3D Balkans Map -> Force halves 40k->20k, real knights march Danube->Varna!
//   0.805..0.905: Full Plate -> VENETIAN & PAPAL WAR GALLEYS (illuminated parchment fleet!)
//   0.905..1.000: Back to Detailed 3D Map -> 8 rowing galleys slam red blockade chain across Dardanelles!
// =========================================================================
export const Chapter3MarchSouth: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const p = f / Math.max(1, dur);

  const pAbsolve = easeOut(prog(p, 0.54, 0.62));
  const pSerbiaSplit = easeIO(prog(p, 0.54, 0.66));
  const pMarch = easeIO(prog(p, 0.58, 0.90));
  const pBlockade = easeIO(prog(p, 0.76, 0.95));

  const camX = interpolate(p, [0, 0.55, 0.78, 0.92, 1], [-240, -180, 40, 145, 95]);
  const camY = interpolate(p, [0, 0.55, 0.78, 0.92, 1], [-150, -140, -55, 165, 90]);
  const camZoom = interpolate(p, [0, 0.55, 0.80, 0.94, 1], [1.10, 1.16, 1.24, 1.28, 1.14]);
  const tilt = interpolate(p, [0, 0.6, 1], [0.42, 0.48, 0.44]);

  useLayoutEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    drawBalkansMap3D(ctx, proj, false, false, f);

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
      ctx.fillStyle = `rgba(59, 89, 152, ${0.28 * pSerbiaSplit})`;
      ctx.fill();
      ctx.strokeStyle = SERBIA;
      ctx.lineWidth = 4;
      ctx.stroke();
      ctx.restore();
    }

    const crusPath: [number, number][] = [
      [-600, -320], [-430, -235], [-210, -185], [40, -185], [225, -130],
    ];
    drawTacticalArrow(ctx, crusPath, pMarch, CRUSADER_LIGHT, "#420D0D", 12, proj, 0.92);

    const venPath: [number, number][] = [
      [-90, 490], [20, 395], [105, 325],
    ];
    drawTacticalArrow(ctx, venPath, pBlockade, "#3988C4", "#10283D", 10, proj, 0.88);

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

    drawArmyColumn(
      ctx, -450, -105, "serbian", 12, false, 1, 0.06, f, proj,
      "SERBIA STAYS HOME", "BRANKOVIĆ REFUSES WAR", 0.95
    );

    const pos = samplePath(crusPath, pMarch);
    drawArmyColumn(
      ctx, pos.x, pos.y, "crusader", 18, true, 1, pMarch > 0.02 && pMarch < 0.97 ? 1.0 : 0.15, f, proj,
      "CRUSADER ARMY", "20,000 MEN · HUNYADI & MIRCEA II", 1.0
    );

    if (pBlockade > 0.04) {
      const chainP = easeOut(prog(p, 0.86, 0.95));
      for (let g = 0; g < 8; g++) {
        const gp = samplePath(venPath, clamp01(pBlockade * (0.72 + g * 0.04)));
        const gx = gp.x + (g % 2 === 0 ? -24 : 24) + Math.sin(f * 0.08 + g) * 4;
        const gy = gp.y + Math.floor(g / 2) * 18 - 25;
        const pp = proj(gx, gy, 2);
        drawGalley(ctx, pp.sx, pp.sy, pp.sc * 0.95, f, g * 0.9, VENICE, "#F2E9D5", 1);
      }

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

    const pace = Math.sin(f * 0.06) * 12;
    drawArmyColumn(ctx, 360 + pace, 390, "ottoman", 22, false, -1, 0.35, f, proj, "ANATOLIAN ARMY", "TRAPPED IN ASIA", 0.98);
    drawArmyColumn(ctx, 110, 105, "ottoman", 8, false, -1, 0.1, f, proj, "MEHMED II & HALIL PASHA", "EDIRNE COURT", 0.95);
  }, [f, p, camX, camY, camZoom, tilt, pSerbiaSplit, pMarch, pBlockade]);

  const crusCount = Math.round(interpolate(pSerbiaSplit, [0, 1], [40000, 20000]));

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />

      {/* Force Strength HUD when back on map */}
      {pAbsolve > 0.01 && (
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
            WITHOUT SERBIA · ARMY HALVED
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginTop: 8 }}>
            <span style={{ color: "#D9CCA9", fontFamily: "Arial, sans-serif", fontWeight: 700, fontSize: 18 }}>
              CRUSADER FORCE:
            </span>
            <span style={{ color: pSerbiaSplit > 0.4 ? "#FF6B6B" : GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 900, fontSize: 34 }}>
              {crusCount.toLocaleString()}
            </span>
          </div>
        </div>
      )}

      {/* Cutaway 1: Cardinal Giuliano Cesarini & Papal Loophole */}
      <PortraitSpotlightCutaway
        src="p07_cesarini.jpg"
        f={f}
        startF={0}
        endF={Math.round(dur * 0.205)}
        roleTag="PAPAL LEGATE OF POPE EUGENE IV"
        name="CARDINAL CESARINI"
        eraLine="THE PAPAL LOOPHOLE · AUGUST 1444"
        bullets={[
          "Saw a twelve-year-old sultan as Europe's chance of a century",
          "Venetian, Papal, and Burgundian warships were sailing for the straits",
          "Declared a truce sworn to Muslims legally and spiritually void",
        ]}
        accent="#8F1D1D"
        align="left"
      />

      {/* Cutaway 2: 20-Year-Old King Władysław III (Jan Matejko portrait!) */}
      <PortraitSpotlightCutaway
        src="p08_wladyslaw.jpg"
        f={f}
        startF={Math.round(dur * 0.205)}
        endF={Math.round(dur * 0.390)}
        roleTag="KING OF POLAND & HUNGARY"
        name="KING WŁADYSŁAW III"
        eraLine="AGE 20 · OFFERED PAPAL ABSOLUTION"
        bullets={[
          "Had just sworn a solemn 10-year peace oath on the Gospels",
          "Cardinal Cesarini offered formal absolution to break his sworn word",
          "Agreed to lead Europe's last great Crusade south into Ottoman lands",
        ]}
        accent={CRUSADER}
        align="right"
      />

      {/* Cutaway 3: Smederevo Fortress on the Danube (Branković refuses war!) */}
      <FullPlateCutaway
        src="p09_smederevo.jpg"
        f={f}
        startF={Math.round(dur * 0.390)}
        endF={Math.round(dur * 0.545)}
        kicker="SERBIA · SMEDEREVO FORTRESS ON THE DANUBE"
        title="GEORGE BRANKOVIĆ REFUSES THE CRUSADE"
        subtitle="Having just recovered 24 fortresses peacefully, Serbia stays home — cutting the Crusade in half."
        panX={[-20, 18]}
        panY={[4, -8]}
        zoom={[1.03, 1.12]}
        accent={SERBIA}
      />

      {/* Cutaway 3b: Wallachian Horsemen (Mircea II, Elder Brother of Vlad the Impaler!) */}
      <PortraitSpotlightCutaway
        src="p23_wallachia_riders.jpg"
        f={f}
        startF={Math.round(dur * 0.555)}
        endF={Math.round(dur * 0.655)}
        roleTag="WALLACHIAN CAVALRY CONTINGENT"
        name="MIRCEA II OF WALLACHIA"
        eraLine="ELDER BROTHER OF VLAD THE IMPALER · 1444"
        bullets={[
          "Without Serbia, the Crusade shrank overnight to ~20,000 men",
          "Joined by Polish & Hungarian knights plus Hunyadi's war wagons",
          "Wallachian horsemen marched east down the Danube toward Varna",
        ]}
        accent={CRUSADER}
        align="left"
      />

      {/* Slammed Verdict Stamps & Telestrator Oval on Dardanelles Blockade! */}
      <SlamStamp
        text="OATH VOIDED"
        f={f}
        startF={Math.round(dur * 0.14)}
        endF={Math.round(dur * 0.20)}
        x={1420}
        y={230}
        rotate={-7}
        size={56}
      />
      <SlamStamp
        text="ARMY HALVED"
        f={f}
        startF={Math.round(dur * 0.50)}
        endF={Math.round(dur * 0.555)}
        x={1420}
        y={280}
        rotate={-8}
        size={54}
      />
      <TelestratorOval
        cx={965}
        cy={720}
        rx={165}
        ry={85}
        label="DARDANELLES SEALED"
        f={f}
        startF={Math.round(dur * 0.91)}
        endF={Math.round(dur * 0.99)}
      />

      {/* Cutaway 4: Illuminated Venetian & Papal War Galleys sealing the Dardanelles */}
      <FullPlateCutaway
        src="p10_venetian_galleys.jpg"
        f={f}
        startF={Math.round(dur * 0.805)}
        endF={Math.round(dur * 0.905)}
        kicker="THE DARDANELLES STRAIT  ·  AUTUMN 1444"
        title="VENETIAN & PAPAL WAR GALLEYS"
        subtitle="Christian warships seal the narrow strait — trapping Murad's Anatolian veterans in Asia."
        panX={[22, -20]}
        panY={[6, -6]}
        zoom={[1.04, 1.12]}
        accent={VENICE}
      />

      <CornerBadge text="SEPTEMBER 1444  ·  THE DANUBE MARCH & BLOCKADE" f={f} dur={dur} />
    </AbsoluteFill>
  );
};

// =========================================================================
// CHAPTER 4: ONE GOLD COIN PER SOLDIER
// Visual rhythm:
//   0.00..0.11: Detailed 3D Anatolia Map -> Ottoman royal courier galloping Edirne -> Manisa
//   0.11..0.25: 12-Year-Old Mehmed II's Ultimatum Kinetic Quote over soft Bellini portrait backdrop!
//   0.25..0.38: Back to Detailed 3D Map -> Murad marches north, hits blockade, pivots to Bosphorus!
//   0.38..0.49: Full Plate -> AIVAZOVSKY GALATA & BOSPHORUS STRAIT painting!
//   0.49..0.61: Full Plate -> HAMMERED GOLD DUCAT COINS ("One gold ducat per soldier")!
//   0.61..1.00: Back to Detailed 3D Moonlit Bosphorus Night Crossing & Dawn 200-Mile Forced March!
// =========================================================================
export const Chapter4GoldCoin: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const p = f / Math.max(1, dur);

  const pQuoteIn = easeOut(prog(p, 0.095, 0.145));
  const pQuoteOut = 1 - easeIO(prog(p, 0.245, 0.285));
  const quoteOp = Math.min(pQuoteIn, pQuoteOut);

  const pBypass = easeIO(prog(p, 0.25, 0.42));
  const pFerry = prog(p, 0.58, 0.84);
  const pForceMarch = easeIO(prog(p, 0.83, 0.98));
  const isNight = p >= 0.57 && p <= 0.85;

  const camX = interpolate(p, [0, 0.28, 0.58, 0.80, 1], [220, 290, 320, 310, 235]);
  const camY = interpolate(p, [0, 0.28, 0.58, 0.80, 1], [290, 260, 200, 185, 25]);
  const camZoom = interpolate(p, [0, 0.30, 0.62, 0.80, 1], [1.08, 1.18, 1.64, 1.58, 1.14]);
  const tilt = interpolate(p, [0, 0.5, 1], [0.42, 0.48, 0.46]);

  useLayoutEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    const proj = (x: number, y: number, z = 0) => project3D(x, y, z, camX, camY, camZoom, tilt);

    drawBalkansMap3D(ctx, proj, false, isNight, f);

    if (isNight) {
      const mp = proj(335, 205, 0);
      const mg = ctx.createRadialGradient(mp.sx, mp.sy, 15, mp.sx, mp.sy, 380);
      mg.addColorStop(0, "rgba(255, 224, 130, 0.24)");
      mg.addColorStop(1, "rgba(10, 20, 27, 0)");
      ctx.fillStyle = mg;
      ctx.fillRect(0, 0, 1920, 1080);
    }

    for (let g = 0; g < 6; g++) {
      const pp = proj(95 + (g % 2) * 32, 310 + Math.floor(g / 2) * 20, 2);
      drawGalley(ctx, pp.sx, pp.sy, pp.sc * 0.85, f, g * 1.1, VENICE, "#DCE6EE", 1);
    }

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

    if (p < 0.25) {
      const cp = easeIO(prog(p, 0.01, 0.11));
      const cPath: [number, number][] = [[110, 145], [215, 250], [320, 465]];
      drawTacticalArrow(ctx, cPath, cp, GOLD_BRIGHT, "#4D370C", 7, proj, 0.85);
      const sp = samplePath(cPath, cp);
      const rp = proj(sp.x, sp.y, 2);
      drawMiniSoldier(ctx, "cavalry", "ottoman", rp.sx, rp.sy, rp.sc * 1.15, f, 0.5, 1.0, 1, false);
    }

    if (pFerry <= 0.01) {
      const mp = samplePath(bypassPath, pBypass);
      drawArmyColumn(
        ctx, mp.x, mp.y, "ottoman", 24, false, -1, pBypass > 0.02 && pBypass < 0.98 ? 1.0 : 0.15, f, proj,
        "MURAD II RETURNS", "40,000 ANATOLIAN ARMY", 1.0
      );
    } else if (pForceMarch <= 0.02) {
      const asiaLeft = Math.max(4, Math.round(24 * (1 - pFerry * 0.82)));
      const euroArrived = Math.max(4, Math.round(24 * pFerry));

      drawArmyColumn(ctx, 415, 220, "ottoman", asiaLeft, false, -1, 0.45, f, proj, "BOARDING IN ASIA", "1 GOLD DUCAT / MAN", 1 - pFerry * 0.55);
      drawArmyColumn(ctx, 250, 175, "ottoman", euroArrived, false, -1, 0.65, f, proj, "LANDING IN EUROPE", `${Math.round(pFerry * 40000).toLocaleString()} CROSSED`, Math.min(1, pFerry * 2.5));

      for (let g = 0; g < 8; g++) {
        const cyc = (pFerry * 5.5 + g * 0.37) % 2;
        const goingWest = cyc < 1;
        const t = goingWest ? cyc : 2 - cyc;
        const gx = 372 - t * 72 + (g % 2) * 8;
        const gy = 165 + g * 9;
        const pp = proj(gx, gy, 2);
        drawGalley(ctx, pp.sx, pp.sy, pp.sc * 0.85, f, g * 0.8, "#B88424", GOLD_BRIGHT, goingWest ? -1 : 1);
        if (goingWest) {
          drawMiniSoldier(ctx, "infantry", "ottoman", pp.sx - 6, pp.sy - 4, pp.sc * 0.52, f, g, 0.1, -1, false);
          drawMiniSoldier(ctx, "infantry", "ottoman", pp.sx + 6, pp.sy - 4, pp.sc * 0.52, f, g + 1, 0.1, -1, false);
        }
      }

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
      const fp = samplePath(forcePath, pForceMarch);
      drawArmyColumn(
        ctx, fp.x, fp.y, "ottoman", 28, false, -1, pForceMarch < 0.96 ? 1.0 : 0.2, f, proj,
        "MURAD'S FORCED MARCH", "200 MILES IN DAYS", 1.0
      );
      drawArmyColumn(ctx, 255, -135, "crusader", 16, true, 1, 0.1, f, proj, "CRUSADERS AT VARNA", "NO VENETIAN FLEET", 1.0);
    }
  }, [f, p, camX, camY, camZoom, tilt, isNight, pBypass, pFerry, pForceMarch]);

  const goldCount = Math.round(clamp01(pFerry) * 40000);
  const hudOp = easeOut(prog(p, 0.61, 0.65)) * (1 - easeOut(prog(p, 0.85, 0.90)));

  return (
    <AbsoluteFill>
      <canvas ref={canvasRef} width={1920} height={1080} style={{ width: 1920, height: 1080 }} />

      {/* Cutaway 0: Met Museum Armored Ottoman Horseman (Murad rides north with his Anatolian army!) */}
      <FullPlateCutaway
        src="p25_ottoman_courier.jpg"
        f={f}
        startF={Math.round(dur * 0.255)}
        endF={Math.round(dur * 0.325)}
        kicker="MURAD II RETURNS FROM RETIREMENT"
        title="ANATOLIAN VETERANS RIDE NORTH"
        subtitle="Answering his twelve-year-old son's ultimatum, Murad leads 40,000 troops toward the straits."
        panX={[-16, 16]}
        panY={[6, -6]}
        zoom={[1.03, 1.12]}
        accent={OTTOMAN}
      />

      {/* Glowing Cyan Blueprint FIG. 2: The Two-Strait Bottleneck (Dardanelles vs Bosphorus)! */}
      <BlueprintSchematic
        kind="straits"
        f={f}
        startF={Math.round(dur * 0.325)}
        endF={Math.round(dur * 0.405)}
      />

      {/* Cutaway 1: Aivazovsky's Constantinople & Bosphorus Strait (Genoese Galata) */}
      <FullPlateCutaway
        src="p11_galata_bosphorus.jpg"
        f={f}
        startF={Math.round(dur * 0.405)}
        endF={Math.round(dur * 0.505)}
        kicker="THE BOSPHORUS STRAIT  ·  GENOESE GALATA"
        title="A SECRET DEAL WITH VENICE'S RIVALS"
        subtitle="Blocked at the Dardanelles, Murad turns north to the Genoese merchants of Galata."
        panX={[-22, 18]}
        panY={[6, -8]}
        zoom={[1.03, 1.12]}
        accent={GOLD}
      />

      {/* Cutaway 2: Hammered 15th-Century Gold Ducat Coins + Slammed Stamp! */}
      <FullPlateCutaway
        src="p12_gold_ducat.jpg"
        f={f}
        startF={Math.round(dur * 0.505)}
        endF={Math.round(dur * 0.615)}
        kicker="THE PRICE OF CHRISTENDOM'S LAST CRUSADE"
        title="ONE GOLD DUCAT PER SOLDIER"
        subtitle="Genoese captains quietly accept Ottoman gold to ferry 40,000 troops past the Venetian blockade."
        panX={[16, -16]}
        panY={[-4, 8]}
        zoom={[1.04, 1.14]}
        accent={GOLD_BRIGHT}
      />
      <SlamStamp
        text="1 COIN / SOLDIER"
        f={f}
        startF={Math.round(dur * 0.555)}
        endF={Math.round(dur * 0.615)}
        x={1360}
        y={260}
        rotate={-7}
        color={GOLD_BRIGHT}
        size={52}
      />

      {/* Cutaway 3: Sweeping Renaissance Galley Fleet crossing the straits! */}
      <FullPlateCutaway
        src="p26_genoese_fleet.jpg"
        f={f}
        startF={Math.round(dur * 0.745)}
        endF={Math.round(dur * 0.825)}
        kicker="THE ULTIMATE IRONY OF 1444"
        title="CHRISTIAN SHIPS FERRY THE OTTOMAN ARMY"
        subtitle="40,000 soldiers, horses, and elite Janissaries slip silently into Europe behind the blockade."
        panX={[-20, 20]}
        panY={[6, -6]}
        zoom={[1.04, 1.13]}
        accent={OTTOMAN}
      />

      {/* Live Gold Ducat Ferry Ticker during 3D moonlit crossing */}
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
