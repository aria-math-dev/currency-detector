"""Draws the trading screen as one HTML page. No JavaScript: Python does the work.

saved_page()    a file with several ready-made views, for hosting without a server
live_page()     one view, made fresh for a request to the REST server
page_start()    the top of a page that never ends, followed by a live_update()
                every few seconds; each update hides the one before it

How it moves: the simulated market is worked out tick by tick in advance, and
CSS shows each tick in turn. See turns().
"""

import os
from html import escape

from arbitrage.circle import Shapes, draw_graph
from arbitrage.detector import describe_loop, find_negative_cycle
from arbitrage.engine import break_even_fee, rank_loops
from arbitrage.formats import fee_name, turns
from arbitrage.graph import build_edges
from arbitrage.panels import (draw_fee_chart, draw_feed, draw_loops, draw_market_chart, draw_proof,
                              draw_side, draw_study, draw_volume, pairs_in_loop, status_numbers)
from arbitrage.rates import get_quotes
from arbitrage.simulate import MOMENTS, make_forex
from arbitrage.study import load_study

# source: (menu text, title of the rate feed)
SOURCES = {"forex": ("Simulated forex", "SIMULATED RATE FEED"),
           "snapshot": ("Saved Binance prices", "SAVED RATE FEED"),
           "binance": ("Live Binance prices", "LIVE RATE FEED"),
           "sample": ("Small example", "EXAMPLE RATE FEED")}

TICK = 1.2                # seconds each tick of the simulated market is shown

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
                   for tone in ("up", "down")) + "</svg>")


class Answer:
    """What the detector says about one tick."""

    def __init__(self, quotes, fee):
        without_fee = build_edges(quotes)
        self.edges = build_edges(quotes, fee)
        self.limit = break_even_fee(without_fee)
        # The best loops, paying or not, so a losing market shows its loss.
        self.ranked = rank_loops(self.edges)
        # Bellman-Ford has no length limit, so it also notices a loop of 5 or more trades.
        self.cycle = find_negative_cycle(self.edges)
        if self.cycle and not (self.ranked and self.ranked[0]["profit_percent"] > 0):
            loop = describe_loop(self.cycle)
            self.ranked.insert(0, loop)
            gain = 1 + loop["profit_percent"] / 100
            self.limit = max(self.limit, 1 - (1 - fee) * gain ** (-1 / len(self.cycle)))
        self.path = None
        if self.ranked:
            self.path = self.ranked[0]["path"]


def draw_view(source, moments, fee, view_id, menu, controls, seats=None):
    """One screen. moments is a list of ticks; with one tick, nothing changes."""
    quotes = moments[0]
    answers = [Answer(tick, fee) for tick in moments]
    shapes = Shapes(view_id)
    shapes.seats = seats
    graph = draw_graph(shapes, moments, answers, fee)

    fees = turns([draw_fee_chart(answer.path, tick, answer.limit) for tick, answer in zip(moments, answers)])
    traded = [quotes[place] for place in pairs_in_loop(quotes, answers[0].path) or range(len(quotes))
              if "history" in quotes[place]]
    if len(traded) >= 2:
        charts = draw_volume(traded[0], len(moments) > 1) + draw_volume(traded[1], len(moments) > 1)
    else:
        charts = draw_market_chart(quotes) + fees
        fees = ""
    status = turns([f"<dl>{status_numbers(source, answer)}</dl>"
                    for answer in answers])
    loops = turns([draw_loops(answer.ranked) for answer in answers])
    proof = turns([draw_proof(answer.path, answer.edges, answer.cycle) or "<section></section>" for answer in answers])
    study = "" if source in ("forex", "sample") else draw_study(load_study())
    shapes_used = shapes.draw()
    return (f"{shapes_used}{menu}{draw_feed(moments, SOURCES[source][1])}{draw_side(moments, answers, view_id)}<main>"
            f'<div class="charts" id="charts{view_id}">{charts}</div>'
            f'<div class="desk" id="desk{view_id}"><div class="status">{status}{controls}</div>{graph}</div>'
            f'<div id="fees{view_id}">{fees}</div>'
            f'<div class="loops" id="loops{view_id}" tabindex="0" aria-label="Loops">{loops}</div>'
            f"{proof}{study}</main>"), shapes.seats


