import React from "react";
import { AbsoluteFill, Img, interpolate, spring, staticFile, useVideoConfig } from "remotion";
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
  easeIO,
  easeOut,
  prog,
} from "./primitives";

/**
 * 1. SLAMMED TILTED INK RUBBER STAMP (Inspired by Don Explains History!)
 * Punches onto screen with spring overshoot (scale 2.3 -> 0.94 -> 1.0) and stays crisp.
 */
export const SlamStamp: React.FC<{
  text: string;
  f: number;
  startF: number;
  endF: number;
  x?: number;
  y?: number;
  rotate?: number;
  color?: string;
  size?: number;
}> = ({
  text,
  f,
  startF,
  endF,
  x = 960,
  y = 540,
  rotate = -7,
  color = "#D92626",
  size = 56,
}) => {
  const { fps } = useVideoConfig();
  if (f < startF || f > endF + 10) return null;
  const sp = spring({ frame: f - startF, fps, config: { damping: 11, stiffness: 220, mass: 0.7 } });
  const outOp = 1 - easeOut(prog(f, endF - 8, endF + 6));
  const scale = interpolate(sp, [0, 1], [2.35, 1.0]);
  const op = Math.min(clamp01((f - startF) / 4), outOp);
  if (op <= 0.01) return null;

  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        transform: `translate(-50%, -50%) rotate(${rotate}deg) scale(${scale})`,
        opacity: op,
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          border: `7px solid ${color}`,
          borderRadius: 12,
          padding: "10px 30px",
          background: "rgba(18, 12, 10, 0.72)",
          boxShadow: `0 0 0 4px rgba(18,12,10,0.6), 0 16px 38px rgba(0,0,0,0.65)`,
        }}
      >
        <div
          style={{
            border: `2.5px dashed ${color}`,
            borderRadius: 6,
            padding: "6px 20px",
            color: color === "#D92626" ? "#FF4A4A" : color,
            fontFamily: "Impact, Arial Black, sans-serif",
            fontWeight: 900,
            fontSize: size,
            letterSpacing: 4,
            whiteSpace: "nowrap",
            textShadow: "0 4px 14px rgba(0,0,0,0.7)",
          }}
        >
          {text}
        </div>
      </div>
    </div>
  );
};

/**
 * 2. ANIMATED QUILL-PEN QUOTE OVERLAY FOR DISTINCT CHARACTER VOICES!
 * Syncs word-by-word reveal with an animated golden quill nib + framed historical speaker portrait.
 */
