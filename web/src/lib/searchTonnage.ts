/**
 * The tonnage that orders the results of the search: among results that match the typed words equally well the larger comes first (`mt` in
 * searchMatch.ts). One rule for every kind: the largest yearly tonnage the atlas holds for the thing. The list prints none of them: the pages print
 * the figures they are made from, each with its source and its year.
 *
 *  lane          its flow of the latest year
 *  commodity     the larger of its world exports and of the seaborne trade of the customs groups of its page
 *  country       its recorded trade, in and out, of every customs group, by sea and over land (the EU27: its members' trade with the rest of the world)
 *  freight route the latest year of its customs corridor
 *  chokepoint    the larger of 365 days of PortWatch's daily volume and of the tonnage of the pairs whose route has to cross it
 *  asset         the larger of its capacity and its output; a port also has the last 52 weeks of PortWatch
 *  port          a port of the lanes: the flow of the lane its result opens
 *  vessel class  the deadweight of its typical ship
 *  company       its yearly figure of the commodity typed, or its largest one
 *  price series  that of its commodity (a spread or a ratio of two series: none)
 *
 * An item with no such figure comes after those that have one. The figures of the lanes, the commodities, the countries and the weeks of the ports stand
 * in files the search does not load: they are put together when the site is built (`buildSearchFile`, scripts/search-file.mjs) in one small file of the build
 * folder. The others are read from the catalogues in the browser. Type imports only: the build and the tests run this file as it is.
 */
import type { Chokepoint, CommodityData, InfraProps, LaneFile, PairsFile, PortTraffic, Route, VesselClass } from '../types';
import type { SearchWords } from './searchWords';

/** What one unit of a yearly weight is, in Mt a year. The volumes (barrels, gas) are not here: their conversions are in data/ and come with the search file. */
const UNIT_MT: Record<string, number> = { Mt: 1, 'Mt/y': 1, Mtpa: 1, 'Mt/day': 365, kt: 1e-3, 'kt/y': 1e-3, t: 1e-6, 't/y': 1e-6, 'tU/y': 1e-6 };

/** A figure of the atlas in Mt a year; 0 when there is none, or in a unit that is not one of a yearly quantity. A store is counted once full. */
export const mtOf = (f: { v: number; u?: string } | null | undefined, volumes: Record<string, number> = {}): number =>
  f && Number.isFinite(f.v) ? f.v * (UNIT_MT[f.u ?? ''] ?? volumes[f.u ?? ''] ?? 0) : 0;

export const routeMt = (r: Pick<Route, 'history'>): number => r.history?.at(-1)?.v ?? 0;
export const passageMt = (c: Pick<Chokepoint, 'trafficVol' | 'estimates'>): number => Math.max(mtOf(c.trafficVol), (c.estimates ?? []).reduce((a, e) => a + (e.mt?.[0] ?? 0), 0));
/** A capacity stated in ore treated at the mine ("ore processing capacity", 53 Mt at a copper mine) weighs the rock, not what leaves the mine. */
const ORE_TREATED = /\bore\b.*\bprocess/i;
/** `file`: the search file, for the tonnage of the PortWatch ports and the volumes. */
export const assetMt = (p: Pick<InfraProps, 'capacity' | 'output' | 'portwatch'>, file?: Pick<SearchFile, 'ports' | 'volumes'> | null): number =>
  Math.max(ORE_TREATED.test(p.capacity?.n ?? '') ? 0 : mtOf(p.capacity, file?.volumes), mtOf(p.output, file?.volumes), (p.portwatch && file?.ports[p.portwatch]) || 0);
/** A gas carrier is sized in cubic metres: the deadweight of its standard ship, where a page gives one. */
export const vesselMt = (v: Pick<VesselClass, 'size' | 'std'>): number => (v.size.u === 'dwt' ? v.size.typical : (v.std?.dwt ?? 0)) / 1e6;

/** The file the build writes for the search, relative to `data/`: Mt a year, three significant digits. */
export const SEARCH_FILE = 'freight/search.json';
export interface SearchFile {
  /** customs group -> origin -> destination: every lane that has a page */
  lanes: Record<string, Record<string, Record<string, number>>>;
  commodities: Record<string, number>;
  countries: Record<string, number>;
  /** by PortWatch port id */
  ports: Record<string, number>;
  /** what one unit of a volume weighs, by the unit: "kb/d", "Mb", "bcm", "bcm/y" */
  volumes: Record<string, number>;
  /** the tables of searchWords.ts */
  words: SearchWords;
}

