"""python main.py scan [--source sample|snapshot|binance] [--fee 0.001]
python main.py serve [--host 127.0.0.1] [--port 8000]"""

import argparse
import sys

from arbitrage.api import DEFAULT_FEE, make_server, scan
from arbitrage.rates import SOURCES, RatesUnavailable, get_quotes


def main():
    parser = argparse.ArgumentParser(description="Currency arbitrage detector")
    commands = parser.add_subparsers(dest="command", required=True)
    scan_command = commands.add_parser("scan", help="scan once and print loops")
    scan_command.add_argument("--source", choices=SOURCES, default="sample")
    scan_command.add_argument("--fee", type=float, default=DEFAULT_FEE)
    serve_command = commands.add_parser("serve", help="start the REST API")
    serve_command.add_argument("--host", default="127.0.0.1")
    serve_command.add_argument("--port", type=int, default=8000)
    options = parser.parse_args()

    if options.command == "serve":
        server = make_server(options.host, options.port)
        print(f"Listening on http://{options.host}:{options.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.server_close()
        return

    try:
        result = scan(get_quotes(options.source), options.fee)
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


if __name__ == "__main__":
    main()
