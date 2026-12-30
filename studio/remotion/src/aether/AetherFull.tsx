// The whole film, frame by frame, from shots_raw.json (owner: cards agent).
import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame } from "remotion";
import type { CalculateMetadataFunction } from "remotion";
import { cardRows } from "./cards";
import { ManifestContext, RowClips } from "./clips";
import { ChapterTitle, CornerTags, EndScreen, overlays } from "./overlays";
import { END_START, FILM_FRAMES, ROWS } from "./rows";
import { C, H, W, prog } from "./types";
import type { Row, SubShot } from "./types";

export { FILM_FRAMES };
export type FullProps = { manifest: SubShot[] };

/** Rows that open with a dissolve (frames): only where the place or the time changes. Everything else is a hard cut. s05 must be a cut: it freezes the frame before it. */
const DISSOLVE: Record<string, number> = { s06: 8, s14: 8, s25: 6, s33: 8, s36: 8, s37: 10, s50: 10, s53: 8, end: 16 };

export const calcFull: CalculateMetadataFunction<FullProps> = async ({ props, abortSignal }) => {
  let manifest = props.manifest;
  if (!manifest.length) {
    try {
      const r = await fetch(staticFile("aether/manifest.json"), { signal: abortSignal });
      if (r.ok) manifest = (await r.json()) as SubShot[];
    } catch {
      manifest = [];
    }
  }
  return { props: { manifest }, durationInFrames: FILM_FRAMES, fps: 30, width: W, height: H };
};

/** `F` is the film frame; it may run a few frames past the row while the next one dissolves in, then the last frame of a 3D row is held and a card simply moves on. */
const RowLayer: React.FC<{ row: Row; F: number }> = ({ row, F }) => {
  const dur = row.end_frame - row.start_frame, f = Math.min(dur - 1, Math.max(0, F - row.start_frame));
  const Comp = cardRows[row.id], Over = overlays[row.id];
  return (
    <AbsoluteFill>
      {Comp ? <Comp f={Math.max(0, F - row.start_frame)} dur={dur} row={row} /> : <RowClips row={row} f={f} />}
      {Over ? <Over f={f} dur={dur} row={row} /> : null}
    </AbsoluteFill>
  );
};

export const AetherFull: React.FC<FullProps> = ({ manifest }) => {
  const F = useCurrentFrame(), i = ROWS.findIndex((r) => F >= r.start_frame && F < r.end_frame), row = i < 0 ? null : ROWS[i];
  const prev = i < 0 ? ROWS[ROWS.length - 1] : i > 0 ? ROWS[i - 1] : null, start = row ? row.start_frame : END_START, d = DISSOLVE[row ? row.id : "end"] ?? 0;
  const p = d && prev ? prog(F, start - 1, start + d) : 1;
  return (
    <ManifestContext.Provider value={manifest}>
      <AbsoluteFill style={{ backgroundColor: C.black, fontVariantNumeric: "lining-nums" }}>
        {p < 1 && prev ? <RowLayer key={prev.id} row={prev} F={F} /> : null}
        <AbsoluteFill key={row ? row.id : "end"} style={{ opacity: p }}>
          {row ? <RowLayer row={row} F={F} /> : <EndScreen f={F - END_START} dur={FILM_FRAMES - END_START} />}
        </AbsoluteFill>
        <CornerTags F={F} />
        <ChapterTitle F={F} />
      </AbsoluteFill>
    </ManifestContext.Provider>
  );
};
