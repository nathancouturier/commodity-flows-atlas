/**
 * Right detail panel. Routes the current selection to the matching view.
 * Views are lazy so their code only loads when first opened.
 */
import { lazy, Suspense } from 'preact/compat';
import type { ComponentType } from 'preact';
import { useEffect, useLayoutEffect, useRef, useState } from 'preact/hooks';
import '../styles/views.css';
import { selection, select, selKey as keyOf, type SheetSnap } from '../lib/store';
import { detailTitle, unknownKind } from '../lib/view';
import { focusIdle, keyboardActivated, takePageFocus } from '../lib/pageFocus';
import { titleIsId } from '../lib/announce';
import { CloseIcon, Placeholder, Skeleton, WayBack } from './ui';
import { DetailActions } from './DetailActions';
import { LOAD_FAILED, loaded } from '../lib/loadFailure';

/** What a page shows in place of its view when the view's code could not be loaded and the page did not reload itself (lib/loadFailure.ts). */
function LoadFailed() {
  return (
    <div role="status" style={{ padding: '52px 18px 18px' }}>
      <Placeholder>{LOAD_FAILED}</Placeholder>
    </div>
  );
}

/** A view that loads when its page first opens; if its code cannot be loaded, the page says so. */
const view = (load: () => Promise<{ default: ComponentType<any> }>) => lazy(() => loaded(load, { default: LoadFailed }));

const CountryView = view(() => import('./views/CountryView'));
const CommodityView = view(() => import('./views/CommodityView'));
const RouteView = view(() => import('./views/RouteView'));
const LaneView = view(() => import('./views/LaneView'));
const ChokepointView = view(() => import('./views/ChokepointView'));
const VesselView = view(() => import('./views/VesselView'));
const InfraView = view(() => import('./views/InfraView'));
const EventView = view(() => import('./views/EventView'));
const BoardView = view(() => import('./views/BoardView'));
const FreightNowView = view(() => import('./views/FreightNowView'));
const GenericView = view(() => import('./views/GenericView'));

/** A link to a commodity or a country the atlas does not have: say so, instead of an empty page. */
function UnknownView({ kind, id }: { kind: string; id: string }) {
  return (
    <>
      <div class="detail-head">
        <div class="detail-kicker">{kind}</div>
        <h2 class="detail-title">{id}</h2>
      </div>
      <div class="panel-scroll">
        <Placeholder>
          Unknown {kind}: {id}. It is not in the atlas catalogue.
          {kind === 'commodity' && <WayBack onClick={() => select(null)}>All commodities</WayBack>}
        </Placeholder>
      </div>
    </>
  );
}

/** The page's own heading, for the tab title ("Seaborne lane" and loading marks are not names). */
function readTitle(panel: HTMLElement): string | null {
  // a page whose only content is its "not in the catalogue" message: the id of a mistyped link is not a name
  // (a country of the atlas without a profile also has a lone placeholder, under its own name)
  const sel = selection.peek();
  if (sel && !(sel.kind === 'country' && !unknownKind(sel)) && panel.querySelector('.panel-scroll > .placeholder:only-child')) {
    return `Unknown ${sel.kind === 'infra' ? 'asset' : sel.kind === 'vessel' ? 'vessel class' : sel.kind}`;
  }
  const title = panel.querySelector('.detail-title')?.textContent?.trim() ?? '';
  // a route, a passage, a vessel class (and a page whose catalogue is still loading) print their id until the name is known
  if (!title || /^(Loading)?…$/.test(title) || (sel && titleIsId(title, sel.id))) return null;
  // a lane's heading is its two countries: its kicker says which commodity
  const kicker = selection.peek()?.kind === 'lane' ? panel.querySelector('.detail-kicker')?.textContent?.trim() : '';
  // while its file loads the kicker is the bare kind: the heading is only the two countries, and the commodity is not known yet
  if (kicker === 'Seaborne lane') return null;
  return kicker ? `${kicker}: ${title}` : title;
}

const SNAPS: SheetSnap[] = ['peek', 'half', 'full'];

/** Grab handle of the detail sheet (tablet / phone, hidden by CSS elsewhere): same gestures as the controls sheet. */
function DetailHandle({ snap, setSnap }: { snap: SheetSnap; setSnap: (s: SheetSnap) => void }) {
  const start = useRef<number | null>(null);
  const step = (dir: 1 | -1) => setSnap(SNAPS[Math.max(0, Math.min(SNAPS.length - 1, SNAPS.indexOf(snap) + dir))]);
  const cycle = () => setSnap(SNAPS[(SNAPS.indexOf(snap) + 1) % SNAPS.length]);
  return (
    <div class="sheet-head detail-sheet-head">
      <button
        class="sheet-handle"
        aria-label={`Resize details, now ${snap === 'peek' ? 'minimised' : snap === 'half' ? 'half height' : 'full height'}`}
        onPointerDown={(e) => {
          start.current = e.clientY;
          (e.currentTarget as HTMLElement).setPointerCapture?.(e.pointerId);
        }}
        onPointerUp={(e) => {
          const dy = start.current == null ? 0 : e.clientY - start.current;
          start.current = null;
          if (Math.abs(dy) > 24) step(dy < 0 ? 1 : -1);
          else cycle();
        }}
        onKeyDown={(e) => {
          if (e.key === 'ArrowUp') step(1);
          else if (e.key === 'ArrowDown') step(-1);
        }}
        onClick={(e) => e.detail === 0 && cycle()}
      >
        <span class="sheet-grip" aria-hidden="true" />
      </button>
    </div>
  );
}

