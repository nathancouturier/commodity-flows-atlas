"""
Fetch the price sources and rebuild data/prices (run weekly by .github/workflows/update-prices.yml).

    python pipeline/prices/fetch_prices.py

Sources (each recorded separately in data/_status/updates.json)
  wb-pink   World Bank Pink Sheet, monthly xlsx. The current link is scraped from
            https://www.worldbank.org/en/research/commodity-markets ("CMO-Historical-Data-Monthly.xlsx");
            the last known URL in raw/DOWNLOAD_REPORT.md is the fallback.
  eia-spot  EIA daily spot prices, 12 xls files (the ones build_prices.py reads).
  bls       BLS producer price index for deep-sea freight, public API version 1 without a key, cached in
            pipeline/cache/bls (freight_indicators.fetch_bls: the current window every week, the history once).
  dallasfed Dallas Fed index of global real economic activity, igrea.xlsx -> raw/dallasfed.
  nyfed     New York Fed Global Supply Chain Pressure Index, gscpi_data -> raw/nyfed.
  ecb-fx    European Central Bank euro reference rates, eurofxref-hist.zip, read once a month (when the cache of
            pipeline/cache/fx does not hold the month before the current one) -> that cache and the data file of the rates
            built from it (both written by pipeline/prices/fx.py). Not a price series and not part of rebuild():
            a fault in the rates records `ecb-fx` only and never touches wb-pink, eia-spot or the freight sources.
            It is read LAST, after the other sources are fetched, built and recorded: a slow or silent ECB can only cost
            `ecb-fx` (a step cut by its time limit leaves the sources already recorded as they are, see common/status.py
            `interrupted`). The cache and the data file are written one right after the other, and put back together when
            the second write fails; and at every run a data file that is not what the cache gives (a step cut between the
            two writes) is built again from the cache, whatever the ECB answered.

Validation before a downloaded file replaces the previous one in raw/:
  Pink Sheet: opens, has the "Monthly Prices", "Monthly Indices" and "Description" sheets, EVERY column the
  builder maps is there (matched without the asterisks and spaces of the header) and every description row it
  reads can be found; latest month is not older than the previous run's. EIA: opens, has "Data 1", latest day is
  not older than before.
Then build_prices.py is run; if it fails data/prices is restored from a backup.
After the build, a series whose last observation did not advance as fast as its cadence allows (build_prices.
check_freshness) is recorded as a failure of its source in data/_status/updates.json, whatever the download
said: the data are still published, and after three runs in a row the owner is alerted (a frozen series never
passes as a success). A series its publisher stopped (it ends more than 6 months, or 120 days for a daily series,
behind the newest series of its source) is marked `closed` by the build: it is not late, it is recorded once in the
status of its source (state "closed": {series: last period}, and the note of that run) and the alert never fires for it.

Always exits 0: a failure is recorded in the status file and the previous good files are kept.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, os.path.join(ROOT, "pipeline", "prices"))

from common import fetch, status  # noqa: E402
import freight_indicators as FI  # noqa: E402

FX_IMPORT_ERROR = None
try:
    import fx  # noqa: E402
except Exception as e:  # noqa: BLE001  a fault in the rates module is a failure of `ecb-fx`, never of the price sources
    fx, FX_IMPORT_ERROR = None, f"{e.__class__.__name__}: {e}"

PINK_PAGE = "https://www.worldbank.org/en/research/commodity-markets"
PINK_NAME = "CMO-Historical-Data-Monthly.xlsx"
PINK_LAST_KNOWN = ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/"
                   "related/CMO-Historical-Data-Monthly.xlsx")
EIA_BASE = {"pet": "https://www.eia.gov/dnav/pet/hist_xls/", "ng": "https://www.eia.gov/dnav/ng/hist_xls/"}
RAW_WB = os.path.join(ROOT, "raw", "worldbank")
RAW_EIA = os.path.join(ROOT, "raw", "eia-spot")
DATA_PRICES = os.path.join(ROOT, "data", "prices")
ERROR_CHARS = status.ERROR_CHARS  # what the status file keeps of an error
ECB_ZIP = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"
ECB_MIN_INTERVAL = 5  # the Crawl-delay of the ECB's robots file (one request a month: it only stops a second request being made faster)
# The zip is about 0.6 MB. fetch.download reads the clock when a block of ECB_CHUNK bytes has arrived, so an attempt is stopped
# ECB_MAX_SECONDS after it began plus the time the block then in flight takes to arrive: a few seconds from a server that sends
# a few kB a second, as long as the step's own limit from one that sends a byte every few seconds (a block of 1 MiB, the default,
# is never complete before the file ends). Such a server costs `ecb-fx` only: the rates are read last.
ECB_MAX_SECONDS = 120
ECB_CHUNK = 1 << 14
ECB_ATTEMPTS = 2  # a timeout is retried like any other fault: two attempts, so two limits at most


def pink_candidates():
    """Candidate URLs, newest first: scraped from the World Bank page, then from DOWNLOAD_REPORT.md, then a constant."""
    urls = []
    try:
        html = fetch.get_text(PINK_PAGE)
        for m in re.finditer(r"""(?:href=["']?)([^"'\s>]*%s)""" % re.escape(PINK_NAME), html):
            u = m.group(1).replace("&amp;", "&")
            if u.startswith("//"):
                u = "https:" + u
            elif u.startswith("/"):
                u = "https://www.worldbank.org" + u
            urls.append(u)
    except fetch.FetchError as e:
        print("  page scrape failed:", e)
    try:
        report = open(os.path.join(ROOT, "raw", "DOWNLOAD_REPORT.md"), encoding="utf-8").read()
        urls += re.findall(r"https://\S*%s" % re.escape(PINK_NAME), report)
    except OSError:
        pass
    urls.append(PINK_LAST_KNOWN)
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def check_pink(path):
    """Return (latest 'YYYY-MM', month count) or raise ValueError."""
    from build_prices import BuildError, Pink

    try:
        p = Pink(path)
    except BuildError as e:
        raise ValueError(str(e))
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"workbook does not open ({e.__class__.__name__})")
    problems = p.check()
    if problems:
        raise ValueError(f"{len(problems)} expected columns or description rows missing (e.g. {problems[0]})")
    months = [r[0].strip() for r in p.data]
    if len(months) < 600:
        raise ValueError(f"only {len(months)} months")
    return months[-1].replace("M", "-"), len(months)


def check_eia(path):
    """Return (latest 'YYYY-MM-DD', observations) or raise ValueError."""
    import xlrd

    try:
        sh = xlrd.open_workbook(path).sheet_by_name("Data 1")
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"xls does not open ({e.__class__.__name__})")
    days = [xlrd.xldate.xldate_as_datetime(r[0], 0).date() for r in (sh.row_values(i) for i in range(3, sh.nrows))
            if isinstance(r[0], float) and r[1] not in ("", None)]
    if len(days) < 1000:
        raise ValueError(f"only {len(days)} observations")
    return str(max(days)), len(days)


