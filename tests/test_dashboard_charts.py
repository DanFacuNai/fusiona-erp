import unittest

from app.views.dashboard import DashboardView


class TestDashboardCharts(unittest.TestCase):
    def test_stock_chart_uses_distribution_for_large_inventory(self):
        values = [(f"Prod{i}", 100 + i) for i in range(1000)]
        self.assertEqual(DashboardView._stock_chart_mode_for(values), "histogram")

    def test_stock_chart_uses_ranked_bars_for_small_inventory(self):
        values = [(f"Prod{i}", 100 + i) for i in range(8)]
        self.assertEqual(DashboardView._stock_chart_mode_for(values), "barh")


if __name__ == "__main__":
    unittest.main()
