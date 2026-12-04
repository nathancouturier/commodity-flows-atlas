/**
 * The day a monthly source is called late (src/lib/status.ts, monthLate and the rows of the freshness table): a source that the annual job reads on the
 * evening of the 15th (the two customs sources, kinds month-lag3 and month-lag4) is on time through the 15th, the 16th and the 17th and late from 00:00 UTC
 * of the 18th (READ_MARGIN_DAYS, the days from 00:00 UTC of the 15th that the job has to read the source and republish the site); a series that is read every week
 * (kind month) is late from the 15th. The instants are tested on both sides of each limit, and the weekly check's own time (Monday 13:37 UTC) on the
 * Mondays that are the 15th, the 16th, the 17th and the 18th. The same instants are tested in Python in pipeline/tests/test_staleness_late_day.py.
 *
 *     node --test web/scripts/status-late-day.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { build } from 'esbuild';

const here = path.dirname(fileURLToPath(import.meta.url));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'status-late-day-'));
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
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));
const { monthLate, MONTH_LAG, READ_MARGIN_DAYS } = await import(out);
let n = 0;
const at = (iso) => Date.parse(iso);

/** The row of a customs or price source whose last check was a day before `now` and whose data end at `latest`. */
async function row(key, latest, now) {
  const entry = { consecutive_failures: 0, last_success: new Date(now - 86400e3).toISOString().replace('.000Z', 'Z'), data_to: latest, state: {} };
  globalThis.fetch = async () => ({ ok: true, json: async () => ({ updated: '2026-12-02T00:00:00Z', sources: { [key]: entry } }) });
  const { loadStatus } = await import(`${out}?n=${++n}`);
  return (await loadStatus(now)).rows.find((r) => r.key === key);
}

test('a kind that the job reads on the 15th is on time at 23:59:59 UTC of the 17th and late at 00:00:00 UTC of the 18th', () => {
  // month-lag3: latest 2026-10, the limit day is the 15th of January 2027; month-lag4: latest 2026-09, the same day
  for (const [kind, latest] of [['month-lag3', '2026-10'], ['month-lag4', '2026-09']]) {
    assert.equal(monthLate(latest, at('2027-01-15T00:00:00Z'), kind), false, `${kind}: the first second of the 15th`);
    assert.equal(monthLate(latest, at('2027-01-15T22:17:00Z'), kind), false, `${kind}: the hour of the job`);
    assert.equal(monthLate(latest, at('2027-01-15T23:59:59Z'), kind), false, `${kind}: the last second of the 15th`);
    assert.equal(monthLate(latest, at('2027-01-16T00:00:00Z'), kind), false, `${kind}: the first second of the 16th`);
    assert.equal(monthLate(latest, at('2027-01-16T13:37:00Z'), kind), false, `${kind}: the hour of the weekly check`);
    assert.equal(monthLate(latest, at('2027-01-16T23:59:59Z'), kind), false, `${kind}: the last second of the 16th`);
    assert.equal(monthLate(latest, at('2027-01-17T00:00:00Z'), kind), false, `${kind}: the first second of the 17th`);
    assert.equal(monthLate(latest, at('2027-01-17T12:00:00Z'), kind), false, `${kind}: the middle of the 17th`);
    assert.equal(monthLate(latest, at('2027-01-17T23:59:59Z'), kind), false, `${kind}: the last second of the 17th`);
    assert.equal(monthLate(latest, at('2027-01-18T00:00:00Z'), kind), true, `${kind}: the first second of the 18th`);
    assert.equal(monthLate(latest, at('2027-01-18T12:00:00Z'), kind), true, `${kind}: later`);
    assert.equal(monthLate(latest, at('2027-01-19T12:00:00Z'), kind), true, `${kind}: the day after`);
  }
});

test('the margin is a named constant of three days, and the 18th at 00:00 UTC is that many days after the 15th at 00:00 UTC', () => {
  assert.equal(READ_MARGIN_DAYS, 3);
  const limit = at('2027-01-15T00:00:00Z') + READ_MARGIN_DAYS * 86400e3;
  assert.equal(limit, at('2027-01-18T00:00:00Z'));
  assert.equal(monthLate('2026-10', limit - 1000, 'month-lag3'), false);
  assert.equal(monthLate('2026-10', limit, 'month-lag3'), true);
});

test('the kind read every week is late from the 15th, as it was: on time at 00:00:00 UTC of the 15th itself and late a second after', () => {
  assert.equal(monthLate('2026-10', at('2026-12-14T23:59:59Z'), 'month'), false);
  assert.equal(monthLate('2026-10', at('2026-12-15T00:00:00Z'), 'month'), false);
  assert.equal(monthLate('2026-10', at('2026-12-15T00:00:01Z'), 'month'), true);
  assert.equal(monthLate('2026-10', at('2026-12-15T12:00:00Z'), 'month'), true);
  assert.equal(monthLate('2026-10', at('2026-12-16T23:59:59Z'), 'month'), true);
  assert.equal(monthLate('2026-10', at('2026-12-17T00:00:00Z'), 'month'), true);
  // with no kind given it is the kind `month`
  assert.equal(monthLate('2026-10', at('2026-12-15T12:00:00Z')), true);
  assert.equal(monthLate('2026-10', at('2026-12-14T12:00:00Z')), false);
});

