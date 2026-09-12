from app.repositories.config_repository import ConfigRepository


class ConfigService:

    @staticmethod
    def get(key, default=""):

        value = ConfigRepository.get(key)

        return value if value is not None else default

    @staticmethod
    def set(key, value):

        ConfigRepository.set(key, value)