"""Finds the best loops of any length. cpp/search.h is the same method in C++.

Trying every loop is hopeless: 17 currencies already allow trillions. Three facts
make it quick, and it still never misses one:

1. Compare each rate with the middle price. That changes no loop's total, and
   leaves about half a spread plus the fee as the cost of a trade.
2. Going around a loop, there is always a place to start from which the running
   total never gets above its fair share of the final total. So a path that is
   already above that share can be dropped.
3. The cheapest way back to the start in so many trades is easy to work out if
   currencies may repeat. A real way back costs at least that much. So a path
   that cannot get home cheaply enough can be dropped too. This is only worth
   the work once enough paying loops are known.
"""

import math

INFINITE = math.inf


def best_edges(edges):
    """With several edges for the same trade, only the best rate matters."""
    best = {}
    for edge in edges:
        trade = (edge.source, edge.target)
        if trade not in best or edge.rate > best[trade].rate:
            best[trade] = edge
    return best


def middle_levels(best):
    """Give each currency a level, so that both directions of a pair cost the same."""
    neighbours = {}
    for source, target in best:
        neighbours.setdefault(source, []).append(target)
        neighbours.setdefault(target, []).append(source)
    level = {}
    for first in neighbours:
        if first in level:
            continue
        level[first] = 0.0
        queue = [first]
        for a in queue:   # the queue grows while we walk through it
            for b in neighbours[a]:
                if b in level:
                    continue
                there, back = best.get((a, b)), best.get((b, a))
                if there and back:
                    step = (there.weight - back.weight) / 2
                else:
                    step = there.weight if there else -back.weight
                level[b] = level[a] + step
                queue.append(b)
    return level


def best_loops(edges, want=8, shortest=2, limit=INFINITE, most_steps=300_000):
    """Return (loops, finished): the best loops, best first, as lists of edges.

    Only loops whose weights add up to less than limit count. Every loop of up
    to `finished` trades was considered; most_steps stops it in a wild market.
    """
    best = best_edges(edges)
    level = middle_levels(best)
    leaving = {name: [] for name in level}
    for (source, target), edge in best.items():
        leaving[source].append((edge.weight + level[source] - level[target], target, edge))
    for steps in leaving.values():
        steps.sort(key=lambda step: step[0])   # cheapest first
    cost_home = {(source, target): cost for source in leaving for cost, target, _ in leaving[source]}

    found = []      # (weight, loop), best first
    known = set()
    left = most_steps
    cut_off = False   # did `longest` stop a path that could have gone on?

    def worst():
        """A loop must be below this to be worth keeping."""
        return min(limit, found[-1][0]) if len(found) == want else limit

    home = {name: [] for name in level}   # home[start][k][node]: lowest cost to start in at most k trades

    def learn_ways_home(start, longest):
        ways = home[start]
        if not ways:
            ways.append({name: INFINITE for name in leaving} | {start: 0.0})
        while len(ways) < longest:
            shorter = ways[-1]
            ways.append({node: min([shorter[node]] + [cost + shorter[target] for cost, target, _ in leaving[node]])
                         for node in leaving})

    def extend(start, node, total, path, visited, longest, ways):
        nonlocal left, cut_off
        length = len(path) + 1   # with the next trade
        if (node, start) in cost_home and length >= shortest and total + cost_home[(node, start)] < worst():
            loop = path + [best[(node, start)]]
            name = frozenset((edge.source, edge.target) for edge in loop)
            if name not in known:   # or it was found before, from another start
                known.add(name)
                found.append((total + cost_home[(node, start)], loop))
                found.sort(key=lambda item: item[0])
                del found[want:]
        if length == longest:
            cut_off = True
            return
        for cost, target, edge in leaving[node]:
            left -= 1
            most = worst()
            share = most * length / (length + 1) if most > 0 else most * length / longest
            if left <= 0 or total + cost >= share:
                return   # the steps are sorted, so the others cost even more
            if ways and total + cost + ways[longest - length][target] >= most:
                continue   # no way back is cheap enough
            if target != start and target not in visited:
                extend(start, target, total + cost, path + [edge], visited | {target}, longest, ways)

    finished = 0
    for longest in range(2, len(leaving) + 1):
        cut_off = False
        for start in leaving:
            if worst() < 0:
                learn_ways_home(start, longest)
                extend(start, start, 0.0, [], frozenset(), longest, home[start])
            else:
                extend(start, start, 0.0, [], frozenset(), longest, None)
        if left <= 0:
            break
        finished = longest
        if not cut_off and worst() > 0:
            finished = len(leaving)   # no path was still worth following, so longer loops add nothing
            break
    return [loop for _, loop in found], finished


def lowest_average_weight(edges):
    """The lowest average weight per trade of any loop, by Karp's method.

    With a fee f per trade, a loop breaks even when its average weight equals
    log(1 - f). So this gives the highest fee that any loop could survive.
    """
    names = {name for edge in edges for name in (edge.source, edge.target)}
    count = len(names)
    # cheapest[k][name]: lowest weight of exactly k trades that end at name.
    cheapest = [dict.fromkeys(names, 0.0)]
    for _ in range(count):
        row = dict.fromkeys(names, INFINITE)
        for edge in edges:
            row[edge.target] = min(row[edge.target], cheapest[-1][edge.source] + edge.weight)
        cheapest.append(row)
    lowest = INFINITE
    for name in names:
        if cheapest[count][name] < INFINITE:
            lowest = min(lowest, max((cheapest[count][name] - cheapest[k][name]) / (count - k)
                                     for k in range(count) if cheapest[k][name] < INFINITE))
    return lowest
