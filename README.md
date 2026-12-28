# Evidence so far

20 samples on 4 days, 199 minutes of live Binance prices, 6,326,932 prices, from 2026-12-25T10:27 to 2026-12-28T21:22 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 42.58% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

903 gaps promised at least one cent each, 37.21 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 903 | +37.17 | 20 of 20 | +1.86 (+1.15 to +2.57) |
| one order after the other | 10 ms | 903 | −15.03 | 3 of 20 | −0.75 (−1.21 to −0.29) |
| one order after the other | 50 ms | 903 | −23.64 | 1 of 20 | −1.18 (−1.74 to −0.62) |
| one order after the other | 200 ms | 903 | −30.67 | 0 of 20 | −1.53 (−2.11 to −0.95) |
| one order after the other | 150 ms, measured from the computer that took the samples | 903 | −27.69 | 1 of 20 | −1.38 (−2.02 to −0.75) |
| all orders at once | 0 ms | 903 | +37.20 | 20 of 20 | +1.86 (+1.15 to +2.57) |
| all orders at once | 10 ms | 903 | −32.17 | 0 of 20 | −1.61 (−2.20 to −1.02) |
| all orders at once | 50 ms | 903 | −52.27 | 0 of 20 | −2.61 (−3.57 to −1.65) |
| all orders at once | 200 ms | 903 | −66.47 | 0 of 20 | −3.32 (−4.55 to −2.10) |
| all orders at once | 150 ms, measured from the computer that took the samples | 903 | −61.37 | 0 of 20 | −3.07 (−4.18 to −1.96) |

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
| one order after the other | 10 ms | −15.03 | −0.48 | 1 of 20 |
| one order after the other | 50 ms | −23.64 | +0.00 | 0 of 20 |
| one order after the other | 200 ms | −30.67 | +0.00 | 0 of 20 |
| one order after the other | 150 ms, measured from the computer that took the samples | −27.69 | −0.48 | 1 of 20 |
| all orders at once | 10 ms | −32.17 | −1.12 | 2 of 20 |
| all orders at once | 50 ms | −52.27 | +0.00 | 0 of 20 |
| all orders at once | 200 ms | −66.47 | +0.00 | 0 of 20 |
| all orders at once | 150 ms, measured from the computer that took the samples | −61.37 | −0.73 | 1 of 20 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22029% (median 0.1267%, 20 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 9 samples).
