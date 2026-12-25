// Finds the best loops of any length, without listing all loops.
//
// Three facts keep it fast and exact:
//
// 1. Weights can be measured against the middle price of each currency. That
//    changes no loop's total, and leaves about half a spread plus the fee as
//    the weight of a trade.
// 2. Going around a loop, there is always a place to start from which the
//    running total never gets above its fair share of the final total. So a
//    path whose running total is above that share, for the worst loop still
//    worth keeping, can be dropped.
// 3. The cheapest way back to the start in so many trades is easy to work out if
//    currencies may repeat. A real way back costs at least that much. So a path
//    that cannot get home cheaply enough can be dropped too. This is only worth
//    the work once enough paying loops are known; before that, fact 2 does it all.
#pragma once

#include <algorithm>
#include <cmath>
#include <limits>
#include <vector>

struct FoundLoop {
    double weight;             // sum of -log(rate). Below zero means the loop pays
    std::vector<int> trades;   // starts at the lowest numbered trade
};

class LoopSearch {
public:
    LoopSearch(int nodeCount, const std::vector<int>& source, const std::vector<int>& target,
               const std::vector<double>& weight)
        : nodeCount_(nodeCount), source_(source), target_(target),
          level_(middleLevels(source, target, weight)), leaving_(nodeCount),
          straight_(nodeCount * nodeCount, Step{0.0, 0, -1}), visited_(nodeCount, false) {
        for (size_t i = 0; i < source.size(); i++) {
            double cost = weight[i] + level_[source[i]] - level_[target[i]];
            leaving_[source[i]].push_back({cost, target[i], (int)i});
            straight_[source[i] * nodeCount + target[i]] = leaving_[source[i]].back();
        }
        for (std::vector<Step>& steps : leaving_) {
            std::sort(steps.begin(), steps.end(), [](const Step& a, const Step& b) { return a.cost < b.cost; });
        }
    }

    // One new weight, without building everything again. The levels stay as they
    // were: any levels give the right answer, recent ones just give it sooner.
    void update(int trade, double weight) {
        int from = source_[trade];
        std::vector<Step>& steps = leaving_[from];
        size_t place = 0;
        while (steps[place].trade != trade) {
            place++;
        }
        double cost = weight + level_[from] - level_[target_[trade]];
        // A trade that got worse and is in none of the best loops changes nothing.
        if (cost < steps[place].cost || (cost > steps[place].cost && inBest(trade))) {
            known_ = false;
        }
        steps[place].cost = cost;
        straight_[from * nodeCount_ + target_[trade]] = steps[place];
        for (; place > 0 && steps[place].cost < steps[place - 1].cost; place--) {
            std::swap(steps[place], steps[place - 1]);
        }
        for (; place + 1 < steps.size() && steps[place + 1].cost < steps[place].cost; place++) {
            std::swap(steps[place], steps[place + 1]);
        }
    }

    // The best `want` loops of at least `shortest` trades whose weight is below
    // `limit`, best first. Tries loops of 2 trades, then up to 3, up to 4 and so
    // on, and gives up after `most` steps. finished() says how far it got.
    const std::vector<FoundLoop>& run(int want, int shortest, double limit, long long most) {
        if (known_ && want == want_ && shortest == shortest_ && limit == limit_ && most == most_) {
            return found_;   // no price since the last search could change the answer
        }
        known_ = true;
        found_.clear();
        want_ = want;
        shortest_ = shortest;
        limit_ = limit;
        stepsLeft_ = most_ = most;
        finished_ = 0;
        home_.resize(nodeCount_);
        for (std::vector<std::vector<double>>& ways : home_) {
            ways.clear();
        }
        for (longest_ = std::min(2, nodeCount_); longest_ <= nodeCount_; longest_++) {
            cutOff_ = false;
            for (start_ = 0; start_ < nodeCount_ && stepsLeft_ > 0; start_++) {
                if (leaving_[start_].empty() || leaving_[start_][0].cost >= fairShare(1)) {
                    continue;
                }
                knowsHome_ = worst() < 0;
                if (knowsHome_) {
                    learnWaysHome();
                }
                extend(start_, 0.0);
            }
            if (stepsLeft_ <= 0) {
                break;
            }
            finished_ = longest_;
            if (!cutOff_ && worst() > 0) {
                finished_ = nodeCount_;   // no path was still worth following, so longer loops add nothing
                break;
            }
        }
        return found_;
    }

    // Every loop of up to this many trades was considered.
    int finished() const { return finished_; }

private:
    struct Step {
        double cost;
        int target;
        int trade;
    };

    // Walk through the market once and give each currency a level, so that the
    // two directions of a pair cost the same.
    std::vector<double> middleLevels(const std::vector<int>& source, const std::vector<int>& target,
                                     const std::vector<double>& weight) const {
        const double none = std::numeric_limits<double>::infinity();
        std::vector<std::vector<double>> direct(nodeCount_, std::vector<double>(nodeCount_, none));
        for (size_t i = 0; i < source.size(); i++) {
            direct[source[i]][target[i]] = weight[i];
        }
        std::vector<double> level(nodeCount_, none);
        for (int first = 0; first < nodeCount_; first++) {
            if (level[first] != none) {
                continue;
            }
            level[first] = 0;
            std::vector<int> queue = {first};
            for (size_t i = 0; i < queue.size(); i++) {
                int a = queue[i];
                for (int b = 0; b < nodeCount_; b++) {
                    double there = direct[a][b], back = direct[b][a];
                    if (level[b] != none || (there == none && back == none)) {
                        continue;
                    }
                    double step = there == none ? -back : back == none ? there : (there - back) / 2;
                    level[b] = level[a] + step;
                    queue.push_back(b);
                }
            }
        }
        return level;
    }

