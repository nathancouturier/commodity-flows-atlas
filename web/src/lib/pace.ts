/**
 * The curves of the "US export inspections" block (components/PaceBlock.tsx): the cumulative weekly inspections of a marketing year against
 * the year before, the mean of the complete years before it and the USDA's number for the year, from a pace file
 * (data/commodities/pace/<page>.json, in thousand tonnes) and the USDA's exports of the United States (data/commodities/history/<page>.json,
 * `t.exports`, in Mt). Pure functions and no import, so that Node runs the file as it is (scripts/pace.test.mjs).
 *
 * A week is a Thursday. Week i of a marketing year ends on `first` + 7 (i - 1) days. A week with no certificate of the grain is 0 in the file, so
 * a cumulative total stands still in it; a null exists only after the latest week. The USDA's number of a year is found by the label of the
 * year ("2026/27" is the `y` of a year of the file), never by its position and never by its kind.
 */

/** One marketing year of a pace file. */
export interface PaceYearData {
  y: string;
  first: string;
  w: number[];
  done: boolean;
}
/** The share of each calendar month, as a pace file holds it. */
export interface PaceMonthsData {
  from: number;
  to: number;
  v: number[];
}
export interface PaceData {
  through: string;
  my: PaceYearData[];
  months?: PaceMonthsData;
}
/** The USDA's number of the United States for each marketing year: `labels` ("2026/27"), `kinds` and `values` in Mt, one of each per year. */
export interface UsdaSeries {
  labels: string[];
  kinds?: (string | null)[];
  values: (number | null)[];
}
/** A USDA number found for a marketing year. */
export interface UsdaFigure {
  v: number;
  kind: string | null;
}

/** The pages that have a pace file (data/commodities/pace/<id>.json): the grains the Federal Grain Inspection Service counts. */
export const PACE_PAGES: ReadonlySet<string> = new Set(['wheat', 'corn', 'soybeans', 'sorghum']);

/** The complete years before the newest that make the average: at most this many (the atlas's choice). */
export const AVERAGE_YEARS = 5;
/** The average is drawn only when at least this many such years have the week (the atlas's choice). */
export const MIN_AVERAGE_YEARS = 3;
/** A year with fewer weeks than this has no curve yet. */
export const MIN_WEEKS = 2;

const DAY = 86400000;
const MONTH_ABBR = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const ms = (iso: string): number => Date.parse(`${iso}T00:00:00Z`);

/** "2026-11-26" as "26 Nov 2026". */
export function dateText(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  return m ? `${Number(m[3])} ${MONTH_ABBR[Number(m[2]) - 1]} ${m[1]}` : iso;
}
/** "2026-11-26" as "26 Nov". */
export function dayText(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  return m ? `${Number(m[3])} ${MONTH_ABBR[Number(m[2]) - 1]}` : iso;
}
/** The Thursday `n` weeks after `first`. */
export function weekDate(first: string, n: number): string {
  return new Date(ms(first) + n * 7 * DAY).toISOString().slice(0, 10);
}
/** The number of the week that ends on `day` in the year whose first week ends on `first` (the first is 1). */
export function weekNumber(first: string, day: string): number {
  return Math.round((ms(day) - ms(first)) / (7 * DAY)) + 1;
}
/**
 * The number of weeks of a marketing year whose first week ends on `first`: the year begins on the 1st of the month of that Thursday (the first
 * Thursday on or after the first day is within seven days of it) and lasts a year, and its last week ends on the first Thursday on or after its last day.
 */
export function yearWeeks(first: string): number {
  const f = new Date(ms(first));
  const lastDay = Date.UTC(f.getUTCFullYear() + 1, f.getUTCMonth(), 1) - DAY;
  const lastThursday = lastDay + ((4 - new Date(lastDay).getUTCDay() + 7) % 7) * DAY;
  return Math.round((lastThursday - ms(first)) / (7 * DAY)) + 1;
}

/** The running sum of the weekly values, in the unit of the file (kt). */
export function cumulative(w: number[]): number[] {
  const out: number[] = [];
  let s = 0;
  for (const v of w) {
    s += v;
    out.push(s);
  }
  return out;
}
const toMt = (kt: number): number => kt / 1000;

