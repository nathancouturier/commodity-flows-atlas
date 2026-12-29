/**
 * The arithmetic of the voyage calculator of the route pages: which routes have one, what its fields start from, and the
 * formulas. Pure (no Preact, no fetch, no storage): `node --test` loads it as it is (scripts/voyage.test.mjs).
 *
 * The calculator is a calculation on the figures a visitor types. It is not a market rate and not a Baltic Exchange value. Its
 * formulas are those of a time-charter equivalent as the Baltic's Guide to Market Benchmarks lays the structure out (revenue less
 * the voyage costs, over the voyage days), with a weather allowance of zero (the visitor can put one into the port days or the port
 * costs). Nothing a market decides (hire, freight rate, commission, bunker price, port costs, canal tolls, port days, port fuel) has
 * a default: those fields start empty.
 *
 * The speed fields start from the speed of the route page (the one its laden days are counted at), so that both print the same days;
 * the fuel fields from the Baltic standard vessel's figure at that speed, and empty when the Baltic gives none. The visitor picks
 * another of its speeds (`speedChoices`) or types one.
 *
 * Every figure of a Baltic standard vessel is read through `standardVessel` and nowhere else, so that one line switches the
 * fuel defaults and the choice of speeds off (the fuel fields then start empty).
 */
import type { AltRouting, Route, VesselClass, VesselStd } from '../types';

/** The fields of the calculator, in the order of the form. Distances in nm, speeds in kn, fuel in t/day, money in USD. */
export type Field =
  | 'cargoT'
  | 'portDays'
  | 'ladenNm'
  | 'ballastNm'
  | 'ladenKn'
  | 'ballastKn'
  | 'ladenFuel'
  | 'ballastFuel'
  | 'portFuelT'
  | 'bunkerUsdPerT'
  | 'portCostsUsd'
  | 'tollsUsd'
  | 'hireUsdPerDay'
  | 'freightUsdPerT'
  | 'commissionPct';

export type Inputs = Record<Field, number | null>;

export const FIELDS: Field[] = [
  'cargoT', 'portDays', 'ladenNm', 'ballastNm', 'ladenKn', 'ballastKn', 'ladenFuel', 'ballastFuel', 'portFuelT',
  'bunkerUsdPerT', 'portCostsUsd', 'tollsUsd', 'hireUsdPerDay', 'freightUsdPerT', 'commissionPct',
];

/** What a market decides: these fields never have a default. */
export const MARKET_FIELDS: Field[] = ['portDays', 'portFuelT', 'bunkerUsdPerT', 'portCostsUsd', 'tollsUsd', 'hireUsdPerDay', 'freightUsdPerT', 'commissionPct'];

/** Fields that count as zero when empty, and are named in `excluded` when they are. */
export const OPTIONAL_FIELDS: Field[] = ['portDays', 'portFuelT', 'tollsUsd', 'portCostsUsd', 'commissionPct'];

/** The fields that a choice of speed fills. */
export const SPEED_FIELDS: Field[] = ['ladenKn', 'ballastKn', 'ladenFuel', 'ballastFuel'];

/** The label of each field, as the form and the line of what is not counted print it (unit last). */
export const FIELD_LABEL: Record<Field, string> = {
  cargoT: 'Cargo, t',
  portDays: 'Port and canal days',
  ladenNm: 'Laden distance, nm',
  ballastNm: 'Ballast distance, nm',
  ladenKn: 'Laden speed, kn',
  ballastKn: 'Ballast speed, kn',
  ladenFuel: 'Laden fuel, t/day',
  ballastFuel: 'Ballast fuel, t/day',
  portFuelT: 'Port fuel, t',
  bunkerUsdPerT: 'Bunker price, USD/t',
  portCostsUsd: 'Port costs, USD',
  tollsUsd: 'Canal tolls, round voyage, USD',
  hireUsdPerDay: 'Hire, USD/day',
  freightUsdPerT: 'Freight, USD/t',
  commissionPct: 'Total commission, %',
};

export const emptyInputs = (): Inputs => Object.fromEntries(FIELDS.map((f) => [f, null])) as Inputs;

// ------------------------------------------------------------------ which routes

