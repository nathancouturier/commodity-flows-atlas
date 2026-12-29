import { useEffect, useRef } from 'preact/hooks';
import { effect } from '@preact/signals';
import { commodities, commodityMeta, countryName } from '../lib/data';
import { FAMILY_LABEL } from '../lib/format';
import { vesselClassList } from '../lib/freight';
import { keyboardActivated, peekPageFocus } from '../lib/pageFocus';
import { allRoutes, choroInfo, commodity, family, layers, lineCounts, lineStamp, metric, selection, vesselClasses, year } from '../lib/store';
import { detailTitle, unknownKind } from '../lib/view';
import { OPENED_AFTER_MS, announced, describe, gather, isActKey, lastAct, moves, noteAct, render, settled, usable, type Plan, type ViewFacts } from '../lib/announce';

/** The one clock of this file: every time it reads is read through here, so that a test can replace it. */
const clock = () => performance.now();

/** "VLOC (Valemax/Guaibamax)" -> "VLOC", as the Controls list the classes. */
const shortName = (name: string) => name.replace(/\s*\(.*\)$/, '');

/** The part of the view that decides what the status line says (the map's description reads it too). */
export function viewFacts(): ViewFacts {
  const fam = family.value;
  const k = commodity.value;
  const list = commodities.value;
  const ci = choroInfo.value;
  const vc = vesselClasses.value;
  const classes = vesselClassList.value;
  const sel = selection.value;
  const lay = layers.value;
  // a country that is not in the catalogue has a page that says so, and no lanes to isolate: it is a page that opened
  const iso = sel?.kind === 'country' && !unknownKind(sel) ? sel.id : null;
  // the class a page names, as the Controls summary does; with no page of a class open, every class of the filter
  const head = sel?.kind === 'vessel' && vc.has(sel.id) ? classes.find((v) => v.id === sel.id) : undefined;
  const named = head ? [shortName(head.name)] : classes.filter((v) => vc.has(v.id)).map((v) => shortName(v.name));
  return {
    family: fam,
    familyLabel: fam === 'all' ? 'All commodities' : FAMILY_LABEL[fam],
    familyCount: list.filter((c) => fam === 'all' || c.family === fam).length,
    commodity: k,
    commodityName: k ? (commodityMeta(k)?.name ?? null) : null,
    measure: metric.value,
    colour: ci ? { commodity: ci.commodity, metric: ci.metric, year: ci.year, source: ci.source } : null,
    vessels: [...vc].sort(),
    vesselNames: named.length ? named : [...vc],
    vesselClassCount: classes.length,
    page: sel ? (sel.kind === 'infra' ? `${sel.kind}:${sel.id}:${sel.layer}` : `${sel.kind}:${sel.id}`) : '',
    pageKind: sel?.kind ?? null,
    isolated: iso,
    isolatedName: iso ? countryName(iso) : null,
    title: detailTitle.value,
    year: year.value,
    flows: lay.flows,
    routes: lay.routes,
    allRoutes: allRoutes.value,
    chokepoints: lay.chokepoints,
    infrastructure: lay.infrastructure,
  };
}

/**
 * One polite status line, mounted once: it says what a choice did (a vessel class, a country isolated, the colouring, a commodity,
 * a family, a page that opened without the keyboard). It says nothing unless the change follows an act of the visitor within a short
 * window (`announced`), never a year, a hover or a loading state, and never what the Search, the Route finder, the History caption,
 * the price readout or the copy buttons say.
 */
