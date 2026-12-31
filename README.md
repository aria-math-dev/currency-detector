# Evidence so far

31 samples on 7 days, 309 minutes of live Binance prices, 11,296,084 prices, from 2026-12-25T10:27 to 2026-12-31T23:02 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 22.59%).

## Could you have taken the money?

1,385 gaps promised at least one cent each, 55.62 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,385 | +55.55 | 31 of 31 | +1.79 (+1.27 to +2.32) |
| one order after the other | 10 ms | 1,385 | −21.71 | 4 of 31 | −0.70 (−1.02 to −0.38) |
| one order after the other | 50 ms | 1,385 | −33.71 | 1 of 31 | −1.09 (−1.47 to −0.71) |
| one order after the other | 200 ms | 1,385 | −45.36 | 0 of 31 | −1.46 (−1.87 to −1.05) |
| one order after the other | 136 ms, measured from the computer that took the samples | 1,385 | −41.14 | 1 of 31 | −1.33 (−1.77 to −0.89) |
| all orders at once | 0 ms | 1,385 | +55.60 | 31 of 31 | +1.79 (+1.27 to +2.32) |
| all orders at once | 10 ms | 1,385 | −45.68 | 0 of 31 | −1.47 (−1.88 to −1.07) |
| all orders at once | 50 ms | 1,385 | −76.67 | 0 of 31 | −2.47 (−3.13 to −1.81) |
| all orders at once | 200 ms | 1,385 | −98.11 | 0 of 31 | −3.16 (−4.00 to −2.33) |
| all orders at once | 136 ms, measured from the computer that took the samples | 1,385 | −89.80 | 0 of 31 | −2.90 (−3.66 to −2.14) |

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
| one order after the other | 10 ms | −21.71 | −0.48 | 1 of 31 |
| one order after the other | 50 ms | −33.71 | +0.00 | 0 of 31 |
| one order after the other | 200 ms | −45.36 | +0.00 | 0 of 31 |
| one order after the other | 136 ms, measured from the computer that took the samples | −41.14 | −0.48 | 1 of 31 |
| all orders at once | 10 ms | −45.68 | −1.12 | 2 of 31 |
| all orders at once | 50 ms | −76.67 | +0.00 | 0 of 31 |
| all orders at once | 200 ms | −98.11 | +0.00 | 0 of 31 |
| all orders at once | 136 ms, measured from the computer that took the samples | −89.80 | −0.73 | 1 of 31 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11194%, 31 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 20 samples).
