"""REST API built on Python's own http.server.

GET  /             trading screen, ?source=sample&fee=0.001
GET  /health
GET  /rates?source=sample
GET  /arbitrage?source=sample&fee=0.001&max_loops=5
POST /arbitrage    {"quotes": [{"base","quote","bid","ask"}], "fee": 0.001}
                   optional per quote: "bid_size", "ask_size" (in base currency)
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from arbitrage.detector import find_arbitrage
from arbitrage.graph import build_edges
from arbitrage.page import error_page, live_page
from arbitrage.rates import (SOURCES, RatesUnavailable, add_day_prices, get_quotes,
                             remember_prices)

DEFAULT_FEE = 0.001          # 0.1% per trade
MAX_BODY_BYTES = 200_000
MAX_QUOTES = 500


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
    def do_GET(self):
        url = urlparse(self.path)
        query = {key: values[0] for key, values in parse_qs(url.query).items()}
        source = query.get("source", "sample")

        if url.path == "/":
            self.answer_page(source, query.get("fee", "0"), "pause" in query)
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
            quotes = get_quotes(source)
            if source == "binance":
                remember_prices(add_day_prices(quotes))
            page = live_page(SOURCES, source, quotes, fee, paused)
            self.send(200, "text/html; charset=utf-8", page)
        except ValueError as error:
            self.send(400, "text/html; charset=utf-8", error_page(error))
        except RatesUnavailable as error:
            self.send(502, "text/html; charset=utf-8", error_page(error))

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