export const QuillQuoteCard: React.FC<{
  f: number;
  startF: number;
  endF: number;
  speaker: string;
  role: string;
  text: string;
  portraitSrc: string;
  accent: string;
}> = ({ f, startF, endF, speaker, role, text, portraitSrc, accent }) => {
  if (f < startF - 10 || f > endF + 14) return null;
  const opIn = easeOut(prog(f, startF - 10, startF + 4));
  const opOut = 1 - easeOut(prog(f, endF + 2, endF + 14));
  const op = Math.min(opIn, opOut);
  if (op <= 0.01) return null;

  const t = clamp01(prog(f, startF, endF - 10));
  const words = text.split(" ");
  const shownWords = Math.max(1, Math.ceil(words.length * Math.min(1, t * 1.06)));
  const visibleText = words.slice(0, shownWords).join(" ");
  const underlineP = easeOut(prog(t, 0.72, 1.0));
  const quillBob = Math.sin(f * 0.65) * 4;
  const quillX = interpolate(t, [0, 1], [620, 1520]);

  return (
    <AbsoluteFill
      style={{
        opacity: op,
        background: "radial-gradient(ellipse at 50% 48%, rgba(26,20,14,0.92) 0%, rgba(10,8,7,0.97) 100%)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "0 110px",
      }}
    >
      {/* Subtle parchment paper card behind the spoken quote */}
      <div
        style={{
          display: "flex",
          flexDirection: "row",
          alignItems: "center",
          gap: 60,
          background: "linear-gradient(135deg, rgba(44,34,24,0.96) 0%, rgba(22,17,13,0.98) 100%)",
          border: `3px solid ${GOLD}`,
          borderLeft: `12px solid ${accent}`,
          borderRadius: 16,
          padding: "46px 56px",
          boxShadow: "0 28px 70px rgba(0,0,0,0.8)",
          maxWidth: 1680,
          width: "100%",
          position: "relative",
        }}
      >
        {/* Framed Historical Speaker Portrait */}
        <div
          style={{
            width: 340,
            height: 420,
            borderRadius: 12,
            border: `4px solid ${GOLD}`,
            overflow: "hidden",
            flexShrink: 0,
            boxShadow: "0 18px 42px rgba(0,0,0,0.68)",
          }}
        >
          <Img
            src={staticFile(`varna/${portraitSrc}`)}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `scale(${interpolate(t, [0, 1], [1.0, 1.07])})`,
              transformOrigin: "center 26%",
            }}
          />
        </div>

        {/* Spoken Quote Column */}
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <span
              style={{
                background: accent,
                color: CREAM,
                border: `1.5px solid ${GOLD_BRIGHT}`,
                borderRadius: 6,
                padding: "6px 16px",
                fontFamily: "Arial, sans-serif",
                fontWeight: 900,
                fontSize: 18,
                letterSpacing: 2.5,
              }}
            >
              {role}
            </span>
            <span style={{ color: GOLD_BRIGHT, fontFamily: "Arial, sans-serif", fontWeight: 800, fontSize: 22, letterSpacing: 1 }}>
              {speaker}
            </span>
          </div>

          <div
            style={{
              color: CREAM,
              fontFamily: "Georgia, serif",
              fontStyle: "italic",
              fontWeight: 700,
              fontSize: 44,
              lineHeight: 1.38,
              marginTop: 26,
              minHeight: 190,
              textShadow: "0 4px 18px rgba(0,0,0,0.65)",
            }}
          >
            &ldquo;{visibleText}&rdquo;
          </div>

          {/* Animated Gold Chalk Underline sweeping left-to-right! */}
          <div style={{ marginTop: 18, height: 6, width: `${Math.round(underlineP * 420)}px`, background: GOLD_BRIGHT, borderRadius: 3 }} />
        </div>

        {/* Animated Feather Quill Pen gliding along the writing edge! */}
        {t < 0.98 && (
          <svg
            width={110}
            height={110}
            viewBox="0 0 100 100"
            style={{
              position: "absolute",
              left: Math.min(1480, quillX - 110),
              bottom: 58 + quillBob,
              pointerEvents: "none",
              opacity: 0.92,
            }}
          >
            <path d="M12,88 L30,68 C45,42 70,18 92,8 C84,34 66,54 44,68 L22,82 Z" fill={CREAM} stroke={GOLD} strokeWidth={2.5} />
            <line x1={12} y1={88} x2={88} y2={12} stroke={GOLD_BRIGHT} strokeWidth={3} />
          </svg>
        )}
      </div>
    </AbsoluteFill>
  );
};

/**
 * 3. DARK-NAVY BLUEPRINT TECHNICAL SCHEMATIC (FIG. 1 / FIG. 2 / FIG. 3 — Don Explains History!)
 * Glowing cyan stroke-trim vector diagrams over an engineering grid.
 */
