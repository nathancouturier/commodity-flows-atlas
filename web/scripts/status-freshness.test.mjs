/**
 * The "Data freshness" table of the About window (src/lib/status.ts) against status files made by the test: a source that has not
 * succeeded yet and has failed fewer runs than its alert threshold is retrying, not stale; at the threshold it is failing; a source
 * that succeeded is judged by its last check and its data as before. A source that is retrying has its own badge, "Retrying", and is
 * never "On time". The status module is bundled with esbuild (a dependency of
 * vite) into a temporary folder, and the file it reads is a stub of `fetch`.
 *
 *     node --test web/scripts/status-freshness.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';

const here = path.dirname(fileURLToPath(import.meta.url));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'status-freshness-'));
const out = path.join(tmp, 'status.mjs');
await build({
  entryPoints: [path.join(here, '../src/lib/status.ts')],
  bundle: true,
  format: 'esm',
  platform: 'node',
  outfile: out,
  logLevel: 'error',
  nodePaths: [path.join(here, '../node_modules')],
});
let n = 0;
// the data loader keeps each file it read: a fresh copy of the module for each status file
const loadFresh = async () => (await import(`${out}?n=${++n}`)).loadStatus;
const { HEALTH_LABEL } = await import(`${out}?labels`);
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));

const NOW = Date.parse('2026-12-02T12:00:00Z');
/** The row of `key` for a status file holding `entry` under `key`. */
async function row(key, entry) {
  globalThis.fetch = async () => ({ ok: true, json: async () => ({ updated: '2026-12-02T00:00:00Z', sources: entry ? { [key]: entry } : {} }) });
  const st = await (await loadFresh())(NOW);
  return st.rows.find((r) => r.key === key);
}
const KEY = 'portwatch-port-traffic';
const failed = (n, extra = {}) => ({ consecutive_failures: n, last_success: null, last_attempt: '2026-12-02T00:00:00Z', last_error: 'x', data_to: null, alert_after: 3, state: {}, ...extra });

test('a source with no entry has no row', async () => {
  assert.equal(await row(KEY, null), undefined);
});

test('a first scheduled run that fails shows the source as retrying, not stale and not on time; at its third failure it is failing', async () => {
  for (const n of [1, 2]) {
    const r = await row(KEY, failed(n));
    assert.equal(r.health, 'retrying', `${n} failure(s): ${r.why}`);
    assert.equal(HEALTH_LABEL[r.health], 'Retrying');
    assert.notEqual(HEALTH_LABEL[r.health], 'On time');
    assert.equal(r.retrying, true, 'the note "The last check did not complete" stays');
  }
  const r = await row(KEY, failed(3));
  assert.equal(r.health, 'failing');
  assert.equal(HEALTH_LABEL[r.health], 'Check failing');
  assert.equal(r.retrying, false);
});

test('the badge text of each health, and the freshness table prints it', () => {
  assert.deepEqual(
    { ...HEALTH_LABEL },
    { ok: 'On time', retrying: 'Retrying', stale: 'Stale', failing: 'Check failing', manual: 'Checked by hand', unconfigured: 'Not configured' },
  );
  const dialog = fs.readFileSync(path.join(here, '../src/components/AboutDialog.tsx'), 'utf8');
  assert.match(dialog, /\{HEALTH_LABEL\[r\.health\]\}/, 'the table prints the label of the row health');
  assert.match(dialog, /HEALTH_BADGE[^\n]*retrying: ''/, 'a retrying row does not wear the green badge');
  const fam = fs.readFileSync(path.join(here, '../src/components/AboutFresh.tsx'), 'utf8');
  assert.match(fam, /r\.health === 'retrying'[^\n]*retrying\./, 'the family sentence says retrying');
});

test('an entry that never succeeded and never failed is still stale: nothing says it ran', async () => {
  const r = await row(KEY, failed(0));
  assert.equal(r.health, 'stale');
  assert.match(r.why, /No successful check recorded/);
});

test('a source that succeeded is judged by its last check and its data, failing runs or not', async () => {
  const good = { consecutive_failures: 0, last_success: '2026-11-25T19:30:00Z', data_to: '2026-11-20', state: {} };
  assert.equal((await row(KEY, good)).health, 'ok');
  assert.equal((await row(KEY, { ...good, last_success: '2026-11-01T19:30:00Z' })).health, 'stale');
  assert.equal((await row(KEY, { ...good, data_to: '2026-10-20' })).health, 'stale');
  const retry = await row(KEY, { ...good, consecutive_failures: 1, alert_after: 3 });
  assert.equal(retry.health, 'ok');
  assert.equal(HEALTH_LABEL[retry.health], 'On time');
  assert.equal(retry.retrying, true);
});

