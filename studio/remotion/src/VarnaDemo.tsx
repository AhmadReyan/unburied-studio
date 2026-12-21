import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export interface VarnaBeat {
  id: number;
  title: string;
  start_s: number;
  end_s: number;
  start_frame: number;
  end_frame: number;
}

export interface VarnaDemoProps {
  audioSrc: string;
  durationInFrames: number;
  beats: VarnaBeat[];
}

// ---------- Shared Palette & Typography ----------
const PARCH_LIGHT = "#E8D7B4";
const PARCH_DARK = "#C5A875";
const SEA_LIGHT = "#24404F";
const SEA_DARK = "#142630";
const INK = "#221811";
const INK_SOFT = "#4B3A2A";
const GOLD = "#E5B449";
const GOLD_BRIGHT = "#FFD670";
const OTTOMAN = "#146B48";
const OTTOMAN_LIGHT = "#229667";
const CRUSADER = "#A62626";
const CRUSADER_LIGHT = "#D44242";
const VENICE = "#225884";
const CREAM = "#FAF2DF";

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const prog = (f: number, a: number, b: number) => clamp01((f - a) / Math.max(1, b - a));
const easeIO = (t: number) => Easing.inOut(Easing.cubic)(clamp01(t));
const easeOut = (t: number) => Easing.out(Easing.cubic)(clamp01(t));

// ---------- Ambient Floating Embers & Vignette ----------
const Embers: React.FC<{ frame: number; count?: number; warm?: boolean }> = ({
  frame,
  count = 24,
  warm = true,
}) => {
  const dots = React.useMemo(() => {
    return Array.from({ length: count }, (_, i) => ({
      x0: ((i * 197 + 73) % 1920),
      y0: ((i * 313 + 121) % 1080),
      vx: ((i % 5) - 2) * 0.45 + 0.35,
      vy: -(0.7 + (i % 4) * 0.42),
      r: 2.2 + (i % 4) * 1.4,
      ph: i * 0.9,
    }));
  }, [count]);

  return (
    <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
      {dots.map((d, i) => {
        const x = ((d.x0 + frame * d.vx + Math.sin(frame * 0.03 + d.ph) * 18) % 1920 + 1920) % 1920;
        const y = ((d.y0 + frame * d.vy) % 1080 + 1080) % 1080;
        const a = 0.25 + 0.45 * (0.5 + 0.5 * Math.sin(frame * 0.08 + d.ph));
        return (
          <circle
            key={i}
            cx={x}
            cy={y}
            r={d.r}
            fill={warm ? GOLD_BRIGHT : "#FFE0A3"}
            opacity={a * 0.72}
          />
        );
      })}
    </svg>
  );
};

const Vignette: React.FC<{ strength?: number }> = ({ strength = 0.55 }) => (
  <div
    style={{
      position: "absolute",
      inset: 0,
      pointerEvents: "none",
      background: `radial-gradient(ellipse at center, rgba(16,12,8,0) 48%, rgba(12,9,6,${strength}) 100%)`,
    }}
  />
);

// ---------- Top-left Documentary Chapter/Date Pill ----------
const Badge: React.FC<{ text: string; frame: number; start?: number; end?: number }> = ({
  text,
  frame,
  start = 10,
  end = 9999,
}) => {
  const pIn = easeOut(prog(frame, start, start + 12));
  const pOut = 1 - easeOut(prog(frame, end - 10, end));
  const op = Math.min(pIn, pOut);
  if (op <= 0.01) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: 60,
        top: 52,
        opacity: op,
        transform: `translateX(${-24 * (1 - pIn)}px)`,
        background: "rgba(18, 20, 26, 0.90)",
        border: `2px solid ${GOLD}`,
        borderLeft: `10px solid ${GOLD}`,
        borderRadius: 10,
        padding: "14px 28px",
        color: CREAM,
        fontFamily: "Arial, sans-serif",
        fontWeight: 800,
        fontSize: 30,
        letterSpacing: 1.5,
        boxShadow: "0 10px 28px rgba(0,0,0,0.45)",
      }}
    >
      {text}
    </div>
  );
};

