"""Draws the currencies in a circle, with an arrow and a rate for each trade."""

import math
from html import escape

from arbitrage.detector import reprice
from arbitrage.formats import colour, day_change, price
from arbitrage.graph import build_edges

MAX_DRAWN = 9   # more currencies than this and the labels cover each other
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
    parts = label_places.get(layout)
    if parts is None:
        parts = spread_labels([points for points, _, _ in art.waiting], art.taken)
        if len(label_places) > 200:
            label_places.clear()   # another visitor may do this too, so parts is kept here
        label_places[layout] = parts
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