test('a run whose update was dropped as a whole does not count towards the threshold, and still did not complete', async () => {
  const good = { consecutive_failures: 2, discards: 1, alert_after: 2, last_success: '2026-11-25T19:30:00Z', data_to: '2026-11-20', state: {} };
  const one = await row(KEY, good);
  assert.deepEqual([one.health, one.retrying], ['ok', true], 'one failure of its own of two: not failing, and the note stays');
  const two = await row(KEY, { ...good, consecutive_failures: 3 });
  assert.deepEqual([two.health, two.retrying], ['failing', false]);
  assert.equal(two.why, 'The last 3 scheduled checks did not complete. The site keeps the last good data.');
  // never succeeded: dropped runs alone, however many, leave the source retrying; one dropped run too
  for (const [n, discards] of [[1, 1], [3, 3], [4, 2]]) {
    const r = await row(KEY, failed(n, { discards }));
    assert.deepEqual([r.health, r.retrying], ['retrying', true], `${discards} dropped of ${n}`);
  }
  assert.equal((await row(KEY, failed(4, { discards: 1 }))).health, 'failing');
});

test('a monthly source that the job took alone: refused by the data checks it did not complete, broken by a builder it is failing after one check', async () => {
  // pipeline/annual/update_annual.py takes the sources one at a time and records either with a threshold of one
  const good = { consecutive_failures: 1, alert_after: 1, last_success: '2026-11-25T19:30:00Z', data_to: '2026-11-20', state: {} };
  const refused = await row(KEY, { ...good, discards: 1 });
  assert.deepEqual([refused.health, refused.retrying], ['ok', true]);
  const broken = await row(KEY, good);
  assert.deepEqual([broken.health, broken.why], ['failing', 'The last scheduled check did not complete. The site keeps the last good data.']);
});

test('the files of the FAO and the uranium page have a row each; the record that they shared stands for both until a job has written theirs', async () => {
  const view = async (sources) => {
    globalThis.fetch = async () => ({ ok: true, json: async () => ({ updated: '2026-12-02T00:00:00Z', sources }) });
    return (await loadFresh())(NOW);
  };
  const said = (st) => Object.fromEntries(st.rows.map((r) => [r.key, [r.sources.join(), r.health, r.checked]]));
  const both = { consecutive_failures: 2, alert_after: 2, last_success: '2026-11-22T12:04:55Z', data_to: null, state: {} };
  const read = { consecutive_failures: 0, alert_after: 2, last_success: '2026-12-01T22:20:00Z', data_to: null, state: {} };
  const shared = await view({ 'faostat-wna': both });
  assert.deepEqual(said(shared), { faostat: ['faostat', 'failing', both.last_success], wna: ['wna', 'failing', both.last_success] });
  assert.equal(shared.faoChecked, both.last_success);
  // the failure of one is not the other's, and an older version of the file that comes back beside theirs does not take their place
  for (const former of [{}, { 'faostat-wna': both }]) {
    const own = await view({ ...former, faostat: read, wna: both });
    assert.deepEqual(said(own), { faostat: ['faostat', 'ok', read.last_success], wna: ['wna', 'failing', both.last_success] });
    assert.equal(own.faoChecked, read.last_success);
  }
});

// ---- monthly sources: the table of cases that pipeline/common/staleness.py is run over too (pipeline/tests/test_update_jobs.py)
const { monthLate, MONTH_LAG, fmtDate } = await import(`${out}?lag`);
const lagCases = JSON.parse(fs.readFileSync(path.join(here, '../../pipeline/tests/fixtures/month_lag_cases.json'), 'utf8')).cases;
const atNoon = (day) => Date.parse(`${day}T12:00:00Z`);
/** The instant a case is judged at: its own `at`, or noon UTC of its `judged` day. */
const instantOf = (c) => (c.at ? Date.parse(c.at) : atNoon(c.judged));
/** The row of `key` with an entry that succeeded an hour before `now`, whose data end at `latest`. */
const rowAtNoon = async (key, latest, judged, at) => {
  const now = at ? Date.parse(at) : atNoon(judged);
  const entry = { consecutive_failures: 0, last_success: new Date(now - 3600e3).toISOString().replace('.000Z', 'Z'), data_to: latest, state: {} };
  globalThis.fetch = async () => ({ ok: true, json: async () => ({ updated: '2026-12-02T00:00:00Z', sources: { [key]: entry } }) });
  return (await (await loadFresh())(now)).rows.find((r) => r.key === key);
};

