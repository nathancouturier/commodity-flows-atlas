/**
 * The split of the United States' exports between customs districts and terminals (data/freight/port-split/usa-load.json) and that of its imports between
 * the customs districts where they landed (usa-discharge.json), as the lane pages and the country page print them: which
 * rows a lane has, the shares of a row list, the rows that are shown, and the words of the block. Pure: no runtime import, so that a test loads it as it is.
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

/**
 * The entry of a group for the seller `from` (an ISO3 code) in the file of the imports, or null. A seller of a main lane that the Bureau recorded no arrival
 * by ship from has an entry with no row: the page says so. A seller with no entry has none. The page of a lane kept for its history does not ask: the file is of one year, in which most
 * of these trades had all but stopped, and the lane ends at the usual port of its cargo.
 */
export function arrivalEntry(file: PortSplitFile | null | undefined, group: string, from: string): SplitEntry | null {
  const sellers = file?.groups?.[group]?.from;
  const rows = sellers && Object.prototype.hasOwnProperty.call(sellers, from) ? sellers[from] : undefined;
  return rows ? { group, scope: 'destination', rows } : null;
}

/**
 * For each district that a lane into the United States needs, in the order of its rows (the largest first), the customs port of the file that received the
 * most and its share of the district: the lane ends at the first, its option at the second.
 */
