# Evidence so far

16 samples on 3 days, 159 minutes of live Binance prices, 4,660,898 prices, from 2026-12-25T10:27 to 2026-12-27T18:47 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 42.58% of the time, depending on the sample (median 22.59%).

## Could you have taken the money?

652 gaps promised at least one cent each, 28.43 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 652 | +28.40 | 16 of 16 | +1.77 (+0.94 to +2.61) |
| one order after the other | 10 ms | 652 | −11.90 | 3 of 16 | −0.74 (−1.31 to −0.18) |
| one order after the other | 50 ms | 652 | −17.75 | 1 of 16 | −1.11 (−1.80 to −0.42) |
| one order after the other | 200 ms | 652 | −20.52 | 0 of 16 | −1.28 (−1.95 to −0.62) |
| one order after the other | 135 ms, measured from the computer that took the samples | 652 | −20.12 | 1 of 16 | −1.26 (−2.04 to −0.48) |
| all orders at once | 0 ms | 652 | +28.42 | 16 of 16 | +1.78 (+0.94 to +2.62) |
| all orders at once | 10 ms | 652 | −23.00 | 0 of 16 | −1.44 (−2.12 to −0.76) |
| all orders at once | 50 ms | 652 | −39.24 | 0 of 16 | −2.45 (−3.64 to −1.26) |
| all orders at once | 200 ms | 652 | −49.04 | 0 of 16 | −3.07 (−4.57 to −1.56) |
| all orders at once | 135 ms, measured from the computer that took the samples | 652 | −45.80 | 0 of 16 | −2.86 (−4.23 to −1.50) |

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
| one order after the other | 10 ms | −11.90 | −0.48 | 1 of 16 |
| one order after the other | 50 ms | −17.75 | +0.00 | 0 of 16 |
| one order after the other | 200 ms | −20.52 | +0.00 | 0 of 16 |
| one order after the other | 135 ms, measured from the computer that took the samples | −20.12 | −0.48 | 1 of 16 |
| all orders at once | 10 ms | −23.00 | −1.12 | 2 of 16 |
| all orders at once | 50 ms | −39.24 | +0.00 | 0 of 16 |
| all orders at once | 200 ms | −49.04 | +0.00 | 0 of 16 |
| all orders at once | 135 ms, measured from the computer that took the samples | −45.80 | −0.73 | 1 of 16 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22029% (median 0.11194%, 16 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
