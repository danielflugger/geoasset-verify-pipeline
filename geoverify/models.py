"""Records that go in (Claim, Parcel) and the result that comes out."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

from shapely.geometry.base import BaseGeometry


class Status(str, Enum):
    VERIFIED = "verified"
    DISCREPANCY = "discrepancy_flagged"
    INSUFFICIENT = "insufficient_data"
    ERROR = "processing_error"


class Severity(str, Enum):
    MEDIUM = "medium"
    HIGH = "high"


@dataclass(frozen=True)
class Claim:
    """What a document or owner says about a property. Anything may be missing."""
    id: str
    address: str | None = None
    bbl: str | None = None
    lat: float | None = None
    lon: float | None = None
    building_sqft: float | None = None
    year_built: int | None = None
    lots: int = 1  # how many tax lots the record covers


@dataclass(frozen=True)
class Parcel:
    """What the city's tax lot data says."""
    bbl: str
    address: str | None = None
    lat: float | None = None
    lon: float | None = None
    building_sqft: float | None = None
    year_built: int | None = None
    num_buildings: int | None = None
    size_is_estimate: bool = False  # PLUTO AreaSource 5: a rough guess by the city
    shape: BaseGeometry | None = field(default=None, compare=False, repr=False)  # building footprints, lon/lat

    @property
    def is_condo(self) -> bool:
        return self.bbl[6:8] == "75"  # the city's lot numbers for whole condo buildings


@dataclass(frozen=True)
class Flag:
    check: str
    severity: Severity
    reason: str
    claimed: Any = None
    recorded: Any = None


@dataclass(frozen=True)
class Result:
    claim_id: str
    status: Status
    bbl: str | None = None
    matched_by: str | None = None
    checks_run: tuple[str, ...] = ()
    flags: tuple[Flag, ...] = ()
    note: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)
