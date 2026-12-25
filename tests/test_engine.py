import itertools
import math
import random
import shutil
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from arbitrage import detector, engine
from arbitrage.graph import build_edges
from arbitrage.rates import get_quotes, load_file
from arbitrage.simulate import make_forex
from tests.test_detector import q


def random_market(names, share=0.8):
    value = {name: random.uniform(0.01, 100) for name in names}
    quotes = []
    for a, b in itertools.combinations(names, 2):
        if random.random() < share:
            mid = value[a] / value[b] * random.uniform(0.997, 1.003)
            quotes.append(q(a, b, mid * 0.999, mid * 1.001))
    return quotes


@unittest.skipIf(shutil.which("g++") is None, "g++ is not installed")
class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if engine.load() is None:
            engine.build()
        engine.engines.clear()
        engine.library = engine.load()
        if engine.library is None:
            raise AssertionError("the engine was built but cannot be loaded")

    def same(self, edges):
        ours, python = engine.find_arbitrage(edges), detector.find_arbitrage(edges)
        self.assertEqual(len(ours), len(python))
        for a, b in zip(ours, python):
            self.assertAlmostEqual(a["profit_percent"], b["profit_percent"])
        if python:
            self.assertEqual(ours[0]["path"], python[0]["path"])
        self.assertAlmostEqual(engine.break_even_fee(edges), detector.break_even_fee(edges))
        ranked = engine.rank_loops(edges)
        with patch("arbitrage.engine.library", None):
            slow = engine.rank_loops(edges)
        self.assertEqual(len(ranked), len(slow))
        for a, b in zip(ranked, slow):
            self.assertAlmostEqual(a["profit_percent"], b["profit_percent"])
            self.assertGreater(len(a["path"]), 3)
        return len(python)

    def test_same_answers_as_python_on_random_markets(self):
        random.seed(21)
        found = 0
        for _ in range(300):
            names = "ABCDEFGH"[:random.randint(2, 8)]
            found += self.same(build_edges(random_market(names))) > 0
        self.assertTrue(50 < found < 290)

    def test_same_answers_on_the_saved_and_simulated_markets(self):
        for name in ("sample", "snapshot"):
            self.same(build_edges(load_file(name)))
        for moment in range(0, 40, 5):
            self.same(build_edges(make_forex(moment)))

    def test_small_and_odd_markets(self):
        self.assertEqual(engine.find_arbitrage([]), [])
        self.same(build_edges([q("A", "B", 1, 1.1)]))
        self.same(build_edges([q("A", "B", 1.00, 1.01), q("A", "B", 1.03, 1.04)]))   # two quotes, one pair
        long_loop = [q("A", "B", 2, 2), q("B", "C", 2, 2), q("C", "D", 2, 2), q("D", "E", 2, 2), q("E", "A", 2, 2)]
        self.assertAlmostEqual(engine.find_arbitrage(build_edges(long_loop))[0]["profit_percent"], 3100)

    def test_two_visitors_with_different_fees(self):
        # Both use the same engine. Each must still get the answer for its own fee.
        markets = [build_edges(make_forex(4), fee) for fee in (0, 0.001)]
        right = [[loop["path"] for loop in engine.find_arbitrage(edges)] for edges in markets]
        self.assertNotEqual(*right)
        wrong = []

        def visit(edges, expected):
            for _ in range(5000):
                if [loop["path"] for loop in engine.find_arbitrage(edges)] != expected:
                    wrong.append(1)

        with ThreadPoolExecutor() as pool:
            for _ in range(2):
                list(pool.map(visit, markets, right))
        self.assertEqual(len(wrong), 0)

    def test_too_many_loops_to_list(self):
        market = random_market([f"C{i}" for i in range(12)], share=1)
        edges = build_edges(market)
        with patch("arbitrage.engine.Engine", side_effect=engine.TooLarge), patch.dict(engine.engines, clear=True):
            loops = engine.find_arbitrage(edges)
        self.assertEqual(len(loops), 1)
        self.assertGreater(loops[0]["profit_percent"], 0)

    def test_ticks_find_the_best_loop_through_the_changed_trade(self):
        random.seed(5)
        edges = build_edges(random_market("ABCDEFG", share=1))
        trades = [(edge.source, edge.target) for edge in edges]
        rates = [edge.rate for edge in edges]
        fast = engine.Engine(trades)
        fast.set(rates)
        loops = self.every_loop(trades)
        for _ in range(400):
            changed = random.randrange(len(trades))
            rates[changed] *= random.uniform(0.998, 1.002)
            weight, found = fast.tick(changed, rates[changed])
            expected = min(sum(-math.log(rates[i]) for i in loop) for loop in loops if changed in loop)
            self.assertAlmostEqual(weight, expected, places=12)
            self.assertIn(changed, found)
            self.assertAlmostEqual(sum(-math.log(rates[i]) for i in found), expected, places=12)

    def every_loop(self, trades):
        """All loops of 2 to 4 trades, found the simplest possible way."""
        number = {trade: i for i, trade in enumerate(trades)}
        names = sorted({name for trade in trades for name in trade})
        loops = []
        for size in (2, 3, 4):
            for path in itertools.permutations(names, size):
                if path[0] == min(path):
                    loop = [(path[i], path[(i + 1) % size]) for i in range(size)]
                    if all(trade in number for trade in loop):
                        loops.append([number[trade] for trade in loop])
        return loops

    def test_works_without_the_library(self):
        edges = build_edges(get_quotes("forex"))
        with patch("arbitrage.engine.library", None):
            self.assertEqual(engine.find_arbitrage(edges), detector.find_arbitrage(edges))
            self.assertEqual(engine.break_even_fee(edges), detector.break_even_fee(edges))