test('the table of cases of the monthly kinds holds the cases that decided the lag of Eurostat, and every kind it names is a kind of the table', () => {
  const has = (kind, latest, judged, stale) => lagCases.some((c) => c.kind === kind && c.latest === latest && c.judged === judged && c.stale === stale);
  assert.ok(has('month-lag4', '2026-09', '2026-12-16', false));
  assert.ok(has('month-lag4', '2026-09', '2027-01-16', false));
  assert.ok(has('month-lag4', '2026-09', '2027-01-17', false));
  assert.ok(has('month-lag4', '2026-09', '2027-01-18', true));
  assert.ok(has('month-lag4', '2026-10', '2027-01-18', false));
  assert.ok(has('month-lag3', '2026-10', '2026-12-16', false));
  assert.ok(has('month-lag3', '2026-10', '2027-01-16', false));
  assert.ok(has('month-lag3', '2026-10', '2027-01-17', false));
  assert.ok(has('month-lag3', '2026-10', '2027-01-18', true));
  // the lag of four months, not three, keeps this one fresh for Eurostat
  assert.ok(has('month-lag3', '2026-09', '2026-12-18', true));
  assert.ok(has('month-lag4', '2026-09', '2026-12-18', false));
  for (const c of lagCases) assert.ok(c.kind in MONTH_LAG, c.kind);
  assert.deepEqual({ ...MONTH_LAG }, { month: 2, 'month-lag3': 3, 'month-lag4': 4 });
  // the instants on both sides of the limit of the kind read every week
  const at = (latest, when, stale) => lagCases.some((c) => c.kind === 'month' && c.latest === latest && c.at === when && c.stale === stale);
  assert.ok(at('2026-10', '2026-12-15T10:58:34Z', false));
  assert.ok(at('2026-10', '2026-12-24T23:59:59Z', false));
  assert.ok(at('2026-10', '2026-12-25T00:00:00Z', true));
  assert.ok(at('2026-11', '2027-01-24T23:59:59Z', false));
  assert.ok(at('2026-11', '2027-01-25T00:00:00Z', true));
});

test('monthLate agrees with every case of the table', () => {
  for (const c of lagCases) assert.equal(monthLate(c.latest, instantOf(c), c.kind), c.stale, `${c.kind}: latest ${c.latest}, judged ${c.at ?? c.judged}`);
  // the kind is `month` (a lag of two months) when none is given: late from the 25th
  assert.equal(monthLate('2026-10', atNoon('2026-12-26')), true);
  assert.equal(monthLate('2026-10', atNoon('2026-12-16')), false);
  assert.equal(monthLate('2026-10', atNoon('2026-12-14')), false);
});

test('the rows of the freshness table follow the table of cases: Eurostat is late from the 18th of the fourth month, a monthly price source from the 25th of the second', async () => {
  for (const [key, kind] of [['wb-pink', 'month'], ['customs-comext', 'month-lag4'], ['customs-census', 'month-lag3']]) {
    const cases = lagCases.filter((c) => c.kind === kind);
    assert.ok(cases.length >= 3, kind);
    for (const c of cases) {
      const r = await rowAtNoon(key, c.latest, c.judged, c.at);
      assert.equal(r.health, c.stale ? 'stale' : 'ok', `${key}: latest ${c.latest}, judged ${c.at ?? c.judged}: ${r.why}`);
    }
  }
  const c = lagCases.find((x) => x.kind === 'month-lag4');
  const r = await rowAtNoon('customs-comext', c.latest, c.judged);
  assert.deepEqual([r.sources, r.dataTo, r.retrying], [['eurostat-comext'], fmtDate(c.latest), false]);
});

// ---- the two customs sources of the annual job, before and after the monthly step has first run
const CUSTOMS = [['customs-comext', 'eurostat-comext'], ['customs-census', 'census-trade-monthly']];
const committed = (...parts) => JSON.parse(fs.readFileSync(path.join(here, '../..', ...parts), 'utf8'));

