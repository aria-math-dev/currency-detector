"""Draws the trading screen as one HTML page. No JavaScript: Python does the work.

saved_page()    a file with several ready-made views, for hosting without a server
live_page()     one view, made fresh for a request to the REST server
live_start()    the top of a page that never ends, followed by a live_update()
                every few seconds; each update hides the one before it

How it moves: the simulated market is worked out tick by tick in advance, and
CSS shows each tick in turn. See turns().
"""

import math
from html import escape

from arbitrage.detector import reprice
from arbitrage.engine import break_even_fee, rank_loops
from arbitrage.graph import build_edges
from arbitrage.rates import get_quotes
from arbitrage.simulate import MOMENTS, SERIES, STEPS, make_forex
from arbitrage.study import length_of, load_study

# source: (menu text, title of the rate feed)
SOURCES = {"forex": ("Simulated forex", "SIMULATED RATE FEED"),
           "snapshot": ("Saved Binance prices", "SAVED RATE FEED"),
           "binance": ("Live Binance prices", "LIVE RATE FEED"),
           "sample": ("Small example", "EXAMPLE RATE FEED")}

PAPER_EQUITY = 100_000   # pretend dollars, only used with simulated prices
TICK = 1.2                # seconds each tick of the simulated market is shown
MAX_DRAWN = 9            # more currencies than this and the labels cover each other