def install(tmp, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    os.replace(tmp, dest)


def fetch_pink(stage):
    prev = status.get("wb-pink")
    last_err = "no candidate URL"
    for url in pink_candidates():
        tmp = os.path.join(stage, PINK_NAME)
        try:
            size = fetch.download(url, tmp, kind="xlsx", min_bytes=100_000)
            latest, n = check_pink(tmp)
        except (fetch.FetchError, ValueError) as e:
            last_err = f"{e}"
            print("  candidate failed:", url, "->", e)
            continue
        if prev.get("data_to") and latest < prev["data_to"]:
            last_err = f"latest month {latest} is older than previous {prev['data_to']}"
            print("  rejected:", last_err)
            continue
        install(tmp, os.path.join(RAW_WB, PINK_NAME))
        print(f"  Pink Sheet {latest}, {n} months, {size} bytes from {url}")
        return {"records": n, "data_to": latest, "state": {"url": url}}, None
    return None, last_err


def fetch_eia(stage):
    from build_prices import EIA

    prev = status.get("eia-spot").get("state", {}).get("last", {})
    last, total, errors, updated = dict(prev), 0, [], 0
    for code in EIA:
        base = EIA_BASE["ng"] if code.startswith("RNG") else EIA_BASE["pet"]
        tmp = os.path.join(stage, code + ".xls")
        try:
            fetch.download(base + code + ".xls", tmp, kind="xls", min_bytes=20_000)
            latest, n = check_eia(tmp)
            if code in prev and latest < prev[code]:
                raise ValueError(f"latest day {latest} older than previous {prev[code]}")
        except (fetch.FetchError, ValueError) as e:
            errors.append((code, str(e)))
            print("  EIA", code, "failed:", e)
            continue
        install(tmp, os.path.join(RAW_EIA, code + ".xls"))
        last[code], total, updated = latest, total + n, updated + 1
        print("  EIA", code, latest, n)
    info = {"records": total or None, "data_to": min(last.values()) if len(last) == len(EIA) else None,
            "state": {"last": last}}
    return info, (refusal_text(errors, len(EIA)) if errors else None), updated


def refusal_text(refused, total):
    """The error recorded for `eia-spot` when files are refused: "<n> of <total> files refused: <codes, comma separated> (<the first
    reason>)", cut only after the codes (the status file keeps ERROR_CHARS characters). `refused` is [(file code, reason)]."""
    head = f"{len(refused)} of {total} files refused: " + ", ".join(code for code, _ in refused)
    return head + f" ({refused[0][1]})"[:max(0, ERROR_CHARS - len(head))]


def header_value(reply, name):
    """A header of the answer, whatever case the server wrote its name in (None when it is not there)."""
    for k, v in (reply or {}).items():
        if str(k).lower() == name.lower():
            return str(v)
    return None


def read_ecb(stage, today=None):
    """The ECB's euro reference rates: (info, error, updated). info is {"records": months in the cache, "data_to": its last
    month, "asof": the newest rate, "note": "updated", "up to date" or "not yet"}; updated is True when the cache was written.
    The file is asked for only when the cache does not end at the month before the current UTC month (fx.needed_month):
    otherwise no request is made. A file that holds no complete month after the cache's own (the ECB had not published a rate
    of the new month yet) is a success, "not yet", with the cache as it was; it is asked for again at the next run. When the
    cache is written, the data file is built from it at once, in the same block: if that fails (or the step is cut there), the
    two files go back together to what they were. A refusal of the file (fx.check), a failed download or any other exception
    is a failure of `ecb-fx` only, with the cache untouched."""
    try:
        if fx is None:
            raise RuntimeError(f"pipeline/prices/fx.py cannot be imported ({FX_IMPORT_ERROR})")
        needed, have = fx.needed_month(today), fx.cache_to()
        if have is not None and have >= needed:
            cache = fx.read_cache()
            return {"records": len(fx.months_between(cache["start"], cache["to"])), "data_to": cache["to"], "asof": cache["asof"],
                    "note": "up to date"}, None, False
        tmp = os.path.join(stage, fx.ZIP_NAME)
        reply = {}
        size = fetch.download(ECB_ZIP, tmp, kind="zip", min_bytes=100_000, min_interval=ECB_MIN_INTERVAL, max_seconds=ECB_MAX_SECONDS,
                              attempts=ECB_ATTEMPTS, chunk=ECB_CHUNK, headers_out=reply)
        before = fx_snapshot()
        got = fx.update_from_zip(tmp, last_modified=header_value(reply, "Last-Modified"))
        print(f"  ECB rates: {got['state']}, {got['records']} months to {got['data_to']}, newest rate {got['asof']} ({size} bytes)")
        note = "updated" if got["state"] == "updated" else "not yet"
        if note == "updated":
            try:
                build_fx()
            except BaseException as e:  # noqa: BLE001  the cache and the data file go back together; a cut step (not an Exception) goes on up
                try:
                    fx_restore(before)
                except Exception:  # noqa: BLE001
                    traceback.print_exc()
                if not isinstance(e, Exception):
                    raise
                why = f"data file not built: {e.__class__.__name__}: {e}"
                print("  ECB rates failed:", why)
                return None, why[:300], False
        return {"records": got["records"], "data_to": got["data_to"], "asof": got["asof"], "note": note}, None, note == "updated"
    except Exception as e:  # noqa: BLE001
        if isinstance(e, fetch.FetchError):
            why = f"download failed: {e}"
        elif isinstance(e, getattr(fx, "FxRefused", ())):
            why = f"file refused: {e}"
        else:
            why = f"unexpected {e.__class__.__name__}: {e}"
            traceback.print_exc()
        print("  ECB rates failed:", why)
        return None, why[:300], False


def heal_fx():
    """None, or the reason it failed: when the data file of the rates is not what the cache gives (a step cut between the
    two writes, or a file lost), build it again from the cache. Asks nothing of the ECB: it runs whatever the ECB answered."""
    try:
        if fx is None or fx.data_is_current():
            return None
        build_fx()
        print("  ECB rates: the data file was not what the cache gives; built again from the cache")
        return None
    except Exception as e:  # noqa: BLE001
        why = f"data file not built: {e.__class__.__name__}: {e}"
        print("  ECB rates failed:", why)
        return why[:300]


def fetch_fx(stage, today=None):
    """What the job does with the ECB's rates: read_ecb() (the cache and the data file written together), then heal_fx()
    (the data file made to match the cache, in every case: "up to date", "not yet" and a failed download included).
    (info, error, updated) as read_ecb gives them; a data file that cannot be built is a failure of `ecb-fx` only."""
    info, err, updated = read_ecb(stage, today)
    healed = heal_fx()
    if healed and not err:
        return None, healed, updated
    return info, err, updated


def fx_snapshot():
    """The bytes of the two files the rates step writes (None for a file that is not there), to put them back together."""
    out = {}
    for path in (fx.CACHE, fx.DATA):
        try:
            with open(path, "rb") as fh:
                out[path] = fh.read()
        except OSError:
            out[path] = None
    return out


def fx_restore(snap):
    for path, data in snap.items():
        if data is None:
            if os.path.exists(path):
                os.remove(path)
            continue
        tmp = path + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)


