from datetime import datetime
from math import isfinite

from app.database import get_connection
from app.repositories.audit_repository import (
    AuditRepository
)
from app.repositories.warehouse_repository import (
    WarehouseRepository
)
from app.services.warehouse_reconciliation_service import (
    WarehouseReconciliationService
)


class ProductionRepository:

    @staticmethod
    def get_products():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    unidad,
                    producto_comercial_id
                FROM productos_terminados
                WHERE activo=1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_active_warehouses():
        return WarehouseRepository.get_active()

    @staticmethod
    def create_order(
        product_id,
        quantity,
        user,
        observations=""
    ):

        with get_connection() as conn:

            cur = conn.execute(
                """
                INSERT INTO ordenes_produccion(
                    producto_terminado_id,
                    cantidad,
                    observaciones,
                    usuario
                )
                VALUES(?,?,?,?)
                """,
                (
                    product_id,
                    quantity,
                    observations,
                    user
                )
            )

            return cur.lastrowid

    @staticmethod
    def get_orders():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    op.id,
                    op.cantidad,
                    op.estado,
                    pt.nombre AS producto
                FROM ordenes_produccion op
                INNER JOIN productos_terminados pt
                    ON pt.id = op.producto_terminado_id
                ORDER BY op.id DESC
                """
            ).fetchall()

            return [
                dict(row)
                for row in rows
            ]

    @staticmethod
    def get_order(order_id):

        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM ordenes_produccion
                WHERE id = ?
                """,
                (order_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def complete_order(
        order_id
    ):

        with get_connection() as conn:

            conn.execute(
                """
                UPDATE ordenes_produccion
                SET
                    estado='Completada',
                    fecha_finalizacion=CURRENT_TIMESTAMP
                WHERE id=?
                """,
                (order_id,)
            )

    @staticmethod
    def execute_production(
        product_id,
        quantity,
        user,
        raw_material_warehouse_id,
        finished_product_warehouse_id,
        audit_user=None
    ):
        quantity = float(quantity)

        if not isfinite(quantity) or quantity <= 0:
            raise ValueError(
                "La cantidad a producir debe ser mayor que cero."
            )

        WarehouseReconciliationService.assert_reconciled()

        with get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            product = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    stock,
                    producto_comercial_id
                FROM productos_terminados
                WHERE id = ?
                AND activo = 1
                """,
                (product_id,)
            ).fetchone()

            if not product:
                raise ValueError(
                    "Producto terminado inexistente o inactivo."
                )

            if not product["producto_comercial_id"]:
                raise ValueError(
                    "El Producto Terminado debe asociarse a un "
                    "Producto Comercial antes de producir."
                )

            components = conn.execute(
                """
                SELECT
                    b.materia_prima_id,
                    b.cantidad,
                    mp.nombre AS materia_prima,
                    mp.stock AS stock_legacy
                FROM bom b
                INNER JOIN materias_primas mp
                    ON mp.id = b.materia_prima_id
                WHERE b.producto_terminado_id = ?
                ORDER BY mp.nombre, mp.id
                """,
                (product_id,)
            ).fetchall()

            if not components:
                raise ValueError(
                    "El producto no posee BOM."
                )

            raw_totals = {}
            for component in components:
                material_id = component["materia_prima_id"]
                required = float(component["cantidad"]) * quantity
                if not isfinite(required) or required <= 0:
                    raise ValueError(
                        "La BOM contiene una cantidad inválida."
                    )

                if material_id not in raw_totals:
                    raw_totals[material_id] = {
                        "name": component["materia_prima"],
                        "required": 0.0,
                        "legacy_stock": float(
                            component["stock_legacy"] or 0
                        ),
                    }

                raw_totals[material_id]["required"] += required

            raw_warehouse = (
                WarehouseRepository._get_warehouse_tx(
                    conn,
                    raw_material_warehouse_id
                )
            )
            finished_warehouse = (
                WarehouseRepository._get_warehouse_tx(
                    conn,
                    finished_product_warehouse_id
                )
            )

            if not raw_warehouse or not raw_warehouse["activo"]:
                raise ValueError(
                    "El depósito de consumo de materias primas "
                    "no existe o está inactivo."
                )

            if (
                not finished_warehouse
                or not finished_warehouse["activo"]
            ):
                raise ValueError(
                    "El depósito de ingreso de producto terminado "
                    "no existe o está inactivo."
                )

            for material_id, item in raw_totals.items():
                stock_record = (
                    WarehouseRepository._get_stock_record_tx(
                        conn,
                        raw_material_warehouse_id,
                        "RAW_MATERIAL",
                        material_id
                    )
                )
                available = (
                    float(stock_record["cantidad"])
                    if stock_record
                    else 0.0
                )

                if available < item["required"]:
                    raise ValueError(
                        f"Stock insuficiente de "
                        f"{item['name']} en "
                        f"{raw_warehouse['nombre']}. "
                        f"Disponible: {available:g}; "
                        f"requerido: {item['required']:g}."
                    )

                if item["legacy_stock"] < item["required"]:
                    raise ValueError(
                        f"El stock total registrado de "
                        f"{item['name']} es inconsistente con "
                        "los depósitos."
                    )

            lot_code = ProductionRepository._next_lot_code_tx(conn)

            for material_id, item in raw_totals.items():
                WarehouseRepository.decrease_stock_tx(
                    conn=conn,
                    warehouse_id=raw_material_warehouse_id,
                    entity_type="RAW_MATERIAL",
                    entity_id=material_id,
                    quantity=item["required"],
                    movement_type="PRODUCCION_CONSUMO",
                    reference=lot_code,
                    observation=(
                        f"Consumo de MP para {product['nombre']}"
                    ),
                    user=user
                )

                conn.execute(
                    """
                    INSERT INTO movimientos_materia_prima(
                        materia_prima_id,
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
                        material_id,
                        "PRODUCCION",
                        item["required"],
                        item["legacy_stock"],
                        item["legacy_stock"] - item["required"],
                        lot_code,
                        (
                            f"Consumo desde depósito "
                            f"{raw_warehouse['nombre']}"
                        ),
                        user
                    )
                )

            WarehouseRepository.increase_stock_tx(
                conn=conn,
                warehouse_id=finished_product_warehouse_id,
                entity_type="PRODUCT",
                entity_id=product["producto_comercial_id"],
                quantity=quantity,
                movement_type="PRODUCCION_INGRESO",
                reference=lot_code,
                observation=(
                    f"Ingreso desde producción de "
                    f"{product['nombre']}"
                ),
                user=user
            )

            finished_stock_before = float(product["stock"] or 0)
            finished_stock_after = (
                finished_stock_before + quantity
            )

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
                    "PRODUCCION",
                    quantity,
                    finished_stock_before,
                    finished_stock_after,
                    lot_code,
                    (
                        f"Ingreso en depósito "
                        f"{finished_warehouse['nombre']}"
                    ),
                    user
                )
            )

            lot_cursor = conn.execute(
                """
                INSERT INTO lotes(
                    codigo,
                    producto_terminado_id,
                    cantidad,
                    stock_disponible,
                    estado_calidad,
                    observacion,
                    usuario
                )
                VALUES(?,?,?,?,?,?,?)
                """,
                (
                    lot_code,
                    product_id,
                    quantity,
                    quantity,
                    "PENDIENTE",
                    f"Producción de {product['nombre']}",
                    user
                )
            )
            lot_id = lot_cursor.lastrowid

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
                    lot_id,
                    "PRODUCCION",
                    quantity,
                    lot_code,
                    "Generación automática",
                    user
                )
            )

            for component in components:
                conn.execute(
                    """
                    INSERT INTO trazabilidad(
                        lote_id,
                        producto_terminado_id,
                        materia_prima_id,
                        cantidad_consumida,
                        usuario
                    )
                    VALUES(?,?,?,?,?)
                    """,
                    (
                        lot_id,
                        product_id,
                        component["materia_prima_id"],
                        float(component["cantidad"]) * quantity,
                        user
                    )
                )

            if not audit_user:
                user_row = conn.execute(
                    """
                    SELECT id, usuario
                    FROM usuarios
                    WHERE usuario = ?
                    """,
                    (user,)
                ).fetchone()
                audit_user = (
                    dict(user_row)
                    if user_row
                    else None
                )

            AuditRepository.log(
                audit_user,
                "PRODUCCION_EJECUTADA",
                "Producción",
                (
                    f"{lot_code} | "
                    f"Producto terminado ID {product_id} | "
                    f"Cantidad {quantity} | "
                    f"Consumo desde {raw_warehouse['nombre']} | "
                    f"Ingreso en {finished_warehouse['nombre']}"
                ),
                conn=conn
            )
            AuditRepository.log(
                audit_user,
                "LOTE_CREADO",
                "Lotes",
                f"{lot_code} | Cantidad: {quantity}",
                conn=conn
            )

            return {
                "success": True,
                "lot_id": lot_id,
                "lot_code": lot_code,
                "raw_material_warehouse": raw_warehouse["nombre"],
                "finished_product_warehouse": (
                    finished_warehouse["nombre"]
                ),
            }

    @staticmethod
    def _next_lot_code_tx(conn):
        prefix = datetime.now().strftime("LT-%Y%m%d-")
        sequence = 1

        while True:
            code = f"{prefix}{sequence:06d}"
            existing = conn.execute(
                "SELECT 1 FROM lotes WHERE codigo = ?",
                (code,)
            ).fetchone()

            if not existing:
                return code

            sequence += 1