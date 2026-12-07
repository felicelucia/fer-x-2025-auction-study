# SIBR-ABM v0.2 — conditional rationalisability of the 2025 bids

*Set-Identified Best-Response* analysis of the 706 eligible offers of PC_FTV_2025_01. Code:
`src/sibr_abm.py`; tables: `python src/run_sibr_abm.py` (about 16 minutes) → `results/sibr_v0_2_*.csv`;
figures: `python figures/make_figures.py` (matplotlib). Tests: `tests/test_sibr_abm.py`.

**Status.** A diagnostic release. It reports which bids are compatible with optimising behaviour under
*declared* beliefs and preferences, how much that depends on those declarations, and scenario
comparisons of pricing rules. It does **not** estimate costs, risk preferences or bidders' actual beliefs,
does not compute or certify an equilibrium, and gives no outer bounds or confidence sets.
An earlier draft (not released) made such claims; the corrections are listed at the end.

## 1. Model
* **Mechanism.** Every allocation of a bid profile uses the official clearing `ranking_2025.clear` (merit
  order, six tie-break criteria, 5% rule, sloped demand curve, crossing offer admitted in full). Bids live on
  the legal lattice (rebates with three decimals); a single price function makes equal rebates exactly equal.
  Inside belief simulations a fast admission test is used (entrant ranked after equal prices); it is checked
  against the official clearing in the tests.
* **Agents and stage.** One agent per eligible offer; the capacity share is taken as committed (declared
  before the price, Operating Rules p. 32). Portfolios of the same applicant or parent and the share
  decision are out of scope.
* **Payoff.** If admitted, an offer earns p + ρ − m per MWh: ρ is the regional correction paid after the
  ranking (+10 North, +4 Centre), m the value of the best alternative. Only θ = m − ρ enters (payoff p − θ).
  θ is an *effective reservation price*, not a cost or LCOE. The asbestos correction (3 offers) is ignored.
* **Beliefs (declared scenario family, not estimated).** For every focal offer the rivals are simulated
  without the focal offer itself (leave-self-out): `field` draws round(n·U(1−v, 1)) of the n observed offers
  without replacement and drops the focal one (each other offer present with probability about U(1−v, 1); this
  thinning is one-sided by design: the realised field is the largest field a bidder could face;
  with v = 0 the rivals are exactly the other 705 offers); `bootstrap` is a thinned bootstrap of a
  hypothetical population: M = round((n−1)·U(1−v, 1+v)) draws with replacement from all n offers, focal copies
  dropped (on average M(n−1)/n rivals). Both add a common price shift U(−s, s), mapped back to the legal
  lattice. At an exact tie the focal bid is ranked after the rival (conservative; the official priority
  criteria are not modelled inside beliefs; `results/sibr_v0_2_tie_sensitivity.csv` reports the opposite
  convention). The 5% rule is checked in every simulated field (`min_mw_below_PE_in_draws`). Grid: s ∈ {0, 2, 4, 6} EUR/MWh,
  v ∈ {0, 0.2, 0.4}, both modes; 2,000 draws with common random numbers. The grid was chosen after
  exploratory runs on an unreleased draft: it is a sensitivity family, not a pre-registration.
* **Preferences.** Power utility on a non-negative margin gives the certainty equivalent
  CE(p; θ) = P(p)^r · (p − θ), r ∈ {1, 1.5, 2, 3} (r = 1 risk neutral, r = 1/α). The tolerance
  ε = 0.10 EUR/MWh is a certainty equivalent for every r. Type support: 0 ≤ θ ≤ p₀ (declared).

## 2. Identification
θ is compatible with the observed bid p₀ iff p₀ is an ε-best response among the evaluated legal bids
p_j (about 0.05 EUR/MWh lattice from PES down to about 40, plus all observed prices):

  (P_j^r − P₀^r) θ ≥ P_j^r p_j − P₀^r p₀ − ε  for all j,  0 ≤ θ ≤ p₀.

Each inequality is a half-line, so the set is an exact interval given P and the evaluated bids, or empty.
(For p_j < θ the extended formula is negative and the constraint is slack, so it does not affect the set.)
"Empty" means *not rationalised under that scenario*; for those offers we report the minimum ε that would
rationalise them (their regret). The joint model in which *all* offers optimise is rejected whenever one set
is empty; we keep this visible instead of imputing types.