// =========================================================================
// SCENE 1: THE BROKEN TREATY (Parchment Scroll -> Tear in Half -> Iron Spear)
// =========================================================================
const Scene1Treaty: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const { fps } = useVideoConfig();
  const tearStart = Math.round(dur * 0.49); // right when narrator says "Six weeks later, a Crusade tore the treaty up"
  const tearP = easeIO(prog(f, tearStart, tearStart + 26));
  const spearP = easeOut(prog(f, tearStart + 10, tearStart + 34));
  const scrollIn = spring({ frame: f, fps, config: { damping: 14, stiffness: 80 } });
  const zoom = interpolate(f, [0, dur], [1.0, 1.07]);
  const inkLineP = easeIO(prog(f, 35, 110));
  const abdicateP = easeOut(prog(f, 125, 155));

  // Jagged vertical tear path at x = 960
  const tearOffset = tearP * 76;
  const rot = tearP * 4.5;

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at 50% 45%, #34281E 0%, #17120E 100%)`,
        overflow: "hidden",
      }}
    >
      {/* Subtle dark cartography gridlines */}
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, opacity: 0.14 }}>
        {Array.from({ length: 16 }, (_, i) => (
          <line key={`v${i}`} x1={i * 128} y1={0} x2={i * 128} y2={1080} stroke={GOLD} strokeWidth={1} />
        ))}
        {Array.from({ length: 10 }, (_, i) => (
          <line key={`h${i}`} x1={0} y1={i * 120} x2={1920} y2={i * 120} stroke={GOLD} strokeWidth={1} />
        ))}
        <circle cx={960} cy={540} r={440} fill="none" stroke={GOLD} strokeWidth={1.5} strokeDasharray="8 10" />
      </svg>

      <div
        style={{
          position: "absolute",
          inset: 0,
          transform: `scale(${zoom})`,
          transformOrigin: "center center",
        }}
      >
        <svg width={1920} height={1080} viewBox="0 0 1920 1080">
          <defs>
            <linearGradient id="parchG" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#F0E1BE" />
              <stop offset="100%" stopColor="#D3B680" />
            </linearGradient>
            <clipPath id="leftHalf">
              <polygon points="0,0 960,0 946,160 976,260 944,390 972,520 942,650 974,770 950,900 960,1080 0,1080" />
            </clipPath>
            <clipPath id="rightHalf">
              <polygon points="960,0 1920,0 1920,1080 960,1080 950,900 974,770 942,650 972,520 944,390 976,260 946,160" />
            </clipPath>
            <filter id="shadow" x="-10%" y="-10%" width="130%" height="130%">
              <feDropShadow dx="0" dy="18" stdDeviation="16" floodColor="#000" floodOpacity="0.6" />
            </filter>
          </defs>

          {/* Animated Iron Spear sliding diagonally behind torn treaty */}
          <g
            opacity={spearP}
            transform={`translate(${(1 - spearP) * -420}, ${(1 - spearP) * 260})`}
          >
            <line x1={240} y1={930} x2={1570} y2={200} stroke="#4A3524" strokeWidth={24} strokeLinecap="round" />
            <line x1={240} y1={930} x2={1570} y2={200} stroke="#735339" strokeWidth={8} strokeLinecap="round" />
            {/* Steel spearhead */}
            <polygon
              points="1545,214 1735,108 1590,260 1560,232"
              fill="#D4DCE3"
              stroke="#1C2228"
              strokeWidth={4}
            />
            <line x1={1568} y1={222} x2={1710} y2={125} stroke="#FFFFFF" strokeWidth={3} opacity={0.7} />
          </g>

          {/* Render BOTH halves of the parchment scroll so it tears cleanly down the center! */}
          {[
            { clip: "url(#leftHalf)", dx: -tearOffset, dy: tearP * 18, deg: -rot },
            { clip: "url(#rightHalf)", dx: tearOffset, dy: tearP * 28, deg: rot },
          ].map((half, idx) => (
            <g
              key={idx}
              clipPath={half.clip}
              transform={`translate(${half.dx}, ${half.dy + (1 - scrollIn) * 80}) rotate(${half.deg} 960 540)`}
              opacity={scrollIn}
              filter="url(#shadow)"
            >
              {/* Ornate parchment document */}
              <rect x={410} y={190} width={1100} height={680} rx={16} fill="url(#parchG)" stroke={INK} strokeWidth={7} />
              <rect x={436} y={216} width={1048} height={628} rx={8} fill="none" stroke="#8C6B43" strokeWidth={3} />

              {/* Header */}
              <text x={960} y={306} textAnchor="middle" fill={INK_SOFT} fontSize={32} fontWeight="bold" fontFamily="Georgia, serif" letterSpacing={5}>
                AUGUST 1444  ·  TEN-YEAR TRUCE
              </text>
              <text x={960} y={394} textAnchor="middle" fill={INK} fontSize={78} fontWeight="bold" fontFamily="Georgia, serif" letterSpacing={3}>
                PEACE OF SZEGED
              </text>
              <line x1={620} y1={426} x2={1300} y2={426} stroke={CRUSADER} strokeWidth={5} />

              {/* Decorative Treaty Clauses */}
              <text x={960} y={495} textAnchor="middle" fill={INK} fontSize={36} fontFamily="Georgia, serif">
                Sworn Between Sultan Murad II &amp; Christian Europe
              </text>
              <line x1={550} y1={542} x2={550 + 820 * inkLineP} y2={542} stroke={INK_SOFT} strokeWidth={4} strokeDasharray="16 10" opacity={0.65} />
              <line x1={600} y1={584} x2={600 + 720 * inkLineP} y2={584} stroke={INK_SOFT} strokeWidth={4} strokeDasharray="12 12" opacity={0.55} />

              {/* Red Wax Seal at bottom center */}
              <circle cx={960} cy={712} r={66} fill={CRUSADER} stroke="#591212" strokeWidth={6} />
              <circle cx={960} cy={712} r={50} fill="none" stroke={GOLD_BRIGHT} strokeWidth={3} strokeDasharray="6 4" />
              <text x={960} y={726} textAnchor="middle" fill={GOLD_BRIGHT} fontSize={36} fontWeight="bold" fontFamily="Georgia, serif">
                1444
              </text>
            </g>
          ))}

          {/* Dramatic red flash along tear line right at tear moment */}
          {tearP > 0.02 && tearP < 0.85 && (
            <polyline
              points="960,185 946,280 976,380 944,500 972,620 942,740 960,875"
              fill="none"
              stroke={GOLD_BRIGHT}
              strokeWidth={10 * (1 - tearP)}
              opacity={(1 - tearP) * 0.9}
            />
          )}
        </svg>
      </div>

      {/* Bottom documentary status strip: Murad retires -> Mehmed Age 12 -> Broken! */}
      <div
        style={{
          position: "absolute",
          bottom: 58,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          gap: 28,
          opacity: abdicateP,
          transform: `translateY(${24 * (1 - abdicateP)}px)`,
        }}
      >
        {[
          { label: "MURAD II ABDICATES", sub: "Retires to Anatolia", bg: OTTOMAN, active: true },
          { label: "NEW SULTAN: MEHMED II", sub: "12 Years Old", bg: "#8A6018", active: true },
          { label: "TREATY BROKEN", sub: "6 Weeks Later", bg: CRUSADER, active: tearP > 0.1 },
        ].map((card, i) => (
          <div
            key={i}
            style={{
              background: card.active ? "rgba(18,20,26,0.92)" : "rgba(18,20,26,0.45)",
              border: `2px solid ${card.active ? GOLD : "#554B3E"}`,
              borderTop: `8px solid ${card.bg}`,
              borderRadius: 10,
              padding: "14px 32px",
              minWidth: 340,
              textAlign: "center",
              opacity: card.active ? 1 : 0.35,
              transform: `scale(${card.active ? 1 : 0.96})`,
            }}
          >
            <div style={{ color: CREAM, fontFamily: "Arial, sans-serif", fontWeight: 900, fontSize: 26, letterSpacing: 1 }}>
              {card.label}
            </div>
            <div style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 600, fontSize: 21, marginTop: 4 }}>
              {card.sub}
            </div>
          </div>
        ))}
      </div>

      <Embers frame={f} count={26} />
      <Vignette />
      <Badge text="AUGUST 1444  ·  THE OTTOMAN EMPIRE" frame={f} start={8} end={dur - 12} />
    </AbsoluteFill>
  );
};

