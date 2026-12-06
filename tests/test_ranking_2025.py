"""Acceptance tests: the reconstruction must reproduce the official GSE outcome of PC_FTV_2025_01.
Citations: [DM] DM 30/12/2024 (PDF page), [RO] Regole operative 3/9/2025 (printed page),
[BANDO] Bando PC_FTV_2025_01 (PDF page), [GSE-A..D] official ranking tables."""
import csv, sys, unittest
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import ranking_2025 as rk

ROWS = list(csv.DictReader(rk.RAW.open(encoding="utf-8")))

class TestDataset(unittest.TestCase):
    def test_row_counts_match_gse_tables(self):
        # [GSE-A..D]: last 'Numero Posizione' of each table
        self.assertEqual(Counter(r["table"] for r in ROWS), {"A": 474, "B": 40, "C": 232, "D": 72})

    def test_positions_are_contiguous(self):
        for t in "ABCD":
            pos = sorted(int(r["position"]) for r in ROWS if r["table"] == t)
            self.assertEqual(pos, list(range(1, len(pos) + 1)), t)

    def test_request_codes_unique(self):
        codes = [r["request_code"] for r in ROWS]
        self.assertEqual(len(codes), len(set(codes)))

    def test_admitted_capacity(self):
        # [GSE-A] column 'Quota di potenza ammessa ai sensi dell'art. 3.8' summed: 7,697,581.946 kW
        kw = sum(float(r["kw_quota_art38"]) for r in ROWS if r["table"] == "A")
        self.assertAlmostEqual(kw, 7_697_581.946, places=3)

class TestRules(unittest.TestCase):
    def test_prices_from_bando(self):
        # [BANDO] p.2 'Prezzi di Esercizio', Fotovoltaico: 76,369 / 90,689 / 62,050
        self.assertEqual((rk.PE, rk.PES, rk.PEI), (76.369, 90.689, 62.050))

    def test_quotas_from_bando(self):
        # [BANDO] p.2 'Contingenti di potenza': 600 / 1.000 / 8.000 MW
        self.assertEqual((rk.Q_MIN, rk.Q_OBJ, rk.Q_MAX), (600, 1000, 8000))

    def test_demand_curve_vertices(self):
        # [DM] Allegato 2, p.25; [RO] A.4.2 p.26: points B, C, D
        self.assertEqual(rk.demand_price(600), rk.PES)
        self.assertAlmostEqual(rk.demand_price(1000), rk.PE)
        self.assertAlmostEqual(rk.demand_price(8000), rk.PEI)

class TestOutcome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = rk.clear(rk.load())

    def test_merit_order_equals_published_order(self):
        # [DM] art.7 c.4 p.15 ascending prices; [RO] A.4.5 p.38 tie-break criteria 1)-6)
        published = [r["request_code"] for r in sorted((r for r in ROWS if r["table"] == "A"), key=lambda r: int(r["position"]))] + \
                    [r["request_code"] for r in sorted((r for r in ROWS if r["table"] == "C"), key=lambda r: int(r["position"]))]
        self.assertEqual([b.code for b in self.res["order"]], published)

    def test_accepted_set_equals_table_A(self):
        # [DM] art.7 c.4 p.15; [RO] A.4.5 p.39 'massimizzato il valore netto delle transazioni'
        self.assertEqual({b.code for b in self.res["accepted"]}, {r["request_code"] for r in ROWS if r["table"] == "A"})

    def test_last_accepted_price(self):
        self.assertAlmostEqual(self.res["last_price"], 62.67517, places=5)

    def test_rule_5pct_not_binding_2025(self):
        # [DM] art.7 c.3 p.15; [RO] A.4.5 pp.38-39: binding only if MW priced below PE < 1.05 x Q_obj
        self.assertFalse(self.res["rule5_binding"])
        self.assertGreater(self.res["mw_below_PE"], 8 * self.res["rule5_threshold"])

    def test_first_rejected_is_above_demand_curve(self):
        nxt = self.res["order"][len(self.res["accepted"])]
        self.assertGreater(nxt.price, rk.demand_price(self.res["mw"]))

if __name__ == "__main__":
    unittest.main(verbosity=2)
