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

from arbitrage.engine import Engine

COLUMNS = ["opened_utc", "seconds", "best_percent", "path", "fee", "seen_to_close"]
SMALLEST_GAIN = 1e-12


class Watcher:
    def __init__(self, fee, on_gap):
        if not 0 <= fee < 1:
            raise ValueError("fee must be at least 0 and less than 1")
        self.fee = fee
        self.on_gap = on_gap         # called with a row when a gap ends
        self.engine = None
        self.trades = []
        self.gap = None              # the gap that is open now
        self.prices = 0
        self.gaps = 0
        self.open_seconds = 0
        self.watched_seconds = 0
        self.since = None
        self.times = deque(maxlen=200_000)   # nanoseconds from price to answer

    def reset(self, quotes):
        """A new connection: load every price and start again."""
        self.end(time.monotonic(), seen=False)
        self.trades = []
        rates = []
        for quote in quotes:
            self.trades += [(quote["base"], quote["quote"]), (quote["quote"], quote["base"])]
            rates += self.rates(quote)
        self.engine = Engine(self.trades)
        self.engine.set(rates)
        self.since = time.monotonic()
        self.check(self.since, self.engine.best(1), seen=False)

    def rates(self, quote):
        return [quote["bid"] * (1 - self.fee), 1 / quote["ask"] * (1 - self.fee)]

    def on_price(self, place, quote):
        start = time.perf_counter_ns()
        sell, buy = self.rates(quote)
        first, _ = self.engine.tick(2 * place, sell)
        second, _ = self.engine.tick(2 * place + 1, buy)
        # A price can only open a loop that uses it. So the whole market needs a
        # look only if this price made a loop pay, or if one was already open.
        loops = []
        if self.gap or min(first, second) < -SMALLEST_GAIN:
            loops = self.engine.best(1)
        self.times.append(time.perf_counter_ns() - start)
        self.prices += 1
        self.check(time.monotonic(), loops, seen=True)

    def check(self, now, loops, seen):
        if not loops:
            self.end(now, seen=True)
            return
        gain = math.expm1(-self.engine.weight(loops[0])) * 100
        if self.gap is None:
            self.gap = {"start": now, "utc": datetime.now(timezone.utc), "seen": seen, "best": -1, "path": ""}
        if gain > self.gap["best"]:
            path = [self.trades[loops[0][0]][0]] + [self.trades[trade][1] for trade in loops[0]]
            self.gap.update(best=gain, path=">".join(path))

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
        if lengths:
            text.append(f"Usual (median) gap: {median(lengths) * 1000:.0f} ms, longest {max(lengths):.1f} s")
        if self.times:
            ordered = sorted(self.times)
            text.append(f"Price to answer: {ordered[len(ordered) // 2] / 1000:.1f} microseconds (median), "
                        f"{ordered[len(ordered) * 99 // 100] / 1000:.1f} (99%), Python included")
        return text


def watch(stream, fee, seconds, path=None):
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

    watcher = Watcher(fee, on_gap)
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
    watcher.end(time.monotonic(), seen=False)
    if file:
        file.close()
    return watcher, watcher.summary(lengths)
