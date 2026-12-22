"""Tests of the figures that the hand-written notes of routes.json carry (pipeline/freight/routes_def.json): a note states no
figure that stands in no field of the data.

Two notes carried one: "(>100 Mt/yr)" of guinea-china-bauxite and "400,000 dwt" of brazil-china-vloc-iron-ore. The first is the
history of the route (a field), the second the size of a class (a field of the vessel classes); a note repeats neither.
The pattern tests below read the three text fields (notes, cargoNote, shareNa) of every hand-written route of routes_def.json and
find the figures of five kinds, each written in the ways the notes and the sources write them (a space, a thin space or a comma
between thousands; "Mt", "million tonnes", "tonnes", "t"):

* a rate of tonnes ("Mt/yr", "a year", "per year", "per annum", "annually", "tpa", "Mtpa") has no field behind it in a note and is
  refused;
* a quantity in million tonnes, "Mt" or "kt" ("the 8 million tonne flow") is a flow: the history and the corridor share of the route
  hold it, so a note refuses it;
* a size or a cargo ("180,000 dwt", "75 kdwt", "174,000 cbm", "15,000 t") must be a figure of the route's own data: its definition,
  or the record of its vessel class; a size that reads as 0 fails;
* a draft or a length in feet or metres, a temperature in degrees Fahrenheit, a duration in weeks or days ("43 ft", "13 m",
  "135 F", "2 weeks") is refused: no field of a route holds one except its distance and its days, which a note does not repeat.

The route and the event of the first Simandou cargo are also held to the rule of shared_text_runs.py against the sentences kept of the two
articles they rest on (class NoTextOfTheNewsCopiesItsArticle).

It does not look at percentages (the weights of an index are in the definition), dates, circular numbers, versions, or a count
written in words. The notes of the generated corridors are written by the yearly build and legitimately carry "6.1 Mt, 18.2% of the
167 Mt": they are not in routes_def.json and the test does not read them.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_routes_notes.py"
"""
import datetime
import html
import json
import os
import re
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))
import saved_pages  # noqa: E402
from shared_text_runs import copies  # noqa: E402


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


DEFS = load("pipeline/freight/routes_def.json")
ROUTES = {r["id"]: r for r in load("data/freight/routes.json")}
CLASSES = {c["id"]: c for c in load("data/freight/vessel-classes.json")}
TEXT_FIELDS = ("notes", "cargoNote", "shareNa")

# a number: thousands cut by a comma, a space, a no-break space or a thin space ("250 000", "37,800"), or plain with decimals
NUM = r"(?:\d{1,3}(?:[,    ]\d{3})+|\d+(?:\.\d+)?)"
MASS = r"(?:million\s+tonnes?|Mt|kt|tonnes?|t)"
RATE = re.compile(
    rf"{NUM}\s*{MASS}?\s*(?:/\s*(?:yr|year)\b|a year\b|per (?:year|annum)\b|annually\b|p\.?a\.?(?![\w])|tpa\b|mtpa\b)", re.I)
FLOW = re.compile(rf"(?<![\w.]){NUM}\s*(?:million\s+tonnes?|Mt|kt)\b", re.I)
SIZE = re.compile(rf"(?<![\w.])(?P<n>{NUM})\s*(?P<k>k?)(?P<u>dwt|cbm|t|tonnes?)(?![\w])", re.I)
SMALL = re.compile(rf"(?<![\w.]){NUM}\s*(?:ft|feet|foot|metres?|meters?|m|weeks?|days?|°\s*F|F)(?![\w])", re.I)


def number_of(text):
    """A figure of a note as a plain number: separators of thousands removed."""
    return float(re.sub(r"[,    ]", "", text))


def sizes_of(route):
    """The sizes and cargoes in dwt, cbm or tonnes that the note of a route states, as plain integers."""
    out = []
    for field in TEXT_FIELDS:
        for m in SIZE.finditer(route.get(field) or ""):
            n = number_of(m.group("n"))
            out.append(int(round(n * 1000 if m.group("k") else n)))
    return out


