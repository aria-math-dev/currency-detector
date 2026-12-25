# Currency Arbitrage Detector

Finds loops of currency conversions that end with more money than they started with, **after spread, fees and order size**.

- **Python** (standard library only): detector, REST API, live price logger
- **C++17**: the same negative cycle detection, for speed
- **Trading screen**: drawn by Python as plain HTML and SVG, no JavaScript

## Run

```
python main.py scan                          # made-up quotes with a planted loop
python main.py scan --source forex           # simulated forex market with a planted loop
python main.py scan --source snapshot        # real Binance prices, 24 Dec 2026
python main.py scan --source binance         # live Binance prices
python main.py scan --source binance --depth # also use deeper order book levels
python main.py serve                         # trading screen and REST API on http://127.0.0.1:8000
python main.py page                          # rebuild docs/index.html from simulated and saved prices
python main.py log --days 7                  # record live prices every minute
python main.py report                        # summarise the recording
python benchmark.py                          # C++ against Python (needs g++)
python -m unittest                           # tests (the C++ tests need g++)
```

`--fee 0.001` means 0.1% per trade (the default).

## How it works

1. Currencies are nodes. Each quote gives two edges: sell at `bid`, buy at `1 / ask`, both reduced by the fee.
2. A loop is profitable when its rates multiply to more than 1.
3. Give each edge the weight `-log(rate)`. Multiplying becomes adding, so profit means the weights sum to **less than 0**: a negative cycle.
4. Bellman-Ford relaxes every edge again and again, remembering which edge last improved each node. After each pass, follow those links backwards. If they lead back to a node already on the same walk, that is a negative cycle.
5. If one exists, a full search tries every loop of up to 4 trades and ranks them by profit.

Dijkstra cannot do this: it assumes no negative weights.

**Complexity.** Detection is `O(V * E)` at worst, but stops at the first pass that finds a cycle or changes nothing. The full search grows quickly with loop length, which is why it is limited to 4 trades and only runs when a loop exists. In the saved real prices, allowing 6 trades finds nothing better.

## The trading screen

It opens on a **simulated** forex market, because free live forex quotes with bid and ask are hard to get. The prices, the volume and the $100,000 paper equity are made up (`arbitrage/simulate.py`); the loop is planted, and the detector finds it like any other. The market plays 40 ticks and starts again: one loop opens and closes, then another. Python works out every tick with the real detector, and CSS shows them in turn. There is no JavaScript.

Use the top left menu to switch to real Binance prices. With `python main.py serve`, the live view adds real price lines and volume. It moves by never finishing: the server keeps the page open and sends a new screen every 2 seconds, which hides the one before.

## What real prices show

33 real Binance pairs, 12 currencies, fetched together:

| Fee per trade | Result |
|---|---|
| 0% | +0.0077%, EUR -> BTC -> USDT -> ETH -> EUR, at most 186 EUR in, 0.014 EUR profit |
| 0.0019% | the last loop disappears |
| 0.1% | nothing |

A five-minute live run on GitHub's servers (24 Dec 2026, 19:05 to 19:10 UTC, about 97 pairs, one scan every 5 seconds):

| Measured | Result |
|---|---|
| Scans with a loop before fees | 61 of 61 |
| Those loops still profitable one second later, before fees | 48 of 61 |
| Scans with a loop after a 0.1% fee | 0 of 61 |
| Highest fee any loop could survive | 0.0265% per trade |

So price gaps are common, and fees are what remove them. Five minutes is a check, not a study: use `log` and `report` to measure a week.

## From a log to results

```
python main.py log --days 7 --every 5 --file logs/week.csv
python main.py study --file logs/week.csv
```

`study` answers three questions and puts the results on the screen under real Binance prices:

- At which fees would a loop have paid, and in how many scans?
- How many loops were still there one second later?
- How long does one loop stay the best one? Only stretches seen from start to end are counted.

## Order size

Quotes can carry `bid_size` and `ask_size` (in the base currency). Each loop then reports `max_start`, `max_profit` and `limited_by`, the trade that sets the limit. If a trade accepts at most `C`, and 1 starting unit has grown to `m` by then, you can start with at most `C / m`. The smallest limit wins. If any size is missing, all three are `null`.

`--depth` goes further. It downloads the order books and finds the amount with the highest profit when larger amounts trade at worse prices.

## Logging live prices

`log` adds one row a minute to `logs/prices.csv`:

- the best loop before fees and after fees
- the break-even fee: the highest fee per trade that some loop could survive
- a recheck: the same loop priced again one second later, because prices move before you can finish trading

A lost connection is recorded as `failed` and logging continues. After Ctrl+C or a restart, run it again to continue the same file; `--days` counts from each start.

## C++ against Python

Time for one detection (step 4), on a 2.1 GHz Xeon cloud machine with `g++ -O2`:

| Currencies | Edges | Loop exists | Python | C++ | Speedup |
|---|---|---|---|---|---|
| 10 | 90 | no | 35 us | 0.26 us | 138x |
| 10 | 90 | yes | 25 us | 0.41 us | 62x |
| 50 | 2,450 | no | 545 us | 4.4 us | 123x |
| 50 | 2,450 | yes | 802 us | 4.0 us | 203x |
| 200 | 39,800 | no | 9.1 ms | 66 us | 137x |
| 200 | 39,800 | yes | 9.2 ms | 61 us | 150x |

Beating Python is expected, and the exact ratio changes between runs. The bigger gain was the algorithm: checking for a cycle after every pass, instead of always running V passes, cut the last C++ row from 5.9 ms to 0.06 ms.

Only detection is timed, not reading input or downloading prices. C++ uses numbered arrays while Python uses dictionaries, so part of the gap is data layout.

## Tests

- Python finds the same best loop (up to 4 trades) as brute force on 500 random markets.
- C++ returns the same cycle as Python on 500 random markets.
- `.github/workflows/check.yml` runs the tests, opens the live screen and records five minutes of live prices on every push.

## API

| Request | Returns |
|---|---|
| `GET /` | trading screen, starts with simulated forex; `?source=binance&fee=0.001` for live prices; live prices update every 2 seconds, `&pause=1` stops that |
| `GET /health` | status |
| `GET /rates?source=sample` | quotes in use |
| `GET /arbitrage?source=sample&fee=0.001&max_loops=5` | best loops found |
| `POST /arbitrage` | best loops in your own quotes |

```
curl -X POST http://127.0.0.1:8000/arbitrage \
  -d '{"fee": 0, "quotes": [{"base": "EUR", "quote": "USD", "bid": 1.0999, "ask": 1.1001}]}'
```

Bad input returns 400. An unreachable rate provider returns 502.

## Limits

- Every scan searches the whole graph again instead of updating only the prices that changed.
- Prices are polled over the internet, so they are already old when they arrive. Real trading firms use faster feeds.
- Exchange minimum order sizes and rounding rules are not checked.
- This is a detector. It does not trade.
