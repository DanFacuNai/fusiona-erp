from datetime import datetime

from app.repositories.lot_repository import (
    LotRepository
)

from app.services.audit_service import (
    AuditService
)


class LotService:

    @staticmethod
    def generate_code():

        prefix = datetime.now().strftime(
            "LT-%Y%m%d"
        )

        sequence = (
            len(LotRepository.get_all())
            + 1
        )

        return (
            f"{prefix}-{sequence:06d}"
        )

    @staticmethod
    def create_from_production(
        product_id,
        quantity,
        user,
        order_id=None,
        observation=""
    ):

        lot_code = (
            LotService.generate_code()
        )

        lot_id = LotRepository.create(
            code=lot_code,
            product_id=product_id,
            quantity=quantity,
            user=user,
            production_order_id=order_id,
            observation=observation
        )

        LotRepository.register_movement(
            lot_id=lot_id,
            movement_type="PRODUCCION",
            quantity=quantity,
            reference=lot_code,
            observation="Generación automática",
            user=user
        )

        AuditService.log(
            None,
            "LOTE_CREADO",
            "Lotes",
            (
                f"{lot_code} | "
                f"Cantidad: {quantity}"
            )
        )

        return lot_id

    @staticmethod
    def get_all():
        return (
            LotRepository.get_all()
        )

    @staticmethod
    def get_by_id(lot_id):
        return (
            LotRepository.get_by_id(lot_id)
        )

    @staticmethod
    def get_by_code(code):
        return (
            LotRepository.get_by_code(code)
        )

    @staticmethod
    def get_movements(lot_id):
        return (
            LotRepository.get_movements(
                lot_id
            )
        )
        
    @staticmethod
    def approve_lot(
        lot_id,
        user,
        observation="",
        reason=""
    ):
        LotRepository.set_quality_status(
            lot_id,
            "APROBADO",
            user,
            observation,
            reason
        )

        AuditService.log(
            None,
            "CALIDAD_APROBADA",
            "Calidad",
            f"Lote {lot_id} | {observation}"
        )


    @staticmethod
    def reject_lot(
        lot_id,
        user,
        observation="",
        reason=""
    ):
        LotRepository.set_quality_status(
            lot_id,
            "RECHAZADO",
            user,
            observation,
            reason
        )

        AuditService.log(
            None,
            "CALIDAD_RECHAZADA",
            "Calidad",
            f"Lote {lot_id} | {observation}"
        )

    @staticmethod
    def block_lot(
        lot_id,
        user,
        observation="",
        reason=""
    ):
        LotRepository.set_quality_status(
            lot_id,
            "BLOQUEADO",
            user,
            observation,
            reason
        )

        AuditService.log(
            None,
            "CALIDAD_BLOQUEADA",
            "Calidad",
            f"Lote {lot_id} | {observation}"
        )
        
    @staticmethod
    def scrap_lot(
        lot_id,
        user,
        observation=""
    ):
        quantity = (
            LotRepository.scrap_lot(
                lot_id,
                user,
                observation
            )
        )

        AuditService.log(
            None,
            "CALIDAD_SCRAP",
            "Calidad",
            (
                f"Lote {lot_id} | "
                f"Cantidad {quantity} | "
                f"{observation}"
            )
        )