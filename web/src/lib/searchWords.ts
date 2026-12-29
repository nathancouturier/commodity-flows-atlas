/**
 * The words the search knows besides the names printed on the site: the names in French, which are in the search only (a French word finds the English
 * page), other names of cargoes, countries, ports and regions, and the words of the trade the atlas has no page for. Hand-written, one string for each thing, the
 * names separated by a comma. The browser gets them with the search file (`WORDS`).
 *
 * The French names of the countries are typed here and not asked of the browser (`Intl.DisplayNames`): a browser built without the French names answers
 * with the code or with the English name, without an error, and a country could then not be found. scripts/search-words.test.mjs reads this table against the names that
 * Node gives. A country with no row has the same name in both languages, accents apart ("Canada", "Nigeria", "Philippines").
 *
 * No import: the tests run this file as it is.
 */

const SPLIT = new Map<string, string[]>();
/** The names of one string of these tables. The same string gives the same list: the French name of a country is asked for by each of its assets. */
export function names(s: string | undefined): string[] {
  let l = SPLIT.get(s ?? '');
  if (!l) SPLIT.set(s ?? '', (l = s ? s.split(', ') : []));
  return l;
}

/** By ISO3 code. */
export const FRENCH_COUNTRY: Record<string, string> = {
  ALA: 'Îles Åland',
  ALB: 'Albanie',
  DZA: 'Algérie',
  ASM: 'Samoa américaines',
  AND: 'Andorre',
  ATG: 'Antigua-et-Barbuda',
  ARG: 'Argentine',
  ARM: 'Arménie',
  AUS: 'Australie',
  AUT: 'Autriche',
  AZE: 'Azerbaïdjan',
  BHR: 'Bahreïn',
  BRB: 'Barbade',
  BLR: 'Biélorussie',
  BEL: 'Belgique',
  BMU: 'Bermudes',
  BTN: 'Bhoutan',
  BOL: 'Bolivie',
  BIH: 'Bosnie-Herzégovine',
  IOT: "Territoire britannique de l'océan Indien",
  BRA: 'Brésil',
  VGB: 'Îles Vierges britanniques',
  BGR: 'Bulgarie',
  CPV: 'Cap-Vert',
  KHM: 'Cambodge',
  CMR: 'Cameroun',
  CYM: 'Îles Caïmans',
  CAF: 'République centrafricaine, Centrafrique',
  TCD: 'Tchad',
  CHL: 'Chili',
  CHN: 'Chine',
  COL: 'Colombie',
  COM: 'Comores',
  COG: 'Congo-Brazzaville, République du Congo',
  COK: 'Îles Cook',
  HRV: 'Croatie',
  CYP: 'Chypre',
  CYN: 'Chypre du Nord',
  CZE: 'Tchéquie, République tchèque',
  DNK: 'Danemark',
  DMA: 'Dominique',
  DOM: 'République dominicaine',
  COD: 'Congo-Kinshasa, République démocratique du Congo, RDC, RD Congo',
  ECU: 'Équateur',
  EGY: 'Égypte',
  SLV: 'Salvador',
  GNQ: 'Guinée équatoriale',
  ERI: 'Érythrée',
  EST: 'Estonie',
  ETH: 'Éthiopie',
  EU27: 'Union européenne, UE',
  FRO: 'Îles Féroé',
  FLK: 'Îles Malouines, Malouines',
  FJI: 'Fidji, Îles Fidji',
  FIN: 'Finlande',
  PYF: 'Polynésie française, Tahiti',
  ATF: 'Terres australes françaises',
  GMB: 'Gambie',
  GEO: 'Géorgie',
  DEU: 'Allemagne',
  GRC: 'Grèce',
  GRL: 'Groenland',
  GRD: 'Grenade',
  GGY: 'Guernesey',
  GIN: 'Guinée, Guinée-Conakry',
  GNB: 'Guinée-Bissau',
  HMD: 'Îles Heard-et-MacDonald',
  HUN: 'Hongrie',
  ISL: 'Islande',
  IND: 'Inde',
  IDN: 'Indonésie',
  IRQ: 'Irak',
  IRL: 'Irlande',
  IMN: 'Île de Man',
  ITA: 'Italie',
  JAM: 'Jamaïque',
  JPN: 'Japon',
  JOR: 'Jordanie',
  KAS: 'Glacier de Siachen',
  KWT: 'Koweït',
  KGZ: 'Kirghizstan, Kirghizistan',
  LVA: 'Lettonie',
  LBN: 'Liban',
  LBY: 'Libye',
  LTU: 'Lituanie',
  MYS: 'Malaisie',
  MLT: 'Malte',
  MHL: 'Îles Marshall',
  MRT: 'Mauritanie',
  MUS: 'Maurice, Île Maurice',
  MEX: 'Mexique',
  FSM: 'Micronésie',
  MDA: 'Moldavie',
  MNG: 'Mongolie',
  MAR: 'Maroc',
  MMR: 'Birmanie',
  MNP: 'Îles Mariannes du Nord',
  NAM: 'Namibie',
  NLD: 'Pays-Bas, Hollande',
  NCL: 'Nouvelle-Calédonie',
  NZL: 'Nouvelle-Zélande',
  NFK: 'Île Norfolk',
  PRK: 'Corée du Nord',
  MKD: 'Macédoine du Nord, Macédoine',
  NOR: 'Norvège',
  PLW: 'Palaos',
  PSE: 'Territoires palestiniens',
  PNG: 'Papouasie-Nouvelle-Guinée',
  PER: 'Pérou',
  PCN: 'Îles Pitcairn',
  POL: 'Pologne',
  PRI: 'Porto Rico',
  ROU: 'Roumanie',
  RUS: 'Russie, Fédération de Russie',
  SGS: 'Géorgie du Sud-et-les Îles Sandwich du Sud',
  SHN: 'Sainte-Hélène',
  LCA: 'Sainte-Lucie',
  SMR: 'Saint-Marin',
  STP: 'Sao Tomé-et-Principe',
  SAU: 'Arabie saoudite',
  SRB: 'Serbie',
  SGP: 'Singapour',
  SXM: 'Saint-Martin (partie néerlandaise)',
  SVK: 'Slovaquie',
  SVN: 'Slovénie',
  SLB: 'Îles Salomon',
  SOM: 'Somalie',
  ZAF: 'Afrique du Sud',
  KOR: 'Corée du Sud, Corée',
  SSD: 'Soudan du Sud',
  ESP: 'Espagne',
  BLM: 'Saint-Barthélemy',
  MAF: 'Saint-Martin',
  KNA: 'Saint-Christophe-et-Niévès',
  SPM: 'Saint-Pierre-et-Miquelon',
  VCT: 'Saint-Vincent-et-les Grenadines',
  SDN: 'Soudan',
  SWE: 'Suède',
  CHE: 'Suisse',
  SYR: 'Syrie',
  TJK: 'Tadjikistan',
  TZA: 'Tanzanie',
  THA: 'Thaïlande',
  TLS: 'Timor oriental',
  TTO: 'Trinité-et-Tobago',
  TUN: 'Tunisie',
  TUR: 'Turquie',
  TCA: 'Îles Turques-et-Caïques',
  VIR: 'Îles Vierges des États-Unis, Îles Vierges américaines',
  UGA: 'Ouganda',
  ARE: 'Émirats arabes unis, Émirats, EAU',
  GBR: 'Royaume-Uni, Grande-Bretagne, Angleterre',
  USA: "États-Unis, États-Unis d'Amérique, Amérique",
  UZB: 'Ouzbékistan',
  VAT: 'État de la Cité du Vatican',
  VNM: 'Viêt Nam',
  WLF: 'Wallis-et-Futuna',
  ESH: 'Sahara occidental',
  ZMB: 'Zambie',
};

