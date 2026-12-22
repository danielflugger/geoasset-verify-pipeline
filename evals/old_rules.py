"""The rules this project started with, kept as the baseline to beat.

Fixed limits from the first version: 5% on size, 50 m to the lot's map point.
"""
from geoverify.index import M_PER_DEG_LAT, M_PER_DEG_LON, ParcelIndex
from geoverify.models import Claim


def flagged(claim: Claim, index: ParcelIndex) -> bool:
    lot = index.by_bbl.get(claim.bbl)
    if lot is None:
        return False
    if claim.building_sqft and lot.building_sqft:
        if abs(claim.building_sqft - lot.building_sqft) / claim.building_sqft >= 0.05:
            return True
    if None in (claim.lat, claim.lon, lot.lat, lot.lon):
        return False
    north = (claim.lat - lot.lat) * M_PER_DEG_LAT
    east = (claim.lon - lot.lon) * M_PER_DEG_LON
    return (north**2 + east**2) ** 0.5 >= 50
