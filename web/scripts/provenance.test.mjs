/**
 * The words that say where a distance and the laden days come from (src/lib/provenance.ts): every combination of present and
 * absent fields, and the real files, so that no lane or route tile can print without a year: `node web/scripts/provenance.test.mjs`.
 *
 * The test holds no date, version or speed of the data: it reads them from data/sources.json and data/freight/vessel-classes.json.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { distanceSourceCell, distancesNote, editionText, editionYear, figureYear, ladenSub, longDate, pageDateText, pageDateToken, portAs, portsReadLine, portsReadPlace, routeLineYear, routingSub, routingTitle } from '../src/lib/provenance.ts';
import { yearsOf } from '../src/lib/years.ts';
import { voyageDefaults } from '../src/lib/voyage.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../..');
const json = (rel) => JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
const text = (rel) => fs.readFileSync(path.join(here, '../src', rel), 'utf8');
const registry = json('data/sources.json');
const entry = registry.find((s) => s.id === 'eurostat-searoute');
const classes = json('data/freight/vessel-classes.json');
const routes = json('data/freight/routes.json');

const NOT_STATED = 'year not stated';

// ---------------------------------------------------------------- the year of an edition

test('the year of an edition is the year of its ISO release date, and nothing else', () => {
  assert.equal(editionYear({ released: '2031-02-03' }), 2031);
  assert.equal(editionYear({ released: '2031-02-03', version: '9.9.9' }), 2031);
  for (const bad of [undefined, '', '2031', '2031-02', '03/02/2031', '3 February 2031', 'x2031-02-03', '2031-02-03T10:00:00Z'])
    assert.equal(editionYear({ released: bad }), null, `"${bad}"`);
  assert.equal(editionYear({}), null);
  assert.equal(editionYear(undefined), null);
  assert.equal(editionYear(null), null);
});

test('a date is written as the pages write it: day, month in full, year', () => {
  assert.equal(longDate('2031-02-03'), '3 February 2031');
  assert.equal(longDate('2031-12-31'), '31 December 2031');
  assert.equal(longDate('not a date'), 'not a date');
  assert.equal(longDate('2031-13-01'), '2031-13-01', 'a month that does not exist is not turned into a word');
});

// ---------------------------------------------------------------- the sub-line of a distance tile, every combination

test('the edition phrase, with each of version and date present or absent, and with no entry', () => {
  const v = '9.8.7';
  const released = '2031-02-03';
  assert.equal(editionText({ version: v, released }), 'SeaRoute 9.8.7 · 2031');
  assert.equal(editionText({ released }), 'SeaRoute · 2031');
  assert.equal(editionText({ version: v }), `SeaRoute 9.8.7 · ${NOT_STATED}`);
  assert.equal(editionText({}), `SeaRoute · ${NOT_STATED}`);
  assert.equal(editionText({ version: v, released: 'soon' }), `SeaRoute 9.8.7 · ${NOT_STATED}`, 'a date that is not a day is no year');
  // the registry has not loaded: the label without version and year, never "undefined" and never "year not stated"
  assert.equal(editionText(undefined), 'SeaRoute');
  assert.equal(editionText(null), 'SeaRoute');
});

test('the sub-line of a distance tile reads "Atlas estimate · SeaRoute <version> · <year>", with "main ports" where the lane has options', () => {
  const full = { version: '9.8.7', released: '2031-02-03' };
  assert.equal(routingSub(full), 'Atlas estimate · SeaRoute 9.8.7 · 2031');
  assert.equal(routingSub(full, {}), 'Atlas estimate · SeaRoute 9.8.7 · 2031');
  assert.equal(routingSub(full, { mainPorts: false }), 'Atlas estimate · SeaRoute 9.8.7 · 2031');
  assert.equal(routingSub(full, { mainPorts: true }), 'Atlas estimate · SeaRoute 9.8.7 · 2031 · main ports');
  assert.equal(routingSub({ released: full.released }), 'Atlas estimate · SeaRoute · 2031');
  assert.equal(routingSub({ released: full.released }, { mainPorts: true }), 'Atlas estimate · SeaRoute · 2031 · main ports');
  assert.equal(routingSub({ version: full.version }), `Atlas estimate · SeaRoute 9.8.7 · ${NOT_STATED}`);
  assert.equal(routingSub({}), `Atlas estimate · SeaRoute · ${NOT_STATED}`);
  assert.equal(routingSub({}, { mainPorts: true }), `Atlas estimate · SeaRoute · ${NOT_STATED} · main ports`);
  assert.equal(routingSub(undefined), 'Atlas estimate · SeaRoute');
  assert.equal(routingSub(undefined, { mainPorts: true }), 'Atlas estimate · SeaRoute · main ports');
});

test('the tooltip of a distance tile gives the version and the date of the changelog, says the package states no date for the network, and gives no order', () => {
  const t = routingTitle({ version: '9.8.7', released: '2031-02-03' });
  assert.equal(
    t,
    'Sea route between the typical ports on the SeaRoute network (searoute 9.8.7; its changelog dates this release 3 February 2031; the package states no date for the network itself). Atlas estimate: schematic, not for navigation.',
  );
  assert.match(routingTitle({ version: '9.8.7', released: '2031-02-03' }, 'the representative ports'), /^Sea route between the representative ports on the SeaRoute network \(/);
  // no date: no date is invented
  const noDate = routingTitle({ version: '9.8.7' });
  assert.ok(!/changelog dates/.test(noDate) && !/20\d\d/.test(noDate), noDate);
  assert.match(noDate, /searoute 9\.8\.7;/);
  // no version
  const noVersion = routingTitle({ released: '2031-02-03' });
  assert.match(noVersion, /searoute; its changelog dates the release 3 February 2031;/);
  // nothing loaded: the sentence without the parenthesis
  assert.equal(routingTitle(undefined), 'Sea route between the typical ports on the SeaRoute network. Atlas estimate: schematic, not for navigation.');
  for (const src of [{ version: '9.8.7', released: '2031-02-03' }, { version: '9.8.7' }, { released: '2031-02-03' }, {}, undefined]) {
    const s = routingTitle(src);
    assert.ok(!/undefined|null/.test(s), s);
    assert.ok(!/\b(?:measured|survey)/i.test(s), 'a distance is not called measured');
  }
});

// ---------------------------------------------------------------- the sub-line of a laden-days tile

test('the sub-line of laden days names the speed, the assumption and the year the speed was set', () => {
  assert.equal(ladenSub(12, 2031), 'at 12 kn · Atlas assumption · 2031');
  assert.equal(ladenSub('11.5', 2031), 'at 11.5 kn · Atlas assumption · 2031');
  assert.equal(ladenSub(12, '2031'), 'at 12 kn · Atlas assumption · 2031');
  assert.equal(ladenSub(12, undefined), `at 12 kn · Atlas assumption · ${NOT_STATED}`);
  assert.equal(ladenSub(12, null), `at 12 kn · Atlas assumption · ${NOT_STATED}`);
});

// ---------------------------------------------------------------- the real files

test('the registry holds the edition of the network, and its tile text carries a four-digit year', () => {
  assert.ok(entry, 'the registry has eurostat-searoute');
  assert.ok(entry.version, 'a version');
  assert.match(entry.released, /^\d{4}-\d{2}-\d{2}$/);
  const y = editionYear(entry);
  assert.ok(Number.isInteger(y) && y >= 2020);
  for (const opts of [{}, { mainPorts: true }]) {
    const sub = routingSub(entry, opts);
    assert.ok(sub.includes(`SeaRoute ${entry.version} · ${y}`), sub);
    assert.match(sub, /\b\d{4}\b/);
    assert.ok(!sub.includes(NOT_STATED), sub);
  }
  assert.ok(!editionText(entry).includes(NOT_STATED));
  assert.ok(routingTitle(entry).includes(longDate(entry.released)));
  assert.ok(routingTitle(entry).includes(`searoute ${entry.version}`));
});

test('every vessel class has a speed with an integer year for it, so that the speed tile of the class page and no laden-days tile prints without one', () => {
  let seen = 0;
  for (const c of classes) {
    // the class page prints the speed tile from `speed` alone: the builder writes it for every class and the validator requires it
    assert.ok(c.speed != null, `${c.id}: has a speed record`);
    seen++;
    assert.ok(Number.isInteger(c.speed.y), `${c.id}: speed.y`);
    assert.ok(c.speed.y >= 2020 && c.speed.y <= new Date().getFullYear(), `${c.id}: speed.y ${c.speed.y}`);
    assert.ok(c.speed.v > 0);
    const sub = ladenSub(c.speed.v, c.speed.y);
    assert.match(sub, /\b\d{4}$/);
    assert.ok(!sub.includes(NOT_STATED));
  }
  assert.ok(seen > 0);
  // a route reads the speed of its class: every route has a class with a speed
  const byId = Object.fromEntries(classes.map((c) => [c.id, c]));
  for (const r of routes) assert.ok(byId[r.vclass]?.speed, `${r.id}: the class ${r.vclass} has a speed`);
});

test('the calculator of every route that has one dates the traces of its distance and of its speed on the published data', () => {
  const y = editionYear(entry);
  let eligible = 0;
  for (const r of routes) {
    const d = voyageDefaults(r, null, classes, entry);
    if (!d.traces.ladenNm) continue;
    eligible++;
    assert.equal(d.traces.ladenNm.s, 'eurostat-searoute', r.id);
    assert.equal(d.traces.ladenNm.y, y, `${r.id}: laden distance`);
    assert.equal(d.traces.ballastNm.y, y, `${r.id}: ballast distance`);
    for (const f of ['ladenKn', 'ballastKn']) {
      const ty = d.traces[f].y;
      // the year of the speed, or `read 2026` where the page of the standard vessel carries no date (a standard vessel of the Baltic's service pages)
      assert.ok(Number.isInteger(ty) || /^read \d{4}$/.test(ty), `${r.id}: ${f} has a year or a month read`);
    }
    assert.ok(!JSON.stringify(d.traces).includes(NOT_STATED));
  }
  assert.ok(eligible > 100);
});

// ---------------------------------------------------------------- the views

test('the year helper and the calculator read a release date alike', () => {
  for (const released of [undefined, '', '2031-02-03', '2031', '03/02/2031', '2031-02-03T10:00:00Z']) {
    const d = voyageDefaults(routes.find((r) => r.distanceNm > 0 && r.parcelUnit === 't'), null, classes, { version: '9.8.7', released });
    assert.equal(d.traces.ladenNm.y ?? null, editionYear({ released }), `released ${released}`);
  }
});

test('lane and route pages print their distance and laden days through the helpers, not through typed text', () => {
  for (const rel of ['components/views/LaneView.tsx', 'components/views/RouteView.tsx']) {
    const t = text(rel);
    assert.ok(t.includes('routingSub('), `${rel} builds the distance sub-line with routingSub`);
    assert.ok(t.includes('ladenSub('), `${rel} builds the laden-days sub-line with ladenSub`);
    assert.ok(!t.includes("'Atlas routing"), `${rel}: "Atlas routing" is no sub-line any more`);
    assert.ok(!/sub=(?:\{`|")[^`"]*no port, canal or ballast time/.test(t), `${rel}: the definition of the laden days is no sub-line`);
    assert.ok(!/\b1\.6\.0\b/.test(t), `${rel} types no version`);
  }
  // the tiles carry their source and year, so that "Copy citation" cites them
  for (const rel of ['components/views/LaneView.tsx', 'components/views/RouteView.tsx']) {
    const t = text(rel);
    assert.ok(t.includes('s="eurostat-searoute"') && t.includes('editionYear('), `${rel}: the distance tile cites the registry entry and its year`);
  }
});

// ---------------------------------------------------------------- the other surfaces: alternatives, lane table, finder, map labels

test('the short edition phrase (alternatives box, finder, map labels) is the same one every surface prints', () => {
  const src = { version: '9.8.7', released: '2031-02-03' };
  assert.equal(editionText(src), 'SeaRoute 9.8.7 · 2031');
  // the closing line of an alternative routing box is the sub-line of a distance tile, without the ports
  assert.equal(routingSub(src), `Atlas estimate · ${editionText(src)}`);
  assert.equal(routingSub(undefined), 'Atlas estimate · SeaRoute', 'before the registry has loaded: no year, no "undefined"');
  assert.equal(routingSub(entry), `Atlas estimate · SeaRoute ${entry.version} · ${entry.released.slice(0, 4)}`);
});

test('the distance_source cell of the lane CSV: network, package version, date of its changelog, "Atlas estimate"; the entry gives each part', () => {
  assert.equal(distanceSourceCell({ version: '9.8.7', released: '2031-02-03' }), 'SeaRoute network, searoute 9.8.7 (changelog of 3 February 2031); Atlas estimate');
  assert.equal(distanceSourceCell({ version: '9.8.7' }), 'SeaRoute network, searoute 9.8.7; Atlas estimate');
  assert.equal(distanceSourceCell({ released: '2031-02-03' }), 'SeaRoute network (changelog of 3 February 2031); Atlas estimate');
  assert.equal(distanceSourceCell({}), 'SeaRoute network; Atlas estimate');
  assert.equal(distanceSourceCell(undefined), 'SeaRoute network; Atlas estimate');
  assert.equal(distanceSourceCell(entry), `SeaRoute network, searoute ${entry.version} (changelog of ${longDate(entry.released)}); Atlas estimate`);
});

test('the alternative routing box closes with the edition, not with a bare "Atlas estimate"', () => {
  const t = text('components/views/shared.tsx');
  const box = t.slice(t.indexOf('function AltOne('), t.indexOf('export function AltBox('));
  assert.ok(box.includes("routingSub(sources.value['eurostat-searoute'])"), 'the last box prints routingSub of the registry entry');
  assert.ok(!/>\s*Atlas estimate\s*</.test(box), 'no line of the box is the bare words "Atlas estimate"');
  assert.ok(!/\b1\.6\.0\b/.test(box), 'no typed version');
});

test('the lane table prints its edition once, under the table, and none per row', () => {
  const t = text('components/LaneTable.tsx');
  assert.equal(t.split('Distances: Atlas estimate').length - 1, 1, 'one line, written once');
  assert.ok(t.includes("editionText(sources.value['eurostat-searoute'])"));
  const row = t.slice(t.indexOf('function LaneLine('), t.indexOf('export default function LaneTable('));
  assert.ok(!/SeaRoute|editionText|provenance/.test(row), 'a row of the table carries no year');
  assert.ok(!/\b1\.6\.0\b/.test(t) && !/\b15 March 2026\b/.test(t), 'no typed version or date');
});

test('the line under a list of distances is the lane table\'s note, written once, from the registry entry', () => {
  const src = { version: '9.8.7', released: '2031-02-03' };
  assert.equal(distancesNote(src), 'Distances: Atlas estimate · SeaRoute 9.8.7 · 2031');
  assert.equal(distancesNote(undefined), 'Distances: Atlas estimate · SeaRoute', 'before the registry has loaded: no year, no "undefined"');
  assert.equal(distancesNote(entry), `Distances: Atlas estimate · ${editionText(entry)}`);
  assert.ok(text('components/LaneTable.tsx').includes('Distances: Atlas estimate · {editionText(sources.value[\'eurostat-searoute\'])}'), 'the lane table says the same words');
  const shared = text('components/views/shared.tsx');
  const note = shared.slice(shared.indexOf('export function DistancesNote('), shared.indexOf('function AltOne('));
  assert.ok(note.includes("distancesNote(sources.value['eurostat-searoute'])"), 'the component reads the registry entry');
  assert.ok(!/Distances:|\bSeaRoute\b|\b1\.6\.0\b|\b20\d\d\b/.test(note), 'the component types neither the words, the version nor a year');
  // the words are written in provenance.ts and in the lane table only
  const views = ['components/views/LaneView.tsx', 'components/views/RouteView.tsx', 'components/views/VesselView.tsx', 'components/views/shared.tsx'];
  for (const rel of views) assert.ok(!text(rel).includes('Distances: '), `${rel} does not type the line`);
});

test('a vessel class page names the routing edition under its "Routes served" rows, once, when a row prints a distance', () => {
  const t = text('components/views/VesselView.tsx');
  const block = t.slice(t.indexOf('function RoutesServed('), t.indexOf('export default function VesselView('));
  assert.equal(block.split('<DistancesNote />').length - 1, 1, 'one line under the rows');
  assert.ok(block.indexOf('<DistancesNote />') > block.indexOf('{alsoShown.map(') && block.indexOf('<DistancesNote />') < block.indexOf('{n > FIRST_ROUTES'), 'under the rows, before the "Show all" button');
  assert.ok(/\{ownShown\.some\(\(r\) => !r\.standIn\) && <DistancesNote \/>\}/.test(block), 'only when a row shown prints a distance (a stand-in trace and a route of another class print none)');
  assert.ok(/<span class="meta num">\{fmt\(r\.distanceNm\)\} nm<\/span>/.test(block), 'the row that prints a distance is the one the condition counts');
  assert.ok(/import \{[^}]*\bDistancesNote\b[^}]*\} from '\.\/shared'/.test(t));
  // the other pages that list distances with no tile of their own
  for (const rel of ['components/views/LaneView.tsx', 'components/views/RouteView.tsx']) assert.ok(text(rel).includes('<DistancesNote />'), `${rel} names the edition under its lists of distances`);
});

test('the finder names the edition on its distance, on its closing line, and the year of the speed beside the days', () => {
  const t = text('components/RouteFinder.tsx');
  assert.ok(t.includes("sources.value['eurostat-searoute']"));
  assert.ok(t.includes('routingTitle(edition'), 'the title of the distance row names the edition');
  assert.ok(t.includes('vessel classes · distances {editionText(edition)}'), 'the closing line names the edition of the distances, after the vessel classes');
  assert.ok(/days \$\{ladenSub\(fmt\(speedKn\), speedYear\)\}/.test(t), 'the days have their own source and year: the speed of the class, an Atlas assumption, and the year it was set');
  assert.ok(!/\{editionText\(edition\)\} distances/.test(t) && !/distances\{days != null \? ' and days'/.test(t), 'the edition is not put after the distances, and the days are not attached to it');
  assert.ok(!/vessel classes, distances/.test(t), 'the old closing line is gone');
  assert.ok(t.includes('speed?.y'), 'the year of the class speed is read from the catalogue');
  assert.ok(!/\b1\.6\.0\b/.test(t), 'no typed version');
});

test('the labels of the map name the edition after the customs source and year, from the registry, and print no year before it has loaded', () => {
  for (const rel of ['map/modules/routes.ts', 'map/modules/lanes.ts']) {
    const t = text(rel);
    assert.ok(t.includes("sources.value['eurostat-searoute']"), `${rel} reads the registry entry when the label is built`);
    assert.ok(t.includes('editionText('), `${rel} prints the edition phrase`);
    assert.ok(t.includes('editionYear('), `${rel}: no entry or no date, no suffix`);
    assert.ok(!/\b1\.6\.0\b/.test(t), `${rel} types no version`);
  }
  const routes = text('map/modules/routes.ts');
  assert.ok(/!r\.standIn \? ` · \$\{editionText\(ed\)\}`/.test(routes), 'a stand-in trace has no distance of its own and carries no edition');
  const routeLine = routes.split('\n').find((l) => l.includes('class="src-line"')) ?? '';
  assert.ok(routeLine.includes('${esc(edition)}'), 'the source line of a route label ends with the edition');
  const laneLine = text('map/modules/lanes.ts').split('\n').find((l) => l.includes('class="src-line"')) ?? '';
  assert.ok(laneLine.includes('${edition}</div>'), 'the source line of a lane label ends with the edition');
});

// ---------------------------------------------------------------- the closing line of a route page without a Baltic definition

const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
/** The form of fmtEventDate (src/components/views/EventView.tsx), which the page passes: "2025-12-03" -> "3 Dec 2025". */
const eventDate = (iso) => {
  const [y, m, d] = iso.split('-');
  return `${Number(d)} ${MON[Number(m) - 1]} ${y}`;
};
const noDefinition = routes.filter((r) => !r.definition);
const bare = noDefinition.filter((r) => !r.shareCommodity && !r.history);
const THREE = ['simandou-china-iron-ore', 'guyana-europe-crude', 'middle-east-japan-products'];

