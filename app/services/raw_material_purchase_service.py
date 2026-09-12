from app.repositories.raw_material_purchase_repository import (
    RawMaterialPurchaseRepository
)

from app.services.audit_service import AuditService
from app.services.raw_material_service import (
    RawMaterialService
)


class RawMaterialPurchaseService:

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
    def create_order(
        user,
        provider_id,
        observations,
        order_lines
    ):

        total = sum(
            line["total"]
            for line in order_lines
        )

        order_id = (
            RawMaterialPurchaseRepository
            .create_order(
                {
                    "numero":
                        RawMaterialPurchaseRepository
                        .next_number(),

                    "proveedor_id":
                        provider_id,

                    "estado":
                        "Pendiente",

                    "observaciones":
                        observations,

                    "usuario_id":
                        user["id"],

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
        observations=""
    ):

        order = (
            RawMaterialPurchaseRepository
            .get_order(order_id)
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
            .get_order_details(order_id)
        )
        
        if not details:
            raise ValueError(
                "La orden no contiene líneas."
            )

        for line in details:

            quantity = float(
                line["cantidad"]
            )

            cost = float(
                line["precio_unitario"]
            )

            material_id = (
                line["materia_prima_id"]
            )

            RawMaterialService.increase_stock(
                material_id,
                quantity,
                cost=cost,
                user=user["usuario"],
                reference=f"OC-MP {order_id}",
                observation=observations
            )

            RawMaterialService.recalculate_average_cost(
                material_id,
                quantity,
                cost
            )

        RawMaterialPurchaseRepository.receive_order(
            order_id,
            user["id"],
            observations
        )

        AuditService.log(
            user,
            "RECEPCION_OC_MP",
            "Compras MP",
            f"Orden {order_id}"
        )
        
        
    @staticmethod
    def get_complete_order(order_id):

        return (
            RawMaterialPurchaseRepository
            .get_complete_order(order_id)
        )