// Preview entry for the map rows only: npx remotion still src/dracula/mapsPreview.tsx map-s10 out.png --frame=0
import React from "react";
import { Composition, registerRoot, useCurrentFrame } from "remotion";
import { mapOverlays, mapRows as base } from "./maps";
import type { Row } from "./types";
import rowsJson from "../../../longform/lf04-dracula-night-attack-1462-claude/shots_raw.json";

const mapRows = { ...base, ...mapOverlays };
const rows = (rowsJson as unknown as Row[]).filter((r) => r.id in mapRows);
const One: React.FC<{ id: string }> = ({ id }) => {
  const f = useCurrentFrame();
  const row = rows.find((r) => r.id === id)!;
  const R = mapRows[id];
  return <R f={f} dur={row.frames} row={row} />;
};
registerRoot(() => (
  <>
    {rows.map((r) => (
      <Composition key={r.id} id={`map-${r.id}`} component={One} defaultProps={{ id: r.id }} durationInFrames={r.frames} fps={30} width={1920} height={1080} />
    ))}
  </>
));
