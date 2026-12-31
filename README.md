# Evidence so far

28 samples on 7 days, 279 minutes of live Binance prices, 9,990,615 prices, from 2026-12-25T10:27 to 2026-12-31T02:09 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 52.77% of the time, depending on the sample (median 22.59%).

## Could you have taken the money?

1,267 gaps promised at least one cent each, 50.66 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 1,267 | +50.60 | 28 of 28 | +1.81 (+1.24 to +2.37) |
| one order after the other | 10 ms | 1,267 | −20.45 | 4 of 28 | −0.73 (−1.08 to −0.38) |
| one order after the other | 50 ms | 1,267 | −31.44 | 1 of 28 | −1.12 (−1.54 to −0.71) |
| one order after the other | 200 ms | 1,267 | −41.95 | 0 of 28 | −1.50 (−1.94 to −1.05) |
| one order after the other | 144 ms, measured from the computer that took the samples | 1,267 | −38.43 | 1 of 28 | −1.37 (−1.85 to −0.89) |
| all orders at once | 0 ms | 1,267 | +50.65 | 28 of 28 | +1.81 (+1.24 to +2.38) |
| all orders at once | 10 ms | 1,267 | −41.71 | 0 of 28 | −1.49 (−1.93 to −1.05) |
| all orders at once | 50 ms | 1,267 | −71.03 | 0 of 28 | −2.54 (−3.26 to −1.81) |
| all orders at once | 200 ms | 1,267 | −90.08 | 0 of 28 | −3.22 (−4.14 to −2.30) |
| all orders at once | 144 ms, measured from the computer that took the samples | 1,267 | −82.91 | 0 of 28 | −2.96 (−3.80 to −2.13) |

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
| one order after the other | 10 ms | −20.45 | −0.48 | 1 of 28 |
| one order after the other | 50 ms | −31.44 | +0.00 | 0 of 28 |
| one order after the other | 200 ms | −41.95 | +0.00 | 0 of 28 |
| one order after the other | 144 ms, measured from the computer that took the samples | −38.43 | −0.48 | 1 of 28 |
| all orders at once | 10 ms | −41.71 | −1.12 | 2 of 28 |
| all orders at once | 50 ms | −71.03 | +0.00 | 0 of 28 |
| all orders at once | 200 ms | −90.08 | +0.00 | 0 of 28 |
| all orders at once | 144 ms, measured from the computer that took the samples | −82.91 | −0.73 | 1 of 28 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22043% (median 0.11396%, 28 samples).

Highest fee per trade any loop could survive, forex: 0.00367% (median 0%, 17 samples).
