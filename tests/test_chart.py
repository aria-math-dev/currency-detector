import unittest
import xml.dom.minidom

from arbitrage.chart import shares, svg

GAP = {f"{way}_{delay}": value for way in ("by_one", "at_once")
       for delay, value in (("0", "0.02"), ("10", "-0.05"), ("50", "-0.06"), ("200", ""))}
GAP.update(path="A>B>C>A", promised="0.02")


class ChartTest(unittest.TestCase):
    def test_share_counts_only_known_results(self):
        paid = dict(GAP, by_one_10="0.01")
        self.assertEqual(shares([GAP, paid])["by_one"], [100, 50, 0, 0])

    def test_picture_is_valid_and_shows_the_totals(self):
        picture = svg([GAP])
        xml.dom.minidom.parseString(picture)
        self.assertIn("\u22120.05 / \u22120.05", picture)
