"""
The official notices of the passage pages: dated sentences of the atlas about a page of an authority, each with the page's address and the date the page
carries (or the month it was read). The notices are kept by hand in pipeline/freight/passage_notices.json; this step checks that file and writes
data/freight/passage-notices.json, which a passage page fetches when it opens.

    .venv/bin/python -I pipeline/freight/build_passage_notices.py

build_freight.py calls build() after it has written the chokepoint catalogue. The step reads tracked files only (no raw/), writes no date and no counter, and
is deterministic: the data file has the content of the hand-kept file and is written the way the other files of data/freight are (json.dump, indent 0).

The hand-kept file (METHODOLOGY section 24, docs/UPDATING.md "Official notices of the passage pages (by hand)"):
  {"<passage id>": [ {"kind": "statistics" | "operations" | "listing" | "season" | "link",
                       "text": "<the atlas's sentence>",
                       "page": {"s": "<registry id>", "url": "<the page's own address>", "label": "<short name>",
                                "published" | "updated" | "read" | "y": "<date, month or year>"}} ]}
newest first by the date of the page (a `read` month stands for the first day of that month, a year for its first day), at most six per passage.

The build stops, naming the record, when: a key is not a passage of the catalogue; a record has an unknown kind or a key that is not kind, text or page; a
page's source id is not in the registry, or its address has a host that is neither the registry entry's own nor named in its licence text; a page has not
exactly one date, or the date is not a real day (or month, or year), or is after today; a passage has more than six records; the list is not newest first; a
text holds one of the words that make a notice read as a state of the world (current, currently, now, latest, until further notice); a text of kind `link`
has a digit in it (a link states what a page holds and prints no value of it).
"""
import datetime
import glob
import json
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(HERE, "passage_notices.json")
DST = os.path.join(ROOT, "data", "freight", "passage-notices.json")
CATALOGUE = os.path.join(ROOT, "data", "freight", "chokepoints.json")
REGISTRY = os.path.join(ROOT, "data", "sources.json")

KINDS = ("statistics", "operations", "listing", "season", "link")
RECORD_KEYS = {"kind", "text", "page"}
DATES = ("y", "published", "updated", "read")
MAX_PER_PASSAGE = 6
# a notice says what a page said on the day it carries: none of these makes it read as the state of the world today
FORBIDDEN = ("current", "currently", "now", "latest", "until further notice")
FORBIDDEN_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in FORBIDDEN) + r")\b", re.IGNORECASE)
URL = re.compile(r"https?://[^\s\"'<>)\]]+")


class NoticeError(Exception):
    """A record of the hand-kept file that the build refuses; the message names the record."""


def today():
    """The day the build runs (a function so that a test can set the clock)."""
    return datetime.date.today()


def hosts(text):
    return {urlparse(u).hostname for u in URL.findall(text or "") if urlparse(u).hostname}


def page_key(page):
    """The date of a page as a sortable string: a day, a month read (its first day) or a year (its first day)."""
    if page.get("published"):
        return page["published"]
    if page.get("updated"):
        return page["updated"]
    if page.get("read"):
        return f"{page['read']}-01"
    return f"{page['y']:04d}-01-01"