export function DetailPanel() {
  const s = selection.value;
  const ref = useRef<HTMLElement>(null);
  // bottom sheet height (tablet / phone): every new page opens at half height
  const [snap, setSnap] = useState<SheetSnap>('half');
  const selKey = keyOf(s);
  useEffect(() => setSnap('half'), [selKey]);
  // the heading of a page opened from the keyboard, once the view has written it
  const focusHeading = useRef(false);
  /** where the focus was when the key asked for the page: a page that arrives late takes the focus only if it is still there */
  const keyHeld = useRef<Element | null>(null);
  /** the page was asked by the Search's Enter: the field closes then, so "still there" also means the page body or the Search itself */
  const fromSearch = useRef(false);
  /** the heading given the focus: a view that shows a loading heading first replaces it, and the focus goes with it */
  const given = useRef<HTMLElement | null>(null);
  // a layout effect: it records the focus in the task that renders the page, not after the next paint, which a busy map can put off by
  // more than a second (a Tab pressed meanwhile would then be taken for where the focus was when the page was asked)
  useLayoutEffect(() => {
    // the previous / next event buttons of the timeline keep the focus: they are stepping through pages
    const stepping = !!document.activeElement?.closest('.tl-step');
    // a result of the search field chosen with Enter says so itself: its page can open well after the key
    const asked = takePageFocus();
    focusHeading.current = !!selKey && !stepping && (asked || keyboardActivated());
    keyHeld.current = document.activeElement;
    fromSearch.current = asked;
    given.current = null;
    // every page opens at its top. A page that follows one of its kind is drawn in the same element, which stays where the last page was left. Not by a `key` on
    // the views: the title stays the same element from one page to the next of its kind, so that a title that holds the focus keeps it when Back brings the page
    // before. The row of a company that the address names (`co=`) is brought into view after this, once it is drawn (useShowCompany in Companies.tsx)
    const text = ref.current?.querySelector('.panel-scroll');
    if (text) text.scrollTop = 0;
  }, [selKey]);
  // the views load their own data and write their own heading: follow it as it appears
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    /** nothing holds the focus, or (for a page the Search asked) the Search still does: a result closes the field and the phone's overlay, and puts the focus nowhere */
    const idle = () => focusIdle(fromSearch.current);
    const read = () => {
      detailTitle.value = readTitle(el);
      const h = focusHeading.current && el.querySelector<HTMLElement>('.detail-title');
      if (h && detailTitle.value) {
        focusHeading.current = false;
        // the visitor has moved the focus elsewhere while the page loaded: it is not taken back
        if (!keyHeld.current || document.activeElement === keyHeld.current || (fromSearch.current && idle())) {
          h.tabIndex = -1;
          h.focus({ preventScroll: true });
          given.current = h;
        }
      } else if (given.current && !given.current.isConnected) {
        // the loading heading was replaced by the page's own: the focus follows, if nothing else took it
        given.current = null;
        const next = el.querySelector<HTMLElement>('.detail-title');
        if (next && idle()) {
          next.tabIndex = -1;
          next.focus({ preventScroll: true });
          given.current = next;
        }
      }
    };
    const mo = new MutationObserver(read);
    mo.observe(el, { childList: true, subtree: true, characterData: true });
    read();
    return () => mo.disconnect();
  }, []);
  const unknown = s ? unknownKind(s) : null;
  return (
    <aside ref={ref} class={`detail-panel glass snap-${snap} ${s ? 'open' : ''}`} data-snap={snap} aria-label="Details" aria-hidden={!s}>
      {s && (
        <>
          <DetailHandle snap={snap} setSnap={setSnap} />
          <button class="close-btn" onClick={() => select(null)} aria-label="Close details">
            <CloseIcon />
          </button>
          <DetailActions panel={ref} />
          <Suspense fallback={<div style={{ padding: '18px' }}><Skeleton page lines={6} /></div>}>
            {unknown ? (
              <UnknownView kind={unknown} id={s.id} />
            ) : s.kind === 'country' ? (
              <CountryView id={s.id} />
            ) : s.kind === 'commodity' ? (
              <CommodityView id={s.id} />
            ) : s.kind === 'route' ? (
              <RouteView id={s.id} />
            ) : s.kind === 'lane' ? (
              <LaneView id={s.id} />
            ) : s.kind === 'chokepoint' ? (
              <ChokepointView id={s.id} />
            ) : s.kind === 'infra' ? (
              <InfraView id={s.id} layer={s.layer} />
            ) : s.kind === 'vessel' ? (
              <VesselView id={s.id} />
            ) : s.kind === 'event' ? (
              <EventView id={s.id} />
            ) : s.kind === 'board' && s.id === 'freight-now' ? (
              <FreightNowView />
            ) : s.kind === 'board' ? (
              <BoardView id={s.id} />
            ) : (
              <GenericView sel={s} />
            )}
          </Suspense>
        </>
      )}
    </aside>
  );
}
