// Lets Python call the engine. Built by: python main.py build
#include "engine.h"

#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif

// Returns null if the market is too large.
EXPORT void* engine_new(int nodeCount, int tradeCount, const int* source, const int* target) {
    try {
        return new LoopEngine(nodeCount, std::vector<int>(source, source + tradeCount),
                              std::vector<int>(target, target + tradeCount));
    } catch (const std::exception&) {
        return nullptr;
    }
}

EXPORT void engine_free(void* engine) { delete (LoopEngine*)engine; }

EXPORT void engine_set(void* engine, int tradeCount, const double* rates) {
    for (int i = 0; i < tradeCount; i++) {
        ((LoopEngine*)engine)->setRate(i, rates[i]);
    }
}

static int copyLoop(const Loop& loop, int* trades) {
    for (int i = 0; i < loop.length; i++) {
        trades[i] = loop.trades[i];
    }
    return loop.length;
}

// Writes the best `want` loops, best first: 4 places per loop in `trades` and
// its number of trades in `lengths`. Returns how many were written.
// Only loops of at least `shortest` trades whose weight is below `limit` count.
EXPORT int engine_best(void* handle, int want, int shortest, double limit, int* trades, int* lengths) {
    LoopEngine* engine = (LoopEngine*)handle;
    std::vector<std::pair<double, int>> chosen;
    const std::vector<Loop>& loops = engine->loops();
    for (int id = 0; id < (int)loops.size(); id++) {
        double weight = engine->weightOf(loops[id]);
        if (weight < limit && loops[id].length >= shortest) {
            chosen.push_back({weight, id});
        }
    }
    int found = std::min(want, (int)chosen.size());
    std::partial_sort(chosen.begin(), chosen.begin() + found, chosen.end());
    for (int i = 0; i < found; i++) {
        lengths[i] = copyLoop(loops[chosen[i].second], trades + MAX_TRADES * i);
    }
    return found;
}

// Highest fee per trade at which some loop still breaks even, 0 if none pays.
EXPORT double engine_break_even(void* handle) {
    LoopEngine* engine = (LoopEngine*)handle;
    double best = 0;
    for (const Loop& loop : engine->loops()) {
        // n trades survive while weight - n * log(1 - fee) <= 0
        best = std::max(best, 1 - std::exp(engine->weightOf(loop) / loop.length));
    }
    return best;
}

// Sum of the weights of any list of trades.
EXPORT double engine_weight(void* handle, int length, const int* trades) {
    Loop loop;
    loop.length = length;
    const uint16_t empty = ((LoopEngine*)handle)->emptyTrade();
    for (int i = 0; i < MAX_TRADES; i++) {
        loop.trades[i] = i < length ? (uint16_t)trades[i] : empty;
    }
    return ((LoopEngine*)handle)->weightOf(loop);
}

// One new rate. Writes the best loop using that trade and returns its length.
EXPORT int engine_tick(void* handle, int trade, double rate, double* weight, int* trades) {
    LoopEngine* engine = (LoopEngine*)handle;
    TickResult result = engine->onTick(trade, rate);
    *weight = result.weight;
    if (result.loop == -1) {
        return 0;
    }
    return copyLoop(engine->loops()[result.loop], trades);
}
