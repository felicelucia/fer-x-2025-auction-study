# SIBR-ABM v2 — model specification (draft, not implemented)

Set-Identified Best-Response agent-based model for the FER X 2025 solar auction (PC_FTV_2025_01).
Status: specification for review (longer-term plan). The subset implemented in v0.2 — with the corrections
found in review — is documented in `docs/sibr_abm_v0_2.md`. Nothing here is estimated yet. Labels: [RULE] = primary source,
[ASSUMPTION] = maintained hypothesis to be tested.

## 1. Players, timing, information

- **Players** are parent groups g = 1..G. Each group controls a set of projects J_g (SPVs mapped to
  parents; mapping documented separately). [ASSUMPTION: centralised decisions within a parent; tested
  against the alternative of independent SPVs.]
- **Stage 1 (3 June – 1 July 2025): share commitment.** For each project j the group declares the
  requested capacity q_j = s_j · K_j, s_j ∈ (0, 1], K_j nominal capacity. Irrevocable for the auction
  [RULE: Operating Rules p. 32]. Information set I_1: public rules, demand curve parameters, own projects.
- **Stage 2 (14 July – 12 September 2025): price.** Given q_j, the group submits rebate r_j, i.e. price
  p_j = PES · (1 − r_j), PES = 90.689 EUR/MWh [RULE: Bando p. 2]. Information set I_2 ⊇ I_1.
- **Clearing** C(p, q): exact replica of DM art. 7 and Operating Rules A.4.2/A.4.5 (demand curve 600 /
  1,000 / 8,000 MW, six tie-break criteria, 5% rule), already reproduced offer by offer (tests/).

## 2. Payoff of a project (risk-neutral baseline)

For project j with discounted annual generation E_j (per MW), the support covers the energy share
h(s_j) = min(0.95, s_j) for K_j > 1 MW [RULE: DM art. 11(8)]. With award indicator W_j(p, q):

  Π_j = W_j · [ h(s_j) · K_j · E_j · (p_j + ρ_j − m_j) ] + V_j^0 − κ · q_j − F_j(q_j)

- ρ_j: regional addition (+10 North, +4 Centre) paid after the ranking [RULE: DM Annex 1 §2].
- m_j: expected merchant (or PPA) value per MWh of the supported energy — the two-way contract replaces it.
- V_j^0: value of the project without support (build merchant/PPA, wait, sell, abandon). Constant across
  price deviations, so it **cancels** from stage-2 inequalities.
- κ · q_j: cost of the provisional deposit, 5% of q_j × 900 EUR/kW [RULE: Operating Rules p. 37], times
  an opportunity rate. F_j: capitalisation/financing requirement [RULE: Operating Rules pp. 20–21].

**Identified object.** Only the term multiplied by W_j changes with the price, so stage-2 inequalities
identify bounds on the *reservation price* θ_j ≡ m_j − ρ_j: the lowest base price at which winning the
contract is worth it for j. If the plant is built anyway, construction cost cancels and θ_j is the value of
the merchant/PPA alternative, not LCOE. If the plant is built only when it wins, θ_j also contains the
build decision and an explicit bridge to LCOE (via V_j^0) is required. Engineering costs therefore enter
only through that stated bridge; they are **not** intersected with θ_j directly.

## 3. Beliefs

Group g's stage-2 belief about rivals: distribution of rival (p, q) vectors built by resampling **whole
rival groups** (not offers), excluding g, from the observed eligible set, within strata (size class,
macro-area). Stage-1 belief uses the same object without conditioning on realised rival shares.
[ASSUMPTION: rivals' groups are exchangeable within strata; sensitivity to strata definition reported.]

Award probability for a deviation: P_g(p', q) = Pr_{rivals}[ j ∈ C(p'_j, p_−g) ], computed by Monte Carlo
through the exact clearing.

## 4. Identification (stage 2, conditional on observed shares)

Observed prices are ε-best responses:

  E[Π_g(p_g^obs, q_g)] ≥ E[Π_g(p', q_g)] − ε   for all p' in a grid of joint deviations
  (single-project ticks near allocation changes, and joint portfolio moves).

Each inequality is linear in θ_g, so the identified set Θ_I(ε) is a convex polytope per group,
intersected with external bounds Θ_ext (engineering, capture prices). ε is fixed **before** looking at
the data. Empty sets are reported, not removed.

Stage 1 (shares) adds restrictions only under an explicit model of the stage-2 continuation; v2
treats shares descriptively in the first estimation and adds stage-1 inequalities as an extension.

## 5. Counterfactual mechanisms

Mechanisms M ∈ {pay-as-bid (baseline), uniform price, premium in ranking as p+ρ, premium in ranking as
p−ρ, no premium, alternative demand curve}. For each M:

- keep the **same** Bayesian game (beliefs over rival types, not realised rival bids);
- solve ε-equilibria by iterated best response from several starting points (observed bids, cost-plus
  markup, truthful) and random update orders; report all fixed points and max regret;
- outcome set Y_M = { Y(M, θ, σ) : θ ∈ Θ_I, σ ∈ Eq(M, θ) }; report its bounds (outer bounds if exact
  ones are infeasible) and compare mechanisms on the **same** θ draws.

Outcomes: support cost (discounted net payments), supported energy, MW by macro-area, rents
(where identified).

## 6. Validation plan

1. Monte Carlo on synthetic worlds with known θ: width and coverage of Θ_I with one round.
2. Rationalisability: ε_min over admissible specifications; reject if above the pre-set tolerance.
3. Held-out whole groups: predict their (p, s) from observables only (requires θ = f(zone, size, ...) + u).
4. Ablations: resampling without optimisation; cost-plus-markup; price-only with fixed shares;
   independent SPVs vs parent portfolios.
5. Frozen forecast for a later round, issued before the relevant deadlines.

## 7. Related work

Closest: Häfner (2023, doi:10.3982/QE1907); McAdams (2008, doi:10.1016/j.jeconom.2008.07.003);
Hortaçsu & McAdams (2010, doi:10.1086/657948); Lamp, Samano & Tiedemann (2024, doi:10.2139/ssrn.4780866);
Hara (2026, doi:10.2139/ssrn.7631078); Anatolitis & Welisch (2017, doi:10.1016/j.enpol.2017.08.024);
Welisch & Kreiss (2019, doi:10.5547/01956574.40.6.mwel); Kácsor (2021, doi:10.3390/en14020516);
Kell et al. (2023, doi:10.1016/j.apenergy.2023.120645); Pakes et al. (2015, doi:10.3982/ECTA6865);
Chapman, McAdams & Paarsch (2007, doi:10.1257/aer.97.2.455).
