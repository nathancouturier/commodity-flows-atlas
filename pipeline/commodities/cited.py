"""The figures the atlas cites from a publisher's own text: the reader of `pipeline/commodities/cited_totals.json`.

Pure Python: no network, no `raw/`, so it runs on GitHub. The file is hand-kept and is the one place where a cited figure is typed.
An entry is

    {"id", "page", "kind", "s", "label", "find", "unit", "period", "released", "quote", "url", "read", "maxAgeDays"}

  kind        "preliminary" (a figure the publisher itself calls preliminary), "forecast" (a figure the publisher forecasts) or
              "headline" (a figure a builder cites in a sentence and no block draws); no other word is allowed
  s           the registry id of the publisher (data/sources.json)
  find        the number as the page prints it ("28,578", "13.88"); it stands in `quote` exactly once as a number, and the value is
              parsed from it: nothing types the value a second time
  quote       what was copied from the page: the sentence, or for a table row the title, the header lines and the row
  period      the text the page gives for the figure ("2025", "Jan-Sep 2026", "2026")
  released    the day the release itself carries (YYYY-MM-DD); read  the day the page was read; released <= read
  url         the page that carries the release (https)
  maxAgeDays  how long after `released` a drawn entry (preliminary or forecast) is shown; an integer

    load(path=None)           the validated entries; an invalid one raises CitedError naming its id
    value(entry)              the number `find` stands for (thousands commas removed)
    fmt(entry)                the number as the page prints it
    entries(page=None, kind=None, path=None)

A forecast says "forecast" and nothing else; the atlas converts, rounds and combines none of these figures.
"""
import datetime
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PATH = os.path.join(HERE, "cited_totals.json")
REGISTRY = os.path.join(ROOT, "data", "sources.json")

KINDS = ("preliminary", "forecast", "headline")
DRAWN = ("preliminary", "forecast")
FIELDS = ("id", "page", "kind", "s", "label", "find", "unit", "period", "released", "quote", "url", "read")
YEAR = re.compile(r"(?<!\d)((?:19|20)\d\d)(?!\d)")
NUMBER = re.compile(r"^[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")
DATE_IN_QUOTE = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+((?:19|20)\d\d)\b")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


class CitedError(ValueError):
    """An entry of the file that breaks a rule; the message starts with the entry's id."""


def _day(text):
    if not isinstance(text, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return None
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        return None


def occurrences(quote, find):
    """How many times `find` stands in `quote` as a number: not inside a longer number (a digit, or a digit and a comma or a point, before it;
    a digit, or a comma or a point and a digit, after it) and not as the end of a negative figure."""
    pat = r"(?<![\d\-])(?<!\d[.,])" + re.escape(find) + r"(?!\d)(?![.,]\d)"
    return len(re.findall(pat, quote))


def value(entry):
    """The number the entry's `find` stands for: an integer when the page prints none after the point, else a float."""
    text = entry["find"]
    if not NUMBER.match(text):
        raise CitedError(f"{entry.get('id')}: find {text!r} is not a number as a page prints it")
    text = text.replace(",", "")
    return float(text) if "." in text else int(text)


def fmt(entry):
    """The number as the page prints it."""
    return entry["find"]


def years(period):
    return [int(y) for y in YEAR.findall(period or "")]


def problems(entry, registry=None):
    """What is wrong with one entry, as a list of sentences (empty when it follows the rules). `registry`: the set of registry ids, or None to skip that check."""
    out = []
    if not isinstance(entry, dict):
        return ["is not an object"]
    for k in FIELDS:
        if not isinstance(entry.get(k), str) or not entry[k].strip():
            out.append(f"has no {k}")
    if out:
        return out
    if entry["kind"] not in KINDS:
        out.append(f"has the kind {entry['kind']!r}, expected one of {', '.join(KINDS)}")
    if registry is not None and entry["s"] not in registry:
        out.append(f"names the source {entry['s']!r}, which is not in data/sources.json")
    if not entry["url"].startswith("https://"):
        out.append("has a url that does not start with https://")
    released, read = _day(entry["released"]), _day(entry["read"])
    if released is None:
        out.append(f"has released {entry['released']!r}, which is not a day (YYYY-MM-DD)")
    if read is None:
        out.append(f"has read {entry['read']!r}, which is not a day (YYYY-MM-DD)")
    if released and read and released > read:
        out.append("was read before it was released")
    if NUMBER.match(entry["find"]):
        n = occurrences(entry["quote"], entry["find"])
        if n != 1:
            out.append(f"has find {entry['find']!r} {n} times as a number in its quote, expected once")
    else:
        out.append(f"has find {entry['find']!r}, which is not a number as a page prints it")
    ys = years(entry["period"])
    if not ys:
        out.append(f"has the period {entry['period']!r}, which names no year")
    elif released:
        if entry["kind"] == "forecast" and max(ys) < released.year:
            out.append(f"is a forecast of {entry['period']!r}, a period before its release")
        if entry["kind"] != "forecast" and max(ys) > released.year:
            out.append(f"is a {entry['kind']} figure of {entry['period']!r}, a period after its release")
    m = DATE_IN_QUOTE.search(entry["quote"])
    if m and released and (int(m.group(3)), MONTHS.index(m.group(2)) + 1, int(m.group(1))) != (released.year, released.month, released.day):
        out.append(f"has released {entry['released']} but its quote says {m.group(0)}")
    age = entry.get("maxAgeDays")
    if entry["kind"] in DRAWN:
        if isinstance(age, bool) or not isinstance(age, int) or age < 1:
            out.append("is drawn and has no maxAgeDays (a whole number of days)")
    elif "maxAgeDays" in entry and (isinstance(age, bool) or not isinstance(age, int) or age < 1):
        out.append("has a maxAgeDays that is not a whole number of days")
    return out


def registry_ids(path=None):
    with open(path or REGISTRY, encoding="utf-8") as f:
        return {s["id"] for s in json.load(f)}


def load(path=None, registry=None):
    """The entries of the file, validated. `registry`: the set of registry ids (default: those of data/sources.json)."""
    with open(path or PATH, encoding="utf-8") as f:
        doc = json.load(f)
    if not isinstance(doc, dict) or doc.get("version") != 1 or not isinstance(doc.get("entries"), list):
        raise CitedError("the file is not {\"version\": 1, \"entries\": [...]}")
    ids = registry if registry is not None else registry_ids()
    seen = set()
    for e in doc["entries"]:
        who = e.get("id", "?") if isinstance(e, dict) else "?"
        bad = problems(e, ids)
        if bad:
            raise CitedError(f"{who}: {bad[0]}")
        if e["id"] in seen:
            raise CitedError(f"{who}: the id is used twice")
        seen.add(e["id"])
    return doc["entries"]


def entries(page=None, kind=None, path=None):
    """The validated entries, those of `page` and of `kind` when given."""
    return [e for e in load(path) if (page is None or e["page"] == page) and (kind is None or e["kind"] == kind)]
