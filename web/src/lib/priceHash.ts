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
  /** index to 100 / real prices / log scale on or off (an address carries them; an open request that leaves them out keeps the drawer's own) */
  index?: boolean;
  real?: boolean;
  log?: boolean;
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
}

const SERIES_ID = /^[a-z0-9][a-z0-9:_-]*$/i;
const ISO_DAY = /^(\d{4})-(\d{2})-(\d{2})$/;
const toSec = (d: string): number => {
  const m = ISO_DAY.exec(d);
  return m ? Date.UTC(+m[1], +m[2] - 1, +m[3]) / 1000 : NaN;
};
const isoDay = (t: number): string => new Date(t * 1000).toISOString().slice(0, 10);

/**
 * Price explorer part of a link: `p=<series>[,<series>...]` (empty = the commodity's own series) opens it, with `pr=<from>_<to>`
 * (the period shown, two dates), `pd=<date>` (the date looked up: 2008, 2008-Q3, 2008-03, 2008-03-14) and `pf=` (`i` index to 100,
 * `r` real prices, `l` log scale). Null when the link has no `p`. Series ids are checked against the price index by the drawer.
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
  };
}

/** The writer of the same: the series, then what the drawer has settled on (`v`); the flags come in the order i, r, l, and none when none is set. */
export function writePriceParams(p: URLSearchParams, series: string[], v: PriceView | null): void {
  p.set('p', series.join(','));
  if (v?.range) p.set('pr', `${isoDay(v.range[0])}_${isoDay(v.range[1])}`);
  if (v?.date) p.set('pd', v.date);
  const flags = (v?.index ? 'i' : '') + (v?.real ? 'r' : '') + (v?.log ? 'l' : '');
  if (flags) p.set('pf', flags);
}
