from app.database import get_connection


class UnitRepository:

    @staticmethod
    def get_all_active():
        with get_connection() as conn:
            return conn.execute(
                """
                SELECT nombre
                FROM unidades
                WHERE activo = 1
                ORDER BY orden ASC, nombre ASC
                """
            ).fetchall()

    @staticmethod
    def create(nombre):
        with get_connection() as conn:
            next_order = conn.execute(
                "SELECT COALESCE(MAX(orden), 0) + 1 FROM unidades WHERE activo = 1"
            ).fetchone()[0]
            conn.execute(
                """
                INSERT INTO unidades(nombre, orden)
                VALUES(?, ?)
                """,
                (nombre, next_order)
            )

    @staticmethod
    def update(old_name, new_name):
        with get_connection() as conn:
            conn.execute(
                "UPDATE unidades SET nombre = ? WHERE nombre = ?",
                (new_name, old_name)
            )

    @staticmethod
    def delete(nombre):
        with get_connection() as conn:
            conn.execute(
                "DELETE FROM unidades WHERE nombre = ?",
                (nombre,)
            )

    @staticmethod
    def is_in_use(nombre):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM productos WHERE unidad = ? AND activo = 1 LIMIT 1",
                (nombre,)
            ).fetchone()
            return row is not None

    @staticmethod
    def move(nombre, step):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT nombre, orden FROM unidades WHERE activo = 1 ORDER BY orden ASC, nombre ASC"
            ).fetchall()

            index = next((i for i, row in enumerate(rows) if row["nombre"] == nombre), None)
            if index is None:
                return

            target_index = index + step
            if target_index < 0 or target_index >= len(rows):
                return

            current = rows[index]["orden"]
            target = rows[target_index]["orden"]

            conn.execute(
                "UPDATE unidades SET orden = ? WHERE nombre = ?",
                (target, nombre)
            )
            conn.execute(
                "UPDATE unidades SET orden = ? WHERE nombre = ?",
                (current, rows[target_index]["nombre"])
            )