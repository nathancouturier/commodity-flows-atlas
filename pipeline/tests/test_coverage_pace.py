"""The coverage block "pace" (pipeline/commodities/build_coverage.py): the weekly export inspections of the pages that have a file in
data/commodities/pace/. Every count is recounted from the files; none is typed here.

P1  the block is the last of BLOCKS, it belongs to the family softs, and its text says what makes a cell present
P2  a page has the block when its file has a marketing year with at least one week, and only then; the other pages of the family stay missing
P3  no typed reason covers the block (a missing block is never typed away), and none is stale
P4  a page of another family has no cell of this block, and a file for a page that does not exist is an error
P5  the committed matrix and the floor list the block for exactly the pages that have a file, and a second run changes nothing

Every file read is tracked, so the tests run on GitHub without the raw downloads.
Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_coverage_pace.py"
"""
import glob
import importlib.util
import json
import os
import shutil
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLOCK = "pace"

_BUILDER = None


def builder():
    global _BUILDER
    if _BUILDER is None:
        spec = importlib.util.spec_from_file_location("build_coverage", os.path.join(ROOT, "pipeline", "commodities", "build_coverage.py"))
        _BUILDER = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_BUILDER)
    return _BUILDER


def jread(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return json.load(fh)


def pages():
    return jread("data", "commodities", "index.json")


def pace_ids():
    """The pages whose file holds a marketing year with at least one week, recounted from the files."""
    out = set()
    for path in glob.glob(os.path.join(ROOT, "data", "commodities", "pace", "*.json")):
        with open(path, encoding="utf-8") as fh:
            f = json.load(fh)
        if any(len(y.get("w") or []) > 0 for y in f.get("my") or []):
            out.add(os.path.basename(path)[:-5])
    return out


def cells():
    return {p["id"]: p["cells"] for p in jread("data", "coverage.json")["pages"]}


class Rule(unittest.TestCase):
    def test_the_block_is_the_last_of_the_table_and_belongs_to_the_softs(self):
        b = builder().BLOCKS
        self.assertEqual(b[-1][0], BLOCK)
        self.assertEqual(b[-1][2], ["softs"])
        self.assertEqual(builder().BLOCK_IDS[-1], BLOCK)
        self.assertEqual(len(builder().BLOCK_IDS), len(set(builder().BLOCK_IDS)))
        self.assertIn("weekly", b[-1][3])
        self.assertIn("inspections", b[-1][3])
        doc = jread("data", "coverage.json")
        self.assertEqual([x["id"] for x in doc["blocks"]], builder().BLOCK_IDS, "the committed file lists the blocks of the table, in its order")
        self.assertEqual(doc["blocks"][-1]["families"], ["softs"])


class Presence(unittest.TestCase):
    """The rule on files that the test makes: a root of symbolic links to the repository's data, with its own folder of pace files."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="pace-cov-")
        self.addCleanup(shutil.rmtree, self.root, True)
        data = os.path.join(self.root, "data")
        os.makedirs(os.path.join(data, "commodities", "pace"))
        for name in os.listdir(os.path.join(ROOT, "data")):
            if name != "commodities":
                os.symlink(os.path.join(ROOT, "data", name), os.path.join(data, name))
        for name in os.listdir(os.path.join(ROOT, "data", "commodities")):
            if name != "pace":
                os.symlink(os.path.join(ROOT, "data", "commodities", name), os.path.join(data, "commodities", name))
        os.symlink(os.path.join(ROOT, "pipeline"), os.path.join(self.root, "pipeline"))
        shutil.copy(os.path.join(ROOT, "release.json"), self.root)
        self.softs = [p["id"] for p in pages() if p["family"] == "softs"]
        self.other = next(p["id"] for p in pages() if p["family"] != "softs")

    def put(self, page, years):
        with open(os.path.join(self.root, "data", "commodities", "pace", f"{page}.json"), "w", encoding="utf-8") as fh:
            json.dump({"id": page, "my": [{"y": y, "first": "2025-09-04", "w": w, "done": False} for y, w in years]}, fh)

    def presence(self):
        _, presence, unknown = builder().read_presence(self.root)
        return presence, unknown

    def test_a_year_with_one_week_makes_the_cell_present_and_nothing_else_does(self):
        a, b, c, d = self.softs[:4]
        self.put(a, [("2025/26", [0.5])])
        self.put(b, [("2024/25", []), ("2025/26", [])])
        self.put(c, [])
        presence, unknown = self.presence()
        self.assertEqual(unknown, set())
        self.assertTrue(presence[a][BLOCK], "one week of one year")
        self.assertFalse(presence[b][BLOCK], "years with no week")
        self.assertFalse(presence[c][BLOCK], "a file with no year")
        self.assertFalse(presence[d][BLOCK], "no file")
        self.assertEqual({p for p in self.softs if presence[p][BLOCK]}, {a})

    def test_a_zero_week_is_a_week(self):
        self.put(self.softs[0], [("2025/26", [0])])
        self.assertTrue(self.presence()[0][self.softs[0]][BLOCK])

    def test_the_cells_of_the_softs_without_a_file_are_missing_and_listed_for_the_work(self):
        a = self.softs[0]
        self.put(a, [("2025/26", [1.0, 2.0])])
        warnings = []
        doc = builder().build(self.root, warnings)
        by = {p["id"]: p["cells"] for p in doc["pages"]}
        self.assertEqual(by[a][BLOCK], "p")
        missing = [p for p in self.softs if p != a]
        for p in missing:
            self.assertEqual(by[p][BLOCK], "m", p)
            self.assertIn(BLOCK, doc["work"][p], p)
        self.assertNotIn(a, [p for p in doc["work"] if BLOCK in doc["work"][p]])
        self.assertEqual([w for w in warnings if "stale" in w], [], "no reason is stale")
        # the pages of the committed floor that the made root does not give a file lose the block, and the build says so
        lost = sorted(w.split()[1] for w in warnings if w.startswith("page ") and w.endswith(f"lost block {BLOCK}: it is in {builder().FLOOR_FILE}"))
        self.assertEqual(lost, sorted(pace_ids() - {a}))

    def test_a_page_of_another_family_has_no_cell_of_the_block(self):
        self.put(self.other, [("2025/26", [1.0, 2.0])])
        presence, _ = self.presence()
        self.assertNotIn(BLOCK, presence[self.other])
        doc = builder().build(self.root, [])
        self.assertNotIn(BLOCK, {p["id"]: p["cells"] for p in doc["pages"]}[self.other])

    def test_a_file_for_a_page_that_does_not_exist_is_an_error(self):
        self.put("no-such-page", [("2025/26", [1.0])])
        with self.assertRaises(builder().CoverageError):
            builder().build(self.root, [])


class Committed(unittest.TestCase):
    def test_the_matrix_has_the_block_on_the_pages_that_have_a_file_and_missing_on_the_other_pages_of_the_family(self):
        have = pace_ids()
        self.assertTrue(have, "the files of data/commodities/pace have at least one page")
        softs = {p["id"] for p in pages() if p["family"] == "softs"}
        self.assertLessEqual(have, softs)
        c = cells()
        for pid, row in c.items():
            if pid in softs:
                self.assertEqual(row[BLOCK], "p" if pid in have else "m", pid)
            else:
                self.assertNotIn(BLOCK, row, pid)
        self.assertEqual(sum(1 for pid in softs if c[pid][BLOCK] == "m"), len(softs) - len(have))

    def test_no_typed_reason_covers_the_block(self):
        table = jread("pipeline", "commodities", "coverage_reasons.json")
        self.assertEqual([e["id"] for e in table["entries"] if BLOCK in e["blocks"]], [], "a missing block is never typed away")
        warnings = []
        builder().build(ROOT, warnings)
        self.assertEqual([w for w in warnings if "stale" in w], [])

    def test_the_floor_lists_the_block_for_the_pages_that_have_a_file_and_for_no_other(self):
        floor = jread("pipeline", "commodities", "coverage_floor.json")["present"]
        self.assertEqual({pid for pid, blocks in floor.items() if BLOCK in blocks}, pace_ids())
        for pid, blocks in floor.items():
            self.assertEqual(blocks, [b for b in builder().BLOCK_IDS if b in blocks], f"{pid}: in the order of the table, no block twice")

    def test_a_second_run_changes_nothing(self):
        doc = builder().build(ROOT, [])
        with open(os.path.join(ROOT, "data", "coverage.json"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), builder().render(doc))
        floor = jread("pipeline", "commodities", "coverage_floor.json")["present"]
        self.assertEqual(builder().raised(floor, doc), floor, "the floor holds what the matrix shows")


if __name__ == "__main__":
    unittest.main()