/** What the file is made from: the files of data/, read by the build. */
export interface SearchSources {
  lanes: LaneFile[];
  pairs: PairsFile[];
  commodities: Pick<CommodityData, 'id' | 'summary'>[];
  /** a country page that stands for several countries (EU27), with their codes */
  unions: Record<string, string[]>;
  traffic: PortTraffic[];
  /** barrels of crude oil a tonne (data/price-tools/units.json) */
  barrels: number;
  words: SearchWords;
}

const WEEKS = 52;
const short = (mt: number): number => Number(mt.toPrecision(3));
const shortAll = (o: Record<string, number>): Record<string, number> => Object.fromEntries(Object.entries(o).filter(([, v]) => v > 0).map(([k, v]) => [k, short(v)]));

export function buildSearchFile({ lanes, pairs, commodities, unions, traffic, barrels, words }: SearchSources): SearchFile {
  // gas is converted as the page of natural gas converts its exports: it gives them in both units
  const gas = commodities.find((c) => c.id === 'natural-gas')?.summary.exports;
  const bcm = gas?.u === 'bcm' && gas.alt ? gas.alt.v / gas.v : 0;
  const out: SearchFile = { lanes: {}, commodities: {}, countries: {}, ports: {}, volumes: shortAll({ 'kb/d': 365 / barrels / 1e3, Mb: 1 / barrels, bcm, 'bcm/y': bcm }), words };
  for (const f of lanes) {
    const group: SearchFile['lanes'][string] = (out.lanes[f.group] = {});
    for (const l of f.lanes) (group[l.o] ??= {})[l.d] = short(mtOf({ v: l.flow.v, u: f.unit ?? 'Mt' }));
  }
  const sea: Record<string, number> = {};
  const trade: Record<string, number> = {};
  const add = (to: Record<string, number>, key: string, mt: number) => (to[key] = (to[key] ?? 0) + mt);
  for (const f of pairs) {
    add(sea, f.k, f.seaborne / 1e3);
    const [o, d, kt] = ['o', 'd', 'kt'].map((c) => f.cols.indexOf(c));
    // `rest`: the part over land of a pair whose row is the part by sea
    for (const [from, to, v] of [...f.rows.map((r) => [r[o], r[d], r[kt]] as const), ...(f.rest ?? [])]) {
      const mt = Number(v) / 1e3;
      add(trade, String(from), mt);
      add(trade, String(to), mt);
      for (const [union, members] of Object.entries(unions)) if (members.includes(String(from)) !== members.includes(String(to))) add(trade, union, mt);
    }
  }
  for (const c of commodities) sea[c.id] = Math.max(sea[c.id] ?? 0, mtOf(c.summary.exports, out.volumes), mtOf(c.summary.seaborne, out.volumes));
  out.commodities = shortAll(sea);
  out.countries = shortAll(trade);
  const weeks: Record<string, number> = {};
  for (const t of traffic) for (const way of [t.exports, t.imports]) for (const type of Object.values(way) as (number | null)[][]) add(weeks, t.id, mtOf({ v: type.slice(-WEEKS).reduce<number>((a, v) => a + (v ?? 0), 0), u: t.u }));
  out.ports = shortAll(weeks);
  return out;
}

/** What is wrong with a search file, or null: the build does not write a file with a fault, and the search does without it. */
export function searchFileIssue(f: SearchFile): string | null {
  for (const part of ['lanes', 'commodities', 'countries', 'ports', 'volumes', 'words'] as const) if (!f[part] || !Object.keys(f[part]).length) return `${part} is empty`;
  for (const [group, from] of Object.entries(f.lanes))
    for (const [o, to] of Object.entries(from)) for (const [d, mt] of Object.entries(to)) if (typeof mt !== 'number' || !(mt >= 0)) return `${group}:${o}-${d} has no tonnage`;
  for (const part of ['commodities', 'countries', 'ports', 'volumes'] as const)
    for (const [id, mt] of Object.entries(f[part])) if (typeof mt !== 'number' || !(mt > 0)) return `${part}: ${id} has no tonnage`;
  return null;
}
