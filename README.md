# FER X 2025 auction study (v0.1, draft — not released)

Open, documented data and an independent, test-verified reconstruction of the first competitive
procedure for solar PV under Italy's transitional FER X scheme (procedure `PC_FTV_2025_01`,
Ministerial Decree of 30 December 2024; ranking published by GSE).

## Research question (working)
How do a regional price premium and rationing interact in a multi-winner pay-as-bid auction —
allocation, cost of support and rents — in the FER X 2025 solar auction?
Version 0.1 provides the data and the verified clearing; mechanism comparisons and
structural/partial-identification analysis follow in later versions.

## What is in v0.1
| Component | Status |
|---|---|
| Tables A (admitted, 474), B (excluded, 40), C (eligible, not in quota, 232), D (withdrawn, 72) extracted from the official GSE PDFs, with per-row provenance (file, SHA-256, page, line) | done |
| Independent reconstruction of the ranking from the legal texts, every rule citing article/page | done |
| Tests reproducing the official outcome: full merit order of 706 offers incl. tie-breaks, admitted set = Table A, 7,697.58 MW, last accepted price 62.67517 EUR/MWh | 12/12 pass |
| Check of the "5% rule" (DM art. 7(3)) | not binding in 2025 (see below) |
| Generic agent-based model for mechanism comparison | to do |

## Key facts reproduced (primary sources)
- Prices: offers are % rebates on the upper strike price PES = 90.689 EUR/MWh; strike price PE = 76.369; lower strike PEI = 62.050 (Bando PC_FTV_2025_01, p.2).
- Demand curve: piecewise linear through (0, PES), (600 MW, PES), (1,000 MW, PE), (8,000 MW, PEI) (DM Annex 2; Operating Rules A.4.2).
- Merit order: ascending price; ties broken by six hierarchical priority criteria ending with submission time (Operating Rules A.4.5, pp. 39–40). 457 of the 706 eligible offers sit in 125 tie groups; the published order is reproduced exactly.
- The regional premium (+10 EUR/MWh North, +4 Centre; DM Annex 1 §2) does **not** enter the ranking; it is added to the awarded price.
- **5% rule** (DM art. 7(3)): it bites only if offers priced below PE fall short of 1.05 × 1,000 MW. In 2025 they totalled 9,068 MW, so the rule was not binding. It cannot serve as a natural experiment for this round.

## Reproduce
Requirements: Python ≥ 3.9 (standard library only), `pdftotext` (poppler).
```
python run_all.py
```

## Sources
Official documents only, stored in `sources/` with SHA-256 checksums (`SHA256SUMS_sources.txt`):
DM 30/12/2024; GSE Operating Rules (3 Sep 2025); GSE calls for PC_FTV_2025_01; GSE ranking tables A–D.

## Licence (pending legal review)
Code: AGPL-3.0 (`LICENSE`). Derived data: CC BY 4.0 (`data/LICENSE-CC-BY-4.0.txt`), with attribution to GSE as the original source; GSE terms of use still to be checked.

## Limitations
Single auction round; offers are not independent replications. Company names are reported as published by GSE; no natural persons were identified (manual review pending).

## Author and citation
Felice Lucia — ORCID [0009-0002-6284-5925](https://orcid.org/0009-0002-6284-5925).

Please cite this work using the metadata in [`CITATION.cff`](CITATION.cff) (GitHub: "Cite this repository").
A DOI will be assigned through Zenodo at the first public release.

## AI use statement
Parts of the data extraction code and tests were drafted with AI assistance (Claude); all outputs are checked against the official documents by the tests above.
