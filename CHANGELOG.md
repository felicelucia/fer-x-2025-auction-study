# Changelog

## v0.2.0 (December 2026)
Added the capacity-counting result (`docs/capacity_counting.md`, `src/capacity_counting.py`) and the SIBR-ABM
rationalisability diagnostic (`docs/sibr_abm_v0_2.md`, `src/sibr_abm.py`, `src/run_sibr_abm.py`), with tests and figures.
`python src/run_sibr_abm.py --quick` now writes to `results/quick/` and never overwrites the released tables.

### Corrections after external review
Reviews by ChatGPT (6 Pro, two independent sessions), Gemini and DeepSeek, verified by the author:
1. tolerance in utility units (not comparable across risk levels) → certainty-equivalent ε;
2. empty sets replaced by observed prices in counterfactuals → explicit contamination model and regret;
3. truthful bids called a uniform-price outcome → best response with endogenous payment;
4. "outer bounds" from all-low/all-high types → scenario selections, explicitly not bounds;
5. one-step best response called a "fixed point" and a tautological "coverage = 1" → iterated best response
   and synthetic worlds with independent streams and misspecified beliefs;
6. a simplified clearing in counterfactuals → official clearing with ties, 5% rule and legal bid precision;
7. price × MW called a cost → payment index with ρ and the 95% coverage cap, plus admitted MW and
   average paid reported separately;
8. 400 Monte Carlo draws → 2,000 draws and seed-variability tables.

Second and third review rounds (same day; ChatGPT 6 Pro, DeepSeek, GLM) and further fixes: rival sampling dropped one offer and kept the focal offer
among its own rivals → exact leave-self-out simulation; a best response could prefer a loss to losing → losing
option added; uniform settlement ignored the displacement caused by the entrant (counterexample with a
16 EUR/MWh error) → entrant-inclusive settlement, risk-neutral only; prices off the legal lattice → single
lattice price function; iterations changed random numbers every round → common random numbers and a final
regret audit; the focal offer's own copies (including duplicates and equal-price copies) are excluded from
price setting in the uniform settlement; the capacity proposition lists all its conditions and cites the
successor rule that already counts at most 95% of capacity; the winners' incompatibility is reinterpreted as
largely mechanical under deterministic beliefs (hindsight regret).
Rejected after checking: a claimed comprehension-variable bug (not a bug in Python), a claimed
non-monotone P (monotone by construction), and the claim that ρ is ignored (θ is defined net of ρ).

Final independent review (Claude, model Fable, separate session): no error found in the mathematics or the code; fixes to
citations, README wording and the `--quick` output folder applied.

## v0.1.1
Dataset of the 2025 ranking tables A–D and reconstruction of the official clearing (DOI 10.5281/zenodo.24928732).