export function Status() {
  const node = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = node.current;
    if (!el) return;
    // when the visitor last pressed, clicked or used a key that makes a choice (a move in the history is noted by the store, before it
    // applies the address): a change speaks only soon after it
    const act = () => {
      noteAct(clock());
    };
    const actKey = (e: KeyboardEvent) => {
      if (isActKey(e.key)) act();
    };
    window.addEventListener('keydown', actKey, true);
    window.addEventListener('pointerdown', act, true);
    // a click that no press or key came before is how assistive technology activates a control; the app never clicks by itself
    window.addEventListener('click', act, true);

    let prev: ViewFacts | null = null;
    /** the facts before the first change of the burst that is being settled (all the changes of one synchronous run count as one) */
    let base: ViewFacts | null = null;
    let queued = false;
    let pending: { plan: Plan; since: number; required: Record<string, number>; checked: boolean } | null = null;
    let pageByKey = false;
    /** the title the page before had: it is not the title of the page that is opening */
    let staleTitle: string | null = null;
    let timer = 0;
    let frame = 0;

    const speak = (text: string) => {
      // an identical sentence is spoken again: the node is emptied first, and the text comes in the next frame
      el.textContent = '';
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        el.textContent = text;
      });
    };

    const arm = (ms: number) => {
      clearTimeout(timer);
      timer = window.setTimeout(tick, Math.max(0, ms));
    };

    function tick() {
      const p = pending;
      if (!p || !prev) return;
      const now = clock();
      if (p.plan.kind === 'opened') {
        if (now - p.since < OPENED_AFTER_MS) return arm(p.since + OPENED_AFTER_MS - now);
        if (!p.checked) {
          p.checked = true;
          // the page took the focus (its heading does, after a key): the reader says it
          if (document.querySelector('.detail-panel')?.contains(document.activeElement)) {
            pending = null;
            return;
          }
        }
      }
      const { counts, complete } = gather(p.plan, prev, lineCounts.peek(), p.required);
      const s = settled(p.plan, p.since, now, complete);
      if (s.done) {
        pending = null;
        const text = render(p.plan, prev, counts);
        if (text) speak(text);
      } else arm(s.wait);
    }

    const decide = () => {
      queued = false;
      const a = base;
      base = null;
      if (!a || !prev) return;
      const p = announced(a, prev, lastAct(), clock());
      if (!p) return;
      // a page that the keyboard opened has its heading read: it is not announced again
      if (p.kind === 'opened' && pageByKey) {
        pending = null;
        return;
      }
      pending = { plan: p, since: clock(), required: { ...lineStamp.peek() }, checked: false };
      tick();
    };

    const stop = effect(() => {
      let b = viewFacts();
      // the counts are read here so that this runs again when the map draws; nothing is written back to them
      void lineCounts.value;
      if (!prev) {
        prev = b;
        return;
      }
      if (b.page !== prev.page) {
        staleTitle = detailTitle.peek();
        pageByKey = keyboardActivated() || peekPageFocus();
      }
      if (b.title === staleTitle) b = { ...b, title: null };
      if (JSON.stringify(b) !== JSON.stringify(prev)) {
        // whether or not it is spoken, a change that can move a line set raises its stamp: the map copies it into the count it draws
        const hit = moves(prev, b);
        if (hit.length) {
          const stamps = { ...lineStamp.peek() };
          for (const k of hit) stamps[k] = (stamps[k] ?? 0) + 1;
          lineStamp.value = stamps;
        }
        base ??= prev;
        prev = b;
        if (!queued) {
          queued = true;
          queueMicrotask(decide);
        }
      }
      tick();
    });

    return () => {
      stop();
      clearTimeout(timer);
      cancelAnimationFrame(frame);
      window.removeEventListener('keydown', actKey, true);
      window.removeEventListener('pointerdown', act, true);
      window.removeEventListener('click', act, true);
    };
  }, []);
  return <div ref={node} class="sr-only" role="status" aria-live="polite" aria-atomic="true" />;
}

/**
 * The text of the map's description, in the paragraph that the canvas points to. It reads every signal the description names, the
 * year included, and only the counts that carry the stamp of the view as it is now: while a layer loads, the words stand without them.
 */
export function MapSummary() {
  const b = viewFacts();
  const counts = lineCounts.value;
  const stamps = lineStamp.value;
  return <>{describe(b, { lanes: usable(counts.lanes, stamps.lanes ?? 0), routes: usable(counts.routes, stamps.routes ?? 0), land: usable(counts.land, stamps.land ?? 0), unknown: counts.land?.unknown })}</>;
}
