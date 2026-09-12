from app.database import get_connection


class ConfigRepository:

    @staticmethod
    def get(key):

        with get_connection() as conn:

            row = conn.execute("""
                SELECT valor
                FROM configuracion
                WHERE clave = ?
            """, (key,)).fetchone()

            return row["valor"] if row else None

    @staticmethod
    def set(key, value):

        with get_connection() as conn:

            conn.execute("""
                INSERT OR REPLACE INTO configuracion(
                    clave,
                    valor
                )
                VALUES(?,?)
            """, (key, str(value)))