// The film's clock: rows, words and total length all come from the voice build, nothing is typed in by hand (owner: cards agent).
import rowsJson from "../../../longform/lf05-ai-superintelligence-agy/shots_raw.json";
import timeline from "../../../longform/lf05-ai-superintelligence-agy/audio/timeline.json";
import type { Row } from "./types";

export const ROWS = rowsJson as unknown as Row[];
export const END_START = ROWS[ROWS.length - 1].end_frame;
export const FILM_FRAMES: number = (timeline as unknown as { total_frames: number }).total_frames;
