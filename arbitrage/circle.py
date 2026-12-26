"""Draws the currencies in a circle, with an arrow and a rate for each trade."""

import math
from bisect import bisect
from html import escape
from itertools import accumulate

from arbitrage.detector import reprice
from arbitrage.formats import colour, day_change, price

CROWDED = 10    # with more currencies than this, smaller circles and not every pair gets a label
LABELS = 0      # how many pairs outside the loops get a label then: none, the loops need the room
LABEL = 62           # half the length of the longest label
ENOUGH = 34 ** 2     # a label with this much room around it needs no more
LINE_WEIGHT = 0.12   # how much a label dislikes another trade's line, compared to another label
CENTRE = (480, 412)
RADIUS = 318


# ---------- where things are

def on_circle(angle, radius):
    return (CENTRE[0] + radius * math.cos(math.radians(angle)),
            CENTRE[1] + radius * math.sin(math.radians(angle)))


def arc(start, end, radius):
    """Points along the circle from one angle to another."""
    return [on_circle(start + (end - start) * i / 24, radius) for i in range(25)]


def turn_for(distance):
    """How many degrees along the circle this distance is."""
    return math.degrees(distance / RADIUS)


class Seats:
    """Who sits where on the circle, and the curves between them."""

    def __init__(self, names):
        self.names = names
        self.count = len(names)
        self.crowded = self.count > CROWDED
        self.node = 36 * (CROWDED / self.count) ** 0.6 if self.crowded else 36   # radius of one currency
        self.angles = {name: -90 + 360 * (i - 1) / self.count for i, name in enumerate(names)}
        self.places = {name: on_circle(angle, RADIUS) for name, angle in self.angles.items()}

    def turn(self, a, b):
        """1 if b is the next seat clockwise, -1 if it is the one before, 0 if they are not neighbours."""
        steps = (self.names.index(b) - self.names.index(a)) % self.count
        if self.count < 4 or steps not in (1, self.count - 1):
            return 0
        return 1 if steps == 1 else -1

    def along(self, a, b, radius, gap_a=0, gap_b=0):
        """The curve between two neighbours, stopping short by these distances."""
        turn, start = self.turn(a, b), self.angles[a]
        return arc(start + turn * turn_for(gap_a), start + turn * (360 / self.count - turn_for(gap_b)), radius)

    def pull(self, a, b):
        """How far a trade of a loop bends towards the centre. Between close seats more, to pass below the labels."""
        return 0.6 if self.crowded and self.apart(a, b) <= 3 else 0.35

    def apart(self, a, b):
        """How many seats lie between them, the shorter way round."""
        steps = abs(self.names.index(a) - self.names.index(b))
        return min(steps, self.count - steps)

    def low(self, a, b):
        """True if the space between two neighbours is in the lower half."""
        return math.sin(math.radians(self.angles[a] + self.turn(a, b) * 180 / self.count)) > 0

    def across(self, a, b, pull):
        """A curve through the circle, pulled towards the centre."""
        start, end = self.places[a], self.places[b]
        middle = [(start[i] + end[i]) / 2 for i in (0, 1)]
        control = [middle[i] + (CENTRE[i] - middle[i]) * pull for i in (0, 1)]
        if math.dist(middle, CENTRE) < 40:   # straight across: bend it a little to one side
            control = [middle[0] + (end[1] - start[1]) * 0.12, middle[1] - (end[0] - start[0]) * 0.12]
        # Between close seats: a wide U with room for a label, instead of a hairpin.
        near = self.crowded and self.apart(a, b) <= 3
        # The closer the seats, the more the U widens, or its end would be too sharp for a label.
        wide = {1: 0.5, 2: 0.3, 3: 0.12}.get(self.apart(a, b), 0)
        turns = [[place[i] + (CENTRE[i] - place[i]) * pull * 0.67 + (place[i] - other[i]) * wide for i in (0, 1)]
                 for place, other in ((start, end), (end, start))]
        points = []
        for step in range(61):
            t = step / 60
            if near:
                point = tuple((1 - t) ** 3 * start[i] + 3 * t * (1 - t) ** 2 * turns[0][i]
                              + 3 * t ** 2 * (1 - t) * turns[1][i] + t ** 3 * end[i] for i in (0, 1))
            else:
                point = tuple((1 - t) ** 2 * start[i] + 2 * t * (1 - t) * control[i] + t ** 2 * end[i] for i in (0, 1))
            if math.dist(point, start) >= self.node + 3 and math.dist(point, end) >= self.node + 7:
                points.append(point)
        return points


