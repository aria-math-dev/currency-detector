"""Draws everything around the circle: side panel, price feed, charts and tables."""

import math
from html import escape

from arbitrage.formats import MOMENTS, STEPS, colour, day_change, fee_words, number, percent, price_turns, signed, turns
from arbitrage.paper import dollars
from arbitrage.study import length_of, lifetime_text

MINUS = "\u2212"
HERE = ", measured from the recording computer"
BY_ONE = "One order after the other: each trade spends what the last one brought in"
AT_ONCE = "All orders at once: needs money waiting in every currency"

ICONS = [("graph", "Graph", "M3 17v-4M7 17v-7M11 17V7M15 17V4M2 8L9 3M17 17H1"),
         ("charts", "Charts", "M2 14L7 9L10 12L17 4M12 4h5v5M1 18h18"),
         ("loops", "Best loops", "M10 2L18 6L10 10L2 6ZM2 10L10 14L18 10M2 14L10 18L18 14"),
         ("fees", "Profit against fee", "M4 16V9M8 16V4M12 16v-9M16 16v-5M1 18.5h18"),
         ("desk", "Fee setting", "M10 7a3 3 0 1 0 0 6a3 3 0 1 0 0-6M10 1.5v3M10 15.5v3M1.5 10h3M15.5 10h3M4 4l2 2M14 14l2 2M16 4l-2 2M6 14l-2 2")]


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
    tone = colour(prices[-1] - prices[0]) if high > low else "still"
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
            picture = draw_line(quote["line"], STEPS)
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


def both(loop, decimals):
    """The result at the chosen fee, and below it the result after real fees."""
    return "<br>".join(f'<span class="{colour(value)}">{percent(value, decimals)}</span>'
                       for value in (loop["profit_percent"], loop["real_percent"]))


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
        rows = "".join(f'<tr><td class="way">{escape(" > ".join(loop["path"]))}<td>{both(loop, 2)}'
                       for loop in answer.ranked)
        if answer.rupee:
            rows += '<tr><td class="group" colspan="2">Through the rupee' + "".join(
                f'<tr><td class="way">{escape(" > ".join(loop["path"]))}<td>{both(loop, 2)}' for loop in answer.rupee)
        rows = rows or '<tr><td class="way">No loops in this market<td>'
        profits.append(f'<table class="loss"><tr><th>Loop<th>Now<br>real fees{rows}</table>')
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

def draw_chart(title, values, names, digits, film=False):
    """Green bars up from zero, red bars down from zero.

    film: values holds the last STEPS ticks and then the MOMENTS that the page
    plays, and the bars slide left as those ticks pass.
    """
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
    if film:
        bars = (f'<div class="strip" style="--wide:{100 * len(values) / STEPS:.2f}%;'
                f'--go:{-100 * MOMENTS / len(values):.3f}%">{bars}</div>')
    ends = [percent(value, digits) if value else "0" for value in (top, bottom)]
    axis = f"<span>{ends[0]}</span><span>{ends[1]}</span>"
    return (f'<section class="chart"><h2>{title}</h2><div class="plot"><div class="bars" '
            f'aria-hidden="true">{bars}</div><div class="axis">{axis}</div></div></section>')


def draw_tracks(track, pair, fee, film):
    """Three charts that move with every tick. track: (gain, gain after real fees, price) per tick, oldest first."""
    gains, real, prices = zip(*track)
    changes = [0.0] + [(now / before - 1) * 100 for before, now in zip(prices, prices[1:])]
    title = f"Best loop, {fee_words(fee)}"
    empty = 0 if film else max(0, STEPS - len(track))   # a live page starts empty and fills up from the right
    charts = ""
    for name, values, digits in ((title, gains, 3), ("Same loop after real fees", real, 3),
                                 (f"How much {pair} moved each time", changes, 3)):
        values = [0.0] * empty + list(values)
        if film:
            values = values[1:]   # so the newest bar on the right is the tick on the screen
        charts += draw_chart(name, values, [""] * len(values), digits, film)
    return charts


