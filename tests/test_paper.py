import json
import math
import os
import tempfile
import unittest
from unittest.mock import patch

from arbitrage.graph import build_edges
from arbitrage.engine import find_arbitrage
from arbitrage.paper import (NO_RULES, Account, PaperTrader, Trip, TripAtOnce, fetch_rules, most_in,
                             parse_rules, round_down, start_at_home)
from arbitrage.rates import load_file
from arbitrage.risk import Guard


def market(btc_bid=101.0):
    """USDT > ETH > BTC > USDT gains 1% before fees: 1/10 ETH, 0.1 BTC each, sold at 101."""
    return {("ETH", "USDT"): {"bid": 9.9, "ask": 10.0, "bid_size": 500, "ask_size": 50},
            ("ETH", "BTC"): {"bid": 0.1, "ask": 0.11, "bid_size": 500, "ask_size": 500},
            ("BTC", "USDT"): {"bid": btc_bid, "ask": btc_bid + 1, "bid_size": 500, "ask_size": 500}}


PATH = ["USDT", "ETH", "BTC", "USDT"]


def rule(**changes):
    return {**NO_RULES, **changes}


def one(delay):
    return Account(delay, False)


def trip(delay, prices, start=100, rules=None, fee=0, later=(), at_once=False):
    """Go around PATH. later is a list of (second, prices) that replace the first ones."""
    journey = TripAtOnce(delay, PATH, start, 0, prices, fee) if at_once else Trip(delay, PATH, start, 0, prices)
    now = prices
    for second, prices in [*later, (99, None)]:
        journey.run(second - 1e-6, now, rules or {}, fee)
        now = prices
    return journey


