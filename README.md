# FER X 2025 auction study (v0.1.0)

Open, documented data on the first competitive procedure for solar PV under Italy's transitional
FER X scheme (procedure `PC_FTV_2025_01`, Ministerial Decree of 30 December 2024, "DM"; ranking
published by GSE), and an exact reproduction of the published ranking from the legal texts.

The reproduction is conditional on the parameters published in the call (strike prices, quotas)
and on the priority criteria **as declared by applicants** and printed in the GSE tables (GSE states
that these values were not verified where they did not affect the ranking).

## Scope of v0.1 and research question
v0.1 is a **data and replication release**: it documents the data and the clearing rules and reports
descriptive statistics only. It makes no causal claims.

The research programme it supports is: *how do a regional price correction and rationing interact in a
multi-winner pay-as-bid auction — allocation, cost of support and rents?* Mechanism comparisons and a
partial-identification model (draft specification in [`docs/model_sibr_v2.md`](docs/model_sibr_v2.md))
follow in later versions.

## What is in v0.1
| Component | Status |
|---|---|
| Tables A (admitted, 474), B (excluded, 40), C (eligible, outside the quota, 232), D (withdrawn, 72) extracted from the official GSE PDFs, with per-row provenance (file, SHA-256, page, line) — see [`DATA.md`](DATA.md) | done |
| Reconstruction of the ranking from the legal texts (`src/ranking_2025.py`), every rule citing article and page | done |
| Tests (`tests/`, 12): row counts and contiguous positions per table; unique request codes; admitted capacity; strike prices and quotas as in the call; demand-curve vertices; **full merit order of the 706 eligible offers equal to the published numbering (A then C), incl. tie-breaks**; admitted set = Table A; last accepted price; 5% rule not triggered; first rejected offer above the demand curve | 12/12 pass |
| Second, blind implementation written separately from the legal texts and the PDFs only ([`validation/blind_replication/`](validation/blind_replication/)) | same merit order (0 mismatches), same admitted set, same last price |
| Descriptive note on the requested capacity share (DM art. 3(8)): [`docs/partial_capacity.md`](docs/partial_capacity.md) | done |
| Agent-based / partial-identification model for mechanism comparison | specification only |

These are **in-sample** checks: they show that the coded rules reproduce the published outcome of this
round, not that the model predicts other rounds.

## Key facts (primary sources in `sources/`)
- **Prices.** Offers are % rebates on the upper strike price PES = 90.689 EUR/MWh; strike price
  PE = 76.369; lower strike PEI = 62.050 (call PC_FTV_2025_01, p. 2). These are the DM values
  (80 / 95 / 65, Annex 1 Table 1) updated by the call for producer-price inflation (DM art. 5(5)).
- **Demand curve.** Piecewise linear through (0, PES), (600 MW, PES), (1,000 MW, PE), (8,000 MW, PEI),
  closed by a vertical segment down to (8,000 MW, 0) (DM Annex 2; Operating Rules A.4.2). The published quotas equal the reference values of the
  Directorial Decree, so the alternative cap of 90% of the eligible expressions of interest did not bind.
- **Merit order.** Ascending price; ties broken by six hierarchical criteria — asbestos removal,
  refurbishment on agricultural land, suitable area (Legislative Decree 199/2021 art. 20), storage,
  10-year PPA, earlier completion time (Operating Rules A.4.5, pp. 39–40). 457 of the 706 eligible
  offers sit in 125 groups with the same rebate; the published order is reproduced exactly.
  One pair is tied on every criterion including the minute of completion (no seconds are published).
  The criteria did not decide admission: there is no tie at the boundary (last admitted rebate 30.890%,
  first non-admitted 30.848%), and GSE prints the criteria as declared by applicants. Table A is the
  placement within the quota at publication, subject to GSE's later checks.
