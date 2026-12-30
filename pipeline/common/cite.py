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
  the day accessed is the day the job downloaded the bulk files (`last_success` of "faostat" in data/_status/updates.json, which the weekly, monthly and yearly jobs rewrite); the year of last
  update is the year of the `Last-Modified` header of the bulk file. Two records of it: the fetcher writes the header of each file it downloads as `state.fao_updated` (`{"faostat": "2025-12-31", ...}`,
  ISO days) in the "faostat" entry, replacing the earlier ones (a download whose answer has no readable header records none); and pipeline/cache/source_editions.json holds the header of the files the
  atlas held when it was read, which counts only for a download made on or after the header's date and not later than the day it was read (a newer download may be a newer edition: until the fetcher has
  recorded its own header there is no citation).
* CEPII (`baci`). The Etalab licence asks for the source and the date of its last update. The version is recorded (`state.version` of "baci" in updates.json: "V202601") and the date of last update that
  CEPII's page gives for that version is in pipeline/cache/source_editions.json: the citation is built only while the recorded version is the one that fact describes.
* the EIA (`eia-chokepoints`, `eia-coal`). The EIA's "Copyrights and Reuse" page: "you should use an acknowledgment, which includes the publication date, such as: "Source: U.S. Energy
  Information Administration (Oct 2008)."" The date is one the EIA itself gives: the one the registry already carries for the page (`pageUpdated`, the date the EIA's page gives for itself) or the
  `Last-Modified` date of the bulk file of coal (`file_date` in the metallurgical coal meta file). Never the day the atlas read a file. `eia-intl` has none: the repository records of that file only
  the day it was read and the newest `last_updated` of its series (`data_to` of its status entry, the end of the coverage), not a date the EIA gives for the file. No other EIA entry has a citation: `eia-intl` and the three other entries whose text gives no date of the EIA's carry the
  sentence of `NOT_PRINTED`, and the entries that give such a date in their own text (an article, a brief or a report with its date) say it there.
* the World Nuclear Association (`wna`). Its Data Hub, "How to cite": "World Nuclear Association ([year]). [Chart title]. Nuclear Energy Data Hub. Data: [data sources]. [Chart address]
  (accessed [date])." and "Where World Nuclear Association is the only source, the citation has no “Data” part." Everything comes from pipeline/cache/wna_uranium.json, which the job writes at each reading: the chart's title, address, data sources and the date of its data (whose year is
  the citation's, as in the citation that the publisher's own page writes) and the day it was read. No citation for a reading that did not come from the chart.
"""
import json
import re
from datetime import date, timezone
from email.utils import parsedate_to_datetime

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# the status entries each format reads: the job that downloads the files of the source
FAO_JOB = "faostat"
BACI_JOB = "baci"

# the line the fetcher of the FAO's files prints for the job that ran it, followed by a JSON object {registry id: ISO day of the file's Last-Modified header}
RECORD_MARK = "fao-last-modified:"

# the sources whose terms ask for a citation, and the form of it
FAO_IDS = ("faostat", "faostat-rfb")
EIA_IDS = ("eia-chokepoints", "eia-coal")
BACI_ID = "baci"
WNA_ID = "wna"


def day(stamp):
    """The date of a status time ("2026-11-22T12:04:55Z") or of an ISO day ("2026-03-03"), or None for anything else."""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:$|T)", stamp) if isinstance(stamp, str) else None
    if not m:
        return None
    try:
        return date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return None


def http_day(value):
    """The day (UTC) of an HTTP date header ("Wed, 31 Dec 2025 11:33:28 GMT"), or None when it is absent or unreadable."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        when = parsedate_to_datetime(value.strip())
    except (TypeError, ValueError, IndexError, OverflowError):
        return None
    if when is None:
        return None
    return when.astimezone(timezone.utc).date() if when.tzinfo else when.date()


