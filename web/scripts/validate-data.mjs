/**
 * Validates every JSON file under /data before the site is built:
 *  - each file parses,
 *  - every `s` (source id) referenced anywhere exists in data/sources.json,
 *  - every sourced figure object ({v, s}) also carries a year `y`: a number (its range is checked below) or a text that holds a
 *    four-digit year or a quarter, half or fiscal year (`2Q26`, `1H25`, `FY25`, `28 days to 2026-11-22`); `y: null`, `undated`
 *    and `n/a` are refused,
 *  - every figure of the atlas ({v, s: "atlas"}) carries a note `n` or a `basis` that says how it was made or what it counts,
 *  - a registry entry's `released`, `pageUpdated` and `published` are real ISO days (YYYY-MM-DD), and its `version` a text; its `cite` (the citation its publisher's terms ask for), when it has one, a text that says something,
 *  - every chokepoint with a PortWatch counter has a complete weekly series file, and chokepoint-lanes.json only
 *    names chokepoints that exist,
 *  - the weekly port traffic files (freight/port-traffic, rules in scripts/port-traffic-rules.mjs): each file follows its
 *    shape, every PortWatch id of the port assets has a file, an entry of `none` (no rows at the last check) or, while the
 *    first load is made in sittings, an entry of `pending` in index.json, and nothing else is in the folder,
 *  - the price files agree with prices/index.json: ordered dates, range, frequency, source id, breaks and estimate
 *    ranges inside the series, real-price pairs, board statistics equal to the last observation, `dp` (when present) equal to
 *    the decimals of the file, `at` (when present) a short list of places that the assets' price lists give, no orphan file,
 *  - price-tools/units.json (when it exists): every group names series that are in the price index, not hidden and in the unit
 *    the group converts from; `k` positive and finite; alternative ids unique in a group; every factor named is there with its
 *    page and the day it was read,
 *  - price-tools/fx-monthly.json (when it exists): source `ecb-fx`, base EUR, first month 1999-01; the six arrays have one entry for each
 *    month from `start` to `to`, positive numbers or `null`, the US dollar without a `null`, `asof` in a later month than `to`,
 *  - the commodity tables list every country once, largest first, within the world total, a reserves or capacity table has at least one row and a
 *    world total above 0, and the series by year of data/commodities/history have one entry per year and end on the table of the page (3.9 MB
 *    budget for them all),
 *  - the products files of data/commodities/products: the demand block is there, with at least 10 rows, its note, its series for every column and
 *    a world total above 0; a row has a total and its products add up to it within 0.5%, no figure is negative, rows are listed once each,
 *    largest total first, and the world is the source's own figure, not the sum of the rows,
 *  - every country of the index has a profile file (data/countries/profiles/<ISO3>.json), and no other file is there,
 *    with data or with the words for a territory that has none; shares, ranks, series by year (their years in the one
 *    shared file countries/years.json), partners, passages and the basket are within their bounds; a country file stays
 *    under 400 kB,
 *  - the lane and pairs files are consistent with each other and with the chokepoints (scripts/validate-freight.mjs),
 *  - the port index of the search field is consistent with the pairs and lane files (scripts/validate-ports.mjs),
 *  - the coverage file has its shape (scripts/validate-coverage.mjs: one row per page, known states, reasons that exist),
 *  - the files the place names of the map read: geo/seas.json and the country index (scripts/validate-labels.mjs),
 *  - the infrastructure files follow their schema (scripts/validate-infra.mjs; every finding is an error, a file in the
 *    old shape gives warnings only with INFRA_OLD_SHAPE=1),
 *  - ranges in every file: coordinates of GeoJSON geometries and of `lat`/`lon` pairs on the globe (a swapped pair is
 *    caught; a line may run past 180 degrees of longitude where it crosses the antimeridian), shares (`share`, `estShare`, `shareDest`) between 0 and 1, the year `y` of a figure between 1950 and two
 *    years from now (prices excepted: their `y` is not a year), and every three-letter country code `c` in
 *    countries/index.json or places.json.
 * The comparison with the previous commit (a table that lost rows, a price that jumped) is scripts/guard-data.mjs.
 * Exits non-zero on failure so a broken data commit never reaches the live site.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { validateFreight } from './validate-freight.mjs';
import { validatePorts } from './validate-ports.mjs';
import { validateInfra, validateWpi, summariseWarnings } from './validate-infra.mjs';
import { validateOwners } from './validate-owners.mjs';
import { validateCoverage } from './validate-coverage.mjs';
import { validateLabels } from './validate-labels.mjs';
import { portTrafficProblems, portTrafficIndexProblems } from './port-traffic-rules.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../data');
const sources = new Set(JSON.parse(fs.readFileSync(path.join(root, 'sources.json'), 'utf8')).map((s) => s.id));
const errors = [];
let files = 0;

const filled = (x) => typeof x === 'string' && x.trim() !== '';
const QUARTER_HALF_FISCAL = /\b[1-4]Q\d\d\b|\b[12]H\d\d\b|\bFY\d\d/;

/** What is wrong with the year `y` of a figure, or null. A number is checked for its range with the other ranges; a text must say a
 * year (`2024`, `2024/25`, `28 days to 2026-11-22`) or a quarter, a half or a fiscal year (`2Q26`, `1H25`, `FY25`). */
function yearProblem(y) {
  if (typeof y === 'number') return null;
  if (typeof y !== 'string') return `a year that is ${y === null ? 'null' : typeof y}`;
  if (/(?<!\d)\d{4}(?!\d)/.test(y) || QUARTER_HALF_FISCAL.test(y)) return null;
  return `a year that names no year: "${y}"`;
}

