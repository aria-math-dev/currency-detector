# Evidence so far

14 samples on 3 days, 139 minutes of live Binance prices, 3,586,222 prices, from 2026-12-25T10:27 to 2026-12-27T06:07 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 41.55% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

486 gaps promised at least one cent each, 20.72 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 486 | +20.69 | 14 of 14 | +1.48 (+0.81 to +2.14) |
| one order after the other | 10 ms | 486 | −8.98 | 2 of 14 | −0.64 (−1.14 to −0.15) |
| one order after the other | 50 ms | 486 | −13.51 | 0 of 14 | −0.96 (−1.52 to −0.41) |
| one order after the other | 200 ms | 486 | −14.81 | 0 of 14 | −1.06 (−1.56 to −0.56) |
| one order after the other | 150 ms, measured from the computer that took the samples | 486 | −14.39 | 0 of 14 | −1.03 (−1.58 to −0.48) |
| all orders at once | 0 ms | 486 | +20.72 | 14 of 14 | +1.48 (+0.81 to +2.15) |
| all orders at once | 10 ms | 486 | −18.28 | 0 of 14 | −1.31 (−1.96 to −0.65) |
| all orders at once | 50 ms | 486 | −29.36 | 0 of 14 | −2.10 (−3.04 to −1.15) |
| all orders at once | 200 ms | 486 | −35.26 | 0 of 14 | −2.52 (−3.55 to −1.49) |
| all orders at once | 150 ms, measured from the computer that took the samples | 486 | −33.80 | 0 of 14 | −2.41 (−3.43 to −1.40) |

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
| one order after the other | 10 ms | −8.98 | −0.48 | 1 of 14 |
| one order after the other | 50 ms | −13.51 | +0.00 | 0 of 14 |
| one order after the other | 200 ms | −14.81 | +0.00 | 0 of 14 |
| one order after the other | 150 ms, measured from the computer that took the samples | −14.39 | −0.48 | 1 of 14 |
| all orders at once | 10 ms | −18.28 | −1.12 | 2 of 14 |
| all orders at once | 50 ms | −29.36 | +0.00 | 0 of 14 |
| all orders at once | 200 ms | −35.26 | +0.00 | 0 of 14 |
| all orders at once | 150 ms, measured from the computer that took the samples | −33.80 | −0.73 | 1 of 14 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22029% (median 0.11194%, 14 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
