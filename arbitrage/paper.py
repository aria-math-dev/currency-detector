"""Pretend trades: what a loop would really have paid.

A gap on the screen is not money yet. Orders arrive late, the exchange rounds
sizes down to fixed steps, and it refuses orders below a minimum.
"""

import json
import math
import urllib.request
from urllib.parse import quote as url_text

from arbitrage.rates import RatesUnavailable

RULES_URL = "https://data-api.binance.vision/api/v3/exchangeInfo?symbols="
NO_RULES = {"step": 0, "min_size": 0, "min_value": 0}

BUDGET = 1000                   # dollars at most in one pretend trade
DELAYS = [0, 0.05, 0.2, 1]      # seconds between seeing a gap and trading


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


def run_loop(path, start, market, rules, fee):
    """Trade start units through the loop at the prices in market, (base, quote) -> quote.

    Returns the profit in the first currency, or None if an order is too small
    for the exchange. What rounding or a small order book leaves behind is not
    lost: it still counts for what it cost.
    """
    amount = start
    growth = 1.0      # what 1 starting unit has become so far
    leftover = 0.0    # in the first currency
    for source, target in zip(path, path[1:]):
        if (source, target) in market:
            pair = (source, target)
            quote, rule = market[pair], rules.get(pair, NO_RULES)
            size = round_down(min(amount, quote["bid_size"]), rule["step"])
            value = size * quote["bid"]
            used, received, rate = size, value, quote["bid"]
        else:
            pair = (target, source)
            quote, rule = market[pair], rules.get(pair, NO_RULES)
            size = round_down(min(amount / quote["ask"], quote["ask_size"]), rule["step"])
            value = size * quote["ask"]
            used, received, rate = value, size, 1 / quote["ask"]
        if size <= 0 or size < rule["min_size"] or value < rule["min_value"]:
            return None
        leftover += (amount - used) / growth
        amount = received * (1 - fee)
        growth *= rate * (1 - fee)
    return amount + leftover - start


def dollars(name, market):
    """What one unit is worth in USDT, or None if there is no such pair."""
    if name == "USDT":
        return 1.0
    if (name, "USDT") in market:
        return market[(name, "USDT")]["bid"]
    if ("USDT", name) in market:
        return 1 / market[("USDT", name)]["ask"]
    return None


def most_in(path, market, fee):
    """The most the best prices accept at the start of the loop, and at most BUDGET dollars."""
    worth = dollars(path[0], market)
    if worth is None:
        return None
    most = BUDGET / worth
    growth = 1.0
    for source, target in zip(path, path[1:]):
        if (source, target) in market:
            quote = market[(source, target)]
            most = min(most, quote["bid_size"] / growth)
            growth *= quote["bid"] * (1 - fee)
        else:
            quote = market[(target, source)]
            most = min(most, quote["ask_size"] * quote["ask"] / growth)
            growth *= (1 - fee) / quote["ask"]
    return most


class PaperTrader:
    """Trades each new gap once per delay, all trades of the loop at the same moment."""

    def __init__(self, fee, rules=None):
        self.fee = fee
        self.rules = rules or {}
        self.waiting = []                                # (when, delay, path, start)
        self.results = {delay: [] for delay in DELAYS}   # dollars, or None if refused

    def gap_opened(self, now, path, market):
        start = most_in(path, market, self.fee)
        if start is None:
            return
        self.waiting += [(now + delay, delay, path, start) for delay in DELAYS]
        self.settle(now, market)

    def settle(self, now, market):
        """Trade everything that is due, at the prices that are true right now."""
        due = [order for order in self.waiting if order[0] <= now]
        if not due:
            return
        self.waiting = [order for order in self.waiting if order[0] > now]
        for _, delay, path, start in due:
            profit = run_loop(path, start, market, self.rules, self.fee)
            if profit is not None:
                profit *= dollars(path[0], market)
            self.results[delay].append(profit)

    def forget(self):
        """The connection broke, so the prices these orders would get are unknown."""
        self.waiting = []

    def summary(self):
        text = []
        for delay, results in self.results.items():
            if not results:
                continue
            filled = [profit for profit in results if profit is not None]
            text.append(f"Pretend trades {delay * 1000:.0f} ms after a gap opens: {len(results)} sent, "
                        f"{len(results) - len(filled)} refused as too small, "
                        f"{sum(profit > 0 for profit in filled)} made money, total {sum(filled):+.4f} dollars")
        return text