def page_start(extra_head=""):
    """Everything up to the first view, with the switches that CSS reads."""
    tabs = "".join(f'<input type="radio" name="tab" id="tab{i}" aria-label="{name}"{" checked" if i == 0 else ""}>'
                   for i, name in enumerate(("Markets", "P&amp;L", "Watchlist")))
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Currency arbitrage detector</title>"
            f'<meta name="claude:search" content="Moving dark trading screen for a currency arbitrage detector. '
            f"Prices tick, volume bars scroll, and a circle of currencies lights up green when a profitable loop "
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
    """Every tick of the simulated market, or just the current prices of a real one."""
    if source == "forex":
        return [make_forex(moment) for moment in range(MOMENTS)]
    return [get_quotes(source)]


def saved_page():
    """All views in one file. Radio buttons and CSS choose which one is visible."""
    starts = {"forex": 0.0002, "snapshot": 0}   # the fee each market opens with
    plan = [("forex", (0, 0.0002, 0.001)), ("snapshot", (0, 0.00001, 0.001))]
    views = [(source, fee) for source, fees in plan for fee in fees]
    radios = body = rules = ""
    for i, (source, fee) in enumerate(views):
        checked = " checked" if (source, fee) == ("forex", starts["forex"]) else ""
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
        view, _ = draw_view(source, get_moments(source), fee, i, source_menu(source, sources),
                            HOLD + fee_menu(fee, fees))
        body += f'<div class="view" id="view{i}">{view}</div>'
    return f"{page_start()}<style>.view{{display:none}}{rules}</style>{radios}{body}{PAGE_END}"


def live_menus(source, fee, form):
    links = "".join(f'<a class="pick{" on" if name == source else ""}" href="/?source={name}&amp;fee={fee:g}">'
                    f"{SOURCES[name][0]}</a>" for name in SOURCES)
    fees = "".join(f'<a class="pick{" on" if choice == fee else ""}" href="/?source={source}&amp;fee={choice:g}">'
                   f"{fee_name(choice)}</a>" for choice in (0, 0.0002, 0.0005, 0.001))
    if form:
        fees += (f'<form><input type="hidden" name="source" value="{source}">'
                 f'<input type="text" inputmode="decimal" name="fee" value="{fee:g}" '
                 f'aria-label="Fee as a fraction, 0.001 is 0.1%"><button>Set</button></form>')
    return source_menu(source, links), fee_menu(fee, fees)


def live_page(source, moments, fee):
    """A complete page that ends: simulated, saved or paused prices."""
    if not moments[0]:
        raise ValueError("no prices to show")
    menu, fees = live_menus(source, fee, form=True)
    hold = HOLD
    if source == "binance":
        hold = f'<a class="hold" href="/?source=binance&amp;fee={fee:g}">Resume</a>'
    view, _ = draw_view(source, moments, fee, 0, menu, hold + fees)
    return f'{page_start()}<div class="view" id="view0">{view}</div>{PAGE_END}'


def live_update(count, quotes, fee, seats, speed=0):
    """The next screen of a page that is still loading. It hides the one before.

    Returns the HTML and who sits where, so the circle keeps its order.
    """
    # Menus would close at every update, so a live page offers plain links.
    choices = "".join(f'<a class="hold{" on" if choice == fee else ""}" href="/?source=binance&amp;fee={choice:g}">'
                      f"{fee_name(choice)}</a>" for choice in (0, 0.0002, 0.001))
    choices += f'<a class="hold" href="/?source=binance&amp;fee={fee:g}&amp;pause=1">Pause</a>'
    if speed:
        choices = f'<span class="speed">{speed:,.0f} prices/s</span>{choices}'
    menu = '<a class="menu" href="/"><span class="burger"></span>Live Binance prices</a>'
    view, seats = draw_view("binance", [quotes], fee, count, menu, choices, seats)
    hide = f"<style>#view{count - 1}{{display:none}}</style>" if count else ""
    return f'<div class="view flow" id="view{count}">{view}</div>{hide}', seats


def error_page(error):
    return (page_start() + f'<p class="note">{escape(str(error))}</p>'
                          f'<p class="note"><a href="/"><u>Back to the simulated prices</u></a></p>' + PAGE_END)
