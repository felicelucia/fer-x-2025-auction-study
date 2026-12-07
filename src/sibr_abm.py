"""SIBR-ABM v0.2 — Set-Identified Best-Response analysis of the FER X 2025 PV auction (PC_FTV_2025_01).
Python standard library only. Specification and scope: docs/sibr_abm_v0_2.md.

What the code does (and what it does not claim)
-----------------------------------------------
1. Mechanism. All allocations go through the authoritative clearing `ranking_2025.clear` (merit order,
   six tie-break criteria, 5% rule, sloped demand curve, last offer admitted in full). Bids are legal rebates
   on PES with three decimals. Belief simulations use an equivalent fast admission test (verified against
   `ranking_2025.clear` in tests/test_sibr_abm.py for entrants priced differently from every rival; at exact
   ties it uses the entrant-after convention instead of the official priority criteria).
2. Agents. One agent per eligible offer (tables A + C); the capacity share is fixed at its committed value
   (stage 2 only). Portfolio decisions are out of scope.
3. Payoff. If admitted, an offer earns p + rho - m per MWh (rho: regional correction paid after the ranking;
   m: value of the best alternative). Only theta = m - rho (reservation base price) enters; payoff = p - theta.
4. Beliefs (a declared scenario family, NOT estimated). For each focal offer the rivals are simulated and
   the focal offer's own copies are removed (leave-self-out). Mode "field": draw round(n*U(1-v,1)) of the n
   observed offers without replacement, then drop the focal offer, so each other offer is present with
   probability about U(1-v,1) and with v = 0 the rivals are exactly the other n-1 offers. Mode "bootstrap"
   (a thinned bootstrap of a hypothetical population): draw M = round((n-1)*U(1-v,1+v)) offers with
   replacement from all n, then drop the focal copies (on average M(n-1)/n rivals remain). Both add a common
   price shift U(-s,+s), mapped back to the legal lattice. Ties between the focal bid and a rival price are
   resolved with the focal offer ranked after the rival (TIE_AFTER, conservative; the official priority
   criteria are not modelled inside beliefs; results/sibr_v0_2_tie_sensitivity.csv reports the other
   convention). Scenarios: BELIEFS.
5. Preferences. Power utility on a non-negative margin gives the certainty equivalent
        CE(p; theta) = P(p)**r * (p - theta),   r >= 1   (r = 1: risk neutral; r = 1/alpha),
   which is linear in theta. The tolerance eps is a certainty equivalent in EUR/MWh for every r. For a
   deviation p_j below theta the formula is extended linearly; the corresponding constraint is then slack
   (CE(p0) >= 0 > CE(p_j)), so the extension does not change the identified set.
6. Identification. theta is compatible with the observed bid p0 iff p0 is an eps-best response among the
   evaluated legal bids p_j (a 0.05 EUR/MWh grid plus every observed price):
        (P_j**r - P_0**r) * theta >= P_j**r p_j - P_0**r p0 - eps   for all j,   0 <= theta <= p0.
   Each inequality is a half-line, so the compatible set is an exact interval (given P) or empty.
   Empty = "not rationalised under this scenario", not "irrational"; we also report the minimum eps that
   would rationalise each offer (its regret).
7. Counterfactuals are scenario outcomes, not equilibria nor outer bounds: rationalised offers best-respond
   (iteratively, beliefs re-estimated from the current field) under pay-as-bid and under uniform pricing
   (pay-as-clear: everyone is paid the last admitted price, which a marginal bidder can raise);
   non-rationalised offers keep their observed bids (contamination model, declared).
"""
import bisect
import csv
import math
import dataclasses
import random
from pathlib import Path

import ranking_2025 as rk

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "gse_pc_ftv_2025_01_tables_ABCD.csv"
PROCESSED = ROOT / "data" / "processed" / "pc_ftv_2025_01_offers.csv"

# ---- declared scenario family (docs/sibr_abm_v0_2.md, "Scenario grid") ----
EPS = 0.10                                   # EUR/MWh, certainty equivalent
BELIEFS = [(mode, s, v) for mode in ("field", "bootstrap")
           for s in (0.0, 2.0, 4.0, 6.0) for v in (0.0, 0.2, 0.4)]
RISK = (1.0, 1.5, 2.0, 3.0)                  # exponent r on the award probability (r = 1/alpha)
B_DRAWS = 2000
PRICE_STEP = 0.05
GRID_LO = 40.0
SEED = 20251212


