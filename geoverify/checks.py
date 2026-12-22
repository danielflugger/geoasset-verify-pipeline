"""The four checks. Each returns (did it run, flag or None).

A check that lacks the data to decide does not run. It never passes by default.
"""
from __future__ import annotations

from dataclasses import dataclass

from .address import parse
from .index import ParcelIndex
from .models import Claim, Flag, Parcel, Severity

Outcome = tuple[bool, Flag | None]
SKIPPED: Outcome = (False, None)
PASSED: Outcome = (True, None)


@dataclass(frozen=True)
class Limits:
    """Each lower limit is the smallest round number that flags no more than 10%
    of real filings in the tuning half of the data (evals/run.py --tune)."""
    distance_medium_m: float = 35
    distance_high_m: float = 200
    size_medium: float = 0.25
    size_condo: float = 0.50
    size_high: float = 0.50
    year_gap: int = 20


def check_address(claim: Claim, parcel: Parcel, index: ParcelIndex, limits: Limits) -> Outcome:
    claimed, recorded = parse(claim.address), parse(parcel.address)
    if not claimed or not recorded:
        return SKIPPED
    if claimed.overlaps(recorded):
        return PASSED
    others = index.by_address(claim.address)
    if not others:
        # PLUTO lists one address per lot, and a corner building has several.
        # An address the city doesn't list is unknown, not wrong.
        return SKIPPED
    return True, Flag("address", Severity.HIGH,
                      f"This address belongs to lot {others[0].bbl}, not {parcel.bbl}",
                      claim.address, parcel.address)


def check_location(claim: Claim, parcel: Parcel, index: ParcelIndex, limits: Limits) -> Outcome:
    if claim.lat is None or claim.lon is None:
        return SKIPPED
    metres = index.distance_m(parcel, claim.lat, claim.lon)
    if metres is None:
        return SKIPPED
    if metres == 0:
        return PASSED
    point = f"{claim.lat:.6f},{claim.lon:.6f}"
    # In Manhattan the wrong building is often under 10 m away, so a distance
    # limit alone misses it. Standing on another lot's building settles it.
    other = index.at(claim.lat, claim.lon)
    if other:
        return True, Flag("location", Severity.HIGH,
                          f"The point is on a building on lot {other.bbl}, {metres:.0f} m away",
                          point, parcel.bbl)
    if metres <= limits.distance_medium_m:
        return PASSED
    severity = Severity.HIGH if metres > limits.distance_high_m else Severity.MEDIUM
    return True, Flag("location", severity,
                      f"The point is {metres:.0f} m from the nearest building on this lot",
                      point, parcel.bbl)


def check_size(claim: Claim, parcel: Parcel, index: ParcelIndex, limits: Limits) -> Outcome:
    claimed, recorded = claim.building_sqft, parcel.building_sqft
    if not claimed or not recorded or parcel.size_is_estimate:
        return SKIPPED
    if parcel.num_buildings != 1 or claim.lots > 1:
        return SKIPPED  # the two figures would cover different buildings
    gap = (claimed - recorded) / recorded
    # For condos the city counts the units but not the shared space, so an
    # honest claim usually looks larger.
    if abs(gap) <= (limits.size_condo if parcel.is_condo else limits.size_medium):
        return PASSED
    severity = Severity.HIGH if abs(gap) > limits.size_high else Severity.MEDIUM
    word = "larger" if gap > 0 else "smaller"
    return True, Flag("size", severity, f"The claimed size is {abs(gap):.0%} {word} than the city's",
                      claimed, recorded)


def check_year(claim: Claim, parcel: Parcel, index: ParcelIndex, limits: Limits) -> Outcome:
    if not claim.year_built or not parcel.year_built or (parcel.num_buildings or 1) > 1 or claim.lots > 1:
        return SKIPPED
    gap = abs(claim.year_built - parcel.year_built)
    if gap <= limits.year_gap:
        return PASSED
    return True, Flag("year", Severity.MEDIUM, f"The year built differs by {gap} years",
                      claim.year_built, parcel.year_built)


CHECKS = {
    "address": check_address,
    "location": check_location,
    "size": check_size,
    "year": check_year,
}