    bool inBest(int trade) const {
        for (const FoundLoop& loop : found_) {
            if (std::find(loop.trades.begin(), loop.trades.end(), trade) != loop.trades.end()) {
                return true;
            }
        }
        return false;
    }

    // A loop must be below this to be worth keeping.
    double worst() const {
        if ((int)found_.size() < want_) {
            return limit_;
        }
        return std::min(limit_, found_.back().weight);
    }

    // What a path may cost after `length` trades if its loop is to end below worst().
    double fairShare(int length) const {
        double most = worst();
        return most > 0 ? most * length / (length + 1) : most * length / longest_;
    }

    // home_[start][k][node]: the lowest cost from node to start in at most k trades,
    // where currencies may repeat. One more k is added each time longest_ grows.
    void learnWaysHome() {
        const double none = std::numeric_limits<double>::infinity();
        std::vector<std::vector<double>>& ways = home_[start_];
        if (ways.empty()) {
            ways.push_back(std::vector<double>(nodeCount_, none));
            ways[0][start_] = 0;
        }
        while ((int)ways.size() < longest_) {
            const std::vector<double>& shorter = ways.back();
            std::vector<double> next = shorter;
            for (int node = 0; node < nodeCount_; node++) {
                for (const Step& step : leaving_[node]) {
                    next[node] = std::min(next[node], step.cost + shorter[step.target]);
                }
            }
            stepsLeft_ -= nodeCount_;
            ways.push_back(next);
        }
    }

    void extend(int node, double total) {
        int length = (int)path_.size() + 1;   // with the next trade
        const Step& home = straight_[node * nodeCount_ + start_];
        if (home.trade != -1 && length >= shortest_ && total + home.cost < worst()) {
            path_.push_back(home.trade);
            keep(total + home.cost);
            path_.pop_back();
        }
        if (length == longest_) {
            cutOff_ = true;
            return;
        }
        const double* wayHome = knowsHome_ ? home_[start_][longest_ - length].data() : nullptr;
        for (const Step& step : leaving_[node]) {
            if (--stepsLeft_ <= 0) {
                return;
            }
            double sum = total + step.cost;
            if (sum >= fairShare(length)) {
                return;   // the steps are sorted, so the others cost even more
            }
            if (wayHome != nullptr && sum + wayHome[step.target] >= worst()) {
                continue;   // no way back is cheap enough
            }
            if (!visited_[step.target] && step.target != start_) {
                visited_[step.target] = true;
                path_.push_back(step.trade);
                extend(step.target, sum);
                path_.pop_back();
                visited_[step.target] = false;
            }
        }
    }

    void keep(double weight) {
        FoundLoop loop{weight, path_};
        std::rotate(loop.trades.begin(), std::min_element(loop.trades.begin(), loop.trades.end()),
                    loop.trades.end());
        for (const FoundLoop& other : found_) {
            if (other.trades == loop.trades) {
                return;   // found before, from another starting point
            }
        }
        auto place = std::upper_bound(found_.begin(), found_.end(), loop,
                                      [](const FoundLoop& a, const FoundLoop& b) { return a.weight < b.weight; });
        found_.insert(place, loop);
        if ((int)found_.size() > want_) {
            found_.pop_back();
        }
    }

    int nodeCount_;
    std::vector<int> source_, target_;
    std::vector<double> level_;
    std::vector<std::vector<Step>> leaving_;   // cheapest first
    std::vector<Step> straight_;               // [from * nodeCount_ + to], trade -1 if there is none
    std::vector<std::vector<std::vector<double>>> home_;
    bool knowsHome_ = false;
    std::vector<bool> visited_;
    std::vector<int> path_;
    std::vector<FoundLoop> found_;
    int want_ = 0, shortest_ = 0, longest_ = 0, start_ = 0, finished_ = 0;
    bool cutOff_ = false;   // did longest_ stop a path that could have gone on?
    double limit_ = 0;
    long long stepsLeft_ = 0, most_ = 0;
    bool known_ = false;   // is found_ still the answer?
};

// The lowest average weight per trade of any loop, by Karp's method. With a fee
// f per trade a loop breaks even when its average weight equals log(1 - f), so
// this gives the highest fee that any loop, however long, could survive.
inline double lowestAverageWeight(int nodeCount, const std::vector<int>& source, const std::vector<int>& target,
                                  const std::vector<double>& weight) {
    const double none = std::numeric_limits<double>::infinity();
    // cheapest[k][v]: lowest weight of exactly k trades that end at v.
    std::vector<std::vector<double>> cheapest(nodeCount + 1, std::vector<double>(nodeCount, none));
    cheapest[0].assign(nodeCount, 0.0);
    for (int k = 1; k <= nodeCount; k++) {
        for (size_t i = 0; i < source.size(); i++) {
            double sum = cheapest[k - 1][source[i]] + weight[i];
            cheapest[k][target[i]] = std::min(cheapest[k][target[i]], sum);
        }
    }
    double lowest = none;
    for (int node = 0; node < nodeCount; node++) {
        if (cheapest[nodeCount][node] == none) {
            continue;
        }
        double highest = -none;
        for (int k = 0; k < nodeCount; k++) {
            if (cheapest[k][node] != none) {
                highest = std::max(highest, (cheapest[nodeCount][node] - cheapest[k][node]) / (nodeCount - k));
            }
        }
        lowest = std::min(lowest, highest);
    }
    return lowest;
}
