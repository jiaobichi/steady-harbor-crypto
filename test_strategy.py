"""Offline unit tests: python3 -m unittest -v (no network, no secrets)."""
import re
import unittest

import bind
import bot
import strategy


class TestStrategy(unittest.TestCase):
    def test_selects_positive_momentum_only(self):
        quotes = [strategy.Quote("BTC", 101, 100), strategy.Quote("ETH", 99, 100),
                  strategy.Quote("SOL", 103, 100)]
        self.assertEqual([q.symbol for q in strategy.select_names(quotes)],
                         ["SOL", "BTC"])

    def test_plan_guarantees_ten_plus_orders(self):
        orders = bot.plan(100000.0, bot.reference_quotes())
        self.assertGreaterEqual(len(orders), 10)
        self.assertTrue(all(o["qty"] > 0 for o in orders))
        self.assertTrue(all(o["symbol"] in strategy.UNIVERSE for o in orders))

    def test_sizing_deploys_about_twenty_five_percent(self):
        orders = bot.plan(100000.0, bot.reference_quotes())
        notional = sum(o["qty"] * o["ref_price"] for o in orders)
        self.assertLessEqual(notional, 25000)
        self.assertGreater(notional, 20000)

    def test_exits(self):
        self.assertEqual(strategy.exit_reason(100, 100, 97.9), "stop")
        self.assertEqual(strategy.exit_reason(100, 103, 101.9), "trail")
        self.assertIsNone(strategy.exit_reason(100, 101, 100.5))

    def test_tagger_format(self):
        t = bot.Tagger("abcd1234")
        self.assertEqual([t.next(), t.next()],
                         ["mf1.abcd1234.1", "mf1.abcd1234.2"])

    def test_bind_payload_is_far_below_touch_crypto(self):
        p = bind.bind_payload("mf1:" + "a" * 40)
        self.assertEqual(p["asset_class"], "crypto")
        self.assertEqual(p["symbol"], "BTC-USD")
        self.assertEqual(p["type"], "limit")
        self.assertEqual(p["limit_price"], "1")
        self.assertRegex(p["client_order_id"], r"^mf1:[a-z2-7]+$")

    def test_nonce_regex(self):
        self.assertTrue(bind.NONCE_RE.match("mf1:" + "a2" * 20))
        self.assertFalse(bind.NONCE_RE.match("mf1:NOT-BASE32!"))
        self.assertFalse(bind.NONCE_RE.match("plain-id"))


if __name__ == "__main__":
    unittest.main()
