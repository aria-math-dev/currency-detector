# Evidence so far

15 samples on 3 days, 149 minutes of live Binance prices, 4,436,742 prices, from 2026-12-25T10:27 to 2026-12-27T13:45 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 41.55% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

594 gaps promised at least one cent each, 27.15 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 594 | +27.11 | 15 of 15 | +1.81 (+0.91 to +2.70) |
| one order after the other | 10 ms | 594 | −12.31 | 2 of 15 | −0.82 (−1.40 to −0.24) |
| one order after the other | 50 ms | 594 | −18.18 | 0 of 15 | −1.21 (−1.92 to −0.50) |
| one order after the other | 200 ms | 594 | −19.88 | 0 of 15 | −1.33 (−2.03 to −0.62) |
| one order after the other | 135 ms, measured from the computer that took the samples | 594 | −20.21 | 0 of 15 | −1.35 (−2.16 to −0.54) |
| all orders at once | 0 ms | 594 | +27.14 | 15 of 15 | +1.81 (+0.91 to +2.70) |
| all orders at once | 10 ms | 594 | −22.45 | 0 of 15 | −1.50 (−2.21 to −0.78) |
| all orders at once | 50 ms | 594 | −38.28 | 0 of 15 | −2.55 (−3.81 to −1.30) |
| all orders at once | 200 ms | 594 | −47.54 | 0 of 15 | −3.17 (−4.76 to −1.57) |
| all orders at once | 135 ms, measured from the computer that took the samples | 594 | −44.55 | 0 of 15 | −2.97 (−4.41 to −1.53) |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 135 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | at least $0.2, up to 3 trades | +0.25 (1 gaps) | −2.03 (10 gaps) |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 135 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −12.31 | −0.48 | 1 of 15 |
| one order after the other | 50 ms | −18.18 | +0.00 | 0 of 15 |
| one order after the other | 200 ms | −19.88 | +0.00 | 0 of 15 |
| one order after the other | 135 ms, measured from the computer that took the samples | −20.21 | −0.48 | 1 of 15 |
| all orders at once | 10 ms | −22.45 | −1.12 | 2 of 15 |
| all orders at once | 50 ms | −38.28 | +0.00 | 0 of 15 |
| all orders at once | 200 ms | −47.54 | +0.00 | 0 of 15 |
| all orders at once | 135 ms, measured from the computer that took the samples | −44.55 | −0.73 | 1 of 15 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22029% (median 0.11194%, 15 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
