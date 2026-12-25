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

int main() {
    // As large as the live Binance feed: 17 currencies, 97 pairs, both directions.
    const int currencies = 17, pairs = 97, ticks = 1000000;
    std::mt19937 dice(4);
    std::vector<std::pair<int, int>> all;
    for (int a = 0; a < currencies; a++) {
        for (int b = a + 1; b < currencies; b++) {
            all.push_back({a, b});
        }
    }
    std::shuffle(all.begin(), all.end(), dice);

    std::vector<int> source, target;
    for (int i = 0; i < pairs; i++) {
        source.push_back(all[i].first);
        target.push_back(all[i].second);
        source.push_back(all[i].second);
        target.push_back(all[i].first);
    }
    auto startBuild = Clock::now();
    LoopEngine engine(currencies, source, target);
    double buildMs = nanoseconds(startBuild, Clock::now()) / 1e6;

    std::normal_distribution<double> noise(-0.0001, 0.0001);
    std::vector<int> trade(ticks);
    std::vector<double> rate(ticks);
    for (int i = 0; i < ticks; i++) {
        trade[i] = (int)(dice() % source.size());
        rate[i] = std::exp(noise(dice));
    }
    std::vector<double> times(ticks), empty(ticks);

    long long before = allocations;
    int paying = 0;
    for (int i = 0; i < ticks; i++) {
        auto start = Clock::now();
        TickResult result = engine.onTick(trade[i], rate[i]);
        auto end = Clock::now();
        times[i] = nanoseconds(start, end);
        paying += result.weight < -SMALLEST_GAIN;
    }
    long long made = allocations - before;
    for (int i = 0; i < ticks; i++) {
        auto start = Clock::now();
        auto end = Clock::now();
        empty[i] = nanoseconds(start, end);
    }

    // The ordinary way: search the whole graph again after every price.
    std::vector<Edge> edges;
    for (size_t i = 0; i < source.size(); i++) {
        edges.push_back({source[i], target[i], 0.0001});
    }
    std::vector<double> whole(ticks / 10);
    size_t cycles = 0;
    for (size_t i = 0; i < whole.size(); i++) {
        auto start = Clock::now();
        edges[trade[i]].weight = -std::log(rate[i]);
        cycles += findNegativeCycle(currencies, edges).size();
        whole[i] = nanoseconds(start, Clock::now());
    }

    std::printf("%d currencies, %d pairs, %zu loops listed in %.1f ms\n", currencies, pairs,
                engine.loops().size(), buildMs);
    std::printf("%-34s %9s %9s %9s\n", "nanoseconds per price", "median", "99%", "99.9%");
    print("engine: best loop for this price", times);
    print("Bellman-Ford: any loop at all", whole);
    print("(the clock itself)", empty);
    std::printf("memory allocations in %d prices: %lld\n", ticks, made);
    std::printf("(prices where a loop paid: %d, cycle trades: %zu)\n", paying, cycles);
    return 0;
}
