import unittest

from app.views.sales import SalesView


class SalesCartMergeTests(unittest.TestCase):
    def test_same_product_accumulates_quantity_in_cart(self):
        cart = [{
            "producto_id": 7,
            "descripcion": "Pan",
            "cantidad": 1,
            "unidad": "u",
            "precio_unitario": 50.0,
            "subtotal": 50.0,
            "temporal": 0,
            "codigo_barras": "123",
        }]

        result = SalesView.merge_cart_item(
            cart,
            {
                "id": 7,
                "nombre": "Pan",
                "unidad": "u",
                "precio_venta": 50.0,
                "codigo_barras": "123",
            },
            2
        )

        self.assertTrue(result)
        self.assertEqual(len(cart), 1)
        self.assertEqual(cart[0]["cantidad"], 3)
        self.assertEqual(cart[0]["subtotal"], 150.0)

    def test_different_products_add_as_new_line(self):
        cart = [{
            "producto_id": 7,
            "descripcion": "Pan",
            "cantidad": 1,
            "unidad": "u",
            "precio_unitario": 50.0,
            "subtotal": 50.0,
            "temporal": 0,
            "codigo_barras": "123",
        }]

        result = SalesView.merge_cart_item(
            cart,
            {
                "id": 9,
                "nombre": "Leche",
                "unidad": "u",
                "precio_venta": 30.0,
                "codigo_barras": "456",
            },
            1
        )

        self.assertTrue(result)
        self.assertEqual(len(cart), 2)
        self.assertEqual(cart[1]["cantidad"], 1)


if __name__ == "__main__":
    unittest.main()
