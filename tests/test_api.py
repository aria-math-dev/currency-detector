import io
import json
import socket
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

from arbitrage import rates
from arbitrage.api import Handler, make_server, newest
from arbitrage.rates import RatesUnavailable
from tests.made_up import make_recording


class SilentStream:
    """A price stream that never connects, so tests stay off the network."""

    def quotes(self):
        return None

    def speed(self):
        return 0


class ApiTests(unittest.TestCase):
    def setUp(self):
        newest.clear()

    @classmethod
    def setUpClass(cls):
        cls.server = make_server(port=0)
        cls.server.RequestHandlerClass.log_message = lambda *args: None
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        # Skip any system proxy: the server is on this machine.
        cls.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def call(self, path, body=None):
        url = f"http://127.0.0.1:{self.server.server_port}{path}"
        data = None if body is None else body.encode()
        try:
            with self.opener.open(urllib.request.Request(url, data=data)) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            with error:
                return error.code, json.load(error)

    def test_get(self):
        self.assertEqual(self.call("/health"), (200, {"status": "ok"}))
        self.assertEqual(len(self.call("/rates?source=sample")[1]["quotes"]), 5)
        self.assertTrue(self.call("/arbitrage?source=sample")[1]["found"])
        self.assertFalse(self.call("/arbitrage?source=sample&fee=0.01")[1]["found"])

    def test_screen(self):
        def status(path):
            url = f"http://127.0.0.1:{self.server.server_port}{path}"
            try:
                with self.opener.open(url) as response:
                    self.assertIn("text/html", response.headers["Content-Type"])
                    return response.status
            except urllib.error.HTTPError as error:
                error.close()
                return error.code

        with patch("arbitrage.page.load_recording", return_value=make_recording()):
            self.assertEqual(status("/?source=recorded&fee=0.001"), 200)
        with patch("arbitrage.api.get_quotes", return_value=rates.load_file("sample")):
            self.assertEqual(status("/?source=forex&pause=1"), 200)
        for path in ("/?source=x", "/?fee=abc", "/?fee=nan", "/?fee=2"):
            self.assertEqual(status(path), 400)
        with patch("arbitrage.api.get_quotes", side_effect=RatesUnavailable("down")), \
                patch("arbitrage.api.price_stream", return_value=SilentStream()):
            self.assertEqual(status("/"), 502)
            self.assertEqual(status("/?source=india"), 502)

    def test_live_page_keeps_adding_screens(self):
        calls = []

        def prices(source):
            calls.append(source)
            if len(calls) == 2:
                raise RatesUnavailable("one lost connection")
            return rates.load_file("snapshot")

        url = f"http://127.0.0.1:{self.server.server_port}/?source=binance"
        with patch("arbitrage.api.get_quotes", side_effect=prices), \
                patch("arbitrage.api.add_day_prices", side_effect=lambda quotes: quotes), \
                patch("arbitrage.api.add_history", side_effect=lambda quotes: quotes), \
                patch("arbitrage.api.price_stream", return_value=SilentStream()), \
                patch.dict("arbitrage.api.STREAM_SECONDS", binance=0), patch("arbitrage.api.STREAM_UPDATES", 4):
            with self.opener.open(url) as response:
                page = response.read().decode()
            for i in range(4):
                self.assertEqual(page.count(f'id="view{i}"'), 1)
            self.assertIn('http-equiv="refresh"', page)
            with self.opener.open(url + "&pause=1") as response:
                paused = response.read().decode()
        self.assertNotIn('id="view1"', paused)
        self.assertIn("Resume", paused)

    def test_forex_page_updates_and_visitors_share_requests(self):
        url = f"http://127.0.0.1:{self.server.server_port}/?source=forex"
        with patch("arbitrage.api.get_quotes", return_value=rates.load_file("sample")) as asked, \
                patch.dict("arbitrage.api.STREAM_SECONDS", forex=0), patch("arbitrage.api.STREAM_UPDATES", 3):
            with self.opener.open(url) as response:
                page = response.read().decode()
        self.assertEqual(page.count("LIVE FOREX RATES"), 3)
        self.assertEqual(asked.call_count, 1)

    def test_a_silent_visitor_is_disconnected(self):
        with patch.object(Handler, "timeout", 0.2):
            with socket.create_connection(("127.0.0.1", self.server.server_port), timeout=5) as visitor:
                self.assertEqual(visitor.recv(10), b"")

    def test_live_history_is_added_and_kept(self):
        rows = [[0, "1", "1", "1", str(price), "0", 0, "500", 0, "0", "0", "0"] for price in (1, 2, 3)]
        quotes = [{"base": "ETH", "quote": "BTC", "bid": 4, "ask": 4}]
        self.addCleanup(rates.history_cache.clear)
        with patch("arbitrage.rates.urllib.request.urlopen",
                   side_effect=lambda *a, **k: io.BytesIO(json.dumps(rows).encode())) as web:
            rates.add_history(quotes)
            rates.add_history(quotes)
        self.assertEqual(web.call_count, 1)
        self.assertEqual(quotes[0]["history"], {"close": [1, 2, 3, 4], "volume": [500, 500, 500]})

    def test_history_failure_is_not_fatal(self):
        quotes = [{"base": "ETH", "quote": "BTC", "bid": 4, "ask": 4}]
        with patch("arbitrage.rates.urllib.request.urlopen", side_effect=OSError("down")):
            rates.add_history(quotes)
        self.assertNotIn("history", quotes[0])

    def test_post(self):
        quotes = [{"base": a, "quote": b, "bid": 2, "ask": 2} for a, b in ("AB", "BC", "CA")]
        status, result = self.call("/arbitrage", json.dumps({"quotes": quotes, "fee": 0}))
        self.assertEqual(status, 200)
        self.assertAlmostEqual(result["loops"][0]["profit_percent"], 700)

    def test_errors(self):
        self.assertEqual(self.call("/nope")[0], 404)
        for path in ("?source=x", "?source=sample&fee=abc", "?source=sample&fee=nan", "?source=sample&max_loops=0"):
            self.assertEqual(self.call("/arbitrage" + path)[0], 400)
        for body in ("not json", "[]", "{}", '{"quotes": 5}', '{"quotes": [], "fee": "x"}'):
            self.assertEqual(self.call("/arbitrage", body)[0], 400)

    def test_provider_down(self):
        with patch("arbitrage.api.get_quotes", side_effect=RatesUnavailable("down")):
            self.assertEqual(self.call("/arbitrage?source=binance")[0], 502)
