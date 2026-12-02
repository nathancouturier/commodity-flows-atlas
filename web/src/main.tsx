import { render } from 'preact';
import '@fontsource-variable/inter-tight';
import '@fontsource/ibm-plex-mono/400.css';
import '@fontsource/ibm-plex-mono/500.css';
import './styles/app.css';
import './styles/about.css';
import { App } from './App';
import { loadCatalogue } from './lib/data';
import { loadFreightCatalogue } from './lib/freight';
import { prefetchFirstView } from './lib/firstView';
import { shouldReload } from './lib/reloadGuard';
import './map/modules';
import './styles/tablet.css';
import { startTabletFold } from './lib/tablet';

// after a new deploy, an open tab may ask for a code chunk that no longer exists: reload once. A page that is itself the result of a reload
// does not reload again, so a chunk that stays missing cannot loop. Nothing is stored.
window.addEventListener('vite:preloadError', (e) => {
  if (!shouldReload(performance.getEntriesByType?.('navigation')[0] as PerformanceNavigationTiming | undefined)) return;
  e.preventDefault();
  location.reload();
});

// a link that opens a page loads with the controls folded on a tablet, as the page would fold them
startTabletFold();
loadCatalogue().catch((e) => console.error('catalogue failed', e));
loadFreightCatalogue().catch((e) => console.error('freight catalogue failed', e));
prefetchFirstView();
render(<App />, document.getElementById('app')!);
// the block that shows while the app starts (scripts/site-build.mjs) leaves once the app has painted; the default build has none
requestAnimationFrame(() => requestAnimationFrame(() => document.getElementById('intro')?.remove()));
