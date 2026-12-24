import copy
import os
import unittest
from html.parser import HTMLParser

from arbitrage.page import (day_change, draw_view, error_page, live_page, number, place_nodes,
                            saved_page)
from arbitrage.rates import SOURCES, load_file

PAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "index.html")


class Ids(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "id":
                self.ids.append(value)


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
        self.assertIn("Loops that pay", draw_view(quotes, 0, 0))
        losing = draw_view(quotes, 0.001, 0)
        self.assertIn("Closest loop", losing)
        self.assertNotIn("Loops that pay", losing)
        self.assertIn('stroke="var(--down)" stroke-width="5"', losing)

    def test_no_loop_at_all(self):
        quotes = [{"base": "A", "quote": "B", "bid": 1, "ask": 1.1}]
        self.assertIn("Nothing pays at these prices", draw_view(quotes, 0, 0))

    def test_every_currency_gets_its_own_place(self):
        names = list("ABCDEFGHIJKLMNOPQ")
        places = place_nodes(names, ["C", "F", "A", "Q"])
        self.assertEqual(set(places), set(names))
        self.assertEqual(len({(round(x), round(y)) for x, y in places.values()}), 17)

    def test_pair_without_day_prices(self):
        quotes = copy.deepcopy(load_file("snapshot"))
        del quotes[3]["open"]
        self.assertIsNone(day_change(quotes[3]))
        self.assertIn("32 pairs", draw_view(quotes, 0, 0))

    def test_only_live_prices_reload(self):
        quotes = load_file("snapshot")
        self.assertIn("refresh", live_page(SOURCES, "binance", quotes, 0))
        self.assertNotIn("refresh", live_page(SOURCES, "snapshot", quotes, 0))

    def test_text_is_escaped(self):
        self.assertNotIn("<b>x", error_page("<b>x"))
