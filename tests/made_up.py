"""A made-up forex market with planted loops, for tests only. The app shows real prices.

The market moves: make_forex(0), make_forex(1), ... are the following ticks.
"""

import random

STEPS = 60      # ticks of history shown in the charts
MOMENTS = 40    # ticks before it starts again

# Dollar value of one unit: the European Central Bank's reference rates of
# 24 December 2026, from frankfurter.dev. Real starting points; every price
# after that is made up.
DOLLARS = {"USD": 1, "EUR": 1 / 0.93502, "GBP": 1 / 0.78278, "JPY": 1 / 161.95,
           "CHF": 1 / 0.8648, "AUD": 1 / 1.5345, "NZD": 1 / 1.8565, "CAD": 1 / 1.4364, "INR": 1 / 92.89}

PAIRS = ["USD/INR", "USD/JPY", "EUR/USD", "EUR/INR", "GBP/USD", "GBP/INR", "JPY/INR", "EUR/JPY",
         "NZD/USD", "USD/CHF", "GBP/JPY", "EUR/GBP", "GBP/NZD", "AUD/USD", "USD/CAD", "EUR/AUD",
         "GBP/CHF", "AUD/JPY", "AUD/CAD", "CHF/JPY"]

HALF_SPREAD = 0.00004

# Planted mispricings. Each opens a loop, grows, shrinks and closes again:
# (pair moves, strength at each tick)
GAPS = [
    # USD -> EUR -> GBP -> NZD -> USD
    ({"EUR/USD": -0.0007, "EUR/GBP": 0.0007, "GBP/NZD": 0.0007, "NZD/USD": 0.0007},
     {0: 1, 1: 1.1, 2: 1.2, 3: 1.1, 4: 1.3, 5: 1.2, 6: 1, 7: 1.1, 8: 0.9, 9: 0.7, 10: 0.5, 11: 0.35,
      12: 0.2, 36: 0.3, 37: 0.5, 38: 0.7, 39: 0.9, 40: 1}),
    # USD -> INR -> JPY -> AUD -> USD
    ({"USD/INR": 0.0006, "JPY/INR": -0.0006, "AUD/JPY": -0.0006, "AUD/USD": 0.0006},
     {17: 0.3, 18: 0.6, 19: 0.8, 20: 1, 21: 1.2, 22: 1.1, 23: 1.3, 24: 1.2, 25: 1, 26: 1.1, 27: 0.8,
      28: 0.6, 29: 0.35, 30: 0.2}),
]


def make_series():
    """Price and volume of every pair for the whole demo, oldest first."""
    dice = random.Random(12)
    length = STEPS + MOMENTS + 1
    values = {name: [start] for name, start in DOLLARS.items()}
    for name in DOLLARS:
        trend = dice.uniform(-0.0002, 0.0002)
        for _ in range(length - 1):
            move = 0 if name == "USD" else dice.gauss(trend, 0.0009)
            values[name].append(values[name][-1] * (1 + move))

    series = {}
    for pair in PAIRS:
        base, other = pair.split("/")
        close = [a / b for a, b in zip(values[base], values[other])]
        for moves, strength in GAPS:
            for tick, size in strength.items():
                close[STEPS - 1 + tick] *= 1 + moves.get(pair, 0) * size
        busy = 1
        volume = []
        for _ in range(length):
            busy = min(4, max(0.15, busy * dice.uniform(0.6, 1.65)))   # quiet and busy spells
            volume.append(round(busy * dice.uniform(3, 9) * 1_000_000))
        # Order sizes worth 100,000 to 900,000 dollars, in units of the base currency.
        sizes = [round(dice.randrange(100, 900) * 1000 / DOLLARS[base]) for _ in range(2)]
        series[pair] = {"close": close, "volume": volume, "sizes": sizes}
    return series


SERIES = make_series()


def make_forex(moment=0):
    quotes = []
    for pair, data in SERIES.items():
        base, other = pair.split("/")
        close = data["close"][moment:moment + STEPS]
        digits = 3 if other == "JPY" else 5
        quotes.append({
            "base": base, "quote": other,
            "bid": round(close[-1] * (1 - HALF_SPREAD), digits),
            "ask": round(close[-1] * (1 + HALF_SPREAD), digits),
            "bid_size": data["sizes"][0], "ask_size": data["sizes"][1],
            "open": close[0], "high": max(close), "low": min(close), "last": close[-2],
            "history": {"close": close, "volume": data["volume"][moment:moment + STEPS]}})
    return quotes


def make_recording():
    """In the form of data/recording.json, with the made-up market standing in for all three."""
    from arbitrage.record import pack
    ticks = [make_forex(max(0, i - STEPS)) for i in range(STEPS + MOMENTS)]
    for quotes in ticks:
        for quote in quotes:
            quote["time"] = 1798183800
    plain = [[{key: quote[key] for key in ("base", "quote", "bid", "ask")} for quote in quotes] for quotes in ticks]
    rows = [{"delay": delay, "here": delay > 0, "at_once": False, "dollars": dollars, "finished": 3, "broken": 2, "missed": 1, "refused": 0}
            for delay, dollars in ((0, 1.5), (0.01, -0.25))]
    return {"recorded": "2026-12-25T07:30:00+00:00", "every": 1.5,
            "markets": {"all": pack(ticks), "forex": pack(plain), "india": pack(plain)},
            "paper": {"fee": 0.0001, "seconds": 300, "prices": 9, "gaps": 6, "promised": 1.6, "least": 0.01,
                      "budget": 1000, "rows": rows}}
