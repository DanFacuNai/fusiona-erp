from app.database import get_connection


class LicenseHistoryRepository:

    @staticmethod
    def register(
        license_id,
        evento,
        valor_anterior,
        valor_nuevo,
        usuario,
        observacion=None
    ):
        with get_connection() as conn:

            conn.execute(
                """
                INSERT INTO licencias_historial(
                    license_id,
                    evento,
                    valor_anterior,
                    valor_nuevo,
                    usuario,
                    fecha,
                    observacion
                )
                VALUES(
                    ?,?,?,?,?,CURRENT_TIMESTAMP,?
                )
                """,
                (
                    license_id,
                    evento,
                    valor_anterior,
                    valor_nuevo,
                    usuario,
                    observacion
                )
            )

    @staticmethod
    def get_history(
        license_id
    ):
        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT *
                FROM licencias_historial
                WHERE license_id = ?
                ORDER BY id DESC
                """,
                (license_id,)
            ).fetchall()

            return [dict(r) for r in rows]