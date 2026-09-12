from app.database import get_connection


class RawMaterialPurchaseRepository:

    @staticmethod
    def next_number():

        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT
                    COALESCE(MAX(numero),0)+1 AS n
                FROM ordenes_compra_mp
                """
            ).fetchone()

            return row["n"]

    @staticmethod
    def get_orders():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    o.*,
                    p.nombre proveedor
                FROM ordenes_compra_mp o
                LEFT JOIN proveedores p
                    ON p.id=o.proveedor_id
                ORDER BY o.id DESC
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_order(order_id):

        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM ordenes_compra_mp
                WHERE id=?
                """,
                (order_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def create_order(data):

        with get_connection() as conn:

            cur = conn.execute(
                """
                INSERT INTO ordenes_compra_mp(
                    numero,
                    proveedor_id,
                    estado,
                    observaciones,
                    usuario_id,
                    total
                )
                VALUES(?,?,?,?,?,?)
                """,
                (
                    data["numero"],
                    data["proveedor_id"],
                    data["estado"],
                    data["observaciones"],
                    data["usuario_id"],
                    data["total"]
                )
            )

            return cur.lastrowid

    @staticmethod
    def add_detail(order_id, line):

        with get_connection() as conn:

            conn.execute(
                """
                INSERT INTO detalle_orden_compra_mp(
                    orden_id,
                    materia_prima_id,
                    descripcion,
                    cantidad,
                    precio_unitario,
                    subtotal,
                    total
                )
                VALUES(?,?,?,?,?,?,?)
                """,
                (
                    order_id,
                    line["materia_prima_id"],
                    line["descripcion"],
                    line["cantidad"],
                    line["precio_unitario"],
                    line["subtotal"],
                    line["total"]
                )
            )

    @staticmethod
    def get_order_details(order_id):

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    d.*,
                    m.nombre materia_prima
                FROM detalle_orden_compra_mp d
                LEFT JOIN materias_primas m
                    ON m.id=d.materia_prima_id
                WHERE d.orden_id=?
                ORDER BY d.id
                """,
                (order_id,)
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_providers():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre
                FROM proveedores
                WHERE activo=1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_raw_materials():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    unidad
                FROM materias_primas
                WHERE activo=1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]
        
    @staticmethod
    def receive_order(
        order_id,
        user_id=None,
        observations=""
    ):
        with get_connection() as conn:

            conn.execute(
                """
                INSERT INTO recepciones_mp(
                    orden_id,
                    usuario_id,
                    observaciones
                )
                VALUES(?,?,?)
                """,
                (
                    order_id,
                    user_id,
                    observations
                )
            )

            conn.execute(
                """
                UPDATE ordenes_compra_mp
                SET
                    estado='Recibida',
                    modificado_en=CURRENT_TIMESTAMP
                WHERE id=?
                """,
                (order_id,)
            )
            
    @staticmethod
    def get_complete_order(order_id):

        with get_connection() as conn:

            order = conn.execute(
                """
                SELECT *
                FROM ordenes_compra_mp
                WHERE id=?
                """,
                (order_id,)
            ).fetchone()

            if not order:
                return None

            details = conn.execute(
                """
                SELECT *
                FROM detalle_orden_compra_mp
                WHERE orden_id=?
                ORDER BY id
                """,
                (order_id,)
            ).fetchall()

            provider = conn.execute(
                """
                SELECT nombre
                FROM proveedores
                WHERE id=?
                """,
                (order["proveedor_id"],)
            ).fetchone()

            return {
                "order": dict(order),
                "details": [dict(r) for r in details],
                "provider": (
                    dict(provider)
                    if provider
                    else None
                )
            }