test('the year of the closing line: the corridor year, else the last year of the history, else the date of the page, else the edition', () => {
  const ed = { version: '9.8.7', released: '2031-02-03' };
  const share = { v: 1, u: '%', y: 2019, s: 'atlas' };
  const history = [{ y: 2001, v: 1 }, { y: 2017, v: 2 }];
  assert.deepEqual(routeLineYear({ s: 'atlas', shareCommodity: share, history, pageDate: '2020-05-06' }, ed), { y: 2019 });
  assert.deepEqual(routeLineYear({ s: 'atlas', history, pageDate: '2020-05-06' }, ed), { y: 2017 });
  assert.deepEqual(routeLineYear({ s: 'atlas', pageDate: '2020-05-06' }, ed, eventDate), { y: '6 May 2020' });
  assert.deepEqual(routeLineYear({ s: 'news', pageDate: '2020-05-06' }, ed), { y: '2020-05-06' }, 'with no formatter the day is left as it is');
  assert.deepEqual(routeLineYear({ s: 'news', date: '2020-05-06' }, ed), {}, 'a field `date` is no date of the page: the line prints none');
  assert.deepEqual(routeLineYear({ s: 'atlas' }, ed), { y: 2031, n: 'distance on SeaRoute 9.8.7' });
  assert.deepEqual(routeLineYear({ s: 'atlas' }, { released: '2031-02-03' }), { y: 2031, n: 'distance on SeaRoute' });
});

