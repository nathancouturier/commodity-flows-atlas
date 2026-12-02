"""Where a price is quoted: the `prices` lists of the assets (data/infrastructure/*.geojson, typed by hand) are the one source, build_prices.py copies them into
the `at` of the price index, and the price drawer prints "Quoted at <place>" from it. Tracked files only: no raw/, no network.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_infra_prices.py"
"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

import build_prices as P  # noqa: E402

DATA = os.path.join(ROOT, "data", "prices")
INFRA = os.path.join(ROOT, "data", "infrastructure")

# The place a series is quoted at, as its own definition says it. Typed once, here: an asset id -> the words that the `basis` of each series the asset lists must
# hold. An asset that lists a price and is not in this table fails: a new price list is a decision (does the definition name the place?), not an accident.
PLACE_WORDS = {
    "cushing": "Cushing",
    "mont-belvieu": "Mont Belvieu",
    "newcastle": "Newcastle",
    "richards-bay": "Richards Bay",
    "rotterdam": "Rotterdam",
    "new-york-new-jersey": "New York Harbor",
}
# the words of a place that has no asset: a series whose definition says them is quoted at a place the atlas does not hold, and has no `at`.
# "Los Angeles" is one: the EIA defines it as the delivery location "in any port city in southern California", which is wider than the port of Los Angeles
# and Long Beach that the atlas holds, so the port is not named as the place of the two series.
NO_ASSET_WORDS = ("Henry Hub", "Bangkok", "Hanoi", "Title Transfer Facility", "U.S. Gulf Coast", "Gulf", "Los Angeles")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def jload(*parts):
    return json.loads(read(*parts))


def features():
    """[(file name, feature)] of every geojson file of the infrastructure folder, by file name then in the file's order: the test's own reading."""
    out = []
    for name in sorted(os.listdir(INFRA)):
        if name.endswith(".geojson"):
            out += [(name, f) for f in jload(INFRA, name)["features"]]
    return out


def lists_of_the_assets():
    """{series id: [{"t", "id", "n"}]} read again, in the simplest way."""
    out = {}
    for _, f in features():
        p = f["properties"]
        for sid in p.get("prices", []):
            out.setdefault(sid, []).append({"t": p["type"], "id": p["id"], "n": p["name"]})
    return out


def made_meta(sid="x-d", **kw):
    m = {"id": sid, "k": "refined-products", "name": "n", "unit": "USD/gal", "freq": "D", "s": "eia-spot", "start": "2000-01-03", "end": "2010-01-04",
         "note": "n", "basis": "EIA series X: Cushing, OK WTI Spot Price FOB", "kind": "unit-value", "est": [["2010-01", "2010-12"]],
         "stats": {"last": {"v": 1.0, "t": "2010"}}, "dp": 2}
    m.update(kw)
    return m


class AssetsPrices(unittest.TestCase):
    def test_the_table_is_what_the_geojson_files_say(self):
        self.assertEqual(P.assets_prices(), lists_of_the_assets())
        self.assertTrue(P.assets_prices(), "no asset lists a price series")

    def test_a_place_is_the_assets_own_type_id_and_name_in_that_order(self):
        for places in P.assets_prices().values():
            for p in places:
                self.assertEqual(list(p), ["t", "id", "n"])

    def test_the_order_is_the_files_then_the_features(self):
        with tempfile.TemporaryDirectory() as d:
            def feat(i, t, prices):
                return {"type": "Feature", "properties": {"id": i, "name": i.title(), "type": t, "prices": prices}}

            for name, feats in (("b.geojson", [feat("b2", "port", ["s-d"]), feat("b1", "port", ["s-d", "t-d"])]), ("a.geojson", [feat("a1", "storage", ["s-d"])]),
                                ("c.json", [feat("zz", "port", ["s-d"])]), ("d.geojson", [feat("d1", "port", [])])):
                with open(os.path.join(d, name), "w") as f:
                    json.dump({"type": "FeatureCollection", "features": feats}, f)
            got = P.assets_prices(d)
        self.assertEqual([p["id"] for p in got["s-d"]], ["a1", "b2", "b1"])  # a.geojson first, then b.geojson in its own order; c.json is not a geojson file
        self.assertEqual([p["id"] for p in got["t-d"]], ["b1"])
        self.assertEqual(sorted(got), ["s-d", "t-d"])  # an asset with an empty list names nothing

    def test_the_same_place_is_not_listed_twice_for_a_series(self):
        with tempfile.TemporaryDirectory() as d:
            ft = {"type": "Feature", "properties": {"id": "a1", "name": "A", "type": "port", "prices": ["s-d", "s-d"]}}
            with open(os.path.join(d, "x.geojson"), "w") as f:
                json.dump({"type": "FeatureCollection", "features": [ft]}, f)
            self.assertEqual(len(P.assets_prices(d)["s-d"]), 1)


class AtInThePublishedIndex(unittest.TestCase):
    def setUp(self):
        self.idx = jload(DATA, "index.json")
        self.listed = lists_of_the_assets()

    def test_every_at_equals_what_the_assets_lists_say_and_nothing_else_has_one(self):
        for m in self.idx:
            if m["id"] in self.listed:
                self.assertEqual(m.get("at"), self.listed[m["id"]], m["id"])
            else:
                self.assertNotIn("at", m, f"{m['id']}: a place no asset lists")  # an absent key, never an empty list
        self.assertTrue(any("at" in m for m in self.idx))

    def test_every_series_an_asset_lists_is_in_the_index(self):
        self.assertEqual(sorted(set(self.listed) - {m["id"] for m in self.idx}), [])

    def test_the_place_is_named_by_the_series_own_definition(self):
        by = {m["id"]: m for m in self.idx}
        for ft_file, f in features():
            p = f["properties"]
            if not p.get("prices"):
                continue
            self.assertIn(p["id"], PLACE_WORDS, f"{p['id']} ({ft_file}) lists a price and has no entry in PLACE_WORDS: say which words of the series' definition name the place")
            for sid in p["prices"]:
                self.assertIn(PLACE_WORDS[p["id"]], by[sid].get("basis", ""), f"{sid}: its definition does not name {PLACE_WORDS[p['id']]}")

    def test_no_entry_of_the_table_is_unused(self):
        asset_ids = {f["properties"]["id"] for _, f in features() if f["properties"].get("prices")}
        self.assertEqual(sorted(set(PLACE_WORDS) - asset_ids), [], "a place in PLACE_WORDS whose asset lists no price")

    def test_the_los_angeles_port_lists_no_series_and_the_series_quoted_at_los_angeles_have_no_place(self):
        port = next(f["properties"] for _, f in features() if f["properties"]["id"] == "los-angeles-long-beach")
        named = [m for m in self.idx if "Los Angeles" in m.get("basis", "")]
        self.assertTrue(named, "the index holds series quoted at Los Angeles")
        self.assertNotIn("prices", port)
        for m in named:
            self.assertNotIn("at", m, f"{m['id']}: the EIA's Los Angeles is any port city of southern California, not one port")

    def test_a_series_quoted_at_a_place_the_atlas_does_not_hold_has_no_place(self):
        for m in self.idx:
            if any(w in m.get("basis", "") for w in NO_ASSET_WORDS):
                self.assertNotIn("at", m, f"{m['id']}: its definition names a place no asset holds")
        self.assertTrue(any(any(w in m.get("basis", "") for w in NO_ASSET_WORDS) for m in self.idx), "no series with such a definition: the test checks nothing")

    def test_at_stands_right_after_kind_or_before_the_keys_that_follow_the_descriptive_ones(self):
        for m in self.idx:
            if "at" not in m:
                continue
            keys = list(m)
            i = keys.index("at")
            self.assertEqual(keys[i - 1], "kind" if "kind" in m else "basis", m["id"])
            self.assertTrue(set(keys[:i]).isdisjoint(P.AFTER_KIND), m["id"])
            if "dp" in m:
                self.assertEqual(keys[-1], "dp", m["id"])

    def test_the_figures_do_not_carry_it(self):
        for f in jload(DATA, "figures.json").values():
            self.assertNotIn("at", f, f["id"])
        for m in self.idx:
            if "at" in m:
                self.assertNotIn("at", P.figures_of([m]).get(m["k"], {}))
        made = made_meta(at=[{"t": "storage", "id": "cushing", "n": "Cushing"}])
        self.assertNotIn("at", P.figures_of([made])["refined-products"])


class ApplyAt(unittest.TestCase):
    PLACES = {"x-d": [{"t": "storage", "id": "cushing", "n": "Cushing"}]}

    def test_it_sets_at_in_one_place_and_touches_nothing_else(self):
        m = made_meta()
        keys, copy = list(m), json.dumps(m)
        out = P.apply_at([m], self.PLACES)[0]
        self.assertEqual(list(m), keys)
        self.assertEqual(json.dumps(m), copy, "the argument was changed")
        self.assertEqual(list(out), ["id", "k", "name", "unit", "freq", "s", "start", "end", "note", "basis", "kind", "at", "est", "stats", "dp"])
        self.assertEqual({k: v for k, v in out.items() if k != "at"}, m)
        self.assertEqual(out["at"], self.PLACES["x-d"])

    def test_without_a_kind_it_stands_where_kind_would(self):
        m = {k: v for k, v in made_meta().items() if k != "kind"}
        self.assertEqual(list(P.apply_at([m], self.PLACES)[0])[9:12], ["basis", "at", "est"])

    def test_a_series_no_asset_lists_loses_its_at(self):
        stale = made_meta(at=[{"t": "port", "id": "gone", "n": "Gone"}])
        out = P.apply_at([stale], {})[0]
        self.assertNotIn("at", out)
        self.assertEqual({k: v for k, v in stale.items() if k != "at"}, out)

    def test_the_place_does_not_depend_on_how_the_entry_arrived(self):
        want = list(P.apply_at([made_meta()], self.PLACES)[0])
        late = made_meta()
        late["at"] = [{"t": "x", "id": "y", "n": "z"}]  # written last, as a path that appends it would
        self.assertEqual(list(P.apply_at([late], self.PLACES)[0]), want)
        early = {"at": [], **made_meta()}
        self.assertEqual(list(P.apply_at([early], self.PLACES)[0]), want)
        bare = {k: v for k, v in made_meta().items() if k not in ("stats", "dp", "est")}
        self.assertEqual(list(P.apply_at([bare], self.PLACES)[0])[-1], "at")

    def test_it_is_idempotent_and_the_order_of_kind_and_at_does_not_matter(self):
        once = P.apply_at([made_meta()], self.PLACES)
        self.assertEqual(json.dumps(P.apply_at(once, self.PLACES)), json.dumps(once))
        # kind applied after at, and at after kind, give the same entry
        usgs = lambda: made_meta(s="usgs-mcs", basis="Price, average unit value of imports")  # a series whose kind the rule gives
        a = P.apply_kind(P.apply_at([usgs()], self.PLACES))
        b = P.apply_at(P.apply_kind([usgs()]), self.PLACES)
        self.assertEqual(json.dumps(a), json.dumps(b))
        self.assertEqual(list(a[0])[10:12], ["kind", "at"])

    def test_the_place_is_a_copy(self):
        out = P.apply_at([made_meta()], self.PLACES)[0]
        out["at"][0]["n"] = "changed"
        self.assertEqual(self.PLACES["x-d"][0]["n"], "Cushing")


class AtIsKeptByEveryWayOfWritingTheIndex(unittest.TestCase):
    """The weekly job runs the full mode (main()) on GitHub; the add-only mode and the dp refresh write the same index."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = os.path.join(self.tmp.name, "prices")
        shutil.copytree(DATA, self.d)
        self.saved = (P.OUT, P.INFRA_DIR, P.usgs_file, P.freight_series, P.IMF.series, P.metcoal_price_series, sys.argv)
        self.addCleanup(self.restore)

    def restore(self):
        P.OUT, P.INFRA_DIR, P.usgs_file, P.freight_series, P.IMF.series, P.metcoal_price_series, sys.argv = self.saved

    def snapshot(self, folder=None):
        folder = folder or self.d
        out = {}
        for name in sorted(os.listdir(folder)):
            with open(os.path.join(folder, name), "rb") as f:
                out[name] = f.read()
        return out

    def index(self):
        return jload(self.d, "index.json")

    def strip_at(self):
        idx = [{k: v for k, v in m.items() if k != "at"} for m in self.index()]
        with open(os.path.join(self.d, "index.json"), "w") as f:
            json.dump(idx, f, separators=(",", ":"))

    def main_with_no_input(self, **patched):
        """main() with every input missing: the entries of the copy are the ones that failed this run and are kept."""
        P.OUT, P.usgs_file, P.freight_series = self.d, (lambda _d: None), (lambda *a, **k: [])
        P.IMF.series, P.metcoal_price_series = (lambda *a, **k: []), (lambda *a, **k: [])
        sys.argv = ["build_prices.py", os.path.join(self.d, "no-pink.xlsx"), os.path.join(self.d, "no-eia")]
        with contextlib.redirect_stdout(io.StringIO()):
            P.main()

    def test_the_add_only_mode_with_no_id_writes_it_and_a_second_run_changes_no_byte(self):
        self.strip_at()
        before = self.snapshot()
        lines = P.only_mode([], self.d)
        after = self.snapshot()
        self.assertEqual([n for n in before if before[n] != after[n]], ["index.json"])  # the index and nothing else: figures.json is not touched
        self.assertEqual(after["index.json"], self.snapshot(DATA)["index.json"])
        self.assertIn("at gained by", lines[-1])
        again = P.only_mode([], self.d)
        self.assertEqual(self.snapshot(), after)
        self.assertIn("files changed: none", again[-1])

    def test_a_run_changes_the_at_of_an_entry_it_did_not_name_and_nothing_else_of_it(self):
        # the lists of the assets are the source: a run over a copy of the assets that lists one series less takes its place away, and the mode accepts it
        infra = os.path.join(self.tmp.name, "infra")
        shutil.copytree(INFRA, infra)
        path = os.path.join(infra, "storage.geojson")
        doc = jload(path)
        gone = next(f for f in doc["features"] if f["properties"].get("prices"))["properties"]["prices"].pop()
        with open(path, "w") as f:
            json.dump(doc, f)
        P.INFRA_DIR = infra
        before = self.index()
        P.only_mode([], self.d)
        after = self.index()
        self.assertNotIn("at", next(m for m in after if m["id"] == gone))
        for b, a in zip(before, after):
            if b["id"] != gone:
                self.assertEqual(json.dumps(b), json.dumps(a), b["id"])
            else:
                self.assertEqual({k: v for k, v in b.items() if k != "at"}, a)

    def test_the_full_weekly_build_keeps_it_for_the_entries_it_does_not_rebuild(self):
        self.main_with_no_input()
        self.assertEqual(self.snapshot()["index.json"], self.snapshot(DATA)["index.json"])

    def test_the_full_weekly_build_restores_it_where_the_entry_has_lost_it(self):
        self.strip_at()
        self.main_with_no_input()
        self.assertEqual(self.snapshot()["index.json"], self.snapshot(DATA)["index.json"])
        self.assertTrue(any("at" in m for m in self.index()))

    def test_the_full_weekly_build_sets_it_on_a_series_it_rebuilds_from_made_inputs(self):
        # made assets list a made series; main() rebuilds that series (a made reader in place of the tracked cache) and an old one, and the index holds `at` of both
        infra = os.path.join(self.tmp.name, "made-infra")
        os.mkdir(infra)
        place = {"type": "Feature", "properties": {"id": "made-port", "name": "Made port", "type": "port", "prices": ["made-a", "wti-d"]}}
        with open(os.path.join(infra, "ports.geojson"), "w") as f:
            json.dump({"type": "FeatureCollection", "features": [place]}, f)
        P.INFRA_DIR = infra
        doc = {"id": "made-a", "freq": "A", "start": "2000", "v": [float(10 + i) for i in range(12)]}
        meta = made_meta("made-a", freq="A", s="eia-coal", unit="USD/t", start="2000", end="2011", k="met-coal", basis="made")
        for k in ("stats", "dp", "kind", "est"):
            meta.pop(k)
        P.OUT, P.usgs_file, P.freight_series, P.IMF.series = self.d, (lambda _d: None), (lambda *a, **k: []), (lambda *a, **k: [])
        P.metcoal_price_series = lambda *a, **k: [(json.loads(json.dumps(doc)), json.loads(json.dumps(meta)))]
        sys.argv = ["build_prices.py", os.path.join(self.d, "no-pink.xlsx"), os.path.join(self.d, "no-eia")]
        with contextlib.redirect_stdout(io.StringIO()):
            P.main()
        by = {m["id"]: m for m in self.index()}
        self.assertEqual(by["made-a"]["at"], [{"t": "port", "id": "made-port", "n": "Made port"}])
        self.assertEqual(by["wti-d"]["at"], by["made-a"]["at"])  # an old entry, kept: the made list now names it
        self.assertEqual(sorted(m["id"] for m in self.index() if "at" in m), ["made-a", "wti-d"], "an entry kept from the copy still names a place the made lists do not give it")
        self.assertEqual(list(by["made-a"])[list(by["made-a"]).index("at") - 1], "basis")
        self.assertNotIn("at", jload(self.d, "figures.json").get("met-coal", {}))

    def test_the_dp_refresh_keeps_it(self):
        before = self.snapshot()
        self.assertEqual(P.dp_only(self.d), 0)
        self.assertEqual(self.snapshot(), before)


