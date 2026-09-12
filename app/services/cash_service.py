from app.repositories.cash_repository import CashRepository
from app.services.audit_service import AuditService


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
    def open(user, amount, concept, medium):

        CashRepository.create_session_with_initial_movement(
            user["id"], amount, concept, medium
        )
        AuditService.log(
            user,
            "ABRIR_CAJA",
            "Caja",
            f"{concept} | {medium} | ${amount:.2f}"
        )

    @staticmethod
    def register_action(user, amount, concept, tipo, medium):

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
            f"{concept} | {medium} | ${amount:.2f}"
        )
        return True

    @staticmethod
    def close(user, declared):

        session = CashService.current()
        if not session:
            return None

        totals = CashRepository.get_totals(session["id"])
        calculated = totals["ingreso"] - totals["egreso"]
        CashRepository.close_session(session["id"], declared, calculated)
        difference = declared - calculated
        AuditService.log(
            user,
            "CERRAR_CAJA",
            "Caja",
            f"Calculado ${calculated:.2f} | Declarado ${declared:.2f} | Diferencia ${difference:.2f}"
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