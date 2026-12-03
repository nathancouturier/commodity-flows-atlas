/**
 * The units of the price drawer: the file data/price-tools/units.json (written by pipeline/prices/units.py), the alternatives of a series,
 * and a series converted to one of them. Pure: no import, so that a test loads it as it is (web/scripts/price-units.test.mjs).
 *
 * A conversion is the published value times a constant `k`, made in the browser: the published files and the CSV are not changed.
 * No factor is written here: every `k`, its page and the sentence that states it come from the file.
 */

/** definition (an exact unit), convention (a weight or a measure the trade agrees on, from a page), assumption (a ratio that is not the series' own) */
export type FactorKind = 'definition' | 'convention' | 'assumption';

export interface Factor {
  v: number;
  kind: FactorKind;
  what: string;
  page: string;
  read: string;
  also?: string[];
}

/** One other unit of a group of series: `u` replaces the unit, a value is multiplied by `k`; `text` is the sentence that states the factor. */
export interface Alt {
  id: string;
  u: string;
  k: number;
  kind: FactorKind;
  by: string[];
  text: string;
}

export interface Group {
  id: string;
  /** the published unit of every series of the group */
  from: string;
  ids: string[];
  alts: Alt[];
}

export interface UnitsFile {
  format: number;
  factors: Record<string, Factor>;
  groups: Group[];
}

/** What a converted series carries in its meta: where it comes from, what states the factor, and how many digits its figures may show. */
export interface ConvInfo {
  /** the published unit */
  from: string;
  /** the id of the alternative (the address carries it) */
  alt: string;
  kind: FactorKind;
  text: string;
  /** an assumption: the figure is printed with fewer digits and says so */
  estimate: boolean;
  /** significant digits a converted figure may show */
  sig: number;
  /** the smallest step of the published series (its last decimal), scaled by the factor; 0 when the series has no `dp` */
  step: number;
  /** the series was also converted to another currency (convertCurrency); `alt` is then '' where no unit was changed */
  ccy?: CcyInfo;
}

/** The ECB's monthly average rates (data/price-tools/fx-monthly.json): units of each currency per euro, from `start` to `to` (months, YYYY-MM); `null` where there is no rate. */
export interface RatesFile {
  s: string;
  base: string;
  start: string;
  to: string;
  asof: string;
  ccy: Record<string, (number | null)[]>;
}

/** What a series converted to a currency says about it: the currency, its first and last month with a rate, the months the series was published in, and the rates it was made with. */
export interface CcyInfo {
  code: string;
  /** the first and last month kept (YYYY-MM) */
  first: string;
  last: string;
  /** the months the series is published from and to, before the months without a rate were left out */
  publishedStart: string;
  publishedEnd: string;
  file: RatesFile;
}

/** Significant digits of a converted figure: four where the factor is a definition or a convention, two for an assumption. */
export const SIG_FIXED = 4;
export const SIG_ASSUMED = 2;

/** The alternatives of a series: empty when it has none (a series is in one group only). */
export function altsOf(file: UnitsFile | null | undefined, seriesId: string): Alt[] {
  return file?.groups.find((g) => g.ids.includes(seriesId))?.alts ?? [];
}

interface Convertible {
  meta: { unit: string; dp?: number; conv?: ConvInfo };
  x: number[];
  v: (number | null)[];
}

/**
 * The series in another unit: a new object of the same shape, with the values times `alt.k` (a gap stays a gap), the unit of the
 * alternative, and `meta.conv` for the places that say what was done. The input is not changed; `x` is shared; the id is the same.
 */
export function convertUnit<S extends Convertible>(s: S, alt: Alt): S {
  const estimate = alt.kind === 'assumption';
  const conv: ConvInfo = {
    from: s.meta.unit,
    alt: alt.id,
    kind: alt.kind,
    text: alt.text,
    estimate,
    sig: estimate ? SIG_ASSUMED : SIG_FIXED,
    step: (s.meta.dp != null ? 10 ** -s.meta.dp : 0) * alt.k,
  };
  return { ...s, meta: { ...s.meta, unit: alt.u, conv }, v: s.v.map((v) => (v == null ? null : v * alt.k)) };
}

/** What a converted figure is called where its source is named. */
export const convLabel = (c: Pick<ConvInfo, 'estimate'>): string => (c.estimate ? 'Atlas conversion, assumption' : 'Atlas conversion');

/** The words for the kind of a factor under its sentence (an assumption's own sentence already says so). */
export const KIND_WORD: Record<FactorKind, string> = { definition: 'definition', convention: 'convention', assumption: '' };

