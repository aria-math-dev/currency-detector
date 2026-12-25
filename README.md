# Currency Arbitrage Detector

**[Open the demo](https://aria-math-dev.github.io/currency-arbitrage-detector/)** (simulated prices)

![The trading screen: a loop opens, closes, and another one opens](docs/demo.gif)

Finds loops of currency trades that end with more money than they started with, after the spread, fees and order size. It uses Bellman-Ford negative cycle detection.

**Result:** the loops are real, the money is not. In five minutes of live Binance prices at a 0.01% fee, 141 gaps opened. Pretend trades sent the instant a gap opened made $0.52 in total. Sent 50 ms later, the same trades lost $0.11. At a fee of 0.02% there were no loops at all.

**C++** does the searching: about 0.2 microseconds from a new price to the best loop that uses it. **Python** downloads prices, draws the screen and studies the results, using only its standard library. No JavaScript.

## Run

On Windows, double-click `start.bat`. Or use the commands:

```
python main.py build                         # optional: compile the C++ engine (needs g++)
python main.py serve                         # trading screen and REST API on http://127.0.0.1:8000
python main.py scan --source binance         # one live scan (also: forex, snapshot, sample)
python main.py scan --source binance --depth # use deeper order book prices too
python main.py watch --fee 0.0001 --minutes 5 # time every gap and pretend to trade it (needs build)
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
5. Bellman-Ford stops at the first loop it meets, which is rarely the best. So a second search ranks every loop of up to 4 trades.

**Why both?** They answer different questions. Bellman-Ford says whether a loop of *any* length pays, without listing loops. The ranking says which one is best, but the list grows too fast beyond 4 trades. The screen shows both answers. If only a loop of 5 or more trades pays, Bellman-Ford is the one that finds it.

Detection takes `O(V * E)` at worst, but stops at the first pass that finds a cycle or changes nothing.

**Order size.** If a trade accepts at most `C`, and 1 starting unit has grown to `m` by then, you can start with at most `C / m`. The smallest limit in the loop decides.

| Read first | What it does |
|---|---|
| `arbitrage/graph.py` | quotes to edges |
| `arbitrage/detector.py` | finds and ranks loops |
| `cpp/engine.h` | the low latency engine |
| `arbitrage/paper.py` | pretend trades with delay, order minimums and rounding |

## Results

Five minutes of live Binance prices, 25 December 2026, 06:50 to 06:55 UTC: 132,982 prices, 97 pairs.

**Does a loop pay?** Two measurements ran at the same time, so they should agree, and they nearly do:

| Fee per trade | Recorded every 5 seconds (61 scans) | Every single price |
|---|---|---|
| 0% | 100% of scans | |
| 0.01% | 72.1% of scans | 70.2% of the time |
| 0.02% or more | 0% of scans | |

**Could you have taken the money?** At a 0.01% fee, each of 140 gaps was traded on paper with up to $1,000, limited by the sizes on offer:

| Trades sent after | Refused as too small | Made money | Total |
|---|---|---|---|
| 0 ms | 12 | 128 | +$0.52 |
| 50 ms | 14 | 91 | −$0.11 |
| 200 ms | 17 | 69 | −$0.19 |
| 1 second | 17 | 52 | −$0.47 |

The median gap closed after 103 ms. A second run ten minutes later said the same: +$0.46 at once, −$0.16 after 50 ms, over 111 gaps. That is ten minutes of one day, so it is a check, not a study: another run of two minutes that morning had a loop paying 95.6% of the time. `log` and `study` exist to measure a week.

## Low latency engine

A new price can only change loops that use that trade. So `cpp/engine.h` lists every loop of up to 4 trades once, and after each price adds up only the loops that use it. The other trades of those loops sit side by side in memory, so it reads straight through. That part allocates no memory, takes no locks and makes no system calls.

265,964 rates from the live run above, replayed on a GitHub Actions machine (17 currencies, 4,703 loops):

| Nanoseconds per price | Median | 99% | 99.9% |
|---|---|---|---|
| Engine: best loop that uses this price | 180 | 220 | 240 |
| Engine, after other work has filled the processor's caches | 600 | 978 | 2,713 |
| Bellman-Ford in C++, back to back: does any loop exist | 576 | 1,055 | 2,745 |

The first row is the best case: prices arrive back to back, so everything is still in the cache. Real prices come milliseconds apart, so the second row is closer to the truth. Neither includes the network. In the running app, with Python around it, a price takes 9.1 microseconds (median). The clock itself takes about 22 ns.

`python benchmark.py` measures the same on made-up prices. `watch --prices logs/prices.txt` followed by `python benchmark.py logs/prices.txt` does it on real ones.

## Streaming prices

`arbitrage/stream.py` keeps one WebSocket open to Binance, which pushes every price change for all 97 pairs. It is a small client written with the standard library, and it reconnects by itself. The live screen reads from it and redraws every second.

`python main.py watch` gives each price straight to the engine and times how long loops stay open, in milliseconds. A gap only counts towards the length statistics if it was seen from start to finish. It also pretends to trade each new gap after 0, 50, 200 and 1,000 ms, using Binance's own order minimums and size steps.

**Checked by:** brute force on 500 random markets for Python, Bellman-Ford in C++ against Python on 500, and the engine against Python on 300 markets and 400 single prices, and two visitors with different fees at the same time. Every push also runs a live test against Binance.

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
- Prices of different pairs arrive at slightly different moments, and Binance sends no timestamp with them. So some very short gaps may never have existed. The delayed pretend trades are the check on that.
- Pretend trades assume all trades of a loop fill at the best price, at the same moment, and that nobody else wants them. Real results would be worse.
- Ranking stops at 4 trades, and at 5 million loops. Beyond that, only Bellman-Ford answers.
- It detects. It does not trade.