STYLE = """
:root{color-scheme:dark;--gap:#070b12;--panel:#1d2028;--head:#262a35;--line:#2d323d;--ink:#e8eaee;--soft:#9a9fab;--up:#5ee08a;--down:#e0605c;--bar-up:#55bd7c;--bar-down:#d9605d}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--gap);color:var(--ink);font:15px/1.3 Roboto,"Segoe UI",Arial,sans-serif;font-variant-numeric:tabular-nums}
h1{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}h2{font-size:13px;font-weight:400;color:var(--soft);text-transform:uppercase;margin:0}
a{color:inherit;text-decoration:none}label,summary{cursor:pointer}.up{color:var(--up)}.down{color:var(--down)}
:focus-visible{outline:2px solid var(--up);outline-offset:-2px}
.view{display:grid;grid-template-columns:326px minmax(0,1fr);gap:8px;padding:8px;align-items:start}
.panel,.menu,.feed,.side,.chart,.desk,.loops{background:var(--panel);border:1px solid var(--line);border-radius:4px}
details{position:relative}summary{list-style:none;display:flex;align-items:center;gap:12px}summary::-webkit-details-marker{display:none}
.menu{border-top-left-radius:16px}.menu,.feed{background:var(--head)}
.menu summary,a.menu{display:flex;align-items:center;gap:12px;height:50px;padding:0 16px;color:var(--soft)}.menu summary::after,a.menu::after{content:"";width:8px;height:8px;border:solid var(--soft);border-width:0 1.5px 1.5px 0;transform:rotate(45deg) translateY(-3px);margin-left:auto}
.burger{width:20px;height:15px;border:solid #c3c7d0;border-width:2px 0;background:linear-gradient(#c3c7d0,#c3c7d0) center/100% 2px no-repeat}
.drop{position:absolute;z-index:3;top:calc(100% + 4px);right:0;min-width:210px;background:var(--head);border:1px solid #3a404d;border-radius:4px;padding:6px;display:grid}.menu .drop{left:0}
.pick{display:flex;align-items:center;min-height:40px;padding:0 10px;border-radius:3px}.pick:hover{background:#333845}.pick.on{color:var(--up)}
.drop form{display:flex;gap:6px;padding:6px}.drop input{font:inherit;font-size:16px;width:100px;height:40px;background:var(--gap);color:var(--ink);border:1px solid #3a404d;border-radius:3px;padding:0 8px}
button{font:inherit;height:40px;padding:0 14px;background:#3a404d;color:var(--ink);border:0;border-radius:3px;cursor:pointer}
.feed{display:flex;align-items:center;height:52px;overflow-x:auto;white-space:nowrap;font-size:22px;padding:0 4px;scrollbar-width:none}
.feed>*{flex:none;padding:0 16px;line-height:1.25}.feed>*+*{border-left:1px solid #5a606d}.feed b{font-weight:500}
.side{position:sticky;top:8px;display:flex;flex-direction:column;height:calc(100vh - 76px);min-height:560px;overflow:hidden}
.tabs{display:flex;flex:none;height:46px;border-bottom:1px solid var(--line);text-transform:uppercase;font-size:16px;color:var(--soft)}
.tabs label{display:flex;align-items:center;padding:0 13px;border-bottom:3px solid transparent;margin-bottom:-1px}
.inner{flex:1;min-height:0;display:grid;grid-template-columns:46px minmax(0,1fr)}
.rail{border-right:1px solid var(--line)}.rail a{height:50px;display:grid;place-items:center;color:var(--soft);border-left:3px solid transparent}.rail a:first-child{color:var(--up);border-color:var(--up);background:var(--head)}.rail a:hover{color:var(--ink)}
.rail svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.5}
.tab{display:none;overflow-y:auto;scrollbar-width:thin;scrollbar-color:#3d4350 transparent}
#tab0:checked~.view .t1,#tab1:checked~.view .t2,#tab2:checked~.view .t3{display:block}
#tab0:checked~.view .tabs :nth-child(1),#tab1:checked~.view .tabs :nth-child(2),#tab2:checked~.view .tabs :nth-child(3){color:var(--up);border-color:var(--up)}
#tab0:focus-visible~.view .tabs,#tab1:focus-visible~.view .tabs,#tab2:focus-visible~.view .tabs,#hold:focus-visible~.view .hold{outline:2px solid var(--up);outline-offset:-2px}
body>input{position:fixed;top:0;opacity:0;pointer-events:none}
.turns{display:grid}span.turns{display:inline-grid}.turns>*{grid-area:1/1;visibility:hidden}
.turns>*,.scene{animation:turn PLAYs step-end infinite;animation-delay:calc(var(--i)*TICKs)}.scene{visibility:hidden}
@keyframes turn{0%{visibility:visible}PART%,100%{visibility:hidden}}
.rise{--hit:#5ee08a66}.fall{--hit:#e0605c66}span.rise,span.fall{border-radius:2px;animation:hit .9s ease-out}
.turns>.rise,.turns>.fall{animation:turn PLAYs step-end infinite,hits PLAYs linear infinite;animation-delay:calc(var(--i)*TICKs)}
@keyframes hit{from{background:var(--hit)}}@keyframes hits{0%{background:var(--hit)}FADE%,100%{background:transparent}}
.strip{animation:slide PLAYs linear infinite}@keyframes slide{to{transform:translateX(var(--go))}}
.bars{overflow:hidden}.bars .strip{display:flex;flex:none;gap:1.5px;width:var(--wide)}
.pulse{fill:none;stroke:#effff4;stroke-linecap:round;stroke-dasharray:7 200;animation:run 1.2s linear infinite}@keyframes run{from{stroke-dashoffset:7}to{stroke-dashoffset:-100}}
#hold:checked~.view *{animation-play-state:paused!important}.hold .go,#hold:checked~.view .hold .stop{display:none}#hold:checked~.view .hold .go{display:inline}
.flow .side{position:static;height:auto}
table{border-collapse:collapse;width:100%}th{font-weight:400;font-size:13px;color:var(--soft);text-transform:uppercase}
.side table{table-layout:fixed}.side td,.side th{height:36px;padding:0 6px;text-align:right;white-space:nowrap;border-bottom:1px solid var(--line)}.side tr>:first-child{text-align:left;padding-left:12px}.side tr>:last-child{width:66px;padding-right:10px}
.side td{font-size:16px}.side th,.side .group{background:var(--head);height:40px}.side .group{color:var(--soft);text-transform:uppercase;font-size:15px}.side .way{white-space:normal;font-size:14px;padding-block:8px}.side .loss tr>:last-child{width:86px}
.mini{display:block;width:48px;height:22px;margin-left:auto}
main{display:grid;gap:8px}.charts{display:grid;grid-template-columns:1fr 1fr;gap:8px}.chart{padding:9px 12px 10px}
.plot{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;height:62px;margin-top:6px}
.bars{display:flex;gap:1.5px;background:linear-gradient(var(--line) 1px,transparent 1px) 0 0/100% 33.3%}.bars i{flex:1;position:relative}.bars b{position:absolute;left:0;right:0;min-height:1px}
.axis{display:flex;flex-direction:column;justify-content:space-between;font-size:12px;line-height:1;color:var(--soft)}
.status{display:flex;align-items:center;gap:6px;padding:7px 12px;border-bottom:1px solid var(--line);font-size:17px}
.status>:first-child{flex:1}.status>:not(:first-child){flex:none}.status dl{display:flex;flex-wrap:wrap;margin:0}.status dl div{display:flex;gap:6px;line-height:1.2;margin-block:4px}.status dl div+div{border-left:1px solid #5a606d;padding-left:13px;margin-left:13px}
dt{color:#b9bdc7}dt::after{content:":"}dd{margin:0;font-weight:700}
.fee summary,.hold{display:flex;align-items:center;cursor:pointer;height:32px;padding:0 14px;border-radius:4px;background:#343a48;font-size:15px}.hold.on{color:var(--up)}.speed{color:var(--soft);font-size:14px;margin-right:4px}
.graph{background:linear-gradient(#262b35 1px,transparent 1px) 0 0/100% 98px,linear-gradient(90deg,#262b35 1px,transparent 1px) 60px 0/166px 100%}
.graph svg{display:block;width:100%;max-width:980px;margin:auto}.graph text{text-anchor:middle;fill:var(--ink)}
.graph .thin{fill:#c0c4cd;font-size:14.5px;paint-order:stroke;stroke:var(--panel);stroke-width:4px}.graph .rate{font-size:16.5px}.graph .name{font-size:19px}
.glow{filter:drop-shadow(0 0 6px color-mix(in srgb,var(--tone) 75%,transparent))}
.note{color:var(--soft);margin:0;padding:10px 14px}
.loops{overflow-x:auto}.loops td,.loops th{padding:9px 14px;text-align:right;white-space:nowrap;border-top:1px solid var(--line)}.loops tr>:first-child{text-align:left}.loops h2{padding:10px 14px}.pairs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:0 24px;align-items:start}.pairs td{white-space:normal}
@media(max-width:860px){.view{grid-template-columns:minmax(0,1fr)}.side{order:9;position:static;height:auto}.rail{display:none}.inner{display:block}.fee .drop{right:auto;left:0}.status{flex-wrap:wrap}.status>:first-child{flex:1 0 100%}.status dl{gap:0 20px}.status dl div+div{border:0;padding:0;margin-left:0}}
@media(prefers-reduced-motion:reduce){.pulse{display:none}.strip{animation-timing-function:steps(MOMENTS)}}
@media(max-width:560px){.charts{grid-template-columns:minmax(0,1fr)}.feed{font-size:18px}.graph .thin,.graph .box{display:none}.graph .rate{font-size:27px}.graph .name{font-size:23px}.fee summary,.hold{height:44px}}
"""

