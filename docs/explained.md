# The project, explained from zero

Read this next to the code. Each part says which file it belongs to.

## 1. The question

You have 1,000 dollars. You buy euros, use them to buy pounds, and use those to buy dollars again. Do you end with more than 1,000? If yes, that circle of trades is an **arbitrage loop**.

A loop pays when its rates **multiply to more than 1**:

| Trade | Rate | You hold |
|---|---|---|
| start | | 1 EUR |
| EUR to GBP | 0.8699 | 0.8699 GBP |
| GBP to USD | 1.2799 | 1.1134 USD |
| USD to EUR | 1 / 1.1001 | 1.0121 EUR |

That is a gain of 1.21%. (These are the example prices in `data/sample.json`.)

## 2. Prices become a graph (`graph.py`)

Currencies are dots, trades are arrows. One quote gives two arrows, because you **sell at the bid** and **buy at the ask**:

- EUR to USD at rate `bid`
- USD to EUR at rate `1 / ask`

The bid is always a little lower than the ask. Using one middle price instead would show profits that nobody can collect.

## 3. Multiplying becomes adding (`Edge.weight`)

Path-finding algorithms add numbers. Logarithms turn a product into a sum, so each arrow gets the weight `-log(rate)`:

| Trade | Rate | Weight |
|---|---|---|
| EUR to GBP | 0.8699 | +0.1394 |
| GBP to USD | 1.2799 | −0.2468 |
| USD to EUR | 0.9090 | +0.0954 |
| **Total** | **1.0121** | **−0.0120** |

A product above 1 is a total **below 0**. So "is there a profitable loop?" becomes "is there a **negative cycle**?"

## 4. Bellman-Ford (`detector.py`)

**Idea:** keep the lowest known distance to every currency, and keep improving it.

1. Every distance starts at 0.
2. Go through all arrows. If going through an arrow gives a lower distance, write that down, and remember which arrow did it.
3. Repeat.

With V currencies and no negative cycle, nothing can improve any more after V passes, because the shortest way never visits a currency twice. If it can still improve, some way goes around in a circle and gets cheaper every time. That circle is the profitable loop.

**A small trick:** after each pass the code follows the remembered arrows backwards. If they form a circle, that is already a negative cycle, so it can stop early.

**Cost:** V passes over E arrows, so `O(V x E)`.

**Why not Dijkstra?** Dijkstra never looks again at a currency it has finished. That is only safe if no weight is negative, and here many are.

## 5. The best loop, not just any loop (`search.py`, `cpp/search.h`)

Bellman-Ford stops at the first loop it meets. To find the best one, this search walks along arrows, one trade at a time, and gives up on a path as soon as it cannot win.

**When can it give up?** Imagine a loop with a total of −12 over 4 trades, an average of −3 per trade. Going around it, you can always choose a starting point from which you are never behind the average: after 1 trade at −3 or better, after 2 at −6 or better, and so on. So the search only follows paths that are at or below their fair share. The loop is still found, from its good starting point, and almost all other paths are dropped after one or two trades.

**Can it always finish?** No. Finding the best loop of any length is NP-hard. It tries short loops first, and if it runs out of steps, the screen says up to which length it is complete.

## 6. The fast engine (`cpp/engine.h`)

One new price can only change loops that use it. So the engine lists all loops of up to 4 trades once, and after each price it only adds up the loops with that trade. The numbers it needs lie next to each other in memory, which is what makes it fast: about 0.2 microseconds.

## 7. Is it real money? (`paper.py`, `risk.py`)

A pretend trade sends one order after the other. Each arrives late, and only fills at the price we saw or better. If a price is gone halfway, we hold a currency we never wanted and sell it at a loss.

A second pretend trader sends all orders at once. That is faster, but it needs money waiting in every currency, and when one price is gone the other trades have already been made. In our runs it lost more.

`risk.py` stops an account that lost too much, lost too often in a row, or when somebody creates a file named `STOP`.

**The result:** in a year of real trades it only earned on average when trading was free. With a fee of 0.01% or more it lost.

**Could you wait for a better price?** That was tested too (`history.py`, `cpp/waiting.h`). One order names a price and waits, the other two follow when it fills. It lost as well, even without a fee: people take your offer mostly when the price is about to move against you. Traders call this adverse selection.

## Questions to expect

| Question | Short answer |
|---|---|
| Why logarithms? | They turn "product above 1" into "sum below 0". |
| Why does Bellman-Ford need V passes? | A shortest way visits each currency at most once. |
| Why two searches? | One says if any loop pays. The other finds the best. |
| Why C++? | The search after every price. Everything else stays in Python. |
| Why does it lose money? | Prices move before the orders arrive, and fees are larger than the gaps. |
| Why not use waiting orders? | Tested on real trades: they fill when the price turns against you, so they lost too. |
| How do you know the search is right? | It is compared with trying every possible loop on hundreds of random markets. |
| What would you do next? | Test with a delay shorter than a second, using recorded order books instead of trades. |
