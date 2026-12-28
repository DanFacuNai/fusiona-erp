from app.database import get_connection
from app.repositories.raw_material_purchase_repository import (
    RawMaterialPurchaseRepository
)
from app.repositories.warehouse_repository import (
    WarehouseRepository
)
from app.services.warehouse_reconciliation_service import (
    WarehouseReconciliationService
)
from app.services.audit_service import AuditService


class RawMaterialPurchaseService:
    @staticmethod
    def can_manage_raw_material_purchases(user):

        if not user:
            return False

        if user.get("rol") == "dueno":
            return True

        return bool(
            user.get(
                "permisos",
                {}
            ).get(
                "puede_configurar",
                0
            )
        )

    @staticmethod
    def get_orders():
        return RawMaterialPurchaseRepository.get_orders()

    @staticmethod
    def get_order(order_id):
        return RawMaterialPurchaseRepository.get_order(
            order_id
        )

    @staticmethod
    def get_order_details(order_id):
        return (
            RawMaterialPurchaseRepository
            .get_order_details(order_id)
        )

    @staticmethod
    def get_providers():
        return (
            RawMaterialPurchaseRepository
            .get_providers()
        )

    @staticmethod
    def get_raw_materials():
        return (
            RawMaterialPurchaseRepository
            .get_raw_materials()
        )
        
    @staticmethod
    def get_active_warehouses():
        return WarehouseRepository.get_active()

    @staticmethod
    def get_material_current_price(material_id):
        return (
            RawMaterialPurchaseRepository
            .get_material_current_price(material_id)
        )

    @staticmethod
    def get_material_price_history(material_id):
        return (
            RawMaterialPurchaseRepository
            .get_material_price_history(material_id)
        )

    @staticmethod
    def create_order(
        user,
        provider_id,
        observations,
        order_lines,
        warehouse_id=None
    ):
        if not (
            RawMaterialPurchaseService
            .can_manage_raw_material_purchases(
                user
            )
        ):
            raise PermissionError(
                "No posee permisos para gestionar compras de materias primas."
            )

        total = sum(
            line["total"]
            for line in order_lines
        )

        order_id = (
            RawMaterialPurchaseRepository
            .create_order(
                {
                    "numero":
                        RawMaterialPurchaseRepository.next_number(),
                    "proveedor_id":
                        provider_id,
                    "estado":
                        "Pendiente",
                    "observaciones":
                        observations,
                    "usuario_id":
                        user["id"],
                    "warehouse_id":
                        warehouse_id,
                    "total":
                        total
                }
            )
        )

        for line in order_lines:

            RawMaterialPurchaseRepository.add_detail(
                order_id,
                line
            )

        AuditService.log(
            user,
            "CREAR_OC_MP",
            "Compras MP",
            f"Orden {order_id}"
        )

        return order_id
    
    @staticmethod
    def receive_order(
        user,
        order_id,
        observations="",
        warehouse_id=None
    ):
        if not (
            RawMaterialPurchaseService
            .can_manage_raw_material_purchases(
                user
            )
        ):
            raise PermissionError(
                "No posee permisos para recepcionar compras de materias primas."
            )
        if not user:
            raise ValueError(
                "El usuario es obligatorio."
            )

        if "id" not in user:
            raise ValueError(
                "El usuario no posee identificador."
            )

        user_name = str(
            user.get("usuario") or ""
        ).strip()

        if not user_name:
            raise ValueError(
                "El usuario no posee nombre de usuario."
            )

        if warehouse_id is None:
            main_warehouse = (
                WarehouseRepository.get_main()
            )

            if not main_warehouse:
                raise ValueError(
                    "No existe un depósito principal configurado."
                )

            warehouse_id = main_warehouse["id"]

        reference = f"OC-MP {order_id}"
        WarehouseReconciliationService.assert_reconciled()

        with get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            warehouse = (
                WarehouseRepository
                ._get_warehouse_tx(
                    conn,
                    warehouse_id
                )
            )

            if not warehouse:
                raise ValueError(
                    "El depósito receptor no existe."
                )

            if not warehouse["activo"]:
                raise ValueError(
                    "El depósito receptor está inactivo."
                )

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

            details = (
                RawMaterialPurchaseRepository
                .get_order_details_tx(
                    conn,
                    order_id
                )
            )

            if not details:
                raise ValueError(
                    "La orden no contiene líneas."
                )

            for line in details:
                material_id = line[
                    "materia_prima_id"
                ]

                if material_id is None:
                    raise ValueError(
                        "Una línea de la orden no posee "
                        "materia prima asociada."
                    )

                quantity = float(
                    line["cantidad"]
                )

                unit_cost = float(
                    line["precio_unitario"]
                )

                if quantity <= 0:
                    raise ValueError(
                        "La cantidad recibida debe "
                        "ser mayor que cero."
                    )

                if unit_cost < 0:
                    raise ValueError(
                        "El costo unitario no puede "
                        "ser negativo."
                    )

                material = (
                    RawMaterialPurchaseRepository
                    .get_raw_material_tx(
                        conn,
                        material_id
                    )
                )

                if not material:
                    raise ValueError(
                        "La materia prima no existe."
                    )

                if not material["activo"]:
                    raise ValueError(
                        "No se puede recibir una materia "
                        "prima inactiva."
                    )

                total_before_row = conn.execute(
                    """
                    SELECT
                        COALESCE(
                            SUM(sd.cantidad),
                            0
                        ) AS total
                    FROM stock_deposito sd
                    INNER JOIN depositos d
                        ON d.id = sd.deposito_id
                    WHERE sd.materia_prima_id = ?
                    AND d.activo = 1
                    """,
                    (material_id,)
                ).fetchone()

                stock_before = float(
                    total_before_row["total"] or 0
                )

                average_before = float(
                    material["costo_promedio"] or 0
                )

                total_value_before = (
                    stock_before
                    * average_before
                )

                received_value = (
                    quantity
                    * unit_cost
                )

                stock_after_expected = (
                    stock_before
                    + quantity
                )

                average_after = (
                    (
                        total_value_before
                        + received_value
                    )
                    / stock_after_expected
                )

                WarehouseRepository.increase_stock_tx(
                    conn=conn,
                    warehouse_id=warehouse_id,
                    entity_type="RAW_MATERIAL",
                    entity_id=material_id,
                    quantity=quantity,
                    movement_type="RECEPCION_COMPRA_MP",
                    reference=reference,
                    observation=observations,
                    user=user_name
                )

                total_after_row = conn.execute(
                    """
                    SELECT
                        COALESCE(
                            SUM(sd.cantidad),
                            0
                        ) AS total
                    FROM stock_deposito sd
                    INNER JOIN depositos d
                        ON d.id = sd.deposito_id
                    WHERE sd.materia_prima_id = ?
                    AND d.activo = 1
                    """,
                    (material_id,)
                ).fetchone()

                stock_after = float(
                    total_after_row["total"] or 0
                )

                if (
                    abs(
                        stock_after
                        - stock_after_expected
                    )
                    >= 0.000001
                ):
                    raise RuntimeError(
                        "La existencia Warehouse resultante "
                        "no coincide con la cantidad esperada."
                    )

                (
                    RawMaterialPurchaseRepository
                    .update_raw_material_stock_tx(
                        conn,
                        material_id,
                        stock_after
                    )
                )

                (
                    RawMaterialPurchaseRepository
                    .update_raw_material_costs_tx(
                        conn,
                        material_id,
                        average_after,
                        unit_cost
                    )
                )

                (
                    RawMaterialPurchaseRepository
                    .register_raw_material_movement_tx(
                        conn=conn,
                        material_id=material_id,
                        movement_type="ENTRADA",
                        quantity=quantity,
                        stock_before=stock_before,
                        stock_after=stock_after,
                        cost=unit_cost,
                        reference=reference,
                        observation=observations,
                        user=user_name
                    )
                )

            reception_id = (
                RawMaterialPurchaseRepository
                .receive_order_tx(
                    conn,
                    order_id,
                    user["id"],
                    observations
                )
            )

        AuditService.log(
            user,
            "RECEPCION_OC_MP",
            "Compras MP",
            (
                f"Orden {order_id} - "
                f"Depósito {warehouse_id}"
            )
        )

        return {
            "success": True,
            "order_id": order_id,
            "reception_id": reception_id,
            "warehouse_id": warehouse_id
        }

        
        
    @staticmethod
    def get_complete_order(order_id):

        return (
            RawMaterialPurchaseRepository
            .get_complete_order(order_id)
        )