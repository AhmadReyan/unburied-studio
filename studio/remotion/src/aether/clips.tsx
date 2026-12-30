// The 3D clips: manifest (written by render_full.py from out/shots_list.json), player, and the labelled grey frame for what is not rendered yet (owner: cards agent).
import React, { createContext, useContext } from "react";
import { AbsoluteFill, Freeze, OffthreadVideo, Sequence, staticFile, useCurrentFrame } from "remotion";
import { H, SANS, W } from "./types";
import type { Row, SubShot } from "./types";

export const ManifestContext = createContext<SubShot[]>([]);

export const Missing: React.FC<{ label: string; note: string; small?: boolean }> = ({ label, note, small }) => (
  <AbsoluteFill style={{ background: "radial-gradient(#2c2d2d, #151616)", justifyContent: "center", alignItems: "center", fontFamily: SANS, color: "#8d8d89" }}>
    <div style={{ fontSize: small ? 60 : 90, fontWeight: 700 }}>{label}</div>
    <div style={{ fontSize: 34, width: small ? 520 : 1300, textAlign: "center", marginTop: 20 }}>{note}</div>
  </AbsoluteFill>
);

/** One finished clip, showing its own frame `n` (0-based, clamped). Works from any row or time: the clip is mounted so that its frame n falls on the current film frame. */
export const Clip: React.FC<{ sub: SubShot; n: number; note?: string; small?: boolean }> = ({ sub, n, note = "", small }) => {
  const k = Math.max(0, Math.min(sub.frames - 1, Math.round(n)));
  if (!sub.ready) return <Missing label={sub.id} small={small} note={`Clip not rendered yet. Frame ${k + 1} of ${sub.frames}. ${note}`} />;
  return <MovieAt src={sub.src ?? `aether/shots/${sub.id}.mp4`} n={n} frames={sub.frames} style={{ width: W, height: H }} />;
};

/** Any clip under public/, showing its own frame n (0-based, clamped at both ends). */
export const MovieAt: React.FC<{ src: string; n: number; frames: number; style?: React.CSSProperties }> = ({ src, n, frames, style }) => {
  const F = useCurrentFrame();
  const k = Math.max(0, Math.min(frames - 1, Math.round(n)));
  const v = <OffthreadVideo src={staticFile(src)} muted style={style} />;
  return Math.round(n) === k ? <Sequence from={F - k} layout="none">{v}</Sequence> : <Freeze frame={k}>{v}</Freeze>;
};

export const useSubs = (rowId: string): SubShot[] => useContext(ManifestContext).filter((s) => s.row === rowId);

/** Whole-row 3D picture: the right sub-shot for frame f of the row. */
export const RowClips: React.FC<{ row: Row; f: number }> = ({ row, f }) => {
  const subs = useSubs(row.id);
  const sub = subs.find((s) => f >= s.at && f < s.at + s.frames);
  const note = row.note.slice(0, 150);
  if (!sub) return <Missing label={row.id} note={`No sub-shot yet. Frame ${f + 1} of ${row.frames}. ${note}`} />;
  return <Clip key={sub.id} sub={sub} n={f - sub.at} note={note} />;
};
