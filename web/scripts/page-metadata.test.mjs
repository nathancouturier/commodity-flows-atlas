/**
 * The structured data of web/index.html (JSON-LD) is valid JSON and says only what the atlas can say of its data: it does not call the data
 * "Open data", it credits the daily prices to the EIA with Refinitiv as their source, it says that some terms are to be confirmed, and it offers
 * no download of the price series catalogue (the daily EIA prices are not offered as a file).
 *
 *     node web/scripts/page-metadata.test.mjs
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { canonicalOf } from './site-build.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.resolve(here, '../index.html'), 'utf8');
const blocks = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)].map((m) => m[1]);
assert.ok(blocks.length >= 1, 'the page holds a JSON-LD block');
const nodes = blocks.flatMap((b) => {
  const doc = JSON.parse(b); // a block that does not parse fails here
  return doc['@graph'] ?? [doc];
});
const dataset = nodes.find((n) => n['@type'] === 'Dataset');
assert.ok(dataset, 'the JSON-LD holds a Dataset');

const description = dataset.description;
assert.ok(!/open data/i.test(description), 'the description does not call the data "Open data"');
assert.ok(/^Data compiled for the atlas, as JSON files/.test(description), 'the description starts "Data compiled for the atlas, as JSON files"');
assert.ok(/monthly commodity prices \(World Bank\) and daily spot prices \(U\.S\. Energy Information Administration, which gives Refinitiv as their source\)/.test(description), 'the daily prices are the EIA\'s, with Refinitiv as their source');
assert.ok(!/monthly and daily commodity prices/.test(description), 'the monthly and the daily prices are not named together under "World Bank, EIA"');
assert.ok(/Licences are mixed/.test(description) && /terms of some sources are still to be confirmed \(see NOTICE\.md\)/.test(description), 'the description says that licences are mixed and that some terms are to be confirmed');

// the licence of the whole dataset is not a Creative Commons address: each third-party dataset keeps the licence of its source, and the terms of
// some are still to be confirmed, so the field points to the notice that says which is which (the address `usageInfo` gives)
const licences = [dataset.license].flat();
assert.ok(licences.length >= 1 && licences.every((l) => typeof l === 'string' && /^https:\/\//.test(l)), 'the Dataset has a licence address');
assert.ok(!licences.some((l) => /creativecommons\.org|\/publicdomain\//i.test(l)), 'the licence of the Dataset is not a Creative Commons address');
assert.deepEqual(licences, [dataset.usageInfo], 'the licence points to the notice that usageInfo gives');
assert.ok(/\/NOTICE\.md$/.test(dataset.license), 'the licence is the address of NOTICE.md');
assert.ok(!/public domain/i.test(description), 'the description does not say "public domain"');
assert.ok(!/open data/i.test(description), 'the description does not say "open data"');

const downloads = (dataset.distribution ?? []).map((d) => d.contentUrl);
assert.ok(downloads.length >= 1, 'the Dataset still lists its other downloads');
assert.ok(!downloads.some((u) => /\/data\/prices\//.test(u)), 'no download of the price series catalogue (data/prices/)');
for (const u of downloads) assert.ok(/\/data\/(commodities\/index|sources)\.json$/.test(u), `unexpected download ${u}`);

// the brand and the address of the site are read from this page by the build (the block before the script runs, the pages and the sitemap):
// they are one name and one address wherever the page gives them
const siteNameTag = html.match(/<meta\b[^>]*property="og:site_name"[^>]*>/);
assert.ok(siteNameTag && /content="[^"]+"/.test(siteNameTag[0]), 'the page has an og:site_name');
const canonical = canonicalOf(html); // the build's own reader of the public address
const ogUrl = /<meta property="og:url" content="([^"]+)"/.exec(html)?.[1];
const website = nodes.find((n) => n['@type'] === 'WebSite');
assert.ok(canonical && /^https:\/\/.+\/$/.test(canonical), 'the canonical address is an https address that ends with a slash');
assert.equal(ogUrl, canonical, 'og:url is the canonical address');
assert.equal(website?.url, canonical, 'the url of the JSON-LD WebSite node is the canonical address');

// every address of the public site written in the page (the social-card image, the structured data, the links) starts with that address, which is read
// above from the canonical link and typed nowhere in this test: an address of the same host, or of any other github.io site, that does not is a typo
const siteHost = new URL(canonical).host;
const written = [...html.matchAll(/https?:\/\/[^\s"'<>)\\]+/g)].map((m) => m[0]);
const ofTheSite = written.filter((a) => {
  const host = new URL(a).host;
  return host === siteHost || host.endsWith('.github.io');
});
assert.ok(ofTheSite.length >= 8, `the page writes the public address in at least eight places (found ${ofTheSite.length})`);
for (const a of ofTheSite) assert.ok(a.startsWith(canonical), `an address of the public site does not start with the canonical address: ${a}`);
for (const field of [/<meta property="og:image" content="([^"]+)"/, /<meta name="twitter:image" content="([^"]+)"/]) {
  assert.ok(ofTheSite.includes(field.exec(html)?.[1]), `${field} holds an address of the public site`);
}
// and the files they name are in the build: a social card or a download that is not under public/ is an address that leads nowhere
for (const a of new Set(ofTheSite.filter((x) => /\.[a-z0-9]+$/.test(x)))) {
  const file = path.resolve(here, '../public', decodeURIComponent(a.slice(canonical.length)));
  assert.ok(fs.existsSync(file), `${a} names a file that the build does not hold (${path.relative(path.resolve(here, '..'), file)})`);
}

// the title and the description say what the atlas is before any script runs: freight is named, no number is typed (nothing to keep in step
// with a count), no claim about the terms of the data ("free" could be read as "free to reuse"), and the three copies are one text
const brand = /content="([^"]+)"/.exec(siteNameTag[0])[1];
const title = /<title>([^<]*)<\/title>/.exec(html)?.[1];
assert.ok(title && title.startsWith(brand), 'the title begins with the og:site_name');
assert.match(title, /freight/i, 'the title names freight');
const metaTag = html.match(/<meta\b[^>]*name="description"[^>]*>/);
const metaDescription = /content="([^"]*)"/.exec(metaTag?.[0] ?? '')?.[1];
assert.ok(metaDescription, 'the page has a meta description');
assert.ok(metaDescription.length >= 50 && metaDescription.length <= 175, `the description is 50 to 175 characters (${metaDescription.length})`);
assert.match(metaDescription, /freight/i, 'the description names freight');
assert.match(metaDescription, /no live ship positions/i, 'the description says there are no live ship positions');
assert.doesNotMatch(metaDescription, /\d/, 'the description holds no digit');
assert.doesNotMatch(metaDescription, /\bfree\b/i, 'the description does not say "free"');
assert.doesNotMatch(title, /\d/, 'the title holds no digit');
assert.equal(website?.description, metaDescription, 'the WebSite description of the JSON-LD is the meta description');
const manifest = JSON.parse(fs.readFileSync(path.resolve(here, '../public/manifest.webmanifest'), 'utf8'));
assert.equal(manifest.description, metaDescription, 'the manifest says what the page says');
// the share cards are not part of this: the brand and "on one map" stay where they were
assert.equal(brand, 'Commodity Flows Atlas', 'og:site_name is still the brand');
assert.match(/<meta property="og:title" content="([^"]*)"/.exec(html)?.[1] ?? '', /on one map/, 'og:title still says "on one map"');
console.log('page metadata: all checks passed');