class TheTwoTypedFigures(unittest.TestCase):
    def test_neither_string_is_in_the_hand_written_routes(self):
        with open(os.path.join(ROOT, "pipeline", "freight", "routes_def.json"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn(">100 Mt/yr", text)
        self.assertNotIn("400,000 dwt", text)

    def test_the_built_notes_hold_neither_string_either(self):
        for rid in ("guinea-china-bauxite", "brazil-china-vloc-iron-ore"):
            for field in TEXT_FIELDS:
                note = ROUTES[rid].get(field) or ""
                self.assertNotIn("Mt/yr", note, rid)
                self.assertNotIn("400,000 dwt", note, rid)

    def test_the_built_notes_are_the_hand_written_ones(self):
        by_id = {r["id"]: r for r in DEFS}
        for rid in ("guinea-china-bauxite", "brazil-china-vloc-iron-ore"):
            self.assertEqual(ROUTES[rid]["notes"], by_id[rid]["notes"], rid)


class ThePatternOverEveryNote(unittest.TestCase):
    def test_the_hand_written_routes_are_the_only_ones_read(self):
        self.assertTrue(DEFS)
        for r in DEFS:
            self.assertFalse(r.get("generated"), r["id"])
            self.assertFalse(str(r["id"]).startswith("gen-"), r["id"])
            self.assertIn(r["id"], ROUTES, r["id"])

    def test_no_note_states_a_rate_of_tonnes_per_year(self):
        found = [(r["id"], field, m.group(0)) for r in DEFS for field in TEXT_FIELDS for m in RATE.finditer(r.get(field) or "")]
        self.assertEqual(found, [], "a rate in a note stands in no field of the route: state it from the history, or cut it")

    def test_no_note_states_a_flow_in_tonnes(self):
        found = [(r["id"], field, m.group(0)) for r in DEFS for field in TEXT_FIELDS for m in FLOW.finditer(r.get(field) or "")]
        self.assertEqual(found, [], "a flow in a note stands in no field of the route: the history and the corridor share hold it")

    def test_no_note_states_a_draft_a_temperature_or_a_duration(self):
        found = [(r["id"], field, m.group(0)) for r in DEFS for field in TEXT_FIELDS for m in SMALL.finditer(r.get(field) or "")]
        self.assertEqual(found, [], "a draft, a temperature or a duration in a note stands in no field of the route: cut it or state it from the data")

    def test_every_size_or_cargo_of_a_note_is_a_figure_of_the_data_of_the_route(self):
        missing = []
        for r in DEFS:
            sizes = sizes_of(r)
            if not sizes:
                continue
            route = ROUTES[r["id"]]
            # the figure as the data writes it: 182000 in a class, "182,000 dwt" in a definition (commas removed here)
            haystack = [json.dumps(route.get("definition") or {}).replace(",", ""), json.dumps(CLASSES.get(route["vclass"]) or {})]
            for size in sizes:
                if size <= 0:
                    missing.append((r["id"], size, "a size that reads as 0 is a figure the test could not read"))
                elif not any(re.search(rf"(?<!\d){size}(?!\d)", h) for h in haystack):
                    missing.append((r["id"], size))
        self.assertEqual(missing, [], "a size or a cargo that neither the definition nor the vessel class of the route holds")

    def test_the_patterns_find_what_they_are_meant_to(self):
        # the two strings of the first correction
        self.assertTrue(RATE.search("Largest bauxite flow (>100 Mt/yr); mainly Capesize"))
        self.assertTrue(RATE.search("about 12 Mt a year"))
        self.assertFalse(RATE.search("it weighs 35% in the Capesize timecharter average"))
        # the other ways to write a rate, and a flow
        for text in ("110 million tonnes per annum", "12 Mtpa", "12 Mt annually", "8 tpa", "110 million tonnes a year", "12 Mt/yr", "1 200 Mt per year"):
            self.assertTrue(RATE.search(text), text)
        for text in ("the 8 million tonne flow", "a flow of 12 Mt", "300 kt", "8 million tonnes"):
            self.assertTrue(FLOW.search(text), text)
        for text in ("Columbia River draft limit ~43 ft", "channel draft ~34 ft", "adds ~ 2 weeks each way", "minimum 13 m arrival draft", "heated to 135 F", "10 days", "135 °F"):
            self.assertTrue(SMALL.search(text), text)
        # what is not a figure of these kinds: a date, a weight in an index, a code, a circular
        for text in ("on 6 April 2026", "5 May 2026", "it weighs 12.5% in the S11TC", "Baltic Exchange Circular 35/25", "TD3C, HS7TC and C5TC", "version 7.09", "the 24 December 2025"):
            for pattern in (RATE, FLOW, SMALL):
                self.assertFalse(pattern.search(text), (pattern.pattern[:12], text))
        # sizes, as plain integers: with a comma, a space, a no-break space or a thin space between thousands
        self.assertEqual(sizes_of({"notes": "on 400,000 dwt Valemax and the 75 kdwt tanker"}), [400000, 75000])
        self.assertEqual(sizes_of({"notes": "a 15,000 t parcel and 250 000 dwt and 250 000 dwt and 250 000 dwt and 174,000 cbm"}), [15000, 250000, 250000, 250000, 174000])
        self.assertEqual(sizes_of({"notes": "a 250,000 tonne vessel"}), [250000])
        self.assertEqual(sizes_of({"notes": "a ship of 0 dwt"}), [0], "a size that reads as 0 is returned as 0, and the test refuses it")

    def test_a_size_that_reads_as_zero_does_not_pass_by_accident(self):
        # the old pattern read "250 000 dwt" as 0, and the digit 0 stands in every JSON text
        self.assertNotIn(0, sizes_of({"notes": "250 000 dwt"}))
        self.assertIn(250000, sizes_of({"notes": "250 000 dwt"}))


QUOTATIONS = load("pipeline/tests/fixtures/simandou_news_quotations.json")
# the copies of the two articles saved outside the repository, found through SAVED_PAGES (saved_pages.py): the news item, and the Maritime Executive's
# article of 21 January 2026 that the arrival of the first cargo rests on (saved on 23 November 2026)
SAVED_PAGE = "page.html"
SAVED_ARRIVAL = "maritime_executive_com_article_first_cargo_of_iron_ore_from_giant_simandou_mine__5557d6.txt"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def written(iso):
    """2025-12-03 -> '3 Dec 2025', the way the notes and the page write a day."""
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


class TheNewsRoute(unittest.TestCase):
    """The field pageDate of the route whose source is a news item: the date the page itself gives, never the date of an event its notes tell."""

    NEWS = "simandou-china-iron-ore"

    def test_the_date_is_the_one_the_page_gives_as_its_own(self):
        built = ROUTES[self.NEWS]
        by_id = {r["id"]: r for r in DEFS}
        self.assertEqual(built.get("pageDate"), by_id[self.NEWS].get("pageDate"))
        self.assertRegex(built["pageDate"], r"^\d{4}-\d{2}-\d{2}$")
        item = QUOTATIONS["item"]
        self.assertEqual(built["pageDate"], item["page_date"])
        # the day the page shows and the day in its metadata (a time in a zone ahead of UTC) are one day
        self.assertEqual(item["metadata_published"][:10], item["page_date"])
        self.assertEqual(datetime.datetime.strptime(item["visible_date"], "%d %B %Y").date().isoformat(), item["page_date"])

    def test_the_page_of_the_quotations_is_the_one_of_the_route_and_of_the_registry(self):
        by_id = {r["id"]: r for r in DEFS}
        registry = {s["id"]: s for s in load("data/sources.json")}
        self.assertEqual(QUOTATIONS["item"]["url"], by_id[self.NEWS]["url"])
        self.assertEqual(QUOTATIONS["item"]["url"], registry[by_id[self.NEWS]["s"]]["url"])
        self.assertEqual(QUOTATIONS["item"]["s"], by_id[self.NEWS]["s"])
        self.assertEqual(registry[QUOTATIONS["item"]["s"]]["name"], QUOTATIONS["item"]["title"], "the registry names the page as the page titles itself")

    def test_the_days_of_the_notes_are_dated_by_the_pages_that_state_them(self):
        notes = ROUTES[self.NEWS]["notes"]
        told = re.findall(r"\b\d{1,2} [A-Z][a-z]{2} \d{4}\b", notes)
        left = re.search(r"left Guinea on (December) (\d{1,2})\b", QUOTATIONS["item"]["departure"])
        self.assertTrue(left, "the quotation of the page gives the day the ship left")
        departure = f"{int(left.group(2))} Dec {QUOTATIONS['item']['page_date'][:4]}"
        # the departure as the page gives it, and the day of the article that reports the arrival: no other day, and never the arrival
        # of the ship as a day (the article says "earlier this week")
        self.assertEqual(told, [departure, written(QUOTATIONS["arrival"]["published"])])
        self.assertIn("earlier this week", QUOTATIONS["arrival"]["statement"])

    def test_the_quotations_are_in_the_saved_page_when_it_is_on_the_machine(self):
        path, = saved_pages.require(self, SAVED_PAGE)
        with open(path, encoding="utf-8", errors="replace") as f:
            raw = f.read()
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw)).replace("&#8217;", "’")
        item = QUOTATIONS["item"]
        self.assertIn(item["metadata_published"], raw)
        self.assertIn(item["visible_date"], text)
        for key in ("title", "destination", "ramp_up"):
            self.assertIn(item[key].replace("’", "’"), text, key)
        self.assertIn(item["departure"].split(". ")[0], text)

    def test_the_sentence_of_the_arrival_is_in_the_saved_article_when_it_is_on_the_machine(self):
        """The note names the Maritime Executive of 21 January 2026 for the arrival; the route's closing line links the news item only (a route
        record carries one source), and the article is linked from the event page. Its sentence, its address and its date are compared with the copy."""
        path, = saved_pages.require(self, SAVED_ARRIVAL)
        with open(path, encoding="utf-8") as f:
            saved = f.read()
        arrival = QUOTATIONS["arrival"]
        self.assertTrue(saved.startswith(f"URL: {arrival['url']}"), "the copy is the article the fixture names")
        self.assertIn(arrival["published"], saved, "the day the article carries")
        self.assertIn(re.sub(r"\s+", " ", arrival["statement"]), re.sub(r"\s+", " ", saved))
        events = {e["id"]: e for e in load("data/freight/events.json")}
        self.assertIn(arrival["url"], [a["url"] for a in events["simandou-first-2025"]["also"]], "the page the note names is linked from the event")

    def test_no_route_carries_a_field_date(self):
        self.assertEqual([rid for rid, r in ROUTES.items() if "date" in r], [])
        self.assertEqual([rid for rid, r in ROUTES.items() if "pageDate" in r and rid != self.NEWS], [])