test('an atlas route with nothing else, before the registry has loaded or when it lacks the date: no year invented, no "undefined"', () => {
  assert.deepEqual(routeLineYear({ s: 'atlas' }, undefined), { n: 'distance on SeaRoute' });
  assert.deepEqual(routeLineYear({ s: 'atlas' }, null), { n: 'distance on SeaRoute' });
  assert.deepEqual(routeLineYear({ s: 'atlas' }, { version: '9.8.7' }), { y: NOT_STATED, n: 'distance on SeaRoute 9.8.7' });
  assert.deepEqual(routeLineYear({ s: 'news' }, { version: '9.8.7', released: '2031-02-03' }), {}, 'a route of another source with no date keeps its source alone: the validator refuses it');
});

test('every route without a Baltic definition has a year or a date to print, and a stand-in trace is not among them', () => {
  assert.ok(noDefinition.length > 0);
  for (const r of noDefinition) {
    const { y } = routeLineYear(r, entry, eventDate);
    assert.ok(y !== undefined && y !== NOT_STATED, `${r.id} prints a year or a date`);
    assert.ok(/^(\d{4}|\d{1,2} [A-Z][a-z]{2} \d{4})$/.test(String(y)), `${r.id}: "${y}" is a year or a day`);
  }
  for (const r of routes.filter((x) => x.standIn)) assert.ok(r.definition, `${r.id}: a stand-in trace is a benchmark with a definition, so its page does not carry this line`);
});

