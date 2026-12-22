"""Measure the checks on real Manhattan filings. Needs scripts/fetch_nyc.py first.

    python -m evals.run          # results on the held-out half
    python -m evals.run --tune   # what each limit would flag on the tuning half
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from random import Random

from evals.mistakes import all_mistakes
from evals.old_rules import flagged as old_flagged
from geoverify.checks import Limits
from geoverify.index import ParcelIndex
from geoverify.io import read_claims, read_parcels
from geoverify.models import Claim, Status
from geoverify.pipeline import verify

DATA = Path("data/raw")
RESULTS = Path("evals/results")


def in_tuning_half(claim: Claim) -> bool:
    """Split by lot, so two filings for one building never land in both halves."""
    return hashlib.sha256((claim.bbl or claim.id).encode()).digest()[-1] % 2 == 0


def tune(claims: list[Claim], index: ParcelIndex) -> None:
    trials = {
        "distance_medium_m": ("location", [25, 30, 35, 40, 50]),
        "size_medium": ("size", [0.10, 0.15, 0.20, 0.25, 0.30]),
        "size_condo": ("size", [0.30, 0.40, 0.50, 0.60]),
        "year_gap": ("year", [5, 10, 15, 20, 25]),
    }
    for limit, (check, values) in trials.items():
        group = [c for c in claims if (p := index.by_bbl.get(c.bbl))
                 and (check != "size" or p.is_condo == (limit == "size_condo"))]
        for value in values:
            results = [verify(c, index, Limits(**{limit: value})) for c in group]
            ran = [r for r in results if check in r.checks_run]
            hit = sum(any(f.check == check for f in r.flags) for r in ran)
            print(f"{limit:18} {value:>5}  flags {hit / len(ran):6.1%} of {len(ran):,}")


def share(hits: Iterable[bool]) -> float:
    hits = list(hits)
    return sum(hits) / len(hits)


def measure(claims: list[Claim], index: ParcelIndex) -> dict:
    results = {c.id: verify(c, index) for c in claims}
    old = {c.id: old_flagged(c, index) for c in claims}
    ran = Counter(name for r in results.values() for name in r.checks_run)
    hit = Counter(f.check for r in results.values() for f in r.flags)

    # Plant mistakes only in records that pass, so a flag that appears was
    # caused by the mistake. The comparison uses records both versions pass.
    passed = [c for c in claims if results[c.id].status is Status.VERIFIED]
    both = {c.id for c in passed if not old[c.id]}
    caught = {}
    for name, mistake in all_mistakes(index).items():
        planted = [m for c in passed if (m := mistake(c, Random(f"{name}/{c.id}")))]
        after = {m.id: verify(m, index).status for m in planted}
        shared = [m for m in planted if m.id in both]
        caught[name] = {
            "records": len(planted),
            "flagged": share(after[m.id] is Status.DISCREPANCY for m in planted),
            "still_verified": share(after[m.id] is Status.VERIFIED for m in planted),
            "on_records_both_versions_pass": {
                "records": len(shared),
                "flagged": share(after[m.id] is Status.DISCREPANCY for m in shared),
                "old_rules_flagged": share(old_flagged(m, index) for m in shared),
            },
        }
    n = len(claims)
    return {
        "source": json.loads((DATA / "source.json").read_text()),
        "filings": n,
        "status": {s.value: sum(r.status is s for r in results.values()) / n for s in Status},
        "old_rules_flagged": sum(old.values()) / n,
        "checks": {c: {"ran_on": ran[c], "flagged": hit[c] / ran[c]} for c in sorted(ran)},
        "planted_mistakes": caught,
    }


def to_markdown(r: dict) -> str:
    s = r["source"]
    lines = [
        "# Results", "",
        f"{r['filings']:,} real Manhattan filings (held-out half), energy report year "
        f"{s['energy_report_year']}, PLUTO {s['pluto_version']}, fetched {s['fetched']}.", "",
        "| Status | Share of filings |", "|---|---|",
        *(f"| `{k}` | {v:.1%} |" for k, v in r["status"].items()),
        f"| *Flagged by the original rules* | *{r['old_rules_flagged']:.1%}* |", "",
        "| Check | Could run on | Flagged |", "|---|---|---|",
        *(f"| {k} | {v['ran_on']:,} | {v['flagged']:.1%} |" for k, v in r["checks"].items()), "",
        "Mistakes planted in filings that had passed:", "",
        "| Planted mistake | Records | Flagged | Still called verified |", "|---|---|---|---|",
        *(f"| {k} | {v['records']:,} | {v['flagged']:.1%} | {v['still_verified']:.1%} |"
          for k, v in r["planted_mistakes"].items()), "",
        "The same mistakes, only in filings that the original rules also pass:", "",
        "| Planted mistake | Records | Flagged | Original rules flagged |", "|---|---|---|---|",
        *(f"| {k} | {v['records']:,} | {v['flagged']:.1%} | {v['old_rules_flagged']:.1%} |"
          for k, v in ((k, v["on_records_both_versions_pass"])
                       for k, v in r["planted_mistakes"].items())), "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tune", action="store_true")
    args = parser.parse_args()
    index = ParcelIndex(read_parcels(DATA / "parcels.jsonl"))
    claims = [c for c in read_claims(DATA / "claims.jsonl") if in_tuning_half(c) == args.tune]
    if args.tune:
        return tune(claims, index)
    result = measure(claims, index)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "latest.json").write_text(json.dumps(result, indent=2) + "\n")
    (RESULTS / "latest.md").write_text(to_markdown(result))
    print(to_markdown(result))


if __name__ == "__main__":
    main()
