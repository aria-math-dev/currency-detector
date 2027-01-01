# Evidence so far

34 samples on 8 days, 338 minutes of live Binance prices, 11,769,225 prices, from 2026-12-25T10:27 to 2027-01-01T08:49 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 22.59%).

## Could you have taken the money?

1,454 gaps promised at least one cent each, 57.61 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,454 | +57.53 | 34 of 34 | +1.69 (+1.20 to +2.18) |
| one order after the other | 10 ms | 1,454 | −21.56 | 5 of 34 | −0.63 (−0.93 to −0.34) |
| one order after the other | 50 ms | 1,454 | −34.26 | 1 of 34 | −1.01 (−1.36 to −0.65) |
| one order after the other | 200 ms | 1,454 | −46.58 | 0 of 34 | −1.37 (−1.76 to −0.98) |
| one order after the other | 136 ms, measured from the computer that took the samples | 1,454 | −41.98 | 1 of 34 | −1.23 (−1.65 to −0.82) |
| all orders at once | 0 ms | 1,454 | +57.59 | 34 of 34 | +1.69 (+1.20 to +2.19) |
| all orders at once | 10 ms | 1,454 | −45.45 | 2 of 34 | −1.34 (−1.74 to −0.94) |
| all orders at once | 50 ms | 1,454 | −78.46 | 0 of 34 | −2.31 (−2.94 to −1.68) |
| all orders at once | 200 ms | 1,454 | −100.51 | 0 of 34 | −2.96 (−3.76 to −2.16) |
| all orders at once | 136 ms, measured from the computer that took the samples | 1,454 | −92.00 | 0 of 34 | −2.71 (−3.43 to −1.98) |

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
| one order after the other | 10 ms | −21.56 | −0.48 | 1 of 34 |
| one order after the other | 50 ms | −34.26 | +0.00 | 0 of 34 |
| one order after the other | 200 ms | −46.58 | +0.00 | 0 of 34 |
| one order after the other | 136 ms, measured from the computer that took the samples | −41.98 | −0.48 | 1 of 34 |
| all orders at once | 10 ms | −45.45 | −1.12 | 2 of 34 |
| all orders at once | 50 ms | −78.46 | +0.00 | 0 of 34 |
| all orders at once | 200 ms | −100.51 | +0.00 | 0 of 34 |
| all orders at once | 136 ms, measured from the computer that took the samples | −92.00 | −0.73 | 1 of 34 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11194%, 34 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 23 samples).
