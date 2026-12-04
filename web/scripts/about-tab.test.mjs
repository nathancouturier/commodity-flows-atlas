/**
 * The About tab of the About window (src/components/AboutDialog.tsx, function AboutTabView): what comes first, that the sentences that
 * say where the freight is name things the interface has, and that no sentence of it tells the visitor what to do. The tab is read as text,
 * cut by function, the way the other tests of the window read it.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { INTRO } from '../src/lib/intro.ts';
import { scopeLine } from '../src/lib/scope.ts';
import { breaks } from './text-rules.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const about = read('../src/components/AboutDialog.tsx');

/** The text of a function, from its name to the next banner comment ("// ----") of the file. */
function fn(name) {
  const at = about.indexOf(`function ${name}`);
  assert.ok(at >= 0, `AboutDialog.tsx has ${name}`);
  const end = about.indexOf('// ---', at);
  return about.slice(at, end < 0 ? undefined : end);
}
const tab = fn('AboutTabView');

/** The words a piece of JSX prints: tags and expressions taken out, white space folded. */
const words = (jsx) => jsx.replace(/\{[^{}]*\}/g, ' ').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();

const between = (from, to) => {
  const a = tab.indexOf(from);
  const b = tab.indexOf(to);
  assert.ok(a >= 0 && b > a, `${from} comes before ${to}`);
  return tab.slice(a + from.length, b);
};

test('the tab opens on what the atlas is and puts the news after what it does not do', () => {
  const order = ['<h3>What the atlas is</h3>', '<h3>Who it is for</h3>', '<h3>What it does not do</h3>', '<WhatChanged', '<h3>Before you rely on it</h3>', '<h3>Credits</h3>'];
  const at = order.map((h) => tab.indexOf(h));
  at.forEach((n, i) => assert.ok(n >= 0, `${order[i]} is in the tab`));
  for (let i = 1; i < at.length; i++) assert.ok(at[i - 1] < at[i], `${order[i - 1]} comes before ${order[i]}`);
  assert.ok(tab.indexOf('about-release') > tab.indexOf('<h3>What it does not do</h3>'), 'the release line is under the headings that say what the atlas is');
  assert.ok(tab.indexOf('about-release') < tab.indexOf('<WhatChanged'), 'and goes with the news');
});

test('the identity, the line of counts and the sentence on where the freight is come in this order under "What the atlas is"', () => {
  const part = between('<h3>What the atlas is</h3>', '<h3>Who it is for</h3>');
  const identity = part.indexOf('<p>{INTRO}</p>');
  const counts = part.indexOf('{scope && <p>{scope}</p>}');
  const freight = part.indexOf('Freight is in the Controls panel');
  assert.ok(identity >= 0 && counts > identity && freight > counts, 'INTRO, then the counts, then the freight paragraph');
});

