// Low latency loop engine.
//
// Slow part, done once:  list every loop of up to 4 trades.
// Fast part, per price:  a new price can only change loops that use that trade,
//                        so only those are added up again.
//
// The fast part allocates no memory, takes no locks and makes no system calls.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <vector>

const double SMALLEST_GAIN = 1e-12;   // smaller gains are float rounding
const int MAX_TRADES = 4;
const int MAX_LOOPS = 5000000;        // keeps memory under control

struct Loop {
    uint16_t trades[MAX_TRADES];   // unused places hold the empty trade
    int length;
};

struct TickResult {
    double weight;   // sum of -log(rate). Below zero means the loop pays
    int loop;        // position in loops(), or -1 if no loop uses this trade
};

class LoopEngine {
public:
    // Trade i goes from source[i] to target[i]. Each direction may appear once.
    LoopEngine(int nodeCount, const std::vector<int>& source, const std::vector<int>& target)
        : source_(source), target_(target), leaving_(nodeCount) {
        int tradeCount = (int)source.size();
        if (tradeCount >= 65535) {
            throw std::length_error("too many trades");
        }
        empty_ = (uint16_t)tradeCount;
        weight_.assign(tradeCount + 1, 0.0);   // the empty trade weighs nothing
        for (int i = 0; i < tradeCount; i++) {
            leaving_[source[i]].push_back(i);
        }
        std::vector<int> path;
        for (int start = 0; start < nodeCount; start++) {
            findLoops(start, start, path);
        }
        groupByTrade(tradeCount);
    }

    const std::vector<Loop>& loops() const { return loops_; }

    uint16_t emptyTrade() const { return empty_; }

    void setRate(int trade, double rate) { weight_[trade] = -std::log(rate); }

    // The fast part: store one new rate and return the best loop that uses it.
    TickResult onTick(int trade, double rate) {
        weight_[trade] = -std::log(rate);
        const double* weight = weight_.data();
        const uint16_t* a = first_.data();
        const uint16_t* b = second_.data();
        const uint16_t* c = third_.data();
        int begin = begin_[trade];
        int end = begin_[trade + 1];

        double best = 1e300;
        int where = -1;
        for (int i = begin; i < end; i++) {
            double sum = weight[a[i]] + weight[b[i]] + weight[c[i]];
            if (sum < best) {
                best = sum;
                where = i;
            }
        }
        if (where == -1) {
            return {0.0, -1};
        }
        return {best + weight[trade], loopOf_[where]};
    }

    double weightOf(const Loop& loop) const {
        return weight_[loop.trades[0]] + weight_[loop.trades[1]] +
               weight_[loop.trades[2]] + weight_[loop.trades[3]];
    }

private:
    // Loops start at their lowest numbered currency, so each is found once.
    void findLoops(int start, int node, std::vector<int>& path) {
        for (int trade : leaving_[node]) {
            int next = target_[trade];
            if (next == start) {
                Loop loop;
                loop.length = (int)path.size() + 1;
                for (int i = 0; i < MAX_TRADES; i++) {
                    loop.trades[i] = empty_;
                }
                for (int i = 0; i < (int)path.size(); i++) {
                    loop.trades[i] = (uint16_t)path[i];
                }
                loop.trades[path.size()] = (uint16_t)trade;
                if ((int)loops_.size() >= MAX_LOOPS) {
                    throw std::length_error("too many loops");
                }
                loops_.push_back(loop);
            } else if ((int)path.size() + 1 < MAX_TRADES && next > start && !visited(path, next)) {
                path.push_back(trade);
                findLoops(start, next, path);
                path.pop_back();
            }
        }
    }

    bool visited(const std::vector<int>& path, int node) const {
        for (int trade : path) {
            if (target_[trade] == node) {
                return true;
            }
        }
        return false;
    }

    // For each trade, store the OTHER trades of its loops side by side in
    // memory, so the fast part reads straight through without jumping around.
    void groupByTrade(int tradeCount) {
        std::vector<int> count(tradeCount + 1, 0);
        for (const Loop& loop : loops_) {
            for (int i = 0; i < loop.length; i++) {
                count[loop.trades[i]]++;
            }
        }
        begin_.assign(tradeCount + 1, 0);
        for (int trade = 0; trade < tradeCount; trade++) {
            begin_[trade + 1] = begin_[trade] + count[trade];
        }
        int total = begin_[tradeCount];
        first_.resize(total);
        second_.resize(total);
        third_.resize(total);
        loopOf_.resize(total);
        std::vector<int> next(begin_.begin(), begin_.end());
        for (int id = 0; id < (int)loops_.size(); id++) {
            const Loop& loop = loops_[id];
            for (int i = 0; i < loop.length; i++) {
                uint16_t others[MAX_TRADES - 1];
                int filled = 0;
                for (int k = 0; k < MAX_TRADES; k++) {
                    if (k != i) {
                        others[filled] = loop.trades[k];
                        filled++;
                    }
                }
                int place = next[loop.trades[i]]++;
                first_[place] = others[0];
                second_[place] = others[1];
                third_[place] = others[2];
                loopOf_[place] = id;
            }
        }
    }

    std::vector<int> source_, target_;
    std::vector<std::vector<int>> leaving_;
    std::vector<Loop> loops_;
    std::vector<double> weight_;
    std::vector<int> begin_;                        // where each trade's loops start
    std::vector<uint16_t> first_, second_, third_;  // the other trades of each loop
    std::vector<int> loopOf_;
    uint16_t empty_;
};