test('a customs source with no entry in the status file has no row in the table: nothing is stale or failing that never ran', async () => {
  for (const [key] of CUSTOMS) assert.equal(await row(key, null), undefined, key);
});

test('the publication calendar names the annual job for both customs sources before the first run: the committed job list carries them', () => {
  const jobs = committed('data', '_status', 'changes.json').jobs;
  const annual = jobs.find((j) => j.id === 'update-annual');
  assert.ok(annual, 'the annual job is in the list');
  for (const [, source] of CUSTOMS) assert.ok(annual.sources.includes(source), `${source} is read by the annual job`);
  for (const j of jobs) if (j.id !== 'update-annual') for (const [, source] of CUSTOMS) assert.ok(!j.sources.includes(source), `${j.id} does not read ${source}`);
  const workflow = fs.readFileSync(path.join(here, '../../.github/workflows/update-annual.yml'), 'utf8');
  assert.match(workflow, /- name: Read the monthly customs statistics\n\s+id: monthly/, 'the step that reads the two sources is in the workflow the list is made from');
});

test('after the monthly step has run, each customs source has a row that names its source, ends at its latest month and is on time or stale by the table of cases', async () => {
  for (const [key, source] of CUSTOMS) {
    const r = await rowAtNoon(key, '2026-09', '2026-12-16');
    assert.deepEqual([r.sources, r.dataTo, r.retrying], [[source], fmtDate('2026-09'), false], key);
    assert.ok(['ok', 'stale'].includes(r.health), `${key}: ${r.health}`);
  }
  // a first run that fails is retrying (the alert threshold of a monthly source is two runs), and the second failure is failing
  for (const [key] of CUSTOMS) {
    assert.equal((await row(key, failed(1, { alert_after: 2 }))).health, 'retrying', key);
    assert.equal((await row(key, failed(2, { alert_after: 2 }))).health, 'failing', key);
  }
});

// ---- the weekly export inspections (usda-fgis): a daily kind read every week, whose data end on the latest Thursday of the files
const FGIS = 'usda-fgis';
// the two ages of the staleness check (pipeline/common/staleness.py), read from the file so that no number is typed twice
const staleness = fs.readFileSync(path.join(here, '../../pipeline/common/staleness.py'), 'utf8');
const ageOf = (name) => Number(new RegExp(`^${name} = (\\d+)`, 'm').exec(staleness)[1]);
const [DAY_LAG, WEEKLY] = [ageOf('DAY_LAG'), ageOf('WEEKLY')];
const daysBack = (n) => new Date(NOW - n * 86400e3).toISOString();
const dayBack = (n) => daysBack(n).slice(0, 10);

test('the weekly export inspections have no row before the step has first run, and a row that names the source once it has', async () => {
  assert.equal(await row(FGIS, null), undefined);
  const good = { consecutive_failures: 0, last_success: daysBack(1), data_to: dayBack(DAY_LAG - 1), state: {} };
  const r = await row(FGIS, good);
  assert.deepEqual([r.sources, r.dataTo, r.retrying], [[FGIS], fmtDate(good.data_to), false]);
  assert.equal(r.health, 'ok', r.why);
});

test('the weekly export inspections are judged by their latest Thursday against the age of a daily source, and by the age of their last check', async () => {
  const good = { consecutive_failures: 0, last_success: daysBack(1), data_to: dayBack(1), state: {} };
  assert.equal((await row(FGIS, good)).health, 'ok');
  assert.equal((await row(FGIS, { ...good, data_to: dayBack(DAY_LAG + 1) })).health, 'stale', 'data older than the lag of a daily source');
  assert.equal((await row(FGIS, { ...good, last_success: daysBack(WEEKLY + 1) })).health, 'stale', 'no successful check for longer than a weekly source may wait');
});

test('a failing weekly export inspection step is retrying until its alert threshold, and failing at it, like the other weekly sources', async () => {
  const threshold = failed(0).alert_after;
  for (let n = 1; n < threshold; n++) assert.equal((await row(FGIS, failed(n))).health, 'retrying', `${n} failure(s)`);
  assert.equal((await row(FGIS, failed(threshold))).health, 'failing');
  // a failed run after a good one leaves the row judged by the last good one, retrying
  const after = { consecutive_failures: 1, alert_after: threshold, last_success: daysBack(1), data_to: dayBack(1), state: {} };
  const r = await row(FGIS, after);
  assert.deepEqual([r.health, r.retrying], ['ok', true]);
});
