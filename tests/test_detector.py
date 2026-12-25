import io
import itertools
import json
import random
import unittest
from unittest.mock import patch

from arbitrage.detector import reprice
from arbitrage.engine import break_even_fee, find_arbitrage
from arbitrage.graph import build_edges
from arbitrage.rates import (COIN_FEE, RUPEE_FEE, book_cache, fetch_india, fetch_rupee, india_pairs, load_file,
                             parse_binance, parse_forex, parse_india)


def q(base, quote, bid, ask):
    return {"base": base, "quote": quote, "bid": bid, "ask": ask}


def best_by_brute_force(edges):
    """Try every simple loop and return the best final amount."""
    rates = {(edge.source, edge.target): edge.rate for edge in edges}
    nodes = sorted({edge.source for edge in edges})
    best = 0
    for size in range(2, len(nodes) + 1):
        for path in itertools.permutations(nodes, size):
            amount = 1
            for i in range(size):
                amount *= rates.get((path[i], path[(i + 1) % size]), 0)
            best = max(best, amount)
    return best


class DetectorTests(unittest.TestCase):
    def test_planted_loop(self):
        loops = find_arbitrage(build_edges(load_file("sample")))
        self.assertEqual(loops[0]["path"], ["EUR", "GBP", "USD", "EUR"])
        expected = (0.8699 * 1.2799 / 1.1001 - 1) * 100
        self.assertAlmostEqual(loops[0]["profit_percent"], expected)

    def test_fees_remove_the_loop(self):
        self.assertEqual(find_arbitrage(build_edges(load_file("sample"), 0.005)), [])

    def test_real_prices_only_profit_before_fees(self):
        quotes = load_file("snapshot")
        loops = find_arbitrage(build_edges(quotes))
        self.assertGreater(loops[0]["profit_percent"], 0)
        self.assertEqual(find_arbitrage(build_edges(quotes, 0.001)), [])

    def test_order_size_limit(self):
        # Start 1 A -> 2 B -> 4 C -> 8 A. Limits: 100 A, 20 B, 12 C.
        # In A they allow a start of 100, 10 and 3, so C -> A decides.
        quotes = [q("A", "B", 2, 2), q("B", "C", 2, 2), q("C", "A", 2, 2)]
        for quote, size in zip(quotes, (100, 20, 12)):
            quote["bid_size"] = size
            quote["ask_size"] = 1
        loop = find_arbitrage(build_edges(quotes))[0]
        start_value_in_a = {"A": 1, "B": 2, "C": 4}[loop["currency"]]
        self.assertAlmostEqual(loop["max_start"], 3 * start_value_in_a)
        self.assertAlmostEqual(loop["max_profit"], 21 * start_value_in_a)
        self.assertEqual(loop["limited_by"], "C -> A")

    def test_buy_side_size_is_converted(self):
        quote = q("ETH", "USDT", 1500, 1600)
        quote.update(bid_size=2, ask_size=3)
        sell, buy = build_edges([quote])
        self.assertEqual((sell.capacity, buy.capacity), (2, 4800))

    def test_one_unknown_size_means_no_limit_reported(self):
        quotes = [q("A", "B", 2, 2), q("B", "C", 2, 2), q("C", "A", 2, 2)]
        quotes[0]["bid_size"] = 5
        loop = find_arbitrage(build_edges(quotes))[0]
        self.assertIsNone(loop["max_start"])
        self.assertIsNone(loop["max_profit"])

    def test_max_start_really_fits_every_trade(self):
        for name in ("sample", "snapshot"):
            edges = build_edges(load_file(name))
            capacity = {(edge.source, edge.target): edge.capacity for edge in edges}
            loop = find_arbitrage(edges)[0]
            amount = loop["max_start"]
            closest = 0
            for step in loop["steps"]:
                used = amount / capacity[(step["from"], step["to"])]
                self.assertLessEqual(used, 1 + 1e-9)
                closest = max(closest, used)
                amount *= step["rate"]
            self.assertAlmostEqual(closest, 1)   # one trade is completely filled
            self.assertAlmostEqual(amount - loop["max_start"], loop["max_profit"])

    def test_mid_prices_would_report_fake_profit(self):
        spread = [q("A", "B", 0.99, 1.01), q("B", "C", 0.99, 1.01), q("A", "C", 0.985, 1.005)]
        mid = [q(s["base"], s["quote"], (s["bid"] + s["ask"]) / 2, (s["bid"] + s["ask"]) / 2)
               for s in spread]
        self.assertEqual(find_arbitrage(build_edges(spread)), [])
        self.assertEqual(len(find_arbitrage(build_edges(mid))), 1)

    def test_loop_in_disconnected_part(self):
        quotes = [q("X", "Y", 1, 1), q("A", "B", 2, 2), q("B", "C", 2, 2), q("C", "A", 2, 2)]
        self.assertEqual(set(find_arbitrage(build_edges(quotes))[0]["path"]), {"A", "B", "C"})

    def test_empty(self):
        self.assertEqual(find_arbitrage([]), [])

    def test_long_loop(self):
        names = "ABCDEFGH"
        edges = build_edges([q(names[i], names[(i + 1) % 8], 2, 2) for i in range(8)])
        self.assertAlmostEqual(find_arbitrage(edges)[0]["profit_percent"], 25500)   # 2 x 2 x ... 8 times

    def test_best_of_two_quotes_for_the_same_pair(self):
        quotes = [q("A", "B", 1.00, 1.01), q("A", "B", 1.03, 1.04)]
        loop = find_arbitrage(build_edges(quotes))[0]
        self.assertAlmostEqual(loop["profit_percent"], (1.03 / 1.01 - 1) * 100)

    def test_break_even_fee(self):
        for name in ("sample", "snapshot"):
            quotes = load_file(name)
            fee = break_even_fee(build_edges(quotes))
            self.assertGreater(fee, 0)
            self.assertNotEqual(find_arbitrage(build_edges(quotes, fee * 0.99)), [])
            self.assertEqual(find_arbitrage(build_edges(quotes, fee * 1.01)), [])
        self.assertEqual(break_even_fee(build_edges([q("A", "B", 1, 2)])), 0)

    def test_reprice(self):
        edges = build_edges([q("A", "B", 2, 2), q("B", "C", 2, 2), q("C", "A", 0.2, 0.2)])
        self.assertAlmostEqual(reprice(["A", "B", "C", "A"], edges), -20)
        self.assertIsNone(reprice(["A", "X", "A"], edges))

    def test_matches_brute_force(self):
        random.seed(7)
        seen = {True: 0, False: 0}
        for _ in range(500):
            names = "ABCDE"[:random.randint(2, 5)]
            value = {name: random.uniform(0.01, 100) for name in names}
            quotes = []
            for a, b in itertools.combinations(names, 2):
                if random.random() < 0.8:
                    mid = value[a] / value[b] * random.uniform(0.99, 1.01)
                    quotes.append(q(a, b, mid * 0.997, mid * 1.003))
            edges = build_edges(quotes)
            best = best_by_brute_force(edges)
            exists = best > 1
            loops = find_arbitrage(edges)
            self.assertEqual(len(loops) > 0, exists)
            seen[exists] += 1
            if exists:
                self.assertAlmostEqual(loops[0]["profit_percent"], (best - 1) * 100)
            for loop in loops:
                self.assertGreater(loop["profit_percent"], 0)
                self.assertEqual(loop["path"][0], loop["path"][-1])
                self.assertEqual(len(set(loop["path"])), len(loop["path"]) - 1)
        self.assertGreater(min(seen.values()), 50)   # both outcomes really tested


