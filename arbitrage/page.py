"""Draws the trading screen as one HTML page. No JavaScript: Python does the work.

saved_page()    a file with several ready-made views, for hosting without a server
live_page()     one view, made fresh for a request to the REST server
page_start()    the top of a page that never ends, followed by a live_update()
                every few seconds; each one takes the place of the last

How the saved page moves: it holds real prices recorded tick by tick (see
record.py), and CSS shows each tick in turn. See turns().
"""

import os
from collections import deque
from datetime import datetime, timezone
from html import escape

from arbitrage.circle import Shapes, draw_graph
from arbitrage.detector import find_negative_cycle, reprice
from arbitrage.engine import break_even_fee, loops_through, rank_loops
from arbitrage.formats import MOMENTS, STEPS, fee_name, middle_price, turns
from arbitrage.graph import build_edges
from arbitrage.panels import (draw_fee_chart, draw_feed, draw_key, draw_loops, draw_market_chart, draw_paper,
                              draw_proof, draw_side, draw_study, draw_tracks, status_numbers)
from arbitrage.rates import get_quotes
from arbitrage.record import load_recording, unpack
from arbitrage.study import load_study

# source: (menu text, title of the rate feed)
SOURCES = {"all": ("Live crypto and rupee", "LIVE BINANCE AND RUPEE RATES"),
           "forex": ("Live forex, bank rates", "LIVE FOREX RATES"),
           "india": ("Live CoinDCX, India", "LIVE COINDCX RATES"),
           "recorded": ("Recorded crypto and rupee", "BINANCE AND RUPEE"),
           "recorded-forex": ("Recorded forex, bank rates", "FOREX"),
           "recorded-india": ("Recorded CoinDCX, India", "COINDCX")}
RECORDED = {"recorded": "all", "recorded-forex": "forex", "recorded-india": "india"}
FEES = (0, 0.0001, 0.001)
# What a small account really pays per trade. The rupee's exchange charges more, see its least_fee.
# Forex has no fee here, because a bank earns from the difference between its bid and its ask.
REAL_FEES = {"all": 0.001, "forex": 0, "india": 0.001}

TICK = 1.2                # seconds each recorded tick is shown

with open(os.path.join(os.path.dirname(__file__), "screen.css"), encoding="utf-8") as file:
    STYLE = "\n" + file.read()
# The length of one tick and of the whole film are filled in here.
STYLE = (STYLE.replace("PLAY", f"{TICK * MOMENTS:g}").replace("TICK", f"{TICK:g}")
         .replace("PART", f"{100 / MOMENTS:g}").replace("FADE", f"{75 / MOMENTS:g}")
         .replace("MOMENTS", str(MOMENTS)))

# Shared fade under the small price lines.
FADES = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true">'
         + "".join(f'<linearGradient id="fade-{tone}" x2="0" y2="1"><stop stop-color="var(--{tone})" stop-opacity=".55"/>'
                   f'<stop offset="1" stop-color="var(--{tone})" stop-opacity=".05"/></linearGradient>'
                   for tone in ("up", "down", "still")) + "</svg>")


class Answer:
    """What the detector says about one tick."""

    def __init__(self, quotes, fee, real_fee=0.001):
        # An exchange that always charges more is left out here, unless fees are left out altogether.
        without_fee = build_edges([quote for quote in quotes if fee == 0 or not quote.get("least_fee")])
        self.edges = build_edges(quotes, fee)
        self.limit = break_even_fee(without_fee)
        # The best loops, paying or not, so a losing market shows its loss.
        self.ranked, self.finished = rank_loops(self.edges)
        self.currencies = len({edge.source for edge in self.edges})
        self.cycle = find_negative_cycle(self.edges)
        self.path = None
        if self.ranked:
            self.path = self.ranked[0]["path"]
        self.rupee = loops_through(self.edges, "INR")
        # Every loop also shows what would be left after real fees, which is usually a loss.
        real_edges = build_edges(quotes, real_fee)
        for loop in self.ranked + self.rupee:
            loop["real_percent"] = reprice(loop["path"], real_edges)
        # The best that is left if real fees are counted from the start. Often another, shorter loop.
        self.real = next(iter(rank_loops(real_edges, 1)[0]), None)
        self.real_edges = real_edges
        best = self.ranked[0] if self.ranked else None
        if best and self.real["path"] == best["path"] and self.real["profit_percent"] == best["profit_percent"]:
            self.real = None   # the same loop with the same result, as in forex: one is enough