def parse_record(stdout):
    """What the fetcher of the FAO's files printed for the job: `{registry id: ISO day}` from its last `RECORD_MARK` line, keeping only the days that are days. {} for anything else."""
    line = next((l for l in reversed((stdout or "").splitlines()) if l.startswith(RECORD_MARK)), None)
    try:
        doc = json.loads(line[len(RECORD_MARK):]) if line else {}
    except ValueError:
        return {}
    return {k: v for k, v in doc.items() if k in FAO_IDS and day(v) and len(v) == 10} if isinstance(doc, dict) else {}


def load_editions(path):
    """The tracked file of facts read from publishers' pages and headers (pipeline/cache/source_editions.json), or {} when it cannot be read."""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}


def _edition(e):
    """One entry of that file as a fact: its edition and the two days (the publisher's date, the day it was read), or None when one is missing."""
    if not isinstance(e, dict) or not isinstance(e.get("edition"), str) or not e["edition"]:
        return None
    updated, read = day(e.get("updated")), day(e.get("read"))
    return {"edition": e["edition"], "updated": updated, "read": read} if updated and read else None


def recorded(updates, meta_days=None, editions=None, wna=None):
    """The facts the repository records, from the `sources` of data/_status/updates.json (and, for the EIA's bulk file of coal, the day its meta file gives, and for the editions the
    tracked file of what the publishers' pages and headers said, and for the World Nuclear Association its cache): the day a job last downloaded or read each source. What is not there is
    not in the result."""
    facts = {}
    for job in (FAO_JOB, BACI_JOB):
        entry = (updates or {}).get(job) or {}
        d = day(entry.get("last_success"))
        if d:
            state = entry.get("state") or {}
            got = state.get("fao_updated")
            facts[job] = {"day": d, "version": state.get("version"),
                          "updated": {k: day(v) for k, v in got.items() if k in FAO_IDS and day(v)} if isinstance(got, dict) else {}}
    facts.update({f"file:{k}": {"day": v} for k, v in (meta_days or {}).items() if v})
    facts["editions"] = {k: e for k, e in ((k, _edition(v)) for k, v in (editions or {}).items()) if e}
    facts[WNA_ID] = wna or {}
    return facts


def fao_updated(entry, facts):
    """The date of last update of the FAO's bulk file of this entry, for the edition the atlas holds, or None. The header the fetcher recorded with the download is the first record. The
    header read on the files (source_editions.json) counts only for a download made on or after that date (the edition it describes was then the file's) and not later than the day it was
    read (a later download may be a newer edition), and only for the file the registry entry names."""
    f = facts.get(FAO_JOB) or {}
    got = (f.get("updated") or {}).get(entry.get("id"))
    if got:
        return got if f.get("day") and got <= f["day"] else None
    ed = (facts.get("editions") or {}).get(entry.get("id"))
    if ed and f.get("day") and ed["edition"] in entry.get("access", "") and ed["updated"] <= f["day"] <= ed["read"]:
        return ed["updated"]
    return None


def fao(entry, accessed, updated):
    """The FAO's own format, word for word, from the day accessed and the date of last update (dates). None unless both are given and the file was not modified after it was downloaded."""
    m = re.match(r"^(FAOSTAT) (.+?) \([A-Z]+\)$", entry.get("name", ""))
    if not (m and entry.get("url") and accessed and updated and updated <= accessed):
        return None
    return f"FAO. {updated.year}. {m[1]}: {m[2]}. Accessed on {accessed.day:02d} {MONTHS[accessed.month - 1]} {accessed.year}. {entry['url']} Licence: CC-BY-4.0."


def baci(entry, facts):
    """CEPII's citation: "CEPII, BACI, version 202601, last update 30 January 2026 (Etalab Open Licence 2.0)": the producer, the dataset, the version, the date of last update that the
    page of CEPII gives for that version and the licence's short name as the registry gives it. None unless the version the repository records is the version that date describes."""
    ed = (facts.get("editions") or {}).get(BACI_ID)
    version = (facts.get(BACI_JOB) or {}).get("version")
    v = re.fullmatch(r"V?(\d{6})", version) if isinstance(version, str) else None
    n = re.match(r"^(CEPII) (BACI)\b", entry.get("name", ""))
    lic = re.match(r"Etalab Open Licen[cs]e \d(?:\.\d)?", entry.get("licence", ""))
    if not (ed and v and n and lic and version == ed["edition"]):
        return None
    d = ed["updated"]
    return f"{n[1]}, {n[2]}, version {v[1]}, last update {d.day} {MONTHS[d.month - 1]} {d.year} ({lic[0]})"