export function arrivalPorts(file: PortSplitFile, entry: SplitEntry, from: string): { customs: string; share: number }[] {
  const ports = file.groups[entry.group]?.port?.[from] ?? {};
  return entry.rows.filter(([k]) => ports[k]).map(([k]) => ({ customs: file.ports?.[ports[k][0]] ?? ports[k][0], share: ports[k][1] }));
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

/** What the block is called: its places are customs districts, of export or of arrival, or terminals. */
export const title = (kind: Kind, side: string = 'load'): string => (kind === 'terminal' ? 'Terminals of loading' : side === 'discharge' ? 'Customs districts of arrival' : 'Customs districts of export');

/** The label of the line of the country page: "Districts" or "Terminals". */
export const kindLabel = (kind: Kind): string => (kind === 'terminal' ? 'Terminals' : 'Districts');

/** The subject of a sentence that names the cargo of a group whose name is not enough ("LPG" and "(SOP)" stay upper case, "Soybean meal" becomes "soybean meal"). */
const SUBJECT: Record<string, string> = { coal: 'coal', 'crude-oil': 'crude oil', lng: 'LNG' };
export function subject(group: string, name: string): string {
  return SUBJECT[group] ?? name.split(' ').map((w) => (/^\W*[A-Z0-9]{2,}\W*$/.test(w) ? w : w.toLowerCase())).join(' ');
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

/** The line under the shares of the imports: what a share is a share of, and that neither a district nor a customs port is a berth. */
export function arrivalUnitLine(a: { basis: string; y: number | string; group: string; name: string; country: string }): string {
  return `Share of the ${a.basis} of United States ${subject(a.group, a.name)} imports from ${a.country}, ${a.y}. A district groups several customs ports, and a customs port several harbours.`;
}

/** Under this part of a lane's tonnage recorded by the United States, its page says so (LOW of pipeline/freight/build_port_arrivals.py). */
export const LOW_COVERAGE = 0.5;

/**
 * The part of a lane's tonnage (`kt`) that the rows of its entry hold (kt): the United States' own record against the tonnage that reconciles both declarations. Null when the
 * lane is not of the year `y` of the rows: a new trade year comes with the yearly job, the rows are read by hand.
 */
export const coverage = (entry: SplitEntry, y: number, lane: { kt: number; y: number | string }): number | null =>
  lane.kt > 0 && lane.y === y ? entry.rows.reduce((a, [, v]) => a + v, 0) / lane.kt : null;

/**
 * The sentence that says where a lane into the United States ends and why. `ends`: for the district that has half of the arrivals, or for the two largest,
 * the port the lane ends at, the customs port of the file that it stands for, and that customs port's share of its district. With no end, the United States
 * recorded no arrival by ship from the seller (`noArrival`). `part`: coverage(); under LOW_COVERAGE the page says how much of the lane the shares stand on.
 */
export function arrivalLine(ends: { port: string; customs: string; share: number }[], a: { y: number | string; country: string; mixed: boolean; part: number | null }): string {
  const at = (e: { port: string; customs: string; share: number }, nth: string) => `${e.port}, in the customs port of ${e.customs} (${sharePct(e.share)}% of the ${nth} district)`;
  const base =
    ends.length === 0
      ? `The United States recorded no arrival by ship of this cargo from ${a.country} in ${a.y}: only the seller declared the trade, and the lane ends at the port used for this cargo.`
      : ends.length > 1
        ? `No district has more than half of the arrivals: the lane ends at ${at(ends[0], 'first')}, and its other port is ${at(ends[1], 'second')}.`
        : `The lane ends at ${at(ends[0], 'first')}.`;
  const low = ends.length > 0 && a.part != null && a.part < LOW_COVERAGE ? ` The United States recorded ${sharePct(a.part)}% of the lane's tonnage, which also counts what the seller declared.` : '';
  return `${base}${low}${a.mixed ? ' The weight is the sea part only; this trade also moves overland.' : ''}`;
}

/**
 * What a share of the line of the country page is a share of, as words for the muted clause: the vessel shipping weight of the Census Bureau's file, the tonnes of
 * the EIA's, the barrels of the crude oil quantity (a source that has no destination: all destinations). The component prints it and types no basis itself.
 */
export function basisPhrase(basis: string): string {
  return basis === 'barrels' ? 'share in barrels, all destinations' : `share of the ${basis}`;
}

type Side = 'load' | 'discharge';
interface MeasuredLane {
  portBasis?: string;
  d: string;
  load: string[];
  discharge: string[];
  w?: number;
  wSrc?: { s: string; read?: string };
  opts?: { load: string; discharge: string; w: number | null }[];
}

/** The end of a lane whose shares are measured: the United States' own, where the cargo loads or, for a lane into the United States, where it lands. Null for any other lane. */
export const measuredSide = (lane: Pick<MeasuredLane, 'portBasis' | 'd'>): Side | null => (lane.portBasis !== 'measured' ? null : lane.d === 'USA' ? 'discharge' : 'load');

/**
 * The source of a port where a measured lane into the United States lands: the statistic names the customs port for this seller, so it is cited in place of the port's own page. Null
 * at any other end (the statistic of the exports names a district, and the page of the port says that the cargo loads there).
 */
export const arrivalSource = (lane: Pick<MeasuredLane, 'portBasis' | 'd' | 'wSrc'>, side: Side): { s: string; read?: string } | null =>
  side === 'discharge' && measuredSide(lane) === side && lane.wSrc ? { s: lane.wSrc.s, read: lane.wSrc.read } : null;

/**
 * A trade with no lane whose port of the United States is that of its customs districts (Pair.customs), as the measured lane that it would be: arrivalSource() cites the statistic for its
 * port of arrival. Undefined for any other trade.
 */
export const measuredPair = (pair: { d: string; customs: { s: string; read?: string } | null }): Pick<MeasuredLane, 'portBasis' | 'd' | 'wSrc'> | undefined =>
  pair.customs ? { portBasis: 'measured', d: pair.d, wSrc: pair.customs } : undefined;

type PairEnd = { unknown?: boolean } | null;

/** What a port is for a cargo that no page read names there, or names in the other direction only: not "the usual one". The keys are the bases of the lanes and pairs files. */
const NOT_THE_USUAL: Record<string, string> = {
  'general port of the country': 'a general port of the country, where no page that the atlas has read names this cargo',
  'page names the cargo in the other direction': 'one where a page names this cargo in the other direction',
};

/**
 * What the Route finder says of the port in the United States of a trade that the map does not draw: where it comes from the customs districts of that very trade, and else whether it is the
 * usual port of the cargo, a port whose page names the cargo in the other direction, or a general port. `source` is the name of the statistic, `basis` what the card prints of the page of
 * that port. Nothing when that port is not known: the card says so already, and an unknown port is not the usual one. A customs port is an area with several harbours, some under another
 * name (Marcus Hook in that of Chester), so the port belongs to it.
 */
export function smallTradeLine(pair: { d: string; load: PairEnd; dis: PairEnd; customs: { y: number | string } | null }, source: string, basis?: string): string | null {
  const into = pair.d === 'USA';
  if (pair.customs)
    return into
      ? `The port in the United States belongs to the customs port that received the most in the customs district with the largest share of this trade (${source}, ${pair.customs.y}).`
      : `The port in the United States is a port in the customs district with the largest share of this trade (${source}, ${pair.customs.y}).`;
  if ((into ? pair.dis : pair.load)?.unknown) return null;
  return `The port in the United States is ${NOT_THE_USUAL[basis ?? ''] ?? 'the usual one for this cargo'}: ${
    into ? 'the atlas has no customs record by district of this trade, or one too small to tell its port' : 'of the exports, the atlas reads the customs districts only for the lanes it draws'
  }.`;
}

/**
 * The sentence of a lane whose ports nothing decides between. `rule`: a coast rule chose one of them. `arrivals`: the year of the customs records by district that the atlas has of a lane into
 * the United States kept for its history: they say where the trade landed in that year, and nothing of the years for which the lane is drawn.
 */
export function openPortsLine(rule: boolean, arrivals: number | string | null = null): string {
  const drawn = `the first of each is the principal gateway, drawn on the map${rule ? ', chosen by a coast rule of the atlas' : ''}.`;
  return arrivals == null
    ? `No source says how this trade splits between ports: ${drawn}`
    : `The customs records by district are of ${arrivals}. For the earlier years of this lane no source says how the trade splits between ports: ${drawn}`;
}

/** The ports of that end, each with the share of its district in the trade: the main one, then those of the other options. Empty for the other end and for any other lane. */
export function measuredPorts(lane: MeasuredLane, side: Side): { id: string; w: number | null }[] {
  if (measuredSide(lane) !== side) return [];
  const out = lane[side].map((id) => ({ id, w: lane.w ?? null }));
  for (const o of lane.opts ?? []) if (!out.some((x) => x.id === o[side])) out.push({ id: o[side], w: o.w });
  return out;
}

/**
 * The ports of one end of a lane as its page and the Route finder list them, each with the share of its customs district when it has one. At the other end of a measured lane, the
 * ports of its options stand beside the main one: the line of distances names them, and each has its own source here.
 */
export function endPorts(lane: MeasuredLane, side: Side): { id: string; w: number | null }[] {
  const measured = measuredPorts(lane, side);
  if (measured.length) return measured;
  const others = lane.portBasis === 'measured' ? (lane.opts ?? []).map((o) => o[side]) : [];
  return [...new Set([...lane[side], ...others])].map((id) => ({ id, w: null }));
}

/** True when a lane of the file uses the port at that end, as its main port or as that of an option: the record of the port in the lane file is then of that end. */
export const lanesUse = (lanes: Pick<MeasuredLane, 'load' | 'discharge' | 'opts'>[] | undefined, id: string, side: Side): boolean =>
  !!lanes?.some((l) => l[side].includes(id) || (l.opts ?? []).some((o) => o[side] === id));

const list = (names: string[]): string => (names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}` : (names[0] ?? ''));

/**
 * The sentence that says how the lane relates to the shares above it. `basis` is the lane's `portBasis`: a lane whose loading port comes from the shares
 * ("measured") says so, `names` being its loading ports, one or two; a lane whose cargo a page names at the gateway ("single") is drawn through that port;
 * every other lane is drawn through its principal gateway, the first port listed. A lane that moves overland too (`mixed`) is told that the weight is
 * the sea part only. `abroad`: for each of `names`, the country of a port outside the United States, or null (the coal of Montana, counted in the district of Seattle, crosses the border
 * by rail and loads at Roberts Bank, in Canada: it is no port of the district).
 */
export function gatewayLine(basis: string | undefined, names: string[], mixed: boolean, abroad: (string | null)[] = []): string {
  const at = (i: number, district: string) =>
    abroad[i] ? `${names[i]}, in ${abroad[i]}, where the cargo of the ${district} loads after it crosses the border by rail` : `${names[i]}, a port of the ${district}`;
  const base =
    basis === 'measured' && names.length > 1
      ? `No district has more than half of the shipments: the lane is drawn from ${at(0, 'first district above')}, and its page also gives ${at(1, 'second')}.`
      : basis === 'measured' && names.length > 0
        ? `The lane is drawn from ${at(0, 'first district above')}.`
        : basis === 'single' && names.length > 0
          ? `The lane is drawn through ${list(names)}, the port a page names for this cargo (Atlas assumption); the shares above are a statistic of the whole country's exports.`
          : "The split above is a statistic of the whole country's exports, not of this lane's cargo; the lane is drawn through its principal gateway, the first port listed, the atlas's choice.";
  return mixed ? `${base} The weight is the sea part only; this trade also moves overland.` : base;
}
