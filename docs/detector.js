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
  const distance = new Map(), edgeInto = new Map();
  for (const e of edges) for (const node of [e.source, e.target]) {
    distance.set(node, 0);
    edgeInto.set(node, null);
  }
  for (let pass = 0; pass < distance.size; pass++) {
    let changed = false;
    for (const e of edges) {
      const candidate = distance.get(e.source) + e.weight;
      if (candidate < distance.get(e.target) - 1e-12) {
        distance.set(e.target, candidate);
        edgeInto.set(e.target, e);
        changed = true;
      }
    }
    if (!changed) return null;
    const cycle = traceCycle(edgeInto);
    if (cycle) return cycle;
  }
  return null;
}

function traceCycle(edgeInto) {
  const seenOnWalk = new Map();
  for (const start of edgeInto.keys()) {
    let node = start;
    while (!seenOnWalk.has(node) && edgeInto.get(node)) {
      seenOnWalk.set(node, start);
      node = edgeInto.get(node).source;
    }
    if (seenOnWalk.get(node) !== start) continue;
    const cycle = [];
    let current = node;
    do {
      cycle.push(edgeInto.get(current));
      current = edgeInto.get(current).source;
    } while (current !== node);
    return cycle.reverse();
  }
  return null;
}

// Every profitable loop of up to 4 trades.
function allProfitableLoops(edges, maxTrades = 4) {
  const bestEdge = new Map(), order = new Map(), leaving = new Map(), loops = [];
  for (const e of edges) {
    for (const node of [e.source, e.target])
      if (!order.has(node)) { order.set(node, order.size); leaving.set(node, []); }
    const trade = e.source + ">" + e.target;
    if (!bestEdge.has(trade) || e.rate > bestEdge.get(trade).rate) bestEdge.set(trade, e);
  }
  for (const e of bestEdge.values()) leaving.get(e.source).push(e);

  function extend(start, node, amount, path) {
    for (const e of leaving.get(node)) {
      if (e.target === start) {
        if (amount * e.rate > 1 + 1e-12) loops.push([...path, e]);
      } else if (path.length + 1 < maxTrades && order.get(e.target) > order.get(start)
                 && path.every(used => used.target !== e.target)) {
        extend(start, e.target, amount * e.rate, [...path, e]);
      }
    }
  }
  for (const node of order.keys()) extend(node, node, 1, []);
  return loops;
}

function findBestLoop(edges) {
  const cycle = findNegativeCycle(edges);
  if (!cycle) return null;
  const loops = allProfitableLoops(edges).map(describeLoop);
  if (!loops.length) return describeLoop(cycle);
  return loops.reduce((best, loop) => loop.gain > best.gain ? loop : best);
}

// Highest fee per trade at which some loop still breaks even.
function breakEvenFee(edgesWithoutFee) {
  if (!findNegativeCycle(edgesWithoutFee)) return 0;
  return Math.max(0, ...allProfitableLoops(edgesWithoutFee)
    .map(cycle => 1 - (1 + describeLoop(cycle).gain) ** (-1 / cycle.length)));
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

if (typeof module !== "undefined")
  module.exports = { buildEdges, findNegativeCycle, findBestLoop, breakEvenFee };
