# Evidence so far

17 samples on 3 days, 169 minutes of live Binance prices, 4,927,059 prices, from 2026-12-25T10:27 to 2026-12-27T22:51 UTC. This file is written by `python main.py evidence`.

A loop paid at a 0.01% fee for 7.38% to 42.58% of the time, depending on the sample (median 22.59%).

## Could you have taken the money?

757 gaps promised at least one cent each, 32.29 dollars together.

| Orders | Delay | Gaps traded | Dollars | Samples that made money | Average per sample (95% range) |
|---|---|---|---|---|---|
| one order after the other | 0 ms | 757 | +32.25 | 17 of 17 | +1.90 (+1.07 to +2.72) |
| one order after the other | 10 ms | 757 | −11.98 | 3 of 17 | −0.70 (−1.24 to −0.17) |
| one order after the other | 50 ms | 757 | −18.52 | 1 of 17 | −1.09 (−1.74 to −0.44) |
| one order after the other | 200 ms | 757 | −22.45 | 0 of 17 | −1.32 (−1.95 to −0.69) |
| one order after the other | 135 ms, measured from the computer that took the samples | 757 | −21.52 | 1 of 17 | −1.27 (−2.00 to −0.53) |
| all orders at once | 0 ms | 757 | +32.29 | 17 of 17 | +1.90 (+1.07 to +2.72) |
| all orders at once | 10 ms | 757 | −24.85 | 0 of 17 | −1.46 (−2.10 to −0.82) |
| all orders at once | 50 ms | 757 | −42.87 | 0 of 17 | −2.52 (−3.65 to −1.40) |
| all orders at once | 200 ms | 757 | −53.08 | 0 of 17 | −3.12 (−4.54 to −1.70) |
| all orders at once | 135 ms, measured from the computer that took the samples | 757 | −49.42 | 0 of 17 | −2.91 (−4.19 to −1.62) |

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
| one order after the other | 10 ms | −11.98 | −0.48 | 1 of 17 |
| one order after the other | 50 ms | −18.52 | +0.00 | 0 of 17 |
| one order after the other | 200 ms | −22.45 | +0.00 | 0 of 17 |
| one order after the other | 135 ms, measured from the computer that took the samples | −21.52 | −0.48 | 1 of 17 |
| all orders at once | 10 ms | −24.85 | −1.12 | 2 of 17 |
| all orders at once | 50 ms | −42.87 | +0.00 | 0 of 17 |
| all orders at once | 200 ms | −53.08 | +0.00 | 0 of 17 |
| all orders at once | 135 ms, measured from the computer that took the samples | −49.42 | −0.73 | 1 of 17 |

Highest fee per trade any loop could survive, rupee and Binance together: 0.22029% (median 0.11194%, 17 samples).

Highest fee per trade any loop could survive, forex: 0% (median 0%, 6 samples).
