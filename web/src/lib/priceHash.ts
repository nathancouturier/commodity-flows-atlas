/**
 * The price explorer's part of the address, read and written: `p`, `pr`, `pd`, `pf`. Pure (types only are imported), so that a test
 * loads it as it is (web/scripts/price-hash.test.mjs). lib/store.ts calls it.
 */

/**
 * Price drawer. `null` = closed. Set it (or call openPrices() from lib/prices.ts) to open the drawer:
 * `{ commodity: 'copper' }` loads that commodity's price series, `{ series: ['brent-d'] }` an explicit list,
 * `date` ("1986", "2008-03", "2008-03-14") also zooms to and reads out that date.
 */
export interface PriceDrawerState {
  commodity?: string | null;
  series?: string[];
  date?: string;
  /** the period to show, seconds [from, to] (an address carries it) */
  range?: [number, number];
  /** index to 100 / real prices / log scale / 12-month average on or off (an address carries them; an open request that leaves them out keeps the drawer's own) */
  index?: boolean;
  real?: boolean;
  log?: boolean;
  avg?: boolean;
  /** the unit chosen for a series: `{ 'copper-m': 'lb' }` (an address carries it; an open request that leaves it out keeps the drawer's own) */
  units?: Record<string, string>;
  /** the currency the prices are shown in: one of CURRENCIES, `null` for US dollars as published (an address carries it; an open request that leaves it out keeps the drawer's own) */
  ccy?: string | null;
  /** changes on every open request so the drawer re-applies identical requests */
  nonce?: number;
}

/** What the open drawer shows beyond its series (the drawer writes it, the address carries it): period, date looked up, flags. */
export interface PriceView {
  range: [number, number] | null;
  date: string | null;
  index: boolean;
  real: boolean;
  log: boolean;
  avg: boolean;
  /** the units in force (a conversion that is applied: none while Real prices is on) */
  units: Record<string, string>;
  /** the currency in force (a conversion that is applied: none while Real prices is on), or null */
  ccy: string | null;
}

/** The currencies the drawer offers: the euro, the base of the ECB's rates, and five of the currencies it quotes (data/price-tools/fx-monthly.json holds them). */
export const CURRENCIES = ['EUR', 'CNY', 'JPY', 'INR', 'AUD', 'BRL'] as const;
export type CurrencyCode = (typeof CURRENCIES)[number];

/** `pc=EUR` as `'EUR'`; anything that is not one of the six codes (as written, capitals) is no currency. */
export function ccyFromParam(raw: string | null): CurrencyCode | null {
  return (CURRENCIES as readonly string[]).includes(raw ?? '') ? (raw as CurrencyCode) : null;
}

const SERIES_ID = /^[a-z0-9][a-z0-9:_-]*$/i;
/** `<series id>.<unit id>`: the id of a series holds no dot; the unit ids are the `id` of the alternatives of data/price-tools/units.json */
const UNIT_PAIR = /^([a-z0-9][a-z0-9:_-]*)\.([a-z0-9]+)$/i;
export const MAX_UNIT_PAIRS = 3;
const own = (o: object, k: string): boolean => Object.prototype.hasOwnProperty.call(o, k);

/**
 * `pu=copper-m.lb,brent-m.t` as `{ 'copper-m': 'lb', 'brent-m': 't' }`: at most three pairs, a pair that is not one is left out. Whether a
 * series has that unit is the drawer's to check (it holds the file); the address keeps what it was given.
 */
export function unitsFromParam(raw: string | null): Record<string, string> {
  const out: Record<string, string> = {};
  const pairs = (raw ?? '').split(',').flatMap((part) => {
    const m = UNIT_PAIR.exec(part);
    return m ? [[m[1], m[2]]] : [];
  });
  for (const [id, alt] of pairs.slice(0, MAX_UNIT_PAIRS)) out[id] = alt;
  return out;
}

/** The same written back: the series in the order of the chart, only those the address carries (`series`), at most three; an empty text for none. */
export function unitsToParam(units: Record<string, string>, series: string[]): string {
  return series
    .filter((id, i) => own(units, id) && SERIES_ID.test(id) && /^[a-z0-9]+$/i.test(units[id]) && series.indexOf(id) === i)
    .slice(0, MAX_UNIT_PAIRS)
    .map((id) => `${id}.${units[id]}`)
    .join(',');
}
const ISO_DAY = /^(\d{4})-(\d{2})-(\d{2})$/;
const toSec = (d: string): number => {
  const m = ISO_DAY.exec(d);
  return m ? Date.UTC(+m[1], +m[2] - 1, +m[3]) / 1000 : NaN;
};
const isoDay = (t: number): string => new Date(t * 1000).toISOString().slice(0, 10);

/**
 * Price explorer part of a link: `p=<series>[,<series>...]` (empty = the commodity's own series) opens it, with `pr=<from>_<to>`
 * (the period shown, two dates), `pd=<date>` (the date looked up: 2008, 2008-Q3, 2008-03, 2008-03-14), `pf=` (`i` index to 100,
 * `r` real prices, `l` log scale, `a` 12-month average), `pu=` (the unit of a series: `copper-m.lb`) and `pc=` (the currency: `EUR`). Null when the link has no `p`. Series ids are checked against the price index by the drawer.
 */
export function parsePriceParams(p: URLSearchParams): PriceDrawerState | null {
  const raw = p.get('p');
  if (raw === null) return null;
  const series = raw.split(',').filter((id) => SERIES_ID.test(id)).slice(0, 3);
  const r = /^(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})$/.exec(p.get('pr') ?? '');
  const range: [number, number] | undefined = r && toSec(r[1]) < toSec(r[2]) ? [toSec(r[1]), toSec(r[2])] : undefined;
  const date = p.get('pd');
  const flags = p.get('pf') ?? '';
  return {
    series: series.length ? series : undefined,
    date: date && /^\d{4}(-(Q[1-4]|\d{2}(-\d{2})?))?$/.test(date) ? date : undefined,
    range,
    index: flags.includes('i'),
    real: flags.includes('r'),
    log: flags.includes('l'),
    avg: flags.includes('a'),
    units: unitsFromParam(p.get('pu')),
    ccy: ccyFromParam(p.get('pc')),
  };
}

/** The writer of the same: the series, then what the drawer has settled on (`v`); the flags come in the order i, r, l, a, and none when none is set. */
export function writePriceParams(p: URLSearchParams, series: string[], v: PriceView | null): void {
  p.set('p', series.join(','));
  if (v?.range) p.set('pr', `${isoDay(v.range[0])}_${isoDay(v.range[1])}`);
  if (v?.date) p.set('pd', v.date);
  const flags = (v?.index ? 'i' : '') + (v?.real ? 'r' : '') + (v?.log ? 'l' : '') + (v?.avg ? 'a' : '');
  if (flags) p.set('pf', flags);
  const pu = v ? unitsToParam(v.units ?? {}, series) : '';
  if (pu) p.set('pu', pu);
  const pc = ccyFromParam(v?.ccy ?? null);
  if (pc) p.set('pc', pc);
}
