"""
The IMF's monthly prices of uranium, cobalt, palladium and molybdenum (Primary Commodity Price System, PCPS), read from
saved answers of the IMF's SDMX 3.0 data service: this module makes no request of any kind.

    python pipeline/prices/imf_pcps.py --from-file <answer.json> [<answer.json> ...] --read YYYY-MM-DD

The answers are read into pipeline/cache/imf/pcps.json (tracked, not served); build_prices.py builds the four series files of
data/prices from that cache (imf_pcps.series()). There is no scheduled job: the IMF's terms of use "prohibit bulk download of
information by automated technology without explicit permission" and list "Copying or downloading IMF Content in any systematic
way" among the uses that need written permission, and no page read says what the two words mean. A person asks the IMF's service
once (the address and the header are in docs/UPDATING.md), saves the answer and runs the command above; this file refuses an
answer that does not have the shape it knows or that returns less than the cache already holds.

What the answer is: the SDMX-JSON of the data service. Its dimensions are read from the answer itself and never from a position or
from what was asked (an answer lists several series in alphabetical order of their codes, not in the order of the request).
The values are kept as the IMF gives them (the float of its string, no rounding): rounding would be a transformation that the
IMF's terms ask to be stated, and the atlas changes none of the values.
"""
import argparse
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

CACHE_PATH = os.path.join(ROOT, "pipeline", "cache", "imf", "pcps.json")

SOURCE = "imf-pcps"
DATAFLOW = "IMF.RES:PCPS"
COUNTRY, TRANSFORMATION, FREQUENCY = "G001", "USD", "M"  # the world, US dollars, monthly: the only series the atlas reads
CREDIT = "Source: International Monetary Fund, Primary Commodity Price System (PCPS), https://data.imf.org/en/datasets/IMF.RES:PCPS"
AVERAGING = "IMF monthly average of weekly or daily values (Primary Commodity Price System)"
SAME_LAST_TWO = "the last two months carry the same value in the IMF's answer"
MIN_MONTHS = 12  # a series with fewer months than this is refused
REVISION_LIMIT = 0.5  # a month already in the cache that moves by more than this share is refused (a smaller revision is accepted and named)
OVERLAP_MONTHS = 3  # a partial answer reaches back to the third month before the cache's last one, where the IMF revises

# code, series id, commodity id, name, unit, the IMF's description (verbatim from its code list, CL_PCPS_INDICATOR), the atlas's reading or None.
# The descriptions are compared by a test with pipeline/tests/fixtures/imf_pcps_codelist_quotations.json.
IMF_SERIES = [
    ("PURAN", "imf-uranium-m", "uranium", "Uranium, NUEXCO restricted price", "USD/lb",
     "Uranium, NUEXCO, Restricted Price, Nuexco exchange spot, US$ per pound Price or cost in US dollars per pound. The unitary price of an item or commodity.",
     None),
    ("PCOBA", "imf-cobalt-m", "cobalt", "Cobalt, LME spot price", "USD/t",
     "Cobalt, minimum 99.80% purity, LME spot price, USD/ton Price or cost in US dollars per pound. The unitary price of an item or commodity.",
     "The code's name says US dollars per pound and its description says USD/ton; the values can only be dollars per tonne, "
     "and the atlas holds that reading against the USGS annual price of cobalt in dollars per pound"),
    ("PPALLA", "imf-palladium-m", "pgm", "Palladium, LME spot price", "USD/troy oz",
     "Palladium, LME spot price, USD/ troy ounce Price or cost in US dollars per troy ounce of gold. The unitary price of an item or commodity.",
     None),
    ("PLMMODY", "imf-molybdenum-m", "molybdenum", "Molybdenum, roasted concentrate, LME spot price", "USD/t",
     "Molybdenum, 57 to 63% purity contained in roasted molybdenum concentrate, LME spot price, USD/ton Price or cost in US dollars per metric tonne. "
     "The unitary price of an item or commodity.",
     None),
]
CODES = [r[0] for r in IMF_SERIES]

_TIME = re.compile(r"^(\d{4})-M(0[1-9]|1[0-2])$")
_URN = re.compile(r"=([A-Za-z0-9_.]+):([A-Za-z0-9_]+)\(([0-9.]+)\)$")


