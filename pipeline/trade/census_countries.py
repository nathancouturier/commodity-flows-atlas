"""
The table of the US Census Bureau's country codes: each code of the file COUNTRY.txt of a monthly ZIP, with the atlas's ISO3 code when the code names
a country or a place of the atlas, and a note when it does not. Built once; the table is tracked (pipeline/cache/census_country_iso.csv, columns
code, name, iso3, note) and read from there.

    .venv/bin/python -I pipeline/trade/census_countries.py --countries COUNTRY.txt [--out pipeline/cache/census_country_iso.csv]

COUNTRY.txt has the Bureau's four-digit code (positions 1-4), a seven-character short name and the name (positions 12-61): no ISO column. A name
is matched to the atlas's country list (data/countries/index.json) and to its places (data/countries/places.json) by the same name written the
same way (case and punctuation left out). Every name that is not matched that way is in an explicit table, EXCEPTIONS (the Bureau's name and the
atlas's differ: Burma and Myanmar), or in the table of codes that name no atlas country, NOT_A_COUNTRY (an aggregate, an area, a code with no
country of the atlas): nothing is left to a guess, and a name match is checked, not trusted (the test reads the codes of the pairs that
us_lpg.py names and each of them must map to the country it is named for). A code the file lists is always in the table, matched or with its note.
"""
import argparse
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
TABLE = os.path.join(ROOT, "pipeline", "cache", "census_country_iso.csv")
FIELDS = ["code", "name", "iso3", "note"]

# the Bureau's name -> the atlas's code, where the two names differ (the atlas's own spelling is in data/countries/index.json or places.json)
EXCEPTIONS = {
    "ANTIGUA AND BARBUDA": "ATG",
    "BRITISH INDIAN OCEAN TERRITORIES": "IOT",
    "BRITISH VIRGIN ISLANDS": "VGB",
    "BURMA": "MMR",
    "CAYMAN ISLANDS": "CYM",
    "CENTRAL AFRICAN REPUBLIC": "CAF",
    "CHRISTMAS ISLAND": "CXR",
    "COCOS (KEELING) ISLANDS": "CCK",
    "CONGO": "COG",
    "COOK ISLANDS": "COK",
    "COTE D'IVOIRE": "CIV",
    "CURACAO": "CUW",
    "CZECH REPUBLIC": "CZE",
    "DEMOCRATIC REPUBLIC OF THE CONGO": "COD",
    "DOMINICAN REPUBLIC": "DOM",
    "FALKLAND ISLANDS (ISLAS MALVINAS)": "FLK",
    "FAROE ISLANDS": "FRO",
    "FRENCH POLYNESIA": "PYF",
    "FRENCH SOUTHERN AND ANTARCTIC LANDS": "ATF",
    "GAZA STRIP ADMINISTERED BY ISRAEL": "PSE",
    "GIBRALTAR": "GIB",
    "HEARD AND MCDONALD ISLANDS": "HMD",
    "KOREA, NORTH": "PRK",
    "KOREA, SOUTH": "KOR",
    "MACAU": "MAC",
    "MARSHALL ISLANDS": "MHL",
    "MAYOTTE": "MYT",
    "NAOERO": "NRU",   # the name the 2026 files give code 6862 (the files of 2024 and 2025 say NAURU, which the atlas's list matches by name)
    "PITCAIRN ISLANDS": "PCN",
    "SAO TOME AND PRINCIPE": "STP",
    "ST HELENA": "SHN",
    "ST LUCIA": "LCA",
    "ST VINCENT AND THE GRENADINES": "VCT",
    "TOKELAU": "TKL",
    "TURKS AND CAICOS ISLANDS": "TCA",
    "VATICAN CITY": "VAT",
    "VIRGIN ISLANDS OF THE UNITED STATES": "VIR",
    "WALLIS AND FUTUNA": "WLF",
    "WEST BANK ADMINISTERED BY ISRAEL": "PSE",
    "NORTHERN MARIANA ISLANDS": "MNP",
}