/** The history file's USDA exports of the United States as `paceCurves` takes them, or null when the page has none. */
export function usdaOf(hist: { t?: Record<string, { labels?: string[]; kinds?: (string | null)[]; c?: Record<string, (number | null)[]> }> } | null | undefined): UsdaSeries | null {
  const t = hist?.t?.exports;
  const values = t?.c?.USA;
  return t?.labels && values ? { labels: t.labels, kinds: t.kinds, values } : null;
}
/** The USDA's number of a marketing year, found by its label. Null when the label is not in the series or its value is missing. */
export function usdaFor(usda: UsdaSeries | null | undefined, label: string): UsdaFigure | null {
  if (!usda) return null;
  const i = usda.labels.indexOf(label);
  const v = i < 0 ? null : usda.values[i];
  return v == null || !Number.isFinite(v) ? null : { v, kind: usda.kinds?.[i] ?? null };
}
/** The word the headline uses for the number of a year: "forecast" for a forecast, "estimate" otherwise. */
export const kindWord = (kind: string | null | undefined): string => (kind === 'forecast' ? 'forecast' : 'estimate');
/** The words the page uses for the USDA's number of a year, by the kind the history file gives it. */
export function usdaName(kind: string | null | undefined): string {
  return kind === 'forecast' ? "the USDA's forecast" : kind === 'estimate' ? "the USDA's estimate" : "the USDA's latest figure";
}

/** The share of the USDA's number, in per cent. */
export const share = (mt: number, usdaMt: number): number => (100 * mt) / usdaMt;

export interface YearFigure {
  y: string;
  usda: number | null;
  kind: string | null;
}
export interface PaceCurves {
  /** the newest marketing year, "2026/27", and the one before it */
  y: string;
  prev: string | null;
  /** the Thursdays of the newest year, from its first week to the week it ends */
  x: string[];
  /** the week number of `through` in the newest year (never past the weeks the file holds) */
  week: number;
  /** cumulative inspections in Mt by week number (index 0 is week 1): null after the latest week of the year */
  thisYear: (number | null)[];
  /** the year before at the same week number; null past its last week */
  lastYear: (number | null)[] | null;
  /** the mean of the cumulative inspections of the complete years before the newest at the same week number; null when fewer than three complete years exist, or at a week that fewer than three of them have */
  average: (number | null)[] | null;
  /** the labels of the years of the average */
  averageYears: string[];
  /** the USDA's number for the newest year, a constant line; null when none */
  target: number | null;
  targetKind: string | null;
  /** the USDA's number of each year of the file, found by its label */
  years: YearFigure[];
}

/** The complete years before the newest, at most `AVERAGE_YEARS`, the latest ones. */
function averageSet(my: PaceYearData[]): PaceYearData[] {
  return my.slice(0, -1).filter((y) => y.done).slice(-AVERAGE_YEARS);
}

/** The cumulative curves of the newest marketing year of a file: this year, last year, the average and the target. Null when the file holds no year. */
export function paceCurves(file: PaceData, usda: UsdaSeries | null | undefined): PaceCurves | null {
  const my = file.my;
  const cur = my[my.length - 1];
  if (!cur) return null;
  const prev = my.length > 1 ? my[my.length - 2] : null;
  const weeks = Math.max(yearWeeks(cur.first), cur.w.length);
  const x = Array.from({ length: weeks }, (_, i) => weekDate(cur.first, i));
  const cum = (y: PaceYearData): number[] => cumulative(y.w);
  const curCum = cum(cur);
  const thisYear = x.map((_, i) => (i < curCum.length ? toMt(curCum[i]) : null));
  const prevCum = prev ? cum(prev) : null;
  const lastYear = prevCum ? x.map((_, i) => (i < prevCum.length ? toMt(prevCum[i]) : null)) : null;
  const set = averageSet(my);
  const setCum = set.map(cum);
  const average = set.length < MIN_AVERAGE_YEARS
    ? null
    : x.map((_, i) => {
        const have = setCum.filter((c) => i < c.length);
        return have.length < MIN_AVERAGE_YEARS ? null : toMt(have.reduce((a, c) => a + c[i], 0) / have.length);
      });
  const target = usdaFor(usda, cur.y);
  return {
    y: cur.y,
    prev: prev ? prev.y : null,
    x,
    week: Math.min(weekNumber(cur.first, file.through), cur.w.length),
    thisYear,
    lastYear,
    average,
    averageYears: set.map((y) => y.y),
    target: target ? target.v : null,
    targetKind: target ? target.kind : null,
    years: my.map((y) => {
      const f = usdaFor(usda, y.y);
      return { y: y.y, usda: f ? f.v : null, kind: f ? f.kind : null };
    }),
  };
}

/** The headline of the folded block: "to 26 Nov 2026: 17% of the USDA forecast". */
export function paceHeadline(file: PaceData, usda: UsdaSeries | null | undefined): string {
  const c = paceCurves(file, usda);
  if (!c) return '';
  const n = c.week;
  if (n < MIN_WEEKS) return `${c.y}: first inspections not yet reported`;
  const cum = c.thisYear[n - 1] as number;
  if (c.target == null) return `to ${dateText(file.through)}: ${cum.toFixed(1)} Mt inspected`;
  return `to ${dateText(file.through)}: ${Math.round(share(cum, c.target))}% of the USDA ${kindWord(c.targetKind)}`;
}

