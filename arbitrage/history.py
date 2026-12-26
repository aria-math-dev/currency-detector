"""Looks for loops in weeks of real trades that Binance publishes.

    python main.py history --days 30      writes data/history.json (needs build)

Binance does not publish old order books, but it does publish every trade, and
says who was in a hurry. If the seller was, the trade happened at the bid. If
the buyer was, it happened at the ask. So a loop pays in some second if all
three of its trades really happened in that second, at prices that multiply to
more than 1.

This finds too many loops rather than too few: prices can move within one
second, so the three prices may never have been there at the same moment. The
second question is the fairer one: what if you had tried the same loop one
second later?

It also replays a trader who does not hurry: one order names a price and waits.
It counts as filled only if somebody really traded past that price. The other
two trades then take the prices that the next people in a hurry really got.
"""

import ctypes
import io
import json
import math
import os
import urllib.error
import zipfile
from array import array
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from arbitrage import engine
from arbitrage.rates import DATA_FOLDER, RatesUnavailable, ask, fetch_binance

TRADES_URL = "https://data.binance.vision/data/spot/daily/aggTrades/{0}/{0}-aggTrades-{1}.zip"
HISTORY_FILE = os.path.join(DATA_FOLDER, "history.json")
FEES = [0, 0.0001, 0.0002, 0.0005, 0.00075, 0.001]
# what the C++ code counts for each fee
COUNTS = ("open", "tried", "won", "sum", "late", "late_sum", "slow", "slow_sum")
# (name, fee of the order that waits, fee of the two in a hurry). Binance's price list, December 2026
WAITING = [("Free trading", 0, 0), ("Free to wait", 0, 0.0002),
           ("Largest Binance accounts", 0.0000825, 0.0001725), ("Ordinary account paying in BNB", 0.00075, 0.00075),
           ("Ordinary account", 0.001, 0.001)]
# where the order waits: (name in the result, place for the C++ code, profit asked for after all fees)
PLACES = [("last", 0, 0), ("first", 1, 0)] + [(f"own {margin:g}", 2, margin) for margin in
                                              (0.0002, 0.0005, 0.001, 0.002, 0.005)]
DAY = 86400


def read_trades(lines, midnight):
    """What people in a hurry got, one place per second, NAN if nobody traded: the log rate of selling and
    of buying, the last in that second and the worst, how much money (in the quote currency) the worst ones were
    about, the step in which the price moves, and the number of trades."""
    selling, buying, lowest, highest = (array("d", [math.nan]) * DAY for _ in range(4))
    sold, bought = array("d", [0]) * DAY, array("d", [0]) * DAY
    count, step = 0, 0
    for line in lines:
        # number, price, amount, first trade, last trade, time, buyer was waiting, best price
        parts = line.split(b",")
        if not parts[0].isdigit():
            continue   # some files start with the names of the columns
        when = int(parts[5])
        second = when // (1_000_000 if when > 10 ** 14 else 1000) - midnight   # microseconds since 2025
        if 0 <= second < DAY:
            count += 1
            if parts[6][:1] in b"Tt":     # the buyer was waiting, so the seller took the bid
                price = selling[second] = float(parts[1])
                if not lowest[second] <= price:
                    lowest[second], sold[second] = price, price * float(parts[2])
            else:
                price = buying[second] = float(parts[1])
                if not highest[second] >= price:
                    highest[second], bought[second] = price, price * float(parts[2])
    for prices in (lowest, highest):         # all prices are multiples of the step. Too few prices make it too large,
        for price in prices:                 # and that only makes an order harder to fill
            if price == price:
                step = math.gcd(step, round(price * 1e8))
    for second in range(DAY):
        selling[second], lowest[second] = math.log(selling[second]), math.log(lowest[second])
        buying[second], highest[second] = -math.log(buying[second]), -math.log(highest[second])
    return selling, buying, lowest, highest, sold, bought, step / 1e8, count