def build_fx():
    """Write the data file of the rates from the cache, in a step of its own: not part of rebuild(), which restores
    data/prices. Raises when there is no usable cache."""
    if fx.build_file() is None:
        raise RuntimeError("no usable cache of the rates to build the data file from")


FREIGHT_SOURCES = ("bls", "dallasfed", "nyfed")


def fetch_freight(stage):
    """The three sources of the Freight family: {source: (info, error, updated)}. info is None when nothing usable
    came; a failure keeps the previous cache or raw file."""
    out = {}
    try:
        info, err, changed = FI.fetch_bls()
        out["bls"] = (info if not err else None, err, changed)
    except Exception as e:  # noqa: BLE001
        out["bls"] = (None, f"unexpected {e.__class__.__name__}: {e}", False)
    for src, fn in (("dallasfed", FI.fetch_dallasfed), ("nyfed", FI.fetch_nyfed)):
        try:
            info, err = fn(stage, prev_to=status.get(src).get("data_to"))
            out[src] = (info, err, info is not None)
        except Exception as e:  # noqa: BLE001
            out[src] = (None, f"unexpected {e.__class__.__name__}: {e}", False)
    return out


def rebuild():
    """Run build_prices.py against raw/; restore data/prices from a backup when it fails."""
    with tempfile.TemporaryDirectory() as bk:
        backup = os.path.join(bk, "prices")
        if os.path.isdir(DATA_PRICES):
            shutil.copytree(DATA_PRICES, backup)
        pink = os.path.join(RAW_WB, PINK_NAME)
        cmd = [sys.executable, os.path.join(ROOT, "pipeline", "prices", "build_prices.py"), pink, RAW_EIA]
        try:
            r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=900)
            print(r.stdout[-1500:])
            if r.returncode != 0:
                raise RuntimeError("build_prices failed: " + (r.stderr.strip().splitlines() or ["?"])[-1])
            if not os.path.exists(os.path.join(DATA_PRICES, "index.json")):
                raise RuntimeError("build_prices produced no index.json")
        except Exception:
            if os.path.isdir(backup):
                shutil.rmtree(DATA_PRICES, ignore_errors=True)
                shutil.copytree(backup, DATA_PRICES)
            raise