def draw_market_chart(quotes, prices, count):
    """One bar per pair: how far its price moved in the last STEPS ticks. The bars change at each of `count` ticks.

    prices: {pair: middle price} per tick, oldest first, the shown ticks last.
    """
    pairs = [f"{quote['base']}/{quote['quote']}" for quote in quotes]
    moves = []
    for now in range(len(prices) - count, len(prices)):
        before = prices[max(0, now - STEPS)]
        moves.append([(prices[now][pair] / before[pair] - 1) * 100 if pair in before and pair in prices[now] else 0
                      for pair in pairs])
    # One scale for all the ticks, so a bar only moves when its price does.
    top = max(0, max(map(max, moves)))
    bottom = min(0, min(map(min, moves)))
    size = (top - bottom) or 1
    zero = 100 * top / size
    pictures = []
    for tick in moves:
        paths = {"up": "", "down": ""}
        for place, move in enumerate(tick):
            if move:
                paths[colour(move)] += f"M{place + .5} {zero:.1f}V{zero - 100 * move / size:.1f}"
        pictures.append(f'<svg viewBox="0 0 {len(pairs)} 100" preserveAspectRatio="none">'
                        + "".join(f'<path d="{path}" stroke="var(--bar-{tone})" stroke-width=".7"/>'
                                  for tone, path in paths.items() if path) + "</svg>")
    names = ""   # invisible, for the box that appears when you point at a bar
    for quote, pair in zip(quotes, pairs):
        day = day_change(quote)
        names += f'<i title="{escape(pair)}{"" if day is None else f", 24 hours {percent(day, 2)}"}"></i>'
    ends = "".join(f"<span>{percent(value, 3) if value else 0}</span>" for value in (top, bottom))
    return (f'<section class="chart"><h2>How far all {len(pairs)} pairs moved in the last {STEPS} updates</h2><div class="plot">'
            f'<div class="moves">{turns(pictures)}<div class="bars" aria-hidden="true">{names}</div></div>'
            f'<div class="axis">{ends}</div></div></section>')


def draw_fee_chart(by_fee, everything):
    """by_fee: (fee, profit of the best loop at that fee), lowest fee first. Up to the break-even fee it pays."""
    if not by_fee:
        return '<section class="chart"><h2>No loops in this market</h2></section>'
    without = "" if everything else ", rupee left out"
    return draw_chart(f"What a higher fee does: from 0 to {number(by_fee[-1][0] * 100, 3)}%{without}", [gain for _, gain in by_fee],
                      [f"Fee {number(fee * 100, 3)}%:" for fee, _ in by_fee], 4)


# ---------- tables and numbers

def cash(value):
    return f"{value:,.{0 if value >= 1000 else 2 if value >= 1 else 4}f}"


def in_dollars(loop, percent_gain, quotes):
    """(dollars that fit in, dollars gained or lost), or None if sizes or the dollar price are unknown."""
    worth = dollars(loop["currency"], {(quote["base"], quote["quote"]): quote for quote in quotes})
    if loop["max_start"] is None or worth is None:
        return None
    put_in = loop["max_start"] * worth
    return put_in, put_in * percent_gain / 100


def draw_money(value):
    return f'<span class="{colour(value)}">{MINUS if value < 0 else "+"}${cash(abs(value))}</span>'


def draw_gain(gain, money):
    """In dollars for what fits in, or for each $1,000 if the market does not say how much fits."""
    return draw_money(money[1]) if money else f"{draw_money(gain * 10)} per $1,000"


def status_numbers(answer, quotes, fee):
    if not answer.ranked:
        numbers = [("Best loop", "none")]
    else:
        best = answer.ranked[0]
        numbers = []
        for fees, loop in [(fee_words(fee), best)] + [("real fees", loop) for loop in answer.steady[:1]]:
            gain = loop["profit_percent"]
            numbers.append((f"{'Profit' if gain > 0 else 'Loss'}, {fees}", f'<span class="{colour(gain)}">'
                            f'{percent(gain, 3)}</span> ({draw_gain(gain, in_dollars(loop, gain, quotes))})'))
        money = in_dollars(best, 0, quotes)
        if money:
            numbers.append(("Most you can put in", f"${cash(money[0])}"))
    numbers.append(("Highest fee it survives", number(answer.limit * 100, 3) + "%"))
    return "".join(f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in numbers)


