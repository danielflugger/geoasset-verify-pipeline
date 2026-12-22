"""Download the Manhattan data from NYC Open Data into data/raw/ (about 30 MB).

    python scripts/fetch_nyc.py [--year 2025]

Writes claims.jsonl (what building owners reported under Local Law 84) and
parcels.jsonl (the city's tax lots, with building outlines).
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from shapely import set_precision, unary_union
from shapely.geometry import mapping, shape

API = "https://data.cityofnewyork.us/resource"
OUT = Path(__file__).resolve().parent.parent / "data" / "raw"
PAGE = 10_000


def rows(dataset: str, select: str, where: str) -> list[dict]:
    out: list[dict] = []
    while True:
        query = urlencode({"$select": select, "$where": where, "$order": ":id",
                           "$limit": PAGE, "$offset": len(out)})
        with urlopen(f"{API}/{dataset}.json?{query}", timeout=120) as response:
            page = json.load(response)
        out += page
        if len(page) < PAGE:
            return out


def number(text: str | None) -> float | None:
    """Positive numbers only: these datasets write 0 or 'Not Available' for unknown."""
    try:
        value = float((text or "").replace(",", ""))
    except ValueError:
        return None
    return value if value > 0 else None


def whole(text: str | None) -> int | None:
    value = number(text)
    return int(value) if value else None


def fetch_lots() -> list[dict]:
    return rows("64uk-42ks", "bbl,address,latitude,longitude,bldgarea,areasource,yearbuilt,"
                             "numbldgs,version", "borough='MN'")


def fetch_buildings() -> list[dict]:
    return rows("5zhs-2jue", "mappluto_bbl,base_bbl,the_geom", "starts_with(base_bbl,'1')")


def fetch_filings(year: str) -> list[dict]:
    return rows("5zyy-y8am", "property_id,nyc_borough_block_and_lot,address_1,year_built,"
                             "number_of_buildings,property_gfa_self_reported,latitude,longitude",
                f"borough='MANHATTAN' AND report_year='{year}'")


def to_parcels(lots: list[dict], buildings: list[dict]) -> list[dict]:
    outlines = defaultdict(list)
    for b in buildings:
        if b.get("the_geom"):
            outlines[b.get("mappluto_bbl") or b["base_bbl"]].append(shape(b["the_geom"]))
    parcels = []
    for lot in lots:
        bbl = str(int(float(lot["bbl"])))
        outline = outlines.get(bbl)
        parcels.append({
            "bbl": bbl,
            "address": lot.get("address"),
            "lat": number(lot.get("latitude")),
            "lon": float(lot["longitude"]) if lot.get("longitude") else None,
            "building_sqft": number(lot.get("bldgarea")),
            "year_built": whole(lot.get("yearbuilt")),
            "num_buildings": int(float(lot.get("numbldgs") or 0)),
            "size_is_estimate": lot.get("areasource") == "5",
            # 6 decimals is about 10 cm
            "shape": mapping(set_precision(unary_union(outline), 1e-6)) if outline else None,
        })
    return parcels


def to_claims(filings: list[dict]) -> list[dict]:
    claims = []
    for f in filings:
        # A filing can cover several lots; the first is the one it is filed under.
        bbls = re.findall(r"\b1\d{9}\b", f.get("nyc_borough_block_and_lot", "").replace("-", ""))
        claims.append({
            "id": f["property_id"],
            "address": f.get("address_1"),
            "bbl": bbls[0] if bbls else None,
            "lat": number(f.get("latitude")),
            "lon": float(f["longitude"]) if f.get("longitude") else None,
            "building_sqft": number(f.get("property_gfa_self_reported")),
            "year_built": whole(f.get("year_built")),
            "lots": len(set(bbls)),
            "buildings": whole(f.get("number_of_buildings")),
        })
    return claims


def write(name: str, records: list[dict]) -> None:
    with (OUT / name).open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record) + "\n")
    print(f"{name}: {len(records):,}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", default="2025", help="energy report year")
    year = parser.parse_args().year
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        lots, buildings, filings = (pool.submit(fetch_lots), pool.submit(fetch_buildings),
                                    pool.submit(fetch_filings, year))
        lots, buildings, filings = lots.result(), buildings.result(), filings.result()
    write("parcels.jsonl", to_parcels(lots, buildings))
    write("claims.jsonl", to_claims(filings))
    source = {"fetched": date.today().isoformat(), "pluto_version": lots[0].get("version"),
              "energy_report_year": year, "building_outlines": len(buildings)}
    (OUT / "source.json").write_text(json.dumps(source, indent=2) + "\n")
    print(source)


if __name__ == "__main__":
    main()