// =========================================================================
// SHARED STRATEGIC MAP SVG (Balkans, Danube, Black Sea, Varna, Straits, Anatolia)
// Used by Scene 2 (Crusader March & Venetian Blockade) and Scene 3 (Genoese Crossing)
// =========================================================================
const StrategicMapBase: React.FC = () => (
  <>
    <defs>
      <linearGradient id="seaGrad" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stopColor={SEA_LIGHT} />
        <stop offset="100%" stopColor={SEA_DARK} />
      </linearGradient>
      <linearGradient id="landGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor={PARCH_LIGHT} />
        <stop offset="100%" stopColor={PARCH_DARK} />
      </linearGradient>
    </defs>

    {/* Sea background (Black Sea + Aegean + Marmara) */}
    <rect x={0} y={0} width={1920} height={1080} fill="url(#seaGrad)" />

    {/* Subtle cartography rhumb lines on water */}
    <g opacity={0.18} stroke={GOLD} strokeWidth={1}>
      <line x1={1460} y1={280} x2={1920} y2={60} />
      <line x1={1460} y1={280} x2={1920} y2={540} />
      <line x1={1460} y1={280} x2={1120} y2={0} />
      <line x1={1460} y1={280} x2={1140} y2={680} />
      <circle cx={1460} cy={280} r={90} fill="none" strokeDasharray="4 6" />
    </g>

    {/* European Landmass (Hungary, Serbia, Wallachia, Bulgaria, Thrace, Greece) */}
    <path
      d="M -40,-40 L 1240,-40 L 1180,140 L 1150,245 L 1165,335 L 1140,425 L 1125,525 L 1165,595 L 1225,650 L 1210,670 L 1135,690 L 1060,720 L 1015,755 L 985,785 L 945,765 L 895,770 L 820,825 L 745,895 L 680,1080 L -40,1080 Z"
      fill="url(#landGrad)"
      stroke={INK}
      strokeWidth={4}
    />

    {/* Anatolia / Asian Ottoman Landmass (right & bottom-right across Bosphorus & Dardanelles) */}
    <path
      d="M 1242,646 L 1365,612 L 1545,585 L 1760,575 L 1960,565 L 1960,1120 L 965,1120 L 995,975 L 1015,825 L 1038,780 L 1125,750 L 1195,720 L 1236,685 Z"
      fill="#D4B582"
      stroke={INK}
      strokeWidth={4}
    />

    {/* Danube River winding from Hungary east to the Black Sea */}
    <path
      d="M 110,120 C 260,175 340,255 480,290 C 640,325 815,300 960,265 C 1045,245 1110,210 1162,185"
      fill="none"
      stroke="#31607A"
      strokeWidth={9}
      strokeLinecap="round"
    />
    <path
      d="M 110,120 C 260,175 340,255 480,290 C 640,325 815,300 960,265 C 1045,245 1110,210 1162,185"
      fill="none"
      stroke="#6BA3BE"
      strokeWidth={3}
      strokeLinecap="round"
    />

    {/* Balkan Mountain Ridges (stylized cartographic peaks) */}
    <g stroke="#6E553A" strokeWidth={2.5} fill="#B89968" opacity={0.75}>
      {[
        [540, 445], [590, 435], [645, 442], [705, 430], [765, 438], [825, 428], [885, 438], [945, 430],
      ].map(([mx, my], idx) => (
        <polygon key={idx} points={`${mx - 26},${my + 18} ${mx},${my - 18} ${mx + 26},${my + 18}`} />
      ))}
    </g>

    {/* Water & Region Labels */}
    <text x={1515} y={320} textAnchor="middle" fill="#89B3C7" fontSize={40} fontStyle="italic" fontFamily="Georgia, serif" letterSpacing={8} opacity={0.85}>
      BLACK SEA
    </text>
    <text x={875} y={965} textAnchor="middle" fill="#89B3C7" fontSize={30} fontStyle="italic" fontFamily="Georgia, serif" letterSpacing={5} opacity={0.8}>
      AEGEAN SEA
    </text>
    <text x={1560} y={840} textAnchor="middle" fill="#5D442A" fontSize={42} fontWeight="bold" fontFamily="Georgia, serif" letterSpacing={6} opacity={0.8}>
      ANATOLIA
    </text>
    <text x={335} y={135} textAnchor="middle" fill="#5D442A" fontSize={34} fontWeight="bold" fontFamily="Georgia, serif" letterSpacing={5} opacity={0.8}>
      HUNGARY
    </text>
    <text x={710} y={272} textAnchor="middle" fill="#2A4F66" fontSize={22} fontStyle="italic" fontWeight="bold" fontFamily="Georgia, serif" letterSpacing={3}>
      DANUBE RIVER
    </text>

    {/* Key Cities */}
    {[
      { name: "SZEGED", x: 290, y: 185, major: false },
      { name: "NICOPOLIS", x: 760, y: 312, major: false },
      { name: "VARNA", x: 1142, y: 398, major: true },
      { name: "CONSTANTINOPLE", x: 1218, y: 668, major: true },
      { name: "DARDANELLES", x: 1020, y: 768, major: false },
    ].map((c, idx) => (
      <g key={idx}>
        <circle cx={c.x} cy={c.y} r={c.major ? 10 : 7} fill={c.major ? GOLD_BRIGHT : CREAM} stroke={INK} strokeWidth={3} />
        <text
          x={c.x + (c.name === "VARNA" ? 18 : c.name === "CONSTANTINOPLE" ? -16 : 0)}
          y={c.y + (c.name === "VARNA" ? 8 : c.name === "CONSTANTINOPLE" ? -18 : -16)}
          textAnchor={c.name === "VARNA" ? "start" : c.name === "CONSTANTINOPLE" ? "end" : "middle"}
          fill={INK}
          fontSize={c.major ? 25 : 20}
          fontWeight="bold"
          fontFamily="Arial, sans-serif"
          letterSpacing={1.5}
          stroke={CREAM}
          strokeWidth={4}
          paintOrder="stroke"
        >
          {c.name}
        </text>
      </g>
    ))}
  </>
);