/** The adjectives of the countries that trade the most, in English and in French: "Chinese steel", "blé russe". The French feminine is made from the masculine (search.ts). */
export const ADJECTIVE: Record<string, [english: string, french?: string]> = {
  CHN: ['Chinese', 'chinois'], AUS: ['Australian', 'australien'], USA: ['American', 'américain'], BRA: ['Brazilian', 'brésilien'], IND: ['Indian', 'indien'],
  IDN: ['Indonesian', 'indonésien'], RUS: ['Russian', 'russe'], JPN: ['Japanese', 'japonais'], KOR: ['Korean, South Korean', 'coréen, sud-coréen'],
  CAN: ['Canadian', 'canadien'], SAU: ['Saudi', 'saoudien'], NLD: ['Dutch', 'néerlandais, hollandais'], MYS: ['Malaysian', 'malaisien'],
  ARE: ['Emirati', 'émirien'], DEU: ['German', 'allemand'], ZAF: ['South African', 'sud-africain'], FRA: ['French', 'français'],
  TUR: ['Turkish', 'turc, turque'], TWN: ['Taiwanese', 'taïwanais'], IRQ: ['Iraqi', 'irakien'], ITA: ['Italian', 'italien'], ESP: ['Spanish', 'espagnol'],
  GBR: ['British, English', 'britannique, anglais'], VNM: ['Vietnamese', 'vietnamien'], BEL: ['Belgian', 'belge'], PHL: ['Philippine, Filipino', 'philippin'],
  MEX: ['Mexican', 'mexicain'], THA: ['Thai', 'thaïlandais'], KAZ: ['Kazakh'], QAT: ['Qatari', 'qatarien'], OMN: ['Omani', 'omanais'],
  UKR: ['Ukrainian', 'ukrainien'], NOR: ['Norwegian', 'norvégien'], COL: ['Colombian', 'colombien'], GIN: ['Guinean', 'guinéen'], NGA: ['Nigerian'],
  ARG: ['Argentine, Argentinian', 'argentin'], POL: ['Polish', 'polonais'], EGY: ['Egyptian', 'égyptien'], MAR: ['Moroccan', 'marocain'],
  KWT: ['Kuwaiti', 'koweïtien'], MNG: ['Mongolian', 'mongol'], DZA: ['Algerian', 'algérien'], PER: ['Peruvian', 'péruvien'], SWE: ['Swedish', 'suédois'],
  CHL: ['Chilean', 'chilien'], AGO: ['Angolan', 'angolais'], PAK: ['Pakistani', 'pakistanais'], GRC: ['Greek', 'grec, grecque'], LBY: ['Libyan', 'libyen'],
  ROU: ['Romanian', 'roumain'], BGD: ['Bangladeshi', 'bangladais'], MOZ: ['Mozambican', 'mozambicain'], VEN: ['Venezuelan', 'vénézuélien'],
  FIN: ['Finnish', 'finlandais'], BGR: ['Bulgarian', 'bulgare'], IRN: ['Iranian', 'iranien'], DNK: ['Danish', 'danois'], BLR: ['Belarusian', 'biélorusse'],
  UZB: ['Uzbek', 'ouzbek'], NZL: ['', 'néo-zélandais'], CIV: ['Ivorian', 'ivoirien'], GHA: ['Ghanaian', 'ghanéen'], GAB: ['Gabonese', 'gabonais'],
  SEN: ['Senegalese', 'sénégalais'], CMR: ['Cameroonian', 'camerounais'], MRT: ['Mauritanian', 'mauritanien'], JOR: ['Jordanian', 'jordanien'],
  TUN: ['Tunisian', 'tunisien'], ZMB: ['Zambian', 'zambien'], COD: ['Congolese', 'congolais'], PRY: ['Paraguayan', 'paraguayen'],
  URY: ['Uruguayan', 'uruguayen'], NAM: ['Namibian', 'namibien'], MMR: ['Burmese', 'birman'],
};

