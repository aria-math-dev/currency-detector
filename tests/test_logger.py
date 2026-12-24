import contextlib
import io
import os
import tempfile
import unittest
from unittest.mock import patch

from arbitrage.logger import log_prices, summarise
from arbitrage.rates import RatesUnavailable, load_file


class LoggerTests(unittest.TestCase):
    def run_log(self, path, scans, answers):
        """Log without waiting or using the network."""
        clock = {"now": 0}

        def sleep(seconds):
            clock["now"] += seconds

        days = scans * 60 / 86400
        with patch("arbitrage.logger.get_quotes", side_effect=answers), \
                patch("arbitrage.logger.time.time", lambda: clock["now"]), \
                patch("arbitrage.logger.time.sleep", sleep), \
                contextlib.redirect_stdout(io.StringIO()):
            log_prices(path, 0.001, 60, days)

    def test_log_rechecks_survives_failures_and_continues(self):
        snapshot, sample = load_file("snapshot"), load_file("sample")
        offline = RatesUnavailable("offline")
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "logs", "prices.csv")
            # snapshot: loop before fees only. sample: loop before and after fees.
            # A scan that finds a loop asks for prices a second time.
            self.run_log(path, 3, [snapshot, snapshot, offline, sample, snapshot])
            self.run_log(path, 2, [[], sample, offline])
            result = summarise(path)
        self.assertEqual((result["scans"], result["failed"]), (4, 1))
        self.assertEqual(result["gross_share"], 75)
        self.assertEqual(result["net_share"], 50)
        # Rechecks: same prices (survived), pairs gone (skipped), offline (skipped).
        self.assertEqual((result["survived"], result["rechecked"]), (1, 1))
        self.assertAlmostEqual(result["highest_break_even"], 0.3993, places=3)

    def test_recheck_notices_a_vanished_loop(self):
        before = load_file("sample")
        after = [dict(quote) for quote in before]
        after[1].update(bid=0.85, ask=0.86)   # EUR/GBP falls
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "prices.csv")
            self.run_log(path, 1, [before, after])
            result = summarise(path)
        self.assertEqual((result["survived"], result["rechecked"]), (0, 1))
        self.assertEqual((result["net_survived"], result["net_rechecked"]), (0, 1))

    def test_refuses_a_file_with_other_columns(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "prices.csv")
            with open(path, "w") as file:
                file.write("a,b\n1,2\n")
            with self.assertRaises(ValueError):
                self.run_log(path, 1, [])

    def test_empty_log(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "prices.csv")
            self.run_log(path, 1, [RatesUnavailable("offline")])
            with self.assertRaises(ValueError):
                summarise(path)