const isoDay = (s) => {
  if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
  const d = new Date(`${s}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === s; // 2026-02-30 and 2026-13-01 are not days
};

/** The registry: the dates an entry carries for its own source (the release of an edition, the day a page says it was updated, the day a
 * document was published) are real ISO days, and a version is a text. The routing network's own entry is checked again, more closely,
 * by scripts/validate-freight.mjs. */
function checkRegistry() {
  const reg = JSON.parse(fs.readFileSync(path.join(root, 'sources.json'), 'utf8'));
  for (const e of reg) {
    for (const k of ['released', 'pageUpdated', 'published']) {
      if (k in e && !isoDay(e[k])) errors.push(`sources.json: ${e.id} has ${k} ${JSON.stringify(e[k])}, which is not an ISO day (YYYY-MM-DD)`);
    }
    if ('version' in e && !filled(e.version)) errors.push(`sources.json: ${e.id} has a version that is not a text: ${JSON.stringify(e.version)}`);
    if ('cite' in e && !filled(e.cite)) errors.push(`sources.json: ${e.id} has a cite that is not a text: ${JSON.stringify(e.cite)}`);
  }
}

function walk(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p);
    else if (e.name.endsWith('.json') || e.name.endsWith('.geojson')) check(p);
  }
}

function check(file) {
  files++;
  let doc;
  try {
    doc = JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (e) {
    errors.push(`${file}: invalid JSON (${e.message})`);
    return;
  }
  if (file.endsWith('sources.json') || file.includes(`${path.sep}geo${path.sep}`)) return;
  const visit = (o, trail) => {
    if (Array.isArray(o)) return o.forEach((x, i) => visit(x, `${trail}[${i}]`));
    if (!o || typeof o !== 'object') return;
    if (typeof o.s === 'string') {
      if (!sources.has(o.s)) errors.push(`${file}: unknown source "${o.s}" at ${trail}`);
      if ('v' in o) {
        if (o.y === undefined) errors.push(`${file}: figure without year at ${trail}`);
        else if (yearProblem(o.y)) errors.push(`${file}: figure with ${yearProblem(o.y)} at ${trail}`);
        if (o.s === 'atlas' && !filled(o.n) && !filled(o.basis)) errors.push(`${file}: figure of the atlas without a note (n) or a basis at ${trail}`);
      }
    }
    for (const [k, v] of Object.entries(o)) visit(v, `${trail}.${k}`);
  };
  visit(doc, '$');
}

/** The yearly volumes of a weekly file (annual.vol: Mt by vessel type for each full year, the sums of the daily values that
 * pipeline/freight/build_portwatch.py writes with annual.mt, which is their total to 0.1). The checks, the estimates and the passage
 * page all read them. The four types add up to PortWatch's own total within a rounding of its tonnes (0.0008 Mt at most in the files of
 * 22 November 2026): a mixed-up list is far outside 0.5% of the total. */
function checkAnnualVolumes(id, a) {
  const at = `freight/portwatch/${id}.json: annual`;
  const types = ['tanker', 'dry', 'container', 'other', 'total'];
  const n = a.years.length;
  if (!a.vol || types.some((k) => !Array.isArray(a.vol[k]) || a.vol[k].length !== n || a.vol[k].some((x) => !Number.isFinite(x) || x < 0))) {
    errors.push(`${at}.vol missing, or a list that is not one number for each of the ${n} years`);
    return;
  }
  if (!Array.isArray(a.mt) || a.mt.length !== n) {
    errors.push(`${at}.mt is not one number for each of the ${n} years`);
    return;
  }
  a.years.forEach((y, i) => {
    const total = a.vol.total[i];
    if (Math.abs(total - a.mt[i]) > 0.05 + 1e-6) errors.push(`${at}.vol.total (${total}) and annual.mt (${a.mt[i]}) differ in ${y}`);
    const sum = types.slice(0, 4).reduce((t, k) => t + a.vol[k][i], 0);
    if (Math.abs(sum - total) > 0.005 * total + 0.01) errors.push(`${at}.vol of ${y}: the four vessel types add up to ${sum.toFixed(3)} Mt, not ${total}`);
  });
}

/** PortWatch series and the lane table of the chokepoint pages: a weekly job that built too few series, or a
 * build that lost chokepoint-lanes.json, must not pass. */
function checkChokepoints() {
  const read = (rel) => {
    try {
      return JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
    } catch {
      errors.push(`${rel}: missing or unreadable`);
      return null;
    }
  };
  const chk = read('freight/chokepoints.json');
  if (!Array.isArray(chk)) return;
  for (const c of chk) {
    if (!c.portwatch) continue;
    if (!c.traffic || !String(c.traffic.y).startsWith('28 days')) errors.push(`freight/chokepoints.json: ${c.id} has a PortWatch counter but no "28 days" traffic figure`);
    const doc = read(`freight/portwatch/${c.id}.json`);
    if (!doc) continue;
    const blocks = { 'counts': doc, 'vol': doc.vol };
    for (const [name, b] of Object.entries(blocks)) {
      const lens = ['tanker', 'dry', 'container', 'other', 'total'].map((k) => (Array.isArray(b?.[k]) ? b[k].length : -1));
      if (lens.some((n) => n <= 0 || n !== lens[0])) errors.push(`freight/portwatch/${c.id}.json: ${name} series missing or of unequal length (${lens.join(', ')})`);
    }
    if (!doc.annual || !Array.isArray(doc.annual.years)) errors.push(`freight/portwatch/${c.id}.json: no annual block`);
    else checkAnnualVolumes(c.id, doc.annual);
  }
  const lanes = read('freight/chokepoint-lanes.json');
  if (lanes) {
    const known = new Set(chk.map((c) => c.id));
    for (const id of Object.keys(lanes.chokepoints ?? {})) if (!known.has(id)) errors.push(`freight/chokepoint-lanes.json: unknown chokepoint "${id}"`);
  }
}

/** Weekly port traffic: one file per PortWatch port of the port assets, index.json for the ports with no file. A weekly
 * run or a sitting of the first load that wrote a bad file, or lost one, or left a `.tmp` behind, must not pass. */
function checkPortTraffic() {
  let geo;
  try {
    geo = JSON.parse(fs.readFileSync(path.join(root, 'infrastructure', 'ports.geojson'), 'utf8'));
  } catch {
    return; // reported by check() and by the infrastructure rules
  }
  const ids = [...new Set((geo.features ?? []).map((f) => f.properties?.portwatch).filter((i) => typeof i === 'string'))].sort();
  const dir = path.join(root, 'freight', 'port-traffic');
  if (!fs.existsSync(dir)) {
    if (ids.length) errors.push(`freight/port-traffic: missing, and ${ids.length} port assets carry a PortWatch id`);
    return;
  }
  const files = [];
  for (const name of fs.readdirSync(dir).sort()) {
    const m = /^(.+)\.json$/.exec(name);
    if (!m || (m[1] !== 'index' && !/^(port|fso)\d+$/.test(m[1]))) errors.push(`freight/port-traffic/${name}: not a port file or index.json`);
    else if (m[1] !== 'index') files.push(m[1]);
  }
  const read = (name) => {
    try {
      return JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8'));
    } catch {
      return undefined; // an unreadable file is reported by check()
    }
  };
  for (const id of files) {
    const doc = read(`${id}.json`);
    if (doc !== undefined) for (const p of portTrafficProblems(doc, { id, sources })) errors.push(`freight/port-traffic/${id}.json: ${p}`);
  }
  if (!fs.existsSync(path.join(dir, 'index.json'))) {
    errors.push('freight/port-traffic/index.json: missing');
    return;
  }
  const index = read('index.json');
  if (index === undefined) return;
  for (const p of portTrafficIndexProblems(index, { ids, files })) errors.push(`freight/port-traffic/index.json: ${p}`);
  if (Array.isArray(index?.pending) && index.pending.length) console.warn(`port traffic: ${index.pending.length} of ${ids.length} ports not read yet (index.json, pending)`);
}

/** The largest number of decimals among the numbers (after rounding to 9, so that 0.30000000000000004 counts 1); null when it is above 3 or there is no number. */
function decimalsOf(values) {
  let top = null;
  for (const x of values) {
    if (x === null) continue;
    const [, frac = '', exp = '0'] = /^-?\d+(?:\.(\d+))?(?:e([+-]\d+))?$/.exec(String(Number(x.toFixed(9)))) ?? [];
    top = Math.max(top ?? 0, frac.length - Number(exp), 0);
  }
  return top !== null && top <= 3 ? top : null;
}

/** Price series: index.json and the series files must agree (the site trusts both without looking). */
function checkPrices() {
  const dir = path.join(root, 'prices');
  let idx;
  try {
    idx = JSON.parse(fs.readFileSync(path.join(dir, 'index.json'), 'utf8'));
  } catch {
    errors.push('prices/index.json: missing or unreadable');
    return;
  }
  if (!Array.isArray(idx) || !idx.length) {
    errors.push('prices/index.json: not a list of series');
    return;
  }
  const ym = /^\d{4}-(0[1-9]|1[0-2])$/;
  const ymd = /^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/;
  const ids = new Set();
  const byId = new Map(idx.map((m) => [m.id, m]));
  // how many assets list each series in their `prices` (the places `at` may name; validate-infra.mjs checks the two against each other)
  const listedBy = new Map();
  try {
    const infra = path.join(root, 'infrastructure');
    for (const name of fs.readdirSync(infra).filter((n) => n.endsWith('.geojson'))) {
      for (const f of JSON.parse(fs.readFileSync(path.join(infra, name), 'utf8')).features ?? []) {
        for (const sid of f.properties?.prices ?? []) listedBy.set(sid, (listedBy.get(sid) ?? 0) + 1);
      }
    }
  } catch {
    // no infrastructure files: an `at` then names an asset that is not there, which is reported below
  }
  for (const m of idx) {
    const at = `prices/${m?.id}`;
    if (!m || typeof m.id !== 'string' || !/^[a-z0-9-]+$/.test(m.id)) {
      errors.push(`prices/index.json: a series without a valid id`);
      continue;
    }
    if (ids.has(m.id)) errors.push(`${at}: listed twice`);
    ids.add(m.id);
    for (const f of ['k', 'name', 'unit', 's', 'start', 'end']) if (typeof m[f] !== 'string' || !m[f]) errors.push(`${at}: no ${f}`);
    if (!['D', 'M', 'A'].includes(m.freq)) errors.push(`${at}: frequency ${m.freq}`);
    if (!sources.has(m.s)) errors.push(`${at}: unknown source "${m.s}"`);
    let doc;
    try {
      doc = JSON.parse(fs.readFileSync(path.join(dir, `${m.id}.json`), 'utf8'));
    } catch {
      errors.push(`${at}: listed but its file is missing or unreadable`);
      continue;
    }
    if (doc.id !== m.id || doc.freq !== m.freq) errors.push(`${at}: file says ${doc.id}/${doc.freq}, index says ${m.id}/${m.freq}`);
    const v = doc.v;
    if (!Array.isArray(v) || v.some((x) => x !== null && (typeof x !== 'number' || !Number.isFinite(x)))) {
      errors.push(`${at}: values are not numbers`);
      continue;
    }
    // `dp`, when present, is what the builder counts in the file (pipeline/prices/build_prices.py decimals_of): the largest number of decimals,
    // 0 to 3; a series with more has none. A series without one is allowed: the site then prints it as it prints a price.
    if ('dp' in m) {
      const found = decimalsOf(v);
      if (!Number.isInteger(m.dp) || m.dp < 0 || m.dp > 3) errors.push(`${at}: dp ${JSON.stringify(m.dp)} is not an integer from 0 to 3`);
      else if (m.dp !== found) errors.push(`${at}: dp is ${m.dp}, the file holds ${found === null ? 'more than 3' : found} decimals`);
    }
    // `kind` (pipeline/prices/build_prices.py kind_of): what a price is when it is not a quote. Two values; never on a real-price twin or on an index
    // of the atlas's families (the World Bank's, muv-a, the freight indicators), whose words are their units'; a USGS unit value always has it.
    if ('kind' in m && !['unit-value', 'index'].includes(m.kind)) errors.push(`${at}: kind ${JSON.stringify(m.kind)} is neither "unit-value" nor "index"`);
    if ('kind' in m && (m.realOf || m.hidden || m.k === 'index' || m.k === 'freight')) errors.push(`${at}: a real-price twin, an atlas index or a freight indicator has no kind`);
    if (m.s === 'usgs-mcs' && typeof m.basis === 'string' && m.basis.startsWith('Price, average unit value') && !m.realOf && m.kind !== 'unit-value') {
      errors.push(`${at}: a USGS average unit value has kind "unit-value"`);
    }
    // `at` (pipeline/prices/build_prices.py assets_prices): the places where the series is quoted, copied from the assets' `prices` lists: a non-empty list of
    // {t, id, n} texts, at most as long as the number of assets that list the series; none on a real-price twin or a hidden series
    if ('at' in m) {
      if (!Array.isArray(m.at) || !m.at.length || m.at.some((a) => !a || typeof a !== 'object' || ['t', 'id', 'n'].some((k) => typeof a[k] !== 'string' || !a[k]))) {
        errors.push(`${at}: at must be a non-empty list of places {t, id, n}, each a text`);
      } else if (m.at.length > (listedBy.get(m.id) ?? 0)) {
        errors.push(`${at}: at names ${m.at.length} place(s), the assets list the series ${listedBy.get(m.id) ?? 0} time(s)`);
      }
      if (m.realOf || m.hidden) errors.push(`${at}: a real-price twin or a hidden series has no place`);
    }
    const last = v.length - 1 - [...v].reverse().findIndex((x) => x !== null);
    if (v.every((x) => x === null)) errors.push(`${at}: no value`);
    let first, end;
    if (m.freq === 'D') {
      const d = doc.d;
      if (!Array.isArray(d) || d.length !== v.length) {
        errors.push(`${at}: d and v differ in length`);
        continue;
      }
      if (d.some((x, i) => !Number.isInteger(x) || (i && x <= d[i - 1]))) errors.push(`${at}: days are not strictly increasing`);
      const iso = (n) => new Date(n * 86400000).toISOString().slice(0, 10);
      first = iso(d[0]);
      end = iso(d[d.length - 1]);
      if (!ymd.test(m.start) || !ymd.test(m.end)) errors.push(`${at}: start/end are not YYYY-MM-DD`);
    } else if (m.freq === 'M') {
      if (!ym.test(m.start) || !ym.test(m.end) || doc.start !== m.start) errors.push(`${at}: start/end are not YYYY-MM or differ from the file`);
      else {
        const [y, mo] = m.start.split('-').map(Number);
        const k = y * 12 + mo - 1 + v.length - 1;
        first = m.start;
        end = `${Math.floor(k / 12)}-${String((k % 12) + 1).padStart(2, '0')}`;
      }
    } else {
      if (!/^\d{4}$/.test(m.start) || !/^\d{4}$/.test(m.end) || doc.start !== m.start) errors.push(`${at}: start/end are not YYYY or differ from the file`);
      else {
        first = m.start;
        end = String(Number(m.start) + v.length - 1);
      }
    }
    if (first !== undefined && (first !== m.start || end !== m.end)) errors.push(`${at}: the file runs ${first} to ${end}, the index says ${m.start} to ${m.end}`);
    if (v.length && (v[0] === null || v[v.length - 1] === null)) errors.push(`${at}: starts or ends on an empty value`);
    // the board reads the statistics: they must be about the last observation
    const st = m.stats;
    if (m.freq !== 'A') {
      if (!st || !st.last || st.last.v !== v[last]) errors.push(`${at}: stats.last is not the last value of the file`);
      else if (String(st.last.t).slice(0, m.freq === 'D' ? 10 : 7) !== m.end) errors.push(`${at}: stats.last.t is not the end of the series`);
      if (st && st.rng && !(st.rng.lo <= st.last.v && st.last.v <= st.rng.hi)) errors.push(`${at}: the last value is outside its 52-week range`);
    }
    // breaks, annual runs and estimates must sit inside the series and in order
    const inside = (s) => (m.freq === 'A' ? String(s).slice(0, 4) >= m.start && String(s).slice(0, 4) <= m.end : s >= m.start.slice(0, 7) && s <= m.end.slice(0, 7));
    let prev = '';
    let prevNow = null;
    for (const b of m.breaks ?? []) {
      if (!ym.test(b.at) || !inside(b.at) || b.at <= prev || !b.now) errors.push(`${at}: break ${b.at} is out of range, out of order or empty`);
      // the breaks form a chain: what a break replaces is what the previous one introduced
      if (prevNow !== null && b.before !== prevNow) errors.push(`${at}: break ${b.at} replaces "${b.before}", the previous break introduced "${prevNow}"`);
      prev = b.at;
      prevNow = b.now;
    }
    // an index is 100 in its base year: the mean of the twelve months (the value, for an annual series) is 100 once rounded
    if (/^index \(2010 = 100\)$/.test(m.unit) && m.freq !== 'D') {
      const at2010 = [];
      for (let i = 0; i < v.length; i++) {
        const y = m.freq === 'M' ? Number(m.start.slice(0, 4)) + Math.floor((Number(m.start.slice(5, 7)) - 1 + i) / 12) : Number(m.start) + i;
        if (y === 2010 && v[i] !== null) at2010.push(v[i]);
      }
      const want = m.freq === 'M' ? 12 : 1;
      const mean = at2010.reduce((a, b) => a + b, 0) / (at2010.length || 1);
      if (at2010.length !== want || mean < 99.5 || mean > 100.5) errors.push(`${at}: an index (2010 = 100) averages ${mean.toFixed(2)} over 2010 (${at2010.length} values)`);
    }
    for (const r of m.annual ?? []) {
      if (!Array.isArray(r) || r[0] > r[1] || String(r[0]) < m.start.slice(0, 4) || String(r[1]) > m.end.slice(0, 4)) errors.push(`${at}: annual run ${r} is out of range`);
    }
    for (const r of m.est ?? []) if (!ym.test(r[0]) || !ym.test(r[1]) || r[0] > r[1] || !inside(r[0])) errors.push(`${at}: estimate range ${r} is out of range`);
    // a real counterpart is an annual series of the same commodity (a daily series points at its monthly benchmark's one)
    if (m.real) {
      const r = byId.get(m.real);
      if (!r || r.freq !== 'A' || r.k !== m.k || !r.realOf) errors.push(`${at}: real counterpart ${m.real} is missing or is not an annual series of ${m.k}`);
    }
    if (m.realOf && (!byId.has(m.realOf) || byId.get(m.realOf).real !== m.id)) errors.push(`${at}: realOf ${m.realOf} is missing or does not point back`);
  }
  for (const f of fs.readdirSync(dir)) if (f.endsWith('.json') && f !== 'index.json' && f !== 'figures.json' && !ids.has(f.slice(0, -5))) errors.push(`prices/${f}: not listed in index.json`);
  checkPriceFigures(dir, idx);
}

/** figures.json is what a commodity page loads instead of the index: one entry per commodity, copied from the first
 * live series of the index; a commodity with a daily or monthly series never opens on an annual one. */
function checkPriceFigures(dir, idx) {
  let figures;
  try {
    figures = JSON.parse(fs.readFileSync(path.join(dir, 'figures.json'), 'utf8'));
  } catch {
    errors.push('prices/figures.json: missing or unreadable');
    return;
  }
  const rank = { D: 0, M: 1, A: 2 };
  const first = new Map();
  for (const m of idx) if (!m.hidden && !first.has(m.k)) first.set(m.k, m);
  for (const [k, m] of first) {
    if (k === 'index' || k === 'freight' || m.fam) continue;
    const best = Math.min(...idx.filter((x) => x.k === k && !x.hidden).map((x) => rank[x.freq]));
    if (rank[m.freq] !== best) errors.push(`prices/index.json: ${k} opens on ${m.id}, an annual series, although it has a daily or monthly one`);
  }
  const live = new Map();
  for (const m of idx) if (!m.hidden && !m.closed && m.stats && m.k !== 'freight' && !m.fam && !live.has(m.k)) live.set(m.k, m);
  // a commodity whose only series is closed (barley and sorghum, which the World Bank stopped in 2020) keeps its closed series as its figure
  for (const m of idx) if (!m.hidden && m.closed && m.stats && m.k !== 'freight' && !m.fam && !live.has(m.k)) live.set(m.k, m);
  for (const [k, m] of live) {
    const f = figures[k];
    if (!f) errors.push(`prices/figures.json: no figure for ${k}`);
    else if (f.id !== m.id || Object.entries(f).some(([a, b]) => JSON.stringify(b) !== JSON.stringify(m[a]))) errors.push(`prices/figures.json: the figure of ${k} is not the first series of the index (${m.id})`);
  }
  for (const k of Object.keys(figures)) if (!live.has(k)) errors.push(`prices/figures.json: ${k} has no series in the index`);
}

/** price-tools/units.json (pipeline/prices/units.py, run by hand): the units the price drawer offers. Checked when the file exists, against the price index:
 * every group names series that exist, are not hidden and are in the unit the group converts from; an alternative has an id that is unique in its group, a label,
 * a positive finite `k` and factors that the file holds, each with its page and the day it was read. A weekly build that changed a unit would fail here. */
function checkPriceTools() {
  const file = path.join(root, 'price-tools', 'units.json');
  if (!fs.existsSync(file)) return;
  let doc;
  let idx;
  try {
    doc = JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch {
    return; // reported by walk()
  }
  try {
    idx = new Map(JSON.parse(fs.readFileSync(path.join(root, 'prices', 'index.json'), 'utf8')).map((m) => [m.id, m]));
  } catch {
    return; // reported by checkPrices()
  }
  const at = 'price-tools/units.json';
  if (doc.format !== 1) errors.push(`${at}: format ${JSON.stringify(doc.format)}, expected 1`);
  const factors = doc.factors && typeof doc.factors === 'object' && !Array.isArray(doc.factors) ? doc.factors : null;
  if (!factors) errors.push(`${at}: no factors`);
  for (const [name, f] of Object.entries(factors ?? {})) {
    if (!(typeof f?.v === 'number' && Number.isFinite(f.v) && f.v > 0)) errors.push(`${at}: factor ${name} has no positive value`);
    if (!filled(f?.page) || !/^https:\/\//.test(f.page)) errors.push(`${at}: factor ${name} has no page`);
    if (!isoDay(f?.read)) errors.push(`${at}: factor ${name} has no day read (YYYY-MM-DD)`);
    if (!['definition', 'convention', 'assumption'].includes(f?.kind)) errors.push(`${at}: factor ${name} has the kind ${JSON.stringify(f?.kind)}`);
  }
  if (!Array.isArray(doc.groups) || !doc.groups.length) {
    errors.push(`${at}: no groups`);
    return;
  }
  const seen = new Map();
  const groupIds = new Set();
  for (const g of doc.groups) {
    const where = `${at}: group ${g?.id}`;
    if (!filled(g?.id) || groupIds.has(g.id)) errors.push(`${at}: a group without an id, or an id used twice (${JSON.stringify(g?.id)})`);
    groupIds.add(g?.id);
    if (!filled(g?.from) || !Array.isArray(g?.ids) || !g.ids.length) {
      errors.push(`${where}: no unit to convert from, or no series`);
      continue;
    }
    for (const sid of g.ids) {
      const m = idx.get(sid);
      if (!m) errors.push(`${where}: the series ${sid} is not in prices/index.json`);
      else if (m.hidden) errors.push(`${where}: the series ${sid} is hidden`);
      else if (m.unit !== g.from) errors.push(`${where}: the series ${sid} is in ${m.unit}, the group converts from ${g.from}`);
      if (seen.has(sid)) errors.push(`${where}: the series ${sid} is also in the group ${seen.get(sid)}`);
      seen.set(sid, g.id);
    }
    if (!Array.isArray(g.alts) || !g.alts.length) errors.push(`${where}: no alternative`);
    const altIds = new Set();
    for (const a of g.alts ?? []) {
      const w = `${where}, alternative ${a?.id}`;
      if (!filled(a?.id) || altIds.has(a.id)) errors.push(`${where}: an alternative without an id, or an id used twice (${JSON.stringify(a?.id)})`);
      altIds.add(a?.id);
      if (!filled(a?.u) || a.u === g.from) errors.push(`${w}: no label, or the label of the unit it converts from`);
      if (!(typeof a?.k === 'number' && Number.isFinite(a.k) && a.k > 0)) errors.push(`${w}: k ${JSON.stringify(a?.k)} is not a positive finite number`);
      if (!['definition', 'convention', 'assumption'].includes(a?.kind)) errors.push(`${w}: kind ${JSON.stringify(a?.kind)}`);
      if (!filled(a?.text)) errors.push(`${w}: no text`);
      if (!Array.isArray(a?.by) || !a.by.length) errors.push(`${w}: no factor named`);
      for (const n of a?.by ?? []) if (!factors || !(n in factors)) errors.push(`${w}: the factor ${n} is not in factors`);
    }
  }
}

/** reference/metals.json (pipeline/commodities/build_reference.py): the figures a study group's press release gives for the world, cited on the copper, lead and zinc pages.
 * Version 1; every block has a title, a registry source, a real release day, a whole number of days to keep it (`maxAgeDays`) and an https address; every row a finite value,
 * a unit, a period that holds a year, a registry source and one of the two kinds a block draws (`preliminary`, `forecast`), `forecast` only on the Lead and Zinc Study Group's
 * own release; a ratio names two rows of its block. The pages that have a block are exactly the pages whose `has` in commodities/index.json says `reference`. */
function checkReference() {
  const at = 'reference/metals.json';
  const file = path.join(root, 'reference', 'metals.json');
  let index = [];
  try {
    index = JSON.parse(fs.readFileSync(path.join(root, 'commodities', 'index.json'), 'utf8'));
  } catch {
    return; // reported by walk()
  }
  const flagged = new Set(index.filter((c) => c.has?.includes('reference')).map((c) => c.id));
  if (!fs.existsSync(file)) {
    for (const id of flagged) errors.push(`${at}: missing, and the has of ${id} says reference`);
    return;
  }
  let doc;
  try {
    doc = JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch {
    return; // reported by walk()
  }
  if (doc.version !== 1) errors.push(`${at}: version ${JSON.stringify(doc.version)}, expected 1`);
  const cited = doc.cited && typeof doc.cited === 'object' && !Array.isArray(doc.cited) ? doc.cited : null;
  if (!cited) {
    errors.push(`${at}: no cited`);
    return;
  }
  const KINDS = ['preliminary', 'forecast'];
  for (const [page, b] of Object.entries(cited)) {
    const where = `${at}: ${page}`;
    if (!filled(b?.title)) errors.push(`${where}: no title`);
    if (!sources.has(b?.s)) errors.push(`${where}: source ${JSON.stringify(b?.s)} is not in the registry`);
    if (!isoDay(b?.released)) errors.push(`${where}: released ${JSON.stringify(b?.released)} is not an ISO day (YYYY-MM-DD)`);
    if (!Number.isInteger(b?.maxAgeDays) || b.maxAgeDays < 1) errors.push(`${where}: maxAgeDays ${JSON.stringify(b?.maxAgeDays)} is not a whole number of days`);
    if (!filled(b?.url) || !/^https:\/\//.test(b.url)) errors.push(`${where}: no https address`);
    if (!Array.isArray(b?.rows) || !b.rows.length) {
      errors.push(`${where}: no rows`);
      continue;
    }
    const ids = new Set();
    for (const r of b.rows) {
      const w = `${where}, row ${r?.id}`;
      if (!filled(r?.id) || ids.has(r.id)) errors.push(`${where}: a row without an id, or an id used twice (${JSON.stringify(r?.id)})`);
      ids.add(r?.id);
      if (!filled(r?.label)) errors.push(`${w}: no label`);
      if (!(typeof r?.v === 'number' && Number.isFinite(r.v))) errors.push(`${w}: v ${JSON.stringify(r?.v)} is not a finite number`);
      if (!filled(r?.u)) errors.push(`${w}: no unit`);
      if (typeof r?.y !== 'string' || !/(?<!\d)\d{4}(?!\d)/.test(r.y)) errors.push(`${w}: y ${JSON.stringify(r?.y)} holds no year`);
      if (!sources.has(r?.s)) errors.push(`${w}: source ${JSON.stringify(r?.s)} is not in the registry`);
      if (!KINDS.includes(r?.kind)) errors.push(`${w}: kind ${JSON.stringify(r?.kind)}, expected ${KINDS.join(' or ')}`);
      else if (r.kind === 'forecast' && r.s !== 'ilzsg') errors.push(`${w}: a forecast on the source ${JSON.stringify(r.s)}, which is not the Lead and Zinc Study Group's`);
    }
    if (b.ratio !== undefined) {
      const x = b.ratio;
      if (!Array.isArray(x?.of) || x.of.length !== 2 || !x.of.every((i) => ids.has(i))) errors.push(`${where}: the ratio does not name two rows of the block`);
      if (!filled(x?.label) || !filled(x?.n)) errors.push(`${where}: the ratio has no label or no note`);
      if (!Number.isInteger(x?.digits) || x.digits < 1) errors.push(`${where}: the ratio's digits ${JSON.stringify(x?.digits)} is not a positive whole number`);
    }
    if (!flagged.has(page)) errors.push(`${where}: has a block but the has of ${page} in commodities/index.json does not say reference`);
  }
  for (const id of flagged) if (!(id in cited)) errors.push(`${at}: the has of ${id} says reference but the file has no block for it`);
}

