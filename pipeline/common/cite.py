"""
The citation that a publisher's terms ask for, built for a registry entry from facts the repository already records.

    from common import cite
    cite.build(entry, cite.recorded(updates))      # a text, or None when a fact the format needs is recorded nowhere

The registry (data/sources.json) may carry, beside the licence text, a `cite` field: the citation in the form the terms of the source ask for. The static pages print it in
the closing line in place of the publisher's name and the licence, the About window prints it under the entry, and DATA_SOURCES.md lists it. It is written by
`update_sources()` of pipeline/commodities/build_commodities.py, which reads it from here, so that no date is typed: every date comes from a file the jobs write.

What each format needs, and where the repository records it:

* the FAO (`faostat`, `faostat-rfb`). Its Statistical Database Terms of Use, section 3, "Attribution": "The citation must follow the following format: FAO. [YYYY (year of last update)].
  [Name of database: Name of dataset OR Name of database]. [Accessed on [DD Month YYYY]]. [URL] Licence: CC-BY-4.0." The names and the address are the registry entry's own `name` and `url`;
  the day accessed is the day the job downloaded the bulk files (`last_success` of "faostat-wna" in data/_status/updates.json, which the weekly, monthly and yearly jobs rewrite); **the year of last
  update is recorded nowhere** (no cache, status file or header holds the FAO's own date: the data years are the years of the figures, not of the update), so the entry has no `cite`.
  A job that records it as `state.fao_updated` (a year) in the "faostat-wna" entry of updates.json gives the two entries their `cite` at the next run of the registry's writer: nothing else changes.
* CEPII (`baci`). The Etalab licence asks for the source and the date of its last update. The version is recorded (`state.version` of "baci" in updates.json: "V202601") and the day the job read
  or downloaded it; **the date of CEPII's last update is recorded nowhere**, so the entry has no `cite`.
* the EIA (`eia-chokepoints`, `eia-intl`, `eia-coal`). The EIA's "Copyrights and Reuse" page: "you should use an acknowledgment, which includes the publication date, such as: "Source: U.S. Energy
  Information Administration (Oct 2008)."" The date is the one the registry already carries for the page (`pageUpdated`, the date the EIA's page gives for itself) or the day the file was read
  (`last_success` of "eia-intl"; `file_date` of the bulk file in the metallurgical coal meta file). Every other EIA entry has no date recorded and no `cite`.
"""
import re
from datetime import date, datetime

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# the status entries each format reads: the job that downloads the files of the source
FAO_JOB = "faostat-wna"
BACI_JOB = "baci"
EIA_JOBS = {"eia-intl": "eia-intl"}

# the sources whose terms ask for a citation, and the form of it
FAO_IDS = ("faostat", "faostat-rfb")
EIA_IDS = ("eia-chokepoints", "eia-intl", "eia-coal")


def day(stamp):
    """The date of a status time ("2026-11-22T12:04:55Z") or of an ISO day ("2026-03-03"), or None for anything else."""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:$|T)", stamp) if isinstance(stamp, str) else None
    if not m:
        return None
    try:
        return date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return None


def recorded(updates, meta_days=None):
    """The facts the repository records, from the `sources` of data/_status/updates.json (and, for the EIA's bulk file of coal, the day its meta file gives): the day a job last
    downloaded or read each source. What is not there is not in the result."""
    facts = {}
    for job in (FAO_JOB, BACI_JOB, *EIA_JOBS.values()):
        entry = (updates or {}).get(job) or {}
        d = day(entry.get("last_success"))
        if d:
            state = entry.get("state") or {}
            facts[job] = {"day": d, "version": state.get("version"), "updated_year": state.get("fao_updated")}
    facts.update({f"file:{k}": {"day": v} for k, v in (meta_days or {}).items() if v})
    return facts


def fao(entry, accessed, updated_year):
    """The FAO's own format, word for word. None unless both facts it needs are given (the year of last update is recorded nowhere today)."""
    m = re.match(r"^(FAOSTAT) (.+?) \([A-Z]+\)$", entry.get("name", ""))
    if not (m and entry.get("url") and accessed and isinstance(updated_year, int) and not isinstance(updated_year, bool) and 1000 <= updated_year <= 9999):
        return None
    return f"FAO. {updated_year}. {m[1]}: {m[2]}. Accessed on {accessed.day:02d} {MONTHS[accessed.month - 1]} {accessed.year}. {entry['url']} Licence: CC-BY-4.0."


def eia(published):
    """The EIA's acknowledgment: "Source: U.S. Energy Information Administration (Oct 2008)." The month is written as the EIA's own example writes it."""
    if not published:
        return None
    return f"Source: U.S. Energy Information Administration ({MONTHS[published.month - 1][:3]} {published.year})"


def build(entry, facts):
    """The `cite` of a registry entry, or None when a fact its format needs is recorded nowhere. `facts` is `recorded(...)`."""
    sid = entry.get("id")
    if sid in FAO_IDS:
        # the year of the FAO's last update: no job records it today (see the top of this file), so nothing is built until one does
        f = facts.get(FAO_JOB) or {}
        return fao(entry, f.get("day"), f.get("updated_year"))
    if sid == "eia-chokepoints":
        return eia(day(entry.get("pageUpdated")))
    if sid == "eia-intl":
        return eia((facts.get(EIA_JOBS["eia-intl"]) or {}).get("day"))
    if sid == "eia-coal":
        return eia((facts.get("file:eia-coal") or {}).get("day"))
    return None


# one plain sentence each, written to the licence text of an entry that has no `cite`: what the terms ask for and why the pages do not print it yet
NOT_PRINTED = {
    "faostat": "The citation format the terms ask for is not yet printed on the pages, which name the publisher and the data year: the year of the FAO's last update is recorded nowhere in the repository.",
    "baci": "The citation format the licence asks for (the source and the date of its last update) is not yet printed on the pages, which name the publisher and the data year: "
            "the date of CEPII's last update is recorded nowhere in the repository.",
}
NOT_PRINTED["faostat-rfb"] = NOT_PRINTED["faostat"]


def with_note(entry, licence, cite):
    """The licence text of an entry with, when it has no `cite` although its terms ask for one, the sentence that says so."""
    note = NOT_PRINTED.get(entry.get("id"))
    return licence if cite or not note else f"{licence} {note}"
