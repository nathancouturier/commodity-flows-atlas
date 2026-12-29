/**
 * The search field of the top bar (a button that opens it over the top of the screen on a phone). One list for the whole
 * atlas: commodities, countries, lanes, freight routes (by name and Baltic code), chokepoints, vessel classes, companies,
 * infrastructure assets, the typical ports of the lanes, events and price series, grouped by kind, the largest tonnage first among equal matches.
 * With nothing typed it lists the kinds with their counts, and a kind opens its whole list: that is the way to every object of the map from the keyboard.
 * A word the atlas has no page for is said so in one line, above the pages nearest to it.
 * The matching and the index are in lib/search.ts, loaded the first time the field gets the focus.
 */
import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import { signal } from '@preact/signals';
import { TOUCH } from '../lib/format';
import { focusIdle, wantPageFocus } from '../lib/pageFocus';
import '../styles/search.css';

type Lib = typeof import('../lib/search');
type Item = import('../lib/search').Item;
type Kind = import('../lib/search').Kind;
type Found = import('../lib/search').Found;

let lib: Lib | null = null;
let libPromise: Promise<Lib> | null = null;
function loadLib(): Promise<Lib> {
  libPromise ??= import('../lib/search').then((m) => (lib = m));
  libPromise.catch(() => (libPromise = null));
  return libPromise;
}

/** The phone layout: a button in the top bar, the field over the top of the screen. */
const PHONE = '(max-width: 640px)';
function usePhone(): boolean {
  const [phone, setPhone] = useState(() => matchMedia(PHONE).matches);
  useEffect(() => {
    const mq = matchMedia(PHONE);
    const on = () => setPhone(mq.matches);
    mq.addEventListener('change', on);
    return () => mq.removeEventListener('change', on);
  }, []);
  return phone;
}

/** The phone's search button (in the top bar's tool group) asks the field to open. */
export const searchOverlay = signal(false);

const SearchIcon = () => (
  <svg viewBox="0 0 14 14" aria-hidden="true">
    <circle cx="6" cy="6" r="4.2" fill="none" stroke="currentColor" stroke-width="1.5" />
    <path d="M9.3 9.3l3.2 3.2" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
  </svg>
);

export function SearchButton() {
  return (
    <button class="tool-btn search-tool" aria-haspopup="dialog" aria-label="Search" title="Search the atlas" onClick={() => (searchOverlay.value = true)}>
      <SearchIcon />
    </button>
  );
}

/** The rows drawn of a kind's whole list, and how many more each time: every list is drawn whole but the lanes, which are thousands. */
const ROWS = 800;
const NOTHING: Found = { groups: [], none: null };
const count = (n: number) => n.toLocaleString('en-US');

/** One option of the list, in the order the keyboard walks them. */
interface Opt {
  id: string;
  /** the item's key: what keeps the active option on the same row when the list grows */
  key: string;
  /** opening it opens a page of the atlas (not a list of kinds, not the Route finder) */
  page: boolean;
  run: () => void;
}

const isEditable = (el: EventTarget | null) => {
  const e = el as HTMLElement | null;
  return !!e && (e.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(e.tagName));
};

