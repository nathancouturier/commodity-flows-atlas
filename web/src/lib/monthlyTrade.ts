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

/** The sentence a source's terms ask to print under its figures, or null: only Eurostat's does (the US Census Bureau asks to be cited as the source, which the source line does). */
export function disclaimerFor(source: string | undefined): string | null {
  return source === 'eurostat-comext' ? MONTHLY_DISCLAIMER : null;
}

/** What the cells of a converted figure say under it: the atlas converted a volume to tonnes with a density, so the figure is an estimate. */
export const ESTIMATE = 'Atlas estimate';

/**
 * The note of the source line of a figure that is a volume converted by the atlas: where the volume comes from, what the atlas did to it (the factor in
 * words, as the file gives it), and that the result is an estimate. The Census Bureau is credited in the same line (the source ids are `atlas` and the Bureau's).
 */
export function volumeNote(label: string, flow: 'M' | 'X', how: string | undefined): string {
  const side = flow === 'M' ? 'imports by country of origin' : 'exports by country of destination';
  return `${label}, ${side}; volume of the Census Bureau converted to tonnes by the atlas${how ? ` (${how})` : ''} and summed by the atlas; ${ESTIMATE}`;
}

/** The title of a cell of an estimate: what the atlas did, in words. */
export function volumeTitle(how: string | undefined): string {
  return `${ESTIMATE}: volume converted to tonnes${how ? ` (${how})` : ''}, printed to two significant digits`;
}

/** The line under the note of a block whose figures are a volume converted to tonnes: the note above says net mass, and these figures are not. */
export function volumeLine(how: string | undefined): string {
  return `${ESTIMATE}: the quantities of this reporter are volumes, not net mass, converted to tonnes${how ? ` (${how})` : ''} and printed to two significant digits.`;
}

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

/**
 * The base year as the reporter declared it: the sum the file gives (`b`, read from the year-to-date fields of the Bureau's file of December), else the
 * sum of its twelve months; null when neither is complete.
 */
export function baseOf(s: Pick<MonthlySeries, 'v' | 'b'>, from: string, base: number): number | null {
  return typeof s.b === 'number' && Number.isFinite(s.b) ? s.b : baseSum(s.v, from, base);
}

/** How many months of the file come before the reporter's own first month (the values there are `null`): 0 unless the reporter says `from`. */
export function leadOf(file: { from: string }, rep: { from?: string }): number {
  return rep.from ? Math.max(0, monthNumber(rep.from) - monthNumber(file.from)) : 0;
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

/** "2026-12-15" -> "15 Dec 2026"; empty when the text is not a date. */
export function dayText(day: string | null | undefined): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(day ?? '');
  return m ? `${Number(m[3])} ${MON[Number(m[2]) - 1]} ${m[1]}` : '';
}

/** "2026-12-15" -> "accessed 15 Dec 2026": the date the dataset was read, as the source line states it; empty when there is none. */
export function readText(read: string | null | undefined): string {
  const d = dayText(read);
  return d ? `accessed ${d}` : '';
}

/** "read by hand on 3 Dec 2026": a reporter whose figures nothing refreshes (UN Comtrade's India) says when a person read them; "read by hand" alone when the date is not one. */
export function readByHand(read: string | null | undefined): string {
  const d = dayText(read);
  return d ? `read by hand on ${d}` : 'read by hand';
}

/**
 * The months the source posted again that the atlas has not read again yet, with the date of the file whose figures the page shows
 * ("Mar 2025, Apr 2025: figures of the file read on 5 Dec 2026"); empty when there is none. Months of one reading are named together.
 * `within` keeps the months of a window (the last twelve months of a sum).
 */
export function staleText(stale: Record<string, string> | undefined, within?: (month: string) => boolean): string {
  const by = new Map<string, string[]>();
  for (const m of Object.keys(stale ?? {}).sort()) if (!within || within(m)) by.set(stale![m], [...(by.get(stale![m]) ?? []), monthLabel(m)]);
  return [...by.entries()].map(([d, ms]) => `${ms.join(', ')}: figures of the file read on ${dayText(d)}`).join('; ');
}

/**
 * The readings of a lane in the order the page shows them: what the importer declared first, what the exporter declared second. A lane with one
 * reading keeps it; the order of two never depends on which end is the United States.
 */
export function arrangeReadings<T extends { s: { f: 'M' | 'X' } }>(rows: T[]): T[] {
  return [...rows].sort((a, b) => Number(a.s.f === 'X') - Number(b.s.f === 'X'));
}

/** The stroke of the second line of a chart that draws the two declarations of a lane (px: dash, gap): the lines are told apart by it, not by colour. */
export const EXPORT_DASH = [5, 4];

