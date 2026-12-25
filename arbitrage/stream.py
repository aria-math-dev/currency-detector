"""Live prices pushed by Binance, instead of asking for them again and again.

A WebSocket is one connection that stays open: the server sends a message each
time a price changes. The small client below follows RFC 6455.
"""

import base64
import hashlib
import json
import os
import socket
import ssl
import struct
import threading
import time
from urllib.parse import urlparse

from arbitrage.rates import RatesUnavailable, fetch_binance

# Public market data, no API key needed.
STREAM_URL = "wss://data-stream.binance.vision/stream?streams="

SILENCE_LIMIT = 60          # Binance sends a ping every 20 seconds, so silence means trouble
BIGGEST_MESSAGE = 1_000_000

TEXT, CLOSE, PING, PONG = 1, 8, 9, 10


class WebSocket:
    def __init__(self, url):
        parts = urlparse(url)
        secure = parts.scheme == "wss"
        self.socket = socket.create_connection((parts.hostname, parts.port or (443 if secure else 80)), timeout=15)
        try:
            if secure:
                self.socket = ssl.create_default_context().wrap_socket(self.socket, server_hostname=parts.hostname)
            self.reader = self.socket.makefile("rb")
            self.shake_hands(parts)
        except BaseException:
            self.socket.close()
            raise
        self.socket.settimeout(SILENCE_LIMIT)

    def shake_hands(self, parts):
        """Ask the web server to switch from HTTP to WebSocket."""
        key = base64.b64encode(os.urandom(16)).decode()
        self.socket.sendall((f"GET {parts.path}?{parts.query} HTTP/1.1\r\nHost: {parts.netloc}\r\n"
                             f"Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                             f"Sec-WebSocket-Version: 13\r\n\r\n").encode())
        status = self.reader.readline().decode("latin-1").strip()
        headers = {}
        while True:
            line = self.reader.readline().decode("latin-1").strip()
            if not line:
                break
            name, _, value = line.partition(":")
            headers[name.lower()] = value.strip()
        # The server proves it understood by hashing our key with this fixed text.
        proof = hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()
        if " 101" not in status or headers.get("sec-websocket-accept") != base64.b64encode(proof).decode():
            raise ConnectionError(f"the server refused the stream: {status}")

    def read(self, count):
        data = self.reader.read(count)
        if len(data) < count:
            raise ConnectionError("the stream ended")
        return data

    def read_frame(self):
        first, second = self.read(2)
        length = second & 127
        if length == 126:
            length = struct.unpack(">H", self.read(2))[0]
        elif length == 127:
            length = struct.unpack(">Q", self.read(8))[0]
        if length > BIGGEST_MESSAGE:
            raise ConnectionError("message too large")
        return bool(first & 128), first & 15, self.read(length)

    def send_frame(self, kind, data):
        """Frames from a client must be masked: each byte is mixed with a random key."""
        mask = os.urandom(4)
        body = bytes(byte ^ mask[i % 4] for i, byte in enumerate(data))
        self.socket.sendall(bytes([128 | kind, 128 | len(data)]) + mask + body)   # only short replies are sent

    def messages(self):
        """Yield each text message. Answers pings. Yields None when a ping arrives."""
        waiting = b""
        while True:
            finished, kind, data = self.read_frame()
            if kind == PING:
                self.send_frame(PONG, data)
                yield None
            elif kind == CLOSE:
                raise ConnectionError("the server closed the stream")
            elif kind != PONG:
                waiting += data   # a long message can arrive in several frames
                if len(waiting) > BIGGEST_MESSAGE:
                    raise ConnectionError("message too large")
                if finished:
                    yield waiting.decode()
                    waiting = b""

    def close(self):
        self.reader.close()
        self.socket.close()


class PriceStream:
    """Keeps the newest price of every pair, in the background."""

    def __init__(self, url=STREAM_URL, listener=None):
        self.url = url
        self.listener = listener      # called with (place of the pair, quote) for each new price
        self.on_connect = None        # called with all quotes after each (re)connection
        self.lock = threading.Lock()
        self.pairs = {}               # symbol -> place in self.current
        self.current = []
        self.connected = False
        self.connections = 0          # more than one means it was lost and came back
        self.heard = 0                # when the last message arrived
        self.counts = {}              # second -> how many prices arrived in it
        self.stopped = False
        self.websocket = None

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()
        return self

    def stop(self):
        self.stopped = True
        if self.websocket is not None:
            try:
                self.websocket.socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def run(self):
        wait = 2
        while not self.stopped:
            began = time.monotonic()
            try:
                self.follow()
            except (OSError, ValueError, KeyError, TypeError, RatesUnavailable) as error:
                if not self.stopped:
                    print(f"Price stream: {type(error).__name__}: {error}. Trying again in {wait} seconds.", flush=True)
            self.connected = False
            if time.monotonic() - began > 60:
                wait = 2   # it worked for a while, so this is a new problem
            for _ in range(wait * 10):
                if self.stopped:
                    return
                time.sleep(0.1)
            wait = min(wait * 2, 60)

    def follow(self):
        """Connect once and keep the prices up to date until something breaks."""
        pairs = [(quote["base"], quote["quote"]) for quote in fetch_binance()]
        if not pairs:
            raise ValueError("Binance sent no pairs")
        # The symbol must be lower case, but the T in bookTicker must not be.
        names = "/".join(f"{(base + quote).lower()}@bookTicker" for base, quote in pairs)
        self.websocket = WebSocket(self.url + names)
        try:
            # Prices are fetched after connecting, so a change can not slip in between:
            # anything newer than this list is already waiting in the stream.
            quotes = fetch_binance()
            with self.lock:
                self.pairs = {quote["base"] + quote["quote"]: i for i, quote in enumerate(quotes)}
                self.current = quotes
                self.heard = time.monotonic()
            if self.on_connect:
                self.on_connect([dict(quote) for quote in quotes])
            self.connected = True
            self.connections += 1
            last_price = time.monotonic()
            for message in self.websocket.messages():
                self.heard = time.monotonic()
                if message is not None:
                    self.take(json.loads(message)["data"])
                    last_price = self.heard
                elif self.heard - last_price > SILENCE_LIMIT:
                    # Only pings arrive. Among this many pairs, some price always moves.
                    raise ConnectionError("connected, but no prices are coming")
        finally:
            self.websocket.close()

    def take(self, data):
        if data.get("e") == "serverShutdown":
            raise ConnectionError("Binance is restarting this stream")
        place = self.pairs.get(data.get("s"))
        if place is None:
            return
        bid, ask, bid_size, ask_size = (float(data[name]) for name in "baBA")
        if min(bid, ask, bid_size, ask_size) <= 0:
            return   # an empty order book is sent as 0
        old = self.current[place]
        quote = {"base": old["base"], "quote": old["quote"], "bid": bid, "ask": ask,
                 "bid_size": bid_size, "ask_size": ask_size}
        with self.lock:
            self.current[place] = quote
            second = int(self.heard)
            self.counts[second] = self.counts.get(second, 0) + 1
            if len(self.counts) > 10:
                del self.counts[min(self.counts)]
        if self.listener:
            self.listener(place, quote)

    def quotes(self):
        """The newest prices, or None while the stream is down."""
        if not self.connected or time.monotonic() - self.heard > SILENCE_LIMIT:
            return None
        with self.lock:
            return [dict(quote) for quote in self.current]

    def state(self):
        """For /health."""
        return {"connected": self.connected, "connections": self.connections, "prices_per_second": self.speed(),
                "seconds_since_last_message": round(time.monotonic() - self.heard, 1) if self.heard else None}

    def speed(self):
        """Prices received per second, over the last five whole seconds."""
        now = int(time.monotonic())
        with self.lock:
            return sum(self.counts.get(now - i, 0) for i in range(1, 6)) / 5
