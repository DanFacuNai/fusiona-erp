from app.database import get_connection
from app.repositories.warehouse_repository import (
    WarehouseRepository
)
from app.services.warehouse_reconciliation_service import (
    WarehouseReconciliationService
)


class PurchaseRepository:

    # ==================================================
    # ORDENES DE COMPRA
    # ==================================================

    @staticmethod
    def next_number():
        return PurchaseRepository.next_purchase_order_number()

    @staticmethod
    def get_all():

        with get_connection() as conn:

            rows = conn.execute("""
                SELECT oc.*,
                       p.nombre AS proveedor_nombre
                FROM ordenes_compra oc
                LEFT JOIN proveedores p
                    ON p.id = oc.proveedor_id
                ORDER BY oc.id DESC
            """).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(order_id):

        with get_connection() as conn:

            row = conn.execute("""
                SELECT *
                FROM ordenes_compra
                WHERE id = ?
            """, (order_id,)).fetchone()

            return dict(row) if row else None

    @staticmethod
    def create_order(data):

        with get_connection() as conn:

            cur = conn.execute("""
                INSERT INTO ordenes_compra (
                    numero,
                    proveedor_id,
                    estado,
                    observaciones,
                    usuario_id,
                    warehouse_id,
                    total
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                    data["numero"],
                    data["proveedor_id"],
                    data.get("estado", "Borrador"),
                    data.get("observaciones", ""),
                    data["usuario_id"],
                    data["warehouse_id"],
                    data.get("total", 0)
                ))

            return cur.lastrowid

    @staticmethod
    def update_order(order_id, data):

        with get_connection() as conn:

            conn.execute("""
                UPDATE ordenes_compra
                SET proveedor_id = ?,
                    observaciones = ?,
                    estado = ?,
                    total = ?,
                    modificado_en = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                data["proveedor_id"],
                data.get("observaciones", ""),
                data["estado"],
                data["total"],
                order_id
            ))

    @staticmethod
    def update_status(order_id, status):

        with get_connection() as conn:

            conn.execute("""
                UPDATE ordenes_compra
                SET estado = ?,
                    modificado_en = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                status,
                order_id
            ))

    @staticmethod
    def update_total(order_id, total):

        with get_connection() as conn:

            conn.execute("""
                UPDATE ordenes_compra
                SET total = ?,
                    modificado_en = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                total,
                order_id
            ))

    @staticmethod
    def delete_order(order_id):

        with get_connection() as conn:

            conn.execute("""
                DELETE FROM detalle_orden_compra
                WHERE orden_id = ?
            """, (order_id,))

            conn.execute("""
                DELETE FROM ordenes_compra
                WHERE id = ?
            """, (order_id,))

    # ==================================================
    # DETALLE ORDEN
    # ==================================================

    @staticmethod
    def get_order_details(order_id):

        with get_connection() as conn:

            rows = conn.execute("""
                SELECT d.*,
                       p.nombre AS producto_nombre
                FROM detalle_orden_compra d
                LEFT JOIN productos p
                    ON p.id = d.producto_id
                WHERE d.orden_id = ?
                ORDER BY d.id
            """, (order_id,)).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def add_detail(order_id, detail):

        with get_connection() as conn:

            cur = conn.execute("""
                INSERT INTO detalle_orden_compra (
                    orden_id,
                    producto_id,
                    descripcion,
                    cantidad,
                    precio_unitario,
                    impuestos,
                    subtotal,
                    total
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                order_id,
                detail.get("producto_id"),
                detail["descripcion"],
                detail["cantidad"],
                detail["precio_unitario"],
                detail.get("impuestos", 0),
                detail["subtotal"],
                detail["total"]
            ))

            return cur.lastrowid

    @staticmethod
    def delete_details(order_id):

        with get_connection() as conn:

            conn.execute("""
                DELETE FROM detalle_orden_compra
                WHERE orden_id = ?
            """, (order_id,))

    # ==================================================
    # RECEPCIONES
    # ==================================================

    @staticmethod
    def get_receptions(order_id):

        with get_connection() as conn:

            rows = conn.execute("""
                SELECT *
                FROM recepciones_compra
                WHERE orden_id = ?
                ORDER BY fecha DESC
            """, (order_id,)).fetchall()

            return [dict(r) for r in rows]

    # ==================================================
    # DETALLE RECEPCION
    # ==================================================


    @staticmethod
    def get_reception_details(reception_id):

        with get_connection() as conn:

            rows = conn.execute("""
                SELECT *
                FROM detalle_recepciones_compra
                WHERE recepcion_id = ?
                ORDER BY id
            """, (reception_id,)).fetchall()

            return [dict(r) for r in rows]

    # ==================================================
    # AUDITORIA DE COMPRAS
    # ==================================================


    @staticmethod
    def get_audit(order_id):

        with get_connection() as conn:

            rows = conn.execute("""
                SELECT *
                FROM auditoria_compras
                WHERE orden_id = ?
                ORDER BY fecha DESC
            """, (order_id,)).fetchall()

            return [dict(r) for r in rows]
        
    @staticmethod
    def get_orders_filtered(query=""):
        parameters = []

        sql = """
            SELECT
                o.id,
                o.numero,
                o.fecha,
                o.estado,
                o.total,
                p.nombre proveedor,
                u.usuario
            FROM ordenes_compra o
            LEFT JOIN proveedores p
                ON p.id=o.proveedor_id
            LEFT JOIN usuarios u
                ON u.id=o.usuario_id
        """

        if query:
            sql += """
                WHERE
                    CAST(o.numero AS TEXT) LIKE ?
                    OR p.nombre LIKE ?
                    OR o.estado LIKE ?
            """
            parameters = [f"%{query}%"] * 3

        sql += """
            ORDER BY o.id DESC
            LIMIT 200
        """

        with get_connection() as conn:
            rows = conn.execute(
                sql,
                parameters
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_complete_order(order_id):
        with get_connection() as conn:

            order = conn.execute(
                """
                SELECT *
                FROM ordenes_compra
                WHERE id=?
                """,
                (order_id,)
            ).fetchone()

            if not order:
                return None

            lines = conn.execute(
                """
                SELECT *
                FROM detalle_orden_compra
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
                "lines": [dict(r) for r in lines],
                "provider":
                    dict(provider)
                    if provider
                    else None
            }

    @staticmethod
    def get_purchase_history(
        provider="",
        state="Todos",
        date_from="",
        date_to="",
        query=""
    ):
        sql = """
            SELECT
                o.id,
                o.numero,
                o.fecha,
                o.estado,
                p.nombre proveedor,
                u.usuario,
                d.descripcion,
                d.cantidad,
                d.precio_unitario,
                d.total
            FROM ordenes_compra o
            LEFT JOIN proveedores p
                ON p.id=o.proveedor_id
            LEFT JOIN usuarios u
                ON u.id=o.usuario_id
            LEFT JOIN detalle_orden_compra d
                ON d.orden_id=o.id
            WHERE 1=1
        """

        params = []

        if provider:
            sql += " AND p.nombre LIKE ?"
            params.append(f"%{provider}%")

        if state != "Todos":
            sql += " AND o.estado=?"
            params.append(state)

        if date_from:
            sql += """
                AND DATE(o.fecha)
                >= DATE(?)
            """
            params.append(date_from)

        if date_to:
            sql += """
                AND DATE(o.fecha)
                <= DATE(?)
            """
            params.append(date_to)

        if query:
            sql += """
                AND (
                    CAST(o.numero AS TEXT) LIKE ?
                    OR p.nombre LIKE ?
                    OR u.usuario LIKE ?
                    OR d.descripcion LIKE ?
                )
            """
            params += [f"%{query}%"] * 4

        sql += """
            ORDER BY o.fecha DESC
            LIMIT 500
        """

        with get_connection() as conn:
            rows = conn.execute(
                sql,
                params
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_price_history(product_id):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    o.numero,
                    o.fecha,
                    d.precio_unitario,
                    d.total
                FROM detalle_orden_compra d
                JOIN ordenes_compra o
                    ON o.id=d.orden_id
                WHERE d.producto_id=?
                ORDER BY o.fecha DESC
                LIMIT 5
                """,
                (product_id,)
            ).fetchall()

            return [dict(r) for r in rows]
        
    @staticmethod
    def get_providers():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    telefono,
                    email,
                    dni_cuit,
                    direccion,
                    observaciones
                FROM proveedores
                WHERE activo=1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_products():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    codigo,
                    codigo_barras
                FROM productos
                WHERE activo=1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]
        
    @staticmethod
    def get_received_quantity(order_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT SUM(cantidad_recibida) recibido
                FROM detalle_orden_compra
                WHERE orden_id=?
                """,
                (order_id,)
            ).fetchone()

            return row["recibido"] if row else 0

    @staticmethod
    def replace_order_details(
        order_id,
        order_lines
    ):
        with get_connection() as conn:

            conn.execute(
                """
                DELETE FROM detalle_orden_compra
                WHERE orden_id=?
                """,
                (order_id,)
            )

            for line in order_lines:

                conn.execute(
                    """
                    INSERT INTO detalle_orden_compra(
                        orden_id,
                        producto_id,
                        descripcion,
                        cantidad,
                        precio_unitario,
                        impuestos,
                        subtotal,
                        total,
                        cantidad_recibida
                    )
                    VALUES(?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        order_id,
                        line["producto_id"],
                        line["descripcion"],
                        line["cantidad"],
                        line["precio_unitario"],
                        line["impuestos"],
                        line["subtotal"],
                        line["total"],
                        line["cantidad_recibida"]
                    )
                )
                
    @staticmethod
    def get_order_status(order_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT estado
                FROM ordenes_compra
                WHERE id=?
                """,
                (order_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def cancel_order(order_id):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE ordenes_compra
                SET estado='Cancelada',
                    modificado_en=CURRENT_TIMESTAMP
                WHERE id=?
                """,
                (order_id,)
            )


    @staticmethod
    def get_remaining_quantity(
        order_id
    ):
        with get_connection() as conn:
            return PurchaseRepository.get_remaining_quantity_tx(
                conn,
                order_id
            )
        
    @staticmethod
    def get_remaining_quantity_tx(
        conn,
        order_id
    ):
        row = conn.execute(
            """
            SELECT
                SUM(cantidad - cantidad_recibida)
                faltante
            FROM detalle_orden_compra
            WHERE orden_id=?
            """,
            (order_id,)
        ).fetchone()

        return row["faltante"] if row else 0
        
    @staticmethod
    def register_purchase_audit(
        user,
        order_id,
        action,
        campo="",
        valor_anterior="",
        valor_nuevo="",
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
                    order_id,
                    user["id"],
                    user["usuario"],
                    action,
                    campo,
                    valor_anterior,
                    valor_nuevo,
                    detalle
                )
            )
            
    @staticmethod
    def create_reception_tx(
        conn,
        order_id,
        user_id,
        reception_type,
        total_received,
        observations=""
    ):
        cur = conn.execute("""
            INSERT INTO recepciones_compra (
                orden_id,
                usuario_id,
                tipo,
                total_recibido,
                observaciones
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            order_id,
            user_id,
            reception_type,
            total_received,
            observations
        ))
        return cur.lastrowid

    @staticmethod
    def update_received_quantity_tx(
        conn,
        detail_id,
        quantity
    ):
        conn.execute(
            """
            UPDATE detalle_orden_compra
            SET cantidad_recibida=?
            WHERE id=?
            """,
            (
                quantity,
                detail_id
            )
        )

    @staticmethod
    def add_reception_detail_tx(
        conn,
        data
    ):
        conn.execute("""
            INSERT INTO detalle_recepciones_compra (
                recepcion_id,
                orden_detalle_id,
                producto_id,
                cantidad_solicitada,
                cantidad_recibida,
                diferencia,
                observaciones,
                precio_unitario
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["recepcion_id"],
            data["orden_detalle_id"],
            data["producto_id"],
            data["cantidad_solicitada"],
            data["cantidad_recibida"],
            data["diferencia"],
            data.get("observaciones", ""),
            data["precio_unitario"]
        ))

    @staticmethod
    def increase_product_stock_tx(
        conn,
        product_id,
        quantity,
        warehouse_id=None,
        reference="",
        user=""
    ):
        if warehouse_id is None:
            warehouse_id = WarehouseRepository.get_main_tx(
                conn
            )["id"]

        WarehouseRepository.increase_stock_tx(
            conn=conn,
            warehouse_id=warehouse_id,
            entity_type="PRODUCT",
            entity_id=product_id,
            quantity=quantity,
            movement_type="RECEPCION_COMPRA",
            reference=reference,
            observation="Ingreso por recepción de compra",
            user=user
        )

    @staticmethod
    def update_reception_total_tx(
        conn,
        reception_id,
        total
    ):
        conn.execute(
            """
            UPDATE recepciones_compra
            SET total_recibido=?
            WHERE id=?
            """,
            (
                total,
                reception_id
            )
        )

    @staticmethod
    def update_status_tx(
        conn,
        order_id,
        status
    ):
        conn.execute("""
            UPDATE ordenes_compra
            SET estado = ?,
                modificado_en = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (
            status,
            order_id
        ))
        
    @staticmethod
    def next_purchase_order_number():

        with get_connection() as conn:

            return conn.execute(
                """
                SELECT COALESCE(MAX(numero),0)+1 AS n
                FROM ordenes_compra
                """
            ).fetchone()["n"]
            
    @staticmethod
    def receive_order_transaction(
        user,
        order_id,
        updates,
        observations=""
    ):
        WarehouseReconciliationService.assert_reconciled()

        with get_connection() as conn:

            try:
                conn.execute("BEGIN IMMEDIATE")
                warehouse = WarehouseRepository.get_main_tx(conn)

                total_received = 0.0

                reception_id = (
                    PurchaseRepository.create_reception_tx(
                        conn,
                        order_id,
                        user["id"],
                        "Recepción",
                        0,
                        observations
                    )
                )

                for line, received in updates:

                    total_received += received

                    new_received = (
                        line["cantidad_recibida"]
                        + received
                    )

                    difference = (
                        line["cantidad"]
                        - new_received
                    )

                    PurchaseRepository.update_received_quantity_tx(
                        conn,
                        line["id"],
                        new_received
                    )

                    PurchaseRepository.add_reception_detail_tx(
                        conn,
                        {
                            "recepcion_id": reception_id,
                            "orden_detalle_id": line["id"],
                            "producto_id": line["producto_id"],
                            "cantidad_solicitada": line["cantidad"],
                            "cantidad_recibida": received,
                            "diferencia": difference,
                            "observaciones": observations,
                            "precio_unitario": line["precio_unitario"]
                        }
                    )

                    if line["producto_id"]:

                        PurchaseRepository.increase_product_stock_tx(
                            conn,
                            line["producto_id"],
                            received,
                            warehouse_id=warehouse["id"],
                            reference=f"OC-{order_id}",
                            user=user.get("usuario", "")
                        )

                PurchaseRepository.update_reception_total_tx(
                    conn,
                    reception_id,
                    total_received
                )

                faltante = (
                    PurchaseRepository.get_remaining_quantity_tx(
                        conn,
                        order_id
                    )
                )

                new_state = (
                    "Completada"
                    if not faltante
                    else "Parcialmente recibida"
                )

                PurchaseRepository.update_status_tx(
                    conn,
                    order_id,
                    new_state
                )

                conn.commit()

                return {
                    "estado": new_state,
                    "recibido": total_received
                }

            except Exception:

                conn.rollback()

                raise
            
    @staticmethod
    def get_provider_summary(provider_id):

        with get_connection() as conn:

            provider = conn.execute(
                """
                SELECT *
                FROM proveedores
                WHERE id=?
                """,
                (provider_id,)
            ).fetchone()

            last_purchase = conn.execute(
                """
                SELECT numero,fecha,total
                FROM ordenes_compra
                WHERE proveedor_id=?
                ORDER BY id DESC
                LIMIT 1
                """,
                (provider_id,)
            ).fetchone()

            recent = conn.execute(
                """
                SELECT
                    o.numero,
                    o.fecha,
                    d.descripcion,
                    d.cantidad,
                    d.total
                FROM ordenes_compra o
                JOIN detalle_orden_compra d
                    ON d.orden_id=o.id
                WHERE o.proveedor_id=?
                ORDER BY o.id DESC
                LIMIT 5
                """,
                (provider_id,)
            ).fetchall()

            return {
                "provider": dict(provider) if provider else None,
                "last_purchase": dict(last_purchase) if last_purchase else None,
                "recent": [dict(r) for r in recent]
            }


    @staticmethod
    def get_reception_data(order_id):

        with get_connection() as conn:

            order = conn.execute(
                """
                SELECT estado
                FROM ordenes_compra
                WHERE id=?
                """,
                (order_id,)
            ).fetchone()

            lines = conn.execute(
                """
                SELECT
                    id,
                    producto_id,
                    descripcion,
                    cantidad,
                    cantidad_recibida,
                    precio_unitario
                FROM detalle_orden_compra
                WHERE orden_id=?
                ORDER BY id
                """,
                (order_id,)
            ).fetchall()

            return {
                "order": dict(order) if order else None,
                "lines": [dict(r) for r in lines]
            }


    @staticmethod
    def get_history_detail(order_id):

        with get_connection() as conn:

            order = conn.execute(
                """
                SELECT *
                FROM ordenes_compra
                WHERE id=?
                """,
                (order_id,)
            ).fetchone()

            if not order:
                return None

            lines = conn.execute(
                """
                SELECT *
                FROM detalle_orden_compra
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

            user = conn.execute(
                """
                SELECT usuario
                FROM usuarios
                WHERE id=?
                """,
                (order["usuario_id"],)
            ).fetchone()

            return {
                "order": dict(order),
                "lines": [dict(r) for r in lines],
                "provider": dict(provider) if provider else None,
                "user": dict(user) if user else None
            }