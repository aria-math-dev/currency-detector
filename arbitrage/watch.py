"""Follows every single price change and times how long loops stay open.

The stream pushes a price, the C++ engine answers, and this file notes when a
loop starts and stops paying. No waiting between prices.
"""

import csv
import math
import os
import time
from collections import deque
from datetime import datetime, timezone
from statistics import median

from arbitrage.engine import Market
from arbitrage.paper import PaperTrader

COLUMNS = ["opened_utc", "seconds", "best_percent", "path", "fee", "seen_to_close"]
LOOPS = 10       # how many of the best loops to compare in dollars
STEPS = 20_000   # about 0.2 ms of searching per price. Longer, and we would fall behind the market
LOOK_EVERY = 5   # seconds, the same as python main.py log --every 5


class Watcher:
    """trading: settings for the PaperTrader, such as budget and max_loss."""

    def __init__(self, fee, on_gap, rules=None, keep_prices=False, **trading):
        if not 0 <= fee < 1:
            raise ValueError("fee must be at least 0 and less than 1")
        self.fee = fee
        self.on_gap = on_gap         # called with a row when a gap ends
        self.engine = None           # the C++ code, with the newest rates
        self.fast = False
        self.trades = []
        self.gap = None              # the gap that is open now
        self.prices = 0
        self.gaps = 0
        self.open_seconds = 0
        self.watched_seconds = 0
        self.since = None
        self.trader = PaperTrader(fee, rules, **trading)
        self.market = {}             # (base, quote) -> newest quote
        # How often a loop pays if you only look now and then, to compare with the log.
        self.next_look = 0
        self.looks = 0
        self.looks_open = 0
        self.shortest_search = 99    # every loop of up to this many trades was considered, at every price
        self.busy = 0                # nanoseconds spent on prices, to see if we keep up
        self.keeping = keep_prices   # until the first lost connection, for cpp/latency.cpp
        self.kept = []               # (place, sell, buy)
        self.first = None            # the trades and rates before that
        self.first_times = deque(maxlen=200_000)   # nanoseconds until the best loop of up to 4 trades
        self.times = deque(maxlen=200_000)         # nanoseconds until the best loops of any length

    def reset(self, quotes):
        """A new connection: load every price and start again."""
        self.end(time.monotonic(), seen=False)
        self.trader.forget()
        if self.engine is not None:
            self.keeping = False   # prices were missed
        self.market = {(quote["base"], quote["quote"]): quote for quote in quotes}
        self.trades = []
        rates = []
        for quote in quotes:
            self.trades += [(quote["base"], quote["quote"]), (quote["quote"], quote["base"])]
            rates += self.rates(quote)
        self.engine = Market(self.trades, rates)
        self.fast = self.engine.listen()   # not possible if there are too many loops to list
        self.rates_now = rates
        if self.keeping:
            self.first = self.trades, list(rates)
        self.since = time.monotonic()
        self.next_look = self.since + LOOK_EVERY
        self.check(self.since, self.engine.search(LOOPS, steps=STEPS)[0], seen=False)

    def rates(self, quote):
        return [quote["bid"] * (1 - self.fee), 1 / quote["ask"] * (1 - self.fee)]

    def before_price(self, now):
        """Things that were due while the old prices were still true."""
        self.trader.settle(now, self.market)
        while now >= self.next_look:
            self.looks += 1
            self.looks_open += self.gap is not None
            self.next_look += LOOK_EVERY

    def on_price(self, place, quote):
        self.before_price(time.monotonic())
        self.market[(quote["base"], quote["quote"])] = quote
        start = time.perf_counter_ns()
        sell, buy = self.rates(quote)
        if self.fast:
            self.engine.tick(2 * place, sell)
            self.engine.tick(2 * place + 1, buy)
            self.first_times.append(time.perf_counter_ns() - start)
        else:
            self.rates_now[2 * place:2 * place + 2] = [sell, buy]
            self.engine.set(self.rates_now)
        loops, finished = self.engine.search(LOOPS, steps=STEPS)
        self.shortest_search = min(self.shortest_search, finished)
        self.times.append(time.perf_counter_ns() - start)
        self.prices += 1
        if self.keeping:
            self.kept.append((place, sell, buy))
        self.check(time.monotonic(), loops, seen=True)
        self.busy += time.perf_counter_ns() - start

    def path_of(self, trades):
        return [self.trades[trades[0]][0]] + [self.trades[trade][1] for trade in trades]

    def check(self, now, loops, seen):
        """loops: the best ones that pay right now, as (weight, trade numbers)."""
        self.trader.look(now, [(weight, self.path_of(trades)) for weight, trades in loops], self.market,
                         tradable=seen)   # a gap that was open when we connected could be hours old
        if not loops:
            self.end(now, seen=True)
            return
        gain = math.expm1(-loops[0][0]) * 100
        if self.gap is None:
            self.gap = {"start": now, "utc": datetime.now(timezone.utc), "seen": seen, "best": -1, "path": ""}
        if gain > self.gap["best"]:
            self.gap.update(best=gain, path=">".join(self.path_of(loops[0][1])))

    def end(self, now, seen):
        """Close the open gap. seen is False if we lost sight of it instead."""
        if self.since is not None and not seen:
            self.watched_seconds += now - self.since
            self.since = None
        if self.gap is None:
            return
        gap, self.gap = self.gap, None
        self.gaps += 1
        self.open_seconds += now - gap["start"]
        self.on_gap({"opened_utc": gap["utc"].isoformat(timespec="milliseconds"),
                     "seconds": round(now - gap["start"], 4), "best_percent": round(gap["best"], 6),
                     "path": gap["path"], "fee": self.fee,
                     # Only gaps seen from start to finish have a true length.
                     "seen_to_close": "yes" if seen and gap["seen"] else "no"})

    def summary(self, lengths):
        text = [f"{self.prices:,} prices in {self.watched_seconds:.0f} seconds, fee {self.fee * 100:g}% per trade"]
        if self.watched_seconds:
            text.append(f"A loop paid {100 * self.open_seconds / self.watched_seconds:.2f}% of the time, "
                        f"in {self.gaps} separate gaps")
        if self.looks:
            text.append(f"Looking only every {LOOK_EVERY} seconds would have said "
                        f"{100 * self.looks_open / self.looks:.2f}% ({self.looks} looks)")
        if lengths:
            text.append(f"Usual (median) gap: {median(lengths) * 1000:.0f} ms, longest {max(lengths):.1f} s")
        for name, times in (("best loop of up to 4 trades", self.first_times),
                            ("best loops of any length", self.times)):
            if times:
                ordered = sorted(times)
                text.append(f"Price to {name}: {ordered[len(ordered) // 2] / 1000:.1f} microseconds (median), "
                            f"{ordered[len(ordered) * 99 // 100] / 1000:.1f} (99%), Python included")
        if self.times and self.watched_seconds:
            text.append(f"Every loop of up to {self.shortest_search} trades was considered at every price. "
                        f"Busy {self.busy / self.watched_seconds / 1e7:.1f}% of the time")
        return text + self.trader.summary()

    def save_prices(self, path):
        """The market and every price that followed, in the form cpp/latency.cpp reads."""
        names = {}
        trades, rates = self.first
        for trade in trades:
            for name in trade:
                names.setdefault(name, len(names))
        with open(path, "w", encoding="utf-8") as file:
            file.write(f"{len(names)} {len(trades)} {2 * len(self.kept)}\n")
            for (source, target), rate in zip(trades, rates):
                file.write(f"{names[source]} {names[target]} {rate!r}\n")
            for place, sell, buy in self.kept:
                file.write(f"{2 * place} {sell!r}\n{2 * place + 1} {buy!r}\n")


