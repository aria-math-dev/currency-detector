"""Bellman-Ford negative cycle detection."""

# Ignore improvements this small: they are float rounding, not profit.
EPSILON = 1e-12


def find_negative_cycle(edges):
    """Return the edges of one negative cycle in trade order, or None.

    Every distance starts at 0. That is the same as adding an extra node with a
    free edge to every currency, so loops are found in disconnected parts too.
    """
    nodes = set()
    for edge in edges:
        nodes.add(edge.source)
        nodes.add(edge.target)

    distance = {node: 0.0 for node in nodes}
    edge_into = {node: None for node in nodes}   # last edge that improved a node

    # Without a negative cycle, a shortest path has at most V-1 edges, so
    # pass number V changes nothing. If it does change something, a cycle exists.
    last_changed = None
    for _ in range(len(nodes)):
        last_changed = None
        for edge in edges:
            candidate = distance[edge.source] + edge.weight
            if candidate < distance[edge.target] - EPSILON:
                distance[edge.target] = candidate
                edge_into[edge.target] = edge
                last_changed = edge.target
        if last_changed is None:
            return None

    if last_changed is None:
        return None

    # last_changed may only be reachable FROM the cycle. Walking back V steps
    # guarantees we are standing on the cycle itself.
    node = last_changed
    for _ in range(len(nodes)):
        node = edge_into[node].source

    # Collect edges backwards until we return to the same node.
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
    """Return up to max_loops loops that share no edge, most profitable first.

    Bellman-Ford returns SOME negative cycle, not the best one. After each find
    we remove its edges and search again.
    """
    remaining = list(edges)
    loops = []
    while len(loops) < max_loops:
        cycle = find_negative_cycle(remaining)
        if cycle is None:
            break
        loops.append(describe_loop(cycle))
        used = set(cycle)
        remaining = [edge for edge in remaining if edge not in used]
    loops.sort(key=lambda loop: loop["profit_percent"], reverse=True)
    return loops