const simandou = json('pipeline/tests/fixtures/simandou_news_quotations.json');

test('the routes with neither a corridor share nor a history are the two atlas routes (the edition) and the news route (the date of its page), by id', () => {
  for (const id of THREE) assert.ok(bare.some((r) => r.id === id), `${id} has neither shareCommodity nor history`);
  const byId = (id) => routes.find((r) => r.id === id);
  for (const id of ['guyana-europe-crude', 'middle-east-japan-products']) {
    assert.equal(byId(id).s, 'atlas');
    assert.deepEqual(routeLineYear(byId(id), entry, eventDate), { y: editionYear(entry), n: `distance on SeaRoute ${entry.version}` }, id);
  }
  const news = byId('simandou-china-iron-ore');
  assert.notEqual(news.s, 'atlas');
  assert.match(news.pageDate, /^\d{4}-\d{2}-\d{2}$/);
  assert.equal(news.date, undefined, 'no route carries the date of its notes in a field `date`');
  const line = routeLineYear(news, entry, eventDate);
  assert.deepEqual(line, { y: eventDate(news.pageDate) });
  assert.ok(registry.some((s) => s.id === news.s), 'the source id of the news route is in the registry');
});

test('the date printed after the title of the news route is the date its page gives as its own, not the date of an event the notes tell', () => {
  const news = routes.find((r) => r.id === 'simandou-china-iron-ore');
  const src = registry.find((s) => s.id === news.s);
  assert.equal(src.url, simandou.item.url, 'the registry address is the page the quotations were read from');
  assert.equal(news.pageDate, simandou.item.page_date, 'the closing line prints the date of the page');
  assert.equal(simandou.item.metadata_published.slice(0, 10), simandou.item.page_date, 'the date the page shows and the one in its metadata are one day');
  assert.equal(eventDate(simandou.item.page_date), eventDate(news.pageDate));
  // each event the notes tell is dated by a page, and none of those dates is the page's
  const told = [...news.notes.matchAll(/\b(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})\b/g)].map((m) => m[0]);
  const sailed = /left Guinea on December (\d{1,2})/.exec(simandou.item.departure);
  assert.ok(sailed, 'the quotation gives the day the ship left');
  assert.deepEqual(told, [`${Number(sailed[1])} Dec 2025`, eventDate(simandou.arrival.published)], 'the notes carry the day the page gives for the departure and the date of the article that reports the arrival, and no other day');
  assert.ok(simandou.arrival.statement.includes('earlier this week'), 'the article gives no day for the arrival, so the notes give none');
});

