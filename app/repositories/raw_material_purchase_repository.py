from app.database import get_connection


class RawMaterialPurchaseRepository:
    @staticmethod
    def next_number():
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    COALESCE(MAX(numero), 0) + 1 AS n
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
                    p.nombre AS proveedor
                FROM ordenes_compra_mp o
                LEFT JOIN proveedores p
                    ON p.id = o.proveedor_id
                ORDER BY o.id DESC
                """
            ).fetchall()

            return [dict(row) for row in rows]

    @staticmethod
    def get_order(order_id):
        with get_connection() as conn:
            row = (
                RawMaterialPurchaseRepository
                .get_order_tx(
                    conn,
                    order_id
                )
            )

            return dict(row) if row else None

    @staticmethod
    def get_order_tx(
        conn,
        order_id
    ):
        return conn.execute(
            """
            SELECT *
            FROM ordenes_compra_mp
            WHERE id = ?
            """,
            (order_id,)
        ).fetchone()

    @staticmethod
    def create_order(data):
        with get_connection() as conn:
            return (
                RawMaterialPurchaseRepository
                .create_order_tx(
                    conn,
                    data
                )
            )

    @staticmethod
    def create_order_tx(
        conn,
        data
    ):
        cur = conn.execute(
            """
            INSERT INTO ordenes_compra_mp(
                numero,
                proveedor_id,
                estado,
                observaciones,
                usuario_id,
                warehouse_id,
                total
            )
            VALUES(?,?,?,?,?,?,?)
            """,
            (
                data["numero"],
                data["proveedor_id"],
                data["estado"],
                data["observaciones"],
                data["usuario_id"],
                data["warehouse_id"],
                data["total"]
            )
        )

        return cur.lastrowid

    @staticmethod
    def add_detail(
        order_id,
        line
    ):
        with get_connection() as conn:
            RawMaterialPurchaseRepository.add_detail_tx(
                conn,
                order_id,
                line
            )

    @staticmethod
    def add_detail_tx(
        conn,
        order_id,
        line
    ):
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
            rows = (
                RawMaterialPurchaseRepository
                .get_order_details_tx(
                    conn,
                    order_id
                )
            )

            return [
                dict(row)
                for row in rows
            ]

    @staticmethod
    def get_order_details_tx(
        conn,
        order_id
    ):
        return conn.execute(
            """
            SELECT
                d.*,
                m.nombre AS materia_prima,
                m.stock AS stock_legacy,
                m.costo_promedio,
                m.costo_ultimo,
                m.activo AS materia_prima_activa
            FROM detalle_orden_compra_mp d
            LEFT JOIN materias_primas m
                ON m.id = d.materia_prima_id
            WHERE d.orden_id = ?
            ORDER BY d.id
            """,
            (order_id,)
        ).fetchall()

    @staticmethod
    def get_providers():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre
                FROM proveedores
                WHERE activo = 1
                ORDER BY nombre
                """
            ).fetchall()

            return [
                dict(row)
                for row in rows
            ]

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
                WHERE activo = 1
                ORDER BY nombre
                """
            ).fetchall()

            return [
                dict(row)
                for row in rows
            ]

    @staticmethod
    def get_material_current_price(material_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    d.precio_unitario
                FROM detalle_orden_compra_mp d
                JOIN ordenes_compra_mp o
                    ON o.id = d.orden_id
                WHERE d.materia_prima_id = ?
                ORDER BY o.fecha DESC, d.id DESC
                LIMIT 1
                """,
                (material_id,)
            ).fetchone()

            return float(row["precio_unitario"]) if row else None

    @staticmethod
    def get_material_price_history(material_id):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    o.numero,
                    o.fecha,
                    d.precio_unitario,
                    d.total
                FROM detalle_orden_compra_mp d
                JOIN ordenes_compra_mp o
                    ON o.id = d.orden_id
                WHERE d.materia_prima_id = ?
                ORDER BY o.fecha DESC, d.id DESC
                LIMIT 5
                """,
                (material_id,)
            ).fetchall()

            return [dict(row) for row in rows]

    @staticmethod
    def get_raw_material_tx(
        conn,
        material_id
    ):
        return conn.execute(
            """
            SELECT
                id,
                codigo,
                nombre,
                unidad,
                costo_promedio,
                costo_ultimo,
                stock,
                stock_minimo,
                activo
            FROM materias_primas
            WHERE id = ?
            """,
            (material_id,)
        ).fetchone()

    @staticmethod
    def update_raw_material_stock_tx(
        conn,
        material_id,
        stock
    ):
        stock = float(stock)

        if stock < 0:
            raise ValueError(
                "El stock legacy de materia prima "
                "no puede ser negativo."
            )

        cur = conn.execute(
            """
            UPDATE materias_primas
            SET stock = ?
            WHERE id = ?
            """,
            (
                stock,
                material_id
            )
        )

        if cur.rowcount != 1:
            raise ValueError(
                "La materia prima no existe."
            )

    @staticmethod
    def update_raw_material_costs_tx(
        conn,
        material_id,
        average_cost,
        last_cost
    ):
        average_cost = float(average_cost)
        last_cost = float(last_cost)

        if average_cost < 0:
            raise ValueError(
                "El costo promedio no puede ser negativo."
            )

        if last_cost < 0:
            raise ValueError(
                "El último costo no puede ser negativo."
            )

        cur = conn.execute(
            """
            UPDATE materias_primas
            SET
                costo_promedio = ?,
                costo_ultimo = ?
            WHERE id = ?
            """,
            (
                average_cost,
                last_cost,
                material_id
            )
        )

        if cur.rowcount != 1:
            raise ValueError(
                "La materia prima no existe."
            )

    @staticmethod
    def register_raw_material_movement_tx(
        conn,
        material_id,
        movement_type,
        quantity,
        stock_before,
        stock_after,
        cost=0,
        reference="",
        observation="",
        user=""
    ):
        movement_type = str(
            movement_type or ""
        ).strip().upper()

        if not movement_type:
            raise ValueError(
                "El tipo de movimiento es obligatorio."
            )

        quantity = float(quantity)
        stock_before = float(stock_before)
        stock_after = float(stock_after)
        cost = float(cost or 0)

        if quantity <= 0:
            raise ValueError(
                "La cantidad del movimiento "
                "debe ser mayor que cero."
            )

        if stock_before < 0:
            raise ValueError(
                "El stock anterior no puede ser negativo."
            )

        if stock_after < 0:
            raise ValueError(
                "El stock resultante no puede ser negativo."
            )

        cur = conn.execute(
            """
            INSERT INTO movimientos_materia_prima(
                materia_prima_id,
                tipo,
                cantidad,
                stock_anterior,
                stock_nuevo,
                costo_unitario,
                referencia,
                observacion,
                usuario
            )
            VALUES(?,?,?,?,?,?,?,?,?)
            """,
            (
                material_id,
                movement_type,
                quantity,
                stock_before,
                stock_after,
                cost,
                reference,
                observation,
                user
            )
        )

        return cur.lastrowid

    @staticmethod
    def receive_order(
        order_id,
        user_id=None,
        observations=""
    ):
        with get_connection() as conn:
            return (
                RawMaterialPurchaseRepository
                .receive_order_tx(
                    conn,
                    order_id,
                    user_id,
                    observations
                )
            )

    @staticmethod
    def receive_order_tx(
        conn,
        order_id,
        user_id=None,
        observations=""
    ):
        order = (
            RawMaterialPurchaseRepository
            .get_order_tx(
                conn,
                order_id
            )
        )

        if not order:
            raise ValueError(
                "La orden no existe."
            )

        if order["estado"] == "Recibida":
            raise ValueError(
                "La orden ya fue recepcionada."
            )

        cur = conn.execute(
            """
            UPDATE ordenes_compra_mp
            SET
                estado = 'Recibida',
                modificado_en = CURRENT_TIMESTAMP
            WHERE id = ?
            AND estado <> 'Recibida'
            """,
            (order_id,)
        )

        if cur.rowcount != 1:
            raise ValueError(
                "La orden no pudo marcarse "
                "como recibida."
            )

        reception = conn.execute(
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

        return reception.lastrowid

    @staticmethod
    def get_complete_order(order_id):
        with get_connection() as conn:
            order = conn.execute(
                """
                SELECT *
                FROM ordenes_compra_mp
                WHERE id = ?
                """,
                (order_id,)
            ).fetchone()

            if not order:
                return None

            details = conn.execute(
                """
                SELECT *
                FROM detalle_orden_compra_mp
                WHERE orden_id = ?
                ORDER BY id
                """,
                (order_id,)
            ).fetchall()

            provider = conn.execute(
                """
                SELECT nombre
                FROM proveedores
                WHERE id = ?
                """,
                (
                    order["proveedor_id"],
                )
            ).fetchone()

            return {
                "order": dict(order),
                "details": [
                    dict(row)
                    for row in details
                ],
                "provider": (
                    dict(provider)
                    if provider
                    else None
                )
            }