# Evidence so far

35 samples on 8 days, 348 minutes of live Binance prices, 12,054,075 prices, from 2026-12-25T10:27 to 2027-01-01T11:38 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 20.83%).

## Could you have taken the money?

1,483 gaps promised at least one cent each, 58.16 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,483 | +58.09 | 35 of 35 | +1.66 (+1.18 to +2.14) |
| one order after the other | 10 ms | 1,483 | −22.14 | 5 of 35 | −0.63 (−0.92 to −0.34) |
| one order after the other | 50 ms | 1,483 | −35.04 | 1 of 35 | −1.00 (−1.35 to −0.65) |
| one order after the other | 200 ms | 1,483 | −47.60 | 0 of 35 | −1.36 (−1.74 to −0.98) |
| one order after the other | 135 ms, measured from the computer that took the samples | 1,483 | −42.82 | 1 of 35 | −1.22 (−1.63 to −0.82) |
| all orders at once | 0 ms | 1,483 | +58.14 | 35 of 35 | +1.66 (+1.18 to +2.14) |
| all orders at once | 10 ms | 1,483 | −46.66 | 2 of 35 | −1.33 (−1.72 to −0.94) |
| all orders at once | 50 ms | 1,483 | −79.59 | 0 of 35 | −2.27 (−2.89 to −1.66) |
| all orders at once | 200 ms | 1,483 | −102.01 | 0 of 35 | −2.91 (−3.69 to −2.13) |
| all orders at once | 135 ms, measured from the computer that took the samples | 1,483 | −93.57 | 0 of 35 | −2.67 (−3.38 to −1.97) |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 135 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | none of the 15 rules earned anything | | |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 135 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −22.14 | −0.48 | 1 of 35 |
| one order after the other | 50 ms | −35.04 | +0.00 | 0 of 35 |
| one order after the other | 200 ms | −47.60 | +0.00 | 0 of 35 |
| one order after the other | 135 ms, measured from the computer that took the samples | −42.82 | −0.48 | 1 of 35 |
| all orders at once | 10 ms | −46.66 | −1.12 | 2 of 35 |
| all orders at once | 50 ms | −79.59 | +0.00 | 0 of 35 |
| all orders at once | 200 ms | −102.01 | +0.00 | 0 of 35 |
| all orders at once | 135 ms, measured from the computer that took the samples | −93.57 | −0.73 | 1 of 35 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11194%, 35 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 24 samples).
