"""Build data/processed/pc_ftv_2025_01_offers.csv: one row per request, with offer price,
regional correction and admitted status. Sources: see README; rules cited inline."""
import csv
from pathlib import Path
import ranking_2025 as rk

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "pc_ftv_2025_01_offers.csv"
# [DM] Allegato 1 par.2 (PDF p.23): regional correction of the awarded price, PV only
NORTH = {"EMILIA ROMAGNA", "FRIULI VENEZIA GIULIA", "LIGURIA", "LOMBARDIA", "PIEMONTE",
         "TRENTINO ALTO ADIGE", "VALLE D'AOSTA", "VENETO"}
CENTRE = {"LAZIO", "MARCHE", "TOSCANA", "UMBRIA", "ABRUZZO"}
ASBESTOS_BONUS = 27.0  # [DM] Allegato 1 par.2 c.1 (PDF p.23)

def norm(s): return s.upper().replace("-", " ").replace("’", "'").strip()

def main():
    res = rk.clear(rk.load())
    admitted = {b.code for b in res["accepted"]}
    rows = list(csv.DictReader(rk.RAW.open(encoding="utf-8")))
    unknown = sorted({r["region"] for r in rows} - NORTH - CENTRE - {
        "SICILIA", "SARDEGNA", "PUGLIA", "CAMPANIA", "CALABRIA", "BASILICATA", "MOLISE"})
    if unknown: raise SystemExit(f"unmapped regions: {unknown}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["request_code", "table", "position", "region", "macro_area_dm", "rebate_pct",
                    "offer_price_eur_mwh", "regional_correction_eur_mwh", "asbestos_correction_eur_mwh",
                    "mw_quota", "admitted_reconstructed"])
        for r in rows:
            reg = norm(r["region"])
            area = "North" if reg in NORTH else "Centre" if reg in CENTRE else "South_Islands"
            corr = 10.0 if area == "North" else 4.0 if area == "Centre" else 0.0
            price = rk.PES * (1 - float(r["rebate_pct"]) / 100)
            w.writerow([r["request_code"], r["table"], r["position"], r["region"], area, r["rebate_pct"],
                        f"{price:.5f}", corr, ASBESTOS_BONUS if r["asbestos_removal"] == "SI" else 0.0,
                        f"{float(r['kw_quota_art38'])/1000:.6f}", int(r["request_code"] in admitted)])
    print(f"wrote {OUT.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
