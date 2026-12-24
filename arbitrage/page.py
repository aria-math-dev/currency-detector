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
:root{color-scheme:dark;--bg:#13171d;--panel:#1b2027;--raised:#262c35;--line:#2c333d;--ink:#e6eaee;--soft:#98a2ae;--up:#4ade80;--down:#f0605a}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.4 Roboto,"Segoe UI",Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums}
h1{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}h2{font-size:12px;font-weight:400;color:var(--soft);text-transform:uppercase;margin:0}
a{color:inherit;text-decoration:none}label,summary{cursor:pointer}.up{color:var(--up)}.down{color:var(--down)}
:focus-visible{outline:2px solid var(--up);outline-offset:-2px}
.view{display:grid;grid-template-columns:44px 262px minmax(0,1fr);grid-template-rows:auto 1fr;min-height:100vh}
details{position:relative}summary{list-style:none;display:flex;align-items:center;gap:10px}summary::-webkit-details-marker{display:none}
summary::after{content:"";width:7px;height:7px;border:solid var(--soft);border-width:0 1.5px 1.5px 0;transform:rotate(45deg) translateY(-2px);margin-left:auto}
.menu{grid-column:1/3;background:var(--panel);border:solid var(--line);border-width:0 1px 1px 0}.menu summary{height:46px;padding:0 14px}
.burger{width:16px;height:11px;border:solid var(--soft);border-width:1.5px 0;background:linear-gradient(var(--soft),var(--soft)) center/100% 1.5px no-repeat}
.drop{position:absolute;z-index:3;top:100%;right:0;min-width:220px;background:var(--raised);border:1px solid var(--line);padding:6px;display:grid}.menu .drop{left:0}
.pick{display:flex;align-items:center;min-height:40px;padding:0 10px;border-radius:3px}.pick:hover{background:var(--line)}.pick.on{color:var(--up)}
.drop form{display:flex;gap:6px;padding:6px}.drop input{font:inherit;font-size:16px;width:100px;height:40px;background:var(--bg);color:var(--ink);border:1px solid var(--line);padding:0 8px}
button{font:inherit;height:40px;padding:0 14px;background:var(--line);color:var(--ink);border:0;border-radius:3px;cursor:pointer}
.feed{display:flex;align-items:center;overflow-x:auto;white-space:nowrap;font-size:17px;height:46px;border-bottom:1px solid var(--line);background:var(--panel);scrollbar-width:none}
.feed>*{flex:none;padding:0 14px;border-right:1px solid var(--soft);line-height:1.1}
.rail{background:var(--panel);border-right:1px solid var(--line);display:flex;flex-direction:column;align-items:center;padding-top:44px}
.rail a{width:44px;height:44px;display:grid;place-items:center;color:var(--soft)}.rail a:first-child{color:var(--up);background:var(--raised)}.rail a:hover{color:var(--ink)}
.rail svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.6}
.side{border-right:1px solid var(--line);background:var(--panel)}.side>input{position:absolute;opacity:0;pointer-events:none}
.tabs{display:flex;height:44px;border-bottom:1px solid var(--line);text-transform:uppercase;color:var(--soft)}.tabs label{display:flex;align-items:center;padding:0 12px;border-bottom:2px solid transparent}
.tab{display:none}.side>input:nth-of-type(1):checked~.t1,.side>input:nth-of-type(2):checked~.t2,.side>input:nth-of-type(3):checked~.t3{display:block}
.side>input:nth-of-type(1):checked~.tabs :nth-child(1),.side>input:nth-of-type(2):checked~.tabs :nth-child(2),.side>input:nth-of-type(3):checked~.tabs :nth-child(3){color:var(--up);border-color:var(--up)}
.side>input:focus-visible~.tabs{outline:2px solid var(--up)}
.list{overflow-y:auto;max-height:640px;scrollbar-color:var(--line) transparent}.side h2{background:var(--raised);padding:9px 12px}.side p{padding:10px 12px;margin:0;color:var(--soft)}
table{border-collapse:collapse;width:100%}th{font-weight:400;font-size:12px;color:var(--soft);text-transform:uppercase}
.side td,.side th{padding:6px 6px;text-align:right;white-space:nowrap}.side td:first-child,.side th:first-child{text-align:left;padding-left:12px}.side tr+tr{border-top:1px solid #232932}
.side .way{white-space:normal}.mini{display:block;width:44px;height:16px;margin-left:auto}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:6px;padding:6px 6px 0}.chart{background:var(--panel);border:1px solid var(--line);padding:8px 10px}
.plot{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;height:66px;margin-top:6px}.bars{display:flex;gap:2px}.bars i{flex:1;position:relative}.bars b{position:absolute;left:0;right:0;min-height:1px}
.axis{display:flex;flex-direction:column;justify-content:space-between;text-align:right;font-size:12px;line-height:1;color:var(--soft)}
.status{display:flex;flex-wrap:wrap;align-items:center;gap:4px 0;margin:6px 6px 0;padding:6px 10px;background:var(--panel);border:1px solid var(--line);font-size:15px}
.status dl{display:flex;flex-wrap:wrap;margin:0;margin-right:auto}.status dl div{display:flex;gap:6px;padding-right:12px;margin-right:12px;border-right:1px solid var(--soft);line-height:1.2;margin-block:4px}.status dl div:last-child{border:0}
dt{color:var(--soft)}dt::after{content:":"}dd{margin:0;font-weight:700}
.fee summary,.hold{display:flex;align-items:center;height:34px;padding:0 12px;border-radius:4px;background:var(--raised);border:1px solid var(--line);font-size:14px;margin-left:6px}
.graph{margin:0 6px;border:1px solid var(--line);border-top:0;background:linear-gradient(#1d232b 1px,transparent 1px) 0 0/100% 90px,linear-gradient(90deg,#1d232b 1px,transparent 1px) 0 0/90px 100%}
.graph svg{display:block;width:100%;max-width:1060px;margin:auto}.graph text{text-anchor:middle;dominant-baseline:central;fill:var(--ink)}.graph .thin{fill:#aab3bd;font-size:12px;paint-order:stroke;stroke:var(--bg);stroke-width:4}
.glow{filter:drop-shadow(0 0 5px color-mix(in srgb,var(--tone) 65%,transparent))}
.note{color:var(--soft);margin:0;padding:8px 12px}
.loops{margin:6px;background:var(--panel);border:1px solid var(--line);overflow-x:auto}.loops td,.loops th{padding:8px 12px;text-align:right;white-space:nowrap;border-top:1px solid var(--line)}.loops td:first-child,.loops th:first-child{text-align:left}.loops h2{padding:9px 12px}
@media(max-width:820px){.view{grid-template-columns:minmax(0,1fr);grid-template-rows:none}.menu{grid-column:1;border-right:0}.rail{display:none}.side{order:9;border:0}.list{max-height:none}.fee .drop{right:auto;left:6px}.hold{margin-left:0}}
@media(max-width:560px){.charts{grid-template-columns:minmax(0,1fr)}.graph .thin{display:none}.graph .rate{font-size:25px}.graph .name{font-size:23px}.fee summary,.hold,.tabs{height:44px}}
"""

MAX_DRAWN = 9   # more currencies than this and the labels cover each other

ICONS = [("graph", "Graph", "M4 14V9M9 14V4M14 14V7M2 16.5h14"),
         ("charts", "Charts", "M2 13L7 8L10 11L16 4"),
         ("loops", "Loops", "M9 2L16 6L9 10L2 6ZM2 10L9 14L16 10"),
         ("side", "Markets", "M3 4h12M3 9h12M3 14h12")]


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
    return (f'<svg class="mini" viewBox="0 0 52 14" aria-hidden="true">'
            f'<path d="M1 7H51" stroke="{fill}"/>'
            f'<rect x="{left:.1f}" y="2" width="{max(right - left, 1):.1f}" height="10" fill="{fill}"/></svg>')


# ---------- side panel

def draw_line(prices):
    """Small line of recent prices, green if they rose and red if they fell."""
    low, high = min(prices), max(prices)
    size = (high - low) or 1
    points = " ".join(f"{1 + 42 * i / (len(prices) - 1):.1f},{14 - 12 * (price - low) / size:.1f}"
                      for i, price in enumerate(prices))
    return (f'<svg class="mini" viewBox="0 0 44 16" aria-hidden="true"><polyline points="{points}" '
            f'fill="none" stroke="var(--{colour(prices[-1] - prices[0])})" stroke-width="1.5"/></svg>')


def draw_pairs(quotes):
    rows = ""
    for quote in quotes:
        price = number((quote["bid"] + quote["ask"]) / 2)
        change = day_change(quote)
        tone = "" if change is None else f' class="{colour(change)}"'
        if len(quote.get("history", [])) > 2:
            picture = draw_line(quote["history"])
        elif change is not None:
            picture = draw_day(quote)
        else:
            picture = number((quote["ask"] / quote["bid"] - 1) * 100, 3) + "%"
        rows += (f"<tr><td>{escape(quote['base'])}&gt;{escape(quote['quote'])}"
                 f"<td{tone}>{price}<td>{picture}")
    return rows


def draw_side(quotes, path, loops, view_id):
    if len(quotes[0].get("history", [])) > 2:
        last = "Recent"
    elif day_change(quotes[0]) is not None:
        last = "Day"
    else:
        last = "Spread"
    head = f"<tr><th>Pair<th>Price<th>{last}"
    in_loop = [quote for quote in quotes if path and any(
        {quote["base"], quote["quote"]} == {path[i], path[i + 1]} for i in range(len(path) - 1))]
    watch = '<p>No loop to watch at these prices.</p>'
    if in_loop:
        watch = f"<table>{draw_pairs(in_loop)}</table>"
    profits = "".join(f'<tr><td class="way">{escape(" > ".join(loop["path"]))}'
                      f'<td class="up">{percent(loop["profit_percent"])}' for loop in loops)
    if not profits:
        profits = "<tr><td class=way>No loop pays at this fee.<td>"
    tabs = ""
    radios = ""
    for i, name in enumerate(("Markets", "P&amp;L", "Watchlist")):
        checked = " checked" if i == 0 else ""
        radios += f'<input type="radio" name="tab{view_id}" id="tab{view_id}-{i}" aria-label="{name}"{checked}>'
        tabs += f'<label for="tab{view_id}-{i}">{name}</label>'
    return (f'<aside class="side" id="side{view_id}">{radios}<div class="tabs">{tabs}</div>'
            f'<div class="tab t1"><div class="list" tabindex="0" aria-label="Markets">'
            f"<table>{head}{draw_pairs(quotes)}</table></div><h2>Watchlist: pairs in the loop</h2>{watch}</div>"
            f'<div class="tab t2"><table><tr><th>Loop<th>Profit{profits}</table></div>'
            f'<div class="tab t3"><h2>Pairs in the loop</h2>{watch}</div></aside>')


def draw_feed(quotes, title):
    items = f"<b>{title}</b>"
    for quote in quotes[:14]:
        change = day_change(quote)
        tone = "" if change is None else f' class="{colour(change)}"'
        items += (f'<span>{escape(quote["base"])}/{escape(quote["quote"])} '
                  f'<span{tone}>{number((quote["bid"] + quote["ask"]) / 2)}</span></span>')
    return f'<div class="feed" tabindex="0" aria-label="Rates">{items}</div>'


# ---------- bar charts

def draw_chart(title, values, names, digits):
    """Green bars up from zero, red bars down from zero."""
    top = max(max(values), 0)
    bottom = min(min(values), 0)
    size = (top - bottom) or 1
    zero = 100 * top / size
    bars = ""
    for value, name in zip(values, names):
        height = 100 * abs(value) / size
        start = zero - height if value > 0 else zero
        bars += (f'<i title="{escape(name)} {percent(value, digits)}"><b style="top:{start:.1f}%;'
                 f'height:{height:.1f}%;background:var(--{colour(value)})"></b></i>')
    axis = f"<span>{percent(top, digits)}</span><span>{percent(bottom, digits)}</span>"
    return (f'<section class="chart"><h2>{title}</h2><div class="plot"><div class="bars" '
            f'aria-hidden="true">{bars}</div><div class="axis">{axis}</div></div></section>')


def draw_market_chart(quotes):
    known = [quote for quote in quotes if day_change(quote) is not None]
    if known:
        return draw_chart(f"24 hour change, {len(known)} pairs", [day_change(quote) for quote in known],
                          [f"{quote['base']}/{quote['quote']}" for quote in known], 2)
    return draw_chart("Cost of the spread, by pair",
                      [-(quote["ask"] / quote["bid"] - 1) * 100 for quote in quotes],
                      [f"{quote['base']}/{quote['quote']}" for quote in quotes], 3)


def draw_fee_chart(path, quotes, limit):
    if path is None:
        return '<section class="chart"><h2>No loop pays, even without a fee</h2></section>'
    fees = [limit * 2 * step / 40 for step in range(41)]
    values = [reprice(path, build_edges(quotes, fee)) for fee in fees]
    return draw_chart(f"Loop profit, fee 0 to {number(fees[-1] * 100, 3)}%", values,
                      [f"Fee {number(fee * 100, 3)}%:" for fee in fees], 4)


# ---------- the circle of currencies

CENTRE = (450, 325)
RADIUS = (345, 265)


def choose_names(quotes, loop):
    """The loop first, then the currencies with the most pairs."""
    pairs = {}
    for quote in quotes:
        for name in (quote["base"], quote["quote"]):
            pairs[name] = pairs.get(name, 0) + 1
    others = sorted((name for name in pairs if name not in loop), key=lambda name: -pairs[name])
    return loop + others[:max(0, MAX_DRAWN - len(loop))], len(pairs)


def place_nodes(names):
    places = {}
    for i, name in enumerate(names):
        angle = math.radians(-130 + 360 * i / len(names))
        places[name] = (CENTRE[0] + RADIUS[0] * math.cos(angle), CENTRE[1] + RADIUS[1] * math.sin(angle))
    return places


def curve(start, end, bend, gap=34):
    """Path of a curved arrow. bend > 0 curves away from the centre.

    Also returns a function giving the point, and the text angle, part way along.
    """
    middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    length = math.dist(start, end)
    out = ((end[1] - start[1]) / length, (start[0] - end[0]) / length)
    if out[0] * (middle[0] - CENTRE[0]) + out[1] * (middle[1] - CENTRE[1]) < 0:
        out = (-out[0], -out[1])
    control = (middle[0] + out[0] * bend, middle[1] + out[1] * bend)

    def trimmed(point, cut):
        reach = math.dist(point, control)
        return tuple(point[i] + (control[i] - point[i]) * cut / reach for i in (0, 1))

    a, b = trimmed(start, gap), trimmed(end, gap + 5)

    def along(part, side=0):
        x, y = ((1 - part) ** 2 * a[i] + 2 * part * (1 - part) * control[i] + part ** 2 * b[i] for i in (0, 1))
        dx, dy = (2 * (1 - part) * (control[i] - a[i]) + 2 * part * (b[i] - control[i]) for i in (0, 1))
        turn = math.degrees(math.atan2(dy, dx))
        if turn > 90 or turn < -90:
            turn += 180
        return x + out[0] * side, y + out[1] * side, turn

    return f"M{a[0]:.1f} {a[1]:.1f}Q{control[0]:.1f} {control[1]:.1f} {b[0]:.1f} {b[1]:.1f}", along


def at(place):
    x, y, turn = place
    return f'transform="translate({x:.1f} {y:.1f}) rotate({turn:.1f})"'


def emptiest(along, taken):
    """The spot along the arrow that is farthest from everything already placed."""
    spots = [along(step / 100) for step in range(22, 80, 3)]
    return max(spots, key=lambda spot: min((math.dist(spot[:2], other) for other in taken), default=0))


def arrow_head(name, tone):
    return (f'<marker id="{name}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4.5" '
            f'markerHeight="4.5" orient="auto"><path d="M0 0L10 5L0 10z" fill="{tone}"/></marker>')


def draw_graph(quotes, path, fee, view_id):
    loop = path[:-1] if path else []
    names, total = choose_names(quotes, loop)
    places = place_nodes(names)
    edges = build_edges(quotes, fee)
    rates = {(edge.source, edge.target): edge.rate for edge in edges}
    tone = f"var(--{colour(reprice(path, edges))})" if path else "var(--soft)"
    grey, bright = f"grey{view_id}", f"bright{view_id}"
    trades = [(path[i], path[i + 1]) for i in range(len(loop))]

    strong = inner = boxes = ""
    taken = list(places.values())   # middles of all labels and nodes so far
    for i, (source, target) in enumerate(trades):
        # The last trade closes the loop, so it cuts back across the circle.
        closing = i == len(trades) - 1 and len(names) > 3
        shape, along = curve(places[source], places[target], -30 if closing else 40)
        strong += f'<path d="{shape}" marker-end="url(#{bright})"/>'
        spot = along(0.5, -18 if closing else 18)
        taken.append(spot[:2])
        boxes += (f'<text class="rate" {at(spot)} font-size="15">'
                  f"{escape(source)} {number(rates[(source, target)])}</text>")
        # The same pair traded the other way, drawn thin on the inside.
        shape, along = curve(places[target], places[source], -75 if closing else -12)
        inner += f'<path d="{shape}" marker-end="url(#{bright})"/>'
        text = number(rates[(target, source)], 5)
        width = 8 * len(text) + 14
        spot = along(0.5, -15)
        taken.append(spot[:2])
        boxes += (f'<g class="thin" {at(spot)}><rect x="{-width / 2:.0f}" y="-10" width="{width}" height="20" '
                  f'rx="3" fill="{tone}" fill-opacity=".22" stroke="none"/>'
                  f'<text font-size="13">{text}</text></g>')

    lines = labels = ""
    for quote in quotes:
        source, target = quote["base"], quote["quote"]
        if source not in places or target not in places:
            continue
        if (source, target) in trades or (target, source) in trades:
            continue
        shape, along = curve(places[source], places[target], -22, 30)
        lines += f'<path d="{shape}" marker-end="url(#{grey})"/>'
        spot = along(0.5)
        if math.dist(places[source], places[target]) > 260:   # short arrows have no room to choose
            spot = emptiest(along, taken)
        taken += [spot[:2]]
        labels += f'<text class="thin" {at(spot)}>{escape(source)} -&gt; {number(rates[(source, target)], 5)}</text>'

    nodes = rings = ""
    for name in names:
        x, y = places[name]
        if name in loop:
            rings += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="30" fill="var(--bg)" stroke="{tone}" stroke-width="3.5"/>'
        else:
            nodes += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="28" fill="#232930" stroke="#69737f" stroke-width="2"/>'
        labels_size = 17 if len(name) < 4 else 14
        boxes += f'<text class="name" x="{x:.1f}" y="{y:.1f}" font-size="{labels_size}">{escape(name)}</text>'

    note = ""
    if total > len(names):
        note = f'<p class="note">{len(names)} of {total} currencies drawn. All {total} are searched.</p>'
    return (f'<div class="graph" id="graph{view_id}" style="--tone:{tone}"><svg viewBox="0 0 900 650" role="img" '
            f'aria-label="Currencies in a circle with arrows for each trade and its rate">'
            f'{arrow_head(grey, "#7d8793")}{arrow_head(bright, tone)}'
            f'<g fill="none" stroke="#59636f" stroke-width="1.3">{lines}</g>{labels}{nodes}'
            f'<g class="glow" fill="none" stroke="{tone}"><g stroke-width="4.5">{strong}</g>'
            f'<g stroke-width="1.5">{inner}</g>{rings}</g>{boxes}</svg>{note}</div>')


# ---------- one complete view

def draw_view(quotes, fee, view_id, title, menu, fee_menu):
    edges = build_edges(quotes, fee)
    loops = find_arbitrage(edges)
    limit = break_even_fee(build_edges(quotes))

    # If nothing pays at this fee, show the closest fee-free loop in red instead.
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
            numbers += [("Profit", f"{number(best['max_profit'], 3)} {money}"),
                        ("Most you can put in", f"{number(best['max_start'])} {money}")]
    elif path:
        numbers = [("Closest loop", f'<span class="down">{percent(reprice(path, edges))}</span>')]
    else:
        numbers = [("Best loop", "none")]
    numbers.append(("Break-even fee", number(limit * 100, 3) + "%"))
    figures = "".join(f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in numbers)

    if loops:
        rows = ""
        for loop in loops:
            put_in = profit = "not known"
            if loop["max_start"] is not None:
                put_in = f"{number(loop['max_start'])} {escape(loop['currency'])}"
                profit = f"{number(loop['max_profit'], 3)} {escape(loop['currency'])}"
            rows += (f"<tr><td>{escape(' > '.join(loop['path']))}"
                     f'<td class="up">{percent(loop["profit_percent"])}<td>{put_in}<td>{profit}')
        table = f"<h2>Loops that pay</h2><table><tr><th>Trades<th>Profit<th>Most in<th>Profit on that{rows}</table>"
    elif path:
        table = (f'<p class="note">Nothing pays at this fee. The loop in red, {escape(" > ".join(path))}, '
                 f"comes closest among those that pay without a fee.</p>")
    else:
        table = '<p class="note">Nothing pays at these prices.</p>'

    rail = "".join(f'<a href="#{target}{view_id}" title="{name}" aria-label="{name}">'
                   f'<svg viewBox="0 0 18 18"><path d="{shape}"/></svg></a>' for target, name, shape in ICONS)
    return (f"{menu}{draw_feed(quotes, title)}"
            f'<nav class="rail" aria-label="Sections">{rail}</nav>{draw_side(quotes, path, loops, view_id)}<main>'
            f'<div class="charts" id="charts{view_id}">{draw_market_chart(quotes)}{draw_fee_chart(path, quotes, limit)}</div>'
            f'<div class="status"><dl>{figures}</dl>{fee_menu}</div>{draw_graph(quotes, path, fee, view_id)}'
            f'<div class="loops" id="loops{view_id}" tabindex="0" aria-label="Loops">{table}</div></main>')


def whole_page(extra_head, body):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Currency arbitrage detector</title>"
            f'<meta name="claude:search" content="Dark trading screen for a currency arbitrage detector. '
            f"Shows a rate feed, a market list, bar charts and a circle of currencies with the profitable loop "
            f'glowing green. Pick a fee to see when the loop stops paying.">'
            f"{extra_head}<style>{STYLE}</style></head><body><h1>Currency arbitrage detector</h1>{body}</body></html>\n")


def source_menu(title, choices):
    return (f'<details class="menu"><summary><span class="burger"></span>{title}</summary>'
            f'<div class="drop">{choices}</div></details>')


def fee_menu(fee, choices):
    return (f'<details class="fee"><summary>Fee: {fee_name(fee).replace("No fee", "none")}</summary>'
            f'<div class="drop">{choices}</div></details>')


def saved_page():
    """All views in one file. Radio buttons and CSS choose which one is visible."""
    plan = [("snapshot", (0, 0.00001, 0.001)), ("sample", (0, 0.001, 0.005))]
    views = [(source, fee) for source, fees in plan for fee in fees]
    radios = body = rules = ""
    for i, (source, fee) in enumerate(views):
        checked = " checked" if i == 0 else ""
        radios += (f'<input type="radio" name="view" id="v{i}"{checked} '
                   f'aria-label="{SOURCE_NAMES[source]}, {fee_name(fee)}">')
        rules += f"#v{i}:checked~#view{i}{{display:grid}}"
        sources = fees = ""
        for k, (other_source, other_fee) in enumerate(views):
            on = " on" if k == i else ""
            if other_source == source:
                fees += f'<label class="pick{on}" for="v{k}">{fee_name(other_fee)}</label>'
            if other_fee == 0:
                on = " on" if other_source == source else ""
                sources += f'<label class="pick{on}" for="v{k}">{SOURCE_NAMES[other_source]}</label>'
        title = {"snapshot": "SAVED RATE FEED", "sample": "MADE-UP RATE FEED"}[source]
        body += (f'<div class="view" id="view{i}">'
                 + draw_view(load_file(source), fee, i, title, source_menu(SOURCE_NAMES[source], sources),
                             fee_menu(fee, fees)) + "</div>")
    hidden = "body>input{position:absolute;opacity:0;pointer-events:none}.view{display:none}"
    return whole_page("", f"<style>{hidden}{rules}</style>{radios}{body}")


def live_page(sources, source, quotes, fee, paused=False):
    if not quotes:
        raise ValueError("no prices to show")
    links = "".join(f'<a class="pick{" on" if name == source else ""}" href="/?source={name}&amp;fee={fee:g}">'
                    f"{SOURCE_NAMES[name]}</a>" for name in sources)
    fees = "".join(f'<a class="pick{" on" if choice == fee else ""}" href="/?source={source}&amp;fee={choice:g}">'
                   f"{fee_name(choice)}</a>" for choice in (0, 0.0001, 0.0005, 0.001))
    fees += (f'<form><input type="hidden" name="source" value="{source}">'
             f'<input type="text" inputmode="decimal" name="fee" value="{fee:g}" '
             f'aria-label="Fee as a fraction, 0.001 is 0.1%"><button>Set</button></form>')
    extra = refresh = ""
    title = {"snapshot": "SAVED RATE FEED", "sample": "MADE-UP RATE FEED", "binance": "LIVE RATE FEED"}[source]
    if source == "binance":
        here = f"/?source=binance&amp;fee={fee:g}"
        if paused:
            extra = f'<a class="hold" href="{here}">Resume</a>'
        else:
            # Live prices reload by themselves. Pausing gives time to type a fee.
            extra = f'<a class="hold" href="{here}&amp;pause=1">Pause</a>'
            refresh = '<meta http-equiv="refresh" content="5">'
    return whole_page(refresh, '<div class="view">'
                      + draw_view(quotes, fee, 0, title, source_menu(SOURCE_NAMES[source], links),
                                  extra + fee_menu(fee, fees)) + "</div>")


def error_page(error):
    return whole_page("", f'<p class="note">{escape(str(error))}</p>'
                          f'<p class="note"><a href="/"><u>Back to the made-up prices</u></a></p>')
