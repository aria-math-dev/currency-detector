# Evidence so far

25 samples on 6 days, 249 minutes of live Binance prices, 7,970,509 prices, from 2026-12-25T10:27 to 2026-12-30T07:33 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

1,061 gaps promised at least one cent each, 41.35 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,061 | +41.29 | 25 of 25 | +1.65 (+1.06 to +2.24) |
| one order after the other | 10 ms | 1,061 | −18.77 | 3 of 25 | −0.75 (−1.13 to −0.37) |
| one order after the other | 50 ms | 1,061 | −27.66 | 1 of 25 | −1.11 (−1.57 to −0.64) |
| one order after the other | 200 ms | 1,061 | −36.10 | 0 of 25 | −1.44 (−1.93 to −0.96) |
| one order after the other | 136 ms, measured from the computer that took the samples | 1,061 | −32.99 | 1 of 25 | −1.32 (−1.85 to −0.79) |
| all orders at once | 0 ms | 1,061 | +41.33 | 25 of 25 | +1.65 (+1.06 to +2.25) |
| all orders at once | 10 ms | 1,061 | −38.30 | 0 of 25 | −1.53 (−2.02 to −1.04) |
| all orders at once | 50 ms | 1,061 | −61.11 | 0 of 25 | −2.44 (−3.24 to −1.65) |
| all orders at once | 200 ms | 1,061 | −76.34 | 0 of 25 | −3.05 (−4.07 to −2.04) |
| all orders at once | 136 ms, measured from the computer that took the samples | 1,061 | −70.76 | 0 of 25 | −2.83 (−3.75 to −1.91) |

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
| one order after the other | 10 ms | −18.77 | −0.48 | 1 of 25 |
| one order after the other | 50 ms | −27.66 | +0.00 | 0 of 25 |
| one order after the other | 200 ms | −36.10 | +0.00 | 0 of 25 |
| one order after the other | 136 ms, measured from the computer that took the samples | −32.99 | −0.48 | 1 of 25 |
| all orders at once | 10 ms | −38.30 | −1.12 | 2 of 25 |
| all orders at once | 50 ms | −61.11 | +0.00 | 0 of 25 |
| all orders at once | 200 ms | −76.34 | +0.00 | 0 of 25 |
| all orders at once | 136 ms, measured from the computer that took the samples | −70.76 | −0.73 | 1 of 25 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11396%, 25 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 14 samples).