STYLE = (STYLE.replace("PLAY", f"{TICK * MOMENTS:g}").replace("TICK", f"{TICK:g}")
         .replace("PART", f"{100 / MOMENTS:g}").replace("FADE", f"{75 / MOMENTS:g}")
         .replace("MOMENTS", str(MOMENTS)))

# Shared fade under the small price lines.
FADES = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true">'
         + "".join(f'<linearGradient id="fade-{tone}" x2="0" y2="1"><stop stop-color="var(--{tone})" stop-opacity=".55"/>'
                   f'<stop offset="1" stop-color="var(--{tone})" stop-opacity=".05"/></linearGradient>'
                   for tone in ("up", "down")) + "</svg>")

ICONS = [("graph", "Graph", "M3 17v-4M7 17v-7M11 17V7M15 17V4M2 8L9 3M17 17H1"),
         ("charts", "Charts", "M2 14L7 9L10 12L17 4M12 4h5v5M1 18h18"),
         ("loops", "Best loops", "M10 2L18 6L10 10L2 6ZM2 10L10 14L18 10M2 14L10 18L18 14"),
         ("fees", "Profit against fee", "M4 16V9M8 16V4M12 16v-9M16 16v-5M1 18.5h18"),
         ("desk", "Fee setting", "M10 7a3 3 0 1 0 0 6a3 3 0 1 0 0-6M10 1.5v3M10 15.5v3M1.5 10h3M15.5 10h3M4 4l2 2M14 14l2 2M16 4l-2 2M6 14l-2 2")]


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


def price(value):
    """Five meaningful digits, zeros kept, so a changing price does not jump about."""
    return f"{value:,.{max(0, 4 - math.floor(math.log10(value)))}f}"


def middle_price(quote):
    return (quote["bid"] + quote["ask"]) / 2


def turns(pieces, tag="div"):
    """Show several versions of one piece of the page in turn, one per tick.

    They are stacked in the same place. CSS makes number i visible at tick i.
    """
    if all(piece == pieces[0] for piece in pieces):
        return pieces[0]
    parts = "".join(f'<{tag} style="--i:{i}">{piece}</{tag}>' for i, piece in enumerate(pieces))
    return f'<{tag} class="turns">{parts}</{tag}>'


def price_turns(moments, place):
    """The price of one pair at every tick. It flashes green or red when it moves."""
    pieces = ""
    for i, quotes in enumerate(moments):
        quote = quotes[place]
        now, last = middle_price(quote), quote.get("last")
        change = day_change(quote)
        tone = colour(change) if change is not None else ""
        if last is not None and price(now) != price(last):
            tone += " rise" if now > last else " fall"
        if len(moments) == 1:
            return f'<span class="{tone}">{price(now)}</span>'
        pieces += f'<span class="{tone}" style="--i:{i}">{price(now)}</span>'
    return f'<span class="turns">{pieces}</span>'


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
    return (f'<svg class="mini" viewBox="0 0 52 14" preserveAspectRatio="none" aria-hidden="true">'
            f'<path d="M1 7H51" stroke="{fill}"/>'
            f'<rect x="{left:.1f}" y="2" width="{max(right - left, 1):.1f}" height="10" fill="{fill}"/></svg>')


# ---------- side panel

