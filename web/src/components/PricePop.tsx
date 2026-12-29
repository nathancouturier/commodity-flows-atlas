/**
 * A button of the price explorer and the window it opens. There are two: "Options" (the switches, the unit and the currency) and the
 * information icon under the chart (the notes: sources, units, what the marks of the chart mean). One component, so that both are placed,
 * take the focus and close by the same rules. Which one is open is the drawer's (one at a time); nothing is stored.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import { holdsOwnEscape } from '../lib/focusOpeners';
import { focusIdle } from '../lib/pageFocus';

/** The window opens above its button where the room is at least this (or its own height), else on the side that has more, px. */
const ROOM = 220;
/** The top bar and the gap under it, px. */
const TOP = 74;
/** Between the button and the window, and between the window and the edge of the screen, px. */
const GAP = 6;
const EDGE = 12;

export function PricePop(props: {
  /** the name of the window; it is also the button's, when the button holds an icon only */
  name: string;
  /** the button holds an icon only */
  icon?: boolean;
  label: ComponentChildren;
  title: string;
  buttonClass: string;
  popClass: string;
  /** something chosen in the window differs from how the explorer opens: the button takes the look of a pressed range button */
  active?: boolean;
  open: boolean;
  onToggle: (open: boolean) => void;
  children: ComponentChildren;
}) {
  const { open } = props;
  const [place, setPlace] = useState<{ below: boolean; max: number; shift: number } | null>(null);
  const wrap = useRef<HTMLSpanElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const pop = useRef<HTMLDivElement>(null);

  // the same closing rules as the series picker: Escape closes it and gives the focus back, a pointer down outside closes it.
  // The press is left to a layer the focus is in (a Controls dropdown folds, the Search clears, the About window closes), and to the series
  // picker when it is open too; otherwise this window closes first, before the price board, the explorer and the page.
  useEffect(() => {
    if (!open) return setPlace(null);
    // the window hangs from the box it is positioned in: the button's own, and the whole row on a phone, where it is as wide as the drawer
    const host = (pop.current?.offsetParent ?? button.current)?.getBoundingClientRect();
    const drawer = wrap.current?.closest('.pd')?.getBoundingClientRect();
    const box = pop.current?.getBoundingClientRect();
    if (host && drawer && box) {
      // a sheet that scrolls cuts what stands above its top edge
      const grid = wrap.current?.closest('.pd-grid');
      const scrolls = !!grid && /auto|scroll/.test(getComputedStyle(grid).overflowY);
      const above = host.top - GAP - (scrolls ? Math.max(TOP, drawer.top + GAP) : TOP);
      const under = window.innerHeight - host.bottom - GAP - EDGE;
      const below = above < Math.min(ROOM, box.height) && under > above;
      // it starts at the button, and moves left by what would run past the right edge of the drawer
      setPlace({ below, max: Math.max(160, Math.round(below ? under : above)), shift: Math.min(0, Math.round(drawer.right - 14 - (host.left + box.width))) });
    }
    const down = (e: PointerEvent) => {
      if (!wrap.current?.contains(e.target as Node)) props.onToggle(false);
    };
    const key = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || e.defaultPrevented || holdsOwnEscape(e.target as Element) || document.querySelector('.pd-pop:not(.pdo-pop)')) return;
      e.stopPropagation();
      props.onToggle(false);
      button.current?.focus();
    };
    document.addEventListener('pointerdown', down);
    document.addEventListener('keydown', key, true);
    return () => {
      document.removeEventListener('pointerdown', down);
      document.removeEventListener('keydown', key, true);
    };
  }, [open]);

  // the focus goes in once the window is placed, unless the visitor has moved it since: it is free when it is on the button, inside the
  // window, on nothing or on the page body. It goes to the first control, or to the window itself where it holds none (the notes).
  const ready = open && !!place;
  useEffect(() => {
    if (!ready) return;
    const a = document.activeElement;
    if (focusIdle() || a === button.current || pop.current?.contains(a)) (pop.current?.querySelector<HTMLElement>('button:not(:disabled)') ?? pop.current)?.focus({ preventScroll: true });
  }, [ready]);

  return (
    <span class="pd-pick pd-popper" ref={wrap}>
      <button
        ref={button}
        type="button"
        class={props.buttonClass}
        aria-label={props.icon ? props.name : undefined}
        aria-haspopup="dialog"
        aria-expanded={open}
        data-active={props.active ? 'true' : undefined}
        title={props.title}
        onClick={() => props.onToggle(!open)}
      >
        {props.label}
      </button>
      {open && (
        <div
          class={`pd-pop pdo-pop ${props.popClass}${place?.below ? ' below' : ''}`}
          role="dialog"
          aria-label={props.name}
          tabIndex={-1}
          ref={pop}
          style={{ '--pop-shift': `${place?.shift ?? 0}px`, '--pop-max': place ? `${place.max}px` : undefined, visibility: place ? undefined : 'hidden' }}
        >
          {props.children}
        </div>
      )}
    </span>
  );
}
