import os
import tempfile
import unittest
from pathlib import Path

from app import database
from app.repositories.purchase_repository import PurchaseRepository
from app.repositories.sales_repository import SalesRepository
from app.services.warehouse_reconciliation_service import (
    WarehouseReconciliationService
)
from app.services.warehouse_service import WarehouseService


class WarehouseInventoryTests(unittest.TestCase):
    def setUp(self):
        file_descriptor, db_path = tempfile.mkstemp(suffix=".db")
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
        self.main = WarehouseService.get_main()
        self.secondary_id = WarehouseService.create(
            self.user,
            "SEC",
            "Depósito Secundario"
        )

    def tearDown(self):
        database.DB_PATH = self.old_db_path
        if self.db_path.exists():
            try:
                self.db_path.unlink()
            except PermissionError:
                pass

    def create_product(self, code, name, stock=0):
        with database.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO productos(
                    codigo,
                    nombre,
                    unidad,
                    stock
                )
                VALUES(?,?,?,?)
                """,
                (code, name, "un", stock)
            )
            return cursor.lastrowid

    def test_duplicate_warehouse_name_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "Ya existe un depósito con nombre"
        ):
            WarehouseService.create(
                self.user,
                "SEC-2",
                "depósito secundario"
            )

    def test_legacy_stock_write_updates_main_warehouse(self):
        product_id = self.create_product(
            "P-001",
            "Artículo",
            stock=10
        )

        with database.get_connection() as conn:
            conn.execute(
                "UPDATE productos SET stock = 6 WHERE id = ?",
                (product_id,)
            )
            stock = conn.execute(
                """
                SELECT cantidad
                FROM stock_deposito
                WHERE deposito_id = ?
                AND producto_id = ?
                """,
                (self.main["id"], product_id)
            ).fetchone()["cantidad"]
            movement_types = [
                row["tipo"]
                for row in conn.execute(
                    """
                    SELECT tipo
                    FROM movimientos_deposito
                    WHERE stock_deposito_id = (
                        SELECT id
                        FROM stock_deposito
                        WHERE deposito_id = ?
                        AND producto_id = ?
                    )
                    ORDER BY id
                    """,
                    (self.main["id"], product_id)
                ).fetchall()
            ]

        self.assertEqual(stock, 6)
        self.assertIn("ALTA_INICIAL", movement_types)
        self.assertIn("AJUSTE_LEGACY", movement_types)
        self.assertTrue(
            WarehouseReconciliationService
            .get_summary()["is_reconciled"]
        )

    def test_adjustment_accepts_authenticated_user_dictionary(self):
        product_id = self.create_product(
            "P-ADJUST",
            "Artículo para ajuste",
            stock=10
        )
        with database.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO usuarios(
                    usuario,
                    nombre,
                    password_salt,
                    password_hash
                )
                VALUES(?,?,?,?)
                """,
                ("ajustador", "Ajustador", "salt", "hash")
            )
            user = {
                "id": cursor.lastrowid,
                "usuario": "ajustador",
                "rol": "dueno",
            }

        WarehouseService.adjust_stock(
            user,
            self.main["id"],
            WarehouseService.ENTITY_PRODUCT,
            product_id,
            8,
            reference="AJUSTE_QA",
            observation="Conteo físico"
        )

        with database.get_connection() as conn:
            movement = conn.execute(
                """
                SELECT usuario, stock_anterior, stock_nuevo
                FROM movimientos_deposito
                WHERE referencia = 'AJUSTE_QA'
                """
            ).fetchone()
            audit = conn.execute(
                """
                SELECT usuario, accion
                FROM auditoria
                WHERE accion = 'AJUSTE_STOCK_DEPOSITO'
                """
            ).fetchone()

        self.assertEqual(movement["usuario"], "ajustador")
        self.assertEqual(movement["stock_anterior"], 10)
        self.assertEqual(movement["stock_nuevo"], 8)
        self.assertEqual(audit["usuario"], "ajustador")
        self.assertEqual(
            WarehouseService.get_stock(
                self.main["id"],
                WarehouseService.ENTITY_PRODUCT,
                product_id
            ),
            8
        )

    def test_transfer_updates_both_deposits_atomically(self):
        product_id = self.create_product(
            "P-002",
            "Transferible",
            stock=10
        )

        WarehouseService.transfer(
            self.user,
            self.main["id"],
            self.secondary_id,
            WarehouseService.ENTITY_PRODUCT,
            product_id,
            4,
            reference="QA-TRANSFER"
        )

        self.assertEqual(
            WarehouseService.get_stock(
                self.main["id"],
                WarehouseService.ENTITY_PRODUCT,
                product_id
            ),
            6
        )
        self.assertEqual(
            WarehouseService.get_stock(
                self.secondary_id,
                WarehouseService.ENTITY_PRODUCT,
                product_id
            ),
            4
        )

        with database.get_connection() as conn:
            movement_count = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM movimientos_deposito
                WHERE referencia = 'QA-TRANSFER'
                """
            ).fetchone()["count"]
            audit_count = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM auditoria
                WHERE accion = 'TRANSFERENCIA_DEPOSITO'
                """
            ).fetchone()["count"]

        self.assertEqual(movement_count, 2)
        self.assertEqual(audit_count, 1)

        with self.assertRaisesRegex(ValueError, "Stock insuficiente"):
            WarehouseService.transfer(
                self.user,
                self.main["id"],
                self.secondary_id,
                WarehouseService.ENTITY_PRODUCT,
                product_id,
                20,
                reference="QA-REJECTED"
            )

        self.assertEqual(
            WarehouseService.get_stock(
                self.main["id"],
                WarehouseService.ENTITY_PRODUCT,
                product_id
            ),
            6
        )
        self.assertEqual(
            WarehouseService.get_stock(
                self.secondary_id,
                WarehouseService.ENTITY_PRODUCT,
                product_id
            ),
            4
        )
        with database.get_connection() as conn:
            self.assertEqual(
                conn.execute(
                    """
                    SELECT COUNT(*) AS count
                    FROM movimientos_deposito
                    WHERE referencia = 'QA-REJECTED'
                    """
                ).fetchone()["count"],
                0
            )

    def test_purchase_and_sale_stock_helpers_use_main_warehouse(self):
        product_id = self.create_product(
            "P-004",
            "Compra y venta",
            stock=10
        )

        with database.get_connection() as conn:
            PurchaseRepository.increase_product_stock_tx(
                conn,
                product_id,
                3,
                reference="QA-COMPRA"
            )
            SalesRepository.update_product_stock(
                conn,
                product_id,
                4,
                reference="QA-VENTA",
                warehouse_id=self.main["id"]
            )

        self.assertEqual(
            WarehouseService.get_stock(
                self.main["id"],
                WarehouseService.ENTITY_PRODUCT,
                product_id
            ),
            9
        )
        self.assertTrue(
            WarehouseReconciliationService
            .get_summary()["is_reconciled"]
        )

    def test_cancelled_sale_restock_uses_warehouse_and_syncs_legacy(self):
        product_id = self.create_product(
            "P-CANCEL",
            "Producto para anular",
            stock=1
        )
        with database.get_connection() as conn:
            sale_id = conn.execute(
                """
                INSERT INTO ventas(
                    numero,
                    usuario_id,
                    total,
                    forma_pago,
                    warehouse_id
                )
                VALUES(1, 1, 900, 'efectivo', ?)
                """,
                (self.main["id"],)
            ).lastrowid
            conn.execute(
                """
                INSERT INTO detalle_ventas(
                    venta_id,
                    producto_id,
                    descripcion,
                    cantidad,
                    unidad,
                    precio_unitario,
                    subtotal
                )
                VALUES(?, ?, ?, 90, 'un', 10, 900)
                """,
                (sale_id, product_id, "Producto para anular")
            )

        SalesRepository.cancel_sale_and_restock(
            sale_id,
            reason="Devolución verificada"
        )

        with database.get_connection() as conn:
            sale = conn.execute(
                "SELECT estado FROM ventas WHERE id = ?",
                (sale_id,)
            ).fetchone()
            movement = conn.execute(
                """
                SELECT cantidad, stock_anterior, stock_nuevo, usuario
                FROM movimientos_deposito
                WHERE tipo = 'ANULACION_VENTA'
                AND referencia = ?
                """,
                (f"VENTA-{sale_id}",)
            ).fetchone()
            detail_count = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM detalle_ventas
                WHERE venta_id = ?
                """,
                (sale_id,)
            ).fetchone()["total"]

        self.assertEqual(
            WarehouseService.get_stock(
                self.main["id"],
                WarehouseService.ENTITY_PRODUCT,
                product_id
            ),
            91
        )
        self.assertEqual(sale["estado"], "anulada")
        self.assertEqual(movement["cantidad"], 90)
        self.assertEqual(movement["stock_anterior"], 1)
        self.assertEqual(movement["stock_nuevo"], 91)
        self.assertEqual(movement["usuario"], "Sistema")
        self.assertEqual(detail_count, 0)
        self.assertTrue(
            WarehouseReconciliationService
            .get_summary()["is_reconciled"]
        )

        SalesRepository.cancel_sale_and_restock(
            sale_id,
            reason="Segundo intento"
        )
        self.assertEqual(
            WarehouseService.get_stock(
                self.main["id"],
                WarehouseService.ENTITY_PRODUCT,
                product_id
            ),
            91
        )

    def test_startup_preserves_and_reports_existing_warehouse_mismatch(self):
        product_id = self.create_product(
            "P-005",
            "Descuadrado",
            stock=1
        )
        with database.get_connection() as conn:
            conn.execute(
                "DROP TRIGGER trg_legacy_product_update"
            )
            conn.execute(
                "UPDATE productos SET stock = 7 WHERE id = ?",
                (product_id,)
            )

        database.initialize_database()

        report = WarehouseReconciliationService.get_report()
        product_report = next(
            row
            for row in report
            if row["entity_type"] == "PRODUCT"
            and row["entity_id"] == product_id
        )
        self.assertFalse(product_report["matches"])
        self.assertEqual(product_report["legacy_stock"], 7)
        self.assertEqual(product_report["warehouse_stock"], 1)
        with self.assertRaisesRegex(ValueError, "presentan diferencias"):
            WarehouseReconciliationService.assert_reconciled()

        WarehouseService.adjust_stock(
            self.user,
            self.main["id"],
            WarehouseService.ENTITY_PRODUCT,
            product_id,
            7,
            observation="Conciliación QA"
        )
        self.assertTrue(
            WarehouseReconciliationService
            .get_summary()["is_reconciled"]
        )

    def test_finished_product_link_requires_matching_warehouse_stock(self):
        with database.get_connection() as conn:
            commercial_id = conn.execute(
                """
                INSERT INTO productos(codigo,nombre,unidad,stock)
                VALUES(?,?,?,?)
                """,
                ("P-003", "Producto vinculado", "un", 5)
            ).lastrowid
            finished_id = conn.execute(
                """
                INSERT INTO productos_terminados(
                    codigo,nombre,unidad,stock
                )
                VALUES(?,?,?,?)
                """,
                ("PT-003", "Producto vinculado", "un", 3)
            ).lastrowid

        with self.assertRaisesRegex(ValueError, "deben coincidir"):
            WarehouseService.link_finished_product(
                self.user,
                finished_id,
                commercial_id
            )

        WarehouseService.adjust_stock(
            self.user,
            self.main["id"],
            WarehouseService.ENTITY_FINISHED_PRODUCT,
            finished_id,
            5,
            observation="Conciliación QA"
        )
        WarehouseService.link_finished_product(
            self.user,
            finished_id,
            commercial_id
        )

        self.assertEqual(
            WarehouseService.get_stock(
                self.main["id"],
                WarehouseService.ENTITY_FINISHED_PRODUCT,
                finished_id
            ),
            5
        )
        with database.get_connection() as conn:
            finished_stock = conn.execute(
                """
                SELECT stock, producto_comercial_id
                FROM productos_terminados
                WHERE id = ?
                """,
                (finished_id,)
            ).fetchone()
            retired_finished_stock = conn.execute(
                """
                SELECT COALESCE(SUM(cantidad), 0) AS total
                FROM stock_deposito
                WHERE producto_terminado_id = ?
                """,
                (finished_id,)
            ).fetchone()["total"]

        self.assertEqual(
            finished_stock["producto_comercial_id"],
            commercial_id
        )
        self.assertEqual(finished_stock["stock"], 5)
        self.assertEqual(retired_finished_stock, 0)
