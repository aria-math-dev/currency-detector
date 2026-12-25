"""REST API built on Python's own http.server.

GET  /             trading screen, ?source=binance&fee=0.0001
GET  /health
GET  /rates?source=forex
GET  /arbitrage?source=india&fee=0.001&max_loops=5
POST /arbitrage    {"quotes": [{"base","quote","bid","ask"}], "fee": 0.001}
                   optional per quote: "bid_size", "ask_size" (in base currency)
"""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from arbitrage.engine import find_arbitrage
from arbitrage.formats import middle_price
from arbitrage.graph import build_edges
from arbitrage.page import (PAGE_END, RECORDED, SOURCES, error_page, finished_page, get_moments,
                            live_update, page_start)
from arbitrage.rates import RatesUnavailable, add_day_prices, add_history, get_quotes
from arbitrage.stream import PriceStream

DEFAULT_FEE = 0.001          # 0.1% per trade
MAX_BODY_BYTES = 200_000
MAX_QUOTES = 500
STREAM_SECONDS = {"binance": 1, "forex": 3, "india": 3}   # between updates of the live screen
STREAM_UPDATES = 180

prices = {"stream": None, "lock": threading.Lock()}
newest = {}   # source -> (when, quotes), so that many visitors cause one request


def price_stream():
    """The one connection to Binance, opened when somebody first looks at live prices."""
    with prices["lock"]:
        if prices["stream"] is None:
            prices["stream"] = PriceStream().start()
        return prices["stream"]


def live_quotes(source):
    if source != "binance":
        when, quotes = newest.get(source, (0, None))
        if time.monotonic() - when > 2 or quotes is None:
            quotes = get_quotes(source)
            newest[source] = (time.monotonic(), quotes)
        return [dict(quote) for quote in quotes]
    # While the stream is connecting or down, ask for the prices the ordinary way.
    quotes = price_stream().quotes() or get_quotes("binance")
    add_history(add_day_prices(quotes))
    if not quotes:
        raise RatesUnavailable("Binance sent no prices")
    return quotes


def scan(quotes, fee=DEFAULT_FEE, max_loops=5):
    if not isinstance(quotes, list) or len(quotes) > MAX_QUOTES:
        raise ValueError(f"quotes must be a list of at most {MAX_QUOTES} items")
    if isinstance(fee, bool) or not isinstance(fee, (int, float)):
        raise ValueError("fee must be a number")
    if isinstance(max_loops, bool) or not isinstance(max_loops, int) or not 1 <= max_loops <= 20:
        raise ValueError("max_loops must be a whole number from 1 to 20")
    loops = find_arbitrage(build_edges(quotes, fee), max_loops)
    return {"fee": fee, "quotes_scanned": len(quotes), "found": len(loops) > 0, "loops": loops}


class Handler(BaseHTTPRequestHandler):
    timeout = 30   # seconds a silent visitor may keep a connection open

    def do_GET(self):
        url = urlparse(self.path)
        query = {key: values[0] for key, values in parse_qs(url.query).items()}
        source = query.get("source", "binance")

        if url.path == "/":
            self.answer_page(source, query.get("fee", "0.0001"), "pause" in query)
        elif url.path == "/health":
            self.answer(lambda: {"status": "ok"})
        elif url.path == "/rates":
            self.answer(lambda: {"source": source, "quotes": get_quotes(source)})
        elif url.path == "/arbitrage":
            self.answer(lambda: scan(get_quotes(source),
                                     float(query.get("fee", DEFAULT_FEE)),
                                     int(query.get("max_loops", 5))))
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/arbitrage":
            self.close_connection = True
            self.send_json(404, {"error": "not found"})
            return
        self.answer(self.scan_body)

    def scan_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if not 0 < length <= MAX_BODY_BYTES:
            raise ValueError(f"body must be 1 to {MAX_BODY_BYTES} bytes of JSON")
        body = json.loads(self.rfile.read(length))
        if not isinstance(body, dict) or "quotes" not in body:
            raise ValueError('body must be an object with a "quotes" list')
        return scan(body["quotes"], body.get("fee", DEFAULT_FEE), body.get("max_loops", 5))

    def answer_page(self, source, fee_text, paused):
        try:
            fee = float(fee_text)
            if source not in SOURCES:
                raise ValueError(f"source must be one of: {', '.join(SOURCES)}")
            build_edges([], fee)   # refuse a bad fee before asking for prices
            if source in RECORDED:
                moments = get_moments(source)
            else:
                quotes = live_quotes(source)
                if not paused:
                    self.stream(source, quotes, fee)
                    return
                moments = [quotes]
            self.send(200, "text/html; charset=utf-8", finished_page(source, moments, fee))
        except ValueError as error:
            self.send(400, "text/html; charset=utf-8", error_page(error))
        except RatesUnavailable as error:
            self.send(502, "text/html; charset=utf-8", error_page(error))

    def stream(self, source, quotes, fee):
        """Keep the page open and add a fresh screen every few seconds."""
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(page_start().encode())
            seats = None
            for count in range(STREAM_UPDATES):
                speed = price_stream().speed() if source == "binance" else 0
                html, seats = live_update(source, count, quotes, fee, seats, speed)
                self.wfile.write(html.encode())
                self.wfile.flush()
                time.sleep(STREAM_SECONDS[source])
                before = {(quote["base"], quote["quote"]): middle_price(quote) for quote in quotes}
                try:
                    quotes = live_quotes(source)
                except RatesUnavailable:
                    continue   # keep showing the last prices and try again
                for quote in quotes:
                    quote["last"] = before.get((quote["base"], quote["quote"]))
            # Start a new page now and then, so old screens do not pile up in the browser.
            self.wfile.write(f'<meta http-equiv="refresh" content="0">{PAGE_END}'.encode())
        except ConnectionError:
            pass   # the browser left

    def answer(self, work):
        """Run work() and turn its result or error into a response."""
        try:
            result = work()
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
        except RatesUnavailable as error:
            self.send_json(502, {"error": str(error)})
        else:
            self.send_json(200, result)

    def send_json(self, status, data):
        self.send(status, "application/json", json.dumps(data, indent=2))

    def send(self, status, content_type, text):
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def make_server(host="127.0.0.1", port=8000):
    return ThreadingHTTPServer((host, port), Handler)