def clock(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%d %b %Y, %H:%M UTC")


def feed_title(source, quotes):
    """The name of the feed, and how old its prices are where that is not obvious."""
    title = SOURCES[source][1]
    if source in RECORDED:
        recording = load_recording()
        seconds = datetime.fromisoformat(recording["recorded"]).timestamp()
        newest = recording["markets"][RECORDED[source]].get("newest", seconds)
        if seconds - newest > 600:
            return f"{title} (CLOSED), LAST PRICE {clock(newest).upper()}"
        return f"{title}, RECORDED {clock(seconds).upper()}"
    if source == "forex" and "time" in quotes[0]:   # banks close at weekends and on holidays
        return f"{title}, LAST PRICE {clock(max(quote['time'] for quote in quotes)).upper()}"
    return title


class Past:
    """What a screen remembers from one tick to the next."""

    def __init__(self):
        self.seats = None             # who sits where, so the circle keeps its order
        self.pair = None              # the pair in the price chart
        self.track = deque(maxlen=STEPS)   # (best gain, after real fees, price of the pair) per tick

    def watch(self, quotes):
        """The price of one well known pair, the same one all the time."""
        prices = {f"{quote['base']}/{quote['quote']}": middle_price(quote) for quote in quotes}
        if self.pair is None:
            self.pair = next((pair for pair in ("BTC/USDT", "EUR/USD") if pair in prices), next(iter(prices)))
        return prices.get(self.pair, self.track[-1][2] if self.track else 1.0)

    def add(self, quotes, gain, real):
        self.track.append((gain, real, self.watch(quotes)))


def real_fee_of(source):
    return REAL_FEES[RECORDED.get(source, source)]


def past_of(source, fee):
    """The ticks of a recording before the ones that the page plays. A live market starts with nothing."""
    past = Past()
    if source in RECORDED:
        for quotes in unpack(load_recording()["markets"][RECORDED[source]], everything=True)[:-MOMENTS]:
            best = rank_loops(build_edges(quotes, fee), 1)[0]
            if best:
                past.add(quotes, best[0]["profit_percent"],
                         reprice(best[0]["path"], build_edges(quotes, real_fee_of(source))))
    return past


def draw_view(source, moments, fee, view_id, menu, controls, past=None):
    """One screen. moments is a list of ticks; with one tick, nothing changes."""
    quotes = moments[0]
    past = past or Past()
    answers = [Answer(tick, fee, real_fee_of(source)) for tick in moments]
    shapes = Shapes(view_id)
    shapes.seats = past.seats
    graph = draw_graph(shapes, moments, answers)

    fees = turns([draw_fee_chart(answer.path, tick, answer.limit) for tick, answer in zip(moments, answers)])
    track = list(past.track)
    for tick, answer in zip(moments, answers):
        if answer.ranked:
            past.add(tick, answer.ranked[0]["profit_percent"], answer.ranked[0]["real_percent"])
            track.append(past.track[-1])
    charts = ""
    if track:
        film = len(moments) > 1
        charts = draw_tracks(track if film else track[-STEPS:], past.pair, fee, film)
    past.seats = shapes.seats
    status = turns([f"<dl>{status_numbers(answer, tick, fee)}</dl>" for tick, answer in zip(moments, answers)])
    key = turns([draw_key(answer, tick, fee) for tick, answer in zip(moments, answers)])
    loops = turns([draw_loops(answer, tick) for tick, answer in zip(moments, answers)])
    proof = turns([draw_proof(answer.path, answer.edges, answer.cycle, answer.ranked[0]["real_percent"])
                   if answer.ranked else "<section></section>" for answer in answers])
    study = draw_study(load_study()) if source == "all" else ""
    if source == "recorded":
        study = draw_paper(load_recording()["paper"])
    shapes_used = shapes.draw()
    return (f"{shapes_used}{menu}{draw_feed(moments, feed_title(source, quotes))}{draw_side(moments, answers, view_id)}<main>"
            f'<div class="charts" id="charts{view_id}">{charts}</div>'
            f'<div class="desk" id="desk{view_id}"><div class="status">{status}{controls}</div>{key}{graph}</div>'
            f'<div class="charts two" id="fees{view_id}">{fees}{draw_market_chart(quotes)}</div>'
            f'<div class="loops" id="loops{view_id}" tabindex="0" aria-label="Loops">{loops}</div>'
            f"{study}{proof}</main>")


def page_start(extra_head=""):
    """Everything up to the first view, with the switches that CSS reads."""
    tabs = "".join(f'<input type="radio" name="tab" id="tab{i}" aria-label="{name}"{" checked" if i == 0 else ""}>'
                   for i, name in enumerate(("Markets", "P&amp;L", "Watchlist")))
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Currency arbitrage detector</title>"
            f'<meta name="claude:search" content="Moving dark trading screen for a currency arbitrage detector. '
            f"Real prices tick, and a circle of all currencies lights up green when a profitable loop "
            f'opens. Pick a market and a fee, or pause it.">'
            f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&amp;display=swap">'
            f"{extra_head}<style>{STYLE}</style></head><body><h1>Currency arbitrage detector</h1>{FADES}{tabs}"
            f'<input type="checkbox" id="hold" aria-label="Pause">')


PAGE_END = "</body></html>\n"

