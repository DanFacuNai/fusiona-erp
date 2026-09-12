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
                ORDER BY nombre
                """
            ).fetchall()

    @staticmethod
    def create(nombre):
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO unidades(nombre)
                VALUES(?)
                """,
                (nombre,)
            )