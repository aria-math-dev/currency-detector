# Evidence so far

1 sample on 1 day, 5 minutes of live Binance prices, 326,008 prices, from 2026-12-25T09:58 to 2026-12-25T09:58 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 50.79% to 50.79% of the time, depending on the sample (median 50.79%).

## Could you have taken the money?

233 gaps promised at least one cent each, 8.00 dollars together.

| Time per order | Gaps traded | Dollars | Samples that made money |
|---|---|---|---|
| 0 ms | 233 | +7.95 | 1 of 1 |
| 10 ms | 233 | −9.12 | 0 of 1 |
| 50 ms | 233 | −12.66 | 0 of 1 |
| 200 ms | 233 | −19.05 | 0 of 1 |
| 147 ms, measured from the computer that took the samples | 233 | −19.79 | 0 of 1 |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Time per order | Best rules in the first half | First half | Second half |
|---|---|---|---|
| 10 ms | at least $0.1, up to 3 trades | +0.00 (0 gaps) | +0.27 (1 gaps) |
| 50 ms | at least $0.1, up to 3 trades | +0.00 (0 gaps) | +0.00 (1 gaps) |
| 200 ms | at least $0.1, up to 3 trades | +0.00 (0 gaps) | +0.00 (1 gaps) |
| measured | at least $0.1, up to 3 trades | +0.00 (0 gaps) | +0.00 (1 gaps) |

Highest fee per trade any loop could survive, rupee and Binance together: 0.1708% (median 0.1708%, 1 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 1 samples).