def late_series():
    """{source: message} for the sources with a series that stopped advancing."""
    import build_prices

    try:
        with open(os.path.join(DATA_PRICES, "index.json"), encoding="utf-8") as f:
            metas = json.load(f)
        late = build_prices.stale_by_source(metas)
    except (OSError, ValueError, KeyError) as e:
        print("  freshness check skipped:", e)
        return {}
    for s, msg in late.items():
        print("  ", s, msg)
    return {s: m for s, m in late.items() if s in ("wb-pink", "eia-spot") + FREIGHT_SOURCES}


def closed_series():
    """{source: {series id: last period}} of the series the publisher stopped (build_prices.mark_closed marks them in
    the index): a stopped series is history, not a failure, and it is recorded in the source's status."""
    try:
        with open(os.path.join(DATA_PRICES, "index.json"), encoding="utf-8") as f:
            metas = json.load(f)
    except (OSError, ValueError) as e:
        print("  closed series skipped:", e)
        return {}
    out = {}
    for m in metas:
        if m.get("closed") and m["freq"] in ("D", "M") and not m.get("hidden"):
            out.setdefault(m["s"], {})[m["id"]] = m["end"]
    return out


def closed_state(source, closed):
    """(state to record, note) for a source: the closed series, and a note naming those closed since the last run, so
    that the change is reported once."""
    now = closed.get(source, {})
    before = (status.get(source).get("state") or {}).get("closed") or {}
    new = [f"{i} (last period {e})" for i, e in now.items() if i not in before]
    return {"closed": now}, ("; closed: " + ", ".join(new) if new else "")


