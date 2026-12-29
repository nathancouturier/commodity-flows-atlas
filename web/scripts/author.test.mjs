/**
 * The author of the atlas: one constant (src/lib/links.ts) that the About window and the Controls panel print through one component, that the static pages,
 * their lists and the root page read without scripts print through one function, and that the page for a missing address, the structured data and the
 * licence, which are written by hand, repeat word for word.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { AUTHOR } from '../src/lib/links.ts';
import { applyIntro, builtBy, readTokens, TOKEN_NAMES } from './site-build.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');
const hrefs = AUTHOR.links.map((l) => l.href);

test('the author has a name and two https addresses, LinkedIn then GitHub', () => {
  assert.equal(AUTHOR.name, 'Nathan Couturier');
  assert.deepEqual(AUTHOR.links.map((l) => l.name), ['LinkedIn', 'GitHub']);
  assert.deepEqual(hrefs, ['https://www.linkedin.com/in/nathancouturier', 'https://github.com/nathancouturier']);
});

test('the About window prints the line in its footer, which every tab shows, and the Controls panel at its end', () => {
  const component = read('../src/components/BuiltBy.tsx');
  assert.match(component, /Built by <b>\{AUTHOR\.name\}<\/b>/);
  assert.match(component, /AUTHOR\.links\.map/, 'both addresses');
  const about = read('../src/components/AboutDialog.tsx');
  const foot = /<footer class="about-foot">([\s\S]*?)<\/footer>/.exec(about);
  assert.ok(foot && /<BuiltBy class="about-by" \/>/.test(foot[1]), 'in the footer of the window, outside the panel of the tab');
  assert.ok(about.indexOf('<footer class="about-foot">') > about.lastIndexOf('role="tabpanel"'), 'the footer is not inside a tab');
  assert.match(read('../src/components/SidePanel.tsx'), /<BuiltBy class="panel-by" \/>\s*<\/div>\s*<\/aside>/, 'the last line of the panel');
  // the name is typed in no component
  for (const f of fs.readdirSync(path.join(here, '../src/components'))) if (f.endsWith('.tsx')) assert.ok(!read(`../src/components/${f}`).includes(AUTHOR.name), `${f} types the name`);
});

test('the line of the static pages holds the name and the two addresses, and the root page without scripts ends its sentences with it', () => {
  const line = builtBy();
  assert.ok(line.includes(`Built by ${AUTHOR.name}: `));
  assert.deepEqual([...line.matchAll(/href="([^"]+)"/g)].map((m) => m[1]), hrefs);
  const tokens = readTokens(read('../src/styles/tokens.css'), TOKEN_NAMES);
  const out = applyIntro(read('../index.html'), { tokens });
  assert.equal(out.split(line).length, 2, 'once in the root page');
  assert.ok(/<noscript><div id="intro">[\s\S]*Built by/.test(out), 'inside the block a visitor without scripts reads');
  assert.match(read('./pages.mjs'), /function footerLines[\s\S]*?builtBy\(\)[\s\S]*?<\/footer>/, 'the footer of the pages and of the lists');
});

test('the page for a missing address, the structured data and the licence, written by hand, say the same', () => {
  const missing = read('../public/404.html');
  assert.ok(missing.includes(`Built by ${AUTHOR.name}: `));
  for (const l of AUTHOR.links) assert.ok(missing.includes(`<a href="${l.href}">${l.name}</a>`), `404.html links to ${l.name}`);
  const graph = JSON.parse(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/.exec(read('../index.html'))[1])['@graph'];
  const creator = graph.find((n) => n['@type'] === 'Dataset').creator;
  assert.deepEqual(creator, { '@type': 'Person', name: AUTHOR.name, url: hrefs[1], sameAs: hrefs });
  assert.match(read('../../LICENSE'), new RegExp(`^Copyright \\(c\\) \\d{4} ${AUTHOR.name}$`, 'm'));
});