def draw_line(prices, shown=None):
    """Filled line of recent prices, green if they rose and red if they fell.

    With shown, prices holds more than fits: the line slides left as time passes.
    """
    shown = shown or len(prices)
    low, high = min(prices), max(prices)
    size = (high - low) or 1
    step = 48 / (shown - 1)
    points = " ".join(f"{step * i:.1f},{19 - 16 * (value - low) / size:.1f}" for i, value in enumerate(prices))
    tone = colour(prices[-1] - prices[0])
    end = step * (len(prices) - 1)
    line = (f'<polygon points="0,22 {points} {end:.1f},22" fill="url(#fade-{tone})"/>'
            f'<polyline points="{points}" fill="none" stroke="var(--{tone})" stroke-width="1.4"/>')
    if len(prices) > shown:
        line = f'<g class="strip" style="--go:{-step * MOMENTS:.1f}px">{line}</g>'
    return f'<svg class="mini" viewBox="0 0 48 22" aria-hidden="true">{line}</svg>'


def draw_pairs(moments, places):
    """Table rows for the pairs at these places in the list of quotes."""
    rows = ""
    for place in places:
        quote = moments[0][place]
        if len(moments) > 1:
            picture = draw_line(SERIES[f"{quote['base']}/{quote['quote']}"]["close"], STEPS)
        elif "history" in quote:
            picture = draw_line(quote["history"]["close"])
        elif day_change(quote) is not None:
            picture = draw_day(quote)
        else:
            picture = number((quote["ask"] / quote["bid"] - 1) * 100, 2) + "%"
        rows += (f"<tr><td>{escape(quote['base'])}&gt;{escape(quote['quote'])}"
                 f"<td>{price_turns(moments, place)}<td>{picture}")
    return rows


def pairs_in_loop(quotes, path):
    """Places in the list of the pairs traded by the loop, in trade order."""
    found = []
    for i in range(len(path) - 1 if path else 0):
        for place, quote in enumerate(quotes):
            if {quote["base"], quote["quote"]} == {path[i], path[i + 1]} and place not in found:
                found.append(place)
    return found


def draw_side(moments, answers, view_id):
    quotes = moments[0]
    head = "<tr><th>Pair<th>Price<th>"
    if "history" not in quotes[0] and day_change(quotes[0]) is None:
        head += "Spread"
    everything = range(len(quotes))
    # The watchlist follows the first loop that shows up.
    path = next((answer.path for answer in answers if answer.path), None)
    watched = pairs_in_loop(quotes, path)
    markets = head + draw_pairs(moments, everything[:8])
    if watched:
        markets += f'<tr><td class="group" colspan="3">Watchlist{draw_pairs(moments, watched)}'
    if len(quotes) > 8:
        markets += f'<tr><td class="group" colspan="3">More pairs{draw_pairs(moments, everything[8:])}'
    profits = []
    for answer in answers:
        rows = "".join(f'<tr><td class="way">{escape(" > ".join(loop["path"]))}'
                       f'<td class="{colour(loop["profit_percent"])}">{percent(loop["profit_percent"], 3)}'
                       for loop in answer.ranked)
        rows = rows or '<tr><td class="way">No loops in this market<td>'
        profits.append(f'<table class="loss"><tr><th>Loop<th>Profit{rows}</table>')
    tabs = "".join(f'<label for="tab{i}">{name}</label>'
                   for i, name in enumerate(("Markets", "P&amp;L", "Watchlist")))
    rail = "".join(f'<a href="#{target}{view_id}" title="{name}" aria-label="{name}">'
                   f'<svg viewBox="0 0 20 20"><path d="{shape}"/></svg></a>' for target, name, shape in ICONS)
    return (f'<aside class="side"><div class="tabs">{tabs}</div><div class="inner">'
            f'<nav class="rail" aria-label="Sections">{rail}</nav>'
            f'<div class="tab t1" tabindex="0" aria-label="Markets"><table>{markets}</table></div>'
            f'<div class="tab t2">{turns(profits)}</div>'
            f'<div class="tab t3"><table>{head}{draw_pairs(moments, watched)}</table></div></div></aside>')


def draw_feed(moments, title):
    items = f"<b>{title}</b>"
    for place, quote in enumerate(moments[0][:14]):
        items += f'<span>{escape(quote["base"])}/{escape(quote["quote"])} {price_turns(moments, place)}</span>'
    return f'<div class="feed" tabindex="0" aria-label="Rates">{items}</div>'


# ---------- bar charts

def short(value):
    for size, letter in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if value >= size:
            return number(value / size, 3) + letter
    return number(value, 3)