export const BlueprintSchematic: React.FC<{
  kind: "wagenburg" | "straits" | "janissary_square";
  f: number;
  startF: number;
  endF: number;
}> = ({ kind, f, startF, endF }) => {
  if (f < startF - 8 || f > endF + 8) return null;
  const opIn = easeOut(prog(f, startF - 8, startF + 4));
  const opOut = 1 - easeOut(prog(f, endF - 4, endF + 8));
  const op = Math.min(opIn, opOut);
  if (op <= 0.01) return null;

  const t = clamp01(prog(f, startF, endF));
  const draw1 = easeIO(prog(t, 0.02, 0.42));
  const draw2 = easeIO(prog(t, 0.30, 0.72));
  const draw3 = easeOut(prog(t, 0.55, 0.88));
  const CYAN = "#5EEBFF";
  const CYAN_DIM = "rgba(94, 235, 255, 0.20)";

  const meta = {
    wagenburg: { fig: "FIG. 1", title: "HUNYADI'S WAGENBURG — MOBILE WAGON FORTRESS", sub: "CHAINED TIMBER WAGONS · CROSSBOW SLITS · 360° CAVALRY SHIELD" },
    straits: { fig: "FIG. 2", title: "THE TWO-STRAIT BOTTLENECK · 1444", sub: "VENETIAN BLOCKADE AT DARDANELLES VS UNGUARDED NORTHERN BOSPHORUS" },
    janissary_square: { fig: "FIG. 3", title: "THE JANISSARY TRENCH SQUARE — VARNA CENTER", sub: "DEEP EARTH DITCH · SHARPENED PALISADE STAKES · 10,000 ELITE INFANTRY" },
  }[kind];

  return (
    <AbsoluteFill
      style={{
        opacity: op,
        background: "radial-gradient(circle at 50% 48%, #102A43 0%, #071526 100%)",
      }}
    >
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        {/* Engineering Blueprint Grid */}
        {Array.from({ length: 30 }, (_, i) => (
          <line key={`v${i}`} x1={i * 64} y1={0} x2={i * 64} y2={1080} stroke={CYAN_DIM} strokeWidth={i % 4 === 0 ? 1.5 : 0.7} />
        ))}
        {Array.from({ length: 17 }, (_, i) => (
          <line key={`h${i}`} x1={0} y1={i * 64} x2={1920} y2={i * 64} stroke={CYAN_DIM} strokeWidth={i % 4 === 0 ? 1.5 : 0.7} />
        ))}

        {/* Blueprint outer frame & header (positioned cleanly below CornerBadge!) */}
        <rect x={44} y={40} width={1832} height={1000} fill="none" stroke={CYAN} strokeWidth={2.5} opacity={0.75} />
        <text x={96} y={176} fill={CYAN} fontFamily="Consolas, monospace" fontWeight="bold" fontSize={36} letterSpacing={3}>
          {meta.title}
        </text>
        <text x={96} y={214} fill="#9EEAF9" fontFamily="Consolas, monospace" fontSize={21} letterSpacing={2}>
          {meta.sub}
        </text>
        <text x={1820} y={1005} textAnchor="end" fill={GOLD_BRIGHT} fontFamily="Consolas, monospace" fontWeight="bold" fontSize={32} letterSpacing={4}>
          {meta.fig}
        </text>

        {/* FIG 1: WAGENBURG SCHEMATIC */}
        {kind === "wagenburg" && (
          <g>
            {/* Armored wooden wagon side elevation drawn via stroke-dashoffset! */}
            <rect
              x={380} y={420} width={560} height={220} rx={8}
              fill="rgba(94,235,255,0.08)" stroke={CYAN} strokeWidth={5}
              strokeDasharray={1600} strokeDashoffset={1600 * (1 - draw1)}
            />
            {/* Gun/crossbow firing slits */}
            {[460, 580, 700, 820].map((sx, idx) => (
              <rect key={idx} x={sx} y={475} width={44} height={24} fill={GOLD_BRIGHT} opacity={draw2} />
            ))}
            {/* Iron-rimmed wheels */}
            {[490, 830].map((cx, idx) => (
              <g key={idx} opacity={draw1}>
                <circle cx={cx} cy={675} r={78} fill="none" stroke={CYAN} strokeWidth={5} />
                <circle cx={cx} cy={675} r={16} fill={CYAN} />
                <line x1={cx - 78} y1={675} x2={cx + 78} y2={675} stroke={CYAN} strokeWidth={3} />
                <line x1={cx} y1={597} x2={cx} y2={753} stroke={CYAN} strokeWidth={3} />
              </g>
            ))}
            {/* Iron Wheel Chains linking to next wagon */}
            <line x1={940} y1={630} x2={1160} y2={630} stroke={GOLD_BRIGHT} strokeWidth={6} strokeDasharray="16 10" opacity={draw2} />
            <text x={1050} y={605} textAnchor="middle" fill={GOLD_BRIGHT} fontFamily="Consolas, monospace" fontSize={22} opacity={draw2}>
              IRON CHAINS
            </text>
            {/* Top-down circular Wagon-Fort ring on right side! */}
            <g transform="translate(1440, 540)" opacity={draw2}>
              <circle cx={0} cy={0} r={215} fill="rgba(94,235,255,0.06)" stroke={CYAN} strokeWidth={4} strokeDasharray="36 14" />
              <circle cx={0} cy={0} r={140} fill="none" stroke="#FF6B6B" strokeWidth={2.5} strokeDasharray="8 8" opacity={draw3} />
              <text x={0} y={-8} textAnchor="middle" fill={CREAM} fontFamily="Consolas, monospace" fontWeight="bold" fontSize={26}>
                360° MOBILE
              </text>
              <text x={0} y={26} textAnchor="middle" fill={GOLD_BRIGHT} fontFamily="Consolas, monospace" fontWeight="bold" fontSize={26}>
                FORTRESS RING
              </text>
            </g>
            {/* Dashed Dimension Measurement Bar */}
            <g opacity={draw3}>
              <line x1={380} y1={810} x2={940} y2={810} stroke={GOLD_BRIGHT} strokeWidth={3} strokeDasharray="10 8" />
              <text x={660} y={855} textAnchor="middle" fill={GOLD_BRIGHT} fontFamily="Consolas, monospace" fontWeight="bold" fontSize={26}>
                18–20 CROSSBOWMEN &amp; HAND-CANNONS PER WAGON
              </text>
            </g>
          </g>
        )}

        {/* FIG 2: STRAITS BLOCKADE SCHEMATIC */}
        {kind === "straits" && (
          <g>
            {/* Europe Left & Asia Right coastlines */}
            <path d="M 160,240 L 760,240 L 820,440 L 730,680 L 660,880 L 160,880 Z" fill="rgba(94,235,255,0.08)" stroke={CYAN} strokeWidth={4} strokeDasharray={2600} strokeDashoffset={2600 * (1 - draw1)} />
            <path d="M 1760,240 L 1120,240 L 1060,440 L 1150,680 L 1220,880 L 1760,880 Z" fill="rgba(94,235,255,0.08)" stroke={CYAN} strokeWidth={4} strokeDasharray={2600} strokeDashoffset={2600 * (1 - draw1)} />
            <text x={440} y={540} textAnchor="middle" fill={CREAM} fontFamily="Consolas, monospace" fontWeight="bold" fontSize={42} opacity={draw1}>EUROPE</text>
            <text x={1440} y={540} textAnchor="middle" fill={CREAM} fontFamily="Consolas, monospace" fontWeight="bold" fontSize={42} opacity={draw1}>ANATOLIA (ASIA)</text>

            {/* Southern Dardanelles Blockaded Red Chain */}
            <line x1={700} y1={760} x2={1180} y2={760} stroke="#FF4A4A" strokeWidth={10} strokeDasharray="18 10" opacity={draw2} />
            <text x={940} y={730} textAnchor="middle" fill="#FF6B6B" fontFamily="Consolas, monospace" fontWeight="bold" fontSize={26} opacity={draw2}>
              DARDANELLES: VENETIAN BLOCKADE
            </text>

            {/* Northern Bosphorus Width Measurement & Glowing Gold Crossing Vector */}
            <line x1={820} y1={390} x2={1060} y2={390} stroke={GOLD_BRIGHT} strokeWidth={5} strokeDasharray="10 8" opacity={draw3} />
            <text x={940} y={358} textAnchor="middle" fill={GOLD_BRIGHT} fontFamily="Consolas, monospace" fontWeight="bold" fontSize={28} opacity={draw3}>
              BOSPHORUS · ONLY ~0.8 KM WIDE
            </text>
            <text x={940} y={445} textAnchor="middle" fill="#4EE09E" fontFamily="Consolas, monospace" fontWeight="bold" fontSize={25} opacity={draw3}>
              GENOESE FERRY ROUTE → 40,000 OTTOMANS
            </text>
          </g>
        )}

        {/* FIG 3: JANISSARY TRENCH SQUARE SCHEMATIC */}
        {kind === "janissary_square" && (
          <g>
            {/* Outer Earth Trench + Stakes Square */}
            <rect
              x={510} y={245} width={900} height={540} rx={10}
              fill="rgba(20,107,72,0.18)" stroke={CYAN} strokeWidth={5}
              strokeDasharray={3000} strokeDashoffset={3000 * (1 - draw1)}
            />
            {/* Inner Janissary Pikemen + Archers Rank */}
            <rect
              x={585} y={315} width={750} height={400} rx={6}
              fill="rgba(94,235,255,0.06)" stroke={GOLD_BRIGHT} strokeWidth={3.5} strokeDasharray="14 10"
              opacity={draw2}
            />
            {/* Sharpened Palisade Stake markers along front edge */}
            {Array.from({ length: 15 }, (_, i) => (
              <polygon key={i} points={`${540 + i * 60},785 ${555 + i * 60},828 ${570 + i * 60},785`} fill="#FF5A5A" opacity={draw2} />
            ))}
            {/* Sultan's Pavilion & Torn Treaty Lance center */}
            <polygon points="960,420 910,505 1010,505" fill={OTTOMAN_LIGHT} stroke={GOLD_BRIGHT} strokeWidth={4} opacity={draw2} />
            <text x={960} y={555} textAnchor="middle" fill={CREAM} fontFamily="Consolas, monospace" fontWeight="bold" fontSize={30} opacity={draw2}>
              SULTAN MURAD II · PAVILION &amp; TREATY LANCE
            </text>
            <text x={960} y={610} textAnchor="middle" fill={CYAN} fontFamily="Consolas, monospace" fontSize={24} opacity={draw2}>
              10,000 ELITE JANISSARIES · PIKES + COMPOSITE BOWS
            </text>
            {/* Fatal Charge Kill-Zone Vector from bottom */}
            <g opacity={draw3}>
              <line x1={960} y1={965} x2={960} y2={845} stroke="#FF4A4A" strokeWidth={10} />
              <polygon points="960,820 936,862 984,862" fill="#FF4A4A" />
              <text x={960} y={998} textAnchor="middle" fill="#FF6B6B" fontFamily="Consolas, monospace" fontWeight="bold" fontSize={26}>
                CAVALRY KILL ZONE — HORSES IMPALED ON STAKES &amp; TRENCH
              </text>
            </g>
          </g>
        )}
      </svg>
    </AbsoluteFill>
  );
};

