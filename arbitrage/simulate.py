"""A made-up forex market for the demo screen. The same every time it runs."""

import random

STEPS = 60

# Rough dollar value of one unit. Only used as a starting point.
DOLLARS = {"USD": 1, "EUR": 1.0722, "GBP": 1.2543, "JPY": 1 / 149.25,
           "CHF": 1.1180, "AUD": 0.6522, "NZD": 0.6010, "CAD": 0.7335}

PAIRS = ["USD/JPY", "EUR/USD", "GBP/USD", "EUR/JPY", "NZD/USD", "USD/CHF", "GBP/JPY", "EUR/GBP",
         "GBP/NZD", "AUD/USD", "USD/CAD", "EUR/AUD", "GBP/CHF", "AUD/JPY", "AUD/CAD", "CHF/JPY"]

HALF_SPREAD = 0.00004

# Planted mispricing: these pairs drift slightly in the last step, which opens
# the loop USD -> EUR -> GBP -> NZD -> USD.
NUDGE = {"EUR/USD": -0.0007, "EUR/GBP": 0.0007, "GBP/NZD": 0.0007, "NZD/USD": 0.0007}


def make_forex():
    dice = random.Random(12)
    values = {name: [start] for name, start in DOLLARS.items()}
    for name in DOLLARS:
        trend = dice.uniform(-0.0002, 0.0002)
        for _ in range(STEPS - 1):
            move = 0 if name == "USD" else dice.gauss(trend, 0.0009)
            values[name].append(values[name][-1] * (1 + move))

    quotes = []
    for pair in PAIRS:
        base, other = pair.split("/")
        close = [a / b for a, b in zip(values[base], values[other])]
        close[-1] *= 1 + NUDGE.get(pair, 0)
        busy = 1
        volume = []
        for _ in range(STEPS):
            busy = min(4, max(0.15, busy * dice.uniform(0.6, 1.65)))   # quiet and busy spells
            volume.append(round(busy * dice.uniform(3, 9) * 1_000_000))
        digits = 3 if other == "JPY" else 5
        quotes.append({
            "base": base, "quote": other,
            "bid": round(close[-1] * (1 - HALF_SPREAD), digits),
            "ask": round(close[-1] * (1 + HALF_SPREAD), digits),
            "bid_size": dice.randrange(100, 900) * 1000, "ask_size": dice.randrange(100, 900) * 1000,
            "open": close[0], "high": max(close), "low": min(close),
            "history": {"close": close, "volume": volume}})
    return quotes
