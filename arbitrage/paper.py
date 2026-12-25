"""Pretend trades: what a loop would really have paid.

A gap on the screen is not money yet. Each trade needs what the one before it
brought in, so they go out one at a time, and every order arrives late. An order
has a price limit: if the price got worse meanwhile, it does not fill. Then we
are stuck halfway, holding a currency we never wanted, and must sell it at
whatever it is worth now. The exchange also rounds sizes down to fixed steps
and refuses orders below a minimum.
"""

import json
import math
import time
import urllib.request
from urllib.parse import quote as url_text

from arbitrage.rates import RatesUnavailable
from arbitrage.risk import Guard

RULES_URL = "https://data-api.binance.vision/api/v3/exchangeInfo?symbols="
NO_RULES = {"step": 0, "min_size": 0, "min_value": 0}

BUDGET = 1000                   # dollars at most in one loop
LEAST = 0.01                    # dollars a gap must promise before we trade it
DELAYS = [0, 0.01, 0.05, 0.2]   # seconds each order needs to reach the exchange
PATIENCE = 10                   # seconds before what is left unsold is counted at its price
HOMES = ["USDT", "USDC", "FDUSD", "EUR", "BTC", "ETH", "BNB"]   # what we would hold between trades


def parse_rules(symbols):
    """Order size limits of each pair, as (base, quote) -> rule."""
    rules = {}
    for symbol in symbols:
        rule = dict(NO_RULES)
        for limit in symbol["filters"]:
            if limit["filterType"] == "LOT_SIZE":
                rule["step"] = float(limit["stepSize"])       # sizes must be a multiple of this
                rule["min_size"] = float(limit["minQty"])
            elif limit["filterType"] in ("NOTIONAL", "MIN_NOTIONAL"):
                rule["min_value"] = float(limit["minNotional"])   # in the quote currency
        rules[(symbol["baseAsset"], symbol["quoteAsset"])] = rule
    return rules


def fetch_rules(quotes):
    names = json.dumps([quote["base"] + quote["quote"] for quote in quotes], separators=(",", ":"))
    try:
        with urllib.request.urlopen(RULES_URL + url_text(names), timeout=20) as response:
            return parse_rules(json.load(response)["symbols"])
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise RatesUnavailable(f"Could not get Binance order rules: {error}") from error


def round_down(size, step):
    if step == 0:
        return size
    return math.floor(size / step + 1e-9) * step   # 1e-9: 0.3 / 0.1 is 2.9999999999999996


def price_of(source, target, market):
    """(price, size available, True if we sell the pair's base), or None if there is no such pair."""
    if (source, target) in market:
        quote = market[(source, target)]
        return quote["bid"], quote["bid_size"], True
    if (target, source) in market:
        quote = market[(target, source)]
        return quote["ask"], quote["ask_size"], False
    return None


def fill(source, target, amount, market, rules, fee, limit=None):
    """One order: (source used, target received), or None if it is too small to be accepted.

    limit is the worst price we accept. If the price is worse now, nothing fills.
    """
    price, available, selling = price_of(source, target, market)
    if limit is not None and (price < limit if selling else price > limit):
        return 0.0, 0.0
    rule = rules.get((source, target) if selling else (target, source), NO_RULES)
    size = round_down(min(amount if selling else amount / price, available), rule["step"])
    value = size * price
    if size <= 0 or size < rule["min_size"] or value < rule["min_value"]:
        return None
    if selling:
        return size, value * (1 - fee)
    return value, size * (1 - fee)


def dollars(name, market):
    """What one unit is worth in USDT, or None if there is no such pair."""
    if name == "USDT":
        return 1.0
    if (name, "USDT") in market:
        return market[(name, "USDT")]["bid"]
    if ("USDT", name) in market:
        return 1 / market[("USDT", name)]["ask"]
    return None


def start_at_home(path):
    """Turn the loop so that it starts from a currency we would really be holding."""
    names = path[:-1]
    start = next((names.index(name) for name in HOMES if name in names), 0)
    names = names[start:] + names[:start]
    return names + names[:1]


