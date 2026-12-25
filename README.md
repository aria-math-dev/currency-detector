# Currency Arbitrage Detector

**[Open the demo](https://aria-math-dev.github.io/currency-arbitrage-detector/)** (simulated prices)

![The trading screen: a loop opens, closes, and another one opens](docs/demo.gif)

Finds loops of currency trades that end with more money than they started with, after the spread, fees and order size. It uses Bellman-Ford negative cycle detection.

**Result so far:** in a five-minute live test on Binance, all 61 scans had a profitable loop before fees, and none had one after a 0.1% fee per trade. The best loop could survive a fee of 0.0265%.

Python standard library only, plus a C++ version of the detector. No JavaScript.

## Run

```
python main.py serve                         # trading screen and REST API on http://127.0.0.1:8000
python main.py scan --source binance         # one live scan (also: forex, snapshot, sample)
python main.py scan --source binance --depth # use deeper order book prices too
python main.py log --days 7 --every 5        # record live prices
python main.py study                         # turn the recording into results on the screen
python benchmark.py                          # C++ against Python (needs g++)
python -m unittest                           # tests
```

`--fee 0.001` means 0.1% per trade. For live prices on the screen, open `http://127.0.0.1:8000/?source=binance`.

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
| `cpp/detector.h` | the same detection in C++ |

## Results

Five minutes of live Binance prices (24 Dec 2026, 19:05 to 19:10 UTC, about 97 pairs, a scan every 5 seconds):

| Measured | Result |
|---|---|
| Scans with a loop before fees | 61 of 61 |
| Those loops still paying one second later, before fees | 48 of 61 |
| Scans with a loop after a 0.1% fee | 0 of 61 |

Five minutes is a check, not a study. `log` and `study` exist to measure a week.

**Speed.** One detection among 200 currencies (39,800 edges) takes 9.2 ms in Python and 0.06 ms in C++ (2.1 GHz Xeon, `g++ -O2`, search only). Checking for a cycle after every pass, instead of always running V passes, cut the C++ time from 5.9 ms.

**Checked by:** brute force on 500 random markets for Python, and Python against C++ on 500 more. Every push also runs a live test against Binance.

## REST API

| Request | Returns |
|---|---|
| `GET /arbitrage?source=binance&fee=0.001` | best loops |
| `POST /arbitrage` | best loops in your own quotes: `{"fee": 0, "quotes": [{"base", "quote", "bid", "ask"}]}` |
| `GET /rates?source=binance` | the quotes in use |
| `GET /health` | status |

Bad input returns 400. If Binance cannot be reached, 502.

## Limits

- The demo opens on simulated forex, including the rupee, with planted loops and pretend money. Binance has no USD/INR pair, so INR appears only there. Real prices need `python main.py serve`.
- Prices are already a little old when they arrive, and can move between trades.
- Every scan searches the whole graph again instead of only what changed.
- Exchange minimum order sizes are not checked.
- It detects. It does not trade.
