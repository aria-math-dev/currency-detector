# Evidence so far

29 samples on 7 days, 289 minutes of live Binance prices, 10,470,845 prices, from 2026-12-25T10:27 to 2026-12-31T09:44 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

1,288 gaps promised at least one cent each, 51.27 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,288 | +51.21 | 29 of 29 | +1.77 (+1.21 to +2.32) |
| one order after the other | 10 ms | 1,288 | −20.67 | 4 of 29 | −0.71 (−1.05 to −0.37) |
| one order after the other | 50 ms | 1,288 | −31.57 | 1 of 29 | −1.09 (−1.49 to −0.68) |
| one order after the other | 200 ms | 1,288 | −42.30 | 0 of 29 | −1.46 (−1.90 to −1.02) |
| one order after the other | 144 ms, measured from the computer that took the samples | 1,288 | −38.63 | 1 of 29 | −1.33 (−1.80 to −0.86) |
| all orders at once | 0 ms | 1,288 | +51.26 | 29 of 29 | +1.77 (+1.21 to +2.32) |
| all orders at once | 10 ms | 1,288 | −42.77 | 0 of 29 | −1.47 (−1.90 to −1.05) |
| all orders at once | 50 ms | 1,288 | −72.49 | 0 of 29 | −2.50 (−3.20 to −1.80) |
| all orders at once | 200 ms | 1,288 | −91.48 | 0 of 29 | −3.15 (−4.05 to −2.26) |
| all orders at once | 144 ms, measured from the computer that took the samples | 1,288 | −84.30 | 0 of 29 | −2.91 (−3.72 to −2.09) |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 144 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | none of the 15 rules earned anything | | |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 144 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −20.67 | −0.48 | 1 of 29 |
| one order after the other | 50 ms | −31.57 | +0.00 | 0 of 29 |
| one order after the other | 200 ms | −42.30 | +0.00 | 0 of 29 |
| one order after the other | 144 ms, measured from the computer that took the samples | −38.63 | −0.48 | 1 of 29 |
| all orders at once | 10 ms | −42.77 | −1.12 | 2 of 29 |
| all orders at once | 50 ms | −72.49 | +0.00 | 0 of 29 |
| all orders at once | 200 ms | −91.48 | +0.00 | 0 of 29 |
| all orders at once | 144 ms, measured from the computer that took the samples | −84.30 | −0.73 | 1 of 29 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11194%, 29 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 18 samples).
