/**
 * Before-and-after guard of a data update: compares each data file the job changed with its version in the last
 * commit, and refuses the update (exit 1) when a rebuild looks broken rather than new:
 *  - a table lost more than a tenth of its rows (any list of 10 or more entries, counted per place in the file: the
 *    lines of a country table, the features of a GeoJSON file, the entries of an index). One family is judged in two
 *    steps: the country profiles (data/countries/profiles/). Per file only the lists of rows themselves are held
 *    (`$.exports`, `$.balance`, `$.basket.exports.rows`: a place with no `[]`), as everywhere. What the rows hold (a
 *    place with `[]`: `$.exports[].hv`, the histories of the rows) is not judged per file: a source that revises one
 *    row to zero takes that row out of a profile, and its whole history with it, which in a profile of a few rows is
 *    more than a tenth of the histories and would discard the whole monthly update (16 December 2026: the December
 *    edition of the PSD file, one row of Ethiopia). The row that leaves is judged by the list of rows. Instead each
 *    nested place is judged once over the folder (compareProfileFolder): the sum of its entries over all the profiles
 *    of the last commit against the sum over all the profiles of the working tree, so that histories cut short or
 *    dropped across the board are still refused. Every other family keeps the row rule per file and per place,
 *    nested places included: in a lane file or a commodity page a sub-table that vanishes among a few is what the
 *    summed count catches,
 *  - a file shrank to less than half its size (files of 1 kB or more),
 *  - a folder lost more than a tenth of its files (folders of 10 or more files),
 *  - a price series (data/prices/<id>.json) whose shape broke: its frequency changed, its days are not one per value
 *    in increasing order, or a value of the last commit is gone (a hole, or a series that ends earlier),
 *  - a price series in a price or index unit whose value at its previous last date was revised by more than half, or,
 *    for a daily or monthly series, whose new values move in one step by more than the series itself has ever moved
 *    in one step (a change of unit, a wrong column). The range is ×0.5 to ×1.5 for a quiet series, widened to the
 *    largest one-period move of the series' history raised to the power SCALE_POWER, and never wider than ×1/5 to ×5,
 *    so a value ten times too large or too small is always refused. Only steps between strictly positive values are
 *    tested. A series whose unit is a deviation (data/prices/index.json: it crosses zero, and its past months can be
 *    revised) is checked on its shape only. Annual series are left out of the step test: a yearly price can halve
 *    (lithium). The replay of the published history is in docs/UPDATING.md.
 *  - a weekly port traffic file (data/freight/port-traffic/<port id>.json), which only grows: fewer weeks than in the last
 *    commit, a first week that moved, a last day of data that went back, or a week older than the weekly job re-reads (more
 *    than PORT_DEEP_WEEKS before the last week of the last commit) that is not the same, is refused; so is a port file that
 *    is gone. index.json of that folder lists the ports not read yet and those with no rows: its lists shrink as ports are
 *    read, so they are not held to the row rule. A first load or a reading in full by hand (`--full`) is accepted the way
 *    any real move is (DATA_GUARD=off).
 *  - a file of a series that only grows (GROWING, the table of folders: data/commodities/pace/<page>.json today): an array of the table that is shorter than in the
 *    last commit for the same item (a marketing year's weeks), a date of the table that went back (`through`), an item that is gone, or a file that is gone, is
 *    refused. A revision of the source changes values and never the number of weeks, so a legitimate revision does not fire the rule; a rule on the total of a
 *    year is not made, because a revision could then discard the whole weekly update. A folder is added to the table by one line.
 *  - a monthly customs file (data/freight/lanes-monthly/<group>.json), for its lane series only: a series that matches a lane of the
 *    working tree's data/freight/lanes/<group>.json (in the right direction: the reporter is the destination for an import, the origin for
 *    an export) and was in the last commit's file must still be there with at least as many leading months, `from` must not move, and
 *    the file's `to` must not go back. A series of a bloc (the European Union: the origins of the moment, which come and go) and a series
 *    whose lane left the lane file may go; a revised value, a new month and a changed `base` (the base year follows the lane file) are not
 *    refused. The totals of foreign and domestic exports of the base year on the reporter of the United States' exports (`foreign`) may change
 *    with a reading of the Bureau's file of December, but may not vanish while the base year and the base-year sums of the series that both
 *    versions hold are unchanged. The generic rules above still apply to these files.
 *  - the coverage file (data/coverage.json) when a page lost a block that the floor file lists
 *    (pipeline/commodities/coverage_floor.json), unless the last commit already lacked it: a loss accepted by hand is
 *    refused once. This is the one rule that reads a hand-typed file, so it sits here, where "accept large moves"
 *    overrides it, and not in validate-data.mjs, which has no override.
 * The status files (data/_status) are not compared: they are rewritten on every run.
 *
 *    node web/scripts/guard-data.mjs            compare the working tree with HEAD (run by the update jobs)
 *    node web/scripts/guard-data.mjs <path>...  the same, for the files under these paths only (the paths a job owns)
 *
 * A real move that the guard refuses is accepted by running the workflow by hand with "accept large moves"
 * (DATA_GUARD=off in the environment): docs/UPDATING.md. Without git, or without a HEAD, the guard says so and passes.
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROW_LOSS = 0.1;
export const MIN_ROWS = 10;
export const SHRINK = 0.5;
export const MIN_BYTES = 1024;
export const PRICE_MOVE = 0.5;
export const SCALE_POWER = 3;
export const MAX_RATIO = 5;
export const PORT_TRAFFIC_DIR = 'freight/port-traffic';
export const PORT_DEEP_WEEKS = 52; // pipeline/freight/portwatch_ports.py DEEP_WEEKS: the weeks before the last one that a run reads again
export const LANES_MONTHLY_DIR = 'freight/lanes-monthly';
export const MONTHLY_BLOCS = ['EU27']; // a reporter that is a bloc: the origins of its series are the largest of the moment, and change
/**
 * The series that only grow: {folder under data/: rule}. A rule says where a file keeps its arrays: `items` the name of the list of sub-documents that hold them
 * (absent: the arrays are in the document itself), `id` the field that names a sub-document, `label` the field its message calls it by, `arrays` the names of
 * the arrays that may not get shorter, `date` the field of a date that may not go back.
 */
