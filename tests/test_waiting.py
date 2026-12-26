import math
import random
import shutil
import unittest
from array import array

from arbitrage import engine
from arbitrage.history import WAITING, add_up_waiting, choose, dollar_values, total, wait_through
from arbitrage.panels import draw_waiting

PATIENCE, MEMORY = 10, 5


def slowly(trades, gain, worst, waiting_fee, hurry_fee, place, margin=0, step=0.0001):
    """The same rules as cpp/waiting.h, written again without looking at speed. Returns placed, filled, [results]."""
    seconds = len(next(iter(gain.values())))
    cost = math.log(1 - waiting_fee) + 2 * math.log(1 - hurry_fee)
    names = sorted({name for trade in trades for name in trade})

    def known(trade, t):
        for back in range(MEMORY + 1):
            if t - back >= 0 and not math.isnan(gain[trade][t - back]):
                return gain[trade][t - back]
        return None

    def price_from(trade, first):
        return next(((s, gain[trade][s]) for s in range(first, seconds) if not math.isnan(gain[trade][s])), None)

    placed, filled, results = 0, 0, []
    for a, b in trades:
        def way_home(t):
            """(what the other two trades bring, through which currency), or None"""
            ways = []
            for c in names:
                if c not in (a, b) and (b, c) in gain and (c, a) in gain:
                    second, third = known((b, c), t), known((c, a), t)
                    if second is not None and third is not None:
                        ways.append((second + third, c))
            return max(ways, default=None)

        def go_home(s, c, own):
            """The order filled in second s. Returns the first second without it."""
            nonlocal filled
            filled += 1
            second = price_from((b, c), s + 1)
            third = second and price_from((c, a), second[0])
            if not third:
                return seconds
            results.append(own + second[1] + third[1] + cost)
            return third[0] + 1

        def own_price(t):
            home, now = way_home(t) if t >= 0 else None, known((a, b), t) if t >= 0 else None
            if home is None or (now is not None and now >= margin - home[0] - cost):
                return None
            return margin - home[0] - cost, home[1]

        t = 1 if place == "own" else 0
        while t < seconds:
            if place == "own":
                orders = [order for order in (own_price(t - 1), own_price(t - 2)) if order]
                if orders:
                    placed += 1
                    own, c = min(orders, key=lambda order: order[0])
                    if a < b:      # it sells, so the next step up. These pairs are all written in ABC order
                        own = math.log(math.ceil(math.exp(own) / step - 1e-6) * step)
                    else:
                        own = -math.log(math.floor(math.exp(-own) / step + 1e-6) * step)
                    if worst[(b, a)][t] < -own - 1e-12:
                        t = go_home(t, c, own)
                        continue
                t += 1
                continue
            own, home, now = -gain[(b, a)][t], way_home(t), known((a, b), t)
            if math.isnan(own) or not home or own + home[0] + cost <= 1e-12 or (now is not None and now >= own):
                t += 1
                continue
            placed += 1
            last_chance, s = None, t + 1
            while s < seconds:
                seen = worst[(b, a)][s]
                if seen <= -own + 1e-12 if place == "first" else seen < -own - 1e-12:
                    t = go_home(s, home[1], own)
                    break
                if s == last_chance:
                    t = s + 1
                    break
                again = way_home(s)
                if s >= t + PATIENCE or not again or own + again[0] + cost <= 1e-12:
                    last_chance = s + 1
                s += 1
            else:
                t = seconds
    return placed, filled, results


