/**
 * Negative tests of scripts/validate-freight.mjs: a small valid data folder passes, and each way of breaking it
 * (a port index out of range, a mask wider than the gate list, a lane that names a passage that does not exist...)
 * makes the validator report it and the command exit 1.
 *
 *     node web/scripts/validate-freight.test.mjs
 */
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { customsPoint, EU_SEA_THROUGH, FOREIGN_SHARE, ONE_CARGO_POINTS, validateFreight } from './validate-freight.mjs';

const script = path.join(path.dirname(fileURLToPath(import.meta.url)), 'validate-freight.mjs');

const base = () => ({
  chokepoints: [{ id: 'suez' }, { id: 'panama' }, { id: 'malacca' }],
  countries: [{ c: 'AUS' }, { c: 'CHN' }, { c: 'MNG' }],
  places: [{ c: 'GIB' }],
  caveats: { 'crude-irn': { kind: 'unrecorded', text: 'x', group: 'crude-oil', o: 'IRN', d: null } },
  lane: {
    group: 'coal',
    k: 'thermal-coal',
    unit: 'Mt',
    y: 2024,
    s: 'baci',
    portsRead: '2026-11',
    years: [2023, 2024],
    seaborne: [1, 2],
    world: [1, 2],
    ports: {
      AAAAA: { id: 'AAAAA', name: 'A', c: 'AUS', at: [0, 0], zone: 'z', s: 'wikipedia', url: 'https://example.org' },
      BBBBB: { id: 'BBBBB', name: 'B', c: 'CHN', at: [1, 1], zone: null, s: 'wikipedia', url: 'https://example.org' },
    },
    lanes: [
      {
        id: 'coal:AUS-CHN', k: 'thermal-coal', p: 'coal', o: 'AUS', d: 'CHN', set: 'main', load: ['AAAAA'], discharge: ['BBBBB'], portBasis: 'open',
        opts: [{ load: 'AAAAA', discharge: 'BBBBB', nm: 10, days: 1, via: ['panama'], w: null }],
        vclass: ['panamax'], distanceNm: 100, days: 5, via: ['malacca'], viaAlt: [['suez', 'panama']],
        flow: { v: 1.2, u: 'Mt', y: 2024, s: 'baci' }, share: 0.1, hist: [1, 1.2], g: [],
      },
    ],
  },
  pairs: {
    group: 'coal', k: 'thermal-coal', y: 2024, s: 'baci', unit: 'kt', seaborne: 1200,
    ports: [['AAAAA', 'A', 'AUS', 'z'], ['BBBBB', 'B', 'CHN', null]],
    classes: ['panamax'], gates: ['suez', 'panama', 'malacca'],
    cols: ['o', 'd', 'kt', 'm', 'load', 'dis', 'nm', 'cls', 'via', 'alt', 'f'],
    rows: [['AUS', 'CHN', 1200, 0, 0, 1, 100, 0, 4, 3, 4], ['MNG', 'CHN', 800, 3, -1, -1, 0, -1, 0, 0, 0]],
  },
});

function write(root, d) {
  const put = (rel, doc) => {
    fs.mkdirSync(path.dirname(path.join(root, rel)), { recursive: true });
    fs.writeFileSync(path.join(root, rel), JSON.stringify(doc));
  };
  put('freight/chokepoints.json', d.chokepoints);
  put('freight/caveats.json', d.caveats);
  put('countries/index.json', d.countries);
  put('countries/places.json', d.places);
  put('freight/lanes/coal.json', d.lane);
  put(`freight/pairs/${d.pairsFile ?? 'coal'}.json`, d.pairs);
  if (d.routes) put('freight/routes.json', d.routes);
  if (d.classes) put('freight/vessel-classes.json', d.classes);
  if (d.sources) put('sources.json', d.sources);
  if (d.events) put('freight/events.json', d.events);
  if (d.alerts) put('freight/alerts.json', d.alerts);
  if (d.commodities) put('commodities/index.json', d.commodities);
  if (d.prices) put('prices/index.json', d.prices);
  if (d.market) put('freight/market-now.json', d.market);
  if (d.weekly) put('freight/portwatch/suez.json', d.weekly);
  if (d.laneRows) {
    put('freight/chokepoint-lanes.json', { s: 'atlas', y: 2024, unit: 'Mt', groups: {}, chokepoints: d.laneRows });
    for (const c of d.chokepoints) if (!d.noSplit?.includes(c.id)) put(`freight/chokepoint-lanes/${c.id}.json`, { s: 'atlas', y: 2024, unit: 'Mt', groups: {}, chokepoints: { [c.id]: d.splitRows?.[c.id] ?? d.laneRows[c.id] ?? [] } });
  }
  if (d.monthlyDocs) {
    for (const [g, doc] of Object.entries(d.monthlyDocs)) put(`freight/lanes-monthly/${g}.json`, doc);
    if (d.monthlyIndex !== false) put('freight/lanes-monthly/index.json', d.monthlyIndex ?? { groups: Object.keys(d.monthlyDocs).sort(), to: Object.values(d.monthlyDocs).map((x) => x.to).sort().pop() });
  }
  if (d.split) put('freight/port-split/usa-load.json', d.split);
  if (d.arrivals) put('freight/port-split/usa-discharge.json', d.arrivals);
  if (d.notices) put('freight/passage-notices.json', d.notices);
  if (d.assets) put('infrastructure/ports.geojson', { type: 'FeatureCollection', features: d.assets.map((id) => ({ properties: { id } })) });
}

/** A valid events and alerts layer on top of base(). */
const withAlerts = (d) => {
  d.commodities = [{ id: 'thermal-coal' }, { id: 'lng' }];
  d.assets = ['fujairah'];
  d.prices = [{ id: 'lng-m', k: 'lng' }, { id: 'coal-m', k: 'thermal-coal' }];
  d.events = [{ id: 'ev1', date: '2026-02-28', title: 't', kind: 'conflict', chokepoints: ['suez'], commodities: ['lng'], countries: ['AUS'], assets: ['fujairah'], summary: 's', src: 'https://example.org' }];
  d.alerts = [{
    id: 'a1', title: 'T', since: '2026-02', severity: 'high', severityNote: 'n', text: 'x', checked: '2026-11-23', event: 'ev1', src: 'https://example.org',
    chokepoints: ['suez'], commodities: ['lng'], countries: ['AUS'], exporters: [], importers: [],
    measures: [{ chokepoint: 'suez', to: '2026-11-15', transits: { now: 10, yearAgo: 20, avg2023: 30 }, s: 'portwatch' }],
  }];
};

function run(mutate) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'freight-validate-'));
  try {
    const d = base();
    mutate?.(d);
    write(root, d);
    const errors = [];
    const warn = console.warn;
    console.warn = () => {};
    try {
      validateFreight(root, errors);
    } finally {
      console.warn = warn;
    }
    const cli = spawnSync(process.execPath, [script, root], { encoding: 'utf8' });
    return { errors, status: cli.status };
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
}

let failed = 0;
function test(name, fn) {
  try {
    fn();
    console.log(`ok   ${name}`);
  } catch (e) {
    failed++;
    console.log(`FAIL ${name}\n     ${e.message}`);
  }
}
const rejects = (name, mutate, expected) =>
  test(name, () => {
    const { errors, status } = run(mutate);
    assert.ok(errors.some((e) => e.includes(expected)), `expected an error containing "${expected}", got ${JSON.stringify(errors)}`);
    assert.equal(status, 1, 'the command must exit 1');
  });

