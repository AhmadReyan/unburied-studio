// The opening after the sword scene (rows s01-s04): a fast cut of finished 3D clips under new words (Reyan, 2026-12-25). Times are frames of the row.
import React from "react";
import { AbsoluteFill } from "remotion";
import { MovieAt } from "./clips";
import { H, W, prog } from "./types";
import type { RowMap } from "./types";

type Piece = [from: number, clip: string, clipFrames: number, offset: number];
const cut = (pieces: Piece[], fadeOut = 0): React.FC<{ f: number; dur: number }> => ({ f, dur }) => {
  const p = [...pieces].reverse().find((x) => f >= x[0]) ?? pieces[0];
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      <AbsoluteFill style={{ opacity: fadeOut ? 1 - prog(f, dur - fadeOut, dur - 1) : 1 }}>
        <MovieAt key={p[1]} src={`dracula/shots/${p[1]}.mp4`} n={f - p[0] + p[3]} frames={p[2]} style={{ width: W, height: H }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const hookRows: RowMap = {
  s01: cut([[0, "s01a", 90, 0], [90, "s01b", 140, 0], [218, "s02a", 163, 20], [283, "s02d", 80, 0]]),
  s02: cut([[0, "s04a", 94, 10], [62, "s04b", 96, 32], [98, "s38c", 78, 14], [140, "s38b", 123, 24]]),
  s03: cut([[0, "s39", 113, 0]]),
  // the fight of the opening comes back where it belongs: "and men fighting hard to hold them" (Reyan, 2026-12-27)
  s38: cut([[0, "s38a", 72, 0], [72, "s38b", 123, 0], [195, "s38c", 78, 0], [273, "s00a", 92, 0], [333, "s38d", 154, 60]]),
  s04: cut([[0, "s03", 240, 30], [146, "s33b", 136, 16], [240, "s07b", 151, 0]], 14),
};
