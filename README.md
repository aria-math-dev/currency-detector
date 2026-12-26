# Evidence so far

9 samples on 2 days, 90 minutes of live Binance prices, 2,641,683 prices, from 2026-12-25T10:27 to 2026-12-26T10:25 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 13.89% to 41.55% of the time, depending on the sample (median 28.31%).

## Could you have taken the money?

386 gaps promised at least one cent each, 14.50 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 386 | +14.48 | 9 of 9 | needs 10 samples |
| one order after the other | 10 ms | 386 | −6.41 | 2 of 9 | needs 10 samples |
| one order after the other | 50 ms | 386 | −10.32 | 0 of 9 | needs 10 samples |
| one order after the other | 200 ms | 386 | −11.67 | 0 of 9 | needs 10 samples |
| one order after the other | 150 ms, measured from the computer that took the samples | 386 | −11.11 | 0 of 9 | needs 10 samples |
| all orders at once | 0 ms | 386 | +14.50 | 9 of 9 | needs 10 samples |
| all orders at once | 10 ms | 386 | −15.24 | 0 of 9 | needs 10 samples |
| all orders at once | 50 ms | 386 | −23.83 | 0 of 9 | needs 10 samples |
| all orders at once | 200 ms | 386 | −29.25 | 0 of 9 | needs 10 samples |
| all orders at once | 150 ms, measured from the computer that took the samples | 386 | −27.67 | 0 of 9 | needs 10 samples |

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
| one order after the other | 10 ms | −6.41 | −0.48 | 1 of 9 |
| one order after the other | 50 ms | −10.32 | +0.00 | 0 of 9 |
| one order after the other | 200 ms | −11.67 | +0.00 | 0 of 9 |
| one order after the other | 150 ms, measured from the computer that took the samples | −11.11 | −0.48 | 1 of 9 |
| all orders at once | 10 ms | −15.24 | −1.12 | 2 of 9 |
| all orders at once | 50 ms | −23.83 | +0.00 | 0 of 9 |
| all orders at once | 200 ms | −29.25 | +0.00 | 0 of 9 |
| all orders at once | 150 ms, measured from the computer that took the samples | −27.67 | −0.73 | 1 of 9 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.19216% (median 0.09843%, 9 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
