import base64
import contextlib
import hashlib
import io
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from arbitrage import engine
from arbitrage.stream import PriceStream, WebSocket
from arbitrage.watch import Watcher, watch
from tests.test_detector import q


def frame(data, kind=1, last=True):
    """A frame as a server sends it: not masked."""
    if isinstance(data, str):
        data = data.encode()
    size = bytes([len(data)]) if len(data) < 126 else bytes([126]) + struct.pack(">H", len(data))
    return bytes([(128 if last else 0) | kind]) + size + data


def price(symbol, bid, ask):
    return frame(json.dumps({"stream": "x", "data": {"u": 1, "s": symbol, "b": str(bid), "B": "5",
                                                     "a": str(ask), "A": "6"}}))


class FakeBinance:
    """Accepts WebSocket connections and sends each one the next list of frames."""

    def __init__(self, scripts, honest=True):
        self.scripts = scripts
        self.honest = honest
        self.requests = []
        self.received = []
        self.server = socket.create_server(("127.0.0.1", 0))
        self.url = f"ws://127.0.0.1:{self.server.getsockname()[1]}/stream?streams="
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        for script in self.scripts:
            try:
                client, _ = self.server.accept()
            except OSError:
                return
            with client:
                request = b""
                while b"\r\n\r\n" not in request:
                    request += client.recv(4096)
                self.requests.append(request.decode())
                key = [line.split(": ")[1] for line in request.decode().split("\r\n") if "Sec-WebSocket-Key" in line][0]
                proof = hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()
                accept = base64.b64encode(proof if self.honest else b"wrong").decode()
                client.sendall(f"HTTP/1.1 101 Switching Protocols\r\nSec-WebSocket-Accept: {accept}\r\n\r\n".encode())
                for step in script:
                    if step == "read":
                        self.received.append(client.recv(100))
                    elif isinstance(step, float):
                        time.sleep(step)
                    else:
                        client.sendall(step)

    def close(self):
        self.server.close()


def wait_for(check):
    for _ in range(300):
        if check():
            return True
        time.sleep(0.01)
    return False


QUOTES = [q("A", "B", 1.00, 1.01), q("B", "C", 1.00, 1.01), q("A", "C", 1.00, 1.01)]


def fresh():
    return [dict(quote, bid_size=1, ask_size=1) for quote in QUOTES]


class StreamTests(unittest.TestCase):
    def serve(self, *scripts, **options):
        server = FakeBinance(scripts, **options)
        self.addCleanup(server.close)
        return server

    def test_long_message_in_parts_ping_and_close(self):
        long = "x" * 300
        server = self.serve([frame(long[:200], last=False), frame(b"hello", kind=9), "read",
                             frame(long[200:], kind=0), frame(b"", kind=8)])
        messages = WebSocket(server.url).messages()
        self.assertIsNone(next(messages))          # the ping, between two parts of one message
        self.assertEqual(next(messages), long)
        with self.assertRaises(ConnectionError):
            next(messages)
        reply = server.received[0]
        self.assertEqual(reply[:2], bytes([128 | 10, 128 | 5]))   # a masked pong
        self.assertEqual(bytes(byte ^ reply[2 + i % 4] for i, byte in enumerate(reply[6:])), b"hello")

    def test_refuses_a_server_that_does_not_speak_websocket(self):
        with self.assertRaises(ConnectionError):
            WebSocket(self.serve([], honest=False).url)

    def test_a_connection_without_prices_counts_as_broken(self):
        server = self.serve([frame(b"", kind=9), 0.05, frame(b"", kind=9), 1.0])
        clock = iter(range(0, 10_000, 40))   # every look at the clock is 40 seconds later
        with patch("arbitrage.stream.fetch_binance", side_effect=lambda: fresh()), \
                patch("arbitrage.stream.time", wraps=time) as fake:
            me = threading.current_thread()   # streams left by other tests must not use up the fake clock
            fake.monotonic.side_effect = lambda: next(clock) if threading.current_thread() is me else time.monotonic()
            with self.assertRaisesRegex(ConnectionError, "no prices are coming"):
                PriceStream(server.url).follow()

    def test_prices_arrive_and_a_lost_connection_comes_back(self):
        server = self.serve([price("AB", 2, 2.1), price("AB", 0, 0), price("ZZ", 9, 9), 0.4],
                            [price("BC", 3, 3.1), 3.0])
        with patch("arbitrage.stream.fetch_binance", side_effect=lambda: fresh()), \
                contextlib.redirect_stdout(io.StringIO()):
            stream = PriceStream(server.url).start()
            self.addCleanup(stream.stop)
            self.assertIsNone(PriceStream(server.url).quotes())   # not started
            self.assertTrue(wait_for(lambda: (stream.quotes() or fresh())[0]["bid"] == 2))
            self.assertIn("streams=ab@bookTicker/bc@bookTicker/ac@bookTicker ", server.requests[0])
            self.assertTrue(wait_for(lambda: stream.quotes() is None))              # cut off
            self.assertTrue(wait_for(lambda: (stream.quotes() or fresh())[1]["bid"] == 3))
            # The first connection's price is gone: the list was fetched again.
            self.assertEqual(stream.quotes()[0]["bid"], 1.00)
            state = stream.state()
            self.assertEqual((state["connected"], state["connections"]), (True, 2))