class TheDrawerLine(unittest.TestCase):
    """The line "Quoted at <place>" of the drawer's basis block, read from the source of PriceDrawer.tsx (the browser run is the other proof)."""

    def setUp(self):
        self.src = read(ROOT, "web", "src", "components", "PriceDrawer.tsx")
        self.block = self.src[self.src.index("function BasisBlock"):self.src.index("function Tile(")]
        self.line = self.block[self.block.index("m.basis && <p>"):self.block.index("m.breaks?.length")]  # from the basis paragraph to the list of breaks: the place of the line

    def test_the_line_is_drawn_only_for_a_series_that_has_places_and_is_a_statement(self):
        self.assertRegex(self.block, r"\{!!m\.at\?\.length && \(")
        self.assertIn("Quoted at", self.line)
        # the words the visitor reads are "Quoted at" and the names of the places: strip the expressions (balanced braces) and the tags, and that is all that is left
        text, depth = "", 0
        start = self.line.index('<p class="pd-bs-at">')
        for ch in self.line[start:self.line.index("</p>", start)]:
            depth += ch == "{"
            if depth == 0:
                text += ch
            depth -= ch == "}"
        self.assertEqual(" ".join(re.sub(r"<[^>]*>", " ", text).split()), "Quoted at")

    def test_at_most_two_places_are_printed_and_they_are_separated_by_a_comma(self):
        self.assertIn("m.at.slice(0, 2).map(", self.line)
        self.assertIn("j > 0 && ', '", self.line)

    def test_a_place_is_a_button_of_the_kind_the_route_pages_use_and_selects_the_asset_not_the_series(self):
        self.assertIn('class="port-link"', self.line)
        self.assertIn("title={`Opens the asset page of ${a.n}`}", self.line)
        self.assertIn("select({ kind: 'infra', id: a.id, layer: a.t })", self.line)
        self.assertNotIn("m.id", self.line)  # the asset's id, never the series'
        self.assertNotRegex(self.line, r"<a\b")
        # the same button as RoutePorts.tsx
        routes = read(ROOT, "web", "src", "components", "views", "RoutePorts.tsx")
        self.assertIn('class="port-link" title={`Opens the asset page of ${name}`}', routes)
        self.assertIn("select({ kind: 'infra', id:", routes)

    def test_the_basis_block_is_drawn_for_a_series_that_has_only_a_place(self):
        self.assertIn("d.meta.at?.length", self.block[:self.block.index("if (!noted")])

    def test_the_link_is_styled_by_the_drawers_own_rules_without_a_colour_literal(self):
        # infra.css (the .port-link rule) loads with the views, not with the drawer: a drawer opened first would show plain text. The drawer has its own rules, with
        # the same declarations as .port-link, and imports nothing more (the stylesheet would move into the first load)
        self.assertNotIn("infra.css", self.src)
        infra = read(ROOT, "web", "src", "styles", "infra.css")
        link = infra[infra.index(".port-link {"):]
        link = link[:link.index("}")]
        css = read(ROOT, "web", "src", "styles", "drawers.css")
        muted = css[css.index(".pd-bs .pd-bs-at {"):]
        muted = muted[:muted.index("}")]
        self.assertIn("var(--ink-2)", muted)
        own = css[css.index(".pd-bs-at .port-link {"):]
        own = own[:own.index("}")]
        decl = lambda text: sorted(d.strip() for d in text[text.index("{") + 1:].split(";") if d.strip())
        self.assertEqual(decl(own), decl(link), "the link of the drawer is drawn as the link of the route pages")
        hover = css[css.index(".pd-bs-at .port-link:hover {"):]
        hover = hover[:hover.index("}")]
        for rule in (muted, own, hover):
            self.assertNotRegex(rule, r"#[0-9a-fA-F]{3,8}\b|rgb|hsl")

    def test_nothing_is_stored_and_no_place_is_typed_in_the_drawer(self):
        self.assertNotRegex(self.line, r"localStorage|sessionStorage|indexedDB|location\.")
        for _, f in features():
            p = f["properties"]
            if p.get("prices"):
                self.assertNotIn(p["name"], self.src, "the name of an asset is typed in the drawer")
                self.assertIsNone(re.search(rf"['\"]{re.escape(p['id'])}['\"]", self.src), "the id of an asset is typed in the drawer")
        for sid in lists_of_the_assets():
            self.assertNotRegex(self.line, rf"['\"]{re.escape(sid)}['\"]")

    def test_the_type_of_the_field_is_declared(self):
        types = read(ROOT, "web", "src", "types.ts")
        self.assertIn("at?: { t: InfraType; id: string; n: string }[];", types)