export const GROWING = {
  'commodities/pace': { date: 'through', items: 'my', id: 'k', label: 'y', arrays: ['w'] },
};
export const PROFILE_DIR = 'countries/profiles';
export const COVERAGE_FILE = 'data/coverage.json';
export const COVERAGE_FLOOR = 'pipeline/commodities/coverage_floor.json';

/** {place in the file: number of entries} of every list of the document (indices left out of the place). */
export function rowCounts(doc) {
  const out = new Map();
  const visit = (o, place) => {
    if (Array.isArray(o)) {
      out.set(place, (out.get(place) ?? 0) + o.length);
      for (const x of o) if (x && typeof x === 'object') visit(x, `${place}[]`);
    } else if (o && typeof o === 'object') {
      for (const [k, v] of Object.entries(o)) visit(v, `${place}.${k}`);
    }
  };
  visit(doc, '$');
  return out;
}

const PROFILE_FILE = new RegExp(`^${PROFILE_DIR}/[^/]+\\.json$`); // a path under data/

/** Whether a path under data/ is a country profile (the family whose nested lists are judged over the folder). */
export const isProfile = (rel) => PROFILE_FILE.test(rel);

/** A place of rowCounts that is inside the rows of a list (`$.exports[].hv`), not a list of rows itself. */
const isNested = (place) => place.includes('[]');

const lastIndex = (v) => {
  for (let i = v.length - 1; i >= 0; i--) if (typeof v[i] === 'number') return i;
  return -1;
};

/** Index in a packed series of the period `at` ('YYYY-MM', 'YYYY' or a day number), or -1. */
function indexOf(series, at) {
  if (series.freq === 'D') return Array.isArray(series.d) ? series.d.indexOf(at) : -1;
  const [y0, m0] = String(series.start).split('-').map(Number);
  const [y1, m1] = String(at).split('-').map(Number);
  return series.freq === 'M' ? (y1 - y0) * 12 + (m1 - m0) : y1 - y0;
}

