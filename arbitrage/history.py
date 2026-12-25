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
"""

import ctypes
import io
import json
import math
import os
import urllib.error
import zipfile
from array import array
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone

from arbitrage import engine
from arbitrage.rates import DATA_FOLDER, RatesUnavailable, ask, fetch_binance

TRADES_URL = "https://data.binance.vision/data/spot/daily/aggTrades/{0}/{0}-aggTrades-{1}.zip"
HISTORY_FILE = os.path.join(DATA_FOLDER, "history.json")
FEES = [0, 0.0001, 0.0002, 0.0005, 0.00075, 0.001]
DAY = 86400


def read_trades(lines, midnight):
    """(log rate of selling, log rate of buying, number of trades): one place per second, NAN if nobody traded."""
    selling, buying, count = array("d", [math.nan]) * DAY, array("d", [math.nan]) * DAY, 0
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
                selling[second] = float(parts[1])
            else:
                buying[second] = float(parts[1])
    for second in range(DAY):
        selling[second] = math.log(selling[second])
        buying[second] = -math.log(buying[second])
    return selling, buying, count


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


def look_through(day, fees=FEES, longest=3):
    """What one day says. day: {(base, quote): (selling, buying, count)}, all lists equally long."""
    names, sources, targets, gains, seconds = {}, [], [], array("d"), 0
    for (base, quote), (selling, buying, _) in day.items():
        a, b = (names.setdefault(name, len(names)) for name in (base, quote))
        sources += [a, b]
        targets += [b, a]
        gains.extend(selling)
        gains.extend(buying)
        seconds = len(selling)
    count, levels = len(sources), len(fees)
    results = (ctypes.c_double * (4 * levels))()
    highest, loops = ctypes.c_double(), ctypes.c_int()
    checked = engine.library.history_day(
        len(names), count, (ctypes.c_int * count)(*sources), (ctypes.c_int * count)(*targets), seconds,
        (ctypes.c_double * len(gains)).from_buffer(gains), longest, levels, (ctypes.c_double * levels)(*fees),
        results, ctypes.byref(highest), ctypes.byref(loops))
    return {"checked": checked, "loops": loops.value, "trades": sum(count for _, _, count in day.values()),
            "highest_fee": -math.expm1(-highest.value) if checked else 0,
            "levels": [dict(zip(("open", "tried", "won", "sum"), results[4 * i:4 * i + 4])) for i in range(levels)]}


def history(days, last=None, longest=3):
    """Look through this many days, up to yesterday, and save the result."""
    pairs = [(quote["base"], quote["quote"]) for quote in fetch_binance()]
    last = last or datetime.now(timezone.utc).date() - timedelta(days=1)
    dates = [(last - timedelta(days=back)).isoformat() for back in reversed(range(days))]
    found = []
    with ProcessPoolExecutor() as workers:
        for date in dates:
            answers = workers.map(fetch_day, [base + quote for base, quote in pairs], [date] * len(pairs))
            day = {pair: answer for pair, answer in zip(pairs, answers) if answer}
            if not day:
                print(date, "is not published yet", flush=True)
                continue
            found.append({"date": date, "pairs": len(day), **look_through(day, longest=longest)})
            print(date, json.dumps(found[-1]), flush=True)
    if not found:
        raise RatesUnavailable("Binance has published none of these days")
    result = {"fees": FEES, "days": found}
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
    """One row per fee: how often a loop paid, and what trying it one second later made on average."""
    checked = sum(day["checked"] for day in result["days"])
    rows = []
    for i, fee in enumerate(result["fees"]):
        total = {name: sum(day["levels"][i][name] for day in result["days"]) for name in ("open", "tried", "won", "sum")}
        tried = total["tried"]
        rows.append({"fee": fee, "open": total["open"], "share": 100 * total["open"] / checked if checked else 0,
                     "tried": int(tried), "won": 100 * total["won"] / tried if tried else None,
                     "average": total["sum"] / tried if tried else None,
                     "good_days": sum(day["levels"][i]["sum"] > 0 for day in result["days"])})
    return rows