# the Bureau's name -> the note of a code that names no country or place of the atlas
NOT_A_COUNTRY = {
    "UNIDENTIFIED COUNTRIES": "aggregate: the Bureau's code for destinations it could not identify",
    "INTERNATIONAL ORGANIZATIONS": "aggregate: the Bureau's code for international organizations",
    "PUERTO TO US": "area: the Bureau's name reads Puerto to US; no country",
    "GUADELOUPE": "no atlas country: an overseas department of France without an entry of its own in the atlas's list",
    "MARTINIQUE": "no atlas country: an overseas department of France without an entry of its own in the atlas's list",
    "FRENCH GUIANA": "no atlas country: an overseas department of France without an entry of its own in the atlas's list",
    "REUNION": "no atlas country: an overseas department of France without an entry of its own in the atlas's list",
    "SVALBARD, JAN MAYEN ISLAND": "no atlas country: a territory of Norway without an entry of its own in the atlas's list",
    "US MINOR OUTLYING ISLANDS": "no atlas country: territories of the United States without an entry of their own in the atlas's list",
}


def norm(text):
    """A name written the way a match is made: lower case, letters and digits only, one space between words."""
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def parse_countries(text):
    """[(code, name)] of the lines of COUNTRY.txt: the code at positions 1-4 and the name at 12-61. A line shorter than five characters is blank."""
    out = []
    for line in text.splitlines():
        if len(line.strip()) >= 5:
            out.append((line[0:4], line[11:61].strip()))
    return out


def union(*lists):
    """[(code, name)] of several lists of the file COUNTRY.txt (the export file and the import file list a few different codes: the territories of
    the United States are origins of imports and no destination of exports, and the other way round), sorted by code. A code is in the table once and
    keeps its name; a code that two lists give under two names is an error."""
    names = {}
    for rows in lists:
        for code, name in rows:
            if names.setdefault(code, name) != name:
                raise ValueError(f"the code {code} has two names: {names[code]} and {name}")
    return sorted(names.items())


def atlas_names(root=ROOT):
    """{normalised name: ISO3} of the atlas's countries and places."""
    out = {}
    for name in ("index.json", "places.json"):
        with open(os.path.join(root, "data", "countries", name), encoding="utf-8") as f:
            for c in json.load(f):
                out[norm(c["name"])] = c["c"]
    return out


def build(rows, root=ROOT):
    """[{code, name, iso3, note}] sorted by code, one for each code of COUNTRY.txt. The note is empty for a name matched as it stands, and says
    what the code is where it is matched by the table of exceptions or names no country."""
    names = atlas_names(root)
    atlas_codes = set(names.values())
    out, seen = [], set()
    for code, name in rows:
        if code in seen:
            raise ValueError(f"the code {code} is listed twice in the file")
        seen.add(code)
        if name in NOT_A_COUNTRY:
            out.append({"code": code, "name": name, "iso3": "", "note": NOT_A_COUNTRY[name]})
        elif name in EXCEPTIONS:
            iso = EXCEPTIONS[name]
            if iso not in atlas_codes:
                raise ValueError(f"{name}: {iso} is not a country or a place of the atlas")
            out.append({"code": code, "name": name, "iso3": iso, "note": "named differently by the atlas: listed by hand"})
        elif norm(name) in names:
            out.append({"code": code, "name": name, "iso3": names[norm(name)], "note": ""})
        else:
            raise ValueError(f"{code} {name}: neither matched by name nor in the table of exceptions: add it to EXCEPTIONS or to NOT_A_COUNTRY")
    return sorted(out, key=lambda r: r["code"])


def write(table, path=TABLE):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(table)


def read(path=TABLE):
    """The tracked table: [{code, name, iso3, note}]."""
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def iso3_of(code, table=None):
    """The atlas's code of a Census country code, or None (an aggregate, an area, no atlas country, or a code the table does not list)."""
    for r in table if table is not None else read():
        if r["code"] == code:
            return r["iso3"] or None
    return None


def codes_of(iso3, table=None):
    """The Census codes that the atlas names with this ISO3 (two codes for Palestine: the West Bank and the Gaza Strip)."""
    return sorted(r["code"] for r in (table if table is not None else read()) if r["iso3"] == iso3)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--countries", required=True, help="COUNTRY.txt of a monthly ZIP")
    ap.add_argument("--out", default=TABLE)
    args = ap.parse_args(argv)
    with open(args.countries, encoding="latin-1") as f:
        rows = parse_countries(f.read())
    table = build(rows)
    write(table, args.out)
    matched = sum(1 for r in table if r["iso3"])
    print(f"{len(table)} codes, {matched} matched to an atlas country or place, {len(table) - matched} listed with a note: {os.path.relpath(args.out, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