/** The name of one line of the chart of a lane with two declarations, and of its row. */
export function declaredBy(name: string): string {
  return `Declared by ${name}`;
}

/**
 * The note of a lane with two declarations: each country's figures are its own, not reconciled and not averaged, and not added to the yearly
 * CEPII BACI figure. It claims no cause for a difference.
 */
export function twoNote(base: number | string, estimate = false): string {
  const what = estimate ? `in net mass, except where marked ${ESTIMATE} (a volume), and all modes of transport` : 'in net mass and all modes of transport';
  return `Customs statistics of each country, ${what}. Each country declares its own trade; the two figures are not reconciled and are not averaged. Neither is added to the CEPII BACI figure of ${base}.`;
}

/**
 * The months a chart of several declarations spans: from the earliest first month of any of them (`lead` months after the file's `from`) to the latest
 * last month; the number of months and the lead.
 */
export function chartSpan(file: { from: string }, reps: { from?: string; to: string }[]): { lead: number; span: number } {
  const lead = Math.min(...reps.map((r) => leadOf(file, r)));
  const end = Math.max(...reps.map((r) => monthNumber(r.to)));
  return { lead, span: end - monthNumber(file.from) + 1 - lead };
}

/**
 * The stretches of a series where it has no figure between two figures, as [the x of the figure before, the x of the figure after]: the chart does not
 * join them. Months before the first figure and after the last are not stretches (nothing is drawn there).
 */
export function nullGaps(values: (number | null)[], x: number[]): [number, number][] {
  const out: [number, number][] = [];
  let before = -1;
  for (let i = 0; i < values.length; i++) {
    if (!has(values[i])) continue;
    if (before >= 0 && i - before > 1) out.push([x[before], x[i]]);
    before = i;
  }
  return out;
}

/**
 * The line under the strip of a series whose base-year sum lies outside the band of the comparison with the yearly flows (`x`: the declared sum over
 * the raw CEPII BACI sum of the pair, as the file gives it). It claims no cause.
 */
export function xLine(base: number, reporter: string, x: number, estimate = false): string {
  return `The ${base} figure ${estimate ? 'that the atlas estimates from the volume declared by' : 'declared by'} ${reporter} is ${x} times the CEPII BACI figure of the pair (raw extract, all modes); the atlas does not establish why.`;
}

// ---------------------------------------------------------------- the commodity page's table

/** What the table says of the declarations it holds: said once under the table. */
export const MONTHLY_DEFINITION = "Each reporter declares its own trade: the figures are not reconciled with the other side's and are not added to the BACI flows.";

/** The rows a table shows before "Show all". */
export const ROWS_SHOWN = 10;

/** The groups of a commodity page that have a monthly file, in the page's order; none when the index is missing or is not a list of groups. */
export function shownGroups(index: { groups: string[] } | null | undefined, groups: string[] | undefined): string[] {
  return index && Array.isArray(index.groups) ? (groups ?? []).filter((g) => index.groups.includes(g)) : [];
}

const MONTH_TEXT = /^\d{4}-\d{2}$/;

/**
 * A group file as the blocks read it, or null: JSON that is well formed and has another shape (an error page that a server answers with a 200, a file of
 * another version) is no file. The blocks read these fields with no further check, so a file without them is refused here and the block is not drawn.
 */
export function asMonthlyFile(x: unknown): LanesMonthlyFile | null {
  const f = x as Partial<LanesMonthlyFile> | null;
  if (!f || typeof f !== 'object') return null;
  if (typeof f.group !== 'string' || (f.unit !== 'Mt' && f.unit !== 'kt') || typeof f.base !== 'number' || typeof f.from !== 'string' || !MONTH_TEXT.test(f.from)) return null;
  if (!Array.isArray(f.reporters) || !Array.isArray(f.series)) return null;
  const reporters = f.reporters.every((r) => !!r && typeof r.r === 'string' && (r.f === 'M' || r.f === 'X') && typeof r.s === 'string' && typeof r.to === 'string' && MONTH_TEXT.test(r.to));
  const series = f.series.every((s) => !!s && typeof s.r === 'string' && (s.f === 'M' || s.f === 'X') && typeof s.p === 'string' && Array.isArray(s.v));
  return reporters && series ? (f as LanesMonthlyFile) : null;
}

/** The reporters of a file that are blocs of countries (a name and a coverage) and have series: the chips of the table. */
export function blocReporters<R extends { r: string; f: string; name?: string; cover?: unknown }>(file: { reporters: R[]; series: { r: string; f: string }[] }): R[] {
  return file.reporters.filter((r) => r.name != null && r.cover != null && file.series.some((s) => s.r === r.r && s.f === r.f));
}

