from app.database import get_connection


class CustomerAccountRepository:

    @staticmethod
    def create(
        cliente_id,
        venta_id,
        importe_original,
        importe_pagado,
        saldo_pendiente
    ):
        with get_connection() as conn:

            cur = conn.execute(
                """
                INSERT INTO cuentas_corrientes(
                    cliente_id,
                    venta_id,
                    importe_original,
                    importe_pagado,
                    saldo_pendiente,
                    estado
                )
                VALUES(?,?,?,?,?,?)
                """,
                (
                    cliente_id,
                    venta_id,
                    importe_original,
                    importe_pagado,
                    saldo_pendiente,
                    "ABIERTA"
                )
            )

            return cur.lastrowid

    @staticmethod
    def add_payment(
        cuenta_id,
        importe,
        medio_pago,
        usuario,
        observaciones=""
    ):
        with get_connection() as conn:

            conn.execute(
                """
                INSERT INTO movimientos_cuenta_corriente(
                    cuenta_id,
                    importe,
                    medio_pago,
                    observaciones,
                    usuario
                )
                VALUES(?,?,?,?,?)
                """,
                (
                    cuenta_id,
                    importe,
                    medio_pago,
                    observaciones,
                    usuario
                )
            )

            cuenta = conn.execute(
                """
                SELECT *
                FROM cuentas_corrientes
                WHERE id=?
                """,
                (cuenta_id,)
            ).fetchone()

            nuevo_pagado = (
                cuenta["importe_pagado"]
                + importe
            )

            nuevo_saldo = (
                cuenta["saldo_pendiente"]
                - importe
            )

            estado = (
                "CANCELADA"
                if nuevo_saldo <= 0
                else "PARCIAL"
            )

            conn.execute(
                """
                UPDATE cuentas_corrientes
                SET
                    importe_pagado=?,
                    saldo_pendiente=?,
                    estado=?
                WHERE id=?
                """,
                (
                    nuevo_pagado,
                    max(nuevo_saldo, 0),
                    estado,
                    cuenta_id
                )
            )

    @staticmethod
    def get_open_accounts():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    cc.*,
                    c.nombre cliente
                FROM cuentas_corrientes cc
                JOIN clientes c
                    ON c.id = cc.cliente_id
                WHERE cc.estado != 'CANCELADA'
                ORDER BY cc.fecha DESC
                """
            ).fetchall()

            return [dict(r) for r in rows]
        
    @staticmethod
    def get_by_id(account_id):

        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT
                    cc.*,
                    c.nombre cliente
                FROM cuentas_corrientes cc
                JOIN clientes c
                    ON c.id = cc.cliente_id
                WHERE cc.id=?
                """,
                (account_id,)
            ).fetchone()

            return dict(row) if row else None


    @staticmethod
    def get_movements(account_id):

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT *
                FROM movimientos_cuenta_corriente
                WHERE cuenta_id=?
                ORDER BY id DESC
                """,
                (account_id,)
            ).fetchall()

            return [dict(r) for r in rows]