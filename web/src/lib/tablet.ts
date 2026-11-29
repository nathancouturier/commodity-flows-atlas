import { effect, signal } from '@preact/signals';
import { panelCollapsed, selection } from './store';
import { TABLET_QUERY, foldStep } from './layoutQueries';

let before: boolean | null = null; // whether the controls were folded before a page folded them

/** Whether the screen is a tablet now, and again at every change of layout (a rotation, a resize, a keyboard). Without a window (a test under Node) it is false. */
function watchTablet() {
  const mq = typeof window !== 'undefined' && typeof window.matchMedia === 'function' ? window.matchMedia(TABLET_QUERY) : null;
  const tablet = signal(mq ? mq.matches : false);
  const onChange = () => {
    tablet.value = mq ? mq.matches : false;
  };
  mq?.addEventListener('change', onChange);
  return { tablet, stop: () => mq?.removeEventListener('change', onChange) };
}

function keepFocus() {
  const at = document.activeElement;
  if (!at || at === document.body || at.closest('#controls-body')) document.querySelector<HTMLElement>('.side-panel .panel-head')?.focus();
}

/**
 * On a tablet (761 to 1024 px) the controls column (276 px) and the page column (353 to 372 px) leave 100 to 350 px of
 * map, so a page folds the controls into their Controls button and its closing gives them back. The fold is decided
 * again when the layout changes: a tablet that becomes a desktop gives back what it folded, a screen that becomes a
 * tablet with a page open folds. Nothing is stored in the browser: the fold is a signal in memory.
 */
export function startTabletFold() {
  const { tablet, stop } = watchTablet();
  const end = effect(() => {
    const next = foldStep({
      open: selection.value !== null,
      isTablet: tablet.value,
      before,
      collapsed: panelCollapsed.peek(),
    });
    before = next.before;
    if (next.collapsed === panelCollapsed.peek()) return;
    const inside = next.collapsed && typeof document !== 'undefined' && !!document.activeElement?.closest('#controls-body');
    panelCollapsed.value = next.collapsed;
    // the fold hides the controls column: a focus inside it would fall to <body>, so it goes to the Controls button.
    // Later than the effect that remembers which control opened the page (App.tsx), so that Escape still returns to that control,
    // and only if nothing else (the page's heading) has taken the focus by then.
    if (inside) queueMicrotask(keepFocus);
  });
  return () => {
    end();
    stop();
  };
}
