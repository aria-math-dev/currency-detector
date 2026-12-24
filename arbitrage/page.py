"""Draws the trading screen as one HTML page. No JavaScript: Python does the work.

saved_page()  a file with several ready-made views, for hosting without a server
live_page()   one view, made fresh for each request to the REST server
"""

import math
from html import escape

from arbitrage.detector import (all_profitable_loops, break_even_fee, describe_loop,
                                find_arbitrage, reprice)
from arbitrage.graph import build_edges
from arbitrage.rates import load_file

SOURCE_NAMES = {"sample": "Made-up prices", "snapshot": "Saved Binance prices",
                "binance": "Live Binance prices"}

STYLE = """
:root{color-scheme:dark;--bg:#0b0f12;--panel:#11171b;--line:#232d33;--ink:#dfe7ea;--soft:#93a2a9;--up:#2fbf71;--down:#f0565b}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 "Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums}
h1,h2{font-size:14px;font-weight:600;margin:0}a{color:inherit}
.up{color:var(--up)}.down{color:var(--down)}.soft{color:var(--soft)}
nav{display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center;padding:10px 14px;border-bottom:1px solid var(--line)}
nav h1{margin-right:auto}
.group{display:flex;flex-wrap:wrap;align-items:center;gap:4px}.group span{color:var(--soft);margin-right:4px}
.pick{display:inline-flex;align-items:center;min-height:36px;padding:0 10px;border:1px solid var(--line);border-radius:3px;cursor:pointer;text-decoration:none}
.pick.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
form{display:flex;gap:4px}input[type=text],button{font:inherit;font-size:16px;height:36px;border:1px solid var(--line);border-radius:3px;background:var(--panel);color:var(--ink);padding:0 10px}input[type=text]{width:96px}
:focus-visible{outline:2px solid var(--up);outline-offset:2px}
.view{display:grid;grid-template-columns:366px minmax(0,1fr)}
.feed{grid-column:1/-1;display:flex;gap:22px;overflow-x:auto;white-space:nowrap;padding:8px 14px;border-bottom:1px solid var(--line);background:var(--panel)}.feed>span{flex:none}
.markets{border-right:1px solid var(--line);height:0;min-height:100%;overflow-y:auto}
.markets h2{padding:10px 14px}
table{border-collapse:collapse;width:100%}th{font-weight:400;color:var(--soft);text-align:right}
th,td{padding:5px 6px;text-align:right;border-top:1px solid var(--line);white-space:nowrap}
th:first-child,td:first-child{text-align:left;padding-left:14px}th:last-child,td:last-child{padding-right:14px}
.day{display:block;width:52px;height:14px}
.charts{display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid var(--line)}
.chart{padding:10px 14px}.chart+.chart{border-left:1px solid var(--line)}
.bars{display:flex;gap:2px;height:84px;margin:8px 0 4px;position:relative}
.bars i{flex:1;position:relative}.bars b{position:absolute;left:0;right:0;min-height:1px}
.ends{display:flex;justify-content:space-between;gap:12px;color:var(--soft);font-size:13px}
.numbers{display:flex;flex-wrap:wrap;gap:6px 28px;padding:10px 14px;margin:0;border-bottom:1px solid var(--line);background:var(--panel)}
.numbers div{display:flex;gap:8px}.numbers dt{color:var(--soft)}.numbers dd{margin:0;font-weight:600}
.graph{display:block;width:100%;max-width:760px;margin:0 auto}
.graph text{text-anchor:middle;dominant-baseline:central;fill:var(--ink)}
.scroll{overflow-x:auto;border-top:1px solid var(--line)}.scroll h2{padding:10px 14px}
.note{padding:10px 14px;margin:0;color:var(--soft);max-width:80ch}
@media(max-width:900px){.view{grid-template-columns:minmax(0,1fr)}.markets{order:9;border:0;border-top:1px solid var(--line);height:auto}}
@media(max-width:560px){.charts{grid-template-columns:minmax(0,1fr)}.chart+.chart{border-left:0;border-top:1px solid var(--line)}.pick{min-height:44px}.graph .rate{font-size:23px}.graph .in{font-size:21px}}
"""


