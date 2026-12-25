// Lets Python call the C++ code. Built by: python main.py build
#include <memory>

#include "engine.h"
#include "search.h"

#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif

struct Market {
    int nodeCount;
    std::vector<int> source, target;
    std::vector<double> weight;
    std::unique_ptr<LoopEngine> engine;   // only after market_listen
};

EXPORT void* market_new(int nodeCount, int tradeCount, const int* source, const int* target) {
    return new Market{nodeCount, std::vector<int>(source, source + tradeCount),
                      std::vector<int>(target, target + tradeCount), std::vector<double>(tradeCount), nullptr};
}

EXPORT void market_free(void* market) { delete (Market*)market; }

EXPORT void market_set(void* handle, const double* rates) {
    Market* market = (Market*)handle;
    for (int i = 0; i < (int)market->weight.size(); i++) {
        market->weight[i] = -std::log(rates[i]);
        if (market->engine) {
            market->engine->setRate(i, rates[i]);
        }
    }
}

// The best `want` loops, best first. Loop i has lengths[i] trades, which start
// at trades[i * nodeCount]. Returns how many there are. Every loop of up to
// `finished` trades was considered.
EXPORT int market_search(void* handle, int want, int shortest, double limit, long long steps, double* weights,
                         int* trades, int* lengths, int* finished) {
    Market* market = (Market*)handle;
    LoopSearch search(market->nodeCount, market->source, market->target, market->weight);
    const std::vector<FoundLoop>& found = search.run(want, shortest, limit, steps);
    for (int i = 0; i < (int)found.size(); i++) {
        weights[i] = found[i].weight;
        lengths[i] = (int)found[i].trades.size();
        std::copy(found[i].trades.begin(), found[i].trades.end(), trades + i * market->nodeCount);
    }
    *finished = search.finished();
    return (int)found.size();
}

EXPORT double market_lowest_average(void* handle) {
    Market* market = (Market*)handle;
    return lowestAverageWeight(market->nodeCount, market->source, market->target, market->weight);
}

// Get ready for market_tick. Returns 0 if there are too many loops to list.
EXPORT int market_listen(void* handle) {
    Market* market = (Market*)handle;
    try {
        market->engine.reset(new LoopEngine(market->nodeCount, market->source, market->target));
    } catch (const std::exception&) {
        return 0;
    }
    for (int i = 0; i < (int)market->weight.size(); i++) {
        market->engine->setRate(i, std::exp(-market->weight[i]));
    }
    return 1;
}

// One new rate. Writes the best loop of up to 4 trades that uses it, and returns its length.
EXPORT int market_tick(void* handle, int trade, double rate, double* weight, int* trades) {
    Market* market = (Market*)handle;
    market->weight[trade] = -std::log(rate);
    TickResult result = market->engine->onTick(trade, rate);
    *weight = result.weight;
    if (result.loop == -1) {
        return 0;
    }
    const Loop& loop = market->engine->loops()[result.loop];
    std::copy(loop.trades, loop.trades + loop.length, trades);
    return loop.length;
}
