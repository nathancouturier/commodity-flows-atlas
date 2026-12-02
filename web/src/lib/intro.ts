/**
 * The sentences that say what the atlas is: the About window prints them under "What the atlas is", and the build writes them into the page's
 * document for a visitor or a crawler that runs no script (scripts/site-build.mjs). One place, so the two cannot differ. Pure: no import,
 * because a node test and the build read this file without the app's bundler.
 */
export const INTRO = "Commodity Flows Atlas is an interactive map of the world's raw material trade and of the freight that moves it: who produces, exports and imports energy, metals and minerals, agricultural goods and fertilisers, and the vessel classes, routes and chokepoints that carry them. Every figure shows its source and its year.";
