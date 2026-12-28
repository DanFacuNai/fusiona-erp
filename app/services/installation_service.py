import secrets

from app.repositories.installation_repository import InstallationRepository


class InstallationService:

    @staticmethod
    def generate_installation_id():
        random_part = secrets.token_hex(4).upper()
        return f"FUSIONA-AR-{random_part}"

    @staticmethod
    def get_installation_id():
        return InstallationRepository.get_or_create_installation_id(
            InstallationService.generate_installation_id()
        )

    @staticmethod
    def exists():
        return bool(InstallationRepository.get_installation_id())