def draw_volume(quote, moving):
    """Traded value over time. Green when the price rose in that step, red when it fell."""
    name = f"{quote['base']}/{quote['quote']}"
    history = SERIES[name] if moving else quote["history"]
    close, volume = history["close"], history["volume"]
    top = max(volume) or 1
    bars = ""
    for i, value in enumerate(volume):
        tone = "up" if i == 0 or close[i] >= close[i - 1] else "down"
        bars += f'<i><b style="bottom:0;height:{100 * value / top:.0f}%;background:var(--bar-{tone})"></b></i>'
    if moving:
        bars = (f'<div class="strip" style="--wide:{100 * len(volume) / STEPS:.2f}%;'
                f'--go:{-100 * MOMENTS / len(volume):.3f}%">{bars}</div>')
    return (f'<section class="chart"><h2>{escape(name)} volume trend</h2>'
            f'<div class="plot"><div class="bars" aria-hidden="true">{bars}</div>'
            f'<div class="axis"><span>{short(top)}</span><span>{short(top / 2)}</span><span>0</span></div>'
            f"</div></section>")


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
                 f'height:{height:.1f}%;background:var(--bar-{colour(value)})"></b></i>')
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
        return '<section class="chart"><h2>No loops in this market</h2></section>'
    span = limit * 2 or 0.0004   # with nothing to lose, show fees up to 0.04%
    fees = [span * step / 40 for step in range(41)]
    # Rounded, and + 0.0 turns -0.0 into 0.0, so the break-even bar never flips its sign.
    values = [round(reprice(path, build_edges(quotes, fee)), 9) + 0.0 for fee in fees]
    return draw_chart(f"Loop profit or loss, fee 0 to {number(fees[-1] * 100, 3)}%", values,
                      [f"Fee {number(fee * 100, 3)}%:" for fee in fees], 4)


# ---------- the circle of currencies

CENTRE = (480, 412)
RADIUS = 318
NODE = 36


def choose_names(quotes, loop):
    """The loop first, then the currencies with the most pairs."""
    pairs = {}
    for quote in quotes:
        for name in (quote["base"], quote["quote"]):
            pairs[name] = pairs.get(name, 0) + 1
    others = sorted((name for name in pairs if name not in loop), key=lambda name: -pairs[name])
    # The last loop currency sits just before the first, so its trade follows the circle.
    seats = loop[-1:] + loop[:-1] + others[:max(0, MAX_DRAWN - len(loop))]
    return seats, len(pairs)


def seat_angle(seat, count):
    return -90 + 360 * (seat - 1) / count


def on_circle(angle, radius):
    return (CENTRE[0] + radius * math.cos(math.radians(angle)),
            CENTRE[1] + radius * math.sin(math.radians(angle)))


def arc(start, end, radius):
    """Points along the circle from one angle to another."""
    return [on_circle(start + (end - start) * i / 24, radius) for i in range(25)]


def bow(start, end, pull):
    """Points along a curve pulled towards the centre, trimmed at both nodes."""
    middle = [(start[i] + end[i]) / 2 for i in (0, 1)]
    control = [middle[i] + (CENTRE[i] - middle[i]) * pull for i in (0, 1)]
    if math.dist(middle, CENTRE) < 40:   # straight across: bend it a little to one side
        control = [middle[0] + (end[1] - start[1]) * 0.12, middle[1] - (end[0] - start[0]) * 0.12]
    points = []
    for step in range(61):
        t = step / 60
        point = tuple((1 - t) ** 2 * start[i] + 2 * t * (1 - t) * control[i] + t ** 2 * end[i] for i in (0, 1))
        if math.dist(point, start) >= NODE + 3 and math.dist(point, end) >= NODE + 7:
            points.append(point)
    return points


def path_data(points):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)


class Shapes:
    """Every curve of one view, stored once and reused at each tick."""

    def __init__(self, view_id):
        self.view_id = view_id
        self.names = {}
        self.seats = None     # who sits where; kept so the circle does not jump

    def name(self, points):
        data = path_data(points)
        if data not in self.names:
            self.names[data] = f"way{self.view_id}-{len(self.names)}"
        return self.names[data]

    def draw(self):
        paths = "".join(f'<path id="{name}" d="{data}" pathLength="100"/>' for data, name in self.names.items())
        heads = "".join(arrow_head(f"{kind}-{tone}{self.view_id}", fill, size)
                        for tone, fill in (("up", "var(--up)"), ("down", "var(--down)"))
                        for kind, size in (("head", 6), ("big", 3.4)))
        return (f'<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>{paths}{heads}'
                f'{arrow_head(f"grey{self.view_id}", "#7d8390", 7)}</defs></svg>')


class Drawing:
    """Collects one tick of the graph and keeps track of where labels are."""

    def __init__(self, shapes, tone):
        self.shapes = shapes
        self.tone = tone
        self.grey = self.strong = self.thin = self.words = self.pulses = ""
        self.taken = []     # places no other label may cover
        self.waiting = []   # labels whose place is chosen at the end

    def line(self, points, extra):
        return f'<use href="#{self.shapes.name(points)}" {extra}/>'

    def write(self, points, text, style, part=0.5, lift=0):
        """Text that follows a curve, always readable from left to right."""
        if points[0][0] > points[-1][0]:
            points, part = points[::-1], 1 - part
        self.words += (f'<text class="{style}" dy="{lift}"><textPath href="#{self.shapes.name(points)}" '
                       f'startOffset="{100 * part:.0f}%">{text}</textPath></text>')