def draw_key(answer, quotes, fee):
    """What the loops on the map are: the best at the chosen fee, and the steady ones with real fees."""
    if not answer.ranked:
        return ""
    tone = colour(answer.ranked[0]["profit_percent"])
    key = f'<span><i class="{tone} wide"></i>Best loop now, {fee_words(fee)}</span>'
    for loop in answer.steady:
        gain = loop["profit_percent"]
        key += (f'<span><i class="{colour(gain)}"></i>{escape(" > ".join(loop["path"]))}: <b class="{colour(gain)}">'
                f"{'profit' if gain > 0 else 'loss'} {percent(gain, 3)}</b> "
                f"({draw_gain(gain, in_dollars(loop, gain, quotes))})</span>")
    return f'<div class="key">{key}</div>'


def draw_loop_rows(loops, quotes):
    rows = ""
    for loop in loops:
        rows += f"<tr><td>{escape(' > '.join(loop['path']))}"
        now, real = (in_dollars(loop, loop[name], quotes) for name in ("profit_percent", "real_percent"))
        for name, money in (("profit_percent", now), ("real_percent", real)):
            gain = loop[name]
            rows += f'<td class="{colour(gain)}">{percent(gain)} ({draw_gain(gain, money)})'
        rows += f"<td>{'$' + cash(now[0]) if now else 'not known'}"
    return rows


def draw_loops(answer, quotes):
    if not answer.ranked:
        return '<p class="note">There are no loops in this market.</p>'
    paying = sum(loop["profit_percent"] > 0 for loop in answer.ranked)
    real = sum(loop["real_percent"] > 0 for loop in answer.ranked)
    title = (f"Best loops now: {paying} of {len(answer.ranked)} make money at the chosen fee, "
             f"{real or 'none'} after real fees")
    if answer.finished < answer.currencies:
        title += f". Searched: loops of up to {answer.finished} trades"
    rows = draw_loop_rows(answer.ranked, quotes)
    if answer.rupee:
        rows += ('<tr><td class="way" colspan="4">Best loops of 3 trades through the rupee'
                 + draw_loop_rows(answer.rupee, quotes))
    return (f"<h2>{title}</h2><table><tr><th>Trades<th>At the chosen fee<th>After real fees"
            f"<th>Most you can put in{rows}</table>")


def draw_verdict(cycle):
    """What Bellman-Ford says about loops of every length."""
    if cycle is None:
        return "no loop of any length pays"
    path = [cycle[0].source] + [edge.target for edge in cycle]
    gain = percent((math.exp(-sum(edge.weight for edge in cycle)) - 1) * 100)
    return (f"at least one loop pays. It stops at the first one it meets, "
            f"{escape(' > '.join(path))} ({gain}); the table above has the best ones")


def draw_proof(path, edges, cycle, real_percent):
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
    return (f'<section class="loops" tabindex="0" aria-label="Why"><h2>How the program knows: it adds up the weights of the best loop</h2><table>'
            f"<tr><th>Trade<th>Rate after fee<th>Weight = &minus;log(rate)<th>Running total{rows}</table>"
            f'<p class="note">The total is <b class="{colour(-total)}">{signed(total)}</b>, {verdict}. '
            f"Turned back into money: e<sup>{signed(-total)}</sup> &minus; 1 = "
            f"{percent((math.exp(-total) - 1) * 100)}.</p>"
            f'<p class="note">With real fees the total is {signed(-math.log1p(real_percent / 100))}, so the same loop '
            f'{"still pays" if real_percent > 0 else "loses money"}: <b class="{colour(real_percent)}">'
            f'{percent(real_percent)}</b>.</p>'
            f'<p class="note">Bellman-Ford, checking all {len(edges)} trades: {draw_verdict(cycle)}.</p></section>')


def draw_paper(paper):
    """What trading the recorded gaps on paper would have made."""
    rows = ""
    way = None
    for row in paper["rows"]:
        if row["at_once"] != way:
            way = row["at_once"]
            rows += f'<tr><td class="way" colspan="6">{AT_ONCE if way else BY_ONE}'
        money = f"{row['dollars']:+,.2f}".replace("-", MINUS)
        rows += (f'<tr><td>{row["delay"] * 1000:.0f} ms{HERE if row["here"] else ""}<td>{row["finished"]}<td>{row["broken"]}<td>{row["missed"]}'
                 f'<td>{row["refused"]}<td class="{colour(row["dollars"])}">'
                 f'{money} USDT')
    return (f'<section class="loops" tabindex="0" aria-label="Paper trades"><h2>Could you be fast enough? '
            f'{paper["seconds"] / 60:.0f} minutes of pretend trades on real prices</h2><table><tr><th>Delay of an order<th>Finished'
            f"<th>Broken off halfway<th>Price already gone<th>Too small<th>Result{rows}</table>"
            f'<p class="note">{paper["gaps"]} gaps of at least {paper["least"] * 100:g} cent each, '
            f'{paper["promised"]:,.2f} USDT together, at a fee of {number(paper["fee"] * 100, 3)}% and at most '
            f'{paper["budget"]:,} USDT per loop. An ordinary Binance account pays 0.1%.</p></section>')