/**
 * A route has a calculator when it is a laden voyage that a ship makes once, with a class that has a cargo. Not: a round-voyage
 * benchmark, a time-charter trip (`definition.tc`, or any benchmark with a duration as defined: delivery to redelivery, no return
 * leg to count), a trip drawn as its laden leg, a stand-in trace (the distance is another route's), an ended benchmark, a
 * container route (freight is per TEU).
 */
export function voyageEligible(r: Route): boolean {
  if (r.roundVoyage || r.drawnAs || r.standIn || r.discontinued) return false;
  if (r.definition?.tc || r.definition?.duration) return false;
  return r.vclass !== 'container';
}

// ------------------------------------------------------------------ the standard vessel

/**
 * Classes whose standard vessel burns a fuel other than fuel oil, so that a fuel-oil figure beside the speed would not describe
 * it: the standard vessel of the LNG class is the Baltic's LNG carrier of 174,000 cbm, whose benchmarks BLNG1-174 to BLNG3-174
 * are defined for a carrier "burning LNG fuel" (Guide to Market Benchmarks, version 7.09, which gives a fuel-oil and an LNG
 * figure for the same ship), and the atlas holds the fuel-oil figure only. Its speed is a default; its fuel fields start empty.
 */
const NO_FUEL_DEFAULT = new Set(['lng']);

/** A speed of a ship, laden and in ballast (kn), and the tonnes of fuel oil it burns a day at that speed; `fuel` is null when none is given. */
export interface SpeedFuel {
  speed: { laden: number; ballast: number };
  fuel: { laden: number; ballast: number } | null;
  /** source id and year of the row, when its page is not that of the standard vessel */
  src?: { s: string; y: number | string; url: string };
}

/** The speeds and fuel of the Baltic standard vessel that applies to a route, with the page they come from. */
export interface StandardVessel {
  /** the class whose standard vessel it is: the route's own, or the one its `bench` names */
  classId: string;
  fromBench: boolean;
  dwt?: number;
  /** every speed the page gives, fastest first; `fuel` is null in each when the class's figure is not a default (see NO_FUEL_DEFAULT) */
  speeds: SpeedFuel[];
  /** source id, year, page and the sentence the class page prints */
  s: string;
  /** the year of the figures, or `read 2026` where their page carries no date (the validator holds one of `y` and `read` in the class) */
  y: number | string;
  url?: string;
  n: string;
}

const pos = (x: unknown): x is number => typeof x === 'number' && Number.isFinite(x) && x > 0;
const legs = (o: { laden?: number; ballast?: number } | undefined): o is { laden: number; ballast: number } => pos(o?.laden) && pos(o?.ballast);
const hasSpeedAndFuel = (std: VesselStd | undefined): std is VesselStd => !!std && legs(std.speed) && legs(std.cons);

/**
 * The year of a page or, where it carries no date, the month it was read: printed `read 2026`, never as the year of the figures (the same
 * words as figureYear of lib/provenance.ts; this module imports no other module). validate-freight.mjs refuses neither or both.
 */
const yearOrRead = (o: { y?: number; read?: string }): number | string =>
  o.y ?? (/^(\d{4})-(0[1-9]|1[0-2])$/.test(o.read ?? '') ? `read ${o.read!.slice(0, 4)}` : 'year not stated');

/**
 * The standard vessel of a route's class: its own `std` when it has speed and fuel for both legs, else that of the class
 * named by `bench` (Supramax takes the Ultramax ship, Panamax the Kamsarmax, Newcastlemax the Capesize), else nothing.
 * This is the only place the calculator reads a Baltic figure: returning null here switches every fuel default and the choice of
 * speeds off.
 */
