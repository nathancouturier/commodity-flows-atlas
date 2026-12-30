/**
 * Compares the static pages of a build with the app: for a sample of each kind of page (the first, the last, and two chosen from the sitemap's own list), it
 * opens the page from a built folder and the app at the address the page's "Open on the map" link gives, and fails when a figure of the page (an element with
 * `data-fact`) is not in the text of the app's page. The app's folded blocks are opened first. Both texts are compared in lower case with the spaces folded: the
 * app sets its labels in capitals with CSS and keeps a figure's units together with no-break spaces.
 *
 * What is compared depends on how the app prints that kind of figure (read from the path the page records in `data-fact`):
 *  - a key figure of a commodity, a speed, a fleet, a size band, a block of sentences: its value and its source line, as the page prints them (the app's source
 *    line of a share-alike page has no licence name in brackets, the page adds it: it is taken off before comparing);
 *  - a text of which the page says that a clause was taken out (it named a publisher the page does not reprint): each clause that the page kept, looked for by itself;
 *  - a row of a ranked table: the country and the value side by side, and the year. The app prints the source of a table once, in the table's heading and in the
 *    registry's short name, not on each row, so the page's line is not looked for;
 *  - a published flow of a passage: its value beside its label, and the app's own order of its source line (period first, then publisher);
 *  - the banner of a disruption: its text. The app credits it with a link, not with a line;
 *  - the notes of a route and the sentences of an event: the text, which the app prints in its Notes and What happened sections (the page adds the line "Text adapted
 *    from Wikipedia", which the app does not print: it is checked to be on a Wikipedia event only, and the source link is checked against the app's own);
 *  - the note of a country page on the cargoes that customs data probably count twice: the text, without the sentence that the page adds to it (the declarations are in the application);
 *  - the places a route joins: the region and each port, each looked for in the app's text;
 *  - a line of a country's profile (`country:<ISO3>:exports.<i>` and the like): the name beside the value, the share the app prints under it ("of world") and the
 *    year; what the line says of its table (the scope) and of what the tonnage measures, each looked for in the app's text. The app prints the profile's lines in
 *    its own sections, folded after eight: they are opened first. A country page must also print nothing the app puts in a block the page leaves out: the
 *    first company, operator, basket heading and balance note of the profile (read from the app's own data file) are looked for in the page's text and must not be there;
 *  - the first and the last year of a route's history: the app draws the chart and prints no value, so the year is looked for in the title of the chart's section and the
 *    value is read from the app's own data file of routes (the page's number must be the file's);
 *  - a route page must print no figure that the app prints from a Baltic definition or from the routing network: every key figure of the app's route page whose source is
 *    `baltic`, `baltic-circulars`, `simandou-news` or `eurostat-searoute`, and its laden days, is looked for in the page's text and must not be there; and so is the
 *    wording of the definition's duration, status and index lines. The pages of the lists are not compared with the app: each of their links is opened and must answer.
 *
 * Run by hand, not by CI (it needs a browser: Playwright is not a dependency of the project, `require('playwright')` has to resolve), after a build:
 *
 *     node web/scripts/serve-dist.cjs <built folder> 5525 &
 *     BASE=http://127.0.0.1:5525/ node web/scripts/pages-vs-app.cjs [shots folder]
 *
 * The sample comes from `sitemap.xml` of the served folder and the values from the pages themselves: nothing is typed here. With a folder argument it saves
 * a screenshot of each page and of the app at 1440x900. `EXTRA` is a comma-separated list of other pages to compare (`route/c10-14/,event/libya-civil-war-2011/`): the
 * sample by position does not reach a stand-in trace or a discontinued route by itself; `ONLY` replaces the whole sample by the pages it lists. Exit code 1 when a figure of a page is not in the app.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.env.BASE || 'http://127.0.0.1:5525/';
const SHOTS = process.argv[2];
const norm = (s) => s.replace(/[\s ]+/g, ' ').trim().toLowerCase();
/** The page's source line as the app prints it: without the licence short name of a share-alike source in brackets. */
const noLicence = (s) => s.replace(/\s*\((?:CC BY-SA|CC BY|ODbL)[^)]*\)/g, '');
/** True when `b` follows `a` within `gap` characters. */
const near = (text, a, b, gap = 90) => {
  for (let i = text.indexOf(a); i >= 0; i = text.indexOf(a, i + 1)) if (text.slice(i + a.length, i + a.length + gap).includes(b)) return true;
  return false;
};
/** How the app prints the figure a path names. */
const kindOf = (fact) =>
  /^route:[^:]+:(?:from|to)$/.test(fact)
    ? 'places'
    : /^route:[^:]+:history\.\d+$/.test(fact)
      ? 'history'
      : /^country:[^:]+:(?:exports|imports|production)\.(?:\d+|more)$/.test(fact)
        ? 'country'
        : /^route:[^:]+:(?:shareCommodity|shareClass|shares\.\d+\.f)$/.test(fact)
        ? 'line'
        : /^route:[^:]+:(?:notes|cargoNote)$|^event:[^:]+:(?:summary|impact|checked)$/.test(fact)
          ? 'prose'
          : /^country:[^:]+:twice$/.test(fact)
          ? 'twice'
          : /^(?:event|chokepoint):[^:]+:credit$/.test(fact)
            ? 'credit'
            : /:summary\./.test(fact) ? 'tile' : /\.rows\.\d+$/.test(fact) ? 'row' : /:shares\.\d+\.f$/.test(fact) ? 'flow' : /^alert:/.test(fact) ? 'banner' : 'line';

