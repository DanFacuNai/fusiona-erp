from app.database import get_connection


class FinishedProductRepository:

    @staticmethod
    def get_all():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT *
                FROM productos_terminados
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_active():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT *
                FROM productos_terminados
                WHERE activo=1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(product_id):

        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM productos_terminados
                WHERE id=?
                """,
                (product_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def create(data):

        with get_connection() as conn:

            cur = conn.execute(
                """
                INSERT INTO productos_terminados(
                    codigo,
                    nombre,
                    categoria,
                    unidad,
                    costo_produccion,
                    precio_venta,
                    stock,
                    stock_minimo,
                    notas
                )
                VALUES(?,?,?,?,?,?,?,?,?)
                """,
                (
                    data["codigo"],
                    data["nombre"],
                    data["categoria"],
                    data["unidad"],
                    data.get("costo_produccion", 0),
                    data.get("precio_venta", 0),
                    data.get("stock", 0),
                    data.get("stock_minimo", 0),
                    data.get("notas", "")
                )
            )

            return cur.lastrowid

    @staticmethod
    def update(
        product_id,
        data
    ):

        with get_connection() as conn:

            conn.execute(
                """
                UPDATE productos_terminados
                SET
                    codigo=?,
                    nombre=?,
                    categoria=?,
                    unidad=?,
                    costo_produccion=?,
                    precio_venta=?,
                    stock_minimo=?,
                    notas=?
                WHERE id=?
                """,
                (
                    data["codigo"],
                    data["nombre"],
                    data["categoria"],
                    data["unidad"],
                    data["costo_produccion"],
                    data["precio_venta"],
                    data["stock_minimo"],
                    data["notas"],
                    product_id
                )
            )

    @staticmethod
    def update_stock(
        product_id,
        stock
    ):

        with get_connection() as conn:

            conn.execute(
                """
                UPDATE productos_terminados
                SET stock=?
                WHERE id=?
                """,
                (
                    stock,
                    product_id
                )
            )

    @staticmethod
    def set_active(
        product_id,
        active
    ):

        with get_connection() as conn:

            conn.execute(
                """
                UPDATE productos_terminados
                SET activo=?
                WHERE id=?
                """,
                (
                    1 if active else 0,
                    product_id
                )
            )
            
    @staticmethod
    def register_movement(
        product_id,
        movement_type,
        quantity,
        stock_before,
        stock_after,
        reference="",
        observation="",
        user=""
    ):

        with get_connection() as conn:

            conn.execute(
                """
                INSERT INTO movimientos_producto_terminado(
                    producto_terminado_id,
                    tipo,
                    cantidad,
                    stock_anterior,
                    stock_nuevo,
                    referencia,
                    observacion,
                    usuario
                )
                VALUES(?,?,?,?,?,?,?,?)
                """,
                (
                    product_id,
                    movement_type,
                    quantity,
                    stock_before,
                    stock_after,
                    reference,
                    observation,
                    user
                )
            )

    @staticmethod
    def get_movements(product_id):

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT *
                FROM movimientos_producto_terminado
                WHERE producto_terminado_id=?
                ORDER BY id DESC
                LIMIT 200
                """,
                (product_id,)
            ).fetchall()

            return [dict(r) for r in rows]
