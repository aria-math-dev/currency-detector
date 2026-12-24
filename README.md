# Currency Arbitrage Detector

Finds loops of currency conversions that end with more money than they started with, **after spread and fees**.

Python standard library only: Bellman-Ford, negative cycle detection, REST API. Nothing to install.

## Run

```
python main.py scan                          # made-up quotes with a planted loop
python main.py scan --source snapshot        # real Binance prices, 24 Dec 2026
python main.py scan --source binance         # live Binance prices
python main.py serve                         # REST API on http://127.0.0.1:8000
python -m unittest                           # tests
```

`--fee 0.001` means 0.1% per trade (the default).

## How it works

1. Currencies are nodes. Each quote gives two edges: sell at `bid`, buy at `1 / ask`, both reduced by the fee.
2. A loop is profitable when its rates multiply to more than 1.
3. Give each edge the weight `-log(rate)`. Multiplying becomes adding, so profit means the weights sum to **less than 0**: a negative cycle.
4. Bellman-Ford relaxes every edge V times. Without a negative cycle, pass V changes nothing. If it does, walk back V steps to land on the cycle, then trace it.

Time `O(V * E)` per search, memory `O(V + E)`. Dijkstra cannot do this: it assumes no negative weights.

## Order size

A percentage means little if only a tiny amount trades at that price. Quotes can carry `bid_size` and `ask_size` (in the base currency), and each loop then reports:

- `max_start`: the most you can put in, in the loop's starting `currency`
- `max_profit`: the profit on that amount
- `limited_by`: the trade that sets the limit

If a trade accepts at most `C`, and 1 starting unit has grown to `m` by then, you can start with at most `C / m`. The smallest such limit wins. If any size in the loop is missing, all three are `null`.

## What real prices show

| Quotes | Fee per trade | Result |
|---|---|---|
| Real snapshot | 0% | +0.0105%, EUR -> USDT -> ETH -> EUR, at most 4.79 EUR in, 0.0005 EUR profit |
| Real snapshot | 0.1% | nothing |

Three trades at 0.1% cost about 0.3%, roughly 28 times the gain.

## API

| Request | Returns |
|---|---|
| `GET /health` | status |
| `GET /rates?source=sample` | quotes in use |
| `GET /arbitrage?source=sample&fee=0.001&max_loops=5` | loops found |
| `POST /arbitrage` | loops in your own quotes |

```
curl -X POST http://127.0.0.1:8000/arbitrage \
  -d '{"fee": 0, "quotes": [{"base": "EUR", "quote": "USD", "bid": 1.0999, "ask": 1.1001}]}'
```

Bad input returns 400. An unreachable rate provider returns 502.

## Limits

- **Not the best loop.** Bellman-Ford finds *a* negative cycle. In `sample`, it returns a four-trade loop through JPY although the three-trade loop pays slightly more.
- Loops reported together share no trade, so overlapping ones are left out.
- Only the best price level is used. Larger amounts would trade at worse prices.
- Exchange minimum order sizes are not checked.
- Prices can move between trades. This is a detector, not a trading bot.