HOLD = '<label class="hold" for="hold"><span class="stop">Pause</span><span class="go">Play</span></label>'


def source_menu(source, choices):
    return (f'<details class="menu"><summary><span class="burger"></span>{SOURCES[source][0]}</summary>'
            f'<div class="drop">{choices}</div></details>')


def fee_menu(fee, choices):
    return (f'<details class="fee"><summary>Fee: {fee_name(fee).replace("No fee", "none")}</summary>'
            f'<div class="drop">{choices}</div></details>')


def get_moments(source):
    """Every tick of a recording, or just the current prices of a live market."""
    if source in RECORDED:
        markets = load_recording()["markets"]
        if RECORDED[source] not in markets:
            raise ValueError(f"{SOURCES[source][0]} is not in the recording")
        return unpack(markets[RECORDED[source]])
    return [get_quotes(source)]


def saved_page():
    """All views in one file. Radio buttons and CSS choose which one is visible."""
    starts = dict.fromkeys(RECORDED, 0)   # the fee each market opens with
    markets = load_recording()["markets"]
    views = [("recorded", fee) for fee in FEES] + [(source, 0) for source in ("recorded-forex", "recorded-india")
                                                   if RECORDED[source] in markets]
    radios = body = rules = ""
    for i, (source, fee) in enumerate(views):
        checked = " checked" if (source, fee) == ("recorded", starts["recorded"]) else ""
        radios += (f'<input type="radio" name="view" id="v{i}"{checked} '
                   f'aria-label="{SOURCES[source][0]}, {fee_name(fee)}">')
        rules += f"#v{i}:checked~#view{i}{{display:grid}}"
        sources = fees = ""
        for k, (other_source, other_fee) in enumerate(views):
            if other_source == source:
                fees += f'<label class="pick{" on" if k == i else ""}" for="v{k}">{fee_name(other_fee)}</label>'
            if other_fee == starts[other_source]:
                on = " on" if other_source == source else ""
                sources += f'<label class="pick{on}" for="v{k}">{SOURCES[other_source][0]}</label>'
        view = draw_view(source, get_moments(source), fee, i, source_menu(source, sources),
                         HOLD + fee_menu(fee, fees), past_of(source, fee))
        body += f'<div class="view" id="view{i}">{view}</div>'
    return f"{page_start()}<style>.view{{display:none}}{rules}</style>{radios}{body}{PAGE_END}"


def source_links(source, fee):
    return "".join(f'<a class="pick{" on" if name == source else ""}" href="/?source={name}&amp;fee={fee:g}">'
                   f"{SOURCES[name][0]}</a>" for name in SOURCES)


def finished_page(source, moments, fee):
    """A complete page that ends: recorded or paused prices."""
    if not moments[0]:
        raise ValueError("no prices to show")
    fees = "".join(f'<a class="pick{" on" if choice == fee else ""}" href="/?source={source}&amp;fee={choice:g}">'
                   f"{fee_name(choice)}</a>" for choice in FEES)
    fees += (f'<form><input type="hidden" name="source" value="{source}">'
             f'<input type="text" inputmode="decimal" name="fee" value="{fee:g}" '
             f'aria-label="Fee as a fraction, 0.001 is 0.1%"><button>Set</button></form>')
    hold = HOLD
    if source not in RECORDED:
        hold = f'<a class="hold" href="/?source={source}&amp;fee={fee:g}">Resume</a>'
    view = draw_view(source, moments, fee, 0, source_menu(source, source_links(source, fee)),
                     hold + fee_menu(fee, fees), past_of(source, fee))
    return f'{page_start()}<div class="view" id="view0">{view}</div>{PAGE_END}'


def live_update(source, count, quotes, fee, past, speed=0):
    """The next screen of a page that is still loading. The server hides the one before.

    past is the Past of this screen. This tick is added to it.
    """
    # A menu would close at every update, so this one opens while the mouse is over it.
    choices = "".join(f'<a class="hold{" on" if choice == fee else ""}" href="/?source={source}&amp;fee={choice:g}">'
                      f"{fee_name(choice)}</a>" for choice in FEES)
    pause = f"/?source={source}&amp;fee={fee:g}&amp;pause=1"
    choices += f'<a class="hold" href="{pause}">Pause</a>'
    if speed:
        choices = f'<span class="speed">{speed:,.0f} prices/s</span>{choices}'
    menu = (f'<div class="menu live"><a class="head" href="{pause}"><span class="burger"></span>'
            f'{SOURCES[source][0]}</a><div class="drop">{source_links(source, fee)}</div></div>')
    view = draw_view(source, [quotes], fee, count, menu, choices, past)
    return f'<div class="view flow" id="view{count}">{view}</div>'


def error_page(error):
    return (page_start() + f'<p class="note">{escape(str(error))}</p>'
                          f'<p class="note"><a href="/?source=recorded"><u>See the recorded prices</u></a></p>'
            + PAGE_END)
