from app.repositories.purchase_repository import PurchaseRepository
from app.services.audit_service import AuditService
from app.utils.formatters import format_money

class PurchaseService:

    @staticmethod
    def next_number():
        return PurchaseRepository.next_number()

    @staticmethod
    def get_orders():
        return PurchaseRepository.get_all()

    @staticmethod
    def get_order(order_id):
        return PurchaseRepository.get_by_id(order_id)
    
    @staticmethod
    def get_providers():
        return PurchaseRepository.get_providers()
        
    @staticmethod
    def get_products():
        return PurchaseRepository.get_products()

    @staticmethod
    def get_active_warehouses():
        from app.services.warehouse_service import (
            WarehouseService
        )

        return WarehouseService.get_active()

    @staticmethod
    def can_manage_purchases(user):

        if not user:
            return False

        if user.get("rol") == "dueno":
            return True

        permissions = user.get(
            "permisos",
            {}
        )

        return bool(

            permissions.get(
                "puede_configurar",
                0
            )

            or

            permissions.get(
                "puede_administrar_compras",
                0
            )

        )
                
    @staticmethod
    def save_order(
        user,
        order_id,
        provider_id,
        estado,
        observaciones,
        order_lines,
        warehouse_id=None
    ):
        if not PurchaseService.can_manage_purchases(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar compras."
            )

        total = sum(
            line["total"]
            for line in order_lines
        )

        if order_id:

            received = PurchaseRepository.get_received_quantity(
                order_id
            )

            if received:
                raise ValueError(
                    "No se puede modificar una orden recepcionada."
                )

            PurchaseRepository.update_order(
                order_id,
                {
                    "proveedor_id": provider_id,
                    "observaciones": observaciones,
                    "estado": estado,
                    "total": total
                }
            )

            PurchaseRepository.replace_order_details(
                order_id,
                order_lines
            )

            action = "MODIFICAR_ORDEN_COMPRA"

        else:

            order_id = PurchaseRepository.create_order(
                {
                    "numero": PurchaseRepository.next_number(),
                    "proveedor_id": provider_id,
                    "estado": estado,
                    "observaciones": observaciones,
                    "usuario_id": user["id"],
                    "warehouse_id": warehouse_id,
                    "total": total
                }

            )

            for line in order_lines:

                PurchaseRepository.add_detail(
                    order_id,
                    line
                )

            action = "CREAR_ORDEN_COMPRA"

        AuditService.log(
            user,
            action,
            "Compras",
            f"Orden {order_id} {estado}"
        )

        PurchaseRepository.register_purchase_audit(
            user,
            order_id,
            action,
            campo="estado",
            valor_anterior="",
            valor_nuevo=estado,
            detalle=f"Total {format_money(total)}"
        )

        return order_id
    
    @staticmethod
    def receive_order(
        user,
        order_id,
        updates,
        observations=""
    ):
        if not PurchaseService.can_manage_purchases(
            user
        ):
            raise PermissionError(
                "No posee permisos para recepcionar compras."
            )
        result = (
            PurchaseRepository.receive_order_transaction(
                user,
                order_id,
                updates,
                observations
            )
        )

        new_state = result["estado"]

        total_received = result["recibido"]

        PurchaseRepository.register_purchase_audit(
            user,
            order_id,
            "RECEPCIONAR_ORDEN_COMPRA",
            campo="estado",
            valor_anterior="",
            valor_nuevo=new_state,
            detalle=f"Recibido {total_received:.3f}"
        )

        return {
            "estado": new_state,
            "recibido": total_received
        }
        
    @staticmethod
    def get_provider_summary(provider_id):

        return PurchaseRepository.get_provider_summary(
            provider_id
        )


    @staticmethod
    def get_reception_data(order_id):

        return PurchaseRepository.get_reception_data(
            order_id
        )


    @staticmethod
    def get_history_detail(order_id):

        return PurchaseRepository.get_history_detail(
            order_id
        )
        
    @staticmethod
    def cancel_order(user, order_id):
        if not PurchaseService.can_manage_purchases(
            user
        ):
            raise PermissionError(
                "No posee permisos para cancelar compras."
            )

        order = PurchaseRepository.get_order_status(
            order_id
        )

        if not order:
            raise ValueError(
                "La orden no existe."
            )

        if order["estado"] == "Cancelada":
            raise ValueError(
                "La orden ya está cancelada."
            )

        PurchaseRepository.cancel_order(
            order_id
        )

        AuditService.log(
            user,
            "CANCELAR_ORDEN_COMPRA",
            "Compras",
            f"Orden {order_id}"
        )

        PurchaseRepository.register_purchase_audit(
            user,
            order_id,
            "CANCELAR_ORDEN_COMPRA",
            campo="estado",
            valor_anterior=order["estado"],
            valor_nuevo="Cancelada",
            detalle="Orden cancelada"
        )
    
    @staticmethod
    def get_orders_filtered(query=""):
        return PurchaseRepository.get_orders_filtered(query)
        
    @staticmethod
    def get_complete_order(order_id):
        return PurchaseRepository.get_complete_order(order_id)

    @staticmethod
    def get_purchase_history(
        provider="",
        state="Todos",
        date_from="",
        date_to="",
        query=""
    ):
        return PurchaseRepository.get_purchase_history(
            provider,
            state,
            date_from,
            date_to,
            query
        )
        
    @staticmethod
    def get_price_history(product_id):
        return PurchaseRepository.get_price_history(product_id)