@unittest.skipIf(shutil.which("g++") is None, "g++ is not installed")
class WaitingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if engine.load() is None:
            engine.build()
        engine.library = engine.load()

    def test_same_answer_as_the_slow_version(self):
        rng = random.Random(7)
        seconds, day, trades, gain, worst = 1500, {}, [], {}, {}
        for base, quote in ("AB", "BC", "AC", "CD", "AD", "BD"):
            sides = []
            for _ in range(2):
                last = [rng.gauss(-0.0003, 0.0004) if rng.random() < 0.5 else math.nan for _ in range(seconds)]
                sides.append((last, [value - rng.choice([0, 0.0002]) for value in last]))
            day[(base, quote)] = tuple(array("d", side) for side in
                                       (sides[0][0], sides[1][0], sides[0][1], sides[1][1], [500] * seconds, [500] * seconds)
                                       ) + (0.0001, 9)
            trades += [(base, quote), (quote, base)]
            gain[(base, quote)], gain[(quote, base)] = sides[0][0], sides[1][0]
            worst[(base, quote)], worst[(quote, base)] = sides[0][1], sides[1][1]
        accounts, places = [("free", 0, 0), ("fee", 0.0001, 0.0002)], [("last", 0, 0), ("first", 1, 0), ("own", 2, 0.0002)]
        for (_, waiting, hurry), answer in zip(accounts, wait_through(day, accounts, places)):
            for place, _, margin in places:
                placed, filled, results = slowly(trades, gain, worst, waiting, hurry, place, math.log1p(margin))
                self.assertGreater(len(results), 20)
                got = total(answer[place].values())
                self.assertEqual(got[:4], [placed, filled, len(results), sum(value > 1e-12 for value in results)])
                self.assertAlmostEqual(got[4], sum(100 * math.expm1(value) for value in results))

    def one_loop(self, after, extra=(), step=0.0001, traded=200, second=None):
        """A > USDT > C > A. The order waits in A/USDT at 1.01 and somebody pays `after` for it in second 3."""
        def side(*prices):
            row = array("d", [math.nan]) * 40
            for t, price in prices:
                row[t] = math.log(price)
            return row
        empty, steady = side(), side(*((t, 1.0) for t in range(40)))
        buying = side((1, 1 / 1.01), (3, 1 / after))
        middle = side(*second) if second else steady
        much = array("d", [traded]) * 40
        day = {("A", "USDT"): (empty, buying, empty, buying, much, much, step, 1),
               ("USDT", "C"): (middle, empty, middle, empty, much, much, step, 1),
               ("C", "A"): (side(*((t, 1.0) for t in range(40)), *extra), empty, steady, empty, much, much, step, 1)}
        return {name: dict(zip(("placed", "filled", "finished", "won", "sum", "dollars"), total(pairs.values())))
                for name, pairs in wait_through(day, [("free", 0, 0)])[0].items()}

    def test_somebody_must_trade_past_the_price(self):
        past, at, short = self.one_loop(1.02), self.one_loop(1.01), self.one_loop(1.005)
        self.assertEqual((past["last"]["filled"], at["last"]["filled"], short["last"]["filled"]), (1, 0, 0))
        self.assertEqual((past["first"]["filled"], at["first"]["filled"]), (1, 1))
        self.assertAlmostEqual(past["last"]["sum"], 1)            # it earns its own price, not the better one

    def test_the_other_trades_take_later_prices(self):
        result = self.one_loop(1.02, [(4, 0.97)])["last"]         # the way home got worse after the order filled
        self.assertEqual((result["finished"], result["won"]), (1, 0))
        self.assertAlmostEqual(result["sum"], 100 * (1.01 * 0.97 - 1))

    def test_a_quiet_pair_is_waited_for(self):
        prices = [(t, 1.0) for t in range(4)] + [(30, 0.98)]       # nobody trades it between seconds 3 and 30
        result = self.one_loop(1.02, second=prices)["last"]
        self.assertEqual((result["filled"], result["finished"]), (1, 1))
        self.assertAlmostEqual(result["sum"], 100 * (1.01 * 0.98 - 1))

    def test_own_price_keeps_its_margin(self):
        result = self.one_loop(1.02)["own 0.005"]                 # two people pay more than the 1.005 it asks for
        self.assertEqual((result["filled"], result["finished"]), (2, 2))
        self.assertAlmostEqual(result["sum"], 2 * 0.5)            # and it gets exactly 1.005 from each
        self.assertEqual(self.one_loop(1.004)["own 0.005"]["filled"], 1)   # only from the first one

    def test_prices_that_do_not_exist_are_not_used(self):
        self.assertEqual(self.one_loop(1.02, step=0.02)["own 0.005"]["filled"], 0)      # 1.005 becomes 1.02, and nobody pays more
        result = self.one_loop(1.05, step=0.02)["own 0.005"]
        self.assertAlmostEqual(result["sum"], 2)

    def test_dollars(self):
        self.assertAlmostEqual(self.one_loop(1.02)["last"]["dollars"], 200 * 0.01)
        self.assertAlmostEqual(self.one_loop(1.02, traded=5000)["last"]["dollars"], 1000 * 0.01)    # the limit
        day = {("BTC", "USDT"): ([math.log(100)],), ("USDT", "TRY"): ([math.log(40)],), ("BTC", "TRY"): ([1],)}
        self.assertEqual({name: round(value, 9) for name, value in dollar_values(day).items()},
                         {"USDT": 1, "BTC": 100, "TRY": 0.025})

    def test_choosing_is_judged_on_other_days(self):
        def row(amount, finished=40):
            return [100, 50, finished, 20, amount, amount * 10]
        first = {"last": {"AB": row(4.0), "CD": row(-4.0), "EF": row(9.0, 3)}, "own": {"AB": row(3.0)}}
        later = {"last": {"AB": row(-2.0), "CD": row(8.0)}, "own": {"AB": row(5.0)}}
        best = choose([first, later])
        self.assertEqual((best["place"], best["pairs"], best["before"][4], best["after"][4]), ("last", ["AB"], 4, -2))
        self.assertEqual((best["good_days"], best["days"]), (0, 1))
        self.assertIsNone(choose([later | {"own": {}, "last": {}}, first]))

    def test_table_on_the_page(self):
        def day(last, own):
            return {"last": {"AB": [100, 50, 40, 20, last, last * 10]}, "first": {}, "own": {"AB": [100, 50, 40, 20, own, own * 10]}}
        waiting = [add_up_waiting(account, [day(-0.4, 0.8), day(-0.4, -0.2)]) for account in WAITING]
        table = draw_waiting({"days": [0, 0], "waiting": waiting})
        self.assertIn('<tr><td>Ordinary account (0.1% fee)<td class="down">\u22120.0100%<td>none'
                      '<td class="up">+0.0200%<td class="down">\u22120.0050%<td class="down">\u2212$2.00', table)
        self.assertEqual(draw_waiting({"days": [], "fees": []}), "")