def choose_names(quotes, loop):
    """The loop first, then the currencies with the most pairs."""
    pairs = {}
    for quote in quotes:
        for name in (quote["base"], quote["quote"]):
            pairs[name] = pairs.get(name, 0) + 1
    others = sorted((name for name in pairs if name not in loop), key=lambda name: -pairs[name])
    # The last loop currency sits just before the first, so its trade follows the circle.
    return loop[-1:] + loop[:-1] + others


def seat_blocks(names, loop, steady):
    """The first loop in one part of the circle, the steady loops in another, so both follow the circle."""
    block = list(steady[0]["path"][:-1]) if steady else []
    for other in steady[1:]:
        for source, target in zip(other["path"], other["path"][1:]):
            if target == block[0] and source not in block:
                block.insert(0, source)
            elif source == block[-1] and target not in block:
                block.append(target)
    first = [name for name in loop if name not in block]
    others = [name for name in names if name not in block + first]
    half = len(others) // 2
    return first + others[:half] + block + others[half:]


# ---------- collecting the picture

class Shapes:
    """Every curve of one view, stored once and reused at each tick."""

    def __init__(self, view_id):
        self.view_id = view_id
        self.names = {}
        self.seats = None     # names in order; kept so the circle does not jump

    def name(self, points):
        data = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)
        if data not in self.names:
            self.names[data] = f"way{self.view_id}-{len(self.names)}"
        return self.names[data]

    def draw(self):
        paths = "".join(f'<path id="{name}" d="{data}" pathLength="100"/>' for data, name in self.names.items())
        heads = "".join(arrow_head(f"{kind}-{tone}{self.view_id}", f"var(--{tone})", size)
                        for tone in ("up", "down") for kind, size in (("head", 6), ("big", 3.4)))
        return (f'<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>{paths}{heads}'
                f'{arrow_head(f"grey{self.view_id}", "#7d8390", 7)}</defs></svg>')


def arrow_head(name, fill, size):
    return (f'<marker id="{name}" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="{size}" '
            f'markerHeight="{size}" orient="auto"><path d="M0 .5L10 5L0 9.5z" fill="{fill}"/></marker>')


class Drawing:
    """Collects one tick of the graph and keeps track of where labels are."""

    def __init__(self, shapes, seats, tone):
        self.shapes = shapes
        self.seats = seats
        self.tone = tone
        self.grey = self.strong = self.words = self.pulses = self.second = ""
        self.taken = list(seats.places.values())   # places no other label may cover
        self.waiting = []                          # labels whose place is chosen at the end
        self.bright = []                           # the coloured curves, which a label would rather not sit on

    def line(self, points, extra):
        return f'<use href="#{self.shapes.name(points)}" {extra}/>'

    def write(self, points, text, style, part=0.5, lift=0):
        """Text that follows a curve, always readable from left to right."""
        if points[0][0] > points[-1][0]:
            points, part = points[::-1], 1 - part
        self.words += (f'<text class="{style}" dy="{lift}"><textPath href="#{self.shapes.name(points)}" '
                       f'startOffset="{100 * part:.0f}%">{text}</textPath></text>')

    def write_waiting(self, layout):
        """Give every waiting label a place. The same layout always gets the same places.

        Finding them is the slowest part of the screen, so the answers are kept.
        """
        parts = label_places.get(layout)
        if parts is None:
            parts = spread_labels([points for points, _, _, _ in self.waiting], self.taken, self.bright)
            if len(label_places) > 200:
                label_places.clear()   # another visitor may do this too, so parts is kept here
            label_places[layout] = parts
        for (points, label, lift, tone), part in zip(self.waiting, parts):
            self.write(points, label, f"thin {tone}", part, lift)
            self.taken += label_spots(points, part)
        self.waiting = []


label_places = {}   # graph layout -> where its labels go


def label_spots(points, part):
    """Seven points in the middle of the letters of a label that sits this far along the curve."""
    along = [0, *accumulate(math.dist(p, q) for p, q in zip(points, points[1:]))]
    side = 13 if points[0][0] <= points[-1][0] else -13   # letters stand on the line, read from left to right
    spots = []
    for shift in (-1, -0.67, -0.33, 0, 0.33, 0.67, 1):
        i = min(bisect(along, part * along[-1] + shift * LABEL), len(points) - 1) or 1
        (x, y), (u, v) = points[i - 1], points[i]
        step = along[i] - along[i - 1] or 1
        spots.append((x + (v - y) / step * side, y - (u - x) / step * side))
    return spots


def nearest(spots, others):
    """The smallest squared distance between two groups of points."""
    return min(((x - u) ** 2 + (y - v) ** 2 for x, y in spots for u, v in others), default=ENOUGH)


