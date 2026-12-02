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
 * A converted value: at most `sig` significant digits, and no decimal finer than the published series' last decimal once scaled (`step`;
 * 0 where the series has no `dp`, and then the digits alone decide). The value is rounded once, at the decimals printed, so that rounding
 * to `sig` digits and then again to fewer decimals cannot move a figure that sits on a half.
 */
function fmtConverted(v: number, sig: number, step: number): string {
  const r = Number(v.toPrecision(sig));
  const bySig = r === 0 ? sig - 1 : Math.max(0, sig - 1 - Math.floor(Math.log10(Math.abs(r))));
  const byStep = step > 0 ? Math.max(0, Math.ceil(-Math.log10(step) - 1e-9)) : bySig;
  const dec = Math.min(bySig, byStep);
  return fixedDecimals(dec)(dec >= bySig ? r : v);
}

/**
 * A value as its series gives it. A monthly or daily series is shown with the decimals its file holds (`dp`, written by the builder); an
 * annual series with the decimals of the published number itself (USGS gives 9,000, not 9,000.00, and 4.5, not 4.50: its values mix decimals,
 * so one `dp` would invent some); a series without `dp` uses the price format. A series converted to another unit (`conv`, see
 * lib/priceUnits.ts) is shown with the digits of its conversion, whatever its frequency.
 */
export function fmtSeriesValue(m: { freq: string; dp?: number; conv?: { sig: number; step: number } }, v: number | null | undefined): string {
  if (v == null || Number.isNaN(v)) return '—';
  if (m.conv) return fmtConverted(v, m.conv.sig, m.conv.step);
  if (m.freq === 'A') return fixedDecimals(Math.min(6, (String(v).split('.')[1] ?? '').length))(v);
  return m.dp != null && Number.isInteger(m.dp) && m.dp >= 0 && m.dp <= 3 ? fixedDecimals(m.dp)(v) : fmtPrice(v);
}
