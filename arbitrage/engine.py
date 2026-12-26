"""Runs the search in C++ when it has been built, and in Python when it has not.

    python main.py build      compiles cpp/library.cpp (needs g++)

Both give the same loops. search.py is the version to read first.
"""

import ctypes
import math
import os
import shutil
import subprocess
import sys

from arbitrage import detector, search

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cpp")
SOURCES = [os.path.join(FOLDER, name) for name in ("library.cpp", "engine.h", "history.h", "search.h", "waiting.h")]
LIBRARY = os.path.join(FOLDER, "build", "engine.dll" if sys.platform == "win32" else "engine.so")
MOST_STEPS = 3_000_000   # about 30 milliseconds, only reached in very wild markets


def build():
    if shutil.which("g++") is None:
        raise RuntimeError("g++ is not installed, so the Python version will be used")
    os.makedirs(os.path.dirname(LIBRARY), exist_ok=True)
    command = ["g++", "-O3", "-march=native", "-std=c++17", "-shared", "-fPIC", "-o", LIBRARY, SOURCES[0]]
    if sys.platform == "win32":
        command.insert(1, "-static")   # so it runs without g++'s own DLL files
    subprocess.run(command, check=True)


def load():
    """Return the C++ library, or None if it is missing, outdated or does not fit this Python."""
    if not os.path.exists(LIBRARY):
        return None
    if any(os.path.getmtime(source) > os.path.getmtime(LIBRARY) for source in SOURCES):
        return None
    try:
        library = ctypes.CDLL(LIBRARY)
    except OSError:
        return None
    numbers, decimals = ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_double)
    handle, whole, decimal = ctypes.c_void_p, ctypes.c_int, ctypes.c_double
    for name, result, takes in [
            ("market_new", handle, [whole, whole, numbers, numbers]),
            ("market_free", None, [handle]),
            ("market_set", None, [handle, decimals]),
            ("market_search", whole, [handle, whole, whole, decimal, ctypes.c_longlong,
                                      decimals, numbers, numbers, numbers]),
            ("market_lowest_average", decimal, [handle]),
            ("market_listen", whole, [handle]),
            ("market_tick", whole, [handle, whole, decimal, decimals, numbers]),
            ("history_day", ctypes.c_longlong, [whole, whole, numbers, numbers, whole, decimals, whole, whole,
                                                decimals, decimals, decimals, numbers]),
            ("waiting_day", None, [whole, whole, numbers, numbers, whole, decimals, decimals, decimals, decimals,
                                   whole, decimals, whole, whole, decimals])]:
        function = getattr(library, name)
        function.restype, function.argtypes = result, takes
    return library


library = load()


class Market:
    """The C++ code for one set of trades. Rates can change, the trades cannot."""

    def __init__(self, trades, rates):
        names = {}
        for trade in trades:
            for name in trade:
                names.setdefault(name, len(names))
        self.nodes = len(names)
        self.count = len(trades)
        self.handle = library.market_new(
            self.nodes, self.count, (ctypes.c_int * self.count)(*(names[source] for source, _ in trades)),
            (ctypes.c_int * self.count)(*(names[target] for _, target in trades)))
        self.set(rates)

    def __del__(self):
        if library is not None and getattr(self, "handle", None):   # library is gone while Python shuts down
            library.market_free(self.handle)

    def set(self, rates):
        library.market_set(self.handle, (ctypes.c_double * self.count)(*rates))

    def search(self, want, shortest=2, limit=-detector.EPSILON, steps=None):
        """Return (loops, finished). Each loop is (weight, trade numbers), best first.

        By default only loops that pay. Every loop of up to `finished` trades was considered.
        """
        weights, lengths = (ctypes.c_double * want)(), (ctypes.c_int * want)()
        trades, finished = (ctypes.c_int * (want * self.nodes))(), ctypes.c_int()
        found = library.market_search(self.handle, want, shortest, limit, steps or MOST_STEPS,
                                      weights, trades, lengths, ctypes.byref(finished))
        loops = [(weights[i], trades[i * self.nodes:i * self.nodes + lengths[i]]) for i in range(found)]
        return loops, finished.value

    def lowest_average_weight(self):
        return library.market_lowest_average(self.handle)

    def listen(self):
        """Get ready for tick(). False if this market has too many loops to list."""
        return bool(library.market_listen(self.handle))

    def tick(self, trade, rate):
        """One new rate: (weight, trades) of the best loop of up to 4 trades that uses it."""
        weight = ctypes.c_double()
        trades = (ctypes.c_int * 4)()
        length = library.market_tick(self.handle, trade, rate, ctypes.byref(weight), trades)
        return weight.value, trades[:length]


def best_loops(edges, want, shortest, limit):
    """Same answer as search.best_loops. Nothing is shared, so many visitors can ask at once."""
    if library is None or not edges:
        loops, finished = search.best_loops(edges, want, shortest, limit)
    else:
        chosen = search.best_edges(edges)
        found, finished = Market(chosen, [edge.rate for edge in chosen.values()]).search(want, shortest, limit)
        chosen = list(chosen.values())
        loops = [[chosen[trade] for trade in trades] for _, trades in found]
    # A loop has no beginning. Show it from the currency that the market lists first.
    order = {}
    for edge in edges:
        order.setdefault(edge.source, len(order))
    return [turn_loop(loop, min(loop, key=lambda edge: order[edge.source])) for loop in loops], finished


def turn_loop(loop, first):
    place = loop.index(first)
    return loop[place:] + loop[:place]


def find_arbitrage(edges, max_loops=5):
    """The most profitable loops of any length, best first."""
    loops, _ = best_loops(edges, max_loops, 2, -detector.EPSILON)
    if not loops:
        # Normally this finds nothing either. But it cannot run out of steps,
        # so in a very wild market it still notices that something pays.
        cycle = detector.find_negative_cycle(edges)
        loops = [cycle] if cycle else []
    return [detector.describe_loop(loop) for loop in loops]


def rank_loops(edges, want=8):
    """Return (loops, finished): the best loops, whether they pay or lose money.

    Loops of 2 trades are left out: buying and selling the same pair only ever
    loses the spread. Every loop of up to `finished` trades was considered.
    """
    loops, finished = best_loops(edges, want, 3, math.inf)
    return [detector.describe_loop(loop) for loop in loops], finished


def loops_through(edges, currency, want=3):
    """The best loops of 3 trades that go through this currency, paying or not."""
    best = search.best_edges(edges)
    loops = []
    for (source, target), first in best.items():
        if source == currency:
            for (middle, end), second in best.items():
                if middle == target and (end, currency) in best and end != currency:
                    loops.append([first, second, best[(end, currency)]])
    loops.sort(key=lambda loop: sum(edge.weight for edge in loop))
    return [detector.describe_loop(loop) for loop in loops[:want]]


def break_even_fee(edges_without_fee):
    """Highest fee per trade (a fraction) at which some loop, however long, still breaks even."""
    if not edges_without_fee:
        return 0.0
    if library is None:
        lowest = search.lowest_average_weight(edges_without_fee)
    else:
        chosen = search.best_edges(edges_without_fee)
        lowest = Market(chosen, [edge.rate for edge in chosen.values()]).lowest_average_weight()
    return max(0.0, -math.expm1(lowest))
