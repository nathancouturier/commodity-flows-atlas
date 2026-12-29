/**
 * Tests of the search field's matching (src/lib/searchMatch.ts): `node web/scripts/search-match.test.mjs`.
 * The module has no import, so Node runs the TypeScript file as it is.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { TIE_ORDER, distance, groupKinds, isAsk, matchKind, nearest, norm, prepare, rank, score, sought, tokens, unfinished, withCargoes } from '../src/lib/searchMatch.ts';
import { nameForms } from '../src/lib/companyAssets.ts';

const S = (q, names, codes = [], extra = []) => score(tokens(q), prepare(names, codes, extra));

// normalisation
assert.equal(norm("Côte d'Ivoire"), 'cote d ivoire');
assert.equal(norm('  Tubarao – Qingdao '), 'tubarao qingdao');
assert.equal(norm('TC2_37'), 'tc2 37');
assert.equal(norm('Curaçao'), 'curacao');
for (const t of ['Southeast Asia', 'South-East Asia', 'south east asia']) assert.equal(norm(t), 'south east asia');
assert.equal(norm('Southern Asia'), 'southern asia');

// edit distance: insertion, deletion, replacement, swap
assert.equal(distance('hormuz', 'hormuz'), 0);
assert.equal(distance('hormz', 'hormuz'), 1);
assert.equal(distance('hormoz', 'hormuz'), 1);
assert.equal(distance('hrmuoz', 'hormuz', 2), 2);
assert.equal(distance('abcdef', 'uvwxyz', 2), 3);
assert.equal(distance('singapoer', 'singapore'), 1);

// exact code beats everything, case and accents ignored
const td3c = prepare(['Middle East Gulf – China'], ['TD3C']);
assert.ok(score(tokens('TD3C'), td3c) >= 100);
assert.ok(score(tokens('td3c'), td3c) > score(tokens('middle'), td3c));
assert.ok(S('c5', ['West Australia – Qingdao'], ['C5']) > S('c5', ['Strait of Hormuz'], ['hormuz'], ['c5 something']));

// words may be typed in part, in any order, accents or not
assert.ok(S('hor', ['Strait of Hormuz'], ['hormuz']) > 0);
assert.ok(S('hormuz strait', ['Strait of Hormuz']) > 0);
assert.ok(S('cote', ["Côte d'Ivoire"]) > 0);
assert.ok(S('curacao', ['Curaçao']) > 0);
assert.ok(S('zürich', ['Zurich']) > 0);

// a wrong, missing or swapped letter is tolerated from four letters on
assert.ok(S('hormz', ['Strait of Hormuz']) > 0);
assert.ok(S('hormoz', ['Strait of Hormuz']) > 0);
assert.ok(S('singapor', ['Singapore Strait']) > 0);
assert.ok(S('jurng', ['Jurong']) > 0);
assert.ok(S('braizl', ['Brazil']) > 0);
assert.ok(S('jpn', ['Japan'], ['JPN']) >= 100);
assert.equal(S('jpx', ['Japan'], ['JPN']), 0, 'short words are not fuzzy');
assert.equal(S('xyzzy', ['Strait of Hormuz']), 0);

// a word that is far from every word of the item matches nothing (no fuzzy match through the cap of the prefix test)
assert.equal(S('hormuz', ['Afghanistan'], ['AFG', 'AF'], ['Southern Asia']), 0);
assert.equal(S('abadan', ['Afghanistan'], ['AFG', 'AF'], ['Southern Asia']), 0);

// the secondary text tolerates one wrong letter, not two ("hedland" is not "zealand")
assert.equal(S('hedland', ['Tauranga'], [], ['New Zealand']), 0);
assert.ok(S('zealnd', ['Tauranga'], [], ['New Zealand']) > 0);

// every word has to match; a word may match the secondary text
assert.equal(S('japan crude', ['Japan']), 0);
assert.ok(S('abadan refinery', ['Abadan'], [], ['refinery', 'iran']) > 0);
assert.ok(S('iran', ['Abadan'], [], ['iran']) > 0);

// an exact name or code is ahead of a longer name that merely contains it
assert.ok(S('oman', ['Oman']) > S('oman', ['Gulf of Oman']));
assert.ok(S('india', ['India']) > S('india', ['British Indian Ocean Territory'], [], ['india']));
assert.ok(S('port hedland', ['Port Hedland']) > S('port hedland', ['Port of Hedland Pilot']));
// the name beats the secondary text
assert.ok(S('japan', ['Japan']) > S('japan', ['Strait of Korea'], [], ['japan']));



// the whole word beats the beginning of a longer word, and a word found inside another is not a match under four letters
assert.ok(S('gas', ['Natural gas']) > S('gas', ['Gasoline, New York Harbor, daily spot']));
assert.equal(S('gas', ['Antofagasta']), 0);
assert.equal(S('usa', ['Husab']), 0);
// a word and its plural are the same word, whichever of them is typed and whichever is written; the plural that is being typed begins it; a longer word is not a
// short one with letters added
for (const [one, many] of [['ore', 'ores'], ['mine', 'mines'], ['refinery', 'refineries'], ['country', 'countries'], ['class', 'classes'], ['turkey', 'turkeys']]) {
  assert.ok(rank([many], prepare([`Iron ${one}`])).whole, many);
  if (one.length > 3) assert.ok(rank([one], prepare([`Iron ${many}`])).whole, one);
  for (let n = 1; n < many.length; n++) assert.equal(rank([many.slice(0, n)], prepare([`Iron ${one}`])).tier, 3, many.slice(0, n));
}
assert.equal(S('dri', ['Dry beans']), 0, 'three letters begin no plural');
assert.equal(S('bran', ['Brazil'], ['BRA'], ['bra']), 0);
// a typo-tolerant match is on the lowest tier: below an exact word of the secondary text
const tier = (q, names, codes = [], extra = []) => rank(tokens(q), prepare(names, codes, extra)).tier;
assert.equal(tier('hormoz', ['Strait of Hormuz']), 1);
assert.equal(tier('copper', ['Koper']), 0, 'a typo keeps the first letter');
assert.equal(tier('copper', ['Amamapare'], [], ['Copper concentrate']), 2);
assert.equal(tier('copper', ['Copper']), 4);
assert.equal(tier('canal', ['Rapeseed & canola']), 1);
assert.equal(tier('cobalt', ['Thermal coal']), 0, '"coal" is not a typo of "cobalt"');
assert.equal(tier('panama canal', ['Panama Canal']), 4);
assert.equal(tier('hormuz', ['Strait of Hormuz'], ['hormuz']), 4);
assert.equal(tier('td3c', ['Middle East Gulf \u2013 China'], ['TD3C']), 4);

// ---- ranking on the atlas's own names: the queries of the review, with the catalogues of data/
// The Searchables are made as src/lib/search.ts makes them (names, codes, secondary text), from the published files.
const DATA = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../data');
const json = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));
const countries = json('countries/index.json');
const cname = (iso) => countries.find((c) => c.c === iso)?.name ?? iso;
const commodities = json('commodities/index.json');
const items = [];
const add = (kind, id, label, d, order = label) => items.push({ kind, key: `${kind}:${id}`, label, d, order });
for (const c of commodities) add('commodity', c.id, c.name, prepare([c.name], [c.id], [c.family, 'commodity']), c.rank);
const ALIAS = { USA: ['us', 'usa', 'america', 'united states of america'], GBR: ['uk', 'britain', 'great britain', 'england'], IRN: ['persia'] };
for (const c of countries) add('country', c.c, c.name, prepare([c.name, ...(ALIAS[c.c] ?? [])], [c.c, c.a2 ?? ''], [c.region ?? '', 'country']));
for (const r of json('freight/routes.json')) {
  const code = r.benchmark ? r.id.split('_')[0] : '';
  add('route', r.id, r.name, prepare([r.name], code ? [r.id, code] : [], [r.from.region, r.to.region, ...r.from.ports, ...r.to.ports, 'freight route']));
}
for (const c of json('freight/chokepoints.json')) add('chokepoint', c.id, c.name, prepare([c.name], [c.id], [c.kind, 'chokepoint']));
for (const v of json('freight/vessel-classes.json')) add('vessel', v.id, v.name, prepare([v.name], [v.id], [v.segment, 'vessel class', 'ship']));
// the names the routes and the trade engine use for a port asset (`aka` of the ports index), as search.ts reads them
const akaOf = new Map();
for (const p of json('freight/ports.json').ports) if (p.asset) akaOf.set(p.asset, [...(akaOf.get(p.asset) ?? []), ...(p.aka ?? [p.name])]);
for (const f of fs.readdirSync(path.join(DATA, 'infrastructure')).filter((x) => x.endsWith('.geojson'))) {
  for (const ft of json(`infrastructure/${f}`).features) {
    const p = ft.properties;
    if (p?.name) add('infra', `${p.id}:${p.type}`, p.name, prepare([p.name, ...(akaOf.get(`${p.type}:${p.id}`) ?? [])], [p.id], [p.operator ?? '', cname(p.c), p.type ?? '', ...(p.cs ?? []).map(cname)]));
  }
}
// one item per company of the two lists, with its commodities or shipping segments
const cos = new Map();
for (const [k, groups] of Object.entries(json('commodities/companies.json'))) for (const list of Object.values(groups)) for (const c of list) cos.set(c.name, [...(cos.get(c.name) ?? []), kname0(k)]);
for (const [seg, list] of Object.entries(json('freight/shipping-companies.json'))) for (const c of list) cos.set(c.name, [...(cos.get(c.name) ?? []), seg, 'shipping']);
function kname0(k) { return commodities.find((c) => c.id === k)?.name ?? k; }
for (const [name, extra] of cos) add('company', name, name, prepare([name, ...nameForms(name)], [], [...extra, 'company']));
for (const p of json('freight/ports.json').ports) add('port', p.id, p.name, withCargoes(prepare([p.name], [p.id], [cname(p.c), ...p.g, 'port']), p.g.map((g) => [g])));
const kname = (k) => commodities.find((c) => c.id === k)?.name ?? k;
for (const e of json('freight/events.json')) add('event', e.id, e.title, prepare([e.title], [e.id], [e.id, e.kind, 'event', ...(e.countries ?? []).map(cname), ...(e.commodities ?? []).map(kname)]));
for (const m of json('prices/index.json')) if (!m.hidden && !m.realOf) add('price', m.id, m.name, prepare([m.name], [m.id], [m.unit, 'price']));

const top = (q, n = 1) => groupKinds(tokens(q), items, 5).slice(0, n).map((g) => `${g.kind}:${g.items[0].label}`);
const groups = (q) => groupKinds(tokens(q), items, 5);
// the order of the kinds for equal tiers is written once
assert.deepEqual([...TIE_ORDER].slice(0, 2), ['commodity', 'country']);
const first = { oil: 'commodity:Crude oil', gas: 'commodity:Natural gas', us: 'country:United States', iran: 'country:Iran', coal: 'commodity:Thermal coal', 'panama canal': 'chokepoint:Panama Canal', suez: 'chokepoint:Suez Canal', copper: 'commodity:Copper' };
for (const [q, want] of Object.entries(first)) assert.equal(top(q)[0], want, `"${q}" leads with ${top(q)[0]}, not ${want}`);
// an event, an asset or a price series that holds the word is never in front of the commodity, country or chokepoint it names
for (const q of ['oil', 'gas', 'coal', 'copper', 'iran']) {
  const g = groups(q).map((x) => x.kind);
  for (const weak of ['infra', 'event', 'price', 'port']) if (g.includes(weak)) assert.ok(g.indexOf(weak) > 0, `"${q}": ${weak} leads`);
}
// a typo never outranks an exact match: the exact one comes first inside its group
assert.equal(groups('copper').find((g) => g.kind === 'port')?.items[0].label !== 'Koper', true, 'the port Koper is not the best match of "copper"');
// the groups never mix tiers upside down: a group of a lower tier is not in front of a higher one
for (const q of ['oil', 'gas', 'us', 'iran', 'coal', 'panama canal', 'suez', 'copper', 'brazil', 'hormz', 'singapor']) {
  const g = groups(q);
  for (let i = 1; i < g.length; i++) assert.ok(g[i - 1].tier >= g[i].tier, `"${q}": tier order`);
}

// the release review's cases: a word with a digit is matched whole or as the beginning of a word, never with a typo
const labels = (q, kind) => groups(q).filter((g) => !kind || g.kind === kind).flatMap((g) => g.items.map((x) => x.label));
const everyLabel = (q, kind) => matchKind(tokens(q), items, kind).map((x) => x.item.label);
assert.equal(S('2026', ['Cadia Valley'], [], ['as stated in 2023']), 0);
assert.ok(S('2026', ['Some event'], ['some-event-2026'], ['some-event-2026']) > 0);
for (const x of items.filter((it) => rank(tokens('2026'), it.d).s > 0)) assert.ok([...x.d.n, ...x.d.c, ...x.d.x].some((t) => / 2026|^2026/.test(t)), `"2026" finds ${x.label}`);
assert.ok(!labels('2026', 'infra').includes('Cadia Valley'), '"2026" finds Cadia Valley');
// "cobalt" is not "coast", "houthi" is not "south", "iran" is not "Iraq"
assert.equal(S('cobalt', ['Hurricane Harvey hits US Gulf Coast']), 0);
assert.ok(!labels('cobalt').some((l) => /coast/i.test(l)), '"cobalt" finds a coast');
assert.ok(!labels('houthi', 'country').some((l) => /^South/.test(l)), '"houthi" finds South Africa or South Korea');
assert.deepEqual(labels('iran', 'country'), ['Iran'], '"iran" finds another country');
// the typos that still work: the first letter right, fewer edits than a third of the word
for (const [q, want] of [['coper', 'commodity:Copper'], ['sugr', 'commodity:Sugar'], ['kazakstan', 'country:Kazakhstan'], ['singapor', 'country:Singapore'], ['hormz', 'chokepoint:Strait of Hormuz'], ['braizl', 'country:Brazil']])
  assert.ok(groups(q).some((g) => `${g.kind}:${g.items[0].label}` === want), `"${q}" does not find ${want}`);
// several words: each may match the title, a code, the kind, a country or a commodity of the item
assert.ok(labels('iran war', 'event').length >= 2, '"iran war" finds the wars with Iran');
assert.ok(labels('iran war', 'event').some((l) => /2026|strikes on Iran/i.test(l)), '"iran war" finds the 2026 war');
// a short query is not flooded: every event "iran war" finds names Iran and a war
for (const l of everyLabel('iran war', 'event')) assert.ok(/iran/i.test(l), `"iran war" finds ${l}`);

// ---- companies, benchmark codes and port spellings
// a company is found by its name, first
for (const q of ['Vitol', 'Frontline', 'Sovcomflot', 'Pacific Basin', 'Glencore', 'Saudi Aramco', 'Kazatomprom'])
  assert.equal(top(q)[0], `company:${q}`, `"${q}" leads with ${top(q)[0]}`);
assert.equal(top('vitol')[0], 'company:Vitol', 'case is ignored');
assert.ok(!labels('Vitol', 'port').length || groups('Vitol')[0].kind === 'company', '"Vitol" does not lead with a port of Vitoria');
// the earlier first results stay: a company never leads a commodity, country or chokepoint named by the query
for (const [q, want] of Object.entries(first)) assert.equal(top(q)[0], want, `"${q}" leads with ${top(q)[0]}, not ${want}`);
// a benchmark code typed whole with its suffix finds that route first
for (const code of ['S15_63', 'P1A_82', 'C10_14', 'S10_63']) {
  if (!items.some((it) => it.key === `route:${code}`)) continue;
  const g = groups(code);
  assert.equal(`${g[0].kind}:${g[0].items[0].key}`, `route:route:${code}`, `"${code}" leads with ${g[0].items[0].key}`);
  assert.equal(g[0].tier, 4);
}
assert.ok(items.some((it) => it.key === 'route:S15_63') && items.some((it) => it.key === 'route:C10_14'), 'the suffixed routes exist');
// a code that is begun adds a match, it takes nothing from the names: a price series has the name of its cargo in its code
assert.deepEqual([rank(tokens('S15 6'), prepare(['Baltic to India'], ['S15_63'])).tier, rank(tokens('iron ore'), prepare(['Iron ore, CFR China spot'], ['iron-ore-cfr'])).cls], [3, 4]);
// the name shown comes before the same text as the code or as another name of a larger thing
const named = (label, mt, names, codes) => ({ kind: 'infra', label, order: label, mt, d: prepare([label, ...names], codes) });
const alike = [named('Ras Tanura (terminal)', 90, ['Ras Tanura'], []), named('Ras Tanura (refinery)', 50, [], ['ras-tanura']), named('Ras Tanura', 1, [], ['ras-tanura'])];
assert.deepEqual(matchKind(tokens('ras tanura'), alike, 'infra').map((m) => [m.item.label, m.cls]), [['Ras Tanura', 7], ['Ras Tanura (refinery)', 6], ['Ras Tanura (terminal)', 5]]);
// the code without its suffix still finds every route of that code
assert.ok(everyLabel('C10', 'route').length >= 2);
// a suffix alone is not a code: "63" is no route
assert.equal(labels('63', 'route').length, 0);
// a port asset is found by the spellings of the routes and the trade engine
for (const [q, want] of [['Pusan', 'busan'], ['Odessa', 'odesa'], ['Busan', 'busan']]) {
  const it = groups(q).find((g) => g.kind === 'infra')?.items[0];
  assert.ok(it && it.key.startsWith(`infra:${want}:`), `"${q}" finds ${it?.key}, not the port ${want}`);
}

// ---- the words that ask for what the pages hold need not be found beside another word: "coal exports" is no price of coal only, "largest" is on no page
assert.ok(S('coal exports', ['Thermal coal']) > 0 && S('largest coal exporters', ['Thermal coal']) > 0 && S('exportations de charbon', ['Charbon']) > 0);
assert.equal(S('exports', ['Thermal coal']), 0, 'alone it is looked for');
assert.equal(S('coal exportation zzzzzz', ['Thermal coal']), 0, 'the other words are');
const plainCoal = rank(tokens('coal exports'), prepare(['Thermal coal']));
const withExports = rank(tokens('coal exports'), prepare(['Metallurgical coal, US export unit value']));
assert.deepEqual([plainCoal.tier, plainCoal.cls, withExports.cls], [3, 4, 4.25], 'an item that has them comes first among those that match as well');
assert.equal(rank(tokens('coal exports'), prepare(['Coal'], ['coal exports'])).tier, 4, 'a code or a name that holds them, typed whole');
for (const q of ['trade war', 'exports war']) assert.ok(labels(q, 'event').length, q);
assert.match(labels('trade war', 'event')[0], /trade war/i);
const sizes = (q) => groups(q).map((g) => `${g.kind} ${g.total}`).sort();
assert.deepEqual(sizes('exports copper'), sizes('copper'), 'as many results as without the word');
assert.ok(isAsk('exports') && isAsk('trade') && !isAsk('coal') && !isAsk('from'));
// what has to be found of a text: a linking word only at its end, where it may begin another ("coal in"), a word that asks only when it is alone
for (const [q, want] of [['exportations de blé', 'ble'], ['Largest exporters of coal', 'coal'], ['coal in', 'coal in'], ['world trade', 'world trade'], ["Côte d'Ivoire", 'cote ivoire'], ['de', 'de']])
  assert.equal(sought(tokens(q)).join(' '), want, q);

// ---- the words of a question are not pieced together from two cargoes of a port: they are the words of one, or whole names
{
  const port = withCargoes(prepare(['Pori'], ['FIPOR'], ['Finland', 'Ferrous scrap', 'Copper concentrate', 'Coal'], [], { k: ['Ferraille', 'Concentré de cuivre'] }), [['Ferrous scrap', 'Ferraille'], ['Copper concentrate', 'Concentré de cuivre'], ['Coal']]);
  for (const q of ['copper scrap', 'scrap copper', 'copper scr', 'ferraille cuivre', 'coal scrap']) assert.equal(score(tokens(q), port), 0, q);
  for (const q of ['ferrous scrap', 'scrap', 'copper', 'pori copper', 'finland scrap', 'coal copper concentrate', 'coal ferrous scr', 'ferraille', 'concentré de cuivre']) assert.ok(score(tokens(q), port) > 0, q);
  assert.deepEqual(nearest(tokens('copper scrap'), [{ kind: 'port', label: 'Pori', order: 0, d: port }], 5).groups, [], 'nor is it the nearest');
}

// ---- a text that no item holds: the items with the most of its words, ranked for the words they have; the words that no item has are named
const near = (q) => nearest(tokens(q), items, 5);
const held = near('copper scrap');
assert.deepEqual(groupKinds(tokens('copper scrap'), items, 5), []);
assert.deepEqual([held.groups[0].kind, held.groups[0].items.map((i) => i.label).sort(), held.unknown], ['commodity', ['Copper', 'Ferrous scrap'], []]);
// two words that one item holds count more than one: no other strait
const two = near('strait hormuz zzzzzz');
assert.deepEqual(two.unknown, ['zzzzzz']);
assert.deepEqual(two.groups[0].items.map((i) => i.label), ['Strait of Hormuz']);
assert.ok(two.groups.every((g) => g.items.every((i) => rank(tokens('strait hormuz'), i.d).tier >= 2)));
// the words are whole, but for the last one: "port state" is not "Portugal, United States"
assert.ok(!near('port state zzzzzz').groups.some((g) => g.items.some((i) => /Portugal/.test(i.label))));
assert.equal(near('zzzzzz copp').groups[0].items[0].label, 'Copper');
// a wrong letter is the likely reason of a word found nowhere, unless it is a part of a word of the atlas ("rates": "emirates")
assert.deepEqual([near('strait of hormus').unknown, near('strait of hormus').mistyped], [['hormus'], true]);
assert.deepEqual([near('freight rates').unknown, near('freight rates').mistyped], [['rates'], false]);
assert.deepEqual(near('zzzzzz'), { groups: [], unknown: ['zzzzzz'], mistyped: true });
// the last word may still be typed: a word that need not be found, the beginning of one, or two letters that begin a word of the atlas
for (const q of ['coal from', 'coal fro', 'zinc expor', 'zinc production', 'coal i', 'iron or']) assert.ok(unfinished(tokens(q)), q);
for (const q of ['coal', 'fro', 'coal zz', 'coal japan']) assert.ok(!unfinished(tokens(q)), q);

console.log('search-match: all checks passed');