# ------------------------------------------------------------------ data and legal bids
def field():
    """Eligible offers (A + C) as ranking_2025.Bid objects, plus rho and committed share s."""
    with PROCESSED.open(encoding="utf-8") as fh:
        rho = {r["request_code"]: float(r["regional_correction_eur_mwh"]) for r in csv.DictReader(fh)}
    with RAW.open(encoding="utf-8") as fh:
        raw = {r["request_code"]: r for r in csv.DictReader(fh)}
    bids = rk.load(("A", "C"))
    missing = [b.code for b in bids if b.code not in rho]
    if missing:
        raise ValueError(f"missing regional correction for {missing[:3]}")
    meta = [{"rho": rho[b.code], "vat": raw[b.code]["vat"],
             "s": float(raw[b.code]["kw_quota_art38"]) / float(raw[b.code]["kw_nominal"])} for b in bids]
    return bids, meta


TICKS = 100000                                   # rebate in thousandths of a percent ([RO] A.4.3.6: 3 decimals)


def tick_price(t):
    """Price of the legal rebate t/1000 % on PES. The single price function used everywhere, so that equal
    rebates give bit-identical prices (exact ties)."""
    return rk.PES * (1.0 - t / TICKS)


def to_tick(p):
    return min(TICKS, max(0, int(round(TICKS * (1.0 - p / rk.PES)))))


def legal_price(p):
    """Legal price closest to p, within [0, PES]."""
    return tick_price(to_tick(p))


def with_price(b, p):
    return dataclasses.replace(b, rebate_pct=to_tick(p) / 1000.0)


def price_grid(observed):
    """Bid lattice: every 55 ticks (about 0.05 EUR/MWh) from PES down to about 40 EUR/MWh, plus the observed bids."""
    lo_tick = to_tick(GRID_LO)
    ticks = set(range(0, lo_tick + 1, 55)) | {to_tick(p) for p in observed}
    return sorted(tick_price(t) for t in ticks)


# ------------------------------------------------------------------ beliefs: award probability P(p)
def _admitted(p, ps, cum, qtot):
    """Entrant at price p, ranked after rivals with an equal price (conservative tie convention).
    Equivalent to ranking_2025.clear for a strictly higher-priced entrant (see tests)."""
    k = bisect.bisect_right(ps, p)
    q_before = cum[k] if k < len(cum) else qtot
    return q_before < rk.Q_MAX and p <= rk.demand_price(q_before)


def _draw_rivals(rnd, pool_size, n_rivals, mode, v):
    """Indices into a pool of `pool_size` offers: `field` = subsample without replacement of size
    n_rivals*U(1-v,1); `bootstrap` = n_rivals*U(1-v,1+v) draws with replacement."""
    if mode == "field":
        m = min(pool_size, int(round(n_rivals * rnd.uniform(1.0 - v, 1.0))))
        return rnd.sample(range(pool_size), m)
    m = max(1, int(round(n_rivals * rnd.uniform(1.0 - v, 1.0 + v))))
    return [rnd.randrange(pool_size) for _ in range(m)]


def sample_fields(prices, mws, belief, draws=B_DRAWS, seed=SEED, exclude=None):
    """Simulated rival fields (common random numbers): list of (sorted prices, cumulative MW before, total MW).
    Pooled helper (the focal offer is NOT removed); used only by tests and for quick checks. The analysis uses
    `simulate`, which removes the focal offer's own copies."""
    mode, shock, vol = belief
    pool = [i for i in range(len(prices)) if not exclude or i not in exclude]
    rnd = random.Random(seed)
    out = []
    for _ in range(draws):
        idx = [pool[j] for j in _draw_rivals(rnd, len(pool), len(prices) - 1, mode, vol)]
        d = rnd.uniform(-shock, shock) if shock > 0 else 0.0
        pr = sorted(((legal_price(prices[i] + d) if d else prices[i]), mws[i]) for i in idx)
        ps, cum, q = [], [], 0.0
        for p, m in pr:
            ps.append(p); cum.append(q); q += m
        out.append((ps, cum, q))
    return out


def award_curve(fields, g):
    """P(p) on grid g = share of simulated rival fields in which an offer at p is admitted.
    Non-increasing by construction (within a field admission is monotone in p)."""
    hits = [0] * len(g)
    for ps, cum, qt in fields:
        for k, p in enumerate(g):
            if _admitted(p, ps, cum, qt):
                hits[k] += 1
            else:
                break
    return [h / len(fields) for h in hits]