test('a valid folder passes and the command exits 0', () => {
  const { errors, status } = run();
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
rejects('a port index out of range', (d) => (d.pairs.rows[0][4] = 9), 'load = 9');
rejects('a class index out of range', (d) => (d.pairs.rows[0][7] = 3), 'cls = 3');
rejects('a mode out of range', (d) => (d.pairs.rows[0][3] = 5), 'm = 5');
// ---- a pair that goes overland (3) or whose mode is not known (4) has no ship
test('a pair whose sea or land is not known passes with no port, no distance and no lane', () => {
  const { errors } = run((d) => (d.pairs.rows[1][3] = 4));
  assert.deepEqual(errors, []);
});
for (const [mode, said] of [[3, 'overland'], [4, 'sea or land not known']])
  for (const [col, v] of [[4, 0], [5, 1], [6, 120], [7, 0], [8, 1], [9, 1], [10, 4]])
    rejects(`mode ${mode} with a value in column ${col}`, (d) => { d.pairs.rows[1][3] = mode; d.pairs.rows[1][col] = v; }, `mode ${mode} (${said}) and a route or a lane`);
// ---- two mainland countries of the EU: the mode of Eurostat's port statistics, named in the file and on the lane
const eu = (over = {}) => (d) => {
  d.countries.push({ c: 'SWE' }, { c: 'DEU' });
  d.sources = [...(d.sources ?? []), { id: 'baci' }, { id: 'wikipedia' }, { id: 'atlas' }, { id: 'eurostat-maritime' }];
  d.pairs.ports.push(['AAAAS', 'S', 'SWE', 'z'], ['AAAAD', 'D', 'DEU', 'z']);
  d.pairs.rows.push(['SWE', 'DEU', 100, 0, 2, 3, 389, 0, 0, 0, 4]);
  d.pairs.seaborne = 1300;
  d.pairs.seaSrc = 'eurostat-maritime';
  d.pairs.rest = [['SWE', 'DEU', 40, 'eurostat-maritime']];
  d.lane.ports.AAAAS = { id: 'AAAAS', name: 'S', c: 'SWE', at: [2, 2], zone: 'z', s: 'wikipedia', url: 'https://example.org' };
  d.lane.ports.AAAAD = { id: 'AAAAD', name: 'D', c: 'DEU', at: [3, 3], zone: 'z', s: 'wikipedia', url: 'https://example.org' };
  d.lane.lanes.push({ ...d.lane.lanes[0], id: 'coal:SWE-DEU', o: 'SWE', d: 'DEU', load: ['AAAAS'], discharge: ['AAAAD'], portBasis: 'single', opts: undefined, distanceNm: 389, via: [], viaAlt: [], flow: { v: 0.1, u: 'Mt', y: 2024, s: 'atlas', n: 'x' }, share: 0.01, hist: [0.1, 0.1], seaSrc: 'eurostat-maritime', ...over });
};
const euErrors = (mutate) => run(mutate).errors.filter((e) => /mainland countries|seaSrc|rest entry/.test(e));
test('a lane by sea between two mainland countries of the EU passes with the source of its split', () => assert.deepEqual(euErrors(eu()), []));
test('a lane between two mainland countries of the EU goes through a port of a third one only where the port statistics count it', () => {
  const through = (o, c) => (d) => { eu({ transit: { port: 'AAAAT', c, s: 'wikipedia', url: 'https://example.org', basis: 'page names the cargo', landlocked: false } })(d); d.lane.lanes.at(-1).o = o; };
  const said = (mutate) => run(mutate).errors.filter((e) => /do not count/.test(e));
  assert.equal(said(through('SWE', 'NOR')).length, 1, 'coal of Sweden: the statistics count the ore only');
  assert.deepEqual(EU_SEA_THROUGH, { 'iron-ore:SWE': 'NOR' });
  EU_SEA_THROUGH['coal:SWE'] = 'NOR'; // the made files are of coal
  try {
    assert.deepEqual(said(through('SWE', 'NOR')), []);
    assert.equal(said(through('SWE', 'GBR')).length, 1, 'another third country');
    assert.equal(said(through('FIN', 'NOR')).length, 1, 'another exporter');
  } finally { delete EU_SEA_THROUGH['coal:SWE']; }
});
test('two mainland countries of the EU: every other way is refused', () => {
  for (const [mutate, text] of [
    [eu({ seaSrc: undefined }), 'seaSrc goes with a lane between two mainland countries of the EU'],
    [eu({ seaSrc: 'nowhere' }), 'seaSrc "nowhere" is a source of sources.json'],
    [eu({ histAll: true }), 'whose history is by sea'],
    [(d) => { eu()(d); d.lane.lanes[0].seaSrc = 'eurostat-maritime'; }, 'seaSrc goes with a lane between two mainland countries of the EU'],
    [(d) => { eu()(d); delete d.pairs.seaSrc; }, 'the file names no source for it'],
    [(d) => { eu()(d); d.pairs.seaSrc = 'nowhere'; }, 'seaSrc "nowhere" is not in sources.json'],
    [(d) => { eu()(d); d.pairs.rows[2][3] = 2; }, 'have the mode of Eurostat'],
    [(d) => { eu()(d); d.pairs.rows[2][3] = 1; }, 'have the mode of Eurostat'],
    [(d) => { eu()(d); d.pairs.rest = [['SWE', 'DEU', 40, 'nowhere']]; }, 'rest entry'],
    [(d) => { eu()(d); d.pairs.rest = [['SWE', 'DEU', 40]]; }, 'rest entry'],
  ]) assert.ok(euErrors(mutate).some((e) => e.includes(text)), text);
});
rejects('a mask wider than the gate list', (d) => (d.pairs.rows[0][8] = 8), 'via = 8');
rejects('a row shorter than the columns', (d) => d.pairs.rows[0].pop(), 'values for 11 columns');
rejects('bits of f above 6', (d) => (d.pairs.rows[0][10] = 128), 'f = 128');
// ---- rows added from the importer's own declaration (bit 4 of f) and the overland part of a pair cut by mode
test('a row added from a declaration, with its source, and a rest list pass', () => {
  const { errors } = run((d) => {
    d.pairs.rows[1][10] = 16;
    d.pairs.added = { 'MNG-CHN': 'comtrade' };
    d.pairs.rest = [['AUS', 'CHN', 300, 'census-exports']];
  });
  assert.deepEqual(errors, []);
});
rejects('a row flagged as added with no source', (d) => (d.pairs.rows[1][10] = 16), 'has no source in added');
rejects('an added source for a row that is not flagged', (d) => (d.pairs.added = { 'MNG-CHN': 'comtrade' }), 'no flagged row for that pair');
rejects('a rest entry for a pair with no row', (d) => (d.pairs.rest = [['AUS', 'MNG', 3, 'census-exports']]), 'rest entry');
rejects('a rest entry with no source of the split', (d) => (d.pairs.rest = [['AUS', 'CHN', 3]]), 'rest entry');
// ---- the note of a ship type, written once on the passage (GV6D.1)
const withTypeNote = (extra = {}) => (d) => {
  d.chokepoints[0].estimates = [{ k: 'coal', p: 'coal', f: { v: 1, u: '%', y: 2024, s: 'atlas', n: 'at least 1 Mt of 2 Mt of seaborne coal' }, mt: [1, 1] }];
  d.chokepoints[0].typeNotes = { dry: { name: 'dry bulk', y: 2024, low: 2, ref: 1, best: 3, bestY: 2023, cmp: 'above', regime: 'whole', capped: 0, groups: 1, line: 'Dry bulk: a line', n: 'The reason', ...extra } };
};
test('a note of a ship type on the passage passes', () => {
  const { errors } = run(withTypeNote());
  assert.deepEqual(errors, []);
});
rejects('a note of an unknown ship type', (d) => { withTypeNote()(d); d.chokepoints[0].typeNotes.ship = d.chokepoints[0].typeNotes.dry; }, 'not a ship type');
rejects('a note of a ship type without its line', withTypeNote({ line: '' }), 'no line');
rejects('a note of a ship type with an unknown regime', withTypeNote({ regime: 'half' }), 'regime "half"');
rejects('a note of a ship type repeated in an estimate', (d) => { withTypeNote()(d); d.chokepoints[0].estimates[0].f.n += ". The 'at least' tonnage is above IMF PortWatch's estimate for all dry bulk ships"; }, 'repeated in the estimate');
rejects('a gate that is not a chokepoint', (d) => (d.pairs.gates[0] = 'nowhere'), 'gate "nowhere"');
rejects('more than 31 gates', (d) => (d.pairs.gates = Array.from({ length: 32 }, (_, i) => (i < 3 ? d.pairs.gates[i] : 'suez'))), '32 gates');
rejects('a lane that names a passage that does not exist', (d) => (d.lane.lanes[0].via = ['atlantis']), '"atlantis"');
rejects('a viaAlt passage that does not exist', (d) => (d.lane.lanes[0].viaAlt = [['suez', 'atlantis']]), '"atlantis"');
rejects('a lane port missing from the ports table', (d) => (d.lane.lanes[0].load = ['ZZZZZ']), 'port ZZZZZ');
rejects('a lane port without "s"', (d) => delete d.lane.ports.AAAAA.s, 'has no "s"');
rejects('a transit port without a source', (d) => (d.lane.lanes[0].transit = { port: 'AAAAA', c: 'AUS' }), 'transit port has no source');
rejects('a caveat that does not exist', (d) => (d.lane.lanes[0].caveat = 'nope'), 'caveat "nope"');
// ---- a caveat about the cargo of one country, counted twice: its partners in `pairs`, its two figures and what both sides declare in `sum`. The tonnages are those of the
// rows: 1.2 Mt from Australia and 0.8 from Mongolia for China. The bits: a lane, a caveat (2) and a figure to check (8)
const SUM = { v: 2, once: 1.4, rank: [1, 2], declared: 2, own: 1.2, theirs: 0.6, n: 1 };
const twice = (more = {}, bits = 14) => (d) => {
  d.caveats['double-coal-chn'] = { kind: 'counted-twice', text: 'x', short: 'x', partners: 'x', group: 'coal', o: null, d: 'CHN', y: 2024, sum: SUM, pairs: { AUS: { n: 'y', v: 1.2, once: 0.6, said: 'counted twice' } }, ...more };
  d.pairs.rows[0][10] = bits;
};
/** The same for the cargo that Australia exports: its buyer is named in `pairs`. */
const sold = (more = {}, bits = 14) => twice({ o: 'AUS', d: null, sum: { ...SUM, v: 1.2, once: 0.6, declared: 1.2 }, pairs: { CHN: { n: 'y', v: 1.2, once: 0.6, said: 'counted twice' } }, ...more }, bits);
test('a caveat about an importer and its sellers passes', () => assert.deepEqual(run(twice()).errors, []));
test('a caveat about an exporter and its buyers passes', () => assert.deepEqual(run(sold()).errors, []));
test('a partner whose figure is its own declaration has its sentence and no figure', () => {
  assert.deepEqual(run(twice({ pairs: { AUS: { n: 'y' } } })).errors, []);
  assert.deepEqual(run(sold({ pairs: { CHN: { n: 'y' } } })).errors, []);
});
rejects('a caveat without a text', twice({ text: '' }), 'has no text');
rejects('a caveat with no origin and no seller', twice({ pairs: {} }), 'has pairs, or no origin');
rejects('a caveat with no origin and no pairs', twice({ pairs: undefined }), 'has pairs, or no origin');
rejects('a caveat with no origin and no year', twice({ y: undefined }), 'has pairs, or no origin');
rejects('a caveat with pairs on an exporter and an importer', twice({ o: 'AUS' }), 'not both');
rejects('a caveat with pairs and no sum', twice({ sum: undefined }), 'its sum has no v');
rejects('a cargo counted once that is above the one counted twice', twice({ sum: { ...SUM, once: 2.1 } }), 'is not below that of the customs file');
rejects('a cargo counted twice without its short sentence', twice({ short: undefined }), 'has no sentence "short"');
rejects('a cargo counted twice without the text of the table on the other side', twice({ partners: '' }), 'has no sentence "partners"');
rejects('a cargo counted twice in another year than that of the pairs', twice({ y: 2023 }), 'is about 2023, and pairs/coal.json holds 2024');
rejects('a cargo counted twice whose tonnage is not that of its rows', twice({ sum: { ...SUM, v: 20 } }), 'its tonnage, 20 Mt, is not that of its rows');
rejects('a pair whose tonnage is not that of its row', twice({ pairs: { AUS: { n: 'y', v: 12, once: 0.6, said: 'counted twice' } } }), 'the 12 Mt of AUS are not the 1.2 Mt of its row');
rejects('a partner that has no row', twice({ pairs: { KWX: { n: 'y' } } }), 'KWX has no row in pairs/coal.json');
test('a lane tagged with the caveat of its own cargo passes', () => {
  assert.deepEqual(run((d) => (twice()(d), (d.lane.lanes[0].caveat = 'double-coal-chn'))).errors, []);
  assert.deepEqual(run((d) => (sold()(d), (d.lane.lanes[0].caveat = 'double-coal-chn'))).errors, []);
});
rejects('a lane tagged with the caveat of another cargo', (d) => (twice({ pairs: { MNG: { n: 'y' } } })(d), (d.pairs.rows[1][10] = 2), (d.lane.lanes[0].caveat = 'double-coal-chn')), 'is about the cargo of other countries');
rejects('a cargo counted twice without the ranks', twice({ sum: { ...SUM, rank: undefined } }), 'its rank is not that of the customs file');
rejects('a rank that is better with the single count', twice({ sum: { ...SUM, rank: [2, 1] } }), 'its rank is not that of the customs file');
test('a rank that the single count leaves as it is passes', () => assert.deepEqual(run(twice({ sum: { ...SUM, rank: [1, 1] } })).errors, []));
test('a partner whose value alone is too high, or whose value is another case than its tonnage, passes', () => {
  assert.deepEqual(run(twice({ pairs: { AUS: { n: 'y', usd: 0.4, usdOnce: 0.2, usdSaid: 'counted twice' } } })).errors, []);
  assert.deepEqual(run(twice({ pairs: { AUS: { n: 'y', v: 1.2, once: 0.9, said: 'too high', theirs: 0.3, usd: 0.4, usdOnce: 0.2, usdSaid: 'counted more than once' } } })).errors, []);
});
const said = 'counted twice';
rejects('a seller without a sentence', twice({ pairs: { AUS: { v: 1.2, once: 0.6, said } } }), 'no sentence for AUS');
rejects('a buyer without a sentence', sold({ pairs: { CHN: { v: 1.2, once: 0.6, said } } }), 'no sentence for CHN');
rejects('a seller with one figure of the two', twice({ pairs: { AUS: { n: 'y', v: 1.2, said } } }), 'must have v, once, the smaller, and said');
rejects('a figure counted once that is above the one counted twice', twice({ pairs: { AUS: { n: 'y', v: 0.6, once: 1.2, said } } }), 'must have v, once, the smaller, and said');
rejects('a seller whose tonnage does not say what it is', twice({ pairs: { AUS: { n: 'y', v: 1.2, once: 0.6 } } }), 'must have v, once, the smaller, and said');
rejects('a seller whose tonnage is said in other words', twice({ pairs: { AUS: { n: 'y', v: 1.2, once: 0.6, said: 'doubled' } } }), 'and said (counted twice, counted more than once, too high)');
rejects('a seller whose value has no single count', twice({ pairs: { AUS: { n: 'y', v: 1.2, once: 0.6, said, usd: 0.4, usdSaid: said } } }), 'must have usd, usdOnce, the smaller, and usdSaid');
rejects('a seller whose row has no caveat bit', twice({}, 12), 'the row AUS-CHN has no caveat bit');
rejects('a buyer whose row has no caveat bit', sold({}, 12), 'the row AUS-CHN has no caveat bit');
rejects('a seller whose tonnage is too high and whose row has no check bit', twice({}, 6), 'the row AUS-CHN has no check bit');
test('a partner whose value alone is too high needs no check bit: the row holds tonnes', () => assert.deepEqual(run(twice({ pairs: { AUS: { n: 'y', usd: 0.4, usdOnce: 0.2, usdSaid: 'counted twice' } } }, 6)).errors, []));
// ---- the share of a passage with such a cargo counted once: beside the note that says so, and there alone
const HOLDS = 'at least 1 Mt of 2 Mt of seaborne coal. China\'s coal imports of 2024 are probably counted twice in the seaborne total (CEPII BACI); counted once, the share would be about 0.7%';
const shareOnce = (once, n = HOLDS) => (d) => {
  d.chokepoints[0].estimates = [{ k: 'coal', p: 'coal', f: { v: 1, u: '%', y: 2024, s: 'atlas', n }, mt: [1, 1], ...(once ? { once } : {}) }];
};
test('a share with a cargo counted once passes, with the countries whose cargo crosses the passage or with none', () => {
  assert.deepEqual(run(shareOnce({ v: 0.7, of: ['CHN'] })).errors, []);
  assert.deepEqual(run(shareOnce({ v: 0.7 })).errors, []);
});
rejects('a share whose note says that a cargo is counted twice, without the share counted once', shareOnce(null), 'once is a share in %');
rejects('a share with a cargo counted once whose note does not say so', shareOnce({ v: 0.7 }, 'at least 1 Mt of 2 Mt of seaborne coal'), 'once is a share in %');
for (const once of [{ v: 107 }, { v: -1 }, { v: 0.7, of: [] }, { v: 0.7, of: ['China'] }, { of: ['CHN'] }]) rejects(`a share counted once that is ${JSON.stringify(once)}`, shareOnce(once), 'once is a share in %');
// ---- a voyage in two ships, with a pipeline between them: a sentence with the pages it rests on
const twoShips = (page, way = {}) => (d) => {
  d.sources = [{ id: 'atlas' }, { id: 'baci' }, { id: 'wikipedia' }, { id: 'trade-press' }];
  d.lane.lanes[0].way = { n: 'Part of it crosses by pipeline.', src: [{ s: 'trade-press', url: 'https://example.com/pipeline', label: 'A page', published: '2021-08-13', ...page }], ...way };
};
test('a voyage in two ships with its page passes', () => assert.deepEqual(run(twoShips()).errors, []));
rejects('a voyage in two ships whose page is not in the registry', twoShips({ s: 'nope' }), 'way source id "nope"');
rejects('a voyage in two ships whose page has no date', twoShips({ published: undefined }), 'way has none of y, published, updated and read');
for (const way of [{ n: ' ' }, { src: [] }, { src: undefined }]) rejects(`a voyage in two ships with no sentence or no page: ${JSON.stringify(way)}`, twoShips({}, way), 'way is not a sentence (n) with the pages it rests on (src)');
rejects('an estimated flow that keeps the source baci', (d) => (d.lane.lanes[0].flow.est = true), 'source id "atlas"');
rejects('a set that is neither main nor history', (d) => (d.lane.lanes[0].set = 'big'), 'set "big"');
rejects('a lane without a set once the pairs table exists', (d) => delete d.lane.lanes[0].set, 'no "set"');
rejects('a main lane under the floor of its group', (d) => (d.lane.lanes[0].flow.v = 0.01), 'floor');
rejects('a portBasis outside its list', (d) => (d.lane.lanes[0].portBasis = 'guess'), 'portBasis "guess"');
rejects('a portRule on a lane whose ports are not an open choice', (d) => ((d.lane.lanes[0].portBasis = 'single'), (d.lane.lanes[0].portRule = true)), 'portRule');
// ---- the source of a port, an end whose port is not known, and the shares of the customs districts (block 7)
const UNKNOWN = { id: '?CCCCC', name: 'Port not known', c: 'AUS', at: [130, -12], zone: null, basis: 'port not known', s: null, unknown: true };
const withUnknown = (over = {}) => (d) => {
  d.lane.ports['?CCCCC'] = { ...UNKNOWN, ...over };
  d.lane.lanes[0].load = ['?CCCCC'];
  d.pairs.bases = ['page names the cargo', 'port not known'];
  d.pairs.ports.push(['?CCCCC', 'Port not known', 'AUS', null, 1, null]);
};
test('an end whose port is not known passes, in the lane file and in the pairs file', () => {
  const { errors, status } = run(withUnknown());
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
rejects('a named port with no source page', (d) => (d.lane.ports.AAAAA.s = null), 'no source page');
rejects('a port that is not known and has a name', withUnknown({ name: 'Darwin' }), 'do not say the same');
rejects('a port that is not known without the mark "unknown"', (d) => { withUnknown()(d); delete d.lane.ports['?CCCCC'].unknown; }, 'do not say the same');
rejects('a port that is not known with a source', withUnknown({ s: 'wikipedia', url: 'https://en.wikipedia.org/wiki/Darwin' }), 'has no source and no zone');
rejects('a named port whose basis is "port not known"', (d) => (d.lane.ports.AAAAA.basis = 'port not known'), 'do not say the same');
rejects('a pairs port that is not known and has a name', (d) => { withUnknown()(d); d.pairs.ports.at(-1)[1] = 'Darwin'; }, 'do not say the same');
rejects('a pairs port that is not known and has a zone', (d) => { withUnknown()(d); d.pairs.ports.at(-1)[3] = 'n-australia'; }, 'has no zone');
rejects('a pairs port that is not known with the basis of a page', (d) => { withUnknown()(d); d.pairs.ports.at(-1)[4] = 0; }, 'its port is not known');
rejects('a named pairs port with the basis "port not known"', (d) => { withUnknown()(d); d.pairs.ports[0][4] = 1; }, 'it is named');
test('a port whose page was read in another month than the file says carries that month', () => {
  const { errors } = run((d) => (d.lane.ports.AAAAA.read = '2031-02'));
  assert.deepEqual(errors, []);
});
// a port that loads some lanes of a file and discharges others: one record for each role where the two are not the same
const PAGE = { basis: 'page names the cargo', s: 'wikipedia', url: 'https://example.org' };
const bothEnds = (change = () => {}) => (d) => {
  const p = d.lane.ports.AAAAA;
  Object.assign(p, PAGE, { basis: 'page names the cargo in the other direction' });
  p.as = { load: { ...PAGE }, discharge: { ...PAGE, basis: p.basis } };
  change(p);
};
test('a port of both ends passes with the page and the basis of each role', () => {
  const { errors, status } = run(bothEnds());
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
rejects('a port of both ends with the record of one role only', bothEnds((p) => delete p.as.load), 'is not one record for "load" and one for "discharge"');
rejects('a port of both ends whose two records are the same', bothEnds((p) => (p.as.load = p.as.discharge)), 'gives the same record twice');
rejects('a role with no source page', bothEnds((p) => (p.as.load.s = null)), 'no source page');
rejects('a role with the basis of an unknown port', bothEnds((p) => (p.as.load.basis = 'port not known')), 'is not one of a named port');
rejects('a port whose own record is the one of neither role', bothEnds((p) => (p.basis = 'general port of the country')), 'neither the one of "load" nor the one of "discharge"');
rejects('a reading month that is not a month', (d) => (d.lane.ports.AAAAA.read = 'December 2026'), 'is not a month');
rejects('a reading month that repeats the one of the file', (d) => (d.lane.ports.AAAAA.read = d.lane.portsRead), 'other than the file');
const through = (basis) => (d) => (d.lane.lanes[0].transit = { port: 'AAAAA', c: 'AUS', s: 'wikipedia', url: 'https://example.org', ...(basis ? { basis } : {}) });
rejects('a transit port without its basis', through(), "the transit port's basis \"undefined\" is not one of a named port");
rejects('a transit port with the basis of an unknown port', through('port not known'), "the transit port's basis \"port not known\" is not one of a named port");
rejects('a transit port whose reading month is not a month', (d) => (d.lane.lanes[0].transit = { port: 'AAAAA', c: 'AUS', s: 'wikipedia', read: '2026' }), 'the transit port\'s read "2026" is not a month');
rejects('a transit port that repeats the reading month of the file', (d) => (d.lane.lanes[0].transit = { port: 'AAAAA', c: 'AUS', s: 'wikipedia', read: d.lane.portsRead }), 'other than the file');
/** The split file that a measured lane stands on: a district for each share, the rest under "*", of which `west` is on the Pacific side; for an arrival, a customs port in each district. */
const standsOn = (shares, arrival, west = 0) => {
  const rows = shares.map((w, i) => [String(11 + i), 1000 * (w || 0)]);
  const rest = 1000 - rows.reduce((n, r) => n + r[1], 0);
  if (rest > 1e-9) rows.push(['*', rest]);
  const table = (f) => Object.fromEntries(shares.map((_, i) => [String(11 + i), f(String(11 + i))]));
  const group = { kind: 'customs district', basis: 'vessel shipping weight', y: 2024, s: 'atlas', inputs: ['census'], read: '2026-12' };
  const head = { note: 'n', places: table((k) => `District ${k}`) };
  return arrival
    ? { d: 'USA', side: 'discharge', ...head, ports: Object.fromEntries(shares.map((_, i) => [`${11 + i}01`, `Port ${i}`])), groups: { coal: { ...group, all: rows, from: { AUS: rows }, pacific: { AUS: west }, port: { AUS: table((k) => [`${k}01`, 0.9]) } } } }
    : { o: 'USA', side: 'load', ...head, groups: { coal: { ...group, all: rows, to: { CHN: rows }, pacific: { CHN: west } } } };
};
const measured = (w, opts = []) => (d) => {
  const l = d.lane.lanes[0];
  delete l.portRule;
  Object.assign(l, { o: 'USA', portBasis: 'measured', w, wSrc: { s: 'census', y: 2024, read: '2026-12' }, opts: opts.map((x) => ({ load: 'BBBBB', discharge: l.discharge[0], nm: 100, days: 1, via: [], w: x })) });
  if (!opts.length) delete l.opts;
  d.sources = [...(d.sources ?? []), { id: 'atlas' }, { id: 'census', name: 'Census' }];
  d.split = standsOn([w, ...opts], false);
};
const measuredErrors = (mutate) => run(mutate).errors.filter((e) => /measured lane|shares of its (loading|ports)|w and wSrc/.test(e));
test('a measured lane: one loading port with half of the trade or more, or two with their shares, the largest first', () => {
  for (const [w, opts] of [[0.5, []], [1, []], [0.47, [0.35]], [0.4, [0.4]]]) assert.deepEqual(measuredErrors(measured(w, opts)), [], `${w} ${opts}`);
  for (const [w, opts, text] of [[0.47, [], 'half of the trade'], [0.6, [0.3], 'half of the trade'], [0.3, [0.4], 'the largest first'], [undefined, [], 'needs the share'], [0.4, [null], 'needs the share'], [0, [], 'needs the share']])
    assert.ok(measuredErrors(measured(w, opts)).some((e) => e.includes(text)), `${w} ${opts}: ${text}`);
});
test('a measured lane with a second port of discharge: the option of the same loading port has no share, and the order of the two loading ports is that of the file', () => {
  const second = (d) => {
    measured(0.42, [0.41])(d);
    const l = d.lane.lanes[0];
    l.opts.push({ load: l.load[0], discharge: 'BBBBB', nm: 100, days: 1, via: [], w: null });
  };
  assert.deepEqual(measuredErrors(second), []);
});
/** The same lane with the United States at the other end: the shares are those of its ports of arrival. */
const arriving = (w, opts = []) => (d) => {
  measured(w)(d);
  const l = d.lane.lanes[0];
  Object.assign(l, { o: 'AUS', d: 'USA', opts: opts.map((x) => ({ load: l.load[0], discharge: 'AAAAA', nm: 100, days: 1, via: [], w: x })) });
  if (!opts.length) delete l.opts;
  delete d.split;
  d.arrivals = standsOn([w, ...opts], true);
};
test('a measured lane into the United States: the same rule on its ports of arrival', () => {
  for (const [w, opts] of [[0.5, []], [1, []], [0.47, [0.35]], [0.4, [0.4]]]) assert.deepEqual(measuredErrors(arriving(w, opts)), [], `${w} ${opts}`);
  for (const [w, opts, text] of [[0.47, [], 'the port of arrival of the district with half of the trade'], [0.6, [0.3], 'half of the trade'], [0.3, [0.4], 'the largest first'], [undefined, [], 'each of its ports of arrival'], [0.4, [null], 'each of its ports of arrival']])
    assert.ok(measuredErrors(arriving(w, opts)).some((e) => e.includes(text)), `${w} ${opts}: ${text}`);
  const second = (d) => {
    arriving(0.42, [0.41])(d);
    const l = d.lane.lanes[0];
    l.opts.push({ load: 'BBBBB', discharge: l.discharge[0], nm: 100, days: 1, via: [], w: null });
  };
  assert.deepEqual(measuredErrors(second), [], 'a second loading port has no share of its own');
});
// ---- a measured lane is held to the rows of the split file it stands on
const drifted = (name, at, change, text) => {
  test(`a measured lane that has drifted from its split file: ${name}`, () => {
    for (const [side, lane] of [['usa-load.json', measured(0.47, [0.35])], ['usa-discharge.json', arriving(0.47, [0.35])]]) {
      if (at && at !== side) continue;
      const errors = measuredErrors((d) => { lane(d); change(d.lane.lanes[0], d.split ?? d.arrivals, d); });
      assert.ok(errors.some((e) => e.includes(text)), `${side}: ${JSON.stringify(errors)}`);
    }
  });
};
drifted('no file', null, (l, f, d) => { delete d.split; delete d.arrivals; }, 'has the rows of its districts in freight/port-split/');
drifted('no row for its partner', null, (l, f) => { const g = f.groups.coal; delete (g.to ?? g.from)[g.to ? 'CHN' : 'AUS']; if (g.port) delete g.port.AUS; }, 'build the lanes again after that file');
drifted('another source of the registry', null, (l, f, d) => { d.sources.push({ id: 'other' }); l.wSrc.s = 'other'; }, 'names the statistic of freight/port-split/');
drifted('another year', null, (l) => (l.wSrc.y = 2023), 'names the statistic of freight/port-split/');
drifted('another month read', null, (l) => delete l.wSrc.read, 'names the statistic of freight/port-split/');
drifted('another share of its first port', null, (l) => (l.w = 0.48), 'has the shares of its districts in freight/port-split/');
drifted('another share of its second port', null, (l) => (l.opts[0].w = 0.3), '(0.4700, 0.3500), not 0.47, 0.3');
drifted('one port where two districts are needed', null, (l) => { delete l.opts; }, 'has the shares of its districts');
drifted('a customs port that is another port of the atlas in another lane', 'usa-discharge.json', (l, f, d) => {
  const g = f.groups.coal;
  g.from.MNG = g.from.AUS;
  g.port.MNG = g.port.AUS;
  d.lane.lanes.push({ ...l, id: 'coal:MNG-USA', o: 'MNG', discharge: ['AAAAA'], opts: [{ ...l.opts[0], discharge: 'BBBBB' }] });
}, 'ends at AAAAA for the customs port 1101, which is BBBBB in another lane');
test('two districts that end at one port of the atlas give it both shares', () => {
  assert.deepEqual(measuredErrors((d) => { arriving(0.4, [0.3])(d); const l = d.lane.lanes[0]; delete l.opts; l.w = 0.7; }), []);
});
rejects('a measured lane without the United States at either end', (d) => { measured(0.8)(d); d.lane.lanes[0].o = 'AUS'; }, 'has the United States at one end');
rejects('a measured lane that does not name its statistic', (d) => { measured(0.8)(d); delete d.lane.lanes[0].wSrc; }, 'names the statistic');
rejects('a measured lane whose statistic is not in the registry', (d) => { measured(0.8)(d); d.lane.lanes[0].wSrc.s = 'nowhere'; }, 'names the statistic');
rejects('a share on a lane that is not measured', (d) => (d.lane.lanes[0].w = 0.7), 'go with portBasis "measured"');
rejects('a portRule that is not true', (d) => (d.lane.lanes[0].portRule = false), 'portRule');
test('a portRule on an open lane is valid', () => {
  const { errors } = run((d) => (d.lane.lanes[0].portRule = true));
  assert.deepEqual(errors, []);
});
rejects('a duplicate lane id', (d) => d.lane.lanes.push({ ...d.lane.lanes[0] }), 'appears twice');
rejects('a row with a country code the atlas does not know', (d) => (d.pairs.rows[1][0] = 'ZZZ'), 'country code "ZZZ"');
rejects('a port in a country the atlas does not know', (d) => (d.pairs.ports[0][2] = 'ZZZ'), 'country "ZZZ"');
test('a place that has no country page is a known code', () => {
  const { errors } = run((d) => (d.pairs.rows[1][0] = 'GIB'));
  assert.deepEqual(errors, []);
});
// ---- the parts of a pair of the United States by coast: [share, passages it has to cross, passages it may cross]
const byCoast = (parts, key = 'USA-CHN') => (d) => {
  d.countries.push({ c: 'USA' });
  d.pairs.rows.push(['USA', 'CHN', 0, 0, 0, 1, 100, 0, 2, 0, 0]);
  d.pairs.coasts = { [key]: parts };
};
test('the parts of a pair of the United States by coast pass', () => {
  assert.deepEqual(run(byCoast([[0.6, 2, 0], [0.3999, 0, 0]])).errors, []);
  assert.deepEqual(run(byCoast([[1, 0, 2]])).errors, []);
});
rejects('parts by coast of a pair with no row', byCoast([[1, 2, 0]], 'USA-AUS'), 'coasts "USA-AUS" is not a pair of the United States that has a row');
rejects('parts by coast of a pair without the United States', byCoast([[1, 2, 0]], 'AUS-CHN'), 'is not a pair of the United States that has a row');
rejects('parts by coast that do not add up', byCoast([[0.6, 2, 0], [0.3, 0, 0]]), 'has shares that do not add up to 1');
rejects('a part by coast with no share', byCoast([[1, 2, 0], [0, 0, 0]]), 'is not a list of [share above 0 and up to 1');
rejects('a part by coast with a passage outside the gate list', byCoast([[1, 8, 0]]), 'is not a list of [share above 0 and up to 1');
rejects('a part by coast that both has to cross a passage and may cross it', byCoast([[1, 2, 3]]), 'has a part that has to cross a passage and may cross it');
rejects('coasts that is a list', (d) => { byCoast([[1, 2, 0]])(d); d.pairs.coasts = []; }, 'coasts is not an object');
// ---- the same parts on the page of the lane: those that the passages count
const laneByCoast = (mutate) => (d) => {
  byCoast([[0.6, 2, 0], [0.4, 0, 0]])(d);
  d.pairs.rows[2][10] = 4 | 64;
  d.pairs.rows[2][2] = 1000;
  d.pairs.seaborne = 2200;
  d.pairs.customs = { load: { s: 'census', y: 2024, read: '2026-12' } };
  d.sources = [{ id: 'baci' }, { id: 'wikipedia' }, { id: 'atlas' }, { id: 'census', name: 'Census' }];
  d.split = standsOn([0.6], false, 400);
  d.lane.ports.USKAL = { id: 'USKAL', name: 'K', c: 'USA', at: [2, 2], zone: null, s: 'wikipedia', url: 'https://example.org' };
  d.lane.lanes.push({
    id: 'coal:USA-CHN', k: 'thermal-coal', p: 'coal', o: 'USA', d: 'CHN', set: 'main', load: ['USKAL'], discharge: ['BBBBB'], portBasis: 'measured', w: 0.6, wSrc: { s: 'census', y: 2024, read: '2026-12' },
    vclass: ['panamax'], distanceNm: 100, days: 5, via: ['panama'], coasts: [{ c: 'atlantic', w: 0.6, via: ['panama'], alt: [] }, { c: 'pacific', w: 0.4, via: [], alt: [] }],
    flow: { v: 1, u: 'Mt', y: 2024, s: 'baci' }, share: 0.1, hist: [1, 1], g: [],
  });
  mutate?.(d.lane.lanes[1], d);
};
test('a lane with the parts of its pair passes', () => {
  assert.deepEqual(run(laneByCoast()).errors, []);
});
rejects('a lane whose parts are not those of its pair', laneByCoast((l) => (l.coasts[0].w = 0.7)), 'coal:USA-CHN: coasts is not the parts of its pair in the pairs table');
rejects('a lane whose part may cross what its pair has to cross', laneByCoast((l) => Object.assign(l.coasts[0], { via: [], alt: ['panama'] })), 'coasts is not the parts of its pair in the pairs table');
rejects('a lane without the parts of its pair', laneByCoast((l) => delete l.coasts), 'the pairs table counts it by coast, and the lane has no coasts');
rejects('a lane with parts that its pair does not have', laneByCoast((l, d) => delete d.pairs.coasts), 'coasts is not the parts of its pair in the pairs table');
rejects('a part of a lane on a coast that does not exist', laneByCoast((l) => (l.coasts[0].c = 'gulf')), 'coasts is not one {c: atlantic');
rejects('a lane whose trade lands three times', laneByCoast((l) => (l.coasts = [{ ...l.coasts[0] }, { ...l.coasts[1], w: 0.3 }, { ...l.coasts[1], w: 0.1 }])), 'coasts is not one {c: atlantic');
rejects('a lane whose coasts are not those of the customs districts', laneByCoast((l, d) => { l.coasts[0].w = 0.7; l.coasts[1].w = 0.3; d.pairs.coasts['USA-CHN'].forEach((p, i) => (p[0] = [0.7, 0.3][i])); }), 'coal:USA-CHN: a measured lane has the share of the Pacific side in');
rejects('a part of a lane through a passage that does not exist', laneByCoast((l) => (l.coasts[1].alt = ['nowhere'])), 'coasts names "nowhere", which is not a chokepoint');
rejects('a part that has to cross a passage and is marked as one that may', laneByCoast((l) => (l.coasts[0].partnerCoast = true)), 'partnerCoast is true only on a part that may cross');
rejects('a measured lane whose pair does not say that its port is that of its districts', laneByCoast((l, d) => { d.pairs.rows[2][10] = 4; delete d.pairs.customs; }), 'bit 6 of f disagrees with the measured main lanes of lanes/coal.json: USA-CHN');
rejects('a pair that says it of a main lane that is not measured', laneByCoast((l) => { l.portBasis = 'open'; delete l.w; delete l.wSrc; delete l.coasts; }), 'bit 6 of f disagrees with the measured main lanes of lanes/coal.json: USA-CHN');
// ---- a trade with no lane whose port of the United States is that of its customs districts (bit 6 of f, and customs)
const districtTrade = (mutate) => (d) => {
  d.countries.push({ c: 'USA' });
  d.sources = [{ id: 'baci' }, { id: 'wikipedia' }, { id: 'atlas' }, { id: 'census', name: 'Census' }];
  d.pairs.rows.push(['AUS', 'USA', 0, 0, 0, 1, 100, 0, 2, 0, 64]);
  d.pairs.customs = { discharge: { s: 'census', y: 2024, read: '2026-12' } };
  d.arrivals = standsOn([0.6], true);
  mutate?.(d, d.arrivals.groups.coal, d.pairs.rows[2]);
};
const withoutRows = (g, c) => { for (const k of ['from', 'pacific', 'port']) delete g[k][c]; };
test('a trade into the United States with no lane, at the port of its customs districts, passes', () => {
  assert.deepEqual(run(districtTrade()).errors, []);
  assert.deepEqual(run(districtTrade((d, g, row) => { row[10] = 0; delete d.pairs.customs; withoutRows(g, 'AUS'); })).errors, [], 'and so does one without records, at the usual port');
  // two sellers that share a customs port end at one port of the atlas
  assert.deepEqual(run(districtTrade((d, g) => { d.pairs.rows.push(['MNG', 'USA', 0, 0, 0, 1, 100, 0, 2, 0, 64]); for (const k of ['from', 'pacific', 'port']) g[k].MNG = g[k].AUS; })).errors, []);
});
rejects('a trade that has records and does not say that its port is that of its districts', districtTrade((d, g, row) => { row[10] = 0; delete d.pairs.customs; }), 'AUS-USA: bit 6 of f says that its port of the United States is not that of its customs districts, and freight/port-split/usa-discharge.json has rows for this trade');
rejects('a trade that says so and has no record', districtTrade((d, g) => withoutRows(g, 'AUS')), 'AUS-USA: bit 6 of f says that its port of the United States is that of its customs districts, and freight/port-split/usa-discharge.json has no rows for this trade');
rejects('a trade that says so and whose seller has no arrival by ship', districtTrade((d, g) => { g.from.AUS = []; delete g.pacific.AUS; delete g.port.AUS; }), 'has no rows for this trade');
rejects('a trade that says so with no split file', districtTrade((d) => delete d.arrivals), 'has no rows for this trade');
rejects('a trade without the United States that says so', districtTrade((d) => (d.pairs.rows[0][10] = 4 | 64)), 'row 0 (AUS-CHN): bit 6 of f (the port of the customs districts of the trade) goes with a trade of the United States that has its two ports');
rejects('an overland trade that says so', districtTrade((d) => d.pairs.rows.push(['USA', 'MNG', 1, 3, -1, -1, 0, -1, 0, 0, 64])), 'goes with a trade of the United States that has its two ports');
rejects('rows of districts with no statistic named', districtTrade((d) => delete d.pairs.customs), 'customs names the statistic of no side, and the rows with bit 6 of f are of discharge');
rejects('a statistic named for a side that has no such row', districtTrade((d) => (d.pairs.customs.load = d.pairs.customs.discharge)), 'customs names the statistic of discharge, load, and the rows with bit 6 of f are of discharge');
rejects('customs that is a list', districtTrade((d) => (d.pairs.customs = [])), 'customs is not an object');
rejects('a statistic that is not in the registry', districtTrade((d) => (d.pairs.customs.discharge.s = 'nowhere')), 'customs.discharge is not a source of sources.json');
rejects('a statistic with no year', districtTrade((d) => delete d.pairs.customs.discharge.y), 'customs.discharge is not a source of sources.json');
for (const [name, change] of [['another year', { y: 2023 }], ['another month', { read: '2026-11' }], ['another source', { s: 'baci' }]])
  rejects(`the statistic of the pairs table is that of the split file: ${name}`, districtTrade((d) => Object.assign(d.pairs.customs.discharge, change)), 'customs.discharge names the statistic of freight/port-split/usa-discharge.json (census, 2024, read 2026-12)');
rejects('two trades of one customs port that end at two ports of the atlas', districtTrade((d, g) => {
  d.pairs.rows.push(['MNG', 'USA', 0, 0, 0, 0, 100, 0, 2, 0, 64]);
  for (const k of ['from', 'pacific', 'port']) g[k].MNG = g[k].AUS;
}), 'MNG-USA: ends at AAAAA for the customs port 1101, which is BBBBB in another trade');
rejects('two trades of one cargo at a customs port where another cargo has its own terminal', districtTrade((d, g) => {
  d.pairs.rows.push(['MNG', 'USA', 0, 0, 0, 0, 100, 0, 2, 0, 64]);
  g.port.AUS['11'][0] = '1102';
  d.arrivals.ports['1102'] = 'Port with a terminal';
  delete d.arrivals.ports['1101'];
  for (const k of ['from', 'pacific', 'port']) g[k].MNG = g[k].AUS;
}), 'MNG-USA: ends at AAAAA for the customs port 1102, which is BBBBB in another trade');
test('a customs port is one port of the atlas for every cargo, a terminal that takes one cargo alone apart', () => {
  for (const [customs, group] of Object.entries(ONE_CARGO_POINTS)) {
    assert.notEqual(customsPoint(customs, group), customsPoint(customs, 'steel'), customs);
    assert.equal(customsPoint(customs, 'steel'), customsPoint(customs, 'aluminium'), customs);
  }
  assert.equal(customsPoint('1101', 'crude-oil'), customsPoint('1101', 'steel'));
  assert.equal(customsPoint(undefined, 'steel'), undefined, 'a trade with no customs port of its district is refused elsewhere');
});
rejects('a trade that ends elsewhere than the measured lane of the same customs port', (d) => {
  arriving(0.6)(d); // the lane AUS-USA, at BBBBB
  d.countries.push({ c: 'USA' });
  for (const k of ['from', 'pacific', 'port']) d.arrivals.groups.coal[k].MNG = d.arrivals.groups.coal[k].AUS;
  d.pairs.rows.push(['MNG', 'USA', 0, 0, 0, 0, 100, 0, 2, 0, 64]);
  d.pairs.customs = { discharge: { s: 'census', y: 2024, read: '2026-12' } };
}, 'MNG-USA: ends at AAAAA for the customs port 1101, which is BBBBB in another trade');
// a lane into the United States kept for its history ends at the usual port, and the pair of the latest year, a fraction of that trade, at the port of its districts
const pastLane = (mutate) => districtTrade((d, g) => {
  d.pairs.coasts = { 'AUS-USA': [[0.6, 2, 0], [0.4, 0, 0]] };
  g.from.AUS = [['11', 600], ['*', 400]];
  g.pacific.AUS = 400;
  const l = { ...d.lane.lanes[0], id: 'coal:AUS-USA', d: 'USA', set: 'history', discharge: ['AAAAA'] };
  d.lane.lanes.push(l);
  mutate?.(l);
});
test('a lane kept for its history has no parts by coast, though the pair of the latest year has', () => {
  assert.deepEqual(run(pastLane()).errors, []);
});
rejects('a lane of today has the parts of its pair', pastLane((l) => (l.set = 'main')), 'coal:AUS-USA: the pairs table counts it by coast, and the lane has no coasts');
// ---- the voyage drawn, where another port of the trade changes its passages
const drawnLane = (mutate) => laneByCoast((l, d) => { l.via = []; l.viaAlt = [['panama']]; l.drawn = { via: ['panama'], viaAlt: [] }; mutate?.(l, d); });
test('a lane whose voyage drawn crosses a passage that another port avoids passes', () => {
  assert.deepEqual(run(drawnLane()).errors, []);
});
rejects('a voyage drawn that is not two lists', drawnLane((l) => (l.drawn = ['panama'])), 'drawn is not {via: [passages], viaAlt: [lists of passages]}');
rejects('a voyage drawn through a passage that does not exist', drawnLane((l) => (l.drawn.via = ['panama', 'nowhere'])), 'drawn names "nowhere", which is not a chokepoint');
rejects('a voyage drawn through a passage that no part of the trade crosses', drawnLane((l) => (l.drawn.via = ['panama', 'suez'])), 'drawn crosses suez, which no part of the trade crosses');
rejects('a voyage drawn that leaves out what every port crosses', drawnLane((l) => { l.via = ['panama']; l.viaAlt = []; l.drawn = { via: [], viaAlt: [] }; }), 'every port of the lane crosses panama, and the voyage drawn does not');
rejects('a voyage drawn that says what the lane says', drawnLane((l) => (l.drawn = { via: [], viaAlt: [['panama']] })), 'drawn repeats the passages of the lane');
const drawnThrough = (via, mutate) => (d) => { d.lane.lanes[0].drawn = { via, viaAlt: [] }; Object.assign(d.lane.lanes[0].opts[0], { via: ['malacca'], viaAlt: [['panama']] }); mutate?.(d.lane.lanes[0]); };
rejects('a passage of the lane that no voyage of its page crosses', drawnThrough(['malacca', 'suez'], (l) => delete l.opts[0].viaAlt), 'neither the voyage drawn nor one to another port (opts) crosses panama, which the lane says it may');
rejects('the voyage to another port through a passage that does not exist', drawnThrough(['malacca', 'suez'], (l) => (l.opts[0].viaAlt = [['panama', 'nowhere']])), 'opts[].viaAlt names "nowhere", which is not a chokepoint');
rejects('the passages of the voyage to another port as one list', drawnThrough(['malacca', 'suez'], (l) => (l.opts[0].viaAlt = ['panama'])), 'opts[].viaAlt is not lists of passages');
rejects('the lists of another port on a lane with no voyage of its own', (d) => { d.lane.lanes[0].opts[0].viaAlt = [['panama']]; }, 'opts[].viaAlt goes with a lane that has drawn');
test('a lane with no coasts whose voyage drawn crosses a passage that another of its ports avoids passes', () => {
  assert.deepEqual(run(drawnThrough(['malacca', 'suez'])).errors, []);
});
test('a lane with no coasts whose voyage drawn avoids a passage that another of its ports crosses passes', () => {
  // fertilisers from Tuapse to Constanta stay in the Black Sea: the Danish Straits, on the way of the voyage from Ust-Luga, are not said of the one drawn
  assert.deepEqual(run(drawnThrough(['malacca'], (l) => { l.via = ['malacca']; l.viaAlt = [['panama']]; })).errors, []);
});
rejects('a voyage drawn on a lane with no coasts and no other port', drawnThrough(['malacca', 'suez'], (l) => delete l.opts), 'drawn goes with a lane that has coasts, or another port (opts) that does not cross the passages');
rejects('a voyage drawn whose passages every other port crosses', drawnThrough(['malacca', 'suez'], (l) => (l.opts[0] = { ...l.opts[0], via: ['malacca', 'suez'], viaAlt: undefined })), 'drawn goes with a lane that has coasts, or another port (opts) that does not cross the passages');
rejects('a voyage drawn through a passage that no port of the lane crosses', drawnThrough(['malacca', 'suez'], (l) => (l.viaAlt = [['panama']])), 'drawn crosses suez, which no port of the lane crosses');
rejects('parts on a lane whose customs districts are not known', laneByCoast((l) => { l.portBasis = 'single'; delete l.w; delete l.wSrc; }), 'coasts goes with a lane whose customs districts are known');
rejects('bit 2 set for a pair that has no main lane', (d) => (d.pairs.rows[1][10] = 4), 'bit 2 of f disagrees');
rejects('bit 2 unset for a pair that has a main lane', (d) => (d.pairs.rows[0][10] = 0), 'bit 2 of f disagrees');
rejects('a history lane does not count as a main lane', (d) => (d.lane.lanes[0].set = 'history'), 'bit 2 of f disagrees');
rejects('seaborne that is not the sum of the sea rows', (d) => (d.pairs.seaborne = 1300), 'add up to 1200 kt');
test('seaborne within 0.1% of the sum passes', () => {
  const { errors } = run((d) => (d.pairs.seaborne = 1201));
  assert.deepEqual(errors, []);
});
rejects('a note for a pair that has no row', (d) => (d.pairs.notes = { 'AUS-JPN': 'x' }), 'note "AUS-JPN"');
rejects('a port basis index out of range', (d) => ((d.pairs.bases = ['page names the cargo']), (d.pairs.ports[0][4] = 3)), 'basis index 3');
rejects('a pairs basis outside the vocabulary of ports.py', (d) => (d.pairs.bases = ['nearest port']), 'bases names "nearest port"');
rejects('a lane port basis outside the vocabulary of ports.py', (d) => (d.lane.ports.AAAAA.basis = 'guess'), 'basis "guess"');
test('a lane port basis from ports.py passes', () => {
  const { errors } = run((d) => (d.lane.ports.AAAAA.basis = 'general port of the country'));
  assert.deepEqual(errors, []);
});
test('notes and a port basis that are well formed pass', () => {
  const { errors } = run((d) => ((d.pairs.bases = ['general port of the country']), (d.pairs.ports[0][4] = 0), (d.pairs.notes = { 'AUS-CHN': 'Atlas estimate: x' })));
  assert.deepEqual(errors, []);
});
// ---- the river leg of a port up a river (package FNCE) and the basis "page names the plant, not the cargo"
const RIVER = { river: 'Seine', mouth: 'Honfleur', km: 120, nm: 65, s: 'wikipedia', url: 'https://fr.wikipedia.org/wiki/Port_de_Rouen', n: 'Rouen is up the Seine: the distance includes about 65 nm of the Seine, and the line is drawn as one straight segment.' };
test('a lane port with its river leg and a pairs file with its rivers pass', () => {
  const { errors } = run((d) => ((d.lane.ports.AAAAA.river = RIVER), (d.pairs.rivers = { AAAAA: RIVER })));
  assert.deepEqual(errors, []);
});
rejects('a river leg without its length in nm', (d) => (d.lane.ports.AAAAA.river = { ...RIVER, nm: 0 }), 'river needs river, mouth, km, nm');
rejects('a river leg whose note does not say the line is straight', (d) => (d.lane.ports.AAAAA.river = { ...RIVER, n: 'about 65 nm of the Seine' }), 'drawn straight');
rejects('a river leg of a pairs file for a port that is not in it', (d) => (d.pairs.rivers = { ZZZZZ: RIVER }), 'rivers.ZZZZZ: not a port of the file');
test('the basis "page names the plant, not the cargo" is one of the port bases', () => {
  const { errors } = run((d) => ((d.pairs.bases = ['page names the plant, not the cargo']), (d.pairs.ports[0][4] = 0), (d.lane.ports.AAAAA.basis = 'page names the plant, not the cargo')));
  assert.deepEqual(errors, []);
});
rejects('a second transit port without a source', (d) => ((d.lane.lanes[0].transit = { port: 'AAAAA', c: 'AUS', s: 'wikipedia' }), (d.lane.lanes[0].transit2 = { port: 'BBBBB', c: 'CHN' })), 'second transit port has no source');
rejects('a lane file without its pairs file', (d) => (d.pairsFile = 'other'), 'no pairs file');

test('a valid events and alerts layer passes', () => {
  const { errors, status } = run(withAlerts);
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
test('an alert that points to a list of events passes', () => {
  const { errors, status } = run((d) => {
    withAlerts(d);
    d.events.push({ ...d.events[0], id: 'ev2' });
    d.alerts[0].events = ['ev1', 'ev2'];
  });
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
const bad = (mut) => (d) => {
  withAlerts(d);
  mut(d);
};
rejects('an event that names a commodity the atlas does not have', bad((d) => (d.events[0].commodities = ['unobtainium'])), '"unobtainium"');
rejects('an event that names an unknown country', bad((d) => (d.events[0].countries = ['ZZZ'])), '"ZZZ"');
rejects('an event that names an unknown asset', bad((d) => (d.events[0].assets = ['nowhere-port'])), '"nowhere-port"');
rejects('an event whose commodities are not a list', bad((d) => (d.events[0].commodities = 'lng')), 'not a list of ids');
rejects('an event with a date that is not a date', bad((d) => (d.events[0].date = 'March 2026')), 'is not YYYY-MM');
rejects('two events with one id', bad((d) => d.events.push({ ...d.events[0] })), 'appears twice');
rejects('an alert with a check date that is not a date', bad((d) => (d.alerts[0].checked = 'yesterday')), '"checked"');
rejects('an alert that still carries the old "reviewed" date', bad((d) => (d.alerts[0].reviewed = '2026-11-23')), '"reviewed"');
rejects('an alert that adds a country the atlas does not have', bad((d) => (d.alerts[0].override = { addCountries: ['ZZZ'], reason: 'r' })), '"ZZZ"');
rejects('an event that reads a price series of another commodity', bad((d) => (d.events[0].series = { lng: 'coal-m' })), 'is not a price series of "lng"');
rejects('an event that reads a price series that does not exist', bad((d) => (d.events[0].series = { lng: 'nope-m' })), 'is not a price series of "lng"');
rejects('an event with a check date that is not a date', bad((d) => (d.events[0].checked = 'today')), '"checked"');
rejects('an event whose other sources are not links', bad((d) => (d.events[0].also = [{ label: 'x', url: 'ftp://x' }])), '"also"');
rejects('an alert that points to no event', bad((d) => (d.alerts[0].event = 'ev9')), 'event "ev9"');
rejects('an alert whose list of events names an event that does not exist', bad((d) => (d.alerts[0].events = ['ev1', 'ev9'])), 'events names "ev9"');
rejects('an alert whose list of events does not start with its main event', bad((d) => (d.alerts[0].events = ['ev9', 'ev1'])), '"event" must be the first');
rejects('an alert whose list of events names one event twice', bad((d) => (d.alerts[0].events = ['ev1', 'ev1'])), 'lists an event twice');
rejects('an alert with a severity outside the list', bad((d) => (d.alerts[0].severity = 'critical')), 'severity "critical"');
rejects('an alert without a PortWatch figure', bad((d) => (d.alerts[0].measures = [])), 'no PortWatch figure');
rejects('an alert figure without a date', bad((d) => delete d.alerts[0].measures[0].to), 'no date of last observation');
rejects('an alert figure that does not credit PortWatch', bad((d) => (d.alerts[0].measures[0].s = 'atlas')), 'must credit portwatch');
// the count of a passage that many ships cross with AIS off goes with its sentence, and an oil flow is two of the passage's own published flows
const AIS = { text: 'Many ships are not counted.', why: 'The page says so.', src: [{ s: 'baci', url: 'https://example.org/ais', label: 'A page', read: '2026-12' }] };
const flowRow = (v, y) => ({ v, u: 'mb/d', y, s: 'baci' });
const withFlow = (d) => {
  const suez = d.chokepoints.find((c) => c.id === 'suez');
  suez.ais = structuredClone(AIS);
  suez.shares = [{ k: 'petroleum-liquids', f: flowRow(9.1, '3Q26') }, { k: 'petroleum-liquids', f: flowRow(21.6, '4Q25') }];
  Object.assign(d.alerts[0].measures[0], { ais: AIS.text, flow: { k: 'petroleum-liquids', now: flowRow(9.1, '3Q26'), ref: flowRow(21.6, '4Q25') } });
};
test('an alert figure with the oil flow of its passage and the sentence on ships with AIS off passes', () => {
  const r = run((d) => {
    withAlerts(d);
    withFlow(d);
  });
  assert.deepEqual(r.errors, []);
});
const badFlow = (f) => bad((d) => { withFlow(d); f(d, d.chokepoints.find((c) => c.id === 'suez')); });
rejects('an oil flow typed on the alert that the passage does not publish', badFlow((d) => (d.alerts[0].measures[0].flow.now.v = 9.2)), 'the oil flow of suez');
rejects('an oil flow with no period to compare with', badFlow((d) => delete d.alerts[0].measures[0].flow.ref), 'the oil flow of suez');
rejects('a count without the sentence of its passage on ships with AIS off', badFlow((d) => delete d.alerts[0].measures[0].ais), 'what the count misses');
rejects('a count with a sentence its passage does not have', badFlow((d, suez) => delete suez.ais), 'what the count misses');
rejects('a passage whose sentence on AIS rests on no page', badFlow((d, suez) => (suez.ais.src = [])), 'no page it rests on');
rejects('a passage whose sentence on AIS has no reason', badFlow((d, suez) => delete suez.ais.why), 'two sentences');
rejects('an alert on a derived commodity that does not exist', bad((d) => (d.alerts[0].commodities = ['lng', 'x-ore'])), '"x-ore"');
rejects('an alert override without a reason', bad((d) => (d.alerts[0].override = { commodities: ['lng'] })), 'override needs a reason');
rejects('an alert on a passage that does not exist', bad((d) => (d.alerts[0].chokepoints = ['atlantis'])), '"atlantis"');

// ---- generated corridor routes (routes.json) against the pairs table of base(): the pair AUS-CHN, 100 nm, panamax, ports A and B
const route = (extra = {}) => ({
  id: 'gen-coal-z-z', name: 'Coal: Z to Z', benchmark: false, generated: true, vclass: 'panamax', cargoes: ['thermal-coal'], s: 'atlas',
  notes: 'Atlas corridor, generated from customs pairs: 1 pair', corridor: [{ k: 'thermal-coal', g: 'coal', o: ['AUS'], d: ['CHN'] }],
  from: { region: 'Z', ports: ['A'] }, to: { region: 'Z', ports: ['B'] }, distanceNm: 100, via: ['malacca'], viaAlt: [['suez', 'panama']], ...extra,
});
const withRoutes = (mutate) => (d) => {
  d.routes = [route()];
  mutate?.(d);
};
test('a valid generated route passes', () => {
  const { errors, status } = run(withRoutes());
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
rejects('a generated route with a river leg that has no port', withRoutes((d) => (d.routes[0].rivers = [RIVER])), 'rivers entry');
test('a generated route with its river leg passes', () => {
  const { errors } = run(withRoutes((d) => (d.routes[0].rivers = [{ ...RIVER, port: 'Rouen' }])));
  assert.deepEqual(errors, []);
});
rejects('a generated route that is a benchmark', withRoutes((d) => (d.routes[0].benchmark = true)), 'never a benchmark');
rejects('a generated route with another source', withRoutes((d) => (d.routes[0].s = 'baci')), 'source id "atlas"');
rejects('a generated route without the note', withRoutes((d) => (d.routes[0].notes = 'x')), 'generated from customs pairs');
rejects('a generated route whose id is not gen-', withRoutes((d) => (d.routes[0].id = 'coal-z')), 'starts with "gen-"');
rejects('a hand-written route with a gen- id', withRoutes((d) => d.routes.push({ id: 'gen-x', benchmark: false, via: [] })), 'is for a generated route');
rejects("a generated route with a distance that is not its pair's", withRoutes((d) => (d.routes[0].distanceNm = 90)), 'largest pair');
rejects("a generated route with a class that is not its pair's", withRoutes((d) => (d.routes[0].vclass = 'vlcc')), 'vessel class vlcc');
rejects('a generated route with other ports', withRoutes((d) => (d.routes[0].to.ports = ['C'])), 'ports are not those');
// an end of its largest pair that no page names a port for (block 7) has no port on the route either
const routeFromUnknown = (ports) => withRoutes((d) => {
  const row = d.pairs.rows.find((r) => r[d.pairs.cols.indexOf('o')] === 'AUS' && r[d.pairs.cols.indexOf('d')] === 'CHN');
  d.pairs.bases = ['page names the cargo', 'port not known'];
  d.pairs.ports[row[d.pairs.cols.indexOf('load')]] = ['?AAAAA', 'Port not known', 'AUS', null, 1, null];
  d.routes[0].from.ports = ports;
});
test('a generated route from an end whose port is not known gives no port there', () => {
  const { errors, status } = run(routeFromUnknown([]));
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
rejects('a generated route that prints "Port not known" as the name of a port', routeFromUnknown(['Port not known']), 'ports are not those');
rejects('a corridor entry without a customs group', withRoutes((d) => delete d.routes[0].corridor[0].g), 'names its customs group');
rejects('a corridor entry with neither g nor gs', withRoutes((d) => d.routes.push({ id: 'hand', benchmark: false, s: 'atlas', via: [], corridor: [{ k: 'copper', o: ['AUS'], d: ['CHN'] }] })), 'neither a customs group');
test('a hand-written corridor entry with gs passes', () => {
  const { errors } = run(withRoutes((d) => d.routes.push({ id: 'hand', benchmark: false, s: 'atlas', via: [], corridor: [{ k: 'copper', gs: ['copper-ore'], o: ['AUS'], d: ['CHN'] }] })));
  assert.deepEqual(errors, []);
});
rejects("a generated route whose passages are not its pair's", withRoutes((d) => (d.routes[0].via = ['malacca', 'suez'])), 'every port option');
rejects("a generated route whose alternatives are not its pair's", withRoutes((d) => (d.routes[0].viaAlt = [])), 'may cross');
rejects('a pair in two generated corridors', withRoutes((d) => d.routes.push(route({ id: 'gen-coal-y-y' }))), 'is in the corridor of');
rejects('two routes with one id', withRoutes((d) => d.routes.push(route())), 'appears twice');
// ---- the closing line of a route page: a year or a date for every route without a definition, a share or a history
const bare = (extra) => (d) => {
  d.routes = [route(), { id: 'hand', benchmark: false, via: [], s: 'atlas', ...extra }];
};
test('a hand-written route of the atlas with no share and no history passes: its line carries the routing edition', () => {
  const { errors, status } = run(bare({}));
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
test('a news-sourced route with the ISO date of its page passes', () => {
  const { errors } = run(bare({ s: 'simandou-news', pageDate: '2026-01-17' }));
  assert.deepEqual(errors, []);
});
test('a news-sourced route with a corridor share needs no date', () => {
  const { errors } = run(bare({ s: 'simandou-news', shareCommodity: { v: 1, u: '%', y: 2024, s: 'atlas' } }));
  assert.deepEqual(errors, []);
});
rejects('a route with no definition, share or history and no source id', bare({ s: undefined }), 'has no source id');
rejects('a news-sourced route with no share, no history and no page date', bare({ s: 'simandou-news' }), 'has no pageDate');
rejects('a route whose page date is not an ISO day', bare({ s: 'simandou-news', pageDate: '17 Jan 2026' }), 'is not an ISO date');
rejects('a route whose page date does not exist', bare({ s: 'simandou-news', pageDate: '2026-02-31' }), 'is not an ISO date');
rejects('a route whose page date is in month 13', bare({ s: 'simandou-news', pageDate: '2026-13-01' }), 'pageDate "2026-13-01" is not an ISO date');
rejects('a route that carries the date of its notes in a field "date"', bare({ s: 'simandou-news', pageDate: '2025-12-03', date: '2026-01-17' }), 'the date of the page its source names is "pageDate"');

// ---- the month the pages of the ports were read, in the header of every lane file
test('a lane file with its month of reading passes', () => {
  const { errors } = run();
  assert.deepEqual(errors, []);
});
rejects('a lane file without the month of reading', (d) => delete d.lane.portsRead, 'portsRead "undefined" is not a month');
rejects('a lane file whose month of reading is a year', (d) => (d.lane.portsRead = '2026'), 'portsRead "2026" is not a month');
rejects('a lane file whose month of reading is a day', (d) => (d.lane.portsRead = '2026-11-22'), 'is not a month');
rejects('a lane file whose month of reading is month 13', (d) => (d.lane.portsRead = '2026-13'), 'is not a month');
rejects('a lane file whose month of reading is month 0', (d) => (d.lane.portsRead = '2026-00'), 'is not a month');

rejects('a route that names a passage that does not exist', withRoutes((d) => (d.routes[0].via = ['atlantis'])), '"atlantis"');
rejects('a route whose shareOn is not a generated route', withRoutes((d) => d.routes.push({ id: 'hand', benchmark: false, s: 'atlas', via: [], shareNa: 'x', shareOn: 'hand' })), 'shareOn "hand"');
test('a route whose shareOn is a generated route passes', () => {
  const { errors } = run(withRoutes((d) => d.routes.push({ id: 'hand', benchmark: false, s: 'atlas', via: [], shareNa: 'x', shareOn: 'gen-coal-z-z' })));
  assert.deepEqual(errors, []);
});
// ---- a benchmark's definition
const bench = (dx = {}, extra = {}) => ({
  id: 'TD1X', benchmark: true, via: [], ...extra,
  definition: { code: 'TD1X', cargo: '70,000 t (cargo not named in the definition)', state: 'active', stateNote: 'listed', stateUrl: 'https://x.org/a', doc: 'Guide (December 2025)', url: 'https://x.org/b', read: 'November 2026', y: 2025, ...dx },
});
test('a benchmark whose unnamed cargo is read in cargoNote passes', () => {
  const { errors } = run(withRoutes((d) => d.routes.push(bench({}, { cargoNote: "crude oil is the atlas's reading" }))));
  assert.deepEqual(errors, []);
});
rejects('a benchmark whose unnamed cargo has no reading in cargoNote', withRoutes((d) => d.routes.push(bench())), 'cargoNote does not give');
rejects('a definition without the year of its document', withRoutes((d) => d.routes.push(bench({ y: undefined }, { cargoNote: "atlas's reading" }))), 'no year of its document');
// an index whose note rests on a page of its own (`noteSrc`): the note names it, and the page has a source id, an address and the month it was read
const noted = (mutate) => withRoutes((d) => {
  d.sources = [{ id: 'baltic' }, { id: 'trade-press' }];
  const x = { id: 'AVG', name: 'An average', w: 100, members: [{ r: 'TD1X', w: 100, in: true }], covered: 100, url: 'https://x.org/c', doc: 'Circular', note: 'According to A Broker, it ends in 2027.', noteSrc: { s: 'trade-press', name: 'A Broker', url: 'https://x.org/d', read: '2026-12' } };
  mutate?.(x);
  d.routes.push(bench({ cargo: '70,000 t of coal', index: [x] }));
});
test('an index whose note names the page it rests on passes', () => {
  const { errors } = run(noted());
  assert.deepEqual(errors, []);
});
rejects('a page of the note that the note does not name', noted((x) => (x.note = 'It ends in 2027.')), 'a page for a note that does not name it');
rejects('a page of the note with no note', noted((x) => delete x.note), 'a page for a note that does not name it');
rejects('a page of the note whose source is not in sources.json', noted((x) => (x.noteSrc.s = 'nobody')), 'noteSrc.s "nobody"');
rejects('a page of the note with no address', noted((x) => delete x.noteSrc.url), 'noteSrc needs the address of its page');
rejects('a page of the note with no month read', noted((x) => (x.noteSrc.read = '2026')), 'noteSrc needs the address of its page');
// ---- the standard vessels of the classes (the voyage calculator reads them)
const STD = () => ({ speed: { laden: 14, ballast: 14 }, cons: { laden: 52, ballast: 44 }, n: 'x', s: 'baltic', y: 2026 });
const SIZE = () => ({ s: 'baltic', y: 2026, typicalS: 'baltic', typicalY: 2026 });
const SPEED = () => ({ v: 12, u: 'kn', y: 2026, s: 'atlas', n: 'x' });
const withClasses = (mutate) => (d) => {
  d.sources = [{ id: 'baltic' }, { id: 'atlas' }];
  d.classes = [{ id: 'big', size: SIZE(), speed: SPEED(), std: STD() }, { id: 'bigger', size: SIZE(), speed: SPEED(), bench: { id: 'big', n: 'Benchmarks: the big routes' } }, { id: 'odd', size: SIZE(), speed: SPEED(), std: { dwt: 400000, s: 'atlas', y: 2026, n: 'x' } }];
  mutate?.(d);
};
test('vessel classes with a standard vessel, a bench and a std of dimensions only pass', () => {
  const { errors, status } = run(withClasses());
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
rejects('a standard vessel with a missing ballast speed', withClasses((d) => delete d.classes[0].std.speed.ballast), 'class big: std.speed needs a laden and a ballast figure');
rejects('a standard vessel with a zero fuel figure', withClasses((d) => (d.classes[0].std.cons.laden = 0)), 'class big: std.cons needs');
rejects('a standard vessel with a fuel figure that is not a number', withClasses((d) => (d.classes[0].std.cons.ballast = '44')), 'class big: std.cons needs');
rejects('a standard vessel with speed and no fuel', withClasses((d) => delete d.classes[0].std.cons), 'std gives speed but no fuel');
rejects('a standard vessel with fuel and no speed', withClasses((d) => delete d.classes[0].std.speed), 'std gives fuel but no speed');
rejects('a standard vessel whose source is not in sources.json', withClasses((d) => (d.classes[0].std.s = 'nobody')), 'std.s "nobody"');
rejects('a standard vessel with a year that is not an integer', withClasses((d) => (d.classes[0].std.y = '2026')), 'class big: std y "2026" is not a year');
// ---- the other speeds of a page that gives several
const MORE = () => [{ speed: { laden: 12, ballast: 13 }, cons: { laden: 40, ballast: 35 } }, { speed: { laden: 11, ballast: 12 }, cons: { laden: 30, ballast: 25 } }];
test('a standard vessel with other speeds, each slower than the one before it and burning less, passes', () => {
  const { errors, status } = run(withClasses((d) => (d.classes[0].std.more = MORE())));
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
const withMore = (mutate) => withClasses((d) => {
  d.classes[0].std.more = MORE();
  mutate(d.classes[0].std);
});
rejects('a list of other speeds that is empty', withMore((s) => (s.more = [])), 'class big: std.more is not a list of speeds');
rejects('other speeds that are not a list', withMore((s) => (s.more = { ...MORE()[0] })), 'class big: std.more is not a list of speeds');
rejects('another speed with the fuel of one leg missing', withMore((s) => delete s.more[1].cons.ballast), 'class big: std.more[1] needs a speed and a fuel figure for both legs');
rejects('another speed with a zero', withMore((s) => (s.more[0].speed.laden = 0)), 'class big: std.more[0] needs a speed and a fuel figure for both legs');
rejects('the same speed twice', withMore((s) => (s.more[1] = structuredClone(s.more[0]))), 'class big: std.more[1] is not slower than the speed before it');
rejects('speeds out of order', withMore((s) => s.more.reverse()), 'class big: std.more[1] is not slower than the speed before it');
rejects('a slower speed that burns more', withMore((s) => (s.more[1].cons.laden = 60)), 'class big: std.more[1] is not slower than the speed before it, with less fuel (laden)');
rejects('other speeds of a vessel whose own speed is missing', withMore((s) => { delete s.speed; delete s.cons; }), 'class big: std.more needs the speed and the fuel of std first');
// ---- the page of the other speeds, when it is another one than that of the record
const MORE_SRC = () => ({ s: 'baltic', url: 'https://example.org/ship/', read: '2026-12' });
test('other speeds with a page of their own pass', () => {
  const { errors, status } = run(withClasses((d) => Object.assign(d.classes[0].std, { more: MORE(), moreSrc: MORE_SRC() })));
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
const withMoreSrc = (mutate) => withMore((s) => { s.moreSrc = MORE_SRC(); mutate(s); });
rejects('a page of the other speeds with no other speed', withMoreSrc((s) => delete s.more), 'class big: std.moreSrc without std.more');
rejects('a page of the other speeds whose source is not in sources.json', withMoreSrc((s) => (s.moreSrc.s = 'nobody')), 'class big: std.moreSrc.s "nobody"');
rejects('a page of the other speeds with no address', withMoreSrc((s) => delete s.moreSrc.url), 'class big: std.moreSrc needs the address of its page');
rejects('a page of the other speeds with no month read', withMoreSrc((s) => (s.moreSrc.read = '2026')), 'class big: std.moreSrc needs the address of its page');
rejects('a bench that names a class that does not exist', withClasses((d) => (d.classes[1].bench.id = 'nowhere')), 'bench names "nowhere"');
rejects('a bench that names a class with no standard vessel', withClasses((d) => (d.classes[1].bench.id = 'odd')), 'bench names odd');
rejects('a bench whose class lost the legs of its standard vessel', withClasses((d) => delete d.classes[0].std.cons.laden), 'bench names big');
// ---- the year of a figure of a class, or the month its page was read (a page with no date): exactly one of the two
const toRead = (o, y, r) => { delete o[y]; o[r] = '2026-11'; };
test('a size band, a typical size and a std of dimensions only that carry the month read in place of a year pass', () => {
  const { errors, status } = run(withClasses((d) => {
    toRead(d.classes[0].size, 'y', 'read');
    toRead(d.classes[1].size, 'typicalY', 'typicalRead');
    toRead(d.classes[2].std, 'y', 'read');
  }));
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
rejects('a size band with a year and a month read', withClasses((d) => (d.classes[0].size.read = '2026-11')), 'class big: size has both y and read');
rejects('a size band with neither', withClasses((d) => delete d.classes[0].size.y), 'class big: size has neither y nor read');
rejects('a size band whose year is a string', withClasses((d) => (d.classes[0].size.y = '2026')), 'class big: size y "2026" is not a year');
rejects('a size band whose month read is a year', withClasses((d) => toRead(d.classes[0].size, 'y', 'read') || (d.classes[0].size.read = '2026')), 'class big: size read "2026" is not a month');
rejects('a size band whose month read is month 13', withClasses((d) => toRead(d.classes[0].size, 'y', 'read') || (d.classes[0].size.read = '2026-13')), 'is not a month');
rejects('a typical size with a year and a month read', withClasses((d) => (d.classes[0].size.typicalRead = '2026-11')), 'class big: typical size has both typicalY and typicalRead');
rejects('a typical size with neither', withClasses((d) => delete d.classes[1].size.typicalY), 'class bigger: typical size has neither typicalY nor typicalRead');
rejects('a std of dimensions only with a year and a month read', withClasses((d) => (d.classes[2].std.read = '2026-11')), 'class odd: std has both y and read');
rejects('a std of dimensions only with neither', withClasses((d) => delete d.classes[2].std.y), 'class odd: std has neither y nor read');
rejects('a standard vessel with speed and fuel that has a month read as well as its year', withClasses((d) => (d.classes[0].std.read = '2026-11')), 'class big: std has both y and read');
rejects('a standard vessel with speed and fuel that has neither a year nor a month read', withClasses((d) => delete d.classes[0].std.y), 'class big: std has neither y nor read');
test('a standard vessel with speed and fuel whose page carries no date has the month read in place of its year', () => {
  const { errors, status } = run(withClasses((d) => toRead(d.classes[0].std, 'y', 'read')));
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
rejects('a class with no size', withClasses((d) => delete d.classes[0].size), 'class big: has no size');
// the class page prints the speed tile with no fallback: every class has its record
rejects('a class with no speed record', withClasses((d) => delete d.classes[1].speed), 'class bigger: has no speed record');
rejects('a class whose speed record is null', withClasses((d) => (d.classes[0].speed = null)), 'class big: has no speed record');
rejects('a class whose speed is zero', withClasses((d) => (d.classes[0].speed.v = 0)), 'class big: speed needs a value above 0 and a year');
rejects('a class whose speed has no year', withClasses((d) => delete d.classes[2].speed.y), 'class odd: speed needs a value above 0 and a year');
rejects('a class whose speed year is a string', withClasses((d) => (d.classes[0].speed.y = '2026')), 'class big: speed needs a value above 0 and a year');
// ---- the pages of the statements of the constraints and canals blocks of a class
const wiki = (over = {}) => ({ s: 'baltic', url: 'https://en.wikipedia.org/wiki/Capesize', label: 'Wikipedia, Capesize', read: '2026-11', ...over });
const rules = (over = {}) => ({ s: 'atlas', url: 'https://example.org/METHODOLOGY.md', label: 'Atlas rules', y: 2026, ...over });
const withStatements = (mutate) => withClasses((d) => {
  const c = d.classes[0];
  c.constraints = ['Only the largest deep-water terminals can take them'];
  c.constraintsSrc = [wiki()];
  c.canals = { suez: 'Transits laden within the canal limits: a draft of 20.1 m', panama: 'Transits laden' };
  c.canalsSrc = { suez: [rules(), wiki({ label: 'Wikipedia, Suezmax' })], panama: [rules()] };
  d.classes.push({ id: 'free', size: SIZE(), speed: SPEED(), constraints: [], canals: { suez: 'No restriction applied by the Atlas rules (no sourced limit read)', panama: 'No restriction applied by the Atlas rules' } });
  mutate?.(d);
});
test('statements with their pages, a canal with no restriction and no pages, and a block with no statement pass', () => {
  const { errors, status } = run(withStatements());
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
rejects('constraints with no constraintsSrc', withStatements((d) => delete d.classes[0].constraintsSrc), 'has constraints and no constraintsSrc');
rejects('constraints with an empty constraintsSrc', withStatements((d) => (d.classes[0].constraintsSrc = [])), 'has constraints and no constraintsSrc');
rejects('constraintsSrc with no constraint', withStatements((d) => (d.classes[3].constraintsSrc = [wiki()])), 'class free: has constraintsSrc and no constraint');
rejects('a canal limit with no canalsSrc for it', withStatements((d) => delete d.classes[0].canalsSrc.suez), 'canals.suez is a limit or a rule and has no canalsSrc.suez');
rejects('a canal statement with no canalsSrc at all', withStatements((d) => delete d.classes[0].canalsSrc), 'canals.panama is a limit or a rule');
rejects('a canal with no restriction that has pages', withStatements((d) => (d.classes[3].canalsSrc = { suez: [rules()] })), 'class free: canals.suez says no restriction is applied and has canalsSrc.suez');
rejects('a canal that is neither a statement nor a string', withStatements((d) => (d.classes[0].canals.panama = '')), 'canals.panama is missing');
rejects('a page of an unknown canal', withStatements((d) => (d.classes[0].canalsSrc.suez2 = [wiki()])), 'canalsSrc.suez2 is not a canal');
rejects('a page whose source is not in sources.json', withStatements((d) => (d.classes[0].constraintsSrc[0].s = 'nobody')), 'constraints page 1 source id "nobody"');
rejects('a page with no address', withStatements((d) => delete d.classes[0].constraintsSrc[0].url), 'constraints page 1 address');
rejects('a page with an address that is not https', withStatements((d) => (d.classes[0].canalsSrc.panama[0].url = 'http://example.org')), 'canals.panama page 1 address');
rejects('a page with no date', withStatements((d) => delete d.classes[0].constraintsSrc[0].read), 'constraints page 1 has none of y, published, updated and read');
rejects('a page with a date field doubled', withStatements((d) => (d.classes[0].constraintsSrc[0].y = 2026)), 'has y and read');
rejects('a page whose month read is month 13', withStatements((d) => (d.classes[0].constraintsSrc[0].read = '2026-13')), 'is not a month');
rejects('a page whose published day does not exist', withStatements((d) => { const p = d.classes[0].canalsSrc.suez[1]; delete p.read; p.published = '2014-02-31'; }), 'is not an ISO date');
test('a page with a published day passes', () => {
  const { errors } = run(withStatements((d) => { const p = d.classes[0].canalsSrc.suez[1]; delete p.read; p.published = '2014-09-17'; }));
  assert.deepEqual(errors, []);
});
rejects('a page of the atlas that is not labelled Atlas rules', withStatements((d) => (d.classes[0].canalsSrc.panama[0].label = 'The atlas')), 'is labelled "The atlas", not "Atlas rules"');
rejects('a canal statement with a figure that only the Atlas rules stand for', withStatements((d) => (d.classes[0].canalsSrc.suez = [rules()])), 'canals.suez has a figure and no page that holds it');
rejects('constraints with a figure that only the Atlas rules stand for', withStatements((d) => { d.classes[0].constraints = ['A beam of 50 m']; d.classes[0].constraintsSrc = [rules()]; }), 'constraints has a figure and no page that holds it');

// ---- the digest of the freight market page: its shape only, never stricter than the builder (a rule here discards the whole weekly update)
// the example is the builder's own file (a digest of the real weekly files): its passages are not those of chokepoints.json of base(),
// so the digest is checked on its own
const publishedDigest = path.join(path.dirname(script), '../../data/freight/market-now.json');
const market = () => JSON.parse(fs.readFileSync(publishedDigest, 'utf8'));
const marketRow = (id, rank) => ({ ...market().types.tanker[0], id, rankMt: rank });
const withMarket = (mutate) => (d) => {
  d.sources = [{ id: 'portwatch' }, { id: 'atlas' }];
  d.market = market();
  mutate?.(d.market, d);
};
test('a valid digest passes, whatever the chokepoint file holds', () => {
  const { errors, status } = run(withMarket());
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
test('a folder with no digest passes: the file is checked only when it exists', () => {
  assert.deepEqual(run().errors, []);
});
test('a tie in the ranking figure is accepted: the figures are rounded to three significant figures', () => {
  const { errors, status } = run(withMarket((m) => {
    m.types.tanker[1].rankMt = m.types.tanker[0].rankMt;
    m.types.tanker[4].rankMt = m.types.tanker[3].rankMt;
  }));
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
test('a digest older than the weekly files is accepted: the weekly job keeps it when the builder refuses the new files', () => {
  const { errors, status } = run(withMarket((m, d) => {
    m.to = '2026-11-15';
    m.yearAgoTo = '2025-11-16';
    d.weekly = { id: 'suez', start: '2018-12-31', y: '2026-11-22', tanker: [], dry: [], vol: { tanker: [], dry: [] } }; // a file that ends a week after the digest, and is not even whole
  }));
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
test('a passage that chokepoints.json does not hold is accepted: the page says so, the week\'s data is not discarded', () => {
  const { errors, status } = run(withMarket((m) => {
    m.types.tanker[0].id = 'renamed-last-month';
  }));
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
test('a passage in both lists, a figure of 0 and a whole-tonne cargo are accepted', () => {
  const { errors } = run(withMarket((m) => {
    m.types.tanker[0].mt = { now: 0, ago: m.types.tanker[0].mt.ago, pct: -100 };
    m.types.tanker[0].now = 0;
    m.types.tanker[0].pct = -100;
    m.types.dry[0].pct = null; // nothing a year earlier: no change
    m.types.dry[0].mt.pct = null;
  }));
  assert.deepEqual(errors, []);
});
const market_rejects = (name, mutate, expected) => rejects(name, withMarket(mutate), expected);
market_rejects('a digest whose source is not in the registry', (m) => (m.s = 'nobody'), 's "nobody" is not a source id');
market_rejects('a date that is not ISO', (m) => (m.to = '22 Nov 2026'), 'to "22 Nov 2026" is not a date');
market_rejects('a date that does not exist', (m) => (m.yearAgoTo = '2025-02-30'), 'yearAgoTo "2025-02-30" is not a date');
market_rejects('a date in month 13', (m) => (m.to = '2026-13-01'), 'to "2026-13-01" is not a date');
market_rejects('two dates 363 days apart', (m) => (m.yearAgoTo = '2025-11-24'), 'are not 364 days apart');
market_rejects('a window of three weeks', (m) => (m.weeks = 3), 'weeks, days and rankWeeks must be 4, 28 and 52');
market_rejects('a window of 27 days', (m) => (m.days = 27), 'weeks, days and rankWeeks must be 4, 28 and 52');
market_rejects('a unit that is not a text', (m) => (m.unit = 28), 'unit must be a text');
market_rejects('an unknown key', (m) => (m.generated = '2026-11-25'), 'exactly the keys');
market_rejects('a missing key', (m) => delete m.mtUnit, 'exactly the keys');
market_rejects('a name in a row (the atlas names are read from chokepoints.json by the page)', (m) => (m.types.dry[0].name = 'Bohai Strait'), 'types.dry[0] must have exactly the keys');
market_rejects('a gas list', (m) => (m.types.gas = []), 'types must have exactly the ship types tanker and dry');
market_rejects('a list of four passages', (m) => m.types.tanker.pop(), 'types.tanker must be a list of 5 rows');
market_rejects('a list of six passages', (m) => m.types.dry.push(marketRow('p10', 1)), 'types.dry must be a list of 5 rows');
market_rejects('a passage twice in a list', (m) => (m.types.tanker[3].id = m.types.tanker[0].id), `passage ${market().types.tanker[0].id} appears twice`);
market_rejects('a row without an id', (m) => (m.types.tanker[2].id = ''), 'types.tanker[2]: no id');
market_rejects('a negative count', (m) => (m.types.tanker[0].now = -1), 'types.tanker[0].now: -1 is not a finite number');
market_rejects('a count that is a text', (m) => (m.types.tanker[0].ago = String(m.types.tanker[0].ago)), `types.tanker[0].ago: "${market().types.tanker[0].ago}"`);
market_rejects('a cargo that is not a number (null: NaN in a JSON file)', (m) => (m.types.dry[1].mt.now = null), 'types.dry[1].mt.now: null');
market_rejects('a negative cargo a year back', (m) => (m.types.dry[1].mt.ago = -0.5), 'types.dry[1].mt.ago: -0.5');
market_rejects('a cargo block with a fourth key', (m) => (m.types.dry[1].mt.avg = 3), 'types.dry[1].mt must have exactly now, ago and pct');
market_rejects('a cargo block without its change', (m) => delete m.types.dry[1].mt.pct, 'types.dry[1].mt must have exactly now, ago and pct');
market_rejects('a row without its change', (m) => delete m.types.tanker[1].pct, 'types.tanker[1] must have exactly the keys');
market_rejects('a change of the transits that is a text', (m) => (m.types.tanker[1].pct = '-9.9'), 'types.tanker[1].pct: "-9.9" is not a finite number or null');
market_rejects('a change of the cargo that is a boolean', (m) => (m.types.dry[2].mt.pct = true), 'types.dry[2].mt.pct: true is not a finite number or null');
market_rejects('a ranking figure that is missing', (m) => (m.types.tanker[4].rankMt = null), 'types.tanker[4].rankMt: null');
market_rejects('a ranking figure that increases down the list', (m) => (m.types.tanker[2].rankMt = m.types.tanker[1].rankMt + 1), `rankMt ${market().types.tanker[1].rankMt + 1} is larger than the one above it`);
market_rejects('a digest that is not an object', (m, d) => (d.market = [1, 2]), 'must be an object with exactly the keys');
test('a digest file that is not JSON is reported', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'freight-validate-'));
  try {
    const d = base();
    write(root, d);
    fs.writeFileSync(path.join(root, 'freight/market-now.json'), '{"s":');
    const errors = [];
    validateFreight(root, errors);
    assert.ok(errors.some((e) => e.includes('freight/market-now.json: unreadable')), JSON.stringify(errors));
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

// ---- the edition of the routing network, written in the registry by the builder
const NET = (o) => ({ id: 'eurostat-searoute', version: '1.6.0', released: '2026-03-15', ...o });
const withNet = (o) => (d) => (d.sources = [{ id: 'atlas' }, NET(o)]);
test('a registry entry of the routing network with a version and an ISO date passes', () => {
  const { errors, status } = run(withNet());
  assert.deepEqual(errors, []);
  assert.equal(status, 0);
});
test('a registry without the entry of the routing network is not an error of this rule', () => {
  const { errors } = run((d) => (d.sources = [{ id: 'atlas' }]));
  assert.deepEqual(errors, []);
});
rejects('a routing network without a version', withNet({ version: '' }), 'eurostat-searoute: version is missing');
rejects('a routing network without the date of its changelog', withNet({ released: undefined }), 'eurostat-searoute: released');
rejects('a routing network whose date is not an ISO date', withNet({ released: '15/03/2026' }), 'is not an ISO date');
rejects('a routing network whose date does not exist', withNet({ released: '2026-02-31' }), 'is not an ISO date');
// a month that does not exist: `new Date` is invalid and `toISOString` throws, so the message must come from the validator and not from a stack trace
rejects('a routing network whose month is 13', withNet({ released: '2026-13-01' }), 'eurostat-searoute: released "2026-13-01" is not an ISO date');
rejects('a routing network whose day is 00', withNet({ released: '2026-03-00' }), 'is not an ISO date');
test('a routing network whose date is month 13 is reported, not thrown, by the function and by the command', () => {
  const { errors, status } = run(withNet({ released: '2026-13-01' }));
  assert.equal(errors.length, 1, JSON.stringify(errors));
  assert.equal(status, 1);
});

// ---- the share rows of a chokepoint: no figure read through a third party, a quarter for the EIA's table
const withShare = (f, k = 'petroleum-liquids') => (d) => (d.chokepoints[0].shares = [{ k, f }]);
const eiaFig = (over = {}) => ({ v: 5.1, u: 'mb/d', y: '2Q26', s: 'eia-steo-security', n: 'EIA, Global Energy Security Data, 16 November 2026, Table 2', ...over });
test('a share row of the EIA table with a quarter and a plain note passes', () => {
  const { errors } = run(withShare(eiaFig()));
  assert.deepEqual(errors, []);
});
test('a share row with no note and a share row whose note says "via" in lower case pass', () => {
  assert.deepEqual(run(withShare(eiaFig({ n: undefined }))).errors, []);
  assert.deepEqual(run(withShare({ v: 1, u: 'mb/d', y: '1H25', s: 'eia-chokepoints', n: 'crude oil via the Cape' })).errors, []);
});
rejects('a share row cited "via" a news site', withShare(eiaFig({ s: 'eia-chokepoints', n: 'EIA via Newswire' })), 'the note names a third party');
rejects('a share row "as reported by" a third party', withShare(eiaFig({ n: 'Pre-war level per EIA STEO, as reported by Newswire' })), 'the note names a third party');
rejects('a row of the EIA table with a year in place of a quarter', withShare(eiaFig({ y: 2026 })), 'has a quarter (2Q26) for its year');
rejects('a row of the EIA table with a half-year', withShare(eiaFig({ y: '1H26' })), 'has a quarter (2Q26) for its year');
rejects('a row of the EIA table with no year', withShare(eiaFig({ y: undefined })), 'has a quarter (2Q26) for its year');

// ---- the pages a sentence of a chokepoint page rests on: a page and a date for the limits and for the alternatives
const eiaPage = (over = {}) => ({ s: 'eia-chokepoints', url: 'https://www.eia.gov/international/analysis/special-topics/World_Oil_Transit_Chokepoints', label: 'EIA, World Oil Transit Chokepoints', updated: '2026-03-03', ...over });
const wikiPage = (over = {}) => ({ s: 'wikipedia-vessel-classes', url: 'https://en.wikipedia.org/wiki/Sunda_Strait', label: 'Wikipedia, Sunda Strait', read: '2026-11', ...over });
const withPages = (limitsSrc, src) => (d) => {
  d.sources = [{ id: 'eia-chokepoints' }, { id: 'wikipedia-vessel-classes' }];
  d.chokepoints[0].limits = 'The strait is 25 m deep.';
  d.chokepoints[0].limitsSrc = limitsSrc;
  d.chokepoints[0].alternatives = [{ label: 'Cape', note: 'EIA: the cape is an alternative.', ...(src ? { src } : {}) }];
};
test('limits with their pages, and an alternative with its pages, pass', () => {
  assert.deepEqual(run(withPages([eiaPage(), wikiPage()], [eiaPage()])).errors, []);
});
test('every kind of date passes: a year, a published day, an updated day, a month read', () => {
  const pages = [eiaPage({ updated: undefined, y: 2014 }), eiaPage({ updated: undefined, published: '2014-09-17' }), eiaPage(), wikiPage()];
  assert.deepEqual(run(withPages(pages, [eiaPage()])).errors, []);
});
test('a passage with no limits needs no pages, and an alternative with no pages passes', () => {
  assert.deepEqual(run((d) => { d.sources = [{ id: 'eia-chokepoints' }]; d.chokepoints[0].alternatives = [{ label: 'Cape', note: 'Atlas wording' }]; }).errors, []);
});
rejects('limits with no limitsSrc', (d) => { withPages([eiaPage()])(d); delete d.chokepoints[0].limitsSrc; }, 'has limits and no limitsSrc');
rejects('limits with an empty limitsSrc', withPages([]), 'has limits and no limitsSrc');
rejects('a limitsSrc with no limits', (d) => { withPages([eiaPage()])(d); delete d.chokepoints[0].limits; }, 'has limitsSrc and no limits');
rejects('the old limitsS left in a passage', (d) => { withPages([eiaPage()])(d); d.chokepoints[0].limitsS = 'wikipedia-vessel-classes'; }, 'still has limitsS');
rejects('a page whose source id is not in the registry', withPages([eiaPage({ s: 'nowhere' })]), 'source id "nowhere" is not in sources.json');
rejects('a page without an address', withPages([eiaPage({ url: undefined })]), 'is not an address starting https://');
rejects('a page whose address is not https', withPages([eiaPage({ url: 'http://www.eia.gov/page' })]), 'is not an address starting https://');
rejects('a page with no date', withPages([eiaPage({ updated: undefined })]), 'none of y, published, updated and read');
rejects('a page with two dates', withPages([wikiPage({ y: 2026 })]), 'has y and read of y, published, updated and read');
rejects('a page whose year is a string', withPages([eiaPage({ updated: undefined, y: '2014' })]), 'y "2014" is not a year');
rejects('a page whose updated day does not exist', withPages([eiaPage({ updated: '2026-02-31' })]), 'updated "2026-02-31" is not an ISO date');
rejects('a page whose published day is written as text', withPages([eiaPage({ updated: undefined, published: '17 September 2014' })]), 'published "17 September 2014" is not an ISO date');
rejects('a page whose month read has a day', withPages([wikiPage({ read: '2026-11-22' })]), 'read "2026-11-22" is not a month');
rejects('a page whose month read is month 13', withPages([wikiPage({ read: '2026-13' })]), 'read "2026-13" is not a month');
// the label names the article: with none, two articles of one publisher print as one page
rejects('a page with no label', withPages([wikiPage({ label: undefined })]), 'has no label');
rejects('a page with a null label', withPages([wikiPage({ label: null })]), 'has no label');
rejects('a page with an empty label', withPages([wikiPage({ label: '' })]), 'label is empty');
rejects('a page whose label is only white space', withPages([wikiPage({ label: '  ' })]), 'label is empty');
rejects('a page of an alternative that has no label', withPages([eiaPage()], [eiaPage({ label: undefined })]), 'alternatives[0].src[0]: has no label');
rejects('a page of a vessel class that has no label', withStatements((d) => { delete d.classes[0].canalsSrc.suez[1].label; }), 'has no label');
const withSummary = (summarySrc) => (d) => { d.sources = [{ id: 'eia-chokepoints' }, { id: 'wikipedia-vessel-classes' }]; d.chokepoints[0].summary = 'It is a strait.'; d.chokepoints[0].summarySrc = summarySrc; };
test('a summary with its pages passes', () => {
  assert.deepEqual(run(withSummary([eiaPage(), wikiPage()])).errors, []);
});
rejects('a page of a summary with no label', withSummary([wikiPage({ label: undefined })]), 'summarySrc[0]: has no label');
rejects('a page of a summary with no date', withSummary([eiaPage({ updated: undefined })]), 'summarySrc[0]');
rejects('a page of a summary whose source id is unknown', withSummary([eiaPage({ s: 'nowhere' })]), 'summarySrc[0]: source id "nowhere"');
rejects('an empty list of pages for a summary', withSummary([]), 'has an empty summarySrc');
test('the real files: every page of the passages and of the vessel classes has a label', () => {
  const read = (f) => JSON.parse(fs.readFileSync(new URL(`../../data/freight/${f}`, import.meta.url), 'utf8'));
  const pages = read('chokepoints.json').flatMap((c) => [...(c.limitsSrc ?? []), ...(c.summarySrc ?? []), ...(c.alternatives ?? []).flatMap((a) => a.src ?? [])]);
  const vessel = read('vessel-classes.json').flatMap((c) => [...(c.constraintsSrc ?? []), ...Object.values(c.canalsSrc ?? {}).flat()]);
  assert.ok(pages.length > 20 && vessel.length > 50, `${pages.length} passage pages and ${vessel.length} vessel pages are read`);
  for (const p of [...pages, ...vessel]) assert.ok(typeof p.label === 'string' && p.label.trim(), `${p.s} ${p.url}`);
});
rejects('a page of an alternative that has no date', withPages([eiaPage()], [eiaPage({ updated: undefined })]), 'alternatives[0].src[0]');
rejects('a page of an alternative whose source id is unknown', withPages([eiaPage()], [eiaPage({ s: 'nowhere' })]), 'alternatives[0].src[0]: source id "nowhere"');
test('a folder with no registry is not checked for source ids', () => {
  const { errors } = run((d) => { withPages([eiaPage({ s: 'nowhere' })])(d); delete d.sources; });
  assert.deepEqual(errors, []);
});

// ---- the split lane files of the chokepoint pages: one for every passage of the catalogue
const withLaneRows = (d) => (d.laneRows = { suez: [['coal', 'AUS', 'CHN', 1.2, 1]] });
test('a split file for every passage, empty where no lane crosses it, passes', () => {
  const { errors } = run(withLaneRows);
  assert.deepEqual(errors, []);
});
rejects('a passage of the catalogue without its split file', (d) => { withLaneRows(d); d.noSplit = ['panama']; }, 'chokepoint-lanes/panama.json: missing');
rejects('a passage with lanes and without its split file', (d) => { withLaneRows(d); d.noSplit = ['suez']; }, 'chokepoint-lanes/suez.json: missing');
rejects('a split file that does not hold the rows of the table', (d) => { withLaneRows(d); d.splitRows = { suez: [] }; }, 'chokepoint-lanes/suez.json: does not hold the rows');
rejects('a split file that holds rows the table does not', (d) => { withLaneRows(d); d.splitRows = { malacca: [['coal', 'AUS', 'CHN', 1.2, 1]] }; }, 'chokepoint-lanes/malacca.json: does not hold the rows');
test('a row that is a part of its pair has the tonnage of the pair after it', () => {
  assert.deepEqual(run((d) => (d.laneRows = { suez: [['coal', 'AUS', 'CHN', 1, 1, 1.2], ['coal', 'AUS', 'CHN', 0.1, 0, 1.2]] })).errors, []);
});
rejects('a part that is not smaller than its pair', (d) => (d.laneRows = { suez: [['coal', 'AUS', 'CHN', 1.2, 1, 1.2]] }), 'is a part of a pair that is not larger than it');
test('a folder with no table of lanes is not checked for split files', () => {
  const { errors } = run();
  assert.deepEqual(errors, []);
});

// ---- the monthly series of the lanes (freight/lanes-monthly), beside a lane file of the same group
const monthly = () => ({
  group: 'coal', label: 'Coal (all types)', u: 'kt', unit: 'Mt', dec: 3, from: '2024-01', base: 2024, to: '2024-05',
  reporters: [
    { r: 'EU27', f: 'M', s: 'eurostat-comext', name: 'European Union (27)', to: '2024-05', codes: ['270111'], upd: '2024-06-14', read: '2024-06-15', cover: { v: 0.2, y: 2024, tot: 1.2 } },
    { r: 'NLD', f: 'M', s: 'eurostat-comext', to: '2024-04', codes: ['270111'], upd: '2024-06-14', read: '2024-06-15' },
  ],
  series: [{ r: 'NLD', f: 'M', p: 'AUS', v: [10.5, null, 12, 11.2] }, { r: 'EU27', f: 'M', p: 'AUS', v: [20, 21.5, 22, 23.1, 24] }],
});
const withMonthly = (mutate, top) => (d) => {
  d.countries.push({ c: 'NLD' });
  d.sources = [{ id: 'eurostat-comext' }];
  const m = monthly();
  mutate?.(m);
  d.monthlyDocs = { coal: m };
  top?.(d);
};
test('the monthly series of a lane file pass, and so does a tree with no monthly folder', () => {
  assert.deepEqual(run(withMonthly()).errors, []);
  assert.deepEqual(run().errors, []);
});
rejects('a monthly file whose unit is not kt', withMonthly((m) => (m.u = 'Mt')), 'u is "Mt", not "kt"');
rejects('a monthly file whose first month is not a month', withMonthly((m) => (m.from = '2024-13')), 'from "2024-13" is not a month');
rejects('a monthly file whose last month is before the first', withMonthly((m) => { m.to = '2023-12'; m.reporters.forEach((r) => (r.to = '2023-12')); }), 'is before from 2024-01');
rejects('a monthly file whose base is not the year of the lane file', withMonthly((m) => (m.base = 2025)), 'base 2025 is not the year of the lane file (2024)');
rejects('a monthly file whose unit is not the lane file\'s', withMonthly((m) => (m.unit = 'kt')), 'unit "kt" is not the unit of the lane file');
rejects('a monthly file for a group without a lane file', withMonthly(null, (d) => { d.monthlyDocs.rice = { ...d.monthlyDocs.coal, group: 'rice' }; }), 'no lane file lanes/rice.json');
rejects('a monthly file named for another group', withMonthly((m) => (m.group = 'rice')), 'group "rice" does not match the file name');
rejects('a reporter with a source id that is not in the registry', withMonthly((m) => (m.reporters[1].s = 'nowhere')), 'source id "nowhere" is not in sources.json');
rejects('a reporter that is no country of the atlas', withMonthly((m) => { m.reporters[1].r = 'XXX'; m.series[0].r = 'XXX'; }), '"XXX" is not a country');
rejects('a partner that is no country of the atlas', withMonthly((m) => (m.series[0].p = 'XXX')), 'p "XXX" is not a country');
rejects('a reporter that reaches later than the file', withMonthly((m) => (m.reporters[1].to = '2024-09')), 'to 2024-09 is after the file\'s 2024-05');
rejects('a file that no reporter reaches', withMonthly((m) => { m.reporters[0].to = '2024-04'; }), 'no reporter reaches the file\'s to 2024-05');
rejects('a negative figure', withMonthly((m) => (m.series[0].v[0] = -1)), 'is not a finite figure that is not negative, or null');
rejects('a figure that is not a number', withMonthly((m) => (m.series[0].v[0] = '10')), 'is not a finite figure');
rejects('a list longer than the months of the file', withMonthly((m) => m.series[0].v.push(1, 2)), '6 values for 5 months');
rejects('a figure with more decimals than the file keeps', withMonthly((m) => (m.series[0].v[0] = 10.5555)), 'has more than the 3 decimals');
rejects('a file that keeps fewer decimals than the tonne', withMonthly((m) => (m.dec = 1)), 'dec 1 is not 3');
rejects('a file that keeps more decimals than the tonne', withMonthly((m) => (m.dec = 4)), 'dec 4 is not 3');
rejects('a file with no decimals told', withMonthly((m) => delete m.dec), 'is not 3');
rejects('a series with fewer than three figures', withMonthly((m) => (m.series[0].v = [10.5, null, null, 11.2].map((v, i) => (i === 3 ? null : v)))), 'fewer than 3 figures');
rejects('a reporter that has no series', withMonthly((m) => m.reporters.push({ r: 'AUS', f: 'M', s: 'eurostat-comext', to: '2024-05', codes: [], upd: '2024-06-14', read: '2024-06-15' })), 'reporters[2] AUS: no series');
rejects('a series whose reporter is not named', withMonthly((m) => m.series.push({ r: 'AUS', f: 'M', p: 'CHN', v: [1, 2, 3] })), 'its reporter is not in reporters');
rejects('thirteen series of the bloc', withMonthly((m) => { for (let i = 0; i < 12; i++) m.series.push({ r: 'EU27', f: 'M', p: 'CHN', v: [1, 2, 3] }); }), '13 series of the bloc: at most 12');
rejects('a series with a flow that is neither an import nor an export', withMonthly((m) => (m.series[0].f = 'Z')), 'f is "Z", not "M" (an import) or "X" (an export)');
rejects('a series whose flow is not its reporter\'s', withMonthly((m) => (m.series[0].f = 'X')), 'f "X" is not the flow of its reporter');
rejects('an index that lists a group the folder does not hold', withMonthly(null, (d) => (d.monthlyIndex = { groups: ['coal', 'rice'], to: '2024-05' })), 'are not the files of the folder');
rejects('an index whose last month is not the latest of the files', withMonthly(null, (d) => (d.monthlyIndex = { groups: ['coal'], to: '2024-04' })), 'is not the latest to of the files');
// x: the declared base-year sum over the raw yearly sum of the pair, only on a series with each month of the base year
const fullYear = (m) => {
  m.from = '2023-10';
  m.to = '2024-12';
  m.reporters.forEach((r) => (r.to = '2024-12'));
  const year = (a) => Array.from({ length: 15 }, (_, i) => a + i / 10);
  m.series = [{ r: 'NLD', f: 'M', p: 'AUS', v: year(10) }, { r: 'EU27', f: 'M', p: 'AUS', v: year(20) }];
};
test('a series with a ratio to the yearly flow passes when it has each month of the base year', () => {
  assert.deepEqual(run(withMonthly((m) => { fullYear(m); m.series[0].x = 0.64; m.series[0].xk = 812.3; })).errors, []);
});
rejects('an x that is not a number', withMonthly((m) => { fullYear(m); m.series[0].x = '0.64'; }), 'is not a finite number above zero');
rejects('an x of zero', withMonthly((m) => { fullYear(m); m.series[0].x = 0; }), 'is not a finite number above zero');
rejects('a negative x', withMonthly((m) => { fullYear(m); m.series[0].x = -1.2; }), 'is not a finite number above zero');
rejects('an x with three decimals', withMonthly((m) => { fullYear(m); m.series[0].x = 0.643; }), 'has more than two decimals');
rejects('an x on a series that lacks a month of the base year', withMonthly((m) => { fullYear(m); m.series[0].v[8] = null; m.series[0].x = 0.64; }), 'x is on a series that has no figure for each month of the base year 2024');
rejects('an x on a series that starts after the base year began', withMonthly((m) => { fullYear(m); m.series[0].v = [null, null, null, null, null].concat(m.series[0].v.slice(5)); m.series[0].x = 1.1; }), 'x is on a series that has no figure for each month of the base year');
rejects('an x on a series that ends before the base year does', withMonthly((m) => { fullYear(m); m.series[0].v = m.series[0].v.slice(0, 14); m.series[0].x = 1.1; }), 'x is on a series that has no figure for each month of the base year');

// xk: the yearly CEPII BACI figure of the pair in kt, which x is the ratio to: the two come together
const withX = (mutate) => withMonthly((m) => { fullYear(m); m.series[0].x = 0.64; m.series[0].xk = 812.3; mutate?.(m); });
rejects('an x with no xk', withMonthly((m) => { fullYear(m); m.series[0].x = 0.64; }), 'x has no xk');
rejects('an xk with no x', withMonthly((m) => { fullYear(m); m.series[0].xk = 812.3; }), 'xk is written only with x');
rejects('an xk that is not a number', withX((m) => (m.series[0].xk = '812.3')), 'xk "812.3" is not a finite number above zero');
rejects('an xk of zero', withX((m) => (m.series[0].xk = 0)), 'xk 0 is not a finite number above zero');
rejects('a negative xk', withX((m) => (m.series[0].xk = -5)), 'xk -5 is not a finite number above zero');
rejects('an xk with two decimals', withX((m) => (m.series[0].xk = 812.35)), 'xk 812.35 has more than one decimal');
test('an xk of one decimal, or of a whole number, passes', () => {
  assert.deepEqual(run(withX((m) => (m.series[0].xk = 812))).errors, []);
  assert.deepEqual(run(withX((m) => (m.series[0].xk = 0.1))).errors, []);
});

// a reporter's `to` is the latest month it reported: a series may end before it and never runs past it
test('a series that ends before its reporter\'s window passes, and a series with no trailing figure is not required', () => {
  assert.deepEqual(run(withMonthly((m) => { m.reporters[0].to = '2024-05'; m.series[1].v = [20, 21.5, 22]; })).errors, []);
  assert.deepEqual(run(withMonthly((m) => { m.reporters[1].to = '2024-05'; })).errors, [], 'a reporter later than the end of its series');
});
rejects('a series longer than its reporter\'s window', withMonthly((m) => { m.reporters[1].to = '2024-03'; }), 'values run past its reporter\'s to 2024-03');
rejects('a series that runs one month past its reporter\'s window', withMonthly((m) => { m.reporters[1].to = '2024-03'; m.series[0].v = [10.5, null, 12, 11.2]; }), '4 values run past its reporter\'s to 2024-03 (3 months from 2024-01)');

// the exports of the United States: a reporter that starts after the file does, a base year the file of December gives, the months not read again yet
const withUnitedStates = (mutate) =>
  withMonthly((m) => {
    m.reporters.push({ r: 'USA', f: 'X', s: 'census-trade-monthly', name: 'United States', from: '2024-03', to: '2024-05', codes: ['1005909901'], upd: '2024-06-14', read: '2024-06-15', cover: { v: 0.3, y: 2024, tot: 1.2 } });
    m.series.push({ r: 'USA', f: 'X', p: 'NLD', v: [null, null, 5, 6.5, 7], b: 60.3 });
    mutate?.(m);
  }, (d) => {
    d.sources.push({ id: 'census-trade-monthly' });
    d.countries.push({ c: 'USA' });
  });
test('an exporter that starts after the file, with the sum of its base year, passes', () => {
  assert.deepEqual(run(withUnitedStates()).errors, []);
  assert.deepEqual(run(withUnitedStates((m) => { m.series[m.series.length - 1].x = 3.2; m.series[m.series.length - 1].xk = 20.1; })).errors, [], 'x on a series whose base year is the sum the file gives');
  assert.deepEqual(run(withUnitedStates((m) => { m.reporters[2].stale = { '2024-04': '2024-07-01' }; })).errors, []);
});
test('a country can be the reporter of its imports and of its exports, each with its series, and not twice of the same', () => {
  const both = (mutate) => withUnitedStates((m) => {
    m.reporters.push({ ...m.reporters[2], f: 'M' });
    m.series.push({ r: 'USA', f: 'M', p: 'AUS', v: [null, null, 1, 2, 3] });
    mutate?.(m);
  });
  assert.deepEqual(run(both()).errors, []);
  assert.ok(run(both((m) => m.reporters.push({ ...m.reporters[3] }))).errors.some((e) => e.includes('named twice')));
  assert.ok(run(both((m) => m.series.pop())).errors.some((e) => e.includes('USA: no series')));
});
// the imports of the United States: the same country as the importer, its series ending where a lane ends
const withUnitedStatesImports = (mutate) =>
  withMonthly((m) => {
    m.reporters.push({ r: 'USA', f: 'M', s: 'census-trade-monthly', name: 'United States', from: '2024-03', to: '2024-05', codes: ['2701120000'], upd: '2024-06-14', read: '2024-06-15', cover: { v: 0.2, y: 2024, tot: 1.2 } });
    m.series.push({ r: 'USA', f: 'M', p: 'AUS', v: [null, null, 5, 6.5, 7], b: 60.3 });
    mutate?.(m);
  }, (d) => {
    d.sources.push({ id: 'census-trade-monthly' });
    d.countries.push({ c: 'USA' });
  });
test('the United States as the importer, with the sum of its base year and its x, passes, and so do its two flows in one file', () => {
  assert.deepEqual(run(withUnitedStatesImports()).errors, []);
  assert.deepEqual(run(withUnitedStatesImports((m) => { m.series[m.series.length - 1].x = 3.2; m.series[m.series.length - 1].xk = 20.1; })).errors, []);
  const both = withUnitedStatesImports((m) => {
    m.reporters.splice(2, 0, { ...m.reporters[2], f: 'X', codes: ['1005909901'] });
    m.series.push({ r: 'USA', f: 'X', p: 'NLD', v: [null, null, 1, 2, 3], b: 4.4 });
  });
  assert.deepEqual(run(both).errors, []);
});
rejects('an importer whose series says an export', withUnitedStatesImports((m) => (m.series[m.series.length - 1].f = 'X')), 'f "X" is not the flow of its reporter');
rejects('a figure of the importer before its first month', withUnitedStatesImports((m) => (m.series[m.series.length - 1].v[0] = 4)), 'a figure before its reporter\'s from 2024-03');
rejects('the United States as its own partner', withUnitedStatesImports((m) => (m.series[m.series.length - 1].p = 'USA')), 'a country is not its own partner');
rejects('the United States read from Eurostat', withUnitedStatesImports((m) => (m.reporters[2].s = 'eurostat-comext')), 'is not the source of this reporter');
rejects('a member state read from the Census Bureau', withUnitedStatesImports((m) => (m.reporters[1].s = 'census-trade-monthly')), 'is not the source of this reporter');
rejects('the importer with no series', withUnitedStatesImports((m) => m.series.pop()), 'USA: no series');
rejects('a reporter whose first month is not after the file\'s', withUnitedStates((m) => (m.reporters[2].from = '2024-01')), 'is not after the file\'s 2024-01');
rejects('a reporter whose first month is not a month', withUnitedStates((m) => (m.reporters[2].from = '2024-3')), 'from "2024-3" is not a month');
rejects('a reporter whose first month is after its last', withUnitedStates((m) => (m.reporters[2].from = '2024-05', m.reporters[2].to = '2024-04')), 'is after its to 2024-04');
rejects('a figure before the first month of its reporter', withUnitedStates((m) => (m.series[m.series.length - 1].v[1] = 4)), 'a figure before its reporter\'s from 2024-03');
rejects('a base year that is not above zero', withUnitedStates((m) => (m.series[m.series.length - 1].b = 0)), 'b 0 is not a finite number above zero');
rejects('a base year with more decimals than the file keeps', withUnitedStates((m) => (m.series[m.series.length - 1].b = 60.3505)), 'b 60.3505 has more than the 3 decimals');
rejects('an x on a series with neither a full base year nor a sum for it', withUnitedStates((m) => (delete m.series[m.series.length - 1].b, m.series[m.series.length - 1].x = 3.2)), 'x is on a series that has no figure for each month of the base year');
rejects('stale months that are not an object', withUnitedStates((m) => (m.reporters[2].stale = ['2024-04'])), 'stale is not a non-empty object of month: date');
rejects('a stale month after the reporter\'s last', withUnitedStates((m) => (m.reporters[2].stale = { '2024-09': '2024-07-01' })), 'stale month "2024-09"');
rejects('a stale date that is not a day', withUnitedStates((m) => (m.reporters[2].stale = { '2024-04': 'July' })), 'stale 2024-04 date "July" is not an ISO date');
rejects('an exporter whose series says an import', withUnitedStates((m) => (m.series[m.series.length - 1].f = 'M')), 'f "M" is not the flow of its reporter');

// the imports of India: UN Comtrade's figures, read by hand (nothing is scheduled), so the reporter says it was read by hand and on which day
const withIndia = (mutate) =>
  withMonthly((m) => {
    m.reporters.push({ r: 'IND', f: 'M', s: 'comtrade-monthly', name: 'India', to: '2024-05', codes: ['270900'], hand: true, upd: '2024-04-30', read: '2024-06-15', cover: { v: 0.1, y: 2024, tot: 1.2 } });
    m.series.push({ r: 'IND', f: 'M', p: 'AUS', v: [4, 5, 5, 6.5, 7] });
    mutate?.(m);
  }, (d) => {
    d.sources.push({ id: 'comtrade-monthly' });
    d.countries.push({ c: 'IND' });
  });
test('India as the importer, read by hand from UN Comtrade, passes', () => {
  assert.deepEqual(run(withIndia()).errors, []);
});
rejects('India read from Eurostat', withIndia((m) => (m.reporters[2].s = 'eurostat-comext')), 'is not the source of this reporter');
rejects('a member state read from UN Comtrade', withIndia((m) => (m.reporters[1].s = 'comtrade-monthly')), 'is not the source of this reporter');
rejects('India that does not say it was read by hand', withIndia((m) => delete m.reporters[2].hand), 'says so with hand true');
rejects('a member state that says it was read by hand', withIndia((m) => (m.reporters[1].hand = true)), 'says so with hand true');
rejects('a reading by hand with no day', withIndia((m) => delete m.reporters[2].read), 'names the day it was read');
rejects('a reading by hand with a day that is not one', withIndia((m) => (m.reporters[2].read = '2024-13-45')), 'names the day it was read');
rejects('India as its own partner', withIndia((m) => (m.series[m.series.length - 1].p = 'IND')), 'a country is not its own partner');
rejects('India with no series', withIndia((m) => m.series.pop()), 'IND: no series');

// e12 and eb: India's shares of estimated net weight, on the series of a reporter read by hand
const indiaShares = (mutate) => withIndia((m) => { Object.assign(m.series[m.series.length - 1], { e12: 0.548, eb: 0.784 }); mutate?.(m); });
test('shares of estimated weight on the series of India pass, each alone or both', () => {
  assert.deepEqual(run(indiaShares()).errors, []);
  assert.deepEqual(run(indiaShares((m) => delete m.series[m.series.length - 1].eb)).errors, []);
  assert.deepEqual(run(indiaShares((m) => Object.assign(m.series[m.series.length - 1], { e12: 0.005, eb: 1 }))).errors, [], 'the two ends of the range');
});
rejects('an e12 that is not a number', indiaShares((m) => (m.series[m.series.length - 1].e12 = '0.5')), 'e12 "0.5" is not a share from 0.005 to 1');
rejects('an e12 under 0.005', indiaShares((m) => (m.series[m.series.length - 1].e12 = 0.004)), 'e12 0.004 is not a share from 0.005 to 1');
rejects('an eb of zero', indiaShares((m) => (m.series[m.series.length - 1].eb = 0)), 'eb 0 is not a share from 0.005 to 1');
rejects('an eb above one', indiaShares((m) => (m.series[m.series.length - 1].eb = 1.001)), 'eb 1.001 is not a share from 0.005 to 1');
rejects('an e12 with four decimals', indiaShares((m) => (m.series[m.series.length - 1].e12 = 0.5481)), 'e12 0.5481 has more than three decimals');
rejects('a negative share', indiaShares((m) => (m.series[m.series.length - 1].eb = -0.2)), 'eb -0.2 is not a share');
rejects('an e12 on a series of a member state', withIndia((m) => (m.series[0].e12 = 0.5)), 'e12 is written only on a series of a reporter read by hand');
rejects('an eb on a series of the United States', withUnitedStates((m) => (m.series[m.series.length - 1].eb = 0.5)), 'eb is written only on a series of a reporter read by hand');

// foreign: the Bureau's exports of goods of foreign origin and its domestic exports of the base year, on the exporter that is the United States
const withForeign = (foreign, mutate) => withUnitedStates((m) => {
  m.reporters[2].foreign = foreign;
  mutate?.(m);
});
test('the totals of foreign and domestic exports pass from the share on, with the decimals of the file', () => {
  assert.deepEqual(run(withForeign({ b: 4330.071, d: 104.062 })).errors, []);
  assert.deepEqual(run(withForeign({ b: 1, d: 99 })).errors, [], 'exactly the share');
  assert.deepEqual(run(withForeign({ b: 7280.783, d: 197008.004 }, (m) => { m.reporters[2].est = true; m.reporters[2].how = 'a factor'; m.series[m.series.length - 1].conv = 'bbl'; })).errors, [], 'a converted volume');
});
rejects('totals under the share of the exports of the base year', withForeign({ b: 0.99, d: 99 }), 'foreign.b 0.99 is under 1 % of the exports of the base year');
rejects('a share counted on the domestic exports alone', withForeign({ b: 1, d: 100 }), 'foreign.b 1 is under 1 % of the exports of the base year (101)');
rejects('totals on the imports of the United States', withUnitedStatesImports((m) => (m.reporters[2].foreign = { b: 5, d: 10 })), 'foreign is written only for the exports of the United States');
rejects('totals on a member state', withUnitedStates((m) => (m.reporters[1].foreign = { b: 5, d: 10 })), 'foreign is written only for the exports of the United States');
rejects('totals on the exports of a reporter of another source', withUnitedStates((m) => (m.reporters[2].s = 'eurostat-comext', m.reporters[2].foreign = { b: 5, d: 10 })), 'foreign is written only for the exports of the United States');
rejects('totals that are not b and d', withForeign({ b: 5 }), 'foreign is {b, d}');
rejects('totals with a third key', withForeign({ b: 5, d: 10, e: 1 }), 'foreign is {b, d}');
rejects('totals that are a number', withForeign(5), 'foreign is {b, d}');
rejects('a foreign total of zero', withForeign({ b: 0, d: 10 }), 'foreign.b 0 is not a finite number above zero');
rejects('a domestic total of zero', withForeign({ b: 5, d: 0 }), 'foreign.d 0 is not a finite number above zero');
rejects('a negative total', withForeign({ b: -5, d: 10 }), 'foreign.b -5 is not a finite number above zero');
rejects('a total that is not a number', withForeign({ b: '5', d: 10 }), 'foreign.b "5" is not a finite number above zero');
rejects('a total with more decimals than the file keeps', withForeign({ b: 5.0005, d: 10 }), 'foreign.b 5.0005 has more than the 3 decimals');
test('the share of the validator is the builder\'s', () => {
  const source = fs.readFileSync(path.join(path.dirname(script), '..', '..', 'pipeline', 'freight', 'build_lanes_monthly.py'), 'utf8');
  const m = /^FOREIGN_SHARE\s*=\s*([0-9.]+)\s/m.exec(source);
  assert.ok(m, 'the builder names the share');
  assert.equal(Number(m[1]), FOREIGN_SHARE);
});

// a volume converted to tonnes by the atlas: the reporter says so (est, how) and each of its series says the unit it was converted from (conv)
const estimated = (mutate) => withUnitedStates((m) => {
  m.reporters[2].est = true;
  m.reporters[2].how = 'a factor in words';
  m.series[m.series.length - 1].conv = 'bbl';
  mutate?.(m);
});
test('a reporter that is an estimate, with how and a conv on each of its series, passes, and so does a series in cubic metres', () => {
  assert.deepEqual(run(estimated()).errors, []);
  assert.deepEqual(run(estimated((m) => (m.series[m.series.length - 1].conv = 'm3'))).errors, []);
});
rejects('est that is not true', estimated((m) => (m.reporters[2].est = false)), 'est false is not true');
rejects('an estimate with no way written', estimated((m) => delete m.reporters[2].how), 'says how the volume was converted');
rejects('an estimate with an empty way', estimated((m) => (m.reporters[2].how = '  ')), 'says how the volume was converted');
rejects('how without est', withUnitedStates((m) => (m.reporters[2].how = 'a factor')), 'how is written only with est');
rejects('est on a member state', estimated((m) => (m.reporters[1].est = true, m.reporters[1].how = 'x')), 'est is written only for the exports of the United States');
rejects('est on the imports of the United States', withUnitedStatesImports((m) => (m.reporters[2].est = true, m.reporters[2].how = 'x', m.series[m.series.length - 1].conv = 'bbl')), 'est is written only for the exports of the United States');
rejects('a series of an estimate with no conv', estimated((m) => delete m.series[m.series.length - 1].conv), 'a series of an estimate reporter has no conv');
rejects('a conv that is neither barrels nor cubic metres', estimated((m) => (m.series[m.series.length - 1].conv = 'kg')), 'conv "kg" is not "bbl" or "m3"');
rejects('a conv on a series whose reporter is not an estimate', withUnitedStates((m) => (m.series[m.series.length - 1].conv = 'bbl')), 'conv on a series whose reporter is not an estimate');

test('the index lists the groups in the order of their names, not of their file names: "coal" comes before "coal-x", whose file name sorts first', () => {
  const both = (index) => withMonthly(null, (d) => {
    d.monthlyDocs['coal-x'] = { ...monthly(), group: 'coal-x' };
    d.monthlyIndex = index;
  });
  const order = (r) => r.errors.filter((e) => e.includes('are not the files of the folder'));
  assert.deepEqual(order(run(both({ groups: ['coal', 'coal-x'], to: '2024-05' }))), []);
  assert.equal(order(run(both({ groups: ['coal-x', 'coal'], to: '2024-05' }))).length, 1, 'the other order is not the one the builder writes');
});

test('a tree whose monthly files have no index is refused', () => {
  const { errors } = run(withMonthly(null, (d) => (d.monthlyIndex = false)));
  assert.ok(errors.some((e) => e.includes('lanes-monthly/index.json: unreadable') || e.includes('lanes-monthly/index.json: missing')), JSON.stringify(errors));
});

// ---- the split of the United States' exports by customs district or terminal (freight/port-split/usa-load.json): its shape only
const split = () => ({
  o: 'USA', side: 'load', note: 'A place is the unit of the source\'s file.',
  places: { 20: 'New Orleans, LA', 29: 'Columbia-Snake, OR', 30: 'Seattle, WA' },
  groups: {
    soybeans: {
      kind: 'customs district', basis: 'vessel shipping weight', y: 2024, s: 'atlas', inputs: ['census-exports'], read: '2026-11',
      all: [['20', 30.5], ['29', 7.25], ['*', 8]],
      to: { CHN: [['20', 15], ['29', 7], ['30', 3.5]] },
      pacific: { CHN: 10.5 },
    },
  },
});
const withSplit = (mutate) => (d) => {
  d.sources = [{ id: 'atlas' }, { id: 'census-exports' }, { id: 'eia-coal' }];
  d.split = split();
  mutate?.(d.split);
};
test('a split file of the United States passes, and so does a folder with none', () => {
  assert.deepEqual(run(withSplit()).errors, []);
  assert.deepEqual(run().errors, []);
});
test('a group with no destination of its own (crude oil, all destinations) and a terminal group pass', () => {
  assert.deepEqual(run(withSplit((f) => {
    f.places.sabine = 'Sabine Pass LNG';
    f.groups['crude-oil'] = { ...f.groups.soybeans, basis: 'barrels', to: {}, pacific: {} };
    f.groups.lng = { ...f.groups.soybeans, kind: 'terminal', basis: 'volume', all: [['sabine', 12]], to: { JPN: [['sabine', 5]] }, pacific: { JPN: 0 } };
  })).errors, []);
});
test('rows that tie, and a "*" row larger than every row before it, pass', () => {
  assert.deepEqual(run(withSplit((f) => (f.groups.soybeans.all = [['20', 5], ['29', 5], ['*', 50]]))).errors, []);
});
test('a folder with no registry is not checked for source ids of the split file', () => {
  const { errors } = run((d) => { withSplit((f) => (f.groups.soybeans.inputs = ['nowhere']))(d); delete d.sources; });
  assert.deepEqual(errors, []);
});
const splitRejects = (name, mutate, expected) => rejects(`split file: ${name}`, withSplit(mutate), expected);
splitRejects('another exporter', (f) => (f.o = 'CAN'), 'o is "CAN"');
splitRejects('another side', (f) => (f.side = 'discharge'), 'side is "discharge"');
splitRejects('places that is a list', (f) => (f.places = []), 'places is not an object');
splitRejects('a place with no name', (f) => (f.places['20'] = ''), 'places.20: no display name');
splitRejects('groups that is a list', (f) => (f.groups = []), 'groups is not an object');
splitRejects('a kind outside the list', (f) => (f.groups.soybeans.kind = 'port'), 'kind is "port"');
splitRejects('an empty basis', (f) => (f.groups.soybeans.basis = ' '), 'basis is not a non-empty string');
splitRejects('a year that is a string', (f) => (f.groups.soybeans.y = '2024'), 'y is not an integer');
splitRejects('a source that is not in the registry', (f) => (f.groups.soybeans.s = 'census-exports-district'), 's "census-exports-district" is not a source id');
splitRejects('an input that is not in the registry', (f) => (f.groups.soybeans.inputs = ['nowhere']), 'inputs: "nowhere" is not a source id');
splitRejects('no inputs', (f) => (f.groups.soybeans.inputs = []), 'inputs is not a non-empty list');
splitRejects('a month read that is a day', (f) => (f.groups.soybeans.read = '2026-11-24'), 'read "2026-11-24" is not a month');
splitRejects('a row that is not a pair', (f) => (f.groups.soybeans.all[0] = ['20']), 'all[0]: not [place key, finite number from 0]');
splitRejects('a row with a figure that is a string', (f) => (f.groups.soybeans.all[0] = ['20', '30.5']), 'all[0]: not [place key, finite number from 0]');
splitRejects('a negative figure', (f) => (f.groups.soybeans.all[1] = ['29', -1]), 'all[1]: not [place key, finite number from 0]');
splitRejects('a figure that is not finite', (f) => (f.groups.soybeans.to.CHN[0] = ['20', null]), 'to.CHN[0]: not [place key, finite number from 0]');
splitRejects('rows sorted the wrong way', (f) => (f.groups.soybeans.all = [['29', 7.25], ['20', 30.5], ['*', 8]]), 'all[1]: 30.5 is above the row before it');
splitRejects('the "*" row not last', (f) => (f.groups.soybeans.all = [['20', 30.5], ['*', 8], ['29', 7.25]]), 'the "*" row of the others is not the last');
splitRejects('eight rows', (f) => (f.groups.soybeans.all = Array.from({ length: 8 }, (_, i) => ['20', 8 - i])), 'all: 8 rows, at most 7');
splitRejects('no rows', (f) => (f.groups.soybeans.all = []), 'all: not a non-empty list of rows');
splitRejects('a place key that places does not name', (f) => (f.groups.soybeans.to.CHN[1] = ['99', 7]), 'to.CHN[1]: the place key "99" is not in places');
splitRejects('a destination in lower case', (f) => (f.groups.soybeans.to.chn = f.groups.soybeans.to.CHN), 'the key "chn" is not three capital letters');
splitRejects('a destination of two letters', (f) => (f.groups.soybeans.to.CN = f.groups.soybeans.to.CHN), 'the key "CN" is not three capital letters');
splitRejects('to that is a list', (f) => (f.groups.soybeans.to = []), 'to is not an object');
for (const key of ['usd', 'val', 'cnt', 'container', 'vessel_kg']) {
  splitRejects(`a key "${key}" on a group`, (f) => (f.groups.soybeans[key] = 1), `groups.soybeans.${key}: a key that would carry`);
}
splitRejects('a key "usd" in the file', (f) => (f.usd = 1), 'file.usd: a key that would carry');
test('the split file is not held to a lane: an entry for a destination that no lane has, and a lane with no entry, pass', () => {
  assert.deepEqual(run(withSplit((f) => Object.assign(f.groups.soybeans, { to: { ...f.groups.soybeans.to, ZZZ: [['20', 1]] }, pacific: { CHN: 10.5, ZZZ: 0 } }))).errors, []);
  assert.deepEqual(run(withSplit((f) => Object.assign(f.groups.soybeans, { to: {}, pacific: {} }))).errors, []);
});
test('the Pacific side takes what it has of the districts that are not named', () => {
  const rows = [['20', 15], ['29', 7], ['30', 3.5], ['*', 2]];
  for (const west of [10.5, 11, 12.5]) assert.deepEqual(run(withSplit((f) => { f.groups.soybeans.to.CHN = rows; f.groups.soybeans.pacific.CHN = west; })).errors, []);
});
splitRejects('no Pacific side', (f) => delete f.groups.soybeans.pacific, 'groups.soybeans.pacific is not an object');
splitRejects('a partner without its Pacific side', (f) => delete f.groups.soybeans.pacific.CHN, 'pacific.CHN: undefined, not between 10.500');
splitRejects('a Pacific side under its own districts', (f) => (f.groups.soybeans.pacific.CHN = 7), 'pacific.CHN: 7, not between 10.500');
splitRejects('a Pacific side above its districts and the rest', (f) => (f.groups.soybeans.pacific.CHN = 12), 'pacific.CHN: 12, not between 10.500');
splitRejects('a Pacific side of a partner with no rows', (f) => (f.groups.soybeans.pacific.JPN = 1), 'pacific.JPN: no rows for this partner');
// ---- the split of the United States' imports by customs district of arrival (freight/port-split/usa-discharge.json): its shape
const arrivals = () => ({
  d: 'USA', side: 'discharge', note: 'A place is the unit of the source\'s file.',
  places: { 11: 'Philadelphia, PA', 20: 'New Orleans, LA', 53: 'Houston-Galveston, TX' },
  ports: { 1101: 'Philadelphia, PA', 2002: 'New Orleans, LA', 5301: 'Houston, TX' },
  groups: {
    steel: {
      kind: 'customs district', basis: 'vessel shipping weight', y: 2024, s: 'atlas', inputs: ['census-exports'], read: '2026-12',
      all: [['53', 300], ['11', 200], ['*', 900]],
      from: { DEU: [['11', 190], ['53', 102], ['*', 473]], TUR: [['53', 80], ['20', 20]], MYS: [] },
      pacific: { DEU: 12.5, TUR: 0 },
      port: { DEU: { 11: ['1101', 0.9], 53: ['5301', 1] }, TUR: { 53: ['5301', 0.7] } },
    },
  },
});
const withArrivals = (mutate) => (d) => {
  d.sources = [{ id: 'atlas' }, { id: 'census-exports' }];
  d.arrivals = arrivals();
  mutate?.(d.arrivals);
};
test('a split file of the imports passes: one district with half, two without, and an origin with no arrival by ship', () => {
  assert.deepEqual(run(withArrivals()).errors, []);
  assert.deepEqual(run((d) => { withSplit()(d); d.arrivals = arrivals(); }).errors, [], 'the two files side by side');
});
test('the split file of the imports is not held to a lane either', () => {
  assert.deepEqual(run(withArrivals((f) => { f.groups.steel.from.ZZZ = [['20', 1]]; f.groups.steel.pacific.ZZZ = 0; f.groups.steel.port.ZZZ = { 20: ['2002', 1] }; })).errors, []);
  assert.deepEqual(run(withArrivals((f) => { f.groups.steel.from = {}; f.groups.steel.pacific = {}; f.groups.steel.port = {}; })).errors, []);
});
const arrivalsReject = (name, mutate, expected) => rejects(`split file of the imports: ${name}`, withArrivals(mutate), expected);
arrivalsReject('another importer', (f) => (f.d = 'CAN'), 'usa-discharge.json: d is "CAN"');
arrivalsReject('another side', (f) => (f.side = 'load'), 'side is "load", not "discharge"');
arrivalsReject('no table of the customs ports', (f) => delete f.ports, 'ports is not an object');
arrivalsReject('a customs port with no name', (f) => (f.ports['1101'] = ''), 'ports.1101: no display name');
arrivalsReject('no list of all the sellers', (f) => delete f.groups.steel.all, 'groups.steel.all: not a non-empty list of rows');
arrivalsReject('from that is a list', (f) => (f.groups.steel.from = []), 'from is not an object');
arrivalsReject('an origin in lower case', (f) => (f.groups.steel.from.deu = f.groups.steel.from.DEU), 'the key "deu" is not three capital letters');
arrivalsReject('rows sorted the wrong way', (f) => f.groups.steel.from.TUR.reverse(), 'from.TUR[1]: 80 is above the row before it');
arrivalsReject('a district that places does not name', (f) => (f.groups.steel.from.TUR[1] = ['99', 7]), 'from.TUR[1]: the place key "99" is not in places');
arrivalsReject('port that is missing', (f) => delete f.groups.steel.port, 'port is not an object');
arrivalsReject('no port for an origin with rows', (f) => delete f.groups.steel.port.TUR, 'port.TUR: the districts none, not 53');
arrivalsReject('one port where no district has half', (f) => delete f.groups.steel.port.DEU[53], 'port.DEU: the districts 11, not 11, 53');
arrivalsReject('two ports where a district has half', (f) => (f.groups.steel.port.TUR[20] = ['2002', 1]), 'not 53 (the one with half of the tonnage');
arrivalsReject('a port for an origin with no arrival by ship', (f) => (f.groups.steel.port.MYS = { 20: ['2002', 1] }), 'port.MYS: no rows for this origin');
arrivalsReject('a customs port that ports does not name', (f) => (f.groups.steel.port.TUR[53] = ['5399', 1]), 'port.TUR.53: not [customs port named in ports');
arrivalsReject('a customs port of another district', (f) => (f.groups.steel.port.TUR[53] = ['1101', 0.7]), 'port.TUR.53: the customs port 1101 is not in the district 53');
arrivalsReject('a Pacific side for an origin with no arrival by ship', (f) => (f.groups.steel.pacific.MYS = 0), 'pacific.MYS: no rows for this partner');
arrivalsReject('a share above the whole district', (f) => (f.groups.steel.port.TUR[53] = ['5301', 1.2]), 'port.TUR.53: not [customs port named in ports');
arrivalsReject('a share of nothing', (f) => (f.groups.steel.port.TUR[53] = ['5301', 0]), 'port.TUR.53: not [customs port named in ports');
arrivalsReject('a key that would carry a value', (f) => (f.groups.steel.usd = 1), 'groups.steel.usd: a key that would carry');
arrivalsReject('an input that is not in the registry', (f) => (f.groups.steel.inputs = ['nowhere']), 'inputs: "nowhere" is not a source id');

test('a split file that is not JSON is reported', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'freight-validate-'));
  try {
    write(root, base());
    fs.mkdirSync(path.join(root, 'freight/port-split'), { recursive: true });
    fs.writeFileSync(path.join(root, 'freight/port-split/usa-load.json'), '{');
    const errors = [];
    const warn = console.warn;
    console.warn = () => {};
    try {
      validateFreight(root, errors);
    } finally {
      console.warn = warn;
    }
    assert.ok(errors.some((e) => e.includes('freight/port-split/usa-load.json: unreadable')), JSON.stringify(errors));
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

// ---- the official notices of the passage pages (freight/passage-notices.json): its shape; the order and the hosts are the builder's checks (pipeline/tests/test_passage_notices.py)
const noticePage = (extra = {}) => ({ s: 'pca-stats', url: 'https://pancanal.com/en/some-release/', label: 'Panama Canal Authority, news release', published: '2026-10-21', ...extra });
const withNotices = (mutate) => (d) => {
  d.sources = [{ id: 'pca-stats' }, { id: 'pca-notices' }];
  d.notices = {
    panama: [
      { kind: 'operations', text: 'The Authority announced a draft.', page: noticePage({ published: '2026-12-02' }) },
      { kind: 'link', text: 'The page holds levels and asks for consent.', page: noticePage({ s: 'pca-notices', url: 'https://evtms-rpts.pancanal.com/eng/h2o/index.html', published: undefined, read: '2026-12' }) },
    ],
    suez: [{ kind: 'link', text: 'The page lists circulars.', page: noticePage({ s: 'pca-notices', url: 'https://example.org/circulars/', published: undefined, read: '2026-12' }) }],
  };
  mutate?.(d.notices, d);
};
const noticeRejects = (name, mutate, expected) => rejects(`notices: ${name}`, withNotices(mutate), expected);
test('notices: a valid file passes', () => {
  assert.deepEqual(run(withNotices()).errors, []);
});
test('notices: no file is no error', () => {
  assert.deepEqual(run().errors, []);
});
noticeRejects('a key that is not a passage', (n) => (n.atlantis = n.suez), 'atlantis: not a passage of freight/chokepoints.json');
noticeRejects('an empty list', (n) => (n.suez = []), 'suez: not a non-empty list of notices');
noticeRejects('seven records', (n) => (n.panama = Array.from({ length: 7 }, () => n.panama[0])), 'panama: 7 notices, at most 6');
noticeRejects('an unknown kind', (n) => (n.panama[0].kind = 'rumour'), 'panama[0]: kind "rumour" is not one of statistics, operations, listing, season, link');
noticeRejects('a record with another key', (n) => (n.panama[0].date = '2026-12-02'), 'panama[0]: keys are date,kind,page,text');
noticeRejects('a page with an unknown source id', (n) => (n.panama[0].page.s = 'pca-nonsense'), 'panama[0]: page source id "pca-nonsense" is not in sources.json');
noticeRejects('a page with no date', (n) => delete n.panama[0].page.published, 'panama[0]: page has none of y, published, updated and read');
noticeRejects('a page with two dates', (n) => (n.panama[0].page.read = '2026-12'), 'panama[0]: page has published and read');
noticeRejects('a date that is not a day', (n) => (n.panama[0].page.published = '2026-02-30'), 'published "2026-02-30" is not an ISO date');
noticeRejects('a page with no label', (n) => delete n.panama[0].page.label, 'panama[0]: page has no label');
noticeRejects('a figure in the text of a link', (n) => (n.panama[1].text = 'The page holds 3 tables.'), 'panama[1]: the text of a link holds a digit');
noticeRejects('the word "currently"', (n) => (n.panama[0].text = 'The draft is currently 49 feet.'), 'panama[0]: the text holds "currently"');
noticeRejects('the words "until further notice"', (n) => (n.panama[0].text = 'A draft until further notice.'), 'the text holds "until further notice"');
noticeRejects('the word "latest"', (n) => (n.panama[0].text = 'The latest draft.'), 'the text holds "latest"');
test('notices: a figure in a text that is not a link passes', () => {
  assert.deepEqual(run(withNotices((n) => (n.panama[0].text = 'The draft is 49 feet.'))).errors, []);
});

if (failed) {
  console.error(`\n${failed} test(s) failed`);
  process.exit(1);
}
console.log('\nall validate-freight tests passed');
