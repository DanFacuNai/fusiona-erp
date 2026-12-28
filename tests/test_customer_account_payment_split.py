import unittest

from app.services.customer_account_service import CustomerAccountService


class CustomerAccountPaymentSplitTests(unittest.TestCase):
    def test_combined_breakdown_must_match_total(self):
        rows = [
            {"medio": "Efectivo", "importe": "100"},
            {"medio": "MercadoPago", "importe": "300"},
        ]

        normalized = CustomerAccountService.parse_combined_payment_breakdown(rows, 400)

        self.assertEqual(normalized, [
            {"medio": "Efectivo", "importe": 100.0},
            {"medio": "MercadoPago", "importe": 300.0},
        ])

    def test_combined_breakdown_rejects_wrong_total(self):
        rows = [
            {"medio": "Efectivo", "importe": "100"},
            {"medio": "MercadoPago", "importe": "200"},
        ]

        with self.assertRaises(ValueError):
            CustomerAccountService.parse_combined_payment_breakdown(rows, 400)


if __name__ == "__main__":
    unittest.main()
