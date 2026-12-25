"""Where quotes come from. All live sources are public and need no API key.

all       Binance and the rupee order books of CoinDCX together, with order sizes
binance   the exchange's best bid and ask, with order sizes
forex     bank rates from TrueFX (Integral), 7 currencies, no order sizes
india     CoinDCX, an Indian exchange that trades in rupees, with order sizes
snapshot  saved Binance prices, for working offline
sample    three made-up quotes that are easy to check by hand"""

import http.client
import json
import os
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from urllib.parse import urlparse

DATA_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

# Public market data, no API key needed.
BINANCE_URL = "https://data-api.binance.vision/api/v3/ticker/bookTicker"

DAY_URL = "https://data-api.binance.vision/api/v3/ticker/24hr?type=MINI"
DAY_CACHE_SECONDS = 60
day_cache = {"time": 0, "prices": {}}

HISTORY_URL = "https://data-api.binance.vision/api/v3/klines?interval=30m&limit=60&symbol="
HISTORY_CACHE_SECONDS = 600
history_cache = {}

# Binance returns "ETHBTC", not "ETH" and "BTC", so we need known names to split it.
ASSETS = ["BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "LTC", "TRX", "LINK",
          "USDT", "USDC", "FDUSD", "EUR", "TRY", "BRL", "JPY"]