def most_in(path, market, fee, budget=BUDGET):
    """The most that fits through every trade at the best prices, and at most budget dollars."""
    worth = dollars(path[0], market)
    if worth is None:
        return None
    most = budget / worth
    growth = 1.0   # what 1 starting unit has become so far
    for source, target in zip(path, path[1:]):
        price, available, selling = price_of(source, target, market)
        most = min(most, (available if selling else available * price) / growth)
        growth *= (price if selling else 1 / price) * (1 - fee)
    return most


class Trip:
    """One pretend journey around a loop, one order at a time."""

    def __init__(self, delay, path, start, now, market):
        self.delay = delay
        self.path = path
        self.amount = start      # what we hold of the currency we are in now
        self.limits = [price_of(source, target, market)[0] for source, target in zip(path, path[1:])]
        self.leg = 0
        self.cash = 0.0          # change of our starting currency
        self.stuck = {}          # currency -> amount we must sell
        self.sold_at = {}        # currency -> the quote we last sold it at
        self.due = now + delay
        self.deadline = now + delay * len(path) + PATIENCE
        self.worth = dollars(path[0], market)
        self.outcome = None      # "refused", "missed", "finished" or "broken"
        self.gap = None          # which gap this trip is for

    def run(self, now, market, rules, fee):
        """Do everything that is due. The prices in market did not change since the last call."""
        while self.outcome is None and self.due <= now:
            if self.leg < len(self.limits):
                self.trade(market, rules, fee)
                self.due += self.delay
            elif self.go_home(market, rules, fee):
                self.due += self.delay
            else:
                self.due += max(self.delay, 0.01)   # nobody wants more right now, so look again later

    def trade(self, market, rules, fee):
        source, target = self.path[self.leg], self.path[self.leg + 1]
        result = fill(source, target, self.amount, market, rules, fee, self.limits[self.leg])
        used, received = result or (0.0, 0.0)
        if self.leg == 0:
            if used == 0:
                self.outcome = "refused" if result is None else "missed"   # nothing happened, nothing lost
                return
            self.cash = -used
        elif self.amount - used > 1e-9 * self.amount:
            self.stuck[source] = self.stuck.get(source, 0.0) + self.amount - used
        self.amount = received
        self.leg += 1
        if self.leg == len(self.limits):
            self.cash += received
        elif received == 0:
            self.leg = len(self.limits)   # the loop is broken
        if self.leg == len(self.limits):
            self.planned = self.dust_only(market, rules)

    def dust_only(self, market, rules):
        """True if all trades filled and only crumbs from rounding are left."""
        ways = {name: self.way_home(name, market) for name in self.stuck}
        return all(ways[name] and fill(name, ways[name], amount, market, rules, 0) is None
                   for name, amount in self.stuck.items())

    def way_home(self, name, market):
        """The currency to sell name for: our own, or else one that can be sold for our own."""
        home = self.path[0]
        if price_of(name, home, market):
            return home
        return next((middle for middle in HOMES if middle != name and price_of(name, middle, market)
                     and price_of(middle, home, market)), None)

    def go_home(self, market, rules, fee):
        """Sell what we are stuck with at today's price. Returns False if nothing could be sold."""
        moved = False
        for name in list(self.stuck):
            amount = self.stuck[name]   # read now, because selling another one may have added to it
            target = self.way_home(name, market)
            if target is None:
                del self.stuck[name]   # no way to sell it, so count it as lost
                moved = True
                continue
            quote = market.get((name, target)) or market[(target, name)]
            if self.sold_at.get(name) is quote and self.due < self.deadline:
                continue   # we already took all that this quote offered
            result = fill(name, target, amount, market, rules, fee)
            if result is None or self.due >= self.deadline:
                # Too small to sell, or out of patience: count it at its price.
                price, _, selling = price_of(name, target, market)
                used, received = amount, amount * (price if selling else 1 / price) * (1 - fee)
            else:
                used, received = result
            self.sold_at[name] = quote
            del self.stuck[name]
            if amount - used > 1e-9 * amount:
                self.stuck[name] = amount - used
            if target == self.path[0]:
                self.cash += received
            else:
                self.stuck[target] = self.stuck.get(target, 0.0) + received
            moved = True
        if not self.stuck:
            self.outcome = "finished" if self.planned else "broken"
        return moved

    def profit(self):
        return self.cash * self.worth