def observed_prices(bids):
    return [tick_price(int(round(b.rebate_pct * 1000))) for b in bids]


TIE_AFTER = True   # entrant ranked after rivals with an equal price (conservative); False = before (sensitivity)


def _threshold_index(g, ps, cum, qt, lo=0, own=None):
    """Largest index k of grid g such that an entrant at g[k] is admitted (-1 if none). `own` = (price,
    removed MW): capacity of the focal offer's own copies, removed from q_before when they rank before p."""
    def adm(p):
        k = bisect.bisect_right(ps, p) if TIE_AFTER else bisect.bisect_left(ps, p)
        qb = cum[k] if k < len(cum) else qt
        if own is not None and (own[0] <= p if TIE_AFTER else own[0] < p):
            qb -= own[1]
        return qb < rk.Q_MAX and p <= rk.demand_price(qb)
    if not adm(g[lo]):
        return lo - 1
    hi = len(g) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if adm(g[mid]):
            lo = mid
        else:
            hi = mid - 1
    return lo


def simulate(prices, mws, belief, g, draws=B_DRAWS, seed=SEED, uniform=False):
    """Simulated rival fields with common random numbers.
    Rival population: mode `field` draws round(n*U(1-v,1)) offers without replacement from the whole field and
    then removes the focal offer, so with v = 0 the rivals are exactly the other n-1 offers; mode `bootstrap`
    draws round((n-1)*U(1-v,1+v)) offers with replacement (hypothetical population) and removes the focal
    offer's own copies. A common shift U(-s,s) is added and rival prices are put back on the legal lattice.
    For each draw and focal offer i we store the admission threshold (largest grid index at which i would be
    admitted, i ranked after equal prices) and, with uniform=True, the uniform settlement floor c: the last
    admitted rival price when i's capacity is ranked before every rival priced above its bid. If i is admitted
    with bid b it is paid max(c, b); this is exact under the clearing rule (rivals priced at or below b are
    ranked before i and cannot set a price above b)."""
    mode, shock, vol = belief
    n = len(prices)
    rnd = random.Random(seed)
    thr = [[] for _ in range(n)]
    cs = [[] for _ in range(n)] if uniform else None
    min_below_pe = float("inf")
    for _ in range(draws):
        idx = _draw_rivals(rnd, n, n if mode == "field" else n - 1, mode, vol)
        d = rnd.uniform(-shock, shock) if shock > 0 else 0.0
        mult = {}
        for i in idx:
            mult[i] = mult.get(i, 0) + 1
        shifted = {i: (legal_price(prices[i] + d) if d else prices[i]) for i in mult}
        pr = sorted((shifted[i], mws[i], i) for i in idx)
        ps, cum, q, owner = [], [], 0.0, []
        for p_, m_, i_ in pr:
            ps.append(p_); cum.append(q); q += m_; owner.append(i_)
        T = _threshold_index(g, ps, cum, q)
        k_pe = bisect.bisect_left(ps, rk.PE)
        min_below_pe = min(min_below_pe, cum[k_pe] if k_pe < len(cum) else q)
        if uniform:
            own_pos = {}
            for j, i_ in enumerate(owner):
                own_pos.setdefault(i_, []).append(j)
        for i in range(n):
            k = mult.get(i)
            own = (shifted[i], k * mws[i]) if k else None
            thr[i].append(max(T, _threshold_index(g, ps, cum, q, lo=max(0, T), own=own)) if k else T)
            if uniform:
                # last admitted rival (own copies are not rivals): position j is admitted iff the capacity
                # ranked before it, with i's own copies removed and i's capacity added, is below the cap and
                # its price does not exceed the demand price there. Over rival positions this is a prefix.
                mine = own_pos.get(i, []) if k else []
                mine_set = set(mine)
                def ok(j):
                    qb = cum[j] + mws[i] - mws[i] * bisect.bisect_left(mine, j)
                    return qb < rk.Q_MAX and ps[j] <= rk.demand_price(qb)
                lo, hi, last = 0, len(ps) - 1, 0.0
                while lo <= hi:
                    mid = (lo + hi) // 2
                    j = mid
                    while j in mine_set and j < hi:          # skip own copies (at most a few)
                        j += 1
                    if j in mine_set:                        # only own copies left in [mid, hi]
                        hi = mid - 1
                        continue
                    if ok(j):
                        last = ps[j]; lo = j + 1
                    else:
                        hi = mid - 1
                cs[i].append(last)
    return {"thr": thr, "c": cs, "draws": draws, "g": g, "gpos": {to_tick(p): k for k, p in enumerate(g)},
            "min_below_pe": min_below_pe}


