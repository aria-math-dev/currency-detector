// Replays one day of real trades for a trader who names a price and waits, instead of taking one.
//
// One trade of the loop waits. If it fills, the other two are done in a hurry, at the prices the next
// people in a hurry really got. Nothing here looks into the future: every decision uses the seconds
// before, and taking an order back needs one more second, in which it can still fill.
#pragma once

#include <cmath>
#include <vector>

#include "history.h"

struct WaitingResult {
    long long placed = 0;    // orders sent
    long long filled = 0;    // of those, how many somebody traded with
    long long judged = 0;    // of those, how many loops could be finished with known prices
    long long won = 0;
    double sum = 0;          // all finished loops together, in percent of the money put in
    double dollars = 0;      // the same in dollars, putting in what the other person traded, up to a limit
};

struct WaitingRules {
    int patience = 10;       // seconds an order may wait
    int memory = 5;          // a price this many seconds old still counts as known
    int finish = 10;         // seconds to find the price of each of the other two trades
    double budget = 1000;    // dollars
};

// How one trader waits.
struct Waiter {
    double waitingFee, hurryFee;
    // LAST: at the best price on its side, and it fills only when somebody trades past it, so everybody
    // waiting at that price was served. FIRST: the same, but it fills as soon as anybody trades there.
    // OWN: at the price that leaves this margin (a log) after all fees, wherever the best price is.
    enum { LAST, FIRST, OWN } place;
    double margin;
};

struct WaitingMarket {
    int seconds, nodeCount;
    const double* gain;      // gain[trade * seconds + t]: log(rate) for somebody in a hurry, the last in second t, or NAN
    const double* worst;     // the same, but the worst one in that second. Trade i ^ 1 is trade i the other way round
    const double* amount;    // how many dollars that worst one was about
    const double* step;      // prices of a trade only move in steps of this size
    std::vector<int> source, target, between;
    std::vector<double> known;               // the last price, if it is not too old
    std::vector<int> next;                   // the next second with a price
    WaitingRules rules;

    WaitingMarket(int seconds, int nodeCount, const double* gain, const double* worst, const double* amount,
                  const double* step, std::vector<int> source, std::vector<int> target)
        : seconds(seconds), nodeCount(nodeCount), gain(gain), worst(worst), amount(amount), step(step),
          source(source), target(target), between(nodeCount * nodeCount, -1), known(source.size() * (size_t)seconds, NAN),
          next(source.size() * (size_t)(seconds + 1), seconds) {
        for (int i = 0; i < (int)source.size(); i++) {
            between[source[i] * nodeCount + target[i]] = i;
            size_t row = (size_t)i * seconds, nextRow = (size_t)i * (seconds + 1);
            for (int t = 0, last = -rules.memory - 1; t < seconds; t++) {
                if (!std::isnan(gain[row + t])) last = t;
                if (t - last <= rules.memory) known[row + t] = gain[row + last];
            }
            for (int t = seconds - 1; t >= 0; t--) {
                next[nextRow + t] = std::isnan(gain[row + t]) ? next[nextRow + t + 1] : t;
            }
        }
    }

    // rest[t] is what the other two trades of the loop bring in second t, on the best way home through route[t]
    void waysHome(int trade, std::vector<double>& rest, std::vector<int>& route) const {
        rest.assign(seconds, -INFINITY);
        route.assign(seconds, -1);
        for (int c = 0; c < nodeCount; c++) {
            int second = between[target[trade] * nodeCount + c], third = between[c * nodeCount + source[trade]];
            if (c == source[trade] || c == target[trade] || second < 0 || third < 0) continue;
            for (int t = 0; t < seconds; t++) {
                double sum = known[(size_t)second * seconds + t] + known[(size_t)third * seconds + t];
                if (sum > rest[t]) {
                    rest[t] = sum;
                    route[t] = c;
                }
            }
        }
    }

    // The order filled in second s and brings own. Does the rest, and returns the first second without this order.
    int finish(int trade, int c, int s, double own, double cost, WaitingResult& result) const {
        int second = between[target[trade] * nodeCount + c], third = between[c * nodeCount + source[trade]];
        result.filled++;
        int a = s + 1 < seconds ? next[(size_t)second * (seconds + 1) + s + 1] : seconds;
        int b = a < seconds ? next[(size_t)third * (seconds + 1) + a] : seconds;
        if (a > s + rules.finish || b > a + rules.finish || b >= seconds) {
            return s + rules.finish + 1;     // nobody traded, so there is no honest price
        }
        double total = own + gain[(size_t)second * seconds + a] + gain[(size_t)third * seconds + b] + cost;
        result.judged++;
        result.won += total > 1e-12;
        result.sum += 100 * std::expm1(total);
        result.dollars += std::expm1(total) * std::min(rules.budget, amount[(size_t)(trade ^ 1) * seconds + s]);
        return b + 1;
    }

    // The nearest price that exists and asks for at least this much. Even trades sell, odd trades buy.
    double onStep(int trade, double own) const {
        if (trade % 2 == 0) return std::log(std::ceil(std::exp(own) / step[trade] - 1e-6) * step[trade]);
        double price = std::floor(std::exp(-own) / step[trade] + 1e-6) * step[trade];
        return price > 0 ? -std::log(price) : INFINITY;
    }

    WaitingResult wait(int trade, const std::vector<double>& rest, const std::vector<int>& route,
                       const Waiter& waiter) const {
        const double tiny = 1e-12, cost = std::log(1 - waiter.waitingFee) + 2 * std::log(1 - waiter.hurryFee);
        const double* mine = &known[(size_t)trade * seconds];            // what hurrying would bring instead
        const double* best = gain + (size_t)(trade ^ 1) * seconds;       // minus this: the best price on our side
        const double* far = worst + (size_t)(trade ^ 1) * seconds;       // those who would trade with us
        WaitingResult result;
        if (waiter.place == Waiter::OWN) {
            // what the order asks for, set again every second. INFINITY: no order
            auto asks = [&](int t) {
                double own = waiter.margin - rest[t] - cost;
                return t < 0 || route[t] < 0 || mine[t] >= own ? INFINITY : own;
            };
            for (int s = 1; s < seconds;) {
                double now = asks(s - 1), before = s > 1 ? asks(s - 2) : INFINITY;   // the old one may still be there
                double own = std::min(now, before);
                result.placed += own < INFINITY;
                if (far[s] < -own - tiny) own = onStep(trade, own);
                if (far[s] < -own - tiny) {
                    s = finish(trade, route[now <= before ? s - 1 : s - 2], s, own, cost, result);
                } else {
                    s++;
                }
            }
            return result;
        }
        for (int t = 0; t < seconds;) {
            double own = -best[t];
            if (std::isnan(own) || own + rest[t] + cost <= tiny || mine[t] >= own) {
                t++;
                continue;
            }
            result.placed++;
            int s = t + 1;
            bool filled = false, leaving = false;
            for (; s < seconds; s++) {
                filled = waiter.place == Waiter::FIRST ? far[s] <= -own + tiny : far[s] < -own - tiny;
                if (filled || leaving) break;
                leaving = s >= t + rules.patience || own + rest[s] + cost <= tiny;
            }
            t = filled ? finish(trade, route[t], s, own, cost, result) : s + 1;
        }
        return result;
    }
};