class PaperTrader:
    """Sends one trip per delay around each gap that promises enough.

    limits are the settings of the Guard of each account, see risk.py. here is
    the measured delay of this computer, which gets an account of its own.
    """

    def __init__(self, fee, rules=None, budget=BUDGET, least=LEAST, here=None, **limits):
        self.fee = fee
        self.rules = rules or {}
        self.budget = budget
        self.least = least
        self.here = here
        self.delays = DELAYS + [here] if here is not None else DELAYS
        self.open = False       # is there a gap worth trading right now?
        self.opened = []        # (when, path, dollars promised) of each such gap
        self.trips = []
        self.done = {delay: [] for delay in self.delays}
        self.guards = {delay: Guard(**limits) for delay in self.delays}

    def look(self, now, loops, market, tradable=True):
        """loops: (weight, path) of loops that pay. Trade the one that promises the most dollars."""
        best = (0.0, None, 0.0)
        for weight, path in loops:
            path = start_at_home(path)
            start = most_in(path, market, self.fee, self.budget)
            if start is not None:
                best = max(best, (start * math.expm1(-weight) * dollars(path[0], market), path, start))
        promise, path, start = best
        if promise < self.least or path is None:
            self.open = False
            return
        if not self.open and tradable:
            self.opened.append((time.time(), path, promise))
            for delay in self.delays:
                if self.guards[delay].allows(sum(trip.delay == delay for trip in self.trips)):
                    trip = Trip(delay, path, start, now, market)
                    trip.gap = len(self.opened) - 1
                    self.trips.append(trip)
            self.settle(now, market)
        self.open = True

    def settle(self, now, market):
        """Carry out the orders that arrived by now, at the prices that were true until now."""
        if not self.trips:
            return
        for trip in self.trips:
            trip.run(now, market, self.rules, self.fee)
            if trip.outcome:
                self.done[trip.delay].append(trip)
                self.guards[trip.delay].ended(trip.profit())
        self.trips = [trip for trip in self.trips if trip.outcome is None]

    def forget(self):
        """The connection broke, so nobody knows how these trips would have ended."""
        self.trips = []
        self.open = False

    def results(self):
        """One row per delay: how many trips ended how, and the dollars."""
        rows = []
        for delay, trips in self.done.items():
            row = {"delay": delay, "here": delay == self.here, "dollars": sum(trip.profit() for trip in trips)}
            for name in ("finished", "broken", "missed", "refused"):
                row[name] = sum(trip.outcome == name for trip in trips)
            rows.append(row)
        return rows

    def summary(self):
        promised = [promise for _, _, promise in self.opened]
        text = [f"Gaps worth at least ${self.least:g} (with at most ${self.budget:g}): {len(promised)}"]
        if promised:
            text[0] += f", promising ${sum(promised):.2f} in total and ${max(promised):.2f} at best"
        for row in self.results():
            delay, trips = row["delay"], self.done[row["delay"]]
            if trips:
                text.append(f"Trading them, {delay * 1000:.0f} ms per order{' (from here)' if row['here'] else ''}: "
                            f"{row['finished']} finished, {row['broken']} broken off halfway, "
                            f"{row['missed']} missed, {row['refused']} refused as too small, "
                            f"result {row['dollars']:+.4f} dollars")
                worst = min(trips, key=lambda trip: trip.profit())
                if worst.profit() < 0:
                    text.append(f"    worst one: {worst.profit():+.4f} dollars, {'>'.join(worst.path)}")
            guard = self.guards[delay]
            if guard.halted:
                text.append(f"    stopped: {guard.halted}. {guard.refused} later gaps were left alone")
        return text