def number(value, digits=6):
    """Format with a fixed count of meaningful digits and no exponent."""
    if value == 0:
        return "0"
    decimals = max(0, digits - 1 - math.floor(math.log10(abs(value))))
    text = f"{value:,.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def percent(value, decimals=4):
    return f"{value:+.{decimals}f}%".replace("-", "\u2212")


def fee_name(fee):
    if fee == 0:
        return "No fee"
    return number(fee * 100, 3) + "%"


def colour(value):
    if value > 0:
        return "up"
    return "down"


def day_change(quote):
    """Percent change since the price 24 hours ago, or None if not known."""
    if "open" not in quote:
        return None
    return ((quote["bid"] + quote["ask"]) / 2 / quote["open"] - 1) * 100


# ---------- left side: market list

def draw_day(quote):
    """Thin line = 24 hour low to high. Thick part = open to now."""
    now = (quote["bid"] + quote["ask"]) / 2
    low, high = min(quote["low"], now), max(quote["high"], now)
    if high == low:
        return ""

    def x(price):
        return 1 + 50 * (price - low) / (high - low)

    left, right = sorted((x(quote["open"]), x(now)))
    fill = f"var(--{colour(now - quote['open'])})"
    return (f'<svg class="day" viewBox="0 0 52 14" aria-hidden="true">'
            f'<path d="M1 7H51" stroke="{fill}"/>'
            f'<rect x="{left:.1f}" y="2" width="{max(right - left, 1):.1f}" height="10" fill="{fill}"/></svg>')


def draw_markets(quotes):
    rows = ""
    for quote in quotes:
        name = escape(f"{quote['base']}/{quote['quote']}")
        price = number((quote["bid"] + quote["ask"]) / 2)
        change = day_change(quote)
        if change is None:
            spread = (quote["ask"] / quote["bid"] - 1) * 100
            rows += f"<tr><td>{name}<td>{price}<td>{number(spread, 3)}%"
        else:
            rows += (f'<tr><td>{name}<td>{price}<td>{draw_day(quote)}'
                     f'<td class="{colour(change)}">{percent(change, 2)}')
    if day_change(quotes[0]) is None:
        head = "<th>Pair<th>Price<th>Spread"
    else:
        head = "<th>Pair<th>Price<th>Day range<th>24 h"
    return (f'<aside class="markets" tabindex="0" aria-label="Markets"><h2>Markets</h2>'
            f"<table><tr>{head}{rows}</table></aside>")


def draw_feed(quotes):
    items = ""
    for quote in quotes[:14]:
        change = day_change(quote)
        style = "" if change is None else f' class="{colour(change)}"'
        items += (f'<span><span class="soft">{escape(quote["base"])}/{escape(quote["quote"])}</span> '
                  f'<span{style}>{number((quote["bid"] + quote["ask"]) / 2)}</span></span>')
    return f'<div class="feed" tabindex="0" aria-label="Rates">{items}</div>'


# ---------- bar charts

def draw_bars(values, names):
    """Green bars up from zero, red bars down from zero."""
    top = max(max(values), 0)
    bottom = min(min(values), 0)
    size = (top - bottom) or 1
    zero = 100 * top / size
    bars = ""
    for value, name in zip(values, names):
        height = 100 * abs(value) / size
        start = zero - height if value > 0 else zero
        bars += (f'<i title="{escape(name)}"><b style="top:{start:.1f}%;height:{height:.1f}%;'
                 f'background:var(--{colour(value)})"></b></i>')
    return f'<div class="bars" aria-hidden="true">{bars}</div>'