def main():
    with tempfile.TemporaryDirectory() as stage:
        try:
            pink, pink_err = fetch_pink(stage)
        except Exception as e:  # noqa: BLE001
            pink, pink_err = None, f"unexpected {e.__class__.__name__}: {e}"
            traceback.print_exc()
        try:
            eia, eia_err, eia_updated = fetch_eia(stage)
        except Exception as e:  # noqa: BLE001
            eia, eia_err, eia_updated = None, f"unexpected {e.__class__.__name__}: {e}", 0
            traceback.print_exc()
        freight = fetch_freight(stage)

    build_err = None
    stale, closed = {}, {}
    if pink or eia_updated or any(u for _, _, u in freight.values()):
        try:
            rebuild()
        except Exception as e:  # noqa: BLE001
            build_err = str(e)
            print("  rebuild failed:", build_err)
    if not build_err:
        stale = late_series()
        closed = closed_series()
    # record
    if pink and not build_err and not stale.get("wb-pink"):
        state, note = closed_state("wb-pink", closed)
        status.record_success("wb-pink", records=pink["records"], data_to=pink["data_to"], state={**pink["state"], **state}, note="updated" + note)
    else:
        status.record_failure("wb-pink", build_err or stale.get("wb-pink") or pink_err)
    if eia is not None and eia_updated and not build_err and not eia_err and not stale.get("eia-spot"):
        state, note = closed_state("eia-spot", closed)
        status.record_success("eia-spot", records=eia["records"], data_to=eia["data_to"], state={**eia["state"], **state}, note="updated" + note)
    elif eia is not None and eia_updated and not build_err:
        status.record_failure("eia-spot", eia_err or stale.get("eia-spot"))  # partial: some files updated, some failed
    else:
        status.record_failure("eia-spot", build_err or eia_err or stale.get("eia-spot") or "no EIA file updated")
    for src in FREIGHT_SOURCES:
        info, err, _ = freight[src]
        if info and not build_err and not stale.get(src):
            status.record_success(src, records=info["records"], data_to=info["data_to"], note="updated" + info.get("note", ""))
        else:
            status.record_failure(src, build_err or err or stale.get(src) or "no data")
    # last, and alone: the rates have no part in rebuild() nor in the late-series check of the prices, and they are read only now, with
    # every other source fetched, built and recorded: whatever the ECB does (a download that stalls until the step's time limit, a
    # refusal, a file that cannot be read), only `ecb-fx` pays, since the finish action records as failed only the sources with no record
    try:
        with tempfile.TemporaryDirectory() as fx_stage:
            fxinfo, fx_err, _ = fetch_fx(fx_stage)
    except Exception as e:  # noqa: BLE001
        fxinfo, fx_err = None, f"unexpected {e.__class__.__name__}: {e}"
        traceback.print_exc()
    if fxinfo and not fx_err:
        status.record_success("ecb-fx", records=fxinfo["records"], data_to=fxinfo["data_to"], state={"asof": fxinfo["asof"]}, note=fxinfo["note"])
    else:
        status.record_failure("ecb-fx", fx_err or "no rates")
    print("done")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001  never fail the workflow
        traceback.print_exc()
    sys.exit(0)