/** The words of the regions of the country list besides their English names, by the whole name of a region or by a word of it; the list has no region called Oceania. */
const OCEANIA = 'Oceania, Océanie';
const LATIN_AMERICA = 'Latin America, Amérique latine';
export const FRENCH_REGION: Record<string, string> = {
  Africa: 'Afrique, African, africain', America: 'Amérique', Asia: 'Asie, Asian, asiatique', Caribbean: 'Caraïbes', Europe: 'Europe, European, européen',
  Australia: OCEANIA, Melanesia: OCEANIA, Micronesia: OCEANIA, Polynesia: OCEANIA,
  'Northern Africa': 'North Africa, Afrique du Nord', 'Western Africa': "Afrique de l'Ouest", 'Eastern Africa': "Afrique de l'Est", 'Middle Africa': 'Central Africa, Afrique centrale',
  'Southern Africa': 'Afrique australe', 'Northern America': 'North America, Amérique du Nord', 'Central America': `Amérique centrale, ${LATIN_AMERICA}`,
  'South America': `Amérique du Sud, ${LATIN_AMERICA}`, 'Eastern Asia': "Asie de l'Est", 'South-Eastern Asia': 'Asie du Sud-Est', 'Southern Asia': 'Asie du Sud',
  'Central Asia': 'Asie centrale', 'Northern Europe': 'Europe du Nord', 'Southern Europe': 'Europe du Sud', 'Eastern Europe': "Europe de l'Est", 'Western Europe': "Europe de l'Ouest",
};