/** The sample of a kind: the first, the last and the pages a third and two thirds of the way through the list ordered by address (read from the sitemap). */
function sample(urls) {
  const sorted = [...urls].sort();
  const pick = [urls[0], urls[urls.length - 1], sorted[Math.floor(sorted.length / 3)], sorted[Math.floor((2 * sorted.length) / 3)]];
  return [...new Set(pick)];
}

async function settled(page, selector) {
  let last = -1;
  let same = 0;
  const t0 = Date.now();
  while (Date.now() - t0 < 45000) {
    const n = await page.evaluate((sel) => (document.querySelector(sel)?.innerText ?? '').length, selector);
    same = n === last && n > 0 ? same + 1 : 0;
    if (same >= 4) return;
    last = n;
    await page.waitForTimeout(600);
  }
}

(async () => {
  const sitemap = await (await fetch(`${BASE}sitemap.xml`)).text();
  const locs = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
  const base = locs[0];
  const kinds = {};
  const lists = [];
  for (const loc of locs.slice(1)) {
    const rel = loc.slice(base.length);
    // `routes/`, `countries/` and `events/` are lists: no page of the app stands for them
    if (/^[a-z-]+\/$/.test(rel)) lists.push(rel);
    else (kinds[rel.split('/')[0]] ??= []).push(rel);
  }
  const counts = Object.fromEntries(Object.entries(kinds).map(([k, v]) => [k, v.length]));
  const extra = (process.env.EXTRA ?? '').split(',').map((x) => x.trim()).filter(Boolean);
  for (const rel of extra) if (!(kinds[rel.split('/')[0]] ?? []).includes(rel)) (kinds[rel.split('/')[0]] ??= []).push(rel);
  // ONLY restricts the run to the listed pages (to check the comparison on a page made wrong on purpose)
  const only = (process.env.ONLY ?? '').split(',').map((x) => x.trim()).filter(Boolean);
  if (only.length) {
    for (const k of Object.keys(kinds)) delete kinds[k];
    lists.length = 0;
    for (const rel of only) (kinds[rel.split('/')[0]] ??= []).push(rel);
  }
  // what to look for of a text: the text, or, when the page says that a clause was taken out, each clause it kept (the app prints the one that stood between them)
  const { clausesOf, CLAUSE_TAKEN } = await import('../src/lib/pageFacts.ts');
  const partsOf = (t, taken = t.includes(CLAUSE_TAKEN)) => (taken ? clausesOf(t.replace(CLAUSE_TAKEN, '').trim()).map((c) => norm(c.text).replace(/\.$/, '')) : [norm(t)]);
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const failures = [];
  let figures = 0;
  let pages = 0;
  for (const [kind, list] of Object.entries(kinds)) {
    for (const rel of [...new Set([...sample(list), ...extra.filter((x) => x.split('/')[0] === kind)])]) {
      const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
      await ctx.route(/github\.com/, (r) => r.abort());
      const page = await ctx.newPage();
      const errors = [];
      page.on('pageerror', (e) => errors.push(e.message));
      await page.goto(`${BASE}${rel}`, { waitUntil: 'load' });
      const facts = await page.evaluate(() =>
        [...document.querySelectorAll('[data-fact]')].map((e) => ({
          fact: e.getAttribute('data-fact'),
          label: (e.querySelector('dt, .l')?.textContent ?? '').trim(),
          value: e.querySelector('.v')?.textContent ?? '',
          source: e.querySelector('.s')?.textContent ?? '',
          note: e.querySelector('.n')?.textContent ?? '',
        })),
      );
      const open = await page.evaluate(() => [...document.querySelectorAll('a')].find((a) => a.textContent.trim() === 'Open on the map')?.getAttribute('href'));
      const pageText = norm(await page.evaluate(() => document.body.innerText));
      const lede = await page.evaluate(() => document.querySelector('.lede')?.textContent ?? '');
      // the line under a passage's summary: the pages it rests on, as the app prints them under it
      const ledeSource = await page.evaluate(() => document.querySelector('.lede + .srcl')?.textContent ?? '');
      const sourceHrefs = await page.evaluate(() => [...document.querySelectorAll('.srcl a')].map((a) => a.getAttribute('href')));
      const h1 = await page.evaluate(() => document.querySelector('h1')?.textContent ?? '');
      const scrollW = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
      if (SHOTS) {
        fs.mkdirSync(SHOTS, { recursive: true });
        await page.screenshot({ path: path.join(SHOTS, `${kind}-${rel.split('/')[1]}-page-1440.png`), fullPage: true });
      }
      const app = await ctx.newPage();
      app.on('pageerror', (e) => errors.push(`app: ${e.message}`));
      await app.goto(new URL(open, `${BASE}${rel}`).href, { waitUntil: 'load' });
      await app.waitForSelector('.detail-title', { timeout: 45000 });
      const routesData = rel.startsWith('route/') ? await app.evaluate(() => fetch('data/freight/routes.json').then((r) => r.json())) : null;
      await settled(app, '#app');
      // open what the app folds
      await app.evaluate(() => document.querySelectorAll('.panel-scroll [aria-expanded="false"], .panel-scroll details:not([open]) > summary').forEach((b) => b.click()));
      await settled(app, '#app');
      const text = norm(await app.evaluate(() => document.querySelector('#app').innerText));
      const title = norm(await app.evaluate(() => document.querySelector('.detail-title')?.innerText ?? ''));
      // what the app prints from a Baltic definition or from the routing network, to look for on the page
      const fromDefinition = rel.startsWith('route/')
        ? await app.evaluate(() => {
            const out = [];
            for (const k of document.querySelectorAll('.kpi')) {
              const label = k.querySelector('.kpi-label')?.textContent ?? '';
              const src = k.getAttribute('data-src') ?? '';
              if (/^(?:baltic|simandou-news|eurostat-searoute)/.test(src) || /^(?:Laden days|Distance|Duration as defined|Standard parcel|Vessel size)/.test(label)) out.push({ label, value: k.querySelector('.kpi-value')?.textContent ?? '' });
            }
            for (const r of document.querySelectorAll('.ft-row.ft-wide')) {
              const k = r.querySelector('.ft-k')?.textContent ?? '';
              if (/^(?:Duration|Status|Index)$/.test(k)) out.push({ label: `Baltic definition, ${k}`, value: r.lastElementChild?.textContent ?? '' });
            }
            return out;
          })
        : [];
      if (SHOTS) await app.screenshot({ path: path.join(SHOTS, `${kind}-${rel.split('/')[1]}-app-1440.png`) });
      const missing = [];
      for (const d of fromDefinition) {
        const v = norm(d.value);
        // a value of the definition on the page: a figure of the Baltic Exchange or of the routing network that the page must not print
        if (v.length >= 3 && /\d/.test(v) && pageText.includes(v)) missing.push(`LEAK: "${d.label}: ${d.value.slice(0, 60)}" is printed on the page`);
      }
      if (rel.startsWith('country/')) {
        const iso = /#sel=country:([A-Z]{3})/.exec(open ?? '')?.[1];
        const profile = iso ? await app.evaluate((c) => fetch(`data/countries/profiles/${c}.json`).then((r) => r.json()), iso) : null;
        const strings = { company: profile?.companies?.[0]?.name, operator: profile?.operators?.[0]?.name, 'balance note': profile?.balance?.[0]?.net?.n, 'freight note': profile?.freight?.note };
        // as a whole word or phrase: a short company name is inside "equivalent"
        const whole = (t) => new RegExp(`(?<![\\p{L}\\p{N}])${norm(t).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}\\p{N}])`, 'u').test(pageText);
        for (const [what, t] of Object.entries(strings)) if (t && norm(t).length >= 3 && whole(t)) missing.push(`LEAK: the ${what} "${t.slice(0, 60)}" is printed on the page`);
        if (!(profile && !profile.none)) missing.push(`no profile of ${iso} in the app's data`);
        // the page has no heading of a block the app has and the page leaves out
        if (/\b(?:companies headquartered|operators|main infrastructure|largest|basket)\b/i.test(pageText)) missing.push('LEAK: a heading of a block the page leaves out');
      }
      if (rel.startsWith('passage/') && ledeSource) {
        if (!text.includes(norm(lede))) missing.push(`the summary "${lede.slice(0, 60)}" is not in the app`);
        if (!text.includes(norm(noLicence(ledeSource)))) missing.push(`the line under the summary "${noLicence(ledeSource).slice(0, 120)}" is not in the app`);
      }
      if (rel.startsWith('event/')) {
        if (!text.includes(norm(lede))) missing.push(`the dates "${lede}" are not in the app`);
        const appHrefs = await app.evaluate(() => [...document.querySelectorAll('.src-line a')].map((a) => a.getAttribute('href')));
        for (const h of sourceHrefs) if (!appHrefs.includes(h)) missing.push(`the source link ${h} is not one of the app's`);
        if (!sourceHrefs.length) missing.push('no source link');
      }
      for (const f of facts) {
        figures++;
        const value = norm(f.value);
        const source = norm(noLicence(f.source));
        const kind = kindOf(f.fact);
        const [publisher, year] = source.split(' · ');
        if (kind === 'places') {
          // "Brazil (Tubarao) · Tubarao, Santos": the region, then the ports as the app joins them, a comma and a space
          const [region, ...ports] = f.value.split(' · ');
          if (!text.includes(norm(region))) missing.push(`${f.fact}: the region "${region}" is not in the app`);
          if (ports.length && !text.includes(norm(ports.join(' · ')))) missing.push(`${f.fact}: the ports "${ports.join(' · ')}" are not in the app as the page writes them`);
        } else if (kind === 'history') {
          const r = routesData.find((x) => x.id === f.fact.split(':')[1]);
          const i = Number(/history\.(\d+)$/.exec(f.fact)[1]);
          const h = r?.history?.[i];
          if (!h) missing.push(`${f.fact}: no such year in the app's data`);
          else {
            if (!f.label.includes(String(h.y))) missing.push(`${f.fact}: the label "${f.label}" is not the year ${h.y} of the data`);
            if (!text.includes(`${r.history[0].y}–${r.history[r.history.length - 1].y}`)) missing.push(`${f.fact}: the app's chart does not span ${r.history[0].y}–${r.history[r.history.length - 1].y}`);
          }
        } else if (kind === 'prose') {
          if (!text.includes(value)) missing.push(`${f.fact}: the text "${f.value.slice(0, 80)}" is not in the app`);
        } else if (kind === 'twice') {
          // the note above a country's lists; the page adds a sentence that says where the declarations are
          const said = f.value.replace(/ The declarations that this rests on are in the application\.$/, '');
          if (said === f.value || !text.includes(norm(said))) missing.push(`${f.fact}: the text "${said.slice(0, 80)}" is not in the app, or the page does not say where its figures are`);
        } else if (kind === 'credit') {
          // an event's source is a link to the article; a passage's summary rests on pages the app names under it ("Wikipedia, Cape Horn")
          const grounded = f.fact.startsWith('chokepoint:') ? text.includes('wikipedia, ') : sourceHrefs.some((h) => /^https:\/\/en\.wikipedia\.org\//.test(h));
          if (!/^Text adapted from Wikipedia/.test(f.value) || !grounded) missing.push(`${f.fact}: a credit to Wikipedia on a page whose source is not a Wikipedia article`);
        } else if (kind === 'row') {
          if (!near(text, norm(f.label), value)) missing.push(`${f.fact}: "${f.label}" with "${f.value}" is not in the app`);
          if (!text.includes(year)) missing.push(`${f.fact}: the year ${year} is not in the app`);
        } else if (kind === 'country' && f.fact.endsWith('.more')) {
          // the closing line of a list that goes on: the number of lines the app's own heading of the list gives, and the link into the app
          const n = /holds (\d+) lines there\.$/.exec(f.value)?.[1];
          const heading = { exports: 'exports', imports: 'imports', production: 'production, share of world' }[f.fact.split(':')[2].split('.')[0]];
          if (!n || !text.includes(`${heading} ${n}`)) missing.push(`${f.fact}: the app's heading "${heading}" does not give ${n} lines`);
        } else if (kind === 'country' && f.value === 'Figure not reprinted on this page') {
          // a line kept by its name: the name is in the app, and the page prints no source, no share and no note
          if (!text.includes(norm(f.label))) missing.push(`${f.fact}: the name "${f.label}" is not in the app`);
          if (f.source || f.note) missing.push(`LEAK: ${f.fact} prints a source or a note beside a figure it does not reprint`);
        } else if (kind === 'country') {
          // the name beside the value, the share under it and the year; the table's scope and what the tonnage measures; the method of an estimate (the app's text, with the pointer to its Notes section taken off)
          if (!near(text, norm(f.label), value, 200)) missing.push(`${f.fact}: "${f.label}" with "${f.value}" is not in the app`);
          const [head, ...method] = f.note.split(/(?<!\b(?:incl|excl))\. /); // a basis may hold an abbreviation ("incl. lignite")
          // what follows the first words of the note: the method of an estimate, the line's own note, the warning of its table (the app joins them with a full stop after a text that may end with one: the page does not print the second)
          // the page drops the app's pointers to places it does not have, and says in one sentence that a clause naming another publisher's figure was taken out
          const said = method.filter((m) => !/^One clause of this note cites a figure of another publisher and is not reprinted here\.?$/.test(m));
          const pointers = (t) => t.replace(/\s*\((?:see the notes(?: of the page| on the commodity page)?|method in the About window)\)/gi, '').replace(/[,;]? see the notes (?:of the page|on the commodity page)(?=[).;,]|$)/gi, '');
          const shown = pointers(text).replace(/\.\. /g, '. ');
          if (said.length && !partsOf(said.join('. '), said.length < method.length).every((t) => shown.includes(t))) missing.push(`${f.fact}: the words under the line "${said.join('. ').slice(0, 80)}" are not in the app`);
          const [share, ...rest] = head.split(' · ');
          if (!near(text, norm(f.label), norm(share), 300)) missing.push(`${f.fact}: "${f.label}" with "${share}" is not in the app`);
          if (!near(text, norm(f.label), year, 400)) missing.push(`${f.fact}: the year ${year} beside "${f.label}" is not in the app`);
          for (const part of rest) if (!/^Atlas (?:estimate|conversion)$/.test(part) && !near(text, norm(f.label), norm(part), 500)) missing.push(`${f.fact}: "${part}" beside "${f.label}" is not in the app`);
        } else if (kind === 'flow') {
          if (!near(text, norm(f.label), value, 400)) missing.push(`${f.fact}: "${f.label}" with "${f.value}" is not in the app`);
          if (!text.includes(`${year} · ${publisher}`)) missing.push(`${f.fact}: "${year} · ${publisher}" is not in the app`);
        } else if (kind === 'banner') {
          if (!text.includes(value)) missing.push(`${f.fact}: the text "${f.value.slice(0, 80)}" is not in the app`);
        } else {
          if (!partsOf(f.value).every((t) => text.includes(t))) missing.push(`${f.fact}: value "${f.value.slice(0, 80)}" is not in the app`);
          if (!text.includes(source)) missing.push(`${f.fact}: source line "${noLicence(f.source).slice(0, 100)}" is not in the app`);
        }
      }
      // a benchmark's page puts its code in front of its name; the app prints the code in a badge beside the heading
      if (title !== norm(h1) && !(rel.startsWith('route/') && norm(h1).endsWith(` · ${title}`) && text.includes(norm(h1).split(' · ')[0]))) missing.push(`heading "${h1}" is "${title}" in the app`);
      if (scrollW[0] > scrollW[1]) missing.push(`the page scrolls sideways at 1440 (${scrollW.join(' > ')})`);
      pages++;
      console.log(`${missing.length ? 'FAIL' : 'ok  '} ${rel} (${facts.length} figures) -> ${open}${errors.length ? ` [errors: ${errors.join('; ')}]` : ''}`);
      for (const m of missing) {
        console.log(`       ${m}`);
        failures.push(`${rel}: ${m}`);
      }
      await ctx.close();
    }
  }
  // the lists: each link is opened and must answer
  for (const rel of lists) {
    const html = await (await fetch(`${BASE}${rel}`)).text();
    const hrefs = [...html.matchAll(/<li><a href="([^"]*)">/g)].map((m) => m[1]);
    const dead = [];
    for (const h of hrefs) if (!(await fetch(new URL(h, `${BASE}${rel}`))).ok) dead.push(h);
    const n = counts[{ 'routes/': 'route', 'events/': 'event', 'countries/': 'country' }[rel] ?? ''];
    if (n && hrefs.length !== n) dead.push(`${hrefs.length} links for ${n} pages of the sitemap`);
    console.log(`${dead.length ? 'FAIL' : 'ok  '} ${rel} (${hrefs.length} links)`);
    for (const d of dead) failures.push(`${rel}: ${d}`);
  }
  await browser.close();
  console.log(`${pages} pages, ${figures} figures compared, ${failures.length} not found in the app`);
  process.exit(failures.length ? 1 : 0);
})().catch((e) => {
  console.error(e);
  process.exit(2);
});
