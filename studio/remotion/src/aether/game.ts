// Our own falling-block game: 9 columns, 14 rows, pieces of three to five cells that we drew ourselves, played badly on purpose (owner: cards agent).
import { rnd } from "./types";

export const NX = 9, NY = 14;
export type Cell = { x: number; y: number; c: number };
type Piece = { cells: [number, number][]; c: number };
const PIECES: Piece[] = [
  { cells: [[0, 0], [1, 0], [2, 0], [1, 1], [1, 2]], c: 0 },
  { cells: [[0, 0], [0, 1], [0, 2]], c: 1 },
  { cells: [[0, 0], [2, 0], [0, 1], [1, 1], [2, 1]], c: 2 },
  { cells: [[0, 1], [1, 1], [1, 0], [2, 0], [2, 1]], c: 0 },
  { cells: [[0, 0], [1, 0], [0, 1]], c: 2 },
  { cells: [[0, 0], [0, 1], [1, 1], [1, 2]], c: 1 },
];
const hits = (b: number[][], p: Piece, x: number, y: number) => p.cells.some(([i, j]) => x + i < 0 || x + i >= NX || y + j < 0 || (y + j < NY && b[y + j][x + i] >= 0));
const dropTo = (b: number[][], p: Piece, x: number) => { let y = NY; while (!hits(b, p, x, y - 1)) y--; return y; };

type Move = { p: Piece; x: number; y: number };
/** The bad player: from a few random places it takes the one that buries the most holes, but it never fills a row. */
const plan = () => {
  const b = Array.from({ length: NY + 6 }, () => Array<number>(NX).fill(-1));
  const moves: Move[] = [];
  for (let n = 0; n < 60; n++) {
    const p = PIECES[Math.floor(rnd(n * 3.77 + 1.3) * PIECES.length)], w = Math.max(...p.cells.map((q) => q[0])) + 1;
    let best: (Move & { s: number }) | null = null;
    for (let t = 0; t < 5; t++) {
      const x = Math.floor(rnd(n * 11.3 + t * 5.1) * (NX - w + 1)), y = dropTo(b, p, x), top = y + Math.max(...p.cells.map((q) => q[1]));
      if (top > 12) continue;
      let holes = 0;
      for (const [i, j] of p.cells) for (let k = y + j - 1; k >= 0 && b[k][x + i] < 0; k--) if (!p.cells.some(([a, c]) => a === i && y + c === k)) holes++;
      const full = p.cells.some(([, j]) => b[y + j].filter((v) => v >= 0).length + p.cells.filter((q) => q[1] === j).length >= NX);
      const s = holes * 1.1 - top * 1.4 - (full ? 99 : 0);
      if (!best || s > best.s) best = { p, x, y, s };
    }
    if (!best || best.s < -80) continue;
    for (const [i, j] of best.p.cells) b[best.y + j][best.x + i] = best.p.c;
    moves.push(best);
    if ([3, 4, 5].some((x) => b[11][x] >= 0)) break;
  }
  return moves;
};
export const MOVES = plan();
const PRE = 4;

/** Cells at frame f. Falling starts at 0; the stack is finished at `tLast`, then one last piece comes in and creeps down until `tStop`. */
export const board = (f: number, tLast: number, tStop: number): { still: Cell[]; falling: Cell[]; last: Cell[] } => {
  const still: Cell[] = [], falling: Cell[] = [], last: Cell[] = [];
  const n = MOVES.length - PRE, step = tLast / n;
  MOVES.forEach((m, i) => {
    const t0 = (i - PRE) * step, u = i < PRE ? 1 : (f - t0) / (step * 0.92);
    if (u < 0) return;
    const from = NY - 1, y = u >= 1 ? m.y : Math.max(m.y, Math.ceil(from - (from - m.y) * u * 1.12));
    const cells = m.p.cells.map(([a, b]) => ({ x: m.x + a, y: y + b, c: m.p.c }));
    (y === m.y ? still : falling).push(...cells);
  });
  if (f >= tLast) {
    const p = PIECES[2], u = Math.min(1, (Math.min(f, tStop) - tLast) / Math.max(1, tStop - tLast));
    const y = NY - Math.floor(u * 1.99);
    last.push(...p.cells.map(([a, b]) => ({ x: 3 + a, y: y - 1 + b, c: 3 })));
  }
  return { still, falling, last: last.filter((q) => q.y < NY) };
};
