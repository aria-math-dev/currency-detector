# current_arbitrage_detector
Currency Arbitrage Detector: Given live exchange rates, find a sequence of conversions that ends in the starting currency with a profit. Model currencies as graph nodes and rates as edges weighted −log(rate). A profitable loop becomes a negative cycle, which Bellman-Ford detects in O(V·E). Output the cycle and its profit %.
