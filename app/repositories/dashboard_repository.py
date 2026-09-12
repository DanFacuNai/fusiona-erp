from app.database import get_connection


class DashboardRepository:

    @staticmethod
    def get_summary():

        with get_connection() as conn:

            return {
                "products": conn.execute(
                    "SELECT COUNT(*) c FROM productos WHERE activo=1"
                ).fetchone()["c"],

                "tasks": conn.execute(
                    "SELECT COUNT(*) c FROM tareas WHERE estado='pendiente'"
                ).fetchone()["c"],

                "clients": conn.execute(
                    "SELECT COUNT(*) c FROM clientes WHERE activo=1"
                ).fetchone()["c"],

                "sales": conn.execute(
                    "SELECT COUNT(*) c FROM ventas"
                ).fetchone()["c"],

                "suspended_sales": conn.execute(
                    "SELECT COUNT(*) c FROM ventas_suspendidas"
               ).fetchone()["c"],

                "tickets": conn.execute(
                    "SELECT COUNT(*) c FROM tickets_emitidos"
                ).fetchone()["c"]
            }

    @staticmethod
    def get_sales_aggregation(period):

        with get_connection() as conn:

            if period == "Diaria":

                rows = conn.execute(
                    """
                    SELECT date(fecha) d,
                           COALESCE(SUM(total),0) s
                    FROM ventas
                    GROUP BY date(fecha)
                    ORDER BY date(fecha) DESC
                    LIMIT 30
                    """
                ).fetchall()

            elif period == "Semanal":

                rows = conn.execute(
                    """
                    SELECT strftime('%Y-%W', fecha) d,
                           COALESCE(SUM(total),0) s
                    FROM ventas
                    GROUP BY strftime('%Y-%W', fecha)
                    ORDER BY d DESC
                    LIMIT 12
                    """
                ).fetchall()

            elif period == "Mensual":

                rows = conn.execute(
                    """
                    SELECT strftime('%Y-%m', fecha) d,
                           COALESCE(SUM(total),0) s
                    FROM ventas
                    GROUP BY strftime('%Y-%m', fecha)
                    ORDER BY d DESC
                    LIMIT 12
                    """
                ).fetchall()

            else:

                rows = conn.execute(
                    """
                    SELECT strftime('%Y', fecha) d,
                           COALESCE(SUM(total),0) s
                    FROM ventas
                    GROUP BY strftime('%Y', fecha)
                    ORDER BY d DESC
                    LIMIT 6
                    """
                ).fetchall()

            return [
                (r["d"], r["s"])
                for r in rows
            ][::-1]

    @staticmethod
    def get_cashflow_recent():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    strftime('%Y-%m', fecha) d,
                    COALESCE(SUM(total),0) ingresos
                FROM ventas
                GROUP BY d
                ORDER BY d DESC
                LIMIT 6
                """
            ).fetchall()

            ventas_map = {
                r["d"]: r["ingresos"]
                for r in rows
            }

            rows2 = conn.execute(
                """
                SELECT
                    strftime('%Y-%m', fecha) d,
                    COALESCE(SUM(importe),0) egresos
                FROM movimientos_caja
                WHERE tipo='egreso'
                GROUP BY d
                ORDER BY d DESC
                LIMIT 6
                """
            ).fetchall()

            egresos_map = {
                r["d"]: r["egresos"]
                for r in rows2
            }

            keys = sorted(
                set(
                    list(ventas_map.keys())
                    + list(egresos_map.keys())
                )
            )

            return [
                (
                    k,
                    ventas_map.get(k, 0),
                    egresos_map.get(k, 0)
                )
                for k in keys
            ]

    @staticmethod
    def get_stock_monetized():

        with get_connection() as conn:

            total = conn.execute(
                """
                SELECT
                    COALESCE(
                        SUM(stock * precio_venta),
                        0
                    ) t
                FROM productos
                WHERE activo=1
                """
            ).fetchone()["t"]

            top = conn.execute(
                """
                SELECT
                    nombre,
                    (stock * precio_venta) v
                FROM productos
                WHERE activo=1
                ORDER BY v DESC
                LIMIT 5
                """
            ).fetchall()

            return (
                total,
                [
                    (
                        r["nombre"],
                        r["v"]
                    )
                    for r in top
                ]
            )