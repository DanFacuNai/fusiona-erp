from app.repositories.diagnostic_repository import (
    DiagnosticRepository
)


class DiagnosticService:

    @staticmethod
    def get_tables():

        return DiagnosticRepository.get_tables()