/** Period of index i of a packed series. */
function periodOf(series, i) {
  if (series.freq === 'D') return series.d[i];
  const [y0, m0] = String(series.start).split('-').map(Number);
  if (series.freq === 'M') {
    const m = m0 - 1 + i;
    return `${y0 + Math.floor(m / 12)}-${String((m % 12) + 1).padStart(2, '0')}`;
  }
  return String(y0 + i);
}

/** Period of index i as written in a message (a day as YYYY-MM-DD). */
const labelOf = (series, i) => (series.freq === 'D' ? new Date(series.d[i] * 864e5).toISOString().slice(0, 10) : periodOf(series, i));

const moved = (a, b) => Math.abs(b - a) > PRICE_MOVE * Math.abs(a);

/** A unit measured from zero (a deviation from trend or from average): its moves are not proportional to its level. */
export const isDeviation = (unit) => /deviation/i.test(unit ?? '');

/** Largest |log ratio| between consecutive strictly positive values of a packed series: its own scale of moves. */
export function largestStep(v) {
  let prev = null;
  let m = 0;
  for (const x of v) {
    if (typeof x !== 'number') continue;
    if (prev > 0 && x > 0) m = Math.max(m, Math.abs(Math.log(x / prev)));
    prev = x;
  }
  return m;
}

/** Range [lo, hi] of the ratio a value may move by in one step, after a history whose largest step is `scale`. */
export function stepRange(scale) {
  const hi = Math.min(MAX_RATIO, Math.max(1 + PRICE_MOVE, Math.exp(SCALE_POWER * scale)));
  const lo = Math.max(1 / MAX_RATIO, Math.min(1 - PRICE_MOVE, Math.exp(-SCALE_POWER * scale)));
  return [lo, hi];
}

/**
 * Shape problems of a price series between two versions: frequency, days, values of the last commit that are gone. A 0 of the last commit
 * is not a value that is gone, in a series that is not a deviation, when a later value of the last commit is not 0: the World Bank's sheet
 * of prices writes 0 where it has no quotation (build_prices.py reads it as a missing value), and a price is never 0; a deviation series
 * is 0 at times, and its zero is a value. The zeros at the end of a series are counted like any value, so that this rule never lets a
 * series lose its last months. The rule holds because no price series of the atlas carries a true zero: a series that can be 0 without
 * being a deviation (a share, a spread) has to join the exception when it is added.
 */
function compareShape(rel, before, after, unit) {
  if (before.freq !== after.freq) return [`${rel}: the frequency changed from ${before.freq} to ${after.freq}`];
  if (before.freq === 'D' && (!Array.isArray(after.d) || after.d.length !== after.v.length || after.d.some((d, i) => i > 0 && !(d > after.d[i - 1]))))
    return [`${rel}: the days are no longer one per value in increasing order`];
  const have = new Set();
  after.v.forEach((x, i) => typeof x === 'number' && have.add(periodOf(after, i)));
  const lost = [];
  // the place of the last value of the last commit that is not 0: a zero before it is a month without a quotation, a zero after it is the end of the series
  const lastValue = before.v.reduce((k, x, i) => (typeof x === 'number' && x !== 0 ? i : k), -1);
  const noQuotation = (x, i) => x === 0 && i < lastValue && !isDeviation(unit);
  before.v.forEach((x, i) => typeof x === 'number' && !noQuotation(x, i) && !have.has(periodOf(before, i)) && lost.push(labelOf(before, i)));
  return lost.length ? [`${rel}: ${lost.length} value(s) of the last commit are missing (from ${lost[0]} to ${lost.at(-1)})`] : [];
}

