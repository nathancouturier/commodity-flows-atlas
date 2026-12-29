/**
 * Whether the registry's licence text of a source (data/sources.json, field `licence`) states a permission to reuse its
 * data, which is what a CSV download needs: a table or series is offered as a file only when every source of its rows
 * has one. The decision is made from the text alone, with one list of patterns; the terms of a third party are never
 * guessed, so a licence that says "terms to be confirmed" (or that no licence is stated, or that the terms were not read,
 * or that the data are proprietary) is not a permission, whatever else the text says.
 *
 * No import: scripts/licence.test.mjs runs this file as it is, against every source of the registry.
 */

/** A licence text that is no permission, even when it also names one ("CC BY 4.0 ... (terms to be confirmed)"). */
const NO_PERMISSION: RegExp[] = [
  /terms to be confirmed/i,
  /terms not read/i,
  /\bnot read\b/i,
  /no licen[cs]e (is )?stated/i,
  /states no reuse terms/i,
  /\bproprietary\b/i,
  /^copyright\b/i,
];

/** The licences that state a permission, with the short name each gives the licence column. */
const PERMISSION: { re: RegExp; short: (m: RegExpMatchArray) => string }[] = [
  { re: /public domain/i, short: () => 'Public domain' },
  { re: /\bCC0\b(?: 1\.0)?/, short: (m) => m[0] },
  { re: /\bCC BY(?:-SA|-NC|-ND)* \d(?:\.\d)?/, short: (m) => m[0] },
  { re: /\bEtalab Open Licen[cs]e \d(?:\.\d)?|\bEtalab\b/, short: (m) => m[0] },
  { re: /\bODbL(?: \d(?:\.\d)?)?/, short: (m) => m[0] },
  // the IMF's special terms for statistical data: reuse with attribution and the transformation stated, commercial reuse by permission
  { re: /IMF terms of use for statistical data/i, short: () => 'IMF terms of use for statistical data' },
  // the terms of two Federal Reserve Banks, quoted in the registry: reproduction with credit (Dallas: not for private gain)
  { re: /Dallas Fed Terms of Use/, short: () => 'Dallas Fed terms of use' },
  { re: /New York Fed Terms of Use/, short: () => 'New York Fed terms of use' },
  // the European Central Bank's copyright sentence: free use of the information obtained directly from its website, the ECB cited as the source and any modification stated
  { re: /may make free use of the information obtained directly from it/, short: () => 'ECB free use, source cited' },
  // the Census Bureau's Public-Use Statement: an estimate of one's own made from its data, citing the Census Bureau as the source of the original
  // data. It covers an estimate made from the data and nothing more: the atlas publishes no row of the Census file (scripts/licence.test.mjs checks it)
  { re: /U\.S\. Census Bureau Public-Use Statement/, short: () => 'U.S. Census Bureau Public-Use Statement' },
  // Eurostat's copyright notice for its port statistics: reuse with the source acknowledged, the changes stated and a disclaimer (the Comext entry, whose tables by
  // partner the notice does not settle as a whole, has other words and is no permission)
  { re: /Eurostat's copyright notice authorises the reuse of these port statistics/, short: () => 'Eurostat reuse, source acknowledged' },
];

/** True when the licence text states a permission to reuse the data. */
export function licenceAllows(text: string | null | undefined): boolean {
  const t = (text ?? '').trim();
  if (!t) return false;
  if (NO_PERMISSION.some((re) => re.test(t))) return false;
  return PERMISSION.some((p) => p.re.test(t));
}

/** The words of a publisher that refuses the reproduction of its content, as the registry quotes them. */
const REFUSAL = /\bprohibited without prior consent\b|\bno part of this (?:publication|site) may be reproduced\b|\bmay not be reproduced\b/i;

/** True when the licence text quotes a refusal and leaves nothing to confirm: the terms are known (GIIGNL's annual report), so a page does not say that they are "not confirmed". */
export function licenceForbids(text: string | null | undefined): boolean {
  const t = text ?? '';
  return REFUSAL.test(t) && !/terms to be confirmed/i.test(t) && !licenceAllows(t);
}

/** The licence's short name ("Public domain", "CC BY 4.0"), or the first words of the text when it names none. */
export function licenceShort(text: string | null | undefined): string {
  const t = (text ?? '').trim();
  // a text that is no permission is never shortened to the name of one it quotes ("public domain" in a sentence of the publisher's)
  for (const p of NO_PERMISSION.some((re) => re.test(t)) ? [] : PERMISSION) {
    const m = t.match(p.re);
    if (m) return p.short(m);
  }
  return t.length > 60 ? `${t.slice(0, 57).replace(/\s+\S*$/, '')}…` : t;
}
