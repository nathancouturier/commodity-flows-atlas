/**
 * The split of the United States' exports between customs districts and terminals (data/freight/port-split/usa-load.json), as the lane pages and the
 * country page print it: which rows a lane has, the shares of a row list, the rows that are shown, and the words of the block. Pure: no runtime import,
 * so that a test loads it as it is.
 *
 * A row is [place key, value] with the value in the source's unit, in thousands; the last row of a list may be "*" (the places the list does not
 * name). The file stores no share: it is the row's value over the sum of the values of all the rows of the list.
 */
import type { PortSplitFile } from '../types';

export type SplitRow = [string, number];

/** The rows a lane page prints for one group and one destination: `scope` "destination" for a group whose source gives a destination, "all" for one that does not. */
export interface SplitEntry {
  group: string;
  scope: 'destination' | 'all';
  rows: SplitRow[];
}

/**
 * The entry of a group for the destination `to` (an ISO3 code), or null. A group with any `to` entry is destination-specific: only
 * `groups[group].to[to]` counts, and a destination with no entry has none (no block, no placeholder). A group with no `to` at all is
 * all-destinations: its `all` rows. A group the file lacks has none.
 */
export function entryFor(file: PortSplitFile | null | undefined, group: string, to: string): SplitEntry | null {
  const g = file?.groups?.[group];
  if (!g) return null;
  const dest = g.to ?? {};
  if (Object.keys(dest).length > 0) {
    const rows = Object.prototype.hasOwnProperty.call(dest, to) ? dest[to] : undefined;
    return rows && rows.length > 0 ? { group, scope: 'destination', rows } : null;
  }
  return g.all && g.all.length > 0 ? { group, scope: 'all', rows: g.all } : null;
}

/** The entry of a group over all destinations (the country page), or null. */
export function allEntry(file: PortSplitFile | null | undefined, group: string): SplitEntry | null {
  const g = file?.groups?.[group];
  return g && g.all && g.all.length > 0 ? { group, scope: 'all', rows: g.all } : null;
}

/** The share of each row: its value over the sum of all the rows' values (they sum to 1). A list with no positive total has none. */
export function shares(rows: SplitRow[]): { key: string; share: number }[] {
  const total = rows.reduce((a, [, v]) => a + v, 0);
  if (!(total > 0)) return [];
  return rows.map(([key, v]) => ({ key, share: v / total }));
}

/** A share as it is printed: whole percent by its own value; a positive share that rounds to nothing is "<1". */
export function sharePct(share: number): string {
  const p = Math.round(share * 100);
  return p === 0 && share > 0 ? '<1' : String(p);
}

export interface TopRow {
  key: string;
  name: string;
  share: number;
  /** the percent as printed, without the sign */
  pct: string;
  /** the row that holds the places not named above */
  other?: boolean;
}

/**
 * The rows that are shown: the first `n` rows of the entry that have a name in `places` (never a code), then one row "Other" that holds the "*" row, the
 * rows beyond `n` and the rows that have no name. Rows keep the file's order (largest first). "Other" is absent when it rounds to nothing and no row went into it.
 */
export function topRows(entry: SplitEntry, places: Record<string, string>, n = 5): TopRow[] {
  const named: { key: string; share: number }[] = [];
  let rest = 0;
  let folded = false;
  let at = 0;
  for (const r of shares(entry.rows)) {
    if (r.key === '*') {
      rest += r.share;
      continue;
    }
    if (at++ < n && places[r.key]) {
      named.push(r);
    } else {
      rest += r.share;
      folded = true;
    }
  }
  const out: TopRow[] = named.map((r) => ({ key: r.key, name: places[r.key], share: r.share, pct: sharePct(r.share) }));
  if (folded || Math.round(rest * 100) > 0) out.push({ key: '*', name: 'Other', share: rest, pct: sharePct(rest), other: true });
  return out;
}

// ---------------------------------------------------------------- the words

type Kind = 'customs district' | 'terminal';

