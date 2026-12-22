"""Find the lot a claim is about, run the checks, and decide the status."""
from __future__ import annotations

import logging

from .checks import CHECKS, Limits
from .index import ParcelIndex
from .models import Claim, Parcel, Result, Status

log = logging.getLogger(__name__)


def verify(claim: Claim, index: ParcelIndex, limits: Limits = Limits()) -> Result:
    try:
        return _verify(claim, index, limits)
    except Exception as e:  # one bad record must not stop a batch
        log.exception("claim %s failed", claim.id)
        return Result(claim.id, Status.ERROR, note=f"{type(e).__name__}: {e}")


def _verify(claim: Claim, index: ParcelIndex, limits: Limits) -> Result:
    parcel, how = find_parcel(claim, index)
    if parcel is None:
        return Result(claim.id, Status.INSUFFICIENT, note=how)

    ran, flags = [], []
    for name, check in CHECKS.items():
        if name == how:
            continue  # the lot was found this way, so it would agree with itself
        did_run, flag = check(claim, parcel, index, limits)
        if did_run:
            ran.append(name)
        if flag:
            flags.append(flag)

    if flags:
        status, note = Status.DISCREPANCY, None
    elif len(ran) >= 2 and {"address", "location"} & set(ran):
        status, note = Status.VERIFIED, None
    else:
        status = Status.INSUFFICIENT
        note = "Needs two checks, one of them address or location, to call it verified"
    return Result(claim.id, status, parcel.bbl, how, tuple(ran), tuple(flags), note)


def find_parcel(claim: Claim, index: ParcelIndex) -> tuple[Parcel | None, str]:
    """The parcel and how it was found, or None and the reason."""
    if claim.bbl:
        parcel = index.by_bbl.get(claim.bbl)
        return (parcel, "bbl") if parcel else (None, f"Lot {claim.bbl} is not in the city data")
    matches = index.by_address(claim.address)
    if len(matches) == 1:
        return matches[0], "address"
    if len(matches) > 1:
        return None, f"The address matches {len(matches)} lots"
    if claim.lat is not None and claim.lon is not None:
        if parcel := index.at(claim.lat, claim.lon):
            return parcel, "location"
    return None, "No lot number, known address or building location to match on"
