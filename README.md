# Evidence so far

24 samples on 6 days, 239 minutes of live Binance prices, 7,681,976 prices, from 2026-12-25T10:27 to 2026-12-30T00:58 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 42.58% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

1,047 gaps promised at least one cent each, 41.03 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,047 | +40.98 | 24 of 24 | +1.71 (+1.10 to +2.31) |
| one order after the other | 10 ms | 1,047 | −18.23 | 3 of 24 | −0.76 (−1.16 to −0.36) |
| one order after the other | 50 ms | 1,047 | −26.91 | 1 of 24 | −1.12 (−1.60 to −0.64) |
| one order after the other | 200 ms | 1,047 | −35.41 | 0 of 24 | −1.48 (−1.97 to −0.98) |
| one order after the other | 144 ms, measured from the computer that took the samples | 1,047 | −32.40 | 1 of 24 | −1.35 (−1.90 to −0.80) |
| all orders at once | 0 ms | 1,047 | +41.02 | 24 of 24 | +1.71 (+1.10 to +2.32) |
| all orders at once | 10 ms | 1,047 | −37.73 | 0 of 24 | −1.57 (−2.08 to −1.07) |
| all orders at once | 50 ms | 1,047 | −60.28 | 0 of 24 | −2.51 (−3.33 to −1.69) |
| all orders at once | 200 ms | 1,047 | −75.39 | 0 of 24 | −3.14 (−4.18 to −2.10) |
| all orders at once | 144 ms, measured from the computer that took the samples | 1,047 | −69.86 | 0 of 24 | −2.91 (−3.86 to −1.96) |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 144 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | none of the 15 rules earned anything | | |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 144 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −18.23 | −0.48 | 1 of 24 |
| one order after the other | 50 ms | −26.91 | +0.00 | 0 of 24 |
| one order after the other | 200 ms | −35.41 | +0.00 | 0 of 24 |
| one order after the other | 144 ms, measured from the computer that took the samples | −32.40 | −0.48 | 1 of 24 |
| all orders at once | 10 ms | −37.73 | −1.12 | 2 of 24 |
| all orders at once | 50 ms | −60.28 | +0.00 | 0 of 24 |
| all orders at once | 200 ms | −75.39 | +0.00 | 0 of 24 |
| all orders at once | 144 ms, measured from the computer that took the samples | −69.86 | −0.73 | 1 of 24 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.1267%, 24 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 13 samples).