/** Problems of a price series file between two versions (packed {freq, start|d, v}); `unit` from data/prices/index.json. */
export function comparePrice(rel, before, after, unit) {
  if (!Array.isArray(before?.v) || !Array.isArray(after?.v)) return [];
  const out = compareShape(rel, before, after, unit);
  if (out.length || isDeviation(unit)) return out;
  const i0 = lastIndex(before.v);
  const i1 = lastIndex(after.v);
  if (i0 < 0 || i1 < 0) return out;
  const at = periodOf(before, i0);
  const j = indexOf(after, at);
  const old = before.v[i0];
  if (j < 0 || j >= after.v.length) return out;
  if (typeof after.v[j] === 'number' && old > 0 && after.v[j] > 0 && moved(old, after.v[j]))
    out.push(`${rel}: the value of ${labelOf(before, i0)} was revised from ${old} to ${after.v[j]}, by more than half (a change of unit or column?)`);
  if (after.freq === 'A') return out;
  const [lo, hi] = stepRange(largestStep(before.v));
  let prev = old;
  let from = labelOf(before, i0);
  for (let i = j + 1; i <= i1; i++) {
    const x = after.v[i];
    if (typeof x !== 'number') continue;
    if (prev > 0 && x > 0 && (x / prev > hi || x / prev < lo)) {
      out.push(`${rel}: the value moved from ${prev} (${from}) to ${x} (${labelOf(after, i)}), outside ×${lo.toFixed(2)} to ×${hi.toFixed(2)}, the range of one step of this series`);
      break;
    }
    prev = x;
    from = labelOf(after, i);
  }
  return out;
}

/** Problems between two versions of one data file (texts); `rel` is its path under data/, `units` {series id: unit}, `lanes` the lane keys (laneKeys) of the
 *  lane file of a monthly customs file's group. */
export function compareFile(rel, beforeText, afterText, units = new Map(), lanes = null) {
  const out = [];
  const b = Buffer.byteLength(beforeText);
  const a = Buffer.byteLength(afterText);
  if (b >= MIN_BYTES && a < SHRINK * b) out.push(`${rel}: the file shrank from ${b} to ${a} bytes, to less than half`);
  let before;
  let after;
  try {
    before = JSON.parse(beforeText);
    after = JSON.parse(afterText);
  } catch {
    return out; // a file that does not parse is the validator's finding
  }
  const rb = rowCounts(before);
  const ra = rowCounts(after);
  // the lists of freight/port-traffic/index.json (the ports not read yet, those with no rows) shrink as the ports are read
  // the nested places of a country profile are judged over the folder (compareProfileFolder), not file by file
  if (rel !== `${PORT_TRAFFIC_DIR}/index.json`)
    for (const [place, n] of rb) {
      if (isProfile(rel) && isNested(place)) continue;
      const m = ra.get(place) ?? 0;
      if (n >= MIN_ROWS && m < (1 - ROW_LOSS) * n) out.push(`${rel}: ${place} lost ${n - m} of its ${n} rows, more than a tenth`);
    }
  if (PORT_FILE.test(rel)) out.push(...comparePortTraffic(rel, before, after));
  if (growingRule(rel)) out.push(...compareGrowing(rel, before, after, growingRule(rel)));
  if (monthlyGroup(rel)) out.push(...compareLanesMonthly(rel, before, after, lanes));
  if (/^prices\/[^/]+\.json$/.test(rel) && !/\/(index|figures)\.json$/.test(rel))
    out.push(...comparePrice(rel, before, after, units.get(path.posix.basename(rel, '.json'))));
  return out;
}

/** {page: {block: cell}} of a data/coverage.json text, or null when it does not read as one. */
function coverageCells(text) {
  try {
    const doc = JSON.parse(text);
    return Object.fromEntries(doc.pages.map((p) => [p.id, p.cells]));
  } catch {
    return null;
  }
}

/**
 * Problems of a rebuilt coverage file against the floor ({"version": 1, "present": {page: [blocks]}}): a block the floor
 * lists that the new file no longer shows as present. A block the last commit's file already lacked is not reported
 * again (a loss accepted by hand, until the floor is lowered). Texts that do not read give no finding: the shape is
 * the validator's.
 */
export function compareCoverage(afterText, floorText, beforeText = null) {
  const after = coverageCells(afterText);
  let floor;
  try {
    floor = JSON.parse(floorText).present;
  } catch {
    return [];
  }
  if (!after || !floor || typeof floor !== 'object') return [];
  const before = beforeText == null ? null : coverageCells(beforeText);
  const out = [];
  for (const [page, blocks] of Object.entries(floor))
    for (const block of blocks) {
      if (after[page]?.[block] === 'p') continue;
      if (before && before[page]?.[block] !== 'p') continue;
      out.push(`${COVERAGE_FILE}: page ${page} lost the block ${block} that ${COVERAGE_FLOOR} lists`);
    }
  return out;
}