test('a kind with no lag, and a text that is not a month, are never late', () => {
  assert.equal(monthLate('2026-10', at('2030-01-01T00:00:00Z'), 'day'), false);
  assert.equal(monthLate('2026-1', at('2030-01-01T00:00:00Z'), 'month'), false);
  assert.deepEqual({ ...MONTH_LAG }, { month: 2, 'month-lag3': 3, 'month-lag4': 4 });
});

test('the limit day in a later year: the lag crosses the year end', () => {
  // latest 2026-11 and a lag of four months: the 15th of March 2027
  assert.equal(monthLate('2026-11', at('2027-03-17T23:59:59Z'), 'month-lag4'), false);
  assert.equal(monthLate('2026-11', at('2027-03-18T00:00:00Z'), 'month-lag4'), true);
  // latest 2026-12 and a lag of three: the 15th of March 2027
  assert.equal(monthLate('2026-12', at('2027-03-17T23:59:59Z'), 'month-lag3'), false);
  assert.equal(monthLate('2026-12', at('2027-03-18T00:00:00Z'), 'month-lag3'), true);
});

test('the weekly check, Monday 15 February 2027 at 13:37 UTC: the Census row holding November is on time, and is late a week after if no month came', async () => {
  const monday = at('2027-02-15T13:37:00Z');
  assert.equal(new Date(monday).getUTCDay(), 1, 'it is a Monday');
  const on = await row('customs-census', '2026-11', monday);
  assert.equal(on.health, 'ok', on.why);
  const week = await row('customs-census', '2026-11', at('2027-02-22T13:37:00Z'));
  assert.equal(week.health, 'stale');
  assert.match(week.why, /newer month should have been published/);
});

test('the weekly check, Monday 15 March 2027 at 13:37 UTC: the Eurostat row holding November is on time, and is late a week after if no month came', async () => {
  const monday = at('2027-03-15T13:37:00Z');
  assert.equal(new Date(monday).getUTCDay(), 1, 'it is a Monday');
  const on = await row('customs-comext', '2026-11', monday);
  assert.equal(on.health, 'ok', on.why);
  const week = await row('customs-comext', '2026-11', at('2027-03-22T13:37:00Z'));
  assert.equal(week.health, 'stale');
});

test('the weekly check, Monday 16 August 2027 at 13:37 UTC: neither customs row is late, the check comes the day after the reading', async () => {
  const monday = at('2027-08-16T13:37:00Z');
  assert.equal(new Date(monday).getUTCDay(), 1, 'it is a Monday');
  const census = await row('customs-census', '2027-05', monday);
  assert.equal(census.health, 'ok', census.why);
  const comext = await row('customs-comext', '2027-04', monday);
  assert.equal(comext.health, 'ok', comext.why);
});

test('the weekly check, Monday 17 May 2027 at 13:37 UTC: neither customs row is late, the check is 39 hours 20 minutes after the start of the job and inside the margin', async () => {
  const monday = at('2027-05-17T13:37:00Z');
  assert.equal(new Date(monday).getUTCDay(), 1, 'it is a Monday');
  const census = await row('customs-census', '2027-02', monday);
  assert.equal(census.health, 'ok', census.why);
  const comext = await row('customs-comext', '2027-01', monday);
  assert.equal(comext.health, 'ok', comext.why);
});

test('the weekly check, Monday 18 January 2027 at 13:37 UTC: both customs rows are late if the job has not committed, and a month read since makes them on time', async () => {
  const monday = at('2027-01-18T13:37:00Z');
  assert.equal(new Date(monday).getUTCDay(), 1, 'it is a Monday');
  const census = await row('customs-census', '2026-10', monday);
  assert.equal(census.health, 'stale');
  assert.match(census.why, /newer month should have been published/);
  const comext = await row('customs-comext', '2026-09', monday);
  assert.equal(comext.health, 'stale');
  assert.match(comext.why, /newer month should have been published/);
  assert.equal((await row('customs-census', '2026-11', monday)).health, 'ok');
  assert.equal((await row('customs-comext', '2026-10', monday)).health, 'ok');
});

test('a price series read every week is late on that Monday at 13:37 UTC: the 15th is its limit day', async () => {
  const r = await row('wb-pink', '2026-12', at('2027-02-15T13:37:00Z'));
  assert.equal(r.health, 'stale');
  const before = await row('wb-pink', '2026-12', at('2027-02-14T13:37:00Z'));
  assert.equal(before.health, 'ok', before.why);
});