export function standardVessel(r: Pick<Route, 'vclass'>, classes: VesselClass[]): StandardVessel | null {
  const own = classes.find((c) => c.id === r.vclass);
  if (!own) return null;
  let from = own;
  let fromBench = false;
  if (!hasSpeedAndFuel(own.std)) {
    const named = own.bench ? classes.find((c) => c.id === own.bench!.id) : undefined;
    if (!named || !hasSpeedAndFuel(named.std)) return null;
    from = named;
    fromBench = true;
  }
  const std = from.std!;
  const src = std.moreSrc && { s: std.moreSrc.s, y: yearOrRead(std.moreSrc), url: std.moreSrc.url };
  const row = (speed: { laden?: number; ballast?: number }, cons: { laden?: number; ballast?: number }, page?: SpeedFuel['src']): SpeedFuel => ({
    speed: { laden: speed.laden!, ballast: speed.ballast! },
    fuel: NO_FUEL_DEFAULT.has(from.id) ? null : { laden: cons.laden!, ballast: cons.ballast! },
    ...(page ? { src: page } : {}),
  });
  return {
    classId: from.id,
    fromBench,
    dwt: std.dwt,
    speeds: [row(std.speed!, std.cons!), ...(std.more ?? []).filter((m) => legs(m.speed) && legs(m.cons)).map((m) => row(m.speed, m.cons, src))],
    s: std.s,
    y: yearOrRead(std),
    url: std.url,
    n: std.n,
  };
}

/** A row of the choice of speeds; `page`: the speed the laden days of the route page are counted at. */
export type SpeedChoice = SpeedFuel & { page: boolean };

/** The laden speed the route page counts its laden days at: the one assumed for the class. */
const pageSpeed = (r: Pick<Route, 'vclass' | 'speedKn'>, classes: VesselClass[]): number | null => {
  const cls = classes.find((c) => c.id === r.vclass);
  const kn = r.speedKn ?? cls?.speed?.v ?? cls?.speedKn;
  return pos(kn) ? kn : null;
};

/**
 * The speeds a visitor can pick: that of the route page first (the calculator opens on it), then the others of the standard vessel,
 * slowest first. The first row is the standard vessel's own when it has one of that laden speed; when it has none, or the class has no
 * standard vessel, it is the page's speed on both legs, with no fuel: a figure of another speed is not put in its place.
 */
export function speedChoices(r: Pick<Route, 'vclass' | 'speedKn'>, classes: VesselClass[]): SpeedChoice[] {
  const kn = pageSpeed(r, classes);
  const speeds = standardVessel(r, classes)?.speeds ?? [];
  const same = speeds.find((o) => o.speed.laden === kn);
  const first: SpeedFuel | null = same ?? (kn != null ? { speed: { laden: kn, ballast: kn }, fuel: null } : null);
  const rest = speeds.filter((o) => o !== same).sort((a, b) => a.speed.laden - b.speed.laden || a.speed.ballast - b.speed.ballast);
  return [...(first ? [{ ...first, page: true }] : []), ...rest.map((o) => ({ ...o, page: false }))];
}

/** The standard vessel's fuel a day at a speed of one leg: only at a speed its page gives, nothing is scaled. */
export function fuelAt(vessel: StandardVessel | null, leg: 'laden' | 'ballast', kn: number | null): number | null {
  return vessel?.speeds.find((o) => o.speed[leg] === kn)?.fuel?.[leg] ?? null;
}

// ------------------------------------------------------------------ defaults

/** Where a default comes from: a source id, the year of the page when a file gives one, and what the atlas did to it. */
export interface Trace {
  s: string;
  y?: number | string;
  /** "Atlas estimate" or "Atlas assumption" for a figure the atlas supplies itself */
  label?: string;
  n?: string;
  /** the page itself, where the registry entry stands for the pages of many publishers */
  url?: string;
}

export interface Defaults {
  values: Inputs;
  /** one entry per field that has a default */
  traces: Partial<Record<Field, Trace>>;
  /** the routing the distance is that of: null for the main one */
  routing: { label: string | null; via: string[] };
  /** the canals whose tolls the visitor may type: `suez` and `panama` in the routing's passages */
  canals: ('suez' | 'panama')[];
  /** null when the route's class has no standard vessel (or the defaults are off) */
  vessel: StandardVessel | null;
}

/** `suez` and `panama` among the passages of a routing, in the order crossed. Other passages' dues go into the port costs. */
export const tollCanals = (via: string[] | undefined): ('suez' | 'panama')[] =>
  (via ?? []).filter((c): c is 'suez' | 'panama' => c === 'suez' || c === 'panama');

