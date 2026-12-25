import base64
import io
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from arbitrage import rates
from arbitrage.api import Handler, live_quotes, make_server, newest, screens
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
        idle = patch("arbitrage.screens.IDLE_SECONDS", 0.5)   # so no screen lives on after its test
        idle.start()
        self.addCleanup(idle.stop)
        self.addCleanup(self.wait_for_screens)
        newest.clear()
        screens.open.clear()

    def wait_for_screens(self):
        for screen in screens.open.values():
            screen.join()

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
        status, health = self.call("/health")
        self.assertEqual((status, health["status"], health["visitors"]), (200, "ok", 0))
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

        rupee = {"base": "BTC", "quote": "INR", "bid": 4_800_000, "ask": 4_810_000}
        url = f"http://127.0.0.1:{self.server.server_port}/?source=all"
        with patch("arbitrage.api.get_quotes", side_effect=prices), \
                patch("arbitrage.api.fetch_rupee", side_effect=lambda: [dict(rupee)]), \
                patch("arbitrage.api.add_day_prices", side_effect=lambda quotes: quotes), \
                patch("arbitrage.api.add_history", side_effect=lambda quotes: quotes), \
                patch("arbitrage.api.price_stream", return_value=SilentStream()), \
                patch.dict("arbitrage.api.STREAM_SECONDS", all=0.05), patch("arbitrage.api.STREAM_UPDATES", 4):
            with self.opener.open(url) as response:
                page = response.read().decode()
            shown = [int(number) for number in re.findall(r'<div class="view flow" id="view(\d+)">', page)]
            self.assertEqual(len(shown), 4)
            for number in shown[:-1]:
                self.assertIn(f"#view{number}{{display:none}}", page)
            self.assertNotIn(f"#view{shown[-1]}{{", page)
            self.assertIn(">INR</text>", page)
            self.assertIn('http-equiv="refresh"', page)
            with self.opener.open(url + "&pause=1") as response:
                paused = response.read().decode()
        self.assertNotIn('id="view1"', paused)
        self.assertIn("Resume", paused)

    def test_no_rupee_is_better_than_no_screen(self):
        with patch("arbitrage.api.get_quotes", side_effect=lambda source: rates.load_file("snapshot")), \
                patch("arbitrage.api.fetch_rupee", side_effect=RatesUnavailable("down")), \
                patch("arbitrage.api.add_day_prices"), patch("arbitrage.api.add_history"), \
                patch("arbitrage.api.price_stream", return_value=SilentStream()):
            self.assertEqual(len(live_quotes("all")), 33)

    def test_visitors_share_one_drawing(self):
        url = f"http://127.0.0.1:{self.server.server_port}/?source=forex&fee=0.0003"
        drawn = []

        def draw(*parts):
            drawn.append(1)
            return f'<div id="view{parts[1]}">LIVE</div>', None

        def visit(_):
            with self.opener.open(url) as response:
                return response.read().decode().count("LIVE")

        with patch("arbitrage.api.get_quotes", side_effect=lambda source: rates.load_file("sample")), \
                patch("arbitrage.screens.live_update", side_effect=draw), \
                patch.dict("arbitrage.api.STREAM_SECONDS", forex=0.2), patch("arbitrage.api.STREAM_UPDATES", 4):
            with ThreadPoolExecutor(max_workers=60) as pool:
                self.assertEqual(set(pool.map(visit, range(60))), {4})
        self.assertLess(len(drawn), 40)   # 60 visitors saw 240 updates
        self.assertEqual(screens.visitors, 0)

    def test_too_many_visitors(self):
        url = f"http://127.0.0.1:{self.server.server_port}/?source=forex"
        with patch("arbitrage.screens.MOST_VISITORS", 0), self.assertRaises(urllib.error.HTTPError) as caught:
            self.opener.open(url)
        self.assertEqual(caught.exception.code, 503)
        caught.exception.close()

    def test_password(self):
        with self.assertRaisesRegex(ValueError, "set a password"):
            make_server("0.0.0.0", 0)
        make_server("127.0.0.1", 0).server_close()
        make_server("0.0.0.0", 0, "secret").server_close()

        def status(path, *login):
            headers = {}
            if login:
                headers["Authorization"] = "Basic " + base64.b64encode(":".join(login).encode()).decode()
            request = urllib.request.Request(f"http://127.0.0.1:{self.server.server_port}{path}", headers=headers)
            try:
                with self.opener.open(request) as response:
                    return response.status
            except urllib.error.HTTPError as error:
                with error:
                    return error.code

        self.addCleanup(setattr, self.server, "password", None)
        self.server.password = "s\u00e9cret"
        with patch("arbitrage.api.time.sleep"):
            self.assertEqual(status("/health"), 401)
            self.assertEqual(status("/health", "me", "wrong"), 401)
            self.assertEqual(status("/arbitrage?source=sample", "me"), 401)
            self.assertEqual(status("/health", "me", "s\u00e9cret"), 200)

    @unittest.skipIf(shutil.which("openssl") is None, "openssl is not installed")
    def test_https(self):
        with tempfile.TemporaryDirectory() as folder:
            certificate, key = os.path.join(folder, "cert.pem"), os.path.join(folder, "key.pem")
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj",
                            "/CN=localhost", "-addext", "subjectAltName=DNS:localhost", "-keyout", key,
                            "-out", certificate], check=True, capture_output=True)
            server = make_server(port=0, certificate=certificate, key=key)
            trusted = ssl.create_default_context(cafile=certificate)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        # Somebody who connects and says nothing must not keep the others waiting.
        with socket.create_connection(("127.0.0.1", server.server_port)):
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                                 urllib.request.HTTPSHandler(context=trusted))
            with opener.open(f"https://localhost:{server.server_port}/health", timeout=5) as response:
                self.assertEqual(json.load(response)["status"], "ok")

    def test_safe_headers(self):
        with self.opener.open(f"http://127.0.0.1:{self.server.server_port}/health") as response:
            self.assertIn("default-src 'none'", response.headers["Content-Security-Policy"])
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")

    def test_forex_page_updates_and_visitors_share_requests(self):
        url = f"http://127.0.0.1:{self.server.server_port}/?source=forex"
        with patch("arbitrage.api.get_quotes", return_value=rates.load_file("sample")) as asked, \
                patch.dict("arbitrage.api.STREAM_SECONDS", forex=0.05), patch("arbitrage.api.STREAM_UPDATES", 3):
            with self.opener.open(url) as response:
                page = response.read().decode()
        self.assertEqual(page.count("LIVE FOREX RATES"), 3)
        self.assertLessEqual(asked.call_count, 1)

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