/** Other names of ports, in French or in English, by the name the atlas gives them (from the files it is built from: "Genova", "Gotthenburg"). */
export const PORT_NAMES: Record<string, string> = {
  Alexandria: 'Alexandrie', Algeciras: 'Algésiras', Antwerp: 'Anvers', Barcelona: 'Barcelone', Bremen: 'Brême', Calcutta: 'Kolkata', Damietta: 'Damiette', Genova: 'Genoa, Gênes',
  Gotthenburg: 'Gothenburg, Göteborg', Hamburg: 'Hambourg', 'Ho Chi Minh City': 'Saigon', Jeddah: 'Djeddah', Livorno: 'Livourne, Leghorn',
  Mumbai: 'Bombay', 'New Orleans': 'Nouvelle-Orléans', Petersburg: 'Saint-Pétersbourg', Piraeus: 'Le Pirée', Taranto: 'Tarente', Valencia: 'Valence', Yangon: 'Rangoon',
};

/** The regions of the freight routes, by the words the name of a region holds: the short names that charterers use, and the French ones. */
export const ROUTE_REGION: Record<string, { en?: string; fr?: string }> = {
  'Middle East Gulf': { en: 'MEG, AG, Persian Gulf', fr: 'golfe Persique, golfe arabo-persique, Moyen-Orient' },
  'US Gulf': { en: 'USG, USGC, Gulf of Mexico', fr: 'golfe du Mexique' },
  'US West Coast': { en: 'USWC' },
  'US Atlantic Coast': { en: 'USAC, USEC, US East Coast' },
  'South America': { fr: 'Amérique du Sud' },
  'East coast South America': { en: 'ECSA' },
  'West coast South America': { en: 'WCSA' },
  'West Africa': { en: 'WAF', fr: "Afrique de l'Ouest" },
  'East Africa': { fr: "Afrique de l'Est" },
  'North Pacific': { en: 'NOPAC', fr: 'Pacifique Nord' },
  'UK-Continent': { en: 'UKC' },
  'North-West Europe': { en: 'NWE', fr: 'Europe du Nord-Ouest' },
  Mediterranean: { fr: 'Méditerranée' },
  'Black Sea': { fr: 'mer Noire' },
  'Red Sea': { fr: 'mer Rouge' },
  'North Sea': { fr: 'mer du Nord' },
  Baltic: { fr: 'mer Baltique' },
  'South-East Asia': { fr: 'Asie du Sud-Est' },
  'Far East': { fr: 'Extrême-Orient' },
};

/** By commodity page. A page that holds several products has the names of each ("ammoniac" is on the page of urea). */
export const FRENCH_COMMODITY: Record<string, string> = {
  'crude-oil': 'pétrole brut, pétrole, brut, condensat',
  'refined-products': 'produits raffinés, produits pétroliers, gazole, essence, kérosène, carburéacteur, carburant, fioul, fioul lourd, fioul domestique, mazout, naphta, lubrifiants',
  lng: 'GNL, gaz naturel liquéfié',
  'natural-gas': 'gaz naturel, gaz',
  lpg: 'GPL, gaz de pétrole liquéfié, propane, butane',
  'thermal-coal': 'charbon, charbon thermique, charbon vapeur, houille, lignite',
  uranium: 'uranium',
  'iron-ore': 'minerai de fer, boulettes de minerai de fer',
  'met-coal': 'charbon à coke, charbon cokéfiable, charbon métallurgique, coke',
  steel: 'acier, produits sidérurgiques, sidérurgie, aciérie, acier inoxydable, inox, tôle, bobine, billette, brame',
  'ferrous-scrap': 'ferraille, déchets ferreux',
  'pig-iron': 'fonte, fonte brute, préréduit, fer de réduction directe',
  copper: 'cuivre',
  aluminium: 'aluminium',
  bauxite: 'bauxite, minerai de bauxite, alumine',
  nickel: 'nickel',
  zinc: 'zinc',
  lead: 'plomb',
  tin: 'étain',
  lithium: 'lithium',
  cobalt: 'cobalt',
  'rare-earths': 'terres rares, néodyme',
  manganese: 'manganèse, minerai de manganèse',
  chromium: 'chrome, minerai de chrome',
  'ferro-alloys': 'ferro-alliages, ferroalliages, ferrosilicium',
  molybdenum: 'molybdène',
  graphite: 'graphite, graphite naturel',
  gold: 'or',
  silver: 'argent',
  pgm: 'métaux du groupe du platine, platinoïdes, platine, palladium, rhodium',
  wheat: 'blé, blé tendre, blé dur, blé meunier, blé fourrager, froment, farine, farine de blé, céréales',
  corn: 'maïs, drêches, céréales',
  barley: 'orge, orge brassicole, orge fourragère, céréales',
  sorghum: 'sorgho, céréales',
  soybeans: 'soja, graines de soja, fèves de soja, oléagineux',
  soymeal: 'tourteau de soja, farine de soja',
  soyoil: 'huile de soja, huiles végétales',
  rice: 'riz, céréales',
  pulses: 'légumineuses, légumes secs, pois, pois chiches, lentilles, haricots, fèves',
  sugar: 'sucre, sucre blanc, sucre roux, sucre de canne, sucre de betterave',
  coffee: 'café',
  cocoa: 'cacao, fèves de cacao',
  cotton: 'coton',
  'palm-oil': 'huile de palme, huiles végétales',
  sunflower: 'tournesol, huile de tournesol, tourteau de tournesol, huiles végétales, oléagineux',
  rapeseed: 'colza, huile de colza, tourteau de colza, huiles végétales, oléagineux',
  potash: 'potasse, chlorure de potassium, sulfate de potassium, engrais potassiques, engrais',
  phosphate: 'phosphate naturel, acide phosphorique, engrais',
  urea: "urée, ammoniac, nitrate d'ammonium, ammonitrate, sulfate d'ammonium, engrais azotés, engrais",
  sulphur: 'soufre, engrais',
  npk: 'engrais composés, engrais',
};

