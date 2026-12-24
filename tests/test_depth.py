import unittest
from unittest.mock import patch

from arbitrage.depth import best_amount, fetch_trades, loop_profit, trade


class DepthTests(unittest.TestCase):
    def test_sell_uses_the_next_level(self):
        self.assertEqual(trade("sell", [(10, 1), (9, 5)], 3, 0), 10 + 2 * 9)

    def test_buy_uses_the_next_level(self):
        self.assertEqual(trade("buy", [(10, 1), (20, 5)], 50, 0), 1 + 2)

    def test_fee_and_too_large_amount(self):
        self.assertAlmostEqual(trade("sell", [(10, 1)], 1, 0.1), 9)
        self.assertEqual(trade("sell", [(10, 1)], 5, 0), 10)

    def test_best_amount_stops_when_the_next_level_loses(self):
        # First unit: 1 -> 2 -> 1.2. Later units: 1 -> 1.5 -> 0.9, a loss.
        trades = [("sell", [(2, 1), (1.5, 10)]), ("sell", [(0.6, 100)])]
        amount, profit = best_amount(trades, 0)
        self.assertAlmostEqual(amount, 1, places=5)
        self.assertAlmostEqual(profit, 0.2, places=5)

    def test_best_amount_matches_trying_many_amounts(self):
        trades = [("buy", [(1, 5), (1.01, 5), (1.05, 50)]),
                  ("sell", [(1.04, 7), (1.03, 6), (1.0, 40)])]
        amount, profit = best_amount(trades, 0.001)
        tried = max(loop_profit(trades, step / 100, 0.001) for step in range(1, 6000))
        self.assertGreater(profit, 0)
        self.assertAlmostEqual(profit, tried, places=3)
        self.assertGreaterEqual(profit, tried - 1e-9)

    def test_no_profit(self):
        self.assertEqual(best_amount([("sell", [(1, 5)]), ("sell", [(0.9, 5)])], 0), (0, 0))

    def test_fetch_picks_the_right_side(self):
        quotes = [{"base": "ETH", "quote": "BTC"}]
        with patch("arbitrage.depth.fetch_levels", side_effect=lambda *a: a):
            self.assertEqual(fetch_trades(["ETH", "BTC", "ETH"], quotes),
                             [("sell", ("ETHBTC", "bids")), ("buy", ("ETHBTC", "asks"))])
