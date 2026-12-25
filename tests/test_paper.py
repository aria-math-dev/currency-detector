import json
import unittest
from unittest.mock import patch

from arbitrage.graph import build_edges
from arbitrage.detector import find_arbitrage
from arbitrage.paper import NO_RULES, PaperTrader, fetch_rules, most_in, parse_rules, round_down, run_loop
from arbitrage.rates import load_file


def market(btc_bid=101.0):
    """USDT > ETH > BTC > USDT gains 1% before fees: 1/10 ETH, 0.1 BTC each, sold at 101."""
    return {("ETH", "USDT"): {"bid": 9.9, "ask": 10.0, "bid_size": 500, "ask_size": 50},
            ("ETH", "BTC"): {"bid": 0.1, "ask": 0.11, "bid_size": 500, "ask_size": 500},
            ("BTC", "USDT"): {"bid": btc_bid, "ask": btc_bid + 1, "bid_size": 500, "ask_size": 500}}


PATH = ["USDT", "ETH", "BTC", "USDT"]


def rule(**changes):
    return {**NO_RULES, **changes}


class PaperTests(unittest.TestCase):
    def test_profit_without_rules(self):
        self.assertAlmostEqual(run_loop(PATH, 100, market(), {}, 0), 1)
        self.assertAlmostEqual(run_loop(PATH, 100, market(), {}, 0.001), 100 * (1.01 * 0.999 ** 3 - 1))

    def test_same_profit_as_the_detector_on_real_prices(self):
        quotes = load_file("snapshot")
        prices = {(quote["base"], quote["quote"]): quote for quote in quotes}
        for loop in find_arbitrage(build_edges(quotes)):
            start = loop["max_start"] * 0.999
            profit = run_loop(loop["path"], start, prices, {}, 0)
            self.assertAlmostEqual(profit / start * 100, loop["profit_percent"], places=9)

    def test_rounding_leaves_something_behind_but_does_not_lose_it(self):
        # 105 USDT buys 10.5 ETH, rounded down to 10. The other 5 USDT are kept.
        rules = {("ETH", "USDT"): rule(step=1)}
        self.assertAlmostEqual(run_loop(PATH, 105, market(), rules, 0), 1)
        # 0.9 of the 1.0 BTC is sold. The 0.1 left cost 10 USDT, so it counts for 10.
        rules = {("BTC", "USDT"): rule(step=0.9)}
        self.assertAlmostEqual(run_loop(PATH, 100, market(), rules, 0), 0.9 * 101 + 10 - 100)

    def test_refused_when_too_small(self):
        self.assertIsNone(run_loop(PATH, 4, market(), {("ETH", "USDT"): rule(min_value=5)}, 0))
        self.assertIsNone(run_loop(PATH, 4, market(), {("ETH", "USDT"): rule(min_size=1)}, 0))
        self.assertIsNone(run_loop(PATH, 4, market(), {("ETH", "USDT"): rule(step=1)}, 0))

    def test_round_down(self):
        self.assertAlmostEqual(round_down(0.3, 0.1), 0.3)
        self.assertAlmostEqual(round_down(0.39, 0.1), 0.3)
        self.assertEqual(round_down(0.39, 0), 0.39)

    def test_most_in(self):
        self.assertAlmostEqual(most_in(PATH, market(), 0), 500)   # 50 ETH at 10 USDT
        prices = market()
        prices[("ETH", "USDT")]["ask_size"] = 1e9
        prices[("ETH", "BTC")]["bid_size"] = 1e9
        self.assertAlmostEqual(most_in(PATH, prices, 0), 1000)    # the budget
        self.assertIsNone(most_in(["ETH", "BTC", "ETH"], {("ETH", "BTC"): market()[("ETH", "BTC")]}, 0))

    def test_a_late_order_gets_the_later_price(self):
        trader = PaperTrader(0)
        trader.gap_opened(10.0, PATH, market())
        trader.settle(10.06, market(btc_bid=99.0))    # the gap closed within 50 ms
        trader.settle(10.30, market(btc_bid=102.0))
        self.assertAlmostEqual(trader.results[0][0], 5)
        self.assertAlmostEqual(trader.results[0.05][0], -5)
        self.assertAlmostEqual(trader.results[0.2][0], 10)
        self.assertEqual(trader.results[1], [])
        trader.forget()
        trader.settle(99, market())
        self.assertEqual(trader.results[1], [])
        self.assertIn("0 made money, total -5.0000 dollars", trader.summary()[1])

    def test_reading_the_rules(self):
        answer = {"symbols": [{"baseAsset": "ETH", "quoteAsset": "USDT", "filters": [
            {"filterType": "PRICE_FILTER", "tickSize": "0.01"},
            {"filterType": "LOT_SIZE", "minQty": "0.00010000", "stepSize": "0.00010000"},
            {"filterType": "NOTIONAL", "minNotional": "5.00000000"}]}]}
        expected = {("ETH", "USDT"): {"step": 0.0001, "min_size": 0.0001, "min_value": 5}}
        self.assertEqual(parse_rules(answer["symbols"]), expected)

        class Answer:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

            def read(self):
                return json.dumps(answer)
        with patch("urllib.request.urlopen", return_value=Answer()) as opened:
            self.assertEqual(fetch_rules([{"base": "ETH", "quote": "USDT"}]), expected)
        self.assertTrue(opened.call_args[0][0].endswith("symbols=%5B%22ETHUSDT%22%5D"))
