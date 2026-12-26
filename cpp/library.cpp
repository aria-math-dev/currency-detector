// Lets Python call the C++ code. Built by: python main.py build
#include <memory>

#include "engine.h"
#include "history.h"
#include "waiting.h"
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
    std::unique_ptr<LoopSearch> search;   // kept from one price to the next
    int updates;

    void newWeight(int trade, double value) {
        weight[trade] = value;
        // Now and then start afresh, because old middle prices make the search slower.
        if (search && ++updates < 5000) {
            search->update(trade, value);
        } else {
            search.reset();
        }
    }
};

EXPORT void* market_new(int nodeCount, int tradeCount, const int* source, const int* target) {
    return new Market{nodeCount, std::vector<int>(source, source + tradeCount),
                      std::vector<int>(target, target + tradeCount), std::vector<double>(tradeCount), nullptr, nullptr, 0};
}

EXPORT void market_free(void* market) { delete (Market*)market; }

EXPORT void market_set(void* handle, const double* rates) {
    Market* market = (Market*)handle;
    market->search.reset();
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
    if (!market->search) {
        market->search.reset(new LoopSearch(market->nodeCount, market->source, market->target, market->weight));
        market->updates = 0;
    }
    const std::vector<FoundLoop>& found = market->search->run(want, shortest, limit, steps);
    for (int i = 0; i < (int)found.size(); i++) {
        weights[i] = found[i].weight;
        lengths[i] = (int)found[i].trades.size();
        std::copy(found[i].trades.begin(), found[i].trades.end(), trades + i * market->nodeCount);
    }
    *finished = market->search->finished();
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
    market->newWeight(trade, -std::log(rate));
    TickResult result = market->engine->onTick(trade, rate);
    *weight = result.weight;
    if (result.loop == -1) {
        return 0;
    }
    const Loop& loop = market->engine->loops()[result.loop];
    std::copy(loop.trades, loop.trades + loop.length, trades);
    return loop.length;
}

// One day of real trades, see history.h. Writes 8 numbers per fee level: open, tried, won, sum, late, lateSum, slow and slowSum.
EXPORT long long history_day(int nodeCount, int tradeCount, const int* source, const int* target, int seconds,
                             const double* gain, int longest, int levels, const double* fees, double* results, double* highest,
                             int* loopCount) {
    std::vector<TradeLoop> loops = listLoops(nodeCount, std::vector<int>(source, source + tradeCount),
                                        std::vector<int>(target, target + tradeCount), longest);
    std::vector<LevelResult> found(levels);
    *highest = -INFINITY;
    *loopCount = (int)loops.size();
    long long checked = lookThroughDay(tradeCount, seconds, gain, loops, longest, levels, fees, found.data(), highest);
    for (int i = 0; i < levels; i++) {
        results[i * 8] = (double)found[i].open;
        results[i * 8 + 1] = (double)found[i].tried;
        results[i * 8 + 2] = (double)found[i].won;
        results[i * 8 + 3] = found[i].sum;
        results[i * 8 + 4] = (double)found[i].late;
        results[i * 8 + 5] = found[i].lateSum;
        results[i * 8 + 6] = (double)found[i].slow;
        results[i * 8 + 7] = found[i].slowSum;
    }
    return checked;
}

// The same day for people who name a price and wait, see waiting.h. waiters has 4 numbers for each of them: the
// fee to wait, the fee in a hurry, the place (0 last, 1 first, 2 own price) and the margin. Writes 6 numbers for
// each of them and each trade that waited: placed, filled, finished, won, sum and dollars.
EXPORT void waiting_day(int nodeCount, int tradeCount, const int* source, const int* target, int seconds,
                        const double* gain, const double* worst, const double* amount, const double* priceStep,
                        int waiterCount, const double* waiters, int firstTrade, int step, double* results) {
    std::vector<double> rest;
    std::vector<int> route;
    WaitingMarket market(seconds, nodeCount, gain, worst, amount, priceStep, std::vector<int>(source, source + tradeCount),
                         std::vector<int>(target, target + tradeCount));
    for (int trade = firstTrade; trade < tradeCount; trade += step) {
        market.waysHome(trade, rest, route);
        for (int i = 0; i < waiterCount; i++) {
            const double* row = waiters + i * 4;
            Waiter waiter{row[0], row[1], static_cast<decltype(Waiter::place)>((int)row[2]), row[3]};
            WaitingResult found = market.wait(trade, rest, route, waiter);
            double* out = results + ((size_t)i * tradeCount + trade) * 6;
            out[0] = (double)found.placed;
            out[1] = (double)found.filled;
            out[2] = (double)found.judged;
            out[3] = (double)found.won;
            out[4] = found.sum;
            out[5] = found.dollars;
        }
    }
}
