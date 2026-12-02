/**
 * The line of counts at the top of the About window (src/lib/scope.ts). The module has no import, so Node runs the TypeScript file as it is.
 * The five counts are recounted from the files the page reads, with the rule the page applies, so that no number is typed here.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { scopeLine } from '../src/lib/scope.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const data = (rel) => JSON.parse(read(`../../data/${rel}`));

const ALL = { release: 13, commodities: 51, routes: 301, vesselClasses: 20, chokepoints: 30, infrastructure: 657 };

test('all five counts read as a list with "and" before the last, as of the release', () => {
  assert.equal(
    scopeLine(ALL),
    'As of release 13 the atlas holds 51 commodities, 301 freight routes, 20 vessel classes, 30 chokepoints and 657 infrastructure assets.',
  );
});

test('a count that is missing, zero, negative, fractional or not a number leaves its noun out and nothing else', () => {
  assert.equal(
    scopeLine({ ...ALL, routes: null }),
    'As of release 13 the atlas holds 51 commodities, 20 vessel classes, 30 chokepoints and 657 infrastructure assets.',
  );
  for (const bad of [undefined, null, 0, -4, 2.5, NaN, Infinity, '12']) {
    assert.equal(scopeLine({ ...ALL, vesselClasses: bad }), 'As of release 13 the atlas holds 51 commodities, 301 freight routes, 30 chokepoints and 657 infrastructure assets.', String(bad));
  }
  assert.equal(scopeLine({ release: 13, commodities: 51, infrastructure: 657 }), 'As of release 13 the atlas holds 51 commodities and 657 infrastructure assets.');
  assert.equal(scopeLine({ release: 13, chokepoints: 30 }), 'As of release 13 the atlas holds 30 chokepoints.', 'one item has no "and"');
});

test('with no count at all there is no sentence', () => {
  assert.equal(scopeLine({}), '');
  assert.equal(scopeLine({ release: 13 }), '');
  assert.equal(scopeLine({ release: 13, commodities: 0, routes: null, vesselClasses: undefined }), '');
});

test('the nouns agree in number: one of a kind is singular', () => {
  assert.equal(
    scopeLine({ release: 13, commodities: 1, routes: 1, vesselClasses: 1, chokepoints: 1, infrastructure: 1 }),
    'As of release 13 the atlas holds 1 commodity, 1 freight route, 1 vessel class, 1 chokepoint and 1 infrastructure asset.',
  );
  assert.equal(scopeLine({ commodities: 2 }), 'The atlas holds 2 commodities.');
});

test('a thousands separator is a comma from 1,000', () => {
  assert.equal(scopeLine({ infrastructure: 999 }), 'The atlas holds 999 infrastructure assets.');
  assert.equal(scopeLine({ infrastructure: 1000 }), 'The atlas holds 1,000 infrastructure assets.');
  assert.equal(scopeLine({ infrastructure: 1234567 }), 'The atlas holds 1,234,567 infrastructure assets.');
});

test('without a release the sentence starts "The atlas holds"; a release that is not a positive whole number counts as none', () => {
  for (const none of [undefined, null, '', ' ', 0, '0', -1, 1.5, 'x', '12a', NaN]) {
    assert.equal(scopeLine({ release: none, commodities: 3 }), 'The atlas holds 3 commodities.', String(none));
  }
  assert.equal(scopeLine({ release: '13', commodities: 3 }), 'As of release 13 the atlas holds 3 commodities.', 'the release as the build gives it, a string');
});

test('the nouns are the words Search uses for the same kinds', () => {
  const search = read('../src/lib/search.ts');
  const one = (kind) => new RegExp(`kind: '${kind}', label: '[^']+', one: '([^']+)'`).exec(search)?.[1];
  const line = scopeLine({ commodities: 1, routes: 1, vesselClasses: 1, chokepoints: 1, infrastructure: 1 });
  for (const kind of ['commodity', 'route', 'vessel', 'chokepoint', 'infra']) {
    const noun = one(kind);
    assert.ok(noun, `lib/search.ts names the kind ${kind}`);
    assert.ok(line.includes(`1 ${noun}`), `the line says "1 ${noun}"`);
  }
});

test('the line carries no year, no source and no word beyond the five nouns', () => {
  const line = scopeLine(ALL);
  assert.ok(!/\b(19|20)\d{2}\b/.test(line), 'no year');
  assert.ok(!/\b(source|price|lane|flow)s?\b/i.test(line), 'no source, price, lane or flow');
});

// ---------------------------------------------------------------- the real files: what the page counts

/** The files `loadInfra()` reads, from the constant in the source (the page's own list). */
function infraFiles() {
  const m = /const FILES = \[([^\]]+)\];/.exec(read('../src/map/modules/infrastructure.ts'));
  assert.ok(m, 'infrastructure.ts has the FILES constant');
  const names = [...m[1].matchAll(/'([^']+)'/g)].map((x) => x[1]);
  assert.ok(names.length > 0);
  return names;
}

/**
 * loadInfra()'s own rule over the parsed files (null for a file that is not there): a feature with an id and a geometry, a line with
 * coordinates, one per type and id (the key is taken before the coordinates are looked at, as the page does).
 */
