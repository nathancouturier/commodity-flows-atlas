"""Builds data/reference/metals.json: the figures a study group's press release gives for the world, as the blocks of the copper, zinc and
lead pages draw them (web/src/components/views/ReferenceBlocks.tsx).

    .venv/bin/python -I pipeline/commodities/build_reference.py

Reads pipeline/commodities/cited_totals.json through pipeline/commodities/cited.py (the one place where a cited figure is typed: each
value is parsed from the number the page prints, `find`, which stands in the sentence or the table row copied, `quote`) and the registry.
No network, no raw/: it runs on GitHub. When anything is wrong it prints the reason, writes nothing and exits 1, so the published file stays.
The same file gives the same bytes (no time of day), and a second run changes no file.

File: {"version": 1, "cited": {"<page>": {"title", "s", "released", "url", "maxAgeDays", "note"?,
        "rows": [{"id", "label", "v", "t", "u", "y", "s", "kind", "n"?}],
        "ratio"?: {"label", "of": ["<row id>", "<row id>"], "digits", "n"}}}}
  v     the value parsed from the entry's `find`;  t  the number as the page prints it ("12.40");  y  the entry's period;
  ratio the first row over the second, computed in the browser to `digits` significant digits (arithmetic of two published figures, no estimate).
A block is drawn only while its release is no older than `maxAgeDays` (web/src/lib/reference.ts); the file keeps the figures either way.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import cited  # noqa: E402

OUT = os.path.join(ROOT, "data", "reference", "metals.json")

# The words above a page's block: the heading of the fold.
TITLES = {
    "copper": "World refined copper, as ICSG reports it",
    "lead": "World lead supply, as ILZSG forecasts it",
    "zinc": "World zinc supply, as ILZSG forecasts it",
}
# What each publisher's release says about the figures, in its own words where quoted (the note under the rows), by registry id.
NOTES = {
    "icsg": "The release's data \"should be considered preliminary, as some figures are currently based on estimates and could change\"; "
            "usage is based on Chinese and EU apparent usage; the balance is refined production minus refined usage",
    "ilzsg": "Group forecasts; supply and usage are the Group's own definitions",
}
# What a row's figure is, where the release's table needs a word more (by entry id).
ROW_NOTES = {
    "copper-balance": "refined production minus refined usage; a positive figure is a surplus",
}
# One computed row per page: the first row over the second (by entry id).
RATIOS = {
    "lead": {"label": "Refined supply over mine supply", "of": ["lead-refined", "lead-mine"], "digits": 2, "n": "same forecast, ILZSG"},
}


class ReferenceError(ValueError):
    pass


def build(entries):
    """The document for the drawn entries (kind preliminary or forecast) of `entries`, which `cited.load` has validated."""
    pages = {}
    for e in entries:
        if e["kind"] in cited.DRAWN:
            pages.setdefault(e["page"], []).append(e)
    out = {}
    for page in sorted(pages):
        es = pages[page]
        if page not in TITLES:
            raise ReferenceError(f"{page}: no title for the block of this page (TITLES in build_reference.py)")
        for k in ("s", "released", "url", "maxAgeDays"):
            if len({e[k] for e in es}) != 1:
                raise ReferenceError(f"{page}: the entries of one block do not share their {k} ({', '.join(e['id'] for e in es)})")
        first = es[0]
        block = {"title": TITLES[page], "s": first["s"], "released": first["released"], "url": first["url"], "maxAgeDays": first["maxAgeDays"]}
        if first["s"] in NOTES:
            block["note"] = NOTES[first["s"]]
        rows = []
        for e in es:
            row = {"id": e["id"], "label": e["label"], "v": cited.value(e), "t": cited.fmt(e), "u": e["unit"], "y": e["period"], "s": e["s"], "kind": e["kind"]}
            if e["id"] in ROW_NOTES:
                row["n"] = ROW_NOTES[e["id"]]
            rows.append(row)
        block["rows"] = rows
        ratio = RATIOS.get(page)
        if ratio and all(i in {r["id"] for r in rows} for i in ratio["of"]):
            block["ratio"] = dict(ratio)
        out[page] = block
    return {"version": 1, "cited": out}


def render(doc):
    return json.dumps(doc, indent=1, ensure_ascii=False)


def write(doc, path=None):
    """Writes the file (default: data/reference/metals.json) when its bytes change; returns True when it did."""
    path = path or OUT
    text = render(doc)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return True


def main(argv=None):
    try:
        doc = build(cited.load())
    except (cited.CitedError, ReferenceError, OSError, ValueError) as e:
        print(f"build_reference: {e}; data/reference/metals.json is left as it is", file=sys.stderr)
        return 1
    changed = write(doc)
    pages = sorted(doc["cited"])
    print(f"data/reference/metals.json {'written' if changed else 'unchanged'}: {len(pages)} pages with a block ({', '.join(pages)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
