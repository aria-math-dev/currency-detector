# Evidence so far

33 samples on 8 days, 329 minutes of live Binance prices, 11,628,476 prices, from 2026-12-25T10:27 to 2027-01-01T08:39 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 22.59%).

## Could you have taken the money?

1,433 gaps promised at least one cent each, 57.14 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,433 | +57.07 | 33 of 33 | +1.73 (+1.23 to +2.23) |
| one order after the other | 10 ms | 1,433 | −21.46 | 5 of 33 | −0.65 (−0.96 to −0.35) |
| one order after the other | 50 ms | 1,433 | −34.17 | 1 of 33 | −1.04 (−1.40 to −0.67) |
| one order after the other | 200 ms | 1,433 | −46.31 | 0 of 33 | −1.40 (−1.80 to −1.01) |
| one order after the other | 136 ms, measured from the computer that took the samples | 1,433 | −41.82 | 1 of 33 | −1.27 (−1.69 to −0.85) |
| all orders at once | 0 ms | 1,433 | +57.12 | 33 of 33 | +1.73 (+1.23 to +2.23) |
| all orders at once | 10 ms | 1,433 | −45.55 | 1 of 33 | −1.38 (−1.78 to −0.98) |
| all orders at once | 50 ms | 1,433 | −77.53 | 0 of 33 | −2.35 (−2.99 to −1.71) |
| all orders at once | 200 ms | 1,433 | −99.56 | 0 of 33 | −3.02 (−3.83 to −2.20) |
| all orders at once | 136 ms, measured from the computer that took the samples | 1,433 | −91.12 | 0 of 33 | −2.76 (−3.50 to −2.02) |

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
| one order after the other | 10 ms | −21.46 | −0.48 | 1 of 33 |
| one order after the other | 50 ms | −34.17 | +0.00 | 0 of 33 |
| one order after the other | 200 ms | −46.31 | +0.00 | 0 of 33 |
| one order after the other | 136 ms, measured from the computer that took the samples | −41.82 | −0.48 | 1 of 33 |
| all orders at once | 10 ms | −45.55 | −1.12 | 2 of 33 |
| all orders at once | 50 ms | −77.53 | +0.00 | 0 of 33 |
| all orders at once | 200 ms | −99.56 | +0.00 | 0 of 33 |
| all orders at once | 136 ms, measured from the computer that took the samples | −91.12 | −0.73 | 1 of 33 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11194%, 33 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 22 samples).
