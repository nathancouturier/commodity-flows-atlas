"""
Fetch the two external inputs of build_commodities.py that are not in raw/ and cache the extracted tables. Each is read by itself: when the
uranium page fails the FAOSTAT files are still read, and the other way round.

    .venv/bin/python -I pipeline/commodities/fetch_external.py [--only faostat|crops|wna] [--wna-html FILE] [--fao-csv FILE] [--fert-csv FILE]

Exits 1, with the reason of each source that failed on the last line of stderr. The monthly job runs it once for each source (--only faostat,
--only wna) and records each by itself (pipeline/annual/update_annual.py).

Outputs (small, committed):
  pipeline/cache/wna_uranium.json            World Nuclear Association, mine production by country (tU) from 2015, with the date the page gives for
                                             itself, the day it was read and, for each country, the years whose figure is an estimate
  pipeline/cache/faostat_cocoa_production.csv  FAOSTAT QCL, cocoa beans (item 661), production (t)
  pipeline/cache/faostat_eu_crops.csv        FAOSTAT QCL (CC BY 4.0), production (element 5510, t) of wheat, maize, rice, soya beans, rape or colza
                                             seed and sugar beet for the 27 member states of the European Union, the FAOSTAT aggregate
                                             "European Union (27)" and the World, from 2015: only what the member-state tables use
                                             (the same bulk file as the cocoa cache: one download)
  pipeline/cache/faostat_fertilizer_production.csv  FAOSTAT Fertilizers by Product (RFB), urea (item 4001) and
                                               potassium chloride (item 4016), production in tonnes of product, from 2015

Without arguments the files are downloaded (one request each):
  WNA     https://world-nuclear.org/information-library/nuclear-fuel-cycle/mining-of-uranium/world-uranium-mining-production
          and the three small files that this page loads to draw its chart of production by country, public and without a key, from
          https://hub.world-nuclear.info (the page updated on 8 December 2026 has no table any more)
  FAOSTAT https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip
  FAOSTAT https://bulks-faostat.fao.org/production/Inputs_FertilizersProduct_E_All_Data_(Normalized).zip
(the FAOSTAT JSON API at fenixservices.fao.org returned HTTP 521 when this was written, so the bulk file is used.)
Downloaded data is only ever parsed as text/CSV, never executed.
"""
import argparse
import csv
import html
import io
import json
import os
import re
import sys
import tempfile
import traceback
import zipfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from common import cite, fetch  # noqa: E402  (the shared downloader: retries, type checks, a truthful User-Agent; the facts a citation is built from)
CACHE = os.path.join(HERE, "..", "cache")
WNA_URL = "https://world-nuclear.org/information-library/nuclear-fuel-cycle/mining-of-uranium/world-uranium-mining-production"
# the chart of that page that holds the production by country, the address its citation gives, and where the page loads its data from
WNA_CHART = "uranium-production-by-country"
WNA_CHART_URL = "https://world-nuclear.org/information-library/charts/" + WNA_CHART
WNA_HUB = "https://hub.world-nuclear.info"
WNA_FROM = 2015
WNA_WORLD = "World total tU"
FAO_URL = "https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip"
FERT_URL = "https://bulks-faostat.fao.org/production/Inputs_FertilizersProduct_E_All_Data_(Normalized).zip"
FERT_ITEMS = {"4001": "urea", "4016": "potassium chloride"}
# FAOSTAT QCL items of the EU member-state tables and their M49 codes (FAOSTAT writes them with a leading quote)
CROP_ITEMS = {"15": "Wheat", "56": "Maize (corn)", "27": "Rice", "236": "Soya beans", "270": "Rape or colza seed", "157": "Sugar beet"}
CROPS_FROM = 2015
EU_M49 = {"040": "AUT", "056": "BEL", "100": "BGR", "191": "HRV", "196": "CYP", "203": "CZE", "208": "DNK", "233": "EST", "246": "FIN",
          "250": "FRA", "276": "DEU", "300": "GRC", "348": "HUN", "372": "IRL", "380": "ITA", "428": "LVA", "440": "LTU", "442": "LUX",
          "470": "MLT", "528": "NLD", "616": "POL", "620": "PRT", "642": "ROU", "703": "SVK", "705": "SVN", "724": "ESP", "752": "SWE"}
EU_AGG = {"001": "World", "097": "European Union (27)"}


