/**
 * Tests of scripts/guard-data.mjs: an unchanged or normally updated file passes; a truncated table, a file that shrank,
 * a price that jumped or was revised by more than half, a weekly port traffic file that lost weeks or rewrote old ones,
 * and a folder that lost files are refused, in a small git repository built for the test.
 *
 *     node web/scripts/guard-data.test.mjs
 */
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { GROWING, PORT_DEEP_WEEKS, compareCoverage, compareFile, compareGrowing, compareLanesMonthly, comparePortTraffic, comparePrice, compareProfileFolder, growingRule, guardRepo, isProfile, laneKeys } from './guard-data.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const table = (n) => ({ id: 'wheat', production: Array.from({ length: n }, (_, i) => ({ c: `C${i}`, v: 100 - i, y: 2024, s: 'usda-psd' })) });
const monthly = (v) => ({ id: 'x-m', freq: 'M', start: '2026-01', v });
const daily = (d, v) => ({ id: 'x-d', freq: 'D', d, v });
let n = 0;
const ok = (name, fn) => {
  fn();
  n++;
  console.log(`ok   ${name}`);
};

ok('an unchanged table passes', () => assert.deepEqual(compareFile('commodities/wheat.json', JSON.stringify(table(40)), JSON.stringify(table(40))), []));
ok('a table that gains rows, or loses fewer than a tenth, passes', () => {
  assert.deepEqual(compareFile('commodities/wheat.json', JSON.stringify(table(40)), JSON.stringify(table(45))), []);
  assert.deepEqual(compareFile('commodities/wheat.json', JSON.stringify(table(40)), JSON.stringify(table(37))), []);
});
ok('a truncated table is refused', () => {
  const p = compareFile('commodities/wheat.json', JSON.stringify(table(40)), JSON.stringify(table(20)));
  assert.ok(p.some((x) => x.includes('$.production lost 20 of its 40 rows')), p.join('\n'));
});
ok('an emptied GeoJSON file is refused', () => {
  const fc = (k) => JSON.stringify({ type: 'FeatureCollection', features: Array.from({ length: k }, (_, i) => ({ type: 'Feature', properties: { id: i }, geometry: { type: 'Point', coordinates: [i, i] } })) });
  const p = compareFile('infrastructure/ports.geojson', fc(50), fc(0));
  assert.ok(p.some((x) => x.includes('$.features lost 50')), p.join('\n'));
  assert.ok(p.some((x) => x.includes('shrank')), p.join('\n'));
});
ok('small lists are not compared', () => assert.deepEqual(compareFile('a.json', JSON.stringify(table(5)), JSON.stringify(table(1))), []));
ok('a price whose last value doubles is refused; a normal move passes', () => {
  assert.equal(comparePrice('prices/x-m.json', monthly([10, 11, 12]), monthly([10, 11, 12, 12.5])).length, 0);
  const p = comparePrice('prices/x-m.json', monthly([10, 11, 12]), monthly([10, 11, 12, 30]));
  assert.equal(p.length, 1);
  assert.match(p[0], /moved from 12 \(2026-03\) to 30 \(2026-04\), outside ×0\.50 to ×1\.50/);
});
ok('a series revised by a factor of ten at its previous last date is refused', () => {
  const p = comparePrice('prices/x-m.json', monthly([10, 11, 12]), monthly([100, 110, 120, 125]));
  assert.ok(p.some((x) => /value of 2026-03 was revised from 12 to 120/.test(x)), p.join('\n'));
});
ok('a daily series is compared on its days; an annual one only on revisions', () => {
  assert.equal(comparePrice('prices/x-d.json', daily([1, 2, 3], [50, 51, 52]), daily([1, 2, 3, 8], [50, 51, 52, 53])).length, 0);
  assert.equal(comparePrice('prices/x-d.json', daily([1, 2, 3], [50, 51, 52]), daily([1, 2, 3, 8], [50, 51, 52, 5])).length, 1);
  const annual = (v) => ({ id: 'li-a', freq: 'A', start: '2020', v });
  assert.equal(comparePrice('prices/li-a.json', annual([10, 20, 40]), annual([10, 20, 40, 10])).length, 0);
});