/** What the block is called: its places are customs districts or terminals. */
export const title = (kind: Kind): string => (kind === 'terminal' ? 'Terminals of loading' : 'Customs districts of export');

/** The label of the line of the country page: "Districts" or "Terminals". */
export const kindLabel = (kind: Kind): string => (kind === 'terminal' ? 'Terminals' : 'Districts');

/** The subject of a sentence that names the cargo of a group whose name is not enough ("LPG" stays upper case, "Soybean meal" becomes "soybean meal"). */
const SUBJECT: Record<string, string> = { coal: 'coal', 'crude-oil': 'crude oil', lng: 'LNG' };
export function subject(group: string, name: string): string {
  return SUBJECT[group] ?? name.split(' ').map((w) => (/^[A-Z0-9]{2,}$/.test(w) ? w : w.toLowerCase())).join(' ');
}

/**
 * The line under the shares: what a share is a share of. The group's name and the country's come in as arguments (the module has no data).
 * `scope` "all" says "all destinations" in place of the country.
 */
export function unitLine(a: { kind: Kind; basis: string; y: number | string; group: string; name: string; country: string; scope: 'destination' | 'all' }): string {
  const what = subject(a.group, a.name);
  const dest = a.scope === 'all' ? 'all destinations' : a.country;
  if (a.kind === 'terminal') return `Share of the ${a.basis} of United States ${what} exports to ${dest}, ${a.y}, by terminal.`;
  if (a.basis === 'barrels') return `Share of United States ${what} exports to all destinations, ${a.y}, in barrels. A district groups several ports.`;
  return `Share of the ${a.basis} of United States ${what} exports to ${dest}, ${a.y}. A district groups several ports.`;
}

/**
 * What a share of the line of the country page is a share of, as words for the muted clause: the vessel shipping weight of the Census Bureau's file, the tonnes of
 * the EIA's, the barrels of the crude oil quantity (a source that has no destination: all destinations). The component prints it and types no basis itself.
 */
export function basisPhrase(basis: string): string {
  return basis === 'barrels' ? 'share in barrels, all destinations' : `share of the ${basis}`;
}

/** The loading ports of a lane whose shares are measured, each with its share of the trade: the main one, then those of the other options. Empty for any other lane. */
export function measuredLoads(lane: { portBasis?: string; load: string[]; w?: number; opts?: { load: string; w: number | null }[] }): { id: string; w: number | null }[] {
  if (lane.portBasis !== 'measured') return [];
  const out = lane.load.map((id) => ({ id, w: lane.w ?? null }));
  for (const o of lane.opts ?? []) if (!out.some((x) => x.id === o.load)) out.push({ id: o.load, w: o.w });
  return out;
}

const list = (names: string[]): string => (names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}` : (names[0] ?? ''));

/**
 * The sentence that says how the lane relates to the shares above it. `basis` is the lane's `portBasis`: a lane whose loading port comes from the shares
 * ("measured") says so, `names` being its loading ports, one or two; a lane whose cargo a page names at the gateway ("single") is drawn through that port;
 * every other lane is drawn through its principal gateway, the first port listed. A lane that moves overland too (`mixed`) is told that the weight is
 * the sea part only.
 */
export function gatewayLine(basis: string | undefined, names: string[], mixed: boolean): string {
  const base =
    basis === 'measured' && names.length > 1
      ? `No district has half of the shipments: the lane is drawn from ${names[0]}, a port of the first district above, and its page also gives ${names[1]}, a port of the second.`
      : basis === 'measured' && names.length > 0
        ? `The lane is drawn from ${names[0]}, a port of the first district above.`
        : basis === 'single' && names.length > 0
          ? `The lane is drawn through ${list(names)}, the port a page names for this cargo (Atlas assumption); the shares above are a statistic of the whole country's exports.`
          : "The split above is a statistic of the whole country's exports, not of this lane's cargo; the lane is drawn through its principal gateway, the first port listed, the atlas's choice.";
  return mixed ? `${base} The weight is the sea part only; this trade also moves overland.` : base;
}
