"""The IMF's monthly uranium, cobalt, palladium and molybdenum (source `imf-pcps`): the reader that takes a saved answer of the IMF's data service,
its refusals, the cache it fills (pipeline/cache/imf/pcps.json), the four series files built from it, the registry text and the units of the series.

Everything here reads tracked files only: the data, the cache, and three fixtures committed under pipeline/tests/fixtures (an answer cut from a real
one, the four entries of the IMF's code list, the sentences of the IMF's pages). A comparison with a saved copy of a page is skipped where the copy is
not on the machine. No test makes a request, and the module under test has no code that could.

How the licence rule is read: web/src/lib/licence.ts is a TypeScript file with no import, which node loads as it is (the web tests do the same);
`licence_of()` below runs it with node and asks licenceAllows() about the registry's text. Without node the test is skipped, and a second test reads the
pattern list from the source.

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_imf_pcps.py"
"""
import contextlib
import copy
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "common"))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "tests"))

import imf_pcps as I  # noqa: E402
import build_prices as P  # noqa: E402
from common import constants  # noqa: E402
import saved_pages  # noqa: E402

FIXTURES = os.path.join(ROOT, "pipeline", "tests", "fixtures")
DATA = os.path.join(ROOT, "data", "prices")
TABLE_IDS = [r[1] for r in I.IMF_SERIES]


