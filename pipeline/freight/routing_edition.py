"""The edition of the routing network: the version of the installed searoute package and the date its changelog gives.

Kept apart from routing.py on purpose: routing.version() hashes the source of routing.py into the key of the route
caches, so a line added there would discard them. Nothing here reads a file of the repository or the network.

The package states no date for the network itself (its README credits Eurostat's SeaRoute Java library). The only
date it carries is the one of its own changelog, a line "<version> (DD/MM/YYYY)" of its description.
"""
import datetime
import re
from importlib import metadata

PACKAGE = "searoute"
SOURCE_ID = "eurostat-searoute"


def changelog_date(text, version):
    """The ISO date of the changelog line of `version` in a package description, or None.

    The line is matched whole: two releases of the package share a date, and the dots of a version are not wildcards."""
    m = re.search(rf"^{re.escape(version)} \((\d\d)/(\d\d)/(\d{{4}})\)\s*$", text or "", re.M)
    if not m:
        return None
    day, month, year = m.groups()
    iso = f"{year}-{month}-{day}"
    try:
        datetime.date.fromisoformat(iso)
    except ValueError:
        return None
    return iso


def network_edition():
    """{"version": installed version, "released": "YYYY-MM-DD" or None}. Never raises on a missing or odd changelog."""
    version = metadata.version(PACKAGE)
    try:
        text = metadata.metadata(PACKAGE).get_payload()
    except Exception:  # an unreadable description is a missing date, not a failed build
        text = None
    return {"version": version, "released": changelog_date(text, version)}


def stamp_registry(reg, edition):
    """Write `version` and `released` on the registry entry of the network (in place) and return the lines to print.

    A version is never written beside a date that is not its own: when the date is unknown the entry keeps both of its
    previous fields (the build goes on, a scheduled job must not fail on a package's metadata; the test that ties the
    entry to the installed package fails instead). None is never written."""
    entry = next((s for s in reg if s["id"] == SOURCE_ID), None)
    if entry is None:
        return [f"routing edition: no registry entry {SOURCE_ID}"]
    if not edition["released"]:
        return [f"WARNING routing edition: no changelog date for {PACKAGE} {edition['version']}; "
                f"the registry keeps its previous version and date ({entry.get('version')}, {entry.get('released')})"]
    entry["version"] = edition["version"]
    entry["released"] = edition["released"]
    return []
