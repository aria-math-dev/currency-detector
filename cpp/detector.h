// Bellman-Ford negative cycle detection. Same algorithm as arbitrage/detector.py.
#pragma once

#include <vector>

struct Edge {
    int source;
    int target;
    double weight;   // -log(rate)
};

const double EPSILON = 1e-12;   // smaller improvements are float rounding

// Follow the edgeInto links backwards. If a walk meets itself, that is a
// negative cycle. Returns the edge positions in trade order, or empty.
inline std::vector<int> traceCycle(const std::vector<Edge>& edges,
                                   const std::vector<int>& edgeInto) {
    int nodeCount = (int)edgeInto.size();
    std::vector<int> seenOnWalk(nodeCount, -1);

    for (int start = 0; start < nodeCount; start++) {
        int node = start;
        while (seenOnWalk[node] == -1 && edgeInto[node] != -1) {
            seenOnWalk[node] = start;
            node = edges[edgeInto[node]].source;
        }
        if (seenOnWalk[node] != start) {
            continue;   // reached the end, or a node checked on an earlier walk
        }

        // Collect the cycle backwards, then reverse it.
        std::vector<int> backwards;
        int current = node;
        do {
            int edgeIndex = edgeInto[current];
            backwards.push_back(edgeIndex);
            current = edges[edgeIndex].source;
        } while (current != node);

        std::vector<int> cycle;
        for (int i = (int)backwards.size() - 1; i >= 0; i--) {
            cycle.push_back(backwards[i]);
        }
        return cycle;
    }
    return {};
}

// Returns the positions (in edges) of one negative cycle in trade order.
// Returns an empty vector when there is no negative cycle.
inline std::vector<int> findNegativeCycle(int nodeCount, const std::vector<Edge>& edges) {
    std::vector<double> distance(nodeCount, 0.0);   // start everywhere at once
    std::vector<int> edgeInto(nodeCount, -1);       // last edge that improved a node

    for (int pass = 0; pass < nodeCount; pass++) {
        bool changed = false;
        for (int i = 0; i < (int)edges.size(); i++) {
            double candidate = distance[edges[i].source] + edges[i].weight;
            if (candidate < distance[edges[i].target] - EPSILON) {
                distance[edges[i].target] = candidate;
                edgeInto[edges[i].target] = i;
                changed = true;
            }
        }
        if (!changed) {
            return {};   // nothing improved, so there is no negative cycle
        }
        // Stop as soon as a cycle appears instead of always running V passes.
        std::vector<int> cycle = traceCycle(edges, edgeInto);
        if (!cycle.empty()) {
            return cycle;
        }
    }
    return {};
}