## 3. Results (`results/sibr_v0_2_compatibility_grid.csv`, `figures/fig2_compatibility_grid.png`)
* **Losing offers are nearly always compatible, winners mostly are not.** All 232 non-admitted offers are
  compatible in 95 of 96 scenarios (a high θ rationalises a losing bid), so they carry little information.
  The informative object is the winners: with `field` beliefs and s ≤ 4 only **5–101 of the 474 winners**
  (16–27% of all capacity, losers included) are compatible. Most winners bid far below the cut-off of the
  realised field; in the two field cells where the minimum tolerance is computed (risk neutral), the incompatible offers
  would need a median tolerance of 4.7 EUR/MWh (s = v = 0) and 3.3 EUR/MWh (s = 4, v = 0.2), 90th percentile
  9.2 and 7.9.
  *Interpretation.* Under deterministic realised-field beliefs (s = v = 0) this is largely mechanical: if p̄ᵢ
  is the highest winning bid of offer i against the realised rivals, CE(p̄ᵢ) − CE(pᵢ) = p̄ᵢ − pᵢ for every θ
  and r, so any inframarginal winner fails a small hindsight-regret test. A sealed bid maximises expected,
  not ex-post, payoff. The informative statement is therefore how much ex-ante uncertainty a belief family
  must contain before winners become compatible — not that bidders were irrational or held a particular
  expectation. The expressions of interest published by GSE before the bids are a candidate source for
  disciplining that uncertainty; not yet used.
* **Risk does little (for `field` beliefs with s ≤ 4); beliefs do a lot.** For `field` beliefs with s ≤ 4, raising r from 1 to 3 changes the
  number of compatible offers by at most 24; larger common shifts (`field`, s = 6, v = 0: 222 winners, 46–47%
  of capacity) and the `bootstrap` population (up to 422 winners, 84% of capacity) raise it much more.
* **Robust across the whole grid** (per offer: for every scenario there is *some* θ, i.e. ∀λ ∃θ_λ — not one
  common θ) (`sibr_v0_2_compatibility_robust.csv`): 433 winners are compatible under
  *some* scenario, only 5 under *every* scenario (losers: 232 and 223).
* **Monte Carlo precision** (`sibr_v0_2_mc_precision.csv`, 5 seeds × 2,000 draws, s = 4, v = 0.2):
  `field` 303–317 compatible offers (71–85 winners); `bootstrap` 535–564 (303–332 winners). Individual
  classifications near the boundary change with the seed; the number of compatible winners varies by up to
  about 17% (relative) between seeds.
* **Ties and the 5% rule inside beliefs.** Ranking the focal bid before instead of after equal-priced rivals
  leaves the number of compatible offers unchanged in the two central cells and moves the median interval width by
  at most 0.04 EUR/MWh (6.65 → 6.61, `bootstrap`) (`sibr_v0_2_tie_sensitivity.csv`). In every simulated field of every
  scenario the capacity priced below PE is at least 4,393 MW, far above the 1,050 MW trigger, so the 5% rule
  never applies inside the belief simulations.

## 3b. Synthetic worlds (`results/sibr_v0_2_synthetic.csv`)
True θ drawn 0–12 EUR/MWh below the observed bids; bids generated by iterated pay-as-bid best response
(5 rounds, 1,000 draws, final regret audit); recovered with an independent random stream (2,000 draws).
* World with s = 4, v = 0.2 (generation converged: mean regret 0.004, max 0.08 EUR/MWh): coverage of the
  true θ is **0.98** with the correct beliefs at ε = 0.10 (1.00 at ε = 0.50), but **0.24–0.58** with
  misspecified beliefs (0.64–1.00 at ε = 0.50, with much wider sets).
* World with s = 0, v = 0.2: iterated best response does **not** converge (mean regret 2.9, max 8.2 EUR/MWh),
  so this world is not an equilibrium and its coverage figures are not a validation; reported for completeness.
* Lesson: in these experiments, true-type containment is high with the correct beliefs and low with
  misspecified ones, while the sets stay non-empty — misspecification is not detected by empty sets. Hence the
  release reports scenario families, not θ estimates.

