# Evidence so far

10 samples on 2 days, 100 minutes of live Binance prices, 2,848,898 prices, from 2026-12-25T10:27 to 2026-12-26T11:52 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 41.55% of the time, depending on the sample (median 28.31%).

## Could you have taken the money?

408 gaps promised at least one cent each, 15.00 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 408 | +14.98 | 10 of 10 | +1.50 (+0.92 to +2.08) |
| one order after the other | 10 ms | 408 | −7.05 | 2 of 10 | −0.71 (−1.37 to −0.04) |
| one order after the other | 50 ms | 408 | −11.17 | 0 of 10 | −1.12 (−1.84 to −0.39) |
| one order after the other | 200 ms | 408 | −12.42 | 0 of 10 | −1.24 (−1.91 to −0.57) |
| one order after the other | 150 ms, measured from the computer that took the samples | 408 | −11.85 | 0 of 10 | −1.18 (−1.92 to −0.45) |
| all orders at once | 0 ms | 408 | +15.00 | 10 of 10 | +1.50 (+0.92 to +2.08) |
| all orders at once | 10 ms | 408 | −16.11 | 0 of 10 | −1.61 (−2.46 to −0.76) |
| all orders at once | 50 ms | 408 | −25.51 | 0 of 10 | −2.55 (−3.76 to −1.34) |
| all orders at once | 200 ms | 408 | −30.82 | 0 of 10 | −3.08 (−4.35 to −1.81) |
| all orders at once | 150 ms, measured from the computer that took the samples | 408 | −29.24 | 0 of 10 | −2.92 (−4.20 to −1.65) |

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
| one order after the other | 10 ms | −7.05 | −0.48 | 1 of 10 |
| one order after the other | 50 ms | −11.17 | +0.00 | 0 of 10 |
| one order after the other | 200 ms | −12.42 | +0.00 | 0 of 10 |
| one order after the other | 150 ms, measured from the computer that took the samples | −11.85 | −0.48 | 1 of 10 |
| all orders at once | 10 ms | −16.11 | −1.12 | 2 of 10 |
| all orders at once | 50 ms | −25.51 | +0.00 | 0 of 10 |
| all orders at once | 200 ms | −30.82 | +0.00 | 0 of 10 |
| all orders at once | 150 ms, measured from the computer that took the samples | −29.24 | −0.73 | 1 of 10 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.19216% (median 0.09956%, 10 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