def spread_labels(curves, fixed, bright=()):
    """Slide the labels along their curves until each has as much room as it can get.

    Other labels count most. A line of another trade counts too, but a label may come closer to it.
    """
    steps = [step / 100 for step in range(14, 88, 2)]
    # The points under each label, for every place it could take. Worked out once.
    options = [[label_spots(points, part) for part in steps] for points in curves]
    # The places where the whole label fits on its curve.
    ends = [min(0.45, LABEL / sum(math.dist(p, q) for p, q in zip(points, points[1:]))) for points in curves]
    fits = [[place for place, part in enumerate(steps) if end <= part <= 1 - end] for end in ends]
    # How far each place is from what never moves: other places that are taken, and the lines of other trades.
    still = [[min(nearest(spots, fixed), ENOUGH) for spots in places] for places in options]
    clear = [[LINE_WEIGHT * min(nearest(spots[::2], [point for line in bright if line is not curve
                                                    for point in line[::4]]), ENOUGH) for spots in places]
             for curve, places in zip(curves, options)]
    known = {}

    def between(i, place, k, other):
        """How far apart two labels are at these places. Asked again and again, so worked out once."""
        key = (i, place, k, other) if i < k else (k, other, i, place)
        if key not in known:
            known[key] = nearest(options[i][place], options[k][other])
        return known[key]

    def room(i, place, chosen):
        near = min((between(i, place, k, chosen[k]) for k in range(len(curves)) if k != i), default=ENOUGH)
        return min(near, still[i][place]) + clear[i][place]

    best = None
    for start, jump in ((len(steps) // 2, 0), (0, 7), (3, 11)):
        # One start may get stuck, three seldom do. With a jump, every label starts somewhere else.
        chosen = [min(fits[i], key=lambda place: abs(place - (start + jump * i) % len(steps)))
                  for i in range(len(curves))]
        for _ in range(8):
            before = list(chosen)
            for i in range(len(curves)):
                chosen[i] = max(fits[i], key=lambda place: room(i, place, chosen))
            if chosen == before:
                break   # nothing moved, so more rounds change nothing
        rooms = sorted(room(i, chosen[i], chosen) for i in range(len(curves)))
        if best is None or rooms > best[0]:   # the most crowded label decides
            best = rooms, chosen
    chosen = best[1]
    return [steps[place] for place in chosen]


# ---------- the loop

def trend_mark(quote):
    """Small arrow: is this pair up or down since the start of its day?"""
    change = day_change(quote)
    if change is None:
        return ""
    tone = colour(change)
    return f'<tspan fill="var(--{tone})"> {"↗" if tone == "up" else "↘"}</tspan>'


def draw_neighbours(art, source, target, label, back, tone):
    """A trade between two neighbours: along the circle, with the way back inside it. Returns the lines."""
    seats, end = art.seats, f"-{tone}{art.shapes.view_id}"
    outer = seats.along(source, target, RADIUS + 10, seats.node + 5, seats.node + 15)
    lines = art.line(outer, f'stroke-width="6" marker-end="url(#big{end})"')
    lines += art.line(seats.along(target, source, RADIUS - 9, seats.node + 7, seats.node + 12),
                      f'stroke-width="2" marker-end="url(#head{end})"')
    art.pulses += art.line(outer, 'class="pulse" stroke-width="4"')
    if seats.crowded and len(label.split("<")[0]) >= 15:   # too long to fit beside the next trade's
        label = label.split(" ", 1)[1]
    spare = -16 if seats.crowded else 0   # a long rate may reach past the middle of its currencies
    art.write(seats.along(source, target, RADIUS + 27, spare, spare), label, "rate",
              lift=12 if seats.low(source, target) else 0)

    # The boxed label of the way back sits between the two circles, or below them if there is no room.
    radius = RADIUS - (seats.node + 20 if seats.crowded else 33)
    half = min(16, 180 / seats.count - turn_for(6), math.degrees((len(back) + 2) * 4.3 / radius))
    middle = seats.angles[source] + seats.turn(source, target) * 180 / seats.count
    art.words += art.line(arc(middle - half, middle + half, radius),
                          f'class="box" fill="none" stroke="var(--{tone}-box)" stroke-width="22"')
    art.write(seats.along(source, target, radius), back, "rate box", lift=6)
    art.taken += [on_circle(middle + shift * half, radius) for shift in (-1, -0.5, 0, 0.5, 1)]
    return lines


def way_back(seats, source, target, rates):
    back = price(rates[(target, source)])
    if seats.crowded and len(target + back) >= 13:   # with the name it would not fit in its box
        return back
    return f"{escape(target)} {back}"


def draw_real_loops(art, answer, quotes_by_pair):
    """The steady loops with real fees, drawn like the first loop: an arrow and a rate for each trade.

    Returns points that labels should keep off.
    """
    rates, seats, through = best_rates(answer.real_edges), art.seats, []
    drawn, ringed = set(), set(answer.path)
    # Between two neighbours there is only room for one trade. The first loop has it if it needs it.
    chosen_rates = best_rates(answer.edges)
    first = {frozenset(trade): {trade: price(chosen_rates[trade])} for trade in zip(answer.path, answer.path[1:])}
    rim = set(first)
    for loop in answer.steady:
        tone, path, lines = colour(loop["profit_percent"]), loop["path"], ""
        if path == answer.path and math.isclose(loop["profit_percent"], answer.ranked[0]["profit_percent"]):
            continue   # already on the map: the same loop with the same result, as in forex
        for source, target in zip(path, path[1:]):
            if (source, target) in drawn:
                continue
            drawn.add((source, target))
            pair = frozenset((source, target))
            if tone == art.tone and pair in first and price(rates[(source, target)]) == first[pair].get((source, target)):
                continue   # the first loop already shows this trade, in this colour and at this rate
            label = f"{escape(source)} {price(rates[(source, target)])}{trend_mark(quotes_by_pair[pair])}"
            if seats.turn(source, target) and pair not in rim:
                rim.add(pair)
                lines += draw_neighbours(art, source, target, label, way_back(seats, source, target, rates), tone)
                continue
            # Beside the first loop's curve, and further from it where both are short.
            pull = seats.pull(source, target) + (0.38 if seats.crowded and seats.apart(source, target) <= 3 else 0.25)
            points = seats.across(source, target, pull)
            through += points[8:-8:6]
            art.waiting.append((points, label, -8, tone))
            art.bright.append(points)
            lines += art.line(points, f'stroke-width="2.6" marker-end="url(#head-{tone}{art.shapes.view_id})"')
            art.pulses += art.line(points, 'class="pulse" stroke-width="2.6"')
        for name in path[:-1]:
            if name not in ringed:
                ringed.add(name)
                x, y = seats.places[name]
                lines += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{seats.node:.1f}" fill="#171b23" stroke-width="4"/>'
        art.second += (f'<g class="trades real" fill="none" stroke="var(--{tone})">'
                       f"{lines}</g>")
    return through


def draw_across(art, source, target, label):
    """A trade that cuts through the circle."""
    points = art.seats.across(source, target, art.seats.pull(source, target))
    end = f"-{art.tone}{art.shapes.view_id}"
    art.strong += art.line(points, f'stroke-width="2.6" marker-end="url(#head{end})"')
    art.pulses += art.line(points, 'class="pulse" stroke-width="2.6"')
    art.waiting.append((points, label, -8, art.tone))
    art.bright.append(points)
    return points


# ---------- all the other pairs

def pair_curve(quote, seats):
    a, b = quote["base"], quote["quote"]
    if seats.turn(a, b) and seats.count > 4:
        return seats.along(a, b, RADIUS, seats.node + 5, seats.node + 8)
    return seats.across(a, b, 0.3)


def draw_pair_lines(art, quotes):
    """A grey line for each pair. Only the biggest riser and the biggest faller get a colour."""
    changes = [day_change(quote) or 0 for quote in quotes]
    for quote, change in zip(quotes, changes):
        fill = "#6b717e"
        if change > 0 and change == max(changes):
            fill = "var(--bar-up)"
        elif change < 0 and change == min(changes):
            fill = "var(--bar-down)"
        art.grey += art.line(pair_curve(quote, art.seats),
                             f'stroke="{fill}" marker-end="url(#grey{art.shapes.view_id})"')


def choose_labels(quotes, seats):
    """All pairs, or the ones that moved most today if there are too many to label."""
    pairs = [(quote["base"], quote["quote"]) for quote in quotes]
    if not seats.crowded:
        return set(pairs)
    # Neighbours have no room for a label between them.
    apart = [i for i, (a, b) in enumerate(pairs) if not seats.turn(a, b)]
    moved = sorted(apart, key=lambda i: -abs(day_change(quotes[i]) or 0))
    return {pairs[i] for i in moved[:LABELS]}


def label_pair(art, quote, rate):
    a, b, seats = quote["base"], quote["quote"], art.seats
    label = f"{escape(a)} -&gt; {price(rate)}{trend_mark(quote)}"
    if seats.turn(a, b) and seats.count > 4:
        rim = seats.along(a, b, RADIUS + (24 if seats.low(a, b) else 12))
        art.write(rim, label, "thin")
        art.taken += label_spots(rim, 0.5)
    else:
        art.waiting.append((pair_curve(quote, seats), label, -6, "other"))


# ---------- one tick, and all of them

def best_rates(edges):
    rates = {}
    for edge in edges:
        trade = (edge.source, edge.target)
        rates[trade] = max(edge.rate, rates.get(trade, 0))
    return rates


def draw_moment(shapes, seats, quotes, answer, labelled):
    """The whole graph at one tick."""
    edges, path = answer.edges, answer.path
    rates = best_rates(edges)
    trades = list(zip(path, path[1:])) if path else []
    by_pair = {frozenset((quote["base"], quote["quote"])): quote for quote in quotes}

    art = Drawing(shapes, seats, colour(reprice(path, edges)) if path else "up")
    through = []   # where the loop cuts through the circle
    for source, target in trades:
        mark = trend_mark(by_pair[frozenset((source, target))])
        label = f"{escape(source)} {price(rates[(source, target)])}{mark}"
        if seats.turn(source, target):
            art.strong += draw_neighbours(art, source, target, label, way_back(seats, source, target, rates), art.tone)
        else:
            through += draw_across(art, source, target, label)[8:-8:6]

    second = ()
    if trades:
        second = tuple(tuple(loop["path"]) for loop in answer.steady)
        through += draw_real_loops(art, answer, by_pair)

    # The loop's own labels choose first. The rest then keep away from its lines too.
    layout = (tuple(seats.names), tuple(trades), second)
    art.write_waiting(layout)
    art.taken += through

    used = {frozenset(trade) for path in (path or [], *second) for trade in zip(path, path[1:])}
    others = [quote for quote in quotes if frozenset((quote["base"], quote["quote"])) not in used]
    if not seats.crowded:
        draw_pair_lines(art, others)
    shown = [quote for quote in others if (quote["base"], quote["quote"]) in labelled]
    for quote in shown:
        label_pair(art, quote, rates[(quote["base"], quote["quote"])])
    art.write_waiting((*layout, tuple((quote["base"], quote["quote"]) for quote in shown)))

    nodes = rings = names = ""
    for name, (x, y) in seats.places.items():
        spot = f'cx="{x:.1f}" cy="{y:.1f}" r="{seats.node:.1f}"'
        if trades and name in path:
            rings += f'<circle {spot} fill="#171b23" stroke-width="4"/>'
        else:
            nodes += f'<circle {spot} fill="#242833" stroke="#6b717e" stroke-width="2"/>'
        names += f'<text class="name" x="{x:.1f}" y="{y + 7:.1f}">{escape(name)}</text>'
    return (f'<g fill="none" stroke-width="1.5">{art.grey}</g>{nodes}'
            f'<g class="trades" fill="none" stroke="var(--{art.tone})">'
            f"{art.strong}{rings}</g>{art.second}{art.pulses}{art.words}{names}")


def draw_graph(shapes, moments, answers):
    names = {name for quote in moments[0] for name in (quote["base"], quote["quote"])}
    if shapes.seats is None or set(shapes.seats) != names:
        # The loop that is best most often sits together. The others cut across the circle.
        loops = [tuple(answer.path[:-1]) for answer in answers if answer.path]
        loop = list(max(loops, key=loops.count, default=()))
        shapes.seats = choose_names(moments[0], loop)
        if len(names) > CROWDED:
            shapes.seats = seat_blocks(shapes.seats, loop, answers[0].steady)
    seats = Seats(shapes.seats)
    labelled = choose_labels(moments[0], seats)
    scenes = [draw_moment(shapes, seats, quotes, answer, labelled)
              for quotes, answer in zip(moments, answers)]
    if len(scenes) > 1:
        scenes = [f'<g class="scene" style="--i:{i}">{scene}</g>' for i, scene in enumerate(scenes)]
    behind = ""
    if seats.crowded:   # so many lines that they are drawn once, faintly, behind every tick
        art = Drawing(shapes, seats, "up")
        draw_pair_lines(art, moments[0])
        behind = f'<g fill="none" stroke-width="1" opacity=".22">{art.grey}</g>'
    return (f'<div class="graph{" crowded" if seats.crowded else ""}" id="graph{shapes.view_id}">'
            f'<svg viewBox="0 0 960 812" role="img" '
            f'aria-label="Currencies in a circle, with an arrow and a rate for each trade">'
            f'{behind}{"".join(scenes)}</svg></div>')
