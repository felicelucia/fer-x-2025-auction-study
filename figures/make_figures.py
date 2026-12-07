"""Figures for v0.2 (needs matplotlib; everything else in the repository is standard library).
python figures/make_figures.py  ->  figures/fig1_supply_demand_95.png, figures/fig2_compatibility_grid.png"""
import csv, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import ranking_2025 as rk
import capacity_counting as cc

INK, MUTED, ACC, ACC2 = "#1f2933", "#7b8794", "#0b6e99", "#c05621"

def fig1():
    with cc.RAW.open(encoding="utf-8") as fh:
        raw = {r["request_code"]: r for r in csv.DictReader(fh)}
    bids = rk.load(("A", "C"))
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
    for data, col, lab in ((bids, ACC, "Supply, requested capacity counted (observed rule)"),
                           (cc.counted_at_95(bids, raw), ACC2, "Supply, counted at most 95% of nominal (counterfactual)")):
        order = sorted(data, key=rk.merit_key); q = 0.0; xs, ys = [], []
        for b in order:
            xs += [q, q + b.mw]; ys += [b.price, b.price]; q += b.mw
        ax.plot(xs, ys, color=col, lw=1.2, label=lab)
    qd = [x * 10 for x in range(0, 801)]
    ax.plot(qd, [rk.demand_price(x) for x in qd], color=INK, lw=1.6, label="Demand curve (DM Annex 2)")
    ax.set_xlim(6000, 9200); ax.set_ylim(55, 70)
    ax.set_xlabel("Cumulative counted capacity (MW)"); ax.set_ylabel("Offer price (EUR/MWh)")
    ax.set_title("PC_FTV_2025_01: clearing region", loc="left", fontsize=10, color=INK)
    ax.annotate("observed: 474 admitted, 7,697.6 MW\n95% counting: 477 admitted, 7,592.5 MW,\nno observed winner excluded",
                xy=(7650, 62.7), xytext=(6150, 66.5), fontsize=7.5, color=INK,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=0.25, lw=0.5)
    ax.legend(fontsize=7, frameon=False, loc="lower right")
    fig.tight_layout(); fig.savefig(ROOT / "figures" / "fig1_supply_demand_95.png"); plt.close(fig)

def fig2():
    rows = list(csv.DictReader((ROOT / "results" / "sibr_v0_2_compatibility_grid.csv").open(encoding="utf-8")))
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), dpi=200, sharey=True)
    for ax, mode in zip(axes, ("field", "bootstrap")):
        for v, ls in (("0.0", "-"), ("0.2", "--"), ("0.4", ":")):
            for r, col in (("1.0", ACC), ("2.0", ACC2)):
                pts = sorted((float(x["price_shift"]), float(x["share_mw_compatible"])) for x in rows
                             if x["belief_mode"] == mode and x["participation_unc"] == v and x["r"] == r)
                ax.plot([p[0] for p in pts], [p[1] for p in pts], ls=ls, color=col, marker="o", ms=3, lw=1,
                        label=f"r={r[0]}, v={v}")
        ax.set_title(f"beliefs: {mode}", loc="left", fontsize=9, color=INK)
        ax.set_xlabel("common price shift s (EUR/MWh)"); ax.set_ylim(0, 1)
        ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=0.25, lw=0.5)
    axes[0].set_ylabel("share of capacity rationalised\n(eps = 0.10 EUR/MWh)")
    axes[1].legend(fontsize=6, frameon=False, ncol=2, loc="lower right")
    fig.tight_layout(); fig.savefig(ROOT / "figures" / "fig2_compatibility_grid.png"); plt.close(fig)

if __name__ == "__main__":
    fig1(); fig2(); print("figures written")
