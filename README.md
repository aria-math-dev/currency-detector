# Evidence so far

27 samples on 6 days, 269 minutes of live Binance prices, 9,366,158 prices, from 2026-12-25T10:27 to 2026-12-30T21:51 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

1,185 gaps promised at least one cent each, 46.36 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,185 | +46.30 | 27 of 27 | +1.71 (+1.16 to +2.27) |
| one order after the other | 10 ms | 1,185 | −19.62 | 4 of 27 | −0.73 (−1.09 to −0.37) |
| one order after the other | 50 ms | 1,185 | −30.16 | 1 of 27 | −1.12 (−1.55 to −0.69) |
| one order after the other | 200 ms | 1,185 | −38.77 | 0 of 27 | −1.44 (−1.88 to −0.99) |
| one order after the other | 136 ms, measured from the computer that took the samples | 1,185 | −35.66 | 1 of 27 | −1.32 (−1.81 to −0.83) |
| all orders at once | 0 ms | 1,185 | +46.34 | 27 of 27 | +1.72 (+1.16 to +2.27) |
| all orders at once | 10 ms | 1,185 | −40.47 | 0 of 27 | −1.50 (−1.96 to −1.04) |
| all orders at once | 50 ms | 1,185 | −68.54 | 0 of 27 | −2.54 (−3.29 to −1.79) |
| all orders at once | 200 ms | 1,185 | −85.02 | 0 of 27 | −3.15 (−4.10 to −2.20) |
| all orders at once | 136 ms, measured from the computer that took the samples | 1,185 | −78.82 | 0 of 27 | −2.92 (−3.78 to −2.06) |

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
| one order after the other | 10 ms | −19.62 | −0.48 | 1 of 27 |
| one order after the other | 50 ms | −30.16 | +0.00 | 0 of 27 |
| one order after the other | 200 ms | −38.77 | +0.00 | 0 of 27 |
| one order after the other | 136 ms, measured from the computer that took the samples | −35.66 | −0.48 | 1 of 27 |
| all orders at once | 10 ms | −40.47 | −1.12 | 2 of 27 |
| all orders at once | 50 ms | −68.54 | +0.00 | 0 of 27 |
| all orders at once | 200 ms | −85.02 | +0.00 | 0 of 27 |
| all orders at once | 136 ms, measured from the computer that took the samples | −78.82 | −0.73 | 1 of 27 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11396%, 27 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 16 samples).