export interface PaceColumn {
  key: 'this' | 'last' | 'average';
  /** the head of the column: a marketing year, or "Average" */
  head: string;
  /** cumulative inspections to the week, Mt */
  cum: number | null;
  /** per cent of the USDA's number for that year (the mean of the shares of the years of the average) */
  share: number | null;
}
export interface PaceRows {
  week: number;
  /** the Thursday that ends the week this year */
  date: string;
  columns: PaceColumn[];
  /** the share row is printed: the newest year has a USDA number */
  shares: boolean;
}

/** The table under the chart: the cumulative at the latest week this year, at the same week last year and on average, and each one's share of its own year's USDA number. Null before the second week of the year. */
export function paceRows(file: PaceData, usda: UsdaSeries | null | undefined): PaceRows | null {
  const c = paceCurves(file, usda);
  if (!c || c.week < MIN_WEEKS) return null;
  const i = c.week - 1;
  const figure = (y: string) => c.years.find((f) => f.y === y)?.usda ?? null;
  const cumThis = c.thisYear[i] as number;
  const cumLast = c.lastYear ? c.lastYear[i] : null;
  const my = file.my;
  // the average's share is the mean of the shares of the years that have the week and a number of their own
  const parts = averageSet(my).filter((y) => y.w.length > i && figure(y.y) != null);
  const avgShare = c.average && c.average[i] != null && parts.length >= MIN_AVERAGE_YEARS
    ? parts.reduce((a, y) => a + share(toMt(cumulative(y.w)[i]), figure(y.y) as number), 0) / parts.length
    : null;
  const target = c.target;
  const prevFigure = c.prev ? figure(c.prev) : null;
  return {
    week: c.week,
    date: weekDate(my[my.length - 1].first, i),
    shares: target != null,
    columns: [
      { key: 'this', head: c.y, cum: cumThis, share: target != null ? share(cumThis, target) : null },
      { key: 'last', head: c.prev ?? '', cum: cumLast, share: cumLast != null && prevFigure != null ? share(cumLast, prevFigure) : null },
      { key: 'average', head: 'Average', cum: c.average ? c.average[i] : null, share: avgShare },
    ],
  };
}

export interface Calibration {
  y: string;
  /** inspections of the whole year and the USDA's number for it, Mt */
  inspected: number;
  usda: number;
  /** per cent */
  pct: number;
  text: string;
}
/** The gap between the inspections of the latest complete year and the USDA's number for it, as a sentence. Null when there is no complete year or no number for it. */
export function calibration(file: PaceData, usda: UsdaSeries | null | undefined): Calibration | null {
  const year = [...file.my].reverse().find((y) => y.done);
  if (!year) return null;
  const f = usdaFor(usda, year.y);
  if (!f) return null;
  const inspected = toMt(cumulative(year.w).slice(-1)[0] ?? 0);
  const pct = share(inspected, f.v);
  return {
    y: year.y,
    inspected,
    usda: f.v,
    pct,
    text: `In ${year.y} inspections for the whole year were ${pct.toFixed(1)}% of ${usdaName(f.kind)} of that year's exports (${inspected.toFixed(1)} of ${f.v.toFixed(1)} Mt), computed from the two series`,
  };
}

/** The label of the USDA line of the chart: "USDA forecast, November 2026". `report` is the month of the report ("November 2026") when the page's balance gives it. */
export function usdaLineLabel(kind: string | null | undefined, report?: string | null): string {
  const base = kind === 'forecast' ? 'USDA forecast' : kind === 'estimate' ? 'USDA estimate' : 'USDA latest figure';
  return report ? `${base}, ${report}` : base;
}

export interface MonthBar {
  name: string;
  v: number;
}
/** The twelve shares of the months strip, with the month names. */
export function monthBars(months: PaceMonthsData | undefined | null): MonthBar[] | null {
  if (!months || months.v.length !== 12) return null;
  return months.v.map((v, i) => ({ name: MONTH_ABBR[i], v }));
}
/** "Inspections certified by month of the year, 2021 to 2025 average (derived)". */
export function monthsTitle(months: PaceMonthsData): string {
  return `Inspections certified by month of the year, ${months.from} to ${months.to} average (derived)`;
}
/** The twelve shares as a sentence for assistive technology: "Jan 7.7%, Feb 8.6%, ...". */
export function monthsText(months: PaceMonthsData): string {
  return (monthBars(months) ?? []).map((b) => `${b.name} ${b.v.toFixed(1)}%`).join(', ');
}
