"""Compare the C++ and Python detectors, then measure the low latency engine.

python benchmark.py                      (needs g++)
python benchmark.py logs/prices.txt      only the engine, on real prices from
                                         python main.py watch --prices logs/prices.txt
"""

import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

from arbitrage.detector import find_negative_cycle
from arbitrage.graph import build_edges

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cpp", "main.cpp")
LATENCY = os.path.join(os.path.dirname(SOURCE), "latency.cpp")


def compile_cpp(folder):
    if shutil.which("g++") is None:
        raise RuntimeError("g++ is not installed")
    program = os.path.join(folder, "detector")
    subprocess.run(["g++", "-O2", "-std=c++17", "-o", program, SOURCE], check=True)
    return program


def to_text(edges):
    """Write one market in the format cpp/main.cpp reads."""
    number = {}
    for edge in edges:
        for name in (edge.source, edge.target):
            if name not in number:
                number[name] = len(number)
    lines = [f"{len(number)} {len(edges)}"]
    for edge in edges:
        lines.append(f"{number[edge.source]} {number[edge.target]} {edge.rate!r}")
    return "\n".join(lines) + "\n"


def run_cpp(program, markets, repeats=1):
    """Return (microseconds, edge numbers of the loop) for each market."""
    text = "".join(to_text(edges) for edges in markets)
    output = subprocess.run([program, str(repeats)], input=text, text=True,
                            capture_output=True, check=True).stdout
    results = []
    for line in output.splitlines():
        parts = line.split()
        results.append((float(parts[0]), [int(part) for part in parts[2:]]))
    return results


def make_market(size, with_loop):
    """Every currency quoted against every other, with a 0.1% spread each side."""
    value = [random.uniform(0.01, 100) for _ in range(size)]
    quotes = []
    for a in range(size):
        for b in range(a + 1, size):
            mid = value[a] / value[b]
            quotes.append({"base": f"C{a}", "quote": f"C{b}",
                           "bid": mid * 0.999, "ask": mid * 1.001})
    if with_loop:
        quotes[0]["bid"] *= 1.02
        quotes[0]["ask"] *= 1.02
    return build_edges(quotes)


def time_python(edges, repeats):
    """Best of several runs, in microseconds."""
    best = None
    for _ in range(repeats):
        start = time.perf_counter()
        find_negative_cycle(edges)
        taken = (time.perf_counter() - start) * 1_000_000
        if best is None or taken < best:
            best = taken
    return best


def measure_latency(folder, prices=()):
    program = os.path.join(folder, "latency")
    subprocess.run(["g++", "-O3", "-march=native", "-std=c++17", "-o", program, LATENCY], check=True)
    subprocess.run([program, *prices], check=True)


def main():
    random.seed(1)
    if len(sys.argv) > 1:
        with tempfile.TemporaryDirectory() as folder:
            measure_latency(folder, sys.argv[1:2])
        return
    print(f"{'currencies':>10} {'edges':>6} {'loop':>5} {'Python us':>12} {'C++ us':>10} {'speedup':>8}")
    with tempfile.TemporaryDirectory() as folder:
        program = compile_cpp(folder)
        for size in (10, 50, 200):
            for with_loop in (False, True):
                edges = make_market(size, with_loop)
                python_us = time_python(edges, 5)
                # Best of 5 as well, each averaged over many searches.
                cpp_us = min(run_cpp(program, [edges], 100)[0][0] for _ in range(5))
                print(f"{size:>10} {len(edges):>6} {'yes' if with_loop else 'no':>5} "
                      f"{python_us:>12,.1f} {cpp_us:>10,.2f} {python_us / cpp_us:>7,.0f}x")
        print()
        measure_latency(folder)


if __name__ == "__main__":
    main()