@unittest.skipIf(shutil.which("g++") is None, "g++ is not installed")
class WatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if engine.load() is None:
            engine.build()
        engine.library = engine.load()

    def test_gap_opens_and_closes(self):
        rows = []
        watcher = Watcher(0.001, rows.append)
        watcher.reset(fresh())
        self.assertIsNone(watcher.gap)
        watcher.on_price(0, q("A", "B", 1.03, 1.04))   # A > B > C > A now gains 1.98% before fees
        self.assertIsNotNone(watcher.gap)
        watcher.on_price(1, q("B", "C", 1.01, 1.02))   # and now more
        watcher.on_price(0, q("A", "B", 1.00, 1.01))   # and closes
        self.assertIsNone(watcher.gap)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["path"], rows[0]["seen_to_close"]), ("A>B>C>A", "yes"))
        self.assertAlmostEqual(rows[0]["best_percent"], (1.03 * 1.01 / 1.01 * 0.999 ** 3 - 1) * 100, places=5)

    def test_gap_that_was_already_open_has_no_true_length(self):
        rows = []
        watcher = Watcher(0, rows.append)
        quotes = fresh()
        quotes[0].update(bid=1.05, ask=1.06)
        watcher.reset(quotes)
        watcher.reset(fresh())   # reconnected
        self.assertEqual([row["seen_to_close"] for row in rows], ["no"])

    def test_looking_now_and_then(self):
        # Only this module's clock: a stream of another test may still look at the real one.
        with patch("arbitrage.watch.time", wraps=time) as clock:
            clock.monotonic.side_effect = [0, 0, 6, 6, 16, 16, 17]
            watcher = Watcher(0, lambda row: None)
            watcher.reset(fresh())                          # looks are due at 5, 10, 15, ...
            watcher.on_price(0, q("A", "B", 1.05, 1.06))    # at 6: the look at 5 saw no gap
            watcher.on_price(0, q("A", "B", 1.00, 1.01))    # at 16: those at 10 and 15 did
            watcher.end(17, seen=False)
        self.assertEqual((watcher.looks, watcher.looks_open), (3, 2))
        self.assertIn("66.67% (3 looks)", " ".join(watcher.summary([])))

    def test_saved_prices_run_through_the_speed_test(self):
        watcher = Watcher(0, lambda row: None, keep_prices=True)
        watcher.reset(fresh())
        for i in range(50):
            watcher.on_price(0, q("A", "B", 1.00 + i / 1000, 1.01 + i / 1000))
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "prices.txt")
            watcher.save_prices(path)
            program = os.path.join(folder, "latency")
            subprocess.run(["g++", "-O1", "-std=c++17", "-o", program, "cpp/latency.cpp"], check=True)
            output = subprocess.run([program, path], check=True, capture_output=True, text=True).stdout
        self.assertIn("Real prices, 3 currencies, 3 pairs", output)
        self.assertIn("memory allocations in 100 prices: 0", output)
        watcher.reset(fresh())
        watcher.on_price(0, q("A", "B", 1.00, 1.01))
        self.assertEqual(len(watcher.kept), 50)   # prices were missed, so it stopped after the first 50

    def test_watching_a_stream(self):
        server = FakeBinance([[0.2, price("AB", 1.05, 1.06), 0.1, price("AB", 1.0, 1.01), 2.0]])
        self.addCleanup(server.close)
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()), \
                patch("arbitrage.stream.fetch_binance", side_effect=lambda: fresh()):
            path = os.path.join(folder, "logs", "gaps.csv")
            watcher, summary = watch(PriceStream(server.url), 0, 1, path)
            with open(path) as file:
                lines = file.read().splitlines()
        self.assertEqual((watcher.prices, watcher.gaps, len(lines)), (2, 1, 2))
        self.assertTrue(0.05 < float(lines[1].split(",")[1]) < 0.5)
        self.assertIn("in 1 separate gaps", summary[1])