class TheBuilderIsDocumented(unittest.TestCase):
    def test_the_guide_and_the_method_say_where_a_place_comes_from(self):
        guide = " ".join(read(ROOT, "docs", "UPDATING.md").split())
        section = guide[guide.index("### Adding a price series without rebuilding the others"):]
        section = section[:section.index(" ### ", 10)]
        for words in ("`at`", "`assets_prices`", "`prices` lists", "in the full mode as in this one", "never typed in the index", "not copied into `figures.json`"):
            self.assertIn(words, section)
        method = " ".join(read(ROOT, "METHODOLOGY.md").split())
        self.assertEqual(method.count("**Where a price is quoted.**"), 1)
        bullet = method[method.index("**Where a price is quoted.**"):]
        bullet = bullet[:bullet.index(" - ", 20)]
        for words in ("prices", "at", "Henry Hub", "Bangkok", "Hanoi", "Title Transfer Facility", "Fujairah", "Qingdao", "Vancouver", "Zurich"):
            self.assertIn(words, bullet)
        for place_words in PLACE_WORDS.values():
            self.assertIn(place_words, bullet)
        self.assertNotRegex(bullet, r"(?i)public domain|\bPR[0-9]\b|\bPX[0-9]|the owner decided|accepted by the owner")
        # the bullet comes before the Baltic one, after the others of the prices
        self.assertLess(method.index("**Where a price is quoted.**"), method.index("Baltic Exchange freight indices are proprietary and are not shown."))
        self.assertGreater(method.index("**Where a price is quoted.**"), method.index("**Monthly prices of the IMF.**"))


if __name__ == "__main__":
    unittest.main()
