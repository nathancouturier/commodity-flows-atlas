/**
 * The "Units" button of the price drawer and its popover: for each charted series that has other units, the published unit and the
 * alternatives, with the sentence that states the selected factor, and under them the currency of the prices. The conversion itself is the
 * drawer's (lib/priceUnits.ts); this file only shows the choice. The series colours come in as props, the rest are CSS variables (styles/drawers.css); nothing is stored.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import { holdsOwnEscape } from '../lib/focusOpeners';
import { focusIdle } from '../lib/pageFocus';
import { CURRENCIES } from '../lib/priceHash';
import { KIND_WORD, fxSectionText, monthLabel, type Alt, type RatesFile } from '../lib/priceUnits';

/** One charted series that has other units. `chosen` is the id of its alternative, or null for the published unit. */
export interface UnitRow {
  id: string;
  name: string;
  color: string;
  /** the published unit */
  from: string;
  alts: Alt[];
  chosen: string | null;
}

export function PriceUnits(props: {
  rows: UnitRow[];
  /** `null`: back to the published unit */
  onChoose: (seriesId: string, altId: string | null) => void;
  /** a conversion is applied: the button takes the look of a pressed range button */
  active: boolean;
  disabled: boolean;
  /** the row of buttons it hangs from is covered (the price board) or the explorer is closed: the window closes with it */
  covered: boolean;
  /** the button's title: a statement of what it is, or of why it is not available */
  title: string;
  /** the unit table is being loaded */
  loading: boolean;
  /** the table of rates is being loaded */
  busy?: boolean;
  /** the unit table could not be loaded */
  failed?: boolean;
  /** the popover is opened (the two tables are asked for when the explorer opens; this asks again if that has not happened) */
  onOpen: () => void;
  /** the sections below the units (the currency) */
  children?: ComponentChildren;
}) {
  const [open, setOpen] = useState(false);
  const [top, setTop] = useState<number | null>(null);
  const [shift, setShift] = useState(0);
  const wrap = useRef<HTMLSpanElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const pop = useRef<HTMLDivElement>(null);
  const shiftNow = useRef(0);
  shiftNow.current = shift;

  // the same closing rules as the series picker: Escape closes it and gives the focus back, a pointer down outside closes it.
  // The press is left to a layer the focus is in (a Controls dropdown folds, the Search clears, the About window closes), and to the series
  // picker when it is open too; otherwise this window closes first, before the price board, the explorer and the page.
  useEffect(() => {
    if (!open) return;
    const b = button.current;
    // on a phone the popover spans the drawer and sits under the row of the button
    if (b) setTop(b.offsetTop + b.offsetHeight + 6);
    // elsewhere it starts at the button, and moves left by what would run past the right edge of the controls
    const row = wrap.current?.closest('.pd-tools')?.getBoundingClientRect();
    const box = pop.current?.getBoundingClientRect();
    setShift(row && box ? Math.min(0, Math.round(row.right - (box.right - shiftNow.current))) : 0);
    const down = (e: PointerEvent) => {
      if (!wrap.current?.contains(e.target as Node)) setOpen(false);
    };
    const key = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || e.defaultPrevented || holdsOwnEscape(e.target as Element) || document.querySelector('.pd-pop:not(.pdu-pop)')) return;
      e.stopPropagation();
      setOpen(false);
      button.current?.focus();
    };
    document.addEventListener('pointerdown', down);
    document.addEventListener('keydown', key, true);
    return () => {
      document.removeEventListener('pointerdown', down);
      document.removeEventListener('keydown', key, true);
    };
  }, [open]);

  // what the popover shows may stop being available while it is open (Real prices turned on, the last series removed)
  useEffect(() => {
    if (props.disabled || props.covered) setOpen(false);
  }, [props.disabled, props.covered]);

  // the focus goes in when what the popover holds is there, unless the visitor has moved it since (the tables can take seconds): it is
  // free when it is on the Units button, inside the window, on nothing or on the page body
  const ready = open && !props.loading && !props.busy;
  useEffect(() => {
    if (!ready) return;
    const a = document.activeElement;
    if (focusIdle() || a === button.current || pop.current?.contains(a)) pop.current?.querySelector<HTMLElement>('button')?.focus({ preventScroll: true });
  }, [ready]);

  return (
    <span class="pd-pick pd-units" ref={wrap}>
      <button
        ref={button}
        class="pd-add pd-board-btn pd-units-btn"
        aria-haspopup="dialog"
        aria-expanded={open}
        data-active={props.active ? 'true' : undefined}
        disabled={props.disabled}
        title={props.title}
        onClick={() => {
          if (!open) props.onOpen();
          setOpen(!open);
        }}
      >
        Units
      </button>
      {open && !props.disabled && (
        <div class="pd-pop pdu-pop" role="dialog" aria-label="Units" ref={pop} style={{ '--pdu-top': top == null ? undefined : `${top}px`, '--pdu-shift': `${shift}px` }}>
          {(props.rows.length > 0 || props.loading || props.failed) && <div class="pdu-h">Unit</div>}
          {props.loading && <div class="pdu-note">Loading the unit table…</div>}
          {props.failed && <div class="pdu-note">The unit table could not be loaded</div>}
          {props.rows.map((r) => {
            const sel = r.alts.find((a) => a.id === r.chosen);
            const word = sel ? KIND_WORD[sel.kind] : '';
            return (
              <div class="pdu-row" key={r.id} style={{ '--c': r.color }}>
                <div class="pdu-name">
                  <i />
                  {r.name}
                </div>
                <div class="pdu-opts" role="group" aria-label={`Unit of ${r.name}`}>
                  <button class="pdu-opt" aria-pressed={!sel} onClick={() => props.onChoose(r.id, null)}>
                    {r.from}, as published
                  </button>
                  {r.alts.map((a) => (
                    <button class="pdu-opt" key={a.id} aria-pressed={sel?.id === a.id} onClick={() => props.onChoose(r.id, a.id)}>
                      {a.u}
                    </button>
                  ))}
                </div>
                {sel && (
                  <div class="pdu-text">
                    {sel.text}
                    {word ? ` · ${word}` : ''}
                  </div>
                )}
              </div>
            );
          })}
          {props.children}
        </div>
      )}
    </span>
  );
}

