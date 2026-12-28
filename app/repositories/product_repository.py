from app.database import get_connection


class ProductRepository:

    @staticmethod
    def get_all():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM productos
                WHERE activo = 1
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
                FROM productos
                WHERE id = ?
                """,
                (product_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def update_stock(product_id, stock):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE productos
                SET stock = ?
                WHERE id = ?
                """,
                (stock, product_id)
            )

    @staticmethod
    def get_units():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT nombre
                FROM unidades
                WHERE activo=1
                ORDER BY nombre
                """
            ).fetchall()

            return [r["nombre"] for r in rows]

    @staticmethod
    def get_by_code(code):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM productos
                WHERE activo=1
                AND codigo=?
                """,
                (code,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def get_by_barcode(barcode):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM productos
                WHERE activo=1
                AND codigo_barras=?
                """,
                (barcode,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def search_similar_name(text):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    nombre,
                    codigo,
                    codigo_barras
                FROM productos
                WHERE activo=1
                AND nombre LIKE ?
                ORDER BY nombre
                LIMIT 5
                """,
                (f"%{text}%",)
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def exists_code(code):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT nombre
                FROM productos
                WHERE activo = 1
                AND codigo = ?
                """,
                (code,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def exists_barcode(barcode):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT nombre
                FROM productos
                WHERE activo = 1
                AND codigo_barras = ?
                """,
                (barcode,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def search_sales_products(
        search_text="",
        warehouse_id=None
    ):

        search_text = search_text.strip()
        pattern = f"%{search_text}%"

        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    unidad,
                    precio_venta,
                    COALESCE(
                    (
                        SELECT sd.cantidad
                        FROM stock_deposito sd
                        WHERE sd.producto_id = productos.id
                        AND (
                            ? IS NULL
                            OR sd.deposito_id = ?
                        )
                        LIMIT 1
                    ),
                    0
                    ) AS stock_deposito,

                    COALESCE(
                    (
                        SELECT SUM(sd2.cantidad)
                        FROM stock_deposito sd2
                        WHERE sd2.producto_id = productos.id
                    ),
                    0
                    ) AS stock_total,
                    codigo,
                    codigo_barras,
                    activo
                FROM productos
                WHERE nombre LIKE ?
                OR COALESCE(descripcion,'') LIKE ?
                OR COALESCE(codigo,'') LIKE ?
                OR COALESCE(codigo_barras,'') LIKE ?
                ORDER BY nombre
                LIMIT 200
                """,
                (
                    warehouse_id,
                    warehouse_id,
                    pattern,
                    pattern,
                    pattern,
                    pattern
                )
            ).fetchall()

        return [dict(r) for r in rows]
    
    @staticmethod
    def search_edit(
        search_text="",
        mode="Todos"
    ):
        if mode == "Activos":
            active_clause = "AND activo=1"
        elif mode == "Inactivos":
            active_clause = "AND activo=0"
        else:
            active_clause = ""

        with get_connection() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    id,
                    nombre,
                    unidad,
                    precio_venta,
                    precio_actualizado_en,
                    stock,
                    codigo,
                    codigo_barras,
                    activo
                FROM productos
                WHERE (
                    nombre LIKE ?
                    OR COALESCE(codigo,'') LIKE ?
                    OR COALESCE(codigo_barras,'') LIKE ?
                    OR unidad LIKE ?
                )
                {active_clause}
                ORDER BY id DESC
                """,
                (
                    f"%{search_text}%",
                    f"%{search_text}%",
                    f"%{search_text}%",
                    f"%{search_text}%"
                )
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_edit_product(product_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM productos
                WHERE id=?
                """,
                (product_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def update_product(
        product_id,
        data
    ):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE productos
                SET
                    codigo=?,
                    codigo_barras=?,
                    nombre=?,
                    unidad=?,
                    precio_compra=?,
                    precio_venta=?,
                    precio_actualizado_en=CURRENT_TIMESTAMP,
                    stock_minimo=?,
                    notas=?
                WHERE id=?
                """,
                (
                    data["codigo"],
                    data["codigo_barras"],
                    data["nombre"],
                    data["unidad"],
                    data["precio_compra"],
                    data["precio_venta"],
                    data["stock_minimo"],
                    data["notas"],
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
                UPDATE productos
                SET activo=?
                WHERE id=?
                """,
                (
                    1 if active else 0,
                    product_id
                )
            )

    @staticmethod
    def is_duplicate_code(
        code,
        product_id
    ):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    id,
                    nombre
                FROM productos
                WHERE codigo=?
                """,
                (code,)
            ).fetchone()

            if row and row["id"] != product_id:
                return dict(row)

            return None

    @staticmethod
    def is_duplicate_barcode(
        barcode,
        product_id
    ):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    id,
                    nombre
                FROM productos
                WHERE codigo_barras=?
                """,
                (barcode,)
            ).fetchone()

            if row and row["id"] != product_id:
                return dict(row)

            return None
        
    @staticmethod
    def search_stock(search_text="", mode="Todos"):
        params = [
            f"%{search_text}%",
            f"%{search_text}%",
            f"%{search_text}%",
            f"%{search_text}%"
        ]

        if mode == "Con stock":
            extra = " AND stock > 0"
        elif mode == "Stock bajo":
            extra = " AND stock > 0 AND stock <= stock_minimo"
        elif mode == "Sin stock":
            extra = " AND stock <= 0"
        else:
            extra = ""

        with get_connection() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    id,
                    nombre,
                    unidad,
                    stock,
                    stock_minimo,
                    codigo,
                    codigo_barras
                FROM productos
                WHERE activo=1
                AND (
                    nombre LIKE ?
                    OR COALESCE(codigo,'') LIKE ?
                    OR COALESCE(codigo_barras,'') LIKE ?
                    OR unidad LIKE ?
                )
                {extra}
                ORDER BY id DESC
                """,
                params
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_stock_product(product_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    nombre,
                    stock,
                    unidad
                FROM productos
                WHERE id=?
                """,
                (product_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def adjust_stock(
        product_id,
        new_stock
    ):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE productos
                SET stock=?
                WHERE id=?
                """,
                (
                    new_stock,
                    product_id
                )
            )

    @staticmethod
    def create(data):
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO productos(
                    codigo,
                    codigo_barras,
                    nombre,
                    descripcion,
                    unidad,
                    precio_compra,
                    precio_venta,
                    stock,
                    stock_minimo,
                    notas
                )
                VALUES(?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    data["codigo"],
                    data["codigo_barras"],
                    data["nombre"],
                    "",
                    data["unidad"],
                    data["precio_compra"],
                    data["precio_venta"],
                    data["stock"],
                    data["stock_minimo"],
                    data["notas"]
                )
            )

            return cur.lastrowid

    @staticmethod
    def create_review_task(
        task_type,
        title,
        description,
        usuario,
        referencia,
        barcode=None
    ):
        with get_connection() as conn:

            if barcode:

                conn.execute(
                    """
                    INSERT INTO tareas(
                        tipo,
                        titulo,
                        descripcion,
                        origen_usuario,
                        codigo_barras,
                        referencia
                    )
                    VALUES(?,?,?,?,?,?)
                    """,
                    (
                        task_type,
                        title,
                        description,
                        usuario,
                        barcode,
                        referencia
                    )
                )

            else:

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
                        task_type,
                        title,
                        description,
                        usuario,
                        referencia
                    )
                )