/** price-tools/fx-monthly.json (pipeline/prices/fx.py): the monthly mean rates of the ECB's reference rates, in units of a currency per euro. Checked when the file
 * exists: its source is the registry's `ecb-fx`, its base the euro, its first month 1999-01; each of the six currencies has one entry for every month from `start` to
 * `to`, a positive number or `null`; the US dollar, in which every price is, has no `null`; a currency has no `null` after its first rate; `asof` is a day in a later
 * month than `to` (a month is published only when the file holds a rate of a later one). */
function checkFxRates() {
  const file = path.join(root, 'price-tools', 'fx-monthly.json');
  if (!fs.existsSync(file)) return;
  let doc;
  try {
    doc = JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch {
    return; // reported by walk()
  }
  const at = 'price-tools/fx-monthly.json';
  if (doc.s !== 'ecb-fx') errors.push(`${at}: s is ${JSON.stringify(doc.s)}, expected "ecb-fx"`);
  if (doc.base !== 'EUR') errors.push(`${at}: base is ${JSON.stringify(doc.base)}, expected "EUR"`);
  if (doc.start !== '1999-01') errors.push(`${at}: start is ${JSON.stringify(doc.start)}, expected "1999-01"`);
  const monthIndex = (m) => (/^\d{4}-(0[1-9]|1[0-2])$/.test(m ?? '') ? Number(m.slice(0, 4)) * 12 + Number(m.slice(5)) - 1 : null);
  const first = monthIndex(doc.start);
  const last = monthIndex(doc.to);
  if (last === null || first === null || last < first) {
    errors.push(`${at}: to is ${JSON.stringify(doc.to)}, not a month from start on (YYYY-MM)`);
    return;
  }
  const months = last - first + 1;
  if (!isoDay(doc.asof) || monthIndex(doc.asof.slice(0, 7)) <= last) {
    errors.push(`${at}: asof ${JSON.stringify(doc.asof)} is not a day in a month after to (${doc.to})`);
  }
  const ccy = doc.ccy && typeof doc.ccy === 'object' && !Array.isArray(doc.ccy) ? doc.ccy : null;
  if (!ccy) {
    errors.push(`${at}: no ccy`);
    return;
  }
  const want = ['USD', 'JPY', 'CNY', 'INR', 'AUD', 'BRL'];
  for (const c of Object.keys(ccy)) if (!want.includes(c)) errors.push(`${at}: the currency ${c} is not one of the six`);
  for (const c of want) {
    const a = ccy[c];
    if (!Array.isArray(a)) {
      errors.push(`${at}: no array for ${c}`);
      continue;
    }
    if (a.length !== months) errors.push(`${at}: ${c} has ${a.length} entries, ${months} months from ${doc.start} to ${doc.to}`);
    let seen = false;
    a.forEach((v, i) => {
      if (v === null) {
        if (c === 'USD') errors.push(`${at}: USD has no rate in month ${i} (a null)`);
        else if (seen) errors.push(`${at}: ${c} has no rate in month ${i}, after its first rate`);
      } else if (typeof v === 'number' && Number.isFinite(v) && v > 0) {
        seen = true;
      } else {
        errors.push(`${at}: ${c} month ${i} is ${JSON.stringify(v)}, not a positive number or null`);
      }
    });
    if (a.length && !seen) errors.push(`${at}: ${c} has no rate at all`);
  }
}

/** The commodity tables list every country (largest first, each once, lines within the world total) and the series by
 * year of data/commodities/history agree with them: same shape per year, and the latest year is the table of the page. */
function checkCommodityTables() {
  const dir = path.join(root, 'commodities');
  const tablesOf = (d) => [
    ...['production', 'refinery', 'reserves', 'consumption', 'exports', 'imports'].filter((k) => d[k] && typeof d[k] === 'object').map((k) => [k, d[k]]),
    ...(d.extra ?? []).map((x) => [x.key, x.table]),
  ];
  const docs = {};
  for (const f of fs.readdirSync(dir)) {
    if (!f.endsWith('.json') || f === 'index.json' || f === 'companies.json') continue;
    let d;
    try {
      d = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
    } catch {
      continue; // reported by walk()
    }
    docs[f.slice(0, -5)] = d;
    for (const [k, t] of tablesOf(d)) {
      const where = `commodities/${f} ${k}`;
      const rows = Array.isArray(t.rows) ? t.rows : [];
      const seen = new Set();
      let sum = 0;
      rows.forEach((r, i) => {
        if (seen.has(r.c)) errors.push(`${where}: ${r.c} listed twice`);
        seen.add(r.c);
        if (!(typeof r.v === 'number' && r.v > 0)) errors.push(`${where}: row ${r.c} without a positive value`);
        if (i > 0 && r.v > rows[i - 1].v) errors.push(`${where}: rows not in descending order at ${r.c}`);
        sum += r.v;
      });
      if (typeof t.world === 'number' && sum + (t.other ?? 0) > t.world * (1 + 5e-4) + 1e-6) errors.push(`${where}: the lines add up to more than the world total`);
      // a world total that the table takes from a source (the apparent-consumption tables): the source is one of the registry; `worldSum` says that it is the sum of its lines
      if (t.worldSrc !== undefined && !(sources.has(t.worldSrc) && typeof t.world === 'number')) errors.push(`${where}: worldSrc "${t.worldSrc}" is a source of the registry, on a table with a world total`);
      if (t.worldSum !== undefined && !(t.worldSum === true && t.worldSrc)) errors.push(`${where}: worldSum is true or absent, on a table with worldSrc`);
      // a reserves or capacity table is holders against a world total: emptied, nothing else here refuses it, and the guard skips short lists
      if (/^(.*-)?(reserves|capacity)$/.test(k)) {
        if (!rows.length) errors.push(`${where}: no row`);
        if (!(typeof t.world === 'number' && t.world > 0)) errors.push(`${where}: the world total is not a positive number`);
      }
      if (t.hidden && t.hidden.k !== rows.length - t.hidden.from) errors.push(`${where}: hidden.k does not match the rows after the first ${t.hidden.from}`);
      // a caveat that holds in some years only names them; `caveatPast` replaces it in the others
      if ((t.caveatYears !== undefined || t.caveatPast !== undefined) && !t.caveat) errors.push(`${where}: caveatYears or caveatPast without a caveat`);
      if (t.caveatYears !== undefined && (!Array.isArray(t.caveatYears) || !t.caveatYears.length || t.caveatYears.some((y) => !Number.isInteger(y))))
        errors.push(`${where}: caveatYears must be a list of years`);
      if (t.caveatPast !== undefined && !(typeof t.caveatPast === 'string' && t.caveatPast)) errors.push(`${where}: caveatPast must be a sentence`);
      // a table that probably holds a cargo twice: the year is its own, and the warning under it is about that year
      if (t.twice !== undefined && !(t.twice === t.y && t.caveat && t.caveatYears?.includes(t.twice))) errors.push(`${where}: twice must be the year of the table, with a caveat about that year`);
    }
  }
  const hdir = path.join(dir, 'history');
  // the index says `history` of exactly the commodities that have a file there (the page asks for the file only when it does)
  const withFile = new Set(fs.existsSync(hdir) ? fs.readdirSync(hdir).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5)) : []);
  const flagged = new Set();
  try {
    for (const e of JSON.parse(fs.readFileSync(path.join(dir, 'index.json'), 'utf8'))) if (Array.isArray(e.has) && e.has.includes('history')) flagged.add(e.id);
  } catch {
    // an index that cannot be read is reported by its own check
  }
  for (const id of flagged) if (!withFile.has(id)) errors.push(`commodities/index.json: ${id} says it has a history but commodities/history/${id}.json does not exist`);
  for (const id of withFile) if (!flagged.has(id)) errors.push(`commodities/index.json: ${id} has commodities/history/${id}.json but its \`has\` list does not say history`);
  if (!fs.existsSync(hdir)) return;
  let bytes = 0;
  for (const f of fs.readdirSync(hdir)) {
    if (!f.endsWith('.json')) continue;
    const where = `commodities/history/${f}`;
    const txt = fs.readFileSync(path.join(hdir, f), 'utf8');
    bytes += Buffer.byteLength(txt);
    let h;
    try {
      h = JSON.parse(txt);
    } catch {
      continue;
    }
    const id = f.slice(0, -5);
    const d = docs[id];
    if (h.id !== id || !d) {
      errors.push(`${where}: no commodity file for "${h.id}"`);
      continue;
    }
    const tabs = Object.fromEntries(tablesOf(d));
    for (const [k, s] of Object.entries(h.t ?? {})) {
      const w = `${where} ${k}`;
      const n = Array.isArray(s.years) ? s.years.length : 0;
      if (n < 2 || s.years.some((y, i) => !Number.isInteger(y) || (i > 0 && y <= s.years[i - 1]))) errors.push(`${w}: years must be two or more increasing integers`);
      for (const f2 of ['world', 'labels', 'pub', 'other', 'yl']) if (s[f2] !== undefined && (!Array.isArray(s[f2]) || s[f2].length !== n)) errors.push(`${w}: ${f2} is not one entry per year`);
      for (const f2 of ['est', 'srcEst']) for (const [c, ix] of Object.entries(s[f2] ?? {})) if (!s.c?.[c] || ix.some((i) => !(i >= 0 && i < n) || s.c[c][i] == null)) errors.push(`${w}: ${f2} of ${c} names a year without a figure`);
      if ((s.worldEst ?? []).some((i) => !(i >= 0 && i < n))) errors.push(`${w}: worldEst out of range`);
      // an out-of-line value is a published value with its flag, never in the latest year (the table of the page)
      for (const [c, ix] of Object.entries(s.out ?? {}))
        if (!s.c?.[c] || ix.some((i) => !(i > 0 && i < n - 1) || s.c[c][i] == null)) errors.push(`${w}: out of ${c} names a year without a figure, or an end year`);
      if (s.out && JSON.stringify(s.worldOut) !== JSON.stringify([...new Set(Object.values(s.out).flat())].sort((a, b) => a - b))) errors.push(`${w}: worldOut does not list the years of out`);
      for (const [c, v] of Object.entries(s.cl ?? {})) if (!s.c?.[c] || !Array.isArray(v) || v.length !== n) errors.push(`${w}: cl of ${c} is not one label per year`);
      for (const [c, ix] of Object.entries(s.brk ?? {})) if (!s.c?.[c] || ix.some((i) => !(i > 0 && i < n))) errors.push(`${w}: brk of ${c} out of range`);
      if (s.n !== undefined && (!Array.isArray(s.n) || s.n.some((x) => typeof x !== 'string' || !x))) errors.push(`${w}: n must be a list of sentences`);
      // the years that probably hold a cargo twice: the year of a table that says so is one of them
      if (s.twice !== undefined && !(Array.isArray(s.twice) && s.twice.length && s.twice.every((i, j) => Number.isInteger(i) && i >= 0 && i < n && (j === 0 || i > s.twice[j - 1])))) errors.push(`${w}: twice must be a list of year indexes`);
      if (tabs[k]?.twice !== undefined && !(s.twice ?? []).some((i) => s.years[i] === tabs[k].twice)) errors.push(`${w}: the table holds a cargo twice in ${tabs[k].twice}, and its series does not say so (twice)`);
      for (const [c, v] of Object.entries(s.c ?? {})) {
        if (!Array.isArray(v) || v.length !== n) errors.push(`${w}: series of ${c} is not one value per year`);
        else if (v.some((x) => x !== null && !(typeof x === 'number' && x > 0))) errors.push(`${w}: series of ${c} holds a value that is not positive`);
      }
      const t = tabs[k];
      if (!t) {
        errors.push(`${w}: no such table in commodities/${id}.json`);
        continue;
      }
      if (s.u !== t.u || s.s !== t.s) errors.push(`${w}: unit or source differs from the table (${s.u}, ${s.s} against ${t.u}, ${t.s})`);
      const last = n - 1;
      const want = new Map(t.rows.map((r) => [r.c, r.v]));
      const got = Object.entries(s.c ?? {}).filter(([, v]) => v[last] != null);
      if (got.length !== want.size || got.some(([c, v]) => want.get(c) !== v[last]) || s.world?.[last] !== t.world)
        errors.push(`${w}: the latest year of the series is not the table of the page`);
    }
  }
  // 3 MB until the metal bulks of package NC3 (audit A-010: six new pages, ten new groups): they take the series by year to 3.16 MB, and the budget
  // rises by what they need and a fifth of room
  // 3.4 MB until package FNCB (review GNC3.10), which measured 3.22 MB (3,217,507 bytes) and took a fifth over the measure, rounded: 3.9 MB
  if (bytes > 3.9e6) errors.push(`commodities/history: ${(bytes / 1e6).toFixed(2)} MB, above the 3.9 MB budget`);
}