def _num(value, where):
    """The float of a value as the IMF gives it (a string of digits), refusing anything else."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError(f"{where}: the value {value!r} is not a number")
    try:
        x = float(value)
    except ValueError:
        raise ValueError(f"{where}: the value {value!r} is not a number")
    if not math.isfinite(x):
        raise ValueError(f"{where}: the value {value!r} is not finite")
    if not x > 0:
        raise ValueError(f"{where}: the value {value!r} is not positive")
    return x


def _dimensions(structure):
    """{dimension id: its list of value ids} of the series dimensions, in the order of their key, and the observation dimension's values."""
    dims = structure.get("dimensions") if isinstance(structure, dict) else None
    if not isinstance(dims, dict) or not isinstance(dims.get("series"), list) or not isinstance(dims.get("observation"), list):
        raise ValueError("the answer has no dimensions (data.structures[0].dimensions.series and .observation)")
    ordered = sorted(dims["series"], key=lambda d: d.get("keyPosition", 0))
    series = {}
    for d in ordered:
        if not isinstance(d, dict) or "id" not in d or not isinstance(d.get("values"), list):
            raise ValueError("a series dimension of the answer has no id or no values")
        series[d["id"]] = [v.get("id") if isinstance(v, dict) else None for v in d["values"]]
    for need in ("COUNTRY", "INDICATOR", "DATA_TRANSFORMATION", "FREQUENCY"):
        if need not in series:
            raise ValueError(f"the answer has no dimension {need}")
    obs = next((d for d in dims["observation"] if isinstance(d, dict) and d.get("id") == "TIME_PERIOD"), None)
    if obs is None or not isinstance(obs.get("values"), list):
        raise ValueError("the answer has no observation dimension TIME_PERIOD")
    return series, [v.get("value") if isinstance(v, dict) else None for v in obs["values"]]


def parse(answer):
    """{code: {"YYYY-MM": float}} of an answer of the SDMX 3.0 data service (data.dataSets[0].series and data.structures[0]).
    The code of a series and the month of an observation are read from the answer's own dimensions. Raises ValueError, naming what is
    wrong, for a missing dimension, a country other than G001, a transformation other than USD, a frequency other than M, a code that
    is not in IMF_SERIES, a time that is not YYYY-Mnn, a month given twice, and a value that is not a finite positive number."""
    try:
        data = answer["data"]
        dataset = data["dataSets"][0]
        series = dataset["series"]
        structure = data["structures"][0]
    except (KeyError, IndexError, TypeError):
        raise ValueError("the answer is not an SDMX-JSON data message (data.dataSets[0].series and data.structures[0] are expected)")
    if not isinstance(series, dict):
        raise ValueError("data.dataSets[0].series is not an object")
    dims, times = _dimensions(structure)
    names = list(dims)  # in the order of the key "i:j:k:l"
    out = {}
    for key, body in series.items():
        parts = key.split(":")
        if len(parts) != len(names) or not all(p.isdigit() for p in parts):
            raise ValueError(f"the series key {key!r} does not fit the {len(names)} dimensions of the answer")
        ids = {}
        for name, p in zip(names, parts):
            values = dims[name]
            if int(p) >= len(values) or values[int(p)] is None:
                raise ValueError(f"the series key {key!r} points outside the values of {name}")
            ids[name] = values[int(p)]
        if ids["COUNTRY"] != COUNTRY:
            raise ValueError(f"series {key}: country {ids['COUNTRY']}, not {COUNTRY}")
        if ids["DATA_TRANSFORMATION"] != TRANSFORMATION:
            raise ValueError(f"series {key}: transformation {ids['DATA_TRANSFORMATION']}, not {TRANSFORMATION}")
        if ids["FREQUENCY"] != FREQUENCY:
            raise ValueError(f"series {key}: frequency {ids['FREQUENCY']}, not {FREQUENCY}")
        code = ids["INDICATOR"]
        if code not in CODES:
            raise ValueError(f"series {key}: the code {code} is not one of {', '.join(CODES)}")
        if code in out:
            raise ValueError(f"the code {code} is given twice in one answer")
        observations = body.get("observations") if isinstance(body, dict) else None
        if not isinstance(observations, dict):
            raise ValueError(f"series {code}: no observations")
        months = {}
        for k, obs in observations.items():
            if not str(k).isdigit() or int(k) >= len(times):
                raise ValueError(f"series {code}: the observation {k!r} points outside the time periods of the answer")
            t = times[int(k)]
            m = _TIME.match(t) if isinstance(t, str) else None
            if not m:
                raise ValueError(f"series {code}: the time {t!r} is not YYYY-Mnn")
            month = f"{m.group(1)}-{m.group(2)}"
            if month in months:
                raise ValueError(f"series {code}: the month {month} is given twice")
            raw = obs[0] if isinstance(obs, list) and obs else None
            months[month] = _num(raw, f"series {code}, {month}")
        out[code] = dict(sorted(months.items()))
    return out


