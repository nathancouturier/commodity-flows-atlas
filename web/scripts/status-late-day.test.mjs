/**
 * The day a monthly source is called late (src/lib/status.ts, monthLate and the rows of the freshness table): a source that the annual job reads on the
 * evening of the 15th (the two customs sources, kinds month-lag3 and month-lag4) is on time through the whole of that day and late from 00:00 UTC of the
 * 16th; a series that is read every week (kind month) is late from the 15th. The instants are tested on both sides of each limit, and the weekly check's
 * own time (Monday 13:37 UTC) on the two Mondays that are the 15th. The same instants are tested in Python in pipeline/tests/test_update_jobs.py.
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
const { monthLate, MONTH_LAG } = await import(out);
let n = 0;
const at = (iso) => Date.parse(iso);

/** The row of a customs or price source whose last check was a day before `now` and whose data end at `latest`. */
async function row(key, latest, now) {
  const entry = { consecutive_failures: 0, last_success: new Date(now - 86400e3).toISOString().replace('.000Z', 'Z'), data_to: latest, state: {} };
  globalThis.fetch = async () => ({ ok: true, json: async () => ({ updated: '2026-12-02T00:00:00Z', sources: { [key]: entry } }) });
  const { loadStatus } = await import(`${out}?n=${++n}`);
  return (await loadStatus(now)).rows.find((r) => r.key === key);
}

test('a kind that the job reads on the 15th is on time at 23:59:59 UTC of the 15th and late at 00:00:00 UTC of the 16th', () => {
  // month-lag3: latest 2026-10, the limit day is the 15th of January 2027; month-lag4: latest 2026-09, the same day
  for (const [kind, latest] of [['month-lag3', '2026-10'], ['month-lag4', '2026-09']]) {
    assert.equal(monthLate(latest, at('2027-01-15T00:00:00Z'), kind), false, `${kind}: the first second of the 15th`);
    assert.equal(monthLate(latest, at('2027-01-15T22:17:00Z'), kind), false, `${kind}: the hour of the job`);
    assert.equal(monthLate(latest, at('2027-01-15T23:59:59Z'), kind), false, `${kind}: the last second of the 15th`);
    assert.equal(monthLate(latest, at('2027-01-16T00:00:00Z'), kind), true, `${kind}: the first second of the 16th`);
    assert.equal(monthLate(latest, at('2027-01-17T12:00:00Z'), kind), true, `${kind}: later`);
  }
});

test('the kind read every week is late from the 15th, as it was: on time at 00:00:00 UTC of the 15th itself and late a second after', () => {
  assert.equal(monthLate('2026-10', at('2026-12-14T23:59:59Z'), 'month'), false);
  assert.equal(monthLate('2026-10', at('2026-12-15T00:00:00Z'), 'month'), false);
  assert.equal(monthLate('2026-10', at('2026-12-15T00:00:01Z'), 'month'), true);
  assert.equal(monthLate('2026-10', at('2026-12-15T12:00:00Z'), 'month'), true);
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
  assert.equal(monthLate('2026-11', at('2027-03-15T23:59:59Z'), 'month-lag4'), false);
  assert.equal(monthLate('2026-11', at('2027-03-16T00:00:00Z'), 'month-lag4'), true);
  // latest 2026-12 and a lag of three: the 15th of March 2027
  assert.equal(monthLate('2026-12', at('2027-03-15T23:59:59Z'), 'month-lag3'), false);
  assert.equal(monthLate('2026-12', at('2027-03-16T00:00:00Z'), 'month-lag3'), true);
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

test('a price series read every week is late on that Monday at 13:37 UTC: the 15th is its limit day', async () => {
  const r = await row('wb-pink', '2026-12', at('2027-02-15T13:37:00Z'));
  assert.equal(r.health, 'stale');
  const before = await row('wb-pink', '2026-12', at('2027-02-14T13:37:00Z'));
  assert.equal(before.health, 'ok', before.why);
});
