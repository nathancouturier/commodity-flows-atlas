import { signal } from '@preact/signals';
import { shouldReload } from './reloadGuard.ts';

/** What the panel and the About button say when a part of the atlas cannot be loaded and the page has not reloaded itself. One sentence of fact. */
export const LOAD_FAILED = "This part of the atlas could not be loaded: its file did not arrive, or the site's files have changed since this page was opened.";

/**
 * True once a part of the atlas (a page view, the About window) could not be fetched and the page did not reload itself, which is the
 * case of a tab that a reload opened (`shouldReload`). Nothing is stored. A later load that succeeds sets it false again.
 */
export const loadFailed = signal(false);

/**
 * The handler of `vite:preloadError`, for the navigation entry `nav` of the page. Where the guard allows, the page reloads once (the
 * event is then cancelled, so that the failed import does not also throw); where it does not, nothing reloads and the failure is
 * recorded, for the parts that read it to say so. `reload` is the page's own reload.
 */
export function onPreloadError(e: { preventDefault(): void }, nav: { type?: string } | null | undefined, reload: () => void): void {
  if (!shouldReload(nav)) {
    loadFailed.value = true;
    return;
  }
  e.preventDefault();
  reload();
}

/**
 * Runs the loader of a part of the atlas. A load that succeeds clears the failure. A load that fails after the guard refused a reload
 * (`loadFailed`) gives `failed` in the module's place, so that the part says what happened; any other failure (a bug in the part
 * itself) is thrown as before.
 */
export function loaded<T>(load: () => Promise<T>, failed: T): Promise<T> {
  return load().then(
    (m) => {
      loadFailed.value = false;
      return m;
    },
    (e) => {
      if (!loadFailed.peek()) throw e;
      return failed;
    },
  );
}