/**
 * 4. DUAL-TONE CONTRAST PUNCHLINE (Don Explains History signature!)
 * White bold setup top -> Crimson bold twist bottom (e.g. "VICTORY IN SIGHT..." / "...NOW A TRAP")
 */
export const DualTonePunchline: React.FC<{
  topText: string;
  bottomText: string;
  f: number;
  startF: number;
  twistF: number;
  endF: number;
}> = ({ topText, bottomText, f, startF, twistF, endF }) => {
  if (f < startF || f > endF + 10) return null;
  const pTop = easeOut(prog(f, startF, startF + 10));
  const pBot = easeOut(prog(f, twistF, twistF + 10));
  const pOut = 1 - easeOut(prog(f, endF - 8, endF + 8));

  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: pOut }}>
      <div
        style={{
          position: "absolute",
          top: 108,
          left: 0,
          right: 0,
          textAlign: "center",
          opacity: pTop,
          transform: `translateY(${-18 * (1 - pTop)}px)`,
          color: "#FFFFFF",
          fontFamily: "Impact, Arial Black, sans-serif",
          fontSize: 72,
          letterSpacing: 4,
          WebkitTextStroke: "3px #120E0B",
          textShadow: "0 8px 26px rgba(0,0,0,0.85)",
        }}
      >
        {topText}
      </div>
      {f >= twistF && (
        <div
          style={{
            position: "absolute",
            bottom: 118,
            left: 0,
            right: 0,
            textAlign: "center",
            opacity: pBot,
            transform: `scale(${interpolate(pBot, [0, 1], [1.22, 1.0])})`,
            color: "#FF3B3B",
            fontFamily: "Impact, Arial Black, sans-serif",
            fontSize: 80,
            letterSpacing: 5,
            WebkitTextStroke: "3px #1A0606",
            textShadow: "0 8px 30px rgba(0,0,0,0.9)",
          }}
        >
          {bottomText}
        </div>
      )}
    </AbsoluteFill>
  );
};

