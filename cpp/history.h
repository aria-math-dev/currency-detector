// Looks through one day of real trades, second by second, for loops of 3 or more trades that would have paid.
#pragma once

#include <algorithm>
#include <cmath>
#include <vector>

struct LevelResult {
    long long open = 0;     // seconds in which some loop paid at this fee
    long long tried = 0;    // of those, how many were tried again one second later: all but the ones at the very end
    long long won = 0;      // and how many of these tries still made money
    double sum = 0;         // all those tries together, in percent of the money put in
    long long late = 0;     // tries where some pair did not trade in that second, so its next trade was waited for
    double lateSum = 0;     // the part of sum that these brought
    long long slow = 0;     // of the late ones, those that waited more than 10 seconds
    double slowSum = 0;
};

struct TradeLoop {
    std::vector<int> trades;
};

// Adds every loop that starts at path[0] and only visits higher numbers, so each loop is listed once.
inline void walk(int nodeCount, const std::vector<int>& between, std::vector<int>& path, std::vector<int>& used,
                 int longest, std::vector<TradeLoop>& found) {
    int last = path.back();
    if ((int)path.size() >= 3 && between[last * nodeCount + path[0]] >= 0) {
        TradeLoop loop;
        for (int i = 0; i < (int)path.size(); i++) {
            int next = path[(i + 1) % path.size()];
            loop.trades.push_back(between[path[i] * nodeCount + next]);
        }
        found.push_back(loop);
    }
    if ((int)path.size() == longest) {
        return;
    }
    for (int next = path[0] + 1; next < nodeCount; next++) {
        if (!used[next] && between[last * nodeCount + next] >= 0) {
            used[next] = 1;
            path.push_back(next);
            walk(nodeCount, between, path, used, longest, found);
            path.pop_back();
            used[next] = 0;
        }
    }
}

// All loops of 3 to longest trades.
inline std::vector<TradeLoop> listLoops(int nodeCount, const std::vector<int>& source, const std::vector<int>& target,
                                   int longest) {
    std::vector<int> between(nodeCount * nodeCount, -1);
    for (int i = 0; i < (int)source.size(); i++) {
        between[source[i] * nodeCount + target[i]] = i;
    }
    std::vector<TradeLoop> found;
    std::vector<int> used(nodeCount, 0);
    for (int first = 0; first < nodeCount; first++) {
        std::vector<int> path = {first};
        walk(nodeCount, between, path, used, longest, found);
    }
    return found;
}

// next[trade * seconds + t] is the first second from t on in which that trade has a price, or seconds if none.
inline std::vector<int> nextPrices(int tradeCount, int seconds, const double* gain) {
    std::vector<int> next((size_t)tradeCount * seconds);
    for (int trade = 0; trade < tradeCount; trade++) {
        size_t row = (size_t)trade * seconds;
        for (int t = seconds - 1, found = seconds; t >= 0; t--) {
            if (!std::isnan(gain[row + t])) {
                found = t;
            }
            next[row + t] = found;
        }
    }
    return next;
}

// gain[trade * seconds + t] is log(rate) of the last trade in second t, or NAN if there was none.
// Returns the seconds in which at least one whole loop was traded. highest is the best loop's gain.
inline long long lookThroughDay(int tradeCount, int seconds, const double* gain, const std::vector<TradeLoop>& loops,
                                int longest, int levels, const double* fees, LevelResult* results, double* highest) {
    std::vector<int> next = nextPrices(tradeCount, seconds, gain);
    // A longer loop pays more fees, so keep the best loop of each length and compare them at each fee.
    std::vector<double> best((size_t)(longest + 1) * seconds, -INFINITY);
    std::vector<int> which((size_t)(longest + 1) * seconds, -1);
    auto total = [&](const TradeLoop& loop, int t) {
        double sum = 0;
        for (int trade : loop.trades) {
            sum += gain[(size_t)trade * seconds + t];
        }
        return sum;
    };
    for (int i = 0; i < (int)loops.size(); i++) {
        size_t row = loops[i].trades.size() * (size_t)seconds;
        for (int t = 0; t < seconds; t++) {
            double sum = total(loops[i], t);   // NAN if a trade is missing, and then never larger
            if (sum > best[row + t]) {
                best[row + t] = sum;
                which[row + t] = i;
            }
        }
    }
    long long checked = 0;
    for (int t = 0; t < seconds; t++) {
        bool any = false;
        for (int length = 3; length <= longest; length++) {
            size_t place = (size_t)length * seconds + t;
            if (which[place] != -1) {
                any = true;
                *highest = std::max(*highest, best[place] / length);   // per trade
            }
        }
        if (!any) {
            continue;
        }
        checked++;
        for (int level = 0; level < levels; level++) {
            double fee = std::log(1 - fees[level]);
            double now = -INFINITY;
            int chosen = -1;
            for (int length = 3; length <= longest; length++) {
                size_t place = (size_t)length * seconds + t;
                if (which[place] != -1 && best[place] + length * fee > now) {
                    now = best[place] + length * fee;
                    chosen = which[place];
                }
            }
            if (now <= 1e-12) {
                continue;
            }
            results[level].open++;
            // One second later, every trade takes the first real price there is, however long that takes. Leaving out
            // the tries where a pair was quiet would keep only the busy seconds.
            double later = loops[chosen].trades.size() * fee;
            bool priced = t + 1 < seconds, late = false, slow = false;
            for (int i = 0; priced && i < (int)loops[chosen].trades.size(); i++) {
                size_t row = (size_t)loops[chosen].trades[i] * seconds;
                int when = next[row + t + 1];
                priced = when < seconds;
                if (priced) {
                    late = late || when > t + 1;
                    slow = slow || when > t + 11;
                    later += gain[row + when];
                }
            }
            if (priced) {
                double percent = 100 * std::expm1(later);
                results[level].tried++;
                results[level].won += later > 1e-12;
                results[level].sum += percent;
                if (late) {
                    results[level].late++;
                    results[level].lateSum += percent;
                }
                if (slow) {
                    results[level].slow++;
                    results[level].slowSum += percent;
                }
            }
        }
    }
    return checked;
}
