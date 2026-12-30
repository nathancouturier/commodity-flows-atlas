/**
 * Tests of the rule that decides whether a source's data may be offered as a CSV download (src/lib/licence.ts):
 * `node web/scripts/licence.test.mjs`. It also checks every source of data/sources.json against the list of
 * sources expected to be allowed, so a licence text that is edited in the registry changes the outcome here first.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { licenceAllows, licenceForbids, licenceShort } from '../src/lib/licence.ts';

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
  'naturalearth', 'naturalearth-marine', 'usgs-mcs', 'usgs-myb', 'baci', 'wb-pink', 'bls', 'dallasfed', 'nyfed', 'ecb-fx', 'usda-psd', 'portwatch', 'portwatch-ports', 'portwatch-port-traffic', 'atlas', 'eia-chokepoints',
  'eia-intl', 'faostat', 'wikipedia', 'wikipedia-vessel-classes', 'vessel-size-conventions', 'eia-ng', 'eia-cab-russia',
  'eia-refinery-capacity', 'eia-storage-capacity', 'unctadstat-fleet', 'eia-dpr', 'eia-todayinenergy', 'openstreetmap', 'wikidata', 'faostat-rfb', 'eia-cab', 'eia-company-imports',
  'eia-exports-destination', 'disr-req', 'qld-coal-sales', 'eia-coal',
  // an article of the EIA's Today in Energy (2014): the registry quotes the EIA's own sentence on its publications, with its page and the day it was read
  'sca-rules',
  // the Census Bureau's Public-Use Statement allows an estimate of one's own made from the data, citing the Census Bureau as the source of the original data
  // (the registry quotes it with its page and date): the LPG page's estimate of the United States to Mexico is exactly that
  'census-exports',
  // the same Statement for the Bureau's port file of the imports: the shares of the customs districts on the lane pages are estimates of the atlas made from it
  'census-port-imports',
  // Global Energy Monitor's LNG terminals workbook: its About sheet distributes it under CC BY 4.0, and the registry text begins with that permission
  'gem-ggit-lng',
  // Eurostat's port statistics: its copyright notice authorises the reuse, and the registry text quotes it and holds the disclaimer it asks for
  'eurostat-maritime',
]);
const refused = [];
for (const s of registry) {
  const ok = licenceAllows(s.licence);
  if (!ok) refused.push(s.id);
  assert.equal(ok, allowed.has(s.id), `source ${s.id}: licence text "${s.licence}" gives ${ok}, expected ${allowed.has(s.id)}`);
}
// the World Nuclear Association table is one that is not offered
assert.ok(refused.includes('wna'));
// the publishers whose refusal the registry quotes with nothing left to confirm: under their figures the line reads "do not allow it", and under every other source without a
// permission "not confirmed". UN Comtrade's monthly figures quote a refusal too, but their text says that its terms are to be confirmed
assert.deepEqual(registry.filter((s) => licenceForbids(s.licence)).map((s) => s.id).sort(), ['giignl-2026', 'icsg', 'igu-lng-report-2026', 'ilzsg', 'worldsteel']);
for (const s of registry) assert.ok(!(licenceForbids(s.licence) && licenceAllows(s.licence)), s.id);
assert.equal(licenceForbids(registry.find((s) => s.id === 'wna').licence), false);
assert.equal(licenceForbids(''), false);
assert.equal(licenceForbids(undefined), false);
const csvAction = fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../src/components/CsvAction.tsx'), 'utf8');
assert.ok(csvAction.includes("`No download: terms of ${who.join(' and ')} ${termsForbid(props.sources) ? 'do not allow it' : 'not confirmed'}`"));
// the World Port Index: the terms of the file used were not read, so its figures are cited and never offered as a file, and no text says "public domain" of it
const wpi = registry.find((s) => s.id === 'nga-wpi');
assert.ok(wpi && refused.includes('nga-wpi'));
assert.ok(/terms to be confirmed/.test(wpi.licence) && /not read/.test(wpi.licence));
assert.ok(!/public domain|open licen[cs]e|free to reuse/i.test(wpi.licence), 'the World Port Index licence text must not say public domain, open or free to reuse');

// The ECB's exchange rates: the registry quotes the ECB's copyright sentence (free use of what is obtained directly from its site, the ECB cited as the source, a
// modification stated), which is a permission, so the About window's licence column names it. The text never says "public domain", "open licence" or "free to
// reuse", and nothing of the rates is offered as a file: the pattern only keeps that column right.
const ecb = registry.find((s) => s.id === 'ecb-fx');
assert.ok(ecb && licenceAllows(ecb.licence), 'ecb-fx: the sentence of the ECB is a permission');
assert.equal(licenceShort(ecb.licence), 'ECB free use, source cited');
assert.ok(!/public domain|open licen[cs]e|free to reuse/i.test(ecb.licence), 'the ECB licence text must not say public domain, open or free to reuse');
assert.equal(licenceAllows('users of this website may make free use of the information obtained directly from it, but the terms were not read'), false);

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

// Eurostat's port statistics (the part by sea between two mainland countries of the EU): the same notice, whose exceptions name no port statistics, is a permission
const maritime = registry.find((s) => s.id === 'eurostat-maritime');
assert.ok(maritime && licenceAllows(maritime.licence), 'eurostat-maritime: the notice authorises the reuse');
assert.equal(licenceShort(maritime.licence), 'Eurostat reuse, source acknowledged');
for (const q of [
  'https://ec.europa.eu/eurostat/web/main/help/copyright-notice, read on 29 December 2026',
  'for commercial or non-commercial purposes is authorised provided the source is acknowledged.',
  'A disclaimer regarding the non-responsibility of Eurostat shall be included.',
  'Eurostat is not responsible for the figures as converted and summed by the atlas.',
]) assert.ok(maritime.licence.includes(q), `eurostat-maritime: the registry text carries ${q.slice(0, 60)}`);
assert.ok(!/public domain|CC BY|CC0|Etalab|ODbL|open licen[cs]e|free to reuse/i.test(maritime.licence), 'the text names no other licence');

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
// data may not be re-disseminated in any form without written consent; the licence agreement and the general terms of use of the United Nations were read by a person on
// 3 December 2026, and the plans' pages could not be read. The registry says "Not settled" and "terms to be confirmed", quotes the sentences (typed here once, compared with
// the registry text), and no file of these figures is offered.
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
  'read on 3 December 2026 by a person logged in with a free account',
  'The Director of the United Nations Statistics Division',
  'could not be read on 1 December 2026',
  'a cache that a test holds under 20,000 rows',
  'No file, no download, no CSV and no stream of these figures is offered',
]) assert.ok(comtradeMonthly.licence.includes(q), `comtrade-monthly: the registry text carries ${q.slice(0, 60)}`);
assert.ok(!/CC BY|CC0|Etalab|ODbL|public domain/i.test(comtradeMonthly.licence), 'comtrade-monthly: the text names none of the licences of the rule');
assert.ok((comtradeMonthly.key ?? '').includes('the key is kept outside the repository and written in no file') && !/\b[0-9a-f]{32}\b/i.test(JSON.stringify(comtradeMonthly)), 'comtrade-monthly: the key is described and its value is nowhere');
assert.ok(comtradeMonthly.update.includes('nothing is scheduled'), 'comtrade-monthly: nothing is scheduled');

// The EIA's daily spot prices: the EIA's pages give Refinitiv as their source and no page read says whether they may be redistributed, so the
// registry says what was read and "terms to be confirmed", no text calls them public domain and no file of them is offered. The quotations are
// those of the pages read on 25 November 2026, each typed here once and compared with the registry text, and four sentences of the EIA's API
// Terms of Service Agreement, which the owner read in a browser on 22 December 2026: those are typed once in the tree, in the fixture
// pipeline/tests/fixtures/eia_api_terms_quotations.json, and read from it here (pipeline/tests/test_eia_api_terms.py compares them with the agreement).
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
const eiaTerms = JSON.parse(fs.readFileSync(path.join(root, '..', 'pipeline/tests/fixtures/eia_api_terms_quotations.json'), 'utf8'));
const eiaQuoted = eiaTerms.quotations.filter((q) => q.where === 'data/sources.json');
assert.deepEqual(eiaQuoted.map((q) => q.key), ['use', 'attribution', 'modification', 'third-party'], 'eia-spot: the four sentences of the agreement that the registry quotes');
for (const q of [
  ...eiaQuoted.map((x) => `"${x.quotation}"`),
  'read by the owner in a browser on 22 December 2026',
  'is not endorsed or approved by the EIA',
  "the atlas's arithmetic on the EIA's values, not a figure of the EIA",
]) assert.ok(spot.licence.includes(q), `eia-spot: the licence text holds ${q}`);
// these terms were read: the text does not carry the words that the site keeps for terms nobody read
assert.ok(!/\bnot read\b/i.test(spot.licence), 'eia-spot: the text does not say "not read"');
// the order of the text: the pages read on 25 November 2026 and their conclusion, then the reading through the interface and the agreement, then the credit
const spotOrder = ['No page read says whether', 'The atlas now reads the same series', 'The atlas shows these prices with this credit'].map((w) => spot.licence.indexOf(w));
assert.ok(spotOrder.every((i) => i >= 0) && spotOrder[0] < spotOrder[1] && spotOrder[1] < spotOrder[2], 'eia-spot: the three parts of the text stand in their order');
assert.ok(!spot.licence.includes('Since then') && !spot.licence.includes('holder of the key'), 'eia-spot: the text dates no reading through the interface and names no holder of a key');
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

// The FGIS's yearly files of export grain inspections: the listing page states no terms and the AMS privacy page's sentence names the AMS web site, which the
// registry reads as covering this publication without any page confirming it. The text says "terms to be confirmed", the quotation is typed here once and
// compared with the registry text, and no file of these figures is offered.
const fgis = registry.find((s) => s.id === 'usda-fgis');
assert.ok(fgis, 'usda-fgis is in the registry');
assert.ok(!allowed.has('usda-fgis') && refused.includes('usda-fgis'), 'usda-fgis: no permission, so no file');
assert.equal(licenceAllows(fgis.licence), false);
assert.ok(fgis.licence.trimEnd().endsWith('(terms to be confirmed)'), 'usda-fgis: the text ends with "(terms to be confirmed)"');
assert.equal(licenceShort(fgis.licence).startsWith('Not settled') || !/^Public domain/.test(licenceShort(fgis.licence)), true, 'usda-fgis: never shortened to a permission');
for (const q of [
  'https://fgisonline.ams.usda.gov/ExportGrainReport/',
  'states no terms of use',
  '"Information presented on the AMS web site is considered public information and may be distributed or copied. Use of appropriate byline/photo/image credits is requested."',
  'https://www.ams.usda.gov/about-ams/privacy',
  'The sentence names the AMS web site',
  'no page read confirms that reading',
  'it offers no download of them',
  '"Source: USDA Agricultural Marketing Service, Federal Grain Inspection Service, Export Grain Inspection reports"',
]) assert.ok(fgis.licence.includes(q), `usda-fgis: the registry text carries ${q.slice(0, 60)}`);
assert.ok(!/CC BY|CC0|Etalab|ODbL/i.test(fgis.licence), 'usda-fgis: the text names none of the licences of the rule');
assert.ok(!/decided|accepted/i.test(fgis.licence), 'usda-fgis: nobody decided anything, a page was read');
assert.equal(registry.find((s) => s.id === 'usda-psd')?.licence === fgis.licence, false, 'usda-fgis: its own text, not the PSD one');

// The USGS's two entries quote the USGS's own page: its address, the day it was read and its sentence on its own data, each typed here once and compared
// with the registry text; the sentence is claimed for no other source.
const usgsPage = 'https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits';
const usgsSentence = 'USGS-authored or produced data and information are considered to be in the U.S. Public Domain.';
for (const id of ['usgs-mcs', 'usgs-myb']) {
  const e = registry.find((s) => s.id === id);
  assert.ok(e && licenceAllows(e.licence), `${id}: the text states a permission`);
  assert.ok(e.licence.startsWith('Public domain, as the USGS states'), `${id}: the text starts with "Public domain, as the USGS states"`);
  assert.ok(e.licence.includes(usgsPage), `${id}: the text gives the page`);
  assert.ok(e.licence.includes('(read on 25 November 2026)'), `${id}: the text gives the day the page was read`);
  assert.ok(e.licence.includes(`"${usgsSentence}"`), `${id}: the text quotes the USGS's sentence`);
  assert.ok(e.licence.includes('asks that "proper credit be given"'), `${id}: the text says that the page asks for credit`);
  assert.ok(/some material on the USGS sites is not in the public domain/.test(e.licence), `${id}: the text says that some material is not in the public domain`);
  assert.ok(!/decided|accepted/i.test(e.licence), `${id}: nobody decided anything, a page was read`);
  assert.equal(licenceShort(e.licence), 'Public domain');
}
assert.deepEqual(registry.filter((s) => s.licence.includes(usgsSentence)).map((s) => s.id), ['usgs-mcs', 'usgs-myb'], 'the USGS sentence is claimed for no other source');
assert.deepEqual(registry.filter((s) => /as the USGS states/.test(s.licence)).map((s) => s.id), ['usgs-mcs', 'usgs-myb']);

// CEPII's entry quotes the words of the BACI page that state the licence (as the pipeline saved the page on 22 November 2026) and the FAO's the sentence of its
// Statistical Database Terms of Use that licenses the datasets (as saved on 1 December 2026), each with its address and its day, each typed here once; the
// short name of each stays the one the closing line of a page prints.
const baci = registry.find((s) => s.id === 'baci');
assert.ok(licenceAllows(baci.licence) && licenceShort(baci.licence) === 'Etalab Open Licence 2.0');
assert.ok(baci.licence.startsWith('Etalab Open Licence 2.0, as the CEPII states on its BACI page at https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37'), 'baci: the page');
assert.ok(baci.licence.includes('(page saved on 22 November 2026)'), 'baci: the day');
assert.ok(baci.licence.includes('"Licence: Etalab 2.0"'), 'baci: the words of the page');
assert.ok(baci.licence.includes('https://www.etalab.gouv.fr/wp-content/uploads/2018/11/open-licence.pdf'), 'baci: the licence text the page links to');
assert.ok(!/decided|accepted/i.test(baci.licence), 'baci: nobody decided anything, a page was read');
const faoSentence = 'Unless specified otherwise in their metadata or webpage, all datasets disseminated through FAO corporate statistical databases (see examples in Annex 1) are licensed under the Creative Commons Attribution-4.0 International licence (CC BY 4.0) available here as complemented by the Terms of Use outlined below.';
const fao = registry.find((s) => s.id === 'faostat');
assert.ok(licenceAllows(fao.licence) && licenceShort(fao.licence) === 'CC BY 4.0');
assert.ok(fao.licence.startsWith('CC BY 4.0, as the FAO states in its Statistical Database Terms of Use at https://www.fao.org/contact-us/terms/db-terms-of-use/en/'), 'faostat: the page');
assert.ok(fao.licence.includes('(page saved on 1 December 2026)'), 'faostat: the day');
assert.ok(fao.licence.includes(`"${faoSentence}"`), 'faostat: the FAO\'s sentence, word for word');
assert.ok(!/decided|accepted/i.test(fao.licence), 'faostat: nobody decided anything, a page was read');
// the fertiliser dataset (RFB) is governed by the same FAO terms and carries the same quoted sentence, its own address and the same day
const faoRfb = registry.find((s) => s.id === 'faostat-rfb');
assert.ok(licenceAllows(faoRfb.licence) && licenceShort(faoRfb.licence) === 'CC BY 4.0');
assert.equal(faoRfb.licence, fao.licence, 'faostat-rfb: the same words as faostat');
assert.ok(faoRfb.licence.includes('(page saved on 1 December 2026)') && faoRfb.licence.includes(`"${faoSentence}"`), 'faostat-rfb: the day and the FAO\'s sentence, word for word');
assert.ok(!/decided|accepted/i.test(faoRfb.licence), 'faostat-rfb: nobody decided anything, a page was read');
assert.deepEqual(registry.filter((s) => s.licence.includes(faoSentence)).map((s) => s.id), ['faostat', 'faostat-rfb'], 'the FAO sentence is claimed for the two FAOSTAT datasets and no other source');

// The nine EIA entries that were left with "Public domain (US Government)" carry the EIA's own statement as the entry of the Panama Canal expansion article
// (`sca-rules`) quotes it, word for word: the text of that entry up to what the page says of protected material, copied and not retyped (a text edited in
// one place and not the other fails here). The entry of the article adds what is its own: the graphic and the facts cited.
const eiaStatement = registry.find((s) => s.id === 'sca-rules').licence.split('; the graphic of this article')[0] + '.';
assert.ok(eiaStatement.startsWith('Public domain, as the EIA states on its "Copyrights and Reuse" page (https://www.eia.gov/about/copyrights_reuse.php, read on 25 November 2026): "U.S. government publications'));
assert.ok(eiaStatement.endsWith('may be protected.'));
const eiaNine = ['eia-storage-capacity', 'eia-chokepoints', 'eia-intl', 'eia-ng', 'eia-cab-russia', 'eia-refinery-capacity', 'eia-dpr', 'eia-todayinenergy', 'eia-exports-destination'];
// the entries that print figures with no acknowledgment dated by the EIA, and whose own text gives no date of the EIA's, say so in one sentence after the statement (pipeline/common/cite.py)
const eiaNotPrinted = 'The acknowledgment with a publication date that the EIA asks for is not yet printed with the figures of this entry, which name the publisher and the data year: no date that the EIA gives for it is recorded.';
const saysSo = ['eia-intl', 'eia-storage-capacity', 'eia-ng', 'eia-refinery-capacity'];
for (const id of eiaNine) {
  const e = registry.find((s) => s.id === id);
  assert.ok(e && e.publisher === 'U.S. Energy Information Administration', `${id} is an entry of the EIA`);
  assert.equal(e.licence, saysSo.includes(id) ? `${eiaStatement} ${eiaNotPrinted}` : eiaStatement, `${id}: the licence text is the EIA's statement as sca-rules quotes it${saysSo.includes(id) ? ', and the sentence that the acknowledgment is not yet printed' : ''}`);
  assert.ok(licenceAllows(e.licence) && licenceShort(e.licence) === 'Public domain', `${id}: the text states a permission`);
}
assert.deepEqual(registry.filter((s) => s.licence === 'Public domain (US Government)').map((s) => s.id), ['usda-psd'], 'only the USDA entry still says "Public domain (US Government)" with no page quoted');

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
// The Panama Canal Authority's pages and the Suez Canal Authority's pages, cited by dated sentences of the atlas and by links (pipeline/freight/passage_notices.json).
// No page read settles their reuse: the registry quotes the Authority's own sentences with the address and the day read, ends "(terms to be confirmed)", and calls
// nothing public domain, open, free to reuse, decided or accepted. No file of them is offered. The quotations are kept in
// pipeline/tests/fixtures/passage_notices_quotations.json and compared with the registry by pipeline/tests/test_passage_notices.py.
const noWord = (e, label) => assert.ok(!/public domain|\bopen\b|free to reuse|\bdecided\b|\baccepted\b/i.test(`${e.name} ${e.licence} ${e.update} ${e.access} ${e.use}`), `${label}: no text calls the pages public domain, open, free to reuse, decided or accepted`);

const pcaFiscal = registry.find((s) => s.id === 'pca-stats');
assert.ok(pcaFiscal && refused.includes('pca-stats'), 'pca-stats: no permission, so no file');
assert.equal(licenceAllows(pcaFiscal.licence), false);
assert.ok(!allowed.has('pca-stats'), 'pca-stats is not in the list of sources that may be downloaded');
assert.ok(pcaFiscal.licence.startsWith("The site's terms"), 'pca-stats: the text starts with the site\'s terms');
assert.ok(pcaFiscal.licence.trimEnd().endsWith('(terms to be confirmed)'), 'pca-stats: the text ends with "(terms to be confirmed)"');
assert.ok(pcaFiscal.licence.includes('https://pancanal.com/en/terms-of-use/, read on 25 November 2026'), 'pca-stats: the Terms of Use, with the day read');
assert.ok(pcaFiscal.licence.includes('copies no text of either page and offers no download'), 'pca-stats: says what the atlas does with the pages');
assert.ok(pcaFiscal.url === 'https://pancanal.com/en/panama-canal-reports-growth-in-transits-and-tonnage-in-fiscal-year-2026/', 'pca-stats: the address of the news release of fiscal year 2026');
noWord(pcaFiscal, 'pca-stats');

const pcaNotices = registry.find((s) => s.id === 'pca-notices');
assert.ok(pcaNotices && refused.includes('pca-notices'), 'pca-notices: no permission, so no file');
assert.equal(licenceAllows(pcaNotices.licence), false);
assert.ok(!allowed.has('pca-notices'), 'pca-notices is not in the list of sources that may be downloaded');
assert.ok(pcaNotices.licence.startsWith("The site's terms"), 'pca-notices: the text starts with the site\'s terms');
assert.ok(pcaNotices.licence.trimEnd().endsWith('(terms to be confirmed)'), 'pca-notices: the text ends with "(terms to be confirmed)"');
assert.ok(pcaNotices.licence.includes('You shall not copy, modify, distribute, transmit, display, publish, or create derivative works from the content without the prior written consent of the ACP.'), 'pca-notices: the Gatun Lake page\'s sentence, word for word');
assert.ok(pcaNotices.licence.includes('https://evtms-rpts.pancanal.com/eng/h2o/index.html, read on 1 December 2026'), 'pca-notices: the address of the Gatun Lake page and the day it was read');
assert.ok(pcaNotices.licence.includes('states no reuse terms'), 'pca-notices: the tolls page states no reuse terms');
noWord(pcaNotices, 'pca-notices');

const scaNotices = registry.find((s) => s.id === 'sca-notices');
assert.ok(scaNotices && refused.includes('sca-notices'), 'sca-notices: no permission, so no file');
assert.equal(licenceAllows(scaNotices.licence), false);
assert.ok(!allowed.has('sca-notices'), 'sca-notices is not in the list of sources that may be downloaded');
assert.ok(scaNotices.licence.startsWith('Suez Canal Authority'), 'sca-notices: the text starts with the publisher\'s name');
assert.ok(scaNotices.licence.trimEnd().endsWith('(terms to be confirmed)'), 'sca-notices: the text ends with "(terms to be confirmed)"');
assert.ok(scaNotices.licence.includes('"Copyright 2017 | All Right Reserved Suez Canal Authority"') && scaNotices.licence.includes('read on 1 December 2026'), 'sca-notices: the footer, as read, with the day');
assert.ok(scaNotices.licence.includes('no statement of reuse'), 'sca-notices: no statement of reuse on the pages read');
noWord(scaNotices, 'sca-notices');
assert.notEqual(licenceShort(pcaFiscal.licence), 'Public domain');
assert.notEqual(licenceShort(pcaNotices.licence), 'Public domain');
assert.notEqual(licenceShort(scaNotices.licence), 'Public domain');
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
// may carry a row whose own source (`s`) is census-exports. The estimate names it as an input only (the lanes' histSrc, a note; the lanes' wSrc, the statistic
// from which the shares of the customs districts are computed, which no file offered for download carries; the `customs` of a pairs table, the same statistic behind the
// port of a trade with no lane, named once for each side of the United States).
const census = registry.find((s) => s.id === 'census-exports');
assert.ok(census && /Public-Use Statement/.test(census.licence) && /citing-our-data|citation\.html/.test(census.licence) && /24 February 2026/.test(census.licence));
assert.ok(!/public domain|no copyright is claimed/i.test(census.licence), 'the Census licence text must not say public domain or that no copyright is claimed');
assert.equal(licenceShort(census.licence), 'U.S. Census Bureau Public-Use Statement');
const NAMED = new Set(['s', 'y', 'read']); // the source, its year and the month it was read
const named = (v) => !!v && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).every((k) => NAMED.has(k));
/** Whether the key `k` holds nothing but the name of a statistic that is an input of the atlas's own shares: no figure of it. */
const inputOnly = (k, v) =>
  (k === 'wSrc' && named(v)) || (k === 'customs' && !!v && typeof v === 'object' && !Array.isArray(v) && Object.entries(v).every(([side, x]) => (side === 'load' || side === 'discharge') && named(x)));
