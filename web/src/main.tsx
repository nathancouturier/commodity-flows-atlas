import { render } from 'preact';
import '@fontsource-variable/inter-tight';
import '@fontsource-variable/source-serif-4';
import './styles/app.css';
import './styles/about.css';
import { App } from './App';
import { loadCatalogue } from './lib/data';
import { loadFreightCatalogue } from './lib/freight';
import { prefetchFirstView } from './lib/firstView';
import { onPreloadError } from './lib/loadFailure';
import './map/modules';
import './styles/tablet.css';
import { startTabletFold } from './lib/tablet';

// after a new deploy, an open tab may ask for a code chunk that no longer exists: reload once. A page that is itself the result of a reload
// does not reload again, so a chunk that stays missing cannot loop; it says that the part could not be loaded instead. Nothing is stored.
window.addEventListener('vite:preloadError', (e) =>
  onPreloadError(e, performance.getEntriesByType?.('navigation')[0] as PerformanceNavigationTiming | undefined, () => location.reload()),
);

// a link that opens a page loads with the controls folded on a tablet, as the page would fold them
startTabletFold();
loadCatalogue().catch((e) => console.error('catalogue failed', e));
loadFreightCatalogue().catch((e) => console.error('freight catalogue failed', e));
prefetchFirstView();
render(<App />, document.getElementById('app')!);
// the words of the page (scripts/site-build.mjs) leave once the app has painted. In the default build they are on the screen only when the app comes late (scripts/opening.mjs)
requestAnimationFrame(() => requestAnimationFrame(() => document.getElementById('intro')?.remove()));
// the opening (scripts/opening.mjs) hears in the frame that paints the app that the bar is there: the mark can take its place in it. Without an opening there is no one to tell
requestAnimationFrame(() => document.getElementById('opening')?.dispatchEvent(new Event('ready')));
