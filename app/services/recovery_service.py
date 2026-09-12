from app.repositories.recovery_repository import RecoveryRepository


class RecoveryService:

    @staticmethod
    def create_pending_session(
        user_id,
        modulo,
        titulo,
        detalle,
        referencia
    ):
        RecoveryRepository.create_pending(
            user_id,
            modulo,
            titulo,
            detalle,
            referencia
        )

    @staticmethod
    def get_pending_sessions(user_id):
        pending = RecoveryRepository.get_pending(user_id)
        suspended = RecoveryRepository.count_suspended_sales(user_id)

        return pending, suspended

    @staticmethod
    def mark_as_reviewed(user_id):
        RecoveryRepository.mark_reviewed(user_id)