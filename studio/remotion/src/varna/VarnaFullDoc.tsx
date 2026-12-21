import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { CREAM, GOLD, GOLD_BRIGHT, easeOut, prog } from "./primitives";
import {
  Chapter1Hook,
  Chapter2WinterWar,
  Chapter3MarchSouth,
  Chapter4GoldCoin,
} from "./Chapters1to4";
import {
  Chapter5TrapAtVarna,
  Chapter6Battle3D,
  Chapter7AftermathAndEndScreen,
} from "./Chapters5to7";

export interface VarnaChapterMeta {
  index: number;
  title: string;
  start_s: number;
  end_s: number;
  start_frame: number;
  end_frame: number;
}

export interface VarnaFullDocProps {
  durationInFrames: number;
  endScreenStartFrame: number;
  chapters: VarnaChapterMeta[];
}

// Smooth lower-third documentary chapter banner (PART 2..7) — ZERO silent black chapter cards!
const ChapterLowerThird: React.FC<{ index: number; title: string; localFrame: number }> = ({
  index,
  title,
  localFrame,
}) => {
  if (index <= 1 || localFrame < 6 || localFrame > 118) return null;
  const pIn = easeOut(prog(localFrame, 6, 22));
  const pOut = 1 - easeOut(prog(localFrame, 100, 118));
  const op = Math.min(pIn, pOut);
  if (op <= 0.01) return null;

  return (
    <div
      style={{
        position: "absolute",
        left: 60,
        bottom: 120,
        opacity: op,
        transform: `translateY(${28 * (1 - pIn)}px)`,
        background: "rgba(14, 16, 22, 0.93)",
        border: `2px solid ${GOLD}`,
        borderLeft: `10px solid ${GOLD_BRIGHT}`,
        borderRadius: 12,
        padding: "16px 32px",
        boxShadow: "0 14px 36px rgba(0,0,0,0.6)",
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
        PART {index} OF 7
      </div>
      <div
        style={{
          color: CREAM,
          fontFamily: "Georgia, serif",
          fontWeight: 900,
          fontSize: 34,
          marginTop: 4,
        }}
      >
        {title}
      </div>
    </div>
  );
};

// Subtle ambient floating golden embers + cinematic vignette over every chapter
const AmbientEmbersAndVignette: React.FC<{ frame: number }> = ({ frame }) => {
  const dots = React.useMemo(
    () =>
      Array.from({ length: 22 }, (_, i) => ({
        x0: (i * 197 + 73) % 1920,
        y0: (i * 313 + 121) % 1080,
        vx: ((i % 5) - 2) * 0.42 + 0.32,
        vy: -(0.65 + (i % 4) * 0.38),
        r: 2.0 + (i % 4) * 1.3,
        ph: i * 0.9,
      })),
    []
  );

  return (
    <>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
        {dots.map((d, i) => {
          const x = (((d.x0 + frame * d.vx + Math.sin(frame * 0.03 + d.ph) * 16) % 1920) + 1920) % 1920;
          const y = (((d.y0 + frame * d.vy) % 1080) + 1080) % 1080;
          const a = 0.22 + 0.4 * (0.5 + 0.5 * Math.sin(frame * 0.08 + d.ph));
          return <circle key={i} cx={x} cy={y} r={d.r} fill={GOLD_BRIGHT} opacity={a * 0.68} />;
        })}
      </svg>
      <div
        style={{
          position: "absolute",
          inset: 0,
          pointerEvents: "none",
          background: "radial-gradient(ellipse at center, rgba(16,12,8,0) 50%, rgba(12,9,6,0.52) 100%)",
        }}
      />
    </>
  );
};

export const VarnaFullDocComposition: React.FC<VarnaFullDocProps> = ({
  durationInFrames,
  endScreenStartFrame,
  chapters,
}) => {
  const frame = useCurrentFrame();
  const XFADE = 14;

  // Render active chapter(s) with smooth 14-frame crossfade overlaps
  const renderChapter = (ch: VarnaChapterMeta) => {
    const start = ch.start_frame;
    const end = ch.index === 7 ? durationInFrames : ch.end_frame;
    if (frame < start - XFADE || frame > end + XFADE) return null;

    const localF = Math.max(0, frame - start);
    const chDur = Math.max(1, end - start);

    const opIn = ch.index === 1 ? 1 : easeOut(prog(frame, start - XFADE, start + XFADE));
    const opOut = ch.index === 7 ? 1 : 1 - easeOut(prog(frame, end - XFADE, end + XFADE));
    const opacity = Math.min(opIn, opOut);
    if (opacity <= 0.005) return null;

    let body: React.ReactNode = null;
    if (ch.index === 1) body = <Chapter1Hook f={localF} dur={chDur} />;
    else if (ch.index === 2) body = <Chapter2WinterWar f={localF} dur={chDur} />;
    else if (ch.index === 3) body = <Chapter3MarchSouth f={localF} dur={chDur} />;
    else if (ch.index === 4) body = <Chapter4GoldCoin f={localF} dur={chDur} />;
    else if (ch.index === 5) body = <Chapter5TrapAtVarna f={localF} dur={chDur} />;
    else if (ch.index === 6) body = <Chapter6Battle3D f={localF} dur={chDur} />;
    else {
      const endLocal = Math.max(30, endScreenStartFrame - start);
      body = <Chapter7AftermathAndEndScreen f={localF} dur={chDur} endScreenLocalStart={endLocal} />;
    }

    return (
      <AbsoluteFill key={ch.index} style={{ opacity }}>
        {body}
        <ChapterLowerThird index={ch.index} title={ch.title} localFrame={localF} />
      </AbsoluteFill>
    );
  };

  return (
    <AbsoluteFill style={{ backgroundColor: "#0E0C0A" }}>
      {chapters.map(renderChapter)}
      <AmbientEmbersAndVignette frame={frame} />
    </AbsoluteFill>
  );
};
