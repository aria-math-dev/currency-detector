import itertools
import random
import shutil
import tempfile
import unittest

from arbitrage.detector import find_negative_cycle
from arbitrage.graph import build_edges
from arbitrage.rates import load_file
from benchmark import compile_cpp, run_cpp
from tests.test_detector import best_by_brute_force, q


@unittest.skipIf(shutil.which("g++") is None, "g++ is not installed")
class CppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.program = compile_cpp(folder.name)

    def test_matches_brute_force_and_python(self):
        random.seed(11)
        markets = []
        while len(markets) < 500:
            names = "ABCDE"[:random.randint(2, 5)]
            value = {name: random.uniform(0.01, 100) for name in names}
            quotes = []
            for a, b in itertools.combinations(names, 2):
                if random.random() < 0.8:
                    mid = value[a] / value[b] * random.uniform(0.99, 1.01)
                    quotes.append(q(a, b, mid * 0.997, mid * 1.003))
            markets.append(build_edges(quotes))

        found = 0
        results = run_cpp(self.program, markets)
        self.assertEqual(len(results), 500)
        for edges, (_, loop) in zip(markets, results):
            self.assertEqual(len(loop) > 0, best_by_brute_force(edges) > 1)
            expected = find_negative_cycle(edges) or []
            self.assertEqual([edges[i] for i in loop], expected)
            amount = 1
            for i in loop:
                amount *= edges[i].rate
            if loop:
                found += 1
                self.assertGreater(amount, 1)
        self.assertTrue(50 < found < 450)

    def test_saved_markets(self):
        markets = [build_edges(load_file(name)) for name in ("sample", "snapshot")]
        for edges, (_, loop) in zip(markets, run_cpp(self.program, markets)):
            self.assertEqual([edges[i] for i in loop], find_negative_cycle(edges))