test('the part that says what the atlas is holds no digit: the counts are computed, never typed', () => {
  const part = between('<h3>What the atlas is</h3>', '<h3>Who it is for</h3>');
  assert.ok(!/\d/.test(part), `no digit in: ${part}`);
  assert.match(tab, /scopeLine\(\{/, 'the line is made by scopeLine');
});

test('the names of the freight paragraph are names the Controls panel has', () => {
  const paragraph = words(between('Freight is in', '<h3>Who it is for</h3>').replace(/^/, 'Freight is in'));
  const panel = read('../src/components/SidePanel.tsx');
  for (const name of ['Controls', 'Routes by vessel class', 'Route finder', 'Freight market now']) {
    assert.ok(paragraph.includes(name), `the paragraph names ${name}`);
    assert.ok(panel.includes(name), `SidePanel.tsx prints ${name}`);
  }
  // "Controls" is the button of the panel
  assert.ok(read('../src/components/TopBar.tsx').includes('Controls') || read('../src/components/SidePanel.tsx').includes('Controls'), 'a Controls button exists');
});

test('the Freight market now page is said to have a row just below the Routes by vessel class dropdown, on the Freight view, as the panel draws it', () => {
  const paragraph = words(between('Freight is in', '<h3>Who it is for</h3>').replace(/^/, 'Freight is in'));
  assert.match(paragraph, /On the Freight view, a row for the Freight market now page sits just below that dropdown\./);
  assert.ok(!/and, on the Freight view, the Freight market now page/.test(paragraph), 'the page is not said to be inside the dropdown');
  const panel = read('../src/components/SidePanel.tsx');
  assert.match(panel, /function FreightNowEntry/, 'the entry is a component of the panel');
  // the row follows the dropdown in the panel's body, and is a block of its own, not an item of the dropdown
  assert.match(panel, /<FreightSection \/>\s*<FreightNowEntry \/>/, 'the panel draws the row right after the freight dropdown');
  assert.match(panel, /name="Routes by vessel class"/, 'the dropdown the sentence names');
  const entry = panel.slice(panel.indexOf('function FreightNowEntry'), panel.indexOf('function', panel.indexOf('function FreightNowEntry') + 10));
  assert.ok(!/<Dropdown/.test(entry) && /family\.value !== 'freight'/.test(entry), 'a row outside the dropdown, shown on the Freight view');
});

test('a link of the About tab that selects another tab hands the focus to the selected tab, since the link goes with its panel', () => {
  // every link of the tab's panel that selects a tab goes through goToTab, none sets the signal on its own
  assert.ok(!/aboutTab\.value = '/.test(tab), 'AboutTabView sets no tab by itself');
  const links = [...tab.matchAll(/<button class="about-link" onClick=\{\(\) => goToTab\('(\w+)'\)\}>/g)].map((m) => m[1]);
  assert.deepEqual(links, ['guide', 'sources', 'notices'], 'the Guide link, the Sources link and the Notices link');
  const go = about.slice(about.indexOf('function goToTab'), about.indexOf('function Ext'));
  assert.match(go, /aboutTab\.value = id;/, 'it selects the tab');
  assert.match(go, /requestAnimationFrame\(\(\) => document\.getElementById\(`about-tab-\$\{id\}`\)\?\.focus\(\)\);/, 'and then focuses the tab element of that id');
  // the tab row names its buttons the same way
  assert.match(about, /id=\{`about-tab-\$\{t\.id\}`\}\s*role="tab"/, 'the tab buttons are about-tab-<id>');
  // the keyboard on the tab row already did this
  assert.match(about, /aboutTab\.value = TABS\[to\]\.id;\s*document\.getElementById\(`about-tab-\$\{TABS\[to\]\.id\}`\)\?\.focus\(\);/, 'the arrow keys of the tab row focus the tab they select');
});

test('the fourth "does not do" bullet says no freight rate is printed, with the calculator clause the Method tab has', () => {
  const list = between('<h3>What it does not do</h3>', '</ul>');
  const items = [...list.matchAll(/<li>([\s\S]*?)<\/li>/g)].map((m) => words(m[1]));
  assert.equal(items.length, 4, 'four bullets');
  const bullet = items[3];
  assert.match(bullet, /^No freight rates: the atlas prints no market rate per tonne or per day\./);
  const clause = 'The voyage calculator of a route page is a calculation on figures the visitor types';
  assert.ok(bullet.includes(clause), 'the calculator clause');
  assert.ok(fn('MethodTabView').replace(/\s+/g, ' ').includes(clause), 'the Method tab says the same');
  assert.ok(!/Baltic/i.test(bullet), 'the Baltic Exchange has its own bullet');
});

test('the three bullets and the audience line are as they were, but for the sentence on the prices, which says which series the weekly job reads and which statistics are yearly and which monthly', () => {
  const list = between('<h3>What it does not do</h3>', '</ul>');
  assert.ok(list.includes('<li>No live vessel positions and no AIS tracking.</li>'));
  assert.ok(list.includes('<li>No Baltic Exchange index values and no other paid data: the atlas uses free, public sources only.</li>'));
  assert.ok(list.includes('<li>No real-time prices. Price series are daily, monthly or annual; the weekly job reads the daily and monthly ones except the IMF&apos;s, which are read by hand. The yearly flows are customs data of 2024, published a year or more after the fact; the blocks of the latest months are the monthly statistics of single reporters, about two months old when they are published.</li>'));
  assert.ok(tab.includes('<p>Analysts, traders, shipbrokers, students and journalists who need a quick, sourced picture of a commodity, a country, a route or a chokepoint.</p>'));
});

test('no new sentence of the tab tells the visitor what to do', () => {
  const freight = words(between('Freight is in', '<h3>Who it is for</h3>').replace(/^/, 'Freight is in'));
  const bullet = words(between('<h3>What it does not do</h3>', '</ul>').match(/<li>(No freight rates[\s\S]*?)<\/li>/)[1]);
  assert.deepEqual(breaks(freight), [], 'the freight paragraph');
  assert.deepEqual(breaks(bullet), [], 'the fourth bullet');
  assert.deepEqual(breaks(INTRO), [], 'the identity sentence');
  assert.deepEqual(breaks(scopeLine({ release: 1, commodities: 5, routes: 5, vesselClasses: 5, chokepoints: 5, infrastructure: 5 }), { digits: true }), [], 'the counts');
  // the helper sees what it is for
  assert.ok(breaks('Click a route to open its page.').length > 0, 'a sentence starting with a verb is a violation');
  assert.ok(breaks('The panel says you can click.').length > 0, '"you" is a violation');
  assert.ok(breaks('The atlas holds 51 commodities.').length > 0, 'a standalone digit is a violation unless allowed');
  assert.deepEqual(breaks('Copper is mined as Cu and K2O is potash.'), [], 'the digit of a formula is not a number');
});

test('the identity sentence names the freight, says nothing numeric and ends with the sentence the window always had', () => {
  assert.ok(/\bfreight\b/.test(INTRO), 'it names freight');
  assert.ok(!/\d/.test(INTRO), 'no digit');
  assert.ok(INTRO.endsWith('Every figure shows its source and its year.'));
  assert.ok(INTRO.startsWith('Commodity Flows Atlas is '));
  assert.ok(!/\n/.test(INTRO), 'one line');
});

test('the window takes the sentence and the line of counts from their modules and types neither', () => {
  assert.match(about, /import \{ INTRO \} from '\.\.\/lib\/intro';/);
  assert.match(about, /import \{ scopeLine \} from '\.\.\/lib\/scope';/);
  assert.ok(!/is an interactive map of/.test(about), 'the identity sentence is not typed in the window');
  assert.ok(!/Every figure shows its source and its year/.test(about), 'nor its last sentence');
  assert.ok(!/\bholds\b[^.]*\bcommodities\b/.test(tab), 'nor the line of counts');
});

test('the tab asks for nothing the app does not already load, and keeps nothing', () => {
  // the three lists are the ones Search and the map load; the window adds no file of its own
  assert.match(tab, /loadRoutes\(\)/);
  assert.match(tab, /loadInfra\(\)/);
  assert.ok(!/\bload[A-Za-z]*\(\s*['"`]/.test(tab), 'no file named in the tab');
  assert.ok(!/localStorage|sessionStorage|indexedDB|document\.cookie/.test(tab));
  // an answer that arrives after the tab is gone is dropped, and a refusal leaves the number out
  assert.match(tab, /let live = true;/);
  assert.match(tab, /live = false;/);
  assert.match(tab, /\(r\) => live && setRoutes\(r\.length\),\s*\n\s*\(\) => undefined,/);
  assert.match(tab, /\(f\) => live && setAssets\(f\.length\),\s*\n\s*\(\) => undefined,/);
});

test('the tab list is About, Guide, then the tabs that were there; the tab itself changes none of them', () => {
  assert.match(about, /const TABS: \{ id: AboutTab; label: string \}\[\] = \[\s*\n\s*\{ id: 'about', label: 'About' \},\s*\n\s*\{ id: 'guide', label: 'Guide' \},\s*\n\s*\{ id: 'sources', label: 'Sources' \},/);
});

test('the year the About tab gives for the yearly flows is the base year of the monthly files, and the old sentence that called all trade statistics annual is gone', () => {
  const folder = path.join(here, '..', '..', 'data', 'freight', 'lanes-monthly');
  const index = JSON.parse(fs.readFileSync(path.join(folder, 'index.json'), 'utf8'));
  const bases = new Set(index.groups.map((g) => JSON.parse(fs.readFileSync(path.join(folder, `${g}.json`), 'utf8')).base));
  assert.equal(bases.size, 1, 'one base year in the monthly files');
  const year = /The yearly flows are customs data of (\d{4}), published a year or more after the fact; the blocks of the latest months are the monthly statistics of single reporters, about two months old when they are published\./.exec(tab);
  assert.ok(year, 'the sentence is in the tab');
  assert.equal(Number(year[1]), [...bases][0]);
  assert.ok(!/Trade statistics are annual/.test(about), 'no sentence calls every trade statistic annual');
});

test('the lead-in of the Data freshness tab names the monthly customs statistics beside the annual ones', () => {
  assert.ok(about.includes('the annual statistics and the monthly customs statistics every month (FAOSTAT and WNA about every 80 days).'));
});
