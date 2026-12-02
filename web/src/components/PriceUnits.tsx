/**
 * The "Units" button of the price drawer and its popover: for each charted series that has other units, the published unit and the
 * alternatives, with the sentence that states the selected factor. The conversion itself is the drawer's (lib/priceUnits.ts); this
 * file only shows the choice. The series colours come in as props, the rest are CSS variables (styles/drawers.css); nothing is stored.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import { KIND_WORD, type Alt } from '../lib/priceUnits';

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
  /** the button's title: a statement of what it is, or of why it is not available */
  title: string;
  /** the unit table is being loaded */
  loading: boolean;
  /** the first time the popover is opened (the unit table is loaded then, not before) */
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

  // the same closing rules as the series picker: Escape closes it and gives the focus back, a pointer down outside closes it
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
      if (e.key !== 'Escape') return;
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
    if (props.disabled) setOpen(false);
  }, [props.disabled]);

  // the focus goes in when the table is there
  const ready = open && !props.loading && props.rows.length > 0;
  useEffect(() => {
    if (ready) pop.current?.querySelector<HTMLElement>('button')?.focus({ preventScroll: true });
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
          <div class="pdu-h">Unit</div>
          {props.loading && <div class="pdu-note">Loading the unit table…</div>}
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
