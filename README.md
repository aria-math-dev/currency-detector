# Evidence so far

30 samples on 7 days, 299 minutes of live Binance prices, 10,994,354 prices, from 2026-12-25T10:27 to 2026-12-31T17:43 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 22.59%).

## Could you have taken the money?

1,346 gaps promised at least one cent each, 52.63 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,346 | +52.56 | 30 of 30 | +1.75 (+1.22 to +2.29) |
| one order after the other | 10 ms | 1,346 | −21.27 | 4 of 30 | −0.71 (−1.04 to −0.38) |
| one order after the other | 50 ms | 1,346 | −32.87 | 1 of 30 | −1.10 (−1.49 to −0.70) |
| one order after the other | 200 ms | 1,346 | −43.97 | 0 of 30 | −1.47 (−1.89 to −1.04) |
| one order after the other | 144 ms, measured from the computer that took the samples | 1,346 | −39.91 | 1 of 30 | −1.33 (−1.79 to −0.87) |
| all orders at once | 0 ms | 1,346 | +52.61 | 30 of 30 | +1.75 (+1.22 to +2.29) |
| all orders at once | 10 ms | 1,346 | −43.44 | 0 of 30 | −1.45 (−1.87 to −1.03) |
| all orders at once | 50 ms | 1,346 | −74.08 | 0 of 30 | −2.47 (−3.15 to −1.79) |
| all orders at once | 200 ms | 1,346 | −94.55 | 0 of 30 | −3.15 (−4.02 to −2.28) |
| all orders at once | 144 ms, measured from the computer that took the samples | 1,346 | −86.94 | 0 of 30 | −2.90 (−3.68 to −2.11) |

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
| one order after the other | 10 ms | −21.27 | −0.48 | 1 of 30 |
| one order after the other | 50 ms | −32.87 | +0.00 | 0 of 30 |
| one order after the other | 200 ms | −43.97 | +0.00 | 0 of 30 |
| one order after the other | 144 ms, measured from the computer that took the samples | −39.91 | −0.48 | 1 of 30 |
| all orders at once | 10 ms | −43.44 | −1.12 | 2 of 30 |
| all orders at once | 50 ms | −74.08 | +0.00 | 0 of 30 |
| all orders at once | 200 ms | −94.55 | +0.00 | 0 of 30 |
| all orders at once | 144 ms, measured from the computer that took the samples | −86.94 | −0.73 | 1 of 30 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11396%, 30 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 19 samples).