def draw_history(result, rows):
    """What weeks of real trades say, for each fee."""
    if not result:
        return ""
    days = result["days"]
    table = ""
    for row in rows:
        tried = row["tried"]
        table += (f'<tr><td>{number(row["fee"] * 100, 3)}%<td>{row["open"]:,.0f} ({number(row["share"], 3)}%)<td>{tried:,}'
                  + (f'<td>{row["won"]:.1f}%<td class="{colour(row["average"])}">{percent(row["average"], 4)}'
                     f'<td>{row["good_days"]} of {len(days)}' if tried else "<td>none<td>none<td>none"))
    trades = sum(day["trades"] for day in days)
    late = rows[0]["late"]
    waited = (f" A try takes the prices from the next second on. In {late:.0f}% of the tries without a fee a pair was "
              f"quiet then, so its next trade was waited for, in {rows[0]['slow']:.0f}% for more than 10 seconds." if late else "")
    return (f'<section class="loops" tabindex="0" aria-label="Past weeks"><h2>Would it have made money? Tested on {len(days)} days '
            f'of real trades, {days[0]["date"]} to {days[-1]["date"]}</h2><table><tr><th>Fee per trade<th>Seconds in which a loop paid'
            f"<th>Tried one second later<th>Tries that won<th>Average per try<th>Days with a profit{table}</table>"
            f'<p class="note">{trades:,} trades on Binance, loops of 3 trades. Prices can move within a second, so this '
            f"finds too many loops rather than too few.{waited} An ordinary Binance account pays 0.1%.</p></section>")


def draw_waiting(result):
    """The same weeks for a trader who names a price and waits, for each kind of account."""
    if not result or not result.get("waiting"):
        return ""

    def average(row):
        if not row or not row[2]:
            return "<td>none"
        value = row[4] / row[2]
        return f'<td class="{colour(value)}">{percent(value, 4)}'

    def amount(value):
        return f"{'+' if value > 0 else chr(0x2212)}${abs(value):,.2f}"

    table = ""
    for row in result["waiting"]:
        name, waiting, hurry = row["account"]
        fees = " and ".join(f"{number(fee * 100, 3)}%" for fee in dict.fromkeys((waiting, hurry)))
        best = row["chosen"]
        table += (f'<tr><td>{escape(name)} ({fees}{" fee" if waiting == hurry else ""})'
                  + average(row["places"]["last"]["total"]) + average(row["places"]["first"]["total"])
                  + average(best and best["before"]) + average(best and best["after"])
                  + (f'<td class="{colour(best["after"][5])}">{amount(best["after"][5] / best["days"])}' if best and best["days"]
                     else "<td>none"))
    days = len(result["days"])
    return (f'<section class="loops named" tabindex="0" aria-label="Waiting orders"><h2>What if you name a price and wait? '
            f"The same {days} days, average per loop</h2><table><tr><th>Account<th>Best price, last in line"
            f"<th>Best price, first in line<th>Best rule, days it was picked on<th>Best rule, all later days"
            f"<th>Dollars a day on later days{table}</table>"
            f'<p class="note">One order of the loop waits. When it fills, the other two trades take the next prices that '
            f"really happened. Two fees: one to wait, one in a hurry. Last in line fills only if somebody trades past its "
            f"price, first in line as soon as anybody trades at it. The best rule may also name its own price with a safety "
            f"margin, and choose its pairs. It is picked on the first half of the days and judged on the second. Dollars: with "
            f"as much as the other person traded, at most $1,000 in a loop.</p></section>")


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
        facts.append(("Usual (median) time as the best loop", lifetime_text(result)))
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
