"""A picture of the saved evidence: how many gaps still paid after each delay.

    python -m arbitrage.chart evidence docs/delay.svg
"""

import os
import sys

from arbitrage.evidence import FEE, WAYS, by_sample, money, once, read, total
from arbitrage.paper import DELAYS

COLOURS = {"by_one": "#257de0", "at_once": "#f47230"}
LEFT, TOP, HIGH, GROUP, BAR = 64, 104, 240, 160, 52


def shares(gaps):
    """For each way of ordering, the percent of gaps that made money at each delay."""
    result = {}
    for way in WAYS:
        result[way] = []
        for delay in DELAYS:
            paid = [float(gap[f"{way}_{delay * 1000:g}"]) > 0 for gap in gaps if gap[f"{way}_{delay * 1000:g}"]]
            result[way].append(100 * sum(paid) / len(paid) if paid else 0)
    return result


def text(x, y, words, size=13, colour="#666666", anchor="middle"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{colour}" text-anchor="{anchor}">{words}</text>'


def svg(gaps):
    width, height, base = LEFT + GROUP * len(DELAYS) + 16, TOP + HIGH + 96, TOP + HIGH
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}" font-family="system-ui, sans-serif">',
             f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
             text(16, 30, "Share of gaps that still made money after a delay", 18, "#191919", "start"),
             text(16, 52, f"{len(gaps):,} gaps from live Binance prices, {FEE * 100:g}% fee, pretend trades",
                  anchor="start")]
    for place, (way, name) in enumerate(WAYS.items()):
        x = 16 + place * 220
        parts.append(f'<rect x="{x}" y="66" width="12" height="12" rx="2" fill="{COLOURS[way]}"/>')
        parts.append(text(x + 18, 77, name[0].upper() + name[1:], colour="#191919", anchor="start"))
    for percent in (0, 25, 50, 75, 100):
        y = base - HIGH * percent / 100
        parts.append(f'<path d="M{LEFT} {y:g}H{width - 16}" stroke="#e6e6e6"/>')
        parts.append(text(LEFT - 10, y + 4, f"{percent}%", anchor="end"))
    values = shares(gaps)
    for group, delay in enumerate(DELAYS):
        start = LEFT + GROUP * group + (GROUP - 2 * BAR - 2) / 2
        for place, way in enumerate(WAYS):
            value, x = values[way][group], start + place * (BAR + 2)
            tall = HIGH * value / 100
            round_ = min(4, tall)
            parts.append(f'<path d="M{x:g} {base}v{round_ - tall:g}q0 {-round_:g} {round_:g} {-round_:g}'
                         f'h{BAR - 2 * round_:g}q{round_:g} 0 {round_:g} {round_:g}V{base}z" fill="{COLOURS[way]}"/>')
            parts.append(text(x + BAR / 2, f"{base - tall - 7:g}", f"{value:.0f}%", colour="#191919"))
        parts.append(text(LEFT + GROUP * group + GROUP / 2, base + 22, f"{delay * 1000:g} ms", colour="#191919"))
        dollars = " / ".join(money(total(gaps, f"{way}_{delay * 1000:g}")[0]) for way in WAYS)
        parts.append(text(LEFT + GROUP * group + GROUP / 2, base + 66, dollars, colour="#191919"))
    parts.append(text(LEFT + GROUP * len(DELAYS) / 2, base + 44, "Delay before each order reaches the exchange"))
    parts.append(text(LEFT + GROUP * len(DELAYS) / 2, base + 86,
                      "Total dollars from trading every gap: one after the other / all at once"))
    return "\n".join(parts + ["</svg>"]) + "\n"


def main(folder, target):
    runs, gaps = read(os.path.join(folder, "runs.csv")), read(os.path.join(folder, "gaps.csv"))
    kept = [gap for sample in by_sample(runs, gaps) for gap in once(sample)]
    with open(target, "w", encoding="utf-8", newline="\n") as file:
        file.write(svg(kept))
    for way, values in shares(kept).items():
        print(way, [round(value, 1) for value in values])
    print(len(kept), "gaps")


if __name__ == "__main__":
    main(*sys.argv[1:])
