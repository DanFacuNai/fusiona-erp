from app.database import get_connection


class ProductionRepository:

    @staticmethod
    def get_products():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    unidad
                FROM productos_terminados
                WHERE activo=1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def create_order(
        product_id,
        quantity,
        user,
        observations=""
    ):

        with get_connection() as conn:

            cur = conn.execute(
                """
                INSERT INTO ordenes_produccion(
                    producto_terminado_id,
                    cantidad,
                    observaciones,
                    usuario
                )
                VALUES(?,?,?,?)
                """,
                (
                    product_id,
                    quantity,
                    observations,
                    user
                )
            )

            return cur.lastrowid

    @staticmethod
    def complete_order(
        order_id
    ):

        with get_connection() as conn:

            conn.execute(
                """
                UPDATE ordenes_produccion
                SET
                    estado='Completada',
                    fecha_finalizacion=CURRENT_TIMESTAMP
                WHERE id=?
                """,
                (order_id,)
            )