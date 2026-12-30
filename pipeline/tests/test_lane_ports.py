"""Tests of pipeline/infrastructure/lane_ports.py: the port pages of the ports that the lanes name, each on fixtures, then on the real layer."""
import io
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "infrastructure"))
sys.path.insert(0, os.path.join(HERE, "..", "freight"))
import lane_ports as LP  # noqa: E402
import build_port_index as BPI  # noqa: E402

COMMODITIES = {"iron-ore", "coal", "bauxite", "urea", "crude-oil", "wheat", "copper"}
COLS = ["o", "d", "kt", "m", "load", "dis", "nm", "cls", "via", "alt", "f"]
READ = "2026-10"
# the position of each port of the fixtures in the routing table (lon, lat): the two numbers differ everywhere, so that a swap of the two is seen
POS = {"AAAAA": (10.0, 11.0), "BBBBB": (20.0, 21.0), "CCCCC": (30.0, 31.0), "DDDDD": (40.0, 41.0), "EEEEE": (50.0, 51.0), "FFFFF": (60.0, 61.0)}


def row(portid, name, iso3, locode, lon, lat, pageid="page-" + "0"):
    return {"portid": portid, "name": name, "iso3": iso3, "locode": locode, "lat": str(lat), "lon": str(lon), "pageid": pageid}


def table():
    return [
        row("port1", "Alpha Port", "AAA", "AAAAA", 10.0, 11.0, "p1"),
        row("port2", "Beta", "BBB", "", 20.01, 21.02, "p2"),
        row("port3", "Gamma (outer)", "CCC", "", 30.0, 31.0, "p3"),
        row("fso4", "Delta", "DDD", "DDDDD", 40.0, 41.0, "p4"),
        row("port5", "Epsilon", "EEE", "", 50.0, 51.0, ""),
        row("port6", "Alpha Port", "AAA", "", 10.05, 11.05, "p6"),
        row("port7", "Zeta Port", "FFF", "", 61.5, 62.5, "p7"),
    ]


def index(*ports):
    return [{"id": c, "name": n, "c": iso, "g": g} for c, n, iso, g in ports]


def asset(id_, name, c, **extra):
    return {"type": "Feature", "properties": {"id": id_, "name": name, "type": "port", "k": ["iron-ore"], "c": c, **extra},
            "geometry": {"type": "Point", "coordinates": [0, 0]}}


def with_read(feats):
    feats.append(asset("anchor", "Anchor", "ZZZ", s="portwatch-ports", read=READ, portwatch="port99"))
    return feats


def review(**kw):
    out = {"alias": {}, "pair": {}, "hold": {}, "groups": {}}
    out.update(kw)
    return out


def plan(ports, tonnage, feats=None, rev=None, tbl=None, threshold=100, countries=None):
    feats = with_read(list(feats or []))
    return LP.plan(ports, tonnage, tbl or table(), feats, rev or review(), COMMODITIES, position=POS.get, threshold=threshold, countries=countries)


