# Currency Arbitrage Detector

**[Open the demo](https://aria-math-dev.github.io/currency-arbitrage-detector/)** (simulated prices)

![The trading screen: a loop opens, closes, and another one opens](docs/demo.gif)

Finds loops of currency trades that end with more money than they started with, after the spread, fees and order size. It uses Bellman-Ford negative cycle detection.

**Result so far:** in a five-minute live test on Binance, all 61 scans had a profitable loop before fees, and none had one after a 0.1% fee per trade. The best loop could survive a fee of 0.0265%.

**C++** does the searching: 143 nanoseconds (median) from a new price to the best loop that uses it. **Python** downloads prices, draws the screen and studies the results, using only its standard library. No JavaScript.

## Run

On Windows, double-click `start.bat`. Or use the commands:

```
python main.py build                         # optional: compile the C++ engine (needs g++)
python main.py serve                         # trading screen and REST API on http://127.0.0.1:8000
python main.py scan --source binance         # one live scan (also: forex, snapshot, sample)
python main.py scan --source binance --depth # use deeper order book prices too
python main.py watch --fee 0.0002 --minutes 5 # time every gap, price by price (needs build)
python main.py log --days 7 --every 5        # record live prices
python main.py study                         # turn the recording into results on the screen
python benchmark.py                          # speed measurements (needs g++)
python -m unittest                           # tests
```

`--fee 0.001` means 0.1% per trade. Without `build`, everything still works in Python, only slower. For live prices on the screen, open `http://127.0.0.1:8000/?source=binance`.

## How it works

1. Currencies are nodes. Each quote gives two edges: sell at `bid`, buy at `1 / ask`, both reduced by the fee.
2. A loop pays when its rates multiply to more than 1.
3. Give each edge the weight `-log(rate)`. Multiplying becomes adding, so a loop pays when its weights add up to **less than 0**: a negative cycle. Dijkstra cannot find these, because it assumes no negative weights.
4. Bellman-Ford improves distances pass by pass and remembers which edge last improved each node. After each pass, those links are followed backwards. If they return to a node already on the walk, that is a negative cycle.
5. Only then does a full search rank every loop of up to 4 trades.

Detection takes `O(V * E)` at worst, but stops at the first pass that finds a cycle or changes nothing.

**Order size.** If a trade accepts at most `C`, and 1 starting unit has grown to `m` by then, you can start with at most `C / m`. The smallest limit in the loop decides.

| Read first | What it does |
|---|---|
| `arbitrage/graph.py` | quotes to edges |
| `arbitrage/detector.py` | finds and ranks loops |
| `cpp/engine.h` | the low latency engine |

## Results

Five minutes of live Binance prices (24 Dec 2026, 19:05 to 19:10 UTC, about 97 pairs, a scan every 5 seconds):

| Measured | Result |
|---|---|
| Scans with a loop before fees | 61 of 61 |
| Those loops still paying one second later, before fees | 48 of 61 |
| Scans with a loop after a 0.1% fee | 0 of 61 |

Five minutes is a check, not a study. `log` and `study` exist to measure a week.

## Low latency engine

A new price can only change loops that use that trade. So `cpp/engine.h` lists every loop of up to 4 trades once, and after each price adds up only the loops that use it. The other trades of those loops sit side by side in memory, so it reads straight through. That part allocates no memory, takes no locks and makes no system calls.

17 currencies, 97 pairs, 4,199 loops, one million simulated prices, 2.1 GHz Xeon cloud machine:

| Nanoseconds per price | Median | 99% | 99.9% |
|---|---|---|---|
| Engine: best loop that uses this price | 143 | 203 | 455 |
| Bellman-Ford in C++: does any loop exist | 333 | 765 | 1,108 |

The times include about 22 ns for reading the clock. Listing the loops takes 0.3 ms, once.

In the app, searching and ranking one full set of prices takes 0.05 ms with the engine and 7.9 ms in Python. ## Streaming prices

`arbitrage/stream.py` keeps one WebSocket open to Binance, which pushes every price change for all 97 pairs. It is a small client written with the standard library, and it reconnects by itself. The live screen reads from it and redraws every second.

`python main.py watch` gives each price straight to the engine and times how long loops stay open, in milliseconds. A gap only counts towards the length statistics if it was seen from start to finish.

**Checked by:** brute force on 500 random markets for Python, Bellman-Ford in C++ against Python on 500, and the engine against Python on 300 markets and 400 single prices. Every push also runs a live test against Binance.

## REST API

| Request | Returns |
|---|---|
| `GET /arbitrage?source=binance&fee=0.001` | best loops |
| `POST /arbitrage` | best loops in your own quotes: `{"fee": 0, "quotes": [{"base", "quote", "bid", "ask"}]}` |
| `GET /rates?source=binance` | the quotes in use |
| `GET /health` | status |

Bad input returns 400. If Binance cannot be reached, 502.

## Limits

- The demo opens on simulated forex, including the rupee, with planted loops and pretend money. It starts from real European Central Bank rates of 24 December 2026; every price after that is made up. Binance has no USD/INR pair, so INR appears only there. Real prices need `python main.py serve`.
- Prices are already a little old when they arrive, and can move between trades.
- Exchange minimum order sizes are not checked.
- It detects. It does not trade.