/** The word for the kind under a sentence, unless the sentence already says it ("a weight by convention (...)": the word is printed once). */
export const kindWord = (a: Pick<Alt, 'kind' | 'text'>): string => {
  const w = KIND_WORD[a.kind];
  return w && !a.text.includes(w) ? w : '';
};

/** The rates a currency conversion is made at, in the words of a sentence. */
export const FX_RATES_WORDS = "the ECB's monthly average rates";

/** A unit was changed (the alternative of the units table), as against a series that only changed currency. */
const unitChanged = (c: Pick<ConvInfo, 'alt'>): boolean => c.alt !== '';

/** What the chip of a converted series says about it (a statement). */
export const convTitle = (c: Pick<ConvInfo, 'estimate' | 'from' | 'alt' | 'ccy'>): string => {
  const rates = c.ccy ? (unitChanged(c) ? `: a unit factor, then ${FX_RATES_WORDS}` : ` at ${FX_RATES_WORDS}`) : '';
  return c.estimate ? `Atlas conversion, assumption: converted from ${c.from}${rates}` : `Converted from ${c.from} by the Atlas${rates}`;
};

/** The part of a source line that names the unit of a converted series and how it was reached: `EUR/lb, converted by the Atlas from USD/t (1 lb = ...) at the ECB's monthly average rates`. */
export const convLine = (unit: string, conv: Pick<ConvInfo, 'from' | 'text' | 'alt' | 'ccy'>): string =>
  `${unit}, converted by the Atlas from ${conv.from}${unitChanged(conv) ? ` (${conv.text})` : ''}${conv.ccy ? ` at ${FX_RATES_WORDS}` : ''}`;

// ---------------------------------------------------------------- currency

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
/** "2005-04" as "Apr 2005" */
export const monthLabel = (ym: string): string => `${MONTHS[Number(ym.slice(5, 7)) - 1]} ${ym.slice(0, 4)}`;
const ymOf = (t: number): string => new Date(t * 1000).toISOString().slice(0, 7);

/** Months from the first month of the file to the one of `t` (0 for the first); negative before it. */
function monthOffset(file: Pick<RatesFile, 'start'>, t: number): number {
  const d = new Date(t * 1000);
  const [sy, sm] = file.start.split('-').map(Number);
  return (d.getUTCFullYear() - sy) * 12 + d.getUTCMonth() - (sm - 1);
}

/** Months from `start` to `to`, both included. */
const monthsOf = (file: Pick<RatesFile, 'start' | 'to'>): number => (Number(file.to.slice(0, 4)) - Number(file.start.slice(0, 4))) * 12 + Number(file.to.slice(5, 7)) - Number(file.start.slice(5, 7)) + 1;

/** The ECB's average rate of the month of `t`, in units of `code` per euro (the euro itself is 1); null before the first month, after `to`, and where the array holds null. */
export function rateAt(file: RatesFile, code: string, t: number): number | null {
  const i = monthOffset(file, t);
  if (i < 0 || i >= monthsOf(file)) return null;
  if (code === file.base) return 1;
  const v = file.ccy[code]?.[i];
  return typeof v === 'number' ? v : null;
}

/** Units of `code` per US dollar in the month of `t`: the quotient of two monthly averages, each against the euro (a price in dollars is divided by the dollar's entry for the euro, and multiplied by the quotient for the others). */
export function perDollar(file: RatesFile, code: string, t: number): number | null {
  const usd = rateAt(file, 'USD', t);
  const c = rateAt(file, code, t);
  return usd == null || c == null || usd === 0 ? null : c / usd;
}

/** Whether a series can take a currency: a monthly price whose unit starts with USD (the rates are monthly averages; cents, indices and annual or daily series stay as they are). */
export const currencyEligible = (m: { freq: string; unit: string }): boolean => m.freq === 'M' && m.unit.startsWith('USD/');

interface Priced {
  meta: { unit: string; freq: string; start: string; end: string; dp?: number; conv?: ConvInfo };
  x: number[];
  v: (number | null)[];
}

/**
 * A monthly series priced in US dollars, in another currency: each month's value is multiplied by that month's rate (dollar to `code`), and the months
 * with no rate are left out, at the start and at the end of the series: nothing is carried forward and nothing is interpolated. A new object (the
 * input is not changed, `x` is cut, the id is the same); the unit is `code` and the rest of the unit; `meta.start` and `meta.end` are the first and last
 * month kept; `meta.conv` says what was done and keeps what a unit conversion before it said. The step (the last decimal the source publishes, scaled)
 * is the one of the month with the largest multiplier: never more decimals than the least precise month supports.
 * A series that cannot take a currency is returned as it is; `null` when no month of it has a rate.
 */
