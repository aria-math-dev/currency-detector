import copy
import os
import unittest
from html.parser import HTMLParser

from arbitrage import page as page_module
from arbitrage.detector import find_arbitrage
from arbitrage.graph import build_edges
from arbitrage.circle import choose_names
from arbitrage.formats import day_change, number, price, turns
from arbitrage.page import draw_view, error_page, get_moments, live_page, live_update, saved_page
from arbitrage.rates import SOURCES, get_quotes, load_file
from arbitrage.simulate import MOMENTS, STEPS, make_forex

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
    return draw_view("snapshot", [quotes], fee, 0, "", "")[0]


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

    def test_gain_is_green_and_loss_is_red(self):
        quotes = load_file("snapshot")
        gain, loss = view(quotes, 0), view(quotes, 0.001)
        self.assertIn("--tone:var(--up)", gain)
        self.assertIn("--tone:var(--down)", loss)
        self.assertNotIn("--tone:var(--up)", loss)
        self.assertIn("every one loses money right now", loss)
        self.assertIn('<dt>Loss</dt><dd><span class="down">', loss)

    def test_a_quiet_market_shows_its_loss(self):
        # Tick 14 is between two gaps: nothing pays, even without a fee.
        quotes = make_forex(14)
        self.assertEqual(find_arbitrage(build_edges(quotes)), [])
        screen = live_page("forex", [quotes], 0)
        self.assertIn('<dt>Loop Loss</dt><dd><span class="down">$', screen)
        self.assertIn("--tone:var(--down)", screen)

    def test_no_loop_at_all(self):
        quotes = [{"base": "A", "quote": "B", "bid": 1, "ask": 1.1}]
        self.assertIn("There are no loops in this market", view(quotes, 0))

    def test_loop_of_five_trades_is_shown(self):
        # No loop of up to 4 trades pays here. Bellman-Ford finds the one of 5.
        names = "ABCDE"
        quotes = [{"base": names[i], "quote": names[(i + 1) % 5], "bid": 1.01, "ask": 1.02} for i in range(5)]
        screen = view(quotes, 0)
        self.assertIn(f"{(1.01 ** 5 - 1) * 100:+.4f}%", screen)
        self.assertIn("at least one loop pays", screen)
        self.assertIn("There are no loops", view(quotes, 0.02))
        self.assertIn("no loop of any length pays", view(load_file("snapshot"), 0.001))

    def test_loop_takes_the_first_seats(self):
        seats, total = choose_names(load_file("snapshot"), ["EUR", "BTC", "LTC"])
        self.assertEqual((len(seats), len(set(seats)), total), (9, 9, 12))
        self.assertEqual(seats[:3], ["LTC", "EUR", "BTC"])

    def test_simulated_market(self):
        quotes = get_quotes("forex")
        self.assertEqual(quotes, get_quotes("forex"))   # the same every time
        loops = find_arbitrage(build_edges(quotes))
        self.assertEqual(loops[0]["path"], ["USD", "EUR", "GBP", "NZD", "USD"])
        self.assertEqual(find_arbitrage(build_edges(quotes, 0.001)), [])
        screen = live_page("forex", [quotes], 0)
        self.assertIn("SIMULATED RATE FEED", screen)
        self.assertIn("volume trend", screen)

    def test_paper_equity_only_with_simulated_prices(self):
        for source in ("snapshot", "sample"):
            self.assertNotIn("Paper Equity", live_page(source, get_moments(source), 0))

    def test_every_source_has_a_name(self):
        self.assertEqual(set(page_module.SOURCES), set(SOURCES))

    def test_pair_without_day_prices(self):
        quotes = copy.deepcopy(load_file("snapshot"))
        del quotes[3]["open"]
        self.assertIsNone(day_change(quotes[3]))
        self.assertIn("32 pairs", view(quotes, 0))

    def test_simulated_market_moves(self):
        first, second = make_forex(0), make_forex(1)
        self.assertNotEqual(first[0]["bid"], second[0]["bid"])
        # The history slides by one tick: what was now becomes the one before.
        self.assertEqual(first[0]["history"]["close"][1:], second[0]["history"]["close"][:-1])
        self.assertEqual(len(make_forex(MOMENTS - 1)[0]["history"]["close"]), STEPS)

    def test_loops_open_and_close(self):
        paths = []
        for quotes in get_moments("forex"):
            loops = find_arbitrage(build_edges(quotes))
            path = loops[0]["path"] if loops else None
            if not paths or paths[-1] != path:
                paths.append(path)
        first = ["USD", "EUR", "GBP", "NZD", "USD"]
        self.assertEqual(paths, [first, None, ["USD", "INR", "JPY", "AUD", "USD"], None, first])

    def test_rupee_loop_is_worth_trading(self):
        loop = find_arbitrage(build_edges(make_forex(23)))[0]
        self.assertIn("INR", loop["path"])
        self.assertGreater(loop["max_start"], 100_000)

    def test_every_tick_is_on_the_page(self):
        screen = live_page("forex", get_moments("forex"), 0)
        self.assertEqual(screen.count('class="scene"'), MOMENTS)
        for moment in (0, 7, MOMENTS - 1):
            quote = make_forex(moment)[0]
            self.assertIn(f'style="--i:{moment}">{price((quote["bid"] + quote["ask"]) / 2)}<', screen)

    def test_turns(self):
        self.assertEqual(turns(["same", "same"]), "same")
        self.assertEqual(turns(["a", "b"]).count("--i:"), 2)

    def test_live_update_hides_the_one_before_and_keeps_the_seats(self):
        quotes = load_file("snapshot")
        first, seats = live_update(0, quotes, 0, None)
        self.assertNotIn("<style>", first)
        for quote in quotes:
            quote["last"] = quote["bid"] * 0.99
        second, again = live_update(1, quotes, 0.001, seats)
        self.assertIn("#view0{display:none}", second)
        self.assertIn(' rise"', second)
        self.assertEqual(seats, again)

    def test_text_is_escaped(self):
        self.assertNotIn("<b>x", error_page("<b>x"))
