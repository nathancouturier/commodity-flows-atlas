/**
 * The keyboard section of the Guide (src/lib/guide.ts, section "keyboard"). The test scans every .ts and .tsx file under web/src for key handling, not
 * a list of files: a file that handles keys must be mapped, in KEY_FILES below, to the entries of the Guide that describe it, so a new key handler fails
 * the test until the Guide has said what it does. The key names each mapped file compares must all be listed by its entries, and every key an entry
 * lists must be compared by a file mapped to it, unless the entry is `native` (the browser or the map library gives those keys: the Year slider, the map).
 * An entry may be about any key (`anyKey`: any key ends a movement and is taken from nobody): it lists none, and a file mapped to it compares none.
 * A test shows that a key is described, not that the sentence is still true: what Escape closes, in which order, was tried in the browser case by case
 * when the sentences were written, and an order that changes in the source fails the case that reads it, as a reminder to try it again.
 * guide.ts imports nothing at run time, so Node runs it as it is; every other file is read as text.
 * What the test cannot see: the keys the browser gives to its own controls (the Year slider, a link, a button, a dropdown's summary) and the keys
 * the map library handles itself are stated by the Guide, tried in the browser, and are not verified against the library; a handler written in a
 * way the patterns below do not read (a key held in a variable, a comparison on `code`, a regular expression on the key) is not seen either.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { GUIDE, KEY_CAP } from '../src/lib/guide.ts';
import { breaks } from './text-rules.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.join(here, '..', 'src');
const stripComments = (src) => src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\{\/\*[\s\S]*?\*\/\}/g, '').replace(/(^|[^:'"`])\/\/[^\n]*/g, '$1');

// ------------------------------------------------------------------ the source files

/** Every .ts and .tsx file under a folder, by its path under it (with forward slashes), comments taken out. */
export function readSources(dir = SRC) {
  const out = {};
  for (const rel of fs.readdirSync(dir, { recursive: true })) {
    const r = String(rel).split(path.sep).join('/');
    if (!/\.tsx?$/.test(r) || !fs.statSync(path.join(dir, r)).isFile()) continue;
    out[r] = stripComments(fs.readFileSync(path.join(dir, r), 'utf8'));
  }
  return out;
}

