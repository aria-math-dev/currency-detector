import math
import re
import unittest
from datetime import datetime, timedelta, timezone

from arbitrage.detector import find_negative_cycle
from arbitrage.graph import build_edges
from arbitrage.panels import draw_proof, draw_study
from arbitrage.rates import load_file
from arbitrage.study import lifetime_text, loop_lifetimes, study

START = datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc)


def row(second, path="", limit=0.0, recheck="", status="ok"):
    time = START + timedelta(seconds=second)
    return {"time": time, "time_utc": time.isoformat(), "status": status, "gross_path": path,
            "break_even_percent": str(limit) if status == "ok" else "", "gross_recheck_percent": recheck}


class StudyTests(unittest.TestCase):
    def test_lifetime_needs_a_seen_start_and_end(self):
        paths = ["X", "X", "A", "A", "A", "", "B", "B"]
        rows = [row(5 * i, path) for i, path in enumerate(paths)]
        # X was already there and B never ended, so only A counts: from 10 s to 25 s.
        self.assertEqual(loop_lifetimes(rows), [15])

    def test_lost_connection_cuts_a_lifetime(self):
        rows = [row(0, "X"), row(5, "A"), row(10, status="failed"), row(15, "A"), row(20, "B"), row(25, "C")]
        self.assertEqual(loop_lifetimes(rows), [5])   # only B

    def test_long_pause_cuts_a_lifetime(self):
        rows = [row(0, "X"), row(5, "A"), row(10, "A"), row(500, "A"), row(505, "B"), row(510, "B")]
        self.assertEqual(loop_lifetimes(rows), [])

    def test_numbers(self):
        rows = [row(0), row(5, "USD>EUR>USD", 0.015, "0.01"), row(10, "USD>EUR>USD", 0.03, "-0.01"),
                row(15, "USD>GBP>USD", 0.2, "0.1"), row(20, status="failed")]
        result = study(rows)
        self.assertEqual((result["scans"], result["failed"]), (4, 1))
        self.assertEqual(result["fees"], [[0, 75], [0.01, 75], [0.02, 50], [0.05, 25], [0.1, 25]])
        self.assertEqual((result["still_there"], result["rechecked"]), (66.67, 3))
        self.assertEqual(result["median_lifetime"], 10)
        self.assertEqual(result["currencies"][0], ["USD", 100])
        self.assertIsNotNone(result["hours"][10])
        self.assertIsNone(result["hours"][11])
        self.assertIn("4 scans", draw_study(result))

    def test_scans_too_far_apart_to_measure_a_lifetime(self):
        rows = [row(5 * i, path) for i, path in enumerate("XABCD")]
        result = study(rows)
        self.assertEqual(lifetime_text(result), "less than 15 s, too short for scans 5 s apart")
        self.assertIn("too short for scans", draw_study(result))
        rows = [row(5 * i, path) for i, path in enumerate("XAAAAAABBBBBBC")]
        self.assertEqual(lifetime_text(study(rows)), "30 s")

    def test_empty(self):
        self.assertEqual(draw_study(None), "")
        with self.assertRaises(ValueError):
            study([row(0, status="failed")])

    def test_proof_matches_the_detector(self):
        path = ["EUR", "GBP", "USD", "EUR"]
        edges = build_edges(load_file("sample"))
        proof = draw_proof(path, edges, find_negative_cycle(edges), -0.5)
        self.assertIn("so this is a negative cycle", proof)
        self.assertIn("+1.2076%", proof)
        self.assertIn("so the same loop loses money", proof)
        total = float(re.search(r"The total is <b[^>]*>(\S+)</b>", proof)[1].replace("\u2212", "-"))
        self.assertAlmostEqual(total, -math.log(0.8699 * 1.2799 / 1.1001), places=6)
        self.assertIn("loses money", draw_proof(path, build_edges(load_file("sample"), 0.01), None, -1.8))