export function Search() {
  const phone = usePhone();
  const over = phone && searchOverlay.value;
  const shown = !phone || over;
  const root = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const back = useRef<HTMLElement | null>(null);
  const [items, setItems] = useState<Item[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [query, setQuery] = useState('');
  const [scope, setScope] = useState<Kind | null>(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [rowsShown, setRowsShown] = useState(ROWS);
  const [pairs, setPairs] = useState<{ title: string; items: Item[] } | null>(null);
  const enterWhenReady = useRef(false);
  /** the key of the option the person moved to; null while the first row is the active one */
  const activeKey = useRef<string | null>(null);
  const activeAt = useRef(0);
  const optsNow = useRef<Opt[]>([]);
  /** Move to the option n: the key is noted at once, so that rows arriving before the next render do not take the place. */
  const move = (n: number) => {
    activeAt.current = n;
    activeKey.current = n > 0 ? (optsNow.current[n]?.key ?? null) : null;
    setActive(n);
  };

  const start = () => {
    if (items || failed) return;
    loadLib()
      .then((m) => m.loadIndex())
      .then(setItems)
      .catch(() => setFailed(true));
  };

  const close = (giveBack: boolean) => {
    setOpen(false);
    setQuery('');
    setScope(null);
    move(0);
    searchOverlay.value = false;
    enterWhenReady.current = false;
    // read before the blur: the field forgets where the focus came from when it loses it
    const to = back.current;
    const el = input.current;
    if (el && document.activeElement === el) el.blur();
    if (giveBack && to?.isConnected) to.focus();
    back.current = null;
  };

  // "/" focuses the field (or opens it over the screen on a phone), unless a field already has the keys
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey || isEditable(e.target) || document.querySelector('dialog[open]')) return;
      e.preventDefault();
      if (phone) searchOverlay.value = true;
      else {
        back.current = document.activeElement as HTMLElement | null;
        input.current?.focus();
        input.current?.select();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [phone]);

  // the phone's overlay: focus the field as it opens; leaving the phone layout closes it
  useEffect(() => {
    if (!over) return;
    back.current = document.querySelector<HTMLElement>('.search-tool');
    input.current?.focus();
    setOpen(true);
    start();
  }, [over]);
  useEffect(() => {
    if (!phone) searchOverlay.value = false;
  }, [phone]);

  // a country and a commodity typed together: their pages, and the Route finder questions between them
  const combo = useMemo(() => (lib && items && scope === null ? lib.countryAndCommodity(query, items) : null), [query, items, scope]);
  useEffect(() => {
    setPairs(null);
    if (!combo || !lib) return;
    let live = true;
    const title = `${combo.country.label} and ${combo.commodity.label}`;
    setPairs({ title, items: [combo.country, combo.commodity] });
    lib.finderQuestions(combo.country, combo.commodity).then((q) => live && setPairs({ title, items: [...q, combo.country, combo.commodity] })).catch(() => undefined);
    return () => {
      live = false;
    };
  }, [combo]);

  const { groups, none } = useMemo(() => (lib && items ? lib.search(query, items, scope) : NOTHING), [query, items, scope]);
  const kinds = useMemo(() => (lib && items && !query.trim() && !scope ? lib.counts(items) : []), [query, items, scope]);
  const scopeInfo = scope && lib ? lib.KINDS.find((k) => k.kind === scope) : null;

  // the options in the order the keyboard walks them
  const { opts, view } = useMemo(() => {
    const opts: Opt[] = [];
    /** One option: its place in the walk is its place in the list, which is what the id and the active index share. */
    const option = (run: () => void, cls: string, body: preact.ComponentChildren, key: string, kind?: string, page = false) => {
      const n = opts.length;
      const id = `sr-opt-${n}`;
      opts.push({ id, key, page, run });
      return (
        <div key={key} id={id} role="option" class={`sr-opt ${cls}`} aria-selected={n === active} data-k={kind} onClick={run} onMouseMove={(e) => (e.movementX || e.movementY) && move(n)}>
          {body}
        </div>
      );
    };
    const row = (it: Item) =>
      option(
        () => {
          it.open();
          close(false);
        },
        '',
        <>
          <span class="sr-main">
            <span class="sr-label">{it.label}</span>
            {it.sub && <span class="sr-sub">{it.sub}</span>}
          </span>
          {it.badge && <span class="sr-badge num">{it.badge}</span>}
        </>,
        it.key,
        it.kind,
        !it.key.startsWith('route:finder-'),
      );
    const enter = (k: Kind) => () => {
      setScope(k);
      move(0);
      input.current?.focus();
    };
    const rows: preact.ComponentChildren[] = [];
    if (kinds.length) {
      rows.push(
        <div key="kinds" role="group" aria-label="Kinds">
          <div class="sr-head">Browse by kind</div>
          {kinds.map((k) =>
            option(enter(k.kind), 'sr-kind', <><span class="sr-main"><span class="sr-label">{k.label}</span></span><span class="sr-badge num">{count(k.n)}</span></>, k.kind),
          )}
        </div>,
      );
    }
    const pairRows = pairs && (
      <div key="pair" role="group" aria-label={pairs.title}>
        <div class="sr-head">{pairs.title}</div>
        {pairs.items.map(row)}
      </div>
    );
    // the country-and-commodity group leads, except after a group whose item is named by the whole query ("Panama Canal")
    let pairDone = !pairRows;
    for (const g of groups) {
      if (!pairDone && g.tier < 4) {
        rows.push(pairRows);
        pairDone = true;
      }
      const left = g.items.length - rowsShown;
      const more = (key: string, run: () => void, text: string) => option(run, 'sr-more', <span class="sr-main"><span class="sr-label">{text}</span></span>, key);
      rows.push(
        <div key={g.kind} role="group" aria-label={g.label}>
          <div class="sr-head">
            {g.label}
            {g.kind !== 'near' && <span class="num">{count(g.total)}</span>}
          </div>
          {g.items.slice(0, rowsShown).map(row)}
          {g.total > g.items.length && more(`more-${g.kind}`, enter(g.kind as Kind), `Show all ${count(g.total)} in ${g.label.toLowerCase()}`)}
          {/* its key holds the number of rows: once they are there the place of the keyboard is the first of the new ones */}
          {left > 0 && more(`rows-${rowsShown}`, () => setRowsShown(rowsShown + ROWS), `Show ${Math.min(left, ROWS)} more of ${count(g.total)}`)}
        </div>,
      );
    }
    if (!pairDone) rows.push(pairRows);
    return { opts, view: rows };
    // `close` only touches state setters and refs
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [groups, kinds, pairs, scope, active, rowsShown]);

  optsNow.current = opts;

  useEffect(() => {
    if (!enterWhenReady.current || !items) return;
    enterWhenReady.current = false;
    if (opts.length) {
      // the Enter came before the index: if the focus has left the Search since (a Tab), the page it opens does not take it back
      if (opts[0].page && focusIdle(true)) wantPageFocus();
      opts[0].run();
    }
  }, [opts, items]);

  // the active option stays inside the scrolled list
  useEffect(() => {
    const o = opts[active];
    if (o) document.getElementById(o.id)?.scrollIntoView({ block: 'nearest' });
  }, [active, opts.length]);
  // a new query or list starts on its first row; rows that arrive later (the pairs file) keep the person on the row they chose
  useEffect(() => {
    move(0);
    setRowsShown(ROWS);
  }, [query, scope]);
  useEffect(() => {
    if (activeKey.current == null) return;
    const i = opts.findIndex((o) => o.key === activeKey.current);
    if (i >= 0 && i !== activeAt.current) {
      activeAt.current = i;
      setActive(i);
    }
  }, [opts]);

  const typing = query.trim().length > 0;
  // said above the list: the pages that follow it are the nearest ones, or those of the other words typed
  const message = !items
    ? failed
      ? 'The search index did not load.'
      : 'Loading the search index…'
    : none && !pairs
      ? lib?.partial
        ? `Nothing matches ${none}: a part of the search index did not load.`
        : `No page for ${none} in the atlas.`
      : scope && !groups.length
        ? 'Nothing in this list matches.'
        : '';
  const total = groups.reduce((a, g) => a + g.total, 0);
  const found = scope ? `${count(total)} ${scopeInfo?.label.toLowerCase() ?? ''}` : typing && total ? `${count(total)} ${total === 1 ? 'result' : 'results'}` : '';
  const status = [message, found].filter(Boolean).join(' ');

  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      close(true);
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (!open) setOpen(true);
      else move(Math.min(opts.length - 1, activeAt.current + 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      move(Math.max(0, activeAt.current - 1));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      // the index is still loading: the first result opens as soon as there is one
      if (opts[active]) {
        // the page it opens takes the focus to its heading
        if (opts[active].page) wantPageFocus();
        opts[active].run();
      } else if (!items && !failed) enterWhenReady.current = true;
    } else if (e.key === 'Backspace' && !query && scope) {
      e.preventDefault();
      setScope(null);
    }
  };

  // the phone's overlay is a dialog: Tab stays in it (the page behind is out of reach), and nothing stays in the bar while it is closed
  const trap = (e: KeyboardEvent) => {
    // Escape closes the dialog from its Cancel button or its chip too, not only from the field
    if (over && e.key === 'Escape' && e.target !== input.current) {
      e.preventDefault();
      e.stopPropagation();
      close(true);
      return;
    }
    if (!over || e.key !== 'Tab' || !root.current) return;
    const f = [...root.current.querySelectorAll<HTMLElement>('input, button')].filter((x) => !x.hasAttribute('disabled'));
    if (!f.length) return;
    const at = f.indexOf(document.activeElement as HTMLElement);
    if (e.shiftKey && at <= 0) {
      e.preventDefault();
      f[f.length - 1].focus();
    } else if (!e.shiftKey && at === f.length - 1) {
      e.preventDefault();
      f[0].focus();
    }
  };

  const listId = 'sr-list';
  if (!shown) return null;
  return (
    <div class={`search${over ? ' over' : ''}`} ref={root} role={over ? 'dialog' : 'search'} aria-modal={over ? 'true' : undefined} aria-label={over ? 'Search' : undefined} onKeyDown={trap} onFocusOut={(e) => !root.current?.contains(e.relatedTarget as Node | null) && !over && setOpen(false)}>
      {shown && (
        <>
          {over && <div class="search-backdrop" onClick={() => close(true)} />}
          <div class="search-box glass">
            <SearchIcon />
            {scopeInfo && (
              <button class="sr-chip" onClick={() => { setScope(null); input.current?.focus(); }} aria-label={`${scopeInfo.label}: show all kinds`} title="Back to all kinds">
                {scopeInfo.label}
                <span aria-hidden="true">×</span>
              </button>
            )}
            <input
              ref={input}
              type="text"
              role="combobox"
              aria-label="Search the atlas"
              aria-expanded={open}
              aria-controls={listId}
              aria-autocomplete="list"
              aria-activedescendant={open && opts[active] ? opts[active].id : undefined}
              placeholder={scopeInfo ? `Filter ${scopeInfo.label.toLowerCase()}` : 'Search, also in French'}
              autocomplete="off"
              autocapitalize="off"
              spellcheck={false}
              enterkeyhint="go"
              value={query}
              onFocus={(e) => {
                const from = e.relatedTarget as HTMLElement | null;
                if (!back.current && from && !root.current?.contains(from)) back.current = from;
                setOpen(true);
                start();
              }}
              onBlur={() => {
                if (!over) back.current = null;
              }}
              onInput={(e) => {
                setQuery((e.target as HTMLInputElement).value);
                setOpen(true);
              }}
              onKeyDown={onKey}
            />
            {!TOUCH && !query && !scope && !open && <kbd class="sr-key" aria-hidden="true">/</kbd>}
            {over && (
              <button class="sr-cancel" onClick={() => close(true)}>
                Cancel
              </button>
            )}
          </div>
          <div class={`sr-pop${open ? ' on' : ''}`} onMouseDown={(e) => e.preventDefault()}>
            {message && <div class="sr-msg">{message}</div>}
            <div id={listId} role="listbox" aria-label="Search results">
              {view}
            </div>
            {scope && items && <div class="sr-note">{typing && groups.length > 0 && 'Matches in this list. '}Backspace or × goes back to all kinds.</div>}
          </div>
          <div class="sr-only" role="status" aria-live="polite">
            {open ? status : ''}
          </div>
        </>
      )}
    </div>
  );
}
