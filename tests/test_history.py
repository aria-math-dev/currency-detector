import math
import random
import shutil
import unittest
from array import array
from itertools import permutations

from arbitrage import engine
from arbitrage.history import DAY, add_up, look_through, read_trades
from arbitrage.panels import draw_history


def next_time(side, t):
    """The first second from t on in which there was a price, or None."""
    return next((s for s in range(t, len(side)) if not math.isnan(side[s])), None)


def row(price, when, buyer_waits):
    return f"1,{price},2.5,1,1,{when},{buyer_waits},True\n".encode()


class HistoryTests(unittest.TestCase):
    def test_reads_who_was_in_a_hurry(self):
        midnight = 1_798_156_800
        selling, buying, lowest, highest, sold, bought, step, count = read_trades([
            b"agg_trade_id,price,quantity\n",
            row(100, (midnight + 5) * 1_000_000 + 7, "True"),
            row(101, (midnight + 5) * 1_000_000 + 9, "False"),
            row(103, (midnight + 5) * 1_000_000 + 11, "False"),
            row(102, (midnight + 5) * 1000 + 900, "true"),       # older files count in milliseconds
            row(999, (midnight - 1) * 1_000_000, "True")], midnight)
        self.assertEqual((count, len(selling)), (4, DAY))
        self.assertAlmostEqual(math.exp(selling[5]), 102)        # the last one in that second
        self.assertAlmostEqual(math.exp(buying[5]), 1 / 103)
        self.assertAlmostEqual(math.exp(lowest[5]), 100)         # and the worst one
        self.assertAlmostEqual(math.exp(highest[5]), 1 / 103)
        self.assertEqual((sold[5], bought[5], step), (100 * 2.5, 103 * 2.5, 1))
        self.assertTrue(math.isnan(selling[6]))

    @unittest.skipIf(shutil.which("g++") is None, "g++ is not installed")
    def test_same_answer_as_trying_every_loop(self):
        if engine.load() is None:
            engine.build()
        engine.library = engine.load()
        rng = random.Random(4)
        seconds, fees = 300, [0, 0.001]
        day, rates = {}, {}
        for base, quote in ("AB", "BC", "AC", "CD", "AD", "BD"):
            often = 0.1 if quote == "D" and base == "B" else 0.6      # one pair is quiet for long stretches
            sell = [math.log(rng.gauss(1, 0.002)) if rng.random() < often else math.nan for _ in range(seconds)]
            buy = [math.log(rng.gauss(1, 0.002)) if rng.random() < often else math.nan for _ in range(seconds)]
            day[(base, quote)] = (array("d", sell), array("d", buy), array("d", sell), array("d", buy), array("d", sell), array("d", buy), 1, 10)
            rates[(base, quote)], rates[(quote, base)] = sell, buy
        loops = [loop for loop in permutations("ABCD", 3) if loop[0] == min(loop)]
        checked, highest, expected = 0, -9, [[0, 0, 0, 0.0, 0, 0.0, 0, 0.0] for _ in fees]

        def gain(loop, t):
            return sum(rates[(loop[i], loop[(i + 1) % 3])][t] for i in range(3))

        def a_second_later(loop, t):
            """(what the loop brings, whether a pair had to be waited for), or None if the day ended first."""
            sides = [rates[(loop[i], loop[(i + 1) % 3])] for i in range(3)]
            times = [next_time(side, t + 1) for side in sides]
            if None in times:
                return None
            return sum(side[s] for side, s in zip(sides, times)), max(times) > t + 1, max(times) > t + 11

        for t in range(seconds):
            known = [(gain(loop, t), loop) for loop in loops if not math.isnan(gain(loop, t))]
            if not known:
                continue
            checked += 1
            best, loop = max(known)
            highest = max(highest, best)
            later = a_second_later(loop, t)
            for fee, result in zip(fees, expected):
                cost = 3 * math.log(1 - fee)
                if best + cost > 0:
                    result[0] += 1
                    if later:
                        value = 100 * math.expm1(later[0] + cost)
                        result[1] += 1
                        result[2] += later[0] + cost > 0
                        result[3] += value
                        result[4] += later[1]
                        result[5] += value if later[1] else 0
                        result[6] += later[2]
                        result[7] += value if later[2] else 0
        answer = look_through(day, fees)
        self.assertEqual((answer["checked"], answer["loops"], answer["trades"]), (checked, 8, 60))
        self.assertAlmostEqual(answer["highest_fee"], 1 - math.exp(-highest / 3))
        for level, result in zip(answer["levels"], expected):
            self.assertGreater(result[1], 10)
            self.assertEqual([level["open"], level["tried"], level["won"], level["late"]], result[:3] + [result[4]])
            self.assertAlmostEqual(level["sum"], result[3])
            self.assertAlmostEqual(level["late_sum"], result[5])
            self.assertGreater(level["late"], 10)     # quiet pairs are waited for, not left out
            self.assertEqual(level["slow"], result[6])
            self.assertAlmostEqual(level["slow_sum"], result[7])
        self.assertGreater(answer["levels"][0]["slow"], 0)      # the quiet pair really was waited for

    @unittest.skipIf(shutil.which("g++") is None, "g++ is not installed")
    def test_longer_loops_give_the_same_answer_as_trying_every_loop(self):
        if engine.load() is None:
            engine.build()
        engine.library = engine.load()
        rng = random.Random(7)
        seconds, fees = 300, [0, 0.0005, 0.001]
        day, rates = {}, {}
        for base, quote in ("AB", "BC", "AC", "CD", "AD", "BD"):
            sell = [math.log(rng.gauss(1, 0.002)) if rng.random() < 0.7 else math.nan for _ in range(seconds)]
            buy = [math.log(rng.gauss(1, 0.002)) if rng.random() < 0.7 else math.nan for _ in range(seconds)]
            day[(base, quote)] = tuple(array("d", side) for side in (sell, buy) * 3) + (1, 10)
            rates[(base, quote)], rates[(quote, base)] = sell, buy
        loops = [loop for length in (3, 4) for loop in permutations("ABCD", length) if loop[0] == min(loop)]

        def gain(loop, t, fee):
            trades = len(loop)
            return sum(rates[(loop[i], loop[(i + 1) % trades])][t] for i in range(trades)) + trades * math.log(1 - fee)

        answer = look_through(day, fees, longest=4)
        self.assertEqual(answer["loops"], len(loops))
        for fee, level in zip(fees, answer["levels"]):
            opened = tried = won = late = 0
            total = 0.0
            for t in range(seconds):
                known = [(gain(loop, t, fee), loop) for loop in loops if not math.isnan(gain(loop, t, fee))]
                if not known or max(known)[0] <= 1e-12:
                    continue
                opened += 1
                loop = max(known)[1]
                sides = [rates[(loop[i], loop[(i + 1) % len(loop)])] for i in range(len(loop))]
                times = [next_time(side, t + 1) for side in sides]
                if None not in times:
                    later = sum(side[s] for side, s in zip(sides, times)) + len(loop) * math.log(1 - fee)
                    tried += 1
                    late += max(times) > t + 1
                    won += later > 1e-12
                    total += 100 * math.expm1(later)
            self.assertGreater(tried, 10)
            self.assertEqual([level["open"], level["tried"], level["won"], level["late"]], [opened, tried, won, late])
            self.assertAlmostEqual(level["sum"], total)

    def test_adding_up_days(self):
        def day(opened, tried, won, total):
            return {"checked": 100, "levels": [{"open": opened, "tried": tried, "won": won, "sum": total},
                                               {"open": 0, "tried": 0, "won": 0, "sum": 0}]}
        first, second = add_up({"fees": [0, 0.001], "days": [day(10, 4, 3, 0.2), day(30, 6, 1, -0.4)]})
        self.assertEqual((first["share"], first["tried"], first["won"], first["good_days"]), (20, 10, 40, 1))
        self.assertAlmostEqual(first["average"], -0.02)
        self.assertEqual((second["share"], second["won"], second["average"]), (0, None, None))

    def test_table_on_the_page(self):
        day = {"date": "2026-12-01", "trades": 1234, "checked": 100,
               "levels": [{"open": 10, "tried": 4, "won": 1, "sum": -0.2}, {"open": 0, "tried": 0, "won": 0, "sum": 0}]}
        result = {"fees": [0, 0.001], "days": [day, {**day, "date": "2026-12-02"}]}
        table = draw_history(result, add_up(result))
        self.assertIn("2 days of real trades, 2026-12-01 to 2026-12-02", table)
        self.assertIn('<td>25.0%<td class="down">\u22120.0500%<td>0 of 2', table)
        self.assertIn("<td>0.1%<td>0 (0%)<td>0<td>none", table)
