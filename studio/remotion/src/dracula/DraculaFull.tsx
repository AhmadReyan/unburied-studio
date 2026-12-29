// The whole film, frame by frame, from shots_raw.json (owner: cards agent).
import React from "react";
import { AbsoluteFill, staticFile, useCurrentFrame } from "remotion";
import type { CalculateMetadataFunction } from "remotion";
import rowsJson from "../../../longform/lf04-dracula-night-attack-1462-claude/shots_raw.json";
import { cardRows } from "./cards";
import { hookRows } from "./hook";
import { ManifestContext, Missing, RowClips } from "./clips";
import { ChapterTitle, EndScreen, overlays } from "./overlays";
import { C, H, W, prog } from "./types";
import type { Row, RowMap, SubShot } from "./types";

export const ROWS = rowsJson as unknown as Row[];
export const FILM_FRAMES = 20825;
export const END_START = ROWS[ROWS.length - 1].end_frame;

export type FullProps = { manifest: SubShot[] };

// The maps agent's file is picked up as soon as it exists; until then its rows show labelled grey frames.
type MapsModule = { mapRows?: RowMap; mapOverlays?: RowMap };
declare const require: { context(dir: string, deep: boolean, re: RegExp): { (id: string): MapsModule; keys(): string[] } };
const mapsCtx = require.context("./", false, /^\.\/maps\.tsx$/);
const maps: MapsModule = mapsCtx.keys().length ? mapsCtx("./maps.tsx") : {};
const mapRows: RowMap = maps.mapRows ?? {};
const mapOverlays: RowMap = maps.mapOverlays ?? {};

/** Rows that open with a dissolve (frames): only where the place or the time changes. Everything else is a hard cut. */
const DISSOLVE: Record<string, number> = { s06: 10, s13: 10, s25: 8, s33: 6, s41: 8, s47: 12, s57: 12, s62: 8, s65: 10, s66: 10, s68: 10, end: 14 };

export const calcFull: CalculateMetadataFunction<FullProps> = async ({ props, abortSignal }) => {
  let manifest = props.manifest;
  if (!manifest.length) {
    try {
      const r = await fetch(staticFile("dracula/manifest.json"), { signal: abortSignal });
      if (r.ok) manifest = (await r.json()) as SubShot[];
    } catch {
      manifest = [];
    }
  }
  return { props: { manifest }, durationInFrames: FILM_FRAMES, fps: 30, width: W, height: H };
};

/** `F` is the film frame; it may run a few frames past the row while the next one dissolves in, then the last frame is held. */
const RowLayer: React.FC<{ row: Row; F: number }> = ({ row, F }) => {
  const dur = row.end_frame - row.start_frame;
  const f = Math.min(dur - 1, Math.max(0, F - row.start_frame));
  const Comp = hookRows[row.id] ?? cardRows[row.id] ?? mapRows[row.id];
  const Over = overlays[row.id];
  const MapOver = mapOverlays[row.id];
  return (
    <AbsoluteFill>
      {Comp ? <Comp f={f} dur={dur} row={row} /> : row.kind === "MAP" ? <Missing label={row.id} note={`Map not built yet. ${row.note}`} /> : <RowClips row={row} f={f} />}
      {MapOver ? <MapOver f={f} dur={dur} row={row} /> : null}
      {Over ? <Over f={f} dur={dur} row={row} /> : null}
    </AbsoluteFill>
  );
};

export const DraculaFull: React.FC<FullProps> = ({ manifest }) => {
  const F = useCurrentFrame();
  const i = ROWS.findIndex((r) => F >= r.start_frame && F < r.end_frame);
  const isEnd = i < 0;
  const row = isEnd ? null : ROWS[i];
  const start = row ? row.start_frame : END_START;
  const prev = isEnd ? ROWS[ROWS.length - 1] : i > 0 ? ROWS[i - 1] : null;
  const d = DISSOLVE[row ? row.id : "end"] ?? 0;
  const p = d && prev ? prog(F, start - 1, start + d) : 1;
  return (
    <ManifestContext.Provider value={manifest}>
      <AbsoluteFill style={{ backgroundColor: C.night, fontVariantNumeric: "lining-nums" }}>
        {p < 1 && prev ? <RowLayer key={prev.id} row={prev} F={F} /> : null}
        <AbsoluteFill key={row ? row.id : "end"} style={{ opacity: p }}>
          {row ? <RowLayer row={row} F={F} /> : <EndScreen f={F - END_START} dur={FILM_FRAMES - END_START} />}
        </AbsoluteFill>
        <ChapterTitle F={F} />
      </AbsoluteFill>
    </ManifestContext.Provider>
  );
};
