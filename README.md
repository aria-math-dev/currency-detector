# Evidence so far

18 samples on 4 days, 179 minutes of live Binance prices, 5,478,486 prices, from 2026-12-25T10:27 to 2026-12-28T02:36 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 42.58% of the time, depending on the sample (median 22.59%).

## Could you have taken the money?

826 gaps promised at least one cent each, 34.84 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 826 | +34.80 | 18 of 18 | +1.93 (+1.15 to +2.71) |
| one order after the other | 10 ms | 826 | −12.36 | 3 of 18 | −0.69 (−1.19 to −0.18) |
| one order after the other | 50 ms | 826 | −20.04 | 1 of 18 | −1.11 (−1.73 to −0.50) |
| one order after the other | 200 ms | 826 | −25.67 | 0 of 18 | −1.43 (−2.05 to −0.80) |
| one order after the other | 150 ms, measured from the computer that took the samples | 826 | −23.10 | 1 of 18 | −1.28 (−1.97 to −0.59) |
| all orders at once | 0 ms | 826 | +34.83 | 18 of 18 | +1.94 (+1.15 to +2.72) |
| all orders at once | 10 ms | 826 | −25.88 | 0 of 18 | −1.44 (−2.04 to −0.83) |
| all orders at once | 50 ms | 826 | −45.56 | 0 of 18 | −2.53 (−3.59 to −1.47) |
| all orders at once | 200 ms | 826 | −58.08 | 0 of 18 | −3.23 (−4.58 to −1.87) |
| all orders at once | 150 ms, measured from the computer that took the samples | 826 | −52.55 | 0 of 18 | −2.92 (−4.13 to −1.71) |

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
| one order after the other | 10 ms | −12.36 | −0.48 | 1 of 18 |
| one order after the other | 50 ms | −20.04 | +0.00 | 0 of 18 |
| one order after the other | 200 ms | −25.67 | +0.00 | 0 of 18 |
| one order after the other | 150 ms, measured from the computer that took the samples | −23.10 | −0.48 | 1 of 18 |
| all orders at once | 10 ms | −25.88 | −1.12 | 2 of 18 |
| all orders at once | 50 ms | −45.56 | +0.00 | 0 of 18 |
| all orders at once | 200 ms | −58.08 | +0.00 | 0 of 18 |
| all orders at once | 150 ms, measured from the computer that took the samples | −52.55 | −0.73 | 1 of 18 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22029% (median 0.1267%, 18 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 7 samples).
