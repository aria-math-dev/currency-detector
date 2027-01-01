# Evidence so far

36 samples on 8 days, 358 minutes of live Binance prices, 12,320,638 prices, from 2026-12-25T10:27 to 2027-01-01T19:15 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 20.83%).

## Could you have taken the money?

1,529 gaps promised at least one cent each, 60.02 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,529 | +59.95 | 36 of 36 | +1.67 (+1.20 to +2.13) |
| one order after the other | 10 ms | 1,529 | −22.71 | 5 of 36 | −0.63 (−0.91 to −0.35) |
| one order after the other | 50 ms | 1,529 | −35.86 | 1 of 36 | −1.00 (−1.33 to −0.66) |
| one order after the other | 200 ms | 1,529 | −49.04 | 0 of 36 | −1.36 (−1.73 to −1.00) |
| one order after the other | 136 ms, measured from the computer that took the samples | 1,529 | −44.51 | 1 of 36 | −1.24 (−1.63 to −0.84) |
| all orders at once | 0 ms | 1,529 | +60.00 | 36 of 36 | +1.67 (+1.20 to +2.14) |
| all orders at once | 10 ms | 1,529 | −48.85 | 2 of 36 | −1.36 (−1.74 to −0.98) |
| all orders at once | 50 ms | 1,529 | −82.17 | 0 of 36 | −2.28 (−2.88 to −1.69) |
| all orders at once | 200 ms | 1,529 | −104.82 | 0 of 36 | −2.91 (−3.67 to −2.15) |
| all orders at once | 136 ms, measured from the computer that took the samples | 1,529 | −96.71 | 0 of 36 | −2.69 (−3.37 to −2.00) |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 136 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | none of the 15 rules earned anything | | |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 136 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −22.71 | −0.48 | 1 of 36 |
| one order after the other | 50 ms | −35.86 | +0.00 | 0 of 36 |
| one order after the other | 200 ms | −49.04 | +0.00 | 0 of 36 |
| one order after the other | 136 ms, measured from the computer that took the samples | −44.51 | −0.48 | 1 of 36 |
| all orders at once | 10 ms | −48.85 | −1.12 | 2 of 36 |
| all orders at once | 50 ms | −82.17 | +0.00 | 0 of 36 |
| all orders at once | 200 ms | −104.82 | +0.00 | 0 of 36 |
| all orders at once | 136 ms, measured from the computer that took the samples | −96.71 | −0.73 | 1 of 36 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11396%, 36 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 25 samples).