/**
 * The customs groups of the lanes whose page holds several: the other names of each, in English and in French. A lane of a page with one group is found by
 * the names of its page.
 */
export const GROUP_WORDS: Record<string, { en?: string; fr?: string }> = {
  coal: { en: 'thermal coal, steam coal, metallurgical coal, coking coal', fr: 'charbon, charbon thermique, charbon à coke, houille' },
  coke: { en: 'metallurgical coke', fr: 'coke' },
  'copper-ore': { en: 'copper ore', fr: 'concentré de cuivre, minerai de cuivre' },
  'copper-refined': { en: 'copper cathode, copper metal', fr: 'cuivre raffiné, cathode de cuivre' },
  bauxite: { fr: 'bauxite' },
  alumina: { fr: 'alumine' },
  'nickel-ore': { fr: 'minerai de nickel' },
  'nickel-int': { en: 'nickel matte, MHP', fr: 'matte de nickel' },
  'nickel-fe': { en: 'ferronickel, nickel pig iron', fr: 'ferronickel, ferro-nickel' },
  spodumene: { en: 'lithium ore', fr: 'spodumène, minerai de lithium' },
  lithium: { fr: 'carbonate de lithium, hydroxyde de lithium' },
  'zinc-ore': { en: 'zinc ore', fr: 'concentré de zinc, minerai de zinc' },
  'zinc-metal': { en: 'zinc metal, refined zinc', fr: 'zinc brut' },
  'lead-ore': { en: 'lead ore', fr: 'concentré de plomb, minerai de plomb' },
  'lead-metal': { en: 'lead metal, refined lead', fr: 'plomb brut' },
  'tin-metal': { en: 'tin metal, refined tin', fr: 'étain brut' },
  'tin-ore': { en: 'tin ore, cassiterite', fr: "concentré d'étain, minerai d'étain" },
  'ferro-chromium': { en: 'ferrochrome, FeCr', fr: 'ferrochrome, ferro-chrome' },
  'ferro-manganese': { en: 'ferromanganese, FeMn', fr: 'ferromanganèse' },
  'silico-manganese': { en: 'silicomanganese, SiMn', fr: 'silicomanganèse' },
  'ferro-silicon': { en: 'ferrosilicon, FeSi', fr: 'ferrosilicium' },
  'pig-iron': { fr: 'fonte, fonte brute' },
  dri: { en: 'DRI, HBI, sponge iron', fr: 'préréduit, fer de réduction directe' },
  rapeseed: { en: 'canola', fr: 'colza, graines de colza' },
  'rapeseed-oil': { fr: 'huile de colza' },
  'rapeseed-meal': { en: 'canola meal', fr: 'tourteau de colza' },
  'sunflower-seed': { fr: 'tournesol, graines de tournesol' },
  'sunflower-oil': { fr: 'huile de tournesol' },
  'sunflower-meal': { fr: 'tourteau de tournesol' },
  potash: { en: 'potash, MOP, muriate of potash', fr: 'potasse, chlorure de potassium' },
  'potassium-sulphate': { en: 'sulphate of potash, potassium sulfate', fr: 'sulfate de potassium' },
  'phosphate-rock': { fr: 'phosphate naturel' },
  dap: { en: 'diammonium phosphate', fr: 'phosphate diammonique' },
  'monoammonium-phosphate': { en: 'monoammonium phosphate', fr: 'phosphate monoammonique' },
  superphosphates: { en: 'TSP, triple superphosphate' },
  'phosphoric-acid': { fr: 'acide phosphorique' },
  urea: { fr: 'urée' },
  ammonia: { fr: 'ammoniac' },
  'ammonium-nitrate': { en: 'AN', fr: "nitrate d'ammonium, ammonitrate" },
  'ammonium-nitrate-limestone': { en: 'calcium ammonium nitrate' },
  uan: { en: 'urea ammonium nitrate', fr: 'solution azotée' },
  'ammonium-sulphate': { en: 'ammonium sulfate', fr: "sulfate d'ammonium" },
  npk: { fr: 'engrais composés, engrais NPK' },
  'npk-two-nutrient': { fr: 'engrais composés' },
};

