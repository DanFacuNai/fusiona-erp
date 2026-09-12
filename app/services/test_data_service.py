from app.repositories.seed_repository import (
    SeedRepository
)

from app.services.config_service import ConfigService


class TestDataService:

    @staticmethod
    def load():
        SeedRepository.seed_products()
        ConfigService.set(
            "datos_prueba_cargados",
            "1"
        )

    @staticmethod
    def delete():
        SeedRepository.delete_test_data()

        ConfigService.set(
            "datos_prueba_cargados",
            "0"
        )