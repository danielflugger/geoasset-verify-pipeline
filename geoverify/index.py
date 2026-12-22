"""Look parcels up by lot number, by address, and by location."""
from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable

from shapely import STRtree
from shapely.affinity import scale
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry

from .address import parse
from .models import Parcel

# Manhattan is about 20 km long, so one flat projection is accurate to well
# under 0.1% there, and avoids a dependency on pyproj.
REF_LAT = 40.78
M_PER_DEG_LAT = 111_050.0
M_PER_DEG_LON = 111_320.0 * math.cos(math.radians(REF_LAT))


def to_metres(shape: BaseGeometry) -> BaseGeometry:
    return scale(shape, M_PER_DEG_LON, M_PER_DEG_LAT, origin=(0, 0))


class ParcelIndex:
    def __init__(self, parcels: Iterable[Parcel]):
        self.by_bbl = {p.bbl: p for p in parcels}
        self._streets: dict[str, list] = defaultdict(list)
        for p in self.by_bbl.values():
            if a := parse(p.address):
                self._streets[a.street].append((a, p))
        self._shaped = [p for p in self.by_bbl.values() if p.shape is not None]
        self._shapes = [to_metres(p.shape) for p in self._shaped]
        self._shape_of = {p.bbl: s for p, s in zip(self._shaped, self._shapes)}
        self._tree = STRtree(self._shapes)

    def by_address(self, text: str | None) -> list[Parcel]:
        a = parse(text)
        return [p for b, p in self._streets.get(a.street, ()) if a.overlaps(b)] if a else []

    def at(self, lat: float, lon: float) -> Parcel | None:
        """The parcel whose building stands on this point."""
        hits = self._tree.query(to_metres(Point(lon, lat)), predicate="intersects")
        return self._shaped[min(hits)] if len(hits) else None

    def distance_m(self, parcel: Parcel, lat: float, lon: float) -> float | None:
        """Metres from the point to the nearest building on the lot; 0 when inside one."""
        shape = self._shape_of.get(parcel.bbl)
        return None if shape is None else shape.distance(to_metres(Point(lon, lat)))