test('the route page passes the year and the note to its closing line, in the form the page writes dates', () => {
  const t = text('components/views/RouteView.tsx');
  assert.ok(t.includes('<SourceLine s={r.s} {...routeLineYear(r, edition, fmtEventDate)} />'), 'the closing line takes the year of routeLineYear');
  assert.ok(!/<SourceLine s=\{r\.s\} \/>/.test(t), 'no closing line without a year');
  assert.ok(!/\b1\.6\.0\b/.test(t), 'no typed version');
});

// ---------------------------------------------------------------- the month the pages of the ports were read

const monthName = (m) => `${['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][Number(m.slice(5)) - 1]} ${m.slice(0, 4)}`;

test('the line of the month the port pages were read: printed when at least one port names a page, never when none does', () => {
  assert.equal(portsReadLine('2031-04', [{ s: 'wikipedia' }, { s: null }], monthName), 'Port pages read in April 2031');
  assert.equal(portsReadLine('2031-04', [null, undefined, { s: 'giignl-2026' }], monthName), 'Port pages read in April 2031');
  assert.equal(portsReadLine('2031-04', [{ s: null }, { s: undefined }, {}, null], monthName), null, 'every port says "no source page yet": nothing was read');
  assert.equal(portsReadLine('2031-04', [], monthName), null);
  // months of their own: once each, in order, the year written once for the months of one year
  assert.equal(portsReadLine('2031-04', [{ s: 'wikipedia', read: '2031-05' }, { s: 'wikipedia' }, { s: 'wikipedia', read: '2031-05' }], monthName), 'Port pages read in April and May 2031');
  assert.equal(portsReadLine('2031-04', [{ s: 'wikipedia', read: '2032-01' }, { s: 'wikipedia' }], monthName), 'Port pages read in April 2031 and January 2032');
  assert.equal(portsReadLine('2031-04', [{ s: null, read: '2031-05' }, { s: 'wikipedia' }], monthName), 'Port pages read in April 2031', 'a port with no page has no month');
  for (const bad of [undefined, '', '2031', '2031-4', '2031-13', '2031-00', '2031-04-02', 'April 2031'])
    assert.equal(portsReadLine(bad, [{ s: 'wikipedia' }], monthName), null, `"${bad}"`);
});

test('every lane file names the month its port pages were read, and the line is a text or nothing for each of its lanes', () => {
  const dir = path.join(root, 'data/freight/lanes');
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.json'))) {
    const file = json(`data/freight/lanes/${f}`);
    assert.match(file.portsRead ?? '', /^\d{4}-(0[1-9]|1[0-2])$/, `${f}: portsRead`);
    for (const lane of file.lanes) {
      const refs = [...lane.load, ...lane.discharge].map((p) => file.ports[p]);
      const line = portsReadLine(file.portsRead, refs, monthName);
      // a port whose page was read in another month carries its own (`read`): the line names each month once, in order
      const months = [...new Set(refs.filter((p) => !!p?.s).map((p) => p.read ?? file.portsRead))].sort();
      assert.ok(months.length <= 2 && months.every((m) => /^2026-(11|12)$/.test(m)), `${lane.id}: ${months}`);
      assert.equal(line, months.length > 1 ? 'Port pages read in November and December 2026' : months.length ? `Port pages read in ${monthName(months[0])}` : null, `${lane.id}`);
    }
  }
});

test('the line goes under "Sea via" when only a transit port names a page, under the ports otherwise', () => {
  assert.equal(portsReadPlace([{ s: null }, undefined], [{ s: 'wikipedia' }]), 'transit');
  assert.equal(portsReadPlace([], [{ s: 'wikipedia' }, null]), 'transit');
  assert.equal(portsReadPlace([{ s: 'wikipedia' }], [{ s: 'wikipedia' }]), 'ports', 'a port page and a transit page: under the ports as before');
  assert.equal(portsReadPlace([{ s: 'wikipedia' }, null], []), 'ports');
  assert.equal(portsReadPlace([{ s: null }], [{ s: null }]), 'ports', 'no page named: the line prints nowhere, whichever place');
  assert.equal(portsReadPlace([], []), 'ports');
});

test('in every lane file the line has exactly one place when a page is named, and none when no page is, and a transit-only lane exists only where its ports name none', () => {
  const dir = path.join(root, 'data/freight/lanes');
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.json'))) {
    const file = json(`data/freight/lanes/${f}`);
    for (const lane of file.lanes) {
      const ports = [...lane.load, ...lane.discharge].map((p) => file.ports[p]);
      const transits = [lane.transit, lane.transit2].filter(Boolean);
      const place = portsReadPlace(ports, transits);
      const named = [...ports, ...transits].some((p) => !!p?.s);
      const underSea = place === 'transit' && portsReadLine(file.portsRead, transits, monthName) !== null;
      const underPorts = place === 'ports' && portsReadLine(file.portsRead, [...ports, ...transits], monthName) !== null;
      assert.equal(Number(underSea) + Number(underPorts), named ? 1 : 0, `${lane.id}`);
      if (place === 'transit') {
        assert.ok(!ports.some((p) => !!p?.s) && transits.some((p) => !!p?.s), `${lane.id}: a transit page and no port page`);
      }
    }
  }
});

test('a port of both ends shows the page and the basis of the end it is named for', () => {
  const page = { s: 'wikipedia', url: 'https://example.org/coal' };
  const weak = { basis: 'page names the cargo in the other direction', ...page, read: '2026-12' };
  const port = { id: 'USBAL', name: 'Baltimore', c: 'USA', at: [0, 0], ...weak, as: { load: { basis: 'page names the cargo', ...page }, discharge: weak } };
  assert.equal(portAs(port, 'load').basis, 'page names the cargo');
  assert.equal(portAs(port, 'load').read, undefined, 'the month of the other end does not stay');
  assert.equal(portAs(port, 'load').name, 'Baltimore');
  assert.equal(portAs(port, 'discharge').basis, weak.basis);
  // a page of one role with no link does not take the link of the other
  assert.equal(portAs({ ...port, as: { load: { basis: 'page names the cargo', s: 'giignl-2026' }, discharge: weak } }, 'load').url, undefined);
  const one = { id: 'AUPHE', basis: 'page names the cargo', ...page };
  assert.equal(portAs(one, 'load'), one, 'one record for both ends, or one end only: the port itself');
  assert.equal(portAs(undefined, 'load'), undefined);
  // the published files: under Load and Discharge, a port whose page names the cargo for that end never reads as the other direction
  let both = 0;
  for (const f of fs.readdirSync(path.join(root, 'data/freight/lanes'))) for (const p of Object.values(json(`data/freight/lanes/${f}`).ports)) if (p.as) both++;
  assert.ok(both > 50, `${both} ports keep a record for each end`);
  const coal = json('data/freight/lanes/coal.json').ports;
  for (const id of ['USBAL', 'USHNV']) assert.equal(portAs(coal[id], 'load').basis, 'page names the cargo', id);
});

