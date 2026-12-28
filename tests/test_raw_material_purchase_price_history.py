import os
import tempfile
import unittest
from pathlib import Path

from app import database
from app.services.raw_material_purchase_service import RawMaterialPurchaseService


class RawMaterialPurchasePriceHistoryTests(unittest.TestCase):
    def setUp(self):
        fd, db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.old_db_path = database.DB_PATH
        database.DB_PATH = Path(db_path)
        database.initialize_database()

        with database.get_connection() as conn:
            conn.execute(
                "INSERT INTO usuarios (usuario, nombre, rol, password_salt, password_hash) VALUES (?, ?, ?, ?, ?)",
                ("admin", "Admin", "admin", "salt", "hash")
            )
            conn.execute(
                "INSERT INTO proveedores (nombre, activo) VALUES (?, ?)",
                ("Proveedor Uno", 1)
            )
            conn.execute(
                "INSERT INTO materias_primas (nombre, unidad, costo_promedio, costo_ultimo, activo) VALUES (?, ?, ?, ?, ?)",
                ("Harina", "kg", 50.0, 50.0, 1)
            )
            material_id = conn.execute(
                "SELECT id FROM materias_primas WHERE nombre = ?",
                ("Harina",)
            ).fetchone()["id"]
            self.material_id = material_id
            conn.execute(
                "INSERT INTO ordenes_compra_mp (numero, proveedor_id, estado, observaciones, usuario_id, total) VALUES (?, ?, ?, ?, ?, ?)",
                (1, 1, "Pendiente", "", 1, 120.0)
            )
            conn.execute(
                "INSERT INTO detalle_orden_compra_mp (orden_id, materia_prima_id, descripcion, cantidad, precio_unitario, subtotal, total) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (1, self.material_id, "Harina", 10, 55.0, 550.0, 550.0)
            )
            conn.execute(
                "INSERT INTO ordenes_compra_mp (numero, proveedor_id, estado, observaciones, usuario_id, total) VALUES (?, ?, ?, ?, ?, ?)",
                (2, 1, "Pendiente", "", 1, 150.0)
            )
            conn.execute(
                "INSERT INTO detalle_orden_compra_mp (orden_id, materia_prima_id, descripcion, cantidad, precio_unitario, subtotal, total) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (2, self.material_id, "Harina", 10, 62.5, 625.0, 625.0)
            )

    def tearDown(self):
        temp_path = database.DB_PATH
        database.DB_PATH = self.old_db_path
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except PermissionError:
                pass

    def test_current_price_uses_latest_registered_history(self):
        self.assertEqual(
            RawMaterialPurchaseService.get_material_current_price(self.material_id),
            62.5
        )


if __name__ == "__main__":
    unittest.main()
