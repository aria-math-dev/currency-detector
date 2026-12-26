# Currency Arbitrage Detector

**[Open the demo](https://aria-math-dev.github.io/currency-detector/)** (real prices, recorded)

![The trading screen: a loop opens, closes, and another one opens](docs/demo.gif)

Finds loops of currency trades that end with more money than they started with, after the spread, fees and order size. It uses Bellman-Ford negative cycle detection, on real prices from three markets. New to this? Start with **[the project explained from zero](docs/explained.md)**.

**How it was made:** Rudraksha Singh Rathore set the goals, chose the tools and directed the design. Most of the code was written with Claude, an AI.

| Market | Source | Currencies | How it arrives |
|---|---|---|---|
| Crypto and rupee | Binance, joined with the rupee order books of CoinDCX (India) | 18, with INR | Binance pushes about 500 to 1,700 prices a second, the rupee is asked every 3 seconds |
| Forex | bank rates from TrueFX | 7: USD, EUR, GBP, JPY, CHF, CAD, AUD | asked every 3 seconds |
| CoinDCX alone | everything on one Indian exchange | 13, with INR | asked every 3 seconds |

None of them needs an account or a key.

**Result:** the gaps are real, but they only pay if trading is free. In a year of real Binance trades (1.97 billion), the best loop of 3 trades was tried again one second later: +0.008% on average without a fee, −0.005% at a fee of 0.01%, and −0.30% at the 0.1% that an ordinary account pays. Waiting for a better price instead of hurrying did not help either.

The map shows both sides: the best loop at the chosen fee, and three of the best loops with real fees, which stay in place all the time. Green is a profit, red is a loss, and every arrow has its rate.

**C++** does the searching: about 0.2 microseconds from a new price to the best loop of up to 4 trades that uses it, and about 40 for the best loops of any length. **Python** downloads prices, draws the screen and studies the results, using only its standard library. No JavaScript.

## Run

On Windows, double-click `start.bat`. Or use the commands:

```
python main.py build                         # optional: compile the C++ engine (needs g++)
python main.py serve                         # trading screen and REST API on http://127.0.0.1:8000
python main.py scan                          # one live scan (--source binance, forex or india)
python main.py scan --source binance --depth # use deeper order book prices too
python main.py watch --fee 0.0001 --minutes 5 # time every gap and pretend to trade it (needs build)
python main.py record                        # record real prices for the public page (needs build)
python main.py delay                         # how late an order from this computer would be
python main.py log --days 7 --every 5        # record live prices
python main.py history --days 30             # look for loops in weeks of real trades (needs build)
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

**Break-even fee.** The highest fee any loop could survive follows from the lowest average weight per trade, which Karp's algorithm finds for loops of every length. Rupee pairs are left out of it, because their exchange always charges more.

Bellman-Ford takes `O(V * E)` at worst, but stops at the first pass that finds a cycle or changes nothing.

**Order size.** If a trade accepts at most `C`, and 1 starting unit has grown to `m` by then, you can start with at most `C / m`. The smallest limit in the loop decides.

| Read first | What it does |
|---|---|
| `arbitrage/graph.py` | quotes to edges |
| `arbitrage/detector.py` | Bellman-Ford |
| `arbitrage/search.py` | the best loops of any length (`cpp/search.h` is the same in C++) |
| `cpp/engine.h` | the low latency engine |
| `arbitrage/paper.py` | pretend trades, one order at a time |
| `arbitrage/risk.py` | loss limits and the stop switch |
| `arbitrage/screens.py` | one drawing for all visitors |

## Results

Five minutes of live Binance prices, 25 December 2026, 07:53 to 07:58 UTC: 514,609 prices, 97 pairs.

**Does a loop pay?** Two measurements ran at the same time, so they should be close:

| Fee per trade | Recorded every 5 seconds (61 scans) | Every single price |
|---|---|---|
| 0% | 100% of scans | |
| 0.01% | 50.8% of scans | 42.8% of the time |
| 0.02% or more | 0% of scans | |

**Would it have paid?** Binance publishes every past trade and says who was in a hurry, so the bid and the ask can be read from it. `python main.py history` looks for seconds in which all three trades of a loop really happened at prices that pay, and then tries the same loop one second later. 25 December 2025 to 24 December 2026, 97 pairs, 1.97 billion trades:

| Fee per trade | Seconds in which a loop paid | Tried one second later | Tries that won | Average per try | Days with a profit |
|---|---|---|---|---|---|
| 0% | 63.9% | 1,950,956 | 73.3% | +0.0077% | 365 of 365 |
| 0.01% | 13.9% | 329,305 | 56.2% | −0.0054% | 80 of 365 |
| 0.02% | 1.07% | 30,367 | 17.1% | −0.0466% | 8 of 365 |
| 0.05% | 0.0768% | 3,352 | 13.3% | −0.1523% | 20 of 365 |
| 0.1% | 0.0117% | 762 | 11.7% | −0.2972% | 6 of 365 |

This finds too many loops rather than too few, because prices can move within a second. The page has the newest version of this table.

**Do longer loops help?** No. With loops of up to 4 trades, the same 365 days gave +0.0079% without a fee, −0.0060% at 0.01% and −0.3098% at 0.1%. `python main.py history --longest 4` repeats it.

**What if you name a price and wait?** Waiting orders pay lower fees and do not pay the spread. So the same test also replays a trader who lets one order of the loop wait, and does the other two in a hurry once it fills, at the prices that the next people in a hurry really got. An order counts as filled only if somebody traded past its price. 25 November to 24 December 2026, average per loop:

| Account | At the best price, last in line | At the best price, first in line | Own price with a 0.5% margin |
|---|---|---|---|
| Free trading | −0.019% | −0.005% | −0.103% |
| Largest Binance accounts (0.00825% to wait, 0.01725% in a hurry) | −0.073% | −0.056% | −0.147% |
| Ordinary account (0.1%) | −0.456% | −0.389% | −0.367% |

It loses even without a fee. A waiting order fills mostly when the price is moving against it, and then the way home has become worse. The test also picks the rule and the pairs that earned most on the first half of the days and judges them on the second half. For an ordinary account that gave 24 loops in 15 days, −0.16% on average. With the fees of the largest accounts it was +0.11% over 146 loops, about 7 dollars a day. That is too little to tell from luck, and those fees need 4 billion dollars of trades a month. The page has the newest version, over a longer time.

An earlier version of this test showed a rule that earned on every one of 15 days. It was wrong: it asked for prices between two price steps, which do not exist. DOGE/BTC, for example, moves in steps of about 1%.

**Could you have taken the money?** On live prices, each gap that promised at least one cent was traded on paper at a fee of 0.01%, with at most $1,000, choosing the loop with the most dollars and not the highest percentage. Results in dollars, all on 25 December 2026:

| Start, UTC | Minutes | Gaps | Orders | 0 ms | 10 ms | 50 ms | 200 ms |
|---|---|---|---|---|---|---|---|
| 10:17 | 10 | 80 | one after the other | +1.86 | −1.60 | −2.70 | −2.45 |
| | | | all at once | +1.87 | −3.37 | −6.32 | −6.57 |
| 12:20 | 10 | 124 | one after the other | +2.35 | +1.19 | +1.12 | +0.93 |
| | | | all at once | +2.35 | +1.62 | +1.02 | +0.73 |
| 12:38 | 5 | 14 | one after the other | +0.21 | −0.29 | −0.84 | −0.29 |
| | | | all at once | +0.21 | −0.56 | −1.32 | −0.65 |

The second run made money even with a delay: one loop through the Turkish lira, TRX and the yen stayed open for minutes. So single runs prove little, and the year above counts for more. An ordinary account would have lost in all three, because it pays ten times this fee.

Earlier versions of this page showed larger amounts, both up and down. The pretend trader then took the same offer again whenever a gap closed and reopened within milliseconds. Now it takes each offer once.

How a pretend trade works:

- One after the other: each order waits for the one before it, because it needs what that one brought in.
- All at once: every order leaves together. That needs money waiting in every currency of the loop.
- An order fills only at the price we saw or better, using the prices and sizes that were really there when it arrived. So if somebody else was faster, we notice.
- If a price is gone halfway, we sell what we are holding the cheapest way there is at that moment, and take the loss.
- After a trade, the same pair rests for a second. A gap often closes and opens again within milliseconds, and that is still the same offer.
- Binance's own order minimums and size steps apply.
- `watch` first measures how long an order from your computer needs, and trades with that delay too.

**Risk limits.** `watch` stops the pretend account after losing 5 dollars (`--max-loss`), after 20 losses in a row (`--max-losses`), or when a file named `STOP` appears. The results above are without limits, so that nothing is hidden.

**The other two markets**, recorded at 08:35 UTC. Forex: no loop paid even without a fee, because the banks' spreads are wider than any gap. Rupee: a loop always paid before fees, but none survived a fee above 0.18% per trade, and CoinDCX charges 0.59% on rupee pairs.

A few minutes are a check, not a study. A job on GitHub takes a ten-minute sample up to twice an hour until 1 January 2027 and keeps the result on the **[evidence branch](https://github.com/aria-math-dev/currency-detector/tree/evidence)**. It also tests whether better trading rules would help, choosing them on one half of the gaps and judging them on the other, and follows a trader who stays out when nothing earned in the samples before.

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

## Putting it on the internet

By default only your own computer can connect. To let others in, set a password in the environment variable `ARBITRAGE_PASSWORD` and add `--host 0.0.0.0`. Without a password it refuses to start. The password travels unprotected over plain HTTP, so also give it your own certificate: `--certificate cert.pem --key key.pem`. Then it speaks HTTPS.

Everybody who looks at the same market and fee gets the same drawing. With 400 visitors at once, the server drew each update only once and nobody was turned away. Up to 500 can connect.

## REST API

| Request | Returns |
|---|---|
| `GET /arbitrage?source=all&fee=0.001` | best loops |
| `POST /arbitrage` | best loops in your own quotes: `{"fee": 0, "quotes": [{"base", "quote", "bid", "ask"}]}` |
| `GET /rates?source=forex` | the quotes in use |
| `GET /health` | status: how long it runs, how many visitors, whether prices are coming in |

Bad input returns 400. If Binance cannot be reached, 502.

## Limits

- The public page has no server, so it plays the last minute of a real recording and says when that was. Live prices need `python main.py serve`.
- Banks do not trade forex at weekends and on some holidays. The screen then says how old the last price is.
- TrueFX sends no order sizes, and neither does CoinDCX's list of all its prices. So for those two screens only the percentage is known. The main market has sizes for every pair, the rupee included.
- A loop through the rupee uses two exchanges, so you would need money on both. The pretend trades use Binance only. Rupee trades always count CoinDCX's own fee of 0.59% (0.5% plus GST), unless you choose "no fee".
- Stock indexes such as the Sensex are not here on purpose. A loop needs things that can be swapped for each other, and an index cannot.
- Prices of different pairs arrive at slightly different moments, and Binance sends no timestamp with them. So some very short gaps may never have existed. The delayed pretend trades are the check on that.
- Pretend trades use real prices and sizes, but only a real order can show who is first when two arrive together.
- The low latency engine covers loops of up to 4 trades. Longer ones come from the slower search.
- It detects. It does not trade.
