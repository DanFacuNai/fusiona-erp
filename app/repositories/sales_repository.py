from app.database import get_connection
from app.utils.formatters import format_money
from app.repositories.warehouse_repository import (
    WarehouseRepository
)
from app.services.warehouse_reconciliation_service import (
    WarehouseReconciliationService
)

class SalesRepository:

    @staticmethod
    def next_number():
        return SalesRepository.next_sale_number()

    @staticmethod
    def get_sale(sale_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    v.*,
                    d.codigo AS warehouse_codigo,
                    d.nombre AS warehouse_nombre
                FROM ventas v
                LEFT JOIN depositos d
                    ON d.id = v.warehouse_id
                WHERE v.id = ?
                """,
                (sale_id,)
            ).fetchone()


            return dict(row) if row else None

    @staticmethod
    def get_recent_sales(limit=50):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM ventas
                ORDER BY fecha DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_ticket_data(numero):
        with get_connection() as conn:

            sale_row = conn.execute(
                """
                SELECT *
                FROM ventas
                WHERE numero=?
                """,
                (numero,)
            ).fetchone()

            if not sale_row:
                return None

            item_rows = conn.execute(
                """
                SELECT
                    descripcion,
                    cantidad,
                    unidad,
                    precio_unitario,
                    subtotal
                FROM detalle_ventas
                WHERE venta_id=?
                ORDER BY id
                """,
                (sale_row["id"],)
            ).fetchall()

            return {
                "sale": dict(sale_row),
                "items": [
                    dict(row)
                    for row in item_rows
                ]
            }

    @staticmethod
    def create_sale(data):
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO ventas(
                    numero,
                    usuario_id,
                    cliente_id,
                    total,
                    forma_pago
                )
                VALUES(?,?,?,?,?)
                """,
                (
                    data["numero"],
                    data["usuario_id"],
                    data["cliente_id"],
                    data["total"],
                    data["forma_pago"]
                )
            )

            return cur.lastrowid

    @staticmethod
    def add_detail(
        sale_id,
        detail
    ):
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO detalle_ventas(
                    venta_id,
                    producto_id,
                    descripcion,
                    cantidad,
                    unidad,
                    precio_unitario,
                    subtotal
                )
                VALUES(?,?,?,?,?,?,?)
                """,
                (
                    sale_id,
                    detail["producto_id"],
                    detail["descripcion"],
                    detail["cantidad"],
                    detail["unidad"],
                    detail["precio_unitario"],
                    detail["subtotal"]
                )
            )
            
    @staticmethod
    def mark_non_fiscal_ticket(
        numero,
        terminal
    ):
        with get_connection() as conn:
            cursor = conn.execute(
                """
                UPDATE tickets_emitidos
                SET tipo='no_fiscal',
                    impreso=1,
                    fecha_impresion=CURRENT_TIMESTAMP,
                    terminal=?
                WHERE numero_venta=?
                """,
                (
                    terminal,
                    numero
                )
            )
            if cursor.rowcount == 0:
                sale = conn.execute(
                    "SELECT id FROM ventas WHERE numero=?",
                    (numero,)
                ).fetchone()
                if sale:
                    conn.execute(
                        """
                        INSERT INTO tickets_emitidos(
                            venta_id,
                            numero_venta,
                            tipo,
                            impreso,
                            fecha_impresion,
                            terminal
                        )
                        VALUES(?, ?, 'no_fiscal', 1, CURRENT_TIMESTAMP, ?)
                        """,
                        (
                            sale["id"],
                            numero,
                            terminal
                        )
                    )

    @staticmethod
    def set_non_fiscal_ticket_type(numero):
        with get_connection() as conn:
            cursor = conn.execute(
                """
                UPDATE tickets_emitidos
                SET tipo='no_fiscal'
                WHERE numero_venta=?
                """,
                (numero,)
            )
            if cursor.rowcount == 0:
                sale = conn.execute(
                    "SELECT id FROM ventas WHERE numero=?",
                    (numero,)
                ).fetchone()
                if sale:
                    conn.execute(
                        """
                        INSERT INTO tickets_emitidos(
                            venta_id,
                            numero_venta,
                            tipo,
                            impreso,
                            terminal
                        )
                        VALUES(?, ?, 'no_fiscal', 0, '')
                        """,
                        (
                            sale["id"],
                            numero
                        )
                    )

    @staticmethod
    def mark_fiscal_pending(
        numero,
        user
    ):
        with get_connection() as conn:

            sale = conn.execute(
                """
                SELECT id
                FROM ventas
                WHERE numero=?
                """,
                (numero,)
            ).fetchone()

            if not sale:
                return False

            conn.execute(
                """
                UPDATE ventas
                SET estado_facturacion='pendiente_fiscal'
                WHERE id=?
                """,
                (sale["id"],)
            )

            conn.execute(
                """
                UPDATE tickets_emitidos
                SET tipo='fiscal_pendiente'
                WHERE numero_venta=?
                """,
                (numero,)
            )

            conn.execute(
                """
                INSERT INTO tareas(
                    tipo,
                    titulo,
                    descripcion,
                    origen_usuario,
                    referencia
                )
                VALUES(?,?,?,?,?)
                """,
                (
                    "facturacion_pendiente",
                    "Emitir comprobante fiscal",
                    f"Venta N° {numero}",
                    user["usuario"],
                    str(sale["id"])
                )
            )

            return True

    @staticmethod
    def get_ticket_history(
        is_owner=False
    ):
        with get_connection() as conn:

            query = """
                SELECT
                    id,
                    numero_venta,
                    tipo,
                    impreso,
                    fecha_creacion,
                    fecha_impresion,
                    terminal
                FROM tickets_emitidos
                ORDER BY id DESC
            """

            if not is_owner:
                query += " LIMIT 5"

            rows = conn.execute(
                query
            ).fetchall()

            return [
                dict(row)
                for row in rows
            ]

    @staticmethod
    def reprint_ticket(
        ticket_id,
        terminal
    ):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE tickets_emitidos
                SET tipo='no_fiscal',
                    impreso=1,
                    fecha_impresion=CURRENT_TIMESTAMP,
                    terminal=?
                WHERE id=?
                """,
                (
                    terminal,
                    ticket_id
                )
            )
            
    @staticmethod
    def save_suspended_sale(
        user_id,
        session
    ):
        import json

        payload = json.dumps(
            session["cart"],
            ensure_ascii=False
        )

        with get_connection() as conn:

            if session.get("db_id"):

                conn.execute(
                    """
                    UPDATE ventas_suspendidas
                    SET
                        cliente_nombre=?,
                        carrito_json=?
                    WHERE id=?
                    """,
                    (
                        session.get("client"),
                        payload,
                        session["db_id"]
                    )
                )

                return session["db_id"]

            cur = conn.execute(
                """
                INSERT INTO ventas_suspendidas(
                    usuario_id,
                    cliente_nombre,
                    carrito_json
                )
                VALUES(?,?,?)
                """,
                (
                    user_id,
                    session.get("client"),
                    payload
                )
            )

            return cur.lastrowid


    @staticmethod
    def delete_suspended_sale(
        suspended_id
    ):
        with get_connection() as conn:

            conn.execute(
                """
                DELETE FROM ventas_suspendidas
                WHERE id=?
                """,
                (
                    suspended_id,
                )
            )


    @staticmethod
    def load_suspended_sales(
        user_id
    ):
        import json

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    id,
                    cliente_nombre,
                    carrito_json
                FROM ventas_suspendidas
                WHERE usuario_id=?
                ORDER BY id
                """,
                (
                    user_id,
                )
            ).fetchall()

        result = []

        for row in rows:

            try:
                cart = json.loads(
                    row["carrito_json"]
                )
            except Exception:
                cart = []

            result.append(
                {
                    "id": row["id"],
                    "client": row["cliente_nombre"],
                    "cart": cart
                }
            )

        return result
    
    @staticmethod
    def get_product_stock(
        product_id
    ):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT stock
                FROM productos
                WHERE id=?
                """,
                (product_id,)
            ).fetchone()

            return row["stock"] if row else None


    @staticmethod
    def create_sale_record(
        conn,
        numero,
        usuario_id,
        cliente_id,
        total,
        medio,
        warehouse_id
    ):
        cur = conn.execute(
            """
            INSERT INTO ventas(
                numero,
                usuario_id,
                cliente_id,
                total,
                forma_pago,
                estado,
                estado_facturacion,
                warehouse_id
            )
            VALUES(?,?,?,?,?,?,?,?)
            """,
            (
                numero,
                usuario_id,
                cliente_id,
                total,
                medio,
                "finalizada",
                "sin_facturar",
                warehouse_id
            )
        )
        return cur.lastrowid


    @staticmethod
    def create_sale_detail(
        conn,
        venta_id,
        item
    ):

        cur = conn.execute(
            """
            INSERT INTO detalle_ventas(
                venta_id,
                producto_id,
                descripcion,
                cantidad,
                unidad,
                precio_unitario,
                subtotal,
                temporal,
                codigo_barras
            )
            VALUES(?,?,?,?,?,?,?,?,?)
            """,
            (
                venta_id,
                item["producto_id"],
                item["descripcion"],
                item["cantidad"],
                item["unidad"],
                item["precio_unitario"],
                item["subtotal"],
                item["temporal"],
                item["codigo_barras"]
            )
        )

        return cur.lastrowid


    @staticmethod
    def update_product_stock(
        conn,
        product_id,
        quantity,
        reference="",
        user="",
        warehouse_id=None
    ):
        if warehouse_id is None:
            warehouse_id = WarehouseRepository.get_main_tx(
                conn
            )["id"]

        WarehouseRepository.decrease_stock_tx(
            conn=conn,
            warehouse_id=warehouse_id,
            entity_type="PRODUCT",
            entity_id=product_id,
            quantity=quantity,
            movement_type="VENTA",
            reference=reference,
            observation="Salida por venta",
            user=user
        )


    @staticmethod
    def create_pending_product_task(
        conn,
        venta_id,
        item,
        user
    ):
        conn.execute(
            """
            INSERT INTO tareas(
                tipo,
                titulo,
                descripcion,
                origen_usuario,
                referencia,
                codigo_barras
            )
            VALUES(?,?,?,?,?,?)
            """,
            (
                "producto_pendiente",
                "Agregar producto manual al stock",
                item["descripcion"],
                user["usuario"],
                str(venta_id),
                item["codigo_barras"]
            )
        )


    @staticmethod
    def create_payment(
        conn,
        venta_id,
        payment
    ):
        conn.execute(
            """
            INSERT INTO pagos_venta(
                venta_id,
                medio,
                importe,
                referencia,
                banco_billetera,
                nombre_pagador,
                documento_pagador,
                posnet,
                ultimos4,
                cupon_lote,
                comprobante_pendiente
            )
            VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                venta_id,
                payment.get("medio"),
                payment.get("importe"),
                payment.get("referencia"),
                payment.get("banco"),
                payment.get("pagador"),
                payment.get("documento"),
                payment.get("posnet"),
                payment.get("ultimos4"),
                payment.get("cupon_lote"),
                payment.get("comprobante_pendiente", 0)
            )
        )


    @staticmethod
    def create_cash_movement(
        conn,
        caja_id,
        usuario_id,
        numero,
        medio,
        importe_cobrado
    ):
        conn.execute(
            """
            INSERT INTO movimientos_caja(
                caja_id,
                usuario_id,
                tipo,
                concepto,
                medio,
                importe
            )
            VALUES(?,?,?,?,?,?)
            """,
            (
                caja_id,
                usuario_id,
                "ingreso",
                f"Venta {numero}",
                medio,
                importe_cobrado
            )
        )


    @staticmethod
    def create_ticket(
        conn,
        venta_id,
        numero,
        terminal,
        usuario_id,
        total
    ):
        conn.execute(
            """
            INSERT INTO tickets_emitidos(
                venta_id,
                numero_venta,
                tipo,
                impreso,
                terminal,
                usuario_id,
                contenido
            )
            VALUES(?,?,?,?,?,?,?)
            """,
            (
                venta_id,
                numero,
                "sin_definir",
                0,
                terminal,
                usuario_id,
                f"Venta N° {numero} | Total {format_money(total)}"
            )
        )
        
    @staticmethod
    def next_sale_number():

        with get_connection() as conn:

            return conn.execute(
                """
                SELECT COALESCE(MAX(numero),0)+1 AS n
                FROM ventas
                """
            ).fetchone()["n"]    
            
    @staticmethod
    def save_sale_transaction(
        numero,
        user,
        client_id,
        cart,
        payments,
        medio,
        total,
        caja,
        terminal_nombre,
        warehouse_id
    ):
        WarehouseReconciliationService.assert_reconciled()

        with get_connection() as conn:

            try:
                conn.execute("BEGIN IMMEDIATE")
                warehouse = WarehouseRepository.get_by_id(
                    warehouse_id
                )

                if not warehouse:
                    raise ValueError(
                        "Depósito no encontrado."
                    )


                requested_stock = {}

                for item in cart:

                    product_id = item["producto_id"]

                    if product_id:

                        requested_stock[product_id] = (
                            requested_stock.get(
                                product_id,
                                0
                            )
                            + item["cantidad"]
                        )

                for product_id, quantity in requested_stock.items():

                    stock_record = (
                        WarehouseRepository._get_stock_record_tx(
                            conn,
                            warehouse["id"],
                            "PRODUCT",
                            product_id
                        )
                    )
                    stock = (
                        float(stock_record["cantidad"])
                        if stock_record
                        else 0.0
                    )

                    if quantity > stock:

                        raise ValueError(
                            "No hay stock suficiente en "
                            f"{warehouse['nombre']} para la venta."
                        )

                venta_id = (
                    SalesRepository.create_sale_record(
                        conn,
                        numero,
                        user["id"],
                        client_id,
                        total,
                        medio,
                        warehouse_id
                    )
                )

                from app.repositories.lot_repository import (
                    LotRepository
                )

                for item in cart:

                    detail_id = (
                        SalesRepository.create_sale_detail(
                            conn,
                            venta_id,
                            item
                        )
                    )

                    if item["producto_id"]:

                        SalesRepository.update_product_stock(
                            conn,
                            item["producto_id"],
                            item["cantidad"],
                            reference=f"VENTA-{venta_id}",
                            user=user["usuario"],
                            warehouse_id=warehouse["id"]
                        )

                        lot = (
                            LotRepository.get_available_lot(
                                item["producto_id"]
                            )
                        )

                        if lot:

                            LotRepository.consume_stock(
                                conn,
                                lot["id"],
                                item["cantidad"]
                            )

                            LotRepository.register_sale_traceability(
                                conn=conn,
                                lot_id=lot["id"],
                                venta_id=venta_id,
                                detalle_venta_id=detail_id,
                                cliente_id=client_id,
                                cantidad=item["cantidad"]
                            )

                            LotRepository.register_movement(
                                conn,
                                lot["id"],
                                "VENTA",
                                item["cantidad"],
                                reference=f"VENTA-{venta_id}",
                                observation="Consumo por venta",
                                user=user["usuario"]
                            )

                    else:

                        SalesRepository.create_pending_product_task(
                            conn,
                            venta_id,
                            item,
                            user
                        )

                for payment in payments:

                    SalesRepository.create_payment(
                        conn,
                        venta_id,
                        payment
                    )

                importe_cobrado = sum(
                    p.get("importe", 0)
                    for p in payments
                )

                SalesRepository.create_cash_movement(
                    conn,
                    caja["id"],
                    user["id"],
                    numero,
                    medio,
                    importe_cobrado
                )

                SalesRepository.create_ticket(
                    conn,
                    venta_id,
                    numero,
                    terminal_nombre,
                    user["id"],
                    total
                )

                conn.commit()

                return venta_id

            except Exception:

                conn.rollback()

                raise
                
    @staticmethod
    def search_history(text):

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    v.id,
                    v.numero,
                    v.fecha,
                    v.total,
                    v.forma_pago,
                    v.estado,
                    v.warehouse_id,
                    d.codigo AS warehouse_codigo,
                    d.nombre AS warehouse_nombre,
                    u.usuario,
                    u.nombre usuario_nombre
                FROM ventas v
                LEFT JOIN usuarios u
                    ON u.id = v.usuario_id
                LEFT JOIN depositos d
                    ON d.id = v.warehouse_id
                WHERE
                    CAST(v.numero AS TEXT) LIKE ?
                    OR COALESCE(u.usuario,'') LIKE ?
                    OR COALESCE(v.forma_pago,'') LIKE ?
                ORDER BY v.id DESC
                """,
                (
                    f"%{text}%",
                    f"%{text}%",
                    f"%{text}%"
                )
            ).fetchall()

            return [
                dict(r)
                for r in rows
            ]


    @staticmethod
    def get_sale_items(sale_id):

        with get_connection() as conn:

            return conn.execute(
                """
                SELECT
                    id,
                    producto_id,
                    descripcion,
                    cantidad,
                    unidad,
                    precio_unitario,
                    subtotal,
                    codigo_barras,
                    temporal
                FROM detalle_ventas
                WHERE venta_id=?
                ORDER BY id
                """,
                (sale_id,)
            ).fetchall()

    @staticmethod
    def adjust_sale_item(detail_id, new_quantity, reason="Ajuste manual desde historial"):
        with get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            sale = conn.execute(
                """
                SELECT
                    warehouse_id
                FROM ventas
                WHERE id = (
                    SELECT venta_id
                    FROM detalle_ventas
                    WHERE id = ?
                )
                """,
                (detail_id,)
            ).fetchone()

            if (
                not sale
                or
                sale["warehouse_id"] is None
            ):
                raise ValueError(
                    "La venta no posee depósito asociado."
                )

            warehouse = (
                WarehouseRepository
                ._get_warehouse_tx(
                    conn,
                    sale["warehouse_id"]
                )
            )

            if not warehouse:
                raise ValueError(
                    "Depósito de la venta inexistente."
                )
            detail = conn.execute(
                """
                SELECT
                    d.*,
                    v.id as sale_id,
                    v.total as sale_total
                FROM detalle_ventas d
                JOIN ventas v ON v.id = d.venta_id
                WHERE d.id = ?
                """,
                (detail_id,)
            ).fetchone()

            if not detail:
                raise ValueError("No existe la línea de venta seleccionada")

            old_quantity = float(detail["cantidad"])
            new_quantity = float(new_quantity)

            if new_quantity < 0:
                raise ValueError("La cantidad no puede ser negativa")

            delta = old_quantity - new_quantity

            if detail["producto_id"]:
                if delta > 0:
                    WarehouseRepository.increase_stock_tx(
                        conn=conn,
                        warehouse_id=warehouse["id"],
                        entity_type="PRODUCT",
                        entity_id=detail["producto_id"],
                        quantity=delta,
                        movement_type="AJUSTE_VENTA_ENTRADA",
                        reference=f"VENTA-{detail['sale_id']}",
                        observation=reason,
                        user="Sistema"
                    )
                elif delta < 0:
                    WarehouseRepository.decrease_stock_tx(
                        conn=conn,
                        warehouse_id=warehouse["id"],
                        entity_type="PRODUCT",
                        entity_id=detail["producto_id"],
                        quantity=-delta,
                        movement_type="AJUSTE_VENTA_SALIDA",
                        reference=f"VENTA-{detail['sale_id']}",
                        observation=reason,
                        user="Sistema"
                    )

                trace_rows = conn.execute(
                    """
                    SELECT lote_id, cantidad
                    FROM trazabilidad_ventas
                    WHERE detalle_venta_id = ?
                    """,
                    (detail_id,)
                ).fetchall()

                for trace in trace_rows:
                    if delta > 0:
                        conn.execute(
                            """
                            UPDATE lotes
                            SET stock_disponible = stock_disponible + ?
                            WHERE id = ?
                            """,
                            (delta, trace["lote_id"])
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
                                trace["lote_id"],
                                "AJUSTE_VENTA",
                                delta,
                                f"VENTA-{detail['sale_id']}",
                                reason,
                                "Sistema"
                            )
                        )
                    elif delta < 0:
                        conn.execute(
                            """
                            UPDATE lotes
                            SET stock_disponible = stock_disponible - ?
                            WHERE id = ?
                            """,
                            (-delta, trace["lote_id"])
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
                                trace["lote_id"],
                                "AJUSTE_VENTA",
                                -delta,
                                f"VENTA-{detail['sale_id']}",
                                reason,
                                "Sistema"
                            )
                        )

            if new_quantity == 0:
                conn.execute(
                    """
                    DELETE FROM trazabilidad_ventas
                    WHERE detalle_venta_id = ?
                    """,
                    (detail_id,)
                )
                conn.execute(
                    """
                    DELETE FROM detalle_ventas
                    WHERE id = ?
                    """,
                    (detail_id,)
                )
            else:
                new_subtotal = float(detail["precio_unitario"]) * new_quantity
                conn.execute(
                    """
                    UPDATE detalle_ventas
                    SET cantidad = ?, subtotal = ?
                    WHERE id = ?
                    """,
                    (new_quantity, new_subtotal, detail_id)
                )

                trace_rows = conn.execute(
                    """
                    SELECT lote_id, cantidad
                    FROM trazabilidad_ventas
                    WHERE detalle_venta_id = ?
                    """,
                    (detail_id,)
                ).fetchall()

                if trace_rows:
                    total_trace = sum(float(r["cantidad"]) for r in trace_rows)
                    if total_trace != new_quantity:
                        for trace in trace_rows:
                            conn.execute(
                                """
                                UPDATE trazabilidad_ventas
                                SET cantidad = ?
                                WHERE lote_id = ? AND detalle_venta_id = ?
                                """,
                                (new_quantity, trace["lote_id"], detail_id)
                            )
                            break

            remaining_total = conn.execute(
                """
                SELECT COALESCE(SUM(subtotal),0) AS total
                FROM detalle_ventas
                WHERE venta_id = ?
                """,
                (detail["sale_id"],)
            ).fetchone()["total"]

            conn.execute(
                """
                UPDATE ventas
                SET total = ?
                WHERE id = ?
                """,
                (remaining_total, detail["sale_id"])
            )

            conn.commit()
            return True

    @staticmethod
    def cancel_sale_and_restock(sale_id, reason="Anulación manual desde historial"):
        with get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            sale = conn.execute(
                """
                SELECT
                    id,
                    warehouse_id
                FROM ventas
                WHERE id = ?
                """,
                (sale_id,)
            ).fetchone()

            if not sale:
                raise ValueError(
                    "La venta no existe."
                )

            if sale["warehouse_id"] is None:
                raise ValueError(
                    "La venta no posee depósito asociado."
                )

            warehouse = (
                WarehouseRepository
                ._get_warehouse_tx(
                    conn,
                    sale["warehouse_id"]
                )
            )

            if not warehouse:
                raise ValueError(
                    "Depósito origen inexistente."
                )
            items = conn.execute(
                """
                SELECT
                    d.id,
                    d.producto_id,
                    d.descripcion,
                    d.cantidad,
                    d.unidad,
                    d.precio_unitario,
                    d.subtotal
                FROM detalle_ventas d
                WHERE d.venta_id = ?
                ORDER BY d.id
                """,
                (sale_id,)
            ).fetchall()

            for item in items:
                if item["producto_id"]:
                    WarehouseRepository.increase_stock_tx(
                        conn=conn,
                        warehouse_id=warehouse["id"],
                        entity_type="PRODUCT",
                        entity_id=item["producto_id"],
                        quantity=item["cantidad"],
                        movement_type="ANULACION_VENTA",
                        reference=f"VENTA-{sale_id}",
                        observation=reason,
                        user="Sistema"
                    )

                    trace_rows = conn.execute(
                        """
                        SELECT lote_id, cantidad
                        FROM trazabilidad_ventas
                        WHERE detalle_venta_id = ?
                        """,
                        (item["id"],)
                    ).fetchall()

                    for trace in trace_rows:
                        conn.execute(
                            """
                            UPDATE lotes
                            SET stock_disponible = stock_disponible + ?
                            WHERE id = ?
                            """,
                            (trace["cantidad"], trace["lote_id"])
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
                                trace["lote_id"],
                                "DEVOLUCION_VENTA",
                                trace["cantidad"],
                                f"VENTA-{sale_id}",
                                reason,
                                "Sistema"
                            )
                        )

                    conn.execute(
                        """
                        DELETE FROM trazabilidad_ventas
                        WHERE detalle_venta_id = ?
                        """,
                        (item["id"],)
                    )

            conn.execute(
                """
                UPDATE ventas
                SET estado = 'anulada'
                WHERE id = ?
                """,
                (sale_id,)
            )

            conn.execute(
                """
                DELETE FROM pagos_venta
                WHERE venta_id = ?
                """,
                (sale_id,)
            )

            conn.execute(
                """
                DELETE FROM tickets_emitidos
                WHERE venta_id = ?
                """,
                (sale_id,)
            )

            conn.execute(
                """
                DELETE FROM detalle_ventas
                WHERE venta_id = ?
                """,
                (sale_id,)
            )

            conn.commit()
            return True


    @staticmethod
    def get_sale_payments(sale_id):

        with get_connection() as conn:

            return conn.execute(
                """
                SELECT
                    medio,
                    importe,
                    referencia,
                    banco_billetera,
                    nombre_pagador
                FROM pagos_venta
                WHERE venta_id=?
                ORDER BY id
                """,
                (sale_id,)
            ).fetchall()