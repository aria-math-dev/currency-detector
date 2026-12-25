# Evidence so far

3 samples on 1 day, 30 minutes of live Binance prices, 913,398 prices, from 2026-12-25T10:27 to 2026-12-25T19:25 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 18.34% to 31.83% of the time, depending on the sample (median 23.05%).

## Could you have taken the money?

152 gaps promised at least one cent each, 4.36 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 152 | +4.34 | 3 of 3 | needs 10 samples |
| one order after the other | 10 ms | 152 | −5.22 | 0 of 3 | needs 10 samples |
| one order after the other | 50 ms | 152 | −6.43 | 0 of 3 | needs 10 samples |
| one order after the other | 200 ms | 152 | −6.29 | 0 of 3 | needs 10 samples |
| one order after the other | 135 ms, measured from the computer that took the samples | 152 | −6.44 | 0 of 3 | needs 10 samples |
| all orders at once | 0 ms | 152 | +4.35 | 3 of 3 | needs 10 samples |
| all orders at once | 10 ms | 152 | −9.47 | 0 of 3 | needs 10 samples |
| all orders at once | 50 ms | 152 | −12.94 | 0 of 3 | needs 10 samples |
| all orders at once | 200 ms | 152 | −13.70 | 0 of 3 | needs 10 samples |
| all orders at once | 135 ms, measured from the computer that took the samples | 152 | −13.68 | 0 of 3 | needs 10 samples |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | at least $0.1, up to 3 trades | +0.11 (1 gaps) | −0.48 (3 gaps) |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 135 ms, measured from the computer that took the samples | at least $0.1, up to 3 trades | +0.40 (1 gaps) | −0.48 (3 gaps) |
| all orders at once | 10 ms | at least $0.1, up to 3 trades | +0.11 (1 gaps) | −0.73 (3 gaps) |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 135 ms, measured from the computer that took the samples | at least $0.1, up to 3 trades | +0.04 (1 gaps) | −0.73 (3 gaps) |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −5.22 | −0.48 | 1 of 3 |
| one order after the other | 50 ms | −6.43 | +0.00 | 0 of 3 |
| one order after the other | 200 ms | −6.29 | +0.00 | 0 of 3 |
| one order after the other | 135 ms, measured from the computer that took the samples | −6.44 | −0.48 | 1 of 3 |
| all orders at once | 10 ms | −9.47 | −0.73 | 1 of 3 |
| all orders at once | 50 ms | −12.94 | +0.00 | 0 of 3 |
| all orders at once | 200 ms | −13.70 | +0.00 | 0 of 3 |
| all orders at once | 135 ms, measured from the computer that took the samples | −13.68 | −0.73 | 1 of 3 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.09843% (median 0.06841%, 3 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 3 samples).
