// Preview entry for the map rows only: npx remotion still src/constantinople/mapsPreview.tsx map-s06 out.png --frame=0
import React from "react";
import { Composition, registerRoot, useCurrentFrame } from "remotion";
import { mapRows } from "./maps";
import type { Row } from "./types";
import rowsJson from "../../../longform/lf03-constantinople-1453-claude/shots_raw.json";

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