def draw_market_chart(quotes):
    names = [f"{quote['base']}/{quote['quote']}" for quote in quotes]
    if day_change(quotes[0]) is None:
        values = [-(quote["ask"] / quote["bid"] - 1) * 100 for quote in quotes]
        title = "Cost of the spread, by pair"
    else:
        known = [(day_change(quote), name) for quote, name in zip(quotes, names)
                 if day_change(quote) is not None]
        values = [value for value, name in known]
        names = [name for value, name in known]
        title = f"24 hour change, {len(values)} pairs"
    low, high = values.index(min(values)), values.index(max(values))
    labels = [f"{name} {percent(value, 3 if day_change(quotes[0]) is None else 2)}" for value, name in zip(values, names)]
    return (f'<section class="chart"><h2>{title}</h2>{draw_bars(values, labels)}'
            f'<div class="ends"><span>Lowest {escape(labels[low])}</span>'
            f"<span>Highest {escape(labels[high])}</span></div></section>")


def draw_fee_chart(loop_path, quotes, limit):
    if loop_path is None:
        return ('<section class="chart"><h2>Loop profit as the fee rises</h2>'
                '<p class="soft">No loop pays at these prices, even without a fee.</p></section>')
    fees = [limit * 2 * step / 24 for step in range(25)]
    values = [reprice(loop_path, build_edges(quotes, fee)) for fee in fees]
    labels = [f"Fee {number(fee * 100, 3)}%: {percent(value)}" for fee, value in zip(fees, values)]
    return (f'<section class="chart"><h2>Loop profit as the fee rises</h2>{draw_bars(values, labels)}'
            f'<div class="ends"><span>No fee {percent(values[0])}</span>'
            f"<span>{number(fees[-1] * 100, 3)}% fee {percent(values[-1])}</span></div></section>")


# ---------- the circle of currencies

def place_nodes(names, loop):
    """Put the loop first, going clockwise, with extra room for its labels."""
    others = [name for name in names if name not in loop]
    loop_gap = 360 / len(names)
    other_gap = loop_gap
    if len(names) > 7 and others:
        loop_gap = 50
        other_gap = (360 - loop_gap * (len(loop) - 1)) / (len(others) + 1)
    places = {}
    angle = -110
    for i, name in enumerate(loop + others):
        radians = math.radians(angle)
        places[name] = (380 + 285 * math.cos(radians), 330 + 285 * math.sin(radians))
        angle += loop_gap if i < len(loop) - 1 else other_gap
    return places


def draw_trade(start, end, label, tip, tone, bend):
    """One curved arrow with its rate written along it. bend > 0 curves outwards."""
    middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    # Direction at a right angle to the trade, pointing away from the centre.
    length = math.dist(start, end)
    out = ((end[1] - start[1]) / length, (start[0] - end[0]) / length)
    if out[0] * (middle[0] - 380) + out[1] * (middle[1] - 330) < 0:
        out = (-out[0], -out[1])
    control = (middle[0] + out[0] * bend, middle[1] + out[1] * bend)

    def trimmed(point, gap):
        reach = math.dist(point, control)
        return (point[0] + (control[0] - point[0]) * gap / reach,
                point[1] + (control[1] - point[1]) * gap / reach)

    a, b = trimmed(start, 34), trimmed(end, 40)
    peak = tuple(a[i] / 4 + control[i] / 2 + b[i] / 4 for i in (0, 1))
    turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    if turn > 90 or turn < -90:
        turn += 180
    side = 17 if bend > 0 else -17
    x, y = peak[0] + out[0] * side, peak[1] + out[1] * side
    line = (f'<path d="M{a[0]:.1f} {a[1]:.1f}Q{control[0]:.1f} {control[1]:.1f} {b[0]:.1f} {b[1]:.1f}" '
            f'fill="none" stroke="var(--{tone})" stroke-width="5" marker-end="url(#{tip})"/>')
    text = (f'<text class="rate" transform="translate({x:.1f} {y:.1f}) rotate({turn:.1f})" font-size="16" '
            f'font-weight="600" stroke="var(--bg)" stroke-width="5" paint-order="stroke">{label}</text>')
    return line, text


