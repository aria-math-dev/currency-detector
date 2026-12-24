import copy
import os
import unittest
from html.parser import HTMLParser

from arbitrage import page as page_module
from arbitrage.detector import find_arbitrage
from arbitrage.graph import build_edges
from arbitrage.page import (choose_names, day_change, draw_view, error_page, live_page, number,
                            saved_page)
from arbitrage.rates import SOURCES, get_quotes, load_file

PAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "index.html")


class Ids(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "id":
                self.ids.append(value)


def view(quotes, fee):
    return draw_view("snapshot", quotes, fee, 0, "", "")


class PageTests(unittest.TestCase):
    def test_saved_file_is_up_to_date(self):
        with open(PAGE, encoding="utf-8") as file:
            self.assertEqual(file.read(), saved_page(), "run: python main.py page")

    def test_no_javascript_and_no_repeated_ids(self):
        page = saved_page()
        self.assertNotIn("<script", page)
        parser = Ids()
        parser.feed(page)
        self.assertEqual(len(parser.ids), len(set(parser.ids)))

    def test_number(self):
        for value, text in [(0, "0"), (48611.905, "48,611.9"), (0.0000220465, "0.0000220465"),
                            (150, "150"), (1234567, "1,234,567")]:
            self.assertEqual(number(value), text)

    def test_paying_loop_is_green_and_losing_loop_is_red(self):
        quotes = load_file("snapshot")
        self.assertIn("<h2>Loops that pay", view(quotes, 0))
        losing = view(quotes, 0.001)
        self.assertIn("Closest Loop", losing)
        self.assertNotIn("<h2>Loops that pay", losing)
        self.assertIn("--tone:var(--down)", losing)

    def test_no_loop_at_all(self):
        quotes = [{"base": "A", "quote": "B", "bid": 1, "ask": 1.1}]
        self.assertIn("Nothing pays at these prices", view(quotes, 0))

    def test_loop_takes_the_first_seats(self):
        seats, total = choose_names(load_file("snapshot"), ["EUR", "BTC", "LTC"])
        self.assertEqual((len(seats), len(set(seats)), total), (8, 8, 12))
        self.assertEqual(seats[:3], ["LTC", "EUR", "BTC"])

    def test_simulated_market(self):
        quotes = get_quotes("forex")
        self.assertEqual(quotes, get_quotes("forex"))   # the same every time
        loops = find_arbitrage(build_edges(quotes))
        self.assertEqual(loops[0]["path"], ["USD", "EUR", "GBP", "NZD", "USD"])
        self.assertEqual(find_arbitrage(build_edges(quotes, 0.001)), [])
        screen = live_page("forex", quotes, 0)
        self.assertIn("SIMULATED RATE FEED", screen)
        self.assertIn("volume trend", screen)

    def test_paper_equity_only_with_simulated_prices(self):
        for source in ("snapshot", "sample"):
            self.assertNotIn("Paper Equity", live_page(source, get_quotes(source), 0))

    def test_every_source_has_a_name(self):
        self.assertEqual(set(page_module.SOURCES), set(SOURCES))

    def test_pair_without_day_prices(self):
        quotes = copy.deepcopy(load_file("snapshot"))
        del quotes[3]["open"]
        self.assertIsNone(day_change(quotes[3]))
        self.assertIn("32 pairs", view(quotes, 0))

    def test_only_live_prices_reload(self):
        quotes = load_file("snapshot")
        self.assertIn("refresh", live_page("binance", quotes, 0))
        self.assertNotIn("refresh", live_page("binance", quotes, 0, paused=True))
        self.assertNotIn("refresh", live_page("snapshot", quotes, 0))

    def test_text_is_escaped(self):
        self.assertNotIn("<b>x", error_page("<b>x"))
