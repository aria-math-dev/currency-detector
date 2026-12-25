"""Collects samples for days and says what they prove.

    python main.py sample       watches Binance for five minutes and adds the
                                result to evidence/runs.csv and evidence/gaps.csv
    python main.py evidence     turns those files into evidence/README.md

.github/workflows/evidence.yml runs both every half hour, on the branch "evidence".
"""

import csv
import math
import os
import statistics
from collections import OrderedDict
from datetime import datetime, timezone

from arbitrage.engine import break_even_fee
from arbitrage.graph import build_edges
from arbitrage.paper import DELAYS, REST, fetch_rules, pairs_of
from arbitrage.rates import RatesUnavailable, fetch_binance, fetch_forex, fetch_rupee, measure_delay
from arbitrage.stream import PriceStream
from arbitrage.watch import watch

FEE = 0.0001
ENOUGH = 10     # samples before an average means anything
RUN_COLUMNS = ["time_utc", "seconds", "prices", "percent_open", "gaps", "delay_here_ms",
               "best_fee_rupee_percent", "best_fee_forex_percent"]
WAYS = {"by_one": "one order after the other", "at_once": "all orders at once"}
RESULTS = [f"{way}_{delay}" for way in WAYS for delay in [f"{delay * 1000:g}" for delay in DELAYS] + ["here"]]
GAP_COLUMNS = ["time_utc", "path", "promised"] + RESULTS

# Rules a trader might choose from: the least dollars a gap must promise, and the most trades in its loop.
CHOICES = [(least, trades) for least in (0.01, 0.02, 0.05, 0.1, 0.2) for trades in (3, 4, 99)]


def add_rows(path, columns, rows):
    is_new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, columns)
        if is_new:
            writer.writeheader()
        writer.writerows(rows)


def best_fee(fetch):
    """Highest fee in percent that a loop could survive there now. Blank if there are no prices."""
    try:
        return round(break_even_fee(build_edges(fetch())) * 100, 5)
    except RatesUnavailable:
        return ""


def gap_rows(trader):
    """One row per gap: what it promised, and what it gave at each delay (blank if unknown)."""
    rows = [{"time_utc": datetime.fromtimestamp(when, timezone.utc).isoformat(timespec="milliseconds"),
             "path": ">".join(path), "promised": round(promise, 5)} for when, path, promise in trader.opened]
    for account, trips in trader.done.items():
        delay = "here" if account.delay == trader.here else f"{account.delay * 1000:g}"
        name = f"{'at_once' if account.at_once else 'by_one'}_{delay}"
        for trip in trips:
            rows[trip.gap][name] = round(trip.profit(), 5)
    return rows


def sample(seconds, folder):
    os.makedirs(folder, exist_ok=True)
    delay = measure_delay()
    rupee = best_fee(lambda: fetch_binance() + fetch_rupee())
    forex = best_fee(fetch_forex)
    watcher, summary = watch(PriceStream(), FEE, seconds, rules=fetch_rules(fetch_binance()), here=delay)
    if not watcher.watched_seconds:
        raise RatesUnavailable("Binance sent no prices during this sample")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    add_rows(os.path.join(folder, "runs.csv"), RUN_COLUMNS, [{
        "time_utc": now, "seconds": round(watcher.watched_seconds), "prices": watcher.prices,
        "percent_open": round(100 * watcher.open_seconds / watcher.watched_seconds, 2),
        "gaps": len(watcher.trader.opened), "delay_here_ms": round(delay * 1000, 1),
        "best_fee_rupee_percent": rupee, "best_fee_forex_percent": forex}])
    add_rows(os.path.join(folder, "gaps.csv"), GAP_COLUMNS, gap_rows(watcher.trader))
    return summary


def read(path):
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def total(gaps, column, least=0, trades=99):
    """(dollars, number of gaps) for the gaps that these rules would have traded."""
    chosen = [float(gap[column]) for gap in gaps
              if gap[column] and float(gap["promised"]) >= least and gap["path"].count(">") <= trades]
    return sum(chosen), len(chosen)


def best_choice(gaps, column):
    """The rules that would have earned most."""
    return max(CHOICES, key=lambda choice: total(gaps, column, *choice)[0])


def money(value):
    return f"{value:+,.2f}".replace("-", "\u2212")


