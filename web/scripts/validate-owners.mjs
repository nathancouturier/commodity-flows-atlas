/**
 * The owners. A company list (commodities/companies.json) and a site list (infrastructure/*.geojson) may not name
 * different owners for the same mine, smelter, refinery or field:
 *  - an entry of the company lists names a site when its text (`detail`, and `what` and `n` of its figure) holds a name of
 *    a site of the same commodity: the name of the site, a name in its brackets, or the company that runs it where the
 *    operator field gives the owners of that company in brackets ("Elk Valley Resources (Glencore 77%, ...)"). A name
 *    followed by "region" or "district" is a place, not the site;
 *  - the operator field of the site must then name the company (the matcher of the company lists,
 *    src/lib/companyAssets.ts: a former owner does not count) or the parent of the entry; where several sites bear the
 *    name, one of them must;
 *  - an entry that says the site is a former one ("its former subsidiary Somaïr") must not be in the operator field;
 *  - a share that the entry gives for the site ("44% interest in Collahuasi") is one of the shares of the operator field;
 *    100% is a basis ("Escondida 1,261 kt at 100%"), not a share.
 * Called by validate-data.mjs; `node validate-owners.mjs [data folder]` runs it alone. Where the matcher cannot be loaded (a copy of
 * the scripts without web/src), the check says that it is skipped and the other checks run.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

let operatorMatcher = null;
let missing = '';
try {
  ({ operatorMatcher } = await import('../src/lib/companyAssets.ts'));
} catch (e) {
  missing = e.code ?? e.message;
}

/** The site lists compared, and the words that are no part of a site's name. */
export const SITE_FILES = ['mines', 'smelters', 'refineries', 'fields'];
const KIND = /\b(rare[- ]earths?|mines?|smelters?|refiner(?:y|ies)|oil ?field|gas ?field|fields?|complex|plants?|project|deposit|brines|bauxite|copper|coal|iron ore|gold|zinc|lead|nickel|tin|uranium|potash|phosphate|apatite|aluminium|alumina|steel|crude|oil|gas)\b/gi;
const LEGAL = /[\s,]+(s\.a\.b\.?|s\.a\.s\.?|s\.a\.a\.?|s\.a\.|s\.r\.l\.|sa|plc|ltd\.?|limited|llc|llp|lp|inc\.?|corp\.?|corporation|co\.|company|pjsc|jsc|tbk|n\.v\.|nv|ag|ab|asa|gmbh|b\.v\.|b\.s\.c\.|\(pty\)|pty\.?)$/i;
/** A name that a place, a company or a common word shares with a site: no site is known by it alone. */
const COMMON = new Set(['north', 'south', 'east', 'west', 'main', 'group']);
const PLACE_AFTER = /^[\s-]*(region|district|province|area|basin|county|state|prefecture)\b/i;
const FORMER = /(^|[^\p{L}])(former|formerly|previously|until|lost|sold|nationalised|divested)(?=$|[^\p{L}])/iu;
/** Before a name: the company's own former name ("formerly Adaro Energy"), not a site. */
const OWN_NAME = /(^|[^\p{L}])(formerly|previously|known as|named|renamed)\s+$/iu;

const norm = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").toLowerCase();
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/** The names a text may use for a site: its name, the names in its brackets that are not the operator's, and the company that runs it when the operator field gives that company's owners. */
export function siteNames(p, countries = new Set()) {
  const op = norm(p.operator ?? '');
  const out = new Set();
  const add = (s, own) => {
    const t = s.replace(KIND, ' ').replace(/\s+/g, ' ').replace(/^[\s,/-]+|[\s,/-]+$/g, '');
    const n = norm(t);
    if (n.length < 4 || COMMON.has(n) || countries.has(n) || (own && op.includes(n))) return;
    out.add(n);
  };
  const base = p.name.replace(/\([^)]*\)/g, ' ');
  for (const part of base.split(/\s*\/\s*/)) add(part, false);
  for (const m of p.name.matchAll(/\(([^)]*)\)/g)) for (const part of m[1].split(/\s*[/,;]\s*/)) add(part, true);
  const run = /^([^(;,/]+?)\s*\([^)]*\p{L}{3}[^)]*\d%/u.exec(p.operator ?? '');
  if (run) {
    let s = run[1].trim();
    while (LEGAL.test(s)) s = s.replace(LEGAL, '');
    // two words at least: a single word ("Aster") may be another thing in a text
    if (/\s/.test(s)) out.add(norm(s));
  }
  return [...out];
}

/** Where a text names a site: each place, with the clause it stands in. */
function mentions(text, name) {
  const found = [];
  const re = new RegExp(`(^|[^\\p{L}\\p{N}])${esc(name)}(?=$|[^\\p{L}\\p{N}])`, 'gu');
  for (const m of text.matchAll(re)) {
    const at = m.index + m[1].length;
    const end = at + name.length;
    if (PLACE_AFTER.test(text.slice(end)) || OWN_NAME.test(text.slice(0, at))) continue;
    const from = Math.max(text.lastIndexOf(';', at), text.lastIndexOf('. ', at)) + 1;
    const stops = [text.indexOf(';', end), text.indexOf('. ', end)].filter((x) => x >= 0);
    const to = stops.length ? Math.min(...stops) : text.length;
    found.push({ before: text.slice(from, at), after: text.slice(end, to), clause: text.slice(from, to) });
  }
  return found;
}

