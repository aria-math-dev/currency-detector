// Looks through one day of real trades, second by second, for loops of 3 trades that would have paid.
#pragma once

#include <algorithm>
#include <cmath>
#include <vector>

struct LevelResult {
    long long open = 0;     // seconds in which some loop paid at this fee
    long long tried = 0;    // of those, how many could be tried again one second later
    long long won = 0;      // and how many of these tries still made money
    double sum = 0;         // all those tries together, in percent of the money put in
};

struct Triangle {
    int trades[3];
};

inline std::vector<Triangle> listTriangles(int nodeCount, const std::vector<int>& source,
                                           const std::vector<int>& target) {
    std::vector<int> between(nodeCount * nodeCount, -1);
    for (int i = 0; i < (int)source.size(); i++) {
        between[source[i] * nodeCount + target[i]] = i;
    }
    std::vector<Triangle> found;
    for (int a = 0; a < nodeCount; a++) {
        for (int b = a + 1; b < nodeCount; b++) {        // a is the lowest number, so each loop is listed once
            for (int c = a + 1; c < nodeCount; c++) {
                int first = between[a * nodeCount + b], second = between[b * nodeCount + c];
                int third = between[c * nodeCount + a];
                if (b != c && first >= 0 && second >= 0 && third >= 0) {
                    found.push_back({{first, second, third}});
                }
            }
        }
    }
    return found;
}

// gain[trade * seconds + t] is log(rate) of the last trade in second t, or NAN if there was none.
// Returns the seconds in which at least one whole loop was traded. highest is the best loop's gain.
inline long long lookThroughDay(int seconds, const double* gain, const std::vector<Triangle>& loops, int levels,
                                const double* fees, LevelResult* results, double* highest) {
    std::vector<double> best(seconds, -INFINITY);
    std::vector<int> which(seconds, -1);
    auto total = [&](const Triangle& loop, int t) {
        return gain[(size_t)loop.trades[0] * seconds + t] + gain[(size_t)loop.trades[1] * seconds + t] +
               gain[(size_t)loop.trades[2] * seconds + t];
    };
    for (int i = 0; i < (int)loops.size(); i++) {
        for (int t = 0; t < seconds; t++) {
            double sum = total(loops[i], t);   // NAN if a trade is missing, and then never larger
            if (sum > best[t]) {
                best[t] = sum;
                which[t] = i;
            }
        }
    }
    long long checked = 0;
    for (int t = 0; t < seconds; t++) {
        if (which[t] == -1) {
            continue;
        }
        checked++;
        *highest = std::max(*highest, best[t]);
        double later = t + 1 < seconds ? total(loops[which[t]], t + 1) : NAN;
        for (int level = 0; level < levels; level++) {
            double cost = 3 * std::log(1 - fees[level]);
            if (best[t] + cost <= 1e-12) {
                continue;
            }
            results[level].open++;
            if (!std::isnan(later)) {
                results[level].tried++;
                results[level].won += later + cost > 1e-12;
                results[level].sum += 100 * std::expm1(later + cost);
            }
        }
    }
    return checked;
}