FOREX_URL = "https://webrates.truefx.com/rates/connect.html?f=csv"
INDIA_URL = "https://api.coindcx.com/exchange/ticker"
INDIA_ASSETS = ["INR", "USDT", "USDC", "BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "LTC", "TRX", "LINK"]

# CoinDCX's fee for a small account, with 18% GST on top: 0.5% on rupee pairs, 0.17% on others.
RUPEE_FEE = 0.005 * 1.18
COIN_FEE = 0.0017 * 1.18
BOOK_URL = "https://public.coindcx.com/market_data/orderbook?depth=5&pair={}-{}_{}"
BOOK_CACHE_SECONDS = {"rupee": 3, "india": 6}
book_cache = {}        # name -> (when, quotes)
book_lock = threading.Lock()

SOURCES = ["all", "binance", "forex", "india", "snapshot", "sample"]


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


def measure_delay(times=9):
    """Seconds between asking Binance something and its answer (median), from this computer.

    That is also how late an order arrives: the price takes half of it to reach
    us, and the order takes the other half to get back.
    """
    host = urlparse(BINANCE_URL).hostname
    taken = []
    try:
        connection = http.client.HTTPSConnection(host, timeout=10)
        for _ in range(times + 1):
            start = time.perf_counter()
            connection.request("GET", "/api/v3/ping")
            connection.getresponse().read()
            taken.append(time.perf_counter() - start)
        connection.close()
    except (OSError, http.client.HTTPException) as error:
        raise RatesUnavailable(f"Could not reach Binance: {error}") from error
    return median(taken[1:])   # the first one also had to connect


def fetch_binance():
    try:
        with urllib.request.urlopen(BINANCE_URL, timeout=10) as response:
            return parse_binance(json.load(response))
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise RatesUnavailable(f"Could not get Binance rates: {error}") from error


def ask(url):
    """Some sites refuse Python's standard name, so say which program is asking."""
    request = urllib.request.Request(url, headers={
        "User-Agent": "currency-arbitrage-detector (github.com/aria-math-dev/currency-arbitrage-detector)"})
    return urllib.request.urlopen(request, timeout=10)


def parse_forex(text):
    """Rows like EUR/USD,1798183659761,1.06,841,1.07,069,...: each price is split in two parts."""
    quotes = []
    for line in text.split():
        parts = line.split(",")
        if len(parts) < 6 or "/" not in parts[0]:
            continue
        base, other = parts[0].split("/")
        bid, ask = float(parts[2] + parts[3]), float(parts[4] + parts[5])
        if 0 < bid <= ask:
            quote = {"base": base, "quote": other, "bid": bid, "ask": ask, "time": int(parts[1]) / 1000}
            day = [float(part or 0) for part in parts[6:9]]   # high, low and open
            if len(day) == 3 and min(day) > 0:
                quote.update(high=max(day), low=min(day), open=day[2])
            quotes.append(quote)
    return quotes


def fetch_forex():
    try:
        with ask(FOREX_URL) as response:
            quotes = parse_forex(response.read().decode())
    except (OSError, ValueError) as error:
        raise RatesUnavailable(f"Could not get forex rates: {error}") from error
    if not quotes:
        raise RatesUnavailable("TrueFX sent no forex rates")
    return quotes


def parse_india(tickers):
    """The pairs that CoinDCX offers among the currencies we know."""
    pairs = {base + quote: (base, quote) for base in INDIA_ASSETS for quote in INDIA_ASSETS if base != quote}
    return [pairs[ticker["market"]] for ticker in tickers if ticker.get("market") in pairs]


def parse_book(base, quote, book):
    """The best level on each side of one CoinDCX order book, or None if a side is empty."""
    bids = {float(price): float(size) for price, size in book["bids"].items() if float(size) > 0}
    asks = {float(price): float(size) for price, size in book["asks"].items() if float(size) > 0}
    if not bids or not asks or max(bids) > min(asks):
        return None
    return {"base": base, "quote": quote, "bid": max(bids), "ask": min(asks), "bid_size": bids[max(bids)],
            "ask_size": asks[min(asks)], "least_fee": RUPEE_FEE if quote == "INR" else COIN_FEE}


def fetch_books(name, find_pairs):
    """CoinDCX prices with order sizes. That is one request per pair, so they are kept for some seconds."""
    def load(pair):
        base, quote = pair
        try:
            # I is CoinDCX's own market, B the one it shares with Binance.
            with ask(BOOK_URL.format("I" if quote == "INR" else "B", base, quote)) as response:
                return parse_book(base, quote, json.load(response))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return None   # the other pairs may still answer

    with book_lock:
        when, quotes = book_cache.get(name, (None, []))
        if when is None or time.monotonic() - when > BOOK_CACHE_SECONDS[name]:
            with ThreadPoolExecutor(max_workers=6) as pool:
                quotes = [quote for quote in pool.map(load, find_pairs()) if quote]
            if not quotes:
                raise RatesUnavailable("CoinDCX sent no order books")
            book_cache[name] = (time.monotonic(), quotes)
        return [dict(quote) for quote in quotes]


def fetch_rupee():
    return fetch_books("rupee", lambda: [(name, "INR") for name in INDIA_ASSETS if name != "INR"])


def find_india_pairs():
    if not india_pairs:
        try:
            with ask(INDIA_URL) as response:
                india_pairs.extend(parse_india(json.load(response)))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            raise RatesUnavailable(f"Could not get the CoinDCX pairs: {error}") from error
    return india_pairs


india_pairs = []   # asked once


def fetch_india():
    return fetch_books("india", find_india_pairs)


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


def fetch_history(symbol):
    """Closing price and traded value of the last 60 half hours, oldest first."""
    with urllib.request.urlopen(HISTORY_URL + symbol, timeout=10) as response:
        rows = json.load(response)
    return {"close": [float(row[4]) for row in rows], "volume": [float(row[7]) for row in rows]}


def add_history(quotes):
    """Add history to live quotes. One request per pair, so kept for ten minutes."""
    def load(quote):
        symbol = quote["base"] + quote["quote"]
        saved = history_cache.get(symbol)
        if saved is None or time.time() - saved["time"] > HISTORY_CACHE_SECONDS:
            try:
                saved = {"time": time.time(), "history": fetch_history(symbol)}
            except (OSError, ValueError, KeyError, TypeError, IndexError):
                return   # the screen shows the day range for this pair instead
            history_cache[symbol] = saved
        now = (quote["bid"] + quote["ask"]) / 2
        quote["history"] = {"close": saved["history"]["close"] + [now],
                            "volume": saved["history"]["volume"]}

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(load, quotes))
    return quotes


def get_quotes(source):
    if source not in SOURCES:
        raise ValueError(f"source must be one of: {', '.join(SOURCES)}")
    if source == "all":
        return fetch_binance() + fetch_rupee()
    if source == "binance":
        return fetch_binance()
    if source == "forex":
        return fetch_forex()
    if source == "india":
        return fetch_india()
    return load_file(source)
