/**
 * The check that a data job's validator skips. A data job installs none of the site's packages, so scripts/validate-infra.mjs cannot import
 * `topojson-client` there: it skips the check that a point of the infrastructure layer lies inside its country, and says so in a warning.
 * Here validate-data.mjs runs from a copy of the scripts placed where that package cannot be resolved, against the data of this tree: it
 * must still exit 0 with that one warning, and every other check must still run (the same count of files as the full run, and a fault in
 * the registry still fails it).
 *
 *     node --test web/scripts/validate-skip.test.mjs
 */
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '../..');
const WARNING = 'infrastructure: no country polygons available (ERR_MODULE_NOT_FOUND), the "point inside its country" check is skipped';
let tmp;
const runFrom = (dir) => spawnSync(process.execPath, [path.join(dir, 'web', 'scripts', 'validate-data.mjs')], { encoding: 'utf8', cwd: dir });
const summary = (r) => /^data OK: (\d+) files$/m.exec(r.stdout)?.[1];

/** A folder outside web/ and outside the repository (no node_modules folder above it) holding a copy of the scripts. */
function withScripts(prefix) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), prefix));
  fs.mkdirSync(path.join(dir, 'web', 'scripts'), { recursive: true });
  for (const f of fs.readdirSync(here)) if (f.endsWith('.mjs') && !f.endsWith('.test.mjs')) fs.copyFileSync(path.join(here, f), path.join(dir, 'web', 'scripts', f));
  return dir;
}

before(() => {
  tmp = withScripts('validate-skip-');
  // the validator reads ../../data and, for the ports table, ../../pipeline/cache: the tree's own folders, not copied
  fs.symlinkSync(path.join(repo, 'data'), path.join(tmp, 'data'), 'dir');
  fs.symlinkSync(path.join(repo, 'pipeline'), path.join(tmp, 'pipeline'), 'dir');
});
after(() => fs.rmSync(tmp, { recursive: true, force: true }));

test('the scripts cannot resolve the package from where they run', () => {
  const probe = spawnSync(process.execPath, ['--input-type=module', '-e', "await import('topojson-client')"], { encoding: 'utf8', cwd: path.join(tmp, 'web', 'scripts') });
  assert.notEqual(probe.status, 0);
  assert.match(probe.stderr, /ERR_MODULE_NOT_FOUND/);
});

test('without the package the validator exits 0, says what it skipped and still runs the other checks', () => {
  const r = runFrom(tmp);
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.stderr, /^1 warning\(s\):$/m);
  assert.ok(r.stderr.split('\n').includes(`  ${WARNING}`), r.stderr);
  const files = summary(r);
  assert.ok(files && Number(files) > 0, r.stdout);
  // the same data checked with the package available (the tree's own folder) counts the same files
  const full = spawnSync(process.execPath, [path.join(here, 'validate-data.mjs')], { encoding: 'utf8' });
  assert.equal(full.status, 0, full.stderr);
  assert.equal(files, summary(full));
});

test('the other checks are not skipped with it: a fault in the registry fails the run', () => {
  const dir = withScripts('validate-skip-bad-');
  try {
    fs.mkdirSync(path.join(dir, 'data'));
    for (const f of fs.readdirSync(path.join(repo, 'data'))) if (f !== 'sources.json') fs.symlinkSync(path.join(repo, 'data', f), path.join(dir, 'data', f));
    fs.symlinkSync(path.join(repo, 'pipeline'), path.join(dir, 'pipeline'), 'dir');
    const reg = JSON.parse(fs.readFileSync(path.join(repo, 'data', 'sources.json'), 'utf8'));
    reg[0].released = 'not a day';
    fs.writeFileSync(path.join(dir, 'data', 'sources.json'), JSON.stringify(reg));
    const r = runFrom(dir);
    assert.equal(r.status, 1);
    assert.match(r.stderr, /sources\.json/);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});
