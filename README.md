# Evidence so far

11 samples on 2 days, 109 minutes of live Binance prices, 3,082,097 prices, from 2026-12-25T10:27 to 2026-12-26T16:39 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 41.55% of the time, depending on the sample (median 23.05%).

## Could you have taken the money?

413 gaps promised at least one cent each, 15.10 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 413 | +15.08 | 11 of 11 | +1.37 (+0.79 to +1.95) |
| one order after the other | 10 ms | 413 | −7.55 | 2 of 11 | −0.69 (−1.29 to −0.08) |
| one order after the other | 50 ms | 413 | −11.68 | 0 of 11 | −1.06 (−1.73 to −0.40) |
| one order after the other | 200 ms | 413 | −13.08 | 0 of 11 | −1.19 (−1.80 to −0.58) |
| one order after the other | 150 ms, measured from the computer that took the samples | 413 | −12.49 | 0 of 11 | −1.14 (−1.81 to −0.46) |
| all orders at once | 0 ms | 413 | +15.10 | 11 of 11 | +1.37 (+0.79 to +1.95) |
| all orders at once | 10 ms | 413 | −16.58 | 0 of 11 | −1.51 (−2.30 to −0.71) |
| all orders at once | 50 ms | 413 | −26.26 | 0 of 11 | −2.39 (−3.53 to −1.25) |
| all orders at once | 200 ms | 413 | −31.68 | 0 of 11 | −2.88 (−4.10 to −1.66) |
| all orders at once | 150 ms, measured from the computer that took the samples | 413 | −30.10 | 0 of 11 | −2.74 (−3.95 to −1.52) |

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
| one order after the other | 10 ms | −7.55 | −0.48 | 1 of 11 |
| one order after the other | 50 ms | −11.68 | +0.00 | 0 of 11 |
| one order after the other | 200 ms | −13.08 | +0.00 | 0 of 11 |
| one order after the other | 150 ms, measured from the computer that took the samples | −12.49 | −0.48 | 1 of 11 |
| all orders at once | 10 ms | −16.58 | −1.12 | 2 of 11 |
| all orders at once | 50 ms | −26.26 | +0.00 | 0 of 11 |
| all orders at once | 200 ms | −31.68 | +0.00 | 0 of 11 |
| all orders at once | 150 ms, measured from the computer that took the samples | −30.10 | −0.73 | 1 of 11 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22029% (median 0.09956%, 11 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
