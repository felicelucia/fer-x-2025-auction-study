"""Descriptive statistics on the requested capacity share (DM 30/12/2024 art. 3(8)).
Share s = kw_quota_art38 / kw_nominal, computed for new builds only: for capacity upgrades
('Potenziamento', 3 rows) the nominal capacity includes the existing plant, so s is not comparable. Output: results/partial_capacity_by_share.csv and
results/partial_capacity_by_size.csv. Descriptive only: no causal interpretation."""
import csv, statistics as st
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "gse_pc_ftv_2025_01_tables_ABCD.csv"
OUT = ROOT / "results"

def share_class(s):
    if abs(s - 1) < 1e-6: return "100%"
    if abs(s - 0.95) < 1e-4: return "95%"
    return "95-100%" if s > 0.95 else "<95%"

def main():
    rows = [r for r in csv.DictReader(RAW.open(encoding="utf-8"))
            if r["intervention"] == "Nuova Costruzione"]  # exclude the 3 capacity upgrades
    for r in rows:
        r["s"] = float(r["kw_quota_art38"]) / float(r["kw_nominal"])
        r["cls"] = share_class(r["s"])
        r["mw_nom"] = float(r["kw_nominal"]) / 1000
    elig = [r for r in rows if r["table"] in ("A", "C")]   # eligible offers that enter the ranking
    OUT.mkdir(exist_ok=True)
    with (OUT / "partial_capacity_by_share.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["share_class", "offers_A_plus_C", "admitted_A", "admission_rate",
                    "median_rebate_pct", "median_nominal_MW", "offers_B", "offers_D"])
        for k in ["100%", "95-100%", "95%", "<95%"]:
            g = [r for r in elig if r["cls"] == k]
            w.writerow([k, len(g), sum(r["table"] == "A" for r in g),
                        round(sum(r["table"] == "A" for r in g) / len(g), 3),
                        round(st.median(float(r["rebate_pct"]) for r in g), 2),
                        round(st.median(r["mw_nom"] for r in g), 2),
                        sum(1 for r in rows if r["table"] == "B" and r["cls"] == k),
                        sum(1 for r in rows if r["table"] == "D" and r["cls"] == k)])
    with (OUT / "partial_capacity_by_size.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["nominal_MW_class", "offers_A_plus_C", "share_100", "share_95_100", "share_95", "share_below_95"])
        for lo, hi in [(0, 5), (5, 10), (10, 20), (20, 50), (50, float("inf"))]:
            g = [r for r in elig if lo <= r["mw_nom"] < hi]
            c = Counter(r["cls"] for r in g)
            w.writerow([f"{lo}-{hi if hi != float('inf') else 'inf'}", len(g), c["100%"], c["95-100%"], c["95%"], c["<95%"]])
    below = sorted(r["s"] for r in elig if r["cls"] == "<95%")
    print("shares below 95%%: n=%d min=%.3f quartiles=%s" % (len(below), below[0], [round(q, 3) for q in st.quantiles(below, n=4)]))
    print("wrote results/partial_capacity_by_share.csv, results/partial_capacity_by_size.csv")

if __name__ == "__main__":
    main()
