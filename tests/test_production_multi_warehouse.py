import os
import tempfile
import unittest
from pathlib import Path

from app import database
from app.repositories.production_repository import (
    ProductionRepository
)
from app.services.warehouse_service import (
    WarehouseService
)


class ProductionMultiWarehouseTests(unittest.TestCase):

    def setUp(self):
        file_descriptor, db_path = tempfile.mkstemp(
            suffix=".db"
        )
        os.close(file_descriptor)
        self.db_path = Path(db_path)
        self.old_db_path = database.DB_PATH
        database.DB_PATH = self.db_path
        database.initialize_database()
        self.user = {
            "id": 1,
            "usuario": "test_owner",
            "rol": "dueno",
        }

        self.main_warehouse = WarehouseService.get_main()
        self.raw_warehouse_id = WarehouseService.create(
            self.user,
            "PROD",
            "Depósito Producción"
        )
        self.finished_warehouse_id = WarehouseService.create(
            self.user,
            "PT",
            "Depósito Producto Terminado"
        )

        with database.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO materias_primas(
                    codigo,
                    nombre,
                    unidad,
                    stock,
                    activo
                )
                VALUES(?,?,?,?,1)
                """,
                ("MP-001", "Harina", "kg", 0)
            )
            self.material_id = conn.execute(
                "SELECT id FROM materias_primas WHERE codigo = ?",
                ("MP-001",)
            ).fetchone()["id"]

            conn.execute(
                """
                INSERT INTO productos_terminados(
                    codigo,
                    nombre,
                    unidad,
                    stock,
                    activo
                )
                VALUES(?,?,?,?,1)
                """,
                ("PT-001", "Pan", "un", 0)
            )
            self.finished_product_id = conn.execute(
                """
                SELECT id FROM productos_terminados
                WHERE codigo = ?
                """,
                ("PT-001",)
            ).fetchone()["id"]

            conn.execute(
                """
                INSERT INTO productos(
                    codigo,
                    nombre,
                    unidad,
                    stock,
                    activo
                )
                VALUES(?,?,?,?,1)
                """,
                ("COM-001", "Pan", "un", 0)
            )
            commercial_product_id = conn.execute(
                "SELECT id FROM productos WHERE codigo = ?",
                ("COM-001",)
            ).fetchone()["id"]

            conn.execute(
                """
                INSERT INTO bom(
                    producto_terminado_id,
                    materia_prima_id,
                    cantidad
                )
                VALUES(?,?,?)
                """,
                (
                    self.finished_product_id,
                    self.material_id,
                    2
                )
            )
        conn.close()

        WarehouseService.link_finished_product(
            self.user,
            self.finished_product_id,
            commercial_product_id
        )

        WarehouseService.increase_stock(
            self.main_warehouse["id"],
            WarehouseService.ENTITY_RAW_MATERIAL,
            self.material_id,
            8,
            user="test"
        )
        WarehouseService.increase_stock(
            self.raw_warehouse_id,
            WarehouseService.ENTITY_RAW_MATERIAL,
            self.material_id,
            5,
            user="test"
        )

    def tearDown(self):
        database.DB_PATH = self.old_db_path
        if self.db_path.exists():
            try:
                self.db_path.unlink()
            except PermissionError:
                pass

    def test_production_consumes_and_receives_in_selected_warehouses(self):
        result = ProductionRepository.execute_production(
            product_id=self.finished_product_id,
            quantity=2,
            user="tester",
            raw_material_warehouse_id=self.raw_warehouse_id,
            finished_product_warehouse_id=(
                self.finished_warehouse_id
            )
        )

        self.assertEqual(
            WarehouseService.get_stock(
                self.raw_warehouse_id,
                WarehouseService.ENTITY_RAW_MATERIAL,
                self.material_id
            ),
            1
        )
        self.assertEqual(
            WarehouseService.get_stock(
                self.main_warehouse["id"],
                WarehouseService.ENTITY_RAW_MATERIAL,
                self.material_id
            ),
            8
        )
        self.assertEqual(
            WarehouseService.get_stock(
                self.finished_warehouse_id,
                WarehouseService.ENTITY_FINISHED_PRODUCT,
                self.finished_product_id
            ),
            2
        )

        with database.get_connection() as conn:
            material = conn.execute(
                "SELECT stock FROM materias_primas WHERE id = ?",
                (self.material_id,)
            ).fetchone()
            finished_product = conn.execute(
                """
                SELECT stock FROM productos_terminados
                WHERE id = ?
                """,
                (self.finished_product_id,)
            ).fetchone()
            commercial_product = conn.execute(
                """
                SELECT stock FROM productos
                WHERE codigo = ?
                """,
                ("COM-001",)
            ).fetchone()
            lot = conn.execute(
                "SELECT * FROM lotes WHERE id = ?",
                (result["lot_id"],)
            ).fetchone()
            trace = conn.execute(
                """
                SELECT cantidad_consumida FROM trazabilidad
                WHERE lote_id = ?
                """,
                (result["lot_id"],)
            ).fetchone()
            movements = conn.execute(
                """
                SELECT tipo, deposito_id
                FROM movimientos_deposito
                WHERE referencia = ?
                ORDER BY id
                """,
                (result["lot_code"],)
            ).fetchall()
            audit_count = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM auditoria
                WHERE modulo IN ('Producción', 'Lotes')
                """
            ).fetchone()["count"]
        conn.close()

        self.assertEqual(material["stock"], 9)
        self.assertEqual(finished_product["stock"], 2)
        self.assertEqual(commercial_product["stock"], 2)
        self.assertEqual(lot["codigo"], result["lot_code"])
        self.assertEqual(trace["cantidad_consumida"], 4)
        self.assertEqual(
            [(row["tipo"], row["deposito_id"]) for row in movements],
            [
                ("PRODUCCION_CONSUMO", self.raw_warehouse_id),
                (
                    "PRODUCCION_INGRESO",
                    self.finished_warehouse_id
                )
            ]
        )
        self.assertEqual(audit_count, 2)

    def test_insufficient_selected_warehouse_rolls_back_production(self):
        with database.get_connection() as conn:
            conn.execute(
                """
                UPDATE bom
                SET cantidad = 3
                WHERE producto_terminado_id = ?
                """,
                (self.finished_product_id,)
            )
            conn.execute(
                """
                UPDATE materias_primas
                SET stock = 9
                WHERE id = ?
                """,
                (self.material_id,)
            )
        conn.close()

        with self.assertRaisesRegex(
            ValueError,
            "Stock insuficiente de Harina"
        ):
            ProductionRepository.execute_production(
                product_id=self.finished_product_id,
                quantity=2,
                user="tester",
                raw_material_warehouse_id=(
                    self.raw_warehouse_id
                ),
                finished_product_warehouse_id=(
                    self.finished_warehouse_id
                )
            )

        self.assertEqual(
            WarehouseService.get_stock(
                self.raw_warehouse_id,
                WarehouseService.ENTITY_RAW_MATERIAL,
                self.material_id
            ),
            5
        )
        self.assertEqual(
            WarehouseService.get_stock(
                self.finished_warehouse_id,
                WarehouseService.ENTITY_FINISHED_PRODUCT,
                self.finished_product_id
            ),
            0
        )
        with database.get_connection() as conn:
            self.assertEqual(
                conn.execute(
                    "SELECT COUNT(*) AS count FROM lotes"
                ).fetchone()["count"],
                0
            )
            self.assertEqual(
                conn.execute(
                    """
                    SELECT COUNT(*) AS count
                    FROM movimientos_deposito
                    WHERE tipo LIKE 'PRODUCCION_%'
                    """
                ).fetchone()["count"],
                0
            )
            self.assertEqual(
                conn.execute(
                    """
                    SELECT COUNT(*) AS count
                    FROM auditoria
                    WHERE accion IN (
                        'PRODUCCION_EJECUTADA',
                        'LOTE_CREADO'
                    )
                    """
                ).fetchone()["count"],
                0
            )
        conn.close()


if __name__ == "__main__":
    unittest.main()
