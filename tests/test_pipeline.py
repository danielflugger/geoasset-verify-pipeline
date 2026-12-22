"""Three made-up neighbours on one block, about 8 m wide each, like real row houses."""
from dataclasses import replace

import pytest
from shapely.geometry import box

from geoverify.index import M_PER_DEG_LAT, M_PER_DEG_LON, ParcelIndex
from geoverify.models import Claim, Parcel, Severity, Status
from geoverify.pipeline import verify

LAT, LON = 40.75, -73.98


def at(east_m, north_m):
    return LAT + north_m / M_PER_DEG_LAT, LON + east_m / M_PER_DEG_LON


def house(n, number):
    south, west = at(n * 8, 0)
    north, east = at(n * 8 + 8, 20)
    return Parcel(bbl=f"100001000{n}", address=f"{number} EAST 10 STREET", building_sqft=5000,
                  year_built=1910, num_buildings=1, shape=box(west, south, east, north))


INDEX = ParcelIndex([house(1, 10), house(2, 12), house(3, 14)])
GOOD = Claim("c", "12 East 10th Street", "1000010002", *at(20, 10), 5100, 1912)


def only_flag(claim):
    result = verify(claim, INDEX)
    assert result.status is Status.DISCREPANCY
    assert len(result.flags) == 1
    return result.flags[0]


def test_matching_claim_is_verified():
    result = verify(GOOD, INDEX)
    assert result.status is Status.VERIFIED
    assert result.checks_run == ("address", "location", "size", "year")


def test_point_on_the_house_next_door_is_flagged():
    # 4 m past the wall: any distance limit loose enough for real data misses this.
    lat, lon = at(28, 10)
    flag = only_flag(replace(GOOD, lat=lat, lon=lon))
    assert flag.check == "location" and "1000010003" in flag.reason


def test_point_on_the_pavement_is_fine():
    lat, lon = at(20, -5)
    assert verify(replace(GOOD, lat=lat, lon=lon), INDEX).status is Status.VERIFIED


@pytest.mark.parametrize("north, severity", [(-60, Severity.MEDIUM), (-300, Severity.HIGH)])
def test_far_point_is_flagged(north, severity):
    lat, lon = at(20, north)
    assert only_flag(replace(GOOD, lat=lat, lon=lon)).severity is severity


def test_address_of_another_lot_is_flagged():
    assert only_flag(replace(GOOD, address="14 East 10th Street")).check == "address"


def test_unlisted_address_is_unknown_not_wrong():
    result = verify(replace(GOOD, address="1 University Place"), INDEX)
    assert result.status is Status.VERIFIED
    assert "address" not in result.checks_run


@pytest.mark.parametrize("sqft, severity", [(6500, Severity.MEDIUM), (9000, Severity.HIGH)])
def test_wrong_size_is_flagged(sqft, severity):
    assert only_flag(replace(GOOD, building_sqft=sqft)).severity is severity


def test_small_year_gap_passes_and_a_large_one_is_flagged():
    assert verify(replace(GOOD, year_built=1925), INDEX).status is Status.VERIFIED
    assert only_flag(replace(GOOD, year_built=1960)).check == "year"


@pytest.mark.parametrize("change", [{"size_is_estimate": True}, {"num_buildings": 3}])
def test_size_is_not_judged_against_a_figure_that_cannot_support_it(change):
    index = ParcelIndex([replace(house(2, 12), **change)])
    assert "size" not in verify(replace(GOOD, building_sqft=9000), index).checks_run


def test_condo_sizes_get_more_room():
    condo = replace(house(2, 12), bbl="1000017502")
    claim = replace(GOOD, bbl="1000017502", building_sqft=7000)
    assert "size" in verify(claim, ParcelIndex([condo])).checks_run
    assert not verify(claim, ParcelIndex([condo])).flags


def test_size_is_not_judged_when_the_record_covers_several_lots():
    assert "size" not in verify(replace(GOOD, building_sqft=9000, lots=2), INDEX).checks_run


def test_claim_without_lot_number_is_matched_by_address():
    result = verify(replace(GOOD, bbl=None), INDEX)
    assert (result.matched_by, result.bbl) == ("address", "1000010002")
    assert "address" not in result.checks_run


@pytest.mark.parametrize("claim", [
    Claim("empty"),
    Claim("unknown lot", bbl="1999999999"),
    Claim("size alone proves little", bbl="1000010002", building_sqft=5000),
])
def test_too_little_to_go_on_is_never_verified(claim):
    result = verify(claim, INDEX)
    assert result.status is Status.INSUFFICIENT and result.note


def test_bad_record_becomes_an_error_not_a_crash():
    assert verify(replace(GOOD, building_sqft="lots"), INDEX).status is Status.ERROR
