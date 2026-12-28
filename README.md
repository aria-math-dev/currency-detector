# Evidence so far

19 samples on 4 days, 189 minutes of live Binance prices, 5,719,120 prices, from 2026-12-25T10:27 to 2026-12-28T10:37 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 42.58% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

860 gaps promised at least one cent each, 35.93 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 860 | +35.88 | 19 of 19 | +1.89 (+1.15 to +2.63) |
| one order after the other | 10 ms | 860 | −13.60 | 3 of 19 | −0.72 (−1.20 to −0.23) |
| one order after the other | 50 ms | 860 | −21.53 | 1 of 19 | −1.13 (−1.72 to −0.55) |
| one order after the other | 200 ms | 860 | −28.11 | 0 of 19 | −1.48 (−2.08 to −0.88) |
| one order after the other | 150 ms, measured from the computer that took the samples | 860 | −25.15 | 1 of 19 | −1.32 (−1.98 to −0.67) |
| all orders at once | 0 ms | 860 | +35.92 | 19 of 19 | +1.89 (+1.15 to +2.63) |
| all orders at once | 10 ms | 860 | −28.68 | 0 of 19 | −1.51 (−2.10 to −0.92) |
| all orders at once | 50 ms | 860 | −48.80 | 0 of 19 | −2.57 (−3.57 to −1.56) |
| all orders at once | 200 ms | 860 | −61.77 | 0 of 19 | −3.25 (−4.53 to −1.97) |
| all orders at once | 150 ms, measured from the computer that took the samples | 860 | −56.26 | 0 of 19 | −2.96 (−4.11 to −1.81) |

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
| one order after the other | 10 ms | −13.60 | −0.48 | 1 of 19 |
| one order after the other | 50 ms | −21.53 | +0.00 | 0 of 19 |
| one order after the other | 200 ms | −28.11 | +0.00 | 0 of 19 |
| one order after the other | 150 ms, measured from the computer that took the samples | −25.15 | −0.48 | 1 of 19 |
| all orders at once | 10 ms | −28.68 | −1.12 | 2 of 19 |
| all orders at once | 50 ms | −48.80 | +0.00 | 0 of 19 |
| all orders at once | 200 ms | −61.77 | +0.00 | 0 of 19 |
| all orders at once | 150 ms, measured from the computer that took the samples | −56.26 | −0.73 | 1 of 19 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22029% (median 0.1267%, 19 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 8 samples).
