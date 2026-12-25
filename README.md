# Evidence so far

2 samples on 1 day, 20 minutes of live Binance prices, 697,838 prices, from 2026-12-25T10:27 to 2026-12-25T18:58 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 23.05% to 31.83% of the time, depending on the sample (median 31.83%).

## Could you have taken the money?

282 gaps promised at least one cent each, 7.98 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 282 | +7.95 | 2 of 2 | needs 10 samples |
| one order after the other | 10 ms | 282 | −5.74 | 0 of 2 | needs 10 samples |
| one order after the other | 50 ms | 282 | −9.07 | 0 of 2 | needs 10 samples |
| one order after the other | 200 ms | 282 | −11.23 | 0 of 2 | needs 10 samples |
| one order after the other | 153 ms, measured from the computer that took the samples | 282 | −10.96 | 0 of 2 | needs 10 samples |
| all orders at once | 0 ms | 282 | +7.97 | 2 of 2 | needs 10 samples |
| all orders at once | 10 ms | 282 | −12.45 | 0 of 2 | needs 10 samples |
| all orders at once | 50 ms | 282 | −19.73 | 0 of 2 | needs 10 samples |
| all orders at once | 200 ms | 282 | −25.06 | 0 of 2 | needs 10 samples |
| all orders at once | 153 ms, measured from the computer that took the samples | 282 | −24.66 | 0 of 2 | needs 10 samples |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | at least $0.1, any length | +0.40 (8 gaps) | −0.75 (4 gaps) |
| one order after the other | 50 ms | at least $0.1, up to 3 trades | +0.02 (4 gaps) | −0.48 (3 gaps) |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 153 ms, measured from the computer that took the samples | at least $0.1, up to 3 trades | +1.25 (4 gaps) | −0.48 (3 gaps) |
| all orders at once | 10 ms | at least $0.1, any length | +0.35 (8 gaps) | −1.10 (4 gaps) |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 153 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

## A trader who knows when to stay out

Before each sample it picks the rules that earned most in all samples before it. If nothing earned, it does not trade, and loses nothing.

| Orders | Delay | Trading every gap | Trading only when the past says so | Samples it traded in |
|---|---|---|---|---|
| one order after the other | 10 ms | −5.74 | −0.75 | 1 of 2 |
| one order after the other | 50 ms | −9.07 | −0.48 | 1 of 2 |
| one order after the other | 200 ms | −11.23 | +0.00 | 0 of 2 |
| one order after the other | 153 ms, measured from the computer that took the samples | −10.96 | −0.48 | 1 of 2 |
| all orders at once | 10 ms | −12.45 | −1.10 | 1 of 2 |
| all orders at once | 50 ms | −19.73 | +0.00 | 0 of 2 |
| all orders at once | 200 ms | −25.06 | +0.00 | 0 of 2 |
| all orders at once | 153 ms, measured from the computer that took the samples | −24.66 | +0.00 | 0 of 2 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.06841% (median 0.06841%, 2 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 2 samples).