class PaperTests(unittest.TestCase):
    def test_everything_fills(self):
        for delay in (0, 0.05):
            journey = trip(delay, market())
            self.assertEqual(journey.outcome, "finished")
            self.assertAlmostEqual(journey.profit(), 1)
        self.assertAlmostEqual(trip(0, market(), fee=0.001).profit(), 100 * (1.01 * 0.999 ** 3 - 1))

    def test_same_profit_as_the_detector_on_real_prices(self):
        quotes = load_file("snapshot")
        prices = {(quote["base"], quote["quote"]): quote for quote in quotes}
        for loop in find_arbitrage(build_edges(quotes)):
            path = start_at_home(loop["path"])
            start = most_in(path, prices, 0, budget=1e12) * 0.999
            journey = Trip(0, path, start, 0, prices)
            journey.run(0, prices, {}, 0)
            self.assertEqual(journey.outcome, "finished")
            self.assertAlmostEqual(journey.cash / start * 100, loop["profit_percent"], places=9)

    def test_first_price_gone_costs_nothing(self):
        gone = market()
        gone[("ETH", "USDT")] = dict(gone[("ETH", "USDT")], ask=10.01)
        journey = trip(0.05, market(), later=[(0.04, gone)])
        self.assertEqual((journey.outcome, journey.profit()), ("missed", 0))

    def test_last_price_gone_means_selling_at_a_loss(self):
        # We hold 1 BTC when the price drops from 101 to 99. The limit stops the
        # third order, and one delay later the BTC is sold at 99.
        journey = trip(0.05, market(), later=[(0.12, market(btc_bid=99.0))])
        self.assertEqual(journey.outcome, "broken")
        self.assertAlmostEqual(journey.profit(), -1)

    def test_price_that_recovers_is_not_missed(self):
        journey = trip(0.05, market(), later=[(0.01, market(btc_bid=99.0)), (0.12, market(btc_bid=102.0))])
        self.assertEqual(journey.outcome, "finished")
        self.assertAlmostEqual(journey.profit(), 2)

    def test_somebody_else_took_most_of_it(self):
        # Only 0.4 of our 1 BTC finds a buyer. The rest waits for the next quote.
        thin = market()
        thin[("BTC", "USDT")] = dict(thin[("BTC", "USDT")], bid_size=0.4)
        journey = trip(0.05, market(), later=[(0.12, thin), (1.0, market(btc_bid=98.0))])
        self.assertEqual(journey.outcome, "broken")
        # 0.4 at 101 with the loop, 0.4 at 101 on the way home, 0.2 at 98.
        self.assertAlmostEqual(journey.profit(), 0.8 * 101 + 0.2 * 98 - 100)

    def test_nobody_buys_so_patience_ends(self):
        thin = market(btc_bid=50.0)
        thin[("BTC", "USDT")]["bid_size"] = 0.001
        thin[("ETH", "BTC")]["ask"] = 11   # or it would go home through ETH
        journey = trip(0.05, market(), later=[(0.12, thin)])
        self.assertEqual(journey.outcome, "broken")
        self.assertAlmostEqual(journey.profit(), -50)

    def test_stuck_without_a_direct_way_home(self):
        prices = {("X", "BTC"): {"bid": 1, "ask": 1, "bid_size": 9, "ask_size": 9},
                  ("BTC", "USDT"): {"bid": 7, "ask": 7, "bid_size": 9, "ask_size": 9}}
        journey = Trip(0, PATH, 100, 0, market())
        self.assertEqual(journey.way_home("X", prices), "BTC")
        self.assertIsNone(journey.way_home("Y", prices))

    def test_the_way_home_avoids_a_pair_with_a_wide_spread(self):
        # Real case: DOGE/BTC had a spread of 1%, DOGE/USDT and BTC/USDT almost none.
        def pair(bid, ask):
            return {"bid": bid, "ask": ask, "bid_size": 1e9, "ask_size": 1e9}
        prices = {("DOGE", "BTC"): pair(0.00000101, 0.00000102), ("DOGE", "USDT"): pair(0.05050, 0.05051),
                  ("BTC", "USDT"): pair(49800, 49801)}
        journey = Trip(0, ["BTC", "DOGE", "USDT", "BTC"], 1, 0, prices)
        self.assertEqual(journey.way_home("DOGE", prices, 0.0001), "USDT")
        self.assertEqual(journey.way_home("DOGE", prices, 0.01), "BTC")   # two fees would cost more
        journey = TripAtOnce(0, ["BTC", "DOGE", "USDT", "BTC"], 1, 0, prices, 0)
        self.assertAlmostEqual(journey.cost_of("DOGE", 1e6, prices, 0), 1e6 * 0.05051 / 49800)

    def test_one_stuck_currency_is_sold_through_another(self):
        size = {"bid_size": 9, "ask_size": 9}
        prices = {("BTC", "USDT"): {"bid": 7, "ask": 7, **size}, ("X", "BTC"): {"bid": 1, "ask": 1, **size}}
        journey = Trip(0, PATH, 100, 0, market())
        journey.leg, journey.planned, journey.stuck = 3, False, {"X": 2.0, "BTC": 1.0}
        for second in range(3):
            journey.run(second, {name: dict(quote) for name, quote in prices.items()}, {}, 0)
        self.assertEqual(journey.outcome, "broken")
        self.assertAlmostEqual(journey.cash, 21)   # 2 X become 2 BTC, and 3 BTC become 21 USDT

    def test_at_once_earns_the_same_when_nothing_moves(self):
        for fee in (0, 0.001):
            ours, theirs = (trip(0.05, market(), fee=fee, at_once=way) for way in (True, False))
            self.assertEqual(ours.outcome, "finished")
            self.assertAlmostEqual(ours.profit(), theirs.profit())

    def test_at_once_needs_only_one_delay(self):
        # The price drops after 120 ms. One by one the last order is too late, at once it is not.
        drop = [(0.12, market(btc_bid=99.0))]
        self.assertEqual(trip(0.05, market(), later=drop).outcome, "broken")
        journey = trip(0.05, market(), later=drop, at_once=True)
        self.assertEqual(journey.outcome, "finished")
        self.assertAlmostEqual(journey.profit(), 1)

    def test_at_once_last_order_fails(self):
        # We hold 1 BTC too much and sell it at 99, one delay later.
        journey = trip(0.05, market(), later=[(0.04, market(btc_bid=99.0))], at_once=True)
        self.assertEqual(journey.outcome, "broken")
        self.assertAlmostEqual(journey.profit(), -1)

    def test_at_once_first_order_fails(self):
        # We gave away 10 ETH that we did not get back, so we buy them at 10.05. We still got 101 for the BTC.
        gone = market()
        gone[("ETH", "USDT")] = dict(gone[("ETH", "USDT")], ask=10.05)
        journey = trip(0.05, market(), later=[(0.04, gone)], at_once=True)
        self.assertEqual(journey.outcome, "broken")
        self.assertAlmostEqual(journey.profit(), 101 - 100.5)
        self.assertAlmostEqual(trip(0.05, market(), fee=0.001, later=[(0.04, gone)], at_once=True).profit(),
                               101 * 0.999 ** 3 - 100.5 * 0.999 / 0.999)

    def test_at_once_middle_order_fails(self):
        # 10 ETH too much (sold at 9.9), 1 BTC too little (bought at 102).
        gone = market()
        gone[("ETH", "BTC")] = dict(gone[("ETH", "BTC")], bid=0.09)
        journey = trip(0.05, market(), later=[(0.04, gone)], at_once=True)
        self.assertAlmostEqual(journey.profit(), -100 + 101 + 99 - 102)

    def test_at_once_everything_gone_costs_nothing(self):
        gone = market(btc_bid=99.0)
        gone[("ETH", "USDT")] = dict(gone[("ETH", "USDT")], ask=11)
        gone[("ETH", "BTC")] = dict(gone[("ETH", "BTC")], bid=0.09)
        journey = trip(0.05, market(), later=[(0.04, gone)], at_once=True)
        self.assertEqual((journey.outcome, journey.profit()), ("missed", 0))

    def test_buying_back_through_another_currency(self):
        size = {"bid_size": 9, "ask_size": 9}
        prices = {("X", "BTC"): {"bid": 2, "ask": 2, **size}, ("BTC", "USDT"): {"bid": 50, "ask": 50, **size}}
        journey = TripAtOnce(0, PATH, 100, 0, market(), 0)
        self.assertAlmostEqual(journey.cost_of("X", 3, prices, 0), 300)
        self.assertAlmostEqual(journey.cost_of("X", 3, prices, 0.1), 300 / 0.9 / 0.9)

    def test_rounding_leaves_crumbs(self):
        # 105 USDT buys 10.5 ETH, rounded down to 10. The other 5 USDT were never spent.
        journey = trip(0, market(), start=105, rules={("ETH", "USDT"): rule(step=1)})
        self.assertAlmostEqual(journey.profit(), 1)
        # 0.9 of the 1.0 BTC is sold. The 0.1 left is too small to sell, but still worth 10.1.
        journey = trip(0, market(), rules={("BTC", "USDT"): rule(step=0.9)})
        self.assertEqual(journey.outcome, "finished")
        self.assertAlmostEqual(journey.profit(), 1)

    def test_refused_when_too_small(self):
        for limit in (rule(min_value=5), rule(min_size=1), rule(step=1)):
            journey = trip(0, market(), start=4, rules={("ETH", "USDT"): limit})
            self.assertEqual((journey.outcome, journey.profit()), ("refused", 0))

    def test_round_down(self):
        self.assertAlmostEqual(round_down(0.3, 0.1), 0.3)
        self.assertAlmostEqual(round_down(0.39, 0.1), 0.3)
        self.assertEqual(round_down(0.39, 0), 0.39)

    def test_most_in(self):
        self.assertAlmostEqual(most_in(PATH, market(), 0), 500)   # 50 ETH at 10 USDT
        prices = market()
        prices[("ETH", "USDT")]["ask_size"] = 1e9
        prices[("ETH", "BTC")]["bid_size"] = 1e9
        self.assertAlmostEqual(most_in(PATH, prices, 0), 1000)    # the budget
        self.assertIsNone(most_in(["ETH", "BTC", "ETH"], {("ETH", "BTC"): market()[("ETH", "BTC")]}, 0))

    def test_starts_from_dollars(self):
        self.assertEqual(start_at_home(["ETH", "BTC", "USDT", "ETH"]), PATH)
        self.assertEqual(start_at_home(["X", "Y", "X"]), ["X", "Y", "X"])

    def test_only_gaps_worth_it_and_each_only_once(self):
        trader = PaperTrader(0)
        loops = [(-math.log(1.01), PATH)]   # promises 1% of 500 dollars
        tiny = market()
        tiny[("ETH", "USDT")] = dict(tiny[("ETH", "USDT")], ask_size=0.05)   # 1% of 50 cents
        trader.look(0, loops, tiny)
        self.assertEqual(trader.opened, [])
        trader.look(1, loops, market())
        trader.look(2, loops, market())   # still the same gap
        self.assertEqual(len(trader.opened), 1)
        self.assertAlmostEqual(trader.opened[0][2], 5)
        trader.look(3, [], market())
        trader.look(4, loops, market())
        self.assertEqual(len(trader.opened), 2)
        trader.settle(9, market())
        self.assertIn("2, promising $10.00 in total", trader.summary()[0])
        self.assertIn("one order after the other, 50 ms: 2 finished, 0 broken off halfway, 0 missed, 0 refused as too small, "
                      "result +10.0000 dollars", trader.summary()[3])

    def test_an_offer_that_comes_right_back_is_not_taken_again(self):
        trader, loops = PaperTrader(0), [(-math.log(1.01), PATH)]
        for now in (0, 0.004, 0.5):      # opens three times within a second
            trader.look(now, loops, market())
            trader.look(now + 0.001, [], market())
        self.assertEqual(len(trader.opened), 1)
        trader.look(0.9, loops, market())
        trader.look(1.0, loops, market())   # still open, and now a second has passed
        self.assertEqual(len(trader.opened), 2)

    def test_most_dollars_beats_most_percent(self):
        prices = market()
        for name, size in (("ETH", 0.01), ("LTC", 50)):
            prices[(name, "USDT")] = {"bid": 9.9, "ask": 10.0, "bid_size": 500, "ask_size": size}
            prices[(name, "BTC")] = {"bid": 0.1, "ask": 0.11, "bid_size": 500, "ask_size": 500}
        trader = PaperTrader(0)
        trader.look(0, [(-math.log(1.05), PATH), (-math.log(1.01), ["USDT", "LTC", "BTC", "USDT"])], prices)
        self.assertEqual(trader.done[one(0)][0].path[1], "LTC")

    def losing_trader(self, gaps, **limits):
        """Every gap closes before the second order arrives, so every trip loses 1 dollar or so."""
        trader = PaperTrader(0, here=0.03, **limits)
        for second in range(0, gaps * 20, 20):
            trader.look(second, [(-math.log(1.01), PATH)], market())
            trader.settle(second + 0.015, market())
            trader.settle(second + 15, market(btc_bid=90.0))
            trader.look(second + 16, [], market())
        return trader

    def test_loss_limit(self):
        free = self.losing_trader(6)
        self.assertEqual([len(free.done[one(delay)]) for delay in (0.05, 0.03)], [6, 6])
        lost = -free.guards[one(0.05)].total / 6
        careful = self.losing_trader(6, max_loss=2.5 * lost)
        self.assertEqual(len(careful.done[one(0.05)]), 3)
        self.assertIn("the limit is", careful.guards[one(0.05)].halted)
        self.assertEqual(careful.guards[one(0.05)].refused, 3)
        self.assertEqual(len(careful.done[one(0)]), 6)   # the account without delay earns, so it goes on
        self.assertIn("3 later gaps were left alone", " ".join(careful.summary()))

    def test_losses_in_a_row(self):
        self.assertEqual(len(self.losing_trader(6, max_in_a_row=2).done[one(0.05)]), 2)

    def test_trips_at_the_same_time_and_the_stop_file(self):
        guard = Guard(max_open=1, stop_file=None)
        self.assertTrue(guard.allows(0))
        self.assertFalse(guard.allows(1))
        self.assertTrue(guard.allows(0))
        with tempfile.TemporaryDirectory() as folder:
            guard = Guard(stop_file=os.path.join(folder, "STOP"))
            self.assertTrue(guard.allows(0))
            open(guard.stop_file, "w").close()
            self.assertFalse(guard.allows(0))
            os.remove(guard.stop_file)
            self.assertFalse(guard.allows(0))   # it stays stopped

    def test_the_measured_delay_gets_its_own_account(self):
        rows = self.losing_trader(1).results()
        expected = [(0, False), (0.01, False), (0.05, False), (0.2, False), (0.03, True)]
        self.assertEqual([(row["delay"], row["here"]) for row in rows], expected * 2)
        self.assertEqual([row["at_once"] for row in rows], [False] * 5 + [True] * 5)

    def test_lost_connection(self):
        trader = PaperTrader(0)
        trader.look(0, [(-math.log(1.01), PATH)], market())
        trader.forget()
        trader.settle(99, market())
        self.assertEqual([len(trips) for trips in trader.done.values()], [1, 0, 0, 0] * 2)

    def test_reading_the_rules(self):
        answer = {"symbols": [{"baseAsset": "ETH", "quoteAsset": "USDT", "filters": [
            {"filterType": "PRICE_FILTER", "tickSize": "0.01"},
            {"filterType": "LOT_SIZE", "minQty": "0.00010000", "stepSize": "0.00010000"},
            {"filterType": "NOTIONAL", "minNotional": "5.00000000"}]}]}
        expected = {("ETH", "USDT"): {"step": 0.0001, "min_size": 0.0001, "min_value": 5}}
        self.assertEqual(parse_rules(answer["symbols"]), expected)

        class Answer:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

            def read(self):
                return json.dumps(answer)
        with patch("urllib.request.urlopen", return_value=Answer()) as opened:
            self.assertEqual(fetch_rules([{"base": "ETH", "quote": "USDT"}]), expected)
        self.assertTrue(opened.call_args[0][0].endswith("symbols=%5B%22ETHUSDT%22%5D"))