// =========================================================================
// SCENE 2: THE TRAP AT THE STRAITS (Kings & Generals Animated Campaign Map)
// =========================================================================
const Scene2MapTrap: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const marchP = easeIO(prog(f, 15, Math.round(dur * 0.52)));
  const blockStart = Math.round(dur * 0.48);
  const blockP = easeOut(prog(f, blockStart, blockStart + 36));
  const camScale = interpolate(f, [0, dur], [1.04, 1.18]);
  const camX = interpolate(f, [0, dur], [40, -110]);
  const camY = interpolate(f, [0, dur], [30, -70]);

  // Crusader march path points interpolated for leading army counter
  const routePts: [number, number][] = [
    [290, 185], [470, 290], [660, 320], [860, 310], [1020, 355], [1128, 396],
  ];
  const segFloat = marchP * (routePts.length - 1);
  const segI = Math.min(routePts.length - 2, Math.floor(segFloat));
  const segT = segFloat - segI;
  const armyX = routePts[segI][0] + (routePts[segI + 1][0] - routePts[segI][0]) * segT;
  const armyY = routePts[segI][1] + (routePts[segI + 1][1] - routePts[segI][1]) * segT;

  return (
    <AbsoluteFill style={{ background: SEA_DARK, overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          transform: `translate(${camX}px, ${camY}px) scale(${camScale})`,
          transformOrigin: "55% 48%",
        }}
      >
        <svg width={1920} height={1080} viewBox="0 0 1920 1080">
          <StrategicMapBase />

          {/* Animated Glowing Crusader March Path (dashed crimson arrow!) */}
          <path
            d="M 290,185 Q 470,295 660,320 T 1020,355 L 1122,396"
            fill="none"
            stroke={CRUSADER_LIGHT}
            strokeWidth={10}
            strokeLinecap="round"
            strokeDasharray="1200"
            strokeDashoffset={1200 * (1 - marchP)}
          />

          {/* Marching Crusader Army Counter (King Wladyslaw & Hunyadi) */}
          <g transform={`translate(${armyX}, ${armyY - 26})`}>
            <rect x={-72} y={-28} width={144} height={54} rx={8} fill={CRUSADER} stroke={CREAM} strokeWidth={3.5} />
            <line x1={-46} y1={-12} x2={-46} y2={12} stroke={CREAM} strokeWidth={5} />
            <line x1={-58} y1={0} x2={-34} y2={0} stroke={CREAM} strokeWidth={5} />
            <text x={14} y={-2} textAnchor="middle" fill={CREAM} fontSize={20} fontWeight="bold" fontFamily="Arial, sans-serif">
              20,000
            </text>
            <text x={14} y={18} textAnchor="middle" fill={GOLD_BRIGHT} fontSize={13} fontWeight="bold" fontFamily="Arial, sans-serif">
              CRUSADERS
            </text>
          </g>

          {/* Ottoman Army Waiting in Anatolia */}
          <g transform="translate(1415, 735)">
            <rect x={-78} y={-28} width={156} height={56} rx={8} fill={OTTOMAN} stroke={GOLD_BRIGHT} strokeWidth={3.5} />
            <circle cx={-48} cy={0} r={12} fill={GOLD_BRIGHT} />
            <circle cx={-42} cy={0} r={10} fill={OTTOMAN} />
            <text x={18} y={-2} textAnchor="middle" fill={CREAM} fontSize={20} fontWeight="bold" fontFamily="Arial, sans-serif">
              MURAD II
            </text>
            <text x={18} y={18} textAnchor="middle" fill={GOLD_BRIGHT} fontSize={13} fontWeight="bold" fontFamily="Arial, sans-serif">
              TRAPPED IN ASIA
            </text>
          </g>

          {/* Venetian Warships sailing into Dardanelles & slamming blockade bars shut! */}
          {blockP > 0.02 && (
            <g opacity={blockP}>
              {/* Pulsing red blockade seal across Dardanelles */}
              <line
                x1={975}
                y1={748}
                x2={1062}
                y2={805}
                stroke={CRUSADER_LIGHT}
                strokeWidth={12}
                strokeLinecap="round"
              />
              <line
                x1={975}
                y1={805}
                x2={1062}
                y2={748}
                stroke={CRUSADER_LIGHT}
                strokeWidth={12}
                strokeLinecap="round"
              />
              {/* 3 Venetian Galleys sailing in from Aegean */}
              {[0, 1, 2].map((gi) => {
                const gx = 910 + gi * 36 + (1 - blockP) * -130;
                const gy = 825 - gi * 22 + (1 - blockP) * 90;
                return (
                  <g key={gi} transform={`translate(${gx}, ${gy})`}>
                    <path d="M -22,0 L 22,0 L 14,12 L -14,12 Z" fill={VENICE} stroke={CREAM} strokeWidth={2.5} />
                    <polygon points="0,-20 0,-2 15,-6" fill={CREAM} />
                  </g>
                );
              })}
              {/* Blockade Callout Tag */}
              <g transform="translate(885, 868)">
                <rect x={-128} y={-22} width={256} height={42} rx={7} fill="rgba(18,22,30,0.92)" stroke={CRUSADER_LIGHT} strokeWidth={2.5} />
                <text x={0} y={6} textAnchor="middle" fill={CREAM} fontSize={18} fontWeight="bold" fontFamily="Arial, sans-serif" letterSpacing={1}>
                  VENETIAN BLOCKADE
                </text>
              </g>
            </g>
          )}
        </svg>
      </div>
      <Vignette strength={0.48} />
      <Badge text="OCTOBER 1444  ·  THE CRUSADER ADVANCE" frame={f} start={10} end={dur - 12} />
    </AbsoluteFill>
  );
};