const own = [];
const walk = (v, where) => {
  if (Array.isArray(v)) v.forEach((x, i) => walk(x, `${where}[${i}]`));
  else if (v && typeof v === 'object') {
    for (const [k, x] of Object.entries(v)) {
      if (k === 's' && x === 'census-exports') own.push(where);
      else if (!inputOnly(k, x)) walk(x, `${where}.${k}`);
    }
  }
};
for (const [doc, found] of [
  [{ customs: { load: { s: 'census-exports', y: 2024, read: '2026-11' } } }, []],
  [{ customs: { load: { s: 'census-exports', y: 2024, kt: 3 } } }, ['f.customs.load']],
  [{ customs: { rows: { s: 'census-exports', y: 2024 } } }, ['f.customs.rows']],
  [{ customs: [{ s: 'census-exports' }] }, ['f.customs[0]']],
  [{ wSrc: { s: 'census-exports', y: 2024, read: '2026-11' } }, []],
  [{ wSrc: { s: 'census-exports', y: 2024, v: 3 } }, ['f.wSrc']],
  [{ rows: [{ s: 'census-exports', y: 2024 }] }, ['f.rows[0]']],
]) {
  walk(doc, 'f');
  assert.deepEqual(own.splice(0), found, `the name of the statistic alone passes, a figure beside it does not: ${JSON.stringify(doc)}`);
}
const files = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? files(path.join(d, e.name)) : e.name.endsWith('.json') ? [path.join(d, e.name)] : []));
for (const f of files(root)) {
  if (f === path.join(root, 'sources.json')) continue;
  walk(JSON.parse(fs.readFileSync(f, 'utf8')), path.relative(root, f));
}
assert.deepEqual(own, [], `a row of the site has the Census file as its own source: ${own.join(', ')}`);
// The Bureau's port file of the imports, under the same Statement: it is the own source of the name of a port in a lane file, and of nothing else. That entry holds the port's
// name, country, point and page, no quantity; the shares are the atlas's own (`s` "atlas", the file in their `inputs`; the lanes' wSrc, the pairs' customs).
const census6 = registry.find((s) => s.id === 'census-port-imports');
assert.ok(census6 && census6.licence.startsWith('U.S. Census Bureau Public-Use Statement') && /citation\.html/.test(census6.licence) && /publishes no row of the file and offers none for download/.test(census6.licence));
assert.ok(!/public domain|no copyright is claimed/i.test(census6.licence), 'the licence text of the port file must not say public domain or that no copyright is claimed');
const PORT_KEYS = new Set(['id', 'name', 'c', 'at', 'zone', 'basis', 's', 'url', 'read', 'unknown', 'as', 'river']);
/** The places where the port file is the own source of something that is not the entry of a port (or that holds more than a port's name, point and page). */
const portFileRows = (doc, name) => {
  const bad = [];
  const look = (v, where, port) => {
    if (Array.isArray(v)) return v.forEach((x, i) => look(x, `${where}[${i}]`, false));
    if (!v || typeof v !== 'object') return undefined;
    if (v.s === 'census-port-imports' && !(port && Object.keys(v).every((k) => PORT_KEYS.has(k)))) bad.push(where);
    for (const [k, x] of Object.entries(v)) if (!inputOnly(k, x)) look(x, `${where}.${k}`, /\.ports$/.test(where) || (port && k === 'as') || /\.as$/.test(where));
    return undefined;
  };
  look(doc, name, false);
  return bad;
};
for (const f of files(root)) {
  if (f === path.join(root, 'sources.json')) continue;
  assert.deepEqual(portFileRows(JSON.parse(fs.readFileSync(f, 'utf8')), path.relative(root, f)), [], 'the port file of the imports is the own source of the name of a port only');
}
const madePort = { name: 'Houston', c: 'USA', at: [-95, 29], s: 'census-port-imports', url: 'https://x.example', basis: 'measured', read: '2026-12' };
assert.deepEqual(portFileRows({ ports: { USHOU: madePort } }, 'f'), []);
assert.deepEqual(portFileRows({ ports: { USHOU: { ...madePort, s: 'x', as: { discharge: { s: 'census-port-imports', url: 'https://x.example' } } } } }, 'f'), []);
assert.deepEqual(portFileRows({ ports: { USHOU: { ...madePort, kt: 3 } } }, 'f'), ['f.ports.USHOU'], 'a quantity added to the entry of a port is found');
assert.deepEqual(portFileRows({ rows: [{ s: 'census-port-imports', kt: 3 }] }, 'f'), ['f.rows[0]'], 'a row of the file is found');
assert.deepEqual(portFileRows({ customs: { discharge: { s: 'census-port-imports', y: 2024, read: '2026-12' } } }, 'f'), [], 'the name of the statistic behind the port of a trade with no lane');
assert.deepEqual(portFileRows({ customs: { discharge: { s: 'census-port-imports', y: 2024, kt: 3 } } }, 'f'), ['f.customs.discharge'], 'a quantity beside it is found');
// The IMF's Primary Commodity Prices (uranium, cobalt, palladium, molybdenum): the IMF's terms of use for statistical data allow reuse with attribution, but the
// same page prohibits bulk download by automated technology without permission, asks written permission for copying "in any systematic way" and leaves the rights
// of third-party content to its owners, and the IMF's own documentation names Argus, Refinitiv, the London Metal Exchange and Nuexco among the sources. So the
// registry quotes what was read, the owner has not decided anything about these series, and no file of them is offered: the text ends "(terms to be confirmed)",
// which is what refuses it even though it names the IMF's terms (the pattern that gives IMF PortWatch its permission). The sentences are typed once, in
// pipeline/tests/fixtures/imf_terms_quotations.json, and compared with the registry by pipeline/tests/test_imf_pcps.py; here the registry is read against them.
const imf = registry.find((s) => s.id === 'imf-pcps');
assert.ok(imf && refused.includes('imf-pcps'), 'imf-pcps: no permission, so no file');
assert.equal(licenceAllows(imf.licence), false);
assert.ok(!allowed.has('imf-pcps'), 'imf-pcps is not in the list of sources that may be downloaded');
assert.ok(/^IMF terms of use for statistical data/.test(imf.licence), 'imf-pcps: the text starts with the IMF\'s name and its terms');
assert.ok(imf.licence.trimEnd().endsWith('(terms to be confirmed)'), 'imf-pcps: the text ends with "(terms to be confirmed)"');
const imfQuotes = JSON.parse(fs.readFileSync(path.join(root, '..', 'pipeline/tests/fixtures/imf_terms_quotations.json'), 'utf8'));
for (const page of Object.values(imfQuotes.pages)) {
  assert.ok(imf.licence.includes(page.address) || page.address.includes('commodity-prices'), `imf-pcps: the text names ${page.address}`);
}
for (const key of ['list', 'users_may', 'transformation', 'bulk', 'systematic', 'third_party']) {
  assert.ok(imf.licence.includes(imfQuotes.pages.terms.sentences[key]), `imf-pcps: the licence text holds the IMF's sentence ${key}`);
}
assert.ok(imf.licence.includes(imfQuotes.pages.technical_documentation.sentences.averaging), 'imf-pcps: the licence text holds the IMF\'s sentence on the monthly averaging');
assert.ok(imf.licence.includes('read on 1 December 2026'), 'imf-pcps: the day the pages were read');
assert.ok(!/public domain|open licen[cs]e|free to reuse/i.test(imf.licence), 'the IMF licence text must not say public domain, open or free to reuse');
assert.ok(!/decided|accepted/i.test(imf.licence), 'imf-pcps: nobody decided anything, pages were read');
assert.ok(/No decision of the owner names these series/.test(imf.licence));
assert.ok(!/request a month|twice|at most/.test(imf.access), 'imf-pcps: no count of requests is written while no job exists');
// a text that is no permission is never shortened to the name of the terms it quotes
assert.notEqual(licenceShort(imf.licence), 'IMF terms of use for statistical data');
assert.equal(licenceAllows(imf.licence.replace('(terms to be confirmed)', '')), true, 'only the closing words refuse the text; the sentence of the IMF itself would give the permission');
// PortWatch, which the owner decided on, stays a permission
for (const id of ['portwatch', 'portwatch-ports', 'portwatch-port-traffic']) assert.ok(allowed.has(id) && licenceAllows(registry.find((x) => x.id === id).licence), `${id} keeps its permission`);
// The two reserves tables of the Crude oil and Natural gas pages are read from Wikipedia's lists. The text of an article is CC BY-SA 4.0 (the entry `wikipedia`), but the figures
// of a column are its publisher's (OPEC's bulletin; the EIA's International Energy Statistics as the article cites it) and no page read gives that publisher's terms for them,
// so each text ends "(terms to be confirmed)", which refuses it although it names CC BY-SA 4.0: no CSV button and no figure on a static page. The sentences are the pages' own.
const reserves = {
  'wikipedia-reserves-oil': { revision: '1373322550', quoted: ['"2025 OPEC Annual Statistical Bulletin"', '"Excludes oil sands"', 'last edited 5 September 2026'] },
  'wikipedia-reserves-gas': { revision: '1367322361', quoted: ['"U.S. EIA (2021)"', '"International Energy Statistics". U.S. Energy Information Administration. Retrieved 17 January 2019.', 'last edited 2 August 2026', "The figures are the EIA's as the article gives them; the atlas has not taken them from an EIA file (the EIA file it uses holds no such series), so the EIA's own terms are not relied on here."] },
};
for (const [id, want] of Object.entries(reserves)) {
  const e = registry.find((x) => x.id === id);
  assert.ok(e, `${id} is in the registry`);
  assert.ok(!allowed.has(id) && refused.includes(id), `${id}: no permission, so no file`);
  assert.equal(licenceAllows(e.licence), false, `${id}: the text is no permission`);
  assert.equal(licenceAllows(e.licence.replace(/\(terms to be confirmed\)/g, '')), true, `${id}: only the closing words refuse the text (it names CC BY-SA 4.0 for the article's own text)`);
  assert.ok(e.licence.startsWith('The text of the article'), `${id}: the text starts with the article's own licence`);
  assert.ok(e.licence.trimEnd().endsWith('(terms to be confirmed)'), `${id}: the text ends with "(terms to be confirmed)"`);
  assert.ok(e.licence.includes(`Revision ${want.revision} of the article`) && e.url.endsWith(`oldid=${want.revision}`), `${id}: the revision read`);
  for (const q of want.quoted) assert.ok(e.licence.includes(q), `${id}: the text holds ${q}`);
  assert.ok(!/public domain|open licen[cs]e|free to reuse/i.test(e.licence), `${id}: the text must not say public domain, open or free to reuse`);
  assert.ok(!/decided|accepted/i.test(e.licence), `${id}: nobody decided anything in a page read`);
}
// Global Energy Monitor's LNG terminals workbook (Global Gas Infrastructure Tracker): the workbook's About sheet says it is distributed under CC BY 4.0, so the text is a permission
// and begins with it (a text that began with the sheet's "Copyright" would be refused by the rule). The sentences are those of the About sheet and of the licence page, typed once in the
// fixture and compared with the registry text; no name or address of a person is in the registry or the fixture.
const gem = registry.find((s) => s.id === 'gem-ggit-lng');
assert.ok(gem && allowed.has('gem-ggit-lng') && !refused.includes('gem-ggit-lng'), 'gem-ggit-lng: a permission, so a file may be offered');
assert.equal(licenceAllows(gem.licence), true);
assert.ok(gem.licence.startsWith('CC BY 4.0'), 'gem-ggit-lng: the text starts with the permission');
assert.ok(!gem.licence.startsWith('Copyright'), 'gem-ggit-lng: the text does not start with "Copyright"');
assert.equal(licenceShort(gem.licence), 'CC BY 4.0');
const gemQuotes = JSON.parse(fs.readFileSync(path.join(root, '..', 'pipeline/tests/fixtures/gem_lng_quotations.json'), 'utf8'));
for (const s of [...Object.values(gemQuotes.about_sheet.sentences), ...Object.values(gemQuotes.licence_page.sentences), gemQuotes.licence_page.address]) {
  assert.ok(gem.licence.includes(s), `gem-ggit-lng: the licence text holds ${s.slice(0, 60)}`);
}
assert.equal(gem.url, gemQuotes.project_page.address);
// none of the patterns that make a text no permission, and no e-mail address
// the opening words carry the permission for the rule: the sheet's own sentence spells the licence out and names no "CC BY"
assert.equal(licenceAllows(gem.licence.replace(/^CC BY 4\.0\./, '')), false, 'gem-ggit-lng: the opening words are what the rule reads as the permission');
assert.ok(!/@/.test(JSON.stringify(gem)), 'gem-ggit-lng: no e-mail address');
// The block "Customs districts of export" and the line of districts of the country page are estimates of the atlas made from the Census Bureau's and the EIA's
// data: the block offers no CSV, no download and no copy of the shares, and the new files store nothing in the browser. A static check of their source.
const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const code = (f) => fs.readFileSync(path.join(web, f), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:])\/\/.*$/gm, '$1');
/** What of a text brings in or calls a CSV or a download: an import from a csv module or of a csv name, or any use of one. */
const offersCsv = (text) => /\bimport\b[^;]*\bfrom\s+['"][^'"]*csv[^'"]*['"]/i.test(text) || /\b(CsvAction|downloadCsv|toCsv|blockCsv|rankedCsv)\b/.test(text) || /\bimport\b[^;]*\bcsv\b/i.test(text);
const storesInBrowser = (text) => /\b(localStorage|sessionStorage|indexedDB)\b/.test(text);
const splitLine = (() => {
  const t = code('src/components/views/CountryBlocks.tsx');
  const a = t.indexOf('function SplitLine');
  const b = t.indexOf('function FreightRow', a);
  assert.ok(a > 0 && b > a, 'the line of districts of the country page is found in CountryBlocks.tsx');
  return t.slice(a, b);
})();
assert.equal(offersCsv('import { CsvAction } from \'../CsvAction\';'), true, 'the check sees an import of CsvAction');
assert.equal(offersCsv('import { downloadCsv, toCsv } from \'../../lib/csv\';'), true, 'the check sees an import of the csv module');
assert.equal(offersCsv('const a = <CsvAction />;'), true, 'the check sees a call');
assert.equal(offersCsv('import { Section } from \'../ui\';'), false);
for (const [f, text] of [['LanePortSplit.tsx', code('src/components/views/LanePortSplit.tsx')], ['portSplit.ts', code('src/lib/portSplit.ts')], ['the line of districts of CountryBlocks.tsx', splitLine]]) {
  assert.equal(offersCsv(text), false, `${f}: no CsvAction, downloadCsv or csv module is imported or called (the block offers no file)`);
  assert.ok(!/\bdownload\b/i.test(text), `${f}: no download`);
}
for (const f of ['src/components/views/LanePortSplit.tsx', 'src/lib/portSplit.ts', 'src/styles/port-split.css']) assert.equal(storesInBrowser(code(f)), false, `${f}: nothing is stored in the browser`);
// mutation: the import of CsvAction added to the block (or to the line of the country page) is found
assert.equal(offersCsv(`${code('src/components/views/LanePortSplit.tsx')}\nimport { CsvAction } from '../CsvAction';`), true, 'the import added to LanePortSplit.tsx is found');
assert.equal(offersCsv(`${splitLine}\n<CsvAction rows={rows} />`), true, 'a CsvAction added to the line of districts is found');
assert.equal(storesInBrowser(`${code('src/components/views/LanePortSplit.tsx')}\nlocalStorage.getItem('a');`), true, 'a storage added to the block is found');
assert.equal(storesInBrowser(splitLine), false, 'the line of districts stores nothing in the browser');
assert.equal(storesInBrowser('localStorage.setItem("a", "b")'), true, 'the check sees a storage');
console.log('licence: all checks passed; no download for', refused.join(', '));
