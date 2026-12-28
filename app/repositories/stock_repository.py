from app.database import get_connection


class StockRepository:
    
    @staticmethod
    def cleanup_stock_alerts():

        with get_connection() as conn:

            conn.execute(
                """
                UPDATE stock_alerts
                SET estado='ATENDIDA'
                WHERE tipo IN (
                    'BAJO',
                    'CRITICO',
                    'SIN_STOCK'
                )
                """
            )

    @staticmethod
    def get_stock(product_id):

        with get_connection() as conn:

            row = conn.execute("""
                SELECT stock
                FROM productos
                WHERE id = ?
            """, (product_id,)).fetchone()

            return row["stock"] if row else 0

    @staticmethod
    def update_stock(
        product_id,
        stock
    ):

        with get_connection() as conn:

            conn.execute("""
                UPDATE productos
                SET stock = ?
                WHERE id = ?
            """, (
                stock,
                product_id
            ))

    @staticmethod
    def get_active_alerts():

        with get_connection() as conn:

            rows = conn.execute("""
                SELECT *
                FROM stock_alerts
                WHERE estado='ACTIVA'
                ORDER BY fecha_hora DESC
            """).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_product_detail(product_id):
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
    def get_user_name(user_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT usuario
                FROM usuarios
                WHERE id=?
                """,
                (user_id,)
            ).fetchone()

            return row["usuario"] if row else None

    @staticmethod
    def get_stock_snapshot():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, stock
                FROM productos
                """
            ).fetchall()

            return {
                row["id"]: row["stock"]
                for row in rows
            }

    @staticmethod
    def get_stock_summary(limit=500):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    p.id,
                    p.nombre,
                    p.codigo,
                    p.unidad,
                    p.stock,
                    p.stock_minimo
                FROM productos p
                ORDER BY p.nombre
                LIMIT ?
                """,
                (limit,)
            ).fetchall()

            return [dict(r) for r in rows]
        
    @staticmethod
    def get_alerts(
        active_only=True,
        producto_id=None,
        tipo=None,
        fecha_from=None,
        fecha_to=None
    ):
        sql = """
            SELECT
                a.*,
                p.nombre AS producto_nombre,
                p.codigo
            FROM stock_alerts a
            LEFT JOIN productos p
                ON p.id = a.producto_id
            WHERE 1=1
        """

        params = []

        if active_only:
            sql += " AND a.estado='ACTIVA'"

        if producto_id:
            sql += " AND a.producto_id=?"
            params.append(producto_id)

        if tipo:
            sql += " AND a.tipo=?"
            params.append(tipo)

        if fecha_from:
            sql += " AND DATE(a.fecha_hora) >= DATE(?)"
            params.append(fecha_from)

        if fecha_to:
            sql += " AND DATE(a.fecha_hora) <= DATE(?)"
            params.append(fecha_to)

        sql += " ORDER BY a.fecha_hora DESC"

        with get_connection() as conn:
            rows = conn.execute(
                sql,
                params
            ).fetchall()

            return [
                dict(r)
                for r in rows
            ]

    @staticmethod
    def get_user_names(user_ids):
        with get_connection() as conn:

            result = {}

            for user_id in user_ids:

                row = conn.execute(
                    """
                    SELECT usuario
                    FROM usuarios
                    WHERE id=?
                    """,
                    (user_id,)
                ).fetchone()

                if row:
                    result[user_id] = row["usuario"]

            return result

    @staticmethod
    def create_manual_alert(
        product_id,
        user,
        detail
    ):

        with get_connection() as conn:

            existing = conn.execute(
                """
                SELECT id
                FROM stock_alerts
                WHERE producto_id = ?
                AND tipo = 'MANUAL'
                AND estado='ACTIVA'
                LIMIT 1
                """,
                (product_id,)
            ).fetchone()

            if existing:
                return existing["id"]

            conn.execute(
                """
                UPDATE stock_alerts
                SET estado='ATENDIDA',
                    atendido_en=CURRENT_TIMESTAMP
                WHERE producto_id = ?
                AND estado='ACTIVA'
                AND tipo IN (
                    'BAJO',
                    'CRITICO',
                    'SIN_STOCK'
                )
                """,
                (product_id,)
            )

            cur = conn.execute(
                """
                INSERT INTO stock_alerts(
                    producto_id,
                    tipo,
                    nivel_activador,
                    existencia_actual,
                    usuario_id,
                    detalle
                )
                VALUES(?,?,?,?,?,?)
                """,
                (
                    product_id,
                    "MANUAL",
                    0,
                    0,
                    user["id"],
                    detail
                )
            )

            return cur.lastrowid

        
    @staticmethod
    def save_stock_config(
        producto_id,
        minimo,
        critico,
        punto_reposicion,
        cantidad_recomendada,
        habilitado,
        prioridad
    ):
        with get_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO stock_config(
                    producto_id,
                    stock_minimo,
                    stock_critico,
                    punto_reposicion,
                    cantidad_recomendada,
                    alert_enabled,
                    prioridad,
                    modificado_en
                )
                VALUES(
                    ?,?,?,?,?,?,?,CURRENT_TIMESTAMP
                )
                """,
                (
                    producto_id,
                    minimo,
                    critico,
                    punto_reposicion,
                    cantidad_recomendada,
                    int(habilitado),
                    prioridad
                )
            )
        
    @staticmethod
    def get_stock_config(producto_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM stock_config
                WHERE producto_id=?
                """,
                (producto_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def create_default_stock_config(producto_id):
        cfg = StockRepository.get_stock_config(
            producto_id
        )

        if cfg:
            return cfg

        with get_connection() as conn:
            prod = conn.execute(
                """
                SELECT stock_minimo
                FROM productos
                WHERE id=?
                """,
                (producto_id,)
            ).fetchone()

        minimo = (
            prod["stock_minimo"]
            if prod
            else 0
        )

        StockRepository.save_stock_config(
            producto_id,
            minimo=minimo,
            critico=max(
                0,
                minimo / 2
            ),
            punto_reposicion=minimo * 2,
            cantidad_recomendada=minimo * 3,
            habilitado=1,
            prioridad=1
        )

        return StockRepository.get_stock_config(
            producto_id
        )
    
    @staticmethod
    def get_products_for_alert_evaluation():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    codigo,
                    stock,
                    stock_minimo
                FROM productos
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def create_stock_alert(
        producto_id,
        tipo,
        limite,
        stock_actual,
        usuario_id=None,
        detalle=None
    ):
        with get_connection() as conn:

            # Si ya existe exactamente la misma alerta activa
            existing = conn.execute(
                """
                SELECT id
                FROM stock_alerts
                WHERE producto_id=?
                AND tipo=?
                AND estado='ACTIVA'
                LIMIT 1
                """,
                (
                    producto_id,
                    tipo
                )
            ).fetchone()

            if existing:
                return existing["id"]

            # Cerrar alertas automáticas previas
            # del mismo producto para evitar:
            #
            # BAJO + CRITICO
            # BAJO + SIN_STOCK
            # CRITICO + SIN_STOCK
            #
            conn.execute(
                """
                UPDATE stock_alerts
                SET estado='ATENDIDA',
                    atendido_en=CURRENT_TIMESTAMP
                WHERE producto_id=?
                AND estado='ACTIVA'
                AND tipo IN (
                    'BAJO',
                    'CRITICO',
                    'SIN_STOCK'
                )
                """,
                (
                    producto_id,
                )
            )

            cur = conn.execute(
                """
                INSERT INTO stock_alerts(
                    producto_id,
                    tipo,
                    nivel_activador,
                    existencia_actual,
                    usuario_id,
                    detalle
                )
                VALUES(?,?,?,?,?,?)
                """,
                (
                    producto_id,
                    tipo,
                    limite,
                    stock_actual,
                    usuario_id,
                    detalle
                )
            )

            return cur.lastrowid

    @staticmethod
    def acknowledge_stock_alert(
        alert_id,
        user
    ):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE stock_alerts
                SET estado='ATENDIDA',
                    atendido_por=?,
                    atendido_en=CURRENT_TIMESTAMP
                WHERE id=?
                """,
                (
                    user["id"] if user else None,
                    alert_id
                )
            )

    @staticmethod
    def get_product_stock(producto_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT stock
                FROM productos
                WHERE id=?
                """,
                (producto_id,)
            ).fetchone()

            return row["stock"] if row else None

    @staticmethod
    def mark_alert_attended(alert_id):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE stock_alerts
                SET estado='ATENDIDA'
                WHERE id=?
                """,
                (alert_id,)
            )