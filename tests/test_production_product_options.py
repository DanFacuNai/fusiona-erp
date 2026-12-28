import os
import tempfile
import unittest
from pathlib import Path

from app import database
from app.repositories.production_repository import (
    ProductionRepository
)


class ProductionProductOptionsTests(unittest.TestCase):

    def setUp(self):
        file_descriptor, db_path = tempfile.mkstemp(
            suffix=".db"
        )
        os.close(file_descriptor)
        self.db_path = Path(db_path)
        self.old_db_path = database.DB_PATH
        database.DB_PATH = self.db_path
        database.initialize_database()

    def tearDown(self):
        database.DB_PATH = self.old_db_path
        if self.db_path.exists():
            try:
                self.db_path.unlink()
            except PermissionError:
                pass

    def test_active_unlinked_finished_products_are_selectable(self):
        with database.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO productos_terminados(
                    codigo,
                    nombre,
                    unidad,
                    activo
                )
                VALUES(?,?,?,?)
                """,
                ("PT-001", "Pizza", "unidad", 1)
            )
            conn.execute(
                """
                INSERT INTO productos_terminados(
                    codigo,
                    nombre,
                    unidad,
                    activo
                )
                VALUES(?,?,?,?)
                """,
                ("PT-002", "Pizza inactiva", "unidad", 0)
            )

        products = ProductionRepository.get_products()

        self.assertEqual(
            [product["nombre"] for product in products],
            ["Pizza"]
        )
        self.assertIsNone(
            products[0]["producto_comercial_id"]
        )
