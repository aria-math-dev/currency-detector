import json
import os
import random
import shutil
import subprocess
import unittest

from arbitrage.detector import break_even_fee, find_arbitrage, find_negative_cycle
from arbitrage.graph import build_edges
from arbitrage.rates import load_file

DOCS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")

SCRIPT = """
const d = require("./detector.js"), markets = require("./markets.js");
const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
const loops = input.map(([quotes, fee]) => {
  const edges = d.buildEdges(quotes, fee), cycle = d.findNegativeCycle(edges);
  if (!cycle) return null;
  const loop = d.findBestLoop(edges);
  return { first: cycle.map(e => e.source), path: loop.cycle.map(e => e.source),
           gain: loop.gain, maxStart: loop.maxStart, breakEven: d.breakEvenFee(edges) };
});
console.log(JSON.stringify({ markets, loops }));
"""


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class PageTests(unittest.TestCase):
    def test_browser_detector_matches_python(self):
        random.seed(3)
        cases = []
        for name in ("sample", "snapshot"):
            for fee in (0, 0.0001, 0.001, 0.005):
                cases.append((load_file(name), fee))
        for _ in range(200):
            quotes = []
            for a, b in ("AB", "AC", "AD", "BC", "BD", "CD"):
                mid = random.uniform(0.99, 1.01)
                quotes.append({"base": a, "quote": b, "bid": mid * 0.997, "ask": mid * 1.003,
                               "bid_size": random.uniform(1, 9), "ask_size": random.uniform(1, 9)})
            cases.append((quotes, 0))

        output = subprocess.run(["node", "-e", SCRIPT], input=json.dumps(cases), cwd=DOCS,
                                text=True, capture_output=True, check=True).stdout
        result = json.loads(output)
        for name in ("sample", "snapshot"):
            self.assertEqual(result["markets"][name], load_file(name))
        for (quotes, fee), actual in zip(cases, result["loops"], strict=True):
            edges = build_edges(quotes, fee)
            cycle = find_negative_cycle(edges)
            if cycle is None:
                self.assertIsNone(actual)
                continue
            self.assertEqual(actual["first"], [edge.source for edge in cycle])
            self.assertAlmostEqual(actual["breakEven"], break_even_fee(edges))
            expected = find_arbitrage(edges)[0]
            self.assertEqual(actual["path"], expected["path"][:-1])
            self.assertAlmostEqual(actual["gain"] * 100, expected["profit_percent"])
            self.assertAlmostEqual(actual["maxStart"], expected["max_start"])
