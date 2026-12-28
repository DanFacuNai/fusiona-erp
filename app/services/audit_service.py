from app.repositories.audit_repository import AuditRepository


class AuditService:

    @staticmethod
    def log(
        user,
        action,
        module,
        detail="",
        conn=None
    ):

        AuditRepository.log(
            user,
            action,
            module,
            detail,
            conn=conn
        )

    @staticmethod
    def get_recent(limit=1000):

        return AuditRepository.get_last(
            limit
        )
        
    @staticmethod
    def get_last(limit=100):

        return AuditRepository.get_last(
            limit
        )