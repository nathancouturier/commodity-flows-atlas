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