def curves_from(sim, g):
    """Focal-specific award curves P_i(g[k]) = share of draws with threshold >= k (non-increasing)."""
    out = []
    D = sim["draws"]
    for th in sim["thr"]:
        counts = [0] * (len(g) + 1)
        for T in th:
            counts[T + 1] += 1
        P, acc = [0.0] * len(g), 0
        for k in range(len(g) - 1, -1, -1):
            acc += counts[k + 1]
            P[k] = acc / D
        out.append(P)
    return out


def award_curves_loo(prices, mws, belief, g, draws=B_DRAWS, seed=SEED):
    return curves_from(simulate(prices, mws, belief, g, draws, seed), g)


def uniform_best_response(theta, i, mw_i, sim, g):
    """Risk-neutral best response of offer i under uniform pricing: maximise
    E[1{admitted} (max(c_m, b) - theta)] over lattice bids b >= theta, or lose (payoff 0)."""
    pairs = sorted(zip(sim["thr"][i], sim["c"][i]), reverse=True)
    cs = sorted({c for _, c in pairs})
    pos = {c: k for k, c in enumerate(cs)}
    cnt = [0] * (len(cs) + 1); sm = [0.0] * (len(cs) + 1)       # Fenwick trees over c ranks

    def add(k, c):
        k += 1
        while k <= len(cs):
            cnt[k] += 1; sm[k] += c; k += k & -k

    def query(k):                                                  # count and sum of c with rank < k
        a = b_ = 0.0
        while k > 0:
            a += cnt[k]; b_ += sm[k]; k -= k & -k
        return a, b_
    best, bp, ptr, A, S = 0.0, g[-1], 0, 0, 0.0
    for k in range(len(g) - 1, -1, -1):
        while ptr < len(pairs) and pairs[ptr][0] >= k:
            add(pos[pairs[ptr][1]], pairs[ptr][1]); A += 1; S += pairs[ptr][1]; ptr += 1
        b = g[k]
        if b < theta or A == 0:
            continue
        r_ = bisect.bisect_left(cs, b)                             # c < b  -> paid b ; c >= b -> paid c
        n_lo, s_lo = query(r_)
        payoff = ((S - s_lo) + b * n_lo - theta * A) / sim["draws"]
        if payoff > best + 1e-12:
            best, bp = payoff, b
    return bp


# ------------------------------------------------------------------ identification (exact intervals)
class Identifier:
    def __init__(self, g, P, r=1.0, eps=EPS):
        self.g, self.P, self.r, self.eps = g, P, r, eps
        self.W = [x ** r for x in P]                     # P**r
        self.pos = {to_tick(p): k for k, p in enumerate(g)}

    def interval(self, p0, eps=None):
        """Exact compatible interval [lo, hi] for an offer at p0, or None."""
        eps = self.eps if eps is None else eps
        W0 = self.W[self.pos[to_tick(p0)]]
        lo, hi = 0.0, p0
        for p, W in zip(self.g, self.W):
            coef = W - W0
            rhs = W * p - W0 * p0 - eps
            if coef > 1e-15:
                lo = max(lo, rhs / coef)
            elif coef < -1e-15:
                hi = min(hi, rhs / coef)
            elif rhs > 1e-12:
                return None
            if lo > hi + 1e-12:
                return None
        return (lo, hi)

    def regret(self, p0, theta):
        W0 = self.W[self.pos[to_tick(p0)]]
        return max(W * (p - theta) for p, W in zip(self.g, self.W)) - W0 * (p0 - theta)

    def min_eps(self, p0, step=None):
        """Smallest tolerance (EUR/MWh) at which p0 is an eps-best response for some theta in [0, p0].
        regret(theta) is convex (max of affine functions minus an affine function): ternary search."""
        lo, hi = 0.0, p0
        for _ in range(45):
            m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
            if self.regret(p0, m1) <= self.regret(p0, m2):
                hi = m2
            else:
                lo = m1
        return max(0.0, self.regret(p0, (lo + hi) / 2))

    def best_response(self, theta):
        """Maximises CE over the lattice, including a losing bid (CE = 0): bids below theta are never chosen."""
        best, bp = 0.0, self.g[-1]
        for p, W in zip(self.g, self.W):
            if W <= 0.0:
                break
            if p < theta:
                continue
            v = W * (p - theta)
            if v > best + 1e-12:
                best, bp = v, p
        return bp


