# Evidence so far

6 samples on 1 day, 60 minutes of live Binance prices, 1,407,685 prices, from 2026-12-25T10:27 to 2026-12-25T19:56 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 18.34% to 41.55% of the time, depending on the sample (median 31.83%).

## Could you have taken the money?

254 gaps promised at least one cent each, 7.84 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 254 | +7.83 | 6 of 6 | needs 10 samples |
| one order after the other | 10 ms | 254 | −5.02 | 2 of 6 | needs 10 samples |
| one order after the other | 50 ms | 254 | −6.85 | 0 of 6 | needs 10 samples |
| one order after the other | 200 ms | 254 | −7.46 | 0 of 6 | needs 10 samples |
| one order after the other | 150 ms, measured from the computer that took the samples | 254 | −6.91 | 0 of 6 | needs 10 samples |
| all orders at once | 0 ms | 254 | +7.84 | 6 of 6 | needs 10 samples |
| all orders at once | 10 ms | 254 | −12.02 | 0 of 6 | needs 10 samples |
| all orders at once | 50 ms | 254 | −16.20 | 0 of 6 | needs 10 samples |
| all orders at once | 200 ms | 254 | −17.82 | 0 of 6 | needs 10 samples |
| all orders at once | 150 ms, measured from the computer that took the samples | 254 | −17.55 | 0 of 6 | needs 10 samples |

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
| one order after the other | 10 ms | −5.02 | −0.48 | 1 of 6 |
| one order after the other | 50 ms | −6.85 | +0.00 | 0 of 6 |
| one order after the other | 200 ms | −7.46 | +0.00 | 0 of 6 |
| one order after the other | 150 ms, measured from the computer that took the samples | −6.91 | −0.48 | 1 of 6 |
| all orders at once | 10 ms | −12.02 | −0.73 | 1 of 6 |
| all orders at once | 50 ms | −16.20 | +0.00 | 0 of 6 |
| all orders at once | 200 ms | −17.82 | +0.00 | 0 of 6 |
| all orders at once | 150 ms, measured from the computer that took the samples | −17.55 | −0.73 | 1 of 6 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.19216% (median 0.09843%, 6 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