const PORT_FILE = new RegExp(`^${PORT_TRAFFIC_DIR}/(port|fso)\\d+\\.json$`); // a path under data/
const PORT_ARRAYS = ['calls', 'exports', 'imports'].flatMap((k) => ['tanker', 'dry', 'container', 'other'].map((t) => [k, t]));
const weeksOf = (d) => (Array.isArray(d?.calls?.tanker) ? d.calls.tanker.length : null);

/** Problems of a weekly port traffic file between two versions: it only grows (more weeks, the same first week, a last day of
 *  data that does not go back) and the weeks that a run does not read again are the same. Documents that are not port files
 *  give no finding: the shape is the validator's. */
export function comparePortTraffic(rel, before, after) {
  const nb = weeksOf(before);
  const na = weeksOf(after);
  if (nb === null || na === null) return [];
  const out = [];
  if (after.start !== before.start) out.push(`${rel}: the first week moved from ${before.start} to ${after.start}`);
  const short = PORT_ARRAYS.filter(([k, t]) => !Array.isArray(after[k]?.[t]) || after[k][t].length < nb);
  if (na < nb || short.length) out.push(`${rel}: lost weeks (${nb} before, ${na} now): a weekly file only grows`);
  if (typeof before.y === 'string' && typeof after.y === 'string' && after.y < before.y)
    out.push(`${rel}: the last day of data went back from ${before.y} to ${after.y}`);
  if (after.start === before.start) {
    const fixed = Math.max(0, nb - PORT_DEEP_WEEKS - 1);
    for (const [k, t] of PORT_ARRAYS) {
      const a = before[k]?.[t];
      const b = after[k]?.[t];
      if (!Array.isArray(a) || !Array.isArray(b)) continue;
      const i = a.slice(0, fixed).findIndex((v, j) => v !== b[j]);
      if (i >= 0) {
        out.push(`${rel}: week ${i + 1} (${k} ${t}) is older than the ${PORT_DEEP_WEEKS} weeks a run reads again and was rewritten`);
        break;
      }
    }
  }
  return out;
}

/** The rule of GROWING for a path under data/ (a .json file directly in one of its folders), or null. */
export const growingRule = (rel) => {
  const dir = path.posix.dirname(rel);
  return rel.endsWith('.json') && Object.hasOwn(GROWING, dir) ? GROWING[dir] : null;
};

/**
 * Problems of a file of a series that only grows between two versions, by the rule of its folder (GROWING): the date that went back, an item of the last commit
 * that is gone, an array that is shorter. `after` null is a file that was removed. Documents that do not have the shape of the rule give no finding: the shape is
 * the validator's.
 */
export function compareGrowing(rel, before, after, rule) {
  if (after === null) return [`${rel}: the file was removed (a series only grows)`];
  const out = [];
  const d = rule.date;
  if (d && typeof before?.[d] === 'string' && typeof after?.[d] === 'string' && after[d] < before[d]) out.push(`${rel}: ${d} went back from ${before[d]} to ${after[d]}`);
  const holders = (doc) => (rule.items ? (Array.isArray(doc?.[rule.items]) ? doc[rule.items] : null) : [doc]);
  const was = holders(before);
  const now = holders(after);
  if (was === null) return out;
  if (now === null) return [...out, `${rel}: ${rule.items} is gone (a series only grows)`];
  const byId = new Map(now.map((h) => [rule.id ? h?.[rule.id] : '', h]));
  for (const b of was) {
    const key = rule.id ? b?.[rule.id] : '';
    const name = rule.id ? `${rule.label ? (b?.[rule.label] ?? key) : key}` : 'the series';
    const a = byId.get(key);
    if (!a) {
      out.push(`${rel}: ${name} of the last commit is gone (a series only grows)`);
      continue;
    }
    for (const array of rule.arrays) {
      if (!Array.isArray(b?.[array])) continue;
      const n = Array.isArray(a[array]) ? a[array].length : 0;
      if (n < b[array].length) out.push(`${rel}: ${name}: ${array} has ${n} values, ${b[array].length} in the last commit (a series only grows)`);
    }
  }
  return out;
}

