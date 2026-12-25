# Evidence so far

4 samples on 1 day, 40 minutes of live Binance prices, 1,120,036 prices, from 2026-12-25T10:27 to 2026-12-25T19:35 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 18.34% to 33.2% of the time, depending on the sample (median 31.83%).

## Could you have taken the money?

216 gaps promised at least one cent each, 6.41 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 216 | +6.40 | 4 of 4 | needs 10 samples |
| one order after the other | 10 ms | 216 | −4.99 | 1 of 4 | needs 10 samples |
| one order after the other | 50 ms | 216 | −6.67 | 0 of 4 | needs 10 samples |
| one order after the other | 200 ms | 216 | −7.15 | 0 of 4 | needs 10 samples |
| one order after the other | 135 ms, measured from the computer that took the samples | 216 | −6.68 | 0 of 4 | needs 10 samples |
| all orders at once | 0 ms | 216 | +6.41 | 4 of 4 | needs 10 samples |
| all orders at once | 10 ms | 216 | −10.32 | 0 of 4 | needs 10 samples |
| all orders at once | 50 ms | 216 | −14.56 | 0 of 4 | needs 10 samples |
| all orders at once | 200 ms | 216 | −16.03 | 0 of 4 | needs 10 samples |
| all orders at once | 135 ms, measured from the computer that took the samples | 216 | −15.75 | 0 of 4 | needs 10 samples |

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
| one order after the other | 10 ms | −4.99 | −0.48 | 1 of 4 |
| one order after the other | 50 ms | −6.67 | +0.00 | 0 of 4 |
| one order after the other | 200 ms | −7.15 | +0.00 | 0 of 4 |
| one order after the other | 135 ms, measured from the computer that took the samples | −6.68 | −0.48 | 1 of 4 |
| all orders at once | 10 ms | −10.32 | −0.73 | 1 of 4 |
| all orders at once | 50 ms | −14.56 | +0.00 | 0 of 4 |
| all orders at once | 200 ms | −16.03 | +0.00 | 0 of 4 |
| all orders at once | 135 ms, measured from the computer that took the samples | −15.75 | −0.73 | 1 of 4 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.13529% (median 0.09843%, 4 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 4 samples).