function countInfra(files) {
  const lineCoords = (g) => {
    if (g.type === 'LineString') return g.coordinates;
    if (g.type === 'MultiLineString') return g.coordinates.flat();
    return [];
  };
  const seen = new Set();
  let count = 0;
  for (const fc of files) {
    if (!fc || !Array.isArray(fc.features)) continue;
    for (const f of fc.features) {
      const props = f.properties;
      if (!props || !props.id || !f.geometry) continue;
      const key = `${props.type}:${props.id}`;
      if (seen.has(key)) continue;
      seen.add(key);
      if (f.geometry.type !== 'Point' && !lineCoords(f.geometry).length) continue;
      count++;
    }
  }
  return count;
}

const infraFileContents = () =>
  infraFiles().map((name) => {
    const file = path.join(here, `../../data/infrastructure/${name}.geojson`);
    return fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : null; // loadOptional: a missing file is skipped
  });

const point = (type, id, geometry = { type: 'Point', coordinates: [1, 2] }) => ({ type: 'Feature', properties: type ? { type, id } : null, geometry });

test('the rule counts one asset per type and identifier, and skips what the page skips', () => {
  const a = { features: [point('port', 'x'), point('port', 'y'), point('mine', 'x')] };
  assert.equal(countInfra([a]), 3, 'the same id under another type is another asset');
  assert.equal(countInfra([a, { features: [point('port', 'x')] }]), 3, 'a repeat of a type and id in another file is not counted');
  assert.equal(countInfra([{ features: [point('port', 'x'), point('port', 'x')] }]), 1, 'nor in the same file');
  assert.equal(countInfra([{ features: [point('port', '')] }]), 0, 'no id');
  assert.equal(countInfra([{ features: [point(null, 'x')] }]), 0, 'no properties');
  assert.equal(countInfra([{ features: [point('port', 'x', null)] }]), 0, 'no geometry');
  const line = (coordinates, type = 'LineString') => point('pipeline', 'p', { type, coordinates });
  assert.equal(countInfra([{ features: [line([])] }]), 0, 'a line with no coordinates');
  assert.equal(countInfra([{ features: [line([[0, 0], [1, 1]])] }]), 1, 'a line with coordinates');
  assert.equal(countInfra([{ features: [line([[[0, 0], [1, 1]]], 'MultiLineString')] }]), 1, 'a multi-line');
  assert.equal(countInfra([null, { features: [point('port', 'x')] }, { notFeatures: 1 }]), 1, 'a file that is not there, or not a collection, adds nothing');
});

test('the counts of the files are the counts the page makes (the same as Search, "Browse by kind")', () => {
  const counts = {
    commodities: data('commodities/index.json').length,
    routes: data('freight/routes.json').length,
    vesselClasses: data('freight/vessel-classes.json').length,
    chokepoints: data('freight/chokepoints.json').length,
    infrastructure: countInfra(infraFileContents()),
  };
  for (const [k, n] of Object.entries(counts)) assert.ok(Number.isInteger(n) && n > 0, `${k} is counted: ${n}`);
  const line = scopeLine({ release: 1, ...counts });
  const grouped = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  assert.ok(line.includes(`${grouped(counts.commodities)} commodities`), line);
  assert.ok(line.includes(`${grouped(counts.routes)} freight routes`), line);
  assert.ok(line.includes(`${grouped(counts.vesselClasses)} vessel classes`), line);
  assert.ok(line.includes(`${grouped(counts.chokepoints)} chokepoints`), line);
  assert.ok(line.includes(`${grouped(counts.infrastructure)} infrastructure assets`), line);
});

test('the infrastructure count follows the page: a repeated type and id, a feature with no id and a line with no coordinates are not counted', () => {
  // the rule of the page (loadInfra) is restated in countInfra(): read the page's own source for each line of it
  const page = read('../src/map/modules/infrastructure.ts');
  assert.match(page, /if \(!props \|\| !props\.id \|\| !f\.geometry\) continue;/, 'a feature with no id or no geometry is skipped');
  assert.match(page, /const key = `\$\{props\.type\}:\$\{props\.id\}`;\s*if \(seen\.has\(key\)\) continue;/, 'one feature per type and id');
  assert.match(page, /if \(!cs\.length\) continue;/, 'a line with no coordinates is skipped');
  // and the count over the files can only be below the plain sum of their features
  let features = 0;
  for (const name of infraFiles()) {
    const file = path.join(here, `../../data/infrastructure/${name}.geojson`);
    if (fs.existsSync(file)) features += JSON.parse(fs.readFileSync(file, 'utf8')).features.length;
  }
  assert.ok(countInfra(infraFileContents()) <= features, 'the page never counts more than the files hold');
});

test('the About tab counts the same lists as Search', () => {
  const about = read('../src/components/AboutDialog.tsx');
  const tab = about.slice(about.indexOf('function AboutTabView'), about.indexOf('// ---', about.indexOf('function AboutTabView')));
  assert.match(tab, /commodities: commodities\.value\.length/, 'the catalogue Search lists');
  assert.match(tab, /routes,\s*\n/, 'the routes file Search lists, all of it (an ended route is counted)');
  assert.match(tab, /setRoutes\(r\.length\)/, 'the routes are not filtered');
  assert.match(tab, /vesselClasses: vesselClassList\.value\.length/);
  assert.match(tab, /chokepoints: chokepointList\.value\.length/);
  assert.match(tab, /setAssets\(f\.length\)/, 'the assets loadInfra() returns, the list Search counts');
  const search = read('../src/lib/search.ts');
  assert.match(search, /for \(const c of commodities\.value\)/);
  assert.match(search, /for \(const r of routes \?\? \[\]\) \{\s*\n\s*const code/, 'Search makes one item per route of the file');
  assert.match(search, /for \(const f of infra \?\? \[\]\)/, 'Search makes one item per feature loadInfra() returns');
});
