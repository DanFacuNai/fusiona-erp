from app.repositories.seed_repository import (
    SeedRepository
)
from app.services.config_service import ConfigService
from app.services.cache_service import CacheService


class TestDataService:
    @staticmethod
    def load():
        SeedRepository.seed_products()
        SeedRepository.seed_clients()
        SeedRepository.seed_providers()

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

    @staticmethod
    def prepare_production():
        SeedRepository.reset_business_data()

        ConfigService.set(
            "datos_prueba_cargados",
            "0"
        )

        ConfigService.set(
            "app_environment",
            "production"
        )

        removed_cache_items = CacheService.clear()

        return {
            "environment": "production",
            "cache_removed": removed_cache_items,
            "business_data_reset": True,
        }