test('the lane page and the Route finder print the line once, from the month of the lane file, and the per-port text is unchanged', () => {
  const lane = text('components/views/LaneView.tsx');
  // two places, one at a time: under "Sea via" or under the ports
  assert.equal(lane.split('<PortsRead').length - 1, 2, 'the lane page has the line in two places');
  assert.ok(lane.includes("readAt === 'transit' && <PortsRead") && lane.includes("readAt === 'ports' && <PortsRead"), 'each place is the one place of the line');
  assert.ok(lane.includes('portsReadPlace('), 'the place comes from the helper');
  assert.ok(lane.includes('month={file.portsRead}'));
  assert.ok(lane.includes("<PortSource p={endPort(file.ports, lane, p, 'load')} />") && lane.includes("<PortSource p={endPort(file.ports, lane, p, 'discharge')} />"), 'each port has the page of the end it is named for');
  assert.ok(lane.includes('<PortSource p={{ s: t.s, url: t.url, basis: t.basis }} />'), 'a transit port has its own page and basis');
  const finder = text('components/RouteFinder.tsx');
  assert.ok(finder.includes('<PortSource p={pageOf(id, role)}') && finder.includes('const p = endPort(laneFile?.ports, cited, id, role);') && finder.includes('const cited = shown ?? measuredPair(pair);') && finder.includes("portsOf(loadIds, 'load')") && finder.includes("portsOf(disIds, 'discharge')"), 'and so has the finder, which cites the customs statistic for the port of arrival of a trade that the map does not draw');
  assert.equal(finder.split('<PortsRead').length - 1, 2, 'the finder has the line in two places');
  assert.ok(finder.includes("readAt === 'transit' && <PortsRead") && finder.includes("readAt === 'ports' && <PortsRead"), 'each place is the one place of the line');
  assert.ok(finder.includes('portsReadPlace('), 'the place comes from the helper');
  assert.ok(finder.includes('month={laneFile?.portsRead}'), 'the month is read from the lane file the finder loads');
  const shared = text('components/views/shared.tsx');
  assert.ok(/const named = lane && arrivalSource\(lane, role\);\s*return named \? \{ \.\.\.named, url: sources\.value\[named\.s\]\?\.url \} : portAs\(ports\?\.\[id\], role\);/.test(shared), 'the port\'s own page in its role, or the statistic that names a port of arrival');
  assert.ok(shared.includes('portsReadLine(month, refs, monthYear)'), 'the month is written with monthYear of lib/infra.ts');
  assert.ok(!/no source page yet/.test(shared), 'an end whose port no page names is "Port not known": it has no page line');
  assert.ok(lane.includes('<UnknownPorts') && finder.includes('<UnknownPorts'), 'the lane page and the finder say once what "Port not known" means for the line and the distance');
  for (const t of [lane, finder, shared]) assert.ok(!/November 2026|2026-11/.test(t), 'the month is read from the data, not typed');
});

// ---------------------------------------------------------------- the pages a block of sentences rests on, and when they are from

test('the date of a page is written as the block prints it: a year, "published", "updated" or "read"', () => {
  assert.equal(pageDateText({ y: 2014 }), '2014');
  assert.equal(pageDateText({ published: '2014-09-17' }), 'published 17 September 2014');
  assert.equal(pageDateText({ updated: '2026-03-03' }), 'updated 3 March 2026');
  assert.equal(pageDateText({ read: '2026-11' }), 'read November 2026');
  assert.equal(pageDateText({ read: '2026-12' }), 'read December 2026');
  assert.equal(pageDateText({ read: '2026-13' }), 'read 2026-13', 'a month that does not exist is not turned into a word');
  assert.equal(pageDateText({}), NOT_STATED);
  assert.equal(pageDateText({ y: undefined, read: undefined }), NOT_STATED);
});

test('the date token of a page is the one the citation keeps whole, and a ref with no date has none', () => {
  assert.equal(pageDateToken({ y: 2014 }), '2014');
  assert.equal(pageDateToken({ published: '2014-09-17' }), '2014-09-17');
  assert.equal(pageDateToken({ updated: '2026-03-03' }), '2026-03-03');
  assert.equal(pageDateToken({ read: '2026-11' }), 'read 2026-11', 'a page that carries no date is cited as read, never as a bare month that reads as a version');
  assert.equal(pageDateToken({ updated: '2024-02-22', read: '2026-11' }), '2024-02-22', 'a date the page states wins over the month it was read');
  assert.equal(pageDateToken({}), null);
  for (const t of ['2014', '2014-09-17', '2026-03-03', 'read 2026-11']) assert.deepEqual(yearsOf(t), [t], `the citation keeps ${t} whole`);
});

const chokepoints = json('data/freight/chokepoints.json');
const pagesOf = (c) => [...(c.limitsSrc ?? []), ...(c.alternatives ?? []).flatMap((a) => a.src ?? [])];

test('every page of the chokepoint pages prints a date with a four-digit year, never "year not stated", and its own address', () => {
  const pages = chokepoints.flatMap((c) => pagesOf(c).map((p) => ({ id: c.id, ...p })));
  assert.ok(pages.length > 20);
  for (const p of pages) {
    const t = pageDateText(p);
    assert.match(t, /\b\d{4}\b/, `${p.id} ${p.url}: ${t}`);
    assert.notEqual(t, NOT_STATED, `${p.id} ${p.url}`);
    assert.match(p.url, /^https:\/\/\S+$/, p.id);
    assert.equal(yearsOf(pageDateToken(p)).length, 1, `${p.id}: one date for the citation`);
  }
  // two pages of one publisher are two links: a line never names the same address twice
  for (const c of chokepoints) for (const list of [c.limitsSrc ?? [], ...(c.alternatives ?? []).map((a) => a.src ?? [])]) assert.equal(new Set(list.map((p) => p.url)).size, list.length, c.id);
});