// =========================================================================
// SCENE 3: MEHMED'S LETTER -> GENOESE SECRET BOSPHORUS CROSSING + COIN COUNTER
// =========================================================================
const Scene3Bosphorus: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const quoteEnd = Math.round(dur * 0.36);
  const quoteAlpha = Math.min(easeOut(prog(f, 0, 16)), 1 - easeOut(prog(f, quoteEnd - 16, quoteEnd)));
  const crossStart = quoteEnd - 8;
  const crossP = easeIO(prog(f, crossStart, dur - 24));
  const crossedCount = Math.round(40000 * crossP);

  // Smooth zoom right onto the Bosphorus Strait (x=1230, y=655)
  const zoom = interpolate(f, [crossStart, dur], [1.75, 2.25], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ background: SEA_DARK, overflow: "hidden" }}>
      {/* Close-up Tactical Map centered on Constantinople & Bosphorus */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          transform: `translate(${-680}px, ${-240}px) scale(${zoom})`,
          transformOrigin: "64% 61%",
        }}
      >
        <svg width={1920} height={1080} viewBox="0 0 1920 1080">
          <StrategicMapBase />

          {/* Glowing Secret Bosphorus Crossing Corridor */}
          {crossP > 0.01 && (
            <g>
              {/* Animated gold crossing arrow from Asia -> Europe across Bosphorus */}
              <path
                d="M 1320,662 Q 1272,642 1222,638"
                fill="none"
                stroke={GOLD_BRIGHT}
                strokeWidth={7}
                strokeDasharray="14 8"
                strokeDashoffset={-f * 2.2}
              />

              {/* 4 Animated Genoese Merchant Galleys shuttling back and forth! */}
              {[0, 1, 2, 3].map((si) => {
                const cycle = ((f * 0.028 + si * 0.25) % 1);
                const dir = cycle < 0.5 ? cycle * 2 : (1 - cycle) * 2;
                const sx = 1285 - dir * 56;
                const sy = 626 + si * 14;
                return (
                  <g key={si} transform={`translate(${sx}, ${sy})`}>
                    <ellipse cx={0} cy={6} rx={14} ry={4} fill="none" stroke="#89C9DF" strokeWidth={1.5} opacity={0.65} />
                    <path d="M -11,0 L 11,0 L 7,6 L -7,6 Z" fill={GOLD} stroke={INK} strokeWidth={1.5} />
                    <polygon points="0,-12 0,-1 8,-4" fill={CREAM} stroke={INK} strokeWidth={1} />
                  </g>
                );
              })}

              {/* Multiplying Ottoman Troop Blocks arriving on European side! */}
              {[0, 1, 2, 3, 4, 5].map((bi) => {
                const appear = clamp01((crossP - bi * 0.14) / 0.18);
                if (appear <= 0.02) return null;
                const bx = 1170 - (bi % 3) * 34;
                const by = 578 + Math.floor(bi / 3) * 26;
                return (
                  <g key={bi} opacity={appear} transform={`translate(${bx}, ${by}) scale(${0.7 + 0.3 * appear})`}>
                    <rect x={-14} y={-9} width={28} height={18} rx={3} fill={OTTOMAN} stroke={GOLD_BRIGHT} strokeWidth={2} />
                  </g>
                );
              })}

              {/* Genoese Label */}
              <g transform="translate(1335, 590)">
                <rect x={-78} y={-15} width={156} height={28} rx={5} fill="rgba(18,22,28,0.92)" stroke={GOLD} strokeWidth={1.8} />
                <text x={0} y={4} textAnchor="middle" fill={GOLD_BRIGHT} fontSize={12} fontWeight="bold" fontFamily="Arial, sans-serif">
                  GENOESE GALLEYS
                </text>
              </g>
            </g>
          )}
        </svg>
      </div>

      {/* Live Gold Coin / Troop Counter HUD during crossing */}
      {crossP > 0.02 && (
        <div
          style={{
            position: "absolute",
            right: 68,
            bottom: 64,
            background: "rgba(15, 19, 25, 0.94)",
            border: `3px solid ${GOLD}`,
            borderRadius: 14,
            padding: "24px 36px",
            minWidth: 460,
            boxShadow: "0 14px 40px rgba(0,0,0,0.6)",
            opacity: easeOut(prog(f, crossStart, crossStart + 18)),
          }}
        >
          <div style={{ color: GOLD_BRIGHT, fontSize: 22, fontWeight: 800, fontFamily: "Arial, sans-serif", letterSpacing: 2 }}>
            GENOESE FERRY TOLL  ·  BOSPHORUS
          </div>
          <div style={{ display: "flex", alignItems: "baseline", gap: 18, marginTop: 10 }}>
            <div style={{ color: CREAM, fontSize: 64, fontWeight: 900, fontFamily: "Impact, Arial, sans-serif", letterSpacing: 1 }}>
              {crossedCount.toLocaleString()}
            </div>
            <div style={{ color: OTTOMAN_LIGHT, fontSize: 26, fontWeight: 800, fontFamily: "Arial, sans-serif" }}>
              OTTOMANS CROSSED
            </div>
          </div>
          <div style={{ marginTop: 12, height: 10, background: "#2A313C", borderRadius: 6, overflow: "hidden" }}>
            <div style={{ width: `${crossP * 100}%`, height: "100%", background: `linear-gradient(90deg, ${OTTOMAN}, ${GOLD_BRIGHT})` }} />
          </div>
          <div style={{ color: GOLD, fontSize: 23, fontWeight: 700, fontFamily: "Arial, sans-serif", marginTop: 10 }}>
            Price: 1 Gold Ducat per Soldier  ({crossedCount.toLocaleString()} Ducats)
          </div>
        </div>
      )}

      {/* Opening Kinetic Quote Card: 12-Year-Old Mehmed II's Letter */}
      {quoteAlpha > 0.01 && (
        <AbsoluteFill
          style={{
            background: `rgba(16, 13, 10, ${0.84 * quoteAlpha})`,
            justifyContent: "center",
            alignItems: "center",
            opacity: quoteAlpha,
          }}
        >
          <div style={{ maxWidth: 1380, textAlign: "center", padding: "0 60px" }}>
            <div style={{ color: GOLD, fontSize: 30, fontWeight: 800, fontFamily: "Arial, sans-serif", letterSpacing: 4, marginBottom: 26 }}>
              LETTER FROM 12-YEAR-OLD SULTAN MEHMED II TO MURAD II
            </div>
            <div
              style={{
                color: CREAM,
                fontSize: 66,
                fontWeight: 700,
                fontFamily: "Georgia, serif",
                fontStyle: "italic",
                lineHeight: 1.28,
              }}
            >
              “If I am the sultan, I order you to come and lead my army.”
            </div>
            <div
              style={{
                width: `${420 * easeOut(prog(f, 12, 42))}px`,
                height: 6,
                background: GOLD,
                margin: "34px auto 0",
                borderRadius: 3,
              }}
            />
          </div>
        </AbsoluteFill>
      )}

      <Vignette strength={0.5} />
      <Badge text="BOSPHORUS STRAIT  ·  THE SECRET CROSSING" frame={f} start={crossStart + 4} end={dur - 10} />
    </AbsoluteFill>
  );
};

