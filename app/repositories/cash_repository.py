from app.database import get_connection


class CashRepository:

    @staticmethod
    def get_open_session():

        with get_connection() as conn:

            row = conn.execute("""
                SELECT *
                FROM caja_sesiones
                WHERE estado = 'abierta'
                ORDER BY id DESC
                LIMIT 1
            """).fetchone()

            return dict(row) if row else None

    @staticmethod
    def create_session(
        usuario_id,
        apertura,
        concepto=None,
        medio=None
    ):

        with get_connection() as conn:

            cur = conn.execute("""
                INSERT INTO caja_sesiones(
                    usuario_id,
                    apertura,
                    aporte_concepto,
                    aporte_medio
                )
                VALUES(?,?,?,?)
            """, (
                usuario_id,
                apertura,
                concepto,
                medio
            ))

            return cur.lastrowid

    @staticmethod
    def create_session_with_initial_movement(
        usuario_id,
        apertura,
        concepto,
        medio
    ):

        with get_connection() as conn:

            cur = conn.execute("""
                INSERT INTO caja_sesiones(
                    usuario_id,
                    apertura,
                    aporte_concepto,
                    aporte_medio
                )
                VALUES(?,?,?,?)
            """, (usuario_id, apertura, concepto, medio))
            session_id = cur.lastrowid
            conn.execute("""
                INSERT INTO movimientos_caja(
                    caja_id,
                    usuario_id,
                    tipo,
                    concepto,
                    medio,
                    importe
                )
                VALUES(?,?,?,?,?,?)
            """, (
                session_id,
                usuario_id,
                "ingreso",
                concepto,
                medio,
                apertura
            ))

            return session_id

    @staticmethod
    def add_movement(
        caja_id,
        usuario_id,
        tipo,
        concepto,
        medio,
        importe
    ):

        with get_connection() as conn:

            cur = conn.execute("""
                INSERT INTO movimientos_caja(
                    caja_id,
                    usuario_id,
                    tipo,
                    concepto,
                    medio,
                    importe
                )
                VALUES(?,?,?,?,?,?)
            """, (
                caja_id,
                usuario_id,
                tipo,
                concepto,
                medio,
                importe
            ))

            return cur.lastrowid

    @staticmethod
    def get_movements(caja_id):

        with get_connection() as conn:

            rows = conn.execute("""
                SELECT fecha,tipo,concepto,medio,importe
                FROM movimientos_caja
                WHERE caja_id=?
                ORDER BY id DESC
            """, (caja_id,)).fetchall()

            return [dict(row) for row in rows]

    @staticmethod
    def get_totals(caja_id):

        with get_connection() as conn:

            row = conn.execute("""
                SELECT
                COALESCE(SUM(CASE WHEN tipo='ingreso' THEN importe ELSE 0 END),0) ingreso,
                COALESCE(SUM(CASE WHEN tipo='egreso' THEN importe ELSE 0 END),0) egreso
                FROM movimientos_caja
                WHERE caja_id=?
            """, (caja_id,)).fetchone()

            return dict(row)

    @staticmethod
    def close_session(
        session_id,
        declarado,
        calculado
    ):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE caja_sesiones
                SET estado='cerrada',
                    cerrada_en=CURRENT_TIMESTAMP,
                    cierre_declarado=?,
                    cierre_calculado=?
                WHERE id=?
                """,
                (
                    declarado,
                    calculado,
                    session_id
                )
            )