# Evidence so far

7 samples on 1 day, 70 minutes of live Binance prices, 1,677,506 prices, from 2026-12-25T10:27 to 2026-12-25T23:24 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 18.34% to 41.55% of the time, depending on the sample (median 31.83%).

## Could you have taken the money?

277 gaps promised at least one cent each, 11.45 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 277 | +11.43 | 7 of 7 | needs 10 samples |
| one order after the other | 10 ms | 277 | −5.44 | 2 of 7 | needs 10 samples |
| one order after the other | 50 ms | 277 | −7.45 | 0 of 7 | needs 10 samples |
| one order after the other | 200 ms | 277 | −8.11 | 0 of 7 | needs 10 samples |
| one order after the other | 135 ms, measured from the computer that took the samples | 277 | −7.51 | 0 of 7 | needs 10 samples |
| all orders at once | 0 ms | 277 | +11.44 | 7 of 7 | needs 10 samples |
| all orders at once | 10 ms | 277 | −12.98 | 0 of 7 | needs 10 samples |
| all orders at once | 50 ms | 277 | −17.83 | 0 of 7 | needs 10 samples |
| all orders at once | 200 ms | 277 | −20.04 | 0 of 7 | needs 10 samples |
| all orders at once | 135 ms, measured from the computer that took the samples | 277 | −19.40 | 0 of 7 | needs 10 samples |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 135 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | none of the 15 rules earned anything | | |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 135 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −5.44 | −0.48 | 1 of 7 |
| one order after the other | 50 ms | −7.45 | +0.00 | 0 of 7 |
| one order after the other | 200 ms | −8.11 | +0.00 | 0 of 7 |
| one order after the other | 135 ms, measured from the computer that took the samples | −7.51 | −0.48 | 1 of 7 |
| all orders at once | 10 ms | −12.98 | −0.73 | 1 of 7 |
| all orders at once | 50 ms | −17.83 | +0.00 | 0 of 7 |
| all orders at once | 200 ms | −20.04 | +0.00 | 0 of 7 |
| all orders at once | 135 ms, measured from the computer that took the samples | −19.40 | −0.73 | 1 of 7 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.19216% (median 0.06841%, 7 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
