# Evidence so far

8 samples on 2 days, 80 minutes of live Binance prices, 2,309,271 prices, from 2026-12-25T10:27 to 2026-12-26T03:17 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 13.89% to 41.55% of the time, depending on the sample (median 31.83%).

## Could you have taken the money?

328 gaps promised at least one cent each, 13.10 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 328 | +13.09 | 8 of 8 | needs 10 samples |
| one order after the other | 10 ms | 328 | −6.31 | 2 of 8 | needs 10 samples |
| one order after the other | 50 ms | 328 | −9.63 | 0 of 8 | needs 10 samples |
| one order after the other | 200 ms | 328 | −10.45 | 0 of 8 | needs 10 samples |
| one order after the other | 150 ms, measured from the computer that took the samples | 328 | −10.02 | 0 of 8 | needs 10 samples |
| all orders at once | 0 ms | 328 | +13.10 | 8 of 8 | needs 10 samples |
| all orders at once | 10 ms | 328 | −14.49 | 0 of 8 | needs 10 samples |
| all orders at once | 50 ms | 328 | −22.02 | 0 of 8 | needs 10 samples |
| all orders at once | 200 ms | 328 | −25.45 | 0 of 8 | needs 10 samples |
| all orders at once | 150 ms, measured from the computer that took the samples | 328 | −24.58 | 0 of 8 | needs 10 samples |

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
| one order after the other | 10 ms | −6.31 | −0.48 | 1 of 8 |
| one order after the other | 50 ms | −9.63 | +0.00 | 0 of 8 |
| one order after the other | 200 ms | −10.45 | +0.00 | 0 of 8 |
| one order after the other | 150 ms, measured from the computer that took the samples | −10.02 | −0.48 | 1 of 8 |
| all orders at once | 10 ms | −14.49 | −0.73 | 1 of 8 |
| all orders at once | 50 ms | −22.02 | +0.00 | 0 of 8 |
| all orders at once | 200 ms | −25.45 | +0.00 | 0 of 8 |
| all orders at once | 150 ms, measured from the computer that took the samples | −24.58 | −0.73 | 1 of 8 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.19216% (median 0.09843%, 8 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