/**
 * 5. CINEMATIC BLACK LETTERBOX BARS (slides smoothly in for climaxes & finale!)
 */
export const LetterboxBars: React.FC<{ active: number }> = ({ active }) => {
  const h = Math.round(clamp01(active) * 76);
  if (h <= 1) return null;
  return (
    <>
      <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: h, backgroundColor: "#060505", pointerEvents: "none" }} />
      <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: h, backgroundColor: "#060505", pointerEvents: "none" }} />
    </>
  );
};

/**
 * 6. TELESTRATOR HAND-DRAWN RED/GOLD OVAL RING OVER LIVE MAP/BATTLE!
 */
export const TelestratorOval: React.FC<{
  cx: number;
  cy: number;
  rx: number;
  ry: number;
  label?: string;
  f: number;
  startF: number;
  endF: number;
  color?: string;
}> = ({ cx, cy, rx, ry, label, f, startF, endF, color = "#FF3B3B" }) => {
  if (f < startF || f > endF + 8) return null;
  const draw = easeIO(prog(f, startF, startF + 20));
  const out = 1 - easeOut(prog(f, endF - 8, endF + 8));
  const perim = 2 * Math.PI * Math.sqrt((rx * rx + ry * ry) / 2);

  return (
    <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, pointerEvents: "none", opacity: out }}>
      <ellipse
        cx={cx}
        cy={cy}
        rx={rx}
        ry={ry}
        fill="none"
        stroke={color}
        strokeWidth={7}
        strokeLinecap="round"
        strokeDasharray={perim}
        strokeDashoffset={perim * (1 - draw)}
        transform={`rotate(-5 ${cx} ${cy})`}
      />
      {label && draw > 0.65 && (
        <g opacity={prog(draw, 0.65, 1.0)}>
          <rect x={cx - 175} y={cy - ry - 52} width={350} height={38} rx={19} fill="#FFFFFF" stroke={INK} strokeWidth={3} />
          <text x={cx} y={cy - ry - 27} textAnchor="middle" fill={INK} fontFamily="Arial, sans-serif" fontWeight="900" fontSize={19} letterSpacing={1}>
            {label}
          </text>
        </g>
      )}
    </svg>
  );
};
