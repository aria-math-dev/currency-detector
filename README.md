# Evidence so far

23 samples on 5 days, 229 minutes of live Binance prices, 7,471,166 prices, from 2026-12-25T10:27 to 2026-12-29T19:24 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 42.58% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

1,030 gaps promised at least one cent each, 40.55 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,030 | +40.50 | 23 of 23 | +1.76 (+1.14 to +2.38) |
| one order after the other | 10 ms | 1,030 | −18.16 | 3 of 23 | −0.79 (−1.20 to −0.38) |
| one order after the other | 50 ms | 1,030 | −26.77 | 1 of 23 | −1.16 (−1.66 to −0.67) |
| one order after the other | 200 ms | 1,030 | −34.73 | 0 of 23 | −1.51 (−2.03 to −0.99) |
| one order after the other | 144 ms, measured from the computer that took the samples | 1,030 | −31.83 | 1 of 23 | −1.38 (−1.95 to −0.82) |
| all orders at once | 0 ms | 1,030 | +40.54 | 23 of 23 | +1.76 (+1.14 to +2.39) |
| all orders at once | 10 ms | 1,030 | −37.25 | 0 of 23 | −1.62 (−2.14 to −1.10) |
| all orders at once | 50 ms | 1,030 | −59.91 | 0 of 23 | −2.60 (−3.44 to −1.77) |
| all orders at once | 200 ms | 1,030 | −74.66 | 0 of 23 | −3.25 (−4.31 to −2.18) |
| all orders at once | 144 ms, measured from the computer that took the samples | 1,030 | −69.33 | 0 of 23 | −3.01 (−3.98 to −2.05) |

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
| one order after the other | 10 ms | −18.16 | −0.48 | 1 of 23 |
| one order after the other | 50 ms | −26.77 | +0.00 | 0 of 23 |
| one order after the other | 200 ms | −34.73 | +0.00 | 0 of 23 |
| one order after the other | 144 ms, measured from the computer that took the samples | −31.83 | −0.48 | 1 of 23 |
| all orders at once | 10 ms | −37.25 | −1.12 | 2 of 23 |
| all orders at once | 50 ms | −59.91 | +0.00 | 0 of 23 |
| all orders at once | 200 ms | −74.66 | +0.00 | 0 of 23 |
| all orders at once | 144 ms, measured from the computer that took the samples | −69.33 | −0.73 | 1 of 23 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.1267%, 23 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 12 samples).
