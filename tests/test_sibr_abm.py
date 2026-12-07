"""Tests of the SIBR-ABM v0.2 building blocks, including regression tests for the review counterexamples."""
import random, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import ranking_2025 as rk
import sibr_abm as s

BIDS, META = s.field()
PR = s.observed_prices(BIDS); MW = [b.mw for b in BIDS]

class TestMechanism(unittest.TestCase):
    def test_clear_profile_reproduces_table_A(self):
        adm, mw, last, r5 = s.clear_profile(BIDS, PR)
        self.assertEqual({b.code for b, a in zip(BIDS, adm) if a}, {b.code for b in BIDS if b.table == "A"})
        self.assertAlmostEqual(last, 62.67517, places=5); self.assertFalse(r5)

    def test_fast_admission_equals_authoritative_clearing(self):
        rnd = random.Random(3)
        others = BIDS[1:]; ps = sorted(b.price for b in others)
        cum, q = [], 0.0
        for b in sorted(others, key=lambda b: b.price): cum.append(q); q += b.mw
        for _ in range(60):
            p = s.legal_price(rnd.uniform(55, 70))
            if any(abs(p - x) < 1e-9 for x in ps): continue
            entrant = s.with_price(BIDS[0], p)
            acc = {b.code for b in rk.clear([entrant] + others)["accepted"]}
            self.assertEqual(entrant.code in acc, s._admitted(entrant.price, ps, cum, q), p)

    def test_lattice_exact_ties(self):
        """Equal rebates must give bit-identical prices (review: 30.848% gave two different prices)."""
        t = 30848
        self.assertEqual(s.tick_price(t), s.legal_price(s.tick_price(t)))
        self.assertIn(s.tick_price(t), s.price_grid([s.tick_price(t)]))
        self.assertEqual(s.to_tick(s.tick_price(t)), t)

class TestBeliefs(unittest.TestCase):
    def test_field_v0_rivals_are_exactly_the_others(self):
        """Review bug: an arbitrary offer was always dropped. With field beliefs and v = s = 0 every focal offer
        must face exactly the other offers: P_i is a 0/1 step at the leave-self-out cut-off."""
        g = s.price_grid(PR)
        sim = s.simulate(PR, MW, ("field", 0.0, 0.0), g, draws=3)
        for i in (0, 100, len(PR) - 1):
            self.assertEqual(len(set(sim["thr"][i])), 1)
            others = [p for j, p in enumerate(PR) if j != i]; om = [m for j, m in enumerate(MW) if j != i]
            order = sorted(range(len(others)), key=lambda j: others[j])
            ps = [others[j] for j in order]; cum, q = [], 0.0
            for j in order: cum.append(q); q += om[j]
            self.assertEqual(sim["thr"][i][0], s._threshold_index(g, ps, cum, q))

    def test_curves_monotone(self):
        g = s.price_grid(PR)
        C = s.curves_from(s.simulate(PR, MW, ("bootstrap", 4.0, 0.2), g, draws=50), g)
        self.assertTrue(all(all(a >= b for a, b in zip(c, c[1:])) for c in C[::50]))

class TestIdentification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = s.price_grid(PR)
        cls.C = s.curves_from(s.simulate(PR, MW, ("field", 4.0, 0.2), cls.g, draws=150), cls.g)

    def test_interval_exact(self):
        for r in (1.0, 2.0):
            for i in range(0, len(PR), 35):
                I = s.Identifier(self.g, self.C[i], r); p = PR[i]
                iv = I.interval(p)
                for t in [x * 0.5 for x in range(0, int(p * 2))]:
                    inside = iv is not None and iv[0] - 1e-9 <= t <= iv[1] + 1e-9
                    self.assertEqual(inside, I.regret(p, t) <= s.EPS + 1e-9, (r, p, t))

    def test_loss_never_preferred_to_losing(self):
        """Review counterexample: g = (40, 50), P = (1, 0), theta = 45 must give 50 (payoff 0), not 40 (-5)."""
        I = s.Identifier([40.0, 50.0], [1.0, 0.0], 1.0)
        self.assertEqual(I.best_response(45.0), 50.0)