const LANES_MONTHLY_FILE = new RegExp(`^${LANES_MONTHLY_DIR}/([^/]+)\\.json$`); // a path under data/

/** The group of a path under data/ that is a monthly customs file of a group (not index.json), or null. */
const monthlyGroup = (rel) => {
  const m = LANES_MONTHLY_FILE.exec(rel);
  return m && m[1] !== 'index' ? m[1] : null;
};

/** {"origin>destination"} of the lanes of a lane file (main or history, the sets the monthly builder writes series for), or null when the file is not a lane file. */
export function laneKeys(laneDoc) {
  if (!Array.isArray(laneDoc?.lanes)) return null;
  return new Set(laneDoc.lanes.filter((l) => l.set === 'main' || l.set === 'history').map((l) => `${l.o}>${l.d}`));
}

/** The lane (origin>destination) that a series stands for: an import (`f` M) has the destination as its reporter, an export (`f` X) the origin. */
const laneOfSeries = (s) => (s.f === 'M' ? `${s.p}>${s.r}` : s.f === 'X' ? `${s.r}>${s.p}` : null);

/**
 * Problems of a monthly customs file between two versions, for the lane series only (see the header): `from` that moved, a `to` that went
 * back, and a series of the last commit that matches a lane of `lanes` (a Set from laneKeys; null when the lane file is not known: only `from` and `to`
 * are held) and is gone or has fewer leading months. `after` null is a file that was removed. Documents that are not group files (index.json)
 * give no finding.
 */
export function compareLanesMonthly(rel, before, after, lanes) {
  if (!Array.isArray(before?.series)) return [];
  const mine = (before.series ?? []).filter((s) => !MONTHLY_BLOCS.includes(s.r) && lanes?.has(laneOfSeries(s)));
  if (after === null) return mine.length ? [`${rel}: the file was removed with ${mine.length} lane series that are still lanes of the lane file`] : [];
  if (!Array.isArray(after?.series)) return [];
  const out = [];
  if (after.from !== before.from) out.push(`${rel}: the first month moved from ${before.from} to ${after.from}`);
  if (typeof before.to === 'string' && typeof after.to === 'string' && after.to < before.to) out.push(`${rel}: the last month went back from ${before.to} to ${after.to}`);
  const now = new Map(after.series.map((s) => [`${s.r}|${s.f}|${s.p}`, s]));
  const name = (s) => `${s.r} from ${s.p}`;
  const lost = [];
  const shorter = [];
  for (const b of mine) {
    const a = now.get(`${b.r}|${b.f}|${b.p}`);
    if (!a) lost.push(name(b));
    else if (!Array.isArray(a.v) || !Array.isArray(b.v) || a.v.length < b.v.length) shorter.push(`${name(b)} (${b.v?.length} months before, ${a.v?.length ?? 0} now)`);
  }
  if (lost.length) out.push(`${rel}: ${lost.length} lane series of the last commit are gone, though their lanes are still in the lane file (${lost.slice(0, 3).join(', ')}${lost.length > 3 ? ', ...' : ''})`);
  if (shorter.length) out.push(`${rel}: ${shorter.length} lane series have fewer leading months than in the last commit (${shorter.slice(0, 3).join(', ')}${shorter.length > 3 ? ', ...' : ''})`);
  // The totals of the Bureau's foreign and domestic exports of the base year (`foreign` on the reporter of the United States' exports) move only when the base
  // year moves or the Bureau's file of December is read again, and that reading moves the base-year sums (`b`) of the series as well: a rebuild that drops the
  // field while the base year and every base-year sum that the two versions share are unchanged lost it, it was not revised away.
  const exporter = (doc) => (Array.isArray(doc.reporters) ? doc.reporters : []).find((r) => r?.r === 'USA' && r?.f === 'X');
  if (exporter(before)?.foreign !== undefined && exporter(after) && exporter(after).foreign === undefined && after.base === before.base) {
    const sums = (before.series ?? [])
      .filter((s) => s.r === 'USA' && s.f === 'X' && typeof s.b === 'number')
      .map((s) => [s, now.get(`${s.r}|${s.f}|${s.p}`)])
      .filter(([, a]) => typeof a?.b === 'number');
    if (sums.length && sums.every(([s, a]) => a.b === s.b))
      out.push(`${rel}: the totals of foreign and domestic exports of the base year (foreign, on the United States' exports) are gone, though the base year and the base-year sums of its series are the ones of the last commit`);
  }
  return out;
}