/** "European Union (27), imports": the label of a chip. */
export function reporterLabel(rep: { name?: string; r: string; f: string }): string {
  return `${rep.name ?? rep.r}, ${rep.f === 'M' ? 'imports' : 'exports'}`;
}

/** One partner of a bloc: its last twelve months, its base year and its 24-month line, as the reporter declared them. */
export interface PartnerRow {
  p: string;
  v: (number | null)[];
  x?: number;
  /** the sum of the twelve months that end with the reporter's last month, null unless every one has a figure */
  l12: ReturnType<typeof last12>;
  /** how many of those twelve months have a figure, and the sum of the ones that have (the order of the rows) */
  n12: number;
  part: number;
  /** the base year's sum, null unless every month of it has a figure */
  base: number | null;
  nBase: number;
  change: number | null;
  /** the last 24 months up to the reporter's last month (null where there is no figure) */
  trend: (number | null)[];
  /** the month of the first value of `trend` */
  trendFrom: string;
}

const figures12 = (v: (number | null)[], at: number): number => {
  let n = 0;
  for (let i = at; i < at + 12; i++) if (has(v[i])) n++;
  return n;
};

/**
 * The partner rows of one bloc reporter of a file: its series, each with the sums the table prints. Ordered by the last twelve months, the
 * largest first: the rows whose twelve months all have a figure by their sum, then the ones with a month missing by the sum of the months
 * they have (they print "no figure"), ties by partner code. The sum of partners is never made.
 */
export function partnerRows(file: Pick<LanesMonthlyFile, 'from' | 'base' | 'series'>, rep: { r: string; f: string; to: string; from?: string }): PartnerRow[] {
  const end = monthNumber(rep.to) - monthNumber(file.from);
  const lead = leadOf(file, rep);
  const atBase = monthNumber(`${file.base}-01`) - monthNumber(file.from);
  const rows = file.series
    .filter((s) => s.r === rep.r && s.f === rep.f)
    .map((s): PartnerRow => {
      const l12 = last12(s.v, file.from, rep.to);
      const base = baseOf(s, file.from, file.base);
      const lo = Math.max(lead, end - 23);
      const trend = Array.from({ length: end - lo + 1 }, (_, i) => (has(s.v[lo + i]) ? (s.v[lo + i] as number) : null));
      let part = 0;
      for (let i = Math.max(0, end - 11); i <= end; i++) if (has(s.v[i])) part += s.v[i] as number;
      return {
        p: s.p,
        v: s.v,
        x: s.x,
        l12,
        n12: end >= 11 ? figures12(s.v, end - 11) : 0,
        part,
        base,
        nBase: atBase >= 0 ? figures12(s.v, atBase) : 0,
        change: l12 && base != null ? changePct(l12.sum, base) : null,
        trend,
        trendFrom: monthAt(file.from, lo),
      };
    });
  return rows.sort((a, b) => Number(!!b.l12) - Number(!!a.l12) || (b.l12 ? b.l12.sum - (a.l12?.sum ?? 0) : b.part - a.part) || (a.p < b.p ? -1 : a.p > b.p ? 1 : 0));
}

/** "2,263.5": a total as the file gives it, with a thousands separator and no figure that the file does not have. */
export function totalText(tot: number): string {
  return new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 }).format(tot);
}

/** "20.6": a share of the file (0 to 1) as a percentage with one decimal. */
export function sharePct(v: number): string {
  return (Math.round(v * 1000) / 10).toFixed(1);
}

/**
 * The line under a table (an Atlas calc from the reporter's `cover`): what share of the group's tonnes in CEPII BACI the pairs of the table are, and
 * that the table covers no other pair. Said even when the share is small: silence would suggest that the table covers the commodity.
 */
export function coverText(rep: { name?: string; r: string; f: string; cover: { v: number; y: number; tot: number } }, label: string, unit: string): string {
  const us = rep.r === 'USA' || rep.r === 'IND';
  const country = rep.r === 'IND' ? 'India' : 'the United States';
  const who = rep.r === 'EU27' && rep.f === 'M' ? 'importer is a member state of the European Union and whose exporter is outside it' : us ? `${rep.f === 'M' ? 'importer' : 'exporter'} is ${country}` : null;
  const lead = who ? `Pairs whose ${who}` : `Pairs with ${rep.name ?? rep.r} as ${rep.f === 'M' ? 'importer' : 'exporter'}`;
  const decl = us ? `the declarations of the ${rep.f === 'M' ? 'importer' : 'exporter'}` : rep.f === 'M' ? 'the declarations of the importers' : 'the declarations of the exporters';
  return `${lead} are ${sharePct(rep.cover.v)} % of the ${totalText(rep.cover.tot)} ${unit} that CEPII BACI records for ${label} in ${rep.cover.y}. The table gives ${decl}; it covers no other pair.`;
}
