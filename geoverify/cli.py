"""geoverify claims.csv --parcels parcels.jsonl > results.jsonl"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

from .index import ParcelIndex
from .io import read_claims, read_parcels
from .pipeline import verify


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="geoverify", description=__doc__)
    parser.add_argument("claims", help="CSV or JSON Lines file of property records")
    parser.add_argument("--parcels", required=True, help="JSON Lines file of city tax lots")
    args = parser.parse_args(argv)

    index = ParcelIndex(read_parcels(args.parcels))
    counts: Counter[str] = Counter()
    for claim in read_claims(args.claims):
        result = verify(claim, index)
        counts[result.status.value] += 1
        print(json.dumps(result.to_dict()))
    print(", ".join(f"{n} {status}" for status, n in counts.most_common()), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
