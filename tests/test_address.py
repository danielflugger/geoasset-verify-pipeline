import pytest

from geoverify.address import parse


@pytest.mark.parametrize("a, b", [
    ("350 5th Avenue, New York, NY 10118", "350 5 AVENUE"),
    ("1180 Avenue of the Americas", "1180 6 AVENUE"),
    ("12 East 49th St.", "12 EAST 49 STREET"),
    ("120-124 West 25th Street", "122 WEST 25 STREET"),
    ("120-24 West 25th Street", "124 WEST 25 STREET"),
    ("10 St. Marks Place", "10 SAINT MARKS PLACE"),
    ("145 East 16th Street AKA 180 Third Avenue", "145 EAST 16 STREET"),
    ("567 Fort Washington Avenue", "567 FT WASHINGTON AVENUE"),
])
def test_same_address_written_two_ways(a, b):
    assert parse(a).overlaps(parse(b))


@pytest.mark.parametrize("a, b", [
    ("12 East 49th Street", "12 WEST 49 STREET"),
    ("350 5th Avenue", "352 5 AVENUE"),
    ("350 5th Avenue", "350 5 STREET"),
    ("121-125 West 25th Street", "124 WEST 25 STREET"),  # across the street
])
def test_different_addresses_stay_different(a, b):
    assert not parse(a).overlaps(parse(b))


@pytest.mark.parametrize("text", [None, "", "Broadway", "Rockefeller Center"])
def test_unusable_address_is_none(text):
    assert parse(text) is None
