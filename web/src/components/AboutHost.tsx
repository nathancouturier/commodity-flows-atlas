/**
 * Opens and closes the About window. The window itself (AboutDialog: about, sources and licences,
 * data freshness, quality, method, third-party notices) is a separate chunk, loaded the first time it opens.
 */
import type { ComponentType } from 'preact';
import { useEffect, useState } from 'preact/hooks';
import { signal } from '@preact/signals';
import { LOAD_FAILED, loadFailed } from '../lib/loadFailure';

export type AboutTab = 'about' | 'guide' | 'sources' | 'freshness' | 'quality' | 'method' | 'notices';

/** Tab shown in the About window; null = window closed. */
export const aboutTab = signal<AboutTab | null>(null);

let opener: HTMLElement | null = null;

/** Open the window on a tab. `from` is the control that gets the focus back on close. */
export function openAbout(tab: AboutTab = 'about', from?: HTMLElement | null) {
  const el = from ?? document.activeElement;
  opener = el instanceof HTMLElement && el !== document.body ? el : null;
  aboutTab.value = tab;
}

export function closeAbout() {
  if (aboutTab.value === null) return;
  aboutTab.value = null;
  const el = opener;
  opener = null;
  if (el && el.isConnected) requestAnimationFrame(() => el.focus());
}

export function AboutHost() {
  const [Dialog, setDialog] = useState<ComponentType | null>(null);
  // the window's code could not be loaded and the page did not reload itself: the button says why it did nothing
  const [failed, setFailed] = useState(false);
  const open = aboutTab.value !== null;
  useEffect(() => {
    if (!open || Dialog) return;
    setFailed(false);
    import('./AboutDialog').then(
      (m) => {
        loadFailed.value = false;
        setDialog(() => m.default);
      },
      // the chunk could not be fetched (offline): leave the window closed so the button can try again
      () => {
        aboutTab.value = null;
        setFailed(loadFailed.peek());
      },
    );
  }, [open, Dialog]);
  if (open && Dialog) return <Dialog />;
  // in the notice's place and style on the map: the window never opened, so it has no surface of its own
  return failed ? (
    <div class="map-notice glass" role="status">
      {LOAD_FAILED}
    </div>
  ) : null;
}
