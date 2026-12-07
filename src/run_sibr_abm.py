"""SIBR-ABM v0.2 result tables: results/sibr_v0_2_*.csv (aggregates only; no per-offer interval is written).
Usage: python src/run_sibr_abm.py [--quick]. All settings are written to results/sibr_v0_2_config.csv.
--quick is a smoke test: it writes to results/quick/ and never overwrites the released tables."""
import csv, random, sys, time
from collections import defaultdict
from pathlib import Path
import sibr_abm as s

OUT = Path(__file__).resolve().parents[1] / "results"
AREA = {10.0: "North", 4.0: "Centre", 0.0: "South_Islands"}

def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("wrote", name, len(rows), "rows", flush=True)

def q(xs, f):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(f * len(xs)))], 2) if xs else None

def main(quick=False):
    global OUT
    if quick:
        OUT = OUT / "quick"
    t0 = time.time()
    bids, meta = s.field()
    pr = s.observed_prices(bids); mw = [b.mw for b in bids]
    winner = [b.table == "A" for b in bids]
    g = s.price_grid(pr)
    draws = 300 if quick else s.B_DRAWS
    beliefs = s.BELIEFS[:4] if quick else s.BELIEFS
    MIN_EPS_CELLS = {("field", 0.0, 0.0), ("field", 4.0, 0.2), ("bootstrap", 4.0, 0.2)}
    write("sibr_v0_2_config.csv", [{"eps": s.EPS, "draws": draws, "seed": s.SEED, "price_grid_points": len(g),
          "grid_low_eur_mwh": s.GRID_LO, "risk_r": " ".join(map(str, s.RISK)),
          "beliefs": " ".join("/".join(map(str, b)) for b in beliefs),
          "theta_support": "0 <= theta <= observed price", "rivals": "leave-self-out (focal offer removed)",
          "tie_convention": "entrant after equal prices", "synthetic_true_theta": "observed price - U(0,12), seed 7",
          "synthetic_generation": "iterated PAB best response, 5 rounds, seed 555", "synthetic_recovery_seed": 999,
          "mechanism_iterations": 5, "mechanism_draws": 150 if quick else 500, "mechanism_seed": s.SEED,
          "regret_audit": "in-sample: same draws and bid lattice as the last optimisation round"}])
    # 1. compatibility over the declared scenario grid
    grid_rows, area_rows, compat = [], [], {}
    for bel in beliefs:
        sim = s.simulate(pr, mw, bel, g, draws=draws)
        C = s.curves_from(sim, g)
        for r in s.RISK:
            Is = [s.Identifier(g, C[i], r) for i in range(len(pr))]
            iv = [Is[i].interval(pr[i]) for i in range(len(pr))]
            compat[(bel, r)] = iv
            ok = [x for x in iv if x]
            reg = sorted(Is[i].min_eps(pr[i]) for i in range(len(pr)) if iv[i] is None) \
                if (bel in MIN_EPS_CELLS and r == 1.0) else []
            w = [x[1] - x[0] for x in ok]
            grid_rows.append({"belief_mode": bel[0], "price_shift": bel[1], "participation_unc": bel[2], "r": r,
                "offers": len(iv), "compatible": len(ok), "share_compatible": round(len(ok) / len(iv), 3),
                "share_mw_compatible": round(sum(m for m, x in zip(mw, iv) if x) / sum(mw), 3),
                "compatible_winners": sum(1 for x, wn in zip(iv, winner) if x and wn),
                "compatible_losers": sum(1 for x, wn in zip(iv, winner) if x and not wn),
                "width_p25": q(w, .25), "width_median": q(w, .5), "width_p75": q(w, .75),
                "lo_median": q([x[0] for x in ok], .5), "hi_median": q([x[1] for x in ok], .5),
                "min_eps_incompatible_median": q(reg, .5), "min_eps_incompatible_p90": q(reg, .9),
                "min_mw_below_PE_in_draws": round(sim["min_below_pe"], 1)})
            by = defaultdict(list)
            for m, x in zip(meta, iv): by[AREA[m["rho"]]].append(x)
            for k in ("North", "Centre", "South_Islands"):
                okk = [x for x in by[k] if x]
                area_rows.append({"belief_mode": bel[0], "price_shift": bel[1], "participation_unc": bel[2], "r": r,
                    "area": k, "offers": len(by[k]), "compatible": len(okk),
                    "lo_p25": q([x[0] for x in okk], .25), "lo_median": q([x[0] for x in okk], .5),
                    "hi_median": q([x[1] for x in okk], .5), "hi_p75": q([x[1] for x in okk], .75)})
        print(bel, round(time.time() - t0), "s", flush=True)
    write("sibr_v0_2_compatibility_grid.csv", grid_rows)
    write("sibr_v0_2_compatibility_by_area.csv", area_rows)
    keys = list(compat); n = len(pr)
    def cnt(fn, sel): return sum(1 for i in range(n) if sel(i) and fn(compat[k][i] for k in keys))
    write("sibr_v0_2_compatibility_robust.csv", [{"scenarios": len(keys), "offers": n,
        "compatible_under_some": cnt(any, lambda i: True), "compatible_under_every": cnt(all, lambda i: True),
        "winners_under_some": cnt(any, lambda i: winner[i]), "winners_under_every": cnt(all, lambda i: winner[i]),
        "losers_under_some": cnt(any, lambda i: not winner[i]), "losers_under_every": cnt(all, lambda i: not winner[i])}])
    # 1b. tie-convention sensitivity: entrant ranked BEFORE equal-priced rivals (central cells, r = 1)
    tie = []
    for bel in (("field", 4.0, 0.2), ("bootstrap", 4.0, 0.2)):
        for after in (True, False):
            s.TIE_AFTER = after
            C = s.curves_from(s.simulate(pr, mw, bel, g, draws=draws), g)
            iv = [s.Identifier(g, C[i], 1.0).interval(pr[i]) for i in range(n)]
            tie.append({"belief_mode": bel[0], "price_shift": bel[1], "participation_unc": bel[2],
                        "tie_convention": "after" if after else "before", "compatible": sum(1 for x in iv if x),
                        "compatible_winners": sum(1 for x, wn in zip(iv, winner) if x and wn),
                        "width_median": q([x[1] - x[0] for x in iv if x], .5)})
    s.TIE_AFTER = True
    write("sibr_v0_2_tie_sensitivity.csv", tie)
    # 2. Monte Carlo precision (5 seeds) on two cells
    mc = []
    for bel in (("field", 4.0, 0.2), ("bootstrap", 4.0, 0.2)):
        for seed in range(3 if quick else 5):
            C = s.curves_from(s.simulate(pr, mw, bel, g, draws=draws, seed=1000 + seed), g)
            for r in (1.0, 2.0):
                iv = [s.Identifier(g, C[i], r).interval(pr[i]) for i in range(n)]
                ok = [x for x in iv if x]
                mc.append({"belief_mode": bel[0], "price_shift": bel[1], "participation_unc": bel[2], "draws": draws,
                           "seed": 1000 + seed, "r": r, "compatible": len(ok),
                           "compatible_winners": sum(1 for x, wn in zip(iv, winner) if x and wn),
                           "width_median": q([x[1] - x[0] for x in ok], .5)})
    write("sibr_v0_2_mc_precision.csv", mc)
    # 3. synthetic worlds: bids generated by iterated pay-as-bid best response with known theta (seed A),
    #    recovered with an independent random stream (seed B) under correct and misspecified beliefs
    syn = []
    rnd = random.Random(7)
    true_theta = [p - rnd.uniform(0.0, 12.0) for p in pr]
    gen_draws = 200 if quick else 1000
    for true_bel in (("field", 0.0, 0.2), ("field", 4.0, 0.2)):
        gen, path, audit = s.iterate("pab", true_theta, [True] * n, bids, true_bel, 1.0, iters=5,
                                     draws=gen_draws, seed=555)
        gg = s.price_grid(gen)
        for assumed in (true_bel, ("field", 6.0, 0.4), ("bootstrap", 2.0, 0.0)):
            C = s.curves_from(s.simulate(gen, mw, assumed, gg, draws=draws, seed=999), gg)
            for eps in (0.10, 0.50):
                iv = [s.Identifier(gg, C[i], 1.0, eps=eps).interval(gen[i]) for i in range(n)]
                ok = [(x, t) for x, t in zip(iv, true_theta) if x]
                cov = sum(1 for x, t in ok if x[0] - 1e-6 <= t <= x[1] + 1e-6)
                syn.append({"true_belief": "/".join(map(str, true_bel)), "assumed_belief": "/".join(map(str, assumed)),
                    "eps": eps, "gen_draws": gen_draws, "rec_draws": draws, "gen_last_change": round(path[-1][3], 3),
                    "gen_audit_mean_regret": round(audit[0], 4), "gen_audit_max_regret": round(audit[1], 4),
                    "bids_at_ceiling": sum(1 for b in gen if b >= gg[-1] - 1e-9), "compatible": len(ok),
                    "coverage_among_compatible": round(cov / max(1, len(ok)), 3), "coverage_all": round(cov / n, 3),
                    "width_median": q([x[1] - x[0] for x, _ in ok], .5)})
            print(syn[-1], flush=True)
    write("sibr_v0_2_synthetic.csv", syn)
    # 4. pricing-rule scenarios (risk neutral): pay-as-bid vs uniform on the same thetas
    mech = []
    cells = [("field", 4.0, 0.2), ("bootstrap", 4.0, 0.2), ("field", 6.0, 0.4), ("field", 2.0, 0.0)]
    for bel in (cells[:1] if quick else cells):
        iv = compat.get((bel, 1.0))
        if iv is None:
            C = s.curves_from(s.simulate(pr, mw, bel, g, draws=draws), g)
            iv = [s.Identifier(g, C[i], 1.0).interval(pr[i]) for i in range(n)]
        strat = [x is not None for x in iv]
        for sel in ("lo", "mid", "hi", "rand1", "rand2"):
            rr = random.Random({"rand1": 1, "rand2": 2}.get(sel, 0))
            th = [p if x is None else {"lo": x[0], "hi": x[1], "mid": (x[0] + x[1]) / 2}.get(sel, rr.uniform(x[0], x[1]))
                  for x, p in zip(iv, pr)]
            d = 150 if quick else 500
            pb, pp, ap_ = s.iterate("pab", th, strat, bids, bel, 1.0, iters=5, draws=d)
            ad, mp, lp, r5p = s.clear_profile(bids, pb)
            ub, pu, au_ = s.iterate("uniform", th, strat, bids, bel, 1.0, iters=5, draws=d)
            adu, mu, lu, r5u = s.clear_profile(bids, ub)
            avg_p = sum(p * b.mw for p, b, a in zip(pb, bids, ad) if a) / mp
            mech.append({"belief_mode": bel[0], "price_shift": bel[1], "participation_unc": bel[2], "theta_selection": sel,
                "strategic_offers": sum(strat), "observed_winners_frozen": sum(1 for x, wn in zip(strat, winner) if wn and not x),
                "pab_admitted": sum(ad), "pab_mw": round(mp, 1), "pab_last": round(lp, 3),
                "pab_avg_base_price_mw_weighted": round(avg_p, 3), "pab_last_change": round(pp[-1][3], 3),
                "pab_audit_mean_regret": round(ap_[0], 4), "pab_audit_max_regret": round(ap_[1], 4),
                "pab_index": round(s.payment_index(bids, meta, pb, ad)),
                "uni_admitted": sum(adu), "uni_mw": round(mu, 1), "uni_price": round(lu, 3),
                "uni_last_change": round(pu[-1][3], 3), "uni_audit_mean_regret": round(au_[0], 4),
                "uni_audit_max_regret": round(au_[1], 4),
                "uni_index": round(s.payment_index(bids, meta, ub, adu, uniform_price=lu)),
                "rule5_binding_any": r5p or r5u,
                "uni_price_minus_pab_avg": round(lu - avg_p, 3)})
            mech[-1]["index_ratio_uni_pab"] = round(mech[-1]["uni_index"] / mech[-1]["pab_index"], 4)
            print(mech[-1], round(time.time() - t0), "s", flush=True)
    write("sibr_v0_2_mechanism_scenarios.csv", mech)
    ao, mo, lo, _ = s.clear_profile(bids, pr)
    write("sibr_v0_2_observed.csv", [{"admitted": sum(ao), "mw": round(mo, 2), "last": round(lo, 5),
          "avg_base_price_mw_weighted": round(sum(p * b.mw for p, b, a in zip(pr, bids, ao) if a) / mo, 3),
          "payment_index": round(s.payment_index(bids, meta, pr, ao))}])
    print("total", round(time.time() - t0), "s")

if __name__ == "__main__":
    main(quick="--quick" in sys.argv)