/** Problems of the files that left a folder: {folder: [count before, count after]}. */
export function compareFolders(counts) {
  const out = [];
  for (const [dir, [n, m]] of Object.entries(counts))
    if (n >= MIN_ROWS && m < (1 - ROW_LOSS) * n) out.push(`${dir}/: ${n - m} of its ${n} files were removed, more than a tenth`);
  return out;
}

/** {place: number of entries} of the nested places (inside the rows of a list) of a profile's text; null when it does not parse. */
function nestedCounts(text) {
  if (text === null) return new Map();
  try {
    return new Map([...rowCounts(JSON.parse(text))].filter(([place]) => isNested(place)));
  } catch {
    return null; // a file that does not parse is the validator's finding
  }
}

/**
 * Problems of the nested places of the country profiles, judged ONCE over the folder (see the header): `changed` is
 * [{before, after}] of the profiles the job changed, as texts (`before` null for a file that is new, `after` null for a
 * file that was removed); `kept` is {place: entries} summed over the profiles that did not change, which count on both
 * sides. A nested place that held MIN_ROWS entries or more over the folder and lost more than ROW_LOSS of them is refused.
 */
export function compareProfileFolder(changed, kept = new Map()) {
  const was = new Map(kept);
  const now = new Map(kept);
  for (const { before, after } of changed) {
    const b = nestedCounts(before);
    const a = nestedCounts(after);
    if (b === null || a === null) continue;
    for (const [place, k] of b) was.set(place, (was.get(place) ?? 0) + k);
    for (const [place, k] of a) now.set(place, (now.get(place) ?? 0) + k);
  }
  const out = [];
  for (const [place, n] of was) {
    const m = now.get(place) ?? 0;
    if (n >= MIN_ROWS && m < (1 - ROW_LOSS) * n) out.push(`${PROFILE_DIR}/: ${place} lost ${n - m} of its ${n} rows over the folder's files, more than a tenth`);
  }
  return out;
}

function git(args, cwd) {
  return execFileSync('git', args, { cwd, encoding: 'utf8', maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'ignore'] });
}

/** {series id: unit} of data/prices/index.json, from the working tree or else from HEAD (empty when neither reads). */
function priceUnits(repo) {
  const rel = 'data/prices/index.json';
  for (const read of [() => fs.readFileSync(path.join(repo, rel), 'utf8'), () => git(['show', `HEAD:${rel}`], repo)]) {
    try {
      const doc = JSON.parse(read());
      const list = Array.isArray(doc) ? doc : (doc.series ?? []);
      return new Map(list.map((s) => [s.id, s.unit]));
    } catch {
      // try the next version
    }
  }
  return new Map();
}

/** The lane keys of the working tree's lane file of a monthly customs file (a path under data/), or null when the file is not one or the lane file does not read. */
function lanesOf(repo, rel) {
  const group = monthlyGroup(rel);
  if (!group) return null;
  try {
    return laneKeys(JSON.parse(fs.readFileSync(path.join(repo, 'data/freight/lanes', `${group}.json`), 'utf8')));
  } catch {
    return null;
  }
}

/** {place: entries} of the nested places summed over the country profiles that are not in `changed` (paths from the repository root): the files that count on both sides. */
function keptProfileCounts(repo, changed) {
  const dir = `data/${PROFILE_DIR}`;
  let tracked = [];
  try {
    tracked = git(['ls-tree', '--name-only', 'HEAD', `${dir}/`], repo).split('\n').filter(Boolean);
  } catch {
    // no such folder in the last commit
  }
  const present = fs.existsSync(path.join(repo, dir)) ? fs.readdirSync(path.join(repo, dir)).map((n) => `${dir}/${n}`) : [];
  const kept = new Map();
  for (const f of new Set([...tracked, ...present])) {
    if (changed.has(f) || !isProfile(f.slice('data/'.length))) continue;
    let text = null;
    try {
      text = fs.readFileSync(path.join(repo, f), 'utf8');
    } catch {
      try {
        text = git(['show', `HEAD:${f}`], repo);
      } catch {
        continue;
      }
    }
    for (const [place, k] of nestedCounts(text) ?? []) kept.set(place, (kept.get(place) ?? 0) + k);
  }
  return kept;
}

