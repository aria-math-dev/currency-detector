"""Turns market quotes into a directed graph.

Currencies are nodes. Every quote gives two edges, one per trade direction:

    sell base:  base -> quote   at rate  bid
    buy base:   quote -> base   at rate  1 / ask

Using bid and ask (not one mid price) matters: with a mid price the spread
disappears and the detector reports profit nobody could collect.

Quotes may include bid_size and ask_size: how much of the BASE currency is
available at that price. Each edge stores its limit in its own source currency.

A quote may also have a least_fee: what its own exchange charges per trade.
Then that is used instead of a lower fee, except when fees are left out.
"""

import math


class Edge:
    def __init__(self, source, target, rate, capacity=None):
        self.source = source
        self.target = target
        self.rate = rate                # units of target received per 1 source
        self.capacity = capacity        # most source we can trade, None = unknown
        self.weight = -math.log(rate)   # product > 1  <=>  sum of weights < 0


def read_price(quote, field):
    """Return quote[field] as a usable positive number, or raise ValueError."""
    value = quote.get(field)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a number")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{field} must be a positive, finite number")
    return float(value)


def read_size(quote, field):
    """Sizes are optional. A missing size means the limit is unknown."""
    if quote.get(field) is None:
        return None
    return read_price(quote, field)


def read_currency(quote, field):
    value = quote.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a currency code")
    return value.strip().upper()


def build_edges(quotes, fee=0.0):
    """Build two edges per quote. fee is a fraction per trade (0.001 = 0.1%)."""
    if not 0 <= fee < 1:
        raise ValueError("fee must be at least 0 and less than 1")

    edges = []
    for quote in quotes:
        if not isinstance(quote, dict):
            raise ValueError("each quote must be an object")
        base = read_currency(quote, "base")
        other = read_currency(quote, "quote")
        bid = read_price(quote, "bid")
        ask = read_price(quote, "ask")
        bid_size = read_size(quote, "bid_size")
        ask_size = read_size(quote, "ask_size")
        least_fee = quote.get("least_fee", 0)
        if isinstance(least_fee, bool) or not isinstance(least_fee, (int, float)) or not 0 <= least_fee < 1:
            raise ValueError("least_fee must be at least 0 and less than 1")
        if base == other:
            raise ValueError(f"{base} is quoted against itself")
        if ask < bid:
            raise ValueError(f"{base}/{other}: ask is lower than bid")

        # Buying ask_size of base costs ask_size * ask of the other currency.
        buy_capacity = None
        if ask_size is not None:
            buy_capacity = ask_size * ask

        cost = max(fee, least_fee) if fee > 0 else 0
        edges.append(Edge(base, other, bid * (1 - cost), bid_size))
        edges.append(Edge(other, base, (1 / ask) * (1 - cost), buy_capacity))
    return edges
