from app.database import get_connection


class RecoveryRepository:

    @staticmethod
    def create_pending(
        user_id,
        modulo,
        titulo,
        detalle,
        referencia
    ):
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO recuperacion_sesion(
                    usuario_id,
                    modulo,
                    titulo,
                    detalle,
                    referencia
                )
                VALUES(?,?,?,?,?)
                """,
                (
                    user_id,
                    modulo,
                    titulo,
                    detalle,
                    referencia
                )
            )

    @staticmethod
    def get_pending(user_id):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM recuperacion_sesion
                WHERE usuario_id = ?
                AND estado='pendiente'
                """,
                (user_id,)
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def count_suspended_sales(user_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) c
                FROM ventas_suspendidas
                WHERE usuario_id=?
                """,
                (user_id,)
            ).fetchone()

            return row["c"]

    @staticmethod
    def mark_reviewed(user_id):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE recuperacion_sesion
                SET estado='resuelta'
                WHERE usuario_id=?
                AND estado='pendiente'
                """,
                (user_id,)
            )