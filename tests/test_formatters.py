import unittest

from app.utils.formatters import format_money


class MoneyFormatterTests(unittest.TestCase):
    def test_formats_large_amount_with_spanish_separators(self):
        self.assertEqual(format_money(100000000), "$ 100.000.000,00")

    def test_formats_cents_and_negative_amounts(self):
        self.assertEqual(format_money(1234.5), "$ 1.234,50")
        self.assertEqual(format_money(-1234.5), "$ -1.234,50")


if __name__ == "__main__":
    unittest.main()