// the real months of the two deviation series (data/prices/igrea-m.json, gscpi-m.json): Dallas Fed IGREA, % deviation
// from trend, Dec 2021 54.158143 then Jan 2022 6.208315; New York Fed GSCPI, standard deviations from average, Jan 2023
// 1.072012 then Feb 2023 -0.236029. Both cross zero, so a move is not proportional to their level.
const igrea = (v) => ({ id: 'igrea-m', freq: 'M', start: '2021-10', v });
const gscpi = (v) => ({ id: 'gscpi-m', freq: 'M', start: '2022-11', v });
ok('a deviation series is checked on its shape only: a real month that moved by more than half passes', () => {
  const unit = '% deviation from trend';
  assert.deepEqual(comparePrice('prices/igrea-m.json', igrea([40.1, 52.3, 54.158143]), igrea([40.1, 52.3, 54.158143, 6.208315]), unit), []);
  assert.deepEqual(comparePrice('prices/igrea-m.json', igrea([40.1, 52.3, 54.158143]), igrea([38.7, 49.9, 50.2, 6.2]), unit), []);
  const sd = 'standard deviations from average';
  assert.deepEqual(comparePrice('prices/gscpi-m.json', gscpi([1.5, 1.2, 1.072012]), gscpi([1.5, 1.2, 1.072012, -0.236029]), sd), []);
  // without its unit the same month is a refused move: the unit is what exempts it
  assert.equal(comparePrice('prices/igrea-m.json', igrea([40.1, 52.3, 54.158143]), igrea([40.1, 52.3, 54.158143, 6.208315])).length, 1);
});
ok('a zero of the last commit that is now a missing value is not a lost value for a price, and is for a deviation; a real value that goes missing is refused', () => {
  // Thai 25% rice, March to June 2008: the workbook wrote 0 for months without a quotation, the series now holds missing values there
  const before = monthly([10, 0, 0, 11, 12]);
  const after = monthly([10, null, null, 11, 12]);
  assert.deepEqual(comparePrice('prices/x-m.json', before, after, 'USD/t'), []);
  assert.deepEqual(comparePrice('prices/x-m.json', before, after), []);
  const dev = comparePrice('prices/igrea-m.json', igrea([40.1, 0, 54.158143]), igrea([40.1, null, 54.158143]), '% deviation from trend');
  assert.ok(dev.some((x) => /1 value\(s\) of the last commit are missing \(from 2021-11/.test(x)), dev.join('\n'));
  const real = comparePrice('prices/x-m.json', monthly([10, 11, 12, 13, 14]), monthly([10, null, null, 13, 14]), 'USD/t');
  assert.ok(real.some((x) => /2 value\(s\) of the last commit are missing/.test(x)), real.join('\n'));
  // a zero that stays, or comes back as a value, is no problem of shape either
  assert.deepEqual(comparePrice('prices/x-m.json', before, before, 'USD/t'), []);
  // the rule never lets a series lose its end: zeros after the last value that is not 0 are counted like any value
  const tail = comparePrice('prices/x-m.json', monthly([10, 11, 12, 0, 0]), monthly([10, 11, 12]), 'USD/t');
  assert.ok(tail.some((x) => /2 value\(s\) of the last commit are missing/.test(x)), tail.join('\n'));
  const tailNull = comparePrice('prices/x-m.json', monthly([10, 11, 12, 0, 0]), monthly([10, 11, 12, null, null]), 'USD/t');
  assert.ok(tailNull.some((x) => /2 value\(s\) of the last commit are missing/.test(x)), tailNull.join('\n'));
  // nor be emptied because it held only zeros
  const empty = comparePrice('prices/x-m.json', monthly([0, 0, 0]), monthly([null, null, null]), 'USD/t');
  assert.ok(empty.some((x) => /3 value\(s\) of the last commit are missing/.test(x)), empty.join('\n'));
  // a zero inside the series is still a month without a quotation when the series also grows
  assert.deepEqual(comparePrice('prices/x-m.json', monthly([10, 0, 11]), monthly([10, null, 11, 12]), 'USD/t'), []);
});
ok('a deviation series that lost a month, or whose frequency changed, is refused', () => {
  const unit = '% deviation from trend';
  const p = comparePrice('prices/igrea-m.json', igrea([40.1, 52.3, 54.158143]), igrea([40.1, 52.3]), unit);
  assert.ok(p.some((x) => /1 value\(s\) of the last commit are missing \(from 2021-12/.test(x)), p.join('\n'));
  const hole = comparePrice('prices/igrea-m.json', igrea([40.1, 52.3, 54.158143]), igrea([40.1, null, 54.1, 6.2]), unit);
  assert.ok(hole.some((x) => /missing \(from 2021-11/.test(x)), hole.join('\n'));
  assert.ok(comparePrice('prices/igrea-m.json', igrea([1, 2, 3]), { ...igrea([1, 2, 3, 4]), freq: 'A' }, unit)[0].includes('frequency changed'));
  const bad = comparePrice('prices/x-d.json', daily([1, 2, 3], [5, 6, 7]), daily([1, 3, 2, 4], [5, 6, 7, 8]));
  assert.ok(bad[0].includes('days are no longer one per value'), bad.join('\n'));
});
ok('a step test that follows the series own scale: a volatile price may move as far as it has before, never ten times', () => {
  // Henry Hub, the week of 20 Jan 2026 (data/prices/hh-d.json): 3.06 then 4.00, 4.96, 8.42, 30.72, after a history whose
  // largest day was 3.15 to 13.20 (12 Jan 2024)
  const hist = daily([1, 2, 3, 4], [2.75, 3.15, 13.2, 3.06]);
  assert.deepEqual(comparePrice('prices/hh-d.json', hist, daily([1, 2, 3, 4, 8, 9, 10, 11], [2.75, 3.15, 13.2, 3.06, 4, 4.96, 8.42, 30.72]), 'USD/MMBtu'), []);
  // the same week ten times too large, or ten times too small, is refused whatever the history
  assert.equal(comparePrice('prices/hh-d.json', hist, daily([1, 2, 3, 4, 8, 9, 10, 11], [2.75, 3.15, 13.2, 3.06, 40, 49.6, 84.2, 307.2]), 'USD/MMBtu').length, 1);
  assert.equal(comparePrice('prices/hh-d.json', hist, daily([1, 2, 3, 4, 8, 9, 10, 11], [2.75, 3.15, 13.2, 3.06, 0.4, 0.496, 0.842, 3.072]), 'USD/MMBtu').length, 1);
  // a quiet index (largest past month +4%) keeps the range of a half: 100 to 40 is refused
  const ppi = (v) => ({ id: 'freight-ppi-m', freq: 'M', start: '2026-01', v });
  assert.equal(comparePrice('prices/freight-ppi-m.json', ppi([100, 104, 100]), ppi([100, 104, 100, 40]), 'index (Jun 1988 = 100)').length, 1);
  assert.deepEqual(comparePrice('prices/freight-ppi-m.json', ppi([100, 104, 100]), ppi([100, 104, 100, 120]), 'index (Jun 1988 = 100)'), []);
});
ok('steps that touch a zero or a negative value are not tested; the rest of the series is', () => {
  // WTI, 20 and 21 Apr 2020: 1.0 to -36.98 to 8.91
  const wti = (d, v) => ({ id: 'wti-d', freq: 'D', d, v });
  assert.deepEqual(comparePrice('prices/wti-d.json', wti([1, 2], [18.31, 1.0]), wti([1, 2, 3, 4], [18.31, 1.0, -36.98, 8.91]), 'USD/bbl'), []);
  assert.equal(comparePrice('prices/wti-d.json', wti([1, 2, 3, 4], [18.31, 1.0, -36.98, 8.91]), wti([1, 2, 3, 4, 5], [18.31, 1.0, -36.98, 8.91, 89.1]), 'USD/bbl').length, 1);
});

// the command on a small repository: HEAD holds the previous data, the working tree the update
const repo = fs.mkdtempSync(path.join(os.tmpdir(), 'guard-data-'));
const g = (...a) => execFileSync('git', a, { cwd: repo, stdio: 'ignore' });
const write = (rel, doc) => {
  fs.mkdirSync(path.dirname(path.join(repo, rel)), { recursive: true });
  fs.writeFileSync(path.join(repo, rel), typeof doc === 'string' ? doc : JSON.stringify(doc, null, 1));
};
g('init', '-q');
g('config', 'user.email', 'test@example.invalid');
g('config', 'user.name', 'test');
g('config', 'commit.gpgsign', 'false');
write('data/commodities/wheat.json', table(40));
write('data/prices/x-m.json', monthly([10, 11, 12]));
write('data/prices/igrea-m.json', igrea([40.1, 52.3, 54.158143]));
write('data/prices/index.json', [{ id: 'x-m', unit: 'USD/t' }, { id: 'igrea-m', unit: '% deviation from trend' }]);
for (let i = 0; i < 12; i++) write(`data/countries/profiles/C${i}.json`, { c: `C${i}` });
write('data/_status/log.jsonl', 'x\n'.repeat(100));
g('add', '-A');
g('commit', '-q', '-m', 'previous data');
ok('an update that only adds data passes, a deviation series read as such from data/prices/index.json', () => {
  write('data/prices/x-m.json', monthly([10, 11, 12, 12.4]));
  write('data/prices/igrea-m.json', igrea([40.1, 52.3, 54.158143, 6.208315]));
  write('data/_status/log.jsonl', 'x\n');
  assert.deepEqual(guardRepo(repo), []);
});
ok('a truncated table and a removed folder of files are refused by the command, which exits 1', () => {
  write('data/commodities/wheat.json', table(3));
  for (let i = 0; i < 6; i++) fs.rmSync(path.join(repo, `data/countries/profiles/C${i}.json`));
  const p = guardRepo(repo);
  assert.ok(p.some((x) => x.startsWith('commodities/wheat.json: $.production lost 37')), p.join('\n'));
  assert.ok(p.some((x) => x.startsWith('data/countries/profiles/: 6 of its 12 files were removed')), p.join('\n'));
  // restricted to the paths a job owns (the check after a discard), the other folders are not compared
  assert.deepEqual(guardRepo(repo, ['data/prices', 'data/_status', 'web/public/changes.atom']), []);
  // the command itself, run in the test repository through a copy of the script
  fs.mkdirSync(path.join(repo, 'web', 'scripts'), { recursive: true });
  fs.copyFileSync(path.join(here, 'guard-data.mjs'), path.join(repo, 'web', 'scripts', 'guard-data.mjs'));
  const r = spawnSync(process.execPath, [path.join(repo, 'web', 'scripts', 'guard-data.mjs')], { encoding: 'utf8' });
  assert.equal(r.status, 1, r.stdout + r.stderr);
  assert.match(r.stderr, /change\(s\) refused against the last commit/);
  const off = spawnSync(process.execPath, [path.join(repo, 'web', 'scripts', 'guard-data.mjs')], { encoding: 'utf8', env: { ...process.env, DATA_GUARD: 'off' } });
  assert.equal(off.status, 0, off.stdout + off.stderr);
});
fs.rmSync(repo, { recursive: true, force: true });

// the coverage file: a page that lost a block of the floor is refused, a rebuild that only changes reasons or improves a page is not
const realCoverage = fs.readFileSync(path.resolve(here, '../../data/coverage.json'), 'utf8');
const cov = (cells) => JSON.stringify({ version: 1, release: 7, blocks: [], reasons: {}, pages: Object.entries(cells).map(([id, c]) => ({ id, cells: c })), work: {} });
const floor = JSON.stringify({ version: 1, present: { copper: ['price', 'assets'], wheat: ['trade'] } });
const full = { copper: { price: 'p', assets: 'p', monthly: 'm' }, wheat: { trade: 'p' } };
ok('a rebuilt coverage file that keeps every block of the floor passes, and so does one that gains a block', () => {
  assert.deepEqual(compareCoverage(cov(full), floor, cov(full)), []);
  assert.deepEqual(compareCoverage(cov({ ...full, copper: { ...full.copper, monthly: 'p' } }), floor, cov(full)), []);
});
ok('a page that lost a block of the floor is refused, by name', () => {
  const lost = { ...full, copper: { ...full.copper, price: 'm' } };
  const p = compareCoverage(cov(lost), floor, cov(full));
  assert.equal(p.length, 1);
  assert.match(p[0], /page copper lost the block price that pipeline\/commodities\/coverage_floor\.json lists/);
  // a page that has no row any more is a loss of every block of the floor
  assert.equal(compareCoverage(cov({ wheat: full.wheat }), floor, cov(full)).length, 2);
  // a block that turned into a reason is a loss too: a typed reason does not hide it
  assert.equal(compareCoverage(cov({ ...full, wheat: { trade: 'na:crop' } }), floor, cov(full)).length, 1);
});
ok('a loss that the last commit already holds is not refused again', () => {
  const lost = { ...full, copper: { ...full.copper, price: 'm' } };
  assert.deepEqual(compareCoverage(cov(lost), floor, cov(lost)), []);
  // a new file has no last commit: the floor alone decides
  assert.equal(compareCoverage(cov(lost), floor, null).length, 1);
});
ok('files that do not read give no finding: the shape is the validator\'s', () => {
  assert.deepEqual(compareCoverage('not json', floor, cov(full)), []);
  assert.deepEqual(compareCoverage(cov(full), 'not json', cov(full)), []);
});
ok('the real coverage file with fewer reasons or another order of reasons is not refused: reasons are an object, not a list', () => {
  const doc = JSON.parse(realCoverage);
  const ids = Object.keys(doc.reasons);
  assert.ok(ids.length >= 10, 'the real file has a table of reasons of ten entries or more');
  const fewer = { ...doc, reasons: Object.fromEntries(Object.entries(doc.reasons).slice(0, ids.length - 4)) };
  assert.deepEqual(compareFile('coverage.json', realCoverage, JSON.stringify(fewer, null, 1)), []);
  // every cell stays one short string whatever its state: the file does not shrink when pages improve or fall
  const gain = JSON.parse(realCoverage);
  for (const row of gain.pages) for (const b of Object.keys(row.cells)) row.cells[b] = 'p';
  gain.work = {};
  assert.deepEqual(compareFile('coverage.json', realCoverage, JSON.stringify(gain, null, 1)), []);
});

// the same through the command, in a small repository: HEAD holds the last build and the floor
const crepo = fs.mkdtempSync(path.join(os.tmpdir(), 'guard-coverage-'));
const cg = (...a) => execFileSync('git', a, { cwd: crepo, stdio: 'ignore' });
const cwrite = (rel, text) => {
  fs.mkdirSync(path.dirname(path.join(crepo, rel)), { recursive: true });
  fs.writeFileSync(path.join(crepo, rel), text);
};
cg('init', '-q');
cg('config', 'user.email', 'test@example.invalid');
cg('config', 'user.name', 'test');
cg('config', 'commit.gpgsign', 'false');
cwrite('data/coverage.json', cov(full));
cwrite('pipeline/commodities/coverage_floor.json', floor);
cg('add', '-A');
cg('commit', '-q', '-m', 'last build');
fs.mkdirSync(path.join(crepo, 'web', 'scripts'), { recursive: true });
fs.copyFileSync(path.join(here, 'guard-data.mjs'), path.join(crepo, 'web', 'scripts', 'guard-data.mjs'));
const guardCmd = (env = {}, ...paths) =>
  spawnSync(process.execPath, [path.join(crepo, 'web', 'scripts', 'guard-data.mjs'), ...paths], { encoding: 'utf8', env: { ...process.env, ...env } });
ok('a rebuild that took a block of the floor from a page is refused by the command, with the paths of the job, and the override accepts it', () => {
  cwrite('data/coverage.json', cov({ ...full, copper: { ...full.copper, price: 'm' } }));
  const r = guardCmd({}, 'data/commodities', 'data/coverage.json', 'data/_status');
  assert.equal(r.status, 1, r.stdout + r.stderr);
  assert.match(r.stderr, /page copper lost the block price/);
  const off = guardCmd({ DATA_GUARD: 'off' }, 'data/commodities', 'data/coverage.json', 'data/_status');
  assert.equal(off.status, 0, off.stdout + off.stderr);
  assert.match(off.stderr, /accepted by hand/);
  assert.match(off.stderr, /page copper lost the block price/);
  // a job that does not own the file is not asked about it
  assert.equal(guardCmd({}, 'data/prices', 'data/_status').status, 0);
});
ok('after the discard of the job the previous coverage file is back and the guard passes', () => {
  cg('checkout', '--', 'data/coverage.json');
  const r = guardCmd({}, 'data/coverage.json');
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(fs.readFileSync(path.join(crepo, 'data/coverage.json'), 'utf8'), cov(full));
});
ok('a loss that was accepted and committed does not stop the next rebuild, which only gains', () => {
  const lost = { ...full, copper: { ...full.copper, price: 'm' } };
  cwrite('data/coverage.json', cov(lost));
  cg('add', '-A');
  cg('commit', '-q', '-m', 'accepted loss');
  cwrite('data/coverage.json', cov({ ...lost, copper: { ...lost.copper, monthly: 'p' } }));
  const r = guardCmd({}, 'data/coverage.json');
  assert.equal(r.status, 0, r.stdout + r.stderr);
});
fs.rmSync(crepo, { recursive: true, force: true });
// a weekly port traffic file: twelve arrays of n weeks from the Monday 2025-01-06
const weeklyPort = (n, { id = 'port1', y, tweak = {} } = {}) => {
  const arr = (k, t) => Array.from({ length: n }, (_, i) => (tweak[`${k}.${t}.${i}`] ?? ((i * 7 + t.length + k.length) % 50)));
  const body = Object.fromEntries(['calls', 'exports', 'imports'].map((k) => [k, Object.fromEntries(['tanker', 'dry', 'container', 'other'].map((t) => [t, arr(k, t)]))]));
  const start = new Date(Date.UTC(2025, 0, 6));
  const last = new Date(start.getTime() + (7 * n - 1) * 864e5);
  return { id, name: 'Port', s: 'portwatch-port-traffic', y: y ?? last.toISOString().slice(0, 10), start: '2025-01-06', step: 'week', u: 'kt', dp: 3, ...body };
};
const portText = (...a) => JSON.stringify(weeklyPort(...a));
const FILE = 'freight/port-traffic/port1.json';
ok('the weekly port file the job extends by a week, or whose last weeks it rewrites, passes', () => {
  assert.deepEqual(compareFile(FILE, portText(120), portText(121)), []);
  assert.deepEqual(compareFile(FILE, portText(120), portText(121, { tweak: { 'calls.tanker.119': 99, 'exports.dry.70': 5 } })), []);
  // the deep pass rewrites the weeks from PORT_DEEP_WEEKS before the last stored week, and no older one
  const first = 120 - PORT_DEEP_WEEKS - 1;
  assert.deepEqual(compareFile(FILE, portText(120), portText(121, { tweak: { [`calls.tanker.${first}`]: 99 } })), []);
});
ok('a weekly port file that rewrote a week older than the weeks a run reads again is refused, by the week', () => {
  const first = 120 - PORT_DEEP_WEEKS - 1;
  const p = compareFile(FILE, portText(120), portText(121, { tweak: { [`imports.other.${first - 1}`]: 99 } }));
  assert.equal(p.length, 1, p.join('\n'));
  assert.match(p[0], new RegExp(`week ${first} \\(imports other\\) is older than the ${PORT_DEEP_WEEKS} weeks a run reads again`));
});
ok('a weekly port file that lost a week, an array\'s last week, its first week or a day of data is refused', () => {
  const lost = compareFile(FILE, portText(120), portText(119));
  assert.ok(lost.some((x) => /lost weeks \(120 before, 119 now\)/.test(x)), lost.join('\n'));
  const one = weeklyPort(121);
  one.exports.dry = one.exports.dry.slice(0, 100);
  assert.ok(compareFile(FILE, portText(120), JSON.stringify(one)).some((x) => /lost weeks/.test(x)));
  const moved = weeklyPort(120);
  moved.start = '2025-01-13';
  assert.ok(compareFile(FILE, portText(120), JSON.stringify(moved)).some((x) => /the first week moved from 2025-01-06 to 2025-01-13/.test(x)));
  const back = compareFile(FILE, portText(120), portText(120, { y: '2025-03-01' }));
  assert.ok(back.some((x) => /the last day of data went back/.test(x)), back.join('\n'));
});
ok('the guard of the weekly port files is for those files only, and a document that is not one gives no finding', () => {
  assert.deepEqual(comparePortTraffic(FILE, { a: 1 }, { a: 2 }), []);
  assert.deepEqual(comparePortTraffic(FILE, weeklyPort(60), 'x'), []);
  // the same shape under another name is held to the usual rules only
  assert.deepEqual(compareFile('freight/other/port1.json', portText(120), portText(119)).filter((x) => /lost weeks/.test(x)), []);
});
ok('index.json of the port files may lose entries as the ports are read, any other list still may not', () => {
  const idx = (pending) => JSON.stringify({ checked: '2026-11-25', none: [], pending });
  const ids = (n) => Array.from({ length: n }, (_, i) => `port${i + 100}`);
  assert.deepEqual(compareFile('freight/port-traffic/index.json', idx(ids(30)), idx(ids(12))), []);
  assert.ok(compareFile('freight/other/index.json', idx(ids(30)), idx(ids(12))).some((x) => /lost 18 of its 30 rows/.test(x)));
});

// the same through the command, in a small repository whose HEAD holds the last weekly files
const prepo = fs.mkdtempSync(path.join(os.tmpdir(), 'guard-ports-'));
const pg = (...a) => execFileSync('git', a, { cwd: prepo, stdio: 'ignore' });
const pwrite = (rel, text) => {
  fs.mkdirSync(path.dirname(path.join(prepo, rel)), { recursive: true });
  fs.writeFileSync(path.join(prepo, rel), text);
};
pg('init', '-q');
pg('config', 'user.email', 'test@example.invalid');
pg('config', 'user.name', 'test');
pg('config', 'commit.gpgsign', 'false');
const ports = ['port1', 'port2', 'port3'];
for (const id of ports) pwrite(`data/freight/port-traffic/${id}.json`, portText(120, { id }));
pwrite('data/freight/portwatch/hormuz.json', JSON.stringify({ id: 'hormuz', v: [1, 2, 3] }));
pg('add', '-A');
pg('commit', '-q', '-m', 'first load');
fs.mkdirSync(path.join(prepo, 'web', 'scripts'), { recursive: true });
fs.copyFileSync(path.join(here, 'guard-data.mjs'), path.join(prepo, 'web', 'scripts', 'guard-data.mjs'));
const portGuard = (env = {}, ...paths) =>
  spawnSync(process.execPath, [path.join(prepo, 'web', 'scripts', 'guard-data.mjs'), ...paths], { encoding: 'utf8', env: { ...process.env, ...env } });
const JOB = ['data/freight/portwatch', 'data/freight/port-traffic', 'data/_status'];
ok('a weekly run that extended the files passes the command, with the paths of the job', () => {
  for (const id of ports) pwrite(`data/freight/port-traffic/${id}.json`, portText(121, { id, tweak: { 'calls.tanker.119': 77 } }));
  pwrite('data/freight/portwatch/hormuz.json', JSON.stringify({ id: 'hormuz', v: [1, 2, 3, 4] }));
  const r = portGuard({}, ...JOB);
  assert.equal(r.status, 0, r.stdout + r.stderr);
});
ok('a port file that lost weeks is refused by the command, the other files of the job with it, and the override accepts it', () => {
  pwrite('data/freight/port-traffic/port2.json', portText(100, { id: 'port2' }));
  const r = portGuard({}, ...JOB);
  assert.equal(r.status, 1, r.stdout + r.stderr);
  assert.match(r.stderr, /freight\/port-traffic\/port2\.json: lost weeks \(120 before, 100 now\)/);
  const off = portGuard({ DATA_GUARD: 'off' }, ...JOB);
  assert.equal(off.status, 0, off.stdout + off.stderr);
  assert.match(off.stderr, /accepted by hand/);
  // the job that does not own the folder is not asked about it
  assert.equal(portGuard({}, 'data/freight/portwatch', 'data/_status').status, 0);
});
ok('a port file that was removed is refused by the command, whatever the size of the folder', () => {
  pg('checkout', '--', 'data/freight/port-traffic/port2.json');
  fs.rmSync(path.join(prepo, 'data/freight/port-traffic/port3.json'));
  const r = portGuard({}, ...JOB);
  assert.equal(r.status, 1, r.stdout + r.stderr);
  assert.match(r.stderr, /freight\/port-traffic\/port3\.json: the port file was removed/);
  pg('checkout', '--', 'data/freight/port-traffic/port3.json');
  assert.equal(portGuard({}, ...JOB).status, 0);
});
fs.rmSync(prepo, { recursive: true, force: true });

// the monthly customs files (freight/lanes-monthly/<group>.json): the lane series of the last commit stay, `from` stays, `to` does not go back
const MF = 'freight/lanes-monthly/crude-oil.json';
const lanesOf = (...pairs) => laneKeys({ lanes: pairs.map(([o, d, set = 'main']) => ({ o, d, set })) });
const mfile = (series, extra = {}) => ({ group: 'crude-oil', u: 'kt', unit: 'Mt', dec: 1, from: '2024-01', base: 2024, to: '2026-09', reporters: [], series, ...extra });
const imp = (r, p, v = [1, 2, 3, 4]) => ({ r, f: 'M', p, v });
const LANES = lanesOf(['USA', 'NLD'], ['SAU', 'DEU'], ['NOR', 'DEU', 'history']);
const BEFORE = mfile([imp('NLD', 'USA'), imp('DEU', 'SAU'), imp('DEU', 'NOR'), imp('EU27', 'USA', [5, 6, 7, 8]), imp('EU27', 'GBR', [5, 6, 7, 8])]);
const check = (after, lanes = LANES) => compareLanesMonthly(MF, BEFORE, after, lanes);
ok('a monthly file that gains a month and revises a value passes', () => {
  const after = mfile([imp('NLD', 'USA', [1, 2.5, 3, 4, 5]), imp('DEU', 'SAU', [1, 2, 3, 4, 5]), imp('DEU', 'NOR', [1, 2, 3, 4, 5]), imp('EU27', 'USA', [5, 6, 7, 8, 9]), imp('EU27', 'GBR', [5, 6, 7, 8, 9])], { to: '2026-10' });
  assert.deepEqual(check(after), []);
  assert.deepEqual(check(BEFORE), []);
});
ok('a lane series of the last commit that is gone, though its lane is still a lane, is refused by name', () => {
  const p = check(mfile(BEFORE.series.filter((x) => x.r !== 'NLD')));
  assert.equal(p.length, 1, p.join('\n'));
  assert.match(p[0], /1 lane series of the last commit are gone, though their lanes are still in the lane file \(NLD from USA\)/);
  // the same through the file text, as the command reads it
  assert.ok(compareFile(MF, JSON.stringify(BEFORE), JSON.stringify(mfile(BEFORE.series.slice(1))), new Map(), LANES).some((x) => /lane series of the last commit are gone/.test(x)));
});
ok('a lane series with fewer leading months than in the last commit is refused', () => {
  const p = check(mfile([imp('NLD', 'USA', [1, 2]), ...BEFORE.series.slice(1)]));
  assert.equal(p.length, 1, p.join('\n'));
  assert.match(p[0], /1 lane series have fewer leading months than in the last commit \(NLD from USA \(4 months before, 2 now\)\)/);
});
ok('a first month that moved, and a last month that went back, are each refused', () => {
  assert.match(check(mfile(BEFORE.series, { from: '2025-01' }))[0], /the first month moved from 2024-01 to 2025-01/);
  assert.match(check(mfile(BEFORE.series, { to: '2026-08' }))[0], /the last month went back from 2026-09 to 2026-08/);
  assert.deepEqual(check(mfile(BEFORE.series, { to: '2026-10' })), []);
});
ok('a changed base year, with the first month unchanged, is accepted: the base follows the lane file', () => {
  assert.deepEqual(check(mfile(BEFORE.series, { base: 2025 })), []);
  assert.deepEqual(check(mfile(BEFORE.series, { base: 2025, reporters: [{ r: 'EU27', cover: { v: 0.2, y: 2025, tot: 1 } }] })), []);
});
ok('a bloc series that is gone is accepted: its origins are the largest of the moment', () => {
  assert.deepEqual(check(mfile(BEFORE.series.filter((x) => x.r !== 'EU27'))), []);
  assert.deepEqual(check(mfile([...BEFORE.series.filter((x) => x.r !== 'EU27'), imp('EU27', 'KAZ', [1, 2, 3])])), []);
});
ok('a series whose lane left the lane file may go; a series that matches no lane in its direction is not held', () => {
  assert.deepEqual(check(mfile(BEFORE.series.filter((x) => x.r !== 'DEU' || x.p !== 'SAU')), lanesOf(['USA', 'NLD'], ['NOR', 'DEU'])), []);
  // the lane NLD>USA is not the lane USA>NLD: an import is held by its origin and destination, in that direction
  assert.deepEqual(check(mfile(BEFORE.series.filter((x) => x.r !== 'NLD')), lanesOf(['NLD', 'USA'], ['SAU', 'DEU'], ['NOR', 'DEU'])), []);
  // an export (f X) has the origin as its reporter
  const x = { r: 'USA', f: 'X', p: 'NLD', v: [1, 2, 3] };
  const withExport = { ...BEFORE, series: [...BEFORE.series, x] };
  assert.equal(compareLanesMonthly(MF, withExport, mfile(BEFORE.series), LANES).length, 1);
  assert.deepEqual(compareLanesMonthly(MF, withExport, mfile(BEFORE.series), lanesOf(['NLD', 'USA'])), [], 'the lane the other way round is not the lane');
  // a lane of no set the monthly builder writes for is not held
  assert.deepEqual(check(mfile(BEFORE.series.filter((x2) => x2.r !== 'NLD')), lanesOf(['USA', 'NLD', 'other'], ['SAU', 'DEU'], ['NOR', 'DEU'])), []);
});
ok('the imports of the United States are held as a lane that ends in it: a series of the importer that is gone is refused, and one for the lane the other way round is not held', () => {
  const us = { r: 'USA', f: 'M', p: 'SAU', v: [1, 2, 3, 4] };
  const before = { ...BEFORE, series: [...BEFORE.series, us] };
  const lanes = lanesOf(['USA', 'NLD'], ['SAU', 'DEU'], ['NOR', 'DEU', 'history'], ['SAU', 'USA']);
  assert.deepEqual(compareLanesMonthly(MF, before, mfile(before.series), lanes), []);
  const gone = compareLanesMonthly(MF, before, mfile(BEFORE.series), lanes);
  assert.equal(gone.length, 1, gone.join('\n'));
  assert.match(gone[0], /1 lane series of the last commit are gone, though their lanes are still in the lane file \(USA from SAU\)/);
  assert.match(compareLanesMonthly(MF, before, mfile([...BEFORE.series, { ...us, v: [1, 2] }]), lanes)[0], /fewer leading months than in the last commit \(USA from SAU \(4 months before, 2 now\)\)/);
  assert.deepEqual(compareLanesMonthly(MF, before, mfile(BEFORE.series), lanesOf(['USA', 'SAU'], ['USA', 'NLD'], ['SAU', 'DEU'], ['NOR', 'DEU'])), [], 'the lane USA to SAU is not the lane SAU to USA');
  assert.deepEqual(compareLanesMonthly(MF, before, mfile(BEFORE.series), lanesOf(['USA', 'NLD'], ['SAU', 'DEU'], ['NOR', 'DEU'])), [], 'a lane that left the lane file may go');
});
ok('without the lane file only the first and the last month are held; index.json and other documents give no finding', () => {
  assert.deepEqual(compareLanesMonthly(MF, BEFORE, mfile([]), null), [], 'no lane file: no series is held');
  assert.equal(compareLanesMonthly(MF, BEFORE, mfile([], { from: '2025-01' }), null).length, 1);
  assert.deepEqual(compareLanesMonthly('freight/lanes-monthly/index.json', { groups: ['a'], to: '2026-09' }, { groups: [], to: '2026-08' }, LANES), []);
  assert.deepEqual(compareFile('freight/lanes-monthly/index.json', JSON.stringify({ groups: ['a'], to: '2026-09' }), JSON.stringify({ groups: ['a'], to: '2026-08' })), []);
  assert.deepEqual(compareLanesMonthly(MF, BEFORE, 'x', LANES), []);
});
// the totals of foreign and domestic exports of the base year, on the reporter of the United States' exports
const usx = (b, extra = {}) => ({ r: 'USA', f: 'X', p: 'NLD', v: [1, 2, 3, 4], b, ...extra });
const usReporter = (foreign) => ({ r: 'USA', f: 'X', s: 'census-trade-monthly', ...(foreign ? { foreign } : {}) });
const FOREIGN_BEFORE = mfile([usx(60.3), usx(5.5, { p: 'AUS' })], { reporters: [usReporter({ b: 4.5, d: 100.2 })] });
const foreignCheck = (after, lanes = lanesOf(['USA', 'NLD'], ['USA', 'AUS'])) => compareLanesMonthly(MF, FOREIGN_BEFORE, after, lanes);
ok('the totals of foreign exports that change with a file of December read again, or move with the base year, are accepted', () => {
  assert.deepEqual(foreignCheck(FOREIGN_BEFORE), []);
  assert.deepEqual(foreignCheck(mfile([usx(61.1), usx(5.5, { p: 'AUS' })], { reporters: [usReporter({ b: 4.9, d: 101.3 })] })), [], 'revised totals and a revised sum');
  assert.deepEqual(foreignCheck(mfile([usx(60.3), usx(5.5, { p: 'AUS' })], { reporters: [usReporter({ b: 4.5, d: 100.2 })] })), []);
});
ok('the totals that vanish while the base year and the base-year sums are unchanged are refused', () => {
  const p = foreignCheck(mfile([usx(60.3), usx(5.5, { p: 'AUS' })], { reporters: [usReporter()] }));
  assert.equal(p.length, 1, p.join('\n'));
  assert.match(p[0], /the totals of foreign and domestic exports of the base year \(foreign, on the United States' exports\) are gone, though the base year and the base-year sums of its series are the ones of the last commit/);
  // through the file text, as the command reads it
  assert.ok(compareFile(MF, JSON.stringify(FOREIGN_BEFORE), JSON.stringify(mfile([usx(60.3), usx(5.5, { p: 'AUS' })], { reporters: [usReporter()] })), new Map(), lanesOf(['USA', 'NLD'], ['USA', 'AUS'])).some((x) => /totals of foreign and domestic exports/.test(x)));
});
ok('the totals that vanish with a revised base year or a revised base-year sum are accepted', () => {
  assert.deepEqual(foreignCheck(mfile([usx(60.3), usx(5.5, { p: 'AUS' })], { base: 2025, reporters: [usReporter()] })), [], 'a new base year');
  assert.deepEqual(foreignCheck(mfile([usx(60.3), usx(5.6, { p: 'AUS' })], { reporters: [usReporter()] })), [], 'one base-year sum revised: the file of December was read again');
  assert.deepEqual(foreignCheck(mfile([usx(60.3, { p: 'DEU' })], { reporters: [usReporter()] }), lanesOf(['USA', 'DEU'])), [], 'no base-year sum in common: nothing says the base year is unchanged');
});
ok('a reporter that had no totals, or that is not the exporter, is not held to them', () => {
  const none = mfile([usx(60.3)], { reporters: [usReporter()] });
  assert.deepEqual(compareLanesMonthly(MF, none, mfile([usx(60.3)], { reporters: [usReporter()] }), lanesOf(['USA', 'NLD'])), []);
  const imports = mfile([usx(60.3)], { reporters: [{ r: 'USA', f: 'M', s: 'census-trade-monthly', foreign: { b: 1, d: 99 } }] });
  assert.deepEqual(compareLanesMonthly(MF, imports, mfile([usx(60.3)], { reporters: [{ r: 'USA', f: 'M', s: 'census-trade-monthly' }] }), lanesOf(['USA', 'NLD'])), []);
});
ok('a monthly file that was removed is refused when lane series of it are still lanes, and not otherwise', () => {
  assert.match(compareLanesMonthly(MF, BEFORE, null, LANES)[0], /the file was removed with 3 lane series that are still lanes of the lane file/);
  assert.deepEqual(compareLanesMonthly(MF, BEFORE, null, lanesOf(['XXX', 'YYY'])), []);
  assert.deepEqual(compareLanesMonthly(MF, BEFORE, null, null), []);
});

// the real files: the rule holds a real series only if its lane is found in the right direction, so every lane series of the tracked files must be found
const realDir = path.resolve(here, '../../data/freight');
const realGroups = JSON.parse(fs.readFileSync(path.join(realDir, 'lanes-monthly/index.json'), 'utf8')).groups;
const realOf = (g) => ({
  text: fs.readFileSync(path.join(realDir, 'lanes-monthly', `${g}.json`), 'utf8'),
  lanes: laneKeys(JSON.parse(fs.readFileSync(path.join(realDir, 'lanes', `${g}.json`), 'utf8'))),
});
ok('every series of the tracked monthly files that is not a bloc series is a lane of its lane file, in its direction (the exporter also has table-only partners)', () => {
  assert.ok(realGroups.length > 0);
  let tableOnly = 0;
  for (const g of realGroups) {
    const { text, lanes } = realOf(g);
    const key = (x) => (x.f === 'M' ? `${x.p}>${x.r}` : `${x.r}>${x.p}`);
    const mine = JSON.parse(text).series.filter((x) => x.r !== 'EU27');
    assert.ok(mine.length > 0, g);
    assert.ok(mine.some((x) => lanes.has(key(x))), g);
    // a member state's series is a lane; the United States and India also have the twelve largest partners of their tables, which need not be a lane and are not held
    assert.ok(mine.filter((x) => x.r !== 'USA' && x.r !== 'IND').every((x) => lanes.has(key(x))), `${g}: a series that no lane of the lane file stands behind`);
    tableOnly += mine.filter((x) => (x.r === 'USA' || x.r === 'IND') && !lanes.has(key(x))).length;
    assert.deepEqual(compareFile(`freight/lanes-monthly/${g}.json`, text, text, new Map(), lanes), [], g);
  }
  assert.ok(tableOnly > 0, 'some destination of the table of the United States is not a lane');
});
ok('on a tracked file: a lost lane series is refused, a changed base year and a lost bloc series are not', () => {
  const g = realGroups.includes('crude-oil') ? 'crude-oil' : realGroups[0];
  const { text, lanes } = realOf(g);
  const doc = JSON.parse(text);
  const rel = `freight/lanes-monthly/${g}.json`;
  const lane = doc.series.find((x) => x.r !== 'EU27');
  const lost = { ...doc, series: doc.series.filter((x) => x !== lane) };
  assert.ok(compareFile(rel, text, JSON.stringify(lost), new Map(), lanes).some((x) => x.includes(`${lane.r} from ${lane.p}`)));
  const rebased = { ...doc, base: doc.base + 1 };
  assert.deepEqual(compareFile(rel, text, JSON.stringify(rebased), new Map(), lanes), []);
  const bloc = doc.series.filter((x) => x.r === 'EU27');
  assert.ok(bloc.length > 0);
  // the bloc series of another month: the same number of them, other origins
  const churned = { ...doc, series: doc.series.map((x, i) => (x.r === 'EU27' ? { ...x, p: `Q${String(i).padStart(2, '0')}` } : x)) };
  assert.deepEqual(compareFile(rel, text, JSON.stringify(churned), new Map(), lanes), []);
  // and the lane rule alone has nothing against a bloc series that is only gone (the generic rule on rows may, past a tenth of them)
  assert.deepEqual(compareLanesMonthly(rel, doc, { ...doc, series: doc.series.filter((x) => x.r !== 'EU27') }, lanes), []);
});

// the command, in a small repository: HEAD holds a tracked group file and its lane file, the working tree what a rebuild gave
const mrepo = fs.mkdtempSync(path.join(os.tmpdir(), 'guard-monthly-'));
const mg = (...a) => execFileSync('git', a, { cwd: mrepo, stdio: 'ignore' });
const mwrite = (rel, text) => {
  fs.mkdirSync(path.dirname(path.join(mrepo, rel)), { recursive: true });
  fs.writeFileSync(path.join(mrepo, rel), text);
};
const G = realGroups.includes('crude-oil') ? 'crude-oil' : realGroups[0];
const realText = fs.readFileSync(path.join(realDir, 'lanes-monthly', `${G}.json`), 'utf8');
const realLane = fs.readFileSync(path.join(realDir, 'lanes', `${G}.json`), 'utf8');
mg('init', '-q');
mg('config', 'user.email', 'test@example.invalid');
mg('config', 'user.name', 'test');
mg('config', 'commit.gpgsign', 'false');
mwrite(`data/freight/lanes-monthly/${G}.json`, realText);
mwrite('data/freight/lanes-monthly/index.json', JSON.stringify({ groups: [G], to: '2026-09' }));
mwrite(`data/freight/lanes/${G}.json`, realLane);
mg('add', '-A');
mg('commit', '-q', '-m', 'last build');
const JOBM = ['data/freight', 'data/_status'];
ok('a monthly rebuild that gained a month, rebased the year and changed the bloc series passes the command', () => {
  const doc = JSON.parse(realText);
  doc.base += 1;
  doc.series = doc.series.map((x, i) => ({ ...x, p: x.r === 'EU27' ? `Q${String(i).padStart(2, '0')}` : x.p, v: [...x.v, x.v.at(-1)] }));
  mwrite(`data/freight/lanes-monthly/${G}.json`, JSON.stringify(doc));
  assert.deepEqual(guardRepo(mrepo, JOBM), []);
});
ok('a monthly rebuild that lost a lane series is refused by the command, and so is one whose lane file lost nothing and whose first month moved', () => {
  const doc = JSON.parse(realText);
  const lane = doc.series.find((x) => x.r !== 'EU27');
  mwrite(`data/freight/lanes-monthly/${G}.json`, JSON.stringify({ ...doc, series: doc.series.filter((x) => x !== lane) }));
  assert.ok(guardRepo(mrepo, JOBM).some((x) => x.includes(`${lane.r} from ${lane.p}`)), 'lost lane series');
  mwrite(`data/freight/lanes-monthly/${G}.json`, JSON.stringify({ ...doc, from: '2025-01' }));
  assert.ok(guardRepo(mrepo, JOBM).some((x) => /the first month moved from/.test(x)), 'moved from');
  // the lane left the lane file: the series may go
  const lanes = JSON.parse(realLane);
  lanes.lanes = lanes.lanes.filter((l) => !(l.o === lane.p && l.d === lane.r));
  mwrite(`data/freight/lanes/${G}.json`, JSON.stringify(lanes));
  mwrite(`data/freight/lanes-monthly/${G}.json`, JSON.stringify({ ...doc, series: doc.series.filter((x) => x !== lane) }));
  assert.ok(!guardRepo(mrepo, JOBM).some((x) => x.includes(`${lane.r} from ${lane.p}`)), 'the lane left the lane file');
});
ok('a monthly file removed from the folder is refused by the command while its lanes are still in the lane file', () => {
  mg('checkout', '--', '.');
  fs.rmSync(path.join(mrepo, `data/freight/lanes-monthly/${G}.json`));
  assert.ok(guardRepo(mrepo, JOBM).some((x) => /the file was removed with \d+ lane series/.test(x)));
});

// ---- the files of series that only grow (the table GROWING): the pace files of the grain pages, from the real files and from made ones
const paceDir = path.resolve(here, '../../data/commodities/pace');
const paceNames = fs.readdirSync(paceDir).filter((f) => f.endsWith('.json')).sort();
const PACE_REL = (f) => `commodities/pace/${f}`;
const paceText = (f) => fs.readFileSync(path.join(paceDir, f), 'utf8');
const paceDoc = (f) => JSON.parse(paceText(f));
const weeksOf2 = (doc) => doc.my.map((y) => y.w.length);
// a made file: marketing years of the lengths given (a week counts one), the latest Thursday of the file
const madePace = (lengths, through = '2026-12-03') => ({ id: 'corn', through, my: lengths.map((len, i) => ({ y: `20${20 + i}/${21 + i}`, k: `${20 + i}${21 + i}`, first: '2020-09-03', w: Array.from({ length: len }, (_, j) => 10 + j), done: i < lengths.length - 1 })) });
const growing = (before, after) => compareFile(PACE_REL('corn.json'), JSON.stringify(before), JSON.stringify(after));
ok('the table of the series that only grow names the pace folder, and a path is matched by its folder and its extension', () => {
  assert.ok(GROWING['commodities/pace'].arrays.includes('w'));
  assert.equal(growingRule('commodities/pace/corn.json'), GROWING['commodities/pace']);
  assert.equal(growingRule('commodities/pace/index.html'), null);
  assert.equal(growingRule('commodities/pace/sub/corn.json'), null);
  assert.equal(growingRule('commodities/corn.json'), null);
  assert.ok(paceNames.length > 0);
});
ok('an unchanged pace file passes, one that gained weeks or a marketing year passes, a revised value passes', () => {
  assert.deepEqual(growing(madePace([6, 5, 3]), madePace([6, 5, 3])), []);
  assert.deepEqual(growing(madePace([6, 5, 3]), madePace([6, 5, 4], '2026-12-10')), [], 'a week more');
  assert.deepEqual(growing(madePace([6, 5, 3]), madePace([6, 5, 3, 1], '2026-12-10')), [], 'a marketing year more');
  const revised = madePace([6, 5, 3]);
  revised.my[0].w[0] += 5;
  revised.my[1].w[2] -= 3;
  assert.deepEqual(growing(madePace([6, 5, 3]), revised), [], 'a June revision changes values, never lengths');
});
ok('a pace file whose marketing year lost a week is refused, and the message names the year', () => {
  const p = growing(madePace([6, 5, 3]), madePace([6, 4, 3]));
  assert.equal(p.length, 1, p.join('\n'));
  assert.match(p[0], /commodities\/pace\/corn\.json: 2021\/22: w has 4 values, 5 in the last commit/);
  assert.ok(growing(madePace([6, 5, 3]), madePace([6, 5, 0])).some((x) => x.includes('w has 0 values, 3 in the last commit')), 'the latest year emptied');
  assert.ok(growing(madePace([6, 5, 3]), { ...madePace([6, 5, 3]), my: madePace([6, 5, 3]).my.map((y, i) => (i === 0 ? { ...y, w: undefined } : y)) }).some((x) => x.includes('w has 0 values, 6 in the last commit')), 'an array that is gone');
});
ok('a pace file whose through went back, or that lost a marketing year, or whose list of years is gone, is refused', () => {
  const back = growing(madePace([6, 5, 3], '2026-12-10'), madePace([6, 5, 3], '2026-12-03'));
  assert.equal(back.length, 1, back.join('\n'));
  assert.match(back[0], /through went back from 2026-12-10 to 2026-12-03/);
  const gone = growing(madePace([6, 5, 3]), { ...madePace([6, 5, 3]), my: madePace([6, 5, 3]).my.slice(1) });
  assert.ok(gone.some((x) => /2020\/21 of the last commit is gone/.test(x)), gone.join('\n'));
  assert.ok(growing(madePace([6, 5, 3]), { id: 'corn', through: '2026-12-03' }).some((x) => /my is gone/.test(x)));
  assert.deepEqual(growing(madePace([6, 5, 3]), { id: 'corn' }).filter((x) => x.includes('went back')), [], 'a missing date is the validator\'s finding');
});
ok('the real pace files pass against themselves, and each fails when its latest marketing year loses its last week, when a year is gone and when through goes back', () => {
  for (const f of paceNames) {
    const text = paceText(f);
    assert.deepEqual(compareFile(PACE_REL(f), text, text), [], f);
    const doc = paceDoc(f);
    const last = doc.my.length - 1;
    assert.ok(last >= 1 && doc.my[last].w.length > 1, f);
    const shorter = paceDoc(f);
    shorter.my[last].w.pop();
    assert.ok(compareFile(PACE_REL(f), text, JSON.stringify(shorter)).some((x) => x.includes(`${doc.my[last].y}: w has ${doc.my[last].w.length - 1} values, ${doc.my[last].w.length} in the last commit`)), `${f}: a week less`);
    const fewer = paceDoc(f);
    fewer.my.shift();
    assert.ok(compareFile(PACE_REL(f), text, JSON.stringify(fewer)).some((x) => x.includes(`${doc.my[0].y} of the last commit is gone`)), `${f}: a year gone`);
    const earlier = paceDoc(f);
    earlier.through = doc.my[0].first;
    assert.ok(compareFile(PACE_REL(f), text, JSON.stringify(earlier)).some((x) => x.includes('through went back')), `${f}: through back`);
    // the longest of the real years that a revision could touch: every value changed by a tenth, no length moved
    const revised = paceDoc(f);
    for (const y of revised.my) y.w = y.w.map((v) => Math.round(v * 11) / 10);
    assert.deepEqual(compareFile(PACE_REL(f), text, JSON.stringify(revised)), [], `${f}: a revision of the values`);
    assert.deepEqual(weeksOf2(revised), weeksOf2(doc));
  }
});
ok('a table line is all a new folder needs: the same function holds a flat file with one array and a date', () => {
  const rule = { date: 'to', arrays: ['v'] };
  assert.deepEqual(compareGrowing('x/a.json', { to: '2026-10', v: [1, 2, 3] }, { to: '2026-11', v: [1, 2, 3, 4] }, rule), []);
  assert.equal(compareGrowing('x/a.json', { to: '2026-10', v: [1, 2, 3] }, { to: '2026-10', v: [1, 2] }, rule).length, 1);
  assert.equal(compareGrowing('x/a.json', { to: '2026-10', v: [1, 2, 3] }, { to: '2026-09', v: [1, 2, 3] }, rule).length, 1);
  assert.match(compareGrowing('x/a.json', { v: [1] }, null, rule)[0], /the file was removed/);
});
// the command, in a small repository: HEAD holds the pace files, the working tree what the step gave
const paceRepo = fs.mkdtempSync(path.join(os.tmpdir(), 'guard-pace-'));
const pcg = (...a) => execFileSync('git', a, { cwd: paceRepo, stdio: 'ignore' });
const pcwrite = (rel, text) => {
  fs.mkdirSync(path.dirname(path.join(paceRepo, rel)), { recursive: true });
  fs.writeFileSync(path.join(paceRepo, rel), text);
};
pcg('init', '-q');
pcg('config', 'user.email', ['test', 'example.invalid'].join('@'));
pcg('config', 'user.name', 'test');
pcg('config', 'commit.gpgsign', 'false');
for (const f of paceNames) pcwrite(`data/commodities/pace/${f}`, paceText(f));
pcg('add', '-A');
pcg('commit', '-q', '-m', 'last update');
const JOBPACE = ['data/commodities/pace', 'data/_status'];
ok('a weekly step that added a week to every pace file passes the command', () => {
  for (const f of paceNames) {
    const doc = paceDoc(f);
    const y = doc.my.at(-1);
    y.w.push(y.w.at(-1));
    pcwrite(`data/commodities/pace/${f}`, JSON.stringify(doc));
  }
  assert.deepEqual(guardRepo(paceRepo, JOBPACE), []);
});
ok('a file that lost a week, one whose through went back and one that was removed are each refused by the command', () => {
  const [a, b, c] = paceNames;
  pcg('checkout', '--', '.');
  const doc = paceDoc(a);
  doc.my.at(-1).w.pop();
  pcwrite(`data/commodities/pace/${a}`, JSON.stringify(doc));
  const back = paceDoc(b);
  back.through = doc.my[0].first;
  pcwrite(`data/commodities/pace/${b}`, JSON.stringify(back));
  fs.rmSync(path.join(paceRepo, `data/commodities/pace/${c}`));
  const p = guardRepo(paceRepo, JOBPACE);
  assert.ok(p.some((x) => x.startsWith(PACE_REL(a)) && x.includes('w has')), p.join('\n'));
  assert.ok(p.some((x) => x.startsWith(PACE_REL(b)) && x.includes('through went back')), p.join('\n'));
  assert.ok(p.some((x) => x.startsWith(PACE_REL(c)) && x.includes('the file was removed')), p.join('\n'));
});
fs.rmSync(paceRepo, { recursive: true, force: true });

// the country profiles: a row that leaves takes its history with it, which is judged by the list of rows; the histories are judged once over the folder
const HIST = [20, 21, 22, 20, 21, 22]; // the lengths of the yearly histories (hv, hr) of the six rows that carry one
const years = (k) => Array.from({ length: k }, (_, i) => 100 + i);
const profile = (c, { drop = [], cut = 1, grow = 0, extra = 0 } = {}) => ({
  c,
  exports: [
    ...HIST.map((k, i) => ({ p: `P${i}`, v: 10 + i, hv: years(Math.floor(k * cut) + grow), hr: years(Math.floor(k * cut) + grow) })).filter((_, i) => !drop.includes(i)),
    ...Array.from({ length: 5 + extra }, (_, i) => ({ p: `Q${i}`, v: 1 + i })),
  ],
});
ok('a row that leaves a profile with its history is no problem for the profile, and still two for another family', () => {
  const before = JSON.stringify(profile('ETH'));
  const after = JSON.stringify(profile('ETH', { drop: [2] }));
  assert.deepEqual(compareFile('countries/profiles/ETH.json', before, after), []);
  const other = compareFile('commodities/x.json', before, after);
  assert.equal(other.length, 2, other.join('\n'));
  assert.ok(other.some((x) => x === 'commodities/x.json: $.exports[].hv lost 22 of its 126 rows, more than a tenth'), other.join('\n'));
  assert.ok(other.some((x) => x === 'commodities/x.json: $.exports[].hr lost 22 of its 126 rows, more than a tenth'), other.join('\n'));
  // a path that only looks like a profile is another family
  assert.equal(isProfile('countries/profiles/ETH.json'), true);
  assert.equal(isProfile('countries/profiles/sub/ETH.json'), false);
  assert.equal(isProfile('countries/index.json'), false);
  assert.equal(compareFile('countries/profiles/sub/ETH.json', before, after).length, 2);
});
ok('a profile that loses 2 of the 11 rows of its list of rows is refused: the rule on the lists of rows is kept', () => {
  const p = compareFile('countries/profiles/ETH.json', JSON.stringify(profile('ETH')), JSON.stringify(profile('ETH', { drop: [0], extra: -1 })));
  assert.ok(p.some((x) => x === 'countries/profiles/ETH.json: $.exports lost 2 of its 11 rows, more than a tenth'), p.join('\n'));
  assert.equal(p.length, 1, p.join('\n'));
  // one row of the 11 is under a tenth
  assert.deepEqual(compareFile('countries/profiles/ETH.json', JSON.stringify(profile('ETH')), JSON.stringify(profile('ETH', { drop: [0] }))), []);
});
ok('compareProfileFolder counts a file that was added or removed, a file that does not parse is left to the validator', () => {
  const doc = JSON.stringify(profile('ETH'));
  assert.deepEqual(compareProfileFolder([{ before: doc, after: doc }]), []);
  assert.deepEqual(compareProfileFolder([{ before: null, after: doc }]), []);
  const gone = compareProfileFolder([{ before: doc, after: null }]);
  assert.equal(gone.length, 2, gone.join('\n'));
  assert.deepEqual(compareProfileFolder([{ before: doc, after: 'not json' }]), []);
  // the files that did not change count on both sides: a small loss among many is not a tenth of the folder
  const kept = new Map([['$.exports[].hv', 1000], ['$.exports[].hr', 1000]]);
  assert.deepEqual(compareProfileFolder([{ before: doc, after: JSON.stringify(profile('ETH', { drop: [2] })) }], kept), []);
});
const prepoDir = fs.mkdtempSync(path.join(os.tmpdir(), 'guard-profiles-'));
const prg = (...a) => execFileSync('git', a, { cwd: prepoDir, stdio: 'ignore' });
const PROFILES = Array.from({ length: 12 }, (_, i) => `C${String(i).padStart(2, '0')}`);
const prwrite = (c, doc) => {
  fs.mkdirSync(path.join(prepoDir, 'data/countries/profiles'), { recursive: true });
  fs.writeFileSync(path.join(prepoDir, `data/countries/profiles/${c}.json`), JSON.stringify(doc));
};
prg('init', '-q');
prg('config', 'user.email', ['test', 'example.invalid'].join('@'));
prg('config', 'user.name', 'test');
prg('config', 'commit.gpgsign', 'false');
for (const c of PROFILES) prwrite(c, profile(c));
prg('add', '-A');
prg('commit', '-q', '-m', 'last update');
const reset = () => PROFILES.forEach((c) => prwrite(c, profile(c)));
ok('through the command: a profile that loses a row and its history is accepted, in a folder of twelve', () => {
  prwrite('C03', profile('C03', { drop: [2] }));
  assert.deepEqual(guardRepo(prepoDir), []);
  assert.deepEqual(guardRepo(prepoDir, ['data/countries/profiles']), []);
  reset();
});
ok('through the command: histories cut to half in every profile are refused, with a message that names the folder', () => {
  for (const c of PROFILES) prwrite(c, profile(c, { cut: 0.5 }));
  const p = guardRepo(prepoDir);
  const total = PROFILES.length * HIST.reduce((a, k) => a + k, 0);
  const lost = PROFILES.length * HIST.reduce((a, k) => a + k - Math.floor(k * 0.5), 0);
  assert.deepEqual(p, [
    `countries/profiles/: $.exports[].hv lost ${lost} of its ${total} rows over the folder's files, more than a tenth`,
    `countries/profiles/: $.exports[].hr lost ${lost} of its ${total} rows over the folder's files, more than a tenth`,
  ]);
  assert.ok(p.every((x) => /\blost\b/.test(x)));
  reset();
});
ok('through the command: one changed profile whose nested lists grew is accepted among unchanged ones, and a removed profile is counted', () => {
  prwrite('C07', profile('C07', { grow: 3 }));
  assert.deepEqual(guardRepo(prepoDir), []);
  reset();
  fs.rmSync(path.join(prepoDir, 'data/countries/profiles/C01.json'));
  assert.deepEqual(guardRepo(prepoDir), [], 'one file of twelve is under a tenth of the files and of the histories');
  fs.rmSync(path.join(prepoDir, 'data/countries/profiles/C02.json'));
  const p = guardRepo(prepoDir);
  assert.ok(p.includes("countries/profiles/: $.exports[].hv lost 252 of its 1512 rows over the folder's files, more than a tenth"), p.join('\n'));
  assert.ok(p.includes('data/countries/profiles/: 2 of its 12 files were removed, more than a tenth'), p.join('\n'));
  reset();
});
ok('through the command: a loss of 3 rows of one profile is refused by the file, the folder is not asked', () => {
  prwrite('C05', profile('C05', { drop: [0, 1, 2] }));
  const p = guardRepo(prepoDir);
  assert.deepEqual(p, ['countries/profiles/C05.json: $.exports lost 3 of its 11 rows, more than a tenth']);
  reset();
});
ok('through the command: a changed profile that the paths leave out judges nothing', () => {
  for (const c of PROFILES) prwrite(c, profile(c, { cut: 0.5 }));
  assert.equal(guardRepo(prepoDir).length, 2);
  assert.deepEqual(guardRepo(prepoDir, ['data/prices', 'data/_status']), []);
  reset();
});
fs.rmSync(prepoDir, { recursive: true, force: true });

fs.rmSync(mrepo, { recursive: true, force: true });
console.log(`guard-data: ${n} checks passed`);