## 4. Pricing-rule scenarios (`results/sibr_v0_2_mechanism_scenarios.csv`)
For 4 belief cells (risk neutral) × 5 selections of θ inside the compatible intervals (lower end, midpoint,
upper end, two random draws), compatible offers best-respond iteratively (beliefs re-simulated from the current
profile with common random numbers, final in-sample regret audit) under pay-as-bid and under uniform pricing (all admitted
offers paid the last admitted price; an admitted offer is paid max(c, b), with c computed including its own
capacity, so a marginal bidder can raise the price and can displace rivals). Non-rationalised offers keep their
observed bids (declared contamination model).
* **Anchoring.** Under `field` beliefs 397–438 of the 474 observed winners are not rationalised and keep their
  bids (165 under `bootstrap`). The pay-as-bid fit (463–490 admitted, average base price 55.96–57.37 EUR/MWh;
  observed 474 and 56.825) is therefore largely mechanical and is **not** validation.
* In **all 20 scenarios** the uniform price (60.55–62.67 EUR/MWh) exceeds the pay-as-bid MW-weighted average
  base price by 3.7–6.1 EUR/MWh, and the payment index ((price + ρ) × supported capacity) is 9.0–12.9% higher.
  Final-round audits (in-sample: same draws and bid lattice as the last optimisation round): mean regret
  ≤ 0.07 EUR/MWh in every scenario; maximum individual regret 1.01 (pay-as-bid) and 0.11 (uniform).
* Read as: *within this scenario family*, the steep bottom of the demand curve keeps the marginal price at
  60.55–62.67 EUR/MWh under uniform pricing, so paying everybody the marginal price costs more than the shaded pay-as-bid prices.
  It is **not** a policy estimate: no equilibrium is certified, portfolios and share choices are fixed,
  non-rationalised offers are not modelled, and the index is not a discounted support cost. The gap is close to an
  accounting identity: in the observed round the last price minus the MW-weighted average base price is already
  62.68 − 56.83 = 5.85 EUR/MWh. Decomposed, the index ratio is admitted MW +0–5% and price per supported MWh +6–11%.

## 5. Review history
The corrections made after the external reviews are listed in [`CHANGELOG.md`](../CHANGELOG.md).

## 6. Next (working paper)
Applicant/parent portfolios with joint deviations; the share decision as a first stage; beliefs disciplined
by the expression-of-interest data and other rounds; certified regret of counterfactual profiles; a
contract-level cost accounting (energy, two-way settlement, discounting); validation on a later round.

## Privacy of the intervals
The compatible intervals are scenario artefacts that anyone can regenerate from the public tables and the code; they are
not estimates of any firm's costs, reservation prices or beliefs, and only aggregates are released.

## References
- Anatolitis, V., Welisch, M. (2017). Putting renewable energy auctions into action – An agent-based model of onshore wind
  power auctions in Germany. *Energy Policy* 110, 394–402. doi:10.1016/j.enpol.2017.08.024
- Haile, P. A., Tamer, E. (2003). Inference with an incomplete model of English auctions. *Journal of Political Economy*
  111(1), 1–51. doi:10.1086/344801
- Hortaçsu, A., McAdams, D. (2010). Mechanism choice and strategic bidding in divisible good auctions: an empirical analysis
  of the Turkish treasury auction market. *Journal of Political Economy* 118(5), 833–865. doi:10.1086/657948
- Kastl, J. (2011). Discrete bids and empirical inference in divisible good auctions. *Review of Economic Studies* 78(3),
  974–1014. doi:10.1093/restud/rdq024
- Pakes, A., Porter, J., Ho, K., Ishii, J. (2015). Moment inequalities and their application. *Econometrica* 83(1),
  315–334. doi:10.3982/ECTA6865
- Welisch, M., Kreiss, J. (2019). Uncovering bidder behaviour in the German PV auction pilot: insights from agent-based
  modeling. *The Energy Journal* 40(6), 23–40. doi:10.5547/01956574.40.6.mwel
- Lamp, S., Samano, M., Tiedemann, S. (2024). Firms' bidding behavior in a new market: evidence from renewable energy
  auctions. SSRN working paper. doi:10.2139/ssrn.4780866
- Hara (2026). Encouraging renewable investment: risk sharing using auctions. SSRN working paper. doi:10.2139/ssrn.7631078
