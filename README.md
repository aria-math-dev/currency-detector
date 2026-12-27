# Evidence so far

13 samples on 3 days, 129 minutes of live Binance prices, 3,442,379 prices, from 2026-12-25T10:27 to 2026-12-27T00:20 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 41.55% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

444 gaps promised at least one cent each, 19.87 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 444 | +19.84 | 13 of 13 | +1.53 (+0.82 to +2.24) |
| one order after the other | 10 ms | 444 | −8.95 | 2 of 13 | −0.69 (−1.21 to −0.16) |
| one order after the other | 50 ms | 444 | −13.35 | 0 of 13 | −1.03 (−1.61 to −0.44) |
| one order after the other | 200 ms | 444 | −14.51 | 0 of 13 | −1.12 (−1.64 to −0.59) |
| one order after the other | 150 ms, measured from the computer that took the samples | 444 | −14.13 | 0 of 13 | −1.09 (−1.67 to −0.51) |
| all orders at once | 0 ms | 444 | +19.86 | 13 of 13 | +1.53 (+0.82 to +2.24) |
| all orders at once | 10 ms | 444 | −17.85 | 0 of 13 | −1.37 (−2.07 to −0.68) |
| all orders at once | 50 ms | 444 | −28.52 | 0 of 13 | −2.19 (−3.20 to −1.19) |
| all orders at once | 200 ms | 444 | −34.37 | 0 of 13 | −2.64 (−3.72 to −1.57) |
| all orders at once | 150 ms, measured from the computer that took the samples | 444 | −32.64 | 0 of 13 | −2.51 (−3.59 to −1.44) |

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
| one order after the other | 10 ms | −8.95 | −0.48 | 1 of 13 |
| one order after the other | 50 ms | −13.35 | +0.00 | 0 of 13 |
| one order after the other | 200 ms | −14.51 | +0.00 | 0 of 13 |
| one order after the other | 150 ms, measured from the computer that took the samples | −14.13 | −0.48 | 1 of 13 |
| all orders at once | 10 ms | −17.85 | −1.12 | 2 of 13 |
| all orders at once | 50 ms | −28.52 | +0.00 | 0 of 13 |
| all orders at once | 200 ms | −34.37 | +0.00 | 0 of 13 |
| all orders at once | 150 ms, measured from the computer that took the samples | −32.64 | −0.73 | 1 of 13 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22029% (median 0.10202%, 13 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
