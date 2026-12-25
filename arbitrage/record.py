"""Records real prices for the public page, which has no server to fetch them.

    python main.py record      five minutes, then writes data/recording.json

The page plays the last MOMENTS ticks. The ticks before that are the history in
its small price lines. While recording, every gap on Binance is also traded on
paper, and the page shows how that went.
"""

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from arbitrage.formats import MOMENTS, STEPS
from arbitrage.paper import DELAYS, fetch_rules
from arbitrage.rates import RatesUnavailable, add_day_prices, add_history, fetch_binance, fetch_forex, fetch_india
from arbitrage.stream import PriceStream
from arbitrage.watch import Watcher

RECORDING = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "recording.json")
EVERY = 1.5         # seconds between ticks
FEE = 0.0001


def pack(ticks):
    """ticks: lists of quotes. Only pairs that are there at every tick are kept."""
    tables = [{(quote["base"], quote["quote"]): quote for quote in quotes} for quotes in ticks]
    pairs = [pair for pair in tables[0] if all(pair in table for table in tables)]
    market = {"pairs": pairs, "ticks": [
        [[quote["bid"], quote["ask"]] + [quote[size] for size in ("bid_size", "ask_size") if size in quote]
         for quote in (table[pair] for pair in pairs)] for table in tables]}
    last = [tables[-1][pair] for pair in pairs]
    if all("time" in quote for quote in last):
        market["newest"] = max(quote["time"] for quote in last)   # hours old while the market is closed
    if all("open" in quote for quote in last):
        market["day"] = [[quote["open"], quote["high"], quote["low"]] for quote in last]
    if all("history" in quote for quote in last):
        market["volume"] = [[quote["history"]["close"], quote["history"]["volume"]] for quote in last]
    return market


def unpack(market):
    """The last MOMENTS ticks, each as a list of quotes."""
    ticks = market["ticks"]
    line = [[(tick[place][0] + tick[place][1]) / 2 for tick in ticks] for place in range(len(market["pairs"]))]
    first = len(ticks) - MOMENTS
    moments = []
    for now in range(first, len(ticks)):
        quotes = []
        for place, (base, other) in enumerate(market["pairs"]):
            numbers = ticks[now][place]
            quote = {"base": base, "quote": other, "bid": numbers[0], "ask": numbers[1], "line": line[place]}
            if len(numbers) == 4:
                quote.update(bid_size=numbers[2], ask_size=numbers[3])
            if now > first:
                quote["last"] = line[place][now - 1]
            if "day" in market:
                quote.update(zip(("open", "high", "low"), market["day"][place]))
            if "volume" in market:
                close, volume = market["volume"][place]
                quote["history"] = {"close": close, "volume": volume}
            quotes.append(quote)
        moments.append(quotes)
    return moments


def load_recording():
    with open(RECORDING, encoding="utf-8") as file:
        return json.load(file)


def paper_results(watcher):
    trader = watcher.trader
    rows = []
    for delay in DELAYS:
        trips = trader.done[delay]
        rows.append({"delay": delay, "dollars": round(sum(trip.profit() for trip in trips), 4),
                     **{name: sum(trip.outcome == name for trip in trips)
                        for name in ("finished", "broken", "missed", "refused")}})
    return {"fee": watcher.fee, "seconds": round(watcher.watched_seconds), "prices": watcher.prices,
            "gaps": len(trader.opened), "promised": round(sum(trader.opened), 4),
            "least": trader.least, "budget": trader.budget, "rows": rows}


def record(seconds):
    """Follow Binance for some seconds, and the other markets too for the last part of them."""
    watcher = Watcher(FEE, lambda row: None, fetch_rules(fetch_binance()))
    stream = PriceStream()
    stream.on_connect, stream.listener = watcher.reset, watcher.on_price
    stream.start()
    sources = {}
    for name, fetch in (("forex", fetch_forex), ("india", fetch_india)):
        try:
            fetch()
            sources[name] = fetch
        except RatesUnavailable as error:
            print(f"Leaving out {name}. {error}", flush=True)
    count = STEPS + MOMENTS
    time.sleep(max(5, seconds - count * EVERY))
    ticks = {name: [] for name in ("binance", *sources)}
    began = time.monotonic()
    with ThreadPoolExecutor() as pool:
        for i in range(count):
            time.sleep(max(0, began + i * EVERY - time.monotonic()))
            quotes = stream.quotes()
            if quotes is None:
                raise RatesUnavailable("lost the Binance stream while recording")
            ticks["binance"].append(quotes)
            for name, answer in [(name, pool.submit(fetch)) for name, fetch in sources.items()]:
                ticks[name].append(answer.result())
    stream.listener = None
    stream.stop()
    time.sleep(0.2)   # let a price that is being handled finish
    watcher.before_price(time.monotonic())
    watcher.end(time.monotonic(), seen=False)
    add_history(add_day_prices(ticks["binance"][-1]))
    result = {"recorded": datetime.now(timezone.utc).isoformat(timespec="seconds"), "every": EVERY,
              "markets": {name: pack(rows) for name, rows in ticks.items()}, "paper": paper_results(watcher)}
    with open(RECORDING, "w", encoding="utf-8") as file:
        json.dump(result, file, separators=(",", ":"))
    return watcher
