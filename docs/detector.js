// The same detector as arbitrage/graph.py and arbitrage/detector.py, for the browser.

function buildEdges(quotes, fee) {
  const edges = [];
  for (const q of quotes) {
    edges.push({ source: q.base, target: q.quote, rate: q.bid * (1 - fee),
                 capacity: q.bid_size ?? null });
    edges.push({ source: q.quote, target: q.base, rate: (1 / q.ask) * (1 - fee),
                 capacity: q.ask_size == null ? null : q.ask_size * q.ask });
  }
  for (const edge of edges) edge.weight = -Math.log(edge.rate);
  return edges;
}

function findNegativeCycle(edges) {
  const distance = {}, edgeInto = {};
  for (const e of edges) { distance[e.source] = 0; distance[e.target] = 0; }
  const nodeCount = Object.keys(distance).length;

  let lastChanged = null;
  for (let pass = 0; pass < nodeCount; pass++) {
    lastChanged = null;
    for (const e of edges) {
      const candidate = distance[e.source] + e.weight;
      if (candidate < distance[e.target] - 1e-12) {
        distance[e.target] = candidate;
        edgeInto[e.target] = e;
        lastChanged = e.target;
      }
    }
    if (lastChanged === null) return null;
  }
  if (lastChanged === null) return null;

  let node = lastChanged;
  for (let step = 0; step < nodeCount; step++) node = edgeInto[node].source;

  const cycle = [];
  let current = node;
  do {
    cycle.push(edgeInto[current]);
    current = edgeInto[current].source;
  } while (current !== node);
  return cycle.reverse();
}

function describeLoop(cycle) {
  let amount = 1, maxStart = Infinity, limitedBy = null, sizesKnown = true;
  for (const e of cycle) {
    if (e.capacity === null) sizesKnown = false;
    else if (e.capacity / amount < maxStart) {
      maxStart = e.capacity / amount;
      limitedBy = e;
    }
    amount *= e.rate;
  }
  return { cycle, gain: amount - 1, limitedBy: sizesKnown ? limitedBy : null,
           maxStart: sizesKnown ? maxStart : null };
}

if (typeof module !== "undefined") module.exports = { buildEdges, findNegativeCycle, describeLoop };
