// The whole film, frame by frame, from shots_raw.json (owner: cards agent).
import React from "react";
import { AbsoluteFill, Freeze, OffthreadVideo, Sequence, staticFile, useCurrentFrame } from "remotion";
import type { CalculateMetadataFunction } from "remotion";
import rowsJson from "../../../longform/lf03-constantinople-1453-claude/shots_raw.json";
import { cardRows } from "./cards";
import { mapRows } from "./maps";
import { ChapterTitle, EndScreen, Letterbox, overlays } from "./overlays";
import { C, H, SANS, W, prog } from "./types";
import type { Row, SubShot } from "./types";

export const ROWS = rowsJson as unknown as Row[];
export const FILM_FRAMES = 21551;
export const END_START = ROWS[ROWS.length - 1].end_frame;

export type FullProps = { manifest: SubShot[] };

/** Rows that open with a dissolve (frames): only where the place or the time changes. Everything else is a hard cut. */
const DISSOLVE: Record<string, number> = { s06: 8, s14: 8, s20: 8, s25: 8, s32: 8, s36: 8, s42: 8, s45: 10, s55: 10, s59: 8, s60: 8, s61: 8, end: 10 };

export const calcFull: CalculateMetadataFunction<FullProps> = async ({ props, abortSignal }) => {
  let manifest = props.manifest;
  if (!manifest.length) {
    try {
      const r = await fetch(staticFile("constantinople/manifest.json"), { signal: abortSignal });
      if (r.ok) manifest = (await r.json()) as SubShot[];
    } catch {
      manifest = [];
    }
  }
  return { props: { manifest }, durationInFrames: FILM_FRAMES, fps: 30, width: W, height: H };
};

const Missing: React.FC<{ label: string; note: string }> = ({ label, note }) => (
  <AbsoluteFill style={{ background: "radial-gradient(#2b2927, #141312)", justifyContent: "center", alignItems: "center", fontFamily: SANS, color: "#8f8a80" }}>
    <div style={{ fontSize: 90, fontWeight: 700 }}>{label}</div>
    <div style={{ fontSize: 32, width: 1300, textAlign: "center", marginTop: 20 }}>{note}</div>
  </AbsoluteFill>
);

/** `F` is the film frame; it may run a few frames past the row while the next one dissolves in, then the last frame is held. */
const RowPicture: React.FC<{ row: Row; F: number; manifest: SubShot[] }> = ({ row, F, manifest }) => {
  const dur = row.end_frame - row.start_frame;
  const f = Math.min(dur - 1, Math.max(0, F - row.start_frame));
  const Comp = cardRows[row.id] ?? mapRows[row.id];
  if (Comp) return <Comp f={f} dur={dur} row={row} />;
  const sub = manifest.find((s) => s.row === row.id && f >= s.at && f < s.at + s.frames);
  if (!sub) return <Missing label={row.id} note={`No sub-shot at frame ${f} of ${dur}. ${row.note.slice(0, 140)}`} />;
  if (!sub.ready) return <Missing label={sub.id} note={`Clip not rendered yet. Frame ${f - sub.at + 1} of ${sub.frames}. ${row.note.slice(0, 140)}`} />;
  const clip = <OffthreadVideo src={staticFile(`constantinople/shots/${sub.id}.mp4`)} muted style={{ width: W, height: H }} />;
  return (
    <Sequence key={sub.id} from={row.start_frame + sub.at} layout="none">
      {F >= row.end_frame ? <Freeze frame={sub.frames - 1}>{clip}</Freeze> : clip}
    </Sequence>
  );
};

const RowLayer: React.FC<{ row: Row; F: number; manifest: SubShot[] }> = ({ row, F, manifest }) => {
  const dur = row.end_frame - row.start_frame;
  const f = Math.min(dur - 1, Math.max(0, F - row.start_frame));
  const Over = overlays[row.id];
  return (
    <AbsoluteFill>
      <RowPicture row={row} F={F} manifest={manifest} />
      {Over ? <Over f={f} dur={dur} row={row} /> : null}
    </AbsoluteFill>
  );
};

export const ConstantinopleFull: React.FC<FullProps> = ({ manifest }) => {
  const F = useCurrentFrame();
  const i = ROWS.findIndex((r) => F >= r.start_frame && F < r.end_frame);
  const isEnd = i < 0;
  const row = isEnd ? null : ROWS[i];
  const start = row ? row.start_frame : END_START;
  const prev = isEnd ? ROWS[ROWS.length - 1] : i > 0 ? ROWS[i - 1] : null;
  const d = DISSOLVE[row ? row.id : "end"] ?? 0;
  const p = d && prev ? prog(F, start - 1, start + d) : 1;
  return (
    <AbsoluteFill style={{ backgroundColor: C.night, fontVariantNumeric: "lining-nums" }}>
      {p < 1 && prev ? <RowLayer key={prev.id} row={prev} F={F} manifest={manifest} /> : null}
      <AbsoluteFill key={row ? row.id : "end"} style={{ opacity: p }}>
        {row ? <RowLayer row={row} F={F} manifest={manifest} /> : <EndScreen f={F - END_START} dur={FILM_FRAMES - END_START} />}
      </AbsoluteFill>
      <Letterbox F={F} />
      <ChapterTitle F={F} />
    </AbsoluteFill>
  );
};
