# Evidence so far

1 sample on 1 day, 10 minutes of live Binance prices, 537,637 prices, from 2026-12-25T10:27 to 2026-12-25T10:27 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 31.83% to 31.83% of the time, depending on the sample (median 31.83%).

## Could you have taken the money?

214 gaps promised at least one cent each, 5.84 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money |
|---|---|---|---|---|
| one order after the other | 0 ms | 214 | +5.81 | 1 of 1 |
| one order after the other | 10 ms | 214 | −2.18 | 0 of 1 |
| one order after the other | 50 ms | 214 | −5.47 | 0 of 1 |
| one order after the other | 200 ms | 214 | −7.40 | 0 of 1 |
| one order after the other | 153 ms, measured from the computer that took the samples | 214 | −7.03 | 0 of 1 |
| all orders at once | 0 ms | 214 | +5.84 | 1 of 1 |
| all orders at once | 10 ms | 214 | −7.27 | 0 of 1 |
| all orders at once | 50 ms | 214 | −14.02 | 0 of 1 |
| all orders at once | 200 ms | 214 | −18.96 | 0 of 1 |
| all orders at once | 153 ms, measured from the computer that took the samples | 214 | −18.41 | 0 of 1 |

## Would better rules help?

The rules (least promise, most trades in a loop) that did best on the first half of the gaps, tried on the second half, which they had not seen:

| Orders | Delay | Best rules in the first half | First half | Second half |
|---|---|---|---|---|
| one order after the other | 10 ms | none of the 15 rules earned anything | | |
| one order after the other | 50 ms | none of the 15 rules earned anything | | |
| one order after the other | 200 ms | none of the 15 rules earned anything | | |
| one order after the other | 153 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |
| all orders at once | 10 ms | none of the 15 rules earned anything | | |
| all orders at once | 50 ms | none of the 15 rules earned anything | | |
| all orders at once | 200 ms | none of the 15 rules earned anything | | |
| all orders at once | 153 ms, measured from the computer that took the samples | none of the 15 rules earned anything | | |

Highest fee per trade any loop could survive, rupee and Binance together: 0.03591% (median 0.03591%, 1 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 1 samples).
