# geoverify

Checks what a property record claims (address, location, size, year built) against New York City's tax lot data, and gives a plain reason for every mismatch.

An independent build, tested on public Manhattan records. It is not running for a client.

## Results

The claims are real: the size, year built and address that building owners reported to the city under its energy law (Local Law 84), report year 2025. The limits were set on half of the lots. These results are from the other half, 6,053 filings ([full output](evals/results/latest.md)).

| Outcome | Share of filings |
|---|---|
| Verified | 68% |
| Flagged | 22% |
| Not enough data to say | 10% |

The rules this project started with (5% on size, 50 m to the lot's map point) flagged **67%** of the same filings, too many for anyone to review.

To see what it misses, I planted known mistakes in the filings that had passed:

| Planted mistake | Flagged | Still called verified |
|---|---|---|
| Wrong lot on the same block | 99.4% | 0.3% |
| Wrong lot, next door | 97.6% | 1.3% |
| Size missing its last digit | 88.9% | 11.1% |
| Size 30% too large | 77.2% | 22.8% |
| Map point moved 50 m | 72.9% | 27.1% |
| One wrong digit in the year | 29.9% | 70.1% |

**How to read these numbers**

- A flag means the owner and the city disagree. It doesn't say who is right, and nobody has reviewed the flagged filings by hand, so there is no precision figure.
- The two sources are not fully independent. About a quarter of owners report exactly the city's floor area, probably because they copied it, which makes agreement look better than it is.
- Fewer flags has a cost. The original rules caught more of the planted size mistakes, because they were strict with every record.
- Every "missing its last digit" mistake that got through is on a lot where size can't be compared, usually because it has several buildings. Each result lists which checks ran.

## How it decides

First it finds the tax lot, by lot number (BBL), then address, then location. Then it runs up to four checks:

| Check | Flags when |
|---|---|
| Address | The address belongs to a different lot |
| Location | The point is on another lot's building, or more than 35 m from this one |
| Size | Floor area differs by more than 25% (50% for condos) |
| Year | Year built differs by more than 20 years |

Each limit is the smallest round number that flags no more than 10% of filings in the tuning half.

`verified` needs at least two checks to pass, one of them address or location. A check that lacks the data to decide is skipped and never counts as a pass.

Several rules come from how the data really behaves:

- **Distance is measured to the building, not the lot's centre.** Filing coordinates sit on the street in front, so large lots looked wrong when they weren't.
- **Condos get more room on size.** [PLUTO](https://s-media.nyc.gov/agencies/dcp/assets/files/pdf/data-tools/bytes/PLUTODD.pdf), the city's lot data, counts condo units without the shared space. The typical condo filing is about 21% larger than the city's figure.
- **An address PLUTO doesn't list is unknown, not wrong.** It holds one address per lot, and a corner building has several.
- **Rough city estimates aren't used.** PLUTO marks some floor areas as estimates, and size is skipped there.

There is no machine learning. Each check is a comparison you can redo by hand.

## Run it

```bash
pip install -e .[dev]
python -m pytest

python scripts/fetch_nyc.py       # about 30 seconds, from NYC Open Data
python -m evals.run               # the results above
python -m evals.run --tune        # how the limits were chosen

geoverify data/raw/claims.jsonl --parcels data/raw/parcels.jsonl > results.jsonl
```

The city updates its data, so a later download will give slightly different numbers.

## Limits

- Manhattan only. The distance maths and the address aliases assume it.
- It reads CSV and JSON Lines, not PDFs or scanned deeds.
- Year built is the weakest check: the city's own documentation says it is generally accurate only to the decade.

## Code

| File | What it does |
|---|---|
| `geoverify/address.py` | Makes "350 5th Avenue" and "350 5 AVE" comparable, including number ranges |
| `geoverify/index.py` | Finds lots by number, address or location |
| `geoverify/checks.py` | The four checks and their limits |
| `geoverify/pipeline.py` | Runs the checks and decides the status |
| `evals/` | The measurements above, including the original rules as a baseline |

Data: [PLUTO](https://data.cityofnewyork.us/d/64uk-42ks), [building outlines](https://data.cityofnewyork.us/d/5zhs-2jue) and [Local Law 84 filings](https://data.cityofnewyork.us/d/5zyy-y8am), all from NYC Open Data. No owner names are downloaded.