def watch(stream, fee, seconds, path=None, rules=None, prices_path=None, **trading):
    """Run for some seconds. Prints each gap and adds it to a CSV file."""
    lengths = []
    file = writer = None
    if path:
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        is_new = not os.path.exists(path) or os.path.getsize(path) == 0
        file = open(path, "a", newline="", encoding="utf-8")
        writer = csv.DictWriter(file, COLUMNS)
        if is_new:
            writer.writeheader()

    def on_gap(row):
        if row["seen_to_close"] == "yes":
            lengths.append(row["seconds"])
        if writer:
            writer.writerow(row)
            file.flush()
        print(f"{row['opened_utc'][11:23]}  open {row['seconds'] * 1000:8.0f} ms  "
              f"up to {row['best_percent']:+.4f}%  {row['path']}")

    watcher = Watcher(fee, on_gap, rules, keep_prices=prices_path is not None, **trading)
    stream.on_connect = watcher.reset
    stream.listener = watcher.on_price
    stream.start()
    try:
        time.sleep(seconds)
    except KeyboardInterrupt:
        pass
    stream.listener = None
    stream.stop()
    time.sleep(0.2)   # let a price that is being handled finish
    now = time.monotonic()
    if watcher.since is not None:
        watcher.before_price(now)
    watcher.end(now, seen=False)
    if file:
        file.close()
    if prices_path and watcher.kept:
        watcher.save_prices(prices_path)
    return watcher, watcher.summary(lengths)
