/**
 * The words that say what a price is. A quote (a daily spot price, a monthly or annual average of quotes) is a price; a unit value (a customs
 * or survey value divided by a quantity) is not a quote, and an index with a base is not a price in dollars. The series entry says which it is
 * (`kind`, set by the builder from what the source says: data/prices/index.json); this module gives each case its words, once, for the key
 * figure of a commodity page and for the readouts of the price drawer.
 *
 * Pure, with no import, so that a node test can load it as it loads priceFormat.ts. To add a case: give it a value of `kind`, one line in each
 * of the four tables below and, when its words must not repeat what the series' name already says, its phrase in NATURE.
 */

export type PriceKind = 'unit-value' | 'index';

/** What the words are read from: the series' id, frequency and unit, and its `kind` when the builder gave it one. */
export interface PriceWordsSeries {
  id: string;
  freq: 'D' | 'M' | 'A' | string;
  unit: string;
  kind?: PriceKind;
}

export interface PriceWordsOptions {
  /** the series' name: the nature words are not said twice when it already says them */
  name?: string;
  /** the publisher stopped the series (barley, sorghum): its last value is not a current one */
  closed?: boolean;
}

export interface PriceWords {
  /** an annual value in the drawer (lookup row, readout) and in the key figure's tooltip: "annual average" */
  annual: string;
  /** a monthly value in the drawer: "monthly average" */
  monthly: string;
  /** how the key figure's label begins, before the year of an annual one: "Latest price", "Annual value" */
  lead: string;
  /** the key figure's source line, after "<source> · <period> · ": "monthly average", "unit value, not a market price" */
  source: string;
  /** the period word of the key figure's tooltip, before the year of an annual one: "daily spot", "annual unit value" */
  tip: string;
}

/** The nature of a series that is not a quote: the phrase its name may already hold, and what the source line says besides. */
const NATURE: Record<PriceKind, { phrase: RegExp; full: string; rest: string }> = {
  'unit-value': { phrase: /unit value/i, full: 'unit value, not a market price', rest: 'not a market price' },
  index: { phrase: /price index/i, full: 'price index, not a price in dollars', rest: 'not a price in dollars' },
};
/** An annual value of a series, in the drawer and the tooltip. */
const ANNUAL: Record<PriceKind, string> = { 'unit-value': 'annual unit value', index: 'annual value' };
/** A monthly value of a series, in the drawer. */
const MONTHLY: Record<PriceKind, string> = { 'unit-value': 'monthly unit value', index: 'monthly value' };
/** How the key figure's label begins for a value that is not a price (an annual one is followed by its year). */
const LEAD: Record<PriceKind, { annual: string; current: string; closed: string }> = {
  'unit-value': { annual: 'Annual value', current: 'Latest value', closed: 'Last value' },
  index: { annual: 'Annual value', current: 'Latest value', closed: 'Last value' },
};

/** Only the iron ore row of the World Bank Description sheet says that its early prices are "annual contract prices". */
const ANNUAL_CONTRACT = 'iron-ore-contract-a';
/** An index or a deviation with no `kind` is a value of the month, not an average of daily prices. */
const monthlyValue = (unit: string): boolean => unit.startsWith('index') || /deviation/i.test(unit);

export function priceWords(m: PriceWordsSeries, opts: PriceWordsOptions = {}): PriceWords {
  const k = m.kind;
  const closed = !!opts.closed;
  if (k) {
    const n = NATURE[k];
    return {
      annual: ANNUAL[k],
      monthly: MONTHLY[k],
      lead: m.freq === 'A' ? LEAD[k].annual : closed ? LEAD[k].closed : LEAD[k].current,
      source: opts.name && n.phrase.test(opts.name) ? n.rest : n.full,
      tip: m.freq === 'D' ? 'daily value' : m.freq === 'A' ? ANNUAL[k] : MONTHLY[k],
    };
  }
  const annual = m.id === ANNUAL_CONTRACT ? 'annual contract price' : 'annual average';
  return {
    annual,
    monthly: monthlyValue(m.unit) ? 'monthly value' : 'monthly average',
    lead: m.freq === 'A' ? 'Annual average' : closed ? 'Last price' : 'Latest price',
    source: m.freq === 'D' ? 'daily spot' : m.freq === 'A' ? 'calendar-year average' : 'monthly average',
    tip: m.freq === 'D' ? 'daily spot' : m.freq === 'A' ? annual : 'monthly average',
  };
}