def slurp(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def classes(result):
    return {e["code"]: e["class"] for e in result["entries"]}


class Tonnage(unittest.TestCase):
    def test_each_row_counts_at_both_of_its_ends(self):
        pairs = {"cols": COLS, "ports": [["AAAAA", "Alpha", "AAA", "r", 0, None], ["BBBBB", "Beta", "BBB", "r", 0, None]],
                 "rows": [["AAA", "BBB", 500, 0, 0, 1, 1, 0, 0, 0, 4], ["AAA", "BBB", 200, 0, 0, -1, 1, 0, 0, 0, 4], ["AAA", "BBB", 70, 0, None, 1, 1, 0, 0, 0, 4]]}
        with tempfile.TemporaryDirectory() as d:
            for name, kt in (("a.json", 1), ("b.json", 2)):
                with open(os.path.join(d, name), "w") as fh:
                    json.dump(pairs, fh)
            got = LP.pair_end_kt(d)
        # per file: AAAAA is the load port of two rows (700; the third has no load port), BBBBB the discharge port of two (570; the second has none); two files
        self.assertEqual(got, {"AAAAA": 1400.0, "BBBBB": 1140.0})

    def test_a_row_with_no_port_at_an_end_counts_at_the_other_end_only(self):
        pairs = {"cols": COLS, "ports": [["AAAAA", "Alpha", "AAA", "r", 0, None]], "rows": [["AAA", "BBB", 300, 0, 0, -1, 1, 0, 0, 0, 4]]}
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.json"), "w") as fh:
                json.dump(pairs, fh)
            self.assertEqual(LP.pair_end_kt(d), {"AAAAA": 300.0})


class Groups(unittest.TestCase):
    def test_a_group_that_is_a_commodity_id_maps_to_itself(self):
        self.assertEqual(LP.map_groups(["coal", "wheat"], COMMODITIES, {}), (["coal", "wheat"], [], False))

    def test_a_group_of_the_table_maps_to_its_commodity_pages_and_an_unknown_group_is_dropped(self):
        table_ = {"alumina": {"k": ["bauxite"], "why": "x"}, "fertiliser": {"k": ["urea", "nope"], "why": "x"}}
        self.assertEqual(LP.map_groups(["alumina", "fertiliser", "toys"], COMMODITIES, table_), (["bauxite", "urea"], ["toys"], False))

    def test_a_commodity_is_listed_once_and_at_most_three_are_kept(self):
        k, dropped, capped = LP.map_groups(["coal", "coal", "wheat", "copper", "urea"], COMMODITIES, {})
        self.assertEqual(k, ["coal", "wheat", "copper"])
        self.assertTrue(capped)
        self.assertEqual(dropped, [])


class Ids(unittest.TestCase):
    def test_slug_is_ascii_lower_case_with_hyphens(self):
        self.assertEqual(LP.slug("São Luís (Itaqui)"), "sao-luis-itaqui")

    def test_a_taken_id_gets_the_iso3(self):
        self.assertEqual(LP.new_id("Alpha Port", "AAA", {"beta"}), "alpha-port")
        self.assertEqual(LP.new_id("Alpha Port", "AAA", {"alpha-port"}), "alpha-port-aaa")


class Rule(unittest.TestCase):
    def test_r1_the_row_whose_locode_is_the_code(self):
        r = plan(index(("AAAAA", "Whatever", "AAA", ["coal"])), {"AAAAA": 500})
        e = r["entries"][0]
        self.assertEqual((e["class"], e["rule"], e["row"]["portid"]), ("rule", "R1", "port1"))
        self.assertEqual(e["feature"]["properties"]["locode"], "AAAAA")

    def test_r2_equal_names_once_normalised_when_no_row_answers_r1(self):
        r = plan(index(("BBBBB", "BÉTA", "BBB", ["coal"])), {"BBBBB": 500})
        e = r["entries"][0]
        self.assertEqual((e["class"], e["rule"], e["row"]["portid"]), ("rule", "R2", "port2"))

    def test_a_row_whose_own_name_has_a_parenthesis_is_not_r2(self):
        r = plan(index(("CCCCC", "Gamma", "CCC", ["coal"])), {"CCCCC": 500})
        self.assertEqual(classes(r), {"CCCCC": "undecided"})

    def test_an_offshore_row_is_never_offered(self):
        r = plan(index(("DDDDD", "Delta", "DDD", ["coal"])), {"DDDDD": 500})
        self.assertEqual(classes(r), {"DDDDD": "undecided"})

    def test_a_row_farther_than_the_limit_is_not_offered(self):
        r = plan(index(("FFFFF", "Zeta Port", "FFF", ["coal"])), {"FFFFF": 500})  # 1.5 degrees away
        self.assertEqual(classes(r), {"FFFFF": "undecided"})

    def test_a_row_of_another_country_is_not_offered(self):
        r = plan(index(("AAAAA", "Alpha Port", "BBB", ["coal"])), {"AAAAA": 500})
        self.assertEqual(classes(r), {"AAAAA": "undecided"})

    def test_a_row_with_no_page_gives_no_feature(self):
        r = plan(index(("EEEEE", "Epsilon", "EEE", ["coal"])), {"EEEEE": 500})
        self.assertEqual(classes(r), {"EEEEE": "undecided"})
        self.assertIn("no page", r["entries"][0]["why"])

    def test_a_row_at_16_km_is_not_paired_and_one_at_14_km_is(self):
        # 0.1438 degrees of latitude are 16.0 km, 0.1259 degrees are 14.0 km (haversine, the mean Earth radius of the atlas)
        for dlat, want in ((0.1438, "undecided"), (0.1259, "rule")):
            tbl = [row("port1", "Alpha Port", "AAA", "AAAAA", 10.0, 11.0 + dlat, "p1")]
            r = plan(index(("AAAAA", "Alpha Port", "AAA", ["coal"])), {"AAAAA": 500}, tbl=tbl)
            self.assertEqual(classes(r), {"AAAAA": want}, dlat)
            km = LP.PP.km_between(11.0, 10.0, 11.0 + dlat, 10.0)
            self.assertEqual(km > LP.MAX_KM, want == "undecided", km)

    def test_the_threshold_of_the_atlas_is_ten_million_tonnes_and_9_5_mt_is_below_it(self):
        self.assertEqual(LP.THRESHOLD_KT, 10000)
        ports = index(("AAAAA", "Alpha Port", "AAA", ["coal"]))
        feats = with_read([])
        below = LP.plan(ports, {"AAAAA": 9500}, table(), feats, review(), COMMODITIES, position=POS.get)
        self.assertEqual((below["entries"], below["threshold"]), ([], 10000))
        at = LP.plan(ports, {"AAAAA": 10000}, table(), feats, review(), COMMODITIES, position=POS.get)
        self.assertEqual(classes(at), {"AAAAA": "rule"})

    def test_a_port_below_the_threshold_is_never_planned(self):
        r = plan(index(("AAAAA", "Alpha Port", "AAA", ["coal"])), {"AAAAA": 99})
        self.assertEqual(r["entries"], [])
        r = plan(index(("AAAAA", "Alpha Port", "AAA", ["coal"])), {"AAAAA": 100})  # the threshold itself counts
        self.assertEqual(classes(r), {"AAAAA": "rule"})

    def test_a_port_that_has_an_asset_or_whose_code_an_asset_holds_is_not_a_candidate(self):
        ports = index(("AAAAA", "Alpha Port", "AAA", ["coal"]), ("BBBBB", "Beta", "BBB", ["coal"]))
        ports[0]["asset"] = "port:alpha"
        r = plan(ports, {"AAAAA": 900, "BBBBB": 900}, feats=[asset("beta-asset", "Beta", "BBB", engine=["BBBBB"])])
        self.assertEqual(r["entries"], [])

    def test_a_row_that_an_asset_holds_is_not_taken_again(self):
        r = plan(index(("AAAAA", "Alpha Port", "AAA", ["coal"])), {"AAAAA": 500}, feats=[asset("alpha", "Alpha", "AAA", portwatch="port1")])
        e = r["entries"][0]
        self.assertEqual(e["class"], "undecided")
        self.assertIn("already held", e["why"])

    def test_a_row_that_a_port_added_by_the_rule_holds_is_not_taken_again(self):
        # a port added by the rule has no `portwatch` id: its row is known from the page its `url` names
        first = plan(index(("BBBBB", "Beta", "BBB", ["coal"])), {"BBBBB": 500})["entries"][0]["feature"]
        self.assertNotIn("portwatch", first["properties"])
        self.assertEqual(first["properties"]["url"], LP.PORTWATCH_PAGE + "p2")
        pos = dict(POS, BBBBC=POS["BBBBB"])  # a second port of the lanes at the same place, answering R2 on the same row

        def again(feats):
            return LP.plan(index(("BBBBC", "Beta", "BBB", ["coal"])), {"BBBBC": 400}, table(), with_read(feats), review(), COMMODITIES, position=pos.get, threshold=100)
        e = again([first])["entries"][0]
        self.assertEqual(e["class"], "undecided")
        self.assertIn("port2", e["why"])
        self.assertIn("already held", e["why"])
        self.assertNotIn("feature", e)
        # the page of a row that the table does not hold names no row: the new port takes the row
        gone = json.loads(json.dumps(first))
        gone["properties"]["url"] = LP.PORTWATCH_PAGE + "elsewhere"
        self.assertEqual(classes(again([gone])), {"BBBBC": "rule"})

    def test_the_larger_port_takes_the_row_and_the_smaller_one_is_left_undecided(self):
        ports = index(("AAAAA", "Alpha Port", "AAA", ["coal"]), ("XXXXX", "Alpha Port", "AAA", ["coal"]))
        pos = dict(POS, XXXXX=(10.0, 11.0))
        r = LP.plan(ports, {"AAAAA": 400, "XXXXX": 900}, table(), with_read([]), review(), COMMODITIES, position=pos.get, threshold=100)
        self.assertEqual([(e["code"], e["class"]) for e in r["entries"]], [("XXXXX", "rule"), ("AAAAA", "undecided")])
        self.assertEqual(r["entries"][0]["row"]["portid"], "port1")

    def test_the_nearest_of_two_rows_with_the_code_wins(self):
        tbl = [row("port8", "Far", "AAA", "AAAAA", 10.05, 11.05, "p8"), row("port9", "Near", "AAA", "AAAAA", 10.001, 11.001, "p9")]
        r = plan(index(("AAAAA", "Alpha Port", "AAA", ["coal"])), {"AAAAA": 500}, tbl=tbl)
        self.assertEqual(r["entries"][0]["row"]["portid"], "port9")

    def test_a_country_that_is_not_an_atlas_country_is_left_undecided(self):
        r = plan(index(("AAAAA", "Alpha Port", "AAA", ["coal"])), {"AAAAA": 500}, countries={"BBB"})
        self.assertEqual(classes(r), {"AAAAA": "undecided"})
        self.assertIn("countries/index.json", r["entries"][0]["why"])

    def test_a_port_with_no_commodity_page_is_left_undecided(self):
        r = plan(index(("AAAAA", "Alpha Port", "AAA", ["toys"])), {"AAAAA": 500})
        self.assertEqual(classes(r), {"AAAAA": "undecided"})
        self.assertEqual(r["dropped"], {"toys": 1})

    def test_a_port_with_no_position_gets_no_page_and_none_is_typed(self):
        r = plan(index(("QQQQQ", "Alpha Port", "AAA", ["coal"])), {"QQQQQ": 500})
        self.assertEqual(classes(r), {"QQQQQ": "undecided"})
        self.assertNotIn("feature", r["entries"][0])


class Review(unittest.TestCase):
    def test_an_alias_gives_an_engine_code_to_an_existing_port_asset_and_adds_no_feature(self):
        feats = [asset("alpha", "Alpha", "AAA", locode="AAAAA")]
        r = plan(index(("AAAAB", "Alpha North", "AAA", ["coal"])), {"AAAAB": 500}, feats=feats, rev=review(alias={"AAAAB": {"asset": "alpha", "why": "a part"}}))
        e = r["entries"][0]
        self.assertEqual((e["class"], e["asset"]), ("alias", "alpha"))
        self.assertNotIn("feature", e)
        self.assertEqual(r["problems"], [])

    def test_an_alias_holds_below_the_threshold_which_is_for_new_pages(self):
        feats = [asset("alpha", "Alpha", "AAA", locode="AAAAA")]
        ports = index(("AAAAB", "Alpha North", "AAA", ["coal"]), ("BBBBB", "Beta", "BBB", ["coal"]))
        named = review(alias={"AAAAB": {"asset": "alpha", "why": "a part"}})
        for kt in ({"AAAAB": 1, "BBBBB": 1}, {}):  # a port that only a lane page names has no tonnage of its own
            r = plan(ports, kt, feats=feats, rev=named)
            self.assertEqual((classes(r), r["problems"]), ({"AAAAB": "alias"}, []), kt)
        # an asset that already holds the code asks for nothing more
        feats[0]["properties"]["engine"] = ["AAAAB"]
        self.assertEqual(plan(ports, {"AAAAB": 1}, feats=feats, rev=named)["entries"], [])

    def test_an_alias_to_an_asset_that_does_not_exist_is_a_problem(self):
        r = plan(index(("AAAAB", "Alpha North", "AAA", ["coal"])), {"AAAAB": 500}, rev=review(alias={"AAAAB": {"asset": "nowhere", "why": "a part"}}))
        self.assertEqual(classes(r), {"AAAAB": "undecided"})
        self.assertEqual(len(r["problems"]), 1)

    def test_a_pair_names_the_row_and_the_row_must_be_near_in_the_same_country(self):
        ports = index(("BBBBB", "Other name", "BBB", ["coal"]))
        r = plan(ports, {"BBBBB": 500}, rev=review(pair={"BBBBB": {"portwatch": "port2", "why": "same place"}}))
        e = r["entries"][0]
        self.assertEqual((e["class"], e["rule"], e["row"]["portid"]), ("pair", "review", "port2"))
        far = plan(ports, {"BBBBB": 500}, rev=review(pair={"BBBBB": {"portwatch": "port7", "why": "x"}}))
        self.assertEqual(len(far["problems"]), 1)
        self.assertNotEqual(classes(far)["BBBBB"], "pair")
        missing = plan(ports, {"BBBBB": 500}, rev=review(pair={"BBBBB": {"portwatch": "port404", "why": "x"}}))
        self.assertEqual(len(missing["problems"]), 1)

    def test_a_hold_is_a_class_and_gives_no_feature(self):
        r = plan(index(("DDDDD", "Delta", "DDD", ["coal"])), {"DDDDD": 500}, rev=review(hold={"DDDDD": "a floating terminal"}))
        e = r["entries"][0]
        self.assertEqual((e["class"], e["why"]), ("hold", "a floating terminal"))
        self.assertNotIn("feature", e)

    def test_a_review_entry_of_a_code_that_is_no_port_is_reported_stale(self):
        r = plan(index(("AAAAA", "Alpha Port", "AAA", ["coal"])), {"AAAAA": 500}, rev=review(hold={"OLDCD": "gone"}))
        self.assertEqual(r["stale"], ["OLDCD"])

    def test_the_review_file_shape_is_checked(self):
        bad = review(alias={"AAAAB": {"asset": "alpha"}}, pair={"BBBBB": {"portwatch": "2", "why": "x"}}, hold={"bad": "x", "DDDDD": ""},
                     groups={"g": {"k": ["nope"], "why": "x"}})
        self.assertEqual(len(LP.check_review(bad, COMMODITIES)), 5)
        good = review(alias={"AAAAB": {"asset": "alpha", "why": "x"}}, pair={"BBBBB": {"portwatch": "port2", "why": "x"}}, hold={"DDDDD": "x"},
                      groups={"g": {"k": ["coal"], "why": "x"}})
        self.assertEqual(LP.check_review(good, COMMODITIES), [])
        twice = review(alias={"AAAAB": {"asset": "alpha", "why": "x"}}, hold={"AAAAB": "x"})
        self.assertEqual(len(LP.check_review(twice, COMMODITIES)), 1)


class Feature(unittest.TestCase):
    def feature(self, **kw):
        r = plan(index(("BBBBB", "Beta", "BBB", ["coal", "wheat"])), {"BBBBB": 500}, **kw)
        return r["entries"][0]["feature"]

    def test_the_properties_are_the_ones_of_a_portwatch_placed_port_in_their_order(self):
        f = self.feature()
        self.assertEqual(list(f["properties"]), LP.PROPERTY_ORDER)
        p = f["properties"]
        self.assertEqual((p["id"], p["type"], p["c"], p["locode"], p["status"], p["k"], p["s"], p["read"]),
                         ("beta", "port", "BBB", "BBBBB", "not-stated", ["coal", "wheat"], "portwatch-ports", READ))
        self.assertTrue(p["note"].endswith(LP.NOTE_TAIL))
        self.assertEqual(p["url"], LP.PORTWATCH_PAGE + "p2")
        self.assertEqual(f["geometry"]["coordinates"], [20.01, 21.02])  # [lon, lat] of the row, never [lat, lon]
        self.assertEqual(p["coord"], "approx")

    def test_no_figure_no_id_of_the_weekly_job_and_no_limit(self):
        p = self.feature()["properties"]
        for key in ("portwatch", "output", "capacity", "limits", "maxClass", "wpi"):
            self.assertNotIn(key, p)

    def test_the_note_says_whose_name_the_row_has_when_the_code_is_not_the_rows(self):
        p = self.feature()["properties"]
        self.assertEqual(p["note"], "Position from the IMF PortWatch ports database (its port: Beta); code of the trade engine. " + LP.NOTE_TAIL)
        r = plan(index(("AAAAA", "Whatever", "AAA", ["coal"])), {"AAAAA": 500})
        self.assertEqual(r["entries"][0]["feature"]["properties"]["note"], "Position and UN/LOCODE from the IMF PortWatch ports database. " + LP.NOTE_TAIL)

    def test_a_feature_of_the_rule_is_recognised_and_one_of_the_weekly_job_is_not(self):
        p = self.feature()["properties"]
        self.assertTrue(LP.is_rule_added(p))
        self.assertFalse(LP.is_rule_added({**p, "portwatch": "port2"}))
        self.assertFalse(LP.is_rule_added({**p, "note": "Hand-written."}))

    def test_the_pairing_rule_of_the_port_assets_leaves_a_port_of_the_rule_without_an_id(self):
        import portwatch_pairs as PP
        self.assertEqual(PP.LANE_NOTE_TAIL, LP.NOTE_TAIL)
        f = self.feature()
        self.assertTrue(PP.is_lane_port(f["properties"]))
        self.assertFalse(PP.is_lane_port({**f["properties"], "portwatch": "port2"}))
        self.assertFalse(PP.is_lane_port({**f["properties"], "note": "Hand-written."}))
        # the rule alone would give this port the row that placed it: the guard is what keeps it without an id
        self.assertIsNotNone(PP.rule(f, table()))
        res = PP.pair_all([f], table())
        self.assertEqual((res[0]["outcome"], res[0]["gives"]), ("unpaired", None))

    def test_the_read_month_is_the_one_of_the_features_that_cite_the_table(self):
        self.assertEqual(LP.read_month(with_read([])), READ)
        with self.assertRaises(ValueError):
            LP.read_month([asset("a", "A", "AAA", s="portwatch-ports", read="2026-09"), asset("b", "B", "BBB", s="portwatch-ports", read="2026-10")])
        with self.assertRaises(ValueError):
            LP.read_month([asset("a", "A", "AAA")])


class Apply(unittest.TestCase):
    def doc(self):
        feats = [asset("alpha", "Alpha", "AAA", locode="AAAAA", note="é"), asset("nolocode", "No locode", "BBB", s="x"),
                 asset("anchor", "Anchor", "ZZZ", s="portwatch-ports", read=READ, portwatch="port99")]
        return {"type": "FeatureCollection", "features": feats}

    def text(self):
        return json.dumps(self.doc(), indent=1, ensure_ascii=False)

    def result(self, feats_after=True, alias=None):
        ports = index(("BBBBB", "Beta", "BBB", ["coal"]), ("AAAAB", "Alpha North", "AAA", ["coal"]))
        rev = review(alias=alias if alias is not None else {"AAAAB": {"asset": "alpha", "why": "a part"}})
        return LP.plan(ports, {"BBBBB": 900, "AAAAB": 800}, table(), self.doc()["features"], rev, COMMODITIES, position=POS.get, threshold=100)

    def test_the_new_text_is_the_old_document_plus_the_changes_in_the_format_of_the_file(self):
        old, r = self.text(), self.result()
        new = LP.apply_text(old, r)
        expected = self.doc()
        expected["features"][0]["properties"] = {"id": "alpha", "name": "Alpha", "type": "port", "k": ["iron-ore"], "c": "AAA", "locode": "AAAAA", "engine": ["AAAAB"],
                                                 "note": "é"}
        expected["features"].append([e for e in r["entries"] if e["class"] == "rule"][0]["feature"])
        self.assertEqual(new, json.dumps(expected, indent=1, ensure_ascii=False))
        self.assertFalse(new.endswith("\n"))
        self.assertIn("é", new)

    def test_every_line_of_the_old_file_survives_in_order(self):
        old, r = self.text(), self.result()
        new = LP.apply_text(old, r)
        it = iter(new.split("\n"))
        # the old lines are a subsequence of the new ones, except the last feature's closing, which a comma changes
        for line in old.split("\n")[:-3]:
            self.assertTrue(any(line == n for n in it), line)

    def test_an_asset_with_no_locode_gets_its_engine_array_after_c(self):
        ports = index(("BBBBB", "Beta", "BBB", ["coal"]))
        r = LP.plan(ports, {"BBBBB": 900}, table(), self.doc()["features"], review(alias={"BBBBB": {"asset": "nolocode", "why": "same"}}), COMMODITIES,
                    position=POS.get, threshold=100)
        new = json.loads(LP.apply_text(self.text(), r))
        self.assertEqual(list(new["features"][1]["properties"]), ["id", "name", "type", "k", "c", "engine", "s"])

    def test_a_plan_with_no_change_returns_the_same_text(self):
        r = {"entries": []}
        self.assertEqual(LP.apply_text(self.text(), r), self.text())

    def test_an_id_that_exists_is_refused(self):
        r = self.result()
        for e in r["entries"]:
            if e["class"] == "rule":
                e["feature"]["properties"]["id"] = "alpha"
        with self.assertRaises(ValueError):
            LP.apply_text(self.text(), r)

    def test_a_feature_with_a_portwatch_id_is_refused(self):
        r = self.result()
        for e in r["entries"]:
            if e["class"] == "rule":
                e["feature"]["properties"]["portwatch"] = "port2"
        with self.assertRaises(ValueError):
            LP.apply_text(self.text(), r)

    def test_an_asset_that_has_an_engine_array_already_is_refused(self):
        doc = self.doc()
        doc["features"][0]["properties"]["engine"] = ["AAAAC"]
        with self.assertRaises(ValueError):
            LP.apply_text(json.dumps(doc, indent=1, ensure_ascii=False), self.result())

    def test_applying_twice_is_a_plan_with_nothing_left_to_do(self):
        r = self.result()
        new = json.loads(LP.apply_text(self.text(), r))
        again = LP.plan(index(("BBBBB", "Beta", "BBB", ["coal"]), ("AAAAB", "Alpha North", "AAA", ["coal"])), {"BBBBB": 900, "AAAAB": 800}, table(), new["features"],
                        review(alias={"AAAAB": {"asset": "alpha", "why": "a part"}}), COMMODITIES, position=POS.get, threshold=100)
        self.assertEqual(again["entries"], [])


class Settle(unittest.TestCase):
    """The ports that the module added earlier follow the lanes: their commodities are those of today, and a port that no lane names any more leaves."""

    @staticmethod
    def added(id_, code, k):
        return asset(id_, id_.title(), code[:3], locode=code, s="portwatch-ports", url=LP.PORTWATCH_PAGE + id_, note="Position. " + LP.NOTE_TAIL, k=k)

    def doc(self):
        return with_read([asset("by-hand", "By hand", "AAA", locode="AAAAA"), self.added("beta", "BBBBB", ["urea"]), self.added("gamma", "CCCCC", ["wheat"]),
                          self.added("delta", "DDDDD", ["wheat"]), self.added("epsilon", "EEEEE", ["wheat"])])

    def test_only_the_ports_the_module_added_move_or_leave(self):
        ports = index(("BBBBB", "Beta", "BBB", ["coal", "urea"]), ("DDDDD", "Delta", "DDD", ["wheat"]), ("EEEEE", "Epsilon", "EEE", ["a-group-with-no-page"]))
        feats, gone, moved = LP.settle(self.doc(), ports, COMMODITIES, review())
        self.assertEqual(gone, ["gamma"])  # no lane names CCCCC; `by-hand` has a code that no lane names either, and it stays
        self.assertEqual(moved, [("beta", ["urea"], ["coal", "urea"])])
        self.assertEqual([(f["properties"]["id"], f["properties"]["k"]) for f in feats],
                         [("by-hand", ["iron-ore"]), ("beta", ["coal", "urea"]), ("delta", ["wheat"]), ("epsilon", ["wheat"]), ("anchor", ["iron-ore"])])

    def test_the_text_keeps_its_format_and_a_file_that_is_in_line_keeps_its_bytes(self):
        ports = index(("BBBBB", "Beta", "BBB", ["coal"]), ("DDDDD", "Delta", "DDD", ["wheat"]), ("EEEEE", "Epsilon", "EEE", ["wheat"]))
        text = json.dumps({"type": "FeatureCollection", "features": self.doc()}, indent=1, ensure_ascii=False)
        new, gone, moved = LP.settle_text(text, ports, COMMODITIES, review())
        self.assertEqual((gone, [m[0] for m in moved]), (["gamma"], ["beta"]))
        self.assertEqual(new, json.dumps(json.loads(new), indent=1, ensure_ascii=False))
        self.assertEqual(LP.settle_text(new, ports, COMMODITIES, review()), (new, [], []))
        with self.assertRaises(ValueError):
            LP.settle_text(text + "\n", ports, COMMODITIES, review())

    def test_a_port_that_leaves_frees_its_row_and_the_report_names_it(self):
        out = io.StringIO()
        r = plan(index(("AAAAA", "Alpha", "AAA", ["coal"])), {"AAAAA": 900})
        LP.report(r, {"total": 1, "before": 0, "after": 1}, {"lane": 1, "before": 0, "after": 1}, review(), {"AAAAA"}, out=out, gone=["gamma"], moved=[("beta", ["urea"], ["coal"])])
        self.assertIn("Ports added earlier that no lane names any more: gamma.", out.getvalue())
        self.assertIn("With no decision yet", out.getvalue())
        self.assertIn("  beta: urea -> coal", out.getvalue())


class Coverage(unittest.TestCase):
    def test_before_does_not_count_what_the_rule_added_and_after_counts_codes_of_both_kinds(self):
        added = LP.make_feature("beta", {"code": "BBBBB", "name": "Beta", "c": "BBB", "row": table()[1]}, ["coal"], READ)
        feats = [asset("alpha", "Alpha", "AAA", locode="AAAAA", engine=["AAAAB"]), added]
        tonnage = {"AAAAA": 100.0, "AAAAB": 50.0, "BBBBB": 30.0, "CCCCC": 20.0}
        entries = [{"code": "CCCCC", "class": "rule", "c": "CCC"}, {"code": "DDDDD", "class": "hold", "c": "DDD"}]
        cov = LP.coverage(set(tonnage), tonnage, feats, entries)
        self.assertEqual(cov["total"], 200.0)
        self.assertEqual(cov["before"], 100.0)
        self.assertEqual(cov["after"], 200.0)
        # the same figures whether or not the plan is applied: a feature that the rule added is not "before"
        self.assertEqual(LP.coverage(set(tonnage), tonnage, feats[:1], entries[:1] + [{"code": "BBBBB", "class": "rule", "c": "BBB"}]), cov)

    def test_the_countries_with_a_port_asset_before_and_after(self):
        added = LP.make_feature("beta", {"code": "BBBBB", "name": "Beta", "c": "BBB", "row": table()[1]}, ["coal"], READ)
        feats = [asset("alpha", "Alpha", "AAA", locode="AAAAA"), added]
        ctry = LP.country_counts({"AAA", "BBB", "CCC", "DDD"}, feats, [{"class": "rule", "c": "CCC"}, {"class": "hold", "c": "DDD"}, {"class": "alias", "c": "AAA"}])
        self.assertEqual(ctry, {"lane": 4, "before": 1, "after": 3})


class Report(unittest.TestCase):
    def test_the_report_names_each_class_and_the_figures(self):
        ports = index(("AAAAA", "Whatever", "AAA", ["coal"]), ("BBBBB", "Beta", "BBB", ["coal"]), ("DDDDD", "Delta", "DDD", ["coal"]), ("EEEEE", "Epsilon", "EEE", ["coal"]))
        tonnage = {"AAAAA": 900.0, "BBBBB": 800.0, "DDDDD": 700.0, "EEEEE": 600.0}
        r = plan(ports, tonnage, rev=review(hold={"DDDDD": "a floating terminal"}), tbl=table())
        cov = LP.coverage(set(tonnage), tonnage, with_read([]), r["entries"])
        buf = io.StringIO()
        LP.report(r, cov, {"lane": 4, "before": 0, "after": 2}, review(), set(tonnage), out=buf)
        text = buf.getvalue()
        for needle in ("Threshold: 100 kt", "Planned by rule 2 (R1 1, R2 1)", "held 1; undecided 1", "a floating terminal", "no page", "after 56.67%"):
            self.assertIn(needle, text)


class EngineCodes(unittest.TestCase):
    """build_port_index.port_assets: the `engine` codes map to their asset, after every `locode`."""

    def assets(self, feats):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ports.geojson")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"type": "FeatureCollection", "features": feats}, fh)
            return BPI.port_assets(path)

    def test_an_engine_code_names_its_asset(self):
        got = self.assets([asset("ny", "New York", "USA", locode="USNYC", engine=["USEWR", "USNWK"])])
        self.assertEqual(got, {"USNYC": "port:ny", "USEWR": "port:ny", "USNWK": "port:ny"})

    def test_a_locode_wins_over_an_engine_code_whichever_asset_comes_first(self):
        a = asset("one", "One", "USA", locode="USAAA", engine=["USBBB"])
        b = asset("two", "Two", "USA", locode="USBBB")
        self.assertEqual(self.assets([a, b])["USBBB"], "port:two")
        self.assertEqual(self.assets([b, a])["USBBB"], "port:two")

    def test_an_asset_with_no_engine_array_is_read_as_before(self):
        self.assertEqual(self.assets([asset("x", "X", "USA", locode="USXXX"), asset("y", "Y", "USA")]), {"USXXX": "port:x"})


class RealLayer(unittest.TestCase):
    """The files of the atlas as they are."""

    @classmethod
    def setUpClass(cls):
        cls.feats = LP.load_json(LP.GEOJSON)["features"]
        cls.review = LP.load_review()
        cls.commodities = LP.load_commodity_ids()

    def test_the_review_file_is_well_formed_and_every_decision_has_a_sentence(self):
        self.assertEqual(LP.check_review(self.review, self.commodities), [])
        for section in ("alias", "pair", "hold", "leave", "groups"):
            self.assertTrue(self.review[section], section)

    def test_the_review_file_has_no_digit_in_a_sentence(self):
        for section in ("alias", "pair", "groups"):
            for code, e in self.review[section].items():
                self.assertFalse(any(ch.isdigit() for ch in e["why"]), f"{section} {code}")
        for section in ("hold", "leave"):
            for code, why in self.review[section].items():
                self.assertFalse(any(ch.isdigit() for ch in why), f"{section} {code}")

    def test_the_main_ports_that_no_lane_names_are_on_the_map_with_a_page_of_their_own(self):
        """The owner's rule (30 December 2026): a main port of its country stays on the map. These four were taken off by the run of the day before; each is written by hand, so no run of
        lane_ports.py touches it, and a port that did leave is not on the map."""
        by_id = {f["properties"]["id"]: f["properties"] for f in self.feats}
        for fid in ("helsinki", "pointe-noire", "samsun", "southampton"):
            self.assertIn(fid, by_id)
            self.assertFalse(LP.is_rule_added(by_id[fid]), fid)
            self.assertNotIn(LP.NOTE_TAIL, by_id[fid]["note"])
        for fid in self.review["leave"]:
            self.assertNotIn(fid, by_id)

    def test_a_port_the_rule_added_has_no_portwatch_id_no_figure_and_the_stated_status(self):
        added = [f["properties"] for f in self.feats if LP.is_rule_added(f["properties"])]
        for p in added:
            self.assertEqual(list(p), LP.PROPERTY_ORDER, p["id"])
            self.assertEqual(p["status"], "not-stated", p["id"])
            self.assertTrue(LP.LOCODE.match(p["locode"]), p["id"])
            for key in ("portwatch", "output", "capacity", "limits", "maxClass", "wpi"):
                self.assertNotIn(key, p, p["id"])
            self.assertTrue(set(p["k"]) <= self.commodities and 1 <= len(p["k"]) <= LP.GROUPS_PER_PORT, p["id"])

    def test_ids_are_unique_and_the_added_features_are_placed_by_a_row_of_the_table_within_a_kilometre(self):
        ids = [f["properties"]["id"] for f in self.feats]
        self.assertEqual(len(ids), len(set(ids)))
        if not os.path.exists(LP.TABLE):
            self.skipTest("the PortWatch ports table is not in the tree")
        rows = {r["pageid"]: r for r in LP.PP.load_table(LP.TABLE) if r["pageid"]}
        n = 0
        for f in self.feats:
            p = f["properties"]
            if not LP.is_rule_added(p):
                continue
            n += 1
            self.assertTrue(p["url"].startswith(LP.PORTWATCH_PAGE), p["id"])
            r = rows.get(p["url"][len(LP.PORTWATCH_PAGE):])
            self.assertIsNotNone(r, "%s: its page is no row of the table" % p["id"])
            lon, lat = f["geometry"]["coordinates"]
            self.assertLess(LP.PP.km_between(lat, lon, float(r["lat"]), float(r["lon"])), 1.0, p["id"])
            self.assertEqual(r["iso3"], p["c"], p["id"])
            self.assertTrue(r["portid"].startswith("port"), p["id"])
        self.assertGreater(n, 0)

    def test_the_portwatch_ids_are_the_ones_the_weekly_job_reads_and_no_more(self):
        """Fails if `portwatch_pairs.py --apply` or a hand edit gave an id to a feature: each id has its file in port-traffic, or an entry in the index of
        that folder (`none` or `pending`, which the weekly job writes for a port that PortWatch does not have or has not given yet), as the validator asks."""
        folder = os.path.join(LP.ROOT, "data", "freight", "port-traffic")
        ids = [f["properties"]["portwatch"] for f in self.feats if f["properties"].get("portwatch")]
        self.assertEqual(len(ids), len(set(ids)), "a portwatch id is held twice")
        self.assertEqual(len(ids), sum(1 for f in self.feats if "portwatch" in f["properties"]))
        files = {n[:-5] for n in os.listdir(folder) if n.endswith(".json") and n != "index.json"}
        index = LP.load_json(os.path.join(folder, "index.json"))
        listed = set(index.get("none", [])) | set(index.get("pending", []))
        self.assertEqual(sorted(set(ids) - files - listed), [], "ports that have an id, no file in data/freight/port-traffic and no entry in its index.json")
        self.assertEqual(sorted(listed & files), [], "ports that have a file and an entry in index.json")
        self.assertEqual(sorted((files | listed) - set(ids)), [], "files of port-traffic, or entries of its index.json, that no feature names")
        for f in self.feats:
            p = f["properties"]
            if LP.is_rule_added(p):
                self.assertNotIn(p["id"], listed)

    def test_the_plan_of_the_real_files_has_no_problem_and_nothing_left_to_add(self):
        result, cov, ctry, review_, index_, features, paths = LP.build()
        self.assertEqual(result["problems"], [])
        self.assertEqual([e["code"] for e in result["entries"] if e["class"] in ("rule", "pair", "alias")], [], "run `lane_ports.py --apply`")
        self.assertGreater(cov["after"], cov["before"])
        self.assertGreaterEqual(ctry["after"], ctry["before"])

    def test_every_port_the_rule_added_is_named_by_a_lane_and_lists_the_commodities_of_its_lanes(self):
        """Release 23: five pages (Helsinki, Thevenard, Samsun, Pointe Noire, Southampton) stood for ports that no lane names since better pages were read."""
        _, gone, moved = LP.settle(self.feats, LP.load_index(), self.commodities, self.review)
        self.assertEqual((gone, moved), ([], []), "run `lane_ports.py --apply`")

    def test_every_engine_code_of_the_layer_is_a_port_of_the_lanes_and_no_code_is_held_twice(self):
        codes = {p["id"] for p in LP.load_index()}
        seen = {}
        for f in self.feats:
            p = f["properties"]
            for code in ([p["locode"]] if p.get("locode") else []) + p.get("engine", []):
                self.assertNotIn(code, seen, f"{code}: {p['id']} and {seen.get(code)}")
                seen[code] = p["id"]
            for code in p.get("engine", []):
                self.assertIn(code, codes, p["id"])
                self.assertNotEqual(code, p.get("locode"), p["id"])

    def test_every_asset_of_the_port_index_is_a_feature_and_every_added_port_is_the_asset_of_its_code(self):
        by = {"port:" + f["properties"]["id"]: f["properties"] for f in self.feats}
        ports = {p["id"]: p for p in LP.load_index()}
        for code, p in ports.items():
            if p.get("asset"):
                self.assertIn(p["asset"], by, "%s: its asset is no feature of ports.geojson" % code)
        n = 0
        for f in self.feats:
            if LP.is_rule_added(f["properties"]):
                n += 1
                self.assertEqual(ports[f["properties"]["locode"]].get("asset"), "port:" + f["properties"]["id"], f["properties"]["id"])
        self.assertGreater(n, 0)

    def test_the_port_index_gives_each_alias_to_its_asset(self):
        with open(LP.INDEX, encoding="utf-8") as fh:
            ports = {p["id"]: p for p in json.load(fh)["ports"]}
        n = 0
        for f in self.feats:
            for code in f["properties"].get("engine", []):
                n += 1
                self.assertEqual(ports[code].get("asset"), "port:" + f["properties"]["id"], code)
        self.assertGreater(n, 0)


class Command(unittest.TestCase):
    def run_main(self, args, **paths):
        out, err = io.StringIO(), io.StringIO()
        old = sys.stdout, sys.stderr, LP.build
        sys.stdout, sys.stderr = out, err
        LP.build = lambda: paths["built"]
        try:
            code = LP.main(args)
        finally:
            sys.stdout, sys.stderr, LP.build = old
        return code, out.getvalue(), err.getvalue()

    def built(self, geojson, problems=()):
        ports = index(("BBBBB", "Beta", "BBB", ["coal"]))
        feats = json.loads(slurp(geojson))["features"]
        r = LP.plan(ports, {"BBBBB": 900}, table(), feats, review(), COMMODITIES, position=POS.get, threshold=100)
        r["problems"] = list(problems)
        cov = LP.coverage({"BBBBB"}, {"BBBBB": 900.0}, feats, r["entries"])
        return r, cov, {"lane": 1, "before": 0, "after": 1}, review(), ports, feats, {"geojson": geojson}

    def test_report_writes_nothing_and_apply_appends_once(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ports.geojson")
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(json.dumps({"type": "FeatureCollection", "features": with_read([])}, indent=1, ensure_ascii=False))
            before = slurp(path)
            code, out, _ = self.run_main(["--report"], built=self.built(path))
            self.assertEqual(code, 0)
            self.assertIn("Threshold", out)
            self.assertEqual(slurp(path), before)
            code, out, _ = self.run_main(["--apply"], built=self.built(path))
            self.assertEqual(code, 0)
            self.assertIn("1 ports added", out)
            after = slurp(path)
            self.assertEqual([f["properties"]["id"] for f in json.loads(after)["features"]], ["anchor", "beta"])
            code, out, _ = self.run_main(["--apply"], built=self.built(path))
            self.assertEqual(code, 0)
            self.assertIn("nothing to do", out)
            self.assertEqual(slurp(path), after)

    def test_a_port_that_no_lane_names_any_more_waits_for_a_decision(self):
        """A main port of its country stays on the map: nothing is written while a port that no lane names has no line under `leave`."""
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ports.geojson")
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(json.dumps({"type": "FeatureCollection", "features": with_read([Settle.added("gamma", "CCCCC", ["wheat"])])}, indent=1, ensure_ascii=False))
            before = slurp(path)
            code, _, err = self.run_main(["--apply"], built=self.built(path))
            self.assertEqual(code, 1)
            self.assertIn("no lane names gamma any more", err)
            self.assertEqual(slurp(path), before)
            r, cov, ctry, rev, ports, feats, paths = self.built(path)
            code, out, _ = self.run_main(["--apply"], built=(r, cov, ctry, {**rev, "leave": {"gamma": "a small port"}}, ports, feats, paths))
            self.assertEqual(code, 0)
            self.assertIn("1 ports taken out", out)
            self.assertEqual([f["properties"]["id"] for f in json.loads(slurp(path))["features"]], ["anchor", "beta"])

    def test_a_problem_stops_apply_and_nothing_is_written(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ports.geojson")
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(json.dumps({"type": "FeatureCollection", "features": with_read([])}, indent=1, ensure_ascii=False))
            before = slurp(path)
            code, _, err = self.run_main(["--apply"], built=self.built(path, problems=["something is wrong"]))
            self.assertEqual(code, 1)
            self.assertIn("something is wrong", err)
            self.assertEqual(slurp(path), before)


class UpdatingGuide(unittest.TestCase):
    """The subsection of docs/UPDATING.md on the ports of the lanes says what the scheduled annual job reads, as the job's own files show it."""

    @classmethod
    def setUpClass(cls):
        def read(*parts):
            with open(os.path.join(LP.ROOT, *parts), encoding="utf-8") as fh:
                return fh.read()
        text = read("docs", "UPDATING.md")
        start = text.index("### Ports of the lanes (by hand, when the lanes change)")
        end = text.index("### Metallurgical coal by pair of countries", start)
        cls.section = " ".join(text[start:end].split())
        cls.steps = {int(n): " ".join(s.split()) for n, s in re.findall(r"(?m)^(\d+)\. ((?:.*)(?:\n   .*)*)", text[start:end])}
        cls.annual = read("pipeline", "annual", "update_annual.py")
        cls.workflow = read(".github", "workflows", "update-annual.yml")
        cls.freight = read("pipeline", "freight", "build_freight.py")

    def test_the_guide_does_not_say_that_no_scheduled_job_reads_the_ports(self):
        self.assertNotIn("Nothing here is read by a scheduled job", self.section)
        self.assertIn("The scheduled annual job reads the result", self.section)

    def test_the_guide_does_not_say_that_no_command_of_the_list_is_a_step_of_a_job(self):
        # steps 5 and 6 are what the job's `build-freight` and `build-coverage` steps run, and step 4 runs inside build_freight.py
        self.assertNotIn("None of the commands below is a step of a scheduled job", self.section)
        self.assertIn("steps 5 and 6 are what the annual job runs in its `build-freight` and `build-coverage` steps, and step 4 runs inside `build_freight.py`", self.section)
        self.assertIn("build_freight.py", self.steps[5].split("`")[1])
        self.assertIn("build_coverage.py", self.steps[6].split("`")[1])
        self.assertIn("build_port_index.py", self.steps[4].split("`")[1])
        self.assertIn("import build_port_index as BPI", self.freight)
        self.assertIn('"pipeline", "commodities", "build_coverage.py"', self.annual)

    def test_the_guide_does_not_say_that_the_job_redoes_the_steps_at_every_run(self):
        """Mutation: put back "so the job redoes them at its next run", or take away the two conditions. The job's `build-freight` step runs only when the customs
        archive changed or its last run failed, and `build-coverage` only when another step ran or its last run failed: both conditions are read in the job
        (`again`: False in the turn of one source, because the builds that failed at an earlier run have a turn of their own before it)."""
        self.assertIn('if "baci" in changed or again and pending("build-freight"):', self.annual)
        self.assertIn('(chain or again and pending("build-coverage"))', self.annual)
        self.assertNotIn("at its next run", self.section)
        self.assertIn("so the job redoes them whenever it runs those two steps (the first when the customs archive changed or its last run failed, "
                      "the second when another step ran or its last run failed), not at every run", self.section)
        self.assertIn("run when the customs archive changed or when its last run failed", self.section)
        # step 5: when the lane files change by hand and the customs archive does not, routes.json keeps its old `assets` until the next customs release
        self.assertIn("leave it to the annual job, which writes that difference in its commit at the next customs release, and the file stays as it is until then", self.steps[5])
        self.assertNotIn("expect that difference in its commit", self.steps[5])

    def test_what_the_guide_says_the_annual_job_runs_is_what_the_job_runs(self):
        # the freight step of the job runs build_freight.py, which reads ports.geojson, writes ports.json (through build_port_index) and sets `assets` on the route ends
        self.assertIn('"pipeline", "freight", "build_freight.py"', self.annual)
        self.assertIn('"build-freight"', self.annual)
        self.assertIn('"build-coverage"', self.annual)
        self.assertIn("build-freight", self.workflow)
        self.assertIn("build-coverage", self.workflow)
        self.assertIn("data/freight", self.workflow)
        self.assertIn("data/coverage.json", self.workflow)
        self.assertIn('"data", "infrastructure", "ports.geojson"', self.freight)
        self.assertIn("import build_port_index as BPI", self.freight)
        self.assertIn("route_port_assets(", self.freight)
        for words in ("`build-freight` step", "`build_freight.py`, which reads `data/infrastructure/ports.geojson`",
                      "rewrites `data/freight/ports.json`", "the `assets` of the route ends in `data/freight/routes.json`",
                      "`build-coverage` step rewrites `data/coverage.json`"):
            self.assertIn(words, self.section)

    def test_the_steps_run_build_freight_after_the_port_index_and_before_the_coverage(self):
        commands = [self.steps[n].split("`")[1] for n in range(1, 7)]
        scripts = [c.split(" ")[2] for c in commands]
        self.assertEqual(scripts, ["pipeline/infrastructure/lane_ports.py", "pipeline/infrastructure/lane_ports.py", "pipeline/infrastructure/extract_wpi.py",
                                   "pipeline/freight/build_port_index.py", "pipeline/freight/build_freight.py", "pipeline/commodities/build_coverage.py"])
        self.assertIn("data/freight/routes.json", self.steps[5])
        # the list of the files that a builder writes and nobody writes by hand names routes.json with its builder
        self.assertIn("`data/freight/routes.json` (by `build_freight.py`)", self.steps[max(self.steps)])

    def test_the_steps_raise_the_coverage_floor_after_the_coverage_is_rebuilt(self):
        # a port page that turns a cell of the assets block to present needs the hand-kept floor raised, or test_coverage_pace.py fails
        with open(os.path.join(LP.ROOT, "pipeline", "commodities", "build_coverage.py"), encoding="utf-8") as fh:
            self.assertIn('"--raise-floor"', fh.read())
        self.assertIn(".venv/bin/python -I pipeline/commodities/build_coverage.py --raise-floor", self.steps[6])
        self.assertIn("pipeline/commodities/coverage_floor.json", self.steps[6])
        self.assertIn("test_coverage_pace.py", self.steps[7])
        self.assertIn("`pipeline/commodities/coverage_floor.json` (raised by `build_coverage.py --raise-floor`", self.steps[max(self.steps)])


if __name__ == "__main__":
    unittest.main()