test('the date of the EIA page on a chokepoint page is the registry\'s pageUpdated, printed as "updated 3 March 2026" would be', () => {
  const eia = registry.find((s) => s.id === 'eia-chokepoints');
  assert.match(eia.pageUpdated, /^\d{4}-\d{2}-\d{2}$/);
  const pages = chokepoints.flatMap(pagesOf).filter((p) => p.s === 'eia-chokepoints');
  assert.ok(pages.length > 5);
  for (const p of pages) assert.equal(pageDateText(p), `updated ${longDate(eia.pageUpdated)}`);
});

test('the chokepoint page prints its limits and its alternatives through the page line, and a passage with no pages prints no block', () => {
  const view = text('components/views/ChokepointView.tsx');
  const ui = text('components/ui.tsx');
  const block = view.slice(view.indexOf('title="Physical limits"') - 120, view.indexOf('title="Physical limits"') + 260);
  assert.match(block, /cp\.limits && cp\.limitsSrc && cp\.limitsSrc\.length > 0/, 'the block needs the pages');
  assert.match(block, /<PagesLine pages=\{cp\.limitsSrc\} \/>/);
  assert.doesNotMatch(block, /SourceLine/, 'no page-level source line under the limits');
  assert.doesNotMatch(view, /limitsS\b/);
  assert.match(view, /a\.src && a\.src\.length > 0 && <PagesLine pages=\{a\.src\} \/>/, 'the pages of an alternative are printed under its box');
  const line = ui.slice(ui.indexOf('export function PagesLine'), ui.indexOf('// ---------------------------------------------------------------- active disruptions'));
  assert.match(line, /href=\{p\.url\}/, 'each link goes to its own address');
  assert.match(line, /pageDateText\(p\)/);
  assert.match(line, /data-srcs=\{JSON\.stringify\(cited\)\}/, 'the citation reads the line');
  assert.match(line, /p\.label \?\? shortSource\(p\.s\)\]\)/, 'and gets the name of each page, so that two articles of one source are two entries');
  assert.match(text('lib/cite.ts'), /\[s, ys, name\] of JSON\.parse\(el\.dataset\.srcs\) as \[string, string\[\], string\?\]\[\]/, 'the citation reads that name');
  assert.match(line, /pages\.length > 1 \? 'Sources: ' : 'Source: '/);
  assert.doesNotMatch(line, /registry|sources\.value\[p\.s\]\?\.url/, 'not the registry\'s general address');
});

test('the years of the limits sentences are not typed in the text of a passage: no page name and year in brackets', () => {
  for (const c of chokepoints) if (c.limits) assert.doesNotMatch(c.limits, /\([A-Z][^()]*, \d{4}\)/, c.id);
});

// ---------------------------------------------------------------- the year of a figure of a vessel class, or the year its page was read

test('a figure with a month read prints "read" and the year of that month, even when it also has a year; a year prints as a year; neither is not stated', () => {
  assert.equal(figureYear({ read: '2031-02' }), 'read 2031');
  assert.equal(figureYear({ y: 2031 }), '2031');
  assert.equal(figureYear({ y: 2030, read: '2031-02' }), 'read 2031', 'a reading year is never printed as the year of the figure');
  assert.equal(figureYear({ y: undefined, read: undefined }), NOT_STATED);
  assert.equal(figureYear({}), NOT_STATED);
  assert.equal(figureYear({ y: null, read: null }), NOT_STATED);
  assert.equal(figureYear({ y: '' }), NOT_STATED);
  assert.equal(figureYear({ y: 2031, read: '' }), '2031', 'an empty month is no month');
  for (const bad of ['2031', '2031-13', '2031-00', '2031-02-03', 'February 2031']) assert.equal(figureYear({ y: 2031, read: bad }), NOT_STATED, `"${bad}": a read that is not a month is refused, not guessed`);
});

test('the real vessel classes: no record prints a plain year where it has a month read, and none prints "year not stated"', () => {
  let read = 0;
  let kept = 0;
  for (const c of classes) {
    const recs = [
      ['size', c.size, { y: c.size.y, read: c.size.read }],
      ['typical size', c.size, { y: c.size.typicalY, read: c.size.typicalRead }],
      ...(c.std ? [['standard vessel', c.std, { y: c.std.y, read: c.std.read }]] : []),
    ];
    for (const [what, , f] of recs) {
      const t = figureYear(f);
      assert.notEqual(t, NOT_STATED, `${c.id} ${what}`);
      if (f.read) {
        read += 1;
        assert.equal(f.y, undefined, `${c.id} ${what}: a record with a month read has no year`);
        assert.match(t, /^read \d{4}$/, `${c.id} ${what}`);
      } else {
        kept += 1;
        assert.match(t, /^\d{4}$/, `${c.id} ${what}: a plain year`);
        assert.equal(t, String(f.y), `${c.id} ${what}`);
      }
    }
  }
  assert.ok(read > 0 && kept > read, `${read} read, ${kept} years`);
});

