from app.database import get_connection


class AuditRepository:


    @staticmethod
    def get_last(limit=100):

        with get_connection() as conn:

            rows = conn.execute("""
                SELECT *
                FROM auditoria
                ORDER BY fecha DESC
                LIMIT ?
            """, (limit,)).fetchall()

            return [dict(r) for r in rows]
        
    @staticmethod
    def log(
        user,
        action,
        module,
        detail="",
        conn=None
    ):
        if conn is not None:
            conn.execute(
                """
                INSERT INTO auditoria(
                    usuario_id,
                    usuario,
                    accion,
                    modulo,
                    detalle
                )
                VALUES(?,?,?,?,?)
                """,
                (
                    user["id"] if user else None,
                    user["usuario"] if user else "sistema",
                    action,
                    module,
                    detail
                )
            )
            return

        with get_connection() as connection:
            AuditRepository.log(
                user,
                action,
                module,
                detail,
                conn=connection
            )
            
    @staticmethod
    def log_purchase(
        user,
        orden_id,
        action,
        campo=None,
        valor_anterior=None,
        valor_nuevo=None,
        detalle=""
    ):

        with get_connection() as conn:

            conn.execute(
                """
                INSERT INTO auditoria_compras(
                    orden_id,
                    usuario_id,
                    usuario,
                    accion,
                    campo,
                    valor_anterior,
                    valor_nuevo,
                    detalle
                )
                VALUES(?,?,?,?,?,?,?,?)
                """,
                (
                    orden_id,
                    user["id"] if user else None,
                    user["usuario"] if user else "sistema",
                    action,
                    campo,
                    valor_anterior,
                    valor_nuevo,
                    detalle
                )
            )