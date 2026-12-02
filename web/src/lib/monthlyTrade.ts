/**
 * The arithmetic and the words of the "Latest months" block of a lane page (components/MonthlyTrade.tsx): which series of a
 * monthly file belongs to a lane, the sum of the last twelve months, the sum of the base year as the same reporter declared it,
 * the change between them and the labels of months. Pure (no import but types), so that a node test loads it as it is:
 * `web/scripts/monthly-trade.test.mjs`. A month is "YYYY-MM"; a series holds one value per month from the file's `from`, in
 * thousand tonnes, with `null` for a month that has no figure.
 */
import type { LanesMonthlyFile, MonthlySeries } from '../types';

/** What Eurostat's copyright notice asks for where its data are modified: said once, printed under the source line and in the notices. */
export const MONTHLY_DISCLAIMER = 'Eurostat is not responsible for the figures as converted and summed by the atlas.';

const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** Months since year 0 of "YYYY-MM": the order and the distance of two months. */
export function monthNumber(m: string): number {
  return Number(m.slice(0, 4)) * 12 + Number(m.slice(5, 7)) - 1;
}

/** The month `i` months after `from` ("2024-11", 3 -> "2025-02"); `i` may be negative. */
export function monthAt(from: string, i: number): string {
  const t = monthNumber(from) + i;
  return `${Math.floor(t / 12)}-${String((t % 12) + 1).padStart(2, '0')}`;
}

/** "2026-09" -> "Sep 2026". */
export function monthLabel(m: string): string {
  return `${MON[Number(m.slice(5, 7)) - 1]} ${m.slice(0, 4)}`;
}

/** "−2.1%", "+4.8%", "0.0%", "—" for no figure: one decimal, and a change that rounds to zero carries no sign. */
export function signedPct(p: number | null | undefined): string {
  if (p == null || !Number.isFinite(p)) return '—';
  const r = Math.round(Math.abs(p) * 10) / 10;
  return `${r === 0 ? '' : p > 0 ? '+' : '−'}${r.toFixed(1)}%`;
}

/**
 * The series of a monthly file that speak for a lane: what the destination declared it imported from the origin (`f` "M"), or what
 * the origin declared it exported to the destination (`f` "X"). More than one series can belong to a lane (one for each reporter).
 */
export function laneSeries(file: Pick<LanesMonthlyFile, 'series'>, lane: { o: string; d: string }): MonthlySeries[] {
  return file.series.filter((s) => (s.f === 'M' ? s.r === lane.d && s.p === lane.o : s.r === lane.o && s.p === lane.d));
}

const has = (x: number | null | undefined): x is number => typeof x === 'number' && Number.isFinite(x);

/** Whether a series has figures enough to be drawn: three months or more. */
export function enough(v: (number | null)[]): boolean {
  return v.filter(has).length >= 3;
}

/**
 * The sum of the twelve months that end with `to`, with the first and the last of them, when every one of the twelve has a figure
 * (a month after the end of the series has none); otherwise null: a sum over a gap would be a smaller number that looks like a fall.
 */
export function last12(v: (number | null)[], from: string, to: string): { sum: number; first: string; last: string } | null {
  const end = monthNumber(to) - monthNumber(from);
  if (!Number.isFinite(end) || end < 11) return null;
  let sum = 0;
  for (let i = end - 11; i <= end; i++) {
    const x = v[i];
    if (!has(x)) return null;
    sum += x;
  }
  return { sum, first: monthAt(from, end - 11), last: to };
}

/** The sum of January to December of `base`, null when a month of it is missing or lies outside the series. */
export function baseSum(v: (number | null)[], from: string, base: number): number | null {
  const at = monthNumber(`${base}-01`) - monthNumber(from);
  if (!Number.isFinite(at) || at < 0 || at + 11 >= v.length) return null;
  let sum = 0;
  for (let i = at; i < at + 12; i++) {
    const x = v[i];
    if (!has(x)) return null;
    sum += x;
  }
  return sum;
}

/** `a` against `b` in per cent; null unless both are numbers and `b` is above zero. */
export function changePct(a: number | null | undefined, b: number | null | undefined): number | null {
  return has(a) && has(b) && b > 0 ? (a / b - 1) * 100 : null;
}

/** The labels of the months with no figure among the last `n` months up to `to` ("Mar 2025"), in order; a month past the end of the series has none. */
export function monthsWithout(v: (number | null)[], from: string, to: string, n: number): string[] {
  const end = monthNumber(to) - monthNumber(from);
  const out: string[] = [];
  for (let i = Math.max(0, end - n + 1); i <= end; i++) if (!has(v[i])) out.push(monthLabel(monthAt(from, i)));
  return out;
}

/** The file's thousand tonnes in the unit of the lane page: million tonnes for "Mt", unchanged otherwise. */
export function inUnit(kt: number, unit: string): number {
  return unit === 'Mt' ? kt / 1000 : kt;
}

/** "2026-12-15" -> "accessed 15 Dec 2026": the date the dataset was read, as the source line states it; empty when there is none. */
export function readText(read: string | null | undefined): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(read ?? '');
  return m ? `accessed ${Number(m[3])} ${MON[Number(m[2]) - 1]} ${m[1]}` : '';
}

/**
 * The line under the strip of a series whose base-year sum lies outside the band of the comparison with the yearly flows (`x`: the declared sum over
 * the raw CEPII BACI sum of the pair, as the file gives it). It claims no cause.
 */
export function xLine(base: number, reporter: string, x: number): string {
  return `The ${base} figure declared by ${reporter} is ${x} times the CEPII BACI figure of the pair (raw extract, all modes); the atlas does not establish why.`;
}