test('the calculator prints the year of its standard vessel, or "read 2026" where its page carries no date: every class that has speed and fuel has exactly one of y and read', () => {
  let read = 0;
  for (const c of classes) {
    if (c.std?.speed || c.std?.cons) {
      assert.ok(Number.isInteger(c.std.y) !== (c.std.read !== undefined), `${c.id}: exactly one of y and read`);
      if (c.std.read !== undefined) read += 1;
      // the calculator's text is the vessel page's: figureYear of the same record
      const d = voyageDefaults(routes.find((r) => r.vclass === c.id && r.distanceNm > 0 && r.parcelUnit === 't') ?? routes[0], null, classes, entry);
      if (d.vessel?.classId === c.id) assert.equal(String(d.vessel.y), figureYear({ y: c.std.y, read: c.std.read }), c.id);
    }
  }
  assert.ok(read > 0, 'a standard vessel read from a page with no date is among them');
  const voyage = text('lib/voyage.ts');
  assert.match(voyage, /\bo\.y \?\? \(/, 'the calculator reads the year of a page of a standard vessel, else the month read');
});

test('the vessel page prints the year of a figure through figureYear, on the tile, its title and its data-y, and the page line says "read <month>" for a read record', () => {
  const view = text('components/views/VesselView.tsx');
  assert.match(view, /figureYear\(\{ y: z\.y, read: z\.read \}\)/);
  assert.match(view, /figureYear\(\{ y: z\.typicalY, read: z\.typicalRead \}\)/);
  assert.match(view, /sub=\{typicalSub\}[\s\S]*?y=\{typicalYear\}/, 'the typical size tile passes the same text to data-y');
  assert.match(view, /title=\{`Size range \(\$\{z\.s \?\? v\.s\} · \$\{rangeYear\}\)`\} s=\{z\.s \?\? v\.s\} y=\{rangeYear\}/);
  assert.doesNotMatch(view, /z\.typicalY \?|z\.y \?|\$\{z\.y\}|\$\{z\.typicalY\}/, 'no tile prints a year of the record itself');
  assert.match(view, /pageDateText\(\{ read: props\.read \}\)/, 'the line says "read November 2026"');
  assert.match(view, /<PageLine s=\{z\.s\} url=\{z\.url\} y=\{z\.y\} read=\{z\.read\} \/>/);
  assert.match(view, /<PageLine s=\{std\.s\} url=\{std\.url\} y=\{std\.y\} read=\{std\.read\} \/>/);
});

test('the page line of a read record prints the month and the citation keeps "read 2026" whole', () => {
  assert.equal(pageDateText({ read: '2026-11' }), 'read November 2026');
  assert.deepEqual(yearsOf('read 2026'), ['read 2026']);
  assert.deepEqual(yearsOf('2024'), ['2024']);
});

test('a read page is cited as "read 2026-11" on the vessel pages and on the passage pages, which print their pages through one helper', () => {
  const ui = text('components/ui.tsx');
  assert.match(ui, /\[pageDateToken\(p\)\]/, 'PagesLine cites the token of pageDateToken');
  for (const file of ['components/views/VesselView.tsx', 'components/views/ChokepointView.tsx']) assert.match(text(file), /<PagesLine /, `${file} prints its pages with PagesLine`);
  for (const read of ['2026-11', '2026-12']) {
    const token = pageDateToken({ read });
    assert.equal(token, `read ${read}`);
    assert.deepEqual(yearsOf(token), [token]);
  }
});

// ---------------------------------------------------------------- the constraints and canals blocks of the vessel pages
const linesOf = (c) => [c.constraints?.length ? c.constraintsSrc : null, c.canalsSrc?.suez, c.canalsSrc?.panama].filter((l) => l?.length);

test('every source line of the constraints and canals blocks holds a year, a date or "read", and each of its pages its own address', () => {
  let lines = 0;
  let pages = 0;
  for (const c of classes) {
    for (const list of linesOf(c)) {
      lines += 1;
      assert.equal(new Set(list.map((p) => p.url)).size, list.length, `${c.id}: a line never names the same address twice`);
      for (const p of list) {
        pages += 1;
        const t = pageDateText(p);
        assert.match(t, /\b\d{4}\b/, `${c.id} ${p.url}: ${t}`);
        assert.notEqual(t, NOT_STATED, `${c.id} ${p.url}`);
        assert.match(p.url, /^https:\/\/\S+$/, c.id);
        assert.equal(yearsOf(pageDateToken(p)).length, 1, `${c.id}: one date for the citation`);
      }
    }
  }
  assert.ok(lines > 40 && pages > 80, `${lines} lines, ${pages} pages`);
});

test('a class has a line for each canal that is not "No restriction applied by the Atlas rules", and no block that says nothing', () => {
  for (const c of classes) {
    for (const k of ['suez', 'panama']) assert.equal(!!c.canalsSrc?.[k]?.length, !c.canals[k].startsWith('No restriction'), `${c.id} ${k}`);
    assert.equal(!!c.constraintsSrc?.length, c.constraints.length > 0, c.id);
  }
});

test('the statements of the rules are labelled "Atlas rules", with the registry\'s address for the atlas, and the page of a statement is never the registry\'s general name', () => {
  const atlas = registry.find((s) => s.id === 'atlas');
  let n = 0;
  for (const c of classes)
    for (const list of linesOf(c))
      for (const p of list)
        if (p.s === 'atlas') {
          n += 1;
          assert.equal(p.label, 'Atlas rules');
          assert.equal(p.url, atlas.url);
          assert.equal(pageDateText(p), String(p.y));
        } else {
          assert.ok(p.label, `${c.id} ${p.url}`);
        }
  assert.ok(n > 25, `${n} lines name the Atlas rules`);
});

test('the vessel page prints the constraints and each canal through the page line, and a class with no statement prints no block', () => {
  const view = text('components/views/VesselView.tsx');
  assert.match(view, /v\.constraints\.length > 0 && !!v\.constraintsSrc\?\.length && \(/, 'the block needs a statement and its pages');
  assert.match(view, /<PagesLine pages=\{v\.constraintsSrc\} \/>/);
  assert.match(view, /<PagesLine pages=\{v\.canalsSrc\?\.suez\} \/>/);
  assert.match(view, /<PagesLine pages=\{v\.canalsSrc\?\.panama\} \/>/);
  assert.doesNotMatch(view, /s="sca-rules"|s="pca-vessel-requirements"|<SourceLine s=\{v\.s\} \/>/, 'no source line with a generic name under the blocks');
});

test('every tile of the price figure carries the source and the year that "Copy citation" reads', () => {
  const view = text('components/PriceFigure.tsx');
  // each opening tag of a `kpi` tile, up to its closing bracket (a `>` inside a template string of an attribute is not one: the tag is read attribute by attribute)
  const tiles = [];
  for (const m of view.matchAll(/<div\s+class="kpi"/g)) {
    let i = m.index + m[0].length;
    let depth = 0;
    let quote = '';
    for (; i < view.length; i++) {
      const c = view[i];
      if (quote) {
        if (c === quote && view[i - 1] !== '\\') quote = '';
      } else if (c === '"' || c === "'" || c === '`') quote = c;
      else if (c === '{') depth++;
      else if (c === '}') depth--;
      else if (c === '>' && depth === 0) break;
    }
    tiles.push(view.slice(m.index, i + 1));
  }
  assert.ok(tiles.length >= 2, `${tiles.length} tiles`);
  for (const tag of tiles) {
    assert.match(tag, /\bdata-src=\{m\.s\}/, `a tile without data-src: ${tag.slice(0, 80)}`);
    assert.match(tag, /\bdata-y=\{st\.last\.t\.slice\(0, 4\)\}/, `a tile without data-y: ${tag.slice(0, 80)}`);
  }
  // the tile of the change on one year is among them, and the allowance for it is gone
  assert.ok(tiles.some((t) => /Change of /.test(t)), 'the tile of the change is read');
  assert.ok(!/Change on one year|Change on previous year/.test(fs.readFileSync(path.join(here, 'provenance-allow.json'), 'utf8')), 'no allowance is left for the tile of the change');
});