/** What marks a file as one that handles keys: a listener of keydown, keyup or keypress (the name in any quotes, a template literal too), an `onKey...` prop, a KeyboardEvent, a range input. */
export const HANDLES_KEYS = /['"`]key(?:down|up|press)['"`]|onKey(?:Down|Up|Press)|KeyboardEvent|type=["']?range/i;

/** The text between the brace at `open` and its closing brace. */
function braceBody(src, open) {
  let depth = 0;
  for (let i = open; i < src.length; i++) {
    if (src[i] === '{') depth++;
    else if (src[i] === '}' && --depth === 0) return src.slice(open + 1, i);
  }
  return src.slice(open + 1);
}

/** A string literal in either quotes, its text in the group `k` (the one of the two quotes that was used). */
const STR = String.raw`(?:'(?<k1>[^']*)'|"(?<k2>[^"]*)")`;
const lit = (m) => m.groups.k1 ?? m.groups.k2;

/**
 * The key names a source compares an event's key with (a space is the Space key): `e.key === 'X'` (single or double quotes, and a method call on the
 * key such as `e.key.toLowerCase() === 'q'`), a bare `key !== 'X'`, `'X' === e.key`, a `case 'X':` of a `switch (e.key)` and a list that is asked for
 * the key, `['X', 'Y'].includes(e.key)`. The event may be called anything (`e`, `ev`, `event`): the pattern is the property `.key`. A switch on a
 * bare `key` is not read, since the name is also that of a sort key and a map key.
 */
export function comparedKeys(src) {
  const names = new Set();
  const add = (k) => names.add(k === ' ' ? 'Space' : k);
  for (const re of [
    new RegExp(String.raw`\.key(?:\.\w+\(\))?\s*[!=]==\s*${STR}`, 'g'),
    new RegExp(String.raw`\bkey(?:\.\w+\(\))?\s*[!=]==\s*${STR}`, 'g'),
    new RegExp(String.raw`${STR}\s*[!=]==\s*(?:\w+\.)?key(?:\.\w+\(\))?\b`, 'g'),
  ]) {
    for (const m of src.matchAll(re)) add(lit(m));
  }
  for (const m of src.matchAll(/switch\s*\(\s*\w+\.key(?:\.\w+\(\))?\s*\)\s*\{/g)) {
    for (const c of braceBody(src, m.index + m[0].length - 1).matchAll(new RegExp(String.raw`\bcase\s+${STR}\s*:`, 'g'))) add(lit(c));
  }
  for (const m of src.matchAll(new RegExp(String.raw`\[((?:\s*${STR.replace(/\?<k[12]>/g, '')}\s*,?)+)\s*\]\s*\.includes\(\s*\w+\.key(?:\.\w+\(\))?\s*\)`, 'g'))) {
    for (const k of m[1].matchAll(new RegExp(STR.replace(/\?<k[12]>/g, ''), 'g'))) add(k[1] ?? k[2]);
  }
  return names;
}

/**
 * The key names a file reacts to: the ones it compares, and, when it asks `isActKey`, the keys of the set that function tests (`ACT_KEYS` of
 * lib/announce.ts: the status line listens to them only to know that a choice was just made with the keyboard).
 */
export function keysOf(sources, f) {
  const src = sources[f] ?? '';
  const names = comparedKeys(src);
  if (/\bisActKey\(/.test(src)) {
    const set = /const ACT_KEYS = new Set\(\[([^\]]*)\]\)/.exec(sources['lib/announce.ts'] ?? '')?.[1] ?? '';
    for (const m of set.matchAll(/'([^']*)'/g)) names.add(m[1] === ' ' ? 'Space' : m[1]);
  }
  return names;
}

// ------------------------------------------------------------------ the map from files to entries

/**
 * The files that handle keys, each with the ids of the Guide entries that describe what its keys do. A file with a `keydown` handler, `onKeyDown`, a
 * `KeyboardEvent` or an input of type range is on this list or on ALLOWED, with the reason it needs no entry.
 */
export const KEY_FILES = {
  'App.tsx': ['key:escape', 'key:tab'],
  'components/Search.tsx': ['key:slash', 'key:search', 'key:escape', 'key:tab'],
  'components/AboutDialog.tsx': ['key:about-tabs', 'key:escape', 'key:tab'],
  'components/SidePanel.tsx': ['key:escape', 'key:sheet'],
  'components/DetailPanel.tsx': ['key:sheet'],
  'components/Status.tsx': ['key:status'],
  'lib/pageFocus.ts': ['key:page-focus'],
  'lib/playOnce.ts': ['key:moving'],
  'components/PriceDrawer.tsx': ['key:escape'],
  'components/PricePop.tsx': ['key:escape'],
  'components/Coverage.tsx': ['key:escape'],
  'components/Timeline.tsx': ['key:year'],
  'map/modules/chokepoints.ts': ['key:chokepoint'],
  'lib/markRules.ts': ['key:moving'],
};

/** Files that handle keys and need no entry: the file and the reason. */
export const ALLOWED = {};

/** Key names a mapped file compares that none of its entries lists: the file, the key and the reason. */
export const ALLOWED_KEYS = {};

const keyboard = GUIDE.find((s) => s.id === 'keyboard');
const entries = keyboard?.entries ?? [];
const byId = new Map(entries.map((e) => [e.id, e]));

/** Files that handle keys and are neither mapped nor allowed. */
export function unmapped(sources, keyFiles = KEY_FILES, allowed = ALLOWED) {
  return Object.keys(sources).filter((f) => HANDLES_KEYS.test(sources[f]) && !(f in keyFiles) && !(f in allowed));
}

/** Files mapped or allowed that do not handle keys any more, or are gone. */
export function stale(sources, keyFiles = KEY_FILES, allowed = ALLOWED) {
  return [...Object.keys(keyFiles), ...Object.keys(allowed)].filter((f) => !(f in sources) || !HANDLES_KEYS.test(sources[f]));
}

/** For each mapped file, the key names it compares that none of its entries lists. */
export function undeclared(sources, keyFiles = KEY_FILES, ents = byId, allowedKeys = ALLOWED_KEYS) {
  const out = [];
  for (const [f, ids] of Object.entries(keyFiles)) {
    const listed = new Set(ids.flatMap((id) => ents.get(id)?.keys ?? []));
    for (const k of keysOf(sources, f)) {
      if (!listed.has(k) && !allowedKeys[`${f} ${k}`]) out.push(`${f} compares ${JSON.stringify(k)}, which none of ${ids.join(', ')} lists in keys`);
    }
  }
  return out;
}

/** For each entry that is not native, the keys it lists that no file mapped to it compares; for a native entry, the keys a file mapped to it does compare. */
export function unheld(sources, keyFiles = KEY_FILES, ents = byId) {
  const out = [];
  for (const e of ents.values()) {
    const files = Object.entries(keyFiles).filter(([, ids]) => ids.includes(e.id)).map(([f]) => f);
    const held = new Set(files.flatMap((f) => [...keysOf(sources, f)]));
    for (const k of e.keys ?? []) {
      if (e.native && held.has(k)) out.push(`${e.id} is native but ${files.join(', ')} compares ${JSON.stringify(k)}`);
      if (!e.native && !held.has(k)) out.push(`${e.id} lists ${JSON.stringify(k)}, which no file mapped to it compares`);
    }
  }
  return out;
}

/** Entries that no file is mapped to and that are not native, and ids that a file is mapped to but the Guide lacks. */
export function unplaced(keyFiles = KEY_FILES, ents = byId) {
  const mapped = new Set(Object.values(keyFiles).flat());
  const out = [...ents.values()].filter((e) => !e.native && !mapped.has(e.id)).map((e) => `${e.id} is described by no file and is not native`);
  for (const [f, ids] of Object.entries(keyFiles)) for (const id of ids) if (!ents.has(id)) out.push(`${f} is mapped to ${id}, which the Guide lacks`);
  return out;
}

const sources = readSources();

test('every file of web/src that handles keys is mapped to its Guide entries, and every mapped file still handles keys', (t) => {
  assert.ok(Object.keys(sources).length > 50, 'the whole source folder was read');
  const found = Object.keys(sources).filter((f) => HANDLES_KEYS.test(sources[f]));
  t.diagnostic(`${found.length} files handle keys: ${found.join(', ')}`);
  assert.deepEqual(unmapped(sources), [], 'a file that handles keys is not in KEY_FILES: add the entry of the Guide that describes its keys to web/src/lib/guide.ts and map the file here');
  assert.deepEqual(stale(sources), [], 'a mapped file no longer handles keys or is gone: take it out of KEY_FILES');
  assert.deepEqual(Object.keys(ALLOWED), [], 'no file is allowed to handle keys without an entry');
  for (const [f, why] of Object.entries(ALLOWED)) assert.ok(why && why.length > 10, `${f} has its reason`);
  for (const [f, ids] of Object.entries(KEY_FILES)) assert.ok(ids.length > 0, `${f} is mapped to at least one entry`);
});

test('the checker sees what it is for: a new file with a key handler, a key an entry lacks, a key nobody holds, an entry with no file', () => {
  const madeFile = { ...sources, 'components/Newcomer.tsx': 'export const X = () => <div onKeyDown={() => 1} />;' };
  assert.deepEqual(unmapped(madeFile), ['components/Newcomer.tsx']);
  for (const trigger of [
    `el.addEventListener('keydown', f)`,
    `el.addEventListener("keydown", f)`,
    'function f(e: KeyboardEvent) {}',
    '<input type="range" />',
    `window.addEventListener('keyup', f)`,
    `window.addEventListener('keypress', f)`,
    'window.addEventListener(`keydown`, f)',
    '<div onKeyUp={f} />',
    '<div onKeyPress={f} />',
    '<div onkeyup={f} />',
  ]) {
    assert.deepEqual(unmapped({ 'a.tsx': trigger }), ['a.tsx'], trigger);
  }
  // keys read in the other ways a handler reads them
  const read = (s) => [...comparedKeys(s)].sort();
  assert.deepEqual(read(`switch (e.key) { case 'Home': go(); break; case ' ': stop(); case 'F2': { x(); } default: }`), ['F2', 'Home', 'Space'], 'the cases of a switch on the key');
  assert.deepEqual(read(`switch (ev.key) { case 'A': break; } switch (key) { case 'B': break; }`), ['A'], 'a switch on a bare key is a sort key, not read');
  assert.deepEqual(read(`if (['Delete', 'F2'].includes(e.key)) go();`), ['Delete', 'F2'], 'a list asked for the key');
  assert.deepEqual(read(`if (['Delete','F2'].includes(event.key)) go(); if (['X'].includes(ev.key)) stop();`), ['Delete', 'F2', 'X'], 'whatever the event is called');
  assert.deepEqual(read(`if ('Q' === e.key || 'W' !== key) go();`), ['Q', 'W'], 'the key on the right of the comparison');
  assert.deepEqual(read(`rows.filter((r) => ['a', 'b'].includes(r.id))`), [], 'a list asked for something else is not read');
  const upper = { ...sources, 'components/Search.tsx': `${sources['components/Search.tsx']}\nif (['Delete', 'F2'].includes(e.key)) go();` };
  assert.ok(undeclared(upper).some((p) => p.includes('"Delete"')), 'a list of keys in a mapped file');
  assert.deepEqual(unmapped({ 'a.tsx': 'const keydownCount = 1;' }), [], 'a word that only holds keydown is not a handler');
  assert.deepEqual(stale({ ...sources, 'components/Timeline.tsx': 'nothing here' }), ['components/Timeline.tsx']);
  assert.deepEqual(stale({}), Object.keys(KEY_FILES), 'a file that is gone is stale');
  const asks = { ...sources, 'lib/playOnce.ts': `${sources['lib/playOnce.ts']}\nif (e.key === 'F8') go();` };
  assert.ok(undeclared(asks).some((p) => p.includes('"F8"')), 'a file whose entry is about any key asks for one of them');
  const home = { ...sources, 'components/SidePanel.tsx': `${sources['components/SidePanel.tsx']}\nif (e.key === 'Home') go();` };
  assert.ok(undeclared(home).some((p) => p.includes('"Home"')), 'a Home that no entry of the file lists');
  const space = { ...sources, 'components/SidePanel.tsx': `${sources['components/SidePanel.tsx']}\nif (e.key === ' ') go();` };
  assert.ok(undeclared(space).some((p) => p.includes('"Space"')), 'a space is the Space key');
  const lone = { ...sources, 'components/Search.tsx': `${sources['components/Search.tsx']}\nif (key !== 'F1') go();` };
  assert.ok(undeclared(lone).some((p) => p.includes('"F1"')), 'a bare `key` is read too');
  const ghost = new Map(byId);
  ghost.set('key:slash', { ...byId.get('key:slash'), keys: ['/', 'F7'] });
  assert.ok(unheld(sources, KEY_FILES, ghost).some((p) => p.includes('"F7"')), 'a key no file compares');
  const bare = new Map(byId);
  bare.set('key:map', { ...byId.get('key:map'), native: false });
  assert.ok(unheld(sources, KEY_FILES, bare).length > 0, 'the map entry without native');
  const loud = new Map(byId);
  loud.set('key:year', { ...byId.get('key:year'), keys: ['Escape'] });
  const timelineAsks = { ...sources, 'components/Timeline.tsx': `${sources['components/Timeline.tsx']}\nif (e.key === 'Escape') go();` };
  assert.ok(unheld(timelineAsks, KEY_FILES, loud).some((p) => p.includes('is native but')), 'a native entry whose key a file compares');
  assert.ok(unplaced({ ...KEY_FILES, 'App.tsx': ['key:escape', 'key:nowhere'] }).some((p) => p.includes('key:nowhere')), 'an id the Guide lacks');
  const lonely = { ...KEY_FILES };
  delete lonely['map/modules/chokepoints.ts'];
  assert.ok(unplaced(lonely).some((p) => p.includes('key:chokepoint')), 'an entry no file is mapped to');
  // a spaced comparison and a comment are read as the source reads them
  assert.deepEqual([...comparedKeys(`if (e.key === 'A' || key!=='B' || ev.key==="C") {}`)].sort(), ['A', 'B', 'C'], 'either quotes');
  // a method call on the key, and a key between double quotes, in every form the reader knows
  assert.deepEqual([...comparedKeys(`if (e.key.toLowerCase() === 'q') go(); if (e.key === "F3") go(); if ('Z' === e.key.toLowerCase()) go();`)].sort(), ['F3', 'Z', 'q']);
  assert.deepEqual([...comparedKeys(`switch (e.key.toLowerCase()) { case "h": break; case 'j': break; } if (["k", 'l'].includes(e.key)) go();`)].sort(), ['h', 'j', 'k', 'l']);
  assert.deepEqual([...comparedKeys(`if (e.key.slice(0, 1) === 'x') go(); if (e.keyCode === 'y') go();`)], [], 'a call with arguments, and another property, are not read (the header says so)');
  // a file that asks isActKey reacts to the keys of the set in announce.ts, and to no other
  const act = { 'x.tsx': 'if (isActKey(e.key)) go();', 'lib/announce.ts': "const ACT_KEYS = new Set(['Enter', ' ', 'Escape']);" };
  assert.deepEqual([...keysOf(act, 'x.tsx')].sort(), ['Enter', 'Escape', 'Space']);
  assert.deepEqual([...keysOf({ 'x.tsx': 'go();', 'lib/announce.ts': act['lib/announce.ts'] }, 'x.tsx')], [], 'a file that does not ask is not given the set');
  const widened = { ...sources, 'lib/announce.ts': sources['lib/announce.ts'].replace("'Escape']);", "'Escape', 'F9']);") };
  assert.ok(undeclared(widened).some((p) => p.includes('"F9"')), 'a key added to the set that the status line listens to is found');
  const choosy = { ...sources, 'lib/markRules.ts': `${sources['lib/markRules.ts']}\nif (e.key === 'F8') go();` };
  assert.ok(undeclared(choosy).some((p) => p.includes('"F8"')), 'a file whose entry is about any key asks for one');
  assert.deepEqual([...comparedKeys(stripComments(`// if (e.key === 'Q')\nconst x = 1;`))], []);
});

test('the Guide has a keyboard section with the entries of the list, each with its keys, each covering itself', () => {
  assert.ok(keyboard, 'the section "keyboard" exists');
  assert.equal(GUIDE[GUIDE.length - 1].id, 'keyboard', 'it comes last');
  assert.deepEqual(
    entries.map((e) => e.id),
    ['key:slash', 'key:escape', 'key:search', 'key:about-tabs', 'key:sheet', 'key:chokepoint', 'key:year', 'key:map', 'key:tab', 'key:page-focus', 'key:status', 'key:moving'],
  );
  assert.deepEqual(entries.filter((e) => e.anyKey).map((e) => e.id), ['key:moving'], 'the one entry that is about any key');
  for (const e of entries) {
    assert.equal(e.covers, e.id, `${e.id} covers what its id says`);
    if (e.anyKey) {
      assert.ok(e.keys === undefined && !e.native && /\bAny key\b/.test(e.text), `${e.id} says that it is any key, and lists none`);
      continue;
    }
    assert.ok(Array.isArray(e.keys) && e.keys.length > 0, `${e.id} lists its keys`);
    assert.equal(new Set(e.keys).size, e.keys.length, `${e.id} lists a key once`);
    for (const k of e.keys) {
      assert.ok(/^(?:[A-Za-z]+|[^A-Za-z\s])$/.test(k), `${e.id}: ${JSON.stringify(k)} is a name a keydown event gives (the space bar is "Space")`);
    }
  }
  assert.deepEqual(entries.filter((e) => e.native).map((e) => e.id), ['key:year', 'key:map'], 'the keys the browser and the map give');
});

test('each file is mapped to entries that exist', () => {
  assert.deepEqual(unplaced(), []);
});

test('every key name a mapped file compares is listed by an entry it is mapped to', () => {
  assert.deepEqual(undeclared(sources), []);
  for (const f of Object.keys(ALLOWED_KEYS)) assert.ok(ALLOWED_KEYS[f].length > 10, `${f} has its reason`);
});

test('every key an entry lists is compared by a file mapped to it, unless the entry is native, and a native entry has no such file', () => {
  assert.deepEqual(unheld(sources), []);
});

test('every file that compares Escape is mapped to the Escape entry', () => {
  const escapers = Object.keys(sources).filter((f) => comparedKeys(sources[f]).has('Escape'));
  assert.ok(escapers.length >= 6, 'the files that close a layer were found');
  for (const f of escapers) assert.ok((KEY_FILES[f] ?? []).includes('key:escape'), `${f} compares Escape, so it is mapped to key:escape`);
  assert.ok(byId.get('key:escape').keys.includes('Escape'));
});

test('the two monthly blocks use the keys of the browser alone: the scan reads them, and a key handler written into them is found', () => {
  for (const f of ['components/MonthlyTrade.tsx', 'lib/monthlyTrade.ts']) {
    assert.ok(sources[f] && sources[f].length > 200, `${f} is among the files the scan reads`);
    assert.ok(!HANDLES_KEYS.test(sources[f]), `${f} handles no key: its buttons take Enter and Space from the browser`);
    assert.ok(!(f in KEY_FILES) && !(f in ALLOWED), `${f} is not mapped: it has no key of its own to describe`);
  }
  const made = { ...sources, 'components/MonthlyTrade.tsx': `${sources['components/MonthlyTrade.tsx']}\nconst x = <div onKeyDown={() => 1} />;` };
  assert.deepEqual(unmapped(made), ['components/MonthlyTrade.tsx']);
});

test('the "?" key is not handled anywhere, and no entry lists it', () => {
  for (const [f, src] of Object.entries(sources)) assert.ok(!/\bkey\s*[!=]==\s*'\?'/.test(src), `${f} does not compare the "?" key`);
  for (const e of entries) assert.ok(!e.keys?.includes('?'), `${e.id} does not list "?"`);
  assert.ok(!entries.some((e) => /\bthe question mark\b/i.test(e.text)), 'no sentence gives a key for the Guide');
});

// ------------------------------------------------------------------ the words

test('no sentence of the keyboard section tells the visitor what to do, and none holds a number or a count typed as a word', () => {
  for (const e of entries) {
    const parts = [['term', e.term], ['text', e.text], ...(e.steps ?? []).map((s, i) => [`step ${i + 1}`, s])];
    for (const [what, s] of parts) {
      assert.ok(s && s === s.trim() && !/\n/.test(s) && !/ {2}/.test(s), `${e.id} ${what}: one line, single spaces`);
      assert.deepEqual(breaks(s), [], `${e.id} ${what}: ${s}`);
      assert.ok(!/\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b/i.test(s), `${e.id} ${what}: a count typed as a word goes stale with the list it counts`);
    }
  }
  // the helper sees what it is for
  assert.ok(breaks('Press Escape to close it.').length > 0);
  assert.ok(breaks('Enter opens the result.').length > 0, 'a sentence may not start with Enter: the entries name the key after a few words');
  assert.deepEqual(breaks('With a result active, Enter opens it.'), []);
});

test('the entries describe what was seen: the skip links are the links of App.tsx, in its order, and the order of Escape follows the order of its handler', () => {
  const app = sources['App.tsx'];
  const links = [...app.matchAll(/<a\s+class="skip-link"[\s\S]*?\n\s*>\s*([^<>{}]+?)\s*<\/a>/g)].map((m) => m[1]);
  assert.equal(links.length, 2, 'the page has its two skip links');
  const tab = byId.get('key:tab').text;
  for (const l of links) assert.ok(tab.includes(`“${l}”`), `the Tab entry names the link “${l}”`);
  // the order of the page, as App.tsx writes it, and as the entry says it
  const jsx = ['skip-link', '<TopBar', '<SidePanel', '<DetailPanel', '<PriceDrawer', '<Timeline', 'href="#map"', '<MapView'];
  const at = jsx.map((s) => app.indexOf(s));
  assert.ok(at.every((n) => n >= 0) && at.every((n, i) => i === 0 || n > at[i - 1]), 'App.tsx still writes the skip link, the top bar, the Controls, the page, the drawers, the second skip link and the map in this order');
  const words = [`“${links[0]}”`, 'top bar', 'Controls', 'the page', 'price explorer', 'timeline', `“${links[1]}”`, 'the map', 'zoom buttons', 'Reset view', 'legend'];
  const pos = words.map((w) => tab.indexOf(w));
  assert.ok(pos.every((n) => n >= 0) && pos.every((n, i) => i === 0 || n > pos[i - 1]), 'the entry names them in that order');
  // Escape: what the handler of App.tsx tests first is what the entry closes first (the series picker comes before it, from the picker's own handler)
  const handler = app.slice(app.indexOf('function useEscape'));
  const order = ['priceDrawer.value', 'selection.value', 'historyOpen.value'].map((s) => handler.indexOf(s));
  assert.ok(order.every((n) => n >= 0) && order[0] < order[1] && order[1] < order[2], 'App.tsx closes the drawer, then the page, then the timeline');
  const anywhere = byId.get('key:escape').steps.find((s) => s.startsWith('Anywhere else'));
  assert.ok(anywhere, 'the step for the rest of the screen exists');
  const listed = /in this order: ([^.]+)\./.exec(anywhere)?.[1].split(', ');
  assert.deepEqual(listed, ['the series picker of the price explorer', 'its Options or notes window', 'the price board', 'the price explorer', 'the page', 'the History timeline'], 'the step names them in the order the handlers close them');
  const picker = sources['components/PriceDrawer.tsx'];
  assert.match(picker, /document\.addEventListener\('keydown', key, true\)/, 'the series picker closes from a capture handler of the document, so before the others');
  assert.match(picker, /e\.stopPropagation\(\)/, 'and stops the event there');
  // the Options and notes windows close the same way, so before the board, the explorer and the page; they come after the picker, which they leave the press to when both are open
  const window = sources['components/PricePop.tsx'];
  assert.match(window, /document\.addEventListener\('keydown', key, true\)/, 'a window closes from a capture handler of the document too');
  assert.match(window, /document\.querySelector\('\.pd-pop:not\(\.pdo-pop\)'\)\) return;\n\s+e\.stopPropagation\(\);\n\s+props\.onToggle\(false\);\n\s+button\.current\?\.focus\(\);/, 'it gives the focus back to its button, and leaves the press to the picker when that is open');
  assert.match(window, /e\.key !== 'Escape' \|\| e\.defaultPrevented \|\| holdsOwnEscape\(e\.target as Element\)/, 'and to a layer the focus is in');
  assert.match(picker, /useState<'options' \| 'notes' \| null>\(null\)/, 'one of the two at a time');
  assert.match(picker, /e\.key === 'Escape' && !e\.defaultPrevented && !holdsOwnEscape\(e\.target as Element\)\) \{\n\s+e\.preventDefault\(\);\n\s+e\.stopPropagation\(\);/, 'the picker leaves the press to such a layer too, and marks the press as taken, which these windows read (the picker is out of the DOM by the time its handler runs)');
  const openers = fs.readFileSync(path.join(SRC, 'lib', 'focusOpeners.ts'), 'utf8');
  assert.match(openers, /closest\?\.\('\.search, dialog\.about, details\.dd\[open\]'\)/, 'the layers that keep their own Escape: the Search, the About window, an open Controls dropdown');
  // the order of the steps: the board is closed by the drawer's own handler, the explorer next by App.tsx, which waits while the board is open
  const board = handler.slice(handler.indexOf('if (priceDrawer.value) {'), handler.indexOf('if (selection.value) {'));
  assert.match(board, /\.pd-board-open/, 'App.tsx leaves the explorer to the board while the board is open');
  assert.match(sources['components/Search.tsx'], /e\.key === 'Escape'[\s\S]{0,120}e\.stopPropagation\(\)/, 'the Search field keeps its Escape to itself');
  assert.match(sources['components/AboutDialog.tsx'], /e\.key !== 'Escape'\) return;[\s\S]{0,200}e\.stopPropagation\(\)/, 'the About window keeps its Escape to itself');
});

