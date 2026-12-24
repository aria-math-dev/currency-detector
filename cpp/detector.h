// Bellman-Ford negative cycle detection. Same algorithm as arbitrage/detector.py.
#pragma once

#include <vector>

struct Edge {
    int source;
    int target;
    double weight;   // -log(rate)
};

const double EPSILON = 1e-12;   // smaller improvements are float rounding

// Returns the positions (in edges) of one negative cycle in trade order.
// Returns an empty vector when there is no negative cycle.
inline std::vector<int> findNegativeCycle(int nodeCount, const std::vector<Edge>& edges) {
    std::vector<double> distance(nodeCount, 0.0);   // start everywhere at once
    std::vector<int> edgeInto(nodeCount, -1);       // last edge that improved a node

    int lastChanged = -1;
    for (int pass = 0; pass < nodeCount; pass++) {
        lastChanged = -1;
        for (int i = 0; i < (int)edges.size(); i++) {
            double candidate = distance[edges[i].source] + edges[i].weight;
            if (candidate < distance[edges[i].target] - EPSILON) {
                distance[edges[i].target] = candidate;
                edgeInto[edges[i].target] = i;
                lastChanged = edges[i].target;
            }
        }
        if (lastChanged == -1) {
            return {};   // nothing improved, so there is no negative cycle
        }
    }
    if (lastChanged == -1) {
        return {};       // no nodes at all
    }

    // lastChanged may only hang off the cycle. V steps back lands on the cycle.
    int node = lastChanged;
    for (int step = 0; step < nodeCount; step++) {
        node = edges[edgeInto[node]].source;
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
