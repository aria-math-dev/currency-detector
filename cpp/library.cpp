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

// Writes the best `want` loops that pay, best first: 4 places per loop in
// `trades` and its number of trades in `lengths`. Returns how many were written.
// `cost` is an extra weight per trade, used only to rank them.
EXPORT int engine_best(void* handle, int want, double cost, int* trades, int* lengths) {
    LoopEngine* engine = (LoopEngine*)handle;
    std::vector<std::pair<double, int>> paying;
    const std::vector<Loop>& loops = engine->loops();
    for (int id = 0; id < (int)loops.size(); id++) {
        double weight = engine->weightOf(loops[id]);
        if (weight < -SMALLEST_GAIN) {
            paying.push_back({weight + cost * loops[id].length, id});
        }
    }
    int found = std::min(want, (int)paying.size());
    std::partial_sort(paying.begin(), paying.begin() + found, paying.end());
    for (int i = 0; i < found; i++) {
        lengths[i] = copyLoop(loops[paying[i].second], trades + MAX_TRADES * i);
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