def describe(answer):
    """{"dataflow", "version", "structure"} of an answer, read from the urn of its links ("urn:...Dataflow=IMF.RES:PCPS(9.0.0)" gives the
    dataflow and its version, "urn:...DataStructure=IMF.RES:DSD_PCPS(10.0.0)" the structure "DSD_PCPS 10.0.0"). Raises ValueError for
    an answer of another dataflow or with no such link."""
    try:
        links = answer["data"]["structures"][0]["links"]
        urns = [l.get("urn", "") for l in links if isinstance(l, dict)]
    except (KeyError, IndexError, TypeError):
        raise ValueError("the answer has no links to its dataflow and structure")
    out = {}
    for urn in urns:
        m = _URN.search(urn)
        if not m:
            continue
        if ".Dataflow=" in urn:
            out["dataflow"] = f"{m.group(1)}:{m.group(2)}"
            out["version"] = m.group(3)
        elif ".DataStructure=" in urn:
            out["structure"] = f"{m.group(2)} {m.group(3)}"
    for need in ("dataflow", "version", "structure"):
        if need not in out:
            raise ValueError(f"the answer's links do not name its {need}")
    if out["dataflow"] != DATAFLOW:
        raise ValueError(f"the answer is of the dataflow {out['dataflow']}, not {DATAFLOW}")
    return out


def _n(month):
    """The number of the month "YYYY-MM" (months since year 0)."""
    return int(month[:4]) * 12 + int(month[5:7]) - 1


def _label(n):
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def check(new, cache):
    """The problems of an answer (a list of sentences, empty = accepted), for the cache it would go into.

    For every code of IMF_SERIES: the code is in the answer; the answer's months follow one another (no gap); the series after the merge
    has at least MIN_MONTHS months. When the cache holds the code: the answer does not end before the cache's last month; it starts
    no later than the cache's first month or, for a partial answer, reaches back to the third month before the cache's last (the months
    the IMF revises, which also leaves no gap between the cache and the answer); no month already in the cache moves by more than
    REVISION_LIMIT.
    On an empty cache (the first reading) only the structural rules apply."""
    problems = []
    obs = (cache or {}).get("obs") or {}
    for code in CODES:
        mine = new.get(code)
        if not mine:
            problems.append(f"{code}: the answer holds no months of it")
            continue
        months = sorted(mine)
        ns = [_n(m) for m in months]
        gaps = [f"{_label(a)} to {_label(b)}" for a, b in zip(ns, ns[1:]) if b != a + 1]
        if gaps:
            problems.append(f"{code}: months are missing in the answer ({'; '.join(gaps[:3])})")
        have = obs.get(code) or {}
        if have:
            first, last = min(have), max(have)
            if months[-1] < last:
                problems.append(f"{code}: the answer ends in {months[-1]}, before the cache's last month {last}")
            reach = _label(_n(last) - (OVERLAP_MONTHS - 1))
            if months[0] > first and months[0] > reach:
                problems.append(f"{code}: the answer starts in {months[0]}, later than the cache's start {first} and later than "
                                f"{reach}, the first of the last {OVERLAP_MONTHS} months of the cache ({last} is its last)")
            for m in months:
                old = have.get(m)
                if old is not None and abs(mine[m] - old) / old > REVISION_LIMIT:
                    problems.append(f"{code}: {m} moves from {old} to {mine[m]}, by more than {int(REVISION_LIMIT * 100)}%")
        merged = set(have) | set(mine)
        if len(merged) < MIN_MONTHS:
            problems.append(f"{code}: {len(merged)} months, fewer than {MIN_MONTHS}")
    return problems


def empty_cache():
    return {"dataflow": DATAFLOW, "version": None, "structure": None, "country": COUNTRY, "transformation": TRANSFORMATION,
            "frequency": FREQUENCY, "read": None, "answers": [], "obs": {}}


def merge(cache, new, read, source=None, answers=None):
    """(the cache with the answer's months in it, [(code, month, before, after)] of the months it revised). The cache argument is not changed.
    `read` is the day the answers were saved (YYYY-MM-DD, never the clock); `source` the dict of describe(); `answers` the files read,
    [{"name", "bytes"}]."""
    out = json.loads(json.dumps(cache if cache else empty_cache()))
    for k, v in empty_cache().items():
        out.setdefault(k, v)
    revised = []
    for code in CODES:
        have = out["obs"].setdefault(code, {})
        for month, value in (new.get(code) or {}).items():
            if month in have and have[month] != value:
                revised.append((code, month, have[month], value))
            have[month] = value
        out["obs"][code] = dict(sorted(have.items()))
    if source:
        out.update({k: source[k] for k in ("dataflow", "version", "structure")})
    out["read"] = read
    if answers is not None:
        out["answers"] = answers
    out["obs"] = {c: out["obs"][c] for c in sorted(out["obs"])}
    return out, revised


def load_cache(path=None):
    """The cache as it is on disk, or an empty one."""
    try:
        with open(path or CACHE_PATH, encoding="utf-8") as f:
            doc = json.load(f)
        if isinstance(doc.get("obs"), dict):
            return doc
    except (OSError, ValueError):
        pass
    return empty_cache()


