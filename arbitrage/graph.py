"""Turns market quotes into a directed graph.

Currencies are nodes. Every quote gives two edges, one per trade direction:

    sell base:  base -> quote   at rate  bid
    buy base:   quote -> base   at rate  1 / ask

Using bid and ask (not one mid price) matters: with a mid price the spread
disappears and the detector reports profit nobody could collect.
"""

import math


class Edge:
    def __init__(self, source, target, rate):
        self.source = source
        self.target = target
        self.rate = rate                # units of target received per 1 source
        self.weight = -math.log(rate)   # product > 1  <=>  sum of weights < 0


def read_price(quote, field):
    """Return quote[field] as a usable positive number, or raise ValueError."""
    value = quote.get(field)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a number")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{field} must be a positive, finite number")
    return float(value)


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
        if base == other:
            raise ValueError(f"{base} is quoted against itself")
        if ask < bid:
            raise ValueError(f"{base}/{other}: ask is lower than bid")

        edges.append(Edge(base, other, bid * (1 - fee)))
        edges.append(Edge(other, base, (1 / ask) * (1 - fee)))
    return edges
