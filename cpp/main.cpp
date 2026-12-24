// Reads markets from standard input until it ends. Each market is:
//     V E
//     source target rate      (E lines, currencies numbered 0 to V-1)
//
// Prints one line per market: microseconds per search, number of trades in the
// loop (0 = no arbitrage), then the edge numbers of the loop.
//
// Build:  g++ -O2 -std=c++17 -o detector cpp/main.cpp
// Run:    ./detector [repeats] < markets.txt

#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <vector>

#include "detector.h"

int main(int argc, char* argv[]) {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);

    int repeats = 1;
    if (argc > 1) {
        repeats = std::atoi(argv[1]);
    }
    if (repeats < 1) {
        std::cerr << "repeats must be at least 1\n";
        return 1;
    }

    int nodeCount, edgeCount;
    while (std::cin >> nodeCount >> edgeCount) {
        if (nodeCount < 0 || edgeCount < 0) {
            std::cerr << "V and E cannot be negative\n";
            return 1;
        }
        std::vector<Edge> edges;
        for (int i = 0; i < edgeCount; i++) {
            Edge edge;
            double rate;
            if (!(std::cin >> edge.source >> edge.target >> rate)) {
                std::cerr << "expected: source target rate\n";
                return 1;
            }
            bool badNode = edge.source < 0 || edge.source >= nodeCount ||
                           edge.target < 0 || edge.target >= nodeCount;
            if (badNode || !std::isfinite(rate) || rate <= 0) {
                std::cerr << "bad edge " << i << "\n";
                return 1;
            }
            edge.weight = -std::log(rate);
            edges.push_back(edge);
        }

        std::vector<int> cycle;
        auto start = std::chrono::steady_clock::now();
        for (int i = 0; i < repeats; i++) {
            cycle = findNegativeCycle(nodeCount, edges);
        }
        auto end = std::chrono::steady_clock::now();
        double total = std::chrono::duration<double, std::micro>(end - start).count();

        std::cout << total / repeats << " " << cycle.size();
        for (int edgeIndex : cycle) {
            std::cout << " " << edgeIndex;
        }
        std::cout << "\n";
    }
    return 0;
}