class TestUniform(unittest.TestCase):
    def test_entrant_displaces_price_setter(self):
        """Review counterexample: cheap rival 1,050 MW at 50, marginal rival 100 MW at ~76.20, entrant 100 MW
        at 60. With the entrant the marginal rival is displaced and the uniform price is ~60, not 76.20."""
        prices = [s.legal_price(50.0), s.legal_price(76.20), s.legal_price(60.0)]
        mws = [1050.0, 100.0, 100.0]
        g = s.price_grid(prices)
        sim = s.simulate(prices, mws, ("field", 0.0, 0.0), g, draws=2, uniform=True)
        k = sim["gpos"][s.to_tick(prices[2])]
        self.assertGreaterEqual(sim["thr"][2][0], k)               # entrant admitted at 60
        self.assertLess(max(sim["c"][2][0], prices[2]), 60.01)     # paid ~60, rival at 76.20 displaced

    def test_own_copy_at_equal_price_is_removed(self):
        """Review counterexample (round 3): rivals 7,990 MW at 50, focal 5 MW at 60, rival 10 MW at 60.
        Leave-self-out: capacity before the rival is 7,990 + 5 (entrant) = 7,995 < 8,000, so the rival at 60 is
        admitted and sets c = 60 (the focal's own copy must not be counted twice)."""
        prices = [s.legal_price(50.0), s.legal_price(60.0), s.legal_price(60.0)]
        mws = [7990.0, 5.0, 10.0]
        g = s.price_grid(prices)
        sim = s.simulate(prices, mws, ("field", 0.0, 0.0), g, draws=2, uniform=True)
        self.assertAlmostEqual(sim["c"][1][0], s.legal_price(60.0))

    def test_focal_old_offer_is_not_a_price_setter(self):
        """Review counterexample (round 3, ChatGPT): rival 1,050 MW at ~50, focal 100 MW currently at ~70 deviates
        to ~60. After removing the focal's old offer both win and the uniform price is ~60, not 70."""
        prices = [s.legal_price(50.0), s.legal_price(70.0)]
        mws = [1050.0, 100.0]
        g = s.price_grid(prices + [s.legal_price(60.0)])
        sim = s.simulate(prices, mws, ("field", 0.0, 0.0), g, draws=1, uniform=True)
        b = s.legal_price(60.0)
        self.assertLess(max(sim["c"][1][0], b), 60.01)
        self.assertAlmostEqual(s._uniform_payoff(b, 55.0, 1, 100.0, sim), b - 55.0, places=6)

    def test_bootstrap_duplicates_of_focal(self):
        """Duplicates of the focal offer in a bootstrap draw are all removed from capacity and price setting."""
        prices = [s.legal_price(50.0), s.legal_price(62.0), s.legal_price(63.0), s.legal_price(70.0)]
        mws = [7000.0, 500.0, 100.0, 100.0]
        g = s.price_grid(prices)
        sim = s.simulate(prices, mws, ("bootstrap", 0.0, 0.0), g, draws=40, uniform=True)
        for c in sim["c"][1]:
            self.assertNotAlmostEqual(c, s.legal_price(62.0))     # the focal's own price never sets c

    def test_uniform_bid_not_below_theta(self):
        g = s.price_grid(PR)
        sim = s.simulate(PR, MW, ("field", 4.0, 0.2), g, draws=30, uniform=True)
        for i, t in ((0, 50.0), (300, 58.0), (600, 62.0)):
            self.assertGreaterEqual(s.uniform_best_response(t, i, MW[i], sim, g), t - 1e-9)

if __name__ == "__main__":
    unittest.main(verbosity=2)
