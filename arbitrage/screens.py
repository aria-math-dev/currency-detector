"""One live screen, drawn once and shown to everybody who looks at it.

Drawing is the expensive part. So each (source, fee) has one thread that draws,
and every visitor just receives the same finished HTML.
"""

import threading
import time

from arbitrage.formats import middle_price
from arbitrage.page import live_update
from arbitrage.rates import RatesUnavailable

MOST_SCREENS = 12      # different ones at the same time
MOST_VISITORS = 500    # each holds a connection open
IDLE_SECONDS = 20      # keep drawing this long after the last visitor left


class Busy(Exception):
    """Too many visitors."""


class Screen(threading.Thread):
    def __init__(self, source, fee, get_quotes, get_speed, pause):
        super().__init__(daemon=True)
        self.source, self.fee = source, fee
        self.get_quotes, self.get_speed, self.pause = get_quotes, get_speed, pause
        self.news = threading.Condition()
        self.number = -1           # of the newest update
        self.html = b""
        self.error = None          # why the first update could not be made
        self.stopped = False
        self.wanted = time.monotonic()

    def run(self):
        quotes, seats = [], None
        try:
            while time.monotonic() - self.wanted < IDLE_SECONDS:
                before = {(quote["base"], quote["quote"]): middle_price(quote) for quote in quotes}
                try:
                    quotes = self.get_quotes(self.source)
                except RatesUnavailable:
                    if self.number < 0:
                        raise
                else:   # otherwise keep showing the last prices and try again
                    for quote in quotes:
                        quote["last"] = before.get((quote["base"], quote["quote"]))
                    html, seats = live_update(self.source, self.number + 1, quotes, self.fee, seats, self.get_speed())
                    with self.news:
                        self.number += 1
                        self.html = html.encode()
                        self.news.notify_all()
                time.sleep(self.pause)
        except Exception as error:   # whatever it is, waiting visitors must hear of it
            self.error = error
        finally:
            with self.news:
                self.stopped = True
                self.news.notify_all()

    def after(self, number):
        """Wait for an update newer than this one: (its number, its HTML), or None if there will be none."""
        self.wanted = time.monotonic()
        with self.news:
            self.news.wait_for(lambda: self.number > number or self.stopped, timeout=30)
            if self.number > number:
                return self.number, self.html
        if self.error is not None:
            raise self.error
        return None


class Screens:
    def __init__(self):
        self.lock = threading.Lock()
        self.open = {}         # (source, fee) -> Screen
        self.visitors = 0

    def enter(self, source, fee, *how):
        """The running screen for this market and fee, or a new one."""
        with self.lock:
            self.open = {key: screen for key, screen in self.open.items() if not screen.stopped}
            screen = self.open.get((source, fee))
            if self.visitors >= MOST_VISITORS or (screen is None and len(self.open) >= MOST_SCREENS):
                raise Busy("too many visitors right now, please try again in a minute")
            if screen is None:
                screen = self.open[(source, fee)] = Screen(source, fee, *how)
                screen.start()
            screen.wanted = time.monotonic()
            self.visitors += 1
            return screen

    def leave(self):
        with self.lock:
            self.visitors -= 1