label_places = {}   # graph layout -> where its labels go


def label_spots(points, part):
    """Five points under a label that sits this far along the curve."""
    length = sum(math.dist(points[i], points[i + 1]) for i in range(len(points) - 1))
    half = min(0.3, 58 / length)   # a label is a little under 120 units long
    return [points[round(max(0, min(1, part + half * shift)) * (len(points) - 1))]
            for shift in (-1, -0.5, 0, 0.5, 1)]


def spread_labels(curves, fixed):
    """Slide the labels along their curves until each has as much room as it can get."""
    steps = [step / 100 for step in range(20, 82, 2)]
    # The points under each label, for every place it could take. Worked out once.
    options = [[label_spots(points, part) for part in steps] for points in curves]
    chosen = [len(steps) // 2] * len(curves)
    for _ in range(6):
        before = list(chosen)
        for i in range(len(curves)):
            others = list(fixed)
            for k in range(len(curves)):
                if k != i:
                    others += options[k][chosen[k]]

            def room(place):
                return min(((x - u) ** 2 + (y - v) ** 2 for x, y in options[i][place] for u, v in others),
                           default=0)

            chosen[i] = max(range(len(steps)), key=room)
        if chosen == before:
            break   # nothing moved, so more rounds change nothing
    return [steps[place] for place in chosen]


def trend_mark(quote):
    """Small arrow: is this pair up or down since the start of its day?"""
    change = day_change(quote)
    if change is None:
        return ""
    tone = colour(change)
    return f'<tspan fill="var(--{tone})"> {"↗" if tone == "up" else "↘"}</tspan>'


def arrow_head(name, tone, size):
    return (f'<marker id="{name}" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="{size}" '
            f'markerHeight="{size}" orient="auto"><path d="M0 .5L10 5L0 9.5z" fill="{tone}"/></marker>')


def draw_loop(art, trades, seats, rates, by_pair):
    count = len(seats)
    places = {name: on_circle(seat_angle(i, count), RADIUS) for i, name in enumerate(seats)}
    end = f"-{art.tone}{art.shapes.view_id}"
    for source, target in trades:
        quote = by_pair[frozenset((source, target))]
        label = f"{escape(source)} {price(rates[(source, target)])}{trend_mark(quote)}"
        a, b = seats.index(source), seats.index(target)
        if (b - a) % count not in (1, count - 1) or count < 4:
            # The trade that closes the loop cuts across the circle.
            points = bow(places[source], places[target], 0.35)
            art.strong += art.line(points, f'stroke-width="2.6" marker-end="url(#head{end})"')
            art.pulses += art.line(points, 'class="pulse" stroke-width="2.6"')
            art.waiting.append((points, label, -8))
            continue
        start = seat_angle(a, count)
        turn = 1 if (b - a) % count == 1 else -1   # clockwise or not
        stop = start + turn * 360 / count
        below = math.sin(math.radians((start + stop) / 2)) > 0
        outer = arc(start + 7.4 * turn, stop - 9.2 * turn, RADIUS + 10)
        art.strong += art.line(outer, f'stroke-width="6" marker-end="url(#big{end})"')
        art.pulses += art.line(outer, 'class="pulse" stroke-width="4"')
        art.write(arc(start, stop, RADIUS + 27), label, "rate", lift=12 if below else 0)

        # The same pair traded the other way: thin, inside, with a boxed label.
        art.thin += art.line(arc(stop - 7.8 * turn, start + 8.6 * turn, RADIUS - 9),
                             f'stroke-width="2" marker-end="url(#head{end})"')
        back = price(rates[(target, source)])
        half = min(16, (len(back) + 6) * 4.3 / (RADIUS - 34) * 57.3)
        middle = (start + stop) / 2
        art.words += art.line(arc(middle - half, middle + half, RADIUS - 33),
                              f'class="box" fill="none" stroke="var(--{art.tone})" stroke-opacity=".42" '
                              f'stroke-width="26"')
        art.write(arc(start, stop, RADIUS - 33), f"{escape(target)} {back}", "rate box", lift=6)
        art.taken.append(on_circle(middle, RADIUS - 33))


def draw_moment(shapes, quotes, path, fee):
    """The whole graph at one tick."""
    loop = path[:-1] if path else []
    seats = shapes.seats
    count = len(seats)
    places = {name: on_circle(seat_angle(i, count), RADIUS) for i, name in enumerate(seats)}
    edges = build_edges(quotes, fee)
    rates = {}
    for edge in edges:
        trade = (edge.source, edge.target)
        rates[trade] = max(edge.rate, rates.get(trade, 0))
    by_pair = {frozenset((quote["base"], quote["quote"])): quote for quote in quotes}
    tone = colour(reprice(path, edges)) if path else "up"
    trades = [(path[i], path[i + 1]) for i in range(len(loop))]

    art = Drawing(shapes, tone)
    art.taken = list(places.values())
    draw_loop(art, trades, seats, rates, by_pair)

    used = {frozenset(trade) for trade in trades}
    shown = [quote for quote in quotes if quote["base"] in places and quote["quote"] in places
             and frozenset((quote["base"], quote["quote"])) not in used]
    changes = [day_change(quote) or 0 for quote in shown]
    for quote, change in zip(shown, changes):
        source, target = quote["base"], quote["quote"]
        a, b = seats.index(source), seats.index(target)
        label = f"{escape(source)} -&gt; {price(rates[(source, target)])}{trend_mark(quote)}"
        if (b - a) % count in (1, count - 1) and count > 4:
            start = seat_angle(a, count)
            step = 360 / count if (b - a) % count == 1 else -360 / count
            turn = 1 if step > 0 else -1
            points = arc(start + 7.4 * turn, start + step - 8 * turn, RADIUS)
            below = math.sin(math.radians(start + step / 2)) > 0
            rim = arc(start, start + step, RADIUS + (24 if below else 12))
            art.write(rim, label, "thin")
            art.taken += label_spots(rim, 0.5)
        else:
            points = bow(places[source], places[target], 0.3)
            art.waiting.append((points, label, -6))
        # Only the biggest riser and the biggest faller get a colour.
        line = "#6b717e"
        if change > 0 and change == max(changes):
            line = "var(--bar-up)"
        elif change < 0 and change == min(changes):
            line = "var(--bar-down)"
        art.grey += art.line(points, f'stroke="{line}" marker-end="url(#grey{shapes.view_id})"')

    # The same loop always gets the same label places, so labels stay still.
    # Finding them is the slowest part of the screen, so the answers are kept.
    layout = (tuple(seats), tuple(trades), tuple((quote["base"], quote["quote"]) for quote in shown))
    if layout not in label_places:
        if len(label_places) > 200:
            label_places.clear()
        label_places[layout] = spread_labels([points for points, _, _ in art.waiting], art.taken)
    parts = label_places[layout]
    for (points, label, lift), part in zip(art.waiting, parts):
        art.write(points, label, "thin", part, lift)

    nodes = rings = names = ""
    for name, (x, y) in places.items():
        if name in loop:
            rings += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{NODE}" fill="#171b23" stroke-width="4"/>'
        else:
            nodes += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{NODE}" fill="#242833" stroke="#6b717e" stroke-width="2"/>'
        names += f'<text class="name" x="{x:.1f}" y="{y + 7:.1f}">{escape(name)}</text>'
    return (f'<g fill="none" stroke-width="1.5">{art.grey}</g>{nodes}'
            f'<g class="glow" fill="none" stroke="var(--{tone})" style="--tone:var(--{tone})">'
            f"{art.strong}{art.thin}{rings}</g>{art.pulses}{art.words}{names}")


def draw_graph(shapes, moments, answers, fee):
    loops = [answer.path[:-1] for answer in answers if answer.path]
    first = loops[0] if loops else []
    if shapes.seats is None or not set(first) <= set(shapes.seats):
        shapes.seats = choose_names(moments[0], first)[0]
    total = len({name for quote in moments[0] for name in (quote["base"], quote["quote"])})
    scenes = [draw_moment(shapes, quotes, answer.path if answer.path and set(answer.path) <= set(shapes.seats)
                          else None, fee) for quotes, answer in zip(moments, answers)]
    if len(scenes) > 1:
        scenes = [f'<g class="scene" style="--i:{i}">{scene}</g>' for i, scene in enumerate(scenes)]
    note = ""
    if total > len(shapes.seats):
        note = f'<p class="note">{len(shapes.seats)} of {total} currencies drawn. All {total} are searched.</p>'
    return (f'<div class="graph" id="graph{shapes.view_id}"><svg viewBox="0 0 960 812" role="img" '
            f'aria-label="Currencies in a circle, with an arrow and a rate for each trade">'
            f'{"".join(scenes)}</svg>{note}</div>')


# ---------- one complete view

def status_numbers(source, answer):
    if not answer.ranked:
        numbers = [("Best Loop", "none")]
    else:
        best = answer.ranked[0]
        gain = best["profit_percent"]
        tone = colour(gain)
        word = "Profit" if gain > 0 else "Loss"
        numbers = [("Best Loop", f'<span class="{tone}">{percent(gain)}</span>')]
        if source == "forex":
            # What the pretend account would make, limited by the order sizes.
            dollars = {edge.source: edge.rate for edge in answer.edges if edge.target == "USD"}
            used = min(PAPER_EQUITY, best["max_start"] * dollars.get(best["currency"], 1))
            numbers = [("Paper Equity", f"${PAPER_EQUITY:,}"),
                       (f"Loop {word}", f'<span class="{tone}">${abs(used * gain / 100):,.2f}</span>')] + numbers
        elif best["max_start"] is not None:
            money = escape(best["currency"])
            numbers += [(word, f'<span class="{tone}">{number(abs(best["max_profit"]), 3)} {money}</span>'),
                        ("Most In", f"{number(best['max_start'])} {money}")]
    numbers.append(("Break-even", number(answer.limit * 100, 3) + "%"))
    return "".join(f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in numbers)


def draw_loops(ranked):
    if not ranked:
        return '<p class="note">There are no loops in this market.</p>'
    rows = ""
    for loop in ranked:
        tone = colour(loop["profit_percent"])
        put_in = result = "not known"
        if loop["max_start"] is not None:
            put_in = f"{number(loop['max_start'])} {escape(loop['currency'])}"
            result = f"{number(loop['max_profit'], 3)} {escape(loop['currency'])}".replace("-", "\u2212")
        rows += (f"<tr><td>{escape(' > '.join(loop['path']))}"
                 f'<td class="{tone}">{percent(loop["profit_percent"])}<td>{put_in}<td class="{tone}">{result}')
    paying = sum(loop["profit_percent"] > 0 for loop in ranked)
    if paying == 0:
        title = "Best loops: every one loses money right now"
    elif paying == len(ranked):
        title = "Best loops: all of these pay right now"
    else:
        title = f"Best loops: {paying} of these {len(ranked)} pay right now"
    return f"<h2>{title}</h2><table><tr><th>Trades<th>Profit or loss<th>Most in<th>Result{rows}</table>"


def draw_proof(path, edges):
    """The sum Bellman-Ford does: a loop pays when its weights add up to less than zero."""
    if path is None:
        return ""
    rates = {}
    for edge in edges:
        trade = (edge.source, edge.target)
        rates[trade] = max(edge.rate, rates.get(trade, 0))
    rows = ""
    total = 0
    for i in range(len(path) - 1):
        rate = rates[(path[i], path[i + 1])]
        total -= math.log(rate)
        rows += (f"<tr><td>{escape(path[i])} > {escape(path[i + 1])}<td>{number(rate)}"
                 f"<td>{signed(-math.log(rate))}<td>{signed(total)}")
    if total < 0:
        verdict = "below zero, so this is a negative cycle and the loop pays"
    else:
        verdict = "not below zero, so the loop loses money"
    return (f'<section class="loops" tabindex="0" aria-label="Why"><h2>Why: the weights of this loop</h2><table>'
            f"<tr><th>Trade<th>Rate after fee<th>Weight = &minus;log(rate)<th>Running total{rows}</table>"
            f'<p class="note">The total is <b class="{colour(-total)}">{signed(total)}</b>, {verdict}. '
            f"Turned back into money: e<sup>{signed(-total)}</sup> &minus; 1 = "
            f"{percent((math.exp(-total) - 1) * 100)}.</p></section>")


def signed(value):
    return f"{value:+.6f}".replace("-", "\u2212")


def draw_study(result):
    """Results of a recorded log. Drawn only when a log has been studied."""
    if result is None:
        return ""
    fees = "".join(f"<tr><td>{fee:g}%<td>{part:g}%" for fee, part in result["fees"])
    facts = [("Highest fee any loop could survive", f"{result['highest_fee']:g}%"),
             ("Usual (median) break-even fee", f"{result['median_fee']:g}%")]
    if result["rechecked"]:
        facts.append(("Loops still paying a second later, before fees", f"{result['still_there']:g}%"))
    if result["lifetimes"]:
        facts.append(("Usual (median) time as the best loop", f"{result['median_lifetime']:g} s"))
        facts += [(f"Best loops lasting {seconds} s or more", f"{part:g}%") for seconds, part in result["lasting"]]
    facts.append(("Currencies seen most in loops", ", ".join(escape(name) for name, _ in result["currencies"][:4])))
    rows = "".join(f"<tr><td>{name}<td>{value}" for name, value in facts)
    chart = ""
    known = [(hour, value) for hour, value in enumerate(result["hours"]) if value is not None]
    if len(known) >= 6:
        chart = draw_chart("Average break-even fee by hour, UTC", [value for _, value in known],
                           [f"{hour:02d}:00" for hour, _ in known], 4)
    return (f'<section class="loops" tabindex="0" aria-label="Results"><h2>Recorded live: {result["scans"]:,} scans '
            f'over {length_of(result)} from {result["first"][:10]}</h2><div class="pairs">'
            f"<table><tr><th>Fee per trade<th>Scans where a loop pays{fees}</table>"
            f"<table><tr><th>Measured<th>Result{rows}</table></div></section>{chart}")


class Answer:
    """What the detector says about one tick."""

    def __init__(self, quotes, fee):
        without_fee = build_edges(quotes)
        self.edges = build_edges(quotes, fee)
        self.limit = break_even_fee(without_fee)
        # The best loops, paying or not, so a losing market shows its loss.
        self.ranked = rank_loops(self.edges)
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
    proof = turns([draw_proof(answer.path, answer.edges) or "<section></section>" for answer in answers])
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