class InputTests(unittest.TestCase):
    def test_bad_quotes(self):
        bad = [q("A", "B", 0, 1), q("A", "B", 2, 1), q("A", "A", 1, 1),
               q("A", "B", float("nan"), 1), q("A", "B", "1", 1), q("", "B", 1, 1), "x",
               {**q("A", "B", 1, 1), "bid_size": 0}, {**q("A", "B", 1, 1), "ask_size": "5"}]
        for quote in bad:
            with self.subTest(quote=quote), self.assertRaises(ValueError):
                build_edges([quote])

    def test_an_exchange_with_a_higher_fee(self):
        quotes = [{**q("BTC", "INR", 100, 100), "least_fee": 0.005}, q("BTC", "USDT", 100, 100)]
        rates = [edge.rate for edge in build_edges(quotes, 0.001)]
        self.assertAlmostEqual(rates[0], 99.5)
        self.assertAlmostEqual(rates[2], 99.9)
        self.assertEqual(build_edges(quotes, 0)[0].rate, 100)   # "no fee" means none at all
        self.assertAlmostEqual(build_edges(quotes, 0.01)[0].rate, 99)
        with self.assertRaises(ValueError):
            build_edges([{**quotes[1], "least_fee": 1}], 0)

    def test_bad_fee(self):
        for fee in (-0.1, 1, float("nan")):
            with self.assertRaises(ValueError):
                build_edges([], fee)

    def test_parse_forex(self):
        # Two real rows of TrueFX, 25 December 2026. Each price comes in two parts.
        text = ("EUR/USD,1798183659761,1.06,841,1.07,069,1.07100,1.06700,1.06900\r\n"
                "USD/JPY,1798183804571,161.,758,162.,002\r\n\r\nnonsense\r\n")
        euro, yen = parse_forex(text)
        self.assertEqual(euro, {**q("EUR", "USD", 1.06841, 1.07069), "time": 1798183659.761,
                                "high": 1.071, "low": 1.067, "open": 1.069})
        self.assertEqual((yen["bid"], yen["ask"]), (161.758, 162.002))

    def test_parse_india(self):
        tickers = [{"market": name} for name in ("BTCINR", "ACEINR", "BTCUSDT")] + [{"last_price": 1}]
        self.assertEqual(parse_india(tickers), [("BTC", "INR"), ("BTC", "USDT")])

    def test_rupee_order_books(self):
        # The start of a real BTC/INR order book of CoinDCX, 25 December 2026.
        book = {"timestamp": 1798168960119, "asks": {"4840557.6": "0.004484", "4840557.5": "0.058931", "4840000": "0"},
                "bids": {"4812272.3": "0.006740", "4813259.9": "0.005520"}}

        def answer(request, timeout):
            if "BTC_INR" not in request.full_url:
                raise OSError("no such pair")
            return io.BytesIO(json.dumps(book).encode())

        self.addCleanup(book_cache.clear)
        with patch("arbitrage.rates.urllib.request.urlopen", side_effect=answer) as web:
            quotes = fetch_rupee()
            self.assertEqual(fetch_rupee(), quotes)
        self.assertEqual(web.call_count, 12)   # once per pair, then from memory
        self.assertEqual(quotes, [{**q("BTC", "INR", 4813259.9, 4840557.5), "bid_size": 0.00552,
                                   "ask_size": 0.058931, "least_fee": RUPEE_FEE}])

    def test_the_whole_indian_market(self):
        asked = []

        def answer(request, timeout):
            asked.append(request.full_url)
            if "ticker" in request.full_url:
                body = [{"market": "BTCINR"}, {"market": "BTCUSDT"}, {"market": "ETHBTC"}]
            else:
                body = {"bids": {"9": "2"}, "asks": {"10": "1"} if "ETH" not in request.full_url else {"8": "1"}}
            return io.BytesIO(json.dumps(body).encode())

        self.addCleanup(book_cache.clear)
        self.addCleanup(india_pairs.clear)
        with patch("arbitrage.rates.urllib.request.urlopen", side_effect=answer):
            quotes = fetch_india()
        self.assertEqual([(quote["quote"], quote["least_fee"]) for quote in quotes],
                         [("INR", RUPEE_FEE), ("USDT", COIN_FEE)])   # ETH/BTC made no sense, so it is left out
        self.assertTrue(any("pair=I-BTC_INR" in url for url in asked))
        self.assertTrue(any("pair=B-BTC_USDT" in url for url in asked))

    def test_parse_binance(self):
        tickers = [
            {"symbol": "ETHBTC", "bidPrice": "0.03184000", "askPrice": "0.03185000",
             "bidQty": "2.5", "askQty": "4"},
            {"symbol": "BTCEUR", "bidPrice": "0.00", "askPrice": "0.00",
             "bidQty": "0.00", "askQty": "0.00"},
            {"symbol": "UNKNOWN", "bidPrice": "1", "askPrice": "1"},
        ]
        expected = q("ETH", "BTC", 0.03184, 0.03185)
        expected.update(bid_size=2.5, ask_size=4)
        self.assertEqual(parse_binance(tickers), [expected])
