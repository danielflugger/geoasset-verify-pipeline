"""Turn NYC street addresses into a comparable (house number, street) pair."""
from __future__ import annotations

import re
from typing import NamedTuple

_WORDS = {
    "STREET": "ST", "STR": "ST", "AVENUE": "AVE", "AV": "AVE", "BOULEVARD": "BLVD", "BL": "BLVD",
    "PLACE": "PL", "ROAD": "RD", "DRIVE": "DR", "LANE": "LN", "SQUARE": "SQ",
    "TERRACE": "TER", "PARKWAY": "PKWY", "COURT": "CT", "PLAZA": "PLZ",
    "EAST": "E", "WEST": "W", "NORTH": "N", "SOUTH": "S", "SAINT": "ST", "FORT": "FT",
    "FIRST": "1", "SECOND": "2", "THIRD": "3", "FOURTH": "4", "FIFTH": "5",
    "SIXTH": "6", "SEVENTH": "7", "EIGHTH": "8", "NINTH": "9", "TENTH": "10",
    "ELEVENTH": "11", "TWELFTH": "12",
}
_ALIASES = {
    "AVE OF THE AMERICAS": "6 AVE", "AVE OF AMERICAS": "6 AVE",
    "ADAM CLAYTON POWELL JR BLVD": "7 AVE", "ADAM C POWELL BLVD": "7 AVE",
    "FREDERICK DOUGLASS BLVD": "8 AVE", "LENOX AVE": "MALCOLM X BLVD",
}


class Address(NamedTuple):
    low: int
    high: int
    street: str

    def overlaps(self, other: "Address") -> bool:
        """Same street, same side of it, and the house-number ranges touch."""
        same_side = self.low % 2 == other.low % 2
        return (self.street == other.street and same_side
                and self.low <= other.high and other.low <= self.high)


def parse(text: str | None) -> Address | None:
    """None when there is no house number and street to compare."""
    if not text:
        return None
    # Keep only the street line: "350 5th Ave, New York, NY" -> "350 5th Ave"
    line = re.sub(r"[.']", "", text.upper().split(",")[0])
    # Drop a second name for the same building: "145 East 16th St AKA 180 3rd Ave"
    line = re.split(r"\bAKA\b|\(", line)[0].strip()
    m = re.match(r"^(\d+)[A-Z]?(?:\s*(?:-|/|&|TO)\s*(\d+)[A-Z]?)?\s+(.+)$", line)
    if not m:
        return None
    low = int(m[1])
    high = _range_end(m[1], m[2]) if m[2] else low
    street = _street(m[3])
    return Address(low, high, street) if street else None


def _range_end(low: str, high: str) -> int:
    # "120-24" is shorthand for 120-124.
    if len(high) < len(low):
        high = low[: len(low) - len(high)] + high
    return max(int(low), int(high))


def _street(text: str) -> str:
    words = [re.sub(r"^(\d+)(ST|ND|RD|TH)$", r"\1", w) for w in re.findall(r"[A-Z0-9]+", text)]
    street = " ".join(_WORDS.get(w, w) for w in words)
    return _ALIASES.get(street, street)
