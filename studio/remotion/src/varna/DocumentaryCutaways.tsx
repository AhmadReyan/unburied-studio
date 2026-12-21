import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile } from "remotion";
import { CREAM, GOLD, GOLD_BRIGHT, INK, easeIO, easeOut, prog } from "./primitives";

/**
 * Full-bleed 16:9 museum painting / location cutaway with smooth Ken Burns zoom+pan,
 * parchment-gold editorial corner filigree, and a crisp documentary caption plaque.
 */
export const FullPlateCutaway: React.FC<{
  src: string;
  f: number;
  startF: number;
  endF: number;
  kicker: string;
  title: string;
  subtitle?: string;
  panX?: [number, number];
  panY?: [number, number];
  zoom?: [number, number];
  accent?: string;
}> = ({
  src,
  f,
  startF,
  endF,
  kicker,
  title,
  subtitle,
  panX = [-18, 18],
  panY = [8, -8],
  zoom = [1.03, 1.12],
  accent = GOLD,
}) => {
  const XF = 8; // Momentum-first crisp 8-frame cuts (inspired by Don Explains History!)
  if (f < startF - XF || f > endF + XF) return null;

  const opIn = easeIO(prog(f, startF - XF, startF + XF));
  const opOut = 1 - easeIO(prog(f, endF - XF, endF + XF));
  const op = Math.min(opIn, opOut);
  if (op <= 0.005) return null;

  const t = prog(f, startF - XF, endF + XF);
  const sc = interpolate(t, [0, 1], zoom);
  const tx = interpolate(t, [0, 1], panX);
  const ty = interpolate(t, [0, 1], panY);
  const cardIn = easeOut(prog(f, startF + 3, startF + 18));
  const chalkW = easeOut(prog(f, startF + 14, startF + 34));
  // True 2.5D foreground parallax particles drifting at 1.8x camera speed!
  const fgShiftX = tx * 1.9;
  const fgShiftY = ty * 1.9;

  return (
    <AbsoluteFill style={{ opacity: op, backgroundColor: "#0E0B09", overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          transform: `translate(${tx}px, ${ty}px) scale(${sc})`,
          transformOrigin: "center center",
        }}
      >
        <Img
          src={staticFile(`varna/${src}`)}
          style={{ width: 1920, height: 1080, objectFit: "cover" }}
        />
      </div>

      {/* 2.5D Foreground Parallax Floating Sparks/Dust Layer */}
      <svg
        width={1920}
        height={1080}
        style={{
          position: "absolute",
          inset: 0,
          pointerEvents: "none",
          transform: `translate(${fgShiftX}px, ${fgShiftY}px)`,
        }}
      >
        {Array.from({ length: 14 }, (_, i) => {
          const px = ((i * 251 + f * (0.9 + (i % 3) * 0.4)) % 1920 + 1920) % 1920;
          const py = ((i * 173 - f * (0.6 + (i % 4) * 0.35)) % 1080 + 1080) % 1080;
          return <circle key={i} cx={px} cy={py} r={2.2 + (i % 3) * 1.4} fill={GOLD_BRIGHT} opacity={0.34} />;
        })}
      </svg>

      {/* Subtle cinematic lower gradient & warm archival vignette */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "linear-gradient(180deg, rgba(12,10,8,0.22) 0%, rgba(12,10,8,0.02) 48%, rgba(12,10,8,0.74) 100%)",
        }}
      />

      {/* Crisp Gold Editorial Frame Border */}
      <div
        style={{
          position: "absolute",
          inset: 22,
          border: `1.5px solid rgba(229, 180, 73, 0.42)`,
          borderRadius: 6,
          pointerEvents: "none",
        }}
      />

      {/* Documentary Location / Event Plaque (lower-left) with animated gold chalk underline! */}
      <div
        style={{
          position: "absolute",
          left: 64,
          bottom: 58,
          opacity: cardIn,
          transform: `translateY(${20 * (1 - cardIn)}px)`,
          background: "rgba(14, 15, 20, 0.90)",
          border: `2px solid ${GOLD}`,
          borderLeft: `10px solid ${accent}`,
          borderRadius: 10,
          padding: "16px 32px",
          maxWidth: 960,
          boxShadow: "0 14px 36px rgba(0,0,0,0.65)",
        }}
      >
        <div
          style={{
            color: GOLD_BRIGHT,
            fontFamily: "Arial, sans-serif",
            fontWeight: 900,
            fontSize: 18,
            letterSpacing: 3,
          }}
        >
          {kicker}
        </div>
        <div
          style={{
            color: CREAM,
            fontFamily: "Georgia, serif",
            fontWeight: 900,
            fontSize: 38,
            marginTop: 4,
          }}
        >
          {title}
        </div>
        <div style={{ height: 4, width: `${Math.round(chalkW * 320)}px`, background: GOLD_BRIGHT, marginTop: 6, borderRadius: 2 }} />
        {subtitle && (
          <div
            style={{
              color: "#DFCFA8",
              fontFamily: "Arial, sans-serif",
              fontWeight: 600,
              fontSize: 22,
              marginTop: 8,
            }}
          >
            {subtitle}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

/**
 * Museum Portrait Spotlight Cutaway: overlays a softly darkened live 3D map backdrop
 * with an ornate gold-framed historical portrait gently zooming on one side and a crisp
 * staggered historical dossier (name, role, 3 animated key facts) on the opposite side.
 */
export const PortraitSpotlightCutaway: React.FC<{
  src: string;
  f: number;
  startF: number;
  endF: number;
  roleTag: string;
  name: string;
  eraLine: string;
  bullets: string[];
  accent: string;
  align?: "left" | "right";
}> = ({
  src,
  f,
  startF,
  endF,
  roleTag,
  name,
  eraLine,
  bullets,
  accent,
  align = "left",
}) => {
  const XF = 16;
  if (f < startF - XF || f > endF + XF) return null;

  const opIn = easeIO(prog(f, startF - XF, startF + XF));
  const opOut = 1 - easeIO(prog(f, endF - XF, endF + XF));
  const op = Math.min(opIn, opOut);
  if (op <= 0.005) return null;

  const t = prog(f, startF, endF);
  const imgZoom = interpolate(t, [0, 1], [1.0, 1.07]);
  const slideIn = easeOut(prog(f, startF - 4, startF + 20));
  const isLeft = align === "left";

  return (
    <AbsoluteFill
      style={{
        opacity: op,
        background:
          "radial-gradient(ellipse at 50% 45%, rgba(28, 22, 16, 0.88) 0%, rgba(10, 9, 8, 0.95) 100%)",
        display: "flex",
        flexDirection: isLeft ? "row" : "row-reverse",
        alignItems: "center",
        justifyContent: "center",
        gap: 84,
        padding: "0 120px",
      }}
    >
      {/* Ornate Gold-Framed Museum Portrait */}
      <div
        style={{
          width: 600,
          height: 740,
          borderRadius: 14,
          border: `5px solid ${GOLD}`,
          boxShadow: `0 28px 64px rgba(0,0,0,0.75), 0 0 0 12px rgba(229,180,73,0.12)`,
          overflow: "hidden",
          flexShrink: 0,
          transform: `translateX(${(isLeft ? -36 : 36) * (1 - slideIn)}px)`,
          background: INK,
        }}
      >
        <Img
          src={staticFile(`varna/${src}`)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${imgZoom})`,
            transformOrigin: "center 30%",
          }}
        />
      </div>

      {/* Historical Dossier Column */}
      <div
        style={{
          maxWidth: 880,
          transform: `translateX(${(isLeft ? 36 : -36) * (1 - slideIn)}px)`,
        }}
      >
        <div
          style={{
            display: "inline-block",
            background: accent,
            color: CREAM,
            border: `2px solid ${GOLD_BRIGHT}`,
            borderRadius: 8,
            padding: "8px 22px",
            fontFamily: "Arial, sans-serif",
            fontWeight: 900,
            fontSize: 21,
            letterSpacing: 3,
          }}
        >
          {roleTag}
        </div>

        <div
          style={{
            color: CREAM,
            fontFamily: "Georgia, serif",
            fontWeight: 900,
            fontSize: 66,
            lineHeight: 1.08,
            marginTop: 22,
            textShadow: "0 6px 24px rgba(0,0,0,0.65)",
          }}
        >
          {name}
        </div>

        <div
          style={{
            color: GOLD_BRIGHT,
            fontFamily: "Arial, sans-serif",
            fontWeight: 800,
            fontSize: 27,
            letterSpacing: 1.5,
            marginTop: 12,
          }}
        >
          {eraLine}
        </div>

        <div
          style={{
            width: 240,
            height: 5,
            background: accent,
            marginTop: 24,
            marginBottom: 28,
            borderRadius: 3,
          }}
        />

        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          {bullets.map((b, i) => {
            const bp = easeOut(prog(t, 0.06 + i * 0.16, 0.22 + i * 0.16));
            return (
              <div
                key={i}
                style={{
                  opacity: bp,
                  transform: `translateY(${16 * (1 - bp)}px)`,
                  display: "flex",
                  alignItems: "flex-start",
                  gap: 18,
                  background: "rgba(255, 242, 212, 0.06)",
                  borderLeft: `6px solid ${GOLD}`,
                  borderRadius: 8,
                  padding: "16px 24px",
                }}
              >
                <span style={{ color: GOLD_BRIGHT, fontWeight: 900, fontSize: 26, lineHeight: 1.1 }}>▸</span>
                <span
                  style={{
                    color: CREAM,
                    fontFamily: "Georgia, serif",
                    fontSize: 28,
                    lineHeight: 1.35,
                  }}
                >
                  {b}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