- **Last accepted offer.** Offers are accepted while the offer price does not exceed the demand curve
  evaluated at the capacity already accepted *before* that offer; the crossing offer is admitted in full
  ("viene ammessa ... l'intera quota"; DM art. 7(4); Operating Rules A.4.5, p. 40). This reading reproduces Table A (474 offers, 7,697.58 MW,
  last price 62.67517 EUR/MWh). Evaluating the curve *after* adding the offer would drop the last
  published winner (473 offers).
- **Price corrections after the ranking.** The regional correction (+10 EUR/MWh North, +4 Centre;
  DM Annex 1 §2) and the asbestos correction (up to +27 EUR/MWh, reduced pro rata when the PV area
  exceeds the replaced asbestos area; DM Annex 1 §2; Operating Rules pp. 40 and 75) do **not** enter the ranking:
  they are added to the awarded price. Asbestos removal is also the first tie-break criterion.
- **5% rule** (DM art. 7(3)): it applies only if the requested capacity of eligible offers priced
  strictly below PE is less than 1.05 × 1,000 MW = 1,050 MW. In 2025 that capacity was 9,068 MW,
  so the rule was not triggered and cannot serve as a natural experiment for this round.

## Reproduce
Requirements: Python ≥ 3.9 (standard library only) and `pdftotext` from poppler (tested with 24.02),
UTF-8 locale.
```
python run_all.py
```
It re-extracts the tables from the PDFs, rebuilds the processed data and result tables, and runs the tests.

## Sources and reuse
All inputs are official documents, reproduced unaltered in `sources/` for verification, with SHA-256
checksums in `SHA256SUMS_sources.txt` and download date in `sources/rules/DOWNLOADED_AT_UTC.txt`:
DM 30/12/2024 (Ministry of the Environment and Energy Security); GSE Operating Rules of the transitional
FER X scheme (3 September 2025); GSE calls for PC_FTV_2025_01 (expression of interest and competitive
procedure); GSE ranking tables A–D. Originals: <https://www.gse.it/servizi-per-te/fonti-rinnovabili/ferx>.
Copyright in these documents remains with their authors; they are included only as the source of record.

## Licence
Code: AGPL-3.0 ([`LICENSE`](LICENSE)). Data compiled in this repository (`data/`, `results/`):
CC BY 4.0 ([`data/LICENSE-CC-BY-4.0.txt`](data/LICENSE-CC-BY-4.0.txt)); please also attribute GSE as the
original source of the ranking data.

## Data protection
Applicants are listed as published by GSE. Applicants whose published name carries no legal form
(84 VAT numbers) were checked: 71 are confirmed as companies by the EU VIES service; the other 13 are not
registered in VIES but carry numbered or group project-company names. No natural person was identified.
Please report any concern by opening an issue.

## Limitations
One auction round: offers are not independent replications. Priority flags are applicants' declarations.
There is no plant identifier (48 groups of near-identical requests may be split lots; unverified). Excluded (B)
and withdrawn (D) requests are not part of the published supply curve. See "Known gaps" in [`DATA.md`](DATA.md).

## Author and citation
Felice Lucia — ORCID [0009-0002-6284-5925](https://orcid.org/0009-0002-6284-5925).

Please cite this work using the metadata in [`CITATION.cff`](CITATION.cff) (GitHub: "Cite this repository").
Archived on Zenodo: release v0.1.1, DOI [10.5281/zenodo.24928732](https://doi.org/10.5281/zenodo.24928732).

## AI use statement
The extraction, reconstruction and test code and the documentation were drafted with AI assistance
(Claude, Anthropic) under the author's direction; the second, blind implementation was produced by a
separate AI agent that had access only to the legal texts and the GSE PDFs. Draft documents were
reviewed by other AI systems (ChatGPT, Gemini, DeepSeek). All numbers are produced by the code
from the official documents. The tests check the ranking-relevant fields and the outcome; other extracted
fields (e.g. location, priority flags, timestamps) were spot-checked against the PDFs but are not all tested
individually. The author is responsible for the content.
