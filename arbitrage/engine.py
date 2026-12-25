"""Runs the search in C++ when it has been built, and in Python when it has not.

    python main.py build      compiles cpp/library.cpp (needs g++)

Both give the same loops. detector.py is the version to read first.
"""

import ctypes
import math
import os
import shutil
import subprocess
import sys
import threading

from arbitrage import detector

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cpp")
SOURCES = [os.path.join(FOLDER, name) for name in ("library.cpp", "engine.h")]
LIBRARY = os.path.join(FOLDER, "build", "engine.dll" if sys.platform == "win32" else "engine.so")
MAX_TRADES = detector.MAX_TRADES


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
            ("engine_new", handle, [whole, whole, numbers, numbers]),
            ("engine_free", None, [handle]),
            ("engine_set", None, [handle, whole, decimals]),
            ("engine_best", whole, [handle, whole, whole, decimal, numbers, numbers]),
            ("engine_break_even", decimal, [handle]),
            ("engine_weight", decimal, [handle, whole, numbers]),
            ("engine_tick", whole, [handle, whole, decimal, decimals, numbers])]:
        function = getattr(library, name)
        function.restype, function.argtypes = result, takes
    return library


library = load()


class TooLarge(ValueError):
    """This market has too many loops to list."""


class Engine:
    """The C++ engine for one set of trades. Rates can change, the trades cannot."""

    def __init__(self, trades):
        names = {}
        for trade in trades:
            for name in trade:
                names.setdefault(name, len(names))
        count = len(trades)
        self.count = count
        self.handle = library.engine_new(
            len(names), count, (ctypes.c_int * count)(*(names[source] for source, _ in trades)),
            (ctypes.c_int * count)(*(names[target] for _, target in trades)))
        if not self.handle:
            raise TooLarge("this market has too many loops to list")

    def __del__(self):
        if library is not None and getattr(self, "handle", None):   # library is gone while Python shuts down
            library.engine_free(self.handle)

    def set(self, rates):
        library.engine_set(self.handle, self.count, (ctypes.c_double * self.count)(*rates))

    def best(self, want, shortest=1, limit=-detector.EPSILON):
        """The best loops, as lists of trade numbers. By default only those that pay."""
        trades = (ctypes.c_int * (MAX_TRADES * want))()
        lengths = (ctypes.c_int * want)()
        found = library.engine_best(self.handle, want, shortest, limit, trades, lengths)
        return [trades[MAX_TRADES * i:MAX_TRADES * i + lengths[i]] for i in range(found)]

    def break_even(self):
        return library.engine_break_even(self.handle)

    def weight(self, trades):
        """Sum of the weights of these trades. Below zero means they pay."""
        return library.engine_weight(self.handle, len(trades), (ctypes.c_int * len(trades))(*trades))

    def tick(self, trade, rate):
        """One new rate: (weight of the best loop using this trade, its trade numbers)."""
        weight = ctypes.c_double()
        trades = (ctypes.c_int * MAX_TRADES)()
        length = library.engine_tick(self.handle, trade, rate, ctypes.byref(weight), trades)
        return weight.value, trades[:length]


engines = {}   # trades -> Engine, because listing the loops is the slow part
using = threading.Lock()   # an engine holds one set of rates, so one question at a time


def ask(edges, question):
    """Load these rates into the engine for these trades, then return question(engine).

    Also returns the edges, in the order the engine numbers them. The lock is
    held for both steps. Without it, a second visitor with another fee could
    change the rates between loading and asking.
    """
    best = {}
    for edge in edges:   # with several edges for one trade, only the best rate matters
        trade = (edge.source, edge.target)
        if trade not in best or edge.rate > best[trade].rate:
            best[trade] = edge
    key = tuple(best)
    chosen = list(best.values())
    with using:
        engine = engines.pop(key, None) or Engine(key)
        while len(engines) >= 8:
            del engines[next(iter(engines))]   # the one unused for longest
        engines[key] = engine
        engine.set([edge.rate for edge in chosen])
        return question(engine), chosen


def find_arbitrage(edges, max_loops=5):
    """Same answer as detector.find_arbitrage, also for markets with too many loops to list."""
    if library is None or not edges:
        return detector.find_arbitrage(edges, max_loops)
    try:
        loops, chosen = ask(edges, lambda engine: engine.best(max_loops))
        cycles = [[chosen[i] for i in loop] for loop in loops]
    except TooLarge:
        cycles = []
    if not cycles:
        # No short loop pays, or there are too many to list. Bellman-Ford does
        # not list loops, so it can still say if one of any length pays.
        cycle = detector.find_negative_cycle(edges)
        cycles = [cycle] if cycle else []
    return [detector.describe_loop(cycle) for cycle in cycles]


def break_even_fee(edges_without_fee):
    """Same answer as detector.break_even_fee."""
    if library is None or not edges_without_fee:
        return detector.break_even_fee(edges_without_fee)
    return ask(edges_without_fee, lambda engine: engine.break_even())[0]


def rank_loops(edges, want=8):
    """The best loops of 3 or 4 trades, whether they pay or lose money.

    Loops of 2 trades are left out: buying and selling the same pair only ever
    loses the spread.
    """
    if library is not None and edges:
        numbers, chosen = ask(edges, lambda engine: engine.best(want, 3, math.inf))
        loops = [[chosen[i] for i in loop] for loop in numbers]
    else:
        loops = [loop for loop in detector.all_profitable_loops(edges, lowest=0) if len(loop) >= 3]
        loops.sort(key=lambda loop: sum(edge.weight for edge in loop))
    return [detector.describe_loop(loop) for loop in loops[:want]]
