"""Turns a log of live scans into answers.

How often is there a loop? What fee could it survive? How long does it last?
"""

import csv
import json
import os
from datetime import datetime, timedelta
from statistics import median

STUDY_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "study.json")

FEE_LEVELS = [0, 0.01, 0.02, 0.05, 0.1]   # percent per trade
LIFETIMES = [10, 30, 60, 300]             # seconds


def read_log(path):
    with open(path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        row["time"] = datetime.fromisoformat(row["time_utc"])
    return rows


def share(part, whole):
    return round(100 * part / whole, 2) if whole else None


def loop_lifetimes(rows):
    """Seconds each loop stayed the best loop.

    A stretch only counts if we saw it both start and end. One that was already
    there at the first scan, or was cut off by a lost connection, is left out,
    because its real length is unknown.
    """
    gaps = [(b["time"] - a["time"]).total_seconds() for a, b in zip(rows, rows[1:])]
    if not gaps:
        return []
    longest_gap = 3 * median(gaps)

    lifetimes = []
    started = None   # when the current loop appeared, or None if we did not see it appear
    for before, now in zip(rows, rows[1:]):
        broken = (before["status"] != "ok" or now["status"] != "ok"
                  or (now["time"] - before["time"]).total_seconds() > longest_gap)
        if broken:
            started = None
        elif now["gross_path"] != before["gross_path"]:
            if started is not None and before["gross_path"]:
                lifetimes.append((now["time"] - started).total_seconds())
            started = now["time"]
    return lifetimes


def study(rows):
    good = [row for row in rows if row["status"] == "ok"]
    if not good:
        raise ValueError("the log has no successful scans yet")
    limits = [float(row["break_even_percent"]) for row in good]
    found = [row for row in good if row["gross_path"]]
    checked = [row for row in found if row["gross_recheck_percent"]]
    lifetimes = loop_lifetimes(rows)
    pauses = [(b["time"] - a["time"]).total_seconds() for a, b in zip(rows, rows[1:])]
    every = round(median(pauses), 1) if pauses else 0

    hours = []
    for hour in range(24):
        in_hour = [limit for row, limit in zip(good, limits) if row["time"].hour == hour]
        hours.append(round(sum(in_hour) / len(in_hour), 5) if in_hour else None)

    currencies = {}
    for row in found:
        for name in set(row["gross_path"].split(">")):
            currencies[name] = currencies.get(name, 0) + 1
    common = sorted(currencies.items(), key=lambda item: (-item[1], item[0]))[:6]

    return {
        "first": good[0]["time_utc"], "last": good[-1]["time_utc"],
        "scans": len(good), "failed": len(rows) - len(good),
        # A loop pays at a fee when its break-even fee is higher than that fee.
        "fees": [[fee, share(sum(limit > fee for limit in limits), len(good))] for fee in FEE_LEVELS],
        "highest_fee": round(max(limits), 5), "median_fee": round(median(limits), 5),
        "every": every,
        "rechecked": len(checked),
        "still_there": share(sum(float(row["gross_recheck_percent"]) > 0 for row in checked), len(checked)),
        "lifetimes": len(lifetimes),
        "median_lifetime": median(lifetimes) if lifetimes else None,
        "lasting": [[seconds, share(sum(life >= seconds for life in lifetimes), len(lifetimes))]
                    for seconds in LIFETIMES if seconds >= 2 * every],
        "hours": hours,
        "currencies": [[name, share(times, len(found))] for name, times in common],
    }


def save_study(result):
    with open(STUDY_FILE, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=1)


def load_study():
    """The saved result, or None if no log has been studied yet."""
    if not os.path.exists(STUDY_FILE):
        return None
    with open(STUDY_FILE, encoding="utf-8") as file:
        return json.load(file)


def lifetime_text(result):
    """The usual lifetime, unless the scans were too far apart to measure it."""
    if result["median_lifetime"] < 3 * result["every"]:
        return f"less than {3 * result['every']:g} s, too short for scans {result['every']:g} s apart"
    return f"{result['median_lifetime']:g} s"


def length_of(result):
    """How long the log covers, in words."""
    time = datetime.fromisoformat(result["last"]) - datetime.fromisoformat(result["first"])
    if time >= timedelta(days=2):
        return f"{time.total_seconds() / 86400:.1f} days"
    if time >= timedelta(hours=2):
        return f"{time.total_seconds() / 3600:.1f} hours"
    return f"{time.total_seconds() / 60:.0f} minutes"
