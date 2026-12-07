"""Capacity counting vs contract coverage in PC_FTV_2025_01 (mechanical result, no behavioural assumption).

Rule. For plants above 1 MW the two-way contract covers at most 95% of the energy produced:
h(s) = min(0.95, s), s = requested share of nominal capacity K (DM 30/12/2024 art. 11(8), PDF p. 19).
The quota, however, counts the requested capacity q = s*K (DM art. 7(4); Operating Rules A.4.5).
Counterfactual counting rule: q' = min(q, 0.95*K) for new builds above 1 MW (upgrades unchanged,
because their nominal capacity includes the existing plant). Prices, priorities and demand curve unchanged.

Proposition 1 and Remark 2 with all their conditions: docs/capacity_counting.md. The successor scheme
(FER X definitivo, GSE Operating Rules Part A of 3 November 2026, approved by DD MASE 119/2026, par. A.2.2)
counts the "admissible quota" = min(requested quota, 95% of nominal capacity, ...): this script quantifies
what that rule would have changed in 2025, at frozen bids.
"""
import csv, dataclasses
from pathlib import Path
import ranking_2025 as rk

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "gse_pc_ftv_2025_01_tables_ABCD.csv"
OUT = ROOT / "results" / "capacity_counting_95.csv"
CAP = 0.95

def counted_at_95(bids, raw):
    out = []
    for b in bids:
        r = raw[b.code]; K = float(r["kw_nominal"]) / 1000.0
        if r["intervention"] == "Nuova Costruzione" and K > 1.0:
            out.append(dataclasses.replace(b, mw=min(b.mw, CAP * K)))
        else:
            out.append(b)
    return out

def run():
    with RAW.open(encoding="utf-8") as fh:
        raw = {r["request_code"]: r for r in csv.DictReader(fh)}
    bids = rk.load(("A", "C"))
    base = rk.clear(bids); alt = rk.clear(counted_at_95(bids, raw))
    A = {b.code for b in base["accepted"]}; A2 = {b.code for b in alt["accepted"]}
    alt_mw = {b.code: b.mw for b in counted_at_95(bids, raw)}
    new = [b for b in alt["accepted"] if b.code not in A]
    row = {"admitted_observed": len(A), "admitted_95": len(A2), "winners_lost": len(A - A2),
           "counted_mw_observed": round(base["mw"], 5), "counted_mw_95": round(alt["mw"], 5),
           "freed_mw_on_observed_winners": round(sum(b.mw - alt_mw[b.code] for b in base["accepted"]), 5),
           "new_admitted": len(new), "new_counted_mw": round(sum(alt_mw[b.code] for b in new), 4),
           "new_nominal_mw": round(sum(float(raw[b.code]["kw_nominal"]) / 1000 for b in new), 2),
           "last_price_observed": round(base["last_price"], 5), "last_price_95": round(alt["last_price"], 5),
           "rule5_binding_95": alt["rule5_binding"],
           "observed_winners_full_share": sum(1 for b in base["accepted"] if abs(b.mw * 1000 - float(raw[b.code]["kw_nominal"])) < 1e-6),
           "observed_winners_full_share_above_1MW": sum(1 for b in base["accepted"] if abs(b.mw * 1000 - float(raw[b.code]["kw_nominal"])) < 1e-6 and float(raw[b.code]["kw_nominal"]) > 1000)}
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row)); w.writeheader(); w.writerow(row)
    return row

if __name__ == "__main__":
    print(run())