def strings_of(value, name):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from strings_of(v, f"{name}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from strings_of(v, f"{name}.{i}")
    elif isinstance(value, str) and not value.startswith("http"):
        yield name, value


def texts_of_the_news(files=("pipeline/freight", "data/freight")):
    """(name, text) of every text of the route and of the event of the first Simandou cargo, hand-kept and built; an address is not a text."""
    for folder in files:
        routes = load(folder + ("/routes_def.json" if folder == "pipeline/freight" else "/routes.json"))
        route = next(r for r in routes if r["id"] == TheNewsRoute.NEWS)
        event = next(e for e in load(folder + "/events.json") if e["id"] == "simandou-first-2025")
        yield from strings_of(route, f"{folder} route")
        yield from strings_of(event, f"{folder} event")


def sentences_kept():
    """(address, sentences) of the two articles as the fixture keeps them."""
    item, arrival = QUOTATIONS["item"], QUOTATIONS["arrival"]
    return [(item["url"], [item[k] for k in ("title", "departure", "destination", "ramp_up")]), (arrival["url"], [arrival["statement"]])]


def beside(texts, articles):
    return ((name, text, address, passages) for name, text in texts for address, passages in articles)


class NoTextOfTheNewsCopiesItsArticle(unittest.TestCase):
    """The rule of shared_text_runs.py for the route and the event of the first Simandou cargo: no text of either shares a run of more than five words
    with a sentence kept of the two articles, nor with the saved articles where they are on the machine."""

    def test_no_text_shares_a_run_of_six_words_with_a_sentence_kept_of_the_two_articles(self):
        texts = list(texts_of_the_news())
        self.assertIn("pipeline/freight route.notes", [name for name, _ in texts])
        self.assertIn("data/freight event.impact", [name for name, _ in texts])
        self.assertEqual(copies(beside(texts, sentences_kept())), [])

    def test_the_note_put_back_as_it_stood_is_found_by_name(self):
        today = "The news item reports that 2.5 years are planned for the ramp-up."
        former = "The news item says the ramp-up is planned over the next 2.5 years."
        name, note = next(x for x in texts_of_the_news() if x[0] == "pipeline/freight route.notes")
        self.assertIn(today, note)
        found = copies(beside([(name, note.replace(today, former))], sentences_kept()))
        self.assertEqual([line.split(":")[0] for line in found], [name])

    def test_no_text_shares_a_run_of_six_words_with_a_saved_article_when_the_articles_are_on_the_machine(self):
        """Run only where the articles are saved: neither saved, skipped; one saved, failed with the missing one named."""
        names = {QUOTATIONS["item"]["url"]: SAVED_PAGE, QUOTATIONS["arrival"]["url"]: SAVED_ARRIVAL}
        paths = {address: saved_pages.find(name) for address, name in names.items()}
        missing = [names[a] for a, p in paths.items() if p is None]
        if len(missing) == len(paths):
            self.skipTest(saved_pages.message(*missing))
        self.assertEqual(missing, [], "only one of the two saved articles is on this machine")
        articles = []
        for address, path in paths.items():
            with open(path, encoding="utf-8", errors="replace") as f:
                raw = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", " ", f.read())
            articles.append((address, [html.unescape(re.sub(r"<[^>]+>", " ", raw))]))
        self.assertEqual(copies(beside(texts_of_the_news(), articles)), [])


if __name__ == "__main__":
    unittest.main()