def jload(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return json.load(f)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def flat(text):
    return " ".join(text.split())


ANSWER = jload("pipeline", "tests", "fixtures", "imf_pcps_answer.json")
CODELIST = jload("pipeline", "tests", "fixtures", "imf_pcps_codelist_quotations.json")
TERMS = jload("pipeline", "tests", "fixtures", "imf_terms_quotations.json")
REGISTRY = {s["id"]: s for s in jload("data", "sources.json")}
INDEX = {m["id"]: m for m in jload("data", "prices", "index.json")}
CACHE = jload("pipeline", "cache", "imf", "pcps.json")
NO_CLAIM = re.compile(r"public domain|open licen[cs]e|free to reuse", re.I)


def n_of(month):
    return int(month[:4]) * 12 + int(month[5:7]) - 1


def label(n):
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def answer_of(obs, order=None, country="G001", transformation="USD", frequency="M", links=True):
    """An answer of the SDMX 3.0 data service for {code: {"YYYY-MM": value}}, the series listed in `order` (default alphabetical, as the IMF lists them)."""
    codes = list(order or sorted(obs))
    months = sorted({m for c in codes for m in obs[c]})
    series = {}
    for i, c in enumerate(codes):
        series[f"0:{i}:0:0"] = {"attributes": [0, None, None],
                                "observations": {str(months.index(m)): [repr(v) if isinstance(v, float) else v, None, 0] for m, v in obs[c].items()}}
    out = {"meta": {}, "data": {"dataSets": [{"structure": 0, "action": "Replace", "series": series}], "structures": [{
        "dataSets": [0],
        "dimensions": {"series": [
            {"id": "COUNTRY", "keyPosition": 0, "values": [{"id": country}]},
            {"id": "INDICATOR", "keyPosition": 1, "values": [{"id": c} for c in codes]},
            {"id": "DATA_TRANSFORMATION", "keyPosition": 2, "values": [{"id": transformation}]},
            {"id": "FREQUENCY", "keyPosition": 3, "values": [{"id": frequency}]}],
            "observation": [{"id": "TIME_PERIOD", "keyPosition": 4, "values": [{"value": f"{m[:4]}-M{m[5:7]}"} for m in months]}]}}]}}
    if links:
        out["data"]["structures"][0]["links"] = copy.deepcopy(ANSWER["data"]["structures"][0]["links"])
    return out


def whole(cache=None, upto=None, since=None):
    """{code: {month: value}} of the committed cache, from `since` to `upto` (months as YYYY-MM) when given."""
    obs = (cache or CACHE)["obs"]
    return {c: {m: v for m, v in months.items() if (since is None or m >= since) and (upto is None or m <= upto)} for c, months in obs.items()}


class Cli(unittest.TestCase):
    """main() on files in a temporary folder: the cache, the answers and what a refusal leaves."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cache = os.path.join(self.tmp, "pcps.json")

    def raw(self):
        with open(self.cache, "rb") as f:
            return f.read()

    def save(self, name, answer):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(answer, f)
        return path

    def cache_doc(self):
        with open(self.cache, encoding="utf-8") as f:
            return json.load(f)

    def run_main(self, *paths, read="2026-12-01"):
        out = io.StringIO()
        code = 0
        with contextlib.redirect_stdout(out):
            try:
                I.main(["--from-file", *paths, "--read", read, "--cache", self.cache])
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 2
                if isinstance(e.code, str):
                    out.write(e.code)
        return code, out.getvalue()

    def seed(self):
        """The cache a first reading of the real history would write, made from the committed cache's own months."""
        code, text = self.run_main(self.save("seed.json", answer_of(whole())))
        self.assertEqual(code, 0, text)
        return self.raw()

    def refused(self, answer, fragment):
        before = self.raw() if os.path.exists(self.cache) else None
        code, text = self.run_main(self.save("bad.json", answer))
        self.assertNotEqual(code, 0, text)
        self.assertIn(fragment, text)
        after = self.raw() if os.path.exists(self.cache) else None
        self.assertEqual(before, after, "a refused answer leaves the cache byte for byte as it was")
        return text


class Parse(unittest.TestCase):
    def test_the_fixture_lists_its_series_in_its_own_order_and_not_in_the_tables(self):
        codes = [v["id"] for v in ANSWER["data"]["structures"][0]["dimensions"]["series"][1]["values"]]
        self.assertEqual(codes, sorted(codes))
        self.assertNotEqual(codes, I.CODES, "the fixture's order differs from the table's, so that a reader by position fails")
        self.assertEqual(sorted(codes), sorted(I.CODES))
        self.assertTrue(ANSWER["about"].startswith("A cut of an answer of the IMF's SDMX 3.0 data service"))
        self.assertIn("1 December 2026", ANSWER["about"])

    def test_the_code_and_the_month_are_read_from_the_dimensions(self):
        got = I.parse(ANSWER)
        dims = ANSWER["data"]["structures"][0]["dimensions"]
        times = [v["value"] for v in dims["observation"][0]["values"]]
        codes = [v["id"] for v in dims["series"][1]["values"]]
        for key, body in ANSWER["data"]["dataSets"][0]["series"].items():
            code = codes[int(key.split(":")[1])]
            want = {f"{times[int(k)][:4]}-{times[int(k)][6:8]}": float(o[0]) for k, o in body["observations"].items()}
            self.assertEqual(got[code], want, code)
        self.assertEqual(sorted(got), sorted(I.CODES))
        self.assertTrue(all(len(v) == 2 for v in got.values()))

    def test_a_series_whose_position_is_not_the_requests_is_not_mixed_up(self):
        """The same four series listed in the table's order give the same result: nothing depends on a position."""
        by_table = answer_of(I.parse(ANSWER), order=I.CODES)
        self.assertEqual(I.parse(by_table), I.parse(ANSWER))

    def test_values_are_the_floats_of_the_imf_s_strings_and_nothing_is_rounded(self):
        got = I.parse(ANSWER)
        raw = {}
        dims = ANSWER["data"]["structures"][0]["dimensions"]
        codes = [v["id"] for v in dims["series"][1]["values"]]
        for key, body in ANSWER["data"]["dataSets"][0]["series"].items():
            raw[codes[int(key.split(":")[1])]] = [o[0] for _, o in sorted(body["observations"].items(), key=lambda kv: int(kv[0]))]
        for code, strings in raw.items():
            self.assertEqual(list(got[code].values()), [float(s) for s in strings], code)
        self.assertTrue(any(len(s.split(".")[-1]) > 6 for ss in raw.values() for s in ss), "the fixture holds values with more than six decimals")

    def test_describe_reads_the_version_and_the_structure_from_the_links(self):
        self.assertEqual(I.describe(ANSWER), {"dataflow": "IMF.RES:PCPS", "version": "9.0.0", "structure": "DSD_PCPS 10.0.0"})
        other = copy.deepcopy(ANSWER)
        other["data"]["structures"][0]["links"][0]["urn"] = "urn:sdmx:org.sdmx.infomodel.datastructure.Dataflow=IMF.RES:PCPS(10.1.0)"
        self.assertEqual(I.describe(other)["version"], "10.1.0")
        other["data"]["structures"][0]["links"][0]["urn"] = "urn:sdmx:org.sdmx.infomodel.datastructure.Dataflow=IMF.STA:CPI(5.0.0)"
        with self.assertRaisesRegex(ValueError, "not IMF.RES:PCPS"):
            I.describe(other)
        none = copy.deepcopy(ANSWER)
        del none["data"]["structures"][0]["links"]
        with self.assertRaises(ValueError):
            I.describe(none)

    def refuses(self, fragment, edit):
        bad = copy.deepcopy(ANSWER)
        edit(bad)
        with self.assertRaisesRegex(ValueError, fragment):
            I.parse(bad)

    def test_every_refusal_of_parse(self):
        dims = lambda a: a["data"]["structures"][0]["dimensions"]  # noqa: E731
        first = lambda a: next(iter(a["data"]["dataSets"][0]["series"].values()))  # noqa: E731
        self.refuses("country G002, not G001", lambda a: dims(a)["series"][0]["values"].__setitem__(0, {"id": "G002"}))
        self.refuses("transformation INDEX, not USD", lambda a: dims(a)["series"][2]["values"].__setitem__(0, {"id": "INDEX"}))
        self.refuses("frequency A, not M", lambda a: dims(a)["series"][3]["values"].__setitem__(0, {"id": "A"}))
        self.refuses("code PLITH is not one of", lambda a: dims(a)["series"][1]["values"].__setitem__(0, {"id": "PLITH"}))
        self.refuses("no dimension COUNTRY", lambda a: dims(a)["series"].pop(0))
        self.refuses("no dimension FREQUENCY", lambda a: dims(a)["series"].pop(3))
        self.refuses("no observation dimension TIME_PERIOD", lambda a: dims(a).__setitem__("observation", []))
        self.refuses("is not YYYY-Mnn", lambda a: dims(a)["observation"][0]["values"].__setitem__(0, {"value": "2026-09"}))
        self.refuses("is not YYYY-Mnn", lambda a: dims(a)["observation"][0]["values"].__setitem__(0, {"value": "2026-M13"}))
        self.refuses("is not a number", lambda a: first(a)["observations"].__setitem__("0", ["n/a", None, 0]))
        self.refuses("is not a number", lambda a: first(a)["observations"].__setitem__("0", [None, None, 0]))
        self.refuses("is not positive", lambda a: first(a)["observations"].__setitem__("0", ["0", None, 0]))
        self.refuses("is not positive", lambda a: first(a)["observations"].__setitem__("0", ["-3.5", None, 0]))
        self.refuses("is not finite", lambda a: first(a)["observations"].__setitem__("0", ["Infinity", None, 0]))
        self.refuses("is not finite", lambda a: first(a)["observations"].__setitem__("0", ["NaN", None, 0]))
        self.refuses("points outside the time periods", lambda a: first(a)["observations"].__setitem__("9", ["1", None, 0]))
        self.refuses("is given twice", lambda a: dims(a)["observation"][0]["values"].__setitem__(1, {"value": "2026-M09"}))
        self.refuses("not an SDMX-JSON data message", lambda a: a.pop("data"))
        self.refuses("does not fit the 4 dimensions", lambda a: a["data"]["dataSets"][0]["series"].__setitem__("0:0:0", first(a)))

    def test_a_code_given_twice_is_refused(self):
        bad = copy.deepcopy(ANSWER)
        bad["data"]["structures"][0]["dimensions"]["series"][1]["values"][1] = {"id": bad["data"]["structures"][0]["dimensions"]["series"][1]["values"][0]["id"]}
        with self.assertRaisesRegex(ValueError, "given twice in one answer"):
            I.parse(bad)


class Check(Cli):
    def test_the_whole_history_is_accepted_on_an_empty_cache_and_again_on_itself(self):
        self.assertEqual(I.check(whole(), None), [])
        self.assertEqual(I.check(whole(), I.empty_cache()), [])
        self.assertEqual(I.check(whole(), CACHE), [])

    def test_the_first_reading_applies_the_structural_rules_only(self):
        short = {c: dict(list(v.items())[:6]) for c, v in whole().items()}
        self.assertTrue(any("fewer than 12" in p for p in I.check(short, I.empty_cache())))
        gappy = whole()
        del gappy["PURAN"]["2000-05"]
        self.assertTrue(any("PURAN: months are missing" in p for p in I.check(gappy, I.empty_cache())))
        missing = whole()
        del missing["PCOBA"]
        self.assertEqual([p for p in I.check(missing, I.empty_cache())], ["PCOBA: the answer holds no months of it"])
        # what only a cache can judge is not judged on an empty one: a start in 2020 is the first reading's
        late_start = {c: {m: v for m, v in months.items() if m >= "2020-01"} for c, months in whole().items()}
        self.assertEqual(I.check(late_start, I.empty_cache()), [])

    def test_a_recent_answer_that_reaches_back_three_months_is_accepted_and_one_that_does_not_is_not(self):
        last = max(CACHE["obs"]["PURAN"])
        reach = label(n_of(last) - 2)
        self.assertEqual(I.check(whole(since=reach), CACHE), [])
        one_later = label(n_of(last) - 1)
        problems = I.check(whole(since=one_later), CACHE)
        self.assertEqual(len(problems), 4)  # one for each code
        self.assertTrue(all("later than the cache's start" in p for p in problems), problems)

    def test_every_refusal_of_check_and_the_cache_is_left_as_it_was(self):
        seed = self.seed()
        last = max(CACHE["obs"]["PURAN"])
        # a code of the table missing from the answer
        part = whole()
        del part["PPALLA"]
        self.assertIn("PPALLA: the answer holds no months of it", self.refused(answer_of(part), "PPALLA"))
        # a series that starts later than the cache's (and no later start that reaches back to the third month before the cache's last)
        self.refused(answer_of(whole(since=label(n_of(last) - 1))), "later than the cache's start")
        # a last month older than the cache's
        self.refused(answer_of(whole(upto=label(n_of(last) - 1))), "before the cache's last month")
        # fewer than 12 months (only in the cache plus the answer: made on an empty cache of a short history)
        os.remove(self.cache)
        short = {c: dict(list(v.items())[:6]) for c, v in whole().items()}
        self.refused(answer_of(short), "fewer than 12")
        with open(self.cache, "wb") as f:
            f.write(seed)
        # a month already in the cache that changed by more than 50%
        moved = whole()
        month = sorted(moved["PCOBA"])[100]
        moved["PCOBA"][month] = moved["PCOBA"][month] * 1.6
        self.refused(answer_of(moved), f"PCOBA: {month} moves from")
        moved["PCOBA"][month] = CACHE["obs"]["PCOBA"][month] * 0.4
        self.refused(answer_of(moved), "by more than 50%")
        # a gap: months must be consecutive
        gappy = whole(since=label(n_of(last) - 12))
        del gappy["PURAN"][label(n_of(last) - 6)]
        self.refused(answer_of(gappy), "PURAN: months are missing in the answer")
        # the shape: a country, a transformation, a frequency, a code
        self.refused(answer_of(whole(), country="G002"), "country G002")
        self.refused(answer_of(whole(), transformation="INDEX"), "transformation INDEX")
        self.refused(answer_of(whole(), frequency="A"), "frequency A")
        self.refused(answer_of({**whole(), "PLITH": whole()["PURAN"]}), "PLITH")
        # an answer of another dataflow
        other = answer_of(whole())
        other["data"]["structures"][0]["links"] = [{"urn": "urn:sdmx:org.sdmx.infomodel.datastructure.Dataflow=IMF.STA:CPI(5.0.0)", "title": "Dataflow"},
                                                  {"urn": "urn:sdmx:org.sdmx.infomodel.datastructure.DataStructure=IMF.STA:DSD_CPI(5.0.0)", "title": "DataStructureDefinition"}]
        self.refused(other, "not IMF.RES:PCPS")
        self.assertEqual(self.raw(), seed)

    def test_a_refused_first_reading_writes_no_cache(self):
        self.refused(answer_of({**whole(), "PURAN": {m: 0 for m in whole()["PURAN"]}}), "is not positive")
        self.assertFalse(os.path.exists(self.cache))
        self.refused(answer_of({c: v for c, v in whole().items() if c != "PURAN"}), "PURAN")
        self.assertFalse(os.path.exists(self.cache))

    def test_a_small_revision_and_a_new_month_are_accepted_and_the_revision_is_named(self):
        seed = self.seed()
        last = max(CACHE["obs"]["PURAN"])
        new = label(n_of(last) + 1)
        before = label(n_of(last) - 2)
        part = whole(since=before)
        part["PURAN"][before] = part["PURAN"][before] * 1.04
        for c in part:
            part[c][new] = part[c][last] * 1.01
        code, text = self.run_main(self.save("update.json", answer_of(part)), read="2026-12-20")
        self.assertEqual(code, 0, text)
        self.assertIn(f"revised: PURAN {before} {CACHE['obs']['PURAN'][before]} -> ", text)
        self.assertEqual(text.count("revised:"), 1)
        doc = self.cache_doc()
        self.assertEqual(max(doc["obs"]["PURAN"]), new)
        self.assertEqual(doc["obs"]["PURAN"][new], part["PURAN"][new])
        self.assertEqual(doc["read"], "2026-12-20")
        self.assertEqual(len(doc["obs"]["PURAN"]), len(CACHE["obs"]["PURAN"]) + 1)
        self.assertNotEqual(self.raw(), seed)

    def test_the_same_answer_twice_changes_no_byte_and_a_new_day_alone_does_not_rewrite_the_file(self):
        self.seed()
        first = self.raw()
        code, text = self.run_main(self.save("seed.json", answer_of(whole())))
        self.assertEqual((code, self.raw()), (0, first))
        self.assertIn("no change", text)
        code, text = self.run_main(self.save("seed.json", answer_of(whole())), read="2027-01-03")
        self.assertEqual(self.raw(), first, "the day a person read an answer that changed nothing is not written")

    def test_a_new_version_of_the_dataflow_is_named_and_kept(self):
        self.seed()
        newer = answer_of(whole(since=label(n_of(max(CACHE["obs"]["PURAN"])) - 2)))
        newer["data"]["structures"][0]["links"][0]["urn"] = "urn:sdmx:org.sdmx.infomodel.datastructure.Dataflow=IMF.RES:PCPS(10.0.0)"
        code, text = self.run_main(self.save("newer.json", newer))
        self.assertEqual(code, 0, text)
        self.assertIn("the dataflow is now 10.0.0", text)
        self.assertEqual(self.cache_doc()["version"], "10.0.0")


class Merge(unittest.TestCase):
    def test_merge_names_a_revised_month_and_leaves_its_arguments_alone(self):
        before = json.dumps(CACHE, sort_keys=True)
        new = {"PURAN": {"2026-10": CACHE["obs"]["PURAN"]["2026-10"] * 1.1, "2026-09": CACHE["obs"]["PURAN"]["2026-09"]}}
        merged, revised = I.merge(CACHE, new, "2026-12-15")
        self.assertEqual(revised, [("PURAN", "2026-10", CACHE["obs"]["PURAN"]["2026-10"], new["PURAN"]["2026-10"])])
        self.assertEqual(json.dumps(CACHE, sort_keys=True), before)
        self.assertEqual(merged["read"], "2026-12-15")
        self.assertEqual(merged["obs"]["PCOBA"], CACHE["obs"]["PCOBA"])
        self.assertEqual(list(merged["obs"]["PURAN"]), sorted(merged["obs"]["PURAN"]))

    def test_a_month_that_is_the_same_is_not_a_revision(self):
        merged, revised = I.merge(CACHE, whole(since="2026-08"), "2026-12-15")
        self.assertEqual(revised, [])
        self.assertEqual(merged["obs"], CACHE["obs"])

    def test_save_cache_writes_only_when_a_value_or_a_month_changed(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x", "pcps.json")
            self.assertTrue(I.save_cache(CACHE, path))
            with open(path, "rb") as f:
                text = f.read()
            self.assertTrue(text.endswith(b"\n") and text.startswith(b"{\n \""), "indent 1, a trailing newline")
            self.assertEqual(json.loads(text), CACHE)
            self.assertEqual(list(json.loads(text)), sorted(json.loads(text)), "sorted keys")
            other = dict(CACHE, read="2027-02-02", answers=[])
            self.assertFalse(I.save_cache(other, path))
            with open(path, "rb") as f:
                self.assertEqual(f.read(), text)
            changed = copy.deepcopy(CACHE)
            changed["obs"]["PURAN"]["2026-10"] += 1
            self.assertTrue(I.save_cache(changed, path))
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["obs"]["PURAN"]["2026-10"], changed["obs"]["PURAN"]["2026-10"])


class TheCacheAndTheSeries(unittest.TestCase):
    def test_the_cache_has_the_shape_of_the_design(self):
        self.assertEqual({k: CACHE[k] for k in ("dataflow", "country", "transformation", "frequency")},
                         {"dataflow": "IMF.RES:PCPS", "country": "G001", "transformation": "USD", "frequency": "M"})
        self.assertEqual(CACHE["structure"], "DSD_PCPS 10.0.0")
        self.assertRegex(CACHE["version"], r"^\d+\.\d+\.\d+$")
        self.assertRegex(CACHE["read"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(sorted(CACHE["obs"]), sorted(I.CODES))
        for a in CACHE["answers"]:
            self.assertEqual(sorted(a), ["bytes", "name"])
        text = read("pipeline", "cache", "imf", "pcps.json")
        self.assertEqual(text, json.dumps(CACHE, indent=1, sort_keys=True) + "\n")

    def test_the_cache_holds_consecutive_months_of_finite_positive_values(self):
        for code, months in CACHE["obs"].items():
            ns = [n_of(m) for m in sorted(months)]
            self.assertEqual(ns, list(range(ns[0], ns[0] + len(ns))), code)
            self.assertTrue(all(isinstance(v, float) and v > 0 and v < float("inf") for v in months.values()), code)
            self.assertGreaterEqual(len(months), I.MIN_MONTHS)

    def test_the_cache_is_what_its_own_answers_give_when_they_are_on_the_machine(self):
        """The saved answers a person read are not on GitHub: where they are, the cache is rebuilt from them and compared."""
        paths = saved_pages.require(self, *[a["name"] for a in CACHE["answers"]])
        new, source, answers = I.read_files(paths)
        merged, revised = I.merge(I.empty_cache(), new, CACHE["read"], source, answers)
        self.assertEqual(revised, [])
        self.assertEqual(merged, CACHE)

    def test_series_equal_the_cache_month_by_month(self):
        got = I.series(P.meta_of, CACHE)
        self.assertEqual([m["id"] for _, m in got], TABLE_IDS)
        for (code, sid, k, name, unit, desc, reading), (doc, meta) in zip(I.IMF_SERIES, got):
            months = CACHE["obs"][code]
            first = n_of(min(months))
            self.assertEqual((doc["id"], doc["freq"], doc["start"]), (sid, "M", min(months)))
            self.assertEqual(len(doc["v"]), n_of(max(months)) - first + 1)
            for i, v in enumerate(doc["v"]):
                self.assertEqual(v, months.get(label(first + i)), f"{sid} {label(first + i)}")
            self.assertEqual((meta["s"], meta["k"], meta["name"], meta["unit"], meta["freq"]), ("imf-pcps", k, name, unit, "M"))
            self.assertEqual((meta["start"], meta["end"]), (min(months), max(months)))
            self.assertEqual(meta["basis"].startswith("As the IMF describes it: “" + desc + "”"), True)
            self.assertEqual(("Reading of the atlas" in meta["basis"]), reading is not None)

    def test_the_series_files_and_the_index_are_what_the_committed_cache_gives(self):
        for doc, meta in I.series(P.meta_of, CACHE):
            self.assertEqual(jload("data", "prices", doc["id"] + ".json"), doc)
            entry = INDEX[doc["id"]]
            for key, value in meta.items():
                self.assertEqual(entry[key], value, f"{doc['id']} {key}")
            self.assertNotIn("kind", entry, "a quote or an average of quotes has no kind")
            self.assertNotIn("closed", entry)
            self.assertNotIn("dp", entry, "the values keep the IMF's digits: more decimals than the decimals rule counts")

    def test_the_index_entries_carry_the_day_the_answers_were_fetched(self):
        """No scheduled job reads the IMF, so the site says when the series were fetched: each entry has the `read` of the cache."""
        imf = [m for m in INDEX.values() if m["s"] == "imf-pcps"]
        self.assertEqual(sorted(m["id"] for m in imf), sorted(TABLE_IDS))
        for m in imf:
            self.assertEqual(m.get("read"), CACHE["read"], m["id"])
        # the builder takes it from the cache it is given, and the key figures, which print no date, do not copy it
        other = dict(copy.deepcopy(CACHE), read="2027-03-04")
        self.assertEqual({meta["read"] for _, meta in I.series(P.meta_of, other)}, {"2027-03-04"})
        self.assertEqual([m["id"] for m in jload("data", "prices", "figures.json").values() if "read" in m], [])
        self.assertEqual([i for i, m in INDEX.items() if "read" in m and m["s"] != "imf-pcps"], [])

    def test_a_code_the_cache_lacks_gives_no_series_and_the_previous_file_stays(self):
        less = copy.deepcopy(CACHE)
        del less["obs"]["PLMMODY"]
        self.assertEqual([m["id"] for _, m in I.series(P.meta_of, less)], [i for i in TABLE_IDS if i != "imf-molybdenum-m"])
        self.assertEqual(I.series(P.meta_of, I.empty_cache()), [])

    def test_a_gap_in_the_cache_is_a_none_in_the_series(self):
        gap = copy.deepcopy(CACHE)
        del gap["obs"]["PURAN"]["2000-05"]
        doc = next(d for d, m in I.series(P.meta_of, gap) if m["id"] == "imf-uranium-m")
        self.assertEqual(doc["v"][n_of("2000-05") - n_of(doc["start"])], None)
        self.assertEqual(len(doc["v"]), len(CACHE["obs"]["PURAN"]))

    def test_the_note_names_the_averaging_and_the_equal_last_two_months_only_while_they_are_equal(self):
        same, different = copy.deepcopy(CACHE), copy.deepcopy(CACHE)
        for c in I.CODES:
            last, prev = sorted(CACHE["obs"][c])[-1], sorted(CACHE["obs"][c])[-2]
            same["obs"][c][last] = same["obs"][c][prev]
            different["obs"][c][last] = different["obs"][c][prev] * 1.01
        for _, meta in I.series(P.meta_of, same):
            self.assertTrue(meta["note"].startswith(I.AVERAGING), meta["id"])
            self.assertTrue(meta["note"].endswith("; " + I.SAME_LAST_TWO), meta["id"])
        for _, meta in I.series(P.meta_of, different):
            self.assertEqual(meta["note"], I.AVERAGING, meta["id"])

    def test_the_published_notes_follow_the_cache(self):
        for code, sid, *_ in I.IMF_SERIES:
            months = sorted(CACHE["obs"][code])
            equal = CACHE["obs"][code][months[-1]] == CACHE["obs"][code][months[-2]]
            self.assertEqual(I.SAME_LAST_TWO in INDEX[sid]["note"], equal, sid)
            self.assertTrue(INDEX[sid]["note"].startswith("IMF monthly average of weekly or daily values (Primary Commodity Price System)"), sid)

    def test_the_averaging_sentence_is_the_imf_s_own_in_the_fixture(self):
        said = TERMS["pages"]["technical_documentation"]["sentences"]["averaging"]
        self.assertEqual(said, "Benchmark prices are obtained from various sources at high frequency and converted to monthly frequency by averaging weekly or daily values.")
        self.assertTrue(I.AVERAGING.startswith("IMF monthly average of weekly or daily values"))
        self.assertIn("averaging weekly or daily values", said)

    def test_the_four_series_are_monthly_in_the_units_of_the_table(self):
        for code, sid, k, name, unit, _, _ in I.IMF_SERIES:
            m = INDEX[sid]
            self.assertEqual((m["freq"], m["s"], m["unit"], m["k"]), ("M", "imf-pcps", unit, k))
        self.assertEqual({r[4] for r in I.IMF_SERIES}, {"USD/lb", "USD/t", "USD/troy oz"})
        for r in I.IMF_SERIES:
            self.assertTrue(r[4].startswith("USD/"), "the currency switch of the price drawer applies to every monthly series whose unit starts with USD/")


class TheDescriptionsAreTheImfs(unittest.TestCase):
    def test_the_descriptions_of_the_table_are_those_of_the_codelist_quotations(self):
        self.assertEqual(sorted(CODELIST["codes"]), sorted(I.CODES))
        self.assertEqual(CODELIST["read"], "2026-12-01")
        self.assertTrue(CODELIST["address"].startswith("https://api.imf.org/external/sdmx/3.0/structure/codelist/IMF.RES/CL_PCPS_INDICATOR"))
        for row in I.IMF_SERIES:
            self.assertEqual(row[5], CODELIST["codes"][row[0]]["description"], row[0])

    def test_the_codelist_quotations_are_what_the_saved_code_list_says_when_it_is_on_the_machine(self):
        path, = saved_pages.require(self, CODELIST["saved"])
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        codes = {c["id"]: c for c in saved["data"]["codelists"][0]["codes"]}
        for code, q in CODELIST["codes"].items():
            self.assertEqual((codes[code]["name"], codes[code]["description"]), (q["name"], q["description"]), code)

    def test_the_cobalt_reading_is_named_a_reading_and_the_others_have_none(self):
        readings = {r[0]: r[6] for r in I.IMF_SERIES}
        self.assertEqual([c for c, r in readings.items() if r], ["PCOBA"])
        text = readings["PCOBA"]
        self.assertIn("name says US dollars per pound", text)
        self.assertIn("description says USD/ton", text)
        self.assertIn("dollars per tonne", text)
        self.assertEqual(INDEX["imf-cobalt-m"]["unit"], "USD/t")
        for _, sid, *_ in I.IMF_SERIES:
            self.assertNotIn("U3O8", INDEX[sid]["basis"] + INDEX[sid]["name"])  # no saved IMF page names it
        self.assertNotIn("spot price of uranium", INDEX["imf-uranium-m"]["name"].lower())
        self.assertIn("NUEXCO restricted price", INDEX["imf-uranium-m"]["name"])

    def test_the_names_use_the_imf_s_words(self):
        for sid in ("imf-cobalt-m", "imf-palladium-m", "imf-molybdenum-m"):
            self.assertIn("LME spot price", INDEX[sid]["name"])
            self.assertNotIn("cash", INDEX[sid]["name"].lower())  # "LME cash" is the USGS's word for another series


class Units(unittest.TestCase):
    """The unit of an IMF series is a reading, held against the USGS annual prices of the same product over the years both series cover that the USGS does not
    mark estimated (every year here is derived from the files)."""

    @staticmethod
    def annual_mean(code, year):
        months = [CACHE["obs"][code].get(f"{year}-{m:02d}") for m in range(1, 13)]
        return sum(months) / 12 if all(v is not None for v in months) else None

    @staticmethod
    def usgs_years(sid):
        doc = jload("data", "prices", sid + ".json")
        marked = set()
        for a, b in INDEX[sid].get("est") or []:
            marked |= set(range(int(a[:4]), int(b[:4]) + 1))
        return {int(doc["start"]) + i: v for i, v in enumerate(doc["v"]) if v is not None and int(doc["start"]) + i not in marked}

    def ratios(self, code, sid, convert):
        out = {}
        for year, usgs in self.usgs_years(sid).items():
            mean = self.annual_mean(code, year)
            if mean is not None:
                out[year] = convert(mean) / usgs
        return out

    def test_cobalt_in_dollars_per_tonne_is_the_usgs_lme_price_in_dollars_per_pound(self):
        per_lb = 1000 / constants.KG_PER_LB
        r = self.ratios("PCOBA", "usgs-cobalt-lme-a", lambda x: x / per_lb)
        self.assertGreaterEqual(len(r), 3, "at least three years are held against each other")
        for year, ratio in r.items():
            self.assertAlmostEqual(ratio, 1, delta=0.015, msg=f"{year}: {ratio}")
        # a unit of dollars per pound would be 2,204 times the USGS figure: the reading is an order of magnitude check as much as a precision one
        for year, ratio in self.ratios("PCOBA", "usgs-cobalt-lme-a", lambda x: x).items():
            self.assertGreater(ratio, 1000, year)

    def test_palladium_in_dollars_per_troy_ounce_is_the_usgs_price(self):
        r = self.ratios("PPALLA", "usgs-palladium-a", lambda x: x)
        self.assertGreaterEqual(len(r), 3)
        for year, ratio in r.items():
            self.assertAlmostEqual(ratio, 1, delta=0.03, msg=f"{year}: {ratio}")

    def test_molybdenum_in_dollars_per_tonne_is_of_the_order_of_the_usgs_oxide_price_per_kilogram(self):
        r = self.ratios("PLMMODY", "usgs-molybdenum-a", lambda x: x / 1000)
        self.assertGreaterEqual(len(r), 3)
        for year, ratio in r.items():
            self.assertAlmostEqual(ratio, 1, delta=0.10, msg=f"{year}: {ratio}")
        # the two are not the same product (a roasted concentrate and an oxide): an order check, and the products differ
        self.assertTrue(all(abs(x - 1) > 0 for x in r.values()))

    def test_the_years_held_against_each_other_do_not_include_an_estimate(self):
        for sid in ("usgs-cobalt-lme-a", "usgs-palladium-a", "usgs-molybdenum-a"):
            est = {y for a, b in INDEX[sid].get("est") or [] for y in range(int(a[:4]), int(b[:4]) + 1)}
            self.assertTrue(est, f"{sid} marks its last year estimated")
            self.assertFalse(est & set(self.usgs_years(sid)), sid)


class Uranium(unittest.TestCase):
    """The IMF's uranium is the Nuexco restricted price. Its comparison with the "Uranium industry spot price" of the Australian Resources and Energy Quarterly
    (sheet 22, the method of the atlas's own check) is made only where that workbook is on the machine: it is third-party content and is not in the repository."""

    WORKBOOK = os.path.join(ROOT, "raw", "australia", "disr-req", "resources-and-energy-quarterly-december-2025-historical-data.xlsx")
    SHEET, DATE_COLUMN, VALUE_COLUMN = "22", 5, 15

    @classmethod
    def yearly_gap(cls, path, imf, years):
        """{year: mean over its months of IMF / industry spot - 1, in percent}, over the months both series have."""
        import openpyxl

        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        req = {}
        for r in wb[cls.SHEET].iter_rows(values_only=True):
            if len(r) > cls.VALUE_COLUMN and hasattr(r[cls.DATE_COLUMN], "year") and isinstance(r[cls.VALUE_COLUMN], (int, float)):
                req[(r[cls.DATE_COLUMN].year, r[cls.DATE_COLUMN].month)] = float(r[cls.VALUE_COLUMN])
        out = {}
        for y in years:
            diffs = [imf[f"{y}-{m:02d}"] / req[(y, m)] - 1 for m in range(1, 13) if (y, m) in req and f"{y}-{m:02d}" in imf]
            if diffs:
                out[y] = 100 * sum(diffs) / len(diffs)
        return out

    def test_the_method_on_a_workbook_made_here(self):
        """The reading of the sheet and the yearly mean, proved on a small workbook of the same layout whose industry price is the IMF's divided by 0.8."""
        import openpyxl

        with tempfile.TemporaryDirectory() as d:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = self.SHEET
            ws.append(["header"])
            for m, v in CACHE["obs"]["PURAN"].items():
                if "2022-01" <= m <= "2023-12":
                    row = [None] * (self.VALUE_COLUMN + 1)
                    row[self.DATE_COLUMN] = date(int(m[:4]), int(m[5:]), 1)
                    row[self.VALUE_COLUMN] = v / 0.8
                    ws.append(row)
            path = os.path.join(d, "req.xlsx")
            wb.save(path)
            got = self.yearly_gap(path, CACHE["obs"]["PURAN"], (2021, 2022, 2023))
        self.assertEqual(sorted(got), [2022, 2023])
        for y in (2022, 2023):
            self.assertAlmostEqual(got[y], -20.0, places=6)

    def test_the_imf_series_is_below_the_industry_spot_price_by_a_fifth_from_2022_to_2025(self):
        if not os.path.exists(self.WORKBOOK):
            self.skipTest("the Resources and Energy Quarterly workbook is not on this machine")
        got = self.yearly_gap(self.WORKBOOK, CACHE["obs"]["PURAN"], (2022, 2023, 2024, 2025))
        self.assertEqual(sorted(got), [2022, 2023, 2024, 2025])
        for year, mean in got.items():
            self.assertLess(mean, 0, year)
            self.assertTrue(17 <= -mean <= 22, f"{year}: {mean:.1f}%")


class TheRegistryAndTheCredit(unittest.TestCase):
    ENTRY = REGISTRY["imf-pcps"]
    SENTENCES = {s for page in TERMS["pages"].values() for s in page["sentences"].values()}

    def test_the_entry_names_the_dataset_and_its_publisher(self):
        e = self.ENTRY
        self.assertEqual((e["name"], e["publisher"], e["url"]), ("IMF Primary Commodity Price System (PCPS)", "International Monetary Fund", "https://data.imf.org/en/datasets/IMF.RES:PCPS"))
        self.assertEqual(e["use"], "Monthly prices of uranium, cobalt, palladium and molybdenum")
        self.assertIn("updated monthly", e["update"])
        self.assertIn("the day is not stated", e["update"])
        self.assertIn(TERMS["pages"]["commodity_prices_page"]["address"], e["update"])
        self.assertIn(TERMS["pages"]["commodity_prices_page"]["sentences"]["updated"], e["update"])

    def test_the_fixture_has_the_pages_the_day_each_was_read_and_the_credit(self):
        self.assertEqual(set(TERMS["pages"]), {"terms", "technical_documentation", "commodity_prices_page"})
        for page in TERMS["pages"].values():
            self.assertEqual(page["read"], "2026-12-01")
            self.assertTrue(page["address"].startswith("https://www.imf.org/"))
        self.assertEqual(TERMS["pages"]["terms"]["address"], "https://www.imf.org/en/About/Copyright-and-Terms")
        self.assertEqual(set(TERMS["pages"]["terms"]["sentences"]), {"list", "users_may", "transformation", "bulk", "systematic", "third_party"})

    def test_the_fixture_is_what_the_saved_pages_say_when_they_are_on_the_machine(self):
        found = {name: saved_pages.find(page["saved"]) for name, page in TERMS["pages"].items()}
        if not any(found.values()):
            self.skipTest(saved_pages.message(*[page["saved"] for page in TERMS["pages"].values()]))
        for name, page in TERMS["pages"].items():
            if not found[name]:
                continue
            with open(found[name], encoding="utf-8") as f:
                text = f.read()
            text = flat(re.sub(r"<[^>]+>", " ", text))
            import html as H

            text = flat(H.unescape(text))
            for key, sentence in page["sentences"].items():
                self.assertIn(flat(sentence), text, f"{name}: {key}")

    def test_the_licence_quotes_only_sentences_the_imf_wrote(self):
        text = self.ENTRY["licence"]
        quoted = re.findall(r"\"([^\"]+)\"", text)
        self.assertTrue(quoted)
        for q in quoted:
            self.assertTrue(any(q == s or q.rstrip(".,;") == s.rstrip(".,;") or q in s for s in self.SENTENCES), f"not a sentence of the IMF's pages: {q!r}")
        # the sentences that make the text not selective are all there: the permission, the transformation and the three reservations
        for key in ("users_may", "transformation", "bulk", "systematic", "third_party"):
            self.assertIn(TERMS["pages"]["terms"]["sentences"][key], text, key)
        self.assertIn(TERMS["pages"]["technical_documentation"]["sentences"]["averaging"], text)
        self.assertIn("Primary Commodity Prices;", text)
        for page in ("terms", "technical_documentation"):
            self.assertIn(TERMS["pages"][page]["address"], text)
        self.assertIn("read on 1 December 2026", text)

    def test_notice_and_methodology_quote_the_same_sentences_and_say_what_the_registry_says(self):
        for name in ("NOTICE.md", "METHODOLOGY.md"):
            text = flat(read(name))
            for key in ("list", "users_may", "transformation", "bulk", "systematic", "third_party"):
                self.assertIn(flat(TERMS["pages"]["terms"]["sentences"][key]), text, f"{name}: {key}")
            self.assertIn(flat(TERMS["pages"]["technical_documentation"]["sentences"]["averaging"]), text, name)
            self.assertIn(TERMS["pages"]["terms"]["address"], text)
            self.assertIn(I.CREDIT, text, name)
            self.assertIn("No decision of the owner names these series" if name == "NOTICE.md" else "a choice made without the owner", text)
            self.assertIn("terms to be confirmed" if name == "NOTICE.md" else "(terms to be confirmed)", text)
        # no sentence of the two documents that quotes the IMF says public domain, open or free to reuse of its series
        block = flat(read("NOTICE.md"))
        block = block[block.index("**International Monetary Fund**"):]
        block = block[:block.index("**Unit definitions**")]
        self.assertIsNone(NO_CLAIM.search(block))
        meth = flat(read("METHODOLOGY.md"))
        meth = meth[meth.index("**Monthly prices of the IMF.**"):]
        meth = meth[:meth.index("Baltic Exchange freight indices are proprietary")]
        self.assertIsNone(NO_CLAIM.search(meth))
        self.assertIsNone(re.search(r"through FRED|through the FRED", block + meth))
        for words in ("no script of the repository makes a request to an IMF host", "The cobalt unit is a reading", "does not know which of the two is the better reference",
                      "third-party content", "answered 502 four times", "not loaded"):
            self.assertIn(words, meth)

    def test_the_licence_makes_no_claim_that_no_page_makes(self):
        text = self.ENTRY["licence"]
        self.assertIsNone(NO_CLAIM.search(text))
        self.assertIsNone(re.search(r"decided|accepted", text, re.I), "no decision of the owner names these series")
        self.assertIn("No decision of the owner names these series", text)
        self.assertTrue(text.rstrip().endswith("(terms to be confirmed)"))
        self.assertIn("The atlas runs no scheduled request to the IMF", text)
        for field in ("name", "use", "access", "update"):
            self.assertIsNone(NO_CLAIM.search(self.ENTRY[field]), field)

    def fetched_on(self):
        """The words of the day the answers were fetched, from the cache's `read`."""
        day = date.fromisoformat(CACHE["read"])
        return f"fetched on {day.day} {day:%B} {day.year}"

    def test_the_access_says_what_runs_and_gives_no_count_of_requests(self):
        access = self.ENTRY["access"]
        self.assertNotIn("saved by a person", access)
        for words in (self.fetched_on(), "pipeline/prices/imf_pcps.py --from-file", "pipeline/cache/imf/pcps.json", "no scheduled job", "listed in PROGRESS.md", "a choice made without the owner"):
            self.assertIn(words, access)
        self.assertNotIn("request a month", access)
        self.assertNotIn("twice", access)
        self.assertNotIn("at most", access)
        self.assertIsNone(re.search(r"\b\d+ (requests?|a month)", access))

    def test_no_text_says_that_a_person_saved_or_reads_the_answers_of_the_cache(self):
        """The answers of the cache were requested by a tool and saved as files: the texts say when, and do not say that a person asked for them,
        saved them or reads them. The steps of a future refresh in docs/UPDATING.md, which a person makes, are not these."""
        licence = self.ENTRY["licence"]
        self.assertNotIn("a person reads", licence)
        self.assertIn(self.fetched_on(), licence)
        notice = flat(read("NOTICE.md"))
        notice = notice[notice.index("**International Monetary Fund**"):notice.index("**Unit definitions**")]
        self.assertNotIn("that a person saved", notice)
        self.assertIn(self.fetched_on(), notice)
        meth = flat(read("METHODOLOGY.md"))
        meth = meth[meth.index("**Monthly prices of the IMF.**"):meth.index("Baltic Exchange freight indices are proprietary")]
        self.assertNotIn("A person asks", meth)
        self.assertIn("The current answers were " + self.fetched_on(), meth)
        self.assertIn("the answers saved on " + self.fetched_on().removeprefix("fetched on "), meth)
        self.assertNotIn("that a person saved", flat(I.__doc__))
        updating = flat(read("docs", "UPDATING.md"))
        section = updating[updating.index("### IMF Primary Commodity Prices"):updating.index("### United States customs districts")]
        self.assertNotIn("asked for and saved", section)
        self.assertIn(self.fetched_on(), section)
        self.assertNotIn("a person last read", updating)

    def test_the_steps_of_a_refresh_change_the_typed_texts_before_they_test_and_commit(self):
        """The unit tests hold the typed day to the cache's `read`: a refresh runs them and commits only after step 4 has changed the texts. `access` also
        says how the answers were asked for, and step 1 of a refresh asks otherwise: step 4 names those words."""
        updating = flat(read("docs", "UPDATING.md"))
        section = updating[updating.index("### IMF Primary Commodity Prices"):updating.index("### United States customs districts")]
        step3 = section[section.index("3. **Build the series.**"):section.index("4. **What a refresh")]
        step4 = section[section.index("4. **What a refresh"):section.index("Until a person reads a newer answer")]
        self.assertNotIn("test_imf_pcps.py", step3)
        self.assertNotIn("Commit", step3)
        run = step4.index('-p "test_imf_pcps.py"')
        self.assertGreater(run, step4.index("in the first paragraph of this section"))
        self.assertIn("commit the cache, the four series files, `index.json`, `figures.json` and the texts edited above together", step4[run:])
        asked = re.search(r"one request for (?:each code|the four codes)", self.ENTRY["access"])
        self.assertIsNotNone(asked)
        self.assertIn(asked.group(0), step4)

    def licence_of(self, text):
        node = shutil.which("node")
        if not node:
            return None
        program = (
            "import { licenceAllows } from %s;"
            "console.log(JSON.stringify(licenceAllows(JSON.parse(process.env.TEXT))));"
        ) % json.dumps("file://" + os.path.join(ROOT, "web", "src", "lib", "licence.ts"))
        r = subprocess.run([node, "--input-type=module", "-e", program], capture_output=True, text=True, env=dict(os.environ, TEXT=json.dumps(text)), timeout=60)
        if r.returncode != 0:
            raise AssertionError("node could not read licence.ts: " + r.stderr[-500:])
        return json.loads(r.stdout)

    def test_the_site_s_rule_gives_no_download_of_the_series(self):
        """licenceAllows() of web/src/lib/licence.ts, run by node on the registry's text, is false: no CSV of these series is offered."""
        got = self.licence_of(self.ENTRY["licence"])
        if got is None:
            self.skipTest("node is not on this machine")
        self.assertIs(got, False)
        # the same text without its last words would be read as the IMF's permission: the words are what refuses it
        self.assertIs(self.licence_of(self.ENTRY["licence"].replace("(terms to be confirmed)", "")), True)

    def test_the_rule_reads_terms_to_be_confirmed_as_no_permission(self):
        src = read("web", "src", "lib", "licence.ts")
        self.assertRegex(src, r"NO_PERMISSION[^=]*= \[\s*/terms to be confirmed/i")
        self.assertIn("IMF terms of use for statistical data", src)  # the pattern that would give the permission is there; the ending refuses it

    def test_the_credit_line_is_the_imf_s_own_form(self):
        self.assertEqual(I.CREDIT, TERMS["credit"])
        self.assertEqual(I.CREDIT, "Source: International Monetary Fund, Primary Commodity Price System (PCPS), https://data.imf.org/en/datasets/IMF.RES:PCPS")
        form = TERMS["pages"]["terms"]["sentences"]["users_may"]
        self.assertIn("“Source: International Monetary Fund, Database Name, <<link to the dataset>>.”", form)
        self.assertTrue(I.CREDIT.startswith("Source: International Monetary Fund, "))
        self.assertTrue(I.CREDIT.endswith(self.ENTRY["url"]))
        about = read("web", "src", "components", "AboutDialog.tsx")
        self.assertIn("Source: International Monetary Fund, Primary Commodity Price System (PCPS),", about)
        self.assertIn("https://data.imf.org/en/datasets/IMF.RES:PCPS", about)

    def test_the_table_of_sources_carries_the_row(self):
        self.assertIn("`imf-pcps`", read("DATA_SOURCES.md"))
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "pipeline", "common", "sources_table.py"), "--check"], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_short_word_and_the_refusal_word_are_where_the_site_reads_them(self):
        self.assertIn("'imf-pcps': 'IMF'", read("web", "src", "components", "ui.tsx"))
        self.assertIn("'imf-pcps': { by: 'IMF', values: 'IMF monthly averages' }", read("web", "src", "components", "PriceBoard.tsx"))
        self.assertIn("'imf-pcps': 'the IMF commodity prices (PCPS)'", read("web", "src", "lib", "csv.ts"))
        self.assertIn('"imf-pcps": "IMF"', read("pipeline", "common", "changes.py"))


class NoJobAndNoRequest(unittest.TestCase):
    """The owner has not answered whether a scheduled monthly request to the IMF is acceptable: nothing in the repository makes one."""

    def test_the_module_has_no_network_code(self):
        src = read("pipeline", "prices", "imf_pcps.py")
        for bad in ("urllib", "urlopen(", "requests", "http.client", "socket", "import fetch", "from common import fetch", "subprocess"):
            self.assertNotIn(bad, src, f"imf_pcps.py must not hold {bad!r}")
        for bad in ("def fetch", "def due", "IMF_AUTOMATED"):
            self.assertNotIn(bad, src)

    def test_no_workflow_status_or_staleness_entry_names_the_source(self):
        for parts in ((".github", "workflows", "update-prices.yml"), ("pipeline", "common", "status.py"), ("pipeline", "common", "staleness.py"),
                      ("pipeline", "prices", "fetch_prices.py"), ("web", "src", "lib", "status.ts"), ("web", "src", "components", "AboutFresh.tsx")):
            self.assertNotIn("imf-pcps", read(*parts), "/".join(parts))
        for parts in ((".github", "workflows"),):
            for name in os.listdir(os.path.join(ROOT, *parts)):
                self.assertNotIn("imf_pcps", read(*parts, name), name)
                self.assertNotIn("api.imf.org", read(*parts, name), name)

    def test_the_builder_reads_the_tracked_cache_and_nothing_else_of_the_imf(self):
        src = read("pipeline", "prices", "build_prices.py")
        self.assertIn("IMF.series(meta_of)", src)
        self.assertNotIn("api.imf.org", src)

    def test_a_stale_hand_fed_series_records_nothing_in_the_weekly_job(self):
        """late_series() of fetch_prices.py reports only the sources the job itself reads: an IMF series that is old is not recorded as a failure."""
        import fetch_prices as F

        with tempfile.TemporaryDirectory() as d:
            idx = [{"id": "imf-x-m", "freq": "M", "s": "imf-pcps", "end": "2020-01", "k": "k"},
                   {"id": "freight-ppi-m", "freq": "M", "s": "bls", "end": "2020-01", "k": "freight"}]
            with open(os.path.join(d, "index.json"), "w") as f:
                json.dump(idx, f)
            saved = F.DATA_PRICES
            F.DATA_PRICES = d
            try:
                with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
                    late = F.late_series()
                    stale = P.stale_by_source(idx, date(2026, 12, 2))
            finally:
                F.DATA_PRICES = saved
        self.assertNotIn("imf-pcps", late)
        self.assertEqual(sorted(late), ["bls"])
        self.assertIn("imf-pcps", stale, "the series is late for the site's own check, which only prints a line")

    def test_the_published_series_are_not_late_on_the_day_their_answers_were_read(self):
        read_on = date.fromisoformat(CACHE["read"])
        self.assertEqual(P.check_freshness(list(INDEX.values()), read_on), [])


class OpensOn(unittest.TestCase):
    def test_cobalt_and_molybdenum_open_on_the_monthly_series_and_the_usgs_annual_ones_follow(self):
        self.assertEqual(P.OPENS_ON["cobalt"], "imf-cobalt-m")
        self.assertEqual(P.OPENS_ON["molybdenum"], "imf-molybdenum-m")
        order = [m["id"] for m in INDEX.values() if not m.get("hidden")]
        for k, first in (("cobalt", "imf-cobalt-m"), ("molybdenum", "imf-molybdenum-m"), ("pgm", "platinum-m"), ("uranium", "imf-uranium-m")):
            ids = [m["id"] for m in INDEX.values() if m["k"] == k and not m.get("hidden")]
            self.assertEqual(ids[0], first, k)
        pgm = [m["id"] for m in INDEX.values() if m["k"] == "pgm" and not m.get("hidden")]
        self.assertEqual(pgm[:2], ["platinum-m", "imf-palladium-m"], "palladium follows platinum by order_key, before the annual series")
        self.assertIn("usgs-palladium-a", pgm[2:])
        self.assertEqual(P.opening_problems(list(INDEX.values())), [])
        self.assertTrue(order)

    def test_the_only_mode_knows_the_four_series_and_builds_them_from_the_tracked_cache(self):
        known = P.ONLY_READERS["imf-pcps"][0]()
        self.assertEqual(known, set(TABLE_IDS))
        built = P.only_imf(set(TABLE_IDS))
        self.assertEqual([m["id"] for _, m in built], TABLE_IDS)


class TheMolybdenumSentence(unittest.TestCase):
    def test_the_builder_no_longer_says_that_no_monthly_series_was_loaded_of_molybdenum(self):
        src = read("pipeline", "commodities", "build_commodities.py")
        i = src.index('if cid == "molybdenum":\n                since')
        branch = src[i:src.index("else:", i)]
        self.assertNotIn("No monthly series was loaded", branch)
        self.assertIn("IMF", branch)
        self.assertIn("USGS annual average price of US molybdic oxide", branch)
        self.assertIn("the file does not say whether the kilogram is of the oxide or of the molybdenum in it", branch)
        self.assertIn('_price_span("imf-molybdenum-m")', branch)
        self.assertNotRegex(branch, r"since 20\d\d")  # the year comes from the index, never typed
        # the graphite branch keeps the sentence
        self.assertIn("No monthly series was loaded", src[src.index("else:", i):src.index("else:", i) + 600])

    def test_the_page_s_own_note_once_the_builder_has_run(self):
        notes = jload("data", "commodities", "molybdenum.json")["notes"]
        price = next(n for n in notes if n.startswith("Price:"))
        if "No monthly series was loaded" in price:
            self.skipTest("data/commodities/molybdenum.json has not been rebuilt yet (build_commodities.py reads raw/)")
        self.assertIn("IMF", price)
        self.assertNotIn("The only price on the page", price)


if __name__ == "__main__":
    unittest.main()