/** The monthly files of the energy pages (data/commodities/monthly, pipeline/commodities/monthly.py): each series has one value per month of its
 * block, its latest month is the last figure, its lowest month is not above it, the change is the arithmetic of the two published figures, and
 * the average of the baseline year equals the annual figure of the page's own table where there is one. */
function checkCommodityMonthly() {
  const dir = path.join(root, 'commodities', 'monthly');
  if (!fs.existsSync(dir)) return;
  const months = (a, b) => (Number(b.slice(0, 4)) - Number(a.slice(0, 4))) * 12 + Number(b.slice(5)) - Number(a.slice(5)) + 1;
  const near = (a, b, tol) => Math.abs(a - b) <= tol * Math.max(Math.abs(a), Math.abs(b), 1e-9);
  for (const f of fs.readdirSync(dir)) {
    if (!f.endsWith('.json')) continue;
    let d;
    try {
      d = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
    } catch {
      continue; // reported by walk()
    }
    const id = f.slice(0, -5);
    if (d.id !== id) errors.push(`commodities/monthly/${f}: id ${d.id}`);
    let table = {};
    try {
      table = JSON.parse(fs.readFileSync(path.join(root, 'commodities', `${id}.json`), 'utf8'));
    } catch {
      errors.push(`commodities/monthly/${f}: no commodity file ${id}.json`);
    }
    // imports by origin (gappy): EIA leaves a month out when it has no figure; lo, la and b are then null, with miss / last / nb saying why
    const gappySeries = (where, r, from, to) => {
      const w = `commodities/monthly/${f} ${where} ${r.c ?? r.o ?? r.name}`;
      const n = months(from, to);
      if (!Array.isArray(r.v) || r.v.length > n || r.v.length < 1) return errors.push(`${w}: ${r.v?.length} values for ${n} months`);
      if (r.v.some((x) => x !== null && typeof x !== 'number')) errors.push(`${w}: a value that is not a number`);
      const val = (m) => {
        const i = r.v.length - months(m, to);
        return i < 0 || i >= r.v.length ? undefined : r.v[i];
      };
      const year = to.slice(0, 4);
      const thisYear = Array.from({ length: Number(to.slice(5)) }, (_, k) => `${year}-${String(k + 1).padStart(2, '0')}`);
      const miss = thisYear.filter((m) => val(m) == null).length;
      if ((r.miss ?? 0) !== miss) errors.push(`${w}: miss ${r.miss} but ${miss} months of ${year} have no figure`);
      if (miss === 0 ? !r.lo : r.lo !== null) errors.push(`${w}: the lowest month must be printed only when no month of ${year} lacks a figure`);
      if (r.lo) {
        if (val(r.lo.m) !== r.lo.v) errors.push(`${w}: lo (${r.lo.m}) is not the value of that month in the series`);
        const cur = thisYear.map(val).filter((x) => x != null);
        if (Math.min(...cur) !== r.lo.v) errors.push(`${w}: the lowest month is not the lowest of the year`);
      }
      const at = val(to);
      if (at == null ? r.la !== null : !r.la || r.la.m !== to || r.la.v !== at) errors.push(`${w}: la is not the figure of ${to} (or null when EIA gives none)`);
      if (r.la == null && r.last && val(r.last.m) !== r.last.v) errors.push(`${w}: last (${r.last.m}) is not the value of that month in the series`);
      const nb = Array.from({ length: 12 }, (_, k) => val(`${Number(year) - 1}-${String(k + 1).padStart(2, '0')}`)).filter((x) => x != null).length;
      if (r.b != null && nb !== 12) errors.push(`${w}: an average of ${Number(year) - 1} with ${nb} months`);
      if (r.b == null && (r.nb ?? 12) !== nb) errors.push(`${w}: nb ${r.nb} but ${nb} months of ${Number(year) - 1} have a figure`);
      if (r.b != null && r.nb != null) errors.push(`${w}: nb is only for a year with a month missing`);
      if (r.b != null && r.la && r.p != null && Math.abs(r.p - (r.la.v / r.b - 1) * 100) > 0.06) errors.push(`${w}: the change is not latest over average`);
      if (r.p != null && (r.b == null || !r.la)) errors.push(`${w}: a change without its average or its latest month`);
    };
    const series = (where, block, r, from, to, sorted) => {
      const w = `commodities/monthly/${f} ${where} ${r.c ?? r.o ?? r.name}`;
      const n = months(from, to);
      if (!Array.isArray(r.v) || r.v.length > n || r.v.length < 1) return errors.push(`${w}: ${r.v?.length} values for ${n} months`);
      if (r.v.some((x) => x !== null && typeof x !== 'number')) errors.push(`${w}: a value that is not a number`);
      const at = (m) => r.v.length - months(m, to); // index of month m in the last r.v.length months ending at `to`
      for (const k of ['lo', 'la']) {
        if (!r[k] || typeof r[k].v !== 'number' || !/^\d{4}-\d{2}$/.test(r[k].m)) {
          errors.push(`${w}: ${k} is not a figure with its month`);
          return;
        }
        const i = at(r[k].m);
        if (i < 0 || i >= r.v.length || r.v[i] !== r[k].v) errors.push(`${w}: ${k} (${r[k].m}) is not the value of that month in the series`);
      }
      if (r.lo.v > r.la.v) errors.push(`${w}: the lowest month is above the latest`);
      if (r.lo.m.slice(0, 4) !== r.la.m.slice(0, 4)) errors.push(`${w}: the lowest month is not of the year of the latest`);
      const cur = r.v.filter((x, i) => x !== null && String(shiftYear(to, r.v.length, i)) === r.la.m.slice(0, 4));
      if (cur.length && Math.min(...cur) !== r.lo.v) errors.push(`${w}: the lowest month is not the lowest of the year`);
      if (r.b != null && r.p != null && Math.abs(r.p - (r.la.v / r.b - 1) * 100) > 0.06) errors.push(`${w}: the change is not latest over average`);
      if (r.b != null && r.p == null && r.b !== 0) errors.push(`${w}: an average without its change`);
    };
    // year of the i-th value of a series of `len` values ending at month `to`
    const shiftYear = (to, len, i) => {
      const t = Number(to.slice(0, 4)) * 12 + Number(to.slice(5)) - 1 - (len - 1 - i);
      return Math.floor(t / 12);
    };
    for (const k of ['production', 'consumption', 'ngl']) {
      const b = d[k];
      if (!b) continue;
      let prev = Infinity;
      for (const r of b.rows) {
        series(k, b, r, b.from, b.to);
        if (k !== 'consumption' && r.b > prev) errors.push(`commodities/monthly/${f} ${k}: rows not sorted by the baseline average`);
        prev = r.b;
      }
      if (b.world) series(k, b, { ...b.world, name: 'world' }, b.from, b.to);
      if (b.gulf) {
        series(k, b, { ...b.gulf, name: 'gulf' }, b.from, b.to);
        for (const c of b.gulf.members) if (!b.rows.some((r) => r.c === c)) errors.push(`commodities/monthly/${f} ${k}: Gulf member ${c} has no row`);
      }
      // the baseline average is EIA's own annual figure of the table of the page, to its rounding
      const t = table[k];
      if (t && t.y === b.baseYear && t.s === d.s && t.u === b.u)
        for (const r of b.rows) {
          const row = t.rows.find((x) => x.c === r.c);
          if (row && !near(row.v, r.b, 2e-3)) errors.push(`commodities/monthly/${f} ${k} ${r.c}: the ${b.baseYear} average ${r.b} is not the annual figure ${row.v} of the table`);
        }
      if (t && t.y === b.baseYear && b.world && t.world && !near(t.world, b.world.b, 2e-3)) errors.push(`commodities/monthly/${f} ${k}: the ${b.baseYear} world average ${b.world.b} is not the annual world figure ${t.world}`);
    }
    for (const imp of d.imports?.importers ?? []) for (const r of imp.rows) gappySeries(`imports ${imp.id}`, r, imp.from, imp.to);
    if (d.stocks) {
      for (const r of d.stocks.rows) {
        series('stocks', d.stocks, r, d.stocks.from, d.stocks.to);
        if (r.cover != null && (r.cons == null || !near(r.cover, (r.la.v * 1000) / r.cons, 2e-3))) errors.push(`commodities/monthly/${f} stocks ${r.c}: the days of cover are not stock over demand`);
      }
    }
    if (!sources.has(d.s)) errors.push(`commodities/monthly/${f}: unknown source "${d.s}"`);
    if (d.gaps !== undefined && (!Array.isArray(d.gaps) || d.gaps.some((x) => typeof x !== 'string' || !x))) errors.push(`commodities/monthly/${f}: gaps must be a list of sentences`);
  }
}