/** The Currency section of the popover: the currencies of the ECB's rate file, as published (USD) first, and what a choice does and does not convert. */
export function PriceCurrency(props: {
  /** the table of rates: null until it is read */
  file: RatesFile | null;
  loading: boolean;
  failed: boolean;
  /** the currency in force, or null for US dollars as published */
  applied: string | null;
  onChoose: (code: string | null) => void;
  /** some charted series is a monthly price in US dollars */
  eligible: boolean;
  /** the charted series a currency leaves as they are, and why (daily, annual, another unit) */
  stays: { name: string; why: string }[];
  /** the first month a currency has a rate in the file (YYYY-MM) */
  firstMonth: (code: string) => string | null;
}) {
  const { file } = props;
  const offered = file ? CURRENCIES.filter((c) => props.firstMonth(c)) : [];
  const off = !props.eligible;
  return (
    <div class="pdu-cur">
      <div class="pdu-h">Currency</div>
      {props.loading && <div class="pdu-note">Loading the exchange rates…</div>}
      {props.failed && <div class="pdu-note">Exchange rates could not be loaded</div>}
      {file && (
        <>
          <div class="pdu-opts" role="group" aria-label="Currency">
            <button class="pdu-opt" aria-pressed={!props.applied} disabled={off} title={off ? NO_CCY : undefined} onClick={() => props.onChoose(null)}>
              USD, as published
            </button>
            {offered.map((c) => (
              <button
                class="pdu-opt"
                key={c}
                aria-pressed={props.applied === c}
                disabled={off}
                title={off ? NO_CCY : `ECB rate of ${c} from ${monthLabel(props.firstMonth(c)!)}`}
                onClick={() => props.onChoose(c)}
              >
                {c}
              </button>
            ))}
          </div>
          {props.applied && <div class="pdu-text">{fxSectionText(file)}</div>}
          <div class="pdu-text">Monthly prices in USD are converted; daily and annual series stay in USD.</div>
          {props.stays.length > 0 && (
            <div class="pdu-text">Not converted: {props.stays.map((s) => `${s.name} (${s.why})`).join(', ')}.</div>
          )}
        </>
      )}
    </div>
  );
}

const NO_CCY = 'No charted series is a monthly price in US dollars';
