from app.services.config_service import ConfigService
from app.services.audit_service import AuditService
from app.utils.formatters import format_money


class SalesService:

    @staticmethod
    def next_number():
        from app.repositories.sales_repository import SalesRepository

        return SalesRepository.next_number()

    @staticmethod
    def get_recent_sales(limit=50):
        from app.repositories.sales_repository import SalesRepository

        return SalesRepository.get_recent_sales(
            limit
        )

    @staticmethod
    def get_ticket_data(numero):
        from app.repositories.sales_repository import SalesRepository

        return SalesRepository.get_ticket_data(
            numero
        )   


    @staticmethod
    def mark_non_fiscal_ticket(
        numero,
        terminal
    ):
        from app.repositories.sales_repository import SalesRepository

        SalesRepository.mark_non_fiscal_ticket(
            numero,
            terminal
        )

    @staticmethod
    def set_non_fiscal_ticket_type(numero):
        from app.repositories.sales_repository import SalesRepository

        SalesRepository.set_non_fiscal_ticket_type(numero)

    @staticmethod
    def print_non_fiscal_ticket(
        numero,
        terminal,
        ticket_id=None
    ):
        from app.repositories.sales_repository import SalesRepository
        from app.services.printing_service import PrintingService

        ticket_data = SalesRepository.get_ticket_data(numero)
        if not ticket_data:
            raise ValueError(f"No se encontraron los datos de la venta N° {numero}.")

        store_name = ConfigService.get("nombre_comercio", "Mi Comercio")
        mode = ConfigService.get("modo_impresora", PrintingService.MODE_COM)
        payload = PrintingService.build_non_fiscal_ticket(
            ticket_data,
            numero=numero,
            store_name=store_name,
            mode=mode,
            paper_width_mm=ConfigService.get("ancho_papel_impresora", "58")
        )
        PrintingService.send_to_printer(
            mode,
            payload,
            windows_printer=ConfigService.get("impresora_windows", "").strip(),
            com_port=ConfigService.get("com_impresora", "").strip(),
            baud_rate=ConfigService.get("baud_impresora", "115200")
        )

        if ticket_id is None:
            SalesRepository.mark_non_fiscal_ticket(numero, terminal)
        else:
            SalesRepository.reprint_ticket(ticket_id, terminal)

    @staticmethod
    def mark_fiscal_pending(
        numero,
        user
    ):
        from app.repositories.sales_repository import SalesRepository

        result = SalesRepository.mark_fiscal_pending(
            numero,
            user
        )

        if result:
            AuditService.log(
                user,
                "MARCAR_FACTURACION_PENDIENTE",
                "Facturación",
                f"Venta N° {numero}"
            )

        return result

    @staticmethod
    def get_ticket_history(
        is_owner=False
    ):
        from app.repositories.sales_repository import SalesRepository

        return SalesRepository.get_ticket_history(
            is_owner
        )

    @staticmethod
    def reprint_ticket(
        ticket_id,
        terminal
    ):
        from app.repositories.sales_repository import SalesRepository

        SalesRepository.reprint_ticket(
            ticket_id,
            terminal
        )

    @staticmethod
    def save_sale(
        user,
        client_id,
        cart,
        payments,
        medio,
        total,
        caja,
        warehouse_id
    ):
        from app.repositories.sales_repository import (
            SalesRepository
        )

        numero = SalesRepository.next_number()

        venta_id = (
            SalesRepository.save_sale_transaction(
                numero,
                user,
                client_id,
                cart,
                payments,
                medio,
                total,
                caja,
                ConfigService.get(
                    "terminal_nombre",
                    "CAJA-1"
                ),
                warehouse_id
            )
        )

        AuditService.log(
            user,
            "FINALIZAR_VENTA",
            "Ventas",
            f"Venta {numero} | {format_money(total)} | {medio}"
        )

        return {
            "venta_id": venta_id,
            "numero": numero
        }
    
    @staticmethod
    def save_suspended_sale(
        user_id,
        session
    ):
        from app.repositories.sales_repository import SalesRepository

        return SalesRepository.save_suspended_sale(
            user_id,
            session
        )
        
    @staticmethod
    def delete_suspended_sale(
        suspended_id
    ):
        from app.repositories.sales_repository import SalesRepository

        SalesRepository.delete_suspended_sale(
            suspended_id
        )

            
    @staticmethod
    def load_suspended_sales(
        user_id
    ):
        from app.repositories.sales_repository import SalesRepository

        return SalesRepository.load_suspended_sales(
            user_id
        )
            
    @staticmethod
    def search_history(text):

        from app.repositories.sales_repository import SalesRepository

        return SalesRepository.search_history(
            text
        )


    @staticmethod
    def get_sale(sale_id):

        from app.repositories.sales_repository import SalesRepository

        return SalesRepository.get_sale(
            sale_id
        )


    @staticmethod
    def get_sale_items(sale_id):

        from app.repositories.sales_repository import SalesRepository

        return SalesRepository.get_sale_items(
            sale_id
        )


    @staticmethod
    def get_sale_payments(sale_id):

        from app.repositories.sales_repository import SalesRepository

        return SalesRepository.get_sale_payments(
            sale_id
        )

    @staticmethod
    def cancel_sale_and_restock(
        user,
        sale_id,
        reason="Anulación manual desde historial"
    ):

        if not SalesService.can_modify_sales(
            user
        ):
            raise PermissionError(
                "No posee permisos para anular ventas."
            )

        from app.repositories.sales_repository import (
            SalesRepository
        )

        return SalesRepository.cancel_sale_and_restock(
            sale_id,
            reason
        )

    @staticmethod
    def adjust_sale_item(
        user,
        detail_id,
        new_quantity,
        reason="Ajuste manual desde historial"
    ):

        if not SalesService.can_modify_sales(
            user
        ):
            raise PermissionError(
                "No posee permisos para modificar ventas."
            )

        from app.repositories.sales_repository import (
            SalesRepository
        )

        return SalesRepository.adjust_sale_item(
            detail_id,
            new_quantity,
            reason
        )

    @staticmethod
    def can_modify_sales(user):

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
        )