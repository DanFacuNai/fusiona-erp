import unittest
from datetime import datetime, timezone

from app.views.products import ProductsView


class ProductsViewOrderingTests(unittest.TestCase):
    def test_summary_counts_active_and_inactive(self):
        rows = [
            {"id": 10, "activo": 1},
            {"id": 9, "activo": 1},
            {"id": 8, "activo": 0},
            {"id": 7, "activo": 0},
        ]

        summary = ProductsView.build_product_summary(rows)
        self.assertEqual(summary, "Activos: 2 | Inactivos: 2")

    def test_newest_items_first_by_id(self):
        rows = [
            {"id": 10, "activo": 1},
            {"id": 7, "activo": 0},
            {"id": 12, "activo": 1},
        ]

        ordered = ProductsView.sort_products_by_id_desc(rows)
        self.assertEqual([r["id"] for r in ordered], [12, 10, 7])

    def test_stock_quantity_avoids_ambiguous_trailing_zeros(self):
        self.assertEqual(ProductsView.format_stock_quantity(10), "10")
        self.assertEqual(ProductsView.format_stock_quantity(10.5), "10.5")
        self.assertEqual(ProductsView.format_stock_quantity(10.125), "10.125")

    def test_price_update_timestamp_is_local_and_day_first(self):
        stored_utc = "2026-11-15 20:22:48"
        expected = (
            datetime.fromisoformat(stored_utc)
            .replace(tzinfo=timezone.utc)
            .astimezone()
            .strftime("%d-%m-%Y %H:%M:%S")
        )

        self.assertEqual(
            ProductsView.format_price_updated_at(stored_utc),
            expected,
        )
        self.assertRegex(expected, r"^\d{2}-\d{2}-\d{4} \d{2}:\d{2}:\d{2}$")

    def test_price_update_timestamp_handles_empty_and_invalid_values(self):
        self.assertEqual(ProductsView.format_price_updated_at(None), "-")
        self.assertEqual(
            ProductsView.format_price_updated_at("fecha desconocida"),
            "fecha desconocida",
        )


if __name__ == "__main__":
    unittest.main()