/** By chokepoint. */
export const FRENCH_PASSAGE: Record<string, string> = {
  hormuz: "détroit d'Ormuz, Ormuz",
  malacca: 'détroit de Malacca',
  singapore: 'détroit de Singapour',
  sunda: 'détroit de la Sonde',
  lombok: 'détroit de Lombok',
  suez: 'canal de Suez',
  'bab-el-mandeb': 'détroit de Bab el-Mandeb',
  panama: 'canal de Panama',
  bosphorus: 'Bosphore, Dardanelles, détroits turcs, détroit du Bosphore, détroit des Dardanelles',
  'danish-straits': 'détroits danois, Øresund, Grand Belt',
  gibraltar: 'détroit de Gibraltar',
  dover: 'pas de Calais, détroit du pas de Calais, détroit de Douvres, Manche',
  'cape-good-hope': 'cap de Bonne-Espérance',
  'cape-horn': 'cap Horn',
  'taiwan-strait': 'détroit de Taïwan, détroit de Formose',
  'korea-strait': 'détroit de Corée',
  makassar: 'détroit de Macassar, détroit de Makassar',
  luzon: 'détroit de Luçon',
  bohai: 'détroit de Bohai',
  yucatan: 'canal du Yucatan, détroit du Yucatan',
  kerch: 'détroit de Kertch',
  magellan: 'détroit de Magellan',
  mindoro: 'détroit de Mindoro',
  tsugaru: 'détroit de Tsugaru',
  ombai: "détroit d'Ombai",
  mona: 'canal de la Mona, passage de la Mona',
  windward: 'passage du Vent, canal du Vent',
  balabac: 'détroit de Balabac',
  torres: 'détroit de Torres',
  bering: 'détroit de Béring',
};

/** The kind of ship of a vessel class, by segment: the names the trade gives it, in English and in French; `whole`: those found only whole, for one of their words is a cargo or of another segment. */
export const SHIP_WORDS: Record<string, { en?: string; fr: string; whole?: string }> = {
  dry: { en: 'bulk carrier, dry bulk carrier, bulker', fr: 'vraquier, vrac sec, navire vraquier' },
  // both numbers: "pétroliers" is a word of the refined products too
  tanker: { fr: 'pétrolier, pétroliers, navire-citerne', whole: 'oil tanker, oil tankers, wet bulk, liquid bulk, vrac liquide, vracs liquides' },
  gas: { fr: 'gazier, navire gazier', whole: 'gas carrier, gas carriers, gas tanker, gas tankers' },
  container: { en: 'containership, box ship', fr: 'porte-conteneurs, navire porte-conteneurs' },
};
/** The classes with a French name of their own ("Capesize" and "Panamax" are the same in French). */
export const FRENCH_VESSEL: Record<string, string> = {
  vlcc: 'superpétrolier',
  vloc: 'minéralier',
  'chemical-tanker': 'chimiquier',
  lng: 'méthanier',
  vlgc: 'butanier, propanier, grand gazier',
  mgc: 'butanier, propanier, gazier moyen',
  container: 'porte-conteneurs',
};

/** The type of an asset. */
export const FRENCH_ASSET: Record<string, string> = {
  field: 'champ, gisement',
  refinery: 'raffinerie',
  'lng-export': 'terminal GNL, terminaux GNL, terminal méthanier, usine de liquéfaction',
  'lng-import': 'terminal GNL, terminaux GNL, terminal méthanier',
  mine: 'mine, gisement',
  smelter: 'fonderie',
  port: 'port',
  storage: 'stockage, dépôt',
  pipeline: 'pipeline, oléoduc, gazoduc',
};
/** The shipping lists of the companies. */
export const FRENCH_SHIPPING: Record<string, string> = {
  'dry-bulk': 'armateur, vrac sec',
  tankers: 'armateur, pétroliers',
  gas: 'armateur, gaziers',
  charterers: 'affréteur',
  brokers: 'courtier maritime',
  terminals: 'terminaux',
};
/** The most common roles of the companies. */
export const FRENCH_ROLE: Record<string, string> = { producer: 'producteur', processor: 'transformateur', refiner: 'raffineur', trader: 'négociant, négoce' };
export const FRENCH_KIND: Record<string, string> = {
  commodity: 'matière première',
  country: 'pays',
  route: 'fret, fret maritime, transport maritime, route maritime',
  company: 'société, entreprise, compagnie',
  event: 'événement',
  price: 'prix, cours',
  vessel: 'bateau, bateaux',
};