/** The source of a figure of the standard vessel, as the block prints it; at a speed of another page (`kn`, of the leg), that page. */
export function vesselTrace(vessel: StandardVessel, leg?: 'laden' | 'ballast', kn?: number | null): Trace {
  const how = vessel.fromBench ? `standard ${vessel.classId} vessel` : 'standard vessel of the class';
  const fuel = vessel.speeds.some((o) => o.fuel);
  const src = leg && vessel.speeds.find((o) => o.speed[leg] === kn)?.src;
  return {
    s: src?.s ?? vessel.s,
    y: src?.y ?? vessel.y,
    ...(src ? { url: src.url } : {}),
    n: `${vessel.s === 'baltic' ? 'Baltic Exchange ' : ''}${how}${vessel.dwt ? `, ${vessel.dwt.toLocaleString('en-US')} dwt` : ''}: ${fuel ? 'fuel at the speed shown' : 'no fuel default'}`,
  };
}

/** The alternatives of a route that have a distance of their own (the `viaAlt` options of parallel straits have none). */
export const routingOptions = (r: Pick<Route, 'alts'>): AltRouting[] => (r.alts ?? []).filter((a) => pos(a.distanceNm));

/**
 * What each field starts from for a route and one of its routings (`alt`: an index into `routingOptions`, null for the main
 * routing). A field that no file holds and the atlas does not supply stays null.
 * - cargo: the parcel of the definition, when it is in tonnes;
 * - laden distance: the distance of the routing (SeaRoute, as the Distance tile shows it), with the year of the edition when
 *   `edition` (the registry entry of the network) carries its release date;
 * - ballast distance: the laden one, an Atlas estimate (the ship is taken to return in ballast by the same routing), dated alike;
 * - speeds and fuel: the row `choice` of `speedChoices`, the first one (the speed of the route page) unless the visitor picked
 *   another; the fuel is the standard vessel's at that speed, and none when its page gives none.
 */
export function voyageDefaults(r: Route, alt: number | null, classes: VesselClass[], edition?: { version?: string; released?: string }, choice = 0): Defaults {
  const values = emptyInputs();
  const traces: Partial<Record<Field, Trace>> = {};
  const options = routingOptions(r);
  const chosen = alt != null ? options[alt] : undefined;
  const via = chosen ? chosen.via : r.via;

  if (r.parcelUnit === 't' && pos(r.parcel)) {
    values.cargoT = r.parcel;
    traces.cargoT = {
      s: r.s,
      y: r.definition?.y,
      n: pos(r.parcelMax) ? 'Cargo size of the benchmark definition (the smaller of the two sizes it allows)' : 'Cargo size of the benchmark definition',
    };
  }

  const ladenNm = chosen ? chosen.distanceNm : r.distanceNm;
  if (pos(ladenNm)) {
    values.ladenNm = ladenNm;
    // the year of the release is read as lib/provenance.ts reads it (this module imports no other module)
    const ed = /^(\d{4})-\d{2}-\d{2}$/.exec(edition?.released ?? '');
    const editionY = ed ? Number(ed[1]) : undefined;
    traces.ladenNm = { s: 'eurostat-searoute', y: editionY, n: `SeaRoute${edition?.version ? ` ${edition.version}` : ''} network, Atlas routing` };
    values.ballastNm = ladenNm;
    traces.ballastNm = {
      s: 'atlas',
      y: editionY,
      label: 'Atlas estimate',
      n: 'Atlas estimate: the ship is taken to return in ballast by the same routing, so the ballast distance is the laden distance of the routing chosen. The benchmark definitions give no ballast leg.',
    };
  }

  const vessel = standardVessel(r, classes);
  const choices = speedChoices(r, classes);
  const row = choices[choice] ?? choices[0];
  if (row) {
    values.ladenKn = row.speed.laden;
    values.ballastKn = row.speed.ballast;
    if (vessel?.speeds.some((o) => o.speed.laden === row.speed.laden && o.speed.ballast === row.speed.ballast)) {
      const trace = vesselTrace(vessel, 'laden', row.speed.laden);
      traces.ladenKn = trace;
      traces.ballastKn = trace;
      if (row.fuel) {
        values.ladenFuel = row.fuel.laden;
        values.ballastFuel = row.fuel.ballast;
        traces.ladenFuel = trace;
        traces.ballastFuel = trace;
      }
    } else {
      // the speed of the page alone: the class's assumed one
      const cls = classes.find((c) => c.id === r.vclass);
      const y = typeof cls?.speed?.y === 'number' ? cls.speed.y : undefined;
      traces.ladenKn = { s: 'atlas', y, label: 'Atlas assumption', n: cls?.speed?.n ?? 'Atlas assumption: the laden service speed assumed for the class' };
      traces.ballastKn = { s: 'atlas', y, label: 'Atlas estimate', n: 'Atlas estimate: the ballast speed is taken equal to the laden speed' };
    }
  }
  return { values, traces, routing: { label: chosen ? chosen.label : null, via: via ?? [] }, canals: tollCanals(via), vessel };
}

