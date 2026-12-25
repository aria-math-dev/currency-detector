import os
import random
import tempfile
import unittest

from arbitrage import evidence
from arbitrage.evidence import GAP_COLUMNS, RUN_COLUMNS, add_rows, average, best_choice, careful, conclude, gap_rows, once, total
from arbitrage.paper import PaperTrader
from tests.test_paper import PATH, market


def gap(promised, trades, result):
    names = "ABCDEFGH"
    row = dict.fromkeys(GAP_COLUMNS[3:], result)
    return {"time_utc": "2026-12-25T10:00:00", "path": ">".join(names[:trades] + "A"), "promised": promised, **row}


def apart(gaps):
    """The same gaps, but ten seconds after each other."""
    return [{**row, "time_utc": f"2026-12-25T10:{i // 6:02}:{i % 6 * 10:02}"} for i, row in enumerate(gaps)]


def text_rows(rows):
    return [{key: str(value) for key, value in row.items()} for row in rows]


class EvidenceTests(unittest.TestCase):
    def test_rows_of_a_trader(self):
        trader = PaperTrader(0, here=0.03)
        trader.look(0, [(-0.00995, PATH)], market())
        trader.settle(5, market())
        trader.look(6, [], market())
        trader.look(7, [(-0.00995, PATH)], market())
        trader.forget()   # only the trip without delay had ended
        first, second = gap_rows(trader)
        self.assertEqual(first["path"], "USDT>ETH>BTC>USDT")
        self.assertAlmostEqual(first["by_one_here"], 5)
        self.assertAlmostEqual(first["at_once_here"], 5)
        self.assertEqual(set(second) & set(GAP_COLUMNS[3:]), {"by_one_0", "at_once_0"})

    def test_total_and_choice(self):
        gaps = text_rows([gap(0.01, 3, -1), gap(0.01, 6, -2), gap(0.3, 6, 4), gap(0.3, 3, -1)])
        gaps[3]["by_one_10"] = ""   # the connection broke, so nobody knows
        self.assertEqual(total(gaps, "by_one_10"), (1, 3))
        self.assertEqual(total(gaps, "by_one_10", 0.1), (4, 1))
        self.assertEqual(total(gaps, "by_one_10", 0, 3), (-1, 1))
        self.assertEqual(best_choice(gaps, "by_one_10")[1], 99)

    def test_conclusion(self):
        random.seed(2)
        with tempfile.TemporaryDirectory() as folder:
            def run(day, gaps, rupee):
                add_rows(os.path.join(folder, "runs.csv"), RUN_COLUMNS, [dict(zip(RUN_COLUMNS, (
                    f"2026-12-{day}T10:00:00+00:00", 300, 1000, 20.5, len(gaps), 91.2, rupee, 0)))])
                add_rows(os.path.join(folder, "gaps.csv"), GAP_COLUMNS, apart(gaps))
            run(25, [gap(0.02, 3, 0.5)] * 3, 0.18)
            text = conclude(folder)
            self.assertIn("1 sample on 1 day,", text)
            self.assertIn("Not enough gaps yet", text)
            # Large gaps pay in the first half and lose in the second: the trap this table is for.
            run(26, [gap(0.02, 3, -0.1)] * 30 + [gap(0.5, 3, 1)] * 7, "")
            run(27, [gap(0.5, 3, -1)] * 40, 0.2)
            text = conclude(folder)
        self.assertIn("3 samples on 3 days, 15 minutes", text)
        self.assertIn("| 91 ms, measured from the computer that took the samples | 80 |", text)
        self.assertIn("| +7.00 (7 gaps) | \u221240.00 (40 gaps) |", text)
        self.assertIn("rupee and Binance together: 0.2% (median 0.2%, 2 samples)", text)
        self.assertIn("2 of 3 | needs 10 samples |", text)

    def test_careful_trader_only_uses_the_past(self):
        bad, good = text_rows([gap(0.02, 3, -1)] * 5), text_rows([gap(0.02, 3, 2)] * 5)
        self.assertEqual(careful([bad, bad, bad], "by_one_10"), (0, 0))       # never a reason to trade
        # +10 seen, so it trades and loses 5. Still +5 seen, so once more. Then nothing is left to trust.
        self.assertEqual(careful([good, bad, bad, bad, bad], "by_one_10"), (-10, 2))
        self.assertEqual(careful([good, good], "by_one_10"), (10, 1))         # the first one is never traded

    def test_the_same_offer_counts_once(self):
        times = ("00.000", "00.004", "00.900", "01.000", "01.500")
        rows = [{"path": "A>B>C>A", "time_utc": f"2026-12-25T10:00:{second}"} for second in times]
        rows.append({"path": "D>E>F>D", "time_utc": "2026-12-25T10:00:01.600"})
        rows.append({"path": "E>D>G>E", "time_utc": "2026-12-25T10:00:01.700"})   # D and E again, the other way
        self.assertEqual([row["time_utc"][-6:] for row in once(rows)], ["00.000", "01.000", "01.600"])

    def test_average_needs_enough_samples(self):
        samples = [text_rows([gap(0.02, 3, dollars)]) for dollars in (-1, -3)] * 5
        self.assertEqual(average(samples[:9], "by_one_10"), "needs 10 samples")
        self.assertEqual(average(samples, "by_one_10"), "\u22122.00 (\u22122.65 to \u22121.35)")

    def test_no_rule_earns_anything(self):
        with tempfile.TemporaryDirectory() as folder:
            add_rows(os.path.join(folder, "runs.csv"), RUN_COLUMNS, [dict(zip(RUN_COLUMNS, (
                "2026-12-25T10:00:00+00:00", 300, 1000, 20.5, 50, 91.2, 0.1, 0)))])
            add_rows(os.path.join(folder, "gaps.csv"), GAP_COLUMNS, apart([gap(0.02, 3, -0.1)] * 50))
            self.assertIn("| one order after the other | 10 ms | none of the 15 rules earned anything | | |", conclude(folder))

    def test_no_prices_from_a_market(self):
        def down():
            raise evidence.RatesUnavailable("closed")
        self.assertEqual(evidence.best_fee(down), "")
