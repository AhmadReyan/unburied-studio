// Geography for the LF04 maps (owner: maps agent). Coordinates are [longitude, latitude].
//
// DATA AND CREDIT (also in review/notes_maps.md)
// - Relief and sea: "Terrain Tiles" (Mapzen / AWS Open Data, terrarium): SRTM, GMTED2010 (USGS), ETOPO1 (NOAA), EU-DEM (produced using
//   Copernicus data and information funded by the European Union).
// - Danube, islands and coast: JRC Global Surface Water occurrence 1984-2021 (source: EC JRC / Google). Modern reservoirs were dropped.
// - River lines: (c) OpenStreetMap contributors, ODbL.
// - Trees and woods are decoration. The Danube's islands and arms are today's, not those of 1462.
// - Wallachia's outline about 1462 is simplified; the districts are INVENTED shapes that only carry the idea of "a few at a time".

export type LL = [number, number];
export type MapName = "wide" | "wal" | "winter" | "cross";

/** Web Mercator pixel frames of the baked images (printed by maps_src/bake.py). */
export const MAPS: Record<MapName, { zoom: number; x0: number; y0: number; w: number; h: number }> = {
  wide: { zoom: 9, x0: 72818, y0: 45779, w: 4223, h: 3747 },
  wal: { zoom: 10, x0: 147019, y0: 93156, w: 5170, h: 2969 },
  winter: { zoom: 11, x0: 296223, y0: 188702, w: 6408, h: 3348 },
  cross: { zoom: 12, x0: 594776, y0: 380675, w: 4077, h: 2825 },
};

/**
 * Places on the south bank from the list sent with Vlad's letter (Bogdan 1896 pp. 81-82; second copy in Andreescu 2015 p. 111).
 * sure = both editors read the name the same way, with no question mark in Bogdan's notes. The rest get an open circle and "about here".
 * Order west to east is ours, for the eye: the letter does not give the order of the raids.
 */
export const BANK: { name: string; at: LL; sure: boolean }[] = [
  { name: "Rahova", at: [23.965, 43.735], sure: false },
  { name: "Gigen", at: [24.48, 43.70], sure: false },
  { name: "Nicopolis", at: [24.895, 43.700], sure: true },
  { name: "Svishtov", at: [25.345, 43.612], sure: false },
  { name: "Batin", at: [25.685, 43.665], sure: true },
  { name: "Marotin", at: [26.085, 43.915], sure: true },
  { name: "Tutrakan", at: [26.61, 44.045], sure: false },
  { name: "Silistra", at: [27.262, 44.112], sure: true },
];
/** Where groups of riders go over the ice (north bank, south bank): illustrative. */
export const ICE: [LL, LL][] = [
  [[24.40, 43.86], [24.44, 43.70]], [[24.86, 43.85], [24.93, 43.67]], [[25.42, 43.75], [25.40, 43.58]], [[25.70, 43.80], [25.72, 43.62]],
  [[26.02, 44.05], [26.13, 43.88]], [[26.60, 44.19], [26.65, 44.01]], [[27.15, 44.27], [27.24, 44.08]],
];

export const TARGOVISTE: LL = [25.457, 44.925];
export const ADRIANOPLE: LL = [26.556, 41.677];
export const NICOPOLIS: LL = [24.893, 43.703];
export const TURNU: LL = [24.868, 43.742];
/** Middle of the river between them (s26). */
export const RIVER_AT: LL = [24.902, 43.711];

/** s10: Ottoman help in 1448, from the south over the Danube. Route not recorded: a plain curve. */
export const HELP_1448: LL[] = [[26.1, 43.25], [25.95, 43.55], [25.8, 43.9], [25.65, 44.25], [25.52, 44.6], [25.46, 44.86]];
/** s26: over the river by Nicopolis / Turnu and off north-east; direction of the first march simplified. */
export const CROSSING: LL[] = [[24.60, 43.505], [24.73, 43.555], [24.83, 43.63], [24.893, 43.70], [24.92, 43.755], [24.985, 43.795], [25.08, 43.825], [25.20, 43.862], [25.32, 43.915]];
/** s56: the way home, simplified; only the end (Adrianople, 11 July) is firmly recorded. */
export const HOME: LL[] = [[26.556, 41.677], [26.62, 42.0], [26.72, 42.5], [26.85, 43.0], [27.0, 43.5], [27.1, 43.95], [27.05, 44.35], [26.7, 44.7], [26.1, 44.85], [25.6, 44.88]];

/** District centres, same order as SEEDS in maps_src/bake.py (number = index + 1 in wal_districts.png). */
export const DISTRICTS: LL[] = [
  [22.95, 44.75], [23.35, 45.08], [23.35, 44.2], [23.85, 44.75], [24.05, 45.2], [24.35, 44.15], [24.75, 44.5], [24.85, 45.15], [25.35, 44.05],
  [25.4, 44.95], [25.25, 44.45], [25.95, 45.1], [26.1, 44.4], [26.75, 45.25], [26.95, 44.55], [27.3, 45.3], [27.5, 44.9],
];
/** s60: Radu waits on the border with some Ottoman troops (Balbi, Chalkokondyles); the place is not recorded. */
export const RADU_POST: LL = [27.02, 44.02];