test('an Escape that a Controls dropdown or the price board has taken is not taken again, and the Guide says what then stays open', () => {
  // a dropdown folds on its own handler, which prevents the default; App.tsx and the drawer both honour that
  assert.match(sources['components/SidePanel.tsx'], /e\.key !== 'Escape' \|\| e\.defaultPrevented \|\| !open\) return;[\s\S]{0,300}e\.preventDefault\(\);/, 'the dropdown prevents the default of the Escape it takes');
  const app = sources['App.tsx'];
  assert.match(app.slice(app.indexOf('function useEscape')), /e\.key !== 'Escape' \|\| e\.defaultPrevented\) return;/, 'App.tsx honours an Escape already taken');
  const drawer = sources['components/PriceDrawer.tsx'];
  assert.match(drawer, /e\.key !== 'Escape' \|\| e\.defaultPrevented \|\| \(e\.target as HTMLElement\)\?\.closest\?\.\('\.pd-pop'\)\) return;/, 'the drawer honours an Escape already taken');
  // the board closes first: App.tsx leaves the drawer to the drawer's own handler, which closes the board and takes the press
  const handler = app.slice(app.indexOf('function useEscape'));
  const step = handler.slice(handler.indexOf('if (priceDrawer.value) {'), handler.indexOf('if (selection.value) {'));
  const board = step.indexOf(`document.querySelector('.pd.pd-board-open')) return;`);
  assert.ok(board >= 0 && board < step.indexOf('close()'), 'App.tsx returns, with the drawer open, while the board is open, before it closes the drawer');
  assert.match(drawer, /\$\{board \? ' pd-board-open' : ''\}/, 'the drawer sets the class that App.tsx reads');
  assert.match(drawer, /if \(boardOpen\.current\) \{\s*e\.preventDefault\(\);\s*setBoard\(false\);[^}]*\} else \{[^}]*e\.preventDefault\(\);\s*closePrices\(\);\s*restoreFocus\('prices'\);\s*\}/, 'the drawer closes the board and takes the press, or else takes the press and closes itself, giving the focus back');
  assert.match(drawer, /requestAnimationFrame\(\(\) => rootRef\.current\?\.querySelector<HTMLElement>\('\.pd-board-btn'\)\?\.focus\(\)\);/, 'and the focus returns to the button that opened the board');
  assert.match(drawer, /class="pd-add pd-board-btn" onClick=\{\(\) => setBoard\(true\)\}/, 'which is the button that opens it');
  // what the Guide says of the two cases
  const steps = byId.get('key:escape').steps;
  assert.ok(steps.some((s) => s.startsWith('In a Controls dropdown it folds that dropdown. A series picker, a window of the price explorer, the explorer itself or a page behind it stays open.')), 'the dropdown step');
  assert.ok(steps.some((s) => s.startsWith('Anywhere else') && s.includes('its Options or notes window, the price board, the price explorer, the page')), 'these windows and the board come before the explorer in the step for the rest of the screen');
});

test('the keys are drawn as caps and the Escape order as an ordered list, in the Guide of the About window, with no table', () => {
  const guide = stripComments(fs.readFileSync(path.join(SRC, 'components', 'AboutGuide.tsx'), 'utf8'));
  assert.ok(!/<table\b/.test(guide), 'no table');
  assert.match(guide, /<kbd key=\{k\}>\{KEY_CAP\[k\] \?\? k\}<\/kbd>/, 'each key is a kbd');
  assert.match(guide, /<ol class="guide-steps">/, 'the steps are an ordered list');
  assert.match(guide, /import \{[^}]*\bKEY_CAP\b[^}]*\} from '\.\.\/lib\/guide'/);
  const css = fs.readFileSync(path.join(SRC, 'styles', 'about.css'), 'utf8');
  assert.match(css, /\.about-body kbd\s*\{/, 'the caps have a style');
  assert.match(css, /\.guide-kbds\s*\{/);
  for (const k of Object.keys(KEY_CAP)) assert.ok(entries.some((e) => e.keys.includes(k)), `the cap of ${k} is used by an entry`);
});