def _content(doc):
    """What the cache says, without the day it was read and the files it was read from: the file is rewritten only when this changes."""
    return json.dumps([doc.get("dataflow"), doc.get("version"), doc.get("structure"),
                       {c: dict(sorted(v.items())) for c, v in sorted((doc.get("obs") or {}).items())}])


def save_cache(doc, path=None):
    """Write the cache (indent 1, sorted keys, a trailing newline) when a value or a month changed; True when the file was written."""
    path = path or CACHE_PATH
    if _content(doc) == _content(load_cache(path)) and os.path.exists(path):
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)
    return True


def series(meta_of, cache=None):
    """[(doc, meta)] of the four series of IMF_SERIES that the cache holds (a code the cache lacks gives no series: the previous file stays).
    The document is the packed monthly one, {"id", "freq": "M", "start", "v"}, with one value a month and None for a gap; the entry
    carries the IMF's description in quotes as its basis and, when the last two values are the same number, says so in its note. It also
    carries `read`, the day the answers were fetched: no scheduled job reads these series, and the site says from when they are."""
    cache = load_cache() if cache is None else cache
    out = []
    for code, sid, k, name, unit, description, reading in IMF_SERIES:
        have = (cache.get("obs") or {}).get(code)
        if not have:
            continue
        months = sorted(have)
        first, last = _n(months[0]), _n(months[-1])
        values = [have.get(_label(n)) for n in range(first, last + 1)]
        basis = f"As the IMF describes it: “{description}”"
        if reading:
            basis += f" Reading of the atlas: {reading}."
        note = AVERAGING
        present = [v for v in values if v is not None]
        if len(present) > 1 and values[-1] is not None and values[-1] == values[-2]:
            note += f"; {SAME_LAST_TWO}"
        doc = {"id": sid, "freq": "M", "start": months[0], "v": values}
        out.append((doc, meta_of(sid, k, name, unit, "M", SOURCE, months[0], months[-1], note=note, basis=basis, read=cache.get("read"))))
    return out


def read_files(paths):
    """(merged answer {code: {month: float}}, describe() dict, [{"name", "bytes"}]) of the answer files, which must agree on the dataflow."""
    new, source, answers = {}, None, []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            raw = f.read()
        try:
            answer = json.loads(raw)
        except ValueError as e:
            raise ValueError(f"{os.path.basename(p)} is not JSON ({e})")
        try:
            got = parse(answer)
            src = describe(answer)
        except ValueError as e:
            raise ValueError(f"{os.path.basename(p)}: {e}")
        if source and src != source:
            raise ValueError(f"{os.path.basename(p)}: its dataflow and structure ({src}) differ from those of the other files ({source})")
        source = src
        for code, months in got.items():
            mine = new.setdefault(code, {})
            for m, v in months.items():
                if m in mine and mine[m] != v:
                    raise ValueError(f"{os.path.basename(p)}: {code} {m} is {v} here and {mine[m]} in another file")
                mine[m] = v
        answers.append({"name": os.path.basename(p), "bytes": len(raw.encode("utf-8"))})
    if not answers:
        raise ValueError("no answer file was given")
    return new, source, answers


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read saved answers of the IMF's PCPS data service into pipeline/cache/imf/pcps.json (no request is made).")
    ap.add_argument("--from-file", nargs="+", required=True, metavar="ANSWER.json", help="saved answers")
    ap.add_argument("--read", required=True, metavar="YYYY-MM-DD", help="the day the answers were saved (never the clock)")
    ap.add_argument("--cache", help="the cache file (default: pipeline/cache/imf/pcps.json)")
    args = ap.parse_args(argv)
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", args.read):
        sys.exit("--read: a day as YYYY-MM-DD")
    path = args.cache or CACHE_PATH
    try:
        new, source, answers = read_files(args.from_file)
    except (OSError, ValueError) as e:
        sys.exit(f"refused: {e} (nothing was written)")
    cache = load_cache(path)
    problems = check(new, cache)
    if problems:
        print("refused (nothing was written):")
        for p in problems:
            print("  " + p)
        sys.exit(1)
    if cache.get("version") and (cache["version"], cache.get("structure")) != (source["version"], source["structure"]):
        print(f"the dataflow is now {source['version']} and {source['structure']}; the cache held {cache['version']} and {cache.get('structure')}")
    merged, revised = merge(cache, new, args.read, source, answers)
    for code, month, before, after in revised:
        print(f"revised: {code} {month} {before} -> {after}")
    wrote = save_cache(merged, path)
    print(f"{', '.join(f'{c} {min(v)} to {max(v)} ({len(v)})' for c, v in merged['obs'].items())}; {'written' if wrote else 'no change'}")


if __name__ == "__main__":
    main()
