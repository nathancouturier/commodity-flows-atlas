import { useEffect } from 'preact/hooks';
import { effect } from '@preact/signals';
import { MapView } from './components/MapView';
import { TopBar } from './components/TopBar';
import { SidePanel } from './components/SidePanel';
import { DetailPanel } from './components/DetailPanel';
import { Tooltip } from './components/Tooltip';
import { Legend } from './components/Legend';
import { PriceDrawer } from './components/PriceDrawer';
import { Timeline } from './components/Timeline';
import { AboutHost } from './components/AboutHost';
import { Status } from './components/Status';
import * as prices from './lib/prices';
import { forgetOpener, rememberOpener, skipsOpener } from './lib/focusOpeners';
import { detailOpen, writeHash, family, commodity, metric, year, selection, select, historyOpen, priceDrawer, panelCollapsed, vesselClasses } from './lib/store';

/**
 * Remembers which control opened a panel so Escape can hand focus back to it. The rule: when a panel opens, the element that holds the
 * focus is its opener, unless nothing does, the body does or the element is part of the map and not a marker (`skipsOpener`); then the
 * panel has no opener, and the one an earlier opening left is dropped. A closed panel's opener is dropped too, once the keypress that
 * closed it is done with it.
 */
function useFocusReturn() {
  useEffect(() => {
    const openers = new Map<string, HTMLElement>();
    const grab = (key: string) => {
      const el = document.activeElement as HTMLElement | null;
      // a click on a button focuses it in all current browsers; the map canvas is not a useful return target
      rememberOpener(openers, key, el, skipsOpener(el, document.body));
    };
    // Escape closes the panel and then reads its opener in the same task: the entry goes at the end of it
    const drop = (key: string) => {
      const el = openers.get(key);
      queueMicrotask(() => forgetOpener(openers, key, el));
    };
    let sel = selection.value !== null;
    let pd = priceDrawer.value !== null;
    let tl = historyOpen.value;
    const stop = effect(() => {
      const s = selection.value !== null;
      const p = priceDrawer.value !== null;
      const t = historyOpen.value;
      if (s && !sel) grab('detail');
      else if (!s && sel) drop('detail');
      if (p && !pd) grab('prices');
      else if (!p && pd) drop('prices');
      if (t && !tl) grab('history');
      else if (!t && tl) drop('history');
      sel = s;
      pd = p;
      tl = t;
    });
    (window as any).__focusOpeners = openers;
    return stop;
  }, []);
}

function restoreFocus(key: string) {
  const el = ((window as any).__focusOpeners as Map<string, HTMLElement> | undefined)?.get(key);
  if (el && el.isConnected) requestAnimationFrame(() => el.focus());
}

/** Escape closes the topmost layer: popover/menu, price drawer, detail panel, history timeline. */
function useEscape() {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || e.defaultPrevented) return;
      // 1. an open popover / menu
      const pop = document.querySelector<HTMLElement>('[aria-haspopup][aria-expanded="true"]');
      if (pop) {
        pop.click();
        pop.focus();
        e.preventDefault();
        return;
      }
      // 2. price drawer; while its price board is open the board closes first, by the drawer's own handler.
      // The board's state is the drawer's own: it is read from the class the drawer sets.
      if (priceDrawer.value) {
        if (document.querySelector('.pd.pd-board-open')) return;
        const close = (prices as { closePrices?: () => void }).closePrices;
        if (close) close();
        else priceDrawer.value = null;
        restoreFocus('prices');
        e.preventDefault();
        return;
      }
      // 3. detail selection
      if (selection.value) {
        select(null);
        restoreFocus('detail');
        e.preventDefault();
        return;
      }
      // 4. history timeline
      if (historyOpen.value) {
        historyOpen.value = false;
        restoreFocus('history');
        e.preventDefault();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
}

export function App() {
  useFocusReturn();
  useEscape();
  useEffect(
    () =>
      effect(() => {
        // touch the signals that make up the shareable view, then mirror them in the URL hash
        void [family.value, commodity.value, metric.value, year.value, selection.value, vesselClasses.value];
        writeHash();
      }),
    [],
  );
  // the price drawer and the timeline share the bottom edge: opening one closes the other
  useEffect(
    () =>
      effect(() => {
        if (priceDrawer.value) historyOpen.value = false;
      }),
    [],
  );
  useEffect(
    () =>
      effect(() => {
        if (historyOpen.value) priceDrawer.value = null;
      }),
    [],
  );
  return (
    <div class={`app ${detailOpen.value ? 'detail-open' : ''}${historyOpen.value ? ' tl-open' : ''}${priceDrawer.value ? ' pd-open' : ''}${panelCollapsed.value ? ' panel-hidden' : ''}`}>
      <a
        class="skip-link"
        href="#controls"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById('controls')?.focus();
        }}
      >
        Skip to controls
      </a>
      {/* DOM (= tab) order: top bar, side panel, detail panel, drawers, then the map with its zoom controls */}
      <TopBar />
      <SidePanel />
      <DetailPanel />
      <PriceDrawer />
      <Timeline />
      {/* the map holds one tab stop per chokepoint marker: this link jumps past them to the zoom buttons and the legend */}
      <a
        class="skip-link"
        href="#map"
        onClick={(e) => {
          e.preventDefault();
          document.querySelector<HTMLElement>('.maplibregl-ctrl-zoom-in, .legend-pill')?.focus();
        }}
      >
        Skip map markers
      </a>
      <MapView />
      <Legend />
      <Tooltip />
      <AboutHost />
      <Status />
    </div>
  );
}