/**
 * The products files of the commodity pages (data/commodities/products/<id>.json, read by the page when it opens): demand by product of the
 * largest consumers. A row's products add up to its total within 0.5% (a product EIA has no series for is null), no figure is negative, the rows
 * are listed once each, largest total first, and the world is the source's own figure, never the sum of the rows.
 */
function checkProducts() {
  const dir = path.join(root, 'commodities', 'products');
  if (!fs.existsSync(dir)) return;
  const index = new Set(JSON.parse(fs.readFileSync(path.join(root, 'countries', 'index.json'), 'utf8')).map((c) => c.c));
  const adds = (v, cols, tol) => {
    const total = v.total;
    const have = cols.filter((k) => k !== 'total' && v[k] != null).reduce((s, k) => s + v[k], 0);
    return typeof total === 'number' && Math.abs(have - total) <= tol * total;
  };
  for (const f of fs.readdirSync(dir)) {
    if (!f.endsWith('.json')) continue;
    let d;
    try {
      d = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
    } catch {
      continue; // reported by walk()
    }
    const id = f.slice(0, -5);
    const w = `commodities/products/${f}`;
    if (d.id !== id) errors.push(`${w}: id ${d.id}`);
    if (!fs.existsSync(path.join(root, 'commodities', `${id}.json`))) errors.push(`${w}: no commodity file ${id}.json`);
    const keys = new Set((d.products ?? []).map((p) => p.k));
    if (!Array.isArray(d.products) || keys.size !== d.products.length) errors.push(`${w}: products must be a list of distinct keys`);
    const b = d.demand;
    if (!b) {
      errors.push(`${w}: no demand block`);
      continue;
    }
    if (!sources.has(b.s)) errors.push(`${w} demand: unknown source "${b.s}"`);
    if (!Number.isInteger(b.y) || b.y < 1950 || b.y > new Date().getFullYear() + 1) errors.push(`${w} demand: y ${b.y} is not a year`);
    if (b.u !== 'kb/d') errors.push(`${w} demand: the unit is ${b.u}, expected kb/d`);
    const cols = b.cols ?? [];
    if (!cols.includes('total') || cols.some((k) => k !== 'total' && !keys.has(k))) errors.push(`${w} demand: cols must be products of the file and the total`);
    for (const k of cols) if (!Array.isArray(b.series?.[k]) || !b.series[k].length) errors.push(`${w} demand: series holds no list for ${k}`);
    if (!filled(b.n)) errors.push(`${w} demand: no note`);
    // the builder writes the 25 largest consumers: under 10, the file is not the table
    const listed = Array.isArray(b.rows) ? b.rows.length : 0;
    if (listed < 10) errors.push(`${w} demand: ${listed} rows, under 10`);
    const seen = new Set();
    let prev = Infinity;
    let sum = 0;
    for (const r of b.rows ?? []) {
      const where = `${w} demand ${r.c}`;
      if (!index.has(r.c)) errors.push(`${where}: not a country of the index`);
      if (seen.has(r.c)) errors.push(`${where}: listed twice`);
      seen.add(r.c);
      for (const k of cols) {
        const x = r.v?.[k];
        if (x !== null && (typeof x !== 'number' || !Number.isFinite(x) || x < 0)) errors.push(`${where}: ${k} is ${x}, a figure of at least 0 or null`);
      }
      // the note of a row says what a figure leaves out, by column
      for (const [k, text] of Object.entries(r.n ?? {})) if (!cols.includes(k) || typeof text !== 'string' || !text) errors.push(`${where}: a note on ${k}, which must be a column of the table with a text`);
      if (typeof r.v?.total !== 'number') {
        errors.push(`${where}: no total`);
        continue;
      }
      if (!adds(r.v, cols, 0.005)) errors.push(`${where}: the products do not add up to the total within 0.5%`);
      if (r.v.total > prev) errors.push(`${w} demand: rows not sorted by total, largest first (${r.c})`);
      prev = r.v.total;
      sum += r.v.total;
    }
    const world = b.world ?? {};
    if (!(typeof world.total === 'number' && world.total > 0)) errors.push(`${w} demand world: the total is not a positive number`);
    for (const k of cols) if (world[k] !== null && (typeof world[k] !== 'number' || !Number.isFinite(world[k]) || world[k] < 0)) errors.push(`${w} demand world: ${k} is ${world[k]}`);
    if (!adds(world, cols, 0.005)) errors.push(`${w} demand world: the products do not add up to the total within 0.5%`);
    // the world is EIA's own figure: the rows are the 25 largest, so a world equal to their sum would be a figure the atlas made
    if (typeof world.total === 'number' && Math.abs(world.total - sum) <= 0.5) errors.push(`${w} demand world: the total is the sum of the rows, not the source's own figure`);
    if (typeof world.total === 'number' && world.total < sum) errors.push(`${w} demand world: the total is below the sum of its rows`);
  }
}

