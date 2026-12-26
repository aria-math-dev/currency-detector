import copy
import os
import unittest
from html.parser import HTMLParser
from unittest.mock import patch

from arbitrage.engine import find_arbitrage
from arbitrage.graph import build_edges
from arbitrage.circle import choose_names, label_spots, nearest, seat_blocks, spread_labels
from arbitrage.formats import day_change, number, price, turns
from arbitrage.page import Answer, Past, draw_view, error_page, finished_page, get_moments, live_update, saved_page
from arbitrage.panels import draw_market_chart
from arbitrage.rates import load_file
from arbitrage.record import RECORDING, pack, unpack
from tests.made_up import MOMENTS, STEPS, make_forex, make_recording

PAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "index.html")


class Ids(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "id":
                self.ids.append(value)


def make_recording_quotes():
    return [dict(quote, time=1798183800) for quote in make_forex(0)]


def view(quotes, fee):
    return draw_view("all", [quotes], fee, 0, "", "")


@unittest.skipIf(not os.path.exists(RECORDING), "nothing has been recorded yet")
class SavedPageTests(unittest.TestCase):
    def test_saved_file_is_up_to_date(self):
        with open(PAGE, encoding="utf-8") as file:
            self.assertEqual(file.read(), saved_page(), "run: python main.py page")

    def test_the_recording_is_real_and_complete(self):
        moments = get_moments("recorded")
        self.assertEqual(len(moments), MOMENTS)
        self.assertGreater(len(moments[0]), 60)
        for quotes in moments:
            build_edges(quotes)   # raises if a price makes no sense


class PageTests(unittest.TestCase):
    def setUp(self):
        self.recording = make_recording()
        patcher = patch("arbitrage.page.load_recording", lambda: self.recording)
        patcher.start()
        self.addCleanup(patcher.stop)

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
        self.assertIn('class="trades" fill="none" stroke="var(--up)"', gain)
        self.assertIn('class="trades" fill="none" stroke="var(--down)"', loss)
        self.assertNotIn('class="trades" fill="none" stroke="var(--up)"', loss)
        self.assertIn("0 of 8 make money at the chosen fee, none after real fees", loss)
        self.assertIn("8 of 8" if "8 of 8" in gain else "3 of 8", gain)
        self.assertRegex(gain, r'<dt>Loss, real fees</dt><dd><span class="down">\u2212\d')   # a loss is never hidden

    def test_a_quiet_market_shows_its_loss(self):
        # Tick 14 is between two gaps: nothing pays, even without a fee.
        quotes = make_forex(14)
        self.assertEqual(find_arbitrage(build_edges(quotes)), [])
        screen = finished_page("all", [quotes], 0)
        self.assertIn('<dt>Loss, no fee</dt><dd><span class="down">', screen)
        self.assertIn('class="trades" fill="none" stroke="var(--down)"', screen)

    def test_the_map_shows_profit_and_loss_together(self):
        screen = view(load_file("snapshot"), 0)
        self.assertIn("Best loop now, no fee", screen)
        self.assertRegex(screen, r'<dt>Profit, no fee</dt><dd><span class="up">\+\d')
        self.assertRegex(screen, r'<dt>Loss, real fees</dt><dd><span class="down">\u2212\d')
        self.assertRegex(screen, r' &gt; [A-Z]+: <b class="down">loss \u2212')
        losing = [part.split("</g>")[0] for part in screen.split('class="trades real"')[1:]]
        self.assertEqual(len(losing), 3)
        self.assertIn('stroke="var(--down)"', losing[0])
        # Every red arrow is solid and has its rate, just like the green ones.
        self.assertNotIn("stroke-dasharray", "".join(losing))
        thick = sum(part.count("url(#big-down") for part in losing)      # along the circle, with a thin one back
        thin = sum(part.count("url(#head-down") for part in losing)
        self.assertGreaterEqual(thick, 2)
        self.assertEqual(screen.count('<text class="thin down"'), thin - thick)
        self.assertEqual(screen.count('class="box" fill="none" stroke="var(--down-box)"'), thick)

    def test_labels_keep_apart_where_lines_cross(self):
        # Most points are at one end, so a place counted in points would be far from where the letters are.
        line = [(x, 100) for x in range(0, 40)] + [(400, 100)]
        self.assertAlmostEqual(label_spots(line, 0.5)[3][1], 87)
        cross = [(200, y) for y in range(-100, 301, 10)]
        first, second = (label_spots(curve, part) for curve, part in
                         zip((line, cross), spread_labels([line, cross], [])))
        self.assertGreater(nearest(first, second), 30 ** 2)

    def test_losing_loops_stay_on_the_map(self):
        quotes, past = load_file("snapshot"), Past()
        first = live_update("all", 0, quotes, 0, past)
        kept = list(past.steady)
        self.assertEqual(len({frozenset(path) for path in kept}), 3)
        for quote in quotes[::2]:   # now other loops are the best ones
            quote["bid"], quote["ask"] = quote["bid"] * 1.02, quote["ask"] * 1.02
        second = live_update("all", 1, quotes, 0, past)
        self.assertEqual(past.steady, kept)
        for path in kept:
            name = " &gt; ".join(path) + ": <b class"
            self.assertIn(name, first)
            self.assertIn(name, second)

    def test_fee_chart_pays_up_to_the_break_even_fee(self):
        answer = Answer(load_file("snapshot"), 0.001)
        fees, gains = zip(*answer.by_fee)
        self.assertAlmostEqual(fees[10], answer.limit)
        self.assertTrue(all(gain > 0 for gain in gains[:10]))
        self.assertAlmostEqual(gains[10], 0, places=6)
        self.assertTrue(all(gain < 0 for gain in gains[11:]))

    def test_every_pair_moves_with_every_tick(self):
        quotes = load_file("snapshot")[:2]
        names = [f"{quote['base']}/{quote['quote']}" for quote in quotes]
        chart = draw_market_chart(quotes, [{names[0]: 100, names[1]: 100}, {names[0]: 101, names[1]: 99}], 2)
        still, moved = chart.split("<svg")[1:]
        self.assertNotIn("<path", still)
        self.assertIn("var(--bar-up)", moved)
        self.assertIn("var(--bar-down)", moved)
        self.assertIn("<span>+1.000%</span><span>\u22121.000%</span>", chart)

    def test_both_kinds_of_loops_follow_the_circle(self):
        steady = [{"path": list("ABCA")}, {"path": list("ABDA")}, {"path": list("AEFA")}]
        seats = seat_blocks(list("ABCDEFGHIJKL"), list("GAH"), steady)
        self.assertEqual(sorted(seats), list("ABCDEFGHIJKL"))
        self.assertEqual(seats[:2], ["G", "H"])
        self.assertIn("DABC", "".join(seats))   # D > A, A > B and B > C are neighbours

    def test_no_loop_at_all(self):
        quotes = [{"base": "A", "quote": "B", "bid": 1, "ask": 1.1}]
        self.assertIn("There are no loops in this market", view(quotes, 0))

    def test_loop_of_five_trades_is_shown(self):
        names = "ABCDE"
        quotes = [{"base": names[i], "quote": names[(i + 1) % 5], "bid": 1.01, "ask": 1.02} for i in range(5)]
        screen = view(quotes, 0)
        self.assertIn(f"{(1.01 ** 5 - 1) * 100:+.4f}%", screen)
        self.assertIn("at least one loop pays", screen)
        self.assertIn("0 of 2 make money at the chosen fee", view(quotes, 0.02))
        self.assertIn("no loop of any length pays", view(load_file("snapshot"), 0.001))

    def test_every_currency_gets_a_seat_and_the_loop_sits_together(self):
        seats = choose_names(load_file("snapshot"), ["EUR", "BTC", "LTC"])
        self.assertEqual((len(seats), len(set(seats))), (12, 12))
        self.assertEqual(seats[:3], ["LTC", "EUR", "BTC"])
        screen = view(load_file("snapshot"), 0)
        for name in seats:
            self.assertIn(f">{name}</text>", screen)

    def test_profit_is_shown_in_dollars(self):
        quotes = load_file("snapshot")
        best = find_arbitrage(build_edges(quotes))[0]
        self.assertIn("USDT", best["path"])
        self.assertRegex(view(quotes, 0), r'<dt>Profit, no fee</dt><dd><span class="up">\+\d+\.\d+%</span> \(<span class="up">\+\$0\.\d+')

    def test_recording_survives_packing(self):
        ticks = [make_forex(0)] * STEPS + [make_forex(moment) for moment in range(MOMENTS)]
        ticks[3] = ticks[3][1:]   # a pair that is missing at one tick is left out
        moments = unpack(pack(ticks))
        self.assertEqual((len(moments), len(moments[0])), (MOMENTS, len(make_forex(0)) - 1))
        for moment in (0, 17, MOMENTS - 1):
            for ours, original in zip(moments[moment], make_forex(moment)[1:]):
                for key in ("base", "quote", "bid", "ask", "bid_size", "ask_size"):
                    self.assertEqual(ours[key], original[key])
        self.assertEqual(len(moments[0][0]["line"]), STEPS + MOMENTS)

    def test_a_pair_without_history_is_kept(self):
        quotes = make_forex(0)
        rupee = {"base": "BTC", "quote": "INR", "bid": 4_800_000, "ask": 4_810_000, "bid_size": 0.1, "ask_size": 0.2,
                 "least_fee": 0.0059}
        first = unpack(pack([quotes + [rupee]] * (STEPS + MOMENTS)))[0]
        self.assertEqual({key: first[-1][key] for key in rupee}, rupee)
        self.assertNotIn("history", first[-1])
        self.assertIn("history", first[0])
        self.assertIn(">INR</text>", view(quotes + [rupee], 0))

    def test_rupee_loops_are_always_listed(self):
        def pair(base, quote, price):
            return {"base": base, "quote": quote, "bid": price, "ask": price}
        quotes = [pair("BTC", "USDT", 50_000), {**pair("USDT", "INR", 90), "least_fee": 0.0059},
                  {**pair("BTC", "INR", 4_520_000), "least_fee": 0.0059}]
        for fee, tone in ((0, "up"), (0.0001, "down")):
            screen = view(quotes, fee)
            self.assertIn("Best loops of 3 trades through the rupee", screen)
            self.assertIn(f'<td class="{tone}">', screen.split("through the rupee<tr>")[1][:120])
        self.assertNotIn("through the rupee", view(load_file("snapshot"), 0))

    def test_break_even_leaves_out_an_exchange_that_costs_more(self):
        quotes = [{"base": a, "quote": b, "bid": 1.01, "ask": 1.02} for a, b in ("AB", "BC", "CA")]
        self.assertIn("<dt>Highest fee it survives</dt><dd>0.99%", view(quotes, 0.001))
        quotes[0]["least_fee"] = 0.05
        for fee in (0, 0.001):   # the same answer whatever fee was chosen
            self.assertIn("<dt>Highest fee it survives</dt><dd>0%", view(quotes, fee))

    def test_the_recorded_page_says_when_and_how_trading_went(self):
        screen = finished_page("recorded", get_moments("recorded"), 0.0001)
        self.assertIn("RECORDED 25 DEC 2026, 07:30 UTC", screen)
        self.assertIn("\u22120.25 USDT", screen)
        self.assertIn("<td>10 ms, measured from the recording computer<td>", screen)
        self.assertIn("6 gaps of at least 1 cent each", screen)
        forex = finished_page("forex", [make_recording_quotes()], 0)
        self.assertIn("LIVE FOREX RATES, LAST PRICE 25 DEC 2026, 07:30 UTC", forex)
        self.assertIn("<th>Most you can put in", forex)
        self.recording["markets"]["forex"]["newest"] = 1798183800 - 86400
        closed = finished_page("recorded-forex", get_moments("recorded-forex"), 0)
        self.assertIn("REAL FOREX RATES (CLOSED), LAST PRICE 24 DEC 2026, 07:30 UTC", closed)

    def test_pair_without_day_prices(self):
        quotes = copy.deepcopy(load_file("snapshot"))
        del quotes[3]["open"]
        self.assertIsNone(day_change(quotes[3]))
        screen = view(quotes, 0)
        self.assertIn("33 pairs", screen)
        self.assertEqual(screen.count(", 24 hours "), 32)

    def test_every_tick_is_on_the_page(self):
        moments = get_moments("recorded")
        screen = finished_page("recorded", moments, 0)
        self.assertEqual(screen.count('class="scene"'), MOMENTS)
        for moment in (0, 7, MOMENTS - 1):
            quote = moments[moment][0]
            self.assertIn(f'style="--i:{moment}">{price((quote["bid"] + quote["ask"]) / 2)}<', screen)

    def test_turns(self):
        self.assertEqual(turns(["same", "same"]), "same")
        self.assertEqual(turns(["a", "b"]).count("--i:"), 2)

    def test_live_updates_keep_the_seats_and_move_the_charts(self):
        quotes, past = load_file("snapshot"), Past()
        first = live_update("all", 0, quotes, 0, past)
        seats = past.seats
        self.assertNotIn("<style>", first)
        for quote in quotes:
            quote["last"] = quote["bid"]
            if (quote["base"], quote["quote"]) == ("BTC", "USDT"):   # a small move, so no loop pays
                quote["bid"], quote["ask"] = quote["bid"] * 1.0002, quote["ask"] * 1.0002
        second = live_update("all", 1, quotes, 0.001, past)
        self.assertIn(' rise"', second)
        self.assertEqual(seats, past.seats)
        self.assertEqual([len(past.track), past.pair], [2, "BTC/USDT"])
        (gain, _, before), (loss, real, now) = past.track
        self.assertGreater(gain, 0)
        self.assertEqual(loss, real)
        self.assertLess(loss, 0)
        self.assertAlmostEqual(now / before, 1.0002)
        chart = second.split("moved each time")[1].split("</section>")[0]
        self.assertEqual(chart.count("<i "), STEPS)
        self.assertIn("+0.020%", chart)

    def test_charts_of_a_recording_slide(self):
        screen = finished_page("recorded", get_moments("recorded"), 0)
        charts = screen.split('id="charts0"')[1].split('id="desk0"')[0]
        self.assertEqual(charts.count('class="strip"'), 3)
        self.assertEqual(charts.count("<i "), 3 * (STEPS + MOMENTS - 1))
        after = charts.split("Same loop after real fees")[1].split("</section>")[0]
        self.assertIn("var(--bar-down)", after)

    def test_text_is_escaped(self):
        self.assertNotIn("<b>x", error_page("<b>x"))
