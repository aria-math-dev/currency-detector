# Evidence so far

12 samples on 2 days, 119 minutes of live Binance prices, 3,244,331 prices, from 2026-12-25T10:27 to 2026-12-26T20:40 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 41.55% of the time, depending on the sample (median 23.05%).

## Could you have taken the money?

421 gaps promised at least one cent each, 15.34 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 421 | +15.32 | 12 of 12 | +1.28 (+0.72 to +1.84) |
| one order after the other | 10 ms | 421 | −7.66 | 2 of 12 | −0.64 (−1.20 to −0.08) |
| one order after the other | 50 ms | 421 | −11.77 | 0 of 12 | −0.98 (−1.61 to −0.35) |
| one order after the other | 200 ms | 421 | −13.51 | 0 of 12 | −1.13 (−1.70 to −0.55) |
| one order after the other | 153 ms, measured from the computer that took the samples | 421 | −12.75 | 0 of 12 | −1.06 (−1.69 to −0.43) |
| all orders at once | 0 ms | 421 | +15.34 | 12 of 12 | +1.28 (+0.72 to +1.84) |
| all orders at once | 10 ms | 421 | −17.00 | 0 of 12 | −1.42 (−2.17 to −0.67) |
| all orders at once | 50 ms | 421 | −26.73 | 0 of 12 | −2.23 (−3.32 to −1.14) |
| all orders at once | 200 ms | 421 | −32.37 | 0 of 12 | −2.70 (−3.86 to −1.53) |
| all orders at once | 153 ms, measured from the computer that took the samples | 421 | −30.61 | 0 of 12 | −2.55 (−3.72 to −1.38) |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 153 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | none of the 15 rules earned anything | | |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 153 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −7.66 | −0.48 | 1 of 12 |
| one order after the other | 50 ms | −11.77 | +0.00 | 0 of 12 |
| one order after the other | 200 ms | −13.51 | +0.00 | 0 of 12 |
| one order after the other | 153 ms, measured from the computer that took the samples | −12.75 | −0.48 | 1 of 12 |
| all orders at once | 10 ms | −17.00 | −1.12 | 2 of 12 |
| all orders at once | 50 ms | −26.73 | +0.00 | 0 of 12 |
| all orders at once | 200 ms | −32.37 | +0.00 | 0 of 12 |
| all orders at once | 153 ms, measured from the computer that took the samples | −30.61 | −0.73 | 1 of 12 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22029% (median 0.10202%, 12 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