/** Compare the data/ folder of the working tree at `repo` (or the part of it under `paths`) with HEAD; returns the list of problems. */
export function guardRepo(repo, paths = []) {
  try {
    git(['rev-parse', '--verify', 'HEAD'], repo);
  } catch {
    console.log('data guard: no git history here, nothing to compare');
    return [];
  }
  const changed = git(['diff', '--name-only', '--no-renames', 'HEAD', '--', ...(paths.length ? paths : ['data'])], repo)
    .split('\n')
    .filter((f) => f.startsWith('data/'));
  const units = priceUnits(repo);
  const problems = [];
  const folders = {};
  const profiles = []; // the changed country profiles, each read from the last commit once: {before, after} for compareProfileFolder
  const profilePaths = new Set();
  for (const f of changed) {
    if (f.startsWith('data/_status/') || !/\.(json|geojson)$/.test(f)) continue;
    const rel = f.slice('data/'.length);
    const dir = path.posix.dirname(f);
    if (!fs.existsSync(path.join(repo, f))) {
      if (isProfile(rel)) {
        let was = null;
        try {
          was = git(['show', `HEAD:${f}`], repo);
        } catch {
          // not in the last commit either
        }
        profiles.push({ before: was, after: null });
        profilePaths.add(f);
      }
      if (PORT_FILE.test(rel)) problems.push(`${rel}: the port file was removed (weekly files only grow)`);
      if (growingRule(rel)) problems.push(...compareGrowing(rel, null, null, growingRule(rel)));
      if (monthlyGroup(rel)) {
        try {
          problems.push(...compareLanesMonthly(rel, JSON.parse(git(['show', `HEAD:${f}`], repo)), null, lanesOf(repo, rel)));
        } catch {
          // a file that did not read in the last commit: nothing to hold
        }
      }
      if (!folders[dir]) {
        const n = git(['ls-tree', '--name-only', 'HEAD', `${dir}/`], repo).split('\n').filter(Boolean).length;
        const m = fs.existsSync(path.join(repo, dir)) ? fs.readdirSync(path.join(repo, dir)).length : 0;
        folders[dir] = [n, m];
      }
      continue;
    }
    let before = null;
    try {
      before = git(['show', `HEAD:${f}`], repo);
    } catch {
      // a new file: nothing to compare with, except the floor
    }
    const after = fs.readFileSync(path.join(repo, f), 'utf8');
    if (f === COVERAGE_FILE) {
      const floor = path.join(repo, COVERAGE_FLOOR);
      if (fs.existsSync(floor)) problems.push(...compareCoverage(after, fs.readFileSync(floor, 'utf8'), before));
    }
    if (isProfile(rel)) {
      profiles.push({ before, after });
      profilePaths.add(f);
    }
    if (before !== null) problems.push(...compareFile(rel, before, after, units, lanesOf(repo, rel)));
  }
  if (profiles.length) problems.push(...compareProfileFolder(profiles, keptProfileCounts(repo, profilePaths)));
  return [...problems, ...compareFolders(folders)];
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
  const problems = guardRepo(repo, process.argv.slice(2));
  if (problems.length && (process.env.DATA_GUARD ?? '').toLowerCase() === 'off') {
    console.warn(`data guard: ${problems.length} large change(s) accepted by hand (DATA_GUARD=off):\n${problems.slice(0, 30).join('\n')}`);
  } else if (problems.length) {
    console.error(problems.slice(0, 30).join('\n'));
    console.error(`\ndata guard: ${problems.length} change(s) refused against the last commit; the previous data is kept`);
    process.exit(1);
  } else {
    console.log('data guard OK: no table lost rows, no file shrank, no price jumped, no page lost a block');
  }
}
