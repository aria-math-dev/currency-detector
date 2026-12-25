# Evidence so far

1 sample on 1 day, 10 minutes of live Binance prices, 475,913 prices, from 2026-12-25T10:15 to 2026-12-25T10:15 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 36.09% to 36.09% of the time, depending on the sample (median 36.09%).

## Could you have taken the money?

119 gaps promised at least one cent each, 3.25 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money |
|---|---|---|---|---|
| one order after the other | 0 ms | 119 | +3.23 | 1 of 1 |
| one order after the other | 10 ms | 119 | −18.43 | 0 of 1 |
| one order after the other | 50 ms | 119 | −6.74 | 0 of 1 |
| one order after the other | 200 ms | 119 | −7.16 | 0 of 1 |
| one order after the other | 127 ms, measured from the computer that took the samples | 119 | −6.94 | 0 of 1 |
| all orders at once | 0 ms | 119 | +3.24 | 1 of 1 |
| all orders at once | 10 ms | 119 | −19.90 | 0 of 1 |
| all orders at once | 50 ms | 119 | −11.14 | 0 of 1 |
| all orders at once | 200 ms | 119 | −27.13 | 0 of 1 |
| all orders at once | 127 ms, measured from the computer that took the samples | 119 | −26.01 | 0 of 1 |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 127 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | none of the 15 rules earned anything | | |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 127 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

Highest fee per trade any loop could survive, rupee and Binance together: 0.06207% (median 0.06207%, 1 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 1 samples).
