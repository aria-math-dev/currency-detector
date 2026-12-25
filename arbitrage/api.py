"""REST API built on Python's own http.server.

GET  /             trading screen, ?source=all&fee=0.0001
GET  /health
GET  /rates?source=forex
GET  /arbitrage?source=india&fee=0.001&max_loops=5
POST /arbitrage    {"quotes": [{"base","quote","bid","ask"}], "fee": 0.001}
                   optional per quote: "bid_size", "ask_size" (in base currency), "least_fee"

Only this computer can connect, unless a password is set in the environment
variable ARBITRAGE_PASSWORD. Then the browser asks for it (any user name).
"""

import base64
import hmac
import ipaddress
import json
import os
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from arbitrage.engine import find_arbitrage
from arbitrage.graph import build_edges
from arbitrage.page import PAGE_END, RECORDED, SOURCES, error_page, finished_page, get_moments, page_start
from arbitrage.rates import RatesUnavailable, add_day_prices, add_history, fetch_rupee, get_quotes
from arbitrage.screens import Busy, Screens
from arbitrage.stream import PriceStream

DEFAULT_FEE = 0.001          # 0.1% per trade
MAX_BODY_BYTES = 200_000
MAX_QUOTES = 500
STREAM_SECONDS = {"all": 1, "forex": 3, "india": 3}   # between updates of the live screen
STREAM_UPDATES = 180
SAFE_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline' https://fonts.googleapis.com; "
                               "font-src https://fonts.gstatic.com; form-action 'self'; base-uri 'none'; "
                               "frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer"}

prices = {"stream": None, "lock": threading.Lock()}
started = time.monotonic()
screens = Screens()
newest = {}   # source -> (when, quotes), so that many visitors cause one request


def price_stream():
    """The one connection to Binance, opened when somebody first looks at live prices."""
    with prices["lock"]:
        if prices["stream"] is None:
            prices["stream"] = PriceStream().start()
        return prices["stream"]


def health():
    """For whoever watches the server: is it up, and are prices coming in?"""
    stream = prices["stream"]
    return {"status": "ok", "up_seconds": round(time.monotonic() - started), "visitors": screens.visitors,
            "screens": len(screens.open), "stream": stream.state() if stream else "not needed yet"}


def live_quotes(source):
    if source != "all":
        when, quotes = newest.get(source, (0, None))
        if time.monotonic() - when > 2 or quotes is None:
            quotes = get_quotes(source)
            newest[source] = (time.monotonic(), quotes)
        return [dict(quote) for quote in quotes]
    # While the stream is connecting or down, ask for the prices the ordinary way.
    quotes = price_stream().quotes() or get_quotes("binance")
    if not quotes:
        raise RatesUnavailable("Binance sent no prices")
    add_history(add_day_prices(quotes))
    try:
        return quotes + fetch_rupee()
    except RatesUnavailable:
        return quotes   # better without the rupee than no screen at all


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

    def end_headers(self):
        for name, value in SAFE_HEADERS.items():
            self.send_header(name, value)
        super().end_headers()

    def allowed(self):
        """True, or else the browser was told to ask for the password."""
        password = self.server.password
        if password is None:
            return True
        kind, _, code = self.headers.get("Authorization", "").partition(" ")
        try:
            given = base64.b64decode(code, validate=True).partition(b":")[2] if kind == "Basic" else b""
        except ValueError:
            given = b""
        if hmac.compare_digest(given, password.encode()):
            return True
        time.sleep(1)   # makes guessing slow
        self.close_connection = True
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Currency arbitrage detector", charset="UTF-8"')
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def do_GET(self):
        if not self.allowed():
            return
        url = urlparse(self.path)
        query = {key: values[0] for key, values in parse_qs(url.query).items()}
        source = query.get("source", "all")

        if url.path == "/":
            self.answer_page(source, query.get("fee", "0"), "pause" in query)
        elif url.path == "/health":
            self.answer(health)
        elif url.path == "/rates":
            self.answer(lambda: {"source": source, "quotes": get_quotes(source)})
        elif url.path == "/arbitrage":
            self.answer(lambda: scan(get_quotes(source),
                                     float(query.get("fee", DEFAULT_FEE)),
                                     int(query.get("max_loops", 5))))
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if not self.allowed():
            return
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
            elif paused:
                moments = [live_quotes(source)]
            else:
                self.stream(source, fee)
                return
            self.send(200, "text/html; charset=utf-8", finished_page(source, moments, fee))
        except ValueError as error:
            self.send(400, "text/html; charset=utf-8", error_page(error))
        except RatesUnavailable as error:
            self.send(502, "text/html; charset=utf-8", error_page(error))
        except Busy as error:
            self.send(503, "text/html; charset=utf-8", error_page(error))

    def stream(self, source, fee):
        """Keep the page open and add every update of the shared screen to it."""
        def speed():
            return price_stream().speed() if source == "all" else 0

        screen = screens.enter(source, fee, live_quotes, speed, STREAM_SECONDS[source])
        try:
            update = screen.after(-1)   # an error here still gets a proper error page
            if update is None:
                raise RatesUnavailable("the prices did not arrive in time")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(page_start().encode())
            shown = None
            for _ in range(STREAM_UPDATES):
                number, html = update
                self.wfile.write(html)
                if shown is not None:
                    self.wfile.write(f"<style>#view{shown}{{display:none}}</style>".encode())
                self.wfile.flush()
                shown = number
                update = screen.after(number)
                if update is None:
                    break
            # Start a new page now and then, so old screens do not pile up in the browser.
            self.wfile.write(f'<meta http-equiv="refresh" content="1">{PAGE_END}'.encode())
        except OSError:
            pass   # the browser left
        finally:
            screens.leave()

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
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            self.close_connection = True   # the browser left


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128   # visitors who may arrive at the same moment
    password = None


def only_this_computer(host):
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def make_server(host="127.0.0.1", port=8000, password=None, certificate=None, key=None):
    """With a certificate and its key (PEM files), the server speaks HTTPS."""
    if not password and not only_this_computer(host):
        raise ValueError("others could connect, so set a password first, in ARBITRAGE_PASSWORD")
    server = Server((host, port), Handler)
    server.password = password or None
    if certificate:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(certificate, key)
        # Shake hands when a visitor's own thread first reads, so a slow one does not block the others.
        server.socket = context.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
    return server


def password_from_environment():
    return os.environ.get("ARBITRAGE_PASSWORD")
