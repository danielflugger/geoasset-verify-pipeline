# Results

6,053 real Manhattan filings (held-out half), energy report year 2025, PLUTO 26v3, fetched 2026-12-22.

| Status | Share of filings |
|---|---|
| `verified` | 68.0% |
| `discrepancy_flagged` | 21.7% |
| `insufficient_data` | 10.3% |
| `processing_error` | 0.0% |
| *Flagged by the original rules* | *67.0%* |

| Check | Could run on | Flagged |
|---|---|---|
| address | 4,085 | 0.9% |
| location | 5,996 | 10.4% |
| size | 4,825 | 7.2% |
| year | 4,820 | 9.1% |

Mistakes planted in filings that had passed:

| Planted mistake | Records | Flagged | Still called verified |
|---|---|---|---|
| Wrong lot, same block | 4,083 | 99.4% | 0.3% |
| Wrong lot, next door | 4,077 | 97.6% | 1.3% |
| Map point moved 200 m | 4,115 | 99.8% | 0.2% |
| Map point moved 50 m | 4,115 | 72.9% | 27.1% |
| Size missing its last digit | 4,115 | 88.9% | 11.1% |
| Size entered in square metres | 4,115 | 88.9% | 11.1% |
| Size 30% too large | 4,115 | 77.2% | 22.8% |
| One wrong digit in the year | 4,115 | 29.9% | 70.1% |

The same mistakes, only in filings that the original rules also pass:

| Planted mistake | Records | Flagged | Original rules flagged |
|---|---|---|---|
| Wrong lot, same block | 1,746 | 99.7% | 99.3% |
| Wrong lot, next door | 1,743 | 97.7% | 95.8% |
| Map point moved 200 m | 1,747 | 99.8% | 99.9% |
| Map point moved 50 m | 1,747 | 75.5% | 60.3% |
| Size missing its last digit | 1,747 | 95.6% | 99.8% |
| Size entered in square metres | 1,747 | 95.6% | 99.8% |
| Size 30% too large | 1,747 | 88.0% | 99.8% |
| One wrong digit in the year | 1,747 | 30.6% | 0.0% |
