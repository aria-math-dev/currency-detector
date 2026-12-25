# Currency Arbitrage Detector

**[Open the demo](https://aria-math-dev.github.io/currency-arbitrage-detector/)** (real prices, recorded)

![The trading screen: a loop opens, closes, and another one opens](docs/demo.gif)

Finds loops of currency trades that end with more money than they started with, after the spread, fees and order size. It uses Bellman-Ford negative cycle detection, on real prices from three markets:

| Market | Source | Currencies | How it arrives |
|---|---|---|---|
| Crypto | Binance | 17 | pushed, about 500 to 1,700 prices a second |
| Forex | bank rates from TrueFX | 7: USD, EUR, GBP, JPY, CHF, CAD, AUD | asked every 3 seconds |
| Rupee | CoinDCX, an Indian exchange | 13, with INR | asked every 3 seconds |

None of them needs an account or a key.

**Result:** the gaps are real, but you cannot collect them from here. In five minutes of live Binance prices at a 0.01% fee, 362 gaps promised at least one cent each, $12.75 together. Pretend trades with no delay collected $12.64. With 10 ms per order they lost $4.00, because the price was often gone halfway around. At a fee of 0.02% there were no loops at all, and an ordinary Binance account pays 0.1%.

**C++** does the searching: about 0.2 microseconds from a new price to the best loop of up to 4 trades that uses it, and about 40 for the best loops of any length. **Python** downloads prices, draws the screen and studies the results, using only its standard library. No JavaScript.

## Run

On Windows, double-click `start.bat`. Or use the commands:

```
python main.py build                         # optional: compile the C++ engine (needs g++)
python main.py serve                         # trading screen and REST API on http://127.0.0.1:8000
python main.py scan --source binance         # one live scan (also: forex, india)
python main.py scan --source binance --depth # use deeper order book prices too
python main.py watch --fee 0.0001 --minutes 5 # time every gap and pretend to trade it (needs build)
python main.py record                        # record real prices for the public page (needs build)
python main.py log --days 7 --every 5        # record live prices
python main.py study                         # turn the recording into results on the screen
python benchmark.py                          # speed measurements (needs g++)
python -m unittest                           # tests
```

`--fee 0.001` means 0.1% per trade. Without `build`, everything still works in Python, only slower. The screen opens on live Binance prices. Its menu has forex and the rupee.

## How it works

1. Currencies are nodes. Each quote gives two edges: sell at `bid`, buy at `1 / ask`, both reduced by the fee.
2. A loop pays when its rates multiply to more than 1.
3. Give each edge the weight `-log(rate)`. Multiplying becomes adding, so a loop pays when its weights add up to **less than 0**: a negative cycle. Dijkstra cannot find these, because it assumes no negative weights.
4. Bellman-Ford improves distances pass by pass and remembers which edge last improved each node. After each pass, those links are followed backwards. If they return to a node already on the walk, that is a negative cycle.
5. Bellman-Ford stops at the first loop it meets, which is rarely the best. So a second search finds the best ones, of any length.

**The second search.** Trying every loop is hopeless: 17 currencies already allow trillions. Three facts make it quick, and it still never misses one:

- Compare each rate with the middle price. That changes no loop's total, and leaves about half a spread plus the fee as the cost of a trade.
- Going around a loop, there is always a place to start from which the running total never gets above its fair share of the final total. So a path that is already above that share can be dropped.
- The cheapest way back to the start in so many trades is easy to work out if currencies may repeat. A real way back costs at least that much, so a path that cannot get home cheaply enough can be dropped too.

It first tries short loops, then longer ones. Finding the single best loop of any length is NP-hard, so in a very wild market it can run out of steps. Then the screen says up to which length it is complete, and Bellman-Ford still says whether anything pays.

**Break-even fee.** The highest fee any loop could survive follows from the lowest average weight per trade, which Karp's algorithm finds for loops of every length.

Bellman-Ford takes `O(V * E)` at worst, but stops at the first pass that finds a cycle or changes nothing.

**Order size.** If a trade accepts at most `C`, and 1 starting unit has grown to `m` by then, you can start with at most `C / m`. The smallest limit in the loop decides.

| Read first | What it does |
|---|---|
| `arbitrage/graph.py` | quotes to edges |
| `arbitrage/detector.py` | Bellman-Ford |
| `arbitrage/search.py` | the best loops of any length (`cpp/search.h` is the same in C++) |
| `cpp/engine.h` | the low latency engine |
| `arbitrage/paper.py` | pretend trades, one order at a time |

## Results

Five minutes of live Binance prices, 25 December 2026, 07:53 to 07:58 UTC: 514,609 prices, 97 pairs.

**Does a loop pay?** Two measurements ran at the same time, so they should be close:

| Fee per trade | Recorded every 5 seconds (61 scans) | Every single price |
|---|---|---|
| 0% | 100% of scans | |
| 0.01% | 50.8% of scans | 42.8% of the time |
| 0.02% or more | 0% of scans | |

**Could you have taken the money?** Each gap that promised at least one cent was traded on paper, with at most $1,000, choosing the loop with the most dollars and not the highest percentage:

| Time per order | Finished | Broken off halfway | First price already gone | Refused as too small | Total |
|---|---|---|---|---|---|
| 0 ms | 360 | 2 | 0 | 0 | +$12.64 |
| 10 ms | 145 | 210 | 6 | 1 | −$4.00 |
| 50 ms | 61 | 281 | 20 | 0 | −$12.50 |
| 200 ms | 20 | 314 | 24 | 0 | −$21.69 |

Five runs of five minutes, all that day. The market changes a lot, the answer does not:

| Start, UTC | A loop pays at 0.01% | Gaps of a cent or more | 0 ms | 10 ms | 50 ms | 200 ms |
|---|---|---|---|---|---|---|
| 07:35 | 10.5% of the time | 37 | +$0.87 | −$0.22 | −$0.44 | −$0.55 |
| 07:44 | 8.3% of the time | 27 | +$0.86 | −$0.46 | −$0.77 | −$1.33 |
| 07:53 | 42.8% of the time | 362 | +$12.64 | −$4.00 | −$12.50 | −$21.69 |
| 08:20 | 18.6% of the time | 23 | +$0.54 | −$1.46 | −$1.76 | −$1.98 |
| 08:30 | | 193 | +$4.37 | −$0.94 | −$3.80 | −$5.56 |

How a pretend trade works:

- Each order waits for the one before it, because it needs what that one brought in.
- An order fills only at the price we saw or better, using the prices and sizes that were really there when it arrived. So if somebody else was faster, we notice.
- If a price is gone halfway, we sell what we are holding at the price of that moment and take the loss.
- Binance's own order minimums and size steps apply.

**The other two markets**, recorded at 08:35 UTC. Forex: no loop paid even without a fee, because the banks' spreads are wider than any gap. Rupee: a loop always paid before fees, but none survived a fee above 0.18% per trade.

Twenty-five minutes is a check, not a study. `log` and `study` exist to measure a week.

## Low latency engine

A new price can only change loops that use that trade. So `cpp/engine.h` lists every loop of up to 4 trades once, and after each price adds up only the loops that use it. The other trades of those loops sit side by side in memory, so it reads straight through. That part allocates no memory, takes no locks and makes no system calls.

1,029,218 rates from the live run above, replayed on a GitHub Actions machine (17 currencies, 4,703 loops):

| Nanoseconds per price | Median | 99% | 99.9% |
|---|---|---|---|
| Engine: best loop of up to 4 trades that uses this price | 170 | 190 | 291 |
| Engine, after other work has filled the processor's caches | 301 | 802 | 1,232 |
| Search: best loops of any length | 38,847 | 92,076 | 123,322 |
| Bellman-Ford: does any loop exist | 801 | 1,733 | 4,337 |

The first row is the best case: prices arrive back to back, so everything is still in the cache. Real prices come milliseconds apart, so the second row is closer to the truth. Neither includes the network. In the running app, with Python around it, the first answer takes 5.2 microseconds and the full one 53.9 (medians). The clock itself takes about 30 ns.

`python benchmark.py` measures the same on made-up prices. `watch --prices logs/prices.txt` followed by `python benchmark.py logs/prices.txt` does it on real ones.

## Streaming prices

`arbitrage/stream.py` keeps one WebSocket open to Binance, which pushes every price change for all 97 pairs. It is a small client written with the standard library, and it reconnects by itself. The live screen reads from it and redraws every second.

`python main.py watch` gives each price straight to the engine and times how long loops stay open, in milliseconds. A gap only counts towards the length statistics if it was seen from start to finish. It also trades each gap on paper, as described above. It searches loops of any length after every price, with a limit of 20,000 steps so that it never falls behind; in the run above, that always covered loops of up to 10 trades.

**Checked by:** trying every possible loop on 650 random markets, C++ against Python on 800, 70 currencies that all trade with each other (about 12 ms), 400 single prices, and two visitors with different fees at the same time. Every push also runs a live test against Binance.

## REST API

| Request | Returns |
|---|---|
| `GET /arbitrage?source=india&fee=0.001` | best loops |
| `POST /arbitrage` | best loops in your own quotes: `{"fee": 0, "quotes": [{"base", "quote", "bid", "ask"}]}` |
| `GET /rates?source=forex` | the quotes in use |
| `GET /health` | status |

Bad input returns 400. If Binance cannot be reached, 502.

## Limits

- The public page has no server, so it plays the last minute of a real recording and says when that was. Live prices need `python main.py serve`.
- Banks do not trade forex at weekends and on some holidays. The screen then says how old the last price is.
- TrueFX and CoinDCX send no order sizes, so for those markets only the percentage is known. On CoinDCX, pairs without INR come from Binance.
- Stock indexes such as the Sensex are not here on purpose. A loop needs things that can be swapped for each other, and an index cannot.
- Prices of different pairs arrive at slightly different moments, and Binance sends no timestamp with them. So some very short gaps may never have existed. The delayed pretend trades are the check on that.
- Pretend trades use real prices and sizes, but only a real order can show who is first when two arrive together.
- The low latency engine covers loops of up to 4 trades. Longer ones come from the slower search.
- It detects. It does not trade.
