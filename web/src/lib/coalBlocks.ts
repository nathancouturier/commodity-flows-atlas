/**
 * The coal blocks of the two coal pages (data/commodities/coal/blocks.json, loaded on demand): which pages ask for the file, which blocks a page
 * shows, the titles with the years the file gives, the cut at ten rows and the words of a figure. Pure (no import but types), so that a node test
 * loads it as it is (`web/scripts/coal-blocks.test.mjs`).
 *
 * Nothing here holds a figure or a year: they come from the file. A file that is empty, or a block that is partial, gives nothing.
 */
import type { CoalBlocksFile, CoalPairGroup, CoalPairsBlock, CoalPortGroup, CoalPortsBlock, CoalRank, CoalRankBlock, CoalTypesBlock } from '../types';

/** The commodity pages that have a coal blocks file: no other page asks for it. */
export const COAL_PAGES = new Set(['thermal-coal', 'met-coal']);
/** The pages that show the production by rank: the Thermal coal page only (the Metallurgical coal page has its own production table). */
export const RANK_PAGES = new Set(['thermal-coal']);
/** A long list shows its first ten rows; "Show all" shows the others. */
export const ROW_CUT = 10;

/** What a figure the source has no row for is printed as: a dash, never a zero. */
export const NO_ROW = '—';

/** The rows a list shows: the first ten, or all of them. */
export function cutRows<T>(rows: T[], all: boolean): T[] {
  return all ? rows : rows.slice(0, ROW_CUT);
}

/** The button of a list that is cut: nothing for a list of ten rows or fewer. */
export function showAllLabel(n: number, all: boolean): string | null {
  if (n <= ROW_CUT) return null;
  return all ? 'Show fewer' : `Show all (${n})`;
}

/** A figure as the page prints figures (`fmt` of lib/format, passed in so that this module imports nothing), a dash for a missing one. */
export function figureText(v: number | null | undefined, fmt: (n: number) => string): string {
  return v == null || !Number.isFinite(v) ? NO_ROW : fmt(v);
}

/** A share as a whole per cent, "<1%" under one, a dash for a missing one. */
export function shareText(s: number | null | undefined): string {
  if (s == null || !Number.isFinite(s)) return NO_ROW;
  const p = s * 100;
  return p > 0 && p < 1 ? '<1%' : `${Math.round(p)}%`;
}

/** The world's share of metallurgical coal, from the world row of the types block (both figures are the file's). */
export function worldShare(b: CoalTypesBlock): number | null {
  const { all, met } = b.world ?? ({} as CoalTypesBlock['world']);
  return Number.isFinite(all) && Number.isFinite(met) && all > 0 ? met / all : null;
}

/** The years of a list, once each, oldest first: "2024", or "2023 and 2024". */
export function yearsText(ys: number[]): string {
  const u = [...new Set(ys.filter((y) => Number.isInteger(y)))].sort((a, b) => a - b);
  return u.length > 1 ? `${u.slice(0, -1).join(', ')} and ${u[u.length - 1]}` : u.join('');
}

/** The two kinds of a pair or a port table in the order of the page: metallurgical first on the Metallurgical coal page, thermal first elsewhere. */
export function kindOrder(id: string): ['thermal' | 'met', 'thermal' | 'met'] {
  return id === 'met-coal' ? ['met', 'thermal'] : ['thermal', 'met'];
}

const hasRows = (g: { rows?: unknown[] } | undefined): boolean => Array.isArray(g?.rows) && g!.rows.length > 0;

/** The pair groups of the file with rows, in the file's order. */
export function pairGroups(b: CoalPairsBlock | undefined): CoalPairGroup[] {
  return Array.isArray(b?.groups) ? b!.groups.filter(hasRows) : [];
}

/** The port groups of the file with rows, in the file's order. */
export function portGroups(b: CoalPortsBlock | undefined): CoalPortGroup[] {
  return Array.isArray(b?.groups) ? b!.groups.filter(hasRows) : [];
}

/** The blocks of the file a page shows. A block with no rows is left out; a file that is null, empty or partial gives what it has. */
export interface CoalShown {
  types?: CoalTypesBlock;
  pairs?: CoalPairGroup[];
  ports?: CoalPortGroup[];
  rank?: CoalRankBlock;
}
export function blocksFor(id: string, f: CoalBlocksFile | null | undefined): CoalShown {
  const out: CoalShown = {};
  if (!f || !COAL_PAGES.has(id)) return out;
  if (hasRows(f.types) && Number.isInteger(f.types!.y)) out.types = f.types;
  const pg = pairGroups(f.pairs);
  if (pg.length) out.pairs = pg;
  const po = portGroups(f.ports);
  if (po.length) out.ports = po;
  if (RANK_PAGES.has(id) && hasRows(f.rank) && Number.isInteger(f.rank!.y)) out.rank = f.rank;
  return out;
}

export const typesTitle = (b: CoalTypesBlock): string => `Coal exports by type, EIA ${b.y}`;
export const pairsTitle = (g: CoalPairGroup[]): string => `Thermal and metallurgical coal by pair, ${yearsText(g.map((x) => x.y))}`;
export const portsTitle = (g: CoalPortGroup[]): string => `Coal exported by port, ${yearsText(g.map((x) => x.y))}`;
export const rankTitle = (b: CoalRankBlock): string => `Production by rank, EIA ${b.y}`;

/** The head of a rank column (the full name is its title) and of the columns of the other tables. */
export const RANK_HEAD: Record<CoalRank, string> = { anthracite: 'Anthr.', bituminous: 'Bitum.', subbituminous: 'Sub-b.', lignite: 'Lignite', metallurgical: 'Met.' };
export const RANK_NAME: Record<CoalRank, string> = {
  anthracite: 'Anthracite',
  bituminous: 'Bituminous coal',
  subbituminous: 'Subbituminous coal',
  lignite: 'Lignite',
  metallurgical: 'Metallurgical coal',
};
