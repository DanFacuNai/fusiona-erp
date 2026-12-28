from app.database import get_connection


class LotRepository:

    @staticmethod
    def create(
        code,
        product_id,
        quantity,
        user="",
        production_order_id=None,
        observation=""
    ):
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO lotes(
                    codigo,
                    producto_terminado_id,
                    orden_produccion_id,
                    cantidad,
                    stock_disponible,
                    observacion,
                    usuario
                )
                VALUES(?,?,?,?,?,?,?)
                """,
                (
                    code,
                    product_id,
                    production_order_id,
                    quantity,
                    quantity,
                    observation,
                    user
                )
            )

            return cur.lastrowid

    @staticmethod
    def get_all():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    l.*,
                    pt.nombre producto
                FROM lotes l
                JOIN productos_terminados pt
                    ON pt.id = l.producto_terminado_id
                ORDER BY l.id DESC
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(lot_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM lotes
                WHERE id = ?
                """,
                (lot_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def get_by_code(code):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM lotes
                WHERE codigo = ?
                """,
                (code,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def register_movement(
        conn,
        lot_id,
        movement_type,
        quantity,
        reference="",
        observation="",
        user=""
    ):
        conn.execute(
            """
            INSERT INTO movimientos_lote(
                lote_id,
                tipo,
                cantidad,
                referencia,
                observacion,
                usuario
            )
            VALUES(?,?,?,?,?,?)
            """,
            (
                lot_id,
                movement_type,
                quantity,
                reference,
                observation,
                user
            )
        )

    @staticmethod
    def get_movements(lot_id):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM movimientos_lote
                WHERE lote_id=?
                ORDER BY id DESC
                """,
                (lot_id,)
            ).fetchall()

            return [dict(r) for r in rows]
        
    @staticmethod
    def get_available_lot(
        product_id
    ):

        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM lotes
                WHERE producto_terminado_id=?
                AND stock_disponible > 0
                AND estado_calidad='APROBADO'
                ORDER BY id
                LIMIT 1
                """,
                (
                    product_id,
                )
            ).fetchone()

            return (
                dict(row)
                if row
                else None
            )
            
    @staticmethod
    def consume_stock(
        conn,
        lot_id,
        quantity
    ):
        conn.execute(
            """
            UPDATE lotes
            SET stock_disponible =
                stock_disponible - ?
            WHERE id=?
            """,
            (
                quantity,
                lot_id
            )
        )
            
    @staticmethod
    def register_sale_traceability(
        conn,
        lot_id,
        venta_id,
        detalle_venta_id,
        cliente_id,
        cantidad
    ):

        conn.execute(
            """
            INSERT INTO trazabilidad_ventas(
                lote_id,
                venta_id,
                detalle_venta_id,
                cliente_id,
                cantidad
            )
            VALUES(?,?,?,?,?)
            """,
            (
                lot_id,
                venta_id,
                detalle_venta_id,
                cliente_id,
                cantidad
            )
        )
        
    @staticmethod
    def set_quality_status(
        lot_id,
        status,
        user="",
        observation="",
        reason=""
    ):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE lotes
                SET
                    estado_calidad=?,
                    usuario_calidad=?,
                    fecha_calidad=CURRENT_TIMESTAMP,
                    observacion_calidad=?,
                    motivo_calidad=?
                WHERE id=?
                """,
                (
                    status,
                    user,
                    observation,
                    reason,
                    lot_id
                )
            )
            
    @staticmethod
    def scrap_lot(
        lot_id,
        user="",
        observation=""
    ):
        with get_connection() as conn:

            lot = conn.execute(
                """
                SELECT
                    stock_disponible,
                    codigo
                FROM lotes
                WHERE id = ?
                """,
                (lot_id,)
            ).fetchone()

            if not lot:
                raise ValueError(
                    "Lote inexistente."
                )

            quantity = float(
                lot["stock_disponible"] or 0
            )

            conn.execute(
                """
                UPDATE lotes
                SET
                    estado_calidad='SCRAP',
                    stock_disponible=0,
                    usuario_calidad=?,
                    fecha_calidad=CURRENT_TIMESTAMP,
                    observacion_calidad=?
                WHERE id=?
                """,
                (
                    user,
                    observation,
                    lot_id
                )
            )

            conn.execute(
                """
                INSERT INTO movimientos_lote(
                    lote_id,
                    tipo,
                    cantidad,
                    referencia,
                    observacion,
                    usuario
                )
                VALUES(?,?,?,?,?,?)
                """,
                (
                    lot_id,
                    "SCRAP",
                    quantity,
                    lot["codigo"],
                    observation,
                    user
                )
            )

            return quantity