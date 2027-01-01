# Evidence so far

32 samples on 8 days, 319 minutes of live Binance prices, 11,465,282 prices, from 2026-12-25T10:27 to 2027-01-01T03:31 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 22.97%).

## Could you have taken the money?

1,423 gaps promised at least one cent each, 56.93 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,423 | +56.86 | 32 of 32 | +1.78 (+1.27 to +2.28) |
| one order after the other | 10 ms | 1,423 | −21.39 | 5 of 32 | −0.67 (−0.98 to −0.36) |
| one order after the other | 50 ms | 1,423 | −34.09 | 1 of 32 | −1.07 (−1.44 to −0.70) |
| one order after the other | 200 ms | 1,423 | −46.26 | 0 of 32 | −1.45 (−1.84 to −1.05) |
| one order after the other | 136 ms, measured from the computer that took the samples | 1,423 | −41.77 | 1 of 32 | −1.31 (−1.73 to −0.88) |
| all orders at once | 0 ms | 1,423 | +56.91 | 32 of 32 | +1.78 (+1.27 to +2.29) |
| all orders at once | 10 ms | 1,423 | −45.31 | 1 of 32 | −1.42 (−1.83 to −1.01) |
| all orders at once | 50 ms | 1,423 | −77.28 | 0 of 32 | −2.42 (−3.06 to −1.77) |
| all orders at once | 200 ms | 1,423 | −99.33 | 0 of 32 | −3.10 (−3.93 to −2.28) |
| all orders at once | 136 ms, measured from the computer that took the samples | 1,423 | −90.92 | 0 of 32 | −2.84 (−3.58 to −2.10) |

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
| one order after the other | 10 ms | −21.39 | −0.48 | 1 of 32 |
| one order after the other | 50 ms | −34.09 | +0.00 | 0 of 32 |
| one order after the other | 200 ms | −46.26 | +0.00 | 0 of 32 |
| one order after the other | 136 ms, measured from the computer that took the samples | −41.77 | −0.48 | 1 of 32 |
| all orders at once | 10 ms | −45.31 | −1.12 | 2 of 32 |
| all orders at once | 50 ms | −77.28 | +0.00 | 0 of 32 |
| all orders at once | 200 ms | −99.33 | +0.00 | 0 of 32 |
| all orders at once | 136 ms, measured from the computer that took the samples | −90.92 | −0.73 | 1 of 32 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11396%, 32 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 21 samples).
