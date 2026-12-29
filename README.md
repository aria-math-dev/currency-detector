# Evidence so far

22 samples on 5 days, 219 minutes of live Binance prices, 7,047,338 prices, from 2026-12-25T10:27 to 2026-12-29T11:54 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 42.58% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

977 gaps promised at least one cent each, 39.18 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 977 | +39.13 | 22 of 22 | +1.78 (+1.13 to +2.43) |
| one order after the other | 10 ms | 977 | −16.89 | 3 of 22 | −0.77 (−1.19 to −0.34) |
| one order after the other | 50 ms | 977 | −25.47 | 1 of 22 | −1.16 (−1.68 to −0.64) |
| one order after the other | 200 ms | 977 | −32.97 | 0 of 22 | −1.50 (−2.04 to −0.96) |
| one order after the other | 150 ms, measured from the computer that took the samples | 977 | −29.56 | 1 of 22 | −1.34 (−1.93 to −0.76) |
| all orders at once | 0 ms | 977 | +39.17 | 22 of 22 | +1.78 (+1.13 to +2.43) |
| all orders at once | 10 ms | 977 | −35.83 | 0 of 22 | −1.63 (−2.17 to −1.09) |
| all orders at once | 50 ms | 977 | −57.00 | 0 of 22 | −2.59 (−3.46 to −1.72) |
| all orders at once | 200 ms | 977 | −71.86 | 0 of 22 | −3.27 (−4.38 to −2.15) |
| all orders at once | 150 ms, measured from the computer that took the samples | 977 | −66.45 | 0 of 22 | −3.02 (−4.03 to −2.01) |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 150 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | none of the 15 rules earned anything | | |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 150 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −16.89 | −0.48 | 1 of 22 |
| one order after the other | 50 ms | −25.47 | +0.00 | 0 of 22 |
| one order after the other | 200 ms | −32.97 | +0.00 | 0 of 22 |
| one order after the other | 150 ms, measured from the computer that took the samples | −29.56 | −0.48 | 1 of 22 |
| all orders at once | 10 ms | −35.83 | −1.12 | 2 of 22 |
| all orders at once | 50 ms | −57.00 | +0.00 | 0 of 22 |
| all orders at once | 200 ms | −71.86 | +0.00 | 0 of 22 |
| all orders at once | 150 ms, measured from the computer that took the samples | −66.45 | −0.73 | 1 of 22 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.12781%, 22 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 11 samples).