// ------------------------------------------------------------------ the arithmetic

export interface Result {
  /** sea days of the laden leg Sl = Dl / (24 vl) and of the ballast leg Sb = Db / (24 vb); the ballast leg is 0 when Db is 0 */
  ladenDays: number | null;
  ballastDays: number | null;
  /** the port and canal days counted: the typed figure, 0 when empty */
  portDays: number | null;
  /** round-voyage days T = Sl + Sb + P */
  days: number | null;
  /** tonnes of fuel at sea M = cl Sl + cb Sb; fuel burned in port as typed; their sum, the tonnes paid for */
  seaFuelT: number | null;
  portFuelT: number | null;
  fuelT: number | null;
  /** bunker cost B = fuel x bunker price (USD) */
  bunkersUsd: number | null;
  /** canal tolls + port costs, as typed (0 when empty) */
  extrasUsd: number | null;
  /** freight that covers the hire H once the commission c (%) is taken off it: (H T + B + X) / (Q (1 - c / 100)), USD/t, with its parts (they add up to it) */
  freight: { usdPerT: number; parts: { hire: number; bunkers: number; tolls: number; portCosts: number; commission: number } } | null;
  /** time-charter equivalent of the typed rate F: (F Q (1 - c / 100) - B - X) / T, USD/day, negative when the rate does not cover the costs; the freight and the commission in it */
  tce: { usdPerDay: number; revenueUsd: number; commissionUsd: number } | null;
  /** the optional fields that were empty and counted as zero */
  excluded: Field[];
}

/** An optional figure: empty counts as zero, a negative or non-finite one makes the calculation impossible (null). */
const optional = (x: number | null): number | null => (x == null ? 0 : Number.isFinite(x) && x >= 0 ? x : null);

/** A commission leaves something of the freight: a percentage of 0 or more and under 100. */
export const commissionOk = (x: number | null): boolean => x == null || (Number.isFinite(x) && x >= 0 && x < 100);

/**
 * The formulas, with Q the cargo, Dl and Db the distances, vl and vb the speeds, cl and cb the fuel a day, P the port and canal
 * days, Fp the port fuel, p the bunker price, X = tolls + port costs, H the hire, F the freight and c the total commission (%):
 *   Sl = Dl / (24 vl), Sb = Db / (24 vb), T = Sl + Sb + P, M = cl Sl + cb Sb + Fp, B = M p, k = 1 - c / 100,
 *   freight that covers the hire = (H T + B + X) / (Q k), time-charter equivalent = (F Q k - B - X) / T.
 * Each result is null when one of its inputs is missing or is not a positive number (P, Fp, tolls, port costs and the commission may
 * be zero; a ballast distance of 0 needs neither a ballast speed nor ballast fuel). `shown` names the optional fields the form shows (a
 * route that crosses no canal has no tolls field): those that are empty are listed in `excluded`.
 */
