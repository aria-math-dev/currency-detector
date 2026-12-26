"""python main.py scan [--source all|binance|forex|india] [--fee 0.001] [--depth]
python main.py build
python main.py serve [--host 127.0.0.1] [--port 8000] [--certificate cert.pem --key key.pem]
python main.py record [--minutes 5]
python main.py page
python main.py watch [--fee 0.0002] [--minutes 5] [--budget 1000] [--least 0.01]
                     [--max-loss 5] [--file logs/gaps.csv] [--prices logs/prices.txt]
python main.py delay
python main.py sample [--minutes 5] [--folder evidence]
python main.py evidence [--folder evidence]
python main.py history [--days 30]
python main.py log [--days 7] [--every 60] [--fee 0.001] [--file logs/prices.csv]
python main.py study [--file logs/prices.csv]"""

import argparse
import os
import subprocess
import sys

from arbitrage.api import DEFAULT_FEE, make_server, password_from_environment, scan
from arbitrage.depth import best_amount, fetch_trades
from arbitrage import engine, evidence
from arbitrage.history import add_up, history
from arbitrage.logger import log_prices
from arbitrage.page import saved_page
from arbitrage.paper import BUDGET, LEAST, fetch_rules
from arbitrage.rates import SOURCES, RatesUnavailable, fetch_binance, get_quotes, measure_delay
from arbitrage.record import record
from arbitrage.stream import PriceStream
from arbitrage.study import length_of, lifetime_text, read_log, save_study, study
from arbitrage.watch import watch


def write_page():
    with open("docs/index.html", "w", encoding="utf-8") as file:
        file.write(saved_page())