/**
 * The coal blocks of the two coal pages (data/commodities/coal/blocks.json, pipeline/commodities/coal_blocks.py): by type, by pair, by port, by rank.
 * The sources of the blocks are in the registry and their years are those of `inputs`; a figure is a number of at least 0, or null where the source has
 * no row; the rows are listed once each, largest first; thermal and metallurgical coal add up to the coal of the row (a thermal figure the atlas
 * clamped to 0 is the one exception); the five ranks add up to a row's production within 0.5%, unless the row says why not; the three groups of the pair
 * block are three sources, each its own, and no key `total` is anywhere in the block (the atlas adds no figure of one source to another's).
 */
function checkCoalBlocks() {
  const file = path.join(root, 'commodities', 'coal', 'blocks.json');
  if (!fs.existsSync(file)) return;
  let d;
  try {
    d = JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch {
    return; // reported by walk()
  }
  const w = 'commodities/coal/blocks.json';
  const index = new Set(JSON.parse(fs.readFileSync(path.join(root, 'countries', 'index.json'), 'utf8')).map((c) => c.c));
  const isYear = (y) => Number.isInteger(y) && y >= 1950 && y <= new Date().getFullYear() + 1;
  const isFig = (x) => typeof x === 'number' && Number.isFinite(x) && x >= 0;
  const orNull = (x) => x === null || isFig(x);
  const at = (x) => x ?? 0;
  if (d.id !== 'coal') errors.push(`${w}: id ${d.id}`);
  for (const id of ['thermal-coal', 'met-coal']) if (!fs.existsSync(path.join(root, 'commodities', `${id}.json`))) errors.push(`${w}: no commodity file ${id}.json`);
  const inp = d.inputs ?? {};
  for (const k of ['eia', 'customs', 'aus']) if (inp[k] != null && !isYear(inp[k])) errors.push(`${w} inputs: ${k} ${inp[k]} is not a year`);
  const source = (where, b) => {
    if (!sources.has(b.s)) errors.push(`${where}: unknown source "${b.s}"`);
    if (!isYear(b.y)) errors.push(`${where}: y ${b.y} is not a year`);
  };
  const same = (where, y, input) => {
    if (input != null && y !== input) errors.push(`${where}: y ${y} is not the year ${input} that inputs gives`);
  };
  const sortedBy = (where, rows, key) => {
    for (let i = 1; i < rows.length; i++) if (key(rows[i]) > key(rows[i - 1]) + 1e-9) errors.push(`${where}: rows not sorted, largest first (${rows[i].c ?? rows[i].d ?? rows[i].p})`);
  };
  const once = (where, rows, key) => {
    const seen = new Set();
    for (const r of rows) {
      const k = key(r);
      if (seen.has(k)) errors.push(`${where} ${k}: listed twice`);
      seen.add(k);
    }
  };
  const country = (where, c) => {
    if (!index.has(c)) errors.push(`${where} ${c}: not a country of the index`);
  };
  const t = d.types;
  if (t) {
    const where = `${w} types`;
    source(where, t);
    same(where, t.y, inp.eia);
    for (const k of ['all', 'met']) if (!isFig(t.world?.[k])) errors.push(`${where} world: ${k} is ${t.world?.[k]}`);
    once(where, t.rows ?? [], (r) => r.c);
    sortedBy(where, t.rows ?? [], (r) => r.all);
    for (const r of t.rows ?? []) {
      const here = `${where} ${r.c}`;
      country(where, r.c);
      for (const k of ['all', 'thermal', 'met']) if (!isFig(r[k])) errors.push(`${here}: ${k} is ${r[k]}, a figure of at least 0`);
      if (![r.all, r.thermal, r.met].every(isFig)) continue;
      // thermal coal is the exporter's all coal minus its metallurgical coal; one the atlas clamped to 0 has more metallurgical than all coal
      const adds = Math.abs(r.thermal + r.met - r.all) <= 0.002 || (r.thermal === 0 && r.met > r.all);
      if (!adds) errors.push(`${here}: thermal and metallurgical coal do not add up to the coal of the row`);
      if (!(typeof r.share === 'number' && Math.abs(r.share - (r.all > 0 ? Math.min(r.met / r.all, 1) : 0)) <= 5e-4)) errors.push(`${here}: share ${r.share} is not metallurgical coal over all coal (at most 1)`);
    }
  }
  const pr = d.pairs;
  if (pr) {
    const where = `${w} pairs`;
    const groups = pr.groups ?? [];
    if (!Array.isArray(groups) || groups.length === 0) errors.push(`${where}: no group`);
    if (new Set(groups.map((g) => g.s)).size !== groups.length) errors.push(`${where}: the groups must come from distinct sources: one source is never added to another`);
    if (new Set(groups.map((g) => g.id)).size !== groups.length) errors.push(`${where}: the groups must have distinct ids`);
    for (const g of groups) {
      const here = `${where} ${g.id}`;
      source(here, g);
      if (g.id === 'aus') same(here, g.y, inp.aus);
      else same(here, g.y, inp.customs);
      once(here, g.rows ?? [], (r) => r.d);
      sortedBy(here, g.rows ?? [], (r) => at(r.met) + at(r.thermal));
      for (const r of g.rows ?? []) {
        country(here, r.d);
        for (const k of ['met', 'thermal']) if (!orNull(r[k])) errors.push(`${here} ${r.d}: ${k} is ${r[k]}, a figure of at least 0 or null`);
        if (r.met == null && r.thermal == null) errors.push(`${here} ${r.d}: no figure of either kind`);
        if (g.id !== 'aus' && Math.max(at(r.met), at(r.thermal)) < pr.min - 1e-9) errors.push(`${here} ${r.d}: below the ${pr.min} Mt a destination needs to be listed`);
      }
      if (g.check) {
        const c = g.check;
        if (!Number.isInteger(c.within) || c.within < 0 || c.of !== (g.rows ?? []).length || c.within > c.of) errors.push(`${here}: the check counts ${c.within} of ${c.of} markets, the group lists ${(g.rows ?? []).length}`);
        if (typeof c.text !== 'string' || !c.text || !(c.tolerance > 0 && c.tolerance <= 0.1)) errors.push(`${here}: the check needs its sentence and a tolerance`);
      }
    }
    if (JSON.stringify(pr).includes('"total"')) errors.push(`${where}: a key "total": the three groups are three sources and are not added`);
  }
  const po = d.ports;
  if (po) {
    const where = `${w} ports`;
    if (!isYear(po.y)) errors.push(`${where}: y ${po.y} is not a year`);
    same(where, po.y, inp.customs);
    for (const g of po.groups ?? []) {
      const here = `${where} ${g.id}`;
      source(here, g);
      same(here, g.y, inp.customs);
      const rows = g.rows ?? [];
      once(here, rows, (r) => r.p);
      sortedBy(here, rows.filter((r) => !r.other), (r) => r.all);
      if (rows.filter((r) => r.other).length > 1 || rows.findIndex((r) => r.other) > -1 && rows.findIndex((r) => r.other) !== rows.length - 1) errors.push(`${here}: the row of the other districts is one, and the last`);
      for (const r of rows) {
        for (const k of ['met', 'thermal']) if (!orNull(r[k])) errors.push(`${here} ${r.p}: ${k} is ${r[k]}, a figure of at least 0 or null`);
        if (!isFig(r.all)) errors.push(`${here} ${r.p}: all is ${r.all}, a figure of at least 0`);
        else if (orNull(r.met) && orNull(r.thermal) && Math.abs(at(r.met) + at(r.thermal) - r.all) > 0.002) errors.push(`${here} ${r.p}: thermal and metallurgical coal do not add up to the coal of the row`);
        if (r.other && !(Number.isInteger(r.count) && r.count >= 1)) errors.push(`${here} ${r.p}: the other districts need their count`);
      }
    }
    if (po.nsw && !(typeof po.nsw.text === 'string' && po.nsw.text && /^https:\/\//.test(po.nsw.url ?? '') && po.nsw.label)) errors.push(`${where}: nsw needs its sentence, an https address and a label`);
  }
  const rk = d.rank;
  if (rk) {
    const where = `${w} rank`;
    source(where, rk);
    same(where, rk.y, inp.eia);
    const ranks = rk.ranks ?? [];
    if (JSON.stringify(ranks) !== JSON.stringify(['anthracite', 'bituminous', 'subbituminous', 'lignite', 'metallurgical'])) errors.push(`${where}: ranks ${JSON.stringify(ranks)}`);
    for (const k of ['all', ...ranks]) if (!orNull(rk.world?.[k])) errors.push(`${where} world: ${k} is ${rk.world?.[k]}`);
    once(where, rk.rows ?? [], (r) => r.c);
    sortedBy(where, rk.rows ?? [], (r) => r.all);
    for (const r of rk.rows ?? []) {
      const here = `${where} ${r.c}`;
      country(where, r.c);
      if (!isFig(r.all)) errors.push(`${here}: all is ${r.all}, a figure of at least 0`);
      for (const k of ranks) if (!orNull(r[k])) errors.push(`${here}: ${k} is ${r[k]}, a figure of at least 0 or null`);
      if (isFig(r.all) && ranks.every((k) => orNull(r[k])) && !r.n) {
        const sum = ranks.reduce((s, k) => s + at(r[k]), 0);
        if (Math.abs(sum - r.all) > 0.005 * r.all + 0.002) errors.push(`${here}: the ranks do not add up to the production within 0.5%`);
      }
    }
  }
  const g = d.grades;
  if (g) {
    if (!sources.has(g.s)) errors.push(`${w} grades: unknown source "${g.s}"`);
    if (!isYear(g.y) || typeof g.text !== 'string' || !g.text || typeof g.credit !== 'string' || !g.credit) errors.push(`${w} grades: needs a year, its sentence and its credit`);
  }
}

/** The pace files of the grain pages (data/commodities/pace, pipeline/season/pace.py): the weekly inspections of a grain by marketing year. The file's
 * `id` is its name and its `s` a source of the registry; `through` and every `first` are Thursdays (a week ends on a Thursday), `through` is the same
 * in every file; a year's `first` is the first Thursday on or after the first day of the month its code says (so the 1st to the 7th); each `w` is a list
 * of non-negative numbers with at most one decimal, one for each Thursday from `first` to `through` (to the year's last Thursday when the year is done);
 * `done` says whether `through` is on or after that last Thursday; the twelve shares of the months are in [0, 100] and sum to 100 within 0.1. */
function validatePace() {
  const dir = path.join(root, 'commodities', 'pace');
  if (!fs.existsSync(dir)) return;
  const DAY = 86400000;
  const day = (s) => Date.parse(`${s}T00:00:00Z`);
  const thursday = (s) => isoDay(s) && new Date(`${s}T00:00:00Z`).getUTCDay() === 4;
  const throughs = new Set();
  for (const f of fs.readdirSync(dir)) {
    if (!f.endsWith('.json')) continue;
    let d;
    try {
      d = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
    } catch {
      continue; // reported by walk()
    }
    const at = `commodities/pace/${f}`;
    if (d.id !== f.slice(0, -5)) errors.push(`${at}: id ${JSON.stringify(d.id)} is not the file name`);
    if (!sources.has(d.s)) errors.push(`${at}: unknown source "${d.s}"`);
    if (d.u !== 'kt') errors.push(`${at}: u is ${JSON.stringify(d.u)}, expected "kt"`);
    if (d.dp !== 1) errors.push(`${at}: dp is ${JSON.stringify(d.dp)}, expected 1`);
    if (!filled(d.grain)) errors.push(`${at}: no grain`);
    if (!filled(d.listed)) errors.push(`${at}: no listing text`);
    if (!isoDay(d.read)) errors.push(`${at}: read ${JSON.stringify(d.read)} is not an ISO day`);
    if (!thursday(d.through)) {
      errors.push(`${at}: through ${JSON.stringify(d.through)} is not a Thursday`);
      continue;
    }
    throughs.add(d.through);
    if (!Array.isArray(d.my) || d.my.length < 1) {
      errors.push(`${at}: no marketing year`);
      continue;
    }
    let prev = null;
    for (const y of d.my) {
      const w = `${at} ${y.y}`;
      if (!thursday(y.first)) {
        errors.push(`${w}: first ${JSON.stringify(y.first)} is not a Thursday`);
        continue;
      }
      const m = /^(\d{2})(\d{2})$/.exec(y.k ?? '');
      const first = new Date(`${y.first}T00:00:00Z`);
      if (!m || Number(m[2]) !== (Number(m[1]) + 1) % 100 || y.y !== `20${m[1]}/${m[2]}` || first.getUTCFullYear() !== 2000 + Number(m[1])) {
        errors.push(`${w}: the code ${JSON.stringify(y.k)}, the label and the first week do not name the same marketing year`);
        continue;
      }
      if (first.getUTCDate() > 7) errors.push(`${w}: first ${y.first} is not the first Thursday of its month, so not the first Thursday on or after the first day of a marketing year`);
      if (prev !== null && y.first <= prev) errors.push(`${w}: the years are not in order`);
      prev = y.first;
      // the last Thursday of the year: the first Thursday on or after its last day (the day before the first day of the next year)
      const lastDay = Date.UTC(first.getUTCFullYear() + 1, first.getUTCMonth(), 1) - DAY;
      const last = lastDay + ((4 - new Date(lastDay).getUTCDay() + 7) % 7) * DAY;
      const through = day(d.through);
      if (y.done !== through >= last) errors.push(`${w}: done is ${y.done}, but through ${d.through} ${through >= last ? 'is' : 'is not'} on or after the last Thursday of the year`);
      const end = Math.min(last, through);
      const weeks = Math.floor((end - day(y.first)) / (7 * DAY)) + 1;
      if (!Array.isArray(y.w)) {
        errors.push(`${w}: w is not a list`);
        continue;
      }
      if (y.w.length !== weeks) errors.push(`${w}: ${y.w.length} weeks for the ${weeks} Thursdays from ${y.first} to ${new Date(end).toISOString().slice(0, 10)}`);
      if (y.w.some((x) => typeof x !== 'number' || !Number.isFinite(x) || x < 0)) errors.push(`${w}: a week that is not a non-negative number`);
      else if ((decimalsOf(y.w) ?? 9) > 1) errors.push(`${w}: a week with more than one decimal`);
    }
    if (d.months !== undefined) {
      const mo = d.months;
      const v = mo?.v;
      if (!Array.isArray(v) || v.length !== 12 || v.some((x) => typeof x !== 'number' || !(x >= 0 && x <= 100))) errors.push(`${at}: months.v must be twelve values in [0, 100]`);
      else if (Math.abs(v.reduce((a, b) => a + b, 0) - 100) > 0.1) errors.push(`${at}: the twelve shares of months.v sum to ${v.reduce((a, b) => a + b, 0).toFixed(2)}, not 100`);
      if (!Number.isInteger(mo?.from) || !Number.isInteger(mo?.to) || mo.from > mo.to) errors.push(`${at}: months.from and months.to are not years in order`);
      if (!filled(mo?.n)) errors.push(`${at}: months has no note`);
    }
    if (!filled(d.n)) errors.push(`${at}: no note`);
  }
  if (throughs.size > 1) errors.push(`commodities/pace: through is not the same in every file (${[...throughs].join(', ')})`);
}

/** The country profiles: one file per entry of the index (and the EU27 aggregate), and the years of their series (one file). */
function checkCountryProfiles() {
  const dir = path.join(root, 'countries', 'profiles');
  const index = JSON.parse(fs.readFileSync(path.join(root, 'countries', 'index.json'), 'utf8')).map((c) => c.c);
  const expected = new Set([...index, 'EU27']);
  if (fs.existsSync(path.join(root, 'countries', 'profiles.json'))) errors.push('countries/profiles.json: the light index is gone (the site never read it)');
  const years = JSON.parse(fs.readFileSync(path.join(root, 'countries', 'years.json'), 'utf8'));
  for (const [hk, ys] of Object.entries(years)) if (ys.w.length !== ys.y.length || (ys.l && ys.l.length !== ys.y.length)) errors.push(`countries/years.json ${hk}: not one entry per year`);
  const inUnit = (x) => typeof x === 'number' && x >= 0 && x <= 1.0001;
  // the cargoes that customs data probably count twice, by country (freight/caveats.json): the page of that country has one note for all of them
  const twiceOf = new Map();
  const cavFile = path.join(root, 'freight', 'caveats.json');
  for (const e of fs.existsSync(cavFile) ? Object.values(JSON.parse(fs.readFileSync(cavFile, 'utf8'))) : [])
    if (e?.kind === 'counted-twice') twiceOf.set(e.o ?? e.d, [...(twiceOf.get(e.o ?? e.d) ?? []), e]);
  // the passages of the atlas, for those that a line of the freight block names
  const cpFile = path.join(root, 'freight', 'chokepoints.json');
  const chokepointIds = new Set(fs.existsSync(cpFile) ? JSON.parse(fs.readFileSync(cpFile, 'utf8')).map((x) => x.id) : []);
  for (const c of expected) {
    const f = path.join(dir, `${c}.json`);
    if (!fs.existsSync(f)) {
      errors.push(`countries/profiles/${c}.json: missing`);
      continue;
    }
    if (fs.statSync(f).size > 400_000) errors.push(`countries/profiles/${c}.json: ${fs.statSync(f).size} bytes, over 400 kB`);
    const p = JSON.parse(fs.readFileSync(f, 'utf8'));
    const where = `countries/profiles/${c}.json`;
    if (p.c !== c) errors.push(`${where}: c is ${p.c}`);
    if (p.none) {
      if (Object.keys(p).length !== 2) errors.push(`${where}: a territory without data holds c and none only`);
      continue;
    }
    if (p.years) errors.push(`${where}: the years of the series belong in countries/years.json`);
    const doubled = twiceOf.get(c) ?? [];
    if (!!p.twice !== doubled.length > 0) errors.push(`${where}: twice goes with a country that freight/caveats.json names for a cargo counted twice, and with no other`);
    else if (p.twice) {
      const t = p.twice;
      const words = (x) => typeof x === 'string' && x.length > 0;
      if (!words(t.text) || !(Array.isArray(t.notes) && t.notes.length && t.notes.every(words)) || !/^\d{4}-\d\d-\d\d$/.test(t.read ?? '') || doubled.some((e) => e.y !== t.y))
        errors.push(`${where}: twice must have its text, its notes, the day it was read and the year of the entries of freight/caveats.json`);
      const sides = doubled.map((e) => `${e.o != null ? 'exports' : 'imports'} ${e.group}`).sort();
      const rows = Array.isArray(t.rows) ? t.rows : [];
      if (JSON.stringify(rows.map((r) => `${r?.side} ${r?.g}`).sort()) !== JSON.stringify(sides)) errors.push(`${where}: the rows of twice are not the cargoes of freight/caveats.json (${sides.join(', ')})`);
      for (const r of rows) if (!words(r?.label) || !words(r?.k) || !(r.declared > r.once && r.once > 0 && r.theirs > 0 && r.own > 0)) errors.push(`${where}: twice, ${r?.g}: a row has its name, its page and four tonnages, what is counted once below the total`);
    }
    const secs = ['exports', 'imports', 'production', 'consumption', 'reserves', 'stocks', 'capacity'];
    const top10 = new Set();
    for (const sec of secs) {
      for (const e of p[sec] ?? []) {
        if (['exports', 'imports', 'production'].includes(sec) && e.rank != null && e.rank <= 10) top10.add(e.k);
        if (!(e.v > 0)) errors.push(`${where} ${sec} ${e.k}: value ${e.v}`);
        if (e.share != null && !inUnit(e.share)) errors.push(`${where} ${sec} ${e.k}: share ${e.share}`);
        if (e.rank != null && !(Number.isInteger(e.rank) && e.rank >= 1)) errors.push(`${where} ${sec} ${e.k}: rank ${e.rank}`);
        // what is counted once stands on a line of a country whose page says why (`twice`), below the figure of the line; the sentence on a pair stands on the line of a partner
        if (e.once !== undefined && !(p.twice && (e.once?.v ?? e.once?.usd) > 0 && [['v', e.v], ['usd', e.usd]].every(([k, of]) => e.once[k] === undefined || (e.once[k] > 0 && e.once[k] < of))))
          errors.push(`${where} ${sec} ${e.k}: once must hold a tonnage or a value below that of the line, on the page of a country that has the note (twice)`);
        if (e.pair !== undefined && !(typeof e.pair === 'string' && e.pair && ['exports', 'imports'].includes(sec))) errors.push(`${where} ${sec} ${e.k}: pair must be a sentence, on a line of the exports or of the imports`);
        if (e.hk) {
          const ys = years[e.hk];
          if (!ys) errors.push(`${where} ${sec} ${e.k}: series ${e.hk} has no years`);
          else if (e.hv.length !== ys.y.length || (e.hr && e.hr.length !== ys.y.length) || ys.w.length !== ys.y.length) errors.push(`${where} ${sec} ${e.k}: series ${e.hk} is not one value per year`);
          else if (e.hv[e.hv.length - 1] != null && Math.abs(e.hv[e.hv.length - 1] - e.v) > 1e-6 * Math.max(1, e.v) && String(ys.l?.[ys.y.length - 1] ?? ys.y[ys.y.length - 1]) === String(e.y))
            errors.push(`${where} ${sec} ${e.k}: the last year of the series (${e.hv[e.hv.length - 1]}) is not the line (${e.v})`);
        }
      }
    }
    if ((p.top10 ?? 0) !== top10.size) errors.push(`${where}: top10 ${p.top10} but ${top10.size} commodities rank in the top 10 of production, exports or imports`);
    for (const b of p.balance ?? []) {
      for (const side of ['customers', 'suppliers']) {
        const x = b[side];
        if (!x) continue;
        const sum = x.rows.reduce((a, r) => a + r.share, 0);
        if (sum > 1.0005 || x.rows.some((r) => !inUnit(r.share))) errors.push(`${where} ${b.k} ${side}: shares add up to ${sum}`);
        if (!(x.hhi >= 0 && x.hhi <= 10000)) errors.push(`${where} ${b.k} ${side}: Herfindahl index ${x.hhi}`);
      }
      if (b.dep && !(b.dep.v > 0)) errors.push(`${where} ${b.k}: import dependence ${b.dep.v}`);
    }
    for (const side of ['exports', 'imports']) {
      for (const x of [...(p.freight?.[side] ?? []), p.freight?.[`${side}Total`]].filter(Boolean)) {
        for (const v of x.via ?? []) {
          if (!(inUnit(v.low) && inUnit(v.high) && v.low <= v.high + 1e-9)) errors.push(`${where} freight ${side} ${x.g ?? 'total'} ${v.id}: at least ${v.low}, up to ${v.high}`);
          if (v.capped && v.high !== v.low) errors.push(`${where} freight ${side} ${x.g ?? 'total'} ${v.id}: no "up to" is printed where the passage page caps it`);
        }
        // the passages named without a share: known ones, each once, and none that the list above has
        const may = x.viaMay ?? [];
        if (x.viaMay && !may.length) errors.push(`${where} freight ${side} ${x.g ?? 'total'}: viaMay is empty`);
        for (const id of may) if (!chokepointIds.has(id) || may.indexOf(id) !== may.lastIndexOf(id) || (x.via ?? []).some((v) => v.id === id)) errors.push(`${where} freight ${side} ${x.g ?? 'total'}: viaMay ${id}`);
        for (const pt of x.ports ?? []) if (!inUnit(pt.share)) errors.push(`${where} freight ${side} ${x.g}: port ${pt.name} share ${pt.share}`);
      }
      const bk = p.basket?.[side];
      if (bk && (bk.rows.length > 10 || bk.rows.some((r) => !inUnit(r.share)) || bk.rows.reduce((a, r) => a + r.share, 0) > 1.001)) errors.push(`${where} basket ${side}: shares out of bounds`);
    }
  }
  for (const f of fs.readdirSync(dir)) if (!expected.has(f.replace(/\.json$/, ''))) errors.push(`countries/profiles/${f}: not an entry of the country index`);
}

/** Ranges and country codes, in every file but the status files and the price files. */
function checkRanges() {
  const read = (rel) => {
    try {
      return JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
    } catch {
      return [];
    }
  };
  const codes = new Set([...read('countries/index.json'), ...read('countries/places.json')].map((x) => x?.c).filter(Boolean));
  const lastYear = new Date().getUTCFullYear() + 2;
  const onGlobe = (lon, lat) => Number.isFinite(lon) && Number.isFinite(lat) && Math.abs(lon) <= 180 && Math.abs(lat) <= 90;
  const positions = (c, out) => {
    if (Array.isArray(c) && typeof c[0] === 'number') out.push(c);
    else if (Array.isArray(c)) c.forEach((x) => positions(x, out));
    return out;
  };
  const visit = (o, rel, trail, n) => {
    if (n.bad > 5) return; // five findings per file are enough to find the fault
    if (Array.isArray(o)) return o.forEach((x, i) => visit(x, rel, `${trail}[${i}]`, n));
    if (!o || typeof o !== 'object') return;
    const err = (m) => {
      n.bad++;
      errors.push(`${rel}: ${m} at ${trail}`);
    };
    if (typeof o.type === 'string' && Array.isArray(o.coordinates)) {
      // a line that crosses the antimeridian keeps going past 180 degrees, so that the map draws it in one piece
      const wrap = /LineString$/.test(o.type) ? 360 : 180;
      const bad = positions(o.coordinates, []).find((p) => !onGlobe(Math.abs(p[0]) <= wrap ? 0 : p[0], p[1]));
      if (bad) err(`coordinates [${bad[0]}, ${bad[1]}] are not a longitude and a latitude`);
    }
    const lon = o.lon ?? o.lng;
    if (typeof o.lat === 'number' && typeof lon === 'number' && !onGlobe(lon, o.lat)) err(`lat ${o.lat}, lon ${lon} are not on the globe`);
    for (const k of ['share', 'estShare', 'shareDest'])
      if (typeof o[k] === 'number' && !(o[k] >= 0 && o[k] <= 1)) err(`${k} ${o[k]} is not between 0 and 1`);
    if (typeof o.y === 'number' && !(Number.isInteger(o.y) && o.y >= 1950 && o.y <= lastYear)) err(`year ${o.y} is not plausible`);
    if (typeof o.c === 'string' && /^[A-Z]{3}$/.test(o.c) && codes.size && !codes.has(o.c)) err(`country code "${o.c}" is not in countries/index.json or places.json`);
    for (const [k, v] of Object.entries(o)) if (v && typeof v === 'object') visit(v, rel, `${trail}.${k}`, n);
  };
  const walkRanges = (dir) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, e.name);
      const rel = path.relative(root, p).split(path.sep).join('/');
      if (e.isDirectory()) {
        if (rel !== '_status' && rel !== 'prices') walkRanges(p);
      } else if (/\.(geo)?json$/.test(e.name) && rel !== 'sources.json') {
        let doc;
        try {
          doc = JSON.parse(fs.readFileSync(p, 'utf8'));
        } catch {
          continue; // reported by check()
        }
        visit(doc, rel, '$', { bad: 0 });
      }
    }
  };
  walkRanges(root);
}

walk(root);
checkRegistry();
checkRanges();
checkCountryProfiles();
checkChokepoints();
checkPortTraffic();
checkCommodityTables();
checkCommodityMonthly();
checkProducts();
checkCoalBlocks();
validatePace();
checkPrices();
checkReference();
checkPriceTools();
checkFxRates();
validateFreight(root, errors);
validatePorts(root, errors);
validateCoverage(root, errors);
validateLabels(root, errors);
const infraWarnings = [];
await validateInfra(root, errors, infraWarnings);
validateWpi(root, errors, infraWarnings);
validateOwners(root, errors);
if (infraWarnings.length) console.warn(summariseWarnings(infraWarnings));
if (errors.length) {
  console.error(errors.slice(0, 50).join('\n'));
  console.error(`\n${errors.length} data error(s) in ${files} files`);
  process.exit(1);
}
console.log(`data OK: ${files} files`);
