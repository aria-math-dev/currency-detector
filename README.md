# Evidence so far

21 samples on 5 days, 209 minutes of live Binance prices, 6,669,010 prices, from 2026-12-25T10:27 to 2026-12-29T03:55 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 42.58% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

947 gaps promised at least one cent each, 38.41 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 947 | +38.36 | 21 of 21 | +1.83 (+1.15 to +2.50) |
| one order after the other | 10 ms | 947 | −15.38 | 3 of 21 | −0.73 (−1.17 to −0.29) |
| one order after the other | 50 ms | 947 | −23.82 | 1 of 21 | −1.13 (−1.68 to −0.59) |
| one order after the other | 200 ms | 947 | −30.98 | 0 of 21 | −1.48 (−2.04 to −0.91) |
| one order after the other | 150 ms, measured from the computer that took the samples | 947 | −27.84 | 1 of 21 | −1.33 (−1.94 to −0.71) |
| all orders at once | 0 ms | 947 | +38.40 | 21 of 21 | +1.83 (+1.15 to +2.50) |
| all orders at once | 10 ms | 947 | −33.58 | 0 of 21 | −1.60 (−2.16 to −1.04) |
| all orders at once | 50 ms | 947 | −54.00 | 0 of 21 | −2.57 (−3.49 to −1.66) |
| all orders at once | 200 ms | 947 | −68.66 | 0 of 21 | −3.27 (−4.44 to −2.10) |
| all orders at once | 150 ms, measured from the computer that took the samples | 947 | −63.26 | 0 of 21 | −3.01 (−4.07 to −1.95) |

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
| one order after the other | 10 ms | −15.38 | −0.48 | 1 of 21 |
| one order after the other | 50 ms | −23.82 | +0.00 | 0 of 21 |
| one order after the other | 200 ms | −30.98 | +0.00 | 0 of 21 |
| one order after the other | 150 ms, measured from the computer that took the samples | −27.84 | −0.48 | 1 of 21 |
| all orders at once | 10 ms | −33.58 | −1.12 | 2 of 21 |
| all orders at once | 50 ms | −54.00 | +0.00 | 0 of 21 |
| all orders at once | 200 ms | −68.66 | +0.00 | 0 of 21 |
| all orders at once | 150 ms, measured from the computer that took the samples | −63.26 | −0.73 | 1 of 21 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.1267%, 21 samples).

Highest fee per trade any loop could survive, forex: 0.00322% (median 0%, 10 samples).
