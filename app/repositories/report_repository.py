from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from app.database import get_connection


class ReportRepository:

    @staticmethod
    def build_export_filename():
        now = datetime.now()
        return f"FUSIONAERP_Reportes_{now.strftime('%Y%m%d_%H%M')}"

    @staticmethod
    def get_dashboard_summary(start_date=None, end_date=None):
        with get_connection() as conn:
            def build_where(date_field, start_dt=None, end_dt=None):
                clauses = []
                params = []

                if start_dt:
                    clauses.append(f"date({date_field}) >= date(?)")
                    params.append(start_dt)
                if end_dt:
                    clauses.append(f"date({date_field}) <= date(?)")
                    params.append(end_dt)

                if not clauses:
                    clauses.append(
                        f"date({date_field}) BETWEEN date('now', 'start of month') AND date('now', 'start of month', '+1 month', '-1 day')"
                    )

                return " WHERE " + " AND ".join(clauses), tuple(params)

            sales_where, sales_params = build_where("fecha", start_date, end_date)
            purchases_where, purchases_params = build_where("fecha", start_date, end_date)
            production_where, production_params = build_where("fecha_creacion", start_date, end_date)

            sales = conn.execute(
                f"""
                SELECT
                    COALESCE(SUM(total), 0) AS total,
                    COUNT(*) AS cantidad
                FROM ventas
                {sales_where}
                """,
                sales_params,
            ).fetchone()

            purchases = conn.execute(
                f"""
                SELECT
                    COALESCE(SUM(total), 0) AS total,
                    COUNT(*) AS cantidad
                FROM ordenes_compra
                {purchases_where}
                """,
                purchases_params,
            ).fetchone()

            production = conn.execute(
                f"""
                SELECT
                    COALESCE(SUM(cantidad), 0) AS cantidad,
                    COUNT(*) AS ordenes
                FROM ordenes_produccion
                {production_where}
                """,
                production_params,
            ).fetchone()

            stock = conn.execute(
                """
                SELECT
                    COALESCE(SUM(stock * precio_venta), 0) AS valor,
                    COALESCE(SUM(stock), 0) AS unidades
                FROM productos
                WHERE activo = 1
                """
            ).fetchone()

            lots = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN estado_calidad = 'APROBADO' THEN 1 ELSE 0 END) AS aprobados,
                    SUM(CASE WHEN estado_calidad = 'PENDIENTE' THEN 1 ELSE 0 END) AS pendientes,
                    SUM(CASE WHEN estado_calidad = 'SCRAP' THEN 1 ELSE 0 END) AS scrap
                FROM lotes
                """
            ).fetchone()

            traceability = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM trazabilidad_ventas
                """
            ).fetchone()

            inventory_alerts = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM stock_alerts
                WHERE estado = 'ACTIVA'
                """
            ).fetchone()

            low_stock = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM productos
                WHERE activo = 1
                  AND stock <= stock_minimo
                  AND stock_minimo > 0
                """
            ).fetchone()

            sales_movement = conn.execute(
                """
                SELECT
                    strftime('%Y-%m', fecha) AS periodo,
                    COALESCE(SUM(total), 0) AS total
                FROM ventas
                WHERE fecha >= date('now', '-5 months', 'start of month')
                GROUP BY strftime('%Y-%m', fecha)
                ORDER BY periodo ASC
                """
            ).fetchall()

            purchase_movement = conn.execute(
                """
                SELECT
                    strftime('%Y-%m', fecha) AS periodo,
                    COALESCE(SUM(total), 0) AS total
                FROM ordenes_compra
                WHERE fecha >= date('now', '-5 months', 'start of month')
                GROUP BY strftime('%Y-%m', fecha)
                ORDER BY periodo ASC
                """
            ).fetchall()

            return {
                "ventas_mes": float(sales["total"] or 0),
                "ventas_cantidad": int(sales["cantidad"] or 0),
                "compras_mes": float(purchases["total"] or 0),
                "compras_cantidad": int(purchases["cantidad"] or 0),
                "valor_stock": float(stock["valor"] or 0),
                "unidades_stock": float(stock["unidades"] or 0),
                "produccion_mes": float(production["cantidad"] or 0),
                "ordenes_produccion": int(production["ordenes"] or 0),
                "lotes_total": int(lots["total"] or 0),
                "lotes_aprobados": int(lots["aprobados"] or 0),
                "lotes_pendientes": int(lots["pendientes"] or 0),
                "lotes_scrap": int(lots["scrap"] or 0),
                "trazabilidad_registros": int(traceability["total"] or 0),
                "alertas_stock_activas": int(inventory_alerts["total"] or 0),
                "productos_bajo_stock": int(low_stock["total"] or 0),
                "ventas_ultimos_meses": [
                    (row["periodo"], float(row["total"] or 0))
                    for row in sales_movement
                ],
                "compras_ultimos_meses": [
                    (row["periodo"], float(row["total"] or 0))
                    for row in purchase_movement
                ],
            }

    @staticmethod
    def get_sales_report(start_date=None, end_date=None, forma_pago=None):
        with get_connection() as conn:
            clauses = []
            params = []

            if start_date:
                clauses.append("date(v.fecha) >= date(?)")
                params.append(start_date)
            if end_date:
                clauses.append("date(v.fecha) <= date(?)")
                params.append(end_date)
            if forma_pago:
                clauses.append("v.forma_pago = ?")
                params.append(forma_pago)

            where_sql = ""
            if clauses:
                where_sql = " WHERE " + " AND ".join(clauses)

            rows = conn.execute(
                f"""
                SELECT
                    v.id,
                    v.numero,
                    v.fecha,
                    v.total,
                    v.forma_pago,
                    v.estado,
                    v.estado_facturacion,
                    c.nombre AS cliente,
                    u.nombre AS vendedor,
                    COALESCE(pv.pagos, '') AS pagos,
                    COALESCE(dv.detalle, '') AS detalle
                FROM ventas v
                LEFT JOIN clientes c ON c.id = v.cliente_id
                LEFT JOIN usuarios u ON u.id = v.usuario_id
                LEFT JOIN (
                    SELECT venta_id, GROUP_CONCAT(medio || ': ' || importe, ' | ') AS pagos
                    FROM pagos_venta
                    GROUP BY venta_id
                ) pv ON pv.venta_id = v.id
                LEFT JOIN (
                    SELECT venta_id,
                           GROUP_CONCAT(
                               descripcion || ' x ' || cantidad || ' ' || unidad || ' @ ' || precio_unitario || ' = ' || subtotal,
                               ' | '
                           ) AS detalle
                    FROM detalle_ventas
                    GROUP BY venta_id
                ) dv ON dv.venta_id = v.id
                {where_sql}
                ORDER BY v.fecha DESC, v.id DESC
                """,
                tuple(params)
            ).fetchall()

            return [
                {
                    "id": row["id"],
                    "numero": row["numero"],
                    "fecha": row["fecha"],
                    "cliente": row["cliente"] or "-",
                    "vendedor": row["vendedor"] or "-",
                    "forma_pago": row["forma_pago"] or "-",
                    "estado": row["estado"],
                    "estado_facturacion": row["estado_facturacion"],
                    "total": float(row["total"] or 0),
                    "pagos": row["pagos"] or "-",
                    "detalle": row["detalle"] or "-",
                }
                for row in rows
            ]

    @staticmethod
    def get_sales_report_summary(start_date=None, end_date=None, forma_pago=None):
        rows = ReportRepository.get_sales_report(
            start_date=start_date,
            end_date=end_date,
            forma_pago=forma_pago,
        )
        total = sum(r["total"] for r in rows)
        average = total / len(rows) if rows else 0
        return {
            "cantidad": len(rows),
            "total": total,
            "promedio": average,
            "pagos": {
                k: sum(1 for r in rows if r["forma_pago"] == k)
                for k in sorted({r["forma_pago"] for r in rows})
            },
        }

    @staticmethod
    def get_inventory_report(estado=None):
        with get_connection() as conn:
            sql = """
                SELECT
                    p.id,
                    p.codigo,
                    p.nombre,
                    p.unidad,
                    p.stock,
                    p.stock_minimo,
                    p.precio_compra,
                    p.precio_venta,
                    COALESCE(SUM(sd.cantidad), 0) AS stock_depositos,
                    COALESCE(
                        GROUP_CONCAT(d.nombre || ': ' || sd.cantidad, ' | '),
                        '-'
                    ) AS depositos,
                    CASE
                        WHEN p.stock <= 0 THEN 'SIN_STOCK'
                        WHEN p.stock_minimo > 0 AND p.stock <= p.stock_minimo THEN 'BAJO_STOCK'
                        ELSE 'NORMAL'
                    END AS estado_stock
                FROM productos p
                LEFT JOIN stock_deposito sd ON sd.producto_id = p.id
                LEFT JOIN depositos d ON d.id = sd.deposito_id
                WHERE p.activo = 1
                GROUP BY p.id, p.codigo, p.nombre, p.unidad, p.stock, p.stock_minimo, p.precio_compra, p.precio_venta
                ORDER BY p.nombre ASC
            """
            rows = conn.execute(sql).fetchall()

            filtered = []
            for row in rows:
                estado_stock = row["estado_stock"]
                if estado and estado != "Todos":
                    if estado == "Bajo stock" and estado_stock != "BAJO_STOCK":
                        continue
                    if estado == "Normal" and estado_stock != "NORMAL":
                        continue
                    if estado == "Sin stock" and estado_stock != "SIN_STOCK":
                        continue

                filtered.append({
                    "id": row["id"],
                    "codigo": row["codigo"] or "-",
                    "producto": row["nombre"],
                    "unidad": row["unidad"],
                    "stock": float(row["stock"] or 0),
                    "stock_minimo": float(row["stock_minimo"] or 0),
                    "precio_compra": float(row["precio_compra"] or 0),
                    "precio_venta": float(row["precio_venta"] or 0),
                    "stock_depositos": float(row["stock_depositos"] or 0),
                    "valor_stock": float((row["stock"] or 0) * (row["precio_venta"] or 0)),
                    "estado": estado_stock,
                    "depositos": row["depositos"] or "-",
                })

            return filtered

    @staticmethod
    def get_inventory_report_summary(estado=None):
        rows = ReportRepository.get_inventory_report(estado=estado)
        total_stock = sum(r["stock"] for r in rows)
        total_valor = sum(r["valor_stock"] for r in rows)
        bajo_stock = sum(1 for r in rows if r["estado"] == "BAJO_STOCK")
        sin_stock = sum(1 for r in rows if r["estado"] == "SIN_STOCK")
        normal = sum(1 for r in rows if r["estado"] == "NORMAL")

        return {
            "cantidad": len(rows),
            "stock_total": total_stock,
            "valor_total": total_valor,
            "bajo_stock": bajo_stock,
            "sin_stock": sin_stock,
            "normal": normal,
        }

    @staticmethod
    def get_purchase_report(start_date=None, end_date=None, estado=None):
        with get_connection() as conn:
            clauses = []
            params = []

            if start_date:
                clauses.append("date(oc.fecha) >= date(?)")
                params.append(start_date)
            if end_date:
                clauses.append("date(oc.fecha) <= date(?)")
                params.append(end_date)
            if estado and estado != "Todos":
                clauses.append("oc.estado = ?")
                params.append(estado)

            where_sql = ""
            if clauses:
                where_sql = " WHERE " + " AND ".join(clauses)

            rows = conn.execute(
                f"""
                SELECT
                    oc.id,
                    oc.numero,
                    oc.fecha,
                    oc.estado,
                    oc.total,
                    p.nombre AS proveedor,
                    u.nombre AS usuario,
                    COALESCE(
                        GROUP_CONCAT(COALESCE(d.descripcion, '') || ' x ' || d.cantidad || ' @ ' || d.precio_unitario || ' = ' || d.total, ' | '),
                        '-'
                    ) AS detalle
                FROM ordenes_compra oc
                LEFT JOIN proveedores p ON p.id = oc.proveedor_id
                LEFT JOIN usuarios u ON u.id = oc.usuario_id
                LEFT JOIN detalle_orden_compra d ON d.orden_id = oc.id
                {where_sql}
                GROUP BY oc.id, oc.numero, oc.fecha, oc.estado, oc.total, p.nombre, u.nombre
                ORDER BY oc.fecha DESC, oc.id DESC
                """,
                tuple(params),
            ).fetchall()

            return [
                {
                    "id": row["id"],
                    "numero": row["numero"],
                    "fecha": row["fecha"],
                    "estado": row["estado"] or "-",
                    "total": float(row["total"] or 0),
                    "proveedor": row["proveedor"] or "-",
                    "usuario": row["usuario"] or "-",
                    "detalle": row["detalle"] or "-",
                }
                for row in rows
            ]

    @staticmethod
    def get_purchase_report_summary(start_date=None, end_date=None, estado=None):
        rows = ReportRepository.get_purchase_report(
            start_date=start_date,
            end_date=end_date,
            estado=estado,
        )
        total = sum(r["total"] for r in rows)
        cantidad = len(rows)
        pendientes = sum(1 for r in rows if r["estado"].upper() in {"BORRADOR", "PENDIENTE", "EN PROCESO"})
        cerradas = sum(1 for r in rows if r["estado"].upper() in {"CERRADA", "RECIBIDA"})

        return {
            "cantidad": cantidad,
            "total": total,
            "pendientes": pendientes,
            "cerradas": cerradas,
        }

    @staticmethod
    def get_production_report(start_date=None, end_date=None, estado=None):
        with get_connection() as conn:
            clauses = []
            params = []

            if start_date:
                clauses.append("date(op.fecha_creacion) >= date(?)")
                params.append(start_date)
            if end_date:
                clauses.append("date(op.fecha_creacion) <= date(?)")
                params.append(end_date)
            if estado and estado != "Todos":
                clauses.append("op.estado = ?")
                params.append(estado)

            where_sql = ""
            if clauses:
                where_sql = " WHERE " + " AND ".join(clauses)

            rows = conn.execute(
                f"""
                SELECT
                    op.id,
                    op.cantidad,
                    op.estado,
                    op.fecha_creacion,
                    op.fecha_finalizacion,
                    op.observaciones,
                    op.usuario,
                    pt.nombre AS producto,
                    pt.codigo AS producto_codigo
                FROM ordenes_produccion op
                LEFT JOIN productos_terminados pt ON pt.id = op.producto_terminado_id
                {where_sql}
                ORDER BY op.fecha_creacion DESC, op.id DESC
                """,
                tuple(params),
            ).fetchall()

            return [
                {
                    "id": row["id"],
                    "producto": row["producto"] or "-",
                    "codigo": row["producto_codigo"] or "-",
                    "cantidad": float(row["cantidad"] or 0),
                    "estado": row["estado"] or "-",
                    "fecha_creacion": row["fecha_creacion"],
                    "fecha_finalizacion": row["fecha_finalizacion"],
                    "usuario": row["usuario"] or "-",
                    "observaciones": row["observaciones"] or "-",
                }
                for row in rows
            ]

    @staticmethod
    def get_production_report_summary(start_date=None, end_date=None, estado=None):
        rows = ReportRepository.get_production_report(
            start_date=start_date,
            end_date=end_date,
            estado=estado,
        )
        total_qty = sum(r["cantidad"] for r in rows)
        pendientes = sum(1 for r in rows if r["estado"].upper() in {"PENDIENTE", "EN PROCESO"})
        completadas = sum(1 for r in rows if r["estado"].upper() in {"COMPLETADA"})
        canceladas = sum(1 for r in rows if r["estado"].upper() in {"CANCELADA"})

        return {
            "cantidad": len(rows),
            "total_qty": total_qty,
            "pendientes": pendientes,
            "completadas": completadas,
            "canceladas": canceladas,
        }

    @staticmethod
    def get_quality_report(start_date=None, end_date=None, estado=None):
        with get_connection() as conn:
            clauses = []
            params = []

            if start_date:
                clauses.append("date(l.fecha_creacion) >= date(?)")
                params.append(start_date)
            if end_date:
                clauses.append("date(l.fecha_creacion) <= date(?)")
                params.append(end_date)
            if estado and estado != "Todos":
                clauses.append("COALESCE(l.estado_calidad, 'PENDIENTE') = ?")
                params.append(estado)

            where_sql = " WHERE " + " AND ".join(clauses) if clauses else ""

            rows = conn.execute(
                f"""
                SELECT
                    l.id,
                    l.codigo,
                    l.cantidad,
                    l.stock_disponible,
                    pt.nombre AS producto,
                    l.estado AS estado_lote,
                    COALESCE(l.estado_calidad, 'PENDIENTE') AS estado_calidad,
                    l.usuario_calidad,
                    l.fecha_calidad,
                    l.observacion_calidad,
                    l.motivo_calidad,
                    l.fecha_creacion,
                    l.usuario
                FROM lotes l
                LEFT JOIN productos_terminados pt ON pt.id = l.producto_terminado_id
                {where_sql}
                ORDER BY l.fecha_creacion DESC, l.id DESC
                """,
                tuple(params),
            ).fetchall()

            return [
                {
                    "id": row["id"],
                    "codigo": row["codigo"],
                    "producto": row["producto"] or "-",
                    "cantidad": float(row["cantidad"] or 0),
                    "stock_disponible": float(row["stock_disponible"] or 0),
                    "estado_lote": row["estado_lote"] or "ACTIVO",
                    "estado_calidad": row["estado_calidad"] or "PENDIENTE",
                    "usuario_calidad": row["usuario_calidad"] or "-",
                    "fecha_calidad": row["fecha_calidad"],
                    "motivo_calidad": row["motivo_calidad"] or "-",
                    "observacion_calidad": row["observacion_calidad"] or "-",
                    "fecha_creacion": row["fecha_creacion"],
                    "usuario": row["usuario"] or "-",
                }
                for row in rows
            ]

    @staticmethod
    def get_quality_report_summary(start_date=None, end_date=None, estado=None):
        rows = ReportRepository.get_quality_report(
            start_date=start_date,
            end_date=end_date,
            estado=estado,
        )
        aprobados = sum(1 for r in rows if str(r["estado_calidad"]).upper() == "APROBADO")
        pendientes = sum(1 for r in rows if str(r["estado_calidad"]).upper() == "PENDIENTE")
        scrap = sum(1 for r in rows if str(r["estado_calidad"]).upper() == "SCRAP")

        return {
            "cantidad": len(rows),
            "aprobados": aprobados,
            "pendientes": pendientes,
            "scrap": scrap,
        }

    @staticmethod
    def get_traceability_report(start_date=None, end_date=None, producto=None):
        with get_connection() as conn:
            clauses = []
            params = []

            if start_date:
                clauses.append("date(tv.fecha) >= date(?)")
                params.append(start_date)
            if end_date:
                clauses.append("date(tv.fecha) <= date(?)")
                params.append(end_date)
            if producto:
                clauses.append("LOWER(COALESCE(pt.nombre, '')) LIKE ?")
                params.append(f"%{producto.lower()}%")

            where_sql = " WHERE " + " AND ".join(clauses) if clauses else ""

            rows = conn.execute(
                f"""
                SELECT
                    tv.id,
                    tv.fecha,
                    tv.cantidad,
                    tv.venta_id,
                    v.numero AS numero_venta,
                    v.forma_pago,
                    c.nombre AS cliente,
                    u.nombre AS vendedor,
                    l.codigo AS lote_codigo,
                    pt.nombre AS producto,
                    COALESCE(d.descripcion, '-') AS detalle_producto
                FROM trazabilidad_ventas tv
                LEFT JOIN ventas v ON v.id = tv.venta_id
                LEFT JOIN clientes c ON c.id = tv.cliente_id
                LEFT JOIN usuarios u ON u.id = v.usuario_id
                LEFT JOIN lotes l ON l.id = tv.lote_id
                LEFT JOIN productos_terminados pt ON pt.id = l.producto_terminado_id
                LEFT JOIN detalle_ventas d ON d.id = tv.detalle_venta_id
                {where_sql}
                ORDER BY tv.fecha DESC, tv.id DESC
                """,
                tuple(params),
            ).fetchall()

            return [
                {
                    "id": row["id"],
                    "fecha": row["fecha"],
                    "cantidad": float(row["cantidad"] or 0),
                    "venta_id": row["venta_id"],
                    "numero_venta": row["numero_venta"] or "-",
                    "forma_pago": row["forma_pago"] or "-",
                    "cliente": row["cliente"] or "-",
                    "vendedor": row["vendedor"] or "-",
                    "lote_codigo": row["lote_codigo"] or "-",
                    "producto": row["producto"] or "-",
                    "detalle_producto": row["detalle_producto"] or "-",
                }
                for row in rows
            ]

    @staticmethod
    def get_traceability_report_summary(start_date=None, end_date=None, producto=None):
        rows = ReportRepository.get_traceability_report(
            start_date=start_date,
            end_date=end_date,
            producto=producto,
        )
        total_qty = sum(r["cantidad"] for r in rows)
        ventas = len({r["numero_venta"] for r in rows if r["numero_venta"] and r["numero_venta"] != "-"})
        clientes = len({r["cliente"] for r in rows if r["cliente"] and r["cliente"] != "-"})
        lotes = len({r["lote_codigo"] for r in rows if r["lote_codigo"] and r["lote_codigo"] != "-"})

        return {
            "cantidad": len(rows),
            "total_qty": total_qty,
            "ventas": ventas,
            "clientes": clientes,
            "lotes": lotes,
        }

    @staticmethod
    def get_sales_trend_export():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    strftime('%Y-%m', fecha) AS periodo,
                    COALESCE(SUM(total), 0) AS total
                FROM ventas
                GROUP BY strftime('%Y-%m', fecha)
                ORDER BY periodo ASC
                """
            ).fetchall()
            return [
                {
                    "periodo": row["periodo"],
                    "total": float(row["total"] or 0),
                }
                for row in rows
            ]

    @staticmethod
    def get_purchase_trend_export():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    strftime('%Y-%m', fecha) AS periodo,
                    COALESCE(SUM(total), 0) AS total
                FROM ordenes_compra
                GROUP BY strftime('%Y-%m', fecha)
                ORDER BY periodo ASC
                """
            ).fetchall()
            return [
                {
                    "periodo": row["periodo"],
                    "total": float(row["total"] or 0),
                }
                for row in rows
            ]

    @staticmethod
    def get_stock_export():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    nombre,
                    stock,
                    stock_minimo,
                    precio_compra,
                    precio_venta,
                    stock * precio_venta AS valor
                FROM productos
                WHERE activo = 1
                ORDER BY valor DESC
                """
            ).fetchall()
            return [
                {
                    "nombre": row["nombre"],
                    "stock": float(row["stock"] or 0),
                    "stock_minimo": float(row["stock_minimo"] or 0),
                    "precio_compra": float(row["precio_compra"] or 0),
                    "precio_venta": float(row["precio_venta"] or 0),
                    "valor": float(row["valor"] or 0),
                }
                for row in rows
            ]

    @staticmethod
    def get_quality_export():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    l.codigo,
                    l.estado_calidad,
                    l.stock_disponible,
                    pt.nombre AS producto,
                    l.fecha_creacion,
                    l.usuario_calidad,
                    l.observacion_calidad,
                    l.motivo_calidad
                FROM lotes l
                LEFT JOIN productos_terminados pt
                    ON pt.id = l.producto_terminado_id
                ORDER BY l.id DESC
                """
            ).fetchall()
            return [
                {
                    "codigo": row["codigo"],
                    "estado_calidad": row["estado_calidad"],
                    "stock_disponible": float(row["stock_disponible"] or 0),
                    "producto": row["producto"],
                    "fecha_creacion": row["fecha_creacion"],
                    "usuario_calidad": row["usuario_calidad"],
                    "observacion_calidad": row["observacion_calidad"],
                    "motivo_calidad": row["motivo_calidad"],
                }
                for row in rows
            ]

    @staticmethod
    def get_alerts_export():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    p.nombre,
                    sa.tipo,
                    sa.existencia_actual,
                    sa.fecha_hora,
                    sa.estado,
                    sa.detalle
                FROM stock_alerts sa
                LEFT JOIN productos p
                    ON p.id = sa.producto_id
                WHERE sa.estado = 'ACTIVA'
                ORDER BY sa.fecha_hora DESC
                """
            ).fetchall()
            return [
                {
                    "producto": row["nombre"],
                    "tipo": row["tipo"],
                    "existencia_actual": float(row["existencia_actual"] or 0),
                    "fecha_hora": row["fecha_hora"],
                    "estado": row["estado"],
                    "detalle": row["detalle"],
                }
                for row in rows
            ]

    @staticmethod
    def get_sales_export():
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
                    v.estado_facturacion,
                    c.nombre AS cliente,
                    u.nombre AS vendedor,
                    GROUP_CONCAT(
                        d.descripcion || ' | Cant.: ' || d.cantidad || ' ' || d.unidad || ' | P.U.: ' || d.precio_unitario || ' | Subtotal: ' || d.subtotal,
                        ' ; '
                    ) AS detalle
                FROM ventas v
                LEFT JOIN clientes c ON c.id = v.cliente_id
                LEFT JOIN usuarios u ON u.id = v.usuario_id
                LEFT JOIN detalle_ventas d ON d.venta_id = v.id
                GROUP BY v.id
                ORDER BY v.fecha DESC
                """
            ).fetchall()
            return [
                {
                    "id": row["id"],
                    "numero": row["numero"],
                    "fecha": row["fecha"],
                    "cliente": row["cliente"],
                    "vendedor": row["vendedor"],
                    "forma_pago": row["forma_pago"],
                    "estado": row["estado"],
                    "estado_facturacion": row["estado_facturacion"],
                    "total": float(row["total"] or 0),
                    "detalle": row["detalle"] or "",
                }
                for row in rows
            ]

    @staticmethod
    def get_purchase_export():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    oc.id,
                    oc.numero,
                    oc.fecha,
                    oc.estado,
                    oc.total,
                    p.nombre AS proveedor,
                    u.nombre AS usuario,
                    GROUP_CONCAT(
                        d.descripcion || ' | Cant.: ' || d.cantidad || ' | P.U.: ' || d.precio_unitario || ' | Total: ' || d.total,
                        ' ; '
                    ) AS detalle
                FROM ordenes_compra oc
                LEFT JOIN proveedores p ON p.id = oc.proveedor_id
                LEFT JOIN usuarios u ON u.id = oc.usuario_id
                LEFT JOIN detalle_orden_compra d ON d.orden_id = oc.id
                GROUP BY oc.id
                ORDER BY oc.fecha DESC
                """
            ).fetchall()
            return [
                {
                    "id": row["id"],
                    "numero": row["numero"],
                    "fecha": row["fecha"],
                    "estado": row["estado"],
                    "total": float(row["total"] or 0),
                    "proveedor": row["proveedor"],
                    "usuario": row["usuario"],
                    "detalle": row["detalle"] or "",
                }
                for row in rows
            ]

    @staticmethod
    def get_payment_export():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    pv.id,
                    v.numero AS numero_venta,
                    pv.medio,
                    pv.importe,
                    pv.referencia,
                    pv.banco_billetera,
                    pv.nombre_pagador,
                    pv.documento_pagador,
                    pv.comprobante_pendiente,
                    c.nombre AS cliente
                FROM pagos_venta pv
                LEFT JOIN ventas v ON v.id = pv.venta_id
                LEFT JOIN clientes c ON c.id = v.cliente_id
                ORDER BY pv.id DESC
                """
            ).fetchall()
            return [
                {
                    "id": row["id"],
                    "numero_venta": row["numero_venta"],
                    "medio": row["medio"],
                    "importe": float(row["importe"] or 0),
                    "referencia": row["referencia"],
                    "banco_billetera": row["banco_billetera"],
                    "nombre_pagador": row["nombre_pagador"],
                    "documento_pagador": row["documento_pagador"],
                    "comprobante_pendiente": row["comprobante_pendiente"],
                    "cliente": row["cliente"],
                }
                for row in rows
            ]

    @staticmethod
    def export_dashboard_excel(file_path=None):
        if file_path is None:
            file_path = ReportRepository.build_export_filename()

        if not file_path.lower().endswith(".xlsx"):
            file_path = f"{file_path}.xlsx"

        summary = ReportRepository.get_dashboard_summary()
        workbook = Workbook()

        def style_header(ws, row_index=1):
            header_fill = PatternFill("solid", fgColor="1F4E78")
            header_font = Font(color="FFFFFF", bold=True)
            for cell in ws[row_index]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")

        ws = workbook.active
        ws.title = "Resumen"
        ws.append(["Indicador", "Valor", "Detalle"])
        style_header(ws)

        summary_rows = [
            ("Ventas del mes", summary["ventas_mes"], f"{summary['ventas_cantidad']} ventas"),
            ("Compras del mes", summary["compras_mes"], f"{summary['compras_cantidad']} órdenes"),
            ("Stock valorizado", summary["valor_stock"], f"{summary['unidades_stock']} unidades"),
            ("Producción del mes", summary["produccion_mes"], f"{summary['ordenes_produccion']} órdenes"),
            ("Lotes aprobados", summary["lotes_aprobados"], f"Pendientes: {summary['lotes_pendientes']} | Scrap: {summary['lotes_scrap']}"),
            ("Trazabilidad", summary["trazabilidad_registros"], "Registros vinculados a ventas"),
            ("Alertas activas", summary["alertas_stock_activas"], f"Productos bajo stock: {summary['productos_bajo_stock']}"),
            ("Lotes totales", summary["lotes_total"], "Estado general de calidad"),
        ]
        for row in summary_rows:
            ws.append(row)

        ws.column_dimensions["A"].width = 30
        ws.column_dimensions["B"].width = 18
        ws.column_dimensions["C"].width = 45

        sales_ws = workbook.create_sheet("Ventas")
        sales_ws.append(["Fecha", "Número", "Cliente", "Vendedor", "Forma de pago", "Estado", "Factura", "Total", "Detalle"])
        style_header(sales_ws)
        for item in ReportRepository.get_sales_export():
            sales_ws.append([
                item["fecha"],
                item["numero"],
                item["cliente"],
                item["vendedor"],
                item["forma_pago"],
                item["estado"],
                item["estado_facturacion"],
                item["total"],
                item["detalle"],
            ])
        for col in ["A", "B", "C", "D", "E", "F", "G", "H", "I"]:
            sales_ws.column_dimensions[col].width = 18 if col in {"A", "B", "E", "F", "G", "H"} else 30
        sales_ws.column_dimensions["I"].width = 80

        purchase_ws = workbook.create_sheet("Compras")
        purchase_ws.append(["Fecha", "Número", "Proveedor", "Usuario", "Estado", "Total", "Detalle"])
        style_header(purchase_ws)
        for item in ReportRepository.get_purchase_export():
            purchase_ws.append([
                item["fecha"],
                item["numero"],
                item["proveedor"],
                item["usuario"],
                item["estado"],
                item["total"],
                item["detalle"],
            ])
        purchase_ws.column_dimensions["A"].width = 18
        purchase_ws.column_dimensions["B"].width = 14
        purchase_ws.column_dimensions["C"].width = 28
        purchase_ws.column_dimensions["D"].width = 20
        purchase_ws.column_dimensions["E"].width = 16
        purchase_ws.column_dimensions["F"].width = 18
        purchase_ws.column_dimensions["G"].width = 80

        payments_ws = workbook.create_sheet("Pagos")
        payments_ws.append(["Venta", "Cliente", "Medio", "Importe", "Referencia", "Banco/Billetera", "Pagador", "Documento", "Comprobante pendiente"])
        style_header(payments_ws)
        for item in ReportRepository.get_payment_export():
            payments_ws.append([
                item["numero_venta"],
                item["cliente"],
                item["medio"],
                item["importe"],
                item["referencia"],
                item["banco_billetera"],
                item["nombre_pagador"],
                item["documento_pagador"],
                item["comprobante_pendiente"],
            ])
        payments_ws.column_dimensions["A"].width = 14
        payments_ws.column_dimensions["B"].width = 26
        payments_ws.column_dimensions["C"].width = 18
        payments_ws.column_dimensions["D"].width = 18
        payments_ws.column_dimensions["E"].width = 20
        payments_ws.column_dimensions["F"].width = 24
        payments_ws.column_dimensions["G"].width = 22
        payments_ws.column_dimensions["H"].width = 22
        payments_ws.column_dimensions["I"].width = 20

        stock_ws = workbook.create_sheet("Stock")
        stock_ws.append(["Producto", "Stock", "Stock mínimo", "Precio compra", "Precio venta", "Valor total"])
        style_header(stock_ws)
        for item in ReportRepository.get_stock_export():
            stock_ws.append([
                item["nombre"],
                item["stock"],
                item.get("stock_minimo", 0),
                item.get("precio_compra", 0),
                item["precio_venta"],
                item["valor"],
            ])
        stock_ws.column_dimensions["A"].width = 30
        stock_ws.column_dimensions["B"].width = 14
        stock_ws.column_dimensions["C"].width = 16
        stock_ws.column_dimensions["D"].width = 18
        stock_ws.column_dimensions["E"].width = 18
        stock_ws.column_dimensions["F"].width = 18

        quality_ws = workbook.create_sheet("Calidad")
        quality_ws.append(["Codigo", "Estado", "Stock disponible", "Producto", "Fecha", "Usuario", "Observacion", "Motivo"])
        style_header(quality_ws)
        for item in ReportRepository.get_quality_export():
            quality_ws.append([
                item["codigo"],
                item["estado_calidad"],
                item["stock_disponible"],
                item["producto"],
                item["fecha_creacion"],
                item["usuario_calidad"],
                item["observacion_calidad"],
                item["motivo_calidad"],
            ])
        quality_ws.column_dimensions["A"].width = 16
        quality_ws.column_dimensions["B"].width = 16
        quality_ws.column_dimensions["C"].width = 18
        quality_ws.column_dimensions["D"].width = 28
        quality_ws.column_dimensions["E"].width = 18
        quality_ws.column_dimensions["F"].width = 20
        quality_ws.column_dimensions["G"].width = 50
        quality_ws.column_dimensions["H"].width = 36

        alerts_ws = workbook.create_sheet("Alertas")
        alerts_ws.append(["Producto", "Tipo", "Existencia", "Fecha", "Estado", "Detalle"])
        style_header(alerts_ws)
        for item in ReportRepository.get_alerts_export():
            alerts_ws.append([
                item["producto"],
                item["tipo"],
                item["existencia_actual"],
                item["fecha_hora"],
                item["estado"],
                item["detalle"],
            ])
        alerts_ws.column_dimensions["A"].width = 30
        alerts_ws.column_dimensions["B"].width = 18
        alerts_ws.column_dimensions["C"].width = 16
        alerts_ws.column_dimensions["D"].width = 20
        alerts_ws.column_dimensions["E"].width = 16
        alerts_ws.column_dimensions["F"].width = 72

        for sheet in workbook.worksheets:
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.value is not None:
                        cell.alignment = Alignment(vertical="top")

        workbook.save(file_path)
        return file_path