def eia(published):
    """The EIA's acknowledgment: "Source: U.S. Energy Information Administration (Oct 2008)." The month is written as the EIA's own example writes it."""
    if not published:
        return None
    return f"Source: U.S. Energy Information Administration ({MONTHS[published.month - 1][:3]} {published.year})"


def world_nuclear(cache):
    """The World Nuclear Association's own format for a chart of its Data Hub, from the cache of a reading of that chart. None when a part of it is missing."""
    chart = cache.get("chart") or {}
    dated, read = day(chart.get("date")), day(cache.get("read"))
    if not (dated and read and all(chart.get(k) for k in ("title", "data", "url"))):
        return None
    data = "" if chart["data"] == "World Nuclear Association" else f"Data: {chart['data']}. "
    return (f"World Nuclear Association ({dated.year}). {chart['title']}. Nuclear Energy Data Hub. {data}{chart['url']} "
            f"(accessed {read.day} {MONTHS[read.month - 1]} {read.year}).")


def build(entry, facts):
    """The `cite` of a registry entry, or None when a fact its format needs is recorded nowhere. `facts` is `recorded(...)`."""
    sid = entry.get("id")
    if sid in FAO_IDS:
        return fao(entry, (facts.get(FAO_JOB) or {}).get("day"), fao_updated(entry, facts))
    if sid == BACI_ID:
        return baci(entry, facts)
    if sid == "eia-chokepoints":
        return eia(day(entry.get("pageUpdated")))
    if sid == "eia-coal":
        return eia((facts.get("file:eia-coal") or {}).get("day"))
    if sid == WNA_ID:
        return world_nuclear(facts.get(WNA_ID) or {})
    return None


# one plain sentence each, written to the licence text of an entry that has no `cite`: what the terms ask for and why the pages do not print it yet
NOT_PRINTED = {
    "faostat": "The citation format the terms ask for is not yet printed on the pages, which name the publisher and the data year: the year of the FAO's last update is not recorded for the file the atlas holds.",
    "baci": "The citation format the licence asks for (the source and the date of its last update) is not yet printed on the pages, which name the publisher and the data year: "
            "the date of CEPII's last update is not recorded for the version the atlas holds.",
}
NOT_PRINTED["faostat-rfb"] = NOT_PRINTED["faostat"]
# the EIA's request for an acknowledgment with the publication date, for the entries whose licence text quotes it, that have no `cite` and whose figures the atlas prints; not for an entry
# whose own text gives a date of the EIA's (an article or a brief with its date: the registry entries `eia-cab-russia`, `eia-dpr`, `eia-exports-destination`, `sca-rules`, `eia-steo-security`, and `eia-todayinenergy`,
# whose printed note gives the article's date)
EIA_REQUEST = ("The acknowledgment with a publication date that the EIA asks for is not yet printed with the figures of this entry, which name the publisher and the data year: "
               "no date that the EIA gives for it is recorded.")
for _id in ("eia-intl", "eia-storage-capacity", "eia-ng", "eia-refinery-capacity"):
    NOT_PRINTED[_id] = EIA_REQUEST


def with_note(entry, licence, cite):
    """The licence text of an entry with, when it has no `cite` although its terms ask for one, the sentence that says so."""
    note = NOT_PRINTED.get(entry.get("id"))
    return licence if cite or not note else f"{licence} {note}"


def without_note(entry, licence):
    """The licence text of an entry without the sentence `with_note` may have added to it."""
    note = NOT_PRINTED.get(entry.get("id"))
    return licence[:-len(note) - 1] if note and licence.endswith(f" {note}") else licence
