"""python main.py scan [--source sample|snapshot|binance] [--fee 0.001] [--depth]
python main.py serve [--host 127.0.0.1] [--port 8000]
python main.py page
python main.py log [--days 7] [--every 60] [--fee 0.001] [--file logs/prices.csv]
python main.py report [--file logs/prices.csv]
python main.py study [--file logs/week.csv]"""

import argparse
import sys

from arbitrage.api import DEFAULT_FEE, make_server, scan
from arbitrage.depth import best_amount, fetch_trades
from arbitrage.logger import log_prices, summarise
from arbitrage.page import saved_page
from arbitrage.rates import SOURCES, RatesUnavailable, get_quotes
from arbitrage.study import length_of, read_log, save_study, study


def write_page():
    with open("docs/index.html", "w", encoding="utf-8") as file:
        file.write(saved_page())


def main():
    parser = argparse.ArgumentParser(description="Currency arbitrage detector")
    commands = parser.add_subparsers(dest="command", required=True)
    scan_command = commands.add_parser("scan", help="scan once and print loops")
    scan_command.add_argument("--source", choices=SOURCES, default="sample")
    scan_command.add_argument("--fee", type=float, default=DEFAULT_FEE)
    scan_command.add_argument("--depth", action="store_true",
                              help="use several price levels (Binance only)")
    serve_command = commands.add_parser("serve", help="start the REST API")
    serve_command.add_argument("--host", default="127.0.0.1")
    serve_command.add_argument("--port", type=int, default=8000)
    commands.add_parser("page", help="write docs/index.html from the saved prices")
    log_command = commands.add_parser("log", help="record live scans to a CSV file")
    log_command.add_argument("--days", type=float, default=7)
    log_command.add_argument("--every", type=float, default=60, help="seconds between scans")
    log_command.add_argument("--fee", type=float, default=DEFAULT_FEE)
    log_command.add_argument("--file", default="logs/prices.csv")
    report_command = commands.add_parser("report", help="summarise a log file")
    report_command.add_argument("--file", default="logs/prices.csv")
    study_command = commands.add_parser("study", help="turn a log into results on the screen")
    study_command.add_argument("--file", default="logs/week.csv")
    options = parser.parse_args()

    if options.command == "serve":
        server = make_server(options.host, options.port)
        print(f"Open http://{options.host}:{options.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.server_close()
        return

    if options.command == "page":
        write_page()
        print("Wrote docs/index.html")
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
        if result["median_lifetime"] is not None:
            print(f"  a loop stays the best one for {result['median_lifetime']:g} seconds (median)")
        print("Saved to data/study.json and docs/index.html")
        return

    if options.command == "report":
        try:
            result = summarise(options.file)
        except (OSError, ValueError) as error:
            sys.exit(f"Error: {error}")
        fees = ", ".join(f"{fee * 100:g}%" for fee in result["fees"])
        print(f"{result['first']} to {result['last']}")
        print(f"{result['scans']} scans, {result['failed']} failed, fee {fees} per trade")
        print(f"Loop before fees: {result['gross_share']:.2f}% of scans")
        print(f"Loop after fees:  {result['net_share']:.2f}% of scans")
        if result["rechecked"]:
            print(f"Still profitable 1 second later, before fees: "
                  f"{result['survived']} of {result['rechecked']}")
        if result["net_rechecked"]:
            print(f"Still profitable 1 second later, after fees: "
                  f"{result['net_survived']} of {result['net_rechecked']}")
        print(f"Highest fee any loop could survive: {result['highest_break_even']:.4f}% per trade")
        if result["largest_net"] is not None:
            print(f"Largest found after fees: {result['largest_net']:+.4f}%")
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