// =========================================================================
// SCENE 4: ARMIES AT VARNA (Historia Civilis / Vox Force Comparison + Spear)
// =========================================================================
const Scene4Forces: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  const { fps } = useVideoConfig();
  const barCrus = spring({ frame: f - 14, fps, config: { damping: 16, stiffness: 70 } });
  const barOtto = spring({ frame: f - 28, fps, config: { damping: 16, stiffness: 70 } });
  const spearReveal = easeOut(prog(f, Math.round(dur * 0.56), Math.round(dur * 0.74)));

  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 45%, #EFE0BE 0%, #CBB080 100%)` }}>
      {/* Classic parchment double border */}
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        <rect x={44} y={44} width={1832} height={992} fill="none" stroke={INK} strokeWidth={6} />
        <rect x={60} y={60} width={1800} height={960} fill="none" stroke="#8C6B43" strokeWidth={2.5} />
      </svg>

      {/* Header */}
      <div style={{ position: "absolute", top: 96, width: "100%", textAlign: "center" }}>
        <div style={{ color: INK_SOFT, fontSize: 30, fontWeight: 800, fontFamily: "Arial, sans-serif", letterSpacing: 5 }}>
          NOVEMBER 10, 1444  ·  OUTSIDE VARNA
        </div>
        <div style={{ color: INK, fontSize: 82, fontWeight: 900, fontFamily: "Impact, Arial, sans-serif", letterSpacing: 3, marginTop: 8 }}>
          THE OPPOSING ARMIES
        </div>
      </div>

      {/* Animated Proportional Force Bars */}
      <div style={{ position: "absolute", top: 280, left: 130, right: 130, display: "flex", flexDirection: "column", gap: 42 }}>
        {/* CRUSADERS */}
        <div style={{ background: "rgba(255,250,238,0.82)", border: `4px solid ${INK}`, borderRadius: 14, padding: "26px 36px", boxShadow: "0 10px 24px rgba(0,0,0,0.14)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <div style={{ color: CRUSADER, fontSize: 44, fontWeight: 900, fontFamily: "Impact, Arial, sans-serif", letterSpacing: 1.5 }}>
              CHRISTIAN CRUSADERS  (WŁADYSŁAW III &amp; JOHN HUNYADI)
            </div>
            <div style={{ color: INK, fontSize: 46, fontWeight: 900, fontFamily: "Impact, Arial, sans-serif" }}>
              ~20,000 MEN
            </div>
          </div>
          <div style={{ marginTop: 18, height: 42, background: "#D8C6A3", borderRadius: 8, overflow: "hidden", border: `3px solid ${INK}` }}>
            <div style={{ width: `${38 * barCrus}%`, height: "100%", background: `linear-gradient(90deg, ${CRUSADER}, ${CRUSADER_LIGHT})` }} />
          </div>
          <div style={{ display: "flex", gap: 36, marginTop: 14, color: INK_SOFT, fontSize: 24, fontWeight: 700, fontFamily: "Arial, sans-serif" }}>
            <span>▪ Polish &amp; Hungarian Heavy Knights</span>
            <span>▪ Mobile Wagon Fort (Wagenburg)</span>
            <span>▪ Wallachian Light Cavalry</span>
          </div>
        </div>

        {/* OTTOMANS */}
        <div style={{ background: "rgba(255,250,238,0.82)", border: `4px solid ${INK}`, borderRadius: 14, padding: "26px 36px", boxShadow: "0 10px 24px rgba(0,0,0,0.14)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <div style={{ color: OTTOMAN, fontSize: 44, fontWeight: 900, fontFamily: "Impact, Arial, sans-serif", letterSpacing: 1.5 }}>
              OTTOMAN ARMY  (SULTAN MURAD II)
            </div>
            <div style={{ color: INK, fontSize: 46, fontWeight: 900, fontFamily: "Impact, Arial, sans-serif" }}>
              40,000 – 60,000 MEN
            </div>
          </div>
          <div style={{ marginTop: 18, height: 42, background: "#D8C6A3", borderRadius: 8, overflow: "hidden", border: `3px solid ${INK}` }}>
            <div style={{ width: `${92 * barOtto}%`, height: "100%", background: `linear-gradient(90deg, ${OTTOMAN}, ${OTTOMAN_LIGHT}, ${GOLD})` }} />
          </div>
          <div style={{ display: "flex", gap: 36, marginTop: 14, color: INK_SOFT, fontSize: 24, fontWeight: 700, fontFamily: "Arial, sans-serif" }}>
            <span>▪ Anatolian &amp; Rumelian Sipahi Wings</span>
            <span style={{ color: OTTOMAN, fontWeight: 900 }}>★ Fortified Janissary Guard Square</span>
            <span>▪ 2× to 3× Numerical Advantage</span>
          </div>
        </div>
      </div>

      {/* Bottom Spear + Torn Peace Treaty Banner */}
      <div
        style={{
          position: "absolute",
          bottom: 92,
          left: 130,
          right: 130,
          opacity: spearReveal,
          transform: `translateY(${28 * (1 - spearReveal)}px)`,
          background: INK,
          border: `3px solid ${GOLD}`,
          borderRadius: 12,
          padding: "20px 38px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <div style={{ color: GOLD_BRIGHT, fontSize: 32, fontWeight: 900, fontFamily: "Arial, sans-serif", letterSpacing: 1.5 }}>
          AT THE FRONT OF THE OTTOMAN LINE:
        </div>
        <div style={{ color: CREAM, fontSize: 30, fontWeight: 700, fontFamily: "Georgia, serif", fontStyle: "italic" }}>
          The torn Peace of Szeged treaty, nailed to a spear
        </div>
      </div>

      <Vignette strength={0.35} />
    </AbsoluteFill>
  );
};

// =========================================================================
// SCENE 5: LIVE KINGS & GENERALS ANIMATED BATTLE OF VARNA + TITLE REVEAL
// =========================================================================
const Scene5Battle: React.FC<{ f: number; dur: number }> = ({ f, dur }) => {
  // Exact animation phases locked to Beat 5 narration
  const flankP = easeIO(prog(f, 15, 165));           // Hunyadi shatters BOTH Ottoman wings!
  const chargeP = easeIO(prog(f, 185, 315));         // King Wladyslaw recklessly charges straight into Janissary square!
  const trapP = easeOut(prog(f, 315, 375));          // Encircled & unhorsed by veteran Janissary!
  const collapseP = easeIO(prog(f, 385, 490));       // Crusade shatters and retreats
  const titleP = easeOut(prog(f, dur - 98, dur - 60)); // Closing cinematic title reveal

  // Camera smoothly zooms toward the Janissary Square during Wladyslaw's fatal charge!
  const zoom = interpolate(f, [0, 175, 340, dur - 95], [1.0, 1.05, 1.24, 1.08], { extrapolateRight: "clamp" });
  const camY = interpolate(f, [175, 340, dur - 95], [0, 48, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  // Troop positions animated cleanly
  // Ottoman left (Anatolian) & right (Rumelian) wings pushed backward by Hunyadi
  const ottoLeftX = 560 - flankP * 170;
  const ottoLeftY = 390 - flankP * 115;
  const ottoRightX = 1360 + flankP * 150;
  const ottoRightY = 390 - flankP * 110;

  // Crusader flanks advancing, then collapsing after King falls
  const crusLeftX = 600 - flankP * 110 + collapseP * 120;
  const crusLeftY = 670 - flankP * 185 + collapseP * 210;
  const crusRightX = 1320 + flankP * 105 - collapseP * 90;
  const crusRightY = 670 - flankP * 180 + collapseP * 210;

  // King Wladyslaw's royal knight block charging straight up into Janissary square (960, 415)
  const kingX = 960;
  const kingY = 710 - chargeP * 285;

  const UnitBlock: React.FC<{
    x: number; y: number; w?: number; h?: number; color: string; stroke: string; label: string; sub?: string; opacity?: number; rot?: number;
  }> = ({ x, y, w = 165, h = 54, color, stroke, label, sub, opacity = 1, rot = 0 }) => (
    <g transform={`translate(${x}, ${y}) rotate(${rot})`} opacity={opacity}>
      <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={7} fill={color} stroke={stroke} strokeWidth={3.5} />
      <text x={0} y={sub ? -3 : 7} textAnchor="middle" fill={CREAM} fontSize={19} fontWeight="bold" fontFamily="Arial, sans-serif">
        {label}
      </text>
      {sub && (
        <text x={0} y={17} textAnchor="middle" fill={GOLD_BRIGHT} fontSize={13} fontWeight="bold" fontFamily="Arial, sans-serif">
          {sub}
        </text>
      )}
    </g>
  );

  return (
    <AbsoluteFill style={{ background: PARCH_DARK, overflow: "hidden" }}>
      <div style={{ position: "absolute", inset: 0, transform: `translateY(${camY}px) scale(${zoom})`, transformOrigin: "50% 44%" }}>
        <svg width={1920} height={1080} viewBox="0 0 1920 1080">
          {/* Parchment Battlefield Terrain */}
          <rect x={0} y={0} width={1920} height={1080} fill="#DEC89E" />

          {/* Franga Plateau Topographic Ridges (top) */}
          <path d="M -20,235 Q 480,175 960,210 T 1740,185 L 1940,185 L 1940,-20 L -20,-20 Z" fill="#C2A36E" stroke="#7E623F" strokeWidth={3} />
          <path d="M -20,145 Q 520,100 960,128 T 1700,110 L 1940,110 L 1940,-20 L -20,-20 Z" fill="#AE8D59" opacity={0.7} />
          <text x={240} y={115} fill="#5C4428" fontSize={24} fontWeight="bold" fontFamily="Georgia, serif" letterSpacing={5}>
            FRANGA PLATEAU
          </text>

          {/* Black Sea Coast (right edge) */}
          <path d="M 1690,-20 C 1650,260 1720,560 1660,1100 L 1940,1100 L 1940,-20 Z" fill={SEA_LIGHT} stroke={INK} strokeWidth={4} />
          <text x={1805} y={540} textAnchor="middle" fill="#89B3C7" fontSize={30} fontStyle="italic" fontFamily="Georgia, serif" letterSpacing={6} transform="rotate(-90 1805 540)">
            BLACK SEA
          </text>

          {/* Lake Varna Marshes (bottom-left) */}
          <path d="M -20,865 C 240,845 520,905 790,945 C 1020,975 1180,1010 1320,1100 L -20,1100 Z" fill="#2A4D5B" stroke={INK} strokeWidth={4} />
          <text x={320} y={995} fill="#89B3C7" fontSize={26} fontStyle="italic" fontFamily="Georgia, serif" letterSpacing={5}>
            LAKE VARNA MARSHES
          </text>

          {/* Fortified Ottoman Janissary Trench Square (Center!) */}
          <g transform="translate(960, 415)">
            <rect x={-148} y={-88} width={296} height={176} rx={12} fill="rgba(20,107,72,0.18)" stroke={OTTOMAN} strokeWidth={5} strokeDasharray="14 8" />
            {/* Wooden palisade stakes around square */}
            <rect x={-124} y={-64} width={248} height={128} rx={10} fill={OTTOMAN} stroke={GOLD_BRIGHT} strokeWidth={4.5} />
            <text x={0} y={-10} textAnchor="middle" fill={GOLD_BRIGHT} fontSize={26} fontWeight="bold" fontFamily="Arial, sans-serif" letterSpacing={1.5}>
              JANISSARY SQUARE
            </text>
            <text x={0} y={18} textAnchor="middle" fill={CREAM} fontSize={18} fontWeight="bold" fontFamily="Arial, sans-serif">
              SULTAN MURAD II  ·  ELITE GUARD
            </text>
            <text x={0} y={44} textAnchor="middle" fill="#FFE08A" fontSize={15} fontStyle="italic" fontFamily="Georgia, serif">
              (Broken Treaty on Spear)
            </text>
          </g>

          {/* Hunyadi's Flank Attack Arrows */}
          {flankP > 0.05 && collapseP < 0.7 && (
            <g opacity={(1 - collapseP) * 0.85}>
              <path
                d="M 600,645 Q 520,545 480,475"
                fill="none"
                stroke={CRUSADER_LIGHT}
                strokeWidth={9}
                strokeDasharray="340"
                strokeDashoffset={340 * (1 - flankP)}
              />
              <path
                d="M 1320,645 Q 1395,545 1435,475"
                fill="none"
                stroke={CRUSADER_LIGHT}
                strokeWidth={9}
                strokeDasharray="340"
                strokeDashoffset={340 * (1 - flankP)}
              />
            </g>
          )}

          {/* Ottoman Left & Right Wings (pushed back & routing!) */}
          <UnitBlock
            x={ottoLeftX}
            y={ottoLeftY}
            color={OTTOMAN}
            stroke={GOLD}
            label="ANATOLIAN WING"
            sub={flankP > 0.55 ? "ROUTED!" : "SIPAHIS"}
            opacity={1 - flankP * 0.45}
            rot={-flankP * 14}
          />
          <UnitBlock
            x={ottoRightX}
            y={ottoRightY}
            color={OTTOMAN}
            stroke={GOLD}
            label="RUMELIAN WING"
            sub={flankP > 0.55 ? "ROUTED!" : "SIPAHIS"}
            opacity={1 - flankP * 0.45}
            rot={flankP * 14}
          />

          {/* Crusader Flanks (winning early, then collapsing after King's death!) */}
          <UnitBlock
            x={crusLeftX}
            y={crusLeftY}
            color={CRUSADER}
            stroke={CREAM}
            label="HUNYADI'S WING"
            sub={collapseP > 0.25 ? "RETREATING" : "PUSHING"}
            opacity={1 - collapseP * 0.5}
            rot={collapseP * 16}
          />
          <UnitBlock
            x={crusRightX}
            y={crusRightY}
            color={CRUSADER}
            stroke={CREAM}
            label="RIGHT FLANK"
            sub={collapseP > 0.25 ? "COLLAPSING" : "WAGENBURG"}
            opacity={1 - collapseP * 0.5}
            rot={-collapseP * 16}
          />

          {/* King Wladyslaw's Reckless Straight Charge Arrow! */}
          {chargeP > 0.02 && (
            <line
              x1={960}
              y1={720}
              x2={960}
              y2={720 - chargeP * 280}
              stroke="#FF4444"
              strokeWidth={12}
              strokeDasharray="16 8"
            />
          )}

          {/* King Wladyslaw Royal Unit Block */}
          <UnitBlock
            x={kingX}
            y={kingY}
            w={205}
            h={58}
            color="#8A1414"
            stroke={GOLD_BRIGHT}
            label="KING WŁADYSŁAW"
            sub={trapP > 0.45 ? "UNHORSED · KILLED" : "ROYAL CHARGE (AGE 20)"}
            opacity={trapP > 0.7 ? Math.max(0.25, 1 - collapseP) : 1}
          />

          {/* Snapping Emerald Janissary Encirclement Pincers & Shockwave Ring! */}
          {trapP > 0.05 && (
            <g transform="translate(960, 425)">
              <path
                d="M -175,-40 Q -155,70 -45,55"
                fill="none"
                stroke={GOLD_BRIGHT}
                strokeWidth={9}
                strokeDasharray="240"
                strokeDashoffset={240 * (1 - trapP)}
              />
              <path
                d="M 175,-40 Q 155,70 45,55"
                fill="none"
                stroke={GOLD_BRIGHT}
                strokeWidth={9}
                strokeDasharray="240"
                strokeDashoffset={240 * (1 - trapP)}
              />
              <circle
                cx={0}
                cy={0}
                r={26 + trapP * 115}
                fill="none"
                stroke="#FF3B3B"
                strokeWidth={8 * (1 - trapP * 0.75)}
                opacity={1 - trapP * 0.8}
              />
            </g>
          )}
        </svg>
      </div>

      <Embers frame={f} count={30} />
      <Vignette strength={0.5} />

      <Badge
        text={
          trapP > 0.25
            ? "KING WŁADYSŁAW KILLED  ·  THE CRUSADE COLLAPSES"
            : chargeP > 0.1
            ? "FATAL CHARGE INTO THE JANISSARY SQUARE"
            : "BATTLE OF VARNA  ·  NOVEMBER 10, 1444"
        }
        frame={f}
        start={6}
        end={dur - 102}
      />

      {/* Monumental Closing Documentary Title Reveal */}
      {titleP > 0.01 && (
        <AbsoluteFill
          style={{
            background: `rgba(12, 14, 18, ${0.88 * titleP})`,
            justifyContent: "center",
            alignItems: "center",
            opacity: titleP,
          }}
        >
          <div style={{ textAlign: "center" }}>
            <div style={{ color: GOLD, fontSize: 32, fontWeight: 800, fontFamily: "Arial, sans-serif", letterSpacing: 8 }}>
              UNBURIED HISTORY  ·  ANIMATED DEMO
            </div>
            <div
              style={{
                color: CREAM,
                fontSize: 112,
                fontWeight: 900,
                fontFamily: "Impact, Arial, sans-serif",
                letterSpacing: 5,
                marginTop: 18,
                transform: `scale(${0.92 + 0.08 * titleP})`,
              }}
            >
              THE CRUSADE OF VARNA
            </div>
            <div style={{ width: `${540 * titleP}px`, height: 6, background: GOLD, margin: "22px auto" }} />
            <div style={{ color: GOLD_BRIGHT, fontSize: 34, fontWeight: 700, fontFamily: "Georgia, serif", letterSpacing: 4 }}>
              NOVEMBER 10, 1444  ·  400 YEARS DECIDED IN ONE AFTERNOON
            </div>
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};

// =========================================================================
// MAIN COMPOSITION: Seamless 12-frame crossfades across all 5 animated scenes
// =========================================================================
export const VarnaDemoComposition: React.FC<VarnaDemoProps> = ({ audioSrc, beats }) => {
  const frame = useCurrentFrame();
  const XFADE = 12;

  const renderBeat = (idx: number, localF: number, dur: number) => {
    if (idx === 0) return <Scene1Treaty f={localF} dur={dur} />;
    if (idx === 1) return <Scene2MapTrap f={localF} dur={dur} />;
    if (idx === 2) return <Scene3Bosphorus f={localF} dur={dur} />;
    if (idx === 3) return <Scene4Forces f={localF} dur={dur} />;
    return <Scene5Battle f={localF} dur={dur} />;
  };

  // Find active beat(s) (render outgoing + incoming during 12-frame crossfade)
  let active = beats.length - 1;
  for (let i = 0; i < beats.length; i++) {
    if (frame < beats[i].end_frame) {
      active = i;
      break;
    }
  }
  const cur = beats[active];
  const localCur = frame - cur.start_frame;
  const durCur = Math.max(1, cur.end_frame - cur.start_frame);
  const inCrossfade = active > 0 && localCur < XFADE;
  const fadeAlpha = inCrossfade ? easeIO((localCur + 0.5) / XFADE) : 1;

  return (
    <AbsoluteFill style={{ backgroundColor: "#0E1014" }}>
      {inCrossfade && (
        <AbsoluteFill>
          {renderBeat(
            active - 1,
            frame - beats[active - 1].start_frame,
            Math.max(1, beats[active - 1].end_frame - beats[active - 1].start_frame)
          )}
        </AbsoluteFill>
      )}
      <AbsoluteFill style={{ opacity: fadeAlpha }}>
        {renderBeat(active, localCur, durCur)}
      </AbsoluteFill>
      {audioSrc && <Audio src={staticFile(audioSrc)} />}
    </AbsoluteFill>
  );
};
