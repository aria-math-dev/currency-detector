# Evidence so far

26 samples on 6 days, 259 minutes of live Binance prices, 8,853,210 prices, from 2026-12-25T10:27 to 2026-12-30T15:46 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 20.6%).

## Could you have taken the money?

1,112 gaps promised at least one cent each, 43.16 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,112 | +43.10 | 26 of 26 | +1.66 (+1.09 to +2.23) |
| one order after the other | 10 ms | 1,112 | −19.91 | 3 of 26 | −0.77 (−1.13 to −0.40) |
| one order after the other | 50 ms | 1,112 | −29.12 | 1 of 26 | −1.12 (−1.57 to −0.67) |
| one order after the other | 200 ms | 1,112 | −37.47 | 0 of 26 | −1.44 (−1.90 to −0.98) |
| one order after the other | 136 ms, measured from the computer that took the samples | 1,112 | −34.58 | 1 of 26 | −1.33 (−1.84 to −0.82) |
| all orders at once | 0 ms | 1,112 | +43.14 | 26 of 26 | +1.66 (+1.09 to +2.23) |
| all orders at once | 10 ms | 1,112 | −40.02 | 0 of 26 | −1.54 (−2.01 to −1.07) |
| all orders at once | 50 ms | 1,112 | −65.64 | 0 of 26 | −2.52 (−3.31 to −1.74) |
| all orders at once | 200 ms | 1,112 | −81.12 | 0 of 26 | −3.12 (−4.10 to −2.14) |
| all orders at once | 136 ms, measured from the computer that took the samples | 1,112 | −75.01 | 0 of 26 | −2.88 (−3.78 to −1.99) |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 136 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | none of the 15 rules earned anything | | |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 136 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −19.91 | −0.48 | 1 of 26 |
| one order after the other | 50 ms | −29.12 | +0.00 | 0 of 26 |
| one order after the other | 200 ms | −37.47 | +0.00 | 0 of 26 |
| one order after the other | 136 ms, measured from the computer that took the samples | −34.58 | −0.48 | 1 of 26 |
| all orders at once | 10 ms | −40.02 | −1.12 | 2 of 26 |
| all orders at once | 50 ms | −65.64 | +0.00 | 0 of 26 |
| all orders at once | 200 ms | −81.12 | +0.00 | 0 of 26 |
| all orders at once | 136 ms, measured from the computer that took the samples | −75.01 | −0.73 | 1 of 26 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.1267%, 26 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 15 samples).
