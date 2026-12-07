"""Tests of the 95% capacity-counting result and of the cap at Q_MAX."""
import csv, random, sys, unittest, dataclasses
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import ranking_2025 as rk
import capacity_counting as cc

class TestCounting(unittest.TestCase):
    def test_observed_result(self):
        r = cc.run()
        self.assertEqual((r["admitted_95"], r["winners_lost"], r["new_admitted"]), (477, 0, 3))
        self.assertAlmostEqual(r["freed_mw_on_observed_winners"], 170.86137, places=4)
        self.assertAlmostEqual(r["last_price_95"], 62.8901, places=4)
        self.assertFalse(r["rule5_binding_95"])

    def test_inclusion_property_random_reductions(self):
        """Proposition: lowering counted quantities never removes a winner (5% rule inactive)."""
        bids = rk.load(("A", "C")); base = {b.code for b in rk.clear(bids)["accepted"]}
        rnd = random.Random(11)
        for _ in range(30):
            red = [dataclasses.replace(b, mw=b.mw * rnd.uniform(0.5, 1.0)) for b in bids]
            res = rk.clear(red)
            self.assertFalse(res["rule5_binding"])
            self.assertTrue(base <= {b.code for b in res["accepted"]})

class TestCap(unittest.TestCase):
    def test_no_admission_once_cap_reached(self):
        """'fino a saturazione del contingente' (DM art. 7(4)): once 8,000 MW are reached nothing else enters.
        (The blind replication in validation/ admits at exactly 8,000 MW; irrelevant for 2025.)"""
        proto = rk.load(("A",))[0]
        lots = [dataclasses.replace(proto, code=f"X{i}", rebate_pct=100 * (1 - 50 / rk.PES), mw=10.0) for i in range(800)]
        extra = dataclasses.replace(proto, code="Y", rebate_pct=100 * (1 - 51 / rk.PES), mw=1.0)
        res = rk.clear(lots + [extra])
        self.assertAlmostEqual(res["mw"], 8000.0)
        self.assertNotIn("Y", {b.code for b in res["accepted"]})

if __name__ == "__main__":
    unittest.main(verbosity=2)
