"""Read claims (CSV or JSON Lines) and parcels (JSON Lines with GeoJSON shapes)."""
from __future__ import annotations

import csv
import json
from collections.abc import Iterator
from dataclasses import fields
from pathlib import Path

from shapely.geometry import shape

from .models import Claim, Parcel

_FLOATS = {"lat", "lon", "building_sqft"}
_INTS = {"year_built", "num_buildings", "lots"}


def read_claims(path: str | Path) -> Iterator[Claim]:
    for row in _rows(Path(path)):
        yield Claim(**_typed(row, Claim))


def read_parcels(path: str | Path) -> Iterator[Parcel]:
    for row in _rows(Path(path)):
        values = _typed(row, Parcel)
        if values.get("shape"):
            values["shape"] = shape(values["shape"])
        yield Parcel(**values)


def _rows(path: Path) -> Iterator[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        if path.suffix == ".csv":
            yield from csv.DictReader(f)
        else:
            yield from (json.loads(line) for line in f if line.strip())


def _typed(row: dict, model: type) -> dict:
    """Known fields only, blanks as None, numbers as numbers.

    A number that can't be read is kept as it is, so that record comes out as a
    processing error instead of stopping the file.
    """
    out = {}
    for f in fields(model):
        value = row.get(f.name)
        if value is None or value == "":
            continue
        try:
            if f.name in _FLOATS:
                value = float(value)
            elif f.name in _INTS:
                value = int(float(value))
        except ValueError:
            pass
        out[f.name] = value
    return out
