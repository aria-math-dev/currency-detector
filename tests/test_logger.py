import contextlib
import io
import os
import tempfile
import unittest
from unittest.mock import patch

from arbitrage.logger import log_prices, summarise
from arbitrage.rates import RatesUnavailable, load_file


class LoggerTests(unittest.TestCase):
    def run_log(self, path, answers):
        """Log one scan per answer without waiting or using the network."""
        clock = {"now": 0}

        def sleep(seconds):
            clock["now"] += seconds

        days = len(answers) * 60 / 86400
        with patch("arbitrage.logger.get_quotes", side_effect=answers), \
                patch("arbitrage.logger.time.time", lambda: clock["now"]), \
                patch("arbitrage.logger.time.sleep", sleep), \
                contextlib.redirect_stdout(io.StringIO()):
            log_prices(path, 0.001, 60, days)

    def test_log_survives_failures_and_continues(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "logs", "prices.csv")
            # snapshot: loop before fees only. sample: loop before and after fees.
            self.run_log(path, [load_file("snapshot"), RatesUnavailable("offline"),
                                load_file("sample")])
            self.run_log(path, [[], load_file("snapshot")])
            result = summarise(path)
        self.assertEqual((result["scans"], result["failed"]), (4, 1))
        self.assertEqual(result["gross_share"], 75)
        self.assertEqual(result["net_share"], 25)
        self.assertAlmostEqual(result["largest_net"], 0.7936, places=3)

    def test_empty_log(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "prices.csv")
            self.run_log(path, [RatesUnavailable("offline")])
            with self.assertRaises(ValueError):
                summarise(path)
