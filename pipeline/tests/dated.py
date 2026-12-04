"""Dated statements in the documents.

A document of the atlas types no month, year or count of its own: the figures are read from the files. The one exception is a statement that says on which day a
page was read, a decision was taken or a list was saved ("on 3 December 2026 ..."): what a publisher has or has not released is told with its date or not at all.
"""
import re

MONTH_NAMES = r"January|February|March|April|May|June|July|August|September|October|November|December"
FULL_DATE = re.compile(rf"\b\d{{1,2}} (?:{MONTH_NAMES}) \d{{4}}\b")


def undated(text):
    """The sentences of ``text`` that carry no full date, joined: what a test of "no month or year typed" looks at.

    Only the checks of a month name and of a year may use it. A count, an ISO month and a ratio are looked for in the whole text, dated sentence or not."""
    return " ".join(p for p in re.split(r"(?<=[.])\s+(?=[A-Z\"(*])", text) if not FULL_DATE.search(p))


MEASUREMENT = re.compile(rf"^One measurement, made once on \d{{1,2}} (?:{MONTH_NAMES}) \d{{4}} on one file\b")


def without_measurements(text):
    """``text`` without its sentences that report a measurement: one that begins "One measurement, made once on <day month year> on one file", which names
    the file it was made on and the day, as a figure of the documents does when it is not read from a tracked file. Only the check of a ratio or a share
    may use it, and the sentences of a document that say the figure is a measurement (a test holds them against the file) are the only ones it drops."""
    return " ".join(p for p in re.split(r"(?<=[.])\s+(?=[A-Z\"(*])", text) if not MEASUREMENT.search(p))


def without_factor_years(text):
    """``text`` without the words "over <first> to <last>" with the two years of ``pipeline/cache/eia_barrels_per_tonne.json``, the way the lead of the volume
    units of METHODOLOGY.md says over which years the crude oil factor was taken (a test of that lead holds the years against the file). Only the check of a
    year may use it."""
    import json
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache", "eia_barrels_per_tonne.json")
    with open(path, encoding="utf-8") as fh:
        first, last = json.load(fh)["years"]
    return text.replace(f"over {first} to {last}", "")
