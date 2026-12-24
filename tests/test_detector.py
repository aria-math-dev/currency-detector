import itertools
import random
import unittest

from arbitrage.detector import find_arbitrage
from arbitrage.graph import build_edges
from arbitrage.rates import load_file, parse_binance


def q(base, quote, bid, ask):
    return {"base": base, "quote": quote, "bid": bid, "ask": ask}


def best_by_brute_force(edges):
    """Try every simple loop and return the best final amount."""
    rates = {(edge.source, edge.target): edge.rate for edge in edges}
    nodes = sorted({edge.source for edge in edges})
    best = 0
    for size in range(2, len(nodes) + 1):
        for path in itertools.permutations(nodes, size):
            amount = 1
            for i in range(size):
                amount *= rates.get((path[i], path[(i + 1) % size]), 0)
            best = max(best, amount)
    return best


class DetectorTests(unittest.TestCase):
    def test_planted_loop(self):
        loops = find_arbitrage(build_edges(load_file("sample")))
        self.assertEqual(len(loops), 1)
        # The planted mispricing is EUR -> GBP -> USD. The way back to EUR may be
        # direct or through JPY: Bellman-Ford promises a loop, not the best loop.
        trades = [(step["from"], step["to"]) for step in loops[0]["steps"]]
        self.assertIn(("EUR", "GBP"), trades)
        self.assertIn(("GBP", "USD"), trades)
        self.assertGreater(loops[0]["profit_percent"], 1)

    def test_fees_remove_the_loop(self):
        self.assertEqual(find_arbitrage(build_edges(load_file("sample"), 0.005)), [])

    def test_real_prices_only_profit_before_fees(self):
        quotes = load_file("snapshot")
        loops = find_arbitrage(build_edges(quotes))
        self.assertEqual(loops[0]["path"], ["USDT", "BTC", "EUR", "ETH", "USDT"])
        expected = (45669.13 * 1558.63 / (48946.05 * 1454.26) - 1) * 100
        self.assertAlmostEqual(loops[0]["profit_percent"], expected)
        self.assertEqual(find_arbitrage(build_edges(quotes, 0.001)), [])

    def test_mid_prices_would_report_fake_profit(self):
        spread = [q("A", "B", 0.99, 1.01), q("B", "C", 0.99, 1.01), q("A", "C", 0.985, 1.005)]
        mid = [q(s["base"], s["quote"], (s["bid"] + s["ask"]) / 2, (s["bid"] + s["ask"]) / 2)
               for s in spread]
        self.assertEqual(find_arbitrage(build_edges(spread)), [])
        self.assertEqual(len(find_arbitrage(build_edges(mid))), 1)

    def test_loop_in_disconnected_part(self):
        quotes = [q("X", "Y", 1, 1), q("A", "B", 2, 2), q("B", "C", 2, 2), q("C", "A", 2, 2)]
        self.assertEqual(set(find_arbitrage(build_edges(quotes))[0]["path"]), {"A", "B", "C"})

    def test_empty(self):
        self.assertEqual(find_arbitrage([]), [])

    def test_matches_brute_force(self):
        random.seed(7)
        seen = {True: 0, False: 0}
        for _ in range(500):
            names = "ABCDE"[:random.randint(2, 5)]
            value = {name: random.uniform(0.01, 100) for name in names}
            quotes = []
            for a, b in itertools.combinations(names, 2):
                if random.random() < 0.8:
                    mid = value[a] / value[b] * random.uniform(0.99, 1.01)
                    quotes.append(q(a, b, mid * 0.997, mid * 1.003))
            edges = build_edges(quotes)
            exists = best_by_brute_force(edges) > 1
            loops = find_arbitrage(edges)
            self.assertEqual(len(loops) > 0, exists)
            seen[exists] += 1
            for loop in loops:
                self.assertGreater(loop["profit_percent"], 0)
                self.assertEqual(loop["path"][0], loop["path"][-1])
                self.assertEqual(len(set(loop["path"])), len(loop["path"]) - 1)
        self.assertGreater(min(seen.values()), 50)   # both outcomes really tested


class InputTests(unittest.TestCase):
    def test_bad_quotes(self):
        bad = [q("A", "B", 0, 1), q("A", "B", 2, 1), q("A", "A", 1, 1),
               q("A", "B", float("nan"), 1), q("A", "B", "1", 1), q("", "B", 1, 1), "x"]
        for quote in bad:
            with self.subTest(quote=quote), self.assertRaises(ValueError):
                build_edges([quote])

    def test_bad_fee(self):
        for fee in (-0.1, 1, float("nan")):
            with self.assertRaises(ValueError):
                build_edges([], fee)

    def test_parse_binance(self):
        tickers = [
            {"symbol": "ETHBTC", "bidPrice": "0.03184000", "askPrice": "0.03185000"},
            {"symbol": "BTCEUR", "bidPrice": "0.00", "askPrice": "0.00"},
            {"symbol": "UNKNOWN", "bidPrice": "1", "askPrice": "1"},
        ]
        self.assertEqual(parse_binance(tickers), [q("ETH", "BTC", 0.03184, 0.03185)])