/** The shares an entry gives for the site itself: "44% interest in Collahuasi", "Greenbushes at 49%". */
function sharesOf({ before, after }) {
  const out = [];
  const b = /(\d+(?:\.\d+)?)%[^.,:%()]{0,60}$/.exec(before);
  if (b) out.push(Number(b[1]));
  const a = /^[\s(,]*(?:at\s+)?(\d+(?:\.\d+)?)%/.exec(after);
  if (a) out.push(Number(a[1]));
  return out.filter((v) => v !== 100);
}

const percents = (s) => [...s.matchAll(/(\d+(?:\.\d+)?)%/g)].map((m) => Number(m[1]));

/**
 * The conflicts between the company lists and the site lists.
 * @param companies commodities/companies.json: commodity -> group -> entries
 * @param sites the properties of the features of the site lists
 * @param opts { names: other company names (the shipping companies), countries: country names }
 * @returns {{ problems: string[], compared: number }}
 */
export function ownerConflicts(companies, sites, opts = {}) {
  const countries = new Set([...(opts.countries ?? [])].map(norm));
  const entries = [];
  for (const [k, groups] of Object.entries(companies)) for (const [g, list] of Object.entries(groups ?? {})) for (const c of list ?? []) entries.push({ k, g, c });
  const all = [...new Set([...entries.map((e) => e.c.name), ...(opts.names ?? [])])];
  const known = sites.filter((p) => p.operator).map((p) => ({ p, names: siteNames(p, countries) }));
  const problems = [];
  let compared = 0;
  for (const { k, g, c } of entries) {
    const text = norm([c.detail, c.fig?.what, c.fig?.n].filter(Boolean).join('; '));
    if (!text) continue;
    const names = operatorMatcher(c.name, all);
    const parent = c.parent ? operatorMatcher(c.parent.replace(/\s*\([^)]*%[^)]*\)/g, ''), all) : () => false;
    // the sites the text names, by the name used: several sites may bear one name
    const byName = new Map();
    for (const s of known) {
      if (!s.p.k?.includes(k)) continue;
      for (const n of s.names) for (const m of mentions(text, n)) byName.set(n, [...(byName.get(n) ?? []), { p: s.p, m }]);
    }
    const told = new Set();
    for (const [n, hits] of byName) {
      compared++;
      const at = `companies ${k}/${g} "${c.name}"`;
      const ok = hits.filter((h) => names(h.p.operator) || parent(h.p.operator));
      const former = hits.every((h) => FORMER.test(h.m.clause));
      if (former) {
        for (const h of ok) problems.push(`${at} calls ${h.p.name} a former site, and the operator field of ${h.p.type}:${h.p.id} names the company ("${h.p.operator}")`);
        continue;
      }
      if (!ok.length) {
        const s = hits[0].p;
        // one line per site, whatever the number of its names in the text ("JV Inkai", "Inkai")
        if (told.has(s)) continue;
        told.add(s);
        problems.push(`${at} names ${s.name} ("${n}"), and the operator field of ${s.type}:${s.id} does not name the company ("${s.operator}")`);
        continue;
      }
      for (const h of ok) {
        const given = percents(h.p.operator);
        if (!given.length) continue;
        for (const v of sharesOf(h.m)) if (!given.includes(v)) problems.push(`${at} gives ${v}% for ${h.p.name}, and the operator field of ${h.p.type}:${h.p.id} gives no such share ("${h.p.operator}")`);
      }
    }
  }
  return { problems: [...new Set(problems)], compared };
}

/** Reads the lists of a data folder and reports each conflict as an error. Returns the number of names compared. */
export function validateOwners(root, errors) {
  if (!operatorMatcher) {
    console.warn(`owners: the matcher of the company lists is not available (${missing}), the check of the owners is skipped`);
    return 0;
  }
  const read = (rel) => {
    try {
      return JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
    } catch {
      return null;
    }
  };
  const companies = read('commodities/companies.json');
  if (!companies) return 0;
  const sites = SITE_FILES.flatMap((f) => read(`infrastructure/${f}.geojson`)?.features?.map((x) => x.properties) ?? []);
  const names = Object.values(read('freight/shipping-companies.json') ?? {}).flatMap((l) => (l ?? []).map((c) => c.name));
  const countries = (read('countries/index.json') ?? []).map((c) => c.name ?? c.n).filter(Boolean);
  const { problems, compared } = ownerConflicts(companies, sites, { names, countries });
  errors.push(...problems);
  return compared;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const root = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '../../data'));
  const errors = [];
  const compared = validateOwners(root, errors);
  for (const e of errors) console.error(`ERROR ${e}`);
  console.log(`owners: ${compared} names of a site in a company list compared with the site lists, ${errors.length} conflict(s)`);
  process.exit(errors.length ? 1 : 0);
}
