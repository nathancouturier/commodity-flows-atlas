/**
 * How a figure is written: the one set of functions the app and the static pages print numbers, shares and figures with.
 * Pure (no import but types), so that a node test loads it as it is: `web/scripts/page-facts.test.mjs`. `lib/format.ts` and
 * `lib/freight.ts` re-export what they used to define, so no importer changes.
 */
import type { Fig, Family, Segment } from '../types';

const nf = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 });
const nf0 = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 });

/** Compact human number: 1234 -> "1,234", 0.456 -> "0.46", 12.34 -> "12.3". */
export function fmt(v: number | null | undefined): string {
  if (v == null || Number.isNaN(v)) return '—';
  const a = Math.abs(v);
  if (a >= 1000) return nf0.format(v);
  if (a >= 10) return nf.format(v);
  if (a >= 1) return v.toFixed(2).replace(/\.?0+$/, '');
  return v.toPrecision(2);
}

/** Two significant digits: a figure the atlas estimated is not printed with more precision than it has. */
export function sig2(v: number): number {
  return Number(v.toPrecision(2));
}

/** A value for display: an estimated one is rounded to two significant digits first ("11 Mt", not "11.056 Mt"). */
export function fmtEst(v: number | null | undefined, est = false): string {
  return fmt(est && v != null && !Number.isNaN(v) ? sig2(v) : v);
}

/**
 * A tonnage of a flow or a lane, the same on every page: a figure wholly estimated by the atlas (`est`) to two significant
 * digits; a group published in kt (under 1 Mt a year) with 0.1 kt, as its lane file holds it, except that a figure that is not
 * zero and would print as 0.0 keeps two significant digits ("0.025"); otherwise `fmt`.
 */
export function fmtFlow(v: number | null | undefined, u: string, est = false): string {
  if (est || v == null || Number.isNaN(v)) return fmtEst(v, est);
  if (u !== 'kt') return fmt(v);
  const tenth = Math.round(v * 10) / 10;
  if (tenth === 0 && v !== 0) {
    const r = sig2(v);
    return r.toFixed(Math.max(0, 1 - Math.floor(Math.log10(Math.abs(r)))));
  }
  return nf1.format(tenth);
}
const nf1 = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });

/**
 * What the atlas did to a published figure or table: `est` (it computed the figure: two significant digits, "Atlas estimate")
 * or `conv` (it only converted a published figure to another unit: printed as the file gives it, three significant digits,
 * "Atlas conversion"). A table of source `atlas` with no `est` is an estimate when its note says "Atlas estimate".
 */
export type AtlasKind = 'est' | 'conv' | null;
export function atlasKind(x: { s: string; est?: boolean; n?: string }): AtlasKind {
  if (x.est) return 'est';
  if (x.s !== 'atlas') return null;
  return /^Atlas estimate/i.test(x.n ?? '') ? 'est' : 'conv';
}

/**
 * The one rounding rule for every share the atlas prints, `p` in percent: one decimal ("7.0%", "10.9%",
 * "36.2%"), "<0.1%" for a positive share below 0.1%, "0%" for a true zero and "100%" at the top.
 */
export function pctText(p: number | null | undefined): string {
  if (p == null || Number.isNaN(p)) return '—';
  if (p === 0) return '0%';
  if (p > 0 && p < 0.1) return '<0.1%';
  if (p >= 99.95 && p <= 100) return '100%';
  return `${p.toFixed(1)}%`;
}

/**
 * Share given as a fraction (0..1). `positive` tells that the quantity behind the share is above zero: a
 * share that the data file rounded down to 0 then prints "<0.1%", not "0%".
 */
export function pct(share: number | null | undefined, positive = false): string {
  if (share == null || Number.isNaN(share)) return '—';
  if (share === 0 && positive) return '<0.1%';
  return pctText(share * 100);
}

export function fig(f: Fig | undefined): string {
  if (!f) return '—';
  // a percentage a source publishes keeps its own precision; only the atlas's own shares follow the one-decimal rule
  if (f.u === '%') return f.s === 'atlas' ? pctText(f.v) : `${fmt(f.v)}%`;
  return `${f.est ? fmtEst(f.v, true) : fmt(f.v)} ${f.u}`;
}

export const FAMILY_LABEL: Record<Family, string> = {
  energy: 'Energy',
  metals: 'Metals & minerals',
  softs: 'Softs & agriculture',
  freight: 'Freight',
};

export const SEGMENT_LABEL: Record<Segment, string> = {
  dry: 'Dry bulk',
  tanker: 'Tankers',
  gas: 'Gas carriers',
  container: 'Container',
};

/** Human labels for chokepoint share keys that are not commodity ids. */
export const SHARE_LABEL: Record<string, string> = {
  'petroleum-liquids': 'All oil (crude + products)',
};
