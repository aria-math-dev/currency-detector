"""Finds the most profitable amount for a loop using several order book levels.

The best price only holds for a small amount. After that, the next price level
is used, which is worse. So profit first rises with the amount, then falls.
"""

import json
import urllib.request

from arbitrage.rates import RatesUnavailable

DEPTH_URL = "https://data-api.binance.vision/api/v3/depth?limit=100&symbol="


def trade(side, levels, amount, fee):
    """Trade amount through the levels and return how much comes out.

    Each level is (price, size), best first, with size in the base currency.
    "sell" gives base and gets quote. "buy" gives quote and gets base.
    Anything the book cannot absorb is counted as lost.
    """
    received = 0.0
    for price, size in levels:
        if side == "sell":
            used = min(amount, size)
            received += used * price
        else:
            used = min(amount, size * price)
            received += used / price
        amount -= used
        if amount <= 0:
            break
    return received * (1 - fee)


def loop_profit(trades, amount, fee):
    result = amount
    for side, levels in trades:
        result = trade(side, levels, result, fee)
    return result - amount


def best_amount(trades, fee):
    """Return (amount, profit). Profit has a single peak, so narrow in on it."""
    side, levels = trades[0]
    low = 0.0
    if side == "sell":
        high = sum(size for price, size in levels)
    else:
        high = sum(price * size for price, size in levels)
    for _ in range(200):
        left = low + (high - low) / 3
        right = high - (high - low) / 3
        if loop_profit(trades, left, fee) < loop_profit(trades, right, fee):
            low = left
        else:
            high = right
    amount = (low + high) / 2
    profit = loop_profit(trades, amount, fee)
    if profit <= 0:
        return 0.0, 0.0
    return amount, profit


def fetch_levels(symbol, book_side):
    try:
        with urllib.request.urlopen(DEPTH_URL + symbol, timeout=10) as response:
            book = json.load(response)
        return [(float(price), float(size)) for price, size in book[book_side]]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise RatesUnavailable(f"Could not get the {symbol} order book: {error}") from error


def fetch_trades(path, quotes):
    """Get the order book side needed for each trade of the loop."""
    pairs = {(quote["base"], quote["quote"]) for quote in quotes}
    trades = []
    for i in range(len(path) - 1):
        source, target = path[i], path[i + 1]
        if (source, target) in pairs:
            trades.append(("sell", fetch_levels(source + target, "bids")))
        else:
            trades.append(("buy", fetch_levels(target + source, "asks")))
    return trades