def fetch_day(symbol, date):
    """One pair on one day, or None if it was not traded then."""
    midnight = int(datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
    for attempt in range(3):
        try:
            with ask(TRADES_URL.format(symbol, date)) as response:
                packed = zipfile.ZipFile(io.BytesIO(response.read()))
            with packed.open(packed.namelist()[0]) as lines:
                return read_trades(lines, midnight)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            problem = error
        except (OSError, zipfile.BadZipFile) as error:
            problem = error
    raise RatesUnavailable(f"Could not get the trades of {symbol} on {date}: {problem}")


def dollar_values(day):
    """{currency: dollars}, from the middle one of the day's prices against USDT."""
    values = {"USDT": 1}
    for (base, quote), (selling, *_) in day.items():
        prices = sorted(price for price in selling if price == price)
        if prices and quote == "USDT":
            values[base] = math.exp(prices[len(prices) // 2])
        elif prices and base == "USDT":
            values[quote] = math.exp(-prices[len(prices) // 2])
    return values


def line_up(day):
    """The day as the C++ code wants it. Trade 2i sells pair i, trade 2i + 1 buys it."""
    names, sources, targets, seconds = {}, [], [], 0
    gains, worst, amounts, steps = (array("d") for _ in range(4))
    value = dollar_values(day)
    for (base, quote), (selling, buying, lowest, highest, sold, bought, step, _) in day.items():
        a, b = (names.setdefault(name, len(names)) for name in (base, quote))
        sources += [a, b]
        targets += [b, a]
        gains += selling + buying
        worst += lowest + highest
        amounts.extend(amount * value.get(quote, 0) for amounts_of_side in (sold, bought) for amount in amounts_of_side)
        steps.extend((step, step))
        seconds = len(selling)
    count = len(sources)
    return (len(names), count, (ctypes.c_int * count)(*sources), (ctypes.c_int * count)(*targets), seconds,
            *((ctypes.c_double * len(row)).from_buffer(row) for row in (gains, worst, amounts, steps)))


def look_through(day, fees=FEES, longest=3):
    """What one day says. day: {(base, quote): what read_trades returns}, all lists equally long."""
    *market, gains, _, _, _ = line_up(day)
    levels = len(fees)
    results = (ctypes.c_double * (len(COUNTS) * levels))()
    highest, loops = ctypes.c_double(), ctypes.c_int()
    checked = engine.library.history_day(*market, gains, longest, levels, (ctypes.c_double * levels)(*fees),
                                         results, ctypes.byref(highest), ctypes.byref(loops))
    return {"checked": checked, "loops": loops.value, "trades": sum(pair[-1] for pair in day.values()),
            "highest_fee": -math.expm1(-highest.value) if checked else 0,
            "levels": [dict(zip(COUNTS, results[len(COUNTS) * i:len(COUNTS) * (i + 1)])) for i in range(levels)]}


def wait_through(day, accounts=WAITING, places=PLACES):
    """The same day with one waiting order in each loop. Returns {pair: [placed, filled, finished, won, sum, dollars]}
    for each account and each place where the order can wait."""
    market = line_up(day)
    count = market[1]
    waiters = [(waiting, hurry, place, math.log1p(margin)) for _, waiting, hurry in accounts for _, place, margin in places]
    numbers = [number for waiter in waiters for number in waiter]
    results = (ctypes.c_double * (6 * count * len(waiters)))()
    workers = os.cpu_count() or 1

    def work(first):
        engine.library.waiting_day(*market, len(waiters), (ctypes.c_double * len(numbers))(*numbers), first, workers,
                                   results)

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(work, range(workers)))
    answers = []
    for i in range(len(accounts)):
        answers.append({})
        for j, (name, _, _) in enumerate(places):
            start = 6 * count * (i * len(places) + j)
            found = {}
            for k, (base, quote) in enumerate(day):
                sell, buy = (results[start + 6 * trade:start + 6 * trade + 6] for trade in (2 * k, 2 * k + 1))
                if sell[0] + buy[0]:
                    found[base + quote] = [a + b for a, b in zip(sell, buy)]
            answers[-1][name] = found
    return answers


def total(rows):
    """Add up rows of [placed, filled, finished, won, sum, dollars]."""
    return [sum(column) for column in zip(*rows)] or [0] * 6


def choose(days, least=30):
    """Would picking the best rule and the best pairs have helped? Picks on the first half of the days, and judges on
    the second, both in dollars. days: what wait_through says about one account, one per day."""
    def by_pair(part, name):
        found = {}
        for day in part:
            for pair, row in day[name].items():
                found.setdefault(pair, []).append(row)
        return {pair: total(rows) for pair, rows in found.items()}

    half, best = len(days) // 2, None
    for name in (days[0] if days else {}):
        before = by_pair(days[:half], name)
        picked = sorted(pair for pair, row in before.items() if row[5] > 0 and row[2] >= least)
        earned = total([before[pair] for pair in picked])
        if picked and (best is None or earned[5] > best["before"][5]):
            best = {"place": name, "pairs": picked, "before": earned}
    if best:
        after = [{pair: row for pair, row in day[best["place"]].items() if pair in best["pairs"]} for day in days[half:]]
        best["after"] = total([row for day in after for row in day.values()])
        best["good_days"], best["days"] = sum(total(day.values())[5] > 0 for day in after), len(after)
    return best


def add_up_waiting(account, days):
    """All days of one account: a row for each place where the order can wait, and what choosing well would have done."""
    places = {}
    for name in days[0]:
        daily = [total(day[name].values()) for day in days]
        places[name] = {"total": total(daily), "good_days": sum(row[4] > 0 for row in daily)}
    return {"account": list(account), "places": places, "chosen": choose(days)}


def history(days, last=None, longest=3):
    """Look through this many days, up to yesterday, and save the result."""
    pairs = [(quote["base"], quote["quote"]) for quote in fetch_binance()]
    last = last or datetime.now(timezone.utc).date() - timedelta(days=1)
    dates = [(last - timedelta(days=back)).isoformat() for back in reversed(range(days))]
    found, waited = [], []
    with ProcessPoolExecutor() as workers:
        for date in dates:
            answers = workers.map(fetch_day, [base + quote for base, quote in pairs], [date] * len(pairs))
            day = {pair: answer for pair, answer in zip(pairs, answers) if answer}
            if not day:
                print(date, "is not published yet", flush=True)
                continue
            if longest == 3:
                waited.append(wait_through(day))
            found.append({"date": date, "pairs": len(day), **look_through(day, longest=longest)})
            print(date, json.dumps(found[-1]), flush=True)
    if not found:
        raise RatesUnavailable("Binance has published none of these days")
    result = {"fees": FEES, "days": found}
    if longest == 3:
        result["waiting"] = [add_up_waiting(account, [day[i] for day in waited]) for i, account in enumerate(WAITING)]
    # Longer loops go to their own file, so the page keeps its 3-trade table.
    path = HISTORY_FILE if longest == 3 else HISTORY_FILE.replace(".json", f"_{longest}.json")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(result, file)
    return result


def load_history():
    if not os.path.exists(HISTORY_FILE):
        return None
    with open(HISTORY_FILE, encoding="utf-8") as file:
        return json.load(file)


def add_up(result):
    """One row per fee: how often a loop paid, and what trying it one second later made on average. late is the
    percent of tries that had to wait for a pair to trade, and on_time the average of the others. slow is the
    percent that waited more than 10 seconds, and within_10 the average of the others."""
    checked = sum(day["checked"] for day in result["days"])
    rows = []
    for i, fee in enumerate(result["fees"]):
        total = {name: sum(day["levels"][i].get(name, 0) for day in result["days"]) for name in COUNTS}
        tried, late, slow = total["tried"], total["late"], total["slow"]
        rows.append({"fee": fee, "open": total["open"], "share": 100 * total["open"] / checked if checked else 0,
                     "tried": int(tried), "won": 100 * total["won"] / tried if tried else None,
                     "average": total["sum"] / tried if tried else None,
                     "good_days": sum(day["levels"][i]["sum"] > 0 for day in result["days"]),
                     "late": 100 * late / tried if tried else None,
                     "on_time": (total["sum"] - total["late_sum"]) / (tried - late) if tried > late else None,
                     "slow": 100 * slow / tried if tried else None,
                     "within_10": (total["sum"] - total["slow_sum"]) / (tried - slow) if tried > slow else None})
    return rows
