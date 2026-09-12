from app.services.config_service import ConfigService
from app.services.audit_service import AuditService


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
        caja
    ):

        from app.repositories.sales_repository import SalesRepository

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
                )
            )
        )

        AuditService.log(
            user,
            "FINALIZAR_VENTA",
            "Ventas",
            f"Venta {numero} | ${total:.2f} | {medio}"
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