/** More words for a single result, by its key. */
export const MORE_WORDS: Record<string, string> = {
  'chokepoint:dover': 'English Channel',
  'chokepoint:danish-straits': 'Oresund, Great Belt',
  'chokepoint:panama': 'canaux',
  'chokepoint:suez': 'canaux',
  // the class of the atlas starts at 40,000 dwt and holds both sizes
  'vessel:supramax': 'Handymax',
  'vessel:vloc': 'very large ore carrier, ore carrier',
  'vessel:vlcc': 'very large crude carrier, crude tanker',
  'vessel:lr2': 'long range 2, product tanker',
  'vessel:lr1': 'long range 1, product tanker',
  'vessel:mr': 'medium range, product tanker',
  'vessel:lng': 'LNGC, LNG tanker',
  'vessel:vlgc': 'very large gas carrier, LPG carrier',
  'vessel:mgc': 'MGC, LPG carrier',
  'event:imo-2020-2020': 'bunkers, bunker fuel, VLSFO, HSFO, soutes',
  'event:bdi-record-2008': 'BDI',
  'event:bdi-low-2016': 'BDI',
  'price:nyh-ulsd-d': 'ULSD',
  'price:usgc-ulsd-d': 'ULSD',
  'price:idx-base-metals-m': 'métaux de base',
  'price:idx-precious-m': 'métaux précieux',
  'price:idx-timber-m': "wood, lumber, logs, sawnwood, bois, grumes, bois d'œuvre",
  'price:groundnut-oil-m': "peanut oil, huile d'arachide",
  'price:coconut-oil-m': 'copra oil, huile de coco, huile de coprah',
  'price:palm-kernel-oil-m': 'PKO, huile de palmiste',
  'price:fish-meal-m': 'fishmeal, farine de poisson',
};

/** The words of the marine fuels: they lead to the page of the refined products, whose customs code holds the fuels. `why` stands on the line of the result. */
export const MARINE_FUEL = {
  page: 'refined-products',
  words:
    'bunkers, bunker fuel, bunker oil, bunkering, marine fuel, marine fuel oil, VLSFO, very low sulphur fuel oil, HSFO, high sulphur fuel oil, LSFO, low sulphur fuel oil, ULSFO, HFO, heavy fuel oil, IFO, IFO 380, IFO380, MGO, LSMGO, marine gasoil, MDO, marine diesel, soutes, combustible marin',
  why: 'fuel oil and gasoil, no split by grade',
};

/** The words that ask for a price, without their accents. After a word with no page they are left out ("cement price"); of a cargo with a page and no series the line speaks ("VLSFO price"). */
export const PRICE_WORDS = names('price, prices, prix, cours');

/**
 * Everyday words of the trade that have no page and no price series in the atlas: the list says so. `en`: the English names, the first one the usual one;
 * `fr`: the French names that are not the English one with an accent, and a code that means something else too (BDI is Burundi): for these the line prints the
 * first English name; `near`: the pages that help, by the key of the result, with the reason in two or three words.
 */