def get(url, kind="zip", headers_out=None):
    """The bytes of ``url``, downloaded through common/fetch.py (an HTML error page is never taken for a zip). ``headers_out`` receives the headers of the answer."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "download")
        fetch.download(url, path, kind=kind, min_bytes=1000, timeout=(20, 300), headers_out=headers_out)
        with open(path, "rb") as fh:
            return fh.read()


def last_modified(headers):
    """The day (ISO) of the Last-Modified header of an answer, or None when it has none or cannot be read: the citation that the FAO's terms ask for names the year of last update
    (common/cite.py), and a header that is missing records nothing and fails nothing."""
    value = next((v for k, v in (headers or {}).items() if str(k).lower() == "last-modified"), None)
    d = cite.http_day(value)
    return d.isoformat() if d else None


def num(s):
    s = s.strip().replace(",", "")
    return float(s) if re.fullmatch(r"\d+(\.\d+)?", s) else None


def parse_wna(text):
    """The table of production by country of the page: {"years", "rows": {country: values}, "estimates": {country: years}}. The page updated on
    8 December 2026 has none any more."""
    i = text.find("<table")
    if i < 0:
        raise ValueError(f"the uranium page has no table and no chart \"{WNA_CHART}\": the production by country cannot be read")
    rows = []
    for tr in re.findall(r"<tr.*?</tr>", text[i:text.find("</table>", i)], flags=re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S)]
        if cells:
            rows.append(cells)
    head = rows[0] if rows else []
    if head[:1] != ["Country"] or not head[-1].isdigit():
        raise ValueError(f"the first table of the uranium page is not the production by country: it opens with {head}")
    years = [int(y) for y in head[1:]]
    out = {"years": years, "rows": {}, "estimates": {}}
    for name, *cells in rows[1:]:
        vals = [num(c) for c in cells]
        if name.startswith("World total tU") and not name.startswith("World total tU3O8"):
            out["rows"][WNA_WORLD] = vals
        elif name.startswith("World total") or name.startswith("%"):
            continue
        else:
            country = name.replace("(est.)", "").strip()
            out["rows"][country] = vals
            if country != name:
                out["estimates"][country] = years
    return out


def parse_chart(chart, data):
    """The same, from the file that describes the chart and the file of its data, with what the publisher's citation of the chart is made of. The
    chart's line "Other countries" is left out: it is the sum of small producers that have lines of their own since 2016."""
    if data["shortUnit"] != "tU" or data["timeType"] != "year":
        raise ValueError(f"the data of the uranium chart are not tonnes of uranium by year: {data['shortUnit']} by {data['timeType']}")
    values = {k: dict(v) for k, v in data["values"].items()}
    years = list(range(WNA_FROM, max(values["world"]) + 1))
    out = {"years": years, "rows": {}, "estimates": {}}
    for e in data["entities"]:
        vals = [values.get(e["key"], {}).get(y) for y in years]
        if e["kind"] in ("country", "world") and any(vals):
            name = WNA_WORLD if e["kind"] == "world" else e["name"]
            out["rows"][name] = vals
            estimated = [y for y in data["estimates"].get(e["key"], []) if y in years]
            if estimated:
                out["estimates"][name] = estimated
    # what the publisher says of the figures of the last year, in its words (the first paragraph of its notes: the others are references)
    said = [t for t in re.split(r"(?<=\.)\s+", (chart.get("aboutNotes") or "").split("\n\n")[0]) if str(years[-1]) in t]
    return {**out, "said": " ".join(said) or None,
            "chart": {"title": chart["title"], "url": WNA_CHART_URL, "data": chart["source"], "date": data["dataAsOf"]}}


def wna_chart():
    """What the page itself loads to draw the chart: the chart's file names its data, and the file of the latest publication says where they are."""
    try:
        chart = fetch.get_json(f"{WNA_HUB}/charts/{WNA_CHART}.json")
        build = fetch.get_json(f"{WNA_HUB}/data/live.json")["build"]
        address = "/".join(["data", str(build), "indicators", *map(str, chart["indicators"])])
        if not re.fullmatch(r"data/\w+/indicators/\d+", address):
            raise ValueError(f"the uranium chart does not name one file of data: {address}")
        return parse_chart(chart, fetch.get_json(f"{WNA_HUB}/{address}.json"))
    except (KeyError, TypeError, AttributeError) as e:
        raise ValueError(f"the files of the uranium chart no longer have the layout that this reader knows: {e!r}") from e


def uranium(page=None):
    """The World Nuclear Association's production by country -> wna_uranium.json. ``page``: the page saved by hand."""
    if page:
        with open(page, encoding="utf-8") as f:
            text = f.read()
    else:
        text = fetch.get_text(WNA_URL)
    w = wna_chart() if re.search(rf"data-wna-chart=[\"']{WNA_CHART}[\"'?]", text) else parse_wna(text)
    last = {name: vals[-1] for name, vals in w["rows"].items()}
    world = last.pop(WNA_WORLD, None)
    if not last.get("Kazakhstan") or not world:
        raise ValueError(f"Kazakhstan or the world total is missing from the uranium production of {w['years'][-1]}")
    if abs(sum(v or 0 for v in last.values()) - world) > 0.1 * world:
        raise ValueError(f"the countries' uranium production of {w['years'][-1]} does not add up to the world total")
    m = re.search(r"Updated\s+\w+,\s+(\d+ \w+ \d{4})", text)
    w.update(updated=m.group(1) if m else None, read=datetime.now(timezone.utc).date().isoformat())
    with open(os.path.join(CACHE, "wna_uranium.json"), "w", encoding="utf-8") as f:
        json.dump(w, f, indent=1, ensure_ascii=False)
    print("wna rows:", len(w["rows"]), "years", w["years"][0], "-", w["years"][-1])


