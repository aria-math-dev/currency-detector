// Measures how long the engine takes from a new price to an answer.
//
// Build: g++ -O3 -march=native -std=c++17 -o latency cpp/latency.cpp
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <random>

#include "detector.h"
#include "engine.h"
#include "search.h"

// Count every memory allocation, to prove the fast part makes none.
static long long allocations = 0;
void* operator new(std::size_t size) {
    allocations++;
    void* memory = std::malloc(size);
    if (memory == nullptr) {
        throw std::bad_alloc();
    }
    return memory;
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }

using Clock = std::chrono::steady_clock;

static double nanoseconds(Clock::time_point start, Clock::time_point end) {
    return std::chrono::duration<double, std::nano>(end - start).count();
}

static void print(const char* name, std::vector<double>& times) {
    std::sort(times.begin(), times.end());
    size_t n = times.size();
    std::printf("%-34s %9.0f %9.0f %9.0f\n", name, times[n / 2], times[n * 99 / 100], times[n * 999 / 1000]);
}

struct Market {
    int currencies = 0;
    std::vector<int> source, target;
    std::vector<double> firstRate;
    std::vector<int> trade;      // which trade each price belongs to
    std::vector<double> rate;
};

// As large as the live Binance feed: 17 currencies, 97 pairs, both directions.
static Market madeUp() {
    Market market;
    market.currencies = 17;
    const int pairs = 97, prices = 1000000;
    std::mt19937 dice(4);
    std::vector<std::pair<int, int>> all;
    for (int a = 0; a < market.currencies; a++) {
        for (int b = a + 1; b < market.currencies; b++) {
            all.push_back({a, b});
        }
    }
    std::shuffle(all.begin(), all.end(), dice);
    for (int i = 0; i < pairs; i++) {
        market.source.push_back(all[i].first);
        market.target.push_back(all[i].second);
        market.source.push_back(all[i].second);
        market.target.push_back(all[i].first);
    }
    market.firstRate.assign(market.source.size(), 0.9999);
    std::normal_distribution<double> noise(-0.0001, 0.0001);
    for (int i = 0; i < prices; i++) {
        market.trade.push_back((int)(dice() % market.source.size()));
        market.rate.push_back(std::exp(noise(dice)));
    }
    return market;
}

// Real prices, saved by: python main.py watch --prices logs/prices.txt
static bool readFile(const char* path, Market& market) {
    std::FILE* file = std::fopen(path, "r");
    if (file == nullptr) {
        return false;
    }
    int trades = 0, prices = 0;
    bool good = std::fscanf(file, "%d %d %d", &market.currencies, &trades, &prices) == 3;
    for (int i = 0; good && i < trades; i++) {
        int source, target;
        double rate;
        good = std::fscanf(file, "%d %d %lf", &source, &target, &rate) == 3;
        market.source.push_back(source);
        market.target.push_back(target);
        market.firstRate.push_back(rate);
    }
    for (int i = 0; good && i < prices; i++) {
        int trade;
        double rate;
        good = std::fscanf(file, "%d %lf", &trade, &rate) == 2 && trade >= 0 && trade < trades;
        market.trade.push_back(trade);
        market.rate.push_back(rate);
    }
    std::fclose(file);
    return good && prices > 0;
}

int main(int count, char** words) {
    Market market;
    if (count > 1) {
        if (!readFile(words[1], market)) {
            std::fprintf(stderr, "cannot read %s\n", words[1]);
            return 1;
        }
    } else {
        market = madeUp();
    }
    const int prices = (int)market.trade.size();

    auto startBuild = Clock::now();
    LoopEngine engine(market.currencies, market.source, market.target);
    double buildMs = nanoseconds(startBuild, Clock::now()) / 1e6;
    for (size_t i = 0; i < market.firstRate.size(); i++) {
        engine.setRate((int)i, market.firstRate[i]);
    }

    std::vector<double> times(prices), empty(prices);
    long long before = allocations;
    int paying = 0;
    for (int i = 0; i < prices; i++) {
        auto start = Clock::now();
        TickResult result = engine.onTick(market.trade[i], market.rate[i]);
        auto end = Clock::now();
        times[i] = nanoseconds(start, end);
        paying += result.weight < -SMALLEST_GAIN;
    }
    long long made = allocations - before;
    for (int i = 0; i < prices; i++) {
        auto start = Clock::now();
        auto end = Clock::now();
        empty[i] = nanoseconds(start, end);
    }

    // Real prices come milliseconds apart, and other work pushes the engine's
    // data out of the fast processor caches in between. Copy that by writing
    // over 8 MB of other memory before each price.
    std::vector<double> cold(std::min(prices, 20000));
    std::vector<char> other(8 << 20);
    for (size_t i = 0; i < cold.size(); i++) {
        for (size_t place = 0; place < other.size(); place += 64) {
            other[place]++;
        }
        auto start = Clock::now();
        TickResult result = engine.onTick(market.trade[i], market.rate[i]);
        cold[i] = nanoseconds(start, Clock::now());
        paying += result.loop == -2;   // never true, but keeps the result in use
    }

    // The ordinary way: search the whole graph again after every price.
    std::vector<Edge> edges;
    for (size_t i = 0; i < market.source.size(); i++) {
        edges.push_back({market.source[i], market.target[i], -std::log(market.firstRate[i])});
    }
    std::vector<double> whole(std::min(prices, 100000));
    size_t cycles = 0;
    for (size_t i = 0; i < whole.size(); i++) {
        auto start = Clock::now();
        edges[market.trade[i]].weight = -std::log(market.rate[i]);
        cycles += findNegativeCycle(market.currencies, edges).size();
        whole[i] = nanoseconds(start, Clock::now());
    }

    // The best 10 loops of any length, searched again after every price.
    std::vector<double> weight, any(std::min(prices, 20000));
    for (double rate : market.firstRate) {
        weight.push_back(-std::log(rate));
    }
    size_t longest = 0;
    for (size_t i = 0; i < any.size(); i++) {
        auto start = Clock::now();
        weight[market.trade[i]] = -std::log(market.rate[i]);
        LoopSearch search(market.currencies, market.source, market.target, weight);
        const std::vector<FoundLoop>& found = search.run(10, 2, -SMALLEST_GAIN, 3000000);
        any[i] = nanoseconds(start, Clock::now());
        if (!found.empty()) {
            longest = std::max(longest, found[0].trades.size());
        }
    }

    std::printf("%s prices, %d currencies, %zu pairs, %zu loops listed in %.1f ms\n",
                count > 1 ? "Real" : "Made-up", market.currencies, market.source.size() / 2,
                engine.loops().size(), buildMs);
    std::printf("%-34s %9s %9s %9s\n", "nanoseconds per price", "median", "99%", "99.9%");
    print("engine: best loop for this price", times);
    print("engine, after other work", cold);
    print("search: loops of any length", any);
    print("Bellman-Ford: any loop at all", whole);
    print("(the clock itself)", empty);
    std::printf("memory allocations in %d prices: %lld\n", prices, made);
    std::printf("(prices where a loop paid: %d, cycle trades: %zu, longest best loop: %zu)\n", paying, cycles, longest);
    return 0;
}
