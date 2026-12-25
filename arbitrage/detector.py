"""Finds profitable loops.

1. Bellman-Ford answers "is there any profitable loop?" quickly.
2. Only if the answer is yes, a full search finds the most profitable one.
"""

# Ignore improvements this small: they are float rounding, not profit.
EPSILON = 1e-12

# Every extra trade adds a fee and more risk, so longer loops are not searched.
MAX_TRADES = 4


def find_negative_cycle(edges):
    """Return the edges of one negative cycle in trade order, or None.

    Every distance starts at 0. That is the same as adding an extra node with a
    free edge to every currency, so loops are found in disconnected parts too.
    """
    distance = {}
    edge_into = {}   # last edge that improved a node
    for edge in edges:
        for node in (edge.source, edge.target):
            distance[node] = 0.0
            edge_into[node] = None

    # Without a negative cycle, a shortest path has at most V-1 edges, so
    # pass number V would change nothing.
    for _ in range(len(distance)):
        changed = False
        for edge in edges:
            candidate = distance[edge.source] + edge.weight
            if candidate < distance[edge.target] - EPSILON:
                distance[edge.target] = candidate
                edge_into[edge.target] = edge
                changed = True
        if not changed:
            return None
        # Stop as soon as a cycle appears instead of always running V passes.
        cycle = trace_cycle(edge_into)
        if cycle is not None:
            return cycle
    return None


def trace_cycle(edge_into):
    """Follow the edge_into links backwards and return a cycle if there is one.

    Normally the links lead back to a node that was never improved. If they
    lead back to a node seen on the same walk, that walk contains a cycle, and
    a cycle of improvements is always a negative cycle.
    """
    seen_on_walk = {}
    for start in edge_into:
        node = start
        while node not in seen_on_walk and edge_into[node] is not None:
            seen_on_walk[node] = start
            node = edge_into[node].source
        if seen_on_walk.get(node) != start:
            continue   # reached the end, or a node checked on an earlier walk

        cycle = []
        current = node
        while True:
            edge = edge_into[current]
            cycle.append(edge)
            current = edge.source
            if current == node:
                break
        cycle.reverse()
        return cycle
    return None


def all_profitable_loops(edges, max_trades=MAX_TRADES, lowest=1 + EPSILON):
    """Try every loop of up to max_trades trades and keep the profitable ones.

    lowest is what 1 must at least turn into. With 0, losing loops are kept too.
    """
    # With several edges for the same trade, only the best rate matters.
    best_edge = {}
    order = {}
    for edge in edges:
        order.setdefault(edge.source, len(order))
        order.setdefault(edge.target, len(order))
        trade = (edge.source, edge.target)
        if trade not in best_edge or edge.rate > best_edge[trade].rate:
            best_edge[trade] = edge
    leaving = {node: [] for node in order}
    for edge in best_edge.values():
        leaving[edge.source].append(edge)

    loops = []

    def extend(start, node, amount, path):
        for edge in leaving[node]:
            new_amount = amount * edge.rate
            if edge.target == start:
                if new_amount > lowest:
                    loops.append(path + [edge])
            # Only visit nodes listed after start, so each loop is found once
            # and not again from each of its other currencies.
            elif len(path) + 1 < max_trades and order[edge.target] > order[start]:
                if all(used.target != edge.target for used in path):
                    extend(start, edge.target, new_amount, path + [edge])

    for node in order:
        extend(node, node, 1.0, [])
    return loops


def describe_loop(cycle):
    """Multiply the real rates (not the logs) and report the result.

    amount is what 1 starting unit has become before each trade. A trade that
    accepts at most C therefore allows a start of at most C / amount, and the
    smallest of those limits decides how much the whole loop can carry.
    """
    amount = 1.0
    steps = []
    max_start = None
    limited_by = None
    sizes_known = True
    for edge in cycle:
        if edge.capacity is None:
            sizes_known = False
        else:
            limit = edge.capacity / amount
            if max_start is None or limit < max_start:
                max_start = limit
                limited_by = f"{edge.source} -> {edge.target}"
        amount *= edge.rate
        steps.append({"from": edge.source, "to": edge.target, "rate": edge.rate})
    path = [cycle[0].source] + [edge.target for edge in cycle]
    loop = {"path": path, "profit_percent": (amount - 1) * 100, "currency": path[0],
            "max_start": None, "max_profit": None, "limited_by": None, "steps": steps}
    # One unknown size makes the real limit unknown, so report nothing.
    if sizes_known:
        loop["max_start"] = max_start
        loop["max_profit"] = max_start * (amount - 1)
        loop["limited_by"] = limited_by
    return loop


def find_arbitrage(edges, max_loops=5):
    """Return the max_loops most profitable loops, best first."""
    cycle = find_negative_cycle(edges)
    if cycle is None:
        return []
    cycles = all_profitable_loops(edges)
    if not cycles:
        cycles = [cycle]   # the only profitable loops are longer than MAX_TRADES
    loops = [describe_loop(cycle) for cycle in cycles]
    loops.sort(key=lambda loop: loop["profit_percent"], reverse=True)
    return loops[:max_loops]


def break_even_fee(edges_without_fee):
    """Highest fee per trade (a fraction) at which some loop still breaks even.

    A loop of n trades that multiplies money by g survives while
    g * (1 - fee)^n >= 1. Returns 0 when there is no loop even without fees.
    """
    if find_negative_cycle(edges_without_fee) is None:
        return 0.0
    best = 0.0
    for cycle in all_profitable_loops(edges_without_fee):
        gain = 1 + describe_loop(cycle)["profit_percent"] / 100
        best = max(best, 1 - gain ** (-1 / len(cycle)))
    return best


def reprice(path, edges):
    """Profit percent of a known path at new prices, or None if a pair is gone."""
    best_rate = {}
    for edge in edges:
        trade = (edge.source, edge.target)
        best_rate[trade] = max(edge.rate, best_rate.get(trade, 0))
    amount = 1.0
    for i in range(len(path) - 1):
        if (path[i], path[i + 1]) not in best_rate:
            return None
        amount *= best_rate[(path[i], path[i + 1])]
    return (amount - 1) * 100
