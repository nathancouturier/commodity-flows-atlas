/**
 * A trade of the United States whose two coasts do not cross the same passages (the `coasts` of its lane): what share of it crosses each passage, and the sentence that says
 * on which coast it loads or lands. The page of a passage counts the same parts, so the two pages agree. Pure: scripts/coasts.test.mjs runs this file as it is.
 */
import type { CoastPart } from '../types';

/** Passages with the same two shares (0 to 1) of a trade: what has to cross them, and what may. */
export interface PassageShare {
  ids: string[];
  must: number;
  may: number;
}

const COAST = { atlantic: 'on the Atlantic and Gulf coasts', pacific: 'on the Pacific coast' };

/** A share as it is printed: whole percent; a positive share that rounds to nothing is "<1". */
const percent = (share: number): string => (share > 0 && Math.round(share * 100) === 0 ? '<1' : String(Math.round(share * 100)));

/**
 * The passages that the whole trade does not cross as the route drawn does: `via`, what that route has to cross, and `viaAlt`, what it may. A passage that all the parts
 * cross in the way the route says is left out: the page names it already. The passages with the same two shares are one row, the largest shares first.
 */
export function passageShares(lane: { via: string[]; viaAlt?: string[][]; coasts?: CoastPart[] }): PassageShare[] {
  const parts = lane.coasts ?? [];
  const option = new Set((lane.viaAlt ?? []).flat());
  const sum = (key: 'via' | 'alt', id: string) => parts.reduce((a, p) => a + (p[key].includes(id) ? p.w : 0), 0);
  const whole = (share: number) => share > 0.999;
  const rows = new Map<string, PassageShare>();
  for (const id of new Set(parts.flatMap((p) => [...p.via, ...p.alt]))) {
    const must = sum('via', id);
    const may = sum('alt', id);
    if (lane.via.includes(id) ? whole(must) : option.has(id) && whole(may)) continue;
    const key = `${percent(must)} ${percent(may)}`;
    const row = rows.get(key) ?? { ids: [], must, may };
    row.ids.push(id);
    rows.set(key, row);
  }
  return [...rows.values()].sort((a, b) => b.must - a.must || b.may - a.may);
}

/** "60%", "<1%", "0%": the two figures of a row. */
export const sharePercent = (share: number): string => `${percent(share)}%`;

/** "In 2024, 60% of this trade loaded on the Atlantic and Gulf coasts, 39% on the Pacific coast and 1% in customs districts that the file does not name." */
export function coastsLine(parts: CoastPart[], end: 'load' | 'discharge', y: number | string): string {
  const said = parts.map((p, i) => `${percent(p.w)}% ${i === 0 ? `of this trade ${end === 'load' ? 'loaded' : 'landed'} ` : ''}${p.c ? COAST[p.c] : 'in customs districts that the file does not name'}`);
  return `In ${y}, ${said.length > 1 ? `${said.slice(0, -1).join(', ')} and ${said[said.length - 1]}` : said[0]}.`;
}
