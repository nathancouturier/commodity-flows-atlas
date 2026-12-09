"""
Australia's exports of metallurgical coal and of thermal coal by market, from the Australian Government's Resources and Energy Quarterly
(both coal pages, METHODOLOGY.md section 10: "Coal by type, by port and by rank").

    python -I pipeline/trade/aus_req_coal.py   # read the workbook in raw/australia/disr-req and write pipeline/cache/aus_req_coal.json
    import aus_req_coal; aus_req_coal.load()   # the cache only

The workbook is the one the LNG page reads (aus_req_lng.py): sheet "41" (principal markets for Australia's commodity exports, by volume,
calendar years), the blocks "Metallurgical coal" and "Thermal coal", each a total and five fixed principal markets, in Mt. The attribution line,
the address and the edition are those of aus_req_lng.py, typed once there. The licence is the registry entry `disr-req`'s (data/sources.json).
The cache holds the latest calendar year of the sheet only, and the table's own source line, copied from the workbook: the years of the table
before 2022 come from a third party and the page prints the line.

The workbook is downloaded by hand: no scheduled job fetches it. Without it this script exits 0 and leaves the cache as it is.

The script stops, with one message each, when: the About sheet no longer holds the attribution line; the header row has a column that is not a
calendar year (a financial year such as "2023-24"); a block is missing; the label of a coal total carries a footnote letter (a letter marks an
estimate, and the page would have to say so); a row of a block is not in Mt; a block has not exactly five markets, or one the script does not
know; a figure is not a number; a total is smaller than the sum of its five markets.
"""
import json
import os
import re
import sys

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aus_req_lng as LNG  # noqa: E402  (the attribution line, the address and the edition of the workbook, typed once)

ROOT = LNG.ROOT
CACHE_FILE = os.path.join(ROOT, "pipeline", "cache", "aus_req_coal.json")
RAW = LNG.RAW
REGISTRY = os.path.join(ROOT, "data", "sources.json")
ISO = LNG.ISO
BLOCKS = {"met": "Metallurgical coal", "thermal": "Thermal coal"}
UNIT_COLUMN = 6  # the header row is the row whose column 6 is "Unit"; the label is in column 5, the years from column 7


def licence():
    """The Department's licence as the registry entry `disr-req` gives it, cut to its short name."""
    with open(REGISTRY, encoding="utf-8") as f:
        entry = next(s for s in json.load(f) if s["id"] == "disr-req")
    assert entry["licence"].startswith("CC BY 4.0 "), "the registry entry disr-req no longer opens with its licence name (CC BY 4.0)"
    return "CC BY 4.0"


def _block(rows, head, label, col):
    """(total, {iso: value}) of the block `label`, in the column `col`."""
    found = []
    for i, r in enumerate(rows):
        if i > head and len(r) > UNIT_COLUMN and isinstance(r[5], str):
            m = re.fullmatch(rf"{label}(\s+[a-z])?", r[5].strip())
            if m:
                assert not m.group(1), f"the label of the total of {label} carries a footnote letter ({r[5].strip()!r}): a letter marks an estimate, which the page would have to say"
                found.append(i)
    assert len(found) == 1, f"the block {label!r} is not in sheet 41 exactly once (found {len(found)})"
    i0 = found[0]
    assert str(rows[i0][UNIT_COLUMN]).strip() == "Mt", f"the total of {label} is not in Mt"
    total, markets = rows[i0][col], {}
    for r in rows[i0 + 1:]:
        if r[5] is None and r[UNIT_COLUMN] is None:
            break
        name = re.sub(r"\s+[a-z]$", "", str(r[5]).strip())
        assert name in ISO, f"{label}: a market the script does not know ({name!r})"
        assert str(r[UNIT_COLUMN]).strip() == "Mt", f"{label}: the row {name!r} is not in Mt"
        markets[ISO[name]] = r[col]
    assert len(markets) == 5, f"{label}: {len(markets)} markets, not five"
    for k, v in [("total", total)] + list(markets.items()):
        assert isinstance(v, (int, float)) and not isinstance(v, bool), f"{label}: the figure of {k} is not a number ({v!r})"
    assert float(total) + 1e-6 >= sum(float(v) for v in markets.values()), f"{label}: the total is smaller than the sum of its five markets"
    return {"total": round(float(total), 4), "markets": {k: round(float(v), 4) for k, v in markets.items()}}


def build(path=RAW, year=None):
    """The cache dict of the latest calendar year of the sheet (or of `year`)."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    about = [c for r in wb["About"].iter_rows(values_only=True) for c in r if isinstance(c, str)]
    assert LNG.ATTRIBUTION in [a.strip() for a in about], "the About sheet no longer gives the attribution line the atlas prints"
    rows = [tuple(r) + (None,) * (UNIT_COLUMN + 2 - len(r)) for r in wb["41"].iter_rows(values_only=True)]
    head = next(i for i, r in enumerate(rows) if len(r) > UNIT_COLUMN and r[UNIT_COLUMN] == "Unit")
    cells = {i: v for i, v in enumerate(rows[head]) if i > UNIT_COLUMN and v is not None}
    bad = [v for v in cells.values() if isinstance(v, bool) or not isinstance(v, int)]
    assert not bad, f"the header of sheet 41 has a column that is not a calendar year ({bad[0]!r}): a financial year is not read"
    col = next(i for i, y in cells.items() if y == (year or max(cells.values())))
    out = {k: _block(rows, head, label, col) for k, label in BLOCKS.items()}
    texts = [c for r in rows[::-1] for c in r if isinstance(c, str)]
    source = next((c for c in texts if c.startswith("Source:")), None)
    assert source, "sheet 41 has no line that starts with 'Source:'"
    return {"source": "Department of Industry, Science and Resources, Resources and Energy Quarterly", "edition": LNG.EDITION, "url": LNG.URL,
            "attribution": LNG.ATTRIBUTION, "licence": licence(), "unit": "Mt", "y": cells[col], "table_source": source.strip(), **out}


def write(doc, path=CACHE_FILE):
    """Write the cache, only when a value changed. True if written."""
    text = json.dumps(doc, indent=1, sort_keys=True) + "\n"
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return False
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return True


_DOC = {}


def load():
    if not _DOC:
        with open(CACHE_FILE, encoding="utf-8") as f:
            _DOC.update(json.load(f))
    return _DOC


def main(path=RAW, cache=CACHE_FILE):
    if not os.path.exists(path):
        print(f"aus_req_coal: {os.path.relpath(path, ROOT)} is not here; the cache stays as it is")
        return 0
    doc = build(path)
    changed = write(doc, cache)
    print(f"aus_req_coal: {os.path.relpath(cache, ROOT)} {'written' if changed else 'unchanged'}: {doc['y']}, metallurgical {doc['met']['total']} Mt, thermal {doc['thermal']['total']} Mt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