export interface NoPageWord {
  en: string;
  fr?: string;
  near?: Record<string, string>;
}
export const NO_PAGE: NoPageWord[] = [
  { en: 'petcoke, petroleum coke, pet coke, green coke, calcined coke', fr: 'coke de pétrole', near: { 'commodity:refined-products': 'made in refineries', 'commodity:thermal-coal': 'a rival fuel' } },
  { en: 'bitumen, asphalt', fr: 'bitume, asphalte', near: { 'commodity:refined-products': 'made in refineries' } },
  { en: 'ethanol, fuel ethanol, bioethanol', near: { 'commodity:corn': 'a raw material', 'commodity:sugar': 'a raw material' } },
  { en: 'methanol', near: { 'commodity:natural-gas': 'a raw material', 'vessel:chemical-tanker': 'carries it' } },
  {
    en: 'biodiesel, biofuel, HVO, renewable diesel, sustainable aviation fuel',
    fr: 'biocarburant, biogazole',
    near: { 'commodity:palm-oil': 'a raw material', 'commodity:rapeseed': 'a raw material', 'commodity:soyoil': 'a raw material' },
  },
  { en: 'used cooking oil, UCO', fr: 'huile de cuisson usagée, huiles usagées' },
  { en: 'cement', fr: 'ciment' },
  { en: 'clinker, cement clinker' },
  { en: 'salt, sea salt, rock salt, road salt', fr: 'sel, sel marin' },
  { en: 'mineral sands, ilmenite, rutile, zircon', fr: 'sables minéralisés' },
  { en: 'woodchips, wood chips, woodchip', fr: 'copeaux de bois, plaquettes de bois' },
  { en: 'wood pellets, biomass, biomass pellets', fr: 'granulés de bois, pellets de bois' },
  { en: 'wood pulp, woodpulp, pulp', fr: 'pâte à papier, pâte de bois' },
  { en: 'sand, silica sand', fr: 'sable' },
  { en: 'aggregates, gravel, crushed stone', fr: 'granulats, gravier' },
  { en: 'gypsum', fr: 'gypse, plâtre' },
  { en: 'limestone', fr: 'calcaire, castine' },
  { en: 'slag, GBFS', fr: 'laitier' },
  { en: 'fly ash, flyash', fr: 'cendres volantes' },
  { en: 'soda ash', fr: 'carbonate de soude' },
  { en: 'caustic soda', fr: 'soude caustique, soude', near: { 'vessel:chemical-tanker': 'carries it' } },
  { en: 'sulphuric acid, sulfuric acid', fr: 'acide sulfurique', near: { 'commodity:sulphur': 'a raw material' } },
  { en: 'green steel', fr: 'acier vert', near: { 'commodity:steel': 'not told apart there' } },
  { en: 'OPEC', fr: 'OPEP', near: { 'commodity:crude-oil': 'its members export it' } },
  { en: 'Baltic Dry Index, Baltic index, BDTI, BCTI', fr: 'BDI', near: { 'price:freight-ppi-m': 'sea freight prices' } },
  { en: 'freight rates, freight costs, shipping rates, shipping costs, charter rates, time charter rates', fr: "taux de fret, taux de fret maritime, coût du fret, taux d'affrètement", near: { 'price:freight-ppi-m': 'sea freight prices' } },
  { en: 'car carrier, ro-ro, PCTC', fr: 'roulier, navire roulier' },
  { en: 'breakbulk, break bulk, general cargo, project cargo', fr: 'marchandises diverses' },
  // goods that no page of the atlas is about: without their row a wrong letter makes "beef" the beet of the sugar page, "pork" a port
  { en: 'rubber, natural rubber', fr: 'caoutchouc, caoutchouc naturel' },
  { en: 'plastics, plastic', fr: 'plastique, matières plastiques' },
  { en: 'paper, cardboard', fr: 'papier, carton' },
  { en: 'glass', fr: 'verre' },
  { en: 'marble, granite', fr: 'marbre' },
  { en: 'cars, motor vehicles, vehicles', fr: 'voitures, véhicules' },
  { en: 'textiles, clothing, wool, silk, leather', fr: 'vêtements, laine, soie, cuir' },
  { en: 'meat, beef, pork, chicken, poultry, eggs, cattle, livestock', fr: 'viande, bœuf, porc, volaille, bétail' },
  { en: 'dairy products, dairy, milk, butter, cheese', fr: 'produits laitiers, lait, beurre, fromage' },
  { en: 'fruit, bananas, apples, oranges', fr: 'fruits, bananes, pommes' },
  { en: 'olive oil', fr: "huile d'olive" },
  { en: 'seafood, salmon, shrimp', fr: 'fruits de mer, saumon, crevettes' },
  { en: 'wine, beer', fr: 'vin, bière' },
  { en: 'tobacco', fr: 'tabac' },
  // "thé" without its accent is the English article
  { en: 'tea' },
];

/** Every table: the build puts them in the file that the search loads (scripts/search-file.mjs), so that the script of the site does not carry them. */
export const WORDS = {
  ADJECTIVE, FRENCH_ASSET, FRENCH_COMMODITY, FRENCH_COUNTRY, FRENCH_KIND, FRENCH_PASSAGE, FRENCH_REGION, FRENCH_ROLE, FRENCH_SHIPPING, FRENCH_VESSEL,
  GROUP_WORDS, MARINE_FUEL, MORE_WORDS, NO_PAGE, PORT_NAMES, ROUTE_REGION, SHIP_WORDS,
};
export type SearchWords = typeof WORDS;