export function convertCurrency<S extends Priced>(s: S, code: string, file: RatesFile): S | null {
  if (!currencyEligible(s.meta)) return s;
  // the month's rate for each value: the currency's entry over the dollar's (the euro's is 1, so a price in dollars is divided by the dollar's entry)
  const own = s.x.map((t, i) => (s.v[i] == null ? null : rateAt(file, code, t)));
  const usd = s.x.map((t, i) => (own[i] == null ? null : rateAt(file, 'USD', t)));
  let first = -1;
  let last = -1;
  let top = 0;
  s.x.forEach((_, i) => {
    if (own[i] == null || !usd[i]) return;
    if (first < 0) first = i;
    last = i;
    top = Math.max(top, own[i]! / usd[i]!);
  });
  if (first < 0) return null;
  const x = s.x.slice(first, last + 1);
  const v = x.map((_, j) => (own[first + j] == null || !usd[first + j] ? null : (s.v[first + j]! * own[first + j]!) / usd[first + j]!));
  const prev = s.meta.conv;
  const conv: ConvInfo = {
    from: prev?.from ?? s.meta.unit,
    alt: prev?.alt ?? '',
    kind: prev?.kind ?? 'definition',
    text: prev?.text ?? '',
    estimate: prev?.estimate ?? false,
    sig: prev?.sig ?? SIG_FIXED,
    step: (prev ? prev.step : s.meta.dp != null ? 10 ** -s.meta.dp : 0) * top,
    ccy: { code, first: ymOf(x[0]), last: ymOf(x[x.length - 1]), publishedStart: s.meta.start.slice(0, 7), publishedEnd: s.meta.end.slice(0, 7), file },
  };
  return { ...s, x, v, meta: { ...s.meta, unit: code + s.meta.unit.slice(3), start: conv.ccy!.first, end: conv.ccy!.last, conv } };
}

/** "Apr 2005 to Oct 2026": the months the rates of the file cover. */
export const fxPeriod = (file: Pick<RatesFile, 'start' | 'to'>): string => `${monthLabel(file.start)} to ${monthLabel(file.to)}`;

/** The ECB's name as the lines under a converted chart give it. */
export const FX_CREDIT = 'European Central Bank, euro foreign exchange reference rates';

/** Under the currency choices, once one is chosen. */
export const fxSectionText = (file: Pick<RatesFile, 'start' | 'to'>): string => `${FX_CREDIT}, monthly average, ${fxPeriod(file)}; calculated by the Atlas`;

/** The closing line of the source block while a currency is on: the ECB asks for its name and for the statement that the rates were modified. */
export const fxClosingLine = (file: Pick<RatesFile, 'start' | 'to'>): string =>
  `Exchange rates: ${FX_CREDIT}, monthly average of the daily rates (and, for a currency other than the euro, the quotient of two monthly averages), modified by the Atlas · ${fxPeriod(file)}.`;

/** The rate or rates a figure of a converted series was made with, with their month: `ECB average of Oct 2026, 1 EUR = 176.91 JPY and 1 EUR = 1.1202 USD`. Null where the month has none. */
export function rateNote(c: CcyInfo, t: number): string | null {
  const usd = rateAt(c.file, 'USD', t);
  const own = rateAt(c.file, c.code, t);
  if (usd == null || own == null) return null;
  const five = (n: number) => String(Number(n.toPrecision(5)));
  const eur = `1 EUR = ${five(usd)} USD`;
  return `ECB average of ${monthLabel(ymOf(t))}, ${c.code === c.file.base ? eur : `1 EUR = ${five(own)} ${c.code} and ${eur}`}`;
}

/** The first month a currency has a rate in the file (YYYY-MM), or null when it has none (the base has the whole file). */
export function firstRateMonth(file: RatesFile, code: string): string | null {
  if (code === file.base) return file.start;
  const i = file.ccy[code]?.findIndex((v) => typeof v === 'number') ?? -1;
  if (i < 0) return null;
  const n = Number(file.start.slice(0, 4)) * 12 + Number(file.start.slice(5, 7)) - 1 + i;
  return `${Math.floor(n / 12)}-${String((n % 12) + 1).padStart(2, '0')}`;
}
