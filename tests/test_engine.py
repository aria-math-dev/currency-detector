import itertools
import math
import random
import shutil
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from arbitrage import engine
from arbitrage.graph import build_edges
from arbitrage.rates import load_file
from tests.made_up import make_forex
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
        engine.library = engine.load()
        if engine.library is None:
            raise AssertionError("the engine was built but cannot be loaded")

    def same(self, edges):
        """C++ and Python agree, and so does trying every loop. Returns the length of the best one."""
        found = engine.find_arbitrage(edges), engine.rank_loops(edges), engine.break_even_fee(edges)
        with patch("arbitrage.engine.library", None):
            slow = engine.find_arbitrage(edges), engine.rank_loops(edges), engine.break_even_fee(edges)
        self.assertAlmostEqual(found[2], slow[2])
        self.assertEqual(found[1][1], slow[1][1])
        for ours, python in ((found[0], slow[0]), (found[1][0], slow[1][0])):
            self.assertEqual(len(ours), len(python))
            for a, b in zip(ours, python):
                self.assertAlmostEqual(a["profit_percent"], b["profit_percent"])
        if found[0]:
            self.assertEqual(found[0][0]["path"], slow[0][0]["path"])
        return len(found[0][0]["path"]) - 1 if found[0] else 0

    def every_total(self, edges):
        """(weight, trades) of every loop, found the simplest possible way."""
        weight = {(edge.source, edge.target): edge.weight for edge in edges}
        names = sorted({edge.source for edge in edges})
        totals = []
        for size in range(2, len(names) + 1):
            for path in itertools.permutations(names, size):
                loop = [(path[i], path[(i + 1) % size]) for i in range(size)]
                if path[0] == min(path) and all(trade in weight for trade in loop):
                    totals.append((sum(weight[trade] for trade in loop), size))
        return sorted(totals)

    def test_brute_force_finds_nothing_better(self):
        random.seed(8)
        longer = 0
        for _ in range(150):
            edges = build_edges(random_market("ABCDEFG"[:random.randint(3, 7)]))
            totals = self.every_total(edges)
            loops, finished = engine.rank_loops(edges)
            expected = [weight for weight, size in totals if size >= 3][:8]
            self.assertEqual(finished, len({edge.source for edge in edges}))
            self.assertEqual(len(loops), len(expected))
            for loop, weight in zip(loops, expected):
                self.assertAlmostEqual(loop["profit_percent"], math.expm1(-weight) * 100)
            longer += bool(loops) and len(loops[0]["path"]) > 5
            limit = max([0] + [-math.expm1(weight / size) for weight, size in totals])
            self.assertAlmostEqual(engine.break_even_fee(edges), limit)
        self.assertGreater(longer, 10)   # loops of more than 4 trades really were the best sometimes

    def test_same_answers_as_python_on_random_markets(self):
        random.seed(21)
        lengths = []
        for _ in range(300):
            names = "ABCDEFGH"[:random.randint(2, 8)]
            lengths.append(self.same(build_edges(random_market(names))))
        self.assertGreater(lengths.count(0), 10)
        self.assertGreater(sum(length > 4 for length in lengths), 10)

    def test_same_answers_on_the_saved_and_made_up_markets(self):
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
        # They once shared one engine and could get answers for each other's fee.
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

    def big_market(self, size, planted):
        names = [f"C{i}" for i in range(size)]
        value = {name: random.uniform(0.01, 100) for name in names}
        quotes = [q(a, b, value[a] / value[b] * 0.999, value[a] / value[b] * 1.001)
                  for a, b in itertools.combinations(names, 2)]
        if planted:
            quotes[0]["bid"] *= 1.02
            quotes[0]["ask"] *= 1.02
        return build_edges(quotes)

    def test_seventy_currencies_that_all_trade_with_each_other(self):
        random.seed(3)
        quiet, planted = self.big_market(70, False), self.big_market(70, True)
        self.assertEqual(engine.find_arbitrage(quiet), [])
        self.assertEqual(engine.break_even_fee(quiet), 0)
        loops, finished = engine.rank_loops(quiet)
        self.assertEqual((len(loops), finished), (8, 70))
        gain = 1.02 * 0.999 / 1.001 ** 2   # sell the planted pair, buy the way back through a third currency
        self.assertAlmostEqual(engine.find_arbitrage(planted)[0]["profit_percent"], (gain - 1) * 100,
                               delta=0.2)
        self.assertGreater(engine.break_even_fee(planted), 0.005)
        self.assertGreaterEqual(engine.rank_loops(planted)[1], 6)

    def test_running_out_of_steps_still_says_that_something_pays(self):
        random.seed(4)
        edges = build_edges(random_market("ABCDEFGH", share=1))
        with patch("arbitrage.engine.MOST_STEPS", 1):
            self.assertEqual(engine.rank_loops(edges)[1], 0)
            self.assertGreater(engine.find_arbitrage(edges)[0]["profit_percent"], 0)

    def test_ticks_find_the_best_loop_through_the_changed_trade(self):
        random.seed(5)
        edges = build_edges(random_market("ABCDEFG", share=1))
        trades = [(edge.source, edge.target) for edge in edges]
        rates = [edge.rate for edge in edges]
        fast = engine.Market(trades, rates)
        self.assertTrue(fast.listen())
        loops = self.every_loop(trades)
        for _ in range(400):
            changed = random.randrange(len(trades))
            rates[changed] *= random.uniform(0.998, 1.002)
            weight, found = fast.tick(changed, rates[changed])
            expected = min(sum(-math.log(rates[i]) for i in loop) for loop in loops if changed in loop)
            self.assertAlmostEqual(weight, expected, places=12)
            self.assertIn(changed, found)
            self.assertAlmostEqual(sum(-math.log(rates[i]) for i in found), expected, places=12)

    def test_searching_after_every_price_equals_starting_afresh(self):
        random.seed(6)
        edges = build_edges(random_market("ABCDEFG", share=0.9))
        trades, rates = [(edge.source, edge.target) for edge in edges], [edge.rate for edge in edges]
        kept = engine.Market(trades, rates)
        self.assertTrue(kept.listen())
        longer = 0
        for _ in range(600):
            changed = random.randrange(len(trades))
            rates[changed] *= random.uniform(0.997, 1.003)
            kept.tick(changed, rates[changed])
            ours = kept.search(6, 2, math.inf)[0]
            afresh = engine.Market(trades, rates).search(6, 2, math.inf)[0]
            self.assertEqual(len(ours), 6)
            for (weight, loop), (expected, _) in zip(ours, afresh):
                self.assertAlmostEqual(weight, expected, places=11)
                self.assertAlmostEqual(sum(-math.log(rates[trade]) for trade in loop), weight, places=11)
            longer += len(ours[0][1]) > 4
        self.assertGreater(longer, 20)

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
