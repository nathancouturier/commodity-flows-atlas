/** Output against capacity: the arithmetic of two USGS tables of the same year (the page's `production` and its `capacity` table).
 *  No runtime import (`node --test` loads this file as it is); nothing is rounded here, the component prints a ratio as a whole percent. */
import type { Ranked } from '../types';

export interface CapacityRow {
  c: string;
  /** year-end capacity, in the unit of the capacity table */
  cap: number;
  /** output, in the unit of the production table */
  out: number;
  /** out / cap */
  ratio: number;
}

export interface CapacityUse {
  y: number | string;
  /** the countries that are in both tables, largest capacity first */
  rows: CapacityRow[];
  /** the two world totals (the sums of the lines of each table) and their ratio */
  world: { cap: number; out: number; ratio: number };
}

/** The countries that the two tables both list, with output over capacity; null when the two tables are not of the same year or have no world total. */
export function capacityUse(production: Ranked | undefined | null, capacity: Ranked | undefined | null): CapacityUse | null {
  if (!production || !capacity) return null;
  if (String(production.y) !== String(capacity.y) || production.u !== capacity.u) return null; // two years or two units: no ratio
  const wo = production.world;
  const wc = capacity.world;
  if (wo == null || wc == null || !(wc > 0)) return null;
  const out = new Map(production.rows.map((r) => [r.c, r.v] as const));
  const rows: CapacityRow[] = [];
  for (const r of capacity.rows) {
    const o = out.get(r.c);
    if (o == null || !(r.v > 0)) continue;
    rows.push({ c: r.c, cap: r.v, out: o, ratio: o / r.v });
  }
  if (!rows.length) return null;
  rows.sort((a, b) => b.cap - a.cap);
  return { y: capacity.y, rows, world: { cap: wc, out: wo, ratio: wo / wc } };
}
