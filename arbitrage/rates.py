"""Where quotes come from: saved files, or Binance's public REST API."""

import json
import os
import time
import urllib.request

DATA_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

# Public market data, no API key needed.
BINANCE_URL = "https://data-api.binance.vision/api/v3/ticker/bookTicker"

DAY_URL = "https://data-api.binance.vision/api/v3/ticker/24hr?type=MINI"
DAY_CACHE_SECONDS = 60
day_cache = {"time": 0, "prices": {}}
price_memory = {}

# Binance returns "ETHBTC", not "ETH" and "BTC", so we need known names to split it.
ASSETS = ["BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "LTC", "TRX", "LINK",
          "USDT", "USDC", "FDUSD", "EUR", "TRY", "BRL", "JPY"]

SOURCES = ["sample", "snapshot", "binance"]


class RatesUnavailable(Exception):
    """The live rate provider could not be reached or sent bad data."""


def load_file(name):
    with open(os.path.join(DATA_FOLDER, name + ".json"), encoding="utf-8") as file:
        return json.load(file)["quotes"]


def parse_binance(tickers):
    """Convert Binance book tickers to our quote format."""
    pairs = {}
    for base in ASSETS:
        for quote in ASSETS:
            if base != quote:
                pairs[base + quote] = (base, quote)

    quotes = []
    for ticker in tickers:
        if ticker["symbol"] not in pairs:
            continue
        base, quote = pairs[ticker["symbol"]]
        bid = float(ticker["bidPrice"])
        ask = float(ticker["askPrice"])
        bid_size = float(ticker["bidQty"])
        ask_size = float(ticker["askQty"])
        # An empty order book is reported as 0.
        if min(bid, ask, bid_size, ask_size) > 0:
            quotes.append({"base": base, "quote": quote, "bid": bid, "ask": ask,
                           "bid_size": bid_size, "ask_size": ask_size})
    return quotes


def fetch_binance():
    try:
        with urllib.request.urlopen(BINANCE_URL, timeout=10) as response:
            return parse_binance(json.load(response))
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise RatesUnavailable(f"Could not get Binance rates: {error}") from error


def add_day_prices(quotes):
    """Add the 24 hour open, high and low. Slow request, so kept for a minute."""
    if time.time() - day_cache["time"] > DAY_CACHE_SECONDS:
        try:
            with urllib.request.urlopen(DAY_URL, timeout=10) as response:
                rows = json.load(response)
            day_cache["prices"] = {
                row["symbol"]: {"open": float(row["openPrice"]), "high": float(row["highPrice"]),
                                "low": float(row["lowPrice"])}
                for row in rows if float(row["openPrice"]) > 0}
            day_cache["time"] = time.time()
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise RatesUnavailable(f"Could not get Binance daily prices: {error}") from error
    for quote in quotes:
        quote.update(day_cache["prices"].get(quote["base"] + quote["quote"], {}))
    return quotes


def remember_prices(quotes):
    """Keep the last 60 live prices of each pair, to draw the small lines."""
    for quote in quotes:
        prices = price_memory.setdefault(quote["base"] + quote["quote"], [])
        prices.append((quote["bid"] + quote["ask"]) / 2)
        del prices[:-60]
        quote["history"] = list(prices)
    return quotes


def get_quotes(source):
    if source not in SOURCES:
        raise ValueError(f"source must be one of: {', '.join(SOURCES)}")
    if source == "binance":
        return fetch_binance()
    return load_file(source)
