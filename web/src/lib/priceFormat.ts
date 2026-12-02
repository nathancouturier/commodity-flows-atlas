/**
 * How a price is written. Pure: no import, so that a test loads it as it is (lib/prices.ts re-exports both functions).
 * A negative number is written with U+2212, as fmtPct does.
 */

const MINUS = '−';
const formats = new Map<number, Intl.NumberFormat>();

/** A number with exactly `dec` decimals, grouped thousands, a true minus sign. */
export function fixedDecimals(dec: number): (v: number) => string {
  let f = formats.get(dec);
  if (!f) formats.set(dec, (f = new Intl.NumberFormat('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec })));
  const nf = f;
  return (v) => nf.format(v).replace(/^-/, MINUS);
}

/** Price formatting: 2 decimals (3 below 1), no decimals from 10,000. */
export function fmtPrice(v: number | null | undefined): string {
  if (v == null || Number.isNaN(v)) return '—';
  const a = Math.abs(v);
  return fixedDecimals(a >= 10000 ? 0 : a < 1 ? 3 : 2)(v);
}

/**
 * A value as its series gives it. A monthly or daily series is shown with the decimals its file holds (`dp`, written by the builder); an
 * annual series with the decimals of the published number itself (USGS gives 9,000, not 9,000.00, and 4.5, not 4.50: its values mix decimals,
 * so one `dp` would invent some); a series without `dp` uses the price format.
 */
export function fmtSeriesValue(m: { freq: string; dp?: number }, v: number | null | undefined): string {
  if (v == null || Number.isNaN(v)) return '—';
  if (m.freq === 'A') return fixedDecimals(Math.min(6, (String(v).split('.')[1] ?? '').length))(v);
  return m.dp != null && Number.isInteger(m.dp) && m.dp >= 0 && m.dp <= 3 ? fixedDecimals(m.dp)(v) : fmtPrice(v);
}
