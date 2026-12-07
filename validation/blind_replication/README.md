# Blind replication of the PC_FTV_2025_01 ranking

A second, independent implementation of the clearing, written by a separate AI agent that had access
**only** to the official PDFs (legal texts and GSE tables) and not to `src/` or `tests/`. It is kept here as
validation evidence; it is not used by `run_all.py`.

```
python validation/blind_replication/parse.py      # extracts tables A-D to tables.json
python validation/blind_replication/clearing.py   # clears the auction, compares with the published outcome
python validation/blind_replication/sens.py       # alternative readings (demand before/after the offer, power column)
```

Result (7 December 2026): merit order of the 706 eligible offers equal to the published numbering
(0 mismatches); admitted set equal to Table A (474 offers, 7,697.581946 MW); last admitted price
62.67517 EUR/MWh; 5% rule not triggered (9,068.446 MW below PE vs 1,050 MW threshold).
Reading the demand curve after adding the marginal offer, or using nominal instead of requested
capacity, does **not** reproduce Table A (473 and 425 offers respectively).

Known difference (found in review, 7 December 2026): at a cumulated capacity of exactly 8,000 MW this
implementation can still admit an offer priced at or below PEI, whereas `src/ranking_2025.py` stops
("fino a saturazione del contingente", DM art. 7(4)); see `tests/test_capacity_counting.py`. The case does
not arise in 2025 (7,697.58 MW admitted). The file is kept unchanged as validation evidence.
