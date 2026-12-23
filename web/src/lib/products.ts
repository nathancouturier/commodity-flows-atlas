/**
 * Products by country of the Refined products page (data/commodities/products/<id>.json): which pages ask for the file, the clean share
 * of a row, and the words of the table. Pure (no import but types), so that a node test loads it as it is
 * (`web/scripts/product-table.test.mjs`).
 *
 * "Clean" and "dirty" are the atlas's grouping of the products, not a source's: the file says so ("Atlas grouping").
 */
import type { DemandBlock, ProductDef } from '../types';

/** The commodity pages that have a products file: no other page asks for it. */
export const PRODUCT_PAGES = new Set(['refined-products']);

/** The clean group, as in the products file (naphtha is in neither group, and the demand table has no column for it: EIA's file has no series for it). */
export const CLEAN = ['gasoline', 'jet', 'gasoil'];
/** The dirty product. */
const DIRTY = 'fueloil';

/** What a product with no series for a country is called, never a zero. */
export const NO_FIGURE = 'no figure';

/**
 * The clean share of a row, in per cent (0 to 100): (gasoline + jet fuel and kerosene + gas oil and diesel) divided by those and fuel oil.
 * Naphtha, LPG and other products are in neither group. A share needs its four terms: `null` when one is missing or the denominator is zero.
 */
export function cleanShare(v: Record<string, number | null | undefined>): number | null {
  const terms = [...CLEAN, DIRTY].map((k) => v[k]);
  if (terms.some((x) => x == null || !Number.isFinite(x))) return null;
  const clean = CLEAN.reduce((s, k) => s + (v[k] as number), 0);
  const all = clean + (v[DIRTY] as number);
  return all > 0 ? (clean / all) * 100 : null;
}

/** "no figure" for a missing figure, the figure as the page prints figures otherwise (`fmt` of lib/format, passed in so that this module imports nothing). */
export function figureText(v: number | null | undefined, fmt: (n: number) => string): string {
  return v == null ? NO_FIGURE : fmt(v);
}

/** A share as printed: one decimal and a per cent sign, "no figure" for a row that has none. */
export function shareText(p: number | null): string {
  return p == null ? NO_FIGURE : `${p.toFixed(1)}%`;
}

/** The title of the share column and of each share cell; the head's accessible name is the same text. */
export const CLEAN_TITLE =
  'Clean products (gasoline, jet fuel and kerosene, gas oil and diesel) as a share of those and fuel oil. Atlas grouping: naphtha, LPG and other products are not counted';

/** The title of the "Jet fuel and kerosene" column: EIA gives two series. */
export const JET_TITLE = "EIA's two series added; a country that reports one only shows that one";

/** The short head of each column (the full name of the product is its title). */
export const COL_HEAD: Record<string, string> = { gasoline: 'Gasol.', jet: 'Jet/kero', gasoil: 'Diesel', fueloil: 'Fuel oil', lpg: 'LPG', other: 'Other', total: 'Total' };

/** The full name of a column: the product's, or "Total oil demand, all liquids". */
export function colName(k: string, products: ProductDef[]): string {
  return k === 'total' ? 'Total oil demand, all liquids' : (products.find((p) => p.k === k)?.name ?? k);
}

/** The title of the Total cell: every figure of the row, so that a column hidden on a narrow screen is still read. */
export function totalTitle(v: Record<string, number | null | undefined>, cols: string[], products: ProductDef[], u: string, fmt: (n: number) => string): string {
  return cols.map((k) => `${colName(k, products)} ${figureText(v[k], fmt)}`).join('; ') + ` ${u}`;
}

const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];

/** The number of EIA series of the block's product columns (the total's own series is not one of them). */
const seriesCount = (b: DemandBlock) => new Set(Object.entries(b.series).filter(([k]) => k !== 'total').flatMap(([, ks]) => ks)).size;

const word = (n: number) => WORDS[n] ?? `${n}`;

/** A product's name inside a sentence: its first letter lower-cased, an abbreviation ("LPG") keeps its capitals. */
const inSentence = (name: string) => (/^[A-Z]{2}/.test(name) ? name : name.charAt(0).toLowerCase() + name.slice(1));

/** " (two of them are added in the column ...)" for the columns that add several series, "" when none does. */
function addedColumns(b: DemandBlock, products: ProductDef[]): string {
  const parts = b.cols
    .filter((k) => k !== 'total' && (b.series[k]?.length ?? 0) > 1)
    .map((k, i) => `${word(b.series[k].length)}${i ? '' : ' of them are added'} in the column ${inSentence(colName(k, products))}`);
  if (!parts.length) return '';
  const last = parts.pop()!;
  return ` (${parts.length ? `${parts.join(', ')} and ${last}` : last})`;
}

/**
 * The sentence under the table, built from the block: how many EIA series the product columns are built from and which column adds several (the
 * series of the columns add up to the total of each row), and what the "Clean" column is a share of (its base, which a title cannot give on a
 * phone). What EIA does not say about "other" is the block's note.
 */
export function slateLine(b: DemandBlock, products: ProductDef[]): string {
  const n = b.cols.filter((k) => k !== 'total').length;
  return `The ${word(n)} products of the table are built from ${word(seriesCount(b))} EIA series${addedColumns(b, products)} and add up to total oil demand, all liquids. Clean is gasoline, jet fuel and kerosene, and gas oil and diesel as a share of those and fuel oil; LPG, other products and naphtha (EIA has no series for it) are not in it (Atlas grouping).`;
}

/** The line shown on a narrow screen only, where the LPG and Other columns are hidden. */
export const NARROW_LINE = 'LPG and other products are in the total and in the CSV file.';

/** The title of the CSV button: what the file holds (the products of the block's columns and the total of each row), not "every figure" (the clean share is the atlas's own ratio). */
export function csvTitle(b: DemandBlock): string {
  const n = b.cols.filter((k) => k !== 'total').length;
  return `The ${WORDS[n] ?? n} product figures and the total of each row, with source and licence, as a CSV file`;
}
