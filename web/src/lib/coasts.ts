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

const SIDE = { atlantic: 'on the Atlantic side (Gulf, Great Lakes and Caribbean included)', pacific: 'on the Pacific side' };

/** A share as it is printed: whole percent; a positive share that rounds to nothing is "<1", and a part that rounds to the whole ">99". */
const percent = (share: number): string => {
  const n = Math.round(share * 100);
  return n === 0 && share > 0 ? '<1' : n === 100 && share < 0.9995 ? '>99' : String(n);
};

/** The passages of a lane, as the page and the Route finder read them. */
export interface LanePassages {
  via: string[];
  viaAlt?: string[][];
  drawn?: { via: string[]; viaAlt: string[][] };
  coasts?: CoastPart[];
}

/**
 * The passages of the voyage that the page names, from the main port to the main port: what it has to cross (`via`) and what it may (`viaAlt`). They are those of the lane,
 * or its `drawn` where another port of a trade on two coasts changes them: the table under the voyage has the shares of the trade.
 */
export const drawnVoyage = (lane: LanePassages): { via: string[]; viaAlt: string[][] } => lane.drawn ?? { via: lane.via, viaAlt: lane.viaAlt ?? [] };

/**
 * The passages that the whole trade does not cross as the voyage drawn does. A passage that all the parts cross in the way that voyage does is left out: the page names it
 * already. The passages with the same two shares are one row, the largest shares first.
 */
export function passageShares(lane: LanePassages): PassageShare[] {
  const parts = lane.coasts ?? [];
  const { via, viaAlt } = drawnVoyage(lane);
  const option = new Set(viaAlt.flat());
  const sum = (key: 'via' | 'alt', id: string) => parts.reduce((a, p) => a + (p[key].includes(id) ? p.w : 0), 0);
  const whole = (share: number) => share > 0.999;
  const rows = new Map<string, PassageShare>();
  for (const id of new Set(parts.flatMap((p) => [...p.via, ...p.alt]))) {
    const must = sum('via', id);
    const may = sum('alt', id);
    if (via.includes(id) ? whole(must) : option.has(id) && whole(may)) continue;
    const key = `${percent(must)} ${percent(may)}`;
    const row = rows.get(key) ?? { ids: [], must, may };
    row.ids.push(id);
    rows.set(key, row);
  }
  return [...rows.values()].sort((a, b) => b.must - a.must || b.may - a.may);
}

/** "60%", "<1%", "0%": the two figures of a row. */
export const sharePercent = (share: number): string => `${percent(share)}%`;

/** "In 2024, 60% of this trade loaded on the Atlantic side (Gulf, Great Lakes and Caribbean included) and 40% on the Pacific side." */
export function coastsLine(parts: CoastPart[], end: 'load' | 'discharge', y: number | string): string {
  return `In ${y}, ${parts.map((p, i) => `${percent(p.w)}% ${i === 0 ? `of this trade ${end === 'load' ? 'loaded' : 'landed'} ` : ''}${SIDE[p.c]}`).join(' and ')}.`;
}

/**
 * Why a part only may cross the passages of its way: "Honduras also has ports on the Pacific side, and no page read says on which side this part loads: it counts as
 * 'may cross'." `end`: that of the United States. Null when no part is so.
 */
export function partnerCoastLine(parts: CoastPart[], end: 'load' | 'discharge', partner: string): string | null {
  const part = parts.find((p) => p.partnerCoast);
  if (!part) return null;
  return `${partner} also has ports on the ${part.c === 'pacific' ? 'Pacific' : 'Atlantic'} side, and no page read says on which side this part ${end === 'load' ? 'lands' : 'loads'}: it counts as "may cross".`;
}
