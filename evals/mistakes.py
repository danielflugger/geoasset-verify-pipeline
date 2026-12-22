"""Known mistakes to plant in real records. Each returns None if it can't apply."""
from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Callable
from dataclasses import replace
from random import Random

from geoverify.index import M_PER_DEG_LAT, M_PER_DEG_LON, ParcelIndex
from geoverify.models import Claim

Mistake = Callable[[Claim, Random], Claim | None]


def all_mistakes(index: ParcelIndex) -> dict[str, Mistake]:
    block = defaultdict(list)
    for p in index.by_bbl.values():
        if p.shape is not None:
            block[p.bbl[:6]].append(p)

    def others(claim: Claim) -> list:
        return [p for p in block[claim.bbl[:6]] if p.bbl != claim.bbl]

    def lot_on_block(claim, rng):
        near = others(claim)
        return replace(claim, bbl=rng.choice(near).bbl) if near else None

    def lot_next_door(claim, rng):
        home, near = index.by_bbl[claim.bbl], others(claim)
        if home.shape is None or not near:
            return None
        return replace(claim, bbl=min(near, key=lambda p: p.shape.distance(home.shape)).bbl)

    def moved(metres: float) -> Mistake:
        def move(claim, rng):
            if claim.lat is None or claim.lon is None:
                return None
            angle = rng.uniform(0, 2 * math.pi)
            return replace(claim, lat=claim.lat + metres * math.sin(angle) / M_PER_DEG_LAT,
                           lon=claim.lon + metres * math.cos(angle) / M_PER_DEG_LON)
        return move

    def size_times(factor: float) -> Mistake:
        return lambda claim, rng: (replace(claim, building_sqft=claim.building_sqft * factor)
                                   if claim.building_sqft else None)

    def year_digit(claim, rng):
        if not claim.year_built:
            return None
        digits = list(str(claim.year_built))
        place = rng.choice([2, 3])
        digits[place] = rng.choice([d for d in "0123456789" if d != digits[place]])
        return replace(claim, year_built=int("".join(digits)))

    return {
        "Wrong lot, same block": lot_on_block,
        "Wrong lot, next door": lot_next_door,
        "Map point moved 200 m": moved(200),
        "Map point moved 50 m": moved(50),
        "Size missing its last digit": size_times(0.1),
        "Size entered in square metres": size_times(1 / 10.764),
        "Size 30% too large": size_times(1.3),
        "One wrong digit in the year": year_digit,
    }