def draw_graph(quotes, path, fee, view_id):
    names = []
    for quote in quotes:
        for name in (quote["base"], quote["quote"]):
            if name not in names:
                names.append(name)
    loop = path[:-1] if path else []
    places = place_nodes(names, loop)
    profit = reprice(path, build_edges(quotes, fee)) if path else 0
    tone = colour(profit)
    tip = f"tip-{view_id}"

    lines = ""
    for quote in quotes:
        a, b = places[quote["base"]], places[quote["quote"]]
        lines += f"M{a[0]:.0f} {a[1]:.0f}L{b[0]:.0f} {b[1]:.0f}"
    out = (f'<svg class="graph" viewBox="0 0 760 660" role="img" aria-label="Currencies in a circle, '
           f'joined where they trade{", with the loop highlighted" if path else ""}">'
           f'<marker id="{tip}" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="4" markerHeight="4" '
           f'orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--{tone})"/></marker>'
           f'<path d="{lines}" stroke="#2b373e" fill="none"/>')

    rates = {(edge.source, edge.target): edge.rate for edge in build_edges(quotes, fee)}
    labels = ""
    for i in range(len(loop)):
        source, target = path[i], path[i + 1]
        label = f"{i + 1}.  {number(rates[(source, target)])}"
        # The last trade closes the loop, so it cuts back across the circle.
        bend = -40 if i == len(loop) - 1 and len(names) > 3 else 45
        line, text = draw_trade(places[source], places[target], label, tip, tone, bend)
        out += line
        labels += text
    for name in names:
        x, y = places[name]
        ring = f'stroke="var(--{tone})" stroke-width="4"' if name in loop else 'stroke="#53636b" stroke-width="1.5"'
        radius = 31 if name in loop else 25
        out += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="var(--panel)" {ring}/>'
                f'<text{" class=in" if name in loop else ""} x="{x:.1f}" y="{y:.1f}" font-size="{16 if name in loop else 13}" '
                f'font-weight="600">{escape(name)}</text>')
    return out + labels + "</svg>"


# ---------- one complete view

def draw_view(quotes, fee, view_id):
    edges = build_edges(quotes, fee)
    loops = find_arbitrage(edges)
    limit = break_even_fee(build_edges(quotes))

    # If nothing pays at this fee, show the best fee-free loop in red instead.
    path = None
    if loops:
        path = loops[0]["path"]
    elif limit > 0:
        cycles = [describe_loop(cycle) for cycle in all_profitable_loops(build_edges(quotes))]
        path = max((loop["path"] for loop in cycles), key=lambda path: reprice(path, edges))

    if loops:
        best = loops[0]
        numbers = [("Best loop", f'<span class="up">{percent(best["profit_percent"])}</span>')]
        if best["max_start"] is not None:
            money = escape(best["currency"])
            numbers += [("Most you can put in", f"{number(best['max_start'])} {money}"),
                        ("Profit on that", f"{number(best['max_profit'], 3)} {money}")]
    elif path:
        numbers = [("Closest loop", f'<span class="down">{percent(reprice(path, edges))}</span>')]
    else:
        numbers = [("Best loop", "none")]
    numbers += [("Fee per trade", fee_name(fee)),
                ("Break-even fee", number(limit * 100, 3) + "%")]
    figures = "".join(f"<div><dt>{name}<dd>{value}</div>" for name, value in numbers)

    if loops:
        rows = ""
        for loop in loops:
            put_in = profit = "not known"
            if loop["max_start"] is not None:
                put_in = f"{number(loop['max_start'])} {escape(loop['currency'])}"
                profit = f"{number(loop['max_profit'], 3)} {escape(loop['currency'])}"
            rows += (f"<tr><td>{escape(' → '.join(loop['path']))}"
                     f'<td class="up">{percent(loop["profit_percent"])}<td>{put_in}<td>{profit}')
        table = (f'<div class="scroll" tabindex="0" aria-label="Loops that pay"><h2>Loops that pay</h2><table>'
                 f"<tr><th>Trades<th>Profit<th>Most in<th>Profit on that{rows}</table></div>")
    elif path:
        table = (f'<p class="note">Nothing pays at this fee. The loop in red, '
                 f"{escape(' → '.join(path))}, comes closest among those that pay without a fee.</p>")
    else:
        table = '<p class="note">Nothing pays at these prices.</p>'

    return (draw_feed(quotes) + draw_markets(quotes) + "<main>"
            f'<div class="charts">{draw_market_chart(quotes)}{draw_fee_chart(path, quotes, limit)}</div>'
            f'<dl class="numbers">{figures}</dl>{draw_graph(quotes, path, fee, view_id)}{table}</main>')


