// Copy of data/*.json so the page also opens straight from disk. A test keeps them equal.
const MARKETS = {
  "snapshot": [
    {"base": "ETH", "quote": "BTC", "bid": 0.03183, "bid_size": 28.183, "ask": 0.03184, "ask_size": 34.53},
    {"base": "BTC", "quote": "USDT", "bid": 48914.31, "bid_size": 12.85006, "ask": 48914.32, "ask_size": 0.00807},
    {"base": "ETH", "quote": "USDT", "bid": 1557.0, "bid_size": 153.6444, "ask": 1557.01, "ask_size": 0.0033},
    {"base": "BTC", "quote": "EUR", "bid": 45644.68, "bid_size": 0.0041, "ask": 45644.69, "ask_size": 0.00094},
    {"base": "ETH", "quote": "EUR", "bid": 1453.13, "bid_size": 0.011, "ask": 1453.14, "ask_size": 0.011},
    {"base": "EUR", "quote": "USDT", "bid": 1.0716, "bid_size": 46553.6, "ask": 1.0717, "ask_size": 15979.6},
  ],
  "sample": [
    {"base": "EUR", "quote": "USD", "bid": 1.0999, "bid_size": 10000, "ask": 1.1001, "ask_size": 10000},
    {"base": "EUR", "quote": "GBP", "bid": 0.8699, "bid_size": 10000, "ask": 0.8701, "ask_size": 10000},
    {"base": "GBP", "quote": "USD", "bid": 1.2799, "bid_size": 10000, "ask": 1.2801, "ask_size": 10000},
    {"base": "USD", "quote": "JPY", "bid": 149.99, "bid_size": 10000, "ask": 150.01, "ask_size": 10000},
    {"base": "EUR", "quote": "JPY", "bid": 164.98, "bid_size": 10000, "ask": 165.02, "ask_size": 10000},
  ],
};

if (typeof module !== "undefined") module.exports = MARKETS;
