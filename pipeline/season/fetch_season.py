"""
The weekly season step of the prices job (.github/workflows/update-prices.yml, the step "Read the season sources (US export inspections)").

    python pipeline/season/fetch_season.py             the weekly run: every reader of READERS, one after the other
    python pipeline/season/fetch_season.py --dry-run   prints what each reader would ask for (the number of requests, the pause) and asks for nothing

Each reader is a function ``run(stage_dir, day) -> {"records": int, "data_to": "YYYY-MM-DD", "note": str, "changed": bool}`` that raises an exception (the
readers raise SeasonError for a refusal) when it keeps the files as they were. ``stage_dir`` is a temporary folder of its own, ``day`` the UTC day of the run
(the reading's day: the modules read no clock). The driver records the source in data/_status/updates.json: a success with the reader's counts, or a failure
with a short message; a reader that fails never stops the next one, and the script exits 0 whatever happens (the prices job never fails: the owner is alerted
only after three runs in a row that failed, the weekly rule of common/status.py).

A later reader is added by one line of READERS and its own entries in the places the checklist of docs/UPDATING.md lists.
"""
import argparse
import datetime
import os
import sys
import tempfile
import traceback

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import fetch, status  # noqa: E402
import fgis  # noqa: E402

# The readers, in the order they run: (status id, function). The status id is the registry id of the source.
READERS = [
    ("usda-fgis", fgis.run),
]

# Seconds between two requests to one host (the helper's default is 1.5). The readers pass their own pause too; this raises the default of the process.
MIN_INTERVAL = 3.0


def today():
    """The UTC day of the run, YYYY-MM-DD (the one place of the step that reads the clock)."""
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def failure_text(error):
    """The short message recorded for a reader that kept its files: a refusal says why; any other exception is named."""
    if isinstance(error, fgis.SeasonError):
        return str(error)
    return f"unexpected {error.__class__.__name__}: {error}"


def attempt(source, reader, stage, day):
    """Run one reader and record its source: True when it succeeded. Never raises: whatever the reader does, the source gets one record."""
    status.begin(source)
    try:
        out = reader(os.path.join(stage, source), day)
        status.record_success(source, records=out["records"], data_to=out["data_to"], note=out["note"])
        print(f"{source}: {out['note']} (data to {out['data_to']})")
        return True
    except Exception as e:  # noqa: BLE001  a reader that fails keeps its files and costs its own source only
        if not isinstance(e, fgis.SeasonError):
            traceback.print_exc()
        message = failure_text(e)
        print(f"{source}: failed: {message}")
        try:
            status.record_failure(source, message)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        return False


def plan_lines():
    """One line per reader: what it would ask for."""
    lines = []
    for source, reader in READERS:
        plan = getattr(reader, "plan", None)
        lines.append(f"{source}: " + (plan()["text"] if plan else "no plan is given"))
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--dry-run", action="store_true", help="print the plan of each reader and ask for nothing")
    args = parser.parse_args(argv)
    if args.dry_run:
        print("season step, dry run: nothing is requested and nothing is written")
        for line in plan_lines():
            print(line)
        return 0
    before = fetch.MIN_INTERVAL
    fetch.MIN_INTERVAL = max(before, MIN_INTERVAL)
    try:
        day = today()
        with tempfile.TemporaryDirectory() as stage:
            for source, reader in READERS:
                attempt(source, reader, stage, day)
    finally:
        fetch.MIN_INTERVAL = before
    print("done")
    return 0


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001  never fail the workflow
        traceback.print_exc()
    sys.exit(0)
