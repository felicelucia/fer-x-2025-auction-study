# Capacity counting versus contract coverage (v0.2)

**Result (mechanical, at frozen bids).** In PC_FTV_2025_01 the quota counts the requested capacity
q = s·K, but for plants above 1 MW the two-way contract covers at most 95% of the energy produced:
h(s) = min(0.95, s) (DM 30/12/2024 art. 11(8), PDF p. 19). Capacity requested above 0.95·K therefore uses
quota without adding covered energy.

Counterfactual counting rule: count q' = min(q, 0.95·K) for new builds above 1 MW (upgrades unchanged,
because their nominal capacity includes the existing plant); prices, priority criteria and the demand
curve unchanged. Reproduce with `python src/capacity_counting.py` (also run by `run_all.py`).

| | Observed rule | Counted at most 95% |
|---|---|---|
| Admitted offers | 474 | **477** |
| Observed winners excluded | — | **0** |
| Counted capacity (MW) | 7,697.58195 | 7,592.49607 |
| Quota freed on observed winners (MW) | — | 170.86137 |
| New admissions | — | 3 (65.7755 MW counted, 69.87 MW nominal) |
| Last admitted price (EUR/MWh) | 62.67517 | 62.89010 |
| 5% rule (DM art. 7(3)) | not triggered | not triggered |

**Proposition 1 (allocation inclusion).** Consider two quantity vectors with 0 ≤ q'ᵢ ≤ qᵢ for every
offer, and assume: (i) the same complete merit order, including the resolution of ties; (ii) the same
non-increasing demand price D(·) and the same cap Q_max; (iii) admission along the merit order while
the offer price does not exceed D at the capacity already accepted, stopping at the first failure, with the
crossing offer admitted in full (so the admitted set is a prefix of the merit order); (iv) the 5% rule (DM art. 7(3)) inactive under both vectors. Then every offer admitted under q is
admitted under q'.
*Proof.* By induction along the merit order: if the first k−1 offers are admitted under both vectors,
Q'ₖ₋₁ = Σ_{l<k} q'ₗ ≤ Qₖ₋₁ < Q_max and D(Q'ₖ₋₁) ≥ D(Qₖ₋₁) ≥ pₖ, so both the cap test and the price test
still pass for offer k (this includes an originally admitted offer that crosses the cap). ∎

**Remark 2 (coverage).** If only the quota bookkeeping changes, the contracts are unchanged by assumption.
If instead the contracted share itself is replaced by s' = min(s, 0.95) (new builds above 1 MW), coverage is still
unchanged, because h(s') = min(0.95, min(s, 0.95)) = min(0.95, s) = h(s), where h(s) = min(0.95, s) is the energy
share covered by the contract for plants above 1 MW (DM art. 11(8); formula in the Operating Rules, p. 77). (Under this second reading,
reductions below 0.95·K would change coverage; the remark is specific to clipping at 95%.)

*Condition (iv) in 2025.* Clipping keeps q' ≥ 0.95·q, so the capacity priced below PE stays at least
0.95 × 9,068 = 8,614.6 MW, far above the 1,050 MW trigger: the rule is inactive in both allocations.

*Accounting.* 170.86 MW are freed on the observed winners; adding the three new winners (65.78 MW),
the counted total falls by 105.09 MW (7,697.58 → 7,592.50 MW).

`tests/test_capacity_counting.py` checks the 2025 numbers and the inclusion property on 30 random
quantity reductions.

**Relation to the successor rules.** The FER X definitivo scheme already applies this idea: the GSE Operating
Rules, Part A (3 November 2026, approved by DD MASE 119/2026), par. A.2.2 (printed pp. 17–18), set the *admissible
quota* to the minimum of the requested quota, **95% of the nominal capacity**, and the capacities covered by the
guarantee and by the demonstrated financial solidity; the admitted quota, equal to the admissible one, is what
consumes the contingent. The contribution here is therefore not the rule itself but (i) an elementary inclusion
lemma that holds for any auction of this format and (ii) a reproducible retrospective quantification of what
the rule would have changed in the 2025 round. The distinction between auction products measured in capacity
and contracts measured in energy is well known in the renewable-auction design literature.

**What it does not say.** It holds at frozen bids and shares: it does not predict how bidders would
choose shares or prices under the new rule, it is not a cost saving (observed winners keep the same
coverage and three contracts are added), and the extra MW are not shown to be additional investment.
Read as an ex-ante design option (count the capacity that the contract actually covers), not as a
reduction of awarded quotas. Credit: the result was first suggested by an AI referee (ChatGPT) during
the review of v0.2 and verified with the official clearing in this repository.
