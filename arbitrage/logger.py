"""Records live scans to a CSV file and summarises them."""

import csv
import os
import time
from datetime import datetime, timezone

from arbitrage.api import scan
from arbitrage.detector import break_even_fee, reprice
from arbitrage.graph import build_edges
from arbitrage.rates import RatesUnavailable, get_quotes

# gross = ignoring fees, net = after fees. recheck = same loop, prices a moment later.
COLUMNS = ["time_utc", "status", "quotes", "fee", "break_even_percent",
           "gross_percent", "gross_path", "gross_recheck_percent",
           "net_percent", "net_path", "net_recheck_percent",
           "net_max_profit", "net_currency"]
RECHECK_SECONDS = 1


def make_row(quotes, fee):
    """Scan the same quotes twice: ignoring the fee, then including it."""
    row = {"status": "ok", "quotes": len(quotes), "fee": fee}
    row["break_even_percent"] = break_even_fee(build_edges(quotes)) * 100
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


def recheck(row, source):
    """Would the loop still pay if the prices moved before we could trade?"""
    if "gross_path" not in row:
        return
    time.sleep(RECHECK_SECONDS)
    try:
        quotes = get_quotes(source)
    except RatesUnavailable:
        return   # left blank, so the report skips it
    for kind, fee in (("gross", 0), ("net", row["fee"])):
        if kind + "_path" in row:
            path = row[kind + "_path"].split(">")
            row[kind + "_recheck_percent"] = reprice(path, build_edges(quotes, fee))


def log_prices(path, fee, every_seconds, days, source="binance"):
    """Append one row per scan. Stop with Ctrl+C; running again continues the file."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    is_new = not os.path.exists(path) or os.path.getsize(path) == 0
    if not is_new:
        with open(path, newline="", encoding="utf-8") as file:
            if next(csv.reader(file)) != COLUMNS:
                raise ValueError(f"{path} has different columns; use a new --file")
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
                recheck(row, source)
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
    checked = [row for row in good if row["gross_recheck_percent"]]
    survived = [row for row in checked if float(row["gross_recheck_percent"]) > 0]
    net_checked = [row for row in good if row["net_recheck_percent"]]
    net_survived = [row for row in net_checked if float(row["net_recheck_percent"]) > 0]
    return {
        "first": good[0]["time_utc"],
        "last": good[-1]["time_utc"],
        "fees": sorted({float(row["fee"]) for row in good}),
        "scans": len(good),
        "failed": len(rows) - len(good),
        "gross_share": 100 * len(gross) / len(good),
        "net_share": 100 * len(net) / len(good),
        "highest_break_even": max(float(row["break_even_percent"]) for row in good),
        "rechecked": len(checked),
        "survived": len(survived),
        "net_rechecked": len(net_checked),
        "net_survived": len(net_survived),
        "largest_net": max((float(row["net_percent"]) for row in net), default=None),
    }