export function voyage(i: Inputs, shown: Field[] = OPTIONAL_FIELDS): Result {
  const ladenDays = pos(i.ladenNm) && pos(i.ladenKn) ? i.ladenNm / (24 * i.ladenKn) : null;
  const noBallast = i.ballastNm === 0;
  const ballastDays = noBallast ? 0 : pos(i.ballastNm) && pos(i.ballastKn) ? i.ballastNm / (24 * i.ballastKn) : null;
  const portDays = optional(i.portDays);
  const portFuelT = optional(i.portFuelT);
  const tolls = optional(i.tollsUsd);
  const portCosts = optional(i.portCostsUsd);
  const extrasUsd = tolls != null && portCosts != null ? tolls + portCosts : null;
  const days = ladenDays != null && ballastDays != null && portDays != null ? ladenDays + ballastDays + portDays : null;

  let seaFuelT: number | null = null;
  if (ladenDays != null && ballastDays != null && pos(i.ladenFuel) && (noBallast || pos(i.ballastFuel))) {
    seaFuelT = i.ladenFuel * ladenDays + (noBallast ? 0 : i.ballastFuel! * ballastDays);
  }
  const fuelT = seaFuelT != null && portFuelT != null ? seaFuelT + portFuelT : null;
  const bunkersUsd = fuelT != null && pos(i.bunkerUsdPerT) ? fuelT * i.bunkerUsdPerT : null;

  // the part of the freight that is left once the commission is taken off it
  const kept = commissionOk(i.commissionPct) ? 1 - (i.commissionPct ?? 0) / 100 : null;

  let freight: Result['freight'] = null;
  if (kept != null && days != null && bunkersUsd != null && extrasUsd != null && tolls != null && portCosts != null && pos(i.cargoT) && pos(i.hireUsdPerDay)) {
    const q = i.cargoT;
    const costs = { hire: (i.hireUsdPerDay * days) / q, bunkers: bunkersUsd / q, tolls: tolls / q, portCosts: portCosts / q };
    const net = costs.hire + costs.bunkers + costs.tolls + costs.portCosts;
    freight = { usdPerT: net / kept, parts: { ...costs, commission: net / kept - net } };
  }
  let tce: Result['tce'] = null;
  if (kept != null && days != null && days > 0 && bunkersUsd != null && extrasUsd != null && pos(i.cargoT) && pos(i.freightUsdPerT)) {
    const revenueUsd = i.freightUsdPerT * i.cargoT;
    const commissionUsd = revenueUsd - revenueUsd * kept;
    tce = { usdPerDay: (revenueUsd - commissionUsd - bunkersUsd - extrasUsd) / days, revenueUsd, commissionUsd };
  }
  const excluded = shown.filter((f) => i[f] == null);
  return { ladenDays, ballastDays, portDays, days, seaFuelT, portFuelT, fuelT, bunkersUsd, extrasUsd, freight, tce, excluded };
}

// ------------------------------------------------------------------ typed text

/**
 * A typed number: digits with an optional decimal point and thousands commas ("1,250.5", " 12 ", ".5", "12."). A point with no
 * digit before or after it, empty text, a sign, letters and an exponent are not numbers (null); so is the value that is not
 * finite. "12." reads 12 so that typing 12.5 never passes through a refused text.
 */
export function parseNumber(text: string): number | null {
  const t = text.trim();
  if (!/^(?:\d+|\d{1,3}(?:,\d{3})+)?(?:\.\d*)?$/.test(t) || !/\d/.test(t)) return null;
  const v = Number(t.replace(/,/g, ''));
  return Number.isFinite(v) ? v : null;
}

/** A typed field: its value, and whether the text is something other than empty or a number (the field takes the warning colour). */
export function parseField(text: string): { value: number | null; invalid: boolean } {
  const value = parseNumber(text);
  return { value, invalid: value == null && text.trim() !== '' };
}

const usd0 = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 });
const usd2 = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const d1 = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const MINUS = '−';

/** Money with thousands separators: 2 decimals for a figure per tonne, none otherwise; a minus sign for a loss; a dash for nothing. */
export function formatUsd(v: number | null | undefined, perTonne = false): string {
  if (v == null || !Number.isFinite(v)) return '—';
  const s = (perTonne ? usd2 : usd0).format(Math.abs(v));
  return v < 0 && /[1-9]/.test(s) ? MINUS + s : s;
}

/** Days with one decimal. */
export function formatDays(v: number | null | undefined): string {
  return v == null || !Number.isFinite(v) ? '—' : d1.format(v);
}