def main():
    parser = argparse.ArgumentParser(description="Currency arbitrage detector")
    commands = parser.add_subparsers(dest="command", required=True)
    scan_command = commands.add_parser("scan", help="scan once and print loops")
    scan_command.add_argument("--source", choices=SOURCES, default="all")
    scan_command.add_argument("--fee", type=float, default=DEFAULT_FEE)
    scan_command.add_argument("--depth", action="store_true",
                              help="use several price levels (Binance only)")
    serve_command = commands.add_parser("serve", help="start the REST API")
    serve_command.add_argument("--host", default="127.0.0.1")
    serve_command.add_argument("--port", type=int, default=8000)
    serve_command.add_argument("--certificate", help="PEM file, turns on HTTPS")
    serve_command.add_argument("--key", help="PEM file that belongs to the certificate")
    commands.add_parser("build", help="compile the C++ engine (needs g++)")
    commands.add_parser("page", help="write docs/index.html from the recording")
    record_command = commands.add_parser("record", help="record real prices for the page (needs build)")
    record_command.add_argument("--minutes", type=float, default=5)
    watch_command = commands.add_parser("watch", help="time every gap, price by price (needs build)")
    watch_command.add_argument("--fee", type=float, default=0.0002)
    watch_command.add_argument("--minutes", type=float, default=5)
    watch_command.add_argument("--budget", type=float, default=BUDGET, help="most dollars in one pretend trade")
    watch_command.add_argument("--least", type=float, default=LEAST,
                               help="dollars a gap must promise before it is traded")
    watch_command.add_argument("--max-loss", type=float, default=5, help="dollars lost before trading stops")
    watch_command.add_argument("--max-losses", type=int, default=20, help="losing trades in a row before it stops")
    watch_command.add_argument("--file", help="also add each gap to this CSV file")
    watch_command.add_argument("--prices", help="also save every price, for the speed test")
    commands.add_parser("delay", help="how late an order from this computer reaches Binance")
    for name, about in (("sample", "add five minutes to the evidence"), ("evidence", "say what the samples prove")):
        command = commands.add_parser(name, help=about)
        command.add_argument("--folder", default="evidence")
        if name == "sample":
            command.add_argument("--minutes", type=float, default=5)
    history_command = commands.add_parser("history", help="look for loops in weeks of real trades (needs build)")
    history_command.add_argument("--days", type=int, default=30)
    history_command.add_argument("--longest", type=int, default=3, choices=[3, 4, 5], help="most trades in a loop")
    log_command = commands.add_parser("log", help="record live scans to a CSV file")
    log_command.add_argument("--days", type=float, default=7)
    log_command.add_argument("--every", type=float, default=60, help="seconds between scans")
    log_command.add_argument("--fee", type=float, default=DEFAULT_FEE)
    log_command.add_argument("--file", default="logs/prices.csv")
    study_command = commands.add_parser("study", help="turn a log into results on the screen")
    study_command.add_argument("--file", default="logs/prices.csv")
    options = parser.parse_args()

    if options.command == "serve":
        try:
            server = make_server(options.host, options.port, password_from_environment(), options.certificate,
                                 options.key)
        except (ValueError, OSError) as error:   # OSError: the port is taken, or a file is missing
            sys.exit(f"Error: {error}")
        print(f"Open http{'s' if options.certificate else ''}://{options.host}:{options.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.server_close()
        return

    if options.command == "build":
        try:
            engine.build()
        except (RuntimeError, subprocess.CalledProcessError) as error:
            sys.exit(f"Error: {error}")
        print("Built the C++ engine" if engine.load() else "Built, but this Python cannot load it")
        return

    if options.command == "page":
        write_page()
        print("Wrote docs/index.html")
        return

    if options.command in ("watch", "record", "sample", "history") and engine.library is None:
        sys.exit("Error: this needs the C++ engine. Run: python main.py build")

    if options.command == "record":
        try:
            watcher = record(options.minutes * 60)
        except (ValueError, RatesUnavailable) as error:
            sys.exit(f"Error: {error}")
        write_page()
        print("\n".join(watcher.summary([])))
        print("Wrote data/recording.json and docs/index.html")
        return

    if options.command == "history":
        try:
            result = history(options.days, longest=options.longest)
        except RatesUnavailable as error:
            sys.exit(f"Error: {error}")
        for row in add_up(result):
            print(f"fee {row['fee'] * 100:g}%: a loop paid in {row['open']:,.0f} seconds ({row['share']:.4f}%). "
                  + (f"Tried a second later {row['tried']:,} times: {row['won']:.1f}% won, "
                     f"{row['average']:+.4f}% on average" if row["tried"] else "Never could be tried a second later")
                  + (f" ({row['late']:.1f}% had to wait for a pair to trade, the others made {row['on_time']:+.4f}%)"
                     if row["late"] and row["on_time"] is not None else "")
                  + (f" [{row['slow']:.1f}% waited over 10 s, the others made {row['within_10']:+.4f}%]"
                     if row["slow"] and row["within_10"] is not None else ""))
        for row in result.get("waiting", []):
            print(f"waiting, {row['account'][0]}:")
            for name, place in row["places"].items():
                placed, filled, finished, won, amount, dollars = place["total"]
                print(f"  waiting {name}: {filled:,.0f} filled, " + (f"{won / finished * 100:.1f}% of {finished:,.0f} loops "
                      f"won, {amount / finished:+.4f}% on average, {place['good_days']} good days, {dollars:+,.0f} dollars" if finished else "none finished"))
            best = row["chosen"]
            if best and best["after"][2]:
                before, after = best["before"], best["after"]
                print(f"  waiting, best before: {best['place']} in {', '.join(best['pairs'])}: {before[4] / before[2]:+.4f}% on "
                      f"average, then {after[4] / after[2]:+.4f}% ({after[2]:,.0f} loops, {best['good_days']} of {best['days']} "
                      f"days good, {after[5]:+,.2f} dollars)")
        if options.longest == 3:
            write_page()
        return

    if options.command == "delay":
        try:
            print(f"An order from here would reach Binance {measure_delay() * 1000:.0f} ms after the price it answers.")
        except RatesUnavailable as error:
            sys.exit(f"Error: {error}")
        return

    if options.command in ("sample", "evidence"):
        try:
            if options.command == "sample":
                print("\n".join(evidence.sample(options.minutes * 60, options.folder)))
                return
            text = evidence.conclude(options.folder)
        except (OSError, ValueError, RatesUnavailable) as error:
            sys.exit(f"Error: {error}")
        with open(os.path.join(options.folder, "README.md"), "w", encoding="utf-8") as file:
            file.write(text)
        print(text)
        return

    if options.command == "watch":
        try:
            print("Watching every price. Ctrl+C stops early. A file named STOP stops the pretend trading.")
            rules = fetch_rules(fetch_binance())
            _, summary = watch(PriceStream(), options.fee, options.minutes * 60, options.file, rules, options.prices,
                               budget=options.budget, least=options.least, here=measure_delay(),
                               max_loss=options.max_loss, max_in_a_row=options.max_losses)
        except (ValueError, RatesUnavailable) as error:
            sys.exit(f"Error: {error}")
        print("\n".join(summary))
        return

    if options.command == "log":
        if options.every < 5:
            sys.exit("Error: --every must be at least 5 seconds")
        try:
            log_prices(options.file, options.fee, options.every, options.days)
        except KeyboardInterrupt:
            print("Stopped. Run the same command to continue.")
        except ValueError as error:
            sys.exit(f"Error: {error}")
        return

    if options.command == "study":
        try:
            result = study(read_log(options.file))
        except (OSError, ValueError, KeyError) as error:
            sys.exit(f"Error: {error}")
        save_study(result)
        write_page()
        print(f"{result['scans']} scans over {length_of(result)}, {result['failed']} failed")
        for fee, part in result["fees"]:
            print(f"  a loop pays at {fee:g}% per trade: {part}% of scans")
        print(f"  highest fee any loop could survive: {result['highest_fee']:g}%")
        if result["rechecked"]:
            print(f"  loops still paying a second later, before fees: {result['still_there']:g}%")
        if result["lifetimes"]:
            print(f"  a loop stays the best one for {lifetime_text(result)} (median)")
        print("Saved to data/study.json and docs/index.html")
        return

    if options.depth and options.source != "binance":
        sys.exit("Error: --depth needs --source binance")
    try:
        quotes = get_quotes(options.source)
        result = scan(quotes, options.fee)
        for loop in result["loops"]:
            if options.depth:
                loop["depth"] = best_amount(fetch_trades(loop["path"], quotes), options.fee)
    except (ValueError, RatesUnavailable) as error:
        sys.exit(f"Error: {error}")

    print(f"{result['quotes_scanned']} quotes, fee {options.fee * 100:g}% per trade")
    if not result["found"]:
        print("No arbitrage after costs.")
    for loop in result["loops"]:
        print(f"{loop['profit_percent']:+.4f}%  {' -> '.join(loop['path'])}")
        if loop["max_start"] is None:
            print("          order sizes unknown")
        else:
            print(f"          at most {loop['max_start']:.6g} {loop['currency']} in, "
                  f"{loop['max_profit']:.6g} {loop['currency']} profit "
                  f"(limited by {loop['limited_by']})")
        if "depth" in loop:
            amount, profit = loop["depth"]
            print(f"          using deeper prices: {amount:.6g} {loop['currency']} in, "
                  f"{profit:.6g} {loop['currency']} profit")


if __name__ == "__main__":
    main()
