# Requested capacity share in PC_FTV_2025_01 (descriptive)

Producers may apply for support on only part of a plant's capacity (DM 30/12/2024, art. 3(8), PDF p. 12).
The share is s = requested capacity / nominal capacity (`kw_quota_art38` / `kw_nominal`), computed for new
builds only: for capacity upgrades (`Potenziamento`: 3 requests, 2 of them eligible) nominal capacity includes the existing plant, so they are excluded (704 eligible new-build offers).
Reproduce with `python src/partial_capacity.py`.

## Rules that shape the choice (primary sources in `sources/rules/`)

| Rule | Source |
|---|---|
| Support may be requested for part of the capacity | DM art. 3(8), p. 12 |
| For plants above 1 MW, contract rights and obligations apply to at most 95% of the energy produced | DM art. 11(8), p. 19 |
| The requested share is declared in the expression of interest (3 June – 1 July 2025) and cannot be changed when registering for the auction; price offers were submitted 14 July – 12 September 2025 | Operating Rules p. 32; Bando MDI; Bando PC_FTV_2025_01 |
| Provisional deposit = 5% of (requested capacity × 900 EUR/kW); final deposit = 10% of the admitted capacity's investment | Operating Rules p. 37; Table 3 p. 21 |
| Financial solidity via capitalisation: 10% of (requested capacity × 900 EUR/kW) up to 100 MEUR, then 5% and 2% | Operating Rules pp. 20–21 |
| The residual capacity cannot be entered in a later procedure while keeping the support already won: re-entering means renouncing the earlier award | Operating Rules p. 14 |

So the share is chosen **before** the price, it lowers deposit and capitalisation requirements, and
shares above 95% add no supported energy for plants above 1 MW.

## Results (eligible offers, tables A + C)

| Share | Offers | Admitted | Admission rate | Median rebate % | Median nominal MW |
|---|---|---|---|---|---|
| 100% (s = 1, tolerance 1e-6) | 464 | 255 | 0.55 | 31.63 | 5.13 |
| between 95% and 100% (exclusive) | 5 | 4 | 0.80 | 32.96 | 8.10 |
| 95% (s = 0.95, tolerance 1e-4) | 134 | 120 | 0.90 | 37.20 | 5.40 |
| below 95% | 101 | 94 | 0.93 | 35.75 | 15.60 |

Below 95%: quartiles of s = 0.70 / 0.82 / 0.90; minimum 0.43.
By size, partial shares below 95% rise from 7% of offers under 5 MW to 43% above 50 MW
(`results/partial_capacity_by_size.csv`).

## Reading (descriptive only)

- Offers with a share of 95% or below bid deeper rebates and were admitted far more often (0.90–0.93 vs 0.55).
- Shares below 95% are concentrated in large plants.
- This is **not** a causal effect: share, price and project quality are chosen by the same bidders and are
  confounded with size, location and bidder sophistication. Whether the 95% mass reflects the energy cap of
  art. 11(8), the deposit rule or strategy is an open question for the structural model.
