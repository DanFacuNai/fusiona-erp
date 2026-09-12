from app.database import get_connection

class SalesRepository:

    @staticmethod
    def next_number():
        return SalesRepository.next_sale_number()

    @staticmethod
    def get_sale(sale_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM ventas
                WHERE id = ?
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
            conn.execute(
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
                SET impreso=1,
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
        medio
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
                estado_facturacion
            )
            VALUES(?,?,?,?,?,?,?)
            """,
            (
                numero,
                usuario_id,
                cliente_id,
                total,
                medio,
                "finalizada",
                "sin_facturar"
            )
        )

        return cur.lastrowid


    @staticmethod
    def create_sale_detail(
        conn,
        venta_id,
        item
    ):
        conn.execute(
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


    @staticmethod
    def update_product_stock(
        conn,
        product_id,
        quantity
    ):
        conn.execute(
            """
            UPDATE productos
            SET stock = stock - ?
            WHERE id = ?
            """,
            (
                quantity,
                product_id
            )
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
        total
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
                total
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
                f"Venta N° {numero} | Total ${total:.2f}"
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
        terminal_nombre
    ):

        with get_connection() as conn:

            try:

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

                    stock = SalesRepository.get_product_stock(
                        product_id
                    )

                    if stock is None or quantity > stock:

                        raise ValueError(
                            "No hay stock suficiente para la venta."
                        )

                venta_id = (
                    SalesRepository.create_sale_record(
                        conn,
                        numero,
                        user["id"],
                        client_id,
                        total,
                        medio
                    )
                )

                for item in cart:

                    SalesRepository.create_sale_detail(
                        conn,
                        venta_id,
                        item
                    )

                    if item["producto_id"]:

                        SalesRepository.update_product_stock(
                            conn,
                            item["producto_id"],
                            item["cantidad"]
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

                SalesRepository.create_cash_movement(
                    conn,
                    caja["id"],
                    user["id"],
                    numero,
                    medio,
                    total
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

            return conn.execute(
                """
                SELECT
                    v.id,
                    v.numero,
                    v.fecha,
                    v.total,
                    v.forma_pago,
                    u.usuario,
                    u.nombre usuario_nombre
                FROM ventas v
                LEFT JOIN usuarios u
                    ON u.id=v.usuario_id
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


    @staticmethod
    def get_sale_items(sale_id):

        with get_connection() as conn:

            return conn.execute(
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
                (sale_id,)
            ).fetchall()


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