def check_page(where, page, registry, now):
    if not isinstance(page, dict):
        raise NoticeError(f"{where}: page is not an object")
    entry = registry.get(page.get("s"))
    if entry is None:
        raise NoticeError(f"{where}: source id {page.get('s')!r} is not in the registry")
    url = page.get("url")
    if not isinstance(url, str) or not re.fullmatch(r"https://\S+", url):
        raise NoticeError(f"{where}: address {url!r} is not an address starting https://")
    host = urlparse(url).hostname
    if host not in hosts(entry.get("url")) | hosts(entry.get("licence")):
        raise NoticeError(f"{where}: the host {host!r} of {url} is neither in the address nor in the licence text of registry entry {page['s']}")
    if not isinstance(page.get("label"), str) or not page["label"].strip():
        raise NoticeError(f"{where}: page has no label")
    given = [k for k in DATES if page.get(k) is not None]
    if len(given) != 1:
        raise NoticeError(f"{where}: page has {', '.join(given) if given else 'no date'}: it needs exactly one of {', '.join(DATES)}")
    extra = set(page) - {"s", "url", "label", *DATES}
    if extra:
        raise NoticeError(f"{where}: page has the unknown key(s) {', '.join(sorted(extra))}")
    k, v = given[0], page[given[0]]
    if k == "y":
        if not (isinstance(v, int) and not isinstance(v, bool) and 1000 <= v <= 9999):
            raise NoticeError(f"{where}: y {v!r} is not a year")
        if v > now.year:
            raise NoticeError(f"{where}: y {v} is after today ({now.isoformat()})")
    elif k == "read":
        if not (isinstance(v, str) and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", v)):
            raise NoticeError(f"{where}: read {v!r} is not a month (YYYY-MM)")
        if v > now.isoformat()[:7]:
            raise NoticeError(f"{where}: read {v} is after today ({now.isoformat()})")
    else:
        try:
            day = datetime.date.fromisoformat(v) if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else None
        except ValueError:
            day = None
        if day is None:
            raise NoticeError(f"{where}: {k} {v!r} is not a real day (YYYY-MM-DD)")
        if day > now:
            raise NoticeError(f"{where}: {k} {v} is after today ({now.isoformat()})")


def check(doc, catalogue_ids, registry, now=None):
    """Raise NoticeError for the first record the build refuses; return nothing."""
    now = now or today()
    if not isinstance(doc, dict):
        raise NoticeError("the file is not an object keyed by passage id")
    for pid, records in doc.items():
        if pid not in catalogue_ids:
            raise NoticeError(f"{pid}: not a passage of the catalogue")
        if not isinstance(records, list) or not records:
            raise NoticeError(f"{pid}: not a non-empty list of records")
        if len(records) > MAX_PER_PASSAGE:
            raise NoticeError(f"{pid}: {len(records)} records, at most {MAX_PER_PASSAGE}")
        last = None
        for i, rec in enumerate(records):
            where = f"{pid}[{i}]"
            if not isinstance(rec, dict):
                raise NoticeError(f"{where}: not an object")
            if set(rec) != RECORD_KEYS:
                raise NoticeError(f"{where}: keys are {sorted(rec)}, not kind, page and text")
            if rec["kind"] not in KINDS:
                raise NoticeError(f"{where}: unknown kind {rec['kind']!r} (one of {', '.join(KINDS)})")
            where = f"{pid}[{i}] ({rec['kind']})"
            text = rec["text"]
            if not isinstance(text, str) or not text.strip():
                raise NoticeError(f"{where}: no text")
            bad = FORBIDDEN_RE.search(text)
            if bad:
                raise NoticeError(f"{where}: the text holds the word {bad.group(1)!r}: a notice is what a page said on its date, not a state of the world")
            if rec["kind"] == "link" and re.search(r"\d", text):
                raise NoticeError(f"{where}: a link states what a page holds and holds no figure, the text has a digit")
            check_page(where, rec["page"], registry, now)
            key = page_key(rec["page"])
            if last is not None and key > last:
                raise NoticeError(f"{where}: dated {key}, after the record before it ({last}): the list is newest first")
            last = key


def load_registry(path=REGISTRY):
    """The registry by id: data/sources.json, and the entries of pipeline/freight/sources_*.json whose id it lacks (as build_freight.py merges them)."""
    if isinstance(path, (list, tuple)):
        return {s["id"]: s for s in path}
    with open(path, encoding="utf-8") as fh:
        by_id = {s["id"]: s for s in json.load(fh)}
    if os.path.abspath(path) == REGISTRY:
        for f in sorted(glob.glob(os.path.join(HERE, "sources_*.json"))):
            with open(f, encoding="utf-8") as fh:
                for s in json.load(fh):
                    by_id.setdefault(s["id"], s)
    return by_id


def build(src=SRC, dst=DST, catalogue=CATALOGUE, registry=REGISTRY):
    """Check the hand-kept file and write the data file; returns the document. `catalogue` and `registry` are paths (or, for a test, a list of passages
    and a list of entries)."""
    with open(src, encoding="utf-8") as fh:
        doc = json.load(fh)
    if isinstance(catalogue, (list, tuple)):
        passages = catalogue
    else:
        with open(catalogue, encoding="utf-8") as fh:
            passages = json.load(fh)
    ids = {p["id"] if isinstance(p, dict) else p for p in passages}
    check(doc, ids, load_registry(registry))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=0)
    return doc


def main():
    doc = build()
    n = sum(len(v) for v in doc.values())
    print(f"passage notices: {n} records for {len(doc)} passages ({', '.join(doc)}) written to {os.path.relpath(DST, ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except NoticeError as e:
        sys.exit(f"passage notices: {e}")