def conclude(folder):
    """The text of evidence/README.md."""
    runs, gaps = read(os.path.join(folder, "runs.csv")), read(os.path.join(folder, "gaps.csv"))
    samples = [once(sample) for sample in by_sample(runs, gaps)]
    gaps = [gap for sample in samples for gap in sample]
    minutes = sum(float(run["seconds"]) for run in runs) / 60
    days = OrderedDict.fromkeys(run["time_utc"][:10] for run in runs)
    shares = sorted(float(run["percent_open"]) for run in runs)
    text = [f"# Evidence so far\n\n{len(runs)} sample{'s' * (len(runs) != 1)} on {len(days)} "
            f"day{'s' * (len(days) != 1)}, {minutes:,.0f} minutes of live Binance "
            f"prices, {sum(int(run['prices']) for run in runs):,} prices, from {runs[0]['time_utc'][:16]} to "
            f"{runs[-1]['time_utc'][:16]} UTC. This file is written by `python main.py evidence`.\n",
            f"A loop paid at a {FEE * 100:g}% fee for {shares[0]:g}% to {shares[-1]:g}% of the time, depending on the "
            f"sample (median {shares[len(shares) // 2]:g}%).\n",
            "## Could you have taken the money?\n",
            f"{len(gaps):,} gaps promised at least one cent each, "
            f"{sum(float(gap['promised']) for gap in gaps):,.2f} dollars together.\n",
            "| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |\n"
            "|---|---|---|---|---|---|"]
    delays = sorted(float(run["delay_here_ms"]) for run in runs)
    here = f"{delays[len(delays) // 2]:.0f} ms, measured from the computer that took the samples"
    names = {column: (WAYS[column[:column.rindex('_')]], here if column.endswith("here")
                      else column[column.rindex('_') + 1:] + " ms") for column in RESULTS}
    for column in RESULTS:
        dollars, count = total(gaps, column)
        text.append(f"| {' | '.join(names[column])} | {count:,} | {money(dollars)} | "
                    f"{sum(total(sample, column)[0] > 0 for sample in samples)} of {len(runs)} | "
                    f"{average(samples, column)} |")

    text.append("\n## Would better rules help?\n\nThe rules (least promise, most trades in a loop) that did best on "
                "the first half of the gaps, tried on the second half, which they had not seen:\n")
    if len(gaps) < 40:
        text.append("Not enough gaps yet to say.")
    else:
        half = len(gaps) // 2
        text.append("| Orders | Delay | Best rules in the first half | First half | Second half |\n|---|---|---|---|---|")
        for column in RESULTS:
            if column.endswith("_0"):
                continue   # nobody trades without any delay
            name = " | ".join(names[column])
            choice = best_choice(gaps[:half], column)
            first, second = total(gaps[:half], column, *choice), total(gaps[half:], column, *choice)
            if first[0] <= 0:
                text.append(f"| {name} | none of the {len(CHOICES)} rules earned anything | | |")
                continue
            longest = "any length" if choice[1] == 99 else f"up to {choice[1]} trades"
            text.append(f"| {name} | at least ${choice[0]:g}, {longest} | {money(first[0])} ({first[1]} gaps) | "
                        f"{money(second[0])} ({second[1]} gaps) |")
    text.append("\n## A trader who knows when to stay out\n\nBefore each sample it picks the rules that earned most in "
                "all samples before it. If nothing earned, it does not trade, and loses nothing.\n\n"
                "| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |\n"
                "|---|---|---|---|---|")
    for column in RESULTS:
        if not column.endswith("_0"):
            dollars, traded = careful(samples, column)
            text.append(f"| {' | '.join(names[column])} | {money(total(gaps, column)[0])} | {money(dollars)} | "
                        f"{traded} of {len(runs)} |")
    for column, name in (("best_fee_rupee_percent", "rupee and Binance together"), ("best_fee_forex_percent", "forex")):
        fees = [float(run[column]) for run in runs if run[column]]
        if fees:
            text.append(f"\nHighest fee per trade any loop could survive, {name}: {max(fees):g}% "
                        f"(median {sorted(fees)[len(fees) // 2]:g}%, {len(fees)} samples).")
    return "\n".join(text) + "\n"


def by_sample(runs, gaps):
    """The gaps of each sample. They were written in the same order as the samples."""
    samples, place = [], 0
    for run in runs:
        samples.append(gaps[place:place + int(run["gaps"])])
        place += int(run["gaps"])
    return samples


def once(sample):
    """Without gaps on a pair that was traded less than REST seconds before: that is the same offer again.

    The pretend trader does this itself now. The first samples were taken before it did.
    """
    taken, kept = {}, []
    for gap in sample:
        now = datetime.fromisoformat(gap["time_utc"]).timestamp()
        pairs = pairs_of(gap["path"].split(">"))
        if all(now - taken.get(pair, -REST) >= REST for pair in pairs):
            taken.update(dict.fromkeys(pairs, now))
            kept.append(gap)
    return kept


def average(samples, column):
    """What one sample made on average, and between what limits the true average lies (95% sure)."""
    if len(samples) < ENOUGH:
        return f"needs {ENOUGH} samples"
    results = [total(sample, column)[0] for sample in samples]
    middle = statistics.mean(results)
    width = 1.96 * statistics.stdev(results) / math.sqrt(len(results))
    return f"{money(middle)} ({money(middle - width)} to {money(middle + width)})"


def careful(samples, column):
    """(dollars, samples traded) of a trader who only uses what it could have known.

    Before each sample it picks the rules that earned most in all samples before
    it. If none of them earned anything, it stays out and loses nothing.
    """
    dollars, traded, past = 0, 0, []
    for sample in samples:
        choice = best_choice(past, column)
        if total(past, column, *choice)[0] > 0:
            earned, count = total(sample, column, *choice)
            dollars += earned
            traded += count > 0
        past = past + sample
    return dollars, traded
