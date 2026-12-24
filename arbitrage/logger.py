"""Records live scans to a CSV file and summarises them."""

import csv
import os
import time
from datetime import datetime, timezone

from arbitrage.api import scan
from arbitrage.rates import RatesUnavailable, get_quotes

COLUMNS = ["time_utc", "status", "quotes", "fee", "gross_percent", "gross_path",
           "net_percent", "net_path", "net_max_profit", "net_currency"]


def make_row(quotes, fee):
    """Scan the same quotes twice: ignoring the fee, then including it."""
    row = {"status": "ok", "quotes": len(quotes), "fee": fee}
    gross = scan(quotes, 0)
    if gross["found"]:
        row["gross_percent"] = gross["loops"][0]["profit_percent"]
        row["gross_path"] = ">".join(gross["loops"][0]["path"])
    net = scan(quotes, fee)
    if net["found"]:
        best = net["loops"][0]
        row["net_percent"] = best["profit_percent"]
        row["net_path"] = ">".join(best["path"])
        row["net_max_profit"] = best["max_profit"]
        row["net_currency"] = best["currency"]
    return row


def log_prices(path, fee, every_seconds, days, source="binance"):
    """Append one row per scan. Stop with Ctrl+C; running again continues the file."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    is_new = not os.path.exists(path) or os.path.getsize(path) == 0
    stop_at = time.time() + days * 24 * 60 * 60

    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, COLUMNS)
        if is_new:
            writer.writeheader()
        while time.time() < stop_at:
            started = time.time()
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            try:
                row = make_row(get_quotes(source), fee)
            except RatesUnavailable as error:
                # Keep going: one lost connection must not end a week of logging.
                row = {"status": "failed", "fee": fee}
                print(error)
            row["time_utc"] = now
            writer.writerow(row)
            file.flush()
            print(now, row["status"], "before fees:", row.get("gross_percent", "none"),
                  "after fees:", row.get("net_percent", "none"))
            time.sleep(max(0, every_seconds - (time.time() - started)))


def summarise(path):
    with open(path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    good = [row for row in rows if row["status"] == "ok"]
    if not good:
        raise ValueError("the log has no successful scans yet")
    gross = [row for row in good if row["gross_percent"]]
    net = [row for row in good if row["net_percent"]]
    return {
        "first": good[0]["time_utc"],
        "last": good[-1]["time_utc"],
        "fees": sorted({float(row["fee"]) for row in good}),
        "scans": len(good),
        "failed": len(rows) - len(good),
        "gross_share": 100 * len(gross) / len(good),
        "net_share": 100 * len(net) / len(good),
        "largest_net": max((float(row["net_percent"]) for row in net), default=None),
    }
