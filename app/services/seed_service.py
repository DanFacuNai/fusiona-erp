from app.services.config_service import ConfigService

from app.repositories.seed_repository import (
    SeedRepository
)


class SeedService:

    @staticmethod
    def initialize():

        environment = ConfigService.get(
            "app_environment",
            "development"
        )

        if environment == "production":
            return

        if ConfigService.get(
            "datos_prueba_cargados",
            "0"
        ) == "1":
            return

        SeedRepository.seed_products()
        SeedRepository.seed_clients()
        SeedRepository.seed_providers()

        ConfigService.set(
            "datos_prueba_cargados",
            "1"
        )