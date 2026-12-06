"""Independent reconstruction of the GSE ranking for procedure PC_FTV_2025_01
(DM 30/12/2024 'FER X transitorio', photovoltaic).

Every rule below cites its primary source:
  [RO]    GSE, Regole operative DM FERX Transitorio (version 3/9/2025), par. A.4.2 (pp. 26-27), A.4.5 (pp. 39-40)
  [BANDO] GSE, Bando PC_FTV_2025_01 (procedura competitiva), p. 2: prices and quotas
Page numbers are the printed page numbers of the PDFs in sources/rules/.
"""
import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "gse_pc_ftv_2025_01_tables_ABCD.csv"

# [BANDO] p.2, table "Prezzi di Esercizio", Fotovoltaico (EUR/MWh)
PE, PES, PEI = 76.369, 90.689, 62.050
# [BANDO] p.2, "Contingenti di potenza" (MW)
Q_MIN, Q_OBJ, Q_MAX = 600.0, 1000.0, 8000.0

@dataclass
class Bid:
    code: str; table: str; position: int; rebate_pct: float; mw: float
    asbestos: bool; rebuild: bool; art20: bool; storage: bool; ppa: bool; completed: datetime
    region: str

    @property
    def price(self):
        # [RO] A.4.5 p.39: "prezzo offerto applicando al Prezzo di Esercizio Superiore la riduzione percentuale offerta"
        return PES * (1 - self.rebate_pct / 100)

def load(tables=("A", "C")):
    out = []
    for r in csv.DictReader(RAW.open(encoding="utf-8")):
        if r["table"] not in tables:
            continue
        out.append(Bid(r["request_code"], r["table"], int(r["position"]), float(r["rebate_pct"]),
                       float(r["kw_quota_art38"]) / 1000.0,
                       r["asbestos_removal"] == "SI", r["rebuild_agri_same_area"] == "SI",
                       r["suitable_area_art20"] == "SI", r["storage_modulation"] == "SI", r["ppa_10y"] == "SI",
                       datetime.strptime(r["completed_at"], "%d/%m/%y %H.%M"), r["region"]))
    return out

def merit_key(b):
    # [RO] A.4.5 p.39: ascending price; ties broken by priority criteria 1)-6) in hierarchical order.
    # Equal rebate <=> equal price, so we sort on the rebate (descending) to avoid float noise.
    return (-b.rebate_pct, not b.asbestos, not b.rebuild, not b.art20, not b.storage, not b.ppa, b.completed)

def demand_price(q):
    # [RO] A.4.2 p.26: piecewise-linear curve A(0,PES) B(Qmin,PES) C(Qobj,PE) D(Qmax,PEI) E(Qmax,0)
    if q <= Q_MIN: return PES
    if q <= Q_OBJ: return PES + (PE - PES) * (q - Q_MIN) / (Q_OBJ - Q_MIN)
    if q <= Q_MAX: return PE + (PEI - PE) * (q - Q_OBJ) / (Q_MAX - Q_OBJ)
    return float("-inf")  # vertical segment D-E: no demand beyond Qmax

def rule_5pct(bids):
    """[RO] A.4.5 pp.39-40: if offers priced below PE do not reach Q_OBJ*1.05, exclude highest-priced
    initiatives for 5% of total submitted power (never those priced below PEI).
    Returns (binding: bool, mw_below_PE, threshold_mw, excluded_codes)."""
    below = sum(b.mw for b in bids if b.price < PE)
    thr = Q_OBJ * 1.05
    if below >= thr:
        return False, below, thr, []
    total = sum(b.mw for b in bids); excl, cut = [], 0.0
    for b in sorted(bids, key=merit_key, reverse=True):
        if cut >= 0.05 * total or b.price < PEI:
            break
        excl.append(b.code); cut += b.mw
    return True, below, thr, excl

def clear(bids):
    """[RO] A.4.5 p.39: offers are accepted along the merit order while the offer price does not
    exceed the demand curve at the cumulative quantity reached *before* the offer; the last accepted
    offer is the one that crosses the demand curve and is admitted in full ('viene ammessa ... l'intera quota')."""
    binding, below, thr, excl = rule_5pct(bids)
    pool = sorted((b for b in bids if b.code not in set(excl)), key=merit_key)
    accepted, q = [], 0.0
    for b in pool:
        if q >= Q_MAX or b.price > demand_price(q):
            break
        accepted.append(b); q += b.mw
    return dict(accepted=accepted, mw=q, last_price=accepted[-1].price if accepted else None,
                rule5_binding=binding, mw_below_PE=below, rule5_threshold=thr, rule5_excluded=excl, order=pool)

if __name__ == "__main__":
    res = clear(load())
    print(f"accepted={len(res['accepted'])} MW={res['mw']:.6f} last_price={res['last_price']:.5f}")
    print(f"rule5 binding={res['rule5_binding']} MW below PE={res['mw_below_PE']:.3f} threshold={res['rule5_threshold']:.0f}")
