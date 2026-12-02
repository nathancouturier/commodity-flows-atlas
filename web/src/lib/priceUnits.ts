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

/** What the chip of a converted series says about it (a statement). */
export const convTitle = (c: Pick<ConvInfo, 'estimate' | 'from'>): string =>
  c.estimate ? `Atlas conversion, assumption: converted from ${c.from}` : `Converted from ${c.from} by the Atlas`;
