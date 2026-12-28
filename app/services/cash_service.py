from app.repositories.cash_repository import CashRepository
from app.services.audit_service import AuditService
from app.utils.formatters import format_money


class CashService:

    @staticmethod
    def current():

        return CashRepository.get_open_session()

    @staticmethod
    def is_open():

        return (
            CashService.current()
            is not None
        )

    @staticmethod
    def open(
        user,
        amount,
        concept,
        medium
    ):

        if not CashService.can_operate_cash(
            user
        ):
            raise PermissionError(
                "No posee permisos para abrir caja."
            )

        CashRepository.create_session_with_initial_movement(
            user["id"],
            amount,
            concept,
            medium
        )

        AuditService.log(
            user,
            "ABRIR_CAJA",
            "Caja",
            f"{concept} | {medium} | {format_money(amount)}"
        )


    @staticmethod
    def register_action(user, amount, concept, tipo, medium):
        permissions = user.get(
            "permisos",
            {}
        )

        if (
            tipo == "egreso"
            and user.get("rol") != "dueno"
            and not permissions.get(
                "puede_registrar_egresos",
                0
            )
        ):
            raise PermissionError(
                "No posee permisos para registrar egresos."
            )

        session = CashService.current()
        if not session:
            return False

        CashRepository.add_movement(
            session["id"], user["id"], tipo, concept, medium, amount
        )
        AuditService.log(
            user,
            f"CAJA_{tipo.upper()}",
            "Caja",
            f"{concept} | {medium} | {format_money(amount)}"
        )
        return True

    @staticmethod
    def close(
        user,
        declared
    ):

        if not CashService.can_operate_cash(
            user
        ):
            raise PermissionError(
                "No posee permisos para cerrar caja."
            )

        session = CashService.current()

        if not session:
            return None

        totals = CashRepository.get_totals(
            session["id"]
        )

        calculated = (
            totals["ingreso"]
            - totals["egreso"]
        )

        CashRepository.close_session(
            session["id"],
            declared,
            calculated
        )

        difference = (
            declared
            - calculated
        )

        AuditService.log(
            user,
            "CERRAR_CAJA",
            "Caja",
            f"Calculado {format_money(calculated)} | Declarado {format_money(declared)} | Diferencia {format_money(difference)}"
        )

        return {
            "calculado": calculated,
            "declarado": declared,
            "diferencia": difference
        }

    @staticmethod
    def get_summary(session_id=None):

        session = (
            CashRepository.get_open_session()
            if session_id is None
            else None
        )
        if session_id is None and not session:
            return None
        if session_id is None:
            session_id = session["id"]

        movements = CashRepository.get_movements(session_id)
        totals = CashRepository.get_totals(session_id)
        return {
            "session": session,
            "movements": movements,
            "ingreso": totals["ingreso"],
            "egreso": totals["egreso"],
            "balance": totals["ingreso"] - totals["egreso"]
        }
        
    @staticmethod
    def can_operate_cash(user):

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
                "puede_abrir_cerrar_caja",
                0
            )
        )