import unittest
import numpy as np
import pandas as pd
from src.tape import synthetic_tape
from src.maker import quote, make_market, fee_stress


class MakerChecks(unittest.TestCase):
    def test_quotes_and_cap(self):
        self.assertIsNone(quote(100, 10)[0])
        self.assertIsNone(quote(100, -10)[1])
        self.assertLess(quote(100, 6)[0], quote(100, 0)[0])
        self.assertGreater(quote(100, -6)[1], quote(100, 0)[1])
        for pos in range(-9, 10):
            bid, ask = quote(100, pos)
            self.assertLess(bid, 100)
            self.assertGreater(ask, 100)

    def test_maker_ledger(self):
        t = synthetic_tape(3000)
        a, m = make_market(t, limit=5)
        cash = (-a.fill*a.fill_price.fillna(0)-a.fee).cumsum()
        np.testing.assert_allclose(cash, a.cash, atol=1e-6)
        np.testing.assert_allclose(a.inventory, a.fill.cumsum())
        self.assertTrue(a.inventory.abs().max() <= 5)
        self.assertAlmostEqual(m["net_ticks"], a.mtm.iloc[-1]-abs(a.inventory.iloc[-1])*1.05)

    def test_maker_hand_example(self):
        t = pd.DataFrame(dict(mid=[100, 101, 102], side=[1, -1, -1], queue_u=[0, 0, 0]))
        a, m = make_market(t, limit=1)
        self.assertEqual(a["fill"].tolist(), [1, 0])
        self.assertAlmostEqual(m["net_ticks"], 1.9)

    def test_reproducible_pairing(self):
        # Both policies must see identical flow, price shocks and fill draws.
        a, b = synthetic_tape(500), synthetic_tape(500, linked=False)
        np.testing.assert_array_equal(a.queue_u, b.queue_u)
        np.testing.assert_array_equal(a.side, b.side)
        self.assertEqual(make_market(a, touch_prob=0)[1]["net_ticks"], 0.0)

    def test_integer_limit(self):
        with self.assertRaises(ValueError):
            quote(100, 0, limit=3.5)
        with self.assertRaises(ValueError):
            make_market(synthetic_tape(100), limit=3.5)

    def test_stress_includes_flatten(self):
        # Fee repricing must charge the terminal liquidation units too;
        # checked against a full re-run at the higher fee.
        t = synthetic_tape(seed=42).iloc[19200:]
        _, a = make_market(t, fee=.05)
        self.assertNotEqual(a["end_inventory"], 0)
        _, b = make_market(t, fee=.10)
        paths = pd.DataFrame([dict(seed=42, skew=1, **a)])
        self.assertAlmostEqual(fee_stress(paths).net_ticks.iloc[-1], b["net_ticks"], places=6)


if __name__ == "__main__":
    unittest.main()