def fertilizer(fert_csv=None, seen=None):
    if fert_csv:
        f = open(fert_csv, encoding="utf-8", newline="")
    else:
        headers = {}
        z = zipfile.ZipFile(io.BytesIO(get(FERT_URL, headers_out=headers)))
        if last_modified(headers) and seen is not None:
            seen["faostat-rfb"] = last_modified(headers)
        name = [n for n in z.namelist() if n.endswith("Normalized).csv")][0]
        f = io.TextIOWrapper(z.open(name), encoding="utf-8", newline="")
    out = []
    for r in csv.DictReader(f):
        if r["Item Code"] in FERT_ITEMS and r["Element"] == "Production" and int(r["Year"]) >= 2015 and r["Value"].strip():
            out.append([r["Area Code (M49)"].lstrip("'"), r["Area"], r["Item Code"], r["Year"], r["Value"], r["Flag"]])
    assert any(x[2] == "4001" for x in out) and any(x[2] == "4016" for x in out), "urea or potassium chloride production missing"
    with open(os.path.join(CACHE, "faostat_fertilizer_production.csv"), "w", newline="", encoding="utf-8") as g:
        wr = csv.writer(g)
        wr.writerow(["m49", "area", "item", "year", "value_t", "flag"])
        wr.writerows(out)
    print("faostat fertilizer rows:", len(out))


def faostat(crops_only=False, fao_csv=None, fert_csv=None):
    """The FAO's two bulk files -> the crop caches and, without ``crops_only``, the fertiliser cache."""
    seen = {}  # registry id -> the day of the Last-Modified header of the file downloaded
    if fao_csv:
        f = open(fao_csv, encoding="utf-8", newline="")
    else:
        headers = {}
        z = zipfile.ZipFile(io.BytesIO(get(FAO_URL, headers_out=headers)))
        if last_modified(headers):
            seen["faostat"] = last_modified(headers)
        name = [n for n in z.namelist() if n.endswith("Normalized).csv")][0]
        f = io.TextIOWrapper(z.open(name), encoding="utf-8", newline="")
    rd = csv.DictReader(f)
    out, crops = [], []
    for r in rd:
        if r["Item Code"] == "661" and r["Element"] == "Production" and int(r["Year"]) >= 2020:
            out.append([r["Area Code (M49)"].lstrip("'"), r["Area"], r["Year"], r["Value"], r["Flag"]])
        m49 = r["Area Code (M49)"].lstrip("'")
        if r["Item Code"] in CROP_ITEMS and r["Element Code"] == "5510" and int(r["Year"]) >= CROPS_FROM and (m49 in EU_M49 or m49 in EU_AGG) and r["Value"].strip():
            crops.append([m49, r["Area"], r["Item Code"], r["Year"], r["Value"], r["Flag"]])
    assert {x[0] for x in crops} >= set(EU_M49) | set(EU_AGG), "an EU member state or the world is missing from the crop production file"
    with open(os.path.join(CACHE, "faostat_cocoa_production.csv"), "w", newline="", encoding="utf-8") as g:
        wr = csv.writer(g)
        wr.writerow(["m49", "area", "year", "value_t", "flag"])
        wr.writerows(out)
    print("faostat cocoa rows:", len(out))

    with open(os.path.join(CACHE, "faostat_eu_crops.csv"), "w", newline="", encoding="utf-8") as g:
        wr = csv.writer(g)
        wr.writerow(["m49", "area", "item", "year", "value_t", "flag"])
        wr.writerows(crops)
    print("faostat EU crop rows:", len(crops))

    if not crops_only:
        fertilizer(fert_csv, seen)
    # the job that ran this script records it with the download (state.fao_updated of the status entry); no header, nothing to record
    print(cite.RECORD_MARK, json.dumps(seen, sort_keys=True))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["faostat", "crops", "wna"],
                    help="faostat: the FAO's two files; crops: only the FAOSTAT crop caches (cocoa and the EU member-state crops), no other download; wna: the uranium production")
    ap.add_argument("--wna-html", help="the uranium page saved by hand (the data of its chart are still downloaded)")
    ap.add_argument("--fao-csv", help="extracted Production_Crops_Livestock_E_All_Data_(Normalized).csv")
    ap.add_argument("--fert-csv", help="extracted Inputs_FertilizersProduct_E_All_Data_(Normalized).csv")
    a = ap.parse_args()
    os.makedirs(CACHE, exist_ok=True)

    parts = {"wna": lambda: uranium(a.wna_html), "faostat": lambda: faostat(a.only == "crops", a.fao_csv, a.fert_csv)}
    wanted = {None: ("wna", "faostat"), "crops": ("faostat",)}.get(a.only, (a.only,))
    failed = []
    for name in wanted:
        try:
            parts[name]()
        except Exception as e:  # noqa: BLE001  (a source that fails does not hold back the other)
            traceback.print_exc()
            failed.append(f"{name}: {type(e).__name__}: {e}")
    if failed:
        sys.exit("; ".join(failed))


if __name__ == "__main__":
    main()
