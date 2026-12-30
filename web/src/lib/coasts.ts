/**
 * A trade of the United States whose two coasts do not cross the same passages (the `coasts` of its lane): what share of it crosses each passage, and the sentence that says
 * on which coast it loads or lands. The page of a passage counts the same parts, so the two pages agree. And, for any lane, what the voyages to its other ports cross.
 * Pure: scripts/coasts.test.mjs runs this file as it is.
 */
import type { CoastPart, Lane } from '../types';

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
 * or its `drawn` where another port changes them: the table under the voyage has the shares of a trade on two coasts, and otherPortsLine() what the other ports cross.
 */
export const drawnVoyage = (lane: LanePassages): { via: string[]; viaAlt: string[][] } => lane.drawn ?? { via: lane.via, viaAlt: lane.viaAlt ?? [] };

/** True when the page speaks of one voyage, the one it names; false when its passages are those that every port of the lane has to cross. */
export const oneVoyage = (lane: LanePassages): boolean => !!(lane.drawn || lane.coasts);

/** The names of a passage, and altOptions() of lib/freight.ts: a list of passages as its choices, with the passages crossed together as one. */
export interface PassageWords {
  passage: (id: string) => string;
  options: (list: string[]) => string[][];
}

/** What one voyage crosses, in words: the passages it has to cross, each list of which it crosses one ("one of: Sunda Strait, Lombok Strait with Makassar Strait"), and those it may cross. */
function crossing(o: { via: string[]; viaAlt?: string[][] }, { passage, options }: PassageWords): { via: string; oneOf: string[]; may: string } {
  const lists = (o.viaAlt ?? []).map(options);
  return {
    via: o.via.map(passage).join(', '),
    oneOf: lists.filter((l) => l.length > 1).map((l) => `one of: ${l.map((x) => x.map(passage).join(' with ')).join(', ')}`),
    may: lists.filter((l) => l.length === 1).flat(2).map(passage).join(', '),
  };
}

/** The same on a line of the Route finder: "via Cape of Good Hope; one of: Sunda Strait, Lombok Strait; may cross: Korea Strait", or "no chokepoint". */
export function optionLine(o: { via: string[]; viaAlt?: string[][] }, words: PassageWords): string {
  const { via, oneOf, may } = crossing(o, words);
  return [via && `via ${via}`, ...oneOf, may && `may cross: ${may}`].filter(Boolean).join('; ') || 'no chokepoint';
}

/** The ends of a lane and of its other ports, with the passages of each option, and what tells whether the pages of the passages count the trade. */
export type LanePorts = LanePassages & Pick<Lane, 'd' | 'load' | 'discharge' | 'opts' | 'mode'> & { flow: { v: number | null } };

/**
 * What the voyages to the other ports of a lane cross, where it is not what the voyage drawn crosses: "To Santo Tomas de Castilla, the voyage has to cross no chokepoint."
 * With the voyage drawn, every passage that the file gives the lane is named. Of a trade on two coasts of the United States only the ports of its partner are said (the table
 * has the shares of the coasts). The last words are left out for a trade that the pages of the passages do not count: by sea and overland, or with no tonnage in the year.
 * Null when there is nothing to say.
 */
export function otherPortsLine(lane: LanePorts, port: (id: string, end: 'load' | 'discharge') => string, words: PassageWords): string | null {
  if (!lane.drawn) return null;
  // the straits of a list are a choice: their order says which way is the shorter, not what the voyage crosses
  const crosses = (o: { via: string[]; viaAlt?: string[][] }): string => JSON.stringify([o.via, (o.viaAlt ?? []).map((l) => [...l].sort())]);
  const us = !lane.coasts ? null : lane.d === 'USA' ? 'discharge' : 'load';
  const groups = new Map<string, { o: { via: string[]; viaAlt?: string[][] }; at: string[] }>();
  for (const o of lane.opts ?? []) {
    if (us && !lane[us].includes(o[us])) continue;
    const key = crosses(o);
    if (key === crosses(lane.drawn)) continue;
    const at = [!lane.load.includes(o.load) && `from ${port(o.load, 'load')}`, !lane.discharge.includes(o.discharge) && `to ${port(o.discharge, 'discharge')}`].filter(Boolean).join(' ');
    const g = groups.get(key) ?? { o, at: [] };
    if (!g.at.includes(at)) g.at.push(at);
    groups.set(key, g);
  }
  if (!groups.size) return null;
  const said = [...groups.values()].map((g) => {
    const at = g.at.join(' or ');
    const c = crossing(g.o, words);
    const must = c.via ? [`: ${c.via}`, ...c.oneOf].join('; ') : ` ${c.oneOf.join('; ') || 'no chokepoint'}`;
    return `${at[0].toUpperCase()}${at.slice(1)}, the voyage has to cross${must}${c.may && `; it may cross: ${c.may}`}.`;
  });
  const counted = !us && lane.mode !== 'mixed' && (lane.flow.v ?? 0) > 0;
  return `${said.join(' ')}${counted ? ' A passage that only some of these voyages cross counts as "may cross" on its own page.' : ''}`;
}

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