def whole_page(extra_head, body):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Currency arbitrage detector</title>"
            f'<meta name="claude:search" content="Dark trading screen for a currency arbitrage detector. '
            f"Shows a rate feed, market list, bar charts and a circle of currencies with the profitable loop "
            f'in green. Pick a fee to see when the loop stops paying.">'
            f"{extra_head}<style>{STYLE}</style></head><body>{body}</body></html>\n")


def saved_page():
    """All views in one file. Radio buttons and CSS choose which one is visible."""
    choices = [("snapshot", (0, 0.00001, 0.001)), ("sample", (0, 0.001, 0.005))]
    radios = groups = views = rules = ""
    count = 0
    for source, fees in choices:
        quotes = load_file(source)
        groups += f'<div class="group"><span>{SOURCE_NAMES[source]}</span>'
        for fee in fees:
            checked = " checked" if count == 0 else ""
            radios += (f'<input type="radio" name="view" id="v{count}"{checked} '
                       f'aria-label="{SOURCE_NAMES[source]}, fee {fee_name(fee)}">')
            groups += f'<label class="pick" for="v{count}">{fee_name(fee)}</label>'
            views += f'<div class="view" id="view{count}">{draw_view(quotes, fee, count)}</div>'
            rules += (f"#v{count}:checked~#view{count}{{display:grid}}"
                      f"#v{count}:checked~nav [for=v{count}]{{background:var(--ink);color:var(--bg)}}"
                      f"#v{count}:focus-visible~nav [for=v{count}]{{outline:2px solid var(--up);outline-offset:2px}}")
            count += 1
        groups += "</div>"
    hidden = "body>input{position:absolute;opacity:0;pointer-events:none}.view{display:none}"
    return whole_page("", f"<style>{hidden}{rules}</style>{radios}"
                          f"<nav><h1>Currency arbitrage detector</h1>{groups}</nav>{views}")


def live_page(sources, source, quotes, fee):
    if not quotes:
        raise ValueError("no prices to show")
    links = '<div class="group">'
    for name in sources:
        on = " on" if name == source else ""
        links += f'<a class="pick{on}" href="/?source={name}&amp;fee={fee:g}">{SOURCE_NAMES[name]}</a>'
    links += (f'</div><form><input type="hidden" name="source" value="{source}">'
              f'<label class="group"><span>Fee, 0.001 = 0.1%</span>'
              f'<input type="text" inputmode="decimal" name="fee" value="{fee:g}"></label>'
              f"<button>Set</button></form>")
    # Live prices reload by themselves.
    refresh = '<meta http-equiv="refresh" content="5">' if source == "binance" else ""
    return whole_page(refresh, f"<nav><h1>Currency arbitrage detector</h1>{links}</nav>"
                               f'<div class="view">{draw_view(quotes, fee, 0)}</div>')


def error_page(error):
    return whole_page("", f'<p class="note">{escape(str(error))}</p>'
                          f'<p class="note"><a href="/">Back to the made-up prices</a></p>')