# ------------------------------------------------------------------ uniform pricing
# ------------------------------------------------------------------ authoritative clearing of a bid profile
def clear_profile(bids, prices):
    res = rk.clear([with_price(b, p) for b, p in zip(bids, prices)])
    acc = {b.code for b in res["accepted"]}
    return [b.code in acc for b in bids], res["mw"], res["last_price"], res["rule5_binding"]


def payment_index(bids, meta, prices, adm, uniform_price=None):
    """Sum over admitted offers of (paid base price + rho) x supported capacity (MW, DM art. 11(8): 95% energy
    cap for plants > 1 MW applied once, on nominal capacity). Excludes the asbestos correction (up to +27 EUR/MWh
    for 3 declared offers, amount not observable) and is not discounted or energy-weighted: a payment-scale index,
    not a support cost."""
    tot = 0.0
    for b, m, p, a in zip(bids, meta, prices, adm):
        if a:
            nominal = b.mw / m["s"]
            supported = min(0.95, m["s"]) * nominal if nominal > 1.0 else b.mw
            tot += ((uniform_price if uniform_price is not None else p) + m["rho"]) * supported
    return tot


def iterate(mech, thetas, strategic, bids, belief, r=1.0, iters=6, draws=600, seed=SEED, start=None):
    """Iterated best response of the strategic offers under `mech` ('pab' or 'uniform'); other offers keep their
    observed bids (declared contamination model). Each round re-simulates beliefs from the current profile with the
    SAME random numbers (common random numbers), so changes reflect behaviour, not simulation noise.
    Uniform pricing is risk-neutral only (r must be 1). Returns final prices, path
    [(admitted, MW, last price, mean |change|)], and a final audit: mean and max regret (EUR/MWh) of the strategic
    offers' final bids against beliefs simulated from the final profile."""
    if mech == "uniform" and r != 1.0:
        raise ValueError("uniform scenarios are risk-neutral only")
    obs = observed_prices(bids)
    mws = [b.mw for b in bids]
    cur = list(start) if start else [legal_price(t) if (mech == "uniform" and s_) else p
                                     for t, s_, p in zip(thetas, strategic, obs)]
    path = []
    for it in range(iters + 1):
        g = price_grid(cur)
        sim = simulate(cur, mws, belief, g, draws=draws, seed=seed, uniform=(mech == "uniform"))
        if mech == "pab":
            curves = curves_from(sim, g)
            new = [Identifier(g, curves[i], r).best_response(t) if s_ else p
                   for i, (t, s_, p) in enumerate(zip(thetas, strategic, cur))]
        else:
            new = [uniform_best_response(t, i, mws[i], sim, g) if s_ else p
                   for i, (t, s_, p) in enumerate(zip(thetas, strategic, cur))]
        if it == iters:                                            # audit round: regret of current bids
            reg = []
            for i, (t, s_) in enumerate(zip(thetas, strategic)):
                if not s_:
                    continue
                if mech == "pab":
                    I = Identifier(g, curves[i], r)
                    k0, k1 = I.pos[to_tick(cur[i])], I.pos[to_tick(new[i])]
                    reg.append(max(0.0, I.W[k1] * (new[i] - t)) - I.W[k0] * (cur[i] - t))
                else:
                    reg.append(_uniform_payoff(new[i], t, i, mws[i], sim) - _uniform_payoff(cur[i], t, i, mws[i], sim))
            audit = (sum(reg) / max(1, len(reg)), max(reg) if reg else 0.0)
            return cur, path, audit
        adm, mw, last, _ = clear_profile(bids, new)
        ch = [abs(a - b) for a, b, s_ in zip(new, cur, strategic) if s_]
        path.append((sum(adm), round(mw, 2), last, sum(ch) / max(1, len(ch))))
        cur = new


def _uniform_payoff(b, theta, i, mw_i, sim):
    """Expected risk-neutral payoff of lattice bid b under uniform pricing (0 if never admitted)."""
    k = sim["gpos"][to_tick(b)]
    return sum(max(c, b) - theta for T, c in zip(sim["thr"][i], sim["c"][i]) if T >= k) / sim["draws"]
