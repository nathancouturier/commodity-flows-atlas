/**
 * Tests of the rule that decides whether a source's data may be offered as a CSV download (src/lib/licence.ts):
 * `node web/scripts/licence.test.mjs`. It also checks every source of data/sources.json against the list of
 * sources expected to be allowed, so a licence text that is edited in the registry changes the outcome here first.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { licenceAllows, licenceShort } from '../src/lib/licence.ts';

// the texts the rule is written for
assert.equal(licenceAllows('Public domain (US Government)'), true);
assert.equal(licenceAllows('CC BY 4.0 (attribution: Commodity Flows Atlas)'), true);
assert.equal(licenceAllows('CC BY-SA 4.0 (adapted; each item links its article)'), true);
assert.equal(licenceAllows('Etalab Open Licence 2.0'), true);
assert.equal(licenceAllows('ODbL 1.0: credit OpenStreetMap and its contributors'), true);
assert.equal(licenceAllows('CC0 1.0: structured data is in the public domain'), true);
// a text that names a licence and says the terms are not confirmed is no permission
assert.equal(licenceAllows('Package searoute-py: Apache 2.0. Eurostat SeaRoute network: EUPL 1.2 (terms to be confirmed)'), false);
assert.equal(licenceAllows('Copyright World Nuclear Association; figures cited with attribution (terms to be confirmed)'), false);
assert.equal(licenceAllows('Copyright World Steel Association; only the world total is cited'), false);
assert.equal(licenceAllows('No licence stated; facts cited with attribution (terms to be confirmed)'), false);
// the Panama Canal Authority's terms, quoted in the registry: commercial copying needs its authorization, so the text is no permission and no file is offered
const pca = JSON.parse(fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../data/sources.json'), 'utf8')).find((s) => s.id === 'pca-vessel-requirements');
assert.equal(licenceAllows(pca.licence), false);
assert.ok(pca.licence.includes('requires prior express authorization from the Panama Canal Authority') && pca.licence.trimEnd().endsWith('(terms to be confirmed)'));
// the Authority's fiscal-year statistics are on the same site, under the same terms: the same quoted sentence, and the same answer
const pcaStats = JSON.parse(fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../data/sources.json'), 'utf8')).find((s) => s.id === 'pca-stats');
assert.equal(licenceAllows(pcaStats.licence), false);
assert.ok(pcaStats.licence.includes('requires prior express authorization from the Panama Canal Authority') && pcaStats.licence.trimEnd().endsWith('(terms to be confirmed)'));
assert.ok(!pcaStats.licence.includes('No licence stated'));
assert.equal(licenceAllows('Terms not read: the open-data page could not be opened, so no licence is stated here'), false);
assert.equal(licenceAllows('Index values are proprietary and not shown'), false);
assert.equal(licenceAllows('CC BY 4.0, but the terms were not read'), false);
assert.equal(licenceAllows(''), false);
assert.equal(licenceAllows(undefined), false);
// "no Creative Commons licence stated" is not a Creative Commons licence
assert.equal(licenceAllows('no Creative Commons licence stated'), false);
assert.equal(licenceShort('Public domain (US Government)'), 'Public domain');
assert.equal(licenceShort('CC BY 4.0 (FAO statistical database terms of use also apply)'), 'CC BY 4.0');
assert.equal(licenceShort('Etalab Open Licence 2.0'), 'Etalab Open Licence 2.0');

// every source of the registry
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../data');
const registry = JSON.parse(fs.readFileSync(path.join(root, 'sources.json'), 'utf8'));
const allowed = new Set([
  'naturalearth', 'naturalearth-marine', 'usgs-mcs', 'usgs-myb', 'baci', 'wb-pink', 'bls', 'dallasfed', 'nyfed', 'usda-psd', 'portwatch', 'portwatch-ports', 'portwatch-port-traffic', 'atlas', 'eia-chokepoints',
  'eia-intl', 'faostat', 'wikipedia', 'wikipedia-vessel-classes', 'vessel-size-conventions', 'eia-ng', 'eia-cab-russia',
  'eia-refinery-capacity', 'eia-storage-capacity', 'unctadstat-fleet', 'eia-dpr', 'eia-todayinenergy', 'openstreetmap', 'wikidata', 'faostat-rfb', 'eia-cab', 'eia-company-imports',
  'eia-exports-destination', 'disr-req', 'qld-coal-sales', 'eia-coal',
  // an article of the EIA's Today in Energy (2014): the registry quotes the EIA's own sentence on its publications, with its page and the day it was read
  'sca-rules',
  // the Census Bureau's Public-Use Statement allows an estimate of one's own made from the data, citing the Census Bureau as the source of the original data
  // (the registry quotes it with its page and date): the LPG page's estimate of the United States to Mexico is exactly that
  'census-exports',
]);
const refused = [];
for (const s of registry) {
  const ok = licenceAllows(s.licence);
  if (!ok) refused.push(s.id);
  assert.equal(ok, allowed.has(s.id), `source ${s.id}: licence text "${s.licence}" gives ${ok}, expected ${allowed.has(s.id)}`);
}
// the World Nuclear Association table is one that is not offered
assert.ok(refused.includes('wna'));
// the World Port Index: the terms of the file used were not read, so its figures are cited and never offered as a file, and no text says "public domain" of it
const wpi = registry.find((s) => s.id === 'nga-wpi');
assert.ok(wpi && refused.includes('nga-wpi'));
assert.ok(/terms to be confirmed/.test(wpi.licence) && /not read/.test(wpi.licence));
assert.ok(!/public domain|open licen[cs]e|free to reuse/i.test(wpi.licence), 'the World Port Index licence text must not say public domain, open or free to reuse');

// Eurostat Comext (the monthly imports of the member states): its copyright notice authorises reuse with the source acknowledged, a disclaimer and a statement that the
// data were modified, and no page settles a table by partner as a whole. The registry quotes the notice and names no permission of the list above, so the rule gives no
// permission, no file of these series is offered and no static page prints one. The text without its closing words is no permission either: it names none.
const comext = registry.find((s) => s.id === 'eurostat-comext');
assert.ok(comext, 'eurostat-comext is in the registry');
assert.ok(!allowed.has('eurostat-comext') && refused.includes('eurostat-comext'), 'eurostat-comext: no permission, so no file');
assert.equal(licenceAllows(comext.licence), false);
assert.equal(licenceAllows(comext.licence.replace(/\(terms to be confirmed\)/g, '')), false, 'eurostat-comext: the text names no permission pattern');
assert.ok(!/public domain|CC BY|CC0|Etalab|ODbL|open licen[cs]e|free to reuse|Public-Use Statement|terms of use/i.test(comext.licence), 'the Eurostat Comext text must name none of the licences or permissions of the rule');
assert.ok(comext.licence.includes('A disclaimer regarding the non-responsibility of Eurostat shall be included.'), 'eurostat-comext: the disclaimer sentence of the page');
assert.ok(comext.licence.includes('Eurostat is not responsible for the figures as converted and summed by the atlas.'), 'eurostat-comext: the atlas\'s own disclaimer');

// The US Census Bureau's monthly export files (the atlas's own sums by group, country and month): the pages read quote a citation statement for one's own estimates and an
// open-data sentence, none names a licence for the trade files, so the registry says "Not settled" and "terms to be confirmed", names no permission of the list above, and
// says that the values are served to draw the charts with no download. It is a source of its own, not census-exports (a few totals of one pair).
const censusMonthly = registry.find((s) => s.id === 'census-trade-monthly');
assert.ok(censusMonthly, 'census-trade-monthly is in the registry');
assert.ok(!allowed.has('census-trade-monthly') && refused.includes('census-trade-monthly'), 'census-trade-monthly: no permission, so no file');
assert.equal(licenceAllows(censusMonthly.licence), false);
assert.equal(licenceAllows(censusMonthly.licence.replace(/\(terms to be confirmed\)/g, '')), false, 'census-trade-monthly: the text names no permission pattern');
assert.ok(censusMonthly.licence.trimEnd().endsWith('(terms to be confirmed)') && /^Not settled/.test(censusMonthly.licence), 'census-trade-monthly: "Not settled" and "terms to be confirmed"');
assert.ok(!/public domain|CC BY|CC0|Etalab|ODbL|open licen[cs]e|free to reuse|Public-Use Statement/i.test(censusMonthly.licence), 'the Census monthly text must name none of the licences or permissions of the rule');
assert.ok(censusMonthly.licence.includes('Not endorsed or certified by the Census Bureau'), 'census-trade-monthly: not endorsed');
assert.ok(!/publishes no row/.test(censusMonthly.licence), 'census-trade-monthly: the sentence of census-exports ("publishes no row ... offers none") would be false for the cache and the served files');

// UN Comtrade's monthly figures of India (the atlas's own sums by group, partner and month, read by hand): the page on re-dissemination (read in full on 1 December 2026
// at 16:26 UTC) says that permission is not required for the publication of limited amounts in a few tables, graphs, visualization, and a page "Read me first" says that the
// data may not be re-disseminated in any form without written consent; the licence agreement itself was not read (403) and the plans' pages answered 500. The registry says
// "Not settled" and "terms to be confirmed", quotes the sentences (typed here once, compared with the registry text), and no file of these figures is offered.
const comtradeMonthly = registry.find((s) => s.id === 'comtrade-monthly');
assert.ok(comtradeMonthly, 'comtrade-monthly is in the registry');
assert.ok(!allowed.has('comtrade-monthly') && refused.includes('comtrade-monthly'), 'comtrade-monthly: no permission, so no file');
assert.equal(licenceAllows(comtradeMonthly.licence), false);
assert.equal(licenceAllows(comtradeMonthly.licence.replace(/\(terms to be confirmed\)|\bnot read\b/gi, '')), false, 'comtrade-monthly: the text names no permission pattern');
assert.ok(comtradeMonthly.licence.trimEnd().endsWith('(terms to be confirmed)') && /^Not settled/.test(comtradeMonthly.licence), 'comtrade-monthly: "Not settled" and "terms to be confirmed"');
for (const q of [
  'https://uncomtrade.org/docs/re-dissemination-of-data/',
  'https://uncomtrade.org/docs/read-me-first-disclaimer/',
  'https://comtrade.un.org/en/license-agreement',
  'Read on 1 December 2026 at 16:26 UTC',
  '"The license to distribute is not applied, and permission is not required for the following use cases: Publication of limited amounts of UN Comtrade data in a few tables, graphs, visualization in printed or digital platform, regardless for profit or not-for-profit purposes"',
  '"Free-of-charge data visualization and/or data analytics application"',
  '"A not-for-profit data visualization system can present actual figures of UN Comtrade. The restriction applies to systems that would disseminate a large amount of UN Comtrade data, such as streaming via API, file downloads, etc."',
  '"Use "Source: UN Comtrade.""',
  '"The License Agreement specifies that the UN Comtrade data are copyrighted by the United Nations and are made available for your internal use only. They may not be re-disseminated in any form without prior written consent of the United Nations Statistics Division subject to the clarification at Policy on use and re-dissemination."',
  'answered 403 twice',
  'answered 500',
  'fewer than 20,000 rows in all',
  'no file, no download, no CSV and no streaming of these figures is offered',
]) assert.ok(comtradeMonthly.licence.includes(q), `comtrade-monthly: the registry text carries ${q.slice(0, 60)}`);
assert.ok(!/CC BY|CC0|Etalab|ODbL|public domain/i.test(comtradeMonthly.licence), 'comtrade-monthly: the text names none of the licences of the rule');
assert.ok(/network secret/.test(comtradeMonthly.key ?? '') && !/\b[0-9a-f]{32}\b/i.test(JSON.stringify(comtradeMonthly)), 'comtrade-monthly: the key is described and its value is nowhere');
assert.ok(comtradeMonthly.update.includes('nothing is scheduled'), 'comtrade-monthly: nothing is scheduled');

// The EIA's daily spot prices: the EIA's pages give Refinitiv as their source and no page read says whether they may be redistributed, so the
// registry says what was read and "terms to be confirmed", no text calls them public domain and no file of them is offered. The quotations are
// those of the pages read on 25 November 2026, each typed here once and compared with the registry text.
const spot = registry.find((s) => s.id === 'eia-spot');
assert.ok(spot && refused.includes('eia-spot'), 'eia-spot: no permission, so no file');
assert.equal(licenceAllows(spot.licence), false);
assert.ok(spot.licence.trimEnd().endsWith('(terms to be confirmed)'), 'eia-spot: the text ends with "(terms to be confirmed)"');
assert.ok(/^Not settled/.test(spot.licence), 'eia-spot: the text starts with what is not settled');
assert.ok(spot.licence.includes('Refinitiv, an LSEG business'), 'eia-spot: names Refinitiv as the natural gas page writes it');
for (const q of [
  'https://www.eia.gov/dnav/pet/pet_pri_spt_s1_d.htm',
  '"Source: Refinitiv"',
  '"Updates occur daily"',
  'https://www.eia.gov/dnav/ng/TblDefs/ng_pri_fut_tbldef2.asp',
  '"Spot Price: Refinitiv, an LSEG business."',
  'https://www.eia.gov/about/copyrights_reuse.php',
  '"U.S. government publications are in the public domain and are not subject to copyright protection."',
  '"You may use and/or distribute any of our data, files, databases, reports, graphs, charts, and other information products that are on our website or that you receive through our email distribution service."',
  '"information resources contributed or licensed by private individuals, companies, or organizations that may be protected by U.S. and foreign copyright laws"',
  '"Transmission or reproduction of protected items beyond that allowed by fair use as defined in the copyright laws requires the written permission of the copyright owners."',
  'https://www.eia.gov/opendata/',
  '"EIA data is provided free of charge and should be used in compliance with our Copyrights and Reuse Policy."',
  'https://www.eia.gov/opendata/terms-of-service.php',
  '"Source: U.S. Energy Information Administration"',
  '25 November 2026',
]) assert.ok(spot.licence.includes(q), `eia-spot: the licence text holds ${q}`);
assert.ok(/EIA's sentence on its own publications, not a statement about these prices/.test(spot.licence), 'eia-spot: the quoted sentence is said to be EIA\'s on its own publications');
assert.ok(!/public domain/i.test(spot.licence.replace('"U.S. government publications are in the public domain and are not subject to copyright protection."', '')), 'eia-spot: "public domain" appears only inside the quotation of the EIA\'s sentence');
assert.ok(!/decided|accepted/i.test(spot.licence), 'eia-spot: nobody decided anything, a page was read');
assert.ok(/Refinitiv/.test(spot.name) && /Refinitiv/.test(spot.use), 'eia-spot: the name and the use say that the EIA gives Refinitiv as the source');
assert.ok(!/public domain/i.test(`${spot.name} ${spot.use}`));
// a text refused for its terms is never shortened to the name of a permission it quotes
assert.notEqual(licenceShort(spot.licence), 'Public domain');
assert.equal(licenceShort('Not settled: "public domain" is quoted here (terms to be confirmed)').startsWith('Not settled'), true);
// the other EIA entries are the EIA's own statistics and keep their text and their permission
for (const id of ['eia-intl', 'eia-ng', 'eia-chokepoints']) {
  const e = registry.find((s) => s.id === id);
  assert.ok(e && licenceAllows(e.licence) && !/Refinitiv/.test(`${e.name} ${e.use}`), `${id} stays an EIA statistic with a permission`);
}

// The EIA's Global Energy Security Data: the table's own source line names Vortexa tanker tracking and the Panama Canal Authority as the inputs of the
// EIA's analysis, and no page read says whether that analysis may be redistributed. The registry says what was read and "terms to be confirmed", no text
// calls the totals public domain outside the quotation of the EIA's own sentence, and no file of them is offered. The quotations themselves are kept in
// pipeline/tests/fixtures/eia_steo_security_quotations.json and compared with the registry by pipeline/tests/test_chokepoints_sources.py.
const security = registry.find((s) => s.id === 'eia-steo-security');
assert.ok(security && refused.includes('eia-steo-security'), 'eia-steo-security: no permission, so no file');
assert.equal(licenceAllows(security.licence), false);
assert.ok(!allowed.has('eia-steo-security'), 'eia-steo-security is not in the list of sources that may be downloaded');
assert.ok(/^Not settled/.test(security.licence), 'eia-steo-security: the text starts with what is not settled');
assert.ok(security.licence.trimEnd().endsWith('(terms to be confirmed)'), 'eia-steo-security: the text ends with "(terms to be confirmed)"');
assert.ok(security.licence.includes('Vortexa tanker tracking'), 'eia-steo-security: names Vortexa as the input of the EIA analysis');
assert.ok(security.licence.includes('25 November 2026'), 'eia-steo-security: says the day the pages were read');
assert.ok(!/public domain/i.test(security.licence.replace('"U.S. government publications are in the public domain and are not subject to copyright protection."', '')), 'eia-steo-security: "public domain" appears only inside the quotation of the EIA\'s sentence');
assert.ok(!/\bopen\b|free to reuse|open licen[cs]e/i.test(`${security.name} ${security.licence} ${security.access} ${security.use}`), 'eia-steo-security: the totals are not called open or free to reuse');
assert.ok(!/decided|accepted/i.test(security.licence), 'eia-steo-security: nobody decided anything, a page was read');
assert.notEqual(licenceShort(security.licence), 'Public domain');
// the entry that cited the same flows through a news article is gone: nothing cites it
assert.ok(!registry.some((s) => s.id === 'eia-tie'), 'eia-tie is not in the registry (no row, event or note cites it)');

// The three PortWatch entries carry the same permission, so that the CSV of a port series is offered as the CSV of a chokepoint series is: the IMF's
// special terms for statistical data, which the atlas applies to PortWatch (the page lists examples and does not name it). None says that the data
// are in the public domain, openly licensed or free to reuse; the port series also states the sentence on bulk download and that applying the terms is the atlas's reading.
const pw = ['portwatch', 'portwatch-ports', 'portwatch-port-traffic'].map((id) => {
  const s = registry.find((x) => x.id === id);
  assert.ok(s, `${id} is in the registry`);
  return s;
});
for (const s of pw) {
  assert.ok(licenceAllows(s.licence), `${s.id} must carry the IMF permission`);
  assert.equal(licenceShort(s.licence), 'IMF terms of use for statistical data', s.id);
  assert.ok(s.licence.startsWith('IMF terms of use for statistical data'), `${s.id} licence text starts with the words of the IMF permission`);
  assert.ok(/commercial reuse needs IMF permission/.test(s.licence) && /no Creative Commons licence stated/i.test(s.licence), `${s.id} states the commercial limit and that no Creative Commons licence is stated`);
  assert.ok(/IMF PortWatch \(IMF and University of Oxford\)/.test(s.licence), `${s.id} carries the credit words`);
  assert.ok(!/public domain|open licen[cs]e|\bCC BY|\bCC0\b|free to reuse/i.test(s.licence), `${s.id}: the IMF data are not called public domain, openly licensed, CC BY or free to reuse`);
}
const traffic = pw[2];
assert.ok(/prohibits bulk download of information by automated technology without explicit permission/.test(traffic.licence), 'the port series quotes the IMF sentence on bulk download');
assert.ok(/does not name PortWatch/.test(traffic.licence) && /atlas's reading/.test(traffic.licence));
assert.ok(/Copyright-and-Terms/.test(traffic.licence) && /25 November 2026/.test(traffic.licence), 'the port series cites the page and the date it was read');
assert.ok(/Daily_Ports_Data/.test(traffic.name) && /83b1bbc7b3354c5fb1f40673bb8f852e/.test(traffic.access), 'the port series carries the dataset name and, in its access text, the address of its item');
assert.equal(traffic.url, 'https://portwatch.imf.org/', 'the link of the series opens the PortWatch site, as the two other PortWatch entries do (the item answers with JSON)');
assert.equal(traffic.url, pw[0].url);
assert.equal(traffic.url, pw[1].url);
assert.ok(/^daily rows; rhythm not stated by the publisher; read weekly by the atlas$/.test(traffic.update) || /^by hand for now/.test(traffic.update),
  'the port series says what is true on both sides once a scheduled job reads it (the publisher states no rhythm for the table), and "by hand for now" until then');

// The Public-Use Statement of the Census Bureau covers an estimate made from its data, not a row of its file: no table or file of the site
// may carry a row whose own source (`s`) is census-exports. The estimate names it as an input only (the lanes' histSrc, a note).
const census = registry.find((s) => s.id === 'census-exports');
assert.ok(census && /Public-Use Statement/.test(census.licence) && /citing-our-data|citation\.html/.test(census.licence) && /24 February 2026/.test(census.licence));
assert.ok(!/public domain|no copyright is claimed/i.test(census.licence), 'the Census licence text must not say public domain or that no copyright is claimed');
assert.equal(licenceShort(census.licence), 'U.S. Census Bureau Public-Use Statement');
const own = [];
const walk = (v, where) => {
  if (Array.isArray(v)) v.forEach((x, i) => walk(x, `${where}[${i}]`));
  else if (v && typeof v === 'object') {
    for (const [k, x] of Object.entries(v)) {
      if (k === 's' && x === 'census-exports') own.push(where);
      else walk(x, `${where}.${k}`);
    }
  }
};
const files = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? files(path.join(d, e.name)) : e.name.endsWith('.json') ? [path.join(d, e.name)] : []));
for (const f of files(root)) {
  if (f === path.join(root, 'sources.json')) continue;
  walk(JSON.parse(fs.readFileSync(f, 'utf8')), path.relative(root, f));
}
assert.deepEqual(own, [], `a row of the site has the Census file as its own source: ${own.join(', ')}`);
console.log('licence: all checks passed; no download for', refused